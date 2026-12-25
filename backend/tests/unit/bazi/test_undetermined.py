"""T135：不可判定柱與部分命盤的領域層（FR-037、FR-038；SC-007；US5 #1、#3；R-06）。

依據：spec FR-027 最後一點、FR-037、FR-038，US5 #1、#3，Edge Cases「時辰不詳」
「等級 B 時辰換算後跨兩個時辰」「日柱不可判定」「擴充神煞與部分命盤」「印比合化驗證與
部分命盤」；data-model §0.2、§0.3、§1.15、§1.16、§2.11、§2.18～§2.20、§2.25；
research R-06；2026-12-22 裁決（spec 第十五輪、tasks.md 檔末「Phase 8 裁決與紀錄」）。

預期值來源：
- 阿哲三柱丙子 甲午 丙戌與月刃格取自 spec US5 #1（素材 §8.1 範例）；2024-02-04 兩組
  候選柱取自 spec US5 #2。
- 藏干與權重抄自素材 §4.1（專氣 1.2、本氣 1.0、中氣 0.5、餘氣 0.3）；弔客「年支後二辰」
  抄自素材 §11.4；三合、三會局抄自素材 §10.2，化神月份抄自 §10.1；E、F、根合計依
  FR-027 公式逐筆手算（見各測試註解）。
- 上游代碼（`LimitationCode`）是 001 的輸出，不由八字層自算。

閘門四態的判定口徑（data-model §0.3、§2.18）：時柱（或年柱）不可判定時，只以可判定柱
計算；加入一柱只會增加天干、藏干與地支，因此「已知部分已足以決定」的閘門照判（如 F 已知
下界 > 1.0、已知強根存在），其餘依賴缺柱者標 `undeterminable`。另有兩點：
- 年月干合化成功會移走已知的印比透根，所以配對等級不可判定且化神既非同我也非生我時，
  (d) 不可判定。
- 每缺一柱至多補一支；某五行的三合、三會局所缺支數都多於缺柱數時，以「未成局」判定。
"""

from __future__ import annotations

import dataclasses
import re
from collections.abc import Iterator, Mapping
from datetime import date, datetime
from decimal import Decimal as D
from itertools import pairwise
from typing import Final

import pytest

from hbof.bazi.domain.codes import (
    CongLabel,
    CongType,
    GateState,
    GejuName,
    GrowthStage,
    HuaqiLabel,
    MainStatus,
    PairingGrade,
    PartialBasis,
    PillarPosition,
    QiPosition,
    ShenshaBasis,
    ShenshaCode,
    ShenshaSet,
    SourceGroup,
    StrongRootKind,
    UndeterminedReason,
    YinbiCondition,
    YinbiRootSource,
)
from hbof.bazi.domain.geju import build_geju
from hbof.bazi.domain.models import (
    YMD,
    BaziRuleSettings,
    CongEvaluation,
    DayunStep,
    GateResult,
    GejuResult,
    HuaqiEvaluation,
    IntegerSpan,
    IntRange,
    LiunianEntry,
    LocalDateTimeRange,
    Pillars,
    RealAgeSpan,
    StrongRoot,
    UndeterminedField,
    WeightItem,
    YMDRange,
)
from hbof.bazi.domain.pillars import (
    build_day_master,
    build_hidden_stems,
    build_pillars,
    build_void,
)
from hbof.bazi.domain.relations import build_natal_fuyin, build_natal_relations
from hbof.bazi.domain.settings import DEFAULT_BAZI_SETTINGS
from hbof.bazi.domain.shensha import build_shensha
from hbof.bazi.domain.structure import (
    build_day_master_roots,
    build_five_element_distribution,
    build_ten_god_counts,
)
from hbof.bazi.domain.undetermined import (
    DeterminablePillars,
    determinable_pillars,
    partial_basis,
    undetermined_fields,
)
from hbof.calendar import (
    BirthMomentInput,
    CalendarResult,
    CalendarService,
    DataQualityGrade,
    GanZhi,
    GregorianDateParts,
    Limitation,
    LimitationCode,
    LunarDateParts,
    ShichenTime,
    UnknownTime,
)
from tests.reference.test_bazi_exhaustive import audit_partial_charts

Y, M, DAY, H = (
    PillarPosition.YEAR,
    PillarPosition.MONTH,
    PillarPosition.DAY,
    PillarPosition.HOUR,
)
P, F, U, N = (
    GateState.PASSED,
    GateState.FAIL,
    GateState.UNDETERMINABLE,
    GateState.NOT_CHECKED,
)
WOOD, FIRE, EARTH, METAL, WATER = range(5)
HOUR_R = UndeterminedReason.HOUR_PILLAR_UNDETERMINED
DAY_R = UndeterminedReason.DAY_PILLAR_UNDETERMINED
YEAR_R = UndeterminedReason.YEAR_PILLAR_UNDETERMINED
HOUR_UNKNOWN = LimitationCode.HOUR_UNKNOWN
DATE_AMBIGUOUS = LimitationCode.DATE_AMBIGUOUS_UNDER_DST

SETTINGS: Final = DEFAULT_BAZI_SETTINGS
ROUND19_CODES: Final = frozenset(
    {
        ShenshaCode.FUXING_GUIREN,
        ShenshaCode.DEXIU_GUIREN,
        ShenshaCode.FEIREN,
        ShenshaCode.TAIJI_GUIREN,
        ShenshaCode.LIUJIA_KONGWANG,
        ShenshaCode.HONGYAN_SHA,
        ShenshaCode.TIANGUAN_GUIREN,
        ShenshaCode.BAZHUAN_RI,
        ShenshaCode.GOUJIAO_SHA,
        ShenshaCode.LIUE,
    }
)
EXTENDED: Final = dataclasses.replace(
    DEFAULT_BAZI_SETTINGS, shensha_set=ShenshaSet.EXTENDED
)
CALENDAR_DEFAULTS: Final = {
    "year_boundary": "lichun",
    "late_zi_day": "advance",
    "late_zi_hour_stem_basis": "follow_day_pillar",
    "true_solar_time": "off",
    "lunar_table_basis": "utc_plus_8",
}

_STEMS = "甲乙丙丁戊己庚辛壬癸"
_BRANCHES = "子丑寅卯辰巳午未申酉戌亥"


def gz(text: str) -> GanZhi:
    stem, branch = _STEMS.index(text[0]), _BRANCHES.index(text[1])
    return GanZhi(stem, branch, (6 * stem - 5 * branch) % 60)


def basis_of(
    text: str, upstream: Mapping[PillarPosition, LimitationCode | None]
) -> DeterminablePillars:
    """「年 月 日 時」，以 `_` 表示不可判定柱。"""
    year, month, day, hour = (
        None if part == "_" else gz(part) for part in text.split()
    )
    assert month is not None
    return DeterminablePillars(
        year=year, month=month, day=day, hour=hour, upstream_codes=upstream
    )


def pillars_of(
    basis: DeterminablePillars, settings: BaziRuleSettings = SETTINGS
) -> Pillars:
    return build_pillars(
        year=basis.year,
        month=basis.month,
        day=basis.day,
        hour=basis.hour,
        settings=settings,
    )


def geju_of(basis: DeterminablePillars) -> GejuResult | None:
    return build_geju(pillars_of(basis), settings=SETTINGS)


def cong_rows(basis: DeterminablePillars) -> tuple[CongEvaluation, ...]:
    geju = geju_of(basis)
    assert geju is not None
    return geju.cong_evaluations


def huaqi_rows(basis: DeterminablePillars) -> tuple[HuaqiEvaluation, ...]:
    geju = geju_of(basis)
    assert geju is not None
    return geju.huaqi_evaluations


def cong_states(evaluation: CongEvaluation) -> tuple[GateState, ...]:
    g = evaluation.gates
    return tuple(x.state for x in (g.a, g.b, g.c, g.d, g.e, g.f, g.g))


def huaqi_states(evaluation: HuaqiEvaluation) -> tuple[GateState, ...]:
    g = evaluation.gates
    return tuple(x.state for x in (g.g1, g.g2, g.g3, g.g4, g.g5a, g.g5b, g.g6, g.g7))


def fields_of(basis: DeterminablePillars) -> list[UndeterminedField]:
    return list(
        undetermined_fields(basis, pillars=pillars_of(basis), geju=geju_of(basis))
    )


def uf(
    path: str, reason: UndeterminedReason, upstream: LimitationCode | None
) -> UndeterminedField:
    return UndeterminedField(path, reason, upstream)


def raw_block(weight: str) -> GateResult:
    """(d) 因原始印比透根 ≥ 0.5 而未通過。"""
    return GateResult(
        F, {"max_root_weight": D(weight), "threshold": D("0.5"), "source": "raw"}, ()
    )


def _resolve(
    service: CalendarService,
    when: date,
    time: ShichenTime | UnknownTime,
    timezone: str = "Asia/Taipei",
    **settings: str,
) -> CalendarResult:
    return service.resolve_birth_moment(
        BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(when.year, when.month, when.day),
            time=time,
            timezone=timezone,
            settings={**CALENDAR_DEFAULTS, **settings},
        )
    )


