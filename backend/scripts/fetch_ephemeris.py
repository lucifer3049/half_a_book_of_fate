"""Download and verify the JPL DE440s ephemeris (tasks T016; SPEC-011; research R-05).

Standard library only (`urllib`, `hashlib`). Sources:

* `--local-file PATH`: copy a local file (no network at all), or otherwise
* the manifest URL (JPL), then the optional mirror (`--mirror-url` or the
  `HBOF_EPHEMERIS_MIRROR_URL` environment variable) if the primary source fails.

Each network source gets up to 3 attempts with a 30-second connect/read timeout
and exponential backoff (1 s, 2 s). Whatever the source, the file MUST match the
manifest's byte size and SHA-256; a mismatching file is deleted and the script exits
non-zero. Data is streamed into a temporary file next to the destination and only
moved into place after verification, so no partial file is ever left behind. On
POSIX the stored file is made read-only for everyone (0444): the container image builds
it as root and runs as uid 10001 (tasks T164). Only `https://` URLs are accepted.
"""

from __future__ import annotations

import argparse
import hashlib
import http.client
import json
import os
import re
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final, Protocol, cast

BACKEND_DIR: Final = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST: Final = (
    BACKEND_DIR / "src" / "hbof" / "calendar" / "astronomy" / "ephemeris_manifest.json"
)
DEFAULT_DEST: Final = BACKEND_DIR / ".cache" / "ephemeris" / "de440s.bsp"
TIMEOUT_SECONDS: Final = 30
MAX_ATTEMPTS: Final = 3
BACKOFF_BASE_SECONDS: Final = 1.0
CHUNK_BYTES: Final = 1 << 20
MIRROR_ENV_VAR: Final = "HBOF_EPHEMERIS_MIRROR_URL"
_SHA256_HEX: Final = re.compile(r"[0-9a-f]{64}")
#: `mkstemp` creates 0600 files; the verified file must be readable by any user.
STORED_FILE_MODE: Final = 0o444


class _Readable(Protocol):
    def read(self, size: int = -1, /) -> bytes: ...


@dataclass(frozen=True)
class Manifest:
    file: str
    url: str
    bytes: int
    sha256: str


class FetchError(Exception):
    """A source could not deliver a file that matches the manifest."""


class IntegrityError(FetchError):
    """The delivered bytes do not match the manifest (not retried on that source)."""


def load_manifest(path: Path) -> Manifest:
    raw: object = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise FetchError(f"manifest is not a JSON object: {path}")
    data = cast(dict[str, object], raw)
    file, url, size, sha256 = (
        data.get("file"),
        data.get("url"),
        data.get("bytes"),
        data.get("sha256"),
    )
    if not isinstance(file, str) or not isinstance(url, str):
        raise FetchError("manifest `file` and `url` must be strings")
    if not isinstance(size, int) or isinstance(size, bool) or size <= 0:
        raise FetchError("manifest `bytes` must be a positive integer")
    if not isinstance(sha256, str) or not _SHA256_HEX.fullmatch(sha256):
        raise FetchError("manifest `sha256` must be 64 lowercase hex characters")
    return Manifest(file=file, url=url, bytes=size, sha256=sha256)


def _https_parts(url: str) -> urllib.parse.SplitResult:
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https" or not parts.netloc:
        raise FetchError(f"only https:// sources are allowed, got {url!r}")
    return parts


def _matches(path: Path, manifest: Manifest) -> bool:
    if not path.is_file() or path.stat().st_size != manifest.bytes:
        return False
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(CHUNK_BYTES):
            digest.update(chunk)
    return digest.hexdigest() == manifest.sha256


def _store_verified(stream: _Readable, manifest: Manifest, dest: Path) -> None:
    """Stream into a temp file beside `dest`, verify size + SHA-256, then move it."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{dest.name}.", suffix=".part", dir=dest.parent
    )
    tmp = Path(tmp_name)
    stored = False
    try:
        digest = hashlib.sha256()
        size = 0
        with os.fdopen(fd, "wb") as out:
            while chunk := stream.read(CHUNK_BYTES):
                size += len(chunk)
                if size > manifest.bytes:
                    raise IntegrityError(
                        f"more than the expected {manifest.bytes} bytes"
                    )
                digest.update(chunk)
                out.write(chunk)
        if size != manifest.bytes:
            raise IntegrityError(f"got {size} bytes, expected {manifest.bytes}")
        actual = digest.hexdigest()
        if actual != manifest.sha256:
            raise IntegrityError(
                f"sha256 mismatch: got {actual}, expected {manifest.sha256}"
            )
        if os.name == "posix":
            # Not on Windows: chmod there only sets the read-only flag, and a read-only
            # file cannot be unlinked, so a stale copy could no longer be replaced.
            os.chmod(tmp, STORED_FILE_MODE)
        os.replace(tmp, dest)
        stored = True
    finally:
        if not stored:
            tmp.unlink(missing_ok=True)


def _download(url: str, manifest: Manifest, dest: Path) -> None:
    last_error: Exception | None = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        parts = _https_parts(url)
        target = parts.path + (f"?{parts.query}" if parts.query else "")
        try:
            # Scheme fixed to https in the literal itself (S310: no file:/custom).
            with urllib.request.urlopen(
                f"https://{parts.netloc}{target}", timeout=TIMEOUT_SECONDS
            ) as response:
                _store_verified(cast(_Readable, response), manifest, dest)
            return
        except (OSError, http.client.HTTPException) as exc:
            last_error = exc
            print(
                f"attempt {attempt}/{MAX_ATTEMPTS} failed for {url}: "
                f"{type(exc).__name__}: {exc}",
                file=sys.stderr,
            )
            if attempt < MAX_ATTEMPTS:
                time.sleep(BACKOFF_BASE_SECONDS * 2 ** (attempt - 1))
    raise FetchError(f"{url}: all {MAX_ATTEMPTS} attempts failed") from last_error


def _download_first_available(
    urls: Sequence[str], manifest: Manifest, dest: Path
) -> None:
    for url in urls:
        try:
            _download(url, manifest, dest)
        except FetchError as exc:
            print(f"source failed: {exc}", file=sys.stderr)
            continue
        return
    raise FetchError("no source delivered a file matching the manifest")


def _parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__.splitlines()[0] if __doc__ else None
    )
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--dest", type=Path, default=DEFAULT_DEST)
    parser.add_argument(
        "--local-file", type=Path, default=None, help="copy from a local file"
    )
    parser.add_argument(
        "--mirror-url",
        default=None,
        help=f"fallback https URL (or env {MIRROR_ENV_VAR})",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = _parse_args(argv)
    manifest_path: Path = args.manifest
    dest: Path = args.dest
    local_file: Path | None = args.local_file
    mirror: str | None = args.mirror_url or os.environ.get(MIRROR_ENV_VAR) or None
    try:
        manifest = load_manifest(manifest_path)
        urls = [manifest.url] if mirror is None else [manifest.url, mirror]
        for url in urls:
            _https_parts(url)  # reject non-https sources before touching anything
        if _matches(dest, manifest):
            print(f"sha256 OK {manifest.sha256} (already present: {dest})")
            return 0
        dest.unlink(missing_ok=True)
        if local_file is not None:
            with local_file.open("rb") as stream:
                _store_verified(stream, manifest, dest)
        else:
            _download_first_available(urls, manifest, dest)
    except (FetchError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"sha256 OK {manifest.sha256} -> {dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
