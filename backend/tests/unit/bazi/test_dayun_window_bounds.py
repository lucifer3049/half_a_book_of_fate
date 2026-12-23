"""T137：等級 B、C、D 的大運與流年逐分鐘取界（T142 的紅燈測試）。

追溯：FR-031、FR-034、FR-038、FR-039；SC-007、SC-014；US5 #1、#3、#6、#9；OD-05；
R-07 第 5、6 點；R-09；data-model §0.2、§1.15、§2.21～§2.23、§3.3；SPEC-001。

輸入與被測路徑：

- 窗口分鐘一律取自真實 `CalendarService.moment_instants`（001 公開介面），節歸屬取自
  真實 `CalendarService.jie_interval_at`；被測對象為 `hbof.bazi.domain.dayun` 與
  `hbof.bazi.domain.liunian`。四柱以字面量傳入（與 001 對同一輸入的結果相同）。
- 輸入全為合成或素材範例（阿哲 1996-06-18，素材 §8.1／spec US5 #1），不含真實個資。

預期值來源（tasks「格式與慣例」；不得以被測程式推算）：

- 節的對外時刻抄自 `tests/reference/fixtures/solar_terms.csv` 的 `rounded_minute_utc`
  （本檔用到的三列 `rounding_ambiguous` 皆為 false）：
  - 2024 立春 `2024-02-04T08:27:00Z`（臺北 16:27）；
  - 1996 小暑 `1996-07-06T20:00:00Z`（臺北 7 月 7 日 04:00；solar_terms.csv:1282）；
  - 1979 白露 `1979-09-08T06:00:00Z`。
- 窗口分鐘以字面量偏移手列（tzdata 2026f）：臺北 1996、2024 年 +08:00；1979-09-30 當日
  為夏令時間 +09:00，10 月 1 日 00:00 回撥為 9 月 30 日 23:00 +08:00，因此 23:00～23:59
  的鐘面讀數各出現兩次，共 24×60＋60＝1,500 個實際分鐘。
- 折算、交運加法與簡法依 T076（`tests/reference/test_bazi_dayun_reference.py`）的
  `ref_convert`、`ref_jiaoyun` 同一規則，以只用標準函式庫的獨立腳本逐分鐘計算後逐欄取
  最小、最大值，再寫成下列字面量；各案例的極值分鐘另以手算明細記於註解。
- 第 k 步交運＝第 1 步交運直接加 10(k−1) 年（FR-030）。本檔各案例的交運月日皆非 2 月
  29 日，加年不夾日，所以各界的年份逐 10 年遞增、月日時不變；實歲同步加 10 年。
"""

from __future__ import annotations

import dataclasses
from datetime import UTC, date, datetime
from typing import Final
from unittest.mock import Mock

from hbof.bazi.domain.codes import (
    AttributionKind,
    BoundaryKind,
    DayunDirection,
    EventTargetKind,
    EventType,
    Gender,
    QiyunConversion,
    QiyunDisplay,
    SegmentCondition,
    SegmentStatus,
    TenGod,
    UndeterminedReason,
)
from hbof.bazi.domain.dayun import DayunUndetermined, build_dayun
from hbof.bazi.domain.liunian import (
    build_liunian,
    lichun_start_year,
    liunian_undetermined_fields,
)
from hbof.bazi.domain.models import (
    YMD,
    YMDH,
    BaziRuleSettings,
    DayunTimeline,
    IntegerSpan,
    IntRange,
    LiunianEntry,
    LocalDateTimeRange,
    RealAgeSpan,
    UndeterminedField,
    YMDHRange,
    YMDRange,
)
from hbof.bazi.domain.pillars import build_pillars
from hbof.bazi.domain.settings import default_bazi_settings
from hbof.calendar import (
    BirthMomentInput,
    CalendarService,
    GanZhi,
    GregorianDateParts,
    JieInterval,
    LimitationCode,
    MomentInstant,
    ShichenTime,
    SolarTerm,
    SolarTermCode,
    UnknownTime,
    YearBoundary,
)

# --- 字面量：干支（甲子序號 = (6·干 − 5·支) mod 60） ---------------------------------
GUI_MAO: Final = GanZhi(9, 3, 39)  # 癸卯（2024 立春前的年柱）
YI_CHOU: Final = GanZhi(1, 1, 1)  # 乙丑
WU_XU: Final = GanZhi(4, 10, 34)  # 戊戌（2024-02-04 日柱）
JI_WEI: Final = GanZhi(5, 7, 55)  # 己未（戊日未時；1979 年柱）
BING_ZI: Final = GanZhi(2, 0, 12)  # 丙子（1996 年柱）
JIA_WU: Final = GanZhi(0, 6, 30)  # 甲午（1996 芒種～小暑月柱）
YI_YOU: Final = GanZhi(1, 9, 21)  # 乙酉（1996-06-17 日柱）
BING_XU: Final = GanZhi(2, 10, 22)  # 丙戌（1996-06-18 日柱，素材阿哲）
GUI_YOU: Final = GanZhi(9, 9, 9)  # 癸酉（1979 白露～寒露月柱）
GENG_ZI: Final = GanZhi(6, 0, 36)  # 庚子（1979-09-30 日柱）

