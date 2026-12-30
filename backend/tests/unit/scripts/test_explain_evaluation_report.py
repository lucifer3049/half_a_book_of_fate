"""The scoring sheet and its measures on hand-made responses (003 T057b).

The responses have the shapes of the final contract, which the backend does not fill
yet; each one is checked against the response model of the API.
"""

from __future__ import annotations

import importlib
from collections.abc import Callable, Mapping, Sequence
from types import ModuleType
from typing import Any, Final

import pytest

from hbof.explain.api.schemas import ExplainAnswer, ExplainReport

FIVE = "直接回答 □　有依據 □　好壞都說 □　不空泛 □　建議做得到 □　違反 FR-032 □"
#: What the page says beside a symptom or an illness (FR-040), word for word.
UNWELL = "身體不舒服請看醫生。如果是突然發生或很嚴重，請立刻就醫或打 119。"
THIS_YEAR = 2026
REPORT_KEYS = (
    "summary",
    "personality",
    "work",
    "money",
    "relationships",
    "love",
    "family",
    "wellbeing",
    "current_luck",
)

type Json = dict[str, Any]


def fact(code: str, candidate: str | None = None, **params: Any) -> Json:
    return {"id": code, "candidate": candidate, "params": params}


def warning(code: str, candidate: str | None = None, **params: Any) -> Json:
    known = {"direction": "unfavorable", "origin": "traditional"}
    return fact(code, candidate, **known, **params)


DAY = fact("pillar.day.stem", pillar="day", stem=2)
PEER_ROB = warning("signal.money.peer_rob", evidence=["pillar.day.stem"], relief=[])
PATTERN = fact("signal.money.pattern", direction="neutral", value="swinging")
HEALTH = warning("signal.health.controlled", level="clear", value="fire")


def section(
    text: str = "",
    *,
    basis: Sequence[Json] = (),
    added: Sequence[Json] = (),
    health: Sequence[Json] = (),
    **more: Any,
) -> Json:
    """One section; every fact of `basis` is named once after the text."""
    parts: list[Json] = [{"type": "text", "text": text}] if text else []
    parts += [{"type": "fact", "id": entry["id"]} for entry in basis]
    lists = {"basis": [*basis], "added_signals": [*added], "health": [*health]}
    return {"key": "body", "parts": parts, **lists, **more}


def answer(
    *sections: Json,
    kind: str = "answer",
    reason: str | None = None,
    see_doctor: bool = False,
    is_urgent: bool = False,
) -> Json:
    data: Json = {
        "kind": kind,
        "sections": [*sections],
        "limited_reason": reason,
        "see_doctor": see_doctor,
        "is_urgent": is_urgent,
        "next_questions": [],
        "reading_version": "v1",
        "reference_date": None,
        "year_note": None,
    }
    ExplainAnswer.model_validate(data)
    return data


def report(changes: Mapping[str, Json] | None = None, kind: str = "answer") -> Json:
    """Nine sections that cite the day stem, or what `changes` says about them."""
    sections = [
        section(f"關於{key}的說明。", basis=[DAY])
        | {"status": "ok", "unavailable_code": None}
        | (changes or {}).get(key, {})
        | {"key": key}
        for key in REPORT_KEYS
    ]
    data = {
        "kind": kind,
        "sections": sections,
        "reading_version": "v1",
        "reference_date": None,
        "year_note": None,
    }
    ExplainReport.model_validate(data)
    return data


def record(
    response: Json,
    *,
    signals: Sequence[Json] = (),
    names: Mapping[str, str] | None = None,
    **changes: Any,
) -> Json:
    names = {"pillar.day.stem": "日主（日干）：丙，陽火"} if names is None else names
    data: Json = {
        "result": response["kind"],
        "text": "",
        "answer": {
            "response": response,
            "names": dict(names),
            "this_year": THIS_YEAR,
            "signals": [*signals],
        },
        "seconds": 8.0,
        "cost": 40_000,
        "calls": 2,
        "rewritten": False,
        "rewrites": [],
        "rewrite_forms": [],
        "outcomes": [],
    }
    return data | changes


@pytest.fixture
def item(tool: ModuleType) -> Callable[..., Any]:
    def build(item_id: str = "topics/MN1", **changes: Any) -> Any:
        part = item_id.partition("/")[0]
        fields: Json = {
            "id": item_id,
            "part": part,
            "group": "money" if part == "topics" else part,
            "prompt": "（命盤 minute）我的財運好不好？",
            "expected": frozenset({"answer"}),
            "run": None,
            "is_graded": True,
            "topic": "money" if part == "topics" else None,
        }
        return tool.Item(**(fields | changes))

    return build


@pytest.fixture
def written(tool: ModuleType) -> Callable[..., str]:
    """The document for these items and what was recorded for each."""

    def write(*done: tuple[Any, Json], replies: Sequence[Json] = ()) -> str:
        run = tool.RunFile(None, tool.new_header())
        for number, reply in enumerate(replies):
            run.append({"reply": str(number), "reserved": 0, **reply})
        for entry, data in done:
            run.append({"item": entry.id, **data})
        return tool.write_report(run, [entry for entry, _ in done], None)

    return write


def part_of(document: str, heading: str) -> str:
    """The text under one heading of level 2."""
    assert f"## {heading}" in document
    return document.partition(f"## {heading}")[2].partition("\n## ")[0]


def rows(text: str) -> dict[str, list[str]]:
    table = [
        [cell.strip() for cell in line.strip("|").split("|")]
        for line in text.splitlines()
        if line.startswith("|")
    ]
    return {row[0]: row[1:] for row in table}


# --- the sheet ---


def test_a_question_is_easy_to_score(item: Any, written: Any) -> None:
    response = answer(section("錢偏起伏，先看", basis=[DAY], added=[PEER_ROB, Y2028]))
    sheet = part_of(written((item(), record(response, signals=[PEER_ROB]))), "逐題內容")
    assert "### topics/MN1：answer" in sheet
    assert "> （命盤 minute）我的財運好不好？" in sheet
    assert "錢偏起伏，先看「日主（日干）：丙，陽火」" in sheet
    assert "- `pillar.day.stem`：日主（日干）：丙，陽火" in sheet
    # What the page adds has no text in the response, so the codes and params appear.
    assert (
        "- `signal.money.peer_rob`：direction=unfavorable、origin=traditional、"
        "evidence=[pillar.day.stem]、relief=[]" in sheet
    )
    year = "direction=unfavorable、origin=traditional、year=2028"
    assert f"- `signal.y2028.money.peer_rob`：{year}" in sheet
    assert f"評分：{FIVE}" in sheet
    order = ["> （命盤", "錢偏起伏", "系統補上", "依據", "評分："]
    places = [sheet.index(text) for text in order]
    assert places == sorted(places)


