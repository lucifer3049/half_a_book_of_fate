"""Hidden stems and weights, software or book order (BaZi material §4.1, FR-009)."""

from dataclasses import dataclass
from types import MappingProxyType

from hbof.bazi.domain.codes import HiddenStemOrder, QiPosition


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


# §4.1 and §6.7: the book order differs only at 巳, 丙 (benqi) 戊 (zhongqi) 庚 (yuqi).
_BOOK_HIDDEN_STEMS = MappingProxyType(
    {
        **_HIDDEN_STEMS,
        5: (
            _entry(2, QiPosition.BENQI),
            _entry(4, QiPosition.ZHONGQI),
            _entry(6, QiPosition.YUQI),
        ),
    }
)

_TABLES = MappingProxyType(
    {
        HiddenStemOrder.SOFTWARE: _HIDDEN_STEMS,
        HiddenStemOrder.BOOK: _BOOK_HIDDEN_STEMS,
    }
)


def hidden_stems(branch: int, order: HiddenStemOrder) -> tuple[HiddenStemEntry, ...]:
    """Return the branch's hidden stems in descending qi order for `order`."""
    return _TABLES[order][branch]
