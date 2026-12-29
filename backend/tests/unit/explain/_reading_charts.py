"""Synthetic charts for the reading tests (constitution VII: nobody's birth).

A test names the four pillars it wants. `chart_of` looks up a date that has them, casts
the chart and asserts the pillars, so a wrong date fails here and not in a reading. The
dates were searched for; no expected reading comes from that search.

A `?` as the last pillar is the same day with the birth time unknown.
"""

from __future__ import annotations

from collections.abc import Mapping
from functools import cache
from typing import Final

from hbof.bazi import BaziChart, BaziChartInput, BaziChartResult, BaziService
from hbof.calendar import (
    BirthMomentInput,
    CalendarRuleSettingsInput,
    GregorianDateParts,
    MinuteTime,
    UnknownTime,
)
from hbof.explain.domain.labels import BRANCHES, STEMS
from tests.unit.explain._charts import TAIPEI

UNKNOWN: Final = "?"

type Birth = tuple[tuple[int, int, int], tuple[int, int]]

BIRTHS: Final[Mapping[str, Birth]] = {
    "壬子 癸卯 甲寅 甲子": ((1972, 3, 24), (0, 30)),
    "丙寅 戊戌 甲午 甲子": ((1986, 10, 17), (0, 30)),
    "丙子 丁酉 甲寅 乙亥": ((1996, 9, 14), (22, 30)),
    "辛亥 丁酉 甲辰 乙亥": ((1971, 9, 16), (22, 30)),
    "丙申 庚寅 甲申 己巳": ((2016, 3, 3), (10, 30)),
    "癸酉 甲寅 甲子 辛未": ((1993, 2, 12), (14, 30)),
    "戊寅 乙丑 甲戌 丙寅": ((1999, 1, 22), (4, 30)),
    "甲戌 戊辰 甲子 己巳": ((1994, 4, 8), (10, 30)),
    "壬午 乙巳 甲午 己巳": ((2002, 5, 26), (10, 30)),
    "壬戌 戊申 甲戌 丁卯": ((1982, 8, 19), (6, 30)),
    "丙申 戊戌 乙亥 己卯": ((2016, 10, 20), (6, 30)),
    "庚寅 壬午 乙巳 庚辰": ((2010, 6, 24), (8, 30)),
    "辛酉 癸巳 乙酉 丁丑": ((1981, 5, 7), (2, 30)),
    "庚辰 甲申 乙丑 丙戌": ((2000, 9, 4), (20, 30)),
    "戊寅 乙丑 乙酉 甲申": ((1999, 2, 2), (16, 30)),
    "壬寅 丙午 丙辰 己丑": ((2022, 7, 2), (2, 30)),
    "辛酉 戊戌 丙子 庚寅": ((1981, 10, 25), (4, 30)),
    "甲辰 己巳 丙辰 壬辰": ((1964, 5, 7), (8, 30)),
    "戊子 己未 丁巳 辛亥": ((2008, 7, 16), (22, 30)),
    "壬子 丙午 丁亥 丙午": ((1972, 6, 25), (12, 30)),
    "丙申 丁酉 丁巳 辛丑": ((2016, 10, 2), (2, 30)),
    "戊辰 丙辰 丁巳 戊申": ((1988, 5, 2), (15, 2)),
    "丙子 辛丑 戊午 癸丑": ((1997, 1, 16), (2, 30)),
    "丁丑 庚戌 戊申 甲寅": ((1997, 11, 2), (4, 30)),
    "丙戌 甲午 戊辰 乙卯": ((2006, 6, 8), (6, 30)),
    "丙子 戊戌 戊子 甲寅": ((1996, 10, 18), (4, 30)),
    "丁卯 壬子 己酉 戊辰": ((1987, 12, 26), (8, 30)),
    "甲午 壬申 己巳 壬申": ((2014, 8, 26), (16, 30)),
    "庚寅 癸未 己巳 丁卯": ((2010, 7, 18), (6, 30)),
    "丙子 丙申 己丑 戊辰": ((1996, 8, 20), (8, 30)),
    "丁丑 癸卯 己未 乙亥": ((1997, 3, 18), (22, 30)),
    "庚午 丁亥 己卯 戊辰": ((1990, 11, 10), (8, 30)),
    "壬子 庚戌 己丑 辛未": ((1972, 10, 25), (14, 30)),
    "丙申 庚寅 己巳 甲子": ((2016, 2, 17), (0, 30)),
    "丁亥 己酉 庚申 丁丑": ((2007, 9, 23), (2, 30)),
    "丙寅 己亥 庚辰 庚辰": ((1986, 12, 2), (8, 30)),
    "己丑 癸酉 庚申 庚辰": ((2009, 9, 12), (8, 30)),
    "庚子 己卯 辛亥 辛卯": ((2020, 3, 9), (6, 30)),
    "庚寅 戊子 辛丑 壬辰": ((2010, 12, 17), (8, 30)),
    "丁丑 庚戌 辛亥 乙未": ((1997, 11, 5), (14, 30)),
    "甲子 丙子 辛巳 己亥": ((1984, 12, 13), (22, 30)),
    "丙午 戊戌 辛酉 庚寅": ((1966, 10, 29), (4, 30)),
    "癸亥 乙丑 辛亥 丁酉": ((1984, 1, 18), (18, 30)),
    "戊戌 丙辰 辛巳 丁酉": ((2018, 4, 19), (18, 30)),
    "己酉 庚午 壬戌 甲辰": ((1969, 6, 16), (8, 30)),
    "甲子 己巳 壬子 戊申": ((1984, 5, 18), (16, 30)),
    "庚戌 戊子 壬申 甲辰": ((1970, 12, 18), (8, 30)),
    "丁卯 丙午 壬子 辛亥": ((1987, 7, 2), (22, 30)),
    "癸丑 丙辰 壬午 壬寅": ((1973, 4, 16), (4, 30)),
    "辛亥 庚寅 壬申 辛亥": ((1971, 2, 16), (22, 30)),
    "辛巳 戊戌 壬戌 丁未": ((2001, 10, 26), (14, 30)),
    "戊戌 壬戌 壬辰 戊申": ((2018, 10, 27), (16, 30)),
    "戊寅 甲子 癸卯 甲寅": ((1998, 12, 22), (4, 30)),
    "丙寅 庚寅 癸未 壬戌": ((1986, 2, 8), (20, 30)),
}
_DATES: Final = {key.rsplit(" ", 1)[0]: date for key, (date, _) in BIRTHS.items()}


