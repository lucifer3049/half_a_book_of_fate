"""Twelve growth stages, fire-earth or water-earth (BaZi material §9, FR-010)."""

from types import MappingProxyType

from hbof.bazi.domain.codes import EarthGrowth, GrowthStage

# §9 lists branches in GrowthStage order (CHANGSHENG through YANG).
# Fire and earth share the same two rows.
_YANG_FIRE = (2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 0, 1)
_YIN_FIRE = (9, 8, 7, 6, 5, 4, 3, 2, 1, 0, 11, 10)
_BRANCHES_BY_STAGE = (
    (11, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10),
    (6, 5, 4, 3, 2, 1, 0, 11, 10, 9, 8, 7),
    _YANG_FIRE,
    _YIN_FIRE,
    _YANG_FIRE,
    _YIN_FIRE,
    (5, 6, 7, 8, 9, 10, 11, 0, 1, 2, 3, 4),
    (0, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1),
    (8, 9, 10, 11, 0, 1, 2, 3, 4, 5, 6, 7),
    (3, 2, 1, 0, 11, 10, 9, 8, 7, 6, 5, 4),
)

# §9 water-earth text: 戊 長生申 … 養未 (forward), 己 長生卯 … 養辰 (backward).
# Only the 戊 and 己 rows change; the other eight stems keep the §9 table.
_WATER_EARTH_BRANCHES_BY_STAGE = (
    *_BRANCHES_BY_STAGE[:4],
    (8, 9, 10, 11, 0, 1, 2, 3, 4, 5, 6, 7),
    (3, 2, 1, 0, 11, 10, 9, 8, 7, 6, 5, 4),
    *_BRANCHES_BY_STAGE[6:],
)

_ROWS = MappingProxyType(
    {
        EarthGrowth.FIRE_EARTH: _BRANCHES_BY_STAGE,
        EarthGrowth.WATER_EARTH: _WATER_EARTH_BRANCHES_BY_STAGE,
    }
)

_GROWTH = MappingProxyType(
    {
        (earth_growth, stem, branch): stage
        for earth_growth, rows in _ROWS.items()
        for stem, branches in enumerate(rows)
        for branch, stage in zip(branches, GrowthStage, strict=True)
    }
)


def growth_stage(stem: int, branch: int, earth_growth: EarthGrowth) -> GrowthStage:
    """Return the stage of the stem at the given branch under `earth_growth`."""
    return _GROWTH[earth_growth, stem, branch]
