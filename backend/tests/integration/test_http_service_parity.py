"""T095: the HTTP layer adds nothing to the service result (SC-010; FR-034).

python-interface §5: for the same input, `serialize(service.resolve_birth_moment(x))`
equals the body of `POST /api/v1/calendar/birth-moment`, and the serialized
`service.solar_terms(y)` equals the body of `GET /api/v1/calendar/solar-terms/{y}`.
`serialize` is the API layer's own response serializer (`hbof.calendar.api.schemas`).
"""

from __future__ import annotations

import json
from typing import Any

import pytest
from fastapi.testclient import TestClient

from hbof.calendar import (
    BirthMomentInput,
    CalendarService,
    GregorianDateParts,
    MinuteTime,
)
from hbof.calendar.api.schemas import serialize_calendar_result, serialize_solar_terms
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
