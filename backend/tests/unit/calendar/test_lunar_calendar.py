"""Lunar calendar lookups on a synthetic month table (tasks T054; FR-010–FR-012).

The table below is synthetic input (not the real calendar): lunar year 2000 months
11–12, the complete years 2001 (閏四月, 13 months) and 2002 (12 months), and 2003
months 1–2.
Only 2001 and 2002 are complete years: 2000 has no 正月 in the table and 2003 has no
following 正月. Expected values are literal and follow directly from the table.

Also covered: FR-012 validation order (syntax → year range → existence), authority
override application (`source = authority_override`) and override table loading, where a
row missing any evidence or approval field is rejected (research R-06 governance).
"""

from __future__ import annotations

import datetime as dt
from datetime import date, timedelta
from typing import cast

import pytest

from hbof.calendar.data.lunar_overrides import read_lunar_overrides_text
from hbof.calendar.domain.errors import CalendarError, CalendarErrorCode
from hbof.calendar.domain.lunar_builder import AstronomicalLunarMonth
from hbof.calendar.domain.lunar_calendar import (
    OVERRIDE_TABLE_COLUMNS,
    LunarCalendar,
    LunarOverride,
    LunarOverrideTableError,
    LunarTableError,
    parse_lunar_overrides,
)
from hbof.calendar.domain.models import (
    EphemerisManifest,
    GanZhi,
    LunarDate,
    LunarDateInput,
    LunarMonth,
    LunarMonthSource,
    LunarTableBasis,
    RuleManifest,
)

TABLE: tuple[tuple[int, int, bool, date, int], ...] = (
    (2000, 11, False, date(2000, 12, 26), 30),
    (2000, 12, False, date(2001, 1, 25), 29),
    (2001, 1, False, date(2001, 2, 23), 30),
    (2001, 2, False, date(2001, 3, 25), 29),
    (2001, 3, False, date(2001, 4, 23), 30),
    (2001, 4, False, date(2001, 5, 23), 29),
    (2001, 4, True, date(2001, 6, 21), 30),
    (2001, 5, False, date(2001, 7, 21), 29),
    (2001, 6, False, date(2001, 8, 19), 30),
    (2001, 7, False, date(2001, 9, 18), 29),
    (2001, 8, False, date(2001, 10, 17), 30),
    (2001, 9, False, date(2001, 11, 16), 29),
    (2001, 10, False, date(2001, 12, 15), 30),
    (2001, 11, False, date(2002, 1, 14), 29),
    (2001, 12, False, date(2002, 2, 12), 30),
    (2002, 1, False, date(2002, 3, 14), 29),
    (2002, 2, False, date(2002, 4, 12), 30),
    (2002, 3, False, date(2002, 5, 12), 29),
    (2002, 4, False, date(2002, 6, 10), 30),
    (2002, 5, False, date(2002, 7, 10), 29),
    (2002, 6, False, date(2002, 8, 8), 30),
    (2002, 7, False, date(2002, 9, 7), 29),
    (2002, 8, False, date(2002, 10, 6), 30),
    (2002, 9, False, date(2002, 11, 5), 29),
    (2002, 10, False, date(2002, 12, 4), 30),
    (2002, 11, False, date(2003, 1, 3), 29),
    (2002, 12, False, date(2003, 2, 1), 30),
    (2003, 1, False, date(2003, 3, 3), 29),
    (2003, 2, False, date(2003, 4, 1), 30),
)
TABLE_END = date(2003, 5, 1)  # first day after the table

RULE = RuleManifest(
    calendar_rule_version="1.0.0",
    version_summary_code=(
        "1.0.0|YB:LICHUN|LZ:ADVANCE|LZS:FOLLOW_DAY_PILLAR|TST:OFF|LT:UTC8"
    ),
    sensitivity_window_minutes=30,
    tzdb_version="test-tzdb",
    ephemeris=EphemerisManifest(name="DE440s", sha256="0" * 64),
    astronomy_engine="test-engine",
    time_scale_policy="UT1<1972|UTC|UTC_FROZEN_TAI-37",
    lunar_override_table_version="test-overrides@1",
)

