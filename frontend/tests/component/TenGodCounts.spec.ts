/**
 * Component tests for TenGodCounts (tasks T114; FR-055, FR-058, FR-067; SC-015; US4 #1).
 *
 * Test data provenance:
 * - bazi-18-1-default.json: BaZi material v2.4.6 §18.1 benchmark case (US2 #3 ten-god counts).
 * - bazi-fr058-absent-ten-gods.json: 壬午 癸卯 己丑 壬申. Day stem 己: 正官 is 甲 and 正印 is 丙; neither is
 *   a stem of the chart nor hidden in 午(丁己)、卯(乙)、丑(己癸辛)、申(庚壬戊).
 *
 * T212 (FR-058, FR-074): the transparent and hidden status is a table of its own inside 進階資料.
 */
import { mount } from '@vue/test-utils';
import { describe, expect, it } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import TenGodCounts from '../../src/components/bazi/TenGodCounts.vue';
import TenGodStatusTable from '../../src/components/bazi/TenGodStatusTable.vue';
import absentFixtureJson from '../fixtures/bazi-fr058-absent-ten-gods.json';
import defaultFixtureJson from '../fixtures/bazi-18-1-default.json';

type BaziChartResponse = components['schemas']['BaziChartResponse'];

const defaultFixture = defaultFixtureJson as unknown as BaziChartResponse;
const defaultChart = defaultFixture.chart!;
const absentChart = (absentFixtureJson as unknown as BaziChartResponse).chart!;

// Literal expected values copied from bazi-18-1-default.json (US2 #3)
const EXPECTED_ROWS: readonly {
  name: string;
  weighted: string;
  count: string;
  statusFragment: string;
}[] = [
  { name: '比肩', weighted: '2.0', count: '3', statusFragment: '年柱' },
  { name: '劫財', weighted: '2.0', count: '2', statusFragment: '月柱' },
  { name: '食神', weighted: '0.0', count: '0', statusFragment: '沒有出現' },
  { name: '傷官', weighted: '0.3', count: '1', statusFragment: '藏而不透' },
  { name: '偏財', weighted: '0.0', count: '0', statusFragment: '沒有出現' },
  { name: '正財', weighted: '0.5', count: '1', statusFragment: '藏而不透' },
  { name: '七殺', weighted: '2.0', count: '2', statusFragment: '藏而不透' },
  { name: '正官', weighted: '1.0', count: '1', statusFragment: '藏而不透' },
  { name: '偏印', weighted: '1.6', count: '3', statusFragment: '藏而不透' },
  { name: '正印', weighted: '0.5', count: '1', statusFragment: '藏而不透' },
];

describe('TenGodCounts (T114 / FR-055, FR-058, FR-067)', () => {
  it('renders separate columns for weighted and unweighted counts with accessible table headers', () => {
    const wrapper = mount(TenGodCounts, {
      props: {
        tenGodCounts: defaultChart.ten_god_counts,
      },
    });

    expect(wrapper.find('.table-scroll').exists()).toBe(true);
    const colHeaders = wrapper.findAll('thead th[scope="col"]').map((th) => th.text().trim());
    expect(colHeaders).toEqual(['十神', '加權', '次數']);

    const rows = wrapper.findAll('tbody tr');
    expect(rows).toHaveLength(10);

    EXPECTED_ROWS.forEach((expected, index) => {
      const row = rows[index]!;
      expect(row.find('th[scope="row"]').text().trim()).toBe(expected.name);
      const cells = row.findAll('td').map((td) => td.text().replace(/\s+/g, ' ').trim());
      expect(cells[0]).toBe(expected.weighted);
      expect(cells[1]).toContain(expected.count);
      if (expected.count === '0') expect(cells[1]).toContain('沒有出現');
    });
  });

  it('lists the status of every ten god in its own table (T212 / FR-074)', () => {
    const wrapper = mount(TenGodStatusTable, {
      props: { tenGodCounts: defaultChart.ten_god_counts },
    });
    const colHeaders = wrapper.findAll('thead th[scope="col"]').map((th) => th.text().trim());
    expect(colHeaders).toEqual(['十神', '狀態']);
    const rows = wrapper.findAll('tbody tr');
    expect(rows).toHaveLength(10);
    EXPECTED_ROWS.forEach((expected, index) => {
      expect(rows[index]!.find('th[scope="row"]').text().trim()).toBe(expected.name);
      expect(rows[index]!.find('td').text()).toContain(expected.statusFragment);
    });
  });

  it('writes 沒有出現, never 藏而不透, when a ten god is absent (T212 / FR-058)', () => {
    const wrapper = mount(TenGodStatusTable, {
      props: { tenGodCounts: absentChart.ten_god_counts },
    });
    const statusOf = (name: string): string => {
      const row = wrapper.findAll('tbody tr').find((item) => item.find('th').text() === name);
      expect(row, name).toBeDefined();
      return row!.find('td').text();
    };
    expect(statusOf('正官')).toBe('沒有出現');
    expect(statusOf('正印')).toBe('沒有出現');
    expect(statusOf('七殺')).toBe('藏而不透');
  });

  it('displays floating status and backend values verbatim without recalculation', () => {
    const cloned = structuredClone(defaultChart.ten_god_counts!);
    cloned.items[0]!.weighted = 9.9;
    cloned.items[0]!.count = 8;
    cloned.items[0]!.is_floating = true;
    cloned.items[0]!.is_hidden_only = false;

    const wrapper = mount(TenGodCounts, {
      props: {
        tenGodCounts: cloned,
      },
    });

    const firstRow = wrapper.findAll('tbody tr')[0]!;
    const cells = firstRow.findAll('td').map((td) => td.text().replace(/\s+/g, ' ').trim());
    expect(cells[0]).toBe('9.9');
    expect(cells[1]).toBe('8');
    const status = mount(TenGodStatusTable, { props: { tenGodCounts: cloned } });
    expect(status.findAll('tbody tr')).toHaveLength(10);
    expect(status.findAll('tbody tr')[0]!.find('td').text()).toContain('虛浮');
  });

  it('contains no judgment-layer terms', () => {
    const wrapper = mount(TenGodCounts, {
      props: {
        tenGodCounts: defaultChart.ten_god_counts,
      },
    });

    const text = wrapper.text();
    for (const forbidden of ['日主強弱', '用神', '喜神', '忌神', '喜忌', '吉凶']) {
      expect(text).not.toContain(forbidden);
    }
  });
});
