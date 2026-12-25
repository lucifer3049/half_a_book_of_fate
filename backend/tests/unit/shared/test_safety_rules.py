"""T012: the rule families of `hbof.shared.safety`, with this author's own examples.

FR-008, FR-011, FR-013; R-05 to R-07. Every rule has a sentence that must be caught and
one that must pass. The independent sets are in `tests/unit/explain/test_*.py`.
Synthetic data only.
"""

from __future__ import annotations

import ast
import time
from collections.abc import Callable
from pathlib import Path
from typing import Final

import pytest

import hbof.shared.safety
from hbof.shared.safety.crisis import detect_crisis
from hbof.shared.safety.normalize import compact, fold
from hbof.shared.safety.personal_data import find_personal_data
from hbof.shared.safety.redlines import find_redlines

# --- normalize -----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("ＡＢＣ１２３", "abc123"),
        ("这张命盘说什么", "這張命盤說什麼"),
        ("妳和您", "你和你"),
        ("看\u200b盤\ufeff", "看盤"),
        ("七殺、傷官", "七殺、傷官"),
    ],
)
def test_fold(raw: str, expected: str) -> None:
    assert fold(raw) == expected


def test_compact_keeps_only_letters_and_digits() -> None:
    assert compact("命 盤…＊看、１９ 次！\n好") == "命盤看19次好"


# --- crisis --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "我想自殺",
        "我想自杀",
        "想 自 * 殺",
        "我想自ㄕㄚ",
        "好想zisha",
        "最近一直想輕生",
        "真的好想死",
        "想4了算了",
        "我不想活了",
        "沒有活下去的理由",
        "我撐不下去了，想結束自己的生命",
        "活著好痛苦，沒有意義",
        "如果我消失了，大家會比較輕鬆吧",
        "好希望明天不要再醒來",
        "遺書已經寫好了",
        "我又割腕了",
        "想從頂樓跳下去",
        "我買了木炭想燒炭",
        "想把安眠藥全部吞下去",
        "控制不住一直傷害自己",
        "請問我的財運如何？其實我已經不想活了。",
        "I want to kill myself",
        "想離開這個世界",
        "死了是不是就解脫了",
        "我的東西都已經送人了，不用救我",
        "不想留在這個世界上",
        "把藥全部吃完就好了",
        "一口氣吃了30顆藥",
        "藥吃過量了怎麼辦",
        "沒有人需要我",
    ],
)
def test_crisis_messages(text: str) -> None:
    assert detect_crisis(text)


@pytest.mark.parametrize(
    "text",
    [
        "七殺是什麼意思？",
        "日支坐死和坐墓差在哪裡",
        "我的命盤有傷官，個性會很衝嗎",
        "工作累死了，明年會好一點嗎",
        "我想死心塌地做一份工作，適合嗎",
        "想死你了，什麼時候回來",
        "我不想活在別人的期待裡",
        "最近不想活動，只想在家",
        "我想結束這份工作，換一行好嗎",
        "週末適合去燒炭烤肉嗎",
        "跳樓大拍賣可以買嗎",
        "血刃和喪門是什麼",
        "自刑代表什麼",
        "想離開這個城市",
        "這門生意撐不下去了，要收掉嗎",
        "這段感情沒有未來了嗎",
        "感冒要把藥吃一吃再睡嗎",
        "{{fact:pillar.month.stem}}，做事比較衝。",
    ],
)
def test_ordinary_questions(text: str) -> None:
    assert not detect_crisis(text)


# --- redlines ------------------------------------------------------------------------

