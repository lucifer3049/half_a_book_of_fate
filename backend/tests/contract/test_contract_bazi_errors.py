"""HTTP error contract tests for `POST /api/v1/bazi/chart` (tasks T039).

FR-004, FR-050, FR-051, FR-054; SC-008; US5 #4; research R-05, R-12.
Covers all 16 domain/rate-limit error codes (12 CAL_* domain codes + 4 BAZI_*),
transport errors (400, 403, 404, 405, 413), ErrorResponse schema validation,
no partial chart leakage, no PII/input echoing, and fixed validation precedence.
"""

from __future__ import annotations

import copy
import json
from dataclasses import dataclass
from typing import Any

import pytest
from fastapi.testclient import TestClient

from hbof.calendar import (
    BirthMomentInput,
    CalendarError,
    CalendarService,
    GregorianDateParts,
    LunarDateParts,
    MinuteTime,
    ShichenTime,
    UnknownTime,
)
from hbof.main import create_app
from hbof.shared.config import AppSettings, Environment
from hbof.shared.errors import ErrorResponse
from tests.contract.conftest import load_bazi_contract, validate_response_body

CHART_PATH = "/api/v1/bazi/chart"
ALLOWED_ORIGIN = "https://app.example.com"
CHART_KEYS = frozenset(
    {
        "result_kind",
        "calendar",
        "meta",
        "chart",
        "candidates",
        "window_end_utc_offset",
        "true_solar_time_comparison",
    }
)
CANARY_TZ = "Mars/Canary_9a8b"
CANARY_KEY = "zz_canary_unknown_7e4c"

BASE_BODY: dict[str, Any] = {
    "calendar": "gregorian",
    "gregorian_date": {"year": 1990, "month": 5, "day": 15},
    "time": {"precision": "minute", "hour": 10, "minute": 30},
    "timezone": "Asia/Taipei",
    "gender": "male",
}


def _body(**changes: Any) -> dict[str, Any]:
    payload: dict[str, Any] = copy.deepcopy(BASE_BODY)
    for key, value in changes.items():
        if value is ...:
            payload.pop(key, None)
        else:
            payload[key] = value
    return payload


def _settings(**overrides: Any) -> AppSettings:
    params: dict[str, Any] = {
        "env": Environment.DEVELOPMENT,
        "cors_allowed_origins": (ALLOWED_ORIGIN,),
        "rate_limit_per_minute": 10_000,
        "rate_limit_burst": 10_000,
    }
    params.update(overrides)
    return AppSettings(**params)


def _client(service: CalendarService, **overrides: Any) -> TestClient:
    app = create_app(_settings(**overrides), calendar_service=service)
    app.state.ready = True
    return TestClient(app)


def _contract_allowed_codes(status: int) -> list[str]:
    doc = load_bazi_contract()
    if status == 404:
        return list(doc["components"]["responses"]["NotFound"]["x-error-codes"])
    if status == 405:
        return list(doc["components"]["responses"]["MethodNotAllowed"]["x-error-codes"])
    resp = doc["paths"][CHART_PATH]["post"]["responses"][str(status)]
    if "$ref" in resp:
        name = resp["$ref"].removeprefix("#/components/responses/")
        resp = doc["components"]["responses"][name]
    return list(resp["x-error-codes"])


def _assert_contract_error(
    response: Any,
    *,
    expected_status: int,
    expected_code: str,
    forbidden_substrings: tuple[str, ...] = (),
) -> dict[str, Any]:
    assert response.status_code == expected_status, response.text
    assert response.headers.get("cache-control") == "no-store"
    assert response.headers.get("x-request-id")

    parsed = validate_response_body(ErrorResponse, response.content)
    assert parsed.error.code.value == expected_code
    assert expected_code in _contract_allowed_codes(expected_status)
    assert parsed.error.request_id == response.headers["x-request-id"]

    raw: dict[str, Any] = response.json()
    assert set(raw.keys()) == {"error"}
    assert not (set(raw.keys()) & CHART_KEYS)

    for forbidden in forbidden_substrings:
        assert forbidden not in response.text
    return raw["error"]


# --- 4 BAZI_* codes ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("case_id", "payload"),
    [
        ("omitted", _body(gender=...)),
        ("null", _body(gender=None)),
    ],
)
def test_bazi_gender_required(
    calendar_service: CalendarService, case_id: str, payload: dict[str, Any]
) -> None:
    response = _client(calendar_service).post(CHART_PATH, json=payload)
    error = _assert_contract_error(
        response,
        expected_status=422,
        expected_code="BAZI_GENDER_REQUIRED",
        forbidden_substrings=("1990-05-15", "10:30", "Asia/Taipei"),
    )
    assert error["details"] == {"field": "gender"}