@cache
def result_of(
    service: BaziService, pillars: str, **bazi_settings: str
) -> BaziChartResult:
    """The chart with these pillars, for example 「甲子 丙寅 戊辰 ?」."""
    known, hour = pillars.rsplit(" ", 1)
    if hour == UNKNOWN:
        date, time = _DATES[known], UnknownTime()
    else:
        date, (hours, minutes) = BIRTHS[pillars]
        time = MinuteTime(hour=hours, minute=minutes)
    result = service.chart(
        BaziChartInput(
            moment=BirthMomentInput(
                calendar="gregorian",
                gregorian_date=GregorianDateParts(*date),
                time=time,
                timezone=TAIPEI,
            ),
            gender="male",
            bazi_settings=bazi_settings or None,
        )
    )
    assert pillars_of(single(result)) == pillars
    return result


def chart_of(service: BaziService, pillars: str, **bazi_settings: str) -> BaziChart:
    return single(result_of(service, pillars, **bazi_settings))


def undated_chart(
    service: BaziService,
    date: tuple[int, int, int],
    *,
    timezone: str,
    settings: CalendarRuleSettingsInput,
) -> BaziChart:
    """A chart without a birth time under other calendar settings, not from `BIRTHS`."""
    moment = BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(*date),
        time=UnknownTime(),
        timezone=timezone,
        settings=settings,
    )
    return single(service.chart(BaziChartInput(moment=moment, gender="male")))


def single(result: BaziChartResult) -> BaziChart:
    assert result.chart is not None
    return result.chart


def pillars_of(chart: BaziChart) -> str:
    pillars = chart.pillars
    return " ".join(
        UNKNOWN
        if pillar is None
        else STEMS[pillar.ganzhi.stem] + BRANCHES[pillar.ganzhi.branch]
        for pillar in (pillars.year, pillars.month, pillars.day, pillars.hour)
    )
