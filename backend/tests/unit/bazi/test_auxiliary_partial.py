"""T196：部分與候選命盤的胎元、胎息、命宮、身宮（FR-037～FR-039、FR-073；US8 #4、#5）。

追溯：data-model §2.25、§2.30；research R-23。公開入口：`BaziService.chart()`。

預期值來源（不由受測系統產生）：
- 1988-04-25：素材 §19.0 P1、P2 的胎元丁未、胎息乙卯（與時柱無關）。
- 1996 年穀雨兩側：素材 §19.0「中氣邊界」；交接時刻取自
  `zhongqi_1996_guyu_shouxing.csv`。
- 2024-02-04 申時兩張候選：tasks T196 的字面量。
- 2024 年穀雨恰在時段第一分鐘：時刻取自 `solar_terms.csv`，宮位以手推法得出。
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone
from typing import Final

import pytest

from hbof.bazi import (
    AuxiliaryPillar,
    AuxiliaryPillars,
    BaziChart,
    BaziChartInput,
    BaziChartResult,
    BaziService,
    Palaces,
    UndeterminedField,
    UndeterminedReason,
    build_bazi_service,
)
from hbof.calendar import (
    BirthMomentInput,
    CalendarRuleSettingsInput,
    CalendarService,
    DataQualityGrade,
    GregorianDateParts,
    LimitationCode,
    LunarDateParts,
    ShichenTime,
    SolarTermCode,
    UnknownTime,
)
from tests.reference._fixtures import load_rows, parse_utc
from tests.unit.bazi import _palace_hand_count as hand

STEMS: Final = "甲乙丙丁戊己庚辛壬癸"
BRANCHES: Final = "子丑寅卯辰巳午未申酉戌亥"
ROUND_18_PATHS: Final = (
    "/zodiac_branch",
    "/sun_signs",
    "/seasonal_states",
    "/month_commander",
    "/xiaoyun",
)
PALACES_HOUR_UNKNOWN: Final = UndeterminedField(
    "/auxiliary_pillars/palaces",
    UndeterminedReason.HOUR_PILLAR_UNDETERMINED,
    LimitationCode.HOUR_UNKNOWN,
)


@pytest.fixture(scope="module")
def service(calendar_service: CalendarService) -> BaziService:
    return build_bazi_service(calendar_service)


def _resolve(
    service: BaziService,
    date: tuple[int, int, int],
    time: ShichenTime | UnknownTime,
    zone: str = "Asia/Taipei",
    late_zi_day: str = "advance",
) -> BaziChartResult:
    return service.chart(
        BaziChartInput(
            moment=BirthMomentInput(
                calendar="gregorian",
                gregorian_date=GregorianDateParts(*date),
                time=time,
                timezone=zone,
                settings=CalendarRuleSettingsInput(late_zi_day=late_zi_day),
            ),
            gender="female",
        )
    )


def _single(result: BaziChartResult) -> BaziChart:
    assert result.chart is not None
    return result.chart


def _auxiliary(chart: BaziChart) -> AuxiliaryPillars:
    assert isinstance(chart.auxiliary_pillars, AuxiliaryPillars)
    return chart.auxiliary_pillars


def _label(pillar: AuxiliaryPillar | None) -> str | None:
    if pillar is None:
        return None
    return STEMS[pillar.ganzhi.stem] + BRANCHES[pillar.ganzhi.branch]


def _palace_labels(palaces: Palaces | None) -> tuple[str | None, ...]:
    assert palaces is not None
    return tuple(
        _label(pillar)
        for pillar in (
            palaces.ming_gong,
            palaces.shen_gong.modern,
            palaces.shen_gong.classical,
        )
    )


def _assert_auxiliary_fields_are_last(
    chart: BaziChart, expected: tuple[UndeterminedField, ...]
) -> None:
    """Last but for the items of round 18, which follow them (data-model §2.35)."""
    auxiliary = tuple(
        field
        for field in chart.undetermined_fields
        if field.path.startswith("/auxiliary_pillars")
    )
    assert auxiliary == expected
    before_round_18 = tuple(
        field for field in chart.undetermined_fields if field.path not in ROUND_18_PATHS
    )
    assert before_round_18[len(before_round_18) - len(expected) :] == expected
    added = chart.undetermined_fields[len(before_round_18) :]
    assert all(field.path in ROUND_18_PATHS for field in added)


@pytest.mark.parametrize("grade", [DataQualityGrade.C, DataQualityGrade.D])
def test_unknown_hour_leaves_only_the_palaces_undetermined(
    service: BaziService, grade: DataQualityGrade
) -> None:
    """US8 #4；1988-04-25 即農曆三月初十。"""
    if grade is DataQualityGrade.C:
        result = _resolve(service, (1988, 4, 25), UnknownTime())
    else:
        result = service.chart(
            BaziChartInput(
                moment=BirthMomentInput(
                    calendar="lunar",
                    lunar_date=LunarDateParts(
                        year=1988, month=3, is_leap_month=False, day=10
                    ),
                    time=UnknownTime(),
                    timezone="Asia/Taipei",
                ),
                gender="female",
            )
        )
    chart = _single(result)
    assert chart.data_quality_grade is grade
    auxiliary = _auxiliary(chart)
    assert _label(auxiliary.tai_yuan) == "丁未"
    assert _label(auxiliary.tai_xi) == "乙卯"
    assert auxiliary.palaces is None
    assert auxiliary.palace_candidates is None
    _assert_auxiliary_fields_are_last(chart, (PALACES_HOUR_UNKNOWN,))


