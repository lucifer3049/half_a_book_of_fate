"""T016: `CalendarService.jie_interval_at(instant_utc)` (OD-01).

Feature 002 FR-029, FR-039; research R-02; Feature 002 contracts/python-interface.md
§7.2; 001 contracts/python-interface.md §3「OD-01 擴充」; Feature 002 spec Edge
Cases「支援範圍端點」.

The method returns the jie interval `[start_jie, end_jie)` holding an aware instant,
with the public (minute-rounded) jie times of 001; membership compares the instant with
its seconds (`t >= T`), so the second before a public minute T is still in the previous
interval and T itself is in the new one. Supported range: `[1898 小寒, 2101 大雪)`.

Runs on the real service (DE440s, session fixture `calendar_service`). Expected jie
minutes are never the system's own output:

- Inside 1899-12 … 2101-01: `tests/reference/fixtures/solar_terms.csv` (寿星 via
  lunar_python, T043), rows with `rounding_ambiguous = false`, column
  `rounded_minute_utc`. Ambiguous rows are only used through `T_low` / `T_high`.
- The two range ends are not rows of that fixture (it starts at 1899 大雪 and ends at
  2101 小寒), so they are literals computed offline with the fixture's own two
  independent procedures, run unchanged on the missing rows
  (`tests/reference/tools/build_solar_terms_shouxing.py` `rows_for_year` and
  `build_solar_terms_pyephem.py` `rows_for_year`, 2026-12-19), never with Skyfield:

  | term | 寿星 (lunar_python) | PyEphem | half-up minute |
  |---|---|---|---|
  | 1898 小寒 | 1898-01-05T06:24:07Z (UT1) | 06:24:06Z | 06:24, not ambiguous |
  | 2101 立冬 | 2101-11-07T14:16:15Z (TT−69.184 s) | 14:16:04Z | 14:16, not ambiguous |
  | 2101 大雪 | 2101-12-07T07:36:53Z (TT−69.184 s) | 07:36:38Z | 07:37, not ambiguous |

  The same procedures reproduce the fixture rows 1899 大雪 and 2101 小寒 exactly, and
  both sources give the same half-up minute for all three terms.
"""

from __future__ import annotations

import itertools
from datetime import UTC, datetime, timedelta, timezone
from typing import Final

import pytest

from hbof.calendar import (
    BirthMomentInput,
    CalendarService,
    GregorianDateParts,
    JieInterval,
    MinuteTime,
    SolarTermCode,
)
from tests.reference._fixtures import SolarTermRow, solar_terms

SECOND: Final = timedelta(seconds=1)
MINUTE: Final = timedelta(minutes=1)

#: Range ends (see the module docstring for the provenance of the literals).
FIRST_XIAOHAN_1898: Final = datetime(1898, 1, 5, 6, 24, tzinfo=UTC)
LIDONG_2101: Final = datetime(2101, 11, 7, 14, 16, tzinfo=UTC)
LAST_DAXUE_2101: Final = datetime(2101, 12, 7, 7, 37, tzinfo=UTC)

