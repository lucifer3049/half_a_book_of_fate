/**
 * T146（CandidateCharts）：兩張候選命盤並列（FR-039、FR-059～FR-062、FR-067、FR-068；SC-015；
 * US5 #2、#8；data-model §2.29）。
 *
 * - 兩張各自標明分歧條件與交接時刻，各有單張命盤的全部區塊；不預先選定、不合併，標記相同。
 * - 選定流年由兩張共用、大運各自選擇（第十六輪，research R-25），切換不送出請求；選定的年份不在
 *   其中一張的範圍時只提示，不改掉共用年份。
 * - 全頁 `id`、`name` 不重複，標籤都指得到元素，區塊名稱分得出是哪一張。
 * - jsdom 不做版面：左右並列與窄螢幕依序排列由 e2e（T147）驗證。
 *
 * 資料來源：
 * - `bazi-us5-2-lichun-candidates.json`（2024-02-04 時辰不詳、Asia/Taipei、男）。四柱抄自 spec
 *   US5 #2；立春 16:27（UTC+8）抄自 US5 #6 的獨立參考時刻，即 08:27Z。
 * - 大運手算：癸屬陰、男命逆行，乙丑前一位甲子；甲屬陽、男命順行，丙寅後一位丁卯。
 * - 流年範圍手算：起於各自的立春年 2023、2024；兩張首步交運在 2033 年與 2033～2034 年，
 *   第 10 步結束在百年後，所以止於 2133、2134。
 * - `bazi-us5-2-clock-change-candidates.json`（1993-04-04 時辰不詳、America/New_York、男，合成）。
 *   清明 18:37Z 抄自獨立參考 `solar_terms.csv`；美國 1993 年 4 月第一個星期日 02:00 起為 UTC-04:00，
 *   所以當地鐘錶是 14:37。
 * - 負偏移、帶秒偏移、邊界旗標與年柱不明：fixture 複本改值，於各測試內註明。
 *
 * T322（FR-060、FR-062、FR-089；contracts/ui-content.md §10）：兩張各自列出選定的那一步與原局的事件。依素材
 * 的合沖刑害破對照手算，見測試內註解；兩張都沒有時柱，所以先寫只依已知的柱。
 *
 * T378（FR-060、FR-062、FR-067、FR-074；contracts/ui-content.md §12）：「當步大運與流年」也是每張各一塊，
 * 編號與名稱分得出是哪一張；大運各看自己選的那一步。
 */
import { mount, type DOMWrapper } from '@vue/test-utils';
import { createPinia, setActivePinia, type Pinia } from 'pinia';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import BaziPage from '../../src/pages/BaziPage.vue';
import { useChartStore } from '../../src/stores/chart';
import { useViewPrefsStore } from '../../src/stores/viewPrefs';
import {
  BEFORE_LICHUN,
  CLOCK_CHANGE_DAY,
  CURRENT_LUCK,
  FORBIDDEN_WORDS,
  HOUR_UNKNOWN,
  SECTIONS_WITH_LUCK,
  candidateChart,
  chooseLuck,
  chooseYear,
  expectAllSections,
  expectBefore,
  expectNoText,
  expectText,
  fold,
  factOf,
  loadFixture,
  luckHeadings,
  luckText,
  mountChart,
  must,
  pillarCells,
  pillarChars,
  section,
  setDeviceTimezone,
  squash,
  type BaziChartResponse,
  type Scope,
  type TransitionCondition,
} from './us5-support';

const LICHUN = '2024-02-04 16:27（UTC+08:00）';
const YEAR_SELECT = 'select[id$="liunian-year"]';
const OUT_OF_RANGE = '[data-testid="liunian-out-of-range"]';
const STEP_EVENTS = '[data-testid="dayun-step-events"]';

let pinia: Pinia;

beforeEach(() => {
  pinia = createPinia();
  setActivePinia(pinia);
  vi.spyOn(globalThis, 'fetch').mockImplementation(() => {
    throw new Error('rendering must not send requests');
  });
});

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllEnvs();
  vi.restoreAllMocks();
});

function mountCandidates(
  edit?: (response: BaziChartResponse) => void,
  fixture = BEFORE_LICHUN.fixture,
) {
  const response = loadFixture(fixture);
  edit?.(response);
  const wrapper = mountChart(response, pinia);
  return {
    wrapper,
    root: must(wrapper, '[data-testid="candidates"]'),
    before: candidateChart(wrapper, 'before_transition'),
    after: candidateChart(wrapper, 'after_transition'),
  };
}

