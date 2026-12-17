"""T082b → T158: error code → trigger → HTTP status matrix (SC-007, FR-031, FR-036).

Every row is triggered over HTTP against the real app (`create_app()` with the real
`CalendarService`, five real endpoints; no probe routes) and checked with the same
assertions:

- the HTTP status of the contract `ErrorCode` table (research R-10);
- the code is one the contract documents for that operation and status (`x-error-codes`
  of the operation's response or of the shared `components/responses` it references);
  `API_NOT_FOUND` / `API_METHOD_NOT_ALLOWED` are global and are checked against
  `components/responses/NotFound` / `MethodNotAllowed` (research R-17, U5);
- a body that is exactly the contract `ErrorResponse` (strict Pydantic validation and
  the contract's `required` / `properties`), `details` restricted to the whitelisted
  fields and equal to the documented content, `request_id` equal to the `X-Request-Id`
  header, `Cache-Control: no-store`, and no partial result next to the error.

All 13 `CAL_*` codes (12 domain codes + `CAL_RATE_LIMITED`) and 8 `API_*` codes are
covered; every error situation of spec Edge Cases is its own row, plus `occurrence =
"third"` → 422 `CAL_INVALID_DATETIME` (not 400; FR-031, SPEC-R2-002).

`API_INTERNAL_ERROR` injects the failure through the application's service dependency
(`create_app(calendar_service=...)` with a service whose methods raise);
`API_SERVICE_UNAVAILABLE` probes `/healthz` while the lifespan readiness state is not
set (research R-17).

The last test compares the whole generated OpenAPI document with
`contracts/openapi.json` through the approved R-17 differ: with all five endpoints in
place the comparison is no longer restricted to a subset of operations.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, NoReturn, cast

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from hbof.calendar import CalendarService
from hbof.main import create_app
from hbof.shared.config import AppSettings, Environment
from hbof.shared.errors import ErrorResponse

type JSON = Any
Validator = Callable[[type[Any], str | bytes], Any]
Differ = Callable[[dict[str, JSON], dict[str, JSON]], list[str]]

ALLOWED_ORIGIN = "https://app.example.com"
BIRTH_MOMENT = "/api/v1/calendar/birth-moment"
SOLAR_TERMS = "/api/v1/calendar/solar-terms/{year}"
FROM_GREGORIAN = "/api/v1/calendar/lunar/from-gregorian"
TO_GREGORIAN = "/api/v1/calendar/lunar/to-gregorian"
LUNAR_YEARS = "/api/v1/calendar/lunar/years/{lunar_year}"
HEALTH = "/healthz"

#: research R-10 / contract `ErrorCode`: the HTTP status of every code.
STATUS_BY_CODE: dict[str, int] = {
    **{
        code: 422
        for code in (
            "CAL_TIMEZONE_MISSING",
            "CAL_TIMEZONE_INVALID",
            "CAL_INVALID_DATETIME",
            "CAL_YEAR_OUT_OF_RANGE",
            "CAL_NONEXISTENT_LOCAL_TIME",
            "CAL_AMBIGUOUS_LOCAL_TIME",
            "CAL_INVALID_LUNAR_DATE",
            "CAL_UNKNOWN_RULE_SETTING",
            "CAL_LONGITUDE_REQUIRED",
            "CAL_LONGITUDE_INVALID",
            "CAL_ZI_HOUR_UNSPECIFIED",
            "CAL_INSUFFICIENT_INPUT",
        )
    },
    "CAL_RATE_LIMITED": 429,
    "API_REQUEST_MALFORMED": 400,
    "API_PAYLOAD_TOO_LARGE": 413,
    "API_ORIGIN_NOT_ALLOWED": 403,
    "API_HTTPS_REQUIRED": 403,
    "API_NOT_FOUND": 404,
    "API_METHOD_NOT_ALLOWED": 405,
    "API_INTERNAL_ERROR": 500,
    "API_SERVICE_UNAVAILABLE": 503,
}
#: Global framework responses (research R-17, U5): not attached to any path.
GLOBAL_RESPONSES = {
    "API_NOT_FOUND": "NotFound",
    "API_METHOD_NOT_ALLOWED": "MethodNotAllowed",
}

#: data-model §1.3: the five known settings fields, in order.
SETTING_FIELDS = [
    "year_boundary",
    "late_zi_day",
    "late_zi_hour_stem_basis",
    "true_solar_time",
    "lunar_table_basis",
]
#: research R-10 (OD-09): offsets only, never the clock reading.
TAIPEI_1979_GAP = {
    "offset_before": "+08:00",
    "offset_after": "+09:00",
    "gap_minutes": 60,
}


def _settings(**overrides: Any) -> AppSettings:
    base: dict[str, Any] = {
        "env": Environment.DEVELOPMENT,
        "cors_allowed_origins": (ALLOWED_ORIGIN,),
        "rate_limit_per_minute": 10_000,
        "rate_limit_burst": 10_000,
    }
    base.update(overrides)
    return AppSettings(**base)


class _FailingService:
    """A service dependency whose every query fails (`API_INTERNAL_ERROR`)."""

    def _fail(self, *args: object, **kwargs: object) -> NoReturn:
        raise RuntimeError("unexpected failure injected by the test")

    resolve_birth_moment = _fail
    solar_terms = _fail
    gregorian_to_lunar = _fail
    lunar_to_gregorian = _fail
    lunar_year_info = _fail
    rule_manifest = _fail


@dataclass
class Apps:
    """The apps a row may need; built lazily per test from the session service."""

    service: CalendarService
    _cache: dict[str, TestClient] = field(default_factory=dict[str, TestClient])

    def _client(self, key: str, build: Callable[[], FastAPI]) -> TestClient:
        if key not in self._cache:
            self._cache[key] = TestClient(build())
        return self._cache[key]

    @property
    def dev(self) -> TestClient:
        return self._client(
            "dev",
            lambda: _ready(create_app(_settings(), calendar_service=self.service)),
        )

    @property
    def limited(self) -> TestClient:
        return self._client(
            "limited",
            lambda: _ready(
                create_app(
                    _settings(rate_limit_per_minute=1, rate_limit_burst=1),
                    calendar_service=self.service,
                )
            ),
        )

    @property
    def production(self) -> TestClient:
        return self._client(
            "production",
            lambda: _ready(
                create_app(
                    _settings(env=Environment.PRODUCTION, cors_allowed_origins=()),
                    calendar_service=self.service,
                )
            ),
        )

    @property
    def failing(self) -> TestClient:
        failing = cast(CalendarService, _FailingService())
        return self._client(
            "failing", lambda: _ready(create_app(_settings(), calendar_service=failing))
        )

    @property
    def not_ready(self) -> TestClient:
        # The lifespan has not run: `app.state.ready` is unset (research R-17).
        return self._client(
            "not_ready", lambda: create_app(_settings(), calendar_service=self.service)
        )


def _ready(app: FastAPI) -> FastAPI:
    app.state.ready = True
    return app


Trigger = Callable[[Apps], Any]


@dataclass(frozen=True)
class Row:
    id: str
    code: str
    #: Contract path template and method; `None` for the global 404 / 405 responses.
    operation: tuple[str, str] | None
    trigger: Trigger
    #: Exact `details`; `None` only where the content is asserted by `check`.
    details: dict[str, Any] | None = field(default_factory=dict[str, Any])
    check: Callable[[dict[str, Any]], None] | None = None


# --- request builders ----------------------------------------------------------------

GRADE_A: dict[str, Any] = {
    "calendar": "gregorian",
    "gregorian_date": {"year": 2024, "month": 2, "day": 4},
    "time": {"precision": "minute", "hour": 17, "minute": 0},
    "timezone": "Asia/Taipei",
}


def _bm(**changes: Any) -> dict[str, Any]:
    """The grade-A birth moment with `changes` applied (`...` removes a key)."""
    body = json.loads(json.dumps(GRADE_A))
    for key, value in changes.items():
        if value is ...:
            body.pop(key, None)
        else:
            body[key] = value
    return body


def _date(
    year: int, month: int | None = None, day: int | None = None
) -> dict[str, int]:
    parts = {"year": year, "month": month, "day": day}
    return {key: value for key, value in parts.items() if value is not None}


def _lunar(year: int, month: int, day: int, *, leap: bool = False) -> dict[str, Any]:
    return {"year": year, "month": month, "is_leap_month": leap, "day": day}


def _minute(hour: int, minute: int) -> dict[str, Any]:
    return {"precision": "minute", "hour": hour, "minute": minute}


def _post_bm(**changes: Any) -> Trigger:
    body = _bm(**changes)
    return lambda apps: apps.dev.post(BIRTH_MOMENT, json=body)


def _post(path: str, body: dict[str, Any]) -> Trigger:
    return lambda apps: apps.dev.post(path, json=body)


def _get(path: str) -> Trigger:
    return lambda apps: apps.dev.get(path)


def _rate_limited(apps: Apps) -> Any:
    client = apps.limited
    first = client.get("/api/v1/calendar/solar-terms/2024")
    assert first.status_code == 200
    return client.get("/api/v1/calendar/solar-terms/2024")


def _check_retry_after(response: Any) -> None:
    assert int(response.headers["retry-after"]) >= 1


def _check_malformed_fields(details: dict[str, Any]) -> None:
    assert set(details) == {"fields"}
    assert details["fields"] == ["body.time.minute.hour"]


BM = (BIRTH_MOMENT, "post")
FG = (FROM_GREGORIAN, "post")
TG = (TO_GREGORIAN, "post")

#: Every row of the matrix: spec Edge Cases, FR-031 and the transport codes.
MATRIX: tuple[Row, ...] = (
    # Missing / empty / invalid time zone (Edge Cases; R-10 §3).
    Row("tz-omitted", "CAL_TIMEZONE_MISSING", BM, _post_bm(timezone=...)),
    Row("tz-null", "CAL_TIMEZONE_MISSING", BM, _post_bm(timezone=None)),
    Row("tz-empty", "CAL_TIMEZONE_MISSING", BM, _post_bm(timezone="")),
    Row("tz-blank", "CAL_TIMEZONE_MISSING", BM, _post_bm(timezone="   ")),
    Row("tz-invalid", "CAL_TIMEZONE_INVALID", BM, _post_bm(timezone="Mars/Olympus")),
    Row(
        "tz-empty-conversion",
        "CAL_TIMEZONE_INVALID",
        FG,
        _post(FROM_GREGORIAN, {"date": "2025-08-01", "timezone": ""}),
    ),
    Row(
        "tz-invalid-to-gregorian",
        "CAL_TIMEZONE_INVALID",
        TG,
        _post(TO_GREGORIAN, {"lunar_date": _lunar(2025, 6, 8), "timezone": "Mars/X"}),
    ),
    # Unknown rule setting names and values (Edge Cases; data-model §1.3).
    Row(
        "setting-unknown-name",
        "CAL_UNKNOWN_RULE_SETTING",
        BM,
        _post_bm(settings={"school": "ziwei"}),
        {"field": "<unknown>", "allowed_values": SETTING_FIELDS},
    ),
    Row(
        "setting-utc-plus-9",
        "CAL_UNKNOWN_RULE_SETTING",
        BM,
        _post_bm(settings={"lunar_table_basis": "utc_plus_9"}),
        {"field": "lunar_table_basis", "allowed_values": ["utc_plus_8"]},
    ),
    Row(
        "setting-late-zi-value",
        "CAL_UNKNOWN_RULE_SETTING",
        FG,
        _post(FROM_GREGORIAN, {"date": "2025-08-01", "settings": {"late_zi_day": "x"}}),
        {"field": "late_zi_day", "allowed_values": ["advance", "no_advance"]},
    ),
    # Invalid dates and time specifications (Edge Cases; R-10 §1, §2, §5; SPEC-R2-002).
    Row(
        "calendar-unknown",
        "CAL_INVALID_DATETIME",
        BM,
        _post_bm(calendar="julian"),
    ),
    Row(
        "gregorian-feb-30",
        "CAL_INVALID_DATETIME",
        BM,
        _post_bm(gregorian_date=_date(2023, 2, 30)),
    ),
    Row(
        "gregorian-feb-29-common-year",
        "CAL_INVALID_DATETIME",
        BM,
        _post_bm(gregorian_date=_date(1900, 2, 29)),
    ),
    Row(
        "both-dates",
        "CAL_INVALID_DATETIME",
        BM,
        _post_bm(lunar_date=_lunar(2023, 12, 25)),
    ),
    Row(
        "occurrence-third",
        "CAL_INVALID_DATETIME",
        BM,
        _post_bm(occurrence="third"),
    ),
    Row(
        "zi-part-invalid",
        "CAL_INVALID_DATETIME",
        BM,
        _post_bm(time={"precision": "shichen", "branch": 0, "zi_part": "middle"}),
    ),
    Row(
        "iso-basic-date",
        "CAL_INVALID_DATETIME",
        FG,
        _post(FROM_GREGORIAN, {"date": "20250801"}),
    ),
    Row(
        "iso-week-date",
        "CAL_INVALID_DATETIME",
        FG,
        _post(FROM_GREGORIAN, {"date": "2025-W31-5"}),
    ),
    # Out of the supported years (Edge Cases; R-10 §1).
    Row(
        "gregorian-1899",
        "CAL_YEAR_OUT_OF_RANGE",
        BM,
        _post_bm(gregorian_date=_date(1899, 12, 31)),
    ),
    Row(
        "gregorian-2101",
        "CAL_YEAR_OUT_OF_RANGE",
        BM,
        _post_bm(gregorian_date=_date(2101, 1, 1)),
    ),
    Row(
        "gregorian-year-0",
        "CAL_YEAR_OUT_OF_RANGE",
        BM,
        _post_bm(gregorian_date=_date(0, 1, 1)),
    ),
    Row(
        "gregorian-year-10000",
        "CAL_YEAR_OUT_OF_RANGE",
        BM,
        _post_bm(gregorian_date=_date(10000, 1, 1)),
    ),
    Row(
        "lunar-year-1898",
        "CAL_YEAR_OUT_OF_RANGE",
        BM,
        _post_bm(calendar="lunar", gregorian_date=..., lunar_date=_lunar(1898, 1, 1)),
    ),
    Row(
        "lunar-converts-before-1900",
        "CAL_YEAR_OUT_OF_RANGE",
        TG,
        _post(TO_GREGORIAN, {"lunar_date": _lunar(1899, 1, 5)}),
    ),
    Row(
        "from-gregorian-1899",
        "CAL_YEAR_OUT_OF_RANGE",
        FG,
        _post(FROM_GREGORIAN, {"date": "1899-12-31"}),
    ),
    Row(
        "to-gregorian-lunar-2101",
        "CAL_YEAR_OUT_OF_RANGE",
        TG,
        _post(TO_GREGORIAN, {"lunar_date": _lunar(2101, 1, 1)}),
    ),
    Row(
        "solar-terms-1899",
        "CAL_YEAR_OUT_OF_RANGE",
        (SOLAR_TERMS, "get"),
        _get("/api/v1/calendar/solar-terms/1899"),
    ),
    Row(
        "lunar-year-2101",
        "CAL_YEAR_OUT_OF_RANGE",
        (LUNAR_YEARS, "get"),
        _get("/api/v1/calendar/lunar/years/2101"),
    ),
    # DST: skipped and repeated clock readings (Edge Cases; FR-004; R-11).
    Row(
        "dst-gap-grade-a",
        "CAL_NONEXISTENT_LOCAL_TIME",
        BM,
        _post_bm(gregorian_date=_date(1979, 7, 1), time=_minute(0, 30)),
        TAIPEI_1979_GAP,
    ),
    Row(
        "dst-gap-grade-b-empty-window",
        "CAL_NONEXISTENT_LOCAL_TIME",
        BM,
        _post_bm(
            gregorian_date=_date(1979, 7, 1),
            time={"precision": "shichen", "branch": 0, "zi_part": "early"},
        ),
        TAIPEI_1979_GAP,
    ),
    Row(
        "apia-2011-12-30-grade-c",
        "CAL_NONEXISTENT_LOCAL_TIME",
        BM,
        _post_bm(
            gregorian_date=_date(2011, 12, 30),
            time={"precision": "unknown"},
            timezone="Pacific/Apia",
        ),
        {"offset_before": "-10:00", "offset_after": "+14:00", "gap_minutes": 1440},
    ),
    Row(
        "dst-fold-grade-a",
        "CAL_AMBIGUOUS_LOCAL_TIME",
        BM,
        _post_bm(gregorian_date=_date(1979, 9, 30), time=_minute(23, 30)),
        {
            "candidates": [
                {"occurrence": "first", "utc_offset": "+09:00", "is_dst": True},
                {"occurrence": "second", "utc_offset": "+08:00", "is_dst": False},
            ]
        },
    ),
    # Lunar dates that do not exist (Edge Cases; FR-012; R-10 §1).
    Row(
        "lunar-missing-leap-month",
        "CAL_INVALID_LUNAR_DATE",
        BM,
        _post_bm(
            calendar="lunar",
            gregorian_date=...,
            lunar_date=_lunar(1987, 5, 5, leap=True),
        ),
    ),
    Row(
        "lunar-month-13",
        "CAL_INVALID_LUNAR_DATE",
        TG,
        _post(TO_GREGORIAN, {"lunar_date": _lunar(2024, 13, 1)}),
    ),
    Row(
        "lunar-day-30-in-short-month",
        "CAL_INVALID_LUNAR_DATE",
        TG,
        # 2024 正月 has 29 days (正月初一 2024-02-10, 二月初一 2024-03-10).
        _post(TO_GREGORIAN, {"lunar_date": _lunar(2024, 1, 30)}),
    ),
    # Longitude (Edge Cases; FR-024).
    Row(
        "tst-without-longitude",
        "CAL_LONGITUDE_REQUIRED",
        BM,
        _post_bm(settings={"true_solar_time": "on"}),
    ),
    Row(
        "longitude-above-180",
        "CAL_LONGITUDE_INVALID",
        BM,
        _post_bm(longitude=180.5, settings={"true_solar_time": "on"}),
    ),
    Row(
        "longitude-below-minus-180",
        "CAL_LONGITUDE_INVALID",
        BM,
        _post_bm(longitude=-181.0),
    ),
    # Zi hour without early/late (FR-019).
    Row(
        "zi-hour-unspecified",
        "CAL_ZI_HOUR_UNSPECIFIED",
        BM,
        _post_bm(time={"precision": "shichen", "branch": 0}),
    ),
    # Grades E and F and a missing date object (Edge Cases; FR-021; R-10 §2).
    Row(
        "missing-gregorian-date",
        "CAL_INSUFFICIENT_INPUT",
        BM,
        _post_bm(gregorian_date=...),
    ),
    Row(
        "grade-e-gregorian-year-only",
        "CAL_INSUFFICIENT_INPUT",
        BM,
        _post_bm(gregorian_date=_date(1996), time={"precision": "unknown"}),
    ),
    Row(
        "grade-e-lunar-year-only",
        "CAL_INSUFFICIENT_INPUT",
        BM,
        _post_bm(
            calendar="lunar",
            gregorian_date=...,
            lunar_date={"year": 1996},
            time={"precision": "unknown"},
        ),
    ),
    Row(
        "grade-f-date-uncertain",
        "CAL_INSUFFICIENT_INPUT",
        BM,
        _post_bm(date_uncertain=True),
    ),
    # Rate limit (FR-035).
    Row(
        "rate-limited",
        "CAL_RATE_LIMITED",
        (SOLAR_TERMS, "get"),
        _rate_limited,
    ),
    # Transport codes (R-10).
    Row(
        "malformed-type",
        "API_REQUEST_MALFORMED",
        BM,
        _post_bm(time={"precision": "minute", "hour": "17", "minute": 0}),
        None,
        _check_malformed_fields,
    ),
    Row(
        "payload-too-large",
        "API_PAYLOAD_TOO_LARGE",
        BM,
        lambda apps: apps.dev.post(
            BIRTH_MOMENT,
            content=b"{" + b" " * (4 * 1024) + b"}",
            headers={"content-type": "application/json"},
        ),
    ),
    Row(
        "origin-not-allowed",
        "API_ORIGIN_NOT_ALLOWED",
        BM,
        lambda apps: apps.dev.post(
            BIRTH_MOMENT, json=GRADE_A, headers={"Origin": "https://evil.example.net"}
        ),
    ),
    Row(
        "origin-null",
        "API_ORIGIN_NOT_ALLOWED",
        (SOLAR_TERMS, "get"),
        lambda apps: apps.dev.get(
            "/api/v1/calendar/solar-terms/2024", headers={"Origin": "null"}
        ),
    ),
    Row(
        "https-required",
        "API_HTTPS_REQUIRED",
        BM,
        lambda apps: apps.production.post(BIRTH_MOMENT, json=GRADE_A),
    ),
    Row(
        "not-found",
        "API_NOT_FOUND",
        None,
        _get("/api/v1/calendar/no-such-endpoint"),
    ),
    Row(
        "method-not-allowed",
        "API_METHOD_NOT_ALLOWED",
        None,
        lambda apps: apps.dev.get(BIRTH_MOMENT),
    ),
    Row(
        "internal-error",
        "API_INTERNAL_ERROR",
        BM,
        lambda apps: apps.failing.post(BIRTH_MOMENT, json=GRADE_A),
    ),
    Row(
        "service-unavailable",
        "API_SERVICE_UNAVAILABLE",
        (HEALTH, "get"),
        lambda apps: apps.not_ready.get(HEALTH),
    ),
)

#: Extra per-row response checks beyond the shared ones.
HEADER_CHECKS: dict[str, Callable[[Any], None]] = {"rate-limited": _check_retry_after}


@pytest.fixture
def apps(calendar_service: CalendarService) -> Apps:
    return Apps(service=calendar_service)


def _documented_codes(
    contract: dict[str, JSON], row: Row, status: int
) -> tuple[set[str], str]:
    """The codes the contract lists for the row's response, and its schema `$ref`."""
    if row.operation is None:
        response = contract["components"]["responses"][GLOBAL_RESPONSES[row.code]]
    else:
        path, method = row.operation
        response = contract["paths"][path][method]["responses"][str(status)]
        ref = response.get("$ref")
        if ref is not None:
            name = ref.removeprefix("#/components/responses/")
            response = contract["components"]["responses"][name]
    codes = set(response.get("x-error-codes", ()))
    schema_ref = response["content"]["application/json"]["schema"]["$ref"]
    return codes, schema_ref


