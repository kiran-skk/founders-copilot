from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel

from founders_copilot.shared.enums import (
    DispatchStatus,
    EngagementStatus,
    EventType,
    PlannerState,
    RecordStatus,
)


class RegionSnapshot(BaseModel):
    version: int
    record_status: RecordStatus
    confidence: int


class RegionHistoryEntry(BaseModel):
    version: int
    record_status: RecordStatus
    confidence: int


class RegionDebugInfo(BaseModel):
    region: str
    current: RegionSnapshot | None
    history: list[RegionHistoryEntry]


class EventSnapshot(BaseModel):
    event_type: EventType
    timestamp: datetime
    agent: str | None
    planner_state: PlannerState | None
    message: str


class GraphSnapshot(BaseModel):
    """The Developer Debug View (Milestone 4.5): everything needed to see what the
    Strategy Graph actually contains and why, without building a frontend — this
    is browsable directly through FastAPI's `/docs` Swagger UI.
    """

    engagement_id: UUID
    planner_state: PlannerState
    regions: list[RegionDebugInfo]
    stale_regions: list[str]
    capability_graph: dict[str, list[str]]
    events: list[EventSnapshot]


class CreateEngagementRequest(BaseModel):
    company_name: str
    founder_brief: str


class EngagementSummaryDTO(BaseModel):
    """The Dashboard's DTO (Milestone 11) — never `Engagement` itself, per
    docs/frontend_architecture.md §2a."""

    engagement_id: UUID
    company_name: str
    status: EngagementStatus
    planner_state: PlannerState
    created_at: datetime


class RegionDispatchStatusDTO(BaseModel):
    region: str
    status: DispatchStatus


class RunResultDTO(BaseModel):
    engagement_id: UUID
    status: EngagementStatus
    dispatched_regions: list[RegionDispatchStatusDTO]
    red_team_verdict: str | None
    proceed_to_report: bool | None
    stale_regions: list[str]


class PlannerStatusDTO(BaseModel):
    engagement_id: UUID
    status: EngagementStatus
    planner_state: PlannerState
    stale_regions: list[str]


class ReasoningStepDTO(BaseModel):
    statement: str
    evidence: list[str]
    confidence: int


class RegionDetailDTO(BaseModel):
    """The Strategy Graph page's per-region detail (`GET /regions/{region}`),
    distinct from `reporting/projection.py`'s `RegionProjection` — a sibling
    projection for a different consumer, not a shared one
    (docs/report_generator.md §1).

    confidence_reason/assumptions/open_questions/reasoning/source_versions
    were on `AgentOutput` all along but never exposed here — added for the
    Strategy Graph redesign's information hierarchy (facts, relationships,
    recommendation, risks & open questions, confidence, supporting
    evidence), which needs real fields to render instead of a raw JSON dump
    of just facts/recommendation.
    """

    region: str
    available: bool
    current: RegionSnapshot | None
    facts: dict[str, Any] | None
    recommendation: dict[str, Any] | None
    confidence_reason: str | None
    assumptions: list[str]
    open_questions: list[str]
    reasoning: list[ReasoningStepDTO]
    source_versions: dict[str, int]
    history: list[RegionHistoryEntry]
