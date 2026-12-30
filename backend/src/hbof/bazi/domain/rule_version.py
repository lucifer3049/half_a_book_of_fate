"""BaZi rule version, material version and version summary code (tasks T044).

FR-041, FR-042; research R-04; data-model §2.3; owner ruling IMPL-01 (2026-12-20).
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
from typing import Final

from hbof.bazi.domain.models import BaziRuleSettings

BAZI_RULE_VERSION: Final = "1.6.0"
BAZI_MATERIAL_VERSION: Final = "2.11.0"


def bazi_version_summary_code(
    settings: BaziRuleSettings, rule_version: str = BAZI_RULE_VERSION
) -> str:
    """Return the SHA-256 version summary of a BaZi rule version and its settings.

    The digest covers the canonical JSON
    `{"bazi_rule_version": <rule_version>, "settings": {<all 20 settings>}}`, with
    enum values as their string values, keys sorted recursively, compact separators,
    UTF-8 without BOM, non-ASCII unescaped and no trailing newline. The result is 64
    lowercase hexadecimal characters. Unlike the calendar layer's readable
    `version_summary_code`, this value is a hash (R-04).
    """
    payload = {
        "bazi_rule_version": rule_version,
        "settings": {
            field.name: str(getattr(settings, field.name))
            for field in dataclasses.fields(settings)
        },
    }
    canonical = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
