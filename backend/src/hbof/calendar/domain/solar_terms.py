"""Solar-term rules: rounding, jie intervals and the 立春 boundary (tasks T098).

FR-006–FR-009; data-model §1.1, §2.5; research R-08.

- Exact instants come from the astronomy adapter; each is rounded half-up to the
  minute (exactly 30.000 s rounds up). The rounded minute is what results show and
  what instants are compared with.
- Intervals are left-closed / right-open on that minute: an instant `t` is at or after
  a term exactly when `t ≥ T_min`, whatever seconds `t` carries (LMT offsets).
- A jie interval runs from one jie to the next; the zhongqi between them never changes
  it, and 大雪 → 小寒 crosses the Gregorian year. 立春 starts the 寅 month and the
  立春 year boundary at the same minute.
- Comparisons use absolute (timezone-aware) instants only (FR-009).
- 「該年立春」 of an instant is the 立春 of its UTC+8 Gregorian year, consistent with
  `lunar_table_basis = utc_plus_8` and independent of the input zone (owner decision
  2026-12-17).

Pure: no I/O, no clock, no time-zone database.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from typing import Final

from hbof.calendar.domain.models import (
    JieInterval,
    SolarTerm,
    SolarTermCode,
    SolarTermKind,
)

_TERMS_PER_YEAR: Final = 24
_MIN_GAP: Final = timedelta(days=14)
_MAX_GAP: Final = timedelta(days=16.5)
_HALF_MINUTE: Final = timedelta(seconds=30)
#: UTC+8: the basis of 「該年立春」, as of the lunar table (FR-014).
_UTC_PLUS_8: Final = timedelta(hours=8)


def _require_aware(instant: datetime) -> None:
    if instant.utcoffset() is None:
        raise ValueError("solar-term comparisons need timezone-aware instants")


def round_to_minute(instant: datetime) -> datetime:
    """Round an aware instant half-up to the minute; the result is in UTC (R-08)."""
    _require_aware(instant)
    shifted = instant.astimezone(UTC) + _HALF_MINUTE
    return shifted.replace(second=0, microsecond=0)


def build_year_terms(exact_instants: Sequence[datetime]) -> tuple[SolarTerm, ...]:
    """The 24 terms of a Gregorian year from their exact instants (小寒 … 冬至).

    Checks the invariants of a year: 24 aware instants, strictly increasing, adjacent
    terms 14–16.5 days apart. A violation is a programming or data error
    (`ValueError`), never a user-input error.
    """
    if len(exact_instants) != _TERMS_PER_YEAR:
        raise ValueError(f"a year has {_TERMS_PER_YEAR} solar terms")
    for instant in exact_instants:
        _require_aware(instant)
    pairs = list(zip(exact_instants, exact_instants[1:], strict=False))
    if any(current <= previous for previous, current in pairs):
        raise ValueError("solar-term instants must be strictly increasing")
    if any(not _MIN_GAP <= later - earlier <= _MAX_GAP for earlier, later in pairs):
        raise ValueError("implausible gap between adjacent solar terms")
    return tuple(
        SolarTerm(
            code=code,
            kind=code.kind,
            longitude_deg=code.longitude_deg,
            instant_utc=round_to_minute(exact),
            instant_utc_exact=exact.astimezone(UTC),
        )
        for code, exact in zip(SolarTermCode, exact_instants, strict=True)
    )


def is_at_or_after(instant: datetime, term: SolarTerm) -> bool:
    """`instant ≥ T_min`: the handover minute itself already counts as after it."""
    _require_aware(instant)
    return instant >= term.instant_utc


def lichun_reference_year(instant: datetime) -> int:
    """The Gregorian year whose 立春 is 「該年立春」 for `instant`: its UTC+8 year.

    Only the absolute instant counts, never the zone it is expressed in (FR-009).
    """
    _require_aware(instant)
    return (instant.astimezone(UTC) + _UTC_PLUS_8).year


def jie_interval_at(terms: Sequence[SolarTerm], instant: datetime) -> JieInterval:
    """The jie interval holding `instant`, from time-ordered consecutive terms.

    `terms` may span several Gregorian years; it must contain the jie before and the
    jie after `instant` (`ValueError` otherwise).
    """
    _require_aware(instant)
    start_index: int | None = None
    for index, term in enumerate(terms):
        if term.kind is SolarTermKind.JIE and is_at_or_after(instant, term):
            start_index = index
    if start_index is None:
        raise ValueError("the given solar terms do not cover the instant")
    following = terms[start_index + 1 :]
    zhongqi = next(
        (term for term in following if term.kind is SolarTermKind.ZHONGQI), None
    )
    end = next((term for term in following if term.kind is SolarTermKind.JIE), None)
    if zhongqi is None or end is None:
        raise ValueError("the given solar terms do not cover the instant")
    start = terms[start_index]
    month_branch = start.code.month_branch
    if month_branch is None:  # a jie always starts a month
        raise ValueError("a jie interval must start with a jie")
    return JieInterval(
        start_jie=start, end_jie=end, month_branch=month_branch, zhongqi=zhongqi
    )
