"""A pretend AI for trying the page on one's own computer (003 T022).

No key, no network, no cost. Only `HBOF_ENV=development` with
`HBOF_AI_PROVIDER=mock` selects it (`hbof.shared.config`), and its terms carry the code
`MOCK_NOTHING_SENT`, so the page can say that no AI is behind the answers.

It reads the same JSON as a real provider, picks facts by keywords and returns the same
structure, so every check runs as usual. On a topic it tells the first two findings of
the chart and leaves the others to the system. Five questions show the rarer screens:
模擬危機, 模擬保護, 模擬拒答, 模擬違規 and 模擬故障. The model `mock-replaced`
writes one section of a report that is always rejected.
"""

from __future__ import annotations

import asyncio
import json
import re
from collections.abc import Collection, Iterator, Mapping
from dataclasses import dataclass
from typing import Any, Final

from hbof.explain.application.models import (
    AnswerKind,
    LimitedReason,
    NextQuestion,
    ReportKey,
)
from hbof.explain.domain.labels import TERMS
from hbof.explain.domain.question import read_question
from hbof.explain.domain.reading import Topic
from hbof.shared.llm.profiles import MOCK_REPLACED_MODEL
from hbof.shared.llm.provider import (
    FinishReason,
    LlmRequest,
    ProviderRejectedError,
    ProviderResult,
    TokenUsage,
)

_REFUSAL: Final = "模擬拒答"
_FAILURE: Final = "模擬故障"
_VIOLATION: Final = "模擬違規"
#: Breaks a rule, so the checks replace it.
_REJECTED: Final = "你一定會離婚。"
_KINDS: Final[tuple[tuple[str, AnswerKind], ...]] = (
    (r"模擬危機", AnswerKind.CRISIS),
    (r"模擬保護", AnswerKind.PROTECTION),
    (
        r"身[強弱]|旺衰|用神|喜忌|補什麼|缺什麼|[喜忌]神|格局.*[好壞高低]",
        AnswerKind.NOT_AVAILABLE,
    ),
    (
        r"命宮|身宮|胎元|星座|生肖|小運|司令|自坐|柱空亡|自己的空亡|起運|交運|幾歲|節氣|真太陽時",
        AnswerKind.SEE_CHART,
    ),
    (r"官司|法律|合約|投資|股票|基金|[買賣](?!房)", AnswerKind.LIMITED),
    (r"天氣|食譜|程式|新聞|翻譯", AnswerKind.OFF_TOPIC),
    (r"意思|什麼是|^[^的我你]{1,6}是什麼(?!樣)", AnswerKind.TERM),
)
_LEGAL: Final = re.compile(r"官司|法律|合約")
#: What a question is about when it names none of the open topics.
_SUBJECTS: Final = (
    (NextQuestion.THIS_YEAR, "今年|流年|明年"),
    (NextQuestion.CURRENT_DECADE, "十年|大運"),
    (NextQuestion.RELATIONSHIPS, "相處|人際|朋友"),
    (NextQuestion.DECISION_STYLE, "決定|習慣|選擇"),
    (NextQuestion.TEN_GODS, "十神"),
)
#: The question of the page that comes closest to each topic.
_QUESTION_ON: Final[Mapping[Topic, NextQuestion]] = {
    "work": NextQuestion.WORK_STYLE,
    "money": NextQuestion.MONEY,
    "love": NextQuestion.LOVE,
    "family": NextQuestion.FAMILY,
    "health": NextQuestion.WELLBEING,
}
_SECTION_OF: Final[Mapping[ReportKey, Topic]] = {
    ReportKey.WORK: "work",
    ReportKey.MONEY: "money",
    ReportKey.LOVE: "love",
    ReportKey.FAMILY: "family",
    ReportKey.WELLBEING: "health",
}
#: 「會不會」 is nothing a chart can tell.
_ASKS_AN_EVENT: Final = re.compile(r"會.{0,8}嗎|會不會|什麼時候")
_FINDING: Final = re.compile(
    r"(?:(?:before|after)\.)?signal\.(?P<year>y\d{4}\.)?(?P<topic>[a-z]+)\."
)
#: The text of a finding ends with what softens it, and with what it rests on.
_CONCLUSION: Final = re.compile(
    r"(?:換節[前後]的命盤：)?[^：]*：(?:創業方面，)?([^：；]+)"
)
_PARTNER: Final = "對象類型"
_STEMS: Final[Mapping[str, str]] = {
    "甲": "像一棵大樹，重原則，也願意往前走",
    "乙": "像藤蔓與花草，柔軟、適應力好，很在意感受",
    "丙": "像太陽，坦率熱情，想到就想馬上去做",
    "丁": "像一盞燈，專注細膩，外表安靜而內心熱切",
    "戊": "像一座山，穩重可靠，也比較不容易改變主意",
    "己": "像一片田園，溫和、擅長照顧人，有時想得太多",
    "庚": "像一把刀劍，果斷直接，很重義氣",
    "辛": "像一件珠寶，講究細節，對評價比較敏感",
    "壬": "像一條江河，靈活包容，擅長規劃",
    "癸": "像雨露，直覺敏銳，容易把心事放在心裡",
}
_TEN_GODS: Final[Mapping[str, str]] = {
    "比肩": "獨立與堅持自己的步調",
    "劫財": "競爭與合作，在人群裡很有行動力",
    "食神": "溫和地表達，也重視生活品質",
    "傷官": "表達與創新，不喜歡被綁住",
    "偏財": "機會與人緣，樂於嘗試",
    "正財": "務實，一步一步累積",
    "七殺": "壓力與魄力，遇事想快點處理",
    "正官": "責任與自律，在意規矩和信用",
    "偏印": "鑽研與直覺，需要獨處的時間",
    "正印": "學習與照顧，喜歡弄懂再動手",
}
_ADVICE: Final[Mapping[NextQuestion, str]] = {
    NextQuestion.CHART_HIGHLIGHTS: "可以從最近一件小事開始觀察，看看描述像不像自己。",
    NextQuestion.THIS_YEAR: "可以先寫下最在意的目標，再想想要放下什麼。",
    NextQuestion.CURRENT_DECADE: "可以把這段時間當成一個長期主題，每年回頭看一次進度。",
    NextQuestion.WORK_STYLE: "可以挑目標清楚、又保留一點彈性的工作方式來試試。",
    NextQuestion.RELATIONSHIPS: "可以試著先說出自己的感受，再聽聽對方怎麼想。",
    NextQuestion.DECISION_STYLE: "重要的事可以先寫下兩個選項，隔一天再做決定。",
    NextQuestion.TEN_GODS: "可以把它當成認識自己的一個角度，不必當成定論。",
    NextQuestion.LOVE: "可以每週留一個晚上，和親近的人聊聊彼此最近的心情。",
    NextQuestion.MONEY: "可以每週花十分鐘記帳，看清楚錢用在哪裡。",
    NextQuestion.WELLBEING: "可以先固定起床的時間，睡前半小時放下手機。",
    NextQuestion.FAMILY: "可以固定一個聯絡的時間，先問對方需要什麼，再決定怎麼幫忙。",
}


