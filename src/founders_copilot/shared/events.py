from datetime import UTC, datetime
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from founders_copilot.shared.enums import EventType, PlannerState


class Event(BaseModel):
    """Append-only narration of a state transition (ADR-010).

    Records remain the source of truth; Events exist for timeline UI, debugging,
    and replay — they are never replayed to derive current state.
    """

    id: UUID = Field(default_factory=uuid4)
    engagement_id: UUID
    run_id: UUID
    event_type: EventType
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    agent: str | None = None
    record_id: UUID | None = None
    planner_state: PlannerState | None = None
    message: str
