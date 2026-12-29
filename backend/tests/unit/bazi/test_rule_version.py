"""BaZi rule version constants and version summary code (tasks T037; FR-041, FR-042).

Version summary (research R-04; data-model §2.3; owner ruling IMPL-01, 2026-12-20):
SHA-256 of the canonical JSON
`{"bazi_rule_version":<BAZI_RULE_VERSION>,"settings":{<all 20 BaZi settings>}}` with
keys sorted recursively, compact separators (`,` / `:`), UTF-8, non-ASCII unescaped,
no BOM and no trailing newline; output is 64 lowercase hexadecimal characters.

Every expected digest is computed here with `hashlib` over a hand-written literal JSON
string; the system's canonicalisation / serialisation is never called to build an
expected value.

T165 (FR-042; research R-04) adds the golden snapshot at the end of this file,
on the test side only (no fingerprint registry in `src/`): the weights w, score units,
thresholds, FR-040 defaults with their digest, and the row count and content hash of
every lookup table. Literals come from the document named next to them. A hash stands
for a table whose every row is checked against the material by the full-table test named
next to it. The inventory test fails when a module gains a constant that is not pinned.
Changing rule content without bumping `BAZI_RULE_VERSION` (and updating this snapshot in
the same change) fails here.
"""

from __future__ import annotations

import ast
import dataclasses
import hashlib
import importlib
import json
import re
from collections.abc import Callable, Mapping
from datetime import datetime, timedelta
from decimal import Decimal
from enum import StrEnum
from pathlib import Path
from typing import Any, Final

import pytest

import hbof.bazi.domain
from hbof.bazi.domain import cong_huaqi, dayun
from hbof.bazi.domain.auxiliary import palace_pillars, tai_xi, tai_yuan
from hbof.bazi.domain.codes import (
    EarthGrowth,
    GateState,
    HiddenStemOrder,
    QiyunConversion,
    QiyunDisplay,
    WuWeiCombination,
)
from hbof.bazi.domain.models import YMDH, BaziRuleSettings, FValue
from hbof.bazi.domain.rule_version import (
    BAZI_MATERIAL_VERSION,
    BAZI_RULE_VERSION,
    bazi_version_summary_code,
)
from hbof.bazi.domain.settings import default_bazi_settings, resolve_bazi_settings
from hbof.bazi.domain.tables.geju import month_order_base_entry
from hbof.bazi.domain.tables.growth import growth_stage
from hbof.bazi.domain.tables.hidden_stems import hidden_stems
from hbof.bazi.domain.tables.huaqi_months import hua_months
from hbof.bazi.domain.tables.nayin import nayin
from hbof.bazi.domain.tables.relations import (
    all_branch_pair_relations,
    all_branch_triple_relations,
    all_stem_pair_relations,
)
from hbof.bazi.domain.tables.ten_gods import ten_god
from hbof.bazi.domain.tables.xunkong import xun_void
from hbof.calendar import GanZhi

SEMVER = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-((?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*)(?:\.(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*))*))?"
    r"(?:\+([0-9a-zA-Z-]+(?:\.[0-9a-zA-Z-]+)*))?$"
)
LOWER_HEX_64: Final = re.compile(r"[0-9a-f]{64}")

FIXED_SETTINGS: Final = (
    "fuyin_scope",
    "month_commander_method",
    "palace_month_change",
    "seasonal_earth_months",
    "tai_yuan_method",
    "xiaoyun",
    "zodiac_year_boundary",
)

DEFAULT_JSON: Final = (
    '{"bazi_rule_version":"1.6.0","settings":{'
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
    '"shensha_set":"extended",'
    '"tai_yuan_method":"month_pillar",'
    '"tiande_zhongyue":"swap_branch",'
    '"tongzi_sha":"off",'
    '"wu_wei_combination":"earth",'
    '"xiaoyun":"after_hour_pillar",'
    '"xueren_method":"year_branch_xingxue",'
    '"xuetang_method":"ziping",'
    '"yangren_method":"lu_next",'
    '"zodiac_year_boundary":"lichun"}}'
)