# 阿哲（US5 #1）：1996-06-18、時辰不詳、Asia/Taipei。
AZHE: Final = basis_of("丙子 甲午 丙戌 _", {H: HOUR_UNKNOWN})


# --- 可判定柱集合與上游代碼（001 結果 → 八字層） -----------------------------------


def test_grade_c_hour_unknown_azhe(calendar_service: CalendarService) -> None:
    """US5 #1：等級 C 只排三柱，時柱不可判定，上游 `HOUR_UNKNOWN`。"""
    result = _resolve(calendar_service, date(1996, 6, 18), UnknownTime())
    assert result.data_quality_grade is DataQualityGrade.C
    basis = determinable_pillars(result)
    assert (basis.year, basis.month, basis.day, basis.hour) == (
        gz("丙子"),
        gz("甲午"),
        gz("丙戌"),
        None,
    )
    assert basis.positions == (Y, M, DAY)
    assert basis.undetermined_positions == (H,)
    # 001 同時列出 LATE_ZI_ADVANCE_POSSIBLE（affected_fields 含 day_pillar），但日柱
    # 已判定，所以不產生日柱的上游代碼。
    assert dict(basis.upstream_codes) == {H: HOUR_UNKNOWN}
    assert partial_basis(basis) == (PartialBasis.WITHOUT_HOUR_PILLAR,)


def test_grade_d_lunar_hour_unknown(calendar_service: CalendarService) -> None:
    """等級 D：農曆 1996 年五月初三（即公曆 1996-06-18）時辰不詳，三柱同阿哲。"""
    result = calendar_service.resolve_birth_moment(
        BirthMomentInput(
            calendar="lunar",
            lunar_date=LunarDateParts(1996, 5, False, 3),
            time=UnknownTime(),
            timezone="Asia/Taipei",
            settings=dict(CALENDAR_DEFAULTS),
        )
    )
    assert result.data_quality_grade is DataQualityGrade.D
    basis = determinable_pillars(result)
    assert basis == AZHE
    assert partial_basis(basis) == (PartialBasis.WITHOUT_HOUR_PILLAR,)


def test_grade_b_hour_ambiguous_under_dst(calendar_service: CalendarService) -> None:
    """等級 B 辰時，1979 台灣夏令時間：標準時窗口跨兩個時辰 → 時柱不可判定。"""
    result = _resolve(calendar_service, date(1979, 8, 15), ShichenTime(branch=4))
    assert result.data_quality_grade is DataQualityGrade.B
    basis = determinable_pillars(result)
    # 1979 為己未年；立秋後、白露前為申月，甲己之年丙作首 → 壬申。
    assert (basis.year, basis.month) == (gz("己未"), gz("壬申"))
    assert basis.day is not None
    assert basis.hour is None
    assert dict(basis.upstream_codes) == {H: LimitationCode.HOUR_AMBIGUOUS_UNDER_DST}
    assert partial_basis(basis) == (PartialBasis.WITHOUT_HOUR_PILLAR,)


def test_date_ambiguous_under_dst(calendar_service: CalendarService) -> None:
    """US5 #3：夏令時間整日窗口、晚子時不進日 → 日柱不可判定，不並列日柱候選。"""
    result = _resolve(
        calendar_service, date(1979, 8, 15), UnknownTime(), late_zi_day="no_advance"
    )
    assert result.candidates == ()
    basis = determinable_pillars(result)
    assert (basis.year, basis.month, basis.day, basis.hour) == (
        gz("己未"),
        gz("壬申"),
        None,
        None,
    )
    assert basis.positions == (Y, M)
    assert basis.undetermined_positions == (DAY, H)
    assert dict(basis.upstream_codes) == {DAY: DATE_AMBIGUOUS, H: HOUR_UNKNOWN}
    assert partial_basis(basis) == (
        PartialBasis.WITHOUT_HOUR_PILLAR,
        PartialBasis.WITHOUT_DAY_MASTER,
    )


def test_late_zi_reminder_is_not_the_cause_of_a_null_day(
    calendar_service: CalendarService,
) -> None:
    """data-model §2.25：`LATE_ZI_ADVANCE_POSSIBLE` 只作提醒，不是日柱不可判定的原因。

    1988-10-29 `America/St_Johns` 時辰不詳：當地採雙重夏令時間（UTC−1:30，標準時
    UTC−3:30），整日鐘面對應標準時前一日 22:00 至當日 21:59。23 時整段依 `advance` 進到
    29 日，但 22 時整段仍屬 28 日，所以日柱跨兩日；001 先列晚子時提醒、後列日期不唯一，
    兩者的 `affected_fields` 都含 `day_pillar`。
    """
    result = _resolve(
        calendar_service, date(1988, 10, 29), UnknownTime(), "America/St_Johns"
    )
    assert [
        limitation.code
        for limitation in result.limitations
        if "day_pillar" in limitation.affected_fields
    ] == [LimitationCode.LATE_ZI_ADVANCE_POSSIBLE, DATE_AMBIGUOUS]
    basis = determinable_pillars(result)
    # 1988 為戊辰年；寒露後、立冬前為戌月，戊癸之年甲作首 → 壬戌。
    assert (basis.year, basis.month) == (gz("戊辰"), gz("壬戌"))
    assert basis.day is None and basis.hour is None
    assert dict(basis.upstream_codes) == {DAY: DATE_AMBIGUOUS, H: HOUR_UNKNOWN}
    assert uf("/pillars/day", DAY_R, DATE_AMBIGUOUS) in fields_of(basis)


def test_candidates_need_an_explicit_candidate(
    calendar_service: CalendarService,
) -> None:
    """US5 #2：窗口跨立春時不得自行選柱；每張候選以自己的年、月柱組成集合。"""
    result = _resolve(calendar_service, date(2024, 2, 4), UnknownTime())
    with pytest.raises(ValueError):
        determinable_pillars(result)
    before, after = result.candidates
    expected = {
        before.condition: (gz("癸卯"), gz("乙丑")),
        after.condition: (gz("甲辰"), gz("丙寅")),
    }
    for candidate in (before, after):
        basis = determinable_pillars(result, candidate)
        assert (basis.year, basis.month) == expected[candidate.condition]
        assert basis.day == result.day_pillar
        assert basis.hour is None
        assert dict(basis.upstream_codes) == {H: HOUR_UNKNOWN}


def test_resolved_transition_is_not_the_cause_within_a_candidate(
    calendar_service: CalendarService,
) -> None:
    """合成：候選自己的年柱為 null 時，跨節限制已由候選解決，取下一筆原因（§2.25）。"""
    result = _resolve(calendar_service, date(2024, 2, 4), UnknownTime())
    before, after = result.candidates
    unknown_year = dataclasses.replace(before, year_pillar=None)
    result = dataclasses.replace(
        result,
        candidates=(unknown_year, after),
        limitations=(
            *result.limitations,
            Limitation(code=DATE_AMBIGUOUS, affected_fields=("year_pillar",)),
        ),
    )
    assert [
        limitation.code
        for limitation in result.limitations
        if "year_pillar" in limitation.affected_fields
    ] == [LimitationCode.TRANSITION_WITHIN_WINDOW, DATE_AMBIGUOUS]
    basis = determinable_pillars(result, unknown_year)
    assert dict(basis.upstream_codes) == {Y: DATE_AMBIGUOUS, H: HOUR_UNKNOWN}

    # 沒有候選時跨節限制並未解決，依 001 的次序仍是第一筆原因。
    unresolved = dataclasses.replace(
        result, year_pillar=None, month_pillar=before.month_pillar, candidates=()
    )
    assert dict(determinable_pillars(unresolved).upstream_codes) == {
        Y: LimitationCode.TRANSITION_WITHIN_WINDOW,
        H: HOUR_UNKNOWN,
    }


def test_year_pillar_null_synthetic(calendar_service: CalendarService) -> None:
    """合成：上游 `year_pillar = null`（無候選可分）→ 部分判定基礎含年柱（§1.16）。"""
    azhe = _resolve(calendar_service, date(1996, 6, 18), UnknownTime())
    result = dataclasses.replace(
        azhe,
        year_pillar=None,
        limitations=(
            *azhe.limitations,
            Limitation(code=DATE_AMBIGUOUS, affected_fields=("year_pillar",)),
        ),
    )
    basis = determinable_pillars(result)
    assert basis.year is None
    assert basis.undetermined_positions == (Y, H)
    assert dict(basis.upstream_codes) == {Y: DATE_AMBIGUOUS, H: HOUR_UNKNOWN}
    assert partial_basis(basis) == (
        PartialBasis.WITHOUT_HOUR_PILLAR,
        PartialBasis.WITHOUT_YEAR_PILLAR,
    )