def test_undetermined_day_pillar_leaves_tai_xi_undetermined(
    service: BaziService,
) -> None:
    """1979-08-15 台北夏令時間、時辰不詳、晚子時不換日：標準時跨兩日，日柱不可判定。

    月柱壬申（己年七月，立秋後），胎元癸亥。
    """
    chart = _single(
        _resolve(service, (1979, 8, 15), UnknownTime(), late_zi_day="no_advance")
    )
    assert chart.pillars.day is None
    upstream_code = next(
        field.upstream_code
        for field in chart.undetermined_fields
        if field.path == "/pillars/day"
    )
    auxiliary = _auxiliary(chart)
    assert _label(auxiliary.tai_yuan) == "癸亥"
    assert auxiliary.tai_xi is None
    _assert_auxiliary_fields_are_last(
        chart,
        (
            UndeterminedField(
                "/auxiliary_pillars/tai_xi",
                UndeterminedReason.DAY_PILLAR_UNDETERMINED,
                upstream_code,
            ),
            PALACES_HOUR_UNKNOWN,
        ),
    )


def test_zhongqi_within_the_window_lists_both_results(service: BaziService) -> None:
    """US8 #5；1996-04-20 寅時（03:00～04:59），穀雨在 03:10。"""
    (row,) = load_rows("zhongqi_1996_guyu_shouxing.csv")
    guyu = parse_utc(row["rounded_minute_utc"])
    assert guyu == datetime(1996, 4, 19, 19, 10, tzinfo=UTC)

    chart = _single(_resolve(service, (1996, 4, 20), ShichenTime(branch=2)))
    assert chart.data_quality_grade is DataQualityGrade.B
    assert chart.is_partial is True
    auxiliary = _auxiliary(chart)
    assert auxiliary.palaces is None
    _assert_auxiliary_fields_are_last(
        chart,
        (
            UndeterminedField(
                "/auxiliary_pillars/palaces",
                UndeterminedReason.ZHONGQI_WITHIN_WINDOW,
                LimitationCode.MINUTE_UNKNOWN,
            ),
        ),
    )
    candidates = auxiliary.palace_candidates
    assert candidates is not None
    assert candidates.transition.term_code is SolarTermCode.GUYU
    assert candidates.transition.instant_utc == guyu
    clock = candidates.transition.clock_local
    assert clock == datetime(1996, 4, 20, 3, 10, tzinfo=timezone(timedelta(hours=8)))
    assert clock.isoformat() == "1996-04-20T03:10:00+08:00"
    assert _palace_labels(candidates.before_transition) == ("己亥", "乙未", "癸巳")
    assert _palace_labels(candidates.after_transition) == ("戊戌", "丙申", "壬辰")
    for palaces, is_after, month in (
        (candidates.before_transition, False, 4),
        (candidates.after_transition, True, 5),
    ):
        assert palaces.basis.is_after_zhongqi is is_after
        assert palaces.basis.palace_month_branch == month
        assert palaces.basis.zhongqi_distance_minutes is None
        assert palaces.basis.is_near_zhongqi is False


def test_zhongqi_at_the_first_minute_is_already_passed(service: BaziService) -> None:
    """2024 年穀雨 14:00Z，在 UTC+1 恰為申時（15:00～16:59）的第一分鐘。"""
    row = next(
        row
        for row in load_rows("solar_terms.csv")
        if (row["year"], row["term_code"]) == ("2024", "guyu")
    )
    assert row["rounding_ambiguous"] == "false"
    assert row["rounded_minute_utc"] == "2024-04-19T14:00:00Z"

    chart = _single(
        _resolve(service, (2024, 4, 19), ShichenTime(branch=8), "Etc/GMT-1")
    )
    assert chart.data_quality_grade is DataQualityGrade.B
    auxiliary = _auxiliary(chart)
    assert auxiliary.palace_candidates is None
    assert auxiliary.palaces is not None
    assert auxiliary.palaces.basis.is_after_zhongqi is True
    assert _palace_labels(auxiliary.palaces) == tuple(
        hand.palace_ganzhi("甲", branch("巳", "申"))
        for branch in (
            hand.ming_gong_branch,
            hand.shen_gong_modern_branch,
            hand.shen_gong_classical_branch,
        )
    )
    _assert_auxiliary_fields_are_last(chart, ())


def test_each_lichun_candidate_has_its_own_palaces(service: BaziService) -> None:
    """2024-02-04 申時（15:00～16:59）跨立春 16:27。"""
    result = _resolve(service, (2024, 2, 4), ShichenTime(branch=8))
    assert result.candidates is not None
    before, after = (candidate.chart for candidate in result.candidates)
    assert _palace_labels(_auxiliary(before).palaces) == ("己未", "癸亥", "乙丑")
    assert _palace_labels(_auxiliary(after).palaces) == ("辛未", "乙亥", "丁丑")
    # 乙丑月、丙寅月；兩張同為戊戌日。
    assert _label(_auxiliary(before).tai_yuan) == "丙辰"
    assert _label(_auxiliary(after).tai_yuan) == "丁巳"
    assert _label(_auxiliary(before).tai_xi) == "癸卯"
    assert _label(_auxiliary(after).tai_xi) == "癸卯"
    for chart in (before, after):
        _assert_auxiliary_fields_are_last(chart, ())
