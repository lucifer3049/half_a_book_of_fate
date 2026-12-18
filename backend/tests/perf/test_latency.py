"""T159: SC-009 latency (marker `perf`; excluded from the default run).

Measurement conditions (research R-14, spec SC-009):

- One worker process; the clock starts only after start-up, i.e. after the verified
  ephemeris is loaded and the service is built.
- 1,000 sequential requests whose inputs are synthetic and generated from a fixed seed:
  grades A–D, lunar input and true solar time on, years spread over 1900–2100.
- The yearly caches are measured cold (a newly built service, empty caches) and hot
  (the same batch a second time). Both p95 `MUST` be < 1 s.
- The in-process service and an HTTP smoke run (`POST /api/v1/calendar/birth-moment`
  through the full middleware stack, `TestClient`) are measured under the same
  conditions, each with its own newly built service; the HTTP threshold is the same.

The hardware summary and cold / hot p50 / p95 / max are printed (`-s`) and reported as
a `LatencyReport` warning, for research R-14 (T167) and the verification report
(T168). The threshold is never relaxed here; a failure is analysed first (R-14: the
optional `HBOF_WARMUP_YEARS` start-up warm-up).
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import platform
import sys
import time
import warnings
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

import pytest
from fastapi.testclient import TestClient

from hbof.calendar import BirthMomentInput, CalendarService, build_calendar_service
from hbof.calendar.api.schemas import BirthMomentRequest
from hbof.calendar.astronomy.ephemeris import read_manifest
from hbof.main import create_app
from hbof.shared.config import AppSettings, Environment
from tests.conftest import real_ephemeris_path

pytestmark = pytest.mark.perf

SEED = 20261217
REQUESTS = 1_000
P95_LIMIT_SECONDS = 1.0
PATH = "/api/v1/calendar/birth-moment"
ZONES = (
    "Asia/Taipei",
    "Asia/Shanghai",
    "Asia/Hong_Kong",
    "Asia/Singapore",
    "Asia/Seoul",
    "Asia/Tokyo",
    "Asia/Kolkata",
    "Europe/London",
    "America/New_York",
    "Australia/Sydney",
)
KINDS = (
    "a-gregorian",
    "a-lunar",
    "a-true-solar-time",
    "b-shichen",
    "c-unknown",
    "d-lunar-unknown",
)


class LatencyReport(UserWarning):
    """SC-009 measurement summary (not a failure)."""


@dataclass(frozen=True)
class Stats:
    label: str
    count: int
    p50: float
    p95: float
    max: float

    def line(self) -> str:
        return (
            f"{self.label}: n={self.count} p50={self.p50 * 1000:.2f} ms "
            f"p95={self.p95 * 1000:.2f} ms max={self.max * 1000:.2f} ms"
        )


def _percentile(sorted_values: Sequence[float], fraction: float) -> float:
    """Nearest-rank percentile."""
    rank = max(1, math.ceil(fraction * len(sorted_values)))
    return sorted_values[rank - 1]


def _stats(label: str, latencies: Sequence[float]) -> Stats:
    ordered = sorted(latencies)
    return Stats(
        label=label,
        count=len(ordered),
        p50=_percentile(ordered, 0.50),
        p95=_percentile(ordered, 0.95),
        max=ordered[-1],
    )


class SeededDraws:
    """Deterministic draws from SHA-256(seed, counter): stable across Python versions.

    Synthetic test data only (not security relevant); `random` is avoided so the
    stream never depends on the interpreter's generator implementation.
    """

    def __init__(self, seed: int) -> None:
        self._seed = seed
        self._counter = 0

    def _next(self) -> int:
        self._counter += 1
        digest = hashlib.sha256(f"{self._seed}:{self._counter}".encode()).digest()
        return int.from_bytes(digest[:8], "big")

    def randint(self, low: int, high: int) -> int:
        return low + self._next() % (high - low + 1)

    def choice[T](self, items: Sequence[T]) -> T:
        return items[self.randint(0, len(items) - 1)]

    def uniform(self, low: float, high: float) -> float:
        return low + (high - low) * (self._next() / 2**64)


def synthetic_requests(seed: int = SEED, count: int = REQUESTS) -> list[dict[str, Any]]:
    """Fixed-seed birth-moment requests (synthetic; nobody's birth data).

    Days stop at 28 (Gregorian) / 29 (lunar) so every date exists; grade-A clock hours
    stay within 04–22, away from the DST switches of the listed zones (all between
    00:00 and 03:00), so every request is a valid query.
    """
    rng = SeededDraws(seed)
    requests: list[dict[str, Any]] = []
    for index in range(count):
        kind = KINDS[index % len(KINDS)]
        year = rng.randint(1900, 2100)
        zone = rng.choice(ZONES)
        gregorian = {
            "year": year,
            "month": rng.randint(1, 12),
            "day": rng.randint(1, 28),
        }
        lunar = {
            "year": min(year, 2099),
            "month": rng.randint(1, 12),
            "is_leap_month": False,
            "day": rng.randint(1, 29),
        }
        minute = {
            "precision": "minute",
            "hour": rng.randint(4, 22),
            "minute": rng.randint(0, 59),
        }
        body: dict[str, Any] = {"calendar": "gregorian", "timezone": zone}
        if kind == "a-gregorian":
            body |= {"gregorian_date": gregorian, "time": minute}
        elif kind == "a-lunar":
            body |= {"calendar": "lunar", "lunar_date": lunar, "time": minute}
        elif kind == "a-true-solar-time":
            body |= {
                "gregorian_date": gregorian,
                "time": minute,
                "longitude": round(rng.uniform(-180.0, 180.0), 4),
                "settings": {"true_solar_time": "on"},
            }
        elif kind == "b-shichen":
            branch = rng.randint(0, 11)
            shichen: dict[str, Any] = {"precision": "shichen", "branch": branch}
            if branch == 0:
                shichen["zi_part"] = rng.choice(("early", "late"))
            body |= {"gregorian_date": gregorian, "time": shichen}
        elif kind == "c-unknown":
            body |= {"gregorian_date": gregorian, "time": {"precision": "unknown"}}
        else:
            body |= {
                "calendar": "lunar",
                "lunar_date": lunar,
                "time": {"precision": "unknown"},
            }
        requests.append(body)
    return requests


def _domain_inputs(requests: Sequence[dict[str, Any]]) -> list[BirthMomentInput]:
    return [
        BirthMomentRequest.model_validate_json(json.dumps(body)).to_domain()
        for body in requests
    ]


def _fresh_service() -> CalendarService:
    """Start-up: verify and load the ephemeris (not timed)."""
    return build_calendar_service(
        ephemeris_path=real_ephemeris_path(), expected_sha256=read_manifest().sha256
    )


def _timed(calls: Sequence[Callable[[], object]]) -> list[float]:
    latencies: list[float] = []
    for call in calls:
        start = time.perf_counter()
        call()
        latencies.append(time.perf_counter() - start)
    return latencies


def hardware_summary() -> str:
    return (
        f"{platform.platform()} | {platform.machine()} | "
        f"{platform.processor() or 'unknown CPU'} | logical CPUs {os.cpu_count()} | "
        f"Python {sys.version.split()[0]} ({platform.python_implementation()})"
    )


def _report(stats: Sequence[Stats]) -> None:
    lines = [f"hardware: {hardware_summary()}", *(item.line() for item in stats)]
    header = f"SC-009 latency (seed {SEED}, {REQUESTS} sequential requests)"
    text = "\n".join([header, *lines])
    print("\n" + text)
    warnings.warn(LatencyReport(text), stacklevel=2)


def test_synthetic_inputs_cover_grades_lunar_and_true_solar_time() -> None:
    requests = synthetic_requests()
    assert len(requests) == REQUESTS
    assert requests == synthetic_requests()  # fixed seed
    years = [
        (body.get("gregorian_date") or body["lunar_date"])["year"] for body in requests
    ]
    assert min(years) < 1910 and max(years) > 2090
    assert any(body["calendar"] == "lunar" for body in requests)
    assert any("longitude" in body for body in requests)
    assert {body["time"]["precision"] for body in requests} == {
        "minute",
        "shichen",
        "unknown",
    }


def test_service_latency_cold_and_hot_p95_under_one_second() -> None:
    inputs = _domain_inputs(synthetic_requests())
    service = _fresh_service()
    grades: set[str] = set()

    def call(inp: BirthMomentInput) -> Callable[[], object]:
        def run() -> object:
            result = service.resolve_birth_moment(inp)
            grades.add(result.data_quality_grade.value)
            return result

        return run

    calls = [call(inp) for inp in inputs]
    cold = _stats("service cold", _timed(calls))
    hot = _stats("service hot", _timed(calls))
    _report([cold, hot])
    assert grades == {"A", "B", "C", "D"}
    assert cold.p95 < P95_LIMIT_SECONDS
    assert hot.p95 < P95_LIMIT_SECONDS


def test_http_smoke_latency_cold_and_hot_p95_under_one_second() -> None:
    requests = synthetic_requests()
    settings = AppSettings(
        env=Environment.DEVELOPMENT,
        rate_limit_per_minute=1_000_000,
        rate_limit_burst=1_000_000,
    )
    app = create_app(settings, calendar_service=_fresh_service())
    app.state.ready = True
    client = TestClient(app)
    statuses: list[int] = []

    def call(body: dict[str, Any]) -> Callable[[], object]:
        def run() -> object:
            response = client.post(PATH, json=body)
            statuses.append(response.status_code)
            return response

        return run

    calls = [call(body) for body in requests]
    cold = _stats("http cold", _timed(calls))
    hot = _stats("http hot", _timed(calls))
    _report([cold, hot])
    assert set(statuses) == {200}
    assert cold.p95 < P95_LIMIT_SECONDS
    assert hot.p95 < P95_LIMIT_SECONDS
