"""T095a: deterministic results (SC-004, FR-029) — skeleton, completed by T155.

- Grade-A Gregorian inputs (one inside Taiwan's 1979 DST, one on the 2024 立春 handover
  minute) and `solar_terms(year)`, each repeated 1,000 times, serialize to identical
  bytes.
- A cold cache, a warm cache and a newly built service instance give equal results.

Only cases that are green once US1 is done are listed (no skip/xfail placeholders).
"""

from __future__ import annotations

import pytest

from hbof.calendar import (
    BirthMomentInput,
    CalendarService,
    GregorianDateParts,
    MinuteTime,
    build_calendar_service,
)
from hbof.calendar.api.schemas import serialize_calendar_result, serialize_solar_terms
from hbof.calendar.astronomy.ephemeris import read_manifest
from tests.conftest import real_ephemeris_path

REPEATS = 1_000

INPUTS = {
    "dst-1979": BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(1979, 8, 15),
        time=MinuteTime(hour=7, minute=30),
        timezone="Asia/Taipei",
    ),
    "lichun-2024-handover": BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(2024, 2, 4),
        time=MinuteTime(hour=16, minute=27),
        timezone="Asia/Taipei",
    ),
    "new-york-2024": BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(2024, 11, 3),
        time=MinuteTime(hour=1, minute=30),
        timezone="America/New_York",
        occurrence="second",
    ),
}
YEARS = (1900, 2024, 2100)


def _fresh_service() -> CalendarService:
    return build_calendar_service(
        ephemeris_path=real_ephemeris_path(), expected_sha256=read_manifest().sha256
    )


@pytest.mark.parametrize("name", sorted(INPUTS))
def test_birth_moment_is_byte_identical_over_1000_runs(
    calendar_service: CalendarService, name: str
) -> None:
    inp = INPUTS[name]
    first = serialize_calendar_result(calendar_service.resolve_birth_moment(inp))
    for _ in range(REPEATS - 1):
        assert (
            serialize_calendar_result(calendar_service.resolve_birth_moment(inp))
            == first
        )


@pytest.mark.parametrize("year", YEARS)
def test_solar_terms_are_byte_identical_over_1000_runs(
    calendar_service: CalendarService, year: int
) -> None:
    rule = calendar_service.rule_manifest()
    first = serialize_solar_terms(year, calendar_service.solar_terms(year), rule)
    for _ in range(REPEATS - 1):
        assert (
            serialize_solar_terms(year, calendar_service.solar_terms(year), rule)
            == first
        )


def test_cold_warm_and_new_instances_agree(calendar_service: CalendarService) -> None:
    cold = _fresh_service()
    cold_results = {
        name: cold.resolve_birth_moment(inp) for name, inp in INPUTS.items()
    }
    cold_terms = {year: cold.solar_terms(year) for year in YEARS}
    # Now warm: the same instance answers from its caches.
    assert {
        name: cold.resolve_birth_moment(inp) for name, inp in INPUTS.items()
    } == cold_results
    assert {year: cold.solar_terms(year) for year in YEARS} == cold_terms
    # A second new instance and the shared session service agree as well.
    other = _fresh_service()
    for service in (other, calendar_service):
        for name, inp in INPUTS.items():
            assert service.resolve_birth_moment(inp) == cold_results[name]
        for year in YEARS:
            assert service.solar_terms(year) == cold_terms[year]
    assert cold.rule_manifest() == other.rule_manifest()