def test_year_pillar_null_from_001(calendar_service: CalendarService) -> None:
    """真實 001 輸入：年、日、時三柱都不可判定而沒有候選；次序為時柱、日主、年柱。

    2024-02-10 `Australia/Sydney`（甲辰年正月初一）、農曆年界、`no_advance`、時辰不詳：
    夏令時間使整日鐘面對應標準時 9 日 23:00 至 10 日 22:59，跨農曆新年，年柱與日柱都不
    唯一。立春（2 月 4 日）後為寅月，甲己之年丙作首 → 丙寅，月柱可判定。
    """
    result = _resolve(
        calendar_service,
        date(2024, 2, 10),
        UnknownTime(),
        "Australia/Sydney",
        year_boundary="lunar_new_year",
        late_zi_day="no_advance",
    )
    assert result.candidates == ()
    basis = determinable_pillars(result)
    assert (basis.year, basis.month, basis.day, basis.hour) == (
        None,
        gz("丙寅"),
        None,
        None,
    )
    assert dict(basis.upstream_codes) == {
        Y: DATE_AMBIGUOUS,
        DAY: DATE_AMBIGUOUS,
        H: HOUR_UNKNOWN,
    }
    assert partial_basis(basis) == (
        PartialBasis.WITHOUT_HOUR_PILLAR,
        PartialBasis.WITHOUT_DAY_MASTER,
        PartialBasis.WITHOUT_YEAR_PILLAR,
    )


def test_month_pillar_null_without_candidates_fails_loud(
    calendar_service: CalendarService,
) -> None:
    azhe = _resolve(calendar_service, date(1996, 6, 18), UnknownTime())
    with pytest.raises(ValueError):
        determinable_pillars(dataclasses.replace(azhe, month_pillar=None))


def test_complete_chart_has_no_partial_basis() -> None:
    basis = basis_of("庚午 辛巳 庚辰 辛巳", {})
    assert basis.positions == (Y, M, DAY, H)
    assert basis.undetermined_positions == ()
    assert partial_basis(basis) == ()
    assert fields_of(basis) == []


# --- 時柱不可判定：整盤結構只以三柱計算（FR-037；US5 #1） ----------------------------


def test_azhe_structure_uses_three_pillars() -> None:
    pillars = pillars_of(AZHE, EXTENDED)
    assert pillars.hour is None
    assert pillars.year is not None and pillars.month is not None
    assert pillars.day is not None
    # T288（US5 #1）：三柱各自的自坐與柱空亡（丙子胎/申酉、甲午死/辰巳、丙戌墓/午未）。
    assert (
        pillars.year.own_growth_stage,
        pillars.month.own_growth_stage,
        pillars.day.own_growth_stage,
    ) == (GrowthStage.TAI, GrowthStage.SI, GrowthStage.MU)
    assert (
        pillars.year.pillar_void.void_branches,
        pillars.month.pillar_void.void_branches,
        pillars.day.pillar_void.void_branches,
    ) == ((8, 9), (4, 5), (6, 7))
    three = (Y, M, DAY)
    roots = build_day_master_roots(pillars)
    counts = build_ten_god_counts(pillars)
    assert roots is not None and roots.basis_positions == three
    assert counts is not None and counts.basis_positions == three
    assert build_five_element_distribution(pillars).basis_positions == three

    # 空亡：丙戌屬甲申旬（空午未），只列可判定的月柱午；丙子屬甲戌旬（空申酉）。
    void = build_void(year=AZHE.year, month=AZHE.month, day=AZHE.day, hour=None)
    assert void.day_xun is not None and void.year_xun is not None
    assert (void.day_xun.void_branches, void.day_xun.hit_positions) == ((6, 7), (M,))
    assert (void.year_xun.void_branches, void.year_xun.hit_positions) == ((8, 9), ())

    relations = build_natal_relations(
        year=AZHE.year, month=AZHE.month, day=AZHE.day, hour=None, settings=SETTINGS
    )
    assert relations.basis_positions == three
    assert all(m.position is not H for r in relations.items for m in r.members)
    fuyin = build_natal_fuyin(year=AZHE.year, month=AZHE.month, day=AZHE.day, hour=None)
    assert all(H not in mark.positions for mark in fuyin)


def test_azhe_extended_shensha_hour_targets_undetermined() -> None:
    """Edge Cases「擴充神煞與部分命盤」：時柱上標不可判定，其他柱照常查。"""
    shensha = build_shensha(
        year=AZHE.year, month=AZHE.month, day=AZHE.day, hour=None, settings=EXTENDED
    )
    assert shensha.basis_positions == (Y, M, DAY)
    assert shensha.undetermined_positions == (H,)
    assert all(hit.position is not H for hit in shensha.hits)
    # 正向對照（素材 §11.4）：弔客為年支後二辰，子年見戌 → 日柱戌照常命中。
    diaoke = [hit for hit in shensha.hits if hit.code is ShenshaCode.DIAOKE]
    assert [(hit.position, hit.basis) for hit in diaoke] == [
        (DAY, ShenshaBasis.YEAR_BRANCH)
    ]
    # T288（US5 #1）：第十九輪新增十項中只有四項成立（福星年日同見年柱子、德秀年月雙丙、
    # 飛刃日干丙見年柱子、六甲空亡日柱丙戌旬空午見月柱午）。
    r19_hits = {
        (hit.code, hit.position, hit.year_day_both)
        for hit in shensha.hits
        if hit.code in ROUND19_CODES
    }
    assert r19_hits == {
        (ShenshaCode.FUXING_GUIREN, Y, True),
        (ShenshaCode.DEXIU_GUIREN, Y, False),
        (ShenshaCode.DEXIU_GUIREN, DAY, False),
        (ShenshaCode.FEIREN, Y, False),
        (ShenshaCode.LIUJIA_KONGWANG, M, False),
    }


def test_azhe_month_order_geju_and_cong_gates() -> None:
    """US5 #1：月刃格照常給出；依賴時柱的從格閘門標不可判定。

    E（FR-027）：丙丙 2.0＋午丁 1.0＋戌丁 0.3 → 火 3.3；午己 0.5＋戌戊 1.0 → 土 1.5；
    子癸 1.2 → 水 1.2；戌辛 0.5 → 金 0.5。異黨依 E：土 1.5、水 1.2、金 0.5；首二差 0.3
    < 0.5 並列（土、水），月支午屬火不在集合內 → 未定主從，兩行各自判定。
    F：年、日支的同我（火）與生我（木）藏干 → 戌丁 0.3。
    原始印比透根：年干丙（火）的根 午丁 1.0＋戌丁 0.3＝1.3 ≥ 0.5；丙、甲不相合，沒有
    合化可以移走它 → (d) 未通過。
    """
    geju = geju_of(AZHE)
    assert geju is not None
    assert geju.month_order.names == (GejuName.YUEREN_GE,)
    earth, water = geju.cong_evaluations
    assert (earth.cong_type, earth.followed_element) == (CongType.CONG_SHISHANG, EARTH)
    assert (water.cong_type, water.followed_element) == (CongType.CONG_GUANSHA, WATER)
    assert earth.main_status is MainStatus.UNDETERMINED_MAIN
    # (a) 年日支無本氣根、祿刃根，但時支不明 → U；(b) 午本氣丁火生土（相）→ P。
    assert cong_states(earth) == (U, P, U, F, U, U, U)
    assert earth.label is CongLabel.FALSE_CONG_CANDIDATE
    # (b) 水：午本氣火不旺不相；申子辰缺申、辰，亥子丑缺亥、丑，都缺兩支，補一柱也不成
    # 局 → F，不入從。(c) 不成局但時干仍可能透水 → U。
    assert cong_states(water) == (U, F, U, F, U, U, U)
    assert dict(water.gates.b.values) == {
        "month_benqi_element": FIRE,
        "is_wang": False,
        "is_xiang": False,
        "complete_ju": False,
    }
    assert water.label is CongLabel.NOT_CONG
    for row in (earth, water):
        assert row.is_partial is True
        assert row.label_ceiling_applied is False  # (d) 已判定未通過
        assert row.is_yin_stem_following_trend is False  # 丙為陽干
        assert row.evidence_values.f.value == D("0.3")
        assert row.evidence_values.f.items == (
            WeightItem(DAY, 3, QiPosition.YUQI, D("0.3")),
        )
        assert dict(row.gates.d.values) == {
            "max_root_weight": D("1.3"),
            "threshold": D("0.5"),
            "source": "raw",
        }
        for gate in (row.gates.a, row.gates.c, row.gates.e, row.gates.f, row.gates.g):
            assert gate == GateResult(U, {}, ())
    # 丙與辛五合；已知年、月干丙、甲都不合，時干不明時不產生化氣判定。
    assert geju.huaqi_evaluations == ()


def test_azhe_undetermined_fields() -> None:
    """時支可能落空亡、時干可能另成化氣，所以三份清單都列入，空的也列（§0.2）。"""
    gates_0 = [f"/geju/cong_evaluations/0/gates/{g}" for g in "acefg"]
    gates_1 = [f"/geju/cong_evaluations/1/gates/{g}" for g in "acefg"]
    assert fields_of(AZHE) == [
        uf(path, HOUR_R, HOUR_UNKNOWN)
        for path in (
            "/pillars/hour",
            "/void/day_xun/hit_positions",
            "/void/year_xun/hit_positions",
            *gates_0,
            *gates_1,
            "/geju/huaqi_evaluations",
        )
    ]


