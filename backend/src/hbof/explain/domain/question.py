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
        r"|親戚|家裡"
    ),
    "love": re.compile(
        r"先生(?!說)|太太|老公|老婆|[男女](?:朋)?友|喜歡我|愛我|合不合|親近的關係|在一起|這段關係"
    ),
}
_TIME: Final = re.compile(
    r"哪[一幾]?年|什麼時候|甚麼時候|何時|啥時|幾歲|(?:今|本)年(?!.{0,3}歲)|明年|後年|來年"
    r"|[上下]半年|[這下]個月|年底|幾月|月份|時機|流年|大運|[這下](?:一)?(?:個)?十年"
    r"|(?:未來|接下來|往後|今後|這|再等?|等)[一二兩三四五六七八九十幾0-9]{1,2}年"
    r"|[一二兩三四五六七八九十幾0-9]{1,2}年[後內]"
)
_BUSINESS: Final = re.compile(
    r"創業|開店|開公司|當老闆|自己(?:出來)?做(?!決定|主|的)|頂.{0,4}店|自立門戶|接案|合夥"
)


@dataclass(frozen=True, slots=True)
class Asked:
    topics: frozenset[Topic]
    #: Whether the question is about when.
    asks_time: bool
    #: Its answer starts with the finding on starting a business.
    is_on_business: bool


def read_question(text: str, earlier: str | None = None) -> Asked:
    """`earlier` is the last question before; it counts when `text` names no topic."""
    plain = compact(text)
    source = plain
    topics = _topics_in(plain)
    if not topics and earlier is not None:
        source = compact(earlier)
        topics = _topics_in(source)
    return Asked(
        topics=topics,
        asks_time=bool(_TIME.search(plain)),
        is_on_business=bool(_BUSINESS.search(source)),
    )


def _topics_in(text: str) -> frozenset[Topic]:
    # The family is the first of the faint: 「我和家人的關係」 is not about love.
    return frozenset(_named(_CLEAR, text) or _named(_FAINT, text)[:1])


def _named(words: Mapping[Topic, re.Pattern[str]], text: str) -> list[Topic]:
    return [topic for topic, pattern in words.items() if pattern.search(text)]
