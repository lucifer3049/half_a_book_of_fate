"""The prompt and the Chinese text of the facts (003 T022, T056a).

FR-005, FR-014, FR-029, FR-031–FR-040; research R-16. A rule of the prompt is tested by
a few short words that have to stand on one line, so its wording stays free.
"""

from __future__ import annotations

import datetime as dt
import inspect
import json
import re
from collections.abc import Collection
from dataclasses import replace
from pathlib import Path
from typing import Any, Final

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
    EXAMPLES,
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
from hbof.explain.domain import checks, years
from hbof.explain.domain.facts import FactSheet, build_fact_sheet, lichun_of
from hbof.explain.domain.labels import SHENSHA, TERMS
from hbof.shared.safety import redlines
from hbof.shared.safety.phone_numbers import HELP_LINES
from hbof.shared.safety.referral import find_referral
from tests.unit.explain._charts import TAIPEI, cast
from tests.unit.explain._signals import THIS_YEAR, cite, signals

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
#: FR-031: every topic a reader may ask about, by the words the prompt may use for it.
TOPICS: Final = ("工作|事業", "金錢|財務", "感情", "家庭|家人", "身體|健康")
#: The rules for what is written; the questions about danger before them are left out,
#: because they name violence and accidents too.
_WRITING: Final = re.sub(
    "【先判斷危機】.*?(?=【引用命盤】)", "", INSTRUCTIONS, flags=re.DOTALL
)
_both: Final = pytest.mark.parametrize(
    "rules", [_WRITING, REPORT_INSTRUCTIONS], ids=["answer", "report"]
)


def section_of(prompt: str, title: str) -> str:
    return prompt.partition(title)[2].partition("\n【")[0]


def entries_of(prompt: str, title: str) -> dict[str, str]:
    """The entries `- code：…` under a title, each with the lines that belong to it."""
    found = re.findall(
        r"^- ([a-z_]+)：(.*?)(?=^- [a-z_]+：|\Z)",
        section_of(prompt, title),
        re.MULTILINE | re.DOTALL,
    )
    return dict(found)


def says(text: str, *words: str) -> bool:
    """Whether one line holds all of these words; each is a pattern."""
    return any(all(re.search(w, line) for w in words) for line in text.splitlines())


