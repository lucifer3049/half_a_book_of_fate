/**
 * T112（store）：`src/stores/chart.ts`、`src/stores/viewPrefs.ts`（FR-062、FR-063、
 * FR-069；US4 #10；R-16；data-model §2.28、§2.29、§3.2；Edge Cases「頁面請求進行中
 * 再次切換設定或重送」「頁面重新整理或離開」）。
 *
 * - 不寫 localStorage、sessionStorage、IndexedDB、cookie（以 spy 驗證），不呼叫 console。
 * - 重新建立 store（等同重新整理頁面）後，表單資料與命盤都清空。
 * - 只採用最後一次請求的結果；請求期間舊命盤標「依舊設定」。
 * - 大運與流年選擇只改顯示偏好，不觸發請求。
 * - T211（FR-063、FR-073；research R-27）：`applySettings` 是唯一送出設定變更的入口。
 *
 * 出生資料為可辨識的合成金絲雀（FR-052）。
 */
import { createPinia, setActivePinia } from 'pinia';
import { afterEach, beforeEach, describe, expect, it, vi, type MockInstance } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import { useChartStore } from '../../src/stores/chart';
import { useViewPrefsStore } from '../../src/stores/viewPrefs';

type BaziChartRequest = components['schemas']['BaziChartRequest'];
type BaziChartResponse = components['schemas']['BaziChartResponse'];
type ErrorResponse = components['schemas']['ErrorResponse'];

