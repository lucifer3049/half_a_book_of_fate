"""Day Master, pillar details, hidden stems & void (tasks T057).

FR-006–FR-012, FR-033, FR-044, FR-085; data-model §0, §0.2, §2.6–§2.8, §2.11, §2.27.

Pillars arrive as 001 `GanZhi` values (or `None` when undetermined); this module only
looks them up in the BaZi tables and never computes sexagenary values itself (FR-033).
Fields depending on the Day Master are `None` when the day pillar is undetermined, and
year-xun fields are `None` when the year pillar is undetermined (data-model §0.2).
`settings` selects the hidden-stem order and the earth growth table, and the rule codes
name the table actually used (FR-009, FR-010, FR-040; data-model §2.27).
"""

from __future__ import annotations

from collections.abc import Mapping
from decimal import Decimal
from types import MappingProxyType
from typing import Final

from hbof.bazi.domain.codes import (
    EarthGrowth,
    HiddenStemOrder,
    PillarPosition,
    StemTenGod,
    YinYang,
)
from hbof.bazi.domain.models import (
    BaziEvidence,
    BaziRuleSettings,
    DayMaster,
    HiddenStem,
    InVoid,
    PillarDetail,
    Pillars,
    PillarVoid,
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
# Rule codes per setting; the BOOK and WATER_EARTH codes were approved on 2026-12-20
# (data-model §2.27).
_GROWTH_STAGE_RULE_CODES: Final[Mapping[EarthGrowth, str]] = MappingProxyType(
    {
        EarthGrowth.FIRE_EARTH: "GROWTH_STAGE_FIRE_EARTH",
        EarthGrowth.WATER_EARTH: "GROWTH_STAGE_WATER_EARTH",
    }
)
_HIDDEN_STEM_RULE_PREFIXES: Final[Mapping[HiddenStemOrder, str]] = MappingProxyType(
    {
        HiddenStemOrder.SOFTWARE: "HIDDEN_STEMS_SOFTWARE",
        HiddenStemOrder.BOOK: "HIDDEN_STEMS_BOOK",
    }
)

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


def build_hidden_stems(
    branch: int, day_stem: int | None, *, settings: BaziRuleSettings
) -> tuple[HiddenStem, ...]:
    """The branch's hidden stems in qi order with weight and Ten God (FR-009)."""
    order = settings.hidden_stem_order
    rule_code = f"{_HIDDEN_STEM_RULE_PREFIXES[order]}_{_BRANCH_CODES[branch]}"
    return tuple(
        HiddenStem(
            stem=entry.stem,
            element=_stem_element(entry.stem),
            qi_position=entry.qi_position,
            weight=Decimal(entry.weight_tenths).scaleb(-1),
            ten_god=None if day_stem is None else ten_god(day_stem, entry.stem),
            rule_code=rule_code,
        )
        for entry in hidden_stems(branch, order)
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
    position: PillarPosition, branch: int, day_stem: int, earth_growth: EarthGrowth
) -> BaziEvidence:
    return BaziEvidence(
        rule_code=_GROWTH_STAGE_RULE_CODES[earth_growth],
        positions=(position,),
        stems=(day_stem,),
        branches=(branch,),
        values={"day_master": day_stem, "earth_growth": earth_growth.value},
    )


def _in_xun_void(branch: int, xun: XunVoidEntry | None) -> bool | None:
    return None if xun is None else branch in xun.void_branches


def _pillar_void(ganzhi: GanZhi) -> PillarVoid:
    """The void of the pillar's own xun; no other pillar or setting counts (FR-085)."""
    xun = xun_void(ganzhi)
    return PillarVoid(
        xun_head_index=xun.xun_head_index, void_branches=xun.void_branches
    )


def _pillar_detail(
    position: PillarPosition,
    ganzhi: GanZhi,
    day: GanZhi | None,
    year: GanZhi | None,
    settings: BaziRuleSettings,
) -> PillarDetail:
    day_stem = None if day is None else day.stem
    day_xun = None if day is None else xun_void(day)
    year_xun = None if year is None else xun_void(year)
    earth_growth = settings.earth_growth
    return PillarDetail(
        position=position,
        ganzhi=ganzhi,
        stem_element=_stem_element(ganzhi.stem),
        branch_element=_BRANCH_ELEMENTS[ganzhi.branch],
        stem_yin_yang=_yin_yang(ganzhi.stem),
        branch_yin_yang=_yin_yang(ganzhi.branch),
        stem_ten_god=_stem_ten_god(position, ganzhi.stem, day_stem),
        hidden_stems=build_hidden_stems(ganzhi.branch, day_stem, settings=settings),
        growth_stage=None
        if day_stem is None
        else growth_stage(day_stem, ganzhi.branch, earth_growth),
        growth_stage_evidence=(
            None
            if day_stem is None
            else _growth_evidence(position, ganzhi.branch, day_stem, earth_growth)
        ),
        own_growth_stage=growth_stage(ganzhi.stem, ganzhi.branch, earth_growth),
        nayin=nayin(ganzhi),
        in_void=InVoid(
            day_xun=_in_xun_void(ganzhi.branch, day_xun),
            year_xun=_in_xun_void(ganzhi.branch, year_xun),
        ),
        pillar_void=_pillar_void(ganzhi),
    )


def build_pillars(
    *,
    year: GanZhi | None,
    month: GanZhi | None,
    day: GanZhi | None,
    hour: GanZhi | None,
    settings: BaziRuleSettings,
) -> Pillars:
    """Per-pillar details (FR-007–FR-012); undetermined pillars stay `None`.

    `settings` selects the hidden-stem order and the earth growth table (FR-040).
    """

    def detail(position: PillarPosition, ganzhi: GanZhi | None) -> PillarDetail | None:
        if ganzhi is None:
            return None
        return _pillar_detail(position, ganzhi, day, year, settings)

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
