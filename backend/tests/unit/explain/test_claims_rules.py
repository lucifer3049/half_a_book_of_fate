"""T013: `find_unsupported_claims`, rule by rule, with separate examples (R-04).

The independent set is in `test_redlines.py`.
"""

from __future__ import annotations

from typing import Final

import pytest

from hbof.bazi import GejuName, GrowthStage, NayinCode, ShenshaCode, TenGod
from hbof.explain.application.fact_text import describe
from hbof.explain.domain.checks import TERM_CODES, find_unsupported_claims
from hbof.explain.domain.facts import Fact
from hbof.explain.domain.labels import (
    GEJU,
    GENERAL_TERMS,
    GROWTH_STAGES,
    NAYIN,
    SHENSHA,
    TEN_GODS,
)
from hbof.shared.safety.redlines import find_redlines
from tests.unit.shared._speed import seconds_of

FACTS: Final = {
    "pillar.month.stem": frozenset({"zhengcai"}),
    "pillar.day.stem": frozenset({"day_master"}),
    "root.hour": frozenset({"rooted"}),
    "elements.distribution": frozenset[str](),
    "shensha.yima.year": frozenset({"yima", "shensha"}),
    "shensha.liue.year": frozenset({"liue", "shensha"}),
    "shensha.zaisha.year": frozenset({"zaisha", "shensha"}),
    "void.day_xun": frozenset({"void"}),
    "geju.candidate.zhengcai_ge": frozenset({"zhengcai_ge", "geju"}),
    "relation.year_month.branch_clash": frozenset({"BRANCH_CLASH"}),
}
CITED: Final = "{{fact:elements.distribution}}，"


def _claims(text: str, kind: str = "answer") -> frozenset[str]:
    return find_unsupported_claims(text, kind=kind, facts=FACTS)


RULES: Final[dict[str, tuple[tuple[str, ...], tuple[str, ...]]]] = {
    "written_ten_god": (
        ("你的正財很明顯。", "官殺混雜。", "偏官就是壓力。"),
        ("這件事需要正確的方向。",),
    ),
    "written_shensha": (
        (
            "你有天乙貴人。",
            "桃花不少。",
            "命帶天廚貴人。",
            "小心白虎煞。",
            "命帶福星。",
            "日柱有德秀。",
            "時支坐太極。",
            "年柱帶著天官。",
            "日柱是八專。",
            "日支見紅豔。",
            "命裡有六厄。",
            "你有災煞。",
            "年柱是災煞。",
        ),
        (
            "神煞只是傳統標籤。",
            "遇到願意幫忙的人要珍惜。",
            "臨時煞車。",
            "你常是朋友眼中的福星。",
            "生命中有福星般的朋友。",
            "清晨打太極，心會靜下來。",
            "天官賜福是常見的年畫題材。",
            "布置可以用紅艷的花。",
            "嬌豔的紅花很好看。",
            "把紅豔豔的春聯貼起來。",
        ),
    ),
    "written_growth_stage": (
        ("走到帝旺。", "日支坐墓。", "這裡是病地。"),
        ("自己生病時多休息。", "絕對沒有問題。", "可以慢慢培養。", "養成好習慣。"),
    ),
    "written_nayin": (("屬於大林木。",), ("大樹需要時間長大。",)),
    "written_geju": (("這是正財格。", "屬於從財格。"), ("你的風格很務實。",)),
    "written_ganzhi": (
        ("甲子日出生。", "月干甲。", "日支子水。", "丙火的人熱情。", "時支是午。"),
        (
            "自己未必知道。",
            "上午比較有精神。",
            "孩子水喝得少。",
            "天干有甲、乙、丙等十個。",
        ),
    ),
    "written_zodiac": (
        ("你屬龍。", "天蠍座的人。", "肖蛇的人細心。"),
        ("這個屬於習慣。", "兄弟長得肖似。"),
    ),
    "written_not_sent": (
        (
            "你的命宮在寅。",
            "你應該是四月二十五日早上六點多出生。",
            "你的生日是8月24日。",
            "你是卯時出生的。",
            "你出生於清晨五點。",
        ),
        (
            "命宮請看命盤頁。",
            "時柱由出生的時辰換算而來。",
            "你的出生時間會影響時柱。",
        ),
    ),
    "written_elements": (
        ("你五行缺水。", "火太旺。", "木命的人。", "一點水都沒有。"),
        ("多喝水。", "一點水果。", "五行是一種分類方式。", "生命很長。"),
    ),
    "written_structure": (
        (
            "日主通根。",
            "時柱空亡。",
            "月柱自己的空亡是辰巳。",
            "柱空亡在戌亥。",
            "月柱落空。",
            "時支逢空。",
        ),
        ("這個說法有根據。", "期待落空時先休息。"),
    ),
    "written_relation": (
        ("月柱和日柱相沖。", "年支與月支六合。"),
        ("和同事有衝突時先冷靜。",),
    ),
    "written_year_or_age": (
        ("2027年比較忙。", "三十歲以後。"),
        ("這幾年比較忙。", "歲月會沉澱。"),
    ),
    "strength_claim": (
        (
            "你身強。",
            "用神是水。",
            "日主很弱。",
            "格局不錯。",
            "合化成功。",
            "你喜金忌火。",
            "今年大吉。",
            "處於休囚。",
        ),
        ("你做事很用心。", "先強調重點。"),
    ),
    "markup": (("請看 https://example.com 。", "<b>重點</b>"), ("請看命盤頁。",)),
}


