"""T095：全組合回歸（518,400 盤；research R-14、OD-07；FR-027、SC-013）。

只跑格局層（從格判定），不經曆法層。列舉 60 年柱 × 12 月支 × 60 日柱 × 12 時支；
月干依年干五虎遁、時干依日干五鼠遁（合成四柱，不代表任何真實人物）。

預期值（字面量，來自審查者 repo 外的獨立試算，只作回歸防護、不視為權威來源；spec
Assumptions「第九輪歷史統計的重現方式」、research R-14）：
- 歷史計票（每盤一票）：依 FR-027 的 E 排序取前兩位，差 < 0.5 且其中一行為月支五行時計
  該行，否則計第一位：不入從 480,729、假從候選 23,703、真從候選 13,968。
- 對外清單的候選行數分佈：一行 387,053、二行 125,260、三行 6,087。
- 墓庫排除標記出現 0 次。

結果不符時 ⛔：先查實作與 spec 的對應再提報，不得修改預期值或刪減候選。

另有部分命盤的窮舉（2026-12-22 裁決；FR-027、FR-037、data-model §2.18）：43,200 種三柱
（時柱不可判定）已判定的事項，補上任何一種可能的時柱後都不得改變。固定間隔的抽樣版在
`tests/unit/bazi/test_undetermined.py`，預設就會執行。
"""

import re
from collections import Counter
from collections.abc import Iterable, Iterator, Mapping, Sequence

import pytest

from hbof.bazi.domain.codes import (
    CongLabel,
    GateState,
    GejuName,
    HuaqiLabel,
    MainStatus,
    PairingGrade,
)
from hbof.bazi.domain.cong_huaqi import (
    CongGateOutcome,
    combinations,
    cong_candidates,
    cong_evaluations,
    cong_gates,
    effective_yinbi_roots,
    evidence_values,
    huaqi_evaluation,
    huaqi_evaluations,
    validate_yinbi_combination,
)
from hbof.bazi.domain.models import (
    CongEvaluation,
    HuaqiEvaluation,
    Pillars,
    RegularAlternative,
    StemAt,
    YinbiCombinationValidation,
)
from hbof.bazi.domain.pillars import build_pillars
from hbof.bazi.domain.settings import DEFAULT_BAZI_SETTINGS
from hbof.calendar import GanZhi

pytestmark = pytest.mark.exhaustive

EXPECTED_VOTES = {
    CongLabel.NOT_CONG: 480_729,
    CongLabel.FALSE_CONG_CANDIDATE: 23_703,
    CongLabel.TRUE_CONG_CANDIDATE: 13_968,
}
EXPECTED_ROWS = {1: 387_053, 2: 125_260, 3: 6_087}
# 月支五行（子水、丑土、寅木、卯木、辰土、巳火、午火、未土、申金、酉金、戌土、亥水）。
BRANCH_ELEMENT = (4, 2, 0, 0, 2, 1, 1, 2, 3, 3, 2, 4)
ALT = RegularAlternative((GejuName.ZHENGGUAN_GE,), False)
TOMB_MARKER = re.compile(
    r"(tomb|vault|treasury|muku|kuzhi|converted|transformed_root|exclu|deduct)",
    re.IGNORECASE,
)


def _ganzhi(stem: int, branch: int) -> GanZhi:
    return GanZhi(stem, branch, (6 * stem - 5 * branch) % 60)


def _month_stem(year_stem: int, month_branch: int) -> int:
    # 五虎遁：甲己之年丙作首（寅月丙寅），逐月加一。
    return ((year_stem % 5) * 2 + 2 + (month_branch - 2) % 12) % 10


def _hour_stem(day_stem: int, hour_branch: int) -> int:
    # 五鼠遁：甲己還加甲（子時甲子），逐時加一。
    return ((day_stem % 5) * 2 + hour_branch) % 10


def _charts() -> Iterator[Pillars]:
    for year_index in range(60):
        year = GanZhi.from_index(year_index)
        for month_branch in range(12):
            month = _ganzhi(_month_stem(year.stem, month_branch), month_branch)
            for day_index in range(60):
                day = GanZhi.from_index(day_index)
                for hour_branch in range(12):
                    hour = _ganzhi(_hour_stem(day.stem, hour_branch), hour_branch)
                    yield build_pillars(
                        year=year,
                        month=month,
                        day=day,
                        hour=hour,
                        settings=DEFAULT_BAZI_SETTINGS,
                    )


