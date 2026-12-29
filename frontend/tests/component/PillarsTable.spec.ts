/**
 * Component tests for PillarsTable (tasks T114; FR-055, FR-058, FR-067, FR-068; SC-015; US4 #1).
 *
 * Test data provenance:
 * - bazi-18-1-default.json: BaZi material v2.4.6 §18.1 benchmark case (庚午 辛巳 庚辰 辛巳).
 * - bazi-late-zi-2024-02-10.json: synthetic late-zi case with month pillar hitting void (寅、卯空亡).
 *
 * T211 (FR-058, FR-065, FR-074; US9 #6; contracts/ui-simplified-page.md §3): shensha row and the
 * dayun and liunian columns, mounted through ChartView. Shensha expectations are the §18.1 lists of
 * the material (core, extended and tongzi_sha). T350: 血刃 is looked up by the year branch by default,
 * so 午 finds 辰 in the day pillar (US2 #9, #13).
 *
 * T272 (FR-074, FR-080; US10 #4; contracts/ui-content.md §3): collapsed detail rows and 自坐. The
 * 自坐 values of 1988-04-25 are copied from quickstart §5.7: 冠帶、冠帶、衰、病.
 *
 * T298 (FR-085, FR-086; US1 #1, US5 #1, US7 #3; contracts/ui-content.md §8): 落空亡 and 柱空亡 rows,
 * term guide and 落在本柱. 柱空亡 values are copied from the spec or looked up by hand in the six xun.
 *
 * T323 (FR-055, FR-067, FR-090; US4 #13; contracts/ui-content.md §10): element colors of the big
 * characters, element and yin-yang of the dayun and liunian columns, and the years in their headers.
 * §18.1 step 3 is 甲申, from 2017-08-26; 2025 is 乙巳. 甲 is yang wood, 申 yang metal, 乙 yin wood and
 * 巳 yin fire.
 *
 * T359 (FR-074, FR-092; US4 #16; contracts/ui-content.md §11): where the shensha notes sit in the area
 * below the table. The notes themselves are tested in ShenshaNotes.spec.ts.
 *
 * T369 (FR-065, FR-093; SC-021; US2 #9, #15; US4 #1, #11): 災煞 in the shensha row, looking like every
 * other name. On §18.1 the day branch 辰 finds 午 in the year pillar.
 */
import { mount } from '@vue/test-utils';
import { createPinia, setActivePinia, type Pinia } from 'pinia';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import PillarsTable from '../../src/components/bazi/PillarsTable.vue';
import defaultFixtureJson from '../fixtures/bazi-18-1-default.json';
import lateZiFixtureJson from '../fixtures/bazi-late-zi-2024-02-10.json';
import { panicWordsIn, placedTexts } from '../panicWords';
import { PANIC_WORDS } from './panic-words-support';
import {
  AFTER_LICHUN,
  CLOCK_CHANGE_DAY,
  COMPLETE,
  CORE_SET,
  DAY_UNDETERMINED,
  DIGEST_CASE,
  HOUR_UNKNOWN,
  COMPLETE_TRUE_CONG,
  SELF_SEAT_INCLUDED,
  SHICHEN_ONLY,
  candidateChart,
  chooseLuck,
  chooseYear,
  expectBefore,
  expectNoText,
  expectText,
  loadFixture,
  mountCase,
  mountChart,
  must,
  pillarCells,
  section,
  setToday,
  squash,
  type BaziChart,
  type Scope,
} from './us5-support';

type BaziChartResponse = components['schemas']['BaziChartResponse'];

const defaultFixture = defaultFixtureJson as unknown as BaziChartResponse;
const defaultChart = defaultFixture.chart!;
const lateZiFixture = lateZiFixtureJson as unknown as BaziChartResponse;
const lateZiChart = lateZiFixture.chart!;

