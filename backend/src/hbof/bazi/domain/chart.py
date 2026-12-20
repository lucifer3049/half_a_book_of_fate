"""BaZi chart assembly entry point (tasks T047; stub until Phase 3+)."""

from __future__ import annotations

from hbof.bazi.domain.codes import Gender
from hbof.bazi.domain.models import (
    BaziChartResult,
    BaziRuleSettings,
)
from hbof.calendar import CalendarResult, MomentInstant


def assemble_bazi_chart(
    *,
    calendar_result: CalendarResult,
    instants: tuple[MomentInstant, ...],
    gender: Gender,
    settings: BaziRuleSettings,
) -> BaziChartResult:
    """Assemble a complete or candidate BaZi chart from calendar results.

    Phase 2C skeleton only: chart computation is implemented incrementally in
    Phases 3–9 (US1–US7).
    """
    raise NotImplementedError("BaZi chart assembly is implemented in Phase 3+")
