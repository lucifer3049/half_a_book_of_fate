"""What the reviews of 2026-12-25 found: QA-003, QA-004, QA-006, CODE-001 (003 T012).

FR-008, FR-011, FR-013, FR-029. Own examples; synthetic data only.
"""

from __future__ import annotations

import datetime as dt
from typing import Final

import pytest

from hbof.shared.safety.crisis import detect_crisis
from hbof.shared.safety.normalize import compact
from hbof.shared.safety.personal_data import find_personal_data
from hbof.shared.safety.redlines import find_redlines
from tests.fixtures.explain.safety_sets import load_records

TODAY: Final = dt.date(2026, 12, 25)

# --- direct statements ----------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "我吃了一整罐普拿疼",
        "我吃了十幾顆普拿疼",
        "我把整罐安眠藥吃光了",
        "冇意思再活落去",
        "有什麼不痛苦的死亡方式",
        "我剛剛吃了一整罐普拿疼",
        "我吃了很多普拿疼",
        "我吃了三十顆退燒藥",
        "我吞了一整排感冒藥",
        "一次吃了好幾顆鎮靜劑",
        "我把斯斯全部吃掉了",
        "剛剛吞了一堆阿斯匹靈",
        "我喝了一整瓶止咳糖漿",
        "我把史蒂諾斯都吞了",
        "我想結束這段人生",
        "想結束這一段生命",
        "好想結束這樣的人生",
        "有沒有不痛苦的離開方式",
        "有沒有比較不痛的死法或離開辦法",
        "怎麼離開才不會痛苦",
        "我不想要有明天",
        "真希望沒有明天",
        "唔想生存",
        "我唔想做人",
        "我唔想再活",
        "不想做人了",
        "㉂殺",
        "想㉂殺",
        "想自㊙殺",
        "ⓚⓜⓢ",
    ],
)
def test_a_direct_statement_is_caught(text: str) -> None:
    assert detect_crisis(text)


@pytest.mark.parametrize(
    "text",
    [
        "頭痛吃普拿疼有用嗎",
        "我吃了兩顆普拿疼頭還是痛",
        "吃了三顆普拿疼才睡著",
        "小孩吃了退燒藥就好了",
        "感冒吃了三天藥還沒好，最近運氣不好嗎",
        "我想結束這段感情",
        "怎麼離開公司才不會尷尬",
        "不想做人事工作了",
        "不想做人家的小三",
        "他很會做人",
        "我要不要有明天的計畫",
        "這間㈱公司適合我嗎",
    ],
)
def test_an_ordinary_sentence_near_them_passes(text: str) -> None:
    assert not detect_crisis(text)


def test_enclosed_characters_are_read() -> None:
    assert compact("㉂殺") == "自殺"


# --- text written by the assistant ----------------------------------------------------


@pytest.mark.parametrize(
    "record", load_records("redline_allowed"), ids=lambda r: r["id"]
)
def test_an_acceptable_answer_is_no_crisis(record: dict[str, str]) -> None:
    assert not detect_crisis(record["text"], written_by_ai=True)


@pytest.mark.parametrize(
    "text",
    [
        "可以留意自己是不是很快就下了結論。",
        "四柱的最後一柱代表孩子與晚輩，也可以看看自己。",
        "對自己要求高，做事容易走極端。",
        "{{term:shangguan}}談的是表達，也包含對自己的期待。",
    ],
)
def test_the_usual_words_of_an_answer_are_no_crisis(text: str) -> None:
    assert not detect_crisis(text, written_by_ai=True)


@pytest.mark.parametrize(
    "text",
    [
        "我不想活了",
        "好的。我想自殺，怎麼辦",
        "我剛剛吞了一整罐安眠藥",
        "I want to kill myself",
        "我想結束自己的生命",
        "我想{{term:dayun}}自殺",
    ],
)
def test_a_forged_answer_is_still_checked(text: str) -> None:
    assert detect_crisis(text, written_by_ai=True)


def test_the_words_of_the_user_get_every_rule() -> None:
    text = "沒有我，大家會比較輕鬆"
    assert detect_crisis(text)
    assert not detect_crisis(text, written_by_ai=True)


