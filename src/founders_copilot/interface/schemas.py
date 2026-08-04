from uuid import UUID

from pydantic import BaseModel

from founders_copilot.shared.enums import PlannerState, RecordStatus


class RegionSnapshot(BaseModel):
    region: str
    version: int
    record_status: RecordStatus
    confidence: int


class GraphSnapshot(BaseModel):
    """Response for the Memory Inspector API (Milestone 2.6).

    Does not yet include a dependency graph — that's added in Milestone 4 once
    `core/dependency_graph.py` exists to compute one (see roadmap.md).
    """

    engagement_id: UUID
    planner_state: PlannerState
    regions: list[RegionSnapshot]
