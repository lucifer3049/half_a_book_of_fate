/**
 * T272（一步大運的十年與童限的小運）：FR-062、FR-082、FR-083；US10 #1、#7、#11；ui-content §4。
 *
 * 1988-04-25 的預期值抄自 quickstart §5.7：庚申 2021–2030；童限 1988–1991 的小運庚辰、辛巳、壬午、
 * 癸未（比肩、劫財、食神、傷官）。流年干支依西元年對照六十甲子手寫：2021 辛丑起、1988 戊辰起；
 * 十神以日主庚對照素材 §7。`bazi-us7-9-year-boundary` 是 2025-01-30 立春前出生，流年由虛歲 0 的
 * 2024 年起，與 1988-01-10 出生、流年由 1987 年起是同一種情形（1988-01-10 另在 E2E 驗）。
 */
import { createPinia, setActivePinia, type Pinia } from 'pinia';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { useChartStore } from '../../src/stores/chart';
import { useViewPrefsStore } from '../../src/stores/viewPrefs';
import {
  AFTER_LICHUN,
  DAY_UNDETERMINED,
  DIGEST_CASE,
  HOUR_UNKNOWN,
  MONTH_PILLAR_ONLY,
  SHICHEN_ONLY,
  chooseLuck,
  chooseYear,
  expectBefore,
  expectText,
  loadFixture,
  mountCase,
  mountChart,
  must,
  section,
  setToday,
  squash,
  type ChartCase,
  type Scope,
} from './us5-support';

const YEARS = '[data-testid="luck-years"]';
const XIAOYUN_NOTE =
  '小運是第一步大運開始前，每年另配的一組干支；現代常見做法從時柱的下一組起算，只列出、不判讀。';

let pinia: Pinia;

beforeEach(() => {
  pinia = createPinia();
  setActivePinia(pinia);
  setToday(2026, 12, 25);
  vi.spyOn(globalThis, 'fetch').mockImplementation(() => {
    throw new Error('LuckYears must not send requests');
  });
});

afterEach(() => {
  vi.useRealTimers();
  vi.restoreAllMocks();
});

async function openLuck(testCase: ChartCase, luck: string): Promise<Scope> {
  const { scope } = mountCase(testCase, pinia);
  await chooseLuck(scope, luck);
  return scope;
}

function rowsOf(scope: Scope): string[][] {
  return must(scope, YEARS)
    .findAll('tbody tr')
    .map((row) => row.findAll('th, td').map((cell) => squash(cell.text())));
}

function headersOf(scope: Scope): string[] {
  return must(scope, YEARS)
    .findAll('thead th[scope="col"]')
    .map((header) => header.text());
}

function yearButtons(scope: Scope) {
  return must(scope, YEARS).findAll('tbody button');
}

/** `aria-pressed` 為 true 的年份。 */
function pressedYears(scope: Scope): string[] {
  return yearButtons(scope)
    .filter((button) => button.attributes('aria-pressed') === 'true')
    .map((button) => squash(button.text()).slice(0, 4));
}

/** 年份選單（只列可選的年份）。 */
function listedYears(scope: Scope): string[] {
  return section(scope, 'liunian-title')
    .findAll('select option:not([disabled])')
    .map((option) => option.attributes('value')!);
}

function chosenYear(scope: Scope): string {
  return (must(scope, 'select[id$="liunian-year"]').element as HTMLSelectElement).value;
}

