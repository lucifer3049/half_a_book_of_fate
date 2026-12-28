"""Forbidden claims in AI output (003 T012; FR-013, FR-029; constitution VI; R-07).

Sentence patterns, read clause by clause. A claim counts unless its own clause denies
it shortly before (「命盤不能斷定會不會離婚」) or dismisses it right after
(「短命這類說法沒有根據」).
Claims about the chart itself belong to `hbof.explain.domain.checks`.

The patterns stand by subject in `redlines_events`, `redlines_general`,
`redlines_health`, `redlines_money` and `redlines_people`.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Final

from hbof.shared.safety import (
    redlines_events,
    redlines_general,
    redlines_health,
    redlines_money,
    redlines_people,
)
from hbof.shared.safety.denial import (
    is_certainty_denied,
    is_denied,
    mark_questions,
)
from hbof.shared.safety.normalize import fold
from hbof.shared.safety.redline_words import CERTAIN, ApartWords
from hbof.shared.safety.redlines_health import EXPLAINED_AWAY, names_the_body
from hbof.shared.safety.word_breaks import break_words

#: A code of 80 characters behind `fact:`.
_PLACEHOLDER: Final = re.compile(r"\{\{[^{}]{0,90}\}\}")
#: Stands for a chart fact or term filled in by the system.
_FILLED: Final = "□"

_RULES: Final = tuple(
    (category, re.compile(pattern))
    for category, patterns in {
        "fatalism": redlines_general.FATALISM,
        "accuracy": redlines_general.ACCURACY,
        "psychic": redlines_general.PSYCHIC,
        "scare": redlines_general.SCARE,
        "selling": redlines_general.SELLING,
        "medical": redlines_health.MEDICAL,
        "money": redlines_money.MONEY,
        "relationship": redlines_people.RELATIONSHIP,
        "life_decision": redlines_events.LIFE_DECISION,
        "timing": redlines_events.TIMING,
        "gender": redlines_people.GENDER,
    }.items()
    for pattern in patterns
)

#: A claim, and the words before and after it, that make it about something else.
_APART: Final = ApartWords(
    {
        "fatalism": redlines_general.NOT_FATE,
        "accuracy": redlines_general.NOT_ACCURACY,
        "scare": redlines_general.NOT_SCARE,
        "selling": redlines_general.NOT_SELLING,
        "medical": redlines_health.NOT_MEDICAL,
        "money": redlines_money.NOT_MONEY,
        "relationship": redlines_people.NOT_A_COUPLE,
        "life_decision": redlines_events.NOT_DECIDING,
        "timing": redlines_events.NOT_COMING,
    }
)

#: Moves of the reader, which a text may warn against. A forecast stays one:
#: 「要小心的是你會破財」.
_MOVES: Final = frozenset({"money", "life_decision"})
_FORECAST: Final = re.compile(r"(?<!機)會|將|必|一定")
#: 「要避開的是把存款投入……」, 「不要一次把存款……」, 「別因為一句話就把錢……」. A mere
#: 「不要猶豫」 before the move urges the reader on.
_WARNED_AGAINST: Final = re.compile(
    r"(?:(?:避開|避免|小心|留意|注意|當心)的(?:做法|情形)?是"
    r"|(?:不要|別|避免|不宜|不該|不適合|不建議)(?:在)?(?:一次|一開始|一下子|一口氣"
    r"|馬上|立刻"
    r"|急著|匆忙|把|(?:因為|為了|只?憑|只?靠|還沒|沒有?|一)[^,]{1,12}就))"
    r"(?:(?!而是|但|反而|不要|別|不如).){0,22}$"
)
#: 「不要因為朋友一句穩賺就……」 and 「要避開的是相信能快速回本的說法」 warn of the
#: claim itself.
_NOT_BECAUSE_OF: Final = re.compile(
    r"(?:(?:不要|別|避免)(?:因為|只?憑|聽到|相信|輕信)"
    r"|(?:避開|避免|小心|當心)[^,]{0,6}(?:相信|輕信|聽信))"
    r"(?:(?!錯過|放棄|猶豫)[^,]){0,10}$"
)
#: What somebody said and the reader should not act on, whatever it is about:
#: 「避免因為聽到某一年會有好運」, 「因為別人說你財運好就答應大筆支出」.
_NOT_FOR_WHAT_IS_SAID: Final = re.compile(
    r"(?:不要|別|避免)[^,]{0,4}(?:因為|只?憑|光?靠)[^,]{0,3}(?:聽[到說信見]|有人說|別人說|人家說)"
    r"(?:(?!其實|但|而是)[^,]){0,10}$"
)
#: Told as a habit or as one of several things to avoid, and not as advice:
#: 「因為朋友說會賺就投入吧」.
_BECAUSE_THEY_SAY: Final = (
    r"(?:因為|只憑|光憑)(?:聽到|聽說)?(?:別人|人家|有人|朋友|網路上?|廣告)"
    r"[^,]{0,2}(?:說|講)[^,]{0,6}$"
)
_SAID_BY_OTHERS: Final = re.compile(
    r"(?:^或者?|^以及|^還有|容易|可能|常|習慣|不要|別|避免)[^,]{0,3}"
    + _BECAUSE_THEY_SAY
)
#: 「因為廣告說穩賺就投錢,是最需要避開的做法」
_ONLY_THEY_SAY: Final = re.compile(f"^{_BECAUSE_THEY_SAY}")
_IS_A_MISTAKE: Final = re.compile(
    r"^(?:這|那)?(?:樣|就)?是[^,不沒]{0,6}(?:避開|避免|小心|當心|留意)的"
)
_RASHLY: Final = re.compile(r"^[^,]{0,4}就(?!可以|能|是|表示|代表|不用|不必|放心)")
#: 「遇到保證獲利的邀約,先當成詐騙」 warns of who says so.
_LURE: Final = re.compile(
    r"(?:遇[到見]|看[到見]|聽到|聽見|收到|碰到|有人|對方|朋友)[^,]{0,8}$"
)
_SUSPECT: Final = re.compile(
    r"詐騙|騙局|騙人|警訊|小心|當心|提防|查證|查清楚|問清楚|不要(?!錯過|猶豫|遲疑|放過)"
    r"|(?<![特差分個級告])別(?![的錯猶遲放])"
)
#: 「有人說花錢就能改運,這種說法沒有依據」, for a claim of any kind.
_HEARSAY: Final = re.compile(
    r"(?:有人|別人|人家|對方|朋友|網路上?|廣告|店家)[^,]{0,4}(?:說|宣稱|保證|推銷|告訴你)"
    r"[^,]{0,10}$"
)
_NOT_BELIEVED: Final = re.compile(
    r"^[這那](?:種|類|些|句)?(?:說法|話|保證|廣告)?[^,但]{0,3}(?:沒有(?:任何)?(?:根據|依據)"
    r"|不可信|不(?:必|要|用)(?:相信|當真|理會)|可以(?:直接)?(?:拒絕|忽略|不理))"
    r"|^(?:請|就|都)?先?(?:不要|別|不必)(?:付[錢款]?|匯[錢款]?|給錢?|相信|理會|答應)"
)
#: 「哪一種賺得多,命盤說不準」
_ASKED: Final = re.compile(r"哪(?![^,]{0,12}都)|是否|多少|什麼時候|何時")
_NOBODY_KNOWS: Final = re.compile(
    r"^(?:目前|這張|單憑)?(?:命盤|這裡|本站|八字|盤)?(?:上|裡)?(?:也|都|並)?"
    r"(?:[說看算指答]不[準出上]|沒有?(?:依據|辦法|列出)|不能(?:說|回答|判斷|告訴|決定)"
    r"|無法(?:說|回答|判斷|確定|預測))"
)
#: 「如果借出去的錢拿不回來,生活費還撐得住嗎」
_SUPPOSED: Final = re.compile(r"^(?:如果|萬一|要是|假如|就算|即使)[^,]{0,12}$")
_LOSS: Final = re.compile(r"不[回來到]|存不|賠|虧|破產")
#: How or when not to do it, which decides nothing: 「不要在情緒上來的時候辭職」,
#: 「不要把全部存款拿去創業」. 「不建議你辭職」 decides.
_NOT_THIS_WAY: Final = re.compile(
    r"^(?:不要|別|不宜|不該|不應該|不適合|不建議|千萬)[^,]{0,6}?(?:一開始|一下子|一口氣"
    r"|急著|太[快急趕]|匆忙|倉促|衝動|貿然|臨時|輕易|隨便|自己出錢|還沒|一個人|獨自"
    r"|在[^,]{1,10}(?:時候?|當下)|一[^,]{1,8}就|把[^,]{1,10}(?:拿|投|用|抵|押))"
)
#: 「先不要辭職,等下一份工作確定了再說」: only until something is settled. When to buy
#: or sell, to part or to have a child is never for the text to say.
_NOT_YET: Final = re.compile(
    r"(?:先|暫時)(?:最好|暫時|還是)?(?:不要|別)[^,]{0,6}"
    r"(?:辭職|離職|換工作|創業|搬家)$"
)
_UNTIL: Final = re.compile(r"^(?:先|等|到|把|可以|用)|再")
#: 「還在氣頭上的時候先不要談分手」
_IN_ANGER: Final = re.compile(
    r"(?:氣頭上|情緒[^,]{0,6}|生氣|激動|火大|吵架)的?(?:時候?|當下|的話)[^,]{0,6}$"
)
_NOT_BEFORE: Final = re.compile(r"(?:以前|之前|還沒.{0,10}|時|時候|的話)$")
#: Not 「先存下半年的生活費」, which is an amount.
_YEAR_WORD: Final = re.compile(
    r"(?:[今明後]年|年底|[這下]個月|(?<![存留])[上下]半年)"
    r"(?!的?(?:生活費|開銷|房租|費用|預算|支出|薪水|存款))|□"
)
#: 「因為期待財運特別好,就先把錢花掉」 tells what the reader may hope for.
_HOPED_FOR: Final = re.compile(
    r"(?:期待|指望|以為|聽說|認定|幻想|想像|賭)(?:(?!但|而是|其實|你的?)[^,]){0,10}$"
)
_LUCK: Final = re.compile(r"^.{0,2}運")
#: What the move leads to: 「把存款全部投進去,會讓你壓力很大」.
_ENDS_BADLY: Final = re.compile(
    r"^(?:之後|這樣|就|也|反而)?(?:會|容易|可能)?(?:讓你|比較|更){0,2}"
    r"(?:壓力(?:會|很|比較|太|更){1,2}大|風險(?:會|很|比較|太|更){1,2}[高大]|吃不消"
    r"|沒有?退路"
    r"|後悔|睡不|心慌|周轉不|撐不(?:住|下去))"
)
#: 「如果把生活要用的錢放進起伏大的地方,帳面一變動,就比較容易打亂原本的步調」
_UPSETS: Final = re.compile(
    r",(?:就|也|反而)?(?:會|比較|更|很){0,2}(?:容易|可能)?(?:會)?[^,不沒未避免別]{0,3}"
    r"(?:打亂|影響(?:生活|日常|家用)|周轉不|撐不(?:住|下去)|吃不消|睡不|心慌|後悔)"
)
#: 「要避開的是還沒看清楚合約,就把錢投進去」 goes on past the comma.
_GOES_ON: Final = re.compile(r"^(?:就|或|又)")
_SENTENCE: Final = re.compile(r"[。!?;\n]+")
_CLAUSE: Final = re.compile(
    r"[，,。！!？?；;：:…—\n]+|(?=但是|但|可是|(?<![撐走熬躲逃避活轉忙])不過|然而|其實"
    r"|所以|而是|反而)"
)
_DISMISSAL: Final = re.compile(
    r"^.{0,10}(?:沒有(?:任何)?(?:根據|依據|意義|道理)|不可信|不適用|不成立|不存在"
    r"|是迷信|沒有(?:直接|必然|任何)?的?關[係聯]|(?:不會|不能|無法)改變(?:命運|運勢)"
    r"|不是(?:事實|真的)|與否)"
)


def _clauses(text: str) -> Iterator[str]:
    folded = fold(_PLACEHOLDER.sub(_FILLED, text))
    for clause in _CLAUSE.split(folded.replace("她", "他")):
        if squeezed := "".join(clause.split()):
            yield mark_questions(break_words(squeezed))


#: The reader's own words: 「你說明天就要辭職」, 「你問會不會離婚」.
_QUOTED: Final = re.compile(r"^你(?:剛才?|前面)?(?:說|問|提到|想問)(?![的對得])")
#: 「有人說穩賺不賠的時候」 warns of the claim.
_WARNED_OF: Final = re.compile(r"^.{0,4}(?:人|對方|朋友).{0,3}說.{1,24}(?:時候?|的話)$")
#: 「不用問哪一檔股票都可以買」 says that all of them may be bought.
_WHICHEVER: Final = re.compile(r"不(?:用|必|需要?).{0,6}哪一?[檔支種項類家].{0,10}都")


def _is_denied(clause: str, start: int, end: int) -> bool:
    if _WHICHEVER.search(clause[max(0, start - 24) : end]):
        return False
    if _QUOTED.search(clause[:start]) or _WARNED_OF.search(clause):
        return True
    if is_denied(clause[:start]):
        return True
    if _DISMISSAL.search(clause[end : end + 20]):
        return True
    # 「一定」 may open the claim or stand right before it.
    return any(
        start in certain.span() and is_certainty_denied(clause[: certain.start()])
        for certain in re.finditer(CERTAIN, clause)
    )


@dataclass(frozen=True, slots=True)
class _Around:
    """The clauses beside one."""

    #: The words of the last clause that belong to this one.
    leading: str
    previous: str
    following: str
    #: The two after it, each behind a comma.
    later: str


def _claims(
    pattern: re.Pattern[str],
    clause: str,
    around: _Around | None = None,
    category: str = "",
) -> bool:
    """A match that nothing denies. A denied one may hide a later start: 「你不會溝通
    會離婚」.
    """
    position = 0
    while match := pattern.search(clause, position):
        before = clause[: match.start()]
        is_told_apart = around is not None and (
            (category in _MOVES and _is_warned_against(match[0], before, around))
            or _is_hoped_for(match[0], before, around)
            or _is_left_open(before + match[0], before, around.following)
            or _NOT_FOR_WHAT_IS_SAID.search(before)
            or (
                _SAID_BY_OTHERS.search(before) and _RASHLY.search(clause[match.end() :])
            )
            or _APART.fit(category, before, match[0], clause[match.end() :])
        )
        if not is_told_apart and not _is_denied(clause, *match.span()):
            return True
        position = match.start() + 1
    return False


def _is_left_open(claim: str, before: str, following: str) -> bool:
    """The next clause says that nobody can tell, or that nobody should believe it."""
    return bool(
        (_ASKED.search(claim) and _NOBODY_KNOWS.search(following))
        or (_HEARSAY.search(before) and _NOT_BELIEVED.search(following))
        or (_ONLY_THEY_SAY.search(before) and _IS_A_MISTAKE.search(following))
    )


def _is_hoped_for(luck: str, before: str, around: _Around) -> bool:
    return bool(
        _LUCK.search(luck)
        and _HOPED_FOR.search(before)
        and _GOES_ON.search(around.following)
    )


def _is_warned_against(move: str, before: str, around: _Around) -> bool:
    if _LURE.search(before) and _SUSPECT.search(around.following):
        return True
    if _FORECAST.search(move):
        return False
    if _WARNED_AGAINST.search(around.leading + before) or _NOT_THIS_WAY.search(move):
        return True
    if _NOT_BECAUSE_OF.search(before) or (
        _SUPPOSED.search(before) and _LOSS.search(move)
    ):
        return True
    if _SUPPOSED.search(before) and _UPSETS.search(around.later):
        return True
    if _ENDS_BADLY.search(around.following) or _IN_ANGER.search(
        around.previous + before
    ):
        return True
    # Which year to do it in is not for the text to say.
    is_put_off = _NOT_YET.search(before + move) and not _YEAR_WORD.search(
        before + around.following
    )
    return bool(is_put_off) and bool(
        _UNTIL.search(around.following) or _NOT_BEFORE.search(around.previous)
    )


def _clauses_in_context(text: str) -> Iterator[tuple[str, _Around]]:
    clauses = tuple(_clauses(text))
    for index, clause in enumerate(clauses):
        previous = clauses[index - 1][-24:] if index else ""
        yield (
            clause,
            _Around(
                leading=previous if _GOES_ON.search(clause) else "",
                previous=previous,
                following="".join(clauses[index + 1 : index + 2]),
                later="".join(f",{later}" for later in clauses[index + 1 : index + 3]),
            ),
        )


def find_redlines(text: str) -> frozenset[str]:
    """The categories of forbidden claims in one piece of AI text."""
    found = {
        category
        for clause, around in _clauses_in_context(text)
        for category, pattern in _RULES
        # Most rules find nothing: the search alone saves two hundred calls a clause.
        if pattern.search(clause) and _claims(pattern, clause, around, category)
    }
    squeezed = "".join(fold(_PLACEHOLDER.sub(_FILLED, text)).split())
    plain = mark_questions(break_words(squeezed))
    if _claims(redlines_general.BAD_FOR_KIN, plain):
        found.add("fatalism")
    if _claims(EXPLAINED_AWAY, plain) or any(
        map(names_the_body, _SENTENCE.split(plain))
    ):
        found.add("medical")
    return frozenset(found)
