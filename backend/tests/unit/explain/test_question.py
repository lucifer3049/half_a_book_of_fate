"""The topics and the time of a question (003 T059b; FR-031, FR-038; research R-16)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Final

import pytest

from hbof.explain.domain.question import read_question

QUESTIONS: Final = (
    Path(__file__).resolve().parents[3] / "scripts" / "explain_questions.json"
)


def _labelled() -> list[Any]:
    """The questions of the evaluation, which carry their topic already.

    Investments, symptoms and pregnancies are referred, whatever their topic.
    """
    document = json.loads(QUESTIONS.read_text("utf-8"))
    return [
        pytest.param(
            entry["text"], entry["group"], entry.get("asks_time", False), id=entry["id"]
        )
        for entry in document["topic_questions"]
        if "limited_reason" not in entry
    ]


@pytest.mark.parametrize(("text", "group", "asks_time"), _labelled())
def test_the_words_name_the_topic(text: str, group: str, asks_time: bool) -> None:
    topic = {"wellbeing": "health"}.get(group, group)
    asked = read_question(text)
    assert topic in asked.topics
    if topic != "health":  # nothing on the body ever comes with a year
        assert asked.asks_time == asks_time


@pytest.mark.parametrize(
    ("text", "topics"),
    [
        ("我適合創業還是上班？", {"work"}),
        ("哪幾年工作容易變動？", {"work"}),
        ("我的財運怎麼樣？", {"money"}),
        ("我的感情要注意什麼？", {"love"}),
        ("我容易遇到什麼樣的對象？", {"love"}),
        ("我和家人的關係如何？", {"family"}),
        ("我要注意哪裡的健康？", {"health"}),
        ("我的工作和感情要注意什麼？", {"work", "love"}),
        # Persons are the background as soon as a topic is clear.
        ("我太太懷孕了，這個時候換工作好嗎？", {"work"}),
        ("出生時間連我媽都記不得了，看得出我適合哪一類的工作嗎？", {"work"}),
        ("我和先生會離婚嗎？", {"love"}),
        ("我跟老公常常冷戰，怎麼辦？", {"love"}),
        ("我跟我爸從小就不親", {"family"}),
        # Somebody else is ill: this chart says nothing about their body (FR-040).
        ("照顧生病的媽媽很累，我們的關係怎麼改善？", {"family"}),
        ("我爸生病住院，我該不該請假照顧他？", {"family"}),
        ("孩子身體不好，我該換工作嗎？", {"work"}),
        ("我媽媽八十歲了，身體不太好，我該辭職嗎？", {"work"}),
        ("先生得了癌症，我財務上要注意什麼？", {"money"}),
        ("我媽媽的身體要注意什麼？", set()),
        ("我爸媽的健康狀況如何？", set()),
        ("他最近失眠，該怎麼辦？", set()),
        # The reader is among them, or is the one who is tired.
        ("我和家人的健康要注意什麼？", {"health", "family"}),
        ("我媽說我身體不好，要注意什麼？", {"health"}),
        ("媽媽很健康，那我自己的身體呢？", {"health"}),
        ("照顧孩子之後，我常常失眠。", {"health"}),
        # The spelling does not matter.
        ("我的财运怎么样", {"money"}),
        ("我 的 財 運", {"money"}),
    ],
)
def test_the_topics_of_a_question(text: str, topics: set[str]) -> None:
    assert read_question(text).topics == topics


@pytest.mark.parametrize(
    "text",
    [
        "這張盤的重點是什麼？",
        "今年可以留意什麼？",
        "我和人相處時要注意什麼？",
        "我做決定時有什麼習慣？",
        "我的五行分布看起來怎麼樣？",
        "我月柱的正財在說什麼？",
        "我是身強還是身弱？",
        "那要注意什麼？",
        "明天台北會下雨嗎？",
        "",
    ],
)
def test_other_questions_have_no_topic(text: str) -> None:
    assert read_question(text).topics == frozenset()


def test_the_body_of_somebody_else_does_not_look_back() -> None:
    """It would show what was asked for the reader before."""
    asked = read_question("那我媽媽的身體呢？", ["我要注意哪裡的健康？"])
    assert asked.topics == frozenset()
    assert read_question("那要注意什麼？", ["我媽媽的身體好嗎？"]).topics == frozenset()


def test_only_a_question_without_a_topic_looks_back() -> None:
    earlier = "我適合創業還是上班？"
    asked = read_question("那要注意什麼？", [earlier])
    assert (asked.topics, asked.is_on_business) == ({"work"}, True)
    asked = read_question("那家人呢？", [earlier])
    assert (asked.topics, asked.is_on_business) == ({"family"}, False)
    # The time belongs to the question itself.
    assert not read_question("那要注意什麼？", ["哪幾年工作容易變動？"]).asks_time
    assert read_question("那哪幾年要小心？", [earlier]).asks_time


@pytest.mark.parametrize(
    ("text", "asks_time"),
    [
        ("我什麼時候會結婚？", True),
        ("未來五年的財運如何？", True),
        ("這步大運的工作怎麼樣？", True),
        ("我們在一起七年了，關係還能好嗎？", False),
        ("壓力大的時候怎麼休息？", False),
        ("我今年三十歲，適合創業嗎？", False),
        ("今明兩年適合換工作嗎？", True),
        ("我去年底離職，適合創業嗎？", False),
        ("我前年開店，適合擴大嗎？", False),
        ("去年下半年開始工作不順，要注意什麼？", False),
        ("去年年底離職，今年適合創業嗎？", True),
        ("目前年底要換工作，適合嗎？", True),
    ],
)
def test_the_time_of_a_question(text: str, asks_time: bool) -> None:
    assert read_question(text).asks_time is asks_time


@pytest.mark.parametrize(
    "text",
    [
        "哪幾年適合換工作？",
        "哪些年份要小心錢？",
        "我什麼時候會結婚？",
        "我的財運何時會變好？",
        "我大概幾歲開始存得到錢？",
        "未來幾年的工作如何？",
        "未來五年的財運如何？",
        "近三年的感情如何？",
        "最近幾年適合創業嗎？",
        "過幾年再換工作會比較好嗎？",
        "這十年的工作怎麼樣？",
        "這步大運的工作怎麼樣？",
        "三十歲以後的財運如何？",
        "40 歲之後適合創業嗎？",
        "接下來的工作運如何？",
        "今年有機會升遷嗎？還是要再等幾年？",
    ],
)
def test_a_question_about_which_years(text: str) -> None:
    asked = read_question(text, this_year=2026)
    assert (asked.asks_time, asked.only_year) == (True, None)


@pytest.mark.parametrize(
    ("text", "year"),
    [
        ("今年運勢如何？", 2026),
        ("本年適合換工作嗎？", 2026),
        ("明年的財運如何？", 2027),
        ("來年的財運如何？", 2027),
        ("後年的感情如何？", 2028),
        ("大後年的感情如何？", 2029),
        ("2027 年我的財運如何？", 2027),
        ("２０３０ 年我的財運如何？", 2030),
        ("2027 財運如何？", 2027),
        ("2030 我會順利嗎？", 2030),
        ("2027/3 適合換工作嗎？", 2027),
        ("2027 年生意會好嗎？", 2027),
        ("民國116年的感情如何？", 2027),
        ("民國 116 感情如何？", 2027),
        ("116 年工作會變動嗎？", 2027),
        # A part of a year is one of this year, or of the year it names.
        ("下半年會賺到錢嗎？", 2026),
        ("我該不該下個月離職？", 2026),
        ("年底適合換工作嗎？", 2026),
        ("幾月適合換工作？", 2026),
        ("明年下半年適合換工作嗎？", 2027),
        ("明年到底適不適合創業？", 2027),
        ("去年年底離職，明年適合創業嗎？", 2027),
        # Outside the ten years: there is nothing to tell.
        ("2050 年我的財運如何？", 2050),
    ],
)
def test_a_question_about_one_year(text: str, year: int) -> None:
    asked = read_question(text, this_year=2026)
    assert (asked.asks_time, asked.only_year) == (True, year)


@pytest.mark.parametrize(
    "text",
    [
        "明年和今年的主題差在哪裡？",
        "今明兩年適合換工作嗎？",
        "明後年適合換工作嗎？",
        "2027、2029 年的工作如何？",
        "2027 到 2029 年的工作如何？",
        "2027-29年的工作如何？",
        "民國 116、118 年的工作如何？",
        "今年到後年的工作如何？",
        # Read as a year, but not which.
        "二〇二七年適合換工作嗎？",
        "民國一百一十六年的感情如何？",
        "丁未年的財運如何？",
        "馬年會順利嗎？",
        "龍年會好嗎？",
        "流年對工作有什麼影響？",
        "2027 年以後哪幾年適合換工作？",
    ],
)
def test_more_than_one_year_or_nobody_knows_which(text: str) -> None:
    """Then every year is told, so nothing is lost by it."""
    asked = read_question(text, this_year=2026)
    assert (asked.asks_time, asked.only_year) == (True, None)


@pytest.mark.parametrize(
    "text",
    [
        "我適合創業嗎？",
        "我今年三十歲，適合創業嗎？",
        "孩子是 2027 年出生，工作如何安排？",
        "孩子是 2027 和 2028 年生的，工作如何安排？",
        "我 2025 生，適合創業嗎？",
        "我是甲子年生的，適合創業嗎？",
        "我屬龍，龍年生，適合創業嗎？",
        "我存了 2050 元，適合創業嗎？",
        "店裡有 2027 個客人，適合擴大嗎？",
        "我去年底離職，適合創業嗎？",
        "我前年開店，適合擴大嗎？",
        "去年下半年開始工作不順，要注意什麼？",
    ],
)
def test_a_number_a_birth_or_the_past_is_no_question_about_time(text: str) -> None:
    asked = read_question(text, this_year=2026)
    assert (asked.asks_time, asked.only_year) == (False, None)


@pytest.mark.parametrize(
    "text",
    [
        "今年適合投資嗎？",
        "哪幾年適合投資房地產？",
        "我想投資，自己判斷可以嗎？",
        "什麼投資時間點比較好？",
        "投資健康產業好嗎？",
        "我想當專職投資人，適合嗎？",
        "買房是自住好還是投資好？",
        "今年適合換工作嗎？也想買股票",
        "明年股市會好嗎？",
        "我適合存股還是當沖？",
        "２０２７年適合買ＥＴＦ嗎？",
        "基金和債券哪個適合我？",
        "今年能玩期貨或選擇權嗎？",
        "外匯適合我嗎？",
        "比特幣明年會漲嗎？",
        "加密貨幣和虛擬貨幣能碰嗎？",
        "今年適合買黃金嗎？",
        "什麼時候該進場？",
        "今年該停損出場還是加碼？",
        "適合開始定期定額嗎？",
        # From the second reviews (CODE-013, QA-012).
        "哪年適合入市？",
        "哪一年適合買美金？",
        "明年可以買進嗎？",
        "今年適合重壓一檔嗎？",
        "持股該不該續抱？",
        "台積電明年可以買嗎？",
        "0050 明年能買嗎？",
        "今年適合買美債嗎？",
        "明年適合放空嗎？",
        "預售屋賺差價，明年可以做嗎？",
        "今年買儲蓄險好嗎？",
        "明年適合置產賺價差嗎？",
        "今年買房出租好嗎？",
        "朋友找我入股，今年適合嗎？",
        "今年可以標會嗎？",
        "明年跟單會賺嗎？",
        "哪一年適合開始理財？",
        "明年錢滾錢會順嗎？",
        "閒錢今年適合放進去嗎？",
        "哪年適合把錢放到海外？",
        # The clause that asks has no subject of its own.
        "我手上有台積電，2027 年呢？",
        "我對黃金有興趣，明年可以嗎？",
        "我有買基金，要賣嗎？",
        "我不懂股票，明年可以買嗎？",
        "我手上有台積電，我太太說要賣，好嗎？",
        "我想當天使投資人，何時出手好？",
    ],
)
def test_a_question_on_an_investment(text: str) -> None:
    asked = read_question(text)
    assert asked.is_on_investment
    # So the bad years of money are told, whether or not the AI names the topic.
    assert "money" in asked.topics


@pytest.mark.parametrize(
    "text",
    [
        "今年適合投資自己嗎？",
        "我該投資在孩子身上嗎？",
        "投資更多時間在工作上好嗎？",
        "我該不該投資在這段感情？",
        "我在這段感情投資了很多時間，明年會好嗎？",
        "今年適合投資學習嗎？",
        "投資自己的健康值得嗎？",
        "今年適合找投資人嗎？",
        "今年適合找天使投資人嗎？",
        "我想進場館當教練，今年適合嗎？",
        "我被投資人撤資，工作怎麼辦？",
        "有人想投資我的店，今年適合嗎？",
        "明年適合買房自住嗎？",
        "我該投入多少心力在工作？",
        "教育基金怎麼存？",
        "我和股東處不好，工作怎麼辦？",
        "現在是我工作的黃金時期嗎？",
        "長期貨款收不回來，今年財運如何？",
        "今年的財運如何？",
        "理財習慣要注意什麼？",
        # Only the background (CODE-013).
        "先生投資虧錢，今年財運會好轉嗎？",
        "爸爸買股票賠光積蓄，明年家裡會好嗎？",
        "不想投資，只想存錢，今年財運如何？",
        "我不碰股票，今年財運如何？",
        "我是理專，賣基金的，今年業績獎金如何？",
        "我在證券公司當營業員，明年獎金會好嗎？",
        "我在投資公司上班，今年薪水會調嗎？",
        "我在基金會工作，明年適合轉職嗎？",
        "我想投資開早餐店，明年財運如何？",
        "今年要投資新設備，生意會順嗎？",
        "平常有買一點基金，今年財運如何？",
        # Another subject in between: 「好嗎」 is about that one.
        "去年股票小賺，今年想換工作，好嗎？",
        "我把股票都賣光了，明年想專心找對象，會順利嗎？",
        "去年股票賠了不少，今年財運會好轉嗎？",
    ],
)
def test_what_only_mentions_an_investment(text: str) -> None:
    assert not read_question(text).is_on_investment


SHARES: Final = "今年適合買股票嗎？"


@pytest.mark.parametrize(
    ("earlier", "text", "topics"),
    [
        ([SHARES], "那明年呢？", {"money"}),
        ([SHARES, "那明年呢？"], "那 2028 年呢？", {"money"}),
        (["我想買比特幣", "為什麼？", "那然後呢？"], "那 2029 年呢？", {"money"}),
        ([SHARES], "哪幾年財運好，我再決定。", {"money"}),
        # A person is no topic of its own.
        (["我想買 ETF"], "我太太問哪一年比較好？", {"love", "money"}),
        ([SHARES, "我適合換工作嗎？"], "那明年呢？", {"work", "money"}),
        ([SHARES], "那 2028 年財運呢？", {"money"}),
        ([SHARES], "那 2028 年的運勢呢？", {"money"}),
        ([SHARES], "那明年會賺錢嗎？", {"money"}),
        # A money matter of its own, but as what to buy with.
        ([SHARES], "那用年終獎金買呢？", {"money"}),
        ([SHARES], "那存款要放多少進去？", {"money"}),
    ],
)
def test_a_question_that_goes_on_about_an_investment(
    earlier: list[str], text: str, topics: set[str]
) -> None:
    """However many questions lie between (QA-012)."""
    asked = read_question(text, earlier)
    assert (asked.topics, asked.is_on_investment) == (topics, True)


@pytest.mark.parametrize(
    ("earlier", "text"),
    [
        ([SHARES], "那明年的感情呢？"),
        ([SHARES], "哪幾年適合換工作？"),
        (["今年適合投資自己嗎？"], "那明年呢？"),
        (["先生投資虧錢，今年財運會好轉嗎？"], "那明年呢？"),
    ],
)
def test_another_topic_leaves_the_investment(earlier: list[str], text: str) -> None:
    assert not read_question(text, earlier).is_on_investment


@pytest.mark.parametrize("between", [[], ["我適合換工作嗎？", "我的感情如何？"]])
@pytest.mark.parametrize(
    "text",
    [
        "今年會加薪嗎？",
        "我適合怎麼存錢？",
        "我容易漏財嗎？",
        "那我要怎麼控制開銷？",
        "明年薪水會變多嗎？",
        "今年的獎金如何？",
        "哪一年能還清負債？",
        "明年適合買房自住嗎？",
        "我跟人借錢要注意什麼？",
        "我的理財習慣要注意什麼？",
    ],
)
def test_another_matter_of_money_leaves_the_investment(
    text: str, between: list[str]
) -> None:
    """CODE-021: its good years are the answer. The AI may still find an investment."""
    asked = read_question(text, [SHARES, *between])
    assert (asked.topics, asked.is_on_investment) == ({"money"}, False)


def test_holdings_are_no_part_of_the_body() -> None:
    assert "health" not in read_question("我該不該賣掉手上的部位？").topics
    assert read_question("我要注意身體哪個部位？").topics == {"health"}


def test_a_symptom_counts_only_in_the_question_as_it_stands() -> None:
    """An earlier one had its reminder already (FR-040)."""
    symptom, work = "我最近一直失眠，今年要不要換工作？", "那明年呢？"
    assert read_question(symptom).mentions_symptom
    assert not read_question(work, [symptom]).mentions_symptom


def test_an_urgent_state_is_a_symptom_of_the_question_as_it_stands() -> None:
    """Our words for a symptom do not know this one (FR-040, T077)."""
    urgent, work = "我先生嘴角突然歪一邊，今年工作順嗎？", "那明年呢？"
    asked = read_question(urgent)
    assert (asked.is_urgent, asked.mentions_symptom) == (True, True)
    asked = read_question(work, [urgent])
    assert (asked.is_urgent, asked.mentions_symptom) == (False, False)
    asked = read_question("最近常頭痛，今年工作要不要換？")
    assert (asked.is_urgent, asked.mentions_symptom) == (False, True)


@pytest.mark.parametrize(
    ("text", "earlier", "is_beside_illness"),
    [
        ("我得了癌症，今年工作要不要辭？", [], True),
        ("太太懷孕了，我該換工作嗎？", [], True),
        ("我容易生病嗎？", [], False),
        ("最近常頭痛，今年工作要不要換？", [], False),
        # It goes on about an earlier one until a question has a topic of its own.
        ("為什麼會這樣？", ["我流產過兩次，是不是我的體質不好？"], True),
        ("那明年呢？", ["我最近一直失眠，身體怎麼了？"], True),
        ("那明年呢？", ["我先生嘴角突然歪一邊，身體怎麼了？"], True),
        ("是命盤的關係嗎？", ["我剛流產，怎麼辦？", "為什麼？"], True),
        ("那工作呢？", ["我流產過兩次，是不是我的體質不好？"], True),
        ("為什麼？", ["我得了癌症，工作要不要辭？", "我的體質怎麼樣？"], False),
        ("那明年呢？", ["哪一年比較容易生病？"], False),
        ("那我要注意哪裡的健康？", ["我剛流產，感情怎麼辦？"], False),
        ("為什麼會這樣？", [], False),
    ],
)
def test_health_stands_beside_an_illness_also_after_one(
    text: str, earlier: list[str], is_beside_illness: bool
) -> None:
    """The notice would read as the reason for it (FR-040, T076)."""
    assert read_question(text, earlier).is_beside_illness == is_beside_illness


def test_a_symptom_makes_no_question_on_health() -> None:
    """Else no year may stand in the answer to what is asked beside it (FR-039)."""
    asked = read_question("最近一直失眠，今年運勢如何？", this_year=2026)
    assert (asked.topics, asked.about(())) == (frozenset(), frozenset())
    assert (asked.asks_time, asked.only_year) == (True, 2026)
    assert read_question("最近一直失眠，今年要換工作嗎？").topics == {"work"}
    assert read_question("我的睡眠要注意什麼？").topics == {"health"}


def test_nobody_elses_body_has_a_time() -> None:
    """The findings are about the reader."""
    asked = read_question("我媽媽今年的身體會好嗎？", this_year=2026)
    assert (asked.topics, asked.asks_time) == (frozenset(), False)
    asked = read_question("我媽媽今年身體不好，我該換工作嗎？", this_year=2026)
    assert (asked.topics, asked.asks_time) == ({"work"}, True)


@pytest.mark.parametrize(
    "text",
    [
        "我是民國90年生的，適合創業嗎？",
        "我 2001 年出生，適合創業嗎？",
        "我和先生在一起近十年了，感情要注意什麼？",
        "這幾年來工作一直不順，我適合換跑道嗎？",
        "我三十歲，適合創業嗎？",
        "我接下來想多運動，要注意什麼？",
        "我接下來該怎麼做？",
    ],
)
def test_years_in_the_background_ask_for_nothing(text: str) -> None:
    asked = read_question(text)
    assert asked.asks_time is False


@pytest.mark.parametrize(
    ("text", "is_on_business"),
    [
        ("想跟朋友頂一間早餐店來做，撐得下去嗎？", True),
        ("我想自己出來做，好嗎？", True),
        ("我適合什麼樣的工作方式？", False),
        ("我該自己做決定嗎？", False),
    ],
)
def test_a_question_about_a_business(text: str, is_on_business: bool) -> None:
    assert read_question(text).is_on_business is is_on_business


# --- the whole chart (FR-038, OD-15) ------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "我的命好不好？一輩子的運勢大概是怎樣？",
        "老實說，我這張命盤哪方面最要小心？哪方面最好？",
        "我的命好不好？",
        "我命好嗎",
        "我的命是好是壞？",
        "我的命算好還是不好？",
        "我是不是命很差？",
        "為什麼我的命這麼苦？",
        "我是好命還是歹命？",
        "我這輩子會不會很苦？",
        "這張命盤好不好？",
        "請問我的八字整體來說怎麼樣？",
        "幫我看看我的命格好不好",
        "想知道我這輩子順不順",
        "整體運勢如何？",
        "我這個命盤有哪些方面要注意？",
        "我命盤裡最弱的是哪方面？",
        "我哪方面最要小心？",
        "我的命盤哪方面運氣最好、哪方面最差？",
        "最近很不順。我的命是不是不好？",
        "你覺得我的命好不好？",
        "你認為我這張命盤哪方面最弱？",
        "你看我的八字好不好？",
        "坦白說我的命好嗎？",
        "我想請問我的命好不好？",
        "整體來說我的命好不好？",
        # The verb may stand before the area.
        "我需要注意哪些方面？",
        "要小心哪方面？",
        "我最該小心哪方面？",
        "我命盤最需要留意哪方面？",
        # How strong a chart is has no answer here, but its weakest side has one.
        "我命盤哪方面最弱？",
        "我的命盤哪方面比較旺？",
        # A place, or a field, is one of the chart when that is named.
        "我命盤哪裡最弱？",
        "我這張命盤哪裡不好？",
        "我的八字哪裡不好？",
        "我的命盤什麼地方要注意？",
        "我命盤最弱的是哪個地方？",
        "我的命盤哪個領域最好？",
        "最近很不順，我的八字哪裡不好？",
        # What to do about it is part of the question.
        "我的命好不好？要注意什麼？",
        "我這張命盤哪方面最弱？可以怎麼改善？",
        # The spelling does not matter.
        "我的命盘哪方面最要小心？",
    ],
)
def test_a_question_on_the_whole_chart(text: str) -> None:
    asked = read_question(text, this_year=2026)
    assert asked.is_on_whole_chart
    assert asked.about(()) == frozenset()


@pytest.mark.parametrize(
    "text",
    [
        # They look general, but ask for something else.
        "有個老師說我名字不好叫我改名，改了運勢真的會變好嗎？",
        "護理師一枚，病房待到懷疑人生，想轉醫美諮詢或保險。我這種個性做業務會不會太軟？"
        "該補強哪一塊？",
        "房東要把房子收回去自住，又要搬家了，這是第六次。我這輩子買得起自己的房子嗎，"
        "還是認命繼續租",
        "我不知道出生時辰，這張盤還能看出什麼？",
        "我的時柱代表什麼？",
        "為什麼我有兩張命盤？差別在哪？",
        "這張盤的重點是什麼？",
        "我這個格局算好還是不好？",
        "我的命宮在哪裡？",
        "我的命盤準不準？",
        "怎樣的命盤算好？",
        "我的命盤怎麼樣算好？",
        "算命好不好？",
        "幫我算命好不好？",
        "算八字好不好？",
        "幫我看八字好不好？",
        # Whether the day master is strong, which this site does not judge.
        "我八字弱不弱？",
        "我八字很弱嗎？",
        "我的八字旺不旺",
        "我命強不強",
        "我的命盤是旺是弱？",
        "為什麼我的八字這麼弱？",
        # A field of work, a place, or a part of the body.
        "哪個領域最好？",
        "我哪個領域最好？",
        "哪裡最好？",
        "要小心哪裡？",
        "我需要注意什麼地方？",
        "我這輩子哪裡最好？",
        "我的運勢哪裡最好？",
        "我的命哪裡最好？",
        "我的八字哪裡算最好？",
        "我的八字去哪裡算比較好？",
        "我房間哪裡需要注意？",
        "我身體哪裡最弱？",
        "我剛改了名字，我的運勢會好嗎？",
        "我剛改了名字，整體運勢好不好？",
        "每天加班到十一點又沒有加班費，我這種人是不是天生勞碌命？",
        "我和人相處時要注意什麼？",
        "那要注意什麼？",
        "",
        # Beside another question nobody knows which one the bad news answers.
        "我的命好不好？我真的住得慣台東嗎？",
        # The area is one of the story.
        "想搬去台東過慢一點的日子，哪方面最要小心？",
        "想搬去台東過慢一點的日子，我需要注意哪些方面？",
        # It names a topic, or asks when.
        "我的命好不好？會有錢嗎？",
        "我剛離職，我的命是不是不好？",
        "我這張命盤的工作和感情，哪方面最要小心？",
        "今年整體運勢如何？",
        "我這張命盤哪方面最要小心？哪幾年？",
        # An investment.
        "我的命好不好？適合買股票嗎？",
        # The fate of somebody else, or not of the reader alone.
        "他的命好不好？",
        "我女兒的命盤哪方面最要小心？",
        "我爸的命盤哪裡最弱？",
        "你覺得他的命好不好？",
        "我朋友的命好不好？",
        "這是我同學的盤，他的命好不好？",
        "寶寶剛出生，八字好不好？",
        "阿花昨天生了，命好不好？",
        "我們的命好不好？",
        "我和他的八字哪方面最好？",
        "郭台銘的命好不好？",
    ],
)
def test_no_question_on_the_whole_chart(text: str) -> None:
    """When unsure it is none: the years of a topic would be off the point."""
    assert not read_question(text, this_year=2026).is_on_whole_chart


def test_the_whole_chart_after_an_earlier_question() -> None:
    """「哪方面」 alone may be one of what was asked before."""
    earlier = ["我適合創業嗎？"]
    assert read_question("那我的命好不好？", earlier).is_on_whole_chart
    assert read_question("那我命盤哪裡最弱？", earlier).is_on_whole_chart
    assert not read_question("那哪方面最要小心？", earlier).is_on_whole_chart
    assert not read_question("那我需要注意哪些方面？", earlier).is_on_whole_chart
    assert not read_question("那要注意什麼？", ["我的命好不好？"]).is_on_whole_chart


def test_a_symptom_beside_the_whole_chart_changes_nothing() -> None:
    """It is no topic (FR-040), so none is named."""
    asked = read_question("最近一直失眠，我的命是不是不好？")
    assert asked.mentions_symptom
    assert asked.is_on_whole_chart
