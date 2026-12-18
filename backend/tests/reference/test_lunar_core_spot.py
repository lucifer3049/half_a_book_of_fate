"""Lunar core spot checks on the real ephemeris (tasks T055; FR-010, FR-011).

No service fixture (that arrives with T084): the DE440s file is loaded through
`astronomy/ephemeris.py` from `HBOF_EPHEMERIS_PATH` (default: the cache written by
`scripts/fetch_ephemeris.py`), exact 中氣 and new moons come from `astronomy/events.py`,
and `domain/lunar_builder.py` + `domain/lunar_calendar.py` (with the packaged override
table) produce the 1899–2100 month table that is then queried.

Expected values are literal (tasks T055; `li-fa-he-xin.md` §8.1, §8.3, §8.4; research
R-06) or read from the independent .NET reference table
`fixtures/lunar_month_starts_dotnet.csv` (tasks T047, research R-13) — never produced by
the code under test. The .NET comparison here covers the spot years only; the full
day-by-day comparison is tasks T130 (US4).
"""

from __future__ import annotations

import csv
import functools
import os
from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from hbof.calendar.astronomy.ephemeris import (
    EPHEMERIS_PATH_ENV,
    load_ephemeris_from_env,
)
from hbof.calendar.astronomy.events import new_moons, solar_terms
from hbof.calendar.data.lunar_overrides import read_lunar_overrides_text
from hbof.calendar.domain.lunar_builder import (
    PrincipalTermInstant,
    build_lunar_months,
)
from hbof.calendar.domain.lunar_calendar import (
    LunarCalendar,
    parse_lunar_overrides,
)
from hbof.calendar.domain.models import GanZhi, LunarDate, LunarTableBasis

pytestmark = pytest.mark.reference

BACKEND_DIR = Path(__file__).resolve().parents[2]
DEFAULT_EPHEMERIS_PATH = BACKEND_DIR / ".cache" / "ephemeris" / "de440s.bsp"
DOTNET_FIXTURE = (
    Path(__file__).resolve().parent / "fixtures" / ("lunar_month_starts_dotnet.csv")
)

# Gregorian years whose solar terms feed the builder: the 1898 winter solstice month
# (month 11 of lunar 1898) through the 2101 winter solstice month.
TERM_YEARS = range(1898, 2102)
NEW_MOONS_FROM = datetime(1898, 11, 1, tzinfo=UTC)
NEW_MOONS_TO = datetime(2102, 2, 1, tzinfo=UTC)

# Lunar years compared month by month with the .NET reference table.
SPOT_YEARS = (1978, 1979, 1996, 2023, 2024, 2025, 2033)


def _ephemeris_path() -> Path:
    raw = os.environ.get(EPHEMERIS_PATH_ENV)
    path = Path(raw) if raw else DEFAULT_EPHEMERIS_PATH
    if not path.is_file():
        pytest.fail(
            f"DE440s ephemeris not found at {path}. Run `uv run python "
            "scripts/fetch_ephemeris.py` (or set HBOF_EPHEMERIS_PATH) first.",
            pytrace=False,
        )
    return path


@functools.cache
def _build_calendar(ephemeris_path: str) -> LunarCalendar:
    ephemeris = load_ephemeris_from_env({EPHEMERIS_PATH_ENV: ephemeris_path})
    principal_terms = [
        PrincipalTermInstant(longitude_deg=event.longitude_deg, instant_utc=event.utc)
        for year in TERM_YEARS
        for event in solar_terms(ephemeris, year)
        if event.longitude_deg % 30 == 0
    ]
    moons = new_moons(ephemeris, NEW_MOONS_FROM, NEW_MOONS_TO)
    months = build_lunar_months(
        new_moons_utc=[moon.utc for moon in moons], principal_terms=principal_terms
    )
    overrides = parse_lunar_overrides(read_lunar_overrides_text())
    return LunarCalendar(months, overrides=overrides.rows)


@pytest.fixture
def calendar() -> LunarCalendar:
    """Built once per session (memoized), inside the suite's network block."""
    return _build_calendar(str(_ephemeris_path()))


def lunar(year: int, month: int, leap: bool, day: int) -> LunarDate:
    return LunarDate(
        lunar_year=year,
        month=month,
        is_leap_month=leap,
        day=day,
        table_basis=LunarTableBasis.UTC_PLUS_8,
        year_ganzhi=GanZhi.from_index((year - 4) % 60),
    )


