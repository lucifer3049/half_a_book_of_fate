"""T081 (+ T084 cache behaviour): `build_calendar_service` and the per-year tables.

FR-029, FR-032, FR-033; python-interface §2 and §4 point 6; plan R3-11 (SPEC-011);
research R-05, R-11, R-14, R-15.

- Building verifies the DE440s SHA-256 (`EphemerisIntegrityError` otherwise), reads the
  tz database version from the `tzdata` package (never from the OS zoneinfo), touches
  no network and writes no file; the service is immutable and reports rule 1.0.1.
- `CalendarTables` computes lazily per year: the 24 solar terms of a Gregorian year, and
  the month table of one lunar year from the events around it only (never the whole
  1899–2100 range). Cold misses are protected by per-year locks (one computation per
  year, even under concurrent requests) and every provider call is serialized (shared
  Skyfield `Timescale` / SPK objects).

Unit tests drive the caches through the single test seam, the synthetic
`AstronomicalEventsProvider` in `fakes.py`; the real-ephemeris checks compare the lazily
built years with the independent .NET reference table (tasks T047).
"""

from __future__ import annotations

import builtins
import csv
import hashlib
import io
import multiprocessing
import os
import threading
from collections.abc import Callable
from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pytest
import tzdata

from hbof.calendar import (
    CALENDAR_RULE_VERSION,
    BirthMomentInput,
    CalendarError,
    CalendarErrorCode,
    CalendarService,
    EphemerisIntegrityError,
    GregorianDateParts,
    MinuteTime,
    build_calendar_service,
)
from hbof.calendar.application.service import (
    CalendarTables,
    EphemerisEventsProvider,
    RuleFacts,
    SolarTermInstant,
)
from hbof.calendar.astronomy.ephemeris import load_ephemeris, read_manifest
from hbof.calendar.data.lunar_overrides import read_lunar_overrides_text
from hbof.calendar.domain.lunar_builder import PrincipalTermInstant, build_lunar_months
from hbof.calendar.domain.lunar_calendar import (
    LunarCalendar,
    LunarOverride,
    LunarOverrideTableError,
    parse_lunar_overrides,
)
from tests.conftest import real_ephemeris_path
from tests.unit.calendar.fakes import (
    SyntheticEventsProvider,
    synthetic_new_moons,
    synthetic_solar_terms,
)

DOTNET_FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "reference"
    / "fixtures"
    / "lunar_month_starts_dotnet.csv"
)


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _rule_facts() -> RuleFacts:
    return RuleFacts(
        tzdb_version="2026f",
        ephemeris_sha256="0" * 64,
        astronomy_engine="synthetic",
        lunar_override_table_version="test.0",
    )


# --- build_calendar_service: integrity ------------------------------------------------


def test_wrong_sha256_raises_integrity_error(tmp_path: Path) -> None:
    fake = tmp_path / "de440s.bsp"
    fake.write_bytes(b"not an ephemeris")
    with pytest.raises(EphemerisIntegrityError):
        build_calendar_service(
            ephemeris_path=fake, expected_sha256=_sha256(b"something else")
        )


def test_real_file_with_wrong_sha256_raises_integrity_error() -> None:
    with pytest.raises(EphemerisIntegrityError):
        build_calendar_service(
            ephemeris_path=real_ephemeris_path(), expected_sha256="0" * 64
        )


def test_missing_ephemeris_raises_integrity_error(tmp_path: Path) -> None:
    with pytest.raises(EphemerisIntegrityError):
        build_calendar_service(
            ephemeris_path=tmp_path / "missing.bsp", expected_sha256="0" * 64
        )


# --- build_calendar_service: the real service -----------------------------------------


def test_rule_version_is_1_0_1(calendar_service: CalendarService) -> None:
    assert calendar_service.rule_version == "1.0.1" == CALENDAR_RULE_VERSION


def test_service_is_immutable(calendar_service: CalendarService) -> None:
    assert not hasattr(calendar_service, "__dict__")
    with pytest.raises(AttributeError):
        calendar_service.rule_version = "9.9.9"
    with pytest.raises(AttributeError):
        calendar_service._tables = CalendarTables(SyntheticEventsProvider())
    with pytest.raises(AttributeError):
        del calendar_service._rule_facts
    with pytest.raises(AttributeError):
        calendar_service.extra = 1


