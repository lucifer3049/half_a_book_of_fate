"""T015: `ganzhi_offset(gz, steps)` — the public sexagenary step tool (OD-01).

Feature 002 FR-033; research R-02; Feature 002 contracts/python-interface.md §7.1;
001 contracts/python-interface.md §3「OD-01 擴充」.

`ganzhi_offset` moves a pair by `steps` along the 60 甲子 cycle:
`(gz.index + steps) mod 60`. It is pure arithmetic on the cycle number, so the result
may lie outside 1900–2100 (大運 and 流年 past 2100).

Every expected value comes from the literal 60 甲子 sequence below, copied verbatim
from `專案素材/ba-zi-kai-fa-zi-liao-gui-ge-shu.md` (version 2.5.0) §5.1「六十甲子」
(the tasks text says §5.2; in material 2.5.0 the sequence is in §5.1 and §5.2 is
納音). Labels become stem / branch / index numbers through the literal tables only,
never through `ganzhi_of` or `GanZhi.from_index`.
"""

from __future__ import annotations

from typing import Final

import pytest

import hbof.calendar
from hbof.calendar import GanZhi, ganzhi_offset
from hbof.calendar.domain import sexagenary

STEMS: Final = "甲乙丙丁戊己庚辛壬癸"
BRANCHES: Final = "子丑寅卯辰巳午未申酉戌亥"

#: ba-zi-kai-fa-zi-liao-gui-ge-shu.md 2.5.0 §5.1, copied verbatim (甲子 = 0 … 癸亥 = 59)
#: — the material's own 、-separated list.
SIXTY: Final = (
    "甲子、乙丑、丙寅、丁卯、戊辰、己巳、庚午、辛未、壬申、癸酉、"
    "甲戌、乙亥、丙子、丁丑、戊寅、己卯、庚辰、辛巳、壬午、癸未、"
    "甲申、乙酉、丙戌、丁亥、戊子、己丑、庚寅、辛卯、壬辰、癸巳、"
    "甲午、乙未、丙申、丁酉、戊戌、己亥、庚子、辛丑、壬寅、癸卯、"
    "甲辰、乙巳、丙午、丁未、戊申、己酉、庚戌、辛亥、壬子、癸丑、"
    "甲寅、乙卯、丙辰、丁巳、戊午、己未、庚申、辛酉、壬戌、癸亥"
).split("、")


def gz(label: str) -> GanZhi:
    """The pair of a two-character label, from the literal tables only."""
    return GanZhi(
        stem=STEMS.index(label[0]),
        branch=BRANCHES.index(label[1]),
        index=SIXTY.index(label),
    )


def test_the_literal_cycle_is_complete() -> None:
    assert len(SIXTY) == len(set(SIXTY)) == 60
    assert (SIXTY[0], SIXTY[59]) == ("甲子", "癸亥")


# (start, steps, expected), every expected label read off the literal sequence.
CASES: Final = (
    ("甲子", 0, "甲子"),
    ("甲子", 1, "乙丑"),
    ("甲子", -1, "癸亥"),
    ("甲子", 59, "癸亥"),
    ("甲子", -59, "乙丑"),
    ("甲子", 60, "甲子"),
    ("甲子", -60, "甲子"),
    ("甲子", 61, "乙丑"),
    ("甲子", -61, "癸亥"),
    ("甲子", 600, "甲子"),
    ("甲子", -600, "甲子"),
    ("癸亥", 1, "甲子"),
    ("癸亥", -1, "壬戌"),
    ("癸亥", 0, "癸亥"),
    ("癸亥", 59, "壬戌"),
    ("癸亥", -59, "甲子"),
    ("癸亥", 60, "癸亥"),
    ("癸亥", -60, "癸亥"),
    ("癸亥", 61, "甲子"),
    ("癸亥", -61, "壬戌"),
    ("癸亥", 600, "癸亥"),
    ("癸亥", -600, "癸亥"),
    ("丙寅", 1, "丁卯"),
    ("丙寅", -1, "乙丑"),
    ("丙寅", 59, "乙丑"),
    ("丙寅", -59, "丁卯"),
    ("丙寅", 61, "丁卯"),
    ("丙寅", -61, "乙丑"),
    ("甲辰", 10, "甲寅"),
    ("甲辰", 20, "甲子"),
    ("甲辰", -40, "甲子"),
    ("己巳", 7, "丙子"),
    ("己巳", -7, "壬戌"),
    ("壬寅", 25, "丁卯"),
)


@pytest.mark.parametrize(("start", "steps", "expected"), CASES)
def test_offset_against_the_literal_cycle(
    start: str, steps: int, expected: str
) -> None:
    assert ganzhi_offset(gz(start), steps) == gz(expected)


def test_jiazi_minus_one_is_guihai() -> None:
    assert ganzhi_offset(gz("甲子"), -1) == gz("癸亥")


@pytest.mark.parametrize("steps", [0, 1, -1, 59, -59, 60, -60, 61, -61, 600, -600])
def test_every_pair_follows_the_literal_cycle_mod_60(steps: int) -> None:
    # Position arithmetic on the literal list stands for "mod 60" (expected side only).
    for position, label in enumerate(SIXTY):
        expected = SIXTY[(position + steps) % 60]
        assert ganzhi_offset(gz(label), steps) == gz(expected), (label, steps)


def test_result_is_a_ganzhi_with_matching_parts() -> None:
    result = ganzhi_offset(gz("戊午"), 1)
    assert isinstance(result, GanZhi)
    assert (result.stem, result.branch, result.index) == (5, 7, 55)  # 己未


def test_large_steps_are_plain_cycle_arithmetic() -> None:
    # Pure sequence-number arithmetic, not bounded to 1900–2100: 100 cycles and more.
    assert ganzhi_offset(gz("甲子"), 6000) == gz("甲子")
    assert ganzhi_offset(gz("甲子"), 6001) == gz("乙丑")
    assert ganzhi_offset(gz("甲子"), -6001) == gz("癸亥")
    # 2100 庚申 (material §6.3 rule, 1984 = 甲子) plus 30 years: 2130 庚寅.
    assert ganzhi_offset(gz("庚申"), 30) == gz("庚寅")
    # 1900 庚子 minus 60 years: 1840 庚子.
    assert ganzhi_offset(gz("庚子"), -60) == gz("庚子")


@pytest.mark.parametrize("steps", [True, False])
def test_bool_steps_are_rejected(steps: bool) -> None:
    with pytest.raises(TypeError):
        ganzhi_offset(gz("甲子"), steps)


@pytest.mark.parametrize("steps", [1.0, 0.0, "1", None, 1.5])
def test_non_int_steps_are_rejected(steps: object) -> None:
    with pytest.raises(TypeError):
        ganzhi_offset(gz("甲子"), steps)


def test_non_ganzhi_start_is_rejected() -> None:
    with pytest.raises(TypeError):
        ganzhi_offset(0, 1)


def test_input_pair_is_not_mutated() -> None:
    start = gz("乙丑")
    ganzhi_offset(start, 5)
    assert start == gz("乙丑")


def test_sexagenary_tools_are_the_single_implementations() -> None:
    # OD-01: the public names are the domain functions themselves (one implementation).
    exported = vars(hbof.calendar)
    assert exported.get("ganzhi_of") is sexagenary.ganzhi_of
    assert exported.get("year_ganzhi") is sexagenary.year_ganzhi
    assert exported.get("ganzhi_offset") is sexagenary.ganzhi_offset
