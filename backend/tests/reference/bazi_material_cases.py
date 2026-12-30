"""Literal BaZi reference cases with provenance (T040, T065; FR-052; research R-13).

Inputs and expectations are source literals or documented hand calculations.
Nothing here is computed by the system under test. Inputs are wall-clock readings in the
time zone with default settings unless `bazi_settings` / `calendar_settings` list
overrides. Later stories append cases to `BAZI_MATERIAL_CASES` (e.g. T094).

T094 (US6) cases carry only four pillars in their source (material §19.1, the spec
US6 scenarios and the spec's Yinbi combination validation table). Their inputs are
synthetic wall-clock readings (time zone `UTC`, except `material-19.1-yu-hede` and
`spec-us6-table-b3` in `Asia/Taipei`) chosen so that the independent reference of T076
(`solar_terms.csv` and the §18.1 day anchor) yields exactly those pillars, at least
48 hours (real elapsed time, time zone applied) from any 節 handover — checked by
`test_geju_synthetic_inputs_are_48_hours_from_jie` against `solar_terms.csv`;
expected pillars and geju literals are copied verbatim.

T159 (US7) cases are the inputs of four UI fixtures. Material and spec give the inputs
and pillars, except the day and hour pillars of 2025-01-30, which are derived by hand.

T295a (round 19) cases are the inputs of the US2 #15, #16 and US7 #3 fixtures; the
§18.1 core set fixture uses `spec-us2-1`.

T145 (US5) inputs have no exact birth time and may lack pillars, so they are a type and
a tuple of their own, `BAZI_UI_INCOMPLETE_CASES`: other tests compare every case of
`BAZI_MATERIAL_CASES` pillar by pillar.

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
BAZI_MATERIAL_VERSION: Final = "2.11.0"
BAZI_SPEC_FILE: Final = "specs/002-bazi-chart/spec.md"
BAZI_SPEC_VERSION: Final = "Draft（第十五輪裁決後）"
BAZI_SPEC_ROUND_22: Final = "第二十二輪（2026-12-28）"
BAZI_SPEC_ROUND_24: Final = "第二十四輪（2026-12-29 核准）"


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
    # Not columns of the §18.1 table; listed in its text (FR-080, FR-085).
    own_growth_stage: str
    pillar_void: tuple[str, str]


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
    year_day_both: bool = False
    method_version: str | None = None
    is_day_stem_hit: bool = False
    note_codes: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class RootLiteral:
    """One Yinbi transparent root: group 印／比劫, element 木火土金水, w total."""

    group: str
    element: str
    weight: Decimal


@dataclass(frozen=True, slots=True)
class YinbiLiteral:
    """One Yinbi combination validation record (spec table columns)."""

    pairing_grade: str
    # (1)(2)(3)(4)(5a)(5b)(6)(7) in order; ✓ pass, ✗ fail.
    conditions: str | None = None
    hua_root_weight: Decimal | None = None
    hua_e: Decimal | None = None


@dataclass(frozen=True, slots=True)
class CongLiteral:
    """One `CongEvaluation` row; `None` / `?` mean the source is silent."""

    element: str
    cong_type: str
    label: str | None
    # Gates a–g in order: ✓ pass, ✗ fail, ? not stated by the source.
    gates: str = "???????"
    f: Decimal | None = None
    e: Decimal | None = None
    followed_percent: Decimal | None = None
    support_percent: Decimal | None = None
    raw_roots: tuple[RootLiteral, ...] | None = None
    # () = no validation record; None = not stated.
    validations: tuple[YinbiLiteral, ...] | None = None
    # Post-combination roots; only stated for 合化成功 rows.
    after_roots: tuple[RootLiteral, ...] | None = None
    effective_source: str | None = None
    yin_trend: bool | None = None


@dataclass(frozen=True, slots=True)
class HuaqiLiteral:
    partner_position: str
    hua_element: str
    label: str
    # Gates (1)(2)(3)(4)(5a)(5b)(6)(7) in order.
    gates: str
    hua_root_weight: Decimal
    dm_same_element_weight: Decimal
    hua_e: Decimal


@dataclass(frozen=True, slots=True)
class GejuExpectation:
    """Literal geju expectations of one chart (spec US6, material §18.3, §19.1).

    `source_quote` is a verbatim excerpt of `source` that states the pillars.
    """

    source: Provenance
    source_quote: str
    month_order: tuple[str, ...] | None = None
    # Zaqi candidates in order: (ten god, ground kinds).
    zaqi: tuple[tuple[str, tuple[str, ...]], ...] | None = None
    main_status: str | None = None
    # Candidate followers in order (rows, then parallel followers) and their E.
    followers: tuple[tuple[str, Decimal | None], ...] | None = None
    cong: tuple[CongLiteral, ...] = ()
    # () = no Huaqi evaluation; None = not stated.
    huaqi: tuple[HuaqiLiteral, ...] | None = None
    stem_ten_gods: tuple[tuple[str, str], ...] = ()
    # Stem five-combinations whose status stays NOT_DETERMINED (FR-018).
    undetermined_combinations: tuple[tuple[str, str], ...] = ()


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
    expected_geju: GejuExpectation | None = None


@dataclass(frozen=True, slots=True)
class BaziUiIncompleteCase:
    """A UI fixture input without an exact birth time (T145; US5).

    `expected_pillars` has one row per chart: two rows are the candidate charts before
    and after the 節 handover. `None` marks a pillar the input cannot determine.
    `expected_null_sections` lists the null `BaziChart` fields (data-model §2.5).
    """

    case_id: str
    birth_date: str
    time_precision: str
    timezone: str
    gender: str
    expected_pillars: tuple[tuple[str | None, str | None, str | None, str | None], ...]
    expected_partial_basis: tuple[str, ...]
    provenance: Provenance
    shichen_branch: str | None = None
    expected_null_sections: tuple[str, ...] = ()
    bazi_settings: tuple[tuple[str, str], ...] = ()
    calendar_settings: tuple[tuple[str, str], ...] = ()


def _material(section: str) -> Provenance:
    return Provenance(
        kind=SourceKind.MATERIAL,
        source_file=BAZI_MATERIAL_FILE,
        section=section,
        version=BAZI_MATERIAL_VERSION,
    )


def _spec(section: str, version: str = BAZI_SPEC_VERSION) -> Provenance:
    return Provenance(
        kind=SourceKind.SPEC_SCENARIO,
        source_file=BAZI_SPEC_FILE,
        section=section,
        version=version,
    )


def _hs(stem: str, ten_god: str) -> HiddenStemLiteral:
    return HiddenStemLiteral(stem=stem, ten_god=ten_god)


_SI_HIDDEN: Final = (_hs("丙", "七殺"), _hs("庚", "比肩"), _hs("戊", "偏印"))

_LICHUN_NOTE: Final = (
    "案例 4、5 的節氣交接時刻以天文時刻為準（2024 立春約 2 月 4 日 16:27 CST）："
    "驗證方式為取立春時刻前後各一分鐘排盤，斷言年月柱進位正確，不把時刻寫死。"
)

# T065：素材 v2.5.0 §18.1、§4.1、§7.2、§12.2。代碼與欄序見 data-model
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
# 日乙 0.5、癸 0.3 各一次。食神、偏財各零次，仍各有水、木根，
# 但沒有出現就不算藏而不透（素材 2.7.1 §7.2）。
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
    ("shishen", Decimal("0"), 0, False, (), _WATER, False, False),
    ("shangguan", Decimal("0.3"), 1, False, (), _WATER, False, True),
    ("piancai", Decimal("0"), 0, False, (), _WOOD, False, False),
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
# 第二十二輪起預設為年支版（US2 #9、#13；素材 2.9.0 §6.7、§11.4）：年支午查辰，在日支。
# 月支通行版以月支巳查申，原局沒有。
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
_DIAOKE: Final = HitLiteral(
    "diaoke", "day", "year", (("year_branch", _CHEN),), "SHENSHA_DIAOKE", set="extended"
)
# 第十九輪（US2 #9；素材 2.7.0 §11.4）：年干庚、日干庚都查得午，在年支合併為一筆；
# 月支巳屬巳酉丑，德秀查庚辛乙，四柱天干皆是，日干也不標「日上見」。
# 列舉次序在童子煞之後。
_WU: Final = TargetLiteral(branches=(6,))
_GENG_XIN_YI: Final = TargetLiteral(stems=(6, 7, 1))
_ROUND_19: Final = (
    HitLiteral(
        "fuxing_guiren",
        "year",
        "year",
        (("year_stem", _WU), ("day_stem", _WU)),
        "SHENSHA_FUXING_GUIREN",
        set="extended",
        source_groups=("year_stem_group", "day_stem_group"),
        year_day_both=True,
    ),
    *(
        HitLiteral(
            "dexiu_guiren",
            position,
            "month",
            (("month_branch", _GENG_XIN_YI),),
            "SHENSHA_DEXIU_GUIREN",
            set="extended",
        )
        for position in ("year", "month", "day", "hour")
    ),
)
# 第二十四輪（US2 #9；素材 2.11.0 §11.4）：日支辰屬申子辰，查午，在年支；年支午屬
# 寅午戌，查子，原局沒有。列舉次序在六厄之後。
_ZAISHA: Final = HitLiteral(
    "zaisha",
    "year",
    "day",
    (("day_branch", _WU),),
    "SHENSHA_ZAISHA",
    set="extended",
    source_groups=("day_branch_group",),
)
_EXTENDED: Final = (*_CORE, *_ZIPING, *_SHIE_AND_LIUXIA, _XUEREN, _DIAOKE)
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
    spec_version: str = BAZI_SPEC_VERSION,
) -> BaziMaterialCase:
    return BaziMaterialCase(
        case_id=case_id,
        birth_local="1990-05-15 10:30",
        timezone="Asia/Taipei",
        gender="男",
        expected_pillars=("庚午", "辛巳", "庚辰", "辛巳"),
        verification_point=verification_point,
        provenance=_spec(
            f"User Story 2 Acceptance Scenario #{scenario}（輸入同 US1 #1）",
            spec_version,
        ),
        bazi_settings=settings,
        expected_shensha_set=expected_set,
        expected_hits=hits,
    )


DEMO_SHENSHA_CASES: Final = (
    _shensha_case(
        "spec-us2-1",
        "1",
        "成立的神煞恰為以下 8 項",
        (("shensha_set", "core"),),
        "core",
        _CORE,
    ),
    _shensha_case(
        "spec-us2-9",
        "9",
        "擴充集另外成立的恰為以下 8 項",
        (),
        "extended",
        (*_EXTENDED, *_ROUND_19, _ZAISHA),
        BAZI_SPEC_ROUND_24,
    ),
    _shensha_case(
        "spec-us2-10",
        "10",
        "另成立童子煞兩筆",
        (("shensha_set", "extended"), ("tongzi_sha", "on")),
        "extended",
        (*_EXTENDED, *_TONGZI, *_ROUND_19, _ZAISHA),
    ),
    _shensha_case(
        "spec-us2-11-whole",
        "11",
        "學堂改為月柱、時柱",
        (("shensha_set", "extended"), ("xuetang_method", "whole_pillar")),
        "extended",
        (*_CORE, *_WHOLE, *_SHIE_AND_LIUXIA, _XUEREN, _DIAOKE, *_ROUND_19, _ZAISHA),
    ),
    _shensha_case(
        "spec-us2-11-nayin",
        "11",
        "查學堂戊申、詞館丁亥，皆不成立",
        (("shensha_set", "extended"), ("xuetang_method", "nayin")),
        "extended",
        (*_CORE, *_SHIE_AND_LIUXIA, _XUEREN, _DIAOKE, *_ROUND_19, _ZAISHA),
    ),
    _shensha_case(
        "spec-us2-13",
        "13",
        "血刃以年支午查得辰",
        (),
        "extended",
        (*_EXTENDED, *_ROUND_19, _ZAISHA),
        BAZI_SPEC_ROUND_22,
    ),
    _shensha_case(
        "spec-us2-13-month",
        "13",
        "以月支巳查得申，原局沒有，不列血刃命中與自坐旗標",
        (("shensha_set", "extended"), ("xueren_method", "month_branch_common")),
        "extended",
        (*_CORE, *_ZIPING, *_SHIE_AND_LIUXIA, _DIAOKE, *_ROUND_19, _ZAISHA),
        BAZI_SPEC_ROUND_22,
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


# --- T094：US6 格局名稱、從格與化氣（SC-001、SC-013） -------------------------------
# 來源只有四柱；輸入為合成鐘面讀數（`UTC`；虞和德與表 B3 為 `Asia/Taipei`，2047-07-05
# 06:00 於 UTC 只距小暑交接 45 小時 30 分 36 秒，改用東八區後為 53 小時 30 分 36 秒；見
# 模組說明），不是任何人物的出生時刻；距「節」交接至少 48 小時。
# 預期值逐字抄自 spec US6 #1、#4、#6–#11、#16–#19、「從格印比合化驗證測試案例」表
# B1–B3、R1–R10，與素材 §18.3、§19.1「從格與化氣門檻試算」。代碼見 data-model §1.9、
# §1.10。五行以中文字記，測試端換成 0–4（木火土金水）。

_D = Decimal
_ALL_GATES_OK: Final = "✓✓✓✓✓✓✓"
# 合成輸入的時區：預設 `UTC`；距小暑交接不足 48 小時的兩例改用 `Asia/Taipei`。
_SYNTHETIC_TIMEZONE: Final = "UTC"
_TAIPEI: Final = "Asia/Taipei"


def _synthetic(section: str, timezone: str) -> Provenance:
    return Provenance(
        kind=SourceKind.SYNTHETIC,
        source_file=BAZI_SPEC_FILE,
        section=f"合成 {timezone} 輸入（T094）；四柱與預期：{section}",
        version=BAZI_SPEC_VERSION,
    )


def _r(group: str, element: str, weight: str) -> RootLiteral:
    return RootLiteral(group=group, element=element, weight=_D(weight))


def _geju_case(
    case_id: str,
    birth_local: str,
    pillars: str,
    verification_point: str,
    expectation: GejuExpectation,
    timezone: str = _SYNTHETIC_TIMEZONE,
) -> BaziMaterialCase:
    year, month, day, hour = pillars.split()
    return BaziMaterialCase(
        case_id=case_id,
        birth_local=birth_local,
        timezone=timezone,
        gender="男",
        expected_pillars=(year, month, day, hour),
        verification_point=verification_point,
        provenance=_synthetic(expectation.source.section, timezone),
        expected_geju=expectation,
    )


def _from_spec(section: str, quote: str, **values: object) -> GejuExpectation:
    return GejuExpectation(source=_spec(section), source_quote=quote, **values)  # type: ignore[arg-type]


def _from_material(section: str, quote: str, **values: object) -> GejuExpectation:
    return GejuExpectation(source=_material(section), source_quote=quote, **values)  # type: ignore[arg-type]


# US6 #1、素材 §18.3：§18.1 示範盤（與 BAZI_MATERIAL_CASES 第一筆同一輸入）。
SPEC_US6_1: Final = BaziMaterialCase(
    case_id="spec-us6-1",
    birth_local="1990-05-15 10:30",
    timezone="Asia/Taipei",
    gender="男",
    expected_pillars=("庚午", "辛巳", "庚辰", "辛巳"),
    verification_point="格局名稱為七殺格",
    provenance=_spec("User Story 6 Acceptance Scenario #1（輸入同 US1 #1）"),
    expected_geju=_from_spec(
        "User Story 6 Acceptance Scenario #1",
        "格局名稱為七殺格",
        month_order=("qisha_ge",),
        zaqi=(),
        followers=(("火", _D("3.0")),),
        cong=(
            CongLiteral(
                element="火",
                cong_type="cong_guansha",
                label="not_cong",
                gates="✓✓✗✗✓✗✗",
                f=_D("2.3"),
                e=_D("3.0"),
                followed_percent=_D("29.7"),
                support_percent=_D("63.6"),
            ),
        ),
        huaqi=(),
    ),
)

_S191 = "§19.1 權重校準命例集／從格與化氣門檻試算"

GEJU_MATERIAL_CASES: Final = (
    # US6 #6；素材 §19.1 任鐵樵從殺。
    _geju_case(
        "material-19.1-ren-tieqiao",
        "1910-09-06 02:00",
        "庚戌 甲申 甲戌 乙丑",
        "從格：真從候選（從官殺），土並列",
        _from_spec(
            "User Story 6 Acceptance Scenario #6（素材 §19.1 任鐵樵例）",
            "四柱庚戌 甲申 甲戌 乙丑",
            month_order=("qisha_ge",),
            main_status="main",
            followers=(("金", _D("3.3")), ("土", _D("3.3"))),
            cong=(
                CongLiteral(
                    element="金",
                    cong_type="cong_guansha",
                    label="true_cong_candidate",
                    gates=_ALL_GATES_OK,
                    f=_D("0.5"),
                    e=_D("3.3"),
                    followed_percent=_D("31.4"),
                    support_percent=_D("35.1"),
                    raw_roots=(_r("比劫", "木", "0"),),
                    validations=(YinbiLiteral("combined_not_transformed_separated"),),
                    effective_source="raw",
                ),
            ),
        ),
    ),
    # US6 #7；素材 §19.1 宣統。
    _geju_case(
        "material-19.1-xuantong",
        "2086-02-22 04:00",
        "丙午 庚寅 壬午 壬寅",
        "從格：真從候選（從財）",
        _from_spec(
            "User Story 6 Acceptance Scenario #7（素材 §19.1 宣統例）",
            "四柱丙午 庚寅 壬午 壬寅",
            month_order=("piancai_ge",),
            cong=(
                CongLiteral(
                    element="火",
                    cong_type="cong_cai",
                    label="true_cong_candidate",
                    gates="?✓?✓???",
                    f=_D("0.0"),
                    e=_D("4.0"),
                    followed_percent=_D("37.0"),
                    support_percent=_D("26.1"),
                    raw_roots=(_r("印", "金", "0"), _r("比劫", "水", "0")),
                ),
            ),
        ),
    ),
    # US6 #4、#8；素材 §19.1 伍廷芳。
    _geju_case(
        "material-19.1-wu-tingfang",
        "2022-07-25 22:00",
        "壬寅 丁未 己卯 乙亥",
        "雜氣格候選與從格：真從候選（從官殺）",
        _from_spec(
            "User Story 6 Acceptance Scenarios #4、#8（素材 §19.1 伍廷芳例）",
            "四柱壬寅 丁未 己卯 乙亥",
            month_order=("zaqi_ge",),
            zaqi=(
                ("pianyin", ("transparent",)),
                ("qisha", ("transparent", "meeting")),
            ),
            cong=(
                CongLiteral(
                    element="木",
                    cong_type="cong_guansha",
                    label="true_cong_candidate",
                    gates=_ALL_GATES_OK,
                    f=_D("0.8"),
                    e=_D("4.0"),
                    followed_percent=_D("37.1"),
                    support_percent=_D("45.1"),
                    raw_roots=(_r("印", "火", "1.0"),),
                    validations=(
                        YinbiLiteral(
                            "transformation_success",
                            "✓✓✓✓✓✓✓✓",
                            _D("3.0"),
                            _D("4.0"),
                        ),
                    ),
                    after_roots=(),
                    effective_source="after_combination",
                    yin_trend=True,
                ),
            ),
            stem_ten_gods=(("年", "正財"), ("月", "偏印")),
            undetermined_combinations=(("年", "月"),),
        ),
    ),
    # US6 #9；素材 §19.1 虞和德。
    _geju_case(
        "material-19.1-yu-hede",
        "2047-07-05 06:00",
        "丁卯 丙午 庚午 己卯",
        "從格：假從候選（從官殺），只因 (d)",
        _from_spec(
            "User Story 6 Acceptance Scenario #9（素材 §19.1 虞和德例）",
            "四柱丁卯 丙午 庚午 己卯",
            month_order=("zhengguan_ge",),
            cong=(
                CongLiteral(
                    element="火",
                    cong_type="cong_guansha",
                    label="false_cong_candidate",
                    gates="✓✓✓✗✓✓✓",
                    f=_D("0.5"),
                    e=_D("4.0"),
                    followed_percent=_D("44.3"),
                    support_percent=_D("32.0"),
                    raw_roots=(_r("印", "土", "1.0"),),
                    validations=(),
                    effective_source="raw",
                ),
            ),
        ),
        _TAIPEI,
    ),
    # US6 #10；素材 §19.1 許世英。
    _geju_case(
        "material-19.1-xu-shiying",
        "2053-09-26 10:00",
        "癸酉 辛酉 乙丑 辛巳",
        "從格：假從候選（從官殺），陰干從勢不豁免 (d)",
        _from_spec(
            "User Story 6 Acceptance Scenario #10（素材 §19.1 許世英例）",
            "四柱癸酉 辛酉 乙丑 辛巳",
            month_order=("qisha_ge",),
            cong=(
                CongLiteral(
                    element="金",
                    cong_type="cong_guansha",
                    label="false_cong_candidate",
                    gates="✓✓✓✗✓✓✓",
                    f=_D("0.5"),
                    e=_D("5.2"),
                    followed_percent=_D("54.7"),
                    support_percent=_D("23.6"),
                    raw_roots=(_r("印", "水", "0.5"),),
                    validations=(),
                    effective_source="raw",
                    yin_trend=True,
                ),
            ),
        ),
    ),
    # US6 #11；素材 §19.1 孫岳。
    _geju_case(
        "material-19.1-sun-yue",
        "1938-03-16 04:00",
        "戊寅 乙卯 丁未 壬寅",
        "化氣：丁壬化木真化候選；從格不入從",
        _from_spec(
            "User Story 6 Acceptance Scenario #11（素材 §19.1 孫岳例）",
            "四柱戊寅 乙卯 丁未 壬寅",
            month_order=("pianyin_ge",),
            cong=(
                CongLiteral(
                    element="土",
                    cong_type="cong_shishang",
                    label="not_cong",
                    gates="?✗?????",
                    f=_D("3.8"),
                    e=_D("2.6"),
                ),
            ),
            huaqi=(
                HuaqiLiteral(
                    partner_position="時",
                    hua_element="木",
                    label="true_hua_candidate",
                    gates="✓✓✓✓✓✓✓✓",
                    hua_root_weight=_D("3.5"),
                    dm_same_element_weight=_D("1.5"),
                    hua_e=_D("4.5"),
                ),
            ),
            undetermined_combinations=(("日", "時"),),
        ),
    ),
)


# spec「從格印比合化驗證測試案例」表；「其餘閘門」欄只列未通過者，其餘為通過。
def _table_row(
    row: str,
    birth_local: str,
    pillars: str,
    cong: CongLiteral,
    timezone: str = _SYNTHETIC_TIMEZONE,
) -> BaziMaterialCase:
    return _geju_case(
        f"spec-us6-table-{row.lower()}",
        birth_local,
        pillars,
        f"表 {row}：配對等級、閘門 (d) 與從格判定",
        _from_spec(
            f"User Story 6「從格印比合化驗證測試案例」表 {row}",
            f"| {row} | {pillars}",
            cong=(cong,),
        ),
        timezone,
    )


def _gates(d: str, g: str = "✓", a: str = "✓") -> str:
    return f"{a}✓✓{d}✓✓{g}"


GEJU_TABLE_CASES: Final = (
    _table_row(
        "B1",
        "2022-07-25 22:00",
        "壬寅 丁未 己卯 乙亥",
        CongLiteral(
            "木",
            "cong_guansha",
            "true_cong_candidate",
            _gates("✓"),
            f=_D("0.8"),
            followed_percent=_D("37.1"),
            support_percent=_D("45.1"),
            raw_roots=(_r("印", "火", "1.0"),),
            validations=(
                YinbiLiteral(
                    "transformation_success", "✓✓✓✓✓✓✓✓", _D("3.0"), _D("4.0")
                ),
            ),
            after_roots=(),
            effective_source="after_combination",
        ),
    ),
    _table_row(
        "B2",
        "2053-09-26 10:00",
        "癸酉 辛酉 乙丑 辛巳",
        CongLiteral(
            "金",
            "cong_guansha",
            "false_cong_candidate",
            _gates("✗"),
            f=_D("0.5"),
            followed_percent=_D("54.7"),
            support_percent=_D("23.6"),
            raw_roots=(_r("印", "水", "0.5"),),
            validations=(),
        ),
    ),
    _table_row(
        "B3",
        "2047-07-05 06:00",
        "丁卯 丙午 庚午 己卯",
        CongLiteral(
            "火",
            "cong_guansha",
            "false_cong_candidate",
            _gates("✗"),
            f=_D("0.5"),
            followed_percent=_D("44.3"),
            support_percent=_D("32.0"),
            raw_roots=(_r("印", "土", "1.0"),),
            validations=(),
        ),
        _TAIPEI,
    ),
    _table_row(
        "R1",
        "1987-02-28 06:00",
        "丁卯 壬寅 戊申 乙卯",
        CongLiteral(
            "木",
            "cong_guansha",
            "true_cong_candidate",
            _gates("✓"),
            f=_D("0.3"),
            followed_percent=_D("45.0"),
            support_percent=_D("32.1"),
            raw_roots=(_r("印", "火", "0.5"),),
            validations=(
                YinbiLiteral(
                    "transformation_success", "✓✓✓✓✓✓✓✓", _D("3.4"), _D("4.4")
                ),
            ),
            after_roots=(),
            effective_source="after_combination",
        ),
    ),
    _table_row(
        "R2",
        "1927-02-14 22:00",
        "丁卯 壬寅 己卯 乙亥",
        CongLiteral(
            "木",
            "cong_guansha",
            "true_cong_candidate",
            _gates("✓"),
            f=_D("0.0"),
            followed_percent=_D("50.9"),
            support_percent=_D("30.2"),
            raw_roots=(_r("印", "火", "0.5"),),
            validations=(
                YinbiLiteral(
                    "transformation_success", "✓✓✓✓✓✓✓✓", _D("3.9"), _D("4.9")
                ),
            ),
            after_roots=(),
            effective_source="after_combination",
        ),
    ),
    _table_row(
        "R3",
        "1985-04-28 02:00",
        "乙丑 庚辰 丁酉 辛丑",
        CongLiteral(
            "金",
            "cong_cai",
            "false_cong_candidate",
            _gates("✗"),
            f=_D("0.0"),
            followed_percent=_D("33.0"),
            support_percent=_D("23.9"),
            raw_roots=(_r("印", "木", "0.5"),),
            validations=(
                YinbiLiteral(
                    "combined_not_transformed_no_season",
                    "✓✗✓✓✓✓✓✓",
                    _D("1.8"),
                    _D("3.8"),
                ),
            ),
            effective_source="raw",
        ),
    ),
    _table_row(
        "R4",
        "1940-09-30 16:00",
        "庚辰 乙酉 丙子 丙申",
        CongLiteral(
            "金",
            "cong_cai",
            "false_cong_candidate",
            _gates("✗"),
            f=_D("0.5"),
            followed_percent=_D("35.8"),
            support_percent=_D("33.0"),
            raw_roots=(_r("印", "木", "0.5"), _r("比劫", "火", "0.0")),
            validations=(
                YinbiLiteral("false_transformation", "✓✓✗✓✓✓✗✓", _D("2.2"), _D("3.2")),
            ),
            effective_source="raw",
        ),
    ),
    _table_row(
        "R5",
        "1925-05-01 10:00",
        "乙丑 庚辰 乙酉 辛巳",
        CongLiteral(
            "金",
            "cong_guansha",
            "false_cong_candidate",
            _gates("✗"),
            f=_D("0.5"),
            followed_percent=_D("34.8"),
            support_percent=_D("32.2"),
            raw_roots=(_r("比劫", "木", "0.5"),),
            validations=(
                YinbiLiteral("contested_combination", "✓✓✓✓✓✓✓✗", _D("2.0"), _D("4.0")),
            ),
            effective_source="raw",
        ),
    ),
    _table_row(
        "R6",
        "1997-04-24 02:00",
        "丁丑 甲辰 丙申 己丑",
        CongLiteral(
            "土",
            "cong_shishang",
            "false_cong_candidate",
            _gates("✗"),
            f=_D("0.0"),
            followed_percent=_D("39.7"),
            support_percent=_D("31.0"),
            raw_roots=(_r("比劫", "火", "0.0"), _r("印", "木", "0.5")),
            validations=(
                YinbiLiteral(
                    "combined_not_transformed_separated",
                    "✗✓✓✓✓✓✓✓",
                    _D("3.3"),
                    _D("4.3"),
                ),
            ),
            effective_source="raw",
        ),
    ),
    _table_row(
        "R7",
        "1959-10-31 16:00",
        "己亥 甲戌 丙戌 丙申",
        CongLiteral(
            "土",
            "cong_shishang",
            "false_cong_candidate",
            _gates("✗", g="✗"),
            f=_D("0.8"),
            raw_roots=(_r("印", "木", "0.5"), _r("比劫", "火", "0.6")),
            validations=(
                YinbiLiteral(
                    "transformation_success", "✓✓✓✓✓✓✓✓", _D("2.3"), _D("3.3")
                ),
            ),
            after_roots=(_r("比劫", "火", "0.6"),),
            effective_source="after_combination",
        ),
    ),
    _table_row(
        "R8",
        "1903-06-11 00:30",
        "癸卯 戊午 庚午 丙子",
        CongLiteral(
            "火",
            "cong_guansha",
            "false_cong_candidate",
            _gates("✗"),
            f=_D("0.5"),
            followed_percent=_D("34.5"),
            support_percent=_D("32.0"),
            raw_roots=(_r("印", "土", "1.0"),),
            validations=(
                YinbiLiteral("combination_bound", "✓✓✓✓✗✓✓✓", _D("2.0"), _D("3.0")),
            ),
            effective_source="raw",
        ),
    ),
    _table_row(
        "R9",
        "1924-08-17 00:30",
        "甲子 壬申 戊辰 壬子",
        CongLiteral(
            "水",
            "cong_cai",
            "not_cong",
            _gates("✓", g="✗", a="✗"),
            f=_D("1.0"),
            followed_percent=_D("50.0"),
            support_percent=_D("22.5"),
            raw_roots=(),
            validations=(),
        ),
    ),
    _table_row(
        "R10",
        "1903-02-21 00:30",
        "癸卯 甲寅 庚辰 丙子",
        CongLiteral(
            "木",
            "cong_cai",
            "false_cong_candidate",
            _gates("✓", g="✗"),
            f=_D("1.0"),
            followed_percent=_D("38.5"),
            support_percent=_D("22.5"),
            raw_roots=(),
            validations=(),
        ),
    ),
)


def _scenario(
    case_id: str,
    birth_local: str,
    pillars: str,
    scenario: str,
    quote: str,
    **values: object,
) -> BaziMaterialCase:
    return _geju_case(
        case_id,
        birth_local,
        pillars,
        f"所從候選集合（US6 #{scenario}）",
        _from_spec(f"User Story 6 Acceptance Scenario #{scenario}", quote, **values),
    )


GEJU_SCENARIO_CASES: Final = (
    _scenario(
        "spec-us6-16-a",
        "1924-03-10 18:00",
        "甲子 丁卯 戊子 辛酉",
        "16",
        "合成盤甲子 丁卯 戊子 辛酉",
        main_status="main",
        followers=(("木", _D("2.2")), ("水", _D("2.4")), ("金", _D("2.2"))),
        cong=(CongLiteral("木", "cong_guansha", "false_cong_candidate"),),
    ),
    _scenario(
        "spec-us6-16-b",
        "1924-03-02 12:00",
        "甲子 丙寅 庚辰 壬午",
        "16",
        "甲子 丙寅 庚辰 壬午",
        main_status="main",
        followers=(("木", _D("2.5")), ("火", _D("2.5")), ("水", _D("2.5"))),
        cong=(CongLiteral("木", "cong_cai", "not_cong"),),
    ),
    _scenario(
        "spec-us6-17",
        "2044-05-27 02:00",
        "甲子 己巳 丙子 己丑",
        "17",
        "合成盤甲子 己巳 丙子 己丑",
        main_status="undetermined_main",
        followers=(("土", _D("3.3")), ("水", _D("2.9"))),
        cong=(
            CongLiteral("土", "cong_shishang", "true_cong_candidate"),
            CongLiteral("水", "cong_guansha", "not_cong"),
        ),
    ),
    _scenario(
        "spec-us6-18-a",
        "1924-02-15 16:00",
        "甲子 丙寅 甲子 壬申",
        "18",
        "合成盤甲子 丙寅 甲子 壬申",
        main_status="single",
        followers=(("火", _D("1.5")),),
    ),
    _scenario(
        "spec-us6-18-b",
        "1924-02-16 16:00",
        "甲子 丙寅 乙丑 甲申",
        "18",
        "甲子 丙寅 乙丑 甲申",
        followers=(("土", _D("1.6")), ("火", _D("1.5"))),
    ),
    _scenario(
        "spec-us6-19-a",
        "1984-02-27 08:00",
        "甲子 丙寅 辛卯 壬辰",
        "19",
        "合成盤甲子 丙寅 辛卯 壬辰",
        cong=(
            CongLiteral(
                "木", "cong_cai", "true_cong_candidate", _ALL_GATES_OK, f=_D("1.0")
            ),
        ),
    ),
    # 「改為乙未時」：同盤時柱換乙未（辛日五鼠遁：戊子起，未時乙未）。
    _scenario(
        "spec-us6-19-b",
        "1984-02-27 14:00",
        "甲子 丙寅 辛卯 乙未",
        "19",
        "改為乙未時",
        cong=(
            CongLiteral(
                "木", "cong_cai", "false_cong_candidate", "✓✓✓✓✓✓✗", f=_D("1.0")
            ),
        ),
    ),
    _scenario(
        "spec-us6-19-c",
        "2044-11-24 10:00",
        "甲子 乙亥 丁丑 乙巳",
        "19",
        "甲子 乙亥 丁丑 乙巳",
        cong=(CongLiteral("水", "cong_guansha", None, "?✓✓???✗", f=_D("1.0")),),
    ),
)

GEJU_CASES: Final[tuple[BaziMaterialCase, ...]] = (
    SPEC_US6_1,
    *GEJU_MATERIAL_CASES,
    *GEJU_TABLE_CASES,
    *GEJU_SCENARIO_CASES,
)


# T159：US7 的 UI fixture（年界差異的兩種年界、書本版藏干、羊刃帝旺說）。
SETTINGS_CASES: Final[tuple[BaziMaterialCase, ...]] = (
    BaziMaterialCase(
        case_id="spec-us7-9",
        birth_local="2025-01-30 12:00",
        timezone=_TAIPEI,
        gender="男",
        # 年、月柱照抄 spec；spec 未寫日、時柱：2024-02-10 甲辰（40，素材 §19 案例 2）
        # 加 355 天＝395，除以 60 餘 35，己亥；己日五鼠遁甲子起，午時庚午。
        expected_pillars=("甲辰", "丁丑", "己亥", "庚午"),
        verification_point="年柱為甲辰（立春界）、月柱丁丑、順行",
        provenance=Provenance(
            kind=SourceKind.SYNTHETIC,
            source_file=BAZI_SPEC_FILE,
            section="User Story 7 Acceptance Scenario #9（日、時柱為手算）",
            version=BAZI_SPEC_VERSION,
        ),
    ),
    BaziMaterialCase(
        case_id="spec-us7-9-lunar-new-year",
        birth_local="2025-01-30 12:00",
        timezone=_TAIPEI,
        gender="男",
        # 年、月柱照抄 spec「改選農曆年界後」；日、時柱同上一筆（日界與年界無關）。
        expected_pillars=("乙巳", "丁丑", "己亥", "庚午"),
        verification_point="改選農曆年界後，年柱為乙巳、月柱仍為丁丑、改為逆行",
        provenance=Provenance(
            kind=SourceKind.SYNTHETIC,
            source_file=BAZI_SPEC_FILE,
            section="User Story 7 Acceptance Scenario #9（日、時柱為手算）",
            version=BAZI_SPEC_VERSION,
        ),
        calendar_settings=(("year_boundary", "lunar_new_year"),),
    ),
    BaziMaterialCase(
        case_id="spec-us7-4",
        birth_local="1990-05-15 10:30",
        timezone=_TAIPEI,
        gender="男",
        expected_pillars=("庚午", "辛巳", "庚辰", "辛巳"),
        verification_point="藏干順序設為「書本版」",
        provenance=_spec("User Story 7 Acceptance Scenario #4（輸入同 US1 #1）"),
        bazi_settings=(("hidden_stem_order", "book"),),
    ),
    BaziMaterialCase(
        case_id="spec-us7-2-diwang",
        birth_local="2024-02-10 23:30",
        timezone=_TAIPEI,
        gender="男",
        expected_pillars=("甲辰", "丙寅", "乙巳", "丙子"),
        verification_point="「帝旺說」",
        provenance=_spec("User Story 7 Acceptance Scenario #2（輸入同 US1 #3）"),
        expected_day_master="乙",
        bazi_settings=(("yangren_method", "diwang"),),
    ),
    # T295a：第十九輪的 UI fixture。四柱照抄 spec；輸入為合成：1984 甲子年，
    # 白露（9/7）後、寒露（10/8）前為酉月，甲年丙寅起得癸酉；
    # 1990-05-15 庚辰（16）往回 2,066 天得甲寅（50）；甲日甲子起，午時庚午、未時辛未。
    BaziMaterialCase(
        case_id="spec-us2-15",
        birth_local="1984-09-17 12:00",
        timezone=_TAIPEI,
        gender="男",
        expected_pillars=("甲子", "癸酉", "甲寅", "庚午"),
        verification_point="第十九輪新增十項與災煞的結果恰為",
        provenance=Provenance(
            kind=SourceKind.SYNTHETIC,
            source_file=BAZI_SPEC_FILE,
            section="User Story 2 Acceptance Scenario #15（輸入為合成）",
            version=BAZI_SPEC_ROUND_24,
        ),
        expected_day_master="甲",
    ),
    BaziMaterialCase(
        case_id="spec-us2-16",
        birth_local="1984-09-17 14:00",
        timezone=_TAIPEI,
        gender="男",
        expected_pillars=("甲子", "癸酉", "甲寅", "辛未"),
        verification_point="天官貴人成立於時支並標「年日同見」",
        provenance=Provenance(
            kind=SourceKind.SYNTHETIC,
            source_file=BAZI_SPEC_FILE,
            section="User Story 2 Acceptance Scenario #16（輸入為合成）",
            version=BAZI_SPEC_ROUND_24,
        ),
        expected_day_master="甲",
    ),
    BaziMaterialCase(
        case_id="spec-us7-3",
        birth_local="1990-05-15 10:30",
        timezone=_TAIPEI,
        gender="男",
        expected_pillars=("庚午", "辛巳", "庚辰", "辛巳"),
        verification_point="神煞自坐設為「計入自坐」",
        provenance=_spec("User Story 7 Acceptance Scenario #3（輸入同 US1 #1）"),
        expected_day_master="庚",
        bazi_settings=(("shensha_self_seat", "include"),),
    ),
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
                own_growth_stage="沐浴",
                pillar_void=("戌", "亥"),
            ),
            PillarLiteral(
                position="月",
                ganzhi="辛巳",
                stem_ten_god="劫財",
                hidden_stems=_SI_HIDDEN,
                growth_stage="長生",
                nayin="白蠟金",
                own_growth_stage="死",
                pillar_void=("申", "酉"),
            ),
            PillarLiteral(
                position="日",
                ganzhi="庚辰",
                stem_ten_god="日主",
                hidden_stems=(_hs("戊", "偏印"), _hs("乙", "正財"), _hs("癸", "傷官")),
                growth_stage="養",
                nayin="白蠟金",
                own_growth_stage="養",
                pillar_void=("申", "酉"),
            ),
            PillarLiteral(
                position="時",
                ganzhi="辛巳",
                stem_ten_god="劫財",
                hidden_stems=_SI_HIDDEN,
                growth_stage="長生",
                nayin="白蠟金",
                own_growth_stage="死",
                pillar_void=("申", "酉"),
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
    *GEJU_CASES,
    *SETTINGS_CASES,
)


# --- T145：US5 的 UI fixture，沒有精確出生時刻（US5 #1～#3、#6） ----------------------
# spec 寫明的柱照抄，其餘手算：節的時刻取 solar_terms.csv（下稱 csv，附行號）；年柱取
# （立春年－4）除以 60 的餘數；月干由立春年年干依五虎遁起；日柱由 §18.1 錨點 1990-05-15
# 庚辰（甲子序 16，甲子為 0）加上相隔天數，再除以 60 取餘數。
BAZI_UI_INCOMPLETE_CASES: Final[tuple[BaziUiIncompleteCase, ...]] = (
    # 三柱抄自 spec。
    BaziUiIncompleteCase(
        case_id="spec-us5-1",
        birth_date="1996-06-18",
        time_precision="unknown",
        timezone="Asia/Taipei",
        gender="男",
        expected_pillars=(("丙子", "甲午", "丙戌", None),),
        expected_partial_basis=("WITHOUT_HOUR_PILLAR",),
        provenance=_spec(
            "User Story 5 Acceptance Scenario #1（素材 li-fa-he-xin.md §8.1 阿哲）"
        ),
        expected_null_sections=("xiaoyun",),
    ),
    # 年月柱抄自 spec，以立春 08:27Z（csv:1650）為界。日柱：相隔 12,318 天，餘 18，
    # 16＋18＝34，戊戌。
    BaziUiIncompleteCase(
        case_id="spec-us5-2",
        birth_date="2024-02-04",
        time_precision="unknown",
        timezone="Asia/Taipei",
        gender="男",
        expected_pillars=(
            ("癸卯", "乙丑", "戊戌", None),
            ("甲辰", "丙寅", "戊戌", None),
        ),
        expected_partial_basis=("WITHOUT_HOUR_PILLAR",),
        provenance=_spec("User Story 5 Acceptance Scenario #2"),
        expected_null_sections=("xiaoyun",),
    ),
    # 清明 18:37Z（csv:1243）是紐約夏令時間 14:37，在當日之內。年柱：1993－4＝1,989，
    # 餘 9，癸酉。月柱：癸年寅月起甲寅，卯月乙卯、辰月丙辰。日柱：距 1949-10-01（甲子）
    # 15,891 天，餘 51，乙卯。
    BaziUiIncompleteCase(
        case_id="spec-us5-2-clock-change",
        birth_date="1993-04-04",
        time_precision="unknown",
        timezone="America/New_York",
        gender="男",
        expected_pillars=(
            ("癸酉", "乙卯", "乙卯", None),
            ("癸酉", "丙辰", "乙卯", None),
        ),
        expected_partial_basis=("WITHOUT_HOUR_PILLAR",),
        provenance=Provenance(
            kind=SourceKind.SYNTHETIC,
            source_file=BAZI_SPEC_FILE,
            section="合成輸入（CODE-001）；User Story 5 Acceptance Scenario #2",
            version=BAZI_SPEC_VERSION,
        ),
        expected_null_sections=("xiaoyun",),
    ),
    # 年柱：1979－4＝1,975，餘 55，己未（立春已過，csv:1049）。月柱：立秋與白露之間
    # （csv:1055、1056）為申月，己年寅月起丙寅，申月壬申。日柱：臺灣夏令時間 +09:00，
    # 鐘面整日是標準時 14 日 23:00～15 日 22:59；`no_advance` 下 23 時仍屬 14 日，癸丑、
    # 甲寅（相隔 －3,927、－3,926 天）兩日都有可能。
    BaziUiIncompleteCase(
        case_id="spec-us5-3-day-undetermined",
        birth_date="1979-08-15",
        time_precision="unknown",
        timezone="Asia/Taipei",
        gender="男",
        expected_pillars=(("己未", "壬申", None, None),),
        expected_partial_basis=("WITHOUT_HOUR_PILLAR", "WITHOUT_DAY_MASTER"),
        provenance=Provenance(
            kind=SourceKind.SYNTHETIC,
            source_file=BAZI_SPEC_FILE,
            section="合成輸入（T145）；User Story 5 Acceptance Scenario #3",
            version=BAZI_SPEC_VERSION,
        ),
        expected_null_sections=(
            "day_master",
            "day_master_roots",
            "ten_god_counts",
            "geju",
            "xiaoyun",
        ),
        calendar_settings=(("late_zi_day", "no_advance"),),
    ),
    # 雪梨夏令時間 +11:00，鐘面整日是標準時 9 日 23:00～10 日 22:59；10 日是正月初一
    # （cwa_lunar_2022_2050.csv:28）。`no_advance` 加農曆年界時，第一個小時屬癸卯年
    # 癸卯日，其餘屬甲辰年甲辰日，年柱、日柱都不唯一。月柱：整個窗口在立春與驚蟄之間
    # （csv:1650、1652）為寅月，甲年寅月丙寅。沒有年干就定不出大運方向，大運與流年都是
    # null。
    BaziUiIncompleteCase(
        case_id="spec-us5-3-month-pillar-only",
        birth_date="2024-02-10",
        time_precision="unknown",
        timezone="Australia/Sydney",
        gender="男",
        expected_pillars=((None, "丙寅", None, None),),
        expected_partial_basis=(
            "WITHOUT_HOUR_PILLAR",
            "WITHOUT_DAY_MASTER",
            "WITHOUT_YEAR_PILLAR",
        ),
        provenance=Provenance(
            kind=SourceKind.SYNTHETIC,
            source_file=BAZI_SPEC_FILE,
            section=(
                "合成輸入（T145）；User Story 5 Acceptance Scenario #3、"
                "Session 2026-12-22（第十五輪）「年柱不可判定」"
            ),
            version=BAZI_SPEC_VERSION,
        ),
        expected_null_sections=(
            "day_master",
            "day_master_roots",
            "ten_god_counts",
            "geju",
            "dayun",
            "liunian",
            "xiaoyun",
        ),
        calendar_settings=(
            ("late_zi_day", "no_advance"),
            ("year_boundary", "lunar_new_year"),
        ),
    ),
    # 未時 13:00～14:59 在小寒之後、立春 16:27（08:27Z）之前（csv:1648、1650）：年柱
    # 2023－4＝2,019，餘 39，癸卯；丑月，癸年寅月起甲寅，丑月乙丑。日柱同 spec-us5-2。
    # 時柱：戊日子時起壬子，未時己未。
    BaziUiIncompleteCase(
        case_id="spec-us5-6",
        birth_date="2024-02-04",
        time_precision="shichen",
        timezone="Asia/Taipei",
        gender="女",
        expected_pillars=(("癸卯", "乙丑", "戊戌", "己未"),),
        expected_partial_basis=(),
        provenance=_spec("User Story 5 Acceptance Scenario #6"),
        shichen_branch="未",
        bazi_settings=(("qiyun_conversion", "shichen"),),
    ),
)
