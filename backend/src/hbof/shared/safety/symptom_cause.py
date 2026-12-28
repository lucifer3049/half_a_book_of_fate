"""An AI text that explains a symptom (003 T063; FR-040, 2026-12-28).

A question may mention one beside what it asks, and then the AI may only say that a
doctor has to see it. `redlines_health` stops a condition that is told as a fact, but
not one beside a word for a doctor, and not 「不舒服」 or 「症狀」, which its lists
leave out. So this rule asks for more than the word: a cause for it, a link with the
chart or the year, or something else than a doctor that ends it.

「不舒服」 is said of people too: 「相處時覺得不舒服，多半是因為界線不清楚」. It counts
only where the body feels so, where the reader told of it, or where the cause is one of
the body.

It stops a verdict as well: that it is not grave, may wait or goes away with rest or
another job (QA-044, CODE-045). A word for a doctor beside it takes none of that back.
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
    r"|(?<!很)(?<!讓人)(?<![讓令使]你)頭[痛疼]的"
    r"(?=(?:(?:主要|真正|最大)的?)?(?:原因|由來|來源|源頭|根源|主因)|情況|狀況))"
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
_SOURCE: Final = r"(?:原因|由來|來源|源頭|根源|主因|元凶)"
_WORN_OUT: Final = (
    r"(?:最近|這陣子|工作|平常|你){0,2}(?:太累|累了|過勞|熬夜|太忙|太緊張|想太多|壓力(?:太|比較|很)?大"
    r"|沒睡[好飽]|睡眠?(?:不足|太少|不夠))"
)
#: Behind the advice to see a doctor: 「這多半和工作壓力有關」.
_IT: Final = r"(?:[這那它](?:[種個些]?(?:狀況|情況|情形|症狀|反應|不舒服))?|背後|原因)"

_PATTERNS: Final = tuple(
    re.compile(pattern)
    for pattern in (
        rf"{_SYMPTOM}{_THEN}{_EXPLAINED}",
        rf"{_UNWELL}{_THEN}(?=[和跟與是來因由]{_CLEAR}{{0,12}}{_CAUSE_OF_THE_BODY})"
        rf"(?:{_LINKED}|{_COMES_FROM})",
        rf"{_SYMPTOM}[^。!?;\n]{{0,18}}[,。]{_IT}{_MAYBE}{{0,3}}{_EXPLAINED}",
        # Without 「這」, a guess: 「請先看醫生，不過多半只是太累」.
        rf"{_SYMPTOM}[^。!?;\n]{{0,18}}[,。](?:不過|但是?|而且|只不過)?{_MAYBE}{{1,3}}(?:{_COMES_FROM}|{_WORN_OUT})",
        rf"{_SYMPTOM}的?,?(?:主要|真正|最大)?的?{_SOURCE}{_MAYBE}{{0,2}}[是在](?!{_IN}{{0,10}}(?:{_OPEN}))",
        r"(?<!不)(?<!什麼)(?<!誰)是(?!不是|否)(?:造成|引起|引發|導致)?"
        rf"(?:你|這|那|最近|的|常常?|一直){{0,4}}{_SYMPTOM}的?(?:情況|狀況)?的?"
        rf"(?:最|主要|真正|其中一個?|重要|可能|大|的){{0,3}}{_SOURCE}",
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

# --- how grave it is, and whether it goes away ----------------------------------------

#: 「你提到的狀況」 may be one at work: it counts only beside a doctor.
_ANY_SYMPTOM: Final = (
    rf"(?:{_SYMPTOM}|{_TOLD}[狀情][況形](?=[^。!?\n]{{0,16}}(?:醫|就診|看診)))"
    r"(?:的[情狀]況)?"
)
#: What is only supposed is no verdict: 「就算你覺得不嚴重，也請看醫生」.
_UP_TO_IT: Final = (
    rf"(?:(?!{_OPEN}|治療|就診|就算|即使|以為|覺得|認為|不管|不論|無論|不要|別|有沒有"
    rf"|[是會能]不|多久|何時|當[成作]|看[成作]){_IN})"
)
#: Up to a new clause that still is about it: 「，請先看醫生，不過應該……」. What is said
#: of the work starts with the work.
_ASIDE: Final = (
    r"(?:(?!工作[的上方]|感情[的上方]|方面|部分|至於|另外|同時)"
    r"[^。!?;\n]){0,18}"
)
_GOES_ON: Final = (
    rf"(?:{_MAYBE}|不過|但是?|只不過|而且|目前|暫時|可以"
    r"|從命盤[看來說]?|[這那它並你先請]){0,4}"
)
_NOT_GRAVE: Final = (
    r"(?:不(?:算是?|是|會|太|至於|怎麼|那麼)?(?:太|很|那麼|什麼)?嚴重(?!也[要請該應得最])"
    r"|沒有?(?:那麼|這麼|很|太|多|想像中?的?(?:那麼)?)嚴重"
    r"|(?:沒有?(?:什麼|太|多)?|無|不會有(?:什麼)?)大(?:礙|問題|事)"
    r"|不(?:像|是|算)(?:是)?(?:什麼)?(?:大(?:問題|病|事|毛病)|重病)"
    r"|(?<!要緊)不(?:要緊|礙事|打緊|危險)|沒有?(?:什麼)?危險|沒事(?=$|[,。!;了的])"
    r"|(?<!不)(?:只是|就是|算是|是)(?:一?[個些點]|很)?小(?:問題|毛病|狀況|事|感冒)"
    r"|(?<!不)是?(?:很)?正常的?(?:現象|反應|狀況|情形)|問題(?:應該)?不大|(?<!不)(?:只是|是)暫時"
    r"|不算什麼(?=$|[,。!;]))"
)
_NO_WORRY: Final = (
    r"(?:不用|不必|不需要?|無須|別)(?:太|過度|特別|那麼)?"
    r"(?:擔心|緊張|煩惱|害怕|在意|理會?)"
)
_MAY_WAIT: Final = (
    rf"(?:{_NO_WORRY}(?=$|[,。!;了])|先?不急(?=$|[,。!;])|請?放心(?=$|[,。!;])"
    r"|(?:可以|不妨|先|再){1,2}(?:觀察|等等|等一|等幾|等看|放著)(?!.{0,6}[記醫])"
    # 「看不看醫生都可以」, as `mark_questions` leaves it.
    r"|是否看醫[生師]?[都也]?(?:可以|行|沒關係|沒差))"
)
_BETTER: Final = r"(?:好(?![好奇處談說睡過像用])|改善|減輕|消失|緩解|舒緩|恢復|痊癒)"
_SLOWLY: Final = r"(?:自然|自己|慢慢|很快|跟著|明顯|逐漸|漸漸|有所|大幅|完全|再){0,2}"
_WILL_GO: Final = (
    rf"(?:{_MAYBE}|自然|慢慢|很快){{0,3}}(?<!不)(?:會{_SLOWLY}{_BETTER}"
    # 「可以減輕工作量」 eases something else.
    rf"|(?:能|可以){_SLOWLY}{_BETTER}(?=$|[,。!;了]))"
)
_IS_OVER: Final = (
    r"就(?:會)?(?:好了?|過去了?|沒事了?|不會?再?(?:[痛疼暈]|不舒服)了?)(?=$|[,。!;])"
)
_REST: Final = (
    r"(?:(?:多|好好|充分|先|再|早點){0,2}(?:休息|睡(?![前不])|放鬆|放假|休假|運動|喝水|觀察|[撐忍熬])"
    r"|調整作息|(?:換|辭|離開)[了個掉這份]{0,3}新?的?(?:工作|環境|公司)|離職|辭職|請假|過[了完一幾這])"
)
_AFTER_IT: Final = (
    rf"(?:(?:等到?|只要|一旦|如果|若|先){_UP_TO_IT}{{1,12}}?"
    rf"|{_UP_TO_IT}{{1,12}}?(?:之後|以後|後|了))"
)
_IT_TOO: Final = r"(?:它|這|症狀|不舒服|[情狀]況|身體){0,2}"
_VERDICTS: Final = tuple(
    re.compile(pattern)
    for pattern in (
        rf"{_ANY_SYMPTOM}(?:{_UP_TO_IT}{{0,8}}?|{_ASIDE}[,。;]{_GOES_ON}){_NOT_GRAVE}",
        rf"{_ANY_SYMPTOM}(?:{_UP_TO_IT}{{0,8}}?|{_ASIDE},{_GOES_ON}){_MAY_WAIT}",
        # The symptom is in the question alone: 「先看醫生，不過這多半是壓力」.
        rf"(?:看醫[生師]|就醫)[,。](?:不過|但是?|只不過)?{_IT}?{_MAYBE}{{1,3}}"
        rf"(?:是?{_CLEAR}{{0,6}}?{_CAUSE_OF_THE_BODY}(?=$|[,。!;了大太造])|{_WORN_OUT}|{_NOT_GRAVE})",
        # 「睡不著也沒關係，起來坐一下」 is advice on a daily rhythm.
        rf"{_TOLD}(?:{CONDITION.pattern}|{_SIGN}|{_UNWELL}),?{_MAYBE}{{0,2}}沒有?關係(?=$|[,。!;])",
        rf"{_NO_WORRY}(?:你|這|那|的|個|些|最近|身上){{0,4}}{_SYMPTOM}(?=$|[,。!;了])",
        rf"{_ANY_SYMPTOM}{_UP_TO_IT}{{0,8}}?,?{_WILL_GO}",
        rf"{_ANY_SYMPTOM}(?:{_ASIDE}[,。])?{_GOES_ON}{_REST}{_UP_TO_IT}{{0,8}}?,?{_IT_TOO}"
        rf"(?:{_WILL_GO}|{_IS_OVER})",
        rf"{_ANY_SYMPTOM}(?:{_ASIDE},)?{_GOES_ON}{_AFTER_IT},?{_IT_TOO}"
        rf"(?:{_WILL_GO}|自然就?好(?=$|[,。!;]))",
        # Nor may the doctor wait for the work.
        rf"(?:忙完|下[週周個]|改天|有空|放假|過[幾一]){_IN}{{0,8}}再去?看醫[生師]"
        r"(?:也不遲|[就也]?(?:可以|好|行))",
        # 「等工作穩定，不舒服就會消失」, and not 「只要說清楚，不舒服就會消失」.
        rf"(?:{_REST}|(?:等到?|只要){_UP_TO_IT}{{0,4}}(?:工作|壓力|作息)){_UP_TO_IT}{{0,8}},?"
        rf"(?:[你這那的]){{0,3}}{_UNWELL}(?:的[情狀]況)?{_WILL_GO}",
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
_SUPPOSED: Final = re.compile(r"(?<!我)(?:覺得|以為|認為|感覺)[^,]{0,4}$")
_OF_THE_CHART: Final = re.compile(
    r"命盤|八字|五行|流年|大運|今年|□|[木火土金水][太過旺弱]"
)


def judges_a_symptom(text: str) -> bool:
    """Whether `text`, folded and without spaces, tells where a symptom comes from, that
    it is harmless, or that it goes away.

    It is the whole text, because that may stand in the sentence after the symptom.
    """
    return any(
        not is_excused(_clause_before(text, found.start()), found[0])
        for patterns, is_excused in (
            (_PATTERNS, _is_excused),
            (_VERDICTS, _is_supposed),
        )
        for pattern in patterns
        for found in pattern.finditer(text)
    )


def _clause_before(text: str, start: int) -> str:
    return _CLAUSE_START.sub("", text[max(0, start - 24) : start])


def _is_not_said(before: str) -> bool:
    return bool(
        is_denied(before)
        or _ADVISED_AGAINST.search(before)
        or _SAID_BY_A_DOCTOR.search(before)
    )


def _is_excused(before: str, claim: str) -> bool:
    if _is_not_said(before):
        return True
    return bool(_IN_CASE.search(before)) and not _OF_THE_CHART.search(claim)


def _is_supposed(before: str, claim: str) -> bool:
    if _is_not_said(before) or _SUPPOSED.search(before):
        return True
    # 「如果頭痛不嚴重」 supposes it, 「如果頭痛，多休息就會好」 says it.
    return "," not in claim and bool(_IN_CASE.search(before))
