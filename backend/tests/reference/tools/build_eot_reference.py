"""Build `equation_of_time.csv` with PyEphem (libastro / VSOP87) (tasks T143, T144).

Independent equation-of-time reference for the ≤ 30 s check of the system (research
R-12, spec Assumptions「均時差」; plan TD-3). NOAA is only compared by hand, locally;
nothing of it is committed.

Method (research R-12), all inside this script:

* EoT = apparent solar time − mean solar time at Greenwich
      = (GAST − RA☉ + 12 h) − UT1, wrapped into [−12 h, +12 h);
  positive when the sundial is ahead of the clock (early November ≈ +16 min,
  mid-February ≈ −14 min);
* GAST: `ephem.Observer(lon=0, lat=0).sidereal_time()` at the PyEphem date (libastro
  `now_lst`: mean sidereal time of the UT date plus the equation of the equinoxes);
* RA☉: `ephem.Sun().compute(observer)` with `observer.epoch = date`, using `g_ra`, the
  apparent geocentric right ascension of date (the astrometric `a_ra` lacks aberration
  and nutation and must not be used);
* UT1: the PyEphem date itself (PyEphem dates are UT; it adds its own `ephem.delta_t`
  internally for the planetary theory).

Instants. Each row is one civil instant of the system (D-TIME, research R-04): the 15th
of every month at 04:00:00 (noon at UTC+8) in the years 1900, 1950, 2000, 2024 and 2100
(5 × 12 = 60 rows; the first and last supported years, two historical and one current
year). The civil instant is mapped to the PyEphem UT of the same physical moment:
before 1972 civil = UT1 = PyEphem UT; in 2000, TT = civil + 32.184 s + (TAI − UTC =
32 s, IERS Bulletin C, valid 1999-01-01 … 2005-12-31); from 2017, TT = civil + 69.184 s;
then UT = TT − `ephem.delta_t` (PyEphem's own ΔT, iterated). Never Skyfield.

Run (offline, from `backend/`):
`uv run --no-sync python tests/reference/tools/build_eot_reference.py`
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from importlib.metadata import version
from pathlib import Path
from typing import Final

import _provenance as prov
import ephem

SCRIPT_VERSION: Final = "1.0.0"
FIXTURE: Final = prov.FIXTURES_DIR / "equation_of_time.csv"
HEADER: Final = (
    "instant_utc",
    "time_scale",
    "pyephem_ut",
    "eot_seconds",
    "source",
    "rounding",
)
YEARS: Final = (1900, 1950, 2000, 2024, 2100)
DAY_OF_MONTH: Final = 15
HOUR_UTC: Final = 4
# PyEphem dates count days from 1899-12-31 12:00 UT (Dublin Julian Day).
EPHEM_EPOCH: Final = datetime(1899, 12, 31, 12, tzinfo=UTC)
CIVIL_UTC_START: Final = datetime(1972, 1, 1, tzinfo=UTC)
FROZEN_FROM: Final = datetime(2017, 1, 1, tzinfo=UTC)
TT_MINUS_TAI_S: Final = 32.184
FROZEN_TT_MINUS_UTC_S: Final = 69.184
# IERS Bulletin C: TAI − UTC = 32 s from 1999-01-01 to 2006-01-01 (the only 1972–2016
# year sampled here is 2000).
TAI_MINUS_UTC_2000_S: Final = 32
SECONDS_PER_DAY: Final = 86_400.0
HALF_DAY_SECONDS: Final = 43_200.0


def to_ephem_days(moment: datetime) -> float:
    return (moment - EPHEM_EPOCH) / timedelta(days=1)


def from_ephem_days(days: float) -> datetime:
    return EPHEM_EPOCH + timedelta(days=days)


def pyephem_ut(civil: datetime) -> tuple[datetime, str]:
    """The PyEphem UT of the physical moment that D-TIME labels `civil`."""
    if civil < CIVIL_UTC_START:
        return civil, "UT1"
    if civil < FROZEN_FROM:
        if civil.year != 2000:
            raise SystemExit(f"no TAI - UTC literal for {civil.isoformat()}")
        tt = civil + timedelta(seconds=TT_MINUS_TAI_S + TAI_MINUS_UTC_2000_S)
        scale = "UTC"
    else:
        tt = civil + timedelta(seconds=FROZEN_TT_MINUS_UTC_S)
        scale = "TT"
    ut = tt
    for _ in range(3):  # ΔT changes by far less than 1 ms over the correction
        ut = tt - timedelta(seconds=ephem.delta_t(to_ephem_days(ut)))
    return ut, scale


def equation_of_time_seconds(ut: datetime) -> float:
    """(GAST − RA☉ + 12 h) − UT, wrapped into [−12 h, +12 h), in seconds."""
    when = to_ephem_days(ut)
    observer = ephem.Observer()
    observer.lon = "0"
    observer.lat = "0"
    observer.elevation = 0
    observer.pressure = 0
    observer.date = when
    observer.epoch = when
    sun = ephem.Sun()
    sun.compute(observer)
    gast_seconds = math.degrees(float(observer.sidereal_time())) * 240.0
    ra_seconds = math.degrees(float(sun.g_ra)) * 240.0
    midnight = ut.replace(hour=0, minute=0, second=0, microsecond=0)
    ut_seconds = (ut - midnight).total_seconds()
    raw = gast_seconds - ra_seconds + HALF_DAY_SECONDS - ut_seconds
    return (raw + HALF_DAY_SECONDS) % SECONDS_PER_DAY - HALF_DAY_SECONDS


@dataclass(frozen=True, slots=True)
class Row:
    civil: datetime
    time_scale: str
    ut: datetime
    eot_seconds: float

    def cells(self) -> tuple[object, ...]:
        return (
            self.civil.isoformat().replace("+00:00", "Z"),
            self.time_scale,
            self.ut.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
            f"{self.eot_seconds:.2f}",
            "pyephem",
            "eot to 0.01 s",
        )


def build_rows() -> list[Row]:
    rows: list[Row] = []
    for year in YEARS:
        for month in range(1, 13):
            civil = datetime(year, month, DAY_OF_MONTH, HOUR_UTC, tzinfo=UTC)
            ut, scale = pyephem_ut(civil)
            eot = equation_of_time_seconds(ut)
            if abs(eot) > 17 * 60:
                raise SystemExit(f"{civil.isoformat()}: implausible EoT {eot:.2f} s")
            rows.append(Row(civil, scale, ut, eot))
    return rows


def main() -> None:
    rows = build_rows()
    count = prov.write_csv(FIXTURE, HEADER, (row.cells() for row in rows))
    prov.write_provenance(
        FIXTURE,
        source="PyEphem (ephem, libastro VSOP87) equation of time "
        "(GAST - apparent RA of the Sun + 12 h - UT1)",
        urls=["https://pypi.org/project/ephem/", "https://rhodesmill.org/pyephem/"],
        query_params={
            "package": "ephem",
            "package_version": version("ephem"),
            "years": list(YEARS),
            "instants": f"day {DAY_OF_MONTH} of every month, "
            f"{HOUR_UTC:02d}:00:00 civil UTC",
            "formula": "EoT = (GAST - RA_sun + 12 h) - UT1, wrapped into "
            "[-12 h, +12 h); positive when apparent solar time is ahead of mean "
            "solar time",
            "gast": "ephem.Observer(lon=0, lat=0, elevation=0, pressure=0, "
            "date=d, epoch=d).sidereal_time()",
            "sun_ra": "ephem.Sun().compute(observer).g_ra (apparent geocentric, "
            "epoch of date)",
        },
        retrieved_at=prov.utc_now_iso(),
        raw_files=[],
        script=prov.script_identity(Path(__file__), SCRIPT_VERSION),
        time_scale=(
            "instant_utc is the system's D-TIME civil instant; pyephem_ut is the "
            "PyEphem UT (UT1) of the same physical moment: before 1972 equal (UT1); "
            "2000: TT = civil + 32.184 s + 32 s (TAI-UTC, IERS Bulletin C), then "
            "UT = TT - ephem.delta_t (UTC); from 2017: TT = civil + 69.184 s, then "
            "UT = TT - ephem.delta_t (TT). EoT itself does not depend on the label. "
            "No Skyfield."
        ),
        rounding="eot_seconds to 0.01 s; pyephem_ut to 1 ms",
        license_="PyEphem / libastro: MIT",
        attribution=(
            "Equation-of-time values computed with PyEphem "
            "(https://rhodesmill.org/pyephem/, MIT, Brandon Rhodes; libastro by "
            "Elwood Downey)."
        ),
        row_count=count,
        extra={
            "sign_convention": "EoT = apparent solar time - mean solar time "
            "(early November about +16 min, mid-February about -14 min)",
            "tolerance": "|EoT_system - EoT_reference| <= 30 s (research R-12)",
            "columns": {
                "instant_utc": "civil instant per D-TIME, Z",
                "time_scale": "UT1, UTC or TT: the scale instant_utc was derived from",
                "pyephem_ut": "PyEphem UT of the same physical moment, ms, Z",
                "eot_seconds": "equation of time in seconds, 0.01 s",
            },
            "noaa": "NOAA Solar Calculator compared by hand only, never committed "
            "(terms of use unverified, plan TD-3)",
        },
    )
    print(f"wrote {FIXTURE.name}: {count} rows")


if __name__ == "__main__":
    main()
