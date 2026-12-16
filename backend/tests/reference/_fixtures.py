"""Loaders for the committed reference fixtures (tasks T042; research R-13).

Read-only access to `tests/reference/fixtures/*.csv` and their `*.provenance.json`.
Standard library only; never imports product code, so reference tests can compare
fixtures with each other (T051) or with material literals (T049b), and product tests
(T092, T106, T107, T120, ...) can use them as independent expected values.
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from datetime import UTC, date, datetime
from functools import cache
from pathlib import Path
from typing import Any, Final

FIXTURES_DIR: Final = Path(__file__).resolve().parent / "fixtures"
NOTICES: Final = FIXTURES_DIR / "THIRD_PARTY_NOTICES.md"
NOT_COVERED: Final = "not_covered"

JIE_CODES: Final = frozenset(
    {
        "xiaohan",
        "lichun",
        "jingzhe",
        "qingming",
        "lixia",
        "mangzhong",
        "xiaoshu",
        "liqiu",
        "bailu",
        "hanlu",
        "lidong",
        "daxue",
    }
)
_STEMS: Final = "甲乙丙丁戊己庚辛壬癸"
_BRANCHES: Final = "子丑寅卯辰巳午未申酉戌亥"


def fixture_path(name: str) -> Path:
    return FIXTURES_DIR / name


def provenance_path(csv_name: str) -> Path:
    return FIXTURES_DIR / f"{Path(csv_name).stem}.provenance.json"


@cache
def load_rows(name: str) -> tuple[dict[str, str], ...]:
    """All data rows of a fixture CSV as dicts (header -> cell text)."""
    with fixture_path(name).open(encoding="utf-8", newline="") as handle:
        return tuple(csv.DictReader(handle))


def load_provenance(csv_name: str) -> dict[str, Any]:
    with provenance_path(csv_name).open(encoding="utf-8") as handle:
        document: dict[str, Any] = json.load(handle)
    return document


def parse_bool(text: str) -> bool:
    if text not in ("true", "false"):
        raise ValueError(f"not a fixture boolean: {text!r}")
    return text == "true"


def parse_utc(text: str) -> datetime:
    """`YYYY-MM-DDTHH:MM:SSZ` (or with an explicit offset) -> aware UTC datetime."""
    moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
    if moment.tzinfo is None:
        raise ValueError(f"instant without a zone: {text!r}")
    return moment.astimezone(UTC)


def parse_tt(text: str) -> datetime:
    """TT instant written without a zone suffix; tagged UTC only for arithmetic."""
    moment = datetime.fromisoformat(text)
    if moment.tzinfo is not None:
        raise ValueError(f"TT instant must not carry a zone: {text!r}")
    return moment.replace(tzinfo=UTC)


def ganzhi_index(text: str) -> int:
    """Sexagenary index (甲子 = 0 ... 癸亥 = 59) of a two-character label."""
    if len(text) != 2 or text[0] not in _STEMS or text[1] not in _BRANCHES:
        raise ValueError(f"not a sexagenary label: {text!r}")
    stem, branch = _STEMS.index(text[0]), _BRANCHES.index(text[1])
    if stem % 2 != branch % 2:
        raise ValueError(f"impossible stem/branch pair: {text!r}")
    return (6 * stem - 5 * branch) % 60


@dataclass(frozen=True, slots=True)
class SolarTermRow:
    """A row of `solar_terms.csv` (寿星, primary) or `solar_terms_pyephem.csv`."""

    year: int
    term_code: str
    longitude_deg: int
    sc001_sample: bool
    instant_utc: datetime
    instant_tt: datetime
    time_scale: str
    rounded_minute_utc: datetime | None = None
    rounding_ambiguous: bool | None = None
    t_low: datetime | None = None
    t_high: datetime | None = None

    @property
    def key(self) -> tuple[int, str]:
        return (self.year, self.term_code)

    @property
    def is_jie(self) -> bool:
        return self.term_code in JIE_CODES


def _solar_term_row(row: dict[str, str]) -> SolarTermRow:
    primary = "rounding_ambiguous" in row
    return SolarTermRow(
        year=int(row["year"]),
        term_code=row["term_code"],
        longitude_deg=int(row["longitude_deg"]),
        sc001_sample=parse_bool(row["sc001_sample"]),
        instant_utc=parse_utc(row["instant_utc"]),
        instant_tt=parse_tt(row["instant_tt"]),
        time_scale=row["time_scale"],
        rounded_minute_utc=parse_utc(row["rounded_minute_utc"]) if primary else None,
        rounding_ambiguous=parse_bool(row["rounding_ambiguous"]) if primary else None,
        t_low=parse_utc(row["T_low"]) if primary else None,
        t_high=parse_utc(row["T_high"]) if primary else None,
    )


def solar_terms() -> list[SolarTermRow]:
    """寿星 primary reference (`solar_terms.csv`, T043)."""
    return [_solar_term_row(row) for row in load_rows("solar_terms.csv")]


def solar_terms_pyephem() -> list[SolarTermRow]:
    """PyEphem cross-reference (`solar_terms_pyephem.csv`, T044)."""
    return [_solar_term_row(row) for row in load_rows("solar_terms_pyephem.csv")]


@dataclass(frozen=True, slots=True)
class OfficialTermRow:
    """Official sample published to the minute (USNO T045, CWA T046)."""

    year: int
    term_code: str
    instant_utc: datetime

    @property
    def key(self) -> tuple[int, str]:
        return (self.year, self.term_code)


def official_terms(name: str) -> list[OfficialTermRow]:
    return [
        OfficialTermRow(
            int(row["year"]), row["term_code"], parse_utc(row["instant_utc"])
        )
        for row in load_rows(name)
    ]


@dataclass(frozen=True, slots=True)
class LunarMonthRow:
    lunar_year: int
    month: int
    is_leap: bool
    start_date: date
    days: int | None

    @property
    def key(self) -> tuple[int, int, bool]:
        return (self.lunar_year, self.month, self.is_leap)


def lunar_months(name: str) -> list[LunarMonthRow]:
    """`lunar_month_starts_{dotnet,shouxing}.csv` or `cwa_lunar_2022_2050.csv`."""
    return [
        LunarMonthRow(
            lunar_year=int(row["lunar_year"]),
            month=int(row["month"]),
            is_leap=parse_bool(row["is_leap"]),
            start_date=date.fromisoformat(row["start_date"]),
            days=int(row["days"]) if row["days"] else None,
        )
        for row in load_rows(name)
    ]


def sexagenary_cases() -> dict[str, dict[str, str]]:
    """`sexagenary_cases.csv` (T049a) keyed by `case_id`; cells may be `not_covered`."""
    return {row["case_id"]: row for row in load_rows("sexagenary_cases.csv")}
