/**
 * T359（ShenshaNotes）：四柱表神煞列下方的「這張命盤的神煞說明」（FR-059、FR-065、FR-074、FR-092；
 * SC-021、SC-034；US4 #16、#17；contracts/ui-content.md §11）。
 *
 * - 列出的項目、柱位與次序：核心集的命中 → 核心集只落在本柱的 → 擴充集的命中 → 擴充集只落在本柱的。
 *   預期值依各 fixture 對應的規格案例手寫：§18.1 為 US2 #1、#9、#10；「不算命中」的篩選為 ui-content §8。
 * - 每項預設收合、各自開合，不受「全部展開」控制，不送出請求；重新排盤後一律收合。
 * - 文字取自 `contracts/shensha-notes.json`，不因四柱、柱位、性別或設定而變。
 *
 * T369（FR-093；US2 #9、#15、#16；US4 #16）：加入災煞，排在擴充集命中的最後；恐慌用語改用共用的比對。
 */
import { flushPromises, mount, type DOMWrapper } from '@vue/test-utils';
import { createPinia, setActivePinia, type Pinia } from 'pinia';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import ShenshaNotes from '../../src/components/bazi/ShenshaNotes.vue';
import { SHENSHA_NOTES } from '../../src/labels';
import BaziPage from '../../src/pages/BaziPage.vue';
import { useChartStore } from '../../src/stores/chart';
import contract from '../../../specs/002-bazi-chart/contracts/shensha-notes.json';
import { panicWordsIn, placedTexts } from '../panicWords';
import { PANIC_WORDS } from './panic-words-support';
import {
  AFTER_LICHUN,
  BEFORE_LICHUN,
  COMPLETE,
  COMPLETE_TRUE_CONG,
  CORE_SET,
  HOUR_UNKNOWN,
  MONTH_PILLAR_ONLY,
  SELF_SEAT_INCLUDED,
  SHICHEN_ONLY,
  candidateChart,
  chooseLuck,
  chooseYear,
  loadFixture,
  luckHeadings,
  mountCase,
  mountChart,
  must,
  squash,
  type Scope,
} from './us5-support';

type S = components['schemas'];
type ShenshaCode = S['ShenshaCode'];
type ShenshaResult = S['ShenshaResult'];

const NOTES = '[data-testid="shensha-notes"]';
const NEUTRAL_NOTE = '傳統象徵說法，僅供文化參考';
const NOTE_CODES = Object.keys(contract.notes) as ShenshaCode[];

/** §18.1 的核心集：命中的 8 項，再來是只落在本柱的華蓋、將星（US2 #1）。 */
const CORE_ITEMS = [
  '國印貴人日柱',
  '劫煞月柱、時柱',
  '亡神月柱、時柱',
  '寡宿日柱',
  '天德貴人月柱、時柱',
  '月德貴人年柱、日柱',
  '天醫日柱',
  '魁罡日柱',
  '華蓋日柱（落在本柱，不算命中）',
  '將星年柱（落在本柱，不算命中）',
];
/** §18.1 的擴充集（US2 #9）。 */
const EXTENDED_ITEMS = [
  '學堂月柱、時柱',
  '十惡大敗日柱',
  '流霞日柱',
  '血刃日柱',
  '弔客日柱',
  '福星貴人年柱',
  '德秀貴人年柱、月柱、日柱、時柱',
  '災煞年柱',
];

let pinia: Pinia;

beforeEach(() => {
  pinia = createPinia();
  setActivePinia(pinia);
  vi.spyOn(globalThis, 'fetch').mockImplementation(() => {
    throw new Error('the notes must not send requests');
  });
});

afterEach(() => {
  vi.restoreAllMocks();
});

/** §18.1 的神煞結果；`edit` 可先改複本做合成情境。 */
function shenshaOf(fixture: string, edit?: (shensha: ShenshaResult) => void): ShenshaResult {
  const { shensha } = loadFixture(fixture).chart!;
  edit?.(shensha);
  return shensha;
}

function mountNotes(shensha: ShenshaResult) {
  return mount(ShenshaNotes, { props: { shensha } });
}

/** 合成：以 fixture 的第一筆命中為底，改代碼、集合與柱位。 */
function syntheticHit(code: ShenshaCode, set: S['ShenshaSet'], position: S['PillarPosition']) {
  return { ...shenshaOf(COMPLETE.fixture).hits[0]!, code, set, position };
}

