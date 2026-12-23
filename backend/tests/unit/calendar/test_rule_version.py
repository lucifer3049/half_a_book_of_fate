"""Calendar rule version, RuleManifest and the `1.0.1` golden snapshot.

Tasks T024 and T165; FR-027, FR-030; SPEC-014, plan R3-14; research R-07.

- T024 (Phase 2A; data-model §2.13): the rule version is SemVer "1.0.1", the
  `RuleManifest` carries every contract field, and assembly is deterministic (equal
  inputs always give equal objects).
- T165: the `1.0.1` golden snapshot, kept on the test side only (no fingerprint
  registry in `src/`). It pins the rule constants (sensitivity window 30, solar-term
  rounding and the same-minute rule, shichen intervals, solar-term table, default
  settings and summary code, the D-TIME policy), the content hash and rows of the
  approved override table, the list and hash of the zones with their own lunar table,
  the ephemeris SHA-256, the Skyfield release and the tzdb release. Every expected value
  below is a literal taken from the documents named next to it, not dumped from the
  system. Changing any rule content without bumping `CALENDAR_RULE_VERSION` per FR-030
  (and updating this snapshot in the same change) fails here.
"""

from __future__ import annotations

import dataclasses
import hashlib
import importlib.metadata
import json
import re
from datetime import UTC, datetime, timedelta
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


def test_rule_version_is_1_0_1_semver() -> None:
    assert CALENDAR_RULE_VERSION == "1.0.1"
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
        calendar_rule_version="1.0.1",
        version_summary_code="1.0.1|YB:LICHUN|LZ:ADVANCE|LZS:FOLLOW_DAY_PILLAR|TST:OFF|LT:UTC8",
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
        == "1.0.1|YB:LUNAR_NEW_YEAR|LZ:NO_ADVANCE|LZS:ORIGINAL_DAY|TST:ON|LT:UTC8"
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


# --- T165: `1.0.1` golden snapshot (SPEC-014, plan R3-14, research R-07) --------------

