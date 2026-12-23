"""Void branches for the six xun (BaZi material §11.3, FR-012)."""

from dataclasses import dataclass

from hbof.calendar import GanZhi


@dataclass(frozen=True, slots=True)
class XunVoidEntry:
    xun_head_index: int
    void_branches: tuple[int, int]


_XUN_VOIDS = (
    XunVoidEntry(0, (10, 11)),
    XunVoidEntry(10, (8, 9)),
    XunVoidEntry(20, (6, 7)),
    XunVoidEntry(30, (4, 5)),
    XunVoidEntry(40, (2, 3)),
    XunVoidEntry(50, (0, 1)),
)


def xun_void(ganzhi: GanZhi) -> XunVoidEntry:
    """Return the xun head and its two missing branches, independent of chart hits."""
    return _XUN_VOIDS[ganzhi.index // 10]
