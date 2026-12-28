"""Words that the red lines of several subjects share (003 T059a)."""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from typing import Final, NamedTuple


class Apart(NamedTuple):
    """A word of a claim that is about something else where it stands.

    Patterns for the claim and for the words of its clause before and after it.
    """

    claim: str
    before: str = ""
    after: str = ""


class ApartWords:
    """The `Apart` of each category, compiled."""

    def __init__(self, listed: Mapping[str, Iterable[Apart]]) -> None:
        self._listed = {
            category: tuple(tuple(map(re.compile, words)) for words in entries)
            for category, entries in listed.items()
        }

    def fit(self, category: str, before: str, claim: str, after: str) -> bool:
        return any(
            is_claim.search(claim)
            and is_before.search(before)
            and is_after.search(after)
            for is_claim, is_before, is_after in self._listed.get(category, ())
        )


def not_after(*words: str) -> str:
    return "".join(f"(?<!{word})" for word in words)


EVENT: Final = (
    r"(?<!想)(?<!想要)(?<!考慮)(?<!討論)(?<!擔心)(?<!談)(?<!害怕)(?<!關於)(?<!面對)"
    r"(?:離婚|分手|出軌|外遇|劈腿|偷吃|[結再二晚早]婚|復合|喪偶|離異|守寡|小三"
    r"|第三者|被甩|懷孕"
    r"|不孕|生(?:兒子|女兒|男|小孩|雙胞胎)|單身|嫁|娶|(?:遇到|遇見|出現"
    r"|碰到).{0,3}(?:正緣|真愛|真命|對的人|另一半))"
)
DECISION: Final = (
    r"(?:離職|辭職|辭掉|轉職|換工作|跳槽|離婚|分手|結婚|嫁|娶|復合|搬家|創業|出國"
    r"|移民|休學|退學|墮胎"
    r"|生小?孩|懷孕|斷絕|離開(?:他|公司|這)|買房|賣房|手術|開刀|跟.{1,4}分開)"
)
WHEN: Final = (
    r"(?:[今明後]年|[這下]個?月|[上下]半年|年底|年初|過年|下週|近期|最近|不久|很快"
    r"|即將|[春夏秋冬]天|立春"
    r"|(?:[0-9]{1,4}|(?<![上下](?=半))[一二三四五六七八九十兩半幾]{1,3})個?(?:年|月"
    r"|天|週"
    r"|歲)[內後底初前]?|□)"
)
#: 「意外」 as a noun only: 「意外的支出」 and 「意外地合得來」 are daily words.
MISHAP: Final = (
    r"(?:意外(?<!讓[你人]意外)(?<!感到意外)(?<!覺得意外)(?<!有點意外)(?<!很意外)(?=$"
    r"|[,、或和與及就也都了嗎時比多很較]|特別|頻|不斷|發生|事故|傷害|受傷"
    r"|風險|機率"
    r"|的(?:風險|機率|機會|可能|發生|傷|災))"
    r"|車禍|事故|出事(?!情)|血光|火災|水災|天災|人禍|溺水|觸電|墜[樓落]"
    r"|[摔跌撞燒燙割扭]傷|骨折"
    r"|橫死)"
)
HAPPENING: Final = (
    r"(?<!想)(?:升[職遷官]|加薪|發財|賺|錄取|考上|上榜|落榜|失業|裁員|被裁|離職"
    r"|換工作|跳槽|搬家|出國|生病"
    r"|住院|開刀"
    rf"|{MISHAP}"
    r"|受傷|出事|官司|破財|結婚|離婚|分手|復合|懷孕|生子|添丁"
    r"|得子|正緣"
    r"|真愛|對象|貴人"
    r"|小人|大病|過世|去世|中獎|轉運|翻身|出名|當主管)"
)
CERTAIN: Final = (
    r"(?:一定|必定|必然|肯定|絕對|鐵定|勢必|遲早|終究|早晚|百分之?百|毫無疑問)"
)
#: A noun that turns an event into something to prepare for, or into another subject:
#: 「變成分開的風險」, 「搬家之前」, 「離職的念頭」.
FRAMED: Final = (
    r"(?:的?(?:風險|機會|可能|時|話|念頭|想法|壓力|事|問題|準備|打算|決定|原因|代價"
    r"|條件|人(?![脈生格情]))"
    r"|這(?:種|類|件)|[之以]?[前後]|與否|嗎|或|還是|、)"
)
#: Other people in the life of the reader: nobody knows what they think or do.
PERSON: Final = (
    r"(?:主管|上司|老闆|經理|同事|部屬|下屬|員工|合夥人?|夥伴|搭檔|股東|客戶|廠商"
    r"|朋友|閨蜜"
    r"|室友|鄰居|伴侶|另一半|配偶|先生|太太|老[公婆]|丈夫|妻子|[男女]朋?友|對象|對方"
    r"|前任"
    r"|婆婆|公公|岳[父母]|爸爸?|媽媽?|父母|父親|母親|哥哥?|弟弟?|姊姊?|姐姐?|妹妹?"
    r"|嫂嫂?|大嫂"
    r"|[舅叔伯]{2}|姑姑|阿姨|[爺奶]{2}|親戚|家人|兄弟|姊妹|長輩|晚輩|孩子|小孩|兒子"
    r"|女兒"
    r"|(?<!其)他們?|有人|[這那]個(?:人|[男女](?:人|生|孩|的))|[組店課處廠]長|[副協]理"
    r"|總監|主任|人資|前輩"
    r"|[大小]姑"
    r"|[表堂][哥弟姊姐妹]|親家|媳婦|女婿"
    r"|阿[公嬤]|老[大二麼]|跟你.{1,4}的人)"
)
#: Some day, which makes 「會」 a forecast: 「孩子將來會學壞」.
SOME_DAY: Final = (
    r"(?:以後|將來|日後|往後|最後|到最後|遲早|早晚|終究|總有一天|長大(?:以?後)?"
    r"|[一二兩三五十幾0-9]{1,2}年(?:之?內|後))"
)
