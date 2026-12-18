"""T092: jie intervals and 立春 one minute around reference handovers (US1 #3, #4).

SC-001; FR-007–FR-009; research R-08 (rounding ambiguity, plan TD-6); plan R3-14.

Scope: the SC-001 sample of `solar_terms.csv` (T043, `sc001_sample = true`: 23 years ×
12 jie + 12 zhongqi) and the range end points 1899 大雪 and 2101 小寒. Queries go
through the real service as grade-A clock times in the `UTC` zone, so the clock reading
is the absolute instant.

The reference minute T is the fixture's, never the system's own result:

- Non-ambiguous rows (`rounding_ambiguous = false`): T−1 and T+1 lie in adjacent jie
  intervals, `t == T` already belongs to the new interval, 立春 switches
  `is_after_lichun` at the same minute, and the system's handover minute equals T.
- Ambiguous rows (寿星 seconds within 30 ± 5): `T_low − 1` is before the handover,
  `T_high + 1` after it, and the system's handover minute is T_low or T_high.
- Zhongqi rows: the interval is the same on both sides.

The count and ratio of ambiguous rows in the sample are reported as a warning (the
full 1900–2100 ratio comes from US2 T107 / T114).

Also: the reference 立春 is the 立春 of the instant's UTC+8 year (owner decision
2026-12-17), including at the range ends 1900-01-01 00:00 and 2100-12-31 23:59.
"""

from __future__ import annotations

import warnings
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest

from hbof.calendar import (
    BirthMomentInput,
    CalendarResult,
    CalendarService,
    GregorianDateParts,
    JieInterval,
    MinuteTime,
)
from tests.reference._fixtures import SolarTermRow, solar_terms

pytestmark = pytest.mark.reference

MINUTE = timedelta(minutes=1)


def local(
    year: int, month: int, day: int, hour: int = 0, minute: int = 0, second: int = 0
) -> datetime:
    """A naive local date-time (a clock reading, or a local standard time)."""
    return datetime.combine(date(year, month, day), time(hour, minute, second))


class BoundaryReport(UserWarning):
    """Statistics written to the test report (T102 copies them into research R-01)."""


def _at(service: CalendarService, instant: datetime) -> CalendarResult:
    return service.resolve_birth_moment(
        BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(instant.year, instant.month, instant.day),
            time=MinuteTime(hour=instant.hour, minute=instant.minute),
            timezone="UTC",
        )
    )


def _interval(result: CalendarResult) -> JieInterval:
    assert result.jie_interval is not None
    return result.jie_interval


def _sample() -> list[SolarTermRow]:
    return [row for row in solar_terms() if row.sc001_sample]


def _row(year: int, code: str) -> SolarTermRow:
    return next(row for row in solar_terms() if row.key == (year, code))


def _bounds(row: SolarTermRow) -> tuple[datetime, datetime]:
    """(last minute before, first minute after) the reference handover."""
    assert row.t_low is not None and row.t_high is not None
    if row.rounding_ambiguous:
        return row.t_low - MINUTE, row.t_high + MINUTE
    assert row.rounded_minute_utc is not None
    return row.rounded_minute_utc - MINUTE, row.rounded_minute_utc + MINUTE


def _system_minute_mismatch(row: SolarTermRow, system: datetime) -> str | None:
    assert row.t_low is not None and row.t_high is not None
    allowed = (
        {row.t_low, row.t_high} if row.rounding_ambiguous else {row.rounded_minute_utc}
    )
    if system in allowed:
        return None
    kind = "ambiguous" if row.rounding_ambiguous else "non-ambiguous"
    return (
        f"{row.year} {row.term_code} ({kind}): system minute {system:%Y-%m-%dT%H:%M}Z "
        f"not in {sorted(f'{t:%Y-%m-%dT%H:%M}Z' for t in allowed if t)}"
    )


def test_sample_and_ambiguity_report() -> None:
    sample = _sample()
    jie = [row for row in sample if row.is_jie]
    assert len(sample) == 23 * 24
    assert len(jie) == 23 * 12
    ambiguous = [row for row in sample if row.rounding_ambiguous]
    ambiguous_jie = [row for row in jie if row.rounding_ambiguous]
    warnings.warn(
        BoundaryReport(
            f"SC-001 sample: {len(ambiguous)}/{len(sample)} ambiguous reference "
            f"instants ({len(ambiguous) / len(sample):.1%}); jie "
            f"{len(ambiguous_jie)}/{len(jie)} ({len(ambiguous_jie) / len(jie):.1%})"
        ),
        stacklevel=1,
    )


