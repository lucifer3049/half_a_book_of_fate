"""T082b: error code → trigger → HTTP status matrix (SC-007, FR-031, FR-036) — skeleton.

Every row is triggered over HTTP against the real app (`create_app()`) and checked with
the same assertions: the status of the contract `ErrorCode` table, a body that is
exactly the contract `ErrorResponse` (validated with the T011 tooling and against the
contract schemas), `details` restricted to whitelisted fields, `request_id` equal to the
`X-Request-Id` header, and no partial result next to the error.

Phase 2F lists the 8 `API_*` codes only. The calendar endpoints arrive with T101, so
`API_REQUEST_MALFORMED` and `API_INTERNAL_ERROR` are triggered through probe routes
mounted on the app instance inside this test; T158 switches them to the real endpoints
and adds the `CAL_*` rows (no skip/xfail placeholders here).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, ConfigDict

from hbof.shared.config import AppSettings, Environment
from hbof.shared.errors import ErrorResponse

ALLOWED_ORIGIN = "https://app.example.com"
PROBE_PATH = "/api/v1/calendar/_probe"
CRASH_PATH = "/api/v1/calendar/_crash"


class _ProbeBody(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    year: int


def _app(*, production: bool = False, ready: bool = True) -> FastAPI:
    from hbof.main import create_app

    settings = AppSettings(
        env=Environment.PRODUCTION if production else Environment.DEVELOPMENT,
        cors_allowed_origins=(ALLOWED_ORIGIN,),
    )
    app = create_app(settings)
    if ready:
        app.state.ready = True

    @app.post(PROBE_PATH)
    def probe(body: _ProbeBody) -> dict[str, int]:
        return {"year": body.year}

    @app.post(CRASH_PATH)
    def crash() -> dict[str, int]:
        raise RuntimeError("unexpected failure injected by the test")

    return app


@dataclass(frozen=True)
class Row:
    code: str
    status: int
    trigger: Callable[[], Any]


def _malformed() -> Any:
    return TestClient(_app()).post(PROBE_PATH, json={"year": "not-a-number"})


def _payload_too_large() -> Any:
    return TestClient(_app()).post(
        "/api/v1/calendar/birth-moment",
        content=b"{" + b" " * (4 * 1024) + b"}",
        headers={"content-type": "application/json"},
    )


def _origin_not_allowed() -> Any:
    return TestClient(_app()).get(
        "/healthz", headers={"Origin": "https://evil.example.net"}
    )


def _https_required() -> Any:
    return TestClient(_app(production=True)).get("/no-such-route")


def _not_found() -> Any:
    return TestClient(_app()).get("/no-such-route")


def _method_not_allowed() -> Any:
    return TestClient(_app()).delete("/healthz")


def _internal_error() -> Any:
    return TestClient(_app()).post(CRASH_PATH)


def _service_unavailable() -> Any:
    return TestClient(_app(ready=False)).get("/healthz")


MATRIX = (
    Row("API_REQUEST_MALFORMED", 400, _malformed),
    Row("API_PAYLOAD_TOO_LARGE", 413, _payload_too_large),
    Row("API_ORIGIN_NOT_ALLOWED", 403, _origin_not_allowed),
    Row("API_HTTPS_REQUIRED", 403, _https_required),
    Row("API_NOT_FOUND", 404, _not_found),
    Row("API_METHOD_NOT_ALLOWED", 405, _method_not_allowed),
    Row("API_INTERNAL_ERROR", 500, _internal_error),
    Row("API_SERVICE_UNAVAILABLE", 503, _service_unavailable),
)


def test_matrix_covers_every_api_code(openapi_contract: dict[str, Any]) -> None:
    enum = openapi_contract["components"]["schemas"]["ErrorCode"]["enum"]
    api_codes = sorted(code for code in enum if code.startswith("API_"))
    assert sorted(row.code for row in MATRIX) == api_codes


@pytest.mark.parametrize("row", MATRIX, ids=lambda row: row.code)
def test_error_code_matrix(
    row: Row,
    openapi_contract: dict[str, Any],
    response_validator: Callable[[type[Any], str | bytes], Any],
) -> None:
    response = row.trigger()
    assert response.status_code == row.status
    assert response.headers["content-type"].startswith("application/json")

    schemas = openapi_contract["components"]["schemas"]
    body = response.json()
    # Exactly the contract ErrorResponse: one `error` object, no partial result.
    assert set(body) == set(schemas["ErrorResponse"]["required"]) == {"error"}
    error = body["error"]
    assert set(error) == set(schemas["ErrorBody"]["properties"])
    assert set(schemas["ErrorBody"]["required"]) <= set(error)
    assert error["code"] == row.code
    assert error["code"] in schemas["ErrorCode"]["enum"]
    assert set(error["details"]) <= set(schemas["ErrorDetails"]["properties"])
    assert error["request_id"] == response.headers["x-request-id"]
    validated = response_validator(ErrorResponse, response.content)
    assert validated.error.code.value == row.code
