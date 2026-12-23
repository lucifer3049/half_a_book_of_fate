"""Build `bazi_cases_shouxing.csv`: SC-003 full inputs via 寿星 EightChar (tasks T174).

Independent source for the BaZi four pillars, their derived fields, the ten Dayun steps
and the annual pillars (SC-003; OD-06; research R-13). Every cell is raw `lunar_python`
output (pinned version, simplified Chinese as published); nothing is computed by a
hand-written BaZi rule and nothing of the system under test is imported or read. The
test `test_bazi_vs_shouxing.py` turns the raw text into codes with literal tables.

Input selection, fixed before any comparison (synthetic; nobody's birth data):

- `CASES` slots; slot `i` takes hour slot `i % 13` (early zi, chou … hai, late zi) and
  direction combination `i % 4` (gender x polarity of the 立春 year stem); 13 and 4 have
  no common factor, so every pair of the two occurs equally often.
- Slot `i` draws its Gregorian year from a two-year band that moves evenly from 1900 to
  2100, then month, day (1-28) and minute, all from SHA-256(seed, counter).
- A draw is redrawn only when the year stem has the wrong polarity for the slot, or when
  the birth is less than `MIN_MINUTES_FROM_JIE` minutes from the previous or the next
  節 of 寿星 itself. The distance covers the two known differences in convention: this
  project rounds a 節 to the minute, and the two sides extrapolate Delta T differently
  after the last leap second (about two minutes in 2100). No slot is dropped, and no
  draw depends on a result of the system under test.

Aligned conventions: input is UTC+8 civil time (`Etc/GMT-8`: no daylight saving, no
historical offsets, the only zone 寿星 knows); late zi alternates between `setSect(1)`
(`advance` + `follow_day_pillar`, the BaZi default) and `setSect(2)` (`no_advance` +
`next_day`); `getYun(1 | 0)` for male / female; 寿星's hidden stems are in the software
order (巳 = 丙庚戊) and its growth stages put earth with fire (戊 = 丙, 己 = 丁).

`liunian` holds, for each Gregorian year from the year before birth, the year pillar of
1 July 12:00 (after 立春). It is a superset on purpose: the years that belong to a chart
are decided by the test from `solar_terms.csv`, never from 寿星's own `Yun` years.

Run (offline, from `backend/`):
`uv run --group tools python tests/reference/tools/build_bazi_cases_shouxing.py`
"""

from __future__ import annotations

import hashlib
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from functools import cache
from importlib.metadata import version
from pathlib import Path
from typing import Any, Final

import _provenance as prov
from lunar_python import EightChar, Lunar, Solar
from lunar_python.util import LunarUtil

SCRIPT_VERSION: Final = "1.0.0"
PACKAGE_VERSION: Final = "1.5.0"
FIXTURE: Final = prov.FIXTURES_DIR / "bazi_cases_shouxing.csv"

SEED: Final = 20261223
HOUR_SLOTS: Final = 13  # 0 early zi, 1 chou … 11 hai, 12 late zi
LATE_ZI_SLOT: Final = 12
# (gender, `getYun` argument, year stem index parity: 0 yang, 1 yin)
DIRECTIONS: Final = (
    ("male", 1, 0),
    ("male", 1, 1),
    ("female", 0, 0),
    ("female", 0, 1),
)
REPEATS: Final = 10
CASES: Final = HOUR_SLOTS * len(DIRECTIONS) * REPEATS
FIRST_YEAR: Final = 1900
LAST_YEAR: Final = 2100
MIN_MINUTES_FROM_JIE: Final = 10
DAYUN_STEPS: Final = 10
# The first step starts less than 12 years after birth and the tenth ends 100 years
# later, so [birth year - 1, birth year + 112] holds every possible year of a chart.
LIUNIAN_YEARS: Final = 114
TIMEZONE: Final = "Etc/GMT-8"
UTC8: Final = timezone(timedelta(hours=8))
# (late_zi_day, late_zi_hour_stem_basis, sect)
ADVANCE: Final = ("advance", "follow_day_pillar", 1)
NO_ADVANCE: Final = ("no_advance", "next_day", 2)