/** 合成：同一時段若在夏令時間內，兩張各有受影響欄位（兩張刻意不同，才看得出有沒有混用）。 */
function addBoundaryFlags(response: BaziChartResponse): void {
  response.calendar.boundary_flags = [
    {
      code: 'DST_IN_EFFECT',
      affected_fields: [],
      distance_minutes: null,
      reference_instant_utc: null,
      related_setting: null,
      note_code: null,
    },
  ];
  const [before, after] = response.candidates!;
  before!.chart.boundary_flag_extensions = [
    { code: 'DST_IN_EFFECT', bazi_affected_fields: ['/pillars/year'] },
  ];
  after!.chart.boundary_flag_extensions = [
    { code: 'DST_IN_EFFECT', bazi_affected_fields: ['/dayun/qiyun'] },
  ];
}

it('FR-094：兩張候選各自列支撐，月份結果可以相反，不重複編號', () => {
  const { wrapper, before, after } = mountCandidates();
  expectText(must(fold(before, 'support'), 'dd'), '幫戊土丑月土旺，和戊土同屬土');
  expectText(must(fold(after, 'support'), 'dd'), '不幫戊土寅月木旺，木剋戊土');
  const ids = wrapper.findAll('[id]').map((node) => node.element.id);
  expect(new Set(ids).size).toBe(ids.length);
});

describe('分歧條件與交接時刻（US5 #8）', () => {
  it('標題與說明：為何有兩張、不預先選定、顯示偏好共用', () => {
    const { root } = mountCandidates();
    expect(root.element.tagName).toBe('SECTION');
    expect(root.attributes('aria-labelledby')).toBe('candidates-title');
    expect(must(root, 'h2[id="candidates-title"]').text()).toBe('兩張候選命盤');
    expectText(
      root,
      `出生的可能時段跨過「立春」交接時刻（${LICHUN}），交接前後的月柱不同，所以並列兩張完整的命盤。`,
    );
    expectText(root, '頁面不預先選定任何一張；知道更準的出生時間後重新排盤，就能確定。');
    expectText(
      root,
      '兩張命盤顯示同一個流年，改一張會同時套用到另一張，方便對照；大運各自選擇，因為兩張的起運時間可能不同。',
    );
  });

  it('頁內連結各寫年柱與月柱，連到那一張的標題', () => {
    const { root } = mountCandidates();
    const links = root.findAll('a[href^="#"]');
    expect(links.map((link) => [link.attributes('href'), squash(link.text())])).toEqual([
      ['#before-candidate-title', '交接前：癸卯年乙丑月'],
      ['#after-candidate-title', '交接後：甲辰年丙寅月'],
    ]);
  });

  it('依後端次序：交接前在前、交接後在後', () => {
    const { root } = mountCandidates();
    const order = root
      .findAll('[data-testid="candidate-chart"]')
      .map((chart) => chart.attributes('data-condition'));
    expect(order).toEqual(['before_transition', 'after_transition']);
  });

  it.each<{
    condition: TransitionCondition;
    titleId: string;
    title: string;
    when: string;
    pillars: string;
  }>([
    {
      condition: 'before_transition',
      titleId: 'before-candidate-title',
      title: '交接前',
      when: '若出生在立春交接之前',
      pillars: '癸卯年 乙丑月',
    },
    {
      condition: 'after_transition',
      titleId: 'after-candidate-title',
      title: '交接後',
      when: '若出生在立春交接當時或之後',
      pillars: '甲辰年 丙寅月',
    },
  ])('$title：寫明分歧條件、交接時刻與年月柱', ({ condition, titleId, title, when, pillars }) => {
    const chart = candidateChart(mountCandidates().wrapper, condition);
    expect(chart.element.tagName).toBe('ARTICLE');
    expect(chart.attributes('aria-labelledby')).toBe(titleId);
    expect(must(chart, `h2[id="${titleId}"]`).text()).toBe(title);
    expectText(chart, when);
    expectText(chart, pillars);
    const transition = must(chart, '[data-testid="candidate-transition"]');
    expect(squash(transition.text())).toBe(squash(`立春交接時刻：${LICHUN}`));
    expect(must(transition, 'time').attributes('datetime')).toBe('2024-02-04T08:27:00Z');
  });

  it.each([
    // 08:27:00 ＋ 8:05:43 ＝ 16:32:43，只顯示到分、捨去秒。
    {
      offset: '+08:05:43',
      clock: '2024-02-04T16:32:43+08:05:43',
      shown: '2024-02-04 16:32（UTC+08:05:43）',
    },
    // 08:27:00 － 3:30:52 ＝ 04:56:08。
    {
      offset: '-03:30:52',
      clock: '2024-02-04T04:56:08-03:30:52',
      shown: '2024-02-04 04:56（UTC-03:30:52）',
    },
    // 08:27 － 9:30 ＝ 前一日 22:57。
    {
      offset: '-09:30',
      clock: '2024-02-03T22:57:00-09:30',
      shown: '2024-02-03 22:57（UTC-09:30）',
    },
  ])('照寫後端給的交接當地時刻與偏移 $offset（合成）', ({ offset, clock, shown }) => {
    const { root, before, after } = mountCandidates((response) => {
      for (const { transition } of response.candidates!) {
        transition.clock_local = clock;
        transition.utc_offset = offset;
      }
    });
    expectText(root, `「立春」交接時刻（${shown}）`);
    for (const chart of [before, after]) {
      expect(squash(must(chart, '[data-testid="candidate-transition"]').text())).toBe(
        squash(`立春交接時刻：${shown}`),
      );
    }
  });

  it('當日時鐘有調整：寫交接當下的鐘錶時刻，不用時段起點的偏移（CODE-001）', () => {
    const { root, before, after } = mountCandidates(undefined, CLOCK_CHANGE_DAY.fixture);
    const shown = '1993-04-04 14:37（UTC-04:00）';
    expectText(root, `出生的可能時段跨過「清明」交接時刻（${shown}）`);
    for (const chart of [before, after]) {
      const transition = must(chart, '[data-testid="candidate-transition"]');
      expect(squash(transition.text())).toBe(squash(`清明交接時刻：${shown}`));
      expect(must(transition, 'time').attributes('datetime')).toBe('1993-04-04T18:37:00Z');
    }
    expectNoText(root, '13:37');
  });

  it.each(['America/New_York', 'Pacific/Kiritimati'] as const)(
    '交接時刻不受裝置時區（%s）影響',
    (timezone) => {
      setDeviceTimezone(timezone);
      const { before } = mountCandidates();
      expectText(must(before, '[data-testid="candidate-transition"]'), LICHUN);
    },
  );

  it('年柱不明的候選：頁內連結寫「年柱無法判定」，不猜年柱（合成）', () => {
    const { root } = mountCandidates((response) => {
      response.candidates![0]!.chart.pillars.year = null;
    });
    expect(squash(must(root, 'a[href="#before-candidate-title"]').text())).toBe(
      '交接前：年柱無法判定乙丑月',
    );
  });
});

