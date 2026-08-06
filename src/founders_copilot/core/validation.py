import json

from pydantic import BaseModel, ValidationError


class ResponseValidationError(Exception):
    """Raised when raw LLM output doesn't conform to its expected response model (ADR-018)."""

    def __init__(self, response_model: type[BaseModel], raw_output: str, errors: str) -> None:
        self.response_model = response_model
        self.raw_output = raw_output
        self.errors = errors
        super().__init__(f"{response_model.__name__} validation failed: {errors}")

    @property
    def is_structural(self) -> bool:
        """Whether this looks like a formatting/parsing failure (envelope
        wrapping, stringified JSON, a corrupted parameter list, ...) worth a
        bounded retry (`core/runner.py`'s `_generate_with_retry`), as opposed
        to the model producing well-formed-but-wrong content (an invalid enum
        value, contradictory facts) that retrying an identical prompt won't
        fix — that class of problem belongs to the Planner/Red Team layer
        downstream, not here.

        Every failure reaching this layer today *is* structural —
        `validate_response()` only ever checks raw LLM output against a
        schema, before any semantic review happens — so this is
        unconditionally `True` for now. Kept as an explicit classification
        point rather than folded into an unconditional retry, so a future
        refinement (e.g. distinguishing "field missing entirely" from "field
        present with a bad value") has somewhere to live without redesigning
        the retry call sites.
        """
        return True


def validate_response[T: BaseModel](raw_output: str, response_model: type[T]) -> T:
    """Parse and validate raw LLM output against its expected Pydantic model.

    The single place this happens (ADR-018) — every provider calls through here
    rather than re-implementing parsing and error translation itself, and no LLM
    text is ever parsed downstream of this function.
    """
    try:
        return response_model.model_validate_json(raw_output)
    except ValidationError as exc:
        unwrapped = _unwrap_single_key_envelope(raw_output)
        if unwrapped is not None:
            try:
                return response_model.model_validate_json(unwrapped)
            except ValidationError:
                pass
        raise ResponseValidationError(response_model, raw_output, str(exc)) from exc


def _unwrap_single_key_envelope(raw_output: str) -> str | None:
    """Claude occasionally wraps tool-call output in a single-key envelope
    instead of emitting the expected fields at the top level — observed live
    as both `{"parameters": {...nested object...}}` (`CompetitiveIntelOutput`)
    and `{"pricing_output": "...json-encoded string..."}` (`PricingOutput`).
    The key name varies (seemingly agent/schema-name-derived) and the value is
    sometimes a nested object, sometimes a JSON string containing one — so
    this unwraps the unambiguous single-key case regardless of the key's name
    or which of those two shapes the value takes. Anything else (zero or
    multiple top-level keys, or a value that's neither) is left for the
    normal validation error to report.
    """
    try:
        parsed = json.loads(raw_output)
    except json.JSONDecodeError:
        return None
    if not (isinstance(parsed, dict) and len(parsed) == 1):
        return None
    (inner,) = parsed.values()
    if isinstance(inner, dict):
        return json.dumps(inner)
    if isinstance(inner, str):
        return inner
    return None
