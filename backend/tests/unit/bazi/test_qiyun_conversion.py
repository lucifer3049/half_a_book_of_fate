"""T074. ba-zi-kai-fa-zi-liao-gui-ge-shu.md 2.4.6 §15.2.
FR-029, FR-031, US3 #3, #5, #15–16, US7 #6. Literal seconds, no calendar service.
"""

from datetime import UTC, datetime

import pytest

from hbof.bazi.domain.codes import AgeNoteCode, QiyunConversion, QiyunDisplay
from hbof.bazi.domain.dayun import qiyun_from_seconds
from hbof.bazi.domain.models import (
    YMD,
    YMDH,
    IntRange,
    LocalDateTimeRange,
    QiyunDetail,
    ShorthandLabel,
    VirtualAge,
    YMDHRange,
    YMDRange,
)
from hbof.bazi.domain.settings import resolve_bazi_settings
from hbof.calendar import SolarTermCode

_MINUTE = QiyunConversion.MINUTE
_SHICHEN = QiyunConversion.SHICHEN
_EXACT = QiyunDisplay.EXACT_WITH_VIRTUAL_AGE
_SHORT = QiyunDisplay.WITH_WHOLE_YEAR_SHORTHAND
_NOTE = AgeNoteCode.VIRTUAL_AGE_BY_GREGORIAN_YEAR


def _detail(
    seconds: int, method: QiyunConversion, display: QiyunDisplay, clock: str
) -> QiyunDetail:
    # Independent reference tests/reference/fixtures/solar_terms.csv, 2024 Jingzhe.
    return qiyun_from_seconds(
        seconds_diff=seconds,
        jie_code=SolarTermCode.JINGZHE,
        jie_instant_utc=datetime(2024, 3, 5, 2, 23, tzinfo=UTC),
        clock_local=datetime.fromisoformat(clock),
        settings=resolve_bazi_settings(
            {"qiyun_conversion": method.value, "qiyun_display": display.value}
        ),
    )


@pytest.mark.parametrize(
    ("method", "seconds", "minutes", "interval", "clock"),
    [
        (_MINUTE, 0, 0, YMDH(0, 0, 0, 0), "2024-03-05T10:23"),
        (_MINUTE, 29, 0, YMDH(0, 0, 0, 0), "2024-03-05T10:23"),
        (_MINUTE, 30, 1, YMDH(0, 0, 0, 2), "2024-03-05T10:23"),
        (_MINUTE, 31, 1, YMDH(0, 0, 0, 2), "2024-03-05T10:23"),
        (_MINUTE, 7199, 120, YMDH(0, 0, 10, 0), "2024-03-05T08:23"),
        (_MINUTE, 7200, 120, YMDH(0, 0, 10, 0), "2024-03-05T08:23"),
        (_SHICHEN, 29, 0, YMDH(0, 0, 0, 0), "2024-03-05T10:23"),
        (_SHICHEN, 30, 0, YMDH(0, 0, 0, 0), "2024-03-05T10:23"),
        (_SHICHEN, 31, 0, YMDH(0, 0, 0, 0), "2024-03-05T10:23"),
        (_SHICHEN, 7199, 119, YMDH(0, 0, 0, 0), "2024-03-05T08:23"),
        (_SHICHEN, 7200, 120, YMDH(0, 0, 10, 0), "2024-03-05T08:23"),
        # 3 full shichen = 30 days. 41 = 410 days = 1 y + 1 mo + 20 d.
        (_SHICHEN, 21_600, 360, YMDH(0, 1, 0, 0), "2024-03-05T04:23"),
        (_SHICHEN, 295_200, 4920, YMDH(1, 1, 20, 0), "2024-03-02T00:23"),
        # US3 #15: 21491 = 4*4320 + 11*360 + 20*12 + 11; 21489 leaves 9.
        (_MINUTE, 1_289_460, 21_491, YMDH(4, 11, 20, 22), "2024-02-19T12:12"),
        (_MINUTE, 1_289_340, 21_489, YMDH(4, 11, 20, 18), "2024-02-19T12:14"),
    ],
)
def test_conversion(
    method: QiyunConversion, seconds: int, minutes: int, interval: YMDH, clock: str
) -> None:
    detail = _detail(seconds, method, _EXACT, clock)
    assert detail.seconds_diff == IntRange(seconds, seconds, True)
    assert detail.minutes_diff == IntRange(minutes, minutes, True)
    assert detail.interval == YMDHRange(interval, interval, True)
    assert detail.conversion is method
    assert detail.shorthand_label is None
    assert detail.evidence.values == {
        "jie_code": "jingzhe",
        "jie_instant_utc": "2024-03-05T02:23:00Z",
        "seconds_diff": seconds,
        "minutes_diff": minutes,
        "conversion": method.value,
    }


def test_age_excludes_hours_but_crossing_new_year_counts_for_virtual_age() -> None:
    # US3 #15: 2024-02-19 + 4y 11mo -> 2029-01-19, +20d 22h -> Feb 9 10:12.
    detail = _detail(1_289_460, _MINUTE, _EXACT, "2024-02-19T12:12")
    assert detail.age_label == YMDRange(YMD(4, 11, 20), YMD(4, 11, 20), True)
    first = datetime.fromisoformat("2029-02-09T10:00")
    assert detail.first_jiaoyun == LocalDateTimeRange(first, first, True)
    assert detail.virtual_age == VirtualAge(6, 6, True, _NOTE)


@pytest.mark.parametrize(
    ("seconds", "clock", "years", "first"),
    [
        # 3, 4, 5 whole days -> 1, 1, 2 years, then add 1.
        # 5 days minus 29 seconds rounds to 7200 min but only 4 whole days.
        (259_200, "2024-03-02T10:23", 2, "2025-03-02T10:00"),
        (345_600, "2024-03-01T10:23", 2, "2025-07-01T10:00"),
        (431_971, "2024-02-29T10:23", 2, "2025-10-28T10:00"),
        (432_000, "2024-02-29T10:23", 3, "2025-10-28T10:00"),
    ],
)
def test_shorthand_uses_whole_days_only(
    seconds: int, clock: str, years: int, first: str
) -> None:
    detail = _detail(seconds, _MINUTE, _SHORT, clock)
    assert detail.shorthand_label == ShorthandLabel(
        IntRange(years, years, True), AgeNoteCode.WHOLE_YEAR_SHORTHAND
    )
    expected = datetime.fromisoformat(first)
    assert detail.first_jiaoyun == LocalDateTimeRange(expected, expected, True)
    assert detail.virtual_age == VirtualAge(2, 2, True, _NOTE)


def test_shichen_discards_partial_period_before_calendar_addition() -> None:
    # 7199 s: 0 periods, but the display-only minute quotient is 119.
    detail = _detail(7199, _SHICHEN, _SHORT, "2024-03-05T08:23")
    assert detail.first_jiaoyun.earliest == datetime.fromisoformat("2024-03-05T08:00")
    assert detail.shorthand_label == ShorthandLabel(
        IntRange(1, 1, True), AgeNoteCode.WHOLE_YEAR_SHORTHAND
    )


def test_negative_distance_is_not_reinterpreted_as_the_other_direction() -> None:
    with pytest.raises(ValueError):
        _detail(-1, _MINUTE, _EXACT, "2024-03-05T10:23")
