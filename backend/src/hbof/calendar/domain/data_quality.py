"""Data-quality grades, clock windows and the standard-time date rule (US3, T123).

FR-021, FR-022; data-model §2.2, §2.3, §2.14; plan R2, R12, R14.

- Grade (data-model §2.2): minute → A, shichen → B, unknown time → C (Gregorian date)
  or D (lunar date). Grades E and F are rejected earlier (`CAL_INSUFFICIENT_INPUT`).
- Clock window: the shichen `[start hour, end hour)` of the civil date (late zi
  `[23:00, 24:00)`, early zi `[00:00, 01:00)`) for grade B, the whole civil day for C/D.
- Window = the set of real instants whose clock reading lies in the clock window
  (plan R2). Skipped readings produce no instant, repeated readings produce two. The
  set is a tuple of `OffsetSpan`s — half-open UTC intervals that each keep one offset
  — and is never replaced by its bounds (plan R14).
- Date rule (data-model §2.14): each instant `t` becomes local standard time
  `s(t) = t + standard_offset(t)`; `j(t)` is the date of `s(t)` and `e(t)` applies
  `late_zi_day`. Grades C and D count the input day's late zi `[D 23:00, D+1 00:00)` as
  day D (`e(t) = D`); with `advance` that segment raises `LATE_ZI_ADVANCE_POSSIBLE`.

The sets are computed per shichen piece of the standard-time intervals (at most 14
pieces per span), never minute by minute. Pure: no time zones, no clock.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, time, timedelta
from typing import Final

from hbof.calendar.domain.models import (
    CalendarRuleSettings,
    DataQualityGrade,
    InputCalendar,
    LateZiDay,
    MinuteTime,
    ShichenCode,
    ShichenTime,
    TimeInput,
    UnknownTime,
)
from hbof.calendar.domain.shichen import shichen_of

_ONE_DAY: Final = timedelta(days=1)
_ONE_HOUR: Final = timedelta(hours=1)
#: Hours at which a shichen starts (0 = early zi, 23 = late zi).
_SHICHEN_START_HOURS: Final = frozenset({0, 1, 3, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23})


@dataclass(frozen=True, slots=True, kw_only=True)
class OffsetSpan:
    """Instants `[start_utc, end_utc)` sharing one UTC offset and DST state.

    `standard_offset` follows plan R3-06: `utc_offset − dst` when `dst > 0`, otherwise
    `utc_offset` (a negative `dst`, e.g. Europe/Dublin winter, is standard time).
    """

    start_utc: datetime
    end_utc: datetime
    utc_offset: timedelta
    standard_offset: timedelta
    is_dst: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class WindowDates:
    """What the standard-time readings of a window determine (data-model §2.14)."""

    judgment_dates: frozenset[date]
    effective_dates: frozenset[date]
    late_zi_advanced: frozenset[bool]
    #: `(j(t), shichen of s(t))` pairs; one pair ⇔ the grade-B shichen is unique.
    shichen: frozenset[tuple[date, ShichenCode]]
    #: The earliest standard reading of the window (a representative of its shichen).
    first_standard_local: datetime
    late_zi_advance_possible: bool


def grade_of(calendar: InputCalendar, clock: TimeInput) -> DataQualityGrade:
    """data-model §2.2 for complete dates."""
    if isinstance(clock, MinuteTime):
        return DataQualityGrade.A
    if isinstance(clock, ShichenTime):
        return DataQualityGrade.B
    if calendar is InputCalendar.GREGORIAN:
        return DataQualityGrade.C
    return DataQualityGrade.D


def clock_window(
    civil: date, clock: ShichenTime | UnknownTime
) -> tuple[datetime, datetime]:
    """The naive clock readings `[start, end)` of a grade B/C/D input (plan R2).

    `clock.zi_part` of a zi input is already validated (`early` / `late`).
    """
    midnight = datetime.combine(civil, time())
    if isinstance(clock, UnknownTime):
        return midnight, midnight + _ONE_DAY
    if clock.branch == 0:
        if clock.zi_part == "late":
            return midnight + timedelta(hours=23), midnight + _ONE_DAY
        return midnight, midnight + _ONE_HOUR
    start = midnight + timedelta(hours=2 * clock.branch - 1)
    return start, start + 2 * _ONE_HOUR


def window_spans(
    clock_start: datetime, clock_end: datetime, periods: Sequence[OffsetSpan]
) -> tuple[OffsetSpan, ...]:
    """The instants whose clock reading lies in `[clock_start, clock_end)`.

    `periods` are time-ordered spans of constant offset. In a period with offset `o`
    the reading of `t` is `t + o`, so the period contributes
    `[max(a, clock_start − o), min(b, clock_end − o))` when that is non-empty.
    """
    spans: list[OffsetSpan] = []
    for period in periods:
        first = (clock_start - period.utc_offset).replace(tzinfo=UTC)
        last = (clock_end - period.utc_offset).replace(tzinfo=UTC)
        start = max(period.start_utc, first)
        end = min(period.end_utc, last)
        if start < end:
            spans.append(replace(period, start_utc=start, end_utc=end))
    return tuple(spans)


def clip(
    spans: Sequence[OffsetSpan], start: datetime | None, end: datetime | None
) -> tuple[OffsetSpan, ...]:
    """The part of the instant set inside `[start, end)` (`None`: unbounded)."""
    clipped: list[OffsetSpan] = []
    for span in spans:
        lower = span.start_utc if start is None else max(span.start_utc, start)
        upper = span.end_utc if end is None else min(span.end_utc, end)
        if lower < upper:
            clipped.append(replace(span, start_utc=lower, end_utc=upper))
    return tuple(clipped)


def _next_shichen_start(moment: datetime) -> datetime:
    """The first shichen start strictly after `moment` (naive local time)."""
    candidate = moment.replace(minute=0, second=0, microsecond=0) + _ONE_HOUR
    while candidate.hour not in _SHICHEN_START_HOURS:
        candidate += _ONE_HOUR
    return candidate


def _standard_pieces(spans: Sequence[OffsetSpan]) -> Iterator[datetime]:
    """The start of every piece of the standard-time intervals within one shichen."""
    for span in spans:
        cursor = span.start_utc.replace(tzinfo=None) + span.standard_offset
        end = span.end_utc.replace(tzinfo=None) + span.standard_offset
        while cursor < end:
            yield cursor
            cursor = _next_shichen_start(cursor)


def window_dates(
    spans: Sequence[OffsetSpan],
    *,
    settings: CalendarRuleSettings,
    convention_day: date | None,
) -> WindowDates:
    """`{j(t)}`, `{e(t)}` and the shichen of a non-empty instant set (§2.14).

    `convention_day` is the input civil date D for grades C and D (its late zi counts
    as D) and `None` for grade B.
    """
    advance = settings.late_zi_day is LateZiDay.ADVANCE
    judgment: set[date] = set()
    effective: set[date] = set()
    advanced: set[bool] = set()
    shichen: set[tuple[date, ShichenCode]] = set()
    possible = False
    first: datetime | None = None
    for piece in _standard_pieces(spans):
        first = piece if first is None else min(first, piece)
        day = piece.date()
        code = shichen_of(piece)
        judgment.add(day)
        shichen.add((day, code))
        if code is not ShichenCode.LATE_ZI:
            effective.add(day)
            advanced.add(False)
        elif day == convention_day:
            effective.add(day)
            advanced.add(False)
            possible = possible or advance
        else:
            effective.add(day + _ONE_DAY if advance else day)
            advanced.add(advance)
    if first is None:
        raise ValueError("a window must hold at least one instant")
    return WindowDates(
        judgment_dates=frozenset(judgment),
        effective_dates=frozenset(effective),
        late_zi_advanced=frozenset(advanced),
        shichen=frozenset(shichen),
        first_standard_local=first,
        late_zi_advance_possible=possible,
    )
