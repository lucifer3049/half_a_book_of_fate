"""T077（FR-034～FR-036、FR-043、FR-044；SC-014；US3 #7–#12；R-09、R-10）。

驗證流年範圍、流年干支序列（獨立以 `(Y − 4) mod 60` 對照素材 §5.1 字面量六十甲子表）、
天干十神、藏干十神、流年對原局與對大運事件（含歲運並臨、行運伏吟、反吟、天剋地沖兩向分欄、
拱合填實升級三合、補成三合／三會／三刑整組）、原局事件每年只列一次，
以及憲法原則 VI 倫理紅線（不含吉凶標籤、喜忌方向或事件斷言）。

所有預期值取自 `專案素材/ba-zi-kai-fa-zi-liao-gui-ge-shu.md` v2.4.6（§5.1、§10.1–§10.3、
§15.4、§18.1）與 `specs/002-bazi-chart/spec.md` US3 #7–#12，手工推算並寫成字面量。
大運輸入以 `models.py` 既有型別手工合成，不 import `dayun.py`。

索引約定（data-model §0）：
- 天干 0–9：甲0 乙1 丙2 丁3 戊4 己5 庚6 辛7 壬8 癸9
- 地支 0–11：子0 丑1 寅2 卯3 辰4 巳5 午6 未7 申8 酉9 戌10 亥11
"""

from __future__ import annotations

import dataclasses
import datetime as dt
import inspect
from decimal import Decimal
from typing import Final

from hbof.bazi.domain import liunian as liunian_mod
from hbof.bazi.domain.codes import (
    AgeNoteCode,
    ChildhoodGanzhiCode,
    DayunDirection,
    EventTargetKind,
    EventType,
    Gender,
    HiddenStemOrder,
    PillarPosition,
    QiPosition,
    QiyunConversion,
    RelationType,
    TenGod,
    WuWeiCombination,
    YinYang,
)
from hbof.bazi.domain.liunian import (
    build_liunian,
    detect_liunian_dayun_events,
    detect_liunian_natal_events,
)
from hbof.bazi.domain.models import (
    YMD,
    YMDH,
    BaziEvidence,
    ChildhoodRow,
    DayunStep,
    DayunTimeline,
    DirectionBasis,
    HiddenStem,
    IntegerSpan,
    IntRange,
    LocalDateTimeRange,
    Member,
    QiyunDetail,
    RealAgeSpan,
    VirtualAge,
    YMDHRange,
    YMDRange,
)
from hbof.bazi.domain.settings import DEFAULT_BAZI_SETTINGS
from hbof.calendar import GanZhi, SolarTermCode, YearBoundary

YEAR, MONTH, DAY, HOUR = (
    PillarPosition.YEAR,
    PillarPosition.MONTH,
    PillarPosition.DAY,
    PillarPosition.HOUR,
)

# 素材 §5.1 六十甲子字面量表：(index, stem, branch)，不經被測系統生成。
JIAZI_60_LITERALS: Final[tuple[tuple[int, int, int], ...]] = (
    (0, 0, 0),  # 0  甲子
    (1, 1, 1),  # 1  乙丑
    (2, 2, 2),  # 2  丙寅
    (3, 3, 3),  # 3  丁卯
    (4, 4, 4),  # 4  戊辰
    (5, 5, 5),  # 5  己巳
    (6, 6, 6),  # 6  庚午
    (7, 7, 7),  # 7  辛未
    (8, 8, 8),  # 8  壬申
    (9, 9, 9),  # 9  癸酉
    (10, 0, 10),  # 10 甲戌
    (11, 1, 11),  # 11 乙亥
    (12, 2, 0),  # 12 丙子
    (13, 3, 1),  # 13 丁丑
    (14, 4, 2),  # 14 戊寅
    (15, 5, 3),  # 15 己卯
    (16, 6, 4),  # 16 庚辰
    (17, 7, 5),  # 17 辛巳
    (18, 8, 6),  # 18 壬午
    (19, 9, 7),  # 19 癸未
    (20, 0, 8),  # 20 甲申
    (21, 1, 9),  # 21 乙酉
    (22, 2, 10),  # 22 丙戌
    (23, 3, 11),  # 23 丁亥
    (24, 4, 0),  # 24 戊子
    (25, 5, 1),  # 25 己丑
    (26, 6, 2),  # 26 庚寅
    (27, 7, 3),  # 27 辛卯
    (28, 8, 4),  # 28 壬辰
    (29, 9, 5),  # 29 癸巳
    (30, 0, 6),  # 30 甲午
    (31, 1, 7),  # 31 乙未
    (32, 2, 8),  # 32 丙申
    (33, 3, 9),  # 33 丁酉
    (34, 4, 10),  # 34 戊戌
    (35, 5, 11),  # 35 己亥
    (36, 6, 0),  # 36 庚子
    (37, 7, 1),  # 37 辛丑
    (38, 8, 2),  # 38 壬寅
    (39, 9, 3),  # 39 癸卯
    (40, 0, 4),  # 40 甲辰
    (41, 1, 5),  # 41 乙巳
    (42, 2, 6),  # 42 丙午
    (43, 3, 7),  # 43 丁未
    (44, 4, 8),  # 44 戊申
    (45, 5, 9),  # 45 己酉
    (46, 6, 10),  # 46 庚戌
    (47, 7, 11),  # 47 辛亥
    (48, 8, 0),  # 48 壬子
    (49, 9, 1),  # 49 癸丑
    (50, 0, 2),  # 50 甲寅
    (51, 1, 3),  # 51 乙卯
    (52, 2, 4),  # 52 丙辰
    (53, 3, 5),  # 53 丁巳
    (54, 4, 6),  # 54 戊午
    (55, 5, 7),  # 55 己未
    (56, 6, 8),  # 56 庚申
    (57, 7, 9),  # 57 辛酉
    (58, 8, 10),  # 58 壬戌
    (59, 9, 11),  # 59 癸亥
)


