"""HTTP router of the AI explanation (003 T022; contracts/explain-api.md).

Both requests contain the chart request of 002, and only `hbof.main` may know both
schemas. It therefore passes in the dependencies that read them.
"""

from __future__ import annotations

from collections.abc import Callable, Coroutine
from dataclasses import dataclass
from typing import Any, Final

from fastapi import APIRouter, Depends, Request

from hbof.bazi import BaziChartInput
from hbof.explain.api.schemas import (
    ExplainAnswer,
    ExplainReport,
    ExplainStatus,
    answer_response,
    report_response,
    status_response,
)
from hbof.explain.application.models import Question
from hbof.explain.application.service import ExplainService
from hbof.explain.domain.errors import ExplainError
from hbof.shared.errors import ApiError, ErrorCode, ErrorDetails, ErrorResponse
from hbof.shared.http.rate_limit import client_key


@dataclass(frozen=True, slots=True)
class AskedQuestion:
    question: Question
    #: Read after the crisis check only: an unusable chart must not hide a crisis.
    chart: Callable[[], BaziChartInput]


@dataclass(frozen=True, slots=True)
class AskedReport:
    terms_id: str | None
    chart: Callable[[], BaziChartInput]


def _errors(*statuses: int) -> dict[int | str, dict[str, Any]]:
    return {status: {"model": ErrorResponse} for status in statuses}


_PAID_ERRORS: Final = _errors(400, 403, 409, 413, 422, 429, 500, 503)


def _service(request: Request) -> ExplainService:
    service: ExplainService = request.app.state.explain_service
    return service


def _source(request: Request) -> str:
    return client_key(request.client.host if request.client else None)


def _api_error(error: ExplainError) -> ApiError:
    retry_after = error.retry_after_seconds
    return ApiError(
        ErrorCode(error.code.value),
        details=ErrorDetails(
            field=error.field, categories=list(error.categories) or None
        ),
        headers=None if retry_after is None else {"Retry-After": str(retry_after)},
    )


def build_router(
    read_question: Callable[..., Coroutine[Any, Any, AskedQuestion]],
    read_report: Callable[..., Coroutine[Any, Any, AskedReport]],
) -> APIRouter:
    router = APIRouter(prefix="/api/v1/explain", tags=["explain"])

    @router.get("/status", operation_id="getExplainStatus", responses=_errors(403, 500))
    async def get_status(request: Request) -> ExplainStatus:
        return status_response(await _service(request).status())

    @router.post(
        "/bazi/answers", operation_id="answerBaziQuestion", responses=_PAID_ERRORS
    )
    async def answer_question(
        request: Request,
        asked: AskedQuestion = Depends(read_question),  # noqa: B008
    ) -> ExplainAnswer:
        try:
            answer = await _service(request).answer(
                asked.question, chart=asked.chart, source=_source(request)
            )
        except ExplainError as error:
            raise _api_error(error) from None
        return answer_response(answer)

    @router.post(
        "/bazi/reports", operation_id="createBaziReport", responses=_PAID_ERRORS
    )
    async def create_report(
        request: Request,
        asked: AskedReport = Depends(read_report),  # noqa: B008
    ) -> ExplainReport:
        try:
            report = await _service(request).report(
                asked.terms_id, chart=asked.chart, source=_source(request)
            )
        except ExplainError as error:
            raise _api_error(error) from None
        return report_response(report)

    del get_status, answer_question, create_report  # registered by the decorators
    return router
