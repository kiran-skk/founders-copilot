import pytest

from founders_copilot.memory.sqlite_repository import SqliteStrategyGraphRepository
from founders_copilot.shared.agent_output import AgentOutput
from founders_copilot.shared.enums import AgentStatus, RecordStatus
from founders_copilot.shared.strategy_graph import Provenance


@pytest.fixture
def repo() -> SqliteStrategyGraphRepository:
    return SqliteStrategyGraphRepository(":memory:")


def _output(confidence: int = 90) -> AgentOutput:
    return AgentOutput(status=AgentStatus.SUCCESS, confidence=confidence, confidence_reason="x")


def test_create_and_get_engagement(repo: SqliteStrategyGraphRepository) -> None:
    engagement = repo.create_engagement("Stripe")
    fetched = repo.get_engagement(engagement.id)
    assert fetched.id == engagement.id
    assert fetched.company_name == "Stripe"


def test_get_missing_engagement_raises(repo: SqliteStrategyGraphRepository) -> None:
    import uuid

    with pytest.raises(KeyError):
        repo.get_engagement(uuid.uuid4())


def test_create_run_increments_run_number(repo: SqliteStrategyGraphRepository) -> None:
    engagement = repo.create_engagement("Stripe")
    run1 = repo.create_run(engagement.id, "initial")
    run2 = repo.create_run(engagement.id, "founder_retry")
    assert run1.run_number == 1
    assert run2.run_number == 2


def test_candidate_versions_increment_per_region(repo: SqliteStrategyGraphRepository) -> None:
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    provenance = Provenance(
        created_by_agent="research", agent_manifest_version="1.0", run_id=run.id
    )

    v1 = repo.create_candidate(engagement.id, "research", _output(), provenance)
    v2 = repo.create_candidate(engagement.id, "research", _output(), provenance)

    assert v1.version == 1
    assert v2.version == 2
    assert v1.record_id != v2.record_id


def test_promote_supersedes_prior_current(repo: SqliteStrategyGraphRepository) -> None:
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    provenance = Provenance(
        created_by_agent="research", agent_manifest_version="1.0", run_id=run.id
    )

    v1 = repo.create_candidate(engagement.id, "research", _output(), provenance)
    repo.promote_record(v1.record_id)
    v2 = repo.create_candidate(engagement.id, "research", _output(), provenance)
    repo.promote_record(v2.record_id)

    current = repo.get_current(engagement.id, "research")
    assert current is not None
    assert current.record_id == v2.record_id

    history = repo.get_history(engagement.id, "research")
    superseded = next(r for r in history if r.record_id == v1.record_id)
    assert superseded.record_status == RecordStatus.SUPERSEDED


def test_invalidate_record(repo: SqliteStrategyGraphRepository) -> None:
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    provenance = Provenance(
        created_by_agent="research", agent_manifest_version="1.0", run_id=run.id
    )

    v1 = repo.create_candidate(engagement.id, "research", _output(), provenance)
    invalidated = repo.invalidate_record(v1.record_id)

    assert invalidated.record_status == RecordStatus.INVALIDATED
    assert repo.get_current(engagement.id, "research") is None


def test_get_all_current_across_regions(repo: SqliteStrategyGraphRepository) -> None:
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    provenance = Provenance(
        created_by_agent="research", agent_manifest_version="1.0", run_id=run.id
    )

    research = repo.create_candidate(engagement.id, "research", _output(), provenance)
    repo.promote_record(research.record_id)
    product = repo.create_candidate(engagement.id, "product", _output(), provenance)
    repo.promote_record(product.record_id)

    current = repo.get_all_current(engagement.id)
    assert set(current) == {"research", "product"}