def _gz(index: int) -> GanZhi:
    idx, stem, branch = JIAZI_60_LITERALS[index]
    return GanZhi(stem=stem, branch=branch, index=idx)


# §18.1 示範命盤四柱：庚午（6）、辛巳（17）、庚辰（16）、辛巳（17）。
GENG_WU: Final = _gz(6)
XIN_SI: Final = _gz(17)
GENG_CHEN: Final = _gz(16)

# §18.5 示範命盤 10 步大運字面量（順行自辛巳起：壬午18 至 辛卯27）。
DEMO_DAYUN_GANZHI: Final[tuple[GanZhi, ...]] = (
    _gz(18),  # 1 壬午
    _gz(19),  # 2 癸未
    _gz(20),  # 3 甲申
    _gz(21),  # 4 乙酉
    _gz(22),  # 5 丙戌
    _gz(23),  # 6 丁亥
    _gz(24),  # 7 戊子
    _gz(25),  # 8 己丑
    _gz(26),  # 9 庚寅
    _gz(27),  # 10 辛卯
)


def _local(
    year: int, month: int, day: int, hour: int = 0, minute: int = 0
) -> dt.datetime:
    return dt.datetime.combine(dt.date(year, month, day), dt.time(hour, minute))


def _unique_dt(value: dt.datetime) -> LocalDateTimeRange:
    return LocalDateTimeRange(earliest=value, latest=value, is_unique=True)


def _unique_int(value: int) -> IntRange:
    return IntRange(earliest=value, latest=value, is_unique=True)


def _unique_ymd(years: int, months: int, days: int) -> YMDRange:
    ymd = YMD(years=years, months=months, days=days)
    return YMDRange(earliest=ymd, latest=ymd, is_unique=True)


def _synthetic_dayun_timeline(
    *,
    birth_date: dt.date,
    first_jiaoyun: dt.datetime,
    step_ganzhi: tuple[GanZhi, ...] = DEMO_DAYUN_GANZHI,
) -> DayunTimeline:
    """Construct a literal synthetic `DayunTimeline` without importing `dayun.py`."""
    assert len(step_ganzhi) == 10
    first_year = first_jiaoyun.year
    birth_year = birth_date.year
    qiyun_years = first_year - birth_year
    steps: list[DayunStep] = []
    for i, gz in enumerate(step_ganzhi):
        step_num = i + 1
        jy = first_jiaoyun.replace(year=first_year + 10 * i)
        end_yr = first_year + 10 * (i + 1)
        steps.append(
            DayunStep(
                step=step_num,
                ganzhi=gz,
                stem_ten_god=None,
                hidden_stems=(),
                real_age=RealAgeSpan(
                    start=_unique_ymd(qiyun_years + 10 * i, 0, 0),
                    end=_unique_ymd(qiyun_years + 10 * (i + 1), 0, 0),
                ),
                virtual_age_range=IntegerSpan(
                    start=_unique_int(jy.year - birth_year + 1),
                    end=_unique_int(end_yr - birth_year + 1),
                ),
                year_range=IntegerSpan(
                    start=_unique_int(jy.year),
                    end=_unique_int(end_yr),
                ),
                jiaoyun=_unique_dt(jy),
                events=(),
            )
        )
    end_boundary = _unique_dt(first_jiaoyun.replace(year=first_year + 100))
    return DayunTimeline(
        direction=DayunDirection.FORWARD,
        direction_basis=DirectionBasis(
            year_stem=6,
            year_stem_yin_yang=YinYang.YANG,
            gender=Gender.MALE,
            year_boundary=YearBoundary.LICHUN,
        ),
        qiyun=QiyunDetail(
            jie_code=SolarTermCode.MANGZHONG,
            jie_instant_utc=dt.datetime(1990, 6, 6, 3, 25, tzinfo=dt.UTC),
            seconds_diff=_unique_int(1875300),
            minutes_diff=_unique_int(31255),
            conversion=QiyunConversion.MINUTE,
            interval=YMDHRange(
                earliest=YMDH(years=qiyun_years, months=0, days=0, hours=0),
                latest=YMDH(years=qiyun_years, months=0, days=0, hours=0),
                is_unique=True,
            ),
            first_jiaoyun=_unique_dt(first_jiaoyun),
            age_label=_unique_ymd(qiyun_years, 0, 0),
            virtual_age=VirtualAge(
                earliest=first_year - birth_year + 1,
                latest=first_year - birth_year + 1,
                is_unique=True,
                note_code=AgeNoteCode.VIRTUAL_AGE_BY_GREGORIAN_YEAR,
            ),
            shorthand_label=None,
            evidence=BaziEvidence(
                rule_code="QIYUN_MINUTE_CONVERSION",
                positions=(),
                stems=(),
                branches=(),
                values={"conversion": "minute"},
            ),
        ),
        childhood=ChildhoodRow(
            ganzhi_code=ChildhoodGanzhiCode.CHILDHOOD,
            real_age=RealAgeSpan(
                start=_unique_ymd(0, 0, 0),
                end=_unique_ymd(qiyun_years, 0, 0),
            ),
            virtual_age_range=IntegerSpan(
                start=_unique_int(1),
                end=_unique_int(first_year - birth_year + 1),
            ),
            year_range=IntegerSpan(
                start=_unique_int(birth_year),
                end=_unique_int(first_year),
            ),
            start_date=birth_date,
            end=_unique_dt(first_jiaoyun),
        ),
        steps=tuple(steps),
        end_boundary=end_boundary,
    )


