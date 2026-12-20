"""BaZi rule version constants and version summary code (tasks T037; FR-041, FR-042).

Version summary (research R-04; data-model §2.3; owner ruling IMPL-01, 2026-12-20):
SHA-256 of the canonical JSON
`{"bazi_rule_version":<BAZI_RULE_VERSION>,"settings":{<all 15 BaZi settings>}}` with
keys sorted recursively, compact separators (`,` / `:`), UTF-8, non-ASCII unescaped,
no BOM and no trailing newline; output is 64 lowercase hexadecimal characters.

Every expected digest is computed here with `hashlib` over a hand-written literal JSON
string; the system's canonicalisation / serialisation is never called to build an
expected value.
"""

from __future__ import annotations

import dataclasses
import hashlib
import re
from enum import StrEnum
from typing import Final

import pytest

from hbof.bazi.domain.models import BaziRuleSettings
from hbof.bazi.domain.rule_version import (
    BAZI_MATERIAL_VERSION,
    BAZI_RULE_VERSION,
    bazi_version_summary_code,
)
from hbof.bazi.domain.settings import default_bazi_settings, resolve_bazi_settings

SEMVER = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-((?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*)(?:\.(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*))*))?"
    r"(?:\+([0-9a-zA-Z-]+(?:\.[0-9a-zA-Z-]+)*))?$"
)
LOWER_HEX_64: Final = re.compile(r"[0-9a-f]{64}")

FIXED_SETTINGS: Final = ("fuyin_scope", "xiaoyun")

DEFAULT_JSON: Final = (
    '{"bazi_rule_version":"1.0.0","settings":{'
    '"earth_growth":"fire_earth",'
    '"fuyin_scope":"natal_included",'
    '"hidden_stem_order":"software",'
    '"qiyun_conversion":"minute",'
    '"qiyun_display":"exact_with_virtual_age",'
    '"sanhe_shensha_basis":"year_and_day",'
    '"shensha_self_seat":"exclude_with_flag",'
    '"shensha_set":"core",'
    '"tiande_zhongyue":"swap_branch",'
    '"tongzi_sha":"off",'
    '"wu_wei_combination":"earth",'
    '"xiaoyun":"not_shown",'
    '"xueren_method":"month_branch_common",'
    '"xuetang_method":"ziping",'
    '"yangren_method":"lu_next"}}'
)