PILLARS: Final = (
    ("year", "Year"),
    ("month", "Month"),
    ("day", "Day"),
    ("hour", "Time"),
)
PILLAR_COLUMNS: Final = (
    "pillar",
    "wuxing",
    "yinyang",
    "shishen_gan",
    "hide_gan",
    "shishen_zhi",
    "dishi",
    "nayin",
)
HEADER: Final = (
    "case_id",
    "local_datetime",
    "timezone",
    "gender",
    "late_zi_day",
    "late_zi_hour_stem_basis",
    "sect",
    *(f"{name}_{column}" for name, _ in PILLARS for column in PILLAR_COLUMNS),
    "day_xunkong",
    "year_xunkong",
    "dayun",
    "liunian_first_year",
    "liunian",
)


class SeededDraws:
    """Deterministic integers from SHA-256(seed, counter); synthetic data only."""

    def __init__(self, seed: int) -> None:
        self._seed = seed
        self._counter = 0

    def randint(self, low: int, high: int) -> int:
        self._counter += 1
        digest = hashlib.sha256(f"{self._seed}:{self._counter}".encode()).digest()
        return low + int.from_bytes(digest[:8], "big") % (high - low + 1)


def solar_at(moment: datetime) -> Solar:
    return Solar.fromYmdHms(
        moment.year, moment.month, moment.day, moment.hour, moment.minute, 0
    )


def civil(solar: Solar) -> datetime:
    """寿星 civil time (UTC+8), whole seconds."""
    return datetime.fromisoformat(solar.toYmdHms()).replace(tzinfo=UTC8)


def minutes_from_nearest_jie(moment: datetime, lunar: Lunar) -> float:
    before = moment - civil(lunar.getPrevJie().getSolar())
    after = civil(lunar.getNextJie().getSolar()) - moment
    return min(before.total_seconds(), after.total_seconds()) / 60


def clock_hour(slot: int, rng: SeededDraws) -> int:
    if slot == 0:
        return 0
    if slot == LATE_ZI_SLOT:
        return 23
    return 2 * slot - rng.randint(0, 1)


@dataclass(frozen=True, slots=True)
class Case:
    case_id: str
    moment: datetime
    gender: str
    yun_gender: int
    late_zi: tuple[str, str, int]
    jie_distance: float


@dataclass(slots=True)
class Redraws:
    polarity: int = 0
    near_jie: int = 0


