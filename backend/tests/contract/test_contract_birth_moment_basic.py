"""T094 (part 2): `POST /api/v1/calendar/birth-moment` (grade A) against the contract.

US1; FR-001–FR-004, FR-031, FR-032, FR-036; research R-10 (SPEC-R2-002, plan R13),
R-17 (tooling T011); plan TD-1 (request schemas check types only).

- A grade-A request answers 200 with a body that validates strictly against
  `CalendarResult` (`Cache-Control: no-store`).
- `CAL_TIMEZONE_MISSING`, `CAL_TIMEZONE_INVALID`, `CAL_INVALID_DATETIME`,
  `CAL_YEAR_OUT_OF_RANGE`, `CAL_NONEXISTENT_LOCAL_TIME` and `CAL_AMBIGUOUS_LOCAL_TIME`
  answer 422 with an `ErrorResponse`.
- `occurrence = "third"` (a string with an unknown value) is 422 `CAL_INVALID_DATETIME`;
  `occurrence = 1` (wrong type) is 400 `API_REQUEST_MALFORMED`.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient

from hbof.calendar import CalendarService
from hbof.calendar.api.schemas import CalendarResult
from hbof.main import create_app
from hbof.shared.config import AppSettings, Environment
from hbof.shared.errors import ErrorResponse

Validator = Callable[[type[Any], str | bytes], Any]

PATH = "/api/v1/calendar/birth-moment"
SETTINGS = AppSettings(
    env=Environment.DEVELOPMENT, rate_limit_per_minute=10_000, rate_limit_burst=10_000
)
GRADE_A: dict[str, Any] = {
    "calendar": "gregorian",
    "gregorian_date": {"year": 2024, "month": 2, "day": 4},
    "time": {"precision": "minute", "hour": 17, "minute": 0},
    "timezone": "Asia/Taipei",
}


@pytest.fixture
def client(calendar_service: CalendarService) -> TestClient:
    return TestClient(create_app(SETTINGS, calendar_service=calendar_service))


def _with(**changes: Any) -> dict[str, Any]:
    body = json.loads(json.dumps(GRADE_A))
    for key, value in changes.items():
        if value is ...:
            body.pop(key, None)
        else:
            body[key] = value
    return body


def _date(year: int, month: int, day: int) -> dict[str, int]:
    return {"year": year, "month": month, "day": day}


def _time(hour: int, minute: int) -> dict[str, Any]:
    return {"precision": "minute", "hour": hour, "minute": minute}


def test_grade_a_result_matches_calendar_result(
    client: TestClient, response_validator: Validator
) -> None:
    response = client.post(PATH, json=GRADE_A)
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert response.headers["cache-control"] == "no-store"
    result = response_validator(CalendarResult, response.content)
    assert result.data_quality_grade == "A"
    assert result.is_after_lichun is True
    body = response.json()
    assert body["moment"]["instant_utc"] == "2024-02-04T09:00:00Z"
    assert body["moment"]["clock_local"] == "2024-02-04T17:00:00+08:00"
    assert body["moment"]["local_standard"] == "2024-02-04T17:00:00"
    assert body["jie_interval"]["start_jie"] == {
        "code": "lichun",
        "kind": "jie",
        "longitude_deg": 315,
        "instant_utc": "2024-02-04T08:27:00Z",
    }
    assert body["evidence"]["day_pillar_anchor"] == {"date": "1949-10-01", "index": 0}
    assert body["settings_applied"] == {
        "year_boundary": "lichun",
        "late_zi_day": "advance",
        "late_zi_hour_stem_basis": "follow_day_pillar",
        "true_solar_time": "off",
        "lunar_table_basis": "utc_plus_8",
    }


def test_explicit_nulls_equal_omitted_optional_fields(client: TestClient) -> None:
    omitted = client.post(PATH, json=GRADE_A)
    nulls = client.post(
        PATH,
        json=_with(
            lunar_date=None,
            occurrence=None,
            longitude=None,
            settings=None,
            date_uncertain=False,
        ),
    )
    assert nulls.status_code == 200
    assert nulls.content == omitted.content


def test_longitude_with_tst_off_is_kept(
    client: TestClient, response_validator: Validator
) -> None:
    response = client.post(PATH, json=_with(longitude=121.5))
    assert response.status_code == 200
    response_validator(CalendarResult, response.content)
    assert response.json()["true_solar_time"] == {
        "applied": False,
        "not_applied_reason": None,
        "longitude": 121.5,
        "longitude_correction_seconds": None,
        "equation_of_time_seconds": None,
        "total_correction_seconds": None,
        "longitude_correction_minutes": None,
        "equation_of_time_minutes": None,
        "total_correction_minutes": None,
        "corrected_local": None,
    }


def test_ambiguous_time_with_occurrence(client: TestClient) -> None:
    response = client.post(
        PATH,
        json=_with(
            gregorian_date=_date(1979, 9, 30),
            time=_time(23, 30),
            occurrence="second",
        ),
    )
    assert response.status_code == 200
    moment = response.json()["moment"]
    assert moment["occurrence"] == "second"
    assert moment["instant_utc"] == "1979-09-30T15:30:00Z"
    assert moment["utc_offset"] == "+08:00"
    assert moment["is_dst"] is False


ERROR_CASES = [
    pytest.param(_with(timezone=...), "CAL_TIMEZONE_MISSING", id="tz-omitted"),
    pytest.param(_with(timezone=None), "CAL_TIMEZONE_MISSING", id="tz-null"),
    pytest.param(_with(timezone=""), "CAL_TIMEZONE_MISSING", id="tz-empty"),
    pytest.param(_with(timezone="   "), "CAL_TIMEZONE_MISSING", id="tz-blank"),
    pytest.param(_with(timezone="Mars/Olympus"), "CAL_TIMEZONE_INVALID", id="tz-bad"),
    pytest.param(_with(timezone="A" * 3000), "CAL_TIMEZONE_INVALID", id="tz-very-long"),
    pytest.param(
        _with(gregorian_date=_date(2023, 2, 30)), "CAL_INVALID_DATETIME", id="feb-30"
    ),
    pytest.param(_with(time=_time(24, 0)), "CAL_INVALID_DATETIME", id="hour-24"),
    pytest.param(_with(calendar="julian"), "CAL_INVALID_DATETIME", id="calendar"),
    pytest.param(_with(occurrence="third"), "CAL_INVALID_DATETIME", id="occ-third"),
    pytest.param(
        _with(lunar_date={"year": 2024, "month": 1, "is_leap_month": False, "day": 1}),
        "CAL_INVALID_DATETIME",
        id="both-dates",
    ),
    pytest.param(
        _with(gregorian_date=_date(1899, 12, 31)),
        "CAL_YEAR_OUT_OF_RANGE",
        id="year-1899",
    ),
    pytest.param(
        _with(gregorian_date=_date(10000, 5, 1)),
        "CAL_YEAR_OUT_OF_RANGE",
        id="year-10000",
    ),
    pytest.param(
        _with(gregorian_date=_date(1979, 7, 1), time=_time(0, 30)),
        "CAL_NONEXISTENT_LOCAL_TIME",
        id="nonexistent",
    ),
    pytest.param(
        _with(gregorian_date=_date(1979, 9, 30), time=_time(23, 30)),
        "CAL_AMBIGUOUS_LOCAL_TIME",
        id="ambiguous",
    ),
    pytest.param(
        _with(gregorian_date=None), "CAL_INSUFFICIENT_INPUT", id="no-date-object"
    ),
    pytest.param(
        _with(settings={"unknown_setting": "x"}),
        "CAL_UNKNOWN_RULE_SETTING",
        id="unknown-setting",
    ),
    pytest.param(_with(longitude=200.0), "CAL_LONGITUDE_INVALID", id="longitude-range"),
]


@pytest.mark.parametrize(("body", "code"), ERROR_CASES)
def test_domain_errors_are_422_error_responses(
    client: TestClient, response_validator: Validator, body: dict[str, Any], code: str
) -> None:
    response = client.post(PATH, json=body)
    assert response.status_code == 422
    assert response.headers["cache-control"] == "no-store"
    parsed = response_validator(ErrorResponse, response.content)
    assert parsed.error.code.value == code
    assert set(response.json()) == {"error"}


def test_nonexistent_time_details(client: TestClient) -> None:
    response = client.post(
        PATH, json=_with(gregorian_date=_date(1979, 7, 1), time=_time(0, 30))
    )
    assert response.json()["error"]["details"] == {
        "offset_before": "+08:00",
        "offset_after": "+09:00",
        "gap_minutes": 60,
    }


def test_ambiguous_time_details(client: TestClient) -> None:
    response = client.post(
        PATH, json=_with(gregorian_date=_date(1979, 9, 30), time=_time(23, 30))
    )
    assert response.json()["error"]["details"] == {
        "candidates": [
            {"occurrence": "first", "utc_offset": "+09:00", "is_dst": True},
            {"occurrence": "second", "utc_offset": "+08:00", "is_dst": False},
        ]
    }


@pytest.mark.parametrize(
    "longitude", ["NaN", "Infinity", "-Infinity"], ids=["nan", "inf", "-inf"]
)
def test_non_finite_longitude_reaches_the_domain(
    client: TestClient, longitude: str
) -> None:
    content = json.dumps(GRADE_A)[:-1] + f', "longitude": {longitude}}}'
    response = client.post(
        PATH, content=content, headers={"content-type": "application/json"}
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "CAL_LONGITUDE_INVALID"


MALFORMED_CASES = [
    pytest.param(_with(occurrence=1), id="occurrence-int"),
    pytest.param(_with(calendar=1), id="calendar-int"),
    pytest.param(_with(calendar=...), id="calendar-missing"),
    pytest.param(_with(time=...), id="time-missing"),
    pytest.param(_with(timezone=8), id="timezone-int"),
    pytest.param(_with(gregorian_date={"year": True, "month": 2, "day": 4}), id="bool"),
    pytest.param(_with(gregorian_date={"year": 2024.0, "month": 2}), id="float-year"),
    pytest.param(_with(gregorian_date={"year": "2024"}), id="string-year"),
    pytest.param(_with(gregorian_date={"month": 2, "day": 4}), id="no-year"),
    pytest.param(_with(time={"precision": "second", "hour": 1}), id="precision"),
    pytest.param(_with(time={"precision": "minute", "hour": 1}), id="no-minute"),
    pytest.param(_with(longitude=True), id="longitude-bool"),
    pytest.param(_with(longitude="121.5"), id="longitude-string"),
    pytest.param(_with(date_uncertain=None), id="date-uncertain-null"),
    pytest.param(_with(date_uncertain="no"), id="date-uncertain-string"),
    pytest.param(_with(settings={"true_solar_time": 1}), id="setting-int"),
    pytest.param(_with(extra_field=1), id="unknown-field"),
    pytest.param(
        _with(gregorian_date={"year": 2024, "month": 2, "day": 4, "hour": 1}),
        id="unknown-nested-field",
    ),
]


@pytest.mark.parametrize("body", MALFORMED_CASES)
def test_type_errors_are_400_malformed(
    client: TestClient, response_validator: Validator, body: dict[str, Any]
) -> None:
    response = client.post(PATH, json=body)
    assert response.status_code == 400
    parsed = response_validator(ErrorResponse, response.content)
    assert parsed.error.code.value == "API_REQUEST_MALFORMED"
