"""T136: candidate charts when a birth window crosses a Jie transition (FR-039).

Traceability: FR-039; SC-007; US5 #2; research R-06, R-07, R-09; data-model §2.24.
Public entry point under test: `BaziService.chart()` (`hbof.bazi`).

Expected value provenance (never derived from `hbof.bazi`):
- Transition instants (`2024` xiaohan / lichun / jingzhe; `2000` hanlu / lidong):
  read independently from `backend/tests/reference/fixtures/solar_terms.csv` via
  `tests.reference._fixtures.solar_terms()` (stdlib only; does not import `hbof`),
  asserting `rounding_ambiguous is False`.
- US5 #2 pillars (`2024-02-04` Asia/Taipei, unknown time):
  - spec US5 #2 & `sexagenary_cases.csv` (`lifa_s8_2_1600` / `lifa_s8_2_1700`):
    - `before_transition` (立春交接前): 癸卯 (39) 乙丑 (1) 戊戌 (34), hour = None.
    - `after_transition` (立春交接後): 甲辰 (40) 丙寅 (2) 戊戌 (34), hour = None.
  - Under `year_boundary = lunar_new_year` (US5 #2): both candidates have year
    pillar 癸卯 (39) and backward Dayun; month pillars remain 乙丑 (1) and 丙寅 (2).
- Grade B crossing Jie (`2000-10-08` 辰時 Asia/Taipei):
  `sexagenary_cases.csv` (`us3_3_jie_in_chen@start` / `@end`):
  - `before_transition`: 庚辰 (16) 乙酉 (21) 己亥 (35) 戊辰 (4).
  - `after_transition`: 庚辰 (16) 丙戌 (22) 己亥 (35) 戊辰 (4).
- Dayun directions, 10-step sequences, Geju names, Liunian start years and sub-window
  `seconds_diff` / `minutes_diff` bounds: hand-derived from the above pillars,
  `solar_terms.csv` instants and fixed UTC+8 offset (no DST in 2000 or 2024 Taiwan).
- Local clock time of a transition (CODE-001): the `solar_terms.csv` instant plus the
  offset the published clock rules put in effect at that instant, added by hand; the
  rule is quoted in each row of `TRANSITION_CLOCKS`.

Synthetic inputs only (constitution VII).
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Final

import pytest

from hbof.bazi import (
    BaziChart,
    BaziChartInput,
    BaziChartResult,
    BaziService,
    GejuName,
    IntRange,
    PartialBasis,
    TenGod,
    UndeterminedReason,
    build_bazi_service,
)
from hbof.bazi.domain.codes import (
    DayunDirection,
    GrowthStage,
    PillarPosition,
    ShenshaCode,
    ShenshaNoteCode,
    YinYang,
)
from hbof.calendar import (
    BirthMomentInput,
    CalendarRuleSettingsInput,
    CalendarService,
    DataQualityGrade,
    GregorianDateParts,
    LimitationCode,
    ShichenTime,
    SolarTermCode,
    UnknownTime,
    YearBoundary,
)
from tests.reference._fixtures import solar_terms

# --- Independent reference reader (solar_terms.csv only; never imports hbof) ---------


def _ref_jie_utc(year: int, term_code: str) -> datetime:
    """Return the independent rounded UTC instant from `solar_terms.csv`."""
    row = next(r for r in solar_terms() if r.year == year and r.term_code == term_code)
    assert row.rounding_ambiguous is False
    assert row.rounded_minute_utc is not None
    return row.rounded_minute_utc


# --- Inputs (synthetic / spec US5 #2) ------------------------------------------------

LICHUN_DAY_UNKNOWN: Final = BirthMomentInput(
    calendar="gregorian",
    gregorian_date=GregorianDateParts(2024, 2, 4),
    time=UnknownTime(),
    timezone="Asia/Taipei",
)
LICHUN_DAY_LUNAR_BOUNDARY: Final = BirthMomentInput(
    calendar="gregorian",
    gregorian_date=GregorianDateParts(2024, 2, 4),
    time=UnknownTime(),
    timezone="Asia/Taipei",
    settings=CalendarRuleSettingsInput(year_boundary=YearBoundary.LUNAR_NEW_YEAR),
)
# Grade B (辰時 07:00–08:59 Asia/Taipei) crossing 2000 寒露 (07:38 UTC+8).
GRADE_B_HANLU_CHEN: Final = BirthMomentInput(
    calendar="gregorian",
    gregorian_date=GregorianDateParts(2000, 10, 8),
    time=ShichenTime(branch=4),
    timezone="Asia/Taipei",
)

# --- Hand-derived literal expectations -----------------------------------------------

# Sexagenary indices: (stem, branch, index).
GUI_MAO: Final = (9, 3, 39)  # 癸卯
YI_CHOU: Final = (1, 1, 1)  # 乙丑
JIA_CHEN: Final = (0, 4, 40)  # 甲辰
BING_YIN: Final = (2, 2, 2)  # 丙寅
WU_XU: Final = (4, 10, 34)  # 戊戌

GENG_CHEN: Final = (6, 4, 16)  # 庚辰
YI_YOU: Final = (1, 9, 21)  # 乙酉
BING_XU: Final = (2, 10, 22)  # 丙戌
JI_HAI: Final = (5, 11, 35)  # 己亥
WU_CHEN: Final = (4, 4, 4)  # 戊辰

# 10-step Dayun sequences (甲子序號):
# - Backward from 乙丑 (1): 甲子 (0), 癸亥 (59), ..., 乙卯 (51).
STEPS_BACKWARD_FROM_YICHOU: Final = (0, 59, 58, 57, 56, 55, 54, 53, 52, 51)
# - Forward from 丙寅 (2): 丁卯 (3), 戊辰 (4), ..., 丙子 (12).
STEPS_FORWARD_FROM_BINGYIN: Final = (3, 4, 5, 6, 7, 8, 9, 10, 11, 12)
# - Backward from 丙寅 (2) (lunar_new_year after_transition):
#   乙丑 (1), 甲子 (0), ..., 丙辰 (52).
STEPS_BACKWARD_FROM_BINGYIN: Final = (1, 0, 59, 58, 57, 56, 55, 54, 53, 52)


@pytest.fixture(scope="module")
def service(calendar_service: CalendarService) -> BaziService:
    return build_bazi_service(calendar_service)


def _pillar_tuple(chart: BaziChart, pos: str) -> tuple[int, int, int] | None:
    detail = getattr(chart.pillars, pos)
    if detail is None:
        return None
    gz = detail.ganzhi
    return (gz.stem, gz.branch, gz.index)


def _assert_candidate_envelope(
    result: BaziChartResult,
    *,
    expected_term: SolarTermCode,
    expected_transition_utc: datetime,
) -> tuple[BaziChart, BaziChart]:
    assert result.result_kind == "candidates"
    assert result.chart is None
    assert result.candidates is not None
    assert len(result.candidates) == 2

    before, after = result.candidates
    assert before.condition == "before_transition"
    assert after.condition == "after_transition"
    for cand in (before, after):
        assert cand.transition.term_code is expected_term
        assert cand.transition.instant_utc == expected_transition_utc
    return before.chart, after.chart


def _assert_liunian_complete(chart: BaziChart, *, expected_start_year: int) -> None:
    assert chart.dayun is not None
    assert chart.liunian is not None
    assert len(chart.liunian) > 0
    expected_end_year = chart.dayun.end_boundary.latest.year
    years = [entry.year for entry in chart.liunian]
    assert years == list(range(expected_start_year, expected_end_year + 1))


def test_us5_2_lichun_day_candidates_default_lichun_boundary(
    service: BaziService,
) -> None:
    """US5 #2: 2024-02-04 unknown time (lichun boundary) returns two complete charts."""
    lichun_utc = _ref_jie_utc(2024, "lichun")
    xiaohan_utc = _ref_jie_utc(2024, "xiaohan")
    jingzhe_utc = _ref_jie_utc(2024, "jingzhe")

    # Cross-check independent CSV values against known UTC instants.
    assert lichun_utc == datetime(2024, 2, 4, 8, 27, tzinfo=UTC)
    assert xiaohan_utc == datetime(2024, 1, 5, 20, 49, tzinfo=UTC)
    assert jingzhe_utc == datetime(2024, 3, 5, 2, 23, tzinfo=UTC)

    result = service.chart(BaziChartInput(moment=LICHUN_DAY_UNKNOWN, gender="male"))
    before, after = _assert_candidate_envelope(
        result,
        expected_term=SolarTermCode.LICHUN,
        expected_transition_utc=lichun_utc,
    )

    # Top-level 001 calendar result carries TRANSITION_WITHIN_WINDOW.
    assert LimitationCode.TRANSITION_WITHIN_WINDOW in {
        lim.code for lim in result.calendar.limitations
    }

    # --- Pillars (US5 #2 literals) ---
    assert _pillar_tuple(before, "year") == GUI_MAO
    assert _pillar_tuple(before, "month") == YI_CHOU
    assert _pillar_tuple(before, "day") == WU_XU
    assert _pillar_tuple(before, "hour") is None

    assert _pillar_tuple(after, "year") == JIA_CHEN
    assert _pillar_tuple(after, "month") == BING_YIN
    assert _pillar_tuple(after, "day") == WU_XU
    assert _pillar_tuple(after, "hour") is None

    # --- Round 19 (T288): own stage, pillar void and Shensha per candidate ---
    assert before.pillars.year is not None and before.pillars.month is not None
    assert before.pillars.day is not None
    assert (
        before.pillars.year.own_growth_stage,
        before.pillars.month.own_growth_stage,
        before.pillars.day.own_growth_stage,
    ) == (GrowthStage.CHANGSHENG, GrowthStage.SHUAI, GrowthStage.MU)
    assert (
        before.pillars.year.pillar_void.void_branches,
        before.pillars.month.pillar_void.void_branches,
        before.pillars.day.pillar_void.void_branches,
    ) == ((4, 5), (10, 11), (4, 5))
    before_fuxing = [
        (h.position, h.note_codes)
        for h in before.shensha.hits
        if h.code is ShenshaCode.FUXING_GUIREN
    ]
    assert before_fuxing == [
        (PillarPosition.YEAR, (ShenshaNoteCode.FUXING_MAO_COMMON_TABLE,)),
        (PillarPosition.MONTH, ()),
    ]
    before_dexiu = [
        h.position for h in before.shensha.hits if h.code is ShenshaCode.DEXIU_GUIREN
    ]
    assert before_dexiu == [PillarPosition.MONTH]

    assert after.pillars.year is not None and after.pillars.month is not None
    assert after.pillars.day is not None
    assert (
        after.pillars.year.own_growth_stage,
        after.pillars.month.own_growth_stage,
        after.pillars.day.own_growth_stage,
    ) == (GrowthStage.SHUAI, GrowthStage.CHANGSHENG, GrowthStage.MU)
    assert (
        after.pillars.year.pillar_void.void_branches,
        after.pillars.month.pillar_void.void_branches,
        after.pillars.day.pillar_void.void_branches,
    ) == ((2, 3), (10, 11), (4, 5))
    after_dexiu = [
        h.position for h in after.shensha.hits if h.code is ShenshaCode.DEXIU_GUIREN
    ]
    assert after_dexiu == [PillarPosition.MONTH, PillarPosition.DAY]
    after_fuxing = [
        (h.position, h.note_codes)
        for h in after.shensha.hits
        if h.code is ShenshaCode.FUXING_GUIREN
    ]
    assert after_fuxing == [(PillarPosition.MONTH, ())]  # 甲年見寅

    # --- Shared structural invariants for both Grade-C partial candidates ---
    three_pillars = (PillarPosition.YEAR, PillarPosition.MONTH, PillarPosition.DAY)
    for chart in (before, after):
        assert chart.data_quality_grade is DataQualityGrade.C
        assert chart.is_partial is True
        assert PartialBasis.WITHOUT_HOUR_PILLAR in chart.partial_basis
        assert chart.day_master is not None
        assert chart.day_master.stem == 4  # 戊
        assert chart.day_master.element == 2  # 土
        assert chart.day_master.yin_yang is YinYang.YANG
        assert chart.day_master_roots is not None
        assert chart.day_master_roots.basis_positions == three_pillars
        assert chart.ten_god_counts is not None
        assert chart.ten_god_counts.basis_positions == three_pillars
        assert chart.five_element_distribution.basis_positions == three_pillars
        assert chart.void is not None
        assert chart.void.day_xun is not None
        assert chart.void.year_xun is not None
        assert chart.relations.basis_positions == three_pillars
        assert chart.shensha.basis_positions == three_pillars
        assert any(
            u.path == "/pillars/hour"
            and u.reason is UndeterminedReason.HOUR_PILLAR_UNDETERMINED
            for u in chart.undetermined_fields
        )

    # --- Each candidate independently assembles its own Geju ---
    # Before: 戊日丑月 (雜氣月), year stem 癸 (正財) transparent -> 雜氣格 with 正財.
    assert before.geju is not None
    assert before.geju.month_order.kind == "zaqi"
    assert before.geju.month_order.names == (GejuName.ZAQI_GE,)
    assert any(
        c.hidden_stem == 9 and c.ten_god is TenGod.ZHENGCAI
        for c in before.geju.zaqi_candidates
    )

    # After: 戊日寅月, 寅本氣甲 (七殺) transparent on year stem -> 七殺格.
    assert after.geju is not None
    assert after.geju.month_order.kind == "named"
    assert after.geju.month_order.names == (GejuName.QISHA_GE,)

    # --- Each candidate independently assembles its own Dayun on its OWN sub-window ---
    # Asia/Taipei 2024-02-04 00:00..23:59 = 2024-02-03T16:00Z .. 2024-02-04T15:59Z.
    day_start_utc = datetime(2024, 2, 3, 16, 0, tzinfo=UTC)
    day_end_utc = datetime(2024, 2, 4, 15, 59, tzinfo=UTC)
    before_last_utc = lichun_utc - timedelta(minutes=1)  # 16:26+08:00 = 08:26Z

    # Before: 癸 (yin) male -> BACKWARD to xiaohan (2024-01-05T20:49Z).
    assert before.dayun is not None
    assert before.dayun.direction is DayunDirection.BACKWARD
    assert tuple(s.ganzhi.index for s in before.dayun.steps) == (
        STEPS_BACKWARD_FROM_YICHOU
    )
    assert before.dayun.qiyun.jie_code is SolarTermCode.XIAOHAN
    assert before.dayun.qiyun.jie_instant_utc == xiaohan_utc
    before_min_s = int((day_start_utc - xiaohan_utc).total_seconds())
    before_max_s = int((before_last_utc - xiaohan_utc).total_seconds())
    assert (before_min_s, before_max_s) == (2_488_260, 2_547_420)
    assert before.dayun.qiyun.seconds_diff == IntRange(
        earliest=before_min_s, latest=before_max_s, is_unique=False
    )
    assert before.dayun.qiyun.minutes_diff == IntRange(
        earliest=41_471, latest=42_457, is_unique=False
    )

    # After: 甲 (yang) male -> FORWARD to jingzhe (2024-03-05T02:23Z).
    assert after.dayun is not None
    assert after.dayun.direction is DayunDirection.FORWARD
    assert tuple(s.ganzhi.index for s in after.dayun.steps) == (
        STEPS_FORWARD_FROM_BINGYIN
    )
    assert after.dayun.qiyun.jie_code is SolarTermCode.JINGZHE
    assert after.dayun.qiyun.jie_instant_utc == jingzhe_utc
    after_min_s = int((jingzhe_utc - day_end_utc).total_seconds())
    after_max_s = int((jingzhe_utc - lichun_utc).total_seconds())
    assert (after_min_s, after_max_s) == (2_543_040, 2_570_160)
    assert after.dayun.qiyun.seconds_diff == IntRange(
        earliest=after_min_s, latest=after_max_s, is_unique=False
    )
    assert after.dayun.qiyun.minutes_diff == IntRange(
        earliest=42_384, latest=42_836, is_unique=False
    )

    # --- Each candidate independently assembles its own Liunian (R-09) ---
    # Before -> Lichun year 2023 (癸卯); After -> Lichun year 2024 (甲辰).
    _assert_liunian_complete(before, expected_start_year=2023)
    _assert_liunian_complete(after, expected_start_year=2024)
    assert before.liunian is not None and after.liunian is not None
    assert before.liunian[0].ganzhi.index == GUI_MAO[2]
    assert after.liunian[0].ganzhi.index == JIA_CHEN[2]


