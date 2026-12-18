"""T149: `POST /api/v1/calendar/birth-moment` with true solar time (US5).

FR-024–FR-026, FR-031, FR-036; data-model §1.4, §2.4; plan R3-10; research R-10, R-17
(tooling T011).

- `true_solar_time = on` with a longitude: 200, the body validates strictly against
  `CalendarResult`, `TrueSolarTimeCorrection` is fully populated (integers for the
  seconds, numbers for the minutes, `LocalDateTime` with seconds) and the shichen is
  judged on `true_solar_time`.
- `true_solar_time = off` with a longitude (R3-10): `applied = false`,
  `not_applied_reason = null`, `longitude` kept, every other field `null`.
- `CAL_LONGITUDE_REQUIRED` and `CAL_LONGITUDE_INVALID` (out of range, and `NaN` /
  `Infinity` / `-Infinity` JSON tokens) are 422 `ErrorResponse`s, never 400; no
  response body ever carries `NaN` or `Infinity`.
- A `TRUE_SOLAR_TIME_SENSITIVE` flag validates as a `BoundaryFlag`.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any, Final

import pytest
from fastapi.testclient import TestClient

from hbof.calendar import CalendarService
from hbof.calendar.api.schemas import CalendarResult
from hbof.main import create_app
from hbof.shared.config import AppSettings, Environment
from hbof.shared.errors import ErrorResponse

Validator = Callable[[type[Any], str | bytes], Any]

PATH: Final = "/api/v1/calendar/birth-moment"
SETTINGS: Final = AppSettings(
    env=Environment.DEVELOPMENT, rate_limit_per_minute=10_000, rate_limit_burst=10_000
)
TST_ON: Final = {"true_solar_time": "on"}
CORRECTION_FIELDS: Final = (
    "longitude_correction_seconds",
    "equation_of_time_seconds",
    "total_correction_seconds",
    "longitude_correction_minutes",
    "equation_of_time_minutes",
    "total_correction_minutes",
    "corrected_local",
)


@pytest.fixture
def client(calendar_service: CalendarService) -> TestClient:
    return TestClient(create_app(SETTINGS, calendar_service=calendar_service))


def _body(
    day: str = "2024-02-15",
    hour: int = 13,
    minute: int = 5,
    zone: str = "Asia/Taipei",
    **extra: Any,
) -> dict[str, Any]:
    year, month, date_of_month = (int(part) for part in day.split("-"))
    body: dict[str, Any] = {
        "calendar": "gregorian",
        "gregorian_date": {"year": year, "month": month, "day": date_of_month},
        "time": {"precision": "minute", "hour": hour, "minute": minute},
        "timezone": zone,
    }
    body.update(extra)
    return body


def _assert_finite_json(text: str) -> None:
    for token in ("NaN", "Infinity"):
        assert token not in text


def test_applied_correction_matches_the_schema(
    client: TestClient, response_validator: Validator
) -> None:
    response = client.post(PATH, json=_body(longitude=121.6, settings=TST_ON))
    assert response.status_code == 200
    response_validator(CalendarResult, response.content)
    _assert_finite_json(response.text)
    result = response.json()
    correction = result["true_solar_time"]
    assert correction["applied"] is True
    assert correction["not_applied_reason"] is None
    assert correction["longitude"] == 121.6
    assert correction["longitude_correction_seconds"] == 384
    assert correction["longitude_correction_minutes"] == 6.4
    for key in (
        "longitude_correction_seconds",
        "equation_of_time_seconds",
        "total_correction_seconds",
    ):
        assert type(correction[key]) is int
    for key in (
        "longitude_correction_minutes",
        "equation_of_time_minutes",
        "total_correction_minutes",
    ):
        assert isinstance(correction[key], int | float)
    assert correction["total_correction_seconds"] == (
        correction["longitude_correction_seconds"]
        + correction["equation_of_time_seconds"]
    )
    assert len(correction["corrected_local"]) == len("2024-02-15T12:57:16")
    shichen = result["shichen"]
    assert shichen["judgment_basis"] == "true_solar_time"
    assert shichen["judgment_local"] == correction["corrected_local"]
    assert result["settings_applied"]["true_solar_time"] == "on"


@pytest.mark.parametrize("longitude", [121.6, 180, -180.0])
def test_off_with_longitude_keeps_only_the_longitude(
    client: TestClient, response_validator: Validator, longitude: float
) -> None:
    response = client.post(PATH, json=_body(longitude=longitude))
    assert response.status_code == 200
    response_validator(CalendarResult, response.content)
    correction = response.json()["true_solar_time"]
    assert correction["applied"] is False
    assert correction["not_applied_reason"] is None
    assert correction["longitude"] == longitude
    for key in CORRECTION_FIELDS:
        assert correction[key] is None


def test_off_without_longitude_is_all_null(
    client: TestClient, response_validator: Validator
) -> None:
    response = client.post(PATH, json=_body())
    response_validator(CalendarResult, response.content)
    correction = response.json()["true_solar_time"]
    assert correction["applied"] is False
    assert correction["longitude"] is None


def test_sensitive_flag_matches_the_schema(
    client: TestClient, response_validator: Validator
) -> None:
    """Taipei 2024-02-15 13:05 (未) would be about 12:57 (午) when corrected."""
    response = client.post(PATH, json=_body(longitude=121.6))
    assert response.status_code == 200
    response_validator(CalendarResult, response.content)
    flags = [
        item
        for item in response.json()["boundary_flags"]
        if item["code"] == "TRUE_SOLAR_TIME_SENSITIVE"
    ]
    assert len(flags) == 1
    assert flags[0]["affected_fields"]
    assert flags[0]["related_setting"] == "true_solar_time"


@pytest.mark.parametrize(
    ("body", "code"),
    [
        pytest.param(_body(settings=TST_ON), "CAL_LONGITUDE_REQUIRED", id="missing"),
        pytest.param(
            _body(settings=TST_ON, longitude=None),
            "CAL_LONGITUDE_REQUIRED",
            id="null",
        ),
        pytest.param(_body(longitude=180.5), "CAL_LONGITUDE_INVALID", id="over"),
        pytest.param(
            _body(longitude=-180.5, settings=TST_ON),
            "CAL_LONGITUDE_INVALID",
            id="under-on",
        ),
    ],
)
def test_longitude_errors_are_422(
    client: TestClient, response_validator: Validator, body: dict[str, Any], code: str
) -> None:
    response = client.post(PATH, json=body)
    assert response.status_code == 422
    parsed = response_validator(ErrorResponse, response.content)
    assert parsed.error.code.value == code
    _assert_finite_json(response.text)


@pytest.mark.parametrize("token", ["NaN", "Infinity", "-Infinity"])
@pytest.mark.parametrize("settings", [None, TST_ON], ids=["off", "on"])
def test_non_finite_longitude_is_422_without_nan_in_the_response(
    client: TestClient,
    response_validator: Validator,
    token: str,
    settings: dict[str, str] | None,
) -> None:
    body = _body(settings=settings) if settings else _body()
    content = json.dumps(body)[:-1] + f', "longitude": {token}}}'
    response = client.post(
        PATH, content=content, headers={"content-type": "application/json"}
    )
    assert response.status_code == 422
    parsed = response_validator(ErrorResponse, response.content)
    assert parsed.error.code.value == "CAL_LONGITUDE_INVALID"
    _assert_finite_json(response.text)
