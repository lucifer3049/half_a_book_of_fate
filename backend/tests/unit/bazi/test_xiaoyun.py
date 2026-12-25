"""T259：小運逐年清單（FR-082；US10 #1、#2、#9）。

追溯：data-model §2.35；research R-35；素材 §15.5。

預期值來源（不由受測系統產生）：
- 甲子時生，虛歲 1 為乙丑、2 為丙寅：《三命通會》卷二引醉醒子。
- 其餘干支由六十甲子表逐格數得；十神依素材 §7.1 查得。
- 交運界限是合成值；只有最後兩個案例用整條命盤流程。
"""

from __future__ import annotations

import datetime as dt
from typing import Final

import pytest

from hbof.bazi import BaziChart, BaziChartInput, BaziService, build_bazi_service
from hbof.bazi.domain.codes import DayunDirection
from hbof.bazi.domain.liunian import build_year_segments
from hbof.bazi.domain.models import LiunianEntry, LocalDateTimeRange, XiaoyunYear
from hbof.bazi.domain.settings import DEFAULT_BAZI_SETTINGS
from hbof.bazi.domain.xiaoyun import build_xiaoyun
from hbof.calendar import (
    BirthMomentInput,
    CalendarService,
    GanZhi,
    GregorianDateParts,
    MinuteTime,
    ShichenTime,
    year_ganzhi,
)
from tests.reference._fixtures import ganzhi_index

STEMS: Final = "甲乙丙丁戊己庚辛壬癸"
BRANCHES: Final = "子丑寅卯辰巳午未申酉戌亥"
FORWARD: Final = DayunDirection.FORWARD
BACKWARD: Final = DayunDirection.BACKWARD
MID_YEAR: Final = dt.timedelta(days=170, hours=9)


def _ganzhi(label: str) -> GanZhi:
    return GanZhi(
        stem=STEMS.index(label[0]),
        branch=BRANCHES.index(label[1]),
        index=ganzhi_index(label),
    )


def _label(ganzhi: GanZhi) -> str:
    label = STEMS[ganzhi.stem] + BRANCHES[ganzhi.branch]
    assert ganzhi.index == ganzhi_index(label)
    return label


def _new_year(year: int) -> dt.datetime:
    return dt.datetime.combine(dt.date(year, 1, 1), dt.time())


def _liunian(
    *,
    birth_year: int,
    earliest: dt.datetime,
    latest: dt.datetime,
    first_year: int | None = None,
) -> tuple[LiunianEntry, ...]:
    """The years around the first jiaoyun, which lies in `[earliest, latest]`."""
    first_year = birth_year if first_year is None else first_year
    step = LocalDateTimeRange(earliest, latest, earliest == latest)
    end = _new_year(latest.year + 10)
    entries: list[LiunianEntry] = []
    for year in range(first_year, latest.year + 3):
        is_change_year, segments = build_year_segments(
            year=year,
            liunian_gz=year_ganzhi(year),
            step_boundaries=((1, _ganzhi("甲子"), step),),
            end_boundary=LocalDateTimeRange(end, end, True),
            settings=DEFAULT_BAZI_SETTINGS,
        )
        entries.append(
            LiunianEntry(
                year=year,
                ganzhi=year_ganzhi(year),
                stem_ten_god=None,
                hidden_stem_ten_gods=(),
                virtual_age=year - birth_year + 1,
                is_change_year=is_change_year,
                segments=segments,
                natal_events=(),
            )
        )
    return tuple(entries)


def _labels(years: tuple[XiaoyunYear, ...]) -> str:
    return " ".join(_label(entry.ganzhi) for entry in years)


@pytest.mark.parametrize(
    ("hour", "direction", "expected"),
    [
        # 醉醒子
        ("甲子", FORWARD, "乙丑 丙寅"),
        ("己卯", FORWARD, "庚辰 辛巳 壬午 癸未"),
        ("己卯", BACKWARD, "戊寅 丁丑 丙子 乙亥 甲戌"),
        # 跨癸亥與甲子
        ("辛酉", FORWARD, "壬戌 癸亥 甲子 乙丑 丙寅"),
        ("癸亥", FORWARD, "甲子 乙丑"),
        ("丙寅", BACKWARD, "乙丑 甲子 癸亥 壬戌 辛酉"),
        ("甲子", BACKWARD, "癸亥 壬戌"),
    ],
)
def test_the_sequence_starts_next_to_the_hour_pillar(
    hour: str, direction: DayunDirection, expected: str
) -> None:
    count = len(expected.split())
    jiaoyun = _new_year(1990 + count - 1) + MID_YEAR
    actual = build_xiaoyun(
        hour=_ganzhi(hour),
        day_stem=STEMS.index("甲"),
        direction=direction,
        liunian=_liunian(birth_year=1990, earliest=jiaoyun, latest=jiaoyun),
    )
    assert _labels(actual) == expected
    assert [entry.virtual_age for entry in actual] == list(range(1, count + 1))
    assert [entry.year for entry in actual] == list(range(1990, 1990 + count))


