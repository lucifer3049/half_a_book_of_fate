"""T082a → T156: no input value reaches a log, stderr or response (SC-008, FR-032).

The real app (`create_app()` with the real `CalendarService`, five real endpoints; no
probe routes) receives requests carrying the synthetic canary of `tests/conftest.py`
(1987-06-05 04:32, longitude 123.4567, `Asia/Kolkata`).

Captured: the application's caplog records (rendered by the whitelist JSON formatter
and by a plain formatter, plus every record attribute; the test client's own `httpx2`
request log is not the application's and is left out), stderr written through a JSON
handler, and the response headers — and, on error paths only, the response body.
Every formatted form of the canary must appear 0 times.

- **Error paths** (body included): all 13 `CAL_*` codes and all 8 `API_*` codes. T082a
  started with the transport codes; T094a (US1) added `CAL_TIMEZONE_MISSING`,
  `CAL_TIMEZONE_INVALID` (canary zone), `CAL_INVALID_DATETIME` (canary `calendar` and
  `occurrence` values), `CAL_YEAR_OUT_OF_RANGE`, `CAL_NONEXISTENT_LOCAL_TIME` and
  `CAL_AMBIGUOUS_LOCAL_TIME`; T108a (US2) `CAL_UNKNOWN_RULE_SETTING` with the canary as
  an unknown `settings` field name and as the value of a known field (an unknown field
  is reported as `"<unknown>"`); T121a (US3) `CAL_ZI_HOUR_UNSPECIFIED`,
  `CAL_INSUFFICIENT_INPUT` and `CAL_INVALID_LUNAR_DATE`; T133a (US4) the three lunar
  endpoints; T149a (US5) `CAL_LONGITUDE_REQUIRED` and `CAL_LONGITUDE_INVALID`. T156
  moves the transport cases onto the real endpoints (`API_REQUEST_MALFORMED` with the
  canary as values and as unknown key names → `"<unknown>"`; `API_INTERNAL_ERROR`
  through an injected failing service whose exception message carries the canary) and
  adds
  `CAL_RATE_LIMITED`, `API_HTTPS_REQUIRED`, `API_METHOD_NOT_ALLOWED` and
  `API_SERVICE_UNAVAILABLE`; the 404 with the canary in the path logs
  `route == "<unmatched>"`.
- **Success paths** (T156): the canary on all five endpoints. Only logs, stderr and
  headers are checked, never the body: a successful result legitimately returns
  input-derived values (e.g. `moment.clock_local`, `true_solar_time.longitude`), and
  SC-008 only constrains logs and error responses (quickstart §4; I1, 2026-12-15).
- **BaZi endpoint** (002 T168; FR-051, SC-009, R-21): success and every error status of
  `POST /api/v1/bazi/chart` with the same canary plus a gender. Its forms also cover the
  UTC instant and the structured renderings of the birth moment (`hour=4, minute=32`,
  `datetime(1987, 6, 5`, ...), and the gender word itself.
"""

from __future__ import annotations

import dataclasses
import json
import logging
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any, NoReturn, cast

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from hbof.bazi import BaziService
from hbof.calendar import CalendarService
from hbof.shared.config import AppSettings, Environment
from hbof.shared.http.access_log import ACCESS_LOGGER_NAME, UNMATCHED_ROUTE
from hbof.shared.logging import JsonFormatter
from tests.conftest import SyntheticCanary

ALLOWED_ORIGIN = "https://app.example.com"
BIRTH_MOMENT_PATH = "/api/v1/calendar/birth-moment"
SOLAR_TERMS_PATH = "/api/v1/calendar/solar-terms/{year}"
FROM_GREGORIAN_PATH = "/api/v1/calendar/lunar/from-gregorian"
TO_GREGORIAN_PATH = "/api/v1/calendar/lunar/to-gregorian"
LUNAR_YEARS_PATH = "/api/v1/calendar/lunar/years/{lunar_year}"


class _FailingService:
    """Injected service dependency: its query crashes with the canary in the message."""

    def __init__(self, canary: SyntheticCanary) -> None:
        self._message = f"boom {canary.date_time} {canary.longitude} {canary.timezone}"

    def resolve_birth_moment(self, *args: object, **kwargs: object) -> NoReturn:
        raise RuntimeError(self._message)


def _app(
    calendar_service: CalendarService | _FailingService,
    *,
    ready: bool = True,
    bazi_service: object | None = None,
    **overrides: Any,
) -> FastAPI:
    from hbof.main import create_app

    base: dict[str, Any] = {
        "env": Environment.DEVELOPMENT,
        "cors_allowed_origins": (ALLOWED_ORIGIN,),
    }
    base.update(overrides)
    app = create_app(
        AppSettings(**base),
        calendar_service=cast(CalendarService, calendar_service),
        bazi_service=cast("BaziService | None", bazi_service),
    )
    if ready:
        app.state.ready = True
    return app


def _calendar_client(calendar_service: CalendarService, **overrides: Any) -> TestClient:
    return TestClient(_app(calendar_service, **overrides))


#: The test client's own loggers (the simulated browser, not the application).
CLIENT_LOGGERS = ("httpx2", "httpcore2")


def _is_application_record(record: logging.LogRecord) -> bool:
    return record.name.split(".")[0] not in CLIENT_LOGGERS


