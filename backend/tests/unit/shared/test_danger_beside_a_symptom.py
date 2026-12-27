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


@pytest.mark.parametrize("text", _lines(BESIDE_A_SYMPTOM))
def test_the_ai_looks_at_a_possible_danger(text: str) -> None:
    assert find_referral(text) is None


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