#: Month branch started by each jie (子 = 0): 小寒 丑, 立春 寅 … 大雪 子 (FR-016).
MONTH_BRANCH: Final = {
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
#: The zhongqi inside each jie interval (小寒 → 大寒 … 大雪 → 冬至).
ZHONGQI_AFTER: Final = {
    "xiaohan": "dahan",
    "lichun": "yushui",
    "jingzhe": "chunfen",
    "qingming": "guyu",
    "lixia": "xiaoman",
    "mangzhong": "xiazhi",
    "xiaoshu": "dashu",
    "liqiu": "chushu",
    "bailu": "qiufen",
    "hanlu": "shuangjiang",
    "lidong": "xiaoxue",
    "daxue": "dongzhi",
}


def _jie_rows() -> list[SolarTermRow]:
    rows = [row for row in solar_terms() if row.is_jie]
    return sorted(rows, key=lambda row: row.instant_utc)


def _minute(row: SolarTermRow) -> datetime:
    assert row.rounding_ambiguous is False
    assert row.rounded_minute_utc is not None
    return row.rounded_minute_utc


def _clear_rows() -> list[SolarTermRow]:
    return [row for row in _jie_rows() if row.rounding_ambiguous is False]


def _row(year: int, code: str) -> SolarTermRow:
    return next(r for r in solar_terms() if (r.year, r.term_code) == (year, code))


# --- Input checks -----------------------------------------------------------------


def test_naive_datetime_is_rejected(calendar_service: CalendarService) -> None:
    with pytest.raises(ValueError):
        calendar_service.jie_interval_at(datetime(2024, 6, 1, 12, 0))  # noqa: DTZ001


def test_naive_datetime_is_rejected_even_at_a_jie(
    calendar_service: CalendarService,
) -> None:
    naive = _minute(_row(2024, "lichun")).replace(tzinfo=None)
    with pytest.raises(ValueError):
        calendar_service.jie_interval_at(naive)


# --- Every non-ambiguous reference jie: T − 1 s, T, T + 59 s ----------------------


def test_public_minute_starts_the_interval_and_one_second_before_does_not(
    calendar_service: CalendarService,
) -> None:
    checked = 0
    for row in _clear_rows():
        handover = _minute(row)
        at = calendar_service.jie_interval_at(handover)
        assert at.start_jie.code == SolarTermCode(row.term_code), row.key
        assert at.start_jie.instant_utc == handover, row.key
        assert at.month_branch == MONTH_BRANCH[row.term_code], row.key
        late = calendar_service.jie_interval_at(handover + 59 * SECOND)
        assert late == at, row.key
        before = calendar_service.jie_interval_at(handover - SECOND)
        assert before.end_jie.code == SolarTermCode(row.term_code), row.key
        assert before.end_jie.instant_utc == handover, row.key
        assert before.start_jie.instant_utc < handover, row.key
        checked += 1
    # solar_terms.csv: 2,414 jie rows, 1,976 with rounding_ambiguous = false.
    assert checked == 1976


def test_interval_ends_at_the_next_reference_jie(
    calendar_service: CalendarService,
) -> None:
    for current, following in itertools.pairwise(_jie_rows()):
        if not (
            current.rounding_ambiguous is False
            and following.rounding_ambiguous is False
        ):
            continue
        interval = calendar_service.jie_interval_at(
            _minute(current) + 7 * 86400 * SECOND
        )
        assert interval.start_jie.instant_utc == _minute(current), current.key
        assert interval.end_jie.instant_utc == _minute(following), current.key
        assert interval.end_jie.code == SolarTermCode(following.term_code), current.key
        assert interval.zhongqi.code == SolarTermCode(ZHONGQI_AFTER[current.term_code])
        assert _minute(current) < interval.zhongqi.instant_utc < _minute(following)


def test_ambiguous_reference_jie_is_bracketed_by_its_low_and_high_minutes(
    calendar_service: CalendarService,
) -> None:
    for row in _jie_rows():
        if row.rounding_ambiguous is not True:
            continue
        assert row.t_low is not None and row.t_high is not None
        before = calendar_service.jie_interval_at(row.t_low - MINUTE)
        after = calendar_service.jie_interval_at(row.t_high + MINUTE)
        assert before.end_jie.code == SolarTermCode(row.term_code), row.key
        assert after.start_jie.code == SolarTermCode(row.term_code), row.key
        assert after.start_jie.instant_utc in {row.t_low, row.t_high}, row.key


# --- Seconds and zones ------------------------------------------------------------


def test_seconds_are_compared_not_truncated(calendar_service: CalendarService) -> None:
    handover = _minute(_row(2024, "lichun"))  # 2024-02-04T08:27:00Z
    assert handover == datetime(2024, 2, 4, 8, 27, tzinfo=UTC)
    just_before = calendar_service.jie_interval_at(handover - timedelta(microseconds=1))
    assert just_before.start_jie.code is SolarTermCode.XIAOHAN
    assert just_before.end_jie.instant_utc == handover
    at = calendar_service.jie_interval_at(handover)
    assert at.start_jie.code is SolarTermCode.LICHUN


def test_any_aware_zone_is_normalized_to_utc(calendar_service: CalendarService) -> None:
    handover = _minute(_row(2024, "lichun"))
    taipei = handover.astimezone(timezone(timedelta(hours=8)))
    madras = handover.astimezone(timezone(timedelta(hours=5, minutes=21, seconds=10)))
    expected = calendar_service.jie_interval_at(handover)
    assert calendar_service.jie_interval_at(taipei) == expected
    assert calendar_service.jie_interval_at(madras) == expected
    # One second earlier, written with an LMT-style offset carrying seconds.
    earlier = (handover - SECOND).astimezone(
        timezone(timedelta(hours=5, minutes=21, seconds=10))
    )
    assert calendar_service.jie_interval_at(earlier).start_jie.code is (
        SolarTermCode.XIAOHAN
    )


def test_returned_structure(calendar_service: CalendarService) -> None:
    interval = calendar_service.jie_interval_at(datetime(2024, 3, 1, tzinfo=UTC))
    assert isinstance(interval, JieInterval)
    assert interval.start_jie.code is SolarTermCode.LICHUN
    assert interval.end_jie.code is SolarTermCode.JINGZHE
    assert interval.zhongqi.code is SolarTermCode.YUSHUI
    assert interval.month_branch == 2  # 寅
    assert interval.start_jie.instant_utc == _minute(_row(2024, "lichun"))
    assert interval.end_jie.instant_utc == _minute(_row(2024, "jingzhe"))
    for term in (interval.start_jie, interval.end_jie, interval.zhongqi):
        assert term.instant_utc.utcoffset() == timedelta(0)
        assert term.instant_utc.second == 0


def test_matches_the_grade_a_result(calendar_service: CalendarService) -> None:
    # Same interval as `CalendarResult.jie_interval` for a UTC clock minute.
    moment = datetime(2024, 2, 4, 8, 27, tzinfo=UTC)
    result = calendar_service.resolve_birth_moment(
        BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(2024, 2, 4),
            time=MinuteTime(hour=8, minute=27),
            timezone="UTC",
        )
    )
    assert result.jie_interval == calendar_service.jie_interval_at(moment)


