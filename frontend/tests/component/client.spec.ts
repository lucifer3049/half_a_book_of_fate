/**
 * T112（client）：`src/api/client.ts`（FR-063、FR-069；US4 #10；R-16；
 * Edge Cases「頁面請求進行中再次切換設定或重送」）。
 *
 * - 只對固定網址 `/api/v1/bazi/chart` 發 POST，出生資料只在本文。
 * - 連續送出時，前一個請求被 abort，較早的回應被丟棄（遞增序號）。
 * - 不寫 log（不呼叫 console）。
 *
 * 出生資料為可辨識的合成金絲雀（FR-052），不是任何人的真實資料。
 */
import { afterEach, beforeEach, describe, expect, it, vi, type MockInstance } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import { CHART_ENDPOINT, createChartClient } from '../../src/api/client';

type BaziChartRequest = components['schemas']['BaziChartRequest'];
type BaziChartResponse = components['schemas']['BaziChartResponse'];
type ErrorResponse = components['schemas']['ErrorResponse'];

const CHART_FIXTURE = Object.values(
  import.meta.glob<BaziChartResponse>('../fixtures/bazi-18-1-default.json', {
    eager: true,
    import: 'default',
  }),
)[0]!;
const GENDER_ERROR = Object.values(
  import.meta.glob<ErrorResponse>('../fixtures/errors/BAZI_GENDER_REQUIRED.json', {
    eager: true,
    import: 'default',
  }),
)[0]!;

const CANARY_REQUEST: BaziChartRequest = {
  calendar: 'gregorian',
  gregorian_date: { year: 1977, month: 7, day: 17 },
  lunar_date: null,
  time: { precision: 'minute', hour: 7, minute: 17 },
  timezone: 'Pacific/Chatham',
  occurrence: null,
  longitude: 176.4321,
  date_uncertain: false,
  gender: 'female',
  calendar_settings: null,
  bazi_settings: null,
};
const CANARY_STRINGS = ['1977', '07:17', '7:17', 'Pacific', 'Chatham', '176.4321', 'female'];

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

interface Deferred {
  resolve: (response: Response) => void;
  reject: (reason: unknown) => void;
  init: RequestInit | undefined;
}

let fetchMock: MockInstance<typeof fetch>;
let consoleSpies: MockInstance[];

beforeEach(() => {
  fetchMock = vi.fn<typeof fetch>();
  vi.stubGlobal('fetch', fetchMock);
  consoleSpies = (['log', 'info', 'warn', 'error', 'debug', 'trace'] as const).map((method) =>
    vi.spyOn(console, method).mockImplementation(() => undefined),
  );
});