#: research R-07: the snapshot below belongs to this rule version.
SNAPSHOT_RULE_VERSION = "1.0.1"
#: data-model §1.2 (li-fa-he-xin.md §2.6): code -> (branch, start hour, end hour).
GOLDEN_SHICHEN = {
    "late_zi": (0, 23, 24),
    "early_zi": (0, 0, 1),
    "chou": (1, 1, 3),
    "yin": (2, 3, 5),
    "mao": (3, 5, 7),
    "chen": (4, 7, 9),
    "si": (5, 9, 11),
    "wu": (6, 11, 13),
    "wei": (7, 13, 15),
    "shen": (8, 15, 17),
    "you": (9, 17, 19),
    "xu": (10, 19, 21),
    "hai": (11, 21, 23),
}
#: data-model §1.1 (li-fa-he-xin.md §2.3, §3.1): code -> (longitude, kind, month
#: branch started by a jie), in Gregorian-year order 小寒 … 冬至.
GOLDEN_SOLAR_TERMS = {
    "xiaohan": (285, "jie", 1),
    "dahan": (300, "zhongqi", None),
    "lichun": (315, "jie", 2),
    "yushui": (330, "zhongqi", None),
    "jingzhe": (345, "jie", 3),
    "chunfen": (0, "zhongqi", None),
    "qingming": (15, "jie", 4),
    "guyu": (30, "zhongqi", None),
    "lixia": (45, "jie", 5),
    "xiaoman": (60, "zhongqi", None),
    "mangzhong": (75, "jie", 6),
    "xiazhi": (90, "zhongqi", None),
    "xiaoshu": (105, "jie", 7),
    "dashu": (120, "zhongqi", None),
    "liqiu": (135, "jie", 8),
    "chushu": (150, "zhongqi", None),
    "bailu": (165, "jie", 9),
    "qiufen": (180, "zhongqi", None),
    "hanlu": (195, "jie", 10),
    "shuangjiang": (210, "zhongqi", None),
    "lidong": (225, "jie", 11),
    "xiaoxue": (240, "zhongqi", None),
    "daxue": (255, "jie", 0),
    "dongzhi": (270, "zhongqi", None),
}
#: data-model §1.3: field -> (allowed values, default).
GOLDEN_SETTINGS = {
    "year_boundary": (("lichun", "lunar_new_year"), "lichun"),
    "late_zi_day": (("advance", "no_advance"), "advance"),
    "late_zi_hour_stem_basis": (
        ("follow_day_pillar", "next_day", "original_day"),
        "follow_day_pillar",
    ),
    "true_solar_time": (("off", "on"), "off"),
    "lunar_table_basis": (("utc_plus_8",), "utc_plus_8"),
}
#: research R-07 (example of the format) / data-model §1.3 fragments.
GOLDEN_DEFAULT_SUMMARY = (
    "1.0.1|YB:LICHUN|LZ:ADVANCE|LZS:FOLLOW_DAY_PILLAR|TST:OFF|LT:UTC8"
)
#: research R-08: |distance| <= 30 minutes, inclusive.
GOLDEN_SENSITIVITY_WINDOW_MINUTES = 30
#: research R-04 D-TIME (OD-05) / data-model §2.13.
GOLDEN_TIME_SCALE_POLICY = "UT1<1972|UTC|UTC_FROZEN_TAI-37"
GOLDEN_CIVIL_UTC_START = datetime(1972, 1, 1, tzinfo=UTC)
#: research R-04: after the last known leap second, UTC = TT - 69.184 s.
GOLDEN_FROZEN_TT_MINUS_UTC_SECONDS = 69.184
#: lunar-override-review.md §3.2 / §6: the four rows approved by the owner (T140) and
#: written by T141; table version `2026-12-17.0`.
GOLDEN_OVERRIDE_TABLE_VERSION = "2026-12-17.0"
GOLDEN_OVERRIDE_ROWS = (
    (1914, 10, False, "1914-11-17", "專案負責人", "2026-12-17"),
    (1916, 1, False, "1916-02-03", "專案負責人", "2026-12-17"),
    (1920, 10, False, "1920-11-10", "專案負責人", "2026-12-17"),
    (2097, 7, False, "2097-08-07", "專案負責人", "2026-12-17"),
)
#: SHA-256 of the table text (UTF-8, LF line endings) that lunar-override-review.md
#: §3.2 reproduces byte for byte (header comment, column header and the four rows).
GOLDEN_OVERRIDE_TABLE_SHA256 = (
    "22a90ca634335d72df3f4e6f926ff461937f8b3323fafbee8a7a6a7bb4bf8554"
)
#: research R-11 (T124): Korea and Vietnam, incl. the tzdb backward links Asia/Saigon
#: and ROK (ROK added within 1.0.0, owner decision 2026-12-17); Japan is deliberately
#: not listed.
GOLDEN_LOCAL_TABLE_REGIONS = (
    "Asia/Ho_Chi_Minh",
    "Asia/Pyongyang",
    "Asia/Saigon",
    "Asia/Seoul",
    "ROK",
)
#: SHA-256 of the sorted region list joined with "\n" (the list above).
GOLDEN_LOCAL_TABLE_REGIONS_SHA256 = (
    "59e050d3c638cb5942300980bc04bfd1b0dfe6e4bbec231cbda7762f5a6c008a"
)
#: research R-05 / quickstart §2: the pinned JPL DE440s file.
GOLDEN_EPHEMERIS = {
    "name": "DE440s",
    "file": "de440s.bsp",
    "bytes": 32726016,
    "sha256": "c1c7feeab882263fc493a9d5a5b2ddd71b54826cdf65d8d17a76126b260a49f2",
}
#: research R-01 / R-03 (skyfield 1.55, OD-01) and R-11 (tzdata 2026.6 = tzdb 2026f).
GOLDEN_ASTRONOMY_ENGINE = "skyfield 1.55"
GOLDEN_TZDB_VERSION = "2026f"


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def test_snapshot_belongs_to_the_current_rule_version() -> None:
    """Any rule change below must come with a FR-030 version bump and a new snapshot."""
    assert CALENDAR_RULE_VERSION == SNAPSHOT_RULE_VERSION


