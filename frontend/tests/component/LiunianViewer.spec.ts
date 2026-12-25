/**
 * T117（LiunianViewer）：流年檢視（FR-058、FR-062；SC-015；US4 #3；US3 #7、#11、#12、#13）。
 *
 * - 選擇流年範圍內任一年，顯示干支、天干十神、所屬大運分段（起訖時刻與歸屬）與事件。
 * - 天剋地沖分「歲剋日」「日剋歲」兩向顯示；與原局的事件整年另列一次。
 * - 依裝置當前日期預選當年，只影響顯示、不觸發請求。
 *
 * 資料來源：`bazi-18-1-default.json`（素材 2.4.6 §18.1 示範命盤）。預期值抄自 spec US3 #7（2024 甲辰、
 * 偏財、甲庚天干相沖對年干日干、辰辰自刑對日支）、#11（2006 丙戌、歲剋日、無日剋歲）、
 * #12（1994 甲戌、日剋歲、無歲剋日、另列反吟）與 fixture 字面值（1997 換運年：童限段
 * 1997-01-01 00:00 至 1997-08-26 18:00，其後屬第 1 步大運壬午；流年 1990–2097 共 108 年）。
 *
 * T146（FR-034、FR-038、FR-060、FR-062；US5 #1、#3、#6）：歸屬未定段與不可判定的十神。以 ChartView
 * 掛載 US5 合成 fixture（tasks T145），原因取自所屬命盤的 `undetermined_fields`。預期值抄自 spec
 * US5 #1（交運界限 2002-07-09 01:00 至 2002-11-07 00:00；之前童限、之後第 1 步乙未；午未六合只在
 * 已交運）、US5 #6（2 月 4 日 14:00 與 2 月 14 日 14:00），其餘手算，見各測試內註解。
 *
 * T211（FR-062、FR-074；US3 #10、US9 #6；research R-25）：大運選擇限定流年清單；預設選擇以固定時鐘
 * 測試五種情形；候選命盤共用流年、大運各選各的。每步十年，首步交運年抄自上列各命盤：
 * 18.1 是 1997 年、US5 #6 是 2024 年；`bazi-us5-2-clock-change-candidates`（1993 年紐約）交接前首步
 * 2003 年、交接後首步 1993 年，所以 2025 年各是第 3 步與第 4 步。
 *
 * T272（FR-062；US10 #1）：選童限時的預選。18.1 在 1990 年 5 月出生，虛歲 1 是 1990 年。
 *
 * T322（FR-037、FR-089；US4 #2、US10 #12；contracts/ui-content.md §10）：事件寫成「流年…、年干…」與
 * 「流年…、大運…」，另加一句年份說明。2025 乙巳手算：乙庚五合（年干、日干）、乙辛相沖（月干、時干）；
 * 對第 3 步甲申是巳申六合、三刑、六破，後端把大運列在前面，畫面先寫流年。
 */
