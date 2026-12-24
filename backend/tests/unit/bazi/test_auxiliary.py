"""T194：胎元、胎息、命宮、身宮的純函式（FR-070、FR-071、FR-073；US8 #1）。

追溯：data-model §2.30；research R-23；素材 2.5.0 §6.9、§19.0。

- 命宮、身宮 720 組以 `_palace_hand_count`（逐宮數）為預期值；胎元、胎息以字面量對照表。
- 中氣邊界與不可判定的次序：交接時刻由 001 取得，當作受測函式的輸入，不當作預期值；
  出生時刻以「交接時刻加減分鐘」構造，預期值由構造方式直接得知。
"""

from __future__ import annotations

import ast
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from itertools import product
from pathlib import Path
from typing import Final

import pytest

from hbof.bazi import AuxiliaryPillarRule, AuxiliaryPillars, UndeterminedReason
from hbof.bazi.domain.auxiliary import (
    build_auxiliary_pillars,
    palace_pillars,
    tai_xi,
    tai_yuan,
)
from hbof.bazi.domain.codes import PillarPosition
from hbof.bazi.domain.models import UndeterminedField
from hbof.calendar import (
    CalendarService,
    DataQualityGrade,
    GanZhi,
    JieInterval,
    LimitationCode,
    MomentInstant,
    SolarTermCode,
    ganzhi_of,
)
from tests.reference._fixtures import ganzhi_index
from tests.unit.bazi import _palace_hand_count as hand

STEMS: Final = "甲乙丙丁戊己庚辛壬癸"
BRANCHES: Final = "子丑寅卯辰巳午未申酉戌亥"
SENSITIVITY_WINDOW_MINUTES: Final = 30


def _gz(label: str) -> GanZhi:
    return ganzhi_of(STEMS.index(label[0]), BRANCHES.index(label[1]))


def _label(ganzhi: GanZhi) -> str:
    label = STEMS[ganzhi.stem] + BRANCHES[ganzhi.branch]
    assert ganzhi.index == ganzhi_index(label)
    return label


SIXTY: Final = tuple(
    stem + branch
    for stem, branch in product(STEMS, BRANCHES)
    if (stem in "甲丙戊庚壬") == (branch in "子寅辰午申戌")
)

# --- 命宮、身宮 -----------------------------------------------------------------------


def _palace_labels(year_stem: str, palace_month: str, hour: str) -> tuple[str, ...]:
    ming_gong, shen_gong = palace_pillars(
        year_stem=STEMS.index(year_stem),
        palace_month_branch=BRANCHES.index(palace_month),
        hour_branch=BRANCHES.index(hour),
    )
    assert ming_gong.rule_code is AuxiliaryPillarRule.MING_GONG_ZHONGQI
    assert shen_gong.modern.rule_code is AuxiliaryPillarRule.SHEN_GONG_MODERN_ZHONGQI
    assert (
        shen_gong.classical.rule_code
        is AuxiliaryPillarRule.SHEN_GONG_CLASSICAL_OPPOSITE
    )
    return tuple(
        _label(pillar.ganzhi)
        for pillar in (ming_gong, shen_gong.modern, shen_gong.classical)
    )


def test_hand_count_uses_no_modulus_and_no_product_code() -> None:
    tree = ast.parse(Path(hand.__file__).read_text(encoding="utf-8"))
    nodes = list(ast.walk(tree))
    assert not any(isinstance(node, ast.Mod | ast.FloorDiv) for node in nodes)
    imported = {
        name
        for node in nodes
        for name in (
            [alias.name for alias in node.names]
            if isinstance(node, ast.Import)
            else [node.module]
            if isinstance(node, ast.ImportFrom)
            else []
        )
    }
    assert imported == {"__future__", "typing"}


