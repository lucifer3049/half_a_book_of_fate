/**
 * Component tests for FiveElementDistribution (tasks T114; FR-015, FR-055, FR-058, FR-067; SC-015; US4 #1).
 *
 * Test data provenance:
 * - bazi-18-1-default.json: BaZi material v2.4.6 §12.2 / §18.1 benchmark case
 *   (木 5 / 4.2%, 火 35 / 29.7%, 土 22.5 / 19.1%, 金 52.5 / 44.5%, 水 3 / 2.5%, total 118).
 */
import { mount } from '@vue/test-utils';
import { describe, expect, it } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import FiveElementDistribution from '../../src/components/bazi/FiveElementDistribution.vue';
import defaultFixtureJson from '../fixtures/bazi-18-1-default.json';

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
