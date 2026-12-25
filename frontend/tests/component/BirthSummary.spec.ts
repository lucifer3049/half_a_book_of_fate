/**
 * Component tests for BirthSummary (tasks T114; FR-055, FR-058, FR-067; SC-015; US4 #1).
 *
 * Test data provenance:
 * - bazi-18-1-default.json: BaZi material v2.4.6 §18.1 benchmark case (1990-05-15 10:30 Asia/Taipei male).
 * - bazi-late-zi-2024-02-10.json: synthetic late-zi benchmark case (2024-02-10 23:30 Asia/Taipei).
 * - Cloned true-solar-time / leap-month variants: synthetic modifications to verify display.
 *
 * T146（FR-038、FR-058、FR-060；US5 #1～#3、#6）：可能時段改以出生地時間書寫，時辰、農曆、節氣區間
 * 無法判定時附原因。US5 合成 fixture（tasks T145）的可能時段就是輸入的當地整日或時辰（未時
 * 13:00～15:00）；帶秒與負的偏移為複本改值，手算見各列註解。
 *
 * CODE-001：「只知時辰」的終點用後端的 `window_end_utc_offset` 改寫（負責人 2026-12-23 核准）；
 * 當日時鐘有調整時，整日仍寫成當地的整個民用日（001 data-model §2.3：等級 C、D 的時段是
 * 整個民用日）。起訖 UTC 時刻由各地公布的時鐘規則手算，見各列註解。
 *
 * T221a（FR-058；contracts/ui-simplified-page.md §3）：時刻寫到分，捨去秒、不進位；偏移只在國曆時刻
 * 下方寫一次。
 *
 * T323（FR-079、FR-090；US4 #13；contracts/ui-content.md §10）：造別寫出年柱天干的陰陽。
 */
import { mount } from '@vue/test-utils';
import { afterEach, describe, expect, it, vi } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import BirthSummary from '../../src/components/bazi/BirthSummary.vue';
import defaultFixtureJson from '../fixtures/bazi-18-1-default.json';
import lateZiFixtureJson from '../fixtures/bazi-late-zi-2024-02-10.json';
import {
  AFTER_LICHUN,
  CLOCK_CHANGE_DAY,
  DAY_UNDETERMINED,
  DEVICE_TIMEZONES,
  HOUR_UNKNOWN,
  MONTH_PILLAR_ONLY,
  SHICHEN_ONLY,
  expectNoText,
  expectText,
  factOf,
  loadFixture,
  setDeviceTimezone,
  squash,
} from './us5-support';

type BaziChartResponse = components['schemas']['BaziChartResponse'];

const defaultFixture = defaultFixtureJson as unknown as BaziChartResponse;
const lateZiFixture = lateZiFixtureJson as unknown as BaziChartResponse;

