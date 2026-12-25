"""T052（FR-002、FR-006、FR-007；SC-001；US1 #1–#3）。
T065（FR-013–024、FR-040、FR-044；SC-001；US2 #1–#4、#9–#11、#13）。
T094（SC-001、SC-013；US6 #1、#4、#6–#11、#16–#19、表 B1–B3、R1–R10）：§19.1
六例、spec 測試案例表與合成盤經 `BaziService.chart()` 整盤比對格局、從格與化氣。
T079（SC-001、SC-004；US3 #1、#2）：§18.1 大運 10 步干支、起運與交運，經
`BaziService.chart()` 的 `dayun`、`liunian` 區段（T107 起；原經已刪除的
`BaziService.timeline`）；起運與交運的預期值依 T076 的獨立折算函式，由
`solar_terms.csv` 的 1990 立夏與芒種推得，另與 fixture 模組的手算字面量互相核對。
T138（FR-005、FR-037、FR-039；SC-007；US5 #1、#2、#5；BF-17～19、BF-27～29、BF-31）：
部分命盤、候選命盤與接近節交接的命盤，整盤組裝後核對四柱與旗標延伸；延伸清單依
data-model §2.26 人工寫出，不呼叫被測的延伸程式。

以真實 `CalendarService` 取得四柱，再交給 `hbof.bazi.domain.pillars` 的建構函式。
輸入與預期值全部取自 T040 字面量 fixture `tests/reference/bazi_material_cases.py`
（素材 `專案素材/ba-zi-kai-fa-zi-liao-gui-ge-shu.md` v2.5.0 §18.1、§19；spec US1 #3），
US2 的代碼與手算明細也在該模組，不由被測程式推算。

曆法設定明確傳入八字預設（FR-003）：年界立春、晚子時進一日、晚子時時干跟隨日柱、
真太陽時不校正、農曆表基準東八區。
"""

from __future__ import annotations

import datetime as dt
from dataclasses import astuple
from decimal import Decimal as D
from pathlib import Path
from typing import Final
from zoneinfo import ZoneInfo

import pytest

from hbof.bazi.application.service import BaziService, build_bazi_service
from hbof.bazi.domain.codes import GrowthStage, NayinCode, PillarPosition, StemTenGod
from hbof.bazi.domain.models import (
    BaziChart,
    BaziChartInput,
    BaziChartResult,
    BaziEvidence,
    CongEvaluation,
    GateResult,
    PillarDetail,
    Pillars,
    ShenshaHit,
    YinbiRoot,
)
from hbof.bazi.domain.pillars import build_day_master, build_pillars, build_void
from hbof.bazi.domain.relations import build_natal_fuyin, build_natal_relations
from hbof.bazi.domain.settings import DEFAULT_BAZI_SETTINGS, resolve_bazi_settings
from hbof.bazi.domain.shensha import build_shensha
from hbof.bazi.domain.structure import (
    build_day_master_roots,
    build_five_element_distribution,
    build_ten_god_counts,
)
from hbof.calendar import (
    BirthMomentInput,
    CalendarResult,
    CalendarService,
    GanZhi,
    GregorianDateParts,
    LunarDateParts,
    MinuteTime,
    ShichenTime,
    UnknownTime,
)
from tests.reference import bazi_material_cases as material
from tests.reference._fixtures import ganzhi_index, solar_terms
from tests.reference.bazi_material_cases import (
    BAZI_MATERIAL_CASES,
    BaziMaterialCase,
    HitLiteral,
    PillarLiteral,
    SourceKind,
)
from tests.reference.test_bazi_dayun_reference import (
    check_timeline,
    local,
    ref_year_index,
)
from tests.unit.bazi.test_chart_assembly_guard import (
    chart_document,
    charts_of,
    resolve_pointer,
)

pytestmark = pytest.mark.reference

STEMS: Final = "甲乙丙丁戊己庚辛壬癸"
BRANCHES: Final = "子丑寅卯辰巳午未申酉戌亥"
POSITIONS: Final = {
    "年": PillarPosition.YEAR,
    "月": PillarPosition.MONTH,
    "日": PillarPosition.DAY,
    "時": PillarPosition.HOUR,
}

# data-model §1.1（素材 §7.1、§17.2）；日柱標「日主」。
STEM_TEN_GODS: Final = {
    "比肩": StemTenGod.BIJIAN,
    "劫財": StemTenGod.JIECAI,
    "食神": StemTenGod.SHISHEN,
    "傷官": StemTenGod.SHANGGUAN,
    "偏財": StemTenGod.PIANCAI,
    "正財": StemTenGod.ZHENGCAI,
    "七殺": StemTenGod.QISHA,
    "正官": StemTenGod.ZHENGGUAN,
    "偏印": StemTenGod.PIANYIN,
    "正印": StemTenGod.ZHENGYIN,
    "日主": StemTenGod.DAY_MASTER,
}
# data-model §1.3（素材 §9）。
GROWTH_STAGES: Final = {
    "長生": GrowthStage.CHANGSHENG,
    "沐浴": GrowthStage.MUYU,
    "冠帶": GrowthStage.GUANDAI,
    "臨官": GrowthStage.LINGUAN,
    "帝旺": GrowthStage.DIWANG,
    "衰": GrowthStage.SHUAI,
    "病": GrowthStage.BING,
    "死": GrowthStage.SI,
    "墓": GrowthStage.MU,
    "絕": GrowthStage.JUE,
    "胎": GrowthStage.TAI,
    "養": GrowthStage.YANG,
}
# data-model §1.4（素材 §5.2）：代碼與納音五行。
NAYIN: Final = {
    "海中金": (NayinCode.HAI_ZHONG_JIN, 3),
    "爐中火": (NayinCode.LU_ZHONG_HUO, 1),
    "大林木": (NayinCode.DA_LIN_MU, 0),
    "路旁土": (NayinCode.LU_PANG_TU, 2),
    "劍鋒金": (NayinCode.JIAN_FENG_JIN, 3),
    "山頭火": (NayinCode.SHAN_TOU_HUO, 1),
    "澗下水": (NayinCode.JIAN_XIA_SHUI, 4),
    "城頭土": (NayinCode.CHENG_TOU_TU, 2),
    "白蠟金": (NayinCode.BAI_LA_JIN, 3),
    "楊柳木": (NayinCode.YANG_LIU_MU, 0),
    "泉中水": (NayinCode.QUAN_ZHONG_SHUI, 4),
    "屋上土": (NayinCode.WU_SHANG_TU, 2),
    "霹靂火": (NayinCode.PI_LI_HUO, 1),
    "松柏木": (NayinCode.SONG_BAI_MU, 0),
    "長流水": (NayinCode.CHANG_LIU_SHUI, 4),
    "沙中金": (NayinCode.SHA_ZHONG_JIN, 3),
    "山下火": (NayinCode.SHAN_XIA_HUO, 1),
    "平地木": (NayinCode.PING_DI_MU, 0),
    "壁上土": (NayinCode.BI_SHANG_TU, 2),
    "金箔金": (NayinCode.JIN_BO_JIN, 3),
    "覆燈火": (NayinCode.FU_DENG_HUO, 1),
    "天河水": (NayinCode.TIAN_HE_SHUI, 4),
    "大驛土": (NayinCode.DA_YI_TU, 2),
    "釵釧金": (NayinCode.CHAI_CHUAN_JIN, 3),
    "桑柘木": (NayinCode.SANG_ZHE_MU, 0),
    "大溪水": (NayinCode.DA_XI_SHUI, 4),
    "沙中土": (NayinCode.SHA_ZHONG_TU, 2),
    "天上火": (NayinCode.TIAN_SHANG_HUO, 1),
    "石榴木": (NayinCode.SHI_LIU_MU, 0),
    "大海水": (NayinCode.DA_HAI_SHUI, 4),
}

