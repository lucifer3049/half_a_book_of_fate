/**
 * Component tests for DayMasterRoots (tasks T114; FR-055, FR-058, FR-059, FR-067; SC-015; US4 #1).
 *
 * Test data provenance:
 * - bazi-18-1-default.json: BaZi material v2.4.6 §18.1 benchmark case (日主庚金，通根於月柱、時柱巳中庚).
 */
import { mount } from '@vue/test-utils';
import { describe, expect, it } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import DayMasterRoots from '../../src/components/bazi/DayMasterRoots.vue';
import defaultFixtureJson from '../fixtures/bazi-18-1-default.json';

type BaziChartResponse = components['schemas']['BaziChartResponse'];

const defaultFixture = defaultFixtureJson as unknown as BaziChartResponse;
const defaultChart = defaultFixture.chart!;

describe('DayMasterRoots (T114 / FR-058, FR-059)', () => {
  it('renders day master stem, element, yin-yang, and all roots from §18.1 fixture', () => {
    const wrapper = mount(DayMasterRoots, {
      props: {
        dayMaster: defaultChart.day_master,
        dayMasterRoots: defaultChart.day_master_roots,
      },
    });

    const text = wrapper.text();
    expect(text).toContain('日主與通根');
    expect(text).toContain('庚');
    expect(text).toContain('金');
    expect(text).toContain('陽');

    const rootItems = wrapper.findAll('[data-root-item]');
    expect(rootItems).toHaveLength(2);

    expect(rootItems[0]!.text()).toContain('月柱');
    expect(rootItems[0]!.text()).toContain('庚');
    expect(rootItems[0]!.text()).toContain('中氣');
    expect(rootItems[0]!.text()).toContain('0.5');
    expect(rootItems[0]!.text()).toContain('弱根');

    expect(rootItems[1]!.text()).toContain('時柱');
    expect(rootItems[1]!.text()).toContain('庚');
    expect(rootItems[1]!.text()).toContain('中氣');
    expect(rootItems[1]!.text()).toContain('0.5');
    expect(rootItems[1]!.text()).toContain('弱根');
  });

  it('pairs element color class with element text label', () => {
    const wrapper = mount(DayMasterRoots, {
      props: {
        dayMaster: defaultChart.day_master,
        dayMasterRoots: defaultChart.day_master_roots,
      },
    });

    const colored = wrapper.find('.e3');
    expect(colored.exists()).toBe(true);
    expect(colored.text()).toContain('金');
  });

  it('renders an empty-roots message when roots list is empty', () => {
    const clonedRoots = structuredClone(defaultChart.day_master_roots!);
    clonedRoots.roots = [];

    const wrapper = mount(DayMasterRoots, {
      props: {
        dayMaster: defaultChart.day_master,
        dayMasterRoots: clonedRoots,
      },
    });

    expect(wrapper.text()).toContain('無通根');
  });

  it('displays backend root weight and strength verbatim without calculation or strength judgments', () => {
    const clonedRoots = structuredClone(defaultChart.day_master_roots!);
    clonedRoots.roots = [
      {
        position: 'year',
        stem: 6,
        qi_position: 'benqi',
        weight: 0.9,
        strength: 'strong',
      },
    ];

    const wrapper = mount(DayMasterRoots, {
      props: {
        dayMaster: defaultChart.day_master,
        dayMasterRoots: clonedRoots,
      },
    });

    const text = wrapper.text();
    expect(text).toContain('年柱');
    expect(text).toContain('本氣');
    expect(text).toContain('0.9');
    expect(text).toContain('強根');

    for (const forbidden of ['日主強弱', '偏強', '偏弱', '身強', '身弱', '用神', '喜忌', '吉凶']) {
      expect(text).not.toContain(forbidden);
    }
  });
});
