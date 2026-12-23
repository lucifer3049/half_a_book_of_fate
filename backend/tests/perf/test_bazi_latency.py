"""T170: SC-011 BaZi chart latency (marker `perf`; excluded from the default run).

Measurement conditions (research R-19, spec SC-011; the method of SC-009 in
`test_latency.py`):

- One process; the clock starts only after start-up, i.e. after the verified ephemeris
  is loaded and the services are built. Each response comes from
  `POST /api/v1/bazi/chart` through the full middleware stack and carries ten Dayun
  steps and the complete Liunian list, so JSON serialisation is part of the time.
- 1,000 sequential synthetic requests from a fixed seed, birth years 1900–2100, in equal
  shares of seven kinds: grade A (Gregorian, lunar, true solar time), grade B, grade C,
  grade C on the day of a jie (two candidate charts) and grade D. Grade C and candidate
  charts look up the jie minute by minute (Phase 8 note, tasks.md).
- Cold is a newly built service with empty yearly caches; hot is the same batch a second
  time. Both p95 `MUST` be < 1 s.

As in SC-009 the caches fill while the cold batch runs, so the report also shows the
requests that are the first of their birth year, the grades and the response sizes. The
figures are printed (`-s`) and raised as a `LatencyReport` warning. The threshold and
the workload are never relaxed here; a failure is analysed first (R-14).
"""

from __future__ import annotations

import time
import warnings
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Final

import pytest
from fastapi.testclient import TestClient

from hbof.main import create_app
from hbof.shared.config import AppSettings, Environment
from tests.perf.test_latency import (
    ZONES,
    LatencyReport,
    SeededDraws,
    _fresh_service,
    _stats,
    hardware_summary,
)
from tests.reference._fixtures import solar_terms

pytestmark = pytest.mark.perf

SEED: Final = 20261223
REQUESTS: Final = 1_000
P95_LIMIT_SECONDS: Final = 1.0
PATH: Final = "/api/v1/bazi/chart"
UTC_PLUS_8: Final = timezone(timedelta(hours=8))
KINDS: Final = (
    "a-gregorian",
    "a-lunar",
    "a-true-solar-time",
    "b-shichen",
    "c-unknown",
    "c-candidates",
    "d-lunar-unknown",
)


def _jie_dates_utc8() -> list[datetime]:
    """UTC+8 clock readings of every jie of the reference table at least one hour away
    from midnight, so an unknown time on that date always spans the transition. They
    come from the independent table, so building the batch warms no cache."""
    clocks = [
        term.instant_utc.astimezone(UTC_PLUS_8) for term in solar_terms() if term.is_jie
    ]
    return [
        clock for clock in clocks if 1900 <= clock.year <= 2100 and 1 <= clock.hour < 23
    ]


def synthetic_requests(count: int = REQUESTS) -> list[tuple[str, dict[str, Any]]]:
    """Fixed-seed `(kind, body)` pairs (synthetic; nobody's birth data).

    Days stop at 28 (Gregorian) / 29 (lunar) and grade-A hours stay within 04–22, away
    from the DST switches of the listed zones, so every request is a valid query.
    """
    rng = SeededDraws(SEED)
    jie = _jie_dates_utc8()
    requests: list[tuple[str, dict[str, Any]]] = []
    for index in range(count):
        kind = KINDS[index % len(KINDS)]
        year = rng.randint(1900, 2100)
        body: dict[str, Any] = {
            "calendar": "gregorian",
            "timezone": rng.choice(ZONES),
            "gender": rng.choice(("male", "female")),
        }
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
        unknown = {"precision": "unknown"}
        if kind == "a-gregorian":
            body |= {"gregorian_date": gregorian, "time": minute}
        elif kind == "a-lunar":
            body |= {"calendar": "lunar", "lunar_date": lunar, "time": minute}
        elif kind == "a-true-solar-time":
            body |= {
                "gregorian_date": gregorian,
                "time": minute,
                "longitude": round(rng.uniform(-180.0, 180.0), 4),
                "calendar_settings": {"true_solar_time": "on"},
            }
        elif kind == "b-shichen":
            body |= {
                "gregorian_date": gregorian,
                "time": {"precision": "shichen", "branch": rng.randint(1, 11)},
            }
        elif kind == "c-unknown":
            body |= {"gregorian_date": gregorian, "time": unknown}
        elif kind == "c-candidates":
            clock = rng.choice(jie)
            body |= {
                "gregorian_date": {
                    "year": clock.year,
                    "month": clock.month,
                    "day": clock.day,
                },
                "time": unknown,
                "timezone": "Etc/GMT-8",
            }
        else:
            body |= {"calendar": "lunar", "lunar_date": lunar, "time": unknown}
        requests.append((kind, body))
    return requests


