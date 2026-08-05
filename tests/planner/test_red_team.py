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
from founders_copilot.agents.red_team.schemas import (
    Issue,
    RedTeamFacts,
    RedTeamOutput,
    RedTeamRecommendation,
)
from founders_copilot.agents.research.schemas import ResearchFacts, ResearchOutput
from founders_copilot.core.repository import StrategyGraphRepository
from founders_copilot.memory.sqlite_repository import SqliteStrategyGraphRepository
from founders_copilot.planner.planner import Planner
from founders_copilot.planner.registry import build_default_registry
from founders_copilot.shared.agent_output import AgentOutput
from founders_copilot.shared.enums import AgentStatus, EngagementStatus, EventType, IssueSeverity
from founders_copilot.shared.strategy_graph import Provenance

T = TypeVar("T", bound=BaseModel)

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


def _pricing_output(price_point: str, reason: str) -> PricingOutput:
    return PricingOutput(
        status=AgentStatus.SUCCESS,
        confidence=75,
        confidence_reason=reason,
        facts=PricingFacts(
            pricing_model="usage-based", comparable_price_points=["IncumbentPay: premium-priced"]
        ),
        recommendation=PricingRecommendation(
            recommended_price_point=price_point,
            pricing_rationale="Undercuts IncumbentPay while matching marketplace volume.",
        ),
    )


def _queue_full_chain_through_investor(provider: _FakeLLMProvider) -> None:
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
    provider.queue(_pricing_output("$0.30 per transaction", "initial"))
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
    provider.queue(
        FounderDecisionOutput(
            status=AgentStatus.SUCCESS,
            confidence=75,
            confidence_reason="x",
            facts=FounderDecisionFacts(required_capabilities=["Payments compliance expertise"]),
            recommendation=FounderDecisionRecommendation(
                decision="Target marketplace operators directly.",
                why=["Highest pain intensity"],
                expected_upside="Category-defining position in marketplace payouts.",
                expected_downside="Slower expansion outside the marketplace niche.",
                decision_horizon="12 months",
                revisit_if=["CAC exceeds 3x the transaction margin"],
            ),
        )
    )
    provider.queue(
        InvestorOutput(
            status=AgentStatus.SUCCESS,
            confidence=65,
            confidence_reason="x",
            facts=InvestorFacts(capital_risks=[], market_risks=[]),
            recommendation=InvestorRecommendation(
                investment_read="Promising, well-evidenced wedge.",
                alignment=AlignmentLevel.FULL,
                alignment_reasons=["Agrees with the segment, pricing, and GTM motion chosen"],
            ),
        )
    )


async def test_red_team_clean_bill_does_not_escalate() -> None:
    repo = SqliteStrategyGraphRepository(":memory:")
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    _seed_founder_input(repo, engagement.id, run.id, "A payments API for marketplaces.")

    provider = _FakeLLMProvider()
    _queue_full_chain_through_investor(provider)
    provider.queue(
        RedTeamOutput(
            status=AgentStatus.SUCCESS,
            confidence=88,
            confidence_reason="x",
            facts=RedTeamFacts(issues_found=[]),
            recommendation=RedTeamRecommendation(
                overall_verdict="Chain is internally consistent.", proceed_to_report=True
            ),
        )
    )

    planner = Planner(repo, provider, build_default_registry())
    await planner.run_sequence(engagement.id, run.id, _FULL_CHAIN)
    red_team_record = await planner.resolve_red_team(engagement.id, run.id)

    assert red_team_record.payload.recommendation["proceed_to_report"] is True
    assert red_team_record.record_status.value == "current"

    engagement_after = repo.get_engagement(engagement.id)
    assert engagement_after.status != EngagementStatus.AWAITING_FOUNDER_INPUT

    event_types = {e.event_type for e in repo.get_events(engagement.id)}
    assert EventType.FOUNDER_INPUT_REQUESTED not in event_types
    assert EventType.RETRY_TRIGGERED not in event_types


async def test_red_team_blocking_issue_exhausts_retries_and_escalates() -> None:
    repo = SqliteStrategyGraphRepository(":memory:")
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    _seed_founder_input(repo, engagement.id, run.id, "A payments API for marketplaces.")

    provider = _FakeLLMProvider()
    _queue_full_chain_through_investor(provider)

    def _blocking_review(reason: str) -> RedTeamOutput:
        return RedTeamOutput(
            status=AgentStatus.SUCCESS,
            confidence=80,
            confidence_reason=reason,
            facts=RedTeamFacts(
                issues_found=[
                    Issue(
                        target_region="pricing",
                        target_field="recommendation",
                        severity=IssueSeverity.BLOCKING,
                        evidence=(
                            "Pricing assumes a segment ICP Scoring never confidently selected."
                        ),
                        suggested_reruns=["pricing"],
                    )
                ]
            ),
            recommendation=RedTeamRecommendation(
                overall_verdict="Pricing contradicts ICP Scoring.", proceed_to_report=False
            ),
        )

    # pricing's manifest max_retries is 2 (default) — Red Team checks 3 times
    # total (1 initial + 2 re-checks after each retry), pricing is retried
    # exactly twice, and the 3rd check's still-blocking result triggers escalation.
    provider.queue(_blocking_review("v1"))
    provider.queue(_pricing_output("$0.25 per transaction", "retry 1"))
    provider.queue(_blocking_review("v2"))
    provider.queue(_pricing_output("$0.20 per transaction", "retry 2"))
    provider.queue(_blocking_review("v3"))

    planner = Planner(repo, provider, build_default_registry())
    await planner.run_sequence(engagement.id, run.id, _FULL_CHAIN)
    red_team_record = await planner.resolve_red_team(engagement.id, run.id)

    assert red_team_record.payload.recommendation["proceed_to_report"] is False

    # Retry count respects max_retries: pricing was dispatched 3 times total
    # (1 initial + 2 retries), never a 4th, and no queued response was left unused.
    pricing_history = repo.get_history(engagement.id, "pricing")
    assert len(pricing_history) == 3
    assert [r.version for r in pricing_history] == [1, 2, 3]

    # Strategy Graph stays append-only: every intermediate record is still
    # queryable, none deleted, exactly one CURRENT per region.
    assert pricing_history[-1].record_status.value == "current"
    assert {r.record_status.value for r in pricing_history[:-1]} == {"superseded"}
    red_team_history = repo.get_history(engagement.id, "red_team")
    assert len(red_team_history) == 3

    # No infinite loop: escalation actually happened rather than looping forever.
    engagement_after = repo.get_engagement(engagement.id)
    assert engagement_after.status == EngagementStatus.AWAITING_FOUNDER_INPUT

    events_list = repo.get_events(engagement.id)
    retry_events = [e for e in events_list if e.event_type == EventType.RETRY_TRIGGERED]
    escalation_events = [
        e for e in events_list if e.event_type == EventType.FOUNDER_INPUT_REQUESTED
    ]
    assert len(retry_events) == 2
    assert len(escalation_events) == 1