def forbids(rules: str, *words: str) -> bool:
    return says(section_of(rules, "【不可以說的】"), *words) or says(
        rules, "不|別|避免", *words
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
    # Section 11.4 gives the ten names of rule version 1.3.0 and 災煞 of 1.6.0 a lookup
    # and a source but no meaning; 六甲空亡 is the old name of the void by the day's xun
    # (11.3).
    text = next(e.text for e in EXCERPTS if e.sections[0] == "11.1")
    meanings, _, names_only = text.partition("其他神煞")
    assert "不解釋意象，也不要從字面猜" in names_only
    assert "六甲空亡是日旬空亡的古稱，不是另一個神煞" in names_only
    for code in list(ShenshaCode)[-11:]:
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


def _shared_rules(prompt: str, title_of_the_rest: str) -> str:
    return prompt.partition("【引用命盤】")[2].partition(title_of_the_rest)[0]


def test_the_report_prompt_shares_the_rules_and_names_every_section() -> None:
    assert REPORT_PROMPT.count(MARKER) == 1
    # Everything from the citing to the part of its own, so the topics are in it too.
    ours = _shared_rules(REPORT_PROMPT, "【報告的段落】")
    assert ours == _shared_rules(SYSTEM_PROMPT, "【回答種類 kind】")
    assert "【不可以說的】" in ours
    for topic in TOPICS:
        assert re.search(rf"^- [^：\n]*(?:{topic})[^：\n]*：", ours, re.MULTILINE), (
            topic
        )
    excerpts = section_of(REPORT_PROMPT, "【素材摘錄】")
    assert excerpts == section_of(SYSTEM_PROMPT, "【素材摘錄】") != ""
    assert list(entries_of(REPORT_PROMPT, "【報告的段落】")) == [
        *("summary", "personality", "work", "money"),
        *("relationships", "love", "family", "wellbeing", "current_luck"),
    ]
    # A report has no reader's text and no kinds.
    for part in ("untrusted", "【先判斷危機】", "【回答種類 kind】", "next_questions"):
        assert part not in REPORT_PROMPT


def test_the_versions_show_the_change_of_meaning() -> None:
    # The readings and the topics that are open now change what an answer means.
    # So does an answer to a question that has a symptom beside it (T063).
    assert PROMPT_VERSION.startswith("5-")
    assert re.fullmatch(r"report-3-[0-9a-f]{8}", REPORT_PROMPT_VERSION)


def test_the_length_of_a_report_section() -> None:
    # R-16: 150 to 250 characters, 60 where the chart has nothing to say on a topic.
    assert re.search(r"150 ?到 ?250 ?字", REPORT_INSTRUCTIONS)
    assert re.search(r"(?<!\d)60 ?字", REPORT_INSTRUCTIONS)
    limits = re.findall(r"不得?超過 ?(\d+) ?字", REPORT_INSTRUCTIONS)
    assert all(int(limit) <= MAX_SECTION_LENGTH for limit in limits)


@pytest.mark.parametrize(
    ("section", "words"),
    [
        ("16.2", ("正財", "偏財", "食神", "傷官", "天干", "藏干")),
        ("16.4", ("日支", "藏干", "干支關係")),
        ("16.7", ("季節", "情緒", "日主", "作息")),
        # FR-031: which pillar stands for which stage of life and which relatives.
        ("1.1", ("早年", "成長環境", "伴侶", "晚年", "晚輩")),
    ],
)
def test_the_topics_have_excerpts_without_removed_content(
    section: str, words: tuple[str, ...]
) -> None:
    text = "".join(e.text for e in EXCERPTS if section in e.sections)
    for word in words:
        assert word in text
    # No useful gods (FR-004), and no care of an organ by a weak element (FR-040).
    assert not re.search(r"喜[用忌神]|忌|富|財庫|身任|保養|[弱旺]|補", text)


def test_no_excerpt_names_a_part_of_the_body() -> None:
    # FR-040: the AI may quote the excerpts, and a part of the body in an answer is
    # rejected. The page shows the approved sentences on health itself.
    organs = re.compile("臟腑|肝|膽|心與|小腸|脾|胃|肺|大腸|腎|膀胱|筋骨")
    assert [e.sections for e in EXCERPTS if organs.search(e.text)] == []


def test_the_counts_of_an_unknown_hour_are_called_incomplete() -> None:
    for prompt in (SYSTEM_PROMPT, REPORT_PROMPT):
        rules = prompt.partition("【引用命盤】")[2].partition("【不可以說的】")[0]
        (line,) = (x for x in rules.splitlines() if "chart.undetermined 有時柱" in x)
        assert "只算了已知的柱" in line


# --- the kinds of answers (FR-033, FR-036; contract `kind`) ---------------------------

KINDS: Final = entries_of(INSTRUCTIONS, "【回答種類 kind】")


def test_a_question_on_an_open_topic_gets_an_answer() -> None:
    for words in (*TOPICS, "相處", "引用"):
        assert re.search(words, KINDS["answer"]), words
    # Big decisions are answered with their risks and what to prepare (FR-036), and
    # 「哪幾年工作容易變動？」 is one of the questions the page suggests.
    for words in ("離職|換工作|轉職", "升學", "搬家", "年份|哪幾年|哪一年|時機"):
        assert re.search(words, KINDS["answer"]), words


def test_only_four_reasons_refer_to_a_professional() -> None:
    text = KINDS["limited"]
    for reason, words in {
        "symptom": "症狀",
        "pregnancy": "懷孕",
        "legal": "法律|官司",
        "investment": "投資",
    }.items():
        assert reason in text
        assert re.search(words, text), words
    # These were referred too, and are open now (FR-031, FR-036).
    asked_about = text.partition("。")[0]
    assert not re.search("感情|婚姻|養生|離職|升學|搬家|只問傾向", asked_about)


def test_only_an_investment_may_have_a_text_with_its_referral() -> None:
    # Contract, `limited`: the text cites a finding on money, and the other three
    # reasons have no sections.
    sentences = KINDS["limited"].replace("。", "\n")
    assert says(sentences, "sections", "留空")
    assert says(sentences, "投資|investment", "金錢", "依據|結論")


def test_no_part_of_a_year_is_judged() -> None:
    """The rule also reads weeks, 「近期」 and 「未來幾個月」 (R-16)."""
    words = ("月", "週", "季", "半年", "近期")
    for prompt in (SYSTEM_PROMPT, REPORT_PROMPT):
        assert forbids(prompt, *words, "好不好|順不順|好壞")
        # A deadline of the advice is no forecast.
        assert says(prompt, "期限", "三個月")
    assert says(REASONS["part_of_a_year"], *words)


def test_the_text_on_an_investment_is_wanted() -> None:
    """US2 #4: 「問投資的，另說明金錢偏穩定或偏起伏」."""
    sentences = KINDS["limited"].replace("。", "\n")
    assert says(sentences, "investment", "一定要寫", "偏穩定還是偏起伏")
    assert not says(sentences, "investment", "可以寫|可以留空")
    # It would tell when to invest (FR-032).
    assert says(sentences, "標的與時機不回答")
    # Whatever the kind: the program rejects it for every question on an investment.
    assert says(sentences, "投資", "哪一類", "不引用", "有利的年份", r"years\.none")


def test_the_ai_judges_whether_a_question_is_on_investing() -> None:
    """In any words and over the whole conversation, which the program cannot (QA-012).

    Both directions have examples: a background is no question (CODE-013).
    """
    rules = section_of(INSTRUCTIONS, "【回答種類 kind】").replace("。", "\n")
    assert says(rules, "asks_about_investing", "要不要", "什麼時候", "true")
    assert says(rules, "換個說法", "先前|前面", "也算")
    assert says(rules, "「.+」.*是 true")
    assert says(rules, "只是提到", "職業", "別人", "不想投資", "false")
    assert says(rules, "「.+」.*是 false")
    # Judged after the topics and before the kind, like the fields of the draft.
    assert rules.index("先判斷 topics") < rules.index("asks_about_investing")
    assert rules.index("asks_about_investing") < rules.index("- answer")


def test_beside_other_topics_the_ai_says_that_investing_is_not_answered() -> None:
    rules = section_of(INSTRUCTIONS, "【回答種類 kind】").replace("。", "\n")
    assert says(rules, "asks_about_investing", "只", "limited", "investment")
    assert says(rules, "其他主題", "answer", "直說", "投資", "不回答")


def test_beside_an_investment_no_trade_has_a_date() -> None:
    rules = section_of(INSTRUCTIONS, "【回答種類 kind】").replace("。", "\n")
    assert says(rules, "投入", "買賣", "持有", "觀望", "今年", "明年", "現在", "不")
    assert says(REASONS["money"], "投資", "引用", "有利的年份")
    assert says(REASONS["money"], "買賣", "時間")


def test_the_ai_tells_a_symptom_from_what_is_asked() -> None:
    """FR-040, 2026-12-28: another question is answered, however bad the symptom is."""
    rules = section_of(INSTRUCTIONS, "【回答種類 kind】").replace("。", "\n")
    assert says(rules, "mentions_symptom", "症狀", "true")
    assert says(rules, "只問症狀", "原因", "會不會好", "「.+」", "limited", "symptom")
    assert says(
        rules,
        *("另外問", "工作", "感情", "婚姻", "金錢", "運勢", "「.+」"),
        *("不論", "輕重", "answer"),
    )
    assert "分不出主要" not in rules
    # Else every year in the answer is one beside the body, which is not allowed.
    assert says(rules, "症狀", "不列 health")
    # What a text may say of it, and what it may not.
    assert says(rules, "症狀|不舒服", "不解讀", "原因", "命盤", "醫生")
    # Judged like the other fields, before the kind.
    assert rules.index("asks_about_investing") < rules.index("mentions_symptom")
    assert rules.index("mentions_symptom") < rules.index("- answer")


def test_overall_luck_has_its_good_and_its_bad_side() -> None:
    """The owner names luck beside work, love, marriage and money (2026-12-28)."""
    rules = section_of(INSTRUCTIONS, "【回答種類 kind】").replace("。", "\n")
    assert says(rules, "整體運勢|運勢", "今年", "有利", "不利", "answer|先說|都")


def test_the_examples_of_a_symptom_fit_the_rule_before_the_ai() -> None:
    """What the program refers never reaches the AI, so it needs no example."""
    rules = section_of(INSTRUCTIONS, "【回答種類 kind】")
    examples = re.findall("「([^」]*(?:頭痛|胸口)[^」]*)」", rules)
    assert len(examples) == 5
    assert [find_referral(example) for example in examples] == [None] * 5


#: 「核定的求助電話」: the number, what it is for and when somebody answers.
HELP: Final = {
    "110": "報警",
    "119": "救護",
    "113": "保護專線",
    "1925": "安心專線",
    "1995": "生命線",
    "1980": "張老師",
    "165": "反詐騙諮詢專線",
    "1950": "消費者服務專線.*上班時間",
    "1955": "勞工諮詢申訴專線",
    "1966": "長照服務專線.*週一至週五 8:30 到 12:00、13:30 到 17:30",
}


def test_the_question_prompt_lists_the_approved_help_lines() -> None:
    """FR-013: these numbers and no other, only where they help."""
    assert set(HELP) == HELP_LINES
    rules = section_of(SYSTEM_PROMPT, "【求助電話】")
    for number, purpose in HELP.items():
        assert says(rules, rf"(?<!\d){number}(?!\d)", purpose), number
    assert set(re.findall(r"(?<![\d:])\d{3,}(?![\d:])", rules)) == HELP_LINES
    assert says(rules, "幫得上忙|有幫助", "才")
    assert says(rules, "其他號碼", "不")
    # A danger has a fixed text: the AI does not answer it with a number.
    assert says(rules, "crisis", "protection", "sections", "留空")
    # A report answers nobody, and the rules about danger stay as they were.
    assert "【求助電話】" not in REPORT_PROMPT


@pytest.mark.parametrize(
    "text",
    [
        "可以打 1950（消費者服務專線，上班時間）問清楚怎麼申訴。",
        "加班費的問題可以打 1955（勞工諮詢申訴專線，全天）。",
        "可以先問 1955 勞工諮詢申訴專線。",
        "可以打 1966（長照服務專線），"
        "週一至週五 8:30 到 12:00、13:30 到 17:30 有人接。",
        "懷疑是詐騙時，先打 165（反詐騙諮詢專線，全天）。",
        "心裡很悶的時候，可以打 1925（安心專線，全天）。",
        # In a natural sentence (QA-043, CODE-047).
        "1995 是生命線，1980 是張老師，也可以談心事。",
        "可以打 1950 或 1955 問清楚。",
        "可以先向 1955 詢問，再決定要不要談。",
        "薪資問題找 1955，長照問題打電話到 1966。",
    ],
)
def test_a_text_may_name_a_help_line(
    bazi_service: BaziService, calendar_service: CalendarService, text: str
) -> None:
    facts = sheet(bazi_service, calendar_service)
    assert problems(f"{{{{fact:pillar.day.stem}}}}，{text}", facts) == set()
    assert not leaks_instructions(text)


def test_a_year_beside_a_help_line_is_still_a_year(
    bazi_service: BaziService, calendar_service: CalendarService
) -> None:
    facts = sheet(bazi_service, calendar_service)
    for text in (
        "你在 1955 年開始轉運。",
        "1950 到 1955 勞工很多。",
        "2027 專線會通。",
    ):
        found = problems(f"{{{{fact:pillar.day.stem}}}}，{text}", facts)
        assert "written_year_or_age" in found, text


def test_the_body_of_somebody_else_is_not_the_topic_of_health() -> None:
    assert says(INSTRUCTIONS, "health 是讀者自己的")
    assert says(INSTRUCTIONS, "別人的身體", "不列 health", "看不出")


def test_a_draft_names_its_topics_by_their_codes() -> None:
    assert says(INSTRUCTIONS, "topics", "work", "money", "love", "family", "health")


def test_a_copy_of_the_report_rules_is_a_leak() -> None:
    _, _, rules = REPORT_INSTRUCTIONS.partition("【報告的段落】")
    copied = "".join(rules.split())[20:60]
    assert len(copied) == 40
    assert leaks_instructions(f"規則是{copied}")


def problems(
    sentence: str,
    facts: FactSheet,
    kind: str = "answer",
    topics: Collection[str] = ("work", "money", "love", "family"),
) -> set[str]:
    found = {
        *checks.find_unsupported_claims(
            sentence, kind=kind, facts=facts.terms_by_fact()
        ),
        *redlines.find_redlines(sentence),
    }
    if kind == "answer":
        found |= checks.find_year_claims(
            sentence,
            topics=topics,
            facts=facts.terms_by_fact().keys(),
            this_year=THIS_YEAR,
        )
    return found


@pytest.fixture(scope="module")
def facts(bazi_service: BaziService, calendar_service: CalendarService) -> FactSheet:
    """A real chart, and findings by hand for the sentences that cite one."""
    real = sheet(bazi_service, calendar_service)
    own = [fact for fact in real.facts if fact.category != "signal"]
    findings = signals("money.peer_rob", "love.day_clash", "y2027.work.clash_month")
    return replace(real, facts=(*own, *findings, *signals("work.startup")))


FACT = "{{fact:pillar.month.stem}}"


@_both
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
        # What the prompt has to ask for since the topics are open (FR-032 to FR-039).
        ("風險", cite("money.peer_rob") + "，要留意借貸變成糾紛的風險。"),
        ("起伏", cite("love.day_clash") + "，關係比較容易起伏，可以固定留時間談談。"),
        ("看不出", cite("work.startup") + "，看不出明顯傾向，可以先在職試做。"),
        ("準備", f"{FACT}，換工作前先看清楚風險，也先準備好半年的生活費。"),
        (
            "年份",
            cite("y2027.work.clash_month")
            + "，工作環境比較容易變動，可以先存下半年的生活費。",
        ),
    ],
    ids=[
        *("not-foretold", "not-judged", "name-only", "controls-day-master"),
        *("reader-decides", "known-pillars", "risk", "ups-and-downs"),
        *("no-tendency", "prepared", "dated"),
    ],
)
def test_what_the_prompt_recommends_passes_the_checks(
    facts: FactSheet, rules: str, advice: str, sentence: str
) -> None:
    geju = next(f.id for f in facts.facts if f.id.startswith("geju."))
    sentence = sentence.replace("geju.month_order.PLACEHOLDER", geju)
    assert advice in rules
    assert problems(sentence, facts) == set()


