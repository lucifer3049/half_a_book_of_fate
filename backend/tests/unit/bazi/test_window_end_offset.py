"""The UTC offset at the end of the possible birth window (FR-058; CODE-001).

Owner-approved 2026-12-23. `BaziChartResult.window_end_utc_offset` is the offset in
effect at the last real minute of the window, so that `moment.window_end_utc` can be
written as the clock reading the window ends at. Public entry point:
`BaziService.chart()`.

Expected values are derived by hand from the published clock rules, never from `hbof`:

- New York (since 2007): UTC-5 to UTC-4 at 02:00 on the second Sunday of March, back at
  02:00 on the first Sunday of November. In 1993: forward on the first Sunday of April.
- London: UTC+0 to UTC+1 at 01:00 UTC on the last Sunday of March.
- Taipei: UTC+8 all year in 2024. Shanghai: local mean time UTC+8:05:43 until 1901.

Synthetic inputs only (constitution VII).
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Final

import pytest

from hbof.bazi import BaziChartInput, BaziService, build_bazi_service
from hbof.calendar import (
    BirthMomentInput,
    CalendarService,
    GregorianDateParts,
    MinuteTime,
    ShichenTime,
    UnknownTime,
)

EARLY_ZI: Final = ShichenTime(branch=0, zi_part="early")
CHOU: Final = ShichenTime(branch=1)
WEI: Final = ShichenTime(branch=7)

# (zone, date, time, window end UTC, offset, clock reading at the window end).
WINDOW_ENDS: Final = [
    pytest.param(
        # 01:00 EDT (05:00Z) to 03:00 EST (08:00Z). At the first offset: 04:00.
        *("America/New_York", (2024, 11, 3), CHOU),
        *("2024-11-03T08:00:00+00:00", "-05:00", "2024-11-03T03:00:00"),
        id="clocks-go-back-in-the-window",
    ),
    pytest.param(
        # 02:00-02:59 does not exist: the last real minute is 01:59 EST (06:59Z).
        *("America/New_York", (2024, 3, 10), CHOU),
        *("2024-03-10T07:00:00+00:00", "-05:00", "2024-03-10T02:00:00"),
        id="clocks-go-forward-in-the-window",
    ),
    pytest.param(
        # Clocks go forward exactly at the end (01:00Z): the last minute is 00:59 GMT.
        *("Europe/London", (2024, 3, 31), EARLY_ZI),
        *("2024-03-31T01:00:00+00:00", "+00:00", "2024-03-31T01:00:00"),
        id="clocks-go-forward-at-the-end",
    ),
    pytest.param(
        # 01:00-01:59 does not exist: 02:00 BST (01:00Z) to 03:00 BST (02:00Z).
        *("Europe/London", (2024, 3, 31), CHOU),
        *("2024-03-31T02:00:00+00:00", "+01:00", "2024-03-31T03:00:00"),
        id="clocks-went-forward-at-the-start",
    ),
    pytest.param(
        *("Asia/Taipei", (2024, 2, 4), WEI),
        *("2024-02-04T07:00:00+00:00", "+08:00", "2024-02-04T15:00:00"),
        id="ordinary-shichen",
    ),
    pytest.param(
        *("Asia/Shanghai", (1900, 6, 15), WEI),
        *("1900-06-15T06:54:17+00:00", "+08:05:43", "1900-06-15T15:00:00"),
        id="offset-with-seconds",
    ),
    pytest.param(
        # A whole civil day, here with two candidate charts (1993 清明).
        *("America/New_York", (1993, 4, 4), UnknownTime()),
        *("1993-04-05T04:00:00+00:00", "-04:00", "1993-04-05T00:00:00"),
        id="unknown-hour",
    ),
]


@pytest.fixture(scope="module")
def service(calendar_service: CalendarService) -> BaziService:
    return build_bazi_service(calendar_service)


def _input(
    zone: str,
    day: tuple[int, int, int],
    time: MinuteTime | ShichenTime | UnknownTime,
) -> BaziChartInput:
    moment = BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(*day),
        time=time,
        timezone=zone,
    )
    return BaziChartInput(moment=moment, gender="male")


def _offset(text: str) -> timedelta:
    offset = datetime.fromisoformat(f"2000-01-01T00:00:00{text}").utcoffset()
    assert offset is not None
    return offset


@pytest.mark.parametrize(
    ("zone", "day", "time", "end_utc", "offset", "clock"), WINDOW_ENDS
)
def test_window_end_offset_is_that_of_the_last_real_minute(
    service: BaziService,
    zone: str,
    day: tuple[int, int, int],
    time: ShichenTime | UnknownTime,
    end_utc: str,
    offset: str,
    clock: str,
) -> None:
    result = service.chart(_input(zone, day, time))

    end = result.calendar.moment.window_end_utc
    assert end == datetime.fromisoformat(end_utc)
    assert result.window_end_utc_offset == offset
    # The hand-derived pair is consistent: together they give the clock reading.
    assert end.replace(tzinfo=None) + _offset(offset) == datetime.fromisoformat(clock)


def test_exact_time_has_no_window_end_offset(service: BaziService) -> None:
    exact = MinuteTime(hour=1, minute=30)
    result = service.chart(_input("Asia/Taipei", (2024, 2, 4), exact))
    assert result.calendar.moment.window_end_utc is None
    assert result.window_end_utc_offset is None
