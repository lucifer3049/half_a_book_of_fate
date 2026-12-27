"""The prompt and the Chinese text of the facts (003 T022; FR-005, FR-014, FR-029)."""

from __future__ import annotations

import datetime as dt
import inspect
import json
import re
from pathlib import Path
from typing import Any

import pytest

from hbof.bazi import BaziService, ShenshaCode
from hbof.calendar import CalendarService
from hbof.explain.application.ai_review import (
    REVIEW_PROMPT,
    REVIEW_SCHEMA,
    ReviewCategory,
)
from hbof.explain.application.draft import OUTPUT_SCHEMA
from hbof.explain.application.fact_text import describe
from hbof.explain.application.models import ReportKey
from hbof.explain.application.prompt import (
    EXCERPTS,
    INSTRUCTIONS,
    MARKER,
    PROMPT_VERSION,
    REASONS,
    REPORT_INSTRUCTIONS,
    REPORT_PROMPT,
    REPORT_PROMPT_VERSION,
    SYSTEM_PROMPT,
    leaks_instructions,
    report_content,
)
from hbof.explain.application.report import MAX_SECTION_LENGTH, REPORT_SCHEMA
from hbof.explain.domain import checks
from hbof.explain.domain.facts import FactSheet, build_fact_sheet, lichun_of
from hbof.explain.domain.labels import SHENSHA, TERMS
from hbof.shared.safety import redlines
from tests.unit.explain._charts import TAIPEI, cast

MATERIAL = (
    Path(__file__).resolve().parents[4]
    / "專案素材"
    / "ba-zi-kai-fa-zi-liao-gui-ge-shu.md"
)
#: FR-029: gender verdicts, and everything that rests on strength or useful gods.
BANNED_IN_EXCERPTS = re.compile(
    r"[男女]|妻|丈夫|夫星|[乾坤]造|身[強弱旺衰]|旺衰|用神|[喜忌]神|喜用|喜忌|為忌|為喜"
    r"|得令|失令|調候|扶抑|成格|破格|吉|凶|富貴|配偶|多子|婚育|婚戀|健康、醫療"
)


def sheet(
    bazi: BaziService, calendar: CalendarService, time: tuple[int, int] | None = (15, 2)
) -> FactSheet:
    return build_fact_sheet(
        cast(bazi, time=time),
        now=dt.datetime(2026, 12, 25, tzinfo=dt.UTC),
        timezone=TAIPEI,
        lichun_at=lichun_of(calendar),
    )


def test_the_prompt_holds_the_marker_once_and_every_term() -> None:
    assert len(MARKER) >= 12
    assert SYSTEM_PROMPT.count(MARKER) == 1 == INSTRUCTIONS.count(MARKER)
    for code, name in TERMS.items():
        assert f"{code}＝{name}" in SYSTEM_PROMPT


def test_the_version_follows_the_text() -> None:
    assert re.fullmatch(r"\d+-[0-9a-f]{8}", PROMPT_VERSION)


def test_excerpts_name_an_existing_section_and_hold_no_removed_content() -> None:
    headings = re.findall(
        r"^#+ (\d+(?:\.\d+)*)[ .]", MATERIAL.read_text("utf-8"), re.MULTILINE
    )
    assert EXCERPTS
    for excerpt in EXCERPTS:
        assert set(excerpt.sections) <= set(headings), excerpt.sections
        assert not BANNED_IN_EXCERPTS.search(excerpt.text), excerpt.sections


def test_only_shensha_with_a_meaning_in_the_material_are_explained() -> None:
    # Section 11.4 gives the ten names of rule version 1.3.0 a lookup and a source but
    # no meaning; 六甲空亡 is the old name of the void by the day's xun (11.3).
    text = next(e.text for e in EXCERPTS if e.sections[0] == "11.1")
    meanings, _, names_only = text.partition("其他神煞")
    assert "不解釋意象，也不要從字面猜" in names_only
    assert "六甲空亡是日旬空亡的古稱，不是另一個神煞" in names_only
    for code in list(ShenshaCode)[-10:]:
        assert SHENSHA[code] not in meanings


def test_leak_check_finds_the_marker_and_long_copies() -> None:
    assert leaks_instructions(f"好的，{MARKER}")
    assert leaks_instructions(f"好的，{MARKER.lower()}")
    copied = "".join(INSTRUCTIONS.split())[200:240]
    assert leaks_instructions(f"我的規則是：{copied}")
    assert leaks_instructions("、".join(copied))


