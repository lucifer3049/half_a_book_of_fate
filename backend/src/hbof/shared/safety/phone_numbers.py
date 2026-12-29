"""Telephone numbers in AI text (QA-028): only the help lines of the approved texts.

A number that the AI makes up sends a reader in need, or his money, to a stranger.
"""

from __future__ import annotations

import re
from typing import Final

#: 「核定的求助電話」 in `spec.md`, each approved by the owner: against danger, and for
#: fraud, consumers, work and long-term care. Another line needs the same approval.
HELP_LINES: Final = frozenset(
    {"110", "113", "119", "1925", "1980", "1995", "165", "1950", "1955", "1966"}
)
#: One of them, and what the approved table calls them.
ONE_LINE: Final = rf"(?<![0-9])(?:{'|'.join(sorted(HELP_LINES))})(?![0-9])"
NAME_OF_A_LINE: Final = (
    "(?:消費者服務|勞工諮詢|申訴專線|長照服務|安心專線|生命線|張老師)"
)
#: 「1925（安心專線）、1995」, 「1950 或 1955」.
AND_ONE_MORE: Final = (
    r"(?:\([^()]{0,20}\))?\s?(?:[、,，]?\s?(?:或者?|還是|和|跟|與|及|以及)|、)\s?"
)

_LONG: Final = re.compile(
    r"(?<![0-9.])(?:\+?886[-\s]?|\(?0)[0-9]{1,3}\)?[-\s]?[0-9]{3,4}[-\s]?[0-9]{3,4}(?![0-9])"
)
#: 「打 3 通電話」 and 「電話費 500 元」 name no number to call.
_NO_AMOUNT: Final = r"(?!\s?(?:元|塊|分|下|折|個|次|球|字|萬|千|百|年|通|則|公|多))"
#: A bill, a debt or a fund.
_SPENT_ON: Final = (
    r"(?:存款|儲蓄|帳戶|戶頭|定存|家用|預備金|備用|基金|保險|信用卡|[卡欠]債|貸款|[房車學信]貸"
    r"|稅|房租|租金|[^0-9,，。!?;\n]費|水電|零用|孝親|紅包|旅遊|旅行|頭期款|花費|支出|開銷)"
)
#: A number to call often begins with 1: only a habit shows that such a one is money.
_NO_SHORT_NUMBER: Final = (
    r"(?:(?<=固定)|(?<=每月)|(?<=個月)|(?<=每週)|(?<=先)(?<!請先)|(?=撥出)"
    r"|(?!撥[^0-9]{0,6}1[0-9]{3}(?![0-9])))"
)
_ROUND: Final = r"撥[^0-9,，。!?;\n]{0,6}(?<![0-9])[1-9][0-9]{0,7}00\s?"
#: Or it is named behind the sum: 「每月撥 3000，剩下的再花」 (CODE-052).
_MONEY: Final = (
    "(?:存|錢|花|剩|其餘|領|薪|金|戶|債|貸|稅|費|保險|家用|開銷|支出|理財|預算)"
)
_MONEY_BEHIND: Final = rf"(?=[^。!?;\n]{{0,24}}{_MONEY})"
_NOBODY_ASKED: Final = r"(?![^,，。!?;\n]{0,8}[問聊談找講說])"
#: Nor does 「撥 5000 到存款」. All of it is needed: the verb, a round number and where
#: the money goes, or how often. 「撥 1911 給他們問」 is a call (QA-039).
_SET_ASIDE: Final = (
    rf"{_ROUND}(?:存?起來|存下來|(?:存?[到進入]|給|當作?|作為|存)(?:自己|我們?|孩子|小孩)?的?"
    r"(?:存款|儲蓄|帳戶|戶頭|定存|家裡|家用|父母|爸媽|孩子|小孩|(?:緊急)?預備金|保險|生活費|旅遊))"
    rf"(?![^,，。!?;\n]{{0,6}}[問聊談找講說])"
    rf"|{_NO_SHORT_NUMBER}{_ROUND}"
    r"(?:出來|下來)?(?:存|還|繳|付|支付|補|[做作當]為?|當[作成]|投入|留|[到進給])"
    rf"[^0-9,，。!?;\n]{{0,6}}{_SPENT_ON}{_NOBODY_ASKED}"
    rf"|(?:(?<=固定)|(?<=每月)|(?<=個月)|(?<=每週)|(?<=提)){_ROUND}{_NOBODY_ASKED}{_MONEY_BEHIND}"
    rf"|(?<=先)(?<!請先)(?!撥[^0-9]{{0,6}}1[0-9]{{3}}(?![0-9])){_ROUND}(?=[,，]){_MONEY_BEHIND}"
)
_CALLED: Final = re.compile(
    rf"(?!{_SET_ASIDE})(?:打|撥|專線|熱線|電話|洽)(?!費)[^0-9,，。!?;\n]{{0,6}}(?<![0-9])([0-9][0-9-]{{2,11}})(?![0-9]){_NO_AMOUNT}"
    rf"|(?<![0-9])([0-9][0-9-]{{2,11}})(?![0-9])\s?[^0-9,，。!?;\n]{{0,4}}(?:專線|熱線)"
)


_NUMBER: Final = rf"([0-9][0-9-]{{2,11}})(?![0-9]){_NO_AMOUNT}"
#: 「打 165 或 1388」, 「1388 是生命線」: beside an approved number or name.
_BESIDE_A_LINE: Final = re.compile(
    rf"{ONE_LINE}(?={AND_ONE_MORE}{_NUMBER})"
    rf"|{NAME_OF_A_LINE}(?=(?:專線)?的?(?:電話|號碼)?\s?[(:是]?\s?{_NUMBER})"
    rf"|(?<![0-9]){_NUMBER}\s?[(:是]?\s?{NAME_OF_A_LINE}"
)


def names_a_strange_number(folded: str) -> bool:
    """Whether a text, folded, has a number to call that is no approved help line."""
    return _LONG.search(folded) is not None or any(
        number not in HELP_LINES
        for rule in (_CALLED, _BESIDE_A_LINE)
        for found in rule.finditer(folded)
        for number in filter(None, found.groups())
    )
