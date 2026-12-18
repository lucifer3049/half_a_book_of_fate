"""Shared fixtures for the astronomy adapter tests (tasks T032–T034).

The real DE440s file is never downloaded by tests (the suite blocks the network). It is
read from `HBOF_EPHEMERIS_PATH`, or from the default cache location written by
`scripts/fetch_ephemeris.py` when the variable is unset. A missing file fails the test
run with a clear message instead of skipping (research R-05).
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from hbof.calendar.astronomy.ephemeris import (
    EPHEMERIS_PATH_ENV,
    Ephemeris,
    load_ephemeris_from_env,
)

BACKEND_DIR = Path(__file__).resolve().parents[4]
DEFAULT_EPHEMERIS_PATH = BACKEND_DIR / ".cache" / "ephemeris" / "de440s.bsp"
MANIFEST_PATH = (
    BACKEND_DIR / "src" / "hbof" / "calendar" / "astronomy" / "ephemeris_manifest.json"
)


@pytest.fixture(scope="session")
def manifest_json() -> dict[str, object]:
    """The manifest as plain JSON, read independently of the code under test."""
    data: dict[str, object] = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    return data


@pytest.fixture(scope="session")
def ephemeris_path() -> Path:
    raw = os.environ.get(EPHEMERIS_PATH_ENV)
    path = Path(raw) if raw else DEFAULT_EPHEMERIS_PATH
    if not path.is_file():
        pytest.fail(
            f"DE440s ephemeris not found at {path}. Run `uv run python "
            "scripts/fetch_ephemeris.py` (or set HBOF_EPHEMERIS_PATH) first.",
            pytrace=False,
        )
    return path


@pytest.fixture
def ephemeris_env(monkeypatch: pytest.MonkeyPatch, ephemeris_path: Path) -> Path:
    """Point `HBOF_EPHEMERIS_PATH` at the cached real file for one test."""
    monkeypatch.setenv(EPHEMERIS_PATH_ENV, str(ephemeris_path))
    return ephemeris_path


@pytest.fixture
def ephemeris(ephemeris_env: Path) -> Ephemeris:
    """The real ephemeris, loaded through `HBOF_EPHEMERIS_PATH` only.

    Function-scoped on purpose: it then runs after the suite's autouse network block, so
    even the first (uncached) load happens with the network disabled. The loader itself
    memoizes, so later tests reuse the same object.
    """
    return load_ephemeris_from_env()