HEADER = ",".join(OVERRIDE_TABLE_COLUMNS)
VERSION_LINE = "# lunar_override_table_version: test-1"
GOOD_ROW = {
    "lunar_year": "2001",
    "month": "4",
    "is_leap": "false",
    "start_date": "2001-05-22",
    "source": "synthetic authority table",
    "url": "https://example.invalid/synthetic",
    "retrieved_at": "2026-12-16",
    "reason": "synthetic test row",
    "approved_by": "synthetic approver",
    "approved_date": "2026-12-16",
}


def months() -> tuple[AstronomicalLunarMonth, ...]:
    return tuple(
        AstronomicalLunarMonth(
            lunar_year=year,
            month=month,
            is_leap_month=leap,
            start_date=start,
            days=days,
        )
        for year, month, leap, start, days in TABLE
    )


@pytest.fixture
def calendar() -> LunarCalendar:
    return LunarCalendar(months())


def lunar(year: int, month: int, leap: bool, day: int) -> LunarDate:
    return LunarDate(
        lunar_year=year,
        month=month,
        is_leap_month=leap,
        day=day,
        table_basis=LunarTableBasis.UTC_PLUS_8,
        year_ganzhi=GanZhi.from_index((year - 4) % 60),
    )


def override_text(*rows: dict[str, str]) -> str:
    lines = [VERSION_LINE, HEADER]
    lines.extend(
        ",".join(row[column] for column in OVERRIDE_TABLE_COLUMNS) for row in rows
    )
    return "\n".join(lines) + "\n"


def assert_error(
    code: CalendarErrorCode, excinfo: pytest.ExceptionInfo[CalendarError]
) -> None:
    assert excinfo.value.code is code


# --- Gregorian → lunar -----------------------------------------------------------


@pytest.mark.parametrize(
    ("gregorian", "expected"),
    [
        (date(2000, 12, 26), (2000, 11, False, 1)),  # first day of the table
        (date(2001, 2, 22), (2000, 12, False, 29)),  # 除夕 of lunar 2000 (29-day month)
        (date(2001, 2, 23), (2001, 1, False, 1)),  # 正月初一 2001
        (date(2001, 6, 20), (2001, 4, False, 29)),  # last day of 四月
        (date(2001, 6, 21), (2001, 4, True, 1)),  # 閏四月初一
        (date(2001, 7, 20), (2001, 4, True, 30)),  # 閏四月三十
        (date(2001, 7, 21), (2001, 5, False, 1)),
        (date(2002, 3, 13), (2001, 12, False, 30)),  # 除夕 of lunar 2001 (30-day month)
        (date(2002, 3, 14), (2002, 1, False, 1)),
        (date(2003, 4, 30), (2003, 2, False, 30)),  # last day of the table
    ],
)
def test_gregorian_to_lunar(
    calendar: LunarCalendar, gregorian: date, expected: tuple[int, int, bool, int]
) -> None:
    assert calendar.to_lunar(gregorian) == lunar(*expected)


def test_lunar_date_carries_year_ganzhi_and_basis(calendar: LunarCalendar) -> None:
    result = calendar.to_lunar(date(2001, 6, 21))
    # (2001 − 4) mod 60 = 17 → 辛巳 (辛 = stem 7, 巳 = branch 5).
    assert result.year_ganzhi == GanZhi(stem=7, branch=5, index=17)
    assert result.table_basis is LunarTableBasis.UTC_PLUS_8


@pytest.mark.parametrize("gregorian", [date(2000, 12, 25), TABLE_END])
def test_dates_outside_the_table_are_out_of_range(
    calendar: LunarCalendar, gregorian: date
) -> None:
    with pytest.raises(CalendarError) as excinfo:
        calendar.to_lunar(gregorian)
    assert_error(CalendarErrorCode.YEAR_OUT_OF_RANGE, excinfo)


def test_month_of_returns_the_month_record(calendar: LunarCalendar) -> None:
    assert calendar.month_of(date(2001, 7, 1)) == LunarMonth(
        month=4,
        is_leap_month=True,
        start_date=date(2001, 6, 21),
        days=30,
        source=LunarMonthSource.ASTRONOMICAL,
    )


