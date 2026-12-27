"""Application factory (tasks T086; FR-034, FR-035; research R-09, R-17).

`create_app(settings)` assembles the FastAPI application:

- Middleware onion, outer → inner (SPEC-004, plan R3-04): `access_log` →
  `security_headers` → `trusted_proxy` → `https_guard` → `origin_guard` →
  `CORSMiddleware` → `rate_limit` → `body_limit` (`/api/v1/calendar/` locked at 4 KiB,
  SPEC-013; `/api/v1/explain/` at 48 KiB, 003) → routes.
- The contract error handlers (`ErrorResponse`, nothing echoed).
- `/healthz`: 200 `{status, calendar_rule_version}` only while `app.state.ready` is
  `True`; otherwise — lifespan not finished, or shutting down — 503
  `API_SERVICE_UNAVAILABLE` (R-17, R3-11). Exempt from the HTTPS guard and the rate
  limit (owner approved 2026-12-16).
- Lifespan: builds the `CalendarService` from the verified ephemeris
  (`HBOF_EPHEMERIS_PATH`; any integrity failure aborts start-up), runs the optional
  `HBOF_WARMUP_YEARS` warm-up, stores the service in `app.state.calendar_service` and
  only then sets `app.state.ready`; on shutdown readiness is withdrawn first. A service
  passed to `create_app` is used as is. `create_app` itself never reads the ephemeris.
  `app.state.usage_store` holds the AI usage records, or `None` while AI is unavailable
  (003 R-11); a database problem never stops the charts from starting.
  `app.state.explain_service` answers questions about a chart (003).
- Production (`HBOF_ENV=production`) serves no `/docs`, `/redoc` or `/openapi.json`.
- `redirect_slashes=False`: a known path with a trailing slash is a 404
  `API_NOT_FOUND`, never a 307 redirect (T171 ruling R-003).
- The generated OpenAPI document keeps integral numeric bounds (`minimum`, `maximum`,
  `multipleOf`, …) as JSON integers, as Pydantic emits them and the contract writes
  them; FastAPI's OpenAPI model would otherwise turn `11` into `11.0` (tasks T094).

`uvicorn hbof.main:app` (quickstart §5) resolves `app` lazily through the module
`__getattr__`: logging is switched to the whitelist JSON formatter and the settings
are read from the environment only then, never as an import side effect.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager
from typing import Any, Final, Literal, cast

from fastapi import FastAPI, Request
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.responses import Response

from hbof.bazi import BaziError, BaziService, build_bazi_service
from hbof.bazi.api.router import router as bazi_router
from hbof.bazi.api.schemas import STANDALONE_CONTRACT_ENUMS, BaziChartRequest
from hbof.calendar import CALENDAR_RULE_VERSION, CalendarError, CalendarService
from hbof.calendar.api.router import build_service
from hbof.calendar.api.router import router as calendar_router
from hbof.calendar.api.schemas import calendar_api_error
from hbof.explain.api.router import AskedQuestion, AskedReport
from hbof.explain.api.router import build_router as build_explain_router
from hbof.explain.api.schemas import QuestionFields, ReportFields
from hbof.explain.application.service import ExplainService
from hbof.explain.infrastructure.mock_provider import MockProvider
from hbof.explain.infrastructure.usage import open_usage_store
from hbof.shared.config import (
    DEFAULT_AI_RATE_BURST,
    DEFAULT_AI_RATE_PER_MINUTE,
    EXPLAIN_API_PREFIX,
    AiSettings,
    AppSettings,
    load_settings,
)
from hbof.shared.errors import (
    ApiError,
    ErrorCode,
    ErrorDetails,
    ErrorResponse,
    error_response,
    install_exception_handlers,
)
from hbof.shared.http.access_log import AccessLogMiddleware
from hbof.shared.http.body_limit import BodyLimitMiddleware
from hbof.shared.http.https_guard import HttpsGuardMiddleware
from hbof.shared.http.origin_guard import OriginGuardMiddleware
from hbof.shared.http.rate_limit import RateLimitMiddleware, TokenBucketRateLimiter
from hbof.shared.http.security_headers import SecurityHeadersMiddleware
from hbof.shared.http.trusted_proxy import TrustedProxyMiddleware
from hbof.shared.llm.claude import ClaudeProvider
from hbof.shared.llm.profiles import MOCK_PROFILE
from hbof.shared.llm.provider import LlmProvider
from hbof.shared.logging import configure_logging

API_TITLE: Final = "Half a Book of Fate API"
API_VERSION: Final = "1.0.0"
HEALTH_PATH: Final = "/healthz"
#: Fits the longest history in Chinese the contract of 003 allows ("處理次序").
EXPLAIN_MAX_BODY_BYTES: Final = 48 * 1024
# Browsers may send these cross-origin (allow-listed origins only); the guard and the
# limiter answer with JSON whose request id and retry delay scripts may read.
CORS_ALLOW_METHODS: Final = ("GET", "POST")
CORS_ALLOW_HEADERS: Final = ("content-type",)
CORS_EXPOSE_HEADERS: Final = ("X-Request-Id", "Retry-After")
CORS_MAX_AGE_SECONDS: Final = 600

_logger = logging.getLogger("hbof.main")


#: JSON Schema keywords whose values are numbers; FastAPI's `Schema` model types them
#: `float`, so an integral contract bound would otherwise be emitted as `11.0`.
NUMERIC_SCHEMA_KEYWORDS: Final = frozenset(
    {"minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum", "multipleOf"}
)


def _integral_bounds(node: object) -> object:
    """Copy of an OpenAPI document with integral numeric bounds written as `int`."""
    if isinstance(node, list):
        return [_integral_bounds(item) for item in cast("list[object]", node)]
    if not isinstance(node, dict):
        return node
    result: dict[str, object] = {}
    for key, value in cast("dict[str, object]", node).items():
        if (
            key in NUMERIC_SCHEMA_KEYWORDS
            and isinstance(value, float)
            and value.is_integer()
        ):
            result[key] = int(value)
        else:
            result[key] = _integral_bounds(value)
    return result


def _install_contract_openapi(app: FastAPI) -> None:
    generate: Callable[[], dict[str, Any]] = app.openapi

    def openapi() -> dict[str, Any]:
        if app.openapi_schema is None:
            document = cast("dict[str, Any]", _integral_bounds(generate()))
            schemas = document.setdefault("components", {}).setdefault("schemas", {})
            for enum_cls in STANDALONE_CONTRACT_ENUMS:
                schemas.setdefault(
                    enum_cls.__name__, TypeAdapter(enum_cls).json_schema()
                )
            app.openapi_schema = document
        return app.openapi_schema

    app.openapi = openapi


def _install_bazi_error_handler(app: FastAPI) -> None:
    async def handle_bazi_error(request: Request, exc: Exception) -> Response:
        if not isinstance(exc, BaziError):
            raise exc
        field = exc.details.get("field")
        raw_allowed = exc.details.get("allowed_values")
        allowed_values = list(raw_allowed) if isinstance(raw_allowed, tuple) else None
        return error_response(
            request.scope,
            ErrorCode(exc.code.value),
            details=ErrorDetails(
                field=field if isinstance(field, str) else None,
                allowed_values=allowed_values,
            ),
        )

    app.add_exception_handler(BaziError, handle_bazi_error)


def _install_calendar_error_handler(app: FastAPI) -> None:
    """For the explain endpoints; the chart endpoints translate these themselves."""

    async def handle_calendar_error(request: Request, exc: Exception) -> Response:
        if not isinstance(exc, CalendarError):
            raise exc
        error = calendar_api_error(exc)
        return error_response(
            request.scope, error.code, details=error.details, headers=error.headers
        )

    app.add_exception_handler(CalendarError, handle_calendar_error)


class ExplainAnswerRequest(QuestionFields):
    """Joins the question of 003 with the chart request of 002."""

    chart_request: BaziChartRequest = Field(repr=False)


async def _read_question(body: ExplainAnswerRequest) -> AskedQuestion:
    return AskedQuestion(body.to_question(), body.chart_request.to_domain)


class ExplainReportRequest(ReportFields):
    chart_request: BaziChartRequest = Field(repr=False)


async def _read_report(body: ExplainReportRequest) -> AskedReport:
    return AskedReport(body.terms_id, body.chart_request.to_domain)


def _ai_provider(ai: AiSettings | None) -> LlmProvider | None:
    if ai is None:
        return None
    if ai.provider is MOCK_PROFILE:
        return MockProvider()
    return ClaudeProvider(ai.api_key) if ai.api_key else None


class HealthResponse(BaseModel):
    """Contract `HealthResponse`: no personal data, rule version only."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    status: Literal["ok"]
    calendar_rule_version: str