def test_ten_gods_follow_the_day_master() -> None:
    """US10 #1：庚日主，庚辰、辛巳、壬午、癸未。"""
    jiaoyun = _new_year(1991) + MID_YEAR
    actual = build_xiaoyun(
        hour=_ganzhi("己卯"),
        day_stem=STEMS.index("庚"),
        direction=FORWARD,
        liunian=_liunian(birth_year=1988, earliest=jiaoyun, latest=jiaoyun),
    )
    assert [entry.stem_ten_god.value for entry in actual] == [
        "bijian",
        "jiecai",
        "shishen",
        "shangguan",
    ]


def test_the_year_with_virtual_age_zero_is_left_out() -> None:
    jiaoyun = _new_year(1989) + MID_YEAR
    actual = build_xiaoyun(
        hour=_ganzhi("庚午"),
        day_stem=STEMS.index("甲"),
        direction=BACKWARD,
        liunian=_liunian(
            birth_year=1988, first_year=1987, earliest=jiaoyun, latest=jiaoyun
        ),
    )
    assert [(entry.year, entry.virtual_age) for entry in actual] == [
        (1988, 1),
        (1989, 2),
    ]
    assert _labels(actual) == "己巳 戊辰"


@pytest.mark.parametrize(
    ("earliest", "latest", "last_year"),
    [
        (dt.timedelta(0), dt.timedelta(0), 1993),
        (dt.timedelta(hours=1), dt.timedelta(hours=1), 1994),
        (-dt.timedelta(hours=1), -dt.timedelta(hours=1), 1993),
        (-dt.timedelta(days=5), dt.timedelta(days=5), 1994),
        (-dt.timedelta(days=5), dt.timedelta(0), 1993),
        (dt.timedelta(0), dt.timedelta(days=5), 1994),
    ],
    ids=[
        "exactly-at-new-year",
        "hour-after",
        "hour-before",
        "range-across-new-year",
        "range-ends-at-new-year",
        "range-starts-at-new-year",
    ],
)
def test_the_list_ends_with_the_last_possible_childhood_year(
    earliest: dt.timedelta, latest: dt.timedelta, last_year: int
) -> None:
    """The first jiaoyun lies around 1994-01-01 00:00; childhood excludes its end."""
    new_year = _new_year(1994)
    actual = build_xiaoyun(
        hour=_ganzhi("己卯"),
        day_stem=STEMS.index("庚"),
        direction=FORWARD,
        liunian=_liunian(
            birth_year=1988, earliest=new_year + earliest, latest=new_year + latest
        ),
    )
    assert [entry.year for entry in actual] == list(range(1988, last_year + 1))


# --- 完整命盤 -------------------------------------------------------------------------


@pytest.fixture(scope="module")
def service(calendar_service: CalendarService) -> BaziService:
    return build_bazi_service(calendar_service)


def _chart(
    service: BaziService,
    date: tuple[int, int, int],
    time: MinuteTime | ShichenTime,
    gender: str = "male",
) -> BaziChart:
    chart = service.chart(
        BaziChartInput(
            moment=BirthMomentInput(
                calendar="gregorian",
                gregorian_date=GregorianDateParts(*date),
                time=time,
                timezone="Asia/Taipei",
            ),
            gender=gender,
        )
    ).chart
    assert chart is not None
    return chart


def test_birth_before_lichun_does_not_list_the_lichun_year(
    service: BaziService,
) -> None:
    """US10 #9：1988-01-10 12:00 男；流年清單自 1987 年起，小運自 1988 年起。"""
    chart = _chart(service, (1988, 1, 10), MinuteTime(hour=12, minute=0))
    assert chart.liunian is not None
    assert (chart.liunian[0].year, chart.liunian[0].virtual_age) == (1987, 0)
    assert chart.xiaoyun is not None
    assert [(entry.year, entry.virtual_age) for entry in chart.xiaoyun] == [
        (1988, 1),
        (1989, 2),
    ]
    assert _labels(chart.xiaoyun) == "己巳 戊辰"


def test_a_jiaoyun_range_across_new_year_lists_the_later_year(
    service: BaziService,
) -> None:
    """1990-01-08 午時（11:00～12:59）女，己巳年，順行；時柱戊午。

    到 1990 年立春（2 月 4 日 10:14）為 26 日 23 小時 14 分至 26 日 21 小時 15 分，
    折為 8 年 11 個月又 26 日至 16 日，交運落在 1998 年 12 月底至 1999 年 1 月初。
    """
    chart = _chart(service, (1990, 1, 8), ShichenTime(branch=6), "female")
    assert chart.dayun is not None
    first = chart.dayun.steps[0].jiaoyun
    assert (first.earliest.year, first.latest.year) == (1998, 1999)
    assert chart.xiaoyun is not None
    assert [(entry.year, entry.virtual_age) for entry in chart.xiaoyun] == [
        (1989 + age, age) for age in range(1, 11)
    ]
    assert _labels(chart.xiaoyun) == (
        "己未 庚申 辛酉 壬戌 癸亥 甲子 乙丑 丙寅 丁卯 戊辰"
    )
