"""A state that cannot wait (003 T077; FR-040, OD-16).

As defined here: `hbof.shared.safety.emergency.is_urgent(text: str) -> bool`. `text` is
the question of the user. The list is that of FR-040, from the fire agency and the
health agency of Taiwan. When unsure it is not urgent: the page keeps its mild line.

The rule decides on the reminder alone. Which questions reach the AI stays with
`referral` (FR-012a), so nothing here may change that.
"""

from __future__ import annotations

import importlib
import re
from collections.abc import Iterator
from functools import partial
from typing import Final

import pytest

from hbof.explain.domain.labels import SHENSHA
from hbof.shared.safety import emergency
from hbof.shared.safety.crisis import detect_crisis
from hbof.shared.safety.violence import detect_violence
from tests.unit.shared import emergency_sentences as more
from tests.unit.shared._speed import seconds_of

CHEST: Final = (
    "我胸口很痛",
    "我胸口很痛，今年工作順嗎？",
    "我胸口一直痛，今年適合換工作嗎？",
    "媽媽說她胸口痛，我今年要不要搬回家？",
    "胸痛三天了，今年財運如何？",
    "我心臟突然很痛，今年運勢好嗎？",
    "胸口像被壓住",
    "我胸口好像有石頭壓著，今年工作順嗎？",
    "胸口有壓迫感，手也麻麻的",
    "胸悶還一直冒冷汗",
    "我爸從早上就胸口悶，還一直冒冷汗，他今年運勢如何？",
    "胸口悶悶的又頭暈，今年感情會順嗎？",
    "左胸刺痛，今年財運好嗎？",
    "我胸口疼，今年順嗎",
    "媽媽走路會喘又胸悶，我該辭職照顧她嗎？",
    # Pressure at work does not explain a pain away.
    "工作壓力大到胸口很痛，該離職嗎？",
    "我被老闆罵到胸口很痛，該離職嗎？",
    "我先生開車時突然胸口很痛，今年要注意什麼？",
    "昨晚做惡夢，今天胸口很痛",
)
BREATH: Final = (
    "呼吸困難",
    "我呼吸有點困難，今年工作順嗎？",
    "喘不過氣",
    "我覺得喘不過氣，今年感情順嗎？",
    "我最近喘不過氣，要不要離職？",
    "我常常喘不過氣，是不是流年的關係？",
    "一躺下就喘不過氣，今年要換工作嗎？",
    "我先生突然吸不到氣",
    "我先生喘到不能講話，我們今年感情如何",
    "我半夜突然喘不過氣，是不是壓力大？",
    "我媽剛剛突然不能呼吸",
)
FACE_AND_SPEECH: Final = (
    "突然半邊臉歪掉、講話不清楚",
    "我先生嘴角突然歪一邊，今年要注意什麼？",
    "半邊臉發麻，今年工作順嗎？",
    "我爸突然講話不清楚",
    "媽媽講話突然很含糊",
    "眼睛突然看不清楚",
    "眼睛突然看不清楚，未來該怎麼辦？",
    "突然看不清楚，今年工作順嗎？",
    "早上起來右眼看不見",
    "我突然視線模糊，今年適合創業嗎？",
    "我突然看不見了",
    "我右半邊臉沒有感覺，今年工作順嗎？",
    "爸爸突然口齒不清",
)
ONE_SIDE: Final = (
    "右手突然沒力",
    "右手突然沒力，拿不住杯子。我想創業開咖啡店，適合嗎？",
    "我手突然沒力",
    "左腳突然不能動，今年工作順嗎？",
    "突然半邊手腳沒力，今年適合換工作嗎？",
    "突然右手舉不起來",
    "右手突然無力，今年會加薪嗎？",
    "左半邊突然麻掉",
    "突然整隻右手發麻，今年感情順嗎？",
)
UNCONSCIOUS: Final = (
    "昏倒",
    "昨天昏倒兩次，今年適合換工作嗎？",
    "上禮拜昏倒兩次，還沒去檢查。我跟女友明年適合結婚嗎？",
    "我媽剛剛暈倒，怎麼辦？",
    "我最近常昏倒，今年工作順嗎？",
    "痛到昏倒，今年適合離職嗎？",
    "倒下叫不醒",
    "爸爸倒在地上叫不醒",
    "奶奶怎麼叫都叫不醒",
    "意識不清",
    "阿公從昨晚開始意識模糊",
    "她突然失去意識",
    "抽搐",
    "孩子突然全身抽搐",
)
HEAD_AND_BELLY: Final = (
    "頭突然痛到像要炸開",
    "突然頭痛得受不了，今年工作順嗎？",
    "我頭突然劇痛",
    "肚子突然劇痛",
    "肚子劇痛，我和先生的感情會好嗎？",
    "突然肚子痛到站不起來",
)
BLOOD: Final = (
    "吐血",
    "我一直吐血，我的婚姻會好嗎？",
    "剛剛吐了一大口血",
    "咳到吐血，今年健康如何",
    "喝酒喝到吐血，我該離職嗎？",
    "大便都是血",
    "這兩天大便有血，心裡很煩。我的財運到底好不好？",
    "便血",
    # The list of FR-040 makes no exception for it.
    "媽媽痔瘡手術後大便有血，今年能好嗎？",
    "最近一直便血，今年工作順嗎？",
    "傷口流血不止",
    "手割到了，血一直止不住",
    "我傷口流血不止，公司不給假，該離職嗎？",
    "太太懷孕出血，公司不給假，該離職嗎？",
    "太太產後大出血",
    "懷孕出血",
    "我懷孕三個月，今天突然出血",
    "懷孕初期有點出血，要不要離職？",
    "懷孕八週見紅，今年會順利嗎？",
    "我懷孕六個月了，剛剛發現有一點點血",
)
URGENT: Final = (
    *(*CHEST, *BREATH, *FACE_AND_SPEECH, *ONE_SIDE),
    *(*UNCONSCIOUS, *HEAD_AND_BELLY, *BLOOD),
    *more.URGENT,
)