def select_cases() -> tuple[list[Case], Redraws]:
    rng = SeededDraws(SEED)
    redraws = Redraws()
    cases: list[Case] = []
    for index in range(CASES):
        slot = index % HOUR_SLOTS
        gender, yun_gender, parity = DIRECTIONS[index % len(DIRECTIONS)]
        span = LAST_YEAR - FIRST_YEAR + 1
        band = min(FIRST_YEAR + index * span // CASES, LAST_YEAR - 1)
        while True:
            moment = datetime(
                band + rng.randint(0, 1),
                rng.randint(1, 12),
                rng.randint(1, 28),
                clock_hour(slot, rng),
                rng.randint(0, 59),
                tzinfo=UTC8,
            )
            lunar = solar_at(moment).getLunar()
            if lunar.getYearGanIndexExact() % 2 != parity:
                redraws.polarity += 1
                continue
            distance = minutes_from_nearest_jie(moment, lunar)
            if distance < MIN_MINUTES_FROM_JIE:
                redraws.near_jie += 1
                continue
            break
        repeat = index // (HOUR_SLOTS * len(DIRECTIONS))
        late_zi = NO_ADVANCE if slot == LATE_ZI_SLOT and repeat % 2 else ADVANCE
        cases.append(
            Case(f"sx{index:03d}", moment, gender, yun_gender, late_zi, distance)
        )
    return cases, redraws


def yin_yang(ganzhi: str) -> str:
    """Polarity from the position in 寿星's own stem / branch sequences (1-based)."""
    positions = (LunarUtil.GAN.index(ganzhi[0]), LunarUtil.ZHI.index(ganzhi[1]))
    return "".join("阳" if position % 2 else "阴" for position in positions)


def pillar_cells(chart: EightChar, api: str) -> tuple[str, ...]:
    def read(suffix: str) -> Any:
        return getattr(chart, f"get{api}{suffix}")()

    return (
        read(""),
        read("WuXing"),
        yin_yang(read("")),
        read("ShiShenGan"),
        " ".join(read("HideGan")),
        " ".join(read("ShiShenZhi")),
        read("DiShi"),
        read("NaYin"),
    )


@cache
def year_pillar_after_lichun(year: int) -> str:
    moment = datetime(year, 7, 1, 12, tzinfo=UTC8)
    return solar_at(moment).getLunar().getEightChar().getYear()


def evaluate(case: Case) -> tuple[object, ...]:
    late_zi_day, stem_basis, sect = case.late_zi
    chart = solar_at(case.moment).getLunar().getEightChar()
    chart.setSect(sect)
    first, *steps = chart.getYun(case.yun_gender).getDaYun(DAYUN_STEPS + 1)
    if first.getGanZhi() != "":
        raise SystemExit("the first getDaYun() entry is not the childhood row")
    liunian_first = case.moment.year - 1
    return (
        case.case_id,
        case.moment.isoformat(timespec="minutes"),
        TIMEZONE,
        case.gender,
        late_zi_day,
        stem_basis,
        sect,
        *(cell for _, api in PILLARS for cell in pillar_cells(chart, api)),
        chart.getDayXunKong(),
        chart.getYearXunKong(),
        " ".join(step.getGanZhi() for step in steps),
        liunian_first,
        " ".join(
            year_pillar_after_lichun(liunian_first + k) for k in range(LIUNIAN_YEARS)
        ),
    )


def confirm_conventions() -> dict[str, object]:
    """Observe on the installed version the conventions R-13 says the source uses."""
    late = datetime(2024, 2, 10, 23, 30, tzinfo=UTC8)

    def pillars(sect: int) -> str:
        chart = solar_at(late).getLunar().getEightChar()
        chart.setSect(sect)
        return chart.toString()

    observed: dict[str, object] = {
        "late_zi_2024_02_10_2330_sect1": pillars(1),
        "late_zi_2024_02_10_2330_sect2": pillars(2),
        "hidden_stems_si": "".join(LunarUtil.ZHI_HIDE_GAN["巳"]),
    }
    expected = {
        "late_zi_2024_02_10_2330_sect1": "甲辰 丙寅 乙巳 丙子",
        "late_zi_2024_02_10_2330_sect2": "甲辰 丙寅 甲辰 丙子",
        "hidden_stems_si": "丙庚戊",
    }
    if observed != expected:
        raise SystemExit(f"寿星 conventions differ from R-13: {observed}")
    return observed


#: SC-003 field -> (columns, values per case, normalisation applied by the test).
FIELDS: Final[dict[str, tuple[tuple[str, ...], int, str]]] = {
    "pillars": (("pillar",), 4, "干支文字 → 甲子序號（甲子 = 0）"),
    "elements": (
        ("wuxing",),
        8,
        "「干五行支五行」兩字分離；木火土金水 → 0–4",
    ),
    "yin_yang": (
        ("yinyang",),
        8,
        "來源天干、地支序列（LunarUtil.GAN、ZHI）的奇偶 → 陽、陰，工具內完成",
    ),
    "stem_ten_gods": (
        ("shishen_gan",),
        4,
        "十神名稱 → 代碼；日柱「日主」→ day_master",
    ),
    "hidden_stems": (
        ("hide_gan",),
        0,
        "天干文字 → 索引，保留順序；氣位依長度與位置（1：專氣；2：本中；3：本中餘）",
    ),
    "hidden_stem_ten_gods": (
        ("shishen_zhi",),
        0,
        "十神名稱 → 代碼，依藏干順序逐位對應",
    ),
    "growth_stages": (("dishi",), 4, "十二長生名稱 → 代碼"),
    "nayin": (("nayin",), 8, "納音名稱 → 代碼；名稱尾字 → 納音五行"),
    "void_branches": (
        ("day_xunkong", "year_xunkong"),
        4,
        "兩個地支文字 → 索引，不計先後；日旬、年旬各一組",
    ),
    "void_hits": (
        ("day_xunkong", "year_xunkong"),
        8,
        "來源四柱地支逐一核對是否在來源的日旬空、年旬空內",
    ),
    "dayun": (("dayun",), 10, "略過首筆空干支（童限），其後 10 步干支 → 甲子序號"),
    "liunian": (
        ("liunian",),
        0,
        "逐年干支 → 甲子序號；年份清單由測試依 solar_terms.csv 與獨立折算函式決定，"
        "不取自來源的 Yun",
    ),
}


def valid_comparisons(rows: Sequence[Sequence[object]]) -> dict[str, dict[str, object]]:
    """Cases with a source value in every column of the field, and values per field."""
    counts: dict[str, dict[str, object]] = {}
    for field, (columns, per_case, _) in FIELDS.items():
        names = [
            name
            for column in columns
            for name in (
                [column]
                if column in HEADER
                else [f"{pillar}_{column}" for pillar, _ in PILLARS]
            )
        ]
        indices = [HEADER.index(name) for name in names]
        complete = [row for row in rows if all(str(row[i]).strip() for i in indices)]
        entry: dict[str, object] = {"cases": len(complete)}
        if per_case:
            entry["values"] = per_case * len(complete)
        elif field == "liunian":
            entry["note"] = (
                f"source holds {LIUNIAN_YEARS} years per case; the test compares every "
                "year of the independently derived year list"
            )
        else:
            entry["values"] = sum(
                len(str(row[i]).split()) for row in complete for i in indices
            )
        counts[field] = entry
    return counts


def main() -> None:
    installed = version("lunar_python")
    if installed != PACKAGE_VERSION:
        raise SystemExit(f"lunar_python {PACKAGE_VERSION} required, got {installed}")
    conventions = confirm_conventions()
    cases, redraws = select_cases()
    rows = [evaluate(case) for case in cases]
    count = prov.write_csv(FIXTURE, HEADER, rows)
    comparisons = valid_comparisons(rows)
    prov.write_provenance(
        FIXTURE,
        source="寿星万年历 via lunar_python EightChar / Yun (explicit sect)",
        urls=[
            "https://pypi.org/project/lunar_python/",
            "https://github.com/6tail/lunar-python",
        ],
        query_params={
            "package": "lunar_python",
            "package_version": installed,
            "api": "Solar.fromYmdHms(...).getLunar().getEightChar(); setSect(1|2); "
            "get{Year,Month,Day,Time}{,WuXing,ShiShenGan,HideGan,ShiShenZhi,DiShi,"
            "NaYin}; get{Day,Year}XunKong; getYun(1|0).getDaYun(11)[1:].getGanZhi(); "
            "liunian: EightChar.getYear() of <year>-07-01 12:00",
            "input": f"UTC+8 civil time ({TIMEZONE}), seconds = 0",
        },
        retrieved_at=prov.utc_now_iso(),
        raw_files=[],
        script=prov.script_identity(Path(__file__), SCRIPT_VERSION),
        time_scale="UTC+8 civil input; solar terms per lunar_python's own UT",
        rounding="none; solar terms compared at exact seconds by lunar_python",
        license_=(
            "lunar_python: MIT (6tail). Upstream 寿星万年历 (许剑伟) has no explicit "
            "license (R-13 licensing risk). Only derived chart labels are committed."
        ),
        attribution=(
            "BaZi pillars, derived fields and Dayun sequences computed with "
            "lunar_python (https://github.com/6tail/lunar-python, MIT) implementing "
            "寿星万年历 by 许剑伟."
        ),
        row_count=count,
        extra={
            "input_selection": {
                "seed": SEED,
                "cases": CASES,
                "rule": "slot i: hour slot i % 13, direction i % 4, two-year "
                "band moving evenly over 1900-2100; month, day 1-28 and minute drawn "
                "from SHA-256(seed, counter)",
                "minimum_minutes_from_any_jie": MIN_MINUTES_FROM_JIE,
                "minimum_minutes_from_any_jie_observed": round(
                    min(case.jie_distance for case in cases), 2
                ),
                "redraws": {
                    "wrong_year_stem_polarity": redraws.polarity,
                    "too_close_to_a_jie": redraws.near_jie,
                },
                "excluded_after_comparison": 0,
                "directions": {
                    f"{gender}/{'yin' if parity else 'yang'}": CASES // len(DIRECTIONS)
                    for gender, _, parity in DIRECTIONS
                },
                "month_branches": dict(
                    sorted(
                        Counter(
                            str(row[HEADER.index("month_pillar")])[1] for row in rows
                        ).items()
                    )
                ),
            },
            "aligned_conventions": {
                "late_zi": {
                    "advance + follow_day_pillar": "setSect(1)",
                    "no_advance + next_day": "setSect(2)",
                },
                "gender": {"male": "getYun(1)", "female": "getYun(0)"},
                "hidden_stem_order": "software (default)",
                "earth_growth": "fire_earth (default)",
                "year_boundary": "lichun (default)",
                "observed": conventions,
            },
            "normalisation": {field: rule for field, (_, _, rule) in FIELDS.items()},
            "valid_comparisons": comparisons,
        },
    )
    print(f"wrote {FIXTURE.name}: {count} rows; redraws: {redraws}")
    for field, entry in comparisons.items():
        print(f"  {field}: {entry}")


if __name__ == "__main__":
    main()
