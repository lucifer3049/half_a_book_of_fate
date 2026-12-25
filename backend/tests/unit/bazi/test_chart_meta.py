"""BaZi chart metadata, pillars and cultural notices (tasks T053).

Traces:
- US1 #5, FR-041: 5 calendar settings + 20 BaZi settings (defaults included),
  `BAZI_RULE_VERSION` ("1.2.0"), `BAZI_MATERIAL_VERSION` ("2.6.0"),
  64-hex SHA-256 `bazi_version_summary_code` (IMPL-01, research R-04),
  and verbatim embedded 001 `RuleManifest`.
- FR-049: fixed cultural-reference notice code `TRADITIONAL_CULTURE_REFERENCE`.
- FR-043: deterministic outputs with no timestamp, request ID, or time-varying keys.
- US1 #4: changing only gender preserves pillar details and settings summaries.

Synthetic and public reference cases only (FR-052). Expected summary inputs
are literal JSON, independent of the system under test.
"""

from __future__ import annotations

import dataclasses
import datetime as dt
import hashlib
from collections.abc import Iterable, Mapping
from typing import Final, cast

import pytest

from hbof.bazi.domain.chart import build_bazi_meta
from hbof.bazi.domain.codes import Gender, NoticeCode
from hbof.bazi.domain.models import BaziMeta, Pillars
from hbof.bazi.domain.pillars import build_pillars
from hbof.bazi.domain.settings import (
    default_bazi_settings,
    fill_calendar_defaults,
    resolve_bazi_settings,
)
from hbof.calendar import (
    BirthMomentInput,
    CalendarResult,
    CalendarService,
    GregorianDateParts,
    LimitationCode,
    MinuteTime,
    UnknownTime,
)
from tests.reference._fixtures import solar_terms

# --- Literal expected constants (FR-003, FR-040, FR-041, data-model §2.3) -----

EXPECTED_CALENDAR_DEFAULTS: Final[dict[str, str]] = {
    "year_boundary": "lichun",
    "late_zi_day": "advance",
    "late_zi_hour_stem_basis": "follow_day_pillar",
    "true_solar_time": "off",
    "lunar_table_basis": "utc_plus_8",
}

EXPECTED_BAZI_DEFAULTS: Final[dict[str, str]] = {
    "earth_growth": "fire_earth",
    "yangren_method": "lu_next",
    "hidden_stem_order": "software",
    "shensha_self_seat": "exclude_with_flag",
    "sanhe_shensha_basis": "year_and_day",
    "wu_wei_combination": "earth",
    "qiyun_conversion": "minute",
    "qiyun_display": "exact_with_virtual_age",
    "shensha_set": "core",
    "xuetang_method": "ziping",
    "tongzi_sha": "off",
    "xueren_method": "month_branch_common",
    "tiande_zhongyue": "swap_branch",
    "xiaoyun": "after_hour_pillar",
    "fuyin_scope": "natal_included",
    "palace_month_change": "zhongqi",
    "tai_yuan_method": "month_pillar",
    "zodiac_year_boundary": "lichun",
    "seasonal_earth_months": "whole_month",
    "month_commander_method": "xu_lewu_elapsed",
}

DEFAULT_SUMMARY_LITERAL_JSON: Final = (
    '{"bazi_rule_version":"1.2.0","settings":{'
    '"earth_growth":"fire_earth",'
    '"fuyin_scope":"natal_included",'
    '"hidden_stem_order":"software",'
    '"month_commander_method":"xu_lewu_elapsed",'
    '"palace_month_change":"zhongqi",'
    '"qiyun_conversion":"minute",'
    '"qiyun_display":"exact_with_virtual_age",'
    '"sanhe_shensha_basis":"year_and_day",'
    '"seasonal_earth_months":"whole_month",'
    '"shensha_self_seat":"exclude_with_flag",'
    '"shensha_set":"core",'
    '"tai_yuan_method":"month_pillar",'
    '"tiande_zhongyue":"swap_branch",'
    '"tongzi_sha":"off",'
    '"wu_wei_combination":"earth",'
    '"xiaoyun":"after_hour_pillar",'
    '"xueren_method":"month_branch_common",'
    '"xuetang_method":"ziping",'
    '"yangren_method":"lu_next",'
    '"zodiac_year_boundary":"lichun"}}'
)