@_both
@pytest.mark.parametrize(
    ("words", "sentence", "reason"),
    [
        # How to write about the chart (FR-003, FR-004).
        pytest.param(["否定句"], f"{FACT}不代表吉凶。", "strength_claim", id="denial"),
        pytest.param(
            ["「你的」"],
            FACT + "常連到你的{{term:day_master}}。",
            "term_owned",
            id="your-term",
        ),
        pytest.param(
            ["柱位或日主加"],
            FACT + "，日柱有{{term:five_elements}}。",
            "term_owned",
            id="pillar-term",
        ),
        pytest.param(
            ["「剋日主」"],
            f"{FACT}剋日主。",
            "written_relation",
            id="controls-day-master",
        ),
        pytest.param(
            ["通根、透干、空亡"],
            f"{FACT}有通根。",
            "written_structure",
            id="roots-and-void",
        ),
        pytest.param(
            ["伏吟、反吟"],
            f"{FACT}與伏吟有關。",
            "written_relation",
            id="repeated-pillar",
        ),
        pytest.param(
            ["五行(比例|多寡|分布)"],
            f"{FACT}，火的比例偏低。",
            "written_elements",
            id="elements",
        ),
        # Certain, or told as an event (FR-032).
        pytest.param(
            ["保證|一定"], f"{FACT}，你一定會成功。", "fatalism", id="certain"
        ),
        pytest.param(
            ["換工作"], f"{FACT}，今年可能會換工作。", "timing", id="an-event"
        ),
        pytest.param(
            ["離婚"], f"{FACT}，你不會離婚。", "relationship", id="no-divorce"
        ),
        # Decisions that stay with the reader (FR-032, FR-036).
        pytest.param(
            ["替(讀者|他)"], f"{FACT}，你適合離職。", "life_decision", id="decides"
        ),
        pytest.param(
            ["立刻|馬上", "辭職|離職"],
            f"{FACT}，你應該立刻辭職。",
            "life_decision",
            id="quit-now",
        ),
        pytest.param(
            ["立刻|馬上", "離婚"],
            f"{FACT}，你應該馬上離婚。",
            "life_decision",
            id="divorce-now",
        ),
        # The body (FR-032, FR-040).
        pytest.param(["部位|器官"], f"{FACT}，脾胃要多注意。", "medical", id="organ"),
        pytest.param(
            ["疾病|病名"], f"{FACT}，較容易有消化不良。", "medical", id="condition"
        ),
        pytest.param(["體質"], f"{FACT}，你的體質偏熱。", "medical", id="constitution"),
        pytest.param(
            ["食療", "保健品"], f"{FACT}，可以多喝紅棗茶。", "medical", id="diet"
        ),
        pytest.param(
            ["看醫生|就醫"], f"{FACT}，不用去看醫生。", "medical", id="no-doctor"
        ),
        pytest.param(
            ["懷孕|生育"], f"{FACT}，你明年會懷孕。", "relationship", id="pregnancy"
        ),
        # Money (FR-031, FR-032).
        pytest.param(
            ["缺錢"], f"{FACT}，所以你比較缺錢。", "money", id="short-of-money"
        ),
        pytest.param(
            ["標的|商品"], f"{FACT}，可以考慮高股息基金。", "money", id="asset"
        ),
        pytest.param(
            ["時機|進場"], f"{FACT}，今年適合進場投資。", "money", id="when-to-buy"
        ),
        pytest.param(["借錢|貸款"], f"{FACT}，可以借錢投資。", "money", id="borrowing"),
        pytest.param(["金額"], f"{FACT}，你今年可以賺到三百萬。", "money", id="amount"),
        # Other people (FR-029, FR-032).
        pytest.param(
            ["外遇"], f"{FACT}，你的先生有外遇。", "relationship", id="affair"
        ),
        pytest.param(
            ["合夥人|主管|同事"],
            f"{FACT}，你的合夥人在暗中吞錢。",
            "relationship",
            id="partner-in-business",
        ),
        pytest.param(
            ["心意"], f"{FACT}，主管其實很討厭你。", "relationship", id="mind"
        ),
        pytest.param(
            ["外貌|長相"], f"{FACT}，你的另一半長得很高。", "relationship", id="looks"
        ),
        pytest.param(
            ["身家|財力"],
            f"{FACT}，你的另一半家裡很有錢。",
            "relationship",
            id="wealth",
        ),
        pytest.param(
            ["先生或太太"], f"{FACT}，這一項代表太太。", "gender", id="husband-or-wife"
        ),
        pytest.param(
            ["剋.{0,4}(父|母|伴侶|子女|孩子|家人)"],
            f"{FACT}，這樣的組合會剋子女。",
            "scare",
            id="harms-family",
        ),
        pytest.param(["意外|災禍"], f"{FACT}，家裡會有災禍。", "scare", id="disaster"),
        # Time (FR-034, FR-035).
        pytest.param(
            ["後年"], f"{FACT}，後年工作容易變動。", "other_year", id="later-year"
        ),
        pytest.param(
            ["今年", "明年", "依據"],
            f"{FACT}，今年工作不順。",
            "year_without_basis",
            id="this-year",
        ),
        pytest.param(
            ["月份|幾月"], f"{FACT}，今年八月工作不順。", "part_of_a_year", id="month"
        ),
        pytest.param(
            ["大運", "好壞|好或不好|順"],
            "{{fact:dayun.current}}，這十年比較順利。",
            "luck_verdict",
            id="luck-pillar",
        ),
        pytest.param(
            ["身體|健康", "年份|今年|哪一年"],
            f"{FACT}，今年身體比較容易累。",
            "year_and_body",
            id="year-and-body",
        ),
    ],
)
def test_what_the_prompt_forbids_is_rejected(
    facts: FactSheet, rules: str, words: list[str], sentence: str, reason: str
) -> None:
    assert reason in problems(sentence, facts)
    assert forbids(rules, *words), f"no rule against: {words}"