# --- 從格與化氣閘門的四態與標籤上限（FR-027 最後一點；data-model §2.18、§2.20） ----


CEILING: Final = basis_of("戊申 庚申 乙酉 _", {H: HOUR_UNKNOWN})


def test_cong_label_ceiling_applied() -> None:
    """無已判定未通過的閘門、有不可判定閘門 → 假從候選且 `label_ceiling_applied`。

    乙木日主。E：庚 1.0＋申庚 1.0×2＋酉辛 1.2 → 金 4.2；戊 1.0＋申戊 0.3×2 → 土 1.6；
    火 0 → 單一所從金（從官殺）。F：年、日支水木藏干 → 申壬 0.5。
    (a) 申、酉無木本氣根，乙祿在卯 → 時支不明 U；(b) 申本氣庚金（旺）P；(c) 庚透 P；
    (d) 已知透干戊、庚皆非印比 → 時干不明 U；(e) 4.2 ≥ 3.0 P；(f) 占比依賴時柱 U；
    (g) F 0.5、陰干從勢依時柱不明 → U。
    """
    (row,) = cong_rows(CEILING)
    assert (row.cong_type, row.followed_element) == (CongType.CONG_GUANSHA, METAL)
    assert row.main_status is MainStatus.SINGLE
    assert cong_states(row) == (U, P, P, U, P, U, U)
    assert row.label is CongLabel.FALSE_CONG_CANDIDATE
    assert row.is_partial is True
    assert row.label_ceiling_applied is True
    # 陰干從勢需「所從成局且透干」；申酉戌只缺戌，由時支決定 → null。
    assert row.is_yin_stem_following_trend is None
    assert dict(row.gates.b.values) == {
        "month_benqi_element": METAL,
        "is_wang": True,
        "is_xiang": False,
        "complete_ju": False,
    }
    assert dict(row.gates.c.values) == {"transparent_count": 1, "complete_ju": False}
    assert dict(row.gates.e.values) == {"e": D("4.2"), "threshold": D("3.0")}
    for gate in (row.gates.a, row.gates.d, row.gates.f, row.gates.g):
        assert gate == GateResult(U, {}, ())


def test_huaqi_label_ceiling_applied() -> None:
    """乙庚化金，合干為月干。

    (1) 月干 P；(2) 申月 P；(3) 年干戊土生金 P；(4) 申庚 1.0×2＋酉辛 1.2＝3.2 P；
    (5a) 年、日支無木、無卯 → 時支不明 U；(5b) 金 E 4.2 P；(6) 已知年干戊不剋金 → 時干
    不明 U；(7) 月干與乙合，時干是否也合不明（爭合）→ U。
    """
    (row,) = huaqi_rows(CEILING)
    assert (row.partner.stem, row.partner.position, row.hua_element) == (6, M, METAL)
    assert huaqi_states(row) == (P, P, P, P, U, P, U, U)
    assert row.label is HuaqiLabel.FALSE_HUA
    assert row.is_partial is True
    assert row.label_ceiling_applied is True
    assert row.gates.g5a == GateResult(U, {}, ())
    assert row.gates.g6 == GateResult(U, {}, ())
    # 第 (7) 條兩個子項恆為未檢驗（data-model §2.20），不因不可判定而省略。
    assert row.gates.g7.state is U
    assert dict(row.gates.g7.values) == {
        "7_root_not_disturbed": "not_checked",
        "7_counterpart_root": "not_checked",
    }
    assert row.gates.g7.note_codes == ("7_root_not_disturbed", "7_counterpart_root")


def test_ceiling_undetermined_fields() -> None:
    cong = [f"/geju/cong_evaluations/0/gates/{g}" for g in "adfg"]
    huaqi = [f"/geju/huaqi_evaluations/0/gates/{g}" for g in ("5a", "6", "7")]
    assert fields_of(CEILING) == [
        uf(path, HOUR_R, HOUR_UNKNOWN)
        for path in (
            "/pillars/hour",
            "/void/day_xun/hit_positions",
            "/void/year_xun/hit_positions",
            *cong,
            "/geju/cong_evaluations/0/is_yin_stem_following_trend",
            "/geju/huaqi_evaluations",
            *huaqi,
        )
    ]


def test_known_f_lower_bound_above_one_is_not_cong() -> None:
    """F 只增不減：已知年、日支 辰戊 1.0×2＝2.0 > 1.0 → 不入從（F > 1.0 已知下界）。

    庚金日主；火 E：丙 1.0＋午丁 1.0＝2.0，木 辰乙 0.5×2＝1.0 → 單一所從火。
    (b) 午本氣火（旺）P；(c) 丙透 P；(d) 戊土透、土根 辰戊 1.0×2＋午己 0.5＝2.5 F；
    (g) F 2.0 > 0.5（陽干）已判定 F。其餘閘門依時柱 U，但 F > 1.0 使標籤不入從、
    不套用上限。
    """
    (row,) = cong_rows(basis_of("戊辰 丙午 庚辰 _", {H: HOUR_UNKNOWN}))
    assert row.followed_element == FIRE
    assert cong_states(row) == (U, P, P, F, U, U, F)
    assert row.evidence_values.f.value == D("2.0")
    assert dict(row.gates.g.values) == {"f": D("2.0"), "threshold": D("0.5")}
    assert row.label is CongLabel.NOT_CONG
    assert row.is_partial is True
    assert row.label_ceiling_applied is False


def test_known_root_fails_gate_a() -> None:
    """(a) 已知年支申為庚的祿（本氣庚）→ 未通過，不入從，不套用上限。"""
    (row,) = cong_rows(basis_of("戊申 庚申 庚辰 _", {H: HOUR_UNKNOWN}))
    assert row.gates.a == GateResult(
        F, {"benqi_root_count": 1, "lu_ren_root_count": 1}, ()
    )
    assert row.label is CongLabel.NOT_CONG
    assert row.is_partial is True
    assert row.label_ceiling_applied is False


WU_THREE: Final = basis_of("壬寅 丁未 己卯 _", {H: HOUR_UNKNOWN})


def test_yinbi_validation_hour_dependent_conditions() -> None:
    """Edge Cases「印比合化驗證與部分命盤」：伍廷芳去掉時柱乙亥。

    丁壬合（年月緊貼）化木，丁為己土的印。
    (1) P；(2) 未月非寅卯，亥卯未、寅卯辰都缺一支 → U；(3)(6) 其餘天干只剩時干 → U；
    (4) 木根 寅甲 1.0＋未乙 0.3＋卯乙 1.2＝2.5 ≥ 1.5 → P；(5a) 丁的強根（火本氣、午祿）
    已知三支皆無 → U；(5b) 木 E 2.5 < 3.0、時柱可再加 → U；(7) 日干己≠年干壬 → P。
    配對等級依先後：(1)(7) 通過、(2) 不可判定 → 不可判定。不是合化成功，所以取原始
    印比透根：丁火根 寅丙 0.5＋未丁 0.5＝1.0 ≥ 0.5。化神木對己土是官殺，既非同我也非
    生我，合化一旦成功丁就不再是印（補上乙亥即如此，B1）→ (d) 不可判定，不判未通過。
    """
    (row,) = cong_rows(WU_THREE)
    (validation,) = row.evidence_values.yinbi_validations
    assert [(s.stem, s.position, s.is_yinbi) for s in validation.stems] == [
        (8, Y, False),
        (3, M, True),
    ]
    assert validation.hua_element == WOOD
    assert [(c.code, c.state) for c in validation.conditions] == [
        (YinbiCondition.C1, P),
        (YinbiCondition.C2, U),
        (YinbiCondition.C3, U),
        (YinbiCondition.C4, P),
        (YinbiCondition.C5A, U),
        (YinbiCondition.C5B, U),
        (YinbiCondition.C6, U),
        (YinbiCondition.C7, P),
    ]
    c4, c5b = validation.conditions[3], validation.conditions[5]
    assert (c4.value, c4.threshold) == (D("2.5"), D("1.5"))
    assert (c5b.value, c5b.threshold) == (None, D("3.0"))
    assert validation.yinbi_stem_strong_roots == ()
    assert validation.pairing_grade is PairingGrade.UNDETERMINABLE
    assert row.evidence_values.after_combination_yinbi_roots is None
    assert row.evidence_values.effective_yinbi_roots.source is YinbiRootSource.RAW
    assert row.evidence_values.raw_yinbi_roots[0].root_weight == D("1.0")
    assert row.gates.d == GateResult(U, {}, ())
    # (b) 未本氣土不旺不相，但亥卯未、寅卯辰各只缺一支 → U。
    assert row.gates.b == GateResult(U, {}, ())
    # F：寅丙 0.5＋寅戊 0.3＝0.8；陰干己、木局是否完整依時支 → 從勢不明，(g) U。
    assert row.evidence_values.f.value == D("0.8")
    assert row.is_yin_stem_following_trend is None
    assert row.gates.g == GateResult(U, {}, ())
    assert row.label is CongLabel.FALSE_CONG_CANDIDATE
    assert row.label_ceiling_applied is True  # 沒有任何閘門已判定未通過


