"""T107 entry guard (owner ruling 2, 2026-12-21): one complete grade-A chart only.

`assemble_bazi_chart` raises `NotImplementedError` (500 `API_INTERNAL_ERROR` over
HTTP, see `tests/contract/test_contract_bazi_chart.py`; no new error code) when the
calendar result is not grade A, is partial, has candidate sets, lacks any pillar, or
when the window holds more than one real instant. Partial and candidate charts come
with Phase 8 (T141–T143). The positive control is the §18.1 grade-A chart.

Synthetic inputs only.
"""

from __future__ import annotations

import dataclasses
from datetime import timedelta
from typing import Final

import pytest

from hbof.bazi.domain.chart import assemble_bazi_chart
from hbof.bazi.domain.codes import Gender
from hbof.bazi.domain.models import BaziChartResult
from hbof.bazi.domain.settings import DEFAULT_BAZI_SETTINGS
from hbof.calendar import (
    BirthMomentInput,
    CalendarResult,
    CalendarService,
    GregorianDateParts,
    LunarDateParts,
    MinuteTime,
    MomentInstant,
    ShichenTime,
    UnknownTime,
)

DEMO: Final = BirthMomentInput(
    calendar="gregorian",
    gregorian_date=GregorianDateParts(1990, 5, 15),
    time=MinuteTime(hour=10, minute=30),
    timezone="Asia/Taipei",
)
GRADE_B: Final = dataclasses.replace(DEMO, time=ShichenTime(branch=5))
GRADE_C: Final = dataclasses.replace(DEMO, time=UnknownTime())
GRADE_D: Final = BirthMomentInput(
    calendar="lunar",
    lunar_date=LunarDateParts(2025, 6, True, 8),
    time=UnknownTime(),
    timezone="Asia/Taipei",
)
# 2024-02-04 with unknown time holds the 立春 handover: candidate sets.
CANDIDATES: Final = BirthMomentInput(
    calendar="gregorian",
    gregorian_date=GregorianDateParts(2024, 2, 4),
    time=UnknownTime(),
    timezone="Asia/Taipei",
)


def _assemble(
    calendar_service: CalendarService,
    moment: BirthMomentInput,
    result: CalendarResult | None = None,
    instants: tuple[MomentInstant, ...] | None = None,
) -> BaziChartResult:
    return assemble_bazi_chart(
        calendar_result=result or calendar_service.resolve_birth_moment(moment),
        moment=moment,
        instants=instants or calendar_service.moment_instants(moment),
        gender=Gender.MALE,
        settings=DEFAULT_BAZI_SETTINGS,
        jie_interval_at=calendar_service.jie_interval_at,
    )


def test_grade_a_single_chart_is_assembled(calendar_service: CalendarService) -> None:
    result = _assemble(calendar_service, DEMO)
    assert result.result_kind == "chart"


@pytest.mark.parametrize(
    "moment", [GRADE_B, GRADE_C, GRADE_D], ids=["grade-b", "grade-c", "grade-d"]
)
def test_other_grades_are_not_implemented(
    calendar_service: CalendarService, moment: BirthMomentInput
) -> None:
    assert calendar_service.resolve_birth_moment(moment).data_quality_grade != "A"
    with pytest.raises(NotImplementedError):
        _assemble(calendar_service, moment)


def test_candidate_sets_are_not_implemented(calendar_service: CalendarService) -> None:
    candidates = calendar_service.resolve_birth_moment(CANDIDATES).candidates
    assert candidates
    base = calendar_service.resolve_birth_moment(DEMO)
    with pytest.raises(NotImplementedError):
        _assemble(
            calendar_service, DEMO, dataclasses.replace(base, candidates=candidates)
        )


def test_partial_result_is_not_implemented(calendar_service: CalendarService) -> None:
    base = calendar_service.resolve_birth_moment(DEMO)
    with pytest.raises(NotImplementedError):
        _assemble(calendar_service, DEMO, dataclasses.replace(base, is_partial=True))


@pytest.mark.parametrize(
    "pillar", ["year_pillar", "month_pillar", "day_pillar", "hour_pillar"]
)
def test_missing_pillar_is_not_implemented(
    calendar_service: CalendarService, pillar: str
) -> None:
    base = calendar_service.resolve_birth_moment(DEMO)
    missing = dataclasses.replace(base, **{pillar: None})  # type: ignore[arg-type]
    with pytest.raises(NotImplementedError):
        _assemble(calendar_service, DEMO, missing)


def test_more_than_one_instant_is_not_implemented(
    calendar_service: CalendarService,
) -> None:
    (instant,) = calendar_service.moment_instants(DEMO)
    later = MomentInstant(
        instant_utc=instant.instant_utc + timedelta(minutes=1),
        clock_local=instant.clock_local + timedelta(minutes=1),
    )
    with pytest.raises(NotImplementedError):
        _assemble(calendar_service, DEMO, instants=(instant, later))
