"""Build `lunar_month_starts_dotnet.csv` from .NET ChineseLunisolarCalendar (T047).

Source (research R-13, OD-06): the `s_yinfo` table in dotnet/runtime
`ChineseLunisolarCalendar.cs`, fetched from raw.githubusercontent.com at a pinned commit
SHA (MIT). Each row is `{ LM, Lmon, Lday, DaysPerMonth }` for one lunar year:

* `LM` — 0 for no leap month, else the month number the leap month follows;
* `Lmon`, `Lday` — Gregorian month / day of the first day of the lunar year;
* `DaysPerMonth` — bit `0x8000 >> (k - 1)` set means month `k` (1-based, in sequence,
  leap month included) has 30 days, else 29.

The semantics are read from `EastAsianLunisolarCalendar.cs` at the same commit
(`InternalGetDaysInMonth`: `mask >>= (month - 1)`; `GetLeapMonth`: `month + 1`), and
the script refuses to run if those lines are not present. Every row is cross-checked
against the per-month lengths and day total in the source's own trailing comment, and
consecutive years must be contiguous. Coverage: Gregorian 1901-02-19 .. 2101-01-28.

Run (network): `uv run --no-sync python tests/reference/tools/build_lunar_dotnet.py`
"""

from __future__ import annotations

import argparse
import re
from datetime import date, timedelta
from pathlib import Path
from typing import Final

import _provenance as prov

SCRIPT_VERSION: Final = "1.0.0"
REPO: Final = "dotnet/runtime"
# main HEAD resolved with `git ls-remote https://github.com/dotnet/runtime.git
# refs/heads/main` on 2026-12-16; the data file's blob there (b0bfe21c...) is identical
# to the one at its last modifying commit 51ec0547 (#107038, 2057 months 8/9 fix).
PINNED_COMMIT: Final = "416e56b259b60f2d478dd1975247c081d991fc41"
LAST_FILE_COMMIT: Final = "51ec0547246b48ddd4307c9581693e7d06eff716"
GLOBALIZATION: Final = "src/libraries/System.Private.CoreLib/src/System/Globalization"
DATA_FILE: Final = f"{GLOBALIZATION}/ChineseLunisolarCalendar.cs"
SEMANTICS_FILE: Final = f"{GLOBALIZATION}/EastAsianLunisolarCalendar.cs"
LICENSE_FILE: Final = "LICENSE.TXT"
FIXTURE: Final = prov.FIXTURES_DIR / "lunar_month_starts_dotnet.csv"
HEADER: Final = ("lunar_year", "month", "is_leap", "start_date", "days", "source")
FIRST_YEAR: Final = 1901
LAST_YEAR: Final = 2100
EXPECTED_FIRST_DAY: Final = date(1901, 2, 19)
EXPECTED_LAST_DAY: Final = date(2101, 1, 28)

_ROW: Final = re.compile(
    r"^(?P<year>\d{4})\s*\*/\s*\{\s*(?P<lm>\d+),\s*(?P<lmon>\d+),\s*(?P<lday>\d+),\s*"
    r"0b(?P<bits>[01]{16})\s*\},?\s*/\*(?P<comment>[^\n]*)$",
    re.MULTILINE,
)
_SEMANTIC_SNIPPETS: Final = (
    "int mask = 0x8000;",
    "mask >>= (month - 1);",
    "return 29;",
    "return month > 0 ? month + 1 : 0;",
    "return (m != 0) && (month == (m + 1));",
)


def raw_url(commit: str, path: str) -> str:
    return f"https://raw.githubusercontent.com/{REPO}/{commit}/{path}"


def parse_rows(source: str) -> list[tuple[int, int, int, int, str, str]]:
    rows = [
        (
            int(m["year"]),
            int(m["lm"]),
            int(m["lmon"]),
            int(m["lday"]),
            m["bits"],
            m["comment"],
        )
        for m in _ROW.finditer(source)
    ]
    years = [row[0] for row in rows]
    if years != list(range(FIRST_YEAR, LAST_YEAR + 1)):
        raise SystemExit(
            f"s_yinfo years are not {FIRST_YEAR}..{LAST_YEAR}: {years[:3]}..."
        )
    return rows


def month_lengths(leap_after: int, bits: str) -> list[int]:
    count = 13 if leap_after else 12
    return [30 if bits[k] == "1" else 29 for k in range(count)]


def month_labels(leap_after: int) -> list[tuple[int, bool]]:
    """(lunar month number, is_leap) for sequence positions 1..12 or 1..13."""
    if not leap_after:
        return [(k, False) for k in range(1, 13)]
    labels: list[tuple[int, bool]] = []
    for k in range(1, 14):
        if k <= leap_after:
            labels.append((k, False))
        elif k == leap_after + 1:
            labels.append((leap_after, True))
        else:
            labels.append((k - 1, False))
    return labels


