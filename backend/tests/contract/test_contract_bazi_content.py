"""T167: BaZi results carry codes, numbers, dates and times only (SC-010).

FR-036, FR-045–FR-048; SC-010; research R-11; data-model §0.4, §2.27.

**Response scan** — a full, two partial, a candidate and an extended-Shensha chart, one
with both palace results and one with both true-solar-time shichen, from the real
endpoint. Every string value must be a member of a closed vocabulary: an enum
or `const` value of the published contract, a rule code of data-model §2.27, a field
name or JSON Pointer, a date, a time or an offset; the few version strings are pinned to
their exact paths. Free text in any language therefore fails, not only known bad words.
Key names (response and contract result schemas) must not name a verdict: strength,
fortune, favourable elements, predictions or accuracy.

**Source scan** — `src/hbof/bazi/**` (AST: identifiers and string literals, docstrings
excluded): no strength computation, switch or environment flag; imports limited to the
standard library, `hbof`, FastAPI and Pydantic, so no LLM SDK or network client; gender
is examined only by its validation and by the Dayun direction. Every scanner is first
checked against synthetic violations.
"""

from __future__ import annotations

import ast
import copy
import re
import sys
import tomllib
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Final

import pytest
from fastapi.testclient import TestClient

from hbof.calendar import CalendarService
from hbof.main import create_app
from hbof.shared.config import AppSettings, Environment
from tests.contract.conftest import load_bazi_contract
from tests.unit.bazi.test_geju_content_scan import code_tokens

CHART_PATH: Final = "/api/v1/bazi/chart"
BACKEND: Final = Path(__file__).resolve().parents[2]
BAZI_SOURCE: Final = BACKEND / "src" / "hbof" / "bazi"

# --- Requests (material or synthetic cases; nobody's birth data) ----------------------

_MATERIAL_CASE_1: Final[dict[str, Any]] = {  # material §19 case 1
    "calendar": "gregorian",
    "gregorian_date": {"year": 1990, "month": 5, "day": 15},
    "time": {"precision": "minute", "hour": 10, "minute": 30},
    "timezone": "Asia/Taipei",
}
REQUESTS: Final[dict[str, dict[str, Any]]] = {
    "full": _MATERIAL_CASE_1,
    "partial-hour-unknown": {
        **_MATERIAL_CASE_1,
        "gregorian_date": {"year": 1996, "month": 6, "day": 18},
        "time": {"precision": "unknown"},
    },
    "partial-day-undetermined": {
        **_MATERIAL_CASE_1,
        "gregorian_date": {"year": 1979, "month": 8, "day": 15},
        "time": {"precision": "unknown"},
        "calendar_settings": {"late_zi_day": "no_advance"},
    },
    "candidates": {
        **_MATERIAL_CASE_1,
        "gregorian_date": {"year": 2024, "month": 2, "day": 4},
        "time": {"precision": "unknown"},
    },
    "palace-candidates": {  # 穀雨 at 19:10Z, within the 戌 shichen of UTC+0
        **_MATERIAL_CASE_1,
        "gregorian_date": {"year": 1996, "month": 4, "day": 19},
        "time": {"precision": "shichen", "branch": 10},
        "timezone": "Africa/Abidjan",
    },
    "true-solar-comparison": {
        **_MATERIAL_CASE_1,
        "gregorian_date": {"year": 1988, "month": 4, "day": 26},
        "time": {"precision": "minute", "hour": 6, "minute": 58},
        "longitude": 120.68,
    },
    "growth-stage-shuai": {
        **_MATERIAL_CASE_1,
        "gregorian_date": {"year": 1988, "month": 4, "day": 25},
        "time": {"precision": "minute", "hour": 6, "minute": 30},
        "longitude": 120.68,
    },
    "extended": {
        **_MATERIAL_CASE_1,
        "longitude": 121.5,
        "calendar_settings": {"true_solar_time": "on"},
        "bazi_settings": {
            "shensha_set": "extended",
            "tongzi_sha": "on",
            "qiyun_display": "with_whole_year_shorthand",
        },
    },
    "core": {
        **_MATERIAL_CASE_1,
        "bazi_settings": {"shensha_set": "core"},
    },
    # T290: US2 #15 & #16 (甲子 癸酉 甲寅 庚午 / 辛未) cover the ten round 19 codes.
    "us2-15": {
        **_MATERIAL_CASE_1,
        "gregorian_date": {"year": 1984, "month": 9, "day": 17},
        "time": {"precision": "minute", "hour": 12, "minute": 30},
    },
    "us2-16": {
        **_MATERIAL_CASE_1,
        "gregorian_date": {"year": 1984, "month": 9, "day": 17},
        "time": {"precision": "minute", "hour": 14, "minute": 30},
    },
}
GENDERS: Final = ("male", "female")


