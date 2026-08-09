import uuid
from collections.abc import Iterator
from typing import TypeVar

import pytest
from fastapi.testclient import TestClient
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
    RedTeamFacts,
    RedTeamOutput,
    RedTeamRecommendation,
)
from founders_copilot.agents.research.schemas import ResearchFacts, ResearchOutput
from founders_copilot.core.validation import ResponseValidationError
from founders_copilot.interface.app import app
from founders_copilot.interface.dependencies import get_repository, get_service
from founders_copilot.interface.service import ApplicationService, LLMProviderUnavailableError
from founders_copilot.memory.sqlite_repository import SqliteStrategyGraphRepository
from founders_copilot.planner.registry import build_default_registry
from founders_copilot.shared.agent_output import AgentOutput
from founders_copilot.shared.enums import AgentStatus
from founders_copilot.shared.strategy_graph import Provenance

T = TypeVar("T", bound=BaseModel)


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


def _dim(score: int, rationale: str = "x") -> DimensionScore:
    return DimensionScore(raw_score=score, rationale=rationale)


def _queue_full_chain(provider: _FakeLLMProvider) -> None:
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


@pytest.fixture
def repo() -> SqliteStrategyGraphRepository:
    return SqliteStrategyGraphRepository(":memory:", check_same_thread=False)


@pytest.fixture
def client(repo: SqliteStrategyGraphRepository) -> Iterator[TestClient]:
    app.dependency_overrides[get_repository] = lambda: repo
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_run_dispatches_the_full_chain_and_resolves_red_team(
    client: TestClient, repo: SqliteStrategyGraphRepository
) -> None:
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    output = AgentOutput(
        status=AgentStatus.SUCCESS,
        confidence=100,
        confidence_reason="Provided directly by the founder",
        facts={"raw_input": "A payments API for marketplaces."},
    )
    provenance = Provenance(created_by_agent="founder", agent_manifest_version="n/a", run_id=run.id)
    record = repo.create_candidate(engagement.id, "founder_input", output, provenance)
    repo.promote_record(record.record_id)

    provider = _FakeLLMProvider()
    _queue_full_chain(provider)
    app.dependency_overrides[get_service] = lambda: ApplicationService(
        repo, build_default_registry(), lambda: provider
    )

    response = client.post(f"/engagements/{engagement.id}/run")

    assert response.status_code == 200
    body = response.json()
    assert body["dispatched_regions"] == [
        {"region": "research", "status": "success"},
        {"region": "product", "status": "success"},
        {"region": "customer_discovery", "status": "success"},
        {"region": "competitive_intel", "status": "success"},
        {"region": "icp_scoring", "status": "success"},
        {"region": "pricing", "status": "success"},
        {"region": "messaging", "status": "success"},
        {"region": "gtm_strategy", "status": "success"},
        {"region": "founder_decision", "status": "success"},
        {"region": "investor", "status": "success"},
    ]
    assert body["red_team_verdict"] == "Chain is internally consistent."
    assert body["proceed_to_report"] is True
    assert body["stale_regions"] == []


def test_run_halted_by_a_critical_agent_reports_its_own_status_not_success(
    client: TestClient, repo: SqliteStrategyGraphRepository
) -> None:
    """Regression test for the dispatched_regions bug found during the UI
    audit: the frontend was rendering every entry as "success" regardless of
    outcome, because the DTO carried only region names. A halted run's last
    dispatched region is the one that *didn't* succeed — this asserts the
    API actually reports that correctly, so the frontend has something true
    to render."""
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    output = AgentOutput(
        status=AgentStatus.SUCCESS,
        confidence=100,
        confidence_reason="Provided directly by the founder",
        facts={"raw_input": "A payments API for marketplaces."},
    )
    provenance = Provenance(created_by_agent="founder", agent_manifest_version="n/a", run_id=run.id)
    record = repo.create_candidate(engagement.id, "founder_input", output, provenance)
    repo.promote_record(record.record_id)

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
            status=AgentStatus.LOW_CONFIDENCE,
            confidence=20,
            confidence_reason="Not enough signal to size the opportunity confidently.",
            facts=ProductFacts(product_summary="Unclear.", category="fintech infra"),
            recommendation=ProductRecommendation(value_proposition="Unclear."),
        )
    )
    app.dependency_overrides[get_service] = lambda: ApplicationService(
        repo, build_default_registry(), lambda: provider
    )

    response = client.post(f"/engagements/{engagement.id}/run")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "awaiting_founder_input"
    assert body["dispatched_regions"] == [
        {"region": "research", "status": "success"},
        {"region": "product", "status": "retry"},
    ]
    assert body["red_team_verdict"] is None
    assert body["proceed_to_report"] is None


def test_run_for_unknown_engagement_is_404(client: TestClient) -> None:
    provider = _FakeLLMProvider()
    app.dependency_overrides[get_service] = lambda: ApplicationService(
        SqliteStrategyGraphRepository(":memory:", check_same_thread=False),
        build_default_registry(),
        lambda: provider,
    )

    response = client.post(f"/engagements/{uuid.uuid4()}/run")

    assert response.status_code == 404


