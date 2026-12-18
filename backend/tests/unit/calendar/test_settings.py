"""Named rule settings, defaults, validation and version summary code (tasks T023).

FR-014, FR-027, FR-032; data-model §1.3; research R-07 (summary code format) and R-10
(`details` never echoes caller-controlled names). Expected values are literal tables
transcribed from data-model §1.3.
"""

from __future__ import annotations

import itertools
import re
from typing import Any

import pytest

from hbof.calendar.domain.errors import CalendarError, CalendarErrorCode
from hbof.calendar.domain.models import (
    CalendarRuleSettings,
    CalendarRuleSettingsInput,
    LateZiDay,
    LateZiHourStemBasis,
    LunarTableBasis,
    TrueSolarTime,
    YearBoundary,
)
from hbof.calendar.domain.settings import (
    DEFAULT_RULE_SETTINGS,
    resolve_rule_settings,
    version_summary_code,
)

CANARY = "zz_canary_7f3a9c"

# data-model §1.3: field -> (allowed values in order, default, {value: fragment}).
SETTINGS_TABLE: dict[str, tuple[tuple[str, ...], str, dict[str, str]]] = {
    "year_boundary": (
        ("lichun", "lunar_new_year"),
        "lichun",
        {"lichun": "YB:LICHUN", "lunar_new_year": "YB:LUNAR_NEW_YEAR"},
    ),
    "late_zi_day": (
        ("advance", "no_advance"),
        "advance",
        {"advance": "LZ:ADVANCE", "no_advance": "LZ:NO_ADVANCE"},
    ),
    "late_zi_hour_stem_basis": (
        ("follow_day_pillar", "next_day", "original_day"),
        "follow_day_pillar",
        {
            "follow_day_pillar": "LZS:FOLLOW_DAY_PILLAR",
            "next_day": "LZS:NEXT_DAY",
            "original_day": "LZS:ORIGINAL_DAY",
        },
    ),
    "true_solar_time": (
        ("off", "on"),
        "off",
        {"off": "TST:OFF", "on": "TST:ON"},
    ),
    "lunar_table_basis": (
        ("utc_plus_8",),
        "utc_plus_8",
        {"utc_plus_8": "LT:UTC8"},
    ),
}
SETTING_FIELDS = tuple(SETTINGS_TABLE)

# research R-07 format, with the rule version fixed at 1.0.0.
SUMMARY_PATTERN = re.compile(
    r"^1\.0\.0\|YB:(LICHUN|LUNAR_NEW_YEAR)\|LZ:(ADVANCE|NO_ADVANCE)"
    r"\|LZS:(FOLLOW_DAY_PILLAR|NEXT_DAY|ORIGINAL_DAY)\|TST:(OFF|ON)\|LT:UTC8$"
)

ALL_COMBINATIONS: list[dict[str, str]] = [
    dict(zip(SETTING_FIELDS, combo, strict=True))
    for combo in itertools.product(
        *(SETTINGS_TABLE[name][0] for name in SETTING_FIELDS)
    )
]


def _expect_unknown_setting(raw: Any) -> CalendarError:
    with pytest.raises(CalendarError) as excinfo:
        resolve_rule_settings(raw)
    assert excinfo.value.code is CalendarErrorCode.UNKNOWN_RULE_SETTING
    return excinfo.value


# --- Defaults (FR-027) ---------------------------------------------------------------


def test_default_settings_are_the_fr027_defaults() -> None:
    assert DEFAULT_RULE_SETTINGS == CalendarRuleSettings(
        year_boundary=YearBoundary.LICHUN,
        late_zi_day=LateZiDay.ADVANCE,
        late_zi_hour_stem_basis=LateZiHourStemBasis.FOLLOW_DAY_PILLAR,
        true_solar_time=TrueSolarTime.OFF,
        lunar_table_basis=LunarTableBasis.UTC_PLUS_8,
    )
    for name, (_, default, _) in SETTINGS_TABLE.items():
        assert getattr(DEFAULT_RULE_SETTINGS, name) == default


@pytest.mark.parametrize(
    "raw",
    [
        None,
        {},
        CalendarRuleSettingsInput(),
        dict.fromkeys(SETTING_FIELDS),  # null is the same as omitted
    ],
)
def test_missing_or_null_settings_use_defaults(raw: Any) -> None:
    assert resolve_rule_settings(raw) == DEFAULT_RULE_SETTINGS


def test_resolved_settings_use_enum_members() -> None:
    resolved = resolve_rule_settings({"year_boundary": "lunar_new_year"})
    assert resolved.year_boundary is YearBoundary.LUNAR_NEW_YEAR
    assert resolved.late_zi_day is LateZiDay.ADVANCE


