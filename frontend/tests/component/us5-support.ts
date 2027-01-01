/**
 * US5 元件測試共用輔助（tasks T146）：載入 fixture、以 ChartView 掛載整張命盤、取得各張命盤與
 * 各區塊的範圍。不計算命盤；預期值一律寫在各測試檔。
 * 區塊次序與收合依 contracts/ui-content.md §1（第十八輪）。
 */
import { mount, type DOMWrapper } from '@vue/test-utils';
import type { Pinia } from 'pinia';
import { expect, vi } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import ChartView from '../../src/components/bazi/ChartView.vue';

export type BaziChartResponse = components['schemas']['BaziChartResponse'];
export type BaziChart = components['schemas']['BaziChart'];
export type UndeterminedField = components['schemas']['UndeterminedField'];
export type TransitionCondition = components['schemas']['ChartCandidate']['condition'];

/** 一張命盤；`condition` 指出候選命盤的哪一張，單張命盤為 null。 */
export interface ChartCase {
  readonly title: string;
  readonly fixture: string;
  readonly condition: TransitionCondition | null;
}

export const HOUR_UNKNOWN: ChartCase = {
  title: '時辰不詳（US5 #1）',
  fixture: 'bazi-us5-1-hour-unknown',
  condition: null,
};
export const BEFORE_LICHUN: ChartCase = {
  title: '候選・交接前（US5 #2）',
  fixture: 'bazi-us5-2-lichun-candidates',
  condition: 'before_transition',
};
export const AFTER_LICHUN: ChartCase = {
  title: '候選・交接後（US5 #2）',
  fixture: 'bazi-us5-2-lichun-candidates',
  condition: 'after_transition',
};
/** 紐約 1993-04-04 清明當日 02:00 撥快一小時（CODE-001）；時段起點的偏移不是交接時的偏移。 */
export const CLOCK_CHANGE_DAY: ChartCase = {
  title: '候選・當日時鐘調整（CODE-001）',
  fixture: 'bazi-us5-2-clock-change-candidates',
  condition: 'before_transition',
};
export const DAY_UNDETERMINED: ChartCase = {
  title: '日柱、時柱不明（US5 #3）',
  fixture: 'bazi-us5-3-day-undetermined',
  condition: null,
};
export const MONTH_PILLAR_ONLY: ChartCase = {
  title: '只剩月柱（US5 #3）',
  fixture: 'bazi-us5-3-month-pillar-only',
  condition: null,
};
/** 等級 B：四柱齊全，只有交運時刻不唯一，不是缺柱。 */
export const SHICHEN_ONLY: ChartCase = {
  title: '只知時辰、四柱齊全（US5 #6）',
  fixture: 'bazi-us5-6-shichen-only',
  condition: null,
};
export const COMPLETE: ChartCase = {
  title: '完整命盤（素材 §18.1）',
  fixture: 'bazi-18-1-default',
  condition: null,
};
/** 同一張命盤，神煞集合指定為核心集（US2 #1）。 */
export const CORE_SET: ChartCase = {
  title: '神煞核心集（US2 #1）',
  fixture: 'bazi-us2-1-core-shensha',
  condition: null,
};
/** 同一張命盤，神煞落在本柱時計入命中（US7 #3）。 */
export const SELF_SEAT_INCLUDED: ChartCase = {
  title: '落在本柱計入命中（US7 #3）',
  fixture: 'bazi-us7-3-self-seat-include',
  condition: null,
};
/** 完整命盤，第一筆從格為真從候選，並有印比合化驗證。 */
export const COMPLETE_TRUE_CONG: ChartCase = {
  title: '完整命盤、真從候選（US6 #17）',
  fixture: 'bazi-us6-17-undetermined-main',
  condition: null,
};

/** 有柱不可判定的五張命盤。 */
export const PARTIAL_CASES: readonly ChartCase[] = [
  HOUR_UNKNOWN,
  BEFORE_LICHUN,
  AFTER_LICHUN,
  DAY_UNDETERMINED,
  MONTH_PILLAR_ONLY,
];

