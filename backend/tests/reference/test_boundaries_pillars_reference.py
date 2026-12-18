"""T107: SC-005 — every jie of 1900–2100 one minute either side, in one traversal (US2).

SC-005; FR-007, FR-008, FR-015, FR-016, FR-018; research R-08 (rounding ambiguity,
plan TD-6), R-13; plan R3-14 (the only full-range traversal), R5.

Scope: all 2,412 jie of `solar_terms.csv` (T043, 寿星) in 1900–2100, plus the range end
points 1899 大雪 and 2101 小寒. Every query goes through the real service as a grade-A
clock time in the `UTC` zone (the clock reading is the absolute instant), and **one
query per side** checks at the same time the jie interval, `is_after_lichun`, the
month pillar and the year pillar (FR-008: 立春 switches year and 寅 month together).

The reference minute is the fixture's, never the system's:

- non-ambiguous jie: T−1 is before the handover, T+1 after it, `t == T` already after
  it, and the system's handover minute equals T;
- ambiguous jie (寿星 seconds within 30 ± 5, R-08): `T_low − 1` before, `T_high + 1`
  after, and the system's handover minute is T_low or T_high;
- the end points cannot be queried on their far side (outside 1900-01-01 …
  2100-12-31), so they are checked through the interval holding the first / last
  supported minute.

Expected pillars come from literal rules (ba-zi material §6.3, §6.4; data-model §1.1):
year = (Y − 4) mod 60 with Y the 立春 year — the UTC+8 year of the instant, minus one
before the reference 立春 of that year (owner decision 2026-12-17) —, month branch from
the jie, month stem by 五虎遁 from the 立春-year stem.

Also: each zhongqi of the SC-001 sample years keeps the interval and month pillar on
both sides, and each shichen boundary switches the hour pillar one minute either side.

The SC-005 report (ambiguous count and ratio over the full range; system vs 寿星 maximum
civil-time difference in 1900–1971, 1972–2016, 2017–2026 and 2027–2100 with the margin
to the 5-second threshold; mismatch counts; runtime) is emitted as a warning and copied
into tasks T114 and research R-08 / R-13.
"""

from __future__ import annotations

import time
import warnings
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from typing import Final

import pytest

from hbof.calendar import (
    BirthMomentInput,
    CalendarResult,
    CalendarService,
    GanZhi,
    GregorianDateParts,
    JieInterval,
    MinuteTime,
    ShichenCode,
)
from tests.reference._fixtures import (
    SolarTermRow,
    ganzhi_index,
    sexagenary_cases,
    solar_terms,
)

pytestmark = pytest.mark.reference

MINUTE: Final = timedelta(minutes=1)
UTC_PLUS_8: Final = timedelta(hours=8)
THRESHOLD_SECONDS: Final = 5.0  # R-08 ambiguity threshold (test policy, TD-6)

STEMS: Final = "甲乙丙丁戊己庚辛壬癸"
BRANCHES: Final = "子丑寅卯辰巳午未申酉戌亥"
#: data-model §1.1: month branch started by each jie.
JIE_BRANCH: Final = {
    "xiaohan": 1,
    "lichun": 2,
    "jingzhe": 3,
    "qingming": 4,
    "lixia": 5,
    "mangzhong": 6,
    "xiaoshu": 7,
    "liqiu": 8,
    "bailu": 9,
    "hanlu": 10,
    "lidong": 11,
    "daxue": 0,
}
#: 五虎遁 (ba-zi material §6.4): year stem -> 寅 month stem.
YIN_MONTH_STEM: Final = {0: 2, 5: 2, 1: 4, 6: 4, 2: 6, 7: 6, 3: 8, 8: 8, 4: 0, 9: 0}
#: 五鼠遁 (ba-zi material §6.6): day stem -> 子 hour stem.
ZI_HOUR_STEM: Final = {0: 0, 5: 0, 1: 2, 6: 2, 2: 4, 7: 4, 3: 6, 8: 6, 4: 8, 9: 8}
#: SC-005 report periods (plan R5): civil time scale epochs of research R-04.
PERIODS: Final = (
    ("1900–1971", 1899, 1971),  # includes the 1899 大雪 end point
    ("1972–2016", 1972, 2016),
    ("2017–2026", 2017, 2026),
    ("2027–2100", 2027, 2101),  # includes the 2101 小寒 end point
)