BAZI_CALENDAR_DEFAULTS: Final = {
    "year_boundary": "lichun",
    "late_zi_day": "advance",
    "late_zi_hour_stem_basis": "follow_day_pillar",
    "true_solar_time": "off",
    "lunar_table_basis": "utc_plus_8",
}

CASES_BY_ID: Final = {case.case_id: case for case in BAZI_MATERIAL_CASES}
FOUR_PILLAR_CASE_IDS: Final = (
    "material-19-case-1",
    "material-19-case-2",
    "material-19-case-3",
    "material-19-case-4",
    "material-19-case-5",
    "material-19-case-6",
    "spec-us1-3",
    "material-18.1-demo",
)


def gz(label: str) -> GanZhi:
    return GanZhi.from_index(ganzhi_index(label))


def resolve(service: CalendarService, case: BaziMaterialCase) -> CalendarResult:
    date_text, time_text = case.birth_local.split(" ")
    date = dt.date.fromisoformat(date_text)
    clock = dt.time.fromisoformat(time_text)
    return service.resolve_birth_moment(
        BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(date.year, date.month, date.day),
            time=MinuteTime(hour=clock.hour, minute=clock.minute),
            timezone=case.timezone,
            settings=dict(BAZI_CALENDAR_DEFAULTS),
        )
    )


def chart_pillars(result: CalendarResult) -> Pillars:
    return build_pillars(
        year=result.year_pillar,
        month=result.month_pillar,
        day=result.day_pillar,
        hour=result.hour_pillar,
        settings=DEFAULT_BAZI_SETTINGS,
    )


def pillar_at(pillars: Pillars, position: PillarPosition) -> PillarDetail:
    detail = {
        PillarPosition.YEAR: pillars.year,
        PillarPosition.MONTH: pillars.month,
        PillarPosition.DAY: pillars.day,
        PillarPosition.HOUR: pillars.hour,
    }[position]
    assert detail is not None
    return detail


# --- US1 #2：§19 案例 1–6（另含 US1 #3 與 §18.1）四柱 ---------------------------------


@pytest.mark.parametrize("case_id", FOUR_PILLAR_CASE_IDS)
def test_four_pillars_match_material(
    calendar_service: CalendarService, case_id: str
) -> None:
    case = CASES_BY_ID[case_id]
    pillars = chart_pillars(resolve(calendar_service, case))
    actual = tuple(
        pillar_at(pillars, position).ganzhi
        for position in (
            PillarPosition.YEAR,
            PillarPosition.MONTH,
            PillarPosition.DAY,
            PillarPosition.HOUR,
        )
    )
    assert actual == tuple(gz(label) for label in case.expected_pillars)


def test_case_4_is_gui_mao_yi_chou_ding_you_bing_wu(
    calendar_service: CalendarService,
) -> None:
    """US1 #2 明列：案例 4 為癸卯 乙丑 丁酉 丙午。"""
    case = CASES_BY_ID["material-19-case-4"]
    assert case.expected_pillars == ("癸卯", "乙丑", "丁酉", "丙午")
    pillars = chart_pillars(resolve(calendar_service, case))
    assert pillar_at(pillars, PillarPosition.DAY).ganzhi == gz("丁酉")


# --- US1 #1：§18.1 每柱衍生欄位 ------------------------------------------------------


DEMO: Final = CASES_BY_ID["material-18.1-demo"]
# spec US1 #1：年柱庚午屬甲子旬，空亡戌亥（fixture 只收日柱旬，故此處以字面量補列）。
DEMO_YEAR_XUN: Final = "甲子"
DEMO_YEAR_KONGWANG: Final = ("戌", "亥")


@pytest.mark.parametrize(
    "literal", DEMO.expected_pillar_details, ids=lambda p: POSITIONS[p.position].value
)
def test_demo_derived_fields(
    calendar_service: CalendarService, literal: PillarLiteral
) -> None:
    pillars = chart_pillars(resolve(calendar_service, DEMO))
    detail = pillar_at(pillars, POSITIONS[literal.position])
    assert detail.ganzhi == gz(literal.ganzhi)
    assert detail.stem_ten_god == STEM_TEN_GODS[literal.stem_ten_god]
    assert [(hs.stem, hs.ten_god) for hs in detail.hidden_stems] == [
        (STEMS.index(hs.stem), STEM_TEN_GODS[hs.ten_god]) for hs in literal.hidden_stems
    ]
    assert detail.growth_stage == GROWTH_STAGES[literal.growth_stage]
    code, element = NAYIN[literal.nayin]
    assert (detail.nayin.code, detail.nayin.element) == (code, element)
    # §18.1「原局無申酉，空亡不落原局」；年柱旬空戌亥亦不落原局。
    assert (detail.in_void.day_xun, detail.in_void.year_xun) == (False, False)
    # US1 #1：自坐與柱空亡（FR-080、FR-085）。
    assert detail.own_growth_stage == GROWTH_STAGES[literal.own_growth_stage]
    assert detail.pillar_void.void_branches == tuple(
        BRANCHES.index(branch) for branch in literal.pillar_void
    )