# Each switchable setting changed to every other legal value, one at a time.
SINGLE_CHANGE_CASES: Final = [
    pytest.param(
        "earth_growth",
        "water_earth",
        (
            '{"bazi_rule_version":"1.0.0","settings":{'
            '"earth_growth":"water_earth",'
            '"fuyin_scope":"natal_included",'
            '"hidden_stem_order":"software",'
            '"qiyun_conversion":"minute",'
            '"qiyun_display":"exact_with_virtual_age",'
            '"sanhe_shensha_basis":"year_and_day",'
            '"shensha_self_seat":"exclude_with_flag",'
            '"shensha_set":"core",'
            '"tiande_zhongyue":"swap_branch",'
            '"tongzi_sha":"off",'
            '"wu_wei_combination":"earth",'
            '"xiaoyun":"not_shown",'
            '"xueren_method":"month_branch_common",'
            '"xuetang_method":"ziping",'
            '"yangren_method":"lu_next"}}'
        ),
        id="earth_growth=water_earth",
    ),
    pytest.param(
        "hidden_stem_order",
        "book",
        (
            '{"bazi_rule_version":"1.0.0","settings":{'
            '"earth_growth":"fire_earth",'
            '"fuyin_scope":"natal_included",'
            '"hidden_stem_order":"book",'
            '"qiyun_conversion":"minute",'
            '"qiyun_display":"exact_with_virtual_age",'
            '"sanhe_shensha_basis":"year_and_day",'
            '"shensha_self_seat":"exclude_with_flag",'
            '"shensha_set":"core",'
            '"tiande_zhongyue":"swap_branch",'
            '"tongzi_sha":"off",'
            '"wu_wei_combination":"earth",'
            '"xiaoyun":"not_shown",'
            '"xueren_method":"month_branch_common",'
            '"xuetang_method":"ziping",'
            '"yangren_method":"lu_next"}}'
        ),
        id="hidden_stem_order=book",
    ),
    pytest.param(
        "qiyun_conversion",
        "shichen",
        (
            '{"bazi_rule_version":"1.0.0","settings":{'
            '"earth_growth":"fire_earth",'
            '"fuyin_scope":"natal_included",'
            '"hidden_stem_order":"software",'
            '"qiyun_conversion":"shichen",'
            '"qiyun_display":"exact_with_virtual_age",'
            '"sanhe_shensha_basis":"year_and_day",'
            '"shensha_self_seat":"exclude_with_flag",'
            '"shensha_set":"core",'
            '"tiande_zhongyue":"swap_branch",'
            '"tongzi_sha":"off",'
            '"wu_wei_combination":"earth",'
            '"xiaoyun":"not_shown",'
            '"xueren_method":"month_branch_common",'
            '"xuetang_method":"ziping",'
            '"yangren_method":"lu_next"}}'
        ),
        id="qiyun_conversion=shichen",
    ),
    pytest.param(
        "qiyun_display",
        "with_whole_year_shorthand",
        (
            '{"bazi_rule_version":"1.0.0","settings":{'
            '"earth_growth":"fire_earth",'
            '"fuyin_scope":"natal_included",'
            '"hidden_stem_order":"software",'
            '"qiyun_conversion":"minute",'
            '"qiyun_display":"with_whole_year_shorthand",'
            '"sanhe_shensha_basis":"year_and_day",'
            '"shensha_self_seat":"exclude_with_flag",'
            '"shensha_set":"core",'
            '"tiande_zhongyue":"swap_branch",'
            '"tongzi_sha":"off",'
            '"wu_wei_combination":"earth",'
            '"xiaoyun":"not_shown",'
            '"xueren_method":"month_branch_common",'
            '"xuetang_method":"ziping",'
            '"yangren_method":"lu_next"}}'
        ),
        id="qiyun_display=with_whole_year_shorthand",
    ),
    pytest.param(
        "sanhe_shensha_basis",
        "year_only",
        (
            '{"bazi_rule_version":"1.0.0","settings":{'
            '"earth_growth":"fire_earth",'
            '"fuyin_scope":"natal_included",'
            '"hidden_stem_order":"software",'
            '"qiyun_conversion":"minute",'
            '"qiyun_display":"exact_with_virtual_age",'
            '"sanhe_shensha_basis":"year_only",'
            '"shensha_self_seat":"exclude_with_flag",'
            '"shensha_set":"core",'
            '"tiande_zhongyue":"swap_branch",'
            '"tongzi_sha":"off",'
            '"wu_wei_combination":"earth",'
            '"xiaoyun":"not_shown",'
            '"xueren_method":"month_branch_common",'
            '"xuetang_method":"ziping",'
            '"yangren_method":"lu_next"}}'
        ),
        id="sanhe_shensha_basis=year_only",
    ),
    pytest.param(
        "sanhe_shensha_basis",
        "day_only",
        (
            '{"bazi_rule_version":"1.0.0","settings":{'
            '"earth_growth":"fire_earth",'
            '"fuyin_scope":"natal_included",'
            '"hidden_stem_order":"software",'
            '"qiyun_conversion":"minute",'
            '"qiyun_display":"exact_with_virtual_age",'
            '"sanhe_shensha_basis":"day_only",'
            '"shensha_self_seat":"exclude_with_flag",'
            '"shensha_set":"core",'
            '"tiande_zhongyue":"swap_branch",'
            '"tongzi_sha":"off",'
            '"wu_wei_combination":"earth",'
            '"xiaoyun":"not_shown",'
            '"xueren_method":"month_branch_common",'
            '"xuetang_method":"ziping",'
            '"yangren_method":"lu_next"}}'
        ),
        id="sanhe_shensha_basis=day_only",
    ),
    pytest.param(
        "shensha_self_seat",
        "include",
        (
            '{"bazi_rule_version":"1.0.0","settings":{'
            '"earth_growth":"fire_earth",'
            '"fuyin_scope":"natal_included",'
            '"hidden_stem_order":"software",'
            '"qiyun_conversion":"minute",'
            '"qiyun_display":"exact_with_virtual_age",'
            '"sanhe_shensha_basis":"year_and_day",'
            '"shensha_self_seat":"include",'
            '"shensha_set":"core",'
            '"tiande_zhongyue":"swap_branch",'
            '"tongzi_sha":"off",'
            '"wu_wei_combination":"earth",'
            '"xiaoyun":"not_shown",'
            '"xueren_method":"month_branch_common",'
            '"xuetang_method":"ziping",'
            '"yangren_method":"lu_next"}}'
        ),
        id="shensha_self_seat=include",
    ),
    pytest.param(
        "shensha_set",
        "extended",
        (
            '{"bazi_rule_version":"1.0.0","settings":{'
            '"earth_growth":"fire_earth",'
            '"fuyin_scope":"natal_included",'
            '"hidden_stem_order":"software",'
            '"qiyun_conversion":"minute",'
            '"qiyun_display":"exact_with_virtual_age",'
            '"sanhe_shensha_basis":"year_and_day",'
            '"shensha_self_seat":"exclude_with_flag",'
            '"shensha_set":"extended",'
            '"tiande_zhongyue":"swap_branch",'
            '"tongzi_sha":"off",'
            '"wu_wei_combination":"earth",'
            '"xiaoyun":"not_shown",'
            '"xueren_method":"month_branch_common",'
            '"xuetang_method":"ziping",'
            '"yangren_method":"lu_next"}}'
        ),
        id="shensha_set=extended",
    ),
    pytest.param(
        "tiande_zhongyue",
        "not_taken",
        (
            '{"bazi_rule_version":"1.0.0","settings":{'
            '"earth_growth":"fire_earth",'
            '"fuyin_scope":"natal_included",'
            '"hidden_stem_order":"software",'
            '"qiyun_conversion":"minute",'
            '"qiyun_display":"exact_with_virtual_age",'
            '"sanhe_shensha_basis":"year_and_day",'
            '"shensha_self_seat":"exclude_with_flag",'
            '"shensha_set":"core",'
            '"tiande_zhongyue":"not_taken",'
            '"tongzi_sha":"off",'
            '"wu_wei_combination":"earth",'
            '"xiaoyun":"not_shown",'
            '"xueren_method":"month_branch_common",'
            '"xuetang_method":"ziping",'
            '"yangren_method":"lu_next"}}'
        ),
        id="tiande_zhongyue=not_taken",
    ),
    pytest.param(
        "tongzi_sha",
        "on",
        (
            '{"bazi_rule_version":"1.0.0","settings":{'
            '"earth_growth":"fire_earth",'
            '"fuyin_scope":"natal_included",'
            '"hidden_stem_order":"software",'
            '"qiyun_conversion":"minute",'
            '"qiyun_display":"exact_with_virtual_age",'
            '"sanhe_shensha_basis":"year_and_day",'
            '"shensha_self_seat":"exclude_with_flag",'
            '"shensha_set":"core",'
            '"tiande_zhongyue":"swap_branch",'
            '"tongzi_sha":"on",'
            '"wu_wei_combination":"earth",'
            '"xiaoyun":"not_shown",'
            '"xueren_method":"month_branch_common",'
            '"xuetang_method":"ziping",'
            '"yangren_method":"lu_next"}}'
        ),
        id="tongzi_sha=on",
    ),
    pytest.param(
        "wu_wei_combination",
        "fire",
        (
            '{"bazi_rule_version":"1.0.0","settings":{'
            '"earth_growth":"fire_earth",'
            '"fuyin_scope":"natal_included",'
            '"hidden_stem_order":"software",'
            '"qiyun_conversion":"minute",'
            '"qiyun_display":"exact_with_virtual_age",'
            '"sanhe_shensha_basis":"year_and_day",'
            '"shensha_self_seat":"exclude_with_flag",'
            '"shensha_set":"core",'
            '"tiande_zhongyue":"swap_branch",'
            '"tongzi_sha":"off",'
            '"wu_wei_combination":"fire",'
            '"xiaoyun":"not_shown",'
            '"xueren_method":"month_branch_common",'
            '"xuetang_method":"ziping",'
            '"yangren_method":"lu_next"}}'
        ),
        id="wu_wei_combination=fire",
    ),
    pytest.param(
        "xueren_method",
        "year_branch_xingxue",
        (
            '{"bazi_rule_version":"1.0.0","settings":{'
            '"earth_growth":"fire_earth",'
            '"fuyin_scope":"natal_included",'
            '"hidden_stem_order":"software",'
            '"qiyun_conversion":"minute",'
            '"qiyun_display":"exact_with_virtual_age",'
            '"sanhe_shensha_basis":"year_and_day",'
            '"shensha_self_seat":"exclude_with_flag",'
            '"shensha_set":"core",'
            '"tiande_zhongyue":"swap_branch",'
            '"tongzi_sha":"off",'
            '"wu_wei_combination":"earth",'
            '"xiaoyun":"not_shown",'
            '"xueren_method":"year_branch_xingxue",'
            '"xuetang_method":"ziping",'
            '"yangren_method":"lu_next"}}'
        ),
        id="xueren_method=year_branch_xingxue",
    ),
    pytest.param(
        "xuetang_method",
        "whole_pillar",
        (
            '{"bazi_rule_version":"1.0.0","settings":{'
            '"earth_growth":"fire_earth",'
            '"fuyin_scope":"natal_included",'
            '"hidden_stem_order":"software",'
            '"qiyun_conversion":"minute",'
            '"qiyun_display":"exact_with_virtual_age",'
            '"sanhe_shensha_basis":"year_and_day",'
            '"shensha_self_seat":"exclude_with_flag",'
            '"shensha_set":"core",'
            '"tiande_zhongyue":"swap_branch",'
            '"tongzi_sha":"off",'
            '"wu_wei_combination":"earth",'
            '"xiaoyun":"not_shown",'
            '"xueren_method":"month_branch_common",'
            '"xuetang_method":"whole_pillar",'
            '"yangren_method":"lu_next"}}'
        ),
        id="xuetang_method=whole_pillar",
    ),
    pytest.param(
        "xuetang_method",
        "nayin",
        (
            '{"bazi_rule_version":"1.0.0","settings":{'
            '"earth_growth":"fire_earth",'
            '"fuyin_scope":"natal_included",'
            '"hidden_stem_order":"software",'
            '"qiyun_conversion":"minute",'
            '"qiyun_display":"exact_with_virtual_age",'
            '"sanhe_shensha_basis":"year_and_day",'
            '"shensha_self_seat":"exclude_with_flag",'
            '"shensha_set":"core",'
            '"tiande_zhongyue":"swap_branch",'
            '"tongzi_sha":"off",'
            '"wu_wei_combination":"earth",'
            '"xiaoyun":"not_shown",'
            '"xueren_method":"month_branch_common",'
            '"xuetang_method":"nayin",'
            '"yangren_method":"lu_next"}}'
        ),
        id="xuetang_method=nayin",
    ),
    pytest.param(
        "yangren_method",
        "diwang",
        (
            '{"bazi_rule_version":"1.0.0","settings":{'
            '"earth_growth":"fire_earth",'
            '"fuyin_scope":"natal_included",'
            '"hidden_stem_order":"software",'
            '"qiyun_conversion":"minute",'
            '"qiyun_display":"exact_with_virtual_age",'
            '"sanhe_shensha_basis":"year_and_day",'
            '"shensha_self_seat":"exclude_with_flag",'
            '"shensha_set":"core",'
            '"tiande_zhongyue":"swap_branch",'
            '"tongzi_sha":"off",'
            '"wu_wei_combination":"earth",'
            '"xiaoyun":"not_shown",'
            '"xueren_method":"month_branch_common",'
            '"xuetang_method":"ziping",'
            '"yangren_method":"diwang"}}'
        ),
        id="yangren_method=diwang",
    ),
    pytest.param(
        "yangren_method",
        "yang_stem_only",
        (
            '{"bazi_rule_version":"1.0.0","settings":{'
            '"earth_growth":"fire_earth",'
            '"fuyin_scope":"natal_included",'
            '"hidden_stem_order":"software",'
            '"qiyun_conversion":"minute",'
            '"qiyun_display":"exact_with_virtual_age",'
            '"sanhe_shensha_basis":"year_and_day",'
            '"shensha_self_seat":"exclude_with_flag",'
            '"shensha_set":"core",'
            '"tiande_zhongyue":"swap_branch",'
            '"tongzi_sha":"off",'
            '"wu_wei_combination":"earth",'
            '"xiaoyun":"not_shown",'
            '"xueren_method":"month_branch_common",'
            '"xuetang_method":"ziping",'
            '"yangren_method":"yang_stem_only"}}'
        ),
        id="yangren_method=yang_stem_only",
    ),
]