@pytest.fixture(scope="module")
def results(calendar_service: CalendarService) -> dict[tuple[str, str], Any]:
    settings = AppSettings(
        env=Environment.DEVELOPMENT,
        rate_limit_per_minute=10_000,
        rate_limit_burst=10_000,
    )
    client = TestClient(create_app(settings, calendar_service=calendar_service))
    found: dict[tuple[str, str], Any] = {}
    for name, body in REQUESTS.items():
        for gender in GENDERS:
            response = client.post(CHART_PATH, json={**body, "gender": gender})
            assert response.status_code == 200, response.text
            found[name, gender] = response.json()
    return found


# --- Response scan --------------------------------------------------------------------

type Leaf = tuple[tuple[str, ...], str]


def walk_strings(node: Any, path: tuple[str, ...] = ()) -> Iterator[Leaf]:
    """Every string value with its key path (list items share the path of the list)."""
    if isinstance(node, dict):
        for key, value in node.items():
            yield from walk_strings(value, (*path, key))
    elif isinstance(node, list):
        for item in node:
            yield from walk_strings(item, path)
    elif isinstance(node, str):
        yield path, node


def walk_keys(node: Any, path: tuple[str, ...] = ()) -> Iterator[tuple[str, ...]]:
    if isinstance(node, dict):
        for key, value in node.items():
            yield (*path, key)
            yield from walk_keys(value, (*path, key))
    elif isinstance(node, list):
        for item in node:
            yield from walk_keys(item, path)


_DATE: Final = r"\d{4}-\d{2}-\d{2}"
_TIME: Final = r"\d{2}:\d{2}(:\d{2}(\.\d+)?)?"
_OFFSET: Final = r"[+-]\d{2}:\d{2}(:\d{2})?"
DATE_OR_TIME: Final = re.compile(
    rf"{_DATE}|{_DATE}T{_TIME}(Z|{_OFFSET})?|{_TIME}|{_OFFSET}"
)
# data-model §2.27 (all rule codes) with their enum-valued suffixes spelled out.
RULE_CODE: Final = re.compile(
    r"DAY_MASTER_FROM_DAY_STEM|DAY_MASTER_ROOTS_BY_ELEMENT|TEN_GOD_COUNT_W_V1|"
    r"FIVE_ELEMENT_DISTRIBUTION_V1|FUYIN_(NATAL|BRANCH)|YINBI_COMBINATION_VALIDATION|"
    r"GROWTH_STAGE_(FIRE|WATER)_EARTH|"
    r"HIDDEN_STEMS_(SOFTWARE|BOOK)_"
    r"(ZI|CHOU|YIN|MAO|CHEN|SI|WU|WEI|SHEN|YOU|XU|HAI)|"
    r"GEJU_(JIANLU|YUEREN|YUEJIE|ZAQI|MONTH_BENQI|TRANSPARENT_STEM)|"
    r"SEASONAL_STATES_MONTH_BRANCH|MONTH_COMMANDER_XU_LEWU|"
    r"QIYUN_(MINUTE|SHICHEN)|(?P<family>REL|EVENT|SHENSHA)_(?P<member>[A-Z_]+)"
)
SHENSHA_VARIANTS: Final = (
    "LU_NEXT",
    "DIWANG",
    "YANG_STEM_ONLY",
    "SWAP_BRANCH",
    "ZIPING",
    "WHOLE_PILLAR",
    "NAYIN",
    "MONTH_BRANCH_COMMON",
    "YEAR_BRANCH_XINGXUE",
)
# data-model §2.18, §2.20: gate notes that are not contract enums.
GATE_NOTES: Final = frozenset(
    {"YIN_STEM_TREND_THRESHOLD", "7_root_not_disturbed", "7_counterpart_root"}
)
# Version strings, each allowed only at its own path.
VERSION_VALUES: Final[dict[tuple[str, ...], str]] = {
    ("bazi_rule_version",): r"\d+\.\d+\.\d+",
    ("bazi_version_summary_code",): r"[0-9a-f]{64}",
    ("material_version",): r"\d+\.\d+\.\d+",
    ("calendar_rule_version",): r"\d+\.\d+\.\d+",
    ("version_summary_code",): r"\d+\.\d+\.\d+(\|[A-Z]+:[A-Z0-9_]+){5}",
    ("tzdb_version",): r"\d{4}[a-z]",
    ("ephemeris", "name"): r"DE440s",
    ("ephemeris", "sha256"): r"[0-9a-f]{64}",
    ("astronomy_engine",): r"skyfield \d+\.\d+",
    ("time_scale_policy",): r"UT1<1972\|UTC\|UTC_FROZEN_TAI-37",
    ("lunar_override_table_version",): r"\d{4}-\d{2}-\d{2}\.\d+",
}


