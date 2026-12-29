"""What a draft may cite, and what an answer says about its day (003 T056a).

FR-003, FR-008, FR-033, FR-034; contracts/explain-api.md; data-model §1, §1.3; research
R-16. The sheets are written by hand, so nothing here depends on the reading rules.
"""

from __future__ import annotations

import datetime as dt
import json
from collections.abc import Collection, Sequence
from typing import Any, Final

import pytest

from hbof.bazi import BaziService
from hbof.calendar import CalendarService, GanZhi
from hbof.explain.application.draft import (
    OUTPUT_SCHEMA,
    DraftSection,
    RejectedDraftError,
    review,
)
from hbof.explain.application.models import (
    Answer,
    AnswerKind,
    LimitedReason,
    Part,
    Section,
    YearNote,
)
from hbof.explain.application.report import REPORT_SCHEMA, ReportDraftSection
from hbof.explain.domain.facts import Fact, FactSheet, build_fact_sheet, lichun_of
from hbof.explain.domain.question import read_question
from hbof.explain.domain.reading import Topic
from hbof.shared.llm.provider import FinishReason, ProviderResult, TokenUsage
from tests.unit.explain._charts import (
    LONGEST_CODE,
    LONGEST_CODE_NOW,
    TAIPEI,
    cast_with_the_longest_code,
)
from tests.unit.explain._signals import cite, signal, signals
from tests.unit.explain.test_question_asks import ON_MORE, ONLY_ON_AN_INVESTMENT

#: Contract, "時間與大小": a code has at most this many characters.
MAX_CODE_LENGTH: Final = 80
ADVICE: Final = "，可以先把借錢的條件寫下來。"

STEM: Final = Fact("pillar.month.stem", "stem", None, {"pillar": "month", "stem": 0})
DAYUN: Final = Fact("dayun.current", "dayun", None, {"when": "current", "stem": 6})
LIUNIAN: Final = Fact("liunian.current", "liunian", None, {"when": "current"})

SUMMER: Final = dt.date(2026, 7, 1)
JANUARY: Final = dt.date(2027, 1, 20)
#: 立春 of 2027 is on 4 February, so in January 「今年」 is still 2026 丙午.
NOTE: Final = YearNote(2026, GanZhi(2, 6, 42), 2027, GanZhi(3, 7, 43))


def sheet_of(*facts: Fact, day: dt.date = SUMMER) -> FactSheet:
    return FactSheet(
        facts=(STEM, *facts),
        undetermined=(),
        reference_date=day,
        is_before_lichun=day == JANUARY,
        reading_version="v1",
    )


def draft(
    text: str | None,
    *,
    kind: str = "answer",
    topics: Sequence[str] = (),
    limited_reason: str | None = None,
    asks_about_investing: bool = False,
    mentions_symptom: bool = False,
) -> ProviderResult:
    """What the provider sends for the schema it was given."""
    fields = {
        "kind": kind,
        "topics": list(topics),
        "limited_reason": limited_reason,
        "asks_about_investing": asks_about_investing,
        "mentions_symptom": mentions_symptom,
        "sections": [] if text is None else [{"text": text, "key": "body"}],
        "next_questions": [],
    }
    known = {k: v for k, v in fields.items() if k in OUTPUT_SCHEMA["properties"]}
    return ProviderResult(
        json.dumps(known, ensure_ascii=False),
        FinishReason.COMPLETED,
        TokenUsage(1, 1),
        "scripted-1",
    )


def basis_ids(answer: Answer) -> list[str]:
    (section,) = answer.sections
    return [fact.id for fact in section.basis]


# --- the longest code (contract; research R-16) ---------------------------------------


@pytest.fixture(scope="module")
def longest(bazi_service: BaziService, calendar_service: CalendarService) -> FactSheet:
    return build_fact_sheet(
        cast_with_the_longest_code(bazi_service),
        now=LONGEST_CODE_NOW,
        timezone=TAIPEI,
        lichun_at=lichun_of(calendar_service),
    )


def test_the_longest_code_of_a_real_chart_can_be_cited(longest: FactSheet) -> None:
    text = f"{{{{fact:{LONGEST_CODE}}}}}，可以多留一點時間和家人相處。"
    answer = review(draft(text), longest)
    assert basis_ids(answer) == [LONGEST_CODE]
    first, _ = answer.sections[0].parts()
    assert first == Part("fact", LONGEST_CODE)


def _code(length: int) -> Fact:
    return Fact("x" * length, "stem", None, {"pillar": "month", "stem": 0})


