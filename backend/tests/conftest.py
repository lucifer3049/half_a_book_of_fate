"""Suite-wide test configuration (tasks T018; research R-05).

Network isolation without extra dependencies (no pytest-socket): an autouse fixture
monkeypatches `socket.socket.connect`, `socket.socket.connect_ex` and
`socket.create_connection` so that any connection attempt raises
`NetworkAccessBlockedError` (deliberately not an `OSError`, so retry loops in code under
test cannot swallow it).

Single exemption: the loopback pair built by the standard library's own
`socket.socketpair()`. On Windows CPython emulates it with a loopback `connect`, and
every asyncio event loop (hence Starlette's TestClient) creates one. Only connects made
while that call is running on the same thread are let through.
"""

from __future__ import annotations

import socket
import threading
from typing import Any, NoReturn

import pytest

_ORIGINAL_CONNECT = socket.socket.connect
_ORIGINAL_SOCKETPAIR = socket.socketpair
_socketpair_in_progress = threading.local()


class NetworkAccessBlockedError(RuntimeError):
    """Raised when a test tries to open a network connection."""


def _refuse() -> NoReturn:
    raise NetworkAccessBlockedError("network access is disabled during tests")


def _guarded_connect(self: socket.socket, address: Any, /) -> None:
    if getattr(_socketpair_in_progress, "active", False):
        _ORIGINAL_CONNECT(self, address)
        return
    _refuse()


def _guarded_connect_ex(self: socket.socket, address: Any, /) -> int:
    _refuse()


def _guarded_create_connection(
    address: Any, *args: Any, **kwargs: Any
) -> socket.socket:
    _refuse()


def _socketpair_with_loopback_allowed(
    *args: Any, **kwargs: Any
) -> tuple[socket.socket, socket.socket]:
    _socketpair_in_progress.active = True
    try:
        return _ORIGINAL_SOCKETPAIR(*args, **kwargs)
    finally:
        _socketpair_in_progress.active = False


@pytest.fixture(autouse=True)
def _block_network(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(socket.socket, "connect", _guarded_connect)
    monkeypatch.setattr(socket.socket, "connect_ex", _guarded_connect_ex)
    monkeypatch.setattr(socket, "create_connection", _guarded_create_connection)
    monkeypatch.setattr(socket, "socketpair", _socketpair_with_loopback_allowed)


@pytest.fixture(scope="session")
def network_blocked_error() -> type[Exception]:
    return NetworkAccessBlockedError