# --- Lunar → Gregorian -----------------------------------------------------------


@pytest.mark.parametrize(
    ("lunar_parts", "expected"),
    [
        ((2001, 1, False, 1), date(2001, 2, 23)),
        ((2001, 4, False, 29), date(2001, 6, 20)),
        ((2001, 4, True, 1), date(2001, 6, 21)),
        ((2001, 4, True, 30), date(2001, 7, 20)),
        ((2001, 12, False, 30), date(2002, 3, 13)),
        ((2002, 12, False, 30), date(2003, 3, 2)),
    ],
)
def test_lunar_to_gregorian(
    calendar: LunarCalendar,
    lunar_parts: tuple[int, int, bool, int],
    expected: date,
) -> None:
    assert calendar.to_gregorian(LunarDateInput(*lunar_parts)) == expected


def test_round_trip_over_the_whole_table(calendar: LunarCalendar) -> None:
    day = TABLE[0][3]
    count = 0
    while day < TABLE_END:
        result = calendar.to_lunar(day)
        if result.lunar_year in (2001, 2002):
            back = calendar.to_gregorian(
                LunarDateInput(
                    result.lunar_year, result.month, result.is_leap_month, result.day
                )
            )
            assert back == day
            count += 1
        day += timedelta(days=1)
    # 2001: 384 days (2001-02-23 … 2002-03-13); 2002: 354 days (… 2003-03-02).
    assert count == 384 + 354


def test_every_valid_lunar_date_round_trips(calendar: LunarCalendar) -> None:
    for year in (2001, 2002):
        for record in calendar.year_months(year):
            for day in range(1, record.days + 1):
                parts = LunarDateInput(year, record.month, record.is_leap_month, day)
                gregorian = calendar.to_gregorian(parts)
                assert calendar.to_lunar(gregorian) == lunar(
                    year, record.month, record.is_leap_month, day
                )


# --- Invalid lunar dates (FR-012) ------------------------------------------------


@pytest.mark.parametrize(
    "lunar_parts",
    [
        (2002, 4, True, 1),  # 2002 has no 閏四月
        (2001, 5, True, 1),  # 2001's leap month is 四月, not 五月
        (2001, 2, False, 30),  # 二月 2001 is a 29-day month
        (2001, 4, False, 30),  # 四月 2001 has 29 days (閏四月 has 30)
        (2001, 0, False, 1),
        (2001, 13, False, 1),
        (2001, 1, False, 0),
        (2001, 1, False, 31),
    ],
)
def test_nonexistent_lunar_dates_are_rejected(
    calendar: LunarCalendar, lunar_parts: tuple[int, int, bool, int]
) -> None:
    with pytest.raises(CalendarError) as excinfo:
        calendar.to_gregorian(LunarDateInput(*lunar_parts))
    assert_error(CalendarErrorCode.INVALID_LUNAR_DATE, excinfo)


@pytest.mark.parametrize("year", [1999, 2000, 2003, 2004])
def test_incomplete_or_missing_lunar_years_are_out_of_range(
    calendar: LunarCalendar, year: int
) -> None:
    with pytest.raises(CalendarError) as excinfo:
        calendar.to_gregorian(LunarDateInput(year, 1, False, 1))
    assert_error(CalendarErrorCode.YEAR_OUT_OF_RANGE, excinfo)


@pytest.mark.parametrize(
    "lunar_parts", [(1800, 13, False, 1), (1800, 1, False, 31), (1800, 0, True, 0)]
)
def test_syntax_errors_take_precedence_over_year_range(
    calendar: LunarCalendar, lunar_parts: tuple[int, int, bool, int]
) -> None:
    with pytest.raises(CalendarError) as excinfo:
        calendar.to_gregorian(LunarDateInput(*lunar_parts))
    assert_error(CalendarErrorCode.INVALID_LUNAR_DATE, excinfo)


def test_year_range_takes_precedence_over_existence(calendar: LunarCalendar) -> None:
    # 1800 is out of range; whether its 閏四月 exists is never looked at.
    with pytest.raises(CalendarError) as excinfo:
        calendar.to_gregorian(LunarDateInput(1800, 4, True, 30))
    assert_error(CalendarErrorCode.YEAR_OUT_OF_RANGE, excinfo)


