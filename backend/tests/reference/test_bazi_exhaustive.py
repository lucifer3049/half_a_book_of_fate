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
"""

import re
from collections import Counter
from collections.abc import Iterator

import pytest

from hbof.bazi.domain.codes import CongLabel, GejuName, MainStatus
from hbof.bazi.domain.cong_huaqi import (
    combinations,
    cong_candidates,
    cong_evaluations,
    cong_gates,
    effective_yinbi_roots,
    evidence_values,
    validate_yinbi_combination,
)
from hbof.bazi.domain.models import CongEvaluation, Pillars, RegularAlternative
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
    effective = effective_yinbi_roots(pillars, evidence, validations).effective
    return cong_gates(pillars, evidence, combos, effective, voted).label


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
