"""FR-005, T053 (US1). Literal oracles from data-model §2.26, H-1–H-11.

Only dependencies and synthetic null ancestors here. Actual chart resolution,
candidate assembly and partial-chart integration belong to T138.
"""

from __future__ import annotations

import datetime as dt
import re
from copy import deepcopy
from dataclasses import fields, replace

import pytest

from hbof.bazi import BaziChartInput, build_bazi_service
from hbof.bazi.domain import chart
from hbof.bazi.domain.chart import extend_boundary_flags
from hbof.bazi.domain.models import BoundaryFlagExtension
from hbof.calendar import (
    BirthMomentInput,
    CalendarResult,
    CalendarRuleSettingsInput,
    CalendarService,
    DataQualityGrade,
    GregorianDateParts,
    LunarDateParts,
    MinuteTime,
    ShichenTime,
    UnknownTime,
)
from hbof.calendar import BoundaryFlagCode as Code
from tests.reference._fixtures import solar_terms

type Pointers = tuple[str, ...]

# §2.26.2. Used for structural checks only, never to build an expected list.
VOCABULARY = (
    "/pillars/year",
    "/pillars/year/stem_ten_god",
    "/pillars/year/hidden_stems",
    "/pillars/year/growth_stage",
    "/pillars/year/growth_stage_evidence",
    "/pillars/year/in_void/day_xun",
    "/pillars/month",
    "/pillars/month/stem_ten_god",
    "/pillars/month/hidden_stems",
    "/pillars/month/growth_stage",
    "/pillars/month/growth_stage_evidence",
    "/pillars/month/in_void/day_xun",
    "/pillars/month/in_void/year_xun",
    "/pillars/day",
    "/pillars/day/in_void/year_xun",
    "/pillars/hour",
    "/pillars/hour/stem_ten_god",
    "/pillars/hour/hidden_stems",
    "/pillars/hour/growth_stage",
    "/pillars/hour/growth_stage_evidence",
    "/pillars/hour/in_void/day_xun",
    "/pillars/hour/in_void/year_xun",
    "/day_master",
    "/day_master_roots",
    "/ten_god_counts",
    "/five_element_distribution",
    "/void",
    "/relations",
    "/fuyin_marks",
    "/shensha",
    "/geju",
    "/dayun/direction",
    "/dayun/direction_basis",
    "/dayun/qiyun",
    "/dayun/childhood",
    "/dayun/steps",
    "/dayun/end_boundary",
    "/liunian",
    "/auxiliary_pillars/tai_yuan",
    "/auxiliary_pillars/tai_xi",
    "/auxiliary_pillars/palaces",
    "/zodiac_branch",
    "/sun_signs",
    "/seasonal_states",
    "/month_commander",
    "/xiaoyun",
)
# FR-005, §2.7: neither value of a pillar's own ganzhi has a pointer of its own.
assert len(VOCABULARY) == 46
assert not any(p.endswith(("/own_growth_stage", "/pillar_void")) for p in VOCABULARY)

# §2.26.4, §2.26.9. Each distinct result is transcribed in full, including
# absorbed paths and the indirect dependencies through dayun direction.
Y = (
    "/pillars/year",
    "/pillars/month/in_void/year_xun",
    "/pillars/day/in_void/year_xun",
    "/pillars/hour/in_void/year_xun",
    "/day_master_roots",
    "/ten_god_counts",
    "/five_element_distribution",
    "/void",
    "/relations",
    "/fuyin_marks",
    "/shensha",
    "/geju",
    "/dayun/direction",
    "/dayun/direction_basis",
    "/dayun/qiyun",
    "/dayun/childhood",
    "/dayun/steps",
    "/dayun/end_boundary",
    "/liunian",
    "/xiaoyun",
)
M = (
    "/pillars/month",
    "/day_master_roots",
    "/ten_god_counts",
    "/five_element_distribution",
    "/void",
    "/relations",
    "/fuyin_marks",
    "/shensha",
    "/geju",
    "/dayun/steps",
    "/liunian",
    "/auxiliary_pillars/tai_yuan",
    "/seasonal_states",
    "/month_commander",
)
D = (
    "/pillars/year/stem_ten_god",
    "/pillars/year/hidden_stems",
    "/pillars/year/growth_stage",
    "/pillars/year/growth_stage_evidence",
    "/pillars/year/in_void/day_xun",
    "/pillars/month/stem_ten_god",
    "/pillars/month/hidden_stems",
    "/pillars/month/growth_stage",
    "/pillars/month/growth_stage_evidence",
    "/pillars/month/in_void/day_xun",
    "/pillars/day",
    "/pillars/hour/stem_ten_god",
    "/pillars/hour/hidden_stems",
    "/pillars/hour/growth_stage",
    "/pillars/hour/growth_stage_evidence",
    "/pillars/hour/in_void/day_xun",
    "/day_master",
    "/day_master_roots",
    "/ten_god_counts",
    "/five_element_distribution",
    "/void",
    "/relations",
    "/fuyin_marks",
    "/shensha",
    "/geju",
    "/dayun/steps",
    "/liunian",
    "/auxiliary_pillars/tai_xi",
    "/xiaoyun",
)
H = (
    "/pillars/hour",
    "/day_master_roots",
    "/ten_god_counts",
    "/five_element_distribution",
    "/void",
    "/relations",
    "/fuyin_marks",
    "/shensha",
    "/geju",
    "/dayun/steps",
    "/liunian",
    "/auxiliary_pillars/palaces",
    "/xiaoyun",
)
J = (
    "/dayun/qiyun",
    "/dayun/childhood",
    "/dayun/steps",
    "/dayun/end_boundary",
    "/liunian",
    "/month_commander",
    "/xiaoyun",
)
L = ("/liunian", "/auxiliary_pillars/palaces", "/zodiac_branch")