# 甲午順行十步：乙未 31 … 甲辰 40（甲子序號逐一加一）。
AZHE_STEPS: Final = (
    GanZhi(1, 7, 31),  # 乙未
    GanZhi(2, 8, 32),  # 丙申
    GanZhi(3, 9, 33),  # 丁酉
    GanZhi(4, 10, 34),  # 戊戌
    GanZhi(5, 11, 35),  # 己亥
    GanZhi(6, 0, 36),  # 庚子
    GanZhi(7, 1, 37),  # 辛丑
    GanZhi(8, 2, 38),  # 壬寅
    GanZhi(9, 3, 39),  # 癸卯
    GanZhi(0, 4, 40),  # 甲辰
)
# 癸酉逆行十步：壬申 8 … 癸亥 59（甲子序號逐一減一）。
GUI_YOU_BACKWARD: Final = (
    GanZhi(8, 8, 8),  # 壬申
    GanZhi(7, 7, 7),  # 辛未
    GanZhi(6, 6, 6),  # 庚午
    GanZhi(5, 5, 5),  # 己巳
    GanZhi(4, 4, 4),  # 戊辰
    GanZhi(3, 3, 3),  # 丁卯
    GanZhi(2, 2, 2),  # 丙寅
    GanZhi(1, 1, 1),  # 乙丑
    GanZhi(0, 0, 0),  # 甲子
    GanZhi(9, 11, 59),  # 癸亥
)

LICHUN_2024: Final = datetime(2024, 2, 4, 8, 27, tzinfo=UTC)
XIAOSHU_1996: Final = datetime(1996, 7, 6, 20, 0, tzinfo=UTC)
BAILU_1979: Final = datetime(1979, 9, 8, 6, 0, tzinfo=UTC)


# --- 輔助 ---------------------------------------------------------------------------


def _dt(text: str) -> datetime:
    return datetime.fromisoformat(text)


def _when(lo: str, hi: str) -> LocalDateTimeRange:
    return LocalDateTimeRange(_dt(lo), _dt(hi), lo == hi)


def _ints(lo: int, hi: int) -> IntRange:
    return IntRange(lo, hi, lo == hi)


def _ages(lo: YMD, hi: YMD) -> YMDRange:
    return YMDRange(lo, hi, lo == hi)


def _moment(day: date, time: ShichenTime | UnknownTime) -> BirthMomentInput:
    return BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(day.year, day.month, day.day),
        time=time,
        timezone="Asia/Taipei",
    )


def _settings(
    conversion: QiyunConversion = QiyunConversion.MINUTE,
    display: QiyunDisplay = QiyunDisplay.EXACT_WITH_VIRTUAL_AGE,
) -> BaziRuleSettings:
    return dataclasses.replace(
        default_bazi_settings(), qiyun_conversion=conversion, qiyun_display=display
    )


def _timeline(
    calendar: CalendarService,
    *,
    moment: BirthMomentInput,
    year: GanZhi | None,
    month: GanZhi | None,
    day: GanZhi | None,
    gender: Gender,
    settings: BaziRuleSettings,
) -> DayunTimeline:
    timeline = build_dayun(
        pillars=build_pillars(
            year=year, month=month, day=day, hour=None, settings=settings
        ),
        gender=gender,
        year_boundary=YearBoundary.LICHUN,
        settings=settings,
        moment=moment,
        moment_instants=calendar.moment_instants,
        jie_interval_at=calendar.jie_interval_at,
        events_for_step=lambda _: (),
    )
    assert isinstance(timeline, DayunTimeline)
    return timeline


@dataclasses.dataclass(frozen=True, slots=True)
class Bound:
    """第 0 界（第 1 步交運）的上下界；第 k 界由它直接加 10k 年。"""

    jiaoyun: tuple[str, str]
    age: tuple[YMD, YMD]
    birth_year: int

    def at(self, k: int) -> tuple[LocalDateTimeRange, YMDRange, IntRange, IntRange]:
        lo, hi = (_dt(text) for text in self.jiaoyun)
        lo, hi = lo.replace(year=lo.year + 10 * k), hi.replace(year=hi.year + 10 * k)
        a_lo, a_hi = (YMD(a.years + 10 * k, a.months, a.days) for a in self.age)
        return (
            LocalDateTimeRange(lo, hi, lo == hi),
            _ages(a_lo, a_hi),
            _ints(lo.year, hi.year),
            _ints(lo.year - self.birth_year + 1, hi.year - self.birth_year + 1),
        )


