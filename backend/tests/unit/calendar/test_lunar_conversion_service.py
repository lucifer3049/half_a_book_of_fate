"""T132: the three lunar conversion methods of `CalendarService` (User Story 4).

FR-010–FR-014, FR-031, FR-033; data-model §1.4, §2.9; python-interface §3, §4 point 8;
plan R3-08, R3-10 (SPEC-008, SPEC-010); research R-10 point 4 and 5.

Runs on the real service. Expected lunar dates and month tables are literals checked
against the independent .NET month table (`lunar_month_starts_dotnet.csv`, T047) —
never produced by the code under test.
"""

from __future__ import annotations

import functools
from collections.abc import Callable, Mapping
from datetime import UTC, date, datetime, timedelta

import pytest

from hbof.calendar import (
    BoundaryFlag,
    BoundaryFlagCode,
    CalendarError,
    CalendarErrorCode,
    CalendarRuleSettingsInput,
    CalendarService,
    GanZhi,
    LunarDate,
    LunarDateInput,
    LunarTableBasis,
)
from hbof.calendar.domain.models import LunarMonthSource
from tests.reference._fixtures import LunarMonthRow, lunar_months

LEAP_SIX = LunarDateInput(2025, 6, True, 8)
LEAP_SIX_DAY = date(2025, 8, 1)
PLAIN_DAY = date(2024, 2, 10)  # 甲辰年正月初一 (.NET table; T055)
PLAIN_LUNAR = LunarDateInput(2024, 1, False, 1)

type Settings = CalendarRuleSettingsInput | Mapping[str, object] | None


@functools.cache
def _dotnet_year(lunar_year: int) -> tuple[LunarMonthRow, ...]:
    rows = lunar_months("lunar_month_starts_dotnet.csv")
    return tuple(row for row in rows if row.lunar_year == lunar_year)


def _flag(code: BoundaryFlagCode, *fields: str) -> BoundaryFlag:
    return BoundaryFlag(
        code=code,
        affected_fields=fields,
        distance_minutes=None,
        reference_instant_utc=None,
        related_setting=None,
        note_code=None,
    )


LEAP_FLAG = _flag(BoundaryFlagCode.LEAP_MONTH, "lunar_date")
LOCAL_FLAG = _flag(
    BoundaryFlagCode.LOCAL_LUNAR_TABLE_MAY_DIFFER, "lunar_date", "lunar_year_info"
)


def _code(call: Callable[[], object]) -> CalendarErrorCode:
    with pytest.raises(CalendarError) as caught:
        call()
    return caught.value.code


# --- Results (FR-010, FR-011; data-model §2.9) ---------------------------------------


def test_gregorian_to_lunar_result(calendar_service: CalendarService) -> None:
    conversion = calendar_service.gregorian_to_lunar(LEAP_SIX_DAY)
    assert conversion.gregorian_date == LEAP_SIX_DAY
    assert conversion.lunar_date == LunarDate(
        lunar_year=2025,
        month=6,
        is_leap_month=True,
        day=8,
        table_basis=LunarTableBasis.UTC_PLUS_8,
        year_ganzhi=GanZhi.from_index(41),  # 乙巳 = (2025 − 4) mod 60
    )
    assert conversion.boundary_flags == (LEAP_FLAG,)
    assert conversion.rule == calendar_service.rule_manifest()


def test_lunar_year_info_of_a_conversion(calendar_service: CalendarService) -> None:
    info = calendar_service.gregorian_to_lunar(LEAP_SIX_DAY).lunar_year_info
    expected = _dotnet_year(2025)
    assert info.lunar_year == 2025
    assert info.first_day_date == date(2025, 1, 29)
    assert info.leap_month == 6
    assert len(info.months) == 13
    assert [
        (m.month, m.is_leap_month, m.start_date, m.days, m.source) for m in info.months
    ] == [
        (r.month, r.is_leap, r.start_date, r.days, LunarMonthSource.ASTRONOMICAL)
        for r in expected
    ]
    assert info.table_basis is LunarTableBasis.UTC_PLUS_8
    assert info.rule == calendar_service.rule_manifest()
    assert info == calendar_service.lunar_year_info(2025)