# E1. A jie changes the month pillar, never the palaces (R-23).
J_M = (
    "/pillars/month",
    "/day_master_roots",
    "/ten_god_counts",
    "/five_element_distribution",
    "/void",
    "/relations",
    "/fuyin_marks",
    "/shensha",
    "/geju",
    "/dayun/qiyun",
    "/dayun/childhood",
    "/dayun/steps",
    "/dayun/end_boundary",
    "/liunian",
    "/auxiliary_pillars/tai_yuan",
    "/seasonal_states",
    "/month_commander",
    "/xiaoyun",
)
# E3. L adds the palaces: their stems follow the 立春 year.
J_L_M = (
    "/pillars/month",
    "/day_master_roots",
    "/ten_god_counts",
    "/five_element_distribution",
    "/void",
    "/relations",
    "/fuyin_marks",
    "/shensha",
    "/geju",
    "/dayun/qiyun",
    "/dayun/childhood",
    "/dayun/steps",
    "/dayun/end_boundary",
    "/liunian",
    "/auxiliary_pillars/tai_yuan",
    "/auxiliary_pillars/palaces",
    "/zodiac_branch",
    "/seasonal_states",
    "/month_commander",
    "/xiaoyun",
)
# E2. Month absorbs its year_xun subpath.
J_L_Y_M = (
    "/pillars/year",
    "/pillars/month",
    "/pillars/day/in_void/year_xun",
    "/pillars/hour/in_void/year_xun",
    "/day_master_roots",
    "/ten_god_counts",
    "/five_element_distribution",
    "/void",
    "/relations",
    "/fuyin_marks",
    "/shensha",
    "/geju",
    "/dayun/direction",
    "/dayun/direction_basis",
    "/dayun/qiyun",
    "/dayun/childhood",
    "/dayun/steps",
    "/dayun/end_boundary",
    "/liunian",
    "/auxiliary_pillars/tai_yuan",
    "/auxiliary_pillars/palaces",
    "/zodiac_branch",
    "/seasonal_states",
    "/month_commander",
    "/xiaoyun",
)
# E5, E8, E14.
D_H = (
    "/pillars/year/stem_ten_god",
    "/pillars/year/hidden_stems",
    "/pillars/year/growth_stage",
    "/pillars/year/growth_stage_evidence",
    "/pillars/year/in_void/day_xun",
    "/pillars/month/stem_ten_god",
    "/pillars/month/hidden_stems",
    "/pillars/month/growth_stage",
    "/pillars/month/growth_stage_evidence",
    "/pillars/month/in_void/day_xun",
    "/pillars/day",
    "/pillars/hour",
    "/day_master",
    "/day_master_roots",
    "/ten_god_counts",
    "/five_element_distribution",
    "/void",
    "/relations",
    "/fuyin_marks",
    "/shensha",
    "/geju",
    "/dayun/steps",
    "/liunian",
    "/auxiliary_pillars/tai_xi",
    "/auxiliary_pillars/palaces",
    "/xiaoyun",
)
# E7, E15.
Y_D_H = (
    "/pillars/year",
    "/pillars/month/stem_ten_god",
    "/pillars/month/hidden_stems",
    "/pillars/month/growth_stage",
    "/pillars/month/growth_stage_evidence",
    "/pillars/month/in_void/day_xun",
    "/pillars/month/in_void/year_xun",
    "/pillars/day",
    "/pillars/hour",
    "/day_master",
    "/day_master_roots",
    "/ten_god_counts",
    "/five_element_distribution",
    "/void",
    "/relations",
    "/fuyin_marks",
    "/shensha",
    "/geju",
    "/dayun/direction",
    "/dayun/direction_basis",
    "/dayun/qiyun",
    "/dayun/childhood",
    "/dayun/steps",
    "/dayun/end_boundary",
    "/liunian",
    "/auxiliary_pillars/tai_xi",
    "/auxiliary_pillars/palaces",
    "/xiaoyun",
)
# E10.
Y_D = (
    "/pillars/year",
    "/pillars/month/stem_ten_god",
    "/pillars/month/hidden_stems",
    "/pillars/month/growth_stage",
    "/pillars/month/growth_stage_evidence",
    "/pillars/month/in_void/day_xun",
    "/pillars/month/in_void/year_xun",
    "/pillars/day",
    "/pillars/hour/stem_ten_god",
    "/pillars/hour/hidden_stems",
    "/pillars/hour/growth_stage",
    "/pillars/hour/growth_stage_evidence",
    "/pillars/hour/in_void/day_xun",
    "/pillars/hour/in_void/year_xun",
    "/day_master",
    "/day_master_roots",
    "/ten_god_counts",
    "/five_element_distribution",
    "/void",
    "/relations",
    "/fuyin_marks",
    "/shensha",
    "/geju",
    "/dayun/direction",
    "/dayun/direction_basis",
    "/dayun/qiyun",
    "/dayun/childhood",
    "/dayun/steps",
    "/dayun/end_boundary",
    "/liunian",
    "/auxiliary_pillars/tai_xi",
    "/xiaoyun",
)
# E16 dependencies before pruning (34).
J_D = (
    "/pillars/year/stem_ten_god",
    "/pillars/year/hidden_stems",
    "/pillars/year/growth_stage",
    "/pillars/year/growth_stage_evidence",
    "/pillars/year/in_void/day_xun",
    "/pillars/month/stem_ten_god",
    "/pillars/month/hidden_stems",
    "/pillars/month/growth_stage",
    "/pillars/month/growth_stage_evidence",
    "/pillars/month/in_void/day_xun",
    "/pillars/day",
    "/pillars/hour/stem_ten_god",
    "/pillars/hour/hidden_stems",
    "/pillars/hour/growth_stage",
    "/pillars/hour/growth_stage_evidence",
    "/pillars/hour/in_void/day_xun",
    "/day_master",
    "/day_master_roots",
    "/ten_god_counts",
    "/five_element_distribution",
    "/void",
    "/relations",
    "/fuyin_marks",
    "/shensha",
    "/geju",
    "/dayun/qiyun",
    "/dayun/childhood",
    "/dayun/steps",
    "/dayun/end_boundary",
    "/liunian",
    "/auxiliary_pillars/tai_xi",
    "/sun_signs",
    "/month_commander",
    "/xiaoyun",
)
# E17. The hour pointer itself survives even if the value is null.
J_D_H = (
    "/pillars/year/stem_ten_god",
    "/pillars/year/hidden_stems",
    "/pillars/year/growth_stage",
    "/pillars/year/growth_stage_evidence",
    "/pillars/year/in_void/day_xun",
    "/pillars/month/stem_ten_god",
    "/pillars/month/hidden_stems",
    "/pillars/month/growth_stage",
    "/pillars/month/growth_stage_evidence",
    "/pillars/month/in_void/day_xun",
    "/pillars/day",
    "/pillars/hour",
    "/day_master",
    "/day_master_roots",
    "/ten_god_counts",
    "/five_element_distribution",
    "/void",
    "/relations",
    "/fuyin_marks",
    "/shensha",
    "/geju",
    "/dayun/qiyun",
    "/dayun/childhood",
    "/dayun/steps",
    "/dayun/end_boundary",
    "/liunian",
    "/auxiliary_pillars/tai_xi",
    "/auxiliary_pillars/palaces",
    "/sun_signs",
    "/month_commander",
    "/xiaoyun",
)
# A DST window with the lunar year boundary, before pruning: grades C/D, then grade B.
# The absolute time moves with the clocks, hence the sun signs and the commander.
J_Y_D = (
    "/pillars/year",
    "/pillars/month/stem_ten_god",
    "/pillars/month/hidden_stems",
    "/pillars/month/growth_stage",
    "/pillars/month/growth_stage_evidence",
    "/pillars/month/in_void/day_xun",
    "/pillars/month/in_void/year_xun",
    "/pillars/day",
    "/pillars/hour/stem_ten_god",
    "/pillars/hour/hidden_stems",
    "/pillars/hour/growth_stage",
    "/pillars/hour/growth_stage_evidence",
    "/pillars/hour/in_void/day_xun",
    "/pillars/hour/in_void/year_xun",
    "/day_master",
    "/day_master_roots",
    "/ten_god_counts",
    "/five_element_distribution",
    "/void",
    "/relations",
    "/fuyin_marks",
    "/shensha",
    "/geju",
    "/dayun/direction",
    "/dayun/direction_basis",
    "/dayun/qiyun",
    "/dayun/childhood",
    "/dayun/steps",
    "/dayun/end_boundary",
    "/liunian",
    "/auxiliary_pillars/tai_xi",
    "/sun_signs",
    "/month_commander",
    "/xiaoyun",
)
J_Y_D_H = (
    "/pillars/year",
    "/pillars/month/stem_ten_god",
    "/pillars/month/hidden_stems",
    "/pillars/month/growth_stage",
    "/pillars/month/growth_stage_evidence",
    "/pillars/month/in_void/day_xun",
    "/pillars/month/in_void/year_xun",
    "/pillars/day",
    "/pillars/hour",
    "/day_master",
    "/day_master_roots",
    "/ten_god_counts",
    "/five_element_distribution",
    "/void",
    "/relations",
    "/fuyin_marks",
    "/shensha",
    "/geju",
    "/dayun/direction",
    "/dayun/direction_basis",
    "/dayun/qiyun",
    "/dayun/childhood",
    "/dayun/steps",
    "/dayun/end_boundary",
    "/liunian",
    "/auxiliary_pillars/tai_xi",
    "/auxiliary_pillars/palaces",
    "/sun_signs",
    "/month_commander",
    "/xiaoyun",
)