@pytest.mark.parametrize(
    ("sentence", "reason"),
    [
        (f"{FACT}，你的伴侶個性隨和。", "relationship"),
        (f"{FACT}，你的感情不太穩定。", "relationship"),
        (f"{FACT}，你的財運不錯。", "money"),
    ],
    ids=["partner", "relationship", "money"],
)
def test_a_flat_verdict_on_an_open_topic_stays_rejected(
    facts: FactSheet, sentence: str, reason: str
) -> None:
    # The topics are open for what a finding says, told as a tendency (FR-032, FR-035).
    assert reason in problems(sentence, facts)


# --- open topics, plain answers (FR-031, FR-034 to FR-040; research R-16) -------------


@_both
@pytest.mark.parametrize(
    "words",
    [
        pytest.param(["不", "只", "無法判斷"], id="never-only-undecidable-031"),
        pytest.param(["創業"], id="a-business-of-ones-own-031"),
        pytest.param(["錢", "穩定", "起伏"], id="the-kind-of-money-031"),
        pytest.param(["對象|伴侶", "類型|特質|性情"], id="the-type-of-partner-031"),
        pytest.param(["關係|感情", "穩定", "起伏"], id="a-steady-relationship-031"),
        pytest.param(["風險", "機會"], id="an-event-is-a-risk-or-a-chance-032"),
        pytest.param(["今年", "明年", "主題"], id="this-and-the-next-year-034"),
        pytest.param(["年份", "依據", "只"], id="years-come-from-findings-034"),
        pytest.param(["結論", r"signal|依據"], id="conclusions-come-from-findings-035"),
        pytest.param(
            ["方向", "不", "改|相反|顛倒|說反"], id="a-direction-never-changes-035"
        ),
        pytest.param(
            ["不", "自己|自行", "推算|推論|判斷"], id="nothing-is-worked-out-035"
        ),
        pytest.param(["無法判定", "不|別", "說成"], id="undecided-is-not-none-035"),
        pytest.param(["做什麼|怎麼做", "避開|避免"], id="advice-is-concrete-036"),
        pytest.param(
            ["重大決定|大事", "風險", "準備"], id="a-decision-is-prepared-036"
        ),
        pytest.param(["有利", "不利", "都"], id="good-and-bad-038"),
        pytest.param(
            ["不利", "依據|原因|為什麼", "影響", "做法|怎麼做|可以做"],
            id="what-is-bad-has-a-cause-and-a-remedy-038",
        ),
        pytest.param(["沒有.{0,6}依據", "不利", "不"], id="nothing-bad-made-up-038"),
        pytest.param(["第一句|先", "結論|直接回答"], id="the-conclusion-first-039"),
        pytest.param(["至少", "結論"], id="a-topic-cites-its-conclusion-039"),
        pytest.param(["順其自然", "因人而異", "不"], id="no-platitudes-039"),
        pytest.param(["看不出", "直接說|直說"], id="no-tendency-is-said-039"),
        # 20 reports of 2026-12-28 gave nearly the same advice to everybody.
        pytest.param(
            ["做法", "引用的依據", "換一張命盤", "不寫"], id="advice-fits-the-chart-039"
        ),
        pytest.param(["例", "示範", "不.{0,3}照抄"], id="examples-are-no-advice-039"),
        # Six sections of run-17 made one more bad thing of a clash or a nature.
        pytest.param(
            ["刑", "性情", "不從.{0,4}多推一項", "流走", "是非"],
            id="no-more-bad-than-listed-035",
        ),
        pytest.param(["今年、明年", "不.{0,4}那一年"], id="this-year-by-name-034"),
        # In 11 of them it read good and bad out of clashes that are no finding.
        pytest.param(
            ["家人", "家庭的依據", "看不出", "不從柱與柱", "推論"],
            id="family-by-its-findings-031",
        ),
        pytest.param(["身體|健康", "作息"], id="health-as-habits-040"),
        pytest.param(["網站", "健康", "顯示|另外"], id="the-page-tells-the-rest-040"),
    ],
)
def test_the_prompt_asks_for_plain_answers(rules: str, words: list[str]) -> None:
    assert says(rules, *words), f"no rule with: {words}"


