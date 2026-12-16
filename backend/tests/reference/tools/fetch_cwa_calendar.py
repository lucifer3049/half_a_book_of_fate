"""Build the CWA calendar fixtures from data.gov.tw dataset 157677 (tasks T046).

Official sample (research R-13, R-04; OD-06), 交通部中央氣象署「日曆資料」:

* `A-A0087-003` 節氣發生日期及時刻資料 -> `cwa_solar_terms_2026_2028.csv`: all 24 terms
  of 2026-2028, UTC+8 to the minute (T051: `|Δ| <= 60 s` against 寿星);
* `A-A0087-001` 國農曆日期對照 -> `cwa_lunar_2022_2050.csv`: every lunar month whose
  day 1 lies in 2022-2050 (T051: month starts and leap months equal to .NET).

The dataset metadata and the license page are fetched here over https (data.gov.tw).
The two data files are served from `opendata.cwa.gov.tw`, whose certificate fails
Python 3.14's default `VERIFY_X509_STRICT` check ("Missing Subject Key Identifier").
TLS verification is never relaxed. Per the project owner's decision of 2026-12-16 they
are downloaded by hand with `curl` using its normal certificate verification (no `-k`)
into `--raw-dir` (default `backend/.cache/reference-raw/cwa/`, git-ignored), each with
a `<resource>.curl.json` sidecar holding the UTC retrieval time and curl's
`--write-out '%{json}'` record. This script does not shell out: it checks that each
sidecar's requested URL equals the download URL published in the metadata, that the
transfer succeeded (HTTP 200, https, curl `ssl_verify_result` 0, byte count equal to
the file), and hashes the local files. The shared `Authorization` key data.gov.tw
publishes for anonymous use is redacted from the provenance.

Download (shell, per resource `A-A0087-001` and `A-A0087-003`, from the raw dir)::

    curl -q -fsSL --retry 3 -o <resource>.csv -w '%{json}' '<resourceDownloadUrl>'
        > <resource>.curl.tmp
    # then wrap as {"retrieved_at": "<UTC Z>", "downloader": "...",
    #               "curl_write_out": <contents of .curl.tmp>} -> <resource>.curl.json

Run (network for metadata/license only):
`uv run --no-sync python tests/reference/tools/fetch_cwa_calendar.py [--raw-dir DIR]`
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import urllib.parse
from datetime import UTC, date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Final

import _provenance as prov

SCRIPT_VERSION: Final = "1.1.0"
DATASET_ID: Final = 157677
METADATA_URL: Final = f"https://data.gov.tw/api/v2/rest/dataset/{DATASET_ID}"
DATASET_PAGE: Final = f"https://data.gov.tw/dataset/{DATASET_ID}"
LICENSE_URL: Final = "https://data.gov.tw/license"
LUNAR_RESOURCE: Final = "A-A0087-001"
TERMS_RESOURCE: Final = "A-A0087-003"
TERMS_FIXTURE: Final = prov.FIXTURES_DIR / "cwa_solar_terms_2026_2028.csv"
LUNAR_FIXTURE: Final = prov.FIXTURES_DIR / "cwa_lunar_2022_2050.csv"
TERMS_HEADER: Final = (
    "year",
    "term_code",
    "longitude_deg",
    "local_minute_utc8",
    "instant_utc",
    "source",
    "time_scale",
    "rounding",
)
LUNAR_HEADER: Final = ("lunar_year", "month", "is_leap", "start_date", "days", "source")
TERM_YEARS: Final = (2026, 2027, 2028)
LUNAR_YEARS: Final = (2022, 2050)
UTC8: Final = timezone(timedelta(hours=8))
DEFAULT_RAW_DIR: Final = prov.RAW_CACHE_DIR / "cwa"
RAW_DOWNLOAD_NOTE: Final = (
    "The data files were downloaded with curl using its normal certificate "
    "verification (Windows Schannel / system certificate store; no -k / --insecure) "
    "because the opendata.cwa.gov.tw certificate fails Python 3.14's strict X.509 "
    "check (VERIFY_X509_STRICT: Missing Subject Key Identifier); TLS verification was "
    "not relaxed anywhere. Project owner decision 2026-12-16. The tool script reads "
    "the local raw files and their curl --write-out sidecars; it does not download "
    "them."
)

TERM_NAMES: Final = {
    "小寒": ("xiaohan", 285),
    "大寒": ("dahan", 300),
    "立春": ("lichun", 315),
    "雨水": ("yushui", 330),
    "驚蟄": ("jingzhe", 345),
    "春分": ("chunfen", 0),
    "清明": ("qingming", 15),
    "穀雨": ("guyu", 30),
    "立夏": ("lixia", 45),
    "小滿": ("xiaoman", 60),
    "芒種": ("mangzhong", 75),
    "夏至": ("xiazhi", 90),
    "小暑": ("xiaoshu", 105),
    "大暑": ("dashu", 120),
    "立秋": ("liqiu", 135),
    "處暑": ("chushu", 150),
    "白露": ("bailu", 165),
    "秋分": ("qiufen", 180),
    "寒露": ("hanlu", 195),
    "霜降": ("shuangjiang", 210),
    "立冬": ("lidong", 225),
    "小雪": ("xiaoxue", 240),
    "大雪": ("daxue", 255),
    "冬至": ("dongzhi", 270),
}
STEMS: Final = "甲乙丙丁戊己庚辛壬癸"
BRANCHES: Final = "子丑寅卯辰巳午未申酉戌亥"
ATTRIBUTION_TEMPLATE: Final = (
    "此開放資料依政府資料開放授權條款 (Open Government Data License) 進行公眾釋出，"
    "使用者於遵守本條款各項規定之前提下，得利用之。"
)
ATTRIBUTION: Final = (
    "交通部中央氣象署 2026 日曆資料（data.gov.tw 資料集 157677："
    "A-A0087-001 國農曆日期對照、A-A0087-003 節氣發生日期及時刻資料）"
    f"{ATTRIBUTION_TEMPLATE}政府資料開放授權條款：https://data.gov.tw/license"
)


def redact(url: str) -> str:
    parts = urllib.parse.urlsplit(url)
    query = [
        (
            key,
            "<redacted: data.gov.tw published shared key>"
            if key == "Authorization"
            else value,
        )
        for key, value in urllib.parse.parse_qsl(parts.query)
    ]
    return urllib.parse.urlunsplit(
        parts._replace(query=urllib.parse.urlencode(query, safe="<>:"))
    )


def resource_url(metadata: dict[str, Any], resource: str) -> str:
    urls = [
        item["resourceDownloadUrl"]
        for item in metadata["result"]["distribution"]
        if f"/{resource}?" in item["resourceDownloadUrl"]
        and item["resourceFormat"] == "CSV"
    ]
    if len(urls) != 1:
        raise SystemExit(
            f"expected one CSV download URL for {resource}, got {len(urls)}"
        )
    return str(urls[0])


def load_curl_download(
    raw_dir: Path, resource: str, expected_url: str
) -> tuple[prov.RawFile, dict[str, Any]]:
    """Check a curl-downloaded raw file against its `<resource>.curl.json` sidecar."""
    path = raw_dir / f"{resource}.csv"
    sidecar_path = raw_dir / f"{resource}.curl.json"
    sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
    curl = sidecar["curl_write_out"]
    data = path.read_bytes()
    checks = {
        "requested URL equals the metadata download URL": curl["url"] == expected_url,
        "HTTP status 200": curl["http_code"] == 200,
        "curl exit code 0": curl["exitcode"] == 0,
        "certificate verified (ssl_verify_result 0)": curl["ssl_verify_result"] == 0,
        "final URL is https": str(curl["url_effective"]).startswith("https://"),
        "downloaded byte count equals the file": curl["size_download"] == len(data),
        "non-empty file": len(data) > 0,
    }
    failed = [name for name, ok in checks.items() if not ok]
    if failed:
        raise SystemExit(f"{path}: curl download check failed: {failed}")
    retrieved_at = str(sidecar["retrieved_at"])
    raw = prov.RawFile(
        url=redact(expected_url),
        path=path.resolve(),
        sha256=prov.sha256_bytes(data),
        size_bytes=len(data),
        retrieved_at=retrieved_at,
    )
    record = {
        "resource": resource,
        "requested_url": redact(expected_url),
        "effective_url": curl["url_effective"],
        "redirects": curl["num_redirects"],
        "http_status": curl["http_code"],
        "content_type": curl["content_type"],
        "retrieved_at": retrieved_at,
        "sha256": raw.sha256,
        "size_bytes": raw.size_bytes,
        "downloader": sidecar["downloader"],
        "curl_version": curl["curl_version"],
    }
    return raw, record


def read_rows(raw: prov.RawFile) -> list[dict[str, str]]:
    text = raw.path.read_bytes().decode("utf-8-sig")
    return [
        {key.strip(): value.strip() for key, value in row.items()}
        for row in csv.DictReader(io.StringIO(text))
        if any(value.strip() for value in row.values())
    ]


def build_terms(rows: list[dict[str, str]]) -> list[tuple[object, ...]]:
    out: list[tuple[object, ...]] = []
    for row in rows:
        name = row["節氣"]
        if name == "-":
            continue
        if name not in TERM_NAMES:
            raise SystemExit(f"unknown solar term name {name!r}")
        code, longitude = TERM_NAMES[name]
        day = date.fromisoformat(row["日期"])
        hour, minute = (int(part) for part in row["節氣時分"].split(":"))
        local = datetime(day.year, day.month, day.day, hour, minute, tzinfo=UTC8)
        utc = local.astimezone(UTC)
        out.append(
            (
                day.year,
                code,
                longitude,
                local.isoformat(timespec="minutes"),
                utc.isoformat(timespec="seconds").replace("+00:00", "Z"),
                "cwa",
                "UTC",
                "minute",
            )
        )
    years = sorted({int(str(row[0])) for row in out})
    if years != list(TERM_YEARS) or len(out) != 24 * len(TERM_YEARS):
        raise SystemExit(f"expected 24 terms for each of {TERM_YEARS}, got {len(out)}")
    for year in TERM_YEARS:
        codes = {row[1] for row in out if row[0] == year}
        if len(codes) != 24:
            raise SystemExit(f"{year}: {len(codes)} distinct terms")
    return out


def lunar_year_number(start: date, ganzhi: str) -> int:
    if len(ganzhi) != 2 or ganzhi[0] not in STEMS or ganzhi[1] not in BRANCHES:
        raise SystemExit(f"bad lunar year label {ganzhi!r}")
    stem, branch = STEMS.index(ganzhi[0]), BRANCHES.index(ganzhi[1])
    matches = [
        year
        for year in (start.year - 1, start.year)
        if (year - 4) % 10 == stem and (year - 4) % 12 == branch
    ]
    if len(matches) != 1:
        raise SystemExit(f"{start}: cannot place lunar year {ganzhi}")
    return matches[0]


def build_lunar(rows: list[dict[str, str]]) -> list[tuple[object, ...]]:
    previous: date | None = None
    previous_day = 0
    starts: list[tuple[date, int, bool, int]] = []  # start, month, leap, lunar year
    lengths: dict[date, int] = {}
    current: date | None = None
    for row in rows:
        day = date.fromisoformat(row["日期"])
        if previous is not None and day != previous + timedelta(days=1):
            raise SystemExit(f"gap in the daily table before {day}")
        lunar_day = int(row["農曆日"])
        label = row["農曆月"]
        is_leap = label.startswith("閏")
        month = int(label.removeprefix("閏"))
        if lunar_day == 1:
            starts.append((day, month, is_leap, lunar_year_number(day, row["農曆年"])))
            current = day
            lengths[day] = 0
        elif previous is not None and lunar_day != previous_day + 1:
            raise SystemExit(
                f"{day}: lunar day jumps from {previous_day} to {lunar_day}"
            )
        if current is not None:
            lengths[current] += 1
        previous, previous_day = day, lunar_day
    if previous is None or (previous.year, starts[0][0].year) != (
        LUNAR_YEARS[1],
        LUNAR_YEARS[0],
    ):
        raise SystemExit("daily table does not span the expected years")
    out: list[tuple[object, ...]] = []
    for index, (start, month, is_leap, year) in enumerate(starts):
        complete = index + 1 < len(starts)
        days = lengths[start] if complete else None
        if days is not None and days not in (29, 30):
            raise SystemExit(f"{start}: month length {days}")
        out.append((year, month, is_leap, start.isoformat(), days, "cwa"))
    return out


def parse_raw_dir() -> Path:
    parser = argparse.ArgumentParser(
        description="Build the CWA calendar fixtures from curl-downloaded raw files."
    )
    parser.add_argument(
        "--raw-dir",
        type=Path,
        default=DEFAULT_RAW_DIR,
        help="directory holding the curl-downloaded <resource>.csv and "
        "<resource>.curl.json files (must be under backend/.cache/reference-raw/)",
    )
    raw_dir = parser.parse_args().raw_dir.resolve()
    if not raw_dir.is_relative_to(prov.RAW_CACHE_DIR):
        raise SystemExit(f"--raw-dir must be under {prov.RAW_CACHE_DIR}")
    return raw_dir


def main() -> None:
    raw_dir = parse_raw_dir()
    metadata_raw = prov.fetch_https(METADATA_URL, f"cwa/dataset_{DATASET_ID}.json")
    metadata = json.loads(metadata_raw.path.read_text(encoding="utf-8"))
    if str(metadata["result"]["license"]) != "1":
        raise SystemExit("dataset license is no longer 政府資料開放授權條款第1版")
    license_raw = prov.fetch_https(LICENSE_URL, "cwa/data_gov_tw_license.html")
    if ATTRIBUTION_TEMPLATE not in license_raw.path.read_text(encoding="utf-8"):
        raise SystemExit(
            "license page no longer carries the expected attribution template"
        )
    terms_url = resource_url(metadata, TERMS_RESOURCE)
    lunar_url = resource_url(metadata, LUNAR_RESOURCE)
    terms_raw, terms_download = load_curl_download(raw_dir, TERMS_RESOURCE, terms_url)
    lunar_raw, lunar_download = load_curl_download(raw_dir, LUNAR_RESOURCE, lunar_url)
    redacted_raw = [metadata_raw, license_raw, terms_raw, lunar_raw]
    script = prov.script_identity(Path(__file__), SCRIPT_VERSION)
    common: dict[str, Any] = {
        "license_": "政府資料開放授權條款第1版 (Open Government Data License, "
        "version 1.0; compatible with CC BY 4.0); attribution required",
        "attribution": ATTRIBUTION,
        "script": script,
    }
    metadata_fetch = {
        "dataset_metadata_and_license": "fetched by this script over https with "
        "Python urllib (default certificate verification)",
        "metadata_retrieved_at": metadata_raw.retrieved_at,
    }
    dataset_info = {
        "dataset_page": DATASET_PAGE,
        "dataset_identifier": metadata["result"]["identifier"],
        "dataset_title": metadata["result"]["title"],
        "dataset_modified": metadata["result"]["modifiedDate"],
        "publisher": "交通部中央氣象署 (Central Weather Administration)",
    }

    term_rows = build_terms(read_rows(terms_raw))
    count = prov.write_csv(TERMS_FIXTURE, TERMS_HEADER, term_rows)
    prov.write_provenance(
        TERMS_FIXTURE,
        source="交通部中央氣象署 日曆資料 A-A0087-003 節氣發生日期及時刻資料",
        urls=[
            DATASET_PAGE,
            METADATA_URL,
            redact(terms_url),
            str(terms_download["effective_url"]),
        ],
        query_params={"resource": TERMS_RESOURCE, "format": "CSV", "years": TERM_YEARS},
        raw_files=redacted_raw[:3],
        retrieved_at=terms_raw.retrieved_at,
        time_scale="UTC+8 civil time as published (UTC = local - 8 h); CWA's own "
        "time scale for future years is not stated",
        rounding="minute as published; CWA does not state nearest vs truncation",
        row_count=count,
        extra={
            "dataset": dataset_info,
            "raw_download": {
                "method": RAW_DOWNLOAD_NOTE,
                **metadata_fetch,
                "data_file": terms_download,
            },
        },
        **common,
    )
    print(f"wrote {TERMS_FIXTURE.name}: {count} rows")

    lunar_rows = build_lunar(read_rows(lunar_raw))
    count = prov.write_csv(LUNAR_FIXTURE, LUNAR_HEADER, lunar_rows)
    prov.write_provenance(
        LUNAR_FIXTURE,
        source="交通部中央氣象署 日曆資料 A-A0087-001 國農曆日期對照",
        urls=[
            DATASET_PAGE,
            METADATA_URL,
            redact(lunar_url),
            str(lunar_download["effective_url"]),
        ],
        query_params={
            "resource": LUNAR_RESOURCE,
            "format": "CSV",
            "years": LUNAR_YEARS,
        },
        raw_files=[*redacted_raw[:2], redacted_raw[3]],
        retrieved_at=lunar_raw.retrieved_at,
        time_scale="calendar date (Taiwan, UTC+8)",
        rounding="none (whole dates)",
        row_count=count,
        extra={
            "dataset": dataset_info,
            "raw_download": {
                "method": RAW_DOWNLOAD_NOTE,
                **metadata_fetch,
                "data_file": lunar_download,
            },
            "derivation": {
                "month_start": "rows whose 農曆日 is 1; 農曆月 '閏N' = leap month N",
                "lunar_year": "the year (start year or the one before) whose sexagenary"
                " label equals 農曆年",
                "days": "count of daily rows until the next month start; empty for "
                "the last month, which runs past 2050-12-31",
                "self_checks": "consecutive daily dates; lunar day +1 within a month; "
                "month lengths 29 or 30",
            },
        },
        **common,
    )
    print(f"wrote {LUNAR_FIXTURE.name}: {count} month starts")


if __name__ == "__main__":
    main()
