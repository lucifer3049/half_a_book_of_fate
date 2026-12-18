"""Domain error codes, fixed messages and the `details` whitelist (tasks T022).

FR-031: 13 `CAL_*` codes, 12 of them domain-level (`CAL_RATE_LIMITED` belongs to HTTP).
FR-032 / data-model §4: `str(error)` holds only the code and a fixed message; `details`
accepts only whitelisted keys whose values cannot carry input values; `details.field`
is a known field name or the fixed code "<unknown>".
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from hbof.calendar.domain.errors import CalendarError, CalendarErrorCode

CONTRACT_PATH = (
    Path(__file__).resolve().parents[4]
    / "specs"
    / "001-calendar-foundation"
    / "contracts"
    / "openapi.json"
)

# spec FR-031 table minus CAL_RATE_LIMITED (HTTP layer), member name -> value.
DOMAIN_CODES: dict[str, str] = {
    "TIMEZONE_MISSING": "CAL_TIMEZONE_MISSING",
    "TIMEZONE_INVALID": "CAL_TIMEZONE_INVALID",
    "INVALID_DATETIME": "CAL_INVALID_DATETIME",
    "YEAR_OUT_OF_RANGE": "CAL_YEAR_OUT_OF_RANGE",
    "NONEXISTENT_LOCAL_TIME": "CAL_NONEXISTENT_LOCAL_TIME",
    "AMBIGUOUS_LOCAL_TIME": "CAL_AMBIGUOUS_LOCAL_TIME",
    "INVALID_LUNAR_DATE": "CAL_INVALID_LUNAR_DATE",
    "UNKNOWN_RULE_SETTING": "CAL_UNKNOWN_RULE_SETTING",
    "LONGITUDE_REQUIRED": "CAL_LONGITUDE_REQUIRED",
    "LONGITUDE_INVALID": "CAL_LONGITUDE_INVALID",
    "ZI_HOUR_UNSPECIFIED": "CAL_ZI_HOUR_UNSPECIFIED",
    "INSUFFICIENT_INPUT": "CAL_INSUFFICIENT_INPUT",
}

# Fixed English developer messages (research R-10: per code, never interpolated).
FIXED_MESSAGES: dict[str, str] = {
    "CAL_TIMEZONE_MISSING": "Time zone is required.",
    "CAL_TIMEZONE_INVALID": "Time zone is not a supported IANA time zone name.",
    "CAL_INVALID_DATETIME": "Date or time is invalid.",
    "CAL_YEAR_OUT_OF_RANGE": "Year is outside the supported range.",
    "CAL_NONEXISTENT_LOCAL_TIME": "Local time does not exist in the given time zone.",
    "CAL_AMBIGUOUS_LOCAL_TIME": "Local time occurs twice in the given time zone.",
    "CAL_INVALID_LUNAR_DATE": "Lunar date is invalid.",
    "CAL_UNKNOWN_RULE_SETTING": "Rule setting name or value is not supported.",
    "CAL_LONGITUDE_REQUIRED": "Longitude is required for true solar time.",
    "CAL_LONGITUDE_INVALID": "Longitude is out of range.",
    "CAL_ZI_HOUR_UNSPECIFIED": "Zi hour must specify early or late.",
    "CAL_INSUFFICIENT_INPUT": "Input is insufficient to resolve the birth moment.",
}

CANARY = "zz_canary_7f3a9c"
SETTING_FIELDS = (
    "year_boundary",
    "late_zi_day",
    "late_zi_hour_stem_basis",
    "true_solar_time",
    "lunar_table_basis",
)


def _contract_error_codes() -> list[str]:
    with CONTRACT_PATH.open(encoding="utf-8") as handle:
        document: dict[str, Any] = json.load(handle)
    codes: list[str] = document["components"]["schemas"]["ErrorCode"]["enum"]
    return codes


# --- CalendarErrorCode ---------------------------------------------------------------


def test_exactly_twelve_domain_codes() -> None:
    assert {member.name: member.value for member in CalendarErrorCode} == DOMAIN_CODES


def test_domain_codes_are_the_contract_cal_codes_minus_rate_limited() -> None:
    contract_cal = [code for code in _contract_error_codes() if code.startswith("CAL_")]
    assert len(contract_cal) == 13
    assert set(contract_cal) - {"CAL_RATE_LIMITED"} == set(DOMAIN_CODES.values())
    assert "CAL_RATE_LIMITED" not in {member.value for member in CalendarErrorCode}


# --- str(CalendarError): code + fixed message only -----------------------------------


@pytest.mark.parametrize("value", sorted(DOMAIN_CODES.values()))
def test_str_is_code_and_fixed_message(value: str) -> None:
    error = CalendarError(CalendarErrorCode(value))
    assert error.code is CalendarErrorCode(value)
    assert error.message == FIXED_MESSAGES[value]
    assert str(error) == f"{value}: {FIXED_MESSAGES[value]}"
    assert isinstance(error, Exception)


def test_str_and_repr_ignore_details() -> None:
    error = CalendarError(
        CalendarErrorCode.UNKNOWN_RULE_SETTING,
        {"field": "year_boundary", "allowed_values": ["lichun", "lunar_new_year"]},
    )
    assert (
        str(error)
        == "CAL_UNKNOWN_RULE_SETTING: " + FIXED_MESSAGES["CAL_UNKNOWN_RULE_SETTING"]
    )
    assert "year_boundary" not in repr(error)
    assert "lichun" not in repr(error)
    assert error.args == (str(error),)


# --- details whitelist ---------------------------------------------------------------


def test_details_default_to_empty() -> None:
    assert dict(CalendarError(CalendarErrorCode.INVALID_DATETIME).details) == {}


def test_details_accept_whitelisted_shapes() -> None:
    nonexistent = CalendarError(
        CalendarErrorCode.NONEXISTENT_LOCAL_TIME,
        {"offset_before": "+08:00", "offset_after": "+09:00", "gap_minutes": 60},
    )
    assert dict(nonexistent.details) == {
        "offset_before": "+08:00",
        "offset_after": "+09:00",
        "gap_minutes": 60,
    }

    ambiguous = CalendarError(
        CalendarErrorCode.AMBIGUOUS_LOCAL_TIME,
        {
            "candidates": [
                {"occurrence": "first", "utc_offset": "+09:00", "is_dst": True},
                {"occurrence": "second", "utc_offset": "+08:00", "is_dst": False},
            ]
        },
    )
    candidates = ambiguous.details["candidates"]
    assert isinstance(candidates, tuple)
    assert [dict(candidate) for candidate in candidates] == [
        {"occurrence": "first", "utc_offset": "+09:00", "is_dst": True},
        {"occurrence": "second", "utc_offset": "+08:00", "is_dst": False},
    ]

    lmt = CalendarError(
        CalendarErrorCode.NONEXISTENT_LOCAL_TIME,
        {"offset_before": "+08:05:43", "offset_after": "+08:00", "gap_minutes": 6},
    )
    assert lmt.details["offset_before"] == "+08:05:43"

    known = CalendarError(
        CalendarErrorCode.UNKNOWN_RULE_SETTING,
        {"field": "lunar_table_basis", "allowed_values": ["utc_plus_8"]},
    )
    assert dict(known.details) == {
        "field": "lunar_table_basis",
        "allowed_values": ("utc_plus_8",),
    }

    unknown = CalendarError(
        CalendarErrorCode.UNKNOWN_RULE_SETTING,
        {"field": "<unknown>", "allowed_values": list(SETTING_FIELDS)},
    )
    assert dict(unknown.details) == {
        "field": "<unknown>",
        "allowed_values": SETTING_FIELDS,
    }


def test_details_are_immutable_snapshots() -> None:
    allowed = ["lichun", "lunar_new_year"]
    error = CalendarError(
        CalendarErrorCode.UNKNOWN_RULE_SETTING,
        {"field": "year_boundary", "allowed_values": allowed},
    )
    allowed.append(CANARY)
    assert error.details["allowed_values"] == ("lichun", "lunar_new_year")
    with pytest.raises(TypeError):
        error.details["field"] = CANARY


@pytest.mark.parametrize(
    "details",
    [
        # keys outside the whitelist (input values, coordinates, free text)
        {"birth_datetime": "1979-08-15T07:30"},
        {"longitude": 121.5},
        {"value": "utc_plus_9"},
        {"timezone": "Asia/Taipei"},
        {"fields": ["settings"]},  # API_REQUEST_MALFORMED only, never a domain detail
        {CANARY: "x"},
        # offsets must be bare ±HH:MM[:SS] offsets, not date-times
        {"offset_before": "1979-07-01T00:30:00+08:00"},
        {"offset_after": "1979-07-01"},
        {"offset_before": 8},
        # gap_minutes must be an int, not bool / str / float
        {"gap_minutes": True},
        {"gap_minutes": "60"},
        {"gap_minutes": 60.0},
        # field: only known field names or "<unknown>"
        {"field": CANARY},
        {"field": "1979-08-15"},
        {"field": ""},
        # allowed_values: only known setting names / values
        {"allowed_values": ["2024-02-04"]},
        {"allowed_values": [CANARY]},
        {"allowed_values": "lichun"},
        # candidates: exactly occurrence / utc_offset / is_dst with valid values
        {
            "candidates": [
                {"occurrence": "third", "utc_offset": "+09:00", "is_dst": True}
            ]
        },
        {
            "candidates": [
                {"occurrence": "first", "utc_offset": "07:30", "is_dst": True}
            ]
        },
        {"candidates": [{"occurrence": "first", "utc_offset": "+09:00", "is_dst": 1}]},
        {
            "candidates": [
                {
                    "occurrence": "first",
                    "utc_offset": "+09:00",
                    "is_dst": True,
                    "instant_utc": "1979-09-30T14:30:00Z",
                }
            ]
        },
        {"candidates": [{"occurrence": "first", "utc_offset": "+09:00"}]},
        {"candidates": "first"},
    ],
)
def test_details_reject_non_whitelisted(details: dict[str, Any]) -> None:
    with pytest.raises(ValueError):
        CalendarError(CalendarErrorCode.INVALID_DATETIME, details)


def test_rejected_details_do_not_leak_into_the_guard_error() -> None:
    with pytest.raises(ValueError) as excinfo:
        CalendarError(CalendarErrorCode.UNKNOWN_RULE_SETTING, {"field": CANARY})
    assert CANARY not in str(excinfo.value)
