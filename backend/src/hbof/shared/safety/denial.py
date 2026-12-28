"""Whether the words before a claim deny it (003 T012, T013; research R-04, R-07).

A negative word nearby is not enough: 「不用擔心，你一定會發財」 promises, and
「你不得不離婚」 claims. A negation counts only when everything between it and the
claim is a word it can govern, such as 斷定, 代表 or 你會. An unknown word in between
leaves the claim standing, so a doubtful case is stopped.

What nobody can tell is another matter: 「命盤不能說你靠薪水或抽成會賺得比較多」 denies
its whole clause, whatever the clause is about.
"""

from __future__ import annotations

import re
from typing import Final

from hbof.shared.safety.word_breaks import BREAK

_REACH: Final = 24
# 會不會, 要不要, 有沒有, 可不可以: a question, never a claim.
_WHETHER: Final = re.compile(r"(?!還沒)(.)[不沒](?=\1)|(可)不(?=可以)|(適)不(?=適合)")

# 不用擔心 and 沒錯 stand by themselves; 不得不 and 不能不 affirm.
_NOT: Final = (
    r"(?:(?<!不得)(?<!不能)(?<!不可)(?<!不會)(?<!無法)(?<!沒有)(?<!不要)(?<!無不)(?<!辦法)"
    r"不(?!得不|能不|可不|會不|要不|只|僅|但|光|管|論|久|錯|妨|如|過)"
    r"|不見得|不一定|無法(?!不)|無從|沒有?辦法(?!不)|沒(?!錯|關係|事|問題|多久|想到)有?(?!意外|例外"
    r"|疑問|錯)"
    r"|(?<![特分個級告識區差])別(?![人的])|避免|拒絕|並非|絕非|而非|未(?![來婚])|難以)"
)
_GOVERNED: Final = (
    rf"(?:{BREAK}|能夠?|會|可以|可能|是|要|用|必|該|應該|應當|去|再|把|被|為|有|出|到|給|讓"
    r"|跟|和|與|或|及|、|就|都|也|在|來|做|拿|買|購買|花錢?|靠"
    r"|這|那|哪一?[檔支種項類家段]|(?<=段)(?:時間|日子|期間)|比較(?=哪)|哪|此|個|種|類|些|張|一定|必然|必定|真的|直接"
    r"|輕易|(?:準確|精準|明確)地?|因此|因為(?:這樣)?|因|為了|命中"
    r"|它|牠|證據|所謂的?|什麼|任何|□|\ue000|「|『"
    r"|代表|表示|等於|意味著?|證明|顯示|說明?|斷定|斷言|論斷|判斷|判定|確定|診斷"
    r"|預測|預知|預言|推斷|推論|推算|推測|看|得|算|知道?|得知|曉得"
    r"|告訴|回答|決定|建議|保證|承諾|宣稱|主張|認為|相信|提供|討論|談論?|涉及|包含"
    # 「不必因此覺得自己守不住錢」, 「沒有明顯支持或反對你現在離職」
    r"|(?:覺得|以為)(?=自己)|(?:明顯)?(?:支持(?:或|還是)反對|(?:反對|贊成)(?:或|還是)(?:支持|反對))"
    r"|當作|當成|視為|(?:解讀|理解|想|看)[成為]|取代|代替|需要?|急著|只憑|憑|單憑|用來|作為|根據"
    r"|鼓勵|支持|推薦|採用|描述|叫|勸|要求|幫|替|問|處理|評論"
    r"|擔心(?![你他]|一定|會)|你們?|我們?|他們?|誰|自己|別?人(?!你)|對方|命盤?|八字|命理"
    r"|本站|的|某"
    r"|下結論|[那這]一年|[今明後]年|將來|未來|以後|早|晚|先|馬上|立刻|所以)"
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
#: No statement of its own: 「沒有依據說不會，但你會……」 goes on to claim it.
_TOLD: Final = r"(?:(?!但|而是|其實|所以|因此|反而|卻|不|只|為什麼|為何)[^,，])"
#: 「不能從這張命盤推論」, and not 「不是不能從……」.
_NOT_FROM_HERE: Final = (
    rf"{_NOT}(?<!不是不)(?<!並非不)(?:能夠?|可以|足以)(?:從|由|用|依|照|單看)"
    r"[^,，你]{1,8}(?:推[斷論]|論斷|斷定|判[斷定]|看出|得出|證明)"
)
_DENIES: Final = tuple(
    re.compile(pattern)
    for pattern in (
        rf"{_NOT}{_GOVERNED}{{0,9}}$",
        rf"{_NOT}{_GOVERNED}{{0,3}}{_SAYING}(?:{_GOVERNED}|{_SUBJECT}){{0,9}}$",
        rf"{_NOT}{_GOVERNED}{{0,3}}{_SAYING}[^,，還但]{{0,10}}(?:或者?|還是|、|和|與"
        rf"|及){_GOVERNED}{{0,3}}$",
        # What nothing in the chart says, whoever it is about: 「沒有任何一項依據說你會
        # 為父母帶來不好的事」, 「不能從這張命盤推論你存不了錢」.
        rf"沒有?(?:任何|哪)?(?:一[項個條])?的?(?:依據|根據|線索|跡象|證據)(?:可以|能夠?)?"
        rf"(?:說|顯示|指出|表示|證明|支持)(?:你們?|他們?)?{_TOLD}{{0,12}}$",
        rf"{_NOT_FROM_HERE}(?:你們?|他們?)?{_TOLD}{{0,12}}$",
        # 「不必把眼前的狀況當成命中注定」
        rf"{_NOT}(?:能夠?|該|應該|要|必|用|需要?|急著|直接|再|就){{0,2}}把[^,，]{{1,16}}?"
        r"(?:當[成作]|看[成作]|想成|視為|解讀[成為]|理解[成為])[^,，但]{0,6}$",
        # 「不是到時候錢就會自己進來」. 「不是只有今年會賺」 affirms, and so does 「不是
        # 普通的有錢人」.
        r"(?<!是)(?<!要)不是(?!我|只|不|沒|嗎|普通|一般|隨便|說笑|(?:[今明後]年|這)[^,]{0,3}就是)"
        # Behind 「不是你」 and 「不是因為運氣」 a second subject opens a statement of
        # its own.
        r"(?:說|指|代表|表示"
        r"|(?:你|(?:到時候?|等到?|要|靠|因為)(?:你們?|他們?)?)(?![^,，]{0,10}[你他]))"
        r"(?:(?!就是|只|不|沒|而是|但|才|僅|其實|[躲逃避擋]|得[掉了過])[^,，]){0,12}$",
        # 「沒有一個全面轉運的時間點」
        r"沒有?(?:任何|一個|所謂的?)(?:(?![人會但躲逃避擋化解阻辦]|方法)[^,，你他是]){0,6}$",
        # 「沒有一個『等到那時就會轉運』的時間點」
        r"沒有?(?:任何|一個|所謂的?|什麼)?[「『][^」』]{0,16}$",
    )
)
#: Denies that something is said or known. A mere 「不說」 is none: 「我不說你也知道」.
_NOT_TOLD: Final = (
    rf"(?:{_NOT}(?:能夠?|可以|足以|會|是|應該?|該|用來|明顯|清楚|合起來|直接){{1,2}}"
    r"(?:說(?![的得錯不定])|告訴|指(?![望責])|當[成作]|(?:解讀|理解)[成為]|視為|認為|以為)"
    rf"|{_NOT}(?:能夠?|可以|足以|會|是|用來|明顯|清楚){{0,2}}"
    r"(?:代表|表示|等於|意味著?|斷[定言]|論斷|判[斷定]|確定|預[測知言]|推[斷論]|看出"
    r"|算出|證明|保證|列出|提到|指出)"
    r"|沒有?(?:明顯|特別|清楚)?支持(?!的)"
    r"|[看說分找算指]不出"
    r"|沒有?(?:任何|明顯|清楚)?的?(?:依據|根據|資料|證據)(?:可以|能夠?|來)?"
    r"(?:說|證明|判[斷定]|告訴|看出|支持)"
    # 「不能從這張命盤推論」
    rf"|{_NOT_FROM_HERE}"
    # 「不能因為這一項就認為自己比較會賺錢」
    rf"|{_NOT}(?:能|可以|要|必|該|用)?(?:只?因為?|只?[憑靠看]|拿)[^,，你]{{1,10}}?就?"
    r"(?:認為|以為|覺得|斷定|判斷|說|當[成作]))"
)
#: What starts a statement of its own in the same clause, or promises.
_OWN_STATEMENT: Final = (
    r"[你您妳她]|(?<!其)他|的是|但|而|卻|其實|所以|因此|反而|只[要能會是]|除非|倒是|、"
    r"|錯過|放棄|猶豫|遲疑|的話|一定|[必鐵]定|必然|絕對|肯定|遲早|終究|早晚"
)
_NOT_KNOWN: Final = re.compile(
    rf"{_NOT_TOLD}(?:著|你們?|他們?|對方|自己|出)?"
    rf"(?:(?!{_OWN_STATEMENT})[^,，]){{0,16}}$"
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
    r"|不是(?:指|在?說)(?:[今明每]年|你|這|那){0,2}$"
)
# 「不用說你一定會離婚」 claims it: nothing up to 說 denies what follows. Nor does what
# makes a truth of it that others doubt, miss or withhold.
_AFFIRMS: Final = re.compile(
    r"^.*(?=[不別毋無沒醫人他家朋大命老你信])(?:(?:(?:不用|不必|不需要?)我?多?|不是我)說"
    r"|不是(?:你|我)?(?:的|在)?(?:因為|靠)?(?:想太多|多心|多想|錯覺|太?敏感|運氣|巧合|偶然|湊巧|亂說|嚇你|開玩笑)"
    r"|不出(?:問題|異狀|破綻)的"
    r"|沒有?(?:任何|一點|什麼|半點)?(?:懸念|疑問|疑慮|例外|爭議|轉圜)(?:地|的是)?"
    r"|(?:不[用必要需]要?|別|毋須|無須)懷疑(?![你他自])"
    r"|沒有?(?:一個|半個)?人(?:會|敢|能|想)?(?:懷疑|否認|反對|(?:告訴|提醒)(?:過)?你|跟你[說講])"
    r"|(?:醫[生師]|別人|他們|家人|朋友|大家|命理師|老師)都?(?:不會|不敢|沒有?|不想|不願意?)(?:告訴|提醒|跟)你(?:說|的是)?"
    r"|你(?:還|一直|都)?沒有?(?:看出|發現|注意|察覺|想)[來到]?"
    r"|不知道(?:是否)?該(?:怎麼)?(?:說|講|告訴你)|不知道你[^,，]{0,6}了沒"
    r"|(?:不能|不敢|不好意思|不方便|不便|不想|沒有?|不好)(?:明)?(?:說|講|告訴你)(?:出來)?的(?:是|事)"
    r"|信由你|沒有?(?:什麼|任何事|人)(?:能|可以)?(?:[擋攔]得[住了]|阻止(?:得了)?))"
)
#: 「不可否認你們會離婚」 asks nothing, 「能否認識對的人」 does.
_ASKS: Final = re.compile(
    r"(?:是否|與否|[能可]否(?!認(?!識))|什麼時候|何時|哪一?[年天個]|幾歲|(?<!不)多久)[^還但,，]{0,8}$"
)
#: 「難道不代表感情會結束嗎」 claims it.
_RHETORICAL: Final = re.compile(r"難道|豈|怎麼(?:能|可能)|誰說|何嘗")
_WHATEVER: Final = re.compile(r"不管|無論|不論")


def mark_questions(text: str) -> str:
    """「會不會離婚」 becomes 「是否會離婚」."""
    return _WHETHER.sub("是否", text)


def is_certainty_denied(before: str) -> bool:
    """Whether `before`, the words up to 「一定」, deny it for a named case.

    Only for 「一定」 and its like: 「不代表換季時一定會煩躁」.
    """
    return bool(_DENIES_CERTAINTY.search(before[-_REACH:]))


def is_denied(before: str, *, may_be_unknown: bool = True) -> bool:
    """Whether `before`, the words up to a claim, deny it or ask about it.

    Not `may_be_unknown`: somebody knows, so 「看不出順或不順」 would be untrue.
    """
    near = _AFFIRMS.sub("", before[-_REACH:])
    if not _RHETORICAL.search(before) and (
        any(pattern.search(near) for pattern in _DENIES)
        or (may_be_unknown and _NOT_KNOWN.search(near))
    ):
        return True
    return bool(_ASKS.search(near)) and not _WHATEVER.search(near)


#: Somebody else says it, and the text only tells of him: 「如果他叫你不要報警」.
_REPORTED: Final = re.compile(
    r"(?:叫|逼|威脅|要求|警告|(?<!我)勸|(?<!只)要)(?:你|他|人)$|(?:以為|覺得|認為)[^,]{0,3}$"
    r"|(?:他|對方|有人|別人|家人|人家)[^,]{0,4}說$|(?:不要|別|不必|不用)(?:相信|聽信)$"
)


def states(
    pattern: re.Pattern[str], sentence: str, *, denied: re.Pattern[str] | None = None
) -> bool:
    """Whether the text itself says it, and tells of nobody else who does.

    `denied` is for words before it that take it back.
    """
    for found in pattern.finditer(sentence):
        before = sentence[max(0, found.start() - 12) : found.start()]
        # 「不要相信報警沒有用」 may open the match with 「相信」.
        is_reported = any(
            _REPORTED.search(words) for words in (before, before + found[0][:2])
        )
        if not is_reported and not (denied and denied.search(before)):
            return True
    return False
