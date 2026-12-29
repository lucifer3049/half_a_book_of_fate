"""T097: `POST /api/v1/bazi/chart` full-chart contract (US1 #1; FR-001, FR-002).

FR-053, FR-054; research R-01, R-02; Edge Cases「農曆輸入」「真太陽時校正」.

- §18.1 (1990-05-15 10:30 Asia/Taipei, male) answers 200; the body validates strictly
  against the 002 response schema (`BaziChartResponse`, the Pydantic model that the
  site-contract test T025 keeps identical to `contracts/openapi.json`), with
  `result_kind = chart`, `candidates = null` and a non-null `chart`.
- The embedded `calendar` section equals, field by field, the body of 001
  `POST /api/v1/calendar/birth-moment` for the same input (research R-02). The 001
  input fields pass through unchanged: lunar input (leap month), true solar time with
  a longitude, the repeated-minute `occurrence` choice and explicit calendar settings.
- Grade B, C and D inputs answer 200 under the same checks (T143; US5). What a partial
  or candidate chart holds is checked in `test_contract_bazi_partial.py`.

All inputs are synthetic (constitution VII).
"""

from __future__ import annotations

import copy
from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient

from hbof.bazi.api.schemas import BaziChartResponse
from hbof.calendar import CalendarService
from hbof.main import create_app
from hbof.shared.config import AppSettings, Environment

Validator = Callable[[type[Any], str | bytes], Any]

CHART_PATH = "/api/v1/bazi/chart"
BIRTH_MOMENT_PATH = "/api/v1/calendar/birth-moment"
SETTINGS = AppSettings(
    env=Environment.DEVELOPMENT, rate_limit_per_minute=10_000, rate_limit_burst=10_000
)

# Material §18.1 / spec US1 #1.
DEMO_MOMENT: dict[str, Any] = {
    "calendar": "gregorian",
    "gregorian_date": {"year": 1990, "month": 5, "day": 15},
    "time": {"precision": "minute", "hour": 10, "minute": 30},
    "timezone": "Asia/Taipei",
}

# 001 input fields passed through (birth-moment body, calendar settings in `settings`).
PASS_THROUGH: dict[str, dict[str, Any]] = {
    "lunar-leap-month": {
        "calendar": "lunar",
        "lunar_date": {"year": 2025, "month": 6, "is_leap_month": True, "day": 8},
        "time": {"precision": "minute", "hour": 12, "minute": 0},
        "timezone": "Asia/Taipei",
    },
    "true-solar-time": {
        "calendar": "gregorian",
        "gregorian_date": {"year": 2024, "month": 2, "day": 10},
        "time": {"precision": "minute", "hour": 0, "minute": 10},
        "timezone": "Asia/Taipei",
        "longitude": 118.0,
        "settings": {"true_solar_time": "on", "late_zi_day": "no_advance"},
    },
    "repeated-minute-second": {
        "calendar": "gregorian",
        "gregorian_date": {"year": 2024, "month": 11, "day": 3},
        "time": {"precision": "minute", "hour": 1, "minute": 30},
        "timezone": "America/New_York",
        "occurrence": "second",
    },
    "longitude-and-lunar-year-boundary": {
        "calendar": "gregorian",
        "gregorian_date": {"year": 2024, "month": 2, "day": 9},
        "time": {"precision": "minute", "hour": 23, "minute": 30},
        "timezone": "Asia/Taipei",
        "longitude": 121.5,
        "settings": {
            "year_boundary": "lunar_new_year",
            "late_zi_day": "advance",
            "late_zi_hour_stem_basis": "original_day",
        },
    },
}

# Grades B, C, D: windows without a jie, so one chart each.
WINDOW_GRADES: dict[str, dict[str, Any]] = {
    "grade-b-shichen": {
        **DEMO_MOMENT,
        "time": {"precision": "shichen", "branch": 5},
    },
    "grade-c-unknown-time": {**DEMO_MOMENT, "time": {"precision": "unknown"}},
    "grade-d-lunar-unknown-time": {
        "calendar": "lunar",
        "lunar_date": {"year": 2025, "month": 6, "is_leap_month": True, "day": 8},
        "time": {"precision": "unknown"},
        "timezone": "Asia/Taipei",
    },
}


@pytest.fixture
def client(calendar_service: CalendarService) -> TestClient:
    return TestClient(create_app(SETTINGS, calendar_service=calendar_service))


def _bazi_body(moment: dict[str, Any], gender: str = "male") -> dict[str, Any]:
    body = copy.deepcopy(moment)
    settings = body.pop("settings", None)
    if settings is not None:
        body["calendar_settings"] = settings
    body["gender"] = gender
    return body