def test_snapshot_sensitivity_window_and_time_scale_policy() -> None:
    from hbof.calendar.astronomy.time_scale import CIVIL_UTC_START
    from hbof.calendar.domain.rule_version import (
        SENSITIVITY_WINDOW_MINUTES,
        TIME_SCALE_POLICY,
    )

    assert SENSITIVITY_WINDOW_MINUTES == GOLDEN_SENSITIVITY_WINDOW_MINUTES
    assert TIME_SCALE_POLICY == GOLDEN_TIME_SCALE_POLICY
    assert CIVIL_UTC_START == GOLDEN_CIVIL_UTC_START


def test_snapshot_d_time_frozen_utc_after_the_last_leap_second() -> None:
    """D-TIME: no leap second is assumed after 2017 (UTC = TT − 69.184 s)."""
    from hbof.calendar.astronomy.ephemeris import load_timescale
    from hbof.calendar.astronomy.time_scale import CivilTimeScale

    scale = CivilTimeScale(load_timescale())
    for civil in (
        datetime(2030, 1, 1, tzinfo=UTC),
        datetime(2100, 12, 31, 12, tzinfo=UTC),
    ):
        tt_jd = float(scale.to_tt_jd([civil])[0])
        unix_days = tt_jd - 2_440_587.5
        tt = datetime(1970, 1, 1, tzinfo=UTC) + timedelta(days=unix_days)
        offset = (tt - civil).total_seconds()
        assert abs(offset - GOLDEN_FROZEN_TT_MINUS_UTC_SECONDS) < 1e-3


def test_snapshot_solar_term_rounding_and_same_minute_rule() -> None:
    """research R-08: half-up to the minute (30.000 s rounds up); `t >= T_min`."""
    from hbof.calendar.domain.models import SolarTerm, SolarTermCode, SolarTermKind
    from hbof.calendar.domain.solar_terms import is_at_or_after, round_to_minute

    base = datetime(2024, 2, 4, 8, 26, tzinfo=UTC)
    cases = {
        timedelta(seconds=0): base,
        timedelta(seconds=29, microseconds=999_999): base,
        timedelta(seconds=30): base + timedelta(minutes=1),
        timedelta(seconds=59, microseconds=999_999): base + timedelta(minutes=1),
    }
    for offset, expected in cases.items():
        assert round_to_minute(base + offset) == expected
    term = SolarTerm(
        code=SolarTermCode.LICHUN,
        kind=SolarTermKind.JIE,
        longitude_deg=315,
        instant_utc=base + timedelta(minutes=1),
        instant_utc_exact=base + timedelta(seconds=30),
    )
    assert is_at_or_after(base + timedelta(minutes=1), term)  # same minute: after
    assert not is_at_or_after(base + timedelta(seconds=59), term)


def test_snapshot_shichen_intervals() -> None:
    from hbof.calendar.domain.models import ShichenCode

    actual = {
        code.value: (code.branch, code.start_hour, code.end_hour)
        for code in ShichenCode
    }
    assert actual == GOLDEN_SHICHEN
    assert list(actual) == list(GOLDEN_SHICHEN)


def test_snapshot_solar_term_table() -> None:
    from hbof.calendar.domain.models import SolarTermCode

    actual = {
        code.value: (code.longitude_deg, code.kind.value, code.month_branch)
        for code in SolarTermCode
    }
    assert actual == GOLDEN_SOLAR_TERMS
    assert list(actual) == list(GOLDEN_SOLAR_TERMS)