function itemsOf(scope: Scope): DOMWrapper<Element>[] {
  return must(scope, NOTES).findAll('details');
}

/** 每項標題列的名稱與柱位，依畫面次序。 */
function titlesOf(scope: Scope): string[] {
  return itemsOf(scope).map((item) => squash(must(item, 'summary').text()));
}

function itemOf(scope: Scope, name: string): DOMWrapper<Element> {
  const item = itemsOf(scope).find((details) =>
    squash(must(details, 'summary').text()).startsWith(name),
  );
  expect(item, `應有「${name}」的說明`).toBeDefined();
  return item!;
}

function openTitles(scope: Scope): string[] {
  return itemsOf(scope)
    .filter((item) => (item.element as HTMLDetailsElement).open)
    .map((item) => squash(must(item, 'summary').text()));
}

/** 點開後看到的文字，依畫面次序；不含標題列。 */
function bodyTexts(item: DOMWrapper<Element>): string[] {
  return item.findAll('p, dt, dd').map((element) => element.text());
}

function expectedBody(code: keyof typeof contract.notes): string[] {
  const { summary, good, caution, reminder, confusion, source } = contract.notes[code];
  return [
    summary,
    '好的一面',
    good,
    '要留意的',
    caution,
    '本站的提醒',
    reminder,
    '容易搞混',
    confusion,
    '出處',
    source,
    NEUTRAL_NOTE,
  ];
}

describe('列哪些（US4 #16；ui-content §11）', () => {
  it('§18.1：同一項只列一次並寫出所有柱位，分四段排列', () => {
    expect(titlesOf(mountNotes(shenshaOf(COMPLETE.fixture)))).toEqual([
      ...CORE_ITEMS,
      ...EXTENDED_ITEMS,
    ]);
  });

  it('只列核心集時沒有擴充集的項目', () => {
    expect(titlesOf(mountNotes(shenshaOf(CORE_SET.fixture)))).toEqual(CORE_ITEMS);
  });

  it.each([
    ['甲子 癸酉 甲寅 庚午（US2 #15）', 'bazi-us2-15-extended-shensha', '災煞年柱、時柱'],
    ['甲子 癸酉 甲寅 辛未（US2 #16）', 'bazi-us2-16-tianguan', '災煞年柱'],
  ])('災煞接在六厄之後：%s', (_pillars, fixture, title) => {
    expect(titlesOf(mountNotes(shenshaOf(fixture))).slice(-2)).toEqual(['六厄月柱', title]);
  });

  it('擴充集只落在本柱的排在最後', () => {
    // 合成：血刃只落在本柱（例如年支版的巳年見巳，spec Edge Cases）。
    const shensha = shenshaOf(COMPLETE.fixture, (result) => {
      const [xueren] = result.hits.filter((hit) => hit.code === 'xueren');
      result.hits = result.hits.filter((hit) => hit.code !== 'xueren');
      result.self_seat_flags.unshift({
        code: 'xueren',
        set: 'extended',
        basis_position: 'year',
        source_group: null,
        method_version: xueren!.method_version,
        rule_code: xueren!.rule_code,
      });
    });
    expect(titlesOf(mountNotes(shensha))).toEqual([
      ...CORE_ITEMS,
      ...EXTENDED_ITEMS.filter((title) => !title.startsWith('血刃')),
      '血刃年柱（落在本柱，不算命中）',
    ]);
  });

  it('柱位依年、月、日、時排列，不依後端給的先後；次序取代碼第一次出現的位置', () => {
    const shensha = shenshaOf(COMPLETE.fixture, (result) => {
      result.self_seat_flags = [];
      result.hits = [
        syntheticHit('dexiu_guiren', 'extended', 'hour'),
        syntheticHit('guasu', 'core', 'day'),
        syntheticHit('jiesha', 'core', 'hour'),
        syntheticHit('dexiu_guiren', 'extended', 'year'),
        syntheticHit('guasu', 'core', 'month'),
        syntheticHit('dexiu_guiren', 'extended', 'month'),
      ];
    });
    expect(titlesOf(mountNotes(shensha))).toEqual([
      '寡宿月柱、日柱',
      '劫煞時柱',
      '德秀貴人年柱、月柱、時柱',
    ]);
  });

  it('同一項在某柱命中、在另一柱只落在本柱：寫在同一項', () => {
    // 癸卯 乙丑 戊戌 己未：華蓋命中時柱，日柱只是落在本柱。
    const titles = titlesOf(mountNotes(shenshaOf(SHICHEN_ONLY.fixture)));
    expect(titles.filter((title) => title.startsWith('華蓋'))).toEqual([
      '華蓋時柱；日柱（落在本柱，不算命中）',
    ]);
    // 華蓋有命中，排在命中的這一段；將星沒有命中，排在核心集的最後。
    expect(titles.indexOf('華蓋時柱；日柱（落在本柱，不算命中）')).toBeLessThan(
      titles.indexOf('魁罡日柱'),
    );
    expect(titles[titles.indexOf('魁罡日柱') + 1]).toBe('將星年柱（落在本柱，不算命中）');
  });

  it('落在本柱計入命中時與一般命中相同（US7 #3）', () => {
    const titles = titlesOf(mountNotes(shenshaOf(SELF_SEAT_INCLUDED.fixture)));
    expect(titles.slice(0, 4)).toEqual(['國印貴人日柱', '華蓋日柱', '將星年柱', '劫煞月柱、時柱']);
    expect(titles.join()).not.toContain('不算命中');
  });

  it('該柱已由另一個基準柱命中時，不寫「不算命中」（CODE-001）', () => {
    // 甲子 己巳 丙子 己丑：年支與日支都是子，兩柱互相查到將星。
    const titles = titlesOf(mountNotes(shenshaOf(COMPLETE_TRUE_CONG.fixture)));
    expect(titles).toContain('將星年柱、日柱');
    expect(titles.join()).not.toContain('不算命中');
  });

  it('沒有任何項目時整個區塊不顯示', () => {
    const none = shenshaOf(COMPLETE.fixture, (shensha) => {
      shensha.hits = [];
      shensha.self_seat_flags = [];
    });
    must(mountNotes(shenshaOf(COMPLETE.fixture)), NOTES);
    expect(mountNotes(none).find(NOTES).exists()).toBe(false);
  });

  it('只有落在本柱的項目時照樣顯示', () => {
    const shensha = shenshaOf(COMPLETE.fixture, (result) => {
      result.hits = [];
    });
    expect(titlesOf(mountNotes(shensha))).toEqual(CORE_ITEMS.slice(-2));
  });
});