def contract_codes(node: Any) -> Iterator[str]:
    """Every enum and `const` string of the contract."""
    if isinstance(node, dict):
        yield from (v for v in node.get("enum", ()) if isinstance(v, str))
        if isinstance(node.get("const"), str):
            yield node["const"]
        for value in node.values():
            yield from contract_codes(value)
    elif isinstance(node, list):
        for item in node:
            yield from contract_codes(item)


def contract_fields() -> frozenset[str]:
    schemas = load_bazi_contract()["components"]["schemas"]
    return frozenset(
        name for schema in schemas.values() for name in schema.get("properties", ())
    )


CODES: Final = frozenset(contract_codes(load_bazi_contract()))
FIELD_NAMES: Final = contract_fields()


def _is_rule_code(value: str) -> bool:
    match = RULE_CODE.fullmatch(value)
    if match is None:
        return False
    if match["family"] is None:
        return True
    member = match["member"]
    if match["family"] != "SHENSHA":
        return member in CODES
    bases = [member, *(member.removesuffix(f"_{v}") for v in SHENSHA_VARIANTS)]
    return any(base.lower() in CODES for base in bases)


def _is_field_reference(value: str) -> bool:
    """`/dayun/steps/0/stem_ten_god` or `moment.local_standard`."""
    segments = value[1:].split("/") if value.startswith("/") else value.split(".")
    return all(s in FIELD_NAMES or s in CODES or s.isdecimal() for s in segments)


def is_code_date_or_time(path: tuple[str, ...], value: str) -> bool:
    for suffix, pattern in VERSION_VALUES.items():
        if path[-len(suffix) :] == suffix:
            return re.fullmatch(pattern, value) is not None
    return (
        value in CODES
        or value in GATE_NOTES
        or DATE_OR_TIME.fullmatch(value) is not None
        or _is_rule_code(value)
        or _is_field_reference(value)
    )


#: Words that would name a verdict, in keys or code values (split on non-letters).
VERDICT_WORDS: Final = frozenset(
    """
    strength strong weak strongness wang shuai wangshuai wangruo vitality
    deling dedi deshi dezhu yongshen xishen jishen xiyong tiaohou favorable
    favourable unfavorable unfavourable beneficial harmful auspicious inauspicious
    lucky unlucky luck fortune misfortune jixiong omen good bad
    prediction predict forecast prophecy verdict advice interpretation narrative
    description summary text message title accuracy accurate probability likelihood
    hit_rate certainty confidence success failure clarity purity turbid level rating
    """.split()
)
# Contract fields that contain such a word but are evidence, not a verdict:
# a hidden stem's root kind (data-model §2.9; benqi or not), the Zaqi candidate tag
# (§2.17), the manifest's version summary (001), gate (b)'s seasonal evidence (§2.18)
# and the strong roots that condition (5a) checks (§2.19).
ALLOWED_KEYS: Final = frozenset(
    {
        ("roots", "strength"),
        ("zaqi_candidates", "confidence"),
        ("rule", "version_summary_code"),
        ("calendar_rule", "version_summary_code"),
        ("meta", "bazi_version_summary_code"),
        ("values", "is_wang"),
        ("yinbi_validations", "yinbi_stem_strong_roots"),
    }
)
ALLOWED_VERDICT_VALUES: Final = {
    ("roots", "strength"): {"strong", "weak"},
    ("zaqi_candidates", "confidence"): {"normal", "low"},
    # 旺, the state of the element of the month (data-model §2.34).
    ("seasonal_states", "states"): {"wang"},
}
#: `shuai` (衰) is also one of the twelve growth stages (data-model §1.3).
GROWTH_STAGE_VERDICT_WORD: Final = "shuai"


