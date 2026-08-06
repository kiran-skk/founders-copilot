from typing import TypeVar
from uuid import UUID

from pydantic import BaseModel

from founders_copilot.agents.competitive_intel.schemas import (
    CompetitiveIntelFacts,
    CompetitiveIntelOutput,
    CompetitiveIntelRecommendation,
    Competitor,
)
from founders_copilot.agents.customer_discovery.schemas import (
    CustomerDiscoveryFacts,
    CustomerDiscoveryOutput,
    CustomerDiscoveryRecommendation,
    CustomerSegment,
)
from founders_copilot.agents.product.schemas import (
    ProductFacts,
    ProductOutput,
    ProductRecommendation,
)
from founders_copilot.agents.research.schemas import ResearchFacts, ResearchOutput
from founders_copilot.core.dependency_graph import find_stale_regions
from founders_copilot.core.repository import StrategyGraphRepository
from founders_copilot.memory.sqlite_repository import SqliteStrategyGraphRepository
from founders_copilot.planner.planner import DispatchResult, Planner
from founders_copilot.planner.registry import build_default_registry
from founders_copilot.shared.agent_output import AgentOutput
from founders_copilot.shared.enums import AgentStatus, DispatchStatus, RecordStatus
from founders_copilot.shared.strategy_graph import Provenance, StrategyGraphRecord

T = TypeVar("T", bound=BaseModel)


def _unwrap_records(results: list[DispatchResult]) -> list[StrategyGraphRecord]:
    records: list[StrategyGraphRecord] = []
    for result in results:
        assert result.record is not None
        records.append(result.record)
    return records


class _FakeLLMProvider:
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


async def test_full_chain_through_competitive_intel() -> None:
    repo = SqliteStrategyGraphRepository(":memory:")
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    _seed_founder_input(repo, engagement.id, run.id, "A payments API for marketplaces.")

    provider = _FakeLLMProvider()
    provider.queue(
        ResearchOutput(
            status=AgentStatus.SUCCESS,
            confidence=85,
            confidence_reason="x",
            facts=ResearchFacts(market_summary="Marketplace payments is a distinct niche."),
        )
    )
    provider.queue(
        ProductOutput(
            status=AgentStatus.SUCCESS,
            confidence=80,
            confidence_reason="x",
            facts=ProductFacts(
                product_summary="A payments API for marketplaces.", category="fintech infra"
            ),
            recommendation=ProductRecommendation(value_proposition="Marketplace-native payouts."),
        )
    )
    provider.queue(
        CustomerDiscoveryOutput(
            status=AgentStatus.SUCCESS,
            confidence=78,
            confidence_reason="x",
            facts=CustomerDiscoveryFacts(
                segments=[
                    CustomerSegment(
                        name="Marketplace operators",
                        pain_points=["Complex split-payment logic"],
                        jobs_to_be_done=["Pay out multiple sellers reliably"],
                        evidence_strength=75,
                    )
                ]
            ),
            recommendation=CustomerDiscoveryRecommendation(
                most_promising_segment="Marketplace operators"
            ),
        )
    )
    provider.queue(
        CompetitiveIntelOutput(
            status=AgentStatus.SUCCESS,
            confidence=70,
            confidence_reason="x",
            facts=CompetitiveIntelFacts(
                competitors=[
                    Competitor(
                        name="IncumbentPay",
                        positioning="General-purpose payments",
                        strengths=["Brand trust"],
                        weaknesses=["Not marketplace-native"],
                    )
                ]
            ),
            recommendation=CompetitiveIntelRecommendation(
                market_gaps=["Marketplace-specific compliance tooling"]
            ),
        )
    )

    planner = Planner(repo, provider, build_default_registry())
    results = await planner.run_sequence(
        engagement.id, run.id, ["research", "product", "customer_discovery", "competitive_intel"]
    )

    assert all(r.status == DispatchStatus.SUCCESS for r in results)
    records = _unwrap_records(results)
    assert [r.region for r in records] == [
        "research",
        "product",
        "customer_discovery",
        "competitive_intel",
    ]
    assert all(r.record_status == RecordStatus.CURRENT for r in records)

    competitive_intel = repo.get_current(engagement.id, "competitive_intel")
    assert competitive_intel is not None
    assert competitive_intel.provenance.source_versions == {
        "product": 1,
        "research": 1,
        "customer_discovery": 1,
    }

    # A correctly-built chain has nothing stale.
    assert find_stale_regions(repo, engagement.id) == []
