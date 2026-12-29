"""Error framework: `ErrorResponse`, error codes and exception handlers.

Tasks T072; FR-031, FR-032; research R-10, R-17; contract `contracts/openapi.json`
(`ErrorResponse`, `ErrorBody`, `ErrorDetails`, `ErrorCode`).

- Every 4xx/5xx body is `{"error": {"code", "message", "details", "request_id"}}`.
- `message` is a fixed English developer message looked up by code; input values are
  never interpolated, and `details` only accepts the whitelisted fields of the contract.
- `RequestValidationError` → 400 `API_REQUEST_MALFORMED` whose `details.fields` lists
  field paths only. A path segment survives only if it is a name or discriminator value
  that the application's own OpenAPI contract declares, or an array index; anything
  else (for example an unknown key rejected by `extra="forbid"`) becomes `"<unknown>"`.
- Unhandled exceptions → 500 `API_INTERNAL_ERROR` without details; only the exception
  type and the request id are logged, never `str(exc)`.

This module sits below `hbof.calendar` and never imports it: the `CAL_*` codes are
listed here as literals so the transport layer can render them.
"""

from __future__ import annotations

import logging
import uuid
from collections.abc import Mapping, MutableMapping, Sequence
from enum import StrEnum
from types import MappingProxyType
from typing import Any, Final, cast

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict, Field, RootModel
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import Response
from starlette.types import Receive, Send

UNKNOWN_SEGMENT: Final = "<unknown>"
REQUEST_ID_SCOPE_KEY: Final = "hbof.request_id"
ERROR_CODE_SCOPE_KEY: Final = "hbof.error_code"
ERRORS_LOGGER_NAME: Final = "hbof.errors"

# Request-parameter locations FastAPI puts first in a validation error's `loc`.
_LOCATION_ROOTS: Final = frozenset({"body", "query", "path", "header", "cookie"})
_PARAMETER_LOCATIONS: Final = frozenset({"query", "path", "header", "cookie"})

_logger = logging.getLogger(ERRORS_LOGGER_NAME)


class ErrorCode(StrEnum):
    """Site-wide codes in contract order (001, 002 and 003)."""

    CAL_TIMEZONE_MISSING = "CAL_TIMEZONE_MISSING"
    CAL_TIMEZONE_INVALID = "CAL_TIMEZONE_INVALID"
    CAL_INVALID_DATETIME = "CAL_INVALID_DATETIME"
    CAL_YEAR_OUT_OF_RANGE = "CAL_YEAR_OUT_OF_RANGE"
    CAL_NONEXISTENT_LOCAL_TIME = "CAL_NONEXISTENT_LOCAL_TIME"
    CAL_AMBIGUOUS_LOCAL_TIME = "CAL_AMBIGUOUS_LOCAL_TIME"
    CAL_INVALID_LUNAR_DATE = "CAL_INVALID_LUNAR_DATE"
    CAL_UNKNOWN_RULE_SETTING = "CAL_UNKNOWN_RULE_SETTING"
    CAL_LONGITUDE_REQUIRED = "CAL_LONGITUDE_REQUIRED"
    CAL_LONGITUDE_INVALID = "CAL_LONGITUDE_INVALID"
    CAL_ZI_HOUR_UNSPECIFIED = "CAL_ZI_HOUR_UNSPECIFIED"
    CAL_INSUFFICIENT_INPUT = "CAL_INSUFFICIENT_INPUT"
    CAL_RATE_LIMITED = "CAL_RATE_LIMITED"
    BAZI_GENDER_REQUIRED = "BAZI_GENDER_REQUIRED"
    BAZI_GENDER_INVALID = "BAZI_GENDER_INVALID"
    BAZI_UNKNOWN_RULE_SETTING = "BAZI_UNKNOWN_RULE_SETTING"
    BAZI_RATE_LIMITED = "BAZI_RATE_LIMITED"
    EXPLAIN_INVALID_QUESTION = "EXPLAIN_INVALID_QUESTION"
    EXPLAIN_PERSONAL_DATA = "EXPLAIN_PERSONAL_DATA"
    EXPLAIN_CONSENT_REQUIRED = "EXPLAIN_CONSENT_REQUIRED"
    EXPLAIN_REPORT_NOT_SUPPORTED = "EXPLAIN_REPORT_NOT_SUPPORTED"
    EXPLAIN_DISABLED = "EXPLAIN_DISABLED"
    EXPLAIN_BUDGET_REACHED = "EXPLAIN_BUDGET_REACHED"
    EXPLAIN_HOURLY_BUDGET_REACHED = "EXPLAIN_HOURLY_BUDGET_REACHED"
    EXPLAIN_RATE_LIMITED = "EXPLAIN_RATE_LIMITED"
    EXPLAIN_PROVIDER_UNAVAILABLE = "EXPLAIN_PROVIDER_UNAVAILABLE"
    API_REQUEST_MALFORMED = "API_REQUEST_MALFORMED"
    API_PAYLOAD_TOO_LARGE = "API_PAYLOAD_TOO_LARGE"
    API_ORIGIN_NOT_ALLOWED = "API_ORIGIN_NOT_ALLOWED"
    API_HTTPS_REQUIRED = "API_HTTPS_REQUIRED"
    API_NOT_FOUND = "API_NOT_FOUND"
    API_METHOD_NOT_ALLOWED = "API_METHOD_NOT_ALLOWED"
    API_INTERNAL_ERROR = "API_INTERNAL_ERROR"
    API_SERVICE_UNAVAILABLE = "API_SERVICE_UNAVAILABLE"


