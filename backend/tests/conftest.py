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

Also defined here (tasks T082a, T084): the synthetic log-redaction canary
(`log_canary`) and the session-wide real `CalendarService` (`calendar_service`, built
from `HBOF_EPHEMERIS_PATH` or the default ephemeris cache under the same network block;
a missing file fails the run, it never skips).
"""

from __future__ import annotations

import os
import socket
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, Final, NoReturn

import pytest

if TYPE_CHECKING:
    from hbof.calendar import CalendarService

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


def _install_network_block(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(socket.socket, "connect", _guarded_connect)
    monkeypatch.setattr(socket.socket, "connect_ex", _guarded_connect_ex)
    monkeypatch.setattr(socket, "create_connection", _guarded_create_connection)
    monkeypatch.setattr(socket, "socketpair", _socketpair_with_loopback_allowed)


@pytest.fixture(autouse=True)
def _block_network(monkeypatch: pytest.MonkeyPatch) -> None:
    _install_network_block(monkeypatch)


@pytest.fixture(scope="session")
def network_blocked_error() -> type[Exception]:
    return NetworkAccessBlockedError


# --- Synthetic log-redaction canaries (tasks T082a; SC-008, FR-032) ------------------
#
# A synthetic birth moment that belongs to nobody (constitution VII): 1987-06-05 04:32,
# longitude 123.4567, `Asia/Kolkata`. If any of these strings — in any of the formatted
# forms below — shows up in a log line, stderr, a response body or a header, input was
# echoed.


@dataclass(frozen=True, slots=True)
class SyntheticCanary:
    date_time: str
    longitude: str
    timezone: str
    #: Every formatted form that must never appear in logs or responses.
    forms: tuple[str, ...]


LOG_CANARY: Final = SyntheticCanary(
    date_time="1987-06-05T04:32",
    longitude="123.4567",
    timezone="Asia/Kolkata",
    forms=(
        "1987-06-05T04:32",
        "1987-06-05 04:32",
        "1987-06-05",
        "1987/06/05",
        "19870605",
        "123.4567",
        "Asia/Kolkata",
        "Asia%2FKolkata",
        "Asia\\/Kolkata",
        "Kolkata",
    ),
)


@pytest.fixture(scope="session")
def log_canary() -> SyntheticCanary:
    return LOG_CANARY


# --- Session-wide real CalendarService (tasks T084; research R-05) --------------------

_BACKEND_DIR: Final = Path(__file__).resolve().parents[1]
DEFAULT_EPHEMERIS_PATH: Final = _BACKEND_DIR / ".cache" / "ephemeris" / "de440s.bsp"


def real_ephemeris_path() -> Path:
    """`HBOF_EPHEMERIS_PATH`, else the cache written by `scripts/fetch_ephemeris.py`.

    A missing file fails the run (never skips): the real-ephemeris tests are mandatory.
    """
    raw = os.environ.get("HBOF_EPHEMERIS_PATH")
    path = Path(raw) if raw else DEFAULT_EPHEMERIS_PATH
    if not path.is_file():
        pytest.fail(
            f"DE440s ephemeris not found at {path}. Run `uv run python "
            "scripts/fetch_ephemeris.py` (or set HBOF_EPHEMERIS_PATH) first.",
            pytrace=False,
        )
    return path


@pytest.fixture(scope="session")
def calendar_service() -> CalendarService:
    """The real service (DE440s + packaged tzdata and override table), built once.

    Session-scoped fixtures are set up before the function-scoped network block, so the
    same block is applied here explicitly while the service is built.
    """
    from hbof.calendar import build_calendar_service
    from hbof.calendar.astronomy.ephemeris import read_manifest

    path = real_ephemeris_path()
    with pytest.MonkeyPatch.context() as monkeypatch:
        _install_network_block(monkeypatch)
        return build_calendar_service(
            ephemeris_path=path, expected_sha256=read_manifest().sha256
        )