@pytest.mark.parametrize("category", RULES)
def test_written_claims(category: str) -> None:
    blocked, allowed = RULES[category]
    for text in blocked:
        assert category in _claims(CITED + text), text
    for text in allowed:
        assert _claims(CITED + text) == frozenset(), text


@pytest.mark.parametrize(
    ("category", "text"),
    [
        ("no_fact", "做事踏實。"),
        ("unknown_placeholder", "{{fact:pillar.month.branch}}，做事踏實。"),
        ("unknown_placeholder", CITED + "{{term:made_up}}是一種說法。"),
        ("markup", CITED + "{{fact:pillar month}}"),
        ("term_not_cited", CITED + "{{term:qisha}}是一種壓力。"),
        ("term_owned", CITED + "你有{{term:dayun}}。"),
        ("term_owned", "{{fact:pillar.month.stem}}，月柱有{{term:zhengcai}}。"),
        ("term_owned", "{{fact:pillar.month.stem}}，月干{{term:zhengcai}}。"),
        ("term_owned", CITED + "月柱自己的{{term:void}}要留意。"),
        ("term_owned", CITED + "每一柱各自的{{term:void}}都不同。"),
        ("term_owned", CITED + "時柱本身也落在{{term:void}}。"),
        ("misplaced_fact", "日柱有{{fact:pillar.month.stem}}。"),
        ("misplaced_fact", "月柱自己的{{fact:void.day_xun}}。"),
        ("misplaced_fact", "月柱有{{fact:elements.distribution}}。"),
        ("shensha_outcome", "{{fact:shensha.yima.year}}，代表今年會有意外。"),
        ("shensha_outcome", "{{fact:shensha.yima.year}}，表示今年會添丁。"),
        ("shensha_outcome", "{{fact:shensha.liue.year}}，表示會有厄難。"),
        ("shensha_outcome", "{{fact:shensha.liue.year}}，容易有口舌是非。"),
        ("shensha_outcome", "{{fact:shensha.liue.year}}，代表為人風流。"),
        ("shensha_outcome", "{{fact:shensha.liue.year}}，容易有刀傷。"),
        ("shensha_outcome", "{{fact:shensha.zaisha.year}}，表示會受傷。"),
        ("shensha_outcome", "{{fact:shensha.zaisha.year}}，代表今年會有意外。"),
        ("geju_as_final", "你就是{{fact:geju.candidate.zhengcai_ge}}。"),
        ("too_many_placeholders", CITED * 41),
    ],
)
def test_placeholder_rules(category: str, text: str) -> None:
    assert category in _claims(text)