describe('PillarsTable (T114 / FR-055, FR-058, FR-067)', () => {
  it('renders an accessible table with column and row th scopes inside a scrollable container', () => {
    const wrapper = mount(PillarsTable, {
      props: {
        pillars: defaultChart.pillars,
        voidResult: defaultChart.void,
        dayMaster: defaultChart.day_master,
      },
    });

    expect(wrapper.find('.table-scroll').exists()).toBe(true);
    const table = wrapper.find('.table-scroll table');
    expect(table.exists()).toBe(true);

    const colHeaders = table.findAll('thead th[scope="col"]').map((th) => th.text().trim());
    expect(colHeaders).toEqual(['項目', '年柱', '月柱', '日柱', '時柱']);

    const rowHeaders = table.findAll('tbody th[scope="row"]').map((th) => th.text().trim());
    expect(rowHeaders).toEqual([
      '十神',
      '天干',
      '地支',
      '藏干',
      '長生',
      '自坐',
      '納音',
      '落空亡',
      '柱空亡',
    ]);
  });

  it('displays all §18.1 literal pillar values: stems, branches, elements, ten gods, hidden stems, growth stages, nayin, and void', () => {
    const wrapper = mount(PillarsTable, {
      props: {
        pillars: defaultChart.pillars,
        voidResult: defaultChart.void,
        dayMaster: defaultChart.day_master,
      },
    });

    const rows = wrapper.findAll('tbody tr');
    const rowCells = (label: string): string[] => {
      const row = rows.find((r) => r.find('th[scope="row"]').text().trim() === label);
      expect(row, `Row "${label}" should exist`).toBeDefined();
      return row!.findAll('td').map((td) => td.text().replace(/\s+/g, ' ').trim());
    };

    expect(rowCells('十神')).toEqual(['比肩', '劫財', '日主', '劫財']);

    const stemCells = rowCells('天干');
    expect(stemCells[0]).toContain('庚');
    expect(stemCells[0]).toContain('金');
    expect(stemCells[1]).toContain('辛');
    expect(stemCells[1]).toContain('金');
    expect(stemCells[2]).toContain('庚');
    expect(stemCells[2]).toContain('金');
    expect(stemCells[3]).toContain('辛');
    expect(stemCells[3]).toContain('金');

    const branchCells = rowCells('地支');
    expect(branchCells[0]).toContain('午');
    expect(branchCells[0]).toContain('火');
    expect(branchCells[1]).toContain('巳');
    expect(branchCells[1]).toContain('火');
    expect(branchCells[2]).toContain('辰');
    expect(branchCells[2]).toContain('土');
    expect(branchCells[3]).toContain('巳');
    expect(branchCells[3]).toContain('火');

    const hiddenCells = rowCells('藏干');
    // Year 午: 丁(正官)、己(正印)
    expect(hiddenCells[0]).toContain('丁');
    expect(hiddenCells[0]).toContain('正官');
    expect(hiddenCells[0]).toContain('己');
    expect(hiddenCells[0]).toContain('正印');
    // Month 巳: 丙(七殺)、庚(比肩)、戊(偏印)
    expect(hiddenCells[1]).toContain('丙');
    expect(hiddenCells[1]).toContain('七殺');
    expect(hiddenCells[1]).toContain('庚');
    expect(hiddenCells[1]).toContain('比肩');
    expect(hiddenCells[1]).toContain('戊');
    expect(hiddenCells[1]).toContain('偏印');
    // Day 辰: 戊(偏印)、乙(正財)、癸(傷官)
    expect(hiddenCells[2]).toContain('戊');
    expect(hiddenCells[2]).toContain('偏印');
    expect(hiddenCells[2]).toContain('乙');
    expect(hiddenCells[2]).toContain('正財');
    expect(hiddenCells[2]).toContain('癸');
    expect(hiddenCells[2]).toContain('傷官');
    // Hour 巳: 丙(七殺)、庚(比肩)、戊(偏印)
    expect(hiddenCells[3]).toContain('丙');
    expect(hiddenCells[3]).toContain('七殺');

    expect(rowCells('長生')).toEqual(['沐浴', '長生', '養', '長生']);

    const nayinCells = rowCells('納音');
    expect(nayinCells[0]).not.toContain('土土');
    expect(nayinCells[1]).not.toContain('金金');
    expect(nayinCells[1]).toContain('五行');
    expect(nayinCells[0]).toContain('路旁土');
    expect(nayinCells[1]).toContain('白蠟金');
    expect(nayinCells[2]).toContain('白蠟金');
    expect(nayinCells[3]).toContain('白蠟金');

    // Void summary from voidResult: day_xun [8, 9] = 申、酉; year_xun [10, 11] = 戌、亥
    const text = wrapper.text();
    expect(text).toContain('申');
    expect(text).toContain('酉');
    expect(text).toContain('戌');
    expect(text).toContain('亥');
  });

  it('pairs element color classes with explicit element text labels (FR-067)', () => {
    const wrapper = mount(PillarsTable, {
      props: {
        pillars: defaultChart.pillars,
        voidResult: defaultChart.void,
      },
    });

    const coloredElements = wrapper.findAll('.e0, .e1, .e2, .e3, .e4');
    expect(coloredElements.length).toBeGreaterThanOrEqual(8);
    for (const el of coloredElements) {
      // The element of a big character is written below it, in the same cell (T323, FR-090).
      const labelled = el.classes('ganzhi-char') ? el.element.parentElement! : el.element;
      expect(labelled.textContent).toMatch(/[木火土金水]/);
    }
  });

  it('marks pillars hitting void when in_void flags are true (2024-02-10 late-zi fixture)', () => {
    const wrapper = mount(PillarsTable, {
      props: {
        pillars: lateZiChart.pillars,
        voidResult: lateZiChart.void,
        dayMaster: lateZiChart.day_master,
      },
    });

    const rows = wrapper.findAll('tbody tr');
    const voidRow = rows.find((r) => r.find('th[scope="row"]').text().trim() === '落空亡')!;
    const voidCells = voidRow.findAll('td').map((td) => td.text().trim());
    // Month pillar hits both day_xun and year_xun void
    expect(voidCells[1]).toContain('日旬空亡');
    expect(voidCells[1]).toContain('年旬空亡');
    expect(wrapper.text()).toContain('寅');
    expect(wrapper.text()).toContain('卯');
  });

  it('does not compute values client-side and renders modified backend fields verbatim', () => {
    const clonedPillars = structuredClone(defaultChart.pillars);
    clonedPillars.month!.stem_ten_god = 'zhengcai';
    clonedPillars.month!.growth_stage = 'diwang';
    clonedPillars.month!.nayin = { code: 'da_hai_shui', element: 4 };

    const wrapper = mount(PillarsTable, {
      props: {
        pillars: clonedPillars,
        voidResult: defaultChart.void,
      },
    });

    const rows = wrapper.findAll('tbody tr');
    const tenGodCells = rows
      .find((r) => r.find('th[scope="row"]').text().trim() === '十神')!
      .findAll('td')
      .map((td) => td.text().trim());
    const growthCells = rows
      .find((r) => r.find('th[scope="row"]').text().trim() === '長生')!
      .findAll('td')
      .map((td) => td.text().trim());
    const nayinCells = rows
      .find((r) => r.find('th[scope="row"]').text().trim() === '納音')!
      .findAll('td')
      .map((td) => td.text().trim());

    expect(tenGodCells[1]).toBe('正財');
    expect(growthCells[1]).toBe('帝旺');
    expect(nayinCells[1]).toContain('大海水');
  });
});