class _StderrJsonHandler(logging.Handler):
    """Production-like JSON sink on whatever `sys.stderr` is at emit time.

    pytest swaps (and closes) its capture streams between test phases, so the stream
    is resolved per record instead of being bound when the fixture is set up.
    """

    def __init__(self) -> None:
        super().__init__()
        self.setFormatter(JsonFormatter())
        self.addFilter(_is_application_record)

    def emit(self, record: logging.LogRecord) -> None:
        try:
            sys.stderr.write(self.format(record) + "\n")
        except Exception:
            self.handleError(record)


@dataclass
class Captured:
    caplog: pytest.LogCaptureFixture
    capsys: pytest.CaptureFixture[str]

    def records(self) -> list[logging.LogRecord]:
        return [r for r in self.caplog.records if _is_application_record(r)]

    def texts(self) -> list[str]:
        """Every rendering of every captured record, plus captured stdout/stderr."""
        plain = logging.Formatter(
            "%(name)s %(levelname)s %(message)s %(pathname)s %(funcName)s"
        )
        json_formatter = JsonFormatter()
        rendered: list[str] = []
        for record in self.records():
            rendered.append(json_formatter.format(record))
            rendered.append(plain.format(record))
            if record.exc_info:
                rendered.append(plain.formatException(record.exc_info))
            rendered.append(repr(record.__dict__))
        out, err = self.capsys.readouterr()
        return [*rendered, out, err]


@pytest.fixture
def captured(
    caplog: pytest.LogCaptureFixture, capsys: pytest.CaptureFixture[str]
) -> Iterator[Captured]:
    caplog.set_level(logging.DEBUG)
    # Production-like stderr sink: the whitelist JSON formatter on the root logger.
    handler = _StderrJsonHandler()
    root = logging.getLogger()
    root.addHandler(handler)
    try:
        yield Captured(caplog=caplog, capsys=capsys)
    finally:
        root.removeHandler(handler)


def _assert_no_canary(
    canary: SyntheticCanary, captured: Captured, *responses: Any
) -> None:
    haystacks = captured.texts()
    for response in responses:
        haystacks.append(response.text)
        haystacks.append(repr(list(response.headers.items())))
    for form in canary.forms:
        hits = [text for text in haystacks if form in text]
        assert hits == [], f"canary form {form!r} leaked"
    # The JSON lines on stderr are really there (the sink is not vacuous).
    assert any('"event": "http_request"' in text for text in haystacks)


def _assert_no_canary_outside_body(
    canary: SyntheticCanary, captured: Captured, *responses: Any
) -> None:
    """Success paths: logs, stderr and headers only (a result body may echo input)."""
    haystacks = captured.texts()
    for response in responses:
        haystacks.append(repr(list(response.headers.items())))
    for form in canary.forms:
        hits = [text for text in haystacks if form in text]
        assert hits == [], f"canary form {form!r} leaked"
    assert any('"event": "http_request"' in text for text in haystacks)


def _error_code(response: Any) -> str:
    return response.json()["error"]["code"]


def _canary_birth_moment(canary: SyntheticCanary, **changes: object) -> dict[str, Any]:
    """The canary birth moment (1987-06-05 04:32, longitude, zone) as a request."""
    year, month, day = (int(part) for part in canary.date_time[:10].split("-"))
    hour, minute = (int(part) for part in canary.date_time[11:].split(":"))
    body: dict[str, Any] = {
        "calendar": "gregorian",
        "gregorian_date": {"year": year, "month": month, "day": day},
        "time": {"precision": "minute", "hour": hour, "minute": minute},
        "timezone": canary.timezone,
        "longitude": float(canary.longitude),
    }
    for key, value in changes.items():
        if value is ...:
            body.pop(key, None)
        else:
            body[key] = value
    return body


def _canary_text(canary: SyntheticCanary) -> str:
    return f"{canary.date_time} {canary.longitude} {canary.timezone}"


# --- Transport codes on the real endpoints (tasks T082a → T156) ----------------------


def test_malformed_body_does_not_echo_values(
    log_canary: SyntheticCanary, captured: Captured, calendar_service: CalendarService
) -> None:
    client = _calendar_client(calendar_service)
    text = _canary_text(log_canary)
    responses = [
        # Wrong types carrying the canary as values.
        client.post(
            BIRTH_MOMENT_PATH,
            json=_canary_birth_moment(
                log_canary, longitude=text, gregorian_date=log_canary.date_time
            ),
        ),
        client.post(FROM_GREGORIAN_PATH, json={"date": 19870605, "timezone": [text]}),
        # Not JSON at all.
        client.post(
            BIRTH_MOMENT_PATH,
            content=f"{{{text}".encode(),
            headers={"content-type": "application/json"},
        ),
        # A path year that is not an integer.
        client.get(f"/api/v1/calendar/solar-terms/{log_canary.date_time}"),
    ]
    for response in responses:
        assert response.status_code == 400
        assert _error_code(response) == "API_REQUEST_MALFORMED"
    _assert_no_canary(log_canary, captured, *responses)


def test_canary_as_unknown_key_becomes_unknown_segment(
    log_canary: SyntheticCanary, captured: Captured, calendar_service: CalendarService
) -> None:
    client = _calendar_client(calendar_service)
    body = _canary_birth_moment(log_canary)
    body[log_canary.date_time] = 1
    body[log_canary.timezone] = 2
    nested = _canary_birth_moment(log_canary)
    nested["gregorian_date"][log_canary.longitude] = 3
    responses = [
        client.post(BIRTH_MOMENT_PATH, json=body),
        client.post(BIRTH_MOMENT_PATH, json=nested),
    ]
    for response in responses:
        assert response.status_code == 400
        assert _error_code(response) == "API_REQUEST_MALFORMED"
    assert responses[0].json()["error"]["details"]["fields"] == ["body.<unknown>"]
    assert responses[1].json()["error"]["details"]["fields"] == [
        "body.gregorian_date.<unknown>"
    ]
    _assert_no_canary(log_canary, captured, *responses)