# Default JSON without the fixed settings: the summary must not equal these digests.
WITHOUT_XIAOYUN_JSON: Final = (
    '{"bazi_rule_version":"1.0.0","settings":{'
    '"earth_growth":"fire_earth",'
    '"fuyin_scope":"natal_included",'
    '"hidden_stem_order":"software",'
    '"qiyun_conversion":"minute",'
    '"qiyun_display":"exact_with_virtual_age",'
    '"sanhe_shensha_basis":"year_and_day",'
    '"shensha_self_seat":"exclude_with_flag",'
    '"shensha_set":"core",'
    '"tiande_zhongyue":"swap_branch",'
    '"tongzi_sha":"off",'
    '"wu_wei_combination":"earth",'
    '"xueren_method":"month_branch_common",'
    '"xuetang_method":"ziping",'
    '"yangren_method":"lu_next"}}'
)
WITHOUT_FUYIN_SCOPE_JSON: Final = (
    '{"bazi_rule_version":"1.0.0","settings":{'
    '"earth_growth":"fire_earth",'
    '"hidden_stem_order":"software",'
    '"qiyun_conversion":"minute",'
    '"qiyun_display":"exact_with_virtual_age",'
    '"sanhe_shensha_basis":"year_and_day",'
    '"shensha_self_seat":"exclude_with_flag",'
    '"shensha_set":"core",'
    '"tiande_zhongyue":"swap_branch",'
    '"tongzi_sha":"off",'
    '"wu_wei_combination":"earth",'
    '"xiaoyun":"not_shown",'
    '"xueren_method":"month_branch_common",'
    '"xuetang_method":"ziping",'
    '"yangren_method":"lu_next"}}'
)
WITHOUT_FIXED_JSON: Final = (
    '{"bazi_rule_version":"1.0.0","settings":{'
    '"earth_growth":"fire_earth",'
    '"hidden_stem_order":"software",'
    '"qiyun_conversion":"minute",'
    '"qiyun_display":"exact_with_virtual_age",'
    '"sanhe_shensha_basis":"year_and_day",'
    '"shensha_self_seat":"exclude_with_flag",'
    '"shensha_set":"core",'
    '"tiande_zhongyue":"swap_branch",'
    '"tongzi_sha":"off",'
    '"wu_wei_combination":"earth",'
    '"xueren_method":"month_branch_common",'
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
    '{"bazi_rule_version":"1.0.0","settings":{'
    '"earth_growth":"water_earth",'
    '"fuyin_scope":"natal_included",'
    '"hidden_stem_order":"software",'
    '"qiyun_conversion":"minute",'
    '"qiyun_display":"exact_with_virtual_age",'
    '"sanhe_shensha_basis":"year_and_day",'
    '"shensha_self_seat":"exclude_with_flag",'
    '"shensha_set":"core",'
    '"tiande_zhongyue":"swap_branch",'
    '"tongzi_sha":"on",'
    '"wu_wei_combination":"earth",'
    '"xiaoyun":"not_shown",'
    '"xueren_method":"month_branch_common",'
    '"xuetang_method":"ziping",'
    '"yangren_method":"diwang"}}'
)
# Same content as DEFAULT_JSON but with settings keys NOT sorted (declaration order).
UNSORTED_DEFAULT_JSON: Final = (
    '{"bazi_rule_version":"1.0.0","settings":{'
    '"earth_growth":"fire_earth",'
    '"yangren_method":"lu_next",'
    '"hidden_stem_order":"software",'
    '"shensha_self_seat":"exclude_with_flag",'
    '"sanhe_shensha_basis":"year_and_day",'
    '"wu_wei_combination":"earth",'
    '"qiyun_conversion":"minute",'
    '"qiyun_display":"exact_with_virtual_age",'
    '"shensha_set":"core",'
    '"xuetang_method":"ziping",'
    '"tongzi_sha":"off",'
    '"xueren_method":"month_branch_common",'
    '"tiande_zhongyue":"swap_branch",'
    '"xiaoyun":"not_shown",'
    '"fuyin_scope":"natal_included"}}'
)
# Default JSON with spaced separators / trailing newline (non-canonical forms).
SPACED_DEFAULT_JSON: Final = DEFAULT_JSON.replace(",", ", ").replace(":", ": ")