CUSTOM_SUMMARY_LITERAL_JSON: Final = (
    '{"bazi_rule_version":"1.2.0","settings":{'
    '"earth_growth":"water_earth",'
    '"fuyin_scope":"natal_included",'
    '"hidden_stem_order":"software",'
    '"month_commander_method":"xu_lewu_elapsed",'
    '"palace_month_change":"zhongqi",'
    '"qiyun_conversion":"minute",'
    '"qiyun_display":"exact_with_virtual_age",'
    '"sanhe_shensha_basis":"year_and_day",'
    '"seasonal_earth_months":"whole_month",'
    '"shensha_self_seat":"exclude_with_flag",'
    '"shensha_set":"extended",'
    '"tai_yuan_method":"month_pillar",'
    '"tiande_zhongyue":"swap_branch",'
    '"tongzi_sha":"off",'
    '"wu_wei_combination":"earth",'
    '"xiaoyun":"after_hour_pillar",'
    '"xueren_method":"month_branch_common",'
    '"xuetang_method":"ziping",'
    '"yangren_method":"lu_next",'
    '"zodiac_year_boundary":"lichun"}}'
)

EXPECTED_DEFAULT_SUMMARY_SHA256: Final = hashlib.sha256(
    DEFAULT_SUMMARY_LITERAL_JSON.encode("utf-8")
).hexdigest()
EXPECTED_CUSTOM_SUMMARY_SHA256: Final = hashlib.sha256(
    CUSTOM_SUMMARY_LITERAL_JSON.encode("utf-8")
).hexdigest()

EXPECTED_CALENDAR_DEFAULT_SUMMARY: Final = (
    "1.0.1|YB:LICHUN|LZ:ADVANCE|LZS:FOLLOW_DAY_PILLAR|TST:OFF|LT:UTC8"
)
EXPECTED_CALENDAR_LUNAR_NEW_YEAR_SUMMARY: Final = (
    "1.0.1|YB:LUNAR_NEW_YEAR|LZ:ADVANCE|LZS:FOLLOW_DAY_PILLAR|TST:OFF|LT:UTC8"
)

FORBIDDEN_TIME_VARYING_KEYS: Final = frozenset(
    {
        "computed_at",
        "calculated_at",
        "created_at",
        "generated_at",
        "timestamp",
        "request_id",
        "trace_id",
        "correlation_id",
        "elapsed_ms",
        "now",
    }
)


# --- Helpers -------------------------------------------------------------------------


def _resolve_minute(
    calendar_service: CalendarService,
    *,
    year: int,
    month: int,
    day: int,
    hour: int,
    minute: int,
    timezone: str = "Asia/Taipei",
    calendar_settings: dict[str, object] | None = None,
) -> CalendarResult:
    """Resolve a synthetic/material minute input with FR-003 calendar defaults."""
    return calendar_service.resolve_birth_moment(
        BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(year, month, day),
            time=MinuteTime(hour=hour, minute=minute),
            timezone=timezone,
            settings=fill_calendar_defaults(calendar_settings),
        )
    )


def _before_lichun(service: CalendarService) -> CalendarResult:
    row = next(r for r in solar_terms() if r.key == (2024, "lichun"))
    assert row.rounded_minute_utc is not None and row.rounding_ambiguous is False
    local = row.rounded_minute_utc.astimezone(dt.timezone(dt.timedelta(hours=8)))
    before = local - dt.timedelta(minutes=1)
    return _resolve_minute(
        service,
        year=before.year,
        month=before.month,
        day=before.day,
        hour=before.hour,
        minute=before.minute,
    )


def _all_keys_recursive(obj: object) -> set[str]:
    """Collect every dictionary key recursively from an `asdict()` tree."""
    keys: set[str] = set()
    if isinstance(obj, dict):
        for k, v in cast(Mapping[object, object], obj).items():
            keys.add(str(k))
            keys.update(_all_keys_recursive(v))
    elif isinstance(obj, list | tuple):
        for item in cast(Iterable[object], obj):
            keys.update(_all_keys_recursive(item))
    return keys


def _contains_datetime_or_date(obj: object) -> bool:
    if isinstance(obj, dt.datetime | dt.date):
        return True
    if isinstance(obj, dict):
        values = cast(Mapping[object, object], obj).values()
        return any(_contains_datetime_or_date(v) for v in values)
    if isinstance(obj, list | tuple):
        return any(
            _contains_datetime_or_date(item) for item in cast(Iterable[object], obj)
        )
    return False