def test_payload_too_large_does_not_echo_values(
    log_canary: SyntheticCanary, captured: Captured, calendar_service: CalendarService
) -> None:
    client = _calendar_client(calendar_service)
    filler = json.dumps(_canary_birth_moment(log_canary)) * 100  # > 4 KiB
    response = client.post(
        BIRTH_MOMENT_PATH,
        content=filler.encode("utf-8"),
        headers={"content-type": "application/json"},
    )
    assert response.status_code == 413
    assert _error_code(response) == "API_PAYLOAD_TOO_LARGE"
    _assert_no_canary(log_canary, captured, response)


def test_not_found_logs_unmatched_route_not_the_path(
    log_canary: SyntheticCanary, captured: Captured, calendar_service: CalendarService
) -> None:
    client = _calendar_client(calendar_service)
    response = client.get(
        f"/api/v1/calendar/{log_canary.date_time}/{log_canary.longitude}/"
        f"{log_canary.timezone}",
        params={"tz": log_canary.timezone},
    )
    assert response.status_code == 404
    assert _error_code(response) == "API_NOT_FOUND"
    access = [r for r in captured.records() if r.name == ACCESS_LOGGER_NAME]
    assert [r.__dict__["route"] for r in access] == [UNMATCHED_ROUTE]
    _assert_no_canary(log_canary, captured, response)


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("POST", BIRTH_MOMENT_PATH + "/"),
        ("GET", "/api/v1/calendar/solar-terms/2024/"),
        ("POST", FROM_GREGORIAN_PATH + "/"),
        ("POST", TO_GREGORIAN_PATH + "/"),
        ("GET", "/api/v1/calendar/lunar/years/2024/"),
        ("GET", "/healthz/"),
    ],
)
def test_trailing_slash_404_logs_unmatched_route_and_no_values(
    method: str,
    path: str,
    log_canary: SyntheticCanary,
    captured: Captured,
    calendar_service: CalendarService,
) -> None:
    """R-003 (T171): a known path plus `/` is an unmatched 404, never a 307 redirect."""
    client = _calendar_client(calendar_service)
    response = client.request(
        method,
        path,
        params={"tz": log_canary.timezone},
        json=_canary_birth_moment(log_canary) if method == "POST" else None,
        follow_redirects=False,
    )
    assert response.status_code == 404
    assert _error_code(response) == "API_NOT_FOUND"
    assert "location" not in response.headers
    access = [r for r in captured.records() if r.name == ACCESS_LOGGER_NAME]
    assert [r.__dict__["route"] for r in access] == [UNMATCHED_ROUTE]
    _assert_no_canary(log_canary, captured, response)


def test_method_not_allowed_does_not_echo_values(
    log_canary: SyntheticCanary, captured: Captured, calendar_service: CalendarService
) -> None:
    client = _calendar_client(calendar_service)
    response = client.put(
        BIRTH_MOMENT_PATH,
        params={"at": log_canary.date_time, "tz": log_canary.timezone},
        json=_canary_birth_moment(log_canary),
    )
    assert response.status_code == 405
    assert _error_code(response) == "API_METHOD_NOT_ALLOWED"
    _assert_no_canary(log_canary, captured, response)


def test_origin_not_allowed_does_not_echo_values(
    log_canary: SyntheticCanary, captured: Captured, calendar_service: CalendarService
) -> None:
    client = _calendar_client(calendar_service)
    responses = [
        client.post(
            BIRTH_MOMENT_PATH,
            params={"at": log_canary.date_time},
            json=_canary_birth_moment(log_canary),
            headers={"Origin": origin},
        )
        for origin in ("https://evil.example.net", "null")
    ]
    for response in responses:
        assert response.status_code == 403
        assert _error_code(response) == "API_ORIGIN_NOT_ALLOWED"
    _assert_no_canary(log_canary, captured, *responses)


def test_https_required_does_not_echo_values(
    log_canary: SyntheticCanary, captured: Captured, calendar_service: CalendarService
) -> None:
    client = _calendar_client(
        calendar_service, env=Environment.PRODUCTION, cors_allowed_origins=()
    )
    response = client.post(
        BIRTH_MOMENT_PATH,
        params={"at": log_canary.date_time},
        json=_canary_birth_moment(log_canary),
    )
    assert response.status_code == 403
    assert _error_code(response) == "API_HTTPS_REQUIRED"
    _assert_no_canary(log_canary, captured, response)


def test_rate_limited_does_not_echo_values(
    log_canary: SyntheticCanary, captured: Captured, calendar_service: CalendarService
) -> None:
    client = _calendar_client(
        calendar_service, rate_limit_per_minute=1, rate_limit_burst=1
    )
    body = _canary_birth_moment(log_canary)
    first = client.post(BIRTH_MOMENT_PATH, json=body)
    assert first.status_code == 200
    limited = client.post(BIRTH_MOMENT_PATH, json=body)
    assert limited.status_code == 429
    assert _error_code(limited) == "CAL_RATE_LIMITED"
    _assert_no_canary(log_canary, captured, limited)


