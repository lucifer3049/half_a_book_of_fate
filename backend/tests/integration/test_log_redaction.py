"""T082a: no input value reaches a log, stderr or response (SC-008, FR-032) — skeleton.

The real app (`create_app()`) receives requests carrying the synthetic canary of
`tests/conftest.py` (1987-06-05 04:32, longitude 123.4567, `Asia/Kolkata`) on every
error path reachable in Phase 2F. The calendar endpoints do not exist yet (T101), so
the cases that need a request body or an injected failure use probe routes mounted on
the app instance inside this test only.

Captured: the application's caplog records (rendered by the whitelist JSON formatter
and by a plain formatter, plus every record attribute; the test client's own `httpx2`
request log is not the application's and is left out), stderr written through a JSON
handler, and the response body and headers. Every formatted form of the canary must
appear 0 times.

Only cases that are green in this phase are listed (no skip/xfail placeholders); the
user stories add their `CAL_*` error paths in T094a, T108a, T121a, T133a, T149a and the
success-path rules arrive with T156. T094a (US1) sends the canary birth moment to the
real `POST /api/v1/calendar/birth-moment` with the real service and triggers
`CAL_TIMEZONE_MISSING`, `CAL_TIMEZONE_INVALID` (canary zone), `CAL_INVALID_DATETIME`
(canary `calendar` and `occurrence` values), `CAL_YEAR_OUT_OF_RANGE`,
`CAL_NONEXISTENT_LOCAL_TIME` and `CAL_AMBIGUOUS_LOCAL_TIME`. T108a (US2) triggers
`CAL_UNKNOWN_RULE_SETTING` with the canary as an unknown `settings` field name and as
the value of a known field; an unknown field is reported as `"<unknown>"`. T121a (US3)
triggers `CAL_ZI_HOUR_UNSPECIFIED`, `CAL_INSUFFICIENT_INPUT` (incomplete Gregorian and
lunar dates, `date_uncertain = true`) and `CAL_INVALID_LUNAR_DATE` with the canary
date as Gregorian and lunar input. T133a (US4) sends the canary to the three lunar
endpoints and triggers `CAL_INVALID_LUNAR_DATE`, `CAL_INVALID_DATETIME`,
`CAL_YEAR_OUT_OF_RANGE`, `CAL_TIMEZONE_INVALID` and `CAL_UNKNOWN_RULE_SETTING` (the
canary as an unknown `settings` field name and as a known field's value). T149a (US5)
sends the canary birth moment with true solar time on and triggers
`CAL_LONGITUDE_REQUIRED` (no longitude) and `CAL_LONGITUDE_INVALID` with out-of-range
variants that still contain the canary longitude (`1123.4567`, `-1123.4567`) and with
`NaN` / `Infinity` tokens, on grade A and on a grade B window.
"""

from __future__ import annotations

import json
import logging
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, ConfigDict

from hbof.calendar import CalendarService
from hbof.shared.config import AppSettings, Environment
from hbof.shared.http.access_log import ACCESS_LOGGER_NAME, UNMATCHED_ROUTE
from hbof.shared.logging import JsonFormatter
from tests.conftest import SyntheticCanary

ALLOWED_ORIGIN = "https://app.example.com"
PROBE_PATH = "/api/v1/calendar/_probe"
CRASH_PATH = "/api/v1/calendar/_crash"


class _ProbeBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    longitude: float
    timezone: str


def _app(canary: SyntheticCanary) -> FastAPI:
    from hbof.main import create_app

    app = create_app(
        AppSettings(env=Environment.DEVELOPMENT, cors_allowed_origins=(ALLOWED_ORIGIN,))
    )
    app.state.ready = True

    @app.post(PROBE_PATH)
    def probe(body: _ProbeBody) -> dict[str, str]:
        return {"ok": "yes"}

    @app.post(CRASH_PATH)
    def crash() -> dict[str, str]:
        raise RuntimeError(
            f"boom {canary.date_time} {canary.longitude} {canary.timezone}"
        )

    return app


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


def _error_code(response: Any) -> str:
    return response.json()["error"]["code"]


