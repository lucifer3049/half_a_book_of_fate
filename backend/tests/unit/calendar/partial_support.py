"""Shared helpers of the User Story 3 tests (tasks T115–T119).

Request builders for grades A–D, a synthetic service (`fakes.py`), an independent
synthetic month table (built with `build_lunar_months` + `LunarCalendar`, never with
the service under test), literal sexagenary labels and lookups of flags and
limitations by code. Expected values stay literal in the tests themselves.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC, date, datetime, timedelta
from typing import Final

from hbof.calendar import (
    BirthMomentInput,
    BoundaryFlag,
    BoundaryFlagCode,
    CalendarResult,
    CalendarRuleSettingsInput,
    CalendarService,
    GanZhi,
    GregorianDateParts,
    Limitation,
    LimitationCode,
    LunarDateParts,
    MinuteTime,
    ShichenTime,
    UnknownTime,
)
from hbof.calendar.application.service import (
    AstronomicalEventsProvider,
    CalendarTables,
    RuleFacts,
)
from hbof.calendar.domain.lunar_builder import PrincipalTermInstant, build_lunar_months
from hbof.calendar.domain.lunar_calendar import LunarCalendar
from tests.unit.calendar.fakes import (
    SyntheticEventsProvider,
    synthetic_new_moons,
    synthetic_solar_terms,
)

STEMS: Final = "甲乙丙丁戊己庚辛壬癸"
BRANCHES: Final = "子丑寅卯辰巳午未申酉戌亥"
SIXTY: Final = (
    "甲子 乙丑 丙寅 丁卯 戊辰 己巳 庚午 辛未 壬申 癸酉 "
    "甲戌 乙亥 丙子 丁丑 戊寅 己卯 庚辰 辛巳 壬午 癸未 "
    "甲申 乙酉 丙戌 丁亥 戊子 己丑 庚寅 辛卯 壬辰 癸巳 "
    "甲午 乙未 丙申 丁酉 戊戌 己亥 庚子 辛丑 壬寅 癸卯 "
    "甲辰 乙巳 丙午 丁未 戊申 己酉 庚戌 辛亥 壬子 癸丑 "
    "甲寅 乙卯 丙辰 丁巳 戊午 己未 庚申 辛酉 壬戌 癸亥"
).split()

type Settings = CalendarRuleSettingsInput | Mapping[str, object] | None

NO_ADVANCE: Final[Mapping[str, object]] = {"late_zi_day": "no_advance"}


def gz(label: str) -> GanZhi:
    """A literal sexagenary pair, e.g. `gz("甲寅")` (index 50)."""
    return GanZhi(
        stem=STEMS.index(label[0]),
        branch=BRANCHES.index(label[1]),
        index=SIXTY.index(label),
    )


def utc(text: str) -> datetime:
    """`YYYY-MM-DDTHH:MM` as an aware UTC instant."""
    return datetime.fromisoformat(text).replace(tzinfo=UTC)


def synthetic_service(
    provider: AstronomicalEventsProvider | None = None,
) -> CalendarService:
    return CalendarService(
        tables=CalendarTables(provider or SyntheticEventsProvider()),
        rule_facts=RuleFacts(
            tzdb_version="2026f",
            ephemeris_sha256="0" * 64,
            astronomy_engine="synthetic",
            lunar_override_table_version="test.0",
        ),
    )


def reference_synthetic_calendar(
    first_year: int, last_year: int, *, shift: timedelta = timedelta(0)
) -> LunarCalendar:
    """The synthetic month table of `first_year … last_year`, built without the service.

    Same synthetic events as `SyntheticEventsProvider` (solar terms moved by `shift`,
    as in `AnchoredEventsProvider`), assembled by the lunar builder verified in tasks
    T053–T059.
    """
    terms = [
        PrincipalTermInstant(
            longitude_deg=t.longitude_deg, instant_utc=t.instant_utc + shift
        )
        for year in range(first_year - 1, last_year + 2)
        for t in synthetic_solar_terms(year)
        if t.longitude_deg % 30 == 0
    ]
    first, last = terms[11].instant_utc, terms[-1].instant_utc  # 冬至 of both ends
    moons = synthetic_new_moons(first - timedelta(days=40), last + timedelta(days=40))
    return LunarCalendar(
        build_lunar_months(new_moons_utc=moons, principal_terms=terms[11:])
    )


def _gregorian(day: date | str) -> GregorianDateParts:
    civil = date.fromisoformat(day) if isinstance(day, str) else day
    return GregorianDateParts(civil.year, civil.month, civil.day)


def minute_input(
    day: date | str,
    hour: int,
    minute: int,
    zone: str = "Asia/Taipei",
    settings: Settings = None,
    *,
    occurrence: str | None = None,
    longitude: float | None = None,
) -> BirthMomentInput:
    """Grade A: Gregorian date + minute."""
    return BirthMomentInput(
        calendar="gregorian",
        gregorian_date=_gregorian(day),
        time=MinuteTime(hour=hour, minute=minute),
        timezone=zone,
        settings=settings,
        occurrence=occurrence,
        longitude=longitude,
    )


def shichen_input(
    day: date | str,
    branch: int,
    zi_part: str | None = None,
    zone: str = "Asia/Taipei",
    settings: Settings = None,
    *,
    occurrence: str | None = None,
    longitude: float | None = None,
) -> BirthMomentInput:
    """Grade B: Gregorian date + shichen (clock time)."""
    return BirthMomentInput(
        calendar="gregorian",
        gregorian_date=_gregorian(day),
        time=ShichenTime(branch=branch, zi_part=zi_part),
        timezone=zone,
        settings=settings,
        occurrence=occurrence,
        longitude=longitude,
    )


def unknown_input(
    day: date | str,
    zone: str = "Asia/Taipei",
    settings: Settings = None,
    *,
    occurrence: str | None = None,
    longitude: float | None = None,
) -> BirthMomentInput:
    """Grade C: Gregorian date, time unknown."""
    return BirthMomentInput(
        calendar="gregorian",
        gregorian_date=_gregorian(day),
        time=UnknownTime(),
        timezone=zone,
        settings=settings,
        occurrence=occurrence,
        longitude=longitude,
    )


def lunar_unknown_input(
    year: int,
    month: int,
    day: int,
    *,
    leap: bool = False,
    zone: str = "Asia/Taipei",
    settings: Settings = None,
) -> BirthMomentInput:
    """Grade D: lunar date, time unknown."""
    return BirthMomentInput(
        calendar="lunar",
        lunar_date=LunarDateParts(year, month, leap, day),
        time=UnknownTime(),
        timezone=zone,
        settings=settings,
    )


def flag(result: CalendarResult, code: BoundaryFlagCode) -> BoundaryFlag | None:
    found = [item for item in result.boundary_flags if item.code is code]
    assert len(found) <= 1, f"{code} listed twice"
    return found[0] if found else None


def flag_codes(result: CalendarResult) -> list[BoundaryFlagCode]:
    return [item.code for item in result.boundary_flags]


def limitation(result: CalendarResult, code: LimitationCode) -> Limitation | None:
    found = [item for item in result.limitations if item.code is code]
    assert len(found) <= 1, f"{code} listed twice"
    return found[0] if found else None


def limitation_codes(result: CalendarResult) -> list[LimitationCode]:
    return [item.code for item in result.limitations]