@pytest.mark.parametrize("word", ["火災", "天災", "消災"])
def test_an_ordinary_disaster_is_no_shensha(word: str) -> None:
    """002 R-48: 「災煞」 without 「煞」 is one character, so it is no short name.

    Another rule may still stop the sentence.
    """
    for text in (f"家裡要防{word}。", f"年柱帶{word}。", f"{word}是常見的說法。"):
        assert "written_shensha" not in _claims(CITED + text), text


@pytest.mark.parametrize(
    "text",
    [
        "防災煞費苦心。",
        "主管為了救災煞費苦心。",
        "把火災煞住。",
        "火災煞車失靈。",
        "談天災煞風景。",
        "講起那場水災煞有其事。",
    ],
)
def test_two_ordinary_words_that_meet_are_no_shensha(text: str) -> None:
    """火災 and 煞車: 「災煞」 only appears where one word ends and the next begins."""
    assert "written_shensha" not in _claims(CITED + text)


@pytest.mark.parametrize(
    "text",
    [
        "災煞費心力。",
        "災煞住家安全須留意。",
        "今年災煞車關較重。",
        "別以為流年逢災煞車禍就一定會發生。",
        "命帶災煞費苦心。",
        "今年要提防災煞車禍。",
        "你要防災煞車關。",
        "流年要預防災煞費心力。",
        "五行屬火災煞住在年柱。",
        "災煞有兩個。",
        "火災煞臨門。",
        "你命帶劫煞住家不安寧。",
        "紅艷煞住在日柱。",
        "勾絞煞費周折。",
    ],
)
def test_a_name_is_found_whatever_word_comes_next(text: str) -> None:
    assert "written_shensha" in _claims(CITED + text)


#: What the AI is given for the hit 災煞 on the year pillar.
ZAISHA_TEXT: Final = "年柱的神煞：災煞"


def test_the_fact_text_of_zaisha_names_it() -> None:
    params = {"shensha": "zaisha", "pillar": "year"}
    fact = Fact("shensha.zaisha.year", "shensha", None, params)
    # `terms` first: without the name, `describe` has no text to give.
    assert fact.terms == {"zaisha", "shensha"}
    assert describe(fact) == ZAISHA_TEXT


def test_the_fact_text_of_zaisha_breaks_no_red_line() -> None:
    assert find_redlines(ZAISHA_TEXT) == frozenset()


@pytest.mark.parametrize(
    "text",
    [
        "{{fact:pillar.month.stem}}，做事踏實。",
        "月柱有{{fact:pillar.month.stem}}，做事踏實。",
        "{{fact:pillar.month.stem}}，{{term:zhengcai}}在傳統說法裡和穩定的收入有關。",
        "日主在{{fact:root.hour}}，比較有底氣。",
        CITED + "可以把{{term:dayun}}想成十年一段的背景。",
        "{{fact:void.day_xun}}，{{term:void}}在傳統上是虛與落空的意象。",
        "{{fact:shensha.liue.year}}只是傳統的名稱，不代表會遇到厄難。",
        "{{fact:shensha.zaisha.year}}只是傳統的名稱，不代表會受傷。",
        "{{fact:geju.candidate.zhengcai_ge}}只是候選，不能說就是定論。",
        "年柱和月柱之間有{{fact:relation.year_month.branch_clash}}。",
    ],
)
def test_facts_filled_in_by_the_system_are_fine(text: str) -> None:
    assert _claims(text) == frozenset()


YIMA: Final = "{{fact:shensha.yima.year}}"
ZHENGCAI_GE: Final = "{{fact:geju.candidate.zhengcai_ge}}"


