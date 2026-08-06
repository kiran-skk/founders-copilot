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
from founders_copilot.agents.founder_decision.schemas import (
    FounderDecisionFacts,
    FounderDecisionOutput,
    FounderDecisionRecommendation,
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
from founders_copilot.agents.investor.schemas import (
    AlignmentLevel,
    InvestorFacts,
    InvestorOutput,
    InvestorRecommendation,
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
    "founder_decision",
    "investor",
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


def _queue_full_chain_through_gtm_strategy(provider: _FakeLLMProvider) -> None:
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


async def test_founder_decision_and_investor_disagree_and_coexist() -> None:
    repo = SqliteStrategyGraphRepository(":memory:")
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    _seed_founder_input(
        repo,
        engagement.id,
        run.id,
        "A payments API for marketplaces. We're a 3-person team with 6 months of runway.",
    )

    provider = _FakeLLMProvider()
    _queue_full_chain_through_gtm_strategy(provider)

    provider.queue(
        FounderDecisionOutput(
            status=AgentStatus.SUCCESS,
            confidence=75,
            confidence_reason="x",
            facts=FounderDecisionFacts(
                required_capabilities=["Payments compliance expertise", "Outbound sales motion"]
            ),
            recommendation=FounderDecisionRecommendation(
                decision="Target marketplace operators directly.",
                why=["Highest pain intensity", "Clear competitive whitespace"],
                expected_upside="Category-defining position in marketplace payouts.",
                expected_downside="Slower expansion outside the marketplace niche.",
                decision_horizon="12 months",
                revisit_if=["CAC exceeds 3x the transaction margin"],
            ),
        )
    )
    # Investor's independent read only partially aligns — a 3-person team with
    # 6 months of runway taking on a sales-led motion is an execution-risk read
    # Founder Decision didn't weigh the same way an external allocator would.
    provider.queue(
        InvestorOutput(
            status=AgentStatus.SUCCESS,
            confidence=65,
            confidence_reason="x",
            facts=InvestorFacts(
                capital_risks=["Sales-led motion is capital-intensive for a 3-person team"],
                market_risks=["Marketplace payments niche may be too narrow for venture scale"],
            ),
            recommendation=InvestorRecommendation(
                investment_read=(
                    "Promising wedge, but the sales-led motion doesn't fit the team's "
                    "current runway or headcount."
                ),
                alignment=AlignmentLevel.PARTIAL,
                alignment_reasons=[
                    "Agrees the marketplace segment and whitespace are real",
                    "Disagrees on the sales-led motion given current team size and runway",
                ],
            ),
        )
    )

    planner = Planner(repo, provider, build_default_registry())
    results = await planner.run_sequence(engagement.id, run.id, _FULL_CHAIN)

    assert all(r.status == DispatchStatus.SUCCESS for r in results)
    records = _unwrap_records(results)
    assert [r.region for r in records] == _FULL_CHAIN
    assert all(r.record_status == RecordStatus.CURRENT for r in records)

    founder_decision = repo.get_current(engagement.id, "founder_decision")
    investor = repo.get_current(engagement.id, "investor")
    assert founder_decision is not None
    assert investor is not None

    # Both records coexist independently (roadmap 8.3) — neither is overwritten,
    # invalidated, or reconciled by the Planner (ADR-023).
    assert founder_decision.record_status == RecordStatus.CURRENT
    assert investor.record_status == RecordStatus.CURRENT
    assert founder_decision.payload.recommendation["decision"] == (
        "Target marketplace operators directly."
    )
    assert investor.payload.recommendation["alignment"] == AlignmentLevel.PARTIAL.value
    assert len(investor.payload.recommendation["alignment_reasons"]) == 2

    # Investor's provenance shows it read Founder Decision as one more source, not
    # that Founder Decision's record was mutated or the Planner picked a winner.
    assert investor.provenance.source_versions["founder_decision"] == founder_decision.version

    assert find_stale_regions(repo, engagement.id) == []
