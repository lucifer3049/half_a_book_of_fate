"""Lunar month table builder (GB/T 33661-2017; research R-06; FR-011).

A pure function from exact astronomical instants to the computed (astronomical) month
table; authority overrides are applied later by `lunar_calendar`. Rules, as summarized
in research R-06 and `li-fa-he-xin.md` §2.2:

1. Days are UTC+8 civil days (midnight UTC+8 is the day boundary).
2. The day holding a new moon's **exact** instant is day 1 of a month. Instants are
   never rounded to the minute first (rounding is only for output and for comparing a
   birth moment with a solar term, FR-006).
3. The month holding the winter solstice (冬至, 270°) is month 11.
4. When 13 months run from one month 11 up to (not including) the next, the first
   month without a principal term (中氣) is the leap month and repeats the previous
   month's number. 中氣 are also placed by the UTC+8 date of their exact instant.
5. A month's length (29 or 30 days) is the day difference of adjacent new-moon dates.

The lunar year of a month is the Gregorian year in which its 正月初一 falls; months 11
and 12 (and a leap month 11 or 12) before a 正月 belong to the previous lunar year.

Only complete winter-solstice spans are emitted: from the first month 11 up to the last
month 11 (exclusive). The caller supplies events with enough margin (the service builds
1899–2100 from the 1898 to the 2101 winter solstices).
"""

from __future__ import annotations

import bisect
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Final

#: UTC+8, the basis of the lunar table (`lunar_table_basis = utc_plus_8`, FR-014).
_UTC_PLUS_8: Final = timedelta(hours=8)
_DONGZHI_DEG: Final = 270
_MONTH_LENGTHS: Final = frozenset({29, 30})
_SPAN_LENGTHS: Final = frozenset({12, 13})


class LunarBuildError(ValueError):
    """The astronomical events cannot form a valid lunar month table."""


def _require_aware(instant: datetime) -> None:
    if instant.tzinfo is None or instant.utcoffset() is None:
        raise ValueError("instant must be a timezone-aware datetime")


def _is_zhongqi_longitude(value: object) -> bool:
    """0, 30, …, 330 as a plain `int` (`bool` is rejected, SPEC-010)."""
    return (
        isinstance(value, int)
        and not isinstance(value, bool)
        and 0 <= value < 360
        and value % 30 == 0
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class PrincipalTermInstant:
    """An exact principal term (中氣) instant: longitude 0, 30, …, 330 degrees."""

    longitude_deg: int
    instant_utc: datetime

    def __post_init__(self) -> None:
        if not _is_zhongqi_longitude(self.longitude_deg):
            raise ValueError("a principal term longitude is a multiple of 30 in 0..330")
        _require_aware(self.instant_utc)


@dataclass(frozen=True, slots=True, kw_only=True)
class AstronomicalLunarMonth:
    """One month of the computed table, before authority overrides."""

    lunar_year: int
    month: int
    is_leap_month: bool
    start_date: date
    days: int


def utc8_civil_date(instant: datetime) -> date:
    """The UTC+8 civil date holding an exact, timezone-aware instant."""
    _require_aware(instant)
    return (instant.astimezone(UTC) + _UTC_PLUS_8).date()


def build_lunar_months(
    *,
    new_moons_utc: Sequence[datetime],
    principal_terms: Sequence[PrincipalTermInstant],
) -> tuple[AstronomicalLunarMonth, ...]:
    """Number the months between consecutive winter-solstice months.

    Raises `LunarBuildError` when the events are out of order, a principal term is
    missing, a month is not 29 or 30 days long, a span is not 12 or 13 months, or no
    complete span is covered.
    """
    starts = _month_starts(new_moons_utc)
    term_dates = _principal_term_dates(principal_terms)

    # Number of 中氣 in each month [starts[i], starts[i + 1]) and the 冬至 months.
    month_count = len(starts) - 1
    zhongqi_count = [0] * month_count
    dongzhi_months: list[int] = []
    ordinals = [start.toordinal() for start in starts]
    for longitude, day in term_dates:
        index = bisect.bisect_right(ordinals, day.toordinal()) - 1
        if not 0 <= index < month_count:
            continue  # outside the months covered by the new moons
        zhongqi_count[index] += 1
        if longitude == _DONGZHI_DEG:
            dongzhi_months.append(index)
    # Both 冬至 of every span are present and the terms are gap-free (checked above),
    # so every 中氣 of the months in between is present too.
    if len(dongzhi_months) < 2:
        raise LunarBuildError("the events do not cover a complete winter-solstice span")

    months: list[AstronomicalLunarMonth] = []
    for first, last in zip(dongzhi_months, dongzhi_months[1:], strict=False):
        months.extend(_number_span(starts, zhongqi_count, first, last))
    return tuple(months)


def _month_starts(new_moons_utc: Sequence[datetime]) -> list[date]:
    starts = [utc8_civil_date(instant) for instant in new_moons_utc]
    for previous, current in zip(starts, starts[1:], strict=False):
        if (current - previous).days not in _MONTH_LENGTHS:
            raise LunarBuildError(
                "adjacent new-moon dates must be 29 or 30 days apart, in time order"
            )
    return starts


def _principal_term_dates(
    principal_terms: Sequence[PrincipalTermInstant],
) -> list[tuple[int, date]]:
    for previous, current in zip(principal_terms, principal_terms[1:], strict=False):
        if (
            current.instant_utc <= previous.instant_utc
            or (current.longitude_deg - previous.longitude_deg) % 360 != 30
        ):
            raise LunarBuildError(
                "principal terms must be consecutive (30 degrees apart), in time order"
            )
    return [
        (term.longitude_deg, utc8_civil_date(term.instant_utc))
        for term in principal_terms
    ]


def _number_span(
    starts: Sequence[date], zhongqi_count: Sequence[int], first: int, last: int
) -> list[AstronomicalLunarMonth]:
    """Months `first` (holding 冬至, month 11) up to `last` (the next month 11)."""
    length = last - first
    if length not in _SPAN_LENGTHS:
        raise LunarBuildError("a winter-solstice span must have 12 or 13 months")
    leap_index: int | None = None
    if length == 13:
        leap_index = next(
            (i for i in range(first + 1, last) if zhongqi_count[i] == 0), None
        )
        if leap_index is None:
            raise LunarBuildError(
                "a 13-month span has no month without a principal term"
            )

    numbered: list[tuple[int, int, bool]] = []  # (index, month, is_leap)
    month = 11
    for index in range(first, last):
        if index == leap_index:
            numbered.append((index, month, True))
            continue
        if index != first:
            month = month % 12 + 1
        numbered.append((index, month, False))

    new_year_index = next(index for index, m, leap in numbered if m == 1 and not leap)
    new_year = starts[new_year_index].year
    return [
        AstronomicalLunarMonth(
            lunar_year=new_year - 1 if index < new_year_index else new_year,
            month=m,
            is_leap_month=leap,
            start_date=starts[index],
            days=(starts[index + 1] - starts[index]).days,
        )
        for index, m, leap in numbered
    ]
