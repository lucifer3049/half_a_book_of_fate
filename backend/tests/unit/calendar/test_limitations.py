"""T118: limitations, `is_partial` and `undetermined_fields` (US3).

FR-022, FR-024; data-model §1.5, §2.4, §2.14; plan R12, R14; research R-10, R-11.

Synthetic events; windows and dates as derived in T115 (`test_data_quality.py`).
`LATE_ZI_ADVANCE_POSSIBLE` appears only for grades C/D with `advance` when the
standard-time window holds the input day's 23:00–24:00:

- 1996-06-18 (no DST): standard window = the civil day → yes.
- 1979-09-30 Taipei: standard 09-29 23:00 … 09-30 23:59 → yes.
- 1945-09-21 Taipei: standard times all on 09-21 (00:00–00:59 twice) → yes.
- St_Johns 2010-11-06: standard 11-05 23:00 … 11-06 22:59 and 11-06 23:01–23:59 → yes;
  2010-11-07: standard 11-06 23:00 (one minute) and 11-07 00:00–23:59 → yes.
- 1979-08-15 Taipei: standard 08-14 23:00 … 08-15 22:59 → no; 1979-07-01: standard
  07-01 00:00 … 22:59 → no.

`affected_fields` of the limitations the design documents leave open (owner decision
recorded in tasks T123/T126): the result fields made null by the limitation —
`HOUR_UNKNOWN` / `HOUR_AMBIGUOUS_UNDER_DST` → shichen and hour pillar,
`TRANSITION_WITHIN_WINDOW` → the fields the candidates replace,
`TRUE_SOLAR_TIME_NOT_APPLIED` → `true_solar_time`, `MINUTE_UNKNOWN` →
`shichen.judgment_local`, `LATE_ZI_ADVANCE_POSSIBLE` → the effective-date fields that
would move to the next day, `HISTORICAL_TZ_DATA_BASIS` → `moment`.
"""

from __future__ import annotations

from datetime import date
from typing import Final

import pytest

from hbof.calendar import (
    BirthMomentInput,
    CalendarError,
    CalendarErrorCode,
    CalendarResult,
    CalendarService,
    LimitationCode,
)
from hbof.calendar.domain.models import TrueSolarTimeNotAppliedReason
from tests.unit.calendar.fakes import AnchoredEventsProvider
from tests.unit.calendar.partial_support import (
    NO_ADVANCE,
    limitation,
    limitation_codes,
    lunar_unknown_input,
    minute_input,
    reference_synthetic_calendar,
    shichen_input,
    synthetic_service,
    unknown_input,
    utc,
)

HOUR_UNKNOWN: Final = LimitationCode.HOUR_UNKNOWN
MINUTE_UNKNOWN: Final = LimitationCode.MINUTE_UNKNOWN
LATE_ZI_POSSIBLE: Final = LimitationCode.LATE_ZI_ADVANCE_POSSIBLE
TRANSITION: Final = LimitationCode.TRANSITION_WITHIN_WINDOW
TST_NOT_APPLIED: Final = LimitationCode.TRUE_SOLAR_TIME_NOT_APPLIED
HOUR_AMBIGUOUS: Final = LimitationCode.HOUR_AMBIGUOUS_UNDER_DST
DATE_AMBIGUOUS: Final = LimitationCode.DATE_AMBIGUOUS_UNDER_DST
HISTORICAL: Final = LimitationCode.HISTORICAL_TZ_DATA_BASIS

FIVE_DATE_FIELDS: Final = (
    "judgment_date",
    "effective_date",
    "day_pillar",
    "lunar_date_original",
    "lunar_date_effective",
)


@pytest.fixture(scope="module")
def service() -> CalendarService:
    return synthetic_service()


def _resolve(service: CalendarService, inp: BirthMomentInput) -> CalendarResult:
    result = service.resolve_birth_moment(inp)
    _assert_null_fields_are_listed(result)
    return result


def _value(result: CalendarResult, path: str) -> object:
    value: object = result
    for part in path.split("."):
        value = getattr(value, part)
    return value


def _assert_null_fields_are_listed(result: CalendarResult) -> None:
    """Every DATE_AMBIGUOUS_UNDER_DST field is null and listed as undetermined."""
    ambiguous = limitation(result, DATE_AMBIGUOUS)
    if ambiguous is None:
        return
    assert ambiguous.affected_fields
    for name in ambiguous.affected_fields:
        assert _value(result, name) is None, name
        assert name in result.undetermined_fields, name
    assert result.is_partial is True


# --- Grade limitations ----------------------------------------------------------------


def test_hour_unknown_for_grades_c_and_d(service: CalendarService) -> None:
    grade_c = _resolve(service, unknown_input("1996-06-18"))
    hour = limitation(grade_c, HOUR_UNKNOWN)
    assert hour is not None
    assert hour.affected_fields == ("shichen", "hour_pillar")
    assert MINUTE_UNKNOWN not in limitation_codes(grade_c)
    lunar = reference_synthetic_calendar(1996, 1996).to_lunar(date(1996, 6, 18))
    grade_d = _resolve(
        service, lunar_unknown_input(lunar.lunar_year, lunar.month, lunar.day)
    )
    assert HOUR_UNKNOWN in limitation_codes(grade_d)


