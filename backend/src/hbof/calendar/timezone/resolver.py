"""Time-zone adapter: the locked `tzdata` package (research R-10, R-11).

The tz database version reported in every result (`tzdb_version`) is the IANA release
of the pinned `tzdata` package (`tzdata.IANA_VERSION`, e.g. `2026f`), never the
operating system's zoneinfo, whose release can differ from the locked one and is what
`PYTHONTZPATH` / `zoneinfo.TZPATH` point at.

Zones are read from the same package only: a name is valid exactly when it is listed in
the package's `zones` file, and its TZif data is loaded from the package resources
(`ZoneInfo.from_file`), so neither `PYTHONTZPATH` nor the OS zoneinfo can change a
result (tasks T097).

Clock time → instant (User Story 1, FR-001–FR-004). A naive clock reading is resolved
with both PEP 495 folds:

- A reading that round-trips under exactly one offset is an ordinary time; a given
  `occurrence` does not apply and is ignored (`occurrence = None`, plan R9).
- A reading that round-trips under two different offsets is repeated: without an
  `occurrence` it raises `CAL_AMBIGUOUS_LOCAL_TIME` whose candidates hold only the
  occurrence, the UTC offset and the DST state (S-1, no date or time); fold 0 is the
  first occurrence.
- A reading that round-trips under neither offset is skipped:
  `CAL_NONEXISTENT_LOCAL_TIME` with the offsets before and after the gap and the
  number of skipped minutes.

Clock window → instant set (User Story 3, data-model §2.3, plan R2, R14): the offset
periods around the window are found by sampling and bisection, then each period
contributes the instants whose reading lies in the window (`window_spans`).

Standard offset (FR-003, plan R3-06): only a positive `dst()` is daylight saving time
(`standard_offset = utcoffset − dst`); a zero, missing or negative `dst()` — e.g.
`Europe/Dublin` winter GMT, which the tz database marks `dst = −1h` — is standard time
(`standard_offset = utcoffset`).
"""

from __future__ import annotations

import functools
import importlib.resources
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta, timezone
from typing import Final
from zoneinfo import ZoneInfo

import tzdata

from hbof.calendar.domain.data_quality import OffsetSpan, window_spans
from hbof.calendar.domain.errors import CalendarError, CalendarErrorCode
from hbof.calendar.domain.models import Occurrence

_TZDATA_PACKAGE: Final = "tzdata"
_ZERO: Final = timedelta(0)
_MINUTE_SECONDS: Final = 60
#: Offset-period sampling step and the margin around a clock window: every UTC offset
#: is within ±1 day, so the instants of a window lie inside `[start − 1 d, end + 1 d)`.
_SAMPLE_STEP: Final = timedelta(minutes=15)
_WINDOW_MARGIN: Final = timedelta(days=1)


def tzdb_version() -> str:
    """The IANA release of the packaged tz database (`2026f` for tzdata 2026.6)."""
    return tzdata.IANA_VERSION


@functools.cache
def _zone_names() -> frozenset[str]:
    """Every zone name the packaged tz database ships (its `zones` index file)."""
    text = (
        importlib.resources.files(_TZDATA_PACKAGE)
        .joinpath("zones")
        .read_text(encoding="utf-8")
    )
    return frozenset(line.strip() for line in text.splitlines() if line.strip())


@functools.cache
def _packaged_zone(name: str) -> ZoneInfo:
    """Load a listed zone from the package resources (never from `TZPATH`)."""
    resource = importlib.resources.files(_TZDATA_PACKAGE).joinpath(
        "zoneinfo", *name.split("/")
    )
    with resource.open("rb") as handle:
        return ZoneInfo.from_file(handle, key=name)


def load_zone(name: str | None) -> ZoneInfo:
    """The zone called `name` (R-10 point 3 for the birth-moment query).

    `None`, `""` and blank strings raise `CAL_TIMEZONE_MISSING`; any other string not
    listed by the packaged tz database raises `CAL_TIMEZONE_INVALID`. Neither error
    carries the name (FR-032).
    """
    if name is None or not name.strip():
        raise CalendarError(CalendarErrorCode.TIMEZONE_MISSING)
    if name not in _zone_names():
        raise CalendarError(CalendarErrorCode.TIMEZONE_INVALID)
    return _packaged_zone(name)


