"""T078（FR-034、FR-035；SC-014；US3 #13、#14；R-09；Edge Cases「換運年」）。

以 `[L, U)` 界限的字面量合成資料驗證流年時間軸裁切與分段歸屬：
- US3 #13：唯一交運時刻落在年中（含第 1 步童限轉大運、後續步換運）。
- US3 #14：合成甲辰年，交運區間 7/1 08:00～11/1 08:00，9 月屬「歸屬未定」並列兩種可能；
  下界前只列前一步、恰在下界列兩種、恰在上界只列後一步；歲運並臨不得列為全年確定事件。
- 跨年區間（12/20 08:00～次年 1/5 12:00）：兩年皆標換運年，元旦無縫銜接。
- 上界恰為次年元旦 00:00：次年整年屬新運，不列空段。
- 唯一交運時刻恰為元旦 00:00：整年屬新運，不列空段。
- 第 10 步結束界：唯一年中、唯一元旦（空分段）、區間年中、區間跨年；結束界不算換運。
- 每個界限的前一小時、界上、後一小時逐一檢查。
- L == U 時絕不產生未定段。

大運界限全由本檔以 `models.py` 既有型別手工合成，不 import `dayun.py`。
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Sequence
from typing import Final

import pytest

from hbof.bazi.domain.codes import (
    AttributionKind,
    BoundaryKind,
    EventTargetKind,
    EventType,
    SegmentCondition,
    SegmentStatus,
    UndeterminedReason,
)
from hbof.bazi.domain.liunian import build_year_segments
from hbof.bazi.domain.models import (
    Attribution,
    LiunianSegment,
    LocalDateTimeRange,
    SegmentBoundary,
)
from hbof.bazi.domain.settings import DEFAULT_BAZI_SETTINGS
from hbof.calendar import GanZhi

# 字面量干支（素材 §5.1）
JIA_CHEN: Final = GanZhi(stem=0, branch=4, index=40)  # 甲辰
YI_SI: Final = GanZhi(stem=1, branch=5, index=41)  # 乙巳
BING_WU: Final = GanZhi(stem=2, branch=6, index=42)  # 丙午
DING_WEI: Final = GanZhi(stem=3, branch=7, index=43)  # 丁未
REN_WU: Final = GanZhi(stem=8, branch=6, index=18)  # 壬午
GUI_WEI: Final = GanZhi(stem=9, branch=7, index=19)  # 癸未
XIN_MAO: Final = GanZhi(stem=7, branch=3, index=27)  # 辛卯


def _local(
    year: int, month: int, day: int, hour: int = 0, minute: int = 0
) -> dt.datetime:
    return dt.datetime.combine(dt.date(year, month, day), dt.time(hour, minute))


def _range(earliest: dt.datetime, latest: dt.datetime) -> LocalDateTimeRange:
    return LocalDateTimeRange(
        earliest=earliest,
        latest=latest,
        is_unique=(earliest == latest),
    )


def _segment_at(
    segments: Sequence[LiunianSegment], instant: dt.datetime
) -> LiunianSegment | None:
    matches = [s for s in segments if s.start <= instant < s.end]
    assert len(matches) <= 1, f"overlapping segments at {instant}: {matches}"
    return matches[0] if matches else None


def _assert_contiguous(segments: Sequence[LiunianSegment]) -> None:
    for seg in segments:
        assert seg.start < seg.end, f"empty or inverted segment: {seg}"
    for prev_seg, next_seg in zip(segments, segments[1:], strict=False):
        assert prev_seg.end == next_seg.start, (
            f"gap or overlap between {prev_seg} and {next_seg}"
        )


def _ten_step_schedule(
    *,
    step1_range: LocalDateTimeRange,
    override_step: tuple[int, GanZhi, LocalDateTimeRange] | None = None,
    override_prev: tuple[int, GanZhi] | None = None,
    end_override: LocalDateTimeRange | None = None,
) -> tuple[tuple[tuple[int, GanZhi, LocalDateTimeRange], ...], LocalDateTimeRange]:
    """Build a synthetic 10-step schedule by shifting step 1 by 10*(k-1) years."""
    base_e, base_l = step1_range.earliest, step1_range.latest
    default_gzs = (
        GanZhi(stem=8, branch=6, index=18),  # 1 壬午
        GanZhi(stem=9, branch=7, index=19),  # 2 癸未
        GanZhi(stem=0, branch=8, index=20),  # 3 甲申
        GanZhi(stem=1, branch=9, index=21),  # 4 乙酉
        GanZhi(stem=2, branch=10, index=22),  # 5 丙戌
        GanZhi(stem=3, branch=11, index=23),  # 6 丁亥
        GanZhi(stem=4, branch=0, index=24),  # 7 戊子
        GanZhi(stem=5, branch=1, index=25),  # 8 己丑
        GanZhi(stem=6, branch=2, index=26),  # 9 庚寅
        GanZhi(stem=7, branch=3, index=27),  # 10 辛卯
    )
    items: list[tuple[int, GanZhi, LocalDateTimeRange]] = []
    for i in range(10):
        step_num = i + 1
        gz = default_gzs[i]
        rng = _range(
            base_e.replace(year=base_e.year + 10 * i),
            base_l.replace(year=base_l.year + 10 * i),
        )
        if override_prev is not None and override_prev[0] == step_num:
            gz = override_prev[1]
        if override_step is not None and override_step[0] == step_num:
            gz = override_step[1]
            rng = override_step[2]
        items.append((step_num, gz, rng))
    end_rng = (
        end_override
        if end_override is not None
        else _range(
            base_e.replace(year=base_e.year + 100),
            base_l.replace(year=base_l.year + 100),
        )
    )
    return tuple(items), end_rng


# --- US3 #13：唯一交運時刻落在年中（含 L == U 不生未定段）---------------------------


def test_us3_13_unique_first_step_mid_year_splits_childhood_and_step1() -> None:
    """第 1 步唯一交運時刻 2000-07-01 08:00：
    - 標換運年。
    - 兩段皆為 determined（L == U 不產生未定段）。
    - 前段 [2000-01-01 00:00, 2000-07-01 08:00) 屬 CHILDHOOD，
      不比對大運（dayun_events=()）。
    - 後段 [2000-07-01 08:00, 2001-01-01 00:00) 屬 DAYUN step=1。
    - 逐小時檢查界前 1h、界上、界後 1h。
    """
    jy = _local(2000, 7, 1, 8, 0)
    steps, end_rng = _ten_step_schedule(step1_range=_range(jy, jy))

    is_change, segs = build_year_segments(
        year=2000,
        liunian_gz=GanZhi(stem=6, branch=4, index=16),  # 2000 庚辰
        step_boundaries=steps,
        end_boundary=end_rng,
        settings=DEFAULT_BAZI_SETTINGS,
    )

    assert is_change is True
    assert len(segs) == 2
    _assert_contiguous(segs)
    assert all(s.status is SegmentStatus.DETERMINED for s in segs)
    assert all(s.boundary is None and s.undetermined_reason is None for s in segs)

    seg_before, seg_after = segs
    assert seg_before.start == _local(2000, 1, 1, 0, 0)
    assert seg_before.end == jy
    assert len(seg_before.attributions) == 1
    assert seg_before.attributions[0].condition is None
    assert seg_before.attributions[0].attribution == Attribution(
        kind=AttributionKind.CHILDHOOD, step=None
    )
    assert seg_before.attributions[0].dayun_events == ()

    assert seg_after.start == jy
    assert seg_after.end == _local(2001, 1, 1, 0, 0)
    assert len(seg_after.attributions) == 1
    assert seg_after.attributions[0].condition is None
    assert seg_after.attributions[0].attribution == Attribution(
        kind=AttributionKind.DAYUN, step=1
    )

    # 界前 1h、界上、界後 1h
    assert _segment_at(segs, _local(2000, 7, 1, 7, 0)) == seg_before
    assert _segment_at(segs, _local(2000, 7, 1, 8, 0)) == seg_after
    assert _segment_at(segs, _local(2000, 7, 1, 9, 0)) == seg_after


def test_us3_13_unique_subsequent_step_mid_year_splits_prev_and_next_step() -> None:
    """第 2 步唯一交運時刻 2010-07-01 08:00：前段屬 step 1、後段屬 step 2，
    皆無未定段。
    """
    steps, end_rng = _ten_step_schedule(
        step1_range=_range(_local(2000, 7, 1, 8, 0), _local(2000, 7, 1, 8, 0))
    )
    is_change, segs = build_year_segments(
        year=2010,
        liunian_gz=GanZhi(stem=6, branch=2, index=26),  # 2010 庚寅
        step_boundaries=steps,
        end_boundary=end_rng,
        settings=DEFAULT_BAZI_SETTINGS,
    )

    assert is_change is True
    assert len(segs) == 2
    _assert_contiguous(segs)
    assert segs[0].attributions[0].attribution == Attribution(
        kind=AttributionKind.DAYUN, step=1
    )
    assert segs[1].attributions[0].attribution == Attribution(
        kind=AttributionKind.DAYUN, step=2
    )
    assert all(s.status is SegmentStatus.DETERMINED for s in segs)


# --- US3 #14：交運區間 7/1 08:00～11/1 08:00、9 月歸屬未定與歲運並臨 ----------------


def test_us3_14_synthetic_jia_chen_undetermined_and_conditional_binglin() -> None:
    """US3 #14：合成甲辰年（2024），前一步（step 3）甲辰、後一步（step 4）乙巳，
    交運區間 [2024-07-01 08:00, 2024-11-01 08:00)：
    - 3 段：確定舊運 → 歸屬未定（並列兩可能）→ 確定新運。
    - 9 月與下界（7/1 08:00）屬歸屬未定：
      * NOT_YET_CHANGED：step 3（甲辰），含 SUIYUN_BINGLIN。
      * ALREADY_CHANGED：step 4（乙巳），無 SUIYUN_BINGLIN。
    - 下界前 1h（7/1 07:00）只列前一步；上界（11/1 08:00）與上界後 1h 只列後一步。
    """
    lower = _local(2024, 7, 1, 8, 0)
    upper = _local(2024, 11, 1, 8, 0)
    steps, end_rng = _ten_step_schedule(
        step1_range=_range(_local(1994, 7, 1, 8, 0), _local(1994, 11, 1, 8, 0)),
        override_prev=(3, JIA_CHEN),
        override_step=(4, YI_SI, _range(lower, upper)),
    )

    is_change, segs = build_year_segments(
        year=2024,
        liunian_gz=JIA_CHEN,
        step_boundaries=steps,
        end_boundary=end_rng,
        settings=DEFAULT_BAZI_SETTINGS,
    )

    assert is_change is True
    assert len(segs) == 3
    _assert_contiguous(segs)

    seg_old, seg_mid, seg_new = segs

    # 段 1：[2024-01-01 00:00, 2024-07-01 08:00) 確定 step 3（甲辰）
    assert seg_old.start == _local(2024, 1, 1, 0, 0)
    assert seg_old.end == lower
    assert seg_old.status is SegmentStatus.DETERMINED
    assert seg_old.boundary is None
    assert seg_old.undetermined_reason is None
    assert len(seg_old.attributions) == 1
    assert seg_old.attributions[0].condition is None
    assert seg_old.attributions[0].attribution == Attribution(
        kind=AttributionKind.DAYUN, step=3
    )
    assert any(
        e.type is EventType.SUIYUN_BINGLIN for e in seg_old.attributions[0].dayun_events
    )

    # 段 2：[2024-07-01 08:00, 2024-11-01 08:00) 歸屬未定
    assert seg_mid.start == lower
    assert seg_mid.end == upper
    assert seg_mid.status is SegmentStatus.UNDETERMINED
    assert seg_mid.boundary == SegmentBoundary(kind=BoundaryKind.JIAOYUN, step=4)
    assert seg_mid.undetermined_reason is UndeterminedReason.JIAOYUN_INSTANT_NOT_UNIQUE
    assert len(seg_mid.attributions) == 2

    not_yet, already = seg_mid.attributions
    assert not_yet.condition is SegmentCondition.NOT_YET_CHANGED
    assert not_yet.attribution == Attribution(kind=AttributionKind.DAYUN, step=3)
    assert any(e.type is EventType.SUIYUN_BINGLIN for e in not_yet.dayun_events)
    assert all(
        e.target.kind is EventTargetKind.DAYUN_STEP and e.target.step == 3
        for e in not_yet.dayun_events
    )

    assert already.condition is SegmentCondition.ALREADY_CHANGED
    assert already.attribution == Attribution(kind=AttributionKind.DAYUN, step=4)
    assert not any(e.type is EventType.SUIYUN_BINGLIN for e in already.dayun_events)
    assert already.dayun_events == ()

    # 段 3：[2024-11-01 08:00, 2025-01-01 00:00) 確定 step 4（乙巳）
    assert seg_new.start == upper
    assert seg_new.end == _local(2025, 1, 1, 0, 0)
    assert seg_new.status is SegmentStatus.DETERMINED
    assert len(seg_new.attributions) == 1
    assert seg_new.attributions[0].attribution == Attribution(
        kind=AttributionKind.DAYUN, step=4
    )
    assert not any(
        e.type is EventType.SUIYUN_BINGLIN for e in seg_new.attributions[0].dayun_events
    )

    # 逐界檢查前 1h、界上、後 1h 與 9 月
    assert _segment_at(segs, _local(2024, 7, 1, 7, 0)) == seg_old
    assert _segment_at(segs, _local(2024, 7, 1, 8, 0)) == seg_mid
    assert _segment_at(segs, _local(2024, 7, 1, 9, 0)) == seg_mid
    assert _segment_at(segs, _local(2024, 9, 15, 12, 0)) == seg_mid
    assert _segment_at(segs, _local(2024, 11, 1, 7, 0)) == seg_mid
    assert _segment_at(segs, _local(2024, 11, 1, 8, 0)) == seg_new
    assert _segment_at(segs, _local(2024, 11, 1, 9, 0)) == seg_new


# --- 跨年區間（12/20 08:00～次年 1/5 12:00）----------------------------------------


def test_cross_year_interval_marks_both_years_and_stitches_at_new_year() -> None:
    """Edge Cases「換運年」：交運區間 2024-12-20 08:00～2025-01-05 12:00，
    2024 與 2025 皆標換運年；前一年為 [舊運, 未定]，次年為 [未定, 新運]，元旦無縫銜接。
    """
    lower = _local(2024, 12, 20, 8, 0)
    upper = _local(2025, 1, 5, 12, 0)
    steps, end_rng = _ten_step_schedule(
        step1_range=_range(_local(2004, 12, 20, 8, 0), _local(2005, 1, 5, 12, 0)),
        override_step=(3, BING_WU, _range(lower, upper)),
    )

    is_change_2024, segs_2024 = build_year_segments(
        year=2024,
        liunian_gz=JIA_CHEN,
        step_boundaries=steps,
        end_boundary=end_rng,
        settings=DEFAULT_BAZI_SETTINGS,
    )
    is_change_2025, segs_2025 = build_year_segments(
        year=2025,
        liunian_gz=YI_SI,
        step_boundaries=steps,
        end_boundary=end_rng,
        settings=DEFAULT_BAZI_SETTINGS,
    )

    assert is_change_2024 is True
    assert is_change_2025 is True
    assert len(segs_2024) == 2
    assert len(segs_2025) == 2
    _assert_contiguous(segs_2024)
    _assert_contiguous(segs_2025)

    # 2024：確定 step 2 → 未定（至 2025-01-01 00:00）
    assert segs_2024[0].status is SegmentStatus.DETERMINED
    assert segs_2024[0].start == _local(2024, 1, 1, 0, 0)
    assert segs_2024[0].end == lower
    assert segs_2024[0].attributions[0].attribution == Attribution(
        kind=AttributionKind.DAYUN, step=2
    )
    assert segs_2024[1].status is SegmentStatus.UNDETERMINED
    assert segs_2024[1].start == lower
    assert segs_2024[1].end == _local(2025, 1, 1, 0, 0)

    # 2025：未定（自 2025-01-01 00:00）→ 確定 step 3
    assert segs_2025[0].status is SegmentStatus.UNDETERMINED
    assert segs_2025[0].start == _local(2025, 1, 1, 0, 0)
    assert segs_2025[0].end == upper
    assert segs_2025[1].status is SegmentStatus.DETERMINED
    assert segs_2025[1].start == upper
    assert segs_2025[1].end == _local(2026, 1, 1, 0, 0)
    assert segs_2025[1].attributions[0].attribution == Attribution(
        kind=AttributionKind.DAYUN, step=3
    )

    # 逐界檢查前 1h、界上、後 1h
    assert _segment_at(segs_2024, _local(2024, 12, 20, 7, 0)) == segs_2024[0]
    assert _segment_at(segs_2024, _local(2024, 12, 20, 8, 0)) == segs_2024[1]
    assert _segment_at(segs_2024, _local(2024, 12, 20, 9, 0)) == segs_2024[1]
    assert _segment_at(segs_2025, _local(2025, 1, 5, 11, 0)) == segs_2025[0]
    assert _segment_at(segs_2025, _local(2025, 1, 5, 12, 0)) == segs_2025[1]
    assert _segment_at(segs_2025, _local(2025, 1, 5, 13, 0)) == segs_2025[1]


# --- 交運恰為元旦 00:00 與上界恰為次年元旦 00:00 ------------------------------------


def test_unique_jiaoyun_at_new_years_midnight_has_single_new_step_segment() -> None:
    """唯一交運恰為 2025-01-01 00:00：2025 整年屬新運，不列空段；
    2024 整年屬舊運且非換運年。
    """
    ny = _local(2025, 1, 1, 0, 0)
    steps, end_rng = _ten_step_schedule(step1_range=_range(ny, ny))

    is_change_2024, segs_2024 = build_year_segments(
        year=2024,
        liunian_gz=JIA_CHEN,
        step_boundaries=steps,
        end_boundary=end_rng,
        settings=DEFAULT_BAZI_SETTINGS,
    )
    is_change_2025, segs_2025 = build_year_segments(
        year=2025,
        liunian_gz=YI_SI,
        step_boundaries=steps,
        end_boundary=end_rng,
        settings=DEFAULT_BAZI_SETTINGS,
    )

    assert is_change_2024 is False
    assert len(segs_2024) == 1
    assert segs_2024[0].attributions[0].attribution == Attribution(
        kind=AttributionKind.CHILDHOOD, step=None
    )

    assert is_change_2025 is True
    assert len(segs_2025) == 1
    assert segs_2025[0].start == _local(2025, 1, 1, 0, 0)
    assert segs_2025[0].end == _local(2026, 1, 1, 0, 0)
    assert segs_2025[0].status is SegmentStatus.DETERMINED
    assert segs_2025[0].attributions[0].attribution == Attribution(
        kind=AttributionKind.DAYUN, step=1
    )

    # 界前 1h（2024-12-31 23:00）屬童限；界上（2025-01-01 00:00）與界後 1h 屬 step 1
    assert _segment_at(segs_2024, _local(2024, 12, 31, 23, 0)) == segs_2024[0]
    assert _segment_at(segs_2025, _local(2025, 1, 1, 0, 0)) == segs_2025[0]
    assert _segment_at(segs_2025, _local(2025, 1, 1, 1, 0)) == segs_2025[0]


def test_interval_upper_bound_at_next_new_year_midnight_makes_next_year_all_new() -> (
    None
):
    """Edge Cases「換運年」：區間 [2024-12-20 08:00, 2025-01-01 00:00]，
    2024 為 [舊運, 未定]，2025 整年確定屬新運（不列空未定段）。
    """
    lower = _local(2024, 12, 20, 8, 0)
    upper = _local(2025, 1, 1, 0, 0)
    steps, end_rng = _ten_step_schedule(
        step1_range=_range(_local(2004, 12, 20, 8, 0), _local(2005, 1, 1, 0, 0)),
        override_step=(3, BING_WU, _range(lower, upper)),
    )

    is_change_2024, segs_2024 = build_year_segments(
        year=2024,
        liunian_gz=JIA_CHEN,
        step_boundaries=steps,
        end_boundary=end_rng,
        settings=DEFAULT_BAZI_SETTINGS,
    )
    is_change_2025, segs_2025 = build_year_segments(
        year=2025,
        liunian_gz=YI_SI,
        step_boundaries=steps,
        end_boundary=end_rng,
        settings=DEFAULT_BAZI_SETTINGS,
    )

    assert is_change_2024 is True
    assert len(segs_2024) == 2
    assert segs_2024[1].status is SegmentStatus.UNDETERMINED
    assert segs_2024[1].end == upper

    assert is_change_2025 is True
    assert len(segs_2025) == 1
    assert segs_2025[0].status is SegmentStatus.DETERMINED
    assert segs_2025[0].start == _local(2025, 1, 1, 0, 0)
    assert segs_2025[0].end == _local(2026, 1, 1, 0, 0)
    assert segs_2025[0].attributions[0].attribution == Attribution(
        kind=AttributionKind.DAYUN, step=3
    )


# --- 第 10 步結束界（唯一年中、唯一元旦、區間年中、區間跨年；不算換運年）------------


def test_step10_end_boundary_unique_mid_year_truncates_and_not_change_year() -> None:
    """第 10 步唯一結束界 2097-08-12 10:00：
    - is_change_year=False（結束界不算換運）。
    - 僅有一段 [2097-01-01 00:00, 2097-08-12 10:00) 屬 step 10；界上與界後不再列分段。
    """
    steps, end_rng = _ten_step_schedule(
        step1_range=_range(_local(1997, 8, 12, 10, 0), _local(1997, 8, 12, 10, 0))
    )
    is_change, segs = build_year_segments(
        year=2097,
        liunian_gz=DING_WEI,
        step_boundaries=steps,
        end_boundary=end_rng,
        settings=DEFAULT_BAZI_SETTINGS,
    )

    assert is_change is False
    assert len(segs) == 1
    assert segs[0].start == _local(2097, 1, 1, 0, 0)
    assert segs[0].end == _local(2097, 8, 12, 10, 0)
    assert segs[0].status is SegmentStatus.DETERMINED
    assert segs[0].attributions[0].attribution == Attribution(
        kind=AttributionKind.DAYUN, step=10
    )

    assert _segment_at(segs, _local(2097, 8, 12, 9, 0)) == segs[0]
    assert _segment_at(segs, _local(2097, 8, 12, 10, 0)) is None
    assert _segment_at(segs, _local(2097, 8, 12, 11, 0)) is None


def test_step10_end_boundary_at_new_year_midnight_yields_empty_segments() -> None:
    """第 10 步唯一結束界恰為 2100-01-01 00:00：2100 年分段為空且非換運年。"""
    steps, end_rng = _ten_step_schedule(
        step1_range=_range(_local(2000, 1, 1, 0, 0), _local(2000, 1, 1, 0, 0))
    )
    is_change, segs = build_year_segments(
        year=2100,
        liunian_gz=GanZhi(stem=6, branch=8, index=56),  # 2100 庚申
        step_boundaries=steps,
        end_boundary=end_rng,
        settings=DEFAULT_BAZI_SETTINGS,
    )

    assert is_change is False
    assert segs == ()


def test_step10_end_boundary_interval_mid_year_splits_step10_and_out_of_range() -> None:
    """第 10 步結束界區間 [2097-07-01 08:00, 2097-11-01 08:00)：
    - is_change_year=False。
    - 段 1：確定 step 10；段 2：未定（boundary=DAYUN_END/step=None、
      reason=DAYUN_END_NOT_UNIQUE；NOT_YET_CHANGED=step 10、
      ALREADY_CHANGED=OUT_OF_RANGE 且無事件）。
    - 上界起不再列分段。
    """
    end_lower = _local(2097, 7, 1, 8, 0)
    end_upper = _local(2097, 11, 1, 8, 0)
    steps, end_rng = _ten_step_schedule(
        step1_range=_range(_local(1997, 7, 1, 8, 0), _local(1997, 11, 1, 8, 0)),
        end_override=_range(end_lower, end_upper),
    )

    is_change, segs = build_year_segments(
        year=2097,
        liunian_gz=XIN_MAO,  # 辛卯，與 step 10 辛卯歲運並臨
        step_boundaries=steps,
        end_boundary=end_rng,
        settings=DEFAULT_BAZI_SETTINGS,
    )

    assert is_change is False
    assert len(segs) == 2
    _assert_contiguous(segs)

    seg_det, seg_und = segs
    assert seg_det.start == _local(2097, 1, 1, 0, 0)
    assert seg_det.end == end_lower
    assert seg_det.status is SegmentStatus.DETERMINED
    assert seg_det.attributions[0].attribution == Attribution(
        kind=AttributionKind.DAYUN, step=10
    )

    assert seg_und.start == end_lower
    assert seg_und.end == end_upper
    assert seg_und.status is SegmentStatus.UNDETERMINED
    assert seg_und.boundary == SegmentBoundary(kind=BoundaryKind.DAYUN_END, step=None)
    assert seg_und.undetermined_reason is UndeterminedReason.DAYUN_END_NOT_UNIQUE
    assert len(seg_und.attributions) == 2

    not_yet, already = seg_und.attributions
    assert not_yet.condition is SegmentCondition.NOT_YET_CHANGED
    assert not_yet.attribution == Attribution(kind=AttributionKind.DAYUN, step=10)
    assert any(e.type is EventType.SUIYUN_BINGLIN for e in not_yet.dayun_events)

    assert already.condition is SegmentCondition.ALREADY_CHANGED
    assert already.attribution == Attribution(
        kind=AttributionKind.OUT_OF_RANGE, step=None
    )
    assert already.dayun_events == ()

    # 逐界檢查前 1h、界上、後 1h
    assert _segment_at(segs, _local(2097, 7, 1, 7, 0)) == seg_det
    assert _segment_at(segs, _local(2097, 7, 1, 8, 0)) == seg_und
    assert _segment_at(segs, _local(2097, 11, 1, 7, 0)) == seg_und
    assert _segment_at(segs, _local(2097, 11, 1, 8, 0)) is None
    assert _segment_at(segs, _local(2097, 11, 1, 9, 0)) is None


def test_step10_end_boundary_cross_year_interval_spans_both_years() -> None:
    """第 10 步結束界跨年 [2097-12-20 08:00, 2098-01-05 12:00)：
    兩年皆 is_change_year=False；2097 為 [確定 step 10, 未定]，
    2098 為 [未定]，上界起無分段。
    """
    end_lower = _local(2097, 12, 20, 8, 0)
    end_upper = _local(2098, 1, 5, 12, 0)
    steps, end_rng = _ten_step_schedule(
        step1_range=_range(_local(1997, 12, 20, 8, 0), _local(1998, 1, 5, 12, 0)),
        end_override=_range(end_lower, end_upper),
    )

    is_change_2097, segs_2097 = build_year_segments(
        year=2097,
        liunian_gz=DING_WEI,
        step_boundaries=steps,
        end_boundary=end_rng,
        settings=DEFAULT_BAZI_SETTINGS,
    )
    is_change_2098, segs_2098 = build_year_segments(
        year=2098,
        liunian_gz=GanZhi(stem=4, branch=8, index=44),  # 2098 戊申
        step_boundaries=steps,
        end_boundary=end_rng,
        settings=DEFAULT_BAZI_SETTINGS,
    )

    assert is_change_2097 is False
    assert is_change_2098 is False
    assert len(segs_2097) == 2
    assert len(segs_2098) == 1
    _assert_contiguous(segs_2097)
    _assert_contiguous(segs_2098)
    assert segs_2097[1].end == _local(2098, 1, 1, 0, 0)
    assert segs_2098[0].start == _local(2098, 1, 1, 0, 0)
    assert segs_2098[0].end == end_upper
    assert segs_2098[0].status is SegmentStatus.UNDETERMINED
    assert segs_2098[0].boundary == SegmentBoundary(
        kind=BoundaryKind.DAYUN_END, step=None
    )
    assert _segment_at(segs_2098, _local(2098, 1, 5, 11, 0)) == segs_2098[0]
    assert _segment_at(segs_2098, _local(2098, 1, 5, 12, 0)) is None


def test_non_change_years_in_childhood_and_mid_step_are_determined() -> None:
    """非換運年：童限整年與步內整年皆為單一 determined 段且 is_change_year=False。"""
    steps, end_rng = _ten_step_schedule(
        step1_range=_range(_local(2000, 7, 1, 8, 0), _local(2000, 7, 1, 8, 0))
    )
    is_change_child, segs_child = build_year_segments(
        year=1998,
        liunian_gz=GanZhi(stem=4, branch=2, index=14),  # 1998 戊寅
        step_boundaries=steps,
        end_boundary=end_rng,
        settings=DEFAULT_BAZI_SETTINGS,
    )
    is_change_mid, segs_mid = build_year_segments(
        year=2005,
        liunian_gz=GanZhi(stem=1, branch=9, index=21),  # 2005 乙酉
        step_boundaries=steps,
        end_boundary=end_rng,
        settings=DEFAULT_BAZI_SETTINGS,
    )

    assert is_change_child is False
    assert len(segs_child) == 1
    assert segs_child[0].status is SegmentStatus.DETERMINED
    assert segs_child[0].attributions[0].attribution == Attribution(
        kind=AttributionKind.CHILDHOOD, step=None
    )
    assert segs_child[0].attributions[0].dayun_events == ()

    assert is_change_mid is False
    assert len(segs_mid) == 1
    assert segs_mid[0].status is SegmentStatus.DETERMINED
    assert segs_mid[0].attributions[0].attribution == Attribution(
        kind=AttributionKind.DAYUN, step=1
    )


def test_invalid_boundary_inputs_raise_value_error() -> None:
    """不合法界限（帶時區、L > U、is_unique 矛盾或順序倒置）須拋 ValueError。"""
    aware = dt.datetime(2000, 7, 1, 8, 0, tzinfo=dt.UTC)
    steps_aware = ((1, REN_WU, _range(aware, aware)),)
    with pytest.raises(ValueError):
        build_year_segments(
            year=2000,
            liunian_gz=JIA_CHEN,
            step_boundaries=steps_aware,
            end_boundary=_range(_local(2010, 7, 1, 8, 0), _local(2010, 7, 1, 8, 0)),
            settings=DEFAULT_BAZI_SETTINGS,
        )

    inverted = LocalDateTimeRange(
        earliest=_local(2000, 11, 1, 8, 0),
        latest=_local(2000, 7, 1, 8, 0),
        is_unique=False,
    )
    with pytest.raises(ValueError):
        build_year_segments(
            year=2000,
            liunian_gz=JIA_CHEN,
            step_boundaries=((1, REN_WU, inverted),),
            end_boundary=_range(_local(2010, 7, 1, 8, 0), _local(2010, 7, 1, 8, 0)),
            settings=DEFAULT_BAZI_SETTINGS,
        )