import { createPinia, setActivePinia, type Pinia } from 'pinia';
import { afterEach, beforeEach, describe, expect, it, vi, type MockInstance } from 'vitest';
import { useChartStore } from '../../src/stores/chart';
import { useViewPrefsStore } from '../../src/stores/viewPrefs';
import {
  CLOCK_CHANGE_DAY,
  COMPLETE,
  DAY_UNDETERMINED,
  HOUR_UNKNOWN,
  SHICHEN_ONLY,
  candidateChart,
  chooseLuck,
  chooseYear,
  expectBefore,
  expectNoText,
  expectText,
  factOf,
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

let pinia: Pinia;
let fetchSpy: MockInstance<typeof fetch>;

beforeEach(() => {
  pinia = createPinia();
  setActivePinia(pinia);
  fetchSpy = vi.spyOn(globalThis, 'fetch').mockImplementation(() => {
    throw new Error('LiunianViewer must not send requests');
  });
});

afterEach(() => {
  vi.useRealTimers();
  vi.restoreAllMocks();
});

/** 流年清單受大運選擇限定，所以掛載整張命盤。 */
function mountViewer() {
  return mountCase(COMPLETE, pinia).wrapper;
}

async function selectYear(wrapper: ReturnType<typeof mountViewer>, year: number) {
  await chooseYear(wrapper, year);
}

function natalSection(wrapper: ReturnType<typeof mountViewer>) {
  const section = wrapper.find('[data-testid="liunian-natal-events"]');
  if (!section.exists()) throw new Error('natal events section not rendered');
  return section;
}

describe('LiunianViewer（T117）', () => {
  it('年份選單有標籤，選「全部」時涵蓋後端回傳的全部流年（1990–2097）', async () => {
    const wrapper = mountViewer();
    await chooseLuck(wrapper, 'all');
    const select = wrapper.find('select#liunian-year');
    expect(select.exists()).toBe(true);
    expect(wrapper.find('label[for="liunian-year"]').text()).toContain('流年');
    const values = select.findAll('option').map((o) => o.attributes('value'));
    expect(values).toHaveLength(108);
    expect(values[0]).toBe('1990');
    expect(values[107]).toBe('2097');
  });

  it('US3 #11：2006 丙戌，顯示「天剋地沖（歲剋日）」，不顯示「日剋歲」', async () => {
    const wrapper = mountViewer();
    await selectYear(wrapper, 2006);
    const detail = wrapper.find('[data-testid="liunian-detail"]');
    expect(detail.text()).toContain('丙戌');
    expect(detail.text()).toContain('七殺');
    const natal = natalSection(wrapper).text();
    expect(squash(natal)).toContain('天剋地沖（歲剋日）：流年丙戌、日柱庚辰');
    expect(natal).not.toContain('天剋地沖（日剋歲）');
    expect(natal).not.toContain('反吟');
    expect(detail.text()).toContain('第 1 步大運');
    expect(detail.text()).toContain('壬午');
  });

  it('US3 #12：1994 甲戌，顯示「天剋地沖（日剋歲）」與反吟並存，不顯示「歲剋日」', async () => {
    const wrapper = mountViewer();
    await selectYear(wrapper, 1994);
    const detail = wrapper.find('[data-testid="liunian-detail"]');
    expect(detail.text()).toContain('甲戌');
    expect(detail.text()).toContain('偏財');
    expect(detail.text()).toContain('童限');
    const natal = natalSection(wrapper).text();
    expect(squash(natal)).toContain('天剋地沖（日剋歲）：流年甲戌、日柱庚辰');
    expect(natal).not.toContain('天剋地沖（歲剋日）');
    expect(squash(natal)).toContain('反吟：流年甲戌、日柱庚辰');
  });

  it('天剋地沖兩向分欄：各自成為獨立的事件項目', async () => {
    const wrapper = mountViewer();
    await selectYear(wrapper, 1994);
    const items = natalSection(wrapper).findAll('li');
    const tkdc = items.filter((li) => li.text().includes('天剋地沖'));
    expect(tkdc).toHaveLength(1);
    expect(tkdc[0]!.text()).toContain('日剋歲');
  });

  it('US3 #7：2024 甲辰偏財；天干相沖對年干、日干，辰辰自刑對日支，每筆附參與干支與位置', async () => {
    const wrapper = mountViewer();
    await selectYear(wrapper, 2024);
    const detail = wrapper.find('[data-testid="liunian-detail"]');
    expect(detail.text()).toContain('甲辰');
    expect(detail.text()).toContain('偏財');
    const items = natalSection(wrapper).findAll('li');
    const clashes = items.filter((li) => li.text().includes('天干相沖'));
    expect(clashes).toHaveLength(2);
    expect(squash(clashes[0]!.text())).toBe('天干相沖：流年甲、年干庚');
    expect(squash(clashes[1]!.text())).toBe('天干相沖：流年甲、日干庚');
    const self = items.filter((li) => li.text().includes('自刑'));
    expect(self).toHaveLength(1);
    expect(squash(self[0]!.text())).toBe('自刑：流年辰、日支辰');
  });

  it('US3 #13：換運年 1997 分兩段，各標所屬大運與起訖時刻；原局事件整年只列一次', async () => {
    const wrapper = mountViewer();
    await selectYear(wrapper, 1997);
    const detail = wrapper.find('[data-testid="liunian-detail"]');
    expect(detail.text()).toContain('換運年');
    const segments = wrapper.findAll('[data-testid="liunian-segment"]');
    expect(segments).toHaveLength(2);
    expect(segments[0]!.text()).toContain('1997-01-01 00:00');
    expect(segments[0]!.text()).toContain('1997-08-26 18:00');
    expect(segments[0]!.text()).toContain('童限');
    expect(segments[1]!.text()).toContain('1997-08-26 18:00');
    expect(segments[1]!.text()).toContain('1998-01-01 00:00');
    expect(segments[1]!.text()).toContain('第 1 步大運');
    expectText(segments[1]!, '天干五合：流年丁、大運壬');
    expectText(segments[1]!, '六害：流年丑、大運午');
    for (const segment of segments) expect(segment.text()).not.toContain('六破');
    const natal = natalSection(wrapper);
    expect(natal.findAll('li').map((li) => squash(li.text()))).toEqual([
      '六害：流年丑、年支午',
      '六破：流年丑、日支辰',
    ]);
  });

  it('依裝置日期預選當年；預選只影響顯示，不觸發請求', async () => {
    vi.useFakeTimers({ toFake: ['Date'] });
    vi.setSystemTime(new Date(2024, 5, 1, 12, 0, 0));
    const chart = useChartStore();
    const submitSpy = vi.spyOn(chart, 'submit');
    const prefs = useViewPrefsStore();
    const wrapper = mountViewer();
    await wrapper.vm.$nextTick();
    expect((wrapper.find('select#liunian-year').element as HTMLSelectElement).value).toBe('2024');
    expect(prefs.selectedLiunianYear).toBe(2024);
    expect(wrapper.find('[data-testid="liunian-detail"]').text()).toContain('甲辰');
    await selectYear(wrapper, 2006);
    expect(prefs.selectedLiunianYear).toBe(2006);
    expect(fetchSpy).not.toHaveBeenCalled();
    expect(submitSpy).not.toHaveBeenCalled();
  });

  it('已有選定年份時沿用，不以當年覆蓋', () => {
    vi.useFakeTimers({ toFake: ['Date'] });
    vi.setSystemTime(new Date(2024, 5, 1, 12, 0, 0));
    useViewPrefsStore().selectLiunianYear(1994);
    const wrapper = mountViewer();
    expect((wrapper.find('select#liunian-year').element as HTMLSelectElement).value).toBe('1994');
  });

  it('沒有吉凶、喜忌或斷言字樣（US4 #3）', async () => {
    const wrapper = mountViewer();
    for (const year of [1994, 1997, 2006, 2024]) {
      await selectYear(wrapper, year);
      for (const word of ['吉凶', '喜忌', '用神', '喜神', '忌神', '大吉', '大凶']) {
        expect(wrapper.text()).not.toContain(word);
      }
    }
  });
});

describe('流年歸屬未定段（T146；FR-062；US5 #1、#6）', () => {
  /** 切到該年，回傳這一年的明細與各段。 */
  async function openYear(testCase: ChartCase, year: number) {
    const { scope } = mountCase(testCase, pinia);
    await chooseYear(scope, year);
    const detail = must(scope, '[data-testid="liunian-detail"]');
    expectText(detail, `${year} 年`);
    return { detail, segments: detail.findAll('[data-testid="liunian-segment"]') };
  }

  /** 2002 壬午年：第 1 步交運在年中，三段依序為已定、未定、已定。 */
  async function open2002() {
    const { detail, segments } = await openYear(HOUR_UNKNOWN, 2002);
    expect(segments.map((segment) => segment.attributes('data-status'))).toEqual([
      'determined',
      'undetermined',
      'determined',
    ]);
    const options = segments[1]!.findAll('[data-testid="segment-option"]');
    expect(options.map((option) => option.attributes('data-condition'))).toEqual([
      'not_yet_changed',
      'already_changed',
    ]);
    return {
      detail,
      first: segments[0]!,
      undetermined: segments[1]!,
      last: segments[2]!,
      notYet: options[0]!,
      already: options[1]!,
    };
  }

  it('2002 壬午年分三段：童限、歸屬未定、第 1 步大運乙未，各標起訖', async () => {
    const { detail, first, undetermined, last } = await open2002();
    expectText(detail, '2002 年・壬午');
    expectText(first, '2002-01-01 00:00 至 2002-07-09 01:00');
    expectText(first, '童限');
    expectText(undetermined, '2002-07-09 01:00 至 2002-11-07 00:00');
    expectText(last, '2002-11-07 00:00 至 2003-01-01 00:00');
    expectText(last, '第 1 步大運（乙未）');
    expectText(last, '地支六合：流年午、大運未');
  });

  it('未定段標「歸屬未定」、原因與會改變的內容；已定段不標', async () => {
    const { first, undetermined, last } = await open2002();
    // 流年自 1996 起，2002 的索引是 6。
    expect(undetermined.attributes('data-undetermined')).toBe('/liunian/6/segments/1');
    expectText(undetermined, '歸屬未定');
    expectText(undetermined, '原因：交運時刻只知區間（時辰不詳）');
    expectText(undetermined, '會隨實際交運時刻改變的，是所屬大運與大運事件；與原局的事件不變。');
    for (const segment of [first, last]) {
      expect(segment.attributes('data-undetermined')).toBeUndefined();
      expectNoText(segment, '歸屬未定');
      expect(segment.findAll('[data-testid="segment-option"]')).toHaveLength(0);
    }
  });

  it('兩種可能各自列出所屬大運與事件，中間以「或」隔開；六合只在「若已交運」', async () => {
    const { undetermined, notYet, already } = await open2002();
    expectText(notYet, '若尚未交運');
    expectText(notYet, '所屬大運：童限');
    expectText(notYet, '大運事件：沒有');
    expectNoText(notYet, '六合');
    expectText(already, '若已交運');
    expectText(already, '所屬大運：第 1 步大運（乙未）');
    expectText(already, '大運事件：');
    expectText(already, '地支六合：流年午、大運未');
    expectNoText(already, '大運事件：沒有');
    expect(squash(undetermined.text())).toContain(
      `${squash(notYet.text())}或${squash(already.text())}`,
    );
  });

  it('兩種可能的標記相同，不標示哪一個較可能', async () => {
    const { undetermined, notYet, already } = await open2002();
    expect(already.classes()).toEqual(notYet.classes());
    for (const word of ['較可能', '建議', '推薦']) expectNoText(undetermined, word);
    expect(
      undetermined.findAll('input, details, [aria-selected], [aria-current], [hidden]'),
    ).toHaveLength(0);
  });

  it('與原局的事件整年只列一次，不在任何一段之內', async () => {
    const { detail, first, undetermined, last } = await open2002();
    const natal = detail.findAll('[data-testid="liunian-natal-events"]');
    expect(natal).toHaveLength(1);
    // 壬午對年柱丙子：壬丙相沖、子午相沖，為反吟。
    for (const event of ['天干相沖', '六沖', '反吟']) {
      expectText(natal[0]!, event);
      for (const segment of [first, undetermined, last]) expectNoText(segment, event);
    }
    expect(natal[0]!.element.closest('[data-testid="liunian-segment"]')).toBeNull();
  });

  it('2102 壬戌年：第 10 步大運何時結束未定，會改變的是結束時刻之後的歸屬', async () => {
    // 首步乙未 2002 年起，第 10 步甲辰，百年後 2102 年結束；辰、戌相沖。
    const { segments } = await openYear(HOUR_UNKNOWN, 2102);
    const undetermined = segments.filter(
      (item) => item.attributes('data-status') === 'undetermined',
    );
    expect(undetermined).toHaveLength(1);
    const segment = undetermined[0]!;
    expectText(segment, '2102-07-09 01:00 至 2102-11-07 00:00');
    expectText(segment, '歸屬未定');
    expectText(segment, '原因：第 10 步大運的結束時刻只知區間（時辰不詳）');
    expectText(
      segment,
      '會隨第 10 步大運的實際結束時刻改變的，是所屬大運與大運事件；與原局的事件不變。',
    );
    const options = segment.findAll('[data-testid="segment-option"]');
    expect(options).toHaveLength(2);
    expectText(options[0]!, '若第 10 步大運尚未結束');
    expectText(options[0]!, '所屬大運：第 10 步大運（甲辰）');
    expectText(options[0]!, '六沖：流年戌、大運辰');
    expectText(options[1]!, '若第 10 步大運已結束');
    expectText(options[1]!, '所屬大運：已超出第 10 步大運');
    expectText(options[1]!, '大運事件：沒有');
    // 結束界不算換運（FR-034），條件不寫成交運。
    for (const option of options) expectNoText(option, '交運');
  });

  it('只知時辰：未定段的原因是「只知時辰」（US5 #6）', async () => {
    const { segments } = await openYear(SHICHEN_ONLY, 2024);
    expect(segments).toHaveLength(3);
    const segment = segments[1]!;
    expect(segment.attributes('data-status')).toBe('undetermined');
    expectText(segment, '2024-02-04 14:00 至 2024-02-14 14:00');
    expectText(segment, '原因：交運時刻只知區間（只知時辰）');
  });

  it('日主不明：天干與藏干十神寫無法判定，藏干照列、原因只寫一次（US5 #3）', async () => {
    // 1986 丙寅，寅藏甲丙戊；流年自 1979 起，索引是 7。
    const { detail } = await openYear(DAY_UNDETERMINED, 1986);
    const stem = factOf(detail, '天干十神');
    expect(squash(must(stem, '[data-undetermined="/liunian/7/stem_ten_god"]').text())).toBe(
      '無法判定（夏令時間使日期不唯一）',
    );
    const hidden = factOf(detail, '藏干十神');
    expect(
      squash(must(hidden, '[data-undetermined="/liunian/7/hidden_stem_ten_gods"]').text()),
    ).toBe('十神無法判定（夏令時間使日期不唯一）');
    for (const name of ['甲', '丙', '戊']) expectText(hidden, name);
    expect(hidden.text().split('無法判定')).toHaveLength(2);
  });
});

describe('事件的寫法與年份說明（T322；FR-089；US10 #12）', () => {
  it('2025 乙巳：與原局四筆、與第 3 步甲申三筆，次序照後端，都先寫流年', async () => {
    const wrapper = mountViewer();
    await selectYear(wrapper, 2025);
    const natal = natalSection(wrapper).findAll('li');
    expect(natal.map((li) => squash(li.text()))).toEqual([
      '天干五合：流年乙、年干庚',
      '天干五合：流年乙、日干庚',
      '天干相沖：流年乙、月干辛',
      '天干相沖：流年乙、時干辛',
    ]);
    const segments = wrapper.findAll('[data-testid="liunian-segment"]');
    expect(segments.map((segment) => squash(segment.text()))).toEqual([
      squash(`2025-01-01 00:00 至 2026-01-01 00:00 第 3 步大運（甲申）
        地支六合：流年巳、大運申
        三刑（兩兩）：流年巳、大運申
        六破：流年巳、大運申`),
    ]);
  });

  it('標題之下說明年份、干支與所屬大運各從何時算起', async () => {
    const wrapper = mountViewer();
    await selectYear(wrapper, 2024);
    const detail = must(wrapper, '[data-testid="liunian-detail"]');
    const note = must(detail, '[data-testid="liunian-year-note"]');
    expect(squash(note.text())).toBe(
      '年份按西元年列出；干支從當年立春起算，立春前仍屬前一年的干支。所屬大運以交運時刻分段。',
    );
    expectBefore(must(detail, 'h3'), note);
    expectBefore(note, must(detail, 'dl'));
  });
});

/** 流年選單上可選的年份；「請選擇流年」不算。 */
function listedYears(scope: Scope): number[] {
  return section(scope, 'liunian-title')
    .findAll('select option:not([disabled])')
    .map((option) => Number(option.attributes('value')));
}

function chosenLuck(scope: Scope): string | undefined {
  const checked = section(scope, 'dayun-title')
    .findAll('input[type="radio"]')
    .find((input) => (input.element as HTMLInputElement).checked);
  return checked?.attributes('value');
}

function chosenYear(scope: Scope): string {
  return (must(scope, 'select[id$="liunian-year"]').element as HTMLSelectElement).value;
}

/** 四柱表大運欄或流年欄的文字，從上到下。 */
function luckColumn(scope: Scope, column: 'dayun' | 'liunian'): string {
  const cells = section(scope, 'pillars-title').findAll(`tbody [data-luck="${column}"]`);
  expect(cells.length).toBeGreaterThan(0);
  return cells.map((cell) => squash(cell.text())).join('|');
}

describe('預設選擇（T211；R-25；US9 #6）', () => {
  it.each([
    // 2025 乙巳年整年屬第 3 步甲申（2017-08-26 至 2027-08-26）。
    { name: '一般', testCase: COMPLETE, today: [2025, 6, 1], luck: '3', year: 2025 },
    // 2027 年 8 月 26 日 18:00 換到第 4 步乙酉。
    { name: '換運年、交運前', testCase: COMPLETE, today: [2027, 8, 25], luck: '3', year: 2027 },
    { name: '換運年、交運後', testCase: COMPLETE, today: [2027, 8, 27], luck: '4', year: 2027 },
    { name: '童限', testCase: COMPLETE, today: [1995, 6, 1], luck: 'childhood', year: 1995 },
    // US5 #6：2024 年 2 月 4 日 14:00 至 14 日 14:00 歸屬未定，之後第 1 步。
    { name: '歸屬未定', testCase: SHICHEN_ONLY, today: [2024, 2, 9], luck: 'all', year: 2024 },
    { name: '未定段之後', testCase: SHICHEN_ONLY, today: [2024, 6, 1], luck: '1', year: 2024 },
    { name: '超出範圍', testCase: COMPLETE, today: [2100, 6, 1], luck: 'all', year: 1990 },
  ] as const)('$name：$today → 大運 $luck、流年 $year', ({ testCase, today, luck, year }) => {
    setToday(...(today as unknown as [number, number, number]));
    const { scope } = mountCase(testCase, pinia);
    expect(chosenLuck(scope)).toBe(luck);
    expect(chosenYear(scope)).toBe(String(year));
    expect(fetchSpy).not.toHaveBeenCalled();
  });
});

describe('選擇大運（T211；FR-062；US4 #2；US3 #10）', () => {
  it('流年仍在清單內時不變，否則改選第一年', async () => {
    setToday(2027, 6, 1);
    const wrapper = mountViewer();
    // 2027 年同時屬於第 3、4 步。
    await chooseLuck(wrapper, '4');
    expect(chosenYear(wrapper)).toBe('2027');
    await chooseLuck(wrapper, '6');
    expect(chosenYear(wrapper)).toBe('2047');
    expectText(must(wrapper, '[data-testid="liunian-detail"]'), '2047 年');
  });

  it('換運年同時列在前後兩步', async () => {
    const wrapper = mountViewer();
    await chooseLuck(wrapper, 'childhood');
    expect(listedYears(wrapper)).toEqual([1990, 1991, 1992, 1993, 1994, 1995, 1996, 1997]);
    await chooseLuck(wrapper, '1');
    expect(listedYears(wrapper)[0]).toBe(1997);
    expect(listedYears(wrapper).at(-1)).toBe(2007);
    await chooseLuck(wrapper, '2');
    expect(listedYears(wrapper)[0]).toBe(2007);
  });

  it('歸屬未定的年份列在兩種可能的大運', async () => {
    const { scope } = mountCase(HOUR_UNKNOWN, pinia);
    await chooseLuck(scope, 'childhood');
    expect(listedYears(scope).at(-1)).toBe(2002);
    await chooseLuck(scope, '1');
    expect(listedYears(scope)[0]).toBe(2002);
    await chooseLuck(scope, '10');
    expect(listedYears(scope).at(-1)).toBe(2102);
  });

  it('選第 3 步後仍到得了流年範圍的第一年與最後一年', async () => {
    const wrapper = mountViewer();
    await chooseLuck(wrapper, '3');
    for (const year of [1990, 2097]) {
      await chooseYear(wrapper, year);
      expectText(must(wrapper, '[data-testid="liunian-detail"]'), `${year} 年`);
    }
  });

  it('四柱表的大運欄與流年欄跟著選擇', async () => {
    setToday(2025, 6, 1);
    const wrapper = mountViewer();
    // 第 3 步甲申偏財，申藏庚壬戊；2025 乙巳正財，巳藏丙庚戊（日主庚）。
    expect(luckColumn(wrapper, 'dayun')).toMatch(
      /^偏財\|甲陽木\|申陽金\|庚.*比肩.*壬.*食神.*戊.*偏印/,
    );
    expect(luckColumn(wrapper, 'liunian')).toMatch(
      /^正財\|乙陰木\|巳陰火\|丙.*七殺.*庚.*比肩.*戊.*偏印/,
    );
    await chooseLuck(wrapper, 'childhood');
    expect(luckColumn(wrapper, 'dayun')).toBe('童限');
    expect(luckColumn(wrapper, 'liunian')).toMatch(/^比肩\|庚陽金\|午陽火/);
    await chooseYear(wrapper, 2025);
    expect(luckColumn(wrapper, 'dayun')).toMatch(/^偏財\|甲陽木\|申陽金/);
    await chooseYear(wrapper, 2027);
    expect(luckColumn(wrapper, 'dayun')).toBe('此年換運');
  });

  it('選「全部」而該年歸屬未定：大運欄寫「歸屬未定」', async () => {
    const { scope } = mountCase(SHICHEN_ONLY, pinia);
    await chooseYear(scope, 2024);
    expect(luckColumn(scope, 'dayun')).toBe('歸屬未定');
  });
});

describe('候選命盤：流年共用、大運各自選擇（T211；R-25）', () => {
  function mountPair(today: [number, number, number]) {
    setToday(...today);
    const wrapper = mountChart(loadFixture(CLOCK_CHANGE_DAY.fixture), pinia);
    return {
      before: candidateChart(wrapper, 'before_transition'),
      after: candidateChart(wrapper, 'after_transition'),
    };
  }

  it('同一年在兩張顯示各自的大運', () => {
    const { before, after } = mountPair([2025, 6, 1]);
    expect([chosenYear(before), chosenYear(after)]).toEqual(['2025', '2025']);
    expect([chosenLuck(before), chosenLuck(after)]).toEqual(['3', '4']);
  });

  it('在一張選大運而換年：另一張跟著換年，清單沒有該年時改為「全部」', async () => {
    const { before, after } = mountPair([2025, 6, 1]);
    await chooseLuck(before, '6');
    // 交接前第 6 步 2053 年起；同一年在交接後不屬第 4 步（2023～2033）。
    expect([chosenYear(before), chosenYear(after)]).toEqual(['2053', '2053']);
    expect([chosenLuck(before), chosenLuck(after)]).toEqual(['6', 'all']);
    expect(luckColumn(after, 'dayun')).toMatch(/此年換運|歸屬未定/);
  });

  it('另一張的清單仍有該年時，它的大運選擇不變', async () => {
    const { before, after } = mountPair([2025, 6, 1]);
    await must(before, 'select[id$="liunian-year"]').setValue('2028');
    expect(chosenYear(after)).toBe('2028');
    expect([chosenLuck(before), chosenLuck(after)]).toEqual(['3', '4']);
  });

  it('該年超出另一張的流年範圍：兩欄寫「這張命盤沒有這一年」', async () => {
    const { before, after } = mountPair([2025, 6, 1]);
    // 交接前到 2103 年，交接後只到 2093 年。
    await chooseYear(before, 2103);
    expect(chosenLuck(after)).toBe('all');
    expect(luckColumn(after, 'liunian')).toBe('這張命盤沒有這一年');
    expectNoText(section(after, 'pillars-title'), '此年換運');
  });
});

describe('選童限時的預選（T272；FR-062；US10 #1）', () => {
  it.each([
    { name: '已選的年份在童限內就沿用', today: 2025, selected: 1994, expected: '1994' },
    { name: '否則選今年', today: 1995, selected: 2006, expected: '1995' },
    { name: '今年也不在童限內：選虛歲 1 的那一年', today: 2025, selected: 2006, expected: '1990' },
  ])('$name', async ({ today, selected, expected }) => {
    setToday(today, 6, 1);
    const wrapper = mountViewer();
    await chooseYear(wrapper, selected);
    await chooseLuck(wrapper, 'childhood');
    expect(chosenYear(wrapper)).toBe(expected);
    expect(fetchSpy).not.toHaveBeenCalled();
  });

  it('年份選單與十年的表選的是同一年', async () => {
    setToday(2025, 6, 1);
    const wrapper = mountViewer();
    await must(wrapper, 'select#liunian-year').setValue('2019');
    const pressed = wrapper.findAll('[data-testid="luck-years"] [aria-pressed="true"]');
    expect(pressed.map((button) => squash(button.text()))).toEqual(['2019己亥']);
  });
});
