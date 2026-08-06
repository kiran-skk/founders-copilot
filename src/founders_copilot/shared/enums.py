from enum import StrEnum


class AgentStatus(StrEnum):
    """An agent's self-reported outcome for a single run (Phase 4, ADR-011)."""

    SUCCESS = "success"
    LOW_CONFIDENCE = "low_confidence"
    NEEDS_HUMAN = "needs_human"
    FAILED = "failed"


class DispatchStatus(StrEnum):
    """What a single `Planner.dispatch()` call actually accomplished — the
    thing `run_sequence()` makes control-flow decisions from (Milestone 12.5
    follow-up), instead of inspecting `RecordStatus`/repository state
    directly. Distinct from `AgentStatus` (the agent's own self-reported
    content-quality outcome, which SUCCESS/RETRY/FAILED are derived from)
    and from `RecordStatus` (repository lifecycle state) — this is the
    Planner's own execution-level classification of a dispatch.

    BLOCKED has no `AgentStatus` counterpart: it means the LLM was never
    even called, because a required upstream input was never promoted.
    """

    SUCCESS = "success"
    RETRY = "retry"
    FAILED = "failed"
    BLOCKED = "blocked"


class RecordStatus(StrEnum):
    """Lifecycle state of a Strategy Graph record. Only the Planner sets this (Phase 5)."""

    CANDIDATE = "candidate"
    CURRENT = "current"
    SUPERSEDED = "superseded"
    INVALIDATED = "invalidated"


class PlannerState(StrEnum):
    """The Planner's own execution state (Phase 4)."""

    DISPATCH = "dispatch"
    VALIDATE = "validate"
    RETRY = "retry"
    ACCEPT = "accept"
    COMPLETE = "complete"


class PlannerDecision(StrEnum):
    """The decision the Planner emits after validating an agent's output (Phase 4)."""

    RUN_AGENT = "run_agent"
    RETRY_AGENT = "retry_agent"
    REQUEST_FOUNDER_INPUT = "request_founder_input"
    STOP = "stop"
    GENERATE_REPORT = "generate_report"


class EngagementStatus(StrEnum):
    """Status of a founder's engagement (Phase 5)."""

    DRAFT = "draft"
    IN_PROGRESS = "in_progress"
    AWAITING_FOUNDER_INPUT = "awaiting_founder_input"
    COMPLETED = "completed"
    ABORTED = "aborted"


class RunStatus(StrEnum):
    """Status of a single execution pass within an Engagement (ADR-015)."""

    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class IssueSeverity(StrEnum):
    """Severity of a Red Team finding (Phase 4, ADR-009, Milestone 9). Only two
    levels: BLOCKING warrants a Planner-triggered rerun, WARNING is carried into
    the report as-is. A third "informational" tier was considered and rejected
    (docs/red_team_resilience.md §2) — anything not worth acting on and not
    worth showing the founder isn't a finding at all."""

    BLOCKING = "blocking"
    WARNING = "warning"


class EventType(StrEnum):
    """Append-only narration of what happened during a Run (ADR-010)."""

    AGENT_STARTED = "agent_started"
    AGENT_COMPLETED = "agent_completed"
    RECORD_CANDIDATE_CREATED = "record_candidate_created"
    RECORD_PROMOTED = "record_promoted"
    RECORD_SUPERSEDED = "record_superseded"
    RECORD_INVALIDATED = "record_invalidated"
    PLANNER_STATE_CHANGED = "planner_state_changed"
    RETRY_TRIGGERED = "retry_triggered"
    FOUNDER_INPUT_REQUESTED = "founder_input_requested"
    REPORT_GENERATED = "report_generated"