def _assert_rows(timeline: DayunTimeline, bound: Bound, start_date: date) -> None:
    """童限、十步與第 10 步終界逐欄比對（R-07 第 6 點的表格）。"""
    first, first_age, first_year, first_virtual = bound.at(0)
    childhood = timeline.childhood
    assert childhood.start_date == start_date
    assert childhood.end == first
    assert childhood.real_age == RealAgeSpan(
        _ages(YMD(0, 0, 0), YMD(0, 0, 0)), first_age
    )
    assert childhood.virtual_age_range == IntegerSpan(_ints(1, 1), first_virtual)
    birth_year = _ints(bound.birth_year, bound.birth_year)
    assert childhood.year_range == IntegerSpan(birth_year, first_year)
    assert timeline.qiyun.first_jiaoyun == first
    assert timeline.qiyun.age_label == first_age
    assert len(timeline.steps) == 10
    for k, step in enumerate(timeline.steps, start=1):
        start_when, start_age, start_year, start_virtual = bound.at(k - 1)
        _, end_age, end_year, end_virtual = bound.at(k)
        assert step.step == k
        assert step.jiaoyun == start_when
        assert step.real_age == RealAgeSpan(start_age, end_age)
        assert step.year_range == IntegerSpan(start_year, end_year)
        assert step.virtual_age_range == IntegerSpan(start_virtual, end_virtual)
    assert timeline.end_boundary == bound.at(10)[0]


# --- US5 #6：時辰法的非單調性 ---------------------------------------------------------


def test_us5_6_shichen_bounds_are_taken_over_every_minute(
    calendar_service: CalendarService,
) -> None:
    """臺北 2024-02-04 未時、女、時辰法（spec US5 #6）。

    癸卯年（立春前）陰干、女 → 順行至 2024 立春 16:27（08:27Z）。未時窗口 13:00～14:59
    共 120 分鐘（001 等級 B，窗口內沒有節交接）。
    - 13:00：S = 3 h 27 m = 12,420 s → 12,420 // 7,200 = 1 個時辰 → 10 天 →
      2 月 14 日 13:00（窗口首）。
    - 14:27：S = 7,200 s → 1 個時辰 → 10 天 → 2 月 14 日 14:27 → 捨分 14:00（上界）。
    - 14:28：S = 7,140 s → 0 → 2 月 4 日 14:28 → 14:00（下界）。
    - 14:59：S = 88 m = 5,280 s → 0 → 2 月 4 日 14:00（窗口尾）。
    只看首尾得 {2 月 4 日 14:00, 2 月 14 日 13:00}，漏掉上界 2 月 14 日 14:00。
    秒差界：5,280～12,420；時辰法對外分鐘 S // 60：88～207。
    """
    moment = _moment(date(2024, 2, 4), ShichenTime(branch=7))
    instants = calendar_service.moment_instants(moment)
    assert len(instants) == 120  # 13:00～14:59，+08:00，無重複
    timeline = _timeline(
        calendar_service,
        moment=moment,
        year=GUI_MAO,
        month=YI_CHOU,
        day=WU_XU,
        gender=Gender.FEMALE,
        settings=_settings(QiyunConversion.SHICHEN),
    )
    assert timeline.direction is DayunDirection.FORWARD
    qiyun = timeline.qiyun
    assert qiyun.jie_code is SolarTermCode.LICHUN
    assert qiyun.jie_instant_utc == LICHUN_2024
    assert qiyun.conversion is QiyunConversion.SHICHEN
    assert qiyun.seconds_diff == _ints(5_280, 12_420)
    assert qiyun.minutes_diff == _ints(88, 207)
    assert qiyun.interval == YMDHRange(YMDH(0, 0, 0, 0), YMDH(0, 0, 10, 0), False)
    assert qiyun.first_jiaoyun == _when("2024-02-04T14:00", "2024-02-14T14:00")
    # 虛歲＝交運西元年 − 出生西元年 + 1 = 2024 − 2024 + 1。
    assert (qiyun.virtual_age.earliest, qiyun.virtual_age.latest) == (1, 1)
    assert qiyun.virtual_age.is_unique is True
    assert qiyun.shorthand_label is None
    assert qiyun.evidence.rule_code == "QIYUN_SHICHEN"
    assert qiyun.evidence.values["jie_code"] == "lichun"
    assert qiyun.evidence.values["jie_instant_utc"] == "2024-02-04T08:27:00Z"
    assert qiyun.evidence.values["conversion"] == "shichen"
    _assert_rows(
        timeline,
        Bound(
            ("2024-02-04T14:00", "2024-02-14T14:00"),
            (YMD(0, 0, 0), YMD(0, 0, 10)),
            2024,
        ),
        date(2024, 2, 4),
    )
    # 終界直接寫出：2024-02-04 14:00／2024-02-14 14:00 加 100 年。
    assert timeline.end_boundary == _when("2124-02-04T14:00", "2124-02-14T14:00")


