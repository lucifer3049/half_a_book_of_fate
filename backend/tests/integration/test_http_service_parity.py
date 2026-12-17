"""T095, T134: the HTTP layer adds nothing to the service result (SC-010; FR-034).

python-interface §5: for the same input, `serialize(service.resolve_birth_moment(x))`
equals the body of `POST /api/v1/calendar/birth-moment`, and the serialized
`service.solar_terms(y)` equals the body of `GET /api/v1/calendar/solar-terms/{y}`.
T134 (US4) adds the three lunar endpoints: `service.gregorian_to_lunar(date_text)`
(the request's date string is passed through unparsed, SPEC-008),
`service.lunar_to_gregorian(LunarDateInput(...))` and `service.lunar_year_info(y)`.
`serialize` is the API layer's own response serializer (`hbof.calendar.api.schemas`).
"""

from __future__ import annotations

import json
from typing import Any

import pytest
from fastapi.testclient import TestClient

from hbof.calendar import (
    BirthMomentInput,
    CalendarRuleSettingsInput,
    CalendarService,
    GregorianDateParts,
    LunarDateInput,
    MinuteTime,
)
from hbof.calendar.api.schemas import (
    serialize_calendar_result,
    serialize_lunar_conversion,
    serialize_lunar_year_info,
    serialize_solar_terms,
)
from hbof.main import create_app
from hbof.shared.config import AppSettings, Environment

SETTINGS = AppSettings(
    env=Environment.DEVELOPMENT, rate_limit_per_minute=10_000, rate_limit_burst=10_000
)

CASES: list[tuple[dict[str, Any], BirthMomentInput]] = [
    (
        {
            "calendar": "gregorian",
            "gregorian_date": {"year": 2024, "month": 2, "day": 4},
            "time": {"precision": "minute", "hour": 16, "minute": 0},
            "timezone": "Asia/Taipei",
        },
        BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(2024, 2, 4),
            time=MinuteTime(hour=16, minute=0),
            timezone="Asia/Taipei",
        ),
    ),
    (
        {
            "calendar": "gregorian",
            "gregorian_date": {"year": 1979, "month": 8, "day": 15},
            "time": {"precision": "minute", "hour": 7, "minute": 30},
            "timezone": "Asia/Taipei",
            "longitude": 121.5,
            "occurrence": "first",
            "settings": {"late_zi_day": "no_advance"},
        },
        BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(1979, 8, 15),
            time=MinuteTime(hour=7, minute=30),
            timezone="Asia/Taipei",
            longitude=121.5,
            occurrence="first",
            settings={"late_zi_day": "no_advance"},
        ),
    ),
    (
        {
            "calendar": "gregorian",
            "gregorian_date": {"year": 1979, "month": 9, "day": 30},
            "time": {"precision": "minute", "hour": 23, "minute": 30},
            "timezone": "Asia/Taipei",
            "occurrence": "second",
        },
        BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(1979, 9, 30),
            time=MinuteTime(hour=23, minute=30),
            timezone="Asia/Taipei",
            occurrence="second",
        ),
    ),
    (
        {
            "calendar": "gregorian",
            "gregorian_date": {"year": 1900, "month": 6, "day": 1},
            "time": {"precision": "minute", "hour": 12, "minute": 0},
            "timezone": "Asia/Shanghai",
        },
        BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(1900, 6, 1),
            time=MinuteTime(hour=12, minute=0),
            timezone="Asia/Shanghai",
        ),
    ),
]


@pytest.fixture
def client(calendar_service: CalendarService) -> TestClient:
    return TestClient(create_app(SETTINGS, calendar_service=calendar_service))


@pytest.mark.parametrize(("body", "inp"), CASES, ids=["us1-1", "dst", "fold", "lmt"])
def test_birth_moment_parity(
    client: TestClient,
    calendar_service: CalendarService,
    body: dict[str, Any],
    inp: BirthMomentInput,
) -> None:
    response = client.post("/api/v1/calendar/birth-moment", json=body)
    assert response.status_code == 200
    expected = serialize_calendar_result(calendar_service.resolve_birth_moment(inp))
    assert response.content == expected
    assert response.json() == json.loads(expected)