# Each switchable setting changed to every other legal value, one at a time.
SINGLE_CHANGE_CASES: Final = [
    pytest.param(
        "earth_growth",
        "water_earth",
        (
            '{"bazi_rule_version":"1.6.0","settings":{'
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
            '"xueren_method":"year_branch_xingxue",'
            '"xuetang_method":"ziping",'
            '"yangren_method":"lu_next",'
            '"zodiac_year_boundary":"lichun"}}'
        ),
        id="earth_growth=water_earth",
    ),
    pytest.param(
        "hidden_stem_order",
        "book",
        (
            '{"bazi_rule_version":"1.6.0","settings":{'
            '"earth_growth":"fire_earth",'
            '"fuyin_scope":"natal_included",'
            '"hidden_stem_order":"book",'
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
            '"xueren_method":"year_branch_xingxue",'
            '"xuetang_method":"ziping",'
            '"yangren_method":"lu_next",'
            '"zodiac_year_boundary":"lichun"}}'
        ),
        id="hidden_stem_order=book",
    ),
    pytest.param(
        "qiyun_conversion",
        "shichen",
        (
            '{"bazi_rule_version":"1.6.0","settings":{'
            '"earth_growth":"fire_earth",'
            '"fuyin_scope":"natal_included",'
            '"hidden_stem_order":"software",'
            '"month_commander_method":"xu_lewu_elapsed",'
            '"palace_month_change":"zhongqi",'
            '"qiyun_conversion":"shichen",'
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
            '"xueren_method":"year_branch_xingxue",'
            '"xuetang_method":"ziping",'
            '"yangren_method":"lu_next",'
            '"zodiac_year_boundary":"lichun"}}'
        ),
        id="qiyun_conversion=shichen",
    ),
    pytest.param(
        "qiyun_display",
        "with_whole_year_shorthand",
        (
            '{"bazi_rule_version":"1.6.0","settings":{'
            '"earth_growth":"fire_earth",'
            '"fuyin_scope":"natal_included",'
            '"hidden_stem_order":"software",'
            '"month_commander_method":"xu_lewu_elapsed",'
            '"palace_month_change":"zhongqi",'
            '"qiyun_conversion":"minute",'
            '"qiyun_display":"with_whole_year_shorthand",'
            '"sanhe_shensha_basis":"year_and_day",'
            '"seasonal_earth_months":"whole_month",'
            '"shensha_self_seat":"exclude_with_flag",'
            '"shensha_set":"extended",'
            '"tai_yuan_method":"month_pillar",'
            '"tiande_zhongyue":"swap_branch",'
            '"tongzi_sha":"off",'
            '"wu_wei_combination":"earth",'
            '"xiaoyun":"after_hour_pillar",'
            '"xueren_method":"year_branch_xingxue",'
            '"xuetang_method":"ziping",'
            '"yangren_method":"lu_next",'
            '"zodiac_year_boundary":"lichun"}}'
        ),
        id="qiyun_display=with_whole_year_shorthand",
    ),
    pytest.param(
        "sanhe_shensha_basis",
        "year_only",
        (
            '{"bazi_rule_version":"1.6.0","settings":{'
            '"earth_growth":"fire_earth",'
            '"fuyin_scope":"natal_included",'
            '"hidden_stem_order":"software",'
            '"month_commander_method":"xu_lewu_elapsed",'
            '"palace_month_change":"zhongqi",'
            '"qiyun_conversion":"minute",'
            '"qiyun_display":"exact_with_virtual_age",'
            '"sanhe_shensha_basis":"year_only",'
            '"seasonal_earth_months":"whole_month",'
            '"shensha_self_seat":"exclude_with_flag",'
            '"shensha_set":"extended",'
            '"tai_yuan_method":"month_pillar",'
            '"tiande_zhongyue":"swap_branch",'
            '"tongzi_sha":"off",'
            '"wu_wei_combination":"earth",'
            '"xiaoyun":"after_hour_pillar",'
            '"xueren_method":"year_branch_xingxue",'
            '"xuetang_method":"ziping",'
            '"yangren_method":"lu_next",'
            '"zodiac_year_boundary":"lichun"}}'
        ),
        id="sanhe_shensha_basis=year_only",
    ),
    pytest.param(
        "sanhe_shensha_basis",
        "day_only",
        (
            '{"bazi_rule_version":"1.6.0","settings":{'
            '"earth_growth":"fire_earth",'
            '"fuyin_scope":"natal_included",'
            '"hidden_stem_order":"software",'
            '"month_commander_method":"xu_lewu_elapsed",'
            '"palace_month_change":"zhongqi",'
            '"qiyun_conversion":"minute",'
            '"qiyun_display":"exact_with_virtual_age",'
            '"sanhe_shensha_basis":"day_only",'
            '"seasonal_earth_months":"whole_month",'
            '"shensha_self_seat":"exclude_with_flag",'
            '"shensha_set":"extended",'
            '"tai_yuan_method":"month_pillar",'
            '"tiande_zhongyue":"swap_branch",'
            '"tongzi_sha":"off",'
            '"wu_wei_combination":"earth",'
            '"xiaoyun":"after_hour_pillar",'
            '"xueren_method":"year_branch_xingxue",'
            '"xuetang_method":"ziping",'
            '"yangren_method":"lu_next",'
            '"zodiac_year_boundary":"lichun"}}'
        ),
        id="sanhe_shensha_basis=day_only",
    ),
    pytest.param(
        "shensha_self_seat",
        "include",
        (
            '{"bazi_rule_version":"1.6.0","settings":{'
            '"earth_growth":"fire_earth",'
            '"fuyin_scope":"natal_included",'
            '"hidden_stem_order":"software",'
            '"month_commander_method":"xu_lewu_elapsed",'
            '"palace_month_change":"zhongqi",'
            '"qiyun_conversion":"minute",'
            '"qiyun_display":"exact_with_virtual_age",'
            '"sanhe_shensha_basis":"year_and_day",'
            '"seasonal_earth_months":"whole_month",'
            '"shensha_self_seat":"include",'
            '"shensha_set":"extended",'
            '"tai_yuan_method":"month_pillar",'
            '"tiande_zhongyue":"swap_branch",'
            '"tongzi_sha":"off",'
            '"wu_wei_combination":"earth",'
            '"xiaoyun":"after_hour_pillar",'
            '"xueren_method":"year_branch_xingxue",'
            '"xuetang_method":"ziping",'
            '"yangren_method":"lu_next",'
            '"zodiac_year_boundary":"lichun"}}'
        ),
        id="shensha_self_seat=include",
    ),
    pytest.param(
        "shensha_set",
        "core",
        (
            '{"bazi_rule_version":"1.6.0","settings":{'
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
            '"xueren_method":"year_branch_xingxue",'
            '"xuetang_method":"ziping",'
            '"yangren_method":"lu_next",'
            '"zodiac_year_boundary":"lichun"}}'
        ),
        id="shensha_set=core",
    ),
    pytest.param(
        "tiande_zhongyue",
        "not_taken",
        (
            '{"bazi_rule_version":"1.6.0","settings":{'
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
            '"shensha_set":"extended",'
            '"tai_yuan_method":"month_pillar",'
            '"tiande_zhongyue":"not_taken",'
            '"tongzi_sha":"off",'
            '"wu_wei_combination":"earth",'
            '"xiaoyun":"after_hour_pillar",'
            '"xueren_method":"year_branch_xingxue",'
            '"xuetang_method":"ziping",'
            '"yangren_method":"lu_next",'
            '"zodiac_year_boundary":"lichun"}}'
        ),
        id="tiande_zhongyue=not_taken",
    ),
    pytest.param(
        "tongzi_sha",
        "on",
        (
            '{"bazi_rule_version":"1.6.0","settings":{'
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
            '"shensha_set":"extended",'
            '"tai_yuan_method":"month_pillar",'
            '"tiande_zhongyue":"swap_branch",'
            '"tongzi_sha":"on",'
            '"wu_wei_combination":"earth",'
            '"xiaoyun":"after_hour_pillar",'
            '"xueren_method":"year_branch_xingxue",'
            '"xuetang_method":"ziping",'
            '"yangren_method":"lu_next",'
            '"zodiac_year_boundary":"lichun"}}'
        ),
        id="tongzi_sha=on",
    ),
    pytest.param(
        "wu_wei_combination",
        "fire",
        (
            '{"bazi_rule_version":"1.6.0","settings":{'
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
            '"shensha_set":"extended",'
            '"tai_yuan_method":"month_pillar",'
            '"tiande_zhongyue":"swap_branch",'
            '"tongzi_sha":"off",'
            '"wu_wei_combination":"fire",'
            '"xiaoyun":"after_hour_pillar",'
            '"xueren_method":"year_branch_xingxue",'
            '"xuetang_method":"ziping",'
            '"yangren_method":"lu_next",'
            '"zodiac_year_boundary":"lichun"}}'
        ),
        id="wu_wei_combination=fire",
    ),
    pytest.param(
        "xueren_method",
        "month_branch_common",
        (
            '{"bazi_rule_version":"1.6.0","settings":{'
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
        ),
        id="xueren_method=month_branch_common",
    ),
    pytest.param(
        "xuetang_method",
        "whole_pillar",
        (
            '{"bazi_rule_version":"1.6.0","settings":{'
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
            '"shensha_set":"extended",'
            '"tai_yuan_method":"month_pillar",'
            '"tiande_zhongyue":"swap_branch",'
            '"tongzi_sha":"off",'
            '"wu_wei_combination":"earth",'
            '"xiaoyun":"after_hour_pillar",'
            '"xueren_method":"year_branch_xingxue",'
            '"xuetang_method":"whole_pillar",'
            '"yangren_method":"lu_next",'
            '"zodiac_year_boundary":"lichun"}}'
        ),
        id="xuetang_method=whole_pillar",
    ),
    pytest.param(
        "xuetang_method",
        "nayin",
        (
            '{"bazi_rule_version":"1.6.0","settings":{'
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
            '"shensha_set":"extended",'
            '"tai_yuan_method":"month_pillar",'
            '"tiande_zhongyue":"swap_branch",'
            '"tongzi_sha":"off",'
            '"wu_wei_combination":"earth",'
            '"xiaoyun":"after_hour_pillar",'
            '"xueren_method":"year_branch_xingxue",'
            '"xuetang_method":"nayin",'
            '"yangren_method":"lu_next",'
            '"zodiac_year_boundary":"lichun"}}'
        ),
        id="xuetang_method=nayin",
    ),
    pytest.param(
        "yangren_method",
        "diwang",
        (
            '{"bazi_rule_version":"1.6.0","settings":{'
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
            '"shensha_set":"extended",'
            '"tai_yuan_method":"month_pillar",'
            '"tiande_zhongyue":"swap_branch",'
            '"tongzi_sha":"off",'
            '"wu_wei_combination":"earth",'
            '"xiaoyun":"after_hour_pillar",'
            '"xueren_method":"year_branch_xingxue",'
            '"xuetang_method":"ziping",'
            '"yangren_method":"diwang",'
            '"zodiac_year_boundary":"lichun"}}'
        ),
        id="yangren_method=diwang",
    ),
    pytest.param(
        "yangren_method",
        "yang_stem_only",
        (
            '{"bazi_rule_version":"1.6.0","settings":{'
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
            '"shensha_set":"extended",'
            '"tai_yuan_method":"month_pillar",'
            '"tiande_zhongyue":"swap_branch",'
            '"tongzi_sha":"off",'
            '"wu_wei_combination":"earth",'
            '"xiaoyun":"after_hour_pillar",'
            '"xueren_method":"year_branch_xingxue",'
            '"xuetang_method":"ziping",'
            '"yangren_method":"yang_stem_only",'
            '"zodiac_year_boundary":"lichun"}}'
        ),
        id="yangren_method=yang_stem_only",
    ),
]

