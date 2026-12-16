"""Build `lunar_month_starts_shouxing.csv` from 寿星 in `lunar_python` (tasks T048).

Lunar cross-reference (research R-13, R-06, OD-06): primary reference for 1898-12 ..
1901-02-18 and for the buffer after 2101-01-28, cross-reference to .NET in between
(T051). Month data come from `LunarYear.fromYear(Y).getMonths()` (`LunarMonth.getYear`,
`getMonth` — negative for a leap month — `getDayCount`, `getFirstJulianDay`).

Coverage: from the month containing the 1898 winter solstice (dongzhi, UTC+8 date from
the same library's `getJieQiJulianDays()`) through the last month of lunar year 2101
(which ends in 2102), i.e. past the 2101-01-29 lunar new year. Months must be
contiguous; each month is listed once, under its own lunar year.

Run (offline, from `backend/`):
`uv run --no-sync python tests/reference/tools/build_lunar_shouxing.py`
"""

from __future__ import annotations

from datetime import date, timedelta
from importlib.metadata import version
from pathlib import Path
from typing import Final

import _provenance as prov
from lunar_python import Lunar, LunarYear, Solar

SCRIPT_VERSION: Final = "1.0.0"
FIXTURE: Final = prov.FIXTURES_DIR / "lunar_month_starts_shouxing.csv"
HEADER: Final = ("lunar_year", "month", "is_leap", "start_date", "days", "source")
FIRST_LUNAR_YEAR: Final = 1898
LAST_LUNAR_YEAR: Final = 2101
DONGZHI_INDEX: Final = 25  # Lunar.JIE_QI_IN_USE[25] == "DONG_ZHI" (same Gregorian year)


def solar_date(julian_day: float) -> date:
    solar = Solar.fromJulianDay(julian_day)
    return date(solar.getYear(), solar.getMonth(), solar.getDay())


def dongzhi_1898() -> date:
    if Lunar.JIE_QI_IN_USE[DONGZHI_INDEX] != "DONG_ZHI":
        raise SystemExit("unexpected lunar_python term order")
    return solar_date(LunarYear.fromYear(1898).getJieQiJulianDays()[DONGZHI_INDEX])


def collect() -> list[tuple[int, int, bool, date, int]]:
    months: list[tuple[int, int, bool, date, int]] = []
    for year in range(FIRST_LUNAR_YEAR, LAST_LUNAR_YEAR + 1):
        for month in LunarYear.fromYear(year).getMonths():
            if month.getYear() != year:
                continue
            number = month.getMonth()
            months.append(
                (
                    year,
                    abs(number),
                    number < 0,
                    solar_date(month.getFirstJulianDay()),
                    month.getDayCount(),
                )
            )
    solstice = dongzhi_1898()
    first = next(
        index
        for index, (_, _, _, start, days) in enumerate(months)
        if start <= solstice < start + timedelta(days=days)
    )
    months = months[first:]
    for previous, current in zip(months, months[1:], strict=False):
        if previous[3] + timedelta(days=previous[4]) != current[3]:
            raise SystemExit(f"months not contiguous at {current}")
        if previous[4] not in (29, 30):
            raise SystemExit(f"bad month length {previous}")
    return months


def main() -> None:
    months = collect()
    solstice = dongzhi_1898()
    rows = [
        (year, month, is_leap, start.isoformat(), days, "shouxing")
        for year, month, is_leap, start, days in months
    ]
    count = prov.write_csv(FIXTURE, HEADER, rows)
    last_day = months[-1][3] + timedelta(days=months[-1][4] - 1)
    prov.write_provenance(
        FIXTURE,
        source="寿星万年历 via lunar_python (LunarYear.getMonths)",
        urls=[
            "https://pypi.org/project/lunar_python/",
            "https://github.com/6tail/lunar-python",
        ],
        query_params={
            "package": "lunar_python",
            "package_version": version("lunar_python"),
            "lunar_years": [FIRST_LUNAR_YEAR, LAST_LUNAR_YEAR],
            "api": "LunarYear.fromYear(Y).getMonths(); months with getYear() == Y",
        },
        retrieved_at=prov.utc_now_iso(),
        raw_files=[],
        script=prov.script_identity(Path(__file__), SCRIPT_VERSION),
        time_scale="calendar date (UTC+8, as computed by lunar_python)",
        rounding="none (whole dates)",
        license_=(
            "lunar_python: MIT (6tail). Upstream 寿星万年历 (许剑伟) has no explicit "
            "license (R-13 licensing risk). Only derived dates are committed."
        ),
        attribution=(
            "Lunar month starts computed with lunar_python (https://github.com/6tail/"
            "lunar-python, MIT) implementing 寿星万年历 by 许剑伟."
        ),
        row_count=count,
        extra={
            "coverage": {
                "dongzhi_1898_utc8_date": solstice.isoformat(),
                "first_month_start": months[0][3].isoformat(),
                "last_month_start": months[-1][3].isoformat(),
                "last_day": last_day.isoformat(),
                "leap_months": sum(1 for row in rows if row[2]),
            },
            "columns": {
                "lunar_year": "lunar year number (Gregorian year in which it starts)",
                "month": "lunar month number 1..12",
                "is_leap": "true for the leap month (same number as the month before)",
                "start_date": "Gregorian date of day 1 (UTC+8 civil date)",
                "days": "29 or 30",
                "source": "shouxing",
            },
            "source_notes": "lunar_python documents low-precision algorithms with "
            "historical corrections before 1960 and truncated VSOP87 / ELP after; "
            "no JPL DE ephemeris (R-13).",
        },
    )
    print(f"wrote {FIXTURE.name}: {count} months from {months[0][3]} to {last_day}")


if __name__ == "__main__":
    main()
