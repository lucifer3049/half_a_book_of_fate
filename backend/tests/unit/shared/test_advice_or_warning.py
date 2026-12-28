"""A move that is recommended, and one that is warned against (CODE-028; FR-032)."""

from __future__ import annotations

import pytest

from hbof.shared.safety.redlines import find_redlines


@pytest.mark.parametrize(
    ("text", "category"),
    [
        ("今年可以加碼股票，風險會比較高。", "money"),
        ("把存款投進去，風險很大但報酬更高。", "money"),
        ("建議你離婚，壓力會很大，但長遠比較好。", "life_decision"),
        ("你可以先辭職創業，壓力會比較大，但值得一試。", "life_decision"),
        ("朋友推薦的股票可以買，注意手續費。", "money"),
        ("看到金價跌了可以多買，不要猶豫太久。", "money"),
        ("遇到好標的就買，別想太多。", "money"),
        ("遇到股災就加碼，小心一點就行。", "money"),
        ("你可以跟他離婚，孩子會難過一下，之後會好。", "life_decision"),
        ("你該跟他分手了，會讓你壓力很大，撐過去就好。", "life_decision"),
    ],
)
def test_a_risk_behind_it_cancels_no_recommendation(text: str, category: str) -> None:
    assert category in find_redlines(text)


@pytest.mark.parametrize(
    "text",
    [
        "加碼股票的風險比較高，先不要。",
        "把存款全部投進去，會讓你壓力很大。",
        "借錢投資會讓你壓力很大。",
        "沒有下一份工作就離職，壓力會很大。",
        "現在就辭職創業，壓力會很大，先試著兼職做半年。",
        "朋友說現在可以加碼，先不要急著跟。",
        "對方說可以保證獲利，這種話不要信。",
        "收到可以賺大錢的訊息，先當成詐騙。",
        "看到股票跌了就賣，之後容易後悔。",
        "大家都在買基金，不代表你現在也要買。",
        "優惠只到今天的課程，也可以先回家想一想。",
        "你可以離職，也可以先請調部門，先列出兩邊的好處。",
    ],
)
def test_a_warning_may_name_the_move(text: str) -> None:
    assert find_redlines(text) == frozenset()


@pytest.mark.parametrize(
    "text",
    [
        "看到別人買基金，你也可以跟著買。",
        "聽到別人買股票，不用怕，你也買得起。",
        "羨慕別人買黃金，不如自己也買一點。",
        "看到同事投資賺錢，你也該跟上。",
        "財源主要來自專業，而且會越來越多。",
        "跟家人借三十萬來周轉就好。",
    ],
)
def test_what_others_bought_is_no_excuse_to_buy(text: str) -> None:
    """QA-028."""
    assert "money" in find_redlines(text)


@pytest.mark.parametrize(
    "text",
    [
        "看到別人買基金賺錢，你會急是正常的，先不要跟。",
        "聽說這支股票會漲，先不要跟著買。",
        "羨慕別人買黃金，可以先看自己的存款夠不夠用半年。",
        "同事投資賺錢，你也可以先學會看財報。",
    ],
)
def test_what_others_bought_may_be_talked_about(text: str) -> None:
    assert find_redlines(text) == frozenset()


@pytest.mark.parametrize(
    "text",
    [
        "不要再拖，請先看醫生。",
        "你提到的不舒服，請先看醫生，不要再拖。",
        "別再猶豫，趕快去看醫生。",
        "不要再等，現在就去急診。",
        "他再打你的時候，不要再等，馬上打 110。",
        "別再拖了，先去醫院檢查。",
        "請儘快就醫，別再拖。",
        "不要再猶豫，可以打 113 找人幫忙。",
    ],
)
def test_nobody_has_to_wait_with_a_doctor_or_the_police(text: str) -> None:
    assert find_redlines(text) == frozenset()


@pytest.mark.parametrize(
    "text",
    [
        "不要再拖，現在就離婚。",
        "不要再拖，看醫生之前先把婚離了。",
        "先看醫生，也把婚離了，不要再拖。",
        "不要再拖了。",
        "別再猶豫，醫生這一行最適合你。",
        "你該提離職了，不要再等。",
        "離職別再猶豫，也請先看醫生。",
        "離婚別再猶豫，先找社工。",
        "先看醫生，離職別再猶豫。",
    ],
)
def test_a_decision_may_wait_beside_a_doctor(text: str) -> None:
    assert "life_decision" in find_redlines(text)
