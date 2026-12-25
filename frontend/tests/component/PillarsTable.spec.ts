/**
 * Component tests for PillarsTable (tasks T114; FR-055, FR-058, FR-067, FR-068; SC-015; US4 #1).
 *
 * Test data provenance:
 * - bazi-18-1-default.json: BaZi material v2.4.6 §18.1 benchmark case (庚午 辛巳 庚辰 辛巳).
 * - bazi-late-zi-2024-02-10.json: synthetic late-zi case with month pillar hitting void (寅、卯空亡).
 *
 * T211 (FR-058, FR-065, FR-074; US9 #6; contracts/ui-simplified-page.md §3): shensha row and the
 * dayun and liunian columns, mounted through ChartView. Shensha expectations are the §18.1 lists of
 * the material (core, extended and tongzi_sha).
 */
import { mount } from '@vue/test-utils';
import { createPinia, setActivePinia, type Pinia } from 'pinia';
import { beforeEach, describe, expect, it } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import PillarsTable from '../../src/components/bazi/PillarsTable.vue';
import defaultFixtureJson from '../fixtures/bazi-18-1-default.json';
import lateZiFixtureJson from '../fixtures/bazi-late-zi-2024-02-10.json';
import {
  COMPLETE,
  HOUR_UNKNOWN,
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
  squash,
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
    expect(rowHeaders).toEqual(['十神', '天干', '地支', '藏干', '長生', '納音', '空亡']);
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
      expect(el.text()).toMatch(/[木火土金水]/);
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
    const voidRow = rows.find((r) => r.find('th[scope="row"]').text().trim() === '空亡')!;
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
    const { scope } = mountCase(COMPLETE, pinia);
    const [year, month, day, hour] = shenshaCells(scope);
    expect(year).toBe('月德貴人');
    expect(month).toBe('劫煞亡神天德貴人');
    expect(day).toBe('國印貴人寡宿月德貴人（日上見）天醫魁罡');
    expect(hour).toBe('劫煞亡神天德貴人');
  });

  it('puts extended hits on their own line labelled 擴充, each name once', () => {
    const wrapper = mountChart(loadFixture('bazi-18-1-extended-tongzi'), pinia);
    const [year, month, day, hour] = shenshaCells(wrapper);
    expect(year).toBe('月德貴人');
    expect(month).toBe('劫煞亡神天德貴人擴充學堂');
    expect(day).toBe('國印貴人寡宿月德貴人（日上見）天醫魁罡擴充十惡大敗流霞弔客童子煞');
    expect(hour).toBe('劫煞亡神天德貴人擴充學堂童子煞');
    const lines = pillarCells(wrapper, '神煞')[2]!.findAll('[data-shensha-set]');
    expect(lines.map((line) => line.attributes('data-shensha-set'))).toEqual(['core', 'extended']);
    expect(lines[1]!.classes()).toEqual(lines[0]!.classes());
  });

  it('keeps self-seat flags out of the row and lists them below the table', () => {
    const pillars = section(mountCase(COMPLETE, pinia).scope, 'pillars-title');
    for (const cell of pillarCells(mountCase(COMPLETE, pinia).scope, '神煞')) {
      expectNoText(cell, '華蓋');
      expectNoText(cell, '將星');
    }
    const line = must(pillars, '[data-testid="self-seat-line"]');
    expect(squash(line.text())).toBe('自坐（不算命中）：華蓋（日柱）、將星（年柱）');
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

  function headers(scope: Scope): string[] {
    return section(scope, 'pillars-title')
      .findAll('thead th')
      .map((header) => header.text());
  }

  it('adds both columns after the four pillars by default; the switch hides and restores them', async () => {
    const { scope } = mountCase(COMPLETE, pinia);
    expect(headers(scope)).toEqual(['項目', '年柱', '月柱', '日柱', '時柱', '大運', '流年']);
    const toggle = must(section(scope, 'pillars-title'), 'input[type="checkbox"]');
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
    for (const heading of ['長生', '納音', '空亡', '神煞']) {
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