def test_rule_facts_come_from_packaged_sources(
    calendar_service: CalendarService,
) -> None:
    # Phase 2F has no public result carrying the manifest yet (Phase 3+), so the
    # runtime facts the manifest is built from are read directly.
    facts = calendar_service._rule_facts
    assert facts.tzdb_version == tzdata.IANA_VERSION == "2026f"
    assert facts.ephemeris_sha256 == read_manifest().sha256
    assert facts.astronomy_engine == "skyfield 1.55"
    assert facts.lunar_override_table_version == (
        parse_lunar_overrides(read_lunar_overrides_text()).version
    )


def _probe_tzdb_version(
    ephemeris_path: str, queue: multiprocessing.Queue[tuple[str, list[str], str]]
) -> None:
    import zoneinfo

    from hbof.calendar import build_calendar_service
    from hbof.calendar.astronomy.ephemeris import read_manifest

    try:
        service = build_calendar_service(
            ephemeris_path=Path(ephemeris_path),
            expected_sha256=read_manifest().sha256,
        )
        version = service._rule_facts.tzdb_version
    except Exception as exc:  # reported to the parent instead of a silent timeout
        queue.put(("error", list(zoneinfo.TZPATH), type(exc).__name__))
        return
    queue.put(("ok", list(zoneinfo.TZPATH), version))