JIE = Code.NEAR_JIE_TRANSITION
NEAR = Code.NEAR_SHICHEN_BOUNDARY
LATE = Code.LATE_ZI_HOUR
YEAR = Code.YEAR_BOUNDARY_DIFFERS
DST = Code.DST_IN_EFFECT
SOLAR = Code.TRUE_SOLAR_TIME_SENSITIVE
LEAP = Code.LEAP_MONTH
LOCAL = Code.LOCAL_LUNAR_TABLE_MAY_DIFFER

type Corpus = dict[str, CalendarResult]


@pytest.fixture(scope="module")
def corpus(calendar_service: CalendarService) -> Corpus:
    """Real 001 public results for §2.26.9 and synthetic regression inputs."""
    resolve = calendar_service.resolve_birth_moment
    june = (2024, 6, 18)
    eve = (2024, 2, 9)
    summer = (1979, 8, 15)
    lunar = "lunar_new_year"

    def minute(
        date: tuple[int, int, int],
        hour: int,
        minute: int,
        *,
        zone: str = "Asia/Taipei",
        longitude: float | None = None,
        boundary: str = "lichun",
        basis: str = "follow_day_pillar",
        late_day: str = "advance",
    ) -> CalendarResult:
        return resolve(
            BirthMomentInput(
                calendar="gregorian",
                gregorian_date=GregorianDateParts(*date),
                time=MinuteTime(hour=hour, minute=minute),
                timezone=zone,
                longitude=longitude,
                settings=CalendarRuleSettingsInput(
                    year_boundary=boundary,
                    late_zi_hour_stem_basis=basis,
                    late_zi_day=late_day,
                ),
            )
        )

    cases = {
        "E4": minute((1990, 5, 15), 10, 59),
        "E5": minute(june, 22, 59),
        "E6": minute(june, 0, 1),
        "E7": minute(eve, 23, 30, boundary=lunar),
        "E8": minute(june, 23, 30),
        "E9-original": minute(june, 23, 30, basis="original_day"),
        "E9-next": minute(june, 23, 30, basis="next_day"),
        "E10": minute(eve, 23, 30, boundary=lunar, basis="next_day"),
        "E11": minute((2025, 1, 30), 12, 0),
        "E11-lunar": minute((2025, 1, 30), 12, 0, boundary=lunar),
        "E12": minute(june, 12, 30, zone="Asia/Shanghai", longitude=87.6),
        "E13": minute(june, 0, 5, zone="Asia/Shanghai", longitude=118.0),
        "E14": minute(summer, 7, 30),
        "E15": minute(summer, 7, 30, boundary=lunar),
        "E18": minute((2025, 8, 1), 12, 0),
        "E19": minute(june, 12, 0, zone="Asia/Seoul"),
        "E20": minute(june, 12, 0, zone="Asia/Seoul", boundary=lunar),
        "solar-eve": minute(eve, 23, 30, zone="Asia/Shanghai", longitude=87.6),
        "solar-eve-lunar": minute(
            eve, 23, 30, zone="Asia/Shanghai", longitude=87.6, boundary=lunar
        ),
        "US1-3": minute((2024, 2, 10), 23, 30),
        "no-advance": minute(june, 23, 30, late_day="no_advance"),
        "quiet": minute((1990, 5, 15), 10, 0),
    }

    # 寿星 solar_terms.csv:1652,1650. Taiwan in 2024 is UTC+8.
    rows = {r.key: r for r in solar_terms()}
    for label, term, boundary in (
        ("E1", "jingzhe", "lichun"),
        ("E2", "lichun", "lichun"),
        ("E3", "lichun", lunar),
    ):
        row = rows[2024, term]
        assert row.rounded_minute_utc is not None and row.rounding_ambiguous is False
        local = row.rounded_minute_utc.astimezone(dt.timezone(dt.timedelta(hours=8)))
        for offset in (-1, 0, 1):
            t = local + dt.timedelta(minutes=offset)
            cases[f"{label}:{offset}"] = minute(
                (t.year, t.month, t.day), t.hour, t.minute, boundary=boundary
            )

    for label, date, time in (
        ("quiet-C", (1996, 6, 18), UnknownTime()),
        ("late-B", june, ShichenTime(branch=0, zi_part="late")),
        ("gap", (1979, 7, 1), UnknownTime()),
        ("fold", (1979, 9, 30), UnknownTime()),
    ):
        cases[label] = resolve(
            BirthMomentInput(
                calendar="gregorian",
                gregorian_date=GregorianDateParts(*date),
                time=time,
                timezone="Asia/Taipei",
            )
        )

    for suffix, boundary in (("", "lichun"), ("-lunar", lunar)):
        for label, time, late_day in (
            ("E16", UnknownTime(), "advance"),
            ("E16-no-advance", UnknownTime(), "no_advance"),
            ("E17", ShichenTime(branch=4), "advance"),
        ):
            cases[label + suffix] = resolve(
                BirthMomentInput(
                    calendar="gregorian",
                    gregorian_date=GregorianDateParts(*summer),
                    time=time,
                    timezone="Asia/Taipei",
                    settings=CalendarRuleSettingsInput(
                        year_boundary=boundary, late_zi_day=late_day
                    ),
                )
            )
        cases["grade-D" + suffix] = resolve(
            BirthMomentInput(
                calendar="lunar",
                lunar_date=LunarDateParts(
                    year=1979, month=6, is_leap_month=True, day=23
                ),
                time=UnknownTime(),
                timezone="Asia/Taipei",
                settings=CalendarRuleSettingsInput(year_boundary=boundary),
            )
        )
    return cases


