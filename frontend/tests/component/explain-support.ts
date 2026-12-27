/**
 * 「問 AI」元件測試的共用輔助（003 tasks T024～T026）：以 BaziPage 掛載，後端是可控制先後的 fetch
 * 替身。出生資料是合成的（素材 §18.1 的日期），不呼叫任何真實 AI。
 */
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils';
import { createPinia, setActivePinia, type Pinia } from 'pinia';
import { afterEach, beforeEach, expect, vi } from 'vitest';
import type { components } from '../../src/api/explain.gen';
import type { components as chartComponents } from '../../src/api/schema.gen';
import BaziPage from '../../src/pages/BaziPage.vue';
import { useChartStore } from '../../src/stores/chart';
import { useExplainStore } from '../../src/stores/explain';
import { loadFixture, must } from './us5-support';

export type Answer = components['schemas']['ExplainAnswer'];
export type Part = components['schemas']['ExplainPart'];
export type Fact = components['schemas']['ExplainFact'];
export type Report = components['schemas']['ExplainReport'];
export type ReportSection = components['schemas']['ExplainReportSection'];
export type Status = components['schemas']['ExplainStatus'];
export type AskRequest = components['schemas']['ExplainAnswerRequest'];

export const TERMS = {
  id: 'acme/acme-1/acme-check/1/1',
  provider_name: '甲公司',
  model: 'acme-1',
  review_model: 'acme-check',
  retention_code: 'RETENTION_30_DAYS_WITH_EXCEPTIONS',
  training_code: 'NOT_USED_FOR_TRAINING',
};
export const NEW_TERMS = { ...TERMS, id: 'other/o-1/o-2/1/1', provider_name: '乙公司' };
export const ENABLED: Status = { enabled: true, unavailable_code: null, terms: TERMS };

export const CHART_REQUEST: chartComponents['schemas']['BaziChartRequest'] = {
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
};

export const MONTH_STEM: Fact = {
  id: 'pillar.month.stem',
  candidate: null,
  params: { pillar: 'month', stem: 7, element: 3, yin_yang: 'yin', ten_god: 'jiecai' },
};

export function answer(over: Partial<Answer> = {}): Answer {
  return {
    kind: 'answer',
    sections: [
      {
        key: 'body',
        parts: [
          { type: 'fact', id: MONTH_STEM.id },
          { type: 'text', text: '，做事習慣先想清楚。\n\n可以先試一件小事。' },
        ],
        basis: [MONTH_STEM],
        added_signals: [],
        health: [],
      },
    ],
    limited_reason: null,
    next_questions: ['this_year'],
    reading_version: 'v1',
    reference_date: null,
    year_note: null,
    ...over,
  };
}

export function textAnswer(text: string, over: Partial<Answer> = {}): Answer {
  return answer({
    sections: [
      {
        key: 'body',
        parts: [{ type: 'text', text }],
        basis: [MONTH_STEM],
        added_signals: [],
        health: [],
      },
    ],
    ...over,
  });
}

/** 報告的一段；預設是有依據的文字。 */
export function section(
  key: ReportSection['key'],
  text: string,
  over: Partial<ReportSection> = {},
): ReportSection {
  return {
    key,
    status: 'ok',
    unavailable_code: null,
    parts: [{ type: 'text', text }],
    basis: [MONTH_STEM],
    added_signals: [],
    health: [],
    ...over,
  };
}

/** 沒有 AI 文字的一段。 */
export function emptySection(
  key: ReportSection['key'],
  status: ReportSection['status'],
): ReportSection {
  return {
    key,
    status,
    unavailable_code: null,
    parts: [],
    basis: [],
    added_signals: [],
    health: [],
  };
}

export function report(over: Partial<Report> = {}): Report {
  return {
    kind: 'answer',
    sections: [
      section('summary', '', {
        parts: [
          { type: 'fact', id: MONTH_STEM.id },
          { type: 'text', text: '，先想再做。' },
        ],
      }),
      section('personality', '個性的第一段。\n\n個性的第二段。'),
      section('work', '工作的一段。'),
      section('money', '金錢的一段。'),
      section('relationships', '相處的一段。'),
      section('love', '感情的一段。'),
      section('wellbeing', '養生的一段。'),
      section('current_luck', '大運的一段。'),
    ],
    reading_version: 'v1',
    reference_date: null,
    year_note: null,
    ...over,
  };
}

/** 固定文案的回答：沒有 AI 文字。 */
export function fixedAnswer(kind: Answer['kind']): Answer {
  return answer({ kind, sections: [], next_questions: [] });
}

export interface SentQuestion {
  readonly url: string;
  readonly body: AskRequest;
  readonly signal: AbortSignal;
  reply(body: unknown, status?: number, headers?: Record<string, string>): Promise<void>;
  fail(code: string | null, status: number, extra?: FailExtra): Promise<void>;
  disconnect(): Promise<void>;
}

interface FailExtra {
  readonly details?: object;
  readonly headers?: Record<string, string>;
}

