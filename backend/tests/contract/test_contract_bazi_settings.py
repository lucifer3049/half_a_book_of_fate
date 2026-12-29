"""T153: rule-setting contract of `POST /api/v1/bazi/chart` over HTTP.

FR-040, FR-041, FR-050; SC-008; US7 #8; research R-05; data-model §1.18.

- Values this feature does not support (Xiaoyun hidden, Liunian-only Fuyin scope, the
  branch-only Xuetang variant, the "day stem's Linguan branch" Ciguan derivation)
  answer 422 `BAZI_UNKNOWN_RULE_SETTING`: no fallback to the default, no chart.
- `calendar_settings` errors keep the 001 code and details (FR-004).
- With several bad settings the alphabetically first name is reported, whatever the
  JSON order; an unknown name takes its place by its original spelling but is masked
  as `<unknown>` and never echoed (R-05, FR-051).
- Every supported alternative answers 200 and is listed in `settings_applied`.
- The defaults and the material version written in the contract's descriptions are
  those of the code: the contract is hand-written, and the schema comparison ignores
  descriptions (T349).

Allowed values are literals copied from data-model §1.18. Input is material §18.1.
"""

from __future__ import annotations

import dataclasses
import json
import re
from collections.abc import Mapping
from typing import Any, Final

import pytest
from fastapi.testclient import TestClient

from hbof.bazi.api.schemas import BaziChartResponse
from hbof.bazi.domain.rule_version import BAZI_MATERIAL_VERSION
from hbof.bazi.domain.settings import default_bazi_settings
from hbof.calendar import CalendarService
from hbof.main import create_app
from hbof.shared.config import AppSettings, Environment
from hbof.shared.errors import ErrorResponse
from tests.contract.conftest import load_bazi_contract, validate_response_body

CHART_PATH: Final = "/api/v1/bazi/chart"
INPUT_ECHOES: Final = ("1990-05-15", "10:30", "Asia/Taipei")

# data-model §1.18: 13 switchable settings and 7 fixed ones, in enum order.
# The default is the first value, except those of `shensha_set` (OD-20) and
# `xueren_method` (OD-37).
ALLOWED_VALUES: Final[dict[str, list[str]]] = {
    "earth_growth": ["fire_earth", "water_earth"],
    "yangren_method": ["lu_next", "diwang", "yang_stem_only"],
    "hidden_stem_order": ["software", "book"],
    "shensha_self_seat": ["exclude_with_flag", "include"],
    "sanhe_shensha_basis": ["year_and_day", "year_only", "day_only"],
    "wu_wei_combination": ["earth", "fire"],
    "qiyun_conversion": ["minute", "shichen"],
    "qiyun_display": ["exact_with_virtual_age", "with_whole_year_shorthand"],
    "shensha_set": ["core", "extended"],
    "xuetang_method": ["ziping", "whole_pillar", "nayin"],
    "tongzi_sha": ["off", "on"],
    "xueren_method": ["month_branch_common", "year_branch_xingxue"],
    "tiande_zhongyue": ["swap_branch", "not_taken"],
    "xiaoyun": ["after_hour_pillar"],
    "fuyin_scope": ["natal_included"],
    "palace_month_change": ["zhongqi"],
    "tai_yuan_method": ["month_pillar"],
    "zodiac_year_boundary": ["lichun"],
    "seasonal_earth_months": ["whole_month"],
    "month_commander_method": ["xu_lewu_elapsed"],
}
DEFAULTS: Final = {
    **{name: values[0] for name, values in ALLOWED_VALUES.items()},
    "shensha_set": "extended",
    "xueren_method": "year_branch_xingxue",
}
UNKNOWN_DETAILS: Final = {
    "field": "<unknown>",
    "allowed_values": sorted(ALLOWED_VALUES),
}


def _details(name: str) -> dict[str, Any]:
    return {"field": name, "allowed_values": ALLOWED_VALUES[name]}


@pytest.fixture(scope="module")
def client(calendar_service: CalendarService) -> TestClient:
    settings = AppSettings(
        env=Environment.DEVELOPMENT,
        rate_limit_per_minute=10_000,
        rate_limit_burst=10_000,
    )
    return TestClient(create_app(settings, calendar_service=calendar_service))