def _canary_body(canary: SyntheticCanary) -> dict[str, str]:
    return {
        "date_time": canary.date_time,
        "longitude": canary.longitude,
        "timezone": canary.timezone,
    }


def test_malformed_body_does_not_echo_values(
    log_canary: SyntheticCanary, captured: Captured
) -> None:
    client = TestClient(_app(log_canary))
    response = client.post(
        PROBE_PATH,
        json={
            "longitude": f"{log_canary.longitude} {log_canary.timezone}",
            "timezone": log_canary.timezone,
        },
    )
    assert response.status_code == 400
    assert _error_code(response) == "API_REQUEST_MALFORMED"
    _assert_no_canary(log_canary, captured, response)


def test_canary_as_unknown_key_becomes_unknown_segment(
    log_canary: SyntheticCanary, captured: Captured
) -> None:
    client = TestClient(_app(log_canary))
    response = client.post(
        PROBE_PATH,
        json={
            "longitude": 1.0,
            "timezone": "UTC",
            log_canary.date_time: 1,
            log_canary.timezone: 2,
        },
    )
    assert response.status_code == 400
    assert _error_code(response) == "API_REQUEST_MALFORMED"
    fields = response.json()["error"]["details"]["fields"]
    assert fields == ["body.<unknown>"]
    _assert_no_canary(log_canary, captured, response)


def test_payload_too_large_does_not_echo_values(
    log_canary: SyntheticCanary, captured: Captured
) -> None:
    client = TestClient(_app(log_canary))
    filler = json.dumps(_canary_body(log_canary)) * 100  # > 4 KiB
    response = client.post(
        "/api/v1/calendar/birth-moment",
        content=filler.encode("utf-8"),
        headers={"content-type": "application/json"},
    )
    assert response.status_code == 413
    assert _error_code(response) == "API_PAYLOAD_TOO_LARGE"
    _assert_no_canary(log_canary, captured, response)


def test_not_found_logs_unmatched_route_not_the_path(
    log_canary: SyntheticCanary, captured: Captured
) -> None:
    client = TestClient(_app(log_canary))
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


def test_origin_not_allowed_does_not_echo_values(
    log_canary: SyntheticCanary, captured: Captured
) -> None:
    client = TestClient(_app(log_canary))
    response = client.post(
        PROBE_PATH,
        params={"at": log_canary.date_time},
        json=_canary_body(log_canary),
        headers={"Origin": "https://evil.example.net"},
    )
    assert response.status_code == 403
    assert _error_code(response) == "API_ORIGIN_NOT_ALLOWED"
    _assert_no_canary(log_canary, captured, response)


def test_internal_error_does_not_log_the_exception_message(
    log_canary: SyntheticCanary, captured: Captured
) -> None:
    client = TestClient(_app(log_canary))
    response = client.post(CRASH_PATH, json=_canary_body(log_canary))
    assert response.status_code == 500
    assert _error_code(response) == "API_INTERNAL_ERROR"
    assert response.json()["error"]["details"] == {}
    exc_types = [r.__dict__.get("exc_type") for r in captured.records()]
    assert "RuntimeError" in exc_types  # logged, but by type only
    _assert_no_canary(log_canary, captured, response)


# --- US1 `CAL_*` error paths through the real endpoints (tasks T094a; G2) -------------

BIRTH_MOMENT_PATH = "/api/v1/calendar/birth-moment"


def _calendar_client(calendar_service: CalendarService) -> TestClient:
    from hbof.main import create_app

    app = create_app(
        AppSettings(
            env=Environment.DEVELOPMENT, cors_allowed_origins=(ALLOWED_ORIGIN,)
        ),
        calendar_service=calendar_service,
    )
    app.state.ready = True
    return TestClient(app)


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

FROM_GREGORIAN_PATH = "/api/v1/calendar/lunar/from-gregorian"
TO_GREGORIAN_PATH = "/api/v1/calendar/lunar/to-gregorian"
LUNAR_YEARS_PATH = "/api/v1/calendar/lunar/years/{lunar_year}"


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
