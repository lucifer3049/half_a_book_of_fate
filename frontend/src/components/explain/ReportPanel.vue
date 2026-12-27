<script setup lang="ts">
/**
 * 「白話報告」分頁（003 tasks T030、T050；US4；FR-021、FR-023、FR-027、FR-028、FR-030、FR-033）。
 *
 * 只有按下按鈕才產生。第一段「一句話重點」當作開頭，命盤依據收在每一段下面。
 * 按鈕隨畫面消失時，焦點移到這一頁的標題。
 */
import { computed, nextTick, useTemplateRef, watch } from 'vue';
import {
  AI_NOTE,
  REPORT_NOT_SUPPORTED,
  REPORT_REMINDERS,
  REPORT_TITLES,
  emptySectionText,
  reportFailureMessage,
  reportKindMessage,
  yearNoteText,
} from '../../labels/explain';
import { useChartStore } from '../../stores/chart';
import { useExplainStore } from '../../stores/explain';
import BasisList from './BasisList.vue';
import ExplainGate from './ExplainGate.vue';
import WaitingNote from './WaitingNote.vue';
import { paragraphsOf } from './answerText';

defineEmits<{ ask: [] }>();

const chart = useChartStore();
const explain = useExplainStore();
const heading = useTemplateRef<HTMLElement>('heading');

const hasCandidates = computed(() => chart.response?.result_kind === 'candidates');
const message = computed(() => {
  if (hasCandidates.value) return REPORT_NOT_SUPPORTED;
  const { report, reportFailure: failure } = explain;
  if (failure) return reportFailureMessage(failure, failure.at);
  return report && reportKindMessage(report.kind);
});
const written = computed(() => {
  const { report } = explain;
  if (report?.kind !== 'answer') return null;
  const sections = report.sections
    .filter((section) => Object.hasOwn(REPORT_TITLES, section.key))
    .map((section) => ({
      ...section,
      title: REPORT_TITLES[section.key],
      paragraphs: paragraphsOf([section]),
    }));
  return { ...report, sections, hasAiText: sections.some((item) => item.paragraphs.length > 0) };
});

async function focusHeading(): Promise<void> {
  await nextTick();
  heading.value?.focus();
}

function write(): void {
  void explain.writeReport();
  void focusHeading();
}

function cancel(): void {
  explain.clearReport();
  void focusHeading();
}

watch(
  () => explain.isReportPending,
  async (isPending) => {
    await nextTick();
    if (!isPending && document.activeElement === document.body) heading.value?.focus();
  },
);
</script>

<template>
  <section class="report" aria-labelledby="report-title">
    <h2 id="report-title" ref="heading" class="sr-only" tabindex="-1">白話報告</h2>
    <ExplainGate
      :open="hasCandidates || explain.isReportPending || written !== null"
      @passed="focusHeading"
    >
      <WaitingNote v-if="explain.isReportPending" class="panel" @cancel="cancel">
        正在寫報告，最久約兩分鐘。可以先去看命盤，寫好會留在這裡。
      </WaitingNote>

      <article v-else-if="written" class="panel report__body">
        <section
          v-for="item in written.sections"
          :key="item.key"
          class="report__section"
          :class="{ 'report__section--lead': item.key === 'summary' }"
          data-testid="report-section"
        >
          <h3>{{ item.title }}</h3>
          <p v-for="(paragraph, index) in item.paragraphs" :key="index">{{ paragraph }}</p>
          <p v-if="item.paragraphs.length === 0" class="report__empty">
            {{ emptySectionText(item.status) }}
          </p>
          <p
            v-else-if="REPORT_REMINDERS[item.key]"
            class="report__reminder"
            data-testid="report-reminder"
          >
            {{ REPORT_REMINDERS[item.key] }}
          </p>
          <details v-if="item.basis.length > 0">
            <summary>命盤依據</summary>
            <BasisList :facts="item.basis" />
          </details>
        </section>
        <footer class="report__foot">
          <p v-if="written.reference_date">以 {{ written.reference_date }} 計。</p>
          <p v-if="written.year_note">{{ yearNoteText(written.year_note) }}</p>
          <p v-if="written.hasAiText">{{ AI_NOTE }}</p>
        </footer>
      </article>

      <div
        v-else-if="message"
        class="panel report__start"
        :role="explain.reportFailure ? 'alert' : undefined"
        data-testid="report-message"
      >
        <h3>{{ message.title }}</h3>
        <p>{{ message.text }}</p>
        <button v-if="message.action === 'write'" type="button" class="action" @click="write">
          再試一次
        </button>
        <button v-if="message.action === 'ask'" type="button" class="action" @click="$emit('ask')">
          改用提問
        </button>
      </div>

      <div v-else class="panel report__start">
        <p>讓 AI 用白話，把這張命盤從頭說一遍。</p>
        <button type="button" class="action" @click="write">產生白話報告</button>
      </div>
    </ExplainGate>
  </section>
</template>

<style scoped>
.report {
  width: 100%;
  max-width: 760px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.report__start {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 14px;
  text-align: center;
}

.report__body {
  display: flex;
  flex-direction: column;
  gap: 26px;
  line-height: 1.85;
  overflow-wrap: anywhere;
}

.report__section {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.report__section h3 {
  font-size: 18px;
}

.report__section--lead {
  padding-bottom: 20px;
  border-bottom: 1px solid var(--line);
}

.report__section--lead h3 {
  font-size: 15px;
  color: var(--accent);
}

.report__section--lead > p:not(.report__empty) {
  font: 600 20px / 1.75 var(--serif);
  color: var(--heading);
}

.report__empty,
.report__reminder {
  color: var(--muted);
}

.report__reminder {
  font-size: 14.5px;
}

.report details {
  font-size: 14.5px;
}

.report__foot {
  font-size: 13px;
  line-height: 1.6;
  color: var(--muted);
}
</style>
