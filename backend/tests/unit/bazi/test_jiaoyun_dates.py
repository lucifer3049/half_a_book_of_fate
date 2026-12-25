"""T075 FR-030–032, US3 #4/#17, R-07/08, OD-05.
ba-zi-kai-fa-zi-liao-gui-ge-shu.md 2.5.0 §15.2. Synthetic naive clock readings.
"""

from datetime import UTC, date, datetime
from unittest.mock import Mock

import pytest

from hbof.bazi.domain.codes import Gender
from hbof.bazi.domain.dayun import build_dayun, jiaoyun_at
from hbof.bazi.domain.models import (
    YMD,
    YMDH,
    DayunTimeline,
    IntegerSpan,
    IntRange,
    LocalDateTimeRange,
    RealAgeSpan,
    YMDRange,
)
from hbof.bazi.domain.pillars import build_pillars
from hbof.bazi.domain.settings import default_bazi_settings
from hbof.calendar import (
    BirthMomentInput,
    GanZhi,
    GregorianDateParts,
    JieInterval,
    MinuteTime,
    MomentInstant,
    SolarTerm,
    SolarTermCode,
    YearBoundary,
)


@pytest.mark.parametrize(
    ("clock", "interval", "expected"),
    [
        ("2023-01-31T07:59", YMDH(0, 1, 0, 0), "2023-02-28T07:00"),
        ("2024-01-31T07:59", YMDH(0, 1, 0, 0), "2024-02-29T07:00"),
        ("2024-02-29T07:59", YMDH(1, 0, 0, 0), "2025-02-28T07:00"),
        ("2024-02-29T07:59", YMDH(4, 0, 0, 0), "2028-02-29T07:00"),
        # Clamp the year first -> Feb 28 -> Mar 28 -> Mar 30 -> Mar 31 01:59.
        ("2024-02-29T23:59", YMDH(1, 1, 2, 2), "2025-03-31T01:00"),
        # Clamp the month first -> Feb 28 -> Mar 1 -> Mar 2 01:30.
        ("2022-12-31T23:30", YMDH(0, 2, 1, 2), "2023-03-02T01:00"),
        ("2024-02-29T23:59", YMDH(0, 0, 0, 0), "2024-02-29T23:00"),
    ],
)
def test_calendar_addition(clock: str, interval: YMDH, expected: str) -> None:
    assert jiaoyun_at(
        datetime.fromisoformat(clock), interval
    ) == datetime.fromisoformat(expected)


@pytest.mark.parametrize(
    ("clock", "standard", "expected", "comparison"),
    [
        # Taipei: DST 60 min. Lord Howe: DST 30 min, same and different output hour.
        (
            "1979-08-15T07:30",
            "1979-08-15T06:30",
            "1979-09-15T07:00",
            "1979-09-15T06:00",
        ),
        (
            "2024-01-15T07:45",
            "2024-01-15T07:15",
            "2024-02-15T07:00",
            "2024-02-15T07:00",
        ),
        (
            "2024-01-15T07:15",
            "2024-01-15T06:45",
            "2024-02-15T07:00",
            "2024-02-15T06:00",
        ),
        # Midnight: Feb 1 + 1 month vs Jan 31 + 1 month clamped to leap day.
        (
            "2024-02-01T00:15",
            "2024-01-31T23:45",
            "2024-03-01T00:00",
            "2024-02-29T23:00",
        ),
    ],
)
def test_clock_reading_anchors(
    clock: str, standard: str, expected: str, comparison: str
) -> None:
    interval = YMDH(0, 1, 0, 0)
    assert jiaoyun_at(
        datetime.fromisoformat(clock), interval
    ) == datetime.fromisoformat(expected)
    assert jiaoyun_at(
        datetime.fromisoformat(standard), interval
    ) == datetime.fromisoformat(comparison)


def test_aware_clock_is_not_a_moment_instant_clock_reading() -> None:
    with pytest.raises(ValueError):
        jiaoyun_at(datetime.fromisoformat("1979-08-15T07:30+09:00"), YMDH(0, 1, 0, 0))


def _age(years: int, days: int) -> YMDRange:
    value = YMD(years, 0, days)
    return YMDRange(value, value, True)


def _span(start: int, end: int) -> IntegerSpan:
    return IntegerSpan(IntRange(start, start, True), IntRange(end, end, True))


def _hour(text: str) -> LocalDateTimeRange:
    value = datetime.fromisoformat(text)
    return LocalDateTimeRange(value, value, True)


