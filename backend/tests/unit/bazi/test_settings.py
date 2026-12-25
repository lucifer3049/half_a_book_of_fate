"""BaZi rule settings, defaults, gender & validation precedence (tasks T036).

FR-040, FR-041, FR-050; US7 #8; research R-05; data-model §1.18, §1.19, §6.
"""

from __future__ import annotations

import dataclasses
from typing import Any

import pytest

from hbof.bazi.application.service import build_bazi_service
from hbof.bazi.domain.codes import Gender
from hbof.bazi.domain.errors import BaziError, BaziErrorCode
from hbof.bazi.domain.models import BaziChartInput, BaziRuleSettings
from hbof.bazi.domain.settings import (
    DEFAULT_CALENDAR_SETTINGS_FOR_BAZI,
    default_bazi_settings,
    fill_calendar_defaults,
    resolve_bazi_settings,
    validate_gender,
)
from hbof.calendar import (
    BirthMomentInput,
    CalendarError,
    CalendarErrorCode,
    CalendarRuleSettingsInput,
    CalendarService,
    GregorianDateParts,
    MinuteTime,
)

# FR-040 literal defaults (13 switchable + 7 fixed = 20 keys).
FR040_DEFAULTS: dict[str, str] = {
    "earth_growth": "fire_earth",
    "yangren_method": "lu_next",
    "hidden_stem_order": "software",
    "shensha_self_seat": "exclude_with_flag",
    "sanhe_shensha_basis": "year_and_day",
    "wu_wei_combination": "earth",
    "qiyun_conversion": "minute",
    "qiyun_display": "exact_with_virtual_age",
    "shensha_set": "core",
    "xuetang_method": "ziping",
    "tongzi_sha": "off",
    "xueren_method": "month_branch_common",
    "tiande_zhongyue": "swap_branch",
    "xiaoyun": "after_hour_pillar",
    "fuyin_scope": "natal_included",
    "palace_month_change": "zhongqi",
    "tai_yuan_method": "month_pillar",
    "zodiac_year_boundary": "lichun",
    "seasonal_earth_months": "whole_month",
    "month_commander_method": "xu_lewu_elapsed",
}

EXPECTED_ALLOWED_NAMES = tuple(sorted(FR040_DEFAULTS))

FR003_CALENDAR_DEFAULTS: dict[str, str] = {
    "year_boundary": "lichun",
    "late_zi_day": "advance",
    "late_zi_hour_stem_basis": "follow_day_pillar",
    "true_solar_time": "off",
    "lunar_table_basis": "utc_plus_8",
}

CANARY_KEY = "zz_canary_setting_9f1e"


# --- 20 settings & defaults ----------------------------------------------------------


def test_default_settings_has_exact_twenty_fr040_values() -> None:
    defaults = default_bazi_settings()
    assert isinstance(defaults, BaziRuleSettings)
    fields = dataclasses.fields(defaults)
    assert len(fields) == 20
    as_dict = {field.name: getattr(defaults, field.name).value for field in fields}
    assert as_dict == FR040_DEFAULTS


def test_resolve_none_and_empty_and_nulls_return_complete_twenty_defaults() -> None:
    expected = default_bazi_settings()
    assert resolve_bazi_settings(None) == expected
    assert resolve_bazi_settings({}) == expected
    assert resolve_bazi_settings({"earth_growth": None, "xiaoyun": None}) == expected


def test_resolve_partial_override_keeps_other_defaults() -> None:
    resolved = resolve_bazi_settings(
        {
            "earth_growth": "water_earth",
            "shensha_set": "extended",
            "tongzi_sha": "on",
            "xiaoyun": "after_hour_pillar",
            "fuyin_scope": "natal_included",
        }
    )
    as_dict = {
        field.name: getattr(resolved, field.name).value
        for field in dataclasses.fields(resolved)
    }
    assert len(as_dict) == 20
    assert as_dict["earth_growth"] == "water_earth"
    assert as_dict["shensha_set"] == "extended"
    assert as_dict["tongzi_sha"] == "on"
    assert as_dict["xiaoyun"] == "after_hour_pillar"
    assert as_dict["fuyin_scope"] == "natal_included"
    assert as_dict["yangren_method"] == "lu_next"


# --- Calendar defaults fill-in (FR-003) ----------------------------------------------


