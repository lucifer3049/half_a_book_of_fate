"""Transformation-element months (BaZi material §10.1 (2); FR-027, T102).

甲己化土辰戌丑未月、乙庚化金申酉月、丙辛化水亥子月、丁壬化木寅卯月、戊癸化火巳午月.
Elements: wood 0, fire 1, earth 2, metal 3, water 4; branches 子 = 0 … 亥 = 11.
"""

from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType
from typing import Final

_HUA_MONTHS: Final[Mapping[int, frozenset[int]]] = MappingProxyType(
    {
        0: frozenset({2, 3}),  # 丁壬化木：寅卯
        1: frozenset({5, 6}),  # 戊癸化火：巳午
        2: frozenset({4, 10, 1, 7}),  # 甲己化土：辰戌丑未
        3: frozenset({8, 9}),  # 乙庚化金：申酉
        4: frozenset({11, 0}),  # 丙辛化水：亥子
    }
)


def hua_months(element: int) -> frozenset[int]:
    """Month branches in which the transformation element is in season."""
    return _HUA_MONTHS[element]
