"""T109: the committed UI fixtures never drift from the backend (FR-052; SC-015; R-18).

- The export function of `scripts/export_bazi_ui_fixtures.py`, run in memory against
  the real `BaziService`, yields exactly the committed `frontend/tests/fixtures/*.json`,
  byte for byte. Any difference fails: re-run the script and review the diff.
- Every export input is a material or synthetic case: it is checked field by field
  against the literal case of the same id in `tests/reference/bazi_material_cases.py`
  (material §18.1 / §19, spec US2 #10, spec US6 #17 synthetic input).
- The 17 hand-written error responses in `frontend/tests/fixtures/errors/` (the 16
  codes of `POST /api/v1/bazi/chart` in the 002 contract, plus `CAL_RATE_LIMITED`;
  spec US4 #7, FR-066) validate against the 002 contract's `ErrorResponse` schema
  (read from `specs/002-bazi-chart/contracts/openapi.json` with a minimal validator
  for the keywords that schema uses) and against the shared Pydantic `ErrorResponse`
  in strict JSON mode.

Expected code sets are literals copied from spec FR-050 / FR-066 and cross-checked
with the contract's `x-error-codes`; nothing here is computed by the exporter.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path
from types import ModuleType
from typing import Any, Final, cast

import pytest

from hbof.bazi.application.service import build_bazi_service
from hbof.calendar import CalendarService
from hbof.shared.errors import ErrorResponse
from tests.contract.conftest import load_bazi_contract, validate_response_body
from tests.reference.bazi_material_cases import BAZI_MATERIAL_CASES

BACKEND_DIR: Final = Path(__file__).resolve().parents[2]
SCRIPT_PATH: Final = BACKEND_DIR / "scripts" / "export_bazi_ui_fixtures.py"
FIXTURE_DIR: Final = BACKEND_DIR.parent / "frontend" / "tests" / "fixtures"
ERROR_FIXTURE_DIR: Final = FIXTURE_DIR / "errors"
CHART_PATH: Final = "/api/v1/bazi/chart"
REEXPORT_HINT: Final = (
    "UI fixtures drifted from the backend. Re-run "
    "`uv run python scripts/export_bazi_ui_fixtures.py` in backend/ and review the "
    "diff of frontend/tests/fixtures/ before committing."
)

# spec FR-050: 12 calendar domain codes + 4 BAZI_* codes reachable from the endpoint;
# spec FR-066 / US4 #7: plus CAL_RATE_LIMITED (synthetic response only) = 17.
ENDPOINT_CODES: Final = frozenset(
    {
        "CAL_TIMEZONE_MISSING",
        "CAL_TIMEZONE_INVALID",
        "CAL_INVALID_DATETIME",
        "CAL_YEAR_OUT_OF_RANGE",
        "CAL_NONEXISTENT_LOCAL_TIME",
        "CAL_AMBIGUOUS_LOCAL_TIME",
        "CAL_INVALID_LUNAR_DATE",
        "CAL_UNKNOWN_RULE_SETTING",
        "CAL_LONGITUDE_REQUIRED",
        "CAL_LONGITUDE_INVALID",
        "CAL_ZI_HOUR_UNSPECIFIED",
        "CAL_INSUFFICIENT_INPUT",
        "BAZI_GENDER_REQUIRED",
        "BAZI_GENDER_INVALID",
        "BAZI_UNKNOWN_RULE_SETTING",
        "BAZI_RATE_LIMITED",
    }
)
UI_ERROR_CODES: Final = ENDPOINT_CODES | {"CAL_RATE_LIMITED"}

# Material case id → export file name (tasks T110 scenario list).
EXPECTED_SCENARIOS: Final = {
    "material-18.1-demo": "bazi-18-1-default.json",
    "spec-us2-10": "bazi-18-1-extended-tongzi.json",
    "material-19-case-3": "bazi-late-zi-2024-02-10.json",
    "spec-us6-17": "bazi-us6-17-undetermined-main.json",
}
GENDER_BY_LITERAL: Final = {"男": "male", "女": "female"}


def _load_exporter() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "export_bazi_ui_fixtures", SCRIPT_PATH
    )
    assert spec is not None and spec.loader is not None, SCRIPT_PATH
    module = importlib.util.module_from_spec(spec)
    # Registered before execution: dataclasses resolve their module by name.
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def exporter() -> ModuleType:
    return _load_exporter()


# --- Chart fixtures: byte-for-byte drift check --------------------------------------


def test_exported_chart_fixtures_equal_committed_files(
    exporter: ModuleType, calendar_service: CalendarService
) -> None:
    exported: dict[str, bytes] = exporter.export_chart_fixtures(
        build_bazi_service(calendar_service)
    )
    committed = {path.name: path.read_bytes() for path in FIXTURE_DIR.glob("*.json")}
    assert sorted(exported) == sorted(committed), REEXPORT_HINT
    drifted = [name for name in sorted(exported) if exported[name] != committed[name]]
    assert not drifted, f"{REEXPORT_HINT} Drifted: {drifted}"


def test_export_scenarios_are_the_task_list(exporter: ModuleType) -> None:
    scenarios = {s.case_id: s.file_name for s in exporter.SCENARIOS}
    assert scenarios == EXPECTED_SCENARIOS


def _birth_local(body: dict[str, Any]) -> str:
    date = body["gregorian_date"]
    time = body["time"]
    assert body["calendar"] == "gregorian"
    assert time["precision"] == "minute"
    return (
        f"{date['year']:04d}-{date['month']:02d}-{date['day']:02d} "
        f"{time['hour']:02d}:{time['minute']:02d}"
    )


@pytest.mark.parametrize("case_id", sorted(EXPECTED_SCENARIOS))
def test_export_inputs_are_material_or_synthetic_cases(
    exporter: ModuleType, case_id: str
) -> None:
    scenarios = [s for s in exporter.SCENARIOS if s.case_id == case_id]
    cases = [c for c in BAZI_MATERIAL_CASES if c.case_id == case_id]
    assert len(scenarios) == 1, f"export scenario for {case_id}"
    assert len(cases) == 1, f"literal material case {case_id}"
    scenario, case = scenarios[0], cases[0]
    body: dict[str, Any] = dict(scenario.body)
    assert _birth_local(body) == case.birth_local
    assert body["timezone"] == case.timezone
    assert body["gender"] == GENDER_BY_LITERAL[case.gender]
    assert dict(body.get("bazi_settings") or {}) == dict(case.bazi_settings)
    assert dict(body.get("calendar_settings") or {}) == dict(case.calendar_settings)
    assert set(body) <= {
        "calendar",
        "gregorian_date",
        "time",
        "timezone",
        "gender",
        "bazi_settings",
        "calendar_settings",
    }, "export inputs carry only the literal case fields (no longitude, no extras)"


@pytest.mark.parametrize("name", sorted(EXPECTED_SCENARIOS.values()))
def test_committed_chart_fixture_format(name: str) -> None:
    path = FIXTURE_DIR / name
    assert path.is_file(), f"missing fixture {name}: {REEXPORT_HINT}"
    raw = path.read_bytes()
    assert raw.endswith(b"\n") and not raw.endswith(b"\n\n")
    assert b"\r" not in raw
    assert not raw.startswith(b"\xef\xbb\xbf")
    document = json.loads(raw.decode("utf-8"))
    assert set(document) == {"result_kind", "calendar", "meta", "chart", "candidates"}


# --- Hand-written error responses ---------------------------------------------------


def test_contract_endpoint_codes_match_spec_literals() -> None:
    contract = load_bazi_contract()
    responses = contract["paths"][CHART_PATH]["post"]["responses"]
    reachable = set(responses["422"]["x-error-codes"])
    rate_limited = responses["429"]
    if "$ref" in rate_limited:
        rate_limited = contract["components"]["responses"][
            rate_limited["$ref"].removeprefix("#/components/responses/")
        ]
    reachable |= set(rate_limited["x-error-codes"])
    assert reachable == ENDPOINT_CODES
    assert len(UI_ERROR_CODES) == 17


def _error_fixtures() -> dict[str, bytes]:
    return {path.stem: path.read_bytes() for path in ERROR_FIXTURE_DIR.glob("*.json")}


def test_error_fixtures_cover_exactly_the_17_codes() -> None:
    fixtures = _error_fixtures()
    assert sorted(fixtures) == sorted(UI_ERROR_CODES)
    for code, raw in fixtures.items():
        assert json.loads(raw)["error"]["code"] == code, code


class SchemaError(AssertionError):
    pass


def _resolve(document: dict[str, Any], schema: dict[str, Any]) -> dict[str, Any]:
    while "$ref" in schema:
        name = schema["$ref"].removeprefix("#/components/schemas/")
        schema = document["components"]["schemas"][name]
    return schema


_JSON_TYPES: Final[dict[str, tuple[type, ...]]] = {
    "object": (dict,),
    "array": (list,),
    "string": (str,),
    "boolean": (bool,),
    "null": (type(None),),
}
_SUPPORTED_KEYWORDS: Final = frozenset(
    {
        "$ref",
        "type",
        "enum",
        "pattern",
        "required",
        "properties",
        "additionalProperties",
        "items",
        "anyOf",
        "description",
        "default",
        "title",
    }
)


def _validate(
    document: dict[str, Any], schema: dict[str, Any], value: Any, path: str
) -> None:
    """Validate `value` against the contract subset used by `ErrorResponse`."""
    schema = _resolve(document, schema)
    unsupported = set(schema) - _SUPPORTED_KEYWORDS
    if unsupported:
        raise SchemaError(f"{path}: unsupported schema keywords {sorted(unsupported)}")
    if "anyOf" in schema:
        errors: list[str] = []
        for branch in schema["anyOf"]:
            try:
                _validate(document, branch, value, path)
            except SchemaError as exc:
                errors.append(str(exc))
            else:
                return
        raise SchemaError(f"{path}: no anyOf branch matched ({errors})")
    kind = schema.get("type")
    if kind == "integer":
        if not isinstance(value, int) or isinstance(value, bool):
            raise SchemaError(f"{path}: expected integer")
    elif kind is not None:
        expected = _JSON_TYPES[kind]
        if not isinstance(value, expected) or (
            kind != "boolean" and isinstance(value, bool)
        ):
            raise SchemaError(f"{path}: expected {kind}")
    if "enum" in schema and value not in schema["enum"]:
        raise SchemaError(f"{path}: {value!r} not in enum")
    if "pattern" in schema and not re.search(schema["pattern"], cast(str, value)):
        raise SchemaError(f"{path}: pattern mismatch")
    if kind == "object":
        members = cast(dict[str, Any], value)
        properties: dict[str, Any] = schema.get("properties", {})
        for name in schema.get("required", []):
            if name not in members:
                raise SchemaError(f"{path}: missing required {name}")
        if schema.get("additionalProperties") is False:
            extra = set(members) - set(properties)
            if extra:
                raise SchemaError(f"{path}: additional properties {sorted(extra)}")
        for name, item in members.items():
            if name in properties:
                _validate(document, properties[name], item, f"{path}/{name}")
    if kind == "array" and "items" in schema:
        for index, item in enumerate(cast(list[Any], value)):
            _validate(document, schema["items"], item, f"{path}/{index}")


@pytest.mark.parametrize("code", sorted(UI_ERROR_CODES))
def test_error_fixture_validates_against_002_contract(code: str) -> None:
    path = ERROR_FIXTURE_DIR / f"{code}.json"
    assert path.is_file(), f"missing hand-written error fixture {path.name}"
    raw = path.read_bytes()
    assert raw.endswith(b"\n") and b"\r" not in raw
    contract = load_bazi_contract()
    _validate(
        contract,
        {"$ref": "#/components/schemas/ErrorResponse"},
        json.loads(raw),
        "",
    )
    parsed = validate_response_body(ErrorResponse, raw)
    assert parsed.error.code.value == code


def test_schema_validator_rejects_invalid_bodies() -> None:
    """The minimal validator itself must catch contract violations."""
    contract = load_bazi_contract()
    schema = {"$ref": "#/components/schemas/ErrorResponse"}
    valid = {
        "error": {
            "code": "BAZI_GENDER_REQUIRED",
            "message": "Gender is required.",
            "details": {"field": "gender"},
            "request_id": "r",
        }
    }
    _validate(contract, schema, valid, "")
    broken: list[Any] = [
        {},
        {"error": {**valid["error"], "code": "NOT_A_CODE"}},
        {"error": {**valid["error"], "extra": 1}},
        {"error": {**valid["error"], "details": {"unknown": 1}}},
        {"error": {**valid["error"], "details": {"gap_minutes": "60"}}},
        {"error": {**valid["error"], "details": {"offset_before": "8:00"}}},
        {"error": {k: v for k, v in valid["error"].items() if k != "request_id"}},
    ]
    for body in broken:
        with pytest.raises(SchemaError):
            _validate(contract, schema, body, "")
