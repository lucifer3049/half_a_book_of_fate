"""Twelve growth stages, fire and earth together (BaZi material §9, FR-010)."""

from types import MappingProxyType

from hbof.bazi.domain.codes import GrowthStage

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

_GROWTH = MappingProxyType(
    {
        (stem, branch): stage
        for stem, branches in enumerate(_BRANCHES_BY_STAGE)
        for branch, stage in zip(branches, GrowthStage, strict=True)
    }
)


def growth_stage(stem: int, branch: int) -> GrowthStage:
    """Return the stage of the stem at the given branch."""
    return _GROWTH[stem, branch]
