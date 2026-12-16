"""Origin guard (tasks T075; FR-035, SC-010; SPEC-004, plan R3-04; research R-09).

CORS only stops a browser from *reading* a response; the server would still process a
simple cross-origin request. This guard sits outside `CORSMiddleware` and answers any
request whose `Origin` header is not on the explicit allow list — including the
sandboxed-iframe `Origin: null` and preflight requests — with 403
`API_ORIGIN_NOT_ALLOWED` (JSON), so the handler is never called and Starlette's 400
plain-text preflight rejection never surfaces. Requests without `Origin` (non-browser
clients) pass. Matching is exact string equality; no wildcard is ever accepted.
Pure ASGI.
"""

from __future__ import annotations

from collections.abc import Iterable

from starlette.types import ASGIApp, Receive, Scope, Send

from hbof.shared.errors import ErrorCode, send_error

_ORIGIN = b"origin"


class OriginGuardMiddleware:
    """403 for any request carrying an `Origin` outside the allow list."""

    def __init__(self, app: ASGIApp, *, allowed_origins: Iterable[str]) -> None:
        allowed = frozenset(allowed_origins)
        for origin in allowed:
            if not origin or "*" in origin or origin == "null" or "://" not in origin:
                raise ValueError(
                    "allowed origins must be explicit origins (no wildcards)"
                )
        self.app = app
        self._allowed = allowed

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        origins = [value for name, value in scope.get("headers", []) if name == _ORIGIN]
        if not origins:
            await self.app(scope, receive, send)
            return
        if len(origins) != 1 or origins[0].decode("latin-1") not in self._allowed:
            await send_error(scope, receive, send, ErrorCode.API_ORIGIN_NOT_ALLOWED)
            return
        await self.app(scope, receive, send)