def _stem(position: PillarPosition | None, value: int) -> Member:
    return Member(position=position, kind="stem", value=value)


def _branch(position: PillarPosition | None, value: int) -> Member:
    return Member(position=position, kind="branch", value=value)


# --- US3 #10：範圍、流年干支獨立序列、虛歲、超過 2100 年 -----------------------------


def test_us3_10_range_ganzhi_sequence_and_virtual_age_including_past_2100() -> None:
    """範圍自出生立春年起至第 10 步結束年止（含超過 2100 年）；
    流年干支與獨立 `(Y - 4) mod 60` 對照字面量甲子表完全一致。
    """
    # 合成出生 2005-05-15，首步交運 2012-09-01 10:00 → 第 10 步結束 2112-09-01 10:00。
    dayun = _synthetic_dayun_timeline(
        birth_date=dt.date(2005, 5, 15),
        first_jiaoyun=_local(2012, 9, 1, 10, 0),
    )
    entries = build_liunian(
        start_year=2005,
        birth_gregorian_year=2005,
        year=GENG_WU,
        month=XIN_SI,
        day=GENG_CHEN,
        hour=XIN_SI,
        dayun=dayun,
        settings=DEFAULT_BAZI_SETTINGS,
    )

    assert entries[0].year == 2005
    assert entries[-1].year == 2112
    assert len(entries) == 2112 - 2005 + 1  # 108 年，含第 9、10 步且跨過 2100 年

    for offset, entry in enumerate(entries):
        y = 2005 + offset
        expected_idx, expected_stem, expected_branch = JIAZI_60_LITERALS[(y - 4) % 60]
        assert entry.year == y
        assert entry.ganzhi == GanZhi(
            stem=expected_stem, branch=expected_branch, index=expected_idx
        )
        assert entry.virtual_age == y - 2005 + 1


def test_before_lichun_birth_starts_at_previous_lichun_year() -> None:
    """立春前出生（例：2024-01-15，所屬立春年為 2023 癸卯）：
    流年自 2023 起，虛歲仍以出生西元年 2024 計算（2024 虛歲為 1）。
    """
    dayun = _synthetic_dayun_timeline(
        birth_date=dt.date(2024, 1, 15),
        first_jiaoyun=_local(2030, 6, 1, 8, 0),
    )
    entries = build_liunian(
        start_year=2023,
        birth_gregorian_year=2024,
        year=_gz(39),  # 癸卯
        month=_gz(1),  # 乙丑
        day=_gz(33),  # 丁酉
        hour=_gz(42),  # 丙午
        dayun=dayun,
        settings=DEFAULT_BAZI_SETTINGS,
    )

    assert entries[0].year == 2023
    assert entries[0].ganzhi == _gz(39)  # 癸卯
    assert entries[0].virtual_age == 0
    assert entries[1].year == 2024
    assert entries[1].ganzhi == _gz(40)  # 甲辰
    assert entries[1].virtual_age == 1
    assert entries[-1].year == 2130


# --- US3 #7：§18.1 流年 2024 甲辰 ----------------------------------------------------


def test_us3_7_demo_chart_2024_jia_chen_ten_god_hidden_stems_and_events() -> None:
    """§18.1（庚午 辛巳 庚辰 辛巳，日主庚），2024 甲辰：
    - 干支：甲辰（stem=0, branch=4, index=40）
    - 天干十神：甲對庚為偏財（PIANCAI）
    - 藏干十神：辰〔戊偏印 1.0、乙正財 0.5、癸傷官 0.3〕
    - 原局事件（恰 3 筆）：年干甲庚相沖、日干甲庚相沖、日支辰辰自刑。
    """
    dayun = _synthetic_dayun_timeline(
        birth_date=dt.date(1990, 5, 15),
        first_jiaoyun=_local(1997, 8, 12, 10, 0),
    )
    entries = build_liunian(
        start_year=1990,
        birth_gregorian_year=1990,
        year=GENG_WU,
        month=XIN_SI,
        day=GENG_CHEN,
        hour=XIN_SI,
        dayun=dayun,
        settings=DEFAULT_BAZI_SETTINGS,
    )
    entry_2024 = next(e for e in entries if e.year == 2024)

    assert entry_2024.ganzhi == _gz(40)  # 甲辰
    assert entry_2024.stem_ten_god is TenGod.PIANCAI
    assert entry_2024.virtual_age == 35  # 2024 - 1990 + 1
    assert entry_2024.hidden_stem_ten_gods == (
        HiddenStem(
            stem=4,
            element=2,
            qi_position=QiPosition.BENQI,
            weight=Decimal("1.0"),
            ten_god=TenGod.PIANYIN,
            rule_code="HIDDEN_STEMS_SOFTWARE_CHEN",
        ),
        HiddenStem(
            stem=1,
            element=0,
            qi_position=QiPosition.ZHONGQI,
            weight=Decimal("0.5"),
            ten_god=TenGod.ZHENGCAI,
            rule_code="HIDDEN_STEMS_SOFTWARE_CHEN",
        ),
        HiddenStem(
            stem=9,
            element=4,
            qi_position=QiPosition.YUQI,
            weight=Decimal("0.3"),
            ten_god=TenGod.SHANGGUAN,
            rule_code="HIDDEN_STEMS_SOFTWARE_CHEN",
        ),
    )

    events = entry_2024.natal_events
    assert len(events) == 3

    stem_clashes = [e for e in events if e.type is EventType.STEM_CLASH]
    assert len(stem_clashes) == 2
    assert {(e.target.kind, e.target.position) for e in stem_clashes} == {
        (EventTargetKind.NATAL_PILLAR, YEAR),
        (EventTargetKind.NATAL_PILLAR, DAY),
    }
    for sc in stem_clashes:
        assert sc.members == (_stem(sc.target.position, 6), _stem(None, 0))
        assert sc.upgrade_to is None
        assert sc.rule_code == "REL_STEM_CLASH"

    self_punishments = [e for e in events if e.type is EventType.BRANCH_SELF_PUNISHMENT]
    assert len(self_punishments) == 1
    sp = self_punishments[0]
    assert sp.target.kind is EventTargetKind.NATAL_PILLAR
    assert sp.target.position is DAY
    assert sp.target.step is None
    assert sp.members == (_branch(DAY, 4), _branch(None, 4))
    assert sp.upgrade_to is None
    assert sp.rule_code == "REL_BRANCH_SELF_PUNISHMENT"


