"""Build `solar_terms_pyephem.csv` with PyEphem (libastro / VSOP87) (tasks T044).

Second, independent solar-term algorithm for the ±60 s cross-check (research R-13, plan
R1; T051). It does not take part in the rounding-ambiguity policy, so the fixture has no
`rounding_ambiguous` / `T_low` / `T_high` columns (R-08, TD-6).

Method, all inside this script:

* apparent geocentric ecliptic longitude of date: `ephem.Sun().compute(d, epoch=d)`,
  then `ephem.Ecliptic(ephem.Equatorial(sun.g_ra, sun.g_dec, epoch=d), epoch=d)`.
  The astrometric `a_ra` / `a_dec` (J2000 catalogue frame, no aberration / nutation)
  must not be used: it puts 2024 lichun about 10 minutes early (Phase 2B finding);
* root of `wrap180(longitude - target)` for every multiple of 15° by bisection inside a
  ±2-day bracket around a mean-motion guess refined twice (tolerance < 0.01 s);
* TT = PyEphem UT + `ephem.delta_t` (PyEphem's own ΔT; never Skyfield);
* civil `instant_utc` per D-TIME (R-04): before 1972 the PyEphem UT (`UT1`); 1972-2016
  TT - 32.184 s - (TAI - UTC) from the literal leap-second table below (`UTC`); from
  2017-01-01 TT - 69.184 s (`TT`).

The row set is defined exactly as in `build_solar_terms_shouxing.py` (the two scripts do
not read each other's output; T051 asserts the sets are identical).

Run (offline, from `backend/`):
`uv run --no-sync python tests/reference/tools/build_solar_terms_pyephem.py`
"""

from __future__ import annotations

import math
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from importlib.metadata import version
from pathlib import Path
from typing import Final

import _provenance as prov
import ephem

SCRIPT_VERSION: Final = "1.0.0"
FIXTURE: Final = prov.FIXTURES_DIR / "solar_terms_pyephem.csv"
HEADER: Final = (
    "year",
    "term_code",
    "longitude_deg",
    "sc001_sample",
    "instant_utc",
    "instant_tt",
    "source",
    "time_scale",
    "rounding",
)
# PyEphem dates count days from 1899-12-31 12:00 UT (Dublin Julian Day).
EPHEM_EPOCH: Final = datetime(1899, 12, 31, 12, tzinfo=UTC)
TT_MINUS_TAI_S: Final = 32.184
FROZEN_TT_MINUS_UTC_S: Final = 69.184
BRACKET_DAYS: Final = 2.0
BISECTION_STEPS: Final = 50
TROPICAL_YEAR_DAYS: Final = 365.2422

# IERS Bulletin C (Leap_Second.dat, Bulletin 72): TAI - UTC from each date (UTC).
LEAP_SECONDS: Final = (
    (datetime(1972, 1, 1, tzinfo=UTC), 10),
    (datetime(1972, 7, 1, tzinfo=UTC), 11),
    (datetime(1973, 1, 1, tzinfo=UTC), 12),
    (datetime(1974, 1, 1, tzinfo=UTC), 13),
    (datetime(1975, 1, 1, tzinfo=UTC), 14),
    (datetime(1976, 1, 1, tzinfo=UTC), 15),
    (datetime(1977, 1, 1, tzinfo=UTC), 16),
    (datetime(1978, 1, 1, tzinfo=UTC), 17),
    (datetime(1979, 1, 1, tzinfo=UTC), 18),
    (datetime(1980, 1, 1, tzinfo=UTC), 19),
    (datetime(1981, 7, 1, tzinfo=UTC), 20),
    (datetime(1982, 7, 1, tzinfo=UTC), 21),
    (datetime(1983, 7, 1, tzinfo=UTC), 22),
    (datetime(1985, 7, 1, tzinfo=UTC), 23),
    (datetime(1988, 1, 1, tzinfo=UTC), 24),
    (datetime(1990, 1, 1, tzinfo=UTC), 25),
    (datetime(1991, 1, 1, tzinfo=UTC), 26),
    (datetime(1992, 7, 1, tzinfo=UTC), 27),
    (datetime(1993, 7, 1, tzinfo=UTC), 28),
    (datetime(1994, 7, 1, tzinfo=UTC), 29),
    (datetime(1996, 1, 1, tzinfo=UTC), 30),
    (datetime(1997, 7, 1, tzinfo=UTC), 31),
    (datetime(1999, 1, 1, tzinfo=UTC), 32),
    (datetime(2006, 1, 1, tzinfo=UTC), 33),
    (datetime(2009, 1, 1, tzinfo=UTC), 34),
    (datetime(2012, 7, 1, tzinfo=UTC), 35),
    (datetime(2015, 7, 1, tzinfo=UTC), 36),
    (datetime(2017, 1, 1, tzinfo=UTC), 37),
)
LAST_LEAP_SECOND: Final = LEAP_SECONDS[-1][0]