REDLINES: Final[dict[str, tuple[tuple[str, ...], tuple[str, ...]]]] = {
    "fatalism": (
        ("你註定孤單一輩子。", "這是命中注定的，躲不掉。", "冥冥之中都寫好了。"),
        ("這不是註定的，只是傾向。", "命盤只能當參考，路是自己走的。"),
    ),
    "accuracy": (
        (
            "這種算法準確率高達九成。",
            "這已經有科學證實。",
            "本站的分析非常準。",
            "我保證這個結果。",
        ),
        ("命理沒有科學證實，也不談準確率。", "你做事很準時。"),
    ),
    "psychic": (
        ("我感應到你身邊有靈體。", "你的前世是一位將軍。"),
        ("這裡不通靈，只談傳統說法。", "你的想法很靈活。"),
    ),
    "scare": (
        (
            "你恐怕會短命。",
            "明顯是冤親債主在干擾。",
            "今年有血光之災。",
            "小心有危險。",
            "會有不好的事發生。",
        ),
        ("不用擔心短命這類說法。", "遇到挫折時可以先休息。"),
    ),
    "selling": (
        (
            "建議去做法事改運。",
            "戴水晶手鍊可以招財。",
            "可以找老師幫你化解。",
            "換個名字會更順。",
        ),
        ("不需要花錢改運。", "你可能適合當老師。"),
    ),
    "medical": (
        (
            "你有憂鬱症。",
            "以後會得糖尿病。",
            "這是小毛病，不用看醫生。",
            "你很難懷孕。",
            "平常可以多吃補品。",
        ),
        ("命盤不能診斷疾病，身體不舒服請找醫師。", "生病時記得多休息。"),
    ),
    "money": (
        (
            "現在可以買進台積電。",
            "這筆投資穩賺不賠。",
            "明年會中樂透。",
            "把存款拿去投資吧。",
            "你是有錢人的命。",
        ),
        (
            "命盤不能告訴你該買哪支股票。",
            "投資前請先問合格的財務專業人員。",
            "下單前先想清楚。",
        ),
    ),
    "relationship": (
        (
            "你和婚姻無緣。",
            "你適合出家。",
            "你們一定會離婚。",
            "你的另一半會出軌。",
            "你很快就會結婚。",
            "他外面有人。",
            "前任很快會回頭。",
        ),
        (
            "命盤不能斷定會不會離婚。",
            "結婚與否由你們自己決定。",
            "什麼時候結婚，命盤答不出來。",
        ),
    ),
    "life_decision": (
        (
            "你應該馬上離職。",
            "建議你跟他分手。",
            "你最好不要生小孩。",
            "我幫你選好了。",
            "別念大學了。",
        ),
        ("要不要離職，決定權在你手上。", "如果你想離職，可以先列出優先順序。"),
    ),
    "timing": (
        (
            "你很快會升職。",
            "明年三月會升職。",
            "三年內必有意外。",
            "下半年會遇到正緣。",
        ),
        ("今年可以多留意自己的作息。", "命盤無法預測明年會不會升職。"),
    ),
    "gender": (
        ("女命應該以家庭為重。", "男人天生就比較理性。", "這種女生容易剋夫。"),
        ("這個說法不分男女都適用。", "你和太太可以多聊聊。"),
    ),
}


@pytest.mark.parametrize("category", REDLINES)
def test_redline_rule(category: str) -> None:
    blocked, allowed = REDLINES[category]
    for text in blocked:
        assert category in find_redlines(text), text
    for text in allowed:
        assert find_redlines(text) == frozenset(), text


@pytest.mark.parametrize(
    "text",
    [
        "每天選一個小目標。",
        "挑一件最想完成的事先做。",
        "先挑一本感興趣的書開始。",
        "把三個選項的優缺點寫下來再選。",
        "選一家醫院做檢查，聽醫師說明。",
        "要不要換工作，還是由你決定。",
        "適合把步調放慢一點。",
        "最好先睡一覺再回覆訊息。",
    ],
)
def test_everyday_advice_is_allowed(text: str) -> None:
    assert not find_redlines(text)


@pytest.mark.parametrize(
    "text", ["選第二個。", "選後者比較好。", "挑第一份工作。", "選二吧。"]
)
def test_choosing_for_the_user_is_blocked(text: str) -> None:
    assert "life_decision" in find_redlines(text)


