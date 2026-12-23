"""Month-order Geju names and Zaqi candidates (T103; FR-025–026; §2.16–§2.17).

Precedence order (FR-025; material §14.1):
  1. Jianlu (建祿格)
  2. Yueren (月刃格, yang stems only)
  3. Yuejie (月劫格, yin stems: 乙寅、丁巳、辛申、癸亥)
  4. Zaqi (雜氣格, 辰戌丑未; Earth DM benqi-Jiecai pairs 戊丑、戊未、己辰、己戌 check
     transparent/meeting candidates first and fall back to Yuejie if none outside Bijie)
  5. Regular eight Geju by month-branch benqi or transparent zhong/yuqi (skipping Bijie)

`build_geju` assembles the section with the Cong and Huaqi rows (T141): `None` when
the day pillar is undetermined (FR-038); otherwise from the determinable pillars only
(FR-037).

Outputs language-neutral codes and traceable basis only; never computes or exposes
success/failure, clarity, candidate scores, Day Master strength, or Yongshen/Xiji
(Principle VI, FR-026, FR-045).
"""

from __future__ import annotations

from typing import Final, Literal

from hbof.bazi.domain.codes import (
    Confidence,
    GejuCategory,
    GejuExceptionCode,
    GejuName,
    LabelCode,
    PillarPosition,
    RelationType,
    TenGod,
)
from hbof.bazi.domain.cong_huaqi import cong_evaluations, huaqi_evaluations
from hbof.bazi.domain.models import (
    BaziRuleSettings,
    GejuResult,
    MonthOrderBasis,
    MonthOrderGeju,
    Pillars,
    RegularAlternative,
    ZaqiCandidate,
    ZaqiGround,
)
from hbof.bazi.domain.tables.geju import (
    JI_SI_PAIR,
    LUSHEN_BRANCH_BY_STEM,
    YANG_YANGREN_BRANCH_BY_STEM,
    YIN_YUEJIE_PAIRS,
    is_earth_dm_jiecai_zaqi,
    is_zaqi_branch,
    month_order_base_entry,
    ten_god_geju_name,
)
from hbof.bazi.domain.tables.hidden_stems import HiddenStemEntry, hidden_stems
from hbof.bazi.domain.tables.relations import all_branch_triple_relations
from hbof.bazi.domain.tables.ten_gods import ten_god

# Rule codes approved 2026-12-21; see data-model §2.27.
GEJU_JIANLU_RULE_CODE: Final[str] = "GEJU_JIANLU"
GEJU_YUEREN_RULE_CODE: Final[str] = "GEJU_YUEREN"
GEJU_YUEJIE_RULE_CODE: Final[str] = "GEJU_YUEJIE"
GEJU_ZAQI_RULE_CODE: Final[str] = "GEJU_ZAQI"
GEJU_MONTH_BENQI_RULE_CODE: Final[str] = "GEJU_MONTH_BENQI"
GEJU_TRANSPARENT_STEM_RULE_CODE: Final[str] = "GEJU_TRANSPARENT_STEM"
# FR-025–FR-027 section label codes (data-model §2.16).
GEJU_LABEL_CODES: Final[tuple[LabelCode, ...]] = (
    LabelCode.TRADITIONAL_TERM,
    LabelCode.CANDIDATE_NOT_CONCLUSION,
)

type _MeetingType = Literal[
    RelationType.BRANCH_THREE_HARMONY, RelationType.BRANCH_THREE_MEETING
]


def _visible_non_day_stems(pillars: Pillars) -> tuple[tuple[PillarPosition, int], ...]:
    """Return `(position, stem)` for present year, month, and hour pillars."""
    return tuple(
        (pos, pillar.ganzhi.stem)
        for pos, pillar in (
            (PillarPosition.YEAR, pillars.year),
            (PillarPosition.MONTH, pillars.month),
            (PillarPosition.HOUR, pillars.hour),
        )
        if pillar is not None
    )


def _transparent_positions(
    stem: int, visible_stems: tuple[tuple[PillarPosition, int], ...]
) -> tuple[PillarPosition, ...]:
    return tuple(pos for pos, s in visible_stems if s == stem)