def test_each_step_anchors_to_leap_day_instead_of_accumulating_clamps() -> None:
    # solar_terms.csv: 2024 Lichun 08:27 UTC. Backward by 5h = 300 min
    # = 25 days. Feb 4 21:27 + 25 days -> Feb 29 21:00, virtual age 1.
    settings = default_bazi_settings()
    birth = MomentInstant(
        instant_utc=datetime(2024, 2, 4, 13, 27, tzinfo=UTC),
        clock_local=datetime.fromisoformat("2024-02-04T21:27"),
    )
    jie = Mock(
        spec=JieInterval,
        start_jie=Mock(
            spec=SolarTerm,
            code=SolarTermCode.LICHUN,
            instant_utc=datetime(2024, 2, 4, 8, 27, tzinfo=UTC),
        ),
    )
    result = build_dayun(
        pillars=build_pillars(
            year=GanZhi(9, 3, 39),
            month=GanZhi(2, 2, 2),
            day=GanZhi(6, 4, 16),
            hour=GanZhi(7, 5, 17),
            settings=settings,
        ),
        gender=Gender.MALE,
        year_boundary=YearBoundary.LUNAR_NEW_YEAR,
        settings=settings,
        moment=BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(2024, 2, 4),
            time=MinuteTime(hour=21, minute=27),
            timezone="Asia/Taipei",
        ),
        moment_instants=lambda _: (birth,),
        jie_interval_at=lambda _: jie,
        events_for_step=lambda _: (),
    )
    assert isinstance(result, DayunTimeline)
    assert result.direction_basis.year_boundary is YearBoundary.LUNAR_NEW_YEAR
    childhood = result.childhood
    assert childhood.start_date == date(2024, 2, 4)
    assert childhood.end == _hour("2024-02-29T21:00")
    assert childhood.real_age == RealAgeSpan(_age(0, 0), _age(0, 25))
    assert childhood.virtual_age_range == _span(1, 1)
    assert childhood.year_range == _span(2024, 2024)
    # Boundary years minus 2024 plus one. 2104 and 2124 retain Feb 29.
    rows = (
        ("2024-02-29T21:00", 0, 10, 1, 11, 2024, 2034),
        ("2034-02-28T21:00", 10, 20, 11, 21, 2034, 2044),
        ("2044-02-29T21:00", 20, 30, 21, 31, 2044, 2054),
        ("2054-02-28T21:00", 30, 40, 31, 41, 2054, 2064),
        ("2064-02-29T21:00", 40, 50, 41, 51, 2064, 2074),
        ("2074-02-28T21:00", 50, 60, 51, 61, 2074, 2084),
        ("2084-02-29T21:00", 60, 70, 61, 71, 2084, 2094),
        ("2094-02-28T21:00", 70, 80, 71, 81, 2094, 2104),
        ("2104-02-29T21:00", 80, 90, 81, 91, 2104, 2114),
        ("2114-02-28T21:00", 90, 100, 91, 101, 2114, 2124),
    )
    for step, (when, a, b, v, w, y, z) in zip(result.steps, rows, strict=True):
        assert step.jiaoyun == _hour(when)
        assert step.real_age == RealAgeSpan(_age(a, 25), _age(b, 25))
        assert step.virtual_age_range == _span(v, w)
        assert step.year_range == _span(y, z)
    assert result.end_boundary == _hour("2124-02-29T21:00")


def test_build_dayun_anchors_on_dst_clock_reading() -> None:
    # US3 #17 through build_dayun. Taipei 1979-08-15 07:30 is DST (UTC+9), so
    # the instant is 1979-08-14 22:30 UTC and standard time would read 06:30.
    # 己未 year, male -> backward to solar_terms.csv 1979 Liqiu 03:11 UTC.
    # Aug 8 03:11 -> Aug 14 22:30 = 6 d 19:19 = 9,799 min = 587,940 s.
    # 9,799 = 2*4320 + 3*360 + 6*12 + 7 -> 2 y 3 mo 6 d 14 h.
    # 07:30 +2y -> 1981-08-15, +3mo -> 11-15, +6d -> 11-21, +14h -> 21:30.
    # Starting from 06:30 would give 20:00, from the UTC reading 12:00.
    settings = default_bazi_settings()
    birth = MomentInstant(
        instant_utc=datetime(1979, 8, 14, 22, 30, tzinfo=UTC),
        clock_local=datetime.fromisoformat("1979-08-15T07:30"),
    )
    jie = Mock(
        spec=JieInterval,
        start_jie=Mock(
            spec=SolarTerm,
            code=SolarTermCode.LIQIU,
            instant_utc=datetime(1979, 8, 8, 3, 11, tzinfo=UTC),
        ),
    )
    result = build_dayun(
        pillars=build_pillars(
            year=GanZhi(5, 7, 55),
            month=GanZhi(8, 8, 8),
            day=GanZhi(6, 4, 16),
            hour=GanZhi(7, 5, 17),
            settings=settings,
        ),
        gender=Gender.MALE,
        year_boundary=YearBoundary.LICHUN,
        settings=settings,
        moment=BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(1979, 8, 15),
            time=MinuteTime(hour=7, minute=30),
            timezone="Asia/Taipei",
        ),
        moment_instants=lambda _: (birth,),
        jie_interval_at=lambda _: jie,
        events_for_step=lambda _: (),
    )
    assert isinstance(result, DayunTimeline)
    qiyun = result.qiyun
    assert qiyun.seconds_diff == IntRange(587_940, 587_940, True)
    assert qiyun.minutes_diff == IntRange(9_799, 9_799, True)
    assert qiyun.age_label == YMDRange(YMD(2, 3, 6), YMD(2, 3, 6), True)
    assert qiyun.first_jiaoyun == _hour("1981-11-21T21:00")
    assert result.childhood.start_date == date(1979, 8, 15)
    assert result.childhood.end == _hour("1981-11-21T21:00")
    assert result.childhood.virtual_age_range == _span(1, 3)
    assert result.steps[0].jiaoyun == _hour("1981-11-21T21:00")
    assert result.steps[1].jiaoyun == _hour("1991-11-21T21:00")
    assert result.end_boundary == _hour("2081-11-21T21:00")