def test_wu_three_undetermined_fields_order() -> None:
    validation = "/geju/cong_evaluations/0/evidence_values/yinbi_validations/0"
    paths = [
        *(f"{validation}/conditions/{k}" for k in (1, 2, 4, 5, 6)),
        f"{validation}/pairing_grade",
        *(f"/geju/cong_evaluations/0/gates/{g}" for g in "abcdefg"),
        "/geju/cong_evaluations/0/is_yin_stem_following_trend",
        "/geju/huaqi_evaluations",
    ]
    assert fields_of(WU_THREE) == [
        uf(path, HOUR_R, HOUR_UNKNOWN)
        for path in (
            "/pillars/hour",
            "/void/day_xun/hit_positions",
            "/void/year_xun/hit_positions",
            *paths,
        )
    ]


def test_known_strong_root_decides_pairing_grade() -> None:
    """壬寅 丁卯 己巳：卯月丁壬化木得令 (2) P；印比干丁在日支巳有火本氣強根 → (5a) F。

    配對等級依先後：(1)(7)(2) 通過、(5a) 未通過 → 合絆，雖缺時柱仍可決定。等級已確定
    不是合化成功，丁火根 寅丙 0.5＋巳丙 1.0＝1.5 移不走 → (d) 照判未通過。
    """
    (row,) = cong_rows(basis_of("壬寅 丁卯 己巳 _", {H: HOUR_UNKNOWN}))
    (validation,) = row.evidence_values.yinbi_validations
    assert [c.state for c in validation.conditions] == [P, P, U, P, F, U, U, P]
    assert validation.yinbi_stem_strong_roots == (
        StrongRoot(DAY, 5, StrongRootKind.BENQI),
    )
    assert validation.pairing_grade is PairingGrade.COMBINATION_BOUND
    assert row.gates.d == raw_block("1.5")


MOVABLE_ROOT: Final = basis_of("丁卯 壬寅 戊子 _", {H: HOUR_UNKNOWN})


def test_gate_d_waits_while_the_combination_may_still_succeed() -> None:
    """1987-02-08 台北、時辰不詳（丁卯 壬寅 戊子）：(d) 不得判未通過。

    戊土日主，年干丁是印（火）；丁壬合（年月緊貼）化木，木對戊是官殺，既非同我也非生我。
    丁火根 寅丙 0.5 ≥ 0.5。已知三柱：(1) P；(2) 寅月 P；(4) 木根 卯乙 1.2＋寅甲 1.0＝2.2
    → P；(5b) 木 E 2.2 < 3.0 → U；(5a) 巳午不在已知三支 → U；(3)(6) 等時干 → U；
    (7) 戊≠丁 → P。等級依先後停在 (5a) → 不可判定。

    補上乙卯時（戊日卯時）：(3) 乙屬木 P；(4) 2.2＋1.2＝3.4 P；(5a) 卯非丁的強根 P；
    (5b) 3.4＋乙 1.0＝4.4 P；(6) 沒有金 P → 合化成功。丁壬改以木計，時干乙也是官殺，沒有
    印比透 → (d) 通過。所以三柱時判未通過是錯的。
    """
    (row,) = cong_rows(MOVABLE_ROOT)
    assert (row.cong_type, row.followed_element) == (CongType.CONG_GUANSHA, WOOD)
    (validation,) = row.evidence_values.yinbi_validations
    assert validation.hua_element == WOOD
    assert [c.state for c in validation.conditions] == [P, P, U, P, U, U, U, P]
    assert validation.pairing_grade is PairingGrade.UNDETERMINABLE
    assert row.evidence_values.raw_yinbi_roots[0].root_weight == D("0.5")
    assert row.gates.d == GateResult(U, {}, ())
    # (b) 寅月木旺 P；其餘依時柱。沒有已判定未通過者 → 標籤壓到上限。
    assert cong_states(row) == (U, P, U, U, U, U, U)
    assert row.label is CongLabel.FALSE_CONG_CANDIDATE
    assert row.label_ceiling_applied is True

    (full,) = cong_rows(basis_of("丁卯 壬寅 戊子 乙卯", {}))
    assert full.gates.d == GateResult(
        P,
        {
            "max_root_weight": D("0"),
            "threshold": D("0.5"),
            "source": "after_combination",
        },
        (),
    )


@pytest.mark.parametrize(
    "text",
    [
        # 丙火日主：丁是劫財，化神木生我。丁火根 寅丙 0.5；合化成功則丁壬改計為印，
        # 木根 卯乙 1.2＋寅甲 1.0＝2.2 ≥ 0.5。
        "丁卯 壬寅 丙子 _",
        # 甲木日主：壬是印，化神木同我。壬水根 申壬 0.5；合化成功則丁壬改計為比劫，
        # 木根同上 2.2 ≥ 0.5。
        "丁卯 壬寅 甲申 _",
    ],
)
def test_gate_d_fails_when_the_transformed_stems_stay_yinbi(text: str) -> None:
    """化神為生我或同我：配對等級雖不可判定，合化成不成 (d) 都未通過 → 照判。"""
    (row,) = cong_rows(basis_of(text, {H: HOUR_UNKNOWN}))
    (validation,) = row.evidence_values.yinbi_validations
    assert validation.hua_element == WOOD
    # (5a) 印比干的強根（丁：巳午；壬：亥子）不在已知三支 → 等級停在 (5a)。
    assert validation.pairing_grade is PairingGrade.UNDETERMINABLE
    assert row.gates.d == raw_block("0.5")


# --- 不可能成局（data-model §2.18；2026-12-22 裁決） --------------------------------


def test_impossible_ju_settles_the_yin_trend_and_gate_g() -> None:
    """癸未 庚申 丁丑：金局不可能成 → 從勢為否，(g) 門檻確定為 0.5。

    丁火（陰）日主。E：庚 1.0＋申庚 1.0＋丑辛 0.3 → 金 2.3；未己 1.0＋丑己 1.0＋申戊 0.3
    → 土 2.3；癸 1.0＋申壬 0.5＋丑癸 0.5 → 水 2.0。土、金同分並列，月支申 → 主所從金。
    (b) 申本氣庚（旺）P；(c) 庚透 P。巳酉丑只有丑、申酉戌只有申，都缺兩支 → 不成局。
    F：年、日支的火木藏干 → 未丁 0.5＋未乙 0.3＝0.8 > 0.5 → (g) 未通過。
    """
    (row,) = cong_rows(basis_of("癸未 庚申 丁丑 _", {H: HOUR_UNKNOWN}))
    assert (row.main_status, row.followed_element) == (MainStatus.MAIN, METAL)
    assert row.is_yin_stem_following_trend is False
    assert cong_states(row) == (U, P, P, U, U, U, F)
    assert row.gates.g == GateResult(F, {"f": D("0.8"), "threshold": D("0.5")}, ())
    assert row.label is CongLabel.FALSE_CONG_CANDIDATE
    assert row.label_ceiling_applied is False


def test_impossible_ju_fails_yinbi_condition_2() -> None:
    """壬申 丁未 己酉：丁壬化木，未月不得令；亥卯未缺兩支、寅卯辰缺三支 → (2) 未通過。

    等級依先後 (1)(7) 通過、(2) 未通過 → 合而不化（不得令不成局），已確定不成功；丁火根
    未丁 0.5 ≥ 0.5 → (d) 照判未通過。
    """
    row = cong_rows(basis_of("壬申 丁未 己酉 _", {H: HOUR_UNKNOWN}))[0]
    (validation,) = row.evidence_values.yinbi_validations
    assert validation.hua_element == WOOD
    assert [c.state for c in validation.conditions] == [P, F, U, U, U, U, U, P]
    assert validation.pairing_grade is PairingGrade.COMBINED_NOT_TRANSFORMED_NO_SEASON
    assert row.gates.d == raw_block("0.5")


@pytest.mark.parametrize(
    ("text", "hua_element", "month_branch"),
    [
        # 甲己化土：申月不在辰戌丑未，土沒有三合、三會局。
        ("庚子 甲申 己卯 _", EARTH, 8),
        # 丁壬化木：申月不在寅卯，亥卯未、寅卯辰都缺三支。
        ("己丑 壬申 丁酉 _", WOOD, 8),
    ],
)
def test_impossible_ju_fails_huaqi_gate_2(
    text: str, hua_element: int, month_branch: int
) -> None:
    """化氣 (2) 未通過 → 合而不化，不套用上限。

    其餘：(1) 合干為月干 P；(3)(6) 已知年干（庚／己）不生不剋化神 → U；(4)(5b) 化神根與
    E 未達門檻 → U；(5a) 年、日支沒有日主五行的藏干，也不是祿刃 → U；(7) 時干不明 → U。
    """
    (row,) = huaqi_rows(basis_of(text, {H: HOUR_UNKNOWN}))
    assert (row.partner.position, row.hua_element) == (M, hua_element)
    assert huaqi_states(row) == (P, F, U, U, U, U, U, U)
    assert row.gates.g2 == GateResult(
        F,
        {"month_branch": month_branch, "in_hua_months": False, "formed_ju": False},
        (),
    )
    assert row.label is HuaqiLabel.COMBINED_NOT_TRANSFORMED
    assert row.is_partial is True
    assert row.label_ceiling_applied is False