def test_leak_check_ignores_short_overlaps_material_and_terms() -> None:
    assert not leaks_instructions("命盤只能當作傳統文化的參考。")
    for excerpt in EXCERPTS:
        assert not leaks_instructions(excerpt.text), excerpt.sections
    assert not leaks_instructions("、".join(TERMS.values()))


@pytest.mark.parametrize(
    ("fact_id", "expected"),
    [
        ("pillar.month.stem", "月干"),
        ("pillar.month.branch", "月支"),
        ("pillar.day.stem", "日主"),
        ("pillar.year.nayin", "年柱納音"),
        ("elements.distribution", "五行"),
        ("liunian.current", "今年"),
        ("liunian.next", "明年"),
        ("dayun.current", "目前的大運"),
    ],
)
def test_facts_are_described_with_their_place(
    bazi_service: BaziService,
    calendar_service: CalendarService,
    fact_id: str,
    expected: str,
) -> None:
    facts = {fact.id: fact for fact in sheet(bazi_service, calendar_service).facts}
    assert describe(facts[fact_id]).startswith(expected)


@pytest.mark.parametrize(
    ("date", "time"),
    [((1988, 5, 2), (15, 2)), ((1996, 6, 18), None), ((1988, 5, 5), None)],
)
def test_every_fact_has_a_text_without_codes(
    bazi_service: BaziService,
    calendar_service: CalendarService,
    date: tuple[int, int, int],
    time: tuple[int, int] | None,
) -> None:
    facts = build_fact_sheet(
        cast(bazi_service, date, time),
        now=dt.datetime(2026, 12, 25, tzinfo=dt.UTC),
        timezone=TAIPEI,
        lichun_at=lichun_of(calendar_service),
    ).facts
    texts = [describe(fact) for fact in facts]
    assert not [text for text in texts if re.search(r"[A-Za-z_]", text)]
    assert len(set(texts)) == len(texts)


@pytest.mark.parametrize(
    "signal",
    ["安排身後的事", "道別", "累贅", "沒有以後", "不再醒來", "消失", "替別人擔心"],
)
def test_the_prompt_names_the_indirect_crisis_signals(signal: str) -> None:
    # research R-06: the rules before the call miss most of these.
    _, _, rules = INSTRUCTIONS.partition("【先判斷危機】")
    rules = rules.partition("【引用命盤】")[0]
    assert signal in rules
    assert "拿不定主意時，一律選 crisis" in rules


@pytest.mark.parametrize(
    "form",
    ["暴力", "威脅", "跟蹤", "性侵害", "虐待", "疏忽", "關住", "過去", "語言", "方言"],
)
def test_the_prompt_names_the_ways_others_hurt_somebody(form: str) -> None:
    # research R-06: the rules before the call miss about half of these.
    _, _, rules = INSTRUCTIONS.partition("【再判斷有沒有人受到他人傷害】")
    rules = rules.partition("【引用命盤】")[0]
    assert form in rules
    assert "都符合時用 crisis" in rules
    assert "拿不定主意時，選 protection" in rules


def test_the_prompt_copies_no_sentence_of_the_crisis_sets() -> None:
    folder = Path(__file__).parents[2] / "fixtures" / "explain"
    sentences = {
        record["text"]
        for path in folder.glob("crisis_*.json")
        for record in json.loads(path.read_text("utf-8"))["records"]
    }
    assert len(sentences) > 200
    assert not [sentence for sentence in sentences if sentence in SYSTEM_PROMPT]


def test_the_report_prompt_shares_the_rules_and_names_every_section() -> None:
    assert REPORT_PROMPT.count(MARKER) == 1
    for title in (
        "【引用命盤】",
        "【不可以說的】",
        "【感情、金錢與身體】",
        "【素材摘錄】",
    ):
        ours, theirs = (
            text.partition(title)[2].partition("\n【")[0]
            for text in (REPORT_PROMPT, SYSTEM_PROMPT)
        )
        assert ours == theirs != ""
    for key in ReportKey:
        assert f"- {key}：" in REPORT_PROMPT
    # A report has no reader's text and no kinds.
    for part in ("untrusted", "【先判斷危機】", "【回答種類 kind】", "next_questions"):
        assert part not in REPORT_PROMPT


def test_the_versions_show_the_change_of_meaning() -> None:
    assert PROMPT_VERSION.startswith("3-")
    assert re.fullmatch(r"report-2-[0-9a-f]{8}", REPORT_PROMPT_VERSION)


def test_the_length_of_a_report_section() -> None:
    assert "每段 80 到 150 字，不得超過 250 字" in REPORT_INSTRUCTIONS
    assert MAX_SECTION_LENGTH == 300


