"""QA-001: the tzdb source rules agree with the compiled TZif data for every zone.

FR-002, FR-003, SPEC-006; owner approval 2026-12-23. For every name the system accepts,
at every transition from 1900 to 2100 and between transitions:

- standard offset + SAVE equals `ZoneInfo.utcoffset()`;
- SAVE != 0 equals the `isdst` flag that zic compiled into the TZif file. The flag is
  read here from the file itself (RFC 9636), including its POSIX TZ footer for the years
  after the last stored transition, because `zoneinfo` does not expose it.

Both files come from the locked `tzdata` package but are read by separate code: the
TZif data never passes through the parser under test.
"""

from __future__ import annotations

import calendar
import functools
import importlib.resources
import re
import struct
from bisect import bisect_right
from datetime import UTC, datetime, timedelta
from itertools import pairwise
from pathlib import Path

import pytest

from hbof.calendar.timezone import tzdb_rules
from hbof.calendar.timezone.resolver import load_zone, offset_periods
from hbof.calendar.timezone.tzdb_rules import parse_tzdb_source, rule_offsets

H = timedelta(hours=1)
SECOND = timedelta(seconds=1)
EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
START = datetime(1900, 1, 1, tzinfo=UTC)
END = datetime(2101, 1, 1, tzinfo=UTC)
PACKAGE = importlib.resources.files("tzdata")
ZONE_NAMES = PACKAGE.joinpath("zones").read_text(encoding="utf-8").split()

# --- TZif reader (RFC 9636), independent of the code under test ----------------------

type Transition = tuple[datetime, bool]

_FOOTER = re.compile(
    r"(?:<[^>]+>|[A-Za-z]+)(?P<std>[-+\d:]+)"
    r"(?:(?:<[^>]+>|[A-Za-z]+)(?P<dst>[-+\d:]+)?,(?P<start>[^,]+),(?P<end>[^,]+))?"
)


def _posix_seconds(text: str) -> int:
    sign = -1 if text.startswith("-") else 1
    parts = [int(part) for part in text.lstrip("+-").split(":")]
    return sign * sum(p * u for p, u in zip(parts, (3600, 60, 1), strict=False))


def _posix_local(rule: str, year: int) -> datetime:
    """`Mm.w.d/time` in `year` as a clock reading (labelled UTC)."""
    day_rule, _, clock = rule.partition("/")
    month, week, weekday = (int(part) for part in day_rule[1:].split("."))
    sunday_first = calendar.Calendar(calendar.SUNDAY).itermonthdays2(year, month)
    # `itermonthdays2` counts Monday as 0; POSIX counts Sunday as 0.
    days = [day for day, wd in sunday_first if day and (wd + 1) % 7 == weekday]
    day = days[min(week, len(days)) - 1]
    seconds = _posix_seconds(clock or "2")
    return datetime(year, month, day, tzinfo=UTC) + timedelta(seconds=seconds)


def _footer_transitions(footer: str, after: datetime) -> list[Transition]:
    match = _FOOTER.fullmatch(footer)
    assert match, footer
    if match["start"] is None:
        return []
    # POSIX offsets are positive west of Greenwich.
    standard = timedelta(seconds=-_posix_seconds(match["std"]))
    daylight = (
        timedelta(seconds=-_posix_seconds(match["dst"]))
        if match["dst"]
        else standard + H
    )
    changes = [
        change
        for year in range(after.year, END.year + 1)
        for change in (
            (_posix_local(match["start"], year) - standard, True),
            (_posix_local(match["end"], year) - daylight, False),
        )
    ]
    return sorted(change for change in changes if change[0] > after)


@functools.cache
def _read_isdst(data: bytes) -> tuple[bool, list[Transition]]:
    """The first `isdst` flag and every `(instant, isdst)` transition."""

    def counts(at: int) -> tuple[int, ...]:
        assert data[at : at + 4] == b"TZif"
        return struct.unpack(">6l", data[at + 20 : at + 44])

    utc, std, leap, times, types, chars = counts(0)
    second = 44 + times * 5 + types * 6 + chars + leap * 8 + std + utc
    utc, std, leap, times, types, chars = counts(second)
    at = second + 44
    instants = struct.unpack(f">{times}q", data[at : at + times * 8])
    at += times * 8
    indices = data[at : at + times]
    at += times
    flags = [bool(data[at + index * 6 + 4]) for index in range(types)]
    footer = data[at + types * 6 + chars + leap * 12 + std + utc :].decode().strip()
    stored = [
        (EPOCH + timedelta(seconds=instant), flags[index])
        for instant, index in zip(instants, indices, strict=True)
        if instant > -(10**11)
    ]
    last = stored[-1][0] if stored else START
    return flags[0], stored + _footer_transitions(footer, last)


