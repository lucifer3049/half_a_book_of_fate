"""共用的地支兩兩關係字面量（T061 定義，T106c 共用）。

從 `專案素材/ba-zi-kai-fa-zi-liao-gui-ge-shu.md` v2.4.6 §10.2 逐一抄成字面量，
原封不動移自 `test_relations_tables.py`。

索引約定（data-model §0）：
- 地支 0–11：子0 丑1 寅2 卯3 辰4 巳5 午6 未7 申8 酉9 戌10 亥11
- 五行 0–4：木0 火1 土2 金3 水4
"""

from __future__ import annotations

from typing import Final

from hbof.bazi.domain.codes import RelationType

# 全部 40 組非空地支兩兩對（合計 47 筆關係，重疊依 RelationType 列舉次序）
EXPECTED_BRANCH_PAIR_MAP: Final[
    dict[
        tuple[int, int],
        tuple[tuple[RelationType, int | None, int | None, str], ...],
    ]
] = {
    (0, 1): (
        (RelationType.BRANCH_SIX_COMBINATION, 2, None, "REL_BRANCH_SIX_COMBINATION"),
    ),
    (0, 3): (
        (
            RelationType.BRANCH_ZI_MAO_PUNISHMENT,
            None,
            None,
            "REL_BRANCH_ZI_MAO_PUNISHMENT",
        ),
    ),
    (0, 4): (
        (RelationType.BRANCH_MU_HALF_HARMONY, 4, None, "REL_BRANCH_MU_HALF_HARMONY"),
    ),
    (0, 6): ((RelationType.BRANCH_CLASH, None, None, "REL_BRANCH_CLASH"),),
    (0, 7): ((RelationType.BRANCH_HARM, None, None, "REL_BRANCH_HARM"),),
    (0, 8): (
        (
            RelationType.BRANCH_SHENG_HALF_HARMONY,
            4,
            None,
            "REL_BRANCH_SHENG_HALF_HARMONY",
        ),
    ),
    (0, 9): ((RelationType.BRANCH_DESTRUCTION, None, None, "REL_BRANCH_DESTRUCTION"),),
    (1, 4): ((RelationType.BRANCH_DESTRUCTION, None, None, "REL_BRANCH_DESTRUCTION"),),
    (1, 5): ((RelationType.BRANCH_ARCH_HARMONY, 3, 9, "REL_BRANCH_ARCH_HARMONY"),),
    (1, 6): ((RelationType.BRANCH_HARM, None, None, "REL_BRANCH_HARM"),),
    (1, 7): (
        (RelationType.BRANCH_CLASH, None, None, "REL_BRANCH_CLASH"),
        (RelationType.BRANCH_PUNISHMENT_PAIR, None, None, "REL_BRANCH_PUNISHMENT_PAIR"),
    ),
    (1, 9): (
        (RelationType.BRANCH_MU_HALF_HARMONY, 3, None, "REL_BRANCH_MU_HALF_HARMONY"),
    ),
    (1, 10): (
        (RelationType.BRANCH_PUNISHMENT_PAIR, None, None, "REL_BRANCH_PUNISHMENT_PAIR"),
    ),
    (2, 5): (
        (RelationType.BRANCH_HARM, None, None, "REL_BRANCH_HARM"),
        (RelationType.BRANCH_PUNISHMENT_PAIR, None, None, "REL_BRANCH_PUNISHMENT_PAIR"),
    ),
    (2, 6): (
        (
            RelationType.BRANCH_SHENG_HALF_HARMONY,
            1,
            None,
            "REL_BRANCH_SHENG_HALF_HARMONY",
        ),
    ),
    (2, 8): (
        (RelationType.BRANCH_CLASH, None, None, "REL_BRANCH_CLASH"),
        (RelationType.BRANCH_PUNISHMENT_PAIR, None, None, "REL_BRANCH_PUNISHMENT_PAIR"),
    ),
    (2, 10): ((RelationType.BRANCH_ARCH_HARMONY, 1, 6, "REL_BRANCH_ARCH_HARMONY"),),
    (2, 11): (
        (RelationType.BRANCH_SIX_COMBINATION, 0, None, "REL_BRANCH_SIX_COMBINATION"),
        (RelationType.BRANCH_DESTRUCTION, None, None, "REL_BRANCH_DESTRUCTION"),
    ),
    (3, 4): ((RelationType.BRANCH_HARM, None, None, "REL_BRANCH_HARM"),),
    (3, 6): ((RelationType.BRANCH_DESTRUCTION, None, None, "REL_BRANCH_DESTRUCTION"),),
    (3, 7): (
        (RelationType.BRANCH_MU_HALF_HARMONY, 0, None, "REL_BRANCH_MU_HALF_HARMONY"),
    ),
    (3, 9): ((RelationType.BRANCH_CLASH, None, None, "REL_BRANCH_CLASH"),),
    (3, 10): (
        (RelationType.BRANCH_SIX_COMBINATION, 1, None, "REL_BRANCH_SIX_COMBINATION"),
    ),
    (3, 11): (
        (
            RelationType.BRANCH_SHENG_HALF_HARMONY,
            0,
            None,
            "REL_BRANCH_SHENG_HALF_HARMONY",
        ),
    ),
    (4, 4): (
        (RelationType.BRANCH_SELF_PUNISHMENT, None, None, "REL_BRANCH_SELF_PUNISHMENT"),
    ),
    (4, 8): ((RelationType.BRANCH_ARCH_HARMONY, 4, 0, "REL_BRANCH_ARCH_HARMONY"),),
    (4, 9): (
        (RelationType.BRANCH_SIX_COMBINATION, 3, None, "REL_BRANCH_SIX_COMBINATION"),
    ),
    (4, 10): ((RelationType.BRANCH_CLASH, None, None, "REL_BRANCH_CLASH"),),
    (5, 8): (
        (RelationType.BRANCH_SIX_COMBINATION, 4, None, "REL_BRANCH_SIX_COMBINATION"),
        (RelationType.BRANCH_PUNISHMENT_PAIR, None, None, "REL_BRANCH_PUNISHMENT_PAIR"),
        (RelationType.BRANCH_DESTRUCTION, None, None, "REL_BRANCH_DESTRUCTION"),
    ),
    (5, 9): (
        (
            RelationType.BRANCH_SHENG_HALF_HARMONY,
            3,
            None,
            "REL_BRANCH_SHENG_HALF_HARMONY",
        ),
    ),
    (5, 11): ((RelationType.BRANCH_CLASH, None, None, "REL_BRANCH_CLASH"),),
    (6, 6): (
        (RelationType.BRANCH_SELF_PUNISHMENT, None, None, "REL_BRANCH_SELF_PUNISHMENT"),
    ),
    (6, 7): (
        (RelationType.BRANCH_SIX_COMBINATION, 2, None, "REL_BRANCH_SIX_COMBINATION"),
    ),
    (6, 10): (
        (RelationType.BRANCH_MU_HALF_HARMONY, 1, None, "REL_BRANCH_MU_HALF_HARMONY"),
    ),
    (7, 10): (
        (RelationType.BRANCH_PUNISHMENT_PAIR, None, None, "REL_BRANCH_PUNISHMENT_PAIR"),
        (RelationType.BRANCH_DESTRUCTION, None, None, "REL_BRANCH_DESTRUCTION"),
    ),
    (7, 11): ((RelationType.BRANCH_ARCH_HARMONY, 0, 3, "REL_BRANCH_ARCH_HARMONY"),),
    (8, 11): ((RelationType.BRANCH_HARM, None, None, "REL_BRANCH_HARM"),),
    (9, 9): (
        (RelationType.BRANCH_SELF_PUNISHMENT, None, None, "REL_BRANCH_SELF_PUNISHMENT"),
    ),
    (9, 10): ((RelationType.BRANCH_HARM, None, None, "REL_BRANCH_HARM"),),
    (11, 11): (
        (RelationType.BRANCH_SELF_PUNISHMENT, None, None, "REL_BRANCH_SELF_PUNISHMENT"),
    ),
}