def _middleware(settings: AppSettings) -> list[Middleware]:
    """The onion, outer → inner (the order `app.user_middleware` reports)."""
    ai = settings.ai
    return [
        Middleware(AccessLogMiddleware),
        Middleware(SecurityHeadersMiddleware),
        Middleware(TrustedProxyMiddleware, trusted_proxies=settings.trusted_proxies),
        Middleware(HttpsGuardMiddleware, enabled=settings.is_production),
        Middleware(
            OriginGuardMiddleware, allowed_origins=settings.cors_allowed_origins
        ),
        Middleware(
            CORSMiddleware,
            allow_origins=list(settings.cors_allowed_origins),
            allow_methods=list(CORS_ALLOW_METHODS),
            allow_headers=list(CORS_ALLOW_HEADERS),
            expose_headers=list(CORS_EXPOSE_HEADERS),
            allow_credentials=False,
            max_age=CORS_MAX_AGE_SECONDS,
        ),
        Middleware(
            RateLimitMiddleware,
            limiter=TokenBucketRateLimiter(
                per_minute=settings.rate_limit_per_minute,
                burst=settings.rate_limit_burst,
            ),
            explain_limiter=TokenBucketRateLimiter(
                per_minute=ai.rate_per_minute if ai else DEFAULT_AI_RATE_PER_MINUTE,
                burst=ai.rate_burst if ai else DEFAULT_AI_RATE_BURST,
            ),
        ),
        Middleware(
            BodyLimitMiddleware,
            default_max_bytes=settings.max_body_bytes,
            path_overrides=(
                *settings.body_limit_overrides,
                (EXPLAIN_API_PREFIX, EXPLAIN_MAX_BODY_BYTES),
            ),
        ),
    ]


