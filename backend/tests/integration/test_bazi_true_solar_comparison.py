"""T199: shichen with and without the true-solar-time correction (FR-073; US9 #3; R-27).

data-model §2.31. The comparison exists exactly when 001 raises
`TRUE_SOLAR_TIME_SENSITIVE`; both sides are 001's own `shichen`, and `uncorrected` /
`corrected` keep their meaning whichever setting the chart uses.

Expected shichen are worked out by hand for Taichung (120.68°E, 2 min 43 s ahead of the
UTC+8 meridian) with the equation of time of the date (`equation_of_time.csv` gives the
same size and sign): about +2 min on 25 April, -14 min on 11 February, +16 min on
3 November, +6 min on 20 September. Synthetic inputs only (constitution VII).
"""

from __future__ import annotations

import dataclasses
from typing import Any, Final, NamedTuple, cast

import pytest

from hbof.bazi import (
    BaziChart,
    BaziChartInput,
    BaziChartResult,
    BaziService,
    TrueSolarTimeComparison,
    build_bazi_service,
)
from hbof.bazi.domain.settings import fill_calendar_defaults
from hbof.calendar import (
    BirthMomentInput,
    BoundaryFlagCode,
    CalendarResult,
    CalendarService,
    GregorianDateParts,
    MinuteTime,
    TrueSolarTime,
    UnknownTime,
)

TAICHUNG_LONGITUDE: Final = 120.68
SETTINGS: Final = ("off", "on")


class Case(NamedTuple):
    date: tuple[int, int, int]
    clock: tuple[int, int]
    uncorrected: str
    corrected: str
    # `/pillars/<position>` of the flag's `bazi_affected_fields`.
    changed_pillars: tuple[str, ...]


CASES: Final = {
    # 06:58 + 5 min.
    "hour-only": Case((1988, 4, 25), (6, 58), "mao", "chen", ("hour",)),
    # 00:05 - 11 min: the evening before, whose late zi belongs to the same day.
    "across-midnight": Case((1990, 2, 11), (0, 5), "early_zi", "late_zi", ()),
    # 22:50 + 19 min.
    "into-late-zi": Case((1990, 11, 3), (22, 50), "hai", "late_zi", ("day", "hour")),
    # Clocks read 07:56, one hour ahead: 06:56 standard time (mao) + 9 min.
    "summer-time": Case((1979, 9, 20), (7, 56), "mao", "chen", ("hour",)),
}


class CountingCalendar:
    """Passes everything on to the real service and records `resolve_birth_moment`."""

    def __init__(self, calendar: CalendarService) -> None:
        self._calendar = calendar
        self.resolved: list[BirthMomentInput] = []

    def resolve_birth_moment(self, inp: BirthMomentInput) -> CalendarResult:
        self.resolved.append(inp)
        return self._calendar.resolve_birth_moment(inp)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._calendar, name)


def _moment(
    case: Case, true_solar_time: str, longitude: float | None = TAICHUNG_LONGITUDE
) -> BirthMomentInput:
    return BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(*case.date),
        time=MinuteTime(hour=case.clock[0], minute=case.clock[1]),
        timezone="Asia/Taipei",
        longitude=longitude,
        settings=fill_calendar_defaults({"true_solar_time": true_solar_time}),
    )


@pytest.fixture
def calendar(calendar_service: CalendarService) -> CountingCalendar:
    return CountingCalendar(calendar_service)


@pytest.fixture
def service(calendar: CountingCalendar) -> BaziService:
    return build_bazi_service(cast(CalendarService, calendar))


def _chart(result: BaziChartResult) -> BaziChart:
    assert result.chart is not None
    return result.chart


@pytest.mark.parametrize("setting", SETTINGS)
@pytest.mark.parametrize("name", CASES)
def test_comparison_holds_both_shichen(
    service: BaziService,
    calendar: CountingCalendar,
    calendar_service: CalendarService,
    name: str,
    setting: str,
) -> None:
    case = CASES[name]
    moment = _moment(case, setting)
    result = service.chart(BaziChartInput(moment=moment, gender="female"))

    comparison = result.true_solar_time_comparison
    assert isinstance(comparison, TrueSolarTimeComparison)
    assert comparison.uncorrected.code.value == case.uncorrected
    assert comparison.corrected.code.value == case.corrected
    uncorrected, corrected = (
        calendar_service.resolve_birth_moment(_moment(case, side)).shichen
        for side in SETTINGS
    )
    assert comparison == TrueSolarTimeComparison(
        uncorrected=uncorrected, corrected=corrected
    )
    used = comparison.uncorrected if setting == "off" else comparison.corrected
    assert result.calendar.shichen == used
    assert result.calendar.settings_applied.true_solar_time is TrueSolarTime(setting)

    # The second query differs from the first in this one setting only.
    first, second = calendar.resolved
    assert dict(cast(Any, second.settings)) == {
        **dict(cast(Any, first.settings)),
        "true_solar_time": "on" if setting == "off" else "off",
    }
    assert dataclasses.replace(second, settings=first.settings) == first


@pytest.mark.parametrize("name", CASES)
def test_flag_lists_the_pillars_that_differ(service: BaziService, name: str) -> None:
    case = CASES[name]
    off, on = (
        _chart(
            service.chart(BaziChartInput(moment=_moment(case, side), gender="female"))
        )
        for side in SETTINGS
    )
    for chart in (off, on):
        extension = next(
            item
            for item in chart.boundary_flag_extensions
            if item.code is BoundaryFlagCode.TRUE_SOLAR_TIME_SENSITIVE
        )
        listed = tuple(
            position
            for position in ("year", "month", "day", "hour")
            if f"/pillars/{position}" in extension.bazi_affected_fields
        )
        assert listed == case.changed_pillars
        assert (extension.bazi_affected_fields == ()) is (case.changed_pillars == ())
    differing = tuple(
        position
        for position in ("year", "month", "day", "hour")
        if getattr(off.pillars, position).ganzhi != getattr(on.pillars, position).ganzhi
    )
    assert differing == case.changed_pillars


@pytest.mark.parametrize(
    "moment",
    [
        # Corrected and uncorrected are both 午.
        pytest.param(
            _moment(CASES["hour-only"]._replace(clock=(12, 0)), "off"),
            id="same-shichen",
        ),
        pytest.param(_moment(CASES["hour-only"], "off", None), id="no-longitude"),
        pytest.param(
            dataclasses.replace(_moment(CASES["hour-only"], "off"), time=UnknownTime()),
            id="unknown-hour",
        ),
    ],
)
def test_without_the_flag_there_is_no_comparison_and_one_query(
    service: BaziService, calendar: CountingCalendar, moment: BirthMomentInput
) -> None:
    result = service.chart(BaziChartInput(moment=moment, gender="male"))
    assert BoundaryFlagCode.TRUE_SOLAR_TIME_SENSITIVE not in {
        flag.code for flag in result.calendar.boundary_flags
    }
    assert result.true_solar_time_comparison is None
    assert len(calendar.resolved) == 1


def test_a_failing_second_query_is_not_swallowed(
    calendar_service: CalendarService,
) -> None:
    class FailingSecondTime(CountingCalendar):
        def resolve_birth_moment(self, inp: BirthMomentInput) -> CalendarResult:
            if self.resolved:
                raise RuntimeError("second query failed")
            return super().resolve_birth_moment(inp)

    service = build_bazi_service(
        cast(CalendarService, FailingSecondTime(calendar_service))
    )
    moment = _moment(CASES["hour-only"], "off")
    with pytest.raises(RuntimeError, match="second query failed"):
        service.chart(BaziChartInput(moment=moment, gender="male"))
