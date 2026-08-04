from founders_copilot.core import lifecycle
from founders_copilot.memory.sqlite_repository import SqliteStrategyGraphRepository
from founders_copilot.shared.agent_output import AgentOutput
from founders_copilot.shared.enums import AgentStatus, EventType, RecordStatus
from founders_copilot.shared.strategy_graph import Provenance


def _output() -> AgentOutput:
    return AgentOutput(status=AgentStatus.SUCCESS, confidence=90, confidence_reason="x")


def test_record_agent_output_creates_candidate_and_event() -> None:
    repo = SqliteStrategyGraphRepository(":memory:")
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    provenance = Provenance(
        created_by_agent="research", agent_manifest_version="1.0", run_id=run.id
    )

    record = lifecycle.record_agent_output(
        repo, engagement.id, run.id, "research", _output(), provenance
    )

    assert record.record_status == RecordStatus.CANDIDATE
    events = repo.get_events(engagement.id)
    assert any(e.event_type == EventType.RECORD_CANDIDATE_CREATED for e in events)


def test_accept_candidate_promotes_and_logs() -> None:
    repo = SqliteStrategyGraphRepository(":memory:")
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    provenance = Provenance(
        created_by_agent="research", agent_manifest_version="1.0", run_id=run.id
    )

    record = lifecycle.record_agent_output(
        repo, engagement.id, run.id, "research", _output(), provenance
    )
    promoted = lifecycle.accept_candidate(repo, run.id, record)

    assert promoted.record_status == RecordStatus.CURRENT
    events = repo.get_events(engagement.id)
    assert any(e.event_type == EventType.RECORD_PROMOTED for e in events)


def test_reject_candidate_invalidates_and_logs() -> None:
    repo = SqliteStrategyGraphRepository(":memory:")
    engagement = repo.create_engagement("Stripe")
    run = repo.create_run(engagement.id, "initial")
    provenance = Provenance(
        created_by_agent="research", agent_manifest_version="1.0", run_id=run.id
    )

    record = lifecycle.record_agent_output(
        repo, engagement.id, run.id, "research", _output(), provenance
    )
    rejected = lifecycle.reject_candidate(repo, run.id, record)

    assert rejected.record_status == RecordStatus.INVALIDATED
    events = repo.get_events(engagement.id)
    assert any(e.event_type == EventType.RECORD_INVALIDATED for e in events)
