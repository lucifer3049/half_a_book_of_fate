"""T117: boundary-sensitivity flags (US3; the true-solar-time flag is US5).

FR-014, FR-023; data-model §1.4 (both tables); research R-08 (sensitivity window,
counterfactual recomputation), R-11 (local lunar table zones); plan R3-03, R10, R12.

Synthetic events (`fakes.py`); `AnchoredEventsProvider` places 2024 驚蟄 at
2024-03-05T08:55Z (16:55 in Taipei) for the distance and isolation cases, and 2024 立春
at its real minute 2024-02-04T08:27Z. Expected `affected_fields` are literals derived
from the rules, listed in `CalendarResult` field order (shichen, jie_interval,
is_after_lichun, year_pillar, year_pillar_by_boundary.lichun / .lunar_new_year,
month_pillar, day_pillar, hour_pillar, judgment_date, effective_date,
lunar_date_original, lunar_date_effective):

- 17:05 after a 16:55 驚蟄: moving the instant to 16:54 changes the jie interval and
  the month (丁卯 → 丙寅) only; moving the judgment time to 16:59 changes 酉 → 申 and
  the hour pillar only.
- Late zi 2024-06-18 23:30 (癸丑 day, next day 甲寅): `advance` → `no_advance` moves
  the day 甲寅 → 癸丑, the effective date 06-19 → 06-18 and, with
  `follow_day_pillar`, the hour 甲子 → 壬子 (五鼠遁 甲 → 甲子, 癸 → 壬子).
- Fact flags use the fixed table of data-model §1.4.
"""

from __future__ import annotations

import importlib.resources
from collections.abc import Iterable
from datetime import date
from typing import Final

import pytest

from hbof.calendar import (
    BirthMomentInput,
    BoundaryFlag,
    BoundaryFlagCode,
    CalendarResult,
    CalendarService,
    LimitationCode,
)
from hbof.calendar.data.local_lunar_table_regions import LOCAL_LUNAR_TABLE_REGIONS
from tests.unit.calendar.fakes import AnchoredEventsProvider
from tests.unit.calendar.partial_support import (
    NO_ADVANCE,
    flag,
    flag_codes,
    limitation_codes,
    minute_input,
    reference_synthetic_calendar,
    shichen_input,
    synthetic_service,
    unknown_input,
    utc,
)

NEAR_JIE: Final = BoundaryFlagCode.NEAR_JIE_TRANSITION
NEAR_SHICHEN: Final = BoundaryFlagCode.NEAR_SHICHEN_BOUNDARY
LATE_ZI: Final = BoundaryFlagCode.LATE_ZI_HOUR
YEAR_DIFFERS: Final = BoundaryFlagCode.YEAR_BOUNDARY_DIFFERS
DST: Final = BoundaryFlagCode.DST_IN_EFFECT
TST_SENSITIVE: Final = BoundaryFlagCode.TRUE_SOLAR_TIME_SENSITIVE
LEAP: Final = BoundaryFlagCode.LEAP_MONTH
LOCAL_TABLE: Final = BoundaryFlagCode.LOCAL_LUNAR_TABLE_MAY_DIFFER

LATE_ZI_FOLLOW_FIELDS: Final = (
    "day_pillar",
    "hour_pillar",
    "effective_date",
    "lunar_date_effective",
)
WINDOW_FIELDS: Final = ("moment.window_start_utc", "moment.window_end_utc")
LOCAL_TABLE_FIELDS: Final = (
    "lunar_date_original",
    "lunar_date_effective",
    "year_pillar_by_boundary.lunar_new_year",
)


@pytest.fixture(scope="module")
def service() -> CalendarService:
    return synthetic_service()


@pytest.fixture(scope="module")
def jingzhe_1655() -> CalendarService:
    """2024 驚蟄 at 16:55 Asia/Taipei (2024-03-05T08:55Z)."""
    return synthetic_service(
        AnchoredEventsProvider(year=2024, term_index=4, instant=utc("2024-03-05T08:55"))
    )


@pytest.fixture(scope="module")
def lichun_1627() -> CalendarService:
    """2024 立春 at 16:27 Asia/Taipei (2024-02-04T08:27Z)."""
    return synthetic_service(
        AnchoredEventsProvider(year=2024, term_index=2, instant=utc("2024-02-04T08:27"))
    )


def _resolve(service: CalendarService, inp: BirthMomentInput) -> CalendarResult:
    result = service.resolve_birth_moment(inp)
    _assert_all_flags_name_fields(result.boundary_flags)
    return result


