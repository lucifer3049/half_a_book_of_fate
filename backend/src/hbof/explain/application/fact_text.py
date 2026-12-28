"""Chinese text of the facts for the provider (003 T022; data-model §1.1, §1.3)."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Final, cast

from hbof.explain.domain.facts import Candidate, Fact, Param, Undetermined, rule_of
from hbof.explain.domain.labels import (
    BRANCHES,
    CONG_LABELS,
    CONG_TYPES,
    ELEMENTS,
    EVENTS,
    FUYIN,
    GEJU,
    GROWTH_STAGES,
    HUAQI_LABELS,
    NAYIN,
    NOW_REASONS,
    PILLARS,
    QI_POSITIONS,
    RELATIONS,
    SEGMENT_CONDITIONS,
    SHENSHA,
    STEMS,
    TEN_GODS,
    UNDETERMINED_REASONS,
    YIN_YANG,
)

_CANDIDATES: Final[Mapping[Candidate, str]] = {
    None: "",
    "before": "換節前的命盤：",
    "after": "換節後的命盤：",
}
_YEARS: Final = {"current": "今年", "next": "明年"}
_STEPS: Final = {"current": "目前的大運", "next": "下一步大運"}
_VOID_BASES: Final = {"day_xun": "日柱", "year_xun": "年柱"}
_RELATION_NAMES: Final = {**RELATIONS, **FUYIN, **EVENTS}
_GEJU_NAMES: Final = {**GEJU, **CONG_TYPES, **HUAQI_LABELS}
_REASONS: Final = {**UNDETERMINED_REASONS, **NOW_REASONS}
_GEJU_LABELS: Final = {**CONG_LABELS, **HUAQI_LABELS}
_ITEMS: Final[Mapping[str, str]] = {
    "pillar": "柱",
    "root": "日主的根",
    "ten_gods": "十神計數",
    "elements": "五行分布",
    "relation": "干支關係",
    "shensha": "神煞",
    "void": "空亡",
    "geju": "格局",
}

# --- the readings: the words of the column 說法, material §16.10, 2.1 to 2.3 --------

_TOPICS: Final[Mapping[str, str]] = {
    "work": "工作",
    "money": "金錢",
    "love": "感情",
    "family": "家庭",
    "health": "健康",
}
_DIRECTIONS: Final[Mapping[str, str]] = {
    "favorable": "有利",
    "unfavorable": "不利",
    "mixed": "好壞都有",
    "neutral": "中性",
}
_ORIGINS: Final[Mapping[str, str]] = {"traditional": "傳統", "compiled": "本站整理"}
_OFFICER_SEAL: Final = "得長輩、主管提攜，名聲較好"
_KILLINGS_SEAL: Final = "能把壓力變成職權與專業"
_EITHER_SEAL: Final = f"{_OFFICER_SEAL}；{_KILLINGS_SEAL}"
#: By rule, or by rule and value where the value makes the conclusion.
_CONCLUSIONS: Final[Mapping[str, str]] = {
    "work.style.stable": "適合制度清楚的組織，靠資歷與信用往上",
    "work.style.expert": "適合專業技術、接案、自由業",
    "work.style.lead": "適合帶人、管理、開創",
    "work.style.scholar": "適合學術、研究、專業權威",
    "work.style.partner": "適合和人一起做、帶團隊",
    "work.style.none": "看不出明顯的做事傾向",
    "work.officer_seal=officer": _OFFICER_SEAL,
    "work.officer_seal=killings": _KILLINGS_SEAL,
    "work.officer_seal=both": _EITHER_SEAL,
    "work.hurting_officer": "容易和主管或制度衝突、惹是非",
    "work.mixed_officer": "工作上容易有是非",
    "work.talent_blocked": "想得多、拿出來的少，才華不容易發揮",
    "work.startup=either": "創業方面，上班與自己做都可以，先在職試做",
    "work.startup=either_careful": (
        "創業方面，上班與自己做都可以，先在職試做；合夥與出資要小心"
    ),
    "work.startup=self": "創業方面，比較適合自己做",
    "work.startup=self_careful": "創業方面，可以自己做，合夥與出資要小心",
    "work.startup=not_fund_first": "創業方面，比較不適合一開始就自己出資",
    "work.startup=build_first": "創業方面，比較適合先在組織裡累積",
    "work.startup=with_partners": "創業方面，比較適合找人一起做",
    "work.startup=unclear": "創業方面，看不出明顯傾向",
    "money.output_wealth": "手藝、專業或表達能換成收入",
    "money.peer_rob": "錢容易被分走：破財、合夥或借貸糾紛",
    "money.pattern=steady": "錢的型態偏穩定累積",
    "money.pattern=swinging": "錢的型態偏起伏、機會型",
    "money.pattern=mixed": "錢的型態，穩定累積與機會型兩種都有",
    "money.pattern=unclear": "看不出錢的明顯型態，不代表缺錢",
    "love.day_combine": "容易親近、彼此牽引",
    "love.day_combine_mixed": "容易靠近，也容易互相牽制",
    "love.day_clash": "關係或居住容易起伏、變動",
    "love.day_friction": "容易有摩擦、委屈或說不開的事",
    # The nature of each ten god is in the excerpts of the prompt (§7.3 to §7.6).
    **{
        f"love.partner_type={code}": f"容易遇到或合得來的對象類型，看{name}的性情"
        for code, name in TEN_GODS.items()
    },
    "family.early_combine": "早年和家人較親近",
    "family.child_combine": "和孩子或晚輩較親近",
    "family.combine_mixed": "容易親近，也容易互相干涉",
    "family.early_clash": "早年環境變動，或和父母相處較少",
    "family.child_clash": "和孩子或晚輩相處較少，需要多經營",
    "family.wealth_breaks_seal": (
        "早年學習或家庭環境受影響，和母親或長輩的緣分需要經營"
    ),
}
#: What 2.3 words differently for a year.
_YEAR_CONCLUSIONS: Final[Mapping[str, str]] = {
    "work.hurting_officer": "和主管或制度不合",
    "work.clash_month": "工作或生活環境容易變動",
    "work.travel_horse": "搬遷、出國或職務調動",
    "money.output_wealth": "專業或作品較容易換成收入",
    "money.peer_rob": "開銷、分錢、合夥或借貸糾紛",
    "love.day_combine": "較容易靠近、有進展",
    "love.day_clash": "關係或居住容易變動",
}
#: Statements without a direction or a source. The AI must not write about parts of the
#: body or conditions (FR-040), so on health it only learns whether the page does.
_STATEMENTS: Final[Mapping[str, str]] = {
    **{
        f"{topic}.natal.none": "命盤本身沒有明顯的有利或不利"
        for topic in ("work", "money", "love", "family")
    },
    **{
        f"{topic}.years.none": "今年起十年沒有這方面的年份依據"
        for topic in ("work", "money", "love")
    },
    "health.controlled": "網站會另外顯示要留意的健康說明",
    "health.natal.none": "網站不會顯示要留意的健康說明",
}
#: Rules without one conclusion to quote while they are undetermined.
_OPEN_RULES: Final[Mapping[str, str]] = {
    "work.style": "做事傾向",
    "work.startup": "適不適合創業",
    "work.officer_seal": f"「{_EITHER_SEAL}」",
    "money.pattern": "錢的型態",
    "love.partner_type": "對象類型",
    "health.controlled": "要不要留意",
    # The years that were found are sent all the same.
    **{
        f"{topic}.years": "今年起十年沒有列出的年份"
        for topic in ("work", "money", "love")
    },
}
#: 「創業方面，上班與自己做都可以」: the subject of a conclusion within its topic.
_ON: Final = "方面，"

type _Params = Mapping[str, Param]


@dataclass(frozen=True, slots=True)
class FindingText:
    """The parts of a finding in the words of `describe`."""

    #: The chart, the year, the topic and the subject, as far as it has them.
    name: str
    direction: str
    conclusion: str


def describe(fact: Fact) -> str:
    if fact.category == "signal":
        text = _signal(rule_of(fact.id), fact.params)
    else:
        text = _DESCRIBERS[fact.category](fact.params)
    return _CANDIDATES[fact.candidate] + text


def describe_finding(fact: Fact) -> FindingText:
    """`fact` is of the category `signal`; others have no conclusion."""
    rule = rule_of(fact.id)
    subject, _, conclusion = _said(rule, fact.params).rpartition(_ON)
    name = _CANDIDATES[fact.candidate] + _head(rule, fact.params)
    return FindingText(
        name=f"{name}，{subject}" if subject else name,
        direction=_DIRECTIONS[_code(fact.params, "direction")],
        conclusion=conclusion,
    )


def _topic_of(rule: str) -> str:
    return _TOPICS[rule.partition(".")[0]]


def _signal(rule: str, params: _Params) -> str:
    labels = ""
    if rule not in _STATEMENTS:
        labels = _DIRECTIONS[_code(params, "direction")]
        if "origin" in params:
            labels += f"，{_ORIGINS[_code(params, 'origin')]}"
        labels = f"（{labels}）"
    return f"{_head(rule, params)}{labels}：{_said(rule, params)}"


def _head(rule: str, params: _Params) -> str:
    year = f"{params['year']} 年" if "year" in params else ""
    return year + _topic_of(rule)


def _said(rule: str, params: _Params) -> str:
    parts = [_STATEMENTS.get(rule) or _conclusion(rule, params)]
    if "relief" in params:
        relief = cast("tuple[str, ...]", params["relief"])
        parts.append(f"能緩和的十神：{'、'.join(TEN_GODS[code] for code in relief)}")
    if "partial" in params:
        parts.append("只看了已知的柱")
    return "；".join(parts)


def _conclusion(rule: str, params: _Params) -> str:
    if "year" in params and rule in _YEAR_CONCLUSIONS:
        return _YEAR_CONCLUSIONS[rule]
    return _CONCLUSIONS.get(rule) or _CONCLUSIONS[f"{rule}={params['value']}"]


def describe_undetermined(entry: Undetermined) -> str:
    prefix = "" if entry.candidate is None else f"{entry.candidate}."
    head, *rest = entry.item.removeprefix(prefix).split(".")
    if head in ("dayun", "liunian"):
        name = (_STEPS if head == "dayun" else _YEARS)[rest[0]]
        name += "".join(
            f"（{SEGMENT_CONDITIONS[condition]}）" for condition in rest[1:]
        )
    elif head == "pillar":
        name = PILLARS[rest[0]]
    elif head == "signal":
        rule = ".".join(rest)
        name = f"{_topic_of(rule)}：" + (
            _OPEN_RULES.get(rule) or f"「{_CONCLUSIONS[rule]}」"
        )
    else:
        name = _ITEMS[head]
    return f"{_CANDIDATES[entry.candidate]}{name}無法判定：{_REASONS[entry.reason]}"


def _code(params: _Params, name: str) -> str:
    return str(params[name])


def _number(params: _Params, name: str) -> int:
    return cast(int, params[name])


def _pillar(params: _Params) -> str:
    return PILLARS[_code(params, "pillar")]


def _pillars(params: _Params) -> str:
    return "、".join(
        PILLARS[code] for code in cast("tuple[str, ...]", params["pillars"])
    )


def _ten_god(params: _Params) -> str:
    return (
        f"，十神為{TEN_GODS[_code(params, 'ten_god')]}" if "ten_god" in params else ""
    )


def _nature(params: _Params) -> str:
    yin_yang = YIN_YANG[_code(params, "yin_yang")]
    return f"{yin_yang}{ELEMENTS[_number(params, 'element')]}"


def _stem(params: _Params) -> str:
    stem = f"{STEMS[_number(params, 'stem')]}，{_nature(params)}"
    if params["pillar"] == "day":
        return f"日主（日干）：{stem}"
    return f"{_pillar(params)[0]}干：{stem}{_ten_god(params)}"


def _branch(params: _Params) -> str:
    branch = BRANCHES[_number(params, "branch")]
    return f"{_pillar(params)[0]}支：{branch}，{_nature(params)}"


def _hidden_stem(params: _Params) -> str:
    position = QI_POSITIONS[_code(params, "qi_position")]
    stem = STEMS[_number(params, "stem")]
    element = ELEMENTS[_number(params, "element")]
    place = f"{_pillar(params)[0]}支藏干（{position}）"
    return f"{place}：{stem}，{element}{_ten_god(params)}"


def _growth_stage(params: _Params) -> str:
    return f"{_pillar(params)}的十二長生：{GROWTH_STAGES[_code(params, 'stage')]}"


def _nayin(params: _Params) -> str:
    return f"{_pillar(params)}納音：{NAYIN[_code(params, 'nayin')]}"


def _root(params: _Params) -> str:
    position = QI_POSITIONS[_code(params, "qi_position")]
    stem = STEMS[_number(params, "stem")]
    return f"日主通根於{_pillar(params)}地支的{position}{stem}"


def _ten_god_count(params: _Params) -> str:
    return f"十神計數：{TEN_GODS[_code(params, 'ten_god')]} {params['count']} 個"


def _elements(params: _Params) -> str:
    elements = cast("tuple[int, ...]", params["elements"])
    percents = cast("tuple[str, ...]", params["percents"])
    shares = (f"{ELEMENTS[e]} {p}%" for e, p in zip(elements, percents, strict=True))
    return "五行分布：" + "、".join(shares)


def _void(params: _Params) -> str:
    branches = "、".join(
        BRANCHES[b] for b in cast("tuple[int, ...]", params["branches"])
    )
    hits = cast("tuple[str, ...]", params["hit_pillars"])
    where = "、".join(PILLARS[code] for code in hits)
    basis = _VOID_BASES[_code(params, "basis")]
    hit = f"落在{where}" if where else "四柱都沒有遇到"
    return f"依{basis}查的空亡：{branches}，{hit}"


def _relation(params: _Params) -> str:
    return f"{_pillars(params)}的關係：{_RELATION_NAMES[_code(params, 'relation')]}"


def _shensha(params: _Params) -> str:
    return f"{_pillar(params)}的神煞：{SHENSHA[_code(params, 'shensha')]}"


def _geju(params: _Params) -> str:
    name = _GEJU_NAMES[_code(params, "geju")]
    if not params["is_candidate"]:
        return f"月令格局名稱：{name}"
    label = _GEJU_LABELS.get(str(params.get("label")))
    return f"格局候選：{name}" + (f"（{label}）" if label else "")


def _ganzhi(params: _Params) -> str:
    return STEMS[_number(params, "stem")] + BRANCHES[_number(params, "branch")]


def _dayun(params: _Params) -> str:
    step = _STEPS[_code(params, "when")]
    if "condition" in params:
        step += f"（{SEGMENT_CONDITIONS[_code(params, 'condition')]}）"
    return f"{step}：{_ganzhi(params)}{_ten_god(params)}"


def _liunian(params: _Params) -> str:
    year = _YEARS[_code(params, "when")]
    return f"{year}（{params['year']} 年）：{_ganzhi(params)}{_ten_god(params)}"


def _liunian_relation(params: _Params) -> str:
    pillars = _pillars(params)
    name = _RELATION_NAMES[_code(params, "relation")]
    return f"{_YEARS[_code(params, 'when')]}與{pillars}的關係：{name}"


_DESCRIBERS: Final[Mapping[str, Callable[[_Params], str]]] = {
    "stem": _stem,
    "branch": _branch,
    "hidden_stem": _hidden_stem,
    "growth_stage": _growth_stage,
    "nayin": _nayin,
    "root": _root,
    "ten_god_count": _ten_god_count,
    "elements": _elements,
    "void": _void,
    "relation": _relation,
    "shensha": _shensha,
    "geju": _geju,
    "dayun": _dayun,
    "liunian": _liunian,
    "liunian_relation": _liunian_relation,
}
