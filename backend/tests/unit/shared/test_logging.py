"""T062: `hbof.shared.logging` (FR-032, SC-008; research R-09).

The JSON formatter only emits whitelisted fields and never formats exception messages;
`configure_logging` turns off stdlib handler-error printing to stderr (2026-12-17).
"""

from __future__ import annotations

import io
import json
import logging
import sys
from collections.abc import Iterator

import pytest

from hbof.shared.errors import log_unhandled_exception
from hbof.shared.logging import WHITELISTED_FIELDS, JsonFormatter, configure_logging
from tests.unit.shared.support import CANARY_DATETIME, CANARY_LONGITUDE, CANARY_TIMEZONE


def _record(
    msg: object = "http_request",
    *,
    args: tuple[object, ...] = (),
    exc: BaseException | None = None,
    **extra: object,
) -> logging.LogRecord:
    exc_info = (type(exc), exc, exc.__traceback__) if exc is not None else None
    record = logging.LogRecord(
        name="hbof.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg=msg,
        args=args,
        exc_info=exc_info,
    )
    for key, value in extra.items():
        setattr(record, key, value)
    return record


def _format(record: logging.LogRecord) -> dict[str, object]:
    line = JsonFormatter().format(record)
    assert "\n" not in line
    payload = json.loads(line)
    assert isinstance(payload, dict)
    return payload


