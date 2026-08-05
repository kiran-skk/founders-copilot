import uuid
from collections.abc import Iterator
from uuid import UUID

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


def _seed_research(repo: SqliteStrategyGraphRepository, engagement_id: UUID) -> None:
    run = repo.create_run(engagement_id, "initial")
    provenance = Provenance(
        created_by_agent="research", agent_manifest_version="1.0", run_id=run.id
    )
    output = AgentOutput(
        status=AgentStatus.SUCCESS,
        confidence=85,
        confidence_reason="x",
        facts={"market_summary": "A niche market."},
    )
    record = repo.create_candidate(engagement_id, "research", output, provenance)
    repo.promote_record(record.record_id)


def test_report_defaults_to_markdown(
    client: TestClient, repo: SqliteStrategyGraphRepository
) -> None:
    engagement = repo.create_engagement("Stripe")
    _seed_research(repo, engagement.id)

    response = client.get(f"/engagements/{engagement.id}/report")

    assert response.status_code == 200
    assert "text/plain" in response.headers["content-type"]
    assert "Stripe — GTM Strategy Report" in response.text
    assert "A niche market." in response.text
    assert "Not available" in response.text  # every region besides research is missing


def test_report_pdf_format(client: TestClient, repo: SqliteStrategyGraphRepository) -> None:
    engagement = repo.create_engagement("Stripe")
    _seed_research(repo, engagement.id)

    response = client.get(f"/engagements/{engagement.id}/report?format=pdf")

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")


def test_unknown_engagement_is_404_not_a_crash(client: TestClient) -> None:
    # build_projection() calls repository.get_engagement(), which raises
    # KeyError for an unknown ID — the route must map that to 404, not let it
    # propagate as an unhandled 500 (the actual bug this test guards against,
    # found via real-backend verification during Phase B, not by inspection).
    response = client.get(f"/engagements/{uuid.uuid4()}/report")
    assert response.status_code == 404
