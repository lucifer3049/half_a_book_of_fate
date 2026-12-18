"""Whitelist JSON log formatter (tasks T073; FR-032, SC-008; research R-09).

One JSON object per line with only these keys: `ts, level, event, request_id, method,
route, status, duration_ms, error_code` plus `exc_type` when an exception is logged.

- `event` is the log call's message *template*: arguments are never interpolated, so a
  value passed as `%s` argument can never reach the output.
- Any other `extra` attribute is dropped; whitelisted values must be JSON scalars.
- Exceptions contribute their type name only: no message, no traceback, no stack.
- `configure_logging` disables stdlib handler-error reporting (`raiseExceptions`), so a
  failing handler cannot print a record or traceback to stderr.
"""

from __future__ import annotations

import json
import logging
import math
import sys
from datetime import UTC, datetime
from typing import Final, TextIO

WHITELISTED_FIELDS: Final[tuple[str, ...]] = (
    "ts",
    "level",
    "event",
    "request_id",
    "method",
    "route",
    "status",
    "duration_ms",
    "error_code",
    "exc_type",
)
# Fields a caller may pass through `extra=` (the rest are derived from the record).
_EXTRA_FIELDS: Final = (
    "request_id",
    "method",
    "route",
    "status",
    "duration_ms",
    "error_code",
)
_NON_STRING_EVENT: Final = "<non-string-event>"
# Third-party loggers whose output must also go through the whitelist formatter.
_ROUTED_LOGGERS: Final = ("uvicorn", "uvicorn.error", "uvicorn.access")


def _is_json_scalar(value: object) -> bool:
    if isinstance(value, float):
        return math.isfinite(value)  # NaN/inf would make json.dumps raise
    return value is None or isinstance(value, (str, int, bool))


class JsonFormatter(logging.Formatter):
    """Formats a record as a single whitelisted JSON line."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, object] = {
            "ts": datetime.fromtimestamp(record.created, tz=UTC)
            .isoformat(timespec="milliseconds")
            .replace("+00:00", "Z"),
            "level": record.levelname,
            "event": record.msg if isinstance(record.msg, str) else _NON_STRING_EVENT,
        }
        attributes = record.__dict__
        for key in _EXTRA_FIELDS:
            if key in attributes and _is_json_scalar(attributes[key]):
                payload[key] = attributes[key]
        exc_type = _exception_type(record)
        if exc_type is not None:
            payload["exc_type"] = exc_type
        return json.dumps(payload, ensure_ascii=False, allow_nan=False)


def _exception_type(record: logging.LogRecord) -> str | None:
    exc_info = record.exc_info
    if exc_info is not None and exc_info[0] is not None:
        return exc_info[0].__name__
    # `log_unhandled_exception` passes the class name through `extra` (without exc_info,
    # so no other handler can render the message). Only identifier-shaped values pass:
    # dates, offsets, time-zone names or free text never do.
    explicit = record.__dict__.get("exc_type")
    if isinstance(explicit, str) and explicit.isidentifier():
        return explicit
    return None


def configure_logging(level: int = logging.INFO, stream: TextIO | None = None) -> None:
    """Send the root logger (and uvicorn's loggers) through one JSON handler.

    Defaults to `sys.stderr`. Replaces existing root handlers so no default formatter
    can render exception messages or tracebacks.

    Also sets the process-wide `logging.raiseExceptions = False` (owner-approved
    2026-12-17): otherwise a handler that fails while emitting makes stdlib
    `Handler.handleError` print the record's message and arguments and the whole
    traceback chain (exception messages may carry user input) to stderr (FR-032).
    """
    logging.raiseExceptions = False
    handler = logging.StreamHandler(stream if stream is not None else sys.stderr)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(level)
    for name in _ROUTED_LOGGERS:
        routed = logging.getLogger(name)
        routed.handlers.clear()
        routed.propagate = True
