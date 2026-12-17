"""T146: equation of time adapter (US5; research R-12; data-model §2.4).

`EoT = (GAST − RA☉ + 12 h) − UT1`, wrapped into `[−12 h, +12 h)`, reported in whole
seconds rounded half away from zero (data-model §2.4「整數秒，四捨五入」).

- The pure parts (wrap, combination of the three angles, rounding) are checked with
  synthetic numbers.
- On the real DE440s ephemeris only the sign convention and the yearly range are
  checked here, against the material (li-fa-he-xin.md §2.7: "全年約在負 14 分鐘到正 16
  分鐘之間"; apparent solar time ahead of the clock is positive: early November is the
  yearly maximum, mid-February the minimum). The ≤ 30 s agreement with the independent
  PyEphem fixture is T147.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone

import pytest

from hbof.calendar.astronomy.ephemeris import Ephemeris
from hbof.calendar.astronomy.equation_of_time import (
    HALF_DAY_SECONDS,
    equation_of_time_exact_seconds,
    equation_of_time_from_sidereal,
    equation_of_time_seconds,
    normalize_seconds,
    round_half_away_from_zero,
)

# --- Pure parts ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("seconds", "expected"),
    [
        (0.0, 0.0),
        (100.0, 100.0),
        (-100.0, -100.0),
        (86_300.0, -100.0),
        (-86_300.0, 100.0),
        (43_199.5, 43_199.5),
        (43_200.0, -43_200.0),
        (-43_200.0, -43_200.0),
        (-43_201.0, 43_199.0),
        (172_900.0, 100.0),
    ],
)
def test_normalize_wraps_into_plus_minus_twelve_hours(
    seconds: float, expected: float
) -> None:
    assert HALF_DAY_SECONDS == 43_200
    assert normalize_seconds(seconds) == pytest.approx(expected, abs=1e-9)


@pytest.mark.parametrize(
    ("gast", "ra", "ut1", "expected"),
    [
        # Sun on the Greenwich meridian at 12:00 UT1: apparent = mean, EoT 0.
        (1.0, 1.0, 12.0, 0.0),
        # Apparent noon 15 minutes before 12:00 UT1 → sundial ahead: +900 s.
        (1.0, 0.75, 12.0, 900.0),
        # Sundial behind by 14 minutes: −840 s.
        (6.0, 6.0 + 14 / 60, 12.0, -840.0),
        # Wrap across 24 h: GAST 23.9 h, RA 0.1 h, UT1 11.5 h → 24.3 h − 24 h = 0.3 h.
        (23.9, 0.1, 11.5, 1080.0),
        # And the other way: GAST 0.1 h, RA 23.9 h, UT1 12.5 h → −24.3 h + 24 h.
        (0.1, 23.9, 12.5, -1080.0),
    ],
)
def test_combination_of_sidereal_time_right_ascension_and_ut1(
    gast: float, ra: float, ut1: float, expected: float
) -> None:
    value = equation_of_time_from_sidereal(
        gast_hours=gast, sun_ra_hours=ra, ut1_hours=ut1
    )
    assert value == pytest.approx(expected, abs=1e-6)
    assert -HALF_DAY_SECONDS <= value < HALF_DAY_SECONDS


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (0.0, 0),
        (0.4, 0),
        (0.5, 1),
        (1.5, 2),
        (2.5, 3),
        (-0.4, 0),
        (-0.5, -1),
        (-2.5, -3),
        (-853.49, -853),
        (987.51, 988),
    ],
)
def test_rounding_is_half_away_from_zero(value: float, expected: int) -> None:
    rounded = round_half_away_from_zero(value)
    assert rounded == expected
    assert type(rounded) is int


# --- Real ephemeris: sign convention and range ---------------------------------------


def _noon(year: int, month: int, day: int) -> datetime:
    return datetime(year, month, day, 12, tzinfo=UTC)


def test_sign_convention(ephemeris: Ephemeris) -> None:
    """Early November positive (≈ +16 min), mid-February negative (≈ −14 min)."""
    november = equation_of_time_seconds(ephemeris, _noon(2024, 11, 3))
    february = equation_of_time_seconds(ephemeris, _noon(2024, 2, 11))
    assert 15 * 60 < november < 17 * 60
    assert -15 * 60 < february < -13 * 60


@pytest.mark.parametrize("year", [1900, 2024, 2100])
def test_yearly_range_is_about_minus_14_to_plus_16_minutes(
    ephemeris: Ephemeris, year: int
) -> None:
    start = datetime(year, 1, 1, tzinfo=UTC)
    values = [
        equation_of_time_seconds(ephemeris, start + timedelta(days=day))
        for day in range(0, 366, 3)
    ]
    assert all(abs(value) <= 17 * 60 for value in values)
    assert max(values) > 16 * 60
    assert min(values) < -14 * 60


def test_whole_seconds_rounded_from_the_exact_value(ephemeris: Ephemeris) -> None:
    instant = datetime(2024, 3, 15, 4, tzinfo=UTC)
    exact = equation_of_time_exact_seconds(ephemeris, instant)
    value = equation_of_time_seconds(ephemeris, instant)
    assert type(value) is int
    assert value == round_half_away_from_zero(exact)
    assert abs(value - exact) <= 0.5


def test_independent_of_the_zone_of_the_aware_instant(ephemeris: Ephemeris) -> None:
    utc_instant = datetime(2024, 3, 15, 4, tzinfo=UTC)
    taipei = utc_instant.astimezone(timezone(timedelta(hours=8)))
    assert equation_of_time_seconds(ephemeris, taipei) == equation_of_time_seconds(
        ephemeris, utc_instant
    )


def test_naive_instant_is_rejected(ephemeris: Ephemeris) -> None:
    with pytest.raises(ValueError, match="aware"):
        equation_of_time_seconds(ephemeris, datetime.fromisoformat("2024-03-15T04:00"))