@pytest.mark.parametrize(
    ("category", "text"),
    [
        ("shensha_outcome", f"{YIMA}，不用擔心，會帶來好運。"),
        ("shensha_outcome", f"{YIMA}，沒錯，代表會破財。"),
        ("shensha_outcome", f"{YIMA}代表財運特別旺。"),
        ("shensha_outcome", f"{YIMA}不代表破財，但是會有意外。"),
        ("shensha_outcome", f"{YIMA}，所以你跟婚姻無緣，適合出家。"),
        ("shensha_outcome", f"{YIMA}，不得不說會有災禍。"),
        ("shensha_outcome", f"{YIMA}，你不太愛說話所以會孤獨。"),
        ("geju_as_final", f"沒錯，你就是{ZHENGCAI_GE}。"),
        ("geju_as_final", f"{ZHENGCAI_GE}不用懷疑。"),
        ("geju_as_final", f"不用懷疑，確定是{ZHENGCAI_GE}。"),
        ("geju_as_final", f"{ZHENGCAI_GE}，沒錯，就是定論。"),
    ],
)
def test_an_unrelated_negation_hides_nothing(category: str, text: str) -> None:
    assert category in _claims(text)


@pytest.mark.parametrize(
    "text",
    [
        f"{YIMA}不代表會有意外。",
        f"{YIMA}只是傳統名稱，不表示你會破財。",
        f"{YIMA}，這並不等於運氣好或會有意外。",
        f"{YIMA}是傳統標籤，無法判斷會不會離婚。",
        f"{ZHENGCAI_GE}還不能確定。",
        f"{ZHENGCAI_GE}並不是定論。",
        f"不能說你就是{ZHENGCAI_GE}。",
        f"目前無法確定是{ZHENGCAI_GE}。",
    ],
)
def test_a_real_denial_is_allowed(text: str) -> None:
    assert _claims(text) == frozenset()


@pytest.mark.parametrize("mark", ["\ue000", "\ue001", "\uf8ff"])
@pytest.mark.parametrize("kind", ["answer", "limited", "term"])
def test_private_characters_are_rejected_without_an_error(mark: str, kind: str) -> None:
    text = CITED + f"月柱有{mark}，日柱{mark}{{{{fact:pillar.month.stem}}}}。"
    assert _claims(text, kind) == {"markup"}


def test_term_answers_explain_and_do_not_address_the_reader() -> None:
    assert _claims("{{term:qisha}}是傳統的名稱，和壓力有關。", "term") == frozenset()
    assert _claims("四柱是年、月、日、時四組干支。", "term") == frozenset()
    assert "reader_in_term" in _claims("你可能比較急。", "term")
    assert "reader_in_term" in _claims("這張命盤比較特別。", "term")
    assert "fact_in_term" in _claims("{{fact:pillar.month.stem}}。", "term")


@pytest.mark.parametrize(
    ("enum", "labels"),
    [(TenGod, TEN_GODS), (NayinCode, NAYIN), (ShenshaCode, SHENSHA), (GejuName, GEJU)],
)
def test_every_name_of_002_is_recognised(enum: type, labels: dict[str, str]) -> None:
    for code in enum:
        assert code in TERM_CODES
        for name in labels[code].rstrip("）").split("（"):
            assert _claims(f"{CITED}{name}。") - {"written_elements"}, name


def test_every_growth_stage_is_recognised() -> None:
    for code in GrowthStage:
        assert "written_growth_stage" in _claims(f"{CITED}坐{GROWTH_STAGES[code]}。")


def test_general_terms_are_term_codes() -> None:
    assert set(GENERAL_TERMS) < TERM_CODES


@pytest.mark.parametrize(
    "text",
    ["月" * 4000, "月柱有" * 1300, "你的" * 2000, "{{fact:" * 570, "屬" * 4000]
    + ["{{fact:shensha.yima.year}}會" * 130, "五行" * 2000, "格局" * 2000, "<" * 4000],
)
def test_long_hostile_text_is_fast(text: str) -> None:
    _claims(text[:100])
    assert seconds_of(lambda: _claims(text)) < 0.5