def test_tzdb_version_ignores_os_zoneinfo(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A fake OS zoneinfo directory announcing another tzdb release, handed to a fresh
    # interpreter through PYTHONTZPATH (read when `zoneinfo` is first imported).
    fake_zoneinfo = tmp_path / "zoneinfo"
    fake_zoneinfo.mkdir()
    (fake_zoneinfo / "tzdata.zi").write_text("# version 1999z\n", encoding="utf-8")
    monkeypatch.setenv("PYTHONTZPATH", str(fake_zoneinfo))
    context = multiprocessing.get_context("spawn")
    queue: multiprocessing.Queue[tuple[str, list[str], str]] = context.Queue()
    process = context.Process(
        target=_probe_tzdb_version, args=(str(real_ephemeris_path()), queue)
    )
    process.start()
    try:
        status, tzpath, value = queue.get(timeout=120)
    finally:
        process.join(timeout=120)
    assert tzpath == [str(fake_zoneinfo)]  # the OS path really was swapped
    assert (status, value) == ("ok", "2026f")
    assert process.exitcode == 0


def test_build_and_compute_touch_no_network(
    network_blocked_error: type[Exception],
) -> None:
    # The suite's autouse block raises `network_blocked_error` on any connection.
    service = build_calendar_service(
        ephemeris_path=real_ephemeris_path(), expected_sha256=read_manifest().sha256
    )
    service.warm_up(range(2024, 2025))  # real root finding for one cold year
    assert network_blocked_error is not None


def test_build_and_compute_write_no_files(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    writes: list[str] = []
    real_open: Callable[..., Any] = builtins.open
    real_os_open: Callable[..., int] = os.open
    write_flags = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC

    def spy_open(file: Any, mode: str = "r", *args: Any, **kwargs: Any) -> Any:
        if any(flag in mode for flag in "wax+"):
            writes.append(str(file))
        return real_open(file, mode, *args, **kwargs)

    def spy_os_open(path: Any, flags: int, *args: Any, **kwargs: Any) -> int:
        if flags & write_flags:
            writes.append(str(path))
        return real_os_open(path, flags, *args, **kwargs)

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(builtins, "open", spy_open)
    monkeypatch.setattr(io, "open", spy_open)
    monkeypatch.setattr(os, "open", spy_os_open)
    service = build_calendar_service(
        ephemeris_path=real_ephemeris_path(), expected_sha256=read_manifest().sha256
    )
    service.warm_up(range(2030, 2031))
    assert writes == []
    assert list(tmp_path.iterdir()) == []


# --- CalendarTables: lazy, per-year, from the events around the year only ----------


def test_solar_terms_are_computed_once_per_year() -> None:
    provider = SyntheticEventsProvider()
    tables = CalendarTables(provider)
    first = tables.solar_term_instants(2025)
    second = tables.solar_term_instants(2025)
    assert first is second
    assert first == synthetic_solar_terms(2025)
    assert provider.solar_term_calls == [2025]
    assert provider.new_moon_calls == []


def test_lunar_year_needs_only_the_events_around_it() -> None:
    provider = SyntheticEventsProvider()
    tables = CalendarTables(provider)
    calendar = tables.lunar_calendar(2025)
    assert calendar.complete_years == range(2025, 2026)
    # Two winter-solstice spans: 冬至 2024 … 冬至 2026.
    assert sorted(provider.solar_term_calls) == [2024, 2025, 2026]
    assert len(provider.new_moon_calls) == 1
    start, end = provider.new_moon_calls[0]
    assert date(2024, 10, 1) <= start.date() <= date(2024, 12, 31)
    assert date(2026, 12, 1) <= end.date() <= date(2027, 2, 28)

    # The neighbouring year reuses the cached solar terms of 2025 and 2026.
    assert tables.lunar_calendar(2025) is calendar
    tables.lunar_calendar(2026)
    assert sorted(provider.solar_term_calls) == [2024, 2025, 2026, 2027]
    assert len(provider.new_moon_calls) == 2


def _full_synthetic_calendar() -> LunarCalendar:
    terms = [
        PrincipalTermInstant(
            longitude_deg=term.longitude_deg, instant_utc=term.instant_utc
        )
        for year in range(1898, 2102)
        for term in synthetic_solar_terms(year)
        if term.longitude_deg % 30 == 0
    ]
    first, last = terms[11].instant_utc, terms[-1].instant_utc  # 冬至 1898, 冬至 2101
    moons = synthetic_new_moons(first - timedelta(days=40), last + timedelta(days=40))
    return LunarCalendar(
        build_lunar_months(new_moons_utc=moons, principal_terms=terms[11:])
    )


def test_every_lazy_year_equals_the_full_range_table() -> None:
    full = _full_synthetic_calendar()
    assert full.complete_years == range(1899, 2101)
    tables = CalendarTables(SyntheticEventsProvider())
    leap_years = 0
    for lunar_year in range(1899, 2101):
        lazy = tables.lunar_calendar(lunar_year)
        assert lazy.year_months(lunar_year) == full.year_months(lunar_year)
        leap_years += any(m.is_leap_month for m in lazy.year_months(lunar_year))
    assert leap_years > 60  # the synthetic model exercises 13-month years too


@pytest.mark.parametrize("lunar_year", [1898, 2101, 0, -5])
def test_lunar_year_out_of_range_is_rejected(lunar_year: int) -> None:
    provider = SyntheticEventsProvider()
    tables = CalendarTables(provider)
    with pytest.raises(CalendarError) as caught:
        tables.lunar_calendar(lunar_year)
    assert caught.value.code is CalendarErrorCode.YEAR_OUT_OF_RANGE
    assert provider.call_count == 0


@pytest.mark.parametrize("year", [1897, 2102])
def test_solar_term_year_out_of_range_is_rejected(year: int) -> None:
    provider = SyntheticEventsProvider()
    tables = CalendarTables(provider)
    with pytest.raises(CalendarError) as caught:
        tables.solar_term_instants(year)
    assert caught.value.code is CalendarErrorCode.YEAR_OUT_OF_RANGE
    assert provider.call_count == 0


def test_provider_failure_is_not_cached() -> None:
    provider = SyntheticEventsProvider()
    tables = CalendarTables(provider)
    provider.fail_next_call = True
    with pytest.raises(RuntimeError):
        tables.solar_term_instants(2025)
    assert tables.solar_term_instants(2025) == synthetic_solar_terms(2025)
    assert provider.solar_term_calls == [2025, 2025]


class _ShortSolarTermsProvider(SyntheticEventsProvider):
    def solar_term_instants(self, year: int) -> tuple[SolarTermInstant, ...]:
        return super().solar_term_instants(year)[:-1]


class _ShuffledSolarTermsProvider(SyntheticEventsProvider):
    def solar_term_instants(self, year: int) -> tuple[SolarTermInstant, ...]:
        terms = super().solar_term_instants(year)
        return (terms[1], terms[0], *terms[2:])


@pytest.mark.parametrize(
    "provider", [_ShortSolarTermsProvider(), _ShuffledSolarTermsProvider()]
)
def test_malformed_solar_terms_are_rejected(provider: SyntheticEventsProvider) -> None:
    tables = CalendarTables(provider)
    with pytest.raises(ValueError, match="solar-term"):
        tables.solar_term_instants(2025)


# --- Concurrency (python-interface §4 point 6; SPEC-011) -----------------------------


def _run_concurrently(calls: list[Callable[[], object]]) -> list[object]:
    barrier = threading.Barrier(len(calls))
    results: list[object] = [None] * len(calls)
    errors: list[BaseException] = []

    def run(index: int) -> None:
        barrier.wait()
        try:
            results[index] = calls[index]()
        except BaseException as exc:  # surfaced by the assertion below
            errors.append(exc)

    threads = [threading.Thread(target=run, args=(i,)) for i in range(len(calls))]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=60)
    assert errors == []
    return results


def test_concurrent_cold_misses_compute_a_year_once() -> None:
    provider = SyntheticEventsProvider(delay_seconds=0.02)
    tables = CalendarTables(provider)
    results = _run_concurrently([lambda: tables.lunar_calendar(2025)] * 8)
    assert all(result is results[0] for result in results)
    assert sorted(provider.solar_term_calls) == [2024, 2025, 2026]
    assert len(provider.new_moon_calls) == 1
    assert provider.max_concurrent_calls == 1


def test_concurrent_different_years_serialize_provider_calls() -> None:
    provider = SyntheticEventsProvider(delay_seconds=0.01)
    tables = CalendarTables(provider)
    calls: list[Callable[[], object]] = [
        lambda: tables.lunar_calendar(2025),
        lambda: tables.lunar_calendar(2031),
        lambda: tables.solar_term_instants(2040),
        lambda: tables.lunar_calendar(2025),
        lambda: tables.lunar_calendar(2031),
        lambda: tables.solar_term_instants(2040),
    ]
    _run_concurrently(calls)
    assert sorted(provider.solar_term_calls) == [
        2024,
        2025,
        2026,
        2030,
        2031,
        2032,
        2040,
    ]
    assert len(provider.new_moon_calls) == 2
    # Shared Skyfield objects are never used by two threads at once.
    assert provider.max_concurrent_calls == 1


# --- Authority overrides --------------------------------------------------------------


def _shiftable_override(calendar: LunarCalendar, lunar_year: int) -> LunarOverride:
    """An override moving one month start by a day, keeping both lengths 29/30."""
    months = calendar.year_months(lunar_year)
    for previous, current in zip(months, months[1:], strict=False):
        if {previous.days, current.days} == {29, 30}:
            shift = 1 if previous.days == 29 else -1
            return LunarOverride(
                lunar_year=lunar_year,
                month=current.month,
                is_leap_month=current.is_leap_month,
                start_date=current.start_date + timedelta(days=shift),
                source="synthetic",
                url="https://example.invalid/synthetic",
                retrieved_at=date(2026, 12, 16),
                reason="synthetic override for tests",
                approved_by="test",
                approved_date=date(2026, 12, 16),
            )
    raise AssertionError("no shiftable month")


def test_override_of_the_requested_year_is_applied() -> None:
    plain = CalendarTables(SyntheticEventsProvider()).lunar_calendar(2025)
    row = _shiftable_override(plain, 2025)
    tables = CalendarTables(SyntheticEventsProvider(), overrides=(row,))
    months = tables.lunar_calendar(2025).year_months(2025)
    overridden = [
        m
        for m in months
        if (m.month, m.is_leap_month) == (row.month, row.is_leap_month)
    ]
    assert [m.start_date for m in overridden] == [row.start_date]
    assert overridden[0].source.value == "authority_override"
    # Other years are not affected by the 2025 row.
    assert tables.lunar_calendar(2027).year_months(2027) == (
        CalendarTables(SyntheticEventsProvider()).lunar_calendar(2027).year_months(2027)
    )


def test_override_of_a_month_running_into_the_next_gregorian_year_is_applied() -> None:
    # Civil dates are looked up in the table of their Gregorian year, so January 2026
    # is read from the 2026 table even when it falls in month 11 or 12 of lunar 2025.
    plain = CalendarTables(SyntheticEventsProvider()).lunar_calendar(2025)
    *_, before, twelfth = plain.year_months(2025)
    assert (twelfth.month, twelfth.is_leap_month) == (12, False)
    assert twelfth.start_date.year == 2026
    assert (before.days, twelfth.days) == (29, 30)
    row = replace(
        _shiftable_override(plain, 2025),
        month=12,
        is_leap_month=False,
        start_date=twelfth.start_date + timedelta(days=1),
    )
    tables = CalendarTables(SyntheticEventsProvider(), overrides=(row,))
    own_year, next_year = tables.lunar_calendar(2025), tables.lunar_calendar(2026)
    end = twelfth.start_date + timedelta(days=twelfth.days)
    day = date(2026, 1, 1)
    while day < end:
        assert next_year.to_lunar(day) == own_year.to_lunar(day)
        assert next_year.month_of(day) == own_year.month_of(day)
        day += timedelta(days=1)
    assert next_year.month_of(row.start_date).start_date == row.start_date
    assert next_year.month_of(row.start_date).source.value == "authority_override"


def test_override_naming_a_missing_month_of_the_year_is_rejected() -> None:
    plain = CalendarTables(SyntheticEventsProvider()).lunar_calendar(2025)
    leap_months = {m.month for m in plain.year_months(2025) if m.is_leap_month}
    missing_leap = next(month for month in range(1, 13) if month not in leap_months)
    row = _shiftable_override(plain, 2025)
    bad = LunarOverride(
        lunar_year=2025,
        month=missing_leap,
        is_leap_month=True,
        start_date=row.start_date,
        source=row.source,
        url=row.url,
        retrieved_at=row.retrieved_at,
        reason=row.reason,
        approved_by=row.approved_by,
        approved_date=row.approved_date,
    )
    tables = CalendarTables(SyntheticEventsProvider(), overrides=(bad,))
    with pytest.raises(LunarOverrideTableError):
        tables.lunar_calendar(2025)


# --- CalendarService.warm_up (SPEC-011, HBOF_WARMUP_YEARS) ----------------------------


def test_warm_up_fills_the_year_caches() -> None:
    provider = SyntheticEventsProvider()
    tables = CalendarTables(provider)
    service = CalendarService(tables=tables, rule_facts=_rule_facts())
    service.warm_up(range(2024, 2026))
    calls = provider.call_count
    assert calls > 0
    tables.lunar_calendar(2024)
    tables.lunar_calendar(2025)
    tables.solar_term_instants(2024)
    tables.solar_term_instants(2025)
    assert provider.call_count == calls


# --- CalendarService.rule_manifest (python-interface §3, owner 2026-12-17) ------------


def test_rule_manifest_computes_nothing_and_echoes_the_rule_facts() -> None:
    provider = SyntheticEventsProvider()
    service = CalendarService(tables=CalendarTables(provider), rule_facts=_rule_facts())
    manifest = service.rule_manifest()
    assert provider.call_count == 0
    assert manifest == service.rule_manifest()
    assert manifest.calendar_rule_version == CALENDAR_RULE_VERSION
    assert manifest.tzdb_version == "2026f"
    assert manifest.ephemeris.sha256 == "0" * 64
    assert manifest.astronomy_engine == "synthetic"
    assert manifest.lunar_override_table_version == "test.0"


def test_rule_manifest_is_the_rule_of_a_default_settings_result(
    calendar_service: CalendarService,
) -> None:
    result = calendar_service.resolve_birth_moment(
        BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(2024, 5, 1),
            time=MinuteTime(hour=12, minute=0),
            timezone="Asia/Taipei",
        )
    )
    assert calendar_service.rule_manifest() == result.rule


