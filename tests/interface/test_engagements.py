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


def test_create_engagement_seeds_founder_input(
    client: TestClient, repo: SqliteStrategyGraphRepository
) -> None:
    response = client.post(
        "/engagements",
        json={"company_name": "Stripe", "founder_brief": "A payments API for marketplaces."},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["company_name"] == "Stripe"
    assert body["status"] == "draft"

    engagement_id = uuid.UUID(body["engagement_id"])
    founder_input = repo.get_current(engagement_id, "founder_input")
    assert founder_input is not None
    assert founder_input.payload.facts["raw_input"] == "A payments API for marketplaces."


def test_get_engagement_returns_created_engagement(
    client: TestClient, repo: SqliteStrategyGraphRepository
) -> None:
    create_response = client.post(
        "/engagements", json={"company_name": "Stripe", "founder_brief": "x"}
    )
    engagement_id = create_response.json()["engagement_id"]

    response = client.get(f"/engagements/{engagement_id}")

    assert response.status_code == 200
    assert response.json()["engagement_id"] == engagement_id
    assert response.json()["company_name"] == "Stripe"


def test_get_unknown_engagement_is_404(client: TestClient) -> None:
    response = client.get(f"/engagements/{uuid.uuid4()}")
    assert response.status_code == 404