# Default JSON without the fixed settings: the summary must not equal these digests.
WITHOUT_XIAOYUN_JSON: Final = (
    '{"bazi_rule_version":"1.6.0","settings":{'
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
    '"shensha_set":"extended",'
    '"tai_yuan_method":"month_pillar",'
    '"tiande_zhongyue":"swap_branch",'
    '"tongzi_sha":"off",'
    '"wu_wei_combination":"earth",'
    '"xueren_method":"year_branch_xingxue",'
    '"xuetang_method":"ziping",'
    '"yangren_method":"lu_next",'
    '"zodiac_year_boundary":"lichun"}}'
)
WITHOUT_FUYIN_SCOPE_JSON: Final = (
    '{"bazi_rule_version":"1.6.0","settings":{'
    '"earth_growth":"fire_earth",'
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
    '"xueren_method":"year_branch_xingxue",'
    '"xuetang_method":"ziping",'
    '"yangren_method":"lu_next",'
    '"zodiac_year_boundary":"lichun"}}'
)
WITHOUT_PALACE_MONTH_CHANGE_JSON: Final = (
    '{"bazi_rule_version":"1.6.0","settings":{'
    '"earth_growth":"fire_earth",'
    '"fuyin_scope":"natal_included",'
    '"hidden_stem_order":"software",'
    '"month_commander_method":"xu_lewu_elapsed",'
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
    '"xueren_method":"year_branch_xingxue",'
    '"xuetang_method":"ziping",'
    '"yangren_method":"lu_next",'
    '"zodiac_year_boundary":"lichun"}}'
)
WITHOUT_TAI_YUAN_METHOD_JSON: Final = (
    '{"bazi_rule_version":"1.6.0","settings":{'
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
    '"shensha_set":"extended",'
    '"tiande_zhongyue":"swap_branch",'
    '"tongzi_sha":"off",'
    '"wu_wei_combination":"earth",'
    '"xiaoyun":"after_hour_pillar",'
    '"xueren_method":"year_branch_xingxue",'
    '"xuetang_method":"ziping",'
    '"yangren_method":"lu_next",'
    '"zodiac_year_boundary":"lichun"}}'
)
WITHOUT_ZODIAC_YEAR_BOUNDARY_JSON: Final = (
    '{"bazi_rule_version":"1.6.0","settings":{'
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
    '"shensha_set":"extended",'
    '"tai_yuan_method":"month_pillar",'
    '"tiande_zhongyue":"swap_branch",'
    '"tongzi_sha":"off",'
    '"wu_wei_combination":"earth",'
    '"xiaoyun":"after_hour_pillar",'
    '"xueren_method":"year_branch_xingxue",'
    '"xuetang_method":"ziping",'
    '"yangren_method":"lu_next"}}'
)
WITHOUT_SEASONAL_EARTH_MONTHS_JSON: Final = (
    '{"bazi_rule_version":"1.6.0","settings":{'
    '"earth_growth":"fire_earth",'
    '"fuyin_scope":"natal_included",'
    '"hidden_stem_order":"software",'
    '"month_commander_method":"xu_lewu_elapsed",'
    '"palace_month_change":"zhongqi",'
    '"qiyun_conversion":"minute",'
    '"qiyun_display":"exact_with_virtual_age",'
    '"sanhe_shensha_basis":"year_and_day",'
    '"shensha_self_seat":"exclude_with_flag",'
    '"shensha_set":"extended",'
    '"tai_yuan_method":"month_pillar",'
    '"tiande_zhongyue":"swap_branch",'
    '"tongzi_sha":"off",'
    '"wu_wei_combination":"earth",'
    '"xiaoyun":"after_hour_pillar",'
    '"xueren_method":"year_branch_xingxue",'
    '"xuetang_method":"ziping",'
    '"yangren_method":"lu_next",'
    '"zodiac_year_boundary":"lichun"}}'
)
WITHOUT_MONTH_COMMANDER_METHOD_JSON: Final = (
    '{"bazi_rule_version":"1.6.0","settings":{'
    '"earth_growth":"fire_earth",'
    '"fuyin_scope":"natal_included",'
    '"hidden_stem_order":"software",'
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
    '"xueren_method":"year_branch_xingxue",'
    '"xuetang_method":"ziping",'
    '"yangren_method":"lu_next",'
    '"zodiac_year_boundary":"lichun"}}'
)
WITHOUT_FIXED_JSON: Final = (
    '{"bazi_rule_version":"1.6.0","settings":{'
    '"earth_growth":"fire_earth",'
    '"hidden_stem_order":"software",'
    '"qiyun_conversion":"minute",'
    '"qiyun_display":"exact_with_virtual_age",'
    '"sanhe_shensha_basis":"year_and_day",'
    '"shensha_self_seat":"exclude_with_flag",'
    '"shensha_set":"extended",'
    '"tiande_zhongyue":"swap_branch",'
    '"tongzi_sha":"off",'
    '"wu_wei_combination":"earth",'
    '"xueren_method":"year_branch_xingxue",'
    '"xuetang_method":"ziping",'
    '"yangren_method":"lu_next"}}'
)

# Three settings changed at once (earth_growth, tongzi_sha, yangren_method).
MULTI_CHANGE_OVERRIDES: Final = (
    ("yangren_method", "diwang"),
    ("earth_growth", "water_earth"),
    ("tongzi_sha", "on"),
)
MULTI_CHANGE_JSON: Final = (
    '{"bazi_rule_version":"1.6.0","settings":{'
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
    '"tongzi_sha":"on",'
    '"wu_wei_combination":"earth",'
    '"xiaoyun":"after_hour_pillar",'
    '"xueren_method":"year_branch_xingxue",'
    '"xuetang_method":"ziping",'
    '"yangren_method":"diwang",'
    '"zodiac_year_boundary":"lichun"}}'
)
# Same content as DEFAULT_JSON but with settings keys NOT sorted (declaration order).
UNSORTED_DEFAULT_JSON: Final = (
    '{"bazi_rule_version":"1.6.0","settings":{'
    '"earth_growth":"fire_earth",'
    '"yangren_method":"lu_next",'
    '"hidden_stem_order":"software",'
    '"shensha_self_seat":"exclude_with_flag",'
    '"sanhe_shensha_basis":"year_and_day",'
    '"wu_wei_combination":"earth",'
    '"qiyun_conversion":"minute",'
    '"qiyun_display":"exact_with_virtual_age",'
    '"shensha_set":"extended",'
    '"xuetang_method":"ziping",'
    '"tongzi_sha":"off",'
    '"xueren_method":"year_branch_xingxue",'
    '"tiande_zhongyue":"swap_branch",'
    '"xiaoyun":"after_hour_pillar",'
    '"fuyin_scope":"natal_included",'
    '"palace_month_change":"zhongqi",'
    '"tai_yuan_method":"month_pillar",'
    '"zodiac_year_boundary":"lichun",'
    '"seasonal_earth_months":"whole_month",'
    '"month_commander_method":"xu_lewu_elapsed"}}'
)
# Default JSON with spaced separators / trailing newline (non-canonical forms).
SPACED_DEFAULT_JSON: Final = DEFAULT_JSON.replace(",", ", ").replace(":", ": ")

OTHER_RULE_VERSION: Final = "1.0.1"
OTHER_RULE_VERSION_JSON: Final = (
    '{"bazi_rule_version":"1.0.1","settings":{'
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
    '"shensha_set":"extended",'
    '"tai_yuan_method":"month_pillar",'
    '"tiande_zhongyue":"swap_branch",'
    '"tongzi_sha":"off",'
    '"wu_wei_combination":"earth",'
    '"xiaoyun":"after_hour_pillar",'
    '"xueren_method":"year_branch_xingxue",'
    '"xuetang_method":"ziping",'
    '"yangren_method":"lu_next",'
    '"zodiac_year_boundary":"lichun"}}'
)
# Synthetic non-ASCII rule version, used only to pin "UTF-8, non-ASCII unescaped".
NON_ASCII_RULE_VERSION: Final = "1.0.0-測試"
NON_ASCII_JSON: Final = (
    '{"bazi_rule_version":"1.0.0-測試","settings":{'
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
    '"shensha_set":"extended",'
    '"tai_yuan_method":"month_pillar",'
    '"tiande_zhongyue":"swap_branch",'
    '"tongzi_sha":"off",'
    '"wu_wei_combination":"earth",'
    '"xiaoyun":"after_hour_pillar",'
    '"xueren_method":"year_branch_xingxue",'
    '"xuetang_method":"ziping",'
    '"yangren_method":"lu_next",'
    '"zodiac_year_boundary":"lichun"}}'
)
NON_ASCII_ESCAPED_JSON: Final = NON_ASCII_JSON.replace("測試", "\\u6e2c\\u8a66")


def sha256_hex(literal_json: str) -> str:
    """Expected digest: SHA-256 of the literal's UTF-8 bytes (no BOM, no newline)."""
    return hashlib.sha256(literal_json.encode("utf-8")).hexdigest()


def with_setting(field: str, value: str) -> BaziRuleSettings:
    """Default settings with one field replaced by the enum member of `value`."""
    defaults = default_bazi_settings()
    enum_type: type[StrEnum] = type(getattr(defaults, field))
    return dataclasses.replace(defaults, **{field: enum_type(value)})


def test_bazi_rule_version_is_1_6_0_semver() -> None:
    assert BAZI_RULE_VERSION == "1.6.0"
    assert SEMVER.fullmatch(BAZI_RULE_VERSION)


def test_bazi_material_version_is_2_11_0() -> None:
    assert BAZI_MATERIAL_VERSION == "2.11.0"
    assert SEMVER.fullmatch(BAZI_MATERIAL_VERSION)


def test_summary_of_default_settings_matches_literal_json_digest() -> None:
    summary = bazi_version_summary_code(default_bazi_settings())
    assert summary == sha256_hex(DEFAULT_JSON)


def test_summary_defaults_to_current_rule_version() -> None:
    defaults = default_bazi_settings()
    assert bazi_version_summary_code(defaults) == bazi_version_summary_code(
        defaults, BAZI_RULE_VERSION
    )


@pytest.mark.parametrize(("field", "value", "literal_json"), SINGLE_CHANGE_CASES)
def test_summary_changes_with_each_switchable_setting(
    field: str, value: str, literal_json: str
) -> None:
    summary = bazi_version_summary_code(with_setting(field, value))
    assert summary == sha256_hex(literal_json)
    assert summary != sha256_hex(DEFAULT_JSON)