describe('BirthSummary (T114 / FR-058)', () => {
  it('renders Gregorian, Lunar, solar term interval, shichen, gender, and grade from §18.1 fixture', () => {
    const wrapper = mount(BirthSummary, {
      props: {
        calendar: defaultFixture.calendar,
        windowEndUtcOffset: null,
        gender: defaultFixture.meta.gender,
      },
    });

    const text = wrapper.text();
    expect(text).toContain('基本資料');
    expect(text).toContain('1990-05-15');
    expect(text).toContain('10:30');
    expect(text).toContain('+08:00');
    // 國曆時刻寫到分，偏移只在下方寫一次（T221a）。
    expect(squash(factOf(wrapper, '國曆時刻').text())).toBe(squash('1990-05-15 10:30 UTC+08:00'));
    expect(text).toContain('巳時');
    expect(text).toContain('當地標準時間');
    expect(text).toContain('庚午');
    expect(text).toContain('1990');
    expect(text).toContain('4月21日');
    expect(text).toContain('東八區農曆曆表');
    expect(text).toContain('立夏');
    expect(text).toContain('芒種');
    expect(text).toContain('小滿');
    // FR-073：沒有開啟校正時，對照選項與進階資料以外不提真太陽時。
    expect(text).not.toContain('真太陽時');
    expect(text).not.toContain('太陽時間');
    expect(text).toContain('男（乾造）');
    expect(text).toContain('資料等級 A（精確時刻）');

    const dl = wrapper.find('dl');
    expect(dl.exists()).toBe(true);
    expect(dl.findAll('dt').length).toBeGreaterThanOrEqual(4);
    expect(dl.findAll('dd').length).toBe(dl.findAll('dt').length);
  });

  it('displays true solar time correction details to the minute when applied without computing', () => {
    const clonedCalendar: components['schemas']['CalendarResult'] = structuredClone(
      defaultFixture.calendar,
    );
    clonedCalendar.true_solar_time = {
      applied: true,
      not_applied_reason: null,
      longitude: 121.5,
      longitude_correction_seconds: 360,
      equation_of_time_seconds: 228,
      total_correction_seconds: 588,
      longitude_correction_minutes: 6.0,
      equation_of_time_minutes: 3.8,
      total_correction_minutes: 9.8,
      corrected_local: '1990-05-15T10:39:48',
    };
    clonedCalendar.settings_applied.true_solar_time = 'on';

    const wrapper = mount(BirthSummary, {
      props: {
        calendar: clonedCalendar,
        windowEndUtcOffset: null,
      },
    });

    const text = wrapper.text();
    expect(squash(factOf(wrapper, '真太陽時').text())).toMatch(/^1990-05-1510:39・/);
    expect(text).toContain('9.8');
    expect(text).toContain('121.5');
  });

  it.each([
    { corrected: '1988-04-25T06:59:59', shown: '1988-04-25 06:59', shichen: 'mao', name: '卯時' },
    { corrected: '1988-04-25T07:00:00', shown: '1988-04-25 07:00', shichen: 'chen', name: '辰時' },
  ] as const)(
    '校正後時刻 $corrected 寫成 $shown，不進位，與 $name 一致（T221a，合成）',
    ({ corrected, shown, shichen, name }) => {
      const { calendar } = loadFixture('bazi-us8-1-auxiliary-p1');
      calendar.settings_applied.true_solar_time = 'on';
      Object.assign(calendar.true_solar_time, {
        applied: true,
        not_applied_reason: null,
        corrected_local: corrected,
      });
      calendar.shichen!.code = shichen;
      const wrapper = mount(BirthSummary, { props: { calendar, windowEndUtcOffset: null } });
      expect(factOf(wrapper, '真太陽時').text()).toMatch(new RegExp(`^${shown}(?!:)`));
      expectText(factOf(wrapper, '時辰'), name);
    },
  );

  it('夏令時間：時刻後不接偏移，下方的偏移與註記不變（T221a）', () => {
    const { calendar } = loadFixture('bazi-us9-3-true-solar-summer-time');
    const wrapper = mount(BirthSummary, { props: { calendar, windowEndUtcOffset: null } });
    expect(squash(factOf(wrapper, '國曆時刻').text())).toBe(
      squash('1979-09-20 07:56 UTC+09:00（夏令時間，標準 +08:00）'),
    );
  });

  it('marks leap month and late-zi effective date difference from backend calendar result', () => {
    const clonedCalendar: components['schemas']['CalendarResult'] = structuredClone(
      lateZiFixture.calendar,
    );
    if (clonedCalendar.lunar_date_effective) {
      clonedCalendar.lunar_date_effective.is_leap_month = true;
    }

    const wrapper = mount(BirthSummary, {
      props: {
        calendar: clonedCalendar,
        windowEndUtcOffset: null,
        gender: lateZiFixture.meta.gender,
      },
    });

    const text = wrapper.text();
    expect(text).toContain('晚子時');
    expect(text).toContain('2024-02-10');
    expect(text).toContain('2024-02-11');
    expect(text).toContain('閏');
  });

  it('contains no judgment-layer or forbidden terms', () => {
    const wrapper = mount(BirthSummary, {
      props: {
        calendar: defaultFixture.calendar,
        windowEndUtcOffset: null,
        gender: defaultFixture.meta.gender,
      },
    });

    const text = wrapper.text();
    for (const forbidden of ['日主強弱', '用神', '喜神', '忌神', '喜忌', '吉凶', '格局成敗']) {
      expect(text).not.toContain(forbidden);
    }
  });
});