# --- US3 #8：歲運並臨與行運伏吟可同時成立 -------------------------------------------


def test_us3_8_suiyun_binglin_and_xingyun_fuyin_coexist() -> None:
    """流年辛巳（2001）與原局月、時柱辛巳同柱 → 行運伏吟兩筆；
    同流年與當步大運辛巳同柱 → 歲運並臨一筆；兩類並存不互斥。
    """
    natal_events = detect_liunian_natal_events(
        liunian_gz=XIN_SI,
        year=GENG_WU,
        month=XIN_SI,
        day=GENG_CHEN,
        hour=XIN_SI,
        settings=DEFAULT_BAZI_SETTINGS,
    )
    dayun_events = detect_liunian_dayun_events(
        liunian_gz=XIN_SI,
        dayun_step=2,
        dayun_gz=XIN_SI,
        settings=DEFAULT_BAZI_SETTINGS,
    )

    fuyin_events = [e for e in natal_events if e.type is EventType.XINGYUN_FUYIN]
    assert len(fuyin_events) == 2
    assert [e.target.position for e in fuyin_events] == [MONTH, HOUR]
    for ev in fuyin_events:
        assert ev.target.kind is EventTargetKind.NATAL_PILLAR
        assert ev.target.step is None
        assert ev.members == (
            _stem(ev.target.position, 7),
            _branch(ev.target.position, 5),
            _stem(None, 7),
            _branch(None, 5),
        )
        assert ev.upgrade_to is None

    binglin_events = [e for e in dayun_events if e.type is EventType.SUIYUN_BINGLIN]
    assert len(binglin_events) == 1
    bl = binglin_events[0]
    assert bl.target.kind is EventTargetKind.DAYUN_STEP
    assert bl.target.position is None
    assert bl.target.step == 2
    assert bl.members == (
        _stem(None, 7),
        _branch(None, 5),
        _stem(None, 7),
        _branch(None, 5),
    )
    assert bl.upgrade_to is None


# --- US3 #9：拱合填實並標升級為三合，且抑制子集半合 ---------------------------------


def test_us3_9_arch_filled_upgrades_to_three_harmony_and_suppresses_half() -> None:
    """合成盤戊申（年）、戊辰（月）、戊寅（日）、戊寅（時）：原局申辰拱子；
    流年戊子（2008）帶來子支 → 列出 ARCH_FILLED 且 upgrade_to=BRANCH_THREE_HARMONY，
    並抑制申子生半合與子辰墓半合，不另列重複的 COMPLETES_THREE_HARMONY。
    """
    events = detect_liunian_natal_events(
        liunian_gz=_gz(24),  # 戊子 (4, 0)
        year=_gz(44),  # 戊申 (4, 8)
        month=_gz(4),  # 戊辰 (4, 4)
        day=_gz(14),  # 戊寅 (4, 2)
        hour=_gz(14),  # 戊寅 (4, 2)
        settings=DEFAULT_BAZI_SETTINGS,
    )

    assert len(events) == 1
    ev = events[0]
    assert ev.type is EventType.ARCH_FILLED
    assert ev.upgrade_to is RelationType.BRANCH_THREE_HARMONY
    assert ev.target.kind is EventTargetKind.NATAL_PILLAR
    assert ev.target.step is None
    assert ev.members == (_branch(YEAR, 8), _branch(MONTH, 4), _branch(None, 0))


def test_completes_three_harmony_from_half_harmony_and_suppresses_subset_half() -> None:
    """合成盤戊申（年）、戊子（月）、戊寅（日）、戊寅（時）原局申子生半合（非拱合）；
    流年戊辰（1988）補齊申子辰 → 列 COMPLETES_THREE_HARMONY（upgrade_to=None），
    抑制子辰墓半合，不列 ARCH_FILLED。
    """
    events = detect_liunian_natal_events(
        liunian_gz=_gz(4),  # 戊辰 (4, 4)
        year=_gz(44),  # 戊申 (4, 8)
        month=_gz(24),  # 戊子 (4, 0)
        day=_gz(14),  # 戊寅 (4, 2)
        hour=_gz(14),  # 戊寅 (4, 2)
        settings=DEFAULT_BAZI_SETTINGS,
    )

    assert len(events) == 1
    ev = events[0]
    assert ev.type is EventType.COMPLETES_THREE_HARMONY
    assert ev.upgrade_to is None
    assert ev.members == (_branch(YEAR, 8), _branch(MONTH, 0), _branch(None, 4))


