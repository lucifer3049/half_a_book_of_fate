"""T089: pure solar-term rules on synthetic events (no ephemeris).

FR-006–FR-009; data-model §1.1, §2.5; research R-08 (rounding).

- Exact instants are rounded half-up to the minute: 30.000 s rounds up, 29.999 s down.
- Jie intervals are left-closed / right-open on the rounded minute: `t == T_min` is
  after the handover; an instant with seconds (LMT offsets) uses the same inequality.
- Zhongqi never change the interval; 大雪 → 小寒 crosses the Gregorian year; 立春
  switches the year boundary and the 寅 month at the same minute.
- The 24 terms of a year are strictly increasing, 14–16.5 days apart.
- Comparisons use absolute time only (FR-009): the zone an instant is expressed in
  does not matter.
- 「該年立春」 is the 立春 of the instant's UTC+8 Gregorian year (`lunar_table_basis =
  utc_plus_8`; owner decision 2026-12-17), whatever zone the instant is expressed in.

The synthetic instants below are arbitrary (not astronomy) and are chosen only to have
the right structure and the second values each rule needs.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, date, datetime, time, timedelta, timezone

import pytest

from hbof.calendar import SolarTerm, SolarTermCode
from hbof.calendar.domain.models import SolarTermKind
from hbof.calendar.domain.solar_terms import (
    build_year_terms,
    is_at_or_after,
    jie_interval_at,
    lichun_reference_year,
    round_to_minute,
)

MINUTE = timedelta(minutes=1)
#: Mean spacing of the synthetic terms (365.2422 / 24 days ≈ 15.218 days).
SPACING = timedelta(days=365.2422 / 24)


def local(
    year: int, month: int, day: int, hour: int = 0, minute: int = 0, second: int = 0
) -> datetime:
    """A naive local date-time (a clock reading, or a local standard time)."""
    return datetime.combine(date(year, month, day), time(hour, minute, second))


def _synthetic_instants(year: int) -> list[datetime]:
    """24 instants from a nominal 小寒 on January 5, 10:00:20 UTC, evenly spaced."""
    first = datetime(year, 1, 5, 10, 0, 20, tzinfo=UTC)
    return [first + index * SPACING for index in range(24)]


def _terms(*years: int) -> tuple[SolarTerm, ...]:
    return tuple(
        term for year in years for term in build_year_terms(_synthetic_instants(year))
    )


def _term(terms: Sequence[SolarTerm], code: SolarTermCode, year: int) -> SolarTerm:
    return next(
        term
        for term in terms
        if term.code is code and term.instant_utc_exact.year == year
    )


# --- Rounding (R-08) ----------------------------------------------------------------


@pytest.mark.parametrize(
    ("exact", "rounded"),
    [
        (datetime(2024, 2, 4, 8, 26, 30, tzinfo=UTC), local(2024, 2, 4, 8, 27)),
        (
            datetime(2024, 2, 4, 8, 26, 29, 999_000, tzinfo=UTC),
            local(2024, 2, 4, 8, 26),
        ),
        (
            datetime(2024, 2, 4, 8, 26, 29, 999_999, tzinfo=UTC),
            local(2024, 2, 4, 8, 26),
        ),
        (datetime(2024, 2, 4, 8, 26, 0, tzinfo=UTC), local(2024, 2, 4, 8, 26)),
        (
            datetime(2024, 2, 4, 8, 26, 30, 1, tzinfo=UTC),
            local(2024, 2, 4, 8, 27),
        ),
        (datetime(2024, 12, 31, 23, 59, 30, tzinfo=UTC), local(2025, 1, 1, 0, 0)),
    ],
)
def test_round_half_up_to_the_minute(exact: datetime, rounded: datetime) -> None:
    assert round_to_minute(exact) == rounded.replace(tzinfo=UTC)
    assert round_to_minute(exact).tzinfo is UTC


def test_built_terms_carry_code_kind_longitude_and_both_instants() -> None:
    instants = _synthetic_instants(2024)
    terms = build_year_terms(instants)
    assert [term.code for term in terms] == list(SolarTermCode)
    for term, exact in zip(terms, instants, strict=True):
        assert term.kind is term.code.kind
        assert term.longitude_deg == term.code.longitude_deg
        assert term.instant_utc_exact == exact
        assert term.instant_utc == round_to_minute(exact)
        assert term.instant_utc.second == 0
        assert term.instant_utc.microsecond == 0
    kinds = [term.kind for term in terms]
    assert kinds == [SolarTermKind.JIE, SolarTermKind.ZHONGQI] * 12


# --- Invariants -----------------------------------------------------------------------


def test_terms_are_strictly_increasing_and_14_to_16_5_days_apart() -> None:
    terms = build_year_terms(_synthetic_instants(2024))
    for previous, current in zip(terms, terms[1:], strict=False):
        gap = current.instant_utc_exact - previous.instant_utc_exact
        assert timedelta(days=14) <= gap <= timedelta(days=16.5)


def test_wrong_count_is_rejected() -> None:
    with pytest.raises(ValueError, match="24"):
        build_year_terms(_synthetic_instants(2024)[:23])


def test_unordered_terms_are_rejected() -> None:
    instants = _synthetic_instants(2024)
    instants[5], instants[6] = instants[6], instants[5]
    with pytest.raises(ValueError, match="increasing"):
        build_year_terms(instants)


@pytest.mark.parametrize("gap_days", [13.9, 16.6])
def test_implausible_gap_is_rejected(gap_days: float) -> None:
    instants = _synthetic_instants(2024)
    shift = timedelta(days=gap_days) - SPACING
    shifted = instants[:10] + [instant + shift for instant in instants[10:]]
    with pytest.raises(ValueError, match="gap"):
        build_year_terms(shifted)


def test_naive_instants_are_rejected() -> None:
    instants = _synthetic_instants(2024)
    instants[3] = instants[3].replace(tzinfo=None)
    with pytest.raises(ValueError, match="aware"):
        build_year_terms(instants)


# --- Jie intervals (FR-007) -----------------------------------------------------------


def test_handover_minute_is_after_the_transition() -> None:
    terms = _terms(2024)
    jingzhe = _term(terms, SolarTermCode.JINGZHE, 2024)
    at = jie_interval_at(terms, jingzhe.instant_utc)
    assert at.start_jie == jingzhe
    assert at.month_branch == 3
    before = jie_interval_at(terms, jingzhe.instant_utc - MINUTE)
    assert before.end_jie == jingzhe
    assert before.month_branch == 2


def test_instants_with_seconds_use_the_same_inequality() -> None:
    terms = _terms(2024)
    qingming = _term(terms, SolarTermCode.QINGMING, 2024)
    just_before = qingming.instant_utc - timedelta(seconds=17)
    just_after = qingming.instant_utc + timedelta(seconds=17)
    assert jie_interval_at(terms, just_before).end_jie == qingming
    assert jie_interval_at(terms, just_after).start_jie == qingming
    assert not is_at_or_after(just_before, qingming)
    assert is_at_or_after(just_after, qingming)
    assert is_at_or_after(qingming.instant_utc, qingming)


def test_comparison_uses_the_rounded_minute_not_the_exact_instant() -> None:
    terms = _terms(2024)
    lixia = _term(terms, SolarTermCode.LIXIA, 2024)
    # Synthetic exact seconds are not on the minute, so the two thresholds differ.
    assert lixia.instant_utc != lixia.instant_utc_exact
    earlier = min(lixia.instant_utc, lixia.instant_utc_exact)
    later = max(lixia.instant_utc, lixia.instant_utc_exact)
    probe = earlier + (later - earlier) / 2
    assert is_at_or_after(probe, lixia) is (probe >= lixia.instant_utc)


def test_zhongqi_does_not_change_the_interval() -> None:
    terms = _terms(2024)
    yushui = _term(terms, SolarTermCode.YUSHUI, 2024)
    before = jie_interval_at(terms, yushui.instant_utc - MINUTE)
    after = jie_interval_at(terms, yushui.instant_utc + MINUTE)
    at = jie_interval_at(terms, yushui.instant_utc)
    assert before == after == at
    assert before.start_jie.code is SolarTermCode.LICHUN
    assert before.end_jie.code is SolarTermCode.JINGZHE
    assert before.zhongqi == yushui
    assert before.month_branch == 2


def test_daxue_to_xiaohan_crosses_the_year() -> None:
    terms = _terms(2023, 2024)
    daxue = _term(terms, SolarTermCode.DAXUE, 2023)
    dongzhi = _term(terms, SolarTermCode.DONGZHI, 2023)
    xiaohan = _term(terms, SolarTermCode.XIAOHAN, 2024)
    for instant in (
        daxue.instant_utc,
        datetime(2023, 12, 31, 23, 59, tzinfo=UTC),
        datetime(2024, 1, 1, 0, 0, tzinfo=UTC),
        xiaohan.instant_utc - MINUTE,
    ):
        interval = jie_interval_at(terms, instant)
        assert interval.start_jie == daxue
        assert interval.end_jie == xiaohan
        assert interval.zhongqi == dongzhi
        assert interval.month_branch == 0
    after = jie_interval_at(terms, xiaohan.instant_utc)
    assert after.start_jie == xiaohan
    assert after.month_branch == 1


def test_lichun_switches_year_boundary_and_yin_month_together() -> None:
    terms = _terms(2024)
    lichun = _term(terms, SolarTermCode.LICHUN, 2024)
    before = lichun.instant_utc - MINUTE
    assert jie_interval_at(terms, before).month_branch == 1
    assert not is_at_or_after(before, lichun)
    assert jie_interval_at(terms, lichun.instant_utc).month_branch == 2
    assert is_at_or_after(lichun.instant_utc, lichun)


def test_instant_outside_the_given_terms_is_rejected() -> None:
    terms = _terms(2024)
    first = terms[0]
    with pytest.raises(ValueError, match="cover"):
        jie_interval_at(terms, first.instant_utc - MINUTE)
    last_jie = _term(terms, SolarTermCode.DAXUE, 2024)
    with pytest.raises(ValueError, match="cover"):
        jie_interval_at(terms, last_jie.instant_utc + MINUTE)


# --- Absolute time only (FR-009) ----------------------------------------------------


@pytest.mark.parametrize(
    "zone",
    [
        timezone(timedelta(hours=8)),
        timezone(-timedelta(hours=5)),
        timezone(timedelta(hours=8, minutes=5, seconds=43)),
    ],
)
def test_the_zone_of_an_instant_does_not_matter(zone: timezone) -> None:
    terms = _terms(2024)
    lichun = _term(terms, SolarTermCode.LICHUN, 2024)
    for utc_instant in (lichun.instant_utc - MINUTE, lichun.instant_utc):
        local = utc_instant.astimezone(zone)
        assert jie_interval_at(terms, local) == jie_interval_at(terms, utc_instant)
        assert is_at_or_after(local, lichun) is is_at_or_after(utc_instant, lichun)


def test_naive_instant_is_rejected() -> None:
    terms = _terms(2024)
    with pytest.raises(ValueError, match="aware"):
        jie_interval_at(terms, local(2024, 6, 1, 12, 0))


# --- 「該年立春」: the UTC+8 Gregorian year (owner decision 2026-12-17) ---------------


@pytest.mark.parametrize(
    ("instant", "year"),
    [
        (datetime(2023, 12, 31, 15, 59, tzinfo=UTC), 2023),  # 23:59 in UTC+8
        (datetime(2023, 12, 31, 16, 0, tzinfo=UTC), 2024),  # 00:00 in UTC+8
        (datetime(2023, 12, 31, 20, 0, tzinfo=UTC), 2024),  # UTC year 2023
        (datetime(2024, 12, 31, 15, 59, 59, 999_999, tzinfo=UTC), 2024),
        (datetime(1899, 12, 31, 16, 0, tzinfo=UTC), 1900),
        (datetime(2101, 1, 1, 11, 59, tzinfo=UTC), 2101),
    ],
)
def test_lichun_reference_year_is_the_utc_plus_8_year(
    instant: datetime, year: int
) -> None:
    assert lichun_reference_year(instant) == year


@pytest.mark.parametrize(
    "zone",
    [
        timezone(timedelta(hours=8)),
        timezone(-timedelta(hours=5)),
        timezone(timedelta(hours=14)),
        timezone(-timedelta(hours=12)),
    ],
)
def test_lichun_reference_year_ignores_the_zone(zone: timezone) -> None:
    for utc_instant, year in (
        (datetime(2023, 12, 31, 15, 59, tzinfo=UTC), 2023),
        (datetime(2023, 12, 31, 16, 0, tzinfo=UTC), 2024),
    ):
        assert lichun_reference_year(utc_instant.astimezone(zone)) == year


def test_lichun_reference_year_rejects_a_naive_instant() -> None:
    with pytest.raises(ValueError, match="aware"):
        lichun_reference_year(local(2024, 1, 1, 0, 0))