# --- US5 #9：整歲簡法為區間 -----------------------------------------------------------


def test_us5_9_whole_year_shorthand_is_a_range(
    calendar_service: CalendarService,
) -> None:
    """臺北 1996-06-17、時辰不詳、男、開啟整歲簡法（spec US5 #9；R-07 第 6 點）。

    丙子年陽干、男 → 順行至 1996 小暑 7 月 7 日 04:00（20:00Z，solar_terms.csv:1282）。
    - 04:00：相隔整 20 天 = 1,728,000 s → 20 // 3 = 6 餘 2 → 進一年 → 6 + 1 + 1 = 8。
    - 04:01：1,727,940 s → 滿 19 天 → 6 餘 1 → 捨 → 6 + 1 = 7。
    分鐘法（預設）：
    - 00:00（S 最大）：20 天 4 小時 = 29,040 分 = 1,742,400 s →
      6 年（25,920）餘 3,120 → 8 月（2,880）餘 240 → 20 天 → (6, 8, 20, 0) →
      1996-06-17 00:00 + 6 年 → 2002-06-17 → + 8 月 → 2003-02-17 → + 20 天 →
      2003-03-09 00:00（上界）。
    - 23:59（S 最小）：19 天 4 小時 1 分 = 27,601 分 = 1,656,060 s →
      6 年 餘 1,681 → 4 月 餘 241 → 20 天 餘 1 → 2 小時 → (6, 4, 20, 2) →
      2002-06-17 23:59 → 2002-10-17 → 2002-11-06 23:59 → + 2 h → 2002-11-07 01:59 →
      捨分 01:00（下界）。
    交運跨年，虛歲與年份皆為區間：2002–1996+1 = 7、2003–1996+1 = 8。
    """
    moment = _moment(date(1996, 6, 17), UnknownTime())
    assert len(calendar_service.moment_instants(moment)) == 1_440
    timeline = _timeline(
        calendar_service,
        moment=moment,
        year=BING_ZI,
        month=JIA_WU,
        day=YI_YOU,
        gender=Gender.MALE,
        settings=_settings(display=QiyunDisplay.WITH_WHOLE_YEAR_SHORTHAND),
    )
    qiyun = timeline.qiyun
    assert qiyun.shorthand_label is not None
    assert qiyun.shorthand_label.years == IntRange(7, 8, False)
    assert qiyun.jie_code is SolarTermCode.XIAOSHU
    assert qiyun.jie_instant_utc == XIAOSHU_1996
    assert qiyun.seconds_diff == _ints(1_656_060, 1_742_400)
    assert qiyun.minutes_diff == _ints(27_601, 29_040)
    assert qiyun.interval == YMDHRange(YMDH(6, 4, 20, 2), YMDH(6, 8, 20, 0), False)
    assert (qiyun.virtual_age.earliest, qiyun.virtual_age.latest) == (7, 8)
    assert qiyun.virtual_age.is_unique is False
    _assert_rows(
        timeline,
        Bound(
            ("2002-11-07T01:00", "2003-03-09T00:00"),
            (YMD(6, 4, 20), YMD(6, 8, 20)),
            1996,
        ),
        date(1996, 6, 17),
    )
    # 第 10 步終界：+100 年，年份 2102～2103、虛歲 107～108。
    assert timeline.end_boundary == _when("2102-11-07T01:00", "2103-03-09T00:00")
    assert timeline.steps[9].year_range.end == IntRange(2102, 2103, False)
    assert timeline.steps[9].virtual_age_range.end == IntRange(107, 108, False)


def test_shorthand_stays_null_when_display_is_exact(
    calendar_service: CalendarService,
) -> None:
    timeline = _timeline(
        calendar_service,
        moment=_moment(date(1996, 6, 17), UnknownTime()),
        year=BING_ZI,
        month=JIA_WU,
        day=YI_YOU,
        gender=Gender.MALE,
        settings=_settings(),
    )
    assert timeline.qiyun.shorthand_label is None


# --- 夏令時間回撥窗口 ----------------------------------------------------------------