@pytest.mark.parametrize("year", [1900, 1979, 2024, 2100])
def test_solar_terms_parity(
    client: TestClient, calendar_service: CalendarService, year: int
) -> None:
    response = client.get(f"/api/v1/calendar/solar-terms/{year}")
    assert response.status_code == 200
    expected = serialize_solar_terms(
        year, calendar_service.solar_terms(year), calendar_service.rule_manifest()
    )
    assert response.content == expected
    assert response.json() == json.loads(expected)


# --- User Story 4: lunar endpoints (tasks T134) ---------------------------------------

type Settings = CalendarRuleSettingsInput | dict[str, object] | None

FROM_GREGORIAN_CASES: list[tuple[dict[str, Any], str, Settings, str | None]] = [
    ({"date": "2025-08-01"}, "2025-08-01", None, None),
    (
        {"date": "2025-08-01", "timezone": "Asia/Seoul"},
        "2025-08-01",
        None,
        "Asia/Seoul",
    ),
    (
        {"date": "1900-01-01", "settings": {"true_solar_time": "on"}},
        "1900-01-01",
        {"true_solar_time": "on"},
        None,
    ),
    (
        {"date": "2100-12-31", "timezone": "Asia/Ho_Chi_Minh", "settings": {}},
        "2100-12-31",
        {},
        "Asia/Ho_Chi_Minh",
    ),
]


@pytest.mark.parametrize(
    ("body", "text", "settings", "zone"),
    FROM_GREGORIAN_CASES,
    ids=["leap", "seoul", "range-start", "range-end"],
)
def test_lunar_from_gregorian_parity(
    client: TestClient,
    calendar_service: CalendarService,
    body: dict[str, Any],
    text: str,
    settings: Settings,
    zone: str | None,
) -> None:
    response = client.post("/api/v1/calendar/lunar/from-gregorian", json=body)
    assert response.status_code == 200
    expected = serialize_lunar_conversion(
        calendar_service.gregorian_to_lunar(text, settings=settings, timezone=zone)
    )
    assert response.content == expected
    assert response.json() == json.loads(expected)


TO_GREGORIAN_CASES: list[tuple[dict[str, Any], LunarDateInput, str | None]] = [
    (
        {"lunar_date": {"year": 2025, "month": 6, "is_leap_month": True, "day": 8}},
        LunarDateInput(2025, 6, True, 8),
        None,
    ),
    (
        {
            "lunar_date": {"year": 2033, "month": 11, "is_leap_month": True, "day": 1},
            "timezone": "Asia/Saigon",
        },
        LunarDateInput(2033, 11, True, 1),
        "Asia/Saigon",
    ),
    (
        {"lunar_date": {"year": 1899, "month": 12, "is_leap_month": False, "day": 1}},
        LunarDateInput(1899, 12, False, 1),
        None,
    ),
]


@pytest.mark.parametrize(
    ("body", "lunar", "zone"), TO_GREGORIAN_CASES, ids=["leap", "saigon", "range"]
)
def test_lunar_to_gregorian_parity(
    client: TestClient,
    calendar_service: CalendarService,
    body: dict[str, Any],
    lunar: LunarDateInput,
    zone: str | None,
) -> None:
    response = client.post("/api/v1/calendar/lunar/to-gregorian", json=body)
    assert response.status_code == 200
    expected = serialize_lunar_conversion(
        calendar_service.lunar_to_gregorian(lunar, timezone=zone)
    )
    assert response.content == expected
    assert response.json() == json.loads(expected)


@pytest.mark.parametrize("lunar_year", [1899, 1979, 2025, 2100])
def test_lunar_year_info_parity(
    client: TestClient, calendar_service: CalendarService, lunar_year: int
) -> None:
    response = client.get(f"/api/v1/calendar/lunar/years/{lunar_year}")
    assert response.status_code == 200
    expected = serialize_lunar_year_info(calendar_service.lunar_year_info(lunar_year))
    assert response.content == expected
    assert response.json() == json.loads(expected)