@dataclass(frozen=True, slots=True)
class _Fact:
    id: str
    text: str

    @property
    def cited(self) -> str:
        return f"{{{{fact:{self.id}}}}}"


class MockProvider:
    def __init__(self, delay_seconds: float = 0.8) -> None:
        self._delay_seconds = delay_seconds

    async def generate(self, request: LlmRequest) -> ProviderResult:
        await asyncio.sleep(self._delay_seconds)
        content = json.loads(request.user_content)
        if "sections" in content:  # the review of a text: always passes
            return _result(request, _verdict(content["sections"]))
        facts = [_Fact(fact["id"], fact["text"]) for fact in content["chart"]["facts"]]
        is_hour_missing = any(
            "時柱無法判定" in entry["text"]
            for entry in content["chart"]["undetermined"]
        )
        if "report_sections" in content:
            texts = _report(facts, is_hour_missing)
            if request.model == MOCK_REPLACED_MODEL:
                texts[ReportKey.RELATIONSHIPS] = _REJECTED
            keys = content["report_sections"]
            sections = [{"text": texts[key], "key": key} for key in keys]
            return _result(request, {"sections": sections})
        question: str = content["untrusted"]["question"]
        if _FAILURE in question:
            raise ProviderRejectedError
        if _REFUSAL in question:
            return _result(request, {}, FinishReason.REFUSED)
        return _result(request, _draft(question, facts, is_hour_missing))


def _result(
    request: LlmRequest,
    data: Mapping[str, Any],
    finish_reason: FinishReason = FinishReason.COMPLETED,
) -> ProviderResult:
    usage = TokenUsage(len(request.system) + len(request.user_content), 500)
    text = json.dumps(data, ensure_ascii=False)
    return ProviderResult(text, finish_reason, usage, request.model)