def test_us5_2_lichun_day_candidates_lunar_year_boundary(
    service: BaziService,
) -> None:
    """US5 #2: lunar_new_year keeps 癸卯 and backward Dayun on both candidates."""
    lichun_utc = _ref_jie_utc(2024, "lichun")
    xiaohan_utc = _ref_jie_utc(2024, "xiaohan")
    day_end_utc = datetime(2024, 2, 4, 15, 59, tzinfo=UTC)

    result = service.chart(
        BaziChartInput(moment=LICHUN_DAY_LUNAR_BOUNDARY, gender="male")
    )
    before, after = _assert_candidate_envelope(
        result,
        expected_term=SolarTermCode.LICHUN,
        expected_transition_utc=lichun_utc,
    )

    # Both share 癸卯 year pillar, but month pillars diverge (乙丑 vs 丙寅).
    assert _pillar_tuple(before, "year") == GUI_MAO
    assert _pillar_tuple(before, "month") == YI_CHOU
    assert _pillar_tuple(before, "day") == WU_XU
    assert _pillar_tuple(before, "hour") is None

    assert _pillar_tuple(after, "year") == GUI_MAO
    assert _pillar_tuple(after, "month") == BING_YIN
    assert _pillar_tuple(after, "day") == WU_XU
    assert _pillar_tuple(after, "hour") is None

    # Both have BACKWARD Dayun (癸 yin + male), with sub-window-only Qiyun.
    assert before.dayun is not None and after.dayun is not None
    assert before.dayun.direction is DayunDirection.BACKWARD
    assert after.dayun.direction is DayunDirection.BACKWARD
    assert tuple(s.ganzhi.index for s in before.dayun.steps) == (
        STEPS_BACKWARD_FROM_YICHOU
    )
    assert tuple(s.ganzhi.index for s in after.dayun.steps) == (
        STEPS_BACKWARD_FROM_BINGYIN
    )

    assert before.dayun.qiyun.jie_code is SolarTermCode.XIAOHAN
    assert before.dayun.qiyun.jie_instant_utc == xiaohan_utc

    # After sub-window [16:27, 23:59] backward to lichun (16:27) => 0..452 min.
    assert after.dayun.qiyun.jie_code is SolarTermCode.LICHUN
    assert after.dayun.qiyun.jie_instant_utc == lichun_utc
    after_max_s = int((day_end_utc - lichun_utc).total_seconds())
    assert after_max_s == 27_120
    assert after.dayun.qiyun.seconds_diff == IntRange(
        earliest=0, latest=after_max_s, is_unique=False
    )
    assert after.dayun.qiyun.minutes_diff == IntRange(
        earliest=0, latest=452, is_unique=False
    )

    # Geju & Liunian are complete on both; Liunian start year still follows lichun year.
    assert before.geju is not None and after.geju is not None
    _assert_liunian_complete(before, expected_start_year=2023)
    _assert_liunian_complete(after, expected_start_year=2024)


