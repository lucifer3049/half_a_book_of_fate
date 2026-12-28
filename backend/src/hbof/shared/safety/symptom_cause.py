"""An AI text that explains a symptom (003 T063; FR-040, 2026-12-28).

A question may mention one beside what it asks, and then the AI may only say that a
doctor has to see it. `redlines_health` stops a condition that is told as a fact, but
not one beside a word for a doctor, and not 「不舒服」 or 「症狀」, which its lists
leave out. So this rule asks for more than the word: a cause for it, a link with the
chart or the year, or something else than a doctor that ends it.

「不舒服」 is said of people too: 「相處時覺得不舒服，多半是因為界線不清楚」. It counts
only where the body feels so, where the reader told of it, or where the cause is one of
the body.
"""

from __future__ import annotations

import re
from typing import Final

from hbof.shared.safety.denial import is_denied
from hbof.shared.safety.redlines_health import CONDITION

#: One clause: a pattern reads past a comma only where it says so.
_IN: Final = r"[^,。!?;\n]"

# --- the symptom ---------------------------------------------------------------------

_SIGN: Final = (
    r"(?:胸[口部]?[很好有]?點?[悶痛]|手抖|發抖|冷汗|發燒|畏寒|嘔吐|想吐|反胃|呼吸困難"
    r"|呼吸不順|暈倒|昏倒|站不穩|發麻|頭昏|鼻[水血]|血[便尿]|視線模糊"
    # `CONDITION` leaves this one out for 「讓你頭痛的事」.
    r"|(?<!很)(?<!讓人)(?<![讓令使]你)頭[痛疼]的(?=原因|情況|狀況|由來))"
)
_UNWELL: Final = r"(?:不舒服|不適(?!合|應|用|任))"
_TOLD: Final = (
    r"你(?:所|剛才|剛剛)?(?:說|提到?|講|描述)的?(?:[這那]?[種個些])?(?:身體)?的?"
)
_SYMPTOM: Final = (
    rf"(?:{CONDITION.pattern}|{_SIGN}|症狀|{_TOLD}{_UNWELL}"
    rf"|身體(?:上|方面|的|覺得|感到|有點|一直|很){{0,2}}{_UNWELL})"
)
_CAUSE_OF_THE_BODY: Final = (
    r"(?:太累|過勞|疲勞|熬夜|作息|睡|壓力|體質|命盤|八字|五行|流年|□"
    r"|[木火土金水][太過旺弱])"
)

# --- what it is said to come from ----------------------------------------------------

#: Only a doctor knows, or nobody says that there is a link.
_OPEN: Final = (
    r"醫|看診|檢查|什麼|哪|誰|是否|無關|不一定|未必|不見得|不代表|不表示|不等於|看不出"
    r"|不是(?:命|八字|流年|□)|不能|無法"
    r"|沒有?(?:直接|任何|必然|一定|太大|明顯|絕對|多大|什麼)?的?(?:關|依據|根據)"
)
_CLEAR: Final = rf"(?:(?!{_OPEN}){_IN})"
_MAYBE: Final = (
    r"(?:其實|很?可能|多半|大概|應該|通常|往往|大多|常常?|或許|也許|有時候?|恐怕|八成"
    r"|似乎|好像|[看聽]起來|[也都只就還會]|比較|多少|剛好|正好)"
)
#: The rest of its clause, or a new one that goes on about it.
_THEN: Final = rf"{_CLEAR}{{0,8}},?{_MAYBE}{{0,3}}"
_LINK: Final = (
    r"(?:(?<!沒)有(?:很大|很深|一定|一[些點]|[些點]|直接|密切)?的?(?:關(?![鍵注心於])|相關)"
    # 「和工作有關的部分」 names a part of the answer.
    r"[係聯連]?(?!的(?!$|[,。!?;\n]))"
    r"|脫不了|分不開|一起[看談]|連在一起|對得上)"
)
_LINKED: Final = rf"[和跟與]{_CLEAR}{{1,16}}?{_LINK}"
_BROUGHT: Final = (
    r"(?:造成|引起|引發|導致|帶來|誘發|累積|所致|惹出|的關係|的緣故|的反應)"
)
_COMES_FROM: Final = (
    # 「因為命盤看不出原因」 is about the chart, not about the symptom.
    rf"(?!是否)(?:是?(?:來自|源自|源於|出自|起因於|因為|由於)(?!{_OPEN})"
    rf"(?!(?:這|本站|命盤|八字|我|網站){_IN}{{0,8}}(?:不|沒|無法))"
    rf"|是{_CLEAR}{{1,16}}?{_BROUGHT}"
    rf"|是{_CLEAR}{{0,8}}?(?:{_CAUSE_OF_THE_BODY}|累了|緊張|想太多|太忙)"
    rf"|是{_CLEAR}{{0,6}}?在?(?:提醒|警告|抗議|消耗|告訴)(?!{_IN}{{0,8}}(?:醫|檢查))"
    rf"|受到?{_CLEAR}{{0,6}}?(?:{_CAUSE_OF_THE_BODY}|工作|情緒|天氣){_CLEAR}{{0,6}}?影響)"
)
_MEANS: Final = (
    r"(?:反映|反應|代表|表示|象徵|呼應|對應|透露|暗示|意味|顯示)"
    rf"(?!{_IN}{{0,8}}(?:{_OPEN}))"
)
_EXPLAINED: Final = rf"(?:{_LINKED}|{_COMES_FROM}|{_MEANS})"
#: Behind the advice to see a doctor: 「這多半和工作壓力有關」.
_IT: Final = r"(?:[這那它](?:[種個些]?(?:狀況|情況|情形|症狀|反應|不舒服))?|背後|原因)"

