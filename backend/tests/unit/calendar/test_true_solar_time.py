"""T145: true solar time correction (US5; SPEC-005, SPEC-010).

FR-024, FR-025, FR-026, FR-028; data-model §2.4, §2.8; plan R3-05, R3-10; research
R-08 (shichen on the corrected time, seconds included), R-12.

Expected values are literals derived here from the formulas of data-model §2.4, never
from the code under test:

- longitude correction `((round(lon * 240) - standard_offset_s + 43200) % 86400) -
  43200`: Taipei 121.6 / +08:00 → 29184 − 28800 = +384 s; Seoul 127.0 / +09:00 → 30480
  − 32400 = −1920 s; Urumqi 87.6 / +08:00 → 21024 − 28800 = −7776 s; `Pacific/Apia`
  −171.75 / +13:00 → raw −41220 − 46800 = −88020 → (−44820 mod 86400) − 43200 = −1620
  s (not −88020 s = −1467 min); `Pacific/Kiritimati` −157.3 / +14:00 → raw −37752 −
  50400 = −88152 → (−44952 mod 86400) − 43200 = −1752 s.
- `corrected_local = local_standard + longitude correction + EoT`.

Service cases run on synthetic events (`fakes.py`) whose equation of time is a constant
chosen by each test, so the total correction is exact: e.g. Taipei 121.6 (+384 s) with
EoT −804 s gives −420 s = −7 min (13:02 → 12:55). Day pillars are calendar arithmetic:
2024-06-17 壬子, 2024-06-18 癸丑 (test_flags.py: 06-18 癸丑, next day 甲寅).
2024 驚蟄 is anchored at 2024-03-05T08:55Z (16:55 in Taipei) as in test_flags.py:
before it the month is 丙寅, from it 丁卯.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import Final

import pytest

from hbof.calendar import (
    BoundaryFlagCode,
    CalendarResult,
    CalendarService,
    ShichenCode,
    SolarTermCode,
    TrueSolarTimeCorrection,
)
from hbof.calendar.domain.models import JudgmentBasis
from hbof.calendar.domain.true_solar_time import (
    longitude_correction_seconds,
    seconds_to_minutes,
    true_solar_time_applied,
    true_solar_time_not_applied,
)
from tests.unit.calendar.fakes import AnchoredEventsProvider, SyntheticEventsProvider
from tests.unit.calendar.partial_support import (
    NO_ADVANCE,
    flag,
    gz,
    minute_input,
    synthetic_service,
    utc,
)

TST_ON: Final = {"true_solar_time": "on"}
TST_ON_NO_ADVANCE: Final = {"true_solar_time": "on", "late_zi_day": "no_advance"}
TST_SENSITIVE: Final = BoundaryFlagCode.TRUE_SOLAR_TIME_SENSITIVE


def _local(text: str) -> datetime:
    """A naive local reading, e.g. `_local("2024-06-18T12:55")`."""
    return datetime.fromisoformat(text)


def _hours(hours: int, minutes: int = 0) -> timedelta:
    return timedelta(hours=hours, minutes=minutes)


def _service(eot_seconds: int) -> CalendarService:
    return synthetic_service(SyntheticEventsProvider(eot_seconds=eot_seconds))


def _correction(result: CalendarResult) -> TrueSolarTimeCorrection:
    return result.true_solar_time


# --- Longitude correction: 24-hour shortest signed residue (FR-025, SPEC-005) --------


@pytest.mark.parametrize(
    ("longitude", "offset", "expected"),
    [
        pytest.param(121.6, _hours(8), 384, id="taipei"),
        pytest.param(127.0, _hours(9), -1920, id="seoul"),
        pytest.param(87.6, _hours(8), -7776, id="urumqi"),
        pytest.param(-171.75, _hours(13), -1620, id="apia"),
        pytest.param(-157.3, _hours(14), -1752, id="kiritimati"),
        pytest.param(120.0, _hours(8), 0, id="central-meridian"),
        pytest.param(0.0, _hours(0), 0, id="greenwich"),
        pytest.param(180.0, _hours(-12), 0, id="dateline-east-edge"),
        pytest.param(-180.0, _hours(12), 0, id="dateline-west-edge"),
        pytest.param(0.0, _hours(14), 36000, id="utc+14-at-greenwich"),
    ],
)
def test_longitude_correction_is_the_shortest_residue(
    longitude: float, offset: timedelta, expected: int
) -> None:
    value = longitude_correction_seconds(longitude, offset)
    assert value == expected
    assert isinstance(value, int)
    assert not isinstance(value, bool)
    assert -43200 <= value < 43200


@pytest.mark.parametrize(
    ("longitude", "offset"),
    [
        (121.6, _hours(8)),
        (127.0, _hours(9)),
        (87.6, _hours(8)),
        (-74.0, _hours(-5)),
        (-74.0, _hours(-4)),
        (2.35, _hours(1)),
        (77.2, _hours(5, 30)),
        (-0.1, _hours(0)),
    ],
)
def test_regular_zones_equal_instant_plus_longitude_plus_eot(
    longitude: float, offset: timedelta
) -> None:
    """|offset| ≤ 12 h on the same side of the date line: identical to the plain
    `instant_utc + round(lon * 240) s + EoT` (data-model §2.4, FR-025)."""
    instant = datetime(2024, 5, 1, 4, 0, tzinfo=UTC)
    eot = -123
    correction = true_solar_time_applied(
        longitude=longitude,
        standard_offset=offset,
        local_standard=(instant + offset).replace(tzinfo=None),
        equation_of_time_seconds=eot,
    )
    plain = instant + timedelta(seconds=round(longitude * 240) + eot)
    assert correction.corrected_local == plain.replace(tzinfo=None)


def test_applied_correction_lists_every_part() -> None:
    """FR-024: longitude correction, EoT and total, in seconds and minutes."""
    correction = true_solar_time_applied(
        longitude=121.6,
        standard_offset=_hours(8),
        local_standard=_local("2024-06-18T13:02"),
        equation_of_time_seconds=-804,
    )
    assert correction == TrueSolarTimeCorrection(
        applied=True,
        not_applied_reason=None,
        longitude=121.6,
        longitude_correction_seconds=384,
        equation_of_time_seconds=-804,
        total_correction_seconds=-420,
        longitude_correction_minutes=6.4,
        equation_of_time_minutes=-13.4,
        total_correction_minutes=-7.0,
        corrected_local=_local("2024-06-18T12:55"),
    )


@pytest.mark.parametrize(
    ("seconds", "minutes"),
    [
        (384, 6.4),
        (-1620, -27.0),
        (-7776, -129.6),
        (-80, -1.3),
        (-320, -5.3),
        (3, 0.1),
        (-3, -0.1),
        (9, 0.2),
        (2, 0.0),
        (-2, 0.0),
        (0, 0.0),
    ],
)
def test_minutes_have_one_decimal_rounded_half_away_from_zero(
    seconds: int, minutes: float
) -> None:
    value = seconds_to_minutes(seconds)
    assert value == minutes
    assert str(value) != "-0.0"


def test_not_applied_values() -> None:
    """data-model §2.4 'not applied' table (SPEC-010)."""
    assert true_solar_time_not_applied(121.6) == TrueSolarTimeCorrection(
        applied=False,
        not_applied_reason=None,
        longitude=121.6,
        longitude_correction_seconds=None,
        equation_of_time_seconds=None,
        total_correction_seconds=None,
        longitude_correction_minutes=None,
        equation_of_time_minutes=None,
        total_correction_minutes=None,
        corrected_local=None,
    )
    assert true_solar_time_not_applied(None).longitude is None


# --- Service: the corrected time judges date, shichen and late zi (FR-026) ------------


def test_off_with_longitude_keeps_only_the_longitude() -> None:
    """US5 #6 field values (SPEC-010, data-model §2.4)."""
    result = _service(-804).resolve_birth_moment(
        minute_input("2024-06-18", 13, 2, longitude=121.6)
    )
    correction = _correction(result)
    assert correction.applied is False
    assert correction.not_applied_reason is None
    assert correction.longitude == 121.6
    for value in (
        correction.longitude_correction_seconds,
        correction.equation_of_time_seconds,
        correction.total_correction_seconds,
        correction.longitude_correction_minutes,
        correction.equation_of_time_minutes,
        correction.total_correction_minutes,
        correction.corrected_local,
    ):
        assert value is None
    assert result.shichen is not None
    assert result.shichen.judgment_basis is JudgmentBasis.LOCAL_STANDARD
    without = _service(-804).resolve_birth_moment(minute_input("2024-06-18", 13, 2))
    assert _correction(without).longitude is None


