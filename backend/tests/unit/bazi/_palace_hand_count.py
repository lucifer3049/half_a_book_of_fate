"""命宮、身宮的手推法：逐宮數，不用公式（T194；素材 §6.9；FR-071）。

只用「下一支、上一支」逐步走，不做餘數運算，也不 import 產品程式，所以可作為公式的獨立
預期值。干支都是單一漢字。
"""

from __future__ import annotations

from typing import Final

STEMS: Final = "甲乙丙丁戊己庚辛壬癸"
BRANCHES: Final = "子丑寅卯辰巳午未申酉戌亥"
_NEXT_BRANCH: Final = dict(zip(BRANCHES, BRANCHES[1:] + BRANCHES[0], strict=True))
_PREVIOUS_BRANCH: Final = {after: before for before, after in _NEXT_BRANCH.items()}
_NEXT_STEM: Final = dict(zip(STEMS, STEMS[1:] + STEMS[0], strict=True))
# 五虎遁歌訣：甲己之年丙作首，乙庚之歲戊為頭，丙辛必定尋庚起，丁壬壬位順行流，
# 戊癸之年甲寅求。
_FIRST_MONTH_STEM: Final = {
    "甲": "丙",
    "己": "丙",
    "乙": "戊",
    "庚": "戊",
    "丙": "庚",
    "辛": "庚",
    "丁": "壬",
    "壬": "壬",
    "戊": "甲",
    "癸": "甲",
}


def ming_gong_branch(palace_month: str, hour: str) -> str:
    """子上起正月（寅），逆數到定宮月；該宮放生時，順數到卯。"""
    palace, month = "子", "寅"
    while month != palace_month:
        palace, month = _PREVIOUS_BRANCH[palace], _NEXT_BRANCH[month]
    while hour != "卯":
        palace, hour = _NEXT_BRANCH[palace], _NEXT_BRANCH[hour]
    return palace


def shen_gong_modern_branch(palace_month: str, hour: str) -> str:
    """子上起正月（寅），順數到定宮月；該宮放生時，逆數到酉。"""
    palace, month = "子", "寅"
    while month != palace_month:
        palace, month = _NEXT_BRANCH[palace], _NEXT_BRANCH[month]
    while hour != "酉":
        palace, hour = _PREVIOUS_BRANCH[palace], _NEXT_BRANCH[hour]
    return palace


def shen_gong_classical_branch(palace_month: str, hour: str) -> str:
    """接命宮：命宮為卯，再順數到酉。"""
    palace, count = ming_gong_branch(palace_month, hour), "卯"
    while count != "酉":
        palace, count = _NEXT_BRANCH[palace], _NEXT_BRANCH[count]
    return palace


def palace_ganzhi(year_stem: str, palace: str) -> str:
    """五虎遁由寅順數到該宮；子、丑排在亥之後，仍用同一年干。"""
    stem, branch = _FIRST_MONTH_STEM[year_stem], "寅"
    while branch != palace:
        stem, branch = _NEXT_STEM[stem], _NEXT_BRANCH[branch]
    return stem + branch
