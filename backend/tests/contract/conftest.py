"""Shared contract-test tooling (tasks T011; plan TD-2, R3-01; research R-17).

The 001, 002 and 003 OpenAPI contracts compose the site contract (R-12; 003 T016a).
The comparison covers (a) the `(path, method)` set and (b) every `components/schemas`
entry. It ignores documentation keys (`description`, `examples`, `example`, `summary`,
`title`, `x-*`), ignores the `HTTPValidationError` / `ValidationError` schemas that
FastAPI injects automatically, and normalises the order of `anyOf` branches. A `default`
keyword is dropped only when its value is JSON `null` (owner-approved 2026-12-17:
FastAPI generates OpenAPI with `exclude_none`, and data-model treats an optional field's
`null` and omission as synonyms); every non-null `default` is still compared. Every
other difference is reported with its JSON path. Standard library + Pydantic only
(no new dependencies).
"""

from __future__ import annotations

import copy
import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from pydantic import TypeAdapter

CONTRACT_PATH = (
    Path(__file__).resolve().parents[3]
    / "specs"
    / "001-calendar-foundation"
    / "contracts"
    / "openapi.json"
)

HTTP_METHODS = frozenset(
    {"get", "put", "post", "delete", "options", "head", "patch", "trace"}
)
IGNORED_KEYS = frozenset({"description", "examples", "example", "summary", "title"})
IGNORED_SCHEMA_NAMES = frozenset({"HTTPValidationError", "ValidationError"})
# Keywords whose value maps arbitrary names to sub-schemas: the names are data, not
# keywords, so they must never be stripped as "ignored keys".
NAME_TO_SCHEMA_KEYWORDS = frozenset(
    {"properties", "patternProperties", "$defs", "definitions", "dependentSchemas"}
)

type JSON = Any


def load_contract() -> dict[str, JSON]:
    """Load the committed OpenAPI contract with the standard-library `json` module."""
    with CONTRACT_PATH.open(encoding="utf-8") as handle:
        document: dict[str, JSON] = json.load(handle)
    return document


def load_bazi_contract() -> dict[str, JSON]:
    path = CONTRACT_PATH.parents[2] / "002-bazi-chart" / "contracts" / "openapi.json"
    return json.loads(path.read_text(encoding="utf-8"))


def load_explain_contract() -> dict[str, JSON]:
    """The 003 contract with the 002 schemas it refers to copied in."""
    path = CONTRACT_PATH.parents[2] / "003-ai-explain" / "contracts" / "openapi.json"
    local = "#/components/schemas/"
    text = path.read_text(encoding="utf-8")
    contract = json.loads(
        text.replace(f"../../002-bazi-chart/contracts/openapi.json{local}", local)
    )
    schemas = contract["components"]["schemas"]
    bazi = load_bazi_contract()["components"]["schemas"]
    pending = [text]
    while pending:
        for name in re.findall(rf"{local}(\w+)", pending.pop()):
            if name not in schemas:
                schemas[name] = bazi[name]
                pending.append(json.dumps(bazi[name]))
    return contract


#: Specified but not implemented yet: T030 removes both constants.
PENDING_EXPLAIN_PATHS = ("/api/v1/explain/bazi/reports",)
PENDING_EXPLAIN_SCHEMAS = (
    "ExplainReportRequest",
    "ExplainReport",
    "ExplainReportSection",
)


def load_implemented_explain_contract() -> dict[str, JSON]:
    contract = load_explain_contract()
    for path in PENDING_EXPLAIN_PATHS:
        del contract["paths"][path]
    for name in PENDING_EXPLAIN_SCHEMAS:
        del contract["components"]["schemas"][name]
    return contract


SHARED_ERRORS = {"ErrorCode", "ErrorDetails"}
BAZI_CODES = {
    "BAZI_GENDER_REQUIRED",
    "BAZI_GENDER_INVALID",
    "BAZI_UNKNOWN_RULE_SETTING",
    "BAZI_RATE_LIMITED",
}
EXPLAIN_CODES = {
    "EXPLAIN_INVALID_QUESTION",
    "EXPLAIN_PERSONAL_DATA",
    "EXPLAIN_CONSENT_REQUIRED",
    "EXPLAIN_REPORT_NOT_SUPPORTED",
    "EXPLAIN_DISABLED",
    "EXPLAIN_BUDGET_REACHED",
    "EXPLAIN_HOURLY_BUDGET_REACHED",
    "EXPLAIN_RATE_LIMITED",
    "EXPLAIN_PROVIDER_UNAVAILABLE",
}