def _assert_all_flags_name_fields(flags: Iterable[BoundaryFlag]) -> None:
    for item in flags:
        assert item.affected_fields, f"{item.code} without affected_fields"


def _required(result: CalendarResult, code: BoundaryFlagCode) -> BoundaryFlag:
    found = flag(result, code)
    assert found is not None, f"{code} missing; flags: {flag_codes(result)}"
    return found


# --- NEAR_JIE_TRANSITION (grade A) ----------------------------------------------------


def test_same_minute_as_the_jie_is_flagged_at_distance_zero(
    jingzhe_1655: CalendarService,
) -> None:
    result = _resolve(jingzhe_1655, minute_input("2024-03-05", 16, 55))
    near = _required(result, NEAR_JIE)
    assert near.distance_minutes == 0
    assert near.reference_instant_utc == utc("2024-03-05T08:55")


@pytest.mark.parametrize(
    ("hour", "minute", "flagged"),
    [(16, 25, True), (16, 24, False), (17, 25, True), (17, 26, False)],
    ids=["30-before", "31-before", "30-after", "31-after"],
)
def test_sensitivity_window_is_30_minutes_inclusive(
    jingzhe_1655: CalendarService, hour: int, minute: int, flagged: bool
) -> None:
    result = _resolve(jingzhe_1655, minute_input("2024-03-05", hour, minute))
    near = flag(result, NEAR_JIE)
    assert (near is not None) is flagged
    if near is not None:
        assert near.distance_minutes == 30


def test_jie_and_shichen_counterfactuals_are_isolated(
    jingzhe_1655: CalendarService,
) -> None:
    """SPEC-003: 驚蟄 16:55, birth 17:05 (酉) — both flags, disjoint fields."""
    result = _resolve(jingzhe_1655, minute_input("2024-03-05", 17, 5))
    near_jie = _required(result, NEAR_JIE)
    near_shichen = _required(result, NEAR_SHICHEN)
    assert near_jie.distance_minutes == 10
    assert near_shichen.distance_minutes == 5
    assert near_jie.affected_fields == ("jie_interval", "month_pillar")
    assert near_shichen.affected_fields == ("shichen", "hour_pillar")
    for name in ("shichen", "hour_pillar", "day_pillar", "lunar_date_effective"):
        assert name not in near_jie.affected_fields
    for name in ("jie_interval", "month_pillar", "year_pillar_by_boundary.lichun"):
        assert name not in near_shichen.affected_fields


def test_near_lichun_also_names_the_year(lichun_1627: CalendarService) -> None:
    result = _resolve(lichun_1627, minute_input("2024-02-04", 16, 30))
    assert _required(result, NEAR_JIE).affected_fields == (
        "jie_interval",
        "is_after_lichun",
        "year_pillar",
        "year_pillar_by_boundary.lichun",
        "month_pillar",
    )
    lunar_boundary = _resolve(
        lichun_1627,
        minute_input(
            "2024-02-04", 16, 30, settings={"year_boundary": "lunar_new_year"}
        ),
    )
    assert _required(lunar_boundary, NEAR_JIE).affected_fields == (
        "jie_interval",
        "is_after_lichun",
        "year_pillar_by_boundary.lichun",
        "month_pillar",
    )


# --- NEAR_SHICHEN_BOUNDARY (grade A) --------------------------------------------------


@pytest.mark.parametrize(
    ("hour", "minute", "distance", "fields"),
    [
        (10, 50, 10, ("shichen", "hour_pillar")),
        (10, 30, 30, ("shichen", "hour_pillar")),
        (10, 29, None, None),
        (
            22,
            50,
            10,
            (
                "shichen",
                "day_pillar",
                "hour_pillar",
                "effective_date",
                "lunar_date_effective",
            ),
        ),
    ],
    ids=["10:50", "10:30", "10:29", "22:50"],
)
def test_near_shichen_boundary(
    service: CalendarService,
    hour: int,
    minute: int,
    distance: int | None,
    fields: tuple[str, ...] | None,
) -> None:
    result = _resolve(service, minute_input("2024-06-18", hour, minute))
    near = flag(result, NEAR_SHICHEN)
    if fields is None:
        assert near is None
        return
    assert near is not None
    assert near.distance_minutes == distance
    assert near.affected_fields == fields