@pytest.mark.parametrize("bad_gender", ["", "x", "nonbinary"])
def test_bazi_gender_invalid(
    calendar_service: CalendarService, bad_gender: str
) -> None:
    response = _client(calendar_service).post(CHART_PATH, json=_body(gender=bad_gender))
    forbidden = ("1990-05-15", "Asia/Taipei") + ((bad_gender,) if bad_gender else ())
    error = _assert_contract_error(
        response,
        expected_status=422,
        expected_code="BAZI_GENDER_INVALID",
        forbidden_substrings=forbidden,
    )
    assert error["details"] == {
        "field": "gender",
        "allowed_values": ["male", "female"],
    }


def test_bazi_unknown_rule_setting_unknown_key_and_fixed_value(
    calendar_service: CalendarService,
) -> None:
    client = _client(calendar_service)

    unknown = client.post(
        CHART_PATH, json=_body(bazi_settings={CANARY_KEY: "anything"})
    )
    err_unknown = _assert_contract_error(
        unknown,
        expected_status=422,
        expected_code="BAZI_UNKNOWN_RULE_SETTING",
        forbidden_substrings=(CANARY_KEY, "1990-05-15", "Asia/Taipei"),
    )
    assert err_unknown["details"]["field"] == "<unknown>"
    assert len(err_unknown["details"]["allowed_values"]) == 20

    fixed = client.post(CHART_PATH, json=_body(bazi_settings={"xiaoyun": "show"}))
    err_fixed = _assert_contract_error(
        fixed,
        expected_status=422,
        expected_code="BAZI_UNKNOWN_RULE_SETTING",
        forbidden_substrings=('"show"', "1990-05-15", "Asia/Taipei"),
    )
    assert err_fixed["details"] == {
        "field": "xiaoyun",
        "allowed_values": ["after_hour_pillar"],
    }

    fixed_fuyin = client.post(
        CHART_PATH, json=_body(bazi_settings={"fuyin_scope": "yun_only"})
    )
    err_fuyin = _assert_contract_error(
        fixed_fuyin,
        expected_status=422,
        expected_code="BAZI_UNKNOWN_RULE_SETTING",
        forbidden_substrings=("yun_only", "1990-05-15", "Asia/Taipei"),
    )
    assert err_fuyin["details"] == {
        "field": "fuyin_scope",
        "allowed_values": ["natal_included"],
    }


def test_bazi_rate_limited(calendar_service: CalendarService) -> None:
    client = _client(calendar_service, rate_limit_per_minute=1, rate_limit_burst=1)
    first = client.post(CHART_PATH, json=_body(gender=None))
    assert first.status_code == 422
    limited = client.post(CHART_PATH, json=_body(gender=None))
    error = _assert_contract_error(
        limited,
        expected_status=429,
        expected_code="BAZI_RATE_LIMITED",
        forbidden_substrings=("1990-05-15", "Asia/Taipei"),
    )
    assert error["details"] == {}
    assert int(limited.headers["retry-after"]) >= 1


# --- 12 CAL_* domain codes pass-through (FR-004) -------------------------------------


@dataclass(frozen=True)
class CalPassThroughCase:
    code: str
    http_body: dict[str, Any]
    domain_input: BirthMomentInput
    forbidden: tuple[str, ...] = ()