def test_matrix_covers_every_error_code(openapi_contract: dict[str, JSON]) -> None:
    enum = openapi_contract["components"]["schemas"]["ErrorCode"]["enum"]
    assert sorted({row.code for row in MATRIX}) == sorted(enum)
    assert sorted(STATUS_BY_CODE) == sorted(enum)
    assert len([code for code in enum if code.startswith("CAL_")]) == 13
    assert len([code for code in enum if code.startswith("API_")]) == 8


@pytest.mark.parametrize("row", MATRIX, ids=lambda row: row.id)
def test_error_code_matrix(
    row: Row,
    apps: Apps,
    openapi_contract: dict[str, JSON],
    response_validator: Validator,
) -> None:
    response = row.trigger(apps)
    status = STATUS_BY_CODE[row.code]
    assert response.status_code == status
    assert response.headers["content-type"].startswith("application/json")
    assert response.headers["cache-control"] == "no-store"

    documented, schema_ref = _documented_codes(openapi_contract, row, status)
    assert schema_ref == "#/components/schemas/ErrorResponse"
    if documented:  # `/healthz` 503 documents the schema only
        assert row.code in documented
    else:
        assert row.operation == (HEALTH, "get")

    schemas = openapi_contract["components"]["schemas"]
    body = response.json()
    # Exactly the contract ErrorResponse: one `error` object, no partial result.
    assert set(body) == set(schemas["ErrorResponse"]["required"]) == {"error"}
    error = body["error"]
    assert set(error) == set(schemas["ErrorBody"]["properties"])
    assert set(schemas["ErrorBody"]["required"]) <= set(error)
    assert error["code"] == row.code
    assert set(error["details"]) <= set(schemas["ErrorDetails"]["properties"])
    if row.details is not None:
        assert error["details"] == row.details
    if row.check is not None:
        row.check(error["details"])
    assert error["request_id"] == response.headers["x-request-id"]
    validated = response_validator(ErrorResponse, response.content)
    assert validated.error.code.value == row.code
    if row.id in HEADER_CHECKS:
        HEADER_CHECKS[row.id](response)


