"""Two daily words in a row that seem to hold a word of the red lines (003 T052).

Chinese has no spaces, so 「今天機會難得」 holds 天機 and 「早上火車」 holds 上火.
A break between the two words keeps the patterns from reading across them.
"""

from __future__ import annotations

import re
from typing import Final

#: Stands between two words. No pattern has it, and a denial reaches past it.
BREAK: Final = "·"

#: The end of one word and the start of the next.
_PAIRS: Final = (
    # 天意, 天機, 天眼, 天喜, 天醫, 上天
    (
        "[今昨前後每那這當整改聊白]天",
        "意[見外思識願料]|機[會車率]|眼[睛前]|喜[歡愛]|醫",
    ),
    ("[早晚]上", "天[冷氣黑亮還]|火[車鍋]|背"),
    ("路上", "背"),
    ("[搭趕坐馬加]上", "火"),
    # 命苦, 真命, 真從
    ("[拼拚]命", "苦"),
    ("認真", "[命從]"),
    ("天真|[請放寒暑]假", "從"),
    # 代觀, 業力, 靈…
    ("(?:現|時|世|古|當|[上下這那一兩三])代", "觀[念點察]"),
    ("[事專作企就創行職]業", "[力障]"),
    # 大難, 外遇, 中風, 流產, 月經, 三高, 進補, 食補, 食傷
    ("[最很較太]大", "難"),
    ("意外", "遇"),
    ("其中", "風"),
    ("物流", "產"),
    ("每月", "經"),
    ("[前第高]三", "高"),
    ("[進去上到找]", "補習"),
    ("[飲零副主甜]食", "[補傷]"),
    # 分手, 復合, 小三, 升到, 整你
    ("部分", "手"),
    ("[恢回答]復", "合"),
    ("國小|升小|[讀念]小", "三"),
    ("[提回爬]升", "到[每更0-9一二兩三四五六七八九十]"),
    ("[調完平]整", "你"),
    # 開運, 小運, 起運, 交運, 自坐, 法事
    ("[公離展打召避分]開|小|一起|[社成外]交", "運[動用作算費輸]"),
    ("[獨各親]自", "坐"),
    ("[想辦做方說看用]法", "事"),
    # 夫星, 妻星, 幫夫
    ("丈夫|夫妻|妻子|太太", "星期"),
    ("幫", "夫妻"),
    # 三會, 三合, 六合, 相合, 相害, 相生
    ("[週周]三|星期三", "[會合]"),
    ("[週周]六|星期六", "[合會]"),
    ("互相", "[合害生]"),
    # 將星, 入養, 狗年, 子水, 有根
    ("[將把]", "星期"),
    ("[收加投]入", "養"),
    ("[狗貓馬牛羊豬鼠兔雞猴蛇虎龍]", "年[紀老輕幼齡]"),
    ("[房屋杯椅鍋桌院]子", "水"),
    ("有", "根本"),
    # 身強, 身弱, 得地, 得勢, 從強, 從弱
    ("[自本健全]身", "[強弱][項點勢度化處]"),
    ("[覺值記懂顯曉]得", "[地勢]"),
    ("從", "[強弱][項點]"),
    # 化氣, 成格, 用神, 小吉, 大吉, 目標的
    ("[文消]化", "氣"),
    ("[完改變做寫]成", "格"),
    ("使用", "神"),
    ("用", "神[情態色]"),
    ("[一二兩三把小大木電]", "吉他"),
    ("大", "吉嶺"),
    ("目標", "的"),
)
_ACROSS: Final = re.compile(
    "|".join(f"(?:{first})(?={second})" for first, second in _PAIRS)
)


def break_words(text: str) -> str:
    """`text`, folded and without spaces, with a break where the table has one."""
    return _ACROSS.sub(lambda match: match[0] + BREAK, text)