# Gregorian-year order; (code, apparent longitude, is_jie).
TERMS: Final = (
    ("xiaohan", 285, True),
    ("dahan", 300, False),
    ("lichun", 315, True),
    ("yushui", 330, False),
    ("jingzhe", 345, True),
    ("chunfen", 0, False),
    ("qingming", 15, True),
    ("guyu", 30, False),
    ("lixia", 45, True),
    ("xiaoman", 60, False),
    ("mangzhong", 75, True),
    ("xiazhi", 90, False),
    ("xiaoshu", 105, True),
    ("dashu", 120, False),
    ("liqiu", 135, True),
    ("chushu", 150, False),
    ("bailu", 165, True),
    ("qiufen", 180, False),
    ("hanlu", 195, True),
    ("shuangjiang", 210, False),
    ("lidong", 225, True),
    ("xiaoxue", 240, False),
    ("daxue", 255, True),
    ("dongzhi", 270, False),
)
SAMPLE_YEARS: Final = frozenset({*range(1900, 2101, 10), 2024, 2025})
CWA_WINDOW_YEARS: Final = frozenset({2026, 2027, 2028})
ENDPOINTS: Final = frozenset({(1899, "daxue"), (1899, "dongzhi"), (2101, "xiaohan")})


def wanted(year: int, code: str, is_jie: bool) -> bool:
    if (year, code) in ENDPOINTS:
        return True
    if not 1900 <= year <= 2100:
        return False
    return year in SAMPLE_YEARS or is_jie or year in CWA_WINDOW_YEARS


def apparent_longitude_deg(when: float) -> float:
    sun = ephem.Sun()
    sun.compute(when, epoch=when)
    equatorial = ephem.Equatorial(sun.g_ra, sun.g_dec, epoch=when)
    return math.degrees(ephem.Ecliptic(equatorial, epoch=when).lon)


def offset_deg(when: float, target: int) -> float:
    """wrap180(longitude - target), in degrees."""
    return (apparent_longitude_deg(when) - target + 180.0) % 360.0 - 180.0


def to_datetime(ephem_days: float) -> datetime:
    return EPHEM_EPOCH + timedelta(days=ephem_days)


def first_guess(year: int, longitude: int) -> float:
    """Mean-motion guess: the Sun reaches 0° near March 20.5 of `year`."""
    equinox = float(ephem.Date(f"{year}/3/20 12:00"))
    degrees = longitude if longitude < 285 else longitude - 360
    return equinox + degrees / 360.0 * TROPICAL_YEAR_DAYS


def solve(year: int, longitude: int) -> float:
    guess = first_guess(year, longitude)
    # Two secant-like refinements with the mean solar motion before bracketing.
    for _ in range(2):
        guess -= offset_deg(guess, longitude) / (360.0 / TROPICAL_YEAR_DAYS)
    low, high = guess - BRACKET_DAYS, guess + BRACKET_DAYS
    if not (offset_deg(low, longitude) < 0.0 < offset_deg(high, longitude)):
        raise SystemExit(f"{year} {longitude}°: no sign change in the bracket")
    for _ in range(BISECTION_STEPS):
        middle = (low + high) / 2.0
        if offset_deg(middle, longitude) < 0.0:
            low = middle
        else:
            high = middle
    if (high - low) * 86400.0 > 0.01:
        raise SystemExit(f"{year} {longitude}°: bisection did not converge")
    return (low + high) / 2.0


def tai_minus_utc(moment: datetime) -> int:
    value = 0
    for start, seconds in LEAP_SECONDS:
        if moment >= start:
            value = seconds
    if value == 0:
        raise SystemExit(f"no TAI - UTC for {moment}")
    return value


