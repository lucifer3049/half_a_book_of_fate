"""Sexagenary (干支) rules: 60 甲子, 五虎遁, 五鼠遁, day anchor, year pillar (T110).

FR-015–FR-018; data-model §0, §2.7; ba-zi-kai-fa-zi-liao-gui-ge-shu.md §5.1, §6.3–§6.6.

Numbers only (language-neutral, data-model §0): stems 0–9 (甲 = 0), branches 0–11
(子 = 0), sexagenary index 0–59 (甲子 = 0). Labels belong to the display layer.

- Year: `(year − 4) mod 60`. Which year — the 立春 year or the lunar year — is the
  caller's decision (FR-015).
- Month: the branch comes from the jie interval; the 寅-month stem from the 立春-year
  stem by 五虎遁 (甲己 → 丙, 乙庚 → 戊, 丙辛 → 庚, 丁壬 → 壬, 戊癸 → 甲), then forward
  by branch (FR-016).
- Day: continuous day count from the anchor 1949-10-01 = 甲子 (FR-017).
- Hour: the 子-hour stem from the day stem by 五鼠遁 (甲己 → 甲, 乙庚 → 丙, 丙辛 → 戊,
  丁壬 → 庚, 戊癸 → 壬), then forward by branch (FR-018).
- Step: `ganzhi_offset` moves a pair along the cycle, `(index + steps) mod 60`
  (Feature 002 OD-01; public with `ganzhi_of` and `year_ganzhi`).

Pure: no I/O, no clock.
"""

from __future__ import annotations

from datetime import date
from typing import Final

from hbof.calendar.domain.models import DAY_PILLAR_ANCHOR_DATE, GanZhi

CYCLE: Final = 60
STEM_COUNT: Final = 10
BRANCH_COUNT: Final = 12
#: The year whose pillar is 甲子 modulo 60 (1984 = 甲子, material §6.3).
_YEAR_OFFSET: Final = 4
_YIN_BRANCH: Final = 2
#: Index of the anchor day 1949-10-01 (FR-017).
_DAY_ANCHOR_INDEX: Final = 0


def _require_int(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("expected an int (bool is rejected)")
    return value


def _require_stem(value: object) -> int:
    stem = _require_int(value)
    if not 0 <= stem < STEM_COUNT:
        raise ValueError("stem out of range 0..9")
    return stem


def _require_branch(value: object) -> int:
    branch = _require_int(value)
    if not 0 <= branch < BRANCH_COUNT:
        raise ValueError("branch out of range 0..11")
    return branch


def _require_ganzhi(value: object) -> GanZhi:
    if not isinstance(value, GanZhi):
        raise TypeError("expected a GanZhi")
    return value


def ganzhi_of(stem: int, branch: int) -> GanZhi:
    """The pair of a stem and a branch of the same parity (陰陽同性)."""
    stem, branch = _require_stem(stem), _require_branch(branch)
    if stem % 2 != branch % 2:
        raise ValueError("stem and branch must have the same parity")
    # The unique index i in 0..59 with i ≡ stem (mod 10) and i ≡ branch (mod 12).
    return GanZhi.from_index((6 * stem - 5 * branch) % CYCLE)


def year_ganzhi(year: int) -> GanZhi:
    """The year pillar of a (立春 or lunar) year number: `(year − 4) mod 60`."""
    return GanZhi.from_index((_require_int(year) - _YEAR_OFFSET) % CYCLE)


def ganzhi_offset(gz: GanZhi, steps: int) -> GanZhi:
    """The pair `steps` places along the 60 甲子 cycle: `(gz.index + steps) mod 60`.

    Plain cycle arithmetic, not bounded to 1900–2100 (大運, 流年; OD-01).
    """
    start = _require_ganzhi(gz)
    return GanZhi.from_index((start.index + _require_int(steps)) % CYCLE)


def yin_month_stem(year_stem: int) -> int:
    """五虎遁: the stem of the 寅 month in a year with stem `year_stem`."""
    return (2 * _require_stem(year_stem) + 2) % STEM_COUNT


def month_ganzhi(year_stem: int, month_branch: int) -> GanZhi:
    """The month pillar: 五虎遁 from the 立春-year stem, forward by branch."""
    branch = _require_branch(month_branch)
    steps = (branch - _YIN_BRANCH) % BRANCH_COUNT
    return ganzhi_of((yin_month_stem(year_stem) + steps) % STEM_COUNT, branch)


def day_ganzhi(civil: date) -> GanZhi:
    """The day pillar of a civil date, counted from 1949-10-01 = 甲子 (FR-017)."""
    days = (civil - DAY_PILLAR_ANCHOR_DATE).days
    return GanZhi.from_index((_DAY_ANCHOR_INDEX + days) % CYCLE)


def zi_hour_stem(day_stem: int) -> int:
    """五鼠遁: the stem of the 子 hour on a day with stem `day_stem`."""
    return (2 * _require_stem(day_stem)) % STEM_COUNT


def hour_ganzhi(day_stem: int, hour_branch: int) -> GanZhi:
    """The hour pillar: 五鼠遁 from the stem of the hour-stem day, forward by branch."""
    branch = _require_branch(hour_branch)
    return ganzhi_of((zi_hour_stem(day_stem) + branch) % STEM_COUNT, branch)
