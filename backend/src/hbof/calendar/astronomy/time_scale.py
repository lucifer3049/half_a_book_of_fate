"""D-TIME civil time-scale policy (research R-04, plan OD-05).

Root finding runs on TT. The civil "absolute instant (UTC)" reported by the calendar is:

* before 1972-01-01T00:00:00 UTC: **UT1** (TT − ΔT, Skyfield's built-in historical ΔT).
  Skyfield's own `Time.utc` uses a constant TAI − UTC = 10 s before 1972, which is not
  the civil time of that era, so UT1 is used explicitly;
* from 1972-01-01 on: **UTC** from the leap-second table built into the pinned Skyfield
  release. After the last known leap second (2017-01-01, TAI − UTC = 37 s) no new leap
  second is assumed, i.e. UTC = TT − 69.184 s; future results therefore never depend on
  a ΔT prediction.

The segment is chosen on the TT axis (forward) or the civil axis (inverse) at the same
physical seam, 1972-01-01T00:00:00 UTC = 1972-01-01T00:00:42.184 TT; UT1 and UTC differ
there by well under one second.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from typing import Final

import numpy as np
from skyfield.api import Timescale

from hbof.calendar.astronomy.ephemeris import FloatArray

_UNIX_EPOCH: Final = datetime(1970, 1, 1, tzinfo=UTC)
_JD_UNIX_EPOCH: Final = 2_440_587.5
_SECONDS_PER_DAY: Final = 86_400.0

#: Start of the leap-second (UTC) segment on the civil axis.
CIVIL_UTC_START: Final = datetime(1972, 1, 1, tzinfo=UTC)
#: The same instant on the TT axis: TT − UTC = 32.184 s + (TAI − UTC = 10 s).
_TT_JD_AT_CIVIL_UTC_START: Final = 2_441_317.5 + 42.184 / _SECONDS_PER_DAY


class CivilTimeScale:
    """Converts between TT Julian dates and D-TIME civil UTC instants."""

    __slots__ = ("_timescale",)

    def __init__(self, timescale: Timescale) -> None:
        self._timescale = timescale

    def to_civil_utc(self, tt_jd: FloatArray) -> tuple[datetime, ...]:
        """Civil UTC instants (timezone-aware, microsecond precision) for TT dates."""
        jd = np.atleast_1d(np.asarray(tt_jd, dtype=np.float64))
        if jd.size == 0:
            return ()
        times = self._timescale.tt_jd(jd)
        before_1972 = (jd < _TT_JD_AT_CIVIL_UTC_START).tolist()
        ut1 = np.asarray(times.ut1, dtype=np.float64).tolist()
        utc = np.asarray(times.utc_datetime(), dtype=np.object_).tolist()
        return tuple(
            _datetime_from_jd(ut1_jd) if is_ut1 else _as_utc(utc_value)
            for is_ut1, ut1_jd, utc_value in zip(before_1972, ut1, utc, strict=True)
        )

    def to_tt_jd(self, instants: Sequence[datetime]) -> FloatArray:
        """TT Julian dates for civil UTC instants (must be timezone-aware)."""
        for instant in instants:
            if instant.tzinfo is None or instant.utcoffset() is None:
                raise ValueError("civil instants must be timezone-aware")
        moments = [instant.astimezone(UTC) for instant in instants]
        result = np.empty(len(moments), dtype=np.float64)
        ut1_index = [i for i, m in enumerate(moments) if m < CIVIL_UTC_START]
        utc_index = [i for i, m in enumerate(moments) if m >= CIVIL_UTC_START]
        if ut1_index:
            ut1_jd = np.array([_jd_from_datetime(moments[i]) for i in ut1_index])
            result[ut1_index] = self._timescale.ut1_jd(ut1_jd).tt
        if utc_index:
            times = self._timescale.from_datetimes([moments[i] for i in utc_index])
            result[utc_index] = times.tt
        return result


def _jd_from_datetime(moment: datetime) -> float:
    return _JD_UNIX_EPOCH + (moment - _UNIX_EPOCH).total_seconds() / _SECONDS_PER_DAY


def _datetime_from_jd(jd: float) -> datetime:
    return _UNIX_EPOCH + timedelta(seconds=(jd - _JD_UNIX_EPOCH) * _SECONDS_PER_DAY)


def _as_utc(value: object) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None:
        raise TypeError("Skyfield returned an unexpected UTC value")
    return value.astimezone(UTC)
