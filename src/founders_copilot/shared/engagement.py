from datetime import UTC, datetime
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from founders_copilot.shared.enums import EngagementStatus, PlannerState, RunStatus


class Engagement(BaseModel):
    """The tenancy boundary for a founder's GTM work (Phase 5, ADR-008)."""

    id: UUID = Field(default_factory=uuid4)
    company_name: str
    status: EngagementStatus = EngagementStatus.DRAFT
    current_planner_state: PlannerState = PlannerState.DISPATCH
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    graph_version: int = 0
    root_founder_input_version: int = 0


class Run(BaseModel):
    """One execution pass within an Engagement — enables comparing Run #1 vs Run #2 (ADR-015)."""

    id: UUID = Field(default_factory=uuid4)
    engagement_id: UUID
    run_number: int
    trigger: str
    status: RunStatus = RunStatus.IN_PROGRESS
    started_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    ended_at: datetime | None = None