def test_single_change_cases_cover_every_switchable_value() -> None:
    defaults = default_bazi_settings()
    covered: dict[str, set[str]] = {}
    for case in SINGLE_CHANGE_CASES:
        field, value, _ = case.values
        assert isinstance(field, str)
        assert isinstance(value, str)
        covered.setdefault(field, set()).add(value)
    for field in dataclasses.fields(BaziRuleSettings):
        current = getattr(defaults, field.name)
        others = {member.value for member in type(current)} - {current.value}
        if field.name in FIXED_SETTINGS:
            assert others == set(), f"{field.name} is fixed"
        else:
            assert covered.get(field.name, set()) == others, field.name


def test_all_summaries_are_distinct() -> None:
    summaries = {bazi_version_summary_code(default_bazi_settings())}
    for case in SINGLE_CHANGE_CASES:
        field, value, _ = case.values
        assert isinstance(field, str)
        assert isinstance(value, str)
        summaries.add(bazi_version_summary_code(with_setting(field, value)))
    assert len(summaries) == len(SINGLE_CHANGE_CASES) + 1


def test_fixed_settings_are_part_of_the_summary_json() -> None:
    summary = bazi_version_summary_code(default_bazi_settings())
    assert summary == sha256_hex(DEFAULT_JSON)
    assert summary != sha256_hex(WITHOUT_XIAOYUN_JSON)
    assert summary != sha256_hex(WITHOUT_FUYIN_SCOPE_JSON)
    assert summary != sha256_hex(WITHOUT_PALACE_MONTH_CHANGE_JSON)
    assert summary != sha256_hex(WITHOUT_TAI_YUAN_METHOD_JSON)
    assert summary != sha256_hex(WITHOUT_ZODIAC_YEAR_BOUNDARY_JSON)
    assert summary != sha256_hex(WITHOUT_SEASONAL_EARTH_MONTHS_JSON)
    assert summary != sha256_hex(WITHOUT_MONTH_COMMANDER_METHOD_JSON)
    assert summary != sha256_hex(WITHOUT_FIXED_JSON)


def test_literals_without_a_setting_match_the_default_otherwise() -> None:
    """Any other difference, even a space, would let the `!=` above pass anyway."""
    for left_out, literal_json in (
        (["xiaoyun"], WITHOUT_XIAOYUN_JSON),
        (["fuyin_scope"], WITHOUT_FUYIN_SCOPE_JSON),
        (["palace_month_change"], WITHOUT_PALACE_MONTH_CHANGE_JSON),
        (["tai_yuan_method"], WITHOUT_TAI_YUAN_METHOD_JSON),
        (["zodiac_year_boundary"], WITHOUT_ZODIAC_YEAR_BOUNDARY_JSON),
        (["seasonal_earth_months"], WITHOUT_SEASONAL_EARTH_MONTHS_JSON),
        (["month_commander_method"], WITHOUT_MONTH_COMMANDER_METHOD_JSON),
        (FIXED_SETTINGS, WITHOUT_FIXED_JSON),
    ):
        document = json.loads(DEFAULT_JSON)
        for name in left_out:
            del document["settings"][name]
        assert literal_json == json.dumps(document, separators=(",", ":")), left_out


def test_input_key_order_does_not_affect_summary() -> None:
    forward = dict(MULTI_CHANGE_OVERRIDES)
    backward = dict(reversed(MULTI_CHANGE_OVERRIDES))
    assert list(forward) != list(backward)
    expected = sha256_hex(MULTI_CHANGE_JSON)
    assert bazi_version_summary_code(resolve_bazi_settings(forward)) == expected
    assert bazi_version_summary_code(resolve_bazi_settings(backward)) == expected


def test_settings_construction_order_does_not_affect_summary() -> None:
    defaults = default_bazi_settings()
    pairs = [(f.name, getattr(defaults, f.name)) for f in dataclasses.fields(defaults)]
    forward = BaziRuleSettings(**dict(pairs))
    backward = BaziRuleSettings(**dict(reversed(pairs)))
    expected = sha256_hex(DEFAULT_JSON)
    assert bazi_version_summary_code(forward) == expected
    assert bazi_version_summary_code(backward) == expected


def test_summary_uses_sorted_keys_and_compact_separators() -> None:
    summary = bazi_version_summary_code(default_bazi_settings())
    assert summary != sha256_hex(UNSORTED_DEFAULT_JSON)
    assert summary != sha256_hex(SPACED_DEFAULT_JSON)
    assert summary != sha256_hex(DEFAULT_JSON + "\n")
    assert (
        summary != hashlib.sha256(b"\xef\xbb\xbf" + DEFAULT_JSON.encode()).hexdigest()
    )


def test_rule_version_change_changes_summary() -> None:
    defaults = default_bazi_settings()
    summary = bazi_version_summary_code(defaults, OTHER_RULE_VERSION)
    assert summary == sha256_hex(OTHER_RULE_VERSION_JSON)
    assert summary != bazi_version_summary_code(defaults)


def test_non_ascii_is_utf8_encoded_unescaped() -> None:
    summary = bazi_version_summary_code(default_bazi_settings(), NON_ASCII_RULE_VERSION)
    assert summary == sha256_hex(NON_ASCII_JSON)
    assert summary != sha256_hex(NON_ASCII_ESCAPED_JSON)


def test_summary_is_64_lowercase_hex() -> None:
    defaults = default_bazi_settings()
    samples = [
        bazi_version_summary_code(defaults),
        bazi_version_summary_code(defaults, OTHER_RULE_VERSION),
        bazi_version_summary_code(with_setting("shensha_set", "core")),
    ]
    for summary in samples:
        assert LOWER_HEX_64.fullmatch(summary), summary


# --- T165: `1.6.0` golden snapshot (FR-042; research R-04) ----------------------------

#: The snapshot below belongs to this rule version and domain-document edition.
SNAPSHOT_RULE_VERSION: Final = "1.6.0"
SNAPSHOT_MATERIAL_VERSION: Final = "2.11.0"
#: `sha256sum` of DEFAULT_JSON above (FR-040 defaults, all 20 settings).
GOLDEN_DEFAULT_DIGEST: Final = (
    "c2876ffe63de308328f615b2e33b42f9755581ababddc74af8385ea938ddf583"
)

_NON_RELATION_EVENTS: Final = (
    "COMPLETES_THREE_HARMONY",
    "COMPLETES_THREE_MEETING",
    "ARCH_FILLED",
    "XINGYUN_FUYIN",
    "FANYIN",
    "SUI_KE_RI",
    "RI_KE_SUI",
    "SUIYUN_BINGLIN",
)
_PAIR_EVENTS: Final = (
    "STEM_COMBINATION",
    "STEM_CLASH",
    "BRANCH_SIX_COMBINATION",
    "BRANCH_SHENG_HALF_HARMONY",
    "BRANCH_MU_HALF_HARMONY",
    "BRANCH_CLASH",
    "BRANCH_HARM",
    "BRANCH_PUNISHMENT_PAIR",
    "BRANCH_ZI_MAO_PUNISHMENT",
    "BRANCH_SELF_PUNISHMENT",
    "BRANCH_DESTRUCTION",
)
_NOT_AGAINST_DAYUN: Final = frozenset(
    {
        "BRANCH_SHENG_HALF_HARMONY",
        "BRANCH_MU_HALF_HARMONY",
        "BRANCH_SELF_PUNISHMENT",
    }
)

