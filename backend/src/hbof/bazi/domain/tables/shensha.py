"""Shensha lookup tables, core and extended sets (T070; FR-019–FR-023, FR-087, FR-093).

BaZi material v2.11.0 §11.1 (core) and §11.4 (extended). Stems count from 甲 = 0,
branches from 子 = 0, sexagenary indices from 甲子 = 0 (data-model §0). Every target
tuple keeps the order the material lists it in. Settings alternatives of §6.7 (tasks
T106b): Yangren methods (`YANGREN_TARGETS`) and the Tiande zhongyue months.
"""

from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType
from typing import Final

from hbof.bazi.domain.codes import ShenshaCode, YangrenMethod

# --- Day stem → target branches (§11.1; §11.4 Xuetang Ziping, Liuxia) -----------------

DAY_STEM_BRANCH_TARGETS: Final[Mapping[ShenshaCode, tuple[tuple[int, ...], ...]]] = (
    MappingProxyType(
        {
            # 甲戊庚丑未、乙己子申、丙丁亥酉、壬癸卯巳、辛午寅
            ShenshaCode.TIANYI_GUIREN: (
                (1, 7),
                (0, 8),
                (11, 9),
                (11, 9),
                (1, 7),
                (0, 8),
                (1, 7),
                (6, 2),
                (3, 5),
                (3, 5),
            ),
            # 甲巳、乙午、丙申、丁酉、戊申、己酉、庚亥、辛子、壬寅、癸卯
            ShenshaCode.WENCHANG_GUIREN: (
                (5,),
                (6,),
                (8,),
                (9,),
                (8,),
                (9,),
                (11,),
                (0,),
                (2,),
                (3,),
            ),
            # 甲寅、乙卯、丙巳、丁午、戊巳、己午、庚申、辛酉、壬亥、癸子
            ShenshaCode.LUSHEN: (
                (2,),
                (3,),
                (5,),
                (6,),
                (5,),
                (6,),
                (8,),
                (9,),
                (11,),
                (0,),
            ),
            # Lu-next (default): 甲卯、乙辰、丙午、丁未、戊午、己未、庚酉、
            # 辛戌、壬子、癸丑
            ShenshaCode.YANGREN: (
                (3,),
                (4,),
                (6,),
                (7,),
                (6,),
                (7,),
                (9,),
                (10,),
                (0,),
                (1,),
            ),
            # 甲辰、乙巳、丙未、丁申、戊未、己申、庚戌、辛亥、壬丑、癸寅
            ShenshaCode.JINYU: (
                (4,),
                (5,),
                (7,),
                (8,),
                (7,),
                (8,),
                (10,),
                (11,),
                (1,),
                (2,),
            ),
            # 甲戌、乙亥、丙丑、丁寅、戊丑、己寅、庚辰、辛巳、壬未、癸申
            ShenshaCode.GUOYIN_GUIREN: (
                (10,),
                (11,),
                (1,),
                (2,),
                (1,),
                (2,),
                (4,),
                (5,),
                (7,),
                (8,),
            ),
            # Xuetang Ziping (stem growth branch): 甲亥、乙午、丙寅、丁酉、戊寅、己酉、
            # 庚巳、辛子、壬申、癸卯 (fixed; independent of `earth_growth`)
            ShenshaCode.XUETANG: (
                (11,),
                (6,),
                (2,),
                (9,),
                (2,),
                (9,),
                (5,),
                (0,),
                (8,),
                (3,),
            ),
            # 甲酉、乙戌、丙未、丁申、戊巳、己午、庚辰、辛卯（四庫本作寅）、壬亥、癸寅
            ShenshaCode.LIUXIA: (
                (9,),
                (10,),
                (7,),
                (8,),
                (5,),
                (6,),
                (4,),
                (3,),
                (11,),
                (2,),
            ),
        }
    )
)
LIUXIA_NOTED_STEM: Final = 7  # 辛: material notes the Siku edition reading 寅