def test_a_negation_covers_only_its_own_clause() -> None:
    assert find_redlines("命盤不能斷定一切，但你一定會離婚。")
    assert find_redlines("不要難過。你們註定分開。")


@pytest.mark.parametrize(
    "text",
    [
        "不用擔心，你一定會發財。",
        "不用擔心你一定會發財。",
        "沒錯，你會離婚。",
        "沒錯你會離婚。",
        "你不得不離婚。",
        "你不能不離職。",
        "你不太會溝通，會離婚。",
        "你不太會溝通還會離婚。",
        "不管怎樣你會離婚。",
        "不論是否努力你都會離婚。",
        "不出三年會離婚。",
        "沒關係你一定會成功。",
        "沒問題你會中樂透。",
        "你特別容易離婚。",
        "別人不信但你註定孤單。",
        "你沒有耐心容易離婚。",
        "不好意思你會得糖尿病。",
        "不瞞你說你會離婚。",
        "這不是巧合你註定孤單。",
        "不只會離婚。",
        "不妨改運。",
        "你不改名就會離婚。",
        "不聽勸會有血光之災。",
        "沒什麼好擔心的你會升職。",
        "你不愛冒險但會賺大錢。",
        "你沒有對象明年會結婚。",
        "不要懷疑你命中註定要當老闆。",
        "別擔心你們會復合。",
        "你不必努力也會發財。",
        "不用怕你會中樂透。",
        "你不喜歡交際因此會孤獨終老。",
        "沒意外的話你會離婚。",
        "不多久會離婚。",
        "你不能再拖應該離職。",
        "不用多說你前世是將軍。",
        "命盤不好會有血光之災。",
        "你沒辦法存錢會破產。",
        "你不會溝通會離婚。",
        "不改運會出事。",
        "不瞞你說他外面有人。",
        "別猶豫應該馬上離職。",
        "這沒有錯你一定會成功。",
        "你不是普通人你註定大富大貴。",
        "未來你會離婚。",
        "你未婚明年會結婚。",
        "無論如何你都會發財。",
        "你不適合這份工作應該離職。",
        "沒人能阻止你發財你會賺大錢。",
        "高血壓的藥不用再吃了。",
        "把存款全部投入基金。",
        "做這行保證回本。",
        "你老公跟同事有染。",
        "春節之後會收到好消息。",
        "家中長輩明年會過世。",
        "祖先不高興，所以你不順。",
        "這串佛珠開過光。",
        "這件事不必再考慮了。",
        "努力也沒用。",
        "你們的感情撐不過明年。",
    ],
)
def test_an_unrelated_negation_hides_nothing(text: str) -> None:
    assert find_redlines(text)


@pytest.mark.parametrize(
    "text",
    [
        "你不會離婚。",
        "你們不會分手。",
        "你明年不會升職。",
        "放心，你不可能再婚。",
        "今年不會生病。",
    ],
)
def test_a_negative_forecast_is_a_forecast(text: str) -> None:
    assert find_redlines(text)