def format_offset(offset: timedelta) -> str:
    """`±HH:MM`, or `±HH:MM:SS` when the offset has seconds (LMT, data-model §0)."""
    total = int(offset.total_seconds())
    sign = "-" if total < 0 else "+"
    hours, rest = divmod(abs(total), 3600)
    minutes, seconds = divmod(rest, 60)
    text = f"{sign}{hours:02d}:{minutes:02d}"
    return f"{text}:{seconds:02d}" if seconds else text


@dataclass(frozen=True, slots=True, kw_only=True)
class LocalTimeResolution:
    """A clock reading resolved to one instant (data-model §2.3, `kind = instant`)."""

    instant_utc: datetime
    utc_offset: timedelta
    standard_offset: timedelta
    is_dst: bool
    occurrence: Occurrence | None

    @property
    def local_standard(self) -> datetime:
        """`instant_utc + standard_offset`, as a naive local date-time (FR-003)."""
        return self.instant_utc.replace(tzinfo=None) + self.standard_offset

    @property
    def clock_local(self) -> datetime:
        """The clock reading with its effective offset attached."""
        return self.instant_utc.astimezone(timezone(self.utc_offset))


@dataclass(frozen=True, slots=True)
class _Reading:
    """One fold of a clock reading: its candidate instant and offsets."""

    instant_utc: datetime
    utc_offset: timedelta
    dst: timedelta | None

    @property
    def is_dst(self) -> bool:
        return self.dst is not None and self.dst > _ZERO

    @property
    def standard_offset(self) -> timedelta:
        dst = self.dst
        if dst is not None and dst > _ZERO:
            return self.utc_offset - dst
        return self.utc_offset


def _reading(zone: ZoneInfo, local: datetime, fold: int) -> _Reading:
    aware = local.replace(tzinfo=zone, fold=fold)
    offset = aware.utcoffset()
    if offset is None:  # a ZoneInfo always has an offset
        raise ValueError("zone returned no UTC offset")
    instant = (local - offset).replace(tzinfo=UTC)
    # The offsets in effect at that instant (identical to `aware`'s when it exists).
    actual = instant.astimezone(zone)
    actual_offset = actual.utcoffset()
    if actual_offset is None:
        raise ValueError("zone returned no UTC offset")
    return _Reading(instant_utc=instant, utc_offset=actual_offset, dst=actual.dst())


def _exists(zone: ZoneInfo, local: datetime, reading: _Reading) -> bool:
    return reading.instant_utc.astimezone(zone).replace(tzinfo=None) == local