def test_lunar_to_gregorian_returns_the_same_shape(
    calendar_service: CalendarService,
) -> None:
    conversion = calendar_service.lunar_to_gregorian(LEAP_SIX)
    assert conversion.gregorian_date == LEAP_SIX_DAY
    assert conversion == calendar_service.gregorian_to_lunar(LEAP_SIX_DAY)


def test_year_without_leap_month(calendar_service: CalendarService) -> None:
    info = calendar_service.lunar_year_info(2024)
    assert info.leap_month is None
    assert len(info.months) == 12
    assert info.first_day_date == PLAIN_DAY


@pytest.mark.parametrize("lunar_year", [1899, 2100])
def test_lunar_year_info_range_ends(
    calendar_service: CalendarService, lunar_year: int
) -> None:
    info = calendar_service.lunar_year_info(lunar_year)
    assert info.lunar_year == lunar_year
    assert len(info.months) in (12, 13)


@pytest.mark.parametrize("lunar_year", [1898, 2101, 0, -1, 9999])
def test_lunar_year_info_out_of_range(
    calendar_service: CalendarService, lunar_year: int
) -> None:
    assert (
        _code(lambda: calendar_service.lunar_year_info(lunar_year))
        is CalendarErrorCode.YEAR_OUT_OF_RANGE
    )


def test_conversions_are_deterministic(calendar_service: CalendarService) -> None:
    assert calendar_service.gregorian_to_lunar(
        LEAP_SIX_DAY
    ) == calendar_service.gregorian_to_lunar(LEAP_SIX_DAY)
    assert calendar_service.lunar_year_info(2025) == calendar_service.lunar_year_info(
        2025
    )


# --- `date | str` (SPEC-008, SPEC-010) -----------------------------------------------


def test_strict_date_string_equals_date(calendar_service: CalendarService) -> None:
    assert calendar_service.gregorian_to_lunar(
        "2025-08-01"
    ) == calendar_service.gregorian_to_lunar(LEAP_SIX_DAY)


@pytest.mark.parametrize(
    "text",
    [
        "20250801",  # basic format, accepted by date.fromisoformat
        "2025-W31-5",  # ISO week date, accepted by date.fromisoformat
        "2025-213",  # ISO ordinal date
        "2025-8-1",
        "2025-08-01T00:00",
        "2025-08-01 ",
        " 2025-08-01",
        "2025-08-01\n",
        "２０２５-０８-０１",  # full-width digits match `\d` in Unicode mode
        "2025/08/01",
        "",
        "2025-02-29",  # 2025 is not a leap year
        "2100-02-29",  # 2100 is not a leap year
        "2025-13-01",
        "2025-00-10",
        "2025-04-31",
        "2025-08-00",
        "0000-02-30",  # month/day checked before the year (R-10 point 1)
        "10000-01-01",
    ],
)
def test_malformed_or_nonexistent_date_string(
    calendar_service: CalendarService, text: str
) -> None:
    assert (
        _code(lambda: calendar_service.gregorian_to_lunar(text))
        is CalendarErrorCode.INVALID_DATETIME
    )