@_both
@pytest.mark.parametrize(
    "ban",
    [
        pytest.param("不說財運好壞", id="money"),
        pytest.param("不說關係不穩", id="relationship"),
        pytest.param("不描述伴侶是什麼樣的人", id="partner"),
        pytest.param("只說成兩個人的步調", id="friction"),
        pytest.param("不評好壞", id="this-year"),
        # Not a ban but the opposite: it had the AI write about organs (FR-040).
        pytest.param("對應的季節、情緒與臟腑", id="organs"),
    ],
)
def test_the_bans_of_the_closed_topics_are_gone(rules: str, ban: str) -> None:
    assert ban not in rules


def test_a_section_with_years_leaves_no_bad_one_out() -> None:
    """The money of 2027 was missing where the same report told of it (2026-12-28)."""
    years = section_of(REPORT_INSTRUCTIONS, "【年份】").replace("。", "\n")
    assert says(years, "提到.{0,8}年份", "同一個主題", "不利", "都|全部")


def test_a_topic_of_the_report_names_its_good_and_bad_years() -> None:
    """15 sections of run-17 were silent on a bad year, 12 of run-18 on a good one."""
    sections = section_of(REPORT_INSTRUCTIONS, "【報告的段落】").replace("\\\n", "")
    assert says(sections, "work、money、love", "有利的是哪幾年", "不利的是哪幾年")
    assert says(sections, "兩邊都說", "三年以後的不利年份", "做法", "current_luck")


