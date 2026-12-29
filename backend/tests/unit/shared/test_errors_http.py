"""T061: `hbof.shared.errors` (FR-031, FR-032; research R-10, R-17).

`ErrorResponse` shape, the 21 error codes and their HTTP statuses, fixed messages,
`RequestValidationError` → 400 without echoing input (unknown path segments become
`"<unknown>"`), unhandled exception → 500, 404 and 405.
"""

from __future__ import annotations

import json
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, ConfigDict
from pydantic.json_schema import models_json_schema

from hbof.shared.errors import (
    UNKNOWN_SEGMENT,
    ApiError,
    ErrorCode,
    ErrorDetails,
    ErrorResponse,
    http_status_for,
    install_exception_handlers,
    message_for,
)
from tests.contract.conftest import (
    load_bazi_contract,
    load_contract,
    load_explain_contract,
    normalize_schema,
)
from tests.unit.shared.support import (
    CANARY_DATETIME,
    CANARY_KEY,
    CANARY_LONGITUDE,
    CANARY_TIMEZONE,
)

CANARIES = (CANARY_DATETIME, CANARY_KEY, CANARY_LONGITUDE, CANARY_TIMEZONE)

EXPECTED_STATUS: dict[str, int] = {
    "CAL_TIMEZONE_MISSING": 422,
    "CAL_TIMEZONE_INVALID": 422,
    "CAL_INVALID_DATETIME": 422,
    "CAL_YEAR_OUT_OF_RANGE": 422,
    "CAL_NONEXISTENT_LOCAL_TIME": 422,
    "CAL_AMBIGUOUS_LOCAL_TIME": 422,
    "CAL_INVALID_LUNAR_DATE": 422,
    "CAL_UNKNOWN_RULE_SETTING": 422,
    "CAL_LONGITUDE_REQUIRED": 422,
    "CAL_LONGITUDE_INVALID": 422,
    "CAL_ZI_HOUR_UNSPECIFIED": 422,
    "CAL_INSUFFICIENT_INPUT": 422,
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


class _Inner(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    month: int


class _Probe(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    year: int
    inner: _Inner | None = None
    items: list[_Inner] = []


def _build_app() -> FastAPI:
    app = FastAPI()
    install_exception_handlers(app)

    @app.post("/probe")
    def probe(body: _Probe) -> dict[str, str]:
        return {"ok": "yes"}

    @app.get("/items/{item_id}")
    def item(item_id: int) -> dict[str, int]:
        return {"item_id": item_id}

    @app.get("/boom")
    def boom() -> dict[str, str]:
        raise RuntimeError(
            f"failure while handling {CANARY_DATETIME} {CANARY_TIMEZONE}"
        )

    @app.get("/unavailable")
    def unavailable() -> dict[str, str]:
        raise ApiError(ErrorCode.API_SERVICE_UNAVAILABLE)

    @app.get("/ambiguous")
    def ambiguous() -> dict[str, str]:
        details = ErrorDetails.model_validate(
            {
                "candidates": [
                    {"occurrence": "first", "utc_offset": "+09:00", "is_dst": True},
                    {"occurrence": "second", "utc_offset": "+08:00", "is_dst": False},
                ]
            }
        )
        raise ApiError(ErrorCode.CAL_AMBIGUOUS_LOCAL_TIME, details=details)

    return app


@pytest.fixture
def client() -> TestClient:
    return TestClient(_build_app(), raise_server_exceptions=False)


def _assert_error_shape(payload: dict[str, Any], code: str) -> dict[str, Any]:
    assert set(payload) == {"error"}
    error = payload["error"]
    assert set(error) == {"code", "message", "details", "request_id"}
    assert error["code"] == code
    assert error["message"] == message_for(ErrorCode(code))
    assert isinstance(error["details"], dict)
    assert isinstance(error["request_id"], str)
    assert error["request_id"]
    return error


def _assert_no_canary(text: str) -> None:
    for canary in CANARIES:
        assert canary not in text


# --- code table -----------------------------------------------------------------------


def test_error_code_enum_matches_contract_exactly() -> None:
    contract_codes = load_contract()["components"]["schemas"]["ErrorCode"]["enum"]
    codes = [code.value for code in ErrorCode]
    assert len(contract_codes) == len(EXPECTED_STATUS) == 21
    assert [code for code in codes if code in contract_codes] == contract_codes
    assert contract_codes == list(EXPECTED_STATUS)
    assert len(ErrorCode) == 34
    bazi = load_bazi_contract()["components"]["schemas"]["ErrorCode"]["enum"]
    assert len(bazi) == 25
    assert [code for code in codes if code in bazi] == bazi
    explain = load_explain_contract()["components"]["schemas"]
    assert codes == explain["ErrorCode"]["enum"]


@pytest.mark.parametrize(
    ("code", "status"),
    [
        ("BAZI_GENDER_REQUIRED", 422),
        ("BAZI_GENDER_INVALID", 422),
        ("BAZI_UNKNOWN_RULE_SETTING", 422),
        ("BAZI_RATE_LIMITED", 429),
    ],
)
def test_bazi_http_status(code: str, status: int) -> None:
    assert code in ErrorCode.__members__
    assert http_status_for(ErrorCode(code)) == status


@pytest.mark.parametrize(("code", "status"), sorted(EXPECTED_STATUS.items()))
def test_http_status_for_each_code(code: str, status: int) -> None:
    assert http_status_for(ErrorCode(code)) == status


def test_messages_are_fixed_lookups_without_placeholders() -> None:
    for code in ErrorCode:
        message = message_for(code)
        assert message
        assert message.isascii()
        assert "{" not in message
        assert "%" not in message


def test_error_models_match_contract_components() -> None:
    _, top = models_json_schema(
        [(ErrorResponse, "serialization")], ref_template="#/components/schemas/{model}"
    )
    generated = top["$defs"]
    contract = load_contract()["components"]["schemas"]
    site = load_explain_contract()["components"]["schemas"]
    for name in ("ErrorCode", "ErrorDetails"):
        assert normalize_schema(generated[name]) == normalize_schema(site[name]), name
    assert set(contract["ErrorCode"]["enum"]) <= set(generated["ErrorCode"]["enum"])
    for field, schema in contract["ErrorDetails"]["properties"].items():
        actual = generated["ErrorDetails"]["properties"][field]
        assert normalize_schema(actual) == normalize_schema(schema), field
    for name in (
        "ErrorResponse",
        "ErrorBody",
        "AmbiguousTimeCandidate",
        "Occurrence",
        "UtcOffset",
    ):
        assert normalize_schema(generated[name]) == normalize_schema(contract[name]), (
            name
        )


def test_api_error_str_is_only_the_code() -> None:
    error = ApiError(ErrorCode.API_SERVICE_UNAVAILABLE)
    assert str(error) == "API_SERVICE_UNAVAILABLE"


# --- response shape -------------------------------------------------------------------


def test_api_error_renders_error_response(client: TestClient) -> None:
    response = client.get("/unavailable")
    assert response.status_code == 503
    assert response.headers["content-type"].startswith("application/json")
    error = _assert_error_shape(response.json(), "API_SERVICE_UNAVAILABLE")
    assert error["details"] == {}


def test_details_only_contain_whitelisted_fields(client: TestClient) -> None:
    response = client.get("/ambiguous")
    assert response.status_code == 422
    error = _assert_error_shape(response.json(), "CAL_AMBIGUOUS_LOCAL_TIME")
    assert error["details"] == {
        "candidates": [
            {"occurrence": "first", "utc_offset": "+09:00", "is_dst": True},
            {"occurrence": "second", "utc_offset": "+08:00", "is_dst": False},
        ]
    }


def test_details_model_rejects_non_whitelisted_fields() -> None:
    with pytest.raises(ValueError):
        ErrorDetails.model_validate({"birth": CANARY_DATETIME})


# --- RequestValidationError → 400 API_REQUEST_MALFORMED -------------------------------


def test_type_error_lists_field_path_without_value(client: TestClient) -> None:
    response = client.post("/probe", json={"year": CANARY_DATETIME})
    assert response.status_code == 400
    error = _assert_error_shape(response.json(), "API_REQUEST_MALFORMED")
    assert error["details"] == {"fields": ["body.year"]}
    _assert_no_canary(response.text)


def test_unknown_key_is_replaced_by_unknown_marker(client: TestClient) -> None:
    response = client.post("/probe", json={"year": 2024, CANARY_KEY: CANARY_LONGITUDE})
    assert response.status_code == 400
    error = _assert_error_shape(response.json(), "API_REQUEST_MALFORMED")
    assert error["details"] == {"fields": [f"body.{UNKNOWN_SEGMENT}"]}
    assert UNKNOWN_SEGMENT == "<unknown>"
    _assert_no_canary(response.text)


def test_nested_unknown_key_and_array_index(client: TestClient) -> None:
    response = client.post(
        "/probe",
        json={
            "year": 2024,
            "inner": {"month": 1, CANARY_KEY: 1},
            "items": [{"month": 2}, {"month": CANARY_TIMEZONE}],
        },
    )
    assert response.status_code == 400
    error = _assert_error_shape(response.json(), "API_REQUEST_MALFORMED")
    assert sorted(error["details"]["fields"]) == sorted(
        [f"body.inner.{UNKNOWN_SEGMENT}", "body.items.1.month"]
    )
    _assert_no_canary(response.text)


def test_invalid_json_reports_body_only(client: TestClient) -> None:
    response = client.post(
        "/probe",
        content=('{"year": "' + CANARY_DATETIME).encode(),
        headers={"content-type": "application/json"},
    )
    assert response.status_code == 400
    error = _assert_error_shape(response.json(), "API_REQUEST_MALFORMED")
    assert error["details"] == {"fields": ["body"]}
    _assert_no_canary(response.text)


def test_path_parameter_type_error(client: TestClient) -> None:
    response = client.get(f"/items/{CANARY_KEY}")
    assert response.status_code == 400
    error = _assert_error_shape(response.json(), "API_REQUEST_MALFORMED")
    assert error["details"] == {"fields": ["path.item_id"]}
    _assert_no_canary(response.text)


# --- 500 / 404 / 405 ------------------------------------------------------------------


def test_unhandled_exception_is_500_without_details(client: TestClient) -> None:
    response = client.get("/boom")
    assert response.status_code == 500
    error = _assert_error_shape(response.json(), "API_INTERNAL_ERROR")
    assert error["details"] == {}
    _assert_no_canary(response.text)
    assert "RuntimeError" not in response.text


def test_unknown_path_is_404_without_echoing_path(client: TestClient) -> None:
    response = client.get(f"/no-such-route/{CANARY_KEY}?tz={CANARY_TIMEZONE}")
    assert response.status_code == 404
    error = _assert_error_shape(response.json(), "API_NOT_FOUND")
    assert error["details"] == {}
    _assert_no_canary(response.text)


def test_wrong_method_is_405(client: TestClient) -> None:
    response = client.delete("/probe")
    assert response.status_code == 405
    error = _assert_error_shape(response.json(), "API_METHOD_NOT_ALLOWED")
    assert error["details"] == {}
    assert "POST" in response.headers["allow"]


def test_error_body_is_plain_json(client: TestClient) -> None:
    response = client.get("/no-such-route")
    json.loads(response.content.decode("utf-8"))
