from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from founders_copilot.shared.enums import EventType, PlannerState, RecordStatus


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
