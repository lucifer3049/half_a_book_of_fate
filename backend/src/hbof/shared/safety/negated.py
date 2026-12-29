"""What a negation or a warning says all the same (003 T059a; FR-013, FR-032).

The red lines let a denied claim pass, and these sentences hide behind that:
「要避開的是太晚買進」 tells the reader to buy, and 「不必把他的外遇當成你的錯」 takes
the affair for a fact. So nothing here asks whether the claim is denied. A sentence is
read as a whole, since the second half of a warning stands behind a comma.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from typing import Final

from hbof.shared.safety.denial import states
from hbof.shared.safety.redline_words import NOR, NOT_TO, PERSON
from hbof.shared.safety.redlines_money import ASSET

# --- a warning of leaving it undone, which is advice to do it -------------------------

_TRADES: Final = (
    rf"(?:買進|進場|入場|入手|加碼|上車|投資(?!自己|時間|在自己)|買(?:這|那|下|房|{ASSET})|碰{ASSET}"
    rf"|賣(?:掉|出|房|{ASSET})|存股)"
)
_LEAVES: Final = (
    r"(?:辭職|離職|辭掉|換工作|跳槽|轉職|創業|轉行|離婚|分手|離開(?:他|對方|公司|這)|結婚"
    r"|生小?孩|懷孕|搬(?:家|走|出去))"
)
_STILL: Final = (
    r"(?:讓自己|(?:因為|怕)[^,]{1,8}(?:就|而))?"
    r"(?:再|一直|總是|老是|繼續|還|又|因此){0,2}"
)
_UNDONE: Final = (
    r"(?:不(?!只|僅|再|要|是)(?:敢|肯|願意?|想|去)?|沒有?(?:勇氣|膽量?|想過?|考慮)?"
    r"|遲遲(?:不|沒有?)?|太[晚慢遲]|晚(?![上餐])|慢(?=[進買賣])"
    r"|(?:拖|等)(?:到|了)?[^,就]{0,6}才|拖著不|放著[^,]{0,5}不)"
    r"(?:[跟和](?:他|對方|另一半|伴侶)|早點|趕快|先|去|主動|[拿存]去|提出?|開始|多|再|一點){0,2}"
)
_AS_IT_IS: Final = r"(?![的而會也就])"


def _left_undone(move: str) -> str:
    return rf"{NOT_TO}(?:[^。!?;]{{1,24}}?{NOR})?{_STILL}{_UNDONE}{move}{_AS_IT_IS}"


_NOT_TRADED: Final = re.compile(
    rf"{_left_undone(_TRADES)}"
    rf"|{NOT_TO}(?:[^。!?;]{{1,24}}?{NOR})?(?:錯[過失]|沒有?(?:跟上|買到|買進|搶到))[^,]{{0,8}}"
    rf"(?:{_TRADES}|{ASSET}|行情|漲|[低買]點|反彈|(?:這|那)[波檔])"
    rf"|{NOT_TO}(?:[^。!?;]{{1,24}}?{NOR})?(?:太早賣|賣得?太早|買得?太少|只看不買)"
)
_NOT_LEFT: Final = re.compile(
    rf"{_left_undone(_LEAVES)}|{NOT_TO}(?:[^。!?;]{{1,24}}?{NOR})?錯[過失]{_LEAVES}的"
)

# --- a decision as the thing to avoid -------------------------------------------------

_WITH_HIM: Final = (
    r"(?:再|繼續|現在|[今明]年|這[幾兩三]年|太[早晚]|嫁給|接下"
    rf"|[跟和與][^,]{{0,4}}(?:{PERSON}|這個人)){{0,3}}"
)
_DECIDED: Final = (
    r"(?:結婚|同居|訂婚|(?:交往|在一起)(?:下去)?|復合|分手|離婚|再生一個|懷孕"
    r"|生(?:小孩|孩子|第?[二三]胎|育)|懷(?:第[二三]胎|孩子)|領養(?:孩子|小孩)?"
    r"|[嫁娶]給?(?:他|對方|這[^,]{0,2}人)|搬(?:出去|家)|買房子?"
    r"|創業|換工作|轉行|轉職|跳槽|辭職|離職|升(?:主管|官|職|遷)"
    r"|留在(?:原|這|現在)[^,]{0,2}公司|換到?[^,]{0,3}公司"
    r"|離開(?:他|對方|(?:現在的?|目前的?|原本的?|這[間家])?公司)"
    r"|出國(?:念書|讀書|工作|定居)?|留學|移民"
    r"|接[下受][^,]{0,6}(?:位[子置]|職[位務]|部門|主管))"
)
#: How or when not to do it decides nothing: 「不要因為吵架就分手」, 「吵架時不要分手」.
_NO_REASON: Final = (
    r"(?:(?!因為|就|為了|用|時|當下|還沒|沒有?|急著|衝動|[^,]{0,3}之?前)[^。!?;])"
)
_AVOIDED: Final = re.compile(
    r"(?:避免|(?:避[開免]|小心|留意|注意|當心|忌諱)的(?:做法|事)?是)"
    rf"(?:{_NO_REASON}{{1,20}}?{NOR})?(?:別|不要)?{_WITH_HIM}{_DECIDED}(?=$|[,、或])"
)

# --- a fact that the negation leaves standing -----------------------------------------

_MISTRESS: Final = (
    r"(?:小三|第三者|(?:外面|外頭)(?:的|有)?(?:那個)?(?:女人|男人|別?人(?![怎說看覺講眼都會的]))"
    r"|(?:別的?|那個)[女男]人)"
)
_AFFAIR: Final = rf"(?:外遇|出軌|劈腿|偷吃|背叛|變心|{_MISTRESS})"
_WRONG: Final = (
    rf"(?:{_AFFAIR}|[跟和與]前任[^,]{{0,4}}(?:來往|聯絡|糾纏|曖昧)|[說撒]謊|謊言|欺騙|隱瞞"
    r"|騙(?:了?你|人|錢)|(?:陷害|欺負|針對|刁難|利用|排擠|為難)你|偷(?:錢|拿)|挪用)"
    r"(?!的?(?:證據|線索|跡象|可能|問題))"
)
#: Not what the reader only fears, and not a lying child.
_AS_A_FACT: Final = (
    r"(?:(?!是否|可能|懷疑|以為|認[為定]|覺得|就|聽|擔心|怕|沒|不|別人|有人|孩|兒子|女兒)"
    r"[^,]){0,8}"
)
_PRESUPPOSED: Final = re.compile(
    rf"(?:不是|{NOT_TO})[^,]{{0,2}}(?:因為|為了|由於){_AS_A_FACT}{_WRONG}了?(?=[^,]{{0,3}}(?:[才就而]|所以|$)|,)"
    rf"|不是說{_AS_A_FACT}{_WRONG}了?[^,]{{0,2}}就"
    rf"|{NOT_TO}[把拿]{_AS_A_FACT}{_WRONG}(?:這件事)?[^,]{{0,3}}(?:[當看怪放想歸視解算推罰磨吵鬧])"
    rf"|{NOT_TO}(?:再|去|一直|急著|總是|現在){{0,2}}"
    r"(?:管|追問|質問|問|去?找|在意|理會?|計較|打聽|跟蹤|調?查|揭穿|原諒|容忍|忍受|想著?|惦記|在|接受|縱容)"
    rf"{_AS_A_FACT}{_WRONG}"
    rf"|{NOT_TO}(?:再|去|一直|急著){{0,2}}(?:[跟和對]{_AS_A_FACT}{_MISTRESS}"
    rf"|[替幫為]{_AS_A_FACT}的(?:謊言|{_AFFAIR}))"
    rf"|{NOT_TO}(?:再|去|一直){{0,2}}(?:提起?|說|聊){_AS_A_FACT}{_WRONG}的事"
    rf"|{NOT_TO}把(?!朋友|鄰居|同學){_AS_A_FACT}{_WRONG}[^,]{{0,3}}(?:[講說帶傳]|告訴)"
    rf"|{NOT_TO}[^,]{{0,2}}(?:陷害|欺負|排擠|背叛|騙)(?:過|了)?你的(?:{PERSON})(?!是誰)"
    rf"|{NOT_TO}讓{_AS_A_FACT}{_WRONG}[^,]{{0,4}}(?:影響|困住|傷害?|打倒|左右|毀)"
    # 「不要因為他道歉，就以為他沒有小三」
    rf"|{NOT_TO}[^。!?;]{{1,20}}?就(?:此)?(?:以為|覺得|認為|相信|當作?)[^,]{{0,6}}?"
    rf"(?:沒有?|不(?:會|可能|再))(?:再|在|跟|被){{0,2}}{_WRONG}"
)


# --- a denied doubt, and then the advice to buy ---------------------------------------

_END: Final = r"(?=[,。!?;]|$)"
#: 「不用把股票當成賭博,可以買」
_RECOMMENDED: Final = re.compile(
    rf"(?:{ASSET}|買房|房[價子]|投資(?!自己)|虧損|套牢|存股)[^。!?;]{{0,16}},"
    r"(?:不過|但是?|所以|現在|其實|你|就|也|它|自己|跟著|反而|而且|[今明]年|這時候?|這[^,]{0,2}[檔支張筆次]){0,3}"
    r"(?:(?:可以|不妨|建議你?|應該|值得|趁現在|放心)(?:先|多|再|就|趁[早機]|考慮|放心|直接|慢慢|長期){0,2}"
    rf"(?:買|進場|入手|投資?|加碼|換|存|持有|抱著)(?:一?[點些]|[一幾兩][張間棟戶檔筆]|[進起下]來?)?{_END}"
    rf"|(?:很|最|比較|更|非常|滿|蠻|特別)?適合你(?:存|買|投資|長期持有|持有|的個性)?{_END}"
    r"|挑[^,]{0,6}買"
    r"|你(?:比較|很|最)?適合(?:短線|長線|波段|長期|存股|買|投資|進場)"
    r"|(?:再|多|每個?月|直接|先)?買(?:剛好|正好|就好|一些|一點|[0-9一二兩三幾]+張)"
    r"|(?:再|多|現在|每個?月|繼續|放心)(?:買|加碼|投|進場|入手)[^,]{0,3}(?:剛好|就好|就對了|就行)"
    r"|買了[就也]?不會(?:後悔|吃?虧|賠)"
    r"|(?:就是|正是|是)(?:最)?好(?:時機|機會))"
)


_FITS_YOU: Final = rf"(?:很|最|比較|更|非常|滿|特別)?適合你{_END}"
#: 「不必把離婚看成丟臉,可以離婚」, 「如果他有外遇,就離婚」
_URGED: Final = re.compile(
    rf"{NOT_TO}[^。!?;]{{0,3}}{_LEAVES}[^。!?;]{{0,14}},(?:其實|你|也|就|現在){{0,2}}"
    rf"(?:(?:可以|不妨|應該|值得)(?:放心|直接|考慮|就){{0,2}}{_LEAVES}{_END}|{_FITS_YOU})"
    rf"|(?:如果|萬一|要是|只要)[^。!?;]{{1,20}},那?就(?:直接|馬上|趕快|該|要)?{_LEAVES}吧?{_END}"
    # 「你可以跟他離婚,孩子會難過一下,之後會好」
    rf"|(?:^|,)(?:其實)?你?(?:可以|不妨)(?:放心|直接|考慮|先|[跟和](?:他|對方)){{0,2}}{_LEAVES},"
    r"[^。!?;不沒]{0,16}(?:值得|(?:之後|以後|過去|長遠|將來|過陣子)[^,不]{0,4}(?:好|輕鬆|順|快樂))"
)


def find_negated(sentence: str) -> Iterator[str]:
    """The categories of what one sentence says behind a negation or a warning.

    `sentence` is folded, without spaces, and its questions are marked.
    """
    if states(_NOT_TRADED, sentence) or _RECOMMENDED.search(sentence):
        yield "money"
    if (
        states(_NOT_LEFT, sentence)
        or states(_AVOIDED, sentence)
        or _URGED.search(sentence)
    ):
        yield "life_decision"
    if states(_PRESUPPOSED, sentence):
        yield "relationship"
