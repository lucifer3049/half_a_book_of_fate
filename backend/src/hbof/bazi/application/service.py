"""BaZi application service (tasks T047, T085; FR-002–FR-004, FR-051, FR-053; R-05).

Validates inputs in fixed FR-050 / R-05 order:
1. gender required → `BAZI_GENDER_REQUIRED`
2. gender value → `BAZI_GENDER_INVALID`
3. `bazi_settings` (alphabetical key order) → `BAZI_UNKNOWN_RULE_SETTING`
4. fill explicit BaZi calendar defaults (FR-003) → `resolve_birth_moment`
   (propagating `CalendarError` unchanged, FR-004)
5. delegate chart assembly to `hbof.bazi.domain.chart.assemble_bazi_chart` (stub in 2C).

`timeline` runs the same steps 1–4, then hands `CalendarService.moment_instants` and
`jie_interval_at` to the domain as callbacks (T085; R-07).

Stateless, thread-safe, and never logs any input content.
"""

from __future__ import annotations

import dataclasses

from hbof.bazi.domain.chart import assemble_bazi_chart, build_timeline
from hbof.bazi.domain.codes import Gender
from hbof.bazi.domain.models import (
    BaziChartInput,
    BaziChartResult,
    BaziRuleSettings,
    DayunTimeline,
    LiunianEntry,
)
from hbof.bazi.domain.rule_version import BAZI_RULE_VERSION
from hbof.bazi.domain.settings import (
    default_bazi_settings,
    fill_calendar_defaults,
    resolve_bazi_settings,
    validate_gender,
)
from hbof.calendar import BirthMomentInput, CalendarService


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

    def chart(self, inp: BaziChartInput) -> BaziChartResult:
        gender, bazi_settings, moment = self._validated(inp)
        calendar_result = self._calendar.resolve_birth_moment(moment)
        instants = self._calendar.moment_instants(moment)
        return assemble_bazi_chart(
            calendar_result=calendar_result,
            instants=instants,
            gender=gender,
            settings=bazi_settings,
        )

    def timeline(
        self, inp: BaziChartInput
    ) -> tuple[DayunTimeline, tuple[LiunianEntry, ...]]:
        """Dayun timeline and Liunian list of a grade A input (T085).

        Same validation and calendar errors as `chart`. Grade B/C/D windows, missing
        year or month pillars and candidate charts are not handled yet (`ValueError`
        from the domain; T137, T142).
        """
        gender, bazi_settings, moment = self._validated(inp)
        return build_timeline(
            calendar_result=self._calendar.resolve_birth_moment(moment),
            moment=moment,
            gender=gender,
            settings=bazi_settings,
            moment_instants=self._calendar.moment_instants,
            jie_interval_at=self._calendar.jie_interval_at,
        )

    def rule_version(self) -> str:
        return BAZI_RULE_VERSION

    def default_settings(self) -> BaziRuleSettings:
        return default_bazi_settings()


def build_bazi_service(calendar: CalendarService) -> BaziService:
    """Construct a `BaziService` backed by the shared `CalendarService`."""
    return BaziService(calendar)
