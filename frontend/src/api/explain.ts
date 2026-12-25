/**
 * AI 解說 API 用戶端（003 tasks T027、T030；FR-009；contracts/explain-api.md）。
 *
 * 問題與命盤請求只放在 JSON 本文，不放網址或標頭；不寫 log，不保存。
 */
import type { components } from './explain.gen';

type S = components['schemas'];
export type ExplainStatus = S['ExplainStatus'];
export type ExplainTerms = S['ExplainTerms'];
export type ExplainAnswer = S['ExplainAnswer'];
export type ExplainFact = S['ExplainFact'];
export type ExplainReport = S['ExplainReport'];
export type ExplainReportSection = S['ExplainReportSection'];

export const STATUS_ENDPOINT = '/api/v1/explain/status';
export const ANSWERS_ENDPOINT = '/api/v1/explain/bazi/answers';
export const REPORTS_ENDPOINT = '/api/v1/explain/bazi/reports';

export interface ExplainFailure {
  /** HTTP 狀態碼；網路失敗時為 null。 */
  readonly status: number | null;
  /** 錯誤碼；回應無法解析時為 null。 */
  readonly code: string | null;
  readonly field: string | null;
  /** 發現的個資類別代碼。 */
  readonly categories: readonly string[];
  /** 伺服器要求等待的秒數（`Retry-After`）。 */
  readonly retryAfterSeconds: number | null;
}

export type Outcome<Answer> =
  | { readonly kind: 'answer'; readonly answer: Answer }
  | { readonly kind: 'failure'; readonly failure: ExplainFailure };

const PRIVATE_REQUEST = {
  cache: 'no-store',
  credentials: 'same-origin',
  referrerPolicy: 'no-referrer',
} as const satisfies RequestInit;

async function readJson(response: Response): Promise<unknown> {
  try {
    return await response.json();
  } catch {
    return null;
  }
}

/** 讀不到時回傳 null，頁面就不顯示提問入口。 */
export async function fetchStatus(): Promise<ExplainStatus | null> {
  try {
    const response = await globalThis.fetch(STATUS_ENDPOINT, {
      ...PRIVATE_REQUEST,
      headers: { Accept: 'application/json' },
    });
    return response.ok ? ((await readJson(response)) as ExplainStatus | null) : null;
  } catch {
    return null;
  }
}

function hasSections(body: unknown): boolean {
  return (
    typeof body === 'object' && body !== null && 'sections' in body && Array.isArray(body.sections)
  );
}

function retryAfterSeconds(response: Response): number | null {
  const seconds = Number(response.headers.get('Retry-After') ?? NaN);
  return Number.isFinite(seconds) ? seconds : null;
}

function failureOf(response: Response, body: unknown): ExplainFailure {
  const error = (body as Partial<S['ErrorResponse']> | null)?.error;
  return {
    status: response.status,
    code: error?.code ?? null,
    field: error?.details?.field ?? null,
    categories: error?.details?.categories ?? [],
    retryAfterSeconds: retryAfterSeconds(response),
  };
}

const NO_RESPONSE: ExplainFailure = {
  status: null,
  code: null,
  field: null,
  categories: [],
  retryAfterSeconds: null,
};

async function post<Answer>(
  endpoint: string,
  request: object,
  signal: AbortSignal,
): Promise<Outcome<Answer>> {
  let response: Response;
  try {
    response = await globalThis.fetch(endpoint, {
      ...PRIVATE_REQUEST,
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify(request),
      signal,
    });
  } catch {
    return { kind: 'failure', failure: NO_RESPONSE };
  }
  const body = await readJson(response);
  return response.ok && hasSections(body)
    ? { kind: 'answer', answer: body as Answer }
    : { kind: 'failure', failure: failureOf(response, body) };
}

export function askQuestion(
  request: S['ExplainAnswerRequest'],
  signal: AbortSignal,
): Promise<Outcome<ExplainAnswer>> {
  return post(ANSWERS_ENDPOINT, request, signal);
}

export function requestReport(
  request: S['ExplainReportRequest'],
  signal: AbortSignal,
): Promise<Outcome<ExplainReport>> {
  return post(REPORTS_ENDPOINT, request, signal);
}
