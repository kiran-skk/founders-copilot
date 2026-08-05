import uuid
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from founders_copilot.interface.app import app
from founders_copilot.interface.dependencies import get_repository
from founders_copilot.memory.sqlite_repository import SqliteStrategyGraphRepository
from founders_copilot.shared.agent_output import AgentOutput
from founders_copilot.shared.enums import AgentStatus
from founders_copilot.shared.strategy_graph import Provenance


@pytest.fixture
def repo() -> SqliteStrategyGraphRepository:
    # FastAPI's TestClient runs sync endpoints in a worker thread, so this connection
    # must tolerate cross-thread use just like the app's own singleton does.
    return SqliteStrategyGraphRepository(":memory:", check_same_thread=False)


@pytest.fixture
def client(repo: SqliteStrategyGraphRepository) -> Iterator[TestClient]:
    app.dependency_overrides[get_repository] = lambda: repo
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_graph_snapshot_for_unknown_engagement_is_404(client: TestClient) -> None:
    response = client.get(f"/engagements/{uuid.uuid4()}/graph")
    assert response.status_code == 404


def test_graph_snapshot_reflects_current_records(
    client: TestClient, repo: SqliteStrategyGraphRepository
) -> None:
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    provenance = Provenance(
        created_by_agent="research", agent_manifest_version="1.0", run_id=run.id
    )
    output = AgentOutput(status=AgentStatus.SUCCESS, confidence=88, confidence_reason="x")
    record = repo.create_candidate(engagement.id, "research", output, provenance)
    repo.promote_record(record.record_id)

    response = client.get(f"/engagements/{engagement.id}/graph")

    assert response.status_code == 200
    body = response.json()
    assert body["engagement_id"] == str(engagement.id)

    regions_by_name = {r["region"]: r for r in body["regions"]}
    # Every known region shows up (founder_input + every registered agent's writes),
    # even ones with no data yet.
    assert set(regions_by_name) >= {"founder_input", "research", "product"}
    assert regions_by_name["research"]["current"] == {
        "version": 1,
        "record_status": "current",
        "confidence": 88,
    }
    assert regions_by_name["research"]["history"] == [
        {"version": 1, "record_status": "current", "confidence": 88}
    ]
    assert regions_by_name["founder_input"]["current"] is None
    assert body["stale_regions"] == []
    assert body["capability_graph"]["product"] == ["founder_input", "research"]
