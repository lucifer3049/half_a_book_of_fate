/**
 * T234（optionRelevance）：「這題不用選」的固定範圍（FR-077；SC-026；US9 #9；research R-31；
 * contracts/ui-easy-input.md §6.2）。
 *
 * 界限讀自 `contracts/option-relevance.json`，後端測試 `test_bazi_option_relevance.py` 以同一份檔案
 * 證明範圍內兩種設定的四柱相同。這裡檢查頁面的判斷與檔案一致，範圍外與不確定時都不算「不用選」。
 */
import { describe, expect, it } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import { SHICHEN_CHOICES } from '../../src/components/bazi/birthTime';
import {
  OPTION_RELEVANCE,
  factsOfRequest,
  isLateZiIrrelevant,
  isYearBoundaryIrrelevant,
  type BirthFacts,
} from '../../src/components/bazi/optionRelevance';
import contract from '../../../specs/002-bazi-chart/contracts/option-relevance.json';

type S = components['schemas'];

const { late_zi_day: LATE_ZI, year_boundary: YEAR } = contract;
const MONTHS = Array.from({ length: 12 }, (_, i) => i + 1);

function facts(change: Partial<BirthFacts> = {}): BirthFacts {
  return {
    calendar: 'gregorian',
    month: 4,
    time: { precision: 'minute', hour: 6, minute: 30 },
    isSolarTime: false,
    ...change,
  };
}

/** `HH:MM` 前後移動 `shift` 分鐘。 */
function at(clock: string, shift = 0): S['TimeInput'] {
  const [hour, minute] = clock.split(':').map(Number);
  const total = hour! * 60 + minute! + shift;
  return { precision: 'minute', hour: Math.floor(total / 60), minute: total % 60 };
}

it('頁面的界限與契約檔相同', () => {
  expect(OPTION_RELEVANCE).toMatchObject({
    late_zi_day: {
      clock_from: LATE_ZI.clock_from,
      clock_to: LATE_ZI.clock_to,
      shichen: LATE_ZI.shichen,
    },
    year_boundary: {
      gregorian_months: YEAR.gregorian_months,
      lunar_months: YEAR.lunar_months,
    },
  });
});

describe('晚子時', () => {
  it.each([
    [LATE_ZI.clock_from, 0, true],
    [LATE_ZI.clock_from, -1, false],
    [LATE_ZI.clock_to, 0, true],
    [LATE_ZI.clock_to, 1, false],
    ['12:00', 0, true],
    ['23:30', 0, false],
    // 夏令時間期間，手錶 00:30 是前一天 23:30。
    ['00:30', 0, false],
  ])('%s（%i 分）：不用選＝%s', (clock, shift, expected) => {
    expect(isLateZiIrrelevant(facts({ time: at(clock, shift) }))).toBe(expected);
  });

  it('時辰選單裡，恰為契約列出的時辰不用選', () => {
    const irrelevant = SHICHEN_CHOICES.filter(({ input }) =>
      isLateZiIrrelevant(facts({ time: input })),
    ).map(({ value }) => value);
    expect(irrelevant).toEqual(LATE_ZI.shichen);
  });

  it.each([
    ['還沒讀出時間', { time: null }],
    ['時辰不詳', { time: { precision: 'unknown' } }],
    ['換成太陽時間', { isSolarTime: true }],
  ] as const)('%s：照常顯示', (_, change) => {
    expect(isLateZiIrrelevant(facts())).toBe(true);
    expect(isLateZiIrrelevant(facts(change))).toBe(false);
  });
});

describe('年界', () => {
  it.each([
    ['gregorian', YEAR.gregorian_months],
    ['lunar', YEAR.lunar_months],
  ] as const)('%s：恰為契約列出的月份不用選', (calendar, { from, to }) => {
    const irrelevant = MONTHS.filter((month) =>
      isYearBoundaryIrrelevant(facts({ calendar, month })),
    );
    expect(irrelevant).toEqual(MONTHS.filter((month) => month >= from && month <= to));
  });

  it('還沒讀出生日：照常顯示；太陽時間不影響', () => {
    expect(isYearBoundaryIrrelevant(facts({ month: null }))).toBe(false);
    expect(isYearBoundaryIrrelevant(facts({ isSolarTime: true }))).toBe(true);
  });
});

describe('上次送出的資料', () => {
  const REQUEST: S['BaziChartRequest'] = {
    calendar: 'gregorian',
    gregorian_date: { year: 1988, month: 4, day: 25 },
    lunar_date: null,
    time: { precision: 'minute', hour: 6, minute: 30 },
    timezone: 'Asia/Taipei',
    occurrence: null,
    longitude: 120.68,
    date_uncertain: false,
    gender: 'male',
    calendar_settings: null,
    bazi_settings: null,
  };

  it('國曆', () => {
    expect(factsOfRequest(REQUEST)).toEqual(facts());
  });

  it('農曆閏月，採用太陽時間', () => {
    const request: S['BaziChartRequest'] = {
      ...REQUEST,
      calendar: 'lunar',
      gregorian_date: null,
      lunar_date: { year: 1987, month: 6, is_leap_month: true, day: 1 },
      time: { precision: 'unknown' },
      calendar_settings: {
        year_boundary: null,
        late_zi_day: null,
        late_zi_hour_stem_basis: null,
        true_solar_time: 'on',
        lunar_table_basis: null,
      },
    };
    expect(factsOfRequest(request)).toEqual({
      calendar: 'lunar',
      month: 6,
      time: { precision: 'unknown' },
      isSolarTime: true,
    });
  });
});
