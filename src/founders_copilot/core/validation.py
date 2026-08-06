import json

from pydantic import BaseModel, ValidationError


class ResponseValidationError(Exception):
    """Raised when raw LLM output doesn't conform to its expected response model (ADR-018)."""

    def __init__(self, response_model: type[BaseModel], raw_output: str, errors: str) -> None:
        self.response_model = response_model
        self.raw_output = raw_output
        self.errors = errors
        super().__init__(f"{response_model.__name__} validation failed: {errors}")


def validate_response[T: BaseModel](raw_output: str, response_model: type[T]) -> T:
    """Parse and validate raw LLM output against its expected Pydantic model.

    The single place this happens (ADR-018) — every provider calls through here
    rather than re-implementing parsing and error translation itself, and no LLM
    text is ever parsed downstream of this function.
    """
    try:
        return response_model.model_validate_json(raw_output)
    except ValidationError as exc:
        unwrapped = _unwrap_parameters_envelope(raw_output)
        if unwrapped is not None:
            try:
                return response_model.model_validate_json(unwrapped)
            except ValidationError:
                pass
        raise ResponseValidationError(response_model, raw_output, str(exc)) from exc


def _unwrap_parameters_envelope(raw_output: str) -> str | None:
    """Claude occasionally wraps tool-call arguments in a generic
    `{"parameters": {...}}` envelope instead of emitting the expected fields at
    the top level — observed live for a schema with nested object fields
    (`CompetitiveIntelOutput`), not specific to any one agent, so handled here
    rather than per-agent. Only unwraps the unambiguous single-key case;
    anything else is left for the normal validation error to report.
    """
    try:
        parsed = json.loads(raw_output)
    except json.JSONDecodeError:
        return None
    if (
        isinstance(parsed, dict)
        and set(parsed) == {"parameters"}
        and isinstance(parsed["parameters"], dict)
    ):
        return json.dumps(parsed["parameters"])
    return None