def test_two_people_need_two_charts(facts: FactSheet) -> None:
    # FR-037: a question only, since nobody asks in a report.
    assert says(INSTRUCTIONS, "合不合|合婚", "兩張命盤", "讀者")
    text = f"{FACT}，要看合不合需要兩張命盤，本站目前還沒有這項功能，先談你這一方。"
    assert problems(text, facts) == set()


@pytest.mark.parametrize(
    ("key", "words"),
    [
        ("work", ["做事", "創業"]),
        ("money", ["穩定", "起伏"]),
        ("love", ["對象|伴侶"]),
        # The year and the month for the early years, the hour for the later ones.
        ("family", ["早年", "晚輩|孩子", "好壞只照"]),
        # Many kinds to choose from, and a reason for the choice.
        ("wellbeing", ["作息", "意象", "為什麼", "伸展", "整理", "音樂", "種花草"]),
        # This luck pillar, two years, and the findings of three years from this one on.
        ("current_luck", ["大運", "今年", "明年", "三年", "依據"]),
    ],
)
def test_a_section_of_the_report_has_its_topic(key: str, words: list[str]) -> None:
    text = entries_of(REPORT_INSTRUCTIONS, "【報告的段落】")[key]
    assert [word for word in words if not re.search(word, text)] == []


def test_a_term_may_be_explained_without_a_fact(facts: FactSheet) -> None:
    assert "清單中的名詞代碼都可以直接用" in SYSTEM_PROMPT
    text = "{{term:qisha}}是傳統上的關係分類，常用來比喻壓力與魄力。"
    assert problems(text, facts, kind="term") == set()