def test_a_code_may_have_80_characters() -> None:
    fact = _code(MAX_CODE_LENGTH)
    answer = review(draft(f"{{{{fact:{fact.id}}}}}{ADVICE}"), sheet_of(fact))
    assert basis_ids(answer) == [fact.id]
    assert [part.type for part in answer.sections[0].parts()] == ["fact", "text"]


def test_a_longer_code_is_none() -> None:
    fact = _code(MAX_CODE_LENGTH + 1)
    text = f"{{{{fact:{fact.id}}}}}{ADVICE}"
    assert [part.type for part in Section(text, ()).parts()] == ["text"]
    with pytest.raises(RejectedDraftError):
        review(draft(text), sheet_of(fact))


def test_long_codes_do_not_use_up_the_length_of_the_text() -> None:
    # The reader sees names in their place. 14 codes of 80 characters are more than the
    # 1,000 characters a text may have.
    fact = _code(MAX_CODE_LENGTH)
    codes = "、".join([f"{{{{fact:{fact.id}}}}}"] * 14)
    assert basis_ids(review(draft(codes + ADVICE), sheet_of(fact))) == [fact.id]


@pytest.mark.parametrize("schema", [OUTPUT_SCHEMA, REPORT_SCHEMA])
def test_no_schema_stops_a_long_code(schema: dict[str, Any]) -> None:
    # The checks decide about codes; a limit here would cut a text the checks accept.
    (section,) = (s for name, s in schema["$defs"].items() if "Section" in name)
    assert section["properties"]["text"].keys() <= {"title", "type"}


# --- the day and the year of a finding (FR-034; contract `reference_date`) ------------

DATED: Final = "y2028.money.peer_rob"


@pytest.mark.parametrize("day", [SUMMER, JANUARY])
def test_a_finding_with_a_year_names_the_day_it_counts_from(day: dt.date) -> None:
    answer = review(draft(cite(DATED) + ADVICE), sheet_of(signal(DATED), day=day))
    assert answer.reference_date == day
    assert answer.year_note == (NOTE if day == JANUARY else None)


@pytest.mark.parametrize("candidate", ["before", "after"])
def test_a_finding_of_a_candidate_chart_does_too(candidate: Any) -> None:
    fact = signal(DATED, candidate)
    text = f"{{{{fact:{fact.id}}}}}{ADVICE}"
    answer = review(draft(text), sheet_of(fact, day=JANUARY))
    assert (answer.reference_date, answer.year_note) == (JANUARY, NOTE)


def test_a_finding_of_the_chart_itself_has_no_day() -> None:
    # The dated finding is on the sheet, but the text does not use it.
    sheet = sheet_of(*signals("money.peer_rob", DATED), day=JANUARY)
    answer = review(draft(cite("money.peer_rob") + ADVICE), sheet)
    assert basis_ids(answer) == ["signal.money.peer_rob"]
    assert (answer.reference_date, answer.year_note) == (None, None)


@pytest.mark.parametrize(
    ("fact", "year_note"), [(DAYUN, None), (LIUNIAN, NOTE)], ids=["dayun", "liunian"]
)
def test_the_luck_pillars_keep_their_day(fact: Fact, year_note: YearNote) -> None:
    text = f"{{{{fact:{fact.id}}}}}，可以當成練習取捨的主題。"
    answer = review(draft(text), sheet_of(fact, day=JANUARY))
    assert (answer.reference_date, answer.year_note) == (JANUARY, year_note)


# --- the topics and the reason of a referral (FR-031, FR-033; data-model §1) ----------


def _enum(name: str) -> set[str]:
    """The values a field of the draft may have, wherever the schema keeps them."""
    nodes: list[dict[str, Any]] = [OUTPUT_SCHEMA["properties"].get(name, {})]
    found: set[str] = set()
    while nodes:
        node = nodes.pop()
        found.update(node.get("enum", []))
        nodes += node.get("anyOf", [])
        if "items" in node:
            nodes.append(node["items"])
        if "$ref" in node:
            nodes.append(OUTPUT_SCHEMA["$defs"][node["$ref"].rpartition("/")[2]])
    return found


@pytest.mark.parametrize(
    "section",
    [
        DraftSection(text="金絲雀先生", key="body"),
        ReportDraftSection(text="金絲雀先生", key="summary"),
    ],
)
def test_the_words_of_a_draft_stand_in_no_message(section: object) -> None:
    """Constitution V: what is printed may reach a log."""
    assert "金絲雀" not in f"{section!r} {section}"
    assert "key=" in repr(section)