def _check(
    cal: CalendarResult, *expected: tuple[Code, Pointers]
) -> tuple[BoundaryFlagExtension, ...]:
    """Compare every flag in order, including explicitly empty extensions."""
    assert tuple(f.code for f in cal.boundary_flags) == tuple(c for c, _ in expected)
    before = deepcopy((cal.boundary_flags, cal.limitations))
    actual = extend_boundary_flags(cal)
    assert (cal.boundary_flags, cal.limitations) == before
    assert tuple(ext.code for ext in actual) == tuple(c for c, _ in expected)
    assert actual == tuple(BoundaryFlagExtension(c, p) for c, p in expected)
    for ext in actual:
        assert "/pillars" not in ext.bazi_affected_fields
        assert "/dayun" not in ext.bazi_affected_fields
    return actual


@pytest.mark.parametrize("offset", [-1, 0, 1])
def test_jingzhe(corpus: Corpus, offset: int) -> None:
    cal = corpus[f"E1:{offset}"]
    assert cal.boundary_flags[0].affected_fields == ("jie_interval", "month_pillar")
    (jie,) = _check(cal, (JIE, J_M))
    assert set(jie.bazi_affected_fields).isdisjoint(
        {
            "/pillars/year",
            "/pillars/day",
            "/pillars/hour",
            "/day_master",
            "/dayun/direction",
            "/dayun/direction_basis",
            "/auxiliary_pillars/palaces",
        }
    )


