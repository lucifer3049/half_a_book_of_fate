"""Named rule settings: defaults, validation and the version summary code.

FR-014, FR-027, FR-032; data-model §1.3; research R-07, R-10.

Unknown field names and unknown values raise `CAL_UNKNOWN_RULE_SETTING`. For an
unknown value, `details` names the known field and its allowed values; for an unknown
field name, `details.field` is the fixed code "<unknown>" and the caller's name is never
echoed. `lunar_table_basis` accepts only `utc_plus_8` and never falls back to it.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Mapping
from enum import StrEnum
from types import MappingProxyType
from typing import Final

from hbof.calendar.domain.errors import (
    UNKNOWN_FIELD_NAME,
    CalendarError,
    CalendarErrorCode,
)
from hbof.calendar.domain.models import (
    CalendarRuleSettings,
    CalendarRuleSettingsInput,
    LateZiDay,
    LateZiHourStemBasis,
    LunarTableBasis,
    TrueSolarTime,
    YearBoundary,
)

DEFAULT_RULE_SETTINGS: Final = CalendarRuleSettings(
    year_boundary=YearBoundary.LICHUN,
    late_zi_day=LateZiDay.ADVANCE,
    late_zi_hour_stem_basis=LateZiHourStemBasis.FOLLOW_DAY_PILLAR,
    true_solar_time=TrueSolarTime.OFF,
    lunar_table_basis=LunarTableBasis.UTC_PLUS_8,
)

# Field name -> value enum, in data-model §1.3 order.
_FIELD_TYPES: Final[Mapping[str, type[StrEnum]]] = MappingProxyType(
    {
        "year_boundary": YearBoundary,
        "late_zi_day": LateZiDay,
        "late_zi_hour_stem_basis": LateZiHourStemBasis,
        "true_solar_time": TrueSolarTime,
        "lunar_table_basis": LunarTableBasis,
    }
)
_FIELD_NAMES: Final = tuple(_FIELD_TYPES)

# data-model §1.3 summary-code fragments (research R-07).
_SUMMARY_FRAGMENTS: Final[Mapping[StrEnum, str]] = MappingProxyType(
    {
        YearBoundary.LICHUN: "YB:LICHUN",
        YearBoundary.LUNAR_NEW_YEAR: "YB:LUNAR_NEW_YEAR",
        LateZiDay.ADVANCE: "LZ:ADVANCE",
        LateZiDay.NO_ADVANCE: "LZ:NO_ADVANCE",
        LateZiHourStemBasis.FOLLOW_DAY_PILLAR: "LZS:FOLLOW_DAY_PILLAR",
        LateZiHourStemBasis.NEXT_DAY: "LZS:NEXT_DAY",
        LateZiHourStemBasis.ORIGINAL_DAY: "LZS:ORIGINAL_DAY",
        TrueSolarTime.OFF: "TST:OFF",
        TrueSolarTime.ON: "TST:ON",
        LunarTableBasis.UTC_PLUS_8: "LT:UTC8",
    }
)


def _as_mapping(
    raw: CalendarRuleSettingsInput | Mapping[str, object],
) -> Mapping[str, object]:
    if isinstance(raw, CalendarRuleSettingsInput):
        return {
            field.name: getattr(raw, field.name) for field in dataclasses.fields(raw)
        }
    return raw


def _unknown_field_error() -> CalendarError:
    return CalendarError(
        CalendarErrorCode.UNKNOWN_RULE_SETTING,
        {"field": UNKNOWN_FIELD_NAME, "allowed_values": _FIELD_NAMES},
    )


def _parse_value(name: str, value: object) -> StrEnum:
    enum_type = _FIELD_TYPES[name]
    allowed = tuple(member.value for member in enum_type)
    if not isinstance(value, str) or value not in allowed:
        raise CalendarError(
            CalendarErrorCode.UNKNOWN_RULE_SETTING,
            {"field": name, "allowed_values": allowed},
        )
    return enum_type(value)


def resolve_rule_settings(
    raw: CalendarRuleSettingsInput | Mapping[str, object] | None,
) -> CalendarRuleSettings:
    """Validate partial settings and fill defaults (`None` means "use the default").

    Unknown field names are reported before invalid values of known fields, so the
    error is deterministic when both occur.
    """
    if raw is None:
        return DEFAULT_RULE_SETTINGS
    values = _as_mapping(raw)
    if any(name not in _FIELD_TYPES for name in values):
        raise _unknown_field_error()
    overrides: dict[str, StrEnum] = {}
    for name in _FIELD_NAMES:
        value = values.get(name)
        if value is not None:
            overrides[name] = _parse_value(name, value)
    return dataclasses.replace(DEFAULT_RULE_SETTINGS, **overrides)


def version_summary_code(settings: CalendarRuleSettings, rule_version: str) -> str:
    """`{rule_version}|YB:..|LZ:..|LZS:..|TST:..|LT:..` (research R-07)."""
    fragments = (_SUMMARY_FRAGMENTS[getattr(settings, name)] for name in _FIELD_NAMES)
    return "|".join((rule_version, *fragments))
