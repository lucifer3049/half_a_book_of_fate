"""Synthetic charts for the fact sheet tests (constitution VII: nobody's birth)."""

from __future__ import annotations

from functools import cache
from typing import Final

from hbof.bazi import BaziChartInput, BaziChartResult, BaziService
from hbof.calendar import (
    BirthMomentInput,
    GregorianDateParts,
    MinuteTime,
    UnknownTime,
)

TAIPEI: Final = "Asia/Taipei"
# Exactly three days before 立夏 1988-05-05 15:02 (`solar_terms.csv`), a yang year and a
# man: the first dayun starts one year later, 1989-05-02 15:00 (002 US3 #3).
BIRTH_DATE: Final = (1988, 5, 2)
BIRTH_TIME: Final = (15, 2)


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
