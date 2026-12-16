"""HTTPS guard and HSTS (tasks T076; FR-035; SPEC-004, plan R3-04; research R-09).

TLS terminates at the edge proxy. In production (`enabled=True`) any request whose
scheme — `scope["scheme"]`, as already resolved by `TrustedProxyMiddleware` — is not
`https` gets 403 `API_HTTPS_REQUIRED`; this module never reads `X-Forwarded-Proto`.
`/healthz` is exempt (owner approved 2026-12-16): the in-container `HEALTHCHECK` (T161)
probes it over plain HTTP, and it carries no personal data (status + rule version only).
Every production response, exempt paths included, carries `Strict-Transport-Security`.
In development and test (`enabled=False`) the guard is a no-op. Pure ASGI.
"""

from __future__ import annotations

from collections.abc import Collection

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from hbof.shared.errors import ErrorCode, send_error

HSTS_HEADER_VALUE = "max-age=31536000; includeSubDomains"


class HttpsGuardMiddleware:
    """Reject non-HTTPS requests and add HSTS when enabled (production)."""

    def __init__(
        self,
        app: ASGIApp,
        *,
        enabled: bool,
        exempt_paths: Collection[str] = ("/healthz",),
    ) -> None:
        self.app = app
        self._enabled = enabled
        self._exempt_paths = frozenset(exempt_paths)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if not self._enabled or scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_hsts(message: Message) -> None:
            if message["type"] == "http.response.start":
                message.setdefault("headers", [])
                MutableHeaders(scope=message)["Strict-Transport-Security"] = (
                    HSTS_HEADER_VALUE
                )
            await send(message)

        if scope.get("scheme") != "https" and scope["path"] not in self._exempt_paths:
            await send_error(
                scope, receive, send_with_hsts, ErrorCode.API_HTTPS_REQUIRED
            )
            return
        await self.app(scope, receive, send_with_hsts)