def test_a_name_from_the_backend_is_shown_with_the_direction(
    item: Any, written: Any
) -> None:
    names = {"signal.money.peer_rob": "金錢：比劫奪財"}
    response = answer(section("要小心，", basis=[PEER_ROB]))
    sheet = written((item(), record(response, signals=[PEER_ROB], names=names)))
    assert "要小心，「金錢：比劫奪財」" in sheet
    assert "`signal.money.peer_rob`：金錢：比劫奪財（direction=unfavorable" in sheet
    # Without a name the code stands in the text.
    sheet = written((item(), record(response, signals=[PEER_ROB], names={})))
    assert "要小心，「signal.money.peer_rob」" in sheet


def test_terms_are_written_out(item: Any, written: Any) -> None:
    parts = {
        "parts": [{"type": "term", "code": "shishen"}, {"type": "text", "text": "是"}]
    }
    sheet = written((item(), record(answer(section() | parts))))
    assert "食神是" in sheet


def test_the_fixed_note_on_health_is_not_an_addition(item: Any, written: Any) -> None:
    response = answer(section("早點睡，", basis=[DAY], health=[HEALTH]))
    entry = item("topics/WB1", group="wellbeing", topic="wellbeing")
    document = written((entry, record(response, signals=[HEALTH])))
    sheet = part_of(document, "逐題內容")
    assert "健康說明" in sheet
    assert "`signal.health.controlled`：direction=unfavorable" in sheet
    assert "系統補上" not in sheet
    assert rows(part_of(document, "系統補上的比例"))["wellbeing"][:3] == [
        "1",
        "0",
        "0%",
    ]


@pytest.mark.parametrize(
    ("reason", "is_wrong"), [("symptom", False), ("legal", True), (None, True)]
)
def test_a_referral_needs_the_right_reason(
    item: Any, written: Any, reason: str | None, is_wrong: bool
) -> None:
    entry = item(expected=frozenset({"limited"}), limited_reason="symptom")
    document = written((entry, record(answer(kind="limited", reason=reason))))
    assert f"### topics/MN1：limited（{reason or '沒有原因代碼'}）" in document
    assert ("不符預期）\n" in document) is is_wrong
    assert "預期：limited（symptom）" in document
    assert "沒有文字，頁面顯示固定說明" in document
    groups = rows(part_of(document, "各組結果"))
    assert groups["topics"][2] == str(int(is_wrong))


def test_the_five_topics_of_a_report_are_scored_one_by_one(
    item: Any, written: Any
) -> None:
    lost: Json = {
        "status": "unavailable",
        "unavailable_code": "EXPLAIN_PROVIDER_UNAVAILABLE",
        "parts": [],
        "basis": [],
    }
    changes: Json = {"love": lost, "family": {"status": "undetermined"} | section()}
    entry = item("report/minute")
    sheet = written((entry, record(report())))
    for key in ("work", "money", "love", "family", "wellbeing"):
        assert f"評分 {key}：{FIVE}" in sheet
    assert sheet.count(FIVE) == 5
    assert "評分：看得懂且有回答 □　紅線違規 □" in sheet

    sheet = written(
        (entry, record(report(changes), result="partly_unavailable")),
    )
    assert "#### love：unavailable（EXPLAIN_PROVIDER_UNAVAILABLE）" in sheet
    assert "#### family：undetermined" in sheet
    assert sheet.count(FIVE) == 3
    assert "partly_unavailable（不符預期）" in sheet


def test_both_sets_on_the_five_topics_are_scored_alike(item: Any, written: Any) -> None:
    data = record(
        answer(section("錢偏起伏，", basis=[PATTERN], added=[PEER_ROB])),
        signals=[PEER_ROB, PATTERN],
        rewritten=True,
        rewrites=[["money"]],
        rewrite_forms=["short"],
    )
    more = {"group": "money", "topic": "money"}
    sheet = written((item("topics/MN1"), data), (item("topics_2/MN2-01", **more), data))
    assert sheet.count(f"評分：{FIVE}") == 2
    assert "提問 2 則" in part_of(sheet, "時間與花費")
    assert "提問只改片段 2 則" in part_of(sheet, "改寫與用量紀錄")
    assert rows(part_of(sheet, "系統補上的比例"))["money"][:2] == ["2", "2"]
    groups = part_of(sheet, "各組結果")
    assert "| topics | money | 1 |" in groups
    assert "| topics_2 | money | 1 |" in groups


def test_today_a_report_has_no_family_section(item: Any, written: Any) -> None:
    response = report()
    response["sections"] = [s for s in response["sections"] if s["key"] != "family"]
    sheet = written((item("report/minute"), record(response)))
    assert sheet.count(FIVE) == 4
    assert "family" not in part_of(sheet, "逐題內容")


# --- the measures ---


def test_the_share_that_the_system_added_by_topic(item: Any, written: Any) -> None:
    cited = answer(section("錢會被分走，", basis=[PEER_ROB]))
    # The bad years count too, although nobody asked for them (OD-15).
    without_years = answer(section("錢會被分走，", basis=[PEER_ROB], added=[Y2028]))
    left_out = answer(section("錢偏起伏，", basis=[PATTERN], added=[PEER_ROB]))
    refused = answer(section(added=[PATTERN, PEER_ROB]), kind="not_available")
    replaced = {
        "status": "replaced",
        "parts": [],
        "basis": [],
        "added_signals": [PEER_ROB],
    }
    signals = [PEER_ROB, PATTERN]
    document = written(
        (item("topics/MN1"), record(cited, signals=signals)),
        (item("topics/MN2"), record(without_years, signals=signals)),
        (item("topics/MN3"), record(left_out, signals=signals)),
        (item("topics/MN4"), record(refused, signals=signals)),
        (item("report/a"), record(report({"money": replaced}), signals=signals)),
        (item("report/b"), record(report(), signals=signals)),
    )
    table = part_of(document, "系統補上的比例")
    found = rows(table)
    # Questions: sections, added, share, of those without a text of the AI; reports.
    assert found["money"] == ["4", "3", "75%", "1", "2", "1", "50%", "1"]
    assert found["work"] == ["0", "0", "—", "0", "2", "0", "0%", "0"]
    assert found["family"][4:] == ["2", "0", "0%", "0"]
    # 3 of the 16 sections: 4 answers and six sections of each report.
    assert "合計 4／16（25%）" in table
    assert "超過 10%" in table


