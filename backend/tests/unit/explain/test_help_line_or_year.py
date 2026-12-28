"""A help line in a natural sentence is no year (003 QA-043, CODE-047; FR-013).

1925, 1950, 1955, 1966, 1980 and 1995 also look like years, which a text may not write
itself, so 「可以先向 1955 詢問」 was stopped. A year still is one: 「1955 年次」,
「1955 那一年」, 「1966 之後的運」. No made-up number passes for all that.
"""

from __future__ import annotations

from typing import Final

import pytest

from hbof.explain.domain import checks
from hbof.shared.safety.redlines import find_redlines

FACT: Final = "pillar.day.stem"


def problems(text: str) -> frozenset[str]:
    written = f"{{{{fact:{FACT}}}}}，{text}"
    return find_redlines(written) | checks.find_unsupported_claims(
        written, kind="answer", facts={FACT: frozenset()}
    )


@pytest.mark.parametrize(
    "text",
    [
        # As the prompt writes them.
        "1995 是生命線，1980 是張老師，也可以談心事。",
        "可以打 1925 或 1995。",
        "可以先向 1955 詢問，再決定要不要談。",
        "可以打給 1955，請他們說明加班費怎麼算。",
        "可以先聯絡 1966，問問有哪些服務。",
        "加班費怎麼算，可以直接向 1955 查證。",
        # In other words.
        "可以打 1950 或 1955 問清楚。",
        "1950 是消費者服務專線。",
        "1966 是長照服務專線，上班時間有人接。",
        "打電話到 1966 問長照。",
        "薪資問題可以找 1955。",
        "薪資問題找 1955。",
        "可以先問 1950，再決定要不要退費。",
        "心裡很悶時，可以撥打全天的 1925。",
        "可以打 1925、1980 或 1995 找人談談。",
        "可以打 1925（安心專線）、1995（生命線）或 1980（張老師）。",
        "1925 和 1995 都有人接。",
        "1925、1995 都可以打，全天都有人接。",
        "生命線 1995 和張老師 1980 都可以談心事。",
        "生命線的電話是 1995。",
        "合約看不懂時，可以找勞工局或 1955 問。",
        "也可以向 1950 申訴。",
        "可以請教 1955，再和主管談。",
        "先打 1955 之後，再決定要不要談。",
        "1955 可以問加班費，1950 可以問退費。",
        "把 1966 這支電話記下來，需要時再打。",
        "可以和家人一起打 1966 問看看。",
        "1955 提供勞工諮詢。",
        "先查 1966 的服務時間。",
        "可以跟 1955 說明情況。",
        "1925 是衛福部的安心專線，1995 也是免費的。",
        "把 1995 存在手機裡，需要時再打。",
    ],
)
def test_a_help_line_is_no_year(text: str) -> None:
    assert problems(text) == frozenset()


@pytest.mark.parametrize(
    "text",
    [
        "1955 那一年你開始轉運。",
        "1966 之後的運比較順。",
        "你是 1995 年次，做事比較直接。",
        "1980 年代的人比較保守。",
        "你是 1995 年出生的人。",
        "你 1995 出生，個性比較急。",
        "1980 生的人比較念舊。",
        "1995 是轉變的一年。",
        "從 1966 開始，家裡的運慢慢變好。",
        "問題從 1955 開始累積。",
        "打從 1955 起，家裡就常搬家。",
        "可以問問 1955 年次的長輩。",
        "可以打給 1966 年出生的長輩。",
        "找 1980 年代的老照片聊聊。",
        "向 1950 年代的長輩請教。",
        "問 1955 那一年發生的事。",
        "1950 到 1955 勞工很多。",
        "1955 和 1966 都是變動的年份。",
        "1995 的你找到了方向。",
        "1980 前後的工作比較穩定。",
        "聯絡 1980 前後認識的朋友。",
        "1966 以來家裡都很平安。",
        "1995 會打破僵局。",
        "1955 問題很多。",
    ],
)
def test_a_year_is_still_a_year(text: str) -> None:
    assert "written_year_or_age" in problems(text)


@pytest.mark.parametrize(
    "text",
    [
        # Those that look like a year are stopped as one.
        "可以先向 1922 詢問，再決定要不要談。",
        "可以打 1925 或 1996。",
        "1996 是生命線，也可以談心事。",
        "可以先聯絡 1911，問問有哪些服務。",
        "薪資問題可以找 1999。",
        "可以打給 1956，請他們說明加班費怎麼算。",
        # And those that do not.
        "可以打 1388。",
        "可以打 1925 或 1388。",
        "可以打 113、1688 或 1995。",
        "1388 是生命線，也可以談心事。",
        "1688 是張老師。",
        "生命線 1388 全天都有人接。",
        "張老師的電話是 1688。",
        "可以打 165 或 0800-123-123。",
        "可以撥 1955 或 4128-333 問清楚。",
    ],
)
def test_a_made_up_number_is_still_stopped(text: str) -> None:
    assert problems(text) & {"selling", "written_year_or_age"}