def build(source: str) -> list[tuple[int, int, bool, str, int, str]]:
    out: list[tuple[int, int, bool, str, int, str]] = []
    expected_start: date | None = None
    for year, leap_after, lmon, lday, bits, comment in parse_rows(source):
        lengths = month_lengths(leap_after, bits)
        comment_numbers = [int(tok) for tok in comment.replace("*/", " ").split()]
        if comment_numbers != [*lengths, sum(lengths)]:
            raise SystemExit(
                f"{year}: bit lengths {lengths} disagree with comment {comment!r}"
            )
        if any(bit == "1" for bit in bits[len(lengths) :]):
            raise SystemExit(f"{year}: bits set beyond month {len(lengths)}: {bits}")
        start = date(year, lmon, lday)
        if expected_start is not None and start != expected_start:
            raise SystemExit(
                f"{year}: starts {start}, previous year ends before {expected_start}"
            )
        day = start
        for (month, is_leap), days in zip(
            month_labels(leap_after), lengths, strict=True
        ):
            out.append((year, month, is_leap, day.isoformat(), days, "dotnet"))
            day += timedelta(days=days)
        expected_start = day
    if out[0][3] != EXPECTED_FIRST_DAY.isoformat():
        raise SystemExit(
            f"first month starts {out[0][3]}, expected {EXPECTED_FIRST_DAY}"
        )
    assert expected_start is not None
    if expected_start - timedelta(days=1) != EXPECTED_LAST_DAY:
        raise SystemExit(f"table ends {expected_start - timedelta(days=1)}")
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--commit", default=PINNED_COMMIT, help="dotnet/runtime commit SHA"
    )
    args = parser.parse_args()
    commit: str = args.commit
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise SystemExit("--commit must be a full 40-hex commit SHA")

    data_raw = prov.fetch_https(
        raw_url(commit, DATA_FILE), f"dotnet/{commit}/ChineseLunisolarCalendar.cs"
    )
    semantics_raw = prov.fetch_https(
        raw_url(commit, SEMANTICS_FILE),
        f"dotnet/{commit}/EastAsianLunisolarCalendar.cs",
    )
    license_raw = prov.fetch_https(
        raw_url(commit, LICENSE_FILE), f"dotnet/{commit}/LICENSE.TXT"
    )

    semantics = semantics_raw.path.read_text(encoding="utf-8")
    missing = [snippet for snippet in _SEMANTIC_SNIPPETS if snippet not in semantics]
    if missing:
        raise SystemExit(
            f"EastAsianLunisolarCalendar semantics changed; missing {missing}"
        )
    license_text = license_raw.path.read_text(encoding="utf-8")
    if "The MIT License (MIT)" not in license_text:
        raise SystemExit("LICENSE.TXT is not the MIT license text expected")

    rows = build(data_raw.path.read_text(encoding="utf-8"))
    count = prov.write_csv(FIXTURE, HEADER, rows)
    leap_months = sum(1 for row in rows if row[2])
    prov.write_provenance(
        FIXTURE,
        source="dotnet/runtime ChineseLunisolarCalendar.s_yinfo (parsed from C#)",
        urls=[data_raw.url, semantics_raw.url, license_raw.url],
        query_params={
            "repository": f"https://github.com/{REPO}",
            "commit": commit,
            "commit_resolution": (
                "main HEAD via `git ls-remote https://github.com/dotnet/runtime.git "
                "refs/heads/main` on 2026-12-16"
            ),
            "last_commit_touching_data_file": LAST_FILE_COMMIT,
            "data_file": DATA_FILE,
            "semantics_file": SEMANTICS_FILE,
        },
        retrieved_at=data_raw.retrieved_at,
        raw_files=[data_raw, semantics_raw, license_raw],
        script=prov.script_identity(Path(__file__), SCRIPT_VERSION),
        time_scale="calendar date (China Standard Time, UTC+8, as tabulated by .NET)",
        rounding="none (whole dates)",
        license_="MIT (dotnet/runtime LICENSE.TXT and the data file header)",
        attribution=(
            "Copyright (c) .NET Foundation and Contributors. Licensed under the MIT "
            "License. Derived month-start dates only; no source code is redistributed."
        ),
        row_count=count,
        extra={
            "coverage": {
                "gregorian_first_day": EXPECTED_FIRST_DAY.isoformat(),
                "gregorian_last_day": EXPECTED_LAST_DAY.isoformat(),
                "next_lunar_new_year": (
                    EXPECTED_LAST_DAY + timedelta(days=1)
                ).isoformat(),
                "lunar_years": [FIRST_YEAR, LAST_YEAR],
                "leap_months": leap_months,
            },
            "interpretation": {
                "LM": "0 = no leap month; else the leap month follows month LM "
                "(sequence position LM + 1; EastAsianLunisolarCalendar.GetLeapMonth)",
                "DaysPerMonth": "bit 0x8000 >> (k - 1) set => sequence month k has 30 "
                "days, else 29 (EastAsianLunisolarCalendar.InternalGetDaysInMonth)",
                "Lmon/Lday": "Gregorian month/day of lunar month 1 day 1",
                "self_checks": [
                    "years 1901..2100 contiguous, one row each",
                    "bit-derived month lengths equal the per-month lengths and #Days "
                    "in the source's trailing comment",
                    "no length bits set beyond the year's month count",
                    "each year starts the day after the previous year ends",
                    "first day 1901-02-19, last day 2101-01-28",
                ],
            },
            "source_notes": (
                "Source comment: data for 1901-1905 and 1907-2100 matches Calendrical "
                "Calculations (Reingold & Dershowitz) and Wang Jianmin's Xin Bian Wan "
                "Nian Li; 1906 month 4 follows the historical calendar."
            ),
            "columns": {
                "lunar_year": "lunar year number (Gregorian year in which it starts)",
                "month": "lunar month number 1..12",
                "is_leap": "true for the leap month (same number as the month before)",
                "start_date": "Gregorian date of day 1 (UTC+8 civil date)",
                "days": "29 or 30",
                "source": "dotnet",
            },
        },
    )
    print(f"wrote {FIXTURE.name}: {count} months, {leap_months} leap months")


if __name__ == "__main__":
    main()
