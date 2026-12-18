"""Material four-pillar cases vs the independent 寿星 fixture (tasks T049b; V-3, R-13).

Literal expected values are copied from the project material and the spec (source
section on every row) and compared field by field with `sexagenary_cases.csv` (T049a).
No product code is used. §19 case 4 uses the corrected material value (v2.1.1,
2026-12-15): 2024-02-03 12:00 -> 癸卯 乙丑 丁酉 丙午 — never 戊午.

Fields the fixture marks `not_covered` are NOT counted as passing: they are asserted to
be exactly the documented set (R-13 寿星語意 2/3), delegated to the T105 / T106 literal
tests, and listed in the test report through `NotCoveredReport` warnings.

Cases for which material and spec give no literal value (§11.3 six times, 2024-02-29,
2000-02-29, 2100-12-31 23:30) are not compared here; the fixture is their independent
expected value for T106 / T120.

⛔ Any mismatch: stop and report to the project owner; verify and correct the material
first (constitution V). Do not edit the fixture or these literals to make it pass.
"""

from __future__ import annotations

import warnings

import pytest

from tests.reference._fixtures import NOT_COVERED, load_provenance, sexagenary_cases

BAZI_FILE = "專案素材/ba-zi-kai-fa-zi-liao-gui-ge-shu.md"
LIFA_FILE = "專案素材/li-fa-he-xin.md"
# Material versions these literals were written against (plan R16, SPEC-R2-005).
MATERIAL_VERSIONS = {BAZI_FILE: "2.1.1", LIFA_FILE: None}

Y_LICHUN = "year_pillar_lichun"
Y_LNY = "year_pillar_lunar_new_year"
MONTH = "month_pillar"
DAY = "day_pillar"
HOUR = "hour_pillar"
LUNAR = "lunar_date"
EFFECTIVE = "effective_lunar_date"