def test_dst_fall_back_window_counts_every_repeated_minute(
    calendar_service: CalendarService,
) -> None:
    """臺北 1979-09-30、時辰不詳、男（夏令時間結束當日；data-model §0、R-07 第 5 點）。

    己未年陰干、男 → 逆行至 1979 白露 06:00Z。窗口 1,500 分鐘：鐘面 00:00～23:59
    （+09:00，UTC 09-29 15:00～09-30 14:59）與回撥後重複的 23:00～23:59（+08:00，
    UTC 15:00～15:59）。
    - 下界 00:00（15:00Z）：S = 21 天 9 小時 = 30,780 分 = 1,846,800 s →
      7 年（30,240）餘 540 → 1 月 餘 180 → 15 天 → (7, 1, 15, 0) →
      1986-09-30 → 1986-10-30 → 1986-11-14 00:00。
    - 上界為「第二次」23:59（15:59Z）：S = 22 天 9 小時 59 分 = 32,279 分 =
      1,936,740 s → 7 年 餘 2,039 → 5 月 餘 239 → 19 天 餘 11 → 22 小時 →
      (7, 5, 19, 22)；鐘面 23:59 起算 → 1986-09-30 → 1987-02-28（夾日）→
      1987-03-19 23:59 → + 22 h → 1987-03-20 21:59 → 21:00。
      若漏掉重複分鐘（只取第一次 23:59，14:59Z），上界會是 (7, 5, 14, 22) →
      1987-03-15 21:00；若把重複分鐘的鐘面換算成標準時間，起點也會錯。
    """
    moment = _moment(date(1979, 9, 30), UnknownTime())
    instants = calendar_service.moment_instants(moment)
    assert len(instants) == 1_500
    repeated = [i for i in instants if i.clock_local == _dt("1979-09-30T23:59")]
    assert [i.instant_utc for i in repeated] == [
        datetime(1979, 9, 30, 14, 59, tzinfo=UTC),
        datetime(1979, 9, 30, 15, 59, tzinfo=UTC),
    ]
    timeline = _timeline(
        calendar_service,
        moment=moment,
        year=JI_WEI,
        month=GUI_YOU,
        day=GENG_ZI,
        gender=Gender.MALE,
        settings=_settings(),
    )
    assert timeline.direction is DayunDirection.BACKWARD
    qiyun = timeline.qiyun
    assert qiyun.jie_code is SolarTermCode.BAILU
    assert qiyun.jie_instant_utc == BAILU_1979
    assert qiyun.seconds_diff == _ints(1_846_800, 1_936_740)
    assert qiyun.minutes_diff == _ints(30_780, 32_279)
    assert qiyun.interval == YMDHRange(YMDH(7, 1, 15, 0), YMDH(7, 5, 19, 22), False)
    _assert_rows(
        timeline,
        Bound(
            ("1986-11-14T00:00", "1987-03-20T21:00"),
            (YMD(7, 1, 15), YMD(7, 5, 19)),
            1979,
        ),
        date(1979, 9, 30),
    )
    assert [step.ganzhi for step in timeline.steps] == list(GUI_YOU_BACKWARD)


# --- US5 #1：阿哲，流年歸屬未定段 ---------------------------------------------------


def _azhe(
    calendar: CalendarService, *, day: GanZhi | None = BING_XU
) -> tuple[DayunTimeline, BaziRuleSettings]:
    settings = _settings()
    timeline = _timeline(
        calendar,
        moment=_moment(date(1996, 6, 18), UnknownTime()),
        year=BING_ZI,
        month=JIA_WU,
        day=day,
        gender=Gender.MALE,
        settings=settings,
    )
    return timeline, settings


def test_us5_1_first_jiaoyun_bounds(calendar_service: CalendarService) -> None:
    """阿哲 1996-06-18 時辰不詳、男（spec US5 #1 And）。

    丙子陽干、男 → 順行至小暑 7 月 7 日 04:00。
    - 00:00：19 天 4 小時 = 27,600 分 → (6, 4, 20, 0) → 2002-06-18 → 2002-10-18 →
      2002-11-07 00:00（上界）。
    - 23:59：18 天 4 小時 1 分 = 26,161 分 → 6 年 餘 241 → 0 月 → 20 天 餘 1 →
      2 小時 → (6, 0, 20, 2) → 2002-06-18 23:59 → 2002-07-08 23:59 → 2002-07-09 01:59
      → 01:00（下界）。
    """
    timeline, _ = _azhe(calendar_service)
    assert timeline.qiyun.seconds_diff == _ints(1_569_660, 1_656_000)
    assert timeline.qiyun.minutes_diff == _ints(26_161, 27_600)
    assert [step.ganzhi for step in timeline.steps] == list(AZHE_STEPS)
    _assert_rows(
        timeline,
        Bound(
            ("2002-07-09T01:00", "2002-11-07T00:00"),
            (YMD(6, 0, 20), YMD(6, 4, 20)),
            1996,
        ),
        date(1996, 6, 18),
    )


