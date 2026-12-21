/**
 * Component tests for TenGodCounts (tasks T114; FR-055, FR-058, FR-067; SC-015; US4 #1).
 *
 * Test data provenance:
 * - bazi-18-1-default.json: BaZi material v2.4.6 §18.1 benchmark case (US2 #3 ten-god counts).
 */
import { mount } from '@vue/test-utils';
import { describe, expect, it } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import TenGodCounts from '../../src/components/bazi/TenGodCounts.vue';
import defaultFixtureJson from '../fixtures/bazi-18-1-default.json';

type BaziChartResponse = components['schemas']['BaziChartResponse'];

const defaultFixture = defaultFixtureJson as unknown as BaziChartResponse;
const defaultChart = defaultFixture.chart!;

// Literal expected values copied from bazi-18-1-default.json (US2 #3)
const EXPECTED_ROWS: readonly {
  name: string;
  weighted: string;
  count: string;
  statusFragment: string;
}[] = [
  { name: '比肩', weighted: '2.0', count: '3', statusFragment: '年柱' },
  { name: '劫財', weighted: '2.0', count: '2', statusFragment: '月柱' },
  { name: '食神', weighted: '0.0', count: '0', statusFragment: '藏而不透' },
  { name: '傷官', weighted: '0.3', count: '1', statusFragment: '藏而不透' },
  { name: '偏財', weighted: '0.0', count: '0', statusFragment: '藏而不透' },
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
    expect(colHeaders).toEqual(['十神', '加權', '次數', '狀態']);

    const rows = wrapper.findAll('tbody tr');
    expect(rows).toHaveLength(10);

    EXPECTED_ROWS.forEach((expected, index) => {
      const row = rows[index]!;
      expect(row.find('th[scope="row"]').text().trim()).toBe(expected.name);
      const cells = row.findAll('td').map((td) => td.text().replace(/\s+/g, ' ').trim());
      expect(cells[0]).toBe(expected.weighted);
      expect(cells[1]).toBe(expected.count);
      expect(cells[2]).toContain(expected.statusFragment);
    });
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
    expect(cells[2]).toContain('虛浮');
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