describe('造別寫出年柱天干的陰陽（T323；FR-090；US4 #13）', () => {
  type Gender = components['schemas']['Gender'];
  type YinYang = components['schemas']['YinYang'];

  function genderText(gender: Gender, yearStemYinYang: YinYang | null): string {
    const { calendar } = defaultFixture;
    const wrapper = mount(BirthSummary, {
      props: { calendar, windowEndUtcOffset: null, gender, yearStemYinYang },
    });
    return factOf(wrapper, '造別').text();
  }

  it.each([
    { gender: 'male', yinYang: 'yang', shown: '陽男（乾造）' },
    { gender: 'male', yinYang: 'yin', shown: '陰男（乾造）' },
    { gender: 'female', yinYang: 'yang', shown: '陽女（坤造）' },
    { gender: 'female', yinYang: 'yin', shown: '陰女（坤造）' },
  ] as const)('寫成「$shown」，不附生肖', ({ gender, yinYang, shown }) => {
    expect(genderText(gender, yinYang)).toBe(shown);
  });

  it.each([
    { gender: 'male', shown: '男（乾造）' },
    { gender: 'female', shown: '女（坤造）' },
  ] as const)('年柱無法判定時只寫「$shown」', ({ gender, shown }) => {
    expect(genderText(gender, null)).toBe(shown);
  });
});