def test_calendar_defaults_fill_when_omitted_or_none() -> None:
    assert dict(DEFAULT_CALENDAR_SETTINGS_FOR_BAZI) == FR003_CALENDAR_DEFAULTS
    assert dict(fill_calendar_defaults(None)) == FR003_CALENDAR_DEFAULTS
    assert dict(fill_calendar_defaults({})) == FR003_CALENDAR_DEFAULTS


def test_calendar_defaults_preserve_user_overrides_and_unknown_keys() -> None:
    partial_map = fill_calendar_defaults(
        {"year_boundary": "lunar_new_year", "true_solar_time": None}
    )
    assert dict(partial_map) == {
        **FR003_CALENDAR_DEFAULTS,
        "year_boundary": "lunar_new_year",
    }

    partial_dc = fill_calendar_defaults(
        CalendarRuleSettingsInput(late_zi_day="no_advance")
    )
    assert dict(partial_dc) == {
        **FR003_CALENDAR_DEFAULTS,
        "late_zi_day": "no_advance",
    }

    with_unknown = fill_calendar_defaults({CANARY_KEY: "bad"})
    assert with_unknown[CANARY_KEY] == "bad"
    assert with_unknown["year_boundary"] == "lichun"


# --- Gender validation (FR-050) ------------------------------------------------------


@pytest.mark.parametrize("raw", ["male", "female"])
def test_validate_gender_accepts_male_and_female(raw: str) -> None:
    result = validate_gender(raw)
    assert isinstance(result, Gender)
    assert result.value == raw


def test_validate_gender_none_raises_required() -> None:
    with pytest.raises(BaziError) as excinfo:
        validate_gender(None)
    assert excinfo.value.code is BaziErrorCode.GENDER_REQUIRED
    assert dict(excinfo.value.details) == {"field": "gender"}


@pytest.mark.parametrize("raw", ["", "x", "Male", "FEMALE", "other", " "])
def test_validate_gender_invalid_string_raises_invalid(raw: str) -> None:
    with pytest.raises(BaziError) as excinfo:
        validate_gender(raw)
    assert excinfo.value.code is BaziErrorCode.GENDER_INVALID
    assert dict(excinfo.value.details) == {
        "field": "gender",
        "allowed_values": ("male", "female"),
    }
    if raw.strip():
        assert raw not in str(excinfo.value)


# --- Settings validation errors (FR-040, FR-050, FR-051) -----------------------------


@pytest.mark.parametrize(
    ("key", "bad_value", "allowed"),
    [
        ("xiaoyun", "show", ("after_hour_pillar",)),
        ("xiaoyun", "not_shown", ("after_hour_pillar",)),
        ("zodiac_year_boundary", "lunar_new_year", ("lichun",)),
        ("seasonal_earth_months", "last_18_days", ("whole_month",)),
        ("month_commander_method", "sanming", ("xu_lewu_elapsed",)),
        ("fuyin_scope", "yun_only", ("natal_included",)),
        ("palace_month_change", "jie", ("zhongqi",)),
        ("tai_yuan_method", "days_before_birth", ("month_pillar",)),
        ("xuetang_method", "branch_only", ("ziping", "whole_pillar", "nayin")),
        ("xuetang_method", "zhi_only_relaxed", ("ziping", "whole_pillar", "nayin")),
        ("earth_growth", "wood_earth", ("fire_earth", "water_earth")),
        ("tiande_zhongyue", "keep_stem", ("swap_branch", "not_taken")),
    ],
)
def test_invalid_known_or_fixed_setting_value_raises_unknown_rule_setting(
    key: str, bad_value: str, allowed: tuple[str, ...]
) -> None:
    with pytest.raises(BaziError) as excinfo:
        resolve_bazi_settings({key: bad_value})
    assert excinfo.value.code is BaziErrorCode.UNKNOWN_RULE_SETTING
    assert dict(excinfo.value.details) == {"field": key, "allowed_values": allowed}
    assert bad_value not in str(excinfo.value)


@pytest.mark.parametrize(
    "unknown_key",
    [
        CANARY_KEY,
        "ciguan_method",
        "dayun_display_steps",
        "strength_rule_version",
    ],
)
def test_unknown_setting_key_is_masked_and_never_echoed(unknown_key: str) -> None:
    with pytest.raises(BaziError) as excinfo:
        resolve_bazi_settings({unknown_key: "day_stem_linguan"})
    assert excinfo.value.code is BaziErrorCode.UNKNOWN_RULE_SETTING
    assert dict(excinfo.value.details) == {
        "field": "<unknown>",
        "allowed_values": EXPECTED_ALLOWED_NAMES,
    }
    assert unknown_key not in str(excinfo.value)
    assert unknown_key not in repr(excinfo.value)
    assert unknown_key not in str(excinfo.value.details)


