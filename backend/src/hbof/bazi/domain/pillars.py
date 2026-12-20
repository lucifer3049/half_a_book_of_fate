"""Day Master, pillar details, hidden stems & void (tasks T057).

FR-006–FR-012, FR-033, FR-044; data-model §0, §0.2, §2.6–§2.8, §2.11, §2.27.

Pillars arrive as 001 `GanZhi` values (or `None` when undetermined); this module only
looks them up in the BaZi tables and never computes sexagenary values itself (FR-033).
Fields depending on the Day Master are `None` when the day pillar is undetermined, and
year-xun fields are `None` when the year pillar is undetermined (data-model §0.2).
Settings-dependent tables (book-order hidden stems, water-earth growth) arrive in T155;
until then the defaults are fixed here.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Final

from hbof.bazi.domain.codes import (
    EarthGrowth,
    PillarPosition,
    StemTenGod,
    YinYang,
)
from hbof.bazi.domain.models import (
    BaziEvidence,
    DayMaster,
    HiddenStem,
    InVoid,
    PillarDetail,
    Pillars,
    VoidResult,
    XunVoid,
)
from hbof.bazi.domain.tables.growth import growth_stage
from hbof.bazi.domain.tables.hidden_stems import hidden_stems
from hbof.bazi.domain.tables.nayin import nayin
from hbof.bazi.domain.tables.ten_gods import ten_god
from hbof.bazi.domain.tables.xunkong import XunVoidEntry, xun_void
from hbof.calendar import GanZhi

DAY_MASTER_RULE_CODE: Final = "DAY_MASTER_FROM_DAY_STEM"
GROWTH_STAGE_RULE_CODE: Final = "GROWTH_STAGE_FIRE_EARTH"
_EARTH_GROWTH: Final = EarthGrowth.FIRE_EARTH

# Material §4.2 branch elements, 子 through 亥 (wood 0 … water 4, data-model §0).
_BRANCH_ELEMENTS: Final = (4, 2, 0, 0, 2, 1, 1, 2, 3, 3, 2, 4)
# Romanized branch names for hidden-stem lookup codes, e.g. HIDDEN_STEMS_SOFTWARE_SI.
_BRANCH_CODES: Final = (
    "ZI",
    "CHOU",
    "YIN",
    "MAO",
    "CHEN",
    "SI",
    "WU",
    "WEI",
    "SHEN",
    "YOU",
    "XU",
    "HAI",
)


def _stem_element(stem: int) -> int:
    return stem // 2


def _yin_yang(value: int) -> YinYang:
    return YinYang.YANG if value % 2 == 0 else YinYang.YIN


def build_day_master(day: GanZhi) -> DayMaster:
    """The day stem as Day Master with its element and polarity (FR-006)."""
    return DayMaster(
        stem=day.stem,
        element=_stem_element(day.stem),
        yin_yang=_yin_yang(day.stem),
        evidence=BaziEvidence(
            rule_code=DAY_MASTER_RULE_CODE,
            positions=(PillarPosition.DAY,),
            stems=(day.stem,),
            branches=(),
            values={"day_master": day.stem},
        ),
    )


def build_hidden_stems(branch: int, day_stem: int | None) -> tuple[HiddenStem, ...]:
    """The branch's hidden stems in qi order with weight and Ten God (FR-009)."""
    rule_code = f"HIDDEN_STEMS_SOFTWARE_{_BRANCH_CODES[branch]}"
    return tuple(
        HiddenStem(
            stem=entry.stem,
            element=_stem_element(entry.stem),
            qi_position=entry.qi_position,
            weight=Decimal(entry.weight_tenths).scaleb(-1),
            ten_god=None if day_stem is None else ten_god(day_stem, entry.stem),
            rule_code=rule_code,
        )
        for entry in hidden_stems(branch)
    )


def _stem_ten_god(
    position: PillarPosition, stem: int, day_stem: int | None
) -> StemTenGod | None:
    if day_stem is None:
        return None
    if position is PillarPosition.DAY:
        return StemTenGod.DAY_MASTER
    return StemTenGod(ten_god(day_stem, stem).value)


def _growth_evidence(
    position: PillarPosition, branch: int, day_stem: int
) -> BaziEvidence:
    return BaziEvidence(
        rule_code=GROWTH_STAGE_RULE_CODE,
        positions=(position,),
        stems=(day_stem,),
        branches=(branch,),
        values={"day_master": day_stem, "earth_growth": _EARTH_GROWTH.value},
    )


def _in_xun_void(branch: int, xun: XunVoidEntry | None) -> bool | None:
    return None if xun is None else branch in xun.void_branches


def _pillar_detail(
    position: PillarPosition,
    ganzhi: GanZhi,
    day: GanZhi | None,
    year: GanZhi | None,
) -> PillarDetail:
    day_stem = None if day is None else day.stem
    day_xun = None if day is None else xun_void(day)
    year_xun = None if year is None else xun_void(year)
    return PillarDetail(
        position=position,
        ganzhi=ganzhi,
        stem_element=_stem_element(ganzhi.stem),
        branch_element=_BRANCH_ELEMENTS[ganzhi.branch],
        stem_yin_yang=_yin_yang(ganzhi.stem),
        branch_yin_yang=_yin_yang(ganzhi.branch),
        stem_ten_god=_stem_ten_god(position, ganzhi.stem, day_stem),
        hidden_stems=build_hidden_stems(ganzhi.branch, day_stem),
        growth_stage=None
        if day_stem is None
        else growth_stage(day_stem, ganzhi.branch),
        growth_stage_evidence=(
            None
            if day_stem is None
            else _growth_evidence(position, ganzhi.branch, day_stem)
        ),
        nayin=nayin(ganzhi),
        in_void=InVoid(
            day_xun=_in_xun_void(ganzhi.branch, day_xun),
            year_xun=_in_xun_void(ganzhi.branch, year_xun),
        ),
    )


def build_pillars(
    *,
    year: GanZhi | None,
    month: GanZhi | None,
    day: GanZhi | None,
    hour: GanZhi | None,
) -> Pillars:
    """Per-pillar details (FR-007–FR-012); undetermined pillars stay `None`."""

    def detail(position: PillarPosition, ganzhi: GanZhi | None) -> PillarDetail | None:
        return None if ganzhi is None else _pillar_detail(position, ganzhi, day, year)

    return Pillars(
        year=detail(PillarPosition.YEAR, year),
        month=detail(PillarPosition.MONTH, month),
        day=detail(PillarPosition.DAY, day),
        hour=detail(PillarPosition.HOUR, hour),
    )


def _xun_result(
    basis: GanZhi | None,
    pillars: tuple[tuple[PillarPosition, GanZhi | None], ...],
) -> XunVoid | None:
    if basis is None:
        return None
    entry = xun_void(basis)
    return XunVoid(
        xun_head_index=entry.xun_head_index,
        void_branches=entry.void_branches,
        hit_positions=tuple(
            position
            for position, ganzhi in pillars
            if ganzhi is not None and ganzhi.branch in entry.void_branches
        ),
    )


def build_void(
    *,
    year: GanZhi | None,
    month: GanZhi | None,
    day: GanZhi | None,
    hour: GanZhi | None,
) -> VoidResult:
    """Primary void from the day xun, secondary from the year xun (FR-012)."""
    pillars = (
        (PillarPosition.YEAR, year),
        (PillarPosition.MONTH, month),
        (PillarPosition.DAY, day),
        (PillarPosition.HOUR, hour),
    )
    return VoidResult(
        day_xun=_xun_result(day, pillars), year_xun=_xun_result(year, pillars)
    )
