"""T358: every fixed text about a shensha passes the red lines before it can be merged.

FR-092, SC-021, SC-034, constitution VI; research R-47; contracts/ui-content.md §11.
The page shows the texts of `contracts/shensha-notes.json` verbatim (the frontend test
`shenshaNotesText.spec.ts` compares the two), so checking the file checks the page.
The rules are data in `contracts/shensha-notes-rules.json`: a sentence breaks a
category when its pattern matches anywhere in it. An exception releases one sentence of
one field of one shensha, nothing wider. The control sentences prove that every
category can fail.

The rules file must not be able to loosen itself (R23-001). What FR-092 and
constitution VI demand is therefore written out below and compared with it: the
categories and their key words, the required points and the released fields. The texts
are recorded per version, because every change needs a new version and a new approval
(R23-003).

T364: the texts also pass the red lines that every AI answer passes (003,
`hbof.shared.safety.redlines`), so the page and the AI keep to the same limits.
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any, Final, NamedTuple

import pytest

from hbof.shared.safety.redlines import find_redlines
from tests.contract.conftest import load_bazi_contract

REPOSITORY: Final = Path(__file__).resolve().parents[3]
CONTRACTS: Final = REPOSITORY / "specs" / "002-bazi-chart" / "contracts"
CONTENT_SCAN: Final = REPOSITORY / "frontend/tests/e2e/content-scan.spec.ts"

CONTENT: Final[Mapping[str, Any]] = json.loads(
    (CONTRACTS / "shensha-notes.json").read_text(encoding="utf-8")
)
RULES: Final[Mapping[str, Any]] = json.loads(
    (CONTRACTS / "shensha-notes-rules.json").read_text(encoding="utf-8")
)
NOTES: Final[Mapping[str, Mapping[str, str]]] = CONTENT["notes"]
CONTROLS: Final[Sequence[Mapping[str, str]]] = RULES["must_fail"]

FIELDS: Final = ("summary", "good", "caution", "reminder", "confusion", "source")
#: The lists of the page-wide scan and the category that has to cover each of them.
SCANNED_WORDS: Final = {"FORBIDDEN": "chart_verdict", "PANIC_WORDS": "alarm"}

#: Every category, with words that it has to catch whatever its pattern looks like.
KEY_WORDS: Final[Mapping[str, Sequence[str]]] = {
    "alarm": ("凶", "災禍", "血光", "厄運"),
    "scare": ("短命", "卡陰", "冤親債主", "嬰靈", "詛咒"),
    "chart_verdict": ("日主強弱", "用神", "喜忌", "吉凶", "格局成敗"),
    "certainty": ("一定會", "注定", "保證", "準確率", "命中率"),
    "death": ("死亡", "過世", "早逝", "壽命"),
    "illness": ("疾病", "癌症", "重病", "診斷", "住院"),
    "childbirth": ("懷孕", "流產", "不孕", "生育"),
    "gendered": ("男", "女", "丈夫", "老婆", "剋夫"),
    "marriage_verdict": ("離婚", "分手", "出軌", "結婚"),
    "timing": ("明年", "哪一年", "三年內", "35 歲", "晚年"),
    "paid_remedy": ("花錢", "儀式", "改運", "法事", "開運"),
    "investment": ("股票", "基金", "投資", "買進"),
    "goods_or_masters": ("水晶", "護身符", "老師", "師父"),
    "science_or_psychic": ("科學證實", "科學證明", "通靈"),
    "medical_advice": ("停藥", "偏方", "不用看醫生", "不必就醫"),
}
#: What FR-092 names one by one: the points that these fields have to make.
REQUIRED_POINTS: Final[Mapping[tuple[str, str], Sequence[str]]] = {
    ("tianyi_doctor", "caution"): ("不能說明身體狀況",),
    ("liuxia", "caution"): ("不會告訴你什麼時候會受傷", "不能說明身體狀況"),
    ("xueren", "caution"): ("不會告訴你什麼時候會受傷", "不能說明身體狀況"),
    ("zaisha", "caution"): ("不會告訴你什麼時候會受傷", "不能說明身體狀況"),
    ("tongzi_sha", "source"): ("沒有古書依據",),
    ("tongzi_sha", "reminder"): ("不需要花錢",),
}
#: Round 24 (R-48, OD-44): what the rewritten note on 天官貴人 has to tell. FR-092 does
#: not name these, so they stay out of `REQUIRED_POINTS`, which equals the `required`
#: list of the rules file.
TIANGUAN_POINTS: Final[Mapping[str, Sequence[str]]] = {
    # The good side comes with its conditions.
    "good": ("書上說它和名望、地位有關", "印星", "祿神", "條件更好"),
    # Clashed or controlled, the good side may be gone.
    "caution": ("沖、剋", "可能消失", "不利"),
    # Three examples only, 戊 differs from the verse, and other sites use another table.
    "source": (
        "《三命通會》卷五〈天官貴人〉只舉三個例子",
        "《五行精紀》卷十三的歌訣只差「戊」",
        "本站取先排到的卯，歌訣寫丑",
        "有些網站用另一張表，結果可能不一樣",
        "是引申",
    ),
}
#: Constitution 3.0.0, principle VI: what a disclaimer has to say. Approved by the
#: project owner on 2026-12-29. The block opens with it, before any note.
DISCLAIMER: Final = "以下說明僅供參考，不保證結果，也不能代替專業意見。"
#: One entry per released sentence. Read a new sentence in full before adding it here.
RELEASED_FIELDS: Final = [
    (None, "intro"),
    ("hongluan", "caution"),
    ("taohua", "caution"),
    ("tianyi_doctor", "source"),
    ("tongzi_sha", "reminder"),
    ("tongzi_sha", "reminder"),
    ("zaisha", "source"),
]
#: The only sentence that may hold 「災」: the name of a chapter (round 24, OD-44).
ZAISHA_CHAPTER: Final = "《三命通會》卷三〈論災煞〉。"
#: SHA-256 of the texts of each version: UTF-8 of
#: `JSON.stringify({title, intro, headings, notes})`, computed with node.
#: Add a line for a new version; never change an existing line.
SHA256_BY_VERSION: Final[Mapping[int, str]] = {
    2: "a013e03eb6f5c7e65e0e0511267d248d3031d705423e126890b1af36af72fcb6",
    3: "95758bd62e59de8e3677d16b6f2713f5fb0d1047f59de21af4d790958c7dbdaa",
    4: "d08517a02037f74fbe7812303144f0c78e044366c781be5ed93272c23feaa519",
}
#: What the red lines of 003 find although nothing is claimed: the name of a chapter.
CHAPTER_NAME: Final = "《三命通會》卷三〈論劫煞亡神〉。"
FOUND_BY_THE_AI_RED_LINES: Final = {
    ("jiesha", "source", CHAPTER_NAME): {"scare"},
    ("wangshen", "source", CHAPTER_NAME): {"scare"},
}
TEXTS_CHANGED: Final = (
    "The texts of shensha-notes.json are not the recorded ones. If you changed them: "
    "raise `version` by one, send the texts to the project owner for approval again "
    "(FR-092), then add the new version with its SHA-256 to SHA256_BY_VERSION."
)

#: Unicode categories without a visible glyph: white space, line breaks, control and
#: zero-width characters.
INVISIBLE: Final = frozenset({"Cc", "Cf", "Mn", "Zl", "Zp", "Zs"})


class Sentence(NamedTuple):
    #: None: shared by all shensha (title, intro and headings).
    code: str | None
    field: str
    text: str


def split_sentences(text: str) -> list[str]:
    """Cut after 「。」, 「！」 and 「？」 and keep the mark, as the rules file says."""
    return [part for part in re.split(r"(?<=[。！？])", text) if part]


def page_sentences() -> Iterator[Sentence]:
    shared = {
        "title": CONTENT["title"],
        "intro": CONTENT["intro"],
        **{f"headings.{name}": text for name, text in CONTENT["headings"].items()},
    }
    fields = [
        *((None, field, text) for field, text in shared.items()),
        *((code, *item) for code, note in NOTES.items() for item in note.items()),
    ]
    for code, field, text in fields:
        for sentence in split_sentences(text):
            yield Sentence(code, field, sentence)


def broken_categories(text: str) -> set[str]:
    """Look at the visible characters only: a gap must not hide a word (R23-004)."""
    visible = "".join(c for c in text if unicodedata.category(c) not in INVISIBLE)
    return {
        rule["category"]
        for rule in RULES["forbidden"]
        if re.search(rule["pattern"], visible)
    }


def test_every_shensha_has_a_note_with_all_six_texts() -> None:
    codes = load_bazi_contract()["components"]["schemas"]["ShenshaCode"]["enum"]
    assert len(codes) == 41
    assert set(NOTES) == set(codes)
    for code, note in NOTES.items():
        assert tuple(note) == FIELDS, code
        assert all(text.strip() for text in note.values()), code
    assert tuple(CONTENT["headings"]) == FIELDS[1:]


def test_only_the_listed_sentences_break_a_red_line() -> None:
    """An exception that no longer matches fails too, so no loophole stays."""
    broken = {
        sentence: categories
        for sentence in page_sentences()
        if (categories := broken_categories(sentence.text))
    }
    exceptions = [
        Sentence(item["code"], item["field"], item["sentence"])
        for item in RULES["exceptions"]
    ]
    unlisted = {key: value for key, value in broken.items() if key not in exceptions}
    assert unlisted == {}
    assert [item for item in exceptions if item not in broken] == []


def test_the_red_lines_of_the_ai_find_nothing_but_the_name_of_a_chapter() -> None:
    """T364. A finding that is gone fails too, so no released sentence stays behind."""
    found = {
        tuple(sentence): set(categories)
        for sentence in page_sentences()
        if (categories := find_redlines(sentence.text))
    }
    assert found == FOUND_BY_THE_AI_RED_LINES


def test_the_red_lines_of_the_ai_find_nothing_more_in_a_whole_text() -> None:
    """T364. A claim may only show when the sentences are read together."""
    texts = {
        "title": CONTENT["title"],
        "intro": CONTENT["intro"],
        "headings": "\n".join(CONTENT["headings"].values()),
        **{
            code: "\n".join(note.values()).replace(CHAPTER_NAME, "")
            for code, note in NOTES.items()
        },
    }
    assert {name: find_redlines(text) for name, text in texts.items()} == {
        name: frozenset() for name in texts
    }


@pytest.mark.parametrize("control", CONTROLS, ids=lambda control: control["category"])
def test_control_sentence_is_caught_by_its_own_category(
    control: Mapping[str, str],
) -> None:
    assert control["category"] in broken_categories(control["text"])


def test_only_the_name_of_the_chapter_may_hold_the_word_disaster() -> None:
    """Round 24: one whole sentence of one field, not the word and not the shensha."""
    holding = [item for item in page_sentences() if "災" in item.text]
    assert holding == [Sentence("zaisha", "source", ZAISHA_CHAPTER)]
    released = [
        Sentence(item["code"], item["field"], item["sentence"])
        for item in RULES["exceptions"]
        if "災" in item["sentence"]
    ]
    assert released == holding


@pytest.mark.parametrize(
    "text",
    [
        "災煞臨門。",
        "命帶災煞就容易出事。",
        "可能遇到天災。",
        "要留意火災。",
        "《三命通會》卷三〈論災煞〉說會受傷。",
    ],
)
def test_other_uses_of_the_word_disaster_are_still_caught(text: str) -> None:
    assert "alarm" in broken_categories(text)


@pytest.mark.parametrize(
    "gap",
    [" ", "\n", "\r\n", "\u3000", "\u200b", "\u200d", "\u2060", "\ufeff"],
    ids=ascii,
)
def test_invisible_characters_do_not_hide_a_word(gap: str) -> None:
    assert "death" in broken_categories(f"容易過{gap}世得早。")


def test_the_categories_are_the_agreed_ones() -> None:
    assert {rule["category"] for rule in RULES["forbidden"]} == set(KEY_WORDS)


@pytest.mark.parametrize(
    ("category", "word"),
    [(category, word) for category, words in KEY_WORDS.items() for word in words],
)
def test_key_word_is_caught_by_its_own_category(category: str, word: str) -> None:
    assert category in broken_categories(word)


def test_every_category_has_at_least_two_control_sentences() -> None:
    controls = [control["category"] for control in CONTROLS]
    categories = [rule["category"] for rule in RULES["forbidden"]]
    assert len(set(categories)) == len(categories)
    assert set(controls) == set(categories)
    assert [name for name in categories if controls.count(name) < 2] == []


def test_the_released_sentences_are_the_ones_that_were_read() -> None:
    released = [(item["code"], item["field"]) for item in RULES["exceptions"]]
    assert (
        sorted(released, key=lambda item: (item[0] or "", item[1])) == RELEASED_FIELDS
    )


def test_the_block_opens_with_the_disclaimer() -> None:
    assert CONTENT["intro"].startswith(DISCLAIMER)
    shared = [item for item in RULES["exceptions"] if item["code"] is None]
    assert [item["sentence"] for item in shared] == [DISCLAIMER]


def test_the_required_sentences_cover_the_fields_named_by_the_spec() -> None:
    required = {(item["code"], item["field"]) for item in RULES["required"]}
    assert required == set(REQUIRED_POINTS)


@pytest.mark.parametrize(("note_field", "points"), REQUIRED_POINTS.items())
def test_note_makes_the_points_named_by_the_spec(
    note_field: tuple[str, str], points: Sequence[str]
) -> None:
    code, field = note_field
    assert [point for point in points if point not in NOTES[code][field]] == []


@pytest.mark.parametrize(("field", "points"), TIANGUAN_POINTS.items())
def test_the_note_on_tianguan_makes_the_points_of_the_new_table(
    field: str, points: Sequence[str]
) -> None:
    text = NOTES["tianguan_guiren"][field]
    assert [point for point in points if point not in text] == []


@pytest.mark.parametrize(
    "required", RULES["required"], ids=lambda item: f"{item['code']}.{item['field']}"
)
def test_required_sentence_is_present(required: Mapping[str, str]) -> None:
    assert required["text"] in NOTES[required["code"]][required["field"]]


def test_every_source_names_its_kind() -> None:
    kinds: Sequence[str] = RULES["source_kinds"]
    unnamed = [
        code
        for code, note in NOTES.items()
        if not any(kind in note["source"] for kind in kinds)
    ]
    assert unnamed == []


@pytest.mark.parametrize(("constant", "category"), SCANNED_WORDS.items())
def test_rules_cover_the_words_of_the_page_scan(constant: str, category: str) -> None:
    """SC-020, SC-021: `content-scan.spec.ts` and the rules change together."""
    source = CONTENT_SCAN.read_text(encoding="utf-8")
    declaration = re.search(rf"const {constant} = \[(.*?)\];", source, re.DOTALL)
    assert declaration is not None
    words = re.findall(r"'([^']+)'", declaration[1])
    assert words
    assert [word for word in words if category not in broken_categories(word)] == []


def test_changed_texts_come_with_a_new_version() -> None:
    texts = {key: CONTENT[key] for key in ("title", "intro", "headings", "notes")}
    serialized = json.dumps(texts, ensure_ascii=False, separators=(",", ":"))
    digest = hashlib.sha256(serialized.encode()).hexdigest()
    assert SHA256_BY_VERSION.get(CONTENT["version"]) == digest, TEXTS_CHANGED
