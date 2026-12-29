<script setup lang="ts">
/** 日期與固定說明，回答與報告共用（003 tasks T060；FR-028、FR-030、FR-034、FR-035）。 */
import { computed } from 'vue';
import type { ExplainAnswer } from '../../api/explain';
import { yearNoteText } from '../../labels/explain';
import { collectedNotes, fixedNotes } from '../../labels/findings';
import { addedOf, basisOf, factsOf, termsOf, type Sections } from './answerText';

const props = defineProps<{
  sections: Sections;
  referenceDate: ExplainAnswer['reference_date'];
  yearNote: ExplainAnswer['year_note'];
  /** 命盤依據收合時，讀者看不到標在每一項上的說明，所以在這裡也說一次。 */
  isBasisFolded?: boolean;
}>();

const notes = computed(() => {
  const { sections, isBasisFolded } = props;
  const collected = isBasisFolded
    ? collectedNotes([...basisOf(sections), ...addedOf(sections)])
    : [];
  return [...collected, ...fixedNotes(factsOf(sections), termsOf(sections))];
});
</script>

<template>
  <div v-if="referenceDate || yearNote || notes.length > 0" class="fixed-notes">
    <p v-if="referenceDate">以 {{ referenceDate }} 計。</p>
    <p v-if="yearNote">{{ yearNoteText(yearNote) }}</p>
    <p v-for="note in notes" :key="note">{{ note }}</p>
  </div>
</template>

<style scoped>
.fixed-notes {
  font-size: 13px;
  line-height: 1.6;
  color: var(--muted);
}
</style>
