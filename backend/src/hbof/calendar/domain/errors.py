"""Domain errors (FR-031, FR-032; data-model §4; research R-10).

`CalendarError.details` is a whitelist: each key has a fixed value shape that cannot
carry an input value (offsets, a gap length, known field names, allowed values, and the
ambiguous-time candidates). A disallowed key or value is a programming error and raises
`ValueError` without echoing the rejected value.
"""

from __future__ import annotations

import dataclasses
import re
from collections.abc import Mapping, Sequence
from enum import StrEnum
from types import MappingProxyType
from typing import Final, cast

from hbof.calendar.domain.models import (
    CalendarRuleSettings,
    LateZiDay,
    LateZiHourStemBasis,
    LunarTableBasis,
    Occurrence,
    TrueSolarTime,
    YearBoundary,
)

UNKNOWN_FIELD_NAME: Final = "<unknown>"


class CalendarErrorCode(StrEnum):
    """The 12 domain-level `CAL_*` codes (`CAL_RATE_LIMITED` is HTTP-level)."""

    TIMEZONE_MISSING = "CAL_TIMEZONE_MISSING"
    TIMEZONE_INVALID = "CAL_TIMEZONE_INVALID"
    INVALID_DATETIME = "CAL_INVALID_DATETIME"
    YEAR_OUT_OF_RANGE = "CAL_YEAR_OUT_OF_RANGE"
    NONEXISTENT_LOCAL_TIME = "CAL_NONEXISTENT_LOCAL_TIME"
    AMBIGUOUS_LOCAL_TIME = "CAL_AMBIGUOUS_LOCAL_TIME"
    INVALID_LUNAR_DATE = "CAL_INVALID_LUNAR_DATE"
    UNKNOWN_RULE_SETTING = "CAL_UNKNOWN_RULE_SETTING"
    LONGITUDE_REQUIRED = "CAL_LONGITUDE_REQUIRED"
    LONGITUDE_INVALID = "CAL_LONGITUDE_INVALID"
    ZI_HOUR_UNSPECIFIED = "CAL_ZI_HOUR_UNSPECIFIED"
    INSUFFICIENT_INPUT = "CAL_INSUFFICIENT_INPUT"


# Fixed English developer messages, looked up by code and never interpolated (R-10).
_MESSAGES: Final[Mapping[CalendarErrorCode, str]] = MappingProxyType(
    {
        CalendarErrorCode.TIMEZONE_MISSING: "Time zone is required.",
        CalendarErrorCode.TIMEZONE_INVALID: (
            "Time zone is not a supported IANA time zone name."
        ),
        CalendarErrorCode.INVALID_DATETIME: "Date or time is invalid.",
        CalendarErrorCode.YEAR_OUT_OF_RANGE: "Year is outside the supported range.",
        CalendarErrorCode.NONEXISTENT_LOCAL_TIME: (
            "Local time does not exist in the given time zone."
        ),
        CalendarErrorCode.AMBIGUOUS_LOCAL_TIME: (
            "Local time occurs twice in the given time zone."
        ),
        CalendarErrorCode.INVALID_LUNAR_DATE: "Lunar date is invalid.",
        CalendarErrorCode.UNKNOWN_RULE_SETTING: (
            "Rule setting name or value is not supported."
        ),
        CalendarErrorCode.LONGITUDE_REQUIRED: (
            "Longitude is required for true solar time."
        ),
        CalendarErrorCode.LONGITUDE_INVALID: "Longitude is out of range.",
        CalendarErrorCode.ZI_HOUR_UNSPECIFIED: "Zi hour must specify early or late.",
        CalendarErrorCode.INSUFFICIENT_INPUT: (
            "Input is insufficient to resolve the birth moment."
        ),
    }
)

_OFFSET = re.compile(r"[+-]\d{2}:\d{2}(?::\d{2})?")