def test_internal_error_does_not_log_the_exception_message(
    log_canary: SyntheticCanary, captured: Captured
) -> None:
    client = TestClient(_app(_FailingService(log_canary)))
    response = client.post(BIRTH_MOMENT_PATH, json=_canary_birth_moment(log_canary))
    assert response.status_code == 500
    assert _error_code(response) == "API_INTERNAL_ERROR"
    assert response.json()["error"]["details"] == {}
    exc_types = [r.__dict__.get("exc_type") for r in captured.records()]
    assert "RuntimeError" in exc_types  # logged, but by type only
    _assert_no_canary(log_canary, captured, response)


def test_service_unavailable_does_not_echo_values(
    log_canary: SyntheticCanary, captured: Captured, calendar_service: CalendarService
) -> None:
    client = TestClient(_app(calendar_service, ready=False))
    response = client.get(
        "/healthz", params={"at": log_canary.date_time, "tz": log_canary.timezone}
    )
    assert response.status_code == 503
    assert _error_code(response) == "API_SERVICE_UNAVAILABLE"
    _assert_no_canary(log_canary, captured, response)


# --- Success paths on the five endpoints (tasks T156; I1) -----------------------------


def test_success_paths_keep_the_canary_out_of_logs_and_headers(
    log_canary: SyntheticCanary, captured: Captured, calendar_service: CalendarService
) -> None:
    client = _calendar_client(calendar_service)
    canary = log_canary
    year, month, day = (int(part) for part in canary.date_time[:10].split("-"))
    query = {"at": canary.date_time, "tz": canary.timezone, "lon": canary.longitude}
    responses = [
        client.post(
            BIRTH_MOMENT_PATH,
            json=_canary_birth_moment(canary, settings={"true_solar_time": "on"}),
        ),
        client.post(BIRTH_MOMENT_PATH, json=_canary_birth_moment(canary)),
        client.post(
            BIRTH_MOMENT_PATH,
            json=_canary_birth_moment(
                canary,
                calendar="lunar",
                gregorian_date=...,
                lunar_date={
                    "year": year,
                    "month": month,
                    "is_leap_month": False,
                    "day": day,
                },
                time={"precision": "unknown"},
            ),
        ),
        client.get(SOLAR_TERMS_PATH.format(year=year), params=query),
        client.post(
            FROM_GREGORIAN_PATH,
            json={"date": canary.date_time[:10], "timezone": canary.timezone},
        ),
        client.post(
            TO_GREGORIAN_PATH,
            json={
                "lunar_date": {
                    "year": year,
                    "month": month,
                    "is_leap_month": False,
                    "day": day,
                },
                "timezone": canary.timezone,
            },
        ),
        client.get(LUNAR_YEARS_PATH.format(lunar_year=year), params=query),
    ]
    for response in responses:
        assert response.status_code == 200, response.text
    # The body does echo input-derived values; it is deliberately not inspected.
    assert canary.longitude in responses[0].text  # true_solar_time.longitude
    _assert_no_canary_outside_body(canary, captured, *responses)


# --- US1 `CAL_*` error paths through the real endpoints (tasks T094a; G2) -------------


def _cal_error_cases(canary: SyntheticCanary) -> list[tuple[str, dict[str, Any]]]:
    longitude = float(canary.longitude)
    taipei = {"timezone": "Asia/Taipei", "longitude": longitude}
    return [
        ("CAL_TIMEZONE_MISSING", _canary_birth_moment(canary, timezone=...)),
        ("CAL_TIMEZONE_MISSING", _canary_birth_moment(canary, timezone="   ")),
        (
            "CAL_TIMEZONE_INVALID",
            _canary_birth_moment(
                canary, timezone=f"{canary.timezone}/{canary.date_time}"
            ),
        ),
        (
            "CAL_INVALID_DATETIME",
            _canary_birth_moment(
                canary, calendar=f"{canary.date_time} {canary.timezone}"
            ),
        ),
        (
            "CAL_INVALID_DATETIME",
            _canary_birth_moment(
                canary,
                occurrence=f"{canary.date_time} {canary.longitude} {canary.timezone}",
            ),
        ),
        (
            "CAL_YEAR_OUT_OF_RANGE",
            _canary_birth_moment(
                canary, gregorian_date={"year": 1899, "month": 6, "day": 5}
            ),
        ),
        (
            "CAL_NONEXISTENT_LOCAL_TIME",
            _canary_birth_moment(
                canary,
                gregorian_date={"year": 1979, "month": 7, "day": 1},
                time={"precision": "minute", "hour": 0, "minute": 30},
                **taipei,
            ),
        ),
        (
            "CAL_AMBIGUOUS_LOCAL_TIME",
            _canary_birth_moment(
                canary,
                gregorian_date={"year": 1979, "month": 9, "day": 30},
                time={"precision": "minute", "hour": 23, "minute": 30},
                **taipei,
            ),
        ),
    ]


def test_us1_calendar_errors_do_not_echo_values(
    log_canary: SyntheticCanary,
    captured: Captured,
    calendar_service: CalendarService,
) -> None:
    client = _calendar_client(calendar_service)
    responses = []
    for code, body in _cal_error_cases(log_canary):
        response = client.post(BIRTH_MOMENT_PATH, json=body)
        assert response.status_code == 422, code
        assert _error_code(response) == code
        responses.append(response)
    _assert_no_canary(log_canary, captured, *responses)


# --- US2 `CAL_UNKNOWN_RULE_SETTING` paths (tasks T108a; G2, U2) -----------------------