def verdict_words(name: str) -> set[str]:
    words = set(re.split(r"[^a-z]+", name.lower()))
    return words & VERDICT_WORDS


def _is_allowed_verdict_value(path: tuple[str, ...], value: str) -> bool:
    if path[-1] in ("growth_stage", "own_growth_stage"):
        return value == GROWTH_STAGE_VERDICT_WORD
    return value in ALLOWED_VERDICT_VALUES.get(path[-2:], ())


def key_violations(node: Any) -> set[tuple[str, ...]]:
    return {
        path[-2:]
        for path in walk_keys(node)
        if verdict_words(path[-1]) and path[-2:] not in ALLOWED_KEYS
    }


def value_violations(node: Any) -> list[Leaf]:
    return [
        (path, value)
        for path, value in walk_strings(node)
        if not is_code_date_or_time(path, value)
        or (verdict_words(value) and not _is_allowed_verdict_value(path, value))
    ]


@pytest.mark.parametrize(
    "node",
    [
        {"chart": {"note": "日主偏弱"}},
        {"chart": {"note": "A calm and steady year"}},
        {"chart": {"note": "lucky"}},
        {"chart": {"rule_code": "REL_GOOD_FORTUNE"}},
        {"chart": {"rule_code": "SHENSHA_BRINGS_MONEY"}},
        {"meta": {"material_version": "final"}},
        {"liunian": [{"year": 2030, "tag": "career_change"}]},
        {"pillars": {"level": "strong"}},
        {"day_master": {"element": "shuai"}},
        {"growth_stage_evidence": {"rule_code": "shuai"}},
        {"growth_stage": {"level": "shuai"}},
        {"pillars": {"day": {"growth_stage": "strong"}}},
        {"seasonal_states": {"states": ["strong"]}},
        {"seasonal_states": {"states": ["shuai"]}},
        {"seasonal_states": {"level": "wang"}},
        {"day_master": {"states": ["wang"]}},
        {"pillars": {"day": {"own_growth_stage": "wang"}}},
        {"pillars": {"day": {"own_growth_stage": "strong"}}},
        {"own_growth_stage": {"level": "shuai"}},
        {"rule_code": "SEASONAL_STATES"},
        {"rule_code": "SEASONAL_STATES_MONTH_BRANCH_STRONG"},
        {"rule_code": "MONTH_COMMANDER"},
        {"rule_code": "MONTH_COMMANDER_SANMING"},
    ],
)
def test_value_scanner_flags_text_and_labels(node: dict[str, Any]) -> None:
    assert value_violations(node)


@pytest.mark.parametrize(
    "node",
    [
        {"chart": {"day_master_strength": 1}},
        {"day_master": {"strength": 0.4}},
        {"liunian": [{"is_auspicious": True}]},
        {"chart": {"yongshen": [0]}},
        {"meta": {"accuracy": 0.8}},
        {"chart": {"hit_rate": 0.8, "luck": 3}},
        {"dayun": {"prediction": None}},
        {"month_order": {"confidence": "low"}},
    ],
)
def test_key_scanner_flags_verdict_fields(node: dict[str, Any]) -> None:
    assert key_violations(node)


