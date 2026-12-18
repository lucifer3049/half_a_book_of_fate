"""Shichen (時辰) intervals, late zi and the effective date (T111).

FR-018, FR-019; data-model §1.2, §2.8; research R-08; li-fa-he-xin.md §2.6, §11.3.

The judgment time is a naive local wall-clock reading (local standard time in grade A;
true solar time in US5). Intervals are `[start, end)`: late zi `[23:00, 24:00)`, early
zi `[00:00, 01:00)`, 丑 `[01:00, 03:00)` … 亥 `[21:00, 23:00)`. Seconds never change the
interval (10:59:40 is still 巳, R-08).

Late zi (data-model §2.8):

| late_zi_day | late_zi_hour_stem_basis | day pillar day | hour stem day |
|-------------|-------------------------|----------------|---------------|
| advance     | follow_day_pillar       | next day       | next day      |
| no_advance  | follow_day_pillar       | same day       | same day      |
| any         | next_day                | per day rule   | next day      |
| any         | original_day            | per day rule   | same day      |

Outside late zi the day pillar and the hour stem use the judgment date. Pure: no I/O,
no clock, no time zones.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Final

from hbof.calendar.domain.models import (
    CalendarRuleSettings,
    JudgmentBasis,
    LateZiDay,
    LateZiHourStemBasis,
    ShichenCode,
    ShichenResult,
    ZiPart,
)

_ONE_DAY: Final = timedelta(days=1)
_BY_HOUR: Final[dict[int, ShichenCode]] = {
    hour: code for code in ShichenCode for hour in range(code.start_hour, code.end_hour)
}
_ZI_PART: Final = {ShichenCode.LATE_ZI: ZiPart.LATE, ShichenCode.EARLY_ZI: ZiPart.EARLY}


def _require_naive(judgment_local: datetime) -> datetime:
    if judgment_local.tzinfo is not None:
        raise ValueError("the judgment time must be a naive local reading")
    return judgment_local


def shichen_of(judgment_local: datetime) -> ShichenCode:
    """The shichen whose `[start, end)` hour interval holds the judgment time."""
    return _BY_HOUR[_require_naive(judgment_local).hour]


def judge_shichen(
    judgment_local: datetime, *, basis: JudgmentBasis, settings: CalendarRuleSettings
) -> ShichenResult:
    """Shichen, zi part, effective date and hour-stem day of a judgment time."""
    code = shichen_of(judgment_local)
    judgment_date = judgment_local.date()
    next_day = judgment_date + _ONE_DAY
    late = code is ShichenCode.LATE_ZI
    advanced = late and settings.late_zi_day is LateZiDay.ADVANCE
    effective_date = next_day if advanced else judgment_date
    if not late:
        hour_stem_day = judgment_date
    elif settings.late_zi_hour_stem_basis is LateZiHourStemBasis.NEXT_DAY:
        hour_stem_day = next_day
    elif settings.late_zi_hour_stem_basis is LateZiHourStemBasis.ORIGINAL_DAY:
        hour_stem_day = judgment_date
    else:  # follow_day_pillar
        hour_stem_day = effective_date
    return ShichenResult(
        code=code,
        branch=code.branch,
        zi_part=_ZI_PART.get(code),
        judgment_basis=basis,
        judgment_local=judgment_local,
        judgment_date=judgment_date,
        late_zi_advanced=advanced,
        effective_date=effective_date,
        hour_stem_basis_day=hour_stem_day,
    )