CAL_CASES: tuple[CalPassThroughCase, ...] = (
    CalPassThroughCase(
        code="CAL_TIMEZONE_MISSING",
        http_body=_body(timezone=None),
        domain_input=BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(1990, 5, 15),
            time=MinuteTime(hour=10, minute=30),
            timezone=None,
        ),
        forbidden=("1990-05-15", "male"),
    ),
    CalPassThroughCase(
        code="CAL_TIMEZONE_INVALID",
        http_body=_body(timezone=CANARY_TZ),
        domain_input=BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(1990, 5, 15),
            time=MinuteTime(hour=10, minute=30),
            timezone=CANARY_TZ,
        ),
        forbidden=(CANARY_TZ, "1990-05-15", "male"),
    ),
    CalPassThroughCase(
        code="CAL_INVALID_DATETIME",
        http_body=_body(gregorian_date={"year": 2023, "month": 2, "day": 29}),
        domain_input=BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(2023, 2, 29),
            time=MinuteTime(hour=10, minute=30),
            timezone="Asia/Taipei",
        ),
        forbidden=("2023-02-29", "Asia/Taipei", "male"),
    ),
    CalPassThroughCase(
        code="CAL_YEAR_OUT_OF_RANGE",
        http_body=_body(gregorian_date={"year": 1899, "month": 6, "day": 1}),
        domain_input=BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(1899, 6, 1),
            time=MinuteTime(hour=10, minute=30),
            timezone="Asia/Taipei",
        ),
        forbidden=("1899", "Asia/Taipei", "male"),
    ),
    CalPassThroughCase(
        code="CAL_NONEXISTENT_LOCAL_TIME",
        http_body=_body(
            gregorian_date={"year": 1979, "month": 7, "day": 1},
            time={"precision": "minute", "hour": 0, "minute": 30},
        ),
        domain_input=BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(1979, 7, 1),
            time=MinuteTime(hour=0, minute=30),
            timezone="Asia/Taipei",
        ),
        forbidden=("1979-07-01", "00:30", "Asia/Taipei"),
    ),
    CalPassThroughCase(
        code="CAL_AMBIGUOUS_LOCAL_TIME",
        http_body=_body(
            gregorian_date={"year": 1979, "month": 9, "day": 30},
            time={"precision": "minute", "hour": 23, "minute": 30},
        ),
        domain_input=BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(1979, 9, 30),
            time=MinuteTime(hour=23, minute=30),
            timezone="Asia/Taipei",
        ),
        forbidden=("1979-09-30", "23:30", "Asia/Taipei"),
    ),
    CalPassThroughCase(
        code="CAL_INVALID_LUNAR_DATE",
        http_body=_body(
            calendar="lunar",
            gregorian_date=...,
            lunar_date={"year": 2024, "month": 4, "is_leap_month": True, "day": 1},
        ),
        domain_input=BirthMomentInput(
            calendar="lunar",
            lunar_date=LunarDateParts(2024, 4, True, 1),
            time=MinuteTime(hour=10, minute=30),
            timezone="Asia/Taipei",
        ),
        forbidden=("Asia/Taipei", "male"),
    ),
    CalPassThroughCase(
        code="CAL_UNKNOWN_RULE_SETTING",
        http_body=_body(calendar_settings={CANARY_KEY: "bad"}),
        domain_input=BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(1990, 5, 15),
            time=MinuteTime(hour=10, minute=30),
            timezone="Asia/Taipei",
            settings={CANARY_KEY: "bad"},
        ),
        forbidden=(CANARY_KEY, "1990-05-15", "Asia/Taipei"),
    ),
    CalPassThroughCase(
        code="CAL_LONGITUDE_REQUIRED",
        http_body=_body(calendar_settings={"true_solar_time": "on"}),
        domain_input=BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(1990, 5, 15),
            time=MinuteTime(hour=10, minute=30),
            timezone="Asia/Taipei",
            settings={"true_solar_time": "on"},
        ),
        forbidden=("1990-05-15", "Asia/Taipei"),
    ),
    CalPassThroughCase(
        code="CAL_LONGITUDE_INVALID",
        http_body=_body(longitude=181.25),
        domain_input=BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(1990, 5, 15),
            time=MinuteTime(hour=10, minute=30),
            timezone="Asia/Taipei",
            longitude=181.25,
        ),
        forbidden=("181.25", "1990-05-15", "Asia/Taipei"),
    ),
    CalPassThroughCase(
        code="CAL_ZI_HOUR_UNSPECIFIED",
        http_body=_body(time={"precision": "shichen", "branch": 0}),
        domain_input=BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(1990, 5, 15),
            time=ShichenTime(branch=0, zi_part=None),
            timezone="Asia/Taipei",
        ),
        forbidden=("1990-05-15", "Asia/Taipei"),
    ),
    CalPassThroughCase(
        code="CAL_INSUFFICIENT_INPUT",
        http_body=_body(
            gregorian_date={"year": 1990, "month": 5},
            time={"precision": "unknown"},
        ),
        domain_input=BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(1990, 5, None),
            time=UnknownTime(),
            timezone="Asia/Taipei",
        ),
        forbidden=("1990", "Asia/Taipei"),
    ),
)


def _normalize_domain_details(details: Any) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in details.items():
        if isinstance(value, tuple):
            out[key] = [
                dict(item) if hasattr(item, "items") else item for item in value
            ]
        else:
            out[key] = value
    return out


def test_all_twelve_cal_domain_codes_are_covered() -> None:
    doc = load_bazi_contract()
    all_422 = set(doc["paths"][CHART_PATH]["post"]["responses"]["422"]["x-error-codes"])
    cal_422 = {code for code in all_422 if code.startswith("CAL_")}
    assert len(cal_422) == 12
    assert {case.code for case in CAL_CASES} == cal_422