def test_grade_b_shichen_crossing_jie_produces_two_four_pillar_candidates(
    service: BaziService,
) -> None:
    """Grade B shichen crossing 2000 寒露 yields two complete 4-pillar candidates."""
    hanlu_utc = _ref_jie_utc(2000, "hanlu")
    lidong_utc = _ref_jie_utc(2000, "lidong")
    assert hanlu_utc == datetime(2000, 10, 7, 23, 38, tzinfo=UTC)
    assert lidong_utc == datetime(2000, 11, 7, 2, 48, tzinfo=UTC)

    result = service.chart(BaziChartInput(moment=GRADE_B_HANLU_CHEN, gender="male"))
    before, after = _assert_candidate_envelope(
        result,
        expected_term=SolarTermCode.HANLU,
        expected_transition_utc=hanlu_utc,
    )

    # All four pillars are determined in both candidates (only month pillar diverges).
    assert _pillar_tuple(before, "year") == GENG_CHEN
    assert _pillar_tuple(before, "month") == YI_YOU
    assert _pillar_tuple(before, "day") == JI_HAI
    assert _pillar_tuple(before, "hour") == WU_CHEN

    assert _pillar_tuple(after, "year") == GENG_CHEN
    assert _pillar_tuple(after, "month") == BING_XU
    assert _pillar_tuple(after, "day") == JI_HAI
    assert _pillar_tuple(after, "hour") == WU_CHEN

    for chart in (before, after):
        assert chart.data_quality_grade is DataQualityGrade.B
        assert chart.partial_basis == ()
        assert chart.geju is not None
        assert chart.dayun is not None
        assert chart.dayun.direction is DayunDirection.FORWARD
        _assert_liunian_complete(chart, expected_start_year=2000)

    # Sub-window minutes check for 辰時 (07:00..08:59 Asia/Taipei = 23:00Z..00:59Z):
    # - before: [23:00Z, 23:37Z] forward to hanlu (23:38Z) => 1..38 min (60..2,280 s).
    # - after: [23:38Z, 00:59Z] forward to lidong (2000-11-07T02:48Z)
    #   => 43,309..43,390 min (2,598,540..2,603,400 s).
    assert before.dayun is not None and after.dayun is not None
    assert before.dayun.qiyun.jie_code is SolarTermCode.HANLU
    assert before.dayun.qiyun.seconds_diff == IntRange(
        earliest=60, latest=2_280, is_unique=False
    )
    assert before.dayun.qiyun.minutes_diff == IntRange(
        earliest=1, latest=38, is_unique=False
    )

    assert after.dayun.qiyun.jie_code is SolarTermCode.LIDONG
    assert after.dayun.qiyun.jie_instant_utc == lidong_utc
    assert after.dayun.qiyun.seconds_diff == IntRange(
        earliest=2_598_540, latest=2_603_400, is_unique=False
    )
    assert after.dayun.qiyun.minutes_diff == IntRange(
        earliest=43_309, latest=43_390, is_unique=False
    )