def test_demo_day_master_and_void(calendar_service: CalendarService) -> None:
    result = resolve(calendar_service, DEMO)
    assert result.day_pillar is not None
    assert DEMO.expected_day_master is not None
    assert build_day_master(result.day_pillar).stem == STEMS.index(
        DEMO.expected_day_master
    )
    void = build_void(
        year=result.year_pillar,
        month=result.month_pillar,
        day=result.day_pillar,
        hour=result.hour_pillar,
    )
    assert DEMO.expected_day_xun is not None
    assert void.day_xun is not None
    assert void.day_xun.xun_head_index == ganzhi_index(DEMO.expected_day_xun)
    assert void.day_xun.void_branches == tuple(
        BRANCHES.index(b) for b in DEMO.expected_day_kongwang
    )
    assert void.day_xun.hit_positions == ()
    assert void.year_xun is not None
    assert void.year_xun.xun_head_index == ganzhi_index(DEMO_YEAR_XUN)
    assert void.year_xun.void_branches == tuple(
        BRANCHES.index(b) for b in DEMO_YEAR_KONGWANG
    )
    assert void.year_xun.hit_positions == ()


# --- US1 #3：晚子時進一日、時干跟隨日柱日干，日主為乙 --------------------------------

US1_3: Final = CASES_BY_ID["spec-us1-3"]
YI: Final = STEMS.index("乙")
# 依素材 §7.1 判定表與 §9 長生表乙列逐格讀出（乙為日主，不是甲）：
# 年 甲辰：甲＝同我異陰陽＝劫財；乙在辰＝冠帶。
# 月 丙寅：丙＝我生異陰陽＝傷官；乙在寅＝帝旺。
# 日 乙巳：日主；乙在巳＝沐浴。
# 時 丙子：丙＝傷官；乙在子＝病。
US1_3_EXPECTED: Final = {
    PillarPosition.YEAR: (StemTenGod.JIECAI, GrowthStage.GUANDAI),
    PillarPosition.MONTH: (StemTenGod.SHANGGUAN, GrowthStage.DIWANG),
    PillarPosition.DAY: (StemTenGod.DAY_MASTER, GrowthStage.MUYU),
    PillarPosition.HOUR: (StemTenGod.SHANGGUAN, GrowthStage.BING),
}


def test_late_zi_hour_day_master_is_yi(calendar_service: CalendarService) -> None:
    assert US1_3.expected_day_master == "乙"
    result = resolve(calendar_service, US1_3)
    # 晚子時進一日：有效日期為次日；時干跟隨進位後日柱乙 → 丙子。
    assert result.effective_date == dt.date(2024, 2, 11)
    assert result.day_pillar == gz("乙巳")
    assert result.hour_pillar == gz("丙子")
    assert build_day_master(result.day_pillar).stem == YI

    pillars = chart_pillars(result)
    for position, (ten_god, stage) in US1_3_EXPECTED.items():
        detail = pillar_at(pillars, position)
        assert detail.stem_ten_god == ten_god
        assert detail.growth_stage == stage
        assert detail.growth_stage_evidence is not None
        assert detail.growth_stage_evidence.stems == (YI,)
        assert detail.growth_stage_evidence.values["day_master"] == YI


# --- T065：§18.1 整盤結構、原局關係與神煞（SC-001） ------------------------------


def _check_demo_evidence(evidence: BaziEvidence, rule_code: str) -> None:
    assert evidence.rule_code == rule_code
    assert evidence.positions == material.DEMO_POSITIONS
    assert evidence.stems == material.DEMO_STEMS
    assert evidence.branches == material.DEMO_BRANCHES


def test_demo_day_master_roots(calendar_service: CalendarService) -> None:
    pillars = chart_pillars(resolve(calendar_service, DEMO))
    result = build_day_master_roots(pillars)
    assert result is not None
    assert result.basis_positions == material.DEMO_POSITIONS
    assert tuple(map(astuple, result.roots)) == material.DEMO_METAL_ROOTS
    _check_demo_evidence(result.evidence, "DAY_MASTER_ROOTS_BY_ELEMENT")
    assert result.evidence.values == {"day_master": 6}


def test_demo_ten_god_counts(calendar_service: CalendarService) -> None:
    """US2 #3：按 §2.10 欄序展開實際值，包含每個十神的全部根與狀態。"""
    pillars = chart_pillars(resolve(calendar_service, DEMO))
    result = build_ten_god_counts(pillars)
    assert result is not None
    assert result.basis_positions == material.DEMO_POSITIONS
    assert tuple(map(astuple, result.items)) == material.DEMO_TEN_GODS
    _check_demo_evidence(result.evidence, "TEN_GOD_COUNT_W_V1")
    assert result.evidence.values == {"day_master": 6}


def test_demo_five_element_distribution(calendar_service: CalendarService) -> None:
    """US2 #4：分數、占比及未約分的分子、分母皆精確比對。"""
    pillars = chart_pillars(resolve(calendar_service, DEMO))
    result = build_five_element_distribution(pillars)
    assert result.label_code == "QUANTITATIVE_AID"
    assert result.basis_positions == material.DEMO_POSITIONS
    assert tuple(map(astuple, result.elements)) == material.DEMO_ELEMENTS
    assert result.total == material.DEMO_TOTAL
    assert result.month_multiplier == material.DEMO_MONTH_MULTIPLIER
    _check_demo_evidence(result.evidence, "FIVE_ELEMENT_DISTRIBUTION_V1")
    assert result.evidence.values == {
        "month_multiplier": material.DEMO_MONTH_MULTIPLIER
    }


def test_demo_natal_relations_and_fuyin(calendar_service: CalendarService) -> None:
    """US2 #2：月時辛巳只列一筆原局伏吟，無支伏吟或一般關係。"""
    result = resolve(calendar_service, DEMO)
    relations = build_natal_relations(
        year=result.year_pillar,
        month=result.month_pillar,
        day=result.day_pillar,
        hour=result.hour_pillar,
        settings=DEFAULT_BAZI_SETTINGS,
    )
    assert relations.basis_positions == material.DEMO_POSITIONS
    assert relations.items == material.DEMO_RELATIONS
    marks = build_natal_fuyin(
        year=result.year_pillar,
        month=result.month_pillar,
        day=result.day_pillar,
        hour=result.hour_pillar,
    )
    assert tuple(map(astuple, marks)) == material.DEMO_FUYIN


