"""Build `solar_terms.csv` from the 寿星 algorithm in `lunar_python` (tasks T043).

Primary solar-term reference (research R-13, R-04, R-08; plan TD-6). Values come from
`lunar_python` (6tail's port of 寿星万年历), version pinned in `pyproject.toml`:
`Lunar.getJieQiTable()` is built from `LunarYear.getJieQiJulianDays()`, whose floats
are Beijing-time Julian days on the source's own UT (`ShouXingUtil.qiAccurate`: TT
solution minus `ShouXingUtil.dtT`, plus 8 h). The script uses those floats and asserts
that, rounded to the second, they equal the `getJieQiTable()` entries.

Time scales (D-TIME, R-04), all ΔT taken from the source itself (never Skyfield):

* `year <= 2026`: `instant_utc` is the source's own UT (`time_scale = UT1`);
* `year > 2026`: TT = source UT + `ShouXingUtil.dtT`, then the D-TIME definition
  `UTC = TT - 69.184 s` (`time_scale = TT`);
* every row also carries `instant_tt` (source UT + source ΔT) for the cross-source
  comparison with PyEphem (T051).

Rounding-ambiguity test policy `rounding-ambiguity@2026-12-15` (R-08, TD-6): with
`instant_utc` rounded to the whole second as lunar_python does, a row is
`rounding_ambiguous` when that second `sec` satisfies `|sec - 30| <= 5`; `T_low` /
`T_high` are the floor / ceiling minutes, `rounded_minute_utc` the half-up minute.

Row set (shared definition with `build_solar_terms_pyephem.py`):

1. SC-001 sample years 1900, 1910 ... 2100 and 2024, 2025: all 24 terms
   (`sc001_sample = true`);
2. every other year 1900-2100: the 12 jie (SC-005, 2,412 jie in total with (1));
3. range ends: 1899 daxue, 1899 dongzhi, 2101 xiaohan;
4. the 12 zhongqi of 2026, 2027 and 2028, so that every CWA 2026-2028 term (T046) has a
   寿星 and a PyEphem counterpart (T051).

Run (offline, from `backend/`):
`uv run --no-sync python tests/reference/tools/build_solar_terms_shouxing.py`
"""

from __future__ import annotations

import math
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from importlib.metadata import version
from pathlib import Path
from typing import Final

import _provenance as prov
from lunar_python import Lunar, LunarYear, Solar
from lunar_python.util import ShouXingUtil

SCRIPT_VERSION: Final = "1.0.0"
FIXTURE: Final = prov.FIXTURES_DIR / "solar_terms.csv"
HEADER: Final = (
    "year",
    "term_code",
    "longitude_deg",
    "sc001_sample",
    "instant_utc",
    "rounded_minute_utc",
    "rounding_ambiguous",
    "T_low",
    "T_high",
    "instant_tt",
    "source",
    "time_scale",
    "rounding",
)
POLICY_VERSION: Final = "rounding-ambiguity@2026-12-15"
AMBIGUITY_THRESHOLD_S: Final = 5
LAST_UT_YEAR: Final = 2026
FROZEN_TT_MINUS_UTC_S: Final = 69.184
J2000_JD: Final = 2451545.0
J2000: Final = datetime(2000, 1, 1, 12, tzinfo=UTC)

# Gregorian-year order; (code, apparent longitude, lunar_python name, is_jie).
TERMS: Final = (
    ("xiaohan", 285, "小寒", True),
    ("dahan", 300, "大寒", False),
    ("lichun", 315, "立春", True),
    ("yushui", 330, "雨水", False),
    ("jingzhe", 345, "惊蛰", True),
    ("chunfen", 0, "春分", False),
    ("qingming", 15, "清明", True),
    ("guyu", 30, "谷雨", False),
    ("lixia", 45, "立夏", True),
    ("xiaoman", 60, "小满", False),
    ("mangzhong", 75, "芒种", True),
    ("xiazhi", 90, "夏至", False),
    ("xiaoshu", 105, "小暑", True),
    ("dashu", 120, "大暑", False),
    ("liqiu", 135, "立秋", True),
    ("chushu", 150, "处暑", False),
    ("bailu", 165, "白露", True),
    ("qiufen", 180, "秋分", False),
    ("hanlu", 195, "寒露", True),
    ("shuangjiang", 210, "霜降", False),
    ("lidong", 225, "立冬", True),
    ("xiaoxue", 240, "小雪", False),
    ("daxue", 255, "大雪", True),
    ("dongzhi", 270, "DONG_ZHI", False),
)
# Lunar.JIE_QI_IN_USE[2:26] is 小寒 .. 大雪, DONG_ZHI of the same Gregorian year.
_FIRST_INDEX: Final = 2