OTHER_RULE_VERSION: Final = "1.0.1"
OTHER_RULE_VERSION_JSON: Final = (
    '{"bazi_rule_version":"1.0.1","settings":{'
    '"earth_growth":"fire_earth",'
    '"fuyin_scope":"natal_included",'
    '"hidden_stem_order":"software",'
    '"qiyun_conversion":"minute",'
    '"qiyun_display":"exact_with_virtual_age",'
    '"sanhe_shensha_basis":"year_and_day",'
    '"shensha_self_seat":"exclude_with_flag",'
    '"shensha_set":"core",'
    '"tiande_zhongyue":"swap_branch",'
    '"tongzi_sha":"off",'
    '"wu_wei_combination":"earth",'
    '"xiaoyun":"not_shown",'
    '"xueren_method":"month_branch_common",'
    '"xuetang_method":"ziping",'
    '"yangren_method":"lu_next"}}'
)
# Synthetic non-ASCII rule version, used only to pin "UTF-8, non-ASCII unescaped".
NON_ASCII_RULE_VERSION: Final = "1.0.0-測試"
NON_ASCII_JSON: Final = (
    '{"bazi_rule_version":"1.0.0-測試","settings":{'
    '"earth_growth":"fire_earth",'
    '"fuyin_scope":"natal_included",'
    '"hidden_stem_order":"software",'
    '"qiyun_conversion":"minute",'
    '"qiyun_display":"exact_with_virtual_age",'
    '"sanhe_shensha_basis":"year_and_day",'
    '"shensha_self_seat":"exclude_with_flag",'
    '"shensha_set":"core",'
    '"tiande_zhongyue":"swap_branch",'
    '"tongzi_sha":"off",'
    '"wu_wei_combination":"earth",'
    '"xiaoyun":"not_shown",'
    '"xueren_method":"month_branch_common",'
    '"xuetang_method":"ziping",'
    '"yangren_method":"lu_next"}}'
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


def test_bazi_rule_version_is_1_0_0_semver() -> None:
    assert BAZI_RULE_VERSION == "1.0.0"
    assert SEMVER.fullmatch(BAZI_RULE_VERSION)


def test_bazi_material_version_is_2_4_6() -> None:
    assert BAZI_MATERIAL_VERSION == "2.4.6"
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
    assert summary != sha256_hex(WITHOUT_FIXED_JSON)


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
        bazi_version_summary_code(with_setting("shensha_set", "extended")),
    ]
    for summary in samples:
        assert LOWER_HEX_64.fullmatch(summary), summary
