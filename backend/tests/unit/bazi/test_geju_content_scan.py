"""T093：墓庫排除標記與價值欄位的內容掃描。

依據：spec FR-027（成局轉化根為素材備考，不實作）、FR-045、SC-013；research R-11
（程式中不得出現成局轉化根分支；以內容掃描驗證「墓庫排除標記出現 0 次」）；
data-model §1.10 末段（本模型沒有任何墓庫排除欄位）、§0.4（禁止欄位）。

掃描範圍：
1. `backend/src/hbof/bazi/` 全部 Python 原始碼中的程式識別字與字串常值（AST，不含註解與
   docstring；註解可說明「不實作」，但不得有對應分支或代碼）。
2. §19.1 六例、§18.1、表 B1–B3、R1–R10 的從格與化氣判定序列化輸出（欄位名與字串值）。
3. 格局結果模型樹（GejuResult 以下各型別）的欄位名：不得有成敗、清濁、日主強弱
   等價值欄位。
"""

import ast
import dataclasses
import re
from collections.abc import Mapping
from decimal import Decimal
from enum import Enum
from pathlib import Path

import pytest

from hbof.bazi.domain import models
from hbof.bazi.domain.codes import GejuName
from hbof.bazi.domain.cong_huaqi import cong_evaluations, huaqi_evaluations
from hbof.bazi.domain.models import (
    CongEvaluation,
    GejuResult,
    HuaqiEvaluation,
    Pillars,
    RegularAlternative,
)
from hbof.bazi.domain.pillars import build_pillars
from hbof.bazi.domain.settings import DEFAULT_BAZI_SETTINGS
from hbof.calendar import GanZhi

BAZI_SOURCE = Path(__file__).resolve().parents[3] / "src" / "hbof" / "bazi"

# 成局轉化根／墓庫排除的識別字與代碼（中英）：
# 轉化根本身，或「墓庫」與「排除、扣除」的組合。
_TOMB = r"(tomb|vault|treasury|muku|mu_ku|kuzhi)"
_DROP = r"(exclu|deduct|remov|strip|drop|skip)"
TOMB_MARKER = re.compile(
    rf"(成局轉化|轉化根|墓庫排除|排除墓庫|扣除墓庫|墓庫扣除|{_TOMB}\w*{_DROP}|{_DROP}\w*{_TOMB}|"
    r"converted_root|transformed_root|root_conversion|ju_convert|ju_transform)",
    re.IGNORECASE,
)
# 格局成敗、清濁、日主強弱、用神喜忌等價值欄位名（FR-045、FR-046）。
VALUE_FIELD = re.compile(
    r"(success|failure|chengbai|cheng_bai|qingzhuo|clarity|purity|turbid|"
    r"strength|strong_weak|wangshuai|yongshen|xishen|jishen|favorable|"
    r"auspicious|score|completeness)",
    re.IGNORECASE,
)
# 從格與化氣判定另不得有信心欄位（FR-027「不得標示……信心」）。
COMPLETION_ONLY = re.compile(r"confidence", re.IGNORECASE)

CASES = (
    "庚午 辛巳 庚辰 辛巳",
    "庚戌 甲申 甲戌 乙丑",
    "丙午 庚寅 壬午 壬寅",
    "壬寅 丁未 己卯 乙亥",
    "丁卯 丙午 庚午 己卯",
    "癸酉 辛酉 乙丑 辛巳",
    "戊寅 乙卯 丁未 壬寅",
    "丁卯 壬寅 戊申 乙卯",
    "丁卯 壬寅 己卯 乙亥",
    "乙丑 庚辰 丁酉 辛丑",
    "庚辰 乙酉 丙子 丙申",
    "乙丑 庚辰 乙酉 辛巳",
    "丁丑 甲辰 丙申 己丑",
    "己亥 甲戌 丙戌 丙申",
    "癸卯 戊午 庚午 丙子",
    "甲子 壬申 戊辰 壬子",
    "癸卯 甲寅 庚辰 丙子",
)
ALT = RegularAlternative((GejuName.QISHA_GE,), False)

_STEMS = "甲乙丙丁戊己庚辛壬癸"
_BRANCHES = "子丑寅卯辰巳午未申酉戌亥"


