"""T094 (part 1): `GET /api/v1/calendar/solar-terms/{year}` against the contract.

US1 #8; FR-006, FR-031, FR-036; research R-10, R-17 (tooling T011).

- 200 bodies validate strictly against `SolarTermsResponse` (24 terms, rule manifest)
  and carry `Cache-Control: public, max-age=86400`.
- A non-integer year is a malformed request (400 `API_REQUEST_MALFORMED`); a year
  outside 1900–2100 is 422 `CAL_YEAR_OUT_OF_RANGE`; errors are `ErrorResponse` with
  `Cache-Control: no-store`.
- `app.openapi()` equals the contract restricted to the operations implemented so far
  — US1 and, since T133, the three US4 lunar operations (see `_scoping.py`;
  full-document equality is tasks T158).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient

from hbof.calendar import CalendarService
from hbof.calendar.api.schemas import SolarTermsResponse
from hbof.main import create_app
from hbof.shared.config import AppSettings, Environment
from hbof.shared.errors import ErrorResponse
from tests.contract._scoping import reachable_schemas, scoped_contract

type JSON = Any
Validator = Callable[[type[Any], str | bytes], Any]
Differ = Callable[[dict[str, JSON], dict[str, JSON]], list[str]]

PATH = "/api/v1/calendar/solar-terms/{year}"
IMPLEMENTED_OPERATIONS = frozenset(
    {
        ("/healthz", "get"),
        ("/api/v1/calendar/birth-moment", "post"),
        (PATH, "get"),
        # User Story 4 (tasks T133, T137)
        ("/api/v1/calendar/lunar/from-gregorian", "post"),
        ("/api/v1/calendar/lunar/to-gregorian", "post"),
        ("/api/v1/calendar/lunar/years/{lunar_year}", "get"),
    }
)
SETTINGS = AppSettings(
    env=Environment.DEVELOPMENT, rate_limit_per_minute=10_000, rate_limit_burst=10_000
)


@pytest.fixture
def client(calendar_service: CalendarService) -> TestClient:
    return TestClient(create_app(SETTINGS, calendar_service=calendar_service))


def test_openapi_equals_the_contract_for_implemented_operations(
    calendar_service: CalendarService,
    openapi_contract: dict[str, JSON],
    openapi_diff: Differ,
) -> None:
    actual = create_app(SETTINGS, calendar_service=calendar_service).openapi()
    expected = scoped_contract(openapi_contract, IMPLEMENTED_OPERATIONS)
    assert openapi_diff(expected, actual) == []


def test_contract_operation_ids_are_used(
    calendar_service: CalendarService, openapi_contract: dict[str, JSON]
) -> None:
    actual = create_app(SETTINGS, calendar_service=calendar_service).openapi()
    for path, method in IMPLEMENTED_OPERATIONS:
        assert (
            actual["paths"][path][method]["operationId"]
            == openapi_contract["paths"][path][method]["operationId"]
        )


def test_no_contract_schema_is_left_out_of_the_scope(
    openapi_contract: dict[str, JSON],
) -> None:
    """Until T133 the five lunar schemas were excluded; with US4 none is."""
    excluded = set(openapi_contract["components"]["schemas"]) - reachable_schemas(
        openapi_contract, IMPLEMENTED_OPERATIONS
    )
    assert excluded == set()


@pytest.mark.parametrize("year", [1900, 2024, 2100])
def test_solar_terms_response(
    client: TestClient, response_validator: Validator, year: int
) -> None:
    response = client.get(f"/api/v1/calendar/solar-terms/{year}")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert response.headers["cache-control"] == "public, max-age=86400"
    body = response_validator(SolarTermsResponse, response.content)
    assert body.year == year
    assert len(body.terms) == 24
    assert body.rule.calendar_rule_version == "1.0.0"
    assert body.rule.version_summary_code == (
        "1.0.0|YB:LICHUN|LZ:ADVANCE|LZS:FOLLOW_DAY_PILLAR|TST:OFF|LT:UTC8"
    )


def test_2024_lichun_over_http(client: TestClient) -> None:
    terms = client.get("/api/v1/calendar/solar-terms/2024").json()["terms"]
    lichun = next(term for term in terms if term["code"] == "lichun")
    assert lichun == {
        "code": "lichun",
        "kind": "jie",
        "longitude_deg": 315,
        "instant_utc": "2024-02-04T08:27:00Z",
    }


@pytest.mark.parametrize("year", ["abc", "2024.5", "2024.0", "1e3", "true", "%20"])
def test_non_integer_year_is_malformed(
    client: TestClient, response_validator: Validator, year: str
) -> None:
    response = client.get(f"/api/v1/calendar/solar-terms/{year}")
    assert response.status_code == 400
    assert response.headers["cache-control"] == "no-store"
    body = response_validator(ErrorResponse, response.content)
    assert body.error.code.value == "API_REQUEST_MALFORMED"


@pytest.mark.parametrize("year", [1899, 2101, 0, -1, 99999])
def test_year_out_of_range(
    client: TestClient, response_validator: Validator, year: int
) -> None:
    response = client.get(f"/api/v1/calendar/solar-terms/{year}")
    assert response.status_code == 422
    assert response.headers["cache-control"] == "no-store"
    body = response_validator(ErrorResponse, response.content)
    assert body.error.code.value == "CAL_YEAR_OUT_OF_RANGE"
    assert response.json()["error"]["details"] == {}