def _birth_year(body: dict[str, Any]) -> int:
    year: int = (body.get("gregorian_date") or body["lunar_date"])["year"]
    return year


@dataclass(frozen=True)
class Sample:
    kind: str
    seconds: float
    size: int
    grade: str
    first_of_year: bool


def _charts(result: dict[str, Any]) -> list[dict[str, Any]]:
    if result["result_kind"] == "candidates":
        return [candidate["chart"] for candidate in result["candidates"]]
    return [result["chart"]]


def _run(client: TestClient, requests: Sequence[tuple[str, dict[str, Any]]]) -> Any:
    """Send the batch; only the request itself is timed, the checks are not."""
    samples: list[Sample] = []
    years: set[int] = set()
    for kind, body in requests:
        start = time.perf_counter()
        response = client.post(PATH, json=body)
        seconds = time.perf_counter() - start
        assert response.status_code == 200, (kind, response.json()["error"]["code"])
        result = response.json()
        assert (result["result_kind"] == "candidates") >= (kind == "c-candidates")
        for chart in _charts(result):
            assert len(chart["dayun"]["steps"]) == 10
            assert len(chart["liunian"]) >= 100
        year = _birth_year(body)
        grade = result["calendar"]["data_quality_grade"]
        samples.append(
            Sample(kind, seconds, len(response.content), grade, year not in years)
        )
        years.add(year)
    return samples


def _lines(label: str, samples: Sequence[Sample]) -> list[str]:
    groups: dict[str, list[float]] = defaultdict(list)
    for sample in samples:
        groups[sample.kind].append(sample.seconds)
        if sample.first_of_year:
            groups["first request of its birth year"].append(sample.seconds)
    return [
        _stats(label, [s.seconds for s in samples]).line(),
        *(
            "  " + _stats(f"{label} / {name}", values).line()
            for name, values in sorted(groups.items())
        ),
    ]


def _size_lines(samples: Sequence[Sample]) -> list[str]:
    groups: dict[str, list[int]] = {"all": [s.size for s in samples]}
    for kind in KINDS:
        groups[kind] = [s.size for s in samples if s.kind == kind]
    return [
        f"response size / {name}: min={min(sizes) / 1024:.0f} "
        f"median={sorted(sizes)[len(sizes) // 2] / 1024:.0f} "
        f"max={max(sizes) / 1024:.0f} KiB (uncompressed)"
        for name, sizes in groups.items()
        if sizes
    ]


def measure(count: int = REQUESTS) -> tuple[list[Sample], list[Sample], str]:
    """Cold and hot samples of one newly built service, and the printable report."""
    requests = synthetic_requests(count)
    settings = AppSettings(
        env=Environment.DEVELOPMENT,
        rate_limit_per_minute=1_000_000,
        rate_limit_burst=1_000_000,
    )
    app = create_app(settings, calendar_service=_fresh_service())
    app.state.ready = True
    client = TestClient(app)
    cold = _run(client, requests)
    hot = _run(client, requests)
    report = "\n".join(
        [
            f"SC-011 latency (seed {SEED}, {count} sequential requests)",
            f"hardware: {hardware_summary()}",
            *_lines("bazi cold", cold),
            *_lines("bazi hot", hot),
            *_size_lines(cold),
        ]
    )
    return cold, hot, report


def test_synthetic_batch_covers_every_kind_and_year_range() -> None:
    requests = synthetic_requests()
    assert len(requests) == REQUESTS
    assert requests == synthetic_requests()  # fixed seed
    counts = {kind: sum(k == kind for k, _ in requests) for kind in KINDS}
    assert min(counts.values()) >= REQUESTS // len(KINDS)
    years = [_birth_year(body) for _, body in requests]
    assert min(years) < 1910 and max(years) > 2090


def test_bazi_http_latency_cold_and_hot_p95_under_one_second() -> None:
    cold, hot, report = measure()
    print("\n" + report)
    warnings.warn(LatencyReport(report), stacklevel=1)
    assert len(cold) == len(hot) == REQUESTS
    assert {sample.grade for sample in cold} == {"A", "B", "C", "D"}
    assert _stats("cold", [s.seconds for s in cold]).p95 < P95_LIMIT_SECONDS
    assert _stats("hot", [s.seconds for s in hot]).p95 < P95_LIMIT_SECONDS