# --- Literal spot cases ----------------------------------------------------------


def test_table_covers_lunar_years_1899_to_2100(calendar: LunarCalendar) -> None:
    assert calendar.complete_years == range(1899, 2101)


@pytest.mark.parametrize(
    ("lunar_year", "first_day"),
    [(2024, date(2024, 2, 10)), (2025, date(2025, 1, 29))],
)
def test_lunar_new_year(
    calendar: LunarCalendar, lunar_year: int, first_day: date
) -> None:
    assert calendar.to_lunar(first_day) == lunar(lunar_year, 1, False, 1)
    assert calendar.year_months(lunar_year)[0].start_date == first_day


def test_1996_06_18_is_fifth_month_third_day(calendar: LunarCalendar) -> None:
    # li-fa-he-xin.md §8.1 (阿哲): 1996-06-18 → 1996 年五月初三.
    assert calendar.to_lunar(date(1996, 6, 18)) == lunar(1996, 5, False, 3)


def test_2025_leap_sixth_month(calendar: LunarCalendar) -> None:
    # §8.4: 2025 閏六月 runs 2025-07-25 … 2025-08-22.
    assert calendar.to_lunar(date(2025, 7, 25)) == lunar(2025, 6, True, 1)
    assert calendar.to_lunar(date(2025, 8, 22)) == lunar(2025, 6, True, 29)
    assert calendar.to_lunar(date(2025, 7, 24)).is_leap_month is False
    assert calendar.to_lunar(date(2025, 8, 23)) == lunar(2025, 7, False, 1)
    leap = [m for m in calendar.year_months(2025) if m.is_leap_month]
    assert [(m.month, m.start_date, m.days) for m in leap] == [
        (6, date(2025, 7, 25), 29)
    ]


def test_2033_leap_eleventh_month(calendar: LunarCalendar) -> None:
    # R-06: 2033-11-22 and 2033-12-22 are both 十一月, i.e. 2033 has 閏十一月.
    first = calendar.to_lunar(date(2033, 11, 22))
    second = calendar.to_lunar(date(2033, 12, 22))
    assert (first.lunar_year, first.month, first.is_leap_month) == (2033, 11, False)
    assert (second.lunar_year, second.month, second.is_leap_month) == (2033, 11, True)
    assert [m.month for m in calendar.year_months(2033) if m.is_leap_month] == [11]


def test_2024_02_09_is_the_last_day_of_guimao(calendar: LunarCalendar) -> None:
    # 2024-02-09 → 癸卯年十二月三十 (癸卯 = index 39: stem 9, branch 3).
    result = calendar.to_lunar(date(2024, 2, 9))
    assert result == lunar(2023, 12, False, 30)
    assert result.year_ganzhi == GanZhi(stem=9, branch=3, index=39)


# --- .NET reference table (spot years) -------------------------------------------


def _parse_bool(raw: str) -> bool:
    value = raw.strip().lower()
    if value in {"true", "1"}:
        return True
    if value in {"false", "0"}:
        return False
    raise ValueError(f"unexpected is_leap value: {raw!r}")


def _dotnet_months() -> dict[int, list[tuple[int, bool, date, int]]]:
    """Rows of the .NET fixture by lunar year: (month, is_leap, start_date, days)."""
    if not DOTNET_FIXTURE.is_file():
        pytest.fail(
            f"reference fixture {DOTNET_FIXTURE.name} is missing "
            "(generated by tests/reference/tools/build_lunar_dotnet.py, tasks T047)",
            pytrace=False,
        )
    by_year: dict[int, list[tuple[int, bool, date, int]]] = {}
    with DOTNET_FIXTURE.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            year = int(row["lunar_year"])
            by_year.setdefault(year, []).append(
                (
                    int(row["month"]),
                    _parse_bool(row["is_leap"]),
                    date.fromisoformat(row["start_date"]),
                    int(row["days"]),
                )
            )
    return by_year


@pytest.mark.parametrize("lunar_year", SPOT_YEARS)
def test_spot_years_match_the_dotnet_table(
    calendar: LunarCalendar, lunar_year: int
) -> None:
    expected = sorted(_dotnet_months()[lunar_year], key=lambda month: month[2])
    actual = [
        (m.month, m.is_leap_month, m.start_date, m.days)
        for m in calendar.year_months(lunar_year)
    ]
    assert actual == expected
