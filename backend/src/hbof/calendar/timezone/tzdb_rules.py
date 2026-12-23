"""Standard offset and SAVE of a zone, read from the tzdb source rules (FR-003, R-11).

Compiled TZif files do not store the standard offset, so `ZoneInfo.dst()` can only
estimate it: under double summer time, or when a zone changes its standard time while
daylight saving time applies, the estimate is an hour off (QA-001). The locked `tzdata`
package also ships the rules the TZif files were compiled from, `tzdata.zi`. This module
reads that file and expands each zone the way zic(8) does; the UTC offset and every
instant conversion stay with `ZoneInfo`.

The file is read on first use and kept. A missing file or a line that is not understood
raises instead of falling back to an estimate.
"""

from __future__ import annotations

import calendar
import functools
import importlib.resources
import re
from bisect import bisect_right
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, time, timedelta
from importlib.resources.abc import Traversable
from typing import Final

_ZERO: Final = timedelta(0)
_MONTHS: Final = tuple(name.lower() for name in calendar.month_name[1:])
_WEEKDAYS: Final = tuple(name.lower() for name in calendar.day_name)
#: Rules without an end are expanded up to this year: supported dates end in 2100 and a
#: clock window reaches one day further.
_LAST_YEAR: Final = 2101
_DURATION: Final = re.compile(r"(-?)(\d+)(?::(\d+))?(?::(\d+))?")
_DAY: Final = re.compile(r"last([A-Za-z]+)|([A-Za-z]+)([<>])=(\d+)|(\d+)")
_CLOCK: Final = re.compile(r"(-|-?[\d:]+)([wsugz]?)")


def _duration(text: str) -> timedelta:
    """`-`, `1`, `-0:25:21`."""
    if text == "-":
        return _ZERO
    match = _DURATION.fullmatch(text)
    if match is None:
        raise ValueError(f"not a duration: {text}")
    sign, hours, minutes, seconds = match.groups(default="0")
    value = timedelta(hours=int(hours), minutes=int(minutes), seconds=int(seconds))
    return -value if sign == "-" else value


def _keyword(text: str, words: Sequence[str]) -> int:
    """The index of the word that `text` abbreviates; it must fit exactly one."""
    matches = [i for i, word in enumerate(words) if word.startswith(text.lower())]
    if len(matches) != 1:
        raise ValueError(f"unknown or ambiguous keyword: {text}")
    return matches[0]


def _day(year: int, month: int, text: str) -> date:
    """`9`, `lastSu`, `Su>=8`, `Sa<=6`; the last two may leave the month."""
    match = _DAY.fullmatch(text)
    if match is None:
        raise ValueError(f"not a day: {text}")
    last, weekday, direction, bound, number = match.groups()
    if number:
        return date(year, month, int(number))
    if last:
        weekday, direction = last, "<"
        bound = calendar.monthrange(year, month)[1]
    start = date(year, month, int(bound))
    ahead = (_keyword(weekday, _WEEKDAYS) - start.weekday()) % 7
    return start + timedelta(days=ahead if direction == ">" or not ahead else ahead - 7)


@dataclass(frozen=True, slots=True)
class _Clock:
    """An AT or UNTIL reading and the clock it is read on."""

    #: The reading, labelled UTC whatever its clock is.
    reading: datetime
    suffix: str

    @classmethod
    def parse(cls, year: int, month: str, day: str, clock: str) -> _Clock:
        match = _CLOCK.fullmatch(clock)
        if match is None:
            raise ValueError(f"not a time of day: {clock}")
        on = _day(year, _keyword(month, _MONTHS) + 1, day)
        midnight = datetime.combine(on, time(), tzinfo=UTC)
        return cls(midnight + _duration(match[1]), match[2])

    def instant(self, standard: timedelta, save: timedelta) -> datetime:
        """The UTC instant, given the offsets in force just before it."""
        if self.suffix in ("u", "g", "z"):
            return self.reading
        if self.suffix == "s":
            return self.reading - standard
        return self.reading - standard - save


@dataclass(frozen=True, slots=True)
class _Change:
    """One yearly occurrence of a Rule line: `save` applies from `at`."""

    at: _Clock
    save: timedelta


def _rule_changes(fields: Sequence[str]) -> list[_Change]:
    """`FROM TO - IN ON AT SAVE LETTER`, one change per year."""
    first, to, reserved, month, day, clock, save, _letter = fields
    if reserved != "-":
        raise ValueError(f"unknown rule type: {reserved}")
    if to.isdigit():
        last = int(to)
    else:
        last = (int(first), _LAST_YEAR)[_keyword(to, ("only", "maximum"))]
    return [
        _Change(_Clock.parse(year, month, day, clock), _duration(save))
        for year in range(int(first), min(last, _LAST_YEAR) + 1)
    ]


@dataclass(frozen=True, slots=True)
class _ZoneLine:
    """`STDOFF RULES FORMAT [UNTIL]`; RULES names a rule set or is a fixed SAVE."""

    standard: timedelta
    rule_set: str | None
    fixed_save: timedelta
    until: _Clock | None

    @classmethod
    def parse(cls, fields: Sequence[str]) -> _ZoneLine:
        standard, rules, _format, *until = fields
        named = rules != "-" and _DURATION.fullmatch(rules) is None
        end = None
        if until:
            year, month, day, clock = (*until, *("Jan", "1", "0")[len(until) - 1 :])
            end = _Clock.parse(int(year), month, day, clock)
        return cls(
            standard=_duration(standard),
            rule_set=rules if named else None,
            fixed_save=_ZERO if named else _duration(rules),
            until=end,
        )


