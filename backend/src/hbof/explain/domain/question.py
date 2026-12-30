"""What a question is about (003 T059b; FR-031, FR-038, FR-039; research R-16).

The system completes an answer by the topics that its question asks about. The AI may
add a topic, but it cannot drop one that the asking words name, so a finding is never
left out because the AI misjudged the question. A word that is missing here costs
little: the AI names the topic as well. A story around the question names topics too,
often of others: 「我先生常跟女同事聊天，我們會離婚嗎」 is not about work. Those are
only known (`Asked.topics`), so that no check takes a text on one for a mistake.

`years` has lists of its own for the topic of one clause in an AI text, and `investing`
has the words on that.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from itertools import pairwise
from typing import Final

from hbof.explain.domain.investing import (
    asks_about_investing,
    may_go_on_about_investing,
    names_an_investment,
)
from hbof.explain.domain.reading import Topic
from hbof.shared.safety.emergency import is_urgent
from hbof.shared.safety.normalize import compact, fold
from hbof.shared.safety.redline_words import PERSON
from hbof.shared.safety.referral import mentions_illness, mentions_symptom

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
        r"|交往|曖昧|告白|復合|前任|分手|脫單|單身|外遇|變心|劈腿|拆散|喜不喜歡"
    ),
    "family": re.compile(
        r"家人|家庭|家族關係|原生家|親子|父母|爸媽|子女|兒女|公婆|婆媳|手足|我們家|娘家"
        r"|過年.{0,4}回|小時候家"
    ),
    "health": re.compile(
        r"健康|身體|體質|養生|作息|熬夜|失眠|睡眠|休息|保養|器官|(?<!手上的)部位|疾病|生病|病痛|高血壓"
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
_NUMBER: Final = r"(?:(?:20[2-9][0-9]|民國1[1-9][0-9])年?|(?<![0-9])1[1-9][0-9]年)"
#: Read as a year, but not as which: 「二〇二七年」, 「丁未年」 and 「馬年」.
_SPELLED: Final = (
    r"(?:二[〇零][二三四五六七八九][〇零一二三四五六七八九]"
    r"|民國[一二三四五六七八九十百]{2,}|[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]"
    r"|[鼠牛虎兔龍蛇馬羊猴雞狗豬])年(?![紀輕])"
)
#: A birth, an age and what is over ask for no time; 「目前年底」 is not over.
_BACKGROUND: Final = re.compile(
    rf"(?:(?:{_NUMBER}|{_SPELLED})[和跟與及或到至、]?)+"
    r"(?:[0-9]{1,2}月(?:[0-9]{1,2}[日號])?)?(?:出?生(?![意活涯產命效])|次)"
    r"|(?:(?<!過)去年|(?<![目以之年先提])前年)(?:的?(?:年?[初中底]|[上下]半年))?"
    r"|今年.{0,3}歲"
)
#: Without 「年」 it may be an amount: 「2027 個客人」.
_ONE_YEAR: Final = re.compile(
    r"(?P<word>今年(?![紀輕])|本年|[明來]年|大?後年)|民國(?P<minguo>1[1-9][0-9])(?![0-9])"
    r"|(?<![0-9$])(?P<common>20[2-9][0-9])(?![0-9元塊個人位名件萬千億次份坪張台天股點字%])"
    r"|(?<![0-9])(?P<short>1[1-9][0-9])年"
)
_PART_OF_A_YEAR: Final = re.compile(r"[上下]半年|[這下]個月|年底|幾月|月份")
#: Several years, or one that is not worked out: then all of them are told.
_SEVERAL_YEARS: Final = re.compile(
    rf"今明後?|明後[兩二三23]?年|流年|{_SPELLED}|(?:{_NUMBER}|[今本明來後]年)"
    r"(?:以後|之後|起(?![伏落])|[~〜–—到至-]+[0-9]{2}年)"
)
_AFTER_THIS: Final = {
    "今年": 0,
    "本年": 0,
    "明年": 1,
    "來年": 1,
    "後年": 2,
    "大後年": 3,
}
_MINGUO: Final = 1911
_BUSINESS: Final = re.compile(
    r"創業|開店|開公司|當老闆|自己(?:出來)?做(?!決定|主|的)|頂.{0,4}店|自立門戶|接案|合夥"
)
#: 「1,000」 may fall apart: a number is no topic.
_BETWEEN_SENTENCES: Final = re.compile(r"(?<=[。!?\n])")
_BETWEEN_CLAUSES: Final = re.compile(r"[,;:。!\s…~]+")
#: The words of a question or of a request. What is left out here still counts with a
#: question mark. 「他什麼都不說」, 「這幾年」 and 「動不動」 ask for nothing.
_ASKS: Final = re.compile(
    r"嗎|呢$|怎[麼樣](?!.{0,5}[都也])|如何|(?<!沒)[什甚]麼(?!都|也|的$)|啥|哪"
    r"|(?<![這好前過近十有])幾[歲年月時個]|為何|(?!動不動|時不時)(.)不\1|有沒有|是否|能否|可否"
    r"|想[問知]|請問|(?<!去)請教(?![過了])|想了解|[幫替]我(?:看|算|分析|解)(?!過)|告訴我"
    r"|(?:適合|該|選|是要).{0,10}還是"
)
#: 「家裡一直問我怎麼還不結婚」 and 「沒吵過什麼架」 are told, not asked.
_TELLS: Final = re.compile(r"(?<![想請])問我|(?<!有)沒.{0,3}[什甚]麼")
#: 「也想買股票」, not 「我老公想買」. Beside an investment a wish is a question too.
_WISHES: Final = re.compile(
    r"(?:^|[我也又還都就但並])(?:想(?!知道|問|到|過)|打算|考慮|準備)"
)
#: A clause that asks without saying what about: 「可以嗎」, 「我該跟嗎」 and
#: 「現在是好時機嗎」.
_ONLY_ASKS: Final = re.compile(
    r"^(?:這樣|這|那|我們?|現在|目前|今年|明年){0,3}(?:(?:可以|可不可以|好|好不好|行|行不行"
    r"|適合|適不適合|應?該|該不該|要|要不要|值得|划算|划不划算|妥當|會賺|會賠|如何|怎麼樣)"
    r"(?:買|賣|投|做|跟|進場)?|是不?是?(?:個|一個)?(?:好|對)的?(?:時機|時候))[嗎呢]?$"
)
#: 「想進修或買股票」 wishes for more than the investment.
_OR: Final = re.compile(r"或|還是|以及|同時|順便")
#: What is no question on an investment.
_BESIDE_MONEY: Final = frozenset[Topic](("work", "love", "family", "health"))
#: What may stand beside a topic in a clause that only names it: 「關於我的工作，」.
_BESIDE_A_TOPIC: Final = re.compile(
    r"關於|有關|至於|對於|說到|講到|談到|還有|以及|另外|首先|再來|方面|這塊|部分|問題|的事情?|這件事"
    r"|運勢|運氣|運|狀況|情況|發展|關係|相處|緣分|[今明後]年|這幾年|最近|目前|未來|接下來"
    r"|我們?|自己|本人|命盤|八字|[的和跟與及或上呢]"
)

#: The parts of a question on the whole chart. A clause has to consist of them alone, so
#: one word that is not here makes it another question: then its answer stays as it is.
_LEADS_IN: Final = (
    r"(?:那麼?|所以|老實說|坦白說|整體(?:來說|來看|而言)|你(?:覺得|認為|看)|告訴我"
    r"|請問|我?想請問|我?(?:想知道|想問|想了解)"
    # 「幫我算命好不好」 asks for a reading.
    r"|(?:可以|能|請)?[幫替]我(?:看看?|算算?|分析)(?:一下)?(?=[我這哪整]|$))"
)
_READER: Final = r"(?:我(?:自己|本人)?|自己|本人)"
#: Up to whose chart it is: 「請問我這張」.
_SUBJECT: Final = (
    rf"^{_LEADS_IN}{{0,3}}(?:為什麼|是不是)?"
    rf"(?P<reader>{_READER})?的?(?:這[張個份]?的?)?"
)
_CHART: Final = r"(?:(?<!算)(?:命[盤格]|八字)|(?<=[張份的])盤)"
_WHOLE: Final = (
    rf"(?:{_CHART}|(?<!算)命運?|整體|整張|整個|運勢|一生|此生|終身|[一這]輩子)"
    r"(?:來說|來看|而言|裡面?|中|上)?的?"
)
_HOW_MUCH: Final = (
    r"(?:到底|究竟|大概|大致|真的|其實|天生|為什麼|怎麼(?!樣)|[這那]麼|比較|特別|應該|需要|容易"
    r"|[還是不很太最更會算該要得都有]){0,6}"
)
_GOOD_OR_BAD: Final = r"(?:好|壞|差|糟|苦|順利?|(?:如何|怎麼?樣)(?!算))"
_CARE: Final = r"(?:小心|注意|留意|當心|擔心)"
#: 「弱」 only of a side: how strong a chart is, this site does not judge.
_STANDS_OUT: Final = (
    rf"{_HOW_MUCH}(?:{_GOOD_OR_BAD}|{_CARE}|旺|弱|強|加強|有利|不利|吃虧)"
)
_SIDE: Final = r"哪(?:[一幾]個?|個|些)?(?:方面|部分|面向)(?:的?運[氣勢])?"
#: These may also be of a room, a town or the body.
_PLACE: Final = r"(?:哪裡|[什甚]麼地方|哪(?:[一幾]個?|個|些)?(?:地方|領域))(?!算)"
_ENDS: Final = r"[嗎呢啊的]{0,2}$"


def _which(places: str) -> str:
    """「哪方面最要小心」, 「最弱的是哪方面」 or 「需要注意哪些方面」."""
    return (
        rf"(?:(?:{_HOW_MUCH}{places}{_STANDS_OUT}){{1,3}}"
        rf"|{_STANDS_OUT}的(?:地方)?是?{places}|{_HOW_MUCH}{_CARE}{places})"
    )


#: Each names in `whole` what is asked about, if anything.
_ON_THE_WHOLE_CHART: Final = (
    # 「我的命好不好」
    re.compile(
        rf"{_SUBJECT}(?P<whole>(?:{_HOW_MUCH}{_WHOLE}){{1,3}})"
        rf"(?:{_HOW_MUCH}{_GOOD_OR_BAD}){{1,4}}{_ENDS}"
    ),
    # 「我是好命還是歹命」
    re.compile(
        rf"{_SUBJECT}(?P<whole>(?:{_HOW_MUCH}(?:[好歹苦]命|命苦)){{1,2}}){_ENDS}"
    ),
    # 「我這張命盤哪方面最要小心」
    re.compile(rf"{_SUBJECT}(?P<whole>(?:{_WHOLE}){{0,3}}){_which(_SIDE)}{_ENDS}"),
    # 「我命盤哪裡最弱」: only right behind 「我的」 or 「這張」.
    re.compile(
        rf"{_SUBJECT}(?<=[我己人的這張個份])(?P<whole>{_CHART}(?:裡面?|中|上)?的?)"
        rf"{_which(_PLACE)}{_ENDS}"
    ),
)
#: What asks for no more than the clause before: 「為什麼」, 「要注意什麼」.
_GOES_ON: Final = re.compile(
    rf"^{_LEADS_IN}{{0,3}}(?:我?(?:為什麼|(?:可以|應?該|要)?怎麼(?:辦|做|改善|調整)"
    r"|有?(?:需要|應?該|要)?特?別?(?:注意|小心|留意)什麼|有什麼(?:建議|要注意的)))?呢?$"
)
_ONLY_LEADS_IN: Final = re.compile(rf"^{_LEADS_IN}{{1,3}}$")
#: Whose chart it may be instead of that of the reader.
_OTHERS: Final = re.compile(rf"{PERSON}|她|公婆|[爸媽爹娘]|我們|咱|寶寶|嬰兒")


@dataclass(frozen=True, slots=True)
class Asked:
    #: Everything it mentions, also in a story around the question.
    topics: frozenset[Topic]
    #: What the clauses that ask name, and the same for their whole sentences. One that
    #: names nothing points at the rest of its sentence, also in the first.
    in_clauses: frozenset[Topic]
    in_sentences: frozenset[Topic]
    #: What only the clauses name that neither ask nor wish for anything. An investment
    #: counts as money. When nothing but an investment is asked about, and no topic is
    #: named beside it, all others: the AI may see one in the story.
    in_story: frozenset[Topic]
    #: Whether the question is about when: then every year of its topics is told.
    asks_time: bool
    #: The one year it names; without a topic only this one is told (FR-039).
    only_year: int | None
    #: Its answer starts with the finding on starting a business.
    is_on_business: bool
    #: No good year for money may be told beside it. The AI may find it as well.
    is_on_investment: bool
    #: Nothing but how good the chart is, or which side of it: then bad news on a topic
    #: is the answer, and opens it (FR-038). When unsure it is not.
    is_on_whole_chart: bool
    #: Somebody has one now. An earlier question had its reminder already (FR-040).
    mentions_symptom: bool
    #: One of those that cannot wait, which counts as a symptom too (OD-16).
    is_urgent: bool
    #: It tells of a pregnancy or an illness, or goes on about a question that did, or
    #: about a symptom: the notice on health would read as the reason (FR-040, OD-16).
    is_beside_illness: bool

    def about(self, named: Collection[Topic]) -> frozenset[Topic]:
        """The topics whose findings the reader has to get; the AI names `named`.

        When it has found none, a clause that asks may point at the rest of its
        sentence though it has a topic.
        """
        in_question = self.in_clauses if named else self.in_sentences
        money = frozenset[Topic]({"money"} if self.is_on_investment else ())
        return frozenset(named) | in_question | money


def read_question(
    text: str, earlier: Sequence[str] = (), *, this_year: int | None = None
) -> Asked:
    """`earlier` are the questions before, the oldest first.

    They count when `text` names no topic. Without `this_year` no year is worked out.
    """
    source = text
    mine = _without_the_body_of_others(compact(text))
    is_on_others = mine != compact(text)
    topics = _topics_in(mine)
    # A question on health itself has its notice, whatever came before it.
    goes_on = "health" not in topics and _goes_on_about_an_illness(earlier)
    is_on_investment = _is_on_investment(text)
    names_no_other = not is_on_others and set(_named(_CLEAR, mine)) <= {"money"}
    if names_no_other and may_go_on_about_investing(text):
        # However many turns ago: 「那 2028 年呢」 still asks when to buy.
        is_on_investment |= any(map(_is_on_investment, earlier))
    if not is_on_others and not topics:
        source = _last_with_a_topic(earlier) or source
        topics = _topics_in(_without_the_body_of_others(compact(source)))
    clauses = _clauses_of(source)
    in_clauses, in_sentences = _asked_in(clauses)
    topics |= in_clauses | in_sentences
    if is_on_investment:
        topics |= frozenset[Topic]({"money"})
    in_story = topics - _wanted_in(clauses, topics, is_on_investment)
    if is_on_investment and _asks_only_to_invest(_clauses_of(text)):
        in_story = in_story - {"money"} or _BESIDE_MONEY
    has_symptom = _tells_of_a_symptom(text)
    if has_symptom and "health" in in_story:
        # What is asked beside it is not about health, for which there are no years.
        topics -= {"health"}
        in_clauses -= {"health"}
        in_sentences -= {"health"}
    asks_time, only_year = _time_of(text, this_year)
    if is_on_others and not topics:
        asks_time, only_year = False, None  # the chart has no year of their body
    names_a_topic = source is text and bool(in_clauses | in_sentences)
    is_on_something = names_a_topic or asks_time or is_on_investment
    return Asked(
        topics=topics,
        in_clauses=in_clauses,
        in_sentences=in_sentences,
        in_story=in_story,
        asks_time=asks_time,
        only_year=only_year,
        is_on_business=bool(_BUSINESS.search(compact(source))),
        is_on_investment=is_on_investment,
        is_on_whole_chart=not is_on_something and _is_on_whole_chart(text, earlier),
        mentions_symptom=has_symptom,
        is_urgent=is_urgent(text),
        is_beside_illness=goes_on or mentions_illness(text),
    )


def _tells_of_a_symptom(text: str) -> bool:
    return mentions_symptom(text) or is_urgent(text)


def _goes_on_about_an_illness(earlier: Sequence[str]) -> bool:
    """Whether one of `earlier` told of it, back to the last that has a topic."""
    last = _last_with_a_topic(earlier)
    for text in reversed(earlier):
        if mentions_illness(text) or _tells_of_a_symptom(text):
            return True
        if text == last:
            break
    return False


def _is_on_investment(text: str) -> bool:
    return asks_about_investing(text, lambda clause: bool(_topics_in(compact(clause))))


def _is_on_whole_chart(text: str, earlier: Sequence[str]) -> bool:
    """Whether all that `text` asks is how good the chart of the reader is.

    After a story, or an earlier question, 「哪方面最要小心」 may be about that, and
    「命好不好」 about somebody in it. Then it has to say 「我的命」, and not whether it
    「會好」: that may be the effect of what was told.
    """
    if _OTHERS.search(compact(text)):
        return False
    clauses = [clause for sentence in _clauses_of(text) for clause in sentence]
    asking = [clause.words for clause in clauses if clause.asks]
    found = [match for words in asking if (match := _on_the_whole_chart(words))]
    others = [words for words in asking if not _on_the_whole_chart(words)]
    if not found or not all(map(_GOES_ON.match, others)):
        return False
    is_told = any(
        not clause.asks and not _ONLY_LEADS_IN.match(clause.words) for clause in clauses
    )
    return not (is_told or earlier) or any(map(_is_on_the_reader, found))


def _on_the_whole_chart(words: str) -> re.Match[str] | None:
    found = (pattern.match(words) for pattern in _ON_THE_WHOLE_CHART)
    return next(filter(None, found), None)


def _is_on_the_reader(match: re.Match[str]) -> bool:
    return bool(match["reader"] and match["whole"]) and "會" not in match[0]


def _last_with_a_topic(earlier: Sequence[str]) -> str:
    """「為什麼」 in between changes nothing, a question on the body of others does."""
    for text in reversed(earlier):
        mine = _without_the_body_of_others(compact(text))
        if mine != compact(text) or _topics_in(mine):
            return text
    return ""


@dataclass(slots=True)
class _Clause:
    #: Without the body of others.
    words: str
    asks: bool


def _asked_in(
    sentences: Sequence[Sequence[_Clause]],
) -> tuple[frozenset[Topic], frozenset[Topic]]:
    """The topics of the clauses that ask, and those of the sentences they are in.

    When nothing asks, it is the last sentence that names a topic.
    """
    asking = [each for each in sentences if any(clause.asks for clause in each)]
    if not asking:
        named = [topics for each in sentences if (topics := _topics_of(each))]
        last = named[-1] if named else frozenset[Topic]()
        return last, last
    in_clauses, in_sentences = set[Topic](), set[Topic]()
    for sentence in asking:
        named = _topics_of_each(clause for clause in sentence if clause.asks)
        told = _topics_of(sentence)
        # 「工作不順，該怎麼辦？還有感情會好嗎？」: each for itself.
        in_clauses |= named or told
        # A person counts only where nothing else is named, perhaps in the clause alone.
        in_sentences |= named | told
    return frozenset(in_clauses), frozenset(in_sentences)


def _wanted_in(
    sentences: Sequence[Sequence[_Clause]],
    topics: frozenset[Topic],
    is_on_investment: bool,
) -> frozenset[Topic]:
    """The topics of the clauses that ask or wish; all of them when none does."""
    clauses = [
        clause
        for sentence in sentences
        for clause in sentence
        if clause.asks or _WISHES.search(clause.words)
    ]
    if not clauses:
        return topics
    wanted = _topics_of_each(clauses)
    if is_on_investment:
        wanted -= {"money"}
        # 「我老公想買比特幣，可以嗎」 asks about what stands before it.
        pointed_at = [
            clause
            for sentence in sentences
            if any(_ONLY_ASKS.match(clause.words) for clause in sentence)
            for clause in sentence
        ]
        if any(names_an_investment(each.words) for each in (*clauses, *pointed_at)):
            wanted |= frozenset[Topic]({"money"})
    return wanted


def _asks_only_to_invest(sentences: Sequence[Sequence[_Clause]]) -> bool:
    """Whether every question only points at an investment that stands before it.

    「先生叫我買基金，該買嗎」 does, whoever else is in it (QA-038). In 「先生買股票
    賠錢，我要離婚，好嗎」 something else stands in between.
    """
    is_after_one = has_asked = False
    for clause in (clause for sentence in sentences for clause in sentence):
        # 「我先生反對」 is no other subject, only a person.
        others = set(_named(_CLEAR, clause.words)) - {"money"}
        if _ONLY_ASKS.match(clause.words):
            if not is_after_one:
                return False
            has_asked = True
        elif names_an_investment(clause.words):
            is_wish = _WISHES.search(clause.words) is not None
            if clause.asks or (is_wish and (others or _OR.search(clause.words))):
                return False
            is_after_one = True
        elif clause.asks or _WISHES.search(clause.words):
            return False
        elif others:
            is_after_one = False
    return has_asked


def _topics_of_each(clauses: Iterable[_Clause]) -> frozenset[Topic]:
    return frozenset[Topic]().union(*(_topics_in(clause.words) for clause in clauses))


def _clauses_of(text: str) -> list[list[_Clause]]:
    """Of every sentence."""
    split = [
        [clause for clause in _BETWEEN_CLAUSES.split(sentence) if compact(clause)]
        for sentence in _BETWEEN_SENTENCES.split(fold(text))
    ]
    # Over all of them at once: whose body it is may stand in the clause before.
    plain = "\n".join(compact(clause) for sentence in split for clause in sentence)
    words = iter(_without_the_body_of_others(plain).split("\n"))
    sentences = [
        [_Clause(next(words), _is_question(clause)) for clause in sentence]
        for sentence in split
        if sentence
    ]
    _join_names([clause for sentence in sentences for clause in sentence])
    return sentences


def _join_names(clauses: Sequence[_Clause]) -> None:
    """One that only names a topic is part of the question beside it.

    「我的財運，今年好嗎」, or 「哪個比較重要，工作還是感情」.
    """
    for order in (clauses[::-1], clauses):
        for beside, clause in pairwise(order):
            clause.asks |= beside.asks and _only_names_a_topic(clause.words)


def _topics_of(sentence: Iterable[_Clause]) -> frozenset[Topic]:
    return _topics_in("\n".join(clause.words for clause in sentence))


def _is_question(clause: str) -> bool:
    words = compact(clause)
    return "?" in clause or (bool(_ASKS.search(words)) and not _TELLS.search(words))


def _only_names_a_topic(clause: str) -> bool:
    rest = clause
    for words in (*_CLEAR.values(), *_FAINT.values()):
        rest = words.sub("", rest)
    return rest != clause and not _BESIDE_A_TOPIC.sub("", rest)


def _time_of(text: str, this_year: int | None) -> tuple[bool, int | None]:
    """Whether `text` is about when, and the year if it names exactly one."""
    plain = _BACKGROUND.sub(" ", "".join(fold(text).split()))
    if _WHICH_YEARS.search(compact(plain)) or _SEVERAL_YEARS.search(plain):
        return True, None
    named = [*_ONE_YEAR.finditer(plain)]
    if not named and not _PART_OF_A_YEAR.search(plain):
        return False, None
    if this_year is None:
        return True, None
    # A part of a year belongs to the year it is named with, or to this one.
    years = {_year_of(match, this_year) for match in named} or {this_year}
    return True, years.pop() if len(years) == 1 else None


def _year_of(match: re.Match[str], this_year: int) -> int:
    if match["word"]:
        return this_year + _AFTER_THIS[match["word"]]
    if match["common"]:
        return int(match["common"])
    return int(match["minguo"] or match["short"]) + _MINGUO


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
