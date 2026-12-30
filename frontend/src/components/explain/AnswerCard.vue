<script setup lang="ts">
/**
 * 一則回答（003 tasks T027、T060；FR-003～FR-005、FR-015、FR-028、FR-030、FR-033～FR-035、FR-038～FR-040）。
 * AI 文字只以純文字放進畫面，不解析標記，也不產生連結。
 */
import { computed } from 'vue';
import type { ExplainAnswer } from '../../api/explain';
import { DISCLAIMER, URGENT_REMINDER, startsWithUrgent } from '../../labels/explain';
import { UNWELL_SEE_A_DOCTOR } from '../../labels/findings';
import BasisList from './BasisList.vue';
import FindingList from './FindingList.vue';
import FixedNotes from './FixedNotes.vue';
import HealthNote from './HealthNote.vue';
import {
  addedOf,
  fixedOf,
  healthOf,
  listedBasisOf,
  needsDisclaimer,
  paragraphsOf,
} from './answerText';

const props = defineProps<{ answer: ExplainAnswer }>();

const fixed = computed(() => fixedOf(props.answer));
const paragraphs = computed(() => paragraphsOf(props.answer.sections));
const basis = computed(() => listedBasisOf(props.answer));
const notes = computed(() => ({
  sections: props.answer.sections,
  referenceDate: props.answer.reference_date,
  yearNote: props.answer.year_note,
}));
</script>

<template>
  <div class="answer" :class="{ 'answer--fixed': fixed }" data-testid="answer">
    <p v-if="startsWithUrgent(answer)" class="answer__urgent" data-testid="urgent">
      {{ URGENT_REMINDER }}
    </p>
    <template v-if="fixed">
      <h3>{{ fixed.title }}</h3>
      <p>{{ fixed.text }}</p>
    </template>
    <p
      v-if="answer.see_doctor && !answer.is_urgent"
      class="answer__doctor"
      data-testid="see-doctor"
    >
      {{ UNWELL_SEE_A_DOCTOR }}
    </p>
    <HealthNote :facts="healthOf(answer.sections)" heading="h3" />
    <p v-for="(paragraph, index) in paragraphs" :key="index">{{ paragraph }}</p>
    <!-- 有 AI 文字時緊接在後（FR-033）；只有系統的說明時放在最後。 -->
    <p v-if="paragraphs.length > 0" class="answer__disclaimer">{{ DISCLAIMER }}</p>
    <FindingList :facts="addedOf(answer.sections)" heading="h3" />
    <div v-if="basis.length > 0" class="answer__basis" data-testid="basis">
      <h3>命盤依據</h3>
      <BasisList :facts="basis" />
      <FixedNotes v-bind="notes" />
    </div>
    <FixedNotes v-else v-bind="notes" />
    <p
      v-if="paragraphs.length === 0 && needsDisclaimer(answer.sections)"
      class="answer__disclaimer"
    >
      {{ DISCLAIMER }}
    </p>
  </div>
</template>

<style scoped>
.answer {
  align-self: flex-start;
  max-width: 94%;
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 16px 20px;
  border: 1px solid var(--line);
  border-radius: 4px 16px 16px;
  background: var(--panel);
  line-height: 1.85;
  overflow-wrap: anywhere;
}

.answer--fixed {
  border-color: var(--notice-border);
  background: var(--tag-bg);
}

.answer > h3 {
  font-size: 17px;
}

.answer__urgent {
  padding: 12px 14px;
  border: 2px solid var(--notice-border);
  border-radius: 8px;
  background: var(--notice-bg);
  color: var(--notice-text);
  font-weight: 700;
}

.answer__doctor {
  font-weight: 600;
}

.answer__basis {
  padding: 2px 0 2px 14px;
  border-left: 3px solid var(--jade);
  font-size: 14.5px;
}

.answer__basis h3 {
  font-size: 15px;
}

.answer__disclaimer {
  font-size: 13px;
  line-height: 1.6;
  color: var(--muted);
}
</style>
