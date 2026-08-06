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
from founders_copilot.agents.icp_scoring.schemas import (
    DimensionScore,
    ICPRawFacts,
    ICPRawOutput,
    SegmentScoreInput,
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


def _dim(score: int, rationale: str = "x") -> DimensionScore:
    return DimensionScore(raw_score=score, rationale=rationale)


async def test_icp_dispatch_produces_deterministically_scored_record() -> None:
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
    # Own confidence (95) is deliberately higher than every source above — the
    # persisted record should be clamped to the lowest source confidence (70),
    # not the model's own optimistic estimate.
    provider.queue(
        ICPRawOutput(
            status=AgentStatus.SUCCESS,
            confidence=95,
            confidence_reason="x",
            facts=ICPRawFacts(
                segments=[
                    SegmentScoreInput(
                        segment_name="Marketplace operators",
                        pain_intensity=_dim(90),
                        product_fit=_dim(85),
                        market_accessibility=_dim(60),
                        competitive_whitespace=_dim(70),
                        willingness_to_pay_proxy=_dim(50),
                    )
                ]
            ),
        )
    )

    planner = Planner(repo, provider, build_default_registry())
    results = await planner.run_sequence(
        engagement.id,
        run.id,
        ["research", "product", "customer_discovery", "competitive_intel", "icp_scoring"],
    )

    assert all(r.status == DispatchStatus.SUCCESS for r in results)
    records = _unwrap_records(results)
    assert [r.region for r in records] == [
        "research",
        "product",
        "customer_discovery",
        "competitive_intel",
        "icp_scoring",
    ]
    assert all(r.record_status == RecordStatus.CURRENT for r in records)

    icp_record = repo.get_current(engagement.id, "icp_scoring")
    assert icp_record is not None

    # Deterministic arithmetic, not the LLM's own estimate.
    expected_total = 90 * 0.30 + 85 * 0.25 + 60 * 0.20 + 70 * 0.15 + 50 * 0.10
    scored = icp_record.payload.facts["scored_segments"][0]
    assert scored["total_score"] == expected_total
    assert icp_record.payload.recommendation["primary_icp"] == "Marketplace operators"

    # Confidence ceiling clamps to the lowest source confidence (Competitive Intel, 70),
    # not the model's own higher self-estimate (95).
    assert icp_record.payload.confidence == 70

    assert find_stale_regions(repo, engagement.id) == []