def test_scanned_results_are_the_intended_kinds(
    results: dict[tuple[str, str], Any],
) -> None:
    kinds = {
        name: (body["result_kind"], (body["chart"] or {}).get("partial_basis"))
        for (name, gender), body in results.items()
        if gender == "male"
    }
    assert kinds == {
        "full": ("chart", []),
        "partial-hour-unknown": ("chart", ["WITHOUT_HOUR_PILLAR"]),
        "partial-day-undetermined": (
            "chart",
            ["WITHOUT_HOUR_PILLAR", "WITHOUT_DAY_MASTER"],
        ),
        "candidates": ("candidates", None),
        "palace-candidates": ("chart", []),
        "true-solar-comparison": ("chart", []),
        "growth-stage-shuai": ("chart", []),
        "extended": ("chart", []),
        "core": ("chart", []),
        "us2-15": ("chart", []),
        "us2-16": ("chart", []),
    }
    # The new blocks are filled in, so the scans below really read them.
    assert "auxiliary_pillars" in results["palace-candidates", "male"]["chart"]
    auxiliary = results["palace-candidates", "male"]["chart"]["auxiliary_pillars"]
    assert auxiliary["palaces"] is None
    assert auxiliary["palace_candidates"]["before_transition"]["ming_gong"]
    compared = results["true-solar-comparison", "male"]
    assert compared["true_solar_time_comparison"]["corrected"]["code"] == "chen"
    assert compared["chart"]["auxiliary_pillars"]["palaces"]["shen_gong"]["classical"]
    chart = results["growth-stage-shuai", "male"]["chart"]
    assert chart["pillars"]["day"]["growth_stage"] == "shuai"
    assert chart["pillars"]["day"]["own_growth_stage"] == "shuai"
    assert chart["seasonal_states"]["states"].count("wang") == 1
    assert chart["month_commander"]["rule_code"] == "MONTH_COMMANDER_XU_LEWU"
    assert len(chart["xiaoyun"]) == 4
    shensha = results["extended", "male"]["chart"]["shensha"]
    assert shensha["set"] == "extended"
    assert "extended" in {hit["set"] for hit in shensha["hits"]}
    assert results["core", "male"]["chart"]["shensha"]["set"] == "core"
    added_codes = {
        hit["code"]
        for name in ("us2-15", "us2-16")
        for hit in results[name, "male"]["chart"]["shensha"]["hits"]
    }
    assert {
        "fuxing_guiren",
        "dexiu_guiren",
        "feiren",
        "taiji_guiren",
        "liujia_kongwang",
        "hongyan_sha",
        "tianguan_guiren",
        "bazhuan_ri",
        "goujiao_sha",
        "liue",
        "zaisha",
    } <= added_codes


@pytest.mark.parametrize("gender", GENDERS)
@pytest.mark.parametrize("name", REQUESTS)
def test_every_string_is_a_code_date_or_time(
    name: str, gender: str, results: dict[tuple[str, str], Any]
) -> None:
    body = results[name, gender]
    assert sum(1 for _ in walk_strings(body)) > 500  # the walk is not vacuous
    assert sorted(set(value_violations(body))) == []


def test_shuai_outside_a_growth_stage_is_flagged(
    results: dict[tuple[str, str], Any],
) -> None:
    body = copy.deepcopy(results["growth-stage-shuai", "male"])
    body["chart"]["pillars"]["day"]["stem_ten_god"] = "shuai"
    planted = ("chart", "pillars", "day", "stem_ten_god")
    assert value_violations(body) == [(planted, "shuai")]


@pytest.mark.parametrize(
    ("section", "field", "word"),
    [
        ("seasonal_states", "states", "shuai"),
        ("seasonal_states", "rule_code", "wang"),
        ("month_commander", "rule_code", "wang"),
        ("day_master", "yin_yang", "wang"),
    ],
)
def test_a_seasonal_word_elsewhere_is_flagged(
    section: str, field: str, word: str, results: dict[tuple[str, str], Any]
) -> None:
    body = copy.deepcopy(results["growth-stage-shuai", "male"])
    body["chart"][section][field] = word
    assert value_violations(body) == [(("chart", section, field), word)]


@pytest.mark.parametrize("gender", GENDERS)
@pytest.mark.parametrize("name", REQUESTS)
def test_no_field_names_a_verdict(
    name: str, gender: str, results: dict[tuple[str, str], Any]
) -> None:
    assert key_violations(results[name, gender]) == set()


def test_contract_result_schemas_name_no_verdict() -> None:
    """Also covers fields that these charts happen to leave out."""
    schemas = load_bazi_contract()["components"]["schemas"]
    errors = {"ErrorBody", "ErrorDetails", "ErrorResponse"}
    found = {
        (schema, field)
        for schema, body in schemas.items()
        if schema not in errors
        for field in body.get("properties", ())
        if verdict_words(field)
    }
    assert found == {
        ("RootItem", "strength"),
        ("ZaqiCandidate", "confidence"),
        ("RuleManifest", "version_summary_code"),
        ("BaziMeta", "bazi_version_summary_code"),
        ("YinbiCombinationValidation", "yinbi_stem_strong_roots"),
    }


# --- Gender only decides the Dayun direction (FR-048) ---------------------------------

