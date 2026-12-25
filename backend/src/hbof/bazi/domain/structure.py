"""Natal chart structure (T067, FR-013–015, FR-044, data-model §2.9–10, §2.12)."""

from decimal import Decimal
from typing import Final

from hbof.bazi.domain.codes import (
    LabelCode,
    PillarPosition,
    QiPosition,
    RootStrength,
    TenGod,
)
from hbof.bazi.domain.models import (
    BaziEvidence,
    DayMasterRoots,
    ElementScore,
    EvidenceValue,
    FiveElementDistribution,
    HiddenStem,
    Percent,
    PillarDetail,
    Pillars,
    RootItem,
    TenGodCounts,
    TenGodStatus,
)
from hbof.bazi.domain.tables.ten_gods import ten_god

_STEM_TENTHS: Final = 10
_SCORE_UNITS: Final = 20
_STEM_TWENTIETHS: Final = 10 * _SCORE_UNITS
_MONTH_RATIO: Final = (3, 2)


def _known(pillars: Pillars) -> tuple[PillarDetail, ...]:
    return tuple(
        p
        for p in (pillars.year, pillars.month, pillars.day, pillars.hour)
        if p is not None
    )


def _evidence(
    rule_code: str, pillars: tuple[PillarDetail, ...], **values: EvidenceValue
) -> BaziEvidence:
    return BaziEvidence(
        rule_code=rule_code,
        positions=tuple(p.position for p in pillars),
        stems=tuple(p.ganzhi.stem for p in pillars),
        branches=tuple(p.ganzhi.branch for p in pillars),
        values=values,
    )


def _weight_tenths(hidden: HiddenStem) -> int:
    # Recover the exact §4.1 units from the pillar without repeating its lookup.
    numerator, denominator = hidden.weight.as_integer_ratio()
    return numerator * 10 // denominator


def _roots(pillars: tuple[PillarDetail, ...], element: int) -> tuple[RootItem, ...]:
    return tuple(
        RootItem(
            position=p.position,
            stem=h.stem,
            qi_position=h.qi_position,
            weight=h.weight,
            strength=(
                RootStrength.STRONG
                if h.qi_position in (QiPosition.BENQI, QiPosition.ZHUANQI)
                else RootStrength.WEAK
            ),
        )
        for p in pillars
        for h in p.hidden_stems
        if h.element == element
    )


def build_day_master_roots(pillars: Pillars) -> DayMasterRoots | None:
    """Return every hidden stem of the day element, in pillar order (FR-013)."""
    if pillars.day is None:
        return None
    known = _known(pillars)
    evidence = _evidence(
        "DAY_MASTER_ROOTS_BY_ELEMENT", known, day_master=pillars.day.ganzhi.stem
    )
    return DayMasterRoots(
        basis_positions=evidence.positions,
        roots=_roots(known, pillars.day.stem_element),
        evidence=evidence,
    )


def build_ten_god_counts(pillars: Pillars) -> TenGodCounts | None:
    """Count exact Ten God occurrences, but determine roots by element (§7.2)."""
    if pillars.day is None:
        return None
    known = _known(pillars)
    day_stem = pillars.day.ganzhi.stem
    evidence = _evidence("TEN_GOD_COUNT_W_V1", known, day_master=day_stem)
    visible: dict[TenGod, list[PillarPosition]] = {god: [] for god in TenGod}
    counts = dict.fromkeys(TenGod, 0)
    tenths = dict.fromkeys(TenGod, 0)
    for pillar in known:
        if pillar.position is not PillarPosition.DAY:
            god = TenGod(pillar.stem_ten_god)
            visible[god].append(pillar.position)
            counts[god] += 1
            tenths[god] += _STEM_TENTHS
        for hidden in pillar.hidden_stems:
            if hidden.ten_god is None:
                raise ValueError("Missing hidden Ten God for a known day pillar")
            counts[hidden.ten_god] += 1
            tenths[hidden.ten_god] += _weight_tenths(hidden)

    # Both polarities share the roots even if only one occurs in the chart.
    by_element = tuple(_roots(known, element) for element in range(5))
    roots = {ten_god(day_stem, stem): by_element[stem // 2] for stem in range(10)}
    items = tuple(
        TenGodStatus(
            ten_god=god,
            weighted=Decimal(tenths[god]).scaleb(-1),
            count=counts[god],
            is_transparent=bool(visible[god]),
            transparent_positions=tuple(visible[god]),
            roots=roots[god],
            is_floating=bool(visible[god]) and not roots[god],
            # Shared roots do not show that this Ten God occurs; the count does (§7.2).
            is_hidden_only=counts[god] > 0 and not visible[god],
        )
        for god in TenGod
    )
    return TenGodCounts(
        basis_positions=evidence.positions, items=items, evidence=evidence
    )


def _percent(numerator: int, denominator: int) -> Percent:
    """Round once to tenths of a percent, preserving the original units (R-03)."""
    tenths, remainder = divmod(numerator * 1000, denominator)
    if 2 * remainder >= denominator:
        tenths += 1
    return Percent(Decimal(tenths).scaleb(-1), numerator, denominator)


def _element_score(element: int, units: int, total: int) -> ElementScore:
    share = _percent(units, total)
    return ElementScore(
        element=element,
        score=Decimal(units) / _SCORE_UNITS,
        percent=share.percent,
        numerator=share.numerator,
        denominator=share.denominator,
    )


def build_five_element_distribution(pillars: Pillars) -> FiveElementDistribution:
    """Score in twentieths, applying the month factor only to hidden stems (§12.2)."""
    known = _known(pillars)
    multiplier, divisor = _MONTH_RATIO
    scores = [0] * 5
    for pillar in known:
        scores[pillar.stem_element] += _STEM_TWENTIETHS
        for hidden in pillar.hidden_stems:
            # w × 10 points is exactly the integer weight in tenths.
            units = _weight_tenths(hidden) * _SCORE_UNITS
            if pillar.position is PillarPosition.MONTH:
                units = units * multiplier // divisor
            scores[hidden.element] += units
    total = sum(scores)
    month_multiplier = Decimal(multiplier) / divisor
    evidence = _evidence(
        "FIVE_ELEMENT_DISTRIBUTION_V1", known, month_multiplier=month_multiplier
    )
    return FiveElementDistribution(
        label_code=LabelCode.QUANTITATIVE_AID,
        basis_positions=evidence.positions,
        elements=tuple(
            _element_score(element, units, total)
            for element, units in enumerate(scores)
        ),
        total=Decimal(total) / _SCORE_UNITS,
        month_multiplier=month_multiplier,
        evidence=evidence,
    )