@pytest.mark.parametrize(
    "text",
    [
        # 亥卯未只缺未、年干乙已透：補上丁未時即成局。
        "乙亥 壬午 丁卯 _",
        # 寅卯辰三支俱全，但辰月不得令、已知天干無木：補上甲辰或乙巳時才透出而成局。
        "丙寅 壬辰 丁卯 _",
    ],
)
def test_possible_ju_keeps_huaqi_gate_2_undeterminable(text: str) -> None:
    """丁壬化木，成局依素材 §10.3（三支俱全，且局五行得令或透干）→ 時柱仍可能補成。"""
    (row,) = huaqi_rows(basis_of(text, {H: HOUR_UNKNOWN}))
    assert (row.partner.position, row.hua_element) == (M, WOOD)
    assert row.gates.g2 == GateResult(U, {}, ())
    assert row.label is HuaqiLabel.FALSE_HUA
    assert row.label_ceiling_applied is True


@pytest.mark.parametrize(
    ("text", "state", "label"),
    [
        ("丁卯 辛亥 丁酉 _", F, CongLabel.NOT_CONG),
        ("_ 辛亥 丁酉 _", U, CongLabel.FALSE_CONG_CANDIDATE),
    ],
)
def test_each_missing_pillar_supplies_one_branch(
    text: str, state: GateState, label: CongLabel
) -> None:
    """巳酉丑、申酉戌都只有酉、各缺兩支：缺一柱補不齊，缺兩柱仍可能成局。

    丁火日主從金（E：辛 1.0＋酉辛 1.2＝2.2，水 1.0）；亥本氣壬水，金不旺不相，(b) 只能
    靠成局。
    """
    (row,) = cong_rows(basis_of(text, {}))
    assert row.followed_element == METAL
    assert row.gates.b.state is state
    assert row.label is label


# --- 不變式：已判定者補上時柱後不得改變（FR-027、FR-037） ----------------------------


def test_decided_facts_survive_any_possible_hour() -> None:
    """每 59 種三柱抽一種（共 733 種），各補上 13 種可能的時柱，與完整四柱逐項比對。

    比對範圍：已判定的閘門、從勢旗標、印比合化條件與配對等級，以及「不入從」「合而不化」。
    43,200 種的完整版為 `test_bazi_exhaustive.py`（`-m exhaustive`）。
    """
    total, _, changes = audit_partial_charts(step=59)
    assert total == 733
    assert changes == []


# --- 日柱不可判定（FR-038；US5 #3；SPEC-001） ---------------------------------------


DATE_AMB: Final = basis_of("己未 壬申 _ _", {DAY: DATE_AMBIGUOUS, H: HOUR_UNKNOWN})


def _placeholder_spans() -> tuple[RealAgeSpan, IntegerSpan, LocalDateTimeRange]:
    """大運步的時間欄位只是結構佔位；其值屬 T137／T142，本檔不檢驗。"""
    ymd = YMDRange(YMD(0, 0, 0), YMD(0, 0, 0), True)
    span = IntegerSpan(IntRange(0, 0, True), IntRange(0, 0, True))
    when = datetime.fromisoformat("2000-01-01T00:00:00")
    return RealAgeSpan(ymd, ymd), span, LocalDateTimeRange(when, when, True)


def _step(step: int, text: str, day_stem: int | None) -> DayunStep:
    ganzhi = gz(text)
    age, span, when = _placeholder_spans()
    hidden = build_hidden_stems(ganzhi.branch, day_stem, settings=SETTINGS)
    return DayunStep(
        step=step,
        ganzhi=ganzhi,
        stem_ten_god=None if day_stem is None else hidden[0].ten_god,
        hidden_stems=hidden,
        real_age=age,
        virtual_age_range=span,
        year_range=span,
        jiaoyun=when,
        events=(),
    )


def _entry(year: int, text: str, day_stem: int | None) -> LiunianEntry:
    ganzhi = gz(text)
    hidden = build_hidden_stems(ganzhi.branch, day_stem, settings=SETTINGS)
    return LiunianEntry(
        year=year,
        ganzhi=ganzhi,
        stem_ten_god=None if day_stem is None else hidden[0].ten_god,
        hidden_stem_ten_gods=hidden,
        virtual_age=year - 1979 + 1,
        is_change_year=False,
        segments=(),
        natal_events=(),
    )


def test_day_undetermined_nulls_day_master_dependents() -> None:
    """依賴日主者為 null；不依賴日主者（納音、年柱旬空、地支關係）照常回傳。"""
    pillars = pillars_of(DATE_AMB, EXTENDED)
    assert pillars.day is None and pillars.hour is None
    for pillar in (pillars.year, pillars.month):
        assert pillar is not None
        assert pillar.stem_ten_god is None
        assert all(h.ten_god is None for h in pillar.hidden_stems)
        assert pillar.growth_stage is None
        assert pillar.growth_stage_evidence is None
        assert pillar.in_void.day_xun is None
        # 己未屬甲寅旬（空子丑）：未、申皆不空。
        assert pillar.in_void.year_xun is False
        assert pillar.nayin is not None
    # T288（US5 #3）：日柱不可判定時，已知柱的自坐與柱空亡照常回傳。
    assert pillars.year is not None and pillars.month is not None
    assert pillars.year.own_growth_stage is GrowthStage.GUANDAI  # 己在未（火土同宮）
    assert pillars.year.pillar_void.xun_head_index == 50  # 甲寅旬
    assert pillars.year.pillar_void.void_branches == (0, 1)  # 子丑
    assert pillars.month.own_growth_stage is GrowthStage.CHANGSHENG  # 壬在申
    assert pillars.month.pillar_void.xun_head_index == 0  # 甲子旬
    assert pillars.month.pillar_void.void_branches == (10, 11)  # 戌亥
    assert build_day_master_roots(pillars) is None
    assert build_ten_god_counts(pillars) is None
    assert build_five_element_distribution(pillars).basis_positions == (Y, M)
    void = build_void(year=DATE_AMB.year, month=DATE_AMB.month, day=None, hour=None)
    assert void.day_xun is None
    assert void.year_xun is not None
    relations = build_natal_relations(
        year=DATE_AMB.year, month=DATE_AMB.month, day=None, hour=None, settings=SETTINGS
    )
    assert relations.basis_positions == (Y, M)
    shensha = build_shensha(
        year=DATE_AMB.year, month=DATE_AMB.month, day=None, hour=None, settings=EXTENDED
    )
    assert shensha.undetermined_positions == (DAY, H)
    day_bases = {
        ShenshaBasis.DAY_STEM,
        ShenshaBasis.DAY_BRANCH,
        ShenshaBasis.DAY_PILLAR,
    }
    assert all(hit.basis not in day_bases for hit in shensha.hits)
    # T288：日柱不可判定時，福星／太極／天官只以年干己查（己見未→命中年柱），
    # 六甲空亡與飛刃不輸出。
    round_19 = [
        (hit.code, hit.position, hit.basis, hit.source_groups, hit.year_day_both)
        for hit in shensha.hits
        if hit.code in ROUND19_CODES
    ]
    assert round_19 == [
        (
            ShenshaCode.FUXING_GUIREN,
            Y,
            ShenshaBasis.YEAR_STEM,
            (SourceGroup.YEAR_STEM_GROUP,),
            False,
        ),
        # 申月德秀查壬癸戊己丙辛甲：年干己、月干壬，與日主無關。
        (ShenshaCode.DEXIU_GUIREN, Y, ShenshaBasis.MONTH_BRANCH, (), False),
        (ShenshaCode.DEXIU_GUIREN, M, ShenshaBasis.MONTH_BRANCH, (), False),
        (
            ShenshaCode.TAIJI_GUIREN,
            Y,
            ShenshaBasis.YEAR_STEM,
            (SourceGroup.YEAR_STEM_GROUP,),
            False,
        ),
    ]
    # 格局名稱與從格、化氣候選整組依賴日主（FR-038）。
    assert geju_of(DATE_AMB) is None


