"""Feature 002 T025. Site completeness, module schemas and error ownership."""

from typing import Any

from fastapi.testclient import TestClient

from hbof.calendar import CalendarService
from hbof.main import create_app
from hbof.shared.config import AppSettings, Environment
from tests.contract.conftest import (
    diff_module,
    diff_openapi,
    load_bazi_contract,
    load_contract,
)

SETTINGS = AppSettings(env=Environment.TEST)
CHART = "/api/v1/bazi/chart"


def test_site_openapi(
    calendar_service: CalendarService, site_contract: dict[str, Any]
) -> None:
    actual = create_app(SETTINGS, calendar_service=calendar_service).openapi()
    assert diff_openapi(site_contract, actual) == []
    assert diff_module(load_bazi_contract(), actual) == []


def test_calendar_module(calendar_service: CalendarService) -> None:
    calendar = load_contract()
    assert "/healthz" in calendar["paths"]
    assert sum(p.startswith("/api/v1/calendar/") for p in calendar["paths"]) == 5
    actual = create_app(SETTINGS, calendar_service=calendar_service).openapi()
    assert diff_module(calendar, actual) == []


def test_bazi_module_in_site_contract(site_contract: dict[str, Any]) -> None:
    bazi = load_bazi_contract()
    assert set(bazi["paths"]) == {CHART}
    assert diff_module(bazi, site_contract) == []
    responses = site_contract["paths"][CHART]["post"]["responses"]
    assert responses["429"]["x-error-codes"] == ["BAZI_RATE_LIMITED"]


def test_module_diff_detects_swapped_request_and_response_schemas() -> None:
    bazi = load_bazi_contract()
    operation = bazi["paths"][CHART]["post"]
    request = operation["requestBody"]["content"]["application/json"]
    response = operation["responses"]["200"]["content"]["application/json"]
    request["schema"], response["schema"] = response["schema"], request["schema"]
    differences = diff_module(load_bazi_contract(), bazi)
    assert any("requestBody" in item for item in differences)
    assert any("responses/200" in item for item in differences)


def test_error_codes_belong_to_endpoint(calendar_service: CalendarService) -> None:
    settings = AppSettings(
        env=Environment.TEST, rate_limit_burst=1, rate_limit_per_minute=1
    )
    client = TestClient(create_app(settings, calendar_service=calendar_service))
    malformed = TestClient(create_app(SETTINGS, calendar_service=calendar_service))
    first = client.get("/api/v1/calendar/solar-terms/invalid")
    assert first.json()["error"]["code"] == "API_REQUEST_MALFORMED"
    for path, methods in load_contract()["paths"].items():
        if path == "/healthz":
            continue
        for method in methods:
            invalid = path.format(year="invalid", lunar_year="invalid")
            error = malformed.request(method, invalid)
            assert error.status_code in {400, 422}
            assert not error.json()["error"]["code"].startswith("BAZI_")
            url = path.format(year=2024, lunar_year=2024)
            response = client.request(method, url)
            assert response.status_code == 429
            assert response.json()["error"]["code"] == "CAL_RATE_LIMITED"
    client.post(CHART, json={})
    limited = client.post(CHART, json={})
    assert limited.status_code == 429
    assert limited.json()["error"]["code"] == "BAZI_RATE_LIMITED"
