"""When the only bad sentence of a rewrite may go (003 T062a; FR-013, OD-12).

In the paid run every rewrite that was turned down had one bad sentence left, and the
reader got a fixed text for it. Now that sentence goes, once, and both checks read what
is left from the start. It goes only where the rest does not need it: a rule that asks
too much costs a fixed text as before, and one that asks too little a text that says
something else.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Final

from hbof.explain.application.ai_review import POINTS_BACK
from hbof.explain.application.changes import Change, changed_texts
from hbof.explain.application.rewrite import Rejected, sentences_of

#: It goes on from the sentence before it, or gives the reason for that one.
_GOES_ON: Final = re.compile(
    r"\W*(?:因此|因而|所以|於是|結果|但|不過|可是|然而|只是|卻|而|並(?!不|非|沒)|反|相反"
    r"|否則|不然|要不然|同樣|同理|一樣|另外?一|其[中次餘他]|再[來者]|接著|然後|之後"
    r"|尤其|特別是|例如|比如|譬如|像是|好比|換句話說|也就是|意思是|依據|原因|理由|影響"
    r"|[做辦]法|方[法式]|[前後兩]者"
    r"|(?:[好壞]處|[優缺]點|風險|代價|例外)[則就也]?[是在])"
)
#: 「可以先把這件事寫下來」. Behind a comma it may be about its own sentence.
_NAMES_ANOTHER: Final = re.compile(
    r"[^，,；;：:]*?(?:[這那它她]|(?<!其)他(?!人)|(?<!彼)此(?!外))"
)
#: Its time, its people or its problem is the one of the sentence before it.
_SAME_MATTER: Final = re.compile(
    r"\W*(?:到時|屆時|當[時下天日月年]|[隔次翌]年|同一|對方|雙方|兩[邊方人]|相?對應|相應"
    r"|(?:因應|應對|化解|解決|處理|面對|改善)的?(?:[做辦]法|方[法式]))"
)
_IF: Final = r"(?:就算|即[使便]|縱[使然]|哪怕|萬一|如果|要是|假[如使]|倘若|若)"
_NOTHING_MORE: Final = r"(?:也|都|(?!\w))"
#: 「不用太擔心」, 「就算是真的」, 「真的發生時」 leave out what they are about, because
#: the sentence before said it. 「不用擔心開銷」 and 「就算忙」 say it themselves.
_ANSWERS: Final = re.compile(
    r"\W*[你也都先請]*(?:"
    r"(?:不[用必該要]|不需要?|[無毋][須需]|別)(?:太|過[度於]|一直|特別|先|再)*"
    r"(?:擔[心憂]|害?怕|緊張|慌|焦慮|煩惱|自責|難過|灰心|氣餒|沮喪|失望|悲觀|洩氣"
    r"|[在介]意|當真|想太多|往心裡去|放在?心上)[了啦喔]?(?!\w)"
    r"|(?:可以|大可)?放心[吧了]?(?!\w)|沒(?:關係|事)的?(?!\w)|好在|[幸還]好"
    r"|所幸|好消息"
    rf"|{_IF}?(?:真的?|確實|果真)?(?:發生|[遇碰][到上]|出現|成真)"
    rf"(?:[了過]*(?:的?時候?(?!機|間)|的話)|[了過]?{_NOTHING_MORE})"
    rf"|{_IF}(?:是?真的|[是會有]){_NOTHING_MORE}"
    rf"|{_IF}?真的?[要想會]\w(?:時|的話)?(?!\w))"
)
#: It takes something back from the sentence before it, which says more without it.
_LIMITS: Final = re.compile(
    r"\W*(?:但|不過|可是|然而|只是|卻|而(?!且)|反|相反|另外?一方面|當然|前提|除非"
    r"|(?:比較|最?主要|最大|唯一)?的?(?:缺點|壞處|代價|例外|風險[則就也]?[是在])"
    r"|(?:比較|特別|唯一|需|還|也|值得)*要?(?:[注留]意|小心)的(?:是|地方|[一兩]?點)"
    r"|只有.*才)"
)
#: The next sentence is its list or its answer.
_ANNOUNCES: Final = re.compile(r"以下|如下|下[列面]|[：:？?][」』”\"）)\s]*$")
#: 「一、」, 「2.」, 「第三，」: the numbers would have a gap.
_NUMBERED: Final = re.compile(
    r"\s*(?:第\s*[一二三四五六七八九十\d]|[（(]?[一二三四五六七八九十\d]{1,3}[、.．)）:：]|[①-⑳]"
    r"|[一二三四五][是來]|其[一二三四五])"
)
#: The first of a list: what stands before it says what the list is about.
_FIRST: Final = re.compile(
    r"\s*(?:第\s*[一1](?![\d次年份眼時])|[（(]?[一1][、.．)）:：](?!\d)|①|其一|一[是來]|首先)"
)
#: An item with a place and no number: without it nothing is missing, unless they were
#: counted before.
_PLACED: Final = re.compile(r"\W*(?:首先|其次|再[來者]|接著|最後|另)")

_SIZES: Final[Mapping[str, int]] = {
    **{digit: size for size, digit in enumerate("二三四五六七八九", start=2)},
    **{str(size): size for size in range(2, 10)},
    # 「幾」 is two or more.
    **dict.fromkeys("兩幾", 2),
}
_SIZE: Final = f"(?P<size>[{''.join(_SIZES)}])"
#: What a list has so many of. 「兩個人」, 「三個月」 and 「十點半」 are no lists.
_THINGS: Final = (
    r"(?:[項件種類層樣步者]|點(?![半多前後鐘])|方[面向]|部分"
    r"|個(?!人|小?孩|[兒女]|朋友|[同客主]|月|星期|禮拜|小時|鐘頭|晚上|字))"
)
#: 「兩項放在一起看」 needs the two sentences before it.
_COUNTS_BACK: Final = re.compile(
    rf"\W*[把將]?(?:以上|上[面述]|前面)?[這那]?{_SIZE}{_THINGS}"
)
#: 「有兩個原因。」, 「要注意三件事：」. 「這兩件事」 looks back.
_PROMISES: Final = re.compile(
    r"(?:有|做|試|[注留]意|小心|記[住得]|分[成為]?|從|看|(?<!這)是|靠|[給供]|準備|抓住|掌握|把握)"
    rf"[^，,；;：:。這那完]{{0,6}}{_SIZE}(?:{_THINGS}[^，,；;：:。]{{0,10}}|(?<=有.))"
    r"[。！!：:」』”）)\s]*$"
)

_SUBJECTS: Final[Mapping[str, str]] = {
    "work": r"工作|事業|職[場涯務位]|上班|創業|求職|主管|老闆|同事|公司",
    "money": r"錢|理財|財[務運富]|收入|開銷|支出|花費|存款|投資",
    "love": r"感情|愛情|戀愛|婚姻|伴侶|另一半|對象|交往|桃花|[男女]朋?友",
    "family": r"家[人庭裡中]|父母|爸媽|長輩|孩子|小孩|親子",
    "health": r"健康|身體|作息|睡眠|體力",
    "people": r"人際|人緣|(?<![男女])朋友",
    "study": r"學習|學業|讀書|考試|進修",
}
_ANY_SUBJECT: Final = "|".join(_SUBJECTS.values())
#: The page shows the topic of such a code: 「2027 年感情，不利」.
_CITED: Final = re.compile(r"\{\{fact:[^}]*?\b(work|money|love|family|health)\.")
_FIRST_CLAUSE: Final = re.compile(r"(?:\{\{[^}]*\}\}|[^，,；;：:。{])*")
#: 「感情方面」, 「工作上」, 「至於搬家」
_FRAME: Final = re.compile(
    r"\W*(?:至於|關於|說到(?!底)|談到|講到|提到"
    r"|[^，,；;：:。{]{1,8}?(?<![一兩各多這那])方面"
    rf"|[^，,；;：:。{{]{{0,4}}?(?:{_ANY_SUBJECT})[^，,；;：:。{{]{{0,3}}?"
    r"(?:上(?![班週個次月])|這一?[塊部]|部分|層面))"
)
#: It names a subject at once, or leaves the last one behind.
_HAS_ITS_OWN: Final = re.compile(
    rf"\W*(?:(?:你的?|[和跟與])?(?:{_ANY_SUBJECT})|整體|總[之結的]|綜合)"
)


def leave_out(rejected: Rejected) -> str | None:
    """The text without its only bad sentence; `None` where that may not go."""
    if not rejected.is_located:
        return None
    marked = [n for n, part in enumerate(rejected.passages) if part.codes]
    if len(marked) != 1:
        return None
    (place,) = marked
    texts = [part.text for part in rejected.passages]
    bad = sentences_of(texts[place])
    before = sentences_of("".join(texts[:place]))
    after = sentences_of("".join(texts[place + 1 :]))
    if len(bad) != 1 or not _may_go(before, bad[0], after):
        return None
    # As if the AI had left this passage empty.
    change = Change(section="body", passage=place + 1, text="")
    left = changed_texts([change], {"body": rejected})
    return left["body"] if left else None


def _may_go(before: Sequence[str], sentence: str, after: Sequence[str]) -> bool:
    """Whether the rest reads well and means the same without `sentence`.

    The first one answers the question (FR-039), so it stays.
    """
    if not before or _ANNOUNCES.search(before[-1]):
        return False
    if _LIMITS.match(sentence) or _NUMBERED.match(sentence):
        return False
    if _is_promised(before, sentence, after) or _is_counted(after):
        return False
    return not after or not (
        _ANNOUNCES.search(sentence)
        or _needs(after[0])
        or _names_the_subject(before, sentence, after[0])
    )


def _needs(sentence: str) -> bool:
    """Whether it is about the sentence before it."""
    patterns = (
        *(POINTS_BACK, _GOES_ON, _NAMES_ANOTHER),
        *(_SAME_MATTER, _ANSWERS, _FIRST),
    )
    return any(pattern.match(sentence) for pattern in patterns)


def _is_promised(before: Sequence[str], sentence: str, after: Sequence[str]) -> bool:
    """Whether it may be one of the 「兩件事」 that were announced.

    They are in the same paragraph, or on the lines after it. Where they do not say
    their place, nobody can tell where one of them ends, unless each has a line.
    """
    for place in reversed(range(len(before))):
        if promise := _PROMISES.search(before[place]):
            break
    else:
        return False
    # How many lines may have one of them.
    reach = _SIZES[promise["size"]] if before[place].endswith("\n") else 1
    since = before[place + 1 :]
    if sum(part.endswith("\n") for part in since) >= reach:
        return False
    if any(_FIRST.match(part) for part in since):
        return _PLACED.match(sentence) is not None
    lines = "".join([*since, sentence, *after]).split("\n")
    has_a_line_each = 1 < reach <= len([*filter(None, lines)])
    return not has_a_line_each or not since or since[-1].endswith("\n")


def _is_counted(after: Sequence[str]) -> bool:
    """Whether a later sentence counts it as one of 「兩項」."""
    return any(
        distance <= _SIZES[count["size"]]
        for distance, later in enumerate(after, start=1)
        if (count := _COUNTS_BACK.match(later))
    )


def _names_the_subject(before: Sequence[str], sentence: str, following: str) -> bool:
    """Whether only this sentence says what the next one is about.

    A new paragraph has its own subject. A person, a place or a cited finding is one
    where the paragraph opens with it.
    """
    if sentence.endswith("\n"):
        return False
    opening = _match_of(_FIRST_CLAUSE, sentence)
    frame = _match_of(_FRAME, sentence)
    named = _subjects_in(opening if before[-1].endswith("\n") else frame)
    if not frame and not named:
        return False
    if _FRAME.match(following) or _HAS_ITS_OWN.match(following):
        return False
    if _CITED.search(following) or named & _subjects_in(following):
        return False
    for earlier in reversed(before):
        # 「感情方面」 a second time tells nothing new.
        if known := _subjects_in(earlier):
            return not named & known
    return True


def _subjects_in(text: str) -> frozenset[str]:
    words = {name for name, some in _SUBJECTS.items() if re.search(some, text)}
    return frozenset(words.union(_CITED.findall(text)))


def _match_of(pattern: re.Pattern[str], text: str) -> str:
    found = pattern.match(text)
    return found[0] if found else ""
