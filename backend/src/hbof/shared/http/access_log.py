"""Whitelisted access log and `X-Request-Id` (tasks T079; FR-032, SC-008; R-09).

Outermost layer. For every HTTP request it creates a random request id (stored in the
scope for error bodies, returned as `X-Request-Id`; a client-sent id is ignored) and
writes one `http_request` record with only: `request_id`, `method` (known methods only,
otherwise `"<other>"`), `route` (the matched route *template*; an unmatched request is
always `"<unmatched>"`, never the raw path), `status`, `duration_ms` and `error_code`.
Path parameters, query string, headers and body are never logged. Pure ASGI.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from typing import Final

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from hbof.shared.errors import (
    ERROR_CODE_SCOPE_KEY,
    REQUEST_ID_SCOPE_KEY,
    ErrorCode,
    ensure_request_id,
)

ACCESS_LOGGER_NAME: Final = "hbof.access"
UNMATCHED_ROUTE: Final = "<unmatched>"
OTHER_METHOD: Final = "<other>"
_KNOWN_METHODS: Final = frozenset(
    {"GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "TRACE", "CONNECT"}
)


def _route_template(scope: Scope) -> str:
    route = scope.get("route")
    template = getattr(route, "path", None) if route is not None else None
    return template if isinstance(template, str) else UNMATCHED_ROUTE


class AccessLogMiddleware:
    """Assign a request id and log one whitelisted record per HTTP request."""

    def __init__(
        self,
        app: ASGIApp,
        *,
        clock: Callable[[], float] = time.perf_counter,
        logger: logging.Logger | None = None,
    ) -> None:
        self.app = app
        self._clock = clock
        self._logger = (
            logger if logger is not None else logging.getLogger(ACCESS_LOGGER_NAME)
        )

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        scope.pop(REQUEST_ID_SCOPE_KEY, None)
        scope.pop(ERROR_CODE_SCOPE_KEY, None)
        request_id = ensure_request_id(scope)
        started_at = self._clock()
        status: int | None = None

        async def send_with_request_id(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = int(message["status"])
                message.setdefault("headers", [])
                MutableHeaders(scope=message)["X-Request-Id"] = request_id
            await send(message)

        try:
            await self.app(scope, receive, send_with_request_id)
        except Exception:
            if status is None:
                status = 500
                scope.setdefault(
                    ERROR_CODE_SCOPE_KEY, ErrorCode.API_INTERNAL_ERROR.value
                )
            raise
        finally:
            self._log(scope, request_id, status, started_at)

    def _log(
        self, scope: Scope, request_id: str, status: int | None, started_at: float
    ) -> None:
        method = scope.get("method")
        error_code = scope.get(ERROR_CODE_SCOPE_KEY)
        self._logger.info(
            "http_request",
            extra={
                "request_id": request_id,
                "method": method if method in _KNOWN_METHODS else OTHER_METHOD,
                "route": _route_template(scope),
                "status": status,
                "duration_ms": round((self._clock() - started_at) * 1000.0, 3),
                "error_code": error_code if isinstance(error_code, str) else None,
            },
        )
