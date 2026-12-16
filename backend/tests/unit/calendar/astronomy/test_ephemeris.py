"""T032: local ephemeris loading, SHA-256 integrity and the built-in timescale.

research R-05; contracts/python-interface.md §2 (startup integrity rule).
"""

from __future__ import annotations

from pathlib import Path
from typing import NoReturn

import numpy as np
import pytest

from hbof.calendar.astronomy.ephemeris import (
    EPHEMERIS_PATH_ENV,
    Ephemeris,
    EphemerisIntegrityError,
    load_ephemeris,
    load_ephemeris_from_env,
    load_timescale,
    read_manifest,
)

FAKE_BYTES = b"synthetic bytes that are not the DE440s ephemeris"


def _refuse_download(*args: object, **kwargs: object) -> NoReturn:
    raise AssertionError("the ephemeris loader must never download anything")


def test_manifest_matches_the_locked_json(manifest_json: dict[str, object]) -> None:
    manifest = read_manifest()

    assert manifest.file == manifest_json["file"] == "de440s.bsp"
    assert manifest.size_bytes == manifest_json["bytes"] == 32_726_016
    assert manifest.sha256 == manifest_json["sha256"]
    assert manifest.sha256 == (
        "c1c7feeab882263fc493a9d5a5b2ddd71b54826cdf65d8d17a76126b260a49f2"
    )


def test_loads_the_real_file_when_the_checksum_matches(ephemeris_path: Path) -> None:
    loaded = load_ephemeris(ephemeris_path, read_manifest().sha256)

    assert isinstance(loaded, Ephemeris)
    assert loaded.sha256 == read_manifest().sha256


def test_is_loaded_only_once(ephemeris_path: Path) -> None:
    sha256 = read_manifest().sha256

    first = load_ephemeris(ephemeris_path, sha256)
    second = load_ephemeris(ephemeris_path, sha256)

    assert first is second
    assert first.timescale is load_timescale()


def test_checksum_mismatch_is_rejected(tmp_path: Path) -> None:
    fake = tmp_path / "de440s.bsp"
    fake.write_bytes(FAKE_BYTES)

    with pytest.raises(EphemerisIntegrityError):
        load_ephemeris(fake, read_manifest().sha256)


def test_wrong_expected_checksum_is_rejected_even_for_the_real_file(
    ephemeris_path: Path,
) -> None:
    # A cached load under the correct checksum must not satisfy a different checksum.
    load_ephemeris(ephemeris_path, read_manifest().sha256)

    with pytest.raises(EphemerisIntegrityError):
        load_ephemeris(ephemeris_path, "0" * 64)


def test_missing_file_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(EphemerisIntegrityError):
        load_ephemeris(tmp_path / "missing" / "de440s.bsp", read_manifest().sha256)


def test_directory_instead_of_file_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(EphemerisIntegrityError):
        load_ephemeris(tmp_path, read_manifest().sha256)


def test_env_loader_verifies_against_the_manifest(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    fake = tmp_path / "de440s.bsp"
    fake.write_bytes(FAKE_BYTES)
    monkeypatch.setenv(EPHEMERIS_PATH_ENV, str(fake))

    with pytest.raises(EphemerisIntegrityError):
        load_ephemeris_from_env()


def test_env_loader_requires_the_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(EPHEMERIS_PATH_ENV, raising=False)

    with pytest.raises(EphemerisIntegrityError):
        load_ephemeris_from_env()


def test_env_loader_reads_only_the_local_path_and_never_downloads(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, ephemeris_env: Path
) -> None:
    # Skyfield's Loader writes downloads into the working directory; any download or
    # IERS-file fetch (builtin=False) would leave a file behind or hit the patched hook.
    monkeypatch.setattr("skyfield.iokit.download", _refuse_download)
    monkeypatch.chdir(tmp_path)

    loaded = load_ephemeris_from_env()
    assert loaded is load_ephemeris(ephemeris_env, read_manifest().sha256)

    # Exercise the timescale across the whole DE440s span the product uses.
    ts = load_timescale()
    assert ts is loaded.timescale
    # 1900-01-01 TT and 2100-01-01 TT: UT1 needs the built-in Delta T table.
    times = ts.tt_jd(np.array([2_415_020.5, 2_488_069.5]))
    assert times.ut1.shape == (2,)
    assert len(times.utc_datetime()) == 2

    assert list(tmp_path.iterdir()) == []
