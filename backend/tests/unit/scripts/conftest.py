"""The evaluation tool of 003 as its tests load it."""

from __future__ import annotations

import importlib
import sys
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType

import pytest

SCRIPTS = Path(__file__).resolve().parents[3] / "scripts"


@pytest.fixture(scope="module")
def tool() -> Iterator[ModuleType]:
    """The script; Python finds its helper modules beside it, as on the command line."""
    sys.path.insert(0, str(SCRIPTS))
    try:
        yield importlib.import_module("explain_evaluation")
    finally:
        sys.path.remove(str(SCRIPTS))
        for name in [n for n in sys.modules if n.startswith("explain_evaluation")]:
            del sys.modules[name]
