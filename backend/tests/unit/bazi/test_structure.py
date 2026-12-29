"""T060、T311，FR-013～015、FR-044。素材 ba-zi-kai-fa-zi-liao-gui-ge-shu.md v2.10.1。

四柱和手算依 §4.1、§5.1、§7.1–7.2、§12.2、§18.1 及 spec US2 #3、#4。
驚蟄案例 A 取 tasks.md 末尾與 research R-22 的獨立手算值。
藏而不透依 §7.2 與 research R-42：十神沒有出現就不算，即使同五行的藏干使它有根。
"""

import datetime as dt
from decimal import Decimal

import pytest

from hbof.bazi.domain.codes import (
    LabelCode,
    PillarPosition,
    QiPosition,
    RootStrength,
    TenGod,
)
from hbof.bazi.domain.models import BaziEvidence, ElementScore, Pillars, RootItem
from hbof.bazi.domain.pillars import build_pillars
from hbof.bazi.domain.settings import DEFAULT_BAZI_SETTINGS
from hbof.bazi.domain.structure import (
    build_day_master_roots,
    build_five_element_distribution,
    build_ten_god_counts,
)
from hbof.calendar import (
    BirthMomentInput,
    CalendarService,
    GanZhi,
    GregorianDateParts,
    MinuteTime,
)
from tests.reference._fixtures import solar_terms

YEAR = PillarPosition.YEAR
MONTH = PillarPosition.MONTH
DAY = PillarPosition.DAY
HOUR = PillarPosition.HOUR
ALL = (YEAR, MONTH, DAY, HOUR)


@pytest.fixture
def example() -> Pillars:
    # §18.1 庚午 辛巳 庚辰 辛巳
    return build_pillars(
        year=GanZhi(6, 6, 6),
        month=GanZhi(7, 5, 17),
        day=GanZhi(6, 4, 16),
        hour=GanZhi(7, 5, 17),
        settings=DEFAULT_BAZI_SETTINGS,
    )


def test_day_master_roots_example(example: Pillars) -> None:
    # §18.2 午、辰無金，兩個巳各藏庚，分柱列出。
    result = build_day_master_roots(example)
    assert result is not None
    assert result.basis_positions == ALL
    assert result.roots == (
        RootItem(MONTH, 6, QiPosition.ZHONGQI, Decimal("0.5"), RootStrength.WEAK),
        RootItem(HOUR, 6, QiPosition.ZHONGQI, Decimal("0.5"), RootStrength.WEAK),
    )
    assert result.evidence == BaziEvidence(
        "DAY_MASTER_ROOTS_BY_ELEMENT",
        ALL,
        (6, 7, 6, 7),
        (6, 5, 4, 5),
        {"day_master": 6},
    )


def test_day_master_roots_all_qi_positions() -> None:
    # 合成盤 癸酉 丁巳 庚申 丁丑。庚日同五行含辛，巳月不放大通根 w。
    pillars = build_pillars(
        year=GanZhi(9, 9, 9),
        month=GanZhi(3, 5, 53),
        day=GanZhi(6, 8, 56),
        hour=GanZhi(3, 1, 13),
        settings=DEFAULT_BAZI_SETTINGS,
    )
    result = build_day_master_roots(pillars)
    assert result is not None
    assert result.roots == (
        RootItem(YEAR, 7, QiPosition.ZHUANQI, Decimal("1.2"), RootStrength.STRONG),
        RootItem(MONTH, 6, QiPosition.ZHONGQI, Decimal("0.5"), RootStrength.WEAK),
        RootItem(DAY, 6, QiPosition.BENQI, Decimal("1.0"), RootStrength.STRONG),
        RootItem(HOUR, 7, QiPosition.YUQI, Decimal("0.3"), RootStrength.WEAK),
    )


def test_ten_god_counts_example(example: Pillars) -> None:
    # US2 #3。按 §1.1 順序，註解逐項列出天干與藏干，日干庚不計。
    result = build_ten_god_counts(example)
    assert result is not None
    assert result.basis_positions == ALL
    assert [(i.ten_god, i.weighted, i.count) for i in result.items] == [
        (TenGod.BIJIAN, Decimal("2.0"), 3),  # 年庚 1 + 月巳庚 0.5 + 時巳庚 0.5
        (TenGod.JIECAI, Decimal("2.0"), 2),  # 月辛 1 + 時辛 1
        (TenGod.SHISHEN, Decimal("0.0"), 0),  # 無壬
        (TenGod.SHANGGUAN, Decimal("0.3"), 1),  # 日辰癸 0.3
        (TenGod.PIANCAI, Decimal("0.0"), 0),  # 無甲
        (TenGod.ZHENGCAI, Decimal("0.5"), 1),  # 日辰乙 0.5
        (TenGod.QISHA, Decimal("2.0"), 2),  # 月巳丙 1 + 時巳丙 1
        (TenGod.ZHENGGUAN, Decimal("1.0"), 1),  # 年午丁 1
        (TenGod.PIANYIN, Decimal("1.6"), 3),  # 月巳戊 0.3 + 日辰戊 1 + 時巳戊 0.3
        (TenGod.ZHENGYIN, Decimal("0.5"), 1),  # 年午己 0.5
    ]
    assert all(isinstance(i.weighted, Decimal) for i in result.items)
    assert result.evidence == BaziEvidence(
        "TEN_GOD_COUNT_W_V1", ALL, (6, 7, 6, 7), (6, 5, 4, 5), {"day_master": 6}
    )