describe('兩張各自完整，不混成一張（FR-039、FR-060）', () => {
  it.each<{
    condition: TransitionCondition;
    stems: string;
    branches: string;
    direction: string;
    firstStep: string;
  }>([
    {
      condition: 'before_transition',
      stems: '癸乙戊',
      branches: '卯丑戌',
      direction: '逆行',
      firstStep: '甲子',
    },
    {
      condition: 'after_transition',
      stems: '甲丙戊',
      branches: '辰寅戌',
      direction: '順行',
      firstStep: '丁卯',
    },
  ])('$condition：四柱與大運只屬於這一張，時柱無法判定', (expected) => {
    const { wrapper } = mountCandidates();
    const chart = candidateChart(wrapper, expected.condition);
    expect(chart.findAll('section[aria-labelledby$="pillars-title"]')).toHaveLength(1);
    expect(pillarChars(chart, '天干')).toBe(expected.stems);
    expect(pillarChars(chart, '地支')).toBe(expected.branches);
    expect(squash(pillarCells(chart, '十神').at(-1)!.text())).toBe('無法判定（時辰不詳）');
    const dayun = section(chart, 'dayun-title');
    expectText(factOf(dayun, '方向'), expected.direction);
    expect(must(dayun, 'tr[data-step="1"] th').text()).toBe(expected.firstStep);
  });

  it('兩張都有單張命盤的全部區塊，次序相同；兩張之外沒有命盤區塊', () => {
    const { wrapper, before, after } = mountCandidates();
    for (const chart of [before, after]) {
      expectAllSections(chart);
      const sections = SECTIONS_WITH_LUCK.map(({ titleId }) => section(chart, titleId));
      sections.slice(1).forEach((current, index) => expectBefore(sections[index]!, current));
    }
    for (const { titleId } of SECTIONS_WITH_LUCK) {
      expect(wrapper.findAll(`section[aria-labelledby$="${titleId}"]`), titleId).toHaveLength(2);
    }
  });

  it('每個區塊（含邊界旗標）都在畫面上，且沒有判斷層字樣（FR-059；US4 #4）', () => {
    const { wrapper, before, after } = mountCandidates(addBoundaryFlags);
    for (const chart of [before, after]) {
      expectAllSections(chart);
      must(chart, '[data-flag="DST_IN_EFFECT"]');
    }
    must(wrapper, '[data-limitation]');
    for (const word of FORBIDDEN_WORDS) expectNoText(wrapper, word);
    expect(wrapper.findAll('.reading, .readings')).toHaveLength(0);
  });

  it('不預先選定：沒有選擇命盤的控制項或推薦字樣，整張命盤不收合，兩張的標記相同', () => {
    const { root, before, after } = mountCandidates();
    expectAllSections(before);
    expectAllSections(after);
    // 每張只有「選擇大運」的 12 個單選鈕（全部、童限、10 步），沒有別的開關。
    for (const [chart, name] of [
      [before, 'before-dayun-choice'],
      [after, 'after-dayun-choice'],
    ] as const) {
      const radios = chart.findAll('input[type="radio"]').map((input) => input.attributes('name'));
      expect(radios).toEqual(Array.from({ length: 12 }, () => name));
      expect(chart.findAll('input:not([type="radio"])')).toHaveLength(0);
    }
    expect(root.findAll('input')).toHaveLength(24);
    // 大運十年表的年份按鈕選的是流年，不是命盤（ui-content §4），不在此列。
    const marked = root
      .findAll(
        '[role="tab"], [role="tablist"], [role="radio"], [aria-selected], [aria-current], [aria-pressed], [hidden]',
      )
      .filter((item) => item.element.closest('[data-testid="luck-years"]') === null);
    expect(marked).toHaveLength(0);
    // 收合的只有各張內的說明與進階資料，命盤本身不在收合區內。
    for (const chart of [before, after]) expect(chart.element.closest('details')).toBeNull();
    for (const word of ['建議', '較可能', '推薦']) expectNoText(root, word);
    expect(after.classes()).toEqual(before.classes());
    expect(after.attributes('style')).toBe(before.attributes('style'));
  });
});