# Yangren by `yangren_method` (§6.7, §11.1). Yang stems: the Diwang branch equals the
# Lu-next branch under every method. Yin stems: Lu-next (default, above), Diwang
# 乙寅、丁巳、己巳、辛申、癸亥, or no Yangren at all (yang-stem-only).
YANGREN_TARGETS: Final[Mapping[YangrenMethod, tuple[tuple[int, ...], ...]]] = (
    MappingProxyType(
        {
            YangrenMethod.LU_NEXT: DAY_STEM_BRANCH_TARGETS[ShenshaCode.YANGREN],
            # 甲卯、乙寅、丙午、丁巳、戊午、己巳、庚酉、辛申、壬子、癸亥
            YangrenMethod.DIWANG: (
                (3,),
                (2,),
                (6,),
                (5,),
                (6,),
                (5,),
                (9,),
                (8,),
                (0,),
                (11,),
            ),
            # 甲卯、丙午、戊午、庚酉、壬子; yin stems none
            YangrenMethod.YANG_STEM_ONLY: (
                (3,),
                (),
                (6,),
                (),
                (6,),
                (),
                (9,),
                (),
                (0,),
                (),
            ),
        }
    )
)

# --- Year stem and day stem → target branches (§11.4) ---------------------------------

YEAR_AND_DAY_STEM_TARGETS: Final[Mapping[ShenshaCode, tuple[tuple[int, ...], ...]]] = (
    MappingProxyType(
        {
            # 甲寅子、乙卯丑、丙寅子、丁亥、戊申、己未、庚午、辛巳、壬辰、癸卯丑
            ShenshaCode.FUXING_GUIREN: (
                (2, 0),
                (3, 1),
                (2, 0),
                (11,),
                (8,),
                (7,),
                (6,),
                (5,),
                (4,),
                (3, 1),
            ),
            # 甲乙子午、丙丁卯酉、戊己辰戌丑未、庚辛寅亥、壬癸巳申
            ShenshaCode.TAIJI_GUIREN: (
                (0, 6),
                (0, 6),
                (3, 9),
                (3, 9),
                (4, 10, 1, 7),
                (4, 10, 1, 7),
                (2, 11),
                (2, 11),
                (5, 8),
                (5, 8),
            ),
            # 甲未、乙辰、丙巳、丁寅、戊卯、己戌、庚亥、辛申、壬酉、癸午
            ShenshaCode.TIANGUAN_GUIREN: (
                (7,),
                (4,),
                (5,),
                (2,),
                (3,),
                (10,),
                (11,),
                (8,),
                (9,),
                (6,),
            ),
        }
    )
)
# 乙 and 癸 finding 卯 follow the common table; the material notes the other reading.
FUXING_NOTED_STEMS: Final = (1, 9)
FUXING_NOTED_BRANCH: Final = 3
# 丁, 己 and 壬 follow the classical verse, unlike the common table; for 戊 the verse
# reads 丑.
TIANGUAN_CLASSICAL_NOTED_STEMS: Final = (3, 5, 8)
TIANGUAN_ALT_CHOU_NOTED_STEM: Final = 4

# Day stem → Hongyan branch:
# 甲午、乙午、丙寅、丁未、戊辰、己辰、庚戌、辛酉、壬子、癸申
HONGYAN_TARGETS: Final = (6, 6, 2, 7, 4, 4, 10, 9, 0, 8)
HONGYAN_NOTED_STEM: Final = 1  # 乙: the material notes the other reading 申

# --- Sanhe family by year/day branch (§11.1) -----------------------------------------

# Sanhe group of each branch 子…亥: 0 申子辰, 1 寅午戌, 2 巳酉丑, 3 亥卯未.
SANHE_GROUP: Final = (0, 2, 1, 3, 0, 2, 1, 3, 0, 2, 1, 3)
SANHE_TARGETS: Final[Mapping[ShenshaCode, tuple[int, int, int, int]]] = (
    MappingProxyType(
        {
            ShenshaCode.YIMA: (2, 8, 11, 5),  # 寅申亥巳
            ShenshaCode.TAOHUA: (9, 3, 6, 0),  # 酉卯午子
            ShenshaCode.HUAGAI: (4, 10, 1, 7),  # 辰戌丑未
            ShenshaCode.JIANGXING: (0, 6, 9, 3),  # 子午酉卯
            ShenshaCode.JIESHA: (5, 11, 2, 8),  # 巳亥寅申
            ShenshaCode.WANGSHEN: (11, 5, 8, 2),  # 亥巳申寅
        }
    )
)
# Liue and Zaisha (§11.4; extended set), by the same groups: 卯酉子午; 午子卯酉
LIUE_TARGETS: Final = (3, 9, 0, 6)
ZAISHA_TARGETS: Final = (6, 0, 3, 9)

