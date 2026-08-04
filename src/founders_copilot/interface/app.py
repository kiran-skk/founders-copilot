from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from founders_copilot.interface.dependencies import get_repository
from founders_copilot.interface.schemas import GraphSnapshot, RegionSnapshot
from founders_copilot.memory.sqlite_repository import SqliteStrategyGraphRepository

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
) -> GraphSnapshot:
    try:
        engagement = repository.get_engagement(engagement_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Engagement not found") from exc

    current = repository.get_all_current(engagement_id)
    regions = [
        RegionSnapshot(
            region=region,
            version=record.version,
            record_status=record.record_status,
            confidence=record.payload.confidence,
        )
        for region, record in current.items()
    ]
    return GraphSnapshot(
        engagement_id=engagement.id,
        planner_state=engagement.current_planner_state,
        regions=regions,
    )
