"""BaZi application service (tasks T047, T107, T143; research R-05).

FR-002–FR-004, FR-037–FR-039, FR-051, FR-053, FR-073.

Validates inputs in fixed FR-050 / R-05 order:
1. gender required → `BAZI_GENDER_REQUIRED`
2. gender value → `BAZI_GENDER_INVALID`
3. `bazi_settings` (alphabetical key order) → `BAZI_UNKNOWN_RULE_SETTING`
4. fill explicit BaZi calendar defaults (FR-003) → `resolve_birth_moment`
   (propagating `CalendarError` unchanged, FR-004)
5. delegate chart assembly to `hbof.bazi.domain.chart.assemble_bazi_chart`, handing
   it the real instants of the window and `CalendarService.jie_interval_at` (R-07):
   one chart of any grade, or two candidates when the window crosses a jie

When 001 reports that the true-solar-time correction changes the shichen, step 4 is
followed by a second query with only that setting flipped (R-27).

Stateless, thread-safe, and never logs any input content.
"""

from __future__ import annotations

import dataclasses

from hbof.bazi.domain.chart import assemble_bazi_chart
from hbof.bazi.domain.codes import Gender
from hbof.bazi.domain.models import (
    BaziChartInput,
    BaziChartResult,
    BaziRuleSettings,
    TrueSolarTimeComparison,
)
from hbof.bazi.domain.rule_version import BAZI_RULE_VERSION
from hbof.bazi.domain.settings import (
    default_bazi_settings,
    fill_calendar_defaults,
    resolve_bazi_settings,
    validate_gender,
)
from hbof.calendar import (
    BirthMomentInput,
    BoundaryFlagCode,
    CalendarResult,
    CalendarService,
    TrueSolarTime,
)


class BaziService:
    """Stateless BaZi chart calculation service (python-interface §3)."""

    def __init__(self, calendar: CalendarService) -> None:
        self._calendar = calendar

    @staticmethod
    def _validated(
        inp: BaziChartInput,
    ) -> tuple[Gender, BaziRuleSettings, BirthMomentInput]:
        """Steps 1–3 and the FR-003 calendar defaults, in FR-050 / R-05 order."""
        gender = validate_gender(inp.gender)
        bazi_settings = resolve_bazi_settings(inp.bazi_settings)
        moment = dataclasses.replace(
            inp.moment,
            settings=fill_calendar_defaults(inp.moment.settings),
        )
        return gender, bazi_settings, moment

    def _true_solar_time_comparison(
        self, moment: BirthMomentInput, result: CalendarResult
    ) -> TrueSolarTimeComparison | None:
        """Both shichen when 001 flags that the correction changes it (§2.31)."""
        if not any(
            flag.code is BoundaryFlagCode.TRUE_SOLAR_TIME_SENSITIVE
            for flag in result.boundary_flags
        ):
            return None
        is_corrected = result.settings_applied.true_solar_time is TrueSolarTime.ON
        flipped = TrueSolarTime.OFF if is_corrected else TrueSolarTime.ON
        other = self._calendar.resolve_birth_moment(
            dataclasses.replace(
                moment,
                settings={
                    **fill_calendar_defaults(moment.settings),
                    "true_solar_time": flipped.value,
                },
            )
        )
        uncorrected, corrected = (other, result) if is_corrected else (result, other)
        if uncorrected.shichen is None or corrected.shichen is None:
            raise ValueError("001 raises this flag only for an exact birth time")
        return TrueSolarTimeComparison(
            uncorrected=uncorrected.shichen, corrected=corrected.shichen
        )

    def chart(self, inp: BaziChartInput) -> BaziChartResult:
        gender, bazi_settings, moment = self._validated(inp)
        calendar_result = self._calendar.resolve_birth_moment(moment)
        instants = self._calendar.moment_instants(moment)
        return assemble_bazi_chart(
            calendar_result=calendar_result,
            moment=moment,
            instants=instants,
            gender=gender,
            settings=bazi_settings,
            jie_interval_at=self._calendar.jie_interval_at,
            true_solar_time_comparison=self._true_solar_time_comparison(
                moment, calendar_result
            ),
        )

    def rule_version(self) -> str:
        return BAZI_RULE_VERSION

    def default_settings(self) -> BaziRuleSettings:
        return default_bazi_settings()


def build_bazi_service(calendar: CalendarService) -> BaziService:
    """Construct a `BaziService` backed by the shared `CalendarService`."""
    return BaziService(calendar)
