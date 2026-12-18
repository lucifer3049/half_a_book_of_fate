"""T088: clock time + IANA zone → absolute instant, standard offset and DST state.

FR-001–FR-004, FR-032; data-model §2.3; research R-10, R-11 (S-1); plan R3-06, R9.

Expected values are historical tz facts from `li-fa-he-xin.md` §2.8, §8.7 and research
R-11 (verified against the pinned tzdata 2026f in T010), never produced by the code
under test:

- `Asia/Taipei`: +08:00 from 1896; +09:00 (standard time, `dst = 0`) from 1937-10-01
  00:00 (clock 00:00 → 01:00) to UTC 1945-09-20 16:00 (clock 1945-09-21 01:00 → 00:00);
  DST in 1946–1961, 1974, 1975 and 1979 (1979-07-01 00:00 → 01:00, UTC 1979-06-30
  16:00; 1979-09-30 24:00 → 23:00, UTC 1979-09-30 15:00).
- `Asia/Shanghai` LMT +08:05:43 before 1901; `Asia/Seoul` +08:30 from 1954-03-21 to
  1961-08-10 (its DST seasons 1955–1960 lie in May–September, so January is standard).
- `America/New_York` 2024: 03-10 02:00 → 03:00 and 11-03 02:00 → 01:00.
- `Europe/Dublin` negative DST: winter GMT `dst = -1h` is standard time (R3-06).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import UTC, date, datetime, time, timedelta
from typing import cast

import pytest

from hbof.calendar import (
    BirthMomentInput,
    CalendarError,
    CalendarErrorCode,
    CalendarService,
    GregorianDateParts,
    MinuteTime,
)
from hbof.calendar.domain.models import Occurrence
from hbof.calendar.timezone.resolver import (
    LocalTimeResolution,
    format_offset,
    load_zone,
    resolve_local_time,
)

H = timedelta(hours=1)


def local(
    year: int, month: int, day: int, hour: int = 0, minute: int = 0, second: int = 0
) -> datetime:
    """A naive local date-time (a clock reading, or a local standard time)."""
    return datetime.combine(date(year, month, day), time(hour, minute, second))


def _resolve(
    zone: str, local: datetime, occurrence: Occurrence | None = None
) -> LocalTimeResolution:
    return resolve_local_time(load_zone(zone), local, occurrence)


def _candidates(error: CalendarError) -> list[dict[str, object]]:
    candidates = cast(Sequence[Mapping[str, object]], error.details["candidates"])
    return [dict(candidate) for candidate in candidates]


def _offset(hours: int, minutes: int = 0, seconds: int = 0) -> timedelta:
    sign = -1 if hours < 0 else 1
    return sign * timedelta(hours=abs(hours), minutes=minutes, seconds=seconds)


# --- Offsets and standard time ------------------------------------------------------


@pytest.mark.parametrize(
    ("offset", "text"),
    [
        (timedelta(0), "+00:00"),
        (timedelta(hours=8), "+08:00"),
        (timedelta(hours=9), "+09:00"),
        (-timedelta(hours=5), "-05:00"),
        (timedelta(hours=5, minutes=30), "+05:30"),
        (timedelta(hours=8, minutes=5, seconds=43), "+08:05:43"),
        (-timedelta(hours=3, minutes=30), "-03:30"),
    ],
)
def test_format_offset(offset: timedelta, text: str) -> None:
    assert format_offset(offset) == text


def test_dublin_winter_negative_dst_is_standard_time() -> None:
    result = _resolve("Europe/Dublin", local(2024, 1, 15, 12, 0))
    assert result.utc_offset == timedelta(0)
    assert result.standard_offset == timedelta(0)
    assert result.is_dst is False
    assert result.instant_utc == datetime(2024, 1, 15, 12, 0, tzinfo=UTC)
    assert result.local_standard == local(2024, 1, 15, 12, 0)


def test_dublin_summer_zero_dst_is_standard_time() -> None:
    result = _resolve("Europe/Dublin", local(2024, 7, 15, 12, 0))
    assert result.utc_offset == H
    assert result.standard_offset == H
    assert result.is_dst is False
    assert result.instant_utc == datetime(2024, 7, 15, 11, 0, tzinfo=UTC)
    assert result.local_standard == local(2024, 7, 15, 12, 0)


def test_new_york_summer_positive_dst_is_subtracted() -> None:
    result = _resolve("America/New_York", local(2024, 7, 4, 12, 0))
    assert result.utc_offset == -4 * H
    assert result.standard_offset == -5 * H
    assert result.is_dst is True
    assert result.instant_utc == datetime(2024, 7, 4, 16, 0, tzinfo=UTC)
    assert result.local_standard == local(2024, 7, 4, 11, 0)


# --- Asia/Taipei history (li-fa-he-xin.md §2.8, §8.7; research R-11) ----------------


def test_taipei_1940_is_utc_plus_9_standard_time() -> None:
    result = _resolve("Asia/Taipei", local(1940, 5, 1, 12, 0))
    assert result.utc_offset == 9 * H
    assert result.standard_offset == 9 * H
    assert result.is_dst is False
    assert result.instant_utc == datetime(1940, 5, 1, 3, 0, tzinfo=UTC)
    assert result.local_standard == local(1940, 5, 1, 12, 0)


def test_taipei_1937_seam() -> None:
    before = _resolve("Asia/Taipei", local(1937, 9, 30, 23, 30))
    assert before.utc_offset == 8 * H
    assert before.instant_utc == datetime(1937, 9, 30, 15, 30, tzinfo=UTC)
    after = _resolve("Asia/Taipei", local(1937, 10, 1, 1, 30))
    assert after.utc_offset == 9 * H
    assert after.standard_offset == 9 * H
    assert after.is_dst is False
    assert after.instant_utc == datetime(1937, 9, 30, 16, 30, tzinfo=UTC)
    with pytest.raises(CalendarError) as caught:
        _resolve("Asia/Taipei", local(1937, 10, 1, 0, 30))
    assert caught.value.code is CalendarErrorCode.NONEXISTENT_LOCAL_TIME
    assert dict(caught.value.details) == {
        "offset_before": "+08:00",
        "offset_after": "+09:00",
        "gap_minutes": 60,
    }


def test_taipei_1945_seam() -> None:
    before = _resolve("Asia/Taipei", local(1945, 9, 20, 23, 30))
    assert before.utc_offset == 9 * H
    assert before.instant_utc == datetime(1945, 9, 20, 14, 30, tzinfo=UTC)
    after = _resolve("Asia/Taipei", local(1945, 9, 21, 1, 30))
    assert after.utc_offset == 8 * H
    assert after.instant_utc == datetime(1945, 9, 20, 17, 30, tzinfo=UTC)
    # 1945-09-21 00:00–00:59 occurs twice (+09:00 JST, then +08:00 CST; neither DST).
    with pytest.raises(CalendarError) as caught:
        _resolve("Asia/Taipei", local(1945, 9, 21, 0, 30))
    assert caught.value.code is CalendarErrorCode.AMBIGUOUS_LOCAL_TIME
    assert _candidates(caught.value) == [
        {"occurrence": "first", "utc_offset": "+09:00", "is_dst": False},
        {"occurrence": "second", "utc_offset": "+08:00", "is_dst": False},
    ]


@pytest.mark.parametrize(
    "year", [*range(1946, 1962), 1974, 1975, 1979], ids=lambda y: f"dst-{y}"
)
def test_taipei_dst_years_midsummer(year: int) -> None:
    result = _resolve("Asia/Taipei", local(year, 8, 1, 12, 0))
    assert result.is_dst is True
    assert result.utc_offset == 9 * H
    assert result.standard_offset == 8 * H
    assert result.instant_utc == datetime(year, 8, 1, 3, 0, tzinfo=UTC)
    assert result.local_standard == local(year, 8, 1, 11, 0)


@pytest.mark.parametrize("year", [1962, 1973, 1976, 1980], ids=lambda y: f"std-{y}")
def test_taipei_control_years_have_no_dst(year: int) -> None:
    result = _resolve("Asia/Taipei", local(year, 8, 1, 12, 0))
    assert result.is_dst is False
    assert result.utc_offset == 8 * H
    assert result.standard_offset == 8 * H
    assert result.local_standard == local(year, 8, 1, 12, 0)


def test_taipei_1979_dst_clock_0730_is_standard_0630() -> None:
    result = _resolve("Asia/Taipei", local(1979, 8, 15, 7, 30))
    assert result.is_dst is True
    assert result.instant_utc == datetime(1979, 8, 14, 22, 30, tzinfo=UTC)
    assert result.local_standard == local(1979, 8, 15, 6, 30)


def test_taipei_dst_clock_0030_is_previous_day_2330_standard() -> None:
    result = _resolve("Asia/Taipei", local(1979, 8, 15, 0, 30))
    assert result.is_dst is True
    assert result.local_standard == local(1979, 8, 14, 23, 30)


# --- Nonexistent and repeated clock times (FR-004; S-1) -----------------------------


def test_taipei_1979_dst_start_is_nonexistent() -> None:
    with pytest.raises(CalendarError) as caught:
        _resolve("Asia/Taipei", local(1979, 7, 1, 0, 30))
    assert caught.value.code is CalendarErrorCode.NONEXISTENT_LOCAL_TIME
    assert dict(caught.value.details) == {
        "offset_before": "+08:00",
        "offset_after": "+09:00",
        "gap_minutes": 60,
    }


def test_taipei_1979_dst_end_is_ambiguous_with_offset_only_candidates() -> None:
    with pytest.raises(CalendarError) as caught:
        _resolve("Asia/Taipei", local(1979, 9, 30, 23, 30))
    assert caught.value.code is CalendarErrorCode.AMBIGUOUS_LOCAL_TIME
    assert set(caught.value.details) == {"candidates"}
    assert _candidates(caught.value) == [
        {"occurrence": "first", "utc_offset": "+09:00", "is_dst": True},
        {"occurrence": "second", "utc_offset": "+08:00", "is_dst": False},
    ]


@pytest.mark.parametrize(
    ("occurrence", "instant", "offset", "is_dst"),
    [
        (Occurrence.FIRST, datetime(1979, 9, 30, 14, 30, tzinfo=UTC), 9 * H, True),
        (Occurrence.SECOND, datetime(1979, 9, 30, 15, 30, tzinfo=UTC), 8 * H, False),
    ],
)
def test_taipei_1979_repeated_time_with_explicit_occurrence(
    occurrence: Occurrence, instant: datetime, offset: timedelta, is_dst: bool
) -> None:
    result = _resolve("Asia/Taipei", local(1979, 9, 30, 23, 30), occurrence)
    assert result.instant_utc == instant
    assert result.utc_offset == offset
    assert result.standard_offset == 8 * H
    assert result.is_dst is is_dst
    assert result.occurrence is occurrence
    # Standard time: both readings are 1979-09-30 (22:30 and 23:30 standard).
    assert result.local_standard == instant.replace(tzinfo=None) + 8 * H


def test_new_york_spring_forward_is_nonexistent() -> None:
    with pytest.raises(CalendarError) as caught:
        _resolve("America/New_York", local(2024, 3, 10, 2, 30))
    assert caught.value.code is CalendarErrorCode.NONEXISTENT_LOCAL_TIME
    assert dict(caught.value.details) == {
        "offset_before": "-05:00",
        "offset_after": "-04:00",
        "gap_minutes": 60,
    }


def test_new_york_fall_back_is_ambiguous() -> None:
    with pytest.raises(CalendarError) as caught:
        _resolve("America/New_York", local(2024, 11, 3, 1, 30))
    assert caught.value.code is CalendarErrorCode.AMBIGUOUS_LOCAL_TIME
    assert _candidates(caught.value) == [
        {"occurrence": "first", "utc_offset": "-04:00", "is_dst": True},
        {"occurrence": "second", "utc_offset": "-05:00", "is_dst": False},
    ]
    second = _resolve("America/New_York", local(2024, 11, 3, 1, 30), Occurrence.SECOND)
    assert second.instant_utc == datetime(2024, 11, 3, 6, 30, tzinfo=UTC)


def test_whole_day_gap_reports_1440_minutes() -> None:
    with pytest.raises(CalendarError) as caught:
        _resolve("Pacific/Apia", local(2011, 12, 30, 12, 0))
    assert caught.value.code is CalendarErrorCode.NONEXISTENT_LOCAL_TIME
    assert dict(caught.value.details) == {
        "offset_before": "-10:00",
        "offset_after": "+14:00",
        "gap_minutes": 1440,
    }


def test_occurrence_on_a_non_repeated_time_is_ignored() -> None:
    result = _resolve("Asia/Taipei", local(1979, 8, 15, 7, 30), Occurrence.SECOND)
    assert result.occurrence is None
    assert result.instant_utc == datetime(1979, 8, 14, 22, 30, tzinfo=UTC)


def test_ignored_occurrence_gives_null_moment_occurrence(
    calendar_service: CalendarService,
) -> None:
    result = calendar_service.resolve_birth_moment(
        BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(1979, 8, 15),
            time=MinuteTime(hour=7, minute=30),
            timezone="Asia/Taipei",
            occurrence="second",
        )
    )
    assert result.moment.occurrence is None
    assert result.moment.local_standard == local(1979, 8, 15, 6, 30)


def test_explicit_occurrence_is_reported_in_the_moment(
    calendar_service: CalendarService,
) -> None:
    result = calendar_service.resolve_birth_moment(
        BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(1979, 9, 30),
            time=MinuteTime(hour=23, minute=30),
            timezone="Asia/Taipei",
            occurrence="first",
        )
    )
    assert result.moment.occurrence is Occurrence.FIRST
    assert result.moment.utc_offset == "+09:00"
    assert result.moment.standard_offset == "+08:00"
    assert result.moment.is_dst is True
    assert result.moment.instant_utc == datetime(1979, 9, 30, 14, 30, tzinfo=UTC)


# --- Offsets with seconds and half hours --------------------------------------------


def test_shanghai_before_1901_is_lmt_with_seconds() -> None:
    result = _resolve("Asia/Shanghai", local(1900, 6, 1, 12, 0))
    expected = _offset(8, 5, 43)
    assert result.utc_offset == expected
    assert result.standard_offset == expected
    assert result.is_dst is False
    assert result.instant_utc == datetime(1900, 6, 1, 3, 54, 17, tzinfo=UTC)
    assert result.local_standard == local(1900, 6, 1, 12, 0)
    assert format_offset(result.utc_offset) == "+08:05:43"


def test_seoul_1954_1961_is_utc_plus_0830() -> None:
    result = _resolve("Asia/Seoul", local(1956, 1, 15, 12, 0))
    assert result.utc_offset == _offset(8, 30)
    assert result.standard_offset == _offset(8, 30)
    assert result.is_dst is False
    assert result.instant_utc == datetime(1956, 1, 15, 3, 30, tzinfo=UTC)


# --- Zone names (R-10 point 3) ------------------------------------------------------


@pytest.mark.parametrize("name", [None, "", "   ", "\t\n"])
def test_missing_zone(name: str | None) -> None:
    with pytest.raises(CalendarError) as caught:
        load_zone(name)
    assert caught.value.code is CalendarErrorCode.TIMEZONE_MISSING
    assert dict(caught.value.details) == {}


@pytest.mark.parametrize(
    "name",
    [
        "Mars/Olympus",
        "asia/taipei",
        " Asia/Taipei",
        "Asia/Taipei ",
        "../Asia/Taipei",
        "Asia/../Asia/Taipei",
        "/etc/localtime",
        "Asia/Taipei\x00",
        "A" * 10_000,
    ],
)
def test_invalid_zone(name: str) -> None:
    with pytest.raises(CalendarError) as caught:
        load_zone(name)
    assert caught.value.code is CalendarErrorCode.TIMEZONE_INVALID
    assert dict(caught.value.details) == {}


@pytest.mark.parametrize(
    "name", ["Asia/Taipei", "UTC", "Asia/Saigon", "America/Argentina/Buenos_Aires"]
)
def test_valid_zone_names_from_tzdata(name: str) -> None:
    assert str(load_zone(name)) == name
