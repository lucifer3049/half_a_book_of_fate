/**
 * Component tests for FiveElementDistribution (tasks T114; FR-015, FR-055, FR-058, FR-067; SC-015; US4 #1).
 *
 * Test data provenance:
 * - bazi-18-1-default.json: BaZi material v2.4.6 §12.2 / §18.1 benchmark case
 *   (木 5 / 4.2%, 火 35 / 29.7%, 土 22.5 / 19.1%, 金 52.5 / 44.5%, 水 3 / 2.5%, total 118).
 *
 * T272 (FR-080; US10 #4; contracts/ui-content.md §5): the state of each element in the birth month.
 * 1988-04-25 is copied from quickstart §5.7; 巳月 is 火旺、土相、木休、水囚、金死 (material §2.3).
 *
 * T324 (FR-091; US4 #14; contracts/ui-content.md §10): the element of the day master is marked 日主
 * (庚 is 金, 己 is 土), and one fixed sentence says that a share is neither good nor bad.
 */
import { mount } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import { describe, expect, it } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import FiveElementDistribution from '../../src/components/bazi/FiveElementDistribution.vue';
import defaultFixtureJson from '../fixtures/bazi-18-1-default.json';
import {
  COMPLETE,
  DAY_UNDETERMINED,
  DIGEST_CASE,
  expectBefore,
  expectNoText,
  expectText,
  mountCase,
  must,
  section,
  squash,
  type BaziChart,
  type ChartCase,
} from './us5-support';

type BaziChartResponse = components['schemas']['BaziChartResponse'];

const defaultFixture = defaultFixtureJson as unknown as BaziChartResponse;
const defaultChart = defaultFixture.chart!;

// Literal expected values from bazi-18-1-default.json (US2 #4 / §12.2)
const EXPECTED_ELEMENTS: readonly {
  name: string;
  colorClass: string;
  score: string;
  percent: string;
}[] = [
  { name: '木', colorClass: 'e0', score: '5', percent: '4.2%' },
  { name: '火', colorClass: 'e1', score: '35', percent: '29.7%' },
  { name: '土', colorClass: 'e2', score: '22.5', percent: '19.1%' },
  { name: '金', colorClass: 'e3', score: '52.5', percent: '44.5%' },
  { name: '水', colorClass: 'e4', score: '3', percent: '2.5%' },
];

/** The section in a whole chart. */
function elementsOf(testCase: ChartCase = DIGEST_CASE, edit?: (chart: BaziChart) => void) {
  const pinia = createPinia();
  setActivePinia(pinia);
  return section(mountCase(testCase, pinia, edit).scope, 'five-elements-title');
}

describe('FiveElementDistribution (T114 / FR-015, FR-055, FR-058, FR-067)', () => {
  it('labels itself as 量化輔助 and renders all five element scores and percentages from §18.1 fixture', () => {
    const wrapper = mount(FiveElementDistribution, {
      props: {
        distribution: defaultChart.five_element_distribution,
      },
    });

    const text = wrapper.text();
    expect(text).toContain('五行分佈');
    expect(text).toContain('量化輔助');
    expect(text).toContain('118');
    expect(text).toContain('1.5');

    const items = wrapper.findAll('ul.bars li');
    expect(items).toHaveLength(5);

    EXPECTED_ELEMENTS.forEach((expected, index) => {
      const item = items[index]!;
      const tag = item.find('.tag');
      expect(tag.classes()).toContain(expected.colorClass);
      expect(tag.text().trim()).toBe(expected.name);

      const fill = item.find('.fill');
      expect(fill.classes()).toContain(expected.colorClass);
      expect(fill.attributes('style')).toContain(`width: ${expected.percent}`);

      const itemText = item.text();
      expect(itemText).toContain(expected.score);
      expect(itemText).toContain(expected.percent);
    });
  });

  it('does not calculate totals or percentages and renders modified backend values verbatim', () => {
    const cloned = structuredClone(defaultChart.five_element_distribution);
    cloned.total = 999;
    cloned.elements[0]!.score = 77.5;
    cloned.elements[0]!.percent = 77.7;

    const wrapper = mount(FiveElementDistribution, {
      props: {
        distribution: cloned,
      },
    });

    const text = wrapper.text();
    expect(text).toContain('999');
    const firstItem = wrapper.findAll('ul.bars li')[0]!;
    expect(firstItem.text()).toContain('77.5');
    expect(firstItem.text()).toContain('77.7%');
    expect(firstItem.find('.fill').attributes('style')).toContain('width: 77.7%');
  });

  it('contains no strength, useful-god, or judgment labels', () => {
    const wrapper = mount(FiveElementDistribution, {
      props: {
        distribution: defaultChart.five_element_distribution,
      },
    });

    const text = wrapper.text();
    for (const forbidden of ['日主強弱', '旺衰', '用神', '喜神', '忌神', '喜忌', '吉凶']) {
      expect(text).not.toContain(forbidden);
    }
  });
});