def test_jie_handover_one_minute_either_side(
    calendar_service: CalendarService,
) -> None:
    failures: list[str] = []
    for row in (row for row in _sample() if row.is_jie):
        before_t, after_t = _bounds(row)
        before = _at(calendar_service, before_t)
        after = _at(calendar_service, after_t)
        before_interval, after_interval = _interval(before), _interval(after)
        if before_interval.end_jie.code.value != row.term_code:
            failures.append(f"{row.year} {row.term_code}: T-1 not before the handover")
        if after_interval.start_jie.code.value != row.term_code:
            failures.append(f"{row.year} {row.term_code}: T+1 not after the handover")
        if before_interval.end_jie != after_interval.start_jie:
            failures.append(f"{row.year} {row.term_code}: intervals not adjacent")
        if (before_interval.month_branch + 1) % 12 != after_interval.month_branch:
            failures.append(f"{row.year} {row.term_code}: month branch not advanced")
        mismatch = _system_minute_mismatch(row, after_interval.start_jie.instant_utc)
        if mismatch is not None:
            failures.append(mismatch)
        if row.term_code == "lichun" and (
            before.is_after_lichun is not False or after.is_after_lichun is not True
        ):
            failures.append(f"{row.year} lichun: is_after_lichun did not switch")
    assert failures == [], "\n".join(failures)


def test_non_ambiguous_handover_minute_belongs_to_the_new_interval(
    calendar_service: CalendarService,
) -> None:
    failures: list[str] = []
    for row in _sample():
        if not row.is_jie or row.rounding_ambiguous:
            continue
        assert row.rounded_minute_utc is not None
        at = _at(calendar_service, row.rounded_minute_utc)
        if _interval(at).start_jie.code.value != row.term_code:
            failures.append(f"{row.year} {row.term_code}: t == T not after")
        if row.term_code == "lichun" and at.is_after_lichun is not True:
            failures.append(f"{row.year} lichun: t == T not after 立春")
    assert failures == [], "\n".join(failures)


def test_zhongqi_does_not_change_the_interval(
    calendar_service: CalendarService,
) -> None:
    failures: list[str] = []
    for row in (row for row in _sample() if not row.is_jie):
        before_t, after_t = _bounds(row)
        before = _interval(_at(calendar_service, before_t))
        after = _interval(_at(calendar_service, after_t))
        if before != after:
            failures.append(f"{row.year} {row.term_code}: interval changed")
        if after.zhongqi.code.value != row.term_code:
            failures.append(f"{row.year} {row.term_code}: zhongqi not in interval")
        mismatch = _system_minute_mismatch(row, after.zhongqi.instant_utc)
        if mismatch is not None:
            failures.append(mismatch)
    assert failures == [], "\n".join(failures)


def test_range_start_lies_after_1899_daxue(calendar_service: CalendarService) -> None:
    row = _row(1899, "daxue")
    interval = _interval(_at(calendar_service, local(1900, 1, 1, 0, 0)))
    assert interval.start_jie.code.value == "daxue"
    assert interval.end_jie.code.value == "xiaohan"
    assert interval.month_branch == 0
    mismatch = _system_minute_mismatch(row, interval.start_jie.instant_utc)
    assert mismatch is None, mismatch


def test_range_end_lies_before_2101_xiaohan(calendar_service: CalendarService) -> None:
    row = _row(2101, "xiaohan")
    interval = _interval(_at(calendar_service, local(2100, 12, 31, 23, 59)))
    assert interval.start_jie.code.value == "daxue"
    assert interval.end_jie.code.value == "xiaohan"
    mismatch = _system_minute_mismatch(row, interval.end_jie.instant_utc)
    assert mismatch is None, mismatch


# --- 「該年立春」 = 立春 of the UTC+8 year (owner decision 2026-12-17) ----------------
#
# The reference 立春 is the 立春 of the Gregorian year of `instant_utc + 8 h`
# (`lunar_table_basis = utc_plus_8`), never of the input zone (FR-009). Expected
# instants are the 寿星 fixture's (both minutes of an ambiguous row are accepted, R-08).
# The 立春 of 1899 and 2101 are outside the fixture; for them only the calendar fact
# that 立春 falls on 3–5 February (UTC) is asserted.


def _at_zone(
    service: CalendarService, clock: datetime, timezone: str
) -> CalendarResult:
    """Resolve the naive clock reading `clock` in `timezone`."""
    return service.resolve_birth_moment(
        BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(clock.year, clock.month, clock.day),
            time=MinuteTime(hour=clock.hour, minute=clock.minute),
            timezone=timezone,
        )
    )