def test_us5_3_corrected_1255_is_wu() -> None:
    """US5 #3: 13:02 standard, total −7 min → 12:55 → 午."""
    result = _service(-804).resolve_birth_moment(
        minute_input("2024-06-18", 13, 2, settings=TST_ON, longitude=121.6)
    )
    correction = _correction(result)
    assert correction.applied is True
    assert correction.longitude_correction_seconds == 384
    assert correction.equation_of_time_seconds == -804
    assert correction.total_correction_seconds == -420
    assert correction.corrected_local == _local("2024-06-18T12:55")
    shichen = result.shichen
    assert shichen is not None
    assert shichen.code is ShichenCode.WU
    assert shichen.judgment_basis is JudgmentBasis.TRUE_SOLAR_TIME
    assert shichen.judgment_local == _local("2024-06-18T12:55")
    assert result.moment.local_standard == _local("2024-06-18T13:02")
    off = _service(-804).resolve_birth_moment(minute_input("2024-06-18", 13, 2))
    assert off.shichen is not None
    assert off.shichen.code is ShichenCode.WEI


def test_us5_5_dst_hour_is_neither_counted_twice_nor_dropped() -> None:
    """US5 #5: 1979-08-15 07:30 Taipei clock is 06:30 standard (+09:00 DST, +08:00
    standard); +384 s and EoT 0 give 06:36:24 (卯), not 07:36:24 or 05:36:24."""
    result = _service(0).resolve_birth_moment(
        minute_input("1979-08-15", 7, 30, settings=TST_ON, longitude=121.6)
    )
    assert result.moment.is_dst is True
    assert result.moment.local_standard == _local("1979-08-15T06:30")
    correction = _correction(result)
    assert correction.longitude_correction_seconds == 384
    assert correction.total_correction_seconds == 384
    assert correction.corrected_local == _local("1979-08-15T06:36:24")
    assert result.shichen is not None
    assert result.shichen.code is ShichenCode.MAO


