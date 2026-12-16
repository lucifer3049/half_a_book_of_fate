"""Network isolation for the whole test suite (tasks T017; research R-05).

The autouse fixture in `tests/conftest.py` MUST make every outbound `socket.connect`,
`socket.connect_ex` and `socket.create_connection` raise `NetworkAccessBlockedError`.
The only exemption is the loopback pair that the standard library's own
`socket.socketpair()` builds (on Windows it is emulated with `connect`); asyncio event
loops, and therefore Starlette's TestClient, depend on it.
"""

from __future__ import annotations

import asyncio
import socket
import urllib.request

import pytest


def test_socket_connect_is_blocked(network_blocked_error: type[Exception]) -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        with pytest.raises(network_blocked_error):
            sock.connect(("127.0.0.1", 9))


def test_socket_connect_ex_is_blocked(network_blocked_error: type[Exception]) -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        with pytest.raises(network_blocked_error):
            sock.connect_ex(("127.0.0.1", 9))


def test_ipv6_connect_is_blocked(network_blocked_error: type[Exception]) -> None:
    if not socket.has_ipv6:
        pytest.fail("IPv6 sockets unavailable; cannot exercise the IPv6 path")
    with socket.socket(socket.AF_INET6, socket.SOCK_STREAM) as sock:
        with pytest.raises(network_blocked_error):
            sock.connect(("::1", 9))


def test_create_connection_is_blocked_before_dns(
    network_blocked_error: type[Exception],
) -> None:
    with pytest.raises(network_blocked_error):
        socket.create_connection(("ephemeris.example.invalid", 443), timeout=1)


def test_urlopen_is_blocked(network_blocked_error: type[Exception]) -> None:
    with pytest.raises(network_blocked_error):
        urllib.request.urlopen(
            "https://ephemeris.example.invalid/de440s.bsp", timeout=1
        )


def test_blocked_error_is_not_an_oserror(
    network_blocked_error: type[Exception],
) -> None:
    # Code under test that retries on OSError must not be able to swallow the guard.
    assert not issubclass(network_blocked_error, OSError)


def test_stdlib_socketpair_and_event_loop_still_work() -> None:
    left, right = socket.socketpair()
    with left, right:
        left.sendall(b"ping")
        assert right.recv(4) == b"ping"
    loop = asyncio.new_event_loop()
    try:
        assert loop.run_until_complete(asyncio.sleep(0, result="ok")) == "ok"
    finally:
        loop.close()