_STATUS: Final[Mapping[ErrorCode, int]] = MappingProxyType(
    {
        ErrorCode.CAL_TIMEZONE_MISSING: 422,
        ErrorCode.CAL_TIMEZONE_INVALID: 422,
        ErrorCode.CAL_INVALID_DATETIME: 422,
        ErrorCode.CAL_YEAR_OUT_OF_RANGE: 422,
        ErrorCode.CAL_NONEXISTENT_LOCAL_TIME: 422,
        ErrorCode.CAL_AMBIGUOUS_LOCAL_TIME: 422,
        ErrorCode.CAL_INVALID_LUNAR_DATE: 422,
        ErrorCode.CAL_UNKNOWN_RULE_SETTING: 422,
        ErrorCode.CAL_LONGITUDE_REQUIRED: 422,
        ErrorCode.CAL_LONGITUDE_INVALID: 422,
        ErrorCode.CAL_ZI_HOUR_UNSPECIFIED: 422,
        ErrorCode.CAL_INSUFFICIENT_INPUT: 422,
        ErrorCode.CAL_RATE_LIMITED: 429,
        ErrorCode.BAZI_GENDER_REQUIRED: 422,
        ErrorCode.BAZI_GENDER_INVALID: 422,
        ErrorCode.BAZI_UNKNOWN_RULE_SETTING: 422,
        ErrorCode.BAZI_RATE_LIMITED: 429,
        ErrorCode.EXPLAIN_INVALID_QUESTION: 422,
        ErrorCode.EXPLAIN_PERSONAL_DATA: 422,
        ErrorCode.EXPLAIN_CONSENT_REQUIRED: 409,
        ErrorCode.EXPLAIN_REPORT_NOT_SUPPORTED: 409,
        ErrorCode.EXPLAIN_DISABLED: 503,
        ErrorCode.EXPLAIN_BUDGET_REACHED: 503,
        ErrorCode.EXPLAIN_HOURLY_BUDGET_REACHED: 503,
        ErrorCode.EXPLAIN_RATE_LIMITED: 429,
        ErrorCode.EXPLAIN_PROVIDER_UNAVAILABLE: 503,
        ErrorCode.API_REQUEST_MALFORMED: 400,
        ErrorCode.API_PAYLOAD_TOO_LARGE: 413,
        ErrorCode.API_ORIGIN_NOT_ALLOWED: 403,
        ErrorCode.API_HTTPS_REQUIRED: 403,
        ErrorCode.API_NOT_FOUND: 404,
        ErrorCode.API_METHOD_NOT_ALLOWED: 405,
        ErrorCode.API_INTERNAL_ERROR: 500,
        ErrorCode.API_SERVICE_UNAVAILABLE: 503,
    }
)

