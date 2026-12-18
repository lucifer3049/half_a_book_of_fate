"""Lunar calendar lookups and authority overrides (FR-010–FR-012; data-model §2.9).

`LunarCalendar` is an immutable, two-way lookup table over the month table produced by
`lunar_builder` (UTC+8 basis, FR-014):

* Gregorian → lunar is total over the table span; dates outside the span raise
  `CAL_YEAR_OUT_OF_RANGE`.
* Lunar → Gregorian validates in the FR-012 order: month 1–12 and day 1–30 syntax
  (`CAL_INVALID_LUNAR_DATE`) → lunar year range, i.e. a complete year in the table
  (`CAL_YEAR_OUT_OF_RANGE`) → existence of the (leap) month and day
  (`CAL_INVALID_LUNAR_DATE`).
* A complete lunar year runs from its 正月初一 up to the next 正月初一; both must be in
  the table.

Authority overrides (OD-03 / OD-04, research R-06) move the start date of one month to
the authoritative date. A month is reported with `source = authority_override` when its
start date or its length comes from an override row: the overridden month itself and
the month before it when that month's length changed. Every row must carry its evidence
(source, url, retrieved_at, reason) and its approval (approved_by, approved_date);
rows missing any of them are rejected at load time.

The override table text is parsed here (pure); reading the packaged file is done by
`hbof.calendar.data.lunar_overrides`, outside the pure domain.

`parse_conversion_date` is the Gregorian input of `gregorian_to_lunar` (SPEC-008,
SPEC-010; research R-10 point 5): a `date` or a strict `YYYY-MM-DD` string, checked here
in the domain so the HTTP router passes the request string through unparsed.
"""

from __future__ import annotations

import bisect
import csv
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from types import MappingProxyType
from typing import Final

from hbof.calendar.domain.errors import CalendarError, CalendarErrorCode
from hbof.calendar.domain.lunar_builder import AstronomicalLunarMonth
from hbof.calendar.domain.models import (
    GanZhi,
    LunarDate,
    LunarDateInput,
    LunarMonth,
    LunarMonthSource,
    LunarTableBasis,
    LunarYearInfo,
    RuleManifest,
)

OVERRIDE_TABLE_COLUMNS: Final = (
    "lunar_year",
    "month",
    "is_leap",
    "start_date",
    "source",
    "url",
    "retrieved_at",
    "reason",
    "approved_by",
    "approved_date",
)
#: First line of the override table file: `# lunar_override_table_version: <version>`.
OVERRIDE_VERSION_PREFIX: Final = "# lunar_override_table_version:"

_REQUIRED_TEXT_FIELDS: Final = ("source", "url", "reason", "approved_by")
_ISO_DATE: Final = re.compile(r"\d{4}-\d{2}-\d{2}")
_YEAR: Final = re.compile(r"\d{4}")
_MONTH: Final = re.compile(r"\d{1,2}")
_BOOLEANS: Final = MappingProxyType({"true": True, "false": False})
_MONTH_LENGTHS: Final = frozenset({29, 30})
_TABLE_BASIS: Final = LunarTableBasis.UTC_PLUS_8
#: `^\d{4}-\d{2}-\d{2}$` with ASCII digits only and no trailing newline (`fullmatch`).
_STRICT_DATE: Final = re.compile(r"(\d{4})-(\d{2})-(\d{2})", re.ASCII)
_THIRTY_DAY_MONTHS: Final = frozenset({4, 6, 9, 11})

type _MonthKey = tuple[int, int, bool]


class LunarTableError(ValueError):
    """The month table is not contiguous or has invalid month lengths."""


class LunarOverrideTableError(ValueError):
    """The authority override table is malformed or cannot be applied."""


@dataclass(frozen=True, slots=True, kw_only=True)
class LunarOverride:
    """One approved override row: the authoritative start date of one month."""

    lunar_year: int
    month: int
    is_leap_month: bool
    start_date: date
    source: str
    url: str
    retrieved_at: date
    reason: str
    approved_by: str
    approved_date: date


@dataclass(frozen=True, slots=True, kw_only=True)
class LunarOverrideTable:
    """The parsed override table; `version` is `lunar_override_table_version`."""

    version: str
    rows: tuple[LunarOverride, ...]


