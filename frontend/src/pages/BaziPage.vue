<script setup lang="ts">
/**
 * 八字命盤頁（tasks T127、T133、T149、T163；FR-055、FR-058、FR-063、FR-066、FR-067、FR-069）。
 * 表單送出的請求本文交給 chart store；成功時顯示 ChartView，錯誤時顯示 ErrorPanel。
 * 切換設定時，舊命盤標「依舊設定」留在畫面上，回應後整張重建；改送出生資料時，舊命盤屬於另一次
 * 輸入，請求進行中暫時隱藏（FR-063）。載入狀態與完成以常駐的
 * aria-live 區域宣告；錯誤由 ErrorPanel 的 role="alert" 宣告。
 * 設定由表單與真太陽時對照直接交給 chart store 的 `applySettings`；送出新的出生資料時，顯示偏好
 * 回到預設，不沿用上一張命盤選的大運與流年。
 * 頁面只做代碼對照與排版，不計算命盤；出生資料只存在頁面記憶體。
 */
import { computed, nextTick, useTemplateRef, watch } from 'vue';
import type { components } from '../api/schema.gen';
import BirthForm, { type BirthFormField } from '../components/bazi/BirthForm.vue';
import ChartView from '../components/bazi/ChartView.vue';
import ErrorPanel from '../components/bazi/ErrorPanel.vue';
import { TRUE_SOLAR_SWITCH_ID } from '../components/bazi/trueSolarTime';
import { usePressedControl } from '../components/bazi/usePressedControl';
import ExplainTabs from '../components/explain/ExplainTabs.vue';
import { BIRTH_DATA_CHANGED_REMEDY, LONGITUDE_NOT_SENT_REMEDY, errorLabel } from '../labels';
import { useChartStore } from '../stores/chart';
import { useViewPrefsStore } from '../stores/viewPrefs';

type BaziChartRequest = components['schemas']['BaziChartRequest'];

const FORM_FIELDS: readonly BirthFormField[] = [
  'calendar',
  'date',
  'time',
  'shichen',
  'zi_part',
  'place',
  'longitude',
  'gender',
  'occurrence',
  'calendar_settings',
  'bazi_settings',
];

const chart = useChartStore();
const viewPrefs = useViewPrefsStore();
usePressedControl();

const birthForm = useTemplateRef<{
  readonly longitude: number | null;
  readonly isBirthDataChanged: boolean;
}>('birthForm');
const resultRegion = useTemplateRef<HTMLElement>('resultRegion');

/** 表單已改好、只差送出時的修正方式；其他情形為 null，用該代碼的固定說明。 */
function resubmitRemedy(code: string | null): string | null {
  const form = birthForm.value;
  if (code === 'CAL_LONGITUDE_REQUIRED' && typeof form?.longitude === 'number') {
    return LONGITUDE_NOT_SENT_REMEDY;
  }
  if (code === 'CAL_AMBIGUOUS_LOCAL_TIME' && form?.isBirthDataChanged) {
    return BIRTH_DATA_CHANGED_REMEDY;
  }
  return null;
}

const failureLabel = computed(() => {
  if (chart.status !== 'error') return null;
  const code = chart.failure?.code ?? null;
  const label = errorLabel(code);
  return { ...label, remedy: resubmitRemedy(code) ?? label.remedy };
});

const fieldErrors = computed<Partial<Record<BirthFormField, string>>>(() => {
  const field = failureLabel.value?.field;
  const match = FORM_FIELDS.find((name) => name === field);
  return match && failureLabel.value ? { [match]: failureLabel.value.remedy } : {};
});

const ambiguousCandidates = computed(() =>
  chart.failure?.code === 'CAL_AMBIGUOUS_LOCAL_TIME'
    ? (chart.failure.details?.candidates ?? [])
    : [],
);

/** 只改設定時表單照常可用：那次請求可能就是點下一個欄位觸發的，停用會讓點擊落空。 */
const isSubmitting = computed(() => chart.isLoading && !chart.isSwitchingSettings);

/** 候選命盤左右並列，頁面要放寬；請求進行中沿用上一次的結果，寬度才不會縮回再放寬。 */
const hasCandidates = computed(() => chart.response?.result_kind === 'candidates');

const visibleResponse = computed(() =>
  chart.status === 'success' || chart.isSwitchingSettings ? chart.response : null,
);

const announcement = computed(() => {
  if (chart.isSwitchingSettings) return '正在以新設定重新排盤，畫面上的命盤仍依舊設定。';
  if (chart.status === 'loading') return '排盤中，請稍候。';
  if (chart.status === 'success') {
    return hasCandidates.value ? '已排出兩張候選命盤。' : '命盤已更新。';
  }
  return '';
});

/**
 * 換上新結果時，舊命盤的控制項會被移除。焦點原在切換按鈕上就移到新的按鈕；原在命盤區的其他地方，
 * 或沒有新按鈕時，移到命盤區。焦點沒有遺失（例如在表單）就不動。捲動位置一律不變。
 */
watch(visibleResponse, async () => {
  const focused = document.activeElement;
  if (!resultRegion.value?.contains(focused)) return;
  const wasOnSwitch = focused?.id === TRUE_SOLAR_SWITCH_ID;
  await nextTick();
  if (document.activeElement !== document.body) return;
  const newSwitch = wasOnSwitch ? document.getElementById(TRUE_SOLAR_SWITCH_ID) : null;
  (newSwitch ?? resultRegion.value).focus({ preventScroll: true });
});

function onSubmit(request: BaziChartRequest): void {
  viewPrefs.reset();
  void chart.submit(request);
}
</script>

<template>
  <div class="ink">
    <header>
      <p class="brand">半卷命書</p>
    </header>

    <main class="mod bazi-page" :class="{ 'is-wide': hasCandidates }">
      <div class="mod-head">
        <div class="mod-title">
          <div>
            <h1>八字命盤</h1>
            <p class="bazi-page__privacy">資料只用於這次排盤、不會被保存。</p>
          </div>
        </div>
      </div>

      <div class="mod-body">
        <aside class="mod-side">
          <BirthForm
            ref="birthForm"
            :submitting="isSubmitting"
            :field-errors="fieldErrors"
            :ambiguous-candidates="ambiguousCandidates"
            @submit="onSubmit"
          />
        </aside>

        <section ref="resultRegion" class="mod-main" aria-label="命盤" tabindex="-1">
          <p class="sr-only" role="status" aria-live="polite">{{ announcement }}</p>

          <ErrorPanel
            v-if="chart.status === 'error'"
            :code="chart.failure?.code ?? null"
            :remedy="failureLabel?.remedy"
          />
          <ExplainTabs v-else-if="visibleResponse">
            <ChartView
              :key="chart.chartRevision"
              :response="visibleResponse"
              :previous-settings="chart.isSwitchingSettings"
            />
          </ExplainTabs>
          <div v-else class="empty">
            <p v-if="chart.isLoading">排盤中，請稍候。</p>
            <p v-else>填好出生資料並送出，命盤會排在這裡。</p>
          </div>
        </section>
      </div>
    </main>
  </div>
</template>