def test_rooted_by_element_but_counted_by_ten_god(example: Pillars) -> None:
    # §7.2 劫財只透兩辛。兩個巳藏庚同屬金，提供根但不加到劫財次數。
    result = build_ten_god_counts(example)
    assert result is not None
    items = {item.ten_god: item for item in result.items}
    jiecai = items[TenGod.JIECAI]
    assert jiecai.is_transparent and jiecai.transparent_positions == (MONTH, HOUR)
    assert jiecai.roots == (
        RootItem(MONTH, 6, QiPosition.ZHONGQI, Decimal("0.5"), RootStrength.WEAK),
        RootItem(HOUR, 6, QiPosition.ZHONGQI, Decimal("0.5"), RootStrength.WEAK),
    )
    assert not jiecai.is_floating and not jiecai.is_hidden_only
    assert items[TenGod.BIJIAN].transparent_positions == (YEAR,)
    # 正財只有辰中乙。
    zhengcai = items[TenGod.ZHENGCAI]
    assert not zhengcai.is_transparent and zhengcai.transparent_positions == ()
    assert zhengcai.is_hidden_only and not zhengcai.is_floating
    assert zhengcai.roots == (
        RootItem(DAY, 1, QiPosition.ZHONGQI, Decimal("0.5"), RootStrength.WEAK),
    )


def test_five_elements_example(example: Pillars) -> None:
    # US2 #4。木 辰乙 5。火 午丁 10 + 月巳丙 15 + 時巳丙 10。
    # 土 午己 5 + 月巳戊 4.5 + 辰戊 10 + 時巳戊 3。
    # 金 庚辛庚辛各 10 + 月巳庚 7.5 + 時巳庚 5。水 辰癸 3。
    # 總分 118，分母 2360。百分比依未約分分子 × 100 / 2360 捨入。
    result = build_five_element_distribution(example)
    assert result.label_code is LabelCode.QUANTITATIVE_AID
    assert result.basis_positions == ALL
    assert result.total == Decimal("118")
    assert result.month_multiplier == Decimal("1.5")
    assert result.elements == (
        ElementScore(0, Decimal("5"), Decimal("4.2"), 100, 2360),
        ElementScore(1, Decimal("35"), Decimal("29.7"), 700, 2360),
        ElementScore(2, Decimal("22.5"), Decimal("19.1"), 450, 2360),
        ElementScore(3, Decimal("52.5"), Decimal("44.5"), 1050, 2360),
        ElementScore(4, Decimal("3"), Decimal("2.5"), 60, 2360),
    )
    for item in result.elements:
        assert isinstance(item.score, Decimal)
        assert isinstance(item.percent, Decimal)
        assert item.percent.as_tuple().exponent == -1
        assert isinstance(item.numerator, int) and isinstance(item.denominator, int)
    assert result.evidence == BaziEvidence(
        "FIVE_ELEMENT_DISTRIBUTION_V1",
        ALL,
        (6, 7, 6, 7),
        (6, 5, 4, 5),
        {"month_multiplier": Decimal("1.5")},
    )


@pytest.fixture
def three_wu() -> Pillars:
    # 合成盤 甲午 丙寅 甲午 庚午
    return build_pillars(
        year=GanZhi(0, 6, 30),
        month=GanZhi(2, 2, 2),
        day=GanZhi(0, 6, 30),
        hour=GanZhi(6, 6, 6),
        settings=DEFAULT_BAZI_SETTINGS,
    )


def test_half_up_tie_and_zero(three_wu: Pillars) -> None:
    # 40 + 午 15 × 3 + 寅 18 × 1.5 = 112。木 10 + 10 + 15 = 35。
    # 700 / 2240 = 31.25%，正好在中點，half-up 得 31.3%。全盤無水。
    result = build_five_element_distribution(three_wu)
    assert result.total == Decimal("112")
    assert result.elements[0] == ElementScore(
        0, Decimal("35"), Decimal("31.3"), 700, 2240
    )
    assert result.elements[4] == ElementScore(4, Decimal("0"), Decimal("0.0"), 0, 2240)