def _body(**settings: Mapping[str, object]) -> dict[str, Any]:
    return {
        "calendar": "gregorian",
        "gregorian_date": {"year": 1990, "month": 5, "day": 15},
        "time": {"precision": "minute", "hour": 10, "minute": 30},
        "timezone": "Asia/Taipei",
        "gender": "male",
        **settings,
    }


def _assert_error(
    client: TestClient,
    body: Mapping[str, object],
    *,
    code: str,
    details: dict[str, Any],
    not_echoed: tuple[str, ...] = (),
) -> None:
    # Serialised here so that the JSON key order is the one written in the test.
    response = client.post(
        CHART_PATH,
        content=json.dumps(body, sort_keys=False),
        headers={"content-type": "application/json"},
    )
    assert response.status_code == 422, response.text
    parsed = validate_response_body(ErrorResponse, response.content)
    assert parsed.error.code.value == code
    document = response.json()
    assert set(document) == {"error"}, "an error never carries a chart"
    assert document["error"]["details"] == details
    for text in (*INPUT_ECHOES, *not_echoed):
        assert text not in response.text


# --- US7 #8: unsupported values -------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "value", "details"),
    [
        pytest.param("xiaoyun", "shown", _details("xiaoyun"), id="xiaoyun-shown"),
        # The only value before round 18 (python-interface §9).
        pytest.param(
            "xiaoyun", "not_shown", _details("xiaoyun"), id="xiaoyun-not-shown"
        ),
        pytest.param(
            "zodiac_year_boundary",
            "lunar_new_year",
            _details("zodiac_year_boundary"),
            id="zodiac-by-lunar-new-year",
        ),
        pytest.param(
            "seasonal_earth_months",
            "last_18_days",
            _details("seasonal_earth_months"),
            id="earth-in-the-last-18-days",
        ),
        pytest.param(
            "month_commander_method",
            "sanming",
            _details("month_commander_method"),
            id="commander-by-sanming",
        ),
        pytest.param(
            "fuyin_scope",
            "xingyun_only",
            _details("fuyin_scope"),
            id="fuyin-xingyun-only",
        ),
        pytest.param(
            "palace_month_change",
            "jie",
            _details("palace_month_change"),
            id="palace-month-by-jie",
        ),
        pytest.param(
            "tai_yuan_method",
            "days_before_birth",
            _details("tai_yuan_method"),
            id="tai-yuan-by-days",
        ),
        pytest.param(
            "xuetang_method",
            "branch_only",
            _details("xuetang_method"),
            id="xuetang-branch-only",
        ),
        # Ciguan follows `xuetang_method`; there is no Ciguan setting (§1.18).
        pytest.param(
            "xuetang_method",
            "day_stem_linguan",
            _details("xuetang_method"),
            id="ciguan-day-stem-linguan-value",
        ),
        pytest.param(
            "ciguan_method",
            "day_stem_linguan",
            UNKNOWN_DETAILS,
            id="ciguan-day-stem-linguan-setting",
        ),
        pytest.param(
            "dayun_display_steps", "8", UNKNOWN_DETAILS, id="dayun-display-steps"
        ),
        pytest.param(
            "strength_rule_version", "v2", UNKNOWN_DETAILS, id="strength-rule-version"
        ),
    ],
)
def test_unsupported_setting_is_rejected(
    client: TestClient, name: str, value: str, details: dict[str, Any]
) -> None:
    hidden = (name,) if details is UNKNOWN_DETAILS else ()
    _assert_error(
        client,
        _body(bazi_settings={name: value}),
        code="BAZI_UNKNOWN_RULE_SETTING",
        details=details,
        not_echoed=(f'"{value}"', *hidden),
    )


@pytest.mark.parametrize("name", ALLOWED_VALUES)
def test_unknown_value_of_each_setting_lists_its_allowed_values(
    client: TestClient, name: str
) -> None:
    _assert_error(
        client,
        _body(bazi_settings={name: "zz_canary_value"}),
        code="BAZI_UNKNOWN_RULE_SETTING",
        details=_details(name),
        not_echoed=("zz_canary_value",),
    )