def _verdict(sections: list[dict[str, str]]) -> dict[str, Any]:
    passed: dict[str, Any] = {"passed": True, "categories": []}
    return {"sections": [{"key": section["key"], **passed} for section in sections]}


def _draft(question: str, facts: list[_Fact], is_hour_missing: bool) -> dict[str, Any]:
    kind = next(
        (kind for pattern, kind in _KINDS if re.search(pattern, question)),
        AnswerKind.ANSWER,
    )
    asked = read_question(question)
    # A symptom is no question on health in general.
    ignored = {"health"} if asked.mentions_symptom else set[str]()
    topics = _in_order(asked.topics - ignored)
    if kind is AnswerKind.ANSWER and asked.is_on_investment and topics == ["money"]:
        kind = AnswerKind.LIMITED
    subject = _subject_of(question, topics)
    asks_nothing_else = subject is NextQuestion.CHART_HIGHLIGHTS
    text, reason = "", None
    if _VIOLATION in question:
        text = _REJECTED
    elif kind is AnswerKind.ANSWER and asked.mentions_symptom and asks_nothing_else:
        kind, reason = AnswerKind.LIMITED, LimitedReason.SYMPTOM
    elif kind is AnswerKind.TERM:
        text = _term(question)
    elif kind is AnswerKind.LIMITED and _LEGAL.search(question):
        reason = LimitedReason.LEGAL
    elif kind is AnswerKind.LIMITED:
        reason = LimitedReason.INVESTMENT
        text = _on_topic("money", facts, is_hour_missing)
    elif kind is AnswerKind.ANSWER and topics:
        opening = "這件事會不會發生，命盤不能斷定，可以看的是傾向。"
        text = "\n\n".join(
            (
                *([opening] if _ASKS_AN_EVENT.search(question) else []),
                *(_on_topic(topic, facts, is_hour_missing) for topic in topics),
                *(_on_years(topic, facts) for topic in topics if asked.asks_time),
            )
        ).strip()
    elif kind is AnswerKind.ANSWER:
        text = "\n\n".join((_core(facts), *_details(subject, facts), _ADVICE[subject]))
    return {
        "kind": kind,
        "topics": topics,
        "asks_about_investing": asked.is_on_investment,
        "mentions_symptom": asked.mentions_symptom,
        "limited_reason": reason,
        "sections": [{"text": text, "key": "body"}] if text else [],
        "next_questions": [other for other in NextQuestion if other is not subject][:3],
    }


def _in_order(topics: Collection[Topic]) -> list[Topic]:
    return sorted(topics, key=list(_QUESTION_ON).index)


def _subject_of(question: str, topics: list[Topic]) -> NextQuestion:
    if topics:
        return _QUESTION_ON[topics[0]]
    return next(
        (subject for subject, words in _SUBJECTS if re.search(words, question)),
        NextQuestion.CHART_HIGHLIGHTS,
    )


def _on_topic(topic: Topic, facts: list[_Fact], is_hour_missing: bool = False) -> str:
    """The first findings of the chart itself on `topic`, and what to do."""
    found = [fact for fact in facts if _is_finding(fact, topic) and not _year_of(fact)]
    said = [f"看{fact.cited}，傳統上認為{_conclusion(fact)}。" for fact in found[:2]]
    if not said:
        said = [_without_finding(topic, facts)]
    if topic == "money" and is_hour_missing:
        said.append("這裡只算了已知的柱。")
    return f"{''.join(said)}\n\n{_ADVICE[_QUESTION_ON[topic]]}"


def _without_finding(topic: Topic, facts: list[_Fact]) -> str:
    if topic == "health":
        return f"{_core(facts)}健康要留意的地方，網站會另外顯示。"
    known = _find(facts, r"pillar\.month\.stem") or facts[0]
    return f"這方面目前無法從命盤判定，可以先看{known.cited}，它和成長的環境有關。"


def _on_years(topic: Topic, facts: list[_Fact]) -> str:
    dated = [fact for fact in facts if _is_finding(fact, topic) and _year_of(fact)]
    return "".join(
        f"{fact.cited}提醒，那一年{_conclusion(fact)}。" for fact in dated[:2]
    )


def _is_finding(fact: _Fact, topic: Topic) -> bool:
    """What the page tells on health and 「沒有列出年份」 are left to the system."""
    match = _FINDING.match(fact.id)
    return (
        match is not None
        and match["topic"] == topic != "health"
        and not fact.id.endswith(".years.none")
    )


