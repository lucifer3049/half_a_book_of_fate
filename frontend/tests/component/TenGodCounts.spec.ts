/**
 * Component tests for TenGodCounts (tasks T114; FR-055, FR-058, FR-067; SC-015; US4 #1).
 *
 * Test data provenance:
 * - bazi-18-1-default.json: BaZi material v2.4.6 §18.1 benchmark case (US2 #3 ten-god counts).
 * - bazi-fr058-absent-ten-gods.json: 壬午 癸卯 己丑 壬申. Day stem 己: 正官 is 甲 and 正印 is 丙; neither is
 *   a stem of the chart nor hidden in 午(丁己)、卯(乙)、丑(己癸辛)、申(庚壬戊).
 *
 * T212 (FR-058, FR-074): the transparent and hidden status is a table of its own inside 進階資料.
 *
 * T324 (FR-091; US4 #14; contracts/ui-content.md §10): rows of absent ten gods carry the class
 * `is-absent` (the real colour is checked in E2E), and the status table lists the roots. Roots of
 * 庚午 辛巳 庚辰 辛巳, read by hand from the hidden stems 午(丁己)、巳(丙庚戊)、辰(戊乙癸): 金 is 庚 in
 * both 巳, 水 is 癸 in 辰, 木 is 乙 in 辰, 火 is 丁 in 午 and 丙 in both 巳, 土 is in all four.
 */
import { mount } from '@vue/test-utils';
import { describe, expect, it } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import TenGodCounts from '../../src/components/bazi/TenGodCounts.vue';
import TenGodStatusTable from '../../src/components/bazi/TenGodStatusTable.vue';
import absentFixtureJson from '../fixtures/bazi-fr058-absent-ten-gods.json';
import defaultFixtureJson from '../fixtures/bazi-18-1-default.json';
import { HOUR_UNKNOWN, loadFixture, squash } from './us5-support';

type BaziChartResponse = components['schemas']['BaziChartResponse'];
type TenGodCountsData = components['schemas']['TenGodCounts'];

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
      expect(cells[1]).toBe(expected.count === '0' ? '0沒有出現' : expected.count);
    });
  });

  it('lists the status of every ten god in its own table (T212 / FR-074)', () => {
    const wrapper = mount(TenGodStatusTable, {
      props: { tenGodCounts: defaultChart.ten_god_counts },
    });
    const colHeaders = wrapper.findAll('thead th[scope="col"]').map((th) => th.text().trim());
    expect(colHeaders).toEqual(['十神', '狀態', '通根']);
    const rows = wrapper.findAll('tbody tr');
    expect(rows).toHaveLength(10);
    EXPECTED_ROWS.forEach((expected, index) => {
      expect(rows[index]!.find('th[scope="row"]').text().trim()).toBe(expected.name);
      expect(rows[index]!.find('td').text()).toContain(expected.statusFragment);
    });
  });

  it('puts the status table in a scroll region that the keyboard can reach (QA20-002 / FR-067)', () => {
    const region = mount(TenGodStatusTable, {
      props: { tenGodCounts: defaultChart.ten_god_counts },
    }).get('.table-scroll');
    expect(region.find('table').exists()).toBe(true);
    expect(region.attributes()).toMatchObject({
      role: 'region',
      tabindex: '0',
      'aria-label': '十神透藏狀態表（可水平捲動）',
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

describe('absent ten gods and the roots of the others (T324 / FR-091; US4 #14)', () => {
  /** Name and roots of every ten god in the status table. */
  function rootsShown(tenGodCounts: TenGodCountsData): string[][] {
    return mount(TenGodStatusTable, { props: { tenGodCounts } })
      .findAll('tbody tr')
      .map((row) => [row.find('th').text(), squash(row.findAll('td')[1]?.text() ?? '')]);
  }

  it.each([
    {
      chart: defaultChart,
      day: '庚辰',
      absent: ['食神0.00沒有出現', '偏財0.00沒有出現'],
    },
    {
      chart: absentChart,
      day: '己丑',
      absent: ['正官0.00沒有出現', '正印0.00沒有出現'],
    },
  ])('mutes only the rows of the absent ten gods, day pillar $day', ({ chart, absent }) => {
    const rows = mount(TenGodCounts, {
      props: { tenGodCounts: chart.ten_god_counts },
    }).findAll('tbody tr');
    expect(rows).toHaveLength(10);
    const muted = rows.filter((row) => row.classes('is-absent'));
    expect(muted.map((row) => squash(row.text()))).toEqual(absent);
  });

  it('lists every root with its pillar, hidden stem and qi, and none for an absent ten god', () => {
    const counts = defaultChart.ten_god_counts!;
    // The backend gives roots by element, so 食神 and 偏財 have some although they are absent.
    for (const tenGod of ['shishen', 'piancai']) {
      expect(counts.items.find((item) => item.ten_god === tenGod)?.roots).toHaveLength(1);
    }
    expect(rootsShown(counts)).toEqual([
      ['比肩', '月支庚・中氣、時支庚・中氣'],
      ['劫財', '月支庚・中氣、時支庚・中氣'],
      ['食神', '—'],
      ['傷官', '日支癸・餘氣'],
      ['偏財', '—'],
      ['正財', '日支乙・中氣'],
      ['七殺', '年支丁・本氣、月支丙・本氣、時支丙・本氣'],
      ['正官', '年支丁・本氣、月支丙・本氣、時支丙・本氣'],
      ['偏印', '年支己・中氣、月支戊・餘氣、日支戊・本氣、時支戊・餘氣'],
      ['正印', '年支己・中氣、月支戊・餘氣、日支戊・本氣、時支戊・餘氣'],
    ]);
  });

  it('names the dash of an absent ten god 不列 for screen readers', () => {
    const table = mount(TenGodStatusTable, {
      props: { tenGodCounts: defaultChart.ten_god_counts },
    });
    const dashes = table.findAll('[aria-label="不列"]');
    expect(dashes.map((dash) => dash.text())).toEqual(['—', '—']);
  });

  it('writes the only stem of 卯 as 專氣（本氣）', () => {
    const roots = Object.fromEntries(rootsShown(absentChart.ten_god_counts!));
    expect(roots['七殺']).toBe('月支乙・專氣（本氣）');
  });

  it('writes 無 for a ten god that appears without a root', () => {
    const edited = structuredClone(defaultChart.ten_god_counts!);
    edited.items[0]!.roots = [];
    expect(rootsShown(edited)[0]).toEqual(['比肩', '無']);
  });

  it('writes 無 for the floating 偏印 and a dash for the absent 正印, both without a root', () => {
    // 丙子 甲午 丙戌: 甲 is the month stem, and 子(癸)、午(丁己)、戌(戊辛丁) hold no 木.
    const counts = loadFixture(HOUR_UNKNOWN.fixture).chart!.ten_god_counts!;
    expect(rootsShown(counts).slice(-2)).toEqual([
      ['偏印', '無'],
      ['正印', '—'],
    ]);
  });
});
