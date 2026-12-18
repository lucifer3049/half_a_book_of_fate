"""T095a → T155: deterministic results (SC-004, FR-029; SPEC-009, SPEC-011).

- Representative inputs — grades A, B, C and D, lunar input, true solar time on,
  candidate sets and boundary flags, plus the three lunar conversions and the solar
  terms of a year — are each repeated 1,000 times through the service and serialize to
  identical bytes.
- A cold cache, a warm cache and newly built service instances give equal results.
- Over HTTP the repeated bodies are identical; the per-request `X-Request-Id` is only
  in the header, never in the body.
- Multi-threaded (plan R3-11, research R-14): a `ThreadPoolExecutor` sends many
  different inputs at once to a newly built (cold) `CalendarService`, and many threads
  cold-query the same year at the same moment (released together by a barrier). No
  race, no exception, and every concurrent result is byte-identical to the
  single-threaded serialization.

The whole file runs against the approved override table (T141, `2026-12-17.0`).
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any

import pytest
from fastapi.testclient import TestClient

from hbof.calendar import (
    BirthMomentInput,
    BoundaryFlagCode,
    CalendarService,
    GregorianDateParts,
    LunarDateInput,
    LunarDateParts,
    MinuteTime,
    ShichenTime,
    UnknownTime,
    build_calendar_service,
)
from hbof.calendar.api.schemas import (
    serialize_calendar_result,
    serialize_lunar_conversion,
    serialize_lunar_year_info,
    serialize_solar_terms,
)
from hbof.calendar.astronomy.ephemeris import read_manifest
from hbof.main import create_app
from hbof.shared.config import AppSettings, Environment
from tests.conftest import real_ephemeris_path

REPEATS = 1_000
HTTP_REPEATS = 1_000
THREADS = 8
SAME_YEAR_THREADS = 16

INPUTS: dict[str, BirthMomentInput] = {
    # Grade A inside Taiwan's 1979 DST (DST_IN_EFFECT).
    "a-dst-1979": BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(1979, 8, 15),
        time=MinuteTime(hour=7, minute=30),
        timezone="Asia/Taipei",
    ),
    # Grade A on the 2024 立春 handover minute (NEAR_JIE_TRANSITION, same-minute rule).
    "a-lichun-2024-handover": BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(2024, 2, 4),
        time=MinuteTime(hour=16, minute=27),
        timezone="Asia/Taipei",
    ),
    # Grade A, the second of a repeated clock reading.
    "a-new-york-2024-second": BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(2024, 11, 3),
        time=MinuteTime(hour=1, minute=30),
        timezone="America/New_York",
        occurrence="second",
    ),
    # Grade A from a lunar input: 除夕 late zi advancing into 正月初一.
    "a-lunar-new-years-eve-late-zi": BirthMomentInput(
        calendar="lunar",
        lunar_date=LunarDateParts(2023, 12, False, 30),
        time=MinuteTime(hour=23, minute=30),
        timezone="Asia/Taipei",
    ),
    # Grade A with true solar time on (correction crosses midnight).
    "a-true-solar-time": BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(2024, 2, 10),
        time=MinuteTime(hour=0, minute=10),
        timezone="Asia/Taipei",
        longitude=118.0,
        settings={"true_solar_time": "on", "late_zi_day": "no_advance"},
    ),
    # Grade A in a region with its own lunar table (LOCAL_LUNAR_TABLE_MAY_DIFFER).
    "a-seoul-local-table": BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(2025, 8, 1),
        time=MinuteTime(hour=12, minute=0),
        timezone="Asia/Seoul",
    ),
    # Grade B: 申時 window holding the 2024 立春 handover (candidate sets).
    "b-shen-lichun-2024": BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(2024, 2, 4),
        time=ShichenTime(branch=8),
        timezone="Asia/Taipei",
    ),
    # Grade B early zi during DST (previous day's late zi in standard time).
    "b-early-zi-dst-1979": BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(1979, 8, 15),
        time=ShichenTime(branch=0, zi_part="early"),
        timezone="Asia/Taipei",
    ),
    # Grade C: whole day with the 立春 handover (candidates, TRANSITION_WITHIN_WINDOW).
    "c-lichun-2024": BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(2024, 2, 4),
        time=UnknownTime(),
        timezone="Asia/Taipei",
    ),
    # Grade D: lunar input in a leap month, time unknown (LEAP_MONTH).
    "d-lunar-leap-2025": BirthMomentInput(
        calendar="lunar",
        lunar_date=LunarDateParts(2025, 6, True, 8),
        time=UnknownTime(),
        timezone="Asia/Taipei",
    ),
}
YEARS = (1900, 2024, 2100)
GREGORIAN_DATES = ("1900-01-31", "2025-08-01", "2097-08-07")
LUNAR_DATES = (
    LunarDateInput(1914, 10, False, 1),
    LunarDateInput(2025, 6, True, 8),
    LunarDateInput(2033, 11, True, 1),
)
LUNAR_YEARS = (1916, 2033, 2097)


@dataclass(frozen=True)
class Query:
    """One serialized service query; equal names must always give equal bytes."""

    name: str
    run: Callable[[CalendarService], str]


def _birth(name: str) -> Query:
    inp = INPUTS[name]
    return Query(
        f"birth:{name}",
        lambda service: serialize_calendar_result(service.resolve_birth_moment(inp)),
    )


def _terms(year: int) -> Query:
    return Query(
        f"terms:{year}",
        lambda service: serialize_solar_terms(
            year, service.solar_terms(year), service.rule_manifest()
        ),
    )


def _to_lunar(text: str) -> Query:
    return Query(
        f"to-lunar:{text}",
        lambda service: serialize_lunar_conversion(
            service.gregorian_to_lunar(text, timezone="Asia/Seoul")
        ),
    )


def _to_gregorian(ld: LunarDateInput) -> Query:
    return Query(
        f"to-gregorian:{ld}",
        lambda service: serialize_lunar_conversion(service.lunar_to_gregorian(ld)),
    )


def _year_info(year: int) -> Query:
    return Query(
        f"year-info:{year}",
        lambda service: serialize_lunar_year_info(service.lunar_year_info(year)),
    )


QUERIES: tuple[Query, ...] = (
    *(_birth(name) for name in INPUTS),
    *(_terms(year) for year in YEARS),
    *(_to_lunar(text) for text in GREGORIAN_DATES),
    *(_to_gregorian(ld) for ld in LUNAR_DATES),
    *(_year_info(year) for year in LUNAR_YEARS),
)


def _fresh_service() -> CalendarService:
    return build_calendar_service(
        ephemeris_path=real_ephemeris_path(), expected_sha256=read_manifest().sha256
    )


@pytest.fixture(scope="module")
def reference(calendar_service: CalendarService) -> dict[str, str]:
    """Single-threaded serializations from the shared session service."""
    return {query.name: query.run(calendar_service) for query in QUERIES}


def test_inputs_cover_every_grade_candidates_and_flags(
    calendar_service: CalendarService,
) -> None:
    results = {
        name: calendar_service.resolve_birth_moment(i) for name, i in INPUTS.items()
    }
    grades = {result.data_quality_grade.value for result in results.values()}
    assert grades == {"A", "B", "C", "D"}
    assert {name for name, i in INPUTS.items() if i.calendar == "lunar"}
    assert results["a-true-solar-time"].true_solar_time.applied is True
    assert results["b-shen-lichun-2024"].candidates
    assert results["c-lichun-2024"].candidates
    flags = {flag.code for result in results.values() for flag in result.boundary_flags}
    assert {
        BoundaryFlagCode.DST_IN_EFFECT,
        BoundaryFlagCode.NEAR_JIE_TRANSITION,
        BoundaryFlagCode.LATE_ZI_HOUR,
        BoundaryFlagCode.LEAP_MONTH,
        BoundaryFlagCode.LOCAL_LUNAR_TABLE_MAY_DIFFER,
        BoundaryFlagCode.TRUE_SOLAR_TIME_SENSITIVE,
    } <= flags


@pytest.mark.parametrize("query", QUERIES, ids=lambda query: query.name)
def test_query_is_byte_identical_over_1000_runs(
    calendar_service: CalendarService, reference: dict[str, str], query: Query
) -> None:
    first = query.run(calendar_service)
    assert first == reference[query.name]
    for _ in range(REPEATS - 1):
        assert query.run(calendar_service) == first


def test_cold_warm_and_new_instances_agree(
    calendar_service: CalendarService, reference: dict[str, str]
) -> None:
    cold = _fresh_service()
    cold_results = {query.name: query.run(cold) for query in QUERIES}
    assert cold_results == reference
    # Now warm: the same instance answers from its caches.
    assert {query.name: query.run(cold) for query in QUERIES} == reference
    # A second new instance agrees, with equal rule manifests.
    other = _fresh_service()
    assert {query.name: query.run(other) for query in reversed(QUERIES)} == reference
    assert cold.rule_manifest() == other.rule_manifest()
    assert other.rule_manifest() == calendar_service.rule_manifest()


# --- HTTP ---------------------------------------------------------------------------

HTTP_REQUESTS: tuple[tuple[str, str, dict[str, Any] | None], ...] = (
    (
        "POST",
        "/api/v1/calendar/birth-moment",
        {
            "calendar": "gregorian",
            "gregorian_date": {"year": 2024, "month": 2, "day": 4},
            "time": {"precision": "unknown"},
            "timezone": "Asia/Taipei",
        },
    ),
    ("GET", "/api/v1/calendar/solar-terms/2024", None),
    ("POST", "/api/v1/calendar/lunar/from-gregorian", {"date": "2025-08-01"}),
    (
        "POST",
        "/api/v1/calendar/lunar/to-gregorian",
        {"lunar_date": {"year": 2025, "month": 6, "is_leap_month": True, "day": 8}},
    ),
    ("GET", "/api/v1/calendar/lunar/years/2033", None),
)


@pytest.mark.parametrize(
    ("method", "path", "body"), HTTP_REQUESTS, ids=[row[1] for row in HTTP_REQUESTS]
)
def test_http_bodies_are_identical_and_request_id_is_header_only(
    calendar_service: CalendarService,
    method: str,
    path: str,
    body: dict[str, Any] | None,
) -> None:
    settings = AppSettings(
        env=Environment.DEVELOPMENT,
        rate_limit_per_minute=100_000,
        rate_limit_burst=100_000,
    )
    client = TestClient(create_app(settings, calendar_service=calendar_service))
    first = client.request(method, path, json=body)
    assert first.status_code == 200
    request_ids = {first.headers["x-request-id"]}
    for _ in range(HTTP_REPEATS - 1):
        response = client.request(method, path, json=body)
        assert response.status_code == 200
        assert response.content == first.content
        request_id = response.headers["x-request-id"]
        assert request_id.encode() not in response.content
        request_ids.add(request_id)
    assert first.headers["x-request-id"].encode() not in first.content
    assert len(request_ids) == HTTP_REPEATS  # a fresh id per request, header only


# --- Multi-threaded cold caches (SPEC-011; plan R3-11, research R-14) ---------------


def test_concurrent_cold_queries_match_single_threaded(
    reference: dict[str, str],
) -> None:
    cold = _fresh_service()
    # Every query four times, interleaved, so equal queries race each other too.
    work = [query for _ in range(4) for query in QUERIES]
    with ThreadPoolExecutor(max_workers=THREADS) as pool:
        futures = [(query.name, pool.submit(query.run, cold)) for query in work]
        results = [(name, future.result()) for name, future in futures]
    assert len(results) == len(work)
    for name, serialized in results:
        assert serialized == reference[name], name


def test_threads_cold_querying_the_same_year_at_once_agree(
    calendar_service: CalendarService,
) -> None:
    """Many threads hit the same cold year at the same instant (per-year lock)."""
    year = 1950
    same_year = [
        Query(
            f"same-year-birth:{hour}",
            lambda service, hour=hour: serialize_calendar_result(
                service.resolve_birth_moment(
                    BirthMomentInput(
                        calendar="gregorian",
                        gregorian_date=GregorianDateParts(year, 6, 15),
                        time=MinuteTime(hour=hour, minute=0),
                        timezone="Asia/Shanghai",
                    )
                )
            ),
        )
        for hour in range(SAME_YEAR_THREADS // 2)
    ] + [_terms(year), _year_info(year), _to_lunar(f"{year}-06-15")] * 2
    expected = {query.name: query.run(calendar_service) for query in same_year}
    for _ in range(3):  # three independent cold services, three races
        cold = _fresh_service()
        barrier = threading.Barrier(len(same_year))

        def run_together(
            query: Query,
            service: CalendarService = cold,
            start: threading.Barrier = barrier,
        ) -> str:
            start.wait(timeout=60)
            return query.run(service)

        with ThreadPoolExecutor(max_workers=len(same_year)) as pool:
            futures = [
                (query.name, pool.submit(run_together, query)) for query in same_year
            ]
            results = [(name, future.result(timeout=300)) for name, future in futures]
        for name, serialized in results:
            assert serialized == expected[name], name
