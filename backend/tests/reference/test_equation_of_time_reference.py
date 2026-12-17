"""T147: the equation of time agrees with PyEphem within 30 s (research R-12).

`fixtures/equation_of_time.csv` (T144) holds 60 PyEphem values (1900, 1950, 2000,
2024, 2100 × 12 months, the 15th at 04:00:00 civil UTC), computed by
`tools/build_eot_reference.py` without any product code. Each row is compared twice:

- the astronomy adapter at the row's civil instant;
- the service result `true_solar_time.equation_of_time_seconds` for the same instant,
  given as 12:00 in `Etc/GMT-8` (fixed UTC+8, no DST) at longitude 120.0, whose
  longitude correction is exactly 0, so the total correction is the EoT alone.

Tolerance |system − reference| ≤ 30 s (spec Assumptions「均時差」); the largest
difference is reported as a warning.
"""

from __future__ import annotations

import warnings
from datetime import timedelta
from functools import cache
from typing import Final

import pytest

from hbof.calendar import (
    BirthMomentInput,
    CalendarService,
    GregorianDateParts,
    MinuteTime,
)
from hbof.calendar.astronomy.ephemeris import (
    EPHEMERIS_PATH_ENV,
    Ephemeris,
    load_ephemeris_from_env,
)
from hbof.calendar.astronomy.equation_of_time import equation_of_time_seconds
from tests.conftest import real_ephemeris_path
from tests.reference._fixtures import load_rows, parse_utc

FIXTURE: Final = "equation_of_time.csv"
TOLERANCE_SECONDS: Final = 30.0
UTC_PLUS_8: Final = timedelta(hours=8)


class EquationOfTimeReport(UserWarning):
    """Largest |system − PyEphem| difference (research R-12)."""


@cache
def _ephemeris(path: str) -> Ephemeris:
    return load_ephemeris_from_env({EPHEMERIS_PATH_ENV: path})


def _rows() -> tuple[dict[str, str], ...]:
    return load_rows(FIXTURE)


def test_fixture_covers_12_months_of_at_least_3_years() -> None:
    instants = [parse_utc(row["instant_utc"]) for row in _rows()]
    years = {instant.year for instant in instants}
    assert len(years) >= 3
    for year in years:
        assert {i.month for i in instants if i.year == year} == set(range(1, 13))


def test_adapter_matches_pyephem_within_30_seconds() -> None:
    ephemeris = _ephemeris(str(real_ephemeris_path()))
    differences: list[tuple[float, str]] = []
    for row in _rows():
        instant = parse_utc(row["instant_utc"])
        reference = float(row["eot_seconds"])
        value = equation_of_time_seconds(ephemeris, instant)
        differences.append((abs(value - reference), row["instant_utc"]))
    worst = max(differences)
    warnings.warn(
        EquationOfTimeReport(
            f"EoT adapter vs PyEphem: {len(differences)} rows, max |Δ| "
            f"{worst[0]:.2f} s at {worst[1]}"
        ),
        stacklevel=1,
    )
    over = [item for item in differences if item[0] > TOLERANCE_SECONDS]
    assert over == []


@pytest.mark.parametrize("row", _rows(), ids=lambda row: row["instant_utc"])
def test_service_reports_the_reference_eot(
    calendar_service: CalendarService, row: dict[str, str]
) -> None:
    local = parse_utc(row["instant_utc"]) + UTC_PLUS_8
    result = calendar_service.resolve_birth_moment(
        BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(local.year, local.month, local.day),
            time=MinuteTime(hour=local.hour, minute=local.minute),
            timezone="Etc/GMT-8",
            longitude=120.0,
            settings={"true_solar_time": "on"},
        )
    )
    correction = result.true_solar_time
    assert correction.applied is True
    assert correction.longitude_correction_seconds == 0
    eot = correction.equation_of_time_seconds
    assert eot is not None
    assert abs(eot - float(row["eot_seconds"])) <= TOLERANCE_SECONDS
    assert correction.total_correction_seconds == eot
