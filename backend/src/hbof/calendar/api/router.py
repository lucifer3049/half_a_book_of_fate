"""Calendar HTTP router and the start-up wiring of its service (tasks T086; FR-034).

`router` carries the five `/api/v1/calendar/` endpoints (birth moment and solar terms
since T101, the three lunar endpoints since T137) as synchronous `def` handlers — run
in the threadpool, so a cold year's root finding never blocks the event loop or
`/healthz` (R3-11) — that only call the shared `CalendarService` (FR-034). Mounted by
`hbof.main` only.

`build_service` is what `hbof.main`'s lifespan calls: it lives here, inside the calendar
package, because the ephemeris manifest is an internal of the astronomy adapter.
"""

from __future__ import annotations

import re
from typing import Annotated, Final

from fastapi import APIRouter, Request
from fastapi.responses import Response
from pydantic import BeforeValidator

from hbof.calendar.api.schemas import (
    BirthMomentRequest,
    CalendarResult,
    GregorianToLunarRequest,
    LunarConversionResult,
    LunarToGregorianRequest,
    LunarYearInfo,
    SolarTermsResponse,
    serialize_calendar_result,
    serialize_lunar_conversion,
    serialize_lunar_year_info,
    serialize_solar_terms,
    settings_to_domain,
)
from hbof.calendar.application.service import CalendarService, build_calendar_service
from hbof.calendar.astronomy.ephemeris import (
    EPHEMERIS_PATH_ENV,
    EphemerisIntegrityError,
    read_manifest,
)
from hbof.calendar.domain.errors import CalendarError, DetailValue
from hbof.shared.config import AppSettings
from hbof.shared.errors import (
    AmbiguousTimeCandidate,
    ApiError,
    ErrorCode,
    ErrorDetails,
    ErrorResponse,
    Occurrence,
    UtcOffset,
)

JSON_MEDIA_TYPE: Final = "application/json"
_DECIMAL_INTEGER: Final = re.compile(r"-?[0-9]+")


def _decimal_integer(value: object) -> object:
    """Path years are plain decimal integers: `2024.0`, `2_024` or ` 2024` are not."""
    if isinstance(value, str) and _DECIMAL_INTEGER.fullmatch(value) is None:
        raise ValueError("expected a decimal integer")
    return value


PathYear = Annotated[int, BeforeValidator(_decimal_integer)]

_ERRORS: Final[dict[int | str, dict[str, object]]] = {
    status: {"model": ErrorResponse} for status in (400, 403, 422, 429, 500)
}

router = APIRouter(prefix="/api/v1/calendar", tags=["calendar"])


def _service(request: Request) -> CalendarService:
    service: CalendarService = request.app.state.calendar_service
    return service


def _api_error(error: CalendarError) -> ApiError:
    """The contract error of a domain error; `details` are whitelisted already."""
    details = error.details
    return ApiError(
        ErrorCode(error.code.value),
        details=ErrorDetails(
            candidates=_candidates(details.get("candidates")),
            offset_before=_offset_detail(details.get("offset_before")),
            offset_after=_offset_detail(details.get("offset_after")),
            gap_minutes=_int_detail(details.get("gap_minutes")),
            field=_str_detail(details.get("field")),
            allowed_values=_list_detail(details.get("allowed_values")),
        ),
    )


def _candidates(value: DetailValue | None) -> list[AmbiguousTimeCandidate] | None:
    if not isinstance(value, tuple):
        return None
    return [
        AmbiguousTimeCandidate(
            occurrence=Occurrence(str(item["occurrence"])),
            utc_offset=UtcOffset(str(item["utc_offset"])),
            is_dst=bool(item["is_dst"]),
        )
        for item in value
        if not isinstance(item, str)
    ]


def _offset_detail(value: DetailValue | None) -> UtcOffset | None:
    return UtcOffset(value) if isinstance(value, str) else None


def _int_detail(value: DetailValue | None) -> int | None:
    return value if isinstance(value, int) else None


def _str_detail(value: DetailValue | None) -> str | None:
    return value if isinstance(value, str) else None


def _list_detail(value: DetailValue | None) -> list[str] | None:
    if not isinstance(value, tuple):
        return None
    return [item for item in value if isinstance(item, str)]


@router.post(
    "/birth-moment",
    operation_id="resolveBirthMoment",
    response_model=CalendarResult,
    responses={**_ERRORS, 413: {"model": ErrorResponse}},
)
def resolve_birth_moment(body: BirthMomentRequest, request: Request) -> Response:
    """Birth-moment query (User Story 1; sync `def`: runs in the threadpool, R3-11)."""
    try:
        result = _service(request).resolve_birth_moment(body.to_domain())
    except CalendarError as error:
        raise _api_error(error) from None
    return Response(serialize_calendar_result(result), media_type=JSON_MEDIA_TYPE)


@router.get(
    "/solar-terms/{year}",
    operation_id="getSolarTerms",
    response_model=SolarTermsResponse,
    responses=_ERRORS,
)
def get_solar_terms(year: PathYear, request: Request) -> Response:
    """The 24 solar terms of a Gregorian year (User Story 1 #8)."""
    service = _service(request)
    try:
        terms = service.solar_terms(year)
    except CalendarError as error:
        raise _api_error(error) from None
    body = serialize_solar_terms(year, terms, service.rule_manifest())
    return Response(body, media_type=JSON_MEDIA_TYPE)


@router.post(
    "/lunar/from-gregorian",
    operation_id="convertGregorianToLunar",
    response_model=LunarConversionResult,
    responses={**_ERRORS, 413: {"model": ErrorResponse}},
)
def convert_gregorian_to_lunar(
    body: GregorianToLunarRequest, request: Request
) -> Response:
    """Gregorian → lunar (User Story 4); `body.date` goes to the service unparsed."""
    try:
        result = _service(request).gregorian_to_lunar(
            body.date,
            settings=settings_to_domain(body.settings),
            timezone=body.timezone,
        )
    except CalendarError as error:
        raise _api_error(error) from None
    return Response(serialize_lunar_conversion(result), media_type=JSON_MEDIA_TYPE)


@router.post(
    "/lunar/to-gregorian",
    operation_id="convertLunarToGregorian",
    response_model=LunarConversionResult,
    responses={**_ERRORS, 413: {"model": ErrorResponse}},
)
def convert_lunar_to_gregorian(
    body: LunarToGregorianRequest, request: Request
) -> Response:
    """Lunar (with the leap flag) → Gregorian (User Story 4)."""
    try:
        result = _service(request).lunar_to_gregorian(
            body.to_domain(),
            settings=settings_to_domain(body.settings),
            timezone=body.timezone,
        )
    except CalendarError as error:
        raise _api_error(error) from None
    return Response(serialize_lunar_conversion(result), media_type=JSON_MEDIA_TYPE)


@router.get(
    "/lunar/years/{lunar_year}",
    operation_id="getLunarYearInfo",
    response_model=LunarYearInfo,
    responses=_ERRORS,
)
def get_lunar_year_info(lunar_year: PathYear, request: Request) -> Response:
    """正月初一, leap month and month lengths of a lunar year (FR-011)."""
    try:
        info = _service(request).lunar_year_info(lunar_year)
    except CalendarError as error:
        raise _api_error(error) from None
    return Response(serialize_lunar_year_info(info), media_type=JSON_MEDIA_TYPE)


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
