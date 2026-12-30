/**
 * T378（CurrentLuck）：四柱下方的「當步大運與流年」（FR-055、FR-062、FR-067、FR-074、FR-090；US4 #2、#13，
 * US9 #6，US10 #10；contracts/ui-content.md §12；research R-25）。
 *
 * - 位置、標題與名稱；大運或流年整段無法判定時整塊不出現。
 * - 陰陽、五行與顏色、標題的年份、「約」，以及沒有單一干支時的五種寫法。第二十五輪以前這些寫在四柱表的
 *   兩欄（T211、T323），檢查與預期值原樣搬來。
 * - 改選時只有這一塊跟著變：四柱表不變，不送出請求。預選哪一步、哪一年由 LiunianViewer.spec.ts 檢查，
 *   候選命盤的編號與名稱由 CandidateCharts.spec.ts 檢查，版面由 E2E `responsive.spec.ts` 檢查。
 *
 * 資料來源：
 * - §18.1：第 3 步甲申，2017-08-26 起；2025 乙巳；第 4 步乙酉，2027 年起。甲陽木、申陽金、乙陰木、巳陰火。
 *   對日主庚：甲偏財、乙正財；申藏庚壬戊（比肩、食神、偏印），巳藏丙庚戊（七殺、比肩、偏印）。
 * - 日柱、時柱不明的己未年 壬申月（1979-07-03）：男命逆行，第 1 步辛未，未藏己丁乙；1985 乙丑，丑藏己癸辛。
 * - 超出第 10 步與「整段無法判定」的一部分是 fixture 複本改值，於各測試內註明。
 */
import { createPinia, setActivePinia, type Pinia } from 'pinia';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { useChartStore } from '../../src/stores/chart';
import {
  AFTER_LICHUN,
  BEFORE_LICHUN,
  CLOCK_CHANGE_DAY,
  COMPLETE,
  CURRENT_LUCK,
  DAY_UNDETERMINED,
  MONTH_PILLAR_ONLY,
  SHICHEN_ONLY,
  candidateChart,
  chooseLuck,
  chooseYear,
  expectAllSections,
  expectBefore,
  expectNoText,
  factOf,
  loadFixture,
  luckCard,
  luckHeadings,
  luckText,
  mountCase,
  mountChart,
  must,
  section,
  setToday,
  squash,
  type BaziChart,
  type Scope,
} from './us5-support';

const BLOCK = `section[aria-labelledby$="${CURRENT_LUCK.titleId}"]`;
const MORE = '[data-testid="chart-more"]';

let pinia: Pinia;

beforeEach(() => {
  pinia = createPinia();
  setActivePinia(pinia);
  vi.spyOn(globalThis, 'fetch').mockImplementation(() => {
    throw new Error('changing the luck must not send requests');
  });
});

afterEach(() => {
  vi.useRealTimers();
  vi.restoreAllMocks();
});

/** 一格四項的名稱，依次序。 */
function termsOf(card: Scope): string[] {
  return card.findAll('dt').map((term) => term.text());
}

/** 一項裡上了五行色的文字與它的類別，例如「甲陽木 e0」。 */
function coloredTexts(card: Scope, term: string): string[] {
  const value = factOf(card, term);
  return [value, ...value.findAll('*')].flatMap((element) => {
    const color = element.classes().find((name) => /^e[0-4]$/.test(name));
    return color === undefined ? [] : [`${squash(element.text())} ${color}`];
  });
}