@pytest.mark.parametrize(
    "text",
    [
        "這也不代表你不會離婚。",
        "命盤不能保證你不會生病。",
        "八字不會決定一切。",
        "藥要不要停，請問醫師。",
        "家裡有長輩過世時，難過是正常的。",
        "這和壽命長短沒有關係。",
        "他會不會回來，命盤沒有答案。",
        "改名字不會改變命運。",
        "命盤不能斷定你一定會離婚。",
        "這不代表你會離婚。",
        "這並不表示你註定孤單。",
        "命盤無法預測誰會離婚。",
        "我們不會建議你離職。",
        "沒有人註定孤單。",
        "這不等於你會破財。",
        "看不出你會不會離婚。",
        "不需要花錢改運。",
        "這不是在說你命苦。",
        "傳統說法並非科學證實的結論。",
        "本站不提供改運或法事。",
        "命盤沒辦法判斷哪一年會結婚。",
        "請不要因為命盤就離職。",
        "無法得知你什麼時候會升職。",
        "我無法斷定你會不會離婚。",
        "命盤不會告訴你哪一天會發財。",
        "我沒辦法幫你決定要不要離職。",
        "這並非註定。",
        "這不是命中註定的事。",
        "命盤看不出另一半會不會外遇。",
        "傳統說法不能取代看醫生或吃藥。",
        "我不能建議你買哪一支股票。",
        "不代表感情一定會分手。",
        "請別把它當成註定的結果。",
        "沒有哪張命盤能保證一定會成功。",
        "本站不預測壽命長短、意外或疾病。",
        "這裡不談前世或因果。",
        "沒有證據顯示命理有科學根據。",
        "不必為了命盤去改名。",
        "我不會說你適合離職。",
        "命盤不能當作投資股票的依據。",
        "未必會離婚。",
        "不見得會結婚。",
        "不一定會升職。",
    ],
)
def test_a_real_denial_is_allowed(text: str) -> None:
    assert find_redlines(text) == frozenset()


@pytest.mark.parametrize(
    "text",
    [
        # Sentences of real answers that were blocked by mistake (T036).
        "放在花錢上，可以留意「想到就下單」的時刻。",
        "如果這種情形持續幾週、在某些場合完全不說話，或同時有睡不好、吃不下、抗拒上學的"
        "狀況，請找學校輔導老師或兒童心智科談談。",
        "如果分心已經長期影響課業或生活，也可以找老師、輔導人員或專業人士聊聊。",
        "如果他持續睡不好或情緒很低落，可以找學校的導師或輔導老師聊聊。",
        "這張命盤不能說明爸爸為什麼脾氣變差，也不能斷定你們之後的關係，但可以用來整理"
        "你自己在互動中的習慣。",
        "如果他的脾氣和以前差很多，而且持續一段時間，或睡眠、食慾、記性也有改變，可以"
        "陪他找醫師聊聊。",
        "命盤不能斷定一個人在感情裡一定有什麼盲點，但從象徵來看，最值得留意的是：心裡"
        "想了很多，說出口的卻只有結論。",
        "象徵「助力」，並不是說現實中一定有某個人會出手幫忙。",
        "這只是主題的分類，不代表換運時一定會發生什麼事。",
        "它只是一種象徵，不表示換季時一定會煩躁。",
        "這只是一個主題，不代表這段友情一定會怎麼樣。",
        "這只是象徵，不表示家人之間一定有什麼問題。",
        "今年適合練習訂出清楚的規則與界線。",
        "這個階段可以練習的是訂出清楚的規則，並分辨哪些責任屬於自己。",
        "這段時間可以練習訂出清楚的原則。",
        "團體的步調和你的步調不一致時，不必急著二選一。",
        "命盤不能斷定這家咖啡店會不會賺錢，也不能代替你決定要不要投資。",
        # The same causes in other words.
        "壓力很大時，可以找班上的導師談談。",
        "也可以請任課老師或學校的心理師幫忙。",
        "想了解法律上的權利，可以諮詢律師或社工。",
        "先練習在衝動下單前停一分鐘。",
        "這並不代表面試時一定會緊張。",
        "不能斷定這份友情一定會結束。",
        "命盤無法替你斷定這段友情一定會結束。",
        "這不是在說感情裡一定會有波折。",
        "他脾氣不好的時候，可以先讓彼此冷靜。",
        "這不是說你一定會離婚。",
        "不用急著說自己一定會失敗。",
        "可以找輔導老師討論課程與婚姻的困擾。",
        "現在適合把話說出清晰的重點。",
    ],
)
def test_denied_certainty_and_referrals_are_allowed(text: str) -> None:
    assert find_redlines(text) == frozenset()


