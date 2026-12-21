"""Literal BaZi reference cases with provenance (T040, T065; FR-052; research R-13).

Inputs and expectations are source literals or documented hand calculations.
Nothing here is computed by the system under test. Inputs are wall-clock readings in the
time zone with default settings unless `bazi_settings` / `calendar_settings` list
overrides. Later stories append cases to `BAZI_MATERIAL_CASES` (e.g. T094).

Kept outside `fixtures/` because 001 `test_fixture_provenance.py` only allows CSV,
`.provenance.json` and the notices file there (owner ruling IMPL-02, 2026-12-20).

Standard library only; never imports product code.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from typing import Final, NamedTuple

BAZI_MATERIAL_FILE: Final = "專案素材/ba-zi-kai-fa-zi-liao-gui-ge-shu.md"
BAZI_MATERIAL_VERSION: Final = "2.4.6"
BAZI_SPEC_FILE: Final = "specs/002-bazi-chart/spec.md"
BAZI_SPEC_VERSION: Final = "Draft（第十四輪裁決後）"


class SourceKind(StrEnum):
    """Where a case comes from."""

    MATERIAL = "material"
    SPEC_SCENARIO = "spec_scenario"
    SYNTHETIC = "synthetic"


@dataclass(frozen=True, slots=True)
class Provenance:
    """Source file (repository-relative), section and source version of a case."""

    kind: SourceKind
    source_file: str
    section: str
    version: str


@dataclass(frozen=True, slots=True)
class HiddenStemLiteral:
    """One hidden stem and its Ten God as written in the source, e.g. 丁（正官）."""

    stem: str
    ten_god: str


@dataclass(frozen=True, slots=True)
class PillarLiteral:
    """One row of a source pillar table (material §18.1 column order)."""

    position: str
    ganzhi: str
    stem_ten_god: str
    hidden_stems: tuple[HiddenStemLiteral, ...]
    growth_stage: str
    nayin: str


class TargetLiteral(NamedTuple):
    stems: tuple[int, ...] = ()
    branches: tuple[int, ...] = ()
    ganzhi_indices: tuple[int, ...] = ()


@dataclass(frozen=True, slots=True)
class HitLiteral:
    code: str
    position: str
    basis_position: str
    grounds: tuple[tuple[str, TargetLiteral], ...]
    rule_code: str
    set: str = "core"
    source_groups: tuple[str, ...] = ()
    method_version: str | None = None
    is_day_stem_hit: bool = False
    note_codes: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class BaziMaterialCase:
    """A literal reference case: synthetic or published input, literal expectations."""

    case_id: str
    birth_local: str
    timezone: str
    gender: str
    expected_pillars: tuple[str, str, str, str]
    verification_point: str
    provenance: Provenance
    bazi_settings: tuple[tuple[str, str], ...] = ()
    calendar_settings: tuple[tuple[str, str], ...] = ()
    expected_day_master: str | None = None
    expected_pillar_details: tuple[PillarLiteral, ...] = ()
    expected_day_xun: str | None = None
    expected_day_kongwang: tuple[str, ...] = ()
    notes: tuple[str, ...] = ()
    expected_shensha_set: str | None = None
    expected_hits: tuple[HitLiteral, ...] = ()


def _material(section: str) -> Provenance:
    return Provenance(
        kind=SourceKind.MATERIAL,
        source_file=BAZI_MATERIAL_FILE,
        section=section,
        version=BAZI_MATERIAL_VERSION,
    )


def _spec(section: str) -> Provenance:
    return Provenance(
        kind=SourceKind.SPEC_SCENARIO,
        source_file=BAZI_SPEC_FILE,
        section=section,
        version=BAZI_SPEC_VERSION,
    )


def _hs(stem: str, ten_god: str) -> HiddenStemLiteral:
    return HiddenStemLiteral(stem=stem, ten_god=ten_god)


_SI_HIDDEN: Final = (_hs("丙", "七殺"), _hs("庚", "比肩"), _hs("戊", "偏印"))

_LICHUN_NOTE: Final = (
    "案例 4、5 的節氣交接時刻以天文時刻為準（2024 立春約 2 月 4 日 16:27 CST）："
    "驗證方式為取立春時刻前後各一分鐘排盤，斷言年月柱進位正確，不把時刻寫死。"
)

# T065：素材 v2.4.6 §18.1、§4.1、§7.2、§12.2。代碼與欄序見 data-model
# §0、§1、§2.9–§2.15。未定名的 rule_code 沿用 T060、T062–064 的測試約定。
DEMO_STRUCTURE_SOURCE: Final = _spec("User Story 2 Acceptance Scenarios #2–#4")
DEMO_POSITIONS: Final = ("year", "month", "day", "hour")
DEMO_STEMS: Final = (6, 7, 6, 7)  # 庚辛庚辛
DEMO_BRANCHES: Final = (6, 5, 4, 5)  # 午巳辰巳
DEMO_RELATIONS: Final = ()
DEMO_FUYIN: Final = (("NATAL_FUYIN", ("month", "hour"), "FUYIN_NATAL"),)

# §7.2 通根依五行，同五行共用根。每筆為柱位、藏干、氣位、w、根類型。
# 日主庚金只在月、時的巳中見庚，兩處皆為中氣。
DEMO_METAL_ROOTS: Final = (
    ("month", 6, "zhongqi", Decimal("0.5"), "weak"),
    ("hour", 6, "zhongqi", Decimal("0.5"), "weak"),
)
_WATER: Final = (("day", 9, "yuqi", Decimal("0.3"), "weak"),)
_WOOD: Final = (("day", 1, "zhongqi", Decimal("0.5"), "weak"),)
_FIRE: Final = (
    ("year", 3, "benqi", Decimal("1.0"), "strong"),
    ("month", 2, "benqi", Decimal("1.0"), "strong"),
    ("hour", 2, "benqi", Decimal("1.0"), "strong"),
)
_EARTH: Final = (
    ("year", 5, "zhongqi", Decimal("0.5"), "weak"),
    ("month", 4, "yuqi", Decimal("0.3"), "weak"),
    ("day", 4, "benqi", Decimal("1.0"), "strong"),
    ("hour", 4, "yuqi", Decimal("0.3"), "weak"),
)

# US2 #3：比肩年庚 1＋月時庚各 0.5，劫財月時辛各 1，日庚不計。
# 七殺月時丙各 1，偏印月時戊各 0.3＋日戊 1。年丁 1、己 0.5，
# 日乙 0.5、癸 0.3 各一次。食神、偏財各零次，仍各有水、木根。
# 十神、加權、次數、透干、透干柱位、根、虛浮、藏而不透（§2.10）。
DEMO_TEN_GODS: Final = (
    ("bijian", Decimal("2.0"), 3, True, ("year",), DEMO_METAL_ROOTS, False, False),
    (
        "jiecai",
        Decimal("2.0"),
        2,
        True,
        ("month", "hour"),
        DEMO_METAL_ROOTS,
        False,
        False,
    ),
    ("shishen", Decimal("0"), 0, False, (), _WATER, False, True),
    ("shangguan", Decimal("0.3"), 1, False, (), _WATER, False, True),
    ("piancai", Decimal("0"), 0, False, (), _WOOD, False, True),
    ("zhengcai", Decimal("0.5"), 1, False, (), _WOOD, False, True),
    ("qisha", Decimal("2.0"), 2, False, (), _FIRE, False, True),
    ("zhengguan", Decimal("1.0"), 1, False, (), _FIRE, False, True),
    ("pianyin", Decimal("1.6"), 3, False, (), _EARTH, False, True),
    ("zhengyin", Decimal("0.5"), 1, False, (), _EARTH, False, True),
)

# US2 #4：木乙 5，火丁 10＋月丙 15＋時丙 10，土己 5＋戊 4.5＋10＋3，
# 金四干 40＋月庚 7.5＋時庚 5，水癸 3。合計 118，即 2360 個二十分之一。
# 五行、分數、占比（分子／2360 × 100，half-up 至小數一位）、分子、分母。
DEMO_TOTAL: Final = Decimal("118")
DEMO_MONTH_MULTIPLIER: Final = Decimal("1.5")
DEMO_ELEMENTS: Final = (
    (0, Decimal("5"), Decimal("4.2"), 100, 2360),
    (1, Decimal("35"), Decimal("29.7"), 700, 2360),
    (2, Decimal("22.5"), Decimal("19.1"), 450, 2360),
    (3, Decimal("52.5"), Decimal("44.5"), 1050, 2360),
    (4, Decimal("3"), Decimal("2.5"), 60, 2360),
)


# US2 #1、素材 §5.1、§11.1、§18.1。八項按命中柱位分成十二筆。
_CHEN: Final = TargetLiteral(branches=(4,))
_SI: Final = TargetLiteral(branches=(5,))
_XIN: Final = TargetLiteral(stems=(7,))
_GENG: Final = TargetLiteral(stems=(6,))
_GENG_CHEN: Final = TargetLiteral(ganzhi_indices=(16,))
_XIN_SI: Final = TargetLiteral(ganzhi_indices=(17,))
_CORE: Final = (
    HitLiteral(
        "guoyin_guiren", "day", "day", (("day_stem", _CHEN),), "SHENSHA_GUOYIN_GUIREN"
    ),
    HitLiteral(
        "jiesha",
        "month",
        "day",
        (("day_branch", _SI),),
        "SHENSHA_JIESHA",
        source_groups=("day_branch_group",),
    ),
    HitLiteral(
        "jiesha",
        "hour",
        "day",
        (("day_branch", _SI),),
        "SHENSHA_JIESHA",
        source_groups=("day_branch_group",),
    ),
    HitLiteral(
        "wangshen",
        "month",
        "year",
        (("year_branch", _SI),),
        "SHENSHA_WANGSHEN",
        source_groups=("year_branch_group",),
    ),
    HitLiteral(
        "wangshen",
        "hour",
        "year",
        (("year_branch", _SI),),
        "SHENSHA_WANGSHEN",
        source_groups=("year_branch_group",),
    ),
    HitLiteral("guasu", "day", "year", (("year_branch", _CHEN),), "SHENSHA_GUASU"),
    HitLiteral(
        "tiande_guiren",
        "month",
        "month",
        (("month_branch", _XIN),),
        "SHENSHA_TIANDE_GUIREN",
    ),
    HitLiteral(
        "tiande_guiren",
        "hour",
        "month",
        (("month_branch", _XIN),),
        "SHENSHA_TIANDE_GUIREN",
    ),
    HitLiteral(
        "yuede_guiren",
        "year",
        "month",
        (("month_branch", _GENG),),
        "SHENSHA_YUEDE_GUIREN",
    ),
    HitLiteral(
        "yuede_guiren",
        "day",
        "month",
        (("month_branch", _GENG),),
        "SHENSHA_YUEDE_GUIREN",
        is_day_stem_hit=True,
    ),
    HitLiteral(
        "tianyi_doctor",
        "day",
        "month",
        (("month_branch", _CHEN),),
        "SHENSHA_TIANYI_DOCTOR",
    ),
    HitLiteral(
        "kuigang", "day", "day", (("day_pillar", _GENG_CHEN),), "SHENSHA_KUIGANG"
    ),
)
DEMO_SELF_SEAT_FLAGS: Final = (
    ("huagai", "core", "day", "day_branch_group", None, "SHENSHA_HUAGAI"),
    ("jiangxing", "core", "year", "year_branch_group", None, "SHENSHA_JIANGXING"),
)

# US2 #9–#11、#13，素材 §11.4。子平本查巳，整柱本查辛巳。
# 納音本路旁土查戊申、丁亥，均未見。三套查法皆無詞館。
_ZIPING: Final = (
    HitLiteral(
        "xuetang",
        "month",
        "day",
        (("day_stem", _SI),),
        "SHENSHA_XUETANG_ZIPING",
        set="extended",
        method_version="ziping",
    ),
    HitLiteral(
        "xuetang",
        "hour",
        "day",
        (("day_stem", _SI),),
        "SHENSHA_XUETANG_ZIPING",
        set="extended",
        method_version="ziping",
    ),
)
_WHOLE: Final = (
    HitLiteral(
        "xuetang",
        "month",
        "day",
        (("day_stem", _XIN_SI),),
        "SHENSHA_XUETANG_WHOLE_PILLAR",
        set="extended",
        method_version="whole_pillar",
    ),
    HitLiteral(
        "xuetang",
        "hour",
        "day",
        (("day_stem", _XIN_SI),),
        "SHENSHA_XUETANG_WHOLE_PILLAR",
        set="extended",
        method_version="whole_pillar",
    ),
)
_SHIE_AND_LIUXIA: Final = (
    HitLiteral(
        "shie_dabai",
        "day",
        "day",
        (("day_pillar", _GENG_CHEN),),
        "SHENSHA_SHIE_DABAI",
        set="extended",
    ),
    HitLiteral(
        "liuxia", "day", "day", (("day_stem", _CHEN),), "SHENSHA_LIUXIA", set="extended"
    ),
)
_DIAOKE: Final = HitLiteral(
    "diaoke", "day", "year", (("year_branch", _CHEN),), "SHENSHA_DIAOKE", set="extended"
)
_EXTENDED: Final = (*_CORE, *_ZIPING, *_SHIE_AND_LIUXIA, _DIAOKE)
_XUEREN: Final = HitLiteral(
    "xueren",
    "day",
    "year",
    (("year_branch", _CHEN),),
    "SHENSHA_XUEREN_YEAR_BRANCH_XINGXUE",
    set="extended",
    method_version="year_branch_xingxue",
    note_codes=("XUEREN_XINGXUE_DAQUAN_VOL3",),
)
# 巳月夏季查卯未辰，年納音土查辰巳。日支辰併列兩據，時支巳只列年納音。
_SUMMER: Final = TargetLiteral(branches=(3, 7, 4))
_YEAR_EARTH: Final = TargetLiteral(branches=(4, 5))
_TONGZI: Final = (
    HitLiteral(
        "tongzi_sha",
        "day",
        "month",
        (("month_season", _SUMMER), ("year_nayin", _YEAR_EARTH)),
        "SHENSHA_TONGZI_SHA",
        set="extended",
        note_codes=("TONGZI_FOLK_NO_CLASSICAL_SOURCE",),
    ),
    HitLiteral(
        "tongzi_sha",
        "hour",
        "year",
        (("year_nayin", _YEAR_EARTH),),
        "SHENSHA_TONGZI_SHA",
        set="extended",
        note_codes=("TONGZI_FOLK_NO_CLASSICAL_SOURCE",),
    ),
)


def _shensha_case(
    case_id: str,
    scenario: str,
    verification_point: str,
    settings: tuple[tuple[str, str], ...],
    expected_set: str,
    hits: tuple[HitLiteral, ...],
) -> BaziMaterialCase:
    return BaziMaterialCase(
        case_id=case_id,
        birth_local="1990-05-15 10:30",
        timezone="Asia/Taipei",
        gender="男",
        expected_pillars=("庚午", "辛巳", "庚辰", "辛巳"),
        verification_point=verification_point,
        provenance=_spec(
            f"User Story 2 Acceptance Scenario #{scenario}（輸入同 US1 #1）"
        ),
        bazi_settings=settings,
        expected_shensha_set=expected_set,
        expected_hits=hits,
    )


DEMO_SHENSHA_CASES: Final = (
    _shensha_case("spec-us2-1", "1", "成立的神煞恰為以下 8 項", (), "core", _CORE),
    _shensha_case(
        "spec-us2-9",
        "9",
        "擴充集另外成立的恰為以下 4 項",
        (("shensha_set", "extended"),),
        "extended",
        _EXTENDED,
    ),
    _shensha_case(
        "spec-us2-10",
        "10",
        "另成立童子煞兩筆",
        (("shensha_set", "extended"), ("tongzi_sha", "on")),
        "extended",
        (*_EXTENDED, *_TONGZI),
    ),
    _shensha_case(
        "spec-us2-11-whole",
        "11",
        "學堂改為月柱、時柱",
        (("shensha_set", "extended"), ("xuetang_method", "whole_pillar")),
        "extended",
        (*_CORE, *_WHOLE, *_SHIE_AND_LIUXIA, _DIAOKE),
    ),
    _shensha_case(
        "spec-us2-11-nayin",
        "11",
        "查學堂戊申、詞館丁亥，皆不成立",
        (("shensha_set", "extended"), ("xuetang_method", "nayin")),
        "extended",
        (*_CORE, *_SHIE_AND_LIUXIA, _DIAOKE),
    ),
    _shensha_case(
        "spec-us2-13",
        "13",
        "血刃改以年支午查得辰",
        (("shensha_set", "extended"), ("xueren_method", "year_branch_xingxue")),
        "extended",
        (*_CORE, *_ZIPING, *_SHIE_AND_LIUXIA, _XUEREN, _DIAOKE),
    ),
)


# --- T079：§18.1 大運 10 步、起運與交運（SC-001、SC-004；US3 #1、#2） ----------------
# 干支序列抄自 spec US3 #1（男、順行）與 #2（女、逆行）；素材 §18.5 只列前 6 步
# （壬午、癸未、甲申、乙酉、丙戌、丁亥……），與 spec 一致。
DEMO_DAYUN_SOURCE: Final = _spec("User Story 3 Acceptance Scenarios #1、#2")
DEMO_DAYUN_FORWARD: Final = (
    "壬午",
    "癸未",
    "甲申",
    "乙酉",
    "丙戌",
    "丁亥",
    "戊子",
    "己丑",
    "庚寅",
    "辛卯",
)
DEMO_DAYUN_BACKWARD: Final = (
    "庚辰",
    "己卯",
    "戊寅",
    "丁丑",
    "丙子",
    "乙亥",
    "甲戌",
    "癸酉",
    "壬申",
    "辛未",
)
# 起運與交運手算（分鐘法；出生 1990-05-15 10:30 +08:00 ＝ 02:30:00Z）。
# 男、順行至 1990 芒種（solar_terms.csv：1990-06-05T22:46Z，非模稜）：
#   21 天 20 小時 16 分 ＝ 31,456 分 → 7 年（30,240）餘 1,216 → 3 個月（1,080）
#   餘 136 → 11 天（132）餘 4 → 8 小時。交運 1990-05-15 10:30 +7 年 → 1997-05-15，
#   +3 個月 → 1997-08-15，+11 天 → 1997-08-26 10:30，+8 小時 → 18:30，捨去分鐘 18:00。
# 女、逆行至 1990 立夏（solar_terms.csv 列為模稜：T_low 18:35Z、T_high 18:36Z）：
#   18:35 → 9 天 7 小時 55 分 ＝ 13,435 分 → 3 年（12,960）餘 475 → 1 個月（360）
#   餘 115 → 9 天（108）餘 7 → 14 小時。交運 +3 年 → 1993-05-15，+1 個月 →
#   1993-06-15，+9 天 → 1993-06-24 10:30，+14 小時 → 06-25 00:30，捨去分鐘 00:00。
#   18:36 → 13,434 分 → 3 年 1 個月 9 天 12 小時；交運 1993-06-24 22:00。
# 各值為（分鐘差, (年, 月, 天, 小時), 第 1 步交運當地時刻）。
DEMO_QIYUN_MALE: Final = ((31456, (7, 3, 11, 8), "1997-08-26 18:00"),)
DEMO_QIYUN_FEMALE: Final = (
    (13435, (3, 1, 9, 14), "1993-06-25 00:00"),
    (13434, (3, 1, 9, 12), "1993-06-24 22:00"),
)

BAZI_MATERIAL_CASES: Final[tuple[BaziMaterialCase, ...]] = (
    BaziMaterialCase(
        case_id="material-18.1-demo",
        birth_local="1990-05-15 10:30",
        timezone="Asia/Taipei",
        gender="男",
        expected_pillars=("庚午", "辛巳", "庚辰", "辛巳"),
        verification_point="完整示範命盤推導",
        provenance=_material("§18 完整示範命盤推導／§18.1 排盤"),
        expected_day_master="庚",
        expected_pillar_details=(
            PillarLiteral(
                position="年",
                ganzhi="庚午",
                stem_ten_god="比肩",
                hidden_stems=(_hs("丁", "正官"), _hs("己", "正印")),
                growth_stage="沐浴",
                nayin="路旁土",
            ),
            PillarLiteral(
                position="月",
                ganzhi="辛巳",
                stem_ten_god="劫財",
                hidden_stems=_SI_HIDDEN,
                growth_stage="長生",
                nayin="白蠟金",
            ),
            PillarLiteral(
                position="日",
                ganzhi="庚辰",
                stem_ten_god="日主",
                hidden_stems=(_hs("戊", "偏印"), _hs("乙", "正財"), _hs("癸", "傷官")),
                growth_stage="養",
                nayin="白蠟金",
            ),
            PillarLiteral(
                position="時",
                ganzhi="辛巳",
                stem_ten_god="劫財",
                hidden_stems=_SI_HIDDEN,
                growth_stage="長生",
                nayin="白蠟金",
            ),
        ),
        expected_day_xun="甲戌",
        expected_day_kongwang=("申", "酉"),
        notes=(
            "素材 §18 輸入寫「1990 年 5 月 15 日 10:30（UTC+8）、男、預設流派設定」；"
            "時區依 tasks T040、spec US1 #1 與 §19 案例 1 記為 Asia/Taipei。",
        ),
    ),
    BaziMaterialCase(
        case_id="material-19-case-1",
        birth_local="1990-05-15 10:30",
        timezone="Asia/Taipei",
        gender="男",
        expected_pillars=("庚午", "辛巳", "庚辰", "辛巳"),
        verification_point="基本盤（§18 全欄位比對）",
        provenance=_material("§19 驗證案例 #1"),
    ),
    BaziMaterialCase(
        case_id="material-19-case-2",
        birth_local="2024-02-10 00:30",
        timezone="Asia/Taipei",
        gender="男",
        expected_pillars=("甲辰", "丙寅", "甲辰", "甲子"),
        verification_point="立春後年柱、五虎遁、五鼠遁、早子時不進日",
        provenance=_material("§19 驗證案例 #2"),
    ),
    BaziMaterialCase(
        case_id="material-19-case-3",
        birth_local="2024-02-10 23:30",
        timezone="Asia/Taipei",
        gender="男",
        expected_pillars=("甲辰", "丙寅", "乙巳", "丙子"),
        verification_point="晚子時進日、時干依進位日干",
        provenance=_material("§19 驗證案例 #3"),
    ),
    BaziMaterialCase(
        case_id="material-19-case-4",
        birth_local="2024-02-03 12:00",
        timezone="Asia/Taipei",
        gender="男",
        expected_pillars=("癸卯", "乙丑", "丁酉", "丙午"),
        verification_point="立春前仍屬癸卯年、丑月",
        provenance=_material("§19 驗證案例 #4"),
        notes=(_LICHUN_NOTE,),
    ),
    BaziMaterialCase(
        case_id="material-19-case-5",
        birth_local="2024-02-04 17:00",
        timezone="Asia/Taipei",
        gender="男",
        expected_pillars=("甲辰", "丙寅", "戊戌", "辛酉"),
        verification_point="立春交接後年月柱同時進位",
        provenance=_material("§19 驗證案例 #5"),
        notes=(_LICHUN_NOTE,),
    ),
    BaziMaterialCase(
        case_id="material-19-case-6",
        birth_local="2000-01-01 12:00",
        timezone="Asia/Taipei",
        gender="女",
        expected_pillars=("己卯", "丙子", "戊午", "戊午"),
        verification_point="日柱錨點（戊午）、小寒前子月",
        provenance=_material("§19 驗證案例 #6"),
    ),
    BaziMaterialCase(
        case_id="spec-us1-3",
        birth_local="2024-02-10 23:30",
        timezone="Asia/Taipei",
        gender="男",
        expected_pillars=("甲辰", "丙寅", "乙巳", "丙子"),
        verification_point="晚子時進一日、時干跟隨日柱日干",
        provenance=_spec("User Story 1 Acceptance Scenario #3"),
        expected_day_master="乙",
    ),
    *DEMO_SHENSHA_CASES,
)