/** 四柱與可展開的各區塊內的標題，依閱讀次序（FR-058、FR-074；ui-content §1）。 */
export const MAIN_SECTIONS = [
  { titleId: 'pillars-title', heading: '四柱' },
  { titleId: 'dayun-title', heading: '大運' },
  { titleId: 'liunian-title', heading: '流年' },
  { titleId: 'five-elements-title', heading: '五行分佈' },
  { titleId: 'month-commander-title', heading: '司令' },
  { titleId: 'ten-god-counts-title', heading: '十神計數' },
  { titleId: 'relations-title', heading: '干支關係與伏吟' },
  { titleId: 'geju-title', heading: '格局名稱與候選' },
  { titleId: 'auxiliary-title', heading: '胎元、胎息、命宮、身宮' },
] as const;

/** 一開始收合的區塊，依閱讀次序；`titleIds` 是裡面既有的區塊（ui-content §1 第 5～13 列，含 5-1）。 */
export const FOLDS = [
  { name: 'luck', heading: '大運與流年', titleIds: ['dayun-title', 'liunian-title'] },
  { name: 'support', heading: '日主有哪些支撐', titleIds: [] },
  { name: 'elements', heading: '五行', titleIds: ['five-elements-title'] },
  { name: 'commander', heading: '司令', titleIds: ['month-commander-title'] },
  { name: 'ten-gods', heading: '十神計數', titleIds: ['ten-god-counts-title'] },
  { name: 'relations', heading: '干支關係與伏吟', titleIds: ['relations-title'] },
  { name: 'geju', heading: '格局名稱與候選', titleIds: ['geju-title'] },
  { name: 'auxiliary', heading: '胎元、胎息、命宮、身宮', titleIds: ['auxiliary-title'] },
  { name: 'basics', heading: '基本資料', titleIds: [] },
  { name: 'advanced', heading: '進階資料', titleIds: ['shensha-title'] },
] as const;

export type FoldName = (typeof FOLDS)[number]['name'];

/** 收在「進階資料」的區塊，依閱讀次序（FR-074）。 */
export const ADVANCED_SECTIONS = [
  { titleId: 'day-master-roots-title', heading: '日主與通根' },
  { titleId: 'ten-god-status-title', heading: '十神透藏狀態' },
  { titleId: 'geju-evaluations-title', heading: '從格與化氣判定' },
  { titleId: 'shensha-title', heading: '神煞' },
] as const;

/** 每張命盤的全部區塊，依閱讀次序（FR-058）。 */
export const CHART_SECTIONS = [...MAIN_SECTIONS, ...ADVANCED_SECTIONS] as const;

/** 四柱之後的當步大運與流年（ui-content §12）；大運或流年整段無法判定時沒有這一塊。 */
export const CURRENT_LUCK = {
  titleId: 'current-luck-title',
  heading: '當步大運與流年',
} as const;

const [PILLARS_SECTION, ...LATER_SECTIONS] = CHART_SECTIONS;
/** 大運與流年可判定的命盤的全部區塊，依閱讀次序。 */
export const SECTIONS_WITH_LUCK = [PILLARS_SECTION, CURRENT_LUCK, ...LATER_SECTIONS] as const;

/** FR-059、US4 #4：畫面不得出現的判斷層字樣（與 ChartView.spec.ts 相同）。 */
export const FORBIDDEN_WORDS = [
  '日主強弱',
  '身強',
  '身弱',
  '旺衰',
  '用神',
  '喜神',
  '忌神',
  '喜忌',
  '成敗',
  '清濁',
  '吉凶',
  '怎麼看這張盤',
] as const;

/** ChartView 的 wrapper，或其中一張命盤、一個區塊。 */
export interface Scope {
  find(selector: string): DOMWrapper<Element>;
  findAll(selector: string): DOMWrapper<Element>[];
  text(): string;
}

const CHARTS = import.meta.glob<BaziChartResponse>('../fixtures/bazi-*.json', {
  eager: true,
  import: 'default',
});