# --- Override table parsing ----------------------------------------------------------


def parse_lunar_overrides(text: str) -> LunarOverrideTable:
    """Parse and validate the override table text (version line, header, rows).

    Raises `LunarOverrideTableError` for a missing or blank version, a header that is
    not exactly `OVERRIDE_TABLE_COLUMNS`, a row of the wrong width, a malformed value,
    a blank evidence or approval field, or a duplicate month.
    """
    lines = text.splitlines()
    if not lines or not lines[0].startswith(OVERRIDE_VERSION_PREFIX):
        raise LunarOverrideTableError("override table: missing version line")
    version = lines[0].removeprefix(OVERRIDE_VERSION_PREFIX).strip()
    if not version:
        raise LunarOverrideTableError("override table: blank version")

    rows = [row for row in csv.reader(lines[1:], strict=True) if row]
    if not rows or tuple(rows[0]) != OVERRIDE_TABLE_COLUMNS:
        raise LunarOverrideTableError("override table: header does not match")

    overrides: list[LunarOverride] = []
    seen: set[_MonthKey] = set()
    for number, row in enumerate(rows[1:], start=1):
        override = _parse_row(number, row)
        key = (override.lunar_year, override.month, override.is_leap_month)
        if key in seen:
            raise LunarOverrideTableError(f"override row {number}: duplicate month")
        seen.add(key)
        overrides.append(override)
    return LunarOverrideTable(version=version, rows=tuple(overrides))


def _parse_row(number: int, row: Sequence[str]) -> LunarOverride:
    if len(row) != len(OVERRIDE_TABLE_COLUMNS):
        raise LunarOverrideTableError(f"override row {number}: wrong number of fields")
    fields: dict[str, str] = {
        column: value.strip()
        for column, value in zip(OVERRIDE_TABLE_COLUMNS, row, strict=True)
    }
    for column in _REQUIRED_TEXT_FIELDS:
        if not fields[column]:
            raise _invalid(number, column)
    if _YEAR.fullmatch(fields["lunar_year"]) is None:
        raise _invalid(number, "lunar_year")
    if _MONTH.fullmatch(fields["month"]) is None or not 1 <= int(fields["month"]) <= 12:
        raise _invalid(number, "month")
    is_leap = _BOOLEANS.get(fields["is_leap"])
    if is_leap is None:
        raise _invalid(number, "is_leap")
    return LunarOverride(
        lunar_year=int(fields["lunar_year"]),
        month=int(fields["month"]),
        is_leap_month=is_leap,
        start_date=_parse_date(number, fields, "start_date"),
        source=fields["source"],
        url=fields["url"],
        retrieved_at=_parse_date(number, fields, "retrieved_at"),
        reason=fields["reason"],
        approved_by=fields["approved_by"],
        approved_date=_parse_date(number, fields, "approved_date"),
    )


def _invalid(number: int, column: str) -> LunarOverrideTableError:
    return LunarOverrideTableError(f"override row {number}: invalid {column}")


def _parse_date(number: int, fields: Mapping[str, str], column: str) -> date:
    """A strict `YYYY-MM-DD` date (no other ISO 8601 forms)."""
    value = fields[column]
    if _ISO_DATE.fullmatch(value) is None:
        raise _invalid(number, column)
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise _invalid(number, column) from None


# --- Gregorian input of the conversion (SPEC-008, SPEC-010) ------------------------


def days_in_gregorian_month(year: int, month: int) -> int:
    """Proleptic Gregorian month length, valid for any year (no `datetime.date`)."""
    if month == 2:
        leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
        return 29 if leap else 28
    return 30 if month in _THIRTY_DAY_MONTHS else 31


