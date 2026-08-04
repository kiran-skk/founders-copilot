from founders_copilot.shared.enums import PlannerState

_TRANSITIONS: dict[PlannerState, frozenset[PlannerState]] = {
    PlannerState.DISPATCH: frozenset({PlannerState.VALIDATE}),
    PlannerState.VALIDATE: frozenset({PlannerState.RETRY, PlannerState.ACCEPT}),
    PlannerState.RETRY: frozenset({PlannerState.DISPATCH}),
    PlannerState.ACCEPT: frozenset({PlannerState.DISPATCH, PlannerState.COMPLETE}),
    PlannerState.COMPLETE: frozenset(),
}


class PlannerStateMachine:
    """Tracks the Planner's current state and enforces valid transitions (Phase 4/5).

    Dispatch logic (which agent to run, how to assemble its input) is not part of
    this skeleton — it arrives in Milestone 3 alongside the Agent Runner and registry.
    """

    def __init__(self) -> None:
        self._state = PlannerState.DISPATCH

    @property
    def state(self) -> PlannerState:
        return self._state

    def transition(self, to: PlannerState) -> None:
        allowed = _TRANSITIONS[self._state]
        if to not in allowed:
            raise ValueError(f"Illegal Planner transition: {self._state.value} -> {to.value}")
        self._state = to