def test_is_leap_month_must_be_a_bool(calendar: LunarCalendar) -> None:
    with pytest.raises(TypeError):
        calendar.to_gregorian(LunarDateInput(2001, 4, cast(bool, 1), 1))


# --- Year information (FR-011) ---------------------------------------------------


def test_year_info_for_a_leap_year(calendar: LunarCalendar) -> None:
    info = calendar.year_info(2001, rule=RULE)
    assert info.lunar_year == 2001
    assert info.first_day_date == date(2001, 2, 23)
    assert info.leap_month == 4
    assert info.table_basis is LunarTableBasis.UTC_PLUS_8
    assert info.rule == RULE
    assert [(m.month, m.is_leap_month, m.start_date, m.days) for m in info.months] == [
        (1, False, date(2001, 2, 23), 30),
        (2, False, date(2001, 3, 25), 29),
        (3, False, date(2001, 4, 23), 30),
        (4, False, date(2001, 5, 23), 29),
        (4, True, date(2001, 6, 21), 30),
        (5, False, date(2001, 7, 21), 29),
        (6, False, date(2001, 8, 19), 30),
        (7, False, date(2001, 9, 18), 29),
        (8, False, date(2001, 10, 17), 30),
        (9, False, date(2001, 11, 16), 29),
        (10, False, date(2001, 12, 15), 30),
        (11, False, date(2002, 1, 14), 29),
        (12, False, date(2002, 2, 12), 30),
    ]
    assert {m.source for m in info.months} == {LunarMonthSource.ASTRONOMICAL}


def test_year_info_for_a_common_year(calendar: LunarCalendar) -> None:
    info = calendar.year_info(2002, rule=RULE)
    assert info.first_day_date == date(2002, 3, 14)
    assert info.leap_month is None
    assert [m.month for m in info.months] == list(range(1, 13))
    assert [m.days for m in info.months] == [29, 30] * 6


@pytest.mark.parametrize("year", [2000, 2003])
def test_year_info_requires_a_complete_year(calendar: LunarCalendar, year: int) -> None:
    with pytest.raises(CalendarError) as excinfo:
        calendar.year_info(year, rule=RULE)
    assert_error(CalendarErrorCode.YEAR_OUT_OF_RANGE, excinfo)


def test_complete_years(calendar: LunarCalendar) -> None:
    assert calendar.complete_years == range(2001, 2003)


# --- Table validation ------------------------------------------------------------


def test_month_tables_must_be_contiguous() -> None:
    broken = list(months())
    broken[5] = AstronomicalLunarMonth(
        lunar_year=2001,
        month=4,
        is_leap_month=False,
        start_date=date(2001, 5, 24),  # one day after the end of 三月
        days=28,
    )
    with pytest.raises(LunarTableError):
        LunarCalendar(broken)


# --- Authority overrides ---------------------------------------------------------


def test_override_moves_a_month_start_and_marks_its_source() -> None:
    table = parse_lunar_overrides(override_text(GOOD_ROW))
    calendar = LunarCalendar(months(), overrides=table.rows)
    # 四月 2001 now starts on 2001-05-22 (was 05-23); 三月 shrinks from 30 to 29 days.
    assert calendar.to_lunar(date(2001, 5, 22)) == lunar(2001, 4, False, 1)
    assert calendar.to_gregorian(LunarDateInput(2001, 4, False, 30)) == date(
        2001, 6, 20
    )
    info = calendar.year_info(2001, rule=RULE)
    by_key = {(m.month, m.is_leap_month): m for m in info.months}
    assert by_key[(4, False)] == LunarMonth(
        month=4,
        is_leap_month=False,
        start_date=date(2001, 5, 22),
        days=30,
        source=LunarMonthSource.AUTHORITY_OVERRIDE,
    )
    # 三月's length now comes from the override as well.
    assert by_key[(3, False)].days == 29
    assert by_key[(3, False)].source is LunarMonthSource.AUTHORITY_OVERRIDE
    untouched = [m for key, m in by_key.items() if key not in {(3, False), (4, False)}]
    assert {m.source for m in untouched} == {LunarMonthSource.ASTRONOMICAL}
    assert calendar.month_of(date(2001, 6, 1)).source is (
        LunarMonthSource.AUTHORITY_OVERRIDE
    )