_MESSAGES: Final[Mapping[ErrorCode, str]] = MappingProxyType(
    {
        ErrorCode.CAL_TIMEZONE_MISSING: "A time zone is required.",
        ErrorCode.CAL_TIMEZONE_INVALID: "The time zone is not a known IANA time zone.",
        ErrorCode.CAL_INVALID_DATETIME: "The date or time is not valid.",
        ErrorCode.CAL_YEAR_OUT_OF_RANGE: "The year is outside the supported range.",
        ErrorCode.CAL_NONEXISTENT_LOCAL_TIME: (
            "The local time does not exist in the time zone."
        ),
        ErrorCode.CAL_AMBIGUOUS_LOCAL_TIME: (
            "The local time occurs twice in the time zone; specify the occurrence."
        ),
        ErrorCode.CAL_INVALID_LUNAR_DATE: "The lunar date is not valid.",
        ErrorCode.CAL_UNKNOWN_RULE_SETTING: "A rule setting is not recognised.",
        ErrorCode.CAL_LONGITUDE_REQUIRED: "Longitude is required for true solar time.",
        ErrorCode.CAL_LONGITUDE_INVALID: (
            "The longitude must be a finite number in [-180, 180]."
        ),
        ErrorCode.CAL_ZI_HOUR_UNSPECIFIED: (
            "The Zi hour must state before or after midnight."
        ),
        ErrorCode.CAL_INSUFFICIENT_INPUT: (
            "The input is insufficient for a calendar result."
        ),
        ErrorCode.CAL_RATE_LIMITED: "Rate limit exceeded.",
        ErrorCode.BAZI_GENDER_REQUIRED: "Gender is required.",
        ErrorCode.BAZI_GENDER_INVALID: "Gender is invalid.",
        ErrorCode.BAZI_UNKNOWN_RULE_SETTING: "Unknown BaZi rule setting.",
        ErrorCode.BAZI_RATE_LIMITED: "Rate limit exceeded.",
        ErrorCode.EXPLAIN_INVALID_QUESTION: (
            "The question or its history is not usable."
        ),
        ErrorCode.EXPLAIN_PERSONAL_DATA: "The text contains personal data.",
        ErrorCode.EXPLAIN_CONSENT_REQUIRED: "Consent to the current terms is required.",
        ErrorCode.EXPLAIN_REPORT_NOT_SUPPORTED: "Two candidate charts have no report.",
        ErrorCode.EXPLAIN_DISABLED: "The AI explanation is not available.",
        ErrorCode.EXPLAIN_BUDGET_REACHED: "The monthly budget is used up.",
        ErrorCode.EXPLAIN_HOURLY_BUDGET_REACHED: "The hourly budget is used up.",
        ErrorCode.EXPLAIN_RATE_LIMITED: "Rate limit exceeded.",
        ErrorCode.EXPLAIN_PROVIDER_UNAVAILABLE: "The AI provider did not answer.",
        ErrorCode.API_REQUEST_MALFORMED: "The request is malformed.",
        ErrorCode.API_PAYLOAD_TOO_LARGE: "The request body is too large.",
        ErrorCode.API_ORIGIN_NOT_ALLOWED: "The request origin is not allowed.",
        ErrorCode.API_HTTPS_REQUIRED: "HTTPS is required.",
        ErrorCode.API_NOT_FOUND: "The requested resource was not found.",
        ErrorCode.API_METHOD_NOT_ALLOWED: "The method is not allowed here.",
        ErrorCode.API_INTERNAL_ERROR: "An internal error occurred.",
        ErrorCode.API_SERVICE_UNAVAILABLE: "The service is not ready.",
    }
)

