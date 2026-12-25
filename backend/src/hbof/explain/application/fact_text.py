"""Chinese text of the facts for the provider (003 T022; data-model §1.1)."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Final, cast

from hbof.explain.domain.facts import Candidate, Fact, Param, Undetermined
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

type _Params = Mapping[str, Param]


def describe(fact: Fact) -> str:
    return _CANDIDATES[fact.candidate] + _DESCRIBERS[fact.category](fact.params)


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
