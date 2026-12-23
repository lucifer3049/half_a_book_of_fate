"""Calendar rule version and RuleManifest assembly (FR-027, FR-030; research R-07).

Production constants only. Change detection for rule constants and rule data is a
test-side golden snapshot (`tests/unit/calendar/test_rule_version.py`), not a registry
kept here (plan R3-14).

Runtime facts that only the adapters know (tzdb version, ephemeris SHA-256, astronomy
engine version, lunar override table version) are passed in, which keeps this module
free of I/O and third-party imports.
"""

from __future__ import annotations

from typing import Final

from hbof.calendar.domain.models import (
    CalendarRuleSettings,
    EphemerisManifest,
    RuleManifest,
)
from hbof.calendar.domain.settings import version_summary_code

CALENDAR_RULE_VERSION: Final = "1.0.1"
# Boundary sensitivity window, |distance| <= 30 minutes inclusive (research R-08).
SENSITIVITY_WINDOW_MINUTES: Final = 30
# D-TIME civil time-scale policy (research R-04).
TIME_SCALE_POLICY: Final = "UT1<1972|UTC|UTC_FROZEN_TAI-37"
EPHEMERIS_NAME: Final = "DE440s"


def build_rule_manifest(
    *,
    settings: CalendarRuleSettings,
    tzdb_version: str,
    ephemeris_sha256: str,
    astronomy_engine: str,
    lunar_override_table_version: str,
) -> RuleManifest:
    """Assemble the manifest returned with every result (equal inputs, equal output)."""
    return RuleManifest(
        calendar_rule_version=CALENDAR_RULE_VERSION,
        version_summary_code=version_summary_code(settings, CALENDAR_RULE_VERSION),
        sensitivity_window_minutes=SENSITIVITY_WINDOW_MINUTES,
        tzdb_version=tzdb_version,
        ephemeris=EphemerisManifest(name=EPHEMERIS_NAME, sha256=ephemeris_sha256),
        astronomy_engine=astronomy_engine,
        time_scale_policy=TIME_SCALE_POLICY,
        lunar_override_table_version=lunar_override_table_version,
    )
