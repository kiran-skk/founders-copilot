from datetime import UTC, datetime
from typing import Any, Final
from uuid import UUID

from pydantic import BaseModel, Field

from founders_copilot.core.repository import StrategyGraphRepository
from founders_copilot.shared.enums import AgentStatus, EventType, PlannerState
from founders_copilot.shared.strategy_graph import StrategyGraphRecord

SECTION_ORDER: Final[tuple[str, ...]] = (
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
    "red_team",
)


class RegionProjection(BaseModel):
    """A deterministic projection of one region's CURRENT record — never a
    superseded value, never a synthesized guess when absent (ADR-026)."""

    region: str
    available: bool
    status: AgentStatus | None = None
    confidence: int | None = None
    facts: dict[str, Any] | None = None
    recommendation: dict[str, Any] | None = None
    assumptions: list[str] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)
    version: int | None = None


class ExecutiveSummaryProjection(BaseModel):
    """A fixed excerpt of specific fields that already exist verbatim elsewhere
    in the graph — a projection, not a synthesis (docs/report_generator.md §3)."""

    founder_decision: str | None = None
    founder_expected_upside: str | None = None
    investor_alignment: str | None = None
    investor_read: str | None = None
    gtm_summary: str | None = None


class ProjectionMetadata(BaseModel):
    generated_at: datetime
    engagement_id: UUID
    planner_state: PlannerState
    graph_version: int
    report_version: int


class ReportProjection(BaseModel):
    """Renderer-agnostic report data (docs/report_generator.md §1). Holds
    structured data only — never a rendered fragment of any format."""

    metadata: ProjectionMetadata
    company_name: str
    executive_summary: ExecutiveSummaryProjection
    sections: list[RegionProjection]


def _project_region(region: str, record: StrategyGraphRecord | None) -> RegionProjection:
    if record is None:
        return RegionProjection(region=region, available=False)
    return RegionProjection(
        region=region,
        available=True,
        status=record.payload.status,
        confidence=record.payload.confidence,
        facts=record.payload.facts,
        recommendation=record.payload.recommendation,
        assumptions=record.payload.assumptions,
        open_questions=record.payload.open_questions,
        version=record.version,
    )


def _build_executive_summary(
    current: dict[str, StrategyGraphRecord],
) -> ExecutiveSummaryProjection:
    founder_decision = current.get("founder_decision")
    investor = current.get("investor")
    gtm_strategy = current.get("gtm_strategy")
    return ExecutiveSummaryProjection(
        founder_decision=(
            founder_decision.payload.recommendation.get("decision") if founder_decision else None
        ),
        founder_expected_upside=(
            founder_decision.payload.recommendation.get("expected_upside")
            if founder_decision
            else None
        ),
        investor_alignment=(
            investor.payload.recommendation.get("alignment") if investor else None
        ),
        investor_read=(
            investor.payload.recommendation.get("investment_read") if investor else None
        ),
        gtm_summary=(
            gtm_strategy.payload.recommendation.get("gtm_summary") if gtm_strategy else None
        ),
    )


def build_projection(
    repository: StrategyGraphRepository,
    engagement_id: UUID,
    *,
    now: datetime | None = None,
) -> ReportProjection:
    """Assembles a `ReportProjection` from CURRENT Strategy Graph records only —
    plain code, no LLM call (ADR-003, ADR-026). Section order is always
    `SECTION_ORDER`, independent of `repository.get_all_current()`'s storage
    order (docs/report_generator.md §6). `now` is injectable so callers (tests)
    can hold `generated_at` fixed rather than comparing timestamps that would
    trivially differ between two calls.
    """
    engagement = repository.get_engagement(engagement_id)
    current = repository.get_all_current(engagement_id)
    events = repository.get_events(engagement_id)
    report_version = sum(1 for e in events if e.event_type == EventType.REPORT_GENERATED) + 1

    sections = [_project_region(region, current.get(region)) for region in SECTION_ORDER]
    executive_summary = _build_executive_summary(current)

    metadata = ProjectionMetadata(
        generated_at=now or datetime.now(UTC),
        engagement_id=engagement_id,
        planner_state=engagement.current_planner_state,
        graph_version=engagement.graph_version,
        report_version=report_version,
    )
    return ReportProjection(
        metadata=metadata,
        company_name=engagement.company_name,
        executive_summary=executive_summary,
        sections=sections,
    )