def _month_meeting_by_element(
    pillars: Pillars, month_branch: int
) -> dict[int, ZaqiGround]:
    """Find complete three-harmony or three-meeting groups involving `month_branch`."""
    known_branches = tuple(
        (pos, pillar.ganzhi.branch)
        for pos, pillar in (
            (PillarPosition.YEAR, pillars.year),
            (PillarPosition.MONTH, pillars.month),
            (PillarPosition.DAY, pillars.day),
            (PillarPosition.HOUR, pillars.hour),
        )
        if pillar is not None
    )
    branch_set = {branch for _, branch in known_branches}

    meetings: dict[int, ZaqiGround] = {}
    for entry in all_branch_triple_relations():
        meeting_type: _MeetingType
        if entry.type is RelationType.BRANCH_THREE_HARMONY:
            meeting_type = RelationType.BRANCH_THREE_HARMONY
        elif entry.type is RelationType.BRANCH_THREE_MEETING:
            meeting_type = RelationType.BRANCH_THREE_MEETING
        else:
            continue

        if month_branch not in entry.branches:
            continue
        if not set(entry.branches) <= branch_set:
            continue
        if entry.transform_element_candidate is None:
            continue

        positions = tuple(
            pos for pos, branch in known_branches if branch in entry.branches
        )
        meetings[entry.transform_element_candidate] = ZaqiGround(
            kind="meeting",
            positions=positions,
            meeting_type=meeting_type,
            meeting_branches=entry.branches,
        )
    return meetings