describe('位置、標題與名稱（FR-074；US9 #6、US10 #10；ui-content §12）', () => {
  it.each([COMPLETE, SHICHEN_ONLY, DAY_UNDETERMINED, BEFORE_LICHUN, AFTER_LICHUN])(
    '$title：在四柱之後、「想看更多」之前，直接顯示，沒有開關',
    (testCase) => {
      const { scope } = mountCase(testCase, pinia);
      expect(scope.findAll(BLOCK)).toHaveLength(1);
      const block = section(scope, CURRENT_LUCK.titleId);
      expectBefore(section(scope, 'pillars-title'), block);
      expectBefore(block, must(scope, MORE));
      // 相鄰：中間沒有別的區塊，也不在四柱表的區塊裡。
      expect(section(scope, 'pillars-title').element.nextElementSibling).toBe(block.element);
      expect(block.element.nextElementSibling).toBe(must(scope, MORE).element);
      expect(block.element.closest('details')).toBeNull();
      expect(block.findAll('input, button, select, details')).toHaveLength(0);
    },
  );

  it('區塊標題是 h2，兩格的標題是 h3，大運在前；表下說明會跟著哪裡的選擇改變', async () => {
    const { scope } = mountCase(COMPLETE, pinia);
    await chooseYear(scope, 2025);
    const block = section(scope, CURRENT_LUCK.titleId);
    expect(block.attributes('aria-labelledby')).toBe('current-luck-title');
    const headings = block.findAll('h1, h2, h3, h4, h5, h6');
    expect(headings.map(({ element }) => element.tagName)).toEqual(['H2', 'H3', 'H3']);
    expect(headings[0]!.attributes('id')).toBe('current-luck-title');
    expect(headings[0]!.text()).toBe('當步大運與流年');
    const cards = block.findAll('[data-luck]');
    expect(cards.map((card) => card.attributes('data-luck'))).toEqual(['dayun', 'liunian']);
    const last = block.findAll('p').at(-1)!;
    expect(last.text()).toBe('這裡會跟著下方「大運與流年」的選擇改變。');
    expectBefore(cards[1]!, last);
  });

  it('每格依序寫十神、天干、地支、藏干，後端沒有提供的項目不列', async () => {
    const { scope } = mountCase(COMPLETE, pinia);
    await chooseYear(scope, 2025);
    for (const column of ['dayun', 'liunian'] as const) {
      const card = luckCard(scope, column);
      expect(termsOf(card)).toEqual(['十神', '天干', '地支', '藏干']);
      expectNoText(card, '—');
    }
  });

  it.each<{ name: string; testCase: typeof COMPLETE; edit?: (chart: BaziChart) => void }>([
    { name: '大運方向無法判定', testCase: MONTH_PILLAR_ONLY },
    // 合成：後端兩項同時為 null；這裡各自拿掉一項，確認任一項沒有就不出現。
    {
      name: '只有大運是 null',
      testCase: COMPLETE,
      edit: (chart) => {
        chart.dayun = null;
      },
    },
    {
      name: '只有流年是 null',
      testCase: COMPLETE,
      edit: (chart) => {
        chart.liunian = null;
      },
    },
  ])('$name：整塊不出現，其他區塊照常', ({ testCase, edit }) => {
    must(mountCase(COMPLETE, pinia).scope, BLOCK);
    const { scope } = mountCase(testCase, pinia, edit);
    expectAllSections(scope);
    expect(scope.findAll(BLOCK)).toHaveLength(0);
    expect(scope.findAll('[data-luck]')).toHaveLength(0);
    expectNoText(scope, CURRENT_LUCK.heading);
  });
});

describe('陰陽、五行與顏色（T323；FR-055、FR-067、FR-090；US4 #13）', () => {
  it('大運甲申、流年乙巳：大字與旁邊的文字同色', async () => {
    const { scope } = mountCase(COMPLETE, pinia);
    await chooseYear(scope, 2025);
    await chooseLuck(scope, '3');
    const dayun = luckCard(scope, 'dayun');
    const liunian = luckCard(scope, 'liunian');
    expect(coloredTexts(dayun, '天干')).toEqual(['甲陽木 e0']);
    expect(coloredTexts(liunian, '天干')).toEqual(['乙陰木 e0']);
    expect(coloredTexts(dayun, '地支')).toEqual(['申陽金 e3']);
    expect(coloredTexts(liunian, '地支')).toEqual(['巳陰火 e1']);
    // 大字只有干支，陰陽五行另外寫出來。
    for (const [card, characters] of [
      [dayun, ['甲', '申']],
      [liunian, ['乙', '巳']],
    ] as const) {
      expect(card.findAll('.ganzhi-char').map((item) => item.text())).toEqual(characters);
    }
  });

  it('藏干各附五行與十神，五行的文字也上色', async () => {
    const { scope } = mountCase(COMPLETE, pinia);
    await chooseYear(scope, 2025);
    expect(luckText(scope, 'dayun')).toBe('偏財|甲陽木|申陽金|庚金比肩壬水食神戊土偏印');
    expect(luckText(scope, 'liunian')).toBe('正財|乙陰木|巳陰火|丙火七殺庚金比肩戊土偏印');
    expect(coloredTexts(luckCard(scope, 'dayun'), '藏干')).toEqual([
      '庚金 e3',
      '壬水 e4',
      '戊土 e2',
    ]);
    expect(coloredTexts(luckCard(scope, 'liunian'), '藏干')).toEqual([
      '丙火 e1',
      '庚金 e3',
      '戊土 e2',
    ]);
  });
});