describe('共用的內容只出現一次，邊界旗標各自顯示（FR-061）', () => {
  it('出生資料摘要、傳統文化提示、版本摘要各一次，不在任何一張之內', () => {
    const { wrapper } = mountCandidates();
    for (const selector of [
      'section[aria-labelledby="birth-summary-title"]',
      '[role="note"][aria-label="傳統文化提示"]',
      'section[aria-labelledby="version-title"]',
    ]) {
      const shown = wrapper.findAll(selector);
      expect(shown, selector).toHaveLength(1);
      expect(shown[0]!.element.closest('[data-testid="candidate-chart"]'), selector).toBeNull();
    }
  });

  it('兩張各有自己的進階資料；共用的版本摘要另成一處，在兩張之後（T212；FR-074）', () => {
    const { wrapper, before, after } = mountCandidates();
    for (const chart of [before, after]) {
      const advanced = chart.findAll('details[data-testid="advanced-data"]');
      expect(advanced).toHaveLength(1);
      expect((advanced[0]!.element as HTMLDetailsElement).open).toBe(false);
    }
    const shared = section(wrapper, 'version-title').element.closest('details');
    expect(shared?.querySelector('summary')?.textContent?.trim()).toBe('進階資料（兩張命盤共用）');
    expect(shared?.open).toBe(false);
    expectBefore(after, section(wrapper, 'version-title'));
  });

  it('柱空亡依各張自己的四柱（T298；FR-085、FR-086）', () => {
    const { before, after } = mountCandidates();
    const voids = (chart: Scope) => pillarCells(chart, '柱空亡').map((cell) => squash(cell.text()));
    // 癸卯、乙丑、戊戌與甲辰、丙寅、戊戌（spec US5 #2），依六甲旬空手查。
    expect(voids(before)).toEqual(['辰巳', '戌亥', '辰巳']);
    expect(voids(after)).toEqual(['寅卯', '戌亥', '辰巳']);
  });

  it('起運、空亡與年界依各張自己的命盤列在基本資料', () => {
    const { before, after } = mountCandidates();
    for (const chart of [before, after]) {
      const basics = section(chart, 'chart-basics-title');
      expect(must(basics, 'h2').text()).toBe('基本資料');
      expectBefore(section(chart, 'pillars-title'), basics);
      expect(basics.element.closest('details')).toBe(fold(chart, 'basics').element);
      expectText(factOf(basics, '起運'), '個月');
      // 戊戌日屬甲午旬，辰巳空。
      expectText(factOf(basics, '空亡'), '辰、巳');
      must(basics, '[data-testid="year-boundary"]');
    }
  });

  it('限制說明由兩張共用，只在兩張之後出現一次', () => {
    const { wrapper, before, after } = mountCandidates();
    for (const code of ['HOUR_UNKNOWN', 'LATE_ZI_ADVANCE_POSSIBLE', 'TRANSITION_WITHIN_WINDOW']) {
      const shown = wrapper.findAll(`[data-limitation="${code}"]`);
      expect(shown, code).toHaveLength(1);
      expectBefore(before, shown[0]!);
      expectBefore(after, shown[0]!);
      expect(after.element.contains(shown[0]!.element), code).toBe(false);
    }
  });

  it('邊界旗標：每張只列自己的受影響欄位（合成）', () => {
    const { wrapper, before, after } = mountCandidates(addBoundaryFlags);
    const affected = (chart: Scope): string[] =>
      must(chart, '[data-flag="DST_IN_EFFECT"]')
        .findAll('details [data-testid="affected-field"]')
        .map((item) => item.text());
    expect(affected(before)).toEqual(['年柱（整柱）']);
    expect(affected(after)).toEqual(['起運']);
    // 兩張的收合區看起來同名，螢幕閱讀器要聽得出是哪一張（T221a；FR-061、FR-067）。
    const summary = (chart: Scope): string =>
      squash(must(chart, '[data-flag="DST_IN_EFFECT"] summary').text());
    expect(summary(before)).toMatch(/^哪些內容可能不同：交接前/);
    expect(summary(after)).toMatch(/^哪些內容可能不同：交接後/);
    expect(wrapper.findAll('[data-flag]')).toHaveLength(2);
    expect(wrapper.findAll('[data-limitation="HOUR_UNKNOWN"]')).toHaveLength(1);
  });
});