def test_multiple_errors_report_first_in_alphabetical_key_order() -> None:
    first_a = {"yangren_method": "bad_y", "earth_growth": "bad_e"}
    first_b = {"earth_growth": "bad_e", "yangren_method": "bad_y"}
    with pytest.raises(BaziError) as exc_a:
        resolve_bazi_settings(first_a)
    with pytest.raises(BaziError) as exc_b:
        resolve_bazi_settings(first_b)
    assert exc_a.value.code is exc_b.value.code is BaziErrorCode.UNKNOWN_RULE_SETTING
    assert exc_a.value.details == exc_b.value.details
    assert exc_a.value.details["field"] == "earth_growth"

    # Unknown key sorting uses original key name before masking to "<unknown>".
    unknown_first_a = {"earth_growth": "bad_e", "aaa_unknown": "x"}
    unknown_first_b = {"aaa_unknown": "x", "earth_growth": "bad_e"}
    with pytest.raises(BaziError) as exc_u1:
        resolve_bazi_settings(unknown_first_a)
    with pytest.raises(BaziError) as exc_u2:
        resolve_bazi_settings(unknown_first_b)
    assert exc_u1.value.details == exc_u2.value.details
    assert exc_u1.value.details["field"] == "<unknown>"
    assert "aaa_unknown" not in str(exc_u1.value.details)

    known_first_a = {"zzz_unknown": "x", "earth_growth": "bad_e"}
    known_first_b = {"earth_growth": "bad_e", "zzz_unknown": "x"}
    with pytest.raises(BaziError) as exc_k1:
        resolve_bazi_settings(known_first_a)
    with pytest.raises(BaziError) as exc_k2:
        resolve_bazi_settings(known_first_b)
    assert exc_k1.value.details == exc_k2.value.details
    assert exc_k1.value.details["field"] == "earth_growth"


# --- Precedence: gender required -> gender value -> bazi_settings -> calendar --------


def _moment(timezone: str = "Not/A_Zone", **overrides: Any) -> BirthMomentInput:
    params: dict[str, Any] = {
        "calendar": "gregorian",
        "gregorian_date": GregorianDateParts(1990, 5, 15),
        "time": MinuteTime(hour=10, minute=30),
        "timezone": timezone,
    }
    params.update(overrides)
    return BirthMomentInput(**params)


def test_precedence_missing_gender_beats_invalid_settings_and_timezone(
    calendar_service: CalendarService,
) -> None:
    bazi = build_bazi_service(calendar_service)
    with pytest.raises(BaziError) as excinfo:
        bazi.chart(
            BaziChartInput(
                moment=_moment(timezone="Not/A_Zone"),
                gender=None,
                bazi_settings={"earth_growth": "bad"},
            )
        )
    assert excinfo.value.code is BaziErrorCode.GENDER_REQUIRED


def test_precedence_invalid_gender_beats_invalid_settings_and_timezone(
    calendar_service: CalendarService,
) -> None:
    bazi = build_bazi_service(calendar_service)
    with pytest.raises(BaziError) as excinfo:
        bazi.chart(
            BaziChartInput(
                moment=_moment(timezone="Not/A_Zone"),
                gender="x",
                bazi_settings={"earth_growth": "bad"},
            )
        )
    assert excinfo.value.code is BaziErrorCode.GENDER_INVALID


def test_precedence_invalid_bazi_settings_beats_invalid_calendar_input(
    calendar_service: CalendarService,
) -> None:
    bazi = build_bazi_service(calendar_service)
    with pytest.raises(BaziError) as excinfo:
        bazi.chart(
            BaziChartInput(
                moment=_moment(timezone="Not/A_Zone"),
                gender="male",
                bazi_settings={"xiaoyun": "show"},
            )
        )
    assert excinfo.value.code is BaziErrorCode.UNKNOWN_RULE_SETTING


def test_precedence_valid_bazi_layer_falls_through_to_calendar_error(
    calendar_service: CalendarService,
) -> None:
    bazi = build_bazi_service(calendar_service)
    with pytest.raises(CalendarError) as excinfo:
        bazi.chart(
            BaziChartInput(
                moment=_moment(timezone="Not/A_Zone"),
                gender="male",
                bazi_settings={"shensha_set": "extended"},
            )
        )
    assert excinfo.value.code is CalendarErrorCode.TIMEZONE_INVALID
