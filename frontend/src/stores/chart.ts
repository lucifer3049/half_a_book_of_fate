/**
 * 命盤狀態（tasks T126、T163、T216a、T241；FR-063、FR-069、FR-073、FR-077；R-16、R-27；
 * data-model §2.28、§3.2）。
 *
 * - 只存在頁面記憶體：不使用任何持久化外掛，不寫 localStorage、sessionStorage、
 *   IndexedDB 或 cookie；重新整理（重新建立 store）即清空。
 * - `request` 是最後一次有結果的請求本文；`response` 是最後一次被採用的成功回應。
 * - `formSettings` 是全頁唯一一份設定；變更一律經 `applySettings`，由它送出恰好一次請求。
 * - 切換設定以最後一次送出的出生資料加新設定重送，不讀表單上還沒送出的修改（時區與經度也是）；
 *   還沒送出過表單時只更新設定，不發請求。
 * - 例外是對照選項的「換成太陽時間」：它需要經度，出生資料沒改過時才併入表單的經度送出；其他情形
 *   只記下選擇（`isSolarPending`），不寫進 `formSettings`，所以改其他設定仍以「不換」送出。
 * - 只採用最後一次請求的結果（client 的序號與 AbortController）；請求期間若已有命盤，
 *   `showingPreviousChart` 為 true。舊命盤與這次請求是同一筆出生資料、只差設定時
 *   `isSwitchingSettings` 才為 true，畫面標「依舊設定」；否則暫時隱藏（FR-063）。
 * - 錯誤時清除命盤，避免把舊設定的命盤當成新設定的結果；錯誤只記代碼與細節，不記輸入。
 */
import { defineStore } from 'pinia';
import { computed, ref, shallowRef } from 'vue';
import { createChartClient } from '../api/client';
import type { components } from '../api/schema.gen';

type BaziChartRequest = components['schemas']['BaziChartRequest'];
type BaziChartResponse = components['schemas']['BaziChartResponse'];
type ErrorDetails = components['schemas']['ErrorDetails'];

type CalendarRuleSettings = components['schemas']['CalendarRuleSettings'];
type BaziRuleSettings = components['schemas']['BaziRuleSettings'];

/** 後端固定、頁面不提供選擇的設定。 */
type FixedCalendarSetting = 'lunar_table_basis';
type FixedBaziSetting =
  | 'xiaoyun'
  | 'fuyin_scope'
  | 'palace_month_change'
  | 'tai_yuan_method'
  | 'zodiac_year_boundary'
  | 'seasonal_earth_months'
  | 'month_commander_method';

/** 還沒改過的項目為 null，由後端採預設值（FR-040）。 */
type Unset<T> = { readonly [K in keyof T]: T[K] | null };

export interface FormSettings {
  readonly true_solar_time: boolean;
  readonly calendar_settings: Unset<
    Omit<CalendarRuleSettings, FixedCalendarSetting | 'true_solar_time'>
  >;
  readonly bazi_settings: Unset<Omit<BaziRuleSettings, FixedBaziSetting>>;
}

/** 只寫要改的項目，其餘保留。 */
export interface FormSettingsChange {
  /** 換成太陽時間時併入上次請求的經度。 */
  readonly longitude?: number;
  readonly true_solar_time?: boolean;
  readonly calendar_settings?: Partial<FormSettings['calendar_settings']>;
  readonly bazi_settings?: Partial<FormSettings['bazi_settings']>;
}

const UNTOUCHED_SETTINGS: FormSettings = {
  true_solar_time: false,
  calendar_settings: { year_boundary: null, late_zi_day: null, late_zi_hour_stem_basis: null },
  bazi_settings: {
    earth_growth: null,
    yangren_method: null,
    hidden_stem_order: null,
    shensha_self_seat: null,
    sanhe_shensha_basis: null,
    wu_wei_combination: null,
    qiyun_conversion: null,
    qiyun_display: null,
    shensha_set: 'extended',
    xuetang_method: null,
    tongzi_sha: 'off',
    xueren_method: null,
    tiande_zhongyue: null,
  },
};

/** 送往後端的兩組設定；固定設定送 null。 */
export function toRequestSettings(
  settings: FormSettings,
): Pick<BaziChartRequest, 'calendar_settings' | 'bazi_settings'> {
  return {
    calendar_settings: {
      ...settings.calendar_settings,
      true_solar_time: settings.true_solar_time ? 'on' : 'off',
      lunar_table_basis: null,
    },
    bazi_settings: {
      ...settings.bazi_settings,
      xiaoyun: null,
      fuyin_scope: null,
      palace_month_change: null,
      tai_yuan_method: null,
      zodiac_year_boundary: null,
      seasonal_earth_months: null,
      month_commander_method: null,
    },
  };
}

/** 請求中屬於出生資料的部分；經度與設定另外處理。 */
export type BirthData = Omit<BaziChartRequest, 'longitude' | 'calendar_settings' | 'bazi_settings'>;

/** 以值比較；欄位逐一列出，不受物件的欄位次序影響。 */
function isSameBirthData(a: BirthData, b: BirthData): boolean {
  const valuesOf = (birth: BirthData) =>
    JSON.stringify([
      birth.calendar,
      birth.gregorian_date,
      birth.lunar_date,
      birth.time,
      birth.timezone,
      birth.occurrence,
      birth.date_uncertain,
      birth.gender,
    ]);
  return valuesOf(a) === valuesOf(b);
}

export type ChartStatus = 'idle' | 'loading' | 'success' | 'error';