/** fixture 的獨立複本：可改值做合成情境，不影響其他測試。 */
export function loadFixture(name: string): BaziChartResponse {
  const response = CHARTS[`../fixtures/${name}.json`];
  if (!response) throw new Error(`fixture ${name} not found`);
  return structuredClone(response);
}

function chartOf(response: BaziChartResponse, condition: TransitionCondition | null): BaziChart {
  const chart =
    condition === null
      ? response.chart
      : response.candidates?.find((candidate) => candidate.condition === condition)?.chart;
  if (!chart) throw new Error('fixture has no such chart');
  return chart;
}

export function mountChart(response: BaziChartResponse, pinia: Pinia) {
  return mount(ChartView, { props: { response }, global: { plugins: [pinia] } });
}

/** 掛載整頁；`edit` 可先改 fixture 複本。回傳的 `scope` 只含這一張命盤。 */
export function mountCase(
  { fixture, condition }: ChartCase,
  pinia: Pinia,
  edit?: (chart: BaziChart) => void,
) {
  const response = loadFixture(fixture);
  const chart = chartOf(response, condition);
  edit?.(chart);
  const wrapper = mountChart(response, pinia);
  const scope: Scope = condition === null ? wrapper : candidateChart(wrapper, condition);
  return { wrapper, chart, scope };
}

export function candidateChart(
  wrapper: Scope,
  condition: TransitionCondition,
): DOMWrapper<Element> {
  return must(wrapper, `[data-testid="candidate-chart"][data-condition="${condition}"]`);
}

/** 先斷言存在再取用：尚未實作時是斷言失敗，不是例外。 */
export function must(scope: Scope, selector: string): DOMWrapper<Element> {
  const found = scope.find(selector);
  expect(found.exists(), `畫面上應有 ${selector}`).toBe(true);
  return found;
}

/** 以標題 id 取得區塊；候選命盤的 id 帶 `before-`／`after-` 前綴。 */
export function section(scope: Scope, titleId: string): DOMWrapper<Element> {
  return must(scope, `section[aria-labelledby$="${titleId}"]`);
}

/** 可展開的區塊（ui-content §1）。 */
export function fold(scope: Scope, name: FoldName): DOMWrapper<Element> {
  return must(scope, `details[data-section="${name}"]`);
}

export function isFoldOpen(scope: Scope, name: FoldName): boolean {
  return (fold(scope, name).element as HTMLDetailsElement).open;
}

/** 區塊標題列上的短字，例如「候選、非定論」；依次序，不含標題。 */
export function foldNotes(scope: Scope, name: FoldName): string[] {
  return must(fold(scope, name), 'summary')
    .findAll('span')
    .map((note) => squash(note.text()));
}

/** 固定裝置的日期；測試後以 `vi.useRealTimers()` 還原。 */
export function setToday(year: number, month: number, day: number): void {
  vi.useFakeTimers({ toFake: ['Date'] });
  vi.setSystemTime(new Date(year, month - 1, day, 12, 0, 0));
}

/** 定義清單中 `term` 的內容。 */
export function factOf(scope: Scope, term: string): DOMWrapper<Element> {
  const row = scope.findAll('dl > div').find((item) => item.find('dt').text() === term);
  expect(row, `畫面上應有「${term}」`).toBeDefined();
  return must(row!, 'dd');
}

/** 四柱表中列標頭為 `heading` 的那一列，除了列標頭以外的每一格。 */
export function pillarCells(scope: Scope, heading: string): DOMWrapper<Element>[] {
  const rows = section(scope, 'pillars-title').findAll('tbody tr');
  const row = rows.find((item) => item.find('th').text() === heading);
  expect(row, `四柱表應有「${heading}」列`).toBeDefined();
  return row!.findAll('td');
}

/** 「當步大運與流年」的一格。 */
export function luckCard(scope: Scope, column: 'dayun' | 'liunian'): DOMWrapper<Element> {
  return must(section(scope, CURRENT_LUCK.titleId), `[data-luck="${column}"]`);
}

/** 兩格的標題，大運在前；有年份的連年份。 */
export function luckHeadings(scope: Scope): string[] {
  const cards = section(scope, CURRENT_LUCK.titleId).findAll('[data-luck]');
  return cards.map((card) => squash(must(card, 'h3').text()));
}

