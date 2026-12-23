/**
 * 命盤狀態（tasks T126、T163；FR-063、FR-069；R-16；data-model §2.28、§3.2）。
 *
 * - 只存在頁面記憶體：不使用任何持久化外掛，不寫 localStorage、sessionStorage、
 *   IndexedDB 或 cookie；重新整理（重新建立 store）即清空。
 * - `request` 是最後一次有結果的請求本文；`response` 是最後一次被採用的成功回應。
 * - 切換設定（`switchSettings`）以最後一次送出的出生資料加新設定重送，不讀表單上還沒送出的
 *   修改；還沒送出過表單時不發請求。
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

/** 切換設定時換掉的部分；`longitude` 只在採用真太陽時才需要一併更新。 */
export type SettingsChange = Pick<BaziChartRequest, 'calendar_settings' | 'bazi_settings'> &
  Partial<Pick<BaziChartRequest, 'longitude'>>;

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

  const request = shallowRef<BaziChartRequest | null>(null);
  const response = shallowRef<BaziChartResponse | null>(null);
  const status = ref<ChartStatus>('idle');
  const failure = shallowRef<ChartFailure | null>(null);
  /** 最後一次送出的請求本文，可能還沒有結果。 */
  let latestSent: BaziChartRequest | null = null;
  /** 進行中的請求換了出生資料：畫面上的舊命盤屬於另一次輸入。 */
  const birthDataPending = ref(false);
  /** 每採用一張新命盤就加一；畫面以此整張重建，不留舊命盤的狀態。 */
  const chartRevision = ref(0);

  const isLoading = computed(() => status.value === 'loading');
  const showingPreviousChart = computed(
    () => status.value === 'loading' && response.value !== null,
  );

  const isSwitchingSettings = computed(() => showingPreviousChart.value && !birthDataPending.value);

  async function submit(body: BaziChartRequest): Promise<void> {
    birthDataPending.value = true;
    await send(body);
  }

  async function switchSettings(change: SettingsChange): Promise<void> {
    if (latestSent) await send({ ...latestSent, ...change });
  }

  async function send(body: BaziChartRequest): Promise<void> {
    // JSON 複本：與送出的本文相同，也不受呼叫端之後修改或響應式代理影響。
    const snapshot = JSON.parse(JSON.stringify(body)) as BaziChartRequest;
    latestSent = snapshot;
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
    latestSent = null;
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
    submit,
    switchSettings,
    reset,
  };
});