def _check_extension(
    name: str, old: dict[str, JSON], new: dict[str, JSON], added_codes: set[str]
) -> None:
    """Only the site documentation, code additions and new optional fields may vary."""
    original = old.copy()
    extended = new.copy()
    original.pop("description", None)
    extended.pop("description", None)
    if name == "ErrorCode":
        previous = original.pop("enum")
        codes = extended.pop("enum", [])
        if (
            [code for code in codes if code in previous] != previous
            or set(codes) != set(previous) | added_codes
            or len(codes) != len(set(codes))
        ):
            raise ValueError(f"ErrorCode must only add {sorted(added_codes)}")
    elif name == "ErrorDetails":
        fields = extended.pop("properties", {})
        for field, schema in original.pop("properties").items():
            if field not in fields or _canonical(fields[field]) != _canonical(schema):
                raise ValueError(f"ErrorDetails changed field: {field}")
    if _canonical(original) != _canonical(extended):
        raise ValueError(f"Incompatible shared schema: {name}")


def _resolve_response(
    document: dict[str, JSON], response: dict[str, JSON]
) -> dict[str, JSON]:
    if "$ref" in response:
        name = response["$ref"].removeprefix("#/components/responses/")
        return document["components"]["responses"][name]
    return response


def merge_contracts(
    calendar: dict[str, JSON],
    bazi: dict[str, JSON],
    added_codes: set[str] = BAZI_CODES,
) -> dict[str, JSON]:
    """Merge operations and raw schemas before any R-17 normalisation.

    `calendar` may also be an earlier merge; `added_codes` are those of `bazi`.
    """
    duplicates = _operations(calendar) & _operations(bazi)
    if duplicates:
        raise ValueError(f"Duplicate operations: {sorted(duplicates)}")
    site = copy.deepcopy(calendar)
    for path, item in copy.deepcopy(bazi["paths"]).items():
        # Resolve in the declaring document: both modules name a different 429
        # response RateLimited. The 001 header definitions already cover both.
        for method in item.keys() & HTTP_METHODS:
            for status, response in item[method].get("responses", {}).items():
                if "$ref" in response:
                    item[method]["responses"][status] = copy.deepcopy(
                        _resolve_response(bazi, response)
                    )
        site["paths"].setdefault(path, {}).update(item)
    schemas = site["components"]["schemas"]
    incoming = bazi["components"]["schemas"]
    for name in SHARED_ERRORS & schemas.keys():
        if name not in incoming:
            raise ValueError(f"Missing shared schema: {name}")
        _check_extension(name, schemas[name], incoming[name], added_codes)
    for name, schema in incoming.items():
        if name in schemas and name not in SHARED_ERRORS:
            if _canonical(schema) != _canonical(schemas[name]):
                raise ValueError(f"Conflicting schema: {name}")
        else:
            schemas[name] = copy.deepcopy(schema)
    return site


@pytest.fixture(scope="session")
def site_contract(openapi_contract: dict[str, JSON]) -> dict[str, JSON]:
    charts = merge_contracts(openapi_contract, load_bazi_contract())
    return merge_contracts(charts, load_implemented_explain_contract(), EXPLAIN_CODES)


def _operation_schemas(
    document: dict[str, JSON], operation: dict[str, JSON]
) -> dict[str, JSON]:
    def content(body: dict[str, JSON]) -> dict[str, JSON]:
        return {
            media: normalize_schema(entry["schema"])
            for media, entry in body.get("content", {}).items()
        }

    request = operation.get("requestBody", {})
    return {
        "operationId": operation.get("operationId"),
        "parameters": normalize_schema(operation.get("parameters", [])),
        "requestBody": {
            "required": request.get("required", False),
            "content": content(request),
        },
        "responses": {
            status: content(_resolve_response(document, response))
            for status, response in operation.get("responses", {}).items()
        },
    }


def diff_module(contract: dict[str, JSON], actual: dict[str, JSON]) -> list[str]:
    """Check every module operation, its schema bindings and all its components."""
    expected = _schemas(contract)
    generated = _schemas(actual)
    schemas = {k: generated[k] for k in expected.keys() & generated.keys()}
    paths = {p: actual["paths"][p] for p in contract["paths"] if p in actual["paths"]}
    differences: list[str] = []
    if not any(path.startswith("/api/v1/explain/") for path in contract["paths"]):
        # Validate the exact site versions before projecting the 001 or 002 subset.
        site = _schemas(load_explain_contract())
        for name in SHARED_ERRORS & schemas.keys():
            _diff_values(
                f"components/schemas/{name}", site[name], schemas[name], differences
            )
        if "ErrorCode" in schemas:
            codes = schemas["ErrorCode"].get("enum", [])
            schemas["ErrorCode"]["enum"] = [
                c for c in codes if c in expected["ErrorCode"]["enum"]
            ]
        if "ErrorDetails" in schemas:
            fields = schemas["ErrorDetails"].get("properties", {})
            schemas["ErrorDetails"]["properties"] = {
                k: v
                for k, v in fields.items()
                if k in expected["ErrorDetails"]["properties"]
            }
    module = {"paths": paths, "components": {"schemas": schemas}}
    differences.extend(diff_openapi(contract, module))
    for path, method in sorted(_operations(contract) & _operations(actual)):
        _diff_values(
            f"paths/{path}/{method}",
            _operation_schemas(contract, contract["paths"][path][method]),
            _operation_schemas(actual, paths[path][method]),
            differences,
        )
    return differences


