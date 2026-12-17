"""Tests for `backend/scripts/fetch_ephemeris.py` (tasks T015; SPEC-011; research R-05).

Everything is offline: a synthetic payload stands in for DE440s, a temporary
manifest pins its size and SHA-256, and `urllib.request.urlopen` / `time.sleep` are
monkeypatched.
"""

from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import os
import stat
import sys
from collections.abc import Callable, Iterator
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

SCRIPT_PATH = Path(__file__).resolve().parents[3] / "scripts" / "fetch_ephemeris.py"
PRIMARY_URL = "https://primary.invalid/de440s.bsp"
MIRROR_URL = "https://mirror.invalid/de440s.bsp"
PAYLOAD = b"synthetic-ephemeris-bytes-" * 2048
TAMPERED = PAYLOAD[:-1] + b"!"


@pytest.fixture(scope="module")
def fetch() -> Iterator[ModuleType]:
    spec = importlib.util.spec_from_file_location("fetch_ephemeris", SCRIPT_PATH)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    yield module
    sys.modules.pop(spec.name, None)


@pytest.fixture
def manifest(tmp_path: Path) -> Path:
    path = tmp_path / "manifest.json"
    path.write_text(
        json.dumps(
            {
                "file": "de440s.bsp",
                "url": PRIMARY_URL,
                "bytes": len(PAYLOAD),
                "sha256": hashlib.sha256(PAYLOAD).hexdigest(),
            }
        ),
        encoding="utf-8",
    )
    return path


@pytest.fixture
def dest(tmp_path: Path) -> Path:
    return tmp_path / "cache" / "ephemeris" / "de440s.bsp"


@pytest.fixture
def sleeps(fetch: ModuleType, monkeypatch: pytest.MonkeyPatch) -> list[float]:
    recorded: list[float] = []
    monkeypatch.setattr(fetch.time, "sleep", recorded.append)
    monkeypatch.delenv("HBOF_EPHEMERIS_MIRROR_URL", raising=False)
    return recorded


class _FailingStream(io.BytesIO):
    """Delivers some bytes, then fails mid-transfer (simulates a dropped connection)."""

    def read(self, size: int | None = -1) -> bytes:
        if self.tell() > 0:
            raise ConnectionResetError("synthetic mid-transfer failure")
        return super().read(min(size or 1024, 1024))


Behaviour = bytes | BaseException | type[_FailingStream]


def install_urlopen(
    fetch: ModuleType, monkeypatch: pytest.MonkeyPatch, plan: dict[str, list[Behaviour]]
) -> list[tuple[str, Any]]:
    """Fake `urlopen`: per URL, consume one planned behaviour per call."""
    calls: list[tuple[str, Any]] = []

    def fake_urlopen(request: Any, *args: Any, **kwargs: Any) -> io.BytesIO:
        url = request if isinstance(request, str) else request.full_url
        timeout = kwargs.get("timeout", args[1] if len(args) > 1 else None)
        calls.append((url, timeout))
        behaviour = plan[url].pop(0)
        if isinstance(behaviour, BaseException):
            raise behaviour
        if behaviour is _FailingStream:
            return _FailingStream(PAYLOAD)
        assert isinstance(behaviour, bytes)
        return io.BytesIO(behaviour)

    monkeypatch.setattr(fetch.urllib.request, "urlopen", fake_urlopen)
    return calls


def leftovers(directory: Path) -> list[Path]:
    if not directory.exists():
        return []
    return sorted(p for p in directory.iterdir() if p.name != "manifest.json")


def run(fetch: ModuleType, *argv: str | Path) -> int:
    main: Callable[[list[str]], int] = fetch.main
    return main([str(a) for a in argv])


# --- checksum handling ----------------------------------------------------------------