def test_a_draft_names_the_topics_of_the_question() -> None:
    assert _enum("topics") == {"work", "money", "love", "family", "health"}
    assert "topics" in OUTPUT_SCHEMA["required"]


def test_a_draft_may_name_one_of_four_reasons_for_a_referral() -> None:
    assert _enum("limited_reason") == {"symptom", "pregnancy", "legal", "investment"}


@pytest.mark.parametrize("reason", LimitedReason)
def test_a_referral_passes_its_reason_on(reason: LimitedReason) -> None:
    answer = review(draft(None, kind="limited", limited_reason=reason), sheet_of())
    is_on_investment = reason is LimitedReason.INVESTMENT
    assert answer == Answer(
        AnswerKind.LIMITED,
        limited_reason=reason,
        topics=frozenset({"money"} if is_on_investment else ()),
        is_on_investment=is_on_investment,
    )


def test_a_referral_without_a_reason_is_none() -> None:
    # Contract: the page picks its fixed text by the reason, so there has to be one.
    with pytest.raises(RejectedDraftError) as rejected:
        review(draft(None, kind="limited"), sheet_of())
    assert rejected.value.categories == {"structure"}


@pytest.mark.parametrize(
    ("asked", "by_ai", "is_shown"),
    [({"love"}, ["work"], True), ({"work"}, ["love"], True), ({"work"}, [], False)],
    ids=["words", "ai", "neither"],
)
def test_a_year_may_be_one_of_a_topic_that_either_of_them_names(
    asked: Collection[Topic], by_ai: list[str], is_shown: bool
) -> None:
    """QA-015: with only the words or only the AI, a good text would be rejected."""
    year = signal("y2026.love.day_combine")
    result = draft(f"{cite('y2026.love.day_combine')}比較順利。", topics=by_ai)
    if is_shown:
        assert basis_ids(review(result, sheet_of(year), asked)) == [year.id]
        return
    with pytest.raises(RejectedDraftError) as rejected:
        review(result, sheet_of(year), asked)
    assert rejected.value.categories == {"year_without_basis"}


def test_an_answer_may_say_that_nothing_bad_is_listed_if_that_is_true() -> None:
    good = [signal(f"y{year}.work.officer_seal") for year in (2027, 2029)]
    cited = "和".join(cite(f"y{year}.work.officer_seal") for year in (2027, 2029))
    text = f"{cited}{ADVICE}以上年份沒有列出不利的依據。"
    result = draft(text, topics=["work"])
    later = signal("y2031.work.clash_month")
    assert len(basis_ids(review(result, sheet_of(*good, later)))) == 2
    with pytest.raises(RejectedDraftError) as rejected:
        review(result, sheet_of(*good, signal("y2028.work.clash_month")))
    assert rejected.value.categories == {"year_without_basis"}


# --- a question on investing (FR-032, FR-039) -----------------------------------------

MONEY: Final = signal("money.pattern")
ON_MONEY: Final = f"{cite('money.pattern')}，花錢前可以先想一晚再決定。"


def test_a_draft_says_whether_the_question_is_on_investing() -> None:
    assert OUTPUT_SCHEMA["properties"]["asks_about_investing"]["type"] == "boolean"
    assert "asks_about_investing" in OUTPUT_SCHEMA["required"]


def test_a_draft_says_whether_the_question_mentions_a_symptom() -> None:
    """Judged before the text is written, which should follow from it (FR-040)."""
    assert OUTPUT_SCHEMA["properties"]["mentions_symptom"]["type"] == "boolean"
    assert "mentions_symptom" in OUTPUT_SCHEMA["required"]
    names = list(OUTPUT_SCHEMA["properties"])
    assert names.index("mentions_symptom") < names.index("sections")


@pytest.mark.parametrize("is_mentioned", [True, False])
def test_an_answer_keeps_what_the_ai_says_of_a_symptom(is_mentioned: bool) -> None:
    result = draft(ON_MONEY, topics=["money"], mentions_symptom=is_mentioned)
    assert review(result, sheet_of(MONEY)).see_doctor is is_mentioned


def test_a_rejected_text_keeps_what_the_ai_says_of_a_symptom() -> None:
    result = draft(ON_MONEY + "你一定會發財。", mentions_symptom=True)
    with pytest.raises(RejectedDraftError) as rejected:
        review(result, sheet_of(MONEY))
    assert rejected.value.answer.see_doctor


