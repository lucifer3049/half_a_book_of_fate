"""Fetch USNO equinoxes / solstices into `solar_terms_usno.csv` (tasks T045).

Official sample for SC-001 (research R-13, R-04; plan TD-4 as revised by R3-12): USNO
Astronomical Applications API `/api/seasons?year=YYYY` for the SC-001 sample years that
are <= 2026 (1900, 1910 ... 2020, 2024, 2025). The API publishes the March / September
equinoxes and June / December solstices in UT (tz = 0) to the minute; T051 asserts
`|Δ| <= 60 s` against 寿星. No NASA GSFC ΔT table is fetched (R3-12).

Requests are sequential with a polite delay. Raw JSON goes to
`backend/.cache/reference-raw/usno/` (git-ignored).

Run (network): `uv run --no-sync python tests/reference/tools/fetch_usno_seasons.py`
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Final

import _provenance as prov

SCRIPT_VERSION: Final = "1.0.0"
API: Final = "https://aa.usno.navy.mil/api/seasons"
FIXTURE: Final = prov.FIXTURES_DIR / "solar_terms_usno.csv"
HEADER: Final = (
    "year",
    "term_code",
    "longitude_deg",
    "instant_utc",
    "source",
    "time_scale",
    "rounding",
)
SAMPLE_YEARS: Final = (*range(1900, 2021, 10), 2024, 2025)
# (phenom, month) -> (term code, longitude)
PHENOMENA: Final = {
    ("Equinox", 3): ("chunfen", 0),
    ("Solstice", 6): ("xiazhi", 90),
    ("Equinox", 9): ("qiufen", 180),
    ("Solstice", 12): ("dongzhi", 270),
}


def parse(year: int, document: dict[str, object]) -> list[tuple[object, ...]]:
    if document.get("year") != year or document.get("tz") != 0:
        raise SystemExit(f"{year}: unexpected response header {document!r:.200}")
    if document.get("dst") is not False:
        raise SystemExit(f"{year}: response is not plain UT (dst != false)")
    data = document.get("data")
    if not isinstance(data, list):
        raise SystemExit(f"{year}: no data array")
    rows: list[tuple[object, ...]] = []
    for item in data:
        if not isinstance(item, dict):
            raise SystemExit(f"{year}: malformed item {item!r}")
        matches = [
            value
            for (phenom, month), value in PHENOMENA.items()
            if item.get("phenom") == phenom and item.get("month") == month
        ]
        if not matches:
            continue
        code, longitude = matches[0]
        if item.get("year") != year:
            raise SystemExit(f"{year}: item year {item.get('year')}")
        hour, minute = (int(part) for part in str(item["time"]).split(":"))
        instant = (
            f"{year:04d}-{int(item['month']):02d}-{int(item['day']):02d}"
            f"T{hour:02d}:{minute:02d}:00Z"
        )
        rows.append((year, code, longitude, instant, "usno", "UT1", "minute"))
    if len(rows) != 4:
        raise SystemExit(f"{year}: expected 4 equinox/solstice rows, got {len(rows)}")
    order = [code for code, _ in PHENOMENA.values()]
    return sorted(rows, key=lambda row: order.index(str(row[1])))


def main() -> None:
    raw_files: list[prov.RawFile] = []
    rows: list[tuple[object, ...]] = []
    api_version = None
    for year in SAMPLE_YEARS:
        raw = prov.fetch_https(f"{API}?year={year}", f"usno/seasons_{year}.json")
        raw_files.append(raw)
        document = json.loads(raw.path.read_text(encoding="utf-8"))
        api_version = document.get("apiversion", api_version)
        rows.extend(parse(year, document))
    count = prov.write_csv(FIXTURE, HEADER, rows)
    prov.write_provenance(
        FIXTURE,
        source="U.S. Naval Observatory Astronomical Applications API, /api/seasons",
        urls=[API, "https://aa.usno.navy.mil/data/api"],
        query_params={
            "year": list(SAMPLE_YEARS),
            "tz": "not sent (API default 0 = UT; response checked: tz 0, dst false)",
            "apiversion": api_version,
            "selection": "SC-001 sample years <= 2026 (R3-12)",
        },
        retrieved_at=raw_files[0].retrieved_at,
        raw_files=raw_files,
        script=prov.script_identity(Path(__file__), SCRIPT_VERSION),
        time_scale=(
            "UT as published by USNO (UT1 for historical years; within 0.9 s of UTC "
            "for 1972-2025)"
        ),
        rounding="minute as published; USNO does not state nearest vs truncation",
        license_=(
            "U.S. government website; no license statement on the API page. Works of "
            "the U.S. federal government are generally not subject to copyright "
            "(17 U.S.C. §105) [not verified word for word, R-13]."
        ),
        attribution=(
            "Data courtesy of the Astronomical Applications Department, U.S. Naval "
            "Observatory (https://aa.usno.navy.mil/)."
        ),
        row_count=count,
        extra={
            "columns": {
                "instant_utc": "UT instant to the minute, Z (seconds always :00)",
                "term_code": "chunfen / xiazhi / qiufen / dongzhi",
            },
        },
    )
    print(f"wrote {FIXTURE.name}: {count} rows from {len(SAMPLE_YEARS)} years")


if __name__ == "__main__":
    main()