@pytest.mark.parametrize("case", CAL_CASES, ids=lambda c: c.code)
def test_cal_error_passthrough_matches_calendar_service_exactly(
    calendar_service: CalendarService, case: CalPassThroughCase
) -> None:
    with pytest.raises(CalendarError) as cal_exc:
        calendar_service.resolve_birth_moment(case.domain_input)
    expected_code = cal_exc.value.code.value
    expected_details = _normalize_domain_details(cal_exc.value.details)
    assert expected_code == case.code

    response = _client(calendar_service).post(CHART_PATH, json=case.http_body)
    error = _assert_contract_error(
        response,
        expected_status=422,
        expected_code=expected_code,
        forbidden_substrings=case.forbidden,
    )
    assert error["details"] == expected_details


# --- Transport errors ----------------------------------------------------------------


@pytest.mark.parametrize("bad_gender", [123, True, [], {}])
def test_non_string_gender_returns_400_malformed(
    calendar_service: CalendarService, bad_gender: Any
) -> None:
    response = _client(calendar_service).post(CHART_PATH, json=_body(gender=bad_gender))
    error = _assert_contract_error(
        response,
        expected_status=400,
        expected_code="API_REQUEST_MALFORMED",
        forbidden_substrings=("1990-05-15", "Asia/Taipei"),
    )
    assert "body.gender" in error["details"]["fields"]


def test_payload_4097_bytes_returns_413(calendar_service: CalendarService) -> None:
    raw = b"{" + b" " * 4095 + b"}"
    assert len(raw) == 4097
    response = _client(calendar_service).post(
        CHART_PATH, content=raw, headers={"content-type": "application/json"}
    )
    _assert_contract_error(
        response, expected_status=413, expected_code="API_PAYLOAD_TOO_LARGE"
    )


def test_disallowed_origin_returns_403(calendar_service: CalendarService) -> None:
    response = _client(calendar_service).post(
        CHART_PATH,
        json=_body(gender=None),
        headers={"Origin": "https://evil.example.net"},
    )
    _assert_contract_error(
        response, expected_status=403, expected_code="API_ORIGIN_NOT_ALLOWED"
    )


def test_wrong_method_returns_405_and_trailing_slash_returns_404(
    calendar_service: CalendarService,
) -> None:
    client = _client(calendar_service)
    method_resp = client.get(CHART_PATH)
    _assert_contract_error(
        method_resp, expected_status=405, expected_code="API_METHOD_NOT_ALLOWED"
    )
    slash_resp = client.post(CHART_PATH + "/", json=_body(gender=None))
    _assert_contract_error(
        slash_resp, expected_status=404, expected_code="API_NOT_FOUND"
    )


# --- HTTP error precedence order -----------------------------------------------------


def test_http_error_precedence_matches_r05(calendar_service: CalendarService) -> None:
    client = _client(calendar_service)

    r1 = client.post(
        CHART_PATH,
        json=_body(
            gender=None,
            bazi_settings={"earth_growth": "bad"},
            timezone=CANARY_TZ,
        ),
    )
    _assert_contract_error(
        r1,
        expected_status=422,
        expected_code="BAZI_GENDER_REQUIRED",
        forbidden_substrings=(CANARY_TZ, "1990-05-15"),
    )

    r2 = client.post(
        CHART_PATH,
        json=_body(
            gender="x",
            bazi_settings={"earth_growth": "bad"},
            timezone=CANARY_TZ,
        ),
    )
    _assert_contract_error(
        r2,
        expected_status=422,
        expected_code="BAZI_GENDER_INVALID",
        forbidden_substrings=(CANARY_TZ, "1990-05-15"),
    )

    r3 = client.post(
        CHART_PATH,
        json=_body(
            gender="male",
            bazi_settings={"yangren_method": "bad_y", "earth_growth": "bad_e"},
            timezone=CANARY_TZ,
        ),
    )
    err3 = _assert_contract_error(
        r3,
        expected_status=422,
        expected_code="BAZI_UNKNOWN_RULE_SETTING",
        forbidden_substrings=(CANARY_TZ, "1990-05-15"),
    )
    assert err3["details"]["field"] == "earth_growth"

    # Reversed JSON key order yields the exact same error.
    raw_reversed = json.dumps(
        _body(
            gender="male",
            bazi_settings={"earth_growth": "bad_e", "yangren_method": "bad_y"},
            timezone=CANARY_TZ,
        )
    )
    r3_rev = client.post(
        CHART_PATH,
        content=raw_reversed,
        headers={"content-type": "application/json"},
    )
    assert r3_rev.json()["error"]["details"] == err3["details"]