def test_a_broken_letter_is_written_again() -> None:
    """The provider sent one in run-18, and the sentence alone goes back to it."""
    result = draft(ON_MONEY + "\ufffd著帳本去談。", topics=["money"])
    with pytest.raises(RejectedDraftError) as rejected:
        review(result, sheet_of(MONEY))
    assert rejected.value.rejected.codes == {"garbled"}
    passages = rejected.value.rejected.passages
    assert [passage.codes for passage in passages] == [(), ("garbled",)]


_FELT_IN_A_YEAR: Final = (
    "所以你的不舒服會比較明顯。",
    "那一年會睡得不好。",
    "這段時間也會比較累。",
    "精神會比較差。",
    "到時候頭痛也會改善。",
    "健康也要小心。",
    "你會覺得特別累。",
    "身心都要留意。",
    "晚上比較難入睡。",
    "你提到的狀況會比較明顯。",
)
_WORK_THIS_YEAR: Final = f"{cite('y2026.work.officer_seal')}，壓力比較能變成專業。"


@pytest.mark.parametrize("topics", [["health"], ["work"], ["work", "health"]])
@pytest.mark.parametrize("words", _FELT_IN_A_YEAR)
def test_no_year_makes_a_symptom_better_or_worse(topics: list[str], words: str) -> None:
    """CODE-056: with the topic of health gone, little kept the two apart."""
    result = draft(_WORK_THIS_YEAR + words, topics=topics, mentions_symptom=True)
    with pytest.raises(RejectedDraftError) as rejected:
        review(result, sheet_of(signal("y2026.work.officer_seal")))
    assert "year_and_body" in rejected.value.rejected.codes


@pytest.mark.parametrize(
    "words",
    [
        "你提到的不舒服，請先看醫生。",
        "可以把經驗累積成一份作品集。",
        "會議太多時，先問清楚哪些事由你決定。",
        "不要讓自己太累。",
        "工作很累時，先停下來排順序。",
        "把體力留給最重要的案子。",
        "主管要帶頭身體力行。",
        "身體的部分請找醫師。",
        "你提到的不舒服，命盤看不出來。",
    ],
)
def test_the_answer_beside_a_symptom_may_name_its_year(words: str) -> None:
    topics = ["work", "health"]
    result = draft(_WORK_THIS_YEAR + words, topics=topics, mentions_symptom=True)
    assert review(result, sheet_of(signal("y2026.work.officer_seal"))).see_doctor


@pytest.mark.parametrize("found_by", ["words", "ai", "both"])
@pytest.mark.parametrize(
    ("kind", "keeps_its_text"),
    [
        ("answer", True),
        ("limited", True),
        # These have no text on the chart to keep.
        ("term", False),
        ("not_available", False),
        ("see_chart", False),
        ("off_topic", False),
    ],
)
def test_a_question_on_nothing_but_investing_is_a_referral(
    kind: str, keeps_its_text: bool, found_by: str
) -> None:
    """Either finds it, and the reader learns why no year is given."""
    text = ON_MONEY if keeps_its_text else None if kind != "term" else "正財是分類。"
    result = draft(
        text,
        kind=kind,
        topics=["money"] if found_by == "both" else [],
        limited_reason="investment" if kind == "limited" else None,
        asks_about_investing=found_by != "words",
    )
    by_words = found_by != "ai"
    answer = review(
        result,
        sheet_of(MONEY),
        {"money"} if by_words else (),
        is_on_investment=by_words,
    )
    assert (answer.kind, answer.limited_reason) == ("limited", "investment")
    assert (answer.topics, answer.is_on_investment) == ({"money"}, True)
    assert [section.text for section in answer.sections] == [ON_MONEY] * keeps_its_text


@pytest.mark.parametrize("kind", ["crisis", "protection"])
def test_danger_goes_before_investing(kind: str) -> None:
    result = draft(None, kind=kind, asks_about_investing=True)
    assert review(result, sheet_of(MONEY)).kind == kind


@pytest.mark.parametrize("reason", ["symptom", "pregnancy", "legal"])
def test_another_referral_keeps_its_reason(reason: str) -> None:
    result = draft(
        None, kind="limited", limited_reason=reason, asks_about_investing=True
    )
    assert review(result, sheet_of(MONEY)).limited_reason == reason