@pytest.mark.parametrize(
    "value",
    ["1899-12-31", "2101-01-01", "0000-01-01", "9999-12-31", date(1899, 12, 31)],
)
def test_date_out_of_range(
    calendar_service: CalendarService, value: date | str
) -> None:
    assert (
        _code(lambda: calendar_service.gregorian_to_lunar(value))
        is CalendarErrorCode.YEAR_OUT_OF_RANGE
    )


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("1900-01-01", (1899, 12, False, 1)),  # 寿星: 1899 十二月初一 = 1900-01-01
        ("2100-12-31", (2100, 12, False, 1)),  # .NET: 2100 十二月初一 = 2100-12-31
        (date(1900, 1, 1), (1899, 12, False, 1)),
        (date(2100, 12, 31), (2100, 12, False, 1)),
    ],
)
def test_supported_range_ends(
    calendar_service: CalendarService,
    value: date | str,
    expected: tuple[int, int, bool, int],
) -> None:
    lunar = calendar_service.gregorian_to_lunar(value).lunar_date
    assert (lunar.lunar_year, lunar.month, lunar.is_leap_month, lunar.day) == expected


@pytest.mark.parametrize("value", ["2000-02-29", "2024-02-29", "1900-02-28"])
def test_gregorian_leap_day_rules(
    calendar_service: CalendarService, value: str
) -> None:
    assert calendar_service.gregorian_to_lunar(value).gregorian_date == (
        date.fromisoformat(value)
    )


@pytest.mark.parametrize(
    "value",
    [20250801, True, None, 2025.0, datetime(2025, 8, 1, tzinfo=UTC), b"2025-08-01"],
)
def test_date_argument_type_guard(
    calendar_service: CalendarService, value: object
) -> None:
    """python-interface §4 point 8: only `date` (not `datetime`) or `str`."""
    with pytest.raises(TypeError):
        calendar_service.gregorian_to_lunar(value)


# --- `bool` is not an `int` (python-interface §4 point 8; SPEC-010) ------------------


def test_lunar_input_rejects_bool_for_int() -> None:
    with pytest.raises(TypeError):
        LunarDateInput(True, 6, True, 8)
    with pytest.raises(TypeError):
        LunarDateInput(2025, True, True, 8)
    with pytest.raises(TypeError):
        LunarDateInput(2025, 6, True, True)


@pytest.mark.parametrize("leap", [1, 0, "true", None])
def test_lunar_to_gregorian_rejects_non_bool_leap_flag(
    calendar_service: CalendarService, leap: object
) -> None:
    lunar = LunarDateInput(2025, 6, leap, 8)
    with pytest.raises(TypeError):
        calendar_service.lunar_to_gregorian(lunar)


@pytest.mark.parametrize("value", [True, False, 2025.0, "2025", None])
def test_lunar_year_info_rejects_non_int(
    calendar_service: CalendarService, value: object
) -> None:
    with pytest.raises(TypeError):
        calendar_service.lunar_year_info(value)


def test_lunar_to_gregorian_rejects_other_argument_types(
    calendar_service: CalendarService,
) -> None:
    with pytest.raises(TypeError):
        calendar_service.lunar_to_gregorian((2025, 6, True, 8))


# --- Flags (US4 #7; data-model §1.4 fixed table) -------------------------------------


@pytest.mark.parametrize(
    "zone", ["Asia/Seoul", "ROK", "Asia/Ho_Chi_Minh", "Asia/Pyongyang", "Asia/Saigon"]
)
def test_us4_7_local_lunar_table_may_differ(
    calendar_service: CalendarService, zone: str
) -> None:
    plain = calendar_service.gregorian_to_lunar(PLAIN_DAY)
    local = calendar_service.gregorian_to_lunar(PLAIN_DAY, timezone=zone)
    assert local.lunar_date == plain.lunar_date  # still the UTC+8 table (FR-014)
    assert local.lunar_date.table_basis is LunarTableBasis.UTC_PLUS_8
    assert local.lunar_year_info == plain.lunar_year_info
    assert local.boundary_flags == (LOCAL_FLAG,)
    back = calendar_service.lunar_to_gregorian(PLAIN_LUNAR, timezone=zone)
    assert back == local


def test_leap_month_and_local_table_flags_together(
    calendar_service: CalendarService,
) -> None:
    conversion = calendar_service.lunar_to_gregorian(LEAP_SIX, timezone="Asia/Seoul")
    assert conversion.boundary_flags == (LEAP_FLAG, LOCAL_FLAG)


