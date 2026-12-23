/**
 * Component tests for RelationsList (tasks T115; FR-055, FR-058; SC-015; US2 #2, #5-#8; US4 #1).
 *
 * Test data provenance:
 * - bazi-18-1-default.json: BaZi material v2.4.6 §18.1 (only one NATAL_FUYIN month-hour, no general relations).
 * - bazi-late-zi-2024-02-10.json: synthetic late-zi chart with BRANCH_MU_HALF_HARMONY, BRANCH_HARM, BRANCH_PUNISHMENT_PAIR.
 * - Synthetic arch-harmony and branch-fuyin items: typed per schema.gen.ts to verify separate display.
 */
import { mount } from '@vue/test-utils';
import { describe, expect, it } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import RelationsList from '../../src/components/bazi/RelationsList.vue';
import defaultFixtureJson from '../fixtures/bazi-18-1-default.json';
import lateZiFixtureJson from '../fixtures/bazi-late-zi-2024-02-10.json';

type BaziChartResponse = components['schemas']['BaziChartResponse'];

const defaultFixture = defaultFixtureJson as unknown as BaziChartResponse;
const defaultChart = defaultFixture.chart!;
const lateZiFixture = lateZiFixtureJson as unknown as BaziChartResponse;
const lateZiChart = lateZiFixture.chart!;

describe('RelationsList (T115 / FR-058)', () => {
  it('separates natal fuyin from general relations on §18.1 fixture', () => {
    const wrapper = mount(RelationsList, {
      props: {
        relations: defaultChart.relations,
        fuyinMarks: defaultChart.fuyin_marks,
      },
    });

    const generalSection = wrapper.find('[data-relations-general]');
    const fuyinSection = wrapper.find('[data-relations-fuyin]');
    expect(generalSection.exists()).toBe(true);
    expect(fuyinSection.exists()).toBe(true);

    // §18.1 has no general relations and 1 NATAL_FUYIN (month-hour)
    expect(generalSection.text()).toContain('無一般干支關係');
    expect(generalSection.text()).not.toContain('原局伏吟');

    expect(fuyinSection.text()).toContain('原局伏吟');
    expect(fuyinSection.text()).toContain('月柱');
    expect(fuyinSection.text()).toContain('時柱');
  });

  it('renders general relations with members, adjacency, transform candidate, and fixed status from 2024-02-10 fixture', () => {
    const wrapper = mount(RelationsList, {
      props: {
        relations: lateZiChart.relations,
        fuyinMarks: lateZiChart.fuyin_marks,
      },
    });

    const generalItems = wrapper.findAll('[data-relations-general] [data-relation-item]');
    expect(generalItems).toHaveLength(3);

    // 1. BRANCH_MU_HALF_HARMONY: year 辰, hour 子, non-adjacent, candidate 水, status NOT_DETERMINED_IN_THIS_RULE_VERSION
    const first = generalItems[0]!.text();
    expect(first).toContain('墓半合');
    expect(first).toContain('年柱');
    expect(first).toContain('辰');
    expect(first).toContain('時柱');
    expect(first).toContain('子');
    expect(first).toContain('非相鄰');
    expect(first).toContain('水');
    expect(first).toContain('本規則版本不判定是否成化');

    // 2. BRANCH_HARM: month 寅, day 巳, adjacent
    const second = generalItems[1]!.text();
    expect(second).toContain('六害');
    expect(second).toContain('月柱');
    expect(second).toContain('寅');
    expect(second).toContain('日柱');
    expect(second).toContain('巳');
    expect(second).toContain('相鄰');

    // 3. BRANCH_PUNISHMENT_PAIR: month 寅, day 巳, adjacent
    const third = generalItems[2]!.text();
    expect(third).toContain('三刑（兩兩）');
    expect(third).toContain('月柱');
    expect(third).toContain('寅');
    expect(third).toContain('日柱');
    expect(third).toContain('巳');
    expect(third).toContain('相鄰');

    const fuyinSection = wrapper.find('[data-relations-fuyin]');
    expect(fuyinSection.text()).toContain('無伏吟');
  });

  it('displays arch harmony virtual branch and branch fuyin in their respective sections without judgment grades', () => {
    const relations: components['schemas']['RelationsResult'] = {
      basis_positions: ['year', 'month', 'day', 'hour'],
      items: [
        {
          type: 'BRANCH_ARCH_HARMONY',
          members: [
            { position: 'year', kind: 'branch', value: 8 },
            { position: 'day', kind: 'branch', value: 4 },
          ],
          is_adjacent: false,
          adjacency_pairs: [],
          transform_element_candidate: 4,
          transformation_status: 'NOT_DETERMINED_IN_THIS_RULE_VERSION',
          virtual_branch: 0,
          rule_code: 'REL_BRANCH_ARCH_HARMONY',
        },
      ],
    };
    const fuyinMarks: components['schemas']['FuyinMark'][] = [
      {
        type: 'BRANCH_FUYIN',
        positions: ['year', 'hour'],
        rule_code: 'FUYIN_BRANCH',
      },
    ];

    const wrapper = mount(RelationsList, {
      props: { relations, fuyinMarks },
    });

    const generalText = wrapper.find('[data-relations-general]').text();
    expect(generalText).toContain('拱合');
    expect(generalText).toContain('申');
    expect(generalText).toContain('辰');
    expect(generalText).toContain('虛拱');
    expect(generalText).toContain('子');
    expect(generalText).toContain('本規則版本不判定是否成化');

    const fuyinText = wrapper.find('[data-relations-fuyin]').text();
    expect(fuyinText).toContain('支伏吟');
    expect(fuyinText).toContain('年柱');
    expect(fuyinText).toContain('時柱');

    const fullText = wrapper.text();
    for (const forbidden of ['真化', '假化', '合絆', '吉凶', '用神', '喜忌']) {
      expect(fullText).not.toContain(forbidden);
    }
  });
});