describe('選定流年由兩張共用、大運各自選擇（FR-062；data-model §2.29）', () => {
  it('兩張各列 10 步；選擇大運只屬於那一張，不送出請求', async () => {
    const submit = vi.spyOn(useChartStore(), 'submit');
    const { before, after } = mountCandidates();
    for (const chart of [before, after]) expect(chart.findAll('tr[data-step]')).toHaveLength(10);
    await chooseLuck(before, 'all');
    await chooseLuck(after, '10');
    const isChecked = (chart: Scope, luck: string): boolean =>
      (must(chart, `input[type="radio"][value="${luck}"]`).element as HTMLInputElement).checked;
    expect(isChecked(before, 'all')).toBe(true);
    expect(isChecked(before, '10')).toBe(false);
    expect(isChecked(after, '10')).toBe(true);
    expect(globalThis.fetch).not.toHaveBeenCalled();
    expect(submit).not.toHaveBeenCalled();
  });

  it.each([
    {
      name: '2024 立春',
      fixture: BEFORE_LICHUN.fixture,
      // 癸卯、乙丑、戊戌對甲子：子丑六合、子卯刑。
      beforeText: `第 1 步大運（甲子）與原局的事件
        僅依已知的柱判定，未含時柱。
        地支六合：大運子、月支丑
        子卯刑：大運子、年支卯`,
      // 甲辰、丙寅、戊戌對丁卯：卯戌六合、卯辰六害，寅卯辰補成三會。
      afterText: `第 1 步大運（丁卯）與原局的事件
        僅依已知的柱判定，未含時柱。
        地支六合：大運卯、日支戌
        六害：大運卯、年支辰
        與原局兩支補成三會局：大運卯、年支辰、月支寅`,
    },
    {
      name: '1993 清明',
      fixture: CLOCK_CHANGE_DAY.fixture,
      // 癸酉、乙卯、乙卯對甲寅：沒有合沖刑害破。
      beforeText: `第 1 步大運（甲寅）與原局的事件
        僅依已知的柱判定，未含時柱。
        已知的柱沒有與這一步大運的事件。`,
      // 癸酉、丙辰、乙卯對乙卯：卯酉六沖、卯辰六害，與日柱伏吟。
      afterText: `第 1 步大運（乙卯）與原局的事件
        僅依已知的柱判定，未含時柱。
        六沖：大運卯、年支酉
        六害：大運卯、月支辰
        行運伏吟：大運乙卯、日柱乙卯`,
    },
  ])(
    '$name：兩張各自列出自己那一步與原局的事件（T322；FR-060、FR-089）',
    async ({ fixture, beforeText, afterText }) => {
      const { before, after } = mountCandidates(undefined, fixture);
      await chooseLuck(before, '1');
      await chooseLuck(after, '1');
      expect(squash(must(before, STEP_EVENTS).text())).toBe(squash(beforeText));
      expect(squash(must(after, STEP_EVENTS).text())).toBe(squash(afterText));
      expect(globalThis.fetch).not.toHaveBeenCalled();
    },
  );

  it('四柱下方各寫自己選的那一步；在一張改選，另一張的大運不變（T378；FR-062、FR-074）', async () => {
    const { before, after } = mountCandidates();
    await chooseLuck(before, '1');
    await chooseLuck(after, '1');
    // 交接前逆行到甲子，交接後順行到丁卯；選的都是首步，流年共用 2033 癸丑。
    expect(luckHeadings(before)).toEqual(['大運2033起', '流年2033']);
    expect(luckHeadings(after)).toEqual(['大運約2033起', '流年2033']);
    expect(luckText(before, 'dayun')).toMatch(/^七殺\|甲陽木\|子陽水\|/);
    expect(luckText(after, 'dayun')).toMatch(/^正印\|丁陰火\|卯陰木\|/);
    const liunian = luckText(after, 'liunian');
    expect(liunian).toMatch(/^正財\|癸陰水\|丑陰土\|/);
    expect(luckText(before, 'liunian')).toBe(liunian);

    const shown = section(after, CURRENT_LUCK.titleId).html();
    await chooseLuck(before, 'childhood');
    expect(luckText(before, 'dayun')).toBe('童限');
    await chooseYear(before, 2033);
    expect(section(after, CURRENT_LUCK.titleId).html()).toBe(shown);
    expect(globalThis.fetch).not.toHaveBeenCalled();
  });

  it('只有一張無法判定大運時，只有那一張沒有「當步大運與流年」（合成；ui-content §12）', () => {
    const { before, after } = mountCandidates((response) => {
      Object.assign(response.candidates![0]!.chart, { dayun: null, liunian: null });
    });
    expectAllSections(before);
    expect(before.findAll('[data-luck]')).toHaveLength(0);
    expectNoText(before, CURRENT_LUCK.heading);
    expect(luckHeadings(after)).toHaveLength(2);
  });

  it('在一張改選童限，另一張的大運事件不變（T322；FR-062）', async () => {
    const { before, after } = mountCandidates();
    await chooseLuck(before, '1');
    await chooseLuck(after, '1');
    const shown = must(after, STEP_EVENTS).text();
    await chooseLuck(before, 'childhood');
    expect(before.findAll(STEP_EVENTS)).toHaveLength(0);
    expect(must(after, STEP_EVENTS).text()).toBe(shown);
  });

  it('選擇流年：在任一張選，兩張都切到那一年，不送出請求', async () => {
    const submit = vi.spyOn(useChartStore(), 'submit');
    const { before, after } = mountCandidates();
    for (const [chart, year] of [
      [after, 2040],
      [before, 2051],
    ] as const) {
      await chooseYear(chart, year);
      expect(useViewPrefsStore().selectedLiunianYear).toBe(year);
      for (const shown of [before, after]) {
        expect((must(shown, YEAR_SELECT).element as HTMLSelectElement).value).toBe(String(year));
        expectText(must(shown, '[data-testid="liunian-detail"]'), `${year} 年`);
        expect(shown.findAll(OUT_OF_RANGE)).toHaveLength(0);
      }
    }
    expect(globalThis.fetch).not.toHaveBeenCalled();
    expect(submit).not.toHaveBeenCalled();
  });

  it.each<{ year: number; owner: TransitionCondition; other: TransitionCondition; range: string }>([
    { year: 2023, owner: 'before_transition', other: 'after_transition', range: '2024～2134' },
    { year: 2134, owner: 'after_transition', other: 'before_transition', range: '2023～2133' },
  ])(
    '選了只有其中一張有的 $year 年：另一張提示另選，不自動改年份',
    async ({ year, owner, other, range }) => {
      const { wrapper } = mountCandidates();
      const inRange = candidateChart(wrapper, owner);
      const outOfRange = candidateChart(wrapper, other);
      await chooseYear(inRange, year);

      expect(squash(must(outOfRange, OUT_OF_RANGE).text())).toBe(
        squash(`${year} 年不在這張命盤的流年範圍（${range} 年）內，請另選一年。`),
      );
      const shown = (must(outOfRange, YEAR_SELECT).element as HTMLSelectElement).selectedOptions[0];
      expect(shown?.textContent?.trim()).toBe('請選擇流年');
      expect(shown?.disabled).toBe(true);
      expect(outOfRange.findAll('[data-testid="liunian-detail"]')).toHaveLength(0);

      expect(useViewPrefsStore().selectedLiunianYear).toBe(year);
      expectText(must(inRange, '[data-testid="liunian-detail"]'), `${year} 年`);
      expect(inRange.findAll(OUT_OF_RANGE)).toHaveLength(0);

      await chooseYear(outOfRange, 2050);
      expect(wrapper.findAll(OUT_OF_RANGE)).toHaveLength(0);
      for (const chart of [inRange, outOfRange]) {
        expectText(must(chart, '[data-testid="liunian-detail"]'), '2050 年');
      }
    },
  );

  it.each([
    { rule: '已選年份在任一張的範圍內就沿用', selected: 2134, today: 2030, expected: 2134 },
    { rule: '已選年份兩張都沒有，改用裝置的當年', selected: 1990, today: 2030, expected: 2030 },
    { rule: '裝置的當年只要在任一張的範圍內', selected: null, today: 2134, expected: 2134 },
    { rule: '兩張都沒有當年，用第一張的第一年', selected: null, today: 2200, expected: 2023 },
  ])('預選流年：$rule', async ({ selected, today, expected }) => {
    vi.useFakeTimers({ toFake: ['Date'] });
    vi.setSystemTime(new Date(today, 5, 1, 12, 0, 0));
    const prefs = useViewPrefsStore();
    prefs.selectLiunianYear(selected);
    const { wrapper } = mountCandidates();
    await wrapper.vm.$nextTick();
    expect(prefs.selectedLiunianYear).toBe(expected);
  });
});