# 甲己、乙庚、丙辛、丁壬、戊癸各取一干即涵蓋五種起法。
@pytest.mark.parametrize("year_stem", "甲乙丙丁戊")
def test_palaces_match_the_hand_count(year_stem: str) -> None:
    compared = 0
    for palace_month, hour in product(BRANCHES, BRANCHES):
        expected = tuple(
            hand.palace_ganzhi(year_stem, branch(palace_month, hour))
            for branch in (
                hand.ming_gong_branch,
                hand.shen_gong_modern_branch,
                hand.shen_gong_classical_branch,
            )
        )
        assert _palace_labels(year_stem, palace_month, hour) == expected, (
            year_stem,
            palace_month,
            hour,
        )
        compared += 1
    assert compared == 144


@pytest.mark.parametrize(
    ("first", "second"), [("甲", "己"), ("乙", "庚"), ("丙", "辛"), ("丁", "壬")]
)
def test_combined_year_stems_share_the_palace_stems(first: str, second: str) -> None:
    assert _palace_labels(first, "寅", "子") == _palace_labels(second, "寅", "子")


@pytest.mark.parametrize(
    ("year_stem", "palace_month", "hour", "expected"),
    [
        pytest.param("甲", "辰", "戌", "丁卯", id="三命通會-甲子年三月戌時"),
        pytest.param("甲", "辰", "酉", "戊辰", id="俞曲園例-甲子年三月酉時"),
        # 十二月（丑）過大寒，定宮月為寅。
        pytest.param("丙", "寅", "申", "乙未", id="命理探源-丙午年十二月過大寒申時"),
    ],
)
def test_classical_ming_gong_examples(
    year_stem: str, palace_month: str, hour: str, expected: str
) -> None:
    assert _palace_labels(year_stem, palace_month, hour)[0] == expected


def test_classical_ming_gong_example_with_the_branch_only() -> None:
    """《淵海子平》四月寅時，命宮在戌；原文沒有年干，任一年干的宮支都相同。"""
    assert {_palace_labels(stem, "巳", "寅")[0][1] for stem in STEMS} == {"戌"}


# --- 胎元、胎息 -----------------------------------------------------------------------

STEM_AFTER: Final = {
    "甲": "乙",
    "乙": "丙",
    "丙": "丁",
    "丁": "戊",
    "戊": "己",
    "己": "庚",
    "庚": "辛",
    "辛": "壬",
    "壬": "癸",
    "癸": "甲",
}
THIRD_BRANCH_AFTER: Final = {
    "子": "卯",
    "丑": "辰",
    "寅": "巳",
    "卯": "午",
    "辰": "未",
    "巳": "申",
    "午": "酉",
    "未": "戌",
    "申": "亥",
    "酉": "子",
    "戌": "丑",
    "亥": "寅",
}
STEM_COMBINATION: Final = {
    "甲": "己",
    "乙": "庚",
    "丙": "辛",
    "丁": "壬",
    "戊": "癸",
    "己": "甲",
    "庚": "乙",
    "辛": "丙",
    "壬": "丁",
    "癸": "戊",
}
BRANCH_COMBINATION: Final = {
    "子": "丑",
    "丑": "子",
    "寅": "亥",
    "卯": "戌",
    "辰": "酉",
    "巳": "申",
    "午": "未",
    "未": "午",
    "申": "巳",
    "酉": "辰",
    "戌": "卯",
    "亥": "寅",
}


def test_sixty_pillars_are_all_covered() -> None:
    assert len(SIXTY) == len(set(SIXTY)) == 60


@pytest.mark.parametrize("month", SIXTY)
def test_tai_yuan_of_every_month_pillar(month: str) -> None:
    found = tai_yuan(_gz(month))
    assert _label(found.ganzhi) == STEM_AFTER[month[0]] + THIRD_BRANCH_AFTER[month[1]]
    assert found.rule_code is AuxiliaryPillarRule.TAI_YUAN_MONTH_STEM1_BRANCH3


@pytest.mark.parametrize("day", SIXTY)
def test_tai_xi_of_every_day_pillar(day: str) -> None:
    found = tai_xi(_gz(day))
    assert _label(found.ganzhi) == (
        STEM_COMBINATION[day[0]] + BRANCH_COMBINATION[day[1]]
    )
    assert found.rule_code is AuxiliaryPillarRule.TAI_XI_DAY_COMBINATION