describe('部分命盤與候選命盤（spec Edge Cases「神煞說明與部分命盤」）', () => {
  it('時辰不詳：只列已知的三柱查到的，不補時柱', () => {
    // 丙子 甲午 丙戌（US5 #1）。災煞依 FR-093：日支戌（寅午戌）→ 子在年柱，年支子（申子辰）→ 午在月柱。
    expect(titlesOf(mountCase(HOUR_UNKNOWN, pinia).scope)).toEqual([
      '羊刃月柱',
      '將星月柱；年柱（落在本柱，不算命中）',
      '寡宿日柱',
      '月德貴人年柱、日柱',
      '華蓋日柱（落在本柱，不算命中）',
      '血刃日柱',
      '弔客日柱',
      '福星貴人年柱',
      '德秀貴人年柱、日柱',
      '飛刃年柱',
      '六甲空亡月柱',
      '災煞年柱、月柱',
    ]);
  });

  it('只剩月柱：只列月柱查到的', () => {
    expect(titlesOf(mountCase(MONTH_PILLAR_ONLY, pinia).scope)).toEqual([
      '月德貴人月柱',
      '德秀貴人月柱',
    ]);
  });

  it('兩張候選命盤各列各的，編號與名稱分得出是哪一張', () => {
    const before = mountCase(BEFORE_LICHUN, pinia).scope;
    const after = mountCase(AFTER_LICHUN, pinia).scope;
    // 交接後的年支、日支是辰、戌，華蓋落在年柱與日柱本身。
    expect(titlesOf(before)).toContain('華蓋日柱（落在本柱，不算命中）');
    expect(titlesOf(after)).toContain('華蓋年柱、日柱（落在本柱，不算命中）');
    expect(titlesOf(before)).toContain('天乙貴人月柱');
    expect(titlesOf(after)).not.toContain('天乙貴人月柱');
    for (const [scope, prefix] of [
      [before, 'before-'],
      [after, 'after-'],
    ] as const) {
      const notes = must(scope, NOTES);
      expect(must(notes, 'h3').attributes('id')).toBe(`${prefix}shensha-notes-title`);
      expect(notes.attributes('aria-labelledby')).toBe(
        `${prefix}candidate-title ${prefix}shensha-notes-title`,
      );
    }
  });
});