#: `module:NAME` -> literal value (enums as their codes; sets sorted; weights and
#: thresholds in tenths, as the comments of the modules state).
GOLDEN_CONSTANTS: Final[dict[str, object]] = {
    # Material §4.1 (FR-009): w = 專氣 1.2, 本氣 1.0, 中氣 0.5, 餘氣 0.3.
    "tables.hidden_stems:_WEIGHT_TENTHS": {
        "zhuanqi": 12,
        "benqi": 10,
        "zhongqi": 5,
        "yuqi": 3,
    },
    # FR-014, FR-015 / material §7.2: a stem counts 1.0 and scores 10 points,
    # a hidden stem scores w x 10, the month branch x 1.5; units of 1/20 point.
    "structure:_STEM_TENTHS": 10,
    "structure:_SCORE_UNITS": 20,
    "structure:_STEM_TWENTIETHS": 200,
    "structure:_MONTH_RATIO": [3, 2],
    # FR-027 / material §14.3, §10.1.
    "cong_huaqi:_ROOT_BLOCK": 5,
    "cong_huaqi:_E_MIN": 30,
    "cong_huaqi:_PARALLEL_GAP": 5,
    "cong_huaqi:_F_STRICT": 5,
    "cong_huaqi:_F_YIN_TREND": 10,
    "cong_huaqi:_HUA_ROOT_MIN": 15,
    "cong_huaqi:_DM_SAME_MAX": 15,
    # Material §11.1, §14.1: 甲祿寅 … 癸祿子; 甲卯 丙午 戊午 庚酉 壬子.
    "cong_huaqi:_LU_BRANCH": [2, 3, 5, 6, 5, 6, 8, 9, 11, 0],
    "cong_huaqi:_YANG_REN_BRANCH": {"0": 3, "2": 6, "4": 6, "6": 9, "8": 0},
    # data-model §2.19: condition sources and the grade precedence.
    "cong_huaqi:_SOURCES": {
        "c1": "PRODUCT_DEFINED",
        "c2": "CLASSICAL_CORE_GATE",
        "c3": "MODERN_TEXTBOOK",
        "c4": "CLASSICAL_PRINCIPLE_PRODUCT_QUANTIFIED",
        "c5a": "CLASSICAL_CORE_GATE",
        "c5b": "PRODUCT_DEFINED",
        "c6": "CLASSICAL_CORE_GATE",
        "c7": "CLASSICAL_CORE_GATE",
    },
    "cong_huaqi:_GRADE_STEPS": [
        [["c1"], "combined_not_transformed_separated"],
        [["c7"], "contested_combination"],
        [["c2"], "combined_not_transformed_no_season"],
        [["c5a"], "combination_bound"],
        [["c3", "c4", "c5b", "c6"], "false_transformation"],
    ],
    # Material §4.2: 子水 丑土 寅卯木 辰土 巳午火 未土 申酉金 戌土 亥水.
    "pillars:_BRANCH_ELEMENTS": [4, 2, 0, 0, 2, 1, 1, 2, 3, 3, 2, 4],
    # Material §2.3 (FR-080): the element in season of each month branch, 子 to 亥; then
    # the state of that element, of the one it generates, of the one it controls, of
    # the one that controls it and of the one that generates it.
    "tables.seasonal:MONTH_ELEMENTS": [4, 2, 0, 0, 2, 1, 1, 2, 3, 3, 2, 4],
    "tables.seasonal:STATES_FROM_MONTH_ELEMENT": ["wang", "xiang", "si", "qiu", "xiu"],
    # Material §14.2 (FR-081), 子 to 亥: stems in command and their days.
    "tables.seasonal:COMMANDER_SEGMENTS": [
        [{"stems": stems, "days": days} for stems, days in segments]
        for segments in (
            [([8], 10), ([9], 20)],
            [([9], 9), ([7], 3), ([5], 18)],
            [([4], 7), ([2], 7), ([0], 16)],
            [([0], 10), ([1], 20)],
            [([1], 9), ([9], 3), ([4], 18)],
            [([4], 5), ([6], 9), ([2], 16)],
            [([2], 10), ([5], 9), ([3], 11)],
            [([3], 9), ([1], 3), ([5], 18)],
            [([4, 5], 10), ([8], 3), ([6], 17)],
            [([6], 10), ([7], 20)],
            [([7], 9), ([3], 3), ([4], 18)],
            [([4], 7), ([0], 5), ([8], 18)],
        )
    ],
    # FR-032, FR-034: ten steps.
    "liunian:_DAYUN_STEP_COUNT": 10,
    # FR-016 / material §10.3: a complete group hides its own half harmonies and arch.
    "relations:_COMPLETE_JU_TYPES": ["BRANCH_THREE_HARMONY", "BRANCH_THREE_MEETING"],
    "relations:_SUPPRESSED_BY_COMPLETE_JU": [
        "BRANCH_ARCH_HARMONY",
        "BRANCH_MU_HALF_HARMONY",
        "BRANCH_SHENG_HALF_HARMONY",
    ],
    "liunian:_SUPPRESSED_BY_COMPLETED_JU": [
        "BRANCH_MU_HALF_HARMONY",
        "BRANCH_SHENG_HALF_HARMONY",
    ],
    # data-model §1.13, §2.22, §2.23; FR-032, FR-035: event whitelists.
    "liunian:_PAIR_RELATION_TO_EVENT": {name: name for name in _PAIR_EVENTS},
    "liunian:_LIUNIAN_DAYUN_PAIR_RELATION_TO_EVENT": {
        name: name for name in _PAIR_EVENTS if name not in _NOT_AGAINST_DAYUN
    },
    "dayun:_DAYUN_NATAL_EVENTS": sorted(
        {*_PAIR_EVENTS, "BRANCH_PUNISHMENT_FULL", *_NON_RELATION_EVENTS[:5]}
    ),
    # data-model §1.8; FR-019–FR-023: which Shensha are core, and their basis.
    "shensha:_CORE_CODES": sorted(
        """
        tianyi_guiren wenchang_guiren lushen yangren jinyu guoyin_guiren yima taohua
        huagai jiangxing jiesha wangshen hongluan tianxi guchen guasu tiande_guiren
        yuede_guiren tianyi_doctor kuigang
        """.split()
    ),
    "shensha:_DAY_STEM_TABLE_CODES": [
        "tianyi_guiren",
        "wenchang_guiren",
        "lushen",
        "yangren",
        "jinyu",
        "guoyin_guiren",
    ],
    "shensha:_YEAR_BRANCH_CORE_CODES": ["hongluan", "tianxi", "guchen", "guasu"],
    "shensha:_YEAR_BRANCH_EXTENDED_CODES": ["sangmen", "diaoke", "pima"],
    "shensha:_DAY_STEM_HIT_CODES": ["tiande_guiren", "yuede_guiren"],
    "shensha:_TONGZI_SCOPE": ["day", "hour"],
    "shensha:_SANHE_GROUPS": {
        "year_and_day": ["day_branch_group", "year_branch_group"],
        "year_only": ["year_branch_group"],
        "day_only": ["day_branch_group"],
    },
    # Material §11.4: noted stems/branches for second readings / common-table additions.
    "tables.shensha:LIUXIA_NOTED_STEM": 7,
    "tables.shensha:FUXING_NOTED_STEMS": [1, 9],
    "tables.shensha:FUXING_NOTED_BRANCH": 3,
    "tables.shensha:HONGYAN_NOTED_STEM": 1,
    # Round 24: 丁, 己 and 壬 differ from the common table; 戊 has the other reading 丑.
    "tables.shensha:TIANGUAN_CLASSICAL_NOTED_STEMS": [3, 5, 8],
    "tables.shensha:TIANGUAN_ALT_CHOU_NOTED_STEM": 4,
    # Material §14.1 (FR-025): 辰戌丑未 are the Zaqi months; ten god -> Geju name.
    "tables.geju:ZAQI_BRANCHES": [1, 4, 7, 10],
    "tables.geju:TEN_GOD_TO_GEJU_NAME": {
        god: f"{god}_ge"
        for god in """
        shishen shangguan piancai zhengcai qisha zhengguan pianyin zhengyin
        """.split()
    },
    # FR-003: calendar settings that BaZi supplies when they are omitted.
    "settings:DEFAULT_CALENDAR_SETTINGS_FOR_BAZI": {
        "year_boundary": "lichun",
        "late_zi_day": "advance",
        "late_zi_hour_stem_basis": "follow_day_pillar",
        "true_solar_time": "off",
        "lunar_table_basis": "utc_plus_8",
    },
    # FR-040 / data-model §1.18.
    "settings:DEFAULT_BAZI_SETTINGS": json.loads(DEFAULT_JSON)["settings"],
    # FR-049, FR-026: notices and label codes attached to every result.
    "chart:DEFAULT_NOTICE_CODES": ["TRADITIONAL_CULTURE_REFERENCE"],
    "geju:GEJU_LABEL_CODES": ["TRADITIONAL_TERM", "CANDIDATE_NOT_CONCLUSION"],
    "cong_huaqi:_LABEL_CODES": ["GATE_EVIDENCE", "CANDIDATE_NOT_CONCLUSION"],
    # data-model §2.27: rule codes.
    "pillars:DAY_MASTER_RULE_CODE": "DAY_MASTER_FROM_DAY_STEM",
    "pillars:_GROWTH_STAGE_RULE_CODES": {
        "fire_earth": "GROWTH_STAGE_FIRE_EARTH",
        "water_earth": "GROWTH_STAGE_WATER_EARTH",
    },
    "pillars:_HIDDEN_STEM_RULE_PREFIXES": {
        "software": "HIDDEN_STEMS_SOFTWARE",
        "book": "HIDDEN_STEMS_BOOK",
    },
    "pillars:_BRANCH_CODES": "ZI CHOU YIN MAO CHEN SI WU WEI SHEN YOU XU HAI".split(),
    "tables.relations:NATAL_FUYIN_RULE_CODE": "FUYIN_NATAL",
    "tables.relations:BRANCH_FUYIN_RULE_CODE": "FUYIN_BRANCH",
    "seasonal:SEASONAL_STATES_RULE_CODE": "SEASONAL_STATES_MONTH_BRANCH",
    "seasonal:MONTH_COMMANDER_RULE_CODE": "MONTH_COMMANDER_XU_LEWU",
    "geju:GEJU_JIANLU_RULE_CODE": "GEJU_JIANLU",
    "geju:GEJU_YUEREN_RULE_CODE": "GEJU_YUEREN",
    "geju:GEJU_YUEJIE_RULE_CODE": "GEJU_YUEJIE",
    "geju:GEJU_ZAQI_RULE_CODE": "GEJU_ZAQI",
    "geju:GEJU_MONTH_BENQI_RULE_CODE": "GEJU_MONTH_BENQI",
    "geju:GEJU_TRANSPARENT_STEM_RULE_CODE": "GEJU_TRANSPARENT_STEM",
    "cong_huaqi:YINBI_VALIDATION_RULE_CODE": "YINBI_COMBINATION_VALIDATION",
    "cong_huaqi:YIN_STEM_TREND_NOTE": "YIN_STEM_TREND_THRESHOLD",
    "cong_huaqi:HUAQI_ROOT_NOT_DISTURBED": "7_root_not_disturbed",
    "cong_huaqi:HUAQI_COUNTERPART_ROOT": "7_counterpart_root",
    "shensha:_YANGREN_VARIANT": {
        "lu_next": "LU_NEXT",
        "diwang": "DIWANG",
        "yang_stem_only": "YANG_STEM_ONLY",
    },
    **{
        f"liunian:EVENT_{name}_RULE_CODE": f"EVENT_{name}"
        for name in _NON_RELATION_EVENTS
    },
    "rule_version:BAZI_RULE_VERSION": SNAPSHOT_RULE_VERSION,
    "rule_version:BAZI_MATERIAL_VERSION": SNAPSHOT_MATERIAL_VERSION,
}


