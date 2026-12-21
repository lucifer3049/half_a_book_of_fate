"""T052（FR-002、FR-006、FR-007；SC-001；US1 #1–#3）。
T065（FR-013–024、FR-040、FR-044；SC-001；US2 #1–#4、#9–#11、#13）。
T079（SC-001、SC-004；US3 #1、#2）：§18.1 大運 10 步干支、起運與交運，經
`BaziService.timeline`；起運與交運的預期值依 T076 的獨立折算函式，由
`solar_terms.csv` 的 1990 立夏與芒種推得，另與 fixture 模組的手算字面量互相核對。

以真實 `CalendarService` 取得四柱，再交給 `hbof.bazi.domain.pillars` 的建構函式。
輸入與預期值全部取自 T040 字面量 fixture `tests/reference/bazi_material_cases.py`
（素材 `專案素材/ba-zi-kai-fa-zi-liao-gui-ge-shu.md` v2.4.6 §18.1、§19；spec US1 #3），
US2 的代碼與手算明細也在該模組，不由被測程式推算。

曆法設定明確傳入八字預設（FR-003）：年界立春、晚子時進一日、晚子時時干跟隨日柱、
真太陽時不校正、農曆表基準東八區。
"""

from __future__ import annotations

import datetime as dt
from dataclasses import astuple
from pathlib import Path
from typing import Final

import pytest

from hbof.bazi.application.service import build_bazi_service
from hbof.bazi.domain.codes import GrowthStage, NayinCode, PillarPosition, StemTenGod
from hbof.bazi.domain.models import (
    BaziChartInput,
    BaziEvidence,
    PillarDetail,
    Pillars,
    ShenshaHit,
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
    MinuteTime,
)
from tests.reference import bazi_material_cases as material
from tests.reference._fixtures import ganzhi_index
from tests.reference.bazi_material_cases import (
    BAZI_MATERIAL_CASES,
    BaziMaterialCase,
    HitLiteral,
    PillarLiteral,
)
from tests.reference.test_bazi_dayun_reference import check_timeline, ref_year_index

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
    assert hit.year_day_both is False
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
    dayun, liunian = service.timeline(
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
    )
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
