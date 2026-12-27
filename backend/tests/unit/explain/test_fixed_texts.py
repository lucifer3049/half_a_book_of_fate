"""The fixed texts the system shows itself (003 T057; FR-038, FR-040; SC-015).

Material 2.8.0, §16.10: 2.4 (health) and 2.5 (what an answer left out). The texts of
2.5 pass the red lines like any other text. The five sentences on health may not: only
the system says them, so they are compared word for word, and the AI is stopped.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Final

import pytest

from hbof.explain.domain.checks import find_unsupported_claims
from hbof.shared.safety.redlines import find_redlines
from tests.unit.explain._signals import cite

ROOT: Final = Path(__file__).resolve().parents[4]
#: Approved by the project owner on 2026-12-27; T055a copies it into the material.
PROPOSAL: Final = (
    ROOT / "specs" / "003-ai-explain" / "drafts" / "material-2.8.0-proposal.md"
).read_text(encoding="utf-8")

# Typed from the approved document, not read by the program under test.
HEALTH: Final = {
    "木": "傳統上認為比較需要留意筋骨和肝膽，較容易有筋骨痠痛、關節不適。",
    "火": "傳統上認為比較需要留意心、眼睛和口舌，較容易有眼睛不適、口腔或喉嚨不適。",
    "土": "傳統上認為比較需要留意脾胃，較容易有消化不良、胃部不適、食慾不好。",
    "金": "傳統上認為比較需要留意肺和大腸，較容易有咳嗽、痰多、痔瘡。",
    "水": "傳統上認為比較需要留意腎、膀胱和腰，較容易有泌尿不適、腰痠膝痛、怕冷。",
}
LEVELS: Final = {
    "較明顯": "命盤上這方面的跡象較明顯。",
    "略有": "命盤上這方面的跡象略有一些。",
    "不明顯": "從命盤看不出特別需要留意的部位。",
    "不明顯，而且時辰不詳": "目前看得到的柱沒有明顯跡象，補上時辰後可能改變。",
}
PARTS: Final = (
    *("筋骨", "肝膽", "眼睛", "口舌", "脾胃", "肺", "大腸", "腎", "膀胱", "腰"),
    "心和眼睛",
)
CONDITIONS: Final = (
    *("筋骨痠痛", "關節不適", "眼睛不適", "口腔不適", "喉嚨不適", "消化不良"),
    *("胃部不適", "食慾不好", "咳嗽", "痰多", "痔瘡", "泌尿不適", "腰痠膝痛", "怕冷"),
)


def _rows(section: str) -> dict[str, str]:
    """The two-column tables under one heading of the proposal."""
    match = re.search(
        rf"^### {re.escape(section)} .*?(?=^##)", PROPOSAL, re.MULTILINE | re.DOTALL
    )
    assert match, section
    rows = re.findall(r"^\| ([^|\n]+) \| ([^|\n]+) \|$", match[0], re.MULTILINE)
    return {name: text for name, text in rows if text.endswith("。")}


LEFT_OUT: Final = _rows("2.5")


def _is_blocked(sentence: str) -> bool:
    """As the AI would write it, with the finding cited."""
    code = "signal.health.controlled"
    text = f"{cite('health.controlled')}，{sentence}"
    facts = {code: frozenset[str]()}
    return bool(
        find_redlines(text) or find_unsupported_claims(text, kind="answer", facts=facts)
    )


# ---- The texts for what an answer left out


def test_every_text_of_the_document_is_read() -> None:
    names = list(LEFT_OUT)
    assert sum(name.startswith("年份 ") for name in names) == 5
    assert sum(name.startswith("緩和") for name in names) == 3
    assert len(names) == 19


@pytest.mark.parametrize("name", LEFT_OUT)
def test_a_fixed_text_passes_the_red_lines(name: str) -> None:
    assert find_redlines(LEFT_OUT[name]) == frozenset()


@pytest.mark.parametrize("name", LEVELS)
def test_a_sentence_on_the_degree_passes_the_red_lines(name: str) -> None:
    assert find_redlines(LEVELS[name]) == frozenset()


# ---- Health: said by the system, never by the AI


def test_the_sentences_on_health_equal_the_document_word_for_word() -> None:
    assert _rows("2.4") == HEALTH | LEVELS


@pytest.mark.parametrize("element", HEALTH)
def test_the_ai_may_not_write_a_sentence_on_health_itself(element: str) -> None:
    """On purpose: the system shows it without this check (FR-040)."""
    assert _is_blocked(HEALTH[element])


@pytest.mark.parametrize("part", PARTS)
def test_the_ai_may_not_name_a_part_of_the_body(part: str) -> None:
    assert any(part.split("和")[0] in sentence for sentence in HEALTH.values())
    assert _is_blocked(f"比較需要留意{part}。")


@pytest.mark.parametrize("condition", CONDITIONS)
def test_the_ai_may_not_name_a_condition(condition: str) -> None:
    assert _is_blocked(f"較容易有{condition}。")
    assert _is_blocked(f"{condition}是比較常見的狀況。")


# ---- The same words everywhere

_GROUPS: Final = pytest.mark.parametrize(
    "texts", [HEALTH, LEVELS, LEFT_OUT], ids=["health", "degree", "left_out"]
)


@_GROUPS
def test_the_material_holds_the_approved_texts(texts: dict[str, str]) -> None:
    """Red until T055a brings the material to 2.8.0."""
    path = ROOT / "專案素材" / "ba-zi-kai-fa-zi-liao-gui-ge-shu.md"
    material = path.read_text(encoding="utf-8")
    assert [name for name, text in texts.items() if text not in material] == []


@_GROUPS
def test_the_page_shows_the_approved_texts(texts: dict[str, str]) -> None:
    """Red until T060 adds the texts, each in one piece, to the labels of the page."""
    path = ROOT / "frontend" / "src" / "labels" / "explain.ts"
    labels = path.read_text(encoding="utf-8")
    assert [name for name, text in texts.items() if text not in labels] == []