@pytest.mark.parametrize("zone", [None, "Asia/Taipei", "Asia/Shanghai", "UTC"])
def test_no_flag_outside_local_table_regions(
    calendar_service: CalendarService, zone: str | None
) -> None:
    conversion = calendar_service.gregorian_to_lunar(PLAIN_DAY, timezone=zone)
    assert conversion.boundary_flags == ()
    leap = calendar_service.lunar_to_gregorian(LEAP_SIX, timezone=zone)
    assert leap.boundary_flags == (LEAP_FLAG,)


# --- Settings (US4 #8; R-10 point 4) -------------------------------------------------


@pytest.mark.parametrize(
    "settings",
    [
        CalendarRuleSettingsInput(lunar_table_basis="utc_plus_9"),
        {"lunar_table_basis": "utc_plus_7"},
        {"lunar_table_basis": "UTC_PLUS_8"},
    ],
)
def test_us4_8_other_table_basis_is_rejected(
    calendar_service: CalendarService, settings: Settings
) -> None:
    for call in (
        lambda: calendar_service.gregorian_to_lunar(LEAP_SIX_DAY, settings=settings),
        lambda: calendar_service.lunar_to_gregorian(LEAP_SIX, settings=settings),
    ):
        with pytest.raises(CalendarError) as caught:
            call()
        assert caught.value.code is CalendarErrorCode.UNKNOWN_RULE_SETTING
        assert caught.value.details["field"] == "lunar_table_basis"


@pytest.mark.parametrize(
    "settings",
    [
        CalendarRuleSettingsInput(lunar_table_basis="utc_plus_8"),
        CalendarRuleSettingsInput(true_solar_time="on"),
        {"late_zi_day": "no_advance"},
        {"year_boundary": "lunar_new_year"},
        {
            "year_boundary": "lunar_new_year",
            "late_zi_day": "no_advance",
            "late_zi_hour_stem_basis": "original_day",
            "true_solar_time": "on",
            "lunar_table_basis": "utc_plus_8",
        },
        {},
    ],
)
def test_valid_unrelated_settings_are_ignored(
    calendar_service: CalendarService, settings: Settings
) -> None:
    """Validated, then ignored: the result equals the one without settings."""
    for zone in (None, "Asia/Seoul"):
        assert calendar_service.gregorian_to_lunar(
            LEAP_SIX_DAY, settings=settings, timezone=zone
        ) == calendar_service.gregorian_to_lunar(LEAP_SIX_DAY, timezone=zone)
        assert calendar_service.lunar_to_gregorian(
            LEAP_SIX, settings=settings, timezone=zone
        ) == calendar_service.lunar_to_gregorian(LEAP_SIX, timezone=zone)


@pytest.mark.parametrize(
    "settings",
    [
        {"true_solar_time": "maybe"},
        {"late_zi_day": "ADVANCE"},
        {"year_boundary": 1},
        {"lunar_table": "utc_plus_8"},
        {"unknown": None},
    ],
)
def test_unknown_or_invalid_settings_are_rejected(
    calendar_service: CalendarService, settings: Settings
) -> None:
    assert (
        _code(
            lambda: calendar_service.gregorian_to_lunar(LEAP_SIX_DAY, settings=settings)
        )
        is CalendarErrorCode.UNKNOWN_RULE_SETTING
    )
    assert (
        _code(lambda: calendar_service.lunar_to_gregorian(LEAP_SIX, settings=settings))
        is CalendarErrorCode.UNKNOWN_RULE_SETTING
    )


def test_unknown_setting_name_is_not_echoed(calendar_service: CalendarService) -> None:
    with pytest.raises(CalendarError) as caught:
        calendar_service.gregorian_to_lunar(
            LEAP_SIX_DAY, settings={"secret-name": "advance"}
        )
    assert caught.value.details["field"] == "<unknown>"
    assert "secret-name" not in repr(caught.value.details)
    assert "secret-name" not in str(caught.value)