describe('state of the elements in the birth month (T272 / FR-080; US10 #4)', () => {
  it.each([
    { testCase: DIGEST_CASE, line: '辰月：土旺、金相、火休、木囚、水死' },
    {
      testCase: { title: '§18.1', fixture: 'bazi-18-1-default', condition: null },
      line: '巳月：火旺、土相、木休、水囚、金死',
    },
  ])('$testCase.title: $line', ({ testCase, line }) => {
    const elements = elementsOf(testCase);
    const states = must(elements, '[data-testid="seasonal-states"]');
    expect(squash(states.text())).toBe(line);
    expectBefore(must(elements, 'ul.bars'), states);
  });

  it('explains the words in one fixed note', () => {
    expectText(
      elementsOf(),
      '古書用這五個字排出五行在出生月份的次序，只看月份，不看整張命盤。辰、未、戌、丑月整月算土旺，是現代常見做法。',
    );
  });

  it('shows the states as text only: no bar, score, colour class or strength word', () => {
    const elements = elementsOf();
    const states = must(elements, '[data-testid="seasonal-states"]');
    expect(
      states.findAll('.fill, .track, [style], .e0, .e1, .e2, .e3, .e4, meter, progress'),
    ).toHaveLength(0);
    expect(states.text()).not.toMatch(/\d/);
    for (const word of ['強', '弱', '得令']) expectNoText(elements, word);
  });

  it('writes the reason when the month pillar is undetermined', () => {
    const elements = elementsOf(DIGEST_CASE, (chart) => {
      chart.pillars.month = null;
      chart.seasonal_states = null;
      chart.undetermined_fields.push({
        path: '/seasonal_states',
        reason: 'JIE_UNDETERMINED',
        upstream_code: 'HOUR_UNKNOWN',
      });
    });
    expectText(must(elements, '[data-undetermined="/seasonal_states"]'), '無法判定（時辰不詳）');
    expectNoText(elements, '古書');
  });
});

describe('day master mark and the note on the shares (T324 / FR-091; US4 #14)', () => {
  /** The text of each row: element, mark, score and share. */
  function rowsOf(testCase: ChartCase): string[] {
    return elementsOf(testCase)
      .findAll('ul.bars li')
      .map((row) => squash(row.text()));
  }

  it('marks 金 for the day master 庚, and no other element', () => {
    expect(rowsOf(COMPLETE)).toEqual([
      '木5（4.2%）',
      '火35（29.7%）',
      '土22.5（19.1%）',
      '金日主52.5（44.5%）',
      '水3（2.5%）',
    ]);
  });

  it('marks 土 for the day master 己, and no other element', () => {
    const rows = rowsOf({
      title: '日主己土',
      fixture: 'bazi-fr058-absent-ten-gods',
      condition: null,
    });
    expect(rows).toHaveLength(5);
    const marked = rows.filter((row) => row.includes('日主'));
    expect(marked).toHaveLength(1);
    expect(marked[0]).toMatch(/^土日主/);
  });

  it('marks nothing when the day master is undetermined', () => {
    const rows = rowsOf(DAY_UNDETERMINED);
    expect(rows).toHaveLength(5);
    expect(rows.filter((row) => row.includes('日主'))).toEqual([]);
  });

  it('says once, right after the total, that a share is neither good nor bad', () => {
    const parts = squash(elementsOf(COMPLETE).text()).split(
      squash('這只是盤面組成的比例。某一行偏少或是 0，不代表好壞，也不表示需要補。'),
    );
    expect(parts).toHaveLength(2);
    expect(parts[0]).toMatch(/總分118.*再乘1\.5。$/);
    expect(parts[1]).toMatch(/^巳月：火旺/);
  });
});
