"""BaZi HTTP router (tasks T048; FR-050, FR-054; research R-12; python-interface §5).

Exposes `POST /api/v1/bazi/chart` as a synchronous `def` handler (runs in FastAPI's
threadpool). Delegates all work to the shared `BaziService`, lets `BaziError` flow to
the application's `BaziError` exception handler, and translates `CalendarError` into
the exact same contract `ApiError` as 001 (FR-004).
"""

from __future__ import annotations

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
from hbof.calendar.api.schemas import calendar_api_error
from hbof.shared.errors import ErrorResponse

JSON_MEDIA_TYPE: Final = "application/json"

_RESPONSES: Final[dict[int | str, dict[str, object]]] = {
    status: {"model": ErrorResponse} for status in (400, 403, 413, 422, 429, 500)
}

router = APIRouter(prefix="/api/v1/bazi", tags=["bazi"])


def _service(request: Request) -> BaziService:
    service: BaziService = request.app.state.bazi_service
    return service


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
        raise calendar_api_error(error) from None
    return Response(serialize_bazi_chart_result(result), media_type=JSON_MEDIA_TYPE)