def chart(text: str) -> Pillars:
    ganzhi = []
    for token in text.split():
        stem, branch = _STEMS.index(token[0]), _BRANCHES.index(token[1])
        ganzhi.append(GanZhi(stem, branch, (6 * stem - 5 * branch) % 60))
    year, month, day, hour = ganzhi
    return build_pillars(
        year=year, month=month, day=day, hour=hour, settings=DEFAULT_BAZI_SETTINGS
    )


def _docstring_nodes(tree: ast.AST) -> set[int]:
    ids: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(
            node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef
        ):
            body = node.body
            if body and isinstance(body[0], ast.Expr):
                ids.add(id(body[0].value))
    return ids


def code_tokens(source: str) -> list[str]:
    """Identifiers and non-docstring string literals of a module."""
    tree = ast.parse(source)
    docstrings = _docstring_nodes(tree)
    tokens: list[str] = []
    for node in ast.walk(tree):
        match node:
            case ast.Name(id=name) | ast.arg(arg=name) | ast.alias(name=name):
                tokens.append(name)
            case ast.Attribute(attr=name) | ast.keyword(arg=str() as name):
                tokens.append(name)
            case ast.FunctionDef(name=name) | ast.ClassDef(name=name):
                tokens.append(name)
            case ast.Constant(value=str() as text) if id(node) not in docstrings:
                tokens.append(text)
            case _:
                pass
    return tokens


def serialized(value: object, names: list[str], values: list[str]) -> None:
    """Collect field / mapping key names and string values of a dataclass tree."""
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        for field in dataclasses.fields(value):
            names.append(field.name)
            serialized(getattr(value, field.name), names, values)
    elif isinstance(value, Enum):
        values.append(str(value.value))
    elif isinstance(value, str):
        values.append(value)
    elif isinstance(value, Mapping):
        for key, item in value.items():
            names.append(str(key))
            serialized(item, names, values)
    elif isinstance(value, tuple):
        for item in value:
            serialized(item, names, values)
    else:
        assert isinstance(value, int | Decimal | bool | type(None)), type(value)


def model_field_names(root: type) -> dict[str, list[str]]:
    """Field names of every dataclass reachable from `root` (via annotations)."""
    seen: dict[str, list[str]] = {}
    pending = [root.__name__]
    while pending:
        name = pending.pop()
        if name in seen:
            continue
        cls = getattr(models, name)
        fields = [f.name for f in dataclasses.fields(cls)]
        seen[name] = fields
        for field in dataclasses.fields(cls):
            for ref in re.findall(r"[A-Z][A-Za-z]+", str(field.type)):
                candidate = getattr(models, ref, None)
                if isinstance(candidate, type) and dataclasses.is_dataclass(candidate):
                    pending.append(ref)
    return seen


def test_source_has_no_tomb_exclusion_branch() -> None:
    files = sorted(BAZI_SOURCE.rglob("*.py"))
    assert any(path.name == "cong_huaqi.py" for path in files)
    hits = [
        (path.relative_to(BAZI_SOURCE).as_posix(), token)
        for path in files
        for token in code_tokens(path.read_text(encoding="utf-8"))
        if TOMB_MARKER.search(token)
    ]
    assert hits == []


@pytest.mark.parametrize("text", CASES)
def test_serialized_outputs_have_no_tomb_marker_or_value_fields(text: str) -> None:
    pillars = chart(text)
    output = (cong_evaluations(pillars, ALT), huaqi_evaluations(pillars, ALT))
    assert output[0]  # 日主可判定時每盤至少一筆從格判定
    names: list[str] = []
    values: list[str] = []
    serialized(output, names, values)
    assert [t for t in names + values if TOMB_MARKER.search(t)] == []
    assert [n for n in names if VALUE_FIELD.search(n)] == []
    assert [n for n in names if COMPLETION_ONLY.search(n)] == []


def test_geju_models_have_no_value_fields() -> None:
    fields = model_field_names(GejuResult)
    assert {"CongEvaluation", "HuaqiEvaluation", "YinbiCombinationValidation"} <= set(
        fields
    )
    hits = [
        (model, name)
        for model, names in fields.items()
        for name in names
        if VALUE_FIELD.search(name) or TOMB_MARKER.search(name)
    ]
    assert hits == []
    for root in (CongEvaluation, HuaqiEvaluation):
        subtree = model_field_names(root)
        assert [
            (model, name)
            for model, names in subtree.items()
            for name in names
            if COMPLETION_ONLY.search(name)
        ] == []
