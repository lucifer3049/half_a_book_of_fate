/**
 * Component tests for ShenshaList (tasks T115; FR-058, FR-064, FR-065; SC-015, SC-021; US2 #1, #9-#10; US4 #11).
 *
 * Test data provenance:
 * - bazi-us2-1-core-shensha.json: BaZi material §18.1 core set (12 hit entries across 8 shensha + 2 self-seat flags).
 * - bazi-18-1-extended-tongzi.json: BaZi material v2.11.0 §18.1 extended set + tongzi_sha (12 core + 14 extended
 *   hits; US2 #9, #10).
 * - bazi-us7-3-self-seat-include.json: the same chart with self-seated shensha counted as hits (US7 #3).
 * - bazi-us2-15-extended-shensha.json, bazi-us2-16-tianguan.json: synthetic charts of US2 #15 and #16.
 * - bazi-us8-1-auxiliary-p1.json, bazi-us8-2-near-zhongqi.json: their pillars are those of US2 #19 and #20.
 *
 * T369 (FR-065, FR-087, FR-093; SC-021; US2 #9, #15, #16, #19, #20): 災煞 and the notes on 天官貴人. The
 * alarming words are matched by tests/panicWords.ts.
 *
 * T378 (FR-086; contracts/ui-content.md §12): the names of the two groups, of an empty group and of the
 * applied set. The page never writes the internal names 核心集 and 擴充集.
 */
import { mount } from '@vue/test-utils';
import { describe, expect, it } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import ShenshaList from '../../src/components/bazi/ShenshaList.vue';
import extendedFixtureJson from '../fixtures/bazi-18-1-extended-tongzi.json';
import coreFixtureJson from '../fixtures/bazi-us2-1-core-shensha.json';
import { panicWordsIn, placedTexts } from '../panicWords';
import { PANIC_WORDS } from './panic-words-support';
import { loadFixture, squash } from './us5-support';

type BaziChartResponse = components['schemas']['BaziChartResponse'];

const coreFixture = coreFixtureJson as unknown as BaziChartResponse;
const coreChart = coreFixture.chart!;
const extendedFixture = extendedFixtureJson as unknown as BaziChartResponse;
const extendedChart = extendedFixture.chart!;

const NEUTRAL_NOTE = '傳統象徵說法，僅供文化參考';