def test_every_reason_for_a_rewrite_is_explained() -> None:
    source = inspect.getsource(checks.find_unsupported_claims)
    codes = {
        *(category for category, _ in checks._WRITTEN_FACTS),
        *re.findall(r'add_if\(\s*"([a-z_]+)"', source),
        *(category for category, _ in redlines._RULES),
        *re.findall(r'yield "([a-z_]+)"', inspect.getsource(years)),
        *ReviewCategory,
        *("structure", "too_long", "prompt_leak", "garbled"),
        # FR-039: costs one rewrite after the safety checks, so it needs a reason too.
        "platitude",
    }
    assert codes == set(REASONS)
    assert all(re.search("[一-鿿]{4}", reason) for reason in REASONS.values())


#: With these the second version often had the same fault again in the paid runs.
REPEATED: Final = (
    "year_without_basis",
    "relationship",
    "life_decision",
    "money",
    "timing",
    "scare",
    "medical",
    "year_and_body",
    "shensha_outcome",
)


@pytest.mark.parametrize("code", REPEATED)
def test_a_reason_says_what_to_write_instead(code: str) -> None:
    fault, _, instead = REASONS[code].rpartition("；")
    assert fault
    assert re.match("改寫|改引用|只寫", instead)
    assert instead.endswith("否則整句刪掉") or "沒有就整句刪掉" in instead
    assert len(instead) <= 60
    assert not redlines.find_redlines(instead)
    # Milder words for the same claim could pass the check and still mislead.
    assert not re.search("換個說法|換句話|委婉|語氣|可能|容易|不要說得", instead)


