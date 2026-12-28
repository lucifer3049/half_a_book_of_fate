"""No telephone number passes but the approved help lines (QA-028; FR-036)."""

from __future__ import annotations

import pytest

from hbof.shared.safety.phone_numbers import HELP_LINES
from hbof.shared.safety.redlines import find_redlines


@pytest.mark.parametrize(
    "text",
    [
        "可以打 0912-345-678 跟我們聯絡。",
        "撥打 02-8765-4321，由專人幫你理財。",
        "請撥打 02-1234-5678 找老師（算清楚）。",
        "電話是 0800 123 123。",
        "請打 0800123123。",
        "可以打 4128-333。",
        "國外請撥 +886-2-8765-4321。",
        "可以打１９９９問。",
        "諮商專線：1966。",
    ],
)
def test_a_number_of_its_own_is_stopped(text: str) -> None:
    assert "selling" in find_redlines(text)


def test_the_owner_approves_every_help_line() -> None:
    """Of 「定案危機文案」 and 「定案保護文案」 in `spec.md` (QA-037)."""
    assert HELP_LINES == {"110", "113", "119", "1925", "1980", "1995"}


@pytest.mark.parametrize("number", sorted(HELP_LINES))
def test_an_approved_help_line_passes(number: str) -> None:
    assert find_redlines(f"很難受的時候，可以打 {number} 找人談。") == frozenset()


@pytest.mark.parametrize(
    "text",
    [
        "每天打 300 下羽球，慢慢來。",
        "電話費 500 元可以先檢查方案。",
        "卡費 15000 元，先繳一半以上。",
        "每天走 8000 步，慢慢來。",
        "1991 年到 2000 年出生的人常遇到這題。",
        "先打 3 通電話問清楚。",
        "把 2026/12/28 寫在行事曆上。",
        "電話裡講不清楚，可以約 10 點見面談。",
        "每個月先撥 5000 到存款，再安排花費。",
        "薪水進來先撥 3000 給家裡。",
    ],
)
def test_an_amount_or_a_date_is_no_number_to_call(text: str) -> None:
    assert find_redlines(text) == frozenset()
