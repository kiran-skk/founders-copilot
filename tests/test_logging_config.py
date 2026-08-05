import json
import logging

from founders_copilot.logging_config import JsonFormatter, request_id_var


def _make_record(msg: str, **extra: object) -> logging.LogRecord:
    record = logging.LogRecord(
        name="test", level=logging.INFO, pathname="", lineno=0, msg=msg, args=(), exc_info=None
    )
    for key, value in extra.items():
        setattr(record, key, value)
    return record


def test_formats_as_valid_json_with_the_core_fields() -> None:
    record = _make_record("hello")
    payload = json.loads(JsonFormatter().format(record))

    assert payload["message"] == "hello"
    assert payload["level"] == "INFO"
    assert payload["logger"] == "test"
    assert "timestamp" in payload


def test_extra_fields_are_merged_into_the_payload() -> None:
    record = _make_record("agent call completed", agent="research", duration_ms=12.3)
    payload = json.loads(JsonFormatter().format(record))

    assert payload["agent"] == "research"
    assert payload["duration_ms"] == 12.3


def test_request_id_is_included_when_set() -> None:
    token = request_id_var.set("abc-123")
    try:
        payload = json.loads(JsonFormatter().format(_make_record("x")))
        assert payload["request_id"] == "abc-123"
    finally:
        request_id_var.reset(token)


def test_request_id_is_omitted_when_not_set() -> None:
    payload = json.loads(JsonFormatter().format(_make_record("x")))
    assert "request_id" not in payload