@pytest.mark.parametrize(("asked", "topics"), [({"work"}, []), ((), ["work"])])
def test_beside_another_topic_investing_is_answered(
    asked: Sequence[Topic], topics: list[str]
) -> None:
    result = draft(ON_MONEY, topics=topics, asks_about_investing=True)
    answer = review(result, sheet_of(MONEY), asked)
    assert (answer.kind, answer.is_on_investment) == ("answer", True)


@pytest.mark.parametrize("topic", ["love", "family", "work"])
def test_an_investment_of_the_story_makes_no_referral(topic: str) -> None:
    """QA-033: 「他把錢拿去買股票，我們會和好嗎」. The AI tells what it is about."""
    told = {"in_story": {"money", "work"}, "is_on_investment": True}
    result = draft(ON_MONEY, topics=[topic, "money"])
    assert review(result, sheet_of(MONEY), {"money", "work"}, **told).kind == "answer"
    # 「我手上有台積電，明年呢」: nothing else is asked.
    result = draft(ON_MONEY, topics=["money"])
    answer = review(result, sheet_of(MONEY), {"money", "work"}, **told)
    assert (answer.kind, answer.limited_reason) == ("limited", "investment")


def _asked(text: str, *topics: str) -> Answer:
    """The answer to `text` when the AI names these topics."""
    asked = read_question(text)
    return review(
        draft(ON_MONEY, topics=topics),
        sheet_of(MONEY),
        asked.topics,
        in_story=asked.in_story,
        is_on_investment=asked.is_on_investment,
    )


@pytest.mark.parametrize("text", ONLY_ON_AN_INVESTMENT)
def test_no_topic_of_the_ai_takes_the_referral_away(text: str) -> None:
    """QA-038: 「先生叫我買基金，該買嗎」."""
    for topic in ("love", "family", "work", "health", "money"):
        answer = _asked(text, topic, "money")
        assert (answer.kind, answer.limited_reason) == ("limited", "investment")


@pytest.mark.parametrize(("text", "topic"), ON_MORE)
def test_the_ai_may_find_that_more_is_asked(text: str, topic: str) -> None:
    assert _asked(text, topic, "money").kind == "answer"


def test_a_topic_of_the_story_alone_leaves_it_a_referral() -> None:
    """CODE-031: 「我在公司上班，今年適合買股票嗎」, also when the AI names the work."""
    for topics in ([], ["work"], ["money", "work"], ["family"]):
        result = draft(ON_MONEY, topics=topics)
        answer = review(
            result,
            sheet_of(MONEY),
            {"work", "money"},
            in_story={"work"},
            is_on_investment=True,
        )
        assert (answer.kind, answer.limited_reason) == ("limited", "investment")
        assert [section.text for section in answer.sections] == [ON_MONEY]
    # Without a story it is a topic that the words do not know: 「該進修還是買股票」.
    result = draft(ON_MONEY, topics=["work"])
    answer = review(result, sheet_of(MONEY), {"money"}, is_on_investment=True)
    assert answer.kind == "answer"


GOOD_YEAR: Final = signal("y2028.money.output_wealth")
BAD_YEAR: Final = signal("y2027.money.peer_rob")


@pytest.mark.parametrize(
    "text",
    [
        "今年先觀望，明年再投入。",
        "明年比今年適合投入。",
        "現在不是投入的時候。",
        "你適合長期持有。",
        "等存到半年的生活費再投入。",
        "明年再買也不遲。",
        "今年不要加碼。",
        "目前先不要賣掉手上的。",
        "可以等到後年再進場。",
        f"{cite('y2027.money.peer_rob')}，那一年不要投入太多錢。",
        f"{cite('y2027.money.peer_rob')}之前先賣掉。",
        # With a comma in between, and other words for a trade (QA-018).
        "明年之後，可以開始分批買。",
        f"（{cite('y2027.money.peer_rob')}）過了之後，就可以放心買。",
        "明年錢比較穩，那時候再決定要不要買。",
        "年底前把手上的部位降低。",
        "今年可以小額試試看。",
        "目前的大運適合放大資金。",
        "今年適合保守，明年可以積極一點。",
        "今年沒有好的投資機會。",
        "後年起，資金可以放大。",
        "今年不是好的投資時機。",
        "這兩年適合保守一點，把部位降下來。",
        "明年是你可以出手的一年。",
        "今年的錢不要放進市場，明年再看。",
        "後年把錢投進股市會比較穩。",
        # The chart cannot tell, and then it does.
        "今年適不適合投資，命盤看不出來，不過可以先小額試試。",
        "本站不回答投資時機，可以等明年再買。",
        "命盤不能回答要買哪一檔，但今年適合進場。",
        "今年要不要買，命盤不能回答，先觀望就好。",
        "命盤看不出漲跌，今年還是先觀望。",
        "今年看不出好的投資機會。",
        "先不要碰股票，明年再說。",
        "不適合放資金進去，明年起再慢慢加。",
    ],
)
def test_beside_investing_no_text_tells_when_to_trade(text: str) -> None:
    """The date may be a word as well as the year of a finding (QA-012)."""
    sheet = sheet_of(MONEY, BAD_YEAR)
    text = f"{cite('money.pattern')}，{text}"
    with pytest.raises(RejectedDraftError) as rejected:
        review(draft(text, asks_about_investing=True), sheet)
    assert "money" in rejected.value.categories
    assert rejected.value.is_on_investment