def test_matching_checksum_keeps_file(
    fetch: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    manifest: Path,
    dest: Path,
    sleeps: list[float],
    capsys: pytest.CaptureFixture[str],
) -> None:
    calls = install_urlopen(fetch, monkeypatch, {PRIMARY_URL: [PAYLOAD]})
    assert run(fetch, "--manifest", manifest, "--dest", dest) == 0
    assert dest.read_bytes() == PAYLOAD
    assert leftovers(dest.parent) == [dest]
    assert calls == [(PRIMARY_URL, 30)]
    assert sleeps == []
    assert "sha256 OK" in capsys.readouterr().out


def test_mismatching_checksum_deletes_file_and_fails(
    fetch: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    manifest: Path,
    dest: Path,
    sleeps: list[float],
) -> None:
    install_urlopen(fetch, monkeypatch, {PRIMARY_URL: [TAMPERED]})
    assert run(fetch, "--manifest", manifest, "--dest", dest) != 0
    assert not dest.exists()
    assert leftovers(dest.parent) == []


def test_wrong_size_is_rejected(
    fetch: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    manifest: Path,
    dest: Path,
    sleeps: list[float],
) -> None:
    install_urlopen(fetch, monkeypatch, {PRIMARY_URL: [PAYLOAD + b"extra"]})
    assert run(fetch, "--manifest", manifest, "--dest", dest) != 0
    assert leftovers(dest.parent) == []


def test_existing_valid_file_is_reused_without_network(
    fetch: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    manifest: Path,
    dest: Path,
    sleeps: list[float],
) -> None:
    dest.parent.mkdir(parents=True)
    dest.write_bytes(PAYLOAD)
    calls = install_urlopen(fetch, monkeypatch, {})
    assert run(fetch, "--manifest", manifest, "--dest", dest) == 0
    assert calls == []
    assert dest.read_bytes() == PAYLOAD


def test_existing_corrupt_file_is_replaced(
    fetch: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    manifest: Path,
    dest: Path,
    sleeps: list[float],
) -> None:
    dest.parent.mkdir(parents=True)
    dest.write_bytes(TAMPERED)
    install_urlopen(fetch, monkeypatch, {PRIMARY_URL: [PAYLOAD]})
    assert run(fetch, "--manifest", manifest, "--dest", dest) == 0
    assert dest.read_bytes() == PAYLOAD


@pytest.mark.skipif(
    os.name != "posix",
    reason="POSIX permission bits; on Windows chmod only toggles the read-only flag",
)
def test_stored_file_is_read_only_for_everyone(
    fetch: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    manifest: Path,
    dest: Path,
    sleeps: list[float],
) -> None:
    """The image runs as uid 10001; a root-owned 0600 file was unreadable (T164)."""
    install_urlopen(fetch, monkeypatch, {PRIMARY_URL: [PAYLOAD]})
    assert run(fetch, "--manifest", manifest, "--dest", dest) == 0
    mode = stat.S_IMODE(dest.stat().st_mode)
    read_all = stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH
    write_any = stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH
    assert mode & read_all == read_all, oct(mode)
    assert mode & write_any == 0, oct(mode)


# --- timeout and exponential-backoff retry --------------------------------------------


def test_transient_failures_then_success(
    fetch: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    manifest: Path,
    dest: Path,
    sleeps: list[float],
) -> None:
    calls = install_urlopen(
        fetch,
        monkeypatch,
        {PRIMARY_URL: [TimeoutError("synthetic timeout"), _FailingStream, PAYLOAD]},
    )
    assert run(fetch, "--manifest", manifest, "--dest", dest) == 0
    assert dest.read_bytes() == PAYLOAD
    assert [timeout for _, timeout in calls] == [30, 30, 30]
    assert sleeps == [1.0, 2.0]
    assert leftovers(dest.parent) == [dest]


def test_three_consecutive_failures_fail_without_leftovers(
    fetch: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    manifest: Path,
    dest: Path,
    sleeps: list[float],
) -> None:
    calls = install_urlopen(
        fetch,
        monkeypatch,
        {PRIMARY_URL: [OSError("down"), _FailingStream, TimeoutError("slow")]},
    )
    assert run(fetch, "--manifest", manifest, "--dest", dest) != 0
    assert len(calls) == 3
    assert sleeps == [1.0, 2.0]
    assert leftovers(dest.parent) == []