/** 一格標題以下的文字：四項的內容以「|」相隔，或沒有單一干支的原因。 */
export function luckText(scope: Scope, column: 'dayun' | 'liunian'): string {
  const card = luckCard(scope, column);
  const values = card.findAll('dd');
  const shown = values.length > 0 ? values : card.findAll('p');
  expect(shown.length).toBeGreaterThan(0);
  return shown.map((item) => squash(item.text())).join('|');
}

/** 四柱表「天干」或「地支」列依柱位次序的字；缺少的柱不佔字。 */
export function pillarChars(scope: Scope, heading: '天干' | '地支'): string {
  return pillarCells(scope, heading)
    .map((cell) => cell.text().slice(0, 1))
    .join('');
}

/** 每個區塊都在畫面上。反面斷言之前先呼叫，避免因為沒有渲染而空過。 */
export function expectAllSections(scope: Scope): void {
  for (const { titleId, heading } of CHART_SECTIONS) {
    expect(must(section(scope, titleId), `[id$="${titleId}"]`).text()).toBe(heading);
  }
}

/** 空白與換行屬排版，比對文字時略去。 */
export function squash(text: string): string {
  return text.replace(/\s+/g, '');
}

export function expectText(scope: Scope, expected: string): void {
  expect(squash(scope.text())).toContain(squash(expected));
}

/** 反面斷言：呼叫前要先確認受測對象已在畫面上。 */
export function expectNoText(scope: Scope, unexpected: string): void {
  expect(squash(scope.text())).not.toContain(squash(unexpected));
}

/** 閱讀次序（DOM 次序）上 `first` 在 `second` 之前。 */
export function expectBefore(first: DOMWrapper<Element>, second: DOMWrapper<Element>): void {
  const position = first.element.compareDocumentPosition(second.element);
  expect(position & Node.DOCUMENT_POSITION_FOLLOWING, '閱讀次序').toBeGreaterThan(0);
}

/** 1988-04-25 卯時臺中男（quickstart §5.7），等級 A。 */
export const DIGEST_CASE: ChartCase = {
  title: '1988-04-25 卯時（US10）',
  fixture: 'bazi-us8-1-auxiliary-p1',
  condition: null,
};
/** 等級 B：可能的時間內換司令。 */
export const COMMANDER_CHANGE: ChartCase = {
  title: '亥時換司令（US10 #6）',
  fixture: 'bazi-us10-6-commander-in-window',
  condition: null,
};
/** 等級 B：可能的時間內有中氣交接。 */
export const ZHONGQI_CHANGE: ChartCase = {
  title: '寅時穀雨（US10 #6）',
  fixture: 'bazi-us10-6-zhongqi-in-window',
  condition: null,
};

/** 大運的選擇：`all`、`childhood` 或步次。 */
export async function chooseLuck(scope: Scope, luck: string): Promise<void> {
  await must(section(scope, 'dayun-title'), `input[type="radio"][value="${luck}"]`).setValue(true);
}

/** 先選「全部」，流年清單才列出範圍內的每一年。 */
export async function chooseYear(scope: Scope, year: number): Promise<void> {
  await chooseLuck(scope, 'all');
  await must(scope, 'select[id$="liunian-year"]').setValue(String(year));
}

/** 裝置時區 → 2024-06-01 的 `getTimezoneOffset()`（分）。 */
export const DEVICE_TIMEZONES = {
  UTC: 0,
  'Asia/Taipei': -480,
  'America/New_York': 240,
  'Pacific/Kiritimati': -840,
} as const;

/** 改變裝置時區，並確認真的生效；測試後以 `vi.unstubAllEnvs()` 還原。 */
export function setDeviceTimezone(timezone: keyof typeof DEVICE_TIMEZONES): void {
  vi.stubEnv('TZ', timezone);
  expect(new Date('2024-06-01T00:00:00Z').getTimezoneOffset(), timezone).toBe(
    DEVICE_TIMEZONES[timezone],
  );
}
