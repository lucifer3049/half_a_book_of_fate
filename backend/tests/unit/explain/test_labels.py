"""T011: the Chinese names sent to the provider equal the ones on the page."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Final

import pytest

from hbof.bazi import (
    CongLabel,
    EventType,
    GejuName,
    GrowthStage,
    HuaqiLabel,
    NayinCode,
    QiPosition,
    RelationType,
    ShenshaCode,
    TenGod,
    UndeterminedReason,
)
from hbof.explain.domain import labels

CODES_TS_PATH: Final = (
    Path(__file__).resolve().parents[4] / "frontend" / "src" / "labels" / "codes.ts"
)
CODES_TS: Final = CODES_TS_PATH.read_text(encoding="utf-8")
STRING: Final = r"'([^'\n]*)'"


def _constants() -> dict[str, str]:
    """`const NAME = 'text';`, for example the unbreakable 「第 10 步大運」."""
    return {
        name: re.sub(r"\\u([0-9a-fA-F]{4})", lambda code: chr(int(code[1], 16)), text)
        for name, text in re.findall(rf"^const (\w+) = {STRING};", CODES_TS, re.M)
    }


def _table(name: str) -> dict[str, str]:
    """One `Record` of codes.ts with its spreads, references and templates resolved."""
    match = re.search(
        rf"^export const {name}\b[^=]*=\s*\{{(.*?)\}};", CODES_TS, re.M | re.S
    )
    assert match, name
    table: dict[str, str] = {}
    entry = re.compile(rf"\.\.\.(\w+)|(\w+):\s*(?:{STRING}|`([^`]*)`|(\w+)\.(\w+))")
    for spread, key, text, template, other, member in entry.findall(match[1]):
        if spread:
            table |= _table(spread)
        elif other:
            table[key] = _table(other)[member]
        elif template:
            table[key] = re.sub(r"\$\{(\w+)\}", lambda m: _constants()[m[1]], template)
        else:
            table[key] = text
    return table


def _list(name: str) -> tuple[str, ...]:
    match = re.search(rf"^export const {name} = \[(.*?)\]", CODES_TS, re.M | re.S)
    assert match, name
    return tuple(re.findall(STRING, match[1]))


@pytest.mark.parametrize(
    ("table", "name"),
    [
        (labels.PILLARS, "PILLAR_POSITION_LABELS"),
        (labels.YIN_YANG, "YIN_YANG_LABELS"),
        (labels.TEN_GODS, "TEN_GOD_LABELS"),
        (labels.QI_POSITIONS, "QI_POSITION_LABELS"),
        (labels.GROWTH_STAGES, "GROWTH_STAGE_LABELS"),
        (labels.NAYIN, "NAYIN_LABELS"),
        (labels.RELATIONS, "RELATION_TYPE_LABELS"),
        (labels.FUYIN, "FUYIN_TYPE_LABELS"),
        (labels.EVENTS, "EVENT_TYPE_LABELS"),
        (labels.SHENSHA, "SHENSHA_LABELS"),
        (labels.GEJU, "GEJU_NAME_LABELS"),
        (labels.CONG_TYPES, "CONG_TYPE_LABELS"),
        (labels.CONG_LABELS, "CONG_LABEL_LABELS"),
        (labels.HUAQI_LABELS, "HUAQI_LABEL_LABELS"),
        (labels.SEGMENT_CONDITIONS, "SEGMENT_CONDITION_LABELS"),
        (labels.UNDETERMINED_REASONS, "UNDETERMINED_REASON_LABELS"),
    ],
)
def test_same_names_as_the_frontend(table: Mapping[str, str], name: str) -> None:
    assert dict(table) == _table(name)


def test_same_stem_branch_element_and_zodiac_names() -> None:
    assert labels.STEMS == _list("STEM_NAMES")
    assert labels.BRANCHES == _list("BRANCH_NAMES")
    assert labels.ELEMENTS == _list("ELEMENT_NAMES")
    assert labels.ZODIAC == _list("ZODIAC_NAMES")


@pytest.mark.parametrize(
    ("enum", "table"),
    [
        (TenGod, labels.TEN_GODS),
        (QiPosition, labels.QI_POSITIONS),
        (GrowthStage, labels.GROWTH_STAGES),
        (NayinCode, labels.NAYIN),
        (RelationType, labels.RELATIONS),
        (EventType, labels.EVENTS),
        (ShenshaCode, labels.SHENSHA),
        (GejuName, labels.GEJU),
        (CongLabel, labels.CONG_LABELS),
        (HuaqiLabel, labels.HUAQI_LABELS),
        (UndeterminedReason, labels.UNDETERMINED_REASONS),
    ],
)
def test_every_code_of_002_has_a_name(enum: type, table: Mapping[str, str]) -> None:
    assert set(enum) == set(table)


def test_zaisha_has_its_one_name() -> None:
    """002 FR-093 (round 24): 「災煞」 only; the material lists no other name."""
    assert labels.SHENSHA.get("zaisha") == "災煞"


def test_no_code_means_two_things() -> None:
    tables = [
        labels.GENERAL_TERMS,
        labels.CATEGORY_TERMS,
        labels.TEN_GODS,
        labels.GROWTH_STAGES,
        labels.NAYIN,
        labels.RELATIONS | labels.FUYIN | labels.EVENTS,
        labels.SHENSHA,
        labels.GEJU,
        labels.CONG_TYPES,
    ]
    codes = [code for table in tables for code in table]
    assert len(set(codes)) == len(codes) == len(labels.TERMS)


def test_the_fixture_of_the_page_holds_every_term() -> None:
    path = CODES_TS_PATH.parents[2] / "tests" / "fixtures" / "explain" / "facts.json"
    assert json.loads(path.read_text("utf-8"))["terms"] == labels.TERMS
