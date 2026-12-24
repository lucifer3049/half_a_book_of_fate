"""Tai Yuan, Tai Xi, Ming Gong and Shen Gong (T201).

FR-070, FR-071, FR-073; research R-23; data-model §2.30; material §6.9.

Pure functions over pillars, real minutes and the 001 jie interval: no calendar fact is
computed here. Stems count from 甲 = 0 and branches from 子 = 0. The results are outputs
only and must not feed any other field (FR-072).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import datetime, timedelta

from hbof.bazi.domain.codes import (
    AuxiliaryPillarRule,
    PillarPosition,
    UndeterminedReason,
)
from hbof.bazi.domain.models import (
    AuxiliaryPillar,
    AuxiliaryPillars,
    PalaceBasis,
    PalaceCandidates,
    Palaces,
    ShenGong,
    TransitionInstant,
    UndeterminedField,
)
from hbof.bazi.domain.tables.nayin import nayin
from hbof.calendar import (
    DataQualityGrade,
    GanZhi,
    JieInterval,
    LimitationCode,
    MomentInstant,
    ganzhi_of,
    ganzhi_offset,
)


def _pillar(ganzhi: GanZhi, rule_code: AuxiliaryPillarRule) -> AuxiliaryPillar:
    return AuxiliaryPillar(ganzhi=ganzhi, nayin=nayin(ganzhi), rule_code=rule_code)


def tai_yuan(month: GanZhi) -> AuxiliaryPillar:
    """胎元: the month stem moved on by one, the month branch by three."""
    return _pillar(
        ganzhi_of((month.stem + 1) % 10, (month.branch + 3) % 12),
        AuxiliaryPillarRule.TAI_YUAN_MONTH_STEM1_BRANCH3,
    )


def tai_xi(day: GanZhi) -> AuxiliaryPillar:
    """胎息: the partners of the day stem (五合) and the day branch (六合)."""
    return _pillar(
        ganzhi_of((day.stem + 5) % 10, (1 - day.branch) % 12),
        AuxiliaryPillarRule.TAI_XI_DAY_COMBINATION,
    )


def palace_pillars(
    *, year_stem: int, palace_month_branch: int, hour_branch: int
) -> tuple[AuxiliaryPillar, ShenGong]:
    """命宮 and both 身宮 for a 立春-year stem, a palace month and an hour branch."""

    def palace(branch: int, rule_code: AuxiliaryPillarRule) -> AuxiliaryPillar:
        # 五虎遁: a 甲 year starts at 丙寅, each later year stem 12 places on. 子 and 丑
        # come after 亥 and keep the stem sequence of the same year.
        places_after_yin = (branch - 2) % 12
        return _pillar(
            ganzhi_offset(ganzhi_of(2, 2), 12 * year_stem + places_after_yin),
            rule_code,
        )

    ming_gong_branch = (5 - palace_month_branch - hour_branch) % 12
    return (
        palace(ming_gong_branch, AuxiliaryPillarRule.MING_GONG_ZHONGQI),
        ShenGong(
            modern=palace(
                (palace_month_branch + hour_branch + 1) % 12,
                AuxiliaryPillarRule.SHEN_GONG_MODERN_ZHONGQI,
            ),
            classical=palace(
                (ming_gong_branch + 6) % 12,
                AuxiliaryPillarRule.SHEN_GONG_CLASSICAL_OPPOSITE,
            ),
        ),
    )


def _palaces(
    *,
    interval: JieInterval,
    is_after_zhongqi: bool,
    zhongqi_distance: timedelta | None,
    sensitivity_window: timedelta,
    year_stem: int,
    hour_branch: int,
) -> Palaces:
    """The palaces on one side of the zhongqi; the distance is None unless exact."""
    # From its zhongqi on, a jie month counts as the next palace month (material §6.9).
    months_past_the_jie = 1 if is_after_zhongqi else 0
    palace_month_branch = (interval.month_branch + months_past_the_jie) % 12
    ming_gong, shen_gong = palace_pillars(
        year_stem=year_stem,
        palace_month_branch=palace_month_branch,
        hour_branch=hour_branch,
    )
    return Palaces(
        ming_gong=ming_gong,
        shen_gong=shen_gong,
        basis=PalaceBasis(
            palace_month_branch=palace_month_branch,
            is_after_zhongqi=is_after_zhongqi,
            zhongqi=interval.zhongqi,
            zhongqi_distance_minutes=(
                None
                if zhongqi_distance is None
                else zhongqi_distance // timedelta(minutes=1)
            ),
            is_near_zhongqi=(
                zhongqi_distance is not None and zhongqi_distance <= sensitivity_window
            ),
            year_stem=year_stem,
            hour_branch=hour_branch,
        ),
    )


def _build_palaces(
    *,
    lichun_year_pillar: GanZhi,
    hour: GanZhi,
    instants: tuple[MomentInstant, ...],
    grade: DataQualityGrade,
    sensitivity_window: timedelta,
    jie_interval_at: Callable[[datetime], JieInterval],
    clock_local_at: Callable[[datetime], datetime],
) -> Palaces | PalaceCandidates:
    """The palaces of the window, or both results when a zhongqi falls inside it."""
    first = instants[0].instant_utc
    # The month pillar is determined, so the whole window lies in this one interval.
    interval = jie_interval_at(first)
    zhongqi = interval.zhongqi

    def palaces(*, is_after_zhongqi: bool) -> Palaces:
        return _palaces(
            interval=interval,
            is_after_zhongqi=is_after_zhongqi,
            zhongqi_distance=(
                abs(first - zhongqi.instant_utc)
                if grade is DataQualityGrade.A
                else None
            ),
            sensitivity_window=sensitivity_window,
            year_stem=lichun_year_pillar.stem,
            hour_branch=hour.branch,
        )

    sides = {instant.instant_utc >= zhongqi.instant_utc for instant in instants}
    if len(sides) == 1:
        return palaces(is_after_zhongqi=sides.pop())
    return PalaceCandidates(
        transition=TransitionInstant(
            term_code=zhongqi.code,
            instant_utc=zhongqi.instant_utc,
            clock_local=clock_local_at(zhongqi.instant_utc),
        ),
        before_transition=palaces(is_after_zhongqi=False),
        after_transition=palaces(is_after_zhongqi=True),
    )


def build_auxiliary_pillars(
    *,
    month: GanZhi | None,
    day: GanZhi | None,
    hour: GanZhi | None,
    upstream_codes: Mapping[PillarPosition, LimitationCode | None],
    lichun_year_pillar: GanZhi | None,
    instants: tuple[MomentInstant, ...],
    grade: DataQualityGrade,
    sensitivity_window_minutes: int,
    jie_interval_at: Callable[[datetime], JieInterval],
    clock_local_at: Callable[[datetime], datetime],
) -> tuple[AuxiliaryPillars, tuple[UndeterminedField, ...]]:
    """The auxiliary pillars of one chart and the `undetermined_fields` they add.

    `instants` are the real minutes of the chart's window, exactly one for grade A.
    `clock_local_at` writes a transition as local clocks read it.
    """
    fields: list[UndeterminedField] = []

    def undetermined(
        name: str, reason: UndeterminedReason, upstream: LimitationCode | None = None
    ) -> None:
        fields.append(UndeterminedField(f"/auxiliary_pillars/{name}", reason, upstream))

    if month is None:
        undetermined("tai_yuan", UndeterminedReason.JIE_UNDETERMINED)
    if day is None:
        undetermined(
            "tai_xi",
            UndeterminedReason.DAY_PILLAR_UNDETERMINED,
            upstream_codes.get(PillarPosition.DAY),
        )

    palaces: Palaces | PalaceCandidates | None = None
    if hour is None:
        undetermined(
            "palaces",
            UndeterminedReason.HOUR_PILLAR_UNDETERMINED,
            upstream_codes.get(PillarPosition.HOUR),
        )
    elif month is None:
        undetermined("palaces", UndeterminedReason.JIE_UNDETERMINED)
    elif lichun_year_pillar is None:
        undetermined("palaces", UndeterminedReason.LICHUN_YEAR_UNDETERMINED)
    else:
        palaces = _build_palaces(
            lichun_year_pillar=lichun_year_pillar,
            hour=hour,
            instants=instants,
            grade=grade,
            sensitivity_window=timedelta(minutes=sensitivity_window_minutes),
            jie_interval_at=jie_interval_at,
            clock_local_at=clock_local_at,
        )
        if isinstance(palaces, PalaceCandidates):
            undetermined(
                "palaces",
                UndeterminedReason.ZHONGQI_WITHIN_WINDOW,
                LimitationCode.MINUTE_UNKNOWN,
            )

    return (
        AuxiliaryPillars(
            tai_yuan=None if month is None else tai_yuan(month),
            tai_xi=None if day is None else tai_xi(day),
            palaces=palaces if isinstance(palaces, Palaces) else None,
            palace_candidates=(
                palaces if isinstance(palaces, PalaceCandidates) else None
            ),
        ),
        tuple(fields),
    )