describe('ShenshaList (T115 / FR-058, FR-064, FR-065, SC-021)', () => {
  it('renders core shensha hits with source groups, day-stem hit, neutral notes, and separate self-seat flags on the §18.1 core fixture', () => {
    const wrapper = mount(ShenshaList, {
      props: {
        shensha: coreChart.shensha,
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
    expect(selfSeatSection.text()).toContain('落在本柱');
    expect(selfSeatSection.text()).toContain('不算命中');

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
    expect(extendedItems).toHaveLength(14);

    const extendedText = extendedGroup.text();
    for (const name of [
      '學堂',
      '十惡大敗',
      '流霞',
      '血刃',
      '弔客',
      '福星貴人',
      '德秀貴人',
      '災煞',
      '童子煞',
    ]) {
      expect(extendedText).toContain(name);
    }

    // Method version on xuetang (ziping -> 子平本)
    const xuetangItem = extendedItems.find((item) => item.text().includes('學堂'))!;
    expect(xuetangItem.text()).toContain('子平本');

    // Xueren by the year branch, the default: only the day pillar, with its version and source note
    // (T350; US2 #9, #13)
    const xuerenItems = extendedItems.filter((item) => item.text().includes('血刃'));
    expect(xuerenItems).toHaveLength(1);
    for (const text of [
      '日柱',
      '以年支查',
      '年支版（《星學大成》卷三）',
      '出自《星學大成》卷三；查其餘三柱為本系統口徑，原書論行限',
    ]) {
      expect(xuerenItems[0]!.text()).toContain(text);
    }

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

  it.each(['bazi-18-1-extended-tongzi', 'bazi-us2-15-extended-shensha', 'bazi-us2-16-tianguan'])(
    'renders extended items of %s with identical classes, computed color, fontWeight, and no warning icons or alert colors (T115 / SC-021)',
    (fixture) => {
      const wrapper = mount(ShenshaList, {
        props: {
          shensha: loadFixture(fixture).chart!.shensha,
        },
        attachTo: document.body,
      });

      try {
        const coreItems = wrapper.findAll('[data-shensha-group="core"] [data-shensha-item]');
        const extendedItems = wrapper.findAll(
          '[data-shensha-group="extended"] [data-shensha-item]',
        );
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
        for (const forbidden of ['吉凶', '用神', '喜忌']) {
          expect(fullText).not.toContain(forbidden);
        }
        expect(panicWordsIn(placedTexts(wrapper.element), PANIC_WORDS)).toEqual([]);
      } finally {
        wrapper.unmount();
      }
    },
  );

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
    expect(text).toContain('落在本柱');
    expect(text).toContain('辛日採卯，四庫本作寅（版本差異）');
  });

  it('writes 落在本柱 everywhere, so it is not mistaken for the 自坐 row (T272, T298; FR-080, FR-086)', () => {
    const wrapper = mount(ShenshaList, { props: { shensha: coreChart.shensha } });
    const section = wrapper.find('[data-shensha-self-seat]');
    expect(section.find('h3').text()).toBe('落在本柱（不算命中）');
    const flags = section.findAll('[data-shensha-flag]');
    expect(flags).toHaveLength(2);
    for (const flag of flags) expect(flag.text()).toContain('落在本柱（未計為命中）');
    expect(wrapper.text()).not.toContain('自坐');
  });
});

describe('names of the two groups (T378 / FR-086; ui-content §12)', () => {
  type ShenshaResult = components['schemas']['ShenshaResult'];

  function mountEdited(source: ShenshaResult, hits = source.hits) {
    return mount(ShenshaList, { props: { shensha: { ...source, hits } } });
  }

  it('calls them 常用的神煞 and 其他神煞, and names the applied set like the form does', () => {
    const wrapper = mountEdited(extendedChart.shensha);
    const titleOf = (group: string) => wrapper.get(`[data-shensha-group="${group}"] h3`).text();
    expect(titleOf('core')).toBe('常用的神煞');
    expect(titleOf('extended')).toBe('其他神煞');
    expect(squash(wrapper.get('.panel-head').text())).toBe('神煞傳統說法・多列一些');
  });

  it('has only the first group when the applied set is core', () => {
    const wrapper = mountEdited(coreChart.shensha);
    expect(wrapper.findAll('[data-shensha-group] h3').map((title) => title.text())).toEqual([
      '常用的神煞',
    ]);
    expect(squash(wrapper.get('.panel-head').text())).toBe('神煞傳統說法・只列常用的');
  });

  it('writes which group is empty', () => {
    const wrapper = mountEdited(extendedChart.shensha, []);
    const texts = wrapper.findAll('[data-shensha-group] .empty-note').map((note) => note.text());
    expect(texts).toEqual(['無常用的神煞', '無其他神煞']);
  });
});

describe('落在本柱 (T298 / FR-086; US7 #3; ui-content §8)', () => {
  type ShenshaResult = components['schemas']['ShenshaResult'];

  function mountIncluded(edit?: (shensha: ShenshaResult) => void) {
    const { shensha } = loadFixture('bazi-us7-3-self-seat-include').chart!;
    edit?.(shensha);
    return mount(ShenshaList, { props: { shensha } });
  }

  function flagTexts(wrapper: ReturnType<typeof mountIncluded>): string[] {
    return wrapper.findAll('[data-shensha-flag] .shensha-head').map((head) => squash(head.text()));
  }

  it('marks counted hits and drops the flag section when every flag is counted', () => {
    const wrapper = mountIncluded();
    const marked = wrapper
      .findAll('[data-shensha-item]')
      .filter((item) => item.text().includes('落在本柱'));
    expect(marked.map((item) => squash(item.find('.shensha-head').text()))).toEqual([
      '華蓋日柱',
      '將星年柱',
    ]);
    expect(wrapper.find('[data-shensha-self-seat]').exists()).toBe(false);
    for (const text of ['不算命中', '未計為命中', '無落在本柱的神煞', '自坐']) {
      expect(wrapper.text()).not.toContain(text);
    }
  });

  it('lists only the flags that have no matching hit', () => {
    const wrapper = mountIncluded((shensha) => {
      shensha.hits = shensha.hits.filter((hit) => hit.code !== 'huagai');
    });
    expect(flagTexts(wrapper)).toEqual(['華蓋日柱']);
  });

  it('drops flags of pillars that already list the hit without self-seat (CODE-001)', () => {
    // 甲子 己巳 丙子 己丑: year and day branches are equal and find 將星 on each other.
    const { shensha } = loadFixture('bazi-us6-17-undetermined-main').chart!;
    expect(shensha.self_seat_flags).toHaveLength(2);
    const wrapper = mount(ShenshaList, { props: { shensha } });
    const heads = wrapper
      .findAll('[data-shensha-item] .shensha-head')
      .map((head) => squash(head.text()));
    expect(heads).toEqual(expect.arrayContaining(['將星年柱', '將星日柱']));
    expect(wrapper.find('[data-shensha-self-seat]').exists()).toBe(false);
  });

  it('writes the empty text when the backend sent no flag', () => {
    const wrapper = mountIncluded((shensha) => {
      shensha.self_seat_flags = [];
    });
    expect(wrapper.find('[data-shensha-self-seat] .empty-note').text()).toBe('無落在本柱的神煞');
  });
});

describe('the shensha of rounds 19 and 24 (T298, T369 / FR-065, FR-087, FR-093; US2 #15, #16, #19, #20)', () => {
  /** Name, pillar and lookup details of the extended items called `name`. */
  function itemsOf(fixture: string, name: string): string[] {
    const { shensha } = loadFixture(fixture).chart!;
    return mount(ShenshaList, { props: { shensha } })
      .findAll('[data-shensha-group="extended"] [data-shensha-item]')
      .filter((item) => item.find('[data-shensha-name]').text() === name)
      .map((item) => squash(item.text()).replace('傳統象徵說法，僅供文化參考', ''));
  }

  const BOTH_STEMS = '以年干查、以日干查年日同見';

  it.each([
    ['福星貴人', [`福星貴人年柱${BOTH_STEMS}`, `福星貴人日柱${BOTH_STEMS}`]],
    ['德秀貴人', ['德秀貴人時柱以月支查']],
    ['飛刃', ['飛刃月柱以日干查']],
    ['太極貴人', [`太極貴人年柱${BOTH_STEMS}`, `太極貴人時柱${BOTH_STEMS}`]],
    ['六甲空亡', ['六甲空亡年柱看日柱']],
    ['紅艷煞', ['紅艷煞時柱以日干查']],
    ['八專日', ['八專日日柱看日柱']],
    ['勾絞煞', ['勾絞煞月柱以年支查']],
    ['六厄', ['六厄月柱以日支查日支組']],
    ['災煞', ['災煞年柱以日支查日支組', '災煞時柱以年支查年支組']],
  ])('%s on 甲子 癸酉 甲寅 庚午', (name, expected) => {
    expect(itemsOf('bazi-us2-15-extended-shensha', name)).toEqual(expected);
  });

  it('災煞 comes after 六厄, with the neutral note and the same look (US4 #11)', () => {
    const { shensha } = loadFixture('bazi-us2-15-extended-shensha').chart!;
    const items = mount(ShenshaList, { props: { shensha } }).findAll(
      '[data-shensha-group="extended"] [data-shensha-item]',
    );
    const names = items.map((item) => item.find('[data-shensha-name]').text());
    expect(names.slice(-3)).toEqual(['六厄', '災煞', '災煞']);
    const looks = items.slice(-3).map((item) => {
      expect(item.find('[data-shensha-note]').text()).toBe(NEUTRAL_NOTE);
      expect(item.findAll('svg, img, [role="img"]')).toHaveLength(0);
      return [item, ...item.findAll('*')].map((element) => [
        element.element.tagName,
        element.classes().join(' '),
        element.attributes('style'),
      ]);
    });
    for (const look of looks) expect(look).toEqual(looks[0]);
  });

  it.each([
    ['US2 #16, 甲 finds 未 without a note', 'bazi-us2-16-tianguan', BOTH_STEMS],
    [
      'US2 #19, 戊 finds 卯',
      'bazi-us8-1-auxiliary-p1',
      '以年干查年干組戊取卯；《五行精紀》的歌訣寫丑，部分網站寫戌。',
    ],
    [
      'US2 #20, 丁 finds 寅',
      'bazi-us8-2-near-zhongqi',
      '以日干查日干組依《五行精紀》的歌訣；部分網站用的是另一個地支。',
    ],
  ])('天官貴人 is only in the hour pillar: %s', (_case, fixture, details) => {
    expect(itemsOf(fixture, '天官貴人')).toEqual([`天官貴人時柱${details}`]);
  });

  it.each(['bazi-us8-1-auxiliary-p1', 'bazi-us8-2-near-zhongqi'])(
    'no 災煞 on %s (US2 #19, #20)',
    (fixture) => {
      expect(itemsOf(fixture, '災煞')).toEqual([]);
    },
  );

  it('names a single stem as its source group', () => {
    // 1988-04-25: 戊 finds 辰、戌、丑、未; the day stem 庚 finds 寅、亥.
    expect(itemsOf('bazi-us8-1-auxiliary-p1', '太極貴人')).toEqual([
      '太極貴人年柱以年干查年干組',
      '太極貴人月柱以年干查年干組',
      '太極貴人日柱以年干查年干組',
    ]);
  });

  it('names the day stem group', () => {
    const { shensha } = loadFixture('bazi-us8-1-auxiliary-p1').chart!;
    const hit = shensha.hits.find((item) => item.code === 'taiji_guiren')!;
    Object.assign(hit, { basis: 'day_stem', basis_position: 'day', grounds: [] });
    hit.source_groups = ['day_stem_group'];
    const text = squash(mount(ShenshaList, { props: { shensha } }).text());
    expect(text).toContain('太極貴人年柱以日干查日干組');
  });
});
