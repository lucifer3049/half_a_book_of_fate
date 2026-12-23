"""T133: the three lunar endpoints against the contract (User Story 4).

FR-010–FR-014, FR-031, FR-036; contracts/openapi.json `convertGregorianToLunar`,
`convertLunarToGregorian`, `getLunarYearInfo`; research R-10, R-17 (tooling T011).

- 200 bodies validate strictly against `LunarConversionResult` / `LunarYearInfo`;
  `Cache-Control` is `no-store` for the POST endpoints and `public, max-age=86400`
  for `GET /lunar/years/{lunar_year}`.
- Every code listed in each operation's `x-error-codes` answers 422 with an
  `ErrorResponse` (and `Cache-Control: no-store`); the case table must cover exactly
  the contract's list.
- Types only at the schema level (plan TD-1): `LunarDateInput` has four required,
  strictly typed fields, so a missing field or `is_leap_month: 1` is 400
  `API_REQUEST_MALFORMED` (deferred here from T121); values are domain checks (422).
- `app.openapi()` scoping with the lunar operations: `test_contract_solar_terms.py`.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient

from hbof.calendar import CalendarService
from hbof.calendar.api.schemas import LunarConversionResult, LunarYearInfo
from hbof.main import create_app
from hbof.shared.config import AppSettings, Environment
from hbof.shared.errors import ErrorResponse

type JSON = Any
Validator = Callable[[type[Any], str | bytes], Any]

FROM_GREGORIAN = "/api/v1/calendar/lunar/from-gregorian"
TO_GREGORIAN = "/api/v1/calendar/lunar/to-gregorian"
YEARS = "/api/v1/calendar/lunar/years/{lunar_year}"
OPERATION_IDS = {
    (FROM_GREGORIAN, "post"): "convertGregorianToLunar",
    (TO_GREGORIAN, "post"): "convertLunarToGregorian",
    (YEARS, "get"): "getLunarYearInfo",
}
SETTINGS = AppSettings(
    env=Environment.DEVELOPMENT, rate_limit_per_minute=10_000, rate_limit_burst=10_000
)
LEAP_SIX = {"year": 2025, "month": 6, "is_leap_month": True, "day": 8}
NO_STORE = "no-store"
PUBLIC = "public, max-age=86400"


@pytest.fixture
def client(calendar_service: CalendarService) -> TestClient:
    return TestClient(create_app(SETTINGS, calendar_service=calendar_service))


def _send(client: TestClient, operation: tuple[str, str], payload: JSON) -> Any:
    path, method = operation
    if method == "get":
        return client.get(path.format(lunar_year=payload))
    return client.post(path, json=payload)


def test_contract_operation_ids_are_used(
    calendar_service: CalendarService, openapi_contract: dict[str, JSON]
) -> None:
    actual = create_app(SETTINGS, calendar_service=calendar_service).openapi()
    for (path, method), operation_id in OPERATION_IDS.items():
        assert actual["paths"][path][method]["operationId"] == operation_id
        assert openapi_contract["paths"][path][method]["operationId"] == operation_id


# --- 200 responses -------------------------------------------------------------------


@pytest.mark.parametrize(
    "body",
    [
        {"date": "2025-08-01"},
        {"date": "2025-08-01", "timezone": "Asia/Seoul"},
        {"date": "2024-02-10", "timezone": None, "settings": None},
        {"date": "1900-01-01", "settings": {"true_solar_time": "on"}},
        {"date": "2100-12-31", "timezone": "Asia/Ho_Chi_Minh"},
    ],
)
def test_from_gregorian_response(
    client: TestClient, response_validator: Validator, body: dict[str, JSON]
) -> None:
    response = client.post(FROM_GREGORIAN, json=body)
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert response.headers["cache-control"] == NO_STORE
    result = response_validator(LunarConversionResult, response.content)
    assert result.gregorian_date.isoformat() == body["date"]
    assert result.lunar_date.table_basis == "utc_plus_8"
    assert result.rule.calendar_rule_version == "1.0.1"


def test_from_gregorian_leap_month_flags(client: TestClient) -> None:
    body = client.post(
        FROM_GREGORIAN, json={"date": "2025-08-01", "timezone": "Asia/Seoul"}
    ).json()
    assert body["lunar_date"] == {
        "lunar_year": 2025,
        "month": 6,
        "is_leap_month": True,
        "day": 8,
        "table_basis": "utc_plus_8",
        "year_ganzhi": {"stem": 1, "branch": 5, "index": 41},
    }
    assert body["boundary_flags"] == [
        {
            "code": "LEAP_MONTH",
            "affected_fields": ["lunar_date"],
            "distance_minutes": None,
            "reference_instant_utc": None,
            "related_setting": None,
            "note_code": None,
        },
        {
            "code": "LOCAL_LUNAR_TABLE_MAY_DIFFER",
            "affected_fields": ["lunar_date", "lunar_year_info"],
            "distance_minutes": None,
            "reference_instant_utc": None,
            "related_setting": None,
            "note_code": None,
        },
    ]
    assert body["lunar_year_info"]["leap_month"] == 6
    assert body["lunar_year_info"]["first_day_date"] == "2025-01-29"
    assert len(body["lunar_year_info"]["months"]) == 13


@pytest.mark.parametrize(
    "body",
    [
        {"lunar_date": LEAP_SIX},
        {"lunar_date": LEAP_SIX, "timezone": "Asia/Saigon"},
        {"lunar_date": {**LEAP_SIX, "is_leap_month": False}, "settings": {}},
    ],
)
def test_to_gregorian_response(
    client: TestClient, response_validator: Validator, body: dict[str, JSON]
) -> None:
    response = client.post(TO_GREGORIAN, json=body)
    assert response.status_code == 200
    assert response.headers["cache-control"] == NO_STORE
    result = response_validator(LunarConversionResult, response.content)
    lunar = body["lunar_date"]
    assert (
        result.lunar_date.lunar_year,
        result.lunar_date.month,
        result.lunar_date.is_leap_month,
        result.lunar_date.day,
    ) == (lunar["year"], lunar["month"], lunar["is_leap_month"], lunar["day"])


def test_to_gregorian_leap_six(client: TestClient) -> None:
    body = client.post(TO_GREGORIAN, json={"lunar_date": LEAP_SIX}).json()
    assert body["gregorian_date"] == "2025-08-01"


@pytest.mark.parametrize("lunar_year", [1899, 1979, 2025, 2033, 2100])
def test_lunar_year_info_response(
    client: TestClient, response_validator: Validator, lunar_year: int
) -> None:
    response = client.get(YEARS.format(lunar_year=lunar_year))
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert response.headers["cache-control"] == PUBLIC
    info = response_validator(LunarYearInfo, response.content)
    assert info.lunar_year == lunar_year
    assert 12 <= len(info.months) <= 13
    assert info.table_basis == "utc_plus_8"
    assert info.rule.version_summary_code == (
        "1.0.1|YB:LICHUN|LZ:ADVANCE|LZS:FOLLOW_DAY_PILLAR|TST:OFF|LT:UTC8"
    )


# --- 422: every `x-error-codes` entry -------------------------------------------------

ERROR_CASES: dict[tuple[str, str], list[tuple[str, JSON]]] = {
    (FROM_GREGORIAN, "post"): [
        ("CAL_INVALID_DATETIME", {"date": "20250801"}),
        ("CAL_INVALID_DATETIME", {"date": "2025-W31-5"}),
        ("CAL_INVALID_DATETIME", {"date": "2025-02-29"}),
        ("CAL_YEAR_OUT_OF_RANGE", {"date": "1899-12-31"}),
        ("CAL_YEAR_OUT_OF_RANGE", {"date": "2101-01-01"}),
        (
            "CAL_UNKNOWN_RULE_SETTING",
            {"date": "2025-08-01", "settings": {"lunar_table_basis": "utc_plus_9"}},
        ),
        (
            "CAL_UNKNOWN_RULE_SETTING",
            {"date": "2025-08-01", "settings": {"no_such_setting": "on"}},
        ),
        ("CAL_TIMEZONE_INVALID", {"date": "2025-08-01", "timezone": ""}),
        ("CAL_TIMEZONE_INVALID", {"date": "2025-08-01", "timezone": "   "}),
        ("CAL_TIMEZONE_INVALID", {"date": "2025-08-01", "timezone": "Mars/Base"}),
    ],
    (TO_GREGORIAN, "post"): [
        (
            "CAL_INVALID_LUNAR_DATE",
            {"lunar_date": {**LEAP_SIX, "month": 5}},
        ),
        ("CAL_INVALID_LUNAR_DATE", {"lunar_date": {**LEAP_SIX, "day": 31}}),
        ("CAL_INVALID_LUNAR_DATE", {"lunar_date": {**LEAP_SIX, "month": 13}}),
        ("CAL_YEAR_OUT_OF_RANGE", {"lunar_date": {**LEAP_SIX, "year": 1898}}),
        (
            "CAL_YEAR_OUT_OF_RANGE",
            {
                "lunar_date": {
                    "year": 1899,
                    "month": 1,
                    "is_leap_month": False,
                    "day": 1,
                }
            },
        ),
        (
            "CAL_UNKNOWN_RULE_SETTING",
            {"lunar_date": LEAP_SIX, "settings": {"lunar_table_basis": "utc_plus_7"}},
        ),
        ("CAL_TIMEZONE_INVALID", {"lunar_date": LEAP_SIX, "timezone": ""}),
    ],
    (YEARS, "get"): [
        ("CAL_YEAR_OUT_OF_RANGE", 1898),
        ("CAL_YEAR_OUT_OF_RANGE", 2101),
        ("CAL_YEAR_OUT_OF_RANGE", 0),
        ("CAL_YEAR_OUT_OF_RANGE", -1),
    ],
}


def test_error_cases_cover_exactly_the_contract_codes(
    openapi_contract: dict[str, JSON],
) -> None:
    for (path, method), cases in ERROR_CASES.items():
        listed = openapi_contract["paths"][path][method]["responses"]["422"][
            "x-error-codes"
        ]
        assert {code for code, _ in cases} == set(listed), (path, method)


@pytest.mark.parametrize(
    ("operation", "code", "payload"),
    [
        (operation, code, payload)
        for operation, cases in ERROR_CASES.items()
        for code, payload in cases
    ],
)
def test_contract_error_codes_answer_422(
    client: TestClient,
    response_validator: Validator,
    operation: tuple[str, str],
    code: str,
    payload: JSON,
) -> None:
    response = _send(client, operation, payload)
    assert response.status_code == 422
    assert response.headers["cache-control"] == NO_STORE
    body = response_validator(ErrorResponse, response.content)
    assert body.error.code.value == code


def test_unknown_setting_name_is_reported_as_unknown(client: TestClient) -> None:
    response = client.post(
        FROM_GREGORIAN,
        json={"date": "2025-08-01", "settings": {"no_such_setting": "on"}},
    )
    details = response.json()["error"]["details"]
    assert details["field"] == "<unknown>"
    assert "no_such_setting" not in response.text


# --- 400: types only (plan TD-1) ------------------------------------------------------


@pytest.mark.parametrize(
    ("path", "body"),
    [
        (FROM_GREGORIAN, {}),
        (FROM_GREGORIAN, {"date": 20250801}),
        (FROM_GREGORIAN, {"date": None}),
        (FROM_GREGORIAN, {"date": "2025-08-01", "timezone": 8}),
        (FROM_GREGORIAN, {"date": "2025-08-01", "extra": 1}),
        (FROM_GREGORIAN, {"date": "2025-08-01", "settings": {"true_solar_time": True}}),
        (TO_GREGORIAN, {}),
        (TO_GREGORIAN, {"lunar_date": {"year": 2025}}),
        (TO_GREGORIAN, {"lunar_date": {"year": 2025, "month": 6, "day": 8}}),
        (TO_GREGORIAN, {"lunar_date": {**LEAP_SIX, "is_leap_month": 1}}),
        (TO_GREGORIAN, {"lunar_date": {**LEAP_SIX, "year": "2025"}}),
        (TO_GREGORIAN, {"lunar_date": {**LEAP_SIX, "day": 8.0}}),
        (TO_GREGORIAN, {"lunar_date": {**LEAP_SIX, "month": True}}),
        (TO_GREGORIAN, {"lunar_date": {**LEAP_SIX, "extra": 1}}),
        (TO_GREGORIAN, {"lunar_date": LEAP_SIX, "date": "2025-08-01"}),
    ],
)
def test_malformed_requests_are_400(
    client: TestClient,
    response_validator: Validator,
    path: str,
    body: dict[str, JSON],
) -> None:
    response = client.post(path, json=body)
    assert response.status_code == 400
    assert response.headers["cache-control"] == NO_STORE
    error = response_validator(ErrorResponse, response.content)
    assert error.error.code.value == "API_REQUEST_MALFORMED"


@pytest.mark.parametrize("lunar_year", ["abc", "2025.0", "1e3", "true", "%20"])
def test_non_integer_lunar_year_is_malformed(
    client: TestClient, response_validator: Validator, lunar_year: str
) -> None:
    response = client.get(f"/api/v1/calendar/lunar/years/{lunar_year}")
    assert response.status_code == 400
    assert response.headers["cache-control"] == NO_STORE
    body = response_validator(ErrorResponse, response.content)
    assert body.error.code.value == "API_REQUEST_MALFORMED"
