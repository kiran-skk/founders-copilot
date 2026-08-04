from uuid import UUID

from founders_copilot.core import events
from founders_copilot.core.repository import StrategyGraphRepository
from founders_copilot.shared.agent_output import AgentOutput
from founders_copilot.shared.enums import EventType
from founders_copilot.shared.strategy_graph import Provenance, StrategyGraphRecord


def record_agent_output(
    repository: StrategyGraphRepository,
    engagement_id: UUID,
    run_id: UUID,
    region: str,
    payload: AgentOutput,
    provenance: Provenance,
) -> StrategyGraphRecord:
    """Persist an agent's output as a CANDIDATE and log it.

    Never promotes — promotion is a separate, explicit Planner decision after its
    own VALIDATE step (ADR-011), not something the write path does automatically.
    """
    record = repository.create_candidate(engagement_id, region, payload, provenance)
    events.emit(
        repository,
        engagement_id,
        run_id,
        EventType.RECORD_CANDIDATE_CREATED,
        message=f"{provenance.created_by_agent} produced {region} v{record.version} candidate",
        agent=provenance.created_by_agent,
        record_id=record.record_id,
    )
    return record


def accept_candidate(
    repository: StrategyGraphRepository, run_id: UUID, record: StrategyGraphRecord
) -> StrategyGraphRecord:
    """Planner validated the candidate (AgentStatus.SUCCESS) — promote it to CURRENT."""
    promoted = repository.promote_record(record.record_id)
    events.emit(
        repository,
        record.engagement_id,
        run_id,
        EventType.RECORD_PROMOTED,
        message=f"{record.region} v{record.version} promoted to current",
        record_id=record.record_id,
    )
    return promoted


def reject_candidate(
    repository: StrategyGraphRepository, run_id: UUID, record: StrategyGraphRecord
) -> StrategyGraphRecord:
    """Planner rejected the candidate — mark it INVALIDATED rather than leaving it in limbo."""
    invalidated = repository.invalidate_record(record.record_id)
    events.emit(
        repository,
        record.engagement_id,
        run_id,
        EventType.RECORD_INVALIDATED,
        message=f"{record.region} v{record.version} invalidated",
        record_id=record.record_id,
    )
    return invalidated