@pytest.mark.parametrize("offset", [-1, 0, 1])
@pytest.mark.parametrize(
    ("case", "expected", "upstream"),
    [
        (
            "E2",
            J_L_Y_M,
            (
                "jie_interval",
                "is_after_lichun",
                "year_pillar",
                "year_pillar_by_boundary.lichun",
                "month_pillar",
            ),
        ),
        (
            "E3",
            J_L_M,
            (
                "jie_interval",
                "is_after_lichun",
                "year_pillar_by_boundary.lichun",
                "month_pillar",
            ),
        ),
    ],
    ids=["lichun", "lunar"],
)
def test_lichun(
    corpus: Corpus,
    case: str,
    expected: Pointers,
    upstream: tuple[str, ...],
    offset: int,
) -> None:
    cal = corpus[f"{case}:{offset}"]
    assert cal.boundary_flags[0].affected_fields == upstream
    if offset < 0:
        _check(cal, (JIE, expected))
    else:
        _check(cal, (JIE, expected), (YEAR, Y))


@pytest.mark.parametrize(
    ("case", "upstream", "expected"),
    [
        ("E4", ("shichen", "hour_pillar"), H),
        (
            "E5",
            (
                "shichen",
                "day_pillar",
                "hour_pillar",
                "effective_date",
                "lunar_date_effective",
            ),
            D_H,
        ),
        ("E6", ("shichen", "judgment_date", "lunar_date_original"), ()),
        (
            "E7",
            (
                "shichen",
                "year_pillar",
                "year_pillar_by_boundary.lunar_new_year",
                "day_pillar",
                "hour_pillar",
                "effective_date",
                "lunar_date_effective",
            ),
            Y_D_H,
        ),
    ],
    ids=["hour", "day-hour", "display", "lunar-eve"],
)
def test_near_shichen(
    corpus: Corpus, case: str, upstream: tuple[str, ...], expected: Pointers
) -> None:
    cal = corpus[case]
    assert cal.boundary_flags[0].affected_fields == upstream
    if case == "E7":
        _check(cal, (NEAR, expected), (LATE, Y_D_H))
    else:
        _check(cal, (NEAR, expected))


@pytest.mark.parametrize("case", ["E8", "US1-3", "late-B", "no-advance"])
def test_late_zi_follow_day(corpus: Corpus, case: str) -> None:
    cal = corpus[case]
    assert cal.boundary_flags[-1].affected_fields == (
        "day_pillar",
        "hour_pillar",
        "effective_date",
        "lunar_date_effective",
    )
    if case == "late-B":
        assert cal.data_quality_grade is DataQualityGrade.B
        _check(cal, (LATE, D_H))
    elif case == "no-advance":
        _check(cal, (NEAR, H), (LATE, D_H))
    else:
        _check(cal, (NEAR, D_H), (LATE, D_H))


@pytest.mark.parametrize("case", ["E9-original", "E9-next", "E10"])
def test_late_zi_fixed_stem(corpus: Corpus, case: str) -> None:
    cal = corpus[case]
    late = cal.boundary_flags[1]
    assert late.code is LATE
    assert "hour_pillar" not in late.affected_fields
    assert "day_pillar" in late.affected_fields
    if case == "E10":
        assert "year_pillar" in late.affected_fields
        _, extension = _check(cal, (NEAR, Y_D_H), (LATE, Y_D))
    else:
        _, extension = _check(cal, (NEAR, D_H), (LATE, D))
    assert "/pillars/hour" not in extension.bazi_affected_fields


