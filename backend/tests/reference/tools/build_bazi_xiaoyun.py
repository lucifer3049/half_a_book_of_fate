"""Build `bazi_xiaoyun_lunar_python.csv`: yearly 小運 via 寿星 EightChar (T257; R-35).

Independent source for the 小運 list of a chart (FR-082; SC-027). Every pillar, year and
virtual age is raw `lunar_python` output (pinned version); nothing is computed by a
hand-written BaZi rule and nothing of the system under test is imported or read.

Input selection, fixed before any comparison (synthetic; nobody's birth data):

- `CASES` slots; slot `i` takes direction combination `i % 4` (gender x polarity of the
  立春 year stem) and hour branch `i // 4 % 12`, so every pair of the two occurs
  `REPEATS` times.
- Slot `i` draws its Gregorian year from a two-year band that moves evenly from 1900 to
  2100, then month, day (1-28), clock hour and minute, all from SHA-256(seed, counter).
- A draw is redrawn only when the year stem has the wrong polarity for the slot, when
  the birth is less than `MIN_MINUTES_FROM_JIE` minutes from a 節 of 寿星 itself (the
  two sides may then choose different 節), or when 寿星's own start of the first Dayun
  is less than `MIN_DAYS_FROM_NEW_YEAR` days from 1 January (the last year of the list
  would then depend on how each side adds months and days). No slot is dropped and no
  draw depends on a result of the system under test.

Aligned conventions: input is UTC+8 civil time (`Etc/GMT-8`); late zi (23:00-23:59) is
never drawn (子 is early zi, 00:00-00:59), so the day-change setting of the two sides
cannot differ; `getYun(1 | 0, 2)` for male / female with the minute method.

`xiaoyun` holds `year/virtual age/pillar` from the birth year to the year in which the
first Dayun starts, that year included: 寿星 lists it as the first year of that Dayun
(`getDaYun()[1].getXiaoYun()[0]`) and carries the ages on.

Run (offline, from `backend/`):
`uv run --group tools python tests/reference/tools/build_bazi_xiaoyun.py`
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta
from importlib.metadata import version
from pathlib import Path
from typing import Final

import _provenance as prov
from build_bazi_cases_shouxing import (
    DIRECTIONS,
    PACKAGE_VERSION,
    TIMEZONE,
    UTC8,
    SeededDraws,
    civil,
    minutes_from_nearest_jie,
    solar_at,
)
from lunar_python import EightChar

SCRIPT_VERSION: Final = "1.0.0"
FIXTURE: Final = prov.FIXTURES_DIR / "bazi_xiaoyun_lunar_python.csv"

SEED: Final = 20261225
HOUR_BRANCHES: Final = 12
REPEATS: Final = 5
CASES: Final = len(DIRECTIONS) * HOUR_BRANCHES * REPEATS
FIRST_YEAR: Final = 1900
LAST_YEAR: Final = 2100
MIN_MINUTES_FROM_JIE: Final = 10
MIN_DAYS_FROM_NEW_YEAR: Final = 3
MINUTE_METHOD: Final = 2
CYCLE_ENDS: Final = frozenset({"癸亥", "甲子"})

HEADER: Final = (
    "case_id",
    "local_datetime",
    "timezone",
    "gender",
    "is_forward",
    "year_pillar",
    "hour_pillar",
    "xiaoyun",
)


@dataclass(frozen=True, slots=True)
class Case:
    case_id: str
    moment: datetime
    gender: str
    chart: EightChar
    is_forward: bool
    xiaoyun: tuple[tuple[int, int, str], ...]

    @property
    def crosses_the_cycle(self) -> bool:
        """Whether 癸亥 and 甲子 are neighbours, the hour pillar included."""
        labels = (self.chart.getTime(), *(entry[2] for entry in self.xiaoyun))
        return any(
            {left, right} == CYCLE_ENDS
            for left, right in zip(labels, labels[1:], strict=False)
        )


def draw(rng: SeededDraws, band: int, hour_branch: int) -> datetime:
    return datetime(
        band + rng.randint(0, 1),
        rng.randint(1, 12),
        rng.randint(1, 28),
        0 if hour_branch == 0 else 2 * hour_branch - rng.randint(0, 1),
        rng.randint(0, 59),
        tzinfo=UTC8,
    )


def is_near_new_year(start: datetime) -> bool:
    margin = timedelta(days=MIN_DAYS_FROM_NEW_YEAR)
    return (start - margin).year != (start + margin).year


def select_cases() -> tuple[list[Case], Counter[str]]:
    rng = SeededDraws(SEED)
    rejected: Counter[str] = Counter()
    cases: list[Case] = []
    span = LAST_YEAR - FIRST_YEAR + 1
    while len(cases) < CASES:
        index = len(cases)
        gender, yun_argument, parity = DIRECTIONS[index % len(DIRECTIONS)]
        band = min(FIRST_YEAR + index * span // CASES, LAST_YEAR - 1)
        moment = draw(rng, band, index // len(DIRECTIONS) % HOUR_BRANCHES)
        lunar = solar_at(moment).getLunar()
        if lunar.getYearGanIndexExact() % 2 != parity:
            rejected["year_stem_polarity"] += 1
            continue
        if minutes_from_nearest_jie(moment, lunar) < MIN_MINUTES_FROM_JIE:
            rejected["within_10_minutes_of_jie"] += 1
            continue
        chart = lunar.getEightChar()
        yun = chart.getYun(yun_argument, MINUTE_METHOD)
        if is_near_new_year(civil(yun.getStartSolar())):
            rejected["first_dayun_starts_within_3_days_of_new_year"] += 1
            continue
        childhood, first_dayun = yun.getDaYun(2)
        cases.append(
            Case(
                case_id=f"xy{index:03d}",
                moment=moment,
                gender=gender,
                chart=chart,
                is_forward=yun.isForward(),
                xiaoyun=tuple(
                    (entry.getYear(), entry.getAge(), entry.getGanZhi())
                    for entry in (
                        *childhood.getXiaoYun(),
                        first_dayun.getXiaoYun()[0],
                    )
                ),
            )
        )
    return cases, rejected


def cells(case: Case) -> tuple[object, ...]:
    return (
        case.case_id,
        case.moment.isoformat(timespec="minutes"),
        TIMEZONE,
        case.gender,
        case.is_forward,
        case.chart.getYear(),
        case.chart.getTime(),
        " ".join(f"{year}/{age}/{label}" for year, age, label in case.xiaoyun),
    )


def main() -> None:
    installed = version("lunar_python")
    if installed != PACKAGE_VERSION:
        raise SystemExit(f"lunar_python {PACKAGE_VERSION} required, got {installed}")
    cases, rejected = select_cases()
    count = prov.write_csv(FIXTURE, HEADER, (cells(case) for case in cases))
    crossing = Counter(case.is_forward for case in cases if case.crosses_the_cycle)
    prov.write_provenance(
        FIXTURE,
        source="寿星万年历 via lunar_python EightChar (Yun, DaYun, XiaoYun)",
        urls=(
            "https://pypi.org/project/lunar_python/",
            "https://github.com/6tail/lunar-python",
        ),
        query_params={
            "package": "lunar_python",
            "package_version": installed,
            "api": "Solar.fromYmdHms(...).getLunar().getEightChar(); get{Year,Time}; "
            "getYun(1 | 0, 2).getDaYun(2)[0 | 1].getXiaoYun(); "
            "get{Year,Age,GanZhi}",
            "input": f"UTC+8 civil time ({TIMEZONE}), seconds = 0",
        },
        retrieved_at=prov.utc_now_iso(),
        raw_files=[],
        script=prov.script_identity(Path(__file__), SCRIPT_VERSION),
        time_scale="UTC+8 civil input; solar terms per lunar_python's own UT",
        rounding="none; solar terms compared at exact seconds by lunar_python",
        license_=(
            "lunar_python: MIT (6tail). Upstream 寿星万年历 (许剑伟) has no explicit "
            "license (R-13 licensing risk). Only derived facts are committed."
        ),
        attribution=(
            "BaZi yearly 小運 pillars computed with lunar_python "
            "(https://github.com/6tail/lunar-python, MIT) implementing 寿星万年历 "
            "by 许剑伟."
        ),
        row_count=count,
        extra={
            "input_selection": {
                "seed": SEED,
                "cases": CASES,
                "rule": "slot i: gender x year stem polarity i % 4, hour branch "
                "i // 4 % 12, two-year band moving evenly over 1900-2100; month, day "
                "1-28, clock hour and minute drawn from SHA-256(seed, counter)",
                "min_minutes_from_jie": MIN_MINUTES_FROM_JIE,
                "min_days_from_new_year": MIN_DAYS_FROM_NEW_YEAR,
                "redraws": {
                    reason: rejected[reason]
                    for reason in (
                        "year_stem_polarity",
                        "within_10_minutes_of_jie",
                        "first_dayun_starts_within_3_days_of_new_year",
                    )
                },
                "excluded_after_comparison": 0,
            },
            "coverage": {
                "forward": sum(case.is_forward for case in cases),
                "backward": sum(not case.is_forward for case in cases),
                "forward_across_gui_hai_and_jia_zi": crossing[True],
                "backward_across_jia_zi_and_gui_hai": crossing[False],
            },
            "aligned_conventions": {
                "late_zi": "23:00-23:59 is never drawn; 子 is 00:00-00:59",
                "qiyun": "getYun(gender, 2): one year per 4320 minutes",
            },
        },
    )
    print(f"wrote {FIXTURE.name}: {count} rows; redraws: {dict(rejected)}")


if __name__ == "__main__":
    main()
