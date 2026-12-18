"""T091: `service.solar_terms(year)` against the independent references (SC-001).

FR-006; research R-01, R-04, R-08, R-13; plan TD-4 / R3-12 (SPEC-012).

- 寿星 (`solar_terms.csv`, T043) and PyEphem (`solar_terms_pyephem.csv`, T044): every
  row with `sc001_sample = true` (23 years × 24 terms) — the system's minute value is
  within 60 s of the reference instant.
- Official samples, MUST-PASS: USNO equinoxes and solstices of the sampled years
  1900–2026 (`solar_terms_usno.csv`, T045) and all 24 terms of CWA 2026–2028
  (`cwa_solar_terms_2026_2028.csv`, T046) — within 60 s.
- 2024 立春 = 2024-02-04T08:27:00Z (`li-fa-he-xin.md` §8.2: Taiwan 16:27).
- The 24 terms of a year come back in time order with code, kind and longitude (US1 #8).

Every failing row is listed in the assertion message (the T102 stop rule needs the
exact rows); the largest differences are reported as `ReferenceReport` warnings.
"""

from __future__ import annotations

import functools
import warnings
from collections.abc import Iterable
from datetime import UTC, datetime, timedelta

import pytest

from hbof.calendar import CalendarService, SolarTerm, SolarTermCode
from hbof.calendar.domain.models import SolarTermKind
from tests.reference._fixtures import (
    OfficialTermRow,
    SolarTermRow,
    official_terms,
    solar_terms,
    solar_terms_pyephem,
)

pytestmark = pytest.mark.reference

TOLERANCE = timedelta(seconds=60)


class ReferenceReport(UserWarning):
    """Statistics written to the test report (T102 copies them into research R-01)."""


@functools.cache
def _system_terms(service: CalendarService, year: int) -> dict[str, SolarTerm]:
    return {term.code.value: term for term in service.solar_terms(year)}


def _sample(rows: Iterable[SolarTermRow]) -> list[SolarTermRow]:
    return [row for row in rows if row.sc001_sample]


def _deltas(
    service: CalendarService,
    rows: Iterable[SolarTermRow | OfficialTermRow],
) -> list[tuple[int, str, datetime, datetime, float]]:
    """(year, code, system minute, reference instant, minute − reference in s)."""
    out: list[tuple[int, str, datetime, datetime, float]] = []
    for row in rows:
        system = _system_terms(service, row.year)[row.term_code].instant_utc
        delta = (system - row.instant_utc).total_seconds()
        out.append((row.year, row.term_code, system, row.instant_utc, delta))
    return out


def _assert_within_tolerance(
    source: str, deltas: list[tuple[int, str, datetime, datetime, float]]
) -> None:
    worst = max(deltas, key=lambda item: abs(item[4]))
    warnings.warn(
        ReferenceReport(
            f"{source}: {len(deltas)} rows, max |system minute - reference| = "
            f"{abs(worst[4]):.0f} s at {worst[0]} {worst[1]}"
        ),
        stacklevel=2,
    )
    failures = [
        f"{year} {code}: system {system:%Y-%m-%dT%H:%M}Z vs {source} "
        f"{reference:%Y-%m-%dT%H:%M:%S}Z ({delta:+.0f} s)"
        for year, code, system, reference, delta in deltas
        if abs(delta) > TOLERANCE.total_seconds()
    ]
    assert failures == [], f"{source} rows beyond 60 s:\n" + "\n".join(failures)


def test_sample_covers_23_years_of_24_terms() -> None:
    sample = _sample(solar_terms())
    assert len(sample) == 23 * 24
    assert len({row.year for row in sample}) == 23
    assert len(_sample(solar_terms_pyephem())) == 23 * 24


def test_shouxing_sample_within_60_seconds(calendar_service: CalendarService) -> None:
    _assert_within_tolerance(
        "shouxing", _deltas(calendar_service, _sample(solar_terms()))
    )


def test_pyephem_sample_within_60_seconds(calendar_service: CalendarService) -> None:
    _assert_within_tolerance(
        "pyephem", _deltas(calendar_service, _sample(solar_terms_pyephem()))
    )


def test_usno_1900_2026_within_60_seconds(calendar_service: CalendarService) -> None:
    rows = official_terms("solar_terms_usno.csv")
    assert rows, "USNO fixture is empty"
    assert {row.year for row in rows} <= set(range(1900, 2027))
    _assert_within_tolerance("usno", _deltas(calendar_service, rows))


def test_cwa_2026_2028_within_60_seconds(calendar_service: CalendarService) -> None:
    rows = official_terms("cwa_solar_terms_2026_2028.csv")
    assert len(rows) == 3 * 24
    _assert_within_tolerance("cwa", _deltas(calendar_service, rows))


def test_exact_instants_against_shouxing_are_reported(
    calendar_service: CalendarService,
) -> None:
    """Exact (unrounded) system instant vs 寿星, for the R-01 write-up (T102)."""
    by_period: dict[str, float] = {}
    for row in _sample(solar_terms()):
        exact = _system_terms(calendar_service, row.year)[row.term_code]
        delta = abs((exact.instant_utc_exact - row.instant_utc).total_seconds())
        period = (
            "1900-1971 (UT1)"
            if row.year < 1972
            else "1972-2026 (UTC)"
            if row.year <= 2026
            else "2027-2100 (frozen UTC)"
        )
        by_period[period] = max(by_period.get(period, 0.0), delta)
    warnings.warn(
        ReferenceReport(
            "shouxing exact-instant max |delta| by period: "
            + ", ".join(f"{name} {value:.1f} s" for name, value in by_period.items())
        ),
        stacklevel=1,
    )
    assert max(by_period.values()) <= TOLERANCE.total_seconds()


def test_2024_lichun_is_0827_utc(calendar_service: CalendarService) -> None:
    lichun = _system_terms(calendar_service, 2024)["lichun"]
    assert lichun.instant_utc == datetime(2024, 2, 4, 8, 27, tzinfo=UTC)


@pytest.mark.parametrize("year", [1900, 2024, 2100])
def test_24_terms_in_time_order_with_code_kind_longitude(
    calendar_service: CalendarService, year: int
) -> None:
    terms = calendar_service.solar_terms(year)
    assert len(terms) == 24
    assert [term.code for term in terms] == list(SolarTermCode)
    expected_longitudes = [(285 + 15 * index) % 360 for index in range(24)]
    assert [term.longitude_deg for term in terms] == expected_longitudes
    assert [term.kind for term in terms] == [
        SolarTermKind.JIE,
        SolarTermKind.ZHONGQI,
    ] * 12
    instants = [term.instant_utc for term in terms]
    assert instants == sorted(instants)
    assert len(set(instants)) == 24
    for term in terms:
        assert term.instant_utc.tzinfo is UTC
        assert term.instant_utc.second == 0
        assert term.instant_utc.microsecond == 0
        assert term.instant_utc.year == year