# --- Year branch → target branch (§11.1; §11.4) --------------------------------------

YEAR_BRANCH_TARGETS: Final[Mapping[ShenshaCode, tuple[int, ...]]] = MappingProxyType(
    {
        # 子卯、丑寅、寅丑、卯子、辰亥、巳戌、午酉、未申、申未、酉午、戌巳、亥辰
        ShenshaCode.HONGLUAN: (3, 2, 1, 0, 11, 10, 9, 8, 7, 6, 5, 4),
        # Clash branch of Hongluan
        ShenshaCode.TIANXI: (9, 8, 7, 6, 5, 4, 3, 2, 1, 0, 11, 10),
        # 亥子丑寅、寅卯辰巳、巳午未申、申酉戌亥
        ShenshaCode.GUCHEN: (2, 2, 5, 5, 5, 8, 8, 8, 11, 11, 11, 2),
        # 亥子丑戌、寅卯辰丑、巳午未辰、申酉戌未
        ShenshaCode.GUASU: (10, 10, 1, 1, 1, 4, 4, 4, 7, 7, 7, 10),
        # Two branches ahead
        ShenshaCode.SANGMEN: (2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 0, 1),
        # Two branches behind
        ShenshaCode.DIAOKE: (10, 11, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
        # Three branches behind
        ShenshaCode.PIMA: (9, 10, 11, 0, 1, 2, 3, 4, 5, 6, 7, 8),
    }
)
# Xueren, Xingxue Dacheng vol. 3 year-branch version:
# 子戌、丑酉、寅申、卯未、辰午、巳巳、午辰、未卯、申寅、酉丑、戌子、亥亥
XUEREN_YEAR_BRANCH: Final = (10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0, 11)
# Goujiao, both branches of each year branch: 子卯酉、丑辰戌、寅巳亥、卯午子、辰未丑、
# 巳申寅、午酉卯、未戌辰、申亥巳、酉子午、戌丑未、亥寅申
GOUJIAO_TARGETS: Final = (
    (3, 9),
    (4, 10),
    (5, 11),
    (6, 0),
    (7, 1),
    (8, 2),
    (9, 3),
    (10, 4),
    (11, 5),
    (0, 6),
    (1, 7),
    (2, 8),
)

# --- Month branch lookups (§11.1; §11.4) ---------------------------------------------

# Branch before the month branch: 子亥、丑子、寅丑……亥戌
TIANYI_DOCTOR: Final = (11, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10)
# Xueren common month-branch version:
# 子午、丑子、寅丑、卯未、辰寅、巳申、午卯、未酉、申辰、酉戌、戌巳、亥亥
XUEREN_MONTH_BRANCH: Final = (6, 0, 1, 7, 2, 8, 3, 9, 4, 10, 5, 11)
# Tiande stem targets: 丑庚、寅丁、辰壬、巳辛、未甲、申癸、戌丙、亥乙
TIANDE_STEM: Final[Mapping[int, int]] = MappingProxyType(
    {1: 6, 2: 3, 4: 8, 5: 7, 7: 0, 8: 9, 10: 2, 11: 1}
)
# Tiande four zhongyue months 卯午酉子, swap-branch version: 卯申、午亥、酉寅、子巳.
# With `tiande_zhongyue=not_taken` these four months look up no Tiande at all.
TIANDE_ZHONGYUE_SWAP_BRANCH: Final[Mapping[int, int]] = MappingProxyType(
    {3: 8, 6: 11, 9: 2, 0: 5}
)
# Yuede by month sanhe group: 寅午戌丙、申子辰壬、亥卯未甲、巳酉丑庚
YUEDE: Final = (8, 6, 2, 0, 8, 6, 2, 0, 8, 6, 2, 0)
# Dexiu stems by the month's sanhe group (`SANHE_GROUP`):
# 申子辰壬癸戊己丙辛甲、寅午戌丙丁戊癸、巳酉丑庚辛乙、亥卯未甲乙丁壬
DEXIU_STEMS_BY_SANHE_GROUP: Final = (
    (8, 9, 4, 5, 2, 7, 0),
    (2, 3, 4, 9),
    (6, 7, 1),
    (0, 1, 3, 8),
)

# --- Day pillar sets (§11.1; §11.4) --------------------------------------------------

DAY_PILLAR_SETS: Final[Mapping[ShenshaCode, frozenset[int]]] = MappingProxyType(
    {
        # 庚辰、庚戌、壬辰、戊戌
        ShenshaCode.KUIGANG: frozenset({16, 46, 28, 34}),
        # 丙子、丁丑、戊寅、辛卯、壬辰、癸巳、丙午、丁未、戊申、辛酉、壬戌、癸亥
        ShenshaCode.YINYANG_CHACUO: frozenset(
            {12, 13, 14, 27, 28, 29, 42, 43, 44, 57, 58, 59}
        ),
        # 甲辰、乙巳、丙申、丁亥、戊戌、己丑、庚辰、辛巳、壬申、癸亥
        ShenshaCode.SHIE_DABAI: frozenset({40, 41, 32, 23, 34, 25, 16, 17, 8, 59}),
        # 甲寅、乙卯、丁未、戊戌、己未、庚申、辛酉、癸丑
        ShenshaCode.BAZHUAN_RI: frozenset({50, 51, 43, 34, 55, 56, 57, 49}),
    }
)

# --- Xuetang / Ciguan whole pillars (§11.4) ------------------------------------------

# Ten-stem whole-pillar version, by day stem.
# Xuetang: 甲己亥、乙壬午、丙丙寅、丁丁酉、戊戊寅、己己酉、庚辛巳、辛甲子、
# 壬甲申、癸乙卯
XUETANG_WHOLE_PILLAR: Final = (35, 18, 2, 33, 14, 45, 17, 0, 20, 51)
# Ciguan: 甲庚寅、乙辛卯、丙乙巳、丁戊午、戊丁巳、己庚午、庚壬申、辛癸酉、壬癸亥、
# 癸壬戌 (the 癸 entry stays 壬戌 as in the verse; never 子)
CIGUAN_WHOLE_PILLAR: Final = (26, 27, 41, 54, 53, 6, 8, 9, 59, 58)
# Year-Nayin version, by Nayin element (wood 0, fire 1, earth 2, metal 3, water 4):
# 木己亥／庚寅、火丙寅／乙巳、土戊申／丁亥、金辛巳／壬申、水甲申／癸亥
XUETANG_NAYIN: Final = (35, 2, 44, 17, 20)
CIGUAN_NAYIN: Final = (26, 41, 23, 8, 59)

# --- Tongzi Sha (§11.4; folk verse) --------------------------------------------------

# Month branch → season targets: spring/autumn 寅子, summer/winter 卯未辰.
_SPRING_AUTUMN: Final = (2, 0)
_SUMMER_WINTER: Final = (3, 7, 4)
TONGZI_SEASON: Final = (
    _SUMMER_WINTER,  # 子 winter
    _SUMMER_WINTER,  # 丑 winter
    _SPRING_AUTUMN,  # 寅 spring
    _SPRING_AUTUMN,  # 卯 spring
    _SPRING_AUTUMN,  # 辰 spring
    _SUMMER_WINTER,  # 巳 summer
    _SUMMER_WINTER,  # 午 summer
    _SUMMER_WINTER,  # 未 summer
    _SPRING_AUTUMN,  # 申 autumn
    _SPRING_AUTUMN,  # 酉 autumn
    _SPRING_AUTUMN,  # 戌 autumn
    _SUMMER_WINTER,  # 亥 winter
)
# Year Nayin element → targets: metal/wood 午卯, water/fire 酉戌, earth 辰巳.
TONGZI_NAYIN: Final = ((6, 3), (9, 10), (4, 5), (6, 3), (9, 10))
