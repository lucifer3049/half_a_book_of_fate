"""T099: deterministic BaZi charts (FR-043; SC-006; python-interface §4.1).

Follows 001 `tests/integration/test_determinism.py`:

- Each representative synthetic input is charted 1,000 times through
  `BaziService.chart()`; every serialization (`serialize_bazi_chart_result`) is
  byte-identical, and the results compare equal.
- Newly built services (fresh `CalendarService`) give the same bytes.
- Over HTTP the repeated bodies are identical; `X-Request-Id` is header-only.
- Under frozen, different system dates (1900-01-01, 2026-12-21, 2099-12-31 23:59 UTC)
  the bytes do not change and the Liunian range stays the same: the range depends
  only on the chart, never on "today" (data-model §0.4).

Frozen clock (standard library only). The test's local time zone is fixed to UTC:
every frozen "local" reading is the UTC reading of the frozen instant, so the result
never depends on the host time zone or on Windows' historical conversions (a naive
`datetime.now()` through the OS fails with OSError 22 for 1900 on Windows).

- `time`: `time`, `time_ns`, and the no-argument forms of `gmtime`, `localtime`,
  `ctime`, `asctime`, `strftime` are pinned process-wide (with an argument they keep
  converting that argument, `localtime` as UTC). `monotonic`, `perf_counter` and
  `process_time` are not frozen: they only measure durations from an arbitrary
  origin and cannot yield a calendar date.
- `datetime`: the built-in classes cannot be patched, so the `datetime` / `date`
  classes and the `datetime` module seen by every loaded `hbof.bazi` module are
  replaced with frozen subclasses (`now`, `today`, `utcnow`; `isinstance` still
  holds against the real classes).
- The frozen clock is checked positively (all readings agree with the instant and
  with each other), and is checked to be fully restored on exit. A static scan of
  `src/hbof/bazi/` confirms the BaZi path reads no system clock at all.
"""

from __future__ import annotations

import datetime as real_dt
import re
import sys
import time
import types
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from hbof.bazi.api.schemas import serialize_bazi_chart_result
from hbof.bazi.application.service import build_bazi_service
from hbof.bazi.domain.models import BaziChartInput, BaziChartResult
from hbof.calendar import (
    BirthMomentInput,
    CalendarService,
    GregorianDateParts,
    LunarDateParts,
    MinuteTime,
    build_calendar_service,
)
from hbof.calendar.astronomy.ephemeris import read_manifest
from hbof.main import create_app
from hbof.shared.config import AppSettings, Environment
from tests.conftest import real_ephemeris_path

REPEATS = 1_000
HTTP_REPEATS = 100

INPUTS: dict[str, BaziChartInput] = {
    # Material §18.1, default settings.
    "demo-male": BaziChartInput(
        moment=BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(1990, 5, 15),
            time=MinuteTime(hour=10, minute=30),
            timezone="Asia/Taipei",
        ),
        gender="male",
    ),
    # 2024 立春 handover minute (NEAR_JIE_TRANSITION), extended Shensha.
    "lichun-2024-female-extended": BaziChartInput(
        moment=BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(2024, 2, 4),
            time=MinuteTime(hour=16, minute=27),
            timezone="Asia/Taipei",
        ),
        gender="female",
        bazi_settings={"shensha_set": "extended", "qiyun_conversion": "shichen"},
    ),
    # Lunar input, late zi, true solar time on.
    "lunar-late-zi-true-solar": BaziChartInput(
        moment=BirthMomentInput(
            calendar="lunar",
            lunar_date=LunarDateParts(2023, 12, False, 30),
            time=MinuteTime(hour=23, minute=30),
            timezone="Asia/Taipei",
            longitude=121.0,
            settings={"true_solar_time": "on"},
        ),
        gender="male",
    ),
}

FROZEN_INSTANTS = (
    real_dt.datetime(1900, 1, 1, 0, 0, tzinfo=real_dt.UTC),
    real_dt.datetime(2026, 12, 21, 12, 0, tzinfo=real_dt.UTC),
    real_dt.datetime(2099, 12, 31, 23, 59, tzinfo=real_dt.UTC),
)