describe('整頁的編號、標籤與名稱（FR-067、FR-068）', () => {
  async function mountPage(fixture: string) {
    const page = mount(BaziPage, { global: { plugins: [pinia] } });
    const chart = useChartStore();
    chart.response = loadFixture(fixture);
    chart.status = 'success';
    await page.vm.$nextTick();
    return page;
  }

  /** 候選命盤的整頁；先確認兩張都在，避免只檢查到表單。 */
  async function mountCandidatePage() {
    const page = await mountPage(BEFORE_LICHUN.fixture);
    expectAllSections(candidateChart(page, 'before_transition'));
    expectAllSections(candidateChart(page, 'after_transition'));
    return page;
  }

  function idsOf(page: Scope): string[] {
    return page.findAll('[id]').map((element) => element.attributes('id')!);
  }

  function duplicates(values: readonly string[]): string[] {
    return values.filter((value, index) => values.indexOf(value) !== index);
  }

  /** `aria-label`，或 `aria-labelledby` 所指元素的文字。 */
  function nameOf(page: Scope, element: DOMWrapper<Element>): string {
    const labelledBy = element.attributes('aria-labelledby');
    if (labelledBy === undefined) return element.attributes('aria-label') ?? '';
    return labelledBy
      .split(' ')
      .map((id) => must(page, `[id="${id}"]`).text())
      .join(' ');
  }

  /** 區塊、可捲動表格與註記的名稱。 */
  function blockNames(page: Scope): string[] {
    return page
      .findAll(
        'section[aria-labelledby], [data-testid="candidate-chart"], [role="region"], [role="note"]',
      )
      .map((element) => squash(nameOf(page, element)));
  }

  it('id 全頁不重複；兩張的 id 各加前綴', async () => {
    const page = await mountCandidatePage();
    const ids = idsOf(page);
    const expected = [...SECTIONS_WITH_LUCK.map(({ titleId }) => titleId), 'liunian-year'];
    for (const id of expected) {
      expect(ids).toContain(`before-${id}`);
      expect(ids).toContain(`after-${id}`);
      expect(ids).not.toContain(id);
    }
    expect(duplicates(ids)).toEqual([]);
  });

  it('單選群組的 name 各屬一張，兩張的大運選擇不會互相取消勾選', async () => {
    const page = await mountCandidatePage();
    const owners = new Map<string, Set<Element | null>>();
    for (const input of page.findAll('input[name]')) {
      const name = input.attributes('name')!;
      const owner = input.element.closest('[data-testid="candidate-chart"]');
      owners.set(name, (owners.get(name) ?? new Set()).add(owner));
    }
    expect([...owners.keys()]).toEqual(
      expect.arrayContaining(['before-dayun-choice', 'after-dayun-choice']),
    );
    const shared = [...owners].filter(([, elements]) => elements.size > 1).map(([name]) => name);
    expect(shared).toEqual([]);
  });

  it('每個 label 與 aria-labelledby 都指得到元素', async () => {
    const page = await mountCandidatePage();
    const ids = new Set(idsOf(page));
    const references = [
      ...page.findAll('label[for]').map((label) => label.attributes('for')!),
      ...page
        .findAll('[aria-labelledby]')
        .flatMap((element) => element.attributes('aria-labelledby')!.split(' ')),
    ];
    expect(references).toEqual(
      expect.arrayContaining(['before-liunian-year', 'after-liunian-year']),
    );
    expect(references.filter((id) => !ids.has(id))).toEqual([]);
  });

  it('區塊、可捲動表格與註記的名稱不重複，聽得出是哪一張', async () => {
    const page = await mountCandidatePage();
    const names = blockNames(page);
    for (const title of ['交接前', '交接後']) {
      expect(names).toContain(title);
      for (const { heading } of SECTIONS_WITH_LUCK) expect(names).toContain(`${title}${heading}`);
      for (const table of ['四柱表', '十神計數表', '大運表']) {
        expect(names).toContain(`${title}${table}（可水平捲動）`);
      }
      expect(names).toContain(`${title}部分判定說明`);
    }
    expect(duplicates(names)).toEqual([]);
  });

  it('兩張都列出大運的事件時，id 與名稱仍不重複（T322；FR-089）', async () => {
    const page = await mountCandidatePage();
    const charts = (['before_transition', 'after_transition'] as const).map((condition) =>
      candidateChart(page, condition),
    );
    for (const chart of charts) await chooseLuck(chart, '1');
    for (const chart of charts) must(chart, STEP_EVENTS);
    expect(duplicates(idsOf(page))).toEqual([]);
    expect(duplicates(blockNames(page))).toEqual([]);
  });

  it('「全部展開」與四柱表細項按鈕的名稱說出是哪一張，含看得到的文字（QA18-003）', async () => {
    const page = await mountCandidatePage();
    const charts = [
      { title: '交接前', chart: candidateChart(page, 'before_transition') },
      { title: '交接後', chart: candidateChart(page, 'after_transition') },
    ];
    for (const { title, chart } of charts) {
      const buttons = [
        { selector: '[data-testid="chart-more"] button', texts: ['全部展開', '全部收起'] },
        {
          selector: '.pillars-panel button[aria-expanded]',
          texts: ['展開長生、納音、神煞等細項', '收起細項'],
        },
      ];
      for (const { selector, texts } of buttons) {
        const button = must(chart, selector);
        for (const text of texts) {
          expect(button.text()).toBe(text);
          expect(nameOf(page, button)).toBe(`${title} ${text}`);
          await button.trigger('click');
        }
      }
    }
  });

  it.each([
    { name: '候選命盤', fixture: BEFORE_LICHUN.fixture, text: '已排出兩張候選命盤。' },
    { name: '單張部分命盤', fixture: HOUR_UNKNOWN.fixture, text: '命盤已更新。' },
  ])('$name：排盤完成以 aria-live 宣告「$text」', async ({ fixture, text }) => {
    const page = await mountPage(fixture);
    expect(must(page, '[aria-live="polite"]').text()).toBe(text);
  });
});
