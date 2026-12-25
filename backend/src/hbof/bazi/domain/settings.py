"""BaZi rule settings, defaults, gender validation & calendar defaults (tasks T044).

FR-003, FR-040, FR-041, FR-050, FR-051; research R-05; data-model §1.18, §1.19, §6.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Mapping
from enum import StrEnum
from types import MappingProxyType
from typing import Final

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
from hbof.bazi.domain.errors import UNKNOWN_FIELD_NAME, BaziError, BaziErrorCode
from hbof.bazi.domain.models import BaziRuleSettings
from hbof.calendar import CalendarRuleSettingsInput

DEFAULT_BAZI_SETTINGS: Final = BaziRuleSettings(
    earth_growth=EarthGrowth.FIRE_EARTH,
    yangren_method=YangrenMethod.LU_NEXT,
    hidden_stem_order=HiddenStemOrder.SOFTWARE,
    shensha_self_seat=ShenshaSelfSeat.EXCLUDE_WITH_FLAG,
    sanhe_shensha_basis=SanheShenshaBasis.YEAR_AND_DAY,
    wu_wei_combination=WuWeiCombination.EARTH,
    qiyun_conversion=QiyunConversion.MINUTE,
    qiyun_display=QiyunDisplay.EXACT_WITH_VIRTUAL_AGE,
    shensha_set=ShenshaSet.EXTENDED,
    xuetang_method=XuetangMethod.ZIPING,
    tongzi_sha=TongziSha.OFF,
    xueren_method=XuerenMethod.MONTH_BRANCH_COMMON,
    tiande_zhongyue=TiandeZhongyue.SWAP_BRANCH,
    xiaoyun=Xiaoyun.AFTER_HOUR_PILLAR,
    fuyin_scope=FuyinScope.NATAL_INCLUDED,
    palace_month_change=PalaceMonthChange.ZHONGQI,
    tai_yuan_method=TaiYuanMethod.MONTH_PILLAR,
    zodiac_year_boundary=ZodiacYearBoundary.LICHUN,
    seasonal_earth_months=SeasonalEarthMonths.WHOLE_MONTH,
    month_commander_method=MonthCommanderMethod.XU_LEWU_ELAPSED,
)

# FR-003: BaZi explicitly supplies calendar defaults when omitted/null.
DEFAULT_CALENDAR_SETTINGS_FOR_BAZI: Final[Mapping[str, str]] = MappingProxyType(
    {
        "year_boundary": "lichun",
        "late_zi_day": "advance",
        "late_zi_hour_stem_basis": "follow_day_pillar",
        "true_solar_time": "off",
        "lunar_table_basis": "utc_plus_8",
    }
)

_FIELD_TYPES: Final[Mapping[str, type[StrEnum]]] = MappingProxyType(
    {
        "earth_growth": EarthGrowth,
        "yangren_method": YangrenMethod,
        "hidden_stem_order": HiddenStemOrder,
        "shensha_self_seat": ShenshaSelfSeat,
        "sanhe_shensha_basis": SanheShenshaBasis,
        "wu_wei_combination": WuWeiCombination,
        "qiyun_conversion": QiyunConversion,
        "qiyun_display": QiyunDisplay,
        "shensha_set": ShenshaSet,
        "xuetang_method": XuetangMethod,
        "tongzi_sha": TongziSha,
        "xueren_method": XuerenMethod,
        "tiande_zhongyue": TiandeZhongyue,
        "xiaoyun": Xiaoyun,
        "fuyin_scope": FuyinScope,
        "palace_month_change": PalaceMonthChange,
        "tai_yuan_method": TaiYuanMethod,
        "zodiac_year_boundary": ZodiacYearBoundary,
        "seasonal_earth_months": SeasonalEarthMonths,
        "month_commander_method": MonthCommanderMethod,
    }
)
_SORTED_FIELD_NAMES: Final = tuple(sorted(_FIELD_TYPES))
_GENDER_VALUES: Final = tuple(member.value for member in Gender)


def default_bazi_settings() -> BaziRuleSettings:
    """Return the complete 20-field default BaZi settings (FR-040)."""
    return DEFAULT_BAZI_SETTINGS


def validate_gender(gender: str | None) -> Gender:
    """Validate gender per FR-050: None → REQUIRED, invalid str → INVALID."""
    if gender is None:
        raise BaziError(BaziErrorCode.GENDER_REQUIRED, {"field": "gender"})
    if gender not in _GENDER_VALUES:
        raise BaziError(
            BaziErrorCode.GENDER_INVALID,
            {"field": "gender", "allowed_values": _GENDER_VALUES},
        )
    return Gender(gender)


def resolve_bazi_settings(raw: Mapping[str, object] | None) -> BaziRuleSettings:
    """Validate partial BaZi settings and fill defaults (FR-040, R-05).

    Multiple errors are reported deterministically in alphabetical order of the
    original setting key name (unknown keys are compared by original name, then
    masked as `"<unknown>"` in `details.field`).
    """
    if raw is None:
        return DEFAULT_BAZI_SETTINGS

    overrides: dict[str, StrEnum] = {}
    for name in sorted(raw):
        enum_type = _FIELD_TYPES.get(name)
        if enum_type is None:
            raise BaziError(
                BaziErrorCode.UNKNOWN_RULE_SETTING,
                {
                    "field": UNKNOWN_FIELD_NAME,
                    "allowed_values": _SORTED_FIELD_NAMES,
                },
            )
        value = raw[name]
        if value is None:
            continue
        allowed = tuple(member.value for member in enum_type)
        if not isinstance(value, str) or value not in allowed:
            raise BaziError(
                BaziErrorCode.UNKNOWN_RULE_SETTING,
                {"field": name, "allowed_values": allowed},
            )
        overrides[name] = enum_type(value)

    return dataclasses.replace(DEFAULT_BAZI_SETTINGS, **overrides)


def fill_calendar_defaults(
    raw: CalendarRuleSettingsInput | Mapping[str, object] | None,
) -> Mapping[str, object]:
    """Fill BaZi's explicit calendar defaults for omitted/None fields (FR-003).

    Unknown keys in a raw mapping are preserved untouched so the calendar layer raises
    `CAL_UNKNOWN_RULE_SETTING` (FR-004).
    """
    merged: dict[str, object] = dict(DEFAULT_CALENDAR_SETTINGS_FOR_BAZI)
    if raw is None:
        return MappingProxyType(merged)

    incoming: Mapping[str, object]
    if isinstance(raw, CalendarRuleSettingsInput):
        incoming = {
            field.name: getattr(raw, field.name) for field in dataclasses.fields(raw)
        }
    else:
        incoming = raw

    for key, value in incoming.items():
        if key not in DEFAULT_CALENDAR_SETTINGS_FOR_BAZI or value is not None:
            merged[key] = value
    return MappingProxyType(merged)