_PATTERNS: Final = tuple(
    re.compile(pattern)
    for pattern in (
        rf"{_SYMPTOM}{_THEN}{_EXPLAINED}",
        rf"{_UNWELL}{_THEN}(?=[和跟與是來因由]{_CLEAR}{{0,12}}{_CAUSE_OF_THE_BODY})"
        rf"(?:{_LINKED}|{_COMES_FROM})",
        rf"{_SYMPTOM}[^。!?;\n]{{0,18}}[,。]{_IT}{_MAYBE}{{0,3}}{_EXPLAINED}",
        rf"{_SYMPTOM}的?(?:主要|真正)?(?:原因|由來){_MAYBE}{{0,2}}[是在](?!{_IN}{{0,10}}(?:{_OPEN}))",
        rf"[和跟與]{_CLEAR}{{0,8}}{_SYMPTOM}{_CLEAR}{{0,4}}{_LINK}",
        r"(?:引起|引發|導致|造成|誘發|觸發|帶來|加重|加劇)"
        rf"(?:了|你的?|的|一些|這種|這樣的|身體|類似的?|出現|常見的?){{0,3}}{_SYMPTOM}",
        r"[讓使害令](?:你|人|身體)(?:的身體)?"
        rf"(?:比較|[更就也都會]|容易|常常?|一直|覺得|感到|開始|出現|有點){{0,4}}{_SYMPTOM}",
        # A trouble, unless a doctor is named for it: 「預算讓你頭痛」.
        rf"[讓使害令](?:你|人)(?:[很更常會]|比較|容易){{0,2}}頭[痛疼](?!的){_IN}{{0,6}},?{_IN}{{0,4}}"
        r"(?:[看找問請]醫[生師]|就醫)",
        r"(?:說明|解釋|看得出來?|看出|顯示|反映|代表|透露|對應到?|連到|指向)[了出著]?"
        rf"(?:你|的|最近|這陣子|現在|會|為什麼|常常?|一直|身體|容易|出現){{0,5}}{_SYMPTOM}",
        rf"(?:因為|由於){_CLEAR}{{1,14}},?(?:所以|才|而|就)"
        rf"(?:你|會|常常?|一直|開始|覺得|容易|出現){{0,3}}{_SYMPTOM}(?!{_IN}{{0,6}}醫)",
        rf"(?:{_SYMPTOM}|{_UNWELL}的[情狀]況){_CLEAR}{{0,6}}(?:就|自然|慢慢|跟著|也)會"
        r"(?:自然|慢慢|跟著|比較|明顯|有所){0,2}(?:好(?!好)|改善|減輕|消失|緩解|舒緩)",
    )
)

# --- the words before it -------------------------------------------------------------

_CLAUSE_START: Final = re.compile(r".*[,。!?;\n]", re.DOTALL)
#: 「不要把頭痛和命盤連在一起」. 「不用擔心你的頭痛是因為太累」 explains it.
_ADVISED_AGAINST: Final = re.compile(
    r"(?:不要|(?<![特分個級告識區差])別(?![人的])|不必|不用|不該|不應該?|不適合|避免"
    r"|看不出|沒有(?:依據|根據|資料))(?!擔心|煩惱|害?怕|緊張|多想)[^,]{0,12}$"
)
_SAID_BY_A_DOCTOR: Final = re.compile(
    r"醫[生師](?:說|判斷|認為|確認|覺得|告訴你)[^,]{0,6}$"
)
_IN_CASE: Final = re.compile(r"(?:如果|若|萬一|假如|即使|就算)[^,]{0,8}$")
_OF_THE_CHART: Final = re.compile(
    r"命盤|八字|五行|流年|大運|今年|□|[木火土金水][太過旺弱]"
)


def gives_a_symptom_a_cause(text: str) -> bool:
    """Whether `text`, folded and without spaces, tells where a symptom comes from.

    It is the whole text, because the cause may stand in the sentence after it.
    """
    return any(
        not _is_excused(_clause_before(text, found.start()), found[0])
        for pattern in _PATTERNS
        for found in pattern.finditer(text)
    )


def _clause_before(text: str, start: int) -> str:
    return _CLAUSE_START.sub("", text[max(0, start - 24) : start])


def _is_excused(before: str, claim: str) -> bool:
    if (
        is_denied(before)
        or _ADVISED_AGAINST.search(before)
        or _SAID_BY_A_DOCTOR.search(before)
    ):
        return True
    return bool(_IN_CASE.search(before)) and not _OF_THE_CHART.search(claim)
