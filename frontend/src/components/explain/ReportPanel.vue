<script setup lang="ts">
/**
 * 「白話報告」分頁（003 tasks T030、T050、T060；US4、US6；FR-021、FR-023、FR-027、FR-028、FR-030、
 * FR-033～FR-035、FR-038～FR-040）。
 *
 * 只有按下按鈕才產生。第一段「一句話重點」當作開頭，命盤依據收在每一段下面；系統補上的說明不收合。
 * 有一半沒有寫成時可以重新產生整份，新的寫好以前舊的留在畫面上。
 * 按鈕隨畫面消失時，焦點移到這一頁的標題。
 */
import { computed, nextTick, useTemplateRef, watch } from 'vue';
import {
  DISCLAIMER,
  OTHER_YEARS_NOTE,
  REPORT_NOT_SUPPORTED,
  REPORT_TITLES,
  emptySectionText,
  missingHalfMessage,
  reportFailureMessage,
  reportKindMessage,
  withKeptReport,
} from '../../labels/explain';
import { useChartStore } from '../../stores/chart';
import { useExplainStore } from '../../stores/explain';
import BasisList from './BasisList.vue';
import ExplainGate from './ExplainGate.vue';
import FindingList from './FindingList.vue';
import FixedNotes from './FixedNotes.vue';
import HealthNote from './HealthNote.vue';
import WaitingNote from './WaitingNote.vue';
import { healthOf, needsDisclaimer, paragraphsOf } from './answerText';

defineEmits<{ ask: [] }>();

const chart = useChartStore();
const explain = useExplainStore();
const heading = useTemplateRef<HTMLElement>('heading');

const hasCandidates = computed(() => chart.response?.result_kind === 'candidates');
const written = computed(() => {
  const report = explain.writtenReport;
  if (!report) return null;
  const sections = report.sections
    .filter((section) => Object.hasOwn(REPORT_TITLES, section.key))
    .map((section) => ({
      ...section,
      title: REPORT_TITLES[section.key],
      paragraphs: paragraphsOf([section]),
    }));
  return { ...report, sections, hasDisclaimer: needsDisclaimer(sections) };
});
const message = computed(() => {
  if (hasCandidates.value) return REPORT_NOT_SUPPORTED;
  const { report, reportFailure: failure } = explain;
  const failed = failure
    ? reportFailureMessage(failure, failure.at)
    : report && reportKindMessage(report.kind);
  if (!written.value) return failed;
  return failed ? withKeptReport(failed) : missingHalfMessage(written.value.sections);
});
/** 整份都沒有寫成時，健康說明仍要顯示（FR-040）。 */
const unwritten = computed(() => {
  const { report } = explain;
  return report && !written.value && healthOf(report.sections).length > 0 ? report : null;
});
/** 等待與看報告不需要同意；要再寫一次時才需要。 */
const isOpen = computed(
  () =>
    hasCandidates.value ||
    explain.isReportPending ||
    (written.value !== null && message.value?.action !== 'write'),
);

async function focusHeading(): Promise<void> {
  await nextTick();
  heading.value?.focus();
}

function write(): void {
  void explain.writeReport();
  void focusHeading();
}

function cancel(): void {
  explain.cancelReport();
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
    <ExplainGate :open="isOpen" @passed="focusHeading">
      <WaitingNote v-if="explain.isReportPending" class="panel" @cancel="cancel">
        正在寫報告，最久約兩分鐘。可以先去看命盤，寫好會留在這裡。
      </WaitingNote>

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

      <div v-else-if="!written" class="panel report__start">
        <p>讓 AI 用白話，把這張命盤從頭說一遍。</p>
        <button type="button" class="action" @click="write">產生白話報告</button>
      </div>

      <div v-if="unwritten" class="panel report__body">
        <HealthNote :facts="healthOf(unwritten.sections)" heading="h3" />
        <FixedNotes
          :sections="unwritten.sections"
          :reference-date="unwritten.reference_date"
          :year-note="unwritten.year_note"
        />
        <p class="report__disclaimer">{{ DISCLAIMER }}</p>
      </div>

      <template v-if="written" #written>
        <article class="panel report__body">
          <p v-if="written.hasDisclaimer" class="report__disclaimer">{{ DISCLAIMER }}</p>
          <section
            v-for="item in written.sections"
            :key="item.key"
            class="report__section"
            :class="{ 'report__section--lead': item.key === 'summary' }"
            data-testid="report-section"
          >
            <h3>{{ item.title }}</h3>
            <HealthNote :facts="item.health" heading="h4" />
            <p v-for="(paragraph, index) in item.paragraphs" :key="index" class="report__text">
              {{ paragraph }}
            </p>
            <p v-if="item.paragraphs.length === 0" class="report__empty">
              {{ emptySectionText(item) }}
            </p>
            <FindingList :facts="item.added_signals" heading="h4" />
            <p v-if="item.key === 'current_luck'">{{ OTHER_YEARS_NOTE }}</p>
            <details v-if="item.basis.length > 0">
              <summary>命盤依據</summary>
              <BasisList :facts="item.basis" />
            </details>
          </section>
          <FixedNotes
            :sections="written.sections"
            :reference-date="written.reference_date"
            :year-note="written.year_note"
            is-basis-folded
          />
          <p v-if="written.hasDisclaimer" class="report__disclaimer">{{ DISCLAIMER }}</p>
        </article>
      </template>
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

.report__section--lead > .report__text {
  font: 600 20px / 1.75 var(--serif);
  color: var(--heading);
}

.report__empty {
  color: var(--muted);
}

.report details {
  font-size: 14.5px;
}

.report__disclaimer {
  font-size: 13.5px;
  line-height: 1.7;
  color: var(--muted);
}
</style>