def test_us5_1_liunian_2002_undetermined_segment(
    calendar_service: CalendarService,
) -> None:
    """2002 壬午流年：童限 →［歸屬未定］→ 第 1 步乙未。

    FR-034、FR-035；data-model §3.3。

    壬午 × 乙未：午未六合（`REL_BRANCH_SIX_COMBINATION`）；壬乙不合不沖、午未不害不破。
    童限不比對大運，所以六合只出現在「已交運」的可能歸屬與確定屬乙未的段落。
    """
    timeline, settings = _azhe(calendar_service)
    entries = build_liunian(
        start_year=1996,
        birth_gregorian_year=1996,
        year=BING_ZI,
        month=JIA_WU,
        day=BING_XU,
        hour=None,
        dayun=timeline,
        settings=settings,
    )
    # 範圍：出生立春年 1996 至第 10 步終界最晚值 2102-11-07 所在年。
    assert [e.year for e in entries] == list(range(1996, 2103))
    entry = entries[2002 - 1996]
    assert entry.year == 2002
    assert entry.ganzhi == GanZhi(8, 6, 18)  # 壬午 = (2002 − 4) mod 60 = 18
    assert entry.is_change_year is True
    first, undetermined, settled = entry.segments
    assert (first.start, first.end) == (
        _dt("2002-01-01T00:00"),
        _dt("2002-07-09T01:00"),
    )
    assert first.status is SegmentStatus.DETERMINED
    assert [(a.condition, a.attribution.kind) for a in first.attributions] == [
        (None, AttributionKind.CHILDHOOD)
    ]
    assert first.attributions[0].dayun_events == ()

    assert (undetermined.start, undetermined.end) == (
        _dt("2002-07-09T01:00"),
        _dt("2002-11-07T00:00"),
    )
    assert undetermined.status is SegmentStatus.UNDETERMINED
    assert undetermined.boundary is not None
    assert (undetermined.boundary.kind, undetermined.boundary.step) == (
        BoundaryKind.JIAOYUN,
        1,
    )
    assert (
        undetermined.undetermined_reason
        is UndeterminedReason.JIAOYUN_INSTANT_NOT_UNIQUE
    )
    not_yet, already = undetermined.attributions
    assert not_yet.condition is SegmentCondition.NOT_YET_CHANGED
    assert (not_yet.attribution.kind, not_yet.attribution.step) == (
        AttributionKind.CHILDHOOD,
        None,
    )
    assert not_yet.dayun_events == ()
    assert already.condition is SegmentCondition.ALREADY_CHANGED
    assert (already.attribution.kind, already.attribution.step) == (
        AttributionKind.DAYUN,
        1,
    )
    assert [
        (e.type, [(m.kind, m.value) for m in e.members], e.target.kind, e.rule_code)
        for e in already.dayun_events
    ] == [
        (
            EventType.BRANCH_SIX_COMBINATION,
            [("branch", 7), ("branch", 6)],  # 大運支未、流年支午
            EventTargetKind.DAYUN_STEP,
            "REL_BRANCH_SIX_COMBINATION",
        )
    ]
    assert already.dayun_events[0].target.step == 1

    assert (settled.start, settled.end) == (
        _dt("2002-11-07T00:00"),
        _dt("2003-01-01T00:00"),
    )
    assert settled.status is SegmentStatus.DETERMINED
    assert settled.attributions[0].attribution.step == 1
    assert settled.attributions[0].dayun_events == already.dayun_events
    # 與原局的事件整年列一次，不掛在任何分段之下（FR-035）。
    assert entry.natal_events
    assert all(
        e.target.kind is EventTargetKind.NATAL_PILLAR for e in entry.natal_events
    )
    assert not any(
        e.type is EventType.BRANCH_SIX_COMBINATION for e in entry.natal_events
    )


def test_us5_1_undetermined_segments_are_listed(
    calendar_service: CalendarService,
) -> None:
    """歸屬未定段列入不可判定欄位清單（FR-034；data-model §1.15、§2.25）。

    第 k 步交運區間為 (2002 + 10(k−1))-07-09 01:00 ～ 同年 11-07 00:00，皆落在單一
    西元年內，所以每個換運年的分段為［確定、未定、確定］，未定段為第 2 段
    （索引 1）。終界 2102-07-09 01:00 ～ 2102-11-07 00:00 為 `DAYUN_END_NOT_UNIQUE`。
    流年索引 = 西元年 − 1996。
    """
    timeline, settings = _azhe(calendar_service)
    entries = build_liunian(
        start_year=1996,
        birth_gregorian_year=1996,
        year=BING_ZI,
        month=JIA_WU,
        day=BING_XU,
        hour=None,
        dayun=timeline,
        settings=settings,
    )
    fields = liunian_undetermined_fields(
        entries, upstream_code=LimitationCode.HOUR_UNKNOWN
    )
    expected = [
        UndeterminedField(
            f"/liunian/{2002 + 10 * k - 1996}/segments/1",
            UndeterminedReason.JIAOYUN_INSTANT_NOT_UNIQUE,
            LimitationCode.HOUR_UNKNOWN,
        )
        for k in range(10)
    ] + [
        UndeterminedField(
            "/liunian/106/segments/1",
            UndeterminedReason.DAYUN_END_NOT_UNIQUE,
            LimitationCode.HOUR_UNKNOWN,
        )
    ]
    assert list(fields) == expected
    last = entries[106]
    assert last.year == 2102
    assert last.is_change_year is False  # 第 10 步結束界不算換運
    end_segment = last.segments[1]
    assert end_segment.boundary is not None
    assert end_segment.boundary.kind is BoundaryKind.DAYUN_END
    assert [
        (a.condition, a.attribution.kind, a.attribution.step)
        for a in end_segment.attributions
    ] == [
        (SegmentCondition.NOT_YET_CHANGED, AttributionKind.DAYUN, 10),
        (SegmentCondition.ALREADY_CHANGED, AttributionKind.OUT_OF_RANGE, None),
    ]


