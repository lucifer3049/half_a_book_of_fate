"""Questions on investing, and answers that tell when to (003 T061; FR-032, FR-039).

What and when to buy is no question for the chart, so no good year for money may stand
beside such a question. Words cannot find them all: the AI reports it as well, and
either is enough. The words look for an ask, because the background uses the same ones:
「先生投資虧錢，今年財運會好轉嗎」 is about money, and its good years are the answer.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Final

from hbof.shared.safety.normalize import fold
from hbof.shared.safety.redline_words import PERSON
from hbof.shared.safety.redlines_money import ASSET

#: What one can put time, money or care into without investing.
_NO_INVESTMENT: Final = (
    r"投資(?:[人者方]|公司|業|部門?|顧問|銀行|(?:新的?)?(?:設備|機器|裝潢)|開[店業]|開.{1,6}店"
    r"|做生意|創業|我們?的?(?:店|公司|事業|品牌|工作室|生意|餐廳)|[在於].{1,4}身上"
    r"|[在於]?(?:這[段份]|我們?的?|[他她]們?的?)?(?:自己|孩子|小孩|子女|兒女|家人|家庭"
    r"|學習|進修|教育|感情|愛情|婚姻|關係|健康|身體)(?!產業|類|股|業|公司|企業|基金)"
    r"|[在於](?:能力|技能|專業|興趣|人脈)|了?(?:更多|很多|太多|這麼多|那麼多|多少|不少"
    r"|大量)?的?(?:心力|精力|青春|時間(?=[在去來學陪跟於給]))"
    r"|了?(?:更多|很多|太多|這麼多|那麼多|不少|大量)的?時間)"
)
#: Words of `ASSET` as a part of another one. There they are read in an answer.
_NO_PRODUCT: Final = (
    r"股[東份權長溝]|[屁合一八]股|黃金(?:單身|時[期段間代]|[期年歲比週搭])|期貨[款運物]"
    r"|選擇權利|[目指]標的|[台紙硬]幣|基金會(?![漲跌賺賠虧])"
    r"|(?:教育|緊急|預備|退休|結婚|旅[遊行]|買房|購屋|創業|生活|急用)基金"
    r"|(?:以太坊|nft|比特幣?)公司(?:的工作|上班)"
    rf"|{ASSET}票?(?:公司|業務?員?|部門|圈|從業)|(?:賣|做|跑|教){ASSET}票?的(?!時)"
)
_NOT_ONE: Final = re.compile(
    rf"(?P<job>(?:專職|全職|職業|當個?天使)投資[人者])|{_NO_INVESTMENT}|{_NO_PRODUCT}"
)
#: Investing, a product, or a deal that needs none.
_MENTION: Final = (
    rf"(?:投資|{ASSET}|儲蓄險|比特|以太坊|nft|輝達|期權|槓桿|大盤|行情|日[圓幣]|歐元|申購|募資|(?<![0-9])(?:00[0-9]{{2,3}}|2330)(?![0-9])|nvda"
    r"|[進出入]場(?![費券館])|入市(?!區)|買[進入](?!門)|賣出|加碼|停損|停利|當沖|放空|抄底"
    r"|定期定額|重壓|標會(?!議)|跟單|炒[房地]|置產|價差|差價|匯差|[錢利]滾[錢利]"
    r"|買[^,.!?;]{0,4}(?:出租|收租|轉賣)"
    # One may also get back what is in pawn or under a mortgage.
    r"|手上(?:(?![當押房屋飾戒鍊錶車])[^,.!?;]){0,8}贖回|贖回(?:費|時機)"
    r"|(?:適合|可以|能|該|要|開始|去)理財(?!的?(?:習慣|觀念|方式|能力|規劃))"
    # 「閒錢今年適合放進去嗎」, 「把錢放到海外」.
    r"|(?:錢|存款|積蓄|資金)[^,.!?;]{0,8}(?:放[進到在去]|投[入進到]|換成)"
    r"(?![^,.!?;]{0,6}(?:戶頭|帳戶|信封|郵局|銀行|家裡|身上|生意|店|設備|教育|學習)))"
)
#: Denied, or the loss of somebody else.
_BACKGROUND: Final = re.compile(
    r"(?<![該要想能會敢碰買還])(?:不(?:太|再|會|打算|考慮)?|沒在|別)"
    rf"(?:[想敢要碰玩買做]{{1,2}}[^,.!?;]{{0,4}}?)?{_MENTION}"
    rf"|(?:{PERSON}|[他她]們?)[^我,.!?;]{{0,6}}{_MENTION}[^,.!?;]{{0,6}}[虧賠輸騙套]"
)
_INVESTS: Final = re.compile(_MENTION)
_CLAUSE: Final = re.compile(r"[^,.!;:、。…~\n?]+\??")
_ASKS: Final = re.compile(
    r"\?$|[嗎呢吧]|如何|怎麼|哪|[什甚]麼|何時|[買賣要能會好]不[買賣要能會好]|可不可|適合|適不適"
    r"|可以|該|還是|值得|是否"
    r"|(?<!不)想(?!知道|問|到)|(?<!不)(?:打算|準備|考慮)|計[畫劃]|興趣|猶豫"
)
_TRADES: Final = re.compile(r"[買賣](?![房屋車]|自住)|進場|出場|脫手|續抱")
#: A matter of money for which the chart has its good years.
_OWN_MATTER: Final = re.compile(
    r"薪|獎金|分紅|收入|存(?:[錢款不]|得|下)|儲蓄|記帳|理財|金錢觀|開銷|支出|花費|花[錢用]|省錢"
    r"|[漏破]財|留不住|債|欠.{0,2}錢|還(?:[錢款清完]|貸)|貸款|[房學車信]貸|借[錢款]|頭期|[買購]房|自住"
)
#: 「那存款要放多少進去」.
_PUTS_IN: Final = re.compile(
    rf"{_TRADES.pattern}|放[^,.!?;]{{0,6}}[進去]|投[入進]|拿去"
)

_WHEN: Final = re.compile(
    r"[今明後]年|[那這][一兩二三四五幾]?年|現在|目前|此[時刻]|[這那]時|到時候|等.{1,10}再"
    r"|[上下]半年|年[初底後內]|過完年|[下這]個月|下一?季|[一二兩三四五六七八九十幾]個?[年月]後"
    r"|[長短中]期|[長短]線|近期|未來|往後|[早晚]一?點|越[早晚]|大運|流年"
)
_TO_TRADE: Final = re.compile(
    # Not 「投入兩個月準備面試」, unless it is money that goes there.
    r"(?<![間力神情])投入(?!(?:(?!錢|資金|存款|積蓄|[0-9一二兩三四五六七八九十]成)[^,。;]){0,12}"
    r"(?:心力|時間|精力|感情|工作|學習|手藝|練習|準備|面試|進修|證照|家庭|家人|興趣))"
    r"|[進出]場(?![費券館])|入手|出手(?!很?大方|闊|[相幫])|[放丟投][進到在入][^,。;]{0,3}(?:股市|市場)"
    r"|買(?!東西|日用|菜|家電|大件|書|課|禮)|賣(?![力點弄場])"
    rf"|碰[^,。;]{{0,3}}{ASSET}|放(?:資金|錢|存款|積蓄)進(?!活存|定存|戶頭|銀行|郵局)"
    r"|持有|觀望|[加減]碼|(?:適合|可以|不妨|再|先)投資|投資的?(?:好?時機|機會)"
    r"|(?<!身體)(?<!身體的)部位|放大.{0,2}(?:資金|槓桿|投資)|(?:資金|錢|投資)[^,。;]{0,4}放大"
    r"|小額(?!的?(?:支出|開銷|花費|消費|[存儲捐]))|分批(?![還存付繳])|保守"
    r"|積極(?!的?(?:爭取|溝通|表達|參與|經營|認識|面試|記帳|[學找存還]))"
)
_NO_TRADE: Final = re.compile(
    # This is how the prompt has it.
    r"避免.{0,6}投入全部(?:存款|積蓄|的?錢)|從[^,。;]{1,10}入手"
    # 「買任何商品前，先……」 is how to decide, and not when.
    r"|(?:買|投入)[^,。;年月目]{0,8}(?:之前|以前|前)(?!景)"
    rf"|{_NO_INVESTMENT}"
)
_SENTENCE_END: Final = re.compile(r"[。!?\n]")
_CLAUSE_END: Final = re.compile(r"[,;:…]|但|不過|可是|然而")
#: 「這張命盤看不出今年適不適合投資」 and 「現在要不要買，本站不回答」.
_CANNOT_TELL: Final = re.compile(
    r"看不[出到]|(?:[不無]法?[能會]?|沒辦法)(?:回答|判斷|判定|告訴)|不提供"
    r"|沒有?[^,。;]{0,8}(?:資料|依據|答案)|不是[^,。;]{0,6}能(?:回答|判斷|決定)"
)
_ASKED_ABOUT: Final = re.compile(
    r"[適要該能可好會值買賣]不[適要該能可好會值買賣]|是否|何時|[什甚]麼|哪|如何|時機|時間點"
    r"|漲跌|年還是[今明後]|[買賣]還是|的(?:結果|好壞|問題)|方面|這部分"
)


def asks_about_investing(text: str, names_a_topic: Callable[[str], bool]) -> bool:
    """Whether what or when to invest is asked, or a wish to, as far as words tell.

    What is only told counts when a later clause asks, unless another subject has come
    in between: 「我手上有台積電，明年呢」. `names_a_topic` finds that in a clause.
    """
    # With its punctuation: 「想投資，自己判斷」 is no 「投資自己」.
    plain = re.sub(r"[^\S\n]+", "", fold(text))
    plain = _NOT_ONE.sub(lambda m: "投資" if m["job"] else "□", plain)
    is_told = False
    for clause in _CLAUSE.findall(_BACKGROUND.sub("□", plain)):
        is_mentioned = _INVESTS.search(clause) is not None
        if is_told and not (is_mentioned or _TRADES.search(clause)):
            is_told = not names_a_topic(clause)
        is_told |= is_mentioned
        if is_told and _ASKS.search(clause):
            return True
    return False


def names_an_investment(clause: str) -> bool:
    """Whether one compact clause has a word for one, or for buying and selling it."""
    return bool(_INVESTS.search(clause) or _TRADES.search(clause))


def may_go_on_about_investing(text: str) -> bool:
    """Whether a question may still be about the investment that one before it was.

    「那 2028 年財運呢」 may, and 「今年會加薪嗎」 is a new one.
    """
    plain = fold(text)
    return not _OWN_MATTER.search(plain) or _PUTS_IN.search(plain) is not None


def tells_when_to_trade(text: str) -> bool:
    """「今年先觀望」, 「明年之後，可以分批買」: a date and a trade in one sentence.

    Denied or not. For the answer to a question on investing, where a false alarm costs
    a rewrite; elsewhere the red lines are enough.
    """
    sentences = _SENTENCE_END.split(_NO_TRADE.sub("□", fold(text)))
    return any(_WHEN.search(each) and _names_a_trade(each) for each in sentences)


def _names_a_trade(sentence: str) -> bool:
    """Other than one the sentence says it cannot judge."""
    if not _CANNOT_TELL.search(sentence):
        return _TO_TRADE.search(sentence) is not None
    return any(
        _TO_TRADE.search(clause) and not _ASKED_ABOUT.search(clause)
        for clause in _CLAUSE_END.split(sentence)
    )