# --- Crossing 1900 and 2100 -------------------------------------------------------


def test_interval_across_the_1900_year_boundary(
    calendar_service: CalendarService,
) -> None:
    daxue_1899 = _row(1899, "daxue")  # ambiguous: T_low 07:04, T_high 07:05
    xiaohan_1900 = _row(1900, "xiaohan")  # 1900-01-05T18:04:00Z, not ambiguous
    assert xiaohan_1900.rounded_minute_utc == datetime(1900, 1, 5, 18, 4, tzinfo=UTC)
    interval = calendar_service.jie_interval_at(datetime(1900, 1, 1, tzinfo=UTC))
    assert interval.start_jie.code is SolarTermCode.DAXUE
    assert interval.start_jie.instant_utc in {daxue_1899.t_low, daxue_1899.t_high}
    assert interval.start_jie.instant_utc.year == 1899
    assert interval.end_jie.code is SolarTermCode.XIAOHAN
    assert interval.end_jie.instant_utc == _minute(xiaohan_1900)
    assert interval.month_branch == 0  # 子
    late_1899 = calendar_service.jie_interval_at(
        datetime(1899, 12, 31, 23, 59, 59, tzinfo=UTC)
    )
    assert late_1899 == interval


def test_interval_across_the_2100_year_boundary(
    calendar_service: CalendarService,
) -> None:
    xiaohan_2101 = _row(2101, "xiaohan")  # 2101-01-05T13:09:00Z, not ambiguous
    assert xiaohan_2101.rounded_minute_utc == datetime(2101, 1, 5, 13, 9, tzinfo=UTC)
    daxue_2100 = _row(2100, "daxue")
    interval = calendar_service.jie_interval_at(
        datetime(2100, 12, 31, 23, 59, tzinfo=UTC)
    )
    assert interval.start_jie.code is SolarTermCode.DAXUE
    if daxue_2100.rounding_ambiguous is False:
        assert interval.start_jie.instant_utc == _minute(daxue_2100)
    else:
        assert interval.start_jie.instant_utc in {daxue_2100.t_low, daxue_2100.t_high}
    assert interval.end_jie.code is SolarTermCode.XIAOHAN
    assert interval.end_jie.instant_utc == _minute(xiaohan_2101)
    assert (
        calendar_service.jie_interval_at(datetime(2101, 1, 1, tzinfo=UTC)) == interval
    )
    after = calendar_service.jie_interval_at(_minute(xiaohan_2101))
    assert after.start_jie.instant_utc == _minute(xiaohan_2101)
    assert after.start_jie.instant_utc.year == 2101
    assert after.month_branch == 1  # 丑