describe('文字（US4 #16、#17；SC-034）', () => {
  it('標題與開頭直接顯示，不在收合區內', () => {
    const notes = must(mountNotes(shenshaOf(COMPLETE.fixture)), NOTES);
    expect(must(notes, 'h3').text()).toBe('這張命盤的神煞說明');
    const intro = must(notes, 'p');
    expect(intro.text()).toBe(contract.intro);
    expect(intro.element.closest('details')).toBeNull();
  });

  it.each(NOTE_CODES)('%s：六段文字與中性說明依序排列，與契約檔逐字相同', (code) => {
    expect(SHENSHA_NOTES).toHaveProperty(code);
    const shensha = shenshaOf(COMPLETE.fixture, (result) => {
      result.self_seat_flags = [];
      result.hits = [syntheticHit(code, 'core', 'day')];
    });
    const items = itemsOf(mountNotes(shensha));
    expect(items).toHaveLength(1);
    expect(bodyTexts(items[0]!)).toEqual(expectedBody(code));
  });

  it('四柱、柱位、性別不同時，同一項的說明完全相同（US4 #17）', () => {
    // §18.1 是男命，血刃在日柱、國印在日柱；2024-02-04 未時是女命，血刃在時柱、國印在月柱。
    expect(loadFixture(COMPLETE.fixture).meta.gender).toBe('male');
    expect(loadFixture(SHICHEN_ONLY.fixture).meta.gender).toBe('female');
    const first = mountCase(COMPLETE, pinia).scope;
    const second = mountCase(SHICHEN_ONLY, pinia).scope;
    for (const [name, code, positions] of [
      ['血刃', 'xueren', ['日柱', '時柱']],
      ['國印貴人', 'guoyin_guiren', ['日柱', '月柱']],
    ] as const) {
      const items = [first, second].map((scope) => itemOf(scope, name));
      expect(items.map((item) => squash(must(item, 'summary').text()))).toEqual(
        positions.map((position) => name + position),
      );
      for (const item of items) expect(bodyTexts(item)).toEqual(expectedBody(code));
    }
  });

  it('不依流派設定換字：血刃改用月支版，說明不變', () => {
    const shensha = shenshaOf(COMPLETE.fixture, (result) => {
      const xueren = result.hits.find((hit) => hit.code === 'xueren')!;
      xueren.basis = 'month_branch';
      xueren.method_version = 'month_branch_common';
      xueren.note_codes = ['XUEREN_QIANJIN_BLOOD_TABOO'];
    });
    expect(bodyTexts(itemOf(mountNotes(shensha), '血刃'))).toEqual(expectedBody('xueren'));
  });

  it('除了標題、開頭與各項說明，沒有把多項神煞合起來的文字（FR-065）', () => {
    const notes = must(mountNotes(shenshaOf(COMPLETE.fixture)), NOTES);
    const parts = Array.from(notes.element.children, (child) => child.tagName);
    expect(parts).toEqual(['H3', 'P', ...notes.findAll('details').map(() => 'DETAILS')]);
  });
});