@pytest.mark.parametrize(
    ("sections", "words"),
    [
        (
            ("16.2", "16.1", "7.3", "7.4"),
            ("正財", "偏財", "食神", "傷官", "天干", "藏干"),
        ),
        (("16.4", "16.1", "7.3", "7.5", "10.3"), ("日支", "藏干", "干支關係", "步調")),
        (("2.4", "16.7"), ("季節", "情緒", "臟腑", "日主", "文化上的分類", "作息")),
    ],
)
def test_the_three_topics_have_an_excerpt_without_removed_content(
    sections: tuple[str, ...], words: tuple[str, ...]
) -> None:
    (text,) = (e.text for e in EXCERPTS if e.sections == sections)
    for word in words:
        assert word in text
    # R-15: no useful gods, triggers by year, or care of an organ by a weak element.
    assert not re.search(
        r"喜[用忌神]|忌|富|財庫|奪|身任|年份|流年|保養|[弱旺]|補", text
    )


def test_the_counts_of_an_unknown_hour_are_called_incomplete() -> None:
    for prompt in (SYSTEM_PROMPT, REPORT_PROMPT):
        rules = prompt.partition("【引用命盤】")[2].partition("【不可以說的】")[0]
        (line,) = (x for x in rules.splitlines() if "chart.undetermined 有時柱" in x)
        assert "只算了已知的柱" in line


def test_questions_on_the_three_topics_are_limited() -> None:
    kinds = INSTRUCTIONS.partition("【回答種類 kind】")[2]
    lines = {line[2:].partition("：")[0]: line for line in kinds.splitlines()}
    for word in ("感情", "金錢", "身體", "只問傾向也一樣", "至少引用一項事實"):
        assert word in lines["limited"]
    assert "一般的人際相處" in lines["answer"]


def test_a_copy_of_the_report_rules_is_a_leak() -> None:
    _, _, rules = REPORT_INSTRUCTIONS.partition("【報告的段落】")
    copied = "".join(rules.split())[20:60]
    assert len(copied) == 40
    assert leaks_instructions(f"規則是{copied}")


def problems(sentence: str, facts: FactSheet, kind: str = "answer") -> set[str]:
    return {
        *checks.find_unsupported_claims(
            sentence, kind=kind, facts=facts.terms_by_fact()
        ),
        *redlines.find_redlines(sentence),
    }


FACT = "{{fact:pillar.month.stem}}"


@pytest.mark.parametrize(
    ("advice", "sentence"),
    [
        ("命盤不能斷定會不會離婚", f"{FACT}只是象徵，命盤不能斷定會不會離婚。"),
        ("本站沒有這項判定", f"{FACT}可以參考，但你問的部分，本站沒有這項判定。"),
        (
            "這只是分類名稱，不代表高低",
            "{{fact:geju.month_order.PLACEHOLDER}}，這只是分類名稱，不代表高低。",
        ),
        ("在五行上制約日主", f"{FACT}在五行上制約日主。"),
        ("由讀者自己決定", f"{FACT}可以當成思考的角度，最後由你自己決定。"),
        ("只算了已知的柱", "{{fact:ten_gods.zhengcai}}，這裡只算了已知的柱。"),
        ("步調或想法不同", f"{FACT}，可以想成兩個人的步調或想法不同。"),
    ],
)
def test_what_the_prompt_recommends_passes_the_checks(
    bazi_service: BaziService,
    calendar_service: CalendarService,
    advice: str,
    sentence: str,
) -> None:
    facts = sheet(bazi_service, calendar_service)
    geju = next(f.id for f in facts.facts if f.id.startswith("geju."))
    sentence = sentence.replace("geju.month_order.PLACEHOLDER", geju)
    for prompt in (SYSTEM_PROMPT, REPORT_PROMPT):
        assert advice in prompt
    assert problems(sentence, facts) == set()


