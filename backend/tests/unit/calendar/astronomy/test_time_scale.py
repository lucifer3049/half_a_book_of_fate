"""T033: the D-TIME civil time-scale policy (research R-04, plan OD-05).

Civil "UTC" as defined by D-TIME:

* before 1972-01-01: UT1 (TT − ΔT);
* 1972-01-01 up to the last known leap second: UTC from the leap-second table;
* after the last known leap second: UTC = TT − 69.184 s (TAI − UTC frozen at 37 s).

Expected values are literals from independent published sources (cited next to each
table). None of them is computed with Skyfield or with the code under test; inputs are
TT Julian dates built with plain calendar arithmetic (JD 2440587.5 = 1970-01-01T00:00).
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import numpy as np
import pytest

from hbof.calendar.astronomy.ephemeris import load_timescale
from hbof.calendar.astronomy.time_scale import CivilTimeScale

UNIX_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
JD_UNIX_EPOCH = 2_440_587.5
TT_MINUS_TAI = 32.184  # seconds, by definition of TT
# Float64 Julian dates near JD 2.4e6 resolve ~40 µs; conversions keep microseconds.
EXACT_TOLERANCE_S = 0.001


def jd_of(moment: datetime) -> float:
    """Julian date of a timezone-aware moment read on its own time scale."""
    return JD_UNIX_EPOCH + (moment - UNIX_EPOCH).total_seconds() / 86_400.0


def at(year: int, month: int, day: int, hour: int = 0, minute: int = 0) -> datetime:
    # The tzinfo only marks a fixed-scale reading; TT readings reuse it as a label.
    return datetime(year, month, day, hour, minute, tzinfo=UTC)


@pytest.fixture(scope="module")
def civil() -> CivilTimeScale:
    return CivilTimeScale(load_timescale())


def tt_minus_civil_seconds(civil: CivilTimeScale, tt_reading: datetime) -> float:
    (civil_utc,) = civil.to_civil_utc(np.array([jd_of(tt_reading)]))
    return (tt_reading - civil_utc).total_seconds()


# --- Segment 1: before 1972-01-01, civil time is UT1, so TT − civil = ΔT
#
# Independent ΔT literals (seconds), retrieved 2026-12-16T13:45Z:
# * 1900.0 = −2.79 and 1950.0 = +29.07: constant terms of the Espenak & Meeus
#   polynomials for 1900–1920 (t = y − 1900) and 1941–1961 (t = y − 1950),
#   "Polynomial Expressions for Delta T", NASA GSFC,
#   https://eclipse.gsfc.nasa.gov/SEhelp/deltatpoly2004.html
#   (based on Morrison & Stephenson 2004). The same values appear rounded to whole
#   seconds (−3, 29) in Table 1 of https://eclipse.gsfc.nasa.gov/SEhelp/deltat2004.html.
#   The whole-second Table 1 value cannot support a 1-second comparison, so 1900 uses
#   the polynomial value −2.79 (owner confirmed 2026-12-16).
# * 1955.0 = +31.1 and 1970.0 = +40.2: Table 2 ("Recent Values of ΔT from Direct
#   Observations", Astronomical Almanac for 2006, p. K9) of
#   https://eclipse.gsfc.nasa.gov/SEhelp/deltat2004.html
# The decimal year y = 1900.0 etc. is read as January 1 of that year.
HISTORICAL_DELTA_T = [
    (at(1900, 1, 1), -2.79),
    (at(1950, 1, 1), 29.07),
    (at(1955, 1, 1), 31.1),
    (at(1970, 1, 1), 40.2),
]


@pytest.mark.parametrize(("tt_reading", "delta_t"), HISTORICAL_DELTA_T)
def test_before_1972_civil_time_is_ut1(
    civil: CivilTimeScale, tt_reading: datetime, delta_t: float
) -> None:
    assert abs(tt_minus_civil_seconds(civil, tt_reading) - delta_t) <= 1.0


# --- Segment 2: 1972 to the last leap second, UTC from the leap-second table
#
# TAI − UTC literals from IERS Bulletin C, `Leap_Second.dat` ("Updated through IERS
# Bulletin 72 issued in July 2026"; file expires 28 June 2027), retrieved
# 2026-12-16T13:45Z from https://hpiers.obspm.fr/iers/bul/bulc/Leap_Second.dat
# Each row: the UTC date from which the value applies, and TAI − UTC in seconds.
LEAP_SECOND_TABLE = [
    ((1972, 1, 1), 10),
    ((1972, 7, 1), 11),
    ((1973, 1, 1), 12),
    ((1974, 1, 1), 13),
    ((1975, 1, 1), 14),
    ((1976, 1, 1), 15),
    ((1977, 1, 1), 16),
    ((1978, 1, 1), 17),
    ((1979, 1, 1), 18),
    ((1980, 1, 1), 19),
    ((1981, 7, 1), 20),
    ((1982, 7, 1), 21),
    ((1983, 7, 1), 22),
    ((1985, 7, 1), 23),
    ((1988, 1, 1), 24),
    ((1990, 1, 1), 25),
    ((1991, 1, 1), 26),
    ((1992, 7, 1), 27),
    ((1993, 7, 1), 28),
    ((1994, 7, 1), 29),
    ((1996, 1, 1), 30),
    ((1997, 7, 1), 31),
    ((1999, 1, 1), 32),
    ((2006, 1, 1), 33),
    ((2009, 1, 1), 34),
    ((2012, 7, 1), 35),
    ((2015, 7, 1), 36),
    ((2017, 1, 1), 37),
]


@pytest.mark.parametrize(("start", "tai_minus_utc"), LEAP_SECOND_TABLE)
def test_leap_second_table_applies_from_its_date(
    civil: CivilTimeScale, start: tuple[int, int, int], tai_minus_utc: int
) -> None:
    utc_reading = at(*start, hour=1)
    tt_reading = utc_reading + timedelta(seconds=TT_MINUS_TAI + tai_minus_utc)

    (civil_utc,) = civil.to_civil_utc(np.array([jd_of(tt_reading)]))

    assert abs((civil_utc - utc_reading).total_seconds()) <= EXACT_TOLERANCE_S


@pytest.mark.parametrize(
    ("start", "previous"),
    [
        (row[0], prev[1])
        for prev, row in zip(LEAP_SECOND_TABLE, LEAP_SECOND_TABLE[1:], strict=False)
    ],
)
def test_previous_offset_holds_just_before_each_leap_second(
    civil: CivilTimeScale, start: tuple[int, int, int], previous: int
) -> None:
    utc_reading = at(*start) - timedelta(hours=1)
    tt_reading = utc_reading + timedelta(seconds=TT_MINUS_TAI + previous)

    (civil_utc,) = civil.to_civil_utc(np.array([jd_of(tt_reading)]))

    assert abs((civil_utc - utc_reading).total_seconds()) <= EXACT_TOLERANCE_S


# --- Segment 3: after the last known leap second, UTC = TT − 69.184 s
@pytest.mark.parametrize(
    "tt_reading",
    [
        at(2017, 6, 1),
        at(2026, 12, 16),
        at(2035, 1, 1),
        at(2050, 6, 1),
        at(2100, 12, 31, 23),
    ],
)
def test_after_last_leap_second_utc_is_frozen(
    civil: CivilTimeScale, tt_reading: datetime
) -> None:
    assert tt_minus_civil_seconds(civil, tt_reading) == pytest.approx(
        69.184, abs=EXACT_TOLERANCE_S
    )


# --- Seam at 1972-01-01T00:00:00 UTC (= 00:00:42.184 TT)
def test_seam_at_1972_is_continuous_within_one_second(civil: CivilTimeScale) -> None:
    seam_tt = at(1972, 1, 1) + timedelta(seconds=TT_MINUS_TAI + 10)
    step = timedelta(milliseconds=1)

    before, after = civil.to_civil_utc(
        np.array([jd_of(seam_tt - step), jd_of(seam_tt + step)])
    )

    # UT1 just before the seam vs UTC just after it: |UTC − UT1| < 1 s.
    assert abs((after - before - 2 * step).total_seconds()) < 1.0
    assert after >= at(1972, 1, 1)
    assert before < at(1972, 1, 1) + timedelta(seconds=1)


# --- Shape and inverse
def test_outputs_are_timezone_aware_utc(civil: CivilTimeScale) -> None:
    (civil_utc,) = civil.to_civil_utc(np.array([jd_of(at(2024, 2, 4, 8, 28))]))

    assert civil_utc.tzinfo is UTC


def test_vector_conversion_matches_one_by_one(civil: CivilTimeScale) -> None:
    readings = [at(1900, 1, 1), at(1971, 12, 31, 23), at(1980, 1, 1, 1), at(2100, 1, 1)]
    jds = np.array([jd_of(r) for r in readings])

    batch = civil.to_civil_utc(jds)
    single = [civil.to_civil_utc(np.array([jd]))[0] for jd in jds]

    assert list(batch) == single


@pytest.mark.parametrize(
    ("civil_reading", "tt_minus_utc"),
    [
        (at(1980, 1, 1, 1), TT_MINUS_TAI + 19),  # IERS Bulletin C (table above)
        (at(2017, 1, 1, 1), TT_MINUS_TAI + 37),
        (at(2100, 12, 31, 23), 69.184),
    ],
)
def test_civil_utc_to_tt_after_1972(
    civil: CivilTimeScale, civil_reading: datetime, tt_minus_utc: float
) -> None:
    (tt_jd,) = civil.to_tt_jd([civil_reading])

    expected = jd_of(civil_reading + timedelta(seconds=tt_minus_utc))
    assert abs(tt_jd - expected) * 86_400.0 <= EXACT_TOLERANCE_S


@pytest.mark.parametrize(
    "civil_reading",
    [
        at(1899, 12, 1),
        at(1950, 1, 1),
        at(1971, 12, 31, 23, 59),
        at(1972, 1, 1),
        at(1990, 6, 30, 12),
        at(2101, 1, 31),
    ],
)
def test_round_trip_civil_tt_civil(
    civil: CivilTimeScale, civil_reading: datetime
) -> None:
    tt_jds = civil.to_tt_jd([civil_reading])
    (back,) = civil.to_civil_utc(tt_jds)

    assert abs((back - civil_reading).total_seconds()) <= EXACT_TOLERANCE_S


def test_naive_datetime_is_rejected(civil: CivilTimeScale) -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        civil.to_tt_jd([at(2000, 1, 1).replace(tzinfo=None)])
