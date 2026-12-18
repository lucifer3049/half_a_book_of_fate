"""Request body size limits (tasks T077; FR-035; SPEC-013, plan R3-13; research R-09).

A default limit applies everywhere except under configured path prefixes, where the
longest matching prefix wins (`/api/v1/calendar/` is locked at 4 KiB by the app factory;
other modules such as Yuan Chen Gong narratives can use a larger default).

The body is read and counted *before* the inner app runs, so oversized requests — with a
declared `Content-Length` or chunked without one, or with an understated length — get
413 `API_PAYLOAD_TOO_LARGE` and never reach a handler or a parser that might wrap the
failure into some other error. A declared `Content-Length` above the limit is rejected
without reading anything. Accepted bodies are replayed to the inner app as one message.
Pure ASGI; bodies are bounded by the limit, so buffering them is cheap.
"""

from __future__ import annotations

from collections.abc import Iterable

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from hbof.shared.errors import ErrorCode, send_error

_CONTENT_LENGTH = b"content-length"


class BodyLimitMiddleware:
    """413 for bodies above the limit of the longest matching path prefix."""

    def __init__(
        self,
        app: ASGIApp,
        *,
        default_max_bytes: int,
        path_overrides: Iterable[tuple[str, int]] = (),
    ) -> None:
        if default_max_bytes <= 0:
            raise ValueError("default_max_bytes must be positive")
        overrides: list[tuple[str, int]] = []
        for prefix, limit in path_overrides:
            if not prefix.startswith("/") or limit <= 0:
                raise ValueError(
                    "path overrides need a '/' prefix and a positive limit"
                )
            overrides.append((prefix, limit))
        # Longest prefix first, so the most specific override wins.
        overrides.sort(key=lambda item: len(item[0]), reverse=True)
        self.app = app
        self._default = default_max_bytes
        self._overrides = tuple(overrides)

    def limit_for(self, path: str) -> int:
        for prefix, limit in self._overrides:
            if path.startswith(prefix):
                return limit
        return self._default

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        limit = self.limit_for(scope["path"])
        declared = _declared_length(scope)
        if declared is not None and declared > limit:
            await send_error(scope, receive, send, ErrorCode.API_PAYLOAD_TOO_LARGE)
            return

        chunks: list[bytes] = []
        total = 0
        while True:
            message = await receive()
            if message["type"] != "http.request":
                return  # client disconnected before sending the whole body
            body: bytes = message.get("body", b"")
            total += len(body)
            if total > limit:
                await send_error(scope, receive, send, ErrorCode.API_PAYLOAD_TOO_LARGE)
                return
            chunks.append(body)
            if not message.get("more_body", False):
                break

        replayed = False

        async def replay() -> Message:
            nonlocal replayed
            if not replayed:
                replayed = True
                return {
                    "type": "http.request",
                    "body": b"".join(chunks),
                    "more_body": False,
                }
            return await receive()

        await self.app(scope, replay, send)


def _declared_length(scope: Scope) -> int | None:
    for name, value in scope.get("headers", []):
        if name == _CONTENT_LENGTH:
            text = value.decode("latin-1").strip()
            # Malformed header: left to the server; the streamed count still applies.
            return int(text) if text.isascii() and text.isdigit() else None
    return None