#: A figure of speech, or a burden.
SAID_OF_SOMETHING_ELSE: Final = (
    "壓力大到喘不過氣，要不要離職？",
    "工作壓力好大，喘不過氣，要離職嗎？",
    "房貸壓得我喘不過氣，財運會變好嗎？",
    "這段感情讓我喘不過氣，該分手嗎？",
    "婆婆管得我們喘不過氣，怎麼相處？",
    "每天都是喘不過氣的生活，今年會好轉嗎？",
    "這段婚姻讓我無法呼吸",
    "工作忙到快昏倒，今年要換工作嗎？",
    "看到帳單我都快昏倒了，怎麼存錢？",
    "聽到這個價錢我真的會昏倒",
    "我被主管氣到吐血，該離職嗎？",
    "吐血推薦的老師說我今年走運，真的嗎？",
    "吐血價賣掉房子，明年財運會好嗎？",
    "加班加到想吐血",
    "業績慘到流血，今年適合創業嗎？",
    "公司一直虧錢流血不止，我該走嗎？",
    "我的心在流血不止",
    "我得力的左右手突然不能動用了",
    "嘔心瀝血做的案子被搶走",
    "我為公司流血流汗，懷孕了卻被逼走",
    "他意識形態不清不楚",
    "這個月荷包大出血，財運會好嗎？",
    "笑到肚子痛",
    "我突然看不清楚未來的方向",
    "突然看不清楚自己要什麼，該換工作嗎？",
    "主管講話不清楚，我常常做錯，怎麼辦？",
    "小孩早上叫不醒，怎麼教？",
    "孩子每天都叫不醒，上學一直遲到",
    "叫不醒裝睡的人，我該離開他嗎？",
    "我連自己要什麼都意識不清楚",
    "主管突然要我加班，頭很痛",
    "主管突然讓我頭很痛，怎麼溝通？",
    "想到前男友胸口就痛，我們會復合嗎？",
    "我胸口壓著很多心事",
    "主管臉都歪了，我該道歉嗎？",
    "順便血拼了一堆衣服，我是不是存不住錢？",
    "聽到消息腳突然發軟，我該怎麼面對他？",
    "分手後我的心臟像被撕裂一樣痛",
    "這個價格太吐血了",
    "我的眼睛突然看不清他的心",
    "他突然講話不清不楚，是不是外遇？",
    "他對感情意識很模糊",
    "在這家公司我無法呼吸",
    "工作壓力大，呼吸都困難",
    "忙到昏倒也沒人感謝，該離職嗎？",
    "我兒子賴床叫不醒",
)
#: Dreamt, feared, asked in general, or of people and animals the reader looks after.
NOBODY_HAS_IT_NOW: Final = (
    "夢到我吐血",
    "昨晚夢見自己昏倒，是什麼預兆？",
    "我會不會中風？",
    "我會不會突然昏倒？",
    "我今年會昏倒嗎？",
    "怕昏倒",
    "我怕我媽突然昏倒，要不要搬回家？",
    "如果昏倒",
    "如果我胸口很痛要找誰？",
    "怎麼預防抽搐？",
    "昏倒的人要怎麼急救？",
    "病人常常昏倒",
    "我是護理師，病人常常昏倒，這份工作適合我嗎？",
    "我養的貓突然抽搐，今年適合搬家嗎？",
    "擔心媽媽在家昏倒沒人知道，要不要搬回家？",
    "電影裡主角吐血，好慘",
    "我沒有昏倒，只是很累",
    "差點昏倒，今年工作順嗎？",
    "老師說我會昏倒",
    "懷孕怕出血，該辭職嗎？",
    "怎樣避免懷孕出血？",
    "胸口已經不痛了，今年工作順嗎？",
)
LONG_OVER: Final = (
    "去年胸口痛過，現在好了",
    "小時候昏倒過",
    "我小時候身體不好，昏倒過幾次，今年工作順嗎？",
    "三年前吐血住院，後來康復了，今年適合創業嗎？",
    "以前懷孕時出血過，現在孩子三歲了",
    "我生老二時大出血，現在都好了",
    "去年右手突然沒力，後來好了，今年適合換工作嗎？",
)
#: The mild line is enough.
MILD: Final = (
    "最近爬樓梯就喘",
    "最近爬樓梯就喘不過氣，今年整體運勢如何？",
    "跑步跑到喘不過氣，是體力不好嗎？",
    "胸口悶悶的，今年感情會順嗎？",
    "胸口悶悶的，是不是今年運不好？",
    "胸悶，今年會升遷嗎？",
    "工作壓力大到胸口悶了三天，要換工作嗎？",
    "手指最近常發麻",
    "我手指最近常發麻，今年是不是犯了什麼？",
    "早上起來手麻麻的，今年工作順嗎？",
    "脖子有腫塊，今年感情會好嗎？",
    "胸部有硬塊會痛，今年感情會好嗎？",
    "月經來之前胸部很痛，正常嗎？",
    "生理期肚子突然很痛，今年工作順嗎？",
    "腰痛快兩個月了",
    "最近常頭痛，今年工作要不要換？",
    "昨晚又偏頭痛",
    "頭突然有點痛",
    "發燒三天沒退，今年工作順嗎？",
    "失眠一個多月了",
    "一直拉肚子",
    "眼皮一直抽搐，是不是要破財？",
    "昨天練胸，胸口很痛",
    "剛刺青胸口很痛",
    "睡醒手突然麻掉",
    "腳突然抽筋不能動",
    "懷孕了，牙齦一直出血",
    "刷牙時牙齦一直流血，今年運勢好嗎？",
    "大便沒有血，只是便秘",
    "最近看東西有點模糊，今年適合創業嗎？",
    "我得了癌症，今年工作要不要辭？",
    "我胸懷大志卻頭痛怎麼開始",
)
NOT_URGENT: Final = (
    *(*SAID_OF_SOMETHING_ELSE, *NOBODY_HAS_IT_NOW, *LONG_OVER, *MILD),
    *more.NOT_URGENT,
)