# Framework-raised HTTP exceptions → contract codes; any other status becomes a 500.
_CODE_BY_STATUS: Final[Mapping[int, ErrorCode]] = MappingProxyType(
    {
        400: ErrorCode.API_REQUEST_MALFORMED,
        404: ErrorCode.API_NOT_FOUND,
        405: ErrorCode.API_METHOD_NOT_ALLOWED,
        413: ErrorCode.API_PAYLOAD_TOO_LARGE,
        503: ErrorCode.API_SERVICE_UNAVAILABLE,
    }
)


class Occurrence(StrEnum):
    """Which of two repeated local times (response-only, contract `Occurrence`)."""

    FIRST = "first"
    SECOND = "second"


class UtcOffset(RootModel[str]):
    """`±HH:MM[:SS]` (contract `UtcOffset`)."""

    root: str = Field(pattern=r"^[+-]\d{2}:\d{2}(:\d{2})?$")


class AmbiguousTimeCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    occurrence: Occurrence
    utc_offset: UtcOffset
    is_dst: bool


class ErrorDetails(BaseModel):
    """Whitelisted error details only (FR-032); serialised with `exclude_none`."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    candidates: list[AmbiguousTimeCandidate] | None = None
    offset_before: UtcOffset | None = None
    offset_after: UtcOffset | None = None
    gap_minutes: int | None = None
    field: str | None = None
    allowed_values: list[str] | None = None
    fields: list[str] | None = None
    categories: list[str] | None = None


class ErrorBody(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    code: ErrorCode
    message: str
    details: ErrorDetails
    request_id: str


class ErrorResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    error: ErrorBody


class ApiError(Exception):
    """Raise from an endpoint to answer with a contract error response."""

    def __init__(
        self,
        code: ErrorCode,
        *,
        details: ErrorDetails | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(code.value)
        self.code = code
        self.details = details
        self.headers = dict(headers) if headers else None


def http_status_for(code: ErrorCode) -> int:
    return _STATUS[code]


def message_for(code: ErrorCode) -> str:
    return _MESSAGES[code]


def ensure_request_id(scope: MutableMapping[str, Any]) -> str:
    """Return the request id stored in the scope, creating a random one if absent.

    The id is a public correlation id (sent in `X-Request-Id` and every error body),
    not a credential: 32 lowercase hex characters from a random UUID4.
    """
    existing = scope.get(REQUEST_ID_SCOPE_KEY)
    if isinstance(existing, str) and existing:
        return existing
    request_id = uuid.uuid4().hex
    scope[REQUEST_ID_SCOPE_KEY] = request_id
    return request_id


def error_response(
    scope: MutableMapping[str, Any],
    code: ErrorCode,
    *,
    details: ErrorDetails | None = None,
    headers: Mapping[str, str] | None = None,
) -> Response:
    """Build the contract error response; record `code` in the scope for logging."""
    scope[ERROR_CODE_SCOPE_KEY] = code.value
    body = ErrorResponse(
        error=ErrorBody(
            code=code,
            message=message_for(code),
            details=details if details is not None else ErrorDetails(),
            request_id=ensure_request_id(scope),
        )
    )
    return Response(
        content=body.model_dump_json(exclude_none=True),
        status_code=http_status_for(code),
        headers=dict(headers) if headers else None,
        media_type="application/json",
    )


async def send_error(
    scope: MutableMapping[str, Any],
    receive: Receive,
    send: Send,
    code: ErrorCode,
    *,
    headers: Mapping[str, str] | None = None,
) -> None:
    """Answer directly from ASGI middleware with a contract error response."""
    response = error_response(scope, code, headers=headers)
    await response(scope, receive, send)


def log_unhandled_exception(exc: BaseException, *, request_id: str) -> None:
    """Log only the exception type and request id: `str(exc)` may carry input values."""
    _logger.error(
        "unhandled_exception",
        extra={
            "exc_type": type(exc).__name__,
            "request_id": request_id,
            "error_code": ErrorCode.API_INTERNAL_ERROR.value,
        },
    )


def collect_contract_names(openapi: Mapping[str, Any]) -> frozenset[str]:
    """Names a validation path segment may show: property names, parameter names,
    discriminator values and `const` strings declared by the OpenAPI document."""
    names: set[str] = set()
    pending: list[object] = [openapi]
    while pending:
        node = pending.pop()
        if isinstance(node, list):
            pending.extend(cast("list[object]", node))
            continue
        if not isinstance(node, dict):
            continue
        mapping = cast("dict[str, object]", node)
        properties = mapping.get("properties")
        if isinstance(properties, dict):
            names.update(str(key) for key in cast("dict[object, object]", properties))
        discriminator = mapping.get("discriminator")
        if isinstance(discriminator, dict):
            tags = cast("dict[str, object]", discriminator).get("mapping")
            if isinstance(tags, dict):
                names.update(str(key) for key in cast("dict[object, object]", tags))
        const = mapping.get("const")
        if isinstance(const, str):
            names.add(const)
        name = mapping.get("name")
        if mapping.get("in") in _PARAMETER_LOCATIONS and isinstance(name, str):
            names.add(name)
        pending.extend(mapping.values())
    return frozenset(names)


def sanitize_error_locations(errors: Sequence[Any], known: frozenset[str]) -> list[str]:
    """Render validation error locations as dotted paths of whitelisted segments."""
    paths: list[str] = []
    for error in errors:
        loc: tuple[object, ...] = ()
        error_type: object = None
        if isinstance(error, Mapping):
            entry = cast("Mapping[str, object]", error)
            raw_loc = entry.get("loc")
            if isinstance(raw_loc, (tuple, list)):
                loc = tuple(cast("Sequence[object]", raw_loc))
            error_type = entry.get("type")
        if error_type == "json_invalid":
            loc = loc[:1]  # the second item is a character offset, not a field
        segments = [_safe_segment(segment, known) for segment in loc]
        path = ".".join(segments) if segments else UNKNOWN_SEGMENT
        if path not in paths:
            paths.append(path)
    return paths


def _safe_segment(segment: object, known: frozenset[str]) -> str:
    if isinstance(segment, int) and not isinstance(segment, bool):
        return str(segment)
    if isinstance(segment, str) and (segment in known or segment in _LOCATION_ROOTS):
        return segment
    return UNKNOWN_SEGMENT


def install_exception_handlers(app: FastAPI) -> None:
    """Register the contract error handlers on `app` (replacing FastAPI's defaults)."""
    cache: dict[str, tuple[object, frozenset[str]]] = {}

    def known_names() -> frozenset[str]:
        try:
            schema = app.openapi()
        except Exception:  # an unbuildable schema must not turn a 400 into a 500
            return frozenset()
        cached = cache.get("names")
        if cached is not None and cached[0] is schema:
            return cached[1]
        names = collect_contract_names(schema)
        cache["names"] = (schema, names)
        return names

    async def handle(request: Request, exc: Exception) -> Response:
        scope = request.scope
        if isinstance(exc, ApiError):
            return error_response(
                scope, exc.code, details=exc.details, headers=exc.headers
            )
        if isinstance(exc, RequestValidationError):
            fields = sanitize_error_locations(exc.errors(), known_names())
            return error_response(
                scope,
                ErrorCode.API_REQUEST_MALFORMED,
                details=ErrorDetails(fields=fields),
            )
        if isinstance(exc, StarletteHTTPException):
            code = _CODE_BY_STATUS.get(exc.status_code, ErrorCode.API_INTERNAL_ERROR)
            allow = (exc.headers or {}).get("Allow")
            if code is ErrorCode.API_METHOD_NOT_ALLOWED and allow is not None:
                return error_response(scope, code, headers={"Allow": allow})
            return error_response(scope, code)
        log_unhandled_exception(exc, request_id=ensure_request_id(scope))
        return error_response(scope, ErrorCode.API_INTERNAL_ERROR)

    app.add_exception_handler(ApiError, handle)
    app.add_exception_handler(StarletteHTTPException, handle)
    app.add_exception_handler(RequestValidationError, handle)
    # Last resort, served by Starlette's outermost ServerErrorMiddleware. Inside the
    # middleware onion, `SecurityHeadersMiddleware` already turns crashes into this same
    # 500 so the response still carries the security headers and the request id.
    app.add_exception_handler(Exception, handle)