describe('選了某一步（FR-083；US10 #11）', () => {
  it('恰十列，由交運的西元年起：年份與干支、天干十神、虛歲', async () => {
    const scope = await openLuck(DIGEST_CASE, '4');
    expect(headersOf(scope)).toEqual(['年份與干支', '天干十神', '虛歲']);
    expect(rowsOf(scope)).toEqual([
      ['2021辛丑', '劫財', '34'],
      ['2022壬寅', '食神', '35'],
      ['2023癸卯', '傷官', '36'],
      ['2024甲辰', '偏財', '37'],
      ['2025乙巳', '正財', '38'],
      ['2026今年丙午', '七殺', '39'],
      ['2027丁未', '正官', '40'],
      ['2028戊申', '偏印', '41'],
      ['2029己酉', '正印', '42'],
      ['2030庚戌', '比肩', '43'],
    ]);
  });

  it('每一步都是十列', async () => {
    const { scope } = mountCase(DIGEST_CASE, pinia);
    for (let step = 1; step <= 10; step += 1) {
      await chooseLuck(scope, String(step));
      expect(rowsOf(scope), `第 ${step} 步`).toHaveLength(10);
      expect(rowsOf(scope)[0]![0]!.slice(0, 4)).toBe(String(1981 + step * 10));
    }
  });

  it('交運年只知範圍時由最早的一年起', async () => {
    const scope = await openLuck(DAY_UNDETERMINED, '1');
    const rows = rowsOf(scope);
    expect(rows).toHaveLength(10);
    expect(rows[0]![0]).toBe('1981辛酉');
    expect(rows[0]![1]).toBe('無法判定（夏令時間使日期不唯一）');
    // 1991、1992 年都可能還在第 1 步。
    expectText(
      must(scope, '[data-testid="luck-years-later"]'),
      '1991、1992 年換運前仍屬這一步，可在年份選單選到。',
    );
  });

  it('位置在大運的選擇之下、流年明細之上；其他各步的年份不列', async () => {
    const scope = await openLuck(DIGEST_CASE, '4');
    const table = must(scope, YEARS);
    expectBefore(must(section(scope, 'dayun-title'), 'fieldset'), table);
    expectBefore(table, must(scope, '[data-testid="liunian-detail"]'));
    expect(scope.findAll(YEARS)).toHaveLength(1);
  });

  it('點年份等同在年份選單選它；選定的一年以 aria-pressed 標出，不送出請求', async () => {
    const submit = vi.spyOn(useChartStore(), 'submit');
    const scope = await openLuck(DIGEST_CASE, '4');
    expect(pressedYears(scope)).toEqual(['2026']);
    await yearButtons(scope)[4]!.trigger('click');
    expect(useViewPrefsStore().selectedLiunianYear).toBe(2025);
    expect(pressedYears(scope)).toEqual(['2025']);
    expect(chosenYear(scope)).toBe('2025');
    expectText(must(scope, '[data-testid="liunian-detail"]'), '2025 年・乙巳');
    for (const button of yearButtons(scope)) {
      expect(button.attributes('type')).toBe('button');
      expect(['true', 'false']).toContain(button.attributes('aria-pressed'));
    }
    expect(globalThis.fetch).not.toHaveBeenCalled();
    expect(submit).not.toHaveBeenCalled();
  });

  it('第十一年在表下說明，仍可在年份選單選到', async () => {
    const scope = await openLuck(DIGEST_CASE, '4');
    expect(squash(must(scope, '[data-testid="luck-years-later"]').text())).toBe(
      squash('2031 年換運前仍屬這一步，可在年份選單選到。'),
    );
    expect(listedYears(scope).at(-1)).toBe('2031');
    await must(scope, 'select[id$="liunian-year"]').setValue('2031');
    expect(pressedYears(scope)).toEqual([]);
    expect(rowsOf(scope)).toHaveLength(10);
  });

  it('年份選單在十年之後沒有年份：不寫那一句', async () => {
    // 合成：交運恰在元旦，2031 年整年屬下一步。
    const { scope } = mountCase(DIGEST_CASE, pinia, (chart) => {
      const entry = chart.liunian!.find(({ year }) => year === 2031)!;
      entry.segments = [entry.segments.at(-1)!];
    });
    await chooseLuck(scope, '4');
    expect(listedYears(scope).at(-1)).toBe('2030');
    expect(rowsOf(scope)).toHaveLength(10);
    expect(scope.findAll('[data-testid="luck-years-later"]')).toHaveLength(0);
  });

  it('選「全部」不列表格，用年份選單', async () => {
    const scope = await openLuck(DIGEST_CASE, 'all');
    expect(scope.findAll(YEARS)).toHaveLength(0);
    expect(listedYears(scope)).toHaveLength(104);
  });
});

