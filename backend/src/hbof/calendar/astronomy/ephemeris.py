"""Local DE440s ephemeris loading with SHA-256 verification (research R-05).

* The ephemeris is read only from a local path (`HBOF_EPHEMERIS_PATH`, or an explicit
  path from the caller); nothing is ever downloaded at runtime.
* The file's SHA-256 must equal the value locked in `ephemeris_manifest.json` (or the
  caller's expected value); otherwise `EphemerisIntegrityError` is raised and the
  application must refuse to start (contracts/python-interface.md §2).
* A verified ephemeris is loaded once per process and then reused; the Skyfield
  timescale always uses its built-in tables (`builtin=True`), never IERS downloads.

Typing: Skyfield ships no type information; pyright resolves the Skyfield imports in
this package through the minimal hand-written stubs in `backend/typings/skyfield/`.
"""

from __future__ import annotations

import hashlib
import json
import os
import threading
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Final, cast

import numpy as np
from numpy.typing import NDArray
from skyfield.api import Timescale, load, load_file
from skyfield.vectorlib import VectorFunction

FloatArray = NDArray[np.float64]

EPHEMERIS_PATH_ENV: Final = "HBOF_EPHEMERIS_PATH"
MANIFEST_PATH: Final = Path(__file__).with_name("ephemeris_manifest.json")
_CHUNK_BYTES: Final = 1 << 20


class EphemerisIntegrityError(Exception):
    """The ephemeris file is missing, unreadable or fails the manifest SHA-256."""


# --- Manifest and loaded ephemeris
@dataclass(frozen=True, slots=True)
class EphemerisManifest:
    file: str
    size_bytes: int
    sha256: str


@dataclass(frozen=True, slots=True, eq=False)
class Ephemeris:
    """A verified, loaded ephemeris plus the built-in Skyfield timescale."""

    sha256: str
    timescale: Timescale
    earth: VectorFunction
    sun: VectorFunction
    moon: VectorFunction


_lock = threading.Lock()
_loaded: dict[tuple[str, str], Ephemeris] = {}
_timescale: list[Timescale] = []


def read_manifest() -> EphemerisManifest:
    """The locked manifest shipped with the package (`ephemeris_manifest.json`)."""
    raw: object = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise EphemerisIntegrityError("ephemeris manifest is not a JSON object")
    data = cast(dict[str, object], raw)
    file, size, sha256 = data.get("file"), data.get("bytes"), data.get("sha256")
    if (
        not isinstance(file, str)
        or not isinstance(size, int)
        or isinstance(size, bool)
        or not isinstance(sha256, str)
    ):
        raise EphemerisIntegrityError("ephemeris manifest fields are malformed")
    return EphemerisManifest(file=file, size_bytes=size, sha256=sha256.lower())


def load_timescale() -> Timescale:
    """The process-wide Skyfield timescale built from its built-in tables only."""
    with _lock:
        return _timescale_locked()


def load_ephemeris(path: Path, expected_sha256: str) -> Ephemeris:
    """Verify `path` against `expected_sha256` and load it (once per path and checksum).

    Raises `EphemerisIntegrityError` when the file is missing, unreadable or its SHA-256
    differs. Never downloads.
    """
    expected = expected_sha256.strip().lower()
    try:
        resolved = path.resolve(strict=True)
    except OSError as exc:
        raise EphemerisIntegrityError("ephemeris file is missing") from exc
    key = (os.path.normcase(str(resolved)), expected)
    with _lock:
        cached = _loaded.get(key)
        if cached is not None:
            return cached
        _verify_sha256(resolved, expected)
        ephemeris = _open(resolved, expected)
        _loaded[key] = ephemeris
        return ephemeris


def load_ephemeris_from_env(environ: Mapping[str, str] | None = None) -> Ephemeris:
    """Load the file named by `HBOF_EPHEMERIS_PATH`, verified against the manifest."""
    env = os.environ if environ is None else environ
    raw_path = env.get(EPHEMERIS_PATH_ENV, "").strip()
    if not raw_path:
        raise EphemerisIntegrityError(f"{EPHEMERIS_PATH_ENV} is not set")
    return load_ephemeris(Path(raw_path), read_manifest().sha256)


def _verify_sha256(path: Path, expected: str) -> None:
    digest = hashlib.sha256()
    try:
        with path.open("rb") as stream:
            while chunk := stream.read(_CHUNK_BYTES):
                digest.update(chunk)
    except OSError as exc:
        raise EphemerisIntegrityError("ephemeris file is unreadable") from exc
    if digest.hexdigest() != expected:
        raise EphemerisIntegrityError("ephemeris SHA-256 does not match the manifest")


def _timescale_locked() -> Timescale:
    if not _timescale:
        _timescale.append(load.timescale(builtin=True))
    return _timescale[0]


def _open(path: Path, sha256: str) -> Ephemeris:
    kernel = load_file(str(path))
    return Ephemeris(
        sha256=sha256,
        timescale=_timescale_locked(),
        earth=kernel["earth"],
        sun=kernel["sun"],
        moon=kernel["moon"],
    )
