<script setup lang="ts">
/** 日期與固定說明，回答與報告共用（003 tasks T060；FR-028、FR-030、FR-034、FR-035）。 */
import { computed } from 'vue';
import type { ExplainAnswer } from '../../api/explain';
import { yearNoteText } from '../../labels/explain';
import { fixedNotes } from '../../labels/findings';
import { factsOf, termsOf, type Sections } from './answerText';

const props = defineProps<{
  sections: Sections;
  referenceDate: ExplainAnswer['reference_date'];
  yearNote: ExplainAnswer['year_note'];
}>();

const notes = computed(() => fixedNotes(factsOf(props.sections), termsOf(props.sections)));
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