def test_near_midnight_changes_the_judgment_date_not_the_day_pillar(
    service: CalendarService,
) -> None:
    """00:10 early zi vs 23:59 late zi of the previous day (advance + follow)."""
    result = _resolve(service, minute_input("2024-06-19", 0, 10))
    near = _required(result, NEAR_SHICHEN)
    assert near.distance_minutes == 10
    assert near.affected_fields == ("shichen", "judgment_date", "lunar_date_original")


# --- LATE_ZI_HOUR (grade A) -----------------------------------------------------------


@pytest.mark.parametrize(
    ("settings", "fields"),
    [
        (None, LATE_ZI_FOLLOW_FIELDS),
        ({"late_zi_day": "no_advance"}, LATE_ZI_FOLLOW_FIELDS),
        (
            {"late_zi_day": "no_advance", "late_zi_hour_stem_basis": "next_day"},
            ("day_pillar", "effective_date", "lunar_date_effective"),
        ),
        (
            {"late_zi_hour_stem_basis": "original_day"},
            ("day_pillar", "effective_date", "lunar_date_effective"),
        ),
    ],
    ids=["advance-follow", "no_advance-follow", "no_advance-next_day", "original_day"],
)
def test_late_zi_flips_only_late_zi_day(
    service: CalendarService,
    settings: dict[str, object] | None,
    fields: tuple[str, ...],
) -> None:
    result = _resolve(service, minute_input("2024-06-18", 23, 30, settings=settings))
    late = _required(result, LATE_ZI)
    assert late.affected_fields == fields
    assert late.related_setting == "late_zi_day"


def test_no_late_zi_flag_before_23(service: CalendarService) -> None:
    result = _resolve(service, minute_input("2024-06-18", 22, 59))
    assert flag(result, LATE_ZI) is None


# --- YEAR_BOUNDARY_DIFFERS ------------------------------------------------------------


def test_year_boundaries_differ_between_lichun_and_new_year(
    service: CalendarService,
) -> None:
    """Synthetic 2024: 立春 2024-02-03 (+08:00), 正月初一 2024-02-10 → 甲辰 vs 癸卯."""
    reference = reference_synthetic_calendar(2023, 2024)
    assert reference.to_lunar(date(2024, 2, 5)).lunar_year == 2023
    differs = _required(
        _resolve(service, minute_input("2024-02-05", 12, 0)), YEAR_DIFFERS
    )
    assert differs.affected_fields == ("year_pillar",)
    assert differs.related_setting == "year_boundary"
    same = _resolve(service, minute_input("2024-06-18", 12, 0))
    assert flag(same, YEAR_DIFFERS) is None


# --- Fact flags (fixed table) ---------------------------------------------------------


def test_dst_in_effect_grade_a(service: CalendarService) -> None:
    summer = _resolve(service, minute_input("1979-08-15", 7, 30))
    assert _required(summer, DST).affected_fields == ("moment.local_standard",)
    for day in ("2024-01-15", "2024-07-15"):  # Dublin: dst −1h in winter, 0 in summer
        dublin = _resolve(service, minute_input(day, 12, 0, zone="Europe/Dublin"))
        assert flag(dublin, DST) is None


def test_leap_month_names_the_leap_lunar_dates(service: CalendarService) -> None:
    """Synthetic 2023 has 閏二月 2023-03-22 … 04-19 (independent construction)."""
    reference = reference_synthetic_calendar(2023, 2023)
    assert not reference.to_lunar(date(2023, 3, 21)).is_leap_month
    for day in (date(2023, 3, 22), date(2023, 3, 25), date(2023, 4, 19)):
        assert reference.to_lunar(day).is_leap_month
    assert not reference.to_lunar(date(2023, 4, 20)).is_leap_month

    inside = _resolve(service, minute_input("2023-03-25", 12, 0))
    assert _required(inside, LEAP).affected_fields == (
        "lunar_date_original",
        "lunar_date_effective",
    )
    leaving = _resolve(service, minute_input("2023-04-19", 23, 30))
    assert _required(leaving, LEAP).affected_fields == ("lunar_date_original",)
    entering = _resolve(service, minute_input("2023-03-21", 23, 30))
    assert _required(entering, LEAP).affected_fields == ("lunar_date_effective",)
    outside = _resolve(service, minute_input("2023-06-18", 12, 0))
    assert flag(outside, LEAP) is None


#: research R-11: Korea and Vietnam plus their tzdb backward links `ROK` (= Asia/Seoul,
#: owner decision 2026-12-17) and `Asia/Saigon` (= Asia/Ho_Chi_Minh).
LOCAL_TABLE_ZONES: Final = (
    "Asia/Seoul",
    "ROK",
    "Asia/Pyongyang",
    "Asia/Ho_Chi_Minh",
    "Asia/Saigon",
)


