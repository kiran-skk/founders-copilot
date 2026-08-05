import uuid
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from founders_copilot.interface.app import app
from founders_copilot.interface.dependencies import get_repository
from founders_copilot.memory.sqlite_repository import SqliteStrategyGraphRepository


@pytest.fixture
def repo() -> SqliteStrategyGraphRepository:
    return SqliteStrategyGraphRepository(":memory:", check_same_thread=False)


@pytest.fixture
def client(repo: SqliteStrategyGraphRepository) -> Iterator[TestClient]:
    app.dependency_overrides[get_repository] = lambda: repo
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_planner_status_for_fresh_engagement(
    client: TestClient, repo: SqliteStrategyGraphRepository
) -> None:
    engagement = repo.create_engagement("Stripe")

    response = client.get(f"/engagements/{engagement.id}/planner")

    assert response.status_code == 200
    body = response.json()
    assert body["engagement_id"] == str(engagement.id)
    assert body["status"] == "draft"
    assert body["stale_regions"] == []


def test_planner_status_for_unknown_engagement_is_404(client: TestClient) -> None:
    response = client.get(f"/engagements/{uuid.uuid4()}/planner")
    assert response.status_code == 404
