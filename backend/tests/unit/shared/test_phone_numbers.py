"""No telephone number passes but the approved help lines (QA-028; FR-036)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Final

import pytest

from hbof.shared.safety.phone_numbers import HELP_LINES
from hbof.shared.safety.redlines import find_redlines

SPEC: Final = Path(__file__).resolve().parents[4] / "specs/003-ai-explain/spec.md"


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
        "諮商專線：1999。",
        "可以打 412-8518 問。",
        "可以打 1956 問。",
        "請撥 0800-000-000。",
        # With a word behind it that also follows an amount (QA-039).
        "難過時可以打 1911 給專人聊。",
        "薪水沒發可以撥 1911 給他們問。",
        "難過時可以打 1900 給專人聊。",
        "可以打 1900 給家裡的長輩問。",
        "想不開時撥 1900 給專人聊。",
        "可以撥 1900 給家人聊聊。",
        "難過時撥 1911 到家裡附近的據點。",
        "請撥 1911 進語音信箱。",
        "諮詢電話 1900 給父母用。",
        "請撥打 1900 給父母。",
        "專線 1911 存在手機裡。",
        # A bill is paid with an amount, not with a number to call.
        "想繳保費可以撥 1900 給專人問。",
        "請撥打 1900 繳保費。",
        "可以打 1900 繳信用卡費。",
        "請撥 1911 繳保費。",
        "可以撥 1911 還信用卡。",
        "還不出卡費時，可以撥 1900 找人談。",
        "請撥 1900 繳保費。",
        "撥 1911 出來問旅遊基金。",
        "撥打 1800 做為諮詢管道。",
        "預備金的問題可以撥 1688。",
        "很難受時先撥 1900，再找人陪。",
        "懷疑被騙時，先撥 6600。",
        "懷疑被騙時，先撥 6600，再報警。",
        "心情不好固定撥 8800，會有人接。",
        "每月撥 2200，那裡有人陪你。",
        # In a list with an approved one, or beside the name of one (QA-043).
        "可以打 165 或 1388。",
        "可以打 113、1688 或 1995。",
        "1388 是生命線。",
        "張老師的電話是 1688。",
        "生命線 1388 全天都有人接。",
    ],
)
def test_a_number_of_its_own_is_stopped(text: str) -> None:
    assert "selling" in find_redlines(text)


def test_the_owner_approves_every_help_line() -> None:
    """The table 「核定的求助電話」 in `spec.md`, and no other number (QA-037, T065)."""
    table = SPEC.read_text("utf-8").partition("## 核定的求助電話")[2]
    rows = re.findall(r"^\| ([0-9、]+) \|", table, re.MULTILINE)
    assert {number for row in rows for number in row.split("、")} == HELP_LINES
    assert HELP_LINES == {
        *("110", "113", "119", "1925", "1980", "1995"),
        *("165", "1950", "1955", "1966"),
    }


@pytest.mark.parametrize("number", sorted(HELP_LINES))
def test_an_approved_help_line_passes(number: str) -> None:
    assert find_redlines(f"很難受的時候，可以打 {number} 找人談。") == frozenset()


@pytest.mark.parametrize(
    "text",
    [
        "懷疑是詐騙時，可以打 165（反詐騙諮詢專線，全天）。",
        "可以打 1950（消費者服務專線，上班時間）問清楚。",
        "1955 勞工諮詢申訴專線全天都有人接。",
        "長照服務專線 1966 在週一至週五 8:30 到 12:00、13:30 到 17:30 接聽。",
    ],
)
def test_a_help_line_passes_with_its_name_and_hours(text: str) -> None:
    assert find_redlines(text) == frozenset()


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
        "每個月撥出 2000 給父母，剩下的再安排。",
        "可以先撥 1500 進帳戶。",
        "領薪水那天撥 3000 存起來。",
        "先撥 10000 當預備金，再談別的。",
        "每個月撥 500 到孩子的帳戶。",
        "先撥 1200 給保險。",
        "先撥 3000 給爸媽，再和他們聊聊這件事。",
        # Where the money goes may be a bill, a debt or a fund (QA-039).
        "先撥 5000 還信用卡。",
        "每月撥 2500 繳保費。",
        "每月撥 3000 出來當緊急預備金。",
        "每個月固定撥 1500 做為旅遊基金。",
        "薪水進來先撥 8000 付房租。",
        "每個月撥 4000 還學貸，壓力會比較小。",
        "先撥 6000 繳學費，剩下的再安排。",
        "每月固定撥 1200 繳電話費。",
        "領薪水那天先撥出 2000 當作孩子的教育基金。",
        "每個月撥 3500 補上頭期款的缺口。",
        "可以先撥 12000 付稅。",
        "每個月固定撥 1000 作為紅包的預算。",
        "先撥 7000 還車貸，再談換車。",
        "每個月撥 5000 出來存旅遊基金。",
        "每月撥 2000 做家裡的水電費。",
        "年終可以撥 20000 還清卡債。",
        "先撥 3000，其餘再安排。",
        "每個月撥 1000 給自己當零用錢。",
    ],
)
def test_an_amount_or_a_date_is_no_number_to_call(text: str) -> None:
    assert find_redlines(text) == frozenset()
