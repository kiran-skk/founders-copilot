import pytest
from pydantic import ValidationError

from founders_copilot.shared.agent_output import AgentOutput
from founders_copilot.shared.enums import AgentStatus


def test_agent_output_defaults() -> None:
    output = AgentOutput(
        status=AgentStatus.SUCCESS,
        confidence=90,
        confidence_reason="strong source coverage",
    )
    assert output.assumptions == []
    assert output.open_questions == []
    assert output.source_versions == {}
    assert output.reasoning == []


def test_confidence_out_of_bounds_rejected() -> None:
    with pytest.raises(ValidationError):
        AgentOutput(status=AgentStatus.SUCCESS, confidence=101, confidence_reason="x")