def test_us2_rule_setting_errors_do_not_echo_names_or_values(
    log_canary: SyntheticCanary,
    captured: Captured,
    calendar_service: CalendarService,
) -> None:
    client = _calendar_client(calendar_service)
    text = f"{log_canary.date_time} {log_canary.longitude} {log_canary.timezone}"
    as_name = client.post(
        BIRTH_MOMENT_PATH,
        json=_canary_birth_moment(log_canary, settings={text: "advance"}),
    )
    as_value = client.post(
        BIRTH_MOMENT_PATH,
        json=_canary_birth_moment(log_canary, settings={"late_zi_day": text}),
    )
    for response in (as_name, as_value):
        assert response.status_code == 422
        assert _error_code(response) == "CAL_UNKNOWN_RULE_SETTING"
    assert as_name.json()["error"]["details"]["field"] == "<unknown>"
    assert as_value.json()["error"]["details"]["field"] == "late_zi_day"
    _assert_no_canary(log_canary, captured, as_name, as_value)


# --- US3 `CAL_*` paths (tasks T121a; G2, SC-008, FR-032) ------------------------------


def test_us3_partial_input_errors_do_not_echo_values(
    log_canary: SyntheticCanary,
    captured: Captured,
    calendar_service: CalendarService,
) -> None:
    """Canary dates as Gregorian and lunar inputs on the three US3 error paths.

    The lunar canary 1987-06-05 is read as a lunar date: 1987 has a 閏六月, not a
    閏五月, so `{1987, 5, leap, 5}` (the canary's year and day) does not exist.
    """
    client = _calendar_client(calendar_service)
    year, month, day = (int(part) for part in log_canary.date_time[:10].split("-"))
    lunar_canary = {"year": year, "month": month, "is_leap_month": False, "day": day}
    cases = [
        (
            "CAL_ZI_HOUR_UNSPECIFIED",
            _canary_birth_moment(
                log_canary, time={"precision": "shichen", "branch": 0}
            ),
        ),
        (
            "CAL_INSUFFICIENT_INPUT",
            _canary_birth_moment(log_canary, date_uncertain=True),
        ),
        (
            "CAL_INSUFFICIENT_INPUT",
            _canary_birth_moment(
                log_canary, gregorian_date={"year": year, "month": month}
            ),
        ),
        (
            "CAL_INSUFFICIENT_INPUT",
            _canary_birth_moment(
                log_canary,
                calendar="lunar",
                gregorian_date=...,
                lunar_date={"year": year, "month": month, "day": day},
            ),
        ),
        (
            "CAL_INVALID_LUNAR_DATE",
            _canary_birth_moment(
                log_canary,
                calendar="lunar",
                gregorian_date=...,
                lunar_date={**lunar_canary, "month": month - 1, "is_leap_month": True},
            ),
        ),
        (
            "CAL_INVALID_LUNAR_DATE",
            _canary_birth_moment(
                log_canary,
                calendar="lunar",
                gregorian_date=...,
                lunar_date={**lunar_canary, "day": 31},
            ),
        ),
    ]
    responses = []
    for code, body in cases:
        response = client.post(BIRTH_MOMENT_PATH, json=body)
        assert response.status_code == 422, code
        assert _error_code(response) == code
        responses.append(response)
    _assert_no_canary(log_canary, captured, *responses)


# --- US4 lunar endpoints `CAL_*` paths (tasks T133a; G2, SC-008, FR-032) --------------


def test_us4_lunar_errors_do_not_echo_values(
    log_canary: SyntheticCanary,
    captured: Captured,
    calendar_service: CalendarService,
) -> None:
    """The canary date, zone and text on every `CAL_*` path of the lunar endpoints.

    The canary date 1987-06-05 read as a lunar date does not exist (1987 has a 閏六月,
    not a 閏五月); the canary zone `Asia/Kolkata` is valid, so it rides along on the
    other paths, and an invalid zone embeds the canary.
    """
    client = _calendar_client(calendar_service)
    canary = log_canary
    year, month, day = (int(part) for part in canary.date_time[:10].split("-"))
    canary_day = canary.date_time[:10]
    text = f"{canary.date_time} {canary.longitude} {canary.timezone}"
    lunar = {"year": year, "month": month, "is_leap_month": False, "day": day}
    bad_zone = f"{canary.timezone}/{canary.date_time}"
    posts: list[tuple[str, str, dict[str, Any]]] = [
        (
            FROM_GREGORIAN_PATH,
            "CAL_INVALID_DATETIME",
            {"date": canary.date_time, "timezone": canary.timezone},
        ),
        (
            FROM_GREGORIAN_PATH,
            "CAL_INVALID_DATETIME",
            {"date": canary_day.replace("-", ""), "timezone": canary.timezone},
        ),
        (
            FROM_GREGORIAN_PATH,
            "CAL_YEAR_OUT_OF_RANGE",
            {"date": f"2{canary_day[1:]}", "timezone": canary.timezone},
        ),
        (
            FROM_GREGORIAN_PATH,
            "CAL_TIMEZONE_INVALID",
            {"date": canary_day, "timezone": bad_zone},
        ),
        (
            FROM_GREGORIAN_PATH,
            "CAL_UNKNOWN_RULE_SETTING",
            {"date": canary_day, "timezone": canary.timezone, "settings": {text: "on"}},
        ),
        (
            FROM_GREGORIAN_PATH,
            "CAL_UNKNOWN_RULE_SETTING",
            {"date": canary_day, "settings": {"lunar_table_basis": text}},
        ),
        (
            TO_GREGORIAN_PATH,
            "CAL_INVALID_LUNAR_DATE",
            {
                "lunar_date": {**lunar, "month": month - 1, "is_leap_month": True},
                "timezone": canary.timezone,
            },
        ),
        (
            TO_GREGORIAN_PATH,
            "CAL_INVALID_LUNAR_DATE",
            {"lunar_date": {**lunar, "day": 31}, "timezone": canary.timezone},
        ),
        (
            TO_GREGORIAN_PATH,
            "CAL_YEAR_OUT_OF_RANGE",
            {"lunar_date": {**lunar, "year": 1898}, "timezone": canary.timezone},
        ),
        (
            TO_GREGORIAN_PATH,
            "CAL_YEAR_OUT_OF_RANGE",
            {
                "lunar_date": {
                    "year": 1899,
                    "month": 1,
                    "is_leap_month": False,
                    "day": day,
                },
                "timezone": canary.timezone,
            },
        ),
        (
            TO_GREGORIAN_PATH,
            "CAL_TIMEZONE_INVALID",
            {"lunar_date": lunar, "timezone": bad_zone},
        ),
        (
            TO_GREGORIAN_PATH,
            "CAL_UNKNOWN_RULE_SETTING",
            {"lunar_date": lunar, "settings": {text: "utc_plus_8"}},
        ),
        (
            TO_GREGORIAN_PATH,
            "CAL_UNKNOWN_RULE_SETTING",
            {"lunar_date": lunar, "settings": {"true_solar_time": text}},
        ),
    ]
    responses = []
    for path, code, body in posts:
        response = client.post(path, json=body)
        assert response.status_code == 422, code
        assert _error_code(response) == code
        responses.append(response)
    for lunar_year in (1898, 2101):
        response = client.get(
            LUNAR_YEARS_PATH.format(lunar_year=lunar_year),
            params={"at": canary.date_time, "tz": canary.timezone},
        )
        assert response.status_code == 422
        assert _error_code(response) == "CAL_YEAR_OUT_OF_RANGE"
        responses.append(response)
    unknown = [r for r in responses if r.json()["error"]["details"].get("field")]
    assert {r.json()["error"]["details"]["field"] for r in unknown} == {
        "<unknown>",
        "lunar_table_basis",
        "true_solar_time",
    }
    _assert_no_canary(canary, captured, *responses)


