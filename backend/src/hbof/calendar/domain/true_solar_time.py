"""True solar time correction (tasks T152; FR-024, FR-025; data-model §2.4).

The correction is applied to local standard time (positive DST already removed, FR-003),
so neither the DST hour nor a historical standard offset is counted twice:

    raw_diff_s = round(longitude × 240) − standard_offset_s
    longitude_correction_s = ((raw_diff_s + 43200) mod 86400) − 43200
    corrected_local = local_standard + longitude_correction_s + EoT_s

The longitude correction is the shortest signed residue modulo 24 h, in
`[−12 h, +12 h)` (plan R3-05, SPEC-005): for every regular zone it equals
`(longitude − zone meridian) × 4 min`, i.e. `instant_utc + longitude × 4 min + EoT`,
and near the date line (`UTC+13` / `+14` with a western longitude, e.g.
`Pacific/Apia`) it avoids a −24 h shift of the date. The equation of time is an input
(whole seconds, from the astronomy adapter). Minutes are given with one decimal,
rounded half away from zero, for display. Pure: no I/O, no clock, no time zones.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Final

from hbof.calendar.domain.models import (
    TrueSolarTimeCorrection,
    TrueSolarTimeNotAppliedReason,
)

_SECONDS_PER_DEGREE: Final = 240
_HALF_DAY_SECONDS: Final = 43_200
_DAY_SECONDS: Final = 86_400
_ONE_SECOND: Final = timedelta(seconds=1)


def longitude_correction_seconds(longitude: float, standard_offset: timedelta) -> int:
    """`(longitude × 4 min − standard offset)` as the shortest residue mod 24 h."""
    raw = round(longitude * _SECONDS_PER_DEGREE) - standard_offset // _ONE_SECOND
    return (raw + _HALF_DAY_SECONDS) % _DAY_SECONDS - _HALF_DAY_SECONDS


def seconds_to_minutes(seconds: int) -> float:
    """Minutes with one decimal, rounded half away from zero (never `-0.0`)."""
    tenths = (abs(seconds) * 10 + 30) // 60
    if tenths == 0:
        return 0.0
    return (-tenths if seconds < 0 else tenths) / 10


def true_solar_time_applied(
    *,
    longitude: float,
    standard_offset: timedelta,
    local_standard: datetime,
    equation_of_time_seconds: int,
) -> TrueSolarTimeCorrection:
    """The applied correction and the judgment time it yields (data-model §2.4)."""
    longitude_s = longitude_correction_seconds(longitude, standard_offset)
    total_s = longitude_s + equation_of_time_seconds
    return TrueSolarTimeCorrection(
        applied=True,
        not_applied_reason=None,
        longitude=float(longitude),
        longitude_correction_seconds=longitude_s,
        equation_of_time_seconds=equation_of_time_seconds,
        total_correction_seconds=total_s,
        longitude_correction_minutes=seconds_to_minutes(longitude_s),
        equation_of_time_minutes=seconds_to_minutes(equation_of_time_seconds),
        total_correction_minutes=seconds_to_minutes(total_s),
        corrected_local=local_standard + timedelta(seconds=total_s),
    )


def true_solar_time_not_applied(
    longitude: float | None,
    reason: TrueSolarTimeNotAppliedReason | None = None,
) -> TrueSolarTimeCorrection:
    """data-model §2.4 "not applied": only the given longitude (and reason) is kept.

    `reason` is `None` when true solar time is off, `PRECISION_INSUFFICIENT` for grades
    B, C and D with true solar time on (FR-022).
    """
    return TrueSolarTimeCorrection(
        applied=False,
        not_applied_reason=reason,
        longitude=None if longitude is None else float(longitude),
        longitude_correction_seconds=None,
        equation_of_time_seconds=None,
        total_correction_seconds=None,
        longitude_correction_minutes=None,
        equation_of_time_minutes=None,
        total_correction_minutes=None,
        corrected_local=None,
    )