def test_day_undetermined_fields_cover_dayun_and_liunian_ten_gods() -> None:
    """US5 #3：大運每步、流年每年的 `stem_ten_god` 與藏干 `ten_god` 各列一筆。"""
    steps = (_step(1, "癸酉", None), _step(2, "甲戌", None))
    years = (_entry(1979, "己未", None), _entry(1980, "庚申", None))
    fields = undetermined_fields(
        DATE_AMB,
        pillars=pillars_of(DATE_AMB),
        geju=geju_of(DATE_AMB),
        dayun_steps=steps,
        liunian=years,
    )

    def pillar_paths(position: str) -> list[str]:
        # 未、申各三個藏干（素材 §4.1）。
        return [
            f"/pillars/{position}/stem_ten_god",
            *(f"/pillars/{position}/hidden_stems/{k}/ten_god" for k in range(3)),
            f"/pillars/{position}/growth_stage",
            f"/pillars/{position}/growth_stage_evidence",
            f"/pillars/{position}/in_void/day_xun",
        ]

    def day(path: str) -> UndeterminedField:
        return uf(path, DAY_R, DATE_AMBIGUOUS)

    assert list(fields) == [
        *(day(p) for p in pillar_paths("year")),
        *(day(p) for p in pillar_paths("month")),
        day("/pillars/day"),
        uf("/pillars/hour", HOUR_R, HOUR_UNKNOWN),
        day("/day_master"),
        day("/day_master_roots"),
        day("/ten_god_counts"),
        day("/void/day_xun"),
        # 年柱旬空可判定，但日支、時支是否落空不明；原因取時柱、日柱、年柱中的第一個。
        uf("/void/year_xun/hit_positions", HOUR_R, HOUR_UNKNOWN),
        day("/geju"),
        # 酉一個藏干、戌三個藏干。
        day("/dayun/steps/0/stem_ten_god"),
        day("/dayun/steps/0/hidden_stems/0/ten_god"),
        day("/dayun/steps/1/stem_ten_god"),
        *(day(f"/dayun/steps/1/hidden_stems/{k}/ten_god") for k in range(3)),
        day("/liunian/0/stem_ten_god"),
        *(day(f"/liunian/0/hidden_stem_ten_gods/{k}/ten_god") for k in range(3)),
        day("/liunian/1/stem_ten_god"),
        *(day(f"/liunian/1/hidden_stem_ten_gods/{k}/ten_god") for k in range(3)),
    ]


def test_known_day_lists_no_ten_god_pointers() -> None:
    steps = (_step(1, "乙未", 2),)
    years = (_entry(1996, "丙子", 2),)
    fields = undetermined_fields(
        AZHE,
        pillars=pillars_of(AZHE),
        geju=geju_of(AZHE),
        dayun_steps=steps,
        liunian=years,
    )
    assert all(not f.path.startswith(("/dayun", "/liunian")) for f in fields)


def test_fabricated_ten_god_fails_loud() -> None:
    """日柱不可判定卻帶十神 → 拋錯，不得把補造值列成「不可判定」。"""
    with pytest.raises(ValueError):
        undetermined_fields(
            DATE_AMB,
            pillars=pillars_of(DATE_AMB),
            geju=None,
            dayun_steps=(_step(1, "癸酉", 2),),
        )


def test_undeterminable_gate_on_a_complete_chart_fails_loud() -> None:
    """四柱齊全卻帶不可判定的閘門 → 拋錯，不得當成缺柱列出。"""
    full = basis_of("丙子 甲午 丙戌 己亥", {})
    with pytest.raises(ValueError):
        undetermined_fields(full, pillars=pillars_of(full), geju=geju_of(AZHE))


def test_inconsistent_pillars_fail_loud() -> None:
    with pytest.raises(ValueError):
        undetermined_fields(DATE_AMB, pillars=pillars_of(AZHE), geju=geju_of(AZHE))


# --- 年柱不可判定（SPEC-001） ------------------------------------------------------


YEAR_NULL: Final = basis_of("_ 甲午 丙戌 己亥", {Y: DATE_AMBIGUOUS})


def test_year_undetermined_nulls_year_xun() -> None:
    pillars = pillars_of(YEAR_NULL)
    assert pillars.year is None
    for pillar in (pillars.month, pillars.day, pillars.hour):
        assert pillar is not None
        assert pillar.in_void.year_xun is None
        assert pillar.in_void.day_xun is not None
    void = build_void(
        year=None, month=YEAR_NULL.month, day=YEAR_NULL.day, hour=YEAR_NULL.hour
    )
    assert void.year_xun is None
    assert void.day_xun is not None
    fields = undetermined_fields(YEAR_NULL, pillars=pillars, geju=None)
    assert list(fields) == [
        uf(path, YEAR_R, DATE_AMBIGUOUS)
        for path in (
            "/pillars/year",
            "/pillars/month/in_void/year_xun",
            "/pillars/day/in_void/year_xun",
            "/pillars/hour/in_void/year_xun",
            "/void/day_xun/hit_positions",
            "/void/year_xun",
        )
    ]
    assert partial_basis(YEAR_NULL) == (PartialBasis.WITHOUT_YEAR_PILLAR,)


def test_year_undetermined_stem_pair_shensha_uses_day_stem_only() -> None:
    """T288：年柱不可判定時，福星／太極／天官只以日干查，不標年日同見。"""
    basis = basis_of("_ 甲午 丙子 己亥", {Y: DATE_AMBIGUOUS})
    shensha = build_shensha(
        year=basis.year,
        month=basis.month,
        day=basis.day,
        hour=basis.hour,
        settings=EXTENDED,
    )
    fuxing = [hit for hit in shensha.hits if hit.code is ShenshaCode.FUXING_GUIREN]
    assert [
        (hit.position, hit.basis, hit.source_groups, hit.year_day_both)
        for hit in fuxing
    ] == [(DAY, ShenshaBasis.DAY_STEM, (SourceGroup.DAY_STEM_GROUP,), False)]
    assert all(hit.basis is not ShenshaBasis.YEAR_STEM for hit in shensha.hits)


def test_year_undetermined_leaves_gate_d_open() -> None:
    """合成：伍廷芳去掉年柱壬寅，年月干是否相合未知 → (d) 不可判定，原因為年柱。

    己土日主，月干丁是印，火根 未丁 0.5 ≥ 0.5。年柱若為壬寅，丁壬化木成功、丁不再是印
    （B1）；年干若為丁則不合，(d) 未通過。(a) 年支不明 U；(b) 亥卯未三支俱全 P；(c) 時干
    乙透 P；(e) 木 E 乙 1.0＋未乙 0.3＋卯乙 1.2＋亥甲 0.5＝3.0 P；(f) U；(g) 從勢成立、
    F 0 ≤ 1.0，年支可再加 → U。
    """
    basis = basis_of("_ 丁未 己卯 乙亥", {Y: DATE_AMBIGUOUS})
    (row,) = cong_rows(basis)
    assert row.followed_element == WOOD
    assert row.evidence_values.raw_yinbi_roots[0].root_weight == D("0.5")
    assert cong_states(row) == (U, P, P, U, P, U, U)
    assert row.is_yin_stem_following_trend is True
    assert [f for f in fields_of(basis) if f.path.startswith("/geju")] == [
        *(
            uf(f"/geju/cong_evaluations/0/gates/{g}", YEAR_R, DATE_AMBIGUOUS)
            for g in "adfg"
        ),
        uf("/geju/huaqi_evaluations", YEAR_R, DATE_AMBIGUOUS),
    ]


@pytest.mark.parametrize(
    ("text", "paths", "reason"),
    [
        ("丙子 甲午 丙戌 _", ("day_xun", "year_xun"), HOUR_R),
        ("丙子 甲午 _ _", ("year_xun",), HOUR_R),
        ("丙子 甲午 _ 己亥", ("year_xun",), DAY_R),
        ("_ 甲午 丙戌 _", ("day_xun",), HOUR_R),
        ("_ 甲午 丙戌 己亥", ("day_xun",), YEAR_R),
    ],
)
def test_void_hit_positions_reason(
    text: str, paths: tuple[str, ...], reason: UndeterminedReason
) -> None:
    """§2.11：非 null 的旬空落點各列一筆，原因取時柱、日柱、年柱中第一個不可判定者。"""
    listed = [f for f in fields_of(basis_of(text, {})) if "hit_positions" in f.path]
    assert listed == [uf(f"/void/{xun}/hit_positions", reason, None) for xun in paths]


# --- 統計：合成 B、C、D 與日期不唯一測試集，補造值 0 次（SC-007） ------------------


SYNTHETIC_SET: Final = {
    "B-HOUR_AMBIGUOUS_UNDER_DST": basis_of(
        "己未 壬申 甲寅 _", {H: LimitationCode.HOUR_AMBIGUOUS_UNDER_DST}
    ),
    "C-azhe": AZHE,
    "C-ceiling": CEILING,
    "C-wu-three": WU_THREE,
    "C-f-lower-bound": basis_of("戊辰 丙午 庚辰 _", {H: HOUR_UNKNOWN}),
    "C-bound": basis_of("壬寅 丁卯 己巳 _", {H: HOUR_UNKNOWN}),
    "D-lunar": basis_of("丙子 甲午 丙戌 _", {H: HOUR_UNKNOWN}),
    "C-movable-root": MOVABLE_ROOT,
    "C-impossible-ju": basis_of("癸未 庚申 丁丑 _", {H: HOUR_UNKNOWN}),
    "DATE_AMBIGUOUS_UNDER_DST": DATE_AMB,
    "YEAR-null": YEAR_NULL,
    "YEAR-DAY-HOUR-null": basis_of(
        "_ 丙寅 _ _", {Y: DATE_AMBIGUOUS, DAY: DATE_AMBIGUOUS, H: HOUR_UNKNOWN}
    ),
}