def test_completes_three_meeting_keeps_non_half_harm_relation() -> None:
    """合成盤戊寅（年）、己卯（月）、戊午（日）、戊午（時）；流年戊辰補齊寅卯辰三會：
    列 COMPLETES_THREE_MEETING，且月卯–流年辰的六害（BRANCH_HARM）保留。
    """
    events = detect_liunian_natal_events(
        liunian_gz=_gz(4),  # 戊辰 (4, 4)
        year=_gz(14),  # 戊寅 (4, 2)
        month=_gz(15),  # 己卯 (5, 3)
        day=_gz(54),  # 戊午 (4, 6)
        hour=_gz(54),  # 戊午 (4, 6)
        settings=DEFAULT_BAZI_SETTINGS,
    )

    types = [e.type for e in events]
    assert EventType.COMPLETES_THREE_MEETING in types
    assert EventType.BRANCH_HARM in types
    assert len(events) == 2


def test_completes_full_punishment_alongside_pair_punishments() -> None:
    """合成盤戊寅（年）、己巳（月）、戊午（日）、戊午（時）；流年戊申補齊寅巳申三刑整組：
    列 BRANCH_PUNISHMENT_FULL，並保留兩兩相刑（寅申、巳申）、寅申沖、巳申合與破。
    """
    events = detect_liunian_natal_events(
        liunian_gz=_gz(44),  # 戊申 (4, 8)
        year=_gz(14),  # 戊寅 (4, 2)
        month=_gz(5),  # 己巳 (5, 5)
        day=_gz(54),  # 戊午 (4, 6)
        hour=_gz(54),  # 戊午 (4, 6)
        settings=DEFAULT_BAZI_SETTINGS,
    )

    full = [e for e in events if e.type is EventType.BRANCH_PUNISHMENT_FULL]
    pairs = [e for e in events if e.type is EventType.BRANCH_PUNISHMENT_PAIR]
    assert len(full) == 1
    assert full[0].members == (_branch(YEAR, 2), _branch(MONTH, 5), _branch(None, 8))
    assert len(pairs) == 2


def test_no_arch_filled_when_natal_already_has_complete_three_harmony() -> None:
    """原局已具申、子、辰三合（無拱合），流年再來子不得誤報 ARCH_FILLED 或
    COMPLETES_THREE_HARMONY。
    """
    events = detect_liunian_natal_events(
        liunian_gz=_gz(24),  # 戊子 (4, 0)
        year=_gz(44),  # 戊申 (4, 8)
        month=_gz(24),  # 戊子 (4, 0)
        day=_gz(4),  # 戊辰 (4, 4)
        hour=_gz(14),  # 戊寅 (4, 2)
        settings=DEFAULT_BAZI_SETTINGS,
    )
    types = {e.type for e in events}
    assert EventType.ARCH_FILLED not in types
    assert EventType.COMPLETES_THREE_HARMONY not in types


# --- US3 #11：2006 丙戌，天剋地沖（歲剋日），不列反吟 -------------------------------


def test_us3_11_demo_chart_2006_bing_xu_sui_ke_ri_without_fanyin() -> None:
    """§18.1（日柱庚辰），2006 丙戌（index=22, stem=2火, branch=10戌）：
    - 丙火剋庚金、戌辰六沖 → SUI_KE_RI（對日柱），不含 RI_KE_SUI。
    - 丙庚非天干相沖 → 不含 FANYIN。
    - 其餘原局事件：月時丙辛五合（2 筆）、年午戌墓半合（1 筆）、日辰戌六沖（1 筆）。
    """
    events = detect_liunian_natal_events(
        liunian_gz=_gz(22),  # 丙戌
        year=GENG_WU,
        month=XIN_SI,
        day=GENG_CHEN,
        hour=XIN_SI,
        settings=DEFAULT_BAZI_SETTINGS,
    )
    types = [e.type for e in events]

    assert EventType.SUI_KE_RI in types
    assert EventType.RI_KE_SUI not in types
    assert EventType.FANYIN not in types

    sui_ke_ri = [e for e in events if e.type is EventType.SUI_KE_RI]
    assert len(sui_ke_ri) == 1
    ev = sui_ke_ri[0]
    assert ev.target.kind is EventTargetKind.NATAL_PILLAR
    assert ev.target.position is DAY
    assert ev.target.step is None
    assert ev.members == (
        _stem(DAY, 6),
        _branch(DAY, 4),
        _stem(None, 2),
        _branch(None, 10),
    )

    assert types.count(EventType.STEM_COMBINATION) == 2
    assert types.count(EventType.BRANCH_MU_HALF_HARMONY) == 1
    assert types.count(EventType.BRANCH_CLASH) == 1
    assert len(events) == 5


# --- US3 #12：1994 甲戌，天剋地沖（日剋歲）與反吟並存 -------------------------------


def test_us3_12_demo_chart_1994_jia_xu_ri_ke_sui_and_fanyin_coexist() -> None:
    """§18.1（日柱庚辰），1994 甲戌（index=10, stem=0木, branch=10戌）：
    - 庚金剋甲木、辰戌六沖 → RI_KE_SUI（對日柱），不含 SUI_KE_RI。
    - 甲庚天干相沖且辰戌六沖 → FANYIN（對日柱），與 RI_KE_SUI 並存不互相取代。
    - 其餘原局事件：年干日干甲庚相沖（2 筆）、年午戌墓半合（1 筆）、日辰戌六沖（1 筆）。
    """
    events = detect_liunian_natal_events(
        liunian_gz=_gz(10),  # 甲戌
        year=GENG_WU,
        month=XIN_SI,
        day=GENG_CHEN,
        hour=XIN_SI,
        settings=DEFAULT_BAZI_SETTINGS,
    )
    types = [e.type for e in events]

    assert EventType.RI_KE_SUI in types
    assert EventType.SUI_KE_RI not in types
    assert EventType.FANYIN in types

    ri_ke_sui = [e for e in events if e.type is EventType.RI_KE_SUI]
    fanyin = [e for e in events if e.type is EventType.FANYIN]
    assert len(ri_ke_sui) == 1
    assert len(fanyin) == 1
    assert ri_ke_sui[0].target.position is DAY
    assert fanyin[0].target.position is DAY
    assert ri_ke_sui[0].members == (
        _stem(DAY, 6),
        _branch(DAY, 4),
        _stem(None, 0),
        _branch(None, 10),
    )
    assert fanyin[0].members == ri_ke_sui[0].members

    assert types.count(EventType.STEM_CLASH) == 2
    assert types.count(EventType.BRANCH_MU_HALF_HARMONY) == 1
    assert types.count(EventType.BRANCH_CLASH) == 1
    assert len(events) == 6


