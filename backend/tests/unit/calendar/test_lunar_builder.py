"""Lunar month table builder on synthetic events (tasks T053; FR-011, research R-06).

GB/T 33661-2017 rules as summarized in research R-06 and `li-fa-he-xin.md` §2.2:

* the day (UTC+8 civil date) holding the exact new-moon instant is day 1 of a month;
* the month holding the winter solstice (冬至, 270°) is month 11;
* when 13 months run from one month 11 up to (not including) the next, the first month
  without a principal term (中氣) is the leap month and repeats the previous month's
  number; a 12-month span has no leap month even if one of its months has no 中氣;
* month length (29 / 30) is the day difference of adjacent new-moon dates;
* new moons and 中氣 are placed on UTC+8 dates by their exact instants, never rounded to
  the minute first (1979 大寒 at 23:59:54 UTC+8 stays on 01-20).

Every scenario is hand-built: new moons at 12:00 UTC+8 unless a test says otherwise, and
each 中氣 placed explicitly in a chosen month, so the expected numbering is literal.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, date, datetime, timedelta, timezone

import pytest

from hbof.calendar.domain.lunar_builder import (
    AstronomicalLunarMonth,
    LunarBuildError,
    PrincipalTermInstant,
    build_lunar_months,
    utc8_civil_date,
)

DONGZHI = 270
# 中氣 longitudes after 冬至, in time order: 大寒 300 … 小雪 240 (11 terms).
AFTER_DONGZHI = (300, 330, 0, 30, 60, 90, 120, 150, 180, 210, 240)


def noon_utc8(day: date) -> datetime:
    """12:00 UTC+8 of a civil date, as a UTC instant."""
    return datetime(day.year, day.month, day.day, 4, tzinfo=UTC)


def boundaries(start: date, lengths: Sequence[int]) -> list[date]:
    """Month start dates: `start` and the start of each following month."""
    dates = [start]
    for length in lengths:
        dates.append(dates[-1] + timedelta(days=length))
    return dates


def terms_in_months(
    starts: Sequence[date], placement: Sequence[Sequence[int]]
) -> list[PrincipalTermInstant]:
    """中氣 instants: `placement[i]` lists the longitudes placed in month `i`.

    The k-th term of a month falls on day 5 + 10·k (12:00 UTC+8), inside the month.
    """
    terms: list[PrincipalTermInstant] = []
    for index, longitudes in enumerate(placement):
        for k, longitude in enumerate(longitudes):
            day = starts[index] + timedelta(days=5 + 10 * k)
            terms.append(
                PrincipalTermInstant(
                    longitude_deg=longitude, instant_utc=noon_utc8(day)
                )
            )
    return terms


def summary(
    months: Sequence[AstronomicalLunarMonth],
) -> list[tuple[int, int, bool]]:
    return [(m.lunar_year, m.month, m.is_leap_month) for m in months]


# --- UTC+8 civil date of an exact instant --------------------------------------------


@pytest.mark.parametrize(
    ("instant", "expected"),
    [
        # New moon at 23:59:59 UTC+8 → that day; at 00:00:01 UTC+8 → the next day.
        (datetime(2030, 5, 1, 15, 59, 59, tzinfo=UTC), date(2030, 5, 1)),
        (datetime(2030, 5, 1, 16, 0, 1, tzinfo=UTC), date(2030, 5, 2)),
        # 1979 大寒 at 23:59:54 UTC+8 (R-06): 01-20, although it rounds to 01-21 00:00.
        (datetime(1979, 1, 20, 15, 59, 54, tzinfo=UTC), date(1979, 1, 20)),
        # Sub-second: 23:59:59.999999 is still the same day; 00:00:00 is the next.
        (datetime(2030, 5, 1, 15, 59, 59, 999_999, tzinfo=UTC), date(2030, 5, 1)),
        (datetime(2030, 5, 1, 16, 0, 0, tzinfo=UTC), date(2030, 5, 2)),
        # A non-UTC aware instant is converted by its absolute value.
        (
            datetime(2030, 5, 2, 0, 0, 1, tzinfo=timezone(timedelta(hours=8))),
            date(2030, 5, 2),
        ),
    ],
)
def test_utc8_civil_date_uses_the_exact_instant(
    instant: datetime, expected: date
) -> None:
    assert utc8_civil_date(instant) == expected


def test_utc8_civil_date_rejects_naive_datetimes() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        utc8_civil_date(datetime(2030, 5, 1, 12, tzinfo=UTC).replace(tzinfo=None))


# --- Ordinary years: month 11 holds 冬至, months follow in order --------------------


def two_ordinary_years() -> tuple[list[date], list[int]]:
    lengths = [30, 29] * 12 + [30]
    return boundaries(date(2001, 12, 15), lengths), lengths


def test_month_holding_dongzhi_is_month_11_and_numbering_follows() -> None:
    starts, _ = two_ordinary_years()
    # One 中氣 per month: 冬至 in months 0, 12 and 24.
    placement = [[(DONGZHI + 30 * i) % 360] for i in range(25)]
    months = build_lunar_months(
        new_moons_utc=[noon_utc8(d) for d in starts],
        principal_terms=terms_in_months(starts, placement),
    )
    # Only complete spans (month 11 up to the last month 11) are emitted.
    assert summary(months) == [
        (2001, 11, False),
        (2001, 12, False),
        (2002, 1, False),
        (2002, 2, False),
        (2002, 3, False),
        (2002, 4, False),
        (2002, 5, False),
        (2002, 6, False),
        (2002, 7, False),
        (2002, 8, False),
        (2002, 9, False),
        (2002, 10, False),
        (2002, 11, False),
        (2002, 12, False),
        (2003, 1, False),
        (2003, 2, False),
        (2003, 3, False),
        (2003, 4, False),
        (2003, 5, False),
        (2003, 6, False),
        (2003, 7, False),
        (2003, 8, False),
        (2003, 9, False),
        (2003, 10, False),
    ]
    assert months[0].start_date == date(2001, 12, 15)
    # 正月初一 of 2002: 2001-12-15 + 30 + 29 days.
    assert months[2].start_date == date(2002, 2, 12)


def test_month_lengths_come_from_adjacent_new_moon_dates() -> None:
    starts, lengths = two_ordinary_years()
    placement = [[(DONGZHI + 30 * i) % 360] for i in range(25)]
    months = build_lunar_months(
        new_moons_utc=[noon_utc8(d) for d in starts],
        principal_terms=terms_in_months(starts, placement),
    )
    assert [m.days for m in months] == [30, 29] * 12
    assert [m.start_date for m in months] == starts[:24]
    assert lengths[:24] == [m.days for m in months]


# --- Leap months ---------------------------------------------------------------------


def thirteen_month_span() -> list[date]:
    # 13 months from month 11 to the next month 11, plus that month 11 and its end.
    return boundaries(date(2001, 12, 15), [30, 29] * 7)


def test_thirteen_month_span_first_month_without_zhongqi_is_leap() -> None:
    starts = thirteen_month_span()
    placement: list[list[int]] = [[DONGZHI]]
    remaining = list(AFTER_DONGZHI)
    for index in range(1, 13):
        placement.append([] if index == 5 else [remaining.pop(0)])
    placement.append([DONGZHI])
    months = build_lunar_months(
        new_moons_utc=[noon_utc8(d) for d in starts],
        principal_terms=terms_in_months(starts, placement),
    )
    assert summary(months) == [
        (2001, 11, False),
        (2001, 12, False),
        (2002, 1, False),
        (2002, 2, False),
        (2002, 3, False),
        (2002, 3, True),  # 閏三月: month 5 has no 中氣, named after month 4 (三月)
        (2002, 4, False),
        (2002, 5, False),
        (2002, 6, False),
        (2002, 7, False),
        (2002, 8, False),
        (2002, 9, False),
        (2002, 10, False),
    ]


def test_only_the_first_month_without_zhongqi_becomes_leap() -> None:
    starts = thirteen_month_span()
    # Months 3 and 8 have no 中氣; month 10 holds two.
    placement: list[list[int]] = [
        [DONGZHI],
        [300],
        [330],
        [],
        [0],
        [30],
        [60],
        [90],
        [],
        [120],
        [150, 180],
        [210],
        [240],
        [DONGZHI],
    ]
    months = build_lunar_months(
        new_moons_utc=[noon_utc8(d) for d in starts],
        principal_terms=terms_in_months(starts, placement),
    )
    assert summary(months) == [
        (2001, 11, False),
        (2001, 12, False),
        (2002, 1, False),
        (2002, 1, True),  # 閏正月 belongs to the same lunar year as 正月
        (2002, 2, False),
        (2002, 3, False),
        (2002, 4, False),
        (2002, 5, False),
        (2002, 6, False),  # also has no 中氣, but is not a second leap month
        (2002, 7, False),
        (2002, 8, False),
        (2002, 9, False),
        (2002, 10, False),
    ]


def test_twelve_month_span_has_no_leap_even_without_a_zhongqi() -> None:
    # The "2033 problem" shape: a 12-month span where one month has no 中氣.
    starts = boundaries(date(2001, 12, 15), [30, 29] * 6 + [30])
    placement: list[list[int]] = [
        [DONGZHI],
        [300],
        [330],
        [0],
        [],
        [30],
        [60, 90],
        [120],
        [150],
        [180],
        [210],
        [240],
        [DONGZHI],
    ]
    months = build_lunar_months(
        new_moons_utc=[noon_utc8(d) for d in starts],
        principal_terms=terms_in_months(starts, placement),
    )
    assert summary(months) == [
        (2001, 11, False),
        (2001, 12, False),
        (2002, 1, False),
        (2002, 2, False),
        (2002, 3, False),
        (2002, 4, False),
        (2002, 5, False),
        (2002, 6, False),
        (2002, 7, False),
        (2002, 8, False),
        (2002, 9, False),
        (2002, 10, False),
    ]


def test_leap_month_after_month_11_belongs_to_the_previous_lunar_year() -> None:
    # 閏十一月 (the 2033 shape): month 1 of the span has no 中氣.
    starts = thirteen_month_span()
    placement: list[list[int]] = [[DONGZHI], []]
    placement.extend([longitude] for longitude in AFTER_DONGZHI)
    placement.append([DONGZHI])
    months = build_lunar_months(
        new_moons_utc=[noon_utc8(d) for d in starts],
        principal_terms=terms_in_months(starts, placement),
    )
    assert summary(months)[:4] == [
        (2001, 11, False),
        (2001, 11, True),
        (2001, 12, False),
        (2002, 1, False),
    ]
    # 正月 starts three months after 2001-12-15 (30 + 29 + 30 days).
    assert months[3].start_date == date(2002, 3, 14)


# --- Exact instants decide the civil date -------------------------------------------


def test_new_moon_just_before_midnight_starts_the_month_that_day() -> None:
    starts, _ = two_ordinary_years()
    placement = [[(DONGZHI + 30 * i) % 360] for i in range(25)]
    terms = terms_in_months(starts, placement)
    moons = [noon_utc8(d) for d in starts]
    # Month 5 nominally starts on 2002-05-12 (month 4 has 30 days). Its new moon at
    # 23:59:59 UTC+8 on 2002-05-11 starts it that day: month 4 → 29, month 5 → 30.
    assert starts[5] == date(2002, 5, 12)
    moons[5] = datetime(2002, 5, 11, 15, 59, 59, tzinfo=UTC)
    months = build_lunar_months(new_moons_utc=moons, principal_terms=terms)
    assert months[5].start_date == date(2002, 5, 11)
    assert (months[4].days, months[5].days) == (29, 30)


def test_new_moon_just_after_midnight_starts_the_month_the_next_day() -> None:
    starts, _ = two_ordinary_years()
    placement = [[(DONGZHI + 30 * i) % 360] for i in range(25)]
    terms = terms_in_months(starts, placement)
    moons = [noon_utc8(d) for d in starts]
    # New moon at 00:00:01 UTC+8 on 2002-05-11 → month 5 starts on 05-11.
    moons[5] = datetime(2002, 5, 10, 16, 0, 1, tzinfo=UTC)
    months = build_lunar_months(new_moons_utc=moons, principal_terms=terms)
    assert months[5].start_date == date(2002, 5, 11)
    assert (months[4].days, months[5].days) == (29, 30)
    # Two seconds earlier (23:59:59 UTC+8 on 05-10) the month would start on 05-10,
    # making month 4 only 28 days long, which the builder rejects.
    moons[5] = datetime(2002, 5, 10, 15, 59, 59, tzinfo=UTC)
    with pytest.raises(LunarBuildError):
        build_lunar_months(new_moons_utc=moons, principal_terms=terms)


def test_zhongqi_seconds_before_midnight_stays_in_the_earlier_month() -> None:
    # 13-month span; month 5 starts on 2002-05-12. Month 4's only 中氣 (穀雨, 30°) is at
    # 23:59:54 UTC+8 on 05-11 (the R-06 1979 大寒 shape): it belongs to month 4, so
    # month 5 is the first month without 中氣 and becomes the leap month. Rounded to
    # the minute it would land on 05-12 00:00 (month 5), and month 4 would wrongly
    # become the leap month instead.
    starts = thirteen_month_span()
    assert starts[5] == date(2002, 5, 12)
    placement: list[list[int]] = [
        [DONGZHI],
        [300],
        [330],
        [0],
        [],  # month 4: its 中氣 is added below at 05-11 23:59:54 UTC+8
        [],
        [60],
        [90],
        [120],
        [150],
        [180],
        [210],
        [240],
        [DONGZHI],
    ]
    late = PrincipalTermInstant(
        longitude_deg=30, instant_utc=datetime(2002, 5, 11, 15, 59, 54, tzinfo=UTC)
    )
    terms = sorted(
        [*terms_in_months(starts, placement), late], key=lambda t: t.instant_utc
    )
    months = build_lunar_months(
        new_moons_utc=[noon_utc8(d) for d in starts], principal_terms=terms
    )
    assert summary(months)[3:7] == [
        (2002, 2, False),
        (2002, 3, False),
        (2002, 3, True),
        (2002, 4, False),
    ]


# --- Input validation ----------------------------------------------------------------


def test_principal_term_must_be_a_zhongqi_longitude() -> None:
    with pytest.raises(ValueError, match="multiple of 30"):
        PrincipalTermInstant(
            longitude_deg=315, instant_utc=datetime(2002, 2, 4, tzinfo=UTC)
        )


def test_principal_term_rejects_naive_instants() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        PrincipalTermInstant(
            longitude_deg=0,
            instant_utc=datetime(2002, 3, 21, tzinfo=UTC).replace(tzinfo=None),
        )


def test_new_moons_must_be_in_time_order() -> None:
    starts, _ = two_ordinary_years()
    placement = [[(DONGZHI + 30 * i) % 360] for i in range(25)]
    moons = [noon_utc8(d) for d in starts]
    moons[3], moons[4] = moons[4], moons[3]
    with pytest.raises(LunarBuildError):
        build_lunar_months(
            new_moons_utc=moons, principal_terms=terms_in_months(starts, placement)
        )


def test_principal_terms_must_be_consecutive() -> None:
    starts, _ = two_ordinary_years()
    placement = [[(DONGZHI + 30 * i) % 360] for i in range(25)]
    terms = terms_in_months(starts, placement)
    del terms[7]
    with pytest.raises(LunarBuildError):
        build_lunar_months(
            new_moons_utc=[noon_utc8(d) for d in starts], principal_terms=terms
        )


def test_at_least_one_complete_span_is_required() -> None:
    starts = boundaries(date(2001, 12, 15), [30, 29, 30])
    placement = [[DONGZHI], [300], [330], [0]]
    with pytest.raises(LunarBuildError):
        build_lunar_months(
            new_moons_utc=[noon_utc8(d) for d in starts],
            principal_terms=terms_in_months(starts, placement),
        )