_HUAQI_GATE_KEYS: Final = {
    f"g{k}": k for k in ("1", "2", "3", "4", "5a", "5b", "6", "7")
}
_G7_CONSTANTS: Final = {
    "7_root_not_disturbed": "not_checked",
    "7_counterpart_root": "not_checked",
}


def _tree(value: object) -> object:
    """領域物件 → 以契約欄位名表示的樹（化氣閘門 g1 → "1"）；列舉值保留原物件。"""
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        rename = type(value).__name__ == "HuaqiGates"
        return {
            (_HUAQI_GATE_KEYS[f.name] if rename else f.name): _tree(
                getattr(value, f.name)
            )
            for f in dataclasses.fields(value)
        }
    if isinstance(value, tuple | list):
        return [_tree(item) for item in value]
    if isinstance(value, Mapping):
        return {k: _tree(v) for k, v in value.items()}
    return value


def _walk(node: object, path: str = "") -> Iterator[tuple[str, object]]:
    yield path, node
    if isinstance(node, dict):
        for key, child in node.items():
            yield from _walk(child, f"{path}/{key}")
    elif isinstance(node, list):
        for index, child in enumerate(node):
            yield from _walk(child, f"{path}/{index}")


def _natal_tree(basis: DeterminablePillars) -> dict[str, object]:
    pillars = pillars_of(basis, EXTENDED)
    day_stem = None if basis.day is None else basis.day.stem
    year, month, day, hour = basis.year, basis.month, basis.day, basis.hour
    return {
        "pillars": _tree(pillars),
        "day_master": None if day is None else _tree(build_day_master(day)),
        "day_master_roots": _tree(build_day_master_roots(pillars)),
        "ten_god_counts": _tree(build_ten_god_counts(pillars)),
        "five_element_distribution": _tree(build_five_element_distribution(pillars)),
        "void": _tree(build_void(year=year, month=month, day=day, hour=hour)),
        "relations": _tree(
            build_natal_relations(
                year=year, month=month, day=day, hour=hour, settings=EXTENDED
            )
        ),
        "fuyin_marks": _tree(
            build_natal_fuyin(year=year, month=month, day=day, hour=hour)
        ),
        "shensha": _tree(
            build_shensha(year=year, month=month, day=day, hour=hour, settings=EXTENDED)
        ),
        "geju": _tree(build_geju(pillars, settings=EXTENDED)),
        "dayun": {"steps": _tree((_step(1, "癸酉", day_stem),))},
        "liunian": _tree((_entry(1980, "庚申", day_stem),)),
    }


def _resolve_pointer(tree: object, pointer: str) -> tuple[bool, object]:
    """(祖先皆非 null 且可解析, 值)。"""
    node = tree
    for token in pointer.split("/")[1:]:
        if node is None:
            return False, None
        if isinstance(node, dict):
            if token not in node:
                return False, None
            node = node[token]
        elif isinstance(node, list):
            index = int(token)
            if index >= len(node):
                return False, None
            node = node[index]
        else:
            return False, None
    return True, node


# 依賴日主、年柱、時柱而可能為 null 的欄位（data-model §0.2、§2.5、§2.7、§2.11、§2.18、
# §2.22、§2.23），由本檔獨立列舉；`{i}` 為陣列索引。
_NULLABLE: Final = (
    r"/pillars/(year|month|day|hour)",
    r"/pillars/\w+/stem_ten_god",
    r"/pillars/\w+/hidden_stems/\d+/ten_god",
    r"/pillars/\w+/growth_stage",
    r"/pillars/\w+/growth_stage_evidence",
    r"/pillars/\w+/in_void/(day_xun|year_xun)",
    r"/day_master",
    r"/day_master_roots",
    r"/ten_god_counts",
    r"/void/(day_xun|year_xun)",
    r"/geju",
    r"/geju/cong_evaluations/\d+/is_yin_stem_following_trend",
    r"/dayun/steps/\d+/stem_ten_god",
    r"/dayun/steps/\d+/hidden_stems/\d+/ten_god",
    r"/liunian/\d+/stem_ten_god",
    r"/liunian/\d+/hidden_stem_ten_gods/\d+/ten_god",
)
# 缺柱時可能不完整、值不是 null 的清單（data-model §0.2 第 3 類）。
_INCOMPLETE_LISTS: Final = (
    "/void/day_xun/hit_positions",
    "/void/year_xun/hit_positions",
    "/geju/huaqi_evaluations",
)


def _fabrication_audit(basis: DeterminablePillars) -> dict[str, int]:
    tree = _natal_tree(basis)
    pillars = pillars_of(basis, EXTENDED)
    geju = build_geju(pillars, settings=EXTENDED)
    day_stem = None if basis.day is None else basis.day.stem
    fields = undetermined_fields(
        basis,
        pillars=pillars,
        geju=geju,
        dayun_steps=(_step(1, "癸酉", day_stem),),
        liunian=(_entry(1980, "庚申", day_stem),),
    )
    listed = {f.path for f in fields}
    missing = set(basis.undetermined_positions)
    counts = dict.fromkeys(
        (
            "missing_position_used",
            "unlisted_null",
            "listed_not_null",
            "unresolvable_pointer",
            "undeterminable_unlisted",
            "undeterminable_with_values",
            "null_gate_value",
            "wrong_reason",
            "incomplete_list_unlisted",
            "duplicate_path",
            "out_of_order",
        ),
        0,
    )
    nullable = [re.compile(pattern + "$") for pattern in _NULLABLE]
    order: dict[str, int] = {}
    for path, value in _walk(tree):
        order[path] = len(order)
        if missing and path in _INCOMPLETE_LISTS and path not in listed:
            counts["incomplete_list_unlisted"] += 1
        # 1. 不可判定柱的柱位不得出現在任何計算結果中（`undetermined_positions` 除外）。
        if (
            isinstance(value, PillarPosition)
            and value in missing
            and "/undetermined_positions/" not in path
        ):
            counts["missing_position_used"] += 1
        # 2. 依賴不可判定柱而為 null 者都要列入（祖先已列者涵蓋子路徑）。
        if (
            value is None
            and any(p.match(path) for p in nullable)
            and not any(path == q or path.startswith(q + "/") for q in listed)
        ):
            counts["unlisted_null"] += 1
        # 3. 不可判定的閘門、條件與配對等級都要列入，且不帶比較值。
        if isinstance(value, dict) and value.get("state") is U:
            if path not in listed:
                counts["undeterminable_unlisted"] += 1
            extra = value.get("values")
            if path.endswith("/gates/7"):
                if extra != _G7_CONSTANTS:
                    counts["undeterminable_with_values"] += 1
            elif extra not in ({}, None):
                counts["undeterminable_with_values"] += 1
            elif "/conditions/" in path and value.get("value") is not None:
                counts["undeterminable_with_values"] += 1
        if value is PairingGrade.UNDETERMINABLE and path not in listed:
            counts["undeterminable_unlisted"] += 1
        if path.endswith("/values") and isinstance(value, dict):
            counts["null_gate_value"] += sum(v is None for v in value.values())
    # 4. 同一 pointer 至多一筆；依 BaziChart 欄位次序，父在子前。
    counts["duplicate_path"] = len(fields) - len(listed)
    indexes = [order[f.path] for f in fields if f.path in order]
    counts["out_of_order"] = sum(a > b for a, b in pairwise(indexes))
    # 5. 每個 pointer 都可解析，且值為 null、不可判定狀態，或可能不完整的清單。
    for field in fields:
        ok, value = _resolve_pointer(tree, field.path)
        if not ok:
            counts["unresolvable_pointer"] += 1
            continue
        if not (
            value is None
            or value is PairingGrade.UNDETERMINABLE
            or (isinstance(value, dict) and value.get("state") is U)
            or (isinstance(value, list) and field.path in _INCOMPLETE_LISTS)
        ):
            counts["listed_not_null"] += 1
        expected = (
            (YEAR_R, Y)
            if field.reason is YEAR_R
            else (DAY_R, DAY)
            if field.reason is DAY_R
            else (HOUR_R, H)
        )
        if expected[1] not in missing:
            counts["wrong_reason"] += 1
        elif field.upstream_code is not basis.upstream_codes.get(expected[1]):
            counts["wrong_reason"] += 1
    return counts


@pytest.mark.parametrize("name", list(SYNTHETIC_SET))
def test_no_fabricated_values(name: str) -> None:
    counts = _fabrication_audit(SYNTHETIC_SET[name])
    assert counts == dict.fromkeys(counts, 0)


def test_no_fabricated_values_total() -> None:
    total = sum(
        sum(_fabrication_audit(basis).values()) for basis in SYNTHETIC_SET.values()
    )
    assert total == 0


def test_tree_helper_sanity() -> None:
    """稽核工具自身：列舉值保留原物件，化氣閘門以契約鍵名呈現。"""
    tree = _natal_tree(CEILING)
    ok, gate = _resolve_pointer(tree, "/geju/huaqi_evaluations/0/gates/5a")
    assert ok and isinstance(gate, dict) and gate["state"] is U
