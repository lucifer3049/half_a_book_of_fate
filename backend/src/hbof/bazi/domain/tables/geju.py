"""Month-order Geju lookup table and exceptions (T102; FR-025; material §14.1).

The 10 day stems × 12 month branches base table covers the case where no hidden stem of
the month branch is transparent and the month branch forms no three-harmony or
three-meeting. Jianlu, Yueren, and Yuejie lookup tables are fixed and never depend on
`earth_growth` or `yangren_method` (FR-025).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Final, Literal

from hbof.bazi.domain.codes import (
    GejuCategory,
    GejuExceptionCode,
    GejuName,
    TenGod,
)

# Four earth-treasury (Zaqi) branches: 丑(1), 辰(4), 未(7), 戌(10).
ZAQI_BRANCHES: Final[frozenset[int]] = frozenset({1, 4, 7, 10})

# Material §11.1 Lushen table (day stem 0–9 → branch 0–11); independent of earth_growth.
LUSHEN_BRANCH_BY_STEM: Final[Mapping[int, int]] = MappingProxyType(
    {
        0: 2,  # 甲 → 寅
        1: 3,  # 乙 → 卯
        2: 5,  # 丙 → 巳
        3: 6,  # 丁 → 午
        4: 5,  # 戊 → 巳
        5: 6,  # 己 → 午
        6: 8,  # 庚 → 申
        7: 9,  # 辛 → 酉
        8: 11,  # 壬 → 亥
        9: 0,  # 癸 → 子
    }
)

# FR-025 #2 / §14.1 Yang-stem Yangren branches; independent of yangren_method.
YANG_YANGREN_BRANCH_BY_STEM: Final[Mapping[int, int]] = MappingProxyType(
    {
        0: 3,  # 甲 → 卯
        2: 6,  # 丙 → 午
        4: 6,  # 戊 → 午
        6: 9,  # 庚 → 酉
        8: 0,  # 壬 → 子
    }
)

# FR-025 #3: yin-stem month-branch benqi is Jiecai and not Lu (乙寅、丁巳、辛申、癸亥).
YIN_YUEJIE_PAIRS: Final[frozenset[tuple[int, int]]] = frozenset(
    {(1, 2), (3, 5), (7, 8), (9, 11)}
)

# FR-025 #4: Earth Day Master in Zaqi month with benqi=Jiecai (戊丑、戊未、己辰、己戌).
EARTH_DM_JIECAI_ZAQI_PAIRS: Final[frozenset[tuple[int, int]]] = frozenset(
    {(4, 1), (4, 7), (5, 4), (5, 10)}
)

# FR-025 #1 exception: 戊巳、己午 take Jianlu over resource (印格).
JIANLU_OVER_RESOURCE_PAIRS: Final[frozenset[tuple[int, int]]] = frozenset(
    {(4, 5), (5, 6)}
)

# FR-025 #3 exception: 己巳 takes Zhengyin (benqi 丙) and does not enter Yuejie.
JI_SI_PAIR: Final[tuple[int, int]] = (5, 5)

# Eight regular Ten Gods → GejuName; Bijian and Jiecai map to None.
TEN_GOD_TO_GEJU_NAME: Final[Mapping[TenGod, GejuName]] = MappingProxyType(
    {
        TenGod.ZHENGGUAN: GejuName.ZHENGGUAN_GE,
        TenGod.QISHA: GejuName.QISHA_GE,
        TenGod.ZHENGCAI: GejuName.ZHENGCAI_GE,
        TenGod.PIANCAI: GejuName.PIANCAI_GE,
        TenGod.ZHENGYIN: GejuName.ZHENGYIN_GE,
        TenGod.PIANYIN: GejuName.PIANYIN_GE,
        TenGod.SHISHEN: GejuName.SHISHEN_GE,
        TenGod.SHANGGUAN: GejuName.SHANGGUAN_GE,
    }
)


@dataclass(frozen=True, slots=True)
class MonthOrderTableEntry:
    """One cell of the 10 day-stems × 12 month-branches base Geju table (FR-025)."""

    day_stem: int
    month_branch: int
    geju_name: GejuName
    category: GejuCategory | None
    lu_ren_jie_position: Literal["lu", "ren", "jie"] | None
    exception_codes: tuple[GejuExceptionCode, ...]


# Explicit 10 day-stems (甲=0…癸=9) × 12 month-branches (子=0…亥=11) base Geju names
# when no month hidden stem is transparent and no three-harmony / three-meeting forms.
_BASE_GEJU_GRID: Final[tuple[tuple[GejuName, ...], ...]] = (
    # 0 甲
    (
        GejuName.ZHENGYIN_GE,
        GejuName.ZAQI_GE,
        GejuName.JIANLU_GE,
        GejuName.YUEREN_GE,
        GejuName.ZAQI_GE,
        GejuName.SHISHEN_GE,
        GejuName.SHANGGUAN_GE,
        GejuName.ZAQI_GE,
        GejuName.QISHA_GE,
        GejuName.ZHENGGUAN_GE,
        GejuName.ZAQI_GE,
        GejuName.PIANYIN_GE,
    ),
    # 1 乙
    (
        GejuName.PIANYIN_GE,
        GejuName.ZAQI_GE,
        GejuName.YUEJIE_GE,
        GejuName.JIANLU_GE,
        GejuName.ZAQI_GE,
        GejuName.SHANGGUAN_GE,
        GejuName.SHISHEN_GE,
        GejuName.ZAQI_GE,
        GejuName.ZHENGGUAN_GE,
        GejuName.QISHA_GE,
        GejuName.ZAQI_GE,
        GejuName.ZHENGYIN_GE,
    ),
    # 2 丙
    (
        GejuName.ZHENGGUAN_GE,
        GejuName.ZAQI_GE,
        GejuName.PIANYIN_GE,
        GejuName.ZHENGYIN_GE,
        GejuName.ZAQI_GE,
        GejuName.JIANLU_GE,
        GejuName.YUEREN_GE,
        GejuName.ZAQI_GE,
        GejuName.PIANCAI_GE,
        GejuName.ZHENGCAI_GE,
        GejuName.ZAQI_GE,
        GejuName.QISHA_GE,
    ),
    # 3 丁
    (
        GejuName.QISHA_GE,
        GejuName.ZAQI_GE,
        GejuName.ZHENGYIN_GE,
        GejuName.PIANYIN_GE,
        GejuName.ZAQI_GE,
        GejuName.YUEJIE_GE,
        GejuName.JIANLU_GE,
        GejuName.ZAQI_GE,
        GejuName.ZHENGCAI_GE,
        GejuName.PIANCAI_GE,
        GejuName.ZAQI_GE,
        GejuName.ZHENGGUAN_GE,
    ),
    # 4 戊
    (
        GejuName.ZHENGCAI_GE,
        GejuName.YUEJIE_GE,
        GejuName.QISHA_GE,
        GejuName.ZHENGGUAN_GE,
        GejuName.ZAQI_GE,
        GejuName.JIANLU_GE,
        GejuName.YUEREN_GE,
        GejuName.YUEJIE_GE,
        GejuName.SHISHEN_GE,
        GejuName.SHANGGUAN_GE,
        GejuName.ZAQI_GE,
        GejuName.PIANCAI_GE,
    ),
    # 5 己
    (
        GejuName.PIANCAI_GE,
        GejuName.ZAQI_GE,
        GejuName.ZHENGGUAN_GE,
        GejuName.QISHA_GE,
        GejuName.YUEJIE_GE,
        GejuName.ZHENGYIN_GE,
        GejuName.JIANLU_GE,
        GejuName.ZAQI_GE,
        GejuName.SHANGGUAN_GE,
        GejuName.SHISHEN_GE,
        GejuName.YUEJIE_GE,
        GejuName.ZHENGCAI_GE,
    ),
    # 6 庚
    (
        GejuName.SHANGGUAN_GE,
        GejuName.ZAQI_GE,
        GejuName.PIANCAI_GE,
        GejuName.ZHENGCAI_GE,
        GejuName.ZAQI_GE,
        GejuName.QISHA_GE,
        GejuName.ZHENGGUAN_GE,
        GejuName.ZAQI_GE,
        GejuName.JIANLU_GE,
        GejuName.YUEREN_GE,
        GejuName.ZAQI_GE,
        GejuName.SHISHEN_GE,
    ),
    # 7 辛
    (
        GejuName.SHISHEN_GE,
        GejuName.ZAQI_GE,
        GejuName.ZHENGCAI_GE,
        GejuName.PIANCAI_GE,
        GejuName.ZAQI_GE,
        GejuName.ZHENGGUAN_GE,
        GejuName.QISHA_GE,
        GejuName.ZAQI_GE,
        GejuName.YUEJIE_GE,
        GejuName.JIANLU_GE,
        GejuName.ZAQI_GE,
        GejuName.SHANGGUAN_GE,
    ),
    # 8 壬
    (
        GejuName.YUEREN_GE,
        GejuName.ZAQI_GE,
        GejuName.SHISHEN_GE,
        GejuName.SHANGGUAN_GE,
        GejuName.ZAQI_GE,
        GejuName.PIANCAI_GE,
        GejuName.ZHENGCAI_GE,
        GejuName.ZAQI_GE,
        GejuName.PIANYIN_GE,
        GejuName.ZHENGYIN_GE,
        GejuName.ZAQI_GE,
        GejuName.JIANLU_GE,
    ),
    # 9 癸
    (
        GejuName.JIANLU_GE,
        GejuName.ZAQI_GE,
        GejuName.SHANGGUAN_GE,
        GejuName.SHISHEN_GE,
        GejuName.ZAQI_GE,
        GejuName.ZHENGCAI_GE,
        GejuName.PIANCAI_GE,
        GejuName.ZAQI_GE,
        GejuName.ZHENGYIN_GE,
        GejuName.PIANYIN_GE,
        GejuName.ZAQI_GE,
        GejuName.YUEJIE_GE,
    ),
)


def _build_base_entry(day_stem: int, month_branch: int) -> MonthOrderTableEntry:
    name = _BASE_GEJU_GRID[day_stem][month_branch]
    pair = (day_stem, month_branch)

    category: GejuCategory | None = (
        GejuCategory.JIANLU_YUEJIE
        if name in (GejuName.JIANLU_GE, GejuName.YUEJIE_GE)
        else None
    )

    lu_ren_jie: Literal["lu", "ren", "jie"] | None
    if name is GejuName.JIANLU_GE:
        lu_ren_jie = "lu"
    elif name is GejuName.YUEREN_GE:
        lu_ren_jie = "ren"
    elif name is GejuName.YUEJIE_GE:
        lu_ren_jie = "jie"
    else:
        lu_ren_jie = None

    exceptions: tuple[GejuExceptionCode, ...]
    if pair in JIANLU_OVER_RESOURCE_PAIRS:
        exceptions = (GejuExceptionCode.JIANLU_OVER_RESOURCE_WU_SI_JI_WU,)
    elif pair == JI_SI_PAIR:
        exceptions = (GejuExceptionCode.JI_SI_ZHENGYIN,)
    elif pair in EARTH_DM_JIECAI_ZAQI_PAIRS:
        exceptions = (GejuExceptionCode.EARTH_DM_NO_TRANSPARENT_NO_MEETING_YUEJIE,)
    else:
        exceptions = ()

    return MonthOrderTableEntry(
        day_stem=day_stem,
        month_branch=month_branch,
        geju_name=name,
        category=category,
        lu_ren_jie_position=lu_ren_jie,
        exception_codes=exceptions,
    )


_MONTH_ORDER_BASE_TABLE: Final[Mapping[tuple[int, int], MonthOrderTableEntry]] = (
    MappingProxyType(
        {
            (stem, branch): _build_base_entry(stem, branch)
            for stem in range(10)
            for branch in range(12)
        }
    )
)


def _validate_index(value: int, upper_exclusive: int, label: str) -> None:
    if isinstance(value, bool) or not (0 <= value < upper_exclusive):
        raise ValueError(
            f"{label} index out of range [0, {upper_exclusive}): {value!r}"
        )


def month_order_base_entry(day_stem: int, month_branch: int) -> MonthOrderTableEntry:
    """Return the base month-order Geju entry when no stem is transparent or meeting."""
    _validate_index(day_stem, 10, "stem")
    _validate_index(month_branch, 12, "branch")
    return _MONTH_ORDER_BASE_TABLE[day_stem, month_branch]


def ten_god_geju_name(god: TenGod) -> GejuName | None:
    """Map one of the eight regular Ten Gods to its GejuName, or None for Bijie."""
    return TEN_GOD_TO_GEJU_NAME.get(god)


def is_zaqi_branch(branch: int) -> bool:
    """Return True if `branch` is one of the four Zaqi (earth treasury) branches."""
    _validate_index(branch, 12, "branch")
    return branch in ZAQI_BRANCHES


def is_earth_dm_jiecai_zaqi(day_stem: int, month_branch: int) -> bool:
    """Return True for Earth-DM benqi-Jiecai Zaqi pairs (戊丑/戊未/己辰/己戌)."""
    _validate_index(day_stem, 10, "stem")
    _validate_index(month_branch, 12, "branch")
    return (day_stem, month_branch) in EARTH_DM_JIECAI_ZAQI_PAIRS
