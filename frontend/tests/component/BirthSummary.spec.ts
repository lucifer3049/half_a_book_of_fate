/**
 * Component tests for BirthSummary (tasks T114; FR-055, FR-058, FR-067; SC-015; US4 #1).
 *
 * Test data provenance:
 * - bazi-18-1-default.json: BaZi material v2.4.6 §18.1 benchmark case (1990-05-15 10:30 Asia/Taipei male).
 * - bazi-late-zi-2024-02-10.json: synthetic late-zi benchmark case (2024-02-10 23:30 Asia/Taipei).
 * - Cloned true-solar-time / leap-month variants: synthetic modifications to verify verbatim display.
 */
import { mount } from '@vue/test-utils';
import { describe, expect, it } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import BirthSummary from '../../src/components/bazi/BirthSummary.vue';
import defaultFixtureJson from '../fixtures/bazi-18-1-default.json';
import lateZiFixtureJson from '../fixtures/bazi-late-zi-2024-02-10.json';

type BaziChartResponse = components['schemas']['BaziChartResponse'];

const defaultFixture = defaultFixtureJson as unknown as BaziChartResponse;
const lateZiFixture = lateZiFixtureJson as unknown as BaziChartResponse;

describe('BirthSummary (T114 / FR-058)', () => {
  it('renders Gregorian, Lunar, solar term interval, shichen, gender, and grade from §18.1 fixture', () => {
    const wrapper = mount(BirthSummary, {
      props: {
        calendar: defaultFixture.calendar,
        gender: defaultFixture.meta.gender,
      },
    });

    const text = wrapper.text();
    expect(text).toContain('出生資料摘要');
    expect(text).toContain('1990-05-15');
    expect(text).toContain('10:30');
    expect(text).toContain('+08:00');
    // 國曆時刻只把 ISO 的 `T` 換成空格，值不變、不做時區計算。
    expect(text).toContain('1990-05-15 10:30:00+08:00');
    expect(text).not.toContain('1990-05-15T10:30:00+08:00');
    expect(text).toContain('巳時');
    expect(text).toContain('當地標準時間');
    expect(text).toContain('庚午');
    expect(text).toContain('1990');
    expect(text).toContain('4月21日');
    expect(text).toContain('東八區農曆曆表');
    expect(text).toContain('立夏');
    expect(text).toContain('芒種');
    expect(text).toContain('小滿');
    expect(text).toContain('不採用真太陽時');
    expect(text).toContain('男（乾造）');
    expect(text).toContain('資料等級 A（精確時刻）');

    const dl = wrapper.find('dl');
    expect(dl.exists()).toBe(true);
    expect(dl.findAll('dt').length).toBeGreaterThanOrEqual(4);
    expect(dl.findAll('dd').length).toBe(dl.findAll('dt').length);
  });

  it('displays true solar time correction details verbatim when applied without computing', () => {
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
      },
    });

    const text = wrapper.text();
    expect(text).toContain('1990-05-15T10:39:48');
    expect(text).toContain('9.8');
    expect(text).toContain('121.5');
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
        gender: defaultFixture.meta.gender,
      },
    });

    const text = wrapper.text();
    for (const forbidden of ['日主強弱', '用神', '喜神', '忌神', '喜忌', '吉凶', '格局成敗']) {
      expect(text).not.toContain(forbidden);
    }
  });
});