SAMPLE_YEARS: Final = frozenset({*range(1900, 2101, 10), 2024, 2025})
CWA_WINDOW_YEARS: Final = frozenset({2026, 2027, 2028})
ENDPOINTS: Final = frozenset({(1899, "daxue"), (1899, "dongzhi"), (2101, "xiaohan")})


def wanted(year: int, code: str, is_jie: bool) -> bool:
    if (year, code) in ENDPOINTS:
        return True
    if not 1900 <= year <= 2100:
        return False
    return year in SAMPLE_YEARS or is_jie or year in CWA_WINDOW_YEARS


@dataclass(frozen=True, slots=True)
class Row:
    year: int
    code: str
    longitude: int
    is_jie: bool
    civil_seconds: int  # whole seconds since J2000 (civil UTC per D-TIME)
    tt: datetime
    time_scale: str

    @property
    def second(self) -> int:
        return self.civil_seconds % 60

    @property
    def ambiguous(self) -> bool:
        return abs(self.second - 30) <= AMBIGUITY_THRESHOLD_S

    def cells(self) -> tuple[object, ...]:
        floor_min = self.civil_seconds // 60
        ceil_min = -(-self.civil_seconds // 60)
        half_up_min = (self.civil_seconds + 30) // 60
        return (
            self.year,
            self.code,
            self.longitude,
            self.year in SAMPLE_YEARS,
            iso_z(self.civil_seconds),
            iso_z(half_up_min * 60),
            self.ambiguous,
            iso_z(floor_min * 60),
            iso_z(ceil_min * 60),
            self.tt.isoformat(timespec="milliseconds").replace("+00:00", ""),
            "shouxing",
            self.time_scale,
            "nearest-second; minute half-up",
        )


def iso_z(seconds_since_j2000: int) -> str:
    moment = J2000 + timedelta(seconds=seconds_since_j2000)
    return moment.isoformat().replace("+00:00", "Z")


def tt_days_from_ut(ut_days: float) -> float:
    """Invert `ut = tt - dtT(tt)` (days from J2000) with the source's own ΔT."""
    tt = ut_days
    for _ in range(4):
        tt = ut_days + ShouXingUtil.dtT(tt)
    return tt


def rows_for_year(year: int) -> Iterator[Row]:
    julian_days = LunarYear.fromYear(year).getJieQiJulianDays()
    table = Solar.fromYmd(year, 6, 1).getLunar().getJieQiTable()
    for offset, (code, longitude, name, is_jie) in enumerate(TERMS):
        index = _FIRST_INDEX + offset
        if Lunar.JIE_QI_IN_USE[index] != name:
            raise SystemExit(f"unexpected lunar_python term order at {index}")
        if not wanted(year, code, is_jie):
            continue
        beijing_jd = julian_days[index]
        public = table[name]
        if Solar.fromJulianDay(beijing_jd).toYmdHms() != public.toYmdHms():
            raise SystemExit(f"{year} {code}: JD float disagrees with getJieQiTable()")
        if public.getYear() != year:
            raise SystemExit(f"{year} {code}: falls in {public.getYear()}")
        ut_days = beijing_jd - J2000_JD - 1.0 / 3.0
        tt_days = tt_days_from_ut(ut_days)
        if year <= LAST_UT_YEAR:
            civil_days, scale = ut_days, "UT1"
        else:
            civil_days, scale = tt_days - FROZEN_TT_MINUS_UTC_S / 86400.0, "TT"
        civil_seconds = math.floor(civil_days * 86400.0 + 0.5)
        if year <= LAST_UT_YEAR:
            beijing = iso_z(civil_seconds + 8 * 3600)[:19].replace("T", " ")
            if beijing != public.toYmdHms():
                raise SystemExit(f"{year} {code}: {beijing} != {public.toYmdHms()}")
        yield Row(
            year=year,
            code=code,
            longitude=longitude,
            is_jie=is_jie,
            civil_seconds=civil_seconds,
            tt=J2000 + timedelta(days=tt_days),
            time_scale=scale,
        )


def main() -> None:
    rows = [row for year in range(1899, 2102) for row in rows_for_year(year)]
    count = prov.write_csv(FIXTURE, HEADER, (row.cells() for row in rows))

    jie_in_range = [row for row in rows if row.is_jie and 1900 <= row.year <= 2100]
    ambiguous_jie = sum(1 for row in jie_in_range if row.ambiguous)
    ambiguous_all = sum(1 for row in rows if row.ambiguous)
    sample_rows = sum(1 for row in rows if row.year in SAMPLE_YEARS)
    lib_version = version("lunar_python")
    prov.write_provenance(
        FIXTURE,
        source="寿星万年历 via lunar_python (Lunar.getJieQiTable / LunarYear JDs)",
        urls=[
            "https://pypi.org/project/lunar_python/",
            "https://github.com/6tail/lunar-python",
        ],
        query_params={
            "package": "lunar_python",
            "package_version": lib_version,
            "years": [1899, 2101],
            "api": "Solar.fromYmd(Y, 6, 1).getLunar().getJieQiTable() and "
            "LunarYear.fromYear(Y).getJieQiJulianDays() (indices 2..25)",
        },
        retrieved_at=prov.utc_now_iso(),
        raw_files=[],
        script=prov.script_identity(Path(__file__), SCRIPT_VERSION),
        time_scale=(
            "year <= 2026: source's own UT (UT1; 寿星 ShouXingUtil.dtT); "
            "year > 2026: TT (source UT + ShouXingUtil.dtT) then UTC = TT - 69.184 s "
            "(D-TIME). instant_tt = source UT + ShouXingUtil.dtT for every row. "
            "No Skyfield ΔT is used."
        ),
        rounding=(
            "instant_utc rounded to the nearest whole second (as lunar_python's "
            "Solar.fromJulianDay); rounded_minute_utc = half-up minute of that "
            "instant; T_low / T_high = floor / ceiling minute; instant_tt to 1 ms"
        ),
        license_=(
            "lunar_python: MIT (6tail). Upstream 寿星万年历 (许剑伟) states only "
            "'开放所有源代码，供爱好者学习参考' without an explicit license (R-13 "
            "licensing risk). Only derived instants are committed."
        ),
        attribution=(
            "Solar-term instants computed with lunar_python (https://github.com/6tail/"
            "lunar-python, MIT) implementing 寿星万年历 by 许剑伟."
        ),
        row_count=count,
        extra={
            "rounding_ambiguity_policy": {
                "version": POLICY_VERSION,
                "threshold_seconds": AMBIGUITY_THRESHOLD_S,
                "rule": "rounding_ambiguous iff |sec - 30| <= 5 on the 寿星 instant "
                "rounded to whole seconds (PyEphem does not take part)",
                "measured_jie_1900_2100": {
                    "jie": len(jie_in_range),
                    "ambiguous": ambiguous_jie,
                    "ratio": round(ambiguous_jie / len(jie_in_range), 4),
                },
                "measured_all_rows": {
                    "rows": len(rows),
                    "ambiguous": ambiguous_all,
                    "ratio": round(ambiguous_all / len(rows), 4),
                },
            },
            "row_set": {
                "sc001_sample_years": sorted(SAMPLE_YEARS),
                "sc001_sample_rows": sample_rows,
                "jie_1900_2100": len(jie_in_range),
                "endpoints": sorted(f"{y}:{c}" for y, c in ENDPOINTS),
                "cwa_window_zhongqi_years": sorted(CWA_WINDOW_YEARS),
                "definition": "1) sample years all 24 terms; 2) other years 1900-2100 "
                "the 12 jie; 3) 1899 daxue, 1899 dongzhi, 2101 xiaohan; 4) the "
                "zhongqi of 2026-2028 (CWA window, T046/T051)",
            },
            "columns": {
                "year": "Gregorian year of the instant (UTC+8 date)",
                "term_code": "language-neutral term code (data-model §1.1)",
                "longitude_deg": "apparent geocentric solar longitude of the term",
                "instant_utc": "civil instant per D-TIME, whole seconds, Z",
                "instant_tt": "TT instant (no zone suffix), milliseconds",
                "time_scale": "UT1 or TT: the scale instant_utc was derived from",
            },
        },
    )
    print(
        f"wrote {FIXTURE.name}: {count} rows; ambiguous jie 1900-2100 "
        f"{ambiguous_jie}/{len(jie_in_range)} = {ambiguous_jie / len(jie_in_range):.2%}"
    )


if __name__ == "__main__":
    main()