def test_transparent_without_root_and_absent(three_wu: Pillars) -> None:
    # 甲日，時庚七殺透，午、寅不藏金。正官辛未透也無根。
    result = build_ten_god_counts(three_wu)
    assert result is not None
    items = {item.ten_god: item for item in result.items}
    qisha = items[TenGod.QISHA]
    assert qisha.is_transparent and qisha.transparent_positions == (HOUR,)
    assert qisha.roots == () and qisha.is_floating and not qisha.is_hidden_only
    zhengguan = items[TenGod.ZHENGGUAN]
    assert not zhengguan.is_transparent and zhengguan.roots == ()
    assert not zhengguan.is_floating and not zhengguan.is_hidden_only


def test_absent_ten_gods_with_roots_are_not_hidden_only(example: Pillars) -> None:
    # US2 #3。透出的只有庚（比肩）、辛（劫財）。壬（食神）、甲（偏財）不在盤中，
    # 只因日辰藏同五行的癸、乙而有根。
    result = build_ten_god_counts(example)
    assert result is not None
    assert [item.ten_god for item in result.items if item.is_hidden_only] == [
        TenGod.SHANGGUAN,
        TenGod.ZHENGCAI,
        TenGod.QISHA,
        TenGod.ZHENGGUAN,
        TenGod.PIANYIN,
        TenGod.ZHENGYIN,
    ]
    items = {item.ten_god: item for item in result.items}
    shishen, piancai = items[TenGod.SHISHEN], items[TenGod.PIANCAI]
    assert shishen.roots == (
        RootItem(DAY, 9, QiPosition.YUQI, Decimal("0.3"), RootStrength.WEAK),
    )
    assert piancai.roots == (
        RootItem(DAY, 1, QiPosition.ZHONGQI, Decimal("0.5"), RootStrength.WEAK),
    )
    for absent in (shishen, piancai):
        assert absent.count == 0
        assert not absent.is_floating and not absent.is_hidden_only


@pytest.mark.parametrize(
    ("pillars", "hidden_only"),
    [
        # 癸酉 丁巳 庚申 丁丑。透癸（傷官）、丁（正官）；全盤無木，財星無根。
        pytest.param(
            (GanZhi(9, 9, 9), GanZhi(3, 5, 53), GanZhi(6, 8, 56), GanZhi(3, 1, 13)),
            {
                TenGod.BIJIAN,  # 巳庚、申庚
                TenGod.JIECAI,  # 酉辛、丑辛
                TenGod.SHISHEN,  # 申壬
                TenGod.QISHA,  # 巳丙
                TenGod.PIANYIN,  # 巳戊、申戊
                TenGod.ZHENGYIN,  # 丑己
            },
            id="geng-day",
        ),
        # 甲午 丙寅 甲午 庚午。透甲（比肩）、丙（食神）、庚（七殺）。
        # 乙（劫財）沒有出現，寅甲使它有根。
        pytest.param(
            (GanZhi(0, 6, 30), GanZhi(2, 2, 2), GanZhi(0, 6, 30), GanZhi(6, 6, 6)),
            {
                TenGod.SHANGGUAN,  # 三午丁
                TenGod.PIANCAI,  # 寅戊
                TenGod.ZHENGCAI,  # 三午己
            },
            id="jia-day",
        ),
        # 甲辰 丁卯 戊辰 丁巳。透甲（七殺）、丁（正印）。己（劫財）、辛（傷官）、
        # 壬（偏財）沒有出現，辰巳戊、巳庚、辰癸使它們有根。
        pytest.param(
            (GanZhi(0, 4, 40), GanZhi(3, 3, 3), GanZhi(4, 4, 4), GanZhi(3, 5, 53)),
            {
                TenGod.BIJIAN,  # 兩辰戊、巳戊
                TenGod.SHISHEN,  # 巳庚
                TenGod.ZHENGCAI,  # 兩辰癸
                TenGod.ZHENGGUAN,  # 兩辰乙、卯乙
                TenGod.PIANYIN,  # 巳丙
            },
            id="wu-day",
        ),
    ],
)
def test_hidden_only_means_present_but_not_transparent(
    pillars: tuple[GanZhi, GanZhi, GanZhi, GanZhi], hidden_only: set[TenGod]
) -> None:
    year, month, day, hour = pillars
    result = build_ten_god_counts(
        build_pillars(
            year=year,
            month=month,
            day=day,
            hour=hour,
            settings=DEFAULT_BAZI_SETTINGS,
        )
    )
    assert result is not None
    assert {i.ten_god for i in result.items if i.is_hidden_only} == hidden_only
    for item in result.items:
        assert item.is_hidden_only is (item.count > 0 and not item.is_transparent)
        assert not (item.is_floating and item.is_hidden_only)


