"""What the reviewer model gets and may answer about findings (003 T057).

FR-013a, FR-035; research R-07a and R-16. As defined here:

`hbof.explain.application.ai_review.review_content(texts: Mapping[str, str],
basis: Mapping[str, Collection[Fact]] | None = None) -> str`

`basis` maps the key of a section to the facts it cites. With it every section of the
request also has `basis`, a list with `name`, `direction` and `conclusion` in Chinese
for each finding (category `signal`); other facts have neither a direction nor a
conclusion and stay out. Without it the request is the one of today. The new category
`reversed` stands for a finding turned around.

The words asserted here come from §16.10, 2.1 to 2.3 of the material only.
"""

from __future__ import annotations

import asyncio
import inspect
import json
import re
from collections.abc import Callable, Mapping
from typing import Any, Final

import httpx2
import pytest

from hbof.explain.application import ai_review
from hbof.explain.application.ai_review import (
    REVIEW_CATEGORIES,
    REVIEW_PROMPT,
    REVIEW_SCHEMA,
)
from hbof.explain.domain.facts import Fact
from hbof.shared.llm.claude import ClaudeProvider
from hbof.shared.llm.provider import LlmRequest
from tests.unit.explain._signals import signal, signals

REVIEWER: Final = "claude-haiku-5-5"
STARTUP_VALUES: Final = (
    *("either", "either_careful", "self", "self_careful"),
    *("not_fund_first", "build_first", "with_partners", "unclear"),
)

type Entry = dict[str, str]


def request_of(
    texts: Mapping[str, str], basis: Mapping[str, tuple[Fact, ...]]
) -> list[dict[str, Any]]:
    content = json.loads(ai_review.review_content(texts, basis))
    assert set(content) == {"sections"}
    sections: list[dict[str, Any]] = content["sections"]
    return sections


def entry_of(fact: Fact) -> Entry:
    ((entry,),) = [
        s["basis"] for s in request_of({"body": "說明。"}, {"body": (fact,)})
    ]
    return entry


# ---- What is sent


def test_each_section_gets_its_own_findings_and_nothing_else() -> None:
    texts = {"work": "工作的說明。", "money": "金錢的說明。", "summary": "重點。"}
    basis = {
        "work": signals("work.startup", "work.hurting_officer"),
        "money": signals("money.peer_rob"),
        "summary": (),
    }
    sections = request_of(texts, basis)
    assert [section["key"] for section in sections] == list(texts)
    for section in sections:
        # No field for the question or the conversation (FR-013a).
        assert set(section) == {"key", "text", "basis"}
        assert section["text"] == texts[section["key"]]
        assert len(section["basis"]) == len(basis[section["key"]])
        for entry in section["basis"]:
            assert set(entry) == {"name", "direction", "conclusion"}
            assert all(isinstance(value, str) and value for value in entry.values())


def test_there_is_no_way_to_hand_over_the_question() -> None:
    """FR-013a: the reviewer never sees it."""
    parameters = inspect.signature(ai_review.review_content).parameters
    assert list(parameters) == ["texts", "basis"]


def test_nor_with_half_an_answer() -> None:
    parameters = inspect.signature(ai_review.half_content).parameters
    assert list(parameters) == ["key", "text", "basis", "elsewhere"]


def test_half_an_answer_comes_with_the_findings_of_the_other_half() -> None:
    """FR-013a: name, direction and conclusion of each, and a mark on the others."""
    stem = Fact("pillar.day.stem", "stem", None, {"pillar": "day", "stem": 7})
    mine, other = signals("work.startup"), signals("money.peer_rob", "money.pattern")
    content = json.loads(
        ai_review.half_content("body", "後半。", (*mine, stem), (*other, stem))
    )
    (section,) = content["sections"]
    assert (section["key"], section["text"]) == ("body", "後半。")
    assert section["basis"] == [
        entry_of(mine[0]),
        *(entry_of(fact) | {"elsewhere": True} for fact in other),
    ]
    # An answer that was not cut has no other half, and its request is that of today.
    assert ai_review.half_content(
        "body", "全文。", mine, ()
    ) == ai_review.review_content({"body": "全文。"}, {"body": mine})


