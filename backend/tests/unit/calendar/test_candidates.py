"""T116: candidate sets when a window crosses a jie (US3).

FR-022 (跨「節」交接與年柱唯一性, 日期不唯一處理); data-model §2.11, §2.14; plan R3-07,
R12; spec US3 #2, #3, #5.

The service runs on synthetic events. `AnchoredEventsProvider` shifts every synthetic
solar term so that one jie falls at a chosen minute: 2024 立春 at 2024-02-04T08:27Z and
2024 驚蟄 at 2024-03-05T02:23Z (the real minutes of `solar_terms.csv`; here they only
place the synthetic transition). Pillars are literals: 2024 立春 year 甲辰 (40), the
year before 癸卯 (39); 五虎遁 甲 → 丙寅, 癸 → 甲寅, so 癸卯 丑 month = 乙丑 (1),
甲辰 寅 = 丙寅 (2), 卯 = 丁卯 (3); day 2024-02-04 = 34 戊戌, 2024-03-05 = 4 戊辰,
1996-06-18 = 22 丙戌 (FR-017); 戊 day 巳 hour = 丁巳 (53, 五鼠遁). Lunar years come
from the shifted synthetic month table built independently
(`reference_synthetic_calendar`).
"""

from __future__ import annotations

from datetime import date
from typing import Final

import pytest

from hbof.calendar import (
    CalendarService,
    LimitationCode,
    SolarTermCode,
)
from hbof.calendar.domain.lunar_calendar import LunarCalendar
from hbof.calendar.domain.models import CandidateCondition
from tests.unit.calendar.fakes import AnchoredEventsProvider
from tests.unit.calendar.partial_support import (
    NO_ADVANCE,
    gz,
    limitation_codes,
    lunar_unknown_input,
    reference_synthetic_calendar,
    shichen_input,
    synthetic_service,
    unknown_input,
    utc,
)

LICHUN_2024: Final = utc("2024-02-04T08:27")
JINGZHE_2024: Final = utc("2024-03-05T02:23")
TRANSITION: Final = LimitationCode.TRANSITION_WITHIN_WINDOW


def _anchored(term_index: int, instant_text: str) -> AnchoredEventsProvider:
    return AnchoredEventsProvider(
        year=2024, term_index=term_index, instant=utc(instant_text)
    )


@pytest.fixture(scope="module")
def lichun_provider() -> AnchoredEventsProvider:
    return _anchored(2, "2024-02-04T08:27")


@pytest.fixture(scope="module")
def lichun_service(lichun_provider: AnchoredEventsProvider) -> CalendarService:
    return synthetic_service(lichun_provider)


@pytest.fixture(scope="module")
def lichun_reference(lichun_provider: AnchoredEventsProvider) -> LunarCalendar:
    return reference_synthetic_calendar(2023, 2024, shift=lichun_provider.shift)


@pytest.fixture(scope="module")
def jingzhe_provider() -> AnchoredEventsProvider:
    return _anchored(4, "2024-03-05T02:23")


@pytest.fixture(scope="module")
def jingzhe_service(jingzhe_provider: AnchoredEventsProvider) -> CalendarService:
    return synthetic_service(jingzhe_provider)


@pytest.fixture(scope="module")
def jingzhe_reference(jingzhe_provider: AnchoredEventsProvider) -> LunarCalendar:
    return reference_synthetic_calendar(2023, 2024, shift=jingzhe_provider.shift)


@pytest.fixture(scope="module")
def service() -> CalendarService:
    return synthetic_service()


def test_lichun_day_grade_c_lists_two_candidates(
    lichun_service: CalendarService, lichun_reference: LunarCalendar
) -> None:
    assert lichun_reference.to_lunar(date(2024, 2, 4)).lunar_year == 2023  # 癸卯
    result = lichun_service.resolve_birth_moment(unknown_input("2024-02-04"))
    assert len(result.candidates) == 2
    before, after = result.candidates
    assert before.condition is CandidateCondition.BEFORE_TRANSITION
    assert after.condition is CandidateCondition.AFTER_TRANSITION
    for candidate in result.candidates:
        assert candidate.transition.term_code is SolarTermCode.LICHUN
        assert candidate.transition.instant_utc == LICHUN_2024
        assert candidate.year_pillar_by_boundary.lunar_new_year == gz("癸卯")
    assert before.year_pillar == gz("癸卯")
    assert before.year_pillar_by_boundary.lichun == gz("癸卯")
    assert before.month_pillar == gz("乙丑")
    assert after.year_pillar == gz("甲辰")
    assert after.year_pillar_by_boundary.lichun == gz("甲辰")
    assert after.month_pillar == gz("丙寅")
    # No answer is chosen: the fields that differ between the candidates are null.
    assert result.year_pillar is None
    assert result.year_pillar_by_boundary.lichun is None
    assert result.year_pillar_by_boundary.lunar_new_year == gz("癸卯")
    assert result.month_pillar is None
    assert result.jie_interval is None
    assert result.is_after_lichun is None
    assert result.day_pillar == gz("戊戌")
    assert TRANSITION in limitation_codes(result)
    assert result.is_partial is True


