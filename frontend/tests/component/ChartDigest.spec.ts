/**
 * T271：摘要卡（FR-078、FR-079；US10 #3、#6、#8；contracts/ui-content.md §2）。
 *
 * 以 ChartView 掛載合成 fixture，裝置日期固定。預期值抄自 quickstart §5.7 與 US10；其餘依規則手寫：
 * 1988-04-25 的大運每步十年、首步 1991 年，所以 2026 年是第 4 步庚申（2021–2031），2026 年是丙午；
 * `bazi-us7-9-*` 是 2025-01-30（立春前、農曆正月初一後），立春年仍是甲辰，生肖屬龍。
 */
import { createPinia, setActivePinia, type Pinia } from 'pinia';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import {
  AFTER_LICHUN,
  BEFORE_LICHUN,
  COMPLETE,
  DAY_UNDETERMINED,
  DIGEST_CASE,
  MONTH_PILLAR_ONLY,
  SHICHEN_ONLY,
  ZHONGQI_CHANGE,
  candidateChart,
  loadFixture,
  mountCase,
  mountChart,
  must,
  setToday,
  squash,
  type BaziChart,
  type ChartCase,
  type Scope,
} from './us5-support';

const DIGEST = '[data-testid="chart-digest"]';

let pinia: Pinia;

beforeEach(() => {
  pinia = createPinia();
  setActivePinia(pinia);
  setToday(2026, 12, 25);
  vi.spyOn(globalThis, 'fetch').mockImplementation(() => {
    throw new Error('ChartDigest must not send requests');
  });
});

afterEach(() => {
  vi.useRealTimers();
  vi.restoreAllMocks();
});

/** 摘要的每一項：名稱、內容與旁註。 */
function itemsOf(scope: Scope): [term: string, value: string, note: string][] {
  const list = must(scope, `${DIGEST} dl`);
  return list.findAll('div').map((item) => {
    const note = item.find('small');
    const noteText = note.exists() ? squash(note.text()) : '';
    const text = squash(must(item, 'dd').text());
    return [
      must(item, 'dt').text(),
      noteText ? text.slice(0, text.length - noteText.length) : text,
      noteText,
    ];
  });
}

function itemOf(scope: Scope, term: string): [value: string, note: string] {
  const found = itemsOf(scope).find(([name]) => name === term);
  expect(found, `摘要應有「${term}」`).toBeDefined();
  return [found![1], found![2]];
}

function digestOf(testCase: ChartCase, edit?: (chart: BaziChart) => void): Scope {
  return mountCase(testCase, pinia, edit).scope;
}

