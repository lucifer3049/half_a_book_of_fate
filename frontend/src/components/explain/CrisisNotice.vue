<script setup lang="ts">
/**
 * 定案危機文案（003 tasks T027；FR-012）：全文照列，使用者主動確認後才能繼續。
 * 原來的輸入框已經不在，焦點移到標題。
 */
import { onMounted, useTemplateRef } from 'vue';
import { CRISIS_PARAGRAPHS, CRISIS_TITLE } from '../../labels/explain';

defineEmits<{ resume: [] }>();

const heading = useTemplateRef<HTMLElement>('heading');
onMounted(() => heading.value?.focus());
</script>

<template>
  <section class="crisis" aria-labelledby="crisis-title" data-testid="crisis">
    <h3 id="crisis-title" ref="heading" tabindex="-1">{{ CRISIS_TITLE }}</h3>
    <div data-testid="crisis-text">
      <p v-for="paragraph in CRISIS_PARAGRAPHS" :key="paragraph">{{ paragraph }}</p>
    </div>
    <button type="button" class="text-button crisis__resume" @click="$emit('resume')">
      我看過了，想繼續問命盤
    </button>
  </section>
</template>

<style scoped>
.crisis {
  padding: 22px 24px;
  border: 2px solid var(--jade);
  border-radius: var(--radius-lg);
  background: var(--highlight-bg);
  font-size: 17px;
  line-height: 1.9;
}

.crisis h3 {
  font-size: 20px;
}

.crisis h3:focus {
  outline: none;
}

.crisis p {
  margin-top: 12px;
}

.crisis__resume {
  min-height: 44px;
  margin-top: 18px;
  padding: 6px 18px;
  font-size: 15px;
}
</style>