# --- --local-file ---------------------------------------------------------------------


def test_local_file_with_matching_checksum(
    fetch: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    manifest: Path,
    dest: Path,
    tmp_path: Path,
    sleeps: list[float],
) -> None:
    source = tmp_path / "offline-copy.bsp"
    source.write_bytes(PAYLOAD)
    calls = install_urlopen(fetch, monkeypatch, {})
    assert (
        run(fetch, "--manifest", manifest, "--dest", dest, "--local-file", source) == 0
    )
    assert dest.read_bytes() == PAYLOAD
    assert source.read_bytes() == PAYLOAD
    assert calls == []


def test_local_file_with_mismatching_checksum(
    fetch: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    manifest: Path,
    dest: Path,
    tmp_path: Path,
    sleeps: list[float],
) -> None:
    source = tmp_path / "offline-copy.bsp"
    source.write_bytes(TAMPERED)
    calls = install_urlopen(fetch, monkeypatch, {})
    assert (
        run(fetch, "--manifest", manifest, "--dest", dest, "--local-file", source) != 0
    )
    assert not dest.exists()
    assert leftovers(dest.parent) == []
    assert calls == []


# --- optional mirror URL --------------------------------------------------------------


def test_mirror_flag_used_when_primary_fails(
    fetch: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    manifest: Path,
    dest: Path,
    sleeps: list[float],
) -> None:
    calls = install_urlopen(
        fetch,
        monkeypatch,
        {
            PRIMARY_URL: [OSError("a"), OSError("b"), OSError("c")],
            MIRROR_URL: [PAYLOAD],
        },
    )
    assert (
        run(fetch, "--manifest", manifest, "--dest", dest, "--mirror-url", MIRROR_URL)
        == 0
    )
    assert dest.read_bytes() == PAYLOAD
    assert [url for url, _ in calls] == [PRIMARY_URL] * 3 + [MIRROR_URL]


def test_mirror_env_var_used_when_primary_fails(
    fetch: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    manifest: Path,
    dest: Path,
    sleeps: list[float],
) -> None:
    monkeypatch.setenv("HBOF_EPHEMERIS_MIRROR_URL", MIRROR_URL)
    calls = install_urlopen(
        fetch,
        monkeypatch,
        {
            PRIMARY_URL: [OSError("a"), OSError("b"), OSError("c")],
            MIRROR_URL: [PAYLOAD],
        },
    )
    assert run(fetch, "--manifest", manifest, "--dest", dest) == 0
    assert dest.read_bytes() == PAYLOAD
    assert calls[-1] == (MIRROR_URL, 30)


def test_mirror_content_is_still_checksum_verified(
    fetch: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    manifest: Path,
    dest: Path,
    sleeps: list[float],
) -> None:
    install_urlopen(
        fetch,
        monkeypatch,
        {
            PRIMARY_URL: [OSError("a"), OSError("b"), OSError("c")],
            MIRROR_URL: [TAMPERED],
        },
    )
    assert (
        run(fetch, "--manifest", manifest, "--dest", dest, "--mirror-url", MIRROR_URL)
        != 0
    )
    assert not dest.exists()
    assert leftovers(dest.parent) == []


@pytest.mark.parametrize(
    "bad_url", ["http://mirror.invalid/de440s.bsp", "file:///etc/passwd"]
)
def test_non_https_mirror_is_refused(
    fetch: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    manifest: Path,
    dest: Path,
    sleeps: list[float],
    bad_url: str,
) -> None:
    calls = install_urlopen(fetch, monkeypatch, {})
    assert (
        run(fetch, "--manifest", manifest, "--dest", dest, "--mirror-url", bad_url) != 0
    )
    assert calls == []
    assert leftovers(dest.parent) == []