def _probes(changes: list[Transition]) -> list[datetime]:
    """Each transition, the second before it, and the middle of each period."""
    inside = [instant for instant, _ in changes if START < instant < END]
    edges = [START, *inside, END]
    middles = [low + (high - low) // 2 for low, high in pairwise(edges)]
    return [START, *middles, *inside, *(instant - SECOND for instant in inside)]


@pytest.fixture(scope="module")
def disagreements() -> dict[str, list[str]]:
    """Every probe at which the source rules and the TZif data disagree, by check."""
    found: dict[str, list[str]] = {"offset": [], "isdst": [], "resolver": []}
    for name in ZONE_NAMES:
        zone = load_zone(name)
        data = PACKAGE.joinpath("zoneinfo", *name.split("/")).read_bytes()
        first, changes = _read_isdst(data)
        instants = [instant for instant, _ in changes]
        for probe in _probes(changes):
            index = bisect_right(instants, probe)
            isdst = changes[index - 1][1] if index else first
            total = probe.astimezone(zone).utcoffset()
            standard, save = rule_offsets(name, probe)
            where = f"{name} {probe}: {standard} + {save}, {total}, isdst={isdst}"
            if standard + save != total:
                found["offset"].append(where)
            if (save != timedelta(0)) is not isdst:
                found["isdst"].append(where)
            (span,) = offset_periods(zone, probe, probe + SECOND)
            positive = save > timedelta(0)
            if (span.standard_offset, span.is_dst) != (
                standard if positive else total,
                positive,
            ):
                found["resolver"].append(where)
    return found


def test_every_accepted_name_is_covered() -> None:
    assert len(ZONE_NAMES) == len(set(ZONE_NAMES)) == 598


def test_standard_offset_plus_save_is_the_utc_offset(
    disagreements: dict[str, list[str]],
) -> None:
    assert disagreements["offset"] == []


def test_save_agrees_with_the_tzif_isdst_flag(
    disagreements: dict[str, list[str]],
) -> None:
    assert disagreements["isdst"] == []


def test_resolver_uses_the_rules_and_keeps_negative_save_as_standard(
    disagreements: dict[str, list[str]],
) -> None:
    assert disagreements["resolver"] == []


# --- Source format -------------------------------------------------------------------


def _at(text: str) -> datetime:
    return datetime.fromisoformat(text).replace(tzinfo=UTC)


def _periods(*lines: str) -> list[tuple[datetime, timedelta, timedelta]]:
    periods = parse_tzdb_source("\n".join(lines)).periods("Test/Zone")
    return [(p.start_utc, p.standard, p.save) for p in periods][1:]


@pytest.mark.parametrize(
    ("suffix", "instant"),
    [
        ("", "2000-03-01T00:00"),
        ("w", "2000-03-01T00:00"),
        ("s", "2000-03-01T01:00"),
        ("u", "2000-03-01T03:00"),
        ("g", "2000-03-01T03:00"),
        ("z", "2000-03-01T03:00"),
    ],
)
def test_until_and_at_suffixes(suffix: str, instant: str) -> None:
    """03:00 with STDOFF 2 and SAVE 1: wall clock, standard time or UTC."""
    until = _periods(f"Z Test/Zone 2 1 X 2000 Mar 1 3{suffix}", "5 - Y")
    assert until == [(_at(instant), 5 * H, 0 * H)]
    rules = _periods(
        "R r 1990 o - Ja 1 0 1 S",
        f"R r 2000 o - Mar 1 3{suffix} 0 -",
        "Z Test/Zone 2 r X",
    )
    assert rules[-1] == (_at(instant), 2 * H, 0 * H)


@pytest.mark.parametrize(
    ("on", "day"),
    [
        ("9", "2026-03-09"),
        ("lastSu", "2026-03-29"),
        ("lastSunday", "2026-03-29"),
        ("Su>=8", "2026-03-08"),
        ("M>=31", "2026-04-06"),
        ("Sa<=6", "2026-02-28"),
    ],
)
def test_day_of_month_forms(on: str, day: str) -> None:
    periods = _periods(f"R r 2026 o - Mar {on} 0u 1 S", "Z Test/Zone 0 r X")
    assert periods == [(_at(f"{day}T00:00"), 0 * H, H)]


def test_rule_in_force_carries_over_to_the_next_zone_line() -> None:
    """The summer rule began under the old line and still applies under the new one."""
    periods = _periods(
        "R r 2000 o - Ap 1 0u 1 S",
        "R r 2000 o - O 1 0u 0 -",
        "Z Test/Zone 3 - X 2000 Jul 1 0u",
        "2 r X",
    )
    assert periods == [
        (_at("2000-07-01T00:00"), 2 * H, H),
        (_at("2000-10-01T00:00"), 2 * H, 0 * H),
    ]


def test_zone_line_and_rule_at_the_same_wall_time_are_one_change() -> None:
    """00:00 with offset 3 starts STDOFF 2, and 00:00 also starts SAVE 1."""
    periods = _periods("R r 1999 o - O 3 0 1 S", "Z Test/Zone 3 - X 1999 O 3", "2 r X")
    assert periods == [(_at("1999-10-02T21:00"), 2 * H, H)]


@pytest.mark.parametrize(
    "text",
    [
        "R r 2000 o - Ap 1 0x 1 S",
        "R r 2000 o - Ju 1 0 1 S",
        "R r 2000 o - Ap 1 0 1",
        "R r 2000 o - Ap Su=1 0 1 S",
        "Z Test/Zone 0 - X 2000",
        "Z Test/Zone 0 - X\n1 - Y",
        "Z Test/Zone 0 missing X",
        "Q unknown",
    ],
)
def test_unreadable_source_is_an_error(text: str) -> None:
    with pytest.raises(ValueError, match="tzdata.zi"):
        parse_tzdb_source(text)


def test_missing_source_file_is_an_error(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(tzdb_rules, "_source_file", lambda: tmp_path / "tzdata.zi")
    tzdb_rules._source.cache_clear()
    tzdb_rules._periods.cache_clear()
    try:
        with pytest.raises(FileNotFoundError):
            rule_offsets("Asia/Taipei", START)
    finally:
        tzdb_rules._source.cache_clear()
        tzdb_rules._periods.cache_clear()


def test_instants_after_the_expanded_years_are_refused() -> None:
    assert rule_offsets("Europe/Paris", _at("2101-07-01T00:00")) == (H, H)
    with pytest.raises(ValueError, match="2101"):
        rule_offsets("Europe/Paris", _at("2102-01-01T00:00"))