def test_without_hour_uses_only_known_pillars() -> None:
    # §18.1 去時柱。金根剩月巳庚，比肩年庚 1 + 月巳庚 0.5，總分 118 − 28。
    pillars = build_pillars(
        year=GanZhi(6, 6, 6),
        month=GanZhi(7, 5, 17),
        day=GanZhi(6, 4, 16),
        hour=None,
        settings=DEFAULT_BAZI_SETTINGS,
    )
    roots = build_day_master_roots(pillars)
    counts = build_ten_god_counts(pillars)
    distribution = build_five_element_distribution(pillars)
    assert roots is not None and counts is not None
    for result in (roots, counts, distribution):
        assert result.basis_positions == (YEAR, MONTH, DAY)
        assert result.evidence.positions == (YEAR, MONTH, DAY)
        assert result.evidence.stems == (6, 7, 6)
        assert result.evidence.branches == (6, 5, 4)
    assert roots.roots == (
        RootItem(MONTH, 6, QiPosition.ZHONGQI, Decimal("0.5"), RootStrength.WEAK),
    )
    assert counts.items[0].weighted == Decimal("1.5")
    assert counts.items[0].count == 2
    assert distribution.total == Decimal("90")


def test_missing_day_keeps_independent_distribution() -> None:
    # 合成盤只取 §18.1 年月，20 + 午 15 + 巳 27 = 62。
    pillars = build_pillars(
        year=GanZhi(6, 6, 6),
        month=GanZhi(7, 5, 17),
        day=None,
        hour=None,
        settings=DEFAULT_BAZI_SETTINGS,
    )
    assert build_day_master_roots(pillars) is None
    assert build_ten_god_counts(pillars) is None
    result = build_five_element_distribution(pillars)
    assert result.basis_positions == (YEAR, MONTH)
    assert result.total == Decimal("62")


@pytest.mark.parametrize(
    ("offset", "minute", "expected"),
    [
        (-1, 22, ("2.6", "2.5", "2.0", "1.0", "1.0")),
        (1, 24, ("2.3", "1.0", "1.0", "2.2", "2.0")),
    ],
)
def test_jingzhe_case_a(
    calendar_service: CalendarService,
    offset: int,
    minute: int,
    expected: tuple[str, ...],
) -> None:
    # 寿星 solar_terms.csv:1652，交接分鐘 02:23 UTC，即台北 10:23。
    row = next(r for r in solar_terms() if r.key == (2024, "jingzhe"))
    assert row.rounded_minute_utc is not None and row.rounding_ambiguous is False
    local = row.rounded_minute_utc.astimezone(dt.timezone(dt.timedelta(hours=8)))
    t = local + dt.timedelta(minutes=offset)
    assert (t.year, t.month, t.day, t.hour, t.minute) == (2024, 3, 5, 10, minute)
    calendar = calendar_service.resolve_birth_moment(
        BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(t.year, t.month, t.day),
            time=MinuteTime(hour=t.hour, minute=t.minute),
            timezone="Asia/Taipei",
        )
    )
    pillars = build_pillars(
        year=calendar.year_pillar,
        month=calendar.month_pillar,
        day=calendar.day_pillar,
        hour=calendar.hour_pillar,
        settings=DEFAULT_BAZI_SETTINGS,
    )
    # 甲辰 丙寅→丁卯 戊辰 丁巳。日干戊不計，月藏干不加倍。
    # 比肩 年辰戊 1 + 日辰戊 1 + 時巳戊 0.3 + 月寅戊 0.3→0，2.6→2.3。
    # 偏印 時巳丙 1 + 月丙 1→0 + 月寅丙 0.5→0，2.5→1.0。
    # 七殺 年甲 1 + 月寅甲 1→0，2.0→1.0。
    # 正官 年辰乙 0.5 + 日辰乙 0.5 + 月卯乙 0→1.2，1.0→2.2。
    # 正印 時丁 1 + 月丁 0→1，1.0→2.0。
    result = build_ten_god_counts(pillars)
    assert result is not None
    weights = {item.ten_god: item.weighted for item in result.items}
    assert weights[TenGod.BIJIAN] == Decimal(expected[0])
    assert weights[TenGod.PIANYIN] == Decimal(expected[1])
    assert weights[TenGod.QISHA] == Decimal(expected[2])
    assert weights[TenGod.ZHENGGUAN] == Decimal(expected[3])
    assert weights[TenGod.ZHENGYIN] == Decimal(expected[4])