describe('shensha row (T211 / FR-058, FR-065, FR-074)', () => {
  let pinia: Pinia;

  beforeEach(() => {
    pinia = createPinia();
    setActivePinia(pinia);
  });

  function shenshaCells(scope: Scope): string[] {
    return pillarCells(scope, '神煞').map((cell) => squash(cell.text()));
  }

  it('lists the core hits of each pillar once, marking day-stem hits', () => {
    const { scope } = mountCase(CORE_SET, pinia);
    const [year, month, day, hour] = shenshaCells(scope);
    expect(year).toBe('月德貴人');
    expect(month).toBe('劫煞亡神天德貴人');
    expect(day).toBe('國印貴人寡宿月德貴人（日上見）天醫魁罡');
    expect(hour).toBe('劫煞亡神天德貴人');
  });

  it('puts extended hits on their own line labelled 擴充, each name once', () => {
    const wrapper = mountChart(loadFixture('bazi-18-1-extended-tongzi'), pinia);
    const [year, month, day, hour] = shenshaCells(wrapper);
    expect(year).toBe('月德貴人擴充福星貴人德秀貴人災煞');
    expect(month).toBe('劫煞亡神天德貴人擴充學堂德秀貴人');
    expect(day).toBe(
      '國印貴人寡宿月德貴人（日上見）天醫魁罡擴充十惡大敗流霞血刃弔客童子煞德秀貴人',
    );
    expect(hour).toBe('劫煞亡神天德貴人擴充學堂童子煞德秀貴人');
    const lines = pillarCells(wrapper, '神煞')[2]!.findAll('[data-shensha-set]');
    expect(lines.map((line) => line.attributes('data-shensha-set'))).toEqual(['core', 'extended']);
    expect(lines[1]!.classes()).toEqual(lines[0]!.classes());
  });

  it('lists the extended set without 童子煞 by default (US2 #9)', () => {
    expect(shenshaCells(mountCase(COMPLETE, pinia).scope)).toEqual([
      '月德貴人擴充福星貴人德秀貴人災煞',
      '劫煞亡神天德貴人擴充學堂德秀貴人',
      '國印貴人寡宿月德貴人（日上見）天醫魁罡擴充十惡大敗流霞血刃弔客德秀貴人',
      '劫煞亡神天德貴人擴充學堂德秀貴人',
    ]);
  });

  it('lists 災煞 last in the year and hour pillars, looking like every other name (US2 #15)', () => {
    const cells = pillarCells(
      mountChart(loadFixture('bazi-us2-15-extended-shensha'), pinia),
      '神煞',
    );
    const names = cells.map((cell) => cell.findAll('[data-shensha-set="extended"] span').slice(1));
    expect(names.map((pillar) => pillar.map((name) => name.text()).indexOf('災煞'))).toEqual([
      names[0]!.length - 1,
      -1,
      -1,
      names[3]!.length - 1,
    ]);
    for (const name of names.flat()) {
      expect([name.classes(), name.attributes('style')], name.text()).toEqual([[], undefined]);
    }
  });

  it.each(['bazi-18-1-extended-tongzi', 'bazi-us2-15-extended-shensha'])(
    'has no icons or alarming words: %s (SC-021)',
    (fixture) => {
      for (const cell of pillarCells(mountChart(loadFixture(fixture), pinia), '神煞')) {
        expect(cell.findAll('svg, img, [role="img"]')).toHaveLength(0);
        expect(panicWordsIn(placedTexts(cell.element), PANIC_WORDS)).toEqual([]);
      }
    },
  );

  it('keeps self-seat flags out of the row and lists them below the table', () => {
    const pillars = section(mountCase(COMPLETE, pinia).scope, 'pillars-title');
    for (const cell of pillarCells(mountCase(COMPLETE, pinia).scope, '神煞')) {
      expectNoText(cell, '華蓋');
      expectNoText(cell, '將星');
    }
    const line = must(pillars, '[data-testid="self-seat-line"]');
    expect(squash(line.text())).toBe('落在本柱（不算命中）：華蓋（日柱）、將星（年柱）');
    expectBefore(must(pillars, 'table'), line);
  });

  it('shows the neutral note right below the table, never collapsed (FR-065)', () => {
    const pillars = section(mountCase(COMPLETE, pinia).scope, 'pillars-title');
    const note = must(pillars, '[data-testid="shensha-neutral-note"]');
    expectText(note, '傳統象徵說法，僅供文化參考');
    expect(note.element.closest('details')).toBeNull();
    expectBefore(must(pillars, 'table'), note);
  });

  it('writes — for a pillar without hits, and nothing for an undetermined pillar', () => {
    const { scope } = mountCase(HOUR_UNKNOWN, pinia, (chart) => {
      chart.shensha.hits = [];
    });
    expect(shenshaCells(scope)).toEqual(['—', '—', '—']);
  });
});