def parse_conversion_date(value: object, *, years: range) -> date:
    """A `date`, or a strict `YYYY-MM-DD` string, inside the supported `years`.

    Strings must match `^\\d{4}-\\d{2}-\\d{2}$` (ASCII digits) and name an existing
    Gregorian day, else `CAL_INVALID_DATETIME`: `YYYYMMDD`, ISO week and ordinal dates
    that `date.fromisoformat` accepts are rejected. Month and day are checked before
    the year, so `0000-02-30` is invalid and `0000-01-01` is out of range
    (`CAL_YEAR_OUT_OF_RANGE`, R-10 point 1). A `datetime` (a `date` subclass) or any
    other type is a programming error: `TypeError`.
    """
    if isinstance(value, datetime):
        raise TypeError("expected a date or a YYYY-MM-DD string, not a datetime")
    if isinstance(value, date):
        if value.year not in years:
            raise CalendarError(CalendarErrorCode.YEAR_OUT_OF_RANGE)
        return value
    if not isinstance(value, str):
        raise TypeError("expected a date or a YYYY-MM-DD string")
    match = _STRICT_DATE.fullmatch(value)
    if match is None:
        raise CalendarError(CalendarErrorCode.INVALID_DATETIME)
    year, month, day = (int(part) for part in match.groups())
    if not (1 <= month <= 12 and 1 <= day <= days_in_gregorian_month(year, month)):
        raise CalendarError(CalendarErrorCode.INVALID_DATETIME)
    if year not in years:
        raise CalendarError(CalendarErrorCode.YEAR_OUT_OF_RANGE)
    return date(year, month, day)


# --- The calendar --------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class _Month:
    lunar_year: int
    record: LunarMonth


class LunarCalendar:
    """Immutable two-way lookup over a contiguous lunar month table (UTC+8)."""

    __slots__ = ("_by_key", "_complete_years", "_end", "_months", "_ordinals")

    _months: tuple[_Month, ...]
    _ordinals: tuple[int, ...]
    _end: date
    _by_key: Mapping[_MonthKey, int]
    _complete_years: range

    def __init__(
        self,
        months: Sequence[AstronomicalLunarMonth],
        *,
        overrides: Sequence[LunarOverride] = (),
    ) -> None:
        if not months:
            raise LunarTableError("the lunar month table is empty")
        _require_contiguous(months)
        keys = [(m.lunar_year, m.month, m.is_leap_month) for m in months]
        by_key = {key: index for index, key in enumerate(keys)}
        if len(by_key) != len(keys):
            raise LunarTableError("the lunar month table repeats a month")

        end = months[-1].start_date + timedelta(days=months[-1].days)
        starts = [m.start_date for m in months]
        overridden = [False] * len(months)
        for row in overrides:
            index = by_key.get((row.lunar_year, row.month, row.is_leap_month))
            if index is None:
                raise LunarOverrideTableError("override names a month not in the table")
            starts[index] = row.start_date
            overridden[index] = True
        bounds = [*starts, end]
        days = [(bounds[i + 1] - bounds[i]).days for i in range(len(months))]
        if any(length not in _MONTH_LENGTHS for length in days):
            raise LunarOverrideTableError("overrides leave a month not 29 or 30 days")

        records: list[_Month] = []
        for index, month in enumerate(months):
            from_override = overridden[index] or (
                index + 1 < len(months)
                and overridden[index + 1]
                and days[index] != month.days
            )
            records.append(
                _Month(
                    lunar_year=month.lunar_year,
                    record=LunarMonth(
                        month=month.month,
                        is_leap_month=month.is_leap_month,
                        start_date=starts[index],
                        days=days[index],
                        source=LunarMonthSource.AUTHORITY_OVERRIDE
                        if from_override
                        else LunarMonthSource.ASTRONOMICAL,
                    ),
                )
            )

        self._months = tuple(records)
        self._ordinals = tuple(start.toordinal() for start in starts)
        self._end = end
        self._by_key = MappingProxyType(by_key)
        self._complete_years = _complete_years(by_key)

    # --- Queries ---

    @property
    def complete_years(self) -> range:
        """Lunar years whose 正月初一 and the next 正月初一 are both in the table."""
        return self._complete_years

    def to_lunar(self, gregorian: date) -> LunarDate:
        """The lunar date of a civil date (UTC+8 table, FR-010)."""
        index = self._index_of(gregorian)
        entry = self._months[index]
        return _lunar_date(
            entry.lunar_year,
            entry.record,
            (gregorian - entry.record.start_date).days + 1,
        )

    def month_of(self, gregorian: date) -> LunarMonth:
        """The month record (including its `source`) holding a civil date."""
        return self._months[self._index_of(gregorian)].record

    def to_gregorian(self, lunar_date: LunarDateInput) -> date:
        """The civil date of a lunar date, validated in the FR-012 order."""
        is_leap = _require_bool(lunar_date.is_leap_month)
        if not (1 <= lunar_date.month <= 12 and 1 <= lunar_date.day <= 30):
            raise CalendarError(CalendarErrorCode.INVALID_LUNAR_DATE)
        if lunar_date.year not in self._complete_years:
            raise CalendarError(CalendarErrorCode.YEAR_OUT_OF_RANGE)
        index = self._by_key.get((lunar_date.year, lunar_date.month, is_leap))
        if index is None:
            raise CalendarError(CalendarErrorCode.INVALID_LUNAR_DATE)
        record = self._months[index].record
        if lunar_date.day > record.days:
            raise CalendarError(CalendarErrorCode.INVALID_LUNAR_DATE)
        return record.start_date + timedelta(days=lunar_date.day - 1)

    def year_months(self, lunar_year: int) -> tuple[LunarMonth, ...]:
        """The 12 or 13 months of a complete lunar year, from 正月 on."""
        if lunar_year not in self._complete_years:
            raise CalendarError(CalendarErrorCode.YEAR_OUT_OF_RANGE)
        first = self._by_key[(lunar_year, 1, False)]
        last = self._by_key[(lunar_year + 1, 1, False)]
        return tuple(entry.record for entry in self._months[first:last])

    def year_info(self, lunar_year: int, *, rule: RuleManifest) -> LunarYearInfo:
        """正月初一, leap month and month lengths of a complete lunar year (FR-011)."""
        months = self.year_months(lunar_year)
        leap = [month.month for month in months if month.is_leap_month]
        return LunarYearInfo(
            lunar_year=lunar_year,
            first_day_date=months[0].start_date,
            leap_month=leap[0] if leap else None,
            months=months,
            table_basis=_TABLE_BASIS,
            rule=rule,
        )

    def _index_of(self, gregorian: date) -> int:
        ordinal = gregorian.toordinal()
        if not self._ordinals[0] <= ordinal < self._end.toordinal():
            raise CalendarError(CalendarErrorCode.YEAR_OUT_OF_RANGE)
        return bisect.bisect_right(self._ordinals, ordinal) - 1