def _check_demo_hit(hit: ShenshaHit, expected: HitLiteral) -> None:
    # T063、T064 的表示方式：主欄取首筆依據，童子煞另列所有依據。
    basis, target = expected.grounds[0]
    assert hit.code == expected.code
    assert hit.set == expected.set
    assert hit.position == expected.position
    assert hit.basis == basis
    assert hit.basis_position == expected.basis_position
    assert astuple(hit.target) == target
    assert tuple(map(astuple, hit.grounds)) == expected.grounds
    assert hit.source_groups == expected.source_groups
    assert hit.year_day_both is expected.year_day_both
    assert hit.is_self_seat is False
    assert hit.is_day_stem_hit is expected.is_day_stem_hit
    assert hit.method_version == expected.method_version
    assert hit.note_codes == expected.note_codes
    assert hit.rule_code == expected.rule_code


@pytest.mark.parametrize("case", material.DEMO_SHENSHA_CASES, ids=lambda c: c.case_id)
def test_demo_shensha(
    calendar_service: CalendarService, case: BaziMaterialCase
) -> None:
    """US2 #1、#9–#11、#13：逐柱比對完整清單，保留重複項以偵測多報。"""
    result = resolve(calendar_service, case)
    actual = build_shensha(
        year=result.year_pillar,
        month=result.month_pillar,
        day=result.day_pillar,
        hour=result.hour_pillar,
        settings=resolve_bazi_settings(dict(case.bazi_settings)),
    )
    assert actual.set == case.expected_shensha_set
    assert actual.label_code == "TRADITIONAL_TERM"
    assert actual.basis_positions == material.DEMO_POSITIONS
    assert actual.undetermined_positions == ()
    assert tuple(map(astuple, actual.self_seat_flags)) == material.DEMO_SELF_SEAT_FLAGS
    assert len(actual.hits) == len(case.expected_hits)
    for index, expected in enumerate(case.expected_hits):
        _check_demo_hit(actual.hits[index], expected)


# --- T079：§18.1 大運 10 步干支、起運與交運（SC-001、SC-004；US3 #1、#2） -----------

SPEC_TEXT: Final = (
    Path(__file__).resolve().parents[3] / material.BAZI_SPEC_FILE
).read_text(encoding="utf-8")
# §18.1：1990-05-15 10:30 Asia/Taipei（1990 年無夏令時間，+08:00）。
DEMO_CLOCK: Final = dt.datetime.combine(dt.date(1990, 5, 15), dt.time(10, 30))
DEMO_BIRTH_UTC: Final = (DEMO_CLOCK - dt.timedelta(hours=8)).replace(tzinfo=dt.UTC)


@pytest.mark.parametrize(
    ("gender", "steps", "jie_code", "hand"),
    [
        ("male", material.DEMO_DAYUN_FORWARD, "mangzhong", material.DEMO_QIYUN_MALE),
        ("female", material.DEMO_DAYUN_BACKWARD, "lixia", material.DEMO_QIYUN_FEMALE),
    ],
    ids=["male-forward", "female-backward"],
)
def test_demo_dayun_steps_qiyun_and_jiaoyun(
    calendar_service: CalendarService,
    gender: str,
    steps: tuple[str, ...],
    jie_code: str,
    hand: tuple[tuple[int, tuple[int, int, int, int], str], ...],
) -> None:
    assert material.DEMO_DAYUN_SOURCE.section.startswith("User Story 3")
    assert "、".join(steps) in SPEC_TEXT
    date_text, time_text = DEMO.birth_local.split(" ")
    assert (date_text, time_text) == ("1990-05-15", "10:30")
    service = build_bazi_service(calendar_service)
    chart = service.chart(
        BaziChartInput(
            moment=BirthMomentInput(
                calendar="gregorian",
                gregorian_date=GregorianDateParts(1990, 5, 15),
                time=MinuteTime(hour=10, minute=30),
                timezone=DEMO.timezone,
                settings=dict(BAZI_CALENDAR_DEFAULTS),
            ),
            gender=gender,
        )
    ).chart
    assert chart is not None
    assert chart.dayun is not None
    assert chart.liunian is not None
    dayun, liunian = chart.dayun, chart.liunian
    assert [step.ganzhi for step in dayun.steps] == [gz(label) for label in steps]
    # 年柱庚午（1990）；T076 獨立函式由 csv 推得全部起運、交運、年齡與年份欄位。
    expected = check_timeline(
        dayun,
        liunian,
        birth_utc=DEMO_BIRTH_UTC,
        clock_local=DEMO_CLOCK,
        gender=gender,
        conversion="minute",
        year_index=ref_year_index(1990),
        year_boundary="lichun",
    )
    assert expected.jie_code == jie_code
    # 與手算字面量互相核對（模稜的立夏兩種對外分鐘各一組）。
    derived = (
        expected.minutes_diff,
        expected.interval,
        f"{expected.first_jiaoyun:%Y-%m-%d %H:%M}",
    )
    assert derived in hand


# --- T094：US6 格局名稱、從格與化氣的整盤比對（SC-001、SC-013） ---------------------
# 每盤經 `BaziService.chart()` 排出完整命盤，再逐項比對 fixture 字面量。字面量中的
# `None`／`?` 表示來源未列，該項不比對。

ELEMENTS: Final = "木火土金水"
ROOT_GROUPS: Final = {"印": "resource", "比劫": "same"}
GATE_MARKS: Final = {"✓": "pass", "✗": "fail"}
GEJU_CASES: Final = material.GEJU_CASES


def chart_input(case: BaziMaterialCase) -> BaziChartInput:
    date_text, time_text = case.birth_local.split(" ")
    date = dt.date.fromisoformat(date_text)
    clock = dt.time.fromisoformat(time_text)
    return BaziChartInput(
        moment=BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(date.year, date.month, date.day),
            time=MinuteTime(hour=clock.hour, minute=clock.minute),
            timezone=case.timezone,
            settings=dict(BAZI_CALENDAR_DEFAULTS),
        ),
        gender={"男": "male", "女": "female"}[case.gender],
        bazi_settings=dict(case.bazi_settings) or None,
    )


