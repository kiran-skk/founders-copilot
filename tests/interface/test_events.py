import uuid
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from founders_copilot.core import lifecycle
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


def test_events_reflect_lifecycle_activity(
    client: TestClient, repo: SqliteStrategyGraphRepository
) -> None:
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    provenance = Provenance(
        created_by_agent="research", agent_manifest_version="1.0", run_id=run.id
    )
    output = AgentOutput(status=AgentStatus.SUCCESS, confidence=85, confidence_reason="x")
    # core/lifecycle.py's wrappers are what actually emit events — calling the
    # repository directly (as most other interface tests do for brevity) skips
    # that and would leave this test asserting against an empty event log.
    record = lifecycle.record_agent_output(
        repo, engagement.id, run.id, "research", output, provenance
    )
    lifecycle.accept_candidate(repo, run.id, record)

    response = client.get(f"/engagements/{engagement.id}/events")

    assert response.status_code == 200
    event_types = [e["event_type"] for e in response.json()]
    assert "record_candidate_created" in event_types
    assert "record_promoted" in event_types


def test_events_for_engagement_with_no_activity_is_empty(
    client: TestClient, repo: SqliteStrategyGraphRepository
) -> None:
    engagement = repo.create_engagement("Stripe")

    response = client.get(f"/engagements/{engagement.id}/events")

    assert response.status_code == 200
    assert response.json() == []


def test_unknown_engagement_is_404_not_an_empty_event_list(client: TestClient) -> None:
    # Distinct from the case above: a real engagement with no activity yet is
    # a legitimate 200/[]. An engagement that doesn't exist at all must not be
    # silently indistinguishable from that — repository.get_events() returns
    # [] for any engagement_id without checking it exists, so
    # ApplicationService.get_events checks first.
    response = client.get(f"/engagements/{uuid.uuid4()}/events")
    assert response.status_code == 404
