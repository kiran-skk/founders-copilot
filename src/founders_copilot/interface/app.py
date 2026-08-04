from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from founders_copilot.core.dependency_graph import find_stale_regions
from founders_copilot.interface.dependencies import get_registry, get_repository
from founders_copilot.interface.schemas import (
    EventSnapshot,
    GraphSnapshot,
    RegionDebugInfo,
    RegionHistoryEntry,
    RegionSnapshot,
)
from founders_copilot.memory.sqlite_repository import SqliteStrategyGraphRepository
from founders_copilot.planner.registry import AgentRegistry

app = FastAPI(title="Founder's Copilot API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/engagement/{engagement_id}/graph", response_model=GraphSnapshot)
def get_engagement_graph(
    engagement_id: UUID,
    repository: SqliteStrategyGraphRepository = Depends(get_repository),
    registry: AgentRegistry = Depends(get_registry),
) -> GraphSnapshot:
    """The Developer Debug View (Milestone 4.5) — browsable via FastAPI's `/docs`."""
    try:
        engagement = repository.get_engagement(engagement_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Engagement not found") from exc

    # founder_input is written directly by the interface layer, not an agent, so it
    # has no entry in the registry's writer_map — included explicitly here.
    known_regions = {"founder_input"} | set(registry.writer_map())
    regions = []
    for region in sorted(known_regions):
        history = repository.get_history(engagement_id, region)
        current = repository.get_current(engagement_id, region)
        regions.append(
            RegionDebugInfo(
                region=region,
                current=(
                    RegionSnapshot(
                        version=current.version,
                        record_status=current.record_status,
                        confidence=current.payload.confidence,
                    )
                    if current is not None
                    else None
                ),
                history=[
                    RegionHistoryEntry(
                        version=r.version,
                        record_status=r.record_status,
                        confidence=r.payload.confidence,
                    )
                    for r in history
                ],
            )
        )

    events = [
        EventSnapshot(
            event_type=e.event_type,
            timestamp=e.timestamp,
            agent=e.agent,
            planner_state=e.planner_state,
            message=e.message,
        )
        for e in repository.get_events(engagement_id)
    ]

    return GraphSnapshot(
        engagement_id=engagement.id,
        planner_state=engagement.current_planner_state,
        regions=regions,
        stale_regions=find_stale_regions(repository, engagement_id),
        capability_graph=registry.capability_graph(),
        events=events,
    )
