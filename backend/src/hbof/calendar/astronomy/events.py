"""Solar-term and new-moon root finding (research R-03, R-14; plan R3-11).

Solar terms are the instants when the Sun's geocentric apparent ecliptic longitude,
measured in the true ecliptic and true equinox of date (Skyfield `ecliptic_frame`),
reaches a multiple of 15°. New moons are the instants when the Moon's apparent ecliptic
longitude equals the Sun's: g(t) = wrap180(λ☾(t) − λ☉(t)) = 0.

The solver is written against an injectable *longitude function* (TT Julian dates in,
degrees out) so it can be tested with synthetic models. All events of a year are solved
in one vectorized batch:

1. one refinement step from a mean-motion guess (`t − residual / mean rate`);
2. a ±3-day bracket around every refined guess, checked for a sign change;
3. lock-step bisection of every bracket until it is ≤ 0.01 s wide (26 steps for a
   6-day bracket): about 28 vector calls per year instead of hundreds of scalar ones.

Times are TT Julian dates on the solver side; `solar_terms` / `new_moons` also attach
the D-TIME civil UTC instant (`time_scale.CivilTimeScale`).
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Final

import numpy as np
from skyfield.framelib import ecliptic_frame
from skyfield.positionlib import Barycentric
from skyfield.vectorlib import VectorFunction

from hbof.calendar.astronomy.ephemeris import Ephemeris, FloatArray
from hbof.calendar.astronomy.time_scale import CivilTimeScale

LongitudeFunction = Callable[[FloatArray], FloatArray]

# 小寒 (285°) … 冬至 (270°): the 24 terms of one Gregorian year in time order.
SOLAR_TERM_LONGITUDES: Final[tuple[int, ...]] = tuple(
    (285 + 15 * index) % 360 for index in range(24)
)

SECONDS_PER_DAY: Final = 86_400.0
_UNIX_EPOCH: Final = datetime(1970, 1, 1, tzinfo=UTC)
_JD_UNIX_EPOCH: Final = 2_440_587.5

#: Mean motion of the Sun in longitude (degrees per day) and the tropical year.
SUN_MEAN_RATE_DEG_PER_DAY: Final = 0.9856474
_TROPICAL_YEAR_DAYS: Final = 365.2422
#: Mean synodic month and a mean new moon epoch (Meeus, Astronomical Algorithms, ch. 49,
#: k = 0: 2000-01-06 TT); used only to seed guesses, never as a result.
_SYNODIC_MONTH_DAYS: Final = 29.530588861
_MEAN_NEW_MOON_EPOCH_TT_JD: Final = 2_451_550.09766
ELONGATION_MEAN_RATE_DEG_PER_DAY: Final = 360.0 / _SYNODIC_MONTH_DAYS


class RootNotBracketedError(RuntimeError):
    """A crossing was not bracketed by the search window around its initial guess."""


@dataclass(frozen=True, slots=True)
class SolarTermEvent:
    longitude_deg: int
    tt_jd: float
    utc: datetime


@dataclass(frozen=True, slots=True)
class NewMoonEvent:
    tt_jd: float
    utc: datetime


def wrap180(degrees: FloatArray) -> FloatArray:
    """Map angles into [−180°, 180°)."""
    values = np.asarray(degrees, dtype=np.float64)
    return np.mod(values + 180.0, 360.0) - 180.0


def find_crossings(
    fn: LongitudeFunction,
    targets_deg: FloatArray,
    guesses_tt_jd: FloatArray,
    *,
    rate_deg_per_day: float,
    half_window_days: float = 3.0,
    tolerance_seconds: float = 0.01,
) -> FloatArray:
    """TT Julian dates where `fn(t)` crosses each target (mod 360), solved as one batch.

    `fn` must increase through each target near its guess at roughly `rate_deg_per_day`.
    The returned roots lie within `tolerance_seconds / 2` of the true crossing.
    """
    targets = np.asarray(targets_deg, dtype=np.float64)
    guesses = np.asarray(guesses_tt_jd, dtype=np.float64)
    if targets.ndim != 1 or targets.shape != guesses.shape:
        raise ValueError("targets and guesses must be 1-D arrays of the same length")
    if not (rate_deg_per_day > 0 and half_window_days > 0 and tolerance_seconds > 0):
        raise ValueError("rate, half window and tolerance must be positive")
    count = targets.size
    if count == 0:
        return np.empty(0, dtype=np.float64)

    def residual(t: FloatArray, wanted: FloatArray) -> FloatArray:
        return wrap180(np.asarray(fn(t), dtype=np.float64) - wanted)

    refined = guesses - residual(guesses, targets) / rate_deg_per_day
    lo = refined - half_window_days
    hi = refined + half_window_days
    ends = residual(np.concatenate([lo, hi]), np.concatenate([targets, targets]))
    if not bool(np.all((ends[:count] <= 0.0) & (ends[count:] >= 0.0))):
        raise RootNotBracketedError("a crossing is not bracketed by its search window")

    width_seconds = 2.0 * half_window_days * SECONDS_PER_DAY
    steps = max(0, math.ceil(math.log2(width_seconds / tolerance_seconds)))
    for _ in range(steps):
        mid = 0.5 * (lo + hi)
        upper = residual(mid, targets) >= 0.0
        hi = np.where(upper, mid, hi)
        lo = np.where(upper, lo, mid)
    return 0.5 * (lo + hi)


def solar_term_roots(year: int, sun_longitude: LongitudeFunction) -> FloatArray:
    """TT Julian dates of the 24 solar terms of a Gregorian year (小寒 … 冬至)."""
    longitudes = np.array(SOLAR_TERM_LONGITUDES, dtype=np.float64)
    # Mean-motion guesses counted from a nominal March equinox (20 March, 12:00).
    equinox = _jd_from_datetime(datetime(year, 3, 20, 12, tzinfo=UTC))
    offsets = (np.mod(longitudes + 75.0, 360.0) - 75.0) / 360.0 * _TROPICAL_YEAR_DAYS
    return find_crossings(
        sun_longitude,
        longitudes,
        equinox + offsets,
        rate_deg_per_day=SUN_MEAN_RATE_DEG_PER_DAY,
    )


def elongation(
    moon_longitude: LongitudeFunction, sun_longitude: LongitudeFunction
) -> LongitudeFunction:
    """g(t) = wrap180(λ☾(t) − λ☉(t)); new moons are its zero crossings."""

    def moon_sun_elongation(tt_jd: FloatArray) -> FloatArray:
        return wrap180(moon_longitude(tt_jd) - sun_longitude(tt_jd))

    return moon_sun_elongation


def new_moon_roots(
    start_tt_jd: float, end_tt_jd: float, moon_sun_elongation: LongitudeFunction
) -> FloatArray:
    """TT Julian dates of all new moons with `start ≤ t < end`, in time order."""
    first = math.floor((start_tt_jd - _MEAN_NEW_MOON_EPOCH_TT_JD) / _SYNODIC_MONTH_DAYS)
    last = math.ceil((end_tt_jd - _MEAN_NEW_MOON_EPOCH_TT_JD) / _SYNODIC_MONTH_DAYS)
    lunations = np.arange(first - 1, last + 2, dtype=np.float64)
    guesses = _MEAN_NEW_MOON_EPOCH_TT_JD + lunations * _SYNODIC_MONTH_DAYS
    roots = find_crossings(
        moon_sun_elongation,
        np.zeros_like(guesses),
        guesses,
        rate_deg_per_day=ELONGATION_MEAN_RATE_DEG_PER_DAY,
    )
    roots = np.sort(roots)
    return roots[(roots >= start_tt_jd) & (roots < end_tt_jd)]


def apparent_sun_longitude(ephemeris: Ephemeris) -> LongitudeFunction:
    """Geocentric apparent ecliptic longitude of the Sun (true ecliptic of date)."""
    return _apparent_longitude(ephemeris, ephemeris.sun)


def apparent_moon_longitude(ephemeris: Ephemeris) -> LongitudeFunction:
    """Geocentric apparent ecliptic longitude of the Moon (true ecliptic of date)."""
    return _apparent_longitude(ephemeris, ephemeris.moon)


def solar_terms(ephemeris: Ephemeris, year: int) -> tuple[SolarTermEvent, ...]:
    """The 24 solar terms of a Gregorian year, in time order, with D-TIME civil UTC."""
    roots = solar_term_roots(year, apparent_sun_longitude(ephemeris))
    civil = CivilTimeScale(ephemeris.timescale).to_civil_utc(roots)
    return tuple(
        SolarTermEvent(longitude_deg=longitude, tt_jd=float(tt_jd), utc=utc)
        for longitude, tt_jd, utc in zip(
            SOLAR_TERM_LONGITUDES, roots, civil, strict=True
        )
    )


def new_moons(
    ephemeris: Ephemeris, start_utc: datetime, end_utc: datetime
) -> tuple[NewMoonEvent, ...]:
    """New moons with `start_utc ≤ civil instant < end_utc` (D-TIME civil UTC)."""
    time_scale = CivilTimeScale(ephemeris.timescale)
    start_tt, end_tt = (float(jd) for jd in time_scale.to_tt_jd([start_utc, end_utc]))
    g = elongation(
        apparent_moon_longitude(ephemeris), apparent_sun_longitude(ephemeris)
    )
    roots = new_moon_roots(start_tt, end_tt, g)
    civil = time_scale.to_civil_utc(roots)
    return tuple(
        NewMoonEvent(tt_jd=float(tt_jd), utc=utc)
        for tt_jd, utc in zip(roots, civil, strict=True)
    )


def _apparent_longitude(
    ephemeris: Ephemeris, body: VectorFunction
) -> LongitudeFunction:
    def longitude(tt_jd: FloatArray) -> FloatArray:
        t = ephemeris.timescale.tt_jd(np.asarray(tt_jd, dtype=np.float64))
        observer = ephemeris.earth.at(t)
        # The DE440s Earth vector starts at the Solar System Barycenter, so Skyfield
        # returns a `Barycentric` position, the only kind that can `observe()`.
        if not isinstance(observer, Barycentric):
            raise TypeError("the Earth vector must start at the barycenter")
        apparent = observer.observe(body).apparent()
        _, lon, _ = apparent.frame_latlon(ecliptic_frame)
        return np.asarray(lon.degrees, dtype=np.float64)

    return longitude


def _jd_from_datetime(moment: datetime) -> float:
    return _JD_UNIX_EPOCH + (moment - _UNIX_EPOCH).total_seconds() / SECONDS_PER_DAY
