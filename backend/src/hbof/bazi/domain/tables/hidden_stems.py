"""Default software hidden stems and weights (BaZi material §4.1, FR-009)."""

from dataclasses import dataclass
from types import MappingProxyType

from hbof.bazi.domain.codes import QiPosition


@dataclass(frozen=True, slots=True)
class HiddenStemEntry:
    stem: int
    qi_position: QiPosition
    weight_tenths: int


_WEIGHT_TENTHS = MappingProxyType(
    {
        QiPosition.ZHUANQI: 12,
        QiPosition.BENQI: 10,
        QiPosition.ZHONGQI: 5,
        QiPosition.YUQI: 3,
    }
)


def _entry(stem: int, qi: QiPosition) -> HiddenStemEntry:
    return HiddenStemEntry(stem, qi, _WEIGHT_TENTHS[qi])


_HIDDEN_STEMS = MappingProxyType(
    {
        0: (_entry(9, QiPosition.ZHUANQI),),
        1: (
            _entry(5, QiPosition.BENQI),
            _entry(9, QiPosition.ZHONGQI),
            _entry(7, QiPosition.YUQI),
        ),
        2: (
            _entry(0, QiPosition.BENQI),
            _entry(2, QiPosition.ZHONGQI),
            _entry(4, QiPosition.YUQI),
        ),
        3: (_entry(1, QiPosition.ZHUANQI),),
        4: (
            _entry(4, QiPosition.BENQI),
            _entry(1, QiPosition.ZHONGQI),
            _entry(9, QiPosition.YUQI),
        ),
        5: (
            _entry(2, QiPosition.BENQI),
            _entry(6, QiPosition.ZHONGQI),
            _entry(4, QiPosition.YUQI),
        ),
        6: (_entry(3, QiPosition.BENQI), _entry(5, QiPosition.ZHONGQI)),
        7: (
            _entry(5, QiPosition.BENQI),
            _entry(3, QiPosition.ZHONGQI),
            _entry(1, QiPosition.YUQI),
        ),
        8: (
            _entry(6, QiPosition.BENQI),
            _entry(8, QiPosition.ZHONGQI),
            _entry(4, QiPosition.YUQI),
        ),
        9: (_entry(7, QiPosition.ZHUANQI),),
        10: (
            _entry(4, QiPosition.BENQI),
            _entry(7, QiPosition.ZHONGQI),
            _entry(3, QiPosition.YUQI),
        ),
        11: (_entry(8, QiPosition.BENQI), _entry(0, QiPosition.ZHONGQI)),
    }
)


def hidden_stems(branch: int) -> tuple[HiddenStemEntry, ...]:
    """Return the branch's hidden stems in descending qi order."""
    return _HIDDEN_STEMS[branch]