def _tzdata_links() -> dict[str, str]:
    """`link → target` from the locked package's `tzdata.zi` (`L target link` lines)."""
    text = (
        importlib.resources.files("tzdata")
        .joinpath("zoneinfo", "tzdata.zi")
        .read_text(encoding="utf-8")
    )
    rows = (line.split() for line in text.splitlines())
    return {row[2]: row[1] for row in rows if len(row) == 3 and row[0] == "L"}


def test_local_lunar_table_zone_list_is_research_r11() -> None:
    assert frozenset(LOCAL_TABLE_ZONES) == LOCAL_LUNAR_TABLE_REGIONS


def test_local_lunar_table_zone_list_holds_every_tzdata_link() -> None:
    """A link to a listed zone, or a listed link's target, is listed too (R-11)."""
    links = _tzdata_links()
    for link, target in links.items():
        assert (link in LOCAL_LUNAR_TABLE_REGIONS) == (
            target in LOCAL_LUNAR_TABLE_REGIONS
        ), (link, target)


@pytest.mark.parametrize("zone", LOCAL_TABLE_ZONES)
def test_local_lunar_table_may_differ(service: CalendarService, zone: str) -> None:
    result = _resolve(service, minute_input("2024-06-18", 12, 0, zone=zone))
    assert _required(result, LOCAL_TABLE).affected_fields == LOCAL_TABLE_FIELDS
    lunar_boundary = _resolve(
        service,
        minute_input(
            "2024-06-18", 12, 0, zone=zone, settings={"year_boundary": "lunar_new_year"}
        ),
    )
    assert _required(lunar_boundary, LOCAL_TABLE).affected_fields == (
        *LOCAL_TABLE_FIELDS,
        "year_pillar",
    )
    window = _resolve(service, unknown_input("2024-06-18", zone=zone))
    assert _required(window, LOCAL_TABLE).affected_fields == LOCAL_TABLE_FIELDS


@pytest.mark.parametrize("zone", ["Asia/Taipei", "Asia/Tokyo"])
def test_no_local_lunar_table_flag(service: CalendarService, zone: str) -> None:
    result = _resolve(service, minute_input("2024-06-18", 12, 0, zone=zone))
    assert flag(result, LOCAL_TABLE) is None


# --- Counterfactuals never re-run entry checks or clock resolution (SPEC-003) ---------


def test_counterfactual_at_the_lower_range_end(service: CalendarService) -> None:
    """1900-01-01 00:00 → counterfactual 1899-12-31 23:59 (buffer year, no error)."""
    result = _resolve(service, minute_input("1900-01-01", 0, 0))
    near = _required(result, NEAR_SHICHEN)
    assert near.distance_minutes == 0
    assert near.affected_fields == ("shichen", "judgment_date", "lunar_date_original")


def test_counterfactual_at_the_upper_range_end(service: CalendarService) -> None:
    """2100-12-31 23:45 → counterfactual 2101-01-01 00:00 (buffer year, no error)."""
    result = _resolve(service, minute_input("2100-12-31", 23, 45))
    near = _required(result, NEAR_SHICHEN)
    assert near.distance_minutes == 15
    assert near.affected_fields == ("shichen", "judgment_date", "lunar_date_original")
    assert _required(result, LATE_ZI).affected_fields == LATE_ZI_FOLLOW_FIELDS


def test_counterfactual_after_the_dst_gap(service: CalendarService) -> None:
    """1979-07-01 01:10 (+09:00) is 00:10 standard; 23:59 standard needs no clock."""
    result = _resolve(service, minute_input("1979-07-01", 1, 10))
    assert _required(result, NEAR_SHICHEN).distance_minutes == 10
    assert flag(result, DST) is not None


def test_counterfactual_before_the_repeated_hour(service: CalendarService) -> None:
    """1979-09-30 22:50 (+09:00) is 21:50 standard: 50 min from 21:00, 70 from 23:00."""
    result = _resolve(service, minute_input("1979-09-30", 22, 50))
    assert flag(result, NEAR_SHICHEN) is None
    assert flag(result, DST) is not None


# --- Grades B, C, D (data-model §1.4 window table; plan R10, R12) ---------------------