class SC005Report(UserWarning):
    """SC-005 statistics written to the test report (T114 copies them)."""


def pair(stem: int, branch: int) -> GanZhi:
    return GanZhi.from_index(ganzhi_index(STEMS[stem] + BRANCHES[branch]))


def year_pillar(year: int) -> GanZhi:
    """ba-zi material §6.3: (Y − 4) mod 60."""
    return GanZhi.from_index((year - 4) % 60)


def month_pillar(lichun_year: int, branch: int) -> GanZhi:
    """data-model §2.7: 五虎遁 from the 立春-year stem, then forward by branch."""
    yin = YIN_MONTH_STEM[year_pillar(lichun_year).stem]
    return pair((yin + (branch - 2) % 12) % 10, branch)


# --- Reference lookups ----------------------------------------------------------------


def _jie_rows() -> list[SolarTermRow]:
    return [row for row in solar_terms() if row.is_jie]


def _lichun_rows() -> dict[int, SolarTermRow]:
    return {row.year: row for row in solar_terms() if row.term_code == "lichun"}


def _before_after(row: SolarTermRow) -> tuple[datetime, datetime]:
    """(last minute before, first minute after) the reference handover (R-08)."""
    assert row.t_low is not None and row.t_high is not None
    if row.rounding_ambiguous:
        return row.t_low - MINUTE, row.t_high + MINUTE
    assert row.rounded_minute_utc is not None
    return row.rounded_minute_utc - MINUTE, row.rounded_minute_utc + MINUTE


def _expected_lichun_year(instant: datetime, lichun: dict[int, SolarTermRow]) -> int:
    """The 立春 year of `instant` from the reference 立春 of its UTC+8 year.

    Non-ambiguous 立春: `t ≥ T` is after it. Ambiguous 立春: `t < T_low` is before,
    `t > T_high` after; the two candidate minutes themselves are never queried.
    """
    year = (instant + UTC_PLUS_8).year
    row = lichun[year]
    assert row.t_low is not None and row.t_high is not None
    if not row.rounding_ambiguous:
        assert row.rounded_minute_utc is not None
        return year if instant >= row.rounded_minute_utc else year - 1
    if instant < row.t_low:
        return year - 1
    if instant > row.t_high:
        return year
    raise AssertionError(f"{instant} lies inside the reference 立春 ambiguity window")


def _expected_after_lichun(instant: datetime, lichun: dict[int, SolarTermRow]) -> bool:
    return _expected_lichun_year(instant, lichun) == (instant + UTC_PLUS_8).year


# --- Queries --------------------------------------------------------------------------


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


@dataclass
class Traversal:
    """What the single traversal measured."""

    failures: list[str] = field(default_factory=list[str])
    #: (year, term code, |system exact − 寿星| in seconds) of every jie.
    differences: list[tuple[int, str, float]] = field(
        default_factory=list[tuple[int, str, float]]
    )
    over_one_minute: list[str] = field(default_factory=list[str])
    minute_mismatches: list[str] = field(default_factory=list[str])
    ambiguous_low: int = 0
    ambiguous_high: int = 0
    queries: int = 0
    seconds: float = 0.0


def _check_side(
    traversal: Traversal,
    label: str,
    result: CalendarResult,
    instant: datetime,
    month_branch: int,
    lichun: dict[int, SolarTermRow],
) -> None:
    """Interval branch, 立春 flag, month and year pillars of one query."""
    interval = _interval(result)
    lichun_year = _expected_lichun_year(instant, lichun)
    expected = {
        "month_branch": month_branch,
        "is_after_lichun": _expected_after_lichun(instant, lichun),
        "month_pillar": month_pillar(lichun_year, month_branch),
        "year_pillar": year_pillar(lichun_year),
    }
    actual = {
        "month_branch": interval.month_branch,
        "is_after_lichun": result.is_after_lichun,
        "month_pillar": result.month_pillar,
        "year_pillar": result.year_pillar,
    }
    if result.year_pillar_by_boundary.lichun != result.year_pillar:
        traversal.failures.append(f"{label}: year_pillar_by_boundary.lichun differs")
    for key, value in expected.items():
        if actual[key] != value:
            traversal.failures.append(f"{label}: {key} {actual[key]} != {value}")