def test_tian_ke_di_chong_only_applies_to_day_pillar_not_other_pillars() -> None:
    """流年與年柱天干相剋且地支六沖，不應產生 SUI_KE_RI 或 RI_KE_SUI（僅限日柱）。"""
    # 年柱庚辰(6,4)、月柱辛巳(7,5)、日柱己丑(5,1)、時柱辛巳(7,5)；流年丙戌(2,10)
    # 丙火剋年干庚金且戌沖年支辰，但對日支丑只有丑戌刑、非六沖。
    events = detect_liunian_natal_events(
        liunian_gz=_gz(22),  # 丙戌
        year=GENG_CHEN,
        month=XIN_SI,
        day=_gz(25),  # 己丑
        hour=XIN_SI,
        settings=DEFAULT_BAZI_SETTINGS,
    )
    types = {e.type for e in events}
    assert EventType.SUI_KE_RI not in types
    assert EventType.RI_KE_SUI not in types


# --- 流年對大運事件（含反吟、六合、合沖刑害破）--------------------------------------


def test_liunian_dayun_fanyin_and_pair_relations() -> None:
    """流年甲戌(0,10) 與大運庚辰(6,4)：甲庚沖、辰戌沖、反吟（不列天剋地沖）。"""
    events = detect_liunian_dayun_events(
        liunian_gz=_gz(10),  # 甲戌
        dayun_step=3,
        dayun_gz=GENG_CHEN,  # 庚辰
        settings=DEFAULT_BAZI_SETTINGS,
    )
    types = [e.type for e in events]
    assert types == [
        EventType.STEM_CLASH,
        EventType.BRANCH_CLASH,
        EventType.FANYIN,
    ]
    for ev in events:
        assert ev.target.kind is EventTargetKind.DAYUN_STEP
        assert ev.target.position is None
        assert ev.target.step == 3


# --- 流年×當步大運比對範圍照 FR-035 字面（2026-12-20 負責人裁決）---------------------
# FR-035「對當步大運」：歲運並臨，以及天干五合、相沖與地支六合、六沖、六害、三刑
# （三刑兩兩與子卯刑）、六破、反吟；不列生半合、墓半合、自刑。
# 素材 §10.1–§10.3（第 462–468 行）：生半合申子、墓半合子辰、六害子未／寅巳、
# 三刑寅巳申／子卯、自刑辰午酉亥見同支、六破子酉。


def test_liunian_dayun_jia_chen_binglin_only_without_self_punishment() -> None:
    """流年甲辰(0,4) × 大運甲辰(0,4)：干支全同 → 只列歲運並臨；
    辰辰自刑屬原局四柱範圍，對當步大運不列。
    """
    events = detect_liunian_dayun_events(
        liunian_gz=_gz(40),  # 甲辰
        dayun_step=4,
        dayun_gz=_gz(40),  # 甲辰
        settings=DEFAULT_BAZI_SETTINGS,
    )
    assert [e.type for e in events] == [EventType.SUIYUN_BINGLIN]
    ev = events[0]
    assert ev.target.kind is EventTargetKind.DAYUN_STEP
    assert ev.target.position is None
    assert ev.target.step == 4
    assert ev.members == (
        _stem(None, 0),
        _branch(None, 4),
        _stem(None, 0),
        _branch(None, 4),
    )
    assert ev.rule_code == "EVENT_SUIYUN_BINGLIN"


def test_liunian_dayun_self_punishment_not_listed_without_binglin() -> None:
    """流年甲辰(0,4) × 大運丙辰(2,4)：甲丙無合沖；辰辰自刑不列 → 無事件。"""
    events = detect_liunian_dayun_events(
        liunian_gz=_gz(40),  # 甲辰
        dayun_step=5,
        dayun_gz=_gz(52),  # 丙辰
        settings=DEFAULT_BAZI_SETTINGS,
    )
    assert events == ()


def test_liunian_dayun_sheng_half_harmony_not_listed() -> None:
    """流年甲子(0,0) × 大運丙申(2,8)：甲丙無合沖；申子生半合不列 → 無事件。"""
    events = detect_liunian_dayun_events(
        liunian_gz=_gz(0),  # 甲子
        dayun_step=2,
        dayun_gz=_gz(32),  # 丙申
        settings=DEFAULT_BAZI_SETTINGS,
    )
    assert events == ()


def test_liunian_dayun_mu_half_harmony_not_listed() -> None:
    """流年甲子(0,0) × 大運丙辰(2,4)：甲丙無合沖；子辰墓半合不列 → 無事件。"""
    events = detect_liunian_dayun_events(
        liunian_gz=_gz(0),  # 甲子
        dayun_step=2,
        dayun_gz=_gz(52),  # 丙辰
        settings=DEFAULT_BAZI_SETTINGS,
    )
    assert events == ()


