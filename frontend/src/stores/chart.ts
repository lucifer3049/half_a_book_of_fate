/**
 * 命盤狀態（tasks T126；FR-063、FR-069；R-16；data-model §2.28、§3.2）。
 *
 * - 只存在頁面記憶體：不使用任何持久化外掛，不寫 localStorage、sessionStorage、
 *   IndexedDB 或 cookie；重新整理（重新建立 store）即清空。
 * - `request` 是最後一次送出的表單資料（`BirthForm` 產生的請求本文），供之後以新設定
 *   重送；`response` 是最後一次被採用的成功回應。
 * - 只採用最後一次請求的結果（client 的序號與 AbortController）；請求期間若已有命盤，
 *   `showingPreviousChart` 為 true，畫面須標「依舊設定」或暫時隱藏（FR-063）。
 * - 錯誤時清除命盤，避免把舊設定的命盤當成新設定的結果；錯誤只記代碼與細節，不記輸入。
 */
import { defineStore } from 'pinia';
import { computed, ref, shallowRef } from 'vue';
import { createChartClient } from '../api/client';
import type { components } from '../api/schema.gen';

type BaziChartRequest = components['schemas']['BaziChartRequest'];
type BaziChartResponse = components['schemas']['BaziChartResponse'];
type ErrorDetails = components['schemas']['ErrorDetails'];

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

  const isLoading = computed(() => status.value === 'loading');
  const showingPreviousChart = computed(
    () => status.value === 'loading' && response.value !== null,
  );

  async function submit(body: BaziChartRequest): Promise<void> {
    // JSON 複本：與送出的本文相同，也不受呼叫端之後修改或響應式代理影響。
    const snapshot = JSON.parse(JSON.stringify(body)) as BaziChartRequest;
    status.value = 'loading';
    const outcome = await client.submit(snapshot);
    if (outcome.kind === 'superseded') return;
    request.value = snapshot;
    if (outcome.kind === 'success') {
      response.value = outcome.data;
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
    request.value = null;
    response.value = null;
    failure.value = null;
    status.value = 'idle';
  }

  return { request, response, status, failure, isLoading, showingPreviousChart, submit, reset };
});
