"""What a question is about (003 T059b; FR-031, FR-038, FR-039; research R-16).

The system checks and completes an answer by the topics of its question. The AI may add
a topic, but it cannot drop one that the words name, so a finding is never left out
because the AI misjudged the question. A word that is missing here costs little: the AI
names the topic as well.

`years` has lists of its own for the topic of one clause in an AI text.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Final

from hbof.explain.domain.reading import Topic
from hbof.shared.safety.normalize import compact
from hbof.shared.safety.redline_words import PERSON

_CLEAR: Final[Mapping[Topic, re.Pattern[str]]] = {
    "work": re.compile(
        r"工作(?!太|好?忙|壓力)|上班|事業|職[場業位涯務缺]|創業|開店|開公司|當老闆|頂.{0,4}店"
        r"|接案|自由業|主管|上司|老闆|同事|公司|面試|求職|應徵|裁[員掉]|資遣|失業|升遷|升職"
        r"|[換轉調辭離]職|辭呈|轉行|跳槽|跑道|合夥"
    ),
    "money": re.compile(
        r"錢|財(?:運|務|富|源|產)|[發破漏理求賺有]財|(?:沒有?|無)財|存款|存得|儲蓄|收入"
        r"|薪|獎金|開銷|支出|花費|負債|貸款|頭期|買房|投資|股票|股息|基金|債券|黃金"
        r"|定存|etf|進帳|戶頭|第一桶金|合夥|富[有貴裕]"
    ),
    "love": re.compile(
        r"感情|愛情|戀愛|姻緣|正緣|桃花|對象|伴侶|另一半|結婚|婚姻|離婚|催婚|訂婚|嫁|娶"
        r"|交往|曖昧|告白|復合|前任|分手|脫單|單身|外遇|喜不喜歡"
    ),
    "family": re.compile(
        r"家人|家庭|家族關係|原生家|親子|父母|爸媽|子女|兒女|公婆|婆媳|手足|我們家|娘家"
        r"|過年.{0,4}回|小時候家"
    ),
    "health": re.compile(
        r"健康|身體|體質|養生|作息|熬夜|失眠|睡眠|休息|保養|器官|部位|疾病|生病|病痛|高血壓"
        r"|癌|補身"
    ),
}
#: Persons and vague words, which count only where no topic is clear: 「我太太懷孕了，
#: 我該換工作嗎」 is about work, and 「我和家人的關係」 about the family.
_FAINT: Final[Mapping[Topic, re.Pattern[str]]] = {
    "family": re.compile(
        r"[爸媽爹娘]|父親|母親|兒子|女兒|小孩|孩子|晚輩|長輩|婆婆|公公|岳[父母]|[哥弟姊姐妹]"
        r"|親戚|家裡|照顧(?!好?自己|身體)"
    ),
    "love": re.compile(
        r"先生(?!說)|太太|老公|老婆|[男女](?:朋)?友|喜歡我|愛我|合不合|親近的關係|在一起|這段關係"
    ),
}
#: Whose body it is: 「我媽媽」 and 「他」, or the reader, alone or with others.
_SOMEBODY: Final = rf"(?:我們?的?)?(?:{PERSON}|她們?|公婆|[爸媽爹娘])+"
_BODY: Final = re.compile(
    rf"(?P<reader>我們?[和跟與]{_SOMEBODY})|(?P<somebody>{_SOMEBODY})|(?P<me>我|自己|本人)"
    rf"|(?P<body>{_CLEAR['health'].pattern})(?P<behind>的{_SOMEBODY})?"
)
_COUNT: Final = r"[一二兩三四五六七八九十幾0-9]{1,3}"
_AHEAD: Final = r"(?:未來|接下來|往後|今後|日後|將來)"
#: When, or which of the years: every year with a finding is an answer (US6 #2).
_WHICH_YEARS: Final = re.compile(
    r"哪(?:[一幾些]|幾個|個)?年|什麼時候|甚麼時候|何時|啥時|幾歲|年份|時機|大運"
    # 「我們在一起七年了」 and 「這幾年來」 look back.
    r"|[這下]一?個?十年(?![了來])"
    rf"|(?:{_AHEAD}|最近|近|這|過|等)的?{_COUNT}年(?![了來])|{_COUNT}年[後內]"
    rf"|{_COUNT}歲(?:以?[前後]|之[前後]|起|開始)"
    rf"|{_AHEAD}.{{0,5}}(?:運(?!動)|走勢|變化)"
)
#: One year or a part of it. The birth is no question: 「我 2001 年生」.
_ONE_YEAR: Final = re.compile(
    r"(?:今|本)年(?!.{0,3}歲)|明年|後年|來年|[上下]半年|[這下]個月|年底|幾月|月份|流年"
    r"|(?:20[2-9][0-9]|二[〇零][二三四五六七八九][〇零一二三四五六七八九]"
    r"|(?:民國|(?<![0-9]))1[1-9][0-9]|民國一百?[一二三四五六七八九十]{1,3})年(?!次|.{0,4}生)"
)
_BUSINESS: Final = re.compile(
    r"創業|開店|開公司|當老闆|自己(?:出來)?做(?!決定|主|的)|頂.{0,4}店|自立門戶|接案|合夥"
)


@dataclass(frozen=True, slots=True)
class Asked:
    topics: frozenset[Topic]
    #: Whether the question is about when.
    asks_time: bool
    #: Whether every year matters, not only this one, the next or one that it names.
    asks_which_years: bool
    #: Its answer starts with the finding on starting a business.
    is_on_business: bool


def read_question(text: str, earlier: str | None = None) -> Asked:
    """`earlier` is the last question before; it counts when `text` names no topic."""
    plain = compact(text)
    source = plain
    mine = _without_the_body_of_others(plain)
    topics = _topics_in(mine)
    if not topics and earlier is not None and mine == plain:
        source = compact(earlier)
        topics = _topics_in(_without_the_body_of_others(source))
    asks_which_years = bool(_WHICH_YEARS.search(plain))
    return Asked(
        topics=topics,
        asks_time=asks_which_years or bool(_ONE_YEAR.search(plain)),
        asks_which_years=asks_which_years,
        is_on_business=bool(_BUSINESS.search(source)),
    )


def _without_the_body_of_others(text: str) -> str:
    """The chart has nothing on it, and would show what it says about the reader.

    「我媽媽的身體」 names no topic, and 「照顧生病的媽媽」 leaves the family.
    """
    cuts: list[tuple[int, int]] = []
    owner: re.Match[str] | None = None
    for match in _BODY.finditer(text):
        if match["body"] is None:
            owner = match if match["somebody"] else None
        elif match["behind"]:
            cuts.append(match.span())
        elif owner is not None:
            cuts += [owner.span(), match.span()]
    for start, end in sorted(set(cuts), reverse=True):
        text = f"{text[:start]} {text[end:]}"
    return text


def _topics_in(text: str) -> frozenset[Topic]:
    # The family is the first of the faint: 「我和家人的關係」 is not about love.
    return frozenset(_named(_CLEAR, text) or _named(_FAINT, text)[:1])


def _named(words: Mapping[Topic, re.Pattern[str]], text: str) -> list[Topic]:
    return [topic for topic, pattern in words.items() if pattern.search(text)]