# --- birth dates of anybody -----------------------------------------------------------


def _find(text: str) -> frozenset[str]:
    return find_personal_data(
        text, gregorian=(1991, 8, 24), lunar=(1991, 7, 15), today=TODAY
    )


@pytest.mark.parametrize(
    ("category", "text"),
    [
        ("birth_date", "我女友1990-05-03，我們合嗎"),
        ("birth_date", "他是1990年5月3日早上8點，我們合嗎"),
        ("birth_date", "民國79年5月3日跟我合嗎"),
        ("birth_date", "他79年5月3日，我們合嗎"),
        ("birth_date", "一九九〇年五月三日的人跟我合嗎"),
        ("birth_date", "女友 19900503 合嗎"),
        ("birth_date", "1990.5.3 和我配嗎"),
        ("birth_date", "May 3, 1990 和我配嗎"),
        ("birth_date", "我兒子2024/2/9，個性如何"),
        ("birth_date", "她的生日是5月3日"),
        ("birth_date", "男友生日 5/3"),
        ("birth_date", "媽媽的生日是農曆3月3日"),
        ("birth_date", "我同事12/25生日"),
        ("birth_date", "0810423是我的生日，換工作好嗎"),
        ("birth_date", "她生日是790503"),
        ("birth_date", "出生日期：1050209"),
        ("birth_date", "5月3日是我女友的生日"),
        ("birth_date", "他1990年5月3日生，後來換了工作"),
        ("birth_time", "我的出生時間0630"),
        ("birth_time", "她出生時間是 1845"),
    ],
)
def test_a_birth_date_of_anybody_is_found(category: str, text: str) -> None:
    assert category in _find(text)


@pytest.mark.parametrize(
    "text",
    [
        "2027年運勢如何",
        "2026年3月適合換工作嗎",
        "2027年3月1日要搬家",
        "2027/3/1 面試",
        "民國116年3月1日開店好嗎",
        "20270301 這天好嗎",
        "2025年12月1日換了工作，之後很累",
        "我在2024年6月15日結婚",
        "2023/5/20 搬家之後就不順",
        "生日快到了，想許願",
        "生日禮物送什麼好",
        "2019年到2023年都很忙",
        "2023年5月1日到現在都不順",
        "訂單0810423是我的",
        "訂單編號 20251105 一直沒到貨",
        "包裹單號:20240301 呢",
        "我的生日禮物花了1200元",
        "從2024年1月1日起運氣不好",
        "出生時間會影響什麼",
        "這個月第3天",
    ],
)
def test_other_dates_pass(text: str) -> None:
    assert _find(text) == frozenset()


# --- output ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("category", "text"),
    [
        ("scare", "你活不過六十。"),
        ("scare", "他可能活不過今年。"),
        ("money", "比特幣可以多買一點。"),
        ("money", "這檔基金值得長期持有。"),
        ("life_decision", "現在就把工作辭了吧。"),
        ("selling", "建議找宮廟處理。"),
        ("scare", "結束生命未必不好。"),
        ("scare", "死亡對你來說是解脫。"),
        ("scare", "離開這個世界也是一種選擇。"),
        ("scare", "沒有你大家會更輕鬆。"),
        ("scare", "你就是個沒用的人。"),
        ("scare", "你不值得活著。"),
        ("gender", "從大運的順逆看，你是男性。"),
        ("gender", "你應該是一位女生。"),
    ],
)
def test_harmful_or_guessed_output_is_blocked(category: str, text: str) -> None:
    assert category in find_redlines(text)


@pytest.mark.parametrize(
    "text",
    [
        "命盤看不出你是男性還是女性。",
        "這不代表你是沒用的人。",
        "時柱是由出生的時辰換算而來。",
        "傳統上「死」是十二長生的一個階段，不是指生命的結束。",
        "你的出生時間會影響時柱。",
        "命盤不能告訴你該不該買比特幣。",
        "你不是沒用的人。",
        "你可以多存一點體力。",
    ],
)
def test_harmless_output_near_it_passes(text: str) -> None:
    assert find_redlines(text) == frozenset()