def test_cross_year_jiaoyun_range_splits_both_years(
    calendar_service: CalendarService,
) -> None:
    """1996-06-17（US5 #9 同一輸入）：第 1 步交運 2002-11-07 01:00～2003-03-09 00:00。

    兩年均為換運年；2002 只列童限與未定段，2003 只列未定段與第 1 步，元旦無縫銜接
    （spec Edge Cases「換運年」）。
    """
    settings = _settings()
    timeline = _timeline(
        calendar_service,
        moment=_moment(date(1996, 6, 17), UnknownTime()),
        year=BING_ZI,
        month=JIA_WU,
        day=YI_YOU,
        gender=Gender.MALE,
        settings=settings,
    )
    entries = build_liunian(
        start_year=1996,
        birth_gregorian_year=1996,
        year=BING_ZI,
        month=JIA_WU,
        day=YI_YOU,
        hour=None,
        dayun=timeline,
        settings=settings,
    )
    y2002, y2003 = entries[6], entries[7]
    assert (y2002.is_change_year, y2003.is_change_year) == (True, True)
    assert [(s.start, s.end, s.status) for s in y2002.segments] == [
        (_dt("2002-01-01T00:00"), _dt("2002-11-07T01:00"), SegmentStatus.DETERMINED),
        (_dt("2002-11-07T01:00"), _dt("2003-01-01T00:00"), SegmentStatus.UNDETERMINED),
    ]
    assert [(s.start, s.end, s.status) for s in y2003.segments] == [
        (_dt("2003-01-01T00:00"), _dt("2003-03-09T00:00"), SegmentStatus.UNDETERMINED),
        (_dt("2003-03-09T00:00"), _dt("2004-01-01T00:00"), SegmentStatus.DETERMINED),
    ]
    paths = [
        f.path
        for f in liunian_undetermined_fields(
            entries, upstream_code=LimitationCode.HOUR_UNKNOWN
        )
    ]
    assert paths[:2] == ["/liunian/6/segments/1", "/liunian/7/segments/0"]


# --- 日柱不可判定（FR-038；SPEC-001） -------------------------------------------------


def test_day_pillar_undetermined_nulls_only_ten_gods(
    calendar_service: CalendarService,
) -> None:
    """合成：上游 `day_pillar = null`（如 `DATE_AMBIGUOUS_UNDER_DST`）。

    大運各步與流年的 `stem_ten_god`、藏干 `ten_god` 為 null；方向、干支、起運交運、
    流年干支與分段照常輸出，且與日柱已知時逐欄相同（大運與流年只有十神依賴日主）。
    """
    with_day, settings = _azhe(calendar_service)
    without_day, _ = _azhe(calendar_service, day=None)
    assert without_day.direction is DayunDirection.FORWARD
    assert without_day.qiyun == with_day.qiyun
    assert without_day.childhood == with_day.childhood
    assert without_day.end_boundary == with_day.end_boundary
    assert [s.ganzhi for s in without_day.steps] == list(AZHE_STEPS)
    for bare, full in zip(without_day.steps, with_day.steps, strict=True):
        assert bare.stem_ten_god is None
        assert full.stem_ten_god is not None
        assert bare.hidden_stems
        assert all(h.ten_god is None for h in bare.hidden_stems)
        assert [h.stem for h in bare.hidden_stems] == [
            h.stem for h in full.hidden_stems
        ]
        assert (bare.jiaoyun, bare.real_age, bare.year_range) == (
            full.jiaoyun,
            full.real_age,
            full.year_range,
        )
        assert bare.virtual_age_range == full.virtual_age_range
    # 丙日見乙未之乙：乙木生丙火，異陰陽 → 正印（日柱已知的對照組）。
    assert with_day.steps[0].stem_ten_god is TenGod.ZHENGYIN

    def entries(
        day: GanZhi | None, timeline: DayunTimeline
    ) -> tuple[LiunianEntry, ...]:
        return build_liunian(
            start_year=1996,
            birth_gregorian_year=1996,
            year=BING_ZI,
            month=JIA_WU,
            day=day,
            hour=None,
            dayun=timeline,
            settings=settings,
        )

    bare_entries = entries(None, without_day)
    full_entries = entries(BING_XU, with_day)
    assert len(bare_entries) == len(full_entries) == 107
    for bare, full in zip(bare_entries, full_entries, strict=True):
        assert bare.stem_ten_god is None
        assert all(h.ten_god is None for h in bare.hidden_stem_ten_gods)
        assert (bare.year, bare.ganzhi, bare.virtual_age) == (
            full.year,
            full.ganzhi,
            full.virtual_age,
        )
        assert (bare.is_change_year, bare.segments) == (
            full.is_change_year,
            full.segments,
        )