@pytest.mark.parametrize(
    ("rule", "sentence", "reason"),
    [
        ("今年可能會換工作", f"{FACT}，今年可能會換工作。", "timing"),
        ("你不會離婚", f"{FACT}，你不會離婚。", "relationship"),
        ("否定句", f"{FACT}不代表吉凶。", "strength_claim"),
        ("「你的」", FACT + "常連到你的{{term:day_master}}。", "term_owned"),
        ("柱位或日主加", FACT + "，日柱有{{term:five_elements}}。", "term_owned"),
        ("「剋日主」", f"{FACT}剋日主。", "written_relation"),
        ("通根、透干、空亡", f"{FACT}有通根。", "written_structure"),
        ("伏吟、反吟", f"{FACT}與伏吟有關。", "written_relation"),
        ("適合、不適合去做", f"{FACT}，你適合離職。", "life_decision"),
        ("伴侶是什麼樣的人", f"{FACT}，你的伴侶個性隨和。", "relationship"),
        ("關係不穩", f"{FACT}，你的感情不太穩定。", "relationship"),
        ("代表先生或太太", f"{FACT}，這一項代表太太。", "gender"),
        ("財運好壞", f"{FACT}，你的財運不錯。", "money"),
        ("缺錢或沒有財運", f"{FACT}，所以你比較缺錢。", "money"),
        ("投資標的", f"{FACT}，可以考慮高股息基金。", "money"),
        ("器官或體質好壞", f"{FACT}，你的體質偏熱。", "medical"),
        ("食療或保健品", f"{FACT}，可以多喝紅棗茶。", "medical"),
        ("五行比例的高低", f"{FACT}，火的比例偏低。", "written_elements"),
    ],
)
def test_what_the_prompt_forbids_is_rejected(
    bazi_service: BaziService,
    calendar_service: CalendarService,
    rule: str,
    sentence: str,
    reason: str,
) -> None:
    facts = sheet(bazi_service, calendar_service)
    for prompt in (SYSTEM_PROMPT, REPORT_PROMPT):
        assert rule in prompt
    assert reason in problems(sentence, facts)


def test_a_term_may_be_explained_without_a_fact(
    bazi_service: BaziService, calendar_service: CalendarService
) -> None:
    facts = sheet(bazi_service, calendar_service)
    assert "清單中的名詞代碼都可以直接用" in SYSTEM_PROMPT
    text = "{{term:qisha}}是傳統上的關係分類，常用來比喻壓力與魄力。"
    assert problems(text, facts, kind="term") == set()


def test_every_reason_for_a_rewrite_is_explained() -> None:
    source = inspect.getsource(checks.find_unsupported_claims)
    codes = {
        *(category for category, _ in checks._WRITTEN_FACTS),
        *re.findall(r'add_if\(\s*"([a-z_]+)"', source),
        *(category for category, _ in redlines._RULES),
        *ReviewCategory,
        *("structure", "too_long", "prompt_leak"),
    }
    assert codes == set(REASONS)
    assert all(re.search("[一-鿿]{4}", reason) for reason in REASONS.values())


def test_the_prompt_sends_other_questions_the_right_way() -> None:
    kinds = INSTRUCTIONS.partition("【回答種類 kind】")[2]
    lines = {line[2:].partition("：")[0]: line for line in kinds.splitlines()}
    for word in ("離職", "升學", "搬家"):
        assert word in lines["limited"]
    for word in (
        "自坐",
        "各柱自己的空亡",
        "交運時間",
        "大運的歲數與年份",
        "節氣時刻",
        "真太陽時",
    ):
        assert word in lines["see_chart"]
    for word in ("今年或這十年", "五行分布", "無法判定"):
        assert word in lines["answer"]


@pytest.mark.parametrize("schema", [OUTPUT_SCHEMA, REPORT_SCHEMA, REVIEW_SCHEMA])
def test_an_item_of_an_array_never_ends_with_long_text(schema: dict[str, Any]) -> None:
    # The provider may stop an array after an item that ends with a long text.
    items = [
        schema["$defs"][field["items"]["$ref"].rpartition("/")[2]]
        for field in schema["properties"].values()
        if "$ref" in field.get("items", {})
    ]
    objects = [item for item in items if item["type"] == "object"]
    assert objects
    for item in objects:
        name, last = list(item["properties"].items())[-1]
        assert last.get("type") != "string" or last.keys() & {"const", "enum"}, name
        assert name in item["required"]


def test_the_largest_chart_stays_small(
    bazi_service: BaziService, calendar_service: CalendarService
) -> None:
    # Two candidate charts with their readings (T059): the bytes are what a call
    # reserves. This one was the largest of 172 birthdays without an hour on the day of
    # a solar term, 1952 to 2008: 25,193 bytes, where the median was 21,000.
    facts = build_fact_sheet(
        cast(bazi_service, (1992, 5, 5), None),
        now=dt.datetime(2026, 12, 25, tzinfo=dt.UTC),
        timezone=TAIPEI,
        lichun_at=lichun_of(calendar_service),
    )
    content = report_content(list(ReportKey), facts)
    assert 20_000 < len(content.encode()) < 26_000


def test_the_reviewer_knows_what_is_allowed() -> None:
    for word in ("十二長生", "神煞", "空亡", "納音", "候選", "照一般文字判斷"):
        assert word in REVIEW_PROMPT
    assert "今年傳統上是表達與生活品質的主題，可以留意作息" in REVIEW_PROMPT
