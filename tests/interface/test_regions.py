import uuid
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from founders_copilot.interface.app import app
from founders_copilot.interface.dependencies import get_repository
from founders_copilot.memory.sqlite_repository import SqliteStrategyGraphRepository
from founders_copilot.shared.agent_output import AgentOutput, ReasoningStep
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
        confidence_reason="Well-documented market with multiple corroborating sources.",
        assumptions=["Market size estimates are current as of this year."],
        open_questions=["How price-sensitive is the smallest segment?"],
        reasoning=[
            ReasoningStep(
                statement="The market is large enough to support a focused entrant.",
                evidence=["Industry report cites $2B TAM.", "Three comparable exits since 2023."],
                confidence=80,
            )
        ],
        source_versions={"founder_input": 1},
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
    assert (
        body["confidence_reason"]
        == "Well-documented market with multiple corroborating sources."
    )
    assert body["assumptions"] == ["Market size estimates are current as of this year."]
    assert body["open_questions"] == ["How price-sensitive is the smallest segment?"]
    assert body["reasoning"] == [
        {
            "statement": "The market is large enough to support a focused entrant.",
            "evidence": ["Industry report cites $2B TAM.", "Three comparable exits since 2023."],
            "confidence": 80,
        }
    ]
    assert body["source_versions"] == {"founder_input": 1}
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
    assert body["confidence_reason"] is None
    assert body["assumptions"] == []
    assert body["open_questions"] == []
    assert body["reasoning"] == []
    assert body["source_versions"] == {}
    assert body["history"] == []


def test_unknown_engagement_is_404_not_an_unavailable_region(client: TestClient) -> None:
    # Distinct from the case above: a real engagement with an unpopulated
    # region is a legitimate 200/available=False. An engagement that doesn't
    # exist at all must not be silently indistinguishable from that —
    # get_current/get_history return None/[] for any engagement_id without
    # checking it exists, so ApplicationService.get_region checks first.
    response = client.get(f"/engagements/{uuid.uuid4()}/regions/research")
    assert response.status_code == 404