def _plain(value: Any) -> Any:
    """JSON data without any project serialisation: codes, integers, lists, objects."""
    if isinstance(value, StrEnum):
        return value.value
    if value is None or isinstance(value, bool | int | str):
        return value
    if isinstance(value, Decimal):
        return str(value)
    if dataclasses.is_dataclass(value):
        return {
            field.name: _plain(getattr(value, field.name))
            for field in dataclasses.fields(value)
        }
    if isinstance(value, Mapping):
        return {str(_plain(key)): _plain(item) for key, item in value.items()}
    if isinstance(value, set | frozenset):
        return sorted(_plain(item) for item in value)
    if isinstance(value, tuple | list):
        return [_plain(item) for item in value]
    raise TypeError(f"no snapshot form for {type(value).__name__}")


def _constant(key: str) -> Any:
    module, name = key.split(":")
    return getattr(importlib.import_module(f"hbof.bazi.domain.{module}"), name)


def _rows_digest(rows: list[Any]) -> str:
    text = json.dumps(
        _plain(rows), ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    return sha256_hex(text)


STEMS: Final = range(10)
BRANCHES: Final = range(12)


def _ganzhi(index: int) -> GanZhi:
    return GanZhi(stem=index % 10, branch=index % 12, index=index)


def _items(key: str) -> Callable[[], list[Any]]:
    """Rows of a module table: `[key, value]` pairs of a mapping, or the items."""

    def rows() -> list[Any]:
        table = _constant(key)
        if isinstance(table, Mapping):
            return [[name, value] for name, value in table.items()]
        return sorted(table) if isinstance(table, frozenset) else list(table)

    return rows


@dataclasses.dataclass(frozen=True)
class TableSnapshot:
    """Rows of one lookup table and the full-table test that checks them."""

    rows: Callable[[], list[Any]]
    count: int
    sha256: str


def _palace_rows() -> list[Any]:
    """Year stem, palace month, hour -> 命宮, 身宮今法, 身宮古法 (cycle indices)."""
    rows: list[Any] = []
    for stem in STEMS:
        for month in BRANCHES:
            for hour in BRANCHES:
                ming_gong, shen_gong = palace_pillars(
                    year_stem=stem, palace_month_branch=month, hour_branch=hour
                )
                pillars = (ming_gong, shen_gong.modern, shen_gong.classical)
                rows.append([stem, month, hour, *(p.ganzhi.index for p in pillars)])
    return rows


_SHENSHA: Final = "tables.shensha:"
GOLDEN_TABLES: Final[dict[str, TableSnapshot]] = {
    # test_tables_basic.py: test_ten_god, test_hidden_stems, test_growth_stage,
    # test_nayin, test_xun_void. test_settings_tables.py: the two alternatives.
    "ten_gods": TableSnapshot(
        lambda: [[a, b, ten_god(a, b)] for a in STEMS for b in STEMS],
        100,
        "0c09b4ad2f2d88aebca9253429a69644175b292c529bde79f7d4e516afab61fc",
    ),
    "hidden_stems_software": TableSnapshot(
        lambda: [hidden_stems(b, HiddenStemOrder.SOFTWARE) for b in BRANCHES],
        12,
        "e3fc993029a29d7e5a94b511c14ca12da8d3ccc6f2de633b3ca2a56fd7b9d3aa",
    ),
    "hidden_stems_book": TableSnapshot(
        lambda: [hidden_stems(b, HiddenStemOrder.BOOK) for b in BRANCHES],
        12,
        "773882d8149a67942e9f5800d82d43b0bcbfb872091f3e1647fdf5a1e14d1b13",
    ),
    "growth_fire_earth": TableSnapshot(
        lambda: [
            [s, b, growth_stage(s, b, EarthGrowth.FIRE_EARTH)]
            for s in STEMS
            for b in BRANCHES
        ],
        120,
        "852ffd3649bcc3314e8e3305596179953f4e15fbc57dc5e0d8ec5500ce03a097",
    ),
    "growth_water_earth": TableSnapshot(
        lambda: [
            [s, b, growth_stage(s, b, EarthGrowth.WATER_EARTH)]
            for s in STEMS
            for b in BRANCHES
        ],
        120,
        "2b23ec7d18d55478ce6c3720d5f95cfec44a22f54b5420726ba7c7f482443b0c",
    ),
    "nayin": TableSnapshot(
        lambda: [[i, nayin(_ganzhi(i))] for i in range(60)],
        60,
        "5ed27ae3eec1863b0788d326b70c509b1188644c0e9162b9989e9024d8eb55b7",
    ),
    "xun_void": TableSnapshot(
        lambda: [[i, xun_void(_ganzhi(i))] for i in range(60)],
        60,
        "8ea7240371d6adf2e929e1a8d008ddd677854f5ed3556f2d8defadd0fee56d80",
    ),
    # test_auxiliary.py. The hashes are those of the hand count and of the literal
    # tables there, not of the output of `auxiliary.py`.
    "tai_yuan": TableSnapshot(
        lambda: [[i, tai_yuan(_ganzhi(i)).ganzhi.index] for i in range(60)],
        60,
        "93afc3f20f28ed9ce45179361674d245bea0b8f6cf3c792982ac76e473edfd72",
    ),
    "tai_xi": TableSnapshot(
        lambda: [[i, tai_xi(_ganzhi(i)).ganzhi.index] for i in range(60)],
        60,
        "042135cabab8f5270542abbd48ddcd02edfed37ccdbfbde945d03f6bd907134b",
    ),
    "palaces": TableSnapshot(
        _palace_rows,
        1440,
        "d4dab4f50bdd9bacee25f3af7110e9cb9e2159fec21a0bf284a49d971f52a8d3",
    ),
    # test_relations_tables.py: the exhaustive 100 / 144 / 220 tests and catalog counts;
    # test_settings_tables.py: 午未 as fire.
    "stem_pairs": TableSnapshot(
        lambda: list(all_stem_pair_relations()),
        9,
        "ad9865cfbba3476d3c53e1332bad2350b25e125f1a4981fb9975b0c025985408",
    ),
    "branch_pairs_wu_wei_earth": TableSnapshot(
        lambda: list(all_branch_pair_relations(WuWeiCombination.EARTH)),
        47,
        "76a2ff90dee15bcd5008b1e2a660a05d68941fa79ffb262820fbef4c4e729d66",
    ),
    "branch_pairs_wu_wei_fire": TableSnapshot(
        lambda: list(all_branch_pair_relations(WuWeiCombination.FIRE)),
        47,
        "90788ae04a5753d4a1ecdcfb26fd3e135f717c5f04f5e0de6476f38edd01126a",
    ),
    "branch_triples": TableSnapshot(
        lambda: list(all_branch_triple_relations()),
        10,
        "4ed1dbc1ab1c400b2887c8ca925a083c57b52bbe6f0b99bfe99a486bbcaf6d10",
    ),
    # test_huaqi_evaluation.py: the full table of material §10.1 (2).
    "hua_months": TableSnapshot(
        lambda: [[element, hua_months(element)] for element in range(5)],
        5,
        "e9b50cd57e572624c01a00a4f29e59d4a28b47a2af1cfea1e4b581d75dfc1d25",
    ),
    # test_geju_names.py: test_base_table_all_120_combinations.
    "geju_base": TableSnapshot(
        lambda: [month_order_base_entry(s, b) for s in STEMS for b in BRANCHES],
        120,
        "e0b5e86b8de091076064f45bb41adaecaa82b8875b269122fe8e40db3ec7a6f3",
    ),
    # test_shensha_core.py, test_shensha_extended.py, test_shensha_settings.py.
    "DAY_STEM_BRANCH_TARGETS": TableSnapshot(
        _items(_SHENSHA + "DAY_STEM_BRANCH_TARGETS"),
        8,
        "db38454921ddde5a9578e04b53715bf76feeeb047cef71387b2d1f0ce3f99fb0",
    ),
    "YANGREN_TARGETS": TableSnapshot(
        _items(_SHENSHA + "YANGREN_TARGETS"),
        3,
        "43377a133b812b6edd73d2999264a0f3ecb80de1eea3fee98275e62d16535a95",
    ),
    "SANHE_GROUP": TableSnapshot(
        _items(_SHENSHA + "SANHE_GROUP"),
        12,
        "c4e1d85c3b1690754978edd2c99cf18de2dc457fe2dc0bd5b859d7bf7560f62d",
    ),
    "SANHE_TARGETS": TableSnapshot(
        _items(_SHENSHA + "SANHE_TARGETS"),
        6,
        "af23fe7571a064de331a89961f40104e55aa6f469d050af1bcda61e2c0e7253e",
    ),
    "YEAR_BRANCH_TARGETS": TableSnapshot(
        _items(_SHENSHA + "YEAR_BRANCH_TARGETS"),
        7,
        "72e6c7776f7c8624ba7541963bb1fbf82c24e54bb1405968010cd6f498f59310",
    ),
    "XUEREN_YEAR_BRANCH": TableSnapshot(
        _items(_SHENSHA + "XUEREN_YEAR_BRANCH"),
        12,
        "d67f81c4f55c8ebe3f05a52e8c64e44a38dd5c21107501a5201ae774c6fce864",
    ),
    "TIANYI_DOCTOR": TableSnapshot(
        _items(_SHENSHA + "TIANYI_DOCTOR"),
        12,
        "360e503613785cf5179193384bacbc164c097efa9725f41c1fac210af32ef73a",
    ),
    "XUEREN_MONTH_BRANCH": TableSnapshot(
        _items(_SHENSHA + "XUEREN_MONTH_BRANCH"),
        12,
        "7340e6fc1658e78bfb5e3063bd13a40414dd37905d6ea796ce982beb15abdf2c",
    ),
    "TIANDE_STEM": TableSnapshot(
        _items(_SHENSHA + "TIANDE_STEM"),
        8,
        "0710dda1533cbd5e29a5c50ca68dc0bf3d88da745e1acd38248438c13763e23e",
    ),
    "TIANDE_ZHONGYUE_SWAP_BRANCH": TableSnapshot(
        _items(_SHENSHA + "TIANDE_ZHONGYUE_SWAP_BRANCH"),
        4,
        "aa52a34b0755c5ae1d610df5e322a396d4bfaf7d101fb6ddbf9a0a8be64dff96",
    ),
    "YUEDE": TableSnapshot(
        _items(_SHENSHA + "YUEDE"),
        12,
        "d879ffa75122f1633a62d5b47c2c3c49943b5a8c085a1a5c71c73a5ad8b9bf63",
    ),
    "DAY_PILLAR_SETS": TableSnapshot(
        _items(_SHENSHA + "DAY_PILLAR_SETS"),
        4,
        "c55bc49d6df0a1e1a70293d2b27c2aebca01cf9021426ca095ffcbf25229ba07",
    ),
    # test_shensha_round19.py: the round 19 tables of material v2.7.0 §11.4, with
    # 天官貴人 as in v2.11.0.
    "YEAR_AND_DAY_STEM_TARGETS": TableSnapshot(
        _items(_SHENSHA + "YEAR_AND_DAY_STEM_TARGETS"),
        3,
        "1d987faee971ddc5fe275df6636d69eac9cb26c5c06eafc55ecfd2be5307b1fd",
    ),
    "DEXIU_STEMS_BY_SANHE_GROUP": TableSnapshot(
        _items(_SHENSHA + "DEXIU_STEMS_BY_SANHE_GROUP"),
        4,
        "92cf9cd2a166f07e4c28e34f3e5d3aa5f6766fe90b46fc7203a02f0f2e19dca8",
    ),
    "HONGYAN_TARGETS": TableSnapshot(
        _items(_SHENSHA + "HONGYAN_TARGETS"),
        10,
        "871d5e28dd7a1ca675e094c77baf4b86db8a323fafe00f76488939f9a2377a89",
    ),
    "GOUJIAO_TARGETS": TableSnapshot(
        _items(_SHENSHA + "GOUJIAO_TARGETS"),
        12,
        "22568b6d9452852685a8eac341a55480fc754dd7c7861ebdc586ba6331fa58d6",
    ),
    "LIUE_TARGETS": TableSnapshot(
        _items(_SHENSHA + "LIUE_TARGETS"),
        4,
        "89199be7d492b1e4b3724f8fb112f990b0f54bdd2bdb847e9a63e482a634ecaf",
    ),
    # test_shensha_round24.py: material v2.11.0 §11.4, 午子卯酉 by the same groups.
    "ZAISHA_TARGETS": TableSnapshot(
        _items(_SHENSHA + "ZAISHA_TARGETS"),
        4,
        "78fe8053387a0cf141b15ad8f2d8ef1e289ff6db1dc48dd2e62d674fe8aa52d8",
    ),
    "XUETANG_WHOLE_PILLAR": TableSnapshot(
        _items(_SHENSHA + "XUETANG_WHOLE_PILLAR"),
        10,
        "08df5e8a7fdc4af35aebd39aa05ed8d6abf07b2551be866264f865e243bf5af9",
    ),
    "CIGUAN_WHOLE_PILLAR": TableSnapshot(
        _items(_SHENSHA + "CIGUAN_WHOLE_PILLAR"),
        10,
        "ed66a4c7a85a49fefe0a5a78a9f177abdf6e688de1aa96e37c5d8ed4b28679b5",
    ),
    "XUETANG_NAYIN": TableSnapshot(
        _items(_SHENSHA + "XUETANG_NAYIN"),
        5,
        "af4bd400543acd1e4929dec33d581b1f4993534756c6618b36e36c7b94349f88",
    ),
    "CIGUAN_NAYIN": TableSnapshot(
        _items(_SHENSHA + "CIGUAN_NAYIN"),
        5,
        "be1f3c7ffdbca221530bad72bdfba3ffd80047b7cdd52c1ac1b5d9534020a36e",
    ),
    "TONGZI_SEASON": TableSnapshot(
        _items(_SHENSHA + "TONGZI_SEASON"),
        12,
        "bedee83acb7c94dd00ddb80d3db5383e92ebb1eafe8677fa87604d02ac862a5b",
    ),
    "TONGZI_NAYIN": TableSnapshot(
        _items(_SHENSHA + "TONGZI_NAYIN"),
        5,
        "8b931f673e6b5de7cf9043f262592fb8012f9052a3ba06de245da5cfc11f224e",
    ),
}
#: Constants whose whole content is part of a table hashed above.
CONTAINED_IN_TABLES: Final = {
    "tables.ten_gods:_BY_RELATION": "ten_gods",
    "tables.ten_gods:_TEN_GODS": "ten_gods",
    "tables.hidden_stems:_HIDDEN_STEMS": "hidden_stems_software",
    "tables.hidden_stems:_BOOK_HIDDEN_STEMS": "hidden_stems_book",
    "tables.hidden_stems:_TABLES": "hidden_stems_book",
    "tables.growth:_YANG_FIRE": "growth_fire_earth",
    "tables.growth:_YIN_FIRE": "growth_fire_earth",
    "tables.growth:_BRANCHES_BY_STAGE": "growth_fire_earth",
    "tables.growth:_WATER_EARTH_BRANCHES_BY_STAGE": "growth_water_earth",
    "tables.growth:_ROWS": "growth_water_earth",
    "tables.growth:_GROWTH": "growth_water_earth",
    "tables.nayin:_NAYIN_PAIRS": "nayin",
    "tables.xunkong:_XUN_VOIDS": "xun_void",
    "tables.relations:_STEM_PAIR_ENTRIES": "stem_pairs",
    "tables.relations:_WU_WEI_EARTH": "branch_pairs_wu_wei_earth",
    "tables.relations:_WU_WEI_FIRE": "branch_pairs_wu_wei_fire",
    "tables.relations:_BRANCH_PAIR_ENTRIES": "branch_pairs_wu_wei_earth",
    "tables.relations:_BRANCH_PAIR_ENTRIES_BY_WU_WEI": "branch_pairs_wu_wei_fire",
    "tables.relations:_BRANCH_TRIPLE_ENTRIES": "branch_triples",
    "tables.huaqi_months:_HUA_MONTHS": "hua_months",
    "tables.geju:LUSHEN_BRANCH_BY_STEM": "geju_base",
    "tables.geju:YANG_YANGREN_BRANCH_BY_STEM": "geju_base",
    "tables.geju:YIN_YUEJIE_PAIRS": "geju_base",
    "tables.geju:EARTH_DM_JIECAI_ZAQI_PAIRS": "geju_base",
    "tables.geju:JIANLU_OVER_RESOURCE_PAIRS": "geju_base",
    "tables.geju:JI_SI_PAIR": "geju_base",
    "tables.geju:_BASE_GEJU_GRID": "geju_base",
    "tables.geju:_MONTH_ORDER_BASE_TABLE": "geju_base",
    "tables.shensha:_SPRING_AUTUMN": "TONGZI_SEASON",
    "tables.shensha:_SUMMER_WINTER": "TONGZI_SEASON",
}
#: Output order, lookup indexes and input or pointer vocabularies: no rule content.
NOT_RULE_CONTENT: Final = frozenset(
    {
        "tables.relations:_RELATION_TYPE_ORDER",
        "tables.relations:_STEM_PAIR_INDEX",
        "tables.relations:_BRANCH_PAIR_INDEX",
        "tables.relations:_BRANCH_TRIPLE_INDEX",
        "relations:_PILLAR_ORDER",
        "relations:_EXTERNAL_ORDER_RANK",
        "relations:_RELATION_TYPE_ORDER",
        "liunian:_PILLAR_ORDER",
        "liunian:_EXTERNAL_RANK",
        "liunian:_EVENT_TYPE_ORDER",
        "shensha:_ALL_POSITIONS",
        "shensha:_POSITION_ORDER",
        "shensha:_CODE_ORDER",
        "shensha:_GROUP_ORDER",
        "shensha:_NOTE_ORDER",
        "cong_huaqi:_YMH",
        "cong_huaqi:_PAIRS",
        "settings:_FIELD_TYPES",
        "settings:_SORTED_FIELD_NAMES",
        "settings:_GENDER_VALUES",
    }
)
#: Error vocabulary and JSON Pointer lists (data-model §2.26; their own tests).
MODULES_WITHOUT_RULES: Final = frozenset({"codes", "errors", "models", "undetermined"})
CHART_POINTER_CONSTANTS: Final = re.compile(
    r"chart:(_POINTER_VOCABULARY|_WHOLE_CHART_DEPS|_DEPS_[A-Z]+|_STATIC_UPSTREAM_DEPS|"
    r"_DST_[A-Z_]+|_WINDOW_LIMITATION)"
)


def _declared_constants() -> set[str]:
    """`module:NAME` of every module-level constant in `hbof.bazi.domain`."""
    root = Path(hbof.bazi.domain.__file__).parent
    found: set[str] = set()
    for path in root.rglob("*.py"):
        module = ".".join(path.relative_to(root).with_suffix("").parts)
        for node in ast.parse(path.read_text(encoding="utf-8")).body:
            targets: list[ast.expr] = []
            if isinstance(node, ast.Assign):
                targets = node.targets
            elif isinstance(node, ast.AnnAssign):
                targets = [node.target]
            found.update(
                f"{module}:{target.id}"
                for target in targets
                if isinstance(target, ast.Name) and target.id.isupper()
            )
    return found


def test_snapshot_belongs_to_the_current_rule_version() -> None:
    assert BAZI_RULE_VERSION == SNAPSHOT_RULE_VERSION
    assert BAZI_MATERIAL_VERSION == SNAPSHOT_MATERIAL_VERSION


@pytest.mark.parametrize("key", GOLDEN_CONSTANTS)
def test_golden_constants(key: str) -> None:
    assert _plain(_constant(key)) == GOLDEN_CONSTANTS[key]


def test_golden_default_settings_digest() -> None:
    assert bazi_version_summary_code(default_bazi_settings()) == GOLDEN_DEFAULT_DIGEST


@pytest.mark.parametrize("name", GOLDEN_TABLES)
def test_golden_table_rows_and_hash(name: str) -> None:
    golden = GOLDEN_TABLES[name]
    rows = golden.rows()
    assert len(rows) == golden.count
    assert _rows_digest(rows) == golden.sha256


def test_every_rule_constant_is_in_the_snapshot() -> None:
    declared = {
        key
        for key in _declared_constants()
        if key.split(":")[0] not in MODULES_WITHOUT_RULES
        and not CHART_POINTER_CONSTANTS.fullmatch(key)
    }
    hashed = {key for key in declared if key.removeprefix(_SHENSHA) in GOLDEN_TABLES}
    assert set(CONTAINED_IN_TABLES.values()) <= set(GOLDEN_TABLES)
    pinned = {*GOLDEN_CONSTANTS, *CONTAINED_IN_TABLES, *hashed}
    assert sorted(declared - pinned - NOT_RULE_CONTENT) == []
    assert sorted((pinned | NOT_RULE_CONTENT) - declared) == []


# Thresholds written inside functions are pinned by their behaviour at the boundary.


@pytest.mark.parametrize(
    ("units", "passed"),
    [
        # Day Master 甲 (wood 0); followed element: earth 2; support = water + wood.
        # The largest element with exactly 30% of the total passes, one unit less fails.
        ((290, 200, 300, 200, 10), True),
        ((290, 201, 299, 200, 10), False),
        # Not the largest: exactly 1.5 x the support passes, one unit less fails.
        ((100, 400, 300, 100, 100), True),
        ((100, 400, 299, 101, 100), False),
    ],
)
def test_gate_f_share_and_multiplier_boundaries(
    units: tuple[int, ...], passed: bool
) -> None:
    """FR-027 (f) / material §14.3: largest and ≥ 30%, or ≥ 1.5 x support."""
    total = sum(units)
    evidence = cong_huaqi.CongEvidence(
        day_stem=0,
        e=(),
        e_tenths=(0,) * 5,
        hidden_tenths=(0,) * 5,
        f=FValue(Decimal(0), ()),
        f_tenths=0,
        element_units=units,
        total_units=total,
        element_percents=(Decimal(0),) * 5,
        raw_yinbi_roots=(),
    )
    gate = cong_huaqi._gate_f(evidence, 2, partial=False)
    assert gate.state is (GateState.PASSED if passed else GateState.FAIL)
    assert gate.values["percent_threshold"] == Decimal(30)
    assert gate.values["support_multiplier"] == Decimal("1.5")


DAY_SECONDS: Final = 86_400


@pytest.mark.parametrize(
    ("method", "seconds", "minutes", "interval"),
    [
        # FR-029 / material §15.2: 3 days = 1 year, 1 day = 4 months, one shichen
        # (120 minutes) = 10 days, 1 minute = 2 hours; seconds round half up.
        ("minute", 3 * DAY_SECONDS, 4320, (1, 0, 0, 0)),
        ("minute", DAY_SECONDS, 1440, (0, 4, 0, 0)),
        ("minute", 7200, 120, (0, 0, 10, 0)),
        ("minute", 11 * 60, 11, (0, 0, 0, 22)),
        ("minute", 29, 0, (0, 0, 0, 0)),
        ("minute", 30, 1, (0, 0, 0, 2)),
        # Whole shichen only, 10 days each; the rest is dropped.
        ("shichen", 7199, 119, (0, 0, 0, 0)),
        ("shichen", 7200, 120, (0, 0, 10, 0)),
        ("shichen", 3 * DAY_SECONDS + 3 * 7200 + 7199, 4799, (1, 1, 0, 0)),
    ],
)
def test_golden_qiyun_conversion_ratios(
    method: str, seconds: int, minutes: int, interval: tuple[int, ...]
) -> None:
    assert dayun._convert(seconds, QiyunConversion(method)) == (
        minutes,
        YMDH(*interval),
    )


@pytest.mark.parametrize(
    ("days", "virtual_age"), [(0, 1), (1, 1), (2, 2), (3, 2), (4, 2), (5, 3), (30, 11)]
)
def test_golden_whole_year_shorthand(days: int, virtual_age: int) -> None:
    """FR-031: 3 days = 1 year, a rest of 1 is dropped, 2 rounds up; then plus one."""
    label = dayun._shorthand(
        [days * DAY_SECONDS + DAY_SECONDS - 1], QiyunDisplay.WITH_WHOLE_YEAR_SHORTHAND
    )
    assert label is not None
    assert (label.years.earliest, label.years.latest) == (virtual_age,) * 2


def test_golden_jiaoyun_adds_calendar_units_and_floors_to_the_hour() -> None:
    """OD-05: years, then calendar months (each clamped), then days and hours."""
    born = datetime.fromisoformat("2000-02-29T10:59:59")
    assert dayun.jiaoyun_at(born, YMDH(1, 1, 0, 0)).isoformat() == "2001-03-28T10:00:00"
    assert dayun.jiaoyun_at(born, YMDH(0, 0, 1, 14)).isoformat() == (
        "2000-03-02T00:00:00"
    )
    assert dayun.jiaoyun_at(born, YMDH(0, 0, 0, 0)) == born - timedelta(
        minutes=59, seconds=59
    )