def _serialize(result: BaziChartResult) -> bytes:
    return serialize_bazi_chart_result(result)


@pytest.fixture(scope="module")
def reference(calendar_service: CalendarService) -> dict[str, bytes]:
    service = build_bazi_service(calendar_service)
    return {name: _serialize(service.chart(inp)) for name, inp in INPUTS.items()}


@pytest.mark.parametrize("name", INPUTS)
def test_chart_is_byte_identical_over_1000_runs(
    calendar_service: CalendarService, reference: dict[str, bytes], name: str
) -> None:
    service = build_bazi_service(calendar_service)
    first = service.chart(INPUTS[name])
    assert _serialize(first) == reference[name]
    # T289: the round 19 field and the default extended Shensha are covered.
    if name == "demo-male":
        assert b'"pillar_void"' in reference[name]
        assert b'"fuxing_guiren"' in reference[name]
    for _ in range(REPEATS - 1):
        again = service.chart(INPUTS[name])
        assert again == first
        assert _serialize(again) == reference[name]


def test_new_service_instances_agree(reference: dict[str, bytes]) -> None:
    for _ in range(2):
        fresh = build_bazi_service(
            build_calendar_service(
                ephemeris_path=real_ephemeris_path(),
                expected_sha256=read_manifest().sha256,
            )
        )
        for name, inp in reversed(INPUTS.items()):
            assert _serialize(fresh.chart(inp)) == reference[name]


def test_http_bodies_are_identical_and_request_id_is_header_only(
    calendar_service: CalendarService,
) -> None:
    settings = AppSettings(
        env=Environment.DEVELOPMENT,
        rate_limit_per_minute=100_000,
        rate_limit_burst=100_000,
    )
    client = TestClient(create_app(settings, calendar_service=calendar_service))
    body = {
        "calendar": "gregorian",
        "gregorian_date": {"year": 1990, "month": 5, "day": 15},
        "time": {"precision": "minute", "hour": 10, "minute": 30},
        "timezone": "Asia/Taipei",
        "gender": "male",
    }
    first = client.post("/api/v1/bazi/chart", json=body)
    assert first.status_code == 200
    request_ids = {first.headers["x-request-id"]}
    for _ in range(HTTP_REPEATS - 1):
        response = client.post("/api/v1/bazi/chart", json=body)
        assert response.status_code == 200
        assert response.content == first.content
        assert response.headers["x-request-id"].encode() not in response.content
        request_ids.add(response.headers["x-request-id"])
    assert first.headers["x-request-id"].encode() not in first.content
    assert len(request_ids) == HTTP_REPEATS


# --- Frozen system dates -------------------------------------------------------------

BAZI_SOURCE = Path(__file__).resolve().parents[2] / "src" / "hbof" / "bazi"
CLOCK_READS = re.compile(
    r"\.now\(|\.today\(|utcnow|\btime\.time|time_ns|gmtime|localtime|ctime|asctime"
    r"|monotonic|perf_counter|process_time"
    r"|^\s*import time\b|^\s*from time import",
    re.MULTILINE,
)
_TIME_NAMES = (
    "time",
    "time_ns",
    "gmtime",
    "localtime",
    "ctime",
    "asctime",
    "strftime",
)


class _SameClass(type):
    """Keep `isinstance` / `issubclass` against the real class working."""

    real: type

    def __instancecheck__(cls, instance: object) -> bool:
        return isinstance(instance, cls.real)

    def __subclasscheck__(cls, subclass: type) -> bool:
        return issubclass(subclass, cls.real)


@dataclass(frozen=True)
class FrozenClock:
    instant: real_dt.datetime
    datetime: type[real_dt.datetime]
    date: type[real_dt.date]
    module: types.ModuleType
    patched_modules: tuple[str, ...]


