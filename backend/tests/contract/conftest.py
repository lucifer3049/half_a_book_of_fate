"""Shared contract-test tooling (tasks T011; plan TD-2, R3-01; research R-17).

`specs/001-calendar-foundation/contracts/openapi.json` is the single source of truth.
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