def test_whitelist_is_exactly_the_documented_fields() -> None:
    assert WHITELISTED_FIELDS == (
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


def test_only_whitelisted_fields_are_emitted() -> None:
    payload = _format(
        _record(
            request_id="abc123",
            method="POST",
            route="/api/v1/calendar/birth-moment",
            status=200,
            duration_ms=12.5,
            error_code=None,
            birth_datetime=CANARY_DATETIME,
            longitude=CANARY_LONGITUDE,
            timezone=CANARY_TIMEZONE,
            path="/api/v1/calendar/birth-moment?tz=" + CANARY_TIMEZONE,
        )
    )
    assert set(payload) <= set(WHITELISTED_FIELDS)
    assert payload["event"] == "http_request"
    assert payload["level"] == "INFO"
    assert payload["request_id"] == "abc123"
    assert payload["method"] == "POST"
    assert payload["route"] == "/api/v1/calendar/birth-moment"
    assert payload["status"] == 200
    assert payload["duration_ms"] == 12.5
    text = json.dumps(payload)
    for canary in (CANARY_DATETIME, CANARY_LONGITUDE, CANARY_TIMEZONE):
        assert canary not in text


def test_timestamp_is_utc_iso8601() -> None:
    payload = _format(_record())
    ts = payload["ts"]
    assert isinstance(ts, str)
    assert ts.endswith("Z")
    assert "T" in ts


def test_message_arguments_are_never_interpolated() -> None:
    payload = _format(
        _record("resolved %s at %s", args=(CANARY_DATETIME, CANARY_LONGITUDE))
    )
    assert payload["event"] == "resolved %s at %s"
    assert CANARY_DATETIME not in json.dumps(payload)


def test_non_string_event_is_not_rendered() -> None:
    payload = _format(_record(ValueError(CANARY_DATETIME)))
    assert CANARY_DATETIME not in json.dumps(payload)


def test_non_scalar_whitelisted_values_are_dropped() -> None:
    payload = _format(
        _record(route={"raw": CANARY_TIMEZONE}, status=[CANARY_LONGITUDE])
    )
    assert "route" not in payload
    assert "status" not in payload


def test_exception_only_logs_type_never_message_or_traceback() -> None:
    try:
        raise ValueError(f"bad input {CANARY_DATETIME} {CANARY_TIMEZONE}")
    except ValueError as exc:
        payload = _format(_record("unhandled_exception", exc=exc, request_id="rid-1"))
    assert payload["exc_type"] == "ValueError"
    assert payload["request_id"] == "rid-1"
    text = json.dumps(payload)
    assert CANARY_DATETIME not in text
    assert "Traceback" not in text


def test_exc_type_cannot_be_injected_through_extra() -> None:
    payload = _format(_record(exc_type=CANARY_TIMEZONE))
    assert "exc_type" not in payload


def test_log_unhandled_exception_records_type_and_request_id_only(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    exc = RuntimeError(f"leaking {CANARY_DATETIME} {CANARY_LONGITUDE}")
    log_unhandled_exception(exc, request_id="rid-42")
    assert len(caplog.records) == 1
    record = caplog.records[0]
    assert record.exc_info is None
    assert record.__dict__["exc_type"] == "RuntimeError"
    assert record.__dict__["request_id"] == "rid-42"
    assert record.__dict__["error_code"] == "API_INTERNAL_ERROR"
    assert CANARY_DATETIME not in caplog.text
    assert CANARY_LONGITUDE not in caplog.text


@pytest.fixture
def _restore_logging() -> Iterator[None]:
    names = ("", "uvicorn", "uvicorn.error", "uvicorn.access", "hbof")
    saved = {
        name: (
            list(logging.getLogger(name).handlers),
            logging.getLogger(name).level,
            logging.getLogger(name).propagate,
        )
        for name in names
    }
    raise_exceptions = logging.raiseExceptions
    yield
    logging.raiseExceptions = raise_exceptions
    for name, (handlers, level, propagate) in saved.items():
        logger = logging.getLogger(name)
        logger.handlers[:] = handlers
        logger.setLevel(level)
        logger.propagate = propagate


@pytest.mark.usefixtures("_restore_logging")
def test_configure_logging_routes_app_and_uvicorn_logs_through_json() -> None:
    stream = io.StringIO()
    configure_logging(stream=stream)
    try:
        raise KeyError(CANARY_TIMEZONE)
    except KeyError:
        logging.getLogger("uvicorn.error").exception("Exception in ASGI application")
    logging.getLogger("hbof.access").info("http_request", extra={"status": 404})
    lines = [json.loads(line) for line in stream.getvalue().splitlines()]
    assert [line["event"] for line in lines] == [
        "Exception in ASGI application",
        "http_request",
    ]
    assert lines[0]["exc_type"] == "KeyError"
    assert lines[1]["status"] == 404
    assert CANARY_TIMEZONE not in stream.getvalue()


@pytest.mark.usefixtures("_restore_logging")
def test_configure_logging_defaults_to_stderr() -> None:
    configure_logging()
    root = logging.getLogger()
    json_handlers = [h for h in root.handlers if isinstance(h.formatter, JsonFormatter)]
    assert len(json_handlers) == 1
    handler = json_handlers[0]
    assert isinstance(handler, logging.StreamHandler)
    assert handler.stream is sys.stderr


class _BrokenStream(io.StringIO):
    def write(self, s: str, /) -> int:
        raise OSError("synthetic stream failure")


@pytest.mark.usefixtures("_restore_logging")
def test_failing_handler_does_not_leak_to_stderr(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    # A handler whose `emit` fails calls stdlib `Handler.handleError`, which prints the
    # record (message and arguments) and the traceback chain (with exception messages)
    # to stderr while `logging.raiseExceptions` is True.
    monkeypatch.setattr(logging, "raiseExceptions", True)
    configure_logging()
    handler = logging.StreamHandler(_BrokenStream())
    logger = logging.getLogger("hbof.test.raising_handler")
    logger.addHandler(handler)
    try:
        try:
            raise ValueError(f"bad input {CANARY_DATETIME} {CANARY_TIMEZONE}")
        except ValueError:
            logger.exception("unhandled_exception %s", CANARY_LONGITUDE)
    finally:
        logger.removeHandler(handler)
    captured = capsys.readouterr()
    for canary in (CANARY_DATETIME, CANARY_LONGITUDE, CANARY_TIMEZONE):
        assert canary not in captured.err
        assert canary not in captured.out
    assert "Traceback" not in captured.err
    assert logging.raiseExceptions is False
