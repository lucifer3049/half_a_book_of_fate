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
from hbof.shared.safety.normalize import compact, fold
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
_COMMON: Final = r"20[2-9][0-9]|二[〇零][二三四五六七八九][〇零一二三四五六七八九]"
_SHORT_MINGUO: Final = r"(?:民國|(?<![0-9]))1[1-9][0-9]"
_SPELLED_MINGUO: Final = r"民國一百?(?!年)[一二三四五六七八九]?十?[一二三四五六七八九]?"
_NUMBER: Final = rf"(?:{_COMMON}|{_SHORT_MINGUO}|{_SPELLED_MINGUO})"
#: One year or a part of it. In 「2027 和 2028 年」 only the last number has its 「年」.
#: The birth is no question: 「我 2001 年生」.
_ONE_YEAR: Final = re.compile(
    r"(?:今|本)年(?!.{0,3}歲)|明年|大?後年|來年|[上下]半年|[這下]個月|年底|幾月|月份|流年"
    r"|(?P<several>今明後?|明後)[兩二三23]?年"
    rf"|(?:(?P<common>{_COMMON})|(?P<minguo>{_SHORT_MINGUO}|{_SPELLED_MINGUO}))"
    rf"(?=(?:年?(?:[和跟與及或到至]|還是){_NUMBER})*+年(?!次|.{{0,4}}生))"
)
_UP_TO: Final = re.compile(r"年?(?:底|[0-9一二三四五六七八九十]{1,2}月)?[到至]")
#: Signs between two years, which `compact` would drop.
_BETWEEN_YEARS: Final = re.compile(
    r"(?<=[0-9年〇零一二三四五六七八九])\s*(?:(?P<up_to>[~〜–—-]+)|[、,/])\s*"
    r"(?=[0-9今明後]|民國|二[〇零])"
)
#: 「2027-29 年」.
_SHORT_END: Final = re.compile(r"(?<=20[2-9][0-9][到至])(?=[2-9][0-9]年)")
#: What is over, with its part of the year; 「目前年底」 is not.
_LOOKING_BACK: Final = re.compile(
    r"(?:(?<!過)去年|(?<![目以之年先提])前年)(?:的?(?:年?[初中底]|[上下]半年))?"
)
_AFTER_THIS: Final = {
    "今年": 0,
    "本年": 0,
    "這個月": 0,
    "下個月": 0,
    "明年": 1,
    "來年": 1,
    "後年": 2,
    "大後年": 3,
}
_MINGUO: Final = 1911
_DIGITS: Final = str.maketrans("〇零一二三四五六七八九", "00123456789")
_BUSINESS: Final = re.compile(
    r"創業|開店|開公司|當老闆|自己(?:出來)?做(?!決定|主|的)|頂.{0,4}店|自立門戶|接案|合夥"
)
#: What one can put time, money or care into without investing.
_NO_INVESTMENT: Final = (
    r"[人者方]|我們?的?(?:店|公司|事業|品牌|工作室|生意|餐廳)|[在於].{1,4}身上"
    r"|[在於]?(?:這[段份]|我們?的?|[他她]們?的?)?(?:自己|孩子|小孩|子女|兒女|家人|家庭"
    r"|學習|進修|教育|感情|愛情|婚姻|關係|健康|身體)(?!產業|類|股|業|公司|企業|基金)"
    r"|[在於](?:能力|技能|專業|興趣|人脈)|(?:了|更多|很多|太多|這麼多|那麼多|多少|不少"
    r"|大量)*的?(?:心力|精力|青春|時間(?=[在去來學陪跟於給]))"
)
#: Investing or trading: when to do it is no question for the chart (FR-032).
_INVESTMENT: Final = re.compile(
    rf"投資(?!{_NO_INVESTMENT})|(?:專職|全職|職業)投資[人者]"
    r"|股[票市價息利]|[台美港陸個存炒選買賣]股(?![東份權])|當沖|etf|債券|外匯"
    r"|(?<!教育|緊急|預備|退休|結婚|旅遊|旅行|買房|購屋|創業|生活|急用)基金"
    r"|期貨(?![款運物])|選擇權(?!利)|(?:加密|虛擬|數位)貨?幣|比特幣|以太幣|炒[房地幣]"
    r"|黃金(?!單身|時[期段間代]|[期年歲比週搭])|[進出]場(?!費)|加碼|停損|停利|定期定額"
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
    #: No good year for money may be told beside it, whatever the AI takes it for.
    is_on_investment: bool
    #: Those of `years_named`: everything found in them is told (FR-039).
    years: frozenset[int] = frozenset()


def read_question(
    text: str, earlier: str | None = None, *, this_year: int | None = None
) -> Asked:
    """`earlier` is the last question before; it counts when `text` names no topic.

    Without `this_year` no year is read.
    """
    plain = compact(text)
    source = plain
    mine = _without_the_body_of_others(plain)
    is_on_investment = _is_on_investment(text)
    topics = _topics_in(mine)
    if is_on_investment:
        topics |= frozenset[Topic]({"money"})
    if not topics and earlier is not None and mine == plain:
        source = compact(earlier)
        topics = _topics_in(_without_the_body_of_others(source))
        # 「那今年呢」 after a question on shares still asks when to buy.
        is_on_investment = _is_on_investment(earlier)
        if is_on_investment:
            topics |= frozenset[Topic]({"money"})
    asks_which_years = bool(_WHICH_YEARS.search(plain))
    names_a_year = _ONE_YEAR.search(_on_years(text)) is not None
    years = frozenset[int]()
    # The chart has no year of somebody else's body.
    if this_year is not None and (topics or mine == plain):
        years = years_named(text, this_year)
    return Asked(
        topics=topics,
        asks_time=asks_which_years or names_a_year,
        asks_which_years=asks_which_years,
        is_on_business=bool(_BUSINESS.search(source)),
        is_on_investment=is_on_investment,
        years=years,
    )


def _is_on_investment(text: str) -> bool:
    """Read with its punctuation: 「想投資，自己判斷」 is no 「投資自己」."""
    return bool(_INVESTMENT.search("".join(fold(text).split())))


def years_named(text: str, this_year: int) -> frozenset[int]:
    """The years a question is about; none when every year matters.

    A part of a year, such as 「下半年」, belongs to the year named before it.
    """
    if _WHICH_YEARS.search(compact(text)):
        return frozenset()
    plain = _on_years(text)
    years: list[int] = []
    end = 0
    for match in _ONE_YEAR.finditer(plain):
        named = _years_of(match, this_year)
        if not named and not years and match[0] != "流年":
            named = [this_year]
        if years and named and _UP_TO.fullmatch(plain, end, match.start()):
            years += range(years[-1], named[0])
        years += named
        end = match.end()
    return frozenset(years)


def _on_years(text: str) -> str:
    """`text` for `_ONE_YEAR`: with its lists and spans, without the years before."""
    joined = _BETWEEN_YEARS.sub(lambda m: "到" if m["up_to"] else "和", fold(text))
    return _SHORT_END.sub("20", _LOOKING_BACK.sub(" ", compact(joined)))


def _years_of(match: re.Match[str], this_year: int) -> list[int]:
    """None for a part of a year and for 「流年」."""
    if match["common"]:
        return [_number(match["common"])]
    if match["minguo"]:
        return [_number(match["minguo"].removeprefix("民國")) + _MINGUO]
    if match["several"]:
        return [this_year + "今明後".index(word) for word in match["several"]]
    after = _AFTER_THIS.get(match[0])
    return [] if after is None else [this_year + after]


def _number(text: str) -> int:
    """「2027」, 「二〇二七」, 「一一六」 and 「一百一十六」."""
    digits = text.translate(_DIGITS)
    if digits.isdecimal():
        return int(digits)
    hundreds, _, rest = digits.rpartition("百")
    tens, ten, ones = rest.rpartition("十")
    return 100 * int(hundreds or 0) + 10 * int(tens or bool(ten)) + int(ones or 0)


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