let pinia: Pinia;
let mounted: VueWrapper[] = [];
/** 送往提問與報告端點的請求。 */
export let sent: SentQuestion[] = [];
/** 下一次讀取狀態的回應；null 表示連線失敗。 */
export let status: { next: Status | null };

export function useExplainBackend(): void {
  beforeEach(() => {
    pinia = createPinia();
    setActivePinia(pinia);
    sent = [];
    mounted = [];
    status = { next: ENABLED };
    vi.stubGlobal('fetch', vi.fn<typeof fetch>(fakeFetch));
  });
  afterEach(() => {
    for (const wrapper of mounted) wrapper.unmount();
    vi.unstubAllGlobals();
    vi.useRealTimers();
  });
}

function fakeFetch(input: RequestInfo | URL, init?: RequestInit): Promise<Response> {
  const url = String(input);
  if (url.endsWith('/explain/status')) {
    return status.next === null
      ? Promise.reject(new TypeError('offline'))
      : Promise.resolve(new Response(JSON.stringify(status.next)));
  }
  // 不理會中止信號：較早的回應照樣會到，才驗得到頁面有沒有丟棄它。
  return new Promise((resolve, reject) => {
    const reply: SentQuestion['reply'] = async (body, code = 200, headers = {}) => {
      resolve(new Response(JSON.stringify(body), { status: code, headers }));
      await flushPromises();
    };
    sent.push({
      url,
      body: JSON.parse(String(init?.body)) as AskRequest,
      signal: init!.signal!,
      reply,
      fail: (code, httpStatus, { details = {}, headers = {} } = {}) =>
        reply(code && { error: { code, details } }, httpStatus, headers),
      disconnect: async () => {
        reject(new TypeError('network'));
        await flushPromises();
      },
    });
  });
}

/** 換上一張命盤，等同排盤完成。 */
export async function showChart(fixture = 'bazi-18-1-default'): Promise<void> {
  const chart = useChartStore();
  chart.$patch((state) => {
    state.request = structuredClone(CHART_REQUEST);
    state.response = loadFixture(fixture);
    state.status = 'success';
    state.chartRevision += 1;
  });
  await flushPromises();
}

/** 已排出命盤的頁面。 */
export async function openPage(): Promise<VueWrapper> {
  const wrapper = mount(BaziPage, { global: { plugins: [pinia] }, attachTo: document.body });
  mounted.push(wrapper);
  await useExplainStore().loadStatus();
  await showChart();
  return wrapper;
}

export async function chooseView(
  wrapper: VueWrapper,
  view: 'chart' | 'report' | 'ask',
): Promise<void> {
  await must(wrapper, `input[name="explain-view"][value="${view}"]`).setValue(true);
}

export async function openAsk(): Promise<VueWrapper> {
  const wrapper = await openPage();
  await chooseView(wrapper, 'ask');
  return wrapper;
}

export async function clickButton(wrapper: VueWrapper, name: string): Promise<void> {
  const button = wrapper.findAll('button').find((item) => item.text() === name);
  expect(button, `應有「${name}」按鈕`).toBeDefined();
  await button!.trigger('click');
  await flushPromises();
}

export function hasButton(wrapper: VueWrapper, name: string): boolean {
  return wrapper.findAll('button').some((item) => item.text() === name);
}

/** 已同意、可以提問的頁面。 */
export async function openConversation(): Promise<VueWrapper> {
  const wrapper = await openAsk();
  await clickButton(wrapper, '同意並開始');
  return wrapper;
}

/** 已同意、還沒產生報告的頁面。 */
export async function openReport(): Promise<VueWrapper> {
  const wrapper = await openPage();
  await chooseView(wrapper, 'report');
  await clickButton(wrapper, '同意並開始');
  return wrapper;
}

/** 按下「產生白話報告」或「再試一次」；回傳這一次的請求。 */
export async function writeReport(
  wrapper: VueWrapper,
  name = '產生白話報告',
): Promise<SentQuestion> {
  const before = sent.length;
  await clickButton(wrapper, name);
  expect(sent.length, '報告請求的次數').toBe(before + 1);
  return sent[before]!;
}

export async function type(wrapper: VueWrapper, text: string): Promise<void> {
  await must(wrapper, '#ask-text').setValue(text);
}

export function inputValue(wrapper: VueWrapper): string {
  return (must(wrapper, '#ask-text').element as HTMLTextAreaElement).value;
}

/** 打字並送出；回傳這一次的請求。 */
export async function ask(wrapper: VueWrapper, text: string): Promise<SentQuestion> {
  const before = sent.length;
  await type(wrapper, text);
  await must(wrapper, '.ask form').trigger('submit');
  expect(sent.length, '提問請求的次數').toBe(before + 1);
  return sent[before]!;
}

export async function askAndGet(
  wrapper: VueWrapper,
  text: string,
  reply: Answer = answer(),
): Promise<void> {
  await (await ask(wrapper, text)).reply(reply);
}

export function announcement(wrapper: VueWrapper): string {
  return must(wrapper, '[data-testid="explain-announcement"]').text();
}