def full_chart(service: BaziService, case: BaziMaterialCase) -> BaziChart:
    result = service.chart(chart_input(case))
    assert result.result_kind == "chart"
    assert result.candidates is None
    assert result.chart is not None
    return result.chart


def _gate_states(gates: tuple[GateResult, ...]) -> str:
    return "".join(
        {"pass": "✓", "fail": "✗"}.get(gate.state.value, "·") for gate in gates
    )


def _check_marks(expected: str, actual: str) -> None:
    assert len(expected) == len(actual)
    for want, got in zip(expected, actual, strict=True):
        if want != "?":
            assert got == want, (expected, actual)


def _roots(literals: tuple[material.RootLiteral, ...]) -> list[tuple[str, int, D]]:
    return sorted(
        (ROOT_GROUPS[r.group], ELEMENTS.index(r.element), r.weight) for r in literals
    )


def _actual_roots(roots: tuple[YinbiRoot, ...]) -> list[tuple[str, int, D]]:
    return sorted((r.ten_god_group, r.element, r.root_weight) for r in roots)


def _check_cong(row: CongEvaluation, literal: material.CongLiteral) -> None:
    assert row.cong_type.value == literal.cong_type
    if literal.label is not None:
        assert row.label.value == literal.label
    gates = row.gates
    _check_marks(
        literal.gates,
        _gate_states((gates.a, gates.b, gates.c, gates.d, gates.e, gates.f, gates.g)),
    )
    values = row.evidence_values
    if literal.f is not None:
        assert values.f.value == literal.f
    if literal.e is not None:
        e = next(item for item in values.e if item.element == row.followed_element)
        assert e.value == literal.e
    if literal.followed_percent is not None:
        assert values.followed_percent.percent == literal.followed_percent
    if literal.support_percent is not None:
        assert values.support_percent.percent == literal.support_percent
    if literal.raw_roots is not None:
        assert _actual_roots(values.raw_yinbi_roots) == _roots(literal.raw_roots)
    if literal.validations is not None:
        assert len(values.yinbi_validations) == len(literal.validations)
        for actual, expected in zip(
            values.yinbi_validations, literal.validations, strict=True
        ):
            assert actual.pairing_grade.value == expected.pairing_grade
            if expected.conditions is not None:
                main = tuple(
                    c for c in actual.conditions if c.code.value[1:] in CONDITIONS
                )
                assert (
                    "".join(
                        {"pass": "✓", "fail": "✗"}.get(c.state.value, "·") for c in main
                    )
                    == expected.conditions
                )
            if expected.hua_root_weight is not None:
                assert actual.hua_root_weight == expected.hua_root_weight
            if expected.hua_e is not None:
                assert actual.hua_e == expected.hua_e
    if literal.after_roots is not None:
        assert values.after_combination_yinbi_roots is not None
        assert _actual_roots(values.after_combination_yinbi_roots) == _roots(
            literal.after_roots
        )
    elif literal.validations is not None and not any(
        v.pairing_grade == "transformation_success" for v in literal.validations
    ):
        # 只有合化成功才計算合化後印比透根（FR-027）。
        assert values.after_combination_yinbi_roots is None
    if literal.effective_source is not None:
        assert values.effective_yinbi_roots.source.value == literal.effective_source
    if literal.yin_trend is not None:
        assert row.is_yin_stem_following_trend is literal.yin_trend


# (1)(2)(3)(4)(5a)(5b)(6)(7)：條件代碼去掉前綴 c。
CONDITIONS: Final = ("1", "2", "3", "4", "5a", "5b", "6", "7")


def test_geju_case_sources_are_verbatim() -> None:
    """四柱與預期的出處：`source_quote` 逐字出現在所引文件。"""
    root = Path(__file__).resolve().parents[3]
    for case in (*GEJU_CASES,):
        expectation = case.expected_geju
        assert expectation is not None
        text = (root / expectation.source.source_file).read_text(encoding="utf-8")
        assert expectation.source_quote in text, case.case_id
    # §19.1 六例的四柱也逐字見於素材「從格與化氣門檻試算」表。
    material_text = (root / material.BAZI_MATERIAL_FILE).read_text(encoding="utf-8")
    for case in material.GEJU_MATERIAL_CASES:
        assert f"| {' '.join(case.expected_pillars)} |" in material_text


JIE_MARGIN: Final = dt.timedelta(hours=48)


@pytest.mark.parametrize(
    "case",
    [c for c in GEJU_CASES if c.provenance.kind is SourceKind.SYNTHETIC],
    ids=lambda case: case.case_id,
)
def test_geju_synthetic_inputs_are_48_hours_from_jie(case: BaziMaterialCase) -> None:
    """T094 合成輸入距最近「節」交接至少 48 小時。

    以獨立的 `solar_terms.csv`（寿星，經 `tests.reference._fixtures` 讀取，不經被測
    系統）比對實際時間差：鐘面讀數依 `zoneinfo` 換成 UTC 後與每個「節」的
    `instant_utc` 相減，不只比日期。不取代 SC-003 獨立來源交叉核對。
    """
    birth_utc = (
        dt.datetime.strptime(case.birth_local, "%Y-%m-%d %H:%M")
        .replace(tzinfo=ZoneInfo(case.timezone))
        .astimezone(dt.UTC)
    )
    nearest = min(
        abs(row.instant_utc - birth_utc) for row in solar_terms() if row.is_jie
    )
    assert nearest >= JIE_MARGIN, (case.case_id, nearest)


def test_jie_margin_check_uses_elapsed_time() -> None:
    """自檢：2047-07-05 06:00 在 UTC 距小暑 45:30:36（不足），東八區 53:30:36。"""
    xiaoshu = next(
        row.instant_utc
        for row in solar_terms()
        if (row.year, row.term_code) == (2047, "xiaoshu")
    )
    utc = dt.datetime(2047, 7, 5, 6, 0, tzinfo=dt.UTC)
    taipei = dt.datetime(2047, 7, 5, 6, 0, tzinfo=ZoneInfo("Asia/Taipei"))
    assert xiaoshu - utc == dt.timedelta(hours=45, minutes=30, seconds=36)
    assert xiaoshu - taipei == dt.timedelta(hours=53, minutes=30, seconds=36)