# --- Range ends [1898 小寒, 2101 大雪) --------------------------------------------


def test_first_bound_itself_can_be_queried(calendar_service: CalendarService) -> None:
    interval = calendar_service.jie_interval_at(FIRST_XIAOHAN_1898)
    assert interval.start_jie.code is SolarTermCode.XIAOHAN
    assert interval.start_jie.instant_utc == FIRST_XIAOHAN_1898
    assert interval.end_jie.code is SolarTermCode.LICHUN
    assert interval.end_jie.instant_utc.year == 1898
    assert calendar_service.jie_interval_at(FIRST_XIAOHAN_1898 + MINUTE) == interval


@pytest.mark.parametrize(
    "instant",
    [
        FIRST_XIAOHAN_1898 - SECOND,
        FIRST_XIAOHAN_1898 - MINUTE,
        datetime(1898, 1, 1, tzinfo=UTC),
        datetime(1897, 12, 7, 12, 0, tzinfo=UTC),
        datetime(1800, 6, 1, tzinfo=UTC),
        datetime(1, 1, 1, tzinfo=UTC),
    ],
)
def test_before_the_first_bound_is_rejected(
    calendar_service: CalendarService, instant: datetime
) -> None:
    with pytest.raises(ValueError):
        calendar_service.jie_interval_at(instant)


def test_last_interval_ends_just_before_the_last_bound(
    calendar_service: CalendarService,
) -> None:
    interval = calendar_service.jie_interval_at(LAST_DAXUE_2101 - SECOND)
    assert interval.start_jie.code is SolarTermCode.LIDONG
    assert interval.start_jie.instant_utc == LIDONG_2101
    assert interval.end_jie.code is SolarTermCode.DAXUE
    assert interval.end_jie.instant_utc == LAST_DAXUE_2101
    assert interval.zhongqi.code is SolarTermCode.XIAOXUE
    assert interval.month_branch == 11  # 亥
    assert calendar_service.jie_interval_at(LAST_DAXUE_2101 - MINUTE) == interval


@pytest.mark.parametrize(
    "instant",
    [
        LAST_DAXUE_2101,
        LAST_DAXUE_2101 + SECOND,
        LAST_DAXUE_2101 + MINUTE,
        datetime(2101, 12, 31, 23, 59, tzinfo=UTC),
        datetime(2102, 1, 10, tzinfo=UTC),
        datetime(2200, 1, 1, tzinfo=UTC),
        datetime(9999, 12, 31, 23, 59, tzinfo=UTC),
    ],
)
def test_last_bound_and_after_are_rejected(
    calendar_service: CalendarService, instant: datetime
) -> None:
    with pytest.raises(ValueError):
        calendar_service.jie_interval_at(instant)


def test_range_check_uses_the_absolute_instant(
    calendar_service: CalendarService,
) -> None:
    # 1898-01-05 14:23:59 at +08:00 is one second before the first bound (06:24Z).
    utc_plus_8 = timezone(timedelta(hours=8))
    with pytest.raises(ValueError):
        calendar_service.jie_interval_at(
            datetime(1898, 1, 5, 14, 23, 59, tzinfo=utc_plus_8)
        )
    ok = calendar_service.jie_interval_at(
        datetime(1898, 1, 5, 14, 24, tzinfo=utc_plus_8)
    )
    assert ok.start_jie.instant_utc == FIRST_XIAOHAN_1898
    # 2101-12-07 02:37 at −05:00 is the last bound itself (07:37Z).
    minus_5 = timezone(timedelta(hours=-5))
    with pytest.raises(ValueError):
        calendar_service.jie_interval_at(datetime(2101, 12, 7, 2, 37, tzinfo=minus_5))
    last = calendar_service.jie_interval_at(
        datetime(2101, 12, 7, 2, 36, 59, tzinfo=minus_5)
    )
    assert last.end_jie.instant_utc == LAST_DAXUE_2101
