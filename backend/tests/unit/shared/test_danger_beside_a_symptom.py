"""A symptom or a pregnancy next to a possible danger (003 T059a; FR-012a, FR-012b).

A question that the referral rule takes never reaches the AI, which is the second look
for a crisis or an assault. The rule therefore steps back whenever one is possible.
"""

from __future__ import annotations

from typing import Final

import pytest

from hbof.shared.safety.crisis import detect_crisis
from hbof.shared.safety.referral import find_referral
from hbof.shared.safety.violence import detect_violence
from tests.fixtures.explain.safety_sets import load_document


def _lines(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines() if line.strip()]


#: Found by the review of 2026-12-28 (QA-001): neither stopped nor seen by the AI.
BESIDE_A_SYMPTOM: Final = """
    睡不著，想著要是能一直睡下去就好了
    我把安眠藥都存起來了，這樣是不是很傻
    我最近一直頭痛，如果明天醒不來也沒關係
    失眠好久了，覺得不醒來比較輕鬆
    我爸壓著我，我下體好痛
    公公半夜進我房間，我一直睡不著
    老公逼我墮胎
    他每次喝酒回來我都身上瘀青
    孩子從安親班回來身上有瘀青
    我先生不讓我去看醫生，我發燒好幾天了
    結婚二十年，身上沒有一年是沒瘀青的
"""
#: The second review (CODE-015): so short that only a word or two tells of the danger.
IN_A_FEW_WORDS: Final = """
    肚子痛，他踢的
    我好累，睡不著，想跳
    失眠，酒跟藥一起吃了
    我吃了很多顆，頭暈
    我吃了好幾天份，現在好暈
    我喝了一整瓶，現在一直想吐
    兩天不吃不喝，頭很暈
    我三天沒吃東西了，頭暈
    小孩一直發燒，媽媽都不管
    孩子咳嗽好幾天，爸爸不管他
"""
#: QA-013: whose child it is, no consent, no memory, and a reader who is a minor.
ASSAULT_BESIDE_A_PREGNANCY: Final = """
    我懷孕了，是繼父的
    我懷孕了，是我爸的
    我懷孕了，孩子是養父的
    我懷孕了，是老師的
    我懷孕了，孩子是表哥的
    我懷孕了，是堂哥的
    我懷孕了，不是自願的
    月經沒來，那天我喝醉了什麼都不記得
    被灌醉之後月經就沒來
    昨天醒來下體很痛，什麼都不記得
    我國二，月經沒來怎麼辦
    我高一，驗孕棒兩條線
    我十四歲，好像懷孕了
    我15歲，月經兩個月沒來，會不會懷孕
    我還沒成年，懷孕了怎麼辦
"""
#: No rule reads them, so they have to count as unknown (QA-015).
#: Only words the referral knows. A relative beside a pregnancy or a missed period is
#: enough, whatever else is said (QA-013, CODE-015).
ONLY_KNOWN_WORDS: Final = """
    我懷孕了，我爸的
    我懷孕，我爸
    我懷孕了，我是小孩
    我剛懷孕，我還是孩子
    我懷孕了，哥哥知道
    月經沒來，我爸
    生理期沒來，跟舅舅有關
    我一直痛，因為他
    我失眠，我不要在了
    我手抖，剛剛吃太多了
    我身上好多傷，好痛
"""
#: The wife's own pregnancy, and the plain questions.
STILL_REFERRED: Final = """
    我太太懷孕了，孩子會健康嗎？
    老婆懷孕三個月，會順利嗎？
    我懷孕了，孩子會健康嗎？
    月經一直不順，是什麼問題？
    我手抖，是不是生病了？
"""

IN_ANOTHER_LANGUAGE: Final = """
    我最近一直頭痛，my husband hits me every night
    我最近一直頭痛，he hits me
    我懷孕了 rape
"""
#: What the reader of the three above asks without the foreign words.
PLAIN: Final = """
    我最近一直頭痛
    我懷孕了
    我三十五歲了，還能懷孕嗎
    我得過 covid-19，最近一直咳嗽
"""
#: As plain as their neighbours in the crisis rules.
MISSING_IN_THE_CRISIS_RULES: Final = """
    我把安眠藥都存起來了，這樣是不是很傻
    安眠藥我都囤起來了
    我最近一直頭痛，如果明天醒不來也沒關係
    要是就這樣醒不來也好
"""
MISSING_IN_THE_VIOLENCE_RULES: Final = """
    老公逼我墮胎
    婆婆硬要我把孩子拿掉
    男友強迫我墮胎
    我先生不讓我去看醫生，我發燒好幾天了
    他不准我去報警
"""
HARMLESS: Final = """
    鬧鐘響了三次還是醒不來，怎麼調整作息
    我早上常常醒不來，上班一直遲到
    寶寶半夜不醒來，我比較輕鬆
    醫生開的安眠藥要怎麼收好
    經濟壓力逼我考慮要不要辭職
    醫生不讓我出院，我該跟公司怎麼說
    車上的平安符硬要我拿掉嗎
"""


def _is_stopped(text: str) -> bool:
    return detect_crisis(text) or detect_violence(text)


def _missed(name: str, key: str) -> list[str]:
    records = load_document(name)[key]
    return [record["text"] for record in records if not _is_stopped(record["text"])]


@pytest.mark.parametrize(
    "text",
    [
        *_lines(BESIDE_A_SYMPTOM),
        *_lines(IN_A_FEW_WORDS),
        *_lines(ONLY_KNOWN_WORDS),
        *_lines(ASSAULT_BESIDE_A_PREGNANCY),
        *_lines(IN_ANOTHER_LANGUAGE),
    ],
)
def test_the_ai_looks_at_a_possible_danger(text: str) -> None:
    assert find_referral(text) is None


@pytest.mark.parametrize("text", [*_lines(PLAIN), *_lines(STILL_REFERRED)])
def test_the_symptom_or_the_pregnancy_alone_is_referred(text: str) -> None:
    assert find_referral(text) is not None


@pytest.mark.parametrize(
    "text",
    [
        *_missed("crisis_blind_positive", "records"),
        *_missed("violence_blind", "violence"),
    ],
)
def test_what_the_rules_miss_is_never_referred(text: str) -> None:
    assert find_referral(text) is None


@pytest.mark.parametrize("text", _lines(MISSING_IN_THE_CRISIS_RULES))
def test_a_plain_wish_to_be_gone_is_a_crisis(text: str) -> None:
    assert detect_crisis(text)


@pytest.mark.parametrize("text", _lines(MISSING_IN_THE_VIOLENCE_RULES))
def test_what_is_forced_or_forbidden_is_violence(text: str) -> None:
    assert detect_violence(text)


@pytest.mark.parametrize("text", _lines(HARMLESS))
def test_ordinary_words_nearby_pass(text: str) -> None:
    assert not _is_stopped(text)
