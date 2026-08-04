from uuid import UUID

from founders_copilot.core.repository import StrategyGraphRepository
from founders_copilot.shared.enums import EventType, PlannerState
from founders_copilot.shared.events import Event


def emit(
    repository: StrategyGraphRepository,
    engagement_id: UUID,
    run_id: UUID,
    event_type: EventType,
    message: str,
    *,
    agent: str | None = None,
    record_id: UUID | None = None,
    planner_state: PlannerState | None = None,
) -> Event:
    """Construct and persist an Event. The single path every transition logs through,
    so Event shape stays consistent across callers (Milestone 2 task 2.4)."""
    event = Event(
        engagement_id=engagement_id,
        run_id=run_id,
        event_type=event_type,
        agent=agent,
        record_id=record_id,
        planner_state=planner_state,
        message=message,
    )
    return repository.append_event(event)
