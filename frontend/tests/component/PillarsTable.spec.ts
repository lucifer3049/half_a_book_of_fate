/**
 * Component tests for PillarsTable (tasks T114; FR-055, FR-058, FR-067, FR-068; SC-015; US4 #1).
 *
 * Test data provenance:
 * - bazi-18-1-default.json: BaZi material v2.4.6 §18.1 benchmark case (庚午 辛巳 庚辰 辛巳).
 * - bazi-late-zi-2024-02-10.json: synthetic late-zi case with month pillar hitting void (寅、卯空亡).
 */
import { mount } from '@vue/test-utils';
import { describe, expect, it } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import PillarsTable from '../../src/components/bazi/PillarsTable.vue';
import defaultFixtureJson from '../fixtures/bazi-18-1-default.json';
import lateZiFixtureJson from '../fixtures/bazi-late-zi-2024-02-10.json';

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