# --- US1 #5 & FR-041: settings, versions, summary, embedded RuleManifest -------------


def test_meta_default_settings_versions_summary_and_calendar_manifest(
    calendar_service: CalendarService,
) -> None:
    """US1 #5: 5 calendar + 20 BaZi defaults, versions, SHA-256 & manifest."""
    # Material §18.1 demo input (1990-05-15 10:30 Asia/Taipei).
    cal = _resolve_minute(
        calendar_service, year=1990, month=5, day=15, hour=10, minute=30
    )

    # Calendar layer carries all 5 FR-003 default settings.
    cal_settings_dict = {
        field.name: getattr(cal.settings_applied, field.name).value
        for field in dataclasses.fields(cal.settings_applied)
    }
    assert len(cal_settings_dict) == 5
    assert cal_settings_dict == EXPECTED_CALENDAR_DEFAULTS

    meta = build_bazi_meta(
        calendar_result=cal,
        settings=default_bazi_settings(),
        gender=Gender.MALE,
    )

    assert isinstance(meta, BaziMeta)
    bazi_settings_dict = {
        field.name: getattr(meta.settings_applied, field.name).value
        for field in dataclasses.fields(meta.settings_applied)
    }
    assert len(bazi_settings_dict) == 20
    assert bazi_settings_dict == EXPECTED_BAZI_DEFAULTS

    assert meta.bazi_rule_version == "1.2.0"
    assert meta.material_version == "2.6.0"
    assert meta.bazi_version_summary_code == EXPECTED_DEFAULT_SUMMARY_SHA256
    assert meta.calendar_rule is cal.rule
    assert meta.calendar_rule == cal.rule
    assert meta.calendar_rule.calendar_rule_version == "1.0.1"
    assert meta.calendar_rule.version_summary_code == EXPECTED_CALENDAR_DEFAULT_SUMMARY
    assert meta.gender is Gender.MALE


def test_meta_custom_settings_update_summary_and_preserve_calendar_manifest(
    calendar_service: CalendarService,
) -> None:
    """US1 #5 / FR-041: custom calendar & BaZi settings are reflected verbatim."""
    cal = _resolve_minute(
        calendar_service,
        year=1990,
        month=5,
        day=15,
        hour=10,
        minute=0,
        calendar_settings={"year_boundary": "lunar_new_year"},
    )
    custom_bazi = resolve_bazi_settings(
        {"earth_growth": "water_earth", "shensha_set": "extended"}
    )

    meta = build_bazi_meta(
        calendar_result=cal,
        settings=custom_bazi,
        gender=Gender.FEMALE,
    )

    cal_settings_dict = {
        field.name: getattr(cal.settings_applied, field.name).value
        for field in dataclasses.fields(cal.settings_applied)
    }
    assert cal_settings_dict == {
        **EXPECTED_CALENDAR_DEFAULTS,
        "year_boundary": "lunar_new_year",
    }

    bazi_settings_dict = {
        field.name: getattr(meta.settings_applied, field.name).value
        for field in dataclasses.fields(meta.settings_applied)
    }
    assert bazi_settings_dict == {
        **EXPECTED_BAZI_DEFAULTS,
        "earth_growth": "water_earth",
        "shensha_set": "extended",
    }
    assert meta.bazi_version_summary_code == EXPECTED_CUSTOM_SUMMARY_SHA256
    assert meta.bazi_version_summary_code != EXPECTED_DEFAULT_SUMMARY_SHA256
    assert meta.calendar_rule is cal.rule
    assert (
        meta.calendar_rule.version_summary_code
        == EXPECTED_CALENDAR_LUNAR_NEW_YEAR_SUMMARY
    )
    assert meta.gender is Gender.FEMALE


# --- FR-049: fixed cultural-reference notice code ------------------------------------