describe('可能時段與無法判定的欄位（T146；FR-058、FR-060；US5 #1～#3、#6）', () => {
  type CalendarResult = components['schemas']['CalendarResult'];

  afterEach(() => {
    vi.unstubAllEnvs();
  });

  /** 終點的偏移預設與起點相同：時段內時鐘沒有調整。 */
  function mountSummary(calendar: CalendarResult, windowEndUtcOffset = calendar.moment.utc_offset) {
    return mount(BirthSummary, { props: { calendar, windowEndUtcOffset } });
  }

  /** 同一段文字在各種裝置時區都成立；不得殘留 UTC 記法。 */
  function expectWindow(calendar: CalendarResult, window: string, endOffset?: string): void {
    for (const timezone of Object.keys(DEVICE_TIMEZONES) as (keyof typeof DEVICE_TIMEZONES)[]) {
      setDeviceTimezone(timezone);
      const text = factOf(mountSummary(calendar, endOffset), '國曆時刻').text();
      expect(squash(text), timezone).toContain(squash(window));
      expect(text, timezone).not.toMatch(/\dT\d|\dZ/);
    }
  }

  it.each([
    {
      testCase: HOUR_UNKNOWN,
      window: '1996-06-18 00:00 ～ 1996-06-19 00:00',
      offset: 'UTC+08:00',
    },
    {
      testCase: SHICHEN_ONLY,
      window: '2024-02-04 13:00 ～ 2024-02-04 15:00',
      offset: 'UTC+08:00',
    },
    {
      testCase: DAY_UNDETERMINED,
      window: '1979-08-15 00:00 ～ 1979-08-16 00:00',
      offset: 'UTC+09:00（夏令時間，標準 +08:00）',
    },
    {
      testCase: MONTH_PILLAR_ONLY,
      window: '2024-02-10 00:00 ～ 2024-02-11 00:00',
      offset: 'UTC+11:00（夏令時間，標準 +10:00）',
    },
  ])('$testCase.title：寫出生地時間，與裝置時區無關', ({ testCase, window, offset }) => {
    const { calendar } = loadFixture(testCase.fixture);
    expectWindow(calendar, window);
    expectText(factOf(mountSummary(calendar), '國曆時刻'), offset);
  });

  const CLOCK_CHANGE_NOTE = '當日時鐘有調整，偏移為時段開始時';

  it('紐約 1993-04-04 撥快：整日寫到次日 00:00，並註明偏移只代表起點', () => {
    const { calendar, window_end_utc_offset: endOffset } = loadFixture(CLOCK_CHANGE_DAY.fixture);
    expect(endOffset).toBe('-04:00');
    expectWindow(calendar, '1993-04-04 00:00 ～ 1993-04-05 00:00', '-04:00');
    const fact = factOf(mountSummary(calendar, '-04:00'), '國曆時刻');
    expectText(fact, 'UTC-05:00');
    expectText(fact, CLOCK_CHANGE_NOTE);
  });

  it.each([
    {
      name: '紐約 2024-03-10 撥快，當日 23 小時',
      // 00:00 UTC-5 ＝ 05:00Z；次日 00:00 UTC-4 ＝ 04:00Z。
      offset: '-05:00',
      start: '2024-03-10T05:00:00Z',
      end: '2024-03-11T04:00:00Z',
      endOffset: '-04:00',
      window: '2024-03-10 00:00 ～ 2024-03-11 00:00',
    },
    {
      name: '紐約 2024-11-03 撥慢，當日 25 小時',
      // 00:00 UTC-4 ＝ 04:00Z；次日 00:00 UTC-5 ＝ 05:00Z。
      offset: '-04:00',
      start: '2024-11-03T04:00:00Z',
      end: '2024-11-04T05:00:00Z',
      endOffset: '-05:00',
      window: '2024-11-03 00:00 ～ 2024-11-04 00:00',
    },
    {
      name: '台北 1945-09-21 標準偏移變更，當日 25 小時',
      // 001 data-model §2.3 的例子：00:00 UTC+9 ＝ 前日 15:00Z；次日 00:00 UTC+8 ＝ 16:00Z。
      offset: '+09:00',
      start: '1945-09-20T15:00:00Z',
      end: '1945-09-21T16:00:00Z',
      endOffset: '+08:00',
      window: '1945-09-21 00:00 ～ 1945-09-22 00:00',
    },
  ])('$name：寫整個民用日並註明偏移（合成）', ({ offset, start, end, endOffset, window }) => {
    const { calendar } = loadFixture(HOUR_UNKNOWN.fixture);
    Object.assign(calendar.moment, {
      utc_offset: offset,
      window_start_utc: start,
      window_end_utc: end,
    });
    expectWindow(calendar, window, endOffset);
    expectText(factOf(mountSummary(calendar, endOffset), '國曆時刻'), CLOCK_CHANGE_NOTE);
  });

  it.each([
    {
      name: '紐約 2024-11-03 丑時，02:00 撥慢',
      // 01:00 UTC-4 ＝ 05:00Z；03:00 UTC-5 ＝ 08:00Z。用起點偏移會寫成 04:00。
      start: { offset: '-04:00', utc: '2024-11-03T05:00:00Z' },
      end: { offset: '-05:00', utc: '2024-11-03T08:00:00Z' },
      window: '2024-11-03 01:00 ～ 2024-11-03 03:00',
      noted: true,
    },
    {
      name: '紐約 2024-03-10 丑時，02:00 撥快',
      // 沒有 02:00–02:59，最後一分鐘是 01:59 UTC-5；終點 07:00Z。
      start: { offset: '-05:00', utc: '2024-03-10T06:00:00Z' },
      end: { offset: '-05:00', utc: '2024-03-10T07:00:00Z' },
      window: '2024-03-10 01:00 ～ 2024-03-10 02:00',
      noted: false,
    },
    {
      name: '倫敦 2024-03-31 早子時，終點當下撥快',
      // 最後一分鐘是 00:59 UTC+0；終點 01:00Z，不寫成 02:00。
      start: { offset: '+00:00', utc: '2024-03-31T00:00:00Z' },
      end: { offset: '+00:00', utc: '2024-03-31T01:00:00Z' },
      window: '2024-03-31 00:00 ～ 2024-03-31 01:00',
      noted: false,
    },
  ])('只知時辰，$name：終點寫當地鐘錶時刻（合成）', ({ start, end, window, noted }) => {
    const { calendar } = loadFixture(SHICHEN_ONLY.fixture);
    Object.assign(calendar.moment, {
      utc_offset: start.offset,
      window_start_utc: start.utc,
      window_end_utc: end.utc,
    });
    expectWindow(calendar, window, end.offset);
    const fact = factOf(mountSummary(calendar, end.offset), '國曆時刻');
    (noted ? expectText : expectNoText)(fact, CLOCK_CHANGE_NOTE);
  });

  it('午夜撥快：從當日第一個存在的時刻寫起，時段內沒有調整就不加註（合成）', () => {
    // 001 data-model §2.3 的例子：台北 1979-07-01 沒有 00:00–00:59，全日 UTC+9。
    const { calendar } = loadFixture(HOUR_UNKNOWN.fixture);
    Object.assign(calendar.moment, {
      utc_offset: '+09:00',
      window_start_utc: '1979-06-30T16:00:00Z',
      window_end_utc: '1979-07-01T15:00:00Z',
    });
    expectWindow(calendar, '1979-07-01 01:00 ～ 1979-07-02 00:00');
    expectNoText(factOf(mountSummary(calendar), '國曆時刻'), CLOCK_CHANGE_NOTE);
  });

  it.each([
    {
      name: '帶秒的正偏移',
      // 15:54:17Z ＋ 8:05:43 ＝ 次日 00:00:00。
      offset: '+08:05:43',
      start: '1900-01-01T15:54:17Z',
      end: '1900-01-02T15:54:17Z',
      window: '1900-01-02 00:00 ～ 1900-01-03 00:00',
    },
    {
      name: '只顯示到分，直接捨去秒',
      // 兩小時的時段是「只知時辰」，不是整日。
      grade: 'B' as const,
      // 16:00:00Z ＋ 8:05:43 ＝ 次日 00:05:43；18:00:00Z 同理 02:05:43。
      offset: '+08:05:43',
      start: '1900-01-01T16:00:00Z',
      end: '1900-01-01T18:00:00Z',
      window: '1900-01-02 00:05 ～ 1900-01-02 02:05',
    },
    {
      name: '帶秒的負偏移',
      // 03:30:52Z － 3:30:52 ＝ 當日 00:00:00。
      offset: '-03:30:52',
      start: '1930-06-15T03:30:52Z',
      end: '1930-06-16T03:30:52Z',
      window: '1930-06-15 00:00 ～ 1930-06-16 00:00',
    },
    {
      name: '負偏移退到前一日，跨閏日',
      grade: 'B' as const,
      // 02:00Z － 9:30 ＝ 前一日 16:30；04:00Z 同理 18:30。
      offset: '-09:30',
      start: '2024-03-01T02:00:00Z',
      end: '2024-03-01T04:00:00Z',
      window: '2024-02-29 16:30 ～ 2024-02-29 18:30',
    },
  ])('$name（$offset，合成）', ({ offset, start, end, window, grade = 'C' as const }) => {
    const { calendar } = loadFixture(HOUR_UNKNOWN.fixture);
    calendar.data_quality_grade = grade;
    calendar.moment.utc_offset = offset;
    calendar.moment.window_start_utc = start;
    calendar.moment.window_end_utc = end;
    expectWindow(calendar, window);
    expectText(factOf(mountSummary(calendar), '國曆時刻'), `UTC${offset}`);
  });

  it.each([
    { testCase: HOUR_UNKNOWN, term: '時辰', reason: '時辰不詳' },
    { testCase: AFTER_LICHUN, term: '節氣區間', reason: '可能時段內有節氣交接' },
    { testCase: DAY_UNDETERMINED, term: '時辰', reason: '時辰不詳' },
    { testCase: DAY_UNDETERMINED, term: '農曆', reason: '夏令時間使日期不唯一' },
  ])('$testCase.title：「$term」寫「無法判定（$reason）」', ({ testCase, term, reason }) => {
    const wrapper = mountSummary(loadFixture(testCase.fixture).calendar);
    expect(squash(factOf(wrapper, term).text())).toBe(`無法判定（${reason}）`);
  });

  it('農曆的原因略過「可能為晚子時進日」；沒有其他限制時不編造原因（合成）', () => {
    const { calendar } = loadFixture(HOUR_UNKNOWN.fixture);
    calendar.lunar_date_original = null;
    calendar.lunar_date_effective = null;
    const lateZi = {
      code: 'LATE_ZI_ADVANCE_POSSIBLE',
      affected_fields: ['effective_date', 'day_pillar', 'lunar_date_effective'],
    } as const;
    calendar.limitations = [
      { ...lateZi, affected_fields: [...lateZi.affected_fields] },
      { code: 'DATE_AMBIGUOUS_UNDER_DST', affected_fields: ['lunar_date_effective'] },
    ];
    expect(squash(factOf(mountSummary(calendar), '農曆').text())).toBe(
      '無法判定（夏令時間使日期不唯一）',
    );
    calendar.limitations = calendar.limitations.slice(0, 1);
    expect(squash(factOf(mountSummary(calendar), '農曆').text())).toBe('無法判定');
  });
});