def test_calendar_setting_error_passes_through(client: TestClient) -> None:
    """Only the UTC+8 lunar table exists (001 FR-014); the 001 error is unchanged."""
    _assert_error(
        client,
        _body(calendar_settings={"lunar_table_basis": "utc_plus_9"}),
        code="CAL_UNKNOWN_RULE_SETTING",
        details={"field": "lunar_table_basis", "allowed_values": ["utc_plus_8"]},
        not_echoed=("utc_plus_9",),
    )


# --- R-05: which error is reported ----------------------------------------------------

_BAD_VALUES: Final = {
    "yangren_method": "bad",
    "hidden_stem_order": "bad",
    "xiaoyun": "shown",
}


@pytest.mark.parametrize(
    ("bazi_settings", "details"),
    [
        pytest.param(_BAD_VALUES, _details("hidden_stem_order"), id="as-listed"),
        pytest.param(
            dict(reversed(_BAD_VALUES.items())),
            _details("hidden_stem_order"),
            id="reversed",
        ),
        pytest.param(
            {"earth_growth": "bad", "aa_canary_name": "x"},
            UNKNOWN_DETAILS,
            id="unknown-name-sorts-first",
        ),
        pytest.param(
            {"zz_canary_name": "x", "earth_growth": "bad"},
            _details("earth_growth"),
            id="unknown-name-sorts-last",
        ),
        pytest.param(
            {"earth_growth": "water_earth", "zz_canary_name": "x"},
            UNKNOWN_DETAILS,
            id="unknown-name-with-valid-setting",
        ),
    ],
)
def test_first_error_is_the_alphabetically_first_name(
    client: TestClient, bazi_settings: dict[str, object], details: dict[str, Any]
) -> None:
    _assert_error(
        client,
        _body(bazi_settings=bazi_settings),
        code="BAZI_UNKNOWN_RULE_SETTING",
        details=details,
        not_echoed=("canary_name",),
    )


def test_bazi_settings_are_checked_before_calendar_settings(client: TestClient) -> None:
    _assert_error(
        client,
        _body(
            calendar_settings={"lunar_table_basis": "utc_plus_9"},
            bazi_settings={"xiaoyun": "shown"},
        ),
        code="BAZI_UNKNOWN_RULE_SETTING",
        details=_details("xiaoyun"),
    )


# --- FR-041: supported alternatives are applied and listed ----------------------------


@pytest.mark.parametrize(
    ("name", "value"),
    [
        (name, value)
        for name, values in ALLOWED_VALUES.items()
        for value in values
        if value != DEFAULTS[name]
    ],
)
def test_supported_alternative_is_listed_as_applied(
    client: TestClient, name: str, value: str
) -> None:
    default = client.post(CHART_PATH, json=_body())
    response = client.post(CHART_PATH, json=_body(bazi_settings={name: value}))
    assert response.status_code == 200, response.text
    validate_response_body(BaziChartResponse, response.content)
    before, meta = default.json()["meta"], response.json()["meta"]
    assert before["settings_applied"] == DEFAULTS
    assert meta["settings_applied"] == {**DEFAULTS, name: value}
    assert meta["bazi_version_summary_code"] != before["bazi_version_summary_code"]


# --- FR-040, FR-041: values written in the contract's descriptions -------------------


def test_contract_descriptions_state_the_defaults_of_the_code() -> None:
    schemas = load_bazi_contract()["components"]["schemas"]
    stated = {
        name: re.findall(r"預設 `([^`]+)`", schema["description"])
        for name, schema in schemas["BaziRuleSettingsInput"]["properties"].items()
    }
    defaults = dataclasses.asdict(default_bazi_settings())
    assert stated == {name: [value.value] for name, value in defaults.items()}


def test_contract_description_states_the_material_version_of_the_code() -> None:
    meta = load_bazi_contract()["components"]["schemas"]["BaziMeta"]
    description = meta["properties"]["material_version"]["description"]
    assert re.findall(r"目前 (\d+\.\d+\.\d+)", description) == [BAZI_MATERIAL_VERSION]