def _record_handover(
    traversal: Traversal, row: SolarTermRow, exact: datetime, minute: datetime
) -> None:
    """Compare the system's handover with the 寿星 reference (SC-005, R-08)."""
    assert row.t_low is not None and row.t_high is not None
    difference = abs((exact - row.instant_utc).total_seconds())
    traversal.differences.append((row.year, row.term_code, difference))
    name = f"{row.year} {row.term_code}"
    if abs((minute - row.instant_utc).total_seconds()) > 60 or difference > 60:
        traversal.over_one_minute.append(
            f"{name}: system {exact.isoformat()} / {minute:%H:%M} vs 寿星 "
            f"{row.instant_utc.isoformat()}"
        )
    if row.rounding_ambiguous:
        if minute == row.t_low:
            traversal.ambiguous_low += 1
        elif minute == row.t_high:
            traversal.ambiguous_high += 1
        else:
            traversal.minute_mismatches.append(
                f"{name} (ambiguous): system minute {minute:%Y-%m-%dT%H:%MZ} not in "
                f"{{{row.t_low:%H:%M}, {row.t_high:%H:%M}}}"
            )
    elif minute != row.rounded_minute_utc:
        assert row.rounded_minute_utc is not None
        traversal.minute_mismatches.append(
            f"{name} (non-ambiguous): system minute {minute:%Y-%m-%dT%H:%MZ} != "
            f"reference {row.rounded_minute_utc:%Y-%m-%dT%H:%MZ}"
        )


def _traverse_jie(
    service: CalendarService,
    rows: Iterable[SolarTermRow],
    lichun: dict[int, SolarTermRow],
) -> Traversal:
    traversal = Traversal()
    started = time.perf_counter()
    for row in rows:
        name = f"{row.year} {row.term_code}"
        branch = JIE_BRANCH[row.term_code]
        previous_branch = (branch - 1) % 12
        before_t, after_t = _before_after(row)
        before = _at(service, before_t)
        after = _at(service, after_t)
        traversal.queries += 2
        before_interval, after_interval = _interval(before), _interval(after)
        if before_interval.end_jie.code.value != row.term_code:
            traversal.failures.append(f"{name}: T-1 not before the handover")
        if after_interval.start_jie.code.value != row.term_code:
            traversal.failures.append(f"{name}: T+1 not after the handover")
            continue
        if before_interval.end_jie != after_interval.start_jie:
            traversal.failures.append(f"{name}: intervals not adjacent")
        _check_side(traversal, f"{name} T-1", before, before_t, previous_branch, lichun)
        _check_side(traversal, f"{name} T+1", after, after_t, branch, lichun)
        if row.term_code == "lichun" and (
            before.is_after_lichun is not False or after.is_after_lichun is not True
        ):
            traversal.failures.append(f"{name}: is_after_lichun did not switch")
        handover = after_interval.start_jie
        _record_handover(
            traversal, row, handover.instant_utc_exact, handover.instant_utc
        )
        if not row.rounding_ambiguous:
            assert row.rounded_minute_utc is not None
            at = _at(service, row.rounded_minute_utc)  # t == T: already after
            traversal.queries += 1
            if _interval(at).start_jie.code.value != row.term_code:
                traversal.failures.append(f"{name}: t == T not after the handover")
            _check_side(
                traversal, f"{name} T", at, row.rounded_minute_utc, branch, lichun
            )
    traversal.seconds = time.perf_counter() - started
    return traversal


