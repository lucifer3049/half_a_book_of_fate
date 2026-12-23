"""QA-001: the standard offset comes from the tzdb rules, not from `ZoneInfo.dst()`.

FR-002, FR-003, SPEC-006; 002 `reviews/20261223-qa-claude.md` QA-001; owner approval
2026-12-23 (rule version 1.0.1). `ZoneInfo.dst()` is an estimate, because TZif does not
store the standard offset. It is an hour off under double summer time and when a zone
changes its standard time while daylight saving time applies.

Expected offsets are read by hand from the tzdb source lines quoted at each case
(`tzdata.zi`, tzdb 2026f). Expected pillars come from zones without any rule
(`Etc/GMT±N`), from zones with the same rules, or are literals; never from the zone
under test.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta

import pytest

from hbof.bazi.application.service import build_bazi_service
from hbof.bazi.domain.models import BaziChartInput
from hbof.calendar import (
    BirthMomentInput,
    CalendarService,
    GanZhi,
    GregorianDateParts,
    MinuteTime,
    NormalizedMoment,
    UnknownTime,
)
from hbof.calendar.domain.models import Occurrence
from hbof.calendar.timezone.resolver import (
    load_zone,
    resolve_clock_window,
    resolve_local_time,
)

H = timedelta(hours=1)
STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"


@dataclass(frozen=True)
class Case:
    zone: str
    day: date
    #: Standard offset in hours, from the quoted zone line.
    standard: int
    #: SAVE in hours, from the quoted rule line.
    save: int
    #: A zone with no rules and the same standard offset (POSIX sign convention).
    fixed_zone: str
    #: A zone with the same offset and rules on that day, where the report names one.
    same_rules: str | None = None


CASES = [
    # Z America/Bahia_Banderas ... / -7 m M%sT 2010 Ap 4 2 / -6 m C%sT
    # R m 2002 2022 - Ap Su>=1 2 1 D
    Case(
        "America/Bahia_Banderas",
        date(2015, 7, 1),
        -6,
        1,
        "Etc/GMT+6",
        "America/Mexico_City",
    ),
    # Z America/Inuvik ... / -8 Y P%sT 1979 Ap lastSu 2 / -7 Y M%sT 1980
    #   / -7 C M%sT 2026 Au 21
    # R C 2007 ma - Mar Su>=8 2 1 D
    Case("America/Inuvik", date(2020, 7, 1), -7, 1, "Etc/GMT+7", "America/Edmonton"),
    # Z Europe/Vilnius ... / 2 - EET 1998 Mar 29 1u / 1 E CE%sT 1999 O 31 1u
    # R E 1981 ma - Mar lastSu 1u 1 S
    Case("Europe/Vilnius", date(1998, 7, 1), 1, 1, "Etc/GMT-1", "Europe/Warsaw"),
    # Z Europe/London -0:1:15 - LMT 1847 D / 0 G %s 1968 O 27
    # R G 1942 1944 - Ap Su>=2 1s 2 BDST
    Case("Europe/London", date(1944, 7, 2), 0, 2, "Etc/GMT"),
    # Z Europe/Berlin ... / 1 So CE%sT 1946
    # R So 1945 o - May 24 2 2 M
    Case("Europe/Berlin", date(1945, 7, 2), 1, 2, "Etc/GMT-1"),
    # Control. Z Asia/Taipei ... / 8 f C%sT
    # R f 1979 o - Jul 1 0 1 D
    Case("Asia/Taipei", date(1979, 8, 15), 8, 1, "Etc/GMT-8"),
]
#: The 24 half-past clock readings of a day.
READINGS = [time(hour, 30) for hour in range(24)]

by_zone = pytest.mark.parametrize("case", CASES, ids=lambda case: case.zone)


def ganzhi(text: str) -> GanZhi:
    stem, branch = STEMS.index(text[0]), BRANCHES.index(text[1])
    return GanZhi(
        stem, branch, next(i for i in range(stem, 60, 10) if i % 12 == branch)
    )


def _moment_input(zone: str, clock: datetime) -> BirthMomentInput:
    return BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(
            year=clock.year, month=clock.month, day=clock.day
        ),
        time=MinuteTime(hour=clock.hour, minute=clock.minute),
        timezone=zone,
    )


type _Pillars = tuple[GanZhi | None, GanZhi | None]


def _calendar_pillars(service: CalendarService, zone: str, clock: datetime) -> _Pillars:
    result = service.resolve_birth_moment(_moment_input(zone, clock))
    return result.day_pillar, result.hour_pillar


def _bazi_pillars(service: CalendarService, zone: str, clock: datetime) -> _Pillars:
    chart = (
        build_bazi_service(service)
        .chart(BaziChartInput(moment=_moment_input(zone, clock), gender="male"))
        .chart
    )
    assert chart is not None
    day, hour = chart.pillars.day, chart.pillars.hour
    assert day is not None and hour is not None
    return day.ganzhi, hour.ganzhi


@by_zone
def test_standard_offset_follows_the_source_rules(case: Case) -> None:
    clock = datetime.combine(case.day, time(0, 30))
    result = resolve_local_time(load_zone(case.zone), clock)
    assert result.standard_offset == case.standard * H
    assert result.utc_offset == (case.standard + case.save) * H
    assert result.is_dst is True
    assert result.local_standard == clock - case.save * H


@by_zone
def test_calendar_moment_reports_the_source_standard_offset(
    case: Case, calendar_service: CalendarService
) -> None:
    clock = datetime.combine(case.day, time(0, 30))
    moment: NormalizedMoment = calendar_service.resolve_birth_moment(
        _moment_input(case.zone, clock)
    ).moment
    assert moment.standard_offset == f"{case.standard:+03d}:00"
    assert moment.local_standard == clock - case.save * H


@by_zone
def test_calendar_pillars_match_the_fixed_offset_zone(
    case: Case, calendar_service: CalendarService
) -> None:
    clocks = [datetime.combine(case.day, reading) for reading in READINGS]
    actual = [_calendar_pillars(calendar_service, case.zone, c) for c in clocks]
    expected = [
        _calendar_pillars(calendar_service, case.fixed_zone, c - case.save * H)
        for c in clocks
    ]
    assert actual == expected


@by_zone
def test_bazi_pillars_match_the_fixed_offset_zone(
    case: Case, calendar_service: CalendarService
) -> None:
    clocks = [datetime.combine(case.day, reading) for reading in READINGS]
    actual = [_bazi_pillars(calendar_service, case.zone, c) for c in clocks]
    expected = [
        _bazi_pillars(calendar_service, case.fixed_zone, c - case.save * H)
        for c in clocks
    ]
    assert actual == expected


@pytest.mark.parametrize(
    "case", [case for case in CASES if case.same_rules], ids=lambda case: case.zone
)
def test_bazi_pillars_match_the_zone_with_the_same_rules(
    case: Case, calendar_service: CalendarService
) -> None:
    assert case.same_rules is not None
    clocks = [datetime.combine(case.day, reading) for reading in READINGS]
    actual = [_bazi_pillars(calendar_service, case.zone, c) for c in clocks]
    expected = [_bazi_pillars(calendar_service, case.same_rules, c) for c in clocks]
    assert actual == expected


def test_london_1944_double_summer_time_pillars(
    calendar_service: CalendarService,
) -> None:
    """Clock 1944-07-02 00:30 (+02:00) is 1944-07-01 22:30 GMT: 丙寅 day, 亥 hour.

    Day: 2000-01-07 is a 甲子 day and 1944-07-01 lies 20,278 days before it;
    −20,278 mod 60 = 2, i.e. 丙寅. Hour: a 丙 day starts at 戊子, so 亥 is 己亥.
    """
    assert (date(2000, 1, 7) - date(1944, 7, 1)).days == 20_278
    clock = datetime.combine(date(1944, 7, 2), time(0, 30))
    expected = (ganzhi("丙寅"), ganzhi("己亥"))
    assert _calendar_pillars(calendar_service, "Europe/London", clock) == expected
    assert _bazi_pillars(calendar_service, "Europe/London", clock) == expected


def test_repeated_hour_between_double_and_single_summer_time() -> None:
    """`R G 1944 o - S Su>=16 1s 1 BST`: 1944-09-17 03:00 +02:00 → 02:00 +01:00."""
    clock = datetime.combine(date(1944, 9, 17), time(2, 30))
    zone = load_zone("Europe/London")
    first = resolve_local_time(zone, clock, Occurrence.FIRST)
    second = resolve_local_time(zone, clock, Occurrence.SECOND)
    assert (first.utc_offset, first.standard_offset) == (2 * H, timedelta(0))
    assert (second.utc_offset, second.standard_offset) == (H, timedelta(0))
    assert first.is_dst is second.is_dst is True


def test_window_is_cut_where_only_the_standard_offset_changes() -> None:
    """`2 - EET 1998 Mar 29 1u` → `1 E CE%sT` with SAVE 1: +02:00 before and after."""
    spans = resolve_clock_window(
        load_zone("Europe/Vilnius"),
        datetime.combine(date(1998, 3, 29), time()),
        datetime.combine(date(1998, 3, 30), time()),
    )
    assert [
        (s.start_utc, s.end_utc, s.utc_offset, s.standard_offset, s.is_dst)
        for s in spans
    ] == [
        (
            datetime(1998, 3, 28, 22, tzinfo=UTC),
            datetime(1998, 3, 29, 1, tzinfo=UTC),
            2 * H,
            2 * H,
            False,
        ),
        (
            datetime(1998, 3, 29, 1, tzinfo=UTC),
            datetime(1998, 3, 29, 22, tzinfo=UTC),
            2 * H,
            H,
            True,
        ),
    ]


def test_day_window_under_double_summer_time(calendar_service: CalendarService) -> None:
    """London 1944-07-02, hour unknown: standard 07-01 22:00 to 07-02 21:59."""
    result = calendar_service.resolve_birth_moment(
        BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(year=1944, month=7, day=2),
            time=UnknownTime(),
            timezone="Europe/London",
        )
    )
    assert result.moment.standard_offset == "+00:00"
    # 07-01 22:00–23:00 is still 丙寅 and the rest is 丁卯, so there is no single day.
    assert result.day_pillar is None


@pytest.mark.parametrize(
    ("zone", "clock", "offset"),
    [
        # Z Africa/Windhoek ... / 2 NA %s ; R NA 1994 o - Mar 21 0 -1 WAT and
        # R NA 1995 2017 - Ap Su>=1 2 -1 WAT
        ("Africa/Windhoek", datetime.combine(date(2000, 7, 1), time(12)), H),
        # Z Africa/Casablanca ... / 1 M %z ; R M 2024 o - Mar 10 3 -1 -
        ("Africa/Casablanca", datetime.combine(date(2024, 3, 20), time(12)), 0 * H),
        # Z Europe/Prague ... / 1 -1 GMT 1947 F 23 2
        ("Europe/Prague", datetime.combine(date(1947, 1, 15), time(12)), 0 * H),
    ],
)
def test_negative_save_is_standard_time(
    zone: str, clock: datetime, offset: timedelta
) -> None:
    """SPEC-006: a negative SAVE never moves the clock back to the zone's STDOFF."""
    result = resolve_local_time(load_zone(zone), clock)
    assert (result.utc_offset, result.standard_offset) == (offset, offset)
    assert result.is_dst is False
