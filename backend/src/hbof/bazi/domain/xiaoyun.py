"""Yearly Xiaoyun of the childhood years (T266).

FR-082; research R-35; data-model §2.35; material §15.5.
"""

from __future__ import annotations

from collections.abc import Sequence

from hbof.bazi.domain.codes import AttributionKind, DayunDirection
from hbof.bazi.domain.models import LiunianEntry, XiaoyunYear
from hbof.bazi.domain.tables.ten_gods import ten_god
from hbof.calendar import GanZhi, ganzhi_offset


def build_xiaoyun(
    *,
    hour: GanZhi,
    day_stem: int,
    direction: DayunDirection,
    liunian: Sequence[LiunianEntry],
) -> tuple[XiaoyunYear, ...]:
    """One pillar a year from virtual age 1, which is the one next to the hour pillar.

    A year is listed when any part of it may precede the first jiaoyun. The outputs
    must not feed any other field (FR-084).
    """
    step = 1 if direction is DayunDirection.FORWARD else -1
    years: list[XiaoyunYear] = []
    for entry in liunian:
        if entry.virtual_age < 1 or not _may_be_childhood(entry):
            continue
        ganzhi = ganzhi_offset(hour, step * entry.virtual_age)
        years.append(
            XiaoyunYear(
                year=entry.year,
                virtual_age=entry.virtual_age,
                ganzhi=ganzhi,
                stem_ten_god=ten_god(day_stem, ganzhi.stem),
            )
        )
    return tuple(years)


def _may_be_childhood(entry: LiunianEntry) -> bool:
    return any(
        item.attribution.kind is AttributionKind.CHILDHOOD
        for segment in entry.segments
        for item in segment.attributions
    )
