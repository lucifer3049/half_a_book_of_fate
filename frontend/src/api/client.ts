/**
 * 八字排盤 API 用戶端（tasks T126；FR-055、FR-063、FR-069；R-16）。
 *
 * - 只對固定網址 `POST /api/v1/bazi/chart` 發請求，出生資料只放在 JSON 本文，
 *   不放網址、查詢字串、片段或標頭。
 * - 原生 `fetch`；每次送出建立新的 `AbortController` 並遞增序號，同時中止前一個請求；
 *   只有序號等於最新者的結果有效，較早的結果回傳 `superseded`（呼叫端丟棄）。
 * - 不寫任何 log、不保存任何資料。
 */
import type { components } from './schema.gen';

type BaziChartRequest = components['schemas']['BaziChartRequest'];
type BaziChartResponse = components['schemas']['BaziChartResponse'];
type ErrorBody = components['schemas']['ErrorBody'];

export const CHART_ENDPOINT = '/api/v1/bazi/chart';

export type ChartOutcome =
  /** 200：命盤（含部分命盤與候選命盤）。 */
  | { readonly kind: 'success'; readonly seq: number; readonly data: BaziChartResponse }
  /** 錯誤回應（`error` 為契約 `ErrorBody`）；網路失敗時 `status` 為 null，無法解析時 `error` 為 null。 */
  | {
      readonly kind: 'failure';
      readonly seq: number;
      readonly status: number | null;
      readonly error: ErrorBody | null;
    }
  /** 已被較新的請求取代或已中止，呼叫端應丟棄。 */
  | { readonly kind: 'superseded'; readonly seq: number };

export interface ChartClient {
  submit(request: BaziChartRequest): Promise<ChartOutcome>;
  /** 中止進行中的請求；其結果回傳 `superseded`。 */
  abort(): void;
}

function isErrorResponse(body: unknown): body is { error: ErrorBody } {
  if (typeof body !== 'object' || body === null || !('error' in body)) return false;
  const error: unknown = body.error;
  return (
    typeof error === 'object' && error !== null && 'code' in error && typeof error.code === 'string'
  );
}

async function readJson(response: Response): Promise<unknown> {
  try {
    return await response.json();
  } catch {
    return null;
  }
}

export function createChartClient(): ChartClient {
  let latest = 0;
  let controller: AbortController | null = null;

  async function send(
    request: BaziChartRequest,
    seq: number,
    signal: AbortSignal,
  ): Promise<ChartOutcome> {
    const isCurrent = (): boolean => seq === latest && !signal.aborted;
    let response: Response;
    try {
      response = await globalThis.fetch(CHART_ENDPOINT, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
        body: JSON.stringify(request),
        cache: 'no-store',
        credentials: 'same-origin',
        referrerPolicy: 'no-referrer',
        signal,
      });
    } catch {
      return isCurrent()
        ? { kind: 'failure', seq, status: null, error: null }
        : { kind: 'superseded', seq };
    }
    const body = await readJson(response);
    if (!isCurrent()) return { kind: 'superseded', seq };
    if (response.ok && body !== null) {
      return { kind: 'success', seq, data: body as BaziChartResponse };
    }
    return {
      kind: 'failure',
      seq,
      status: response.status,
      error: isErrorResponse(body) ? body.error : null,
    };
  }

  return {
    submit(request) {
      controller?.abort();
      const current = new AbortController();
      controller = current;
      latest += 1;
      return send(request, latest, current.signal);
    },
    abort() {
      controller?.abort();
      controller = null;
    },
  };
}