@pytest.mark.parametrize("case", ["E11", "E11-lunar"])
def test_year_boundary_differs(corpus: Corpus, case: str) -> None:
    cal = corpus[case]
    assert cal.boundary_flags[0].affected_fields == ("year_pillar",)
    _check(cal, (YEAR, Y))


@pytest.mark.parametrize(
    ("case", "expected"),
    [("E12", H), ("E13", ()), ("solar-eve", D_H), ("solar-eve-lunar", Y_D_H)],
    ids=["hour", "display", "eve", "eve-lunar"],
)
def test_true_solar(corpus: Corpus, case: str, expected: Pointers) -> None:
    cal = corpus[case]
    solar = cal.boundary_flags[-1]
    assert solar.code is SOLAR
    assert ("year_pillar" in solar.affected_fields) == (case == "solar-eve-lunar")
    if case.startswith("solar-eve"):
        _check(cal, (NEAR, expected), (LATE, expected), (SOLAR, expected))
    else:
        _check(cal, (NEAR, expected), (SOLAR, expected))


@pytest.mark.parametrize(
    ("case", "expected"), [("E14", D_H), ("E15", Y_D_H)], ids=["E14", "E15"]
)
def test_dst_minute(corpus: Corpus, case: str, expected: Pointers) -> None:
    cal = corpus[case]
    assert cal.data_quality_grade is DataQualityGrade.A
    assert cal.boundary_flags[1].affected_fields == ("moment.local_standard",)
    _check(cal, (NEAR, H), (DST, expected), (LEAP, ()))


@pytest.mark.parametrize(
    ("case", "grade", "expected", "leap"),
    [
        ("E17", "B", J_D_H, True),
        ("E17-lunar", "B", J_Y_D_H, True),
        ("E16", "C", J_D, True),
        ("E16-lunar", "C", J_Y_D, True),
        ("E16-no-advance", "C", J_D, False),
        ("E16-no-advance-lunar", "C", J_Y_D, False),
        ("grade-D", "D", J_D, True),
        ("grade-D-lunar", "D", J_Y_D, True),
        ("gap", "C", J_D, False),
        ("fold", "C", J_D, False),
    ],
    ids=[
        "B",
        "B-lunar",
        "C",
        "C-lunar",
        "C-fixed",
        "C-fixed-lunar",
        "D",
        "D-lunar",
        "gap",
        "fold",
    ],
)
def test_dst_window_before_pruning(
    corpus: Corpus, case: str, grade: str, expected: Pointers, leap: bool
) -> None:
    cal = corpus[case]
    assert cal.data_quality_grade.value == grade
    assert cal.boundary_flags[0].affected_fields == (
        "moment.window_start_utc",
        "moment.window_end_utc",
    )
    if leap:
        _check(cal, (DST, expected), (LEAP, ()))
    else:
        _check(cal, (DST, expected))


def test_leap_month(corpus: Corpus) -> None:
    _check(corpus["E18"], (LEAP, ()))


@pytest.mark.parametrize(
    ("case", "expected"), [("E19", ()), ("E20", Y)], ids=["E19", "E20"]
)
def test_local_lunar_table(corpus: Corpus, case: str, expected: Pointers) -> None:
    cal = corpus[case]
    assert ("year_pillar" in cal.boundary_flags[0].affected_fields) == (case == "E20")
    _check(cal, (LOCAL, expected))


@pytest.mark.parametrize("case", ["quiet", "quiet-C"])
def test_no_flags(corpus: Corpus, case: str) -> None:
    cal = corpus[case]
    if case == "quiet-C":
        assert cal.data_quality_grade is DataQualityGrade.C
        assert any(lim.code.value == "HOUR_UNKNOWN" for lim in cal.limitations)
    assert cal.boundary_flags == ()
    assert extend_boundary_flags(cal) == ()


@pytest.mark.parametrize(
    ("case", "expected"),
    [
        ("E8", ((NEAR, D_H), (LATE, D_H))),
        ("E9-original", ((NEAR, D_H), (LATE, D))),
        ("E14", ((NEAR, H), (DST, D_H), (LEAP, ()))),
        ("E2:0", ((JIE, J_L_Y_M), (YEAR, Y))),
    ],
    ids=["late", "fixed", "dst", "lichun"],
)
def test_multiple_flags_stay_separate(
    corpus: Corpus, case: str, expected: tuple[tuple[Code, Pointers], ...]
) -> None:
    cal = corpus[case]
    assert extend_boundary_flags(cal) == tuple(
        BoundaryFlagExtension(c, p) for c, p in expected
    )


def test_same_fields_across_codes(corpus: Corpus) -> None:
    # E12 supplies two real flags with identical inputs. Reverse their order
    # to distinguish preservation of the source order from sorting by code.
    base = corpus["E12"]
    near, solar = base.boundary_flags
    assert near.affected_fields == solar.affected_fields == ("shichen", "hour_pillar")
    _check(replace(base, boundary_flags=(solar, near)), (SOLAR, H), (NEAR, H))


