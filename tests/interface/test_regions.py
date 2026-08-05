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
    return SqliteStrategyGraphRepository(":memory:", check_same_thread=False)


@pytest.fixture
def client(repo: SqliteStrategyGraphRepository) -> Iterator[TestClient]:
    app.dependency_overrides[get_repository] = lambda: repo
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_available_region_returns_current_facts_and_history(
    client: TestClient, repo: SqliteStrategyGraphRepository
) -> None:
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    provenance = Provenance(
        created_by_agent="research", agent_manifest_version="1.0", run_id=run.id
    )
    output = AgentOutput(
        status=AgentStatus.SUCCESS,
        confidence=85,
        confidence_reason="x",
        facts={"market_summary": "A niche market."},
    )
    record = repo.create_candidate(engagement.id, "research", output, provenance)
    repo.promote_record(record.record_id)

    response = client.get(f"/engagements/{engagement.id}/regions/research")

    assert response.status_code == 200
    body = response.json()
    assert body["region"] == "research"
    assert body["available"] is True
    assert body["current"] == {"version": 1, "record_status": "current", "confidence": 85}
    assert body["facts"] == {"market_summary": "A niche market."}
    assert len(body["history"]) == 1


def test_missing_region_is_unavailable_not_404(
    client: TestClient, repo: SqliteStrategyGraphRepository
) -> None:
    engagement = repo.create_engagement("Stripe")

    response = client.get(f"/engagements/{engagement.id}/regions/pricing")

    assert response.status_code == 200
    body = response.json()
    assert body["available"] is False
    assert body["current"] is None
    assert body["facts"] is None
    assert body["history"] == []
