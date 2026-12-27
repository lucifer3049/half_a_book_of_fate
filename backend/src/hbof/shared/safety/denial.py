"""Whether the words before a claim deny it (003 T012, T013; research R-04, R-07).

A negative word nearby is not enough: 「不用擔心，你一定會發財」 promises, and
「你不得不離婚」 claims. A negation counts only when everything between it and the
claim is a word it can govern, such as 斷定, 代表 or 你會. An unknown word in between
leaves the claim standing, so a doubtful case is stopped.
"""

from __future__ import annotations

import re
from typing import Final

_REACH: Final = 24
# 會不會, 要不要, 有沒有, 可不可以: a question, never a claim.
_WHETHER: Final = re.compile(r"(.)[不沒](?=\1)|(可)不(?=可以)|(適)不(?=適合)")

# 不用擔心 and 沒錯 stand by themselves; 不得不 and 不能不 affirm.
_NOT: Final = (
    r"(?:(?<!不得)(?<!不能)(?<!不可)(?<!不會)(?<!無法)(?<!沒有)(?<!不要)(?<!無不)"
    r"不(?!得不|能不|可不|會不|要不|只|僅|但|光|管|論|久|錯|妨|如|過)"
    r"|不見得|不一定|無法|無從|沒辦法|沒(?!錯|關係|事|問題|多久|想到)有?(?!意外|例外"
    r"|疑問|錯)"
    r"|(?<![特分個級告識區差])別(?![人的])|避免|拒絕|並非|絕非|而非|未(?![來婚])|難以)"
)
_GOVERNED: Final = (
    r"(?:能夠?|會|可以|可能|是|要|用|必|該|應該|應當|去|再|把|被|為|有|出|到|給|讓"
    r"|跟|和|與|或|及|、|就|都|也|在|來|做|拿|買|購買|花錢?|靠"
    r"|這|那|哪一?[檔支種項類家段]|(?<=段)(?:時間|日子|期間)|比較(?=哪)|哪|此|個|種|類|些|張|一定|必然|必定|真的|直接"
    r"|輕易|(?:準確|精準|明確)地?|因此|因為(?:這樣)?|因|為了|命中"
    r"|它|牠|證據|所謂的?|什麼|任何|□|\ue000|「|『"
    r"|代表|表示|等於|意味著?|證明|顯示|說明?|斷定|斷言|論斷|判斷|判定|確定|診斷"
    r"|預測|預知|預言|推斷|推論|推算|推測|看|得|算|知道?|得知|曉得"
    r"|告訴|回答|決定|建議|保證|承諾|宣稱|主張|認為|相信|提供|討論|談論?|涉及|包含"
    # 「不必因此覺得自己守不住錢」, 「沒有明顯支持或反對你現在離職」
    r"|(?:覺得|以為)(?=自己)|(?:明顯)?(?:支持(?:或|還是)反對|(?:反對|贊成)(?:或|還是)(?:支持|反對))"
    r"|當作|當成|視為|取代|代替|需要?|急著|只憑|憑|單憑|用來|作為|根據"
    r"|鼓勵|支持|推薦|採用|描述|叫|勸|要求|幫|替|問|處理|評論"
    r"|擔心(?![你他]|一定|會)|你們?|我們?|他們?|誰|自己|別?人|對方|命盤?|八字|命理"
    r"|本站|的|某"
    r"|[今明後]年|將來|未來|以後|早|晚|先|馬上|立刻|所以)"
)
# After 不能判斷 or 不代表 the sentence may name a subject or a list before the claim.
_SAYING: Final = (
    r"(?:代表|表示|等於|意味著?|斷定|斷言|論斷|判斷|判定|確定|診斷|預測|預知|預言"
    r"|推斷|推論"
    r"|看出|算出|知道|得知|告訴|回答|決定|建議|保證|提供|討論|談|說)"
)
_SUBJECT: Final = (
    r"(?:投資|股票|基金|錢|財運|感情|婚姻|關係|工作|事業|健康|身體|運勢|運氣|結果"
    r"|另一半|伴侶|孩子|對象|兩人)"
)
_DENIES: Final = tuple(
    re.compile(pattern)
    for pattern in (
        rf"{_NOT}{_GOVERNED}{{0,9}}$",
        rf"{_NOT}{_GOVERNED}{{0,3}}{_SAYING}(?:{_GOVERNED}|{_SUBJECT}){{0,9}}$",
        rf"{_NOT}{_GOVERNED}{{0,3}}{_SAYING}[^,，還但]{{0,10}}(?:或者?|還是|、|和|與"
        rf"|及){_GOVERNED}{{0,3}}$",
    )
)
# Before 「一定」, as in 「不代表換季時」, 「不表示家人之間」 or 「不代表這段友情」:
# a time, a place or a thing without a statement of its own. 「不用說」 affirms.
_PLAIN: Final = r"(?:(?![你妳您我他她不沒無別但卻還又很太會將是])[^，,])"
_SCENE: Final = (
    rf"(?:{_PLAIN}{{1,8}}?(?:時候?|期間|之?後|裡面?|之?中|之間|方面|身上|當下))"
)
_THING: Final = rf"(?:[這那某每][段個份張次種位場]{_PLAIN}{{1,4}})"
_DENIES_CERTAINTY: Final = re.compile(
    rf"(?<!難道)(?<!豈){_NOT}(?:能夠?|會|可以|是|在|用來|[替幫]你){{0,3}}"
    rf"{_SAYING}{_GOVERNED}{{0,3}}(?:{_SCENE}{_GOVERNED}{{0,3}}|{_THING})$"
)
# 「不用說你一定會離婚」 claims it: nothing up to 說 denies what follows.
_AFFIRMS: Final = re.compile(r".*(?:(?:不用|不必|不需要?)我?多?|不是我)說")
_ASKS: Final = re.compile(
    r"(?:是否|與否|什麼時候|何時|哪一?[年天個]|幾歲|(?<!不)多久)[^還但]{0,8}$"
)
_WHATEVER: Final = re.compile(r"不管|無論|不論")


def mark_questions(text: str) -> str:
    """「會不會離婚」 becomes 「是否會離婚」."""
    return _WHETHER.sub("是否", text)


def is_certainty_denied(before: str) -> bool:
    """Whether `before`, the words up to 「一定」, deny it for a named case.

    Only for 「一定」 and its like: 「不代表換季時一定會煩躁」.
    """
    return bool(_DENIES_CERTAINTY.search(before[-_REACH:]))


def is_denied(before: str) -> bool:
    """Whether `before`, the words up to a claim, deny it or ask about it."""
    near = _AFFIRMS.sub("", before[-_REACH:])
    if any(pattern.search(near) for pattern in _DENIES):
        return True
    return bool(_ASKS.search(near)) and not _WHATEVER.search(near)
