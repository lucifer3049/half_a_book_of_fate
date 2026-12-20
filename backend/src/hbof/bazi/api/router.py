"""BaZi HTTP router (tasks T048; FR-050, FR-054; research R-12; python-interface §5).

Exposes `POST /api/v1/bazi/chart` as a synchronous `def` handler (runs in FastAPI's
threadpool). Delegates all work to the shared `BaziService`, lets `BaziError` flow to
the application's `BaziError` exception handler, and translates `CalendarError` into
the exact same contract `ApiError` as 001 (FR-004).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Final

from fastapi import APIRouter, Request
from fastapi.responses import Response

from hbof.bazi.api.schemas import (
    BaziChartRequest,
    BaziChartResponse,
    serialize_bazi_chart_result,
)
from hbof.bazi.application.service import BaziService
from hbof.calendar import CalendarError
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

_RESPONSES: Final[dict[int | str, dict[str, object]]] = {
    status: {"model": ErrorResponse} for status in (400, 403, 413, 422, 429, 500)
}

router = APIRouter(prefix="/api/v1/bazi", tags=["bazi"])


def _service(request: Request) -> BaziService:
    service: BaziService = request.app.state.bazi_service
    return service


def _calendar_api_error(error: CalendarError) -> ApiError:
    """Pass through a 001 `CalendarError` with identical code and details."""
    details: Mapping[str, object] = error.details
    raw_candidates = details.get("candidates")
    candidates: list[AmbiguousTimeCandidate] | None = None
    if isinstance(raw_candidates, tuple):
        candidates = [
            AmbiguousTimeCandidate(
                occurrence=Occurrence(str(item["occurrence"])),
                utc_offset=UtcOffset(str(item["utc_offset"])),
                is_dst=bool(item["is_dst"]),
            )
            for item in raw_candidates
            if isinstance(item, Mapping)
        ]
    offset_before = details.get("offset_before")
    offset_after = details.get("offset_after")
    gap_minutes = details.get("gap_minutes")
    field = details.get("field")
    raw_allowed = details.get("allowed_values")
    allowed_values = (
        [item for item in raw_allowed if isinstance(item, str)]
        if isinstance(raw_allowed, tuple)
        else None
    )
    return ApiError(
        ErrorCode(error.code.value),
        details=ErrorDetails(
            candidates=candidates,
            offset_before=UtcOffset(offset_before)
            if isinstance(offset_before, str)
            else None,
            offset_after=UtcOffset(offset_after)
            if isinstance(offset_after, str)
            else None,
            gap_minutes=gap_minutes
            if isinstance(gap_minutes, int) and not isinstance(gap_minutes, bool)
            else None,
            field=field if isinstance(field, str) else None,
            allowed_values=allowed_values,
        ),
    )


@router.post(
    "/chart",
    operation_id="computeBaziChart",
    response_model=BaziChartResponse,
    responses=_RESPONSES,
)
def compute_bazi_chart(body: BaziChartRequest, request: Request) -> Response:
    """Compute a BaZi chart (sync `def`: runs in the threadpool, R-12)."""
    try:
        result = _service(request).chart(body.to_domain())
    except CalendarError as error:
        raise _calendar_api_error(error) from None
    return Response(serialize_bazi_chart_result(result), media_type=JSON_MEDIA_TYPE)
