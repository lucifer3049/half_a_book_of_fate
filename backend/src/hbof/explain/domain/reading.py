"""The reading rules without a yongshen, `reading v1` (003 T059; material §16.10).

FR-034, FR-035, FR-040; data-model §1.3. The numbers 2.1 to 2.4 are the sections of
`drafts/material-2.8.0-proposal.md`, the text of §16.10. Every rule ends as a `Signal`
(it matches), a `Missing` (a pillar it needs is unknown) or nothing (it does not match).

Ten gods, relations between branches and shensha all come from the chart of 002; nothing
is looked up a second time. `evidence` holds fact ids of `facts`, which adds the prefix
of a candidate chart.

Words of the material: 透 is a ten god in the stem of the year, month or hour; 見 also
counts the main qi of the four branches; 同見 is two groups seen, one of them 透.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Iterator, Mapping, Set
from dataclasses import dataclass
from typing import Final, Literal

from hbof.bazi import (
    BaziChart,
    EventType,
    LiunianEntry,
    QiPosition,
    RelationType,
    ShenshaCode,
    TenGod,
)

#: Raised with every change of a rule, a threshold or a fixed text (material §16.10).
READING_VERSION: Final = "v1"

type Topic = Literal["work", "money", "love", "family", "health"]
type Direction = Literal["favorable", "unfavorable", "mixed", "neutral"]
type Origin = Literal["traditional", "compiled"]
type Level = Literal["clear", "slight"]


@dataclass(frozen=True, slots=True)
class Signal:
    """One finding: what tradition says, or that there is nothing to say."""

    id: str
    topic: Topic
    direction: Direction
    #: `None` when nothing was found: then nobody says anything.
    origin: Origin | None
    evidence: tuple[str, ...] = ()
    value: str | None = None
    level: Level | None = None
    #: The ten gods in the stems that soften the finding.
    relief: tuple[str, ...] = ()
    year: int | None = None
    #: Only the known pillars were used, and the others may change the conclusion.
    partial: bool = False


@dataclass(frozen=True, slots=True)
class Missing:
    """A rule that cannot be decided, and the reason code of 002 or of `facts`."""

    item: str
    reason: str


@dataclass(frozen=True, slots=True)
class Reading:
    signals: tuple[Signal, ...]
    undetermined: tuple[Missing, ...]


type _Outcome = Signal | Missing | None
type _Gods = frozenset[TenGod]
type _Pair = tuple[_Gods, _Gods]

# --- the tables of the material ------------------------------------------------------

# Direction and source of every rule (2.1 to 2.4). A rule that exists for the chart and
# for the years has the same ones in both.
_RULES: Final[Mapping[str, tuple[Topic, Direction, Origin]]] = {
    "work.style.stable": ("work", "neutral", "traditional"),
    "work.style.expert": ("work", "neutral", "traditional"),
    "work.style.lead": ("work", "neutral", "traditional"),
    "work.style.scholar": ("work", "neutral", "traditional"),
    "work.style.partner": ("work", "neutral", "traditional"),
    "work.officer_seal": ("work", "favorable", "traditional"),
    "work.hurting_officer": ("work", "unfavorable", "traditional"),
    "work.mixed_officer": ("work", "unfavorable", "traditional"),
    "work.talent_blocked": ("work", "unfavorable", "traditional"),
    "work.startup": ("work", "neutral", "compiled"),
    "work.clash_month": ("work", "unfavorable", "compiled"),
    "work.travel_horse": ("work", "neutral", "traditional"),
    "money.output_wealth": ("money", "favorable", "traditional"),
    "money.peer_rob": ("money", "unfavorable", "traditional"),
    "money.pattern": ("money", "neutral", "compiled"),
    "love.day_combine": ("love", "favorable", "compiled"),
    "love.day_combine_mixed": ("love", "mixed", "compiled"),
    "love.day_clash": ("love", "unfavorable", "traditional"),
    "love.day_friction": ("love", "unfavorable", "traditional"),
    "love.partner_type": ("love", "neutral", "compiled"),
    "family.early_combine": ("family", "favorable", "compiled"),
    "family.child_combine": ("family", "favorable", "compiled"),
    "family.combine_mixed": ("family", "mixed", "compiled"),
    "family.early_clash": ("family", "unfavorable", "traditional"),
    "family.child_clash": ("family", "unfavorable", "traditional"),
    "family.wealth_breaks_seal": ("family", "unfavorable", "traditional"),
    "health.controlled": ("health", "unfavorable", "traditional"),
}

# The groups the rules speak of. 002 has names for them in its contract, but no public
# table of their members.
_PEER: Final[_Gods] = frozenset({TenGod.BIJIAN, TenGod.JIECAI})  # 比劫
_OUTPUT: Final[_Gods] = frozenset({TenGod.SHISHEN, TenGod.SHANGGUAN})  # 食傷
_WEALTH: Final[_Gods] = frozenset({TenGod.ZHENGCAI, TenGod.PIANCAI})  # 財
_OFFICERS: Final[_Gods] = frozenset({TenGod.ZHENGGUAN, TenGod.QISHA})  # 官殺
_SEAL: Final[_Gods] = frozenset({TenGod.ZHENGYIN, TenGod.PIANYIN})  # 印


def _only(ten_god: TenGod) -> _Gods:
    return frozenset({ten_god})


_OFFICER_SEAL: Final[_Pair] = (_only(TenGod.ZHENGGUAN), _only(TenGod.ZHENGYIN))
_KILLINGS_SEAL: Final[_Pair] = (_only(TenGod.QISHA), _only(TenGod.PIANYIN))
_HURTING_OFFICER: Final[_Pair] = (_only(TenGod.SHANGGUAN), _only(TenGod.ZHENGGUAN))
_TALENT_BLOCKED: Final[_Pair] = (_only(TenGod.PIANYIN), _only(TenGod.SHISHEN))
_OUTPUT_WEALTH: Final[_Pair] = (_OUTPUT, _WEALTH)
_PEER_WEALTH: Final[_Pair] = (_PEER, _WEALTH)

# 2.1, `work.style.*`: 同見.
_STYLES: Final[Mapping[str, _Pair]] = {
    "stable": (_OFFICERS, _SEAL),
    "expert": (_OUTPUT, _WEALTH),
    "lead": (_only(TenGod.SHISHEN), _only(TenGod.QISHA)),
    "scholar": (_only(TenGod.SHANGGUAN), _only(TenGod.ZHENGYIN)),
    "partner": (_PEER, _OFFICERS),
}

# 2.3: one half is 透 in the chart and the year brings the other. Rule, value, halves.
_YEAR_PAIRS: Final[tuple[tuple[str, str | None, _Pair], ...]] = (
    ("work.officer_seal", "officer", _OFFICER_SEAL),
    ("work.officer_seal", "killings", _KILLINGS_SEAL),
    ("work.hurting_officer", None, _HURTING_OFFICER),
    ("money.output_wealth", None, _OUTPUT_WEALTH),
    ("money.peer_rob", None, _PEER_WEALTH),
)
_YEAR_TOPICS: Final[tuple[Topic, ...]] = ("work", "money", "love")
_YEARS: Final = 10

# 2.1: 財破印 asks for this many 財 in the seven places.
_WEALTH_THAT_BREAKS: Final = 3

# 2.4: the counts for 較明顯 and 略有. Water needs one more, since four branches are
# earth. The order is the element numbers of 002.
_HEALTH_COUNTS: Final[tuple[tuple[str, int, int], ...]] = (
    ("wood", 3, 2),
    ("fire", 3, 2),
    ("earth", 3, 2),
    ("metal", 3, 2),
    ("water", 4, 3),
)

# What two branches are to each other, and the relations of 002 that show it.
type _Bond = Literal["combine", "combine_mixed", "clash", "friction"]
_BOND_RELATIONS: Final[Mapping[_Bond, tuple[RelationType, ...]]] = {
    "combine": (RelationType.BRANCH_SIX_COMBINATION,),
    "combine_mixed": (
        RelationType.BRANCH_SIX_COMBINATION,
        RelationType.BRANCH_PUNISHMENT_PAIR,
        RelationType.BRANCH_DESTRUCTION,
    ),
    "clash": (RelationType.BRANCH_CLASH, RelationType.BRANCH_PUNISHMENT_PAIR),
    # Without BRANCH_SELF_PUNISHMENT (2.1: 不含自刑).
    "friction": (
        RelationType.BRANCH_HARM,
        RelationType.BRANCH_PUNISHMENT_PAIR,
        RelationType.BRANCH_ZI_MAO_PUNISHMENT,
    ),
}

# 2.1: the day branch with any other branch.
_DAY_BRANCH_RULES: Final[tuple[tuple[str, _Bond], ...]] = (
    ("love.day_combine", "combine"),
    ("love.day_combine_mixed", "combine_mixed"),
    ("love.day_clash", "clash"),
    ("love.day_friction", "friction"),
)

# Which pillar a rule waits for first, when several are unknown.
_BY_DAY: Final = ("day", "hour", "year", "month")
_BY_HOUR: Final = ("hour", "day", "year", "month")
_EARLY: Final = ("year", "month")


def _bond_of(relations: Collection[RelationType]) -> _Bond | None:
    """A pair of branches is one thing only: 「不屬於上面三條」 (2.1)."""
    if RelationType.BRANCH_SIX_COMBINATION in relations:
        # 寅亥 and 巳申 are the two of the six that are 六破 as well.
        is_mixed = RelationType.BRANCH_DESTRUCTION in relations
        return "combine_mixed" if is_mixed else "combine"
    if RelationType.BRANCH_CLASH in relations:
        return "clash"
    if any(relation in relations for relation in _BOND_RELATIONS["friction"]):
        return "friction"
    return None


# --- what the chart holds ------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class _Place:
    """One of the seven places of 見 with its ten god."""

    pillar: str
    fact_id: str
    ten_god: TenGod
    is_stem: bool


def _ids(places: Iterable[_Place]) -> tuple[str, ...]:
    return tuple(place.fact_id for place in places)


class _Known:
    """The known pillars of one chart, in the words of the rules."""

    def __init__(self, chart: BaziChart) -> None:
        pillars = chart.pillars
        self._pillars = {
            pillar.position.value: pillar
            for pillar in (pillars.year, pillars.month, pillars.day, pillars.hour)
            if pillar is not None
        }
        self._reasons = {
            field.path: field.reason.value for field in chart.undetermined_fields
        }
        self._places = tuple(self._find_places())
        self._relations = _branch_relations(chart)
        self.travel_horses = tuple(
            hit.position.value
            for hit in chart.shensha.hits
            if hit.code is ShenshaCode.YIMA
        )
        self.is_partial = len(self._pillars) < len(_BY_DAY)

    def _find_places(self) -> Iterator[_Place]:
        """Empty while the day master is unknown: 002 gives no ten gods then."""
        for position, pillar in self._pillars.items():
            if position != "day" and pillar.stem_ten_god is not None:
                ten_god = TenGod(pillar.stem_ten_god.value)
                yield _Place(position, f"pillar.{position}.stem", ten_god, True)
            for hidden in pillar.hidden_stems:
                is_main = hidden.qi_position in (QiPosition.BENQI, QiPosition.ZHUANQI)
                if is_main and hidden.ten_god is not None:
                    fact_id = f"pillar.{position}.hidden.{hidden.qi_position.value}"
                    yield _Place(position, fact_id, hidden.ten_god, False)

    def gap(self, *positions: str) -> str | None:
        """Why the first unknown pillar of these is unknown; `None` if all are known."""
        unknown = (p for p in positions if p not in self._pillars)
        return next((self.reason(f"/pillars/{p}") for p in unknown), None)

    def reason(self, path: str) -> str:
        return self._reasons[path]

    @property
    def day_element(self) -> int:
        return self._pillars["day"].stem_element

    @property
    def day_branch(self) -> _Place:
        """The main qi of the day branch; the day stem itself is no place."""
        return next(place for place in self._places if place.pillar == "day")

    def seen(self, gods: _Gods) -> tuple[_Place, ...]:
        """見."""
        return tuple(place for place in self._places if place.ten_god in gods)

    def shown(self, gods: _Gods) -> tuple[_Place, ...]:
        """透."""
        return tuple(place for place in self.seen(gods) if place.is_stem)

    def strength(self, pair: _Pair) -> int:
        """同見: 2 with both groups 透, 1 with one of them, and 0 when it is not."""
        if not all(self.seen(gods) for gods in pair):
            return 0
        return sum(bool(self.shown(gods)) for gods in pair)

    def seen_together(self, pair: _Pair) -> tuple[str, ...]:
        """Every place of two groups that are 同見, or nothing."""
        left, right = pair
        return _ids(self.seen(left | right)) if self.strength(pair) else ()

    def bonded(
        self, bond: _Bond, pillar: str, other: str | None = None
    ) -> tuple[str, ...]:
        """The relations that make the branch of `pillar` and another one a `bond`."""
        return tuple(
            relations[relation]
            for pair, relations in self._relations.items()
            if pillar in pair and (other is None or other in pair)
            if _bond_of(relations) == bond
            for relation in _BOND_RELATIONS[bond]
            if relation in relations
        )


def _branch_relations(
    chart: BaziChart,
) -> Mapping[tuple[str, ...], Mapping[RelationType, str]]:
    """The fact ids of the relations between two pillars, by pair and relation."""
    pairs: dict[tuple[str, ...], dict[RelationType, str]] = {}
    for relation in chart.relations.items:
        pair = tuple(m.position.value for m in relation.members if m.position)
        if len(pair) == 2:
            fact_id = f"relation.{'_'.join(pair)}.{relation.type.lower()}"
            pairs.setdefault(pair, {})[relation.type] = fact_id
    return pairs


# --- outcomes ------------------------------------------------------------------------


def _signal(
    rule: str,
    evidence: Iterable[str],
    *,
    year: int | None = None,
    value: str | None = None,
    level: Level | None = None,
    relief: tuple[str, ...] = (),
    partial: bool = False,
) -> Signal:
    topic, direction, origin = _RULES[rule]
    return Signal(
        id=f"signal.{rule}" if year is None else f"signal.y{year}.{rule}",
        topic=topic,
        direction=direction,
        origin=origin,
        evidence=tuple(dict.fromkeys(evidence)),
        value=value,
        level=level,
        relief=relief,
        year=year,
        partial=partial,
    )


def _nothing(
    topic: Topic, name: str, *, value: str | None = None, partial: bool = False
) -> Signal:
    """「看不出明顯傾向」 or 「沒有依據」: a statement that can be cited like others."""
    return Signal(
        f"signal.{topic}.{name}", topic, "neutral", None, value=value, partial=partial
    )


def _yes_or_no(
    known: _Known, rule: str, evidence: tuple[str, ...], waits_for: tuple[str, ...]
) -> _Outcome:
    """A rule on whether something is there (2 「時辰不詳」).

    What the known pillars show stays. Otherwise the rule is open while a pillar is
    unknown, without asking whether that pillar could still make it match.
    """
    if evidence:
        return _signal(rule, evidence)
    reason = known.gap(*waits_for)
    return None if reason is None else Missing(f"signal.{rule}", reason)


def _with_relief(
    known: _Known, rule: str, evidence: tuple[str, ...], relieved_by: _Gods
) -> _Outcome:
    """The same with a 緩和: ten gods that are 透 and soften the finding."""
    if not evidence:
        return _yes_or_no(known, rule, evidence, _BY_DAY)
    places = known.shown(relieved_by)
    relief = tuple(dict.fromkeys(place.ten_god.value for place in places))
    # The unknown hour could still bring the relief.
    return _signal(
        rule, evidence, relief=relief, partial=known.is_partial and not relief
    )


def _with_natal_none(topic: Topic, outcomes: Iterable[_Outcome]) -> Iterator[_Outcome]:
    """Adds `natal.none` when all rules are decided and none is good, bad or mixed."""
    found = [outcome for outcome in outcomes if outcome is not None]
    yield from found
    if all(isinstance(o, Signal) and o.direction == "neutral" for o in found):
        yield _nothing(topic, "natal.none")


# --- 2.1, 2.2, 2.4: the chart itself -------------------------------------------------


def _work(known: _Known, peer_rob: _Outcome) -> Iterator[_Outcome]:
    if reason := known.gap("day"):
        # Without a day master there is no telling the five styles apart.
        yield Missing("signal.work.style", reason)
        yield Missing("signal.work.startup", reason)
    else:
        styles = _styles(known)
        yield from styles
        yield _startup(known, styles, peer_rob)
    yield _officer_seal(known)
    hurting = known.seen_together(_HURTING_OFFICER)
    yield _with_relief(known, "work.hurting_officer", hurting, _SEAL | _WEALTH)
    yield _mixed_officer(known)
    blocked = known.seen_together(_TALENT_BLOCKED)
    yield _with_relief(known, "work.talent_blocked", blocked, _WEALTH)


def _styles(known: _Known) -> tuple[Signal, ...]:
    """做事傾向: only the strongest, side by side when they are equal."""
    strengths = {style: known.strength(pair) for style, pair in _STYLES.items()}
    strongest = max(strengths.values())
    if strongest == 0:
        return (_nothing("work", "style.none", value="none", partial=known.is_partial),)
    return tuple(
        _signal(
            f"work.style.{style}",
            known.seen_together(_STYLES[style]),
            value=style,
            partial=known.is_partial,
        )
        for style, strength in strengths.items()
        if strength == strongest
    )


def _startup(known: _Known, styles: Iterable[Signal], peer_rob: _Outcome) -> Signal:
    """適不適合創業, from the styles and 比劫奪財 as far as the pillars are known."""
    robbed = (peer_rob,) if isinstance(peer_rob, Signal) else ()
    names = {style.value for style in styles if style.value in _STYLES}
    return _signal(
        "work.startup",
        # Facts of the chart, not the other signals (data-model §1.3).
        [fact_id for basis in (*styles, *robbed) for fact_id in basis.evidence],
        value=_startup_value(names, is_robbed=bool(robbed)),
        partial=known.is_partial,
    )


def _startup_value(styles: Set[str | None], *, is_robbed: bool) -> str:
    """The table of 2.2: the first row that fits, from the top."""
    is_on_own = bool(styles & {"lead", "expert"})
    if is_on_own and "stable" in styles:
        return "either_careful" if is_robbed else "either"
    if is_on_own:
        return "self_careful" if is_robbed else "self"
    if is_robbed:
        return "not_fund_first"
    if styles & {"stable", "scholar"}:
        return "build_first"
    if "partner" in styles:
        return "with_partners"
    return "unclear"


def _officer_seal(known: _Known) -> _Outcome:
    officer = known.seen_together(_OFFICER_SEAL)
    killings = known.seen_together(_KILLINGS_SEAL)
    if not officer and not killings:
        return _yes_or_no(known, "work.officer_seal", (), _BY_DAY)
    # Never `partial`: the hour can only add the other one (data-model §1.3).
    value = "both" if officer and killings else "officer" if officer else "killings"
    return _signal("work.officer_seal", (*officer, *killings), value=value)


def _mixed_officer(known: _Known) -> _Outcome:
    """正官 and 七殺 are both 透."""
    shown = known.shown(_OFFICERS)
    is_mixed = frozenset(place.ten_god for place in shown) == _OFFICERS
    evidence = _ids(shown) if is_mixed else ()
    return _yes_or_no(known, "work.mixed_officer", evidence, _BY_DAY)


def _money(known: _Known, peer_rob: _Outcome) -> Iterator[_Outcome]:
    earned = known.seen_together(_OUTPUT_WEALTH)
    yield _yes_or_no(known, "money.output_wealth", earned, _BY_DAY)
    yield peer_rob
    yield _money_pattern(known)


def _peer_rob(known: _Known) -> _Outcome:
    """比劫 is 透 and 財 is 見; 比劫 in a branch neither matches nor adds evidence."""
    peers, wealth = known.shown(_PEER), known.seen(_WEALTH)
    evidence = _ids((*peers, *wealth)) if peers and wealth else ()
    return _with_relief(known, "money.peer_rob", evidence, _OUTPUT | _OFFICERS)


def _money_pattern(known: _Known) -> _Outcome:
    """錢的型態: more 正財 or more 偏財 in the seven places."""
    if reason := known.gap("day"):
        return Missing("signal.money.pattern", reason)
    places = known.seen(_WEALTH)
    steady = sum(place.ten_god is TenGod.ZHENGCAI for place in places)
    swinging = len(places) - steady
    if not places:
        value = "unclear"
    elif steady == swinging:
        value = "mixed"
    else:
        value = "steady" if steady > swinging else "swinging"
    return _signal("money.pattern", _ids(places), value=value, partial=known.is_partial)


def _love(known: _Known) -> Iterator[_Outcome]:
    """The day branch with each of the others."""
    for rule, bond in _DAY_BRANCH_RULES:
        yield _yes_or_no(known, rule, known.bonded(bond, "day"), _BY_DAY)
    yield _partner_type(known)


def _partner_type(known: _Known) -> _Outcome:
    """對象類型: the ten god of the main qi of the day branch."""
    if reason := known.gap("day"):
        return Missing("signal.love.partner_type", reason)
    place = known.day_branch
    return _signal("love.partner_type", [place.fact_id], value=place.ten_god.value)


def _family(known: _Known) -> Iterator[_Outcome]:
    """Year with month for the early years, the hour with each other for children."""
    combine = known.bonded("combine", *_EARLY)
    yield _yes_or_no(known, "family.early_combine", combine, _EARLY)
    combine = known.bonded("combine", "hour")
    yield _yes_or_no(known, "family.child_combine", combine, _BY_HOUR)
    mixed = (
        *known.bonded("combine_mixed", *_EARLY),
        *known.bonded("combine_mixed", "hour"),
    )
    yield _yes_or_no(known, "family.combine_mixed", mixed, _BY_HOUR)
    clash = known.bonded("clash", *_EARLY)
    yield _yes_or_no(known, "family.early_clash", clash, _EARLY)
    clash = known.bonded("clash", "hour")
    yield _yes_or_no(known, "family.child_clash", clash, _BY_HOUR)
    yield _wealth_breaks_seal(known)


def _wealth_breaks_seal(known: _Known) -> _Outcome:
    """A count, but reaching it settles the matter: never `partial` (2 「時辰不詳」)."""
    wealth, seal = known.seen(_WEALTH), known.seen(_SEAL)
    is_matched = len(wealth) >= _WEALTH_THAT_BREAKS and bool(seal)
    evidence = _ids((*wealth, *seal)) if is_matched else ()
    return _yes_or_no(known, "family.wealth_breaks_seal", evidence, _BY_DAY)


def _health(known: _Known) -> Signal | Missing:
    """2.4: how many of the seven places hold the element that controls the day master.

    Those are the places of 正官 and 七殺, which is what the two ten gods mean.
    """
    if reason := known.gap("day"):
        return Missing("signal.health.controlled", reason)
    element, clear, slight = _HEALTH_COUNTS[known.day_element]
    places = known.seen(_OFFICERS)
    if len(places) < slight:
        return _nothing("health", "natal.none", partial=known.is_partial)
    level = "clear" if len(places) >= clear else "slight"
    return _signal(
        "health.controlled",
        _ids(places),
        value=element,
        level=level,
        partial=known.is_partial and level != "clear",
    )


# --- 2.3: ten years ------------------------------------------------------------------


def _ten_years(
    known: _Known, liunian: Iterable[LiunianEntry] | None, first_year: int
) -> Iterator[Signal | Missing]:
    if liunian is None:
        for topic in _YEAR_TOPICS:
            yield Missing(f"signal.{topic}.years", known.reason("/liunian"))
        return
    entries = {entry.year: entry for entry in liunian}
    years = range(first_year, first_year + _YEARS)
    found = [
        signal
        for year in years
        if year in entries
        for signal in _one_year(known, entries[year])
    ]
    yield from found
    is_cut_short = any(year not in entries for year in years)
    for topic in _YEAR_TOPICS:
        # The years of love rest on the day branch alone.
        reason = known.gap(*(("day",) if topic == "love" else _BY_DAY))
        if reason is None and is_cut_short:
            reason = "LIUNIAN_OUT_OF_RANGE"
        if reason is not None:
            yield Missing(f"signal.{topic}.years", reason)
        elif all(signal.topic != topic for signal in found):
            yield _nothing(topic, "years.none")


def _one_year(known: _Known, entry: LiunianEntry) -> Iterator[Signal]:
    year = entry.year
    for rule, value, pair in _YEAR_PAIRS:
        if half := _waiting_half(known, pair, entry.stem_ten_god):
            yield _signal(rule, half, year=year, value=value)
    clashed = _touched(entry, EventType.BRANCH_CLASH)
    yield from _clash_at_work(known, year, clashed)
    if "day" in clashed:
        yield _signal("love.day_clash", ["pillar.day.branch"], year=year)
    if "day" in _touched(entry, EventType.BRANCH_SIX_COMBINATION):
        # As in `_bond_of`: 寅亥 and 巳申 are 六破 too.
        is_mixed = "day" in _touched(entry, EventType.BRANCH_DESTRUCTION)
        rule = "love.day_combine_mixed" if is_mixed else "love.day_combine"
        yield _signal(rule, ["pillar.day.branch"], year=year)


def _waiting_half(
    known: _Known, pair: _Pair, ten_god: TenGod | None
) -> tuple[str, ...]:
    """The stems of the chart that hold one half when the year brings the other."""
    left, right = pair
    if ten_god in left:
        return _ids(known.shown(right))
    if ten_god in right:
        return _ids(known.shown(left))
    return ()


def _touched(entry: LiunianEntry, event_type: EventType) -> frozenset[str]:
    """The pillars whose branch the year meets in this way."""
    return frozenset(
        member.position.value
        for event in entry.natal_events
        if event.type is event_type
        for member in event.members
        if member.position is not None
    )


def _clash_at_work(known: _Known, year: int, clashed: Set[str]) -> Iterator[Signal]:
    """月支 or a 驛馬 is clashed.

    A year clashes with a single branch, so a 驛馬 it meets together with the month is
    the same clash: one finding, and the 驛馬 is part of its evidence.
    """
    horses = [position for position in known.travel_horses if position in clashed]
    hits = [f"shensha.{ShenshaCode.YIMA.value}.{position}" for position in horses]
    if "month" in clashed:
        yield _signal("work.clash_month", ["pillar.month.branch", *hits], year=year)
    elif horses:
        branches = [f"pillar.{position}.branch" for position in horses]
        yield _signal("work.travel_horse", [*branches, *hits], year=year)


# --- everything together -------------------------------------------------------------


def read_chart(chart: BaziChart, *, first_year: int) -> Reading:
    """The findings of one chart and of the ten years from `first_year`.

    `first_year` is 「今年」, which starts at 立春; the caller knows the clock.
    """
    known = _Known(chart)
    peer_rob = _peer_rob(known)
    outcomes = [
        *_with_natal_none("work", _work(known, peer_rob)),
        *_with_natal_none("money", _money(known, peer_rob)),
        *_with_natal_none("love", _love(known)),
        *_with_natal_none("family", _family(known)),
        _health(known),
        *_ten_years(known, chart.liunian, first_year),
    ]
    return Reading(
        signals=tuple(o for o in outcomes if isinstance(o, Signal)),
        undetermined=tuple(o for o in outcomes if isinstance(o, Missing)),
    )