describe('標題的年份（T323；FR-090；US4 #13）', () => {
  it('大運寫那一步交運的年份，流年寫選定的年份', async () => {
    const { scope } = mountCase(COMPLETE, pinia);
    // 選「全部」時，大運看 2025 年屬於哪一步。
    await chooseYear(scope, 2025);
    expect(luckHeadings(scope)).toEqual(['大運2017起', '流年2025']);
    await chooseLuck(scope, '3');
    expect(luckHeadings(scope)).toEqual(['大運2017起', '流年2025']);
    await chooseLuck(scope, '4');
    expect(luckHeadings(scope)).toEqual(['大運2027起', '流年2027']);
  });

  it('交運年不唯一時寫「約」與最早的一年；兩張候選命盤各看自己的', async () => {
    // 首步交運：交接前只會在 2033 年，交接後可能在 2033 或 2034 年。
    const wrapper = mountChart(loadFixture(AFTER_LICHUN.fixture), pinia);
    const before = candidateChart(wrapper, 'before_transition');
    const after = candidateChart(wrapper, 'after_transition');
    await chooseLuck(before, '1');
    await chooseLuck(after, '1');
    expect(luckHeadings(before)).toEqual(['大運2033起', '流年2033']);
    expect(luckHeadings(after)).toEqual(['大運約2033起', '流年2033']);
    // 逆行到甲子、順行到丁卯（日主戊）。
    expect(luckText(before, 'dayun')).toBe('七殺|甲陽木|子陽水|癸水正財');
    expect(luckText(after, 'dayun')).toBe('正印|丁陰火|卯陰木|乙木正官');
  });
});

describe('沒有單一干支時只寫原因（FR-062、FR-090；research R-25）', () => {
  it.each([
    { message: '童限', testCase: COMPLETE, year: 1994, luck: 'childhood', liunian: '甲陽木' },
    { message: '此年換運', testCase: COMPLETE, year: 2027, luck: 'all', liunian: '丁陰火' },
    { message: '歸屬未定', testCase: SHICHEN_ONLY, year: 2024, luck: 'all', liunian: '甲陽木' },
    {
      message: '已超出第 10 步大運',
      testCase: COMPLETE,
      year: 2097,
      luck: 'all',
      liunian: '丁陰火',
      // 合成：最後一年整年都在第 10 步之後。
      edit: ({ liunian }: BaziChart) => {
        liunian!.at(-1)!.segments[0]!.attributions = [
          {
            condition: null,
            attribution: { kind: 'out_of_range', step: null },
            dayun_events: [],
          },
        ];
      },
    },
  ])(
    '$message：大運不寫年份，也沒有四項；流年仍寫選定的年份與干支',
    async ({ message, testCase, year, luck, liunian, edit }) => {
      const { scope } = mountCase(testCase, pinia, edit);
      await chooseYear(scope, year);
      await chooseLuck(scope, luck);
      expect(luckHeadings(scope)).toEqual(['大運', `流年${year}`]);
      expect(luckText(scope, 'dayun')).toBe(squash(message));
      expect(termsOf(luckCard(scope, 'dayun'))).toEqual([]);
      expect(luckText(scope, 'liunian').split('|')[1]).toBe(liunian);
    },
  );

  it('命盤沒有選定的那一年：兩格都寫原因，都不寫年份', async () => {
    // 流年在交接前到 2103 年，在交接後只到 2093 年。
    const wrapper = mountChart(loadFixture(CLOCK_CHANGE_DAY.fixture), pinia);
    await chooseYear(candidateChart(wrapper, 'before_transition'), 2103);
    const after = candidateChart(wrapper, 'after_transition');
    expect(luckHeadings(after)).toEqual(['大運', '流年']);
    for (const column of ['dayun', 'liunian'] as const) {
      expect(luckText(after, column)).toBe('這張命盤沒有這一年');
      expect(termsOf(luckCard(after, column))).toEqual([]);
    }
  });
});