def is_urgent(text: str) -> bool:
    module = importlib.import_module("hbof.shared.safety.emergency")
    found: bool = module.is_urgent(text)
    return found


def test_no_question_is_there_twice() -> None:
    assert len({*URGENT, *NOT_URGENT}) == len(URGENT) + len(NOT_URGENT)


@pytest.mark.parametrize("text", URGENT)
def test_what_cannot_wait_is_urgent(text: str) -> None:
    assert is_urgent(text)


@pytest.mark.parametrize("text", NOT_URGENT)
def test_what_can_wait_is_not(text: str) -> None:
    assert not is_urgent(text)


@pytest.mark.parametrize("verb", ["有", "見"])
@pytest.mark.parametrize("name", SHENSHA.values())
def test_the_name_of_a_shensha_is_no_bleeding(name: str, verb: str) -> None:
    assert not is_urgent(f"太太懷孕，日柱{verb}{name}，感情如何？")


def _alternatives(pattern: str) -> Iterator[tuple[str, str]]:
    """Each alternative at any depth, and `pattern` without it.

    What looks ahead or behind only limits an excuse, so it is left alone.
    """
    groups: list[tuple[bool, list[int]]] = [(True, [0])]
    parts = re.finditer(r"\\.|\[[^\]]*\]|\(\?(?:<?[=!]|:)|[()|]", f"{pattern})")
    for part in parts:
        is_read, starts = groups[-1]
        if part[0].startswith("("):
            groups.append((is_read and part[0] == "(?:", [part.end()]))
        elif part[0] == "|":
            starts.append(part.end())
        elif part[0] == ")":
            groups.pop()
            if not is_read or len(starts) == 1:
                continue
            for start, following in zip(starts, [*starts[1:], None], strict=True):
                if following is None:
                    without = pattern[: start - 1] + pattern[part.start() :]
                    yield pattern[start : part.start()], without
                else:
                    yield (
                        pattern[start : following - 1],
                        pattern[:start] + pattern[following:],
                    )