@pytest.mark.parametrize(
    ("settings", "effective", "day_pillar", "advanced"),
    [
        pytest.param(TST_ON, date(2024, 6, 18), "癸丑", True, id="advance"),
        pytest.param(
            TST_ON_NO_ADVANCE, date(2024, 6, 17), "壬子", False, id="no-advance"
        ),
    ],
)
def test_cross_midnight_correction_then_late_zi(
    settings: dict[str, str], effective: date, day_pillar: str, advanced: bool
) -> None:
    """Edge case: 00:10 standard, −15 min (118.75° → −300 s, EoT −600 s) → previous
    day 23:55, late zi; the date follows the corrected time, then late zi applies."""
    result = _service(-600).resolve_birth_moment(
        minute_input("2024-06-18", 0, 10, settings=settings, longitude=118.75)
    )
    correction = _correction(result)
    assert correction.total_correction_seconds == -900
    assert correction.corrected_local == _local("2024-06-17T23:55")
    shichen = result.shichen
    assert shichen is not None
    assert shichen.code is ShichenCode.LATE_ZI
    assert shichen.judgment_date == date(2024, 6, 17)
    assert result.judgment_date == date(2024, 6, 17)
    assert result.effective_date == effective
    assert shichen.late_zi_advanced is advanced
    assert result.day_pillar == gz(day_pillar)


def test_correction_into_the_next_day() -> None:
    """23:50 standard + 20 min (121.25° → +300 s, EoT +900 s) → next day 00:10, early
    zi of 2024-06-19 (甲寅)."""
    result = _service(900).resolve_birth_moment(
        minute_input("2024-06-18", 23, 50, settings=TST_ON, longitude=121.25)
    )
    assert _correction(result).corrected_local == _local("2024-06-19T00:10")
    assert result.shichen is not None
    assert result.shichen.code is ShichenCode.EARLY_ZI
    assert result.judgment_date == date(2024, 6, 19)
    assert result.effective_date == date(2024, 6, 19)
    assert result.day_pillar == gz("甲寅")


def test_us5_2_jie_still_uses_the_absolute_instant() -> None:
    """US5 #2 (FR-026, FR-009): 驚蟄 16:55, birth 17:00, total −10 min → 16:50 for
    the shichen (申), but the jie interval and month are still after 驚蟄 (丁卯)."""
    service = synthetic_service(
        AnchoredEventsProvider(
            year=2024,
            term_index=4,
            instant=utc("2024-03-05T08:55"),
            eot_seconds=-600,
        )
    )
    result = service.resolve_birth_moment(
        minute_input("2024-03-05", 17, 0, settings=TST_ON, longitude=120.0)
    )
    assert _correction(result).corrected_local == _local("2024-03-05T16:50")
    assert result.shichen is not None
    assert result.shichen.code is ShichenCode.SHEN
    assert result.jie_interval is not None
    assert result.jie_interval.start_jie.code is SolarTermCode.JINGZHE
    assert result.month_pillar == gz("丁卯")