# --- Every legal value ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "value"),
    [
        (name, value)
        for name, (values, _, _) in SETTINGS_TABLE.items()
        for value in values
    ],
)
def test_each_legal_value_is_accepted(name: str, value: str) -> None:
    from_mapping = resolve_rule_settings({name: value})
    from_input = resolve_rule_settings(CalendarRuleSettingsInput(**{name: value}))
    assert getattr(from_mapping, name) == value
    assert from_input == from_mapping
    for other, (_, default, _) in SETTINGS_TABLE.items():
        if other != name:
            assert getattr(from_mapping, other) == default


def test_enum_members_are_accepted_as_values() -> None:
    resolved = resolve_rule_settings(
        CalendarRuleSettingsInput(
            year_boundary=YearBoundary.LUNAR_NEW_YEAR, late_zi_day=LateZiDay.NO_ADVANCE
        )
    )
    assert resolved.year_boundary is YearBoundary.LUNAR_NEW_YEAR
    assert resolved.late_zi_day is LateZiDay.NO_ADVANCE


# --- Unknown values (FR-014, FR-027, FR-032) -----------------------------------------


@pytest.mark.parametrize(
    ("name", "bad_value"),
    [
        ("year_boundary", "lunar"),
        ("year_boundary", "LICHUN"),
        ("year_boundary", " lichun"),
        ("year_boundary", ""),
        ("late_zi_day", "advanced"),
        ("late_zi_hour_stem_basis", "previous_day"),
        ("true_solar_time", "true"),
        ("true_solar_time", True),
        ("lunar_table_basis", "utc_plus_9"),  # FR-014: never fall back to UTC+8
        ("lunar_table_basis", "utc_plus_7"),
        ("lunar_table_basis", 8),
    ],
)
def test_unknown_value_reports_known_field_and_allowed_values(
    name: str, bad_value: object
) -> None:
    error = _expect_unknown_setting({name: bad_value})
    assert dict(error.details) == {
        "field": name,
        "allowed_values": SETTINGS_TABLE[name][0],
    }


def test_utc_plus_9_is_rejected_through_the_input_model_too() -> None:
    error = _expect_unknown_setting(
        CalendarRuleSettingsInput(lunar_table_basis="utc_plus_9")
    )
    assert dict(error.details) == {
        "field": "lunar_table_basis",
        "allowed_values": ("utc_plus_8",),
    }


def test_invalid_value_is_not_echoed() -> None:
    error = _expect_unknown_setting({"year_boundary": CANARY})
    assert CANARY not in str(error)
    assert CANARY not in repr(error)
    assert CANARY not in repr(dict(error.details))


# --- Unknown field names (FR-032: never echoed) --------------------------------------


@pytest.mark.parametrize("value", ["lichun", None, 1, CANARY])
def test_unknown_field_name_reports_unknown_marker(value: object) -> None:
    error = _expect_unknown_setting({CANARY: value})
    assert dict(error.details) == {
        "field": "<unknown>",
        "allowed_values": SETTING_FIELDS,
    }
    assert CANARY not in str(error)
    assert CANARY not in repr(error)
    assert CANARY not in repr(dict(error.details))


def test_unknown_field_is_reported_before_an_invalid_known_value() -> None:
    error = _expect_unknown_setting({"year_boundary": "bogus", CANARY: "x"})
    assert error.details["field"] == "<unknown>"


def test_non_string_field_name_is_unknown() -> None:
    error = _expect_unknown_setting({1: "lichun"})
    assert error.details["field"] == "<unknown>"


# --- version_summary_code (research R-07) --------------------------------------------


def test_default_summary_code_literal() -> None:
    assert (
        version_summary_code(DEFAULT_RULE_SETTINGS, "1.0.0")
        == "1.0.0|YB:LICHUN|LZ:ADVANCE|LZS:FOLLOW_DAY_PILLAR|TST:OFF|LT:UTC8"
    )


def test_there_are_exactly_24_combinations() -> None:
    assert len(ALL_COMBINATIONS) == 24


@pytest.mark.parametrize(
    "combo", ALL_COMBINATIONS, ids=lambda combo: "-".join(combo.values())
)
def test_summary_code_for_every_combination(combo: dict[str, str]) -> None:
    expected = "|".join(
        ["1.0.0", *(SETTINGS_TABLE[name][2][combo[name]] for name in SETTING_FIELDS)]
    )
    code = version_summary_code(resolve_rule_settings(combo), "1.0.0")
    assert code == expected
    assert SUMMARY_PATTERN.fullmatch(code)


def test_summary_codes_are_distinct() -> None:
    codes = {
        version_summary_code(resolve_rule_settings(combo), "1.0.0")
        for combo in ALL_COMBINATIONS
    }
    assert len(codes) == 24


def test_summary_code_carries_the_given_rule_version() -> None:
    assert version_summary_code(DEFAULT_RULE_SETTINGS, "2.3.4").startswith(
        "2.3.4|YB:LICHUN|"
    )
