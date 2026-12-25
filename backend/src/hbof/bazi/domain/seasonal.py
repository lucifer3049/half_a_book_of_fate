"""Zodiac branch, sun signs, seasonal states and month commander (T266).

FR-079-FR-081; research R-33, R-34, R-36; data-model §2.33, §2.34; material §2.3, §14.2.

Pure functions over pillars, real minutes and the 001 jie interval: no calendar fact is
computed here. Each returns its value and the `undetermined_fields` it adds. The results
are outputs only and must not feed any other field (FR-084).
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from datetime import timedelta
from itertools import accumulate
from typing import Final

from hbof.bazi.domain.codes import UndeterminedReason
from hbof.bazi.domain.models import (
    CommanderSegment,
    MonthCommander,
    SeasonalStates,
    UndeterminedField,
)
from hbof.bazi.domain.tables.seasonal import (
    COMMANDER_SEGMENTS,
    MONTH_ELEMENTS,
    STATES_FROM_MONTH_ELEMENT,
)
from hbof.calendar import (
    DataQualityGrade,
    GanZhi,
    JieInterval,
    LimitationCode,
    MomentInstant,
)

SEASONAL_STATES_RULE_CODE: Final = "SEASONAL_STATES_MONTH_BRANCH"
MONTH_COMMANDER_RULE_CODE: Final = "MONTH_COMMANDER_XU_LEWU"

type _Fields = tuple[UndeterminedField, ...]


def build_zodiac_branch(
    lichun_year_pillar: GanZhi | None,
) -> tuple[int | None, _Fields]:
    """The zodiac animal always changes at 立春, whatever the year boundary (FR-079)."""
    if lichun_year_pillar is None:
        return None, (
            UndeterminedField(
                "/zodiac_branch", UndeterminedReason.LICHUN_YEAR_UNDETERMINED, None
            ),
        )
    return lichun_year_pillar.branch, ()


def build_sun_signs(
    interval: JieInterval,
    instants: Sequence[MomentInstant],
    window_limitation: LimitationCode | None,
) -> tuple[tuple[int, ...], _Fields]:
    """The signs of the first and last minute, 牡羊 = 0 (FR-079).

    The window lies in one jie interval, so only its zhongqi can change the sign.
    """
    sign = interval.zhongqi.longitude_deg // 30
    signs = _distinct(
        sign if instant.instant_utc >= interval.zhongqi.instant_utc else (sign - 1) % 12
        for instant in (instants[0], instants[-1])
    )
    if len(signs) == 1:
        return signs, ()
    return signs, (
        UndeterminedField(
            "/sun_signs", UndeterminedReason.ZHONGQI_WITHIN_WINDOW, window_limitation
        ),
    )


def build_seasonal_states(
    month: GanZhi | None,
) -> tuple[SeasonalStates | None, _Fields]:
    """The state of each element in the month; not a strength score (FR-080)."""
    if month is None:
        return None, (_without_month("/seasonal_states"),)
    month_element = MONTH_ELEMENTS[month.branch]
    return (
        SeasonalStates(
            month_element=month_element,
            states=tuple(
                STATES_FROM_MONTH_ELEMENT[(element - month_element) % 5]
                for element in range(5)
            ),
            rule_code=SEASONAL_STATES_RULE_CODE,
        ),
        (),
    )


def build_month_commander(
    *,
    month: GanZhi | None,
    interval: JieInterval,
    instants: Sequence[MomentInstant],
    grade: DataQualityGrade,
    window_limitation: LimitationCode | None,
) -> tuple[MonthCommander | None, _Fields]:
    """The hidden stem in command by the time elapsed since the jie (FR-081)."""
    if month is None:
        return None, (_without_month("/month_commander"),)
    segments = COMMANDER_SEGMENTS[month.branch]
    first, last = (
        instant.instant_utc - interval.start_jie.instant_utc
        for instant in (instants[0], instants[-1])
    )
    current = _distinct(_segment_at(segments, elapsed) for elapsed in (first, last))
    commander = MonthCommander(
        jie=interval.start_jie,
        segments=segments,
        current=current,
        elapsed_days=first.days if grade is DataQualityGrade.A else None,
        rule_code=MONTH_COMMANDER_RULE_CODE,
    )
    if len(current) == 1:
        return commander, ()
    return commander, (
        UndeterminedField(
            "/month_commander",
            UndeterminedReason.COMMANDER_BOUNDARY_WITHIN_WINDOW,
            window_limitation,
        ),
    )


def _segment_at(segments: tuple[CommanderSegment, ...], elapsed: timedelta) -> int:
    """The last segment already begun; the final one has no end (FR-081)."""
    ends = accumulate(segment.days for segment in segments[:-1])
    return sum(timedelta(days=end) <= elapsed for end in ends)


def _distinct(values: Iterable[int]) -> tuple[int, ...]:
    return tuple(dict.fromkeys(values))


def _without_month(path: str) -> UndeterminedField:
    return UndeterminedField(path, UndeterminedReason.JIE_UNDETERMINED, None)