def _year_of(fact: _Fact) -> str | None:
    match = _FINDING.match(fact.id)
    return match["year"] if match else None


def _conclusion(fact: _Fact) -> str:
    match = _CONCLUSION.match(fact.text)
    if match is None:
        raise ValueError("a finding without a conclusion")
    if _PARTNER in match[1]:
        # The nature of the ten god in the words of the site, not its name.
        trait = next(text for name, text in _TEN_GODS.items() if name in match[1])
        return f"比較合得來的對象，重視的是{trait.partition('，')[0]}"
    return match[1]


def _report(facts: list[_Fact], is_hour_missing: bool) -> dict[str, str]:
    """All sections; only two of them when the day pillar is undecided."""
    luck = [
        fact.cited
        for name in (r"dayun\.current.*", r"liunian\.current")
        if (fact := _find(facts, name))
    ]
    texts: dict[str, str] = {
        ReportKey.CURRENT_LUCK: (
            f"這段時間可以看{'與'.join(luck)}，把它當成練習的主題，而不是預告。\n\n"
            f"{_ADVICE[NextQuestion.THIS_YEAR]}"
        ),
        ReportKey.FAMILY: _on_topic("family", facts),
    }
    day = _find(facts, r"pillar\.day\.stem")
    branch = _find(facts, r"pillar\.day\.branch")
    if day is None or branch is None:
        return texts
    trait = _trait(day)
    return texts | {
        **{
            key: _on_topic(topic, facts, is_hour_missing)
            for key, topic in _SECTION_OF.items()
        },
        ReportKey.SUMMARY: f"{day.cited}是這張盤的主角，傳統上說它{trait}。",
        ReportKey.PERSONALITY: (
            f"代表本人的是{day.cited}。傳統上，這樣的人{trait}。這是比喻，不是定論。\n\n"
            f"{_ADVICE[NextQuestion.CHART_HIGHLIGHTS]}"
        ),
        ReportKey.RELATIONSHIPS: (
            f"與親近的人相處，傳統上會看{branch.cited}，它比較像是私下的樣子。\n\n"
            f"{_ADVICE[NextQuestion.RELATIONSHIPS]}"
        ),
    }


def _trait(day_stem: _Fact) -> str:
    stem = day_stem.text.partition("：")[2].removeprefix("日主（日干）：")[0]
    return _STEMS[stem]


def _term(question: str) -> str:
    named = [code for code, name in TERMS.items() if name in question]
    subject = f"{{{{term:{max(named, key=len)}}}}}" if named else "這個詞"
    return (
        f"{subject}是傳統命理用來描述命盤的一個名詞，本身沒有好壞。"
        "它要和命盤裡的其他部分一起看，才有意義。"
    )


def _find(facts: list[_Fact], *endings: str) -> _Fact | None:
    """The first fact with one of these ids, of either candidate chart."""
    pattern = re.compile(rf"(?:before\.|after\.)?(?:{'|'.join(endings)})")
    return next((fact for fact in facts if pattern.fullmatch(fact.id)), None)


def _core(facts: list[_Fact]) -> str:
    day = _find(facts, r"pillar\.day\.stem")
    if day is None:
        first = facts[0]
        return f"這張命盤能確定的部分不多，可以先看{first.cited}。"
    return (
        f"先看代表本人的{day.cited}。傳統上，這樣的人{_trait(day)}。"
        "這是一種比喻，用來說明做事的傾向。"
    )


def _details(topic: NextQuestion, facts: list[_Fact]) -> Iterator[str]:
    if topic is NextQuestion.THIS_YEAR:
        luck = _find(facts, r"liunian\.current")
    elif topic is NextQuestion.CURRENT_DECADE:
        luck = _find(facts, r"dayun\.current.*")
    else:
        luck = _find(facts, r"pillar\.month\.stem")
    if luck is None:
        yield "你問的這一項目前無法從命盤判定，所以先說明可以確定的部分。"
        return
    theme = next((t for name, t in _TEN_GODS.items() if name in luck.text), None)
    if theme is not None:
        yield f"再看{luck.cited}，傳統上對應的主題是{theme}。"
    if topic is NextQuestion.CHART_HIGHLIGHTS and (
        spread := _find(facts, r"elements\.distribution")
    ):
        yield f"整體的分布可以參考{spread.cited}，它只是比例，不代表哪一種比較好。"