# --- Local clock time of the transition (CODE-001, owner-approved 2026-12-23) --------

# (zone, date, term, transition UTC, local clock time with the offset in effect).
# US rules: DST starts at 02:00 standard time on the first Sunday of April (1987-2006)
# and ends at 02:00 daylight time on the first Sunday of November (from 2007).
TRANSITION_CLOCKS: Final = [
    pytest.param(
        # Starts 07:00Z, before the transition: EDT, UTC-4. EST would read 13:37.
        *("America/New_York", (1993, 4, 4), SolarTermCode.QINGMING),
        *("1993-04-04T18:37:00+00:00", "1993-04-04T14:37:00-04:00"),
        id="spring-change-then-transition",
    ),
    pytest.param(
        # Ends 06:00Z, before the transition: EST, UTC-5. EDT would read 19:48.
        *("America/New_York", (2016, 11, 6), SolarTermCode.LIDONG),
        *("2016-11-06T23:48:00+00:00", "2016-11-06T18:48:00-05:00"),
        id="autumn-change-then-transition",
    ),
    pytest.param(
        # Starts 08:00Z, 16 minutes after the transition: still CST, UTC-6.
        *("America/Chicago", (1987, 4, 5), SolarTermCode.QINGMING),
        *("1987-04-05T07:44:00+00:00", "1987-04-05T01:44:00-06:00"),
        id="transition-then-spring-change",
    ),
    pytest.param(
        # Ends 06:00Z, after the transition: still EDT, UTC-4.
        *("America/New_York", (2021, 11, 7), SolarTermCode.LIDONG),
        *("2021-11-07T04:59:00+00:00", "2021-11-07T00:59:00-04:00"),
        id="transition-then-autumn-change",
    ),
    pytest.param(
        # Ends 06:00Z: 01:37 is read twice that day, and this is the first reading.
        *("America/New_York", (2083, 11, 7), SolarTermCode.LIDONG),
        *("2083-11-07T05:37:00+00:00", "2083-11-07T01:37:00-04:00"),
        id="repeated-reading",
    ),
    pytest.param(
        # No clock change in Taiwan in 2024: UTC+8 all day.
        *("Asia/Taipei", (2024, 2, 4), SolarTermCode.LICHUN),
        *("2024-02-04T08:27:00+00:00", "2024-02-04T16:27:00+08:00"),
        id="ordinary-day",
    ),
    pytest.param(
        # Local mean time until 1901, UTC+8:05:43: local whole minutes are not whole in
        # UTC, so the transition falls between two of them.
        *("Asia/Shanghai", (1900, 5, 6), SolarTermCode.LIXIA),
        *("1900-05-05T23:55:00+00:00", "1900-05-06T08:00:43+08:05:43"),
        id="offset-with-seconds",
    ),
]


@pytest.mark.parametrize(("zone", "day", "term", "utc", "clock"), TRANSITION_CLOCKS)
def test_transition_carries_the_local_clock_time_in_effect(
    service: BaziService,
    zone: str,
    day: tuple[int, int, int],
    term: SolarTermCode,
    utc: str,
    clock: str,
) -> None:
    """FR-058: what local clocks read at the transition, not at the start of the day."""
    assert _ref_jie_utc(day[0], term.value) == datetime.fromisoformat(utc)
    moment = BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(*day),
        time=UnknownTime(),
        timezone=zone,
    )

    result = service.chart(BaziChartInput(moment=moment, gender="male"))

    _assert_candidate_envelope(
        result, expected_term=term, expected_transition_utc=datetime.fromisoformat(utc)
    )
    assert result.candidates is not None
    for candidate in result.candidates:
        assert candidate.transition.clock_local.isoformat() == clock
