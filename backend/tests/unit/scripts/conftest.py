"""The evaluation tool of 003 as its tests load it."""

from __future__ import annotations

import importlib
import sys
from collections.abc import Callable, Iterator
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from hbof.bazi import build_bazi_service
from hbof.calendar import CalendarService

SCRIPTS = Path(__file__).resolve().parents[3] / "scripts"


@pytest.fixture(scope="module")
def scripts() -> Iterator[Callable[[str], ModuleType]]:
    """Loads one; Python finds its helper modules beside it, as on the command line."""
    sys.path.insert(0, str(SCRIPTS))
    try:
        yield importlib.import_module
    finally:
        sys.path.remove(str(SCRIPTS))
        for name in [n for n in sys.modules if n.startswith("explain_")]:
            del sys.modules[name]


@pytest.fixture(scope="module")
def tool(scripts: Callable[[str], ModuleType]) -> ModuleType:
    return scripts("explain_evaluation")


@pytest.fixture(scope="module")
def charts(tool: ModuleType, calendar_service: CalendarService) -> Any:
    return tool.Charts(calendar_service, build_bazi_service(calendar_service))
