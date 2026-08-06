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
from founders_copilot.agents.gtm_strategy.schemas import (
    GTMStrategyFacts,
    GTMStrategyOutput,
    GTMStrategyRecommendation,
)
from founders_copilot.agents.icp_scoring.schemas import (
    DimensionScore,
    ICPRawFacts,
    ICPRawOutput,
    SegmentScoreInput,
)
from founders_copilot.agents.messaging.schemas import (
    MessagingFacts,
    MessagingOutput,
    MessagingRecommendation,
)
from founders_copilot.agents.pricing.schemas import (
    PricingFacts,
    PricingOutput,
    PricingRecommendation,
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


_FULL_CHAIN = [
    "research",
    "product",
    "customer_discovery",
    "competitive_intel",
    "icp_scoring",
    "pricing",
    "messaging",
    "gtm_strategy",
]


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


def _queue_research_through_competitive_intel(
    provider: _FakeLLMProvider, market_summary: str = "Marketplace payments is a distinct niche."
) -> None:
    provider.queue(
        ResearchOutput(
            status=AgentStatus.SUCCESS,
            confidence=85,
            confidence_reason="x",
            facts=ResearchFacts(market_summary=market_summary),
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


def _queue_icp_through_gtm_strategy(provider: _FakeLLMProvider) -> None:
    provider.queue(
        ICPRawOutput(
            status=AgentStatus.SUCCESS,
            confidence=90,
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
    provider.queue(
        PricingOutput(
            status=AgentStatus.SUCCESS,
            confidence=75,
            confidence_reason="x",
            facts=PricingFacts(
                pricing_model="usage-based",
                comparable_price_points=["IncumbentPay: premium-priced"],
            ),
            recommendation=PricingRecommendation(
                recommended_price_point="$0.30 per transaction",
                pricing_rationale="Undercuts IncumbentPay while matching marketplace volume.",
            ),
        )
    )
    provider.queue(
        MessagingOutput(
            status=AgentStatus.SUCCESS,
            confidence=72,
            confidence_reason="x",
            facts=MessagingFacts(
                key_messages=["Built for marketplace payout complexity"],
                differentiators=["Marketplace-native, unlike IncumbentPay"],
            ),
            recommendation=MessagingRecommendation(
                primary_message="The payments API built for marketplaces, not retrofitted.",
                tagline="Payouts, marketplace-native.",
            ),
        )
    )
    provider.queue(
        GTMStrategyOutput(
            status=AgentStatus.SUCCESS,
            confidence=70,
            confidence_reason="x",
            facts=GTMStrategyFacts(
                gtm_motion="sales-led",
                key_channels=["Marketplace operator communities", "Direct outbound"],
            ),
            recommendation=GTMStrategyRecommendation(
                gtm_summary="Sales-led motion targeting marketplace operators directly.",
                first_90_days=["Land 3 design partners", "Publish payout-complexity case study"],
            ),
        )
    )


async def test_full_eight_agent_chain_end_to_end() -> None:
    repo = SqliteStrategyGraphRepository(":memory:")
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    _seed_founder_input(repo, engagement.id, run.id, "A payments API for marketplaces.")

    provider = _FakeLLMProvider()
    _queue_research_through_competitive_intel(provider)
    _queue_icp_through_gtm_strategy(provider)

    planner = Planner(repo, provider, build_default_registry())
    results = await planner.run_sequence(engagement.id, run.id, _FULL_CHAIN)

    assert all(r.status == DispatchStatus.SUCCESS for r in results)
    records = _unwrap_records(results)
    assert [r.region for r in records] == _FULL_CHAIN
    assert all(r.record_status == RecordStatus.CURRENT for r in records)

    gtm_record = repo.get_current(engagement.id, "gtm_strategy")
    assert gtm_record is not None
    assert gtm_record.provenance.source_versions == {
        "product": 1,
        "icp_scoring": 1,
        "pricing": 1,
        "messaging": 1,
    }
    assert gtm_record.payload.recommendation["gtm_summary"].startswith("Sales-led motion")

    assert find_stale_regions(repo, engagement.id) == []


async def test_cascade_from_icp_propagates_through_pricing_messaging_gtm() -> None:
    repo = SqliteStrategyGraphRepository(":memory:")
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    _seed_founder_input(repo, engagement.id, run.id, "A payments API for marketplaces.")

    provider = _FakeLLMProvider()
    _queue_research_through_competitive_intel(provider)
    _queue_icp_through_gtm_strategy(provider)

    planner = Planner(repo, provider, build_default_registry())
    await planner.run_sequence(engagement.id, run.id, _FULL_CHAIN)
    assert find_stale_regions(repo, engagement.id) == []

    # ICP Scoring re-scores with a different willingness-to-pay signal — this is
    # the cascade trigger; it must not touch research/product/customer_discovery/
    # competitive_intel, only the ICP-and-downstream half of the chain.
    provider.queue(
        ICPRawOutput(
            status=AgentStatus.SUCCESS,
            confidence=90,
            confidence_reason="v2 - lower willingness to pay observed",
            facts=ICPRawFacts(
                segments=[
                    SegmentScoreInput(
                        segment_name="Marketplace operators",
                        pain_intensity=_dim(90),
                        product_fit=_dim(85),
                        market_accessibility=_dim(60),
                        competitive_whitespace=_dim(70),
                        willingness_to_pay_proxy=_dim(20),
                    )
                ]
            ),
        )
    )
    icp_v2_result = await planner.dispatch(engagement.id, run.id, "icp_scoring")
    assert icp_v2_result.record is not None
    assert icp_v2_result.record.version == 2

    assert set(find_stale_regions(repo, engagement.id)) == {"pricing", "messaging", "gtm_strategy"}

    _queue_icp_through_gtm_strategy_downstream_only(provider)
    results = await planner.cascade_rerun(engagement.id, run.id)

    assert {r.region for r in results} >= {"pricing", "messaging", "gtm_strategy"}
    assert find_stale_regions(repo, engagement.id) == []

    pricing_v2 = repo.get_current(engagement.id, "pricing")
    messaging_v2 = repo.get_current(engagement.id, "messaging")
    gtm_v2 = repo.get_current(engagement.id, "gtm_strategy")
    assert pricing_v2 is not None and pricing_v2.version >= 2
    assert messaging_v2 is not None and messaging_v2.version >= 2
    assert gtm_v2 is not None and gtm_v2.version >= 2

    # A fixed point was reached with everything mutually consistent: gtm_strategy's
    # recorded source_versions match what's actually CURRENT for every region it
    # reads, not a stale snapshot from an earlier pass (dependency_graph.py:6-9).
    assert gtm_v2.provenance.source_versions == {
        "product": 1,
        "icp_scoring": 2,
        "pricing": pricing_v2.version,
        "messaging": messaging_v2.version,
    }


def _queue_icp_through_gtm_strategy_downstream_only(provider: _FakeLLMProvider) -> None:
    provider.queue(
        PricingOutput(
            status=AgentStatus.SUCCESS,
            confidence=70,
            confidence_reason="v2",
            facts=PricingFacts(
                pricing_model="usage-based",
                comparable_price_points=["IncumbentPay: premium-priced"],
            ),
            recommendation=PricingRecommendation(
                recommended_price_point="$0.20 per transaction",
                pricing_rationale="Lower willingness to pay observed; priced more conservatively.",
            ),
        )
    )
    provider.queue(
        MessagingOutput(
            status=AgentStatus.SUCCESS,
            confidence=70,
            confidence_reason="v2",
            facts=MessagingFacts(
                key_messages=["Built for marketplace payout complexity"],
                differentiators=["Marketplace-native, unlike IncumbentPay"],
            ),
            recommendation=MessagingRecommendation(
                primary_message="The payments API built for marketplaces, not retrofitted.",
                tagline="Payouts, marketplace-native.",
            ),
        )
    )
    # cascade_rerun makes no ordering guarantee (planner.py:86-92) — gtm_strategy
    # could be dispatched once it sees icp_scoring v2 but before pricing/messaging
    # catch up in the same pass, going stale again and needing a second dispatch.
    # Two identical spares cover either ordering without over-asserting on which
    # pass produced the final CURRENT record.
    for _ in range(2):
        provider.queue(
            GTMStrategyOutput(
                status=AgentStatus.SUCCESS,
                confidence=68,
                confidence_reason="v2",
                facts=GTMStrategyFacts(
                    gtm_motion="sales-led",
                    key_channels=["Marketplace operator communities", "Direct outbound"],
                ),
                recommendation=GTMStrategyRecommendation(
                    gtm_summary="Sales-led motion, priced conservatively given lower WTP signal.",
                    first_90_days=[
                        "Land 3 design partners",
                        "Validate price sensitivity directly",
                    ],
                ),
            )
        )