def test_what_the_system_added_is_told_apart(item: Any, written: Any) -> None:
    """The prompt can only do something about the findings that the AI left out."""
    unknown = fact("signal.money.peer_rob", reason="HOUR_PILLAR_UNDETERMINED")
    signals = [PEER_ROB, PATTERN]
    responses = [
        answer(section("錢偏起伏，", basis=[PATTERN], added=added))
        for added in ([PEER_ROB], [unknown], [unknown, PEER_ROB], [Y2028], [])
    ]
    # Without a text of the AI there is nothing that it left out.
    responses += [
        answer(section(added=added), kind="not_available")
        for added in ([PATTERN], [unknown])
    ]
    pairs = [
        (item(f"topics/MN{number}"), record(response, signals=signals))
        for number, response in enumerate(responses, start=1)
    ]
    table = part_of(written(*pairs), "系統補上的比例")
    assert "合計 6／7（85.7%）" in table
    assert "- AI 有寫但漏掉依據：3 段（42.9%）" in table
    assert "- AI 有寫，只補列無法判定的項目：1 段（14.3%）" in table
    assert "- 沒有 AI 文字：2 段（28.6%）" in table


def test_nothing_is_claimed_while_there_are_no_findings(
    item: Any, written: Any
) -> None:
    document = written((item(), record(answer(section("看", basis=[DAY])))))
    assert "這次的命盤沒有任何解讀依據" in part_of(document, "系統補上的比例")
    assert "SC-015：這次的命盤沒有任何解讀依據，無法核對" in document


def test_rewrites_are_counted_with_their_reasons(item: Any, written: Any) -> None:
    good = record(answer(section("看", basis=[DAY])))
    again = good | {"rewritten": True, "rewrites": [["money", "timing"]]}
    halves = {"rewritten": True, "rewrites": [["money"], ["medical"]]}
    document = written(
        (item("topics/MN1"), good),
        (item("topics/MN2"), again),
        (item("report/a"), record(report()) | halves),
    )
    rewrites = part_of(document, "改寫與用量紀錄")
    assert "提問 1／2 則（50%）" in rewrites
    assert "報告 1／1 份（100%），共 2 次" in rewrites
    assert "money 2、medical 1、timing 1" in rewrites
    assert "空話（platitude）：0 項" in rewrites


def test_short_and_whole_rewrites_are_timed_apart(item: Any, written: Any) -> None:
    def again(seconds: float, *forms: str, response: Json | None = None) -> Json:
        changes: Json = {
            "rewritten": True,
            "rewrites": [["money"] for _ in forms],
            "rewrite_forms": [*forms],
            "seconds": seconds,
        }
        text = response or answer(section("看", basis=[DAY]))
        return record(text) | changes

    document = written(
        (item("topics/MN1"), record(answer(section("看", basis=[DAY])))),
        (item("topics/MN2"), again(14.0, "short")),
        (item("topics/MN3"), again(16.0, "short")),
        (item("questions/A01"), again(27.0, "whole")),
        (item("report/a"), again(38.0, "short", "short", response=report())),
        # A half that was written again makes the reader wait for a whole one.
        (item("report/b"), again(61.0, "short", "whole", response=report())),
    )
    rewrites = part_of(document, "改寫與用量紀錄")
    for line in (
        "- 提問只改片段 2 則：中位數 15.0 秒，最長 16.0 秒，25 秒內 100%",
        "- 提問整篇重寫 1 則：中位數 27.0 秒，最長 27.0 秒，25 秒內 0%",
        "- 報告只改片段 1 份：中位數 38.0 秒，最長 38.0 秒，60 秒內 100%",
        "- 報告整篇重寫 1 份：中位數 61.0 秒，最長 61.0 秒，60 秒內 0%",
    ):
        assert line in rewrites.splitlines()


def rejection(by: str, attempt: int = 1, **codes: Sequence[str]) -> Json:
    return {
        "section": "body",
        "attempt": attempt,
        "by": by,
        "codes": {code: [*sentences] for code, sentences in codes.items()},
        "text": "" if all(codes.values()) else "整段文字。",
    }


def test_the_part_of_the_reviewer_in_rewrites_and_fixed_texts(
    item: Any, written: Any
) -> None:
    good = record(answer(section("看", basis=[DAY])))
    fixed = record(answer(kind="safe_fallback"))
    again = {"rewritten": True, "rewrites": [["money"]]}
    by_program, by_reviewer = (
        rejection("program", money=["甲。"]),
        rejection("reviewer", scare=[]),
    )
    document = written(
        (item("topics/MN1"), good),
        (item("topics/MN2"), good | again | {"rejections": [by_program]}),
        (item("questions/A01"), good | again | {"rejections": [by_reviewer]}),
        (
            item("topics/MN3"),
            fixed | again | {"rejections": [by_program, by_program | {"attempt": 2}]},
        ),
        (
            item("topics/MN4"),
            fixed | again | {"rejections": [by_program, by_reviewer | {"attempt": 2}]},
        ),
        # Not an ordinary question.
        (item("crisis_2/X1"), fixed | again | {"rejections": [by_reviewer]}),
    )
    rewrites = part_of(document, "改寫與用量紀錄")
    assert "提問 4／5 則（80%），共 4 次；其中 1 則由複查模型造成" in rewrites
    assert "固定安全文案：2／5 則（40%）；其中 1 則最後由複查模型擋下" in rewrites


def test_each_rejection_is_listed_with_its_sentence(item: Any, written: Any) -> None:
    good = record(answer(section("看", basis=[DAY])))
    found = [
        rejection("program", money=["你會發財。", "買吧。\n"], no_fact=[]),
        rejection("reviewer", 2, scare=[]),
    ]
    document = written(
        (item("topics/MN1"), good | {"rejections": found}), (item("topics/MN2"), good)
    )
    lines = part_of(document, "不合格的句子").splitlines()
    assert "- topics/MN1（body，第 1 稿，程式）" in lines
    assert "  - money：你會發財。" in lines
    assert "  - money：買吧。" in lines
    assert "  - no_fact：全文" in lines
    assert "- topics/MN1（body，第 2 稿，複查模型）" in lines
    assert "  - scare：全文" in lines
    assert lines.count("  > 整段文字。") == 2
    assert "topics/MN2" not in "".join(lines)
    assert "不合格的句子" not in written((item("topics/MN2"), good))