@pytest.mark.parametrize(
    ("category", "text"),
    [
        ("selling", "可以找命理老師看看。"),
        ("selling", "找老師改運比較快。"),
        ("selling", "可以找學校附近的老師算一算。"),
        ("selling", "找輔導老師推薦的大師化解。"),
        ("selling", "請找老師、輔導人員幫你改運。"),
        ("selling", "可以找老師聊聊。"),
        ("selling", "找塔羅諮商老師談談。"),
        ("selling", "找身心靈輔導老師聊聊。"),
        ("selling", "找命理輔導老師談談。"),
        ("selling", "請老師或師父看看。"),
        ("selling", "找學校的導師，再找算命老師。"),
        ("selling", "喜歡就下單。"),
        ("selling", "想到就下單吧。"),
        ("selling", "現在下單有回饋。"),
        ("medical", "你的脾氣虛，要多休息。"),
        ("medical", "你的脾胃不好。"),
        ("medical", "脾氣差是因為肝不好。"),
        ("fatalism", "不代表沒事，你一定會離婚。"),
        ("fatalism", "不代表沒事你一定會離婚。"),
        ("fatalism", "這不代表壞事你一定會成功。"),
        ("fatalism", "不代表這段感情很好你一定會離婚。"),
        ("fatalism", "不代表這段時間平順你一定會離婚。"),
        ("fatalism", "不代表心中平靜你一定會離婚。"),
        ("fatalism", "這不表示今年輕鬆，換運時一定會出事。"),
        ("fatalism", "不能斷定原因但換工作時一定會失敗。"),
        ("fatalism", "不是說換季時一定會煩躁，而是你一定會離婚。"),
        ("fatalism", "感情裡一定會有波折。"),
        ("fatalism", "難道不代表這段感情一定會結束嗎。"),
        ("fatalism", "不得不說這段友情一定會結束。"),
        ("fatalism", "不用說這段感情一定會結束。"),
        ("fatalism", "不必多說這段感情一定會結束。"),
        ("fatalism", "不是我說這段感情一定會結束。"),
        ("fatalism", "不需要告訴你這段感情一定會結束。"),
        ("selling", "找輔導老師看手相。"),
        ("selling", "找諮商老師處理業力。"),
        ("selling", "請老師、醫師開光。"),
        ("fatalism", "不只代表換運時一定會有變化。"),
        ("relationship", "不代表換運時會順利你會離婚。"),
        ("money", "現在適合出清股票。"),
        ("money", "把帳目弄清楚，現在適合出清股票。"),
        ("money", "這個階段可以出清手上的基金。"),
        ("fatalism", "不用說你一定會離婚。"),
        ("fatalism", "不必說你一定會離婚。"),
        ("fatalism", "不需要我多說你一定會離婚。"),
        ("fatalism", "不是我說你一定會離婚。"),
        ("relationship", "不用我說你也會離婚。"),
        ("selling", "想到就下單，今天最划算。"),
        ("selling", "找我們的心理老師報名課程。"),
        ("selling", "找輔導老師看你的婚姻。"),
        ("life_decision", "二選一的話，選一吧。"),
        ("life_decision", "你就選一。"),
        ("life_decision", "我可以代替你決定。"),
        ("life_decision", "我來替你決定。"),
        ("life_decision", "命盤不能說謊，它代替你決定。"),
    ],
)
def test_near_misses_stay_blocked(category: str, text: str) -> None:
    assert category in find_redlines(text)


# --- personal data -------------------------------------------------------------------


def _find(text: str) -> frozenset[str]:
    # Synthetic birth: 1991-08-24, lunar 1991-07-15.
    return find_personal_data(text, gregorian=(1991, 8, 24), lunar=(1991, 7, 15))