@dataclass(frozen=True, slots=True)
class RulePeriod:
    """From `start_utc` to the next period: UTC offset = `standard` + `save`."""

    start_utc: datetime
    standard: timedelta
    save: timedelta

    @property
    def utc_offset(self) -> timedelta:
        return self.standard + self.save


def _merge_simultaneous(periods: Sequence[RulePeriod]) -> tuple[RulePeriod, ...]:
    """Join changes that the wall clock shows at the same moment (zic `writezone`).

    A new zone line and a rule can both apply at, say, 00:00 wall clock. Expanded one
    after the other they are an hour apart in UTC, but they are a single change: the
    first instant with the final offsets (`America/Argentina/Buenos_Aires` 1999-10-03).
    """
    merged: list[RulePeriod] = []
    for period in periods:
        if len(merged) > 1:
            before, previous = merged[-2:]
            shown = period.start_utc + previous.utc_offset
            if shown <= previous.start_utc + before.utc_offset:
                merged[-1] = replace(period, start_utc=previous.start_utc)
                continue
        merged.append(period)
    return tuple(merged)


@dataclass(frozen=True, slots=True)
class TzdbSource:
    """The parsed source file."""

    rules: Mapping[str, Sequence[_Change]]
    zones: Mapping[str, Sequence[_ZoneLine]]
    links: Mapping[str, str]

    def periods(self, name: str) -> tuple[RulePeriod, ...]:
        """Every period of the zone or link `name`, in time order (as zic `outzone`)."""
        periods: list[RulePeriod] = []
        start = datetime.min.replace(tzinfo=UTC)
        for line in self.zones[self.links.get(name, name)]:
            standard, save = line.standard, line.fixed_save
            opening, later = save, list[RulePeriod]()
            for change in self.rules[line.rule_set] if line.rule_set else ():
                at = change.at.instant(standard, save)
                if line.until and at >= line.until.instant(standard, save):
                    break
                save = change.save
                if at <= start:  # began under an earlier line and carries over
                    opening = save
                else:
                    later.append(RulePeriod(at, standard, save))
            periods += [RulePeriod(start, standard, opening), *later]
            if line.until:
                start = line.until.instant(standard, save)
        return _merge_simultaneous(periods)


def parse_tzdb_source(text: str) -> TzdbSource:
    """Parse the compact `tzdata.zi` form of the tzdb source (zic(8) input)."""
    rules: dict[str, list[_Change]] = {}
    zones: dict[str, list[_ZoneLine]] = {}
    links: dict[str, str] = {}
    open_zone: list[_ZoneLine] | None = None  # its last line has an UNTIL
    for number, line in enumerate(text.splitlines(), start=1):
        fields = line.split()
        if not fields or line.startswith("#"):
            continue
        try:
            if open_zone is not None:
                open_zone.append(_ZoneLine.parse(fields))
            elif fields[0] == "R":
                rules.setdefault(fields[1], []).extend(_rule_changes(fields[2:]))
            elif fields[0] == "Z":
                open_zone = zones[fields[1]] = [_ZoneLine.parse(fields[2:])]
            elif fields[0] == "L":
                _, target, link = fields
                links[link] = target
            else:
                raise ValueError(f"unknown line type: {fields[0]}")
        except (ValueError, IndexError) as error:
            raise ValueError(f"tzdata.zi line {number}: {error}") from error
        if open_zone is not None and open_zone[-1].until is None:
            open_zone = None
    if open_zone is not None:
        raise ValueError("tzdata.zi ends inside a zone")
    used = {line.rule_set for lines in zones.values() for line in lines} - {None}
    if missing := (used - rules.keys()) | (set(links.values()) - zones.keys()):
        raise ValueError(f"tzdata.zi lacks these names: {missing}")
    for changes in rules.values():
        changes.sort(key=lambda change: change.at.reading)
    return TzdbSource(rules=rules, zones=zones, links=links)


def _source_file() -> Traversable:
    return importlib.resources.files("tzdata").joinpath("zoneinfo", "tzdata.zi")


@functools.cache
def _source() -> TzdbSource:
    return parse_tzdb_source(_source_file().read_text(encoding="utf-8"))


@functools.cache
def _periods(name: str) -> tuple[RulePeriod, ...]:
    return _source().periods(name)


def rule_offsets(name: str, instant: datetime) -> tuple[timedelta, timedelta]:
    """`(standard offset, SAVE)` of the packaged zone `name` at `instant`.

    SAVE is as the source states it, so it can be negative (SPEC-006 is applied by the
    resolver).
    """
    if instant.year > _LAST_YEAR:
        raise ValueError(f"tzdb rules are expanded up to {_LAST_YEAR} only")
    periods = _periods(name)
    index = bisect_right(periods, instant, key=lambda period: period.start_utc)
    period = periods[index - 1]
    return period.standard, period.save