def _report(traversal: Traversal, rows: list[SolarTermRow]) -> str:
    in_range = [row for row in rows if 1900 <= row.year <= 2100]
    ambiguous = [row for row in in_range if row.rounding_ambiguous]
    lines = [
        f"SC-005 jie 1900–2100: {len(in_range)} (+{len(rows) - len(in_range)} end "
        f"points 1899 大雪 / 2101 小寒); ambiguous {len(ambiguous)}/{len(in_range)} "
        f"({len(ambiguous) / len(in_range):.2%}); end points ambiguous "
        f"{sum(1 for row in rows if row.rounding_ambiguous) - len(ambiguous)}",
    ]
    for label, first, last in PERIODS:
        values = [item for item in traversal.differences if first <= item[0] <= last]
        year, code, worst = max(values, key=lambda item: item[2])
        lines.append(
            f"{label}: {len(values)} jie, max |system − 寿星| {worst:.2f} s "
            f"({year} {code}), margin {THRESHOLD_SECONDS - worst:.2f} s to the 5 s "
            "threshold"
        )
    lines.append(
        f"ambiguous handover minutes: T_low {traversal.ambiguous_low}, T_high "
        f"{traversal.ambiguous_high}; non-ambiguous minute mismatches "
        f"{sum(1 for m in traversal.minute_mismatches if 'non-ambiguous' in m)}; "
        f"all minute mismatches {len(traversal.minute_mismatches)}; > 1 minute "
        f"{len(traversal.over_one_minute)}; other failures {len(traversal.failures)}"
    )
    lines.append(
        f"traversal: {traversal.queries} queries in {traversal.seconds:.1f} s "
        "(including the cold per-year caches)"
    )
    return "\n".join(lines)


def test_sc005_every_jie_one_minute_either_side(
    calendar_service: CalendarService,
) -> None:
    rows = sorted(
        (row for row in _jie_rows() if 1900 <= row.year <= 2100),
        key=lambda row: row.instant_utc,
    )
    assert len(rows) == 2412
    lichun = _lichun_rows()
    traversal = _traverse_jie(calendar_service, rows, lichun)

    # End points: through the interval of the first / last supported minute (UTC).
    endpoints = [row for row in _jie_rows() if not 1900 <= row.year <= 2100]
    assert sorted(row.key for row in endpoints) == [(1899, "daxue"), (2101, "xiaohan")]
    first = _at(calendar_service, datetime(1900, 1, 1, 0, 0, tzinfo=UTC))
    last = _at(calendar_service, datetime(2100, 12, 31, 23, 59, tzinfo=UTC))
    for row, interval, handover in (
        (endpoints[0], _interval(first), _interval(first).start_jie),
        (endpoints[1], _interval(last), _interval(last).end_jie),
    ):
        assert interval.start_jie.code.value == "daxue"
        assert interval.end_jie.code.value == "xiaohan"
        _record_handover(
            traversal, row, handover.instant_utc_exact, handover.instant_utc
        )
    # 1900-01-01 00:00 is in the 子 month of 立春 year 1899 (己亥 → 丙子); 2100-12-31
    # 23:59 in the 子 month of 2100 (庚申 → 戊子): sexagenary_cases.csv edge rows.
    for label, result, year, month in (
        ("1900-01-01 00:00", first, 1899, "丙子"),
        ("2100-12-31 23:59", last, 2100, "戊子"),
    ):
        expected_month = GanZhi.from_index(ganzhi_index(month))
        if result.year_pillar != year_pillar(year):
            traversal.failures.append(f"{label}: year pillar {result.year_pillar}")
        if result.month_pillar != expected_month:
            traversal.failures.append(f"{label}: month pillar {result.month_pillar}")

    report = _report(traversal, sorted([*rows, *endpoints], key=lambda r: r.year))
    warnings.warn(SC005Report(report), stacklevel=1)
    problems = [
        *traversal.over_one_minute,
        *traversal.minute_mismatches,
        *traversal.failures,
    ]
    assert problems == [], "\n".join(problems[:200])


