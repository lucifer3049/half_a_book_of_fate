"""Build the auxiliary-pillar references via 寿星 EightChar (tasks T193; R-23; SC-022).

Three fixtures, all raw `lunar_python` output (pinned version); nothing of the system
under test is imported or read:

- `bazi_auxiliary_shouxing.csv`: 胎元, 胎息, 命宮 and 身宮 (今法) with their Nayin for
  288 synthetic births. 寿星 places the palaces by the month pillar, so it changes them
  at a 節, while this project changes them at the 中氣 (material 2.5.0 §6.9). The two
  agree only before the 中氣; 身宮古法 has no counterpart in the package.
- `zhongqi_1996_guyu_shouxing.csv` and `zhongqi_1988_guyu_shouxing.csv` (T257): the 穀雨
  instants of two years that are not sample years of `solar_terms.csv`, computed and
  written like the rows of that fixture.

Input selection, fixed before any comparison (synthetic; nobody's birth data):

- `CASES` slots; slot `i` takes month branch `i % 12` and hour branch `i // 12 % 12`, so
  every pair of the two occurs `REPEATS` times.
- Slot `i` draws its Gregorian year from a two-year band that moves evenly from 1900 to
  2100, then day (1-28), clock hour and minute from SHA-256(seed, counter), in the
  Gregorian month in which its month branch starts.
- A draw is redrawn only when the birth is still in the previous 節 month, has passed
  the 中氣, or is not more than `MARGIN_MINUTES` minutes from the 節 or the 中氣, all by
  寿星's own instants. No slot is dropped and no draw depends on the system under test.

Aligned conventions: input is UTC+8 civil time (`Etc/GMT-8`); late zi (23:00-23:59) is
never drawn, so the day-change setting of the two sides cannot differ (子 is early zi,
00:00-00:59); the year stem of the palaces is the 立春 year's on both sides.

Run (offline, from `backend/`):
`uv run --group tools python tests/reference/tools/build_bazi_auxiliary_shouxing.py`
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta
from importlib.metadata import version
from pathlib import Path
from typing import Final

import _provenance as prov
import build_solar_terms_shouxing as solar_terms
from build_bazi_cases_shouxing import (
    PACKAGE_VERSION,
    TIMEZONE,
    UTC8,
    SeededDraws,
    civil,
    solar_at,
)
from lunar_python import EightChar

SCRIPT_VERSION: Final = "1.1.0"
FIXTURE: Final = prov.FIXTURES_DIR / "bazi_auxiliary_shouxing.csv"
GUYU_YEARS: Final = (1988, 1996)

SEED: Final = 20261224
BRANCHES: Final = "子丑寅卯辰巳午未申酉戌亥"
REPEATS: Final = 2
CASES: Final = len(BRANCHES) ** 2 * REPEATS
FIRST_YEAR: Final = 1900
LAST_YEAR: Final = 2100
MARGIN_MINUTES: Final = 30

AUXILIARY: Final = (
    ("tai_yuan", "TaiYuan"),
    ("tai_xi", "TaiXi"),
    ("ming_gong", "MingGong"),
    ("shen_gong_modern", "ShenGong"),
)
HEADER: Final = (
    "case_id",
    "local_datetime",
    "timezone",
    "year_pillar",
    "month_pillar",
    "day_pillar",
    "hour_pillar",
    *(column for name, _ in AUXILIARY for column in (name, f"{name}_nayin")),
    "minutes_after_jie",
    "minutes_before_zhongqi",
)
URLS: Final = (
    "https://pypi.org/project/lunar_python/",
    "https://github.com/6tail/lunar-python",
)
LICENSE: Final = (
    "lunar_python: MIT (6tail). Upstream 寿星万年历 (许剑伟) has no explicit license "
    "(R-13 licensing risk). Only derived facts are committed."
)


@dataclass(frozen=True, slots=True)
class Case:
    case_id: str
    moment: datetime
    chart: EightChar
    after_jie: timedelta
    before_zhongqi: timedelta


def rejection(
    chart: EightChar, month_branch: str, after_jie: timedelta, before_zhongqi: timedelta
) -> str | None:
    """Why a draw is not usable, or None; the first reason that applies."""
    margin = timedelta(minutes=MARGIN_MINUTES)
    if after_jie <= margin:
        return "within_30_minutes_of_jie"
    if chart.getMonthZhi() != month_branch:
        return "before_the_jie_of_the_month"
    if before_zhongqi <= timedelta(0):
        return "after_zhongqi"
    if before_zhongqi <= margin:
        return "within_30_minutes_of_zhongqi"
    return None


def zhongqi_of_interval(moment: datetime) -> datetime:
    """The 中氣 between the 節 before `moment` and the 節 after it."""
    lunar = solar_at(moment).getLunar()
    following = civil(lunar.getNextQi().getSolar())
    if following < civil(lunar.getNextJie().getSolar()):
        return following
    return civil(lunar.getPrevQi().getSolar())


def draw(rng: SeededDraws, band: int, month_branch: int, hour_branch: int) -> datetime:
    return datetime(
        band + rng.randint(0, 1),
        month_branch or 12,
        rng.randint(1, 28),
        0 if hour_branch == 0 else 2 * hour_branch - rng.randint(0, 1),
        rng.randint(0, 59),
        tzinfo=UTC8,
    )


def select_cases() -> tuple[list[Case], Counter[str]]:
    rng = SeededDraws(SEED)
    rejected: Counter[str] = Counter()
    cases: list[Case] = []
    span = LAST_YEAR - FIRST_YEAR + 1
    while len(cases) < CASES:
        index = len(cases)
        month_branch = index % 12
        band = min(FIRST_YEAR + index * span // CASES, LAST_YEAR - 1)
        moment = draw(rng, band, month_branch, index // 12 % 12)
        lunar = solar_at(moment).getLunar()
        chart = lunar.getEightChar()
        after_jie = moment - civil(lunar.getPrevJie().getSolar())
        before_zhongqi = zhongqi_of_interval(moment) - moment
        reason = rejection(chart, BRANCHES[month_branch], after_jie, before_zhongqi)
        if reason is not None:
            rejected[reason] += 1
            continue
        cases.append(Case(f"ax{index:03d}", moment, chart, after_jie, before_zhongqi))
    return cases, rejected


def cells(case: Case) -> tuple[object, ...]:
    chart = case.chart
    return (
        case.case_id,
        case.moment.isoformat(timespec="minutes"),
        TIMEZONE,
        chart.getYear(),
        chart.getMonth(),
        chart.getDay(),
        chart.getTime(),
        *(
            getattr(chart, f"get{api}{suffix}")()
            for _, api in AUXILIARY
            for suffix in ("", "NaYin")
        ),
        case.after_jie // timedelta(minutes=1),
        case.before_zhongqi // timedelta(minutes=1),
    )


def write_auxiliary_cases(script: dict[str, str], installed: str) -> None:
    cases, rejected = select_cases()
    count = prov.write_csv(FIXTURE, HEADER, (cells(case) for case in cases))
    prov.write_provenance(
        FIXTURE,
        source="寿星万年历 via lunar_python EightChar (TaiYuan, TaiXi, MingGong, "
        "ShenGong)",
        urls=URLS,
        query_params={
            "package": "lunar_python",
            "package_version": installed,
            "api": "Solar.fromYmdHms(...).getLunar().getEightChar(); "
            "get{Year,Month,Day,Time}; "
            "get{TaiYuan,TaiXi,MingGong,ShenGong}{,NaYin}",
            "input": f"UTC+8 civil time ({TIMEZONE}), seconds = 0",
        },
        retrieved_at=prov.utc_now_iso(),
        raw_files=[],
        script=script,
        time_scale="UTC+8 civil input; solar terms per lunar_python's own UT",
        rounding="none; solar terms compared at exact seconds by lunar_python",
        license_=LICENSE,
        attribution=(
            "BaZi auxiliary pillars computed with lunar_python "
            "(https://github.com/6tail/lunar-python, MIT) implementing 寿星万年历 "
            "by 许剑伟."
        ),
        row_count=count,
        extra={
            "input_selection": {
                "seed": SEED,
                "cases": CASES,
                "rule": "slot i: month branch i % 12, hour branch i // 12 % 12, "
                "two-year band moving evenly over 1900-2100; day 1-28, clock hour and "
                "minute drawn from SHA-256(seed, counter)",
                "margin_minutes_from_jie_and_zhongqi": MARGIN_MINUTES,
                "minimum_minutes_after_jie_observed": min(
                    case.after_jie // timedelta(minutes=1) for case in cases
                ),
                "minimum_minutes_before_zhongqi_observed": min(
                    case.before_zhongqi // timedelta(minutes=1) for case in cases
                ),
                "redraws": {
                    reason: rejected[reason]
                    for reason in (
                        "within_30_minutes_of_jie",
                        "before_the_jie_of_the_month",
                        "after_zhongqi",
                        "within_30_minutes_of_zhongqi",
                    )
                },
                "excluded_after_comparison": 0,
            },
            "aligned_conventions": {
                "late_zi": "23:00-23:59 is never drawn; 子 is 00:00-00:59",
                "palace_month": "寿星 changes it at the 節, this project at the 中氣; "
                "only births before the 中氣 are drawn, where the two agree",
                "palace_year_stem": "立春 year (getYearGanIndexExact)",
            },
            "not_covered": {
                "shen_gong_classical": "no counterpart in lunar_python",
                "births_after_zhongqi": "lunar_python has no 中氣 month change",
            },
        },
    )
    print(f"wrote {FIXTURE.name}: {count} rows; redraws: {dict(rejected)}")


def write_guyu(year: int, script: dict[str, str], installed: str) -> None:
    fixture = prov.FIXTURES_DIR / f"zhongqi_{year}_guyu_shouxing.csv"
    # `rows_for_year` leaves out the 中氣 of years that are not sample years.
    solar_terms.wanted = lambda year, code, is_jie: code == "guyu"
    rows = list(solar_terms.rows_for_year(year))
    count = prov.write_csv(fixture, solar_terms.HEADER, (row.cells() for row in rows))
    prov.write_provenance(
        fixture,
        source="寿星万年历 via lunar_python (Lunar.getJieQiTable / LunarYear JDs)",
        urls=URLS,
        query_params={
            "package": "lunar_python",
            "package_version": installed,
            "year": year,
            "term": "guyu",
            "api": "build_solar_terms_shouxing.rows_for_year, as for solar_terms.csv",
        },
        retrieved_at=prov.utc_now_iso(),
        raw_files=[],
        script=script,
        time_scale="source's own UT (UT1; 寿星 ShouXingUtil.dtT)",
        rounding=(
            "instant_utc rounded to the nearest whole second; rounded_minute_utc = "
            "half-up minute; T_low / T_high = floor / ceiling minute"
        ),
        license_=LICENSE,
        attribution=(
            "Solar-term instants computed with lunar_python (https://github.com/6tail/"
            "lunar-python, MIT) implementing 寿星万年历 by 许剑伟."
        ),
        row_count=count,
    )
    print(f"wrote {fixture.name}: {rows[0].cells()}")


def main() -> None:
    installed = version("lunar_python")
    if installed != PACKAGE_VERSION:
        raise SystemExit(f"lunar_python {PACKAGE_VERSION} required, got {installed}")
    script = prov.script_identity(Path(__file__), SCRIPT_VERSION)
    write_auxiliary_cases(script, installed)
    for year in GUYU_YEARS:
        write_guyu(year, script, installed)


if __name__ == "__main__":
    main()