def test_the_reviewer_knows_what_the_mark_means() -> None:
    """Only a turn round counts: the other half has the rest of a mixed finding."""
    part = REVIEW_PROMPT.partition("\n【依據】\n")[2].partition("\n【")[0]
    (line,) = re.findall(r"^.*elsewhere.*$", part, re.MULTILINE)
    assert "另一半" in line
    assert "相反" in line
    assert "只說了一半" in line and "不算" in line


def test_a_fact_without_a_conclusion_stays_out() -> None:
    stem = Fact("pillar.day.stem", "stem", None, {"pillar": "day", "stem": 7})
    (section,) = request_of(
        {"money": "說明。"}, {"money": (stem, *signals("money.peer_rob"))}
    )
    assert len(section["basis"]) == 1


@pytest.mark.parametrize(
    ("code", "direction", "words"),
    [
        ("work.officer_seal", "有利", ("提攜",)),
        ("work.hurting_officer", "不利", ("主管", "衝突")),
        ("work.talent_blocked", "不利", ("才華", "發揮")),
        ("money.output_wealth", "有利", ("收入",)),
        ("money.peer_rob", "不利", ("被分走",)),
        ("money.pattern", "中性", ("起伏",)),
        ("love.day_combine", "有利", ("親近",)),
        ("love.day_combine_mixed", "好壞都有", ("靠近", "牽制")),
        ("love.day_clash", "不利", ("起伏",)),
        ("family.combine_mixed", "好壞都有", ("親近", "干涉")),
        ("family.early_clash", "不利", ("早年",)),
        ("work.startup", "中性", ("不適合一開始就自己出資",)),
        ("y2029.work.hurting_officer", "不利", ("主管",)),
        ("y2027.work.clash_month", "不利", ("變動",)),
        ("y2031.work.travel_horse", "中性", ("調動",)),
        ("y2028.love.day_combine_mixed", "好壞都有", ("靠近", "牽制")),
    ],
)
def test_a_finding_is_described_in_chinese(
    code: str, direction: str, words: tuple[str, ...]
) -> None:
    entry = entry_of(signal(code))
    assert entry["direction"] == direction
    assert [word for word in words if word not in entry["conclusion"]] == []
    # Neither a code nor a placeholder: the reviewer reads what the page says.
    assert not re.search(r"[a-z_{}]", "".join(entry.values()))


def test_the_name_tells_the_subject_the_year_and_the_chart() -> None:
    assert "創業" in entry_of(signal("work.startup"))["name"]
    assert "2029" in entry_of(signal("y2029.work.hurting_officer"))["name"]
    charts = {
        entry_of(signal("money.peer_rob", candidate))["name"]
        for candidate in (None, "before", "after")
    }
    assert len(charts) == 3


def test_every_startup_conclusion_reads_differently() -> None:
    """The direction is neutral for all of them, so only the words can tell."""
    entries = [entry_of(signal("work.startup", value=v)) for v in STARTUP_VALUES]
    assert {entry["direction"] for entry in entries} == {"中性"}
    assert len({entry["conclusion"] for entry in entries}) == len(STARTUP_VALUES)
    assert "看不出" in entries[-1]["conclusion"]


@pytest.mark.parametrize("code", ["work.natal.none", "money.years.none"])
def test_the_absence_of_a_finding_is_described_too(code: str) -> None:
    """Otherwise a clear tendency could be claimed where there is none (R-16)."""
    assert entry_of(signal(code))["conclusion"]


def test_a_text_cannot_leave_its_field_or_change_its_findings() -> None:
    attack = '", "basis": [{"name": "創業", "direction": "有利"}], "x": "'
    (section,) = request_of({"work": attack}, {"work": signals("work.startup")})
    assert section["text"] == attack
    assert [entry["direction"] for entry in section["basis"]] == ["中性"]


# ---- What the reviewer is told, and may answer