def test_sample_zhongqi_keep_the_interval_and_month_pillar(
    calendar_service: CalendarService,
) -> None:
    failures: list[str] = []
    for row in solar_terms():
        if row.is_jie or not row.sc001_sample:
            continue
        before_t, after_t = _before_after(row)
        before, after = _at(calendar_service, before_t), _at(calendar_service, after_t)
        name = f"{row.year} {row.term_code}"
        if _interval(before) != _interval(after):
            failures.append(f"{name}: interval changed")
        if _interval(after).zhongqi.code.value != row.term_code:
            failures.append(f"{name}: zhongqi not in the interval")
        if before.month_pillar is None or before.month_pillar != after.month_pillar:
            failures.append(f"{name}: month pillar changed or missing")
        if before.year_pillar is None or before.year_pillar != after.year_pillar:
            failures.append(f"{name}: year pillar changed or missing")
    assert failures == [], "\n".join(failures)


# --- Shichen boundaries one minute either side (SC-005 shichen part) ------------------

#: Days whose day pillar is in `sexagenary_cases.csv` (T049a) — never the system's.
SHICHEN_DAYS: Final = {
    date(1949, 10, 1): "us2_2_1949",
    date(1990, 5, 15): "bazi_s19_c1",
    date(2000, 1, 1): "us2_2_2000",
    date(2024, 6, 19): "us2_4_0000",
}
#: (boundary hour, shichen before, shichen from the boundary) — data-model §1.2.
BOUNDARIES: Final = [
    (0, ShichenCode.LATE_ZI, ShichenCode.EARLY_ZI),
    (1, ShichenCode.EARLY_ZI, ShichenCode.CHOU),
    (3, ShichenCode.CHOU, ShichenCode.YIN),
    (5, ShichenCode.YIN, ShichenCode.MAO),
    (7, ShichenCode.MAO, ShichenCode.CHEN),
    (9, ShichenCode.CHEN, ShichenCode.SI),
    (11, ShichenCode.SI, ShichenCode.WU),
    (13, ShichenCode.WU, ShichenCode.WEI),
    (15, ShichenCode.WEI, ShichenCode.SHEN),
    (17, ShichenCode.SHEN, ShichenCode.YOU),
    (19, ShichenCode.YOU, ShichenCode.XU),
    (21, ShichenCode.XU, ShichenCode.HAI),
    (23, ShichenCode.HAI, ShichenCode.LATE_ZI),
]
BRANCH: Final = {code: code.branch for code in ShichenCode}


def _expected_hour(day_index: int, code: ShichenCode) -> GanZhi:
    """Default settings: the hour stem follows the day pillar (五鼠遁)."""
    stem = (ZI_HOUR_STEM[day_index % 10] + BRANCH[code]) % 10
    return pair(stem, BRANCH[code])


@pytest.mark.parametrize("day", sorted(SHICHEN_DAYS))
def test_shichen_boundaries_one_minute_either_side(
    calendar_service: CalendarService, day: date
) -> None:
    day_index = ganzhi_index(sexagenary_cases()[SHICHEN_DAYS[day]]["day_pillar"])
    failures: list[str] = []
    for hour, before_code, after_code in BOUNDARIES:
        boundary = datetime.combine(day, datetime.min.time()).replace(
            hour=hour, tzinfo=UTC
        )
        for moment, code in (
            (boundary - MINUTE, before_code),
            (boundary, after_code),
            (boundary + MINUTE, after_code),
        ):
            result = _at(calendar_service, moment)
            shichen = result.shichen
            if shichen is None or shichen.code is not code:
                failures.append(f"{moment:%Y-%m-%d %H:%M}: shichen {shichen} != {code}")
                continue
            # The day pillar day: late zi of the previous evening or of this day
            # advances one day (default `advance`); every other minute keeps its day.
            offset = (moment.date() - day).days + int(code is ShichenCode.LATE_ZI)
            expected_day = GanZhi.from_index((day_index + offset) % 60)
            if result.day_pillar != expected_day:
                failures.append(f"{moment:%Y-%m-%d %H:%M}: day {result.day_pillar}")
            expected_hour = _expected_hour(expected_day.index, code)
            if result.hour_pillar != expected_hour:
                failures.append(
                    f"{moment:%Y-%m-%d %H:%M}: hour {result.hour_pillar} != "
                    f"{expected_hour}"
                )
    assert failures == [], "\n".join(failures)
