"""Self-checks for the contract comparison tooling (tasks T011; research R-17).

A changed `required` / `enum` / path MUST be reported; a changed `description`, a
reordered `anyOf`, or FastAPI's auto-injected `HTTPValidationError` /
`ValidationError` MUST NOT.
"""

from __future__ import annotations

import copy
from collections.abc import Callable
from typing import Any

import pytest
from pydantic import BaseModel, ValidationError

type JSON = Any
type Differ = Callable[[dict[str, JSON], dict[str, JSON]], list[str]]


def _schemas(document: dict[str, JSON]) -> dict[str, JSON]:
    schemas: dict[str, JSON] = document["components"]["schemas"]
    return schemas


def _first_schema_with(
    document: dict[str, JSON], predicate: Callable[[JSON], bool]
) -> str:
    for name, schema in _schemas(document).items():
        if predicate(schema):
            return name
    raise AssertionError("contract has no schema matching the self-check precondition")


def _find_anyof(node: JSON) -> list[JSON] | None:
    if isinstance(node, dict):
        if isinstance(node.get("anyOf"), list) and len(node["anyOf"]) >= 2:
            branches: list[JSON] = node["anyOf"]
            return branches
        for value in node.values():
            found = _find_anyof(value)
            if found is not None:
                return found
    elif isinstance(node, list):
        for item in node:
            found = _find_anyof(item)
            if found is not None:
                return found
    return None


def test_contract_equals_itself(
    openapi_contract: dict[str, JSON], openapi_diff: Differ
) -> None:
    assert openapi_diff(openapi_contract, copy.deepcopy(openapi_contract)) == []


def test_changed_required_is_reported(
    openapi_contract: dict[str, JSON], openapi_diff: Differ
) -> None:
    actual = copy.deepcopy(openapi_contract)
    name = _first_schema_with(actual, lambda s: len(s.get("required", [])) >= 1)
    removed = _schemas(actual)[name]["required"].pop()
    differences = openapi_diff(openapi_contract, actual)
    assert differences, (
        f"removing required field {removed!r} from {name} was not detected"
    )
    assert any(d.startswith(f"components/schemas/{name}/required") for d in differences)


def test_changed_enum_is_reported(
    openapi_contract: dict[str, JSON], openapi_diff: Differ
) -> None:
    actual = copy.deepcopy(openapi_contract)
    name = _first_schema_with(actual, lambda s: len(s.get("enum", [])) >= 1)
    _schemas(actual)[name]["enum"][0] = "SELF_CHECK_NOT_A_REAL_VALUE"
    differences = openapi_diff(openapi_contract, actual)
    assert any(d.startswith(f"components/schemas/{name}/enum") for d in differences)


def test_removed_operation_is_reported(
    openapi_contract: dict[str, JSON], openapi_diff: Differ
) -> None:
    actual = copy.deepcopy(openapi_contract)
    path = next(iter(actual["paths"]))
    del actual["paths"][path]
    differences = openapi_diff(openapi_contract, actual)
    assert any(d.startswith(f"paths/{path}/") and "missing" in d for d in differences)


def test_changed_type_inside_property_is_reported(
    openapi_contract: dict[str, JSON], openapi_diff: Differ
) -> None:
    actual = copy.deepcopy(openapi_contract)
    actual["components"]["schemas"]["SelfCheck"] = {
        "type": "object",
        "properties": {"description": {"type": "string"}},
    }
    contract = copy.deepcopy(actual)
    actual["components"]["schemas"]["SelfCheck"]["properties"]["description"][
        "type"
    ] = "integer"
    differences = openapi_diff(contract, actual)
    assert differences == [
        "components/schemas/SelfCheck/properties/description/type: "
        "'string' (contract) != 'integer' (actual)"
    ]


def test_changed_description_is_ignored(
    openapi_contract: dict[str, JSON], openapi_diff: Differ
) -> None:
    actual = copy.deepcopy(openapi_contract)
    for schema in _schemas(actual).values():
        schema["description"] = "rewritten by self-check"
        schema["title"] = "Self Check"
        schema["x-self-check"] = True
    assert openapi_diff(openapi_contract, actual) == []


def test_reordered_anyof_is_ignored(
    openapi_contract: dict[str, JSON], openapi_diff: Differ
) -> None:
    actual = copy.deepcopy(openapi_contract)
    branches = _find_anyof(_schemas(actual))
    assert branches is not None, "contract has no anyOf to reorder"
    before = copy.deepcopy(branches)
    branches.reverse()
    assert branches != before
    assert openapi_diff(openapi_contract, actual) == []


def test_fastapi_validation_error_schemas_are_ignored(
    openapi_contract: dict[str, JSON], openapi_diff: Differ
) -> None:
    actual = copy.deepcopy(openapi_contract)
    _schemas(actual)["HTTPValidationError"] = {
        "type": "object",
        "properties": {"detail": {"type": "array"}},
    }
    _schemas(actual)["ValidationError"] = {
        "type": "object",
        "required": ["loc", "msg", "type"],
    }
    assert openapi_diff(openapi_contract, actual) == []


def test_assert_matches_contract_raises_with_paths(
    openapi_contract: dict[str, JSON],
    assert_matches_contract: Callable[[dict[str, JSON]], None],
) -> None:
    assert_matches_contract(copy.deepcopy(openapi_contract))
    actual = copy.deepcopy(openapi_contract)
    name = _first_schema_with(actual, lambda s: len(s.get("required", [])) >= 1)
    _schemas(actual)[name]["required"].append("self_check_extra")
    with pytest.raises(AssertionError, match=f"components/schemas/{name}/required"):
        assert_matches_contract(actual)


class _SampleBody(BaseModel):
    code: str
    count: int


def test_response_validator_accepts_and_rejects(
    response_validator: Callable[[type[Any], str | bytes], Any],
) -> None:
    parsed = response_validator(_SampleBody, '{"code": "OK", "count": 3}')
    assert parsed == _SampleBody(code="OK", count=3)
    with pytest.raises(ValidationError):
        response_validator(_SampleBody, '{"code": "OK", "count": "3"}')