export interface ChartFailure {
  /** HTTP 狀態碼；網路失敗時為 null。 */
  readonly status: number | null;
  /** 錯誤碼；回應無法解析時為 null（顯示通用說明）。 */
  readonly code: string | null;
  readonly details: ErrorDetails | null;
}

export const useChartStore = defineStore('chart', () => {
  const client = createChartClient();

  const formSettings = shallowRef<FormSettings>(UNTOUCHED_SETTINGS);
  const request = shallowRef<BaziChartRequest | null>(null);
  const response = shallowRef<BaziChartResponse | null>(null);
  const status = ref<ChartStatus>('idle');
  const failure = shallowRef<ChartFailure | null>(null);
  /** 最後一次送出的請求本文，可能還沒有結果。 */
  const latestRequest = shallowRef<BaziChartRequest | null>(null);
  /** 選了「換成太陽時間」而還沒生效：等使用者按「排出八字」，或等經度填好。 */
  const pendingSolarTime = ref<'submit' | 'longitude' | null>(null);
  /** 進行中的請求換了出生資料：畫面上的舊命盤屬於另一次輸入。 */
  const birthDataPending = ref(false);
  /** 每採用一張新命盤就加一；畫面以此整張重建，不留舊命盤的狀態。 */
  const chartRevision = ref(0);

  const isLoading = computed(() => status.value === 'loading');
  const showingPreviousChart = computed(
    () => status.value === 'loading' && response.value !== null,
  );

  const isSwitchingSettings = computed(() => showingPreviousChart.value && !birthDataPending.value);

  const isSolarPending = computed(() => pendingSolarTime.value !== null);
  const isAwaitingLongitude = computed(() => pendingSolarTime.value === 'longitude');

  /** 表單的出生資料與上次送出的相同；還沒填完（null）或沒送出過時為 false。 */
  function isLatestBirthData(birth: BirthData | null): boolean {
    return (
      birth !== null && latestRequest.value !== null && isSameBirthData(birth, latestRequest.value)
    );
  }

  async function submit(body: BaziChartRequest): Promise<void> {
    birthDataPending.value = true;
    await send(body);
  }

  /** 變更設定的唯一入口。 */
  async function applySettings(change: FormSettingsChange): Promise<void> {
    const current = formSettings.value;
    formSettings.value = {
      true_solar_time: change.true_solar_time ?? current.true_solar_time,
      calendar_settings: { ...current.calendar_settings, ...change.calendar_settings },
      bazi_settings: { ...current.bazi_settings, ...change.bazi_settings },
    };
    if (change.true_solar_time !== undefined) pendingSolarTime.value = null;
    const latest = latestRequest.value;
    if (!latest) return;
    const longitude = change.longitude ?? latest.longitude;
    await send({ ...latest, longitude, ...toRequestSettings(formSettings.value) });
  }

  /** 對照選項選了「換成太陽時間」（ui-easy-input §6.1）；`birth` 是表單目前的出生資料。 */
  async function chooseSolarTime(birth: BirthData | null, longitude: number | null): Promise<void> {
    if (!response.value || !isLatestBirthData(birth)) {
      pendingSolarTime.value = 'submit';
    } else if (longitude === null) {
      pendingSolarTime.value = 'longitude';
    } else {
      await applySettings({ true_solar_time: true, longitude });
    }
  }

  /** 對照選項改選「不換」：還沒生效的只要取消。 */
  async function chooseClockTime(): Promise<void> {
    pendingSolarTime.value = null;
    if (formSettings.value.true_solar_time) await applySettings({ true_solar_time: false });
  }

  /** 送出表單前，讓還沒生效的選擇一起生效。 */
  function adoptPendingSolarTime(): void {
    if (!isSolarPending.value) return;
    formSettings.value = { ...formSettings.value, true_solar_time: true };
    pendingSolarTime.value = null;
  }

  async function resetSettings(): Promise<void> {
    await applySettings(UNTOUCHED_SETTINGS);
  }

  async function send(body: BaziChartRequest): Promise<void> {
    // JSON 複本：與送出的本文相同，也不受呼叫端之後修改或響應式代理影響。
    const snapshot = JSON.parse(JSON.stringify(body)) as BaziChartRequest;
    latestRequest.value = snapshot;
    status.value = 'loading';
    const outcome = await client.submit(snapshot);
    if (outcome.kind === 'superseded') return;
    request.value = snapshot;
    birthDataPending.value = false;
    if (outcome.kind === 'success') {
      response.value = outcome.data;
      chartRevision.value += 1;
      failure.value = null;
      status.value = 'success';
      return;
    }
    response.value = null;
    failure.value = {
      status: outcome.status,
      code: outcome.error?.code ?? null,
      details: outcome.error?.details ?? null,
    };
    status.value = 'error';
  }

  function reset(): void {
    client.abort();
    formSettings.value = UNTOUCHED_SETTINGS;
    pendingSolarTime.value = null;
    latestRequest.value = null;
    birthDataPending.value = false;
    request.value = null;
    response.value = null;
    failure.value = null;
    status.value = 'idle';
  }

  return {
    request,
    response,
    status,
    failure,
    chartRevision,
    isLoading,
    showingPreviousChart,
    isSwitchingSettings,
    formSettings,
    latestRequest,
    isSolarPending,
    isAwaitingLongitude,
    isLatestBirthData,
    chooseSolarTime,
    chooseClockTime,
    adoptPendingSolarTime,
    resetSettings,
    submit,
    applySettings,
    reset,
  };
});