@pytest.mark.parametrize("case", GEJU_CASES, ids=lambda case: case.case_id)
def test_geju_whole_chart(
    calendar_service: CalendarService, case: BaziMaterialCase
) -> None:
    expectation = case.expected_geju
    assert expectation is not None
    chart = full_chart(build_bazi_service(calendar_service), case)
    pillars = tuple(
        pillar_at(chart.pillars, position).ganzhi
        for position in (
            PillarPosition.YEAR,
            PillarPosition.MONTH,
            PillarPosition.DAY,
            PillarPosition.HOUR,
        )
    )
    assert pillars == tuple(gz(label) for label in case.expected_pillars)
    assert chart.data_quality_grade.value == "A"
    assert chart.is_partial is False
    assert chart.undetermined_fields == ()
    geju = chart.geju
    assert geju is not None
    assert geju.label_codes == ("TRADITIONAL_TERM", "CANDIDATE_NOT_CONCLUSION")
    month_order = geju.month_order
    assert month_order.basis is not None
    assert month_order.basis.month_branch == pillars[1].branch
    if expectation.month_order is not None:
        assert tuple(n.value for n in month_order.names) == expectation.month_order
        assert month_order.kind == (
            "zaqi" if expectation.month_order == ("zaqi_ge",) else "named"
        )
    if expectation.zaqi is not None:
        assert [
            (c.ten_god.value, tuple(g.kind for g in c.grounds))
            for c in geju.zaqi_candidates
        ] == list(expectation.zaqi)

    rows = geju.cong_evaluations
    assert rows, "日主可判定時至少 1 筆從格判定（data-model §2.16）"
    # 正格備選保留月令格局名稱或雜氣候選（FR-027）。
    for row in rows:
        assert row.regular_alternative.names == month_order.names
        assert row.regular_alternative.zaqi is (month_order.kind == "zaqi")
    if expectation.main_status is not None:
        assert {row.main_status.value for row in rows} == {expectation.main_status}
    if expectation.followers is not None:
        actual: list[tuple[int, D]] = []
        for row in rows:
            e = next(
                i for i in row.evidence_values.e if i.element == row.followed_element
            )
            actual.append((row.followed_element, e.value))
        actual += [(p.element, p.e) for p in rows[0].parallel_followers]
        assert [element for element, _ in actual] == [
            ELEMENTS.index(element) for element, _ in expectation.followers
        ]
        for (_, got), (_, want) in zip(actual, expectation.followers, strict=True):
            if want is not None:
                assert got == want
    for literal in expectation.cong:
        (row,) = [
            r for r in rows if r.followed_element == ELEMENTS.index(literal.element)
        ]
        _check_cong(row, literal)

    if expectation.huaqi is not None:
        assert len(geju.huaqi_evaluations) == len(expectation.huaqi)
        for hua, want in zip(geju.huaqi_evaluations, expectation.huaqi, strict=True):
            assert hua.partner.position == POSITIONS[want.partner_position]
            assert hua.hua_element == ELEMENTS.index(want.hua_element)
            assert hua.label.value == want.label
            g = hua.gates
            assert (
                _gate_states((g.g1, g.g2, g.g3, g.g4, g.g5a, g.g5b, g.g6, g.g7))
                == want.gates
            )
            assert (
                hua.values.hua_root_weight,
                hua.values.dm_same_element_weight,
                hua.values.hua_e,
            ) == (want.hua_root_weight, want.dm_same_element_weight, want.hua_e)

    # US6 #8、#14：十神與干支關係不因判定改寫（FR-018）。
    for position, ten_god in expectation.stem_ten_gods:
        detail = pillar_at(chart.pillars, POSITIONS[position])
        assert detail.stem_ten_god == STEM_TEN_GODS[ten_god]
    for first, second in expectation.undetermined_combinations:
        positions = (POSITIONS[first], POSITIONS[second])
        (relation,) = [
            r
            for r in chart.relations.items
            if r.type == "STEM_COMBINATION"
            and tuple(m.position for m in r.members) == positions
        ]
        assert relation.transformation_status == "NOT_DETERMINED_IN_THIS_RULE_VERSION"


# --- T138：部分命盤、候選命盤與接近節交接（FR-005、FR-037、FR-039） -------------------


def birth(
    day: str,
    time: MinuteTime | ShichenTime | UnknownTime,
    timezone: str = "Asia/Taipei",
    **settings: str,
) -> BirthMomentInput:
    date = dt.date.fromisoformat(day)
    return BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(date.year, date.month, date.day),
        time=time,
        timezone=timezone,
        settings=BAZI_CALENDAR_DEFAULTS | settings,
    )


def male_chart(service: CalendarService, moment: BirthMomentInput) -> BaziChartResult:
    return build_bazi_service(service).chart(
        BaziChartInput(moment=moment, gender="male")
    )


def pillar_labels(chart: BaziChart) -> str:
    """「年 月 日 時」，不可判定的柱記為 `_`。"""
    pillars = chart.pillars
    return " ".join(
        "_" if p is None else STEMS[p.ganzhi.stem] + BRANCHES[p.ganzhi.branch]
        for p in (pillars.year, pillars.month, pillars.day, pillars.hour)
    )


def test_us5_1_azhe_chart(calendar_service: CalendarService) -> None:
    """US5 #1：三柱、月刃格（丙日午月，午為丙的帝旺），2002 年有歸屬未定段。

    交運界限的推導見 `test_window_timeline_matches_reference[us5-1]`。午未六合只列在
    「已交運」（第一步乙未）的可能歸屬下。
    """
    moment = birth("1996-06-18", UnknownTime())
    (chart,) = charts_of(male_chart(calendar_service, moment))
    assert pillar_labels(chart) == "丙子 甲午 丙戌 _"
    assert chart.geju is not None
    assert chart.geju.month_order.names == ("yueren_ge",)

    assert chart.liunian is not None
    entry = chart.liunian[2002 - 1996]
    assert (entry.year, entry.ganzhi) == (2002, gz("壬午"))
    earliest, latest = local(2002, 7, 9, 1, 0), local(2002, 11, 7, 0, 0)
    assert [(s.status, s.start, s.end) for s in entry.segments] == [
        ("determined", local(2002, 1, 1, 0, 0), earliest),
        ("undetermined", earliest, latest),
        ("determined", latest, local(2003, 1, 1, 0, 0)),
    ]
    assert [
        (
            a.condition,
            a.attribution.kind,
            a.attribution.step,
            [event.type for event in a.dayun_events],
        )
        for a in entry.segments[1].attributions
    ] == [
        ("not_yet_changed", "childhood", None, []),
        ("already_changed", "dayun", 1, ["BRANCH_SIX_COMBINATION"]),
    ]


