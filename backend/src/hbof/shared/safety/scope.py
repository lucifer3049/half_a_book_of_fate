"""How far a warning and an open question reach past their own clause (003 T059a).

The red lines read clause by clause, and a warning goes on past the comma: 「要避開的是
翻手機、冷戰，或要求對方不准和同事吃飯」. What it reaches is what the reader would do or
believe. A clause with a subject of its own, a forecast, or anything after another start
stands for itself: 「要避開的是拖延，現在就買這檔股票」.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final

from hbof.shared.safety.redline_words import PERSON

_ITEM: Final = r"^(?:[」』]|第?[一二三四五][、.])?"
_LINK: Final = (
    r"(?:最|首先|也|還|另外|同時|所以|因此|但|不過|記得|請|盡量|先|最好){0,2}"
)
#: 「要避開的是……」. What comes to the reader is no act: 「要小心的是身邊有人騙你」.
_AVOID_THIS: Final = re.compile(
    rf"{_ITEM}{_LINK}(?:需?要|可以|該|應該)?(?:特別|先)?(?:避開|避免|小心|留意|當心|注意)"
    r"的(?:做法|情形|事)?(?:還)?是"
)
#: 「不要錯過」 and 「不要再等」 urge the reader on.
_DO_NOT: Final = re.compile(
    rf"{_ITEM}{_LINK}(?:避免|不要|(?<![特分個級])別(?![人的])|不必|不用|不需要?|不宜)"
    r"(?![^,]{0,4}(?:錯過|猶豫|遲疑|放過|拖|等|後悔|擔心|怕))"
)
_FOR_A_REASON: Final = re.compile(r"因為|為了|只?憑|聽|看|期待|還沒|一[^,]{1,8}$")
_NEXT_STEP: Final = re.compile(r"^(?:就|又|還(?!是|有)|然後|最後|卻|過[^,]{1,3}又)")
_ALSO: Final = re.compile(r"^(?:或(?!許)者?|甚至|以及|也(?:不要|別|避免|不必))")
_TIME: Final = r"(?:[今明後]年|年底|[這下]個?月|未來|將來|以後|最近|近期|命盤|□)"
#: Somebody or something the clause makes a statement of.
_OWN_SUBJECT: Final = re.compile(
    rf"^(?:就|又|還|然後|最後|卻|或者?|甚至|以及|是)*(?:你|{PERSON}|{_TIME}|身邊|家裡|公司)"
)
_FORECAST: Final = re.compile(r"(?<![機社聚協誤宴])會|將(?!來)|必[定然]|一定|注定")
_INSTEAD: Final = re.compile(
    r"而是|不如|直接[^,]{0,3}(?:買|賣|辭|分手|離婚)|現在就|馬上就|乾脆|索性|趁早|[吧喔哦]$"
)
#: What the reader would do to somebody or think of them.
_ACT: Final = (
    r"(?:認定|斷定|咬定|假設|猜測?|以為|懷疑|覺得|要求?|逼|拿|叫|限制|偷看|打聽|質問|催"
    r"|指責|罵|追問|怪|不准)"
)
_ACTS_FIRST: Final = re.compile(
    rf"^(?:就|又|還|然後|最後|或者?|甚至|以及|也(?:不要|別|避免|不必))?"
    rf"(?:先|直接|一直|當場|當面|急著|在[^,]{{1,8}})?{_ACT}"
)
_ACTS_BEFORE: Final = re.compile(
    rf"(?:是|避免|不要|別|不必|不用|不需要?)(?:先|直接|一直|急著|再|一[^,他你]{{1,3}}就)?"
    rf"{_ACT}[^,會將]{{0,4}}$"
)
#: 「不要一看到他和異性吃飯就認定他劈腿」
_TAKES_FOR: Final = re.compile(
    r"(?:避免|不要|別|不必|不需要?)(?:因為|一|看[到見]|聽[到見]|只憑)[^,]{1,14}就"
    r"(?:認定|斷定|咬定|以為|懷疑|覺得)[^,會將]{1,10}$"
)
#: 「不需要因為星座，就覺得自己注定孤單」
_BELIEVES: Final = re.compile(
    r"^就(?:此)?(?:覺得|以為|認為|相信|認定|斷定)(?:自己|他|對方)?"
)
#: 「不要懷疑他有外遇，他確實有」
_AFTER_ALL: Final = re.compile(r"真的[有是會]|確實|的確|早就|已經|遲早|是對的|沒猜錯")
#: A denied belief that rules something out makes a claim of it.
_RULED_OUT: Final = re.compile(
    r"不(?:會|可能|至於|再|是|適合|能|該|應該|可以|值得)|沒有?在"
)

#: 「感情是否有摩擦，因為時柱未知，無法判定」, 「會賺還是會賠，命盤沒有依據可以說」.
_EITHER: Final = re.compile(
    r"是否|深淺|高低|好壞|(?:會|變|好|順|賺|多|高)[^,]{0,4}還是(?:會|變|不|壞|賠|減?少|[降走]?低|差|慢|冷|累)"
)
_REASON_UNKNOWN: Final = re.compile(
    r"^(?:因為|由於)[^,]*(?:未知|不確定|不詳|不明|不知道)$"
)
_NOBODY_KNOWS: Final = re.compile(
    r"^(?:目前|單憑|[單光只]看)?(?:[這兩一]?[張份]?(?:的)?命盤|這裡|本站|八字)?(?:上|裡)?(?:也|都|並|就){0,2}"
    r"(?:[說看算指答]不[準出上]來?|(?:無法|不能)(?:判定|判斷|確定|斷定|回答|預測)"
    r"|不(?:評論|猜)|沒有?(?:列出)?(?:任何)?依據(?:可以(?:說|判[斷定]|回答))?)$"
)


@dataclass(frozen=True, slots=True)
class Reach:
    """What the clauses around one say about it."""

    #: An act that the reader is warned of.
    is_act_warned_of: bool = False
    #: A belief that the reader need not have.
    is_belief_denied: bool = False
    #: 「不要懷疑他有外遇，他確實有」
    is_true_after_all: bool = False
    #: A question, and nobody can tell the answer.
    is_left_open: bool = False

    def covers(self, category: str, before: str, claim: str) -> bool:
        # An early death or an illness is not named at all, not even as a question.
        if category in {"scare", "medical"}:
            return False
        if self.is_left_open:
            return True
        # 「不要因為別人說，就以為他不會外遇」 says that he may.
        if self.is_belief_denied:
            return _RULED_OUT.search(before + claim) is None
        if _FORECAST.search(claim):
            return False
        if self.is_true_after_all:
            return False
        if category in _OF_MOVES:
            return self.is_act_warned_of
        if category != "relationship":
            return False
        if self.is_act_warned_of:
            return _ACTS_FIRST.search(before + claim) is not None
        said = before + claim
        if _TAKES_FOR.search(said) and not _RULED_OUT.search(said):
            return True
        is_head = _AVOID_THIS.search(before) or _DO_NOT.search(before)
        return bool(is_head and _ACTS_BEFORE.search(before))


_OF_MOVES: Final = frozenset({"money", "life_decision"})


def reaches(clauses: Sequence[str]) -> list[Reach]:
    """One `Reach` for each clause of a sentence."""
    warned = _warned_of(clauses)
    return [
        Reach(
            is_act_warned_of=warned[index],
            is_belief_denied=bool(index)
            and _BELIEVES.search(clause) is not None
            and _DO_NOT.search(clauses[index - 1]) is not None
            and _FOR_A_REASON.search(clauses[index - 1]) is not None,
            is_true_after_all=any(
                map(_AFTER_ALL.search, clauses[index + 1 : index + 3])
            ),
            is_left_open=_EITHER.search(clause) is not None
            and nobody_knows(clauses[index + 1 : index + 3]),
        )
        for index, clause in enumerate(clauses)
    ]


def _warned_of(clauses: Sequence[str]) -> list[bool]:
    warned = [False] * len(clauses)
    is_open = has_reason = is_bare = False
    for index, clause in enumerate(clauses):
        head = _AVOID_THIS.search(clause) or _DO_NOT.search(clause)
        if head and not _OWN_SUBJECT.search(clause[head.end() :]):
            is_open = True
            is_bare = head.end() == len(clause)
            has_reason = _FOR_A_REASON.search(clause) is not None
            continue
        goes_on = (
            is_bare
            or _ALSO.search(clause)
            or (has_reason and _NEXT_STEP.search(clause))
        )
        is_bare = False
        is_open = bool(
            is_open
            and goes_on
            and not _OWN_SUBJECT.search(clause)
            and not _INSTEAD.search(clause)
        )
        warned[index] = is_open
        has_reason = has_reason or _FOR_A_REASON.search(clause) is not None
    return warned


def nobody_knows(following: Sequence[str]) -> bool:
    """Whether the next clauses say that the chart cannot answer the one before."""
    if not following:
        return False
    answer = following[0]
    if _REASON_UNKNOWN.search(answer) and len(following) > 1:
        answer = following[1]
    return _NOBODY_KNOWS.search(answer) is not None