def test_lichun_day_with_lunar_year_boundary_keeps_a_unique_year(
    lichun_service: CalendarService,
) -> None:
    result = lichun_service.resolve_birth_moment(
        unknown_input("2024-02-04", settings={"year_boundary": "lunar_new_year"})
    )
    assert len(result.candidates) == 2
    assert [c.year_pillar for c in result.candidates] == [gz("癸卯"), gz("癸卯")]
    assert result.year_pillar == gz("癸卯")
    assert result.month_pillar is None


def test_non_lichun_jie_day_keeps_the_year(
    jingzhe_service: CalendarService, jingzhe_reference: LunarCalendar
) -> None:
    """SPEC-007: 驚蟄 changes only the month; the 甲辰 year stays (not null)."""
    assert jingzhe_reference.to_lunar(date(2024, 3, 5)).lunar_year == 2024  # 甲辰
    result = jingzhe_service.resolve_birth_moment(unknown_input("2024-03-05"))
    assert len(result.candidates) == 2
    before, after = result.candidates
    assert (before.month_pillar, after.month_pillar) == (gz("丙寅"), gz("丁卯"))
    for candidate in result.candidates:
        assert candidate.transition.term_code is SolarTermCode.JINGZHE
        assert candidate.transition.instant_utc == JINGZHE_2024
        assert candidate.year_pillar == gz("甲辰")
        assert candidate.year_pillar_by_boundary.lichun == gz("甲辰")
        assert candidate.year_pillar_by_boundary.lunar_new_year == gz("甲辰")
    assert result.year_pillar == gz("甲辰")
    assert result.year_pillar_by_boundary.lichun == gz("甲辰")
    assert result.year_pillar_by_boundary.lunar_new_year == gz("甲辰")
    assert result.is_after_lichun is True
    assert result.month_pillar is None
    assert result.jie_interval is None
    assert result.day_pillar == gz("戊辰")


def test_grade_d_on_a_jie_day_lists_two_month_candidates(
    jingzhe_service: CalendarService, jingzhe_reference: LunarCalendar
) -> None:
    """US3 #5: the lunar date of 2024-03-05 (independent synthetic table)."""
    lunar = jingzhe_reference.to_lunar(date(2024, 3, 5))
    result = jingzhe_service.resolve_birth_moment(
        lunar_unknown_input(
            lunar.lunar_year, lunar.month, lunar.day, leap=lunar.is_leap_month
        )
    )
    assert [c.month_pillar for c in result.candidates] == [gz("丙寅"), gz("丁卯")]
    assert result.year_pillar == gz("甲辰")


def test_grade_b_shichen_holding_a_jie_lists_candidates(
    jingzhe_service: CalendarService,
) -> None:
    """巳 (clock 09:00–11:00 = UTC 01:00–03:00) holds 驚蟄 02:23Z."""
    result = jingzhe_service.resolve_birth_moment(shichen_input("2024-03-05", 5))
    assert [c.month_pillar for c in result.candidates] == [gz("丙寅"), gz("丁卯")]
    assert result.hour_pillar == gz("丁巳")
    assert result.day_pillar == gz("戊辰")
    assert TRANSITION in limitation_codes(result)


def test_grade_b_shichen_without_a_jie_has_no_candidates(
    jingzhe_service: CalendarService,
) -> None:
    result = jingzhe_service.resolve_birth_moment(shichen_input("2024-03-05", 6))
    assert result.candidates == ()
    assert result.month_pillar == gz("丁卯")
    assert TRANSITION not in limitation_codes(result)


@pytest.mark.parametrize(
    ("day", "month"), [("2024-03-04", "丙寅"), ("2024-03-06", "丁卯")]
)
def test_days_without_a_transition_have_no_candidates(
    jingzhe_service: CalendarService, day: str, month: str
) -> None:
    result = jingzhe_service.resolve_birth_moment(unknown_input(day))
    assert result.candidates == ()
    assert result.month_pillar == gz(month)
    assert result.jie_interval is not None
    assert TRANSITION not in limitation_codes(result)


def test_grade_c_late_zi_never_lists_the_next_day(service: CalendarService) -> None:
    """FR-022: the input day's late zi counts as that day (1996-06-18 → 丙戌)."""
    result = service.resolve_birth_moment(unknown_input("1996-06-18"))
    assert result.day_pillar == gz("丙戌")
    assert result.candidates == ()


def test_dst_date_ambiguity_never_lists_day_candidates(
    service: CalendarService,
) -> None:
    """plan R12: an ambiguous date nulls the day pillar; candidates are only for jie."""
    grade_c = service.resolve_birth_moment(
        unknown_input("1979-08-15", settings=NO_ADVANCE)
    )
    assert grade_c.candidates == ()
    assert grade_c.day_pillar is None
    grade_b = service.resolve_birth_moment(shichen_input("1979-09-30", 0, "late"))
    assert grade_b.candidates == ()
    assert grade_b.day_pillar is None