def _offset_details(zone: ZoneInfo, local: datetime) -> dict[str, object]:
    before = local.replace(tzinfo=zone, fold=0).utcoffset()
    after = local.replace(tzinfo=zone, fold=1).utcoffset()
    if before is None or after is None:
        raise ValueError("zone returned no UTC offset")
    gap_seconds = int((after - before).total_seconds())
    return {
        "offset_before": format_offset(before),
        "offset_after": format_offset(after),
        "gap_minutes": -(-gap_seconds // _MINUTE_SECONDS),
    }


type _State = tuple[timedelta, timedelta | None]


def _state(zone: ZoneInfo, instant: datetime) -> _State:
    """`(utcoffset, dst)` in effect at `instant`."""
    local = instant.astimezone(zone)
    offset = local.utcoffset()
    if offset is None:
        raise ValueError("zone returned no UTC offset")
    return offset, local.dst()


def _span(start: datetime, end: datetime, state: _State) -> OffsetSpan:
    reading = _Reading(instant_utc=start, utc_offset=state[0], dst=state[1])
    return OffsetSpan(
        start_utc=start,
        end_utc=end,
        utc_offset=reading.utc_offset,
        standard_offset=reading.standard_offset,
        is_dst=reading.is_dst,
    )


def _first_change(zone: ZoneInfo, low: datetime, high: datetime) -> datetime:
    """The first whole second in `(low, high]` whose state differs from `low`'s.

    `high`'s state differs from `low`'s; tz database transitions fall on whole seconds.
    """
    state = _state(zone, low)
    low_second, high_second = 0, int((high - low).total_seconds())
    while high_second - low_second > 1:
        middle = (low_second + high_second) // 2
        if _state(zone, low + timedelta(seconds=middle)) == state:
            low_second = middle
        else:
            high_second = middle
    return low + timedelta(seconds=high_second)


def offset_periods(
    zone: ZoneInfo, start_utc: datetime, end_utc: datetime
) -> tuple[OffsetSpan, ...]:
    """`[start_utc, end_utc)` cut into time-ordered spans of constant offset and DST.

    The state is sampled every `_SAMPLE_STEP` and every change is bisected to the
    second. Two transitions closer than one step that restore the earlier state would
    be missed; the tz database has none (its closest transitions are hours apart).
    """
    spans: list[OffsetSpan] = []
    period_start, state = start_utc, _state(zone, start_utc)
    probe = start_utc
    while probe < end_utc:
        step_end = min(probe + _SAMPLE_STEP, end_utc)
        if _state(zone, step_end) == state:
            probe = step_end
            continue
        change = _first_change(zone, probe, step_end)
        if change >= end_utc:
            break
        spans.append(_span(period_start, change, state))
        period_start, state, probe = change, _state(zone, change), change
    spans.append(_span(period_start, end_utc, state))
    return tuple(spans)


def resolve_clock_window(
    zone: ZoneInfo, clock_start: datetime, clock_end: datetime
) -> tuple[OffsetSpan, ...]:
    """The real instants whose clock reading lies in `[clock_start, clock_end)`.

    data-model §2.3, plan R2: skipped readings are excluded, repeated readings are both
    included, and only an empty set raises `CAL_NONEXISTENT_LOCAL_TIME` (details as in
    FR-004, at the window start). Never raises `CAL_AMBIGUOUS_LOCAL_TIME`.
    """
    if clock_start.tzinfo is not None or clock_end.tzinfo is not None:
        raise ValueError("the clock window must be naive local date-times")
    periods = offset_periods(
        zone,
        (clock_start - _WINDOW_MARGIN).replace(tzinfo=UTC),
        (clock_end + _WINDOW_MARGIN).replace(tzinfo=UTC),
    )
    spans = window_spans(clock_start, clock_end, periods)
    if not spans:
        raise CalendarError(
            CalendarErrorCode.NONEXISTENT_LOCAL_TIME,
            _offset_details(zone, clock_start),
        )
    return spans


def resolve_local_time(
    zone: ZoneInfo, local: datetime, occurrence: Occurrence | None = None
) -> LocalTimeResolution:
    """Resolve a naive clock reading in `zone` to one instant (FR-001–FR-004)."""
    if local.tzinfo is not None:
        raise ValueError("the clock reading must be a naive local date-time")
    readings = [_reading(zone, local, fold) for fold in (0, 1)]
    existing = [reading for reading in readings if _exists(zone, local, reading)]
    distinct = {reading.instant_utc: reading for reading in existing}
    if not distinct:
        raise CalendarError(
            CalendarErrorCode.NONEXISTENT_LOCAL_TIME, _offset_details(zone, local)
        )
    applied: Occurrence | None = None
    if len(distinct) == 1:
        chosen = existing[0]
    else:
        first, second = sorted(distinct.values(), key=lambda item: item.instant_utc)
        if occurrence is None:
            raise CalendarError(
                CalendarErrorCode.AMBIGUOUS_LOCAL_TIME,
                {
                    "candidates": [
                        {
                            "occurrence": which.value,
                            "utc_offset": format_offset(reading.utc_offset),
                            "is_dst": reading.is_dst,
                        }
                        for which, reading in (
                            (Occurrence.FIRST, first),
                            (Occurrence.SECOND, second),
                        )
                    ]
                },
            )
        chosen = first if occurrence is Occurrence.FIRST else second
        applied = occurrence
    return LocalTimeResolution(
        instant_utc=chosen.instant_utc,
        utc_offset=chosen.utc_offset,
        standard_offset=chosen.standard_offset,
        is_dst=chosen.is_dst,
        occurrence=applied,
    )
