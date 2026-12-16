"""T103: sexagenary rules — 60 甲子, 五虎遁, 五鼠遁, day anchor, year pillar (US2).

FR-015–FR-018; data-model §0, §2.7; ba-zi-kai-fa-zi-liao-gui-ge-shu.md §5.1, §6.3–§6.6.

Every expected value is a literal table copied from the material, never produced by the
code under test:

- the 60 甲子 in material order (§5.1; 甲子 = 0 … 癸亥 = 59);
- 五虎遁 (§6.4): the 12 month pillars of each of the 10 year stems, 寅 month first;
- 五鼠遁 (§6.6): the 12 hour pillars of each of the 10 day stems, 子 hour first;
- day anchors 1949-10-01 = 甲子 (0) and 2000-01-01 = 戊午 (54) (§6.5, FR-017);
- year pillars 1984 = 甲子 (0) and 2024 = 甲辰 (40) after 立春 (§6.3).

Labels are turned into stem / branch / index numbers with the literal tables below only.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Final

import pytest

from hbof.calendar import GanZhi
from hbof.calendar.domain.sexagenary import (
    day_ganzhi,
    ganzhi_of,
    hour_ganzhi,
    month_ganzhi,
    year_ganzhi,
    yin_month_stem,
    zi_hour_stem,
)

STEMS: Final = "甲乙丙丁戊己庚辛壬癸"
BRANCHES: Final = "子丑寅卯辰巳午未申酉戌亥"

#: ba-zi-kai-fa-zi-liao-gui-ge-shu.md §5.1, copied verbatim (甲子 = 0).
SIXTY: Final = (
    "甲子 乙丑 丙寅 丁卯 戊辰 己巳 庚午 辛未 壬申 癸酉 "
    "甲戌 乙亥 丙子 丁丑 戊寅 己卯 庚辰 辛巳 壬午 癸未 "
    "甲申 乙酉 丙戌 丁亥 戊子 己丑 庚寅 辛卯 壬辰 癸巳 "
    "甲午 乙未 丙申 丁酉 戊戌 己亥 庚子 辛丑 壬寅 癸卯 "
    "甲辰 乙巳 丙午 丁未 戊申 己酉 庚戌 辛亥 壬子 癸丑 "
    "甲寅 乙卯 丙辰 丁巳 戊午 己未 庚申 辛酉 壬戌 癸亥"
).split()


def gz(label: str) -> GanZhi:
    """The expected pair of a two-character label, from the literal tables only."""
    return GanZhi(
        stem=STEMS.index(label[0]),
        branch=BRANCHES.index(label[1]),
        index=SIXTY.index(label),
    )


#: 五虎遁 (§6.4): year stem -> month pillars of 寅 卯 辰 巳 午 未 申 酉 戌 亥 子 丑.
FIVE_TIGERS: Final = {
    "甲": "丙寅 丁卯 戊辰 己巳 庚午 辛未 壬申 癸酉 甲戌 乙亥 丙子 丁丑",
    "己": "丙寅 丁卯 戊辰 己巳 庚午 辛未 壬申 癸酉 甲戌 乙亥 丙子 丁丑",
    "乙": "戊寅 己卯 庚辰 辛巳 壬午 癸未 甲申 乙酉 丙戌 丁亥 戊子 己丑",
    "庚": "戊寅 己卯 庚辰 辛巳 壬午 癸未 甲申 乙酉 丙戌 丁亥 戊子 己丑",
    "丙": "庚寅 辛卯 壬辰 癸巳 甲午 乙未 丙申 丁酉 戊戌 己亥 庚子 辛丑",
    "辛": "庚寅 辛卯 壬辰 癸巳 甲午 乙未 丙申 丁酉 戊戌 己亥 庚子 辛丑",
    "丁": "壬寅 癸卯 甲辰 乙巳 丙午 丁未 戊申 己酉 庚戌 辛亥 壬子 癸丑",
    "壬": "壬寅 癸卯 甲辰 乙巳 丙午 丁未 戊申 己酉 庚戌 辛亥 壬子 癸丑",
    "戊": "甲寅 乙卯 丙辰 丁巳 戊午 己未 庚申 辛酉 壬戌 癸亥 甲子 乙丑",
    "癸": "甲寅 乙卯 丙辰 丁巳 戊午 己未 庚申 辛酉 壬戌 癸亥 甲子 乙丑",
}
MONTH_ORDER: Final = "寅卯辰巳午未申酉戌亥子丑"

#: 五鼠遁 (§6.6): day stem -> hour pillars of 子 丑 寅 … 亥.
FIVE_RATS: Final = {
    "甲": "甲子 乙丑 丙寅 丁卯 戊辰 己巳 庚午 辛未 壬申 癸酉 甲戌 乙亥",
    "己": "甲子 乙丑 丙寅 丁卯 戊辰 己巳 庚午 辛未 壬申 癸酉 甲戌 乙亥",
    "乙": "丙子 丁丑 戊寅 己卯 庚辰 辛巳 壬午 癸未 甲申 乙酉 丙戌 丁亥",
    "庚": "丙子 丁丑 戊寅 己卯 庚辰 辛巳 壬午 癸未 甲申 乙酉 丙戌 丁亥",
    "丙": "戊子 己丑 庚寅 辛卯 壬辰 癸巳 甲午 乙未 丙申 丁酉 戊戌 己亥",
    "辛": "戊子 己丑 庚寅 辛卯 壬辰 癸巳 甲午 乙未 丙申 丁酉 戊戌 己亥",
    "丁": "庚子 辛丑 壬寅 癸卯 甲辰 乙巳 丙午 丁未 戊申 己酉 庚戌 辛亥",
    "壬": "庚子 辛丑 壬寅 癸卯 甲辰 乙巳 丙午 丁未 戊申 己酉 庚戌 辛亥",
    "戊": "壬子 癸丑 甲寅 乙卯 丙辰 丁巳 戊午 己未 庚申 辛酉 壬戌 癸亥",
    "癸": "壬子 癸丑 甲寅 乙卯 丙辰 丁巳 戊午 己未 庚申 辛酉 壬戌 癸亥",
}

#: 寅月干 (§6.4) and 子時干 (§6.6) by stem.
YIN_MONTH_STEM: Final = dict(
    zip("甲乙丙丁戊己庚辛壬癸", "丙戊庚壬甲丙戊庚壬甲", strict=True)
)
ZI_HOUR_STEM: Final = dict(
    zip("甲乙丙丁戊己庚辛壬癸", "甲丙戊庚壬甲丙戊庚壬", strict=True)
)


# --- 60 甲子 --------------------------------------------------------------------------


def test_the_literal_table_has_sixty_distinct_pairs() -> None:
    assert len(SIXTY) == 60
    assert len(set(SIXTY)) == 60
    assert SIXTY[0] == "甲子"
    assert SIXTY[54] == "戊午"
    assert SIXTY[59] == "癸亥"


@pytest.mark.parametrize(("index", "label"), list(enumerate(SIXTY)))
def test_ganzhi_of_stem_and_branch_is_the_sixty_cycle(index: int, label: str) -> None:
    result = ganzhi_of(STEMS.index(label[0]), BRANCHES.index(label[1]))
    assert result == gz(label)
    assert result.index == index


@pytest.mark.parametrize(("stem", "branch"), [(0, 1), (1, 0), (9, 2), (4, 11)])
def test_ganzhi_of_rejects_a_pair_of_different_parity(stem: int, branch: int) -> None:
    with pytest.raises(ValueError, match="parity"):
        ganzhi_of(stem, branch)


@pytest.mark.parametrize(("stem", "branch"), [(-1, 0), (10, 0), (0, -2), (0, 12)])
def test_ganzhi_of_rejects_out_of_range_numbers(stem: int, branch: int) -> None:
    with pytest.raises(ValueError, match="range"):
        ganzhi_of(stem, branch)


def test_ganzhi_of_rejects_bool() -> None:
    with pytest.raises(TypeError):
        ganzhi_of(True, 0)
    with pytest.raises(TypeError):
        ganzhi_of(0, False)


# --- Year pillar (§6.3) ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("year", "label"),
    [
        (1984, "甲子"),  # §6.3 verification
        (2024, "甲辰"),  # §6.3 verification
        (2023, "癸卯"),  # §19 case 4 year pillar
        (1990, "庚午"),  # §19 case 1 year pillar
        (1999, "己卯"),  # §19 case 6 year pillar (2000-01-01 is before 立春 2000)
        (1899, "己亥"),  # spec Edge Cases: 1900-01-01 lies before 立春 1900
        (2100, "庚申"),  # sexagenary_cases.csv edge_2100_12_31_2330
        (2025, "乙巳"),  # li-fa-he-xin.md §8.3 (lunar year 2025)
    ],
)
def test_year_ganzhi(year: int, label: str) -> None:
    assert year_ganzhi(year) == gz(label)


def test_year_ganzhi_cycles_every_sixty_years() -> None:
    for year in range(1899, 2102):
        assert year_ganzhi(year + 60) == year_ganzhi(year)
        assert year_ganzhi(year + 1).index == (year_ganzhi(year).index + 1) % 60


def test_year_ganzhi_rejects_bool() -> None:
    with pytest.raises(TypeError):
        year_ganzhi(True)


# --- 五虎遁 (§6.4, FR-016) ------------------------------------------------------------


@pytest.mark.parametrize(("stem_label", "yin_label"), list(YIN_MONTH_STEM.items()))
def test_yin_month_stem(stem_label: str, yin_label: str) -> None:
    assert yin_month_stem(STEMS.index(stem_label)) == STEMS.index(yin_label)


@pytest.mark.parametrize("year_stem", list(FIVE_TIGERS))
def test_five_tigers_full_table(year_stem: str) -> None:
    expected = FIVE_TIGERS[year_stem].split()
    for month_label, pillar in zip(MONTH_ORDER, expected, strict=True):
        assert pillar[1] == month_label  # the literal row is in 寅 … 丑 order
        result = month_ganzhi(STEMS.index(year_stem), BRANCHES.index(month_label))
        assert result == gz(pillar), (year_stem, month_label)


def test_month_ganzhi_rejects_bad_arguments() -> None:
    with pytest.raises(ValueError, match="range"):
        month_ganzhi(10, 2)
    with pytest.raises(ValueError, match="range"):
        month_ganzhi(0, 12)
    with pytest.raises(TypeError):
        month_ganzhi(True, 2)


# --- Day pillar (§6.5, FR-017) --------------------------------------------------------


@pytest.mark.parametrize(
    ("civil", "label"),
    [
        (date(1949, 10, 1), "甲子"),  # anchor (FR-017)
        (date(2000, 1, 1), "戊午"),  # verification (FR-017)
        (date(1949, 9, 30), "癸亥"),  # the day before the anchor
        (date(1949, 10, 2), "乙丑"),  # the day after the anchor
        (date(1949, 11, 30), "甲子"),  # anchor + 60 days
        (date(2024, 2, 3), "丁酉"),  # §19 case 4
        (date(2024, 2, 10), "甲辰"),  # §19 case 2
        (date(2024, 2, 11), "乙巳"),  # §19 case 3 (late zi advanced into 02-11)
        (date(1990, 5, 15), "庚辰"),  # §19 case 1
        (date(1900, 1, 1), "甲戌"),  # sexagenary_cases.csv edge_1900_01_01
        (date(2101, 1, 1), "戊申"),  # sexagenary_cases.csv edge_2100_12_31_2330
    ],
)
def test_day_ganzhi(civil: date, label: str) -> None:
    assert day_ganzhi(civil) == gz(label)


def test_day_ganzhi_counts_days_continuously() -> None:
    day = date(1899, 12, 1)
    previous = day_ganzhi(day)
    while day < date(2101, 1, 31):
        day += timedelta(days=1)
        current = day_ganzhi(day)
        assert current.index == (previous.index + 1) % 60
        previous = current


# --- 五鼠遁 (§6.6, FR-018) ------------------------------------------------------------


@pytest.mark.parametrize(("stem_label", "zi_label"), list(ZI_HOUR_STEM.items()))
def test_zi_hour_stem(stem_label: str, zi_label: str) -> None:
    assert zi_hour_stem(STEMS.index(stem_label)) == STEMS.index(zi_label)


@pytest.mark.parametrize("day_stem", list(FIVE_RATS))
def test_five_rats_full_table(day_stem: str) -> None:
    expected = FIVE_RATS[day_stem].split()
    for branch, pillar in enumerate(expected):
        assert pillar[1] == BRANCHES[branch]  # the literal row is in 子 … 亥 order
        result = hour_ganzhi(STEMS.index(day_stem), branch)
        assert result == gz(pillar), (day_stem, BRANCHES[branch])


def test_hour_ganzhi_rejects_bad_arguments() -> None:
    with pytest.raises(ValueError, match="range"):
        hour_ganzhi(-1, 0)
    with pytest.raises(ValueError, match="range"):
        hour_ganzhi(0, 12)
    with pytest.raises(TypeError):
        hour_ganzhi(0, True)
    with pytest.raises(TypeError):
        zi_hour_stem(False)
    with pytest.raises(TypeError):
        yin_month_stem(True)
