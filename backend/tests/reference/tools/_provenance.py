"""Shared helpers for the reference-fixture tools (tasks T041; research R-13; OD-06).

Every fixture CSV under `tests/reference/fixtures/` gets a sibling
`<name>.provenance.json` written by `write_provenance`, recording: source name, URL(s),
query parameters, retrieval time, the SHA-256 of every raw downloaded file, the
generating script and its version / SHA-256, the time scale, the rounding, and the
license / attribution statement. Raw downloads go only to the git-ignored
`backend/.cache/reference-raw/`; only derived fact tables are committed.

Independence (constitution V, plan R3-14): this module and every tool script MUST NOT
import `hbof`, `skyfield` or `jplephem` (enforced by `test_tools_independence.py`).
Standard library only here; network access happens only when a tool script is run by
hand, never inside pytest.

Hashes of text artefacts (fixture CSVs, material files) are taken over the content with
line endings normalised to LF, so the value is the same on a Windows checkout with
`core.autocrlf=true` and on Linux (`git hash-object` normalises the same way).
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import time
import urllib.parse
import urllib.request
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final

PROVENANCE_SCHEMA_VERSION: Final = "reference-provenance@2026-12-16"
TOOLS_DIR: Final = Path(__file__).resolve().parent
REFERENCE_DIR: Final = TOOLS_DIR.parent
FIXTURES_DIR: Final = REFERENCE_DIR / "fixtures"
BACKEND_DIR: Final = REFERENCE_DIR.parents[1]
REPO_ROOT: Final = BACKEND_DIR.parent
RAW_CACHE_DIR: Final = BACKEND_DIR / ".cache" / "reference-raw"

# Generic client name: no project or personal identifiers are sent to outside services.
USER_AGENT: Final = "reference-fixture-fetcher/1.0 (+python-urllib)"
TIMEOUT_SECONDS: Final = 60
POLITE_DELAY_SECONDS: Final = 1.0

# Keys every provenance file MUST carry (checked by test_fixture_provenance.py, T042).
REQUIRED_KEYS: Final = (
    "schema",
    "fixture",
    "source",
    "urls",
    "query_params",
    "retrieved_at",
    "raw_files",
    "script",
    "time_scale",
    "rounding",
    "license",
    "attribution",
)


@dataclass(frozen=True, slots=True)
class RawFile:
    """A raw upstream file saved under `RAW_CACHE_DIR` (never committed)."""

    url: str
    path: Path
    sha256: str
    size_bytes: int
    retrieved_at: str

    def as_json(self) -> dict[str, Any]:
        return {
            "url": self.url,
            "cache_path": self.path.relative_to(BACKEND_DIR).as_posix(),
            "sha256": self.sha256,
            "size_bytes": self.size_bytes,
            "retrieved_at": self.retrieved_at,
        }


def utc_now_iso() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def normalized_text_bytes(path: Path) -> bytes:
    """File bytes with CRLF / CR line endings normalised to LF."""
    return path.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def text_sha256(path: Path) -> str:
    """SHA-256 of a text file with line endings normalised to LF."""
    return sha256_bytes(normalized_text_bytes(path))


def git_blob_sha1(path: Path) -> str:
    """The SHA-1 `git hash-object` reports for a text file (LF-normalised content)."""
    data = normalized_text_bytes(path)
    header = f"blob {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data, usedforsecurity=False).hexdigest()


def script_identity(script: Path, version: str) -> dict[str, str]:
    """Name, declared version and content hash of the generating script."""
    return {
        "path": script.resolve().relative_to(BACKEND_DIR).as_posix(),
        "version": version,
        "sha256": text_sha256(script),
        "helper": TOOLS_DIR.joinpath("_provenance.py")
        .relative_to(BACKEND_DIR)
        .as_posix(),
        "helper_sha256": text_sha256(TOOLS_DIR / "_provenance.py"),
    }


def _https_target(url: str) -> tuple[str, str]:
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https" or not parts.netloc:
        raise ValueError(f"only https:// sources are allowed, got {url!r}")
    target = parts.path or "/"
    if parts.query:
        target = f"{target}?{parts.query}"
    return parts.netloc, target


def fetch_https(
    url: str, cache_name: str, *, delay: float = POLITE_DELAY_SECONDS
) -> RawFile:
    """Download `url` (https only) into `RAW_CACHE_DIR / cache_name`.

    Sequential and polite: sleeps `delay` seconds before every request. Redirects are
    followed by urllib; the final URL must still be https.
    """
    netloc, target = _https_target(url)
    time.sleep(delay)
    opener = urllib.request.build_opener()
    opener.addheaders = [("User-Agent", USER_AGENT)]
    # Scheme fixed to https in the literal itself (no file:/custom schemes).
    with opener.open(f"https://{netloc}{target}", timeout=TIMEOUT_SECONDS) as response:
        final_url = response.geturl()
        if not final_url.startswith("https://"):
            raise ValueError(f"redirected to a non-https URL: {final_url!r}")
        data = response.read()
    retrieved_at = utc_now_iso()
    dest = RAW_CACHE_DIR / cache_name
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)
    return RawFile(
        url=url,
        path=dest,
        sha256=sha256_bytes(data),
        size_bytes=len(data),
        retrieved_at=retrieved_at,
    )


def write_csv(
    path: Path, header: Sequence[str], rows: Iterable[Sequence[object]]
) -> int:
    """Write a UTF-8, LF-terminated CSV deterministically; return the row count."""
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(header)
    count = 0
    for row in rows:
        if len(row) != len(header):
            raise ValueError(
                f"row has {len(row)} cells, header has {len(header)}: {row!r}"
            )
        writer.writerow(["" if cell is None else _cell(cell) for cell in row])
        count += 1
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(buffer.getvalue().encode("utf-8"))
    return count


def _cell(value: object) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def write_provenance(
    csv_path: Path,
    *,
    source: str,
    urls: Sequence[str],
    query_params: Mapping[str, Any],
    retrieved_at: str,
    raw_files: Sequence[RawFile],
    script: Mapping[str, str],
    time_scale: str,
    rounding: str,
    license_: str,
    attribution: str,
    row_count: int,
    extra: Mapping[str, Any] | None = None,
) -> Path:
    """Write `<csv stem>.provenance.json` next to `csv_path` and return its path."""
    document: dict[str, Any] = {
        "schema": PROVENANCE_SCHEMA_VERSION,
        "fixture": {
            "file": csv_path.name,
            "rows": row_count,
            "content_sha256_lf": text_sha256(csv_path),
        },
        "source": source,
        "urls": list(urls),
        "query_params": dict(query_params),
        "retrieved_at": retrieved_at,
        "raw_files": [raw.as_json() for raw in raw_files],
        "script": dict(script),
        "time_scale": time_scale,
        "rounding": rounding,
        "license": license_,
        "attribution": attribution,
        "generated_at": utc_now_iso(),
    }
    if extra:
        overlap = set(extra) & set(document)
        if overlap:
            raise ValueError(
                f"extra keys collide with standard keys: {sorted(overlap)}"
            )
        document.update(extra)
    out = csv_path.with_name(f"{csv_path.stem}.provenance.json")
    out.write_bytes(
        (json.dumps(document, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    )
    return out