#: Sections that follow from the Dayun direction (FR-028–FR-035, FR-082).
DIRECTION_SECTIONS: Final = frozenset(
    {"dayun", "liunian", "undetermined_fields", "xiaoyun"}
)


def _charts(body: Any) -> list[Any]:
    if body["candidates"] is None:
        return [body["chart"]]
    return [candidate["chart"] for candidate in body["candidates"]]


@pytest.mark.parametrize("name", REQUESTS)
def test_gender_changes_only_the_dayun_direction(
    name: str, results: dict[tuple[str, str], Any]
) -> None:
    male, female = results[name, "male"], results[name, "female"]
    assert male["meta"] == {**female["meta"], "gender": "male"}
    assert male["calendar"] == female["calendar"]
    for one, other in zip(_charts(male), _charts(female), strict=True):
        assert {k: v for k, v in one.items() if k not in DIRECTION_SECTIONS} == {
            k: v for k, v in other.items() if k not in DIRECTION_SECTIONS
        }
        assert one["dayun"]["direction"] != other["dayun"]["direction"]
        # A year's own facts do not depend on gender; only its Dayun attribution does.
        facts = [
            {
                entry["year"]: {
                    key: value
                    for key, value in entry.items()
                    if key not in ("is_change_year", "segments")
                }
                for entry in chart["liunian"]
            }
            for chart in (one, other)
        ]
        common = facts[0].keys() & facts[1].keys()
        assert len(common) > 90
        assert all(facts[0][year] == facts[1][year] for year in common)


# --- Source scan ----------------------------------------------------------------------

STRENGTH_TOKEN: Final = re.compile(
    r"strength|wang_?shuai|wang_?ruo|de_?ling\b|de_?di\b|de_?shi\b|de_?zhu\b|"
    r"\bshen_?(qiang|ruo)|旺衰|身強|身弱|得令|得地|得勢|得助",
    re.IGNORECASE,
)
# The kind of a single root (benqi or not; data-model §2.9), not a Day Master verdict.
ROOT_KIND_TOKENS: Final = frozenset({"RootStrength", "strength"})
ROOT_KIND_MODULES: Final = frozenset(
    {"api/schemas.py", "domain/codes.py", "domain/models.py", "domain/structure.py"}
)
ENVIRONMENT_TOKENS: Final = frozenset(
    {"os", "environ", "getenv", "AppSettings", "load_settings", "configparser"}
)
ALLOWED_THIRD_PARTY: Final = frozenset({"hbof", "fastapi", "pydantic"})
NETWORK_MODULES: Final = frozenset(
    {"asyncio", "http", "socket", "ssl", "subprocess", "urllib", "xmlrpc"}
)
RUNTIME_DEPENDENCIES: Final = {
    "fastapi",
    "uvicorn",
    "pydantic",
    "skyfield",
    "tzdata",
    # 003, approved by the owner on 2026-12-25; bazi may not import them.
    "anthropic",
    "psycopg[binary]",
}
#: (module, function) pairs that may examine a gender value.
GENDER_DECISIONS: Final = frozenset(
    {("domain/settings.py", "validate_gender"), ("domain/dayun.py", "build_dayun")}
)


def strength_tokens(source: str) -> set[str]:
    return {token for token in code_tokens(source) if STRENGTH_TOKEN.search(token)}


def forbidden_imports(source: str) -> set[str]:
    """Network modules, unknown third parties and every dynamic import."""
    modules: set[str] = set()
    dynamic: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            modules.add(node.module or ".")
        elif isinstance(node, ast.Call):
            callee = ast.unparse(node.func).rsplit(".", 1)[-1]
            if callee in ("import_module", "__import__"):
                dynamic.add(ast.unparse(node))
    top_level = {module: module.split(".", 1)[0] for module in modules}
    return dynamic | {
        module
        for module, top in top_level.items()
        if top in NETWORK_MODULES
        or (top not in ALLOWED_THIRD_PARTY and top not in sys.stdlib_module_names)
    }


def _names_gender(node: ast.AST) -> bool:
    return any(
        (isinstance(n, ast.Name) and n.id in ("gender", "Gender"))
        or (isinstance(n, ast.Attribute) and n.attr in ("gender", "MALE", "FEMALE"))
        for n in ast.walk(node)
    )


