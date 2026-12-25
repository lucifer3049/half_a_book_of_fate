<script setup lang="ts">
/**
 * 一則回答（003 tasks T027；FR-003～FR-005、FR-015、FR-028、FR-030）。
 * AI 文字只以純文字放進畫面，不解析標記，也不產生連結。
 */
import { computed } from 'vue';
import type { ExplainAnswer } from '../../api/explain';
import { AI_NOTE, factText, fixedText, yearNoteText } from '../../labels/explain';
import { basisOf, paragraphsOf } from './answerText';

const props = defineProps<{ answer: ExplainAnswer }>();

const fixed = computed(() => fixedText(props.answer.kind));
const paragraphs = computed(() => paragraphsOf(props.answer));
const basis = computed(() => basisOf(props.answer).map((fact) => factText(fact).line));
</script>

<template>
  <div class="answer" :class="{ 'answer--fixed': fixed }" data-testid="answer">
    <template v-if="fixed">
      <h3>{{ fixed.title }}</h3>
      <p>{{ fixed.text }}</p>
    </template>
    <p v-for="(paragraph, index) in paragraphs" :key="index">{{ paragraph }}</p>
    <div v-if="basis.length > 0" class="answer__basis" data-testid="basis">
      <h3>命盤依據</h3>
      <ul>
        <li v-for="(line, index) in basis" :key="index">{{ line }}</li>
      </ul>
      <p v-if="answer.reference_date">以 {{ answer.reference_date }} 計。</p>
      <p v-if="answer.year_note">{{ yearNoteText(answer.year_note) }}</p>
    </div>
    <p v-if="paragraphs.length > 0" class="answer__note">{{ AI_NOTE }}</p>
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

.answer h3 {
  font-size: 17px;
}

.answer__basis {
  padding: 2px 0 2px 14px;
  border-left: 3px solid var(--jade);
  font-size: 14.5px;
}

.answer__basis h3 {
  font-size: 15px;
}

.answer__basis ul {
  margin: 4px 0 0;
  padding-left: 20px;
}

.answer__note {
  font-size: 13px;
  line-height: 1.6;
  color: var(--muted);
}
</style>
