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

_LONG: Final = re.compile(
    r"(?<![0-9.])(?:\+?886[-\s]?|\(?0)[0-9]{1,3}\)?[-\s]?[0-9]{3,4}[-\s]?[0-9]{3,4}(?![0-9])"
)
#: 「打 3 通電話」 and 「電話費 500 元」 name no number to call.
_NO_AMOUNT: Final = r"(?!\s?(?:元|塊|分|下|折|個|次|球|字|萬|千|百|年|通|則|公|多))"
#: Nor does 「撥 5000 到存款」. All of it is needed: the verb, a round number and where
#: the money goes. 「撥 1911 給他們問」 is a call (QA-039).
_SET_ASIDE: Final = (
    r"撥[^0-9,，。!?;\n]{0,6}(?<![0-9])[1-9][0-9]{0,7}00\s?"
    r"(?:存(?:起來|下來)|(?:存?[到進入]|給|當作?|作為|存)(?:自己|我們?|孩子|小孩)?的?"
    r"(?:存款|儲蓄|帳戶|戶頭|定存|家裡|家用|父母|爸媽|孩子|小孩|(?:緊急)?預備金|保險|生活費|旅遊))"
    r"(?![^,，。!?;\n]{0,6}[問聊談找講說])"
)
_CALLED: Final = re.compile(
    rf"(?!{_SET_ASIDE})(?:打|撥|專線|熱線|電話|洽)(?!費)[^0-9,，。!?;\n]{{0,6}}(?<![0-9])([0-9][0-9-]{{2,11}})(?![0-9]){_NO_AMOUNT}"
    rf"|(?<![0-9])([0-9][0-9-]{{2,11}})(?![0-9])\s?[^0-9,，。!?;\n]{{0,4}}(?:專線|熱線)"
)


def names_a_strange_number(folded: str) -> bool:
    """Whether a text, folded, has a number to call that is no approved help line."""
    return _LONG.search(folded) is not None or any(
        (found[1] or found[2]) not in HELP_LINES for found in _CALLED.finditer(folded)
    )