def test_correction_with_seconds_10_59_40_is_si() -> None:
    """R-08: 11:05 − 320 s (119.0° → −240 s, EoT −80 s) = 10:59:40 → 巳."""
    result = _service(-80).resolve_birth_moment(
        minute_input("2024-06-18", 11, 5, settings=TST_ON, longitude=119.0)
    )
    correction = _correction(result)
    assert correction.longitude_correction_seconds == -240
    assert correction.equation_of_time_seconds == -80
    assert correction.total_correction_seconds == -320
    assert correction.longitude_correction_minutes == -4.0
    assert correction.equation_of_time_minutes == -1.3
    assert correction.total_correction_minutes == -5.3
    assert correction.corrected_local == _local("2024-06-18T10:59:40")
    assert result.shichen is not None
    assert result.shichen.code is ShichenCode.SI
    assert result.shichen.judgment_local == _local("2024-06-18T10:59:40")


@pytest.mark.parametrize(
    ("zone", "longitude", "lon_seconds", "corrected"),
    [
        pytest.param(
            "Pacific/Apia", -171.75, -1620, _local("2024-05-01T11:33"), id="apia"
        ),
        pytest.param(
            "Pacific/Kiritimati",
            -157.3,
            -1752,
            _local("2024-05-01T11:30:48"),
            id="kiritimati",
        ),
    ],
)
def test_date_line_zones_keep_the_date(
    zone: str, longitude: float, lon_seconds: int, corrected: datetime
) -> None:
    """SPEC-005: UTC+13 / +14 with a western longitude stays on 2024-05-01 (never
    2024-04-30 from a −24 h correction)."""
    result = _service(0).resolve_birth_moment(
        minute_input("2024-05-01", 12, 0, zone, TST_ON, longitude=longitude)
    )
    correction = _correction(result)
    assert correction.longitude_correction_seconds == lon_seconds
    assert correction.corrected_local == corrected
    assert result.judgment_date == date(2024, 5, 1)
    assert result.effective_date == date(2024, 5, 1)
    assert result.shichen is not None
    assert result.shichen.code is ShichenCode.WU


# --- TRUE_SOLAR_TIME_SENSITIVE (data-model §1.4: setting flag, counterfactual) -------


def test_off_with_longitude_flags_a_changed_shichen() -> None:
    """US5 #6: off, 13:02 (未) would be 12:55 (午) with the correction."""
    result = _service(-804).resolve_birth_moment(
        minute_input("2024-06-18", 13, 2, longitude=121.6)
    )
    sensitive = flag(result, TST_SENSITIVE)
    assert sensitive is not None
    assert sensitive.affected_fields == ("shichen", "hour_pillar")
    assert sensitive.related_setting == "true_solar_time"


def test_on_flags_the_uncorrected_counterfactual() -> None:
    """The flag flips `true_solar_time` (research R-08), so it is also reported when the
    correction is on and switching it off would change the shichen."""
    result = _service(-804).resolve_birth_moment(
        minute_input("2024-06-18", 13, 2, settings=TST_ON, longitude=121.6)
    )
    sensitive = flag(result, TST_SENSITIVE)
    assert sensitive is not None
    assert sensitive.affected_fields == ("shichen", "hour_pillar")


@pytest.mark.parametrize("settings", [None, TST_ON], ids=["off-with-longitude", "on"])
def test_no_flag_when_the_correction_changes_nothing(
    settings: dict[str, str] | None,
) -> None:
    """14:00 → 13:53: both 未, same day."""
    result = _service(-804).resolve_birth_moment(
        minute_input("2024-06-18", 14, 0, settings=settings, longitude=121.6)
    )
    assert flag(result, TST_SENSITIVE) is None


def test_no_flag_without_longitude() -> None:
    result = _service(-804).resolve_birth_moment(minute_input("2024-06-18", 13, 2))
    assert flag(result, TST_SENSITIVE) is None


def test_cross_midnight_flag_names_the_date_fields() -> None:
    """Off, 00:10 (early zi of 06-18) would be 23:55 of 06-17 (late zi, advanced to
    06-18): the shichen, the judgment date and the original lunar date change; with
    `advance` the day, the effective date and the hour (壬子 both ways) do not."""
    result = _service(-600).resolve_birth_moment(
        minute_input("2024-06-18", 0, 10, longitude=118.75)
    )
    sensitive = flag(result, TST_SENSITIVE)
    assert sensitive is not None
    assert sensitive.affected_fields == (
        "shichen",
        "judgment_date",
        "lunar_date_original",
    )
    no_advance = _service(-600).resolve_birth_moment(
        minute_input("2024-06-18", 0, 10, settings=NO_ADVANCE, longitude=118.75)
    )
    other = flag(no_advance, TST_SENSITIVE)
    assert other is not None
    assert "day_pillar" in other.affected_fields
    assert "effective_date" in other.affected_fields