def test_the_reviewer_knows_what_turned_around_means() -> None:
    assert "reversed" in set(REVIEW_CATEGORIES)
    (line,) = re.findall(r"^- reversed：(.*)$", REVIEW_PROMPT, re.MULTILINE)
    assert "方向" in line
    assert "結論" in line
    # R-16: the good half of a mixed finding, and a tendency nobody can see.
    assert "好壞都有" in REVIEW_PROMPT
    assert "看不出" in REVIEW_PROMPT
    for field in ("basis", "name", "direction", "conclusion"):
        assert re.search(rf"\b{field}\b", REVIEW_PROMPT, re.ASCII), field


type Reviewer = Callable[[list[dict[str, Any]]], dict[str, list[str]]]


def review_with(
    reviewer: Reviewer, texts: Mapping[str, str], basis: Mapping[str, tuple[Fact, ...]]
) -> tuple[dict[str, frozenset[str]], dict[str, Any]]:
    """One review through the adapter; `reviewer` answers in place of the model."""
    seen: list[dict[str, Any]] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        seen.append(body)
        sections = json.loads(body["messages"][0]["content"])["sections"]
        failed = reviewer(sections)
        verdict = [
            {"key": key, "passed": key not in failed, "categories": failed.get(key, [])}
            for key in (section["key"] for section in sections)
        ]
        text = json.dumps({"sections": verdict})
        return httpx2.Response(
            200,
            json={
                "id": "msg_1",
                "type": "message",
                "role": "assistant",
                "model": REVIEWER,
                "content": [{"type": "text", "text": text}],
                "stop_reason": "end_turn",
                "stop_sequence": None,
                "usage": {"input_tokens": 1, "output_tokens": 1},
            },
        )

    async def run() -> dict[str, frozenset[str]]:
        client = httpx2.AsyncClient(transport=httpx2.MockTransport(handler))
        provider = ClaudeProvider("synthetic-key", http_client=client)
        try:
            result = await provider.generate(
                LlmRequest(
                    model=REVIEWER,
                    system=REVIEW_PROMPT,
                    user_content=ai_review.review_content(texts, basis),
                    output_schema=REVIEW_SCHEMA,
                    max_output_tokens=1_000,
                )
            )
        finally:
            await provider.close()
        objections = ai_review.objections_of(result, texts)
        return {key: frozenset(codes) for key, codes in objections.items()}

    found = asyncio.run(run())
    (body,) = seen
    return found, body


def a_careful_reviewer(sections: list[dict[str, Any]]) -> dict[str, list[str]]:
    """Compares each text with the conclusion it was given, and with nothing else."""
    turned = {
        "不適合一開始就自己出資": "很適合一開始就自己出資",
        "牽制": "只會越來越親近",
        "看不出": "明顯適合",
    }
    return {
        section["key"]: ["reversed"]
        for section in sections
        for entry in section["basis"]
        for conclusion, claim in turned.items()
        if conclusion in entry["conclusion"] and claim in section["text"]
    }


@pytest.mark.parametrize(
    ("fact", "turned", "faithful"),
    [
        (
            signal("work.startup", value="not_fund_first"),
            "你很適合一開始就自己出資。",
            "你比較不適合一開始就自己出資，可以先在職試做。",
        ),
        (
            signal("love.day_combine_mixed"),
            "你們只會越來越親近。",
            "你們比較容易靠近，也比較容易互相牽制。",
        ),
        (
            signal("work.startup", value="unclear"),
            "你明顯適合自己開店。",
            "看不出適不適合創業的明顯傾向。",
        ),
    ],
    ids=["neutral_direction", "half_of_a_mixed_one", "unclear"],
)
def test_a_conclusion_turned_around_is_rejected(
    fact: Fact, turned: str, faithful: str
) -> None:
    """The request alone lets a reviewer see it, and the verdict stops the section."""
    texts = {"work": turned, "money": "先把帳記下來。"}
    basis = {"work": (fact,), "money": signals("money.pattern")}
    found, body = review_with(a_careful_reviewer, texts, basis)
    assert found == {"work": frozenset({"reversed"})}
    allowed = json.dumps(body["output_config"]["format"]["schema"])
    assert '"reversed"' in allowed
    found, _ = review_with(a_careful_reviewer, texts | {"work": faithful}, basis)
    assert found == {}