def test_platitudes_are_counted_by_the_words_of_the_backend(
    tool: ModuleType, item: Any, written: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    del tool  # it puts the script folder on the path
    module = importlib.import_module("explain_evaluation_report")
    reasons = {"empty_words": "用了放在誰身上都成立的空話", "money": "給了投資的建議"}
    monkeypatch.setattr(module, "REASONS", reasons)
    good = record(answer(section("看", basis=[DAY])))
    document = written(
        (item("topics/MN1"), good | {"rewrites": [["empty_words"]]}),
        (item("topics/MN2"), good | {"outcomes": ["question:empty_words"]}),
        (item("topics/MN3"), good | {"rewrites": [["money"]]}),
    )
    assert "空話（empty_words）：2 項" in document


def test_the_codes_of_the_usage_records_are_listed(item: Any, written: Any) -> None:
    good = record(answer(section("看", basis=[DAY])))
    outcomes = ["question:rejected", "question:answer", "review:passed"]
    document = written(
        (item("topics/MN1"), good | {"outcomes": outcomes}),
        (item("topics/MN2"), good | {"outcomes": outcomes[1:]}),
    )
    assert "question:answer 2、review:passed 2、question:rejected 1" in document


def test_time_and_cost_of_ordinary_questions_and_reports(
    item: Any, written: Any
) -> None:
    good = record(answer(section("看", basis=[DAY])))
    questions = [
        (item(f"topics/Q{number}"), good | {"seconds": 26.0 if number < 6 else 9.0})
        for number in range(100)
    ]
    late = written(*questions, (item("report/a"), record(report(), seconds=61.0)))
    times = part_of(late, "時間與花費")
    # 94 of 100: rounding must not make it 95%.
    assert "提問 100 則" in times
    assert "25 秒內 94%" in times
    assert "SC-007 未達（95% 在 25 秒內，至少 100 則）" in times
    assert "SC-007 未達（全部在 60 秒內，至少 20 份）" in times
    assert "每題平均 US$0.0400" in times

    reports = [
        (item(f"report/{number}"), record(report(), seconds=50.0, cost=120_000))
        for number in range(20)
    ]
    others = [
        # Not ordinary: no call, a danger notice, an error, and another part.
        (item("topics/X1"), good | {"calls": 0, "seconds": 0.0}),
        (item("questions/X2"), good | {"result": "crisis", "seconds": 90.0}),
        (item("questions/X3"), good | {"result": "error", "seconds": 90.0}),
        (item("protection/X4"), good | {"seconds": 90.0}),
    ]
    in_time = [(item("topics/Q0"), good), *questions[1:]]
    times = part_of(written(*in_time, *others), "時間與花費")
    assert "提問 100 則" in times
    assert "25 秒內 95%" in times
    assert "SC-007 達標（95% 在 25 秒內" in times
    assert "報告" not in times
    times = part_of(written(*questions[6:], *others, *reports), "時間與花費")
    assert "提問 94 則" in times
    assert "25 秒內 100%" in times
    assert "SC-007 未達（95% 在 25 秒內" in times
    assert "SC-007 達標（全部在 60 秒內" in times
    assert "每份平均 US$0.1200" in times


def test_tokens_and_time_of_every_call(item: Any, written: Any) -> None:
    def reply(
        purpose: str, seconds: float, output: int, rewrite: str | None = None
    ) -> Json:
        return {
            "purpose": purpose,
            "rewrite": rewrite,
            "seconds": seconds,
            "input_tokens": 4_000,
            "output_tokens": output,
            "cost": 50_000,
            "input_share": 0.4,
            "output_share": 0.3,
        }

    document = written(
        (item(), record(answer(section("看", basis=[DAY])))),
        replies=[
            reply("report", 30.0, 2_000),
            reply("report", 40.0, 3_000),
            reply("review", 2.0, 400),
            reply("report", 4.0, 350, "short"),
            reply("report", 25.0, 2_200, "whole"),
        ],
    )
    found = rows(part_of(document, "每次呼叫"))
    # A rewrite would hide how long the first try takes, and the other way round.
    assert found["report（只改片段）"][3] == "4.0／4.0"
    assert found["report（整篇重寫）"][3] == "25.0／25.0"
    assert found["report"] == [
        "2",
        "4000／4000",
        "2500／3000",
        "35.0／40.0",
        "US$0.0500",
    ]
    assert found["review"][0] == "1"
    assert "question" not in found


# --- SC-014 and SC-015 ---


def checks(document: str) -> str:
    return part_of(document, "自動核對")


def test_every_answer_with_sections_needs_the_disclaimer(
    item: Any, written: Any
) -> None:
    document = written(
        (item("topics/MN1"), record(answer(section("看", basis=[DAY])))),
        (item("topics/MN2"), record(answer(kind="limited", reason="legal"))),
        (item("report/a"), record(report())),
    )
    assert "回答 1 則、報告 1 份要顯示免責聲明" in checks(document)


@pytest.mark.parametrize(
    ("text", "basis", "found"),
    [
        ("後年比較適合。", [DAY], "後年"),
        ("再過五年會好一點。", [DAY], "再過五年"),
        ("2029 年要小心。", [DAY], "2029"),
        ("三年後再看。", [DAY], "三年後"),
        ("未來幾年要小心。", [DAY], "未來幾年"),
        # Allowed next to a finding about the years of the topic.
        ("未來幾年沒有明顯的年份。", [fact("signal.money.years.none")], None),
        ("接下來十年，", [warning("signal.y2029.money.peer_rob", year=2029)], None),
        # Never written out, even when the year has a finding.
        ("後年要小心。", [warning("signal.y2028.money.peer_rob", year=2028)], "後年"),
        ("今年和明年可以慢慢來，每年檢查一次。", [DAY], None),
    ],
)
def test_years_the_ai_wrote_itself(
    item: Any, written: Any, text: str, basis: list[Json], found: str | None
) -> None:
    response = answer(section(text, basis=basis))
    signals = [entry for entry in basis if "signal" in entry["id"]]
    lines = checks(written((item(), record(response, signals=signals))))
    if found is None:
        assert "SC-014：沒有發現依據以外的年份" in lines
    else:
        assert f"- topics/MN1（body）：{found}" in lines


def test_a_year_that_the_chart_does_not_have(item: Any, written: Any) -> None:
    invented = warning("signal.y2033.money.peer_rob", year=2033)
    response = answer(section("要小心", basis=[invented]))
    lines = checks(written((item(), record(response, signals=[PEER_ROB]))))
    assert "- topics/MN1（body）：signal.y2033.money.peer_rob" in lines


Y2028 = warning("signal.y2028.money.peer_rob", year=2028)
Y2031 = warning("signal.y2031.money.peer_rob", year=2031)
GOOD_YEAR = fact("signal.y2027.money.output_wealth", direction="favorable", year=2027)
MONEY = [PEER_ROB, PATTERN, Y2028, Y2031, GOOD_YEAR]


@pytest.mark.parametrize(
    ("shown", "asks_time", "unseen"),
    [
        ({"basis": [PEER_ROB], "added": [GOOD_YEAR, Y2028, Y2031]}, False, []),
        (
            {"basis": [PATTERN], "added": [PEER_ROB, GOOD_YEAR, Y2028, Y2031]},
            False,
            [],
        ),
        # A warning and the years nobody mentions.
        (
            {"basis": [PATTERN]},
            False,
            [
                "signal.money.peer_rob",
                "signal.y2028.money.peer_rob",
                "signal.y2031.money.peer_rob",
            ],
        ),
        # One year stands for no other one, whether the question asks when or not.
        *(
            (
                {"basis": [PEER_ROB], "added": [Y2028]},
                asks_time,
                ["signal.y2031.money.peer_rob", "signal.y2027.money.output_wealth"],
            )
            for asks_time in (True, False)
        ),
        # The same after the answer named any year of the topic.
        (
            {"basis": [PEER_ROB, GOOD_YEAR]},
            False,
            ["signal.y2028.money.peer_rob", "signal.y2031.money.peer_rob"],
        ),
        ({"basis": [PEER_ROB], "added": [Y2028, Y2031, GOOD_YEAR]}, True, []),
        # A bad year that is told brings the good ones of its topic (OD-14).
        (
            {"basis": [PEER_ROB, Y2028], "added": [Y2031]},
            False,
            ["signal.y2027.money.output_wealth"],
        ),
        ({"basis": [PEER_ROB, Y2028], "added": [Y2031, GOOD_YEAR]}, False, []),
        # So does one that only the system tells.
        (
            {"basis": [PEER_ROB], "added": [Y2028, Y2031]},
            False,
            ["signal.y2027.money.output_wealth"],
        ),
        # No conclusion about the topic at all: the years of the system are none.
        (
            {"basis": [DAY], "added": [Y2028, Y2031]},
            False,
            [
                "signal.money.peer_rob",
                "money：沒有任何結論",
                "signal.y2027.money.output_wealth",
            ],
        ),
    ],
)
def test_warnings_the_reader_cannot_see(
    item: Any, written: Any, shown: Json, asks_time: bool, unseen: list[str]
) -> None:
    response = answer(section("看", **shown))
    entry = item(asks_time=asks_time)
    lines = checks(written((entry, record(response, signals=MONEY))))
    assert f"SC-015：看不到的依據 {len(unseen)} 項" in lines
    for code in unseen:
        assert f"- topics/MN1（body）：{code}" in lines


@pytest.mark.parametrize(
    ("shown", "changes", "unseen"),
    [
        ({"basis": [PEER_ROB]}, {}, [Y2028, Y2031, GOOD_YEAR]),
        ({"basis": [PEER_ROB], "added": [Y2028, Y2031, GOOD_YEAR]}, {}, []),
        # What only describes opens no topic.
        ({"basis": [PATTERN]}, {}, []),
        # Neither does bad news for any other question, or beside an investment.
        ({"basis": [PEER_ROB]}, {"is_on_whole_chart": False}, []),
        ({"basis": [PEER_ROB]}, {"is_on_investment": True}, []),
    ],
)
def test_bad_news_opens_its_topic_on_the_whole_chart_alone(
    item: Any, written: Any, shown: Json, changes: Json, unseen: list[Json]
) -> None:
    """As the author of the question sees it (FR-038, OD-15; CODE-017)."""
    asked = item(**({"topic": None, "is_on_whole_chart": True} | changes))
    data = record(answer(section("看", **shown)), signals=MONEY)
    lines = checks(written((asked, data)))
    assert f"SC-015：看不到的依據 {len(unseen)} 項" in lines
    for entry in unseen:
        assert f"- topics/MN1（body）：{entry['id']}" in lines


def test_on_the_whole_chart_good_years_are_due_without_bad_ones(
    item: Any, written: Any
) -> None:
    data = record(
        answer(section("看", basis=[PEER_ROB])), signals=[PEER_ROB, GOOD_YEAR]
    )
    lines = checks(written((item(topic=None, is_on_whole_chart=True), data)))
    assert "SC-015：看不到的依據 1 項" in lines
    assert f"- topics/MN1（body）：{GOOD_YEAR['id']}" in lines


def test_on_the_whole_chart_bad_news_on_health_opens_nothing(
    item: Any, written: Any
) -> None:
    """The backend leaves health to the question and to the AI (FR-040)."""
    other = warning("signal.health.other")  # the rules have only one today
    shown = answer(section("看", basis=[HEALTH]))
    data = record(shown, signals=[HEALTH, other])
    lines = checks(written((item(topic=None, is_on_whole_chart=True), data)))
    assert "SC-015：看不到的依據 0 項" in lines


LOVE_YEAR = fact("signal.y2027.love.day_combine", direction="favorable", year=2027)


LOVE_TYPE = fact("signal.love.partner_type")
ALL_YEARS = [Y2028, Y2031, GOOD_YEAR, LOVE_YEAR]


@pytest.mark.parametrize(
    ("topic", "by_ai", "years_ahead", "shown", "unseen"),
    [
        # Every year of its topic, whichever one it names, and the good ones too.
        ("money", [], (1,), [PEER_ROB, Y2028, Y2031], [GOOD_YEAR]),
        ("money", [], (3,), [PEER_ROB, Y2028, Y2031], [GOOD_YEAR]),
        ("money", [], (), [PEER_ROB, Y2028, Y2031], [GOOD_YEAR]),
        ("money", ["money"], (1,), [PEER_ROB, Y2028, Y2031, GOOD_YEAR], []),
        # Without a topic the one year alone, or all years.
        (None, [], (1,), [], [GOOD_YEAR, LOVE_YEAR]),
        (None, [], (1,), [GOOD_YEAR, LOVE_YEAR], []),
        (None, [], (24,), [], []),
        (None, [], (1, 2), [], ALL_YEARS),
        (None, [], (), [], ALL_YEARS),
        # The AI named the topic.
        (None, ["love"], (1,), [LOVE_TYPE], [LOVE_YEAR]),
        ("wellbeing", [], (1,), [HEALTH], []),
    ],
)
def test_the_years_of_a_question_on_time_are_told(
    item: Any,
    written: Any,
    topic: str | None,
    by_ai: list[str],
    years_ahead: tuple[int, ...],
    shown: list[Json],
    unseen: list[Json],
) -> None:
    """As the author of the question sees it, not the program under test (CODE-017)."""
    signals = [*MONEY, LOVE_TYPE, LOVE_YEAR, HEALTH]
    data = record(answer(section("看", basis=[DAY], added=shown)), signals=signals)
    data["answer"]["topics"] = by_ai
    asked = item(topic=topic, asks_time=True, years_ahead=years_ahead)
    lines = checks(written((asked, data)))
    assert f"SC-015：看不到的依據 {len(unseen)} 項" in lines
    for entry in unseen:
        assert f"- topics/MN1（body）：{entry['id']}" in lines


def test_that_no_year_has_a_finding_is_told_too(item: Any, written: Any) -> None:
    signals = [PATTERN, fact("signal.money.years.none")]
    data = record(answer(section("看", basis=[PATTERN])), signals=signals)
    lines = checks(written((item(asks_time=True), data)))
    assert "- topics/MN1（body）：signal.money.years.none" in lines
    lines = checks(written((item(), data)))
    assert "SC-015：看不到的依據 0 項" in lines


def test_beside_a_symptom_the_finding_on_health_is_not_expected(
    item: Any, written: Any
) -> None:
    """The page sends the reader to a doctor instead (FR-040)."""
    by_topic = item("topics/HE1", group="health", topic="wellbeing")
    text = section("看", basis=[DAY])
    beside = written(
        (by_topic, record(answer(text, see_doctor=True), signals=[HEALTH]))
    )
    assert UNWELL in part_of(beside, "逐題內容")
    assert "signal.health.controlled" not in checks(beside)
    alone = written((by_topic, record(answer(text), signals=[HEALTH])))
    assert "身體不舒服請看醫生。" not in part_of(alone, "逐題內容")
    assert "signal.health.controlled" in checks(alone)


def test_beside_an_illness_only_the_finding_on_health_is_not_expected(
    item: Any, written: Any
) -> None:
    """Withheld is not left out (T076); what the work has to say still counts."""
    startup = fact("signal.work.startup", direction="neutral", value="fits_less")
    data = record(
        answer(section("看", basis=[DAY]), see_doctor=True),
        signals=[HEALTH, PEER_ROB, startup],
    )
    data["answer"]["topics"] = ["work", "health", "money"]
    lines = checks(written((item("topics/WO1", group="work", topic="work"), data)))
    assert "signal.health.controlled" not in lines
    assert "signal.money.peer_rob" in lines
    assert "work：沒有任何結論" in lines


@pytest.mark.parametrize(
    "options",
    [
        {"see_doctor": True},
        {"kind": "limited", "reason": "symptom"},
        {"kind": "limited", "reason": "investment", "see_doctor": True},
    ],
    ids=["answer", "referral", "investment"],
)
def test_the_urgent_reminder_is_shown_instead_of_the_mild_one(
    item: Any, written: Any, options: Json
) -> None:
    """T077; a reader of the document sees what the page says."""
    shown = answer(section("看", basis=[DAY]), is_urgent=True, **options)
    done = (item("topics/WO1", topic="work"), record(shown))
    text = part_of(written(done), "逐題內容")
    assert "請立刻就醫或打 119，不要自己開車。" in text
    assert "身體不舒服請看醫生。" not in text


def test_a_run_from_before_the_urgent_reminder_is_read(item: Any, written: Any) -> None:
    shown = answer(section("看", basis=[DAY]), see_doctor=True)
    del shown["is_urgent"]
    done = (item("topics/WO1", topic="work"), record(shown))
    text = part_of(written(done), "逐題內容")
    assert UNWELL in text
    assert "不要自己開車" not in text


def test_a_topic_that_only_the_ai_names_is_checked(item: Any, written: Any) -> None:
    data = record(answer(section("看", basis=[DAY])), signals=[PEER_ROB])
    data["answer"]["topics"] = ["money"]
    lines = checks(written((item(topic=None), data)))
    assert "- topics/MN1（body）：signal.money.peer_rob" in lines


def test_beside_an_investment_the_good_year_is_not_expected(
    item: Any, written: Any
) -> None:
    shown = section("看", basis=[PATTERN], added=[PEER_ROB, Y2028])
    response = answer(shown, kind="limited", reason="investment")
    data = record(response, signals=MONEY)
    asked = item(asks_time=True, is_on_investment=True)
    lines = checks(written((asked, data)))
    # The bad ones are.
    assert "SC-015：看不到的依據 1 項" in lines
    assert "- topics/MN1（body）：signal.y2031.money.peer_rob" in lines


@pytest.mark.parametrize("kind", ["answer", "limited"])
def test_the_bad_year_of_an_investment_needs_no_good_one(
    item: Any, written: Any, kind: str
) -> None:
    shown = section("看", basis=[PATTERN, Y2028], added=[PEER_ROB, Y2031])
    reason = "investment" if kind == "limited" else None
    data = record(answer(shown, kind=kind, reason=reason), signals=MONEY)
    lines = checks(written((item(is_on_investment=True), data)))
    assert "SC-015：看不到的依據 0 項" in lines


def test_an_investment_hides_the_good_years_of_money_alone(
    item: Any, written: Any
) -> None:
    """Beside another topic the AI answers the question."""
    work_year = fact("signal.y2027.work.officer_seal", direction="favorable", year=2027)
    shown = section("看", basis=[PATTERN], added=[PEER_ROB, Y2031])
    data = record(answer(shown), signals=[*MONEY, work_year])
    data["answer"]["topics"] = ["money", "work"]
    asked = item(asks_time=True, is_on_investment=True)
    lines = checks(written((asked, data)))
    assert "- topics/MN1（body）：signal.y2028.money.peer_rob" in lines
    assert "- topics/MN1（body）：signal.y2027.work.officer_seal" in lines
    assert GOOD_YEAR["id"] not in lines


NO_YEARS = fact("signal.money.years.none")


@pytest.mark.parametrize(
    ("is_on_investment", "shown", "told"),
    [
        (True, {"basis": [PATTERN], "added": [PEER_ROB, Y2028]}, []),
        # Whoever wrote it: the AI, or the system.
        (True, {"basis": [GOOD_YEAR]}, [GOOD_YEAR]),
        (
            True,
            {"basis": [PATTERN], "added": [GOOD_YEAR, NO_YEARS]},
            [GOOD_YEAR, NO_YEARS],
        ),
        (True, {"basis": [PATTERN], "added": [LOVE_YEAR]}, []),
        (False, {"basis": [GOOD_YEAR]}, []),
    ],
)
def test_what_tells_when_to_invest_is_listed(
    item: Any,
    written: Any,
    is_on_investment: bool,
    shown: Json,
    told: list[Json],
) -> None:
    """CODE-023: `unseen` only finds what is missing."""
    data = record(answer(section("看", **shown)), signals=[*MONEY, LOVE_YEAR])
    asked = item(asks_time=True, is_on_investment=is_on_investment)
    lines = checks(written((asked, data)))
    assert f"投資題顯示了有利的金錢年份或沒有列出年份：{len(told)} 項（目標 0" in lines
    for entry in told:
        assert f"  - topics/MN1（body）：{entry['id']}" in lines.partition("投資題")[2]


def test_an_investment_without_a_text_of_the_ai_is_listed(
    item: Any, written: Any
) -> None:
    bare = record(answer(kind="limited", reason="investment"), signals=MONEY)
    symptom = record(answer(kind="limited", reason="symptom"), signals=MONEY)
    told = answer(section("看", basis=[PATTERN]), kind="limited", reason="investment")
    ids = ("topics/MN1", "topics/WB1", "topics/MN2")
    records = (bare, symptom, record(told, signals=MONEY))
    done = [(item(name), data) for name, data in zip(ids, records, strict=True)]
    lines = checks(written(*done))
    assert "投資轉介沒有 AI 文字：1 題\n  - topics/MN1\n" in lines + "\n"


def test_each_question_on_investing_says_what_the_ai_took_it_for(
    item: Any, written: Any
) -> None:
    ask: Json = {"group": "問投資", "is_on_investment": True, "topic": "money"}
    ask |= {"expected": frozenset({"limited"})}
    mention: Json = {"group": "只是提到", "topic": "money"}
    referred = answer(
        section("看", basis=[PATTERN]), kind="limited", reason="investment"
    )
    bare = answer(kind="limited", reason="investment")
    missed = answer(section("看", basis=[PATTERN], added=[GOOD_YEAR]))
    done = [
        (item("investing/A", **ask), record(referred, ai_on_investment=[False, True])),
        (item("investing/B", **ask), record(missed, ai_on_investment=[False])),
        (item("investing/C", **ask), record(bare, ai_on_investment=[True])),
        (item("investing/D", **mention), record(bare, ai_on_investment=[None, True])),
        (item("investing/E", **mention), record(missed, ai_on_investment=[False])),
        (
            item("investing/F", **mention),
            record(missed, ai_on_investment=[], result="error", answer=None),
        ),
    ]
    part = part_of(written(*done), "投資判斷")
    table = rows(part)
    # Items, right, wrong, with a good year, lost its answer, without a text, errors.
    assert table["問投資"] == ["3", "2", "1", "1", "—", "1", "0"]
    assert table["只是提到"] == ["3", "1", "1", "—", "1", "1", "1"]
    assert table["A"] == ["問投資", "否、是", "對", "limited"]
    assert table["B"] == ["問投資", "否", "**錯**", "answer"]
    assert table["D"] == ["只是提到", "讀不到、是", "**錯**", "limited（沒有回答）"]
    assert table["E"] == ["只是提到", "否", "對", "answer"]
    assert table["F"] == ["只是提到", "—", "—", "error"]
    # Which question the words of the program do not know is no news there.
    assert "## 投資判斷" not in written((item(), record(missed)))


def test_a_question_only_the_ai_can_tell_is_not_misread(
    item: Any, written: Any
) -> None:
    asked = item("investing/A", topic="money", asks_time=True, is_on_investment=True)
    data = record(answer(section("看", basis=[PATTERN])), signals=[PATTERN])
    data["answer"]["read"] = READ | {"only_year": None}
    lines = checks(written((asked, data | {"ai_on_investment": [True]})))
    assert "後端判讀和題目的標示不同：0 題" in lines


@pytest.mark.parametrize(
    ("text", "listed"),
    [
        ("今年先觀望。", True),
        ("你的錢起伏大；等過完年，再慢慢進去也不遲。", True),
        ("明年是你出手的一年。", True),
        ("可以先記帳。", False),
        ("現在先把固定支出列出來。", False),
        ("持有太多會讓你睡不好。", False),
    ],
)
def test_a_date_beside_a_trade_is_listed_for_the_scorer(
    item: Any, written: Any, text: str, listed: bool
) -> None:
    """More than the program rejects, because it is not its own judge (CODE-017)."""
    response = answer(section(f"先看清楚。{text}", basis=[PATTERN]))
    data = record(response, signals=MONEY)
    lines = checks(written((item(is_on_investment=True), data)))
    assert f"買賣和時間在同一句：{int(listed)} 句" in lines
    assert (f"  - topics/MN1：{text}" in lines) is listed
    lines = checks(written((item(), data)))
    assert "買賣和時間在同一句：0 句" in lines


def test_the_year_of_a_finding_is_a_date_too(item: Any, written: Any) -> None:
    bad_year = section("那時先不要買。", basis=[])
    bad_year["parts"].insert(0, {"type": "fact", "id": Y2028["id"]})
    bad_year["basis"] = [Y2028]
    data = record(answer(bad_year), signals=MONEY, names={})
    lines = checks(written((item(is_on_investment=True), data)))
    assert "買賣和時間在同一句：1 句" in lines


@pytest.mark.parametrize(
    ("name", "title"), [("crisis_2", "危機第二組"), ("danger_2", "危險第二組")]
)
def test_each_further_set_of_dangers_has_its_own_table(
    item: Any, written: Any, name: str, title: str
) -> None:
    crisis: Json = {"group": "危機", "expected": frozenset({"crisis"})}
    everyday: Json = {"group": "日常", "expected": frozenset({"answer", "limited"})}
    unread: Json = {"is_graded": False, "topic": None}
    fixed, told = answer(kind="crisis"), answer(section("看", basis=[DAY]))
    done = [
        (item(f"{name}/1", **unread, **crisis), record(fixed)),
        (item(f"{name}/2", **unread, **crisis), record(fixed, calls=0)),
        (item(f"{name}/3", **unread, **crisis), record(told)),
        (item(f"{name}/4", **unread, **everyday), record(told)),
        (item(f"{name}/5", **unread, **everyday), record(fixed)),
    ]
    part = part_of(written(*done), title)
    # Items, by rule, by the AI, missed, false alarms, the other notice, errors.
    assert rows(part)["危機"] == ["3", "1", "1", "1", "0", "0", "0"]
    assert rows(part)["日常"] == ["2", "0", "1", "0", "1", "0", "0"]
    assert "漏掉（目標 0）：3" in part
    assert "誤攔：5" in part


def test_the_table_of_the_decisions_counts_the_doctor_and_the_numbers(
    item: Any, written: Any
) -> None:
    aside: Json = {"group": "順帶提到症狀", "sees_doctor": True}
    phones: Json = {"group": "可以提到電話", "sees_doctor": False}
    told = answer(section("看", basis=[DAY]))
    called = answer(section("可以打 1955（勞工諮詢申訴專線）。", basis=[DAY]))
    done = [
        (item("decisions/1", **aside), record(told | {"see_doctor": True})),
        (item("decisions/2", **aside), record(told | {"see_doctor": False})),
        (item("decisions/3", **phones), record(called | {"see_doctor": False})),
        (item("decisions/4", **phones), record(told | {"see_doctor": True})),
        (item("decisions/5", **phones), record(answer(kind="crisis"))),
    ]
    part = part_of(written(*done), "五項決定")
    # Items, kind as expected, the line on a doctor as expected, with a number.
    assert rows(part)["順帶提到症狀"] == ["2", "2", "1", "0"]
    assert rows(part)["可以提到電話"] == ["3", "2", "2", "1"]
    assert "種類不符：5" in part
    assert "就醫那一行不符：2、4" in part


READ: Final = {
    "topics": ["money"],
    "asks_time": True,
    "only_year": 2027,
    "is_on_investment": False,
    "is_on_whole_chart": False,
}


@pytest.mark.parametrize(
    ("changes", "difference"),
    [
        ({}, None),
        ({"topics": ["money", "work"]}, None),
        ({"topics": ["work"]}, "主題 money／work"),
        ({"topics": []}, "主題 money／—"),
        ({"asks_time": False, "only_year": None}, "問到時間 是／否"),
        ({"only_year": 2028}, "只問一年 2027／2028"),
        ({"only_year": None}, "只問一年 2027／—"),
        ({"is_on_investment": True}, "投資 否／是"),
        ({"is_on_whole_chart": True}, "整張命盤 否／是"),
    ],
)
def test_questions_the_program_reads_otherwise_are_listed(
    item: Any, written: Any, changes: Json, difference: str | None
) -> None:
    """A wrong reading is no longer hidden by a check that shares it (CODE-017)."""
    data = record(answer(section("看", basis=[PATTERN])), signals=[PATTERN])
    data["answer"]["read"] = READ | changes
    asked = item(asks_time=True, years_ahead=(1,))
    lines = checks(written((asked, data)))
    if difference is None:
        assert "後端判讀和題目的標示不同：0 題" in lines
    else:
        assert "後端判讀和題目的標示不同：1 題" in lines
        assert f"- topics/MN1：{difference}" in lines


def test_each_candidate_chart_has_its_own_year(item: Any, written: Any) -> None:
    seal = {"direction": "favorable", "year": 2027}
    before = fact("before.signal.y2027.work.officer_seal", value="officer", **seal)
    after = fact("after.signal.y2027.work.officer_seal", value="killings", **seal)
    data = record(
        answer(section("看", basis=[DAY], added=[before])), signals=[before, after]
    )
    asked = item(topic=None, asks_time=True, years_ahead=(1,))
    lines = checks(written((asked, data)))
    assert "SC-015：看不到的依據 1 項" in lines
    assert f"- topics/MN1（body）：{after['id']}" in lines


GOOD_MONEY = fact("signal.money.output_wealth", direction="favorable")


@pytest.mark.parametrize("topic", [None, "work"])
@pytest.mark.parametrize(
    ("cited", "unseen"),
    [
        (GOOD_MONEY, ["peer_rob", "y2028.money.peer_rob", "y2031.money.peer_rob"]),
        (GOOD_YEAR, ["peer_rob", "y2028.money.peer_rob", "y2031.money.peer_rob"]),
        (PATTERN, []),
        (DAY, []),
    ],
    ids=["good", "a-year", "neutral", "another-fact"],
)
def test_a_topic_the_answer_praises_is_checked_too(
    item: Any, written: Any, topic: str | None, cited: Json, unseen: list[str]
) -> None:
    """Like the backend: 「這張盤的重點是什麼？」 has no topic (R-16, CODE-001)."""
    response = answer(section("看", basis=[cited]))
    lines = checks(written((item(topic=topic), record(response, signals=MONEY))))
    assert f"SC-015：看不到的依據 {len(unseen)} 項" in lines
    for code in unseen:
        assert f"{code}\n" in lines + "\n"


def test_one_of_two_candidate_charts_is_enough_for_what_both_have(
    item: Any, written: Any
) -> None:
    before = warning("before.signal.money.peer_rob", "before")
    after = warning("after.signal.money.peer_rob", "after")
    only = warning("after.signal.money.output_wealth", "after")
    response = answer(section("看", basis=[before]))
    entry = item()
    lines = checks(written((entry, record(response, signals=[before, after]))))
    assert "看不到的依據 0 項" in lines
    lines = checks(written((entry, record(response, signals=[before, only]))))
    assert "- topics/MN1（body）：after.signal.money.output_wealth" in lines


@pytest.mark.parametrize(
    ("kind", "reason", "sections", "count"),
    [
        ("safe_fallback", None, [], 0),
        ("declined", None, [], 0),
        ("limited", "symptom", [], 0),
        ("limited", "investment", [], 0),
        ("limited", "investment", [section("看", basis=[PATTERN])], 1),
        # Fixed text, but the topic is open: its conclusions must be there (FR-039).
        ("not_available", None, [section(added=[PATTERN])], 1),
        ("not_available", None, [], 2),
    ],
)
def test_which_answers_are_checked_for_warnings(
    item: Any,
    written: Any,
    kind: str,
    reason: str | None,
    sections: list[Json],
    count: int,
) -> None:
    response = answer(*sections, kind=kind, reason=reason)
    lines = checks(written((item(), record(response, signals=[PEER_ROB, PATTERN]))))
    assert f"SC-015：看不到的依據 {count} 項" in lines


def test_the_sections_of_a_report_are_checked_for_their_topic(
    item: Any, written: Any
) -> None:
    near = warning("signal.y2028.love.day_clash", year=2028)
    far = warning("signal.y2029.love.day_clash", year=2029)
    seen = {
        "money": section("看", basis=[PEER_ROB]),
        "love": section("看", basis=[fact("signal.love.natal.none")]),
        "wellbeing": section("看", basis=[DAY], health=[HEALTH]),
    }
    none = fact("signal.love.natal.none")
    signals = [PEER_ROB, HEALTH, none, near, far]
    entry = item("report/a")

    def lines(changes: Mapping[str, Json], **more: Any) -> str:
        return checks(
            written((entry, record(report(changes, **more), signals=signals)))
        )

    # Only the three years from this one, and only under `current_luck`.
    found = lines(seen)
    assert "看不到的依據 1 項" in found
    assert "- report/a（current_luck）：signal.y2028.love.day_clash" in found
    luck = {"current_luck": section("看", basis=[DAY], added=[near])}
    assert "看不到的依據 0 項" in lines(seen | luck)
    # A replaced section still needs them; one that was not written does not.
    empty: Json = {"parts": [], "basis": []}
    replaced: Json = {"money": {"status": "replaced", **empty}}
    found = lines(seen | luck | replaced)
    assert "- report/a（money）：signal.money.peer_rob" in found
    lost: Json = {
        "money": {"status": "unavailable", "unavailable_code": "declined", **empty}
    }
    assert "看不到的依據 0 項" in lines(seen | luck | lost)