def test_run_without_a_configured_llm_provider_is_503(
    client: TestClient, repo: SqliteStrategyGraphRepository
) -> None:
    engagement = repo.create_engagement("Stripe")

    # The real factory (interface/dependencies.py's get_llm_provider) raises
    # LLMProviderUnavailableError directly when ANTHROPIC_API_KEY is unset —
    # ApplicationService.run_engagement() no longer catches-and-rewraps a
    # generic exception here (it did once, but AsyncAnthropic doesn't
    # actually raise at construction time, only deep inside the first real
    # request — see dependencies.py's docstring). This fake mirrors the real
    # factory's actual contract, not a prior incorrect assumption about it.
    def _unavailable_provider() -> _FakeLLMProvider:
        raise LLMProviderUnavailableError(
            "ANTHROPIC_API_KEY is not configured; agent dispatch is unavailable."
        )

    app.dependency_overrides[get_service] = lambda: ApplicationService(
        repo, build_default_registry(), _unavailable_provider
    )

    response = client.post(f"/engagements/{engagement.id}/run")

    assert response.status_code == 503


def test_run_only_redispatches_regions_that_still_need_it(
    client: TestClient, repo: SqliteStrategyGraphRepository
) -> None:
    """Regression test: a Run on an engagement that already has some regions
    successfully promoted must not re-call the LLM for them again — found
    live via a production benchmark where a single engagement's already-
    successful `research`/`product` were fully recomputed on every one of 8
    Run attempts, multiplying real API cost with no benefit. `research` and
    `product` are seeded here as already-current and not stale; only a
    `customer_discovery` response is queued on the fake provider, so if
    either of the seeded regions were (incorrectly) re-dispatched, the fake
    provider's own assertion ("no queued response for ...") would fail this
    test with a clear signal of the regression."""
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")

    founder_output = AgentOutput(
        status=AgentStatus.SUCCESS,
        confidence=100,
        confidence_reason="Provided directly by the founder",
        facts={"raw_input": "A payments API for marketplaces."},
    )
    founder_provenance = Provenance(
        created_by_agent="founder", agent_manifest_version="n/a", run_id=run.id
    )
    founder_record = repo.create_candidate(
        engagement.id, "founder_input", founder_output, founder_provenance
    )
    repo.promote_record(founder_record.record_id)

    research_output = ResearchOutput(
        status=AgentStatus.SUCCESS,
        confidence=85,
        confidence_reason="x",
        facts=ResearchFacts(market_summary="Marketplace payments is a distinct niche."),
    )
    research_provenance = Provenance(
        created_by_agent="research",
        agent_manifest_version="1",
        run_id=run.id,
        source_versions={"founder_input": 1},
    )
    research_record = repo.create_candidate(
        engagement.id, "research", research_output, research_provenance
    )
    repo.promote_record(research_record.record_id)

    product_output = ProductOutput(
        status=AgentStatus.SUCCESS,
        confidence=80,
        confidence_reason="x",
        facts=ProductFacts(
            product_summary="A payments API for marketplaces.", category="fintech infra"
        ),
        recommendation=ProductRecommendation(value_proposition="Marketplace-native payouts."),
    )
    product_provenance = Provenance(
        created_by_agent="product",
        agent_manifest_version="1",
        run_id=run.id,
        source_versions={"founder_input": 1, "research": 1},
    )
    product_record = repo.create_candidate(
        engagement.id, "product", product_output, product_provenance
    )
    repo.promote_record(product_record.record_id)

    provider = _FakeLLMProvider()
    provider.queue(
        CustomerDiscoveryOutput(
            status=AgentStatus.LOW_CONFIDENCE,
            confidence=30,
            confidence_reason="Not enough signal.",
            facts=CustomerDiscoveryFacts(segments=[]),
            recommendation=CustomerDiscoveryRecommendation(most_promising_segment="Unclear"),
        )
    )
    app.dependency_overrides[get_service] = lambda: ApplicationService(
        repo, build_default_registry(), lambda: provider
    )

    response = client.post(f"/engagements/{engagement.id}/run")

    assert response.status_code == 200
    body = response.json()
    assert body["dispatched_regions"] == [
        {"region": "customer_discovery", "status": "retry"},
    ]


def test_run_response_validation_failure_does_not_leak_raw_pydantic_error(
    client: TestClient, repo: SqliteStrategyGraphRepository
) -> None:
    """Regression test: a schema-validation failure that exhausts its
    retries must return a clean, user-appropriate error message, not the
    raw Pydantic ValidationError dump (field names, a pydantic.dev docs
    link) — found live via a production benchmark where this text was
    rendered verbatim in the UI."""
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    output = AgentOutput(
        status=AgentStatus.SUCCESS,
        confidence=100,
        confidence_reason="Provided directly by the founder",
        facts={"raw_input": "A payments API for marketplaces."},
    )
    provenance = Provenance(created_by_agent="founder", agent_manifest_version="n/a", run_id=run.id)
    record = repo.create_candidate(engagement.id, "founder_input", output, provenance)
    repo.promote_record(record.record_id)

    class _AlwaysInvalidProvider:
        async def generate(self, *, system_prompt, user_message, response_model):  # type: ignore[no-untyped-def]
            # Every call returns content that can never validate against
            # response_model, exhausting _generate_with_retry's bounded
            # retries and propagating a ResponseValidationError up to the
            # route, same as the real, live failure mode this regression
            # test targets.
            raise ResponseValidationError(response_model, "{}", "5 validation errors")

    app.dependency_overrides[get_service] = lambda: ApplicationService(
        repo, build_default_registry(), lambda: _AlwaysInvalidProvider()
    )

    response = client.post(f"/engagements/{engagement.id}/run")

    assert response.status_code == 502
    detail = response.json()["detail"]
    assert "pydantic.dev" not in detail
    assert "validation error" not in detail.lower()
    assert "Please try again" in detail