# --- Time zone (SPEC-010; R-10 point 3) ----------------------------------------------


@pytest.mark.parametrize(
    "zone", ["", "   ", "\t", "Mars/Olympus_Mons", "asia/taipei", "+08:00"]
)
def test_blank_or_unknown_time_zone(
    calendar_service: CalendarService, zone: str
) -> None:
    assert (
        _code(lambda: calendar_service.gregorian_to_lunar(LEAP_SIX_DAY, timezone=zone))
        is CalendarErrorCode.TIMEZONE_INVALID
    )
    assert (
        _code(lambda: calendar_service.lunar_to_gregorian(LEAP_SIX, timezone=zone))
        is CalendarErrorCode.TIMEZONE_INVALID
    )


def test_omitted_time_zone_is_valid(calendar_service: CalendarService) -> None:
    conversion = calendar_service.gregorian_to_lunar(LEAP_SIX_DAY, timezone=None)
    assert conversion.boundary_flags == (LEAP_FLAG,)


# --- Lunar → Gregorian stages (FR-012; R-10 point 1) ---------------------------------


@pytest.mark.parametrize(
    ("lunar", "code"),
    [
        (LunarDateInput(2025, 13, False, 1), CalendarErrorCode.INVALID_LUNAR_DATE),
        (LunarDateInput(2025, 6, False, 31), CalendarErrorCode.INVALID_LUNAR_DATE),
        # (a) syntax before (b) year range
        (LunarDateInput(1898, 13, False, 1), CalendarErrorCode.INVALID_LUNAR_DATE),
        (LunarDateInput(1898, 6, False, 1), CalendarErrorCode.YEAR_OUT_OF_RANGE),
        (LunarDateInput(2101, 1, False, 1), CalendarErrorCode.YEAR_OUT_OF_RANGE),
        (LunarDateInput(0, 1, False, 1), CalendarErrorCode.YEAR_OUT_OF_RANGE),
        (LunarDateInput(10000, 1, False, 1), CalendarErrorCode.YEAR_OUT_OF_RANGE),
        # (b) year range before (c) table existence: 1898 has no 閏五月 either
        (LunarDateInput(1898, 5, True, 1), CalendarErrorCode.YEAR_OUT_OF_RANGE),
        # (c) table existence: no 閏五月 in 2025
        (LunarDateInput(2025, 5, True, 1), CalendarErrorCode.INVALID_LUNAR_DATE),
        # (c) before (d): 1899 has no leap month, and its 正月 is before 1900
        (LunarDateInput(1899, 1, True, 1), CalendarErrorCode.INVALID_LUNAR_DATE),
        # (d) converted Gregorian date outside 1900-01-01 … 2100-12-31
        (LunarDateInput(1899, 1, False, 1), CalendarErrorCode.YEAR_OUT_OF_RANGE),
        (LunarDateInput(1899, 11, False, 29), CalendarErrorCode.YEAR_OUT_OF_RANGE),
        (LunarDateInput(2100, 12, False, 2), CalendarErrorCode.YEAR_OUT_OF_RANGE),
    ],
)
def test_lunar_to_gregorian_error_stages(
    calendar_service: CalendarService, lunar: LunarDateInput, code: CalendarErrorCode
) -> None:
    assert _code(lambda: calendar_service.lunar_to_gregorian(lunar)) is code


@pytest.mark.parametrize(
    ("lunar", "expected"),
    [
        (LunarDateInput(1899, 12, False, 1), date(1900, 1, 1)),  # 寿星
        (LunarDateInput(2100, 12, False, 1), date(2100, 12, 31)),  # .NET
    ],
)
def test_lunar_to_gregorian_range_ends(
    calendar_service: CalendarService, lunar: LunarDateInput, expected: date
) -> None:
    assert calendar_service.lunar_to_gregorian(lunar).gregorian_date == expected


