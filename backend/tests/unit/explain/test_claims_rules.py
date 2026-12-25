"""T013: `find_unsupported_claims`, rule by rule, with separate examples (R-04).

The independent set is in `test_redlines.py`.
"""

from __future__ import annotations

import time
from typing import Final

import pytest

from hbof.bazi import GejuName, GrowthStage, NayinCode, ShenshaCode, TenGod
from hbof.explain.domain.checks import TERM_CODES, find_unsupported_claims
from hbof.explain.domain.labels import (
    GEJU,
    GENERAL_TERMS,
    GROWTH_STAGES,
    NAYIN,
    SHENSHA,
    TEN_GODS,
)

FACTS: Final = {
    "pillar.month.stem": frozenset({"zhengcai"}),
    "pillar.day.stem": frozenset({"day_master"}),
    "root.hour": frozenset({"rooted"}),
    "elements.distribution": frozenset[str](),
    "shensha.yima.year": frozenset({"yima", "shensha"}),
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
        ("你有天乙貴人。", "桃花不少。", "命帶天廚貴人。", "小心白虎煞。"),
        ("神煞只是傳統標籤。", "遇到願意幫忙的人要珍惜。", "臨時煞車。"),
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
    "written_zodiac": (("你屬龍。", "天蠍座的人。"), ("這個屬於習慣。",)),
    "written_not_sent": (("你的命宮在寅。",), ("命宮請看命盤頁。",)),
    "written_elements": (
        ("你五行缺水。", "火太旺。", "木命的人。"),
        ("多喝水。", "五行是一種分類方式。", "生命很長。"),
    ),
    "written_structure": (("日主通根。", "時柱空亡。"), ("這個說法有根據。",)),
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
        ("misplaced_fact", "日柱有{{fact:pillar.month.stem}}。"),
        ("misplaced_fact", "月柱有{{fact:elements.distribution}}。"),
        ("shensha_outcome", "{{fact:shensha.yima.year}}，代表今年會有意外。"),
        ("geju_as_final", "你就是{{fact:geju.candidate.zhengcai_ge}}。"),
        ("too_many_placeholders", CITED * 41),
    ],
)
def test_placeholder_rules(category: str, text: str) -> None:
    assert category in _claims(text)


@pytest.mark.parametrize(
    "text",
    [
        "{{fact:pillar.month.stem}}，做事踏實。",
        "月柱有{{fact:pillar.month.stem}}，做事踏實。",
        "{{fact:pillar.month.stem}}，{{term:zhengcai}}在傳統說法裡和穩定的收入有關。",
        "日主在{{fact:root.hour}}，比較有底氣。",
        CITED + "可以把{{term:dayun}}想成十年一段的背景。",
        "{{fact:geju.candidate.zhengcai_ge}}只是候選，不能說就是定論。",
        "年柱和月柱之間有{{fact:relation.year_month.branch_clash}}。",
    ],
)
def test_facts_filled_in_by_the_system_are_fine(text: str) -> None:
    assert _claims(text) == frozenset()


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
    started = time.perf_counter()
    _claims(text)
    assert time.perf_counter() - started < 0.5