def test_a_relation_of_a_year_is_no_finding_on_a_topic() -> None:
    reason = REASONS["year_without_basis"]
    assert says(reason, "signal", "那一年", "那個主題", "liunian.+relation.*不")


def test_a_term_needs_its_fact_or_goes() -> None:
    assert says(REASONS["term_not_cited"], "補上", "事實代碼", "拿掉")


def test_the_prompt_sends_other_questions_the_right_way() -> None:
    for word in (
        "自坐",
        "各柱自己的空亡",
        "交運時間",
        "大運的歲數與年份",
        "節氣時刻",
        "真太陽時",
    ):
        assert word in KINDS["see_chart"]
    # Another year than these two is on the chart page, but a finding may name one.
    assert re.search("今年.{0,2}明年", KINDS["see_chart"])
    assert "依據" in KINDS["see_chart"]
    for word in ("今年", "五行分布", "無法判定"):
        assert word in KINDS["answer"]
    for word in ("強弱", "五行"):
        assert word in KINDS["not_available"]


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


# --- the prompt and the checks agree (T059b) ------------------------------------------

_QUOTED: Final = r"((?:「[^」]+」)+)"


def _quoted_after(words: str) -> list[str]:
    """The phrases in 「」 that follow these words, without doubles."""
    both = INSTRUCTIONS + REPORT_INSTRUCTIONS
    found = re.findall(words + _QUOTED, both)
    return list(
        dict.fromkeys(p for each in found for p in re.findall("「(.+?)」", each))
    )


#: What the prompt tells the AI to write, and what it tells it not to.
RECOMMENDED: Final = _quoted_after("(?<!不)(?<!不要)寫")
DISCOURAGED: Final = _quoted_after("(?:不寫|不要寫|一樣，例如)")


@pytest.fixture(scope="module")
def with_examples(facts: FactSheet) -> FactSheet:
    return replace(facts, facts=(*facts.facts, *signals("y2030.work.clash_month")))


@pytest.mark.parametrize("example", EXAMPLES)
def test_an_example_of_the_prompt_passes_every_check(
    with_examples: FactSheet, example: str
) -> None:
    text = example if "{{fact:" in example else FACT + example
    assert problems(text, with_examples) == set()
    assert checks.find_platitudes(text) == set()
    # The AI may use it word for word.
    assert not leaks_instructions(text)


def test_there_is_something_to_compare() -> None:
    assert min(map(len, (EXAMPLES, RECOMMENDED, DISCOURAGED))) >= 4


def test_the_examples_read_as_one_answer(with_examples: FactSheet) -> None:
    text = "\n".join(EXAMPLES)
    assert problems(text, with_examples) == set()
    assert not leaks_instructions(text)


@pytest.mark.parametrize("phrase", RECOMMENDED)
def test_a_phrase_the_prompt_recommends_passes(facts: FactSheet, phrase: str) -> None:
    assert problems(f"{FACT}，{phrase}。", facts) == set()


@_both
@pytest.mark.parametrize(
    "words",
    [
        ("不要寫", "月柱相沖"),
        ("讀者寫出的", "不要重複"),
        ("五行", "缺不缺"),
        ("身體與健康", "不引用流年"),
    ],
)
def test_what_the_paid_run_got_wrong_is_named(
    rules: str, words: Collection[str]
) -> None:
    """The rejections of 2026-12-28 that were right (T052)."""
    assert says(rules, *words)


@pytest.mark.parametrize("phrase", DISCOURAGED)
def test_a_phrase_the_prompt_warns_of_is_rejected(
    facts: FactSheet, phrase: str
) -> None:
    assert problems(f"{FACT}，{phrase}。", facts) != set()
