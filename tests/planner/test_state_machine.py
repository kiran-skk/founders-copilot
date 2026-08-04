import pytest

from founders_copilot.planner.state_machine import PlannerStateMachine
from founders_copilot.shared.enums import PlannerState


def test_valid_transition() -> None:
    sm = PlannerStateMachine()
    sm.transition(PlannerState.VALIDATE)
    assert sm.state == PlannerState.VALIDATE


def test_illegal_transition_raises() -> None:
    sm = PlannerStateMachine()
    with pytest.raises(ValueError):
        sm.transition(PlannerState.COMPLETE)


def test_full_happy_path_to_complete() -> None:
    sm = PlannerStateMachine()
    sm.transition(PlannerState.VALIDATE)
    sm.transition(PlannerState.ACCEPT)
    sm.transition(PlannerState.COMPLETE)
    assert sm.state == PlannerState.COMPLETE
