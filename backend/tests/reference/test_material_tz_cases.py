"""T093: US1 material cases on the real service (li-fa-he-xin.md §8.2, §8.7, §11.4).

FR-001–FR-003, FR-007–FR-009, FR-028; data-model §2.12; research R-11.

Expected values: the material (2024 立春 at Taiwan 16:27 = 08:27 UTC; 1979 DST clock
07:30 = standard 06:30; 1937-10 … 1945-09 is UTC+9), research R-11 tz facts and the
independent .NET lunar table (`lunar_month_starts_dotnet.csv`, T047) for the 正月初一
evidence — never the code under test.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, time
from zoneinfo import ZoneInfo

import pytest

from hbof.calendar import (
    BirthMomentInput,
    CalendarResult,
    CalendarService,
    GregorianDateParts,
    JieInterval,
    MinuteTime,
    SolarTermCode,
)
from hbof.calendar.domain.models import DayPillarAnchor, LunarMonthSource
from tests.reference._fixtures import lunar_months

pytestmark = pytest.mark.reference

LICHUN_2024 = datetime(2024, 2, 4, 8, 27, tzinfo=UTC)


def local(
    year: int, month: int, day: int, hour: int = 0, minute: int = 0, second: int = 0
) -> datetime:
    """A naive local date-time (a clock reading, or a local standard time)."""
    return datetime.combine(date(year, month, day), time(hour, minute, second))


def _resolve(
    service: CalendarService, local: datetime, timezone: str = "Asia/Taipei"
) -> CalendarResult:
    return service.resolve_birth_moment(
        BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(local.year, local.month, local.day),
            time=MinuteTime(hour=local.hour, minute=local.minute),
            timezone=timezone,
        )
    )


def _interval(result: CalendarResult) -> JieInterval:
    assert result.jie_interval is not None
    return result.jie_interval


def _lunar_new_year(civil: date) -> date:
    """正月初一 of the lunar year holding `civil`, from the .NET reference table."""
    starts = [
        row.start_date
        for row in lunar_months("lunar_month_starts_dotnet.csv")
        if row.month == 1 and not row.is_leap and row.start_date <= civil
    ]
    return max(starts)


def _assert_evidence(result: CalendarResult, lichun: datetime) -> None:
    assert result.effective_date is not None
    evidence = result.evidence
    assert evidence.lichun_instant_utc == lichun
    assert evidence.lunar_new_year_date == _lunar_new_year(result.effective_date)
    assert evidence.late_zi_advanced is False
    # The packaged override table (2026-12-17.0) only moves months of 1914, 1916, 1920
    # and 2097 (T141); every month tested here is astronomical.
    assert evidence.lunar_month_source is LunarMonthSource.ASTRONOMICAL
    assert evidence.day_pillar_anchor == DayPillarAnchor()
    assert evidence.day_pillar_anchor.date == date(1949, 10, 1)
    assert evidence.day_pillar_anchor.index == 0


def test_us1_1_before_lichun_is_chou_month(calendar_service: CalendarService) -> None:
    result = _resolve(calendar_service, local(2024, 2, 4, 16, 0))
    assert result.moment.instant_utc == datetime(2024, 2, 4, 8, 0, tzinfo=UTC)
    assert result.is_after_lichun is False
    interval = _interval(result)
    assert interval.start_jie.code is SolarTermCode.XIAOHAN
    assert interval.end_jie.code is SolarTermCode.LICHUN
    assert interval.month_branch == 1
    assert interval.end_jie.instant_utc == LICHUN_2024
    assert interval.zhongqi.code is SolarTermCode.DAHAN
    _assert_evidence(result, LICHUN_2024)
    assert result.evidence.lunar_new_year_date == date(2023, 1, 22)


def test_us1_2_after_lichun_is_yin_month(calendar_service: CalendarService) -> None:
    result = _resolve(calendar_service, local(2024, 2, 4, 17, 0))
    assert result.moment.instant_utc == datetime(2024, 2, 4, 9, 0, tzinfo=UTC)
    assert result.is_after_lichun is True
    interval = _interval(result)
    assert interval.start_jie.code is SolarTermCode.LICHUN
    assert interval.start_jie.instant_utc == LICHUN_2024
    assert interval.end_jie.code is SolarTermCode.JINGZHE
    assert interval.month_branch == 2
    assert interval.zhongqi.code is SolarTermCode.YUSHUI
    _assert_evidence(result, LICHUN_2024)


@pytest.mark.parametrize(
    ("local", "after"),
    [(local(2024, 2, 4, 16, 26), False), (local(2024, 2, 4, 16, 27), True)],
)
def test_lichun_handover_minute_in_taiwan_time(
    calendar_service: CalendarService, local: datetime, after: bool
) -> None:
    result = _resolve(calendar_service, local)
    assert result.is_after_lichun is after
    assert _interval(result).month_branch == (2 if after else 1)


def test_us1_5_dst_clock_0730_is_standard_0630(
    calendar_service: CalendarService,
) -> None:
    result = _resolve(calendar_service, local(1979, 8, 15, 7, 30))
    moment = result.moment
    assert moment.is_dst is True
    assert moment.utc_offset == "+09:00"
    assert moment.standard_offset == "+08:00"
    assert moment.local_standard == local(1979, 8, 15, 6, 30)
    assert moment.instant_utc == datetime(1979, 8, 14, 22, 30, tzinfo=UTC)
    assert moment.clock_local is not None
    assert moment.clock_local.isoformat() == "1979-08-15T07:30:00+09:00"
    assert result.judgment_date == date(1979, 8, 15)
    assert result.effective_date == date(1979, 8, 15)
    # 1979-08-15 lies between 立秋 (early August) and 白露 (early September): 申 month.
    assert _interval(result).start_jie.code is SolarTermCode.LIQIU
    assert result.evidence.lunar_new_year_date == date(1979, 1, 28)


def test_us1_6_1940_uses_utc_plus_9(calendar_service: CalendarService) -> None:
    result = _resolve(calendar_service, local(1940, 5, 1, 12, 0))
    moment = result.moment
    assert moment.instant_utc == datetime(1940, 5, 1, 3, 0, tzinfo=UTC)
    assert moment.utc_offset == "+09:00"
    assert moment.standard_offset == "+09:00"
    assert moment.is_dst is False
    assert moment.local_standard == local(1940, 5, 1, 12, 0)


@pytest.mark.parametrize(
    "instant",
    [
        datetime(2024, 2, 4, 8, 26, tzinfo=UTC),
        datetime(2024, 2, 4, 8, 27, tzinfo=UTC),
        datetime(2023, 12, 31, 20, 0, tzinfo=UTC),  # 2024-01-01 in Taipei only
        datetime(2024, 1, 6, 3, 30, tzinfo=UTC),
    ],
)
def test_us1_7_same_instant_in_taipei_and_new_york(
    calendar_service: CalendarService, instant: datetime
) -> None:
    taipei_local = instant.astimezone(ZoneInfo("Asia/Taipei")).replace(tzinfo=None)
    new_york_local = instant.astimezone(ZoneInfo("America/New_York")).replace(
        tzinfo=None
    )
    taipei = _resolve(calendar_service, taipei_local, "Asia/Taipei")
    new_york = _resolve(calendar_service, new_york_local, "America/New_York")
    assert taipei.moment.instant_utc == new_york.moment.instant_utc == instant
    assert taipei.jie_interval == new_york.jie_interval
    assert taipei.is_after_lichun == new_york.is_after_lichun
    assert taipei.evidence.lichun_instant_utc == new_york.evidence.lichun_instant_utc


@pytest.mark.parametrize(
    ("clock", "timezone"),
    [
        (local(2024, 1, 1, 4, 0), "Asia/Taipei"),
        (local(2023, 12, 31, 15, 0), "America/New_York"),
    ],
)
def test_us1_7_lichun_of_the_utc_plus_8_year(
    calendar_service: CalendarService, clock: datetime, timezone: str
) -> None:
    # 「該年立春」 is the 立春 of the UTC+8 year (owner decision 2026-12-17): the
    # instant 2023-12-31T20:00Z is already 2024 in UTC+8, so it lies before the 2024
    # 立春 (material §8.2), in whichever zone the clock reading is given.
    result = _resolve(calendar_service, clock, timezone)
    assert result.moment.instant_utc == datetime(2023, 12, 31, 20, 0, tzinfo=UTC)
    assert result.is_after_lichun is False
    assert result.evidence.lichun_instant_utc == LICHUN_2024


def test_leap_day_2024_02_29(calendar_service: CalendarService) -> None:
    result = _resolve(calendar_service, local(2024, 2, 29, 12, 0))
    assert result.moment.instant_utc == datetime(2024, 2, 29, 4, 0, tzinfo=UTC)
    assert result.moment.local_standard == local(2024, 2, 29, 12, 0)
    assert result.judgment_date == date(2024, 2, 29)
    assert result.effective_date == date(2024, 2, 29)
    assert _interval(result).start_jie.code is SolarTermCode.LICHUN
    assert result.is_after_lichun is True
    _assert_evidence(result, LICHUN_2024)
    assert result.evidence.lunar_new_year_date == date(2024, 2, 10)


def test_fr_028_intermediate_values_are_on_the_result(
    calendar_service: CalendarService,
) -> None:
    result = _resolve(calendar_service, local(2024, 2, 4, 17, 0))
    interval = _interval(result)
    # Jie interval start/end instants are read directly from `jie_interval`.
    assert interval.start_jie.instant_utc == LICHUN_2024
    assert interval.end_jie.instant_utc > interval.start_jie.instant_utc
    # Offsets and DST state are read directly from `moment`.
    assert (result.moment.utc_offset, result.moment.standard_offset) == (
        "+08:00",
        "+08:00",
    )
    assert result.moment.is_dst is False
    assert result.moment.tzdb_version == "2026f"
    assert result.data_quality_grade.value == "A"
    assert result.is_partial is False
    assert result.undetermined_fields == ()
    assert result.true_solar_time.applied is False