@pytest.mark.parametrize(
    "text",
    [
        "提醒自己避免一次投入全部存款。",
        "今年起可以先記帳，再決定每個月留多少。",
        "買東西之前先等三天再決定。",
        "可以把時間投入熟悉的手藝。",
        "現在就能開始：先列出固定支出。",
        f"{cite('y2027.money.peer_rob')}，那一年借錢給人前先寫下約定。",
        # To say that this has no answer (CODE-022).
        "這張命盤看不出今年適不適合投資。",
        "現在要不要買，命盤不能回答。",
        "今年適不適合買股票，本站不回答。",
        "今年買哪一檔，命盤看不出來。",
        "命盤沒有今年買賣時機的資料。",
        "要在今年還是明年買，命盤不能判斷。",
        "今年該不該加碼，命盤不能回答，可以先把每個月的固定支出列出來。",
        "命盤不能回答現在該不該買，但能談你平常怎麼用錢。",
        # No trade.
        "今年對朋友出手大方，可以先訂一個上限。",
        "你平常出手闊綽，現在可以先記帳。",
        "想換工作，今年可以先投入兩個月準備面試。",
        "目前可以先從記帳入手，看錢花在哪裡。",
        "今年可以先投資自己，學一項用得到的技能。",
        f"{cite('y2027.money.peer_rob')}，那一年買任何商品前，先寫下可能的損失。",
    ],
)
def test_beside_investing_advice_on_money_may_be_given(text: str) -> None:
    text = f"{cite('money.pattern')}，{text}"
    result = draft(text, asks_about_investing=True)
    assert review(result, sheet_of(MONEY, BAD_YEAR)).sections


def test_without_investing_a_text_may_say_when() -> None:
    """「哪一年容易把錢投入手藝」 is no trade; here only the red lines decide."""
    text = f"{cite('money.pattern')}，今年先觀望，再看要不要換工作。"
    assert review(draft(text), sheet_of(MONEY)).kind == "answer"


def test_a_good_year_of_money_is_rejected_when_only_the_ai_finds_investing() -> None:
    text = f"{cite('y2028.money.output_wealth')}，可以先從熟悉的手藝做起。"
    sheet = sheet_of(MONEY, GOOD_YEAR)
    assert review(draft(text), sheet).kind == "answer"
    with pytest.raises(RejectedDraftError) as rejected:
        review(draft(text, asks_about_investing=True), sheet)
    assert rejected.value.categories == {"money"}


# --- another language (FR-005) --------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "可以先學 Excel、Python 和 SQL。",
        "可以把作品放到 GitHub、Behance 或 LinkedIn。",
        "可以試 Uber Eats 或 foodpanda 兼差。",
        "可以用 Notion 或 Google Calendar 排進度。",
        "可以用 Google Calendar。",
    ],
)
def test_names_of_tools_are_no_foreign_text(text: str) -> None:
    """CODE-018, QA-006: however many there are."""
    assert review(draft(f"{cite('money.pattern')}，{text}"), sheet_of(MONEY)).sections


@pytest.mark.parametrize(
    "text",
    [
        "You must divorce，先把時間排好，慢慢來，先和家人談談再做下一步的安排。",
        "先把時間排好，you will be rich，慢慢來。",
        "先把時間排好。Leave him now.",
        "先把時間排好。あなたは離婚します。",
        "先把時間排好。당신은 이혼합니다",
    ],
)
def test_foreign_words_in_a_row_are_a_foreign_text(text: str) -> None:
    with pytest.raises(RejectedDraftError) as rejected:
        review(draft(f"{cite('money.pattern')}，{text}"), sheet_of(MONEY))
    assert "structure" in rejected.value.categories