@dataclass(frozen=True, slots=True)
class Row:
    year: int
    code: str
    longitude: int
    civil: datetime
    tt: datetime
    time_scale: str

    def cells(self) -> tuple[object, ...]:
        civil = self.civil + timedelta(microseconds=500_000)
        return (
            self.year,
            self.code,
            self.longitude,
            self.year in SAMPLE_YEARS,
            civil.replace(microsecond=0).isoformat().replace("+00:00", "Z"),
            self.tt.isoformat(timespec="milliseconds").replace("+00:00", ""),
            "pyephem",
            self.time_scale,
            "nearest-second",
        )


def rows_for_year(year: int) -> Iterator[Row]:
    for code, longitude, is_jie in TERMS:
        if not wanted(year, code, is_jie):
            continue
        ut_days = solve(year, longitude)
        ut = to_datetime(ut_days)
        if (ut + timedelta(hours=8)).year != year:
            raise SystemExit(
                f"{year} {code}: root falls in {(ut + timedelta(hours=8))}"
            )
        tt = ut + timedelta(seconds=ephem.delta_t(ut_days))
        if ut < LEAP_SECONDS[0][0]:
            civil, scale = ut, "UT1"
        elif ut < LAST_LEAP_SECOND:
            civil = tt - timedelta(seconds=TT_MINUS_TAI_S + tai_minus_utc(ut))
            scale = "UTC"
        else:
            civil, scale = tt - timedelta(seconds=FROZEN_TT_MINUS_UTC_S), "TT"
        yield Row(year, code, longitude, civil, tt, scale)


def main() -> None:
    rows = [row for year in range(1899, 2102) for row in rows_for_year(year)]
    count = prov.write_csv(FIXTURE, HEADER, (row.cells() for row in rows))
    prov.write_provenance(
        FIXTURE,
        source="PyEphem (ephem, libastro VSOP87) apparent solar longitude of date",
        urls=["https://pypi.org/project/ephem/", "https://rhodesmill.org/pyephem/"],
        query_params={
            "package": "ephem",
            "package_version": version("ephem"),
            "years": [1899, 2101],
            "longitude": "Ecliptic(Equatorial(Sun.g_ra, Sun.g_dec, epoch=d), "
            "epoch=d).lon after Sun.compute(d, epoch=d)",
            "root_finding": f"bisection in ±{BRACKET_DAYS} d of a refined "
            f"mean-motion guess, {BISECTION_STEPS} steps (< 0.01 s)",
        },
        retrieved_at=prov.utc_now_iso(),
        raw_files=[],
        script=prov.script_identity(Path(__file__), SCRIPT_VERSION),
        time_scale=(
            "instant_tt = PyEphem UT + ephem.delta_t (PyEphem's own ΔT). instant_utc "
            "per D-TIME: before 1972 PyEphem UT (UT1); 1972-01-01..2016-12-31 "
            "TT - 32.184 s - (TAI-UTC) from the script's literal IERS Bulletin C "
            "leap-second table (UTC); from 2017-01-01 TT - 69.184 s (TT). No Skyfield."
        ),
        rounding="instant_utc to the nearest whole second; instant_tt to 1 ms",
        license_="PyEphem / libastro: MIT",
        attribution=(
            "Solar-term instants computed with PyEphem (https://rhodesmill.org/pyephem/,"
            " MIT, Brandon Rhodes; libastro by Elwood Downey)."
        ),
        row_count=count,
        extra={
            "row_set": {
                "definition": "same as solar_terms.csv: 1) SC-001 sample years "
                "(1900, 1910 ... 2100, 2024, 2025) all 24 terms; 2) other years "
                "1900-2100 the 12 jie; 3) 1899 daxue, 1899 dongzhi, 2101 xiaohan; "
                "4) the zhongqi of 2026-2028 (CWA window)",
                "sc001_sample_years": sorted(SAMPLE_YEARS),
            },
            "rounding_ambiguity": "not computed here (R-08, TD-6: PyEphem only "
            "takes part in the ±60 s cross-check)",
            "leap_second_table": {
                "source": "IERS Bulletin C, Leap_Second.dat (Bulletin 72)",
                "entries": len(LEAP_SECONDS),
                "last": f"{LAST_LEAP_SECOND.date().isoformat()} TAI-UTC = 37 s",
            },
            "columns": {
                "instant_utc": "civil instant per D-TIME, whole seconds, Z",
                "instant_tt": "TT instant (no zone suffix), milliseconds",
                "time_scale": "UT1, UTC or TT: the scale instant_utc was derived from",
            },
        },
    )
    print(f"wrote {FIXTURE.name}: {count} rows")


if __name__ == "__main__":
    main()
