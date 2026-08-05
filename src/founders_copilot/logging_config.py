import json
import logging
import sys
from contextvars import ContextVar

from founders_copilot.config import settings

# Set by the request-logging middleware (interface/app.py) for the duration
# of one HTTP request; read here so every log line emitted while handling
# that request — including from deep inside Planner/agent dispatch — carries
# the same request_id without threading it through every function signature.
request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)

_RESERVED_RECORD_ATTRS = frozenset(logging.LogRecord("", 0, "", 0, "", (), None).__dict__) | {
    "message",
    "asctime",
}


class JsonFormatter(logging.Formatter):
    """Structured logging (Milestone 12.4) — one JSON object per line. Any
    `extra={...}` passed to a log call is merged in directly (e.g.
    `logger.info("agent call completed", extra={"agent": name, "duration_ms": 12.3})`),
    which is how per-agent/per-request timing below actually surfaces.
    """

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, object] = {
            "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        request_id = request_id_var.get()
        if request_id is not None:
            payload["request_id"] = request_id
        for key, value in record.__dict__.items():
            if key not in _RESERVED_RECORD_ATTRS:
                payload[key] = value
        if record.exc_info:
            payload["exc_info"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


def configure_logging() -> None:
    """Called once, at interface startup (`interface/app.py`). Idempotent —
    clears any existing handlers first so re-import (e.g. under pytest,
    which imports `app` repeatedly across test modules) doesn't duplicate
    log lines."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(settings.log_level)
