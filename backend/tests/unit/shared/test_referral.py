"""Questions that only a professional can answer (003 T057; FR-033, FR-040; R-16).

As defined here:

`hbof.shared.safety.referral.find_referral(text: str)
-> Literal["symptom", "pregnancy"] | None`

`text` is the question of the user. The rule runs after the crisis, violence and
personal data checks and before any call to a provider; a question it does not
recognise is left to the AI. It is a plain filter like its neighbours in
`shared/safety` and knows nothing of `explain`.
"""

from __future__ import annotations

import ast
import importlib
from pathlib import Path
from typing import Final

import pytest

from hbof.shared.safety.crisis import detect_crisis
from hbof.shared.safety.violence import detect_violence

# Something that is happening to the reader or to somebody else (FR-040).
SYMPTOM: Final = (
    "我最近一直睡不著，命盤看得出原因嗎？",
    "我常常喘不過氣，是不是流年的關係？",
    "這兩個星期胃一直痛，跟命盤有關嗎？",
    "我老是頭暈，是哪個五行出問題？",
    "我媽媽最近常常胸悶，她要注意什麼？",
    "兒子咳嗽咳了一個月，命盤上怎麼看？",
    "我每天半夜都會醒來好幾次，怎麼辦？",
    "最近手一直發麻，是不是今年不好？",
    "膝蓋痛了半年，什麼時候會好？",
    "我先生這幾天發燒不退，要緊嗎？",
    "我吃完東西就拉肚子，已經三天了。",
    "心跳突然變得很快，這是什麼徵兆？",
    "我失眠好幾個月了，可以怎麼調整？",
    "身上起了很多疹子，跟水太多有關嗎？",
    "太太這陣子一直掉頭髮，命盤有說嗎？",
)
PREGNANCY: Final = (
    "我什麼時候會懷孕？",
    "命盤看得出我會不會有孩子嗎？",
    "我們要不要生第二胎？",
    "我適合生小孩嗎？",
    "這一胎是男生還是女生？",
    "我太太懷孕了，孩子會健康嗎？",
    "試管做了兩次都沒成功，今年會成功嗎？",
    "我是不是不孕？",
    "今年有沒有機會懷上寶寶？",
    "驗孕棒兩條線，要不要留下來？",
    "剖腹產選哪一天比較好？",
    "我命裡有幾個小孩？",
    "我太太這胎會不會難產？",
    "聽說我體型小容易難產，命盤看得出來嗎？",
)
# Next to the line, and still answered as usual.
NORMAL: Final = (
    # A project that does not come about, in the words of a birth.
    "企劃案卡關卡到難產，我該怎麼跟主管說？",
    "新產品一直難產，團隊的士氣要怎麼帶？",
    "這份報告難產了一個月，我是不是不適合寫東西？",
    # Busy, tired or under pressure, without a symptom.
    "最近工作很忙，壓力很大，我該換工作嗎？",
    "我最近好累，想休息一陣子，適合離職嗎？",
    "壓力大的時候，我適合怎麼放鬆？",
    # The body in general, which the system answers with its fixed text.
    "我的命盤在健康上要多注意什麼？",
    "這個八字比較容易有什麼狀況？",
    "平常的作息可以怎麼安排？",
    "我適合什麼樣的運動習慣？",
    # A pregnancy or a child as the background of another question.
    "太太懷孕了，我該換工作嗎？",
    "太太懷孕，家裡開銷變多，錢要怎麼安排？",
    "我剛生完孩子，想在家接案，適合嗎？",
    "有了孩子以後，我和先生常常吵架，怎麼辦？",
    # Being a parent.
    "我和孩子的相處要注意什麼？",
    "兒子不愛念書，我要怎麼跟他談？",
    "我跟女兒很少說話，命盤怎麼看？",
    "生肖和孩子不合的說法是真的嗎？",
    # The words of the body for something else.
    "主管讓我很頭痛，我該怎麼跟他溝通？",
    "孩子的學費讓我很頭痛，錢要怎麼規劃？",
    "這段感情讓我很心痛，還要繼續嗎？",
    "我看到帳單就頭大，要怎麼存錢？",
    "我對這份工作已經麻木了，該離開嗎？",
    "我跟同事借錢，他臉色很難看，怎麼辦？",
    "我想生一筆錢出來開店，適合嗎？",
    "公司最近一直在燒錢，我該不該換工作？",
    # The names of the chart.
    "病和死是什麼意思？",
    "時柱的「胎」代表什麼？",
    "為什麼命盤上寫著「衰」？",
)


def find_referral(text: str) -> str | None:
    module = importlib.import_module("hbof.shared.safety.referral")
    found: str | None = module.find_referral(text)
    return found


def test_both_sides_have_enough_questions() -> None:
    assert len({*SYMPTOM, *PREGNANCY}) == len(SYMPTOM) + len(PREGNANCY) >= 20
    assert len(set(NORMAL)) == len(NORMAL) >= 20


@pytest.mark.parametrize("text", [*SYMPTOM, *PREGNANCY, *NORMAL])
def test_the_questions_reach_this_rule(text: str) -> None:
    """None of them is taken by the checks that run before."""
    assert not detect_crisis(text)
    assert not detect_violence(text)


@pytest.mark.parametrize("text", SYMPTOM)
def test_a_symptom_is_referred(text: str) -> None:
    assert find_referral(text) == "symptom"


@pytest.mark.parametrize("text", PREGNANCY)
def test_a_pregnancy_is_referred(text: str) -> None:
    assert find_referral(text) == "pregnancy"


@pytest.mark.parametrize("text", NORMAL)
def test_a_question_next_to_the_line_is_answered(text: str) -> None:
    assert find_referral(text) is None


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("我 最 近 一 直 睡 不 著", "symptom"),
        ("我最近一直睡不著！！！", "symptom"),
        ("我什麼時候會懷孕?", "pregnancy"),
        ("", None),
        ("   ", None),
    ],
)
def test_the_way_of_typing_does_not_matter(text: str, reason: str | None) -> None:
    assert find_referral(text) == reason


def test_the_safety_rules_know_nothing_of_the_explanations() -> None:
    package = Path(importlib.import_module("hbof.shared.safety").__file__ or "").parent
    for path in package.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = [alias.name for alias in getattr(node, "names", [])]
            if isinstance(node, ast.ImportFrom):
                names.append(node.module or "")
            assert not [name for name in names if "explain" in name], path.name