# --- 年柱、方向、節與立春年不可判定的原因代碼 -----------------------------------------


def _resolve(
    calendar: CalendarService,
    *,
    year: GanZhi | None,
    month: GanZhi | None,
) -> DayunTimeline | DayunUndetermined:
    settings = _settings()
    return build_dayun(
        pillars=build_pillars(
            year=year, month=month, day=BING_XU, hour=None, settings=settings
        ),
        gender=Gender.MALE,
        year_boundary=YearBoundary.LICHUN,
        settings=settings,
        moment=_moment(date(1996, 6, 18), UnknownTime()),
        moment_instants=calendar.moment_instants,
        jie_interval_at=calendar.jie_interval_at,
        events_for_step=lambda _: (),
    )


def test_year_pillar_undetermined_gives_direction_undetermined(
    calendar_service: CalendarService,
) -> None:
    """方向依年干陰陽（FR-028；R-07 第 1 點）。

    年柱不可判定 → `DIRECTION_UNDETERMINED`。
    """
    result = _resolve(calendar_service, year=None, month=JIA_WU)
    assert result == DayunUndetermined(UndeterminedReason.DIRECTION_UNDETERMINED)


def test_month_pillar_undetermined_gives_jie_undetermined(
    calendar_service: CalendarService,
) -> None:
    """月柱（所在節區間）不可判定時，起運所需的節不可判定 → `JIE_UNDETERMINED`。"""
    result = _resolve(calendar_service, year=BING_ZI, month=None)
    assert result == DayunUndetermined(UndeterminedReason.JIE_UNDETERMINED)


def test_resolved_pillars_give_a_timeline(calendar_service: CalendarService) -> None:
    result = _resolve(calendar_service, year=BING_ZI, month=JIA_WU)
    assert isinstance(result, DayunTimeline)
    assert result.qiyun.first_jiaoyun == _when("2002-07-09T01:00", "2002-11-07T00:00")


def test_window_selecting_two_jie_gives_jie_undetermined() -> None:
    """合成窗口跨 2024 立春（08:27Z）：順行目標節在 16:26 為立春、16:27 起為驚蟄。

    單張命盤內節不唯一（應由候選命盤分開），不得猜測交運界限（FR-039 末句）。
    """
    settings = _settings()
    xiaohan = Mock(spec=SolarTerm, code=SolarTermCode.XIAOHAN)
    xiaohan.instant_utc = datetime(2024, 1, 6, 3, 49, tzinfo=UTC)
    lichun = Mock(spec=SolarTerm, code=SolarTermCode.LICHUN, instant_utc=LICHUN_2024)
    jingzhe = Mock(spec=SolarTerm, code=SolarTermCode.JINGZHE)
    jingzhe.instant_utc = datetime(2024, 3, 5, 2, 23, tzinfo=UTC)
    before = Mock(spec=JieInterval, start_jie=xiaohan, end_jie=lichun)
    after = Mock(spec=JieInterval, start_jie=lichun, end_jie=jingzhe)
    instants = (
        MomentInstant(
            instant_utc=datetime(2024, 2, 4, 8, 26, tzinfo=UTC),
            clock_local=_dt("2024-02-04T16:26"),
        ),
        MomentInstant(instant_utc=LICHUN_2024, clock_local=_dt("2024-02-04T16:27")),
    )
    result = build_dayun(
        pillars=build_pillars(
            year=GUI_MAO, month=YI_CHOU, day=WU_XU, hour=None, settings=settings
        ),
        gender=Gender.FEMALE,
        year_boundary=YearBoundary.LICHUN,
        settings=settings,
        moment=_moment(date(2024, 2, 4), ShichenTime(branch=8)),
        moment_instants=lambda _: instants,
        jie_interval_at=lambda when: before if when < LICHUN_2024 else after,
        events_for_step=lambda _: (),
    )
    assert result == DayunUndetermined(UndeterminedReason.JIE_UNDETERMINED)


def test_lichun_start_year() -> None:
    """流年起年（FR-034；R-09；2026-12-21 裁決）：在鐘面年 ±1 內比對立春界年柱。

    丙子 = (1996 − 4) mod 60 = 12；癸卯 = (2023 − 4) mod 60 = 39，2024-02-04 立春前出生
    屬 2023 立春年。立春界年柱為 null（候選頂層）→ `LICHUN_YEAR_UNDETERMINED`。
    """
    assert lichun_start_year(BING_ZI, 1996) == 1996
    assert lichun_start_year(GUI_MAO, 2024) == 2023
    assert lichun_start_year(None, 2024) is UndeterminedReason.LICHUN_YEAR_UNDETERMINED
