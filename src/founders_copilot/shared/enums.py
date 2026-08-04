from enum import StrEnum


class AgentStatus(StrEnum):
    """An agent's self-reported outcome for a single run (Phase 4, ADR-011)."""

    SUCCESS = "success"
    LOW_CONFIDENCE = "low_confidence"
    NEEDS_HUMAN = "needs_human"
    FAILED = "failed"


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
