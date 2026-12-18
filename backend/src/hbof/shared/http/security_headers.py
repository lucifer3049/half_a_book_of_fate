"""Security headers and tiered `Cache-Control` (tasks T078; SPEC-015, plan R3-15; R-09).

Every HTTP response gets `X-Content-Type-Options: nosniff`, `Referrer-Policy:
no-referrer` and `Content-Security-Policy: default-src 'none'; frame-ancestors 'none'`.

`Cache-Control` is always set here (overriding whatever an inner layer chose):
`public, max-age=86400` only for a 200 answer to `GET` on one of the public, PII-free
route templates (`/solar-terms/{year}`, `/lunar/years/{lunar_year}`); `no-store` for
everything else — POST, `/healthz` and every 4xx/5xx.

This layer also guarantees that a crash anywhere inside it still produces the contract
500 `API_INTERNAL_ERROR` *with* these headers: the exception is logged (type and request
id only) and not re-raised, so neither Starlette's outer error middleware nor the server
ever formats its message. Pure ASGI.
"""

from __future__ import annotations

from collections.abc import Collection
from typing import Final

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from hbof.shared.errors import (
    ErrorCode,
    ensure_request_id,
    log_unhandled_exception,
    send_error,
)

PUBLIC_CACHEABLE_ROUTES: Final[tuple[str, ...]] = (
    "/api/v1/calendar/solar-terms/{year}",
    "/api/v1/calendar/lunar/years/{lunar_year}",
)
PUBLIC_CACHE_CONTROL: Final = "public, max-age=86400"
NO_STORE: Final = "no-store"
SECURITY_HEADERS: Final[tuple[tuple[str, str], ...]] = (
    ("X-Content-Type-Options", "nosniff"),
    ("Referrer-Policy", "no-referrer"),
    ("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'"),
)


def _route_template(scope: Scope) -> str | None:
    route = scope.get("route")
    template = getattr(route, "path", None) if route is not None else None
    return template if isinstance(template, str) else None


class SecurityHeadersMiddleware:
    """Add security headers and the tiered `Cache-Control` to every response."""

    def __init__(
        self,
        app: ASGIApp,
        *,
        public_cacheable_routes: Collection[str] = PUBLIC_CACHEABLE_ROUTES,
    ) -> None:
        self.app = app
        self._public_routes = frozenset(public_cacheable_routes)

    def _cache_control(self, scope: Scope, status: int) -> str:
        if (
            status == 200
            and scope.get("method") == "GET"
            and _route_template(scope) in self._public_routes
        ):
            return PUBLIC_CACHE_CONTROL
        return NO_STORE

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        started = False

        async def send_with_headers(message: Message) -> None:
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
                message.setdefault("headers", [])
                headers = MutableHeaders(scope=message)
                for name, value in SECURITY_HEADERS:
                    headers[name] = value
                headers["Cache-Control"] = self._cache_control(
                    scope, int(message["status"])
                )
            await send(message)

        try:
            await self.app(scope, receive, send_with_headers)
        except Exception as exc:
            log_unhandled_exception(exc, request_id=ensure_request_id(scope))
            if not started:
                await send_error(
                    scope, receive, send_with_headers, ErrorCode.API_INTERNAL_ERROR
                )