afterEach(() => {
  for (const spy of consoleSpies) {
    expect(spy).not.toHaveBeenCalled();
  }
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

function deferredFetch(): Deferred[] {
  const calls: Deferred[] = [];
  fetchMock.mockImplementation((_input, init) => {
    return new Promise<Response>((resolve, reject) => {
      const signal = init?.signal;
      signal?.addEventListener('abort', () =>
        reject(new DOMException('The operation was aborted.', 'AbortError')),
      );
      calls.push({ resolve, reject, init });
    });
  });
  return calls;
}

describe('請求只送往命盤端點，出生資料只在本文', () => {
  it('固定網址、POST、JSON 本文', async () => {
    fetchMock.mockResolvedValue(jsonResponse(CHART_FIXTURE));
    await createChartClient().submit(CANARY_REQUEST);

    expect(CHART_ENDPOINT).toBe('/api/v1/bazi/chart');
    expect(fetchMock).toHaveBeenCalledTimes(1);
    const [input, init] = fetchMock.mock.calls[0]!;
    expect(input).toBe('/api/v1/bazi/chart');
    expect(init?.method).toBe('POST');
    expect(new Headers(init?.headers).get('Content-Type')).toBe('application/json');
    expect(JSON.parse(String(init?.body))).toEqual(CANARY_REQUEST);
    expect(init?.signal).toBeInstanceOf(AbortSignal);
  });

  it('網址與標頭不含出生資料', async () => {
    fetchMock.mockResolvedValue(jsonResponse(CHART_FIXTURE));
    await createChartClient().submit(CANARY_REQUEST);
    const [input, init] = fetchMock.mock.calls[0]!;
    const headerText = JSON.stringify([...new Headers(init?.headers).entries()]);
    for (const canary of CANARY_STRINGS) {
      expect(String(input)).not.toContain(canary);
      expect(headerText).not.toContain(canary);
    }
    expect(String(input)).not.toMatch(/[?#]/);
  });
});

describe('回應處理', () => {
  it('200 回傳命盤', async () => {
    fetchMock.mockResolvedValue(jsonResponse(CHART_FIXTURE));
    const outcome = await createChartClient().submit(CANARY_REQUEST);
    expect(outcome).toEqual({ kind: 'success', seq: 1, data: CHART_FIXTURE });
  });

  it('錯誤回應回傳錯誤本文與狀態碼', async () => {
    fetchMock.mockResolvedValue(jsonResponse(GENDER_ERROR, 422));
    const outcome = await createChartClient().submit(CANARY_REQUEST);
    expect(outcome).toEqual({
      kind: 'failure',
      seq: 1,
      status: 422,
      error: GENDER_ERROR.error,
    });
  });

  it('無法解析的錯誤本文視為沒有錯誤碼', async () => {
    fetchMock.mockResolvedValue(new Response('<html>bad gateway</html>', { status: 502 }));
    const outcome = await createChartClient().submit(CANARY_REQUEST);
    expect(outcome).toEqual({ kind: 'failure', seq: 1, status: 502, error: null });
  });

  it('網路失敗不拋例外，回傳沒有狀態碼的失敗', async () => {
    fetchMock.mockRejectedValue(new TypeError('Failed to fetch'));
    const outcome = await createChartClient().submit(CANARY_REQUEST);
    expect(outcome).toEqual({ kind: 'failure', seq: 1, status: null, error: null });
  });
});

describe('只採用最後一次請求（序號與 AbortController）', () => {
  it('連續送出時中止前一個請求，較早的回應被丟棄', async () => {
    const calls = deferredFetch();
    const client = createChartClient();
    const first = client.submit(CANARY_REQUEST);
    const second = client.submit({ ...CANARY_REQUEST, gender: 'male' });

    expect(calls).toHaveLength(2);
    expect(calls[0]!.init?.signal?.aborted).toBe(true);
    expect(calls[1]!.init?.signal?.aborted).toBe(false);

    calls[1]!.resolve(jsonResponse(CHART_FIXTURE));
    expect(await second).toEqual({ kind: 'success', seq: 2, data: CHART_FIXTURE });
    expect(await first).toEqual({ kind: 'superseded', seq: 1 });
  });

  it('較早的回應晚到也被丟棄', async () => {
    const pending: ((response: Response) => void)[] = [];
    fetchMock.mockImplementation(() => new Promise<Response>((resolve) => pending.push(resolve)));
    const client = createChartClient();
    const first = client.submit(CANARY_REQUEST);
    const second = client.submit(CANARY_REQUEST);
    pending[1]!(jsonResponse(CHART_FIXTURE));
    pending[0]!(jsonResponse(GENDER_ERROR, 422));
    expect(await second).toMatchObject({ kind: 'success', seq: 2 });
    expect(await first).toEqual({ kind: 'superseded', seq: 1 });
  });

  it('序號逐次遞增', async () => {
    fetchMock.mockImplementation(() => Promise.resolve(jsonResponse(CHART_FIXTURE)));
    const client = createChartClient();
    expect((await client.submit(CANARY_REQUEST)).seq).toBe(1);
    expect((await client.submit(CANARY_REQUEST)).seq).toBe(2);
    expect((await client.submit(CANARY_REQUEST)).seq).toBe(3);
  });

  it('abort() 中止進行中的請求並丟棄其結果', async () => {
    const calls = deferredFetch();
    const client = createChartClient();
    const pending = client.submit(CANARY_REQUEST);
    client.abort();
    expect(calls[0]!.init?.signal?.aborted).toBe(true);
    expect(await pending).toEqual({ kind: 'superseded', seq: 1 });
  });
});
