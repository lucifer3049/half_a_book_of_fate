<script setup lang="ts">
/**
 * 命盤頁的「命盤／白話報告／問 AI」切換（003 tasks T027、T030、T060；FR-001、FR-021、FR-023、FR-027）。
 * 預設插槽是命盤。AI 沒有啟用時只輸出插槽，頁面與沒有這項功能時相同；本月額度用完時多一行說明。
 * 朗讀區放在這裡：使用者等待時可能切回命盤，回答好了也要聽得到。
 */
import { nextTick, ref, useTemplateRef, watch } from 'vue';
import { useExplainStore } from '../../stores/explain';
import AskPanel from './AskPanel.vue';
import ReportPanel from './ReportPanel.vue';
import { spokenAnswer } from './answerText';
import { BUDGET_REACHED_NOTE, STOP_NOTICES } from '../../labels/explain';

const explain = useExplainStore();
const view = ref<'chart' | 'report' | 'ask'>('chart');
const askOption = useTemplateRef<HTMLInputElement>('askOption');
const announcement = ref('');

function announceResult(): void {
  const answer = explain.turns.at(-1)?.answer;
  if (view.value !== 'ask') {
    announcement.value = explain.failure
      ? 'AI 沒有回答，請切到「問 AI」查看。'
      : 'AI 已回答，請切到「問 AI」查看。';
  } else if (explain.failure) {
    // 錯誤畫面自己會宣告。
    announcement.value = '';
  } else if (answer) {
    announcement.value = spokenAnswer(answer);
  }
}

watch(
  () => explain.pending,
  (pending) => {
    announcement.value = pending === null ? '' : '正在看你的命盤，請稍候。';
  },
);
watch([() => explain.turns.length, () => explain.failure], ([count, failure], [before]) => {
  if (count > before || failure) announceResult();
});

watch(
  () => explain.isReportPending,
  (isPending) => {
    // 危機或保護文案的朗讀不能被蓋掉。
    if (explain.stopped) return;
    if (isPending) {
      announcement.value = '正在寫報告，最久約兩分鐘。';
      return;
    }
    const { report, reportFailure } = explain;
    const isReading = view.value === 'report';
    // 取消時不必說；錯誤畫面自己會宣告。
    if (isReading ? !report : !report && !reportFailure) {
      announcement.value = '';
      return;
    }
    const result = report?.kind === 'answer' ? '報告寫好了' : '報告沒有寫成';
    announcement.value = isReading ? `${result}。` : `${result}，請切到「白話報告」查看。`;
  },
);

/** 按鈕隨分頁消失，焦點移到切換列。 */
async function switchToAsk(): Promise<void> {
  view.value = 'ask';
  await nextTick();
  askOption.value?.focus();
}

/** 危機與保護文案一定要看得到，人在命盤分頁時也切過來。 */
watch(
  () => explain.stopped,
  async (stopped) => {
    if (!stopped) return;
    view.value = 'ask';
    await nextTick();
    announcement.value = STOP_NOTICES[stopped].paragraphs.join('');
  },
);
</script>

<template>
  <template v-if="!explain.isEnabled">
    <p v-if="explain.isBudgetReached" class="notice-box" data-testid="budget-note">
      {{ BUDGET_REACHED_NOTE }}
    </p>
    <slot />
  </template>
  <template v-else>
    <div class="seg explain-tabs" role="radiogroup" aria-label="顯示方式">
      <label><input v-model="view" type="radio" name="explain-view" value="chart" />命盤</label>
      <label>
        <input v-model="view" type="radio" name="explain-view" value="report" />白話報告
      </label>
      <label>
        <input ref="askOption" v-model="view" type="radio" name="explain-view" value="ask" />問 AI
      </label>
    </div>
    <p class="sr-only" aria-live="polite" data-testid="explain-announcement">{{ announcement }}</p>
    <div v-show="view === 'chart'" class="explain-chart"><slot /></div>
    <ReportPanel v-if="view === 'report'" @ask="switchToAsk" />
    <AskPanel v-if="view === 'ask'" />
  </template>
</template>

<style scoped>
.explain-tabs {
  width: min(400px, 100%);
  margin: 0 auto;
}

.explain-tabs label {
  font: 600 17px var(--serif);
  letter-spacing: 0.08em;
}

.explain-chart {
  min-width: 0;
}
</style>
