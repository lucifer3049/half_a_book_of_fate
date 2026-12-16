"""Calendar rule version and RuleManifest assembly (tasks T024; SPEC-014, plan R3-14).

Phase 2A scope (research R-07, data-model §2.13): the rule version is SemVer "1.0.0",
the `RuleManifest` carries every contract field, and assembly is deterministic (equal
inputs always give equal objects). The golden snapshot of rule constants and data hashes
is added to this file later by T165; no draft fingerprint registry lives in `src/`.
"""

from __future__ import annotations

import dataclasses
import json
import re
from pathlib import Path
from typing import Any

import pytest

from hbof.calendar.domain.models import (
    CalendarRuleSettings,
    EphemerisManifest,
    LateZiDay,
    LateZiHourStemBasis,
    LunarTableBasis,
    RuleManifest,
    TrueSolarTime,
    YearBoundary,
)
from hbof.calendar.domain.rule_version import CALENDAR_RULE_VERSION, build_rule_manifest

CONTRACT_PATH = (
    Path(__file__).resolve().parents[4]
    / "specs"
    / "001-calendar-foundation"
    / "contracts"
    / "openapi.json"
)

# semver.org recommended pattern (core version, optional pre-release / build metadata).
SEMVER = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-((?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*)(?:\.(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*))*))?"
    r"(?:\+([0-9a-zA-Z-]+(?:\.[0-9a-zA-Z-]+)*))?$"
)

# data-model §2.13 field order.
RULE_MANIFEST_FIELDS = (
    "calendar_rule_version",
    "version_summary_code",
    "sensitivity_window_minutes",
    "tzdb_version",
    "ephemeris",
    "astronomy_engine",
    "time_scale_policy",
    "lunar_override_table_version",
)

# Synthetic runtime facts supplied by the adapters (not real data hashes).
SYNTHETIC_SHA256 = "0" * 63 + "1"
DEFAULTS = CalendarRuleSettings(
    year_boundary=YearBoundary.LICHUN,
    late_zi_day=LateZiDay.ADVANCE,
    late_zi_hour_stem_basis=LateZiHourStemBasis.FOLLOW_DAY_PILLAR,
    true_solar_time=TrueSolarTime.OFF,
    lunar_table_basis=LunarTableBasis.UTC_PLUS_8,
)
ZIWEI_STYLE = CalendarRuleSettings(
    year_boundary=YearBoundary.LUNAR_NEW_YEAR,
    late_zi_day=LateZiDay.NO_ADVANCE,
    late_zi_hour_stem_basis=LateZiHourStemBasis.ORIGINAL_DAY,
    true_solar_time=TrueSolarTime.ON,
    lunar_table_basis=LunarTableBasis.UTC_PLUS_8,
)


def _build(settings: CalendarRuleSettings = DEFAULTS) -> RuleManifest:
    return build_rule_manifest(
        settings=settings,
        tzdb_version="2026f",
        ephemeris_sha256=SYNTHETIC_SHA256,
        astronomy_engine="skyfield 1.55",
        lunar_override_table_version="test-overrides@1",
    )


def _contract_schema(name: str) -> dict[str, Any]:
    with CONTRACT_PATH.open(encoding="utf-8") as handle:
        document: dict[str, Any] = json.load(handle)
    schema: dict[str, Any] = document["components"]["schemas"][name]
    return schema


def test_rule_version_is_1_0_0_semver() -> None:
    assert CALENDAR_RULE_VERSION == "1.0.0"
    assert SEMVER.fullmatch(CALENDAR_RULE_VERSION)


def test_rule_manifest_fields_are_complete() -> None:
    names = tuple(field.name for field in dataclasses.fields(RuleManifest))
    assert names == RULE_MANIFEST_FIELDS
    assert set(names) == set(_contract_schema("RuleManifest")["required"])
    assert tuple(field.name for field in dataclasses.fields(EphemerisManifest)) == (
        "name",
        "sha256",
    )
    assert set(_contract_schema("EphemerisManifest")["required"]) == {"name", "sha256"}


def test_manifest_for_default_settings() -> None:
    assert _build() == RuleManifest(
        calendar_rule_version="1.0.0",
        version_summary_code="1.0.0|YB:LICHUN|LZ:ADVANCE|LZS:FOLLOW_DAY_PILLAR|TST:OFF|LT:UTC8",
        sensitivity_window_minutes=30,
        tzdb_version="2026f",
        ephemeris=EphemerisManifest(name="DE440s", sha256=SYNTHETIC_SHA256),
        astronomy_engine="skyfield 1.55",
        time_scale_policy="UT1<1972|UTC|UTC_FROZEN_TAI-37",
        lunar_override_table_version="test-overrides@1",
    )


def test_manifest_summary_code_follows_settings() -> None:
    manifest = _build(ZIWEI_STYLE)
    assert (
        manifest.version_summary_code
        == "1.0.0|YB:LUNAR_NEW_YEAR|LZ:NO_ADVANCE|LZS:ORIGINAL_DAY|TST:ON|LT:UTC8"
    )
    assert dataclasses.replace(
        manifest, version_summary_code="x"
    ) == dataclasses.replace(_build(), version_summary_code="x")


def test_assembly_is_deterministic() -> None:
    first = _build()
    second = _build()
    assert first == second
    assert hash(first) == hash(second)
    assert repr(first) == repr(second)
    assert first == _build(dataclasses.replace(DEFAULTS))


def test_manifest_is_immutable() -> None:
    manifest = _build()
    with pytest.raises(dataclasses.FrozenInstanceError):
        manifest.tzdb_version = "2099z"
    with pytest.raises(dataclasses.FrozenInstanceError):
        manifest.ephemeris.sha256 = "f" * 64