describe('開合（FR-074、FR-092；SC-034）', () => {
  it('一開始全部收合；點開一項只開那一項，再點一次收合', async () => {
    const wrapper = mountNotes(shenshaOf(COMPLETE.fixture));
    expect(openTitles(wrapper)).toEqual([]);
    const summary = must(itemOf(wrapper, '血刃'), 'summary');
    await summary.trigger('click');
    expect(openTitles(wrapper)).toEqual(['血刃日柱']);
    await must(itemOf(wrapper, '國印貴人'), 'summary').trigger('click');
    expect(openTitles(wrapper)).toEqual(['國印貴人日柱', '血刃日柱']);
    await summary.trigger('click');
    expect(openTitles(wrapper)).toEqual(['國印貴人日柱']);
    expect(globalThis.fetch).not.toHaveBeenCalled();
  });

  it('「全部展開」「全部收起」都不動個別說明', async () => {
    const wrapper = mountChart(loadFixture(COMPLETE.fixture), pinia);
    const toggleAll = must(wrapper, '[data-testid="chart-more"] button');
    await toggleAll.trigger('click');
    expect(toggleAll.text()).toBe('全部收起');
    expect(openTitles(wrapper)).toEqual([]);
    await must(itemOf(wrapper, '血刃'), 'summary').trigger('click');
    await toggleAll.trigger('click');
    expect(toggleAll.text()).toBe('全部展開');
    expect(openTitles(wrapper)).toEqual(['血刃日柱']);
    expect(globalThis.fetch).not.toHaveBeenCalled();
  });

  it('改選大運與流年時，點開的說明不收合', async () => {
    const wrapper = mountChart(loadFixture(COMPLETE.fixture), pinia);
    await must(itemOf(wrapper, '血刃'), 'summary').trigger('click');
    await chooseLuck(wrapper, '3');
    expect(luckHeadings(wrapper)[0]).toBe('大運2017起');
    await chooseYear(wrapper, 2006);
    expect(luckHeadings(wrapper)[1]).toBe('流年2006');
    expect(openTitles(wrapper)).toEqual(['血刃日柱']);
  });

  it('兩張候選命盤互不影響', async () => {
    const wrapper = mountChart(loadFixture(BEFORE_LICHUN.fixture), pinia);
    const before = candidateChart(wrapper, 'before_transition');
    const after = candidateChart(wrapper, 'after_transition');
    await must(itemOf(before, '魁罡'), 'summary').trigger('click');
    expect(openTitles(before)).toEqual(['魁罡日柱']);
    expect(openTitles(after)).toEqual([]);
  });

  it('改設定而重新排盤後一律收合；四柱表的細項維持展開', async () => {
    const respond = vi.mocked(globalThis.fetch);
    const answerWith = (fixture: string) =>
      respond.mockImplementationOnce(() =>
        Promise.resolve(new Response(JSON.stringify(loadFixture(fixture)))),
      );
    const wrapper = mount(BaziPage, { global: { plugins: [pinia] } });
    const chart = useChartStore();
    answerWith('bazi-18-1-default');
    void chart.submit({
      calendar: 'gregorian',
      gregorian_date: { year: 1990, month: 5, day: 15 },
      lunar_date: null,
      time: { precision: 'minute', hour: 10, minute: 30 },
      timezone: 'Asia/Taipei',
      occurrence: null,
      longitude: null,
      date_uncertain: false,
      gender: 'male',
      calendar_settings: null,
      bazi_settings: null,
    });
    await flushPromises();
    await must(wrapper, '.pillars-panel button[aria-expanded]').trigger('click');
    for (const name of ['血刃', '華蓋']) {
      await must(itemOf(wrapper, name), 'summary').trigger('click');
    }
    expect(openTitles(wrapper)).toHaveLength(2);

    answerWith('bazi-18-1-extended-tongzi');
    chart.applySettings({ bazi_settings: { tongzi_sha: 'on' } });
    await flushPromises();
    expect(titlesOf(wrapper)).toContain('童子煞日柱、時柱');
    expect(openTitles(wrapper)).toEqual([]);
    const details = must(wrapper, '.pillars-panel button[aria-expanded]');
    expect(details.attributes('aria-expanded')).toBe('true');
  });
});

describe('呈現方式一致（FR-065；SC-021）', () => {
  it.each(['bazi-18-1-extended-tongzi', 'bazi-us2-15-extended-shensha', 'bazi-us2-16-tianguan'])(
    '%s：核心、擴充與落在本柱的項目用同一種外觀，沒有圖示與恐慌性用語',
    (fixture) => {
      const wrapper = mountNotes(shenshaOf(fixture));
      const looks = itemsOf(wrapper).map((item) =>
        [item, ...item.findAll('*')].map((element) => [
          element.element.tagName,
          element.classes().join(' '),
          element.attributes('style'),
        ]),
      );
      expect(looks.length).toBeGreaterThan(1);
      for (const look of looks) expect(look).toEqual(looks[0]);

      const notes = must(wrapper, NOTES);
      expect(notes.findAll('svg, img, [role="img"]')).toHaveLength(0);
      expect(
        notes.findAll('[class*="warn"], [class*="danger"], [class*="alert"], [class*="error"]'),
      ).toHaveLength(0);
      for (const symbol of ['⚠', '❗', '🚨', '❌']) {
        expect(notes.text(), symbol).not.toContain(symbol);
      }
      expect(panicWordsIn(placedTexts(notes.element), PANIC_WORDS)).toEqual([]);
    },
  );
});