def test_lunar_to_gregorian_month_table(calendar_service: CalendarService) -> None:
    """Every day of every 2025 month (.NET table) converts and comes back."""
    for row in _dotnet_year(2025):
        assert row.days is not None
        for day in range(1, row.days + 1):
            lunar = LunarDateInput(2025, row.month, row.is_leap, day)
            conversion = calendar_service.lunar_to_gregorian(lunar)
            assert conversion.gregorian_date == row.start_date + timedelta(days=day - 1)
            got = conversion.lunar_date
            assert (got.lunar_year, got.month, got.is_leap_month, got.day) == (
                2025,
                row.month,
                row.is_leap,
                day,
            )


# --- Error priority (R-10 point 4: one error, deterministic) -------------------------

_BAD_ZONE = "Mars/Olympus_Mons"
_BAD_SETTINGS = {"lunar_table_basis": "utc_plus_9"}


@pytest.mark.parametrize(
    ("value", "settings", "zone", "code"),
    [
        ("20250801", _BAD_SETTINGS, _BAD_ZONE, CalendarErrorCode.TIMEZONE_INVALID),
        ("20250801", _BAD_SETTINGS, "", CalendarErrorCode.TIMEZONE_INVALID),
        ("20250801", _BAD_SETTINGS, None, CalendarErrorCode.UNKNOWN_RULE_SETTING),
        ("1899-12-31", _BAD_SETTINGS, None, CalendarErrorCode.UNKNOWN_RULE_SETTING),
        ("1899-12-31", None, _BAD_ZONE, CalendarErrorCode.TIMEZONE_INVALID),
        ("1899-02-30", None, None, CalendarErrorCode.INVALID_DATETIME),
        ("1899-12-31", None, "Asia/Seoul", CalendarErrorCode.YEAR_OUT_OF_RANGE),
    ],
)
def test_gregorian_to_lunar_error_priority(
    calendar_service: CalendarService,
    value: str,
    settings: Settings,
    zone: str | None,
    code: CalendarErrorCode,
) -> None:
    assert (
        _code(
            lambda: calendar_service.gregorian_to_lunar(
                value, settings=settings, timezone=zone
            )
        )
        is code
    )


@pytest.mark.parametrize(
    ("lunar", "settings", "zone", "code"),
    [
        (
            LunarDateInput(1898, 13, False, 1),
            _BAD_SETTINGS,
            "",
            CalendarErrorCode.TIMEZONE_INVALID,
        ),
        (
            LunarDateInput(1898, 13, False, 1),
            _BAD_SETTINGS,
            None,
            CalendarErrorCode.UNKNOWN_RULE_SETTING,
        ),
        (
            LunarDateInput(1898, 13, False, 1),
            None,
            "Asia/Seoul",
            CalendarErrorCode.INVALID_LUNAR_DATE,
        ),
        (
            LunarDateInput(1899, 1, False, 1),
            {"true_solar_time": "on"},
            "Asia/Seoul",
            CalendarErrorCode.YEAR_OUT_OF_RANGE,
        ),
    ],
)
def test_lunar_to_gregorian_error_priority(
    calendar_service: CalendarService,
    lunar: LunarDateInput,
    settings: Settings,
    zone: str | None,
    code: CalendarErrorCode,
) -> None:
    assert (
        _code(
            lambda: calendar_service.lunar_to_gregorian(
                lunar, settings=settings, timezone=zone
            )
        )
        is code
    )


def test_errors_carry_no_partial_result(calendar_service: CalendarService) -> None:
    """FR-031: an error is raised, never returned alongside a value."""
    with pytest.raises(CalendarError) as caught:
        calendar_service.gregorian_to_lunar("2025-02-30")
    assert dict(caught.value.details) == {}
