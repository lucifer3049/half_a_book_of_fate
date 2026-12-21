"""T098: HTTP adds nothing to the BaZi service result (FR-053, FR-054; SC-012).

python-interface §5: for the same synthetic input, the body of
`POST /api/v1/bazi/chart` equals, byte for byte, `serialize_bazi_chart_result` of
`BaziService.chart()` (the API layer's own serializer). The request goes through the
same `BaziChartRequest.to_domain()` conversion as the router, and the service is built
on the same shared `CalendarService`. Partial and candidate charts are added after US5
(T139).
"""

from __future__ import annotations

import copy
import json
from typing import Any

import pytest
from fastapi.testclient import TestClient

from hbof.bazi.api.schemas import BaziChartRequest, serialize_bazi_chart_result
from hbof.bazi.application.service import build_bazi_service
from hbof.calendar import CalendarService
from hbof.main import create_app
from hbof.shared.config import AppSettings, Environment

CHART_PATH = "/api/v1/bazi/chart"
SETTINGS = AppSettings(
    env=Environment.DEVELOPMENT, rate_limit_per_minute=10_000, rate_limit_burst=10_000
)

BODIES: dict[str, dict[str, Any]] = {
    # Material §18.1, default settings.
    "demo-default": {
        "calendar": "gregorian",
        "gregorian_date": {"year": 1990, "month": 5, "day": 15},
        "time": {"precision": "minute", "hour": 10, "minute": 30},
        "timezone": "Asia/Taipei",
        "gender": "female",
    },
    # Synthetic: lunar input, calendar and BaZi settings that change the result.
    "lunar-with-settings": {
        "calendar": "lunar",
        "lunar_date": {"year": 2025, "month": 6, "is_leap_month": True, "day": 8},
        "time": {"precision": "minute", "hour": 23, "minute": 40},
        "timezone": "Asia/Taipei",
        "longitude": 120.2,
        "calendar_settings": {"true_solar_time": "on", "late_zi_day": "no_advance"},
        "gender": "male",
        "bazi_settings": {
            "shensha_set": "extended",
            "tongzi_sha": "on",
            "hidden_stem_order": "book",
            "qiyun_conversion": "shichen",
            "yangren_method": "yang_stem_only",
        },
    },
}


@pytest.mark.parametrize("name", BODIES)
def test_http_body_equals_serialized_service_result(
    calendar_service: CalendarService, name: str
) -> None:
    body = copy.deepcopy(BODIES[name])
    response = TestClient(create_app(SETTINGS, calendar_service=calendar_service)).post(
        CHART_PATH, json=body
    )
    assert response.status_code == 200, response.text
    service = build_bazi_service(calendar_service)
    expected = serialize_bazi_chart_result(
        service.chart(
            BaziChartRequest.model_validate_json(json.dumps(body)).to_domain()
        )
    )
    assert response.content == expected
