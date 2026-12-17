"""Boundary-sensitivity flags (T125; FR-023; data-model §1.4; research R-08).

Moment and setting flags compare field snapshots of the result with a counterfactual
(plan R3-03, SPEC-003); the caller supplies the snapshots as isolated pure
sub-pipelines, so a counterfactual never re-runs the entry range checks or the clock
time-zone resolution:

- `NEAR_JIE_TRANSITION`: the instant is moved across the nearest jie (to `T − 1 min`
  when `t ≥ T`, else to `T`); only the solar-term / year / month snapshot is compared.
- `NEAR_SHICHEN_BOUNDARY`: the judgment time is moved across the nearest shichen
  boundary (`B − 1 min` when at or after it, else `B`; a tie takes the earlier
  boundary); the instant stays fixed, so only the shichen / day / lunar snapshot is
  compared.
- `LATE_ZI_HOUR`: `late_zi_day` is flipped and `late_zi_hour_stem_basis` kept.
- `TRUE_SOLAR_TIME_SENSITIVE` (grade A with a longitude): `true_solar_time` is flipped
  (research R-08): the judgment time moves between local standard time and the
  corrected time while the instant stays fixed, so only the shichen / day / lunar
  snapshot is compared (the solar terms never depend on it, FR-026).

Fact flags use the fixed `affected_fields` table of data-model §1.4: the birth-moment
column for `CalendarResult`, the conversion column for `LunarConversion`
(`lunar_conversion_flags`). A flag whose comparison changes no field is not emitted
(`affected_fields` is never empty).
Pure: no I/O, no clock.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import replace
from datetime import datetime, time, timedelta
from typing import Final

from hbof.calendar.domain.models import (
    BoundaryFlag,
    BoundaryFlagCode,
    CalendarRuleSettings,
    JieInterval,
    LateZiDay,
    LunarDate,
    MomentKind,
    ShichenCode,
    ShichenResult,
    YearBoundary,
    YearPillarByBoundary,
)

type FieldValues = Mapping[str, object]

_ONE_MINUTE: Final = timedelta(minutes=1)
#: Shichen boundaries within a day, as hours (24 = next midnight).
_SHICHEN_BOUNDARY_HOURS: Final = (0, 1, 3, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23, 24)
_FLIPPED_LATE_ZI_DAY: Final = {
    LateZiDay.ADVANCE: LateZiDay.NO_ADVANCE,
    LateZiDay.NO_ADVANCE: LateZiDay.ADVANCE,
}
_LEAP_FIELDS: Final = ("lunar_date_original", "lunar_date_effective")
_LOCAL_TABLE_FIELDS: Final = (
    "lunar_date_original",
    "lunar_date_effective",
    "year_pillar_by_boundary.lunar_new_year",
)
#: data-model §1.4, fixed table, `LunarConversion` column.
_CONVERSION_LEAP_FIELDS: Final = ("lunar_date",)
_CONVERSION_LOCAL_TABLE_FIELDS: Final = ("lunar_date", "lunar_year_info")


def _changed(current: FieldValues, counterfactual: FieldValues) -> tuple[str, ...]:
    """The fields of `current` (in its order) whose counterfactual value differs."""
    return tuple(
        name for name, value in current.items() if counterfactual.get(name) != value
    )


def _flag(
    code: BoundaryFlagCode,
    fields: tuple[str, ...],
    *,
    distance: timedelta | None = None,
    reference: datetime | None = None,
    related_setting: str | None = None,
    note_code: str | None = None,
) -> BoundaryFlag | None:
    if not fields:
        return None
    return BoundaryFlag(
        code=code,
        affected_fields=fields,
        distance_minutes=None if distance is None else distance // _ONE_MINUTE,
        reference_instant_utc=reference,
        related_setting=related_setting,
        note_code=note_code,
    )


def near_jie_transition(
    instant: datetime,
    interval: JieInterval,
    *,
    window_minutes: int,
    solar_fields: Callable[[datetime], FieldValues],
) -> BoundaryFlag | None:
    """The instant lies within `window_minutes` (inclusive) of its nearest jie."""
    term = min(
        (interval.start_jie, interval.end_jie),
        key=lambda jie: abs(instant - jie.instant_utc),
    )
    distance = abs(instant - term.instant_utc)
    if distance > timedelta(minutes=window_minutes):
        return None
    before = term.instant_utc - _ONE_MINUTE
    counterfactual = before if instant >= term.instant_utc else term.instant_utc
    return _flag(
        BoundaryFlagCode.NEAR_JIE_TRANSITION,
        _changed(solar_fields(instant), solar_fields(counterfactual)),
        distance=distance,
        reference=term.instant_utc,
        note_code=term.code.value,
    )


def near_shichen_boundary(
    judgment_local: datetime,
    instant: datetime,
    *,
    window_minutes: int,
    day_fields: Callable[[datetime], FieldValues],
) -> BoundaryFlag | None:
    """The judgment time lies within `window_minutes` of a shichen boundary.

    `reference_instant_utc` is the instant at which the boundary is reached.
    """
    midnight = datetime.combine(judgment_local.date(), time())
    boundary = min(
        (midnight + timedelta(hours=hour) for hour in _SHICHEN_BOUNDARY_HOURS),
        key=lambda moment: (abs(judgment_local - moment), moment),
    )
    distance = abs(judgment_local - boundary)
    if distance > timedelta(minutes=window_minutes):
        return None
    before = boundary - _ONE_MINUTE
    counterfactual = before if judgment_local >= boundary else boundary
    return _flag(
        BoundaryFlagCode.NEAR_SHICHEN_BOUNDARY,
        _changed(day_fields(judgment_local), day_fields(counterfactual)),
        distance=distance,
        reference=instant + (boundary - judgment_local),
    )


def late_zi_hour(
    shichen: ShichenResult,
    settings: CalendarRuleSettings,
    *,
    day_fields: Callable[[CalendarRuleSettings], FieldValues],
) -> BoundaryFlag | None:
    """Late zi: compare with `late_zi_day` flipped (hour-stem basis kept)."""
    if shichen.code is not ShichenCode.LATE_ZI:
        return None
    flipped = replace(settings, late_zi_day=_FLIPPED_LATE_ZI_DAY[settings.late_zi_day])
    return _flag(
        BoundaryFlagCode.LATE_ZI_HOUR,
        _changed(day_fields(settings), day_fields(flipped)),
        related_setting="late_zi_day",
    )


def true_solar_time_sensitive(
    judgment_local: datetime,
    counterfactual_local: datetime | None,
    *,
    day_fields: Callable[[datetime], FieldValues],
) -> BoundaryFlag | None:
    """Switching true solar time would change the shichen, the date or a pillar.

    `counterfactual_local` is the judgment time under the other `true_solar_time`
    value; `None` (no longitude) means the flag cannot be judged.
    """
    if counterfactual_local is None:
        return None
    return _flag(
        BoundaryFlagCode.TRUE_SOLAR_TIME_SENSITIVE,
        _changed(day_fields(judgment_local), day_fields(counterfactual_local)),
        related_setting="true_solar_time",
    )


def year_boundary_differs(by_boundary: YearPillarByBoundary) -> BoundaryFlag | None:
    """Both year pillars are known and differ."""
    lichun, lunar_new_year = by_boundary.lichun, by_boundary.lunar_new_year
    if lichun is None or lunar_new_year is None or lichun == lunar_new_year:
        return None
    return _flag(
        BoundaryFlagCode.YEAR_BOUNDARY_DIFFERS,
        ("year_pillar",),
        related_setting="year_boundary",
    )


def dst_in_effect(kind: MomentKind, *, in_dst: bool) -> BoundaryFlag | None:
    """A grade-A instant, or any part of a window, is in positive DST."""
    if not in_dst:
        return None
    if kind is MomentKind.INSTANT:
        fields: tuple[str, ...] = ("moment.local_standard",)
    else:
        fields = ("moment.window_start_utc", "moment.window_end_utc")
    return _flag(BoundaryFlagCode.DST_IN_EFFECT, fields)


def leap_month(
    original: LunarDate | None, effective: LunarDate | None
) -> BoundaryFlag | None:
    """The non-null lunar dates that fall in a leap month."""
    fields = tuple(
        name
        for name, value in zip(_LEAP_FIELDS, (original, effective), strict=True)
        if value is not None and value.is_leap_month
    )
    return _flag(BoundaryFlagCode.LEAP_MONTH, fields)


def local_lunar_table_may_differ(
    *, has_local_table: bool, settings: CalendarRuleSettings
) -> BoundaryFlag | None:
    """The birth zone's region keeps its own lunar table (research R-11)."""
    if not has_local_table:
        return None
    fields = _LOCAL_TABLE_FIELDS
    if settings.year_boundary is YearBoundary.LUNAR_NEW_YEAR:
        fields = (*fields, "year_pillar")
    return _flag(BoundaryFlagCode.LOCAL_LUNAR_TABLE_MAY_DIFFER, fields)


def lunar_conversion_flags(
    lunar: LunarDate, *, has_local_table: bool
) -> tuple[BoundaryFlag, ...]:
    """The only flags of a Gregorian ↔ lunar conversion: `LEAP_MONTH`, then
    `LOCAL_LUNAR_TABLE_MAY_DIFFER` (the zone's region keeps its own table, R-11)."""
    flags = (
        _flag(
            BoundaryFlagCode.LEAP_MONTH,
            _CONVERSION_LEAP_FIELDS if lunar.is_leap_month else (),
        ),
        _flag(
            BoundaryFlagCode.LOCAL_LUNAR_TABLE_MAY_DIFFER,
            _CONVERSION_LOCAL_TABLE_FIELDS if has_local_table else (),
        ),
    )
    return tuple(flag for flag in flags if flag is not None)