def test_override_that_breaks_month_lengths_is_rejected() -> None:
    # Moving 三月 one day earlier would leave 二月 (29 days) with 28 days.
    row = GOOD_ROW | {"month": "3", "start_date": "2001-04-22"}
    table = parse_lunar_overrides(override_text(row))
    with pytest.raises(LunarOverrideTableError):
        LunarCalendar(months(), overrides=table.rows)


def test_override_for_a_month_not_in_the_table_is_rejected() -> None:
    row = GOOD_ROW | {"lunar_year": "2002", "is_leap": "true"}
    table = parse_lunar_overrides(override_text(row))
    with pytest.raises(LunarOverrideTableError):
        LunarCalendar(months(), overrides=table.rows)


def test_parse_returns_version_and_typed_rows() -> None:
    table = parse_lunar_overrides(override_text(GOOD_ROW))
    assert table.version == "test-1"
    assert table.rows == (
        LunarOverride(
            lunar_year=2001,
            month=4,
            is_leap_month=False,
            start_date=date(2001, 5, 22),
            source="synthetic authority table",
            url="https://example.invalid/synthetic",
            retrieved_at=dt.date(2026, 12, 16),
            reason="synthetic test row",
            approved_by="synthetic approver",
            approved_date=dt.date(2026, 12, 16),
        ),
    )


def test_header_only_table_is_valid_and_empty() -> None:
    table = parse_lunar_overrides(override_text())
    assert table.version == "test-1"
    assert table.rows == ()


@pytest.mark.parametrize(
    "field",
    ["source", "url", "retrieved_at", "reason", "approved_by", "approved_date"],
)
@pytest.mark.parametrize("blank", ["", "   "])
def test_rows_missing_evidence_or_approval_are_rejected(field: str, blank: str) -> None:
    with pytest.raises(LunarOverrideTableError):
        parse_lunar_overrides(override_text(GOOD_ROW | {field: blank}))


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("lunar_year", "twenty"),
        ("month", "13"),
        ("month", "0"),
        ("is_leap", "yes"),
        ("start_date", "2001/05/22"),
        ("retrieved_at", "2026-13-01"),
        ("approved_date", "20261216"),
    ],
)
def test_rows_with_malformed_values_are_rejected(field: str, value: str) -> None:
    with pytest.raises(LunarOverrideTableError):
        parse_lunar_overrides(override_text(GOOD_ROW | {field: value}))


def test_duplicate_override_rows_are_rejected() -> None:
    with pytest.raises(LunarOverrideTableError):
        parse_lunar_overrides(override_text(GOOD_ROW, GOOD_ROW))


@pytest.mark.parametrize(
    "text",
    [
        "",  # no version marker, no header
        HEADER + "\n",  # header without version marker
        VERSION_LINE + "\n",  # version marker without header
        "# lunar_override_table_version:\n" + HEADER + "\n",  # empty version
        VERSION_LINE + "\n" + HEADER.replace("approved_by,", "") + "\n",
        VERSION_LINE + "\n" + HEADER + ",extra\n",
    ],
    ids=[
        "empty",
        "no-version",
        "no-header",
        "blank-version",
        "missing-column",
        "extra-column",
    ],
)
def test_malformed_tables_are_rejected(text: str) -> None:
    with pytest.raises(LunarOverrideTableError):
        parse_lunar_overrides(text)


def test_short_rows_are_rejected() -> None:
    text = override_text() + "2001,4,false,2001-05-22\n"
    with pytest.raises(LunarOverrideTableError):
        parse_lunar_overrides(text)


def test_packaged_override_table_loads() -> None:
    table = parse_lunar_overrides(read_lunar_overrides_text())
    assert table.version != ""
    for row in table.rows:
        assert row.approved_by.strip() != ""