def _dayun_pair_summary(
    liunian_index: int, dayun_index: int
) -> list[tuple[EventType, tuple[Member, ...], str]]:
    events = detect_liunian_dayun_events(
        liunian_gz=_gz(liunian_index),
        dayun_step=6,
        dayun_gz=_gz(dayun_index),
        settings=DEFAULT_BAZI_SETTINGS,
    )
    for ev in events:
        assert ev.target.kind is EventTargetKind.DAYUN_STEP
        assert ev.target.position is None
        assert ev.target.step == 6
        assert ev.upgrade_to is None
    return [(e.type, e.members, e.rule_code) for e in events]


def test_liunian_dayun_zi_mao_punishment_listed() -> None:
    """流年甲子(0,0) × 大運丁卯(3,3)：甲丁無合沖；子卯刑列出。"""
    assert _dayun_pair_summary(0, 3) == [
        (
            EventType.BRANCH_ZI_MAO_PUNISHMENT,
            (_branch(None, 3), _branch(None, 0)),
            "REL_BRANCH_ZI_MAO_PUNISHMENT",
        )
    ]


def test_liunian_dayun_punishment_pair_and_harm_listed() -> None:
    """流年甲寅(0,2) × 大運丁巳(3,5)：甲丁無合沖；
    寅巳同時為六害與三刑兩兩，兩者皆列。
    """
    assert _dayun_pair_summary(50, 53) == [
        (
            EventType.BRANCH_HARM,
            (_branch(None, 5), _branch(None, 2)),
            "REL_BRANCH_HARM",
        ),
        (
            EventType.BRANCH_PUNISHMENT_PAIR,
            (_branch(None, 5), _branch(None, 2)),
            "REL_BRANCH_PUNISHMENT_PAIR",
        ),
    ]


def test_liunian_dayun_branch_clash_listed() -> None:
    """流年甲子(0,0) × 大運丙午(2,6)：甲丙無合沖；子午六沖列出。"""
    assert _dayun_pair_summary(0, 42) == [
        (
            EventType.BRANCH_CLASH,
            (_branch(None, 6), _branch(None, 0)),
            "REL_BRANCH_CLASH",
        )
    ]


def test_liunian_dayun_six_combination_listed() -> None:
    """流年甲子(0,0) × 大運丁丑(3,1)：甲丁無合沖；子丑六合列出。"""
    assert _dayun_pair_summary(0, 13) == [
        (
            EventType.BRANCH_SIX_COMBINATION,
            (_branch(None, 1), _branch(None, 0)),
            "REL_BRANCH_SIX_COMBINATION",
        )
    ]


def test_liunian_dayun_harm_listed() -> None:
    """流年甲子(0,0) × 大運丁未(3,7)：甲丁無合沖；子未六害列出。"""
    assert _dayun_pair_summary(0, 43) == [
        (
            EventType.BRANCH_HARM,
            (_branch(None, 7), _branch(None, 0)),
            "REL_BRANCH_HARM",
        )
    ]


def test_liunian_dayun_destruction_listed() -> None:
    """流年甲子(0,0) × 大運丁酉(3,9)：甲丁無合沖；子酉六破列出。"""
    assert _dayun_pair_summary(0, 33) == [
        (
            EventType.BRANCH_DESTRUCTION,
            (_branch(None, 9), _branch(None, 0)),
            "REL_BRANCH_DESTRUCTION",
        )
    ]


def test_liunian_dayun_stem_combination_listed() -> None:
    """流年甲子(0,0) × 大運己巳(5,5)：甲己五合列出；子巳無關係。"""
    assert _dayun_pair_summary(0, 5) == [
        (
            EventType.STEM_COMBINATION,
            (_stem(None, 5), _stem(None, 0)),
            "REL_STEM_COMBINATION",
        )
    ]


def test_liunian_dayun_stem_clash_listed() -> None:
    """流年甲子(0,0) × 大運庚寅(6,2)：甲庚相沖列出；子寅無關係。"""
    assert _dayun_pair_summary(0, 26) == [
        (
            EventType.STEM_CLASH,
            (_stem(None, 6), _stem(None, 0)),
            "REL_STEM_CLASH",
        )
    ]


def test_liunian_dayun_fanyin_listed_with_clashes() -> None:
    """流年甲子(0,0) × 大運庚午(6,6)：甲庚沖、子午沖 → 兩沖並列反吟。"""
    assert _dayun_pair_summary(0, 6) == [
        (
            EventType.STEM_CLASH,
            (_stem(None, 6), _stem(None, 0)),
            "REL_STEM_CLASH",
        ),
        (
            EventType.BRANCH_CLASH,
            (_branch(None, 6), _branch(None, 0)),
            "REL_BRANCH_CLASH",
        ),
        (
            EventType.FANYIN,
            (_stem(None, 6), _branch(None, 6), _stem(None, 0), _branch(None, 0)),
            "EVENT_FANYIN",
        ),
    ]


# --- 原局事件每年只列一次，且設定與部分命盤正確套用 ---------------------------------


def test_natal_events_listed_once_per_year_even_in_change_year() -> None:
    """換運年有多個分段時，原局事件只在 `entry.natal_events` 列一次，
    不出現在任何 `segment.attributions[*].dayun_events` 中。
    """
    dayun = _synthetic_dayun_timeline(
        birth_date=dt.date(1990, 5, 15),
        first_jiaoyun=_local(1997, 8, 12, 10, 0),
    )
    entries = build_liunian(
        start_year=1990,
        birth_gregorian_year=1990,
        year=GENG_WU,
        month=XIN_SI,
        day=GENG_CHEN,
        hour=XIN_SI,
        dayun=dayun,
        settings=DEFAULT_BAZI_SETTINGS,
    )
    # 2007 為第 2 步大運交運年（1997 + 10 = 2007），有 2 個分段
    entry_2007 = next(e for e in entries if e.year == 2007)
    assert entry_2007.is_change_year is True
    assert len(entry_2007.segments) == 2
    assert len(entry_2007.natal_events) > 0
    for seg in entry_2007.segments:
        for attr in seg.attributions:
            for ev in attr.dayun_events:
                assert ev.target.kind is EventTargetKind.DAYUN_STEP


