"""BaZi domain errors and whitelisted details (tasks T043; FR-050, FR-051).

Data-model §1.19, §4. `BaziError.details` only permits `field` (known field names or
`"<unknown>"`) and `allowed_values` (entries from the fixed setting/gender vocabulary).
A disallowed key or value raises `ValueError` without echoing the rejected value.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Mapping, Sequence
from enum import StrEnum
from types import MappingProxyType
from typing import Final, cast

from hbof.bazi.domain.codes import (
    EarthGrowth,
    FuyinScope,
    Gender,
    HiddenStemOrder,
    MonthCommanderMethod,
    PalaceMonthChange,
    QiyunConversion,
    QiyunDisplay,
    SanheShenshaBasis,
    SeasonalEarthMonths,
    ShenshaSelfSeat,
    ShenshaSet,
    TaiYuanMethod,
    TiandeZhongyue,
    TongziSha,
    WuWeiCombination,
    Xiaoyun,
    XuerenMethod,
    XuetangMethod,
    YangrenMethod,
    ZodiacYearBoundary,
)
from hbof.bazi.domain.models import BaziRuleSettings

UNKNOWN_FIELD_NAME: Final = "<unknown>"


class BaziErrorCode(StrEnum):
    """The four `BAZI_*` error codes (data-model §1.19; FR-050).

    `RATE_LIMITED` is raised only at the HTTP middleware layer; `BaziService` raises
    only the three domain validation codes (python-interface §3.3).
    """

    GENDER_REQUIRED = "BAZI_GENDER_REQUIRED"
    GENDER_INVALID = "BAZI_GENDER_INVALID"
    UNKNOWN_RULE_SETTING = "BAZI_UNKNOWN_RULE_SETTING"
    RATE_LIMITED = "BAZI_RATE_LIMITED"


_MESSAGES: Final[Mapping[BaziErrorCode, str]] = MappingProxyType(
    {
        BaziErrorCode.GENDER_REQUIRED: "Gender is required.",
        BaziErrorCode.GENDER_INVALID: "Gender is invalid.",
        BaziErrorCode.UNKNOWN_RULE_SETTING: "Unknown BaZi rule setting.",
        BaziErrorCode.RATE_LIMITED: "Rate limit exceeded.",
    }
)

_SETTING_FIELDS: Final = frozenset(
    field.name for field in dataclasses.fields(BaziRuleSettings)
)
_KNOWN_FIELDS: Final = frozenset({"gender"}) | _SETTING_FIELDS
_ALLOWED_VALUE_VOCABULARY: Final = _SETTING_FIELDS | frozenset(
    member.value
    for enum_type in (
        Gender,
        EarthGrowth,
        YangrenMethod,
        HiddenStemOrder,
        ShenshaSelfSeat,
        SanheShenshaBasis,
        WuWeiCombination,
        QiyunConversion,
        QiyunDisplay,
        ShenshaSet,
        XuetangMethod,
        TongziSha,
        XuerenMethod,
        TiandeZhongyue,
        Xiaoyun,
        FuyinScope,
        PalaceMonthChange,
        TaiYuanMethod,
        ZodiacYearBoundary,
        SeasonalEarthMonths,
        MonthCommanderMethod,
    )
    for member in enum_type
)

type BaziDetailValue = str | tuple[str, ...]


class _RejectedDetailError(ValueError):
    """A `details` entry outside the whitelist (never echoes the rejected value)."""

    def __init__(self, key: str) -> None:
        shown = key if key in _DETAIL_KEYS else "<non-whitelisted key>"
        super().__init__(f"BaziError details entry rejected: {shown}")


def _field(key: str, value: object) -> str:
    if not isinstance(value, str) or (
        value != UNKNOWN_FIELD_NAME and value not in _KNOWN_FIELDS
    ):
        raise _RejectedDetailError(key)
    return value


def _allowed_values(key: str, value: object) -> tuple[str, ...]:
    if not isinstance(value, list | tuple):
        raise _RejectedDetailError(key)
    items: list[str] = []
    for item in cast(Sequence[object], value):
        if not isinstance(item, str) or item not in _ALLOWED_VALUE_VOCABULARY:
            raise _RejectedDetailError(key)
        items.append(item)
    return tuple(items)


_DETAIL_KEYS: Final = MappingProxyType(
    {
        "field": _field,
        "allowed_values": _allowed_values,
    }
)


def _validated_details(
    details: Mapping[str, object] | None,
) -> Mapping[str, BaziDetailValue]:
    if details is None:
        return MappingProxyType({})
    validated: dict[str, BaziDetailValue] = {}
    for key, value in details.items():
        validator = _DETAIL_KEYS.get(key)
        if validator is None:
            raise _RejectedDetailError(key)
        validated[key] = validator(key, value)
    return MappingProxyType(validated)


class BaziError(Exception):
    """Domain error: `str(error)` carries only the code and fixed message."""

    code: BaziErrorCode
    message: str
    details: Mapping[str, BaziDetailValue]

    def __init__(
        self, code: BaziErrorCode, details: Mapping[str, object] | None = None
    ) -> None:
        validated = _validated_details(details)
        message = _MESSAGES[code]
        super().__init__(f"{code.value}: {message}")
        self.code = code
        self.message = message
        self.details = validated