def test_minute_unknown_for_grade_b(service: CalendarService) -> None:
    grade_b = _resolve(service, shichen_input("2024-06-18", 4))
    minute = limitation(grade_b, MINUTE_UNKNOWN)
    assert minute is not None
    assert minute.affected_fields == ("shichen.judgment_local",)
    assert HOUR_UNKNOWN not in limitation_codes(grade_b)
    grade_a = _resolve(service, minute_input("2024-06-18", 8, 0))
    assert grade_a.limitations == ()


def test_transition_within_window() -> None:
    lichun = synthetic_service(
        AnchoredEventsProvider(year=2024, term_index=2, instant=utc("2024-02-04T08:27"))
    )
    result = _resolve(lichun, unknown_input("2024-02-04"))
    transition = limitation(result, TRANSITION)
    assert transition is not None
    assert transition.affected_fields == (
        "jie_interval",
        "is_after_lichun",
        "year_pillar",
        "year_pillar_by_boundary.lichun",
        "month_pillar",
    )
    jingzhe = synthetic_service(
        AnchoredEventsProvider(year=2024, term_index=4, instant=utc("2024-03-05T02:23"))
    )
    result = _resolve(jingzhe, unknown_input("2024-03-05"))
    transition = limitation(result, TRANSITION)
    assert transition is not None
    assert transition.affected_fields == ("jie_interval", "month_pillar")


# --- LATE_ZI_ADVANCE_POSSIBLE (plan R12, data-model §1.5) -----------------------------


@pytest.mark.parametrize(
    ("day", "zone"),
    [
        ("1996-06-18", "Asia/Taipei"),
        ("1979-09-30", "Asia/Taipei"),
        ("1945-09-21", "Asia/Taipei"),
        ("2010-11-06", "America/St_Johns"),
        ("2010-11-07", "America/St_Johns"),
    ],
)
def test_late_zi_advance_possible_appears(
    service: CalendarService, day: str, zone: str
) -> None:
    result = _resolve(service, unknown_input(day, zone=zone))
    possible = limitation(result, LATE_ZI_POSSIBLE)
    assert possible is not None
    assert possible.affected_fields == (
        "effective_date",
        "day_pillar",
        "lunar_date_effective",
    )


@pytest.mark.parametrize(
    "inp",
    [
        unknown_input("1979-08-15"),
        unknown_input("1979-07-01"),
        unknown_input("1996-06-18", settings=NO_ADVANCE),
        unknown_input("1979-09-30", settings=NO_ADVANCE),
        shichen_input("1996-06-18", 0, "late"),
        shichen_input("1996-06-18", 6),
    ],
    ids=[
        "dst-day",
        "dst-start-day",
        "no_advance",
        "no_advance-dst-end",
        "grade-b-late-zi",
        "grade-b",
    ],
)
def test_late_zi_advance_possible_absent(
    service: CalendarService, inp: BirthMomentInput
) -> None:
    assert LATE_ZI_POSSIBLE not in limitation_codes(_resolve(service, inp))


# --- DATE_AMBIGUOUS_UNDER_DST (plan R12, data-model §1.5, §2.14) ----------------------


@pytest.mark.parametrize(
    "inp, fields",
    [
        (unknown_input("1979-08-15"), ("judgment_date", "lunar_date_original")),
        (unknown_input("1979-08-15", settings=NO_ADVANCE), FIVE_DATE_FIELDS),
        (
            shichen_input("1979-09-30", 0, "late"),
            ("effective_date", "day_pillar", "lunar_date_effective"),
        ),
        (unknown_input("1979-09-30"), ("judgment_date", "lunar_date_original")),
        (unknown_input("1979-09-30", settings=NO_ADVANCE), FIVE_DATE_FIELDS),
        (
            unknown_input("2010-11-06", zone="America/St_Johns"),
            ("judgment_date", "lunar_date_original"),
        ),
        (
            unknown_input("2010-11-06", zone="America/St_Johns", settings=NO_ADVANCE),
            FIVE_DATE_FIELDS,
        ),
        (
            unknown_input("2010-11-07", zone="America/St_Johns"),
            ("judgment_date", "lunar_date_original"),
        ),
        (
            unknown_input("2010-11-07", zone="America/St_Johns", settings=NO_ADVANCE),
            FIVE_DATE_FIELDS,
        ),
    ],
    ids=[
        "a",
        "b",
        "e-advance",
        "f-advance",
        "f-no_advance",
        "st_johns-06",
        "st_johns-06-no_advance",
        "st_johns-07",
        "st_johns-07-no_advance",
    ],
)
def test_date_ambiguous_under_dst(
    service: CalendarService, inp: BirthMomentInput, fields: tuple[str, ...]
) -> None:
    result = _resolve(service, inp)
    ambiguous = limitation(result, DATE_AMBIGUOUS)
    assert ambiguous is not None
    assert ambiguous.affected_fields == fields
    assert result.is_partial is True