describe('選童限：各年的小運（FR-082；US10 #1）', () => {
  it('列有小運的各年，多一欄小運與固定說明', async () => {
    const scope = await openLuck(DIGEST_CASE, 'childhood');
    expect(headersOf(scope)).toEqual(['年份與干支', '天干十神', '虛歲', '小運']);
    expect(rowsOf(scope)).toEqual([
      ['1988戊辰', '偏印', '1', '庚辰比肩'],
      ['1989己巳', '正印', '2', '辛巳劫財'],
      ['1990庚午', '比肩', '3', '壬午食神'],
      ['1991辛未', '劫財', '4', '癸未傷官'],
    ]);
    expectText(must(scope, YEARS), XIAOYUN_NOTE);
    expect(scope.findAll('[data-testid="luck-years-later"]')).toHaveLength(0);
  });

  it('小運無法判定：仍列虛歲 1 起的各年，沒有小運欄，改寫一行原因（US10 #7）', async () => {
    const scope = await openLuck(HOUR_UNKNOWN, 'childhood');
    expect(headersOf(scope)).toEqual(['年份與干支', '天干十神', '虛歲']);
    expect(rowsOf(scope).map((row) => row[0]!.slice(0, 4))).toEqual([
      '1996',
      '1997',
      '1998',
      '1999',
      '2000',
      '2001',
      '2002',
    ]);
    expect(squash(must(scope, `${YEARS} [data-undetermined="/xiaoyun"]`).text())).toBe(
      '小運無法判定（時辰不詳）',
    );
    expect(must(scope, YEARS).text()).not.toContain('只列出、不判讀');
  });

  it('虛歲 0 的年份不列在表格，仍可在年份選單選到', async () => {
    const response = loadFixture('bazi-us7-9-year-boundary');
    setToday(2040, 6, 1);
    const wrapper = mountChart(response, pinia);
    await chooseLuck(wrapper, 'childhood');
    expect(rowsOf(wrapper).map((row) => row[2])).toEqual(['1', '2']);
    expect(listedYears(wrapper)).toEqual(['2024', '2025', '2026']);
    // 2040 年不在童限：預選虛歲 1 的 2025 年，不是清單上的第一年。
    expect(chosenYear(wrapper)).toBe('2025');
    await must(wrapper, 'select#liunian-year').setValue('2024');
    expect(pressedYears(wrapper)).toEqual([]);
    expectText(must(wrapper, '[data-testid="liunian-detail"]'), '2024 年');
  });

  it('已選的年份在童限內就沿用，包含虛歲 0；否則先選今年', async () => {
    setToday(2026, 3, 1);
    const wrapper = mountChart(loadFixture('bazi-us7-9-year-boundary'), pinia);
    await chooseYear(wrapper, 2024);
    await chooseLuck(wrapper, 'childhood');
    expect(chosenYear(wrapper)).toBe('2024');
    await chooseLuck(wrapper, '3');
    expect(chosenYear(wrapper)).toBe('2046');
    await chooseLuck(wrapper, 'childhood');
    expect(chosenYear(wrapper)).toBe('2026');
  });

  it('只有一年小運也照列', async () => {
    const scope = await openLuck(SHICHEN_ONLY, 'childhood');
    // 2024 甲辰，日主戊見甲為七殺；小運庚申為食神。
    expect(rowsOf(scope)).toEqual([['2024甲辰', '七殺', '1', '庚申食神']]);
  });
});

it('大運無法判定：沒有這張表', () => {
  const { scope } = mountCase(MONTH_PILLAR_ONLY, pinia);
  expect(scope.findAll(YEARS)).toHaveLength(0);
});

it('候選命盤的表格名稱分得出是哪一張', async () => {
  const { scope } = mountCase(AFTER_LICHUN, pinia);
  await chooseLuck(scope, '1');
  expect(must(scope, `${YEARS} caption`).text()).toContain('交接後');
});