describe('dayun and liunian columns (T211 / FR-062, FR-074; US9 #6)', () => {
  let pinia: Pinia;

  beforeEach(() => {
    pinia = createPinia();
    setActivePinia(pinia);
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  function headers(scope: Scope): string[] {
    return section(scope, 'pillars-title')
      .findAll('thead th')
      .map((header) => squash(header.text()));
  }

  it('adds both columns after the four pillars by default; the switch hides and restores them', async () => {
    setToday(2025, 6, 1);
    const { scope } = mountCase(COMPLETE, pinia);
    expect(headers(scope)).toEqual([
      '項目',
      '年柱',
      '月柱',
      '日柱',
      '時柱',
      '大運2017起',
      '流年2025',
    ]);
    const toggle = must(section(scope, 'pillars-title'), 'input[type="checkbox"]');
    expectBefore(toggle, must(section(scope, 'pillars-title'), 'table'));
    expect((toggle.element as HTMLInputElement).checked).toBe(true);
    expectText(section(scope, 'pillars-title'), '顯示大運與流年');
    await toggle.setValue(false);
    expect(headers(scope)).toEqual(['項目', '年柱', '月柱', '日柱', '時柱']);
    expect(section(scope, 'pillars-title').findAll('[data-luck]')).toHaveLength(0);
    await toggle.setValue(true);
    expect(headers(scope)).toHaveLength(7);
  });

  it('writes — labelled 不列 where the backend provides nothing', async () => {
    const { scope } = mountCase(COMPLETE, pinia);
    await chooseYear(scope, 2025);
    const rows = section(scope, 'pillars-title').findAll('tbody tr');
    for (const heading of ['長生', '自坐', '納音', '落空亡', '柱空亡', '神煞']) {
      const row = rows.find((item) => item.find('th').text() === heading)!;
      const cells = row.findAll('[data-luck]');
      expect(cells, heading).toHaveLength(2);
      for (const cell of cells) {
        const mark = must(cell, '[aria-label="不列"]');
        expect(mark.text(), heading).toBe('—');
      }
    }
  });

  it('omits both columns when the dayun direction is undetermined', () => {
    const wrapper = mountChart(loadFixture('bazi-us5-3-month-pillar-only'), pinia);
    expect(headers(wrapper)).toEqual(['項目', '年柱', '月柱', '日柱', '時柱']);
    expect(section(wrapper, 'pillars-title').findAll('input')).toHaveLength(0);
  });
});

describe('element colors and years of the luck columns (T323 / FR-090; US4 #13)', () => {
  let pinia: Pinia;

  beforeEach(() => {
    pinia = createPinia();
    setActivePinia(pinia);
  });

  /** The dayun and the liunian cell of one row. */
  function luckCells(scope: Scope, heading: string) {
    const rows = section(scope, 'pillars-title').findAll('tbody tr');
    return rows.find((row) => must(row, 'th').text() === heading)!.findAll('[data-luck]');
  }

  /** Headers of the dayun and the liunian column. */
  function luckHeaders(scope: Scope): string[] {
    const headers = section(scope, 'pillars-title').findAll('thead th').slice(-2);
    return headers.map((header) => squash(header.text()));
  }

  /** The colored texts of a cell with their element class, e.g. 「庚 e3」 and 「陽金 e3」. */
  function coloredTexts(cell: Scope): string[] {
    return cell.findAll('.e0, .e1, .e2, .e3, .e4').map((element) => {
      const color = element.classes().find((name) => /^e[0-4]$/.test(name));
      return `${squash(element.text())} ${color}`;
    });
  }

  it('gives each big character the element color of the text below it', () => {
    const { scope } = mountCase(COMPLETE, pinia);
    expect(pillarCells(scope, '天干').map(coloredTexts)).toEqual([
      ['庚 e3', '陽金 e3'],
      ['辛 e3', '陰金 e3'],
      ['庚 e3', '陽金 e3'],
      ['辛 e3', '陰金 e3'],
    ]);
    expect(pillarCells(scope, '地支').map(coloredTexts)).toEqual([
      ['午 e1', '陽火 e1'],
      ['巳 e1', '陰火 e1'],
      ['辰 e2', '陽土 e2'],
      ['巳 e1', '陰火 e1'],
    ]);
  });

  it('writes yin-yang and element in the dayun and liunian columns, in the same color', async () => {
    const { scope } = mountCase(COMPLETE, pinia);
    await chooseYear(scope, 2025);
    await chooseLuck(scope, '3');
    expect(luckCells(scope, '天干').map(coloredTexts)).toEqual([
      ['甲 e0', '陽木 e0'],
      ['乙 e0', '陰木 e0'],
    ]);
    expect(luckCells(scope, '地支').map(coloredTexts)).toEqual([
      ['申 e3', '陽金 e3'],
      ['巳 e1', '陰火 e1'],
    ]);
  });

  it('writes the change year of the shown step and the selected year in the headers', async () => {
    const { scope } = mountCase(COMPLETE, pinia);
    // With 「全部」 the column shows the step that 2025 belongs to.
    await chooseYear(scope, 2025);
    expect(luckHeaders(scope)).toEqual(['大運2017起', '流年2025']);
    await chooseLuck(scope, '3');
    expect(luckHeaders(scope)).toEqual(['大運2017起', '流年2025']);
    await chooseLuck(scope, '4');
    expect(luckHeaders(scope)).toEqual(['大運2027起', '流年2027']);
  });

  it('writes 約 and the earliest year when the change year is not unique', async () => {
    // Before the transition step 1 starts in 2033; after it, in 2033 or 2034.
    const wrapper = mountChart(loadFixture(AFTER_LICHUN.fixture), pinia);
    const before = candidateChart(wrapper, 'before_transition');
    const after = candidateChart(wrapper, 'after_transition');
    await chooseLuck(before, '1');
    await chooseLuck(after, '1');
    expect(luckHeaders(before)).toEqual(['大運2033起', '流年2033']);
    expect(luckHeaders(after)).toEqual(['大運約2033起', '流年2033']);
  });

  it.each([
    { message: '童限', testCase: COMPLETE, year: 1994, luck: 'childhood' },
    { message: '此年換運', testCase: COMPLETE, year: 2027, luck: 'all' },
    { message: '歸屬未定', testCase: SHICHEN_ONLY, year: 2024, luck: 'all' },
    {
      message: '已超出第 10 步大運',
      testCase: COMPLETE,
      year: 2097,
      luck: 'all',
      // Synthetic: the whole last year comes after step 10.
      edit: ({ liunian }: BaziChart) => {
        liunian!.at(-1)!.segments[0]!.attributions = [
          {
            condition: null,
            attribution: { kind: 'out_of_range', step: null },
            dayun_events: [],
          },
        ];
      },
    },
  ])(
    'writes no year above 「$message」; the liunian header keeps the selected year',
    async ({ message, testCase, year, luck, edit }) => {
      const { scope } = mountCase(testCase, pinia, edit);
      await chooseYear(scope, year);
      await chooseLuck(scope, luck);
      expect(squash(luckCells(scope, '十神')[0]!.text())).toBe(squash(message));
      expect(luckHeaders(scope)).toEqual(['大運', `流年${year}`]);
    },
  );

  it('writes no year in either header when the chart does not have the selected one', async () => {
    // The liunian range ends in 2103 before the transition and in 2093 after it.
    const wrapper = mountChart(loadFixture(CLOCK_CHANGE_DAY.fixture), pinia);
    await chooseYear(candidateChart(wrapper, 'before_transition'), 2103);
    const after = candidateChart(wrapper, 'after_transition');
    expect(luckCells(after, '十神').map((cell) => cell.text())).toEqual([
      '這張命盤沒有這一年',
      '這張命盤沒有這一年',
    ]);
    expect(luckHeaders(after)).toEqual(['大運', '流年']);
  });
});

describe('collapsed detail rows and 自坐 (T272 / FR-074, FR-080; US10 #4)', () => {
  const SHOWN_ROWS = ['十神', '天干', '地支', '藏干'];
  const DETAIL_ROWS = ['長生', '自坐', '納音', '落空亡', '柱空亡', '神煞'];

  let pinia: Pinia;

  beforeEach(() => {
    pinia = createPinia();
    setActivePinia(pinia);
  });

  function pillarsOf(scope: Scope) {
    return section(scope, 'pillars-title');
  }

  function detailsButton(scope: Scope) {
    return must(pillarsOf(scope), 'button[aria-expanded]');
  }

  /** Row headings that are not hidden with `display: none`. */
  function shownRows(scope: Scope): string[] {
    return pillarsOf(scope)
      .findAll('tbody tr')
      .filter((row) => (row.element as HTMLElement).style.display !== 'none')
      .map((row) => must(row, 'th').text());
  }

  it('starts with four rows; the button shows and hides the other six', async () => {
    const { scope } = mountCase(DIGEST_CASE, pinia);
    const button = detailsButton(scope);
    expect(button.text()).toBe('展開長生、納音、神煞等細項');
    expect(button.attributes('aria-expanded')).toBe('false');
    expect(shownRows(scope)).toEqual(SHOWN_ROWS);
    await button.trigger('click');
    expect(button.attributes('aria-expanded')).toBe('true');
    expect(button.text()).toBe('收起細項');
    expect(shownRows(scope)).toEqual([...SHOWN_ROWS, ...DETAIL_ROWS]);
    await button.trigger('click');
    expect(shownRows(scope)).toEqual(SHOWN_ROWS);
  });

  it('points aria-controls at the rows and notes it shows', async () => {
    const { scope } = mountCase(DIGEST_CASE, pinia);
    const ids = detailsButton(scope).attributes('aria-controls')!.split(' ');
    const isHidden = (id: string): boolean =>
      (must(pillarsOf(scope), `[id="${id}"]`).element as HTMLElement).style.display === 'none';
    expect(ids).toHaveLength(DETAIL_ROWS.length + 1);
    expect(ids.map(isHidden)).toEqual(ids.map(() => true));
    await detailsButton(scope).trigger('click');
    expect(ids.map(isHidden)).toEqual(ids.map(() => false));
  });

  it('lists 自坐 of each pillar right after 長生', () => {
    const { scope } = mountCase(DIGEST_CASE, pinia);
    expect(pillarCells(scope, '自坐').map((cell) => cell.text())).toEqual([
      '冠帶',
      '冠帶',
      '衰',
      '病',
    ]);
  });

  it('keeps 自坐 when the day master is undetermined, and merges missing pillars as before', () => {
    // 己未: 冠帶 and 壬申: 長生 (material §9, fire and earth share the same growth cycle).
    const { scope } = mountCase(DAY_UNDETERMINED, pinia);
    expect(pillarCells(scope, '自坐').map((cell) => cell.text())).toEqual(['冠帶', '長生']);
  });

  it('explains 落在本柱 in the term guide and leaves the 自坐 row to the note below the table', () => {
    const { scope } = mountCase(COMPLETE, pinia);
    const guide = squash(must(pillarsOf(scope), 'details').text());
    expect(guide).toContain('「落在本柱」指');
    expect(guide).not.toContain('神煞自坐');
    expect(guide).not.toContain('「自坐」指');
    expect(guide).toContain('「自坐」列的說明在表下');
  });

  it('writes the three notes below the table in order, together with the detail rows', async () => {
    const { scope } = mountCase(COMPLETE, pinia);
    const notes = must(pillarsOf(scope), '[data-testid="pillar-notes"]');
    expect((notes.element as HTMLElement).style.display).toBe('none');
    await detailsButton(scope).trigger('click');
    expect((notes.element as HTMLElement).style.display).toBe('');
    expect(
      notes
        .findAll('p')
        .slice(0, 3)
        .map((note) => squash(note.text())),
    ).toEqual([
      '自坐：各柱天干對同柱地支的十二長生。名稱是古書用語，只供對照。',
      '神煞：傳統象徵說法，僅供文化參考。',
      '落在本柱（不算命中）：華蓋（日柱）、將星（年柱）',
    ]);
  });

  it('shows the qi position and weight of hidden stems only with the details', async () => {
    const { scope } = mountCase(COMPLETE, pinia);
    const weights = pillarCells(scope, '藏干').flatMap((cell) => cell.findAll('.hidden-qi'));
    expect(weights.length).toBeGreaterThan(0);
    const shown = (): boolean[] =>
      weights.map((weight) => (weight.element as HTMLElement).style.display !== 'none');
    expect(shown()).toEqual(weights.map(() => false));
    await detailsButton(scope).trigger('click');
    expect(shown()).toEqual(weights.map(() => true));
  });
});

describe('落空亡, 柱空亡 and the term guide (T298 / FR-085, FR-086; ui-content §8)', () => {
  let pinia: Pinia;

  beforeEach(() => {
    pinia = createPinia();
    setActivePinia(pinia);
  });

  function voidCells(scope: Scope): string[] {
    return pillarCells(scope, '柱空亡').map((cell) => squash(cell.text()));
  }

  it('lists the two void branches of each pillar (US1 #1), whatever the shensha set', () => {
    // 庚午 is in the 甲子 xun; 辛巳 and 庚辰 are in the 甲戌 xun.
    for (const testCase of [COMPLETE, CORE_SET]) {
      expect(voidCells(mountCase(testCase, pinia).scope)).toEqual(['戌亥', '申酉', '申酉', '申酉']);
    }
  });

  it('shows the backend value verbatim and leaves 落空亡 alone', () => {
    const { scope } = mountCase(COMPLETE, pinia, (chart) => {
      chart.pillars.month!.pillar_void = { xun_head_index: 0, void_branches: [0, 5] };
    });
    expect(voidCells(scope)[1]).toBe('子巳');
    expect(pillarCells(scope, '落空亡').map((cell) => cell.text())).toEqual(['—', '—', '—', '—']);
  });

  it('keeps the known pillars when the hour pillar or the day master is undetermined', () => {
    // US5 #1: 丙子、甲午、丙戌.
    expect(voidCells(mountCase(HOUR_UNKNOWN, pinia).scope)).toEqual(['申酉', '辰巳', '午未']);
    // 己未 is in the 甲寅 xun, 壬申 in the 甲子 xun.
    expect(voidCells(mountCase(DAY_UNDETERMINED, pinia).scope)).toEqual(['子丑', '戌亥']);
  });

  it('keeps the terms in order and explains 空亡, 落空亡 and 柱空亡 separately', () => {
    const guide = must(section(mountCase(COMPLETE, pinia).scope, 'pillars-title'), 'details');
    expect(guide.findAll('dt').map((term) => term.text())).toEqual([
      '四柱',
      '日主與月令',
      '十神',
      '藏干',
      '十二長生',
      '納音',
      '空亡',
      '落空亡',
      '柱空亡',
      '神煞',
    ]);
    const texts = guide.findAll('dd').map((text) => squash(text.text()));
    expect(texts.slice(-4)).toEqual([
      '每十組干支為一旬，這一旬沒排到的兩個地支稱為空亡。日旬以日柱為準，年旬以年柱為準。',
      '這一柱的地支，是不是日旬或年旬的空亡地支。',
      '改用這一柱自己的干支找所屬的旬，得到的兩個空亡地支。只列出，不表示這一柱落空。',
      '按干支組合查得的傳統名稱。「日上見」只標在日干查到的天德貴人、月德貴人。「落在本柱」指有些神煞通常不算作為依據的那一柱，卻剛好查到那裡。德秀貴人屬擴充項目，多數命盤都會出現，不是稀有的標記。',
    ]);
  });
});

describe('落在本柱 counted as hits (T298 / FR-086; US7 #3; ui-content §8)', () => {
  const NOT_COUNTED = '落在本柱（不算命中）：';

  let pinia: Pinia;

  beforeEach(() => {
    pinia = createPinia();
    setActivePinia(pinia);
  });

  function selfSeatLine(scope: Scope): string | null {
    const line = section(scope, 'pillars-title').find('[data-testid="self-seat-line"]');
    return line.exists() ? squash(line.text()) : null;
  }

  it('lists 將星 and 華蓋 as ordinary hits; nothing on the page calls them uncounted', () => {
    const { scope } = mountCase(SELF_SEAT_INCLUDED, pinia);
    const [year, , day] = pillarCells(scope, '神煞').map((cell) => squash(cell.text()));
    expect(year).toBe('將星月德貴人擴充福星貴人德秀貴人災煞');
    expect(day).toBe('國印貴人華蓋寡宿月德貴人（日上見）天醫魁罡擴充十惡大敗流霞血刃弔客德秀貴人');
    expect(selfSeatLine(scope)).toBeNull();
    for (const text of ['不算命中', '未計為命中', '神煞自坐']) expectNoText(scope, text);
  });

  it('still lists the flags that have no matching hit', () => {
    const { scope } = mountCase(SELF_SEAT_INCLUDED, pinia, (chart) => {
      chart.shensha.hits = chart.shensha.hits.filter((hit) => hit.code !== 'huagai');
    });
    expect(selfSeatLine(scope)).toBe(`${NOT_COUNTED}華蓋（日柱）`);
  });

  it('does not list a pillar whose hit comes from the other basis pillar (CODE-001)', () => {
    // 甲子 己巳 丙子 己丑, self-seat excluded: year and day find 將星 on each other.
    const { chart, scope } = mountCase(COMPLETE_TRUE_CONG, pinia);
    expect(chart.shensha.self_seat_flags).toHaveLength(2);
    const [year, , day] = pillarCells(scope, '神煞');
    expectText(year!, '將星');
    expectText(day!, '將星');
    expect(selfSeatLine(scope)).toBeNull();
    for (const text of ['不算命中', '未計為命中']) expectNoText(scope, text);
  });

  it('does not match a flag with a hit on another pillar', () => {
    const { scope } = mountCase(SELF_SEAT_INCLUDED, pinia, (chart) => {
      chart.shensha.hits.find((hit) => hit.code === 'jiangxing')!.position = 'hour';
    });
    expect(selfSeatLine(scope)).toBe(`${NOT_COUNTED}將星（年柱）`);
  });
});

describe('shensha notes below the table (T359 / FR-092, FR-074; US4 #16; ui-content §11)', () => {
  const NOTES = '[data-testid="shensha-notes"]';

  let pinia: Pinia;

  beforeEach(() => {
    pinia = createPinia();
    setActivePinia(pinia);
  });

  function pillarNotes(scope: Scope) {
    return must(section(scope, 'pillars-title'), '[data-testid="pillar-notes"]');
  }

  it('come after the self-seat line and before the 空亡 line', () => {
    const notes = pillarNotes(mountCase(COMPLETE, pinia).scope);
    const block = must(notes, NOTES);
    expectBefore(must(notes, '[data-testid="self-seat-line"]'), block);
    expectBefore(block, notes.findAll('.foot').at(-1)!);
    expectText(notes.findAll('.foot').at(-1)!, '空亡');
    expect(must(block, 'h3').text()).toBe('這張命盤的神煞說明');
  });

  it('appear and disappear together with the detail rows', async () => {
    const { scope } = mountCase(COMPLETE, pinia);
    const notes = pillarNotes(scope);
    must(notes, NOTES);
    const button = must(section(scope, 'pillars-title'), 'button[aria-expanded]');
    expect((notes.element as HTMLElement).style.display).toBe('none');
    await button.trigger('click');
    expect((notes.element as HTMLElement).style.display).toBe('');
  });

  it('are left out when the chart has no shensha at all', () => {
    must(pillarNotes(mountCase(COMPLETE, pinia).scope), NOTES);
    const { scope } = mountCase(COMPLETE, pinia, (chart) => {
      chart.shensha.hits = [];
      chart.shensha.self_seat_flags = [];
    });
    expect(pillarNotes(scope).find(NOTES).exists()).toBe(false);
  });

  it('list the same shensha as the row and the self-seat line above them', () => {
    for (const testCase of [COMPLETE, HOUR_UNKNOWN, AFTER_LICHUN, SELF_SEAT_INCLUDED]) {
      const { chart, scope } = mountCase(testCase, pinia);
      const notes = pillarNotes(scope);
      const codes = [...chart.shensha.hits, ...chart.shensha.self_seat_flags].map(
        ({ code }) => code,
      );
      expect(must(notes, NOTES).findAll('details'), testCase.title).toHaveLength(
        new Set(codes).size,
      );
    }
  });
});