@pytest.mark.parametrize(("month", "expected"), [("己巳", "庚申"), ("壬午", "癸酉")])
def test_classical_tai_yuan_examples(month: str, expected: str) -> None:
    """《命理探源》己巳月、壬午月。"""
    assert _label(tai_yuan(_gz(month)).ganzhi) == expected


def test_classical_tai_xi_example() -> None:
    """《命理探源》甲子日。"""
    assert _label(tai_xi(_gz("甲子")).ganzhi) == "己丑"


# --- 定宮月、接近中氣、不可判定 -------------------------------------------------------


@pytest.fixture(scope="module")
def chen_month(calendar_service: CalendarService) -> JieInterval:
    """1988 年清明到立夏；區間內的中氣為穀雨。"""
    interval = calendar_service.jie_interval_at(datetime(1988, 4, 25, tzinfo=UTC))
    assert interval.month_branch == BRANCHES.index("辰")
    assert interval.zhongqi.code is SolarTermCode.GUYU
    return interval


def _instants(first_utc: datetime, count: int = 1) -> tuple[MomentInstant, ...]:
    """UTC+8 時區中連續的真實分鐘。"""
    return tuple(
        MomentInstant(
            instant_utc=minute,
            clock_local=(minute + timedelta(hours=8)).replace(tzinfo=None),
        )
        for minute in (first_utc + timedelta(minutes=k) for k in range(count))
    )


def _build(
    interval: JieInterval,
    instants: tuple[MomentInstant, ...],
    *,
    month: str | None = "丙辰",
    day: str | None = "庚戌",
    hour: str | None = "己卯",
    lichun_year: str | None = "戊辰",
    grade: DataQualityGrade = DataQualityGrade.A,
    upstream_codes: Mapping[PillarPosition, LimitationCode | None] | None = None,
) -> tuple[AuxiliaryPillars, tuple[UndeterminedField, ...]]:
    return build_auxiliary_pillars(
        month=None if month is None else _gz(month),
        day=None if day is None else _gz(day),
        hour=None if hour is None else _gz(hour),
        upstream_codes=upstream_codes or {},
        lichun_year_pillar=None if lichun_year is None else _gz(lichun_year),
        instants=instants,
        grade=grade,
        sensitivity_window_minutes=SENSITIVITY_WINDOW_MINUTES,
        jie_interval_at=lambda _: interval,
        clock_local_at=lambda instant: instant.astimezone(),
    )


@pytest.mark.parametrize(
    ("minutes_from_zhongqi", "is_after", "distance", "is_near"),
    [
        (-31, False, 31, False),
        (-30, False, 30, True),
        (-29, False, 29, True),
        (0, True, 0, True),
        (29, True, 29, True),
        (30, True, 30, True),
        (31, True, 31, False),
    ],
)
def test_palace_month_and_nearness_around_the_zhongqi(
    chen_month: JieInterval,
    minutes_from_zhongqi: int,
    is_after: bool,
    distance: int,
    is_near: bool,
) -> None:
    birth = chen_month.zhongqi.instant_utc + timedelta(minutes=minutes_from_zhongqi)
    auxiliary, fields = _build(chen_month, _instants(birth))
    assert fields == ()
    assert auxiliary.palace_candidates is None
    assert auxiliary.palaces is not None
    basis = auxiliary.palaces.basis
    assert basis.is_after_zhongqi is is_after
    # 未過穀雨為辰（4），恰為交接分鐘起為巳（5）。
    assert basis.palace_month_branch == (5 if is_after else 4)
    assert basis.zhongqi == chen_month.zhongqi
    assert basis.zhongqi_distance_minutes == distance
    assert basis.is_near_zhongqi is is_near
    assert (basis.year_stem, basis.hour_branch) == (4, 3)  # 戊、卯


def test_palace_month_after_the_last_branch_is_the_first(
    calendar_service: CalendarService,
) -> None:
    """亥月過小雪，定宮月為子。"""
    interval = calendar_service.jie_interval_at(datetime(1988, 11, 25, tzinfo=UTC))
    assert interval.zhongqi.code is SolarTermCode.XIAOXUE
    auxiliary, _ = _build(interval, _instants(interval.zhongqi.instant_utc))
    assert auxiliary.palaces is not None
    assert auxiliary.palaces.basis.palace_month_branch == 0