# Known field names that `details.field` may name (data-model §1.3, §4).
_KNOWN_FIELDS: Final = frozenset(
    field.name for field in dataclasses.fields(CalendarRuleSettings)
)
# Fixed vocabulary for `details.allowed_values`: setting values or known field names.
_ALLOWED_VALUE_VOCABULARY: Final = _KNOWN_FIELDS | frozenset(
    member.value
    for enum_type in (
        YearBoundary,
        LateZiDay,
        LateZiHourStemBasis,
        TrueSolarTime,
        LunarTableBasis,
    )
    for member in enum_type
)
_CANDIDATE_KEYS: Final = frozenset({"occurrence", "utc_offset", "is_dst"})
_OCCURRENCES: Final = frozenset(member.value for member in Occurrence)

type DetailValue = str | int | tuple[str, ...] | tuple[Mapping[str, str | bool], ...]


class _RejectedDetailError(ValueError):
    """A `details` entry outside the whitelist (the value itself is never included)."""

    def __init__(self, key: str) -> None:
        shown = key if key in _DETAIL_KEYS else "<non-whitelisted key>"
        super().__init__(f"CalendarError details entry rejected: {shown}")


def _offset(key: str, value: object) -> str:
    if not isinstance(value, str) or _OFFSET.fullmatch(value) is None:
        raise _RejectedDetailError(key)
    return value


def _gap_minutes(key: str, value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise _RejectedDetailError(key)
    return value


def _field(key: str, value: object) -> str:
    if not isinstance(value, str) or (
        value != UNKNOWN_FIELD_NAME and value not in _KNOWN_FIELDS
    ):
        raise _RejectedDetailError(key)
    return value


def _sequence(key: str, value: object) -> Sequence[object]:
    """A list or tuple (a bare string is not accepted as a sequence of values)."""
    if not isinstance(value, list | tuple):
        raise _RejectedDetailError(key)
    return cast(Sequence[object], value)


def _allowed_values(key: str, value: object) -> tuple[str, ...]:
    items: list[str] = []
    for item in _sequence(key, value):
        if not isinstance(item, str) or item not in _ALLOWED_VALUE_VOCABULARY:
            raise _RejectedDetailError(key)
        items.append(item)
    return tuple(items)


def _candidate(key: str, value: object) -> Mapping[str, str | bool]:
    if not isinstance(value, Mapping):
        raise _RejectedDetailError(key)
    entry = cast(Mapping[str, object], value)
    if frozenset(entry) != _CANDIDATE_KEYS:
        raise _RejectedDetailError(key)
    occurrence = entry["occurrence"]
    is_dst = entry["is_dst"]
    if not isinstance(occurrence, str) or occurrence not in _OCCURRENCES:
        raise _RejectedDetailError(key)
    if not isinstance(is_dst, bool):
        raise _RejectedDetailError(key)
    return MappingProxyType(
        {
            "occurrence": occurrence,
            "utc_offset": _offset(key, entry["utc_offset"]),
            "is_dst": is_dst,
        }
    )


def _candidates(key: str, value: object) -> tuple[Mapping[str, str | bool], ...]:
    return tuple(_candidate(key, item) for item in _sequence(key, value))


_DETAIL_KEYS: Final = MappingProxyType(
    {
        "candidates": _candidates,
        "offset_before": _offset,
        "offset_after": _offset,
        "gap_minutes": _gap_minutes,
        "field": _field,
        "allowed_values": _allowed_values,
    }
)


def _validated_details(
    details: Mapping[str, object] | None,
) -> Mapping[str, DetailValue]:
    if details is None:
        return MappingProxyType({})
    validated: dict[str, DetailValue] = {}
    for key, value in details.items():
        validator = _DETAIL_KEYS.get(key)
        if validator is None:
            raise _RejectedDetailError(key)
        validated[key] = validator(key, value)
    return MappingProxyType(validated)


class CalendarError(Exception):
    """Domain error: `str(error)` is the code and a fixed message, no input value."""

    code: CalendarErrorCode
    message: str
    details: Mapping[str, DetailValue]

    def __init__(
        self, code: CalendarErrorCode, details: Mapping[str, object] | None = None
    ) -> None:
        validated = _validated_details(details)
        message = _MESSAGES[code]
        super().__init__(f"{code.value}: {message}")
        self.code = code
        self.message = message
        self.details = validated