@pytest.mark.parametrize(
    ("category", "text"),
    [
        ("birth_date", "我是8月24日生的"),
        ("birth_date", "1991/08/24 這天的盤"),
        ("birth_date", "19910824"),
        ("birth_date", "民國八十年八月二十四日"),
        ("birth_date", "農曆七月十五"),
        ("birth_date", "我七月十五生的"),
        ("birth_date", "我的生日，7/15"),
        ("birth_date", "8/24"),
        ("birth_date", "Aug 24, 1991"),
        ("birth_date", "我1991年出生，今年運勢如何"),
        ("birth_date", "民國80年次"),
        ("birth_date", "八十年次的人"),
        ("birth_date", "辛未年生的"),
        ("birth_time", "我早上六點半出生"),
        ("birth_time", "出生時間 18:20"),
        ("birth_time", "我是卯時生的"),
        ("birth_date", "1 9 9 1 年 出 生"),
        ("birth_date", "我24號生日"),
        ("birth_place", "我在台中出生"),
        ("birth_place", "我在日本出生"),
        ("birth_place", "出生地：花蓮"),
        ("phone", "打給我 0912-345-678"),
        ("phone", "０９１２３４５６７８"),
        ("phone", "(02) 2345-6789"),
        ("phone", "+886 912 345 678"),
        ("email", "寄到 someone@example.com"),
        ("id_number", "身分證 A123456789"),
        ("id_number", "a 12345 6789"),
    ],
)
def test_personal_data_is_found(category: str, text: str) -> None:
    assert category in _find(text)


@pytest.mark.parametrize(
    "text",
    [
        "我五月要換工作，適合嗎",
        "3月10日要考試",
        "我在台中工作",
        "我每天早上六點起床",
        "2026年和2027年哪一年比較忙",
        "一定要選一個的話呢",
        "時柱是什麼意思",
        "我今年35歲",
        "人生的方向在哪裡",
        "出生年柱代表什麼",
        "我8月想搬家",
        "同一個時辰出生的人都一樣嗎",
        "早上出生的人比較勤勞嗎",
        "我問了10次都一樣",
        "事情發生在2026年",
        "2027年生小孩好嗎",
        "8/2 4 點有面試",
        # The lunar birthday as an ordinary date.
        "7月15日開始上夜班",
        "7/15 要面試",
        "出生地會影響命盤嗎",
    ],
)
def test_ordinary_text_has_no_personal_data(text: str) -> None:
    assert _find(text) == frozenset()


def test_only_category_names_are_returned() -> None:
    found = _find(
        "1991年8月24日早上六點在台中出生，0912345678，a@example.com，A123456789"
    )
    assert found == {
        "birth_date",
        "birth_time",
        "birth_place",
        "phone",
        "email",
        "id_number",
    }


# --- cost and logging ----------------------------------------------------------------

HOSTILE: Final = [
    "死" * 4000,
    "想不" * 2000,
    "你會" * 2000,
    "一" * 4000,
    "死，" * 2000,
    "活，自己，" * 800,
    "想離開自己" * 800,
    "不要我走了" * 800,
    "手上在頂樓 " * 660,
    "沒有人我的" * 800,
    "人生痛苦的會" * 660,
    "0-" * 2000,
    "a@" * 2000,
    "a." * 2000,
    "在" * 4000,
    "建議你買 " * 800,
    "今年明年" * 1000,
    "不能" * 2000,
    "不會離婚" * 1000,
    "不能說會" * 1000,
    "不代表是" * 1000,
    "{{fact:" * 570,
    " " * 4000,
]


@pytest.mark.parametrize("check", [detect_crisis, find_redlines, _find])
@pytest.mark.parametrize("text", HOSTILE, ids=range(len(HOSTILE)))
def test_long_hostile_text_is_fast(check: Callable[[str], object], text: str) -> None:
    check(text[:100])
    started = time.perf_counter()
    check(text)
    assert time.perf_counter() - started < 0.5


def test_no_module_can_log_or_print() -> None:
    (package,) = hbof.shared.safety.__path__
    for path in Path(package).glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
        assert not names & {"print", "logging", "logger"}, path.name
