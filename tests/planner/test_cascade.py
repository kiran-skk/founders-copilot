from typing import TypeVar
from uuid import UUID

from pydantic import BaseModel

from founders_copilot.agents.product.schemas import (
    ProductFacts,
    ProductOutput,
    ProductRecommendation,
)
from founders_copilot.agents.research.schemas import ResearchFacts, ResearchOutput
from founders_copilot.core.dependency_graph import find_stale_regions
from founders_copilot.core.repository import StrategyGraphRepository
from founders_copilot.memory.sqlite_repository import SqliteStrategyGraphRepository
from founders_copilot.planner.planner import Planner
from founders_copilot.planner.registry import build_default_registry
from founders_copilot.shared.agent_output import AgentOutput
from founders_copilot.shared.enums import AgentStatus, RecordStatus
from founders_copilot.shared.strategy_graph import Provenance

T = TypeVar("T", bound=BaseModel)


class _SequencedFakeLLMProvider:
    """Per-response-model queue, so the cascade test can hand back a *different*
    canned response the second time a given agent is dispatched."""

    def __init__(self) -> None:
        self._queues: dict[type[BaseModel], list[BaseModel]] = {}

    def queue(self, response: BaseModel) -> None:
        self._queues.setdefault(type(response), []).append(response)

    async def generate(
        self, *, system_prompt: str, user_message: str, response_model: type[T]
    ) -> T:
        queue = self._queues.get(response_model)
        assert queue, f"no queued response for {response_model.__name__}"
        return queue.pop(0)  # type: ignore[return-value]


def _seed_founder_input(
    repository: StrategyGraphRepository, engagement_id: UUID, run_id: UUID, raw_input: str
) -> None:
    output = AgentOutput(
        status=AgentStatus.SUCCESS,
        confidence=100,
        confidence_reason="Provided directly by the founder",
        facts={"raw_input": raw_input},
    )
    provenance = Provenance(created_by_agent="founder", agent_manifest_version="n/a", run_id=run_id)
    record = repository.create_candidate(engagement_id, "founder_input", output, provenance)
    repository.promote_record(record.record_id)


async def test_cascade_rerun_propagates_founder_input_change() -> None:
    repo = SqliteStrategyGraphRepository(":memory:")
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    _seed_founder_input(repo, engagement.id, run.id, "A payments API for developers.")

    provider = _SequencedFakeLLMProvider()
    provider.queue(
        ResearchOutput(
            status=AgentStatus.SUCCESS,
            confidence=85,
            confidence_reason="v1",
            facts=ResearchFacts(market_summary="Developer payments is mature."),
        )
    )
    provider.queue(
        ProductOutput(
            status=AgentStatus.SUCCESS,
            confidence=80,
            confidence_reason="v1",
            facts=ProductFacts(product_summary="A payments API.", category="fintech infra"),
            recommendation=ProductRecommendation(value_proposition="Fast integration."),
        )
    )
    planner = Planner(repo, provider, build_default_registry())

    await planner.dispatch(engagement.id, run.id, "research")
    await planner.dispatch(engagement.id, run.id, "product")

    research_v1 = repo.get_current(engagement.id, "research")
    product_v1 = repo.get_current(engagement.id, "product")
    assert research_v1 is not None and research_v1.version == 1
    assert product_v1 is not None and product_v1.version == 1
    assert find_stale_regions(repo, engagement.id) == []

    # The founder changes their input — this is the cascade trigger.
    _seed_founder_input(repo, engagement.id, run.id, "A payments API for marketplaces.")
    assert set(find_stale_regions(repo, engagement.id)) == {"research", "product"}

    provider.queue(
        ResearchOutput(
            status=AgentStatus.SUCCESS,
            confidence=87,
            confidence_reason="v2 - reflects marketplace angle",
            facts=ResearchFacts(
                market_summary="Marketplace payments has distinct compliance needs."
            ),
        )
    )
    provider.queue(
        ProductOutput(
            status=AgentStatus.SUCCESS,
            confidence=82,
            confidence_reason="v2",
            facts=ProductFacts(
                product_summary="A payments API for marketplaces.", category="fintech infra"
            ),
            recommendation=ProductRecommendation(value_proposition="Marketplace-native payouts."),
        )
    )
    # A downstream consumer could be processed before an upstream sibling within
    # the same pass; queue a spare Product response so the test is correct
    # regardless of which order cascade_rerun happens to process regions in.
    provider.queue(
        ProductOutput(
            status=AgentStatus.SUCCESS,
            confidence=82,
            confidence_reason="v3 - self-corrected after research caught up",
            facts=ProductFacts(
                product_summary="A payments API for marketplaces.", category="fintech infra"
            ),
            recommendation=ProductRecommendation(value_proposition="Marketplace-native payouts."),
        )
    )

    results = await planner.cascade_rerun(engagement.id, run.id)

    assert {r.region for r in results} >= {"research", "product"}

    research_v2 = repo.get_current(engagement.id, "research")
    product_final = repo.get_current(engagement.id, "product")
    assert research_v2 is not None and research_v2.version == 2
    assert product_final is not None and product_final.version >= 2
    assert product_final.provenance.source_versions["research"] == 2
    assert product_final.provenance.source_versions["founder_input"] == 2

    # v1 records are superseded, not deleted (ADR-002) — history is preserved.
    research_history = repo.get_history(engagement.id, "research")
    assert {r.record_status for r in research_history} == {
        RecordStatus.SUPERSEDED,
        RecordStatus.CURRENT,
    }

    assert find_stale_regions(repo, engagement.id) == []