# --- US5 longitude `CAL_*` paths (tasks T149a; G2, SC-008, FR-032) --------------------


def test_us5_longitude_errors_do_not_echo_values(
    log_canary: SyntheticCanary,
    captured: Captured,
    calendar_service: CalendarService,
) -> None:
    """The canary birth moment with true solar time on, on both longitude errors.

    The out-of-range variants embed the canary longitude text `123.4567`, so an echo of
    the value would be caught by the canary forms.
    """
    client = _calendar_client(calendar_service)
    canary = log_canary
    longitude = float(canary.longitude)
    tst_on = {"true_solar_time": "on"}
    shichen = {"precision": "shichen", "branch": 2}
    cases: list[tuple[str, dict[str, Any]]] = [
        (
            "CAL_LONGITUDE_REQUIRED",
            _canary_birth_moment(canary, longitude=..., settings=tst_on),
        ),
        (
            "CAL_LONGITUDE_REQUIRED",
            _canary_birth_moment(canary, longitude=None, settings=tst_on),
        ),
        (
            "CAL_LONGITUDE_INVALID",
            _canary_birth_moment(canary, longitude=1000 + longitude, settings=tst_on),
        ),
        (
            "CAL_LONGITUDE_INVALID",
            _canary_birth_moment(canary, longitude=-(1000 + longitude)),
        ),
        (
            "CAL_LONGITUDE_INVALID",
            _canary_birth_moment(
                canary, longitude=1000 + longitude, settings=tst_on, time=shichen
            ),
        ),
    ]
    responses = []
    for code, body in cases:
        response = client.post(BIRTH_MOMENT_PATH, json=body)
        assert response.status_code == 422, code
        assert _error_code(response) == code
        responses.append(response)
    for token in ("NaN", "Infinity", "-Infinity"):
        body = _canary_birth_moment(canary, longitude=..., settings=tst_on)
        content = json.dumps(body)[:-1] + f', "longitude": {token}}}'
        response = client.post(
            BIRTH_MOMENT_PATH,
            content=content,
            headers={"content-type": "application/json"},
        )
        assert response.status_code == 422, token
        assert _error_code(response) == "CAL_LONGITUDE_INVALID"
        responses.append(response)
    _assert_no_canary(canary, captured, *responses)


# --- BaZi endpoint (002 tasks T168; FR-051, SC-009, R-21) -----------------------------

BAZI_CHART_PATH = "/api/v1/bazi/chart"
#: The gender every canary request carries. It never appears in a log or an error body;
#: only `BAZI_GENDER_INVALID` lists it, as the fixed vocabulary of `allowed_values`.
CANARY_GENDER = "female"
#: A gender value outside the vocabulary, recognisable if it is echoed.
CANARY_GENDER_INVALID = "canary-gender-7e4c"
#: The canary moment as an instant (Asia/Kolkata is UTC+05:30) and as the `repr` of the
#: request, domain and `datetime` objects that hold it.
BAZI_CANARY_FORMS = (
    "1987-06-04T23:02",
    "1987-06-04 23:02",
    "year=1987",
    "month=6, day=5",
    "hour=4, minute=32",
    "datetime(1987, 6, 5",
    "date(1987, 6, 5",
    "'minute': 32",
    '"minute": 32',
    '"minute":32',
    CANARY_GENDER,
    CANARY_GENDER_INVALID,
)


def _bazi_canary(canary: SyntheticCanary) -> SyntheticCanary:
    return dataclasses.replace(canary, forms=(*canary.forms, *BAZI_CANARY_FORMS))


