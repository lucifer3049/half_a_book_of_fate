"""Scope the OpenAPI contract to the operations implemented so far (tasks T094).

Full-document equality with `contracts/openapi.json` is only possible once every
endpoint exists (tasks T158). Until then a contract test compares `app.openapi()` with
the contract *restricted to the implemented operations*:

- `paths`: only the given `(path, method)` operations of the contract;
- `components/schemas`: only the schemas reachable through `$ref` from those
  operations (request bodies, parameters, responses, and the shared
  `components/responses` / `components/headers` they point to), transitively.

The restricted document is then compared with the generated one by the unchanged R-17
differ (`diff_openapi`), so the generated document must have exactly these operations
and exactly these schemas, each equal to the contract's.
"""

from __future__ import annotations

import copy
from collections.abc import Collection
from typing import Any

type JSON = Any

_REF_PREFIX = "#/components/"


def _refs(node: JSON) -> set[str]:
    found: set[str] = set()
    pending: list[JSON] = [node]
    while pending:
        current = pending.pop()
        if isinstance(current, dict):
            ref = current.get("$ref")
            if isinstance(ref, str) and ref.startswith(_REF_PREFIX):
                found.add(ref.removeprefix(_REF_PREFIX))
            pending.extend(current.values())
        elif isinstance(current, list):
            pending.extend(current)
    return found


def reachable_schemas(
    contract: dict[str, JSON], operations: Collection[tuple[str, str]]
) -> set[str]:
    """Names of the `components/schemas` entries the operations depend on."""
    components: dict[str, JSON] = contract.get("components", {})
    pending = set().union(
        *(_refs(contract["paths"][path][method]) for path, method in operations)
    )
    seen: set[str] = set()
    schemas: set[str] = set()
    while pending:
        ref = pending.pop()
        if ref in seen:
            continue
        seen.add(ref)
        section, _, name = ref.partition("/")
        target = components[section][name]
        if section == "schemas":
            schemas.add(name)
        pending |= _refs(target)
    return schemas


def scoped_contract(
    contract: dict[str, JSON], operations: Collection[tuple[str, str]]
) -> dict[str, JSON]:
    """The contract restricted to `operations` and the schemas they reach."""
    scoped = copy.deepcopy(contract)
    paths: dict[str, JSON] = {}
    for path, method in operations:
        paths.setdefault(path, {})[method] = scoped["paths"][path][method]
    scoped["paths"] = paths
    keep = reachable_schemas(contract, operations)
    scoped["components"]["schemas"] = {
        name: schema
        for name, schema in scoped["components"]["schemas"].items()
        if name in keep
    }
    return scoped