def create_app(
    settings: AppSettings,
    *,
    calendar_service: CalendarService | None = None,
    bazi_service: BaziService | None = None,
    explain_service: ExplainService | None = None,
) -> FastAPI:
    """Build the application; services are built in the lifespan unless injected."""

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
        if calendar_service is None:
            app.state.calendar_service = build_service(settings)
        if bazi_service is None:
            app.state.bazi_service = build_bazi_service(app.state.calendar_service)
        if settings.is_production and settings.ai and not settings.trusted_proxies:
            _logger.warning("HBOF_TRUSTED_PROXIES is empty: all visitors share a limit")
        app.state.usage_store = open_usage_store(settings)
        provider: LlmProvider | None = None
        if explain_service is None:
            if app.state.usage_store is not None:
                provider = _ai_provider(settings.ai)
            app.state.explain_service = ExplainService(
                ai=settings.ai,
                provider=provider,
                store=app.state.usage_store,
                bazi=app.state.bazi_service,
                calendar=app.state.calendar_service,
            )
        app.state.ready = True
        try:
            yield
        finally:
            app.state.ready = False
            app.state.explain_service.close()
            if isinstance(provider, ClaudeProvider):
                await provider.close()

    docs = not settings.is_production
    app = FastAPI(
        title=API_TITLE,
        version=API_VERSION,
        docs_url="/docs" if docs else None,
        redoc_url="/redoc" if docs else None,
        openapi_url="/openapi.json" if docs else None,
        middleware=_middleware(settings),
        lifespan=lifespan,
        # A known path plus a trailing slash is an unmatched route: 404 `API_NOT_FOUND`
        # as the contract states, not Starlette's 307 whose `Location` is built from
        # the request `Host` and which makes clients resend a birth-data body (R-003).
        redirect_slashes=False,
    )
    if calendar_service is not None:
        app.state.calendar_service = calendar_service
    if bazi_service is not None:
        app.state.bazi_service = bazi_service
    elif calendar_service is not None:
        app.state.bazi_service = build_bazi_service(calendar_service)
    if explain_service is not None:
        app.state.explain_service = explain_service
    install_exception_handlers(app)
    _install_bazi_error_handler(app)
    _install_calendar_error_handler(app)

    async def health() -> HealthResponse:
        # `async def`: answered on the event loop even when the threadpool is busy
        # with cold-year computations (R3-11).
        if getattr(app.state, "ready", False) is not True:
            raise ApiError(ErrorCode.API_SERVICE_UNAVAILABLE)
        return HealthResponse(status="ok", calendar_rule_version=CALENDAR_RULE_VERSION)

    app.add_api_route(
        HEALTH_PATH,
        health,
        methods=["GET"],
        response_model=HealthResponse,
        tags=["ops"],
        operation_id="health",
        responses={503: {"model": ErrorResponse}},
    )
    app.include_router(calendar_router)
    app.include_router(bazi_router)
    app.include_router(build_explain_router(_read_question, _read_report))
    _install_contract_openapi(app)
    return app


_default_app: list[FastAPI] = []


def __getattr__(name: str) -> FastAPI:
    """`hbof.main:app` for uvicorn, created on first access (PEP 562)."""
    if name != "app":
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    if not _default_app:
        configure_logging()
        _default_app.append(create_app(load_settings()))
    return _default_app[0]