def _voted_label(pillars: Pillars, rows: tuple[CongEvaluation, ...]) -> CongLabel:
    """第九輪歷史統計：前兩位差 < 0.5 且其一為月支五行時計該行，否則計第一位。"""
    evidence = evidence_values(pillars)
    ranking = cong_candidates(pillars, evidence).ranking
    first, second = ranking[0], ranking[1]
    assert pillars.month is not None
    month_element = BRANCH_ELEMENT[pillars.month.ganzhi.branch]
    voted = first
    if evidence.e_tenths[first] - evidence.e_tenths[second] < 5 and (
        month_element in (first, second)
    ):
        voted = month_element
    for row in rows:
        if row.followed_element == voted:
            return row.label
    # 票選行未列為獨立判定（同分第三名為主所從時）：另行判定該行閘門與標籤。
    combos = combinations(pillars)
    validations = tuple(
        validate_yinbi_combination(item, pillars, evidence, combos)
        for item in combos.stem_combinations
        if any(stem.is_yinbi for stem in item.stems)
    )
    roots = effective_yinbi_roots(pillars, evidence, validations)
    return cong_gates(pillars, evidence, combos, roots, voted).label


def _candidate_count(rows: tuple[CongEvaluation, ...]) -> int:
    """對外清單的候選數（codex-2 §5 候選集合）：主所從另列並列所從，其餘每行一筆。"""
    if len(rows) == 1 and rows[0].main_status is MainStatus.MAIN:
        return 1 + len(rows[0].parallel_followers)
    return len(rows)


def test_exhaustive_518400() -> None:
    total = 0
    votes: Counter[CongLabel] = Counter()
    rows_distribution: Counter[int] = Counter()
    tomb_markers = 0
    for pillars in _charts():
        total += 1
        rows = cong_evaluations(pillars, ALT)
        rows_distribution[_candidate_count(rows)] += 1
        votes[_voted_label(pillars, rows)] += 1
        for row in rows:
            for validation in row.evidence_values.yinbi_validations:
                if TOMB_MARKER.search(repr(validation)):
                    tomb_markers += 1
            if TOMB_MARKER.search(repr(row.evidence_values.f)):
                tomb_markers += 1
    assert total == 518_400
    assert dict(votes) == EXPECTED_VOTES
    assert dict(rows_distribution) == EXPECTED_ROWS
    assert tomb_markers == 0


# --- 部分命盤：已判定者補上時柱後不得改變（2026-12-22 裁決；FR-027、FR-037） ----------


PARTIAL_TOTAL = 43_200
# 主代理在 repo 外獨立算出，不是由本程式得出；「假從候選」「假化」兩數另見 tasks.md 檔末
# 「Phase 8（US5）裁決與紀錄」第 2 點的表。
EXPECTED_PARTIAL_LABELS = {
    CongLabel.FALSE_CONG_CANDIDATE: 11_604,
    CongLabel.NOT_CONG: 37_985,
    HuaqiLabel.FALSE_HUA: 773,
    HuaqiLabel.COMBINED_NOT_TRANSFORMED: 7_867,
}
CONG_GATES = ("a", "b", "c", "d", "e", "f", "g")
HUAQI_GATES = ("g1", "g2", "g3", "g4", "g5a", "g5b", "g6", "g7")
# 這些值本來就可能隨時柱改變：未判定的狀態，以及只是上限的標籤（data-model §2.18）。
NOT_DECIDED = (
    None,
    GateState.UNDETERMINABLE,
    PairingGrade.UNDETERMINABLE,
    CongLabel.FALSE_CONG_CANDIDATE,
    HuaqiLabel.FALSE_HUA,
)
STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"


def _three_pillars(step: int) -> Iterator[tuple[GanZhi, GanZhi, GanZhi]]:
    """60 年柱 × 12 月支 × 60 日柱，從第一種起每隔 `step` 種取一種。"""
    for index in range(0, PARTIAL_TOTAL, step):
        year_and_month, day_index = divmod(index, 60)
        year_index, month_branch = divmod(year_and_month, 12)
        year = GanZhi.from_index(year_index)
        month = _ganzhi(_month_stem(year.stem, month_branch), month_branch)
        yield year, month, GanZhi.from_index(day_index)


