"""Helpers shared by the `hbof.shared` unit tests (tasks T060–T068, T063a).

Only synthetic canary values are used (constitution VII): none is real user data.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Iterable, MutableMapping
from dataclasses import dataclass, field
from typing import Any

# Synthetic canary strings: if any of them shows up in a response or a log line, input
# was echoed (FR-032, SC-008).
CANARY_DATETIME = "1987-06-05T04:32"
CANARY_LONGITUDE = "123.4567"
CANARY_TIMEZONE = "Asia/Kolkata"
CANARY_KEY = "canary_field_9f3a"

type Scope = MutableMapping[str, Any]
type Message = MutableMapping[str, Any]
type ASGIApp = Callable[
    [Scope, Callable[[], Awaitable[Message]], Callable[[Message], Awaitable[None]]],
    Awaitable[None],
]


@dataclass
class AsgiResult:
    status: int | None = None
    headers: list[tuple[bytes, bytes]] = field(
        default_factory=list[tuple[bytes, bytes]]
    )
    body: bytes = b""
    receive_calls: int = 0

    def header(self, name: str) -> str | None:
        wanted = name.lower().encode("latin-1")
        for key, value in self.headers:
            if key.lower() == wanted:
                return value.decode("latin-1")
        return None


def http_scope(
    *,
    method: str = "POST",
    path: str = "/",
    headers: Iterable[tuple[str, str]] = (),
    client: tuple[str, int] | None = ("192.0.2.10", 50000),
    scheme: str = "http",
) -> Scope:
    return {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method,
        "scheme": scheme,
        "path": path,
        "raw_path": path.encode("latin-1"),
        "query_string": b"",
        "root_path": "",
        "headers": [
            (key.lower().encode("latin-1"), value.encode("latin-1"))
            for key, value in headers
        ],
        "client": client,
        "server": ("testserver", 80),
    }


def run_asgi(
    app: ASGIApp,
    scope: Scope,
    body_chunks: Iterable[bytes] = (b"",),
) -> AsgiResult:
    """Drive a raw ASGI app with explicit body chunks (allows no Content-Length)."""
    chunks = list(body_chunks)
    result = AsgiResult()

    async def receive() -> Message:
        index = result.receive_calls
        result.receive_calls += 1
        if index < len(chunks):
            return {
                "type": "http.request",
                "body": chunks[index],
                "more_body": index < len(chunks) - 1,
            }
        return {"type": "http.disconnect"}

    async def send(message: Message) -> None:
        if message["type"] == "http.response.start":
            result.status = message["status"]
            result.headers = list(message.get("headers", []))
        elif message["type"] == "http.response.body":
            result.body += message.get("body", b"")

    asyncio.run(app(scope, receive, send))
    return result


class SpyApp:
    """Minimal inner ASGI app: records calls, scopes and bodies; answers 200 JSON."""

    def __init__(self, status: int = 200) -> None:
        self.calls = 0
        self.status = status
        self.seen_scopes: list[Scope] = []
        self.seen_bodies: list[bytes] = []

    async def __call__(
        self,
        scope: Scope,
        receive: Callable[[], Awaitable[Message]],
        send: Callable[[Message], Awaitable[None]],
    ) -> None:
        self.calls += 1
        self.seen_scopes.append(scope)
        body = b""
        while True:
            message = await receive()
            if message["type"] != "http.request":
                break
            body += message.get("body", b"")
            if not message.get("more_body", False):
                break
        self.seen_bodies.append(body)
        payload = b'{"ok":true}'
        await send(
            {
                "type": "http.response.start",
                "status": self.status,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(payload)).encode("ascii")),
                ],
            }
        )
        await send({"type": "http.response.body", "body": payload})
