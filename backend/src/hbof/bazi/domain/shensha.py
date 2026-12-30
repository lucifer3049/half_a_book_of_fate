"""Shensha hits, self-seat flags and settings switches (tasks T071).

FR-019–FR-024, FR-040, FR-044, FR-087, FR-093; data-model §1.8, §2.15; SPEC-003.

Every hit and flag carries codes only: rule code, lookup basis and basis pillar, the
looked-up targets, the pillar found, source groups, method version and note codes
(FR-044). No auspicious/inauspicious, strength or favourability labels (FR-024).

Self-seat rule (FR-019): rules that look up from a branch or pillar and skip the basis
pillar flag a target that lands on the basis pillar itself; with
`shensha_self_seat=include` that pillar is also listed as a hit marked `is_self_seat`.
Day-stem and day-pillar rules treat the day pillar as an ordinary hit.

Output order (FR-043): hits by `ShenshaCode` order then pillar order; flags by code,
basis pillar, then source group. Finds of one code on one pillar merge into one hit
(year and day both, Tongzi two grounds); the first ground supplies `basis`,
`basis_position` and `target`, and the note codes of all grounds are listed once each.

Settings alternatives (§6.7; tasks T106b, FR-040): `yangren_method` picks the Yangren
table (rule code suffix `LU_NEXT`, `DIWANG` or `YANG_STEM_ONLY`; yin stems have no
Yangren under yang-stem-only); `sanhe_shensha_basis` picks which source groups look up
the Sanhe family, Liue and Zaisha (rule codes unchanged); `tiande_zhongyue=not_taken`
looks up no Tiande in the four zhongyue months (no hit, no flag). Every setting is read
as given; there is no fallback to the default. Feiren follows `yangren_method`.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from hbof.bazi.domain.codes import (
    LabelCode,
    PillarPosition,
    SanheShenshaBasis,
    ShenshaBasis,
    ShenshaCode,
    ShenshaMethodVersion,
    ShenshaNoteCode,
    ShenshaSelfSeat,
    ShenshaSet,
    SourceGroup,
    TiandeZhongyue,
    TongziSha,
    XuerenMethod,
    XuetangMethod,
    YangrenMethod,
)
from hbof.bazi.domain.models import (
    BaziRuleSettings,
    SelfSeatFlag,
    ShenshaGround,
    ShenshaHit,
    ShenshaResult,
    ShenshaTarget,
)
from hbof.bazi.domain.pillars import build_void
from hbof.bazi.domain.tables import shensha as table
from hbof.bazi.domain.tables.nayin import nayin
from hbof.calendar import GanZhi

YEAR, MONTH, DAY, HOUR = (
    PillarPosition.YEAR,
    PillarPosition.MONTH,
    PillarPosition.DAY,
    PillarPosition.HOUR,
)
_ALL_POSITIONS: Final = (YEAR, MONTH, DAY, HOUR)
_POSITION_ORDER: Final = {position: i for i, position in enumerate(PillarPosition)}
_CODE_ORDER: Final = {code: i for i, code in enumerate(ShenshaCode)}
_GROUP_ORDER: Final = {group: i for i, group in enumerate(SourceGroup)}
_NOTE_ORDER: Final = {note: i for i, note in enumerate(ShenshaNoteCode)}

_CORE_CODES: Final = frozenset(
    {
        ShenshaCode.TIANYI_GUIREN,
        ShenshaCode.WENCHANG_GUIREN,
        ShenshaCode.LUSHEN,
        ShenshaCode.YANGREN,
        ShenshaCode.JINYU,
        ShenshaCode.GUOYIN_GUIREN,
        ShenshaCode.YIMA,
        ShenshaCode.TAOHUA,
        ShenshaCode.HUAGAI,
        ShenshaCode.JIANGXING,
        ShenshaCode.JIESHA,
        ShenshaCode.WANGSHEN,
        ShenshaCode.HONGLUAN,
        ShenshaCode.TIANXI,
        ShenshaCode.GUCHEN,
        ShenshaCode.GUASU,
        ShenshaCode.TIANDE_GUIREN,
        ShenshaCode.YUEDE_GUIREN,
        ShenshaCode.TIANYI_DOCTOR,
        ShenshaCode.KUIGANG,
    }
)
_DAY_STEM_TABLE_CODES: Final = (
    ShenshaCode.TIANYI_GUIREN,
    ShenshaCode.WENCHANG_GUIREN,
    ShenshaCode.LUSHEN,
    ShenshaCode.YANGREN,
    ShenshaCode.JINYU,
    ShenshaCode.GUOYIN_GUIREN,
)
_YEAR_BRANCH_CORE_CODES: Final = (
    ShenshaCode.HONGLUAN,
    ShenshaCode.TIANXI,
    ShenshaCode.GUCHEN,
    ShenshaCode.GUASU,
)
_YEAR_BRANCH_EXTENDED_CODES: Final = (
    ShenshaCode.SANGMEN,
    ShenshaCode.DIAOKE,
    ShenshaCode.PIMA,
)
_DAY_STEM_HIT_CODES: Final = frozenset(
    {ShenshaCode.TIANDE_GUIREN, ShenshaCode.YUEDE_GUIREN}
)
_TONGZI_SCOPE: Final = (DAY, HOUR)
_YANGREN_VARIANT: Final = {
    YangrenMethod.LU_NEXT: "LU_NEXT",
    YangrenMethod.DIWANG: "DIWANG",
    YangrenMethod.YANG_STEM_ONLY: "YANG_STEM_ONLY",
}
_SANHE_GROUPS: Final = {
    SanheShenshaBasis.YEAR_AND_DAY: frozenset(
        {SourceGroup.YEAR_BRANCH_GROUP, SourceGroup.DAY_BRANCH_GROUP}
    ),
    SanheShenshaBasis.YEAR_ONLY: frozenset({SourceGroup.YEAR_BRANCH_GROUP}),
    SanheShenshaBasis.DAY_ONLY: frozenset({SourceGroup.DAY_BRANCH_GROUP}),
}


def _rule_code(code: ShenshaCode, variant: str | None = None) -> str:
    base = f"SHENSHA_{code.value.upper()}"
    return base if variant is None else f"{base}_{variant}"


def _set_of(code: ShenshaCode) -> ShenshaSet:
    return ShenshaSet.CORE if code in _CORE_CODES else ShenshaSet.EXTENDED


def _branches(*branches: int) -> ShenshaTarget:
    return ShenshaTarget(stems=(), branches=branches, ganzhi_indices=())


def _stems(*stems: int) -> ShenshaTarget:
    return ShenshaTarget(stems=stems, branches=(), ganzhi_indices=())


def _ganzhi(index: int) -> ShenshaTarget:
    return ShenshaTarget(stems=(), branches=(), ganzhi_indices=(index,))


def _matches(target: ShenshaTarget, pillar: GanZhi) -> bool:
    """Whole pillar if the target names pillars, else stem, else branch."""
    if target.ganzhi_indices:
        return pillar.index in target.ganzhi_indices
    if target.stems:
        return pillar.stem in target.stems
    return pillar.branch in target.branches


@dataclass(frozen=True, slots=True)
class _Rule:
    """One lookup: the basis, the target searched for, and its labels."""

    code: ShenshaCode
    basis: ShenshaBasis
    basis_position: PillarPosition
    target: ShenshaTarget
    rule_code: str
    excludes_basis: bool = False
    scope: tuple[PillarPosition, ...] = _ALL_POSITIONS
    source_group: SourceGroup | None = None
    method_version: ShenshaMethodVersion | None = None
    note_codes: tuple[ShenshaNoteCode, ...] = ()
    # The notes belong to hits on this branch only; `None`: to every hit.
    noted_branch: int | None = None


@dataclass(frozen=True, slots=True)
class _Found:
    rule: _Rule
    position: PillarPosition
    is_self_seat: bool
    note_codes: tuple[ShenshaNoteCode, ...]


class _Collector:
    def __init__(
        self,
        pillars: dict[PillarPosition, GanZhi | None],
        include_self_seat: bool,
    ) -> None:
        self._pillars = pillars
        self._include_self_seat = include_self_seat
        self._found: list[_Found] = []
        self._flags: list[SelfSeatFlag] = []

    def apply(self, rule: _Rule) -> None:
        for position in rule.scope:
            pillar = self._pillars[position]
            if pillar is None or not _matches(rule.target, pillar):
                continue
            is_noted = rule.noted_branch in (None, pillar.branch)
            notes = rule.note_codes if is_noted else ()
            if rule.excludes_basis and position is rule.basis_position:
                self._flags.append(
                    SelfSeatFlag(
                        code=rule.code,
                        set=_set_of(rule.code),
                        basis_position=position,
                        source_group=rule.source_group,
                        method_version=rule.method_version,
                        rule_code=rule.rule_code,
                    )
                )
                if self._include_self_seat:
                    self._found.append(_Found(rule, position, True, notes))
                continue
            self._found.append(_Found(rule, position, False, notes))

    def hits(self) -> tuple[ShenshaHit, ...]:
        merged: dict[tuple[ShenshaCode, PillarPosition], list[_Found]] = {}
        for found in self._found:
            merged.setdefault((found.rule.code, found.position), []).append(found)
        hits = [_merge(founds) for founds in merged.values()]
        hits.sort(key=lambda h: (_CODE_ORDER[h.code], _POSITION_ORDER[h.position]))
        return tuple(hits)

    def flags(self) -> tuple[SelfSeatFlag, ...]:
        def key(flag: SelfSeatFlag) -> tuple[int, int, int]:
            group = flag.source_group
            return (
                _CODE_ORDER[flag.code],
                _POSITION_ORDER[flag.basis_position],
                -1 if group is None else _GROUP_ORDER[group],
            )

        return tuple(sorted(self._flags, key=key))


def _merge(founds: list[_Found]) -> ShenshaHit:
    first = founds[0].rule
    position = founds[0].position
    source_groups = tuple(
        f.rule.source_group for f in founds if f.rule.source_group is not None
    )
    notes = {note for f in founds for note in f.note_codes}
    return ShenshaHit(
        code=first.code,
        set=_set_of(first.code),
        basis=first.basis,
        basis_position=first.basis_position,
        source_groups=source_groups,
        year_day_both=len(source_groups) > 1,
        method_version=first.method_version,
        target=first.target,
        position=position,
        grounds=tuple(ShenshaGround(f.rule.basis, f.rule.target) for f in founds),
        is_self_seat=any(f.is_self_seat for f in founds),
        is_day_stem_hit=(
            first.code in _DAY_STEM_HIT_CODES
            and bool(first.target.stems)
            and position is DAY
        ),
        note_codes=tuple(sorted(notes, key=_NOTE_ORDER.__getitem__)),
        rule_code=first.rule_code,
    )


# --- Core set (§11.1; FR-019) --------------------------------------------------------


def _day_stem_core_rules(day: GanZhi, yangren_method: YangrenMethod) -> list[_Rule]:
    rules: list[_Rule] = []
    for code in _DAY_STEM_TABLE_CODES:
        if code is ShenshaCode.YANGREN:
            targets = table.YANGREN_TARGETS[yangren_method][day.stem]
            variant: str | None = _YANGREN_VARIANT[yangren_method]
        else:
            targets = table.DAY_STEM_BRANCH_TARGETS[code][day.stem]
            variant = None
        if not targets:  # yang-stem-only: a yin day stem has no Yangren
            continue
        rules.append(
            _Rule(
                code=code,
                basis=ShenshaBasis.DAY_STEM,
                basis_position=DAY,
                target=_branches(*targets),
                rule_code=_rule_code(code, variant),
            )
        )
    return rules


def _sanhe_rules(
    pillar: GanZhi,
    basis: ShenshaBasis,
    basis_position: PillarPosition,
    group: SourceGroup,
) -> list[_Rule]:
    sanhe_group = table.SANHE_GROUP[pillar.branch]
    return [
        _Rule(
            code=code,
            basis=basis,
            basis_position=basis_position,
            target=_branches(targets[sanhe_group]),
            rule_code=_rule_code(code),
            excludes_basis=True,
            source_group=group,
        )
        for code, targets in table.SANHE_TARGETS.items()
    ]


def _year_branch_rules(year: GanZhi, codes: tuple[ShenshaCode, ...]) -> list[_Rule]:
    return [
        _Rule(
            code=code,
            basis=ShenshaBasis.YEAR_BRANCH,
            basis_position=YEAR,
            target=_branches(table.YEAR_BRANCH_TARGETS[code][year.branch]),
            rule_code=_rule_code(code),
            excludes_basis=True,
            note_codes=(
                (ShenshaNoteCode.PIMA_NO_CLASSICAL_SOURCE,)
                if code is ShenshaCode.PIMA
                else ()
            ),
        )
        for code in codes
    ]


def _tiande_rule(month: GanZhi, zhongyue: TiandeZhongyue) -> _Rule | None:
    """Stem target outside the zhongyue months; there `tiande_zhongyue` decides."""
    if month.branch in table.TIANDE_STEM:
        return _Rule(
            code=ShenshaCode.TIANDE_GUIREN,
            basis=ShenshaBasis.MONTH_BRANCH,
            basis_position=MONTH,
            target=_stems(table.TIANDE_STEM[month.branch]),
            rule_code=_rule_code(ShenshaCode.TIANDE_GUIREN),
        )
    match zhongyue:
        case TiandeZhongyue.SWAP_BRANCH:
            return _Rule(
                code=ShenshaCode.TIANDE_GUIREN,
                basis=ShenshaBasis.MONTH_BRANCH,
                basis_position=MONTH,
                target=_branches(table.TIANDE_ZHONGYUE_SWAP_BRANCH[month.branch]),
                rule_code=_rule_code(ShenshaCode.TIANDE_GUIREN, "SWAP_BRANCH"),
            )
        case TiandeZhongyue.NOT_TAKEN:
            return None


def _month_core_rules(month: GanZhi, zhongyue: TiandeZhongyue) -> list[_Rule]:
    basis = ShenshaBasis.MONTH_BRANCH
    tiande = _tiande_rule(month, zhongyue)
    return [
        *([] if tiande is None else [tiande]),
        _Rule(
            code=ShenshaCode.YUEDE_GUIREN,
            basis=basis,
            basis_position=MONTH,
            target=_stems(table.YUEDE[month.branch]),
            rule_code=_rule_code(ShenshaCode.YUEDE_GUIREN),
        ),
        _Rule(
            code=ShenshaCode.TIANYI_DOCTOR,
            basis=basis,
            basis_position=MONTH,
            target=_branches(table.TIANYI_DOCTOR[month.branch]),
            rule_code=_rule_code(ShenshaCode.TIANYI_DOCTOR),
            excludes_basis=True,
        ),
    ]


def _day_pillar_rules(day: GanZhi, codes: tuple[ShenshaCode, ...]) -> list[_Rule]:
    return [
        _Rule(
            code=code,
            basis=ShenshaBasis.DAY_PILLAR,
            basis_position=DAY,
            target=_ganzhi(day.index),
            rule_code=_rule_code(code),
            scope=(DAY,),
        )
        for code in codes
        if day.index in table.DAY_PILLAR_SETS[code]
    ]


def _core_rules(
    pillars: dict[PillarPosition, GanZhi | None], settings: BaziRuleSettings
) -> list[_Rule]:
    year, month, day = pillars[YEAR], pillars[MONTH], pillars[DAY]
    sanhe_groups = _SANHE_GROUPS[settings.sanhe_shensha_basis]
    rules: list[_Rule] = []
    if day is not None:
        rules += _day_stem_core_rules(day, settings.yangren_method)
    if year is not None and SourceGroup.YEAR_BRANCH_GROUP in sanhe_groups:
        rules += _sanhe_rules(
            year, ShenshaBasis.YEAR_BRANCH, YEAR, SourceGroup.YEAR_BRANCH_GROUP
        )
    if day is not None and SourceGroup.DAY_BRANCH_GROUP in sanhe_groups:
        rules += _sanhe_rules(
            day, ShenshaBasis.DAY_BRANCH, DAY, SourceGroup.DAY_BRANCH_GROUP
        )
    if year is not None:
        rules += _year_branch_rules(year, _YEAR_BRANCH_CORE_CODES)
    if month is not None:
        rules += _month_core_rules(month, settings.tiande_zhongyue)
    if day is not None:
        rules += _day_pillar_rules(day, (ShenshaCode.KUIGANG,))
    return rules


# --- Extended set (§11.4; FR-020–FR-023) ---------------------------------------------


def _day_stem_xuetang_ciguan(day: GanZhi, method: XuetangMethod) -> list[_Rule]:
    basis = ShenshaBasis.DAY_STEM
    if method is XuetangMethod.ZIPING:
        xuetang = _Rule(
            code=ShenshaCode.XUETANG,
            basis=basis,
            basis_position=DAY,
            target=_branches(
                *table.DAY_STEM_BRANCH_TARGETS[ShenshaCode.XUETANG][day.stem]
            ),
            rule_code=_rule_code(ShenshaCode.XUETANG, "ZIPING"),
            method_version=ShenshaMethodVersion.ZIPING,
        )
    else:
        xuetang = _Rule(
            code=ShenshaCode.XUETANG,
            basis=basis,
            basis_position=DAY,
            target=_ganzhi(table.XUETANG_WHOLE_PILLAR[day.stem]),
            rule_code=_rule_code(ShenshaCode.XUETANG, "WHOLE_PILLAR"),
            method_version=ShenshaMethodVersion.WHOLE_PILLAR,
        )
    # Ciguan pairs with the whole-pillar table for both Ziping and whole-pillar Xuetang.
    ciguan = _Rule(
        code=ShenshaCode.CIGUAN,
        basis=basis,
        basis_position=DAY,
        target=_ganzhi(table.CIGUAN_WHOLE_PILLAR[day.stem]),
        rule_code=_rule_code(ShenshaCode.CIGUAN, "WHOLE_PILLAR"),
        method_version=ShenshaMethodVersion.WHOLE_PILLAR,
    )
    return [xuetang, ciguan]


def _nayin_xuetang_ciguan(year: GanZhi) -> list[_Rule]:
    element = nayin(year).element
    return [
        _Rule(
            code=code,
            basis=ShenshaBasis.YEAR_NAYIN,
            basis_position=YEAR,
            target=_ganzhi(by_element[element]),
            rule_code=_rule_code(code, "NAYIN"),
            excludes_basis=True,
            method_version=ShenshaMethodVersion.NAYIN,
        )
        for code, by_element in (
            (ShenshaCode.XUETANG, table.XUETANG_NAYIN),
            (ShenshaCode.CIGUAN, table.CIGUAN_NAYIN),
        )
    ]


def _xueren_rule(
    method: XuerenMethod, year: GanZhi | None, month: GanZhi | None
) -> _Rule | None:
    if method is XuerenMethod.MONTH_BRANCH_COMMON:
        if month is None:
            return None
        return _Rule(
            code=ShenshaCode.XUEREN,
            basis=ShenshaBasis.MONTH_BRANCH,
            basis_position=MONTH,
            target=_branches(table.XUEREN_MONTH_BRANCH[month.branch]),
            rule_code=_rule_code(ShenshaCode.XUEREN, "MONTH_BRANCH_COMMON"),
            excludes_basis=True,
            method_version=ShenshaMethodVersion.MONTH_BRANCH_COMMON,
            note_codes=(ShenshaNoteCode.XUEREN_QIANJIN_BLOOD_TABOO,),
        )
    if year is None:
        return None
    return _Rule(
        code=ShenshaCode.XUEREN,
        basis=ShenshaBasis.YEAR_BRANCH,
        basis_position=YEAR,
        target=_branches(table.XUEREN_YEAR_BRANCH[year.branch]),
        rule_code=_rule_code(ShenshaCode.XUEREN, "YEAR_BRANCH_XINGXUE"),
        excludes_basis=True,
        method_version=ShenshaMethodVersion.YEAR_BRANCH_XINGXUE,
        note_codes=(ShenshaNoteCode.XUEREN_XINGXUE_DAQUAN_VOL3,),
    )


def _tongzi_rules(year: GanZhi | None, month: GanZhi | None) -> list[_Rule]:
    """Season ground first, then year-Nayin ground; both look at day and hour."""
    grounds: list[tuple[ShenshaBasis, PillarPosition, tuple[int, ...]]] = []
    if month is not None:
        grounds.append(
            (ShenshaBasis.MONTH_SEASON, MONTH, table.TONGZI_SEASON[month.branch])
        )
    if year is not None:
        grounds.append(
            (ShenshaBasis.YEAR_NAYIN, YEAR, table.TONGZI_NAYIN[nayin(year).element])
        )
    return [
        _Rule(
            code=ShenshaCode.TONGZI_SHA,
            basis=basis,
            basis_position=basis_position,
            target=_branches(*branches),
            rule_code=_rule_code(ShenshaCode.TONGZI_SHA),
            scope=_TONGZI_SCOPE,
            note_codes=(ShenshaNoteCode.TONGZI_FOLK_NO_CLASSICAL_SOURCE,),
        )
        for basis, basis_position, branches in grounds
    ]


def _tianguan_notes(stem: int) -> tuple[ShenshaNoteCode, ...]:
    if stem in table.TIANGUAN_CLASSICAL_NOTED_STEMS:
        return (ShenshaNoteCode.TIANGUAN_CLASSICAL_TABLE,)
    if stem == table.TIANGUAN_ALT_CHOU_NOTED_STEM:
        return (ShenshaNoteCode.TIANGUAN_WU_ALT_CHOU,)
    return ()


def _year_and_day_stem_rules(year: GanZhi | None, day: GanZhi | None) -> list[_Rule]:
    """Fuxing, Taiji and Tianguan: always from both stems, the year first (FR-087)."""
    sides = (
        (year, ShenshaBasis.YEAR_STEM, YEAR, SourceGroup.YEAR_STEM_GROUP),
        (day, ShenshaBasis.DAY_STEM, DAY, SourceGroup.DAY_STEM_GROUP),
    )
    rules: list[_Rule] = []
    for pillar, basis, basis_position, group in sides:
        if pillar is None:
            continue
        for code, targets in table.YEAR_AND_DAY_STEM_TARGETS.items():
            notes: tuple[ShenshaNoteCode, ...] = ()
            noted_branch: int | None = None
            if code is ShenshaCode.TIANGUAN_GUIREN:
                notes = _tianguan_notes(pillar.stem)
            elif (
                code is ShenshaCode.FUXING_GUIREN
                and pillar.stem in table.FUXING_NOTED_STEMS
            ):
                notes = (ShenshaNoteCode.FUXING_MAO_COMMON_TABLE,)
                noted_branch = table.FUXING_NOTED_BRANCH
            rules.append(
                _Rule(
                    code=code,
                    basis=basis,
                    basis_position=basis_position,
                    target=_branches(*targets[pillar.stem]),
                    rule_code=_rule_code(code),
                    source_group=group,
                    note_codes=notes,
                    noted_branch=noted_branch,
                )
            )
    return rules


def _dexiu_rule(month: GanZhi) -> _Rule:
    """The four pillar stems, not the hidden stems."""
    group = table.SANHE_GROUP[month.branch]
    return _Rule(
        code=ShenshaCode.DEXIU_GUIREN,
        basis=ShenshaBasis.MONTH_BRANCH,
        basis_position=MONTH,
        target=_stems(*table.DEXIU_STEMS_BY_SANHE_GROUP[group]),
        rule_code=_rule_code(ShenshaCode.DEXIU_GUIREN),
    )


def _day_stem_feiren_hongyan(day: GanZhi, yangren_method: YangrenMethod) -> list[_Rule]:
    rules = [
        _Rule(
            code=ShenshaCode.HONGYAN_SHA,
            basis=ShenshaBasis.DAY_STEM,
            basis_position=DAY,
            target=_branches(table.HONGYAN_TARGETS[day.stem]),
            rule_code=_rule_code(ShenshaCode.HONGYAN_SHA),
            note_codes=(
                (ShenshaNoteCode.HONGYAN_YI_ALT_SHEN,)
                if day.stem == table.HONGYAN_NOTED_STEM
                else ()
            ),
        )
    ]
    # Feiren is the clash of the Yangren branch in use; no Yangren, no Feiren.
    yangren = table.YANGREN_TARGETS[yangren_method][day.stem]
    if yangren:
        rules.append(
            _Rule(
                code=ShenshaCode.FEIREN,
                basis=ShenshaBasis.DAY_STEM,
                basis_position=DAY,
                target=_branches(*((branch + 6) % 12 for branch in yangren)),
                rule_code=_rule_code(
                    ShenshaCode.FEIREN, _YANGREN_VARIANT[yangren_method]
                ),
            )
        )
    return rules


def _liujia_kongwang_rules(
    pillars: dict[PillarPosition, GanZhi | None],
) -> list[_Rule]:
    """The day-xun void hits of the chart, given again as a Shensha (FR-087)."""
    day_xun = build_void(
        year=pillars[YEAR], month=pillars[MONTH], day=pillars[DAY], hour=pillars[HOUR]
    ).day_xun
    if day_xun is None:
        return []
    return [
        _Rule(
            code=ShenshaCode.LIUJIA_KONGWANG,
            basis=ShenshaBasis.DAY_PILLAR,
            basis_position=DAY,
            target=_branches(*day_xun.void_branches),
            rule_code=_rule_code(ShenshaCode.LIUJIA_KONGWANG),
            scope=day_xun.hit_positions,
        )
    ]


def _goujiao_rule(year: GanZhi) -> _Rule:
    return _Rule(
        code=ShenshaCode.GOUJIAO_SHA,
        basis=ShenshaBasis.YEAR_BRANCH,
        basis_position=YEAR,
        target=_branches(*table.GOUJIAO_TARGETS[year.branch]),
        rule_code=_rule_code(ShenshaCode.GOUJIAO_SHA),
        excludes_basis=True,
    )


def _liue_zaisha_rules(
    year: GanZhi | None, day: GanZhi | None, sanhe_basis: SanheShenshaBasis
) -> list[_Rule]:
    """Looked up like the Sanhe family of the core set, from the same source groups."""
    sides = (
        (year, ShenshaBasis.YEAR_BRANCH, YEAR, SourceGroup.YEAR_BRANCH_GROUP),
        (day, ShenshaBasis.DAY_BRANCH, DAY, SourceGroup.DAY_BRANCH_GROUP),
    )
    return [
        _Rule(
            code=code,
            basis=basis,
            basis_position=basis_position,
            target=_branches(targets[table.SANHE_GROUP[pillar.branch]]),
            rule_code=_rule_code(code),
            excludes_basis=True,
            source_group=group,
        )
        for pillar, basis, basis_position, group in sides
        if pillar is not None and group in _SANHE_GROUPS[sanhe_basis]
        for code, targets in (
            (ShenshaCode.LIUE, table.LIUE_TARGETS),
            (ShenshaCode.ZAISHA, table.ZAISHA_TARGETS),
        )
    ]


def _extended_rules(
    pillars: dict[PillarPosition, GanZhi | None], settings: BaziRuleSettings
) -> list[_Rule]:
    year, month, day = pillars[YEAR], pillars[MONTH], pillars[DAY]
    rules: list[_Rule] = []
    if settings.xuetang_method is XuetangMethod.NAYIN:
        if year is not None:
            rules += _nayin_xuetang_ciguan(year)
    elif day is not None:
        rules += _day_stem_xuetang_ciguan(day, settings.xuetang_method)
    if day is not None:
        rules += _day_pillar_rules(
            day,
            (
                ShenshaCode.YINYANG_CHACUO,
                ShenshaCode.SHIE_DABAI,
                ShenshaCode.BAZHUAN_RI,
            ),
        )
        rules += _day_stem_feiren_hongyan(day, settings.yangren_method)
        rules.append(
            _Rule(
                code=ShenshaCode.LIUXIA,
                basis=ShenshaBasis.DAY_STEM,
                basis_position=DAY,
                target=_branches(
                    *table.DAY_STEM_BRANCH_TARGETS[ShenshaCode.LIUXIA][day.stem]
                ),
                rule_code=_rule_code(ShenshaCode.LIUXIA),
                note_codes=(
                    (ShenshaNoteCode.LIUXIA_XIN_SIKU_YIN,)
                    if day.stem == table.LIUXIA_NOTED_STEM
                    else ()
                ),
            )
        )
    xueren = _xueren_rule(settings.xueren_method, year, month)
    if xueren is not None:
        rules.append(xueren)
    if year is not None:
        rules += _year_branch_rules(year, _YEAR_BRANCH_EXTENDED_CODES)
        rules.append(_goujiao_rule(year))
    if month is not None:
        rules.append(_dexiu_rule(month))
    rules += _year_and_day_stem_rules(year, day)
    rules += _liujia_kongwang_rules(pillars)
    rules += _liue_zaisha_rules(year, day, settings.sanhe_shensha_basis)
    if settings.tongzi_sha is TongziSha.ON:
        rules += _tongzi_rules(year, month)
    return rules


def build_shensha(
    *,
    year: GanZhi | None,
    month: GanZhi | None,
    day: GanZhi | None,
    hour: GanZhi | None,
    settings: BaziRuleSettings,
) -> ShenshaResult:
    """Core set always; extended set only when `shensha_set=extended` (FR-019–FR-023).

    Undetermined pillars (`None`) are neither a basis nor a target; they are listed in
    `undetermined_positions`.
    """
    pillars: dict[PillarPosition, GanZhi | None] = {
        YEAR: year,
        MONTH: month,
        DAY: day,
        HOUR: hour,
    }
    collector = _Collector(
        pillars, settings.shensha_self_seat is ShenshaSelfSeat.INCLUDE
    )
    rules = _core_rules(pillars, settings)
    if settings.shensha_set is ShenshaSet.EXTENDED:
        rules += _extended_rules(pillars, settings)
    for rule in rules:
        collector.apply(rule)
    return ShenshaResult(
        set=settings.shensha_set,
        basis_positions=tuple(p for p in _ALL_POSITIONS if pillars[p] is not None),
        undetermined_positions=tuple(p for p in _ALL_POSITIONS if pillars[p] is None),
        hits=collector.hits(),
        self_seat_flags=collector.flags(),
        label_code=LabelCode.TRADITIONAL_TERM,
    )