def _require_bool(value: object) -> bool:
    if not isinstance(value, bool):
        raise TypeError("is_leap_month must be a bool")
    return value


def _lunar_date(lunar_year: int, month: LunarMonth, day: int) -> LunarDate:
    return LunarDate(
        lunar_year=lunar_year,
        month=month.month,
        is_leap_month=month.is_leap_month,
        day=day,
        table_basis=_TABLE_BASIS,
        year_ganzhi=GanZhi.from_index((lunar_year - 4) % 60),
    )


def _require_contiguous(months: Sequence[AstronomicalLunarMonth]) -> None:
    for month in months:
        if month.days not in _MONTH_LENGTHS:
            raise LunarTableError("a lunar month must be 29 or 30 days long")
    for previous, current in zip(months, months[1:], strict=False):
        if previous.start_date + timedelta(days=previous.days) != current.start_date:
            raise LunarTableError("lunar months must be contiguous")


def _complete_years(by_key: Mapping[_MonthKey, int]) -> range:
    """Years Y with both (Y, 正月) and (Y + 1, 正月) in the table (contiguous)."""
    new_years = {year for year, month, leap in by_key if month == 1 and not leap}
    complete = sorted(year for year in new_years if year + 1 in new_years)
    if not complete:
        raise LunarTableError("the lunar month table holds no complete lunar year")
    if complete != list(range(complete[0], complete[-1] + 1)):
        raise LunarTableError("the complete lunar years are not contiguous")
    for year in complete:
        first, last = by_key[(year, 1, False)], by_key[(year + 1, 1, False)]
        leaps = sum(1 for (y, _, leap) in by_key if y == year and leap)
        if last - first not in (12, 13) or leaps != last - first - 12:
            raise LunarTableError("a lunar year must have 12 months, or 13 with a leap")
    return range(complete[0], complete[-1] + 1)