describe('摘要卡（FR-078）', () => {
  it('標題「摘要」，恰五項，次序與內容固定', () => {
    const scope = digestOf(DIGEST_CASE);
    expect(must(scope, `${DIGEST} h2`).text()).toBe('摘要');
    expect(itemsOf(scope)).toEqual([
      ['日主', '庚金', ''],
      ['生肖', '龍', '以立春換年'],
      ['星座', '金牛座', ''],
      ['目前大運', '庚申', '2021–2031年'],
      ['今年流年', '丙午', '2026年，立春起'],
    ]);
    expect(globalThis.fetch).not.toHaveBeenCalled();
  });

  it.each([1987, 2092])('裝置的年份 %i 不在流年清單：只有前三項', (year) => {
    setToday(year, 6, 1);
    expect(itemsOf(digestOf(DIGEST_CASE)).map(([term]) => term)).toEqual(['日主', '生肖', '星座']);
  });

  it('目前大運看裝置此刻，不跟著選擇的大運與流年', async () => {
    setToday(2027, 8, 25);
    const { scope, wrapper } = mountCase(COMPLETE, pinia);
    // 第 4 步乙酉在 2027-08-26 18:00 交運。
    expect(itemOf(scope, '目前大運')).toEqual(['甲申', '2017–2027年']);
    await must(scope, 'input[type="radio"][value="6"]').setValue(true);
    expect(itemOf(scope, '目前大運')).toEqual(['甲申', '2017–2027年']);
    expect(itemOf(scope, '今年流年')).toEqual(['丁未', '2027年，立春起']);
    wrapper.unmount();
    setToday(2027, 8, 27);
    expect(itemOf(digestOf(COMPLETE), '目前大運')).toEqual(['乙酉', '2027–2037年']);
  });

  it('童限只寫「童限」', () => {
    setToday(1990, 6, 1);
    expect(itemOf(digestOf(DIGEST_CASE), '目前大運')).toEqual(['童限', '']);
  });

  it('交運時刻落在可能的範圍內：寫「歸屬未定」', () => {
    setToday(2024, 2, 9);
    const scope = digestOf(SHICHEN_ONLY);
    expect(itemOf(scope, '目前大運')).toEqual(['歸屬未定', '']);
    expect(itemOf(scope, '今年流年')).toEqual(['甲辰', '2024年，立春起']);
  });

  it('大運的起訖年份只知範圍時寫「約」，取最早的起訖（QA18-002）', () => {
    // 1979 年出生、逆行，首步 1981 或 1982 年交運。
    setToday(1985, 6, 1);
    expect(itemOf(digestOf(DAY_UNDETERMINED), '目前大運')).toEqual(['辛未', '約1981–1991年']);
  });

  it.each(['start', 'end'] as const)('只有 %s 是範圍時也寫「約」（QA18-002）', (side) => {
    const scope = digestOf(DIGEST_CASE, (chart) => {
      const range = chart.dayun!.steps[3]!.year_range[side];
      range.latest = range.earliest + 1;
      range.is_unique = false;
    });
    expect(itemOf(scope, '目前大運')).toEqual(['庚申', '約2021–2031年']);
  });

  it('無法判定的項目寫明原因，不留空白', () => {
    expect(itemOf(digestOf(DAY_UNDETERMINED), '日主')).toEqual([
      '無法判定（夏令時間使日期不唯一）',
      '',
    ]);
    const scope = digestOf(MONTH_PILLAR_ONLY, (chart) => {
      chart.zodiac_branch = null;
      chart.undetermined_fields.push({
        path: '/zodiac_branch',
        reason: 'LICHUN_YEAR_UNDETERMINED',
        upstream_code: 'DATE_AMBIGUOUS_UNDER_DST',
      });
    });
    const reason = '無法判定（夏令時間使日期不唯一）';
    for (const term of ['日主', '生肖', '目前大運', '今年流年']) {
      expect(itemOf(scope, term), term).toEqual([reason, '']);
    }
    expect(itemsOf(scope)).toHaveLength(5);
  });
});

describe('生肖與星座（FR-079）', () => {
  it('可能的時間內有節氣交接：兩個星座都列出', () => {
    expect(itemOf(digestOf(ZHONGQI_CHANGE), '星座')).toEqual([
      '牡羊座或金牛座',
      '可能的時間內有節氣交接',
    ]);
  });

  it('年界改為農曆時年柱不同，生肖不變，也只顯示一個', () => {
    for (const fixture of ['bazi-us7-9-year-boundary', 'bazi-us7-9-lunar-new-year']) {
      const wrapper = mountChart(loadFixture(fixture), pinia);
      expect(itemOf(wrapper, '生肖'), fixture).toEqual(['龍', '以立春換年']);
      expect(must(wrapper, DIGEST).text(), fixture).not.toContain('蛇');
      wrapper.unmount();
    }
  });

  it('候選命盤各有一張摘要，立春前後的生肖不同', () => {
    const wrapper = mountChart(loadFixture(BEFORE_LICHUN.fixture), pinia);
    expect(wrapper.findAll(DIGEST)).toHaveLength(2);
    expect(itemOf(candidateChart(wrapper, BEFORE_LICHUN.condition!), '生肖')[0]).toBe('兔');
    expect(itemOf(candidateChart(wrapper, AFTER_LICHUN.condition!), '生肖')[0]).toBe('龍');
  });
});

describe('「這些是什麼？」（FR-078）', () => {
  it('預設收合，文字固定', () => {
    const details = must(digestOf(DIGEST_CASE), `${DIGEST} details`);
    expect((details.element as HTMLDetailsElement).open).toBe(false);
    expect(must(details, 'summary').text()).toBe('這些是什麼？');
    const terms = details
      .findAll('dl > div')
      .map((item) => [must(item, 'dt').text(), must(item, 'dd').text()]);
    expect(terms).toEqual([
      ['日主', '日柱的天干，八字用它代表本人。'],
      ['生肖', '這裡以立春換年，是八字現代常見做法；民間多從農曆正月初一換。'],
      ['星座', '依出生時太陽的位置，每 30 度一座；和八字無關，只供對照。'],
      ['大運、流年', '大運十年一組，流年一年一組，用來標記時間。'],
    ]);
  });

  it('沒有強弱、吉凶或斷言字樣', () => {
    const text = must(digestOf(DIGEST_CASE), DIGEST).text();
    for (const word of ['強', '弱', '吉', '凶', '命好', '注定', '壽']) {
      expect(text).not.toContain(word);
    }
  });
});