def test_snapshot_settings_defaults_and_summary_code() -> None:
    from hbof.calendar.domain.settings import DEFAULT_RULE_SETTINGS

    enums = {
        "year_boundary": YearBoundary,
        "late_zi_day": LateZiDay,
        "late_zi_hour_stem_basis": LateZiHourStemBasis,
        "true_solar_time": TrueSolarTime,
        "lunar_table_basis": LunarTableBasis,
    }
    actual = {
        name: (
            tuple(member.value for member in enum),
            getattr(DEFAULT_RULE_SETTINGS, name).value,
        )
        for name, enum in enums.items()
    }
    assert actual == GOLDEN_SETTINGS
    assert tuple(f.name for f in dataclasses.fields(CalendarRuleSettings)) == tuple(
        GOLDEN_SETTINGS
    )
    assert _build(DEFAULT_RULE_SETTINGS).version_summary_code == GOLDEN_DEFAULT_SUMMARY


def test_snapshot_override_table_content_and_rows() -> None:
    from hbof.calendar.data.lunar_overrides import read_lunar_overrides_text
    from hbof.calendar.domain.lunar_calendar import parse_lunar_overrides

    text = read_lunar_overrides_text()
    assert _sha256_text(text) == GOLDEN_OVERRIDE_TABLE_SHA256
    table = parse_lunar_overrides(text)
    assert table.version == GOLDEN_OVERRIDE_TABLE_VERSION
    rows = tuple(
        (
            row.lunar_year,
            row.month,
            row.is_leap_month,
            row.start_date.isoformat(),
            row.approved_by,
            row.approved_date.isoformat(),
        )
        for row in table.rows
    )
    assert rows == GOLDEN_OVERRIDE_ROWS


def test_snapshot_local_lunar_table_regions() -> None:
    from hbof.calendar.data.local_lunar_table_regions import LOCAL_LUNAR_TABLE_REGIONS

    regions = tuple(sorted(LOCAL_LUNAR_TABLE_REGIONS))
    assert regions == GOLDEN_LOCAL_TABLE_REGIONS
    assert _sha256_text("\n".join(regions)) == GOLDEN_LOCAL_TABLE_REGIONS_SHA256


def test_snapshot_ephemeris_engine_and_tzdb() -> None:
    from hbof.calendar.astronomy.ephemeris import read_manifest
    from hbof.calendar.domain.rule_version import EPHEMERIS_NAME
    from hbof.calendar.timezone.resolver import tzdb_version

    manifest = read_manifest()
    assert {
        "name": EPHEMERIS_NAME,
        "file": manifest.file,
        "bytes": manifest.size_bytes,
        "sha256": manifest.sha256,
    } == GOLDEN_EPHEMERIS
    assert f"skyfield {importlib.metadata.version('skyfield')}" == (
        GOLDEN_ASTRONOMY_ENGINE
    )
    assert tzdb_version() == GOLDEN_TZDB_VERSION


def test_snapshot_matches_the_manifest_of_the_real_service(
    calendar_service: object,
) -> None:
    """The manifest every result carries is the snapshot's (real ephemeris + data)."""
    from hbof.calendar import CalendarService

    assert isinstance(calendar_service, CalendarService)
    manifest = calendar_service.rule_manifest()
    assert manifest == RuleManifest(
        calendar_rule_version=SNAPSHOT_RULE_VERSION,
        version_summary_code=GOLDEN_DEFAULT_SUMMARY,
        sensitivity_window_minutes=GOLDEN_SENSITIVITY_WINDOW_MINUTES,
        tzdb_version=GOLDEN_TZDB_VERSION,
        ephemeris=EphemerisManifest(
            name=GOLDEN_EPHEMERIS["name"], sha256=GOLDEN_EPHEMERIS["sha256"]
        ),
        astronomy_engine=GOLDEN_ASTRONOMY_ENGINE,
        time_scale_policy=GOLDEN_TIME_SCALE_POLICY,
        lunar_override_table_version=GOLDEN_OVERRIDE_TABLE_VERSION,
    )