def _resolve_at(
    service: CalendarService, instant: datetime, timezone: str
) -> CalendarResult:
    """Resolve the clock reading that shows the absolute `instant` in `timezone`."""
    clock = instant.astimezone(ZoneInfo(timezone)).replace(tzinfo=None)
    return _at_zone(service, clock, timezone)


def _lichun_minutes(year: int) -> set[datetime]:
    """The reference 立春 minute(s) of `year` from the 寿星 fixture."""
    row = _row(year, "lichun")
    assert row.t_low is not None and row.t_high is not None
    if row.rounding_ambiguous:
        return {row.t_low, row.t_high}
    assert row.rounded_minute_utc is not None
    return {row.rounded_minute_utc}


def _lichun_of(result: CalendarResult) -> datetime:
    lichun = result.evidence.lichun_instant_utc
    assert lichun is not None
    return lichun


@pytest.mark.parametrize("timezone", ["UTC", "Asia/Taipei", "America/New_York"])
def test_lichun_switches_at_the_utc_plus_8_new_year(
    calendar_service: CalendarService, timezone: str
) -> None:
    # 2023-12-31T15:59Z is 2023-12-31 23:59 in UTC+8; 16:00Z is 2024-01-01 00:00.
    last = _resolve_at(
        calendar_service, datetime(2023, 12, 31, 15, 59, tzinfo=UTC), timezone
    )
    first = _resolve_at(
        calendar_service, datetime(2023, 12, 31, 16, 0, tzinfo=UTC), timezone
    )
    assert _lichun_of(last) in _lichun_minutes(2023)
    assert last.is_after_lichun is True
    assert _lichun_of(first) in _lichun_minutes(2024)
    assert first.is_after_lichun is False


def test_first_supported_minute_in_taipei_uses_the_1900_lichun(
    calendar_service: CalendarService,
) -> None:
    # 1900-01-01 00:00 Asia/Taipei (CST, UTC+8 since 1896) is 1899-12-31T16:00Z: UTC
    # year 1899, UTC+8 year 1900.
    result = _at_zone(calendar_service, local(1900, 1, 1, 0, 0), "Asia/Taipei")
    assert result.moment.instant_utc == datetime(1899, 12, 31, 16, 0, tzinfo=UTC)
    assert _lichun_of(result) in _lichun_minutes(1900)
    assert result.is_after_lichun is False


def test_first_supported_minute_east_of_utc_plus_8_uses_the_1899_lichun(
    calendar_service: CalendarService,
) -> None:
    # 1900-01-01 00:00 at UTC+14 is 1899-12-31T10:00Z = 18:00 in UTC+8: year 1899,
    # whose 立春 lies inside the solar-term tables (1898–2101).
    result = _at_zone(calendar_service, local(1900, 1, 1, 0, 0), "Etc/GMT-14")
    assert result.moment.instant_utc == datetime(1899, 12, 31, 10, 0, tzinfo=UTC)
    lichun = _lichun_of(result)
    assert datetime(1899, 2, 3, tzinfo=UTC) <= lichun < datetime(1899, 2, 6, tzinfo=UTC)
    assert result.is_after_lichun is True


@pytest.mark.parametrize(
    ("timezone", "instant"),
    [
        ("UTC", datetime(2100, 12, 31, 23, 59, tzinfo=UTC)),
        ("America/New_York", datetime(2101, 1, 1, 4, 59, tzinfo=UTC)),
        ("Etc/GMT+12", datetime(2101, 1, 1, 11, 59, tzinfo=UTC)),
    ],
)
def test_last_supported_minute_west_of_utc_plus_8_uses_the_2101_lichun(
    calendar_service: CalendarService, timezone: str, instant: datetime
) -> None:
    # 2100-12-31 23:59 west of UTC+8 is already 2101 in UTC+8; its 立春 lies inside
    # the solar-term tables (1898–2101), so no CAL_YEAR_OUT_OF_RANGE is raised.
    result = _at_zone(calendar_service, local(2100, 12, 31, 23, 59), timezone)
    assert result.moment.instant_utc == instant
    lichun = _lichun_of(result)
    assert datetime(2101, 2, 3, tzinfo=UTC) <= lichun < datetime(2101, 2, 6, tzinfo=UTC)
    assert result.is_after_lichun is False


def test_last_supported_minute_in_taipei_uses_the_2100_lichun(
    calendar_service: CalendarService,
) -> None:
    result = _at_zone(calendar_service, local(2100, 12, 31, 23, 59), "Asia/Taipei")
    assert result.moment.instant_utc == datetime(2100, 12, 31, 15, 59, tzinfo=UTC)
    assert _lichun_of(result) in _lichun_minutes(2100)
    assert result.is_after_lichun is True