def gender_decisions(source: str) -> set[str]:
    """Functions in which a gender value is compared, branched on or used as a key."""
    found: set[str] = set()

    def visit(node: ast.AST, owner: str) -> None:
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            owner = node.name
        examined: list[ast.AST] = []
        if isinstance(node, ast.Compare):
            examined = [node]
        elif isinstance(node, ast.If | ast.IfExp | ast.While):
            examined = [node.test]
        elif isinstance(node, ast.Match):
            examined = [node.subject]
        elif isinstance(node, ast.Subscript):
            examined = [node.slice] if isinstance(node.ctx, ast.Load) else []
        elif isinstance(node, ast.BoolOp):
            examined = list(node.values)
        elif isinstance(node, ast.Call) and ast.unparse(node.func).endswith(".get"):
            examined = list(node.args)
        if any(
            _names_gender(item) and not _is_annotation_only(item) for item in examined
        ):
            found.add(owner)
        for child in ast.iter_child_nodes(node):
            visit(child, owner)

    visit(ast.parse(source), "<module>")
    return found


def _is_annotation_only(node: ast.AST) -> bool:
    """`dict[str, Gender]`-like subscripts name the type, not a value."""
    return isinstance(node, ast.Name | ast.Tuple) and not any(
        isinstance(n, ast.Name) and n.id == "gender" for n in ast.walk(node)
    )


def _modules() -> list[Path]:
    return sorted(BAZI_SOURCE.rglob("*.py"))


def _name(path: Path) -> str:
    return path.relative_to(BAZI_SOURCE).as_posix()


@pytest.mark.parametrize(
    "snippet",
    [
        "def day_master_strength(pillars): ...",
        "STRENGTH_V2_ENABLED = False",
        "score = {'deling': 40}",
        "label = '身弱'",
        "from hbof.bazi.domain import wangshuai",
    ],
)
def test_strength_scanner_flags_violations(snippet: str) -> None:
    assert strength_tokens(snippet)


@pytest.mark.parametrize(
    "snippet",
    [
        "import openai",
        "from anthropic import Anthropic",
        "from google import genai",
        "import httpx2",
        "import urllib.request",
        "import importlib\nimportlib.import_module('openai')",
    ],
)
def test_import_scanner_flags_llm_and_network(snippet: str) -> None:
    assert forbidden_imports(snippet)


@pytest.mark.parametrize(
    "snippet",
    [
        "def f(gender):\n    return 1 if gender is Gender.MALE else 2",
        "def f(gender):\n    if gender == 'male':\n        return 1",
        "def f(meta):\n    return TABLE[meta.gender]",
        "def f(gender):\n    match gender:\n        case _:\n            return 1",
        "def f(gender):\n    return TABLE.get(gender)",
        "def f(gender, x):\n    return gender and x",
    ],
)
def test_gender_scanner_flags_decisions(snippet: str) -> None:
    assert gender_decisions(snippet) == {"f"}


def test_source_has_no_strength_path_or_flag() -> None:
    found = {
        (_name(path), token)
        for path in _modules()
        for token in strength_tokens(path.read_text(encoding="utf-8"))
    }
    assert {token for _, token in found} == ROOT_KIND_TOKENS
    assert {module for module, _ in found} == ROOT_KIND_MODULES
    assert [
        _name(path) for path in _modules() if STRENGTH_TOKEN.search(path.stem)
    ] == []


def test_source_reads_no_environment_or_deployment_flag() -> None:
    found = {
        (_name(path), token)
        for path in _modules()
        for token in code_tokens(path.read_text(encoding="utf-8"))
        if token in ENVIRONMENT_TOKENS
    }
    assert found == set()


def test_source_imports_no_llm_sdk_or_network_client() -> None:
    assert len(_modules()) > 20
    found = {
        (_name(path), module)
        for path in _modules()
        for module in forbidden_imports(path.read_text(encoding="utf-8"))
    }
    assert found == set()


def test_runtime_dependencies_include_no_llm_sdk() -> None:
    project = tomllib.loads((BACKEND / "pyproject.toml").read_text(encoding="utf-8"))
    names = {item.split("==")[0] for item in project["project"]["dependencies"]}
    assert names == RUNTIME_DEPENDENCIES


def test_gender_is_examined_only_for_validation_and_direction() -> None:
    found = {
        (_name(path), function)
        for path in _modules()
        for function in gender_decisions(path.read_text(encoding="utf-8"))
    }
    assert found == GENDER_DECISIONS