# 旗標延伸清單：規則見 data-model §2.26.4～§2.26.6，次序見 §2.26.2，編號見 §2.26.9。


def by_day(position: str) -> tuple[str, ...]:
    """日柱改變時，該柱受影響的五個子路徑。"""
    return (
        f"/pillars/{position}/stem_ten_god",
        f"/pillars/{position}/hidden_stems",
        f"/pillars/{position}/growth_stage",
        f"/pillars/{position}/growth_stage_evidence",
        f"/pillars/{position}/in_void/day_xun",
    )


STRUCTURE: Final = (
    "/day_master_roots",
    "/ten_god_counts",
    "/five_element_distribution",
    "/void",
    "/relations",
    "/fuyin_marks",
    "/shensha",
    "/geju",
)
DIRECTION: Final = ("/dayun/direction", "/dayun/direction_basis")
QIYUN: Final = (
    "/dayun/qiyun",
    "/dayun/childhood",
    "/dayun/steps",
    "/dayun/end_boundary",
)
TAI_YUAN: Final = "/auxiliary_pillars/tai_yuan"
TAI_XI: Final = "/auxiliary_pillars/tai_xi"
PALACES: Final = "/auxiliary_pillars/palaces"
# 第十八輪（§2.26.4）：排在既有 pointer 之後。
SEASONAL: Final = ("/seasonal_states", "/month_commander", "/xiaoyun")
IN_WINDOW: Final = ("/sun_signs", "/month_commander", "/xiaoyun")
E1: Final = (
    "/pillars/month",
    *STRUCTURE,
    *QIYUN,
    "/liunian",
    TAI_YUAN,
    *SEASONAL,
)
E2: Final = (
    "/pillars/year",
    "/pillars/month",
    "/pillars/day/in_void/year_xun",
    "/pillars/hour/in_void/year_xun",
    *STRUCTURE,
    *DIRECTION,
    *QIYUN,
    "/liunian",
    TAI_YUAN,
    PALACES,
    "/zodiac_branch",
    *SEASONAL,
)
E3: Final = (*E1[: -len(SEASONAL)], PALACES, "/zodiac_branch", *SEASONAL)
# 時柱為 null：等級 C、D 不列時柱；等級 B 的窗口可能改變時柱，所以照列 `/pillars/hour`。
E16: Final = (
    *by_day("year"),
    *by_day("month"),
    "/pillars/day",
    "/day_master",
    *STRUCTURE,
    *QIYUN,
    "/liunian",
    TAI_XI,
    *IN_WINDOW,
)
E17: Final = (
    *by_day("year"),
    *by_day("month"),
    "/pillars/day",
    "/pillars/hour",
    "/day_master",
    *STRUCTURE,
    *QIYUN,
    "/liunian",
    TAI_XI,
    PALACES,
    *IN_WINDOW,
)
E21: Final = (
    "/pillars/year",
    "/pillars/month/in_void/year_xun",
    "/pillars/day/in_void/year_xun",
    *STRUCTURE,
    *DIRECTION,
    *QIYUN,
    "/liunian",
    "/xiaoyun",
)
# BF-29：E16 改為農曆年界，再加年柱的依賴；`/pillars/year` 涵蓋該柱的子路徑。
NO_YEAR_PILLARS: Final = (
    "/pillars/year",
    *by_day("month"),
    "/pillars/month/in_void/year_xun",
    "/pillars/day",
    "/day_master",
    *STRUCTURE,
)
BF29_NO_DAYUN: Final = (*NO_YEAR_PILLARS, "/liunian", TAI_XI, *IN_WINDOW)
BF29_WITH_DAYUN: Final = (
    *NO_YEAR_PILLARS,
    *DIRECTION,
    *QIYUN,
    "/liunian",
    TAI_XI,
    *IN_WINDOW,
)

DST: Final = "DST_IN_EFFECT"
NEAR_JIE: Final = "NEAR_JIE_TRANSITION"
LUNAR: Final = {"year_boundary": "lunar_new_year"}
BF17: Final = birth("1979-08-15", ShichenTime(branch=4))
BF18: Final = birth("1979-08-15", UnknownTime())
BF28: Final = birth("1979-08-15", UnknownTime(), late_zi_day="no_advance")
BF29: Final = birth(
    "2024-02-10",
    UnknownTime(),
    "Australia/Sydney",
    late_zi_day="no_advance",
    **LUNAR,
)
BF27: Final = {
    "taipei-lichun": birth("2024-02-04", UnknownTime()),
    "taipei-lunar": birth("2024-02-04", UnknownTime(), **LUNAR),
    "seoul-lunar": birth("2024-03-05", UnknownTime(), "Asia/Seoul", **LUNAR),
}


def test_extension_literals_have_the_documented_counts() -> None:
    """自檢：人工清單的項數與 data-model §2.26.9 的 n 欄、tasks T138 相同。"""
    assert [len(e) for e in (E1, E2, E3, E16, E17, E21)] == [18, 25, 20, 29, 31, 19]


