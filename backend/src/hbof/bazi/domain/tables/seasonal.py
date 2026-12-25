"""Seasonal states and month commander (BaZi material §2.3, §14.2; FR-080, FR-081)."""

from typing import Final

from hbof.bazi.domain.codes import SeasonalState
from hbof.bazi.domain.models import CommanderSegment

# §2.3: the element in season by month branch, 子 to 亥; 丑辰未戌 are earth all month.
MONTH_ELEMENTS: Final = (4, 2, 0, 0, 2, 1, 1, 2, 3, 3, 2, 4)

# §2.3: the state of the element in season, of the one it generates, of the one it
# controls, of the one that controls it and of the one that generates it.
STATES_FROM_MONTH_ELEMENT: Final = (
    SeasonalState.WANG,
    SeasonalState.XIANG,
    SeasonalState.SI,
    SeasonalState.QIU,
    SeasonalState.XIU,
)


def _segments(*segments: tuple[tuple[int, ...], int]) -> tuple[CommanderSegment, ...]:
    return tuple(CommanderSegment(stems, days) for stems, days in segments)


# §14.2: stems in command and their days by month branch, 子 to 亥. The first ten days
# of 申 belong to 戊 and 己 together.
COMMANDER_SEGMENTS: Final = (
    _segments(((8,), 10), ((9,), 20)),
    _segments(((9,), 9), ((7,), 3), ((5,), 18)),
    _segments(((4,), 7), ((2,), 7), ((0,), 16)),
    _segments(((0,), 10), ((1,), 20)),
    _segments(((1,), 9), ((9,), 3), ((4,), 18)),
    _segments(((4,), 5), ((6,), 9), ((2,), 16)),
    _segments(((2,), 10), ((5,), 9), ((3,), 11)),
    _segments(((3,), 9), ((1,), 3), ((5,), 18)),
    _segments(((4, 5), 10), ((8,), 3), ((6,), 17)),
    _segments(((6,), 10), ((7,), 20)),
    _segments(((7,), 9), ((3,), 3), ((4,), 18)),
    _segments(((4,), 7), ((0,), 5), ((8,), 18)),
)