def _bazi_body(canary: SyntheticCanary, **changes: object) -> dict[str, Any]:
    return _canary_birth_moment(canary, **{"gender": CANARY_GENDER, **changes})


def _post_chart(client: TestClient, body: dict[str, Any], **kwargs: Any) -> Any:
    return client.post(BAZI_CHART_PATH, json=body, **kwargs)


class _FailingBaziService:
    """Crashes the way a real defect would: chained errors that quote the input."""

    def chart(self, inp: object) -> NoReturn:
        try:
            raise ValueError(f"cannot place {inp!r}")
        except ValueError as cause:
            raise RuntimeError(f"chart failed for {inp!r}") from cause


def test_bazi_canary_forms_recognise_a_rendered_request(
    log_canary: SyntheticCanary,
) -> None:
    """The structured forms are what a leaked `repr` or `str` really looks like."""
    from hbof.bazi.api.schemas import BaziChartRequest

    body = _bazi_body(log_canary)
    request = BaziChartRequest.model_validate(body)
    for rendered in (
        repr(request),
        repr(request.to_domain()),
        repr(body),
        json.dumps(body),
        request.model_dump_json(),
    ):
        hits = [form for form in BAZI_CANARY_FORMS if form in rendered]
        assert CANARY_GENDER in hits
        assert len(hits) >= 2, rendered