@pytest.mark.parametrize(
    ("case", "code", "expected"),
    [("E2:-1", JIE, J_L_Y_M), ("E7", NEAR, Y_D_H), ("E10", LATE, Y_D)],
    ids=["month", "year-day-hour", "year-day"],
)
def test_parent_absorbs_children(
    corpus: Corpus, case: str, code: Code, expected: Pointers
) -> None:
    base = corpus[case]
    source = next(f for f in base.boundary_flags if f.code is code)
    flag = replace(source, affected_fields=source.affected_fields[::-1])
    _check(replace(base, boundary_flags=(flag,)), (code, expected))


# §2.26.6. Only synthetic null paths are used for pruning.
@pytest.mark.parametrize(
    ("pointers", "null_paths", "expected"),
    [
        (J_D_H, {"/pillars/hour"}, J_D_H),
        (
            J_D,
            {"/pillars/hour", "/pillars/day", "/day_master"},
            (
                "/pillars/year/stem_ten_god",
                "/pillars/year/hidden_stems",
                "/pillars/year/growth_stage",
                "/pillars/year/growth_stage_evidence",
                "/pillars/year/in_void/day_xun",
                "/pillars/month/stem_ten_god",
                "/pillars/month/hidden_stems",
                "/pillars/month/growth_stage",
                "/pillars/month/growth_stage_evidence",
                "/pillars/month/in_void/day_xun",
                "/pillars/day",
                "/day_master",
                "/day_master_roots",
                "/ten_god_counts",
                "/five_element_distribution",
                "/void",
                "/relations",
                "/fuyin_marks",
                "/shensha",
                "/geju",
                "/dayun/qiyun",
                "/dayun/childhood",
                "/dayun/steps",
                "/dayun/end_boundary",
                "/liunian",
                "/auxiliary_pillars/tai_xi",
                "/sun_signs",
                "/month_commander",
                "/xiaoyun",
            ),
        ),
        (
            Y,
            {"/pillars/year", "/pillars/day", "/dayun", "/liunian"},
            (
                "/pillars/year",
                "/pillars/month/in_void/year_xun",
                "/pillars/hour/in_void/year_xun",
                "/day_master_roots",
                "/ten_god_counts",
                "/five_element_distribution",
                "/void",
                "/relations",
                "/fuyin_marks",
                "/shensha",
                "/geju",
                "/liunian",
                "/xiaoyun",
            ),
        ),
        (
            D_H,
            {"/pillars/year", "/pillars/month"},
            (
                "/pillars/day",
                "/pillars/hour",
                "/day_master",
                "/day_master_roots",
                "/ten_god_counts",
                "/five_element_distribution",
                "/void",
                "/relations",
                "/fuyin_marks",
                "/shensha",
                "/geju",
                "/dayun/steps",
                "/liunian",
                "/auxiliary_pillars/tai_xi",
                "/auxiliary_pillars/palaces",
                "/xiaoyun",
            ),
        ),
        (
            J,
            {"/dayun", "/liunian"},
            ("/liunian", "/month_commander", "/xiaoyun"),
        ),
        (Y_D, set[str](), Y_D),
        ((), {"/dayun"}, ()),
    ],
    ids=[
        "null-hour",
        "hour-children",
        "day-and-dayun",
        "year-month",
        "timeline",
        "no-nulls",
        "empty",
    ],
)
def test_prune_unresolvable(
    pointers: Pointers, null_paths: set[str], expected: Pointers
) -> None:
    prune = getattr(chart, "prune_unresolvable", None)
    if prune is None:
        pytest.fail("T058: missing chart.prune_unresolvable(pointers, null_paths)")
    assert prune(pointers, frozenset(null_paths)) == expected


# BF-30. §2.26.4, literal classification and public witness for each field.
# Project one field of the real flag at a time so a union cannot mask a
# missing dependency (especially L, since J already contains /liunian).
UPSTREAM = {
    "year_pillar": ("direct", "E11", Y),
    "month_pillar": ("direct", "E1:0", M),
    "day_pillar": ("direct", "E9-next", D),
    "hour_pillar": ("direct", "E4", H),
    "jie_interval": ("direct", "E1:0", J),
    "is_after_lichun": ("direct", "E2:-1", L),
    "year_pillar_by_boundary.lichun": ("indirect", "E3:-1", L),
    "year_pillar_by_boundary.lunar_new_year": ("display", "E19", ()),
    "shichen": ("display", "E4", ()),
    "judgment_date": ("display", "E6", ()),
    "effective_date": ("display", "E5", ()),
    "lunar_date_original": ("display", "E18", ()),
    "lunar_date_effective": ("display", "E18", ()),
    "moment.local_standard": ("fact-A", "E14", D_H),
    "moment.window_start_utc": ("fact-window", "E17", J_D_H),
    "moment.window_end_utc": ("fact-window", "E16", J_D),
}


def test_public_field_inventory(corpus: Corpus) -> None:
    observed = {
        field
        for cal in corpus.values()
        for flag in cal.boundary_flags
        for field in flag.affected_fields
    }
    assert observed == UPSTREAM.keys()
    assert len(observed) == 16


@pytest.mark.parametrize("field", UPSTREAM)
def test_single_field(corpus: Corpus, field: str) -> None:
    category, case, expected = UPSTREAM[field]
    base = corpus[case]
    sources = [f for f in base.boundary_flags if field in f.affected_fields]
    assert sources, (field, category)
    assert (expected == ()) == (category == "display")
    flag = replace(sources[0], affected_fields=(field,))
    _check(replace(base, boundary_flags=(flag,)), (flag.code, expected))


