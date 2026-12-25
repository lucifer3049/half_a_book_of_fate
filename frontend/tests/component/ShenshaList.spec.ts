/**
 * Component tests for ShenshaList (tasks T115; FR-058, FR-064, FR-065; SC-015, SC-021; US2 #1, #9-#10; US4 #11).
 *
 * Test data provenance:
 * - bazi-18-1-default.json: BaZi material v2.4.6 §18.1 core set (12 hit entries across 8 shensha + 2 self-seat flags).
 * - bazi-18-1-extended-tongzi.json: BaZi material v2.4.6 §18.1 extended set + tongzi_sha (12 core + 7 extended hits).
 */
import { mount } from '@vue/test-utils';
import { describe, expect, it } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import ShenshaList from '../../src/components/bazi/ShenshaList.vue';
import defaultFixtureJson from '../fixtures/bazi-18-1-default.json';
import extendedFixtureJson from '../fixtures/bazi-18-1-extended-tongzi.json';

type BaziChartResponse = components['schemas']['BaziChartResponse'];

const defaultFixture = defaultFixtureJson as unknown as BaziChartResponse;
const defaultChart = defaultFixture.chart!;
const extendedFixture = extendedFixtureJson as unknown as BaziChartResponse;
const extendedChart = extendedFixture.chart!;

const NEUTRAL_NOTE = '傳統象徵說法，僅供文化參考';