@pytest.fixture(scope="session")
def module_diff() -> Callable[[dict[str, JSON], dict[str, JSON]], list[str]]:
    return diff_module


def _is_ignored_key(key: str, value: JSON) -> bool:
    """Documentation keys, and the `default` keyword only when its value is `null`.

    Only called on keyword positions: names inside `NAME_TO_SCHEMA_KEYWORDS` maps
    (e.g. a property named `default`) never reach it.
    """
    if key == "default":
        return value is None
    return key in IGNORED_KEYS or key.startswith("x-")


def _canonical(value: JSON) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def normalize_schema(node: JSON) -> JSON:
    """Drop documentation keys and null defaults, sort `anyOf` branches; recursive."""
    if isinstance(node, list):
        return [normalize_schema(item) for item in node]
    if not isinstance(node, dict):
        return node
    result: dict[str, JSON] = {}
    for key, value in node.items():
        if _is_ignored_key(key, value):
            continue
        if key in NAME_TO_SCHEMA_KEYWORDS and isinstance(value, dict):
            result[key] = {name: normalize_schema(sub) for name, sub in value.items()}
        elif key == "anyOf" and isinstance(value, list):
            branches = [normalize_schema(branch) for branch in value]
            result[key] = sorted(branches, key=_canonical)
        else:
            result[key] = normalize_schema(value)
    return result


def _operations(document: dict[str, JSON]) -> set[tuple[str, str]]:
    paths: dict[str, JSON] = document.get("paths", {})
    return {
        (path, method)
        for path, item in paths.items()
        for method in item
        if method in HTTP_METHODS
    }


def _schemas(document: dict[str, JSON]) -> dict[str, JSON]:
    schemas: dict[str, JSON] = document.get("components", {}).get("schemas", {})
    return {
        name: normalize_schema(schema)
        for name, schema in schemas.items()
        if name not in IGNORED_SCHEMA_NAMES
    }


def _diff_values(path: str, expected: JSON, actual: JSON, out: list[str]) -> None:
    if isinstance(expected, dict) and isinstance(actual, dict):
        for key in sorted(expected.keys() | actual.keys()):
            child = f"{path}/{key}"
            if key not in actual:
                out.append(f"{child}: missing in actual")
            elif key not in expected:
                out.append(f"{child}: unexpected in actual")
            else:
                _diff_values(child, expected[key], actual[key], out)
        return
    if isinstance(expected, list) and isinstance(actual, list):
        if len(expected) != len(actual):
            out.append(
                f"{path}: length {len(expected)} (contract) != {len(actual)} (actual)"
            )
            return
        for index, (exp_item, act_item) in enumerate(
            zip(expected, actual, strict=True)
        ):
            _diff_values(f"{path}/{index}", exp_item, act_item, out)
        return
    if expected != actual or type(expected) is not type(actual):
        out.append(f"{path}: {expected!r} (contract) != {actual!r} (actual)")


def diff_openapi(contract: dict[str, JSON], actual: dict[str, JSON]) -> list[str]:
    """Return the JSON paths where `actual` differs from `contract` after normalisation.

    An empty list means the two documents are equal under the R-17 rules.
    """
    differences: list[str] = []
    expected_ops = _operations(contract)
    actual_ops = _operations(actual)
    for path, method in sorted(expected_ops - actual_ops):
        differences.append(f"paths/{path}/{method}: missing in actual")
    for path, method in sorted(actual_ops - expected_ops):
        differences.append(f"paths/{path}/{method}: unexpected in actual")
    _diff_values(
        "components/schemas", _schemas(contract), _schemas(actual), differences
    )
    return differences


def validate_response_body[T](response_type: type[T], body: str | bytes) -> T:
    """Validate a JSON response body against a Pydantic type (strict JSON mode)."""
    return TypeAdapter(response_type).validate_json(body, strict=True)


@pytest.fixture(scope="session")
def openapi_contract() -> dict[str, JSON]:
    """The committed contract document (a fresh deep copy per session)."""
    return copy.deepcopy(load_contract())


@pytest.fixture(scope="session")
def openapi_diff() -> Callable[[dict[str, JSON], dict[str, JSON]], list[str]]:
    """`diff_openapi(contract, actual) -> list of difference paths`."""
    return diff_openapi


@pytest.fixture(scope="session")
def assert_matches_contract(
    openapi_contract: dict[str, JSON],
) -> Callable[[dict[str, JSON]], None]:
    """Assert that a generated document (e.g. `app.openapi()`) equals the contract."""

    def _assert(actual: dict[str, JSON]) -> None:
        differences = diff_openapi(openapi_contract, actual)
        assert not differences, "OpenAPI differs from contract:\n" + "\n".join(
            differences
        )

    return _assert


@pytest.fixture(scope="session")
def response_validator() -> Callable[[type[Any], str | bytes], Any]:
    """`validate(response_type, body)`: strict Pydantic validation of a body."""
    return validate_response_body
