import json

import pytest

from founders_copilot.core.validation import ResponseValidationError, validate_response
from founders_copilot.shared.agent_output import AgentOutput
from founders_copilot.shared.enums import AgentStatus

_VALID_FIELDS = {
    "status": AgentStatus.SUCCESS.value,
    "confidence": 80,
    "confidence_reason": "x",
}


def test_flat_valid_json_validates_normally() -> None:
    output = validate_response(json.dumps(_VALID_FIELDS), AgentOutput)

    assert output.status == AgentStatus.SUCCESS
    assert output.confidence == 80


def test_unwraps_a_single_top_level_envelope_with_a_nested_object() -> None:
    """Claude occasionally wraps tool-call output in a single-key envelope
    for schemas with nested object fields — observed live as
    {"parameters": {...nested object...}} for CompetitiveIntelOutput.
    validate_response() should recover transparently."""
    wrapped = json.dumps({"parameters": _VALID_FIELDS})

    output = validate_response(wrapped, AgentOutput)

    assert output.status == AgentStatus.SUCCESS
    assert output.confidence == 80


def test_unwraps_a_single_top_level_envelope_with_a_json_string() -> None:
    """The same envelope quirk observed with the value as a JSON-encoded
    string rather than a nested object — {"pricing_output": "...json..."}
    for PricingOutput — and with a key name that isn't "parameters"."""
    wrapped = json.dumps({"pricing_output": json.dumps(_VALID_FIELDS)})

    output = validate_response(wrapped, AgentOutput)

    assert output.status == AgentStatus.SUCCESS
    assert output.confidence == 80


def test_still_raises_if_unwrapped_content_is_also_invalid() -> None:
    wrapped = json.dumps({"parameters": {"status": "not-a-real-status"}})

    with pytest.raises(ResponseValidationError):
        validate_response(wrapped, AgentOutput)


def test_does_not_unwrap_envelope_key_alongside_other_top_level_keys() -> None:
    """Only the unambiguous single-key case is unwrapped — an envelope key
    next to other top-level keys is a different (and unhandled) shape, not
    this known quirk."""
    ambiguous = json.dumps({"parameters": _VALID_FIELDS, "status": AgentStatus.SUCCESS.value})

    with pytest.raises(ResponseValidationError):
        validate_response(ambiguous, AgentOutput)


def test_malformed_json_still_raises_response_validation_error() -> None:
    with pytest.raises(ResponseValidationError):
        validate_response("not json at all", AgentOutput)