describe('ShenshaList (T115 / FR-058, FR-064, FR-065, SC-021)', () => {
  it('renders core shensha hits with source groups, day-stem hit, neutral notes, and separate self-seat flags on §18.1 default fixture', () => {
    const wrapper = mount(ShenshaList, {
      props: {
        shensha: defaultChart.shensha,
      },
    });

    const text = wrapper.text();
    expect(text).toContain('神煞');
    expect(text).toContain('傳統說法');

    const coreGroup = wrapper.find('[data-shensha-group="core"]');
    expect(coreGroup.exists()).toBe(true);
    expect(wrapper.find('[data-shensha-group="extended"]').exists()).toBe(false);

    const hitItems = coreGroup.findAll('[data-shensha-item]');
    expect(hitItems).toHaveLength(12);

    // Every hit item carries the fixed neutral note
    for (const item of hitItems) {
      expect(item.text()).toContain(NEUTRAL_NOTE);
    }

    const coreText = coreGroup.text();
    for (const name of [
      '國印貴人',
      '劫煞',
      '亡神',
      '寡宿',
      '天德貴人',
      '月德貴人',
      '天醫',
      '魁罡',
    ]) {
      expect(coreText).toContain(name);
    }

    // Source groups on jiesha (day_branch_group) and wangshen (year_branch_group)
    const jieshaItem = hitItems.find((item) => item.text().includes('劫煞'))!;
    expect(jieshaItem.text()).toContain('日支組');
    const wangshenItem = hitItems.find((item) => item.text().includes('亡神'))!;
    expect(wangshenItem.text()).toContain('年支組');

    // Day-stem hit marker on yuede_guiren (day pillar)
    const yuedeDayItem = hitItems.find(
      (item) => item.text().includes('月德貴人') && item.text().includes('日柱'),
    )!;
    expect(yuedeDayItem.text()).toContain('日上見');

    // Self-seat flags are clearly separated from hits and marked as non-hit flags
    const selfSeatSection = wrapper.find('[data-shensha-self-seat]');
    expect(selfSeatSection.exists()).toBe(true);
    expect(selfSeatSection.text()).toContain('神煞自坐旗標');
    expect(selfSeatSection.text()).toContain('非命中');

    const flagItems = selfSeatSection.findAll('[data-shensha-flag]');
    expect(flagItems).toHaveLength(2);
    expect(flagItems[0]!.text()).toContain('華蓋');
    expect(flagItems[0]!.text()).toContain('日柱');
    expect(flagItems[0]!.text()).toContain('日支組');
    expect(flagItems[0]!.text()).toContain(NEUTRAL_NOTE);

    expect(flagItems[1]!.text()).toContain('將星');
    expect(flagItems[1]!.text()).toContain('年柱');
    expect(flagItems[1]!.text()).toContain('年支組');
    expect(flagItems[1]!.text()).toContain(NEUTRAL_NOTE);

    // Self-seat flags must not appear inside the hits list
    expect(coreText).not.toContain('華蓋');
    expect(coreText).not.toContain('將星');
  });

  it('groups extended items separately, attaches neutral notes to every item, and marks tongzi_sha as 民間說法 (US4 #11)', () => {
    const wrapper = mount(ShenshaList, {
      props: {
        shensha: extendedChart.shensha,
      },
    });

    const coreGroup = wrapper.find('[data-shensha-group="core"]');
    const extendedGroup = wrapper.find('[data-shensha-group="extended"]');
    expect(coreGroup.exists()).toBe(true);
    expect(extendedGroup.exists()).toBe(true);

    const coreItems = coreGroup.findAll('[data-shensha-item]');
    const extendedItems = extendedGroup.findAll('[data-shensha-item]');
    expect(coreItems).toHaveLength(12);
    expect(extendedItems).toHaveLength(7);

    const extendedText = extendedGroup.text();
    for (const name of ['學堂', '十惡大敗', '流霞', '弔客', '童子煞']) {
      expect(extendedText).toContain(name);
    }

    // Method version on xuetang (ziping -> 子平本)
    const xuetangItem = extendedItems.find((item) => item.text().includes('學堂'))!;
    expect(xuetangItem.text()).toContain('子平本');

    // Every extended item carries the fixed neutral note
    for (const item of extendedItems) {
      expect(item.text()).toContain(NEUTRAL_NOTE);
    }

    // Tongzi sha carries 民間說法 note and both grounds on day pillar
    const tongziItems = extendedItems.filter((item) => item.text().includes('童子煞'));
    expect(tongziItems).toHaveLength(2);
    for (const item of tongziItems) {
      expect(item.text()).toContain('民間說法');
      expect(item.text()).toContain(NEUTRAL_NOTE);
    }
    const tongziDay = tongziItems.find((item) => item.text().includes('日柱'))!;
    expect(tongziDay.text()).toContain('以月令季節查');
    expect(tongziDay.text()).toContain('以年柱納音查');
  });

  it('renders extended items with identical classes, computed color, fontWeight, and no warning icons or alert colors (T115 / SC-021)', () => {
    const wrapper = mount(ShenshaList, {
      props: {
        shensha: extendedChart.shensha,
      },
      attachTo: document.body,
    });

    try {
      const coreItems = wrapper.findAll('[data-shensha-group="core"] [data-shensha-item]');
      const extendedItems = wrapper.findAll('[data-shensha-group="extended"] [data-shensha-item]');
      expect(coreItems.length).toBeGreaterThan(0);
      expect(extendedItems.length).toBeGreaterThan(0);

      const coreRef = coreItems[0]!;
      const coreRefClasses = [...coreRef.classes()].sort();
      const coreRefStyle = window.getComputedStyle(coreRef.element);

      const coreTitle = coreRef.find('[data-shensha-name]');
      const coreNote = coreRef.find('[data-shensha-note]');
      expect(coreTitle.exists()).toBe(true);
      expect(coreNote.exists()).toBe(true);
      const coreTitleClasses = [...coreTitle.classes()].sort();
      const coreTitleStyle = window.getComputedStyle(coreTitle.element);
      const coreNoteStyle = window.getComputedStyle(coreNote.element);

      for (const extItem of extendedItems) {
        // Identical class list
        expect([...extItem.classes()].sort()).toEqual(coreRefClasses);

        // Identical computed visual styles on card/row
        const extStyle = window.getComputedStyle(extItem.element);
        expect(extStyle.color).toBe(coreRefStyle.color);
        expect(extStyle.backgroundColor).toBe(coreRefStyle.backgroundColor);
        expect(extStyle.borderColor).toBe(coreRefStyle.borderColor);
        expect(extStyle.fontWeight).toBe(coreRefStyle.fontWeight);

        // Identical computed visual styles on name & neutral note
        const extTitle = extItem.find('[data-shensha-name]');
        const extNote = extItem.find('[data-shensha-note]');
        expect([...extTitle.classes()].sort()).toEqual(coreTitleClasses);

        const extTitleStyle = window.getComputedStyle(extTitle.element);
        expect(extTitleStyle.color).toBe(coreTitleStyle.color);
        expect(extTitleStyle.fontWeight).toBe(coreTitleStyle.fontWeight);

        const extNoteStyle = window.getComputedStyle(extNote.element);
        expect(extNoteStyle.color).toBe(coreNoteStyle.color);
        expect(extNoteStyle.fontWeight).toBe(coreNoteStyle.fontWeight);

        // Same icon count (zero icons)
        expect(extItem.findAll('svg, img, [role="img"]').length).toBe(
          coreRef.findAll('svg, img, [role="img"]').length,
        );
      }

      // No warning/alert icons, warning classes, or alarmist text anywhere in ShenshaList
      expect(wrapper.findAll('svg, img, [role="img"]')).toHaveLength(0);
      expect(
        wrapper.findAll(
          '[class*="warn"], [class*="danger"], [class*="alert"], [class*="error"], [data-warning]',
        ),
      ).toHaveLength(0);

      const fullText = wrapper.text();
      for (const warningSymbol of ['⚠', '❗', '🚨', '❌']) {
        expect(fullText).not.toContain(warningSymbol);
      }
      for (const forbidden of [
        '凶',
        '災',
        '血光',
        '危險',
        '小心',
        '厄運',
        '吉凶',
        '用神',
        '喜忌',
      ]) {
        expect(fullText).not.toContain(forbidden);
      }
    } finally {
      wrapper.unmount();
    }
  });

  it('displays year_day_both, is_self_seat, and version-difference note codes neutrally', () => {
    const syntheticShensha: components['schemas']['ShenshaResult'] = {
      set: 'extended',
      basis_positions: ['year', 'month', 'day', 'hour'],
      undetermined_positions: [],
      hits: [
        {
          code: 'taohua',
          set: 'core',
          basis: 'year_branch',
          basis_position: 'year',
          source_groups: ['year_branch_group', 'day_branch_group'],
          year_day_both: true,
          method_version: null,
          target: { stems: [], branches: [3], ganzhi_indices: [] },
          position: 'month',
          grounds: [],
          is_self_seat: true,
          is_day_stem_hit: false,
          note_codes: [],
          rule_code: 'SHENSHA_TAOHUA',
        },
        {
          code: 'liuxia',
          set: 'extended',
          basis: 'day_stem',
          basis_position: 'day',
          source_groups: [],
          year_day_both: false,
          method_version: null,
          target: { stems: [], branches: [3], ganzhi_indices: [] },
          position: 'month',
          grounds: [],
          is_self_seat: false,
          is_day_stem_hit: false,
          note_codes: ['LIUXIA_XIN_SIKU_YIN'],
          rule_code: 'SHENSHA_LIUXIA',
        },
      ],
      self_seat_flags: [],
      label_code: 'TRADITIONAL_TERM',
    };

    const wrapper = mount(ShenshaList, {
      props: {
        shensha: syntheticShensha,
      },
    });

    const text = wrapper.text();
    expect(text).toContain('年日同見');
    expect(text).toContain('神煞自坐');
    expect(text).toContain('辛日採卯，四庫本作寅（版本差異）');
  });

  it('writes 神煞自坐 everywhere, so it is not mistaken for the 自坐 row (T272; FR-080)', () => {
    const wrapper = mount(ShenshaList, { props: { shensha: defaultFixture.chart!.shensha } });
    const plain = wrapper.text().replaceAll('神煞自坐', '');
    expect(wrapper.text()).toContain('神煞自坐旗標（非命中）');
    expect(wrapper.text()).toContain('神煞自坐旗標（未計為命中）');
    expect(plain).not.toContain('自坐');
  });
});