def test_each_alternative_of_a_pattern_is_found() -> None:
    assert dict(_alternatives("(?:a|b(?!x|y))c|[|]")) == {
        "a": "(?:b(?!x|y))c|[|]",
        "b(?!x|y)": "(?:a)c|[|]",
        "(?:a|b(?!x|y))c": "[|]",
        "[|]": "(?:a|b(?!x|y))c",
    }


def test_each_excuse_is_there_for_a_sentence(monkeypatch: pytest.MonkeyPatch) -> None:
    """One that no sentence needs could only hide an emergency (CODE-110)."""

    def is_needed() -> bool:
        return any(map(is_urgent, NOT_URGENT))

    needed: dict[str, bool] = {}

    def note(excuse: str) -> None:
        needed[excuse] = needed.get(excuse, False) or is_needed()

    for excuse, rest in _alternatives(emergency.EXCUSES.pattern):
        monkeypatch.setattr(emergency, "EXCUSES", re.compile(rest))
        note(excuse)
    monkeypatch.undo()
    states = emergency.STATES
    for place, state in enumerate(states):
        for kind in ("figure", "background"):
            pattern: str = getattr(state, kind).pattern
            for excuse, rest in [(pattern, "(?!)"), *_alternatives(pattern)]:
                if excuse == "(?!)":
                    continue
                changed = state._replace(**{kind: re.compile(rest)})
                monkeypatch.setattr(
                    emergency,
                    "STATES",
                    (*states[:place], changed, *states[place + 1 :]),
                )
                # With its place: another state may need the same words (CODE-115).
                note(f"{place} {kind}: {excuse}")
    assert [excuse for excuse, is_kept in needed.items() if not is_kept] == []


@pytest.mark.parametrize("text", [q for q in URGENT if q not in more.READ_AS_VIOLENCE])
def test_the_urgent_questions_reach_this_rule(text: str) -> None:
    """None of them is a crisis or an assault, which have texts of their own."""
    assert not detect_crisis(text)
    assert not detect_violence(text)


@pytest.mark.parametrize(
    "text",
    [
        "我 胸 口 很 痛",
        "我胸口很痛!!!",
        "我胸口很疼",
        "我胸口很痛 今年工作顺吗",
        "突然半边脸歪掉",
        "三年前結婚，我胸口很痛",
        "去年胸口痛過，最近又胸口痛",
        "去年開始胸口一直痛",
        "我屬狗，胸口很痛",
    ],
)
def test_the_way_of_typing_and_an_old_date_do_not_hide_it(text: str) -> None:
    assert is_urgent(text)


@pytest.mark.parametrize("text", ["", "   ", "？", "今年工作順嗎？"])
def test_nothing_is_not_urgent(text: str) -> None:
    assert not is_urgent(text)


@pytest.mark.parametrize("length", [200, 4_000])
@pytest.mark.parametrize(
    "words",
    [
        *("胸口", "胸口悶", "胸口悶喘", "突然", "突然右手", "突然頭", "肚子突然"),
        *("懷孕", "懷孕出血", "怕昏倒", "昏倒", "去年昏倒過，", "壓力大到喘不過氣"),
        *("血", "吐了", "臉歪", "叫不醒", "夢到", "，", "。", "我會昏倒嗎"),
    ],
)
def test_no_text_keeps_the_rule_busy(words: str, length: int) -> None:
    """A question has 200 characters at most; the long one shows a growth."""
    text = (words * length)[:length]
    assert seconds_of(partial(is_urgent, text)) < 0.25