@pytest.mark.parametrize("first_minute", [-120, 0, 5])
def test_grade_b_has_no_distance_and_is_never_near(
    chen_month: JieInterval, first_minute: int
) -> None:
    """兩小時都在中氣的同一側；交接分鐘本身算已過。"""
    start = chen_month.zhongqi.instant_utc + timedelta(minutes=first_minute)
    auxiliary, fields = _build(
        chen_month, _instants(start, 120), grade=DataQualityGrade.B
    )
    assert fields == ()
    assert auxiliary.palaces is not None
    basis = auxiliary.palaces.basis
    assert basis.is_after_zhongqi is (first_minute >= 0)
    assert basis.zhongqi_distance_minutes is None
    assert basis.is_near_zhongqi is False


HOUR_UNKNOWN: Final = {PillarPosition.HOUR: LimitationCode.HOUR_UNKNOWN}


@pytest.mark.parametrize(
    ("missing", "reason", "upstream_code"),
    [
        (
            ("hour", "month", "lichun_year"),
            UndeterminedReason.HOUR_PILLAR_UNDETERMINED,
            LimitationCode.HOUR_UNKNOWN,
        ),
        (
            ("hour",),
            UndeterminedReason.HOUR_PILLAR_UNDETERMINED,
            LimitationCode.HOUR_UNKNOWN,
        ),
        (("month", "lichun_year"), UndeterminedReason.JIE_UNDETERMINED, None),
        (("month",), UndeterminedReason.JIE_UNDETERMINED, None),
        (("lichun_year",), UndeterminedReason.LICHUN_YEAR_UNDETERMINED, None),
        (
            (),
            UndeterminedReason.ZHONGQI_WITHIN_WINDOW,
            LimitationCode.MINUTE_UNKNOWN,
        ),
    ],
)
def test_palaces_list_the_first_reason_only(
    chen_month: JieInterval,
    missing: tuple[str, ...],
    reason: UndeterminedReason,
    upstream_code: LimitationCode | None,
) -> None:
    """每組時段都跨過中氣，所以排在前面的原因必須先成立。"""
    start = chen_month.zhongqi.instant_utc - timedelta(minutes=60)
    auxiliary, fields = _build(
        chen_month,
        _instants(start, 120),
        month=None if "month" in missing else "丙辰",
        hour=None if "hour" in missing else "己卯",
        lichun_year=None if "lichun_year" in missing else "戊辰",
        grade=DataQualityGrade.B,
        upstream_codes=HOUR_UNKNOWN if "hour" in missing else None,
    )
    assert auxiliary.palaces is None
    assert [f for f in fields if f.path == "/auxiliary_pillars/palaces"] == [
        UndeterminedField("/auxiliary_pillars/palaces", reason, upstream_code)
    ]
    assert (auxiliary.palace_candidates is not None) is (
        reason is UndeterminedReason.ZHONGQI_WITHIN_WINDOW
    )


def test_missing_month_and_day_pillars_leave_tai_yuan_and_tai_xi_null(
    chen_month: JieInterval,
) -> None:
    auxiliary, fields = _build(
        chen_month,
        _instants(chen_month.zhongqi.instant_utc),
        month=None,
        day=None,
        upstream_codes={PillarPosition.DAY: LimitationCode.HOUR_UNKNOWN},
    )
    assert auxiliary == AuxiliaryPillars(
        tai_yuan=None, tai_xi=None, palaces=None, palace_candidates=None
    )
    assert fields == (
        UndeterminedField(
            "/auxiliary_pillars/tai_yuan", UndeterminedReason.JIE_UNDETERMINED, None
        ),
        UndeterminedField(
            "/auxiliary_pillars/tai_xi",
            UndeterminedReason.DAY_PILLAR_UNDETERMINED,
            LimitationCode.HOUR_UNKNOWN,
        ),
        UndeterminedField(
            "/auxiliary_pillars/palaces", UndeterminedReason.JIE_UNDETERMINED, None
        ),
    )
