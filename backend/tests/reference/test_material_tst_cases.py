"""T148: true solar time material cases on the real service (US5).

FR-022, FR-023, FR-024, FR-025, FR-031; li-fa-he-xin.md §8.6; data-model §1.4, §2.4;
research R-10, R-12.

- §8.6 longitude corrections are literals of the material table: Taipei 121.6° (zone
  meridian 120°) +6 min, Seoul 127.0° (135°) −32 min, Urumqi 87.6° in
  `Asia/Shanghai` (120°) −130 min; exactly (lon − meridian) × 4 min = +6.4, −32.0,
  −129.6 min (research R-12). Seoul is queried in 2024, a +09:00 period (S-6). All
  three are asked at 2024-03-15 04:00:00Z (local noon, 13:00 in Seoul), a row of the
  independent PyEphem fixture, so the reported equation of time is checked against it
  (≤ 30 s) and the total must be the sum of the two parts.
- US5 #4, invalid longitudes and grades B/C/D with true solar time (FR-022).
- US5 #6: true solar time off with a longitude, and the correction would change the
  shichen → `TRUE_SOLAR_TIME_SENSITIVE`. Taipei 2024-02-15 13:05: +6.4 min and an EoT
  of about −14.1 min (fixture, 2024-02-15) give about 12:57 (午 instead of 未). Urumqi
  2024-03-15 12:00: −129.6 min and about −8.9 min give about 09:41 (巳 instead of 午).
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta
from typing import Final

import pytest

from hbof.calendar import (
    BirthMomentInput,
    BoundaryFlagCode,
    CalendarError,
    CalendarErrorCode,
    CalendarService,
    GregorianDateParts,
    LimitationCode,
    MinuteTime,
    ShichenCode,
    ShichenTime,
    UnknownTime,
)
from hbof.calendar.domain.models import TrueSolarTimeNotAppliedReason
from tests.reference._fixtures import load_rows, parse_utc

TST_ON: Final = {"true_solar_time": "on"}
TOLERANCE_SECONDS: Final = 30.0
TST_SENSITIVE: Final = BoundaryFlagCode.TRUE_SOLAR_TIME_SENSITIVE


def _reference_eot(instant_text: str) -> float:
    rows = [
        r for r in load_rows("equation_of_time.csv") if r["instant_utc"] == instant_text
    ]
    assert len(rows) == 1, instant_text
    return float(rows[0]["eot_seconds"])


def _minute(
    day: str,
    hour: int,
    minute: int,
    zone: str,
    *,
    longitude: float | None,
    settings: dict[str, str] | None = None,
) -> BirthMomentInput:
    civil = datetime.fromisoformat(day)
    return BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(civil.year, civil.month, civil.day),
        time=MinuteTime(hour=hour, minute=minute),
        timezone=zone,
        longitude=longitude,
        settings=settings,
    )


def _error(service: CalendarService, inp: BirthMomentInput) -> CalendarErrorCode:
    with pytest.raises(CalendarError) as caught:
        service.resolve_birth_moment(inp)
    return caught.value.code


# --- §8.6: longitude correction, equation of time and total (US5 #1) -----------------


@pytest.mark.parametrize(
    ("zone", "hour", "longitude", "seconds", "minutes", "material_minutes"),
    [
        pytest.param("Asia/Taipei", 12, 121.6, 384, 6.4, 6, id="taipei"),
        pytest.param("Asia/Seoul", 13, 127.0, -1920, -32.0, -32, id="seoul"),
        pytest.param("Asia/Shanghai", 12, 87.6, -7776, -129.6, -130, id="urumqi"),
    ],
)
def test_us5_1_longitude_corrections_of_the_material(
    calendar_service: CalendarService,
    zone: str,
    hour: int,
    longitude: float,
    seconds: int,
    minutes: float,
    material_minutes: int,
) -> None:
    result = calendar_service.resolve_birth_moment(
        _minute("2024-03-15", hour, 0, zone, longitude=longitude, settings=TST_ON)
    )
    assert result.moment.instant_utc == parse_utc("2024-03-15T04:00:00Z")
    correction = result.true_solar_time
    assert correction.applied is True
    assert correction.longitude == longitude
    assert correction.longitude_correction_seconds == seconds
    assert correction.longitude_correction_minutes == minutes
    assert round(minutes) == material_minutes
    eot = correction.equation_of_time_seconds
    assert eot is not None
    assert abs(eot - _reference_eot("2024-03-15T04:00:00Z")) <= TOLERANCE_SECONDS
    assert correction.total_correction_seconds == seconds + eot
    total_minutes = correction.total_correction_minutes
    assert total_minutes is not None
    # One decimal (data-model §2.4): at most half a tenth of a minute (3 s) away.
    assert abs(round(total_minutes * 10) * 6 - (seconds + eot)) <= 3
    local_standard = result.moment.local_standard
    assert local_standard is not None
    assert correction.corrected_local == local_standard + timedelta(
        seconds=seconds + eot
    )
    assert result.shichen is not None
    assert result.shichen.judgment_local == correction.corrected_local


def test_urumqi_correction_moves_the_shichen_by_more_than_one(
    calendar_service: CalendarService,
) -> None:
    """§8.6: in Urumqi the correction can change the shichen (12:00 → about 09:41)."""
    result = calendar_service.resolve_birth_moment(
        _minute("2024-03-15", 12, 0, "Asia/Shanghai", longitude=87.6, settings=TST_ON)
    )
    assert result.shichen is not None
    assert result.shichen.code is ShichenCode.SI


# --- US5 #4 and invalid longitudes (FR-024, FR-031) -----------------------------------


def test_us5_4_grade_a_without_longitude_is_an_error(
    calendar_service: CalendarService,
) -> None:
    inp = _minute("2024-03-15", 12, 0, "Asia/Taipei", longitude=None, settings=TST_ON)
    assert _error(calendar_service, inp) is CalendarErrorCode.LONGITUDE_REQUIRED


@pytest.mark.parametrize(
    "longitude", [180.5, -181.0, 1000.0, math.nan, math.inf, -math.inf]
)
@pytest.mark.parametrize("settings", [None, TST_ON], ids=["off", "on"])
def test_invalid_longitude(
    calendar_service: CalendarService,
    longitude: float,
    settings: dict[str, str] | None,
) -> None:
    inp = _minute(
        "2024-03-15", 12, 0, "Asia/Taipei", longitude=longitude, settings=settings
    )
    assert _error(calendar_service, inp) is CalendarErrorCode.LONGITUDE_INVALID


@pytest.mark.parametrize(
    "time",
    [ShichenTime(branch=6), UnknownTime()],
    ids=["grade-b", "grade-c"],
)
@pytest.mark.parametrize("longitude", [121.6, None], ids=["longitude", "none"])
def test_grades_b_c_never_apply_true_solar_time(
    calendar_service: CalendarService,
    time: ShichenTime | UnknownTime,
    longitude: float | None,
) -> None:
    result = calendar_service.resolve_birth_moment(
        BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(2024, 3, 15),
            time=time,
            timezone="Asia/Taipei",
            longitude=longitude,
            settings=TST_ON,
        )
    )
    correction = result.true_solar_time
    assert correction.applied is False
    assert correction.not_applied_reason is (
        TrueSolarTimeNotAppliedReason.PRECISION_INSUFFICIENT
    )
    assert correction.longitude == longitude
    assert correction.corrected_local is None
    assert LimitationCode.TRUE_SOLAR_TIME_NOT_APPLIED in [
        item.code for item in result.limitations
    ]
    assert TST_SENSITIVE not in [item.code for item in result.boundary_flags]


def test_grade_b_invalid_longitude_still_errors(
    calendar_service: CalendarService,
) -> None:
    inp = BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(2024, 3, 15),
        time=ShichenTime(branch=6),
        timezone="Asia/Taipei",
        longitude=math.nan,
        settings=TST_ON,
    )
    assert _error(calendar_service, inp) is CalendarErrorCode.LONGITUDE_INVALID


# --- US5 #6: TRUE_SOLAR_TIME_SENSITIVE (off, with a longitude) ------------------------


@pytest.mark.parametrize(
    ("day", "hour", "minute", "zone", "longitude", "current", "corrected"),
    [
        pytest.param(
            "2024-02-15",
            13,
            5,
            "Asia/Taipei",
            121.6,
            ShichenCode.WEI,
            ShichenCode.WU,
            id="taipei",
        ),
        pytest.param(
            "2024-03-15",
            12,
            0,
            "Asia/Shanghai",
            87.6,
            ShichenCode.WU,
            ShichenCode.SI,
            id="urumqi",
        ),
    ],
)
def test_us5_6_sensitive_when_the_shichen_would_change(
    calendar_service: CalendarService,
    day: str,
    hour: int,
    minute: int,
    zone: str,
    longitude: float,
    current: ShichenCode,
    corrected: ShichenCode,
) -> None:
    off = calendar_service.resolve_birth_moment(
        _minute(day, hour, minute, zone, longitude=longitude)
    )
    assert off.true_solar_time.applied is False
    assert off.shichen is not None
    assert off.shichen.code is current
    flags = [item for item in off.boundary_flags if item.code is TST_SENSITIVE]
    assert len(flags) == 1
    assert flags[0].affected_fields[:2] == ("shichen", "hour_pillar")
    assert flags[0].related_setting == "true_solar_time"
    on = calendar_service.resolve_birth_moment(
        _minute(day, hour, minute, zone, longitude=longitude, settings=TST_ON)
    )
    assert on.shichen is not None
    assert on.shichen.code is corrected


def test_us5_6_not_sensitive_when_nothing_changes(
    calendar_service: CalendarService,
) -> None:
    """Taipei 2024-03-15 12:00: +6.4 min and about −8.9 min give about 11:57 (午)."""
    result = calendar_service.resolve_birth_moment(
        _minute("2024-03-15", 12, 0, "Asia/Taipei", longitude=121.6)
    )
    assert TST_SENSITIVE not in [item.code for item in result.boundary_flags]


def test_us5_6_no_flag_without_a_longitude(calendar_service: CalendarService) -> None:
    result = calendar_service.resolve_birth_moment(
        _minute("2024-02-15", 13, 5, "Asia/Taipei", longitude=None)
    )
    assert TST_SENSITIVE not in [item.code for item in result.boundary_flags]