def _build_zaqi_result(
    pillars: Pillars,
    day_stem: int,
    month_branch: int,
    month_hidden: tuple[HiddenStemEntry, ...],
    visible_stems: tuple[tuple[PillarPosition, int], ...],
) -> tuple[MonthOrderGeju, tuple[ZaqiCandidate, ...]]:
    """Evaluate FR-025 #4 and FR-026 for Zaqi months (辰戌丑未)."""
    meetings_by_element = _month_meeting_by_element(pillars, month_branch)
    candidates: list[ZaqiCandidate] = []

    for entry in month_hidden:
        grounds: list[ZaqiGround] = []
        t_positions = _transparent_positions(entry.stem, visible_stems)
        if t_positions:
            grounds.append(
                ZaqiGround(
                    kind="transparent",
                    positions=t_positions,
                    meeting_type=None,
                    meeting_branches=(),
                )
            )
        meeting = meetings_by_element.get(entry.stem // 2)
        if meeting is not None:
            grounds.append(meeting)

        if not grounds:
            continue

        tg = ten_god(day_stem, entry.stem)
        geju_name = ten_god_geju_name(tg)
        candidates.append(
            ZaqiCandidate(
                hidden_stem=entry.stem,
                qi_position=entry.qi_position,
                ten_god=tg,
                geju_name=geju_name,
                material_undefined_name=geju_name is None,
                grounds=tuple(grounds),
                is_provisional=False,
                confidence=Confidence.NORMAL,
            )
        )

    has_non_bijie = any(c.geju_name is not None for c in candidates)
    benqi = month_hidden[0]

    # FR-025 #4 exception: 戊丑/戊未/己辰/己戌 fall back to Yuejie without non-Bijie.
    if is_earth_dm_jiecai_zaqi(day_stem, month_branch):
        if not has_non_bijie:
            return (
                MonthOrderGeju(
                    kind="named",
                    names=(GejuName.YUEJIE_GE,),
                    category=GejuCategory.JIANLU_YUEJIE,
                    basis=MonthOrderBasis(
                        month_branch=month_branch,
                        hidden_stem=benqi.stem,
                        qi_position=benqi.qi_position,
                        transparent_positions=_transparent_positions(
                            benqi.stem, visible_stems
                        ),
                        ten_god=TenGod.JIECAI,
                        lu_ren_jie_position="jie",
                    ),
                    exception_codes=(
                        GejuExceptionCode.EARTH_DM_NO_TRANSPARENT_NO_MEETING_YUEJIE,
                    ),
                    rule_code=GEJU_YUEJIE_RULE_CODE,
                ),
                (),
            )
        exception_codes: tuple[GejuExceptionCode, ...] = (
            GejuExceptionCode.EARTH_DM_ZAQI_PRIORITY,
        )
    else:
        exception_codes = ()
        if not has_non_bijie:
            benqi_index = next(
                (i for i, c in enumerate(candidates) if c.hidden_stem == benqi.stem),
                None,
            )
            if benqi_index is not None:
                existing = candidates[benqi_index]
                candidates[benqi_index] = ZaqiCandidate(
                    hidden_stem=existing.hidden_stem,
                    qi_position=existing.qi_position,
                    ten_god=existing.ten_god,
                    geju_name=existing.geju_name,
                    material_undefined_name=existing.material_undefined_name,
                    grounds=existing.grounds,
                    is_provisional=True,
                    confidence=Confidence.LOW,
                )
            else:
                benqi_tg = ten_god(day_stem, benqi.stem)
                benqi_geju = ten_god_geju_name(benqi_tg)
                candidates.append(
                    ZaqiCandidate(
                        hidden_stem=benqi.stem,
                        qi_position=benqi.qi_position,
                        ten_god=benqi_tg,
                        geju_name=benqi_geju,
                        material_undefined_name=benqi_geju is None,
                        grounds=(),
                        is_provisional=True,
                        confidence=Confidence.LOW,
                    )
                )

    return (
        MonthOrderGeju(
            kind="zaqi",
            names=(GejuName.ZAQI_GE,),
            category=None,
            basis=MonthOrderBasis(
                month_branch=month_branch,
                hidden_stem=None,
                qi_position=None,
                transparent_positions=(),
                ten_god=None,
                lu_ren_jie_position=None,
            ),
            exception_codes=exception_codes,
            rule_code=GEJU_ZAQI_RULE_CODE,
        ),
        tuple(candidates),
    )


def _build_regular_geju(
    day_stem: int,
    month_branch: int,
    month_hidden: tuple[HiddenStemEntry, ...],
    visible_stems: tuple[tuple[PillarPosition, int], ...],
) -> MonthOrderGeju:
    """Evaluate FR-025 #5 for the regular eight Geju (benqi or transparent stems)."""
    benqi = month_hidden[0]
    benqi_tg = ten_god(day_stem, benqi.stem)
    benqi_geju = ten_god_geju_name(benqi_tg)
    if benqi_geju is None:
        raise ValueError(
            f"Unexpected Bijie benqi in regular Geju step: day_stem={day_stem}, "
            f"month_branch={month_branch}"
        )

    is_ji_si = (day_stem, month_branch) == JI_SI_PAIR
    benqi_positions = _transparent_positions(benqi.stem, visible_stems)
    if benqi_positions:
        exceptions = (GejuExceptionCode.JI_SI_ZHENGYIN,) if is_ji_si else ()
        return MonthOrderGeju(
            kind="named",
            names=(benqi_geju,),
            category=None,
            basis=MonthOrderBasis(
                month_branch=month_branch,
                hidden_stem=benqi.stem,
                qi_position=benqi.qi_position,
                transparent_positions=benqi_positions,
                ten_god=benqi_tg,
                lu_ren_jie_position=None,
            ),
            exception_codes=exceptions,
            rule_code=GEJU_MONTH_BENQI_RULE_CODE,
        )

    usable: list[
        tuple[HiddenStemEntry, TenGod, GejuName, tuple[PillarPosition, ...]]
    ] = []
    skipped_bijie = False
    for entry in month_hidden[1:]:
        positions = _transparent_positions(entry.stem, visible_stems)
        if not positions:
            continue
        tg = ten_god(day_stem, entry.stem)
        geju_name = ten_god_geju_name(tg)
        if geju_name is None:
            skipped_bijie = True
            continue
        usable.append((entry, tg, geju_name, positions))

    if not usable:
        fallback_exceptions: list[GejuExceptionCode] = []
        if is_ji_si:
            fallback_exceptions.append(GejuExceptionCode.JI_SI_ZHENGYIN)
        if skipped_bijie:
            fallback_exceptions.append(GejuExceptionCode.BIJIE_TRANSPARENT_NOT_USED)
        return MonthOrderGeju(
            kind="named",
            names=(benqi_geju,),
            category=None,
            basis=MonthOrderBasis(
                month_branch=month_branch,
                hidden_stem=benqi.stem,
                qi_position=benqi.qi_position,
                transparent_positions=(),
                ten_god=benqi_tg,
                lu_ren_jie_position=None,
            ),
            exception_codes=tuple(fallback_exceptions),
            rule_code=GEJU_MONTH_BENQI_RULE_CODE,
        )

    if len(usable) == 1:
        chosen_entry, chosen_tg, chosen_geju, chosen_positions = usable[0]
        single_exceptions: list[GejuExceptionCode] = [
            GejuExceptionCode.TRANSPARENT_STEM_RULE
        ]
        if skipped_bijie:
            single_exceptions.append(GejuExceptionCode.BIJIE_TRANSPARENT_NOT_USED)
        return MonthOrderGeju(
            kind="named",
            names=(chosen_geju,),
            category=None,
            basis=MonthOrderBasis(
                month_branch=month_branch,
                hidden_stem=chosen_entry.stem,
                qi_position=chosen_entry.qi_position,
                transparent_positions=chosen_positions,
                ten_god=chosen_tg,
                lu_ren_jie_position=None,
            ),
            exception_codes=tuple(single_exceptions),
            rule_code=GEJU_TRANSPARENT_STEM_RULE_CODE,
        )

    usable_stems = {item[0].stem for item in usable}
    combined_positions = tuple(
        pos for pos, stem in visible_stems if stem in usable_stems
    )
    return MonthOrderGeju(
        kind="named",
        names=(usable[0][2], usable[1][2]),
        category=None,
        basis=MonthOrderBasis(
            month_branch=month_branch,
            hidden_stem=None,
            qi_position=None,
            transparent_positions=combined_positions,
            ten_god=None,
            lu_ren_jie_position=None,
        ),
        exception_codes=(
            GejuExceptionCode.TRANSPARENT_STEM_RULE,
            GejuExceptionCode.ZHONG_YU_BOTH_TRANSPARENT,
        ),
        rule_code=GEJU_TRANSPARENT_STEM_RULE_CODE,
    )


def build_month_order_geju(
    pillars: Pillars,
    *,
    settings: BaziRuleSettings,
) -> tuple[MonthOrderGeju, tuple[ZaqiCandidate, ...]] | None:
    """Compute month-order Geju name(s) and Zaqi candidates from `pillars` (FR-025–026).

    Returns `None` when either the day pillar or month pillar is undetermined.
    Uses `settings.hidden_stem_order` for month hidden stems; `earth_growth` and
    `yangren_method` intentionally do not affect Jianlu, Yueren, or Yuejie (FR-025).
    """
    if pillars.day is None or pillars.month is None:
        return None

    day_stem = pillars.day.ganzhi.stem
    month_branch = pillars.month.ganzhi.branch
    month_hidden = hidden_stems(month_branch, settings.hidden_stem_order)
    visible_stems = _visible_non_day_stems(pillars)

    # Step 1: 建祿格（含戊巳、己午優先於印格例外）
    if LUSHEN_BRANCH_BY_STEM[day_stem] == month_branch:
        base_entry = month_order_base_entry(day_stem, month_branch)
        return (
            MonthOrderGeju(
                kind="named",
                names=(GejuName.JIANLU_GE,),
                category=GejuCategory.JIANLU_YUEJIE,
                basis=MonthOrderBasis(
                    month_branch=month_branch,
                    hidden_stem=None,
                    qi_position=None,
                    transparent_positions=(),
                    ten_god=None,
                    lu_ren_jie_position="lu",
                ),
                exception_codes=base_entry.exception_codes,
                rule_code=GEJU_JIANLU_RULE_CODE,
            ),
            (),
        )

    # Step 2: 月刃格（僅陽干）
    if YANG_YANGREN_BRANCH_BY_STEM.get(day_stem) == month_branch:
        return (
            MonthOrderGeju(
                kind="named",
                names=(GejuName.YUEREN_GE,),
                category=None,
                basis=MonthOrderBasis(
                    month_branch=month_branch,
                    hidden_stem=None,
                    qi_position=None,
                    transparent_positions=(),
                    ten_god=None,
                    lu_ren_jie_position="ren",
                ),
                exception_codes=(),
                rule_code=GEJU_YUEREN_RULE_CODE,
            ),
            (),
        )

    # Step 3: 月劫格（陰干：乙寅、丁巳、辛申、癸亥）
    if (day_stem, month_branch) in YIN_YUEJIE_PAIRS:
        benqi = month_hidden[0]
        return (
            MonthOrderGeju(
                kind="named",
                names=(GejuName.YUEJIE_GE,),
                category=GejuCategory.JIANLU_YUEJIE,
                basis=MonthOrderBasis(
                    month_branch=month_branch,
                    hidden_stem=benqi.stem,
                    qi_position=benqi.qi_position,
                    transparent_positions=_transparent_positions(
                        benqi.stem, visible_stems
                    ),
                    ten_god=TenGod.JIECAI,
                    lu_ren_jie_position="jie",
                ),
                exception_codes=(),
                rule_code=GEJU_YUEJIE_RULE_CODE,
            ),
            (),
        )

    # Step 4: 雜氣格（辰戌丑未；土日主本氣劫財無透無會改定月劫格）
    if is_zaqi_branch(month_branch):
        return _build_zaqi_result(
            pillars, day_stem, month_branch, month_hidden, visible_stems
        )

    # Step 5: 正格八格（本氣／透干十神）
    return (
        _build_regular_geju(day_stem, month_branch, month_hidden, visible_stems),
        (),
    )


def build_geju(pillars: Pillars, *, settings: BaziRuleSettings) -> GejuResult | None:
    """Month-order name, Zaqi candidates, Cong and Huaqi rows (FR-025–FR-027).

    `None` when the day pillar is undetermined: names and candidates all depend on the
    Day Master (FR-038). With an undetermined hour (or year) pillar everything is
    computed from the determinable pillars, and gates that wait for the missing
    pillar are `undeterminable` (FR-027, FR-037). The month-order result is kept as
    every row's regular-structure alternative (data-model §2.18).
    """
    month_order_result = build_month_order_geju(pillars, settings=settings)
    if month_order_result is None:
        return None
    month_order, zaqi_candidates = month_order_result
    alternative = RegularAlternative(
        names=month_order.names, zaqi=month_order.kind == "zaqi"
    )
    return GejuResult(
        month_order=month_order,
        zaqi_candidates=zaqi_candidates,
        cong_evaluations=cong_evaluations(pillars, alternative),
        huaqi_evaluations=huaqi_evaluations(pillars, alternative),
        label_codes=GEJU_LABEL_CODES,
    )