S19 = "八字素材 v2.1.1 §19"
# (case_id, field, expected literal, source)
LITERALS: tuple[tuple[str, str, str, str], ...] = (
    ("bazi_s19_c1", Y_LICHUN, "庚午", f"{S19} 案例 1"),
    ("bazi_s19_c1", MONTH, "辛巳", f"{S19} 案例 1"),
    ("bazi_s19_c1", DAY, "庚辰", f"{S19} 案例 1"),
    ("bazi_s19_c1", HOUR, "辛巳", f"{S19} 案例 1"),
    ("bazi_s19_c2", Y_LICHUN, "甲辰", f"{S19} 案例 2"),
    ("bazi_s19_c2", MONTH, "丙寅", f"{S19} 案例 2"),
    ("bazi_s19_c2", DAY, "甲辰", f"{S19} 案例 2"),
    ("bazi_s19_c2", HOUR, "甲子", f"{S19} 案例 2"),
    ("bazi_s19_c3", Y_LICHUN, "甲辰", f"{S19} 案例 3; spec US2 #1"),
    ("bazi_s19_c3", MONTH, "丙寅", f"{S19} 案例 3; spec US2 #1"),
    ("bazi_s19_c3", DAY, "乙巳", f"{S19} 案例 3; spec US2 #1"),
    ("bazi_s19_c3", HOUR, "丙子", f"{S19} 案例 3; spec US2 #1"),
    ("bazi_s19_c4", Y_LICHUN, "癸卯", f"{S19} 案例 4（勘誤後）; spec US2 #1"),
    ("bazi_s19_c4", MONTH, "乙丑", f"{S19} 案例 4（勘誤後）; spec US2 #1"),
    ("bazi_s19_c4", DAY, "丁酉", f"{S19} 案例 4（勘誤後）; spec US2 #1"),
    ("bazi_s19_c4", HOUR, "丙午", f"{S19} 案例 4（勘誤後，非戊午）; spec US2 #1"),
    ("bazi_s19_c5", Y_LICHUN, "甲辰", f"{S19} 案例 5"),
    ("bazi_s19_c5", MONTH, "丙寅", f"{S19} 案例 5"),
    ("bazi_s19_c5", DAY, "戊戌", f"{S19} 案例 5"),
    ("bazi_s19_c5", HOUR, "辛酉", f"{S19} 案例 5"),
    ("bazi_s19_c6", Y_LICHUN, "己卯", f"{S19} 案例 6"),
    ("bazi_s19_c6", MONTH, "丙子", f"{S19} 案例 6"),
    ("bazi_s19_c6", DAY, "戊午", f"{S19} 案例 6"),
    ("bazi_s19_c6", HOUR, "戊午", f"{S19} 案例 6"),
    ("lifa_s8_1_azhe", Y_LICHUN, "丙子", "曆法核心 §8.1; spec US3 #1"),
    ("lifa_s8_1_azhe", MONTH, "甲午", "曆法核心 §8.1; spec US3 #1"),
    ("lifa_s8_1_azhe", DAY, "丙戌", "曆法核心 §8.1; spec US3 #1"),
    ("lifa_s8_1_azhe", LUNAR, "1996-05-03", "曆法核心 §8.1 農曆 1996 年五月初三"),
    ("lifa_s8_1_azhe", Y_LNY, "丙子", "曆法核心 §8.1 紫微 丙子年"),
    ("lifa_s8_2_1600", Y_LICHUN, "癸卯", "曆法核心 §8.2; spec US3 #2"),
    ("lifa_s8_2_1600", MONTH, "乙丑", "曆法核心 §8.2; spec US3 #2"),
    ("lifa_s8_2_1700", Y_LICHUN, "甲辰", "曆法核心 §8.2; spec US3 #2"),
    ("lifa_s8_2_1700", MONTH, "丙寅", "曆法核心 §8.2; spec US3 #2"),
    ("lifa_s8_3", Y_LICHUN, "甲辰", "曆法核心 §8.3; spec US2 #6"),
    ("lifa_s8_3", MONTH, "丁丑", "曆法核心 §8.3; spec US2 #6"),
    ("lifa_s8_3", Y_LNY, "乙巳", "曆法核心 §8.3; spec US2 #6"),
    ("lifa_s8_3", LUNAR, "2025-01-02", "曆法核心 §8.3 正月初一為 1 月 29 日"),
    ("us2_2_1949", DAY, "甲子", "spec US2 #2（序號 0）"),
    ("us2_2_2000", DAY, "戊午", "spec US2 #2（序號 54）"),
    ("us2_3_no_advance", DAY, "甲辰", "spec US2 #3"),
    ("us2_3_no_advance", HOUR, "甲子", "spec US2 #3"),
    ("us2_3_no_advance_next_day", DAY, "甲辰", "spec US2 #3"),
    ("us2_3_no_advance_next_day", HOUR, "丙子", "spec US2 #3"),
    ("us2_6_lny_after_lichun", Y_LICHUN, "甲辰", "spec US2 #6; Clarifications 12-14"),
    ("us2_6_lny_after_lichun", MONTH, "丙寅", "spec US2 #6; Clarifications 12-14"),
    ("us2_6_lny_after_lichun", Y_LNY, "癸卯", "spec US2 #6; Clarifications 12-14"),
    ("us2_6_lny_after_lichun", LUNAR, "2023-12-26", "spec US2 #6 癸卯年十二月廿六"),
    ("edge_1900_01_01", Y_LICHUN, "己亥", "spec Edge Cases 範圍邊界; R-13（己亥）"),
    (
        "edge_chuxi_2024_02_09_2330",
        LUNAR,
        "2023-12-30",
        "spec Edge Cases 癸卯年十二月三十",
    ),
    (
        "edge_chuxi_2024_02_09_2330",
        EFFECTIVE,
        "2024-01-01",
        "spec Edge Cases 甲辰年正月初一",
    ),
    ("edge_chuxi_2024_02_09_2330", Y_LNY, "甲辰", "spec Edge Cases 農曆年界進為甲辰"),
)

# Literal fields the fixture cannot express (R-13 寿星語意 2/3); covered by T105/T106.
EXPECTED_NOT_COVERED_LITERALS = frozenset(
    {
        ("us2_3_no_advance", HOUR),
        ("edge_chuxi_2024_02_09_2330", EFFECTIVE),
        ("edge_chuxi_2024_02_09_2330", Y_LNY),
    }
)
# Every not_covered cell of the fixture (including cells without a literal).
EXPECTED_NOT_COVERED_CELLS = EXPECTED_NOT_COVERED_LITERALS | {
    ("bazi_s19_c3", EFFECTIVE),
    ("us2_4_2300", EFFECTIVE),
    ("us2_4_2359", EFFECTIVE),
    ("edge_2100_12_31_2330", EFFECTIVE),
}