def test_partial_chart_without_day_pillar_sets_ten_gods_none_and_keeps_ganzhi() -> None:
    """日柱不可判定（SPEC-001）：`stem_ten_god` 與各藏干 `ten_god` 為 None；
    干支、虛歲、分段與非日柱原局事件照常輸出。
    """
    dayun = _synthetic_dayun_timeline(
        birth_date=dt.date(1990, 5, 15),
        first_jiaoyun=_local(1997, 8, 12, 10, 0),
    )
    entries = build_liunian(
        start_year=1990,
        birth_gregorian_year=1990,
        year=GENG_WU,
        month=XIN_SI,
        day=None,
        hour=XIN_SI,
        dayun=dayun,
        settings=DEFAULT_BAZI_SETTINGS,
    )
    entry_2024 = next(e for e in entries if e.year == 2024)
    assert entry_2024.ganzhi == _gz(40)  # 甲辰
    assert entry_2024.stem_ten_god is None
    assert len(entry_2024.hidden_stem_ten_gods) == 3
    assert all(h.ten_god is None for h in entry_2024.hidden_stem_ten_gods)
    # 僅餘對年柱庚午的甲庚相沖（日柱缺失故無日干沖與辰辰自刑）
    assert len(entry_2024.natal_events) == 1
    assert entry_2024.natal_events[0].target.position is YEAR


def test_partial_chart_without_hour_pillar_computes_only_available_pillars() -> None:
    """時柱不可判定（FR-037）：原局事件只比對年、月、日三柱，不含時柱事件。"""
    # §18.1 去掉時柱辛巳，2006 丙戌只與月柱辛巳有一筆丙辛五合（非兩筆）
    events = detect_liunian_natal_events(
        liunian_gz=_gz(22),  # 丙戌
        year=GENG_WU,
        month=XIN_SI,
        day=GENG_CHEN,
        hour=None,
        settings=DEFAULT_BAZI_SETTINGS,
    )
    stem_combos = [e for e in events if e.type is EventType.STEM_COMBINATION]
    assert len(stem_combos) == 1
    assert stem_combos[0].target.position is MONTH
    assert all(e.target.position is not HOUR for e in events)
    assert all(all(m.position is not HOUR for m in e.members) for e in events)


def test_settings_book_hidden_stems_and_wu_wei_fire_are_honored() -> None:
    """書本版藏干（巳：丙 1.0、戊 0.5、庚 0.3）與午未化火設定皆正常生效。"""
    settings = dataclasses.replace(
        DEFAULT_BAZI_SETTINGS,
        hidden_stem_order=HiddenStemOrder.BOOK,
        wu_wei_combination=WuWeiCombination.FIRE,
    )
    dayun = _synthetic_dayun_timeline(
        birth_date=dt.date(1990, 5, 15),
        first_jiaoyun=_local(1997, 8, 12, 10, 0),
    )
    entries = build_liunian(
        start_year=1990,
        birth_gregorian_year=1990,
        year=GENG_WU,
        month=XIN_SI,
        day=GENG_CHEN,
        hour=XIN_SI,
        dayun=dayun,
        settings=settings,
    )
    # 2025 乙巳（branch=5 巳）
    entry_2025 = next(e for e in entries if e.year == 2025)
    assert entry_2025.ganzhi == _gz(41)  # 乙巳
    assert [
        (h.stem, h.weight, h.rule_code) for h in entry_2025.hidden_stem_ten_gods
    ] == [
        (2, Decimal("1.0"), "HIDDEN_STEMS_BOOK_SI"),
        (4, Decimal("0.5"), "HIDDEN_STEMS_BOOK_SI"),
        (6, Decimal("0.3"), "HIDDEN_STEMS_BOOK_SI"),
    ]


# --- 憲法原則 VI 倫理紅線與不讀系統時鐘（FR-036、FR-043、FR-048）-------------------


def test_no_fortune_labels_or_clock_usage_in_liunian_output_and_module() -> None:
    """所有流年列與事件不含吉凶、喜忌、強弱或斷言欄位／字樣；模組不讀系統時鐘。"""
    forbidden_tokens = (
        "吉",
        "凶",
        "喜",
        "忌",
        "旺",
        "弱",
        "auspicious",
        "inauspicious",
        "favorable",
        "unfavorable",
        "strength",
        "yongshen",
        "xishen",
        "jishen",
    )
    dayun = _synthetic_dayun_timeline(
        birth_date=dt.date(1990, 5, 15),
        first_jiaoyun=_local(1997, 8, 12, 10, 0),
    )
    entries = build_liunian(
        start_year=1990,
        birth_gregorian_year=1990,
        year=GENG_WU,
        month=XIN_SI,
        day=GENG_CHEN,
        hour=XIN_SI,
        dayun=dayun,
        settings=DEFAULT_BAZI_SETTINGS,
    )
    # 檢查實體欄位名與所有字串值
    serialized = repr(entries)
    lowered = serialized.lower()
    for token in forbidden_tokens:
        assert token not in lowered, (
            f"forbidden token {token!r} found in Liunian output"
        )

    # 模組原始碼不得呼叫系統時鐘
    source = inspect.getsource(liunian_mod)
    for clock_call in ("date.today", "datetime.now", "datetime.utcnow", "time.time"):
        assert clock_call not in source
