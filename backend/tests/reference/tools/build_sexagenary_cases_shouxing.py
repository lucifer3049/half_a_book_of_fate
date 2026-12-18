"""Build `sexagenary_cases.csv`: material base cases via 寿星 EightChar (tasks T049a).

Independent cross-check of the material's four-pillar cases (constitution V-3; research
R-13 「素材基準案例交叉核對」). Every value is the output of `lunar_python` (pinned
version) for a UTC+8 civil input; the late-zi `sect` is always set explicitly. Nothing
is computed by hand-written calendar rules here: a field `lunar_python` cannot express
for the case's settings is written as `not_covered` with the reason in `coverage_notes`
and in the provenance (covered by T105 / T106 literals instead).

寿星 semantics re-confirmed on the pinned version at run time (recorded in provenance):

(a) year / month pillars compare against the exact-second solar term (2024 lichun
    16:27:07: 16:27:00 and 16:27:06 still give 癸卯 / 乙丑); window cases are therefore
    picked so that the jie is >= 2 minutes from both window ends and not rounding-
    ambiguous (`|sec - 30| > 5`), in Asia/Taipei outside DST and outside 1937-1945;
(b) sect=1 = advance + next-day stem (`advance` with `follow_day_pillar` or `next_day`);
    sect=2 = no advance + next-day stem (`no_advance + next_day`). The hour pillar of
    `no_advance + follow_day_pillar` / `no_advance + original_day` and of
    `advance + original_day` is `not_covered` (day pillar from sect=2 / sect=1);
(c) no API gives the lunar-new-year year pillar of the *effective* (late-zi advanced)
    lunar date: `getYearInGanZhi()` follows the civil date, `getYearInGanZhiExact()`
    follows lichun. Under `advance` in 23:00-24:00 the effective lunar date is
    `not_covered`, and `year_pillar_lunar_new_year` is `not_covered` whenever the civil
    date and the next day fall in different lunar years (除夕 2024-02-09 23:30).

Run (offline, from `backend/`):
`uv run --no-sync python tests/reference/tools/build_sexagenary_cases_shouxing.py`
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from importlib.metadata import version
from pathlib import Path
from typing import Final

import _provenance as prov
from lunar_python import Lunar, Solar

SCRIPT_VERSION: Final = "1.0.0"
FIXTURE: Final = prov.FIXTURES_DIR / "sexagenary_cases.csv"
HEADER: Final = (
    "case_id",
    "material_ref",
    "local_datetime",
    "settings",
    "year_pillar_lichun",
    "year_pillar_lunar_new_year",
    "month_pillar",
    "day_pillar",
    "hour_pillar",
    "lunar_date",
    "effective_lunar_date",
    "coverage_notes",
)
NOT_COVERED: Final = "not_covered"
UTC8: Final = timezone(timedelta(hours=8))
MATERIAL_DIR: Final = prov.REPO_ROOT / "專案素材"
SPEC: Final = prov.REPO_ROOT / "specs" / "001-calendar-foundation" / "spec.md"
BAZI: Final = MATERIAL_DIR / "ba-zi-kai-fa-zi-liao-gui-ge-shu.md"
LIFA: Final = MATERIAL_DIR / "li-fa-he-xin.md"
BAZI_REF: Final = "ba-zi-kai-fa-zi-liao-gui-ge-shu.md"
LIFA_REF: Final = "li-fa-he-xin.md"

ADVANCE: Final = "advance"
NO_ADVANCE: Final = "no_advance"
FOLLOW: Final = "follow_day_pillar"
NEXT_DAY: Final = "next_day"
DEFAULT: Final = (ADVANCE, FOLLOW)
JIE_NAMES: Final = ("小寒", "立春", "惊蛰", "清明", "立夏", "芒种") + (
    "小暑",
    "立秋",
    "白露",
    "寒露",
    "立冬",
    "大雪",
)
TAIWAN_DST_YEARS: Final = frozenset({*range(1946, 1962), 1974, 1975, 1979})
AMBIGUITY_THRESHOLD_S: Final = 5
WINDOW_MARGIN: Final = timedelta(minutes=2)


def settings_text(settings: tuple[str, str]) -> str:
    return f"late_zi_day={settings[0]};late_zi_hour_stem_basis={settings[1]}"


def sects(settings: tuple[str, str]) -> tuple[int, int | None]:
    """(day-pillar sect, hour-pillar sect or None when not expressible)."""
    day_advance, stem_basis = settings
    if day_advance == ADVANCE:
        return 1, (1 if stem_basis in (FOLLOW, NEXT_DAY) else None)
    return 2, (2 if stem_basis == NEXT_DAY else None)


def lunar_text(lunar: Lunar) -> str:
    month = lunar.getMonth()
    label = f"L{abs(month):02d}" if month < 0 else f"{month:02d}"
    return f"{lunar.getYear():04d}-{label}-{lunar.getDay():02d}"


def lunar_at(moment: datetime) -> Lunar:
    return Solar.fromYmdHms(
        moment.year, moment.month, moment.day, moment.hour, moment.minute, 0
    ).getLunar()


def eight_char(moment: datetime, sect: int) -> tuple[str, str, str, str]:
    chart = lunar_at(moment).getEightChar()
    chart.setSect(sect)
    if chart.getSect() != sect:
        raise SystemExit("EightChar.setSect did not take effect")
    return chart.getYear(), chart.getMonth(), chart.getDay(), chart.getTime()


@dataclass(frozen=True, slots=True)
class Case:
    case_id: str
    material_ref: str
    moment: datetime
    settings: tuple[str, str] = DEFAULT
    time_known: bool = True
    pillars: str = "all"  # "all" or "year_month" (window candidates)


def is_late_zi(moment: datetime) -> bool:
    return moment.hour == 23


def evaluate(case: Case) -> tuple[object, ...]:
    notes: list[str] = []
    moment = case.moment
    lunar = lunar_at(moment)
    lunar_date = lunar_text(lunar)
    if not case.time_known:
        # Date only: same values at 00:00 and 23:59 with sect=2 (no late-zi advance,
        # the grade C convention that day D keeps its own day pillar).
        start = eight_char(moment.replace(hour=0, minute=0), 2)[:3]
        end = eight_char(moment.replace(hour=23, minute=59), 2)[:3]
        if start != end:
            raise SystemExit(f"{case.case_id}: pillars change within the day")
        notes.append("date only: year/month/day equal at 00:00 and 23:59 (sect=2)")
        year_pillar, month_pillar, day_pillar = start
        return (
            case.case_id,
            case.material_ref,
            moment.date().isoformat(),
            settings_text(case.settings),
            year_pillar,
            lunar.getYearInGanZhi(),
            month_pillar,
            day_pillar,
            "",
            lunar_date,
            lunar_date,
            "; ".join(notes),
        )

    day_sect, hour_sect = sects(case.settings)
    year_pillar, month_pillar, day_pillar, hour_by_day_sect = eight_char(
        moment, day_sect
    )
    if hour_sect is None:
        hour_pillar = NOT_COVERED
        notes.append(
            "hour_pillar not_covered: setting not expressible by lunar_python sect "
            "(R-13 寿星語意 2)"
        )
    elif hour_sect == day_sect:
        hour_pillar = hour_by_day_sect
    else:
        hour_pillar = eight_char(moment, hour_sect)[3]
    if not is_late_zi(moment):
        other = eight_char(moment, 2 if day_sect == 1 else 1)
        if other != (year_pillar, month_pillar, day_pillar, hour_by_day_sect):
            raise SystemExit(f"{case.case_id}: sect changes a non-late-zi result")

    lunar_year_pillar = lunar.getYearInGanZhi()
    effective = lunar_date
    window_candidate = case.pillars == "year_month"
    if not window_candidate and is_late_zi(moment) and case.settings[0] == ADVANCE:
        effective = NOT_COVERED
        notes.append(
            "effective_lunar_date not_covered: no lunar_python API for the late-zi "
            "advanced lunar date (R-13 寿星語意 3)"
        )
        next_day = lunar_at((moment + timedelta(days=1)).replace(hour=0, minute=0))
        if next_day.getYearInGanZhi() != lunar_year_pillar:
            lunar_year_pillar = NOT_COVERED
            notes.append(
                "year_pillar_lunar_new_year not_covered: civil date and next day are "
                "in different lunar years; getYearInGanZhi()/getYearInGanZhiExact() "
                "MUST NOT stand in (R-13 寿星語意 3)"
            )
    if window_candidate:
        # Grade D -> grade C rules: only the year / month candidates at the window
        # ends are recorded; day, hour and effective lunar date are not part of it.
        day_pillar = hour_pillar = effective = ""
        notes.append("window candidate: year/month pillars only")
    return (
        case.case_id,
        case.material_ref,
        moment.isoformat(timespec="minutes"),
        settings_text(case.settings),
        year_pillar,
        lunar_year_pillar,
        month_pillar,
        day_pillar,
        hour_pillar,
        lunar_date,
        effective,
        "; ".join(notes),
    )


@dataclass(frozen=True, slots=True)
class Jie:
    name: str
    moment: datetime  # UTC+8 civil, whole seconds as published by lunar_python

    @property
    def ambiguous(self) -> bool:
        return abs(self.moment.second - 30) <= AMBIGUITY_THRESHOLD_S


def jie_of_year(year: int) -> Iterator[Jie]:
    table = Solar.fromYmd(year, 6, 1).getLunar().getJieQiTable()
    for name in JIE_NAMES:
        solar = table[name]
        yield Jie(
            name,
            datetime(
                solar.getYear(),
                solar.getMonth(),
                solar.getDay(),
                solar.getHour(),
                solar.getMinute(),
                solar.getSecond(),
                tzinfo=UTC8,
            ),
        )


def eligible(jie: Jie, window_start: datetime, window_end: datetime) -> bool:
    year = jie.moment.year
    return (
        not jie.ambiguous
        and year not in TAIWAN_DST_YEARS
        and not 1937 <= year <= 1945
        and window_start + WINDOW_MARGIN <= jie.moment <= window_end - WINDOW_MARGIN
    )


def pick_jie_in_chen() -> Jie:
    """First jie from 2000 on inside 辰時 07:00-08:59, >= 2 min from both ends."""
    for year in range(2000, 2101):
        for jie in jie_of_year(year):
            day = jie.moment.replace(hour=0, minute=0, second=0)
            if eligible(jie, day.replace(hour=7), day.replace(hour=8, minute=59)):
                return jie
    raise SystemExit("no jie inside 辰時 found")


def pick_jie_day_2024() -> Jie:
    """First 2024 jie after lichun that is >= 2 min from 00:00 and 23:59."""
    for jie in jie_of_year(2024):
        if jie.name in ("小寒", "立春"):
            continue
        day = jie.moment.replace(hour=0, minute=0, second=0)
        if eligible(jie, day, day.replace(hour=23, minute=59)):
            return jie
    raise SystemExit("no eligible 2024 jie day")


def has_term_on(day: date) -> bool:
    return bool(Solar.fromYmd(day.year, day.month, day.day).getLunar().getJieQi())


def at(year: int, month: int, day: int, hour: int = 0, minute: int = 0) -> datetime:
    return datetime(year, month, day, hour, minute, tzinfo=UTC8)


def build_cases() -> tuple[list[Case], dict[str, object]]:
    s19 = f"{BAZI_REF} §19 案例"
    cases = [
        Case("bazi_s19_c1", f"{s19} 1", at(1990, 5, 15, 10, 30)),
        Case("bazi_s19_c2", f"{s19} 2", at(2024, 2, 10, 0, 30)),
        Case("bazi_s19_c3", f"{s19} 3; spec US2 #1", at(2024, 2, 10, 23, 30)),
        Case("bazi_s19_c4", f"{s19} 4 (v2.1.1 勘誤); spec US2 #1", at(2024, 2, 3, 12)),
        Case("bazi_s19_c5", f"{s19} 5", at(2024, 2, 4, 17)),
        Case("bazi_s19_c6", f"{s19} 6", at(2000, 1, 1, 12)),
        Case(
            "lifa_s8_1_azhe",
            f"{LIFA_REF} §8.1; spec US3 #1",
            at(1996, 6, 18),
            time_known=False,
        ),
        Case("lifa_s8_2_1600", f"{LIFA_REF} §8.2; spec US3 #2", at(2024, 2, 4, 16)),
        Case("lifa_s8_2_1700", f"{LIFA_REF} §8.2; spec US3 #2", at(2024, 2, 4, 17)),
        Case("lifa_s8_3", f"{LIFA_REF} §8.3; spec US2 #6", at(2025, 1, 30, 12)),
        Case("us2_2_1949", "spec US2 #2", at(1949, 10, 1, 12)),
        Case("us2_2_2000", "spec US2 #2", at(2000, 1, 1, 12)),
        Case(
            "us2_3_no_advance",
            "spec US2 #3",
            at(2024, 2, 10, 23, 30),
            (NO_ADVANCE, FOLLOW),
        ),
        Case(
            "us2_3_no_advance_next_day",
            "spec US2 #3",
            at(2024, 2, 10, 23, 30),
            (NO_ADVANCE, NEXT_DAY),
        ),
        Case(
            "us2_6_lny_after_lichun",
            "spec US2 #6; Clarifications 2026-12-14",
            at(2024, 2, 5, 12),
        ),
    ]
    six_times_day = date(2024, 6, 18)
    next_day = six_times_day + timedelta(days=1)
    if has_term_on(six_times_day) or has_term_on(next_day):
        raise SystemExit("§11.3 days must not carry a solar term")
    for label, day, hour, minute in (
        ("2259", six_times_day, 22, 59),
        ("2300", six_times_day, 23, 0),
        ("2359", six_times_day, 23, 59),
        ("0000", next_day, 0, 0),
        ("0059", next_day, 0, 59),
        ("0100", next_day, 1, 0),
    ):
        cases.append(
            Case(
                f"us2_4_{label}",
                f"{LIFA_REF} §11.3; spec US2 #4",
                at(day.year, day.month, day.day, hour, minute),
            )
        )
    cases += [
        Case(
            "edge_leap_2024_02_29",
            "spec Edge Cases 閏年 2 月 29 日",
            at(2024, 2, 29, 12),
        ),
        Case(
            "edge_leap_2000_02_29",
            "spec Edge Cases 閏年 2 月 29 日",
            at(2000, 2, 29, 12),
        ),
        Case(
            "edge_1900_01_01",
            "spec Edge Cases 超出支援年份（1900 年立春之前）",
            at(1900, 1, 1, 12),
        ),
        Case(
            "edge_2100_12_31_2330",
            "spec Edge Cases 超出支援年份（2100-12-31 23:30 晚子時進日）",
            at(2100, 12, 31, 23, 30),
        ),
        Case(
            "edge_chuxi_2024_02_09_2330",
            "spec Edge Cases 除夕晚子時進一日",
            at(2024, 2, 9, 23, 30),
        ),
    ]

    chen = pick_jie_in_chen()
    chen_day = chen.moment.date()
    quiet_day = date(2024, 6, 18)
    if has_term_on(quiet_day):
        raise SystemExit("the US3 #3 control day must not carry a solar term")
    jie_day = pick_jie_day_2024()
    lunar_input = Solar.fromYmd(
        jie_day.moment.year, jie_day.moment.month, jie_day.moment.day
    ).getLunar()
    round_trip = Lunar.fromYmd(
        lunar_input.getYear(), lunar_input.getMonth(), lunar_input.getDay()
    ).getSolar()
    if round_trip.toYmd() != jie_day.moment.date().isoformat():
        raise SystemExit("lunar input does not round-trip")
    for suffix, hour, minute in (("start", 7, 0), ("end", 8, 59)):
        cases.append(
            Case(
                f"us3_3_jie_in_chen@{suffix}",
                "spec US3 #3（辰時內有節交接）",
                at(chen_day.year, chen_day.month, chen_day.day, hour, minute),
            )
        )
        cases.append(
            Case(
                f"us3_3_no_jie_chen@{suffix}",
                "spec US3 #3（辰時內沒有節交接）",
                at(quiet_day.year, quiet_day.month, quiet_day.day, hour, minute),
            )
        )
    day = jie_day.moment.date()
    for suffix, hour, minute in (("start", 0, 0), ("end", 23, 59)):
        cases.append(
            Case(
                f"us3_5_jie_day@{suffix}",
                "spec US3 #5（等級 D，節交接日）",
                at(day.year, day.month, day.day, hour, minute),
                pillars="year_month",
            )
        )

    def minutes_between(a: datetime, b: datetime) -> float:
        return round((b - a).total_seconds() / 60.0, 2)

    chen_start = chen.moment.replace(hour=7, minute=0, second=0)
    chen_end = chen.moment.replace(hour=8, minute=59, second=0)
    day_start = jie_day.moment.replace(hour=0, minute=0, second=0)
    day_end = jie_day.moment.replace(hour=23, minute=59, second=0)
    selection: dict[str, object] = {
        "us2_4_six_times": {
            "days": [six_times_day.isoformat(), next_day.isoformat()],
            "reason": "two consecutive ordinary days without any solar term "
            "(lunar_python getJieQi() empty on both), Asia/Taipei, no DST in 2024",
        },
        "us3_3_jie_in_chen": {
            "jie": chen.name,
            "exact_utc8": chen.moment.isoformat(),
            "window": "07:00-08:59 (辰時)",
            "minutes_after_window_start": minutes_between(chen_start, chen.moment),
            "minutes_before_window_end": minutes_between(chen.moment, chen_end),
            "seconds_field": chen.moment.second,
            "reason": "first jie from 2000 on inside 辰時 with >= 2 min to both ends, "
            "|sec - 30| > 5, Asia/Taipei outside DST and 1937-1945",
        },
        "us3_3_no_jie_chen": {
            "day": quiet_day.isoformat(),
            "reason": "no solar term on the day (lunar_python getJieQi() empty); "
            "no DST in 2024",
        },
        "us3_5_jie_day": {
            "jie": jie_day.name,
            "exact_utc8": jie_day.moment.isoformat(),
            "lunar_input": lunar_text(lunar_input),
            "gregorian_from_lunar": round_trip.toYmd(),
            "window": "00:00-23:59 (date only, grade D -> grade C rules)",
            "minutes_after_window_start": minutes_between(day_start, jie_day.moment),
            "minutes_before_window_end": minutes_between(jie_day.moment, day_end),
            "seconds_field": jie_day.moment.second,
            "reason": "first 2024 jie after lichun with >= 2 min to both ends, "
            "|sec - 30| > 5, no DST in 2024",
        },
    }
    return cases, selection


def confirm_semantics() -> dict[str, object]:
    """Re-run the T049a (a)(b)(c) observations on the installed lunar_python."""

    def chart(moment: datetime, sect: int) -> list[str]:
        return list(eight_char(moment, sect))

    lichun = next(j for j in jie_of_year(2024) if j.name == "立春")
    before = lichun.moment.replace(second=0)
    chuxi = lunar_at(at(2024, 2, 9, 23, 30))
    observed: dict[str, object] = {
        "a_lichun_2024_exact_utc8": lichun.moment.isoformat(),
        "a_at_16_27_00_sect1": chart(before, 1),
        "a_at_16_28_00_sect1": chart(before + timedelta(minutes=1), 1),
        "b_2024_02_10_2330_sect1": chart(at(2024, 2, 10, 23, 30), 1),
        "b_2024_02_10_2330_sect2": chart(at(2024, 2, 10, 23, 30), 2),
        "c_chuxi_getYearInGanZhi": chuxi.getYearInGanZhi(),
        "c_chuxi_getYearInGanZhiExact": chuxi.getYearInGanZhiExact(),
        "c_chuxi_lunar_date": lunar_text(chuxi),
        "default_sect_without_setSect": lunar_at(at(2024, 2, 10, 23, 30))
        .getEightChar()
        .getSect(),
    }
    expected = {
        "a_lichun_2024_exact_utc8": "2024-02-04T16:27:07+08:00",
        "a_at_16_27_00_sect1": ["癸卯", "乙丑", "戊戌", "庚申"],
        "b_2024_02_10_2330_sect1": ["甲辰", "丙寅", "乙巳", "丙子"],
        "b_2024_02_10_2330_sect2": ["甲辰", "丙寅", "甲辰", "丙子"],
        "c_chuxi_getYearInGanZhi": "癸卯",
        "c_chuxi_getYearInGanZhiExact": "甲辰",
    }
    mismatched = {key for key, value in expected.items() if observed[key] != value}
    if mismatched:
        raise SystemExit(f"寿星 semantics differ from R-13 on {sorted(mismatched)}")
    return observed


def front_matter_version(path: Path) -> str | None:
    text = path.read_text(encoding="utf-8")
    match = re.match(r"---\r?\n(.*?)\r?\n---", text, re.DOTALL)
    if match is None:
        return None
    found = re.search(r"^version:\s*(\S+)\s*$", match.group(1), re.MULTILINE)
    return found.group(1) if found else None


def material_record(path: Path, sections: list[str]) -> dict[str, object]:
    return {
        "file": path.relative_to(prov.REPO_ROOT).as_posix(),
        "version": front_matter_version(path),
        "git_blob_sha1": prov.git_blob_sha1(path),
        "sections": sections,
    }


def main() -> None:
    semantics = confirm_semantics()
    cases, selection = build_cases()
    rows = [evaluate(case) for case in cases]
    count = prov.write_csv(FIXTURE, HEADER, rows)
    not_covered = [
        f"{row[0]}:{HEADER[index]}"
        for row in rows
        for index, cell in enumerate(row)
        if cell == NOT_COVERED
    ]
    prov.write_provenance(
        FIXTURE,
        source="寿星万年历 via lunar_python EightChar / Lunar (explicit sect)",
        urls=[
            "https://pypi.org/project/lunar_python/",
            "https://github.com/6tail/lunar-python",
        ],
        query_params={
            "package": "lunar_python",
            "package_version": version("lunar_python"),
            "api": "Solar.fromYmdHms(...).getLunar().getEightChar(); setSect(1|2); "
            "getYear/getMonth/getDay/getTime; Lunar.getYearInGanZhi(); "
            "Lunar.getYear/getMonth/getDay",
            "input": "UTC+8 civil time (Asia/Taipei standard time), seconds = 0",
        },
        retrieved_at=prov.utc_now_iso(),
        raw_files=[],
        script=prov.script_identity(Path(__file__), SCRIPT_VERSION),
        time_scale="UTC+8 civil input; solar terms per lunar_python's own UT",
        rounding="none (pillars and lunar dates); solar terms compared at exact "
        "seconds by lunar_python",
        license_=(
            "lunar_python: MIT (6tail). Upstream 寿星万年历 (许剑伟) has no explicit "
            "license (R-13 licensing risk). Only derived pillar labels are committed."
        ),
        attribution=(
            "Sexagenary pillars computed with lunar_python (https://github.com/6tail/"
            "lunar-python, MIT) implementing 寿星万年历 by 许剑伟."
        ),
        row_count=count,
        extra={
            "materials": [
                material_record(BAZI, ["§19 案例 1-6"]),
                material_record(LIFA, ["§8.1", "§8.2", "§8.3", "§11.3"]),
                material_record(
                    SPEC,
                    [
                        "US2 #1-#4, #6",
                        "US3 #1-#3, #5",
                        "Edge Cases",
                        "Clarifications 2026-12-14",
                    ],
                ),
            ],
            "shouxing_semantics_observed": semantics,
            "sect_mapping": {
                "advance+follow_day_pillar": "sect=1",
                "advance+next_day": "sect=1",
                "no_advance+next_day": "sect=2",
                "no_advance+follow_day_pillar": "day sect=2; hour not_covered",
                "no_advance+original_day": "day sect=2; hour not_covered",
                "advance+original_day": "day sect=1; hour not_covered",
            },
            "case_selection": selection,
            "not_covered": not_covered,
            "columns": {
                "local_datetime": "UTC+8 civil input; date only if the time is unknown",
                "settings": "late-zi settings; year boundary: both year pillars given",
                "year_pillar_lichun": "EightChar.getYear() (exact lichun)",
                "year_pillar_lunar_new_year": "Lunar.getYearInGanZhi() of the civil "
                "date (see not_covered rule)",
                "lunar_date": "lunar date of the civil date, YYYY-MM-DD, leap month as "
                "YYYY-LMM-DD",
                "effective_lunar_date": "lunar date after late-zi handling",
                "@start/@end": "window candidates evaluated at the window ends",
            },
        },
    )
    print(f"wrote {FIXTURE.name}: {count} rows; not_covered: {not_covered}")


if __name__ == "__main__":
    main()
