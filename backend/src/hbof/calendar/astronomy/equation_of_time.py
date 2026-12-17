"""Equation of time (tasks T151; research R-12; data-model §2.4).

EoT = apparent solar time − mean solar time at Greenwich
    = (GAST − RA☉ + 12 h) − UT1, wrapped into [−12 h, +12 h).

* GAST: Skyfield `Time.gast` (Greenwich apparent sidereal time, hours);
* RA☉: apparent geocentric right ascension of the Sun on the true equator and equinox
  of date (`observe(sun).apparent().radec(epoch="date")`), from the verified DE440s;
* UT1: the hour of the day of `Time.ut1`.

Positive when the sundial is ahead of the clock (early November about +16 min,
mid-February about −14 min). The civil instant is mapped to TT by the D-TIME policy
(`time_scale.CivilTimeScale`); EoT itself is the same whichever label the instant
carries, because both GAST and UT1 come from the same `Time`. The result is reported
in whole seconds rounded half away from zero (data-model §2.4「整數秒，四捨五入」).
"""

from __future__ import annotations

import math
from datetime import datetime
from typing import Final

import numpy as np
from numpy.typing import NDArray
from skyfield.positionlib import Barycentric

from hbof.calendar.astronomy.ephemeris import Ephemeris
from hbof.calendar.astronomy.time_scale import CivilTimeScale

HALF_DAY_SECONDS: Final = 43_200
_SECONDS_PER_DAY: Final = 86_400.0
_SECONDS_PER_HOUR: Final = 3_600.0


def normalize_seconds(seconds: float) -> float:
    """Wrap a time difference into `[−12 h, +12 h)`, in seconds."""
    return (seconds + HALF_DAY_SECONDS) % _SECONDS_PER_DAY - HALF_DAY_SECONDS


def equation_of_time_from_sidereal(
    *, gast_hours: float, sun_ra_hours: float, ut1_hours: float
) -> float:
    """`(GAST − RA☉ + 12 h) − UT1`, wrapped into `[−12 h, +12 h)`, in seconds."""
    hours = gast_hours - sun_ra_hours + 12.0 - ut1_hours
    return normalize_seconds(hours * _SECONDS_PER_HOUR)


def round_half_away_from_zero(value: float) -> int:
    """「四捨五入」: halves go away from zero (0.5 → 1, −0.5 → −1)."""
    magnitude = math.floor(abs(value) + 0.5)
    return -magnitude if value < 0 else magnitude


def equation_of_time_exact_seconds(
    ephemeris: Ephemeris, instant_utc: datetime
) -> float:
    """The equation of time at a timezone-aware civil instant, in seconds."""
    if instant_utc.tzinfo is None or instant_utc.utcoffset() is None:
        raise ValueError("the instant must be timezone-aware")
    tt_jd = CivilTimeScale(ephemeris.timescale).to_tt_jd([instant_utc])
    t = ephemeris.timescale.tt_jd(float(tt_jd[0]))
    observer = ephemeris.earth.at(t)
    if not isinstance(observer, Barycentric):
        raise TypeError("the Earth vector must start at the barycenter")
    ra, _, _ = observer.observe(ephemeris.sun).apparent().radec(epoch="date")
    # Julian days start at noon: the UT1 hour of the day is ((JD − 0.5) mod 1) × 24.
    ut1_hours = (_scalar(t.ut1) - 0.5) % 1.0 * 24.0
    return equation_of_time_from_sidereal(
        gast_hours=_scalar(t.gast),
        sun_ra_hours=_scalar(ra.hours),
        ut1_hours=ut1_hours,
    )


def equation_of_time_seconds(ephemeris: Ephemeris, instant_utc: datetime) -> int:
    """The equation of time at a timezone-aware civil instant, in whole seconds."""
    return round_half_away_from_zero(
        equation_of_time_exact_seconds(ephemeris, instant_utc)
    )


def _scalar(value: NDArray[np.float64] | float) -> float:
    return float(np.asarray(value, dtype=np.float64))
