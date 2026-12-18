"""T121: `POST /api/v1/calendar/birth-moment` partial results (US3).

FR-021, FR-022, FR-028, FR-031; data-model §2.3, §2.12, §2.14; plan R3-02, R9, R12;
research R-10, R-17 (tooling T011).

- Grades B, C and D answer 200 with `moment.kind = window`, and the body validates
  strictly against `CalendarResult` (candidates, limitations and `NormalizedMoment`
  included). The inputs below all have undetermined fields, so `is_partial = true`.
- `CAL_ZI_HOUR_UNSPECIFIED`, `CAL_INSUFFICIENT_INPUT` and `CAL_INVALID_LUNAR_DATE`
  are 422 `ErrorResponse`s; a lunar date with only `year` is 422 (`LunarDateParts`),
  never 400 (plan R9).
- DST-period responses with null `judgment_date` / `effective_date` and null
  `evidence.late_zi_advanced` / `lunar_month_source` / `lunar_new_year_date` still
  validate (plan R3-02); grade B reports `judgment_basis = local_standard_window`.

Here only the `LunarDateInput` model is checked (all four fields required, unlike
`LunarDateParts`); the `/lunar/to-gregorian` route itself (a missing field or
`is_leap_month: 1` → 400) is covered by the US4 contract tests in
`test_contract_lunar.py` (T133).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Final

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from hbof.calendar import CalendarService
from hbof.calendar.api.schemas import CalendarResult, LunarDateInput, LunarDateParts
from hbof.main import create_app
from hbof.shared.config import AppSettings, Environment
from hbof.shared.errors import ErrorResponse

Validator = Callable[[type[Any], str | bytes], Any]

PATH: Final = "/api/v1/calendar/birth-moment"
SETTINGS: Final = AppSettings(
    env=Environment.DEVELOPMENT, rate_limit_per_minute=10_000, rate_limit_burst=10_000
)


@pytest.fixture
def client(calendar_service: CalendarService) -> TestClient:
    return TestClient(create_app(SETTINGS, calendar_service=calendar_service))


def _gregorian(
    day: str, time: dict[str, Any], zone: str = "Asia/Taipei", **extra: Any
) -> dict[str, Any]:
    year, month, date_of_month = (int(part) for part in day.split("-"))
    body: dict[str, Any] = {
        "calendar": "gregorian",
        "gregorian_date": {"year": year, "month": month, "day": date_of_month},
        "time": time,
        "timezone": zone,
    }
    body.update(extra)
    return body


UNKNOWN: Final = {"precision": "unknown"}


def _lunar(
    lunar_date: dict[str, Any], time: dict[str, Any] | None = None
) -> dict[str, Any]:
    return {
        "calendar": "lunar",
        "lunar_date": lunar_date,
        "time": time or UNKNOWN,
        "timezone": "Asia/Taipei",
    }


PARTIAL_REQUESTS: Final = {
    "grade-b-jie-in-shichen": (
        "B",
        _gregorian("2000-10-08", {"precision": "shichen", "branch": 4}),
    ),
    "grade-b-dst": (
        "B",
        _gregorian("1979-08-15", {"precision": "shichen", "branch": 4}),
    ),
    "grade-c": ("C", _gregorian("1996-06-18", UNKNOWN)),
    "grade-c-lichun-day": ("C", _gregorian("2024-02-04", UNKNOWN)),
    "grade-d": (
        "D",
        _lunar({"year": 1996, "month": 5, "is_leap_month": False, "day": 3}),
    ),
}


@pytest.mark.parametrize("name", list(PARTIAL_REQUESTS))
def test_partial_grades_answer_200_and_match_the_schema(
    client: TestClient, response_validator: Validator, name: str
) -> None:
    grade, body = PARTIAL_REQUESTS[name]
    response = client.post(PATH, json=body)
    assert response.status_code == 200
    response_validator(CalendarResult, response.content)
    result = response.json()
    assert result["data_quality_grade"] == grade
    assert result["is_partial"] is True
    assert result["undetermined_fields"]
    moment = result["moment"]
    assert moment["kind"] == "window"
    assert moment["instant_utc"] is None
    assert moment["clock_local"] is None
    assert moment["local_standard"] is None
    assert moment["window_start_utc"] is not None
    assert moment["window_end_utc"] is not None
    assert len(result["candidates"]) in (0, 2)


def test_candidates_and_limitations_are_serialized(
    client: TestClient, response_validator: Validator
) -> None:
    response = client.post(PATH, json=_gregorian("2024-02-04", UNKNOWN))
    response_validator(CalendarResult, response.content)
    result = response.json()
    assert [c["condition"] for c in result["candidates"]] == [
        "before_transition",
        "after_transition",
    ]
    assert result["candidates"][0]["transition"] == {
        "term_code": "lichun",
        "instant_utc": "2024-02-04T08:27:00Z",
    }
    codes = [item["code"] for item in result["limitations"]]
    assert "TRANSITION_WITHIN_WINDOW" in codes
    assert "HOUR_UNKNOWN" in codes


@pytest.mark.parametrize(
    ("code", "body"),
    [
        (
            "CAL_ZI_HOUR_UNSPECIFIED",
            _gregorian("2024-06-18", {"precision": "shichen", "branch": 0}),
        ),
        (
            "CAL_ZI_HOUR_UNSPECIFIED",
            _gregorian(
                "2024-06-18", {"precision": "shichen", "branch": 0, "zi_part": None}
            ),
        ),
        ("CAL_INSUFFICIENT_INPUT", _lunar({"year": 1996})),
        (
            "CAL_INSUFFICIENT_INPUT",
            _lunar({"year": 1996, "month": 5, "day": 3}),
        ),
        (
            "CAL_INSUFFICIENT_INPUT",
            {
                "calendar": "gregorian",
                "gregorian_date": {"year": 1996, "month": 6},
                "time": UNKNOWN,
                "timezone": "Asia/Taipei",
            },
        ),
        (
            "CAL_INSUFFICIENT_INPUT",
            _gregorian("1996-06-18", UNKNOWN, date_uncertain=True),
        ),
        (
            "CAL_INVALID_LUNAR_DATE",
            _lunar({"year": 2024, "month": 6, "is_leap_month": True, "day": 1}),
        ),
    ],
)
def test_partial_input_errors_are_422(
    client: TestClient, response_validator: Validator, code: str, body: dict[str, Any]
) -> None:
    response = client.post(PATH, json=body)
    assert response.status_code == 422
    response_validator(ErrorResponse, response.content)
    assert response.json()["error"]["code"] == code


DST_REQUESTS: Final = {
    "a": _gregorian("1979-08-15", UNKNOWN),
    "b": _gregorian("1979-08-15", UNKNOWN, settings={"late_zi_day": "no_advance"}),
    "e": _gregorian(
        "1979-09-30", {"precision": "shichen", "branch": 0, "zi_part": "late"}
    ),
    "h": _gregorian(
        "2024-02-10",
        UNKNOWN,
        zone="Australia/Sydney",
        settings={"late_zi_day": "no_advance"},
    ),
}


@pytest.mark.parametrize("name", list(DST_REQUESTS))
def test_dst_ambiguous_dates_are_null_and_valid(
    client: TestClient, response_validator: Validator, name: str
) -> None:
    response = client.post(PATH, json=DST_REQUESTS[name])
    assert response.status_code == 200
    response_validator(CalendarResult, response.content)
    result = response.json()
    codes = [item["code"] for item in result["limitations"]]
    assert "DATE_AMBIGUOUS_UNDER_DST" in codes
    evidence = result["evidence"]
    if name == "a":
        assert result["judgment_date"] is None
        assert evidence["late_zi_advanced"] is None
    if name == "b":
        assert result["judgment_date"] is None
        assert result["effective_date"] is None
        assert evidence["late_zi_advanced"] is False
    if name == "e":
        assert result["effective_date"] is None
        assert evidence["late_zi_advanced"] is None
    if name == "h":
        assert result["judgment_date"] is None
        assert result["effective_date"] is None
        assert evidence["lunar_month_source"] is None
        assert evidence["lunar_new_year_date"] is None


def test_grade_b_judgment_basis_is_local_standard_window(
    client: TestClient, response_validator: Validator
) -> None:
    response = client.post(
        PATH,
        json=_gregorian(
            "1979-08-15", {"precision": "shichen", "branch": 0, "zi_part": "early"}
        ),
    )
    assert response.status_code == 200
    response_validator(CalendarResult, response.content)
    shichen = response.json()["shichen"]
    assert shichen["judgment_basis"] == "local_standard_window"
    assert shichen["judgment_local"] is None
    assert shichen["code"] == "late_zi"
    assert shichen["judgment_date"] == "1979-08-14"


def test_lunar_date_parts_need_only_the_year_but_lunar_date_input_needs_all() -> None:
    assert LunarDateParts.model_validate({"year": 1996}).year == 1996
    for missing in ("year", "month", "is_leap_month", "day"):
        fields: dict[str, Any] = {
            "year": 1996,
            "month": 5,
            "is_leap_month": False,
            "day": 3,
        }
        del fields[missing]
        with pytest.raises(ValidationError):
            LunarDateInput.model_validate(fields)
