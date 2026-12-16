"""Calendar HTTP router and the start-up wiring of its service (tasks T086; FR-034).

`router` carries the five `/api/v1/calendar/` endpoints. They arrive with the user
stories (tasks T101 onwards) as synchronous `def` handlers — run in the threadpool, so
a cold year's root finding never blocks the event loop or `/healthz` (R3-11) — and
only call the shared `CalendarService` (FR-034). Mounted by `hbof.main` only.

`build_service` is what `hbof.main`'s lifespan calls: it lives here, inside the calendar
package, because the ephemeris manifest is an internal of the astronomy adapter.
"""

from __future__ import annotations

from fastapi import APIRouter

from hbof.calendar.application.service import CalendarService, build_calendar_service
from hbof.calendar.astronomy.ephemeris import (
    EPHEMERIS_PATH_ENV,
    EphemerisIntegrityError,
    read_manifest,
)
from hbof.shared.config import AppSettings

router = APIRouter(prefix="/api/v1/calendar", tags=["calendar"])


def build_service(settings: AppSettings) -> CalendarService:
    """The process-wide service, verified against the packaged manifest (fail-fast).

    Raises `EphemerisIntegrityError` when `HBOF_EPHEMERIS_PATH` is not configured or
    the file is missing or fails its SHA-256. With `HBOF_WARMUP_YEARS` the year range
    is pre-computed before the application reports ready (SPEC-011).
    """
    if settings.ephemeris_path is None:
        raise EphemerisIntegrityError(f"{EPHEMERIS_PATH_ENV} is not set")
    service = build_calendar_service(
        ephemeris_path=settings.ephemeris_path,
        expected_sha256=read_manifest().sha256,
    )
    warmup = settings.warmup_years
    if warmup is not None:
        service.warm_up(range(warmup.start, warmup.end + 1))
    return service