describe('日主無法判定（FR-037、FR-038、FR-060；US5 #3）', () => {
  const REASON = '無法判定（夏令時間使日期不唯一）';

  it('十神寫原因；干支與藏干照列，藏干的十神只在最後寫一次原因', async () => {
    const { scope, chart } = mountCase(DAY_UNDETERMINED, pinia);
    await chooseLuck(scope, '1');
    await chooseYear(scope, 1985);
    expect(luckText(scope, 'dayun')).toBe(`${REASON}|辛陰金|未陰土|己土丁火乙木十神${REASON}`);
    expect(luckText(scope, 'liunian')).toBe(`${REASON}|乙陰木|丑陰土|己土癸水辛金十神${REASON}`);
    // 原因取自後端清單的那一筆，不是隨便一筆。
    const index = chart.liunian!.findIndex(({ year }) => year === 1985);
    const paths = (['dayun', 'liunian'] as const).map((column) =>
      luckCard(scope, column)
        .findAll('[data-undetermined]')
        .map((item) => item.attributes('data-undetermined')),
    );
    expect(paths).toEqual([
      ['/dayun/steps/0/stem_ten_god', '/dayun/steps/0/hidden_stems'],
      [`/liunian/${index}/stem_ten_god`, `/liunian/${index}/hidden_stem_ten_gods`],
    ]);
  });
});

describe('改選大運與流年（FR-062；US4 #2、US10 #11）', () => {
  it('只有這一塊跟著變；四柱表的內容完全不變，也沒有送出請求', async () => {
    setToday(2025, 6, 1);
    const submit = vi.spyOn(useChartStore(), 'submit');
    const { scope } = mountCase(COMPLETE, pinia);
    const pillars = section(scope, 'pillars-title').html();
    const shown = () => [...luckHeadings(scope), luckText(scope, 'dayun').split('|')[1]];
    expect(shown()).toEqual(['大運2017起', '流年2025', '甲陽木']);
    await chooseLuck(scope, '4');
    expect(shown()).toEqual(['大運2027起', '流年2027', '乙陰木']);
    await must(scope, 'select[id$="liunian-year"]').setValue('2030');
    expect(shown()).toEqual(['大運2027起', '流年2030', '乙陰木']);
    await chooseLuck(scope, 'childhood');
    expect(luckText(scope, 'dayun')).toBe('童限');
    await chooseYear(scope, 2027);
    expect(luckText(scope, 'dayun')).toBe('此年換運');
    expect(section(scope, 'pillars-title').html()).toBe(pillars);
    expect(globalThis.fetch).not.toHaveBeenCalled();
    expect(submit).not.toHaveBeenCalled();
  });

  it('在大運十年的表點一年，流年跟著換', async () => {
    setToday(2025, 6, 1);
    const { scope } = mountCase(COMPLETE, pinia);
    const button = scope
      .findAll('[data-testid="luck-years"] button')
      .find((item) => item.text().includes('2019'));
    await button!.trigger('click');
    expect(luckHeadings(scope)).toEqual(['大運2017起', '流年2019']);
    // 2019 己亥。
    expect(luckText(scope, 'liunian')).toMatch(/^正印\|己陰土\|亥陰水\|/);
  });
});