@pytest.mark.parametrize(
    "changes",
    [
        {},
        {"calendar_settings": {"true_solar_time": "on"}},
        {"time": {"precision": "shichen", "branch": 2}},
        {"time": {"precision": "unknown"}},
        # The day before 芒種 1987-06-06: an unknown time on the 6th gives candidates.
        {
            "gregorian_date": {"year": 1987, "month": 6, "day": 6},
            "time": {"precision": "unknown"},
        },
        {"bazi_settings": {"shensha_set": "extended", "tongzi_sha": "on"}},
        {"bazi_settings": {"shensha_set": "core"}},
    ],
    ids=[
        "grade-a",
        "true-solar-time",
        "grade-b",
        "grade-c",
        "candidates",
        "extended",
        "core",
    ],
)
def test_bazi_success_keeps_the_canary_out_of_logs_and_headers(
    changes: dict[str, Any],
    log_canary: SyntheticCanary,
    captured: Captured,
    calendar_service: CalendarService,
) -> None:
    client = _calendar_client(calendar_service)
    response = _post_chart(
        client,
        _bazi_body(log_canary, **changes),
        params={"at": log_canary.date_time, "tz": log_canary.timezone},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["meta"]["gender"] == CANARY_GENDER  # body not inspected
    if changes.get("gregorian_date"):
        assert body["result_kind"] == "candidates"
    else:
        assert "pillar_void" in body["chart"]["pillars"]["year"]
    _assert_no_canary_outside_body(_bazi_canary(log_canary), captured, response)


def _bazi_422_cases(canary: SyntheticCanary) -> list[tuple[str, dict[str, Any]]]:
    """Every 422 code of the endpoint, each with canary values in the request."""
    text = _canary_text(canary)
    year, month, day = (int(part) for part in canary.date_time[:10].split("-"))
    lunar = {"year": year, "month": month, "is_leap_month": False, "day": day}
    longitude = float(canary.longitude)
    tst_on = {"true_solar_time": "on"}
    lunar_input = {"calendar": "lunar", "gregorian_date": ...}
    return [
        ("BAZI_GENDER_REQUIRED", _bazi_body(canary, gender=...)),
        ("BAZI_GENDER_REQUIRED", _bazi_body(canary, gender=None)),
        (
            "BAZI_UNKNOWN_RULE_SETTING",
            _bazi_body(canary, bazi_settings={"earth_growth": f"{text} female"}),
        ),
        (  # an unknown setting name is reported as `<unknown>` (FR-051)
            "BAZI_UNKNOWN_RULE_SETTING",
            _bazi_body(canary, bazi_settings={f"{text} female": "on"}),
        ),
        *(
            (code, {**body, "gender": CANARY_GENDER})
            for code, body in _cal_error_cases(canary)
        ),
        (
            "CAL_UNKNOWN_RULE_SETTING",
            _bazi_body(canary, calendar_settings={"late_zi_day": f"{text} female"}),
        ),
        (
            "CAL_ZI_HOUR_UNSPECIFIED",
            _bazi_body(canary, time={"precision": "shichen", "branch": 0}),
        ),
        ("CAL_INSUFFICIENT_INPUT", _bazi_body(canary, date_uncertain=True)),
        (
            "CAL_INVALID_LUNAR_DATE",
            _bazi_body(canary, lunar_date={**lunar, "day": 31}, **lunar_input),
        ),
        (
            "CAL_LONGITUDE_REQUIRED",
            _bazi_body(canary, longitude=..., calendar_settings=tst_on),
        ),
        ("CAL_LONGITUDE_INVALID", _bazi_body(canary, longitude=1000 + longitude)),
    ]


def test_bazi_422_responses_do_not_echo_values(
    log_canary: SyntheticCanary, captured: Captured, calendar_service: CalendarService
) -> None:
    client = _calendar_client(
        calendar_service, rate_limit_per_minute=10_000, rate_limit_burst=10_000
    )
    responses = []
    cases = _bazi_422_cases(log_canary)
    for code, body in cases:
        response = _post_chart(client, body)
        assert response.status_code == 422, code
        assert _error_code(response) == code
        responses.append(response)
    # FR-050: with `BAZI_GENDER_INVALID` (below) these are all fifteen 422 codes.
    assert len({code for code, _ in cases}) == 14
    _assert_no_canary(_bazi_canary(log_canary), captured, *responses)


def test_bazi_invalid_gender_is_never_echoed(
    log_canary: SyntheticCanary, captured: Captured, calendar_service: CalendarService
) -> None:
    client = _calendar_client(calendar_service)
    values = (
        CANARY_GENDER_INVALID,
        CANARY_GENDER.upper(),
        f"{CANARY_GENDER} ",
        _canary_text(log_canary),
    )
    responses = [
        _post_chart(client, _bazi_body(log_canary, gender=value)) for value in values
    ]
    for response in responses:
        assert response.status_code == 422
        assert _error_code(response) == "BAZI_GENDER_INVALID"
        # The same fixed vocabulary whatever was sent: nothing is derived from it.
        details = response.json()["error"]["details"]
        assert details == {"field": "gender", "allowed_values": ["male", "female"]}
        assert CANARY_GENDER_INVALID not in response.text
        assert CANARY_GENDER.upper() not in response.text
        assert f"{CANARY_GENDER} " not in response.text
        assert not [form for form in log_canary.forms if form in response.text]
    _assert_no_canary_outside_body(_bazi_canary(log_canary), captured, *responses)


def test_bazi_malformed_body_does_not_echo_values_or_names(
    log_canary: SyntheticCanary, captured: Captured, calendar_service: CalendarService
) -> None:
    client = _calendar_client(calendar_service)
    text = f"{_canary_text(log_canary)} {CANARY_GENDER}"
    wrong_types = _bazi_body(
        log_canary, longitude=text, gregorian_date=log_canary.date_time
    )
    unknown_names = _bazi_body(log_canary)
    unknown_names["time"][text] = CANARY_GENDER
    unknown_names[log_canary.date_time] = CANARY_GENDER
    responses = [
        _post_chart(client, wrong_types),
        _post_chart(client, _bazi_body(log_canary, gender=[CANARY_GENDER, text])),
        _post_chart(client, unknown_names),
        client.post(
            BAZI_CHART_PATH,
            content=f"{{{text}".encode(),
            headers={"content-type": "application/json"},
        ),
    ]
    for response in responses:
        assert response.status_code == 400, response.text
        assert _error_code(response) == "API_REQUEST_MALFORMED"
    assert sorted(responses[2].json()["error"]["details"]["fields"]) == [
        "body.<unknown>",
        "body.time.minute.<unknown>",
    ]
    _assert_no_canary(_bazi_canary(log_canary), captured, *responses)


def test_bazi_payload_too_large_does_not_echo_values(
    log_canary: SyntheticCanary, captured: Captured, calendar_service: CalendarService
) -> None:
    client = _calendar_client(calendar_service)
    content = json.dumps(_bazi_body(log_canary)) * 50
    assert len(content) > 4096
    response = client.post(
        BAZI_CHART_PATH,
        content=content.encode(),
        headers={"content-type": "application/json"},
    )
    assert response.status_code == 413
    assert _error_code(response) == "API_PAYLOAD_TOO_LARGE"
    _assert_no_canary(_bazi_canary(log_canary), captured, response)


def test_bazi_rate_limited_does_not_echo_values(
    log_canary: SyntheticCanary, captured: Captured, calendar_service: CalendarService
) -> None:
    client = _calendar_client(
        calendar_service, rate_limit_per_minute=1, rate_limit_burst=1
    )
    body = _bazi_body(log_canary)
    assert _post_chart(client, body).status_code == 200
    limited = _post_chart(client, body)
    assert limited.status_code == 429
    assert _error_code(limited) == "BAZI_RATE_LIMITED"
    _assert_no_canary(_bazi_canary(log_canary), captured, limited)


def test_bazi_transport_rejections_do_not_echo_values(
    log_canary: SyntheticCanary, captured: Captured, calendar_service: CalendarService
) -> None:
    client = _calendar_client(calendar_service)
    body = _bazi_body(log_canary)
    query = {"at": log_canary.date_time, "gender": CANARY_GENDER}
    origin = _post_chart(
        client, body, params=query, headers={"Origin": "https://evil.example.net"}
    )
    method = client.put(BAZI_CHART_PATH, params=query, json=body)
    missing = client.post(
        f"{BAZI_CHART_PATH}/{log_canary.date_time}/{CANARY_GENDER}", json=body
    )
    assert [r.status_code for r in (origin, method, missing)] == [403, 405, 404]
    _assert_no_canary(_bazi_canary(log_canary), captured, origin, method, missing)


@pytest.mark.parametrize("failure", ["calendar", "bazi"])
def test_bazi_internal_error_keeps_the_input_out_of_logs_and_traces(
    failure: str,
    log_canary: SyntheticCanary,
    captured: Captured,
    calendar_service: CalendarService,
) -> None:
    """A crash whose (chained) messages quote the input is logged by type only."""
    app = (
        _app(_FailingService(log_canary))
        if failure == "calendar"
        else _app(calendar_service, bazi_service=_FailingBaziService())
    )
    response = _post_chart(TestClient(app), _bazi_body(log_canary))
    assert response.status_code == 500
    assert _error_code(response) == "API_INTERNAL_ERROR"
    assert response.json()["error"]["details"] == {}
    crashes = [r for r in captured.records() if r.__dict__.get("exc_type")]
    assert [r.__dict__["exc_type"] for r in crashes] == ["RuntimeError"]
    assert [r.exc_info for r in crashes] == [None]  # no traceback to render
    _assert_no_canary(_bazi_canary(log_canary), captured, response)
