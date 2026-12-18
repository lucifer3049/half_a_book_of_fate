"""T034: vectorized root finding for solar terms and new moons (research R-03, R-14).

The solver is exercised with injectable *synthetic* longitude functions whose roots are
known analytically (linear models) or checked by a sign change of the residual just
outside the returned root (non-linear models). Only the smoke tests at the end use the
real DE440s ephemeris; their expected values come from the project material
(專案素材/li-fa-he-xin.md §8.2 and §8.3), never from the code under test.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta, timezone

import numpy as np
import pytest
from numpy.typing import NDArray

from hbof.calendar.astronomy.ephemeris import Ephemeris
from hbof.calendar.astronomy.events import (
    SOLAR_TERM_LONGITUDES,
    RootNotBracketedError,
    apparent_moon_longitude,
    apparent_sun_longitude,
    elongation,
    find_crossings,
    new_moon_roots,
    new_moons,
    solar_term_roots,
    solar_terms,
    wrap180,
)

FloatArray = NDArray[np.float64]

J2000 = 2_451_545.0
JD_UNIX_EPOCH = 2_440_587.5
SECONDS_PER_DAY = 86_400.0
TOLERANCE_S = 0.01

SUN_L0, SUN_RATE = 280.460, 0.9856474
MOON_L0, MOON_RATE = 218.316, 13.176396
SYNODIC_RATE = MOON_RATE - SUN_RATE


def jd_of(year: int, month: int, day: int) -> float:
    days = (
        datetime(year, month, day, tzinfo=UTC) - datetime(1970, 1, 1, tzinfo=UTC)
    ).days
    return JD_UNIX_EPOCH + days


# --- Synthetic, injectable longitude models (degrees; input: TT Julian dates)
def linear_sun(t: FloatArray) -> FloatArray:
    return np.mod(SUN_L0 + SUN_RATE * (t - J2000), 360.0)


def wobbly_sun(t: FloatArray) -> FloatArray:
    """Mean sun plus an equation-of-centre-like term: non-linear, still monotonic."""
    d = t - J2000
    g = np.radians(357.528 + 0.9856003 * d)
    return np.mod(
        SUN_L0 + SUN_RATE * d + 1.915 * np.sin(g) + 0.020 * np.sin(2 * g), 360.0
    )


def linear_moon(t: FloatArray) -> FloatArray:
    return np.mod(MOON_L0 + MOON_RATE * (t - J2000), 360.0)


def wobbly_moon(t: FloatArray) -> FloatArray:
    d = t - J2000
    anomaly = np.radians(134.963 + 13.064993 * d)
    return np.mod(MOON_L0 + MOON_RATE * d + 6.289 * np.sin(anomaly), 360.0)


class CallRecorder:
    """Wraps a longitude function and records the size of every batch it receives."""

    def __init__(self, fn: Callable[[FloatArray], FloatArray]) -> None:
        self._fn = fn
        self.batch_sizes: list[int] = []

    def __call__(self, t: FloatArray) -> FloatArray:
        self.batch_sizes.append(int(np.size(t)))
        return self._fn(t)


def residual(fn: Callable[[FloatArray], FloatArray], t: float, target: float) -> float:
    return float(wrap180(fn(np.array([t])) - target)[0])


def assert_is_root(
    fn: Callable[[FloatArray], FloatArray], root: float, target: float
) -> None:
    """The residual changes sign across [root − 0.01 s, root + 0.01 s]."""
    step = TOLERANCE_S / SECONDS_PER_DAY
    assert residual(fn, root - step, target) < 0.0 < residual(fn, root + step, target)


def analytic_linear_roots(
    l0: float, rate: float, target: float, start: float, end: float
) -> list[float]:
    """Roots of (l0 + rate·(t − J2000) − target) ≡ 0 (mod 360) with start ≤ t < end."""
    period = 360.0 / rate
    first = J2000 + ((target - l0) % 360.0) / rate
    k = math.ceil((start - first) / period)
    roots: list[float] = []
    t = first + k * period
    while t < end:
        roots.append(t)
        k += 1
        t = first + k * period
    return roots


# --- wrap180
def test_wrap180_maps_into_half_open_interval() -> None:
    values = np.array([0.0, 360.0, 359.99, 0.01, -0.01, 180.0, -180.0, 540.0, 720.5])
    expected = np.array([0.0, 0.0, -0.01, 0.01, -0.01, -180.0, -180.0, -180.0, 0.5])

    np.testing.assert_allclose(wrap180(values), expected, atol=1e-9)


def test_wrap180_handles_the_vernal_equinox_seam() -> None:
    # Longitude just below 360° vs target 0° (春分) must be a small negative residual,
    # and just above 0° a small positive one; never ±360.
    np.testing.assert_allclose(
        wrap180(np.array([359.999, 0.001]) - 0.0), [-0.001, 0.001], atol=1e-9
    )
    np.testing.assert_allclose(
        wrap180(np.array([359.999, 0.001]) - 360.0), [-0.001, 0.001], atol=1e-9
    )


# --- Generic crossing solver
@pytest.mark.parametrize("target", [0.0, 360.0])
def test_equinox_crossing_across_the_360_seam(target: float) -> None:
    (expected,) = analytic_linear_roots(
        SUN_L0, SUN_RATE, target % 360.0, jd_of(2000, 3, 1), jd_of(2000, 4, 1)
    )

    (root,) = find_crossings(
        linear_sun,
        np.array([target]),
        np.array([jd_of(2000, 3, 18)]),
        rate_deg_per_day=SUN_RATE,
    )

    assert abs(root - expected) * SECONDS_PER_DAY <= TOLERANCE_S


def test_unbracketed_root_is_reported() -> None:
    def flat(t: FloatArray) -> FloatArray:
        return np.full_like(t, 50.0)

    with pytest.raises(RootNotBracketedError):
        find_crossings(
            flat, np.array([0.0]), np.array([jd_of(2000, 3, 18)]), rate_deg_per_day=1.0
        )


# --- 24 solar terms of one year in one vectorized solve
def test_solar_term_longitudes_run_from_xiaohan_to_dongzhi() -> None:
    assert SOLAR_TERM_LONGITUDES == (
        285,
        300,
        315,
        330,
        345,
        0,
        15,
        30,
        45,
        60,
        75,
        90,
        105,
        120,
        135,
        150,
        165,
        180,
        195,
        210,
        225,
        240,
        255,
        270,
    )


@pytest.mark.parametrize("year", [1900, 2024, 2100])
def test_solar_term_roots_match_analytic_linear_model(year: int) -> None:
    roots = solar_term_roots(year, linear_sun)

    assert roots.shape == (24,)
    for longitude, root in zip(SOLAR_TERM_LONGITUDES, roots, strict=True):
        (expected,) = analytic_linear_roots(
            SUN_L0, SUN_RATE, float(longitude), jd_of(year, 1, 1), jd_of(year + 1, 1, 1)
        )
        assert abs(root - expected) * SECONDS_PER_DAY <= TOLERANCE_S


@pytest.mark.parametrize("year", [1900, 2024, 2100])
def test_solar_term_roots_converge_on_non_linear_model(year: int) -> None:
    roots = solar_term_roots(year, wobbly_sun)

    assert np.all(np.diff(roots) > 0)
    assert jd_of(year, 1, 1) <= roots[0] and roots[-1] < jd_of(year + 1, 1, 1)
    for longitude, root in zip(SOLAR_TERM_LONGITUDES, roots, strict=True):
        assert_is_root(wobbly_sun, float(root), float(longitude))


def test_solar_terms_are_solved_as_one_batch() -> None:
    recorder = CallRecorder(wobbly_sun)

    solar_term_roots(2024, recorder)

    # ~1 guess refinement + 1 bracket evaluation + ~26 bisection steps, every call
    # carrying the whole year (24 terms) instead of one term at a time.
    assert len(recorder.batch_sizes) <= 32
    assert min(recorder.batch_sizes) >= 24


def test_batch_solution_matches_single_term_solutions() -> None:
    batch = solar_term_roots(2024, wobbly_sun)

    for longitude, root in zip(SOLAR_TERM_LONGITUDES, batch, strict=True):
        # Start each single solve from a deliberately different guess (+1.5 days).
        (single,) = find_crossings(
            wobbly_sun,
            np.array([float(longitude)]),
            np.array([root + 1.5]),
            rate_deg_per_day=SUN_RATE,
        )
        assert abs(single - root) * SECONDS_PER_DAY <= TOLERANCE_S


# --- New moons: g(t) = wrap180(λ☾ − λ☉)
def test_elongation_is_wrapped_moon_minus_sun() -> None:
    t = np.linspace(jd_of(2024, 1, 1), jd_of(2024, 2, 1), 50)
    g = elongation(wobbly_moon, wobbly_sun)

    np.testing.assert_allclose(
        g(t), wrap180(wobbly_moon(t) - wobbly_sun(t)), atol=1e-12
    )
    assert np.all(g(t) >= -180.0) and np.all(g(t) < 180.0)


def test_new_moon_roots_match_analytic_linear_model() -> None:
    start, end = jd_of(2024, 1, 1), jd_of(2025, 1, 1)
    expected = analytic_linear_roots(MOON_L0 - SUN_L0, SYNODIC_RATE, 0.0, start, end)

    roots = new_moon_roots(start, end, elongation(linear_moon, linear_sun))

    assert len(roots) == len(expected)
    for root, want in zip(roots, expected, strict=True):
        assert abs(root - want) * SECONDS_PER_DAY <= TOLERANCE_S


def test_new_moon_roots_converge_on_non_linear_model() -> None:
    start, end = jd_of(2024, 1, 1), jd_of(2025, 1, 1)
    g = elongation(wobbly_moon, wobbly_sun)
    recorder = CallRecorder(g)

    roots = new_moon_roots(start, end, recorder)

    assert len(roots) in (12, 13)
    assert start <= roots[0] and roots[-1] < end
    assert np.all((np.diff(roots) > 29.0) & (np.diff(roots) < 30.1))
    for root in roots:
        assert_is_root(g, float(root), 0.0)
    # One vectorized solve for the whole year, not one solve per lunation.
    assert len(recorder.batch_sizes) <= 32
    assert min(recorder.batch_sizes) >= len(roots)


def test_new_moon_batch_matches_single_solutions() -> None:
    start, end = jd_of(2024, 1, 1), jd_of(2025, 1, 1)
    g = elongation(wobbly_moon, wobbly_sun)

    for root in new_moon_roots(start, end, g):
        (single,) = find_crossings(
            g, np.array([0.0]), np.array([root - 1.0]), rate_deg_per_day=SYNODIC_RATE
        )
        assert abs(single - root) * SECONDS_PER_DAY <= TOLERANCE_S


# --- Smoke tests on the real DE440s ephemeris
UTC_PLUS_8 = timezone(timedelta(hours=8))


def gaps_in_days(instants: list[datetime]) -> list[float]:
    return [
        (later - earlier).total_seconds() / SECONDS_PER_DAY
        for earlier, later in zip(instants, instants[1:], strict=False)
    ]


def test_lichun_2024_matches_material_within_60_seconds(ephemeris: Ephemeris) -> None:
    # 專案素材/li-fa-he-xin.md §8.2: 2024 立春 at 台灣時間 2024-02-04 16:27 (= 08:27Z).
    reference = datetime(2024, 2, 4, 8, 27, tzinfo=UTC)

    terms = solar_terms(ephemeris, 2024)
    (lichun,) = [term for term in terms if term.longitude_deg == 315]

    assert abs((lichun.utc - reference).total_seconds()) <= 60.0


def test_real_solar_terms_of_2024_are_well_formed(ephemeris: Ephemeris) -> None:
    terms = solar_terms(ephemeris, 2024)
    sun = apparent_sun_longitude(ephemeris)

    assert tuple(term.longitude_deg for term in terms) == SOLAR_TERM_LONGITUDES
    assert all(term.utc.year == 2024 and term.utc.tzinfo is UTC for term in terms)
    gaps = gaps_in_days([term.utc for term in terms])
    assert all(14.0 <= gap <= 16.5 for gap in gaps)  # data-model §2.5 sanity bounds
    for term in terms:
        assert_is_root(sun, term.tt_jd, float(term.longitude_deg))


def test_real_new_moons_of_2025(ephemeris: Ephemeris) -> None:
    moons = new_moons(
        ephemeris,
        datetime(2025, 1, 1, tzinfo=UTC),
        datetime(2026, 1, 1, tzinfo=UTC),
    )
    g = elongation(
        apparent_moon_longitude(ephemeris), apparent_sun_longitude(ephemeris)
    )

    assert len(moons) in (12, 13)
    gaps = gaps_in_days([moon.utc for moon in moons])
    assert all(29.2 <= gap <= 29.9 for gap in gaps)
    for moon in moons:
        assert_is_root(g, moon.tt_jd, 0.0)
    # 專案素材/li-fa-he-xin.md §8.3: 2025 農曆正月初一 is 1 月 29 日, so a new moon
    # falls on 2025-01-29 in UTC+8.
    local_dates = {moon.utc.astimezone(UTC_PLUS_8).date() for moon in moons}
    assert date(2025, 1, 29) in local_dates