def test_demo_chart_is_200_and_matches_the_contract(
    client: TestClient, response_validator: Validator
) -> None:
    response = client.post(CHART_PATH, json=_bazi_body(DEMO_MOMENT))
    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == "application/json"
    assert response.headers["cache-control"] == "no-store"
    parsed = response_validator(BaziChartResponse, response.content)
    assert parsed.result_kind == "chart"
    assert parsed.candidates is None
    assert parsed.chart is not None
    body = response.json()
    assert body["candidates"] is None
    chart = body["chart"]
    assert chart["data_quality_grade"] == "A"
    assert chart["is_partial"] is False
    assert chart["undetermined_fields"] == []
    # US1 #1：四柱庚午、辛巳、庚辰、辛巳（甲子序號 6、17、16、17）。
    assert [
        chart["pillars"][p]["ganzhi"]["index"] for p in ("year", "month", "day", "hour")
    ] == [6, 17, 16, 17]
    # T290 (US1 #1): 自坐（沐浴、死、養、死）與柱空亡（戌亥、申酉、申酉、申酉）。
    assert [
        chart["pillars"][p]["own_growth_stage"]
        for p in ("year", "month", "day", "hour")
    ] == ["muyu", "si", "yang", "si"]
    assert [
        chart["pillars"][p]["pillar_void"] for p in ("year", "month", "day", "hour")
    ] == [
        {"xun_head_index": 0, "void_branches": [10, 11]},
        {"xun_head_index": 10, "void_branches": [8, 9]},
        {"xun_head_index": 10, "void_branches": [8, 9]},
        {"xun_head_index": 10, "void_branches": [8, 9]},
    ]
    assert chart["day_master"]["stem"] == 6
    # T315 (US2 #3): 食神、偏財沒有出現，所以不算藏而不透（FR-014）。
    assert [
        item["ten_god"]
        for item in chart["ten_god_counts"]["items"]
        if item["is_hidden_only"]
    ] == ["shangguan", "zhengcai", "qisha", "zhengguan", "pianyin", "zhengyin"]
    # US6 #1：七殺格。
    assert chart["geju"]["month_order"]["names"] == ["qisha_ge"]
    assert len(chart["dayun"]["steps"]) == 10
    assert chart["liunian"]
    assert body["meta"]["bazi_rule_version"] == "1.5.0"
    assert body["meta"]["material_version"] == "2.10.1"
    assert body["meta"]["settings_applied"]["shensha_set"] == "extended"
    assert body["meta"]["notice_codes"] == ["TRADITIONAL_CULTURE_REFERENCE"]


def test_auxiliary_pillars_match_the_contract(
    client: TestClient, response_validator: Validator
) -> None:
    """FR-070, FR-071; material §19.0 P1 (1988-04-25 06:30, after 穀雨)."""
    moment = {
        **DEMO_MOMENT,
        "gregorian_date": {"year": 1988, "month": 4, "day": 25},
        "time": {"precision": "minute", "hour": 6, "minute": 30},
    }
    response = client.post(CHART_PATH, json=_bazi_body(moment))
    assert response.status_code == 200, response.text
    response_validator(BaziChartResponse, response.content)
    body = response.json()
    # New fields come last (FR-072).
    assert list(body)[-1] == "true_solar_time_comparison"
    assert body["true_solar_time_comparison"] is None
    auxiliary = body["chart"]["auxiliary_pillars"]
    assert auxiliary["tai_yuan"] == {
        "ganzhi": {"stem": 3, "branch": 7, "index": 43},  # 丁未
        "nayin": {"code": "tian_he_shui", "element": 4},
        "rule_code": "TAI_YUAN_MONTH_STEM1_BRANCH3",
    }
    assert auxiliary["tai_xi"] == {
        "ganzhi": {"stem": 1, "branch": 3, "index": 51},  # 乙卯
        "nayin": {"code": "da_xi_shui", "element": 4},
        "rule_code": "TAI_XI_DAY_COMBINATION",
    }
    assert auxiliary["palace_candidates"] is None
    palaces = auxiliary["palaces"]
    xin_you = {
        "ganzhi": {"stem": 7, "branch": 9, "index": 57},
        "nayin": {"code": "shi_liu_mu", "element": 0},
    }
    assert palaces["ming_gong"] == {**xin_you, "rule_code": "MING_GONG_ZHONGQI"}
    assert palaces["shen_gong"] == {
        "modern": {**xin_you, "rule_code": "SHEN_GONG_MODERN_ZHONGQI"},
        "classical": {
            "ganzhi": {"stem": 1, "branch": 3, "index": 51},
            "nayin": {"code": "da_xi_shui", "element": 4},
            "rule_code": "SHEN_GONG_CLASSICAL_OPPOSITE",
        },
    }
    basis = palaces["basis"]
    distance = basis.pop("zhongqi_distance_minutes")
    assert distance > 4 * 24 * 60  # 穀雨 is on 20 April
    assert basis.pop("zhongqi")["code"] == "guyu"
    assert basis == {
        "palace_month_branch": 5,
        "is_after_zhongqi": True,
        "is_near_zhongqi": False,
        "year_stem": 4,
        "hour_branch": 3,
    }
    applied = body["meta"]["settings_applied"]
    assert applied["palace_month_change"] == "zhongqi"
    assert applied["tai_yuan_method"] == "month_pillar"


