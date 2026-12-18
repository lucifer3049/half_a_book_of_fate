"""T068: access log (FR-032, SC-008; SPEC-004, plan R3-04; research R-09).

Only method, route template, status, `duration_ms`, `request_id` and `error_code` are
recorded — never path parameters, query or body. An unmatched 404 logs the route as the
fixed `"<unmatched>"` and never falls back to the raw path. Every response carries a
random `X-Request-Id`.
"""

from __future__ import annotations

import json
import logging
import re

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from hbof.shared.errors import install_exception_handlers
from hbof.shared.http.access_log import (
    ACCESS_LOGGER_NAME,
    UNMATCHED_ROUTE,
    AccessLogMiddleware,
)
from hbof.shared.logging import WHITELISTED_FIELDS, JsonFormatter
from tests.unit.shared.support import CANARY_KEY, CANARY_LONGITUDE, CANARY_TIMEZONE

REQUEST_ID = re.compile(r"^[0-9a-f]{32}$")
ACCESS_FIELDS = {"request_id", "method", "route", "status", "duration_ms", "error_code"}


def _build_app() -> FastAPI:
    app = FastAPI()
    install_exception_handlers(app)

    @app.get("/api/v1/calendar/solar-terms/{year}")
    def solar_terms(year: int) -> dict[str, int]:
        return {"year": year}

    @app.post("/api/v1/calendar/birth-moment")
    def birth_moment(payload: dict[str, str]) -> dict[str, str]:
        return {"ok": "yes"}

    app.add_middleware(AccessLogMiddleware)
    return app


@pytest.fixture
def client() -> TestClient:
    return TestClient(_build_app())


def _access_records(caplog: pytest.LogCaptureFixture) -> list[logging.LogRecord]:
    return [r for r in caplog.records if r.name == ACCESS_LOGGER_NAME]


_STANDARD_RECORD_KEYS = frozenset(
    logging.LogRecord("x", logging.INFO, __file__, 1, "x", (), None).__dict__
)


def _all_log_text(records: list[logging.LogRecord]) -> str:
    """Message, args, every non-standard (extra) attribute and the JSON line."""
    formatter = JsonFormatter()
    parts: list[str] = []
    for record in records:
        extras = {
            k: v for k, v in record.__dict__.items() if k not in _STANDARD_RECORD_KEYS
        }
        parts += [
            record.getMessage(),
            repr(record.args),
            repr(extras),
            formatter.format(record),
        ]
    return "\n".join(parts)


def test_logs_only_whitelisted_fields_with_route_template(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger=ACCESS_LOGGER_NAME)
    response = client.get(
        "/api/v1/calendar/solar-terms/918273645",
        params={"tz": CANARY_TIMEZONE, "lon": CANARY_LONGITUDE},
    )
    assert response.status_code == 200
    [record] = _access_records(caplog)
    assert record.getMessage() == "http_request"
    fields = {
        key: record.__dict__[key] for key in ACCESS_FIELDS if key in record.__dict__
    }
    assert set(fields) == ACCESS_FIELDS
    assert fields["method"] == "GET"
    assert fields["route"] == "/api/v1/calendar/solar-terms/{year}"
    assert fields["status"] == 200
    assert isinstance(fields["duration_ms"], float)
    assert fields["duration_ms"] >= 0
    assert fields["error_code"] is None
    assert fields["request_id"] == response.headers["x-request-id"]
    payload = json.loads(JsonFormatter().format(record))
    assert set(payload) <= set(WHITELISTED_FIELDS)
    text = _all_log_text([record])
    assert "918273645" not in text
    assert CANARY_TIMEZONE not in text
    assert CANARY_LONGITUDE not in text


def test_body_is_never_logged(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger=ACCESS_LOGGER_NAME)
    response = client.post(
        "/api/v1/calendar/birth-moment", json={"timezone": CANARY_TIMEZONE}
    )
    assert response.status_code == 200
    [record] = _access_records(caplog)
    assert record.__dict__["route"] == "/api/v1/calendar/birth-moment"
    assert CANARY_TIMEZONE not in _all_log_text([record])


def test_unmatched_404_logs_fixed_marker_never_raw_path(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger=ACCESS_LOGGER_NAME)
    response = client.get(f"/api/v1/calendar/{CANARY_KEY}/{CANARY_TIMEZONE}")
    assert response.status_code == 404
    [record] = _access_records(caplog)
    assert UNMATCHED_ROUTE == "<unmatched>"
    assert record.__dict__["route"] == "<unmatched>"
    assert record.__dict__["status"] == 404
    assert record.__dict__["error_code"] == "API_NOT_FOUND"
    text = _all_log_text([record])
    assert CANARY_KEY not in text
    assert CANARY_TIMEZONE.split("/")[1] not in text


def test_error_code_is_logged_for_error_responses(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger=ACCESS_LOGGER_NAME)
    client.get("/api/v1/calendar/solar-terms/not-a-year")
    client.delete("/api/v1/calendar/birth-moment")
    records = _access_records(caplog)
    assert [(r.__dict__["status"], r.__dict__["error_code"]) for r in records] == [
        (400, "API_REQUEST_MALFORMED"),
        (405, "API_METHOD_NOT_ALLOWED"),
    ]
    assert records[1].__dict__["route"] == "/api/v1/calendar/birth-moment"


def test_unknown_methods_are_not_echoed(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger=ACCESS_LOGGER_NAME)
    client.request("CANARYMETHOD", "/api/v1/calendar/solar-terms/2024")
    [record] = _access_records(caplog)
    assert record.__dict__["method"] == "<other>"
    assert "CANARYMETHOD" not in _all_log_text([record])


def test_every_response_has_a_random_request_id(client: TestClient) -> None:
    ids = [
        client.get("/api/v1/calendar/solar-terms/2024").headers["x-request-id"],
        client.get("/missing").headers["x-request-id"],
        client.get("/api/v1/calendar/solar-terms/2024").headers["x-request-id"],
    ]
    assert all(REQUEST_ID.match(value) for value in ids)
    assert len(set(ids)) == 3


def test_client_supplied_request_id_is_not_echoed(client: TestClient) -> None:
    response = client.get("/missing", headers={"X-Request-Id": CANARY_KEY})
    assert response.headers["x-request-id"] != CANARY_KEY
    assert REQUEST_ID.match(response.headers["x-request-id"])
    assert len(response.headers.get_list("x-request-id")) == 1
    assert CANARY_KEY not in response.text


def test_error_body_request_id_matches_header(client: TestClient) -> None:
    response = client.get("/missing")
    assert response.json()["error"]["request_id"] == response.headers["x-request-id"]