def _frozen_classes(
    instant: real_dt.datetime,
) -> tuple[type[real_dt.datetime], type[real_dt.date]]:
    # Local time zone of the test: UTC. Naive readings are the UTC wall clock.
    naive_utc = instant.astimezone(real_dt.UTC).replace(tzinfo=None)

    class FrozenDatetime(real_dt.datetime, metaclass=_SameClass):
        @classmethod
        def now(cls, tz: real_dt.tzinfo | None = None) -> Any:
            if tz is None:
                return naive_utc
            return instant.astimezone(tz)

        @classmethod
        def utcnow(cls) -> Any:
            return naive_utc

        @classmethod
        def today(cls) -> Any:
            return naive_utc

    class FrozenDate(real_dt.date, metaclass=_SameClass):
        @classmethod
        def today(cls) -> Any:
            return naive_utc.date()

    FrozenDatetime.real = real_dt.datetime  # type: ignore[attr-defined]
    FrozenDate.real = real_dt.date  # type: ignore[attr-defined]
    return FrozenDatetime, FrozenDate


def _frozen_time(instant: real_dt.datetime) -> dict[str, Any]:
    seconds = instant.timestamp()
    real_strftime, real_asctime = time.strftime, time.asctime
    epoch = real_dt.datetime(1970, 1, 1, tzinfo=real_dt.UTC)

    def gmtime(secs: float | None = None) -> time.struct_time:
        # Pure-Python conversion: the Windows C runtime rejects pre-1970 seconds.
        moment = epoch + real_dt.timedelta(seconds=seconds if secs is None else secs)
        return time.struct_time((*moment.timetuple()[:8], 0))

    def asctime(t: Any = None) -> str:
        return real_asctime(gmtime() if t is None else t)

    def ctime(secs: float | None = None) -> str:
        return real_asctime(gmtime(secs))

    def strftime(fmt: str, t: Any = None) -> str:
        return real_strftime(fmt, gmtime() if t is None else t)

    return {
        "time": lambda: seconds,
        "time_ns": lambda: int(seconds) * 10**9,
        "gmtime": gmtime,
        "localtime": gmtime,  # local time zone of the test: UTC
        "ctime": ctime,
        "asctime": asctime,
        "strftime": strftime,
    }


@contextmanager
def frozen_clock(instant: real_dt.datetime) -> Iterator[FrozenClock]:
    frozen_datetime, frozen_date = _frozen_classes(instant)
    frozen_module = types.ModuleType("datetime")
    frozen_module.__dict__.update(real_dt.__dict__)
    frozen_module.datetime = frozen_datetime  # type: ignore[attr-defined]
    frozen_module.date = frozen_date  # type: ignore[attr-defined]
    patched: list[str] = []
    with pytest.MonkeyPatch.context() as patch:
        for name, function in _frozen_time(instant).items():
            patch.setattr(time, name, function)
        for name, module in list(sys.modules.items()):
            if not name.startswith("hbof.bazi") or module is None:
                continue
            for attr, value in list(vars(module).items()):
                replacement = {
                    id(real_dt.datetime): frozen_datetime,
                    id(real_dt.date): frozen_date,
                    id(real_dt): frozen_module,
                }.get(id(value))
                if replacement is not None:
                    patch.setattr(module, attr, replacement)
                    patched.append(f"{name}.{attr}")
        yield FrozenClock(
            instant, frozen_datetime, frozen_date, frozen_module, tuple(patched)
        )


def _real_time_functions() -> dict[str, Any]:
    return {name: getattr(time, name) for name in _TIME_NAMES}