def test_service_rule_version_with_synthetic_tables() -> None:
    service = CalendarService(
        tables=CalendarTables(SyntheticEventsProvider()), rule_facts=_rule_facts()
    )
    assert service.rule_version == CALENDAR_RULE_VERSION


# --- Real ephemeris: lazily built years vs the independent .NET table ----------------


def _dotnet_year(lunar_year: int) -> list[tuple[int, bool, date, int]]:
    rows: list[tuple[int, bool, date, int]] = []
    with DOTNET_FIXTURE.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            if int(row["lunar_year"]) == lunar_year:
                rows.append(
                    (
                        int(row["month"]),
                        row["is_leap"].strip().lower() == "true",
                        date.fromisoformat(row["start_date"]),
                        int(row["days"]),
                    )
                )
    return sorted(rows, key=lambda month: month[2])


@pytest.fixture(scope="module")
def real_tables() -> CalendarTables:
    ephemeris = load_ephemeris(real_ephemeris_path(), read_manifest().sha256)
    overrides = parse_lunar_overrides(read_lunar_overrides_text())
    return CalendarTables(EphemerisEventsProvider(ephemeris), overrides=overrides.rows)


@pytest.mark.reference
@pytest.mark.parametrize("lunar_year", [1901, 2025, 2033, 2034, 2100])
def test_real_lazy_year_matches_the_dotnet_table(
    real_tables: CalendarTables, lunar_year: int
) -> None:
    months = real_tables.lunar_calendar(lunar_year).year_months(lunar_year)
    actual = [(m.month, m.is_leap_month, m.start_date, m.days) for m in months]
    assert actual == _dotnet_year(lunar_year)


@pytest.mark.reference
def test_real_solar_terms_are_24_ordered_exact_instants(
    real_tables: CalendarTables,
) -> None:
    terms = real_tables.solar_term_instants(2024)
    assert [t.longitude_deg for t in terms] == [
        (285 + 15 * index) % 360 for index in range(24)
    ]
    instants = [t.instant_utc for t in terms]
    assert instants == sorted(instants)
    assert all(i.utcoffset() == timedelta(0) for i in instants)
    assert {i.year for i in instants} == {2024}