@pytest.mark.parametrize("gender", [Gender.MALE, Gender.FEMALE])
@pytest.mark.parametrize(
    "overrides",
    [
        None,
        {"shensha_set": "extended", "tongzi_sha": "on"},
    ],
    ids=["default_settings", "extended_settings"],
)
def test_meta_always_includes_fixed_cultural_notice_code(
    calendar_service: CalendarService,
    gender: Gender,
    overrides: dict[str, object] | None,
) -> None:
    """FR-049: `TRADITIONAL_CULTURE_REFERENCE` is always present and unique."""
    cal = _resolve_minute(
        calendar_service, year=1990, month=5, day=15, hour=10, minute=0
    )
    meta = build_bazi_meta(
        calendar_result=cal,
        settings=resolve_bazi_settings(overrides),
        gender=gender,
    )
    assert meta.notice_codes == (NoticeCode.TRADITIONAL_CULTURE_REFERENCE,)
    assert tuple(c.value for c in meta.notice_codes) == (
        "TRADITIONAL_CULTURE_REFERENCE",
    )


def test_meta_on_partial_grade_c_input_includes_notice_and_preserves_limitations(
    calendar_service: CalendarService,
) -> None:
    """FR-049 & FR-005: partial Grade C keeps calendar limitations and notice code."""
    # US5 #1 reference date (1996-06-18, unknown time, Asia/Taipei).
    cal = calendar_service.resolve_birth_moment(
        BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(1996, 6, 18),
            time=UnknownTime(),
            timezone="Asia/Taipei",
            settings=fill_calendar_defaults(None),
        )
    )
    limitations_before = cal.limitations
    flags_before = cal.boundary_flags

    meta = build_bazi_meta(
        calendar_result=cal,
        settings=default_bazi_settings(),
        gender=Gender.MALE,
    )

    assert meta.notice_codes == (NoticeCode.TRADITIONAL_CULTURE_REFERENCE,)
    assert cal.limitations == limitations_before
    assert cal.boundary_flags == flags_before
    assert LimitationCode.HOUR_UNKNOWN in {lim.code for lim in cal.limitations}


# --- FR-043: determinism & no timestamps / request IDs -------------------------------


def test_meta_has_no_time_varying_or_request_id_keys(
    calendar_service: CalendarService,
) -> None:
    """FR-043: deterministic outputs with exact schema keys and zero timestamps/IDs."""
    cal = _before_lichun(calendar_service)
    settings = default_bazi_settings()

    meta_a = build_bazi_meta(calendar_result=cal, settings=settings, gender=Gender.MALE)
    meta_b = build_bazi_meta(calendar_result=cal, settings=settings, gender=Gender.MALE)

    assert meta_a == meta_b

    assert {f.name for f in dataclasses.fields(meta_a)} == {
        "settings_applied",
        "bazi_rule_version",
        "bazi_version_summary_code",
        "material_version",
        "calendar_rule",
        "notice_codes",
        "gender",
    }

    meta_tree = dataclasses.asdict(meta_a)
    assert _all_keys_recursive(meta_tree).isdisjoint(FORBIDDEN_TIME_VARYING_KEYS)
    assert not _contains_datetime_or_date(meta_tree)


# --- US1 #4 -------------------------------------------------------------------------


def test_changing_only_gender_preserves_pillars_and_settings_summary(
    calendar_service: CalendarService,
) -> None:
    settings = resolve_bazi_settings({"shensha_set": "extended"})

    def resolve(gender: Gender) -> tuple[BaziMeta, Pillars]:
        cal = _before_lichun(calendar_service)
        meta = build_bazi_meta(calendar_result=cal, settings=settings, gender=gender)
        pillars = build_pillars(
            year=cal.year_pillar,
            month=cal.month_pillar,
            day=cal.day_pillar,
            hour=cal.hour_pillar,
            settings=settings,
        )
        return meta, pillars

    meta_male, male_pillars = resolve(Gender.MALE)
    meta_female, female_pillars = resolve(Gender.FEMALE)
    for position in ("year", "month", "day", "hour"):
        pillar = getattr(male_pillars, position)
        assert pillar is not None
        assert pillar == getattr(female_pillars, position)
    assert meta_male.gender is Gender.MALE
    assert meta_female.gender is Gender.FEMALE
    assert dataclasses.replace(meta_male, gender=Gender.FEMALE) == meta_female
    assert meta_male.settings_applied == meta_female.settings_applied
    assert meta_male.bazi_rule_version == meta_female.bazi_rule_version
    assert meta_male.bazi_version_summary_code == meta_female.bazi_version_summary_code
    assert meta_male.material_version == meta_female.material_version
    assert meta_male.calendar_rule == meta_female.calendar_rule
    assert meta_male.notice_codes == meta_female.notice_codes