const CHARTS = import.meta.glob<BaziChartResponse>('../fixtures/bazi-*.json', {
  eager: true,
  import: 'default',
});
const DEFAULT_CHART = CHARTS['../fixtures/bazi-18-1-default.json']!;
const EXTENDED_CHART = CHARTS['../fixtures/bazi-18-1-extended-tongzi.json']!;
const ZI_ERROR = Object.values(
  import.meta.glob<ErrorResponse>('../fixtures/errors/CAL_ZI_HOUR_UNSPECIFIED.json', {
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

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

let fetchMock: MockInstance<typeof fetch>;
let watched: MockInstance[];
let indexedDbOpen: MockInstance;

beforeEach(() => {
  setActivePinia(createPinia());
  fetchMock = vi.fn<typeof fetch>();
  vi.stubGlobal('fetch', fetchMock);
  indexedDbOpen = vi.fn();
  vi.stubGlobal('indexedDB', { open: indexedDbOpen, deleteDatabase: vi.fn() });
  watched = [
    vi.spyOn(Storage.prototype, 'setItem'),
    vi.spyOn(Storage.prototype, 'getItem'),
    vi.spyOn(Storage.prototype, 'removeItem'),
    vi.spyOn(Storage.prototype, 'clear'),
    vi.spyOn(Document.prototype, 'cookie', 'set'),
    vi.spyOn(Document.prototype, 'cookie', 'get'),
    ...(['log', 'info', 'warn', 'error', 'debug', 'trace'] as const).map((method) =>
      vi.spyOn(console, method).mockImplementation(() => undefined),
    ),
  ];
});

afterEach(() => {
  for (const spy of watched) {
    expect(spy).not.toHaveBeenCalled();
  }
  expect(indexedDbOpen).not.toHaveBeenCalled();
  expect(window.location.href).not.toContain('1977');
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe('chart store', () => {
  it('初始為空', () => {
    const store = useChartStore();
    expect(store.status).toBe('idle');
    expect(store.request).toBeNull();
    expect(store.response).toBeNull();
    expect(store.failure).toBeNull();
    expect(store.showingPreviousChart).toBe(false);
  });

  it('送出成功後保存表單資料與命盤（只在記憶體）', async () => {
    fetchMock.mockResolvedValue(jsonResponse(DEFAULT_CHART));
    const store = useChartStore();
    const request = structuredClone(CANARY_REQUEST);
    const pending = store.submit(request);
    expect(store.status).toBe('loading');
    await pending;

    expect(store.status).toBe('success');
    expect(store.response).toEqual(DEFAULT_CHART);
    expect(store.request).toEqual(CANARY_REQUEST);
    request.gender = 'male';
    expect(store.request?.gender).toBe('female');
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it('錯誤回應記錄錯誤碼與細節，不保留命盤', async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse(DEFAULT_CHART));
    fetchMock.mockResolvedValueOnce(jsonResponse(ZI_ERROR, 422));
    const store = useChartStore();
    await store.submit(CANARY_REQUEST);
    await store.submit(CANARY_REQUEST);

    expect(store.status).toBe('error');
    expect(store.failure).toEqual({
      status: 422,
      code: 'CAL_ZI_HOUR_UNSPECIFIED',
      details: ZI_ERROR.error.details,
    });
    expect(store.response).toBeNull();
  });

  it('網路失敗記錄為沒有錯誤碼的錯誤', async () => {
    fetchMock.mockRejectedValue(new TypeError('Failed to fetch'));
    const store = useChartStore();
    await store.submit(CANARY_REQUEST);
    expect(store.status).toBe('error');
    expect(store.failure).toEqual({ status: null, code: null, details: null });
  });

  it('請求期間舊命盤標示為依舊設定，回應後一次替換', async () => {
    let release: (response: Response) => void = () => undefined;
    fetchMock.mockResolvedValueOnce(jsonResponse(DEFAULT_CHART));
    fetchMock.mockImplementationOnce(() => new Promise<Response>((resolve) => (release = resolve)));
    const store = useChartStore();
    await store.submit(CANARY_REQUEST);
    const pending = store.submit({ ...CANARY_REQUEST, gender: 'male' });

    expect(store.status).toBe('loading');
    expect(store.showingPreviousChart).toBe(true);
    expect(store.response).toEqual(DEFAULT_CHART);

    release(jsonResponse(EXTENDED_CHART));
    await pending;
    expect(store.showingPreviousChart).toBe(false);
    expect(store.response).toEqual(EXTENDED_CHART);
  });

  it('只採用最後一次請求：較早的回應晚到時被丟棄', async () => {
    const pending: ((response: Response) => void)[] = [];
    fetchMock.mockImplementation(() => new Promise<Response>((resolve) => pending.push(resolve)));
    const store = useChartStore();
    const first = store.submit(CANARY_REQUEST);
    const second = store.submit({ ...CANARY_REQUEST, gender: 'male' });

    pending[1]!(jsonResponse(EXTENDED_CHART));
    await second;
    pending[0]!(jsonResponse(DEFAULT_CHART));
    await first;

    expect(store.status).toBe('success');
    expect(store.response).toEqual(EXTENDED_CHART);
    expect(store.request?.gender).toBe('male');
  });

  it('較早的錯誤晚到時也不覆蓋較新的命盤', async () => {
    const pending: ((response: Response) => void)[] = [];
    fetchMock.mockImplementation(() => new Promise<Response>((resolve) => pending.push(resolve)));
    const store = useChartStore();
    const first = store.submit(CANARY_REQUEST);
    const second = store.submit(CANARY_REQUEST);
    pending[1]!(jsonResponse(DEFAULT_CHART));
    await second;
    pending[0]!(jsonResponse(ZI_ERROR, 422));
    await first;
    expect(store.status).toBe('success');
    expect(store.failure).toBeNull();
    expect(store.response).toEqual(DEFAULT_CHART);
  });

  it('reset() 清空表單資料、命盤與錯誤', async () => {
    fetchMock.mockResolvedValue(jsonResponse(DEFAULT_CHART));
    const store = useChartStore();
    await store.submit(CANARY_REQUEST);
    store.reset();
    expect(store.status).toBe('idle');
    expect(store.request).toBeNull();
    expect(store.response).toBeNull();
    expect(store.failure).toBeNull();
  });

  it('重新建立 store（重新整理頁面）後表單與命盤都清空', async () => {
    fetchMock.mockResolvedValue(jsonResponse(DEFAULT_CHART));
    const before = useChartStore();
    await before.submit(CANARY_REQUEST);
    expect(before.response).not.toBeNull();

    setActivePinia(createPinia());
    const after = useChartStore();
    expect(after.request).toBeNull();
    expect(after.response).toBeNull();
    expect(after.status).toBe('idle');
  });
});

describe('chart store 的設定（T211；data-model §2.28；R-27）', () => {
  /** 還沒改過的設定送 null，由後端採預設值；神煞集合與童子煞由表單明示。 */
  const UNTOUCHED = {
    calendar_settings: {
      year_boundary: null,
      late_zi_day: null,
      late_zi_hour_stem_basis: null,
      true_solar_time: 'off',
      lunar_table_basis: null,
    },
    bazi_settings: {
      earth_growth: null,
      yangren_method: null,
      hidden_stem_order: null,
      shensha_self_seat: null,
      sanhe_shensha_basis: null,
      wu_wei_combination: null,
      qiyun_conversion: null,
      qiyun_display: null,
      shensha_set: 'core',
      xuetang_method: null,
      tongzi_sha: 'off',
      xueren_method: null,
      tiande_zhongyue: null,
      xiaoyun: null,
      fuyin_scope: null,
      palace_month_change: null,
      tai_yuan_method: null,
    },
  };

  function sentBodies(): BaziChartRequest[] {
    return fetchMock.mock.calls.map(
      ([, init]) => JSON.parse(String(init?.body)) as BaziChartRequest,
    );
  }

  it('還沒送出過表單：只更新設定，不發請求', async () => {
    const store = useChartStore();
    expect(store.formSettings.true_solar_time).toBe(false);
    await store.applySettings({ true_solar_time: true });
    expect(store.formSettings.true_solar_time).toBe(true);
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it('送出後每次變更送一次請求，帶整組設定並保留先前的變更', async () => {
    fetchMock.mockImplementation(async () => jsonResponse(DEFAULT_CHART));
    const store = useChartStore();
    await store.submit(CANARY_REQUEST);
    await store.applySettings({ calendar_settings: { year_boundary: 'lunar_new_year' } });
    await store.applySettings({ true_solar_time: true });
    await store.applySettings({ bazi_settings: { hidden_stem_order: 'book' } });

    const calendar = { ...UNTOUCHED.calendar_settings, year_boundary: 'lunar_new_year' };
    expect(sentBodies()).toEqual([
      CANARY_REQUEST,
      { ...CANARY_REQUEST, ...UNTOUCHED, calendar_settings: calendar },
      {
        ...CANARY_REQUEST,
        ...UNTOUCHED,
        calendar_settings: { ...calendar, true_solar_time: 'on' },
      },
      {
        ...CANARY_REQUEST,
        calendar_settings: { ...calendar, true_solar_time: 'on' },
        bazi_settings: { ...UNTOUCHED.bazi_settings, hidden_stem_order: 'book' },
      },
    ]);
  });

  it('reset() 一併清掉設定', async () => {
    const store = useChartStore();
    await store.applySettings({ true_solar_time: true });
    store.reset();
    expect(store.formSettings.true_solar_time).toBe(false);
  });
});

describe('viewPrefs store', () => {
  const NO_LUCK = { single: null, before_transition: null, after_transition: null };

  it('預設顯示大運、流年兩欄，未選大運與流年（data-model §2.29）', () => {
    const prefs = useViewPrefsStore();
    expect(prefs.showLuckColumns).toBe(true);
    expect(prefs.selectedLuck).toEqual(NO_LUCK);
    expect(prefs.selectedLiunianYear).toBeNull();
  });

  it('大運每張命盤一份；選擇大運、流年與兩欄只改顯示偏好，不發請求（FR-062）', () => {
    const prefs = useViewPrefsStore();
    prefs.selectLuck('before_transition', 3);
    prefs.selectLuck('after_transition', 'childhood');
    expect(prefs.selectedLuck).toEqual({
      single: null,
      before_transition: 3,
      after_transition: 'childhood',
    });
    prefs.showLuckColumns = false;
    expect(prefs.showLuckColumns).toBe(false);
    prefs.selectLiunianYear(2006);
    expect(prefs.selectedLiunianYear).toBe(2006);
    prefs.selectLiunianYear(null);
    expect(prefs.selectedLiunianYear).toBeNull();
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it('reset() 回到預設；重新建立後也是預設', () => {
    const prefs = useViewPrefsStore();
    prefs.selectLuck('single', 3);
    prefs.showLuckColumns = false;
    prefs.selectLiunianYear(1994);
    prefs.reset();
    expect(prefs.selectedLuck).toEqual(NO_LUCK);
    expect(prefs.showLuckColumns).toBe(true);
    expect(prefs.selectedLiunianYear).toBeNull();

    prefs.selectLuck('single', 3);
    setActivePinia(createPinia());
    expect(useViewPrefsStore().selectedLuck).toEqual(NO_LUCK);
  });
});