def _possible_hours(day: GanZhi) -> tuple[GanZhi, ...]:
    """五鼠遁的 12 種，加上晚子時時干跟隨次日的第 13 種（`no_advance`＋`next_day`）。"""
    return (
        *(_ganzhi(_hour_stem(day.stem, branch), branch) for branch in range(12)),
        _ganzhi(_hour_stem(day.stem + 1, 0), 0),
    )


def _facts(
    cong: Mapping[int, CongEvaluation | CongGateOutcome],
    validations: Iterable[YinbiCombinationValidation],
    huaqi: Iterable[HuaqiEvaluation],
) -> dict[str, object]:
    """閘門、從勢旗標、標籤、印比合化條件與配對等級，攤平成「名稱 → 值」。"""
    facts: dict[str, object] = {}
    for element, row in cong.items():
        for gate in CONG_GATES:
            facts[f"cong/{element}/{gate}"] = getattr(row.gates, gate).state
        facts[f"cong/{element}/trend"] = row.is_yin_stem_following_trend
        facts[f"cong/{element}/label"] = row.label
    for validation in validations:
        pair = "-".join(stem.position for stem in validation.stems)
        for condition in validation.conditions:
            facts[f"yinbi/{pair}/{condition.code}"] = condition.state
        facts[f"yinbi/{pair}/grade"] = validation.pairing_grade
    for evaluation in huaqi:
        partner = evaluation.partner.position
        for gate in HUAQI_GATES:
            facts[f"huaqi/{partner}/{gate}"] = getattr(evaluation.gates, gate).state
        facts[f"huaqi/{partner}/label"] = evaluation.label
    return facts


def _full_chart_facts(
    pillars: Pillars, elements: Sequence[int], partners: Sequence[StemAt]
) -> dict[str, object]:
    """完整四柱對同一批所從五行與合干的判定（所從排序會隨時柱改變，不在比對範圍）。"""
    evidence = evidence_values(pillars)
    combos = combinations(pillars)
    validations = tuple(
        validate_yinbi_combination(item, pillars, evidence, combos)
        for item in combos.stem_combinations
        if any(stem.is_yinbi for stem in item.stems)
    )
    roots = effective_yinbi_roots(pillars, evidence, validations)
    return _facts(
        {
            element: cong_gates(pillars, evidence, combos, roots, element)
            for element in elements
        },
        validations,
        (
            huaqi_evaluation(pillars, evidence, combos, partner, ALT)
            for partner in partners
        ),
    )


def audit_partial_charts(
    step: int = 1,
) -> tuple[int, Counter[CongLabel | HuaqiLabel], list[str]]:
    """（三柱盤數, 各標籤的列數, 補上某種時柱後改變的已判定事項）。"""
    total = 0
    labels: Counter[CongLabel | HuaqiLabel] = Counter()
    changes: list[str] = []
    for year, month, day in _three_pillars(step):
        total += 1
        partial = build_pillars(
            year=year, month=month, day=day, hour=None, settings=DEFAULT_BAZI_SETTINGS
        )
        rows = cong_evaluations(partial, ALT)
        huaqi = huaqi_evaluations(partial, ALT)
        labels.update(row.label for row in rows)
        labels.update(row.label for row in huaqi)
        facts = _facts(
            {row.followed_element: row for row in rows},
            rows[0].evidence_values.yinbi_validations,
            huaqi,
        )
        decided = {k: v for k, v in facts.items() if v not in NOT_DECIDED}
        for hour in _possible_hours(day):
            full = _full_chart_facts(
                build_pillars(
                    year=year,
                    month=month,
                    day=day,
                    hour=hour,
                    settings=DEFAULT_BAZI_SETTINGS,
                ),
                [row.followed_element for row in rows],
                [row.partner for row in huaqi],
            )
            changes.extend(
                " ".join(
                    STEMS[p.stem] + BRANCHES[p.branch] for p in (year, month, day, hour)
                )
                + f" {name}: {value} → {full[name]}"
                for name, value in decided.items()
                if full[name] != value
            )
    return total, labels, changes


def test_partial_charts_keep_decided_facts_43200() -> None:
    total, labels, changes = audit_partial_charts()
    assert total == PARTIAL_TOTAL
    assert not changes, f"{len(changes)} 筆，前 10 筆：{changes[:10]}"
    assert dict(labels) == EXPECTED_PARTIAL_LABELS