#: Known paths with a trailing slash, one per operation (R-003 of the T171 ruling): the
#: framework must not answer them with a 307 redirect (whose `Location` is built from
#: the request `Host`, and which makes clients resend a birth-data body) but with the
#: contract's global 404 `API_NOT_FOUND`.
TRAILING_SLASH_REQUESTS = (
    ("post", BIRTH_MOMENT + "/"),
    ("get", "/api/v1/calendar/solar-terms/2024/"),
    ("post", FROM_GREGORIAN + "/"),
    ("post", TO_GREGORIAN + "/"),
    ("get", "/api/v1/calendar/lunar/years/2024/"),
    ("get", HEALTH + "/"),
)


@pytest.mark.parametrize(
    ("method", "path"),
    TRAILING_SLASH_REQUESTS,
    ids=[f"{method}-{path}" for method, path in TRAILING_SLASH_REQUESTS],
)
def test_trailing_slash_paths_return_api_not_found(
    method: str,
    path: str,
    apps: Apps,
    openapi_contract: dict[str, JSON],
    response_validator: Validator,
) -> None:
    body = GRADE_A if method == "post" else None
    response = apps.dev.request(
        method.upper(),
        path,
        json=body,
        headers={"Host": "evil.example"},
        follow_redirects=False,
    )
    assert response.status_code == 404
    assert "location" not in response.headers
    assert response.headers["content-type"].startswith("application/json")
    assert response.headers["cache-control"] == "no-store"
    not_found = openapi_contract["components"]["responses"]["NotFound"]
    assert "API_NOT_FOUND" in not_found["x-error-codes"]
    body_json = response.json()
    assert set(body_json) == {"error"}
    assert body_json["error"]["code"] == "API_NOT_FOUND"
    assert body_json["error"]["details"] == {}
    assert body_json["error"]["request_id"] == response.headers["x-request-id"]
    validated = response_validator(ErrorResponse, response.content)
    assert validated.error.code.value == "API_NOT_FOUND"


def test_every_edge_case_error_code_is_a_documented_422_of_its_operation(
    openapi_contract: dict[str, JSON],
) -> None:
    """Each domain row's operation lists its code under 422 (`x-error-codes`)."""
    for row in MATRIX:
        if STATUS_BY_CODE[row.code] != 422:
            continue
        assert row.operation is not None
        documented, _ = _documented_codes(openapi_contract, row, 422)
        assert row.code in documented, row.id


def test_openapi_document_equals_the_contract(
    calendar_service: CalendarService,
    openapi_contract: dict[str, JSON],
    openapi_diff: Differ,
) -> None:
    """Full-document equality (R-17 rules): every operation, every component schema."""
    actual = create_app(_settings(), calendar_service=calendar_service).openapi()
    assert openapi_diff(openapi_contract, actual) == []
    for path, item in openapi_contract["paths"].items():
        for method, operation in item.items():
            assert (
                actual["paths"][path][method]["operationId"]
                == (operation["operationId"])
            )
