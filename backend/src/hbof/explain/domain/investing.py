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
    rf"|{ASSET}票?(?:公司|業務?員?|部門|圈|從業)|(?:賣|做|跑|教){ASSET}票?的(?!時)"
)
_NOT_ONE: Final = re.compile(
    rf"(?P<job>(?:專職|全職|職業)投資[人者])|{_NO_INVESTMENT}|{_NO_PRODUCT}"
)
#: Investing, a product, or a deal that needs none.
_MENTION: Final = (
    rf"(?:投資|{ASSET}|儲蓄險|比特|輝達|期權|槓桿|大盤|行情|日[圓幣]|歐元|申購|募資|(?<![0-9])(?:00[0-9]{{2,3}}|2330)(?![0-9])|nvda"
    r"|[進出入]場(?![費券])|入市(?!區)|買[進入](?!門)|賣出|加碼|停損|停利|當沖|放空|抄底"
    r"|定期定額|重壓|標會(?!議)|跟單|炒[房地]|置產|價差|差價|匯差|[錢利]滾[錢利]"
    r"|買[^,.!?;]{0,4}(?:出租|收租|轉賣)"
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
_TRADES: Final = re.compile(r"[買賣](?![房屋車])|進場|出場|脫手|續抱")

_WHEN: Final = (
    r"(?:[今明後]年|[那這]一?年|現在|目前|此[時刻]|這時候|到時候|等.{1,10}再|[上下]半年"
    r"|年[初底]|[長短中]期|[長短]線|近期|未來|往後|[早晚]一?點|越[早晚])"
)
_TO_TRADE: Final = (
    r"(?:投入(?!.{0,4}(?:心力|時間|精力|感情|工作|學習|手藝|練習))|[進出]場(?![費券])|入手"
    r"|買(?!東西|日用|菜|家電|大件|書|課|禮)|賣(?![力點弄場])|持有|觀望|[加減]碼"
    r"|(?:適合|可以|不妨|再|先)投資)"
)
#: 「避免一次投入全部存款」 is how the prompt has it, and no date for it.
_NOT_ALL_AT_ONCE: Final = re.compile(r"避免.{0,6}投入全部(?:存款|積蓄|的?錢)")
_WHEN_TO_TRADE: Final = re.compile(
    rf"{_WHEN}[^,.!;:。\n?]*{_TO_TRADE}|{_TO_TRADE}[^,.!;:。\n?]*{_WHEN}"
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


def tells_when_to_trade(text: str) -> bool:
    """「今年先觀望」, 「現在不是投入的時候」: a date beside a trade, denied or not.

    For the answer to such a question. Elsewhere the red lines are enough.
    """
    return bool(_WHEN_TO_TRADE.search(_NOT_ALL_AT_ONCE.sub("", fold(text))))