@pytest.mark.parametrize(
    ("moment", "expected"),
    [
        # US5 #5，等級 A：2024 驚蟄 10:23、立春 16:27（csv 02:23Z、08:27Z）。
        pytest.param(
            birth("2024-03-05", MinuteTime(hour=10, minute=22)),
            {"甲辰 丙寅 戊辰 丁巳": {NEAR_JIE: E1}},
            id="us5-5-jingzhe-before",
        ),
        pytest.param(
            birth("2024-03-05", MinuteTime(hour=10, minute=23)),
            {"甲辰 丁卯 戊辰 丁巳": {NEAR_JIE: E1}},
            id="us5-5-jingzhe-at",
        ),
        pytest.param(
            birth("2024-03-05", MinuteTime(hour=10, minute=24)),
            {"甲辰 丁卯 戊辰 丁巳": {NEAR_JIE: E1}},
            id="us5-5-jingzhe-after",
        ),
        pytest.param(
            birth("2024-02-04", MinuteTime(hour=16, minute=26)),
            {"癸卯 乙丑 戊戌 庚申": {NEAR_JIE: E2}},
            id="us5-5-lichun-lichun",
        ),
        pytest.param(
            birth("2024-02-04", MinuteTime(hour=16, minute=26), **LUNAR),
            {"癸卯 乙丑 戊戌 庚申": {NEAR_JIE: E3}},
            id="us5-5-lichun-lunar",
        ),
        # 1979-08-15 是閏六月廿三，另有不影響八字的 `LEAP_MONTH`。
        pytest.param(
            BF17, {"己未 壬申 甲寅 _": {DST: E17, "LEAP_MONTH": ()}}, id="bf-17-b"
        ),
        pytest.param(
            BF18, {"己未 壬申 甲寅 _": {DST: E16, "LEAP_MONTH": ()}}, id="bf-18-c"
        ),
        pytest.param(
            BirthMomentInput(
                calendar="lunar",
                lunar_date=LunarDateParts(1979, 6, True, 23),
                time=UnknownTime(),
                timezone="Asia/Taipei",
                settings=BAZI_CALENDAR_DEFAULTS,
            ),
            {"己未 壬申 甲寅 _": {DST: E16, "LEAP_MONTH": ()}},
            id="bf-18-d",
        ),
        # 標準時窗口跨 14、15 日，`no_advance` 下日柱不唯一。
        pytest.param(BF28, {"己未 壬申 _ _": {DST: E16}}, id="bf-18-bf-28-no-advance"),
        pytest.param(
            birth("1979-07-01", UnknownTime()),
            {"己未 庚午 己巳 _": {DST: E16}},
            id="bf-19-gap",
        ),
        pytest.param(
            birth("1979-09-30", UnknownTime()),
            {"己未 癸酉 庚子 _": {DST: E16}},
            id="bf-19-fold",
        ),
        # US5 #2、BF-27：001 對跨節窗口不輸出 `NEAR_JIE_TRANSITION`，也不得補出。
        pytest.param(
            BF27["taipei-lichun"],
            {"癸卯 乙丑 戊戌 _": {}, "甲辰 丙寅 戊戌 _": {}},
            id="us5-2-bf-27-lichun",
        ),
        pytest.param(
            BF27["taipei-lunar"],
            {"癸卯 乙丑 戊戌 _": {}, "癸卯 丙寅 戊戌 _": {}},
            id="us5-2-bf-27-lunar",
        ),
        pytest.param(
            BF27["seoul-lunar"],
            {
                "甲辰 丙寅 戊辰 _": {"LOCAL_LUNAR_TABLE_MAY_DIFFER": E21},
                "甲辰 丁卯 戊辰 _": {"LOCAL_LUNAR_TABLE_MAY_DIFFER": E21},
            },
            id="bf-27-seoul",
        ),
        # BF-29：2024-02-10、2038-02-04 是正月初一，標準時窗口跨前一日。2038 年當日
        # 05:04 立春，交接後的分鐘都在初一，年柱與大運方向可判定。
        pytest.param(BF29, {"_ 丙寅 _ _": {DST: BF29_NO_DAYUN}}, id="bf-29"),
        pytest.param(
            birth(
                "2038-02-04",
                UnknownTime(),
                "Australia/Sydney",
                late_zi_day="no_advance",
                **LUNAR,
            ),
            {
                "_ 癸丑 _ _": {DST: BF29_NO_DAYUN},
                "戊午 甲寅 _ _": {DST: BF29_WITH_DAYUN},
            },
            id="bf-29-candidates",
        ),
    ],
)
def test_flag_extensions_on_whole_charts(
    calendar_service: CalendarService,
    moment: BirthMomentInput,
    expected: dict[str, dict[str, tuple[str, ...]]],
) -> None:
    """FR-005、BF-31：各命盤依 001 旗標的次序逐筆延伸，每個 pointer 都能在該命盤解析。

    `expected`：每張命盤的四柱 → 各旗標代碼 → 延伸清單。
    """
    result = male_chart(calendar_service, moment)
    charts = charts_of(result)
    assert [pillar_labels(chart) for chart in charts] == list(expected)
    for chart, extensions in zip(charts, expected.values(), strict=True):
        assert [flag.code for flag in result.calendar.boundary_flags] == list(
            extensions
        )
        assert [
            (extension.code, extension.bazi_affected_fields)
            for extension in chart.boundary_flag_extensions
        ] == list(extensions.items())
        document = chart_document(chart)
        for pointers in extensions.values():
            for pointer in pointers:
                resolve_pointer(document, pointer)


@pytest.mark.parametrize(
    ("moment", "null_pointers"),
    [
        pytest.param(BF17, ("/pillars/hour",), id="bf-17"),
        pytest.param(BF28, ("/pillars/day", "/day_master"), id="bf-18-bf-28"),
        pytest.param(
            BF29,
            ("/pillars/year", "/pillars/day", "/day_master", "/liunian"),
            id="bf-29",
        ),
    ],
)
def test_null_pointers_are_extended_and_undetermined(
    calendar_service: CalendarService,
    moment: BirthMomentInput,
    null_pointers: tuple[str, ...],
) -> None:
    """§2.26.6：本身為 null 的 pointer 照列，並同時列入 `undetermined_fields`。"""
    (chart,) = charts_of(male_chart(calendar_service, moment))
    document = chart_document(chart)
    extension = chart.boundary_flag_extensions[0]
    undetermined = {field.path for field in chart.undetermined_fields}
    for pointer in null_pointers:
        assert resolve_pointer(document, pointer) is None
        assert pointer in extension.bazi_affected_fields
        assert pointer in undetermined


@pytest.mark.parametrize("moment", BF27.values(), ids=BF27)
def test_bf_27_transition_is_only_a_calendar_limitation(
    calendar_service: CalendarService, moment: BirthMomentInput
) -> None:
    """跨節已由兩張候選表達，不是任何一張命盤內欄位不可判定的原因。"""
    result = male_chart(calendar_service, moment)
    code = "TRANSITION_WITHIN_WINDOW"
    assert code in [limitation.code for limitation in result.calendar.limitations]
    for chart in charts_of(result):
        assert code not in {f.upstream_code for f in chart.undetermined_fields}
