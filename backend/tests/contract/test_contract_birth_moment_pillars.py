"""T108: `POST /api/v1/calendar/birth-moment` pillars and rule settings (US2).

FR-015, FR-018, FR-019, FR-027, FR-031, FR-032, FR-036; data-model §1.3, §2.8, §2.14;
research R-09, R-10, R-17 (tooling T011).

- A grade-A response carries `ShichenResult`, the four pillars,
  `year_pillar_by_boundary`, both lunar dates, `settings_applied` and `rule`, and
  validates strictly against `CalendarResult`.
- An unknown `settings` field or value is 422 `CAL_UNKNOWN_RULE_SETTING` (never 400):
  `details.field == "<unknown>"` for an unknown field name (its name is never echoed),
  the known field's name and its allowed values for a bad value (research R-10).

The generated OpenAPI document is compared with the contract (restricted to the
implemented operations) by `test_contract_solar_terms.py`; `CalendarResult` is already
in that scope through this operation.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Final

import pytest
from fastapi.testclient import TestClient

from hbof.calendar import CalendarService
from hbof.calendar.api.schemas import CalendarResult
from hbof.main import create_app
from hbof.shared.config import AppSettings, Environment
from hbof.shared.errors import ErrorResponse

Validator = Callable[[type[Any], str | bytes], Any]

PATH: Final = "/api/v1/calendar/birth-moment"
SETTINGS: Final = AppSettings(
    env=Environment.DEVELOPMENT, rate_limit_per_minute=10_000, rate_limit_burst=10_000
)
#: §19 case 3 (2024-02-10 23:30 Asia/Taipei): 甲辰 丙寅 乙巳 丙子 with the defaults.
LATE_ZI: Final[dict[str, Any]] = {
    "calendar": "gregorian",
    "gregorian_date": {"year": 2024, "month": 2, "day": 10},
    "time": {"precision": "minute", "hour": 23, "minute": 30},
    "timezone": "Asia/Taipei",
}
SETTING_NAMES: Final = [
    "year_boundary",
    "late_zi_day",
    "late_zi_hour_stem_basis",
    "true_solar_time",
    "lunar_table_basis",
]


@pytest.fixture
def client(calendar_service: CalendarService) -> TestClient:
    return TestClient(create_app(SETTINGS, calendar_service=calendar_service))


def _gz(stem: int, branch: int, index: int) -> dict[str, int]:
    return {"stem": stem, "branch": branch, "index": index}


def test_pillars_shichen_and_settings_in_the_response(
    client: TestClient, response_validator: Validator
) -> None:
    response = client.post(PATH, json=LATE_ZI)
    assert response.status_code == 200
    response_validator(CalendarResult, response.content)
    body = response.json()
    assert body["shichen"] == {
        "code": "late_zi",
        "branch": 0,
        "zi_part": "late",
        "judgment_basis": "local_standard",
        "judgment_local": "2024-02-10T23:30:00",
        "judgment_date": "2024-02-10",
        "late_zi_advanced": True,
        "effective_date": "2024-02-11",
        "hour_stem_basis_day": "2024-02-11",
    }
    assert body["year_pillar"] == _gz(0, 4, 40)  # 甲辰
    assert body["month_pillar"] == _gz(2, 2, 2)  # 丙寅
    assert body["day_pillar"] == _gz(1, 5, 41)  # 乙巳
    assert body["hour_pillar"] == _gz(2, 0, 12)  # 丙子
    assert body["year_pillar_by_boundary"] == {
        "lichun": _gz(0, 4, 40),
        "lunar_new_year": _gz(0, 4, 40),
    }
    assert body["judgment_date"] == "2024-02-10"
    assert body["effective_date"] == "2024-02-11"
    assert body["lunar_date_original"] == {
        "lunar_year": 2024,
        "month": 1,
        "is_leap_month": False,
        "day": 1,
        "table_basis": "utc_plus_8",
        "year_ganzhi": _gz(0, 4, 40),
    }
    assert body["lunar_date_effective"]["day"] == 2
    assert body["evidence"]["late_zi_advanced"] is True
    assert body["settings_applied"] == {
        "year_boundary": "lichun",
        "late_zi_day": "advance",
        "late_zi_hour_stem_basis": "follow_day_pillar",
        "true_solar_time": "off",
        "lunar_table_basis": "utc_plus_8",
    }
    assert (
        body["rule"]["version_summary_code"]
        == "1.0.1|YB:LICHUN|LZ:ADVANCE|LZS:FOLLOW_DAY_PILLAR|TST:OFF|LT:UTC8"
    )


def test_explicit_settings_change_pillars_and_are_listed(
    client: TestClient, response_validator: Validator
) -> None:
    settings = {
        "year_boundary": "lunar_new_year",
        "late_zi_day": "no_advance",
        "late_zi_hour_stem_basis": "next_day",
        "true_solar_time": None,
        "lunar_table_basis": "utc_plus_8",
    }
    response = client.post(PATH, json={**LATE_ZI, "settings": settings})
    assert response.status_code == 200
    response_validator(CalendarResult, response.content)
    body = response.json()
    assert body["day_pillar"] == _gz(0, 4, 40)  # 甲辰 (US2 #3)
    assert body["hour_pillar"] == _gz(2, 0, 12)  # 丙子 (US2 #3, next_day)
    assert body["shichen"]["late_zi_advanced"] is False
    assert body["shichen"]["hour_stem_basis_day"] == "2024-02-11"
    assert body["settings_applied"] == {
        "year_boundary": "lunar_new_year",
        "late_zi_day": "no_advance",
        "late_zi_hour_stem_basis": "next_day",
        "true_solar_time": "off",
        "lunar_table_basis": "utc_plus_8",
    }
    assert (
        body["rule"]["version_summary_code"]
        == "1.0.1|YB:LUNAR_NEW_YEAR|LZ:NO_ADVANCE|LZS:NEXT_DAY|TST:OFF|LT:UTC8"
    )


@pytest.mark.parametrize(
    "settings",
    [
        {"unknown_setting": "x"},
        {"year_boundary": "lichun", "Year_Boundary": "lichun"},
        {"late_zi": "advance"},
        {"<unknown>": "advance"},
    ],
    ids=["unknown", "case-variant", "near-miss", "literal-placeholder"],
)
def test_unknown_setting_field_is_422_without_echo(
    client: TestClient, response_validator: Validator, settings: dict[str, str]
) -> None:
    response = client.post(PATH, json={**LATE_ZI, "settings": settings})
    assert response.status_code == 422
    parsed = response_validator(ErrorResponse, response.content)
    assert parsed.error.code.value == "CAL_UNKNOWN_RULE_SETTING"
    assert set(response.json()) == {"error"}
    assert response.json()["error"]["details"] == {
        "field": "<unknown>",
        "allowed_values": SETTING_NAMES,
    }


@pytest.mark.parametrize(
    ("field", "value", "allowed"),
    [
        ("year_boundary", "spring_festival", ["lichun", "lunar_new_year"]),
        ("late_zi_day", "ADVANCE", ["advance", "no_advance"]),
        (
            "late_zi_hour_stem_basis",
            "previous_day",
            ["follow_day_pillar", "next_day", "original_day"],
        ),
        ("true_solar_time", "auto", ["off", "on"]),
        ("lunar_table_basis", "utc_plus_9", ["utc_plus_8"]),
        ("lunar_table_basis", "", ["utc_plus_8"]),
    ],
)
def test_bad_setting_value_is_422_with_the_known_field(
    client: TestClient,
    response_validator: Validator,
    field: str,
    value: str,
    allowed: list[str],
) -> None:
    response = client.post(PATH, json={**LATE_ZI, "settings": {field: value}})
    assert response.status_code == 422
    parsed = response_validator(ErrorResponse, response.content)
    assert parsed.error.code.value == "CAL_UNKNOWN_RULE_SETTING"
    details = response.json()["error"]["details"]
    assert details == {"field": field, "allowed_values": allowed}
    if value:
        assert value not in response.text


@pytest.mark.parametrize(
    "settings",
    [{"late_zi_day": 1}, {"year_boundary": True}, {"late_zi_day": ["advance"]}],
    ids=["int", "bool", "list"],
)
def test_wrongly_typed_known_setting_is_400(
    client: TestClient, response_validator: Validator, settings: dict[str, Any]
) -> None:
    response = client.post(PATH, json={**LATE_ZI, "settings": settings})
    assert response.status_code == 400
    parsed = response_validator(ErrorResponse, response.content)
    assert parsed.error.code.value == "API_REQUEST_MALFORMED"