@pytest.mark.parametrize("field", ["lunar_date", "lunar_year_info", "future_field"])
@pytest.mark.parametrize("case", ["E18", "E1:0"])
def test_unknown_field_raises(corpus: Corpus, case: str, field: str) -> None:
    base = corpus[case]
    source = base.boundary_flags[0]
    affected = (field,) if case == "E18" else (*source.affected_fields, field)
    invalid = replace(base, boundary_flags=(replace(source, affected_fields=affected),))
    # H-6 does not prescribe an exception class. A stub cannot satisfy H-6.
    with pytest.raises(
        check=lambda exc: (
            isinstance(exc, Exception)
            and not isinstance(exc, (NotImplementedError, AssertionError, ImportError))
        )
    ):
        extend_boundary_flags(invalid)


# §2.26.9, the n column. E21 is not a flag of its own: it is E20's flag on a window
# across 驚蟄, so each candidate chart carries the list.
EXAMPLE_COUNTS = (
    ("E1:0", JIE, 18),
    ("E2:0", JIE, 25),
    ("E3:0", JIE, 20),
    ("E4", NEAR, 13),
    ("E5", NEAR, 26),
    ("E6", NEAR, 0),
    ("E7", NEAR, 28),
    ("E8", LATE, 26),
    ("E9-original", LATE, 29),
    ("E9-next", LATE, 29),
    ("E10", LATE, 32),
    ("E11", YEAR, 20),
    ("E12", SOLAR, 13),
    ("E13", SOLAR, 0),
    ("E14", DST, 26),
    ("E15", DST, 28),
    ("E17", DST, 31),
    ("E18", LEAP, 0),
    ("E19", LOCAL, 0),
    ("E20", LOCAL, 20),
)


@pytest.mark.parametrize(("case", "code", "count"), EXAMPLE_COUNTS)
def test_example_counts(corpus: Corpus, case: str, code: Code, count: int) -> None:
    (extension,) = (e for e in extend_boundary_flags(corpus[case]) if e.code is code)
    assert len(extension.bazi_affected_fields) == count


@pytest.mark.parametrize(
    ("date", "zone", "boundary", "code", "charts", "count"),
    [
        ((1979, 8, 15), "Asia/Taipei", "lichun", DST, 1, 29),
        ((2024, 3, 5), "Asia/Seoul", "lunar_new_year", LOCAL, 2, 19),
    ],
    ids=["E16", "E21"],
)
def test_example_counts_without_an_hour_pillar(
    calendar_service: CalendarService,
    date: tuple[int, int, int],
    zone: str,
    boundary: str,
    code: Code,
    charts: int,
    count: int,
) -> None:
    result = build_bazi_service(calendar_service).chart(
        BaziChartInput(
            moment=BirthMomentInput(
                calendar="gregorian",
                gregorian_date=GregorianDateParts(*date),
                time=UnknownTime(),
                timezone=zone,
                settings=CalendarRuleSettingsInput(year_boundary=boundary),
            ),
            gender="female",
        )
    )
    found = [
        extension.bazi_affected_fields
        for one in (result.chart, *(c.chart for c in result.candidates or ()))
        if one is not None
        for extension in one.boundary_flag_extensions
        if extension.code is code
    ]
    assert [len(pointers) for pointers in found] == [count] * charts
    for pointers in found:
        assert not any(p.startswith("/pillars/hour/") for p in pointers)


def test_pointer_vocabulary_and_order(corpus: Corpus) -> None:
    """BF-31, structural subset only. RFC 6901 tokens escape ~ and /."""
    assert len(set(VOCABULARY)) == len(VOCABULARY) == 46
    for case, cal in corpus.items():
        for ext in extend_boundary_flags(cal):
            paths = ext.bazi_affected_fields
            for path in paths:
                assert re.fullmatch(r"(?:/(?:[^~/]|~[01])*)+", path), (case, path)
                assert "*" not in path
                assert path in VOCABULARY, (case, path)
                assert not any(p.startswith(path + "/") for p in paths)
            ranks = [VOCABULARY.index(p) for p in paths]
            assert ranks == sorted(set(ranks)), (case, paths)


def test_calendar_unchanged(corpus: Corpus) -> None:
    """BF-32. Compare independent snapshots even for nonempty limitations."""
    for case, cal in corpus.items():
        before = deepcopy((cal.boundary_flags, cal.limitations))
        extensions = extend_boundary_flags(cal)
        assert (cal.boundary_flags, cal.limitations) == before, case
        assert tuple(e.code for e in extensions) == tuple(f.code for f in before[0])


def test_extension_schema_and_determinism(corpus: Corpus) -> None:
    """FR-043, US1 #4. No gender input, timestamps or identifiers."""
    cal = corpus["E2:-1"]
    first = extend_boundary_flags(cal)
    assert first == extend_boundary_flags(cal)
    assert tuple(e.code for e in first) == (JIE,)
    for ext in first:
        assert {f.name for f in fields(ext)} == {"code", "bazi_affected_fields"}
        assert isinstance(ext.code, Code)
        assert all(isinstance(p, str) for p in ext.bazi_affected_fields)