@pytest.mark.parametrize(
    "inp",
    [
        shichen_input("1979-08-15", 0, "early"),
        shichen_input("1979-08-15", 0, "late"),
        unknown_input("1979-07-01"),
        unknown_input("1945-09-21"),
        unknown_input("1996-06-18"),
        minute_input("1979-08-15", 7, 30),
    ],
    ids=["c", "d", "dst-start-day", "1945", "no-dst", "grade-a"],
)
def test_date_ambiguous_absent(service: CalendarService, inp: BirthMomentInput) -> None:
    assert DATE_AMBIGUOUS not in limitation_codes(_resolve(service, inp))


# --- HISTORICAL_TZ_DATA_BASIS ---------------------------------------------------------


@pytest.mark.parametrize(
    ("inp", "present"),
    [
        (minute_input("1969-12-31", 12, 0, zone="America/New_York"), True),
        (unknown_input("1960-06-18", zone="America/New_York"), True),
        (minute_input("1970-01-01", 12, 0, zone="America/New_York"), False),
        (minute_input("1969-12-31", 12, 0), False),
        (unknown_input("1945-09-21"), False),
    ],
    ids=[
        "1969-new-york",
        "1960-grade-c",
        "1970-new-york",
        "1969-taipei",
        "1945-taipei",
    ],
)
def test_historical_tz_data_basis(
    service: CalendarService, inp: BirthMomentInput, present: bool
) -> None:
    historical = limitation(_resolve(service, inp), HISTORICAL)
    assert (historical is not None) is present
    if historical is not None:
        assert historical.affected_fields == ("moment",)


# --- True solar time on grades B, C, D (FR-022, data-model §2.4) ----------------------


@pytest.mark.parametrize(
    "inp",
    [
        shichen_input(
            "2024-06-18", 4, settings={"true_solar_time": "on"}, longitude=121.5
        ),
        unknown_input(
            "2024-06-18", settings={"true_solar_time": "on"}, longitude=121.5
        ),
        unknown_input("2024-06-18", settings={"true_solar_time": "on"}),
    ],
    ids=["grade-b", "grade-c", "grade-c-no-longitude"],
)
def test_true_solar_time_not_applied(
    service: CalendarService, inp: BirthMomentInput
) -> None:
    result = _resolve(service, inp)
    correction = result.true_solar_time
    assert correction.applied is False
    assert correction.not_applied_reason is (
        TrueSolarTimeNotAppliedReason.PRECISION_INSUFFICIENT
    )
    assert correction.longitude == inp.longitude
    assert correction.corrected_local is None
    assert correction.total_correction_seconds is None
    not_applied = limitation(result, TST_NOT_APPLIED)
    assert not_applied is not None
    assert not_applied.affected_fields == ("true_solar_time",)


def test_true_solar_time_off_has_no_limitation(service: CalendarService) -> None:
    result = _resolve(service, unknown_input("2024-06-18", longitude=121.5))
    assert TST_NOT_APPLIED not in limitation_codes(result)
    assert result.true_solar_time.not_applied_reason is None


def test_invalid_longitude_still_errors_on_windows(service: CalendarService) -> None:
    with pytest.raises(CalendarError) as caught:
        service.resolve_birth_moment(
            unknown_input(
                "2024-06-18", settings={"true_solar_time": "on"}, longitude=200.0
            )
        )
    assert caught.value.code is CalendarErrorCode.LONGITUDE_INVALID


# --- is_partial and undetermined_fields -----------------------------------------------


def test_partial_flags(service: CalendarService) -> None:
    grade_c = _resolve(service, unknown_input("1996-06-18"))
    assert grade_c.is_partial is True
    assert grade_c.undetermined_fields == ("hour_pillar", "shichen")

    dst = _resolve(service, unknown_input("1979-08-15", settings=NO_ADVANCE))
    assert dst.undetermined_fields == (
        "day_pillar",
        "effective_date",
        "hour_pillar",
        "judgment_date",
        "lunar_date_effective",
        "lunar_date_original",
        "shichen",
    )

    hour_ambiguous = _resolve(service, shichen_input("1979-08-15", 4))
    assert hour_ambiguous.is_partial is True
    assert hour_ambiguous.undetermined_fields == ("hour_pillar", "shichen")
    assert limitation_codes(hour_ambiguous) == [MINUTE_UNKNOWN, HOUR_AMBIGUOUS]

    determined = _resolve(service, shichen_input("2024-06-18", 4))
    assert determined.is_partial is False
    assert determined.undetermined_fields == ()

    grade_a = _resolve(service, minute_input("2024-06-18", 8, 0))
    assert grade_a.is_partial is False
    assert grade_a.undetermined_fields == ()
