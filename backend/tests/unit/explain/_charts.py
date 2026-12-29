"""Synthetic charts for the fact sheet tests (constitution VII: nobody's birth)."""

from __future__ import annotations

import datetime as dt
from functools import cache
from typing import Final

from hbof.bazi import BaziChartInput, BaziChartResult, BaziService
from hbof.calendar import (
    BirthMomentInput,
    GregorianDateParts,
    MinuteTime,
    ShichenTime,
    UnknownTime,
)

TAIPEI: Final = "Asia/Taipei"
# Exactly three days before 立夏 1988-05-05 15:02 (`solar_terms.csv`), a yang year and a
# man: the first dayun starts one year later, 1989-05-02 15:00 (002 US3 #3).
BIRTH_DATE: Final = (1988, 5, 2)
BIRTH_TIME: Final = (15, 2)
#: The longest code there is (research R-16), and the day "now" has to be for it. 清明
#: 1988 falls on 4 April at 21:39, inside the double hour 亥: before it the month is 卯.
#: 亥 and 卯 are half of the three harmony 亥卯未, and 2027 is a 未 year.
LONGEST_CODE: Final = (
    "before.liunian.current.relation.month_hour.completes_three_harmony"
)
LONGEST_CODE_NOW: Final = dt.datetime(2027, 6, 1, 4, tzinfo=dt.UTC)


@cache
def cast(
    service: BaziService,
    date: tuple[int, int, int] = BIRTH_DATE,
    time: tuple[int, int] | None = BIRTH_TIME,
    gender: str = "male",
) -> BaziChartResult:
    moment = BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(*date),
        time=UnknownTime()
        if time is None
        else MinuteTime(hour=time[0], minute=time[1]),
        timezone=TAIPEI,
    )
    return service.chart(BaziChartInput(moment=moment, gender=gender))


def cast_with_the_longest_code(service: BaziService) -> BaziChartResult:
    moment = BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(1988, 4, 4),
        time=ShichenTime(branch=11),
        timezone=TAIPEI,
    )
    return service.chart(BaziChartInput(moment=moment, gender="male"))