@pytest.mark.parametrize(
    "instant", FROZEN_INSTANTS, ids=[i.isoformat() for i in FROZEN_INSTANTS]
)
def test_frozen_clock_reads_the_instant_and_restores(
    calendar_service: CalendarService, instant: real_dt.datetime
) -> None:
    build_bazi_service(calendar_service)  # load every hbof.bazi module first
    before = _real_time_functions()
    naive = instant.replace(tzinfo=None)  # FROZEN_INSTANTS are UTC
    with frozen_clock(instant) as clock:
        # time: every wall-clock entry point agrees with the instant (local = UTC).
        assert time.time() == instant.timestamp()
        assert time.time_ns() == int(instant.timestamp()) * 10**9
        assert time.gmtime()[:6] == naive.timetuple()[:6]
        assert time.localtime()[:6] == naive.timetuple()[:6]
        assert time.strftime("%Y-%m-%d %H:%M") == naive.strftime("%Y-%m-%d %H:%M")
        assert time.ctime() == time.asctime() == naive.ctime()
        # datetime: naive readings never go through the OS (no OSError for 1900),
        # and date.today() is the date of datetime.now() (2099-12-31 23:59 too).
        assert clock.datetime.now() == naive
        assert clock.datetime.today() == naive
        assert clock.datetime.utcnow() == naive
        assert clock.datetime.now(real_dt.UTC) == instant
        assert clock.date.today() == naive.date() == clock.datetime.now().date()
        assert clock.module.date.today() == clock.date.today()
        assert isinstance(naive, clock.datetime)
        assert isinstance(naive.date(), clock.date)
        # Every hbof.bazi binding of datetime / date / the module is frozen.
        assert set(clock.patched_modules) >= {
            "hbof.bazi.domain.chart.datetime",
            "hbof.bazi.domain.dayun.datetime",
            "hbof.bazi.domain.liunian.dt",
            "hbof.bazi.domain.models.dt",
            "hbof.bazi.api.schemas.dt",
        }
        for qualified in clock.patched_modules:
            module_name, attr = qualified.rsplit(".", 1)
            assert getattr(sys.modules[module_name], attr) in (
                clock.datetime,
                clock.date,
                clock.module,
            )
    # Restored on exit.
    assert _real_time_functions() == before
    assert abs(time.time() - real_dt.datetime.now(real_dt.UTC).timestamp()) < 60
    for qualified in clock.patched_modules:
        module_name, attr = qualified.rsplit(".", 1)
        assert getattr(sys.modules[module_name], attr) in (
            real_dt.datetime,
            real_dt.date,
            real_dt,
        )


def test_bazi_source_reads_no_system_clock() -> None:
    """Static scan: no clock read anywhere in `src/hbof/bazi/`."""
    files = sorted(BAZI_SOURCE.rglob("*.py"))
    assert len(files) > 10
    hits = [
        f"{path.relative_to(BAZI_SOURCE)}:{text.count(chr(10), 0, match.start()) + 1}"
        f": {match.group(0).strip()}"
        for path in files
        for text in [path.read_text(encoding="utf-8")]
        for match in CLOCK_READS.finditer(text)
    ]
    assert hits == []


def test_clock_scan_pattern_catches_clock_reads() -> None:
    """The scan pattern itself flags each kind of clock read."""
    for sample in (
        "x = datetime.now()",
        "x = dt.datetime.now(UTC)",
        "x = date.today()",
        "x = datetime.utcnow()",
        "x = time.time()",
        "x = time.time_ns()",
        "x = time.gmtime()",
        "x = time.localtime()",
        "x = time.ctime()",
        "x = time.monotonic()",
        "x = time.perf_counter()",
        "import time",
        "from time import time",
    ):
        assert CLOCK_READS.search(sample), sample
    for sample in ("x = dt.date(2000, 1, 1)", "x = value.strftime('%Y')", "timedelta"):
        assert not CLOCK_READS.search(sample), sample


@pytest.mark.parametrize("name", INPUTS)
def test_frozen_system_dates_do_not_change_the_chart(
    calendar_service: CalendarService, reference: dict[str, bytes], name: str
) -> None:
    years: set[tuple[int, ...]] = set()
    for instant in FROZEN_INSTANTS:
        with frozen_clock(instant):
            assert time.time() == instant.timestamp()
            result = build_bazi_service(calendar_service).chart(INPUTS[name])
            serialized = _serialize(result)
        assert serialized == reference[name]
        assert result.chart is not None
        assert result.chart.liunian is not None
        years.add(tuple(entry.year for entry in result.chart.liunian))
    assert len(years) == 1  # the Liunian range never follows the system date