def test_content_of_round_18_matches_the_contract(
    client: TestClient, response_validator: Validator
) -> None:
    """FR-079 to FR-082; material §19.0.1 Q1 (1988-04-25 06:00, 清明 at 21:39)."""
    moment = {
        **DEMO_MOMENT,
        "gregorian_date": {"year": 1988, "month": 4, "day": 25},
        "time": {"precision": "minute", "hour": 6, "minute": 0},
    }
    response = client.post(CHART_PATH, json=_bazi_body(moment))
    assert response.status_code == 200, response.text
    response_validator(BaziChartResponse, response.content)
    body = response.json()
    chart = body["chart"]
    assert chart["zodiac_branch"] == 4
    assert chart["sun_signs"] == [1]
    assert chart["seasonal_states"] == {
        "month_element": 2,
        "states": ["qiu", "xiu", "wang", "xiang", "si"],
        "rule_code": "SEASONAL_STATES_MONTH_BRANCH",
    }
    commander = chart["month_commander"]
    jie = commander.pop("jie")
    assert (jie["code"], jie["instant_utc"]) == ("qingming", "1988-04-04T13:39:00Z")
    assert commander == {
        "segments": [
            {"stems": [1], "days": 9},
            {"stems": [9], "days": 3},
            {"stems": [4], "days": 18},
        ],
        "current": [2],
        "elapsed_days": 20,
        "rule_code": "MONTH_COMMANDER_XU_LEWU",
    }
    assert chart["xiaoyun"] == [
        {
            "year": 1988 + index,
            "virtual_age": 1 + index,
            "ganzhi": {"stem": stem, "branch": branch, "index": 16 + index},
            "stem_ten_god": ten_god,
        }
        for index, (stem, branch, ten_god) in enumerate(
            (
                (6, 4, "bijian"),  # 庚辰
                (7, 5, "jiecai"),  # 辛巳
                (8, 6, "shishen"),  # 壬午
                (9, 7, "shangguan"),  # 癸未
            )
        )
    ]
    assert {
        position: pillar["own_growth_stage"]
        for position, pillar in chart["pillars"].items()
    } == {"year": "guandai", "month": "guandai", "day": "shuai", "hour": "bing"}
    applied = body["meta"]["settings_applied"]
    assert applied["xiaoyun"] == "after_hour_pillar"
    assert applied["zodiac_year_boundary"] == "lichun"
    assert applied["seasonal_earth_months"] == "whole_month"
    assert applied["month_commander_method"] == "xu_lewu_elapsed"


@pytest.mark.parametrize(
    "moment",
    [DEMO_MOMENT, *PASS_THROUGH.values(), *WINDOW_GRADES.values()],
    ids=["demo", *PASS_THROUGH, *WINDOW_GRADES],
)
def test_calendar_section_equals_birth_moment(
    client: TestClient, response_validator: Validator, moment: dict[str, Any]
) -> None:
    calendar = client.post(BIRTH_MOMENT_PATH, json=moment)
    assert calendar.status_code == 200, calendar.text
    response = client.post(CHART_PATH, json=_bazi_body(moment))
    assert response.status_code == 200, response.text
    response_validator(BaziChartResponse, response.content)
    body = response.json()
    assert body["calendar"] == calendar.json()
    assert body["meta"]["calendar_rule"] == calendar.json()["rule"]
    assert body["result_kind"] == "chart"
    assert body["chart"]["data_quality_grade"] == calendar.json()["data_quality_grade"]


def test_pass_through_fields_reach_the_calendar(client: TestClient) -> None:
    """Each 001 field is visible in the embedded calendar result."""
    lunar = client.post(CHART_PATH, json=_bazi_body(PASS_THROUGH["lunar-leap-month"]))
    assert lunar.json()["calendar"]["input_calendar"] == "lunar"
    assert lunar.json()["calendar"]["original_lunar_input"]["is_leap_month"] is True
    solar = client.post(CHART_PATH, json=_bazi_body(PASS_THROUGH["true-solar-time"]))
    calendar = solar.json()["calendar"]
    assert calendar["true_solar_time"]["applied"] is True
    assert calendar["settings_applied"]["true_solar_time"] == "on"
    assert calendar["settings_applied"]["late_zi_day"] == "no_advance"
    repeated = client.post(
        CHART_PATH, json=_bazi_body(PASS_THROUGH["repeated-minute-second"])
    )
    assert (
        repeated.json()["calendar"]["moment"]["instant_utc"] == "2024-11-03T06:30:00Z"
    )
    boundary = client.post(
        CHART_PATH, json=_bazi_body(PASS_THROUGH["longitude-and-lunar-year-boundary"])
    )
    applied = boundary.json()["calendar"]["settings_applied"]
    assert applied["year_boundary"] == "lunar_new_year"
    assert applied["late_zi_hour_stem_basis"] == "original_day"