def test_windows_never_carry_moment_flags(service: CalendarService) -> None:
    edge = synthetic_service(
        AnchoredEventsProvider(year=2024, term_index=4, instant=utc("2024-03-05T16:20"))
    )  # 驚蟄 at 2024-03-06 00:20 Taipei: 20 min after the 03-05 window ends
    before = _resolve(edge, unknown_input("2024-03-05"))
    assert flag(before, NEAR_JIE) is None
    assert before.candidates == ()
    assert LimitationCode.TRANSITION_WITHIN_WINDOW not in limitation_codes(before)
    holding = _resolve(edge, unknown_input("2024-03-06"))
    assert flag(holding, NEAR_JIE) is None
    assert len(holding.candidates) == 2
    assert LimitationCode.TRANSITION_WITHIN_WINDOW in limitation_codes(holding)
    grade_b = _resolve(service, shichen_input("2024-06-18", 4))  # 辰 07:00–09:00
    assert flag(grade_b, NEAR_SHICHEN) is None
    assert flag(grade_b, NEAR_JIE) is None


@pytest.mark.parametrize(
    ("day", "zone", "flagged"),
    [
        ("1979-07-01", "Asia/Taipei", True),
        ("1979-08-15", "Asia/Taipei", True),
        ("1979-09-30", "Asia/Taipei", True),
        ("1979-10-01", "Asia/Taipei", False),
        ("1945-09-21", "Asia/Taipei", False),
        ("2010-11-06", "America/St_Johns", True),
        ("2010-11-07", "America/St_Johns", True),
    ],
)
def test_dst_in_effect_on_any_part_of_the_window(
    service: CalendarService, day: str, zone: str, flagged: bool
) -> None:
    result = _resolve(service, unknown_input(day, zone=zone))
    dst = flag(result, DST)
    assert (dst is not None) is flagged
    if dst is not None:
        assert dst.affected_fields == WINDOW_FIELDS


def test_late_zi_flag_only_for_grade_b(service: CalendarService) -> None:
    grade_c = _resolve(service, unknown_input("1996-06-18"))
    assert flag(grade_c, LATE_ZI) is None
    grade_b = _resolve(service, shichen_input("2024-06-18", 0, "late"))
    assert _required(grade_b, LATE_ZI).affected_fields == LATE_ZI_FOLLOW_FIELDS


def test_grade_b_late_zi_under_dst(service: CalendarService) -> None:
    """(c) clock early zi = 08-14 late zi → flagged; (d) clock late zi = 亥 → not."""
    early = _resolve(service, shichen_input("1979-08-15", 0, "early"))
    assert _required(early, LATE_ZI).affected_fields == LATE_ZI_FOLLOW_FIELDS
    late = _resolve(service, shichen_input("1979-08-15", 0, "late"))
    assert flag(late, LATE_ZI) is None


def test_leap_month_on_windows_lists_only_determined_dates(
    service: CalendarService,
) -> None:
    """Synthetic 1971 閏七月 starts 1971-08-21; New York is on EDT (−04:00).

    Grade C 1971-09-01: standard window 08-31 23:00 … 09-01 22:59, both dates in the
    leap month. `advance`: one effective date, two judgment dates → only
    `lunar_date_effective`; `no_advance`: both lunar dates null → no flag.
    """
    reference = reference_synthetic_calendar(1971, 1971)
    for day in (date(1971, 8, 31), date(1971, 9, 1)):
        assert reference.to_lunar(day).is_leap_month
    advance = _resolve(service, unknown_input("1971-09-01", zone="America/New_York"))
    assert _required(advance, LEAP).affected_fields == ("lunar_date_effective",)
    no_advance = _resolve(
        service,
        unknown_input("1971-09-01", zone="America/New_York", settings=NO_ADVANCE),
    )
    assert no_advance.lunar_date_original is None
    assert no_advance.lunar_date_effective is None
    assert flag(no_advance, LEAP) is None


def test_year_boundary_differs_on_windows(
    service: CalendarService, lichun_1627: CalendarService
) -> None:
    differs = _resolve(service, unknown_input("2024-02-05"))
    assert _required(differs, YEAR_DIFFERS).affected_fields == ("year_pillar",)
    with_candidates = _resolve(lichun_1627, unknown_input("2024-02-04"))
    assert len(with_candidates.candidates) == 2
    assert flag(with_candidates, YEAR_DIFFERS) is None


def test_windows_never_carry_the_true_solar_time_flag(
    service: CalendarService,
) -> None:
    result = _resolve(
        service,
        unknown_input(
            "2024-06-18", settings={"true_solar_time": "on"}, longitude=121.5
        ),
    )
    assert flag(result, TST_SENSITIVE) is None