class NotCoveredReport(UserWarning):
    """Lists fixture fields that are not compared here (delegated to T105 / T106)."""


def _covered_literals() -> list[tuple[str, str, str, str]]:
    cases = sexagenary_cases()
    return [lit for lit in LITERALS if cases[lit[0]][lit[1]] != NOT_COVERED]


def test_fixture_was_built_from_the_material_versions_of_these_literals() -> None:
    materials = {
        item["file"]: item
        for item in load_provenance("sexagenary_cases.csv")["materials"]
    }
    for path, expected_version in MATERIAL_VERSIONS.items():
        assert path in materials, f"fixture provenance does not record {path}"
        assert materials[path]["version"] == expected_version, (
            f"{path}: fixture built from version {materials[path]['version']!r}, "
            f"literals written for {expected_version!r}. Re-check material and fixture "
            "first (constitution 開發流程與品質關卡 7; plan R16)."
        )
        assert len(materials[path]["git_blob_sha1"]) == 40


def test_every_literal_case_exists_in_the_fixture() -> None:
    cases = sexagenary_cases()
    missing = sorted({case_id for case_id, *_ in LITERALS if case_id not in cases})
    assert missing == []


@pytest.mark.parametrize(
    ("case_id", "field", "expected", "source"),
    _covered_literals(),
    ids=[f"{lit[0]}-{lit[1]}" for lit in _covered_literals()],
)
def test_material_literal_matches_independent_fixture(
    case_id: str, field: str, expected: str, source: str
) -> None:
    actual = sexagenary_cases()[case_id][field]
    assert actual == expected, (
        f"⛔ T049b: {case_id}.{field}: material {expected!r} ({source}) vs 寿星 "
        f"{actual!r}. Stop and report to the project owner; do not edit either side."
    )


def test_not_covered_literals_are_reported_not_passed() -> None:
    cases = sexagenary_cases()
    not_covered = {
        (case_id, field)
        for case_id, field, *_ in LITERALS
        if cases[case_id][field] == NOT_COVERED
    }
    assert not_covered == EXPECTED_NOT_COVERED_LITERALS, (
        "material literals the 寿星 fixture cannot express changed; update R-13 and "
        f"the T105/T106 literal coverage first: {sorted(not_covered)}"
    )
    for case_id, field in sorted(not_covered):
        expected = next(e for c, f, e, _ in LITERALS if (c, f) == (case_id, field))
        warnings.warn(
            NotCoveredReport(
                f"T049b not compared (fixture not_covered): {case_id}.{field}, "
                f"material expects {expected!r}; covered by T105/T106 literals"
            ),
            stacklevel=1,
        )


def test_all_not_covered_cells_are_documented() -> None:
    cells = {
        (case_id, field)
        for case_id, row in sexagenary_cases().items()
        for field, value in row.items()
        if value == NOT_COVERED
    }
    assert cells == EXPECTED_NOT_COVERED_CELLS, f"undocumented not_covered: {cells}"
    for case_id, field in sorted(cells - EXPECTED_NOT_COVERED_LITERALS):
        warnings.warn(
            NotCoveredReport(
                f"T049b fixture cell not_covered without material literal: "
                f"{case_id}.{field}; covered by T105/T106 literals"
            ),
            stacklevel=1,
        )


@pytest.mark.parametrize(
    ("case_id", "transition_in_window"),
    [
        ("us3_3_jie_in_chen", True),
        ("us3_3_no_jie_chen", False),
        ("us3_5_jie_day", True),
    ],
)
def test_window_cases_split_exactly_where_the_spec_says(
    case_id: str, transition_in_window: bool
) -> None:
    """spec US3 #3 / #5: candidates differ iff a jie falls inside the window."""
    cases = sexagenary_cases()
    start, end = cases[f"{case_id}@start"], cases[f"{case_id}@end"]
    assert (start[MONTH] != end[MONTH]) is transition_in_window
    if not transition_in_window:
        assert start[Y_LICHUN] == end[Y_LICHUN]
        assert (start[DAY], start[HOUR]) == (end[DAY], end[HOUR])
