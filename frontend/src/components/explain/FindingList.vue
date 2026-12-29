<script setup lang="ts">
/**
 * 系統補上的依據與結論，回答與報告共用（003 tasks T060；FR-035、FR-038、FR-039；US6 #7）。
 * 好壞的樣式相同，方向以文字標明；要補上哪些與次序由後端決定。
 */
import { computed } from 'vue';
import type { ExplainFact } from '../../api/explain';
import { findingTitle, findingsOf, placesText } from '../../labels/findings';

const props = defineProps<{ facts: readonly ExplainFact[]; heading: 'h3' | 'h4' }>();

const findings = computed(() => findingsOf(props.facts));
</script>

<template>
  <section v-if="facts.length > 0" class="findings">
    <component :is="heading">命盤怎麼說</component>
    <ul>
      <li v-for="(item, index) in findings" :key="index" data-testid="finding">
        <p class="findings__title">
          <strong>{{ findingTitle(item) }}</strong>
          <span v-if="item.direction" class="findings__direction">{{ item.direction }}</span>
        </p>
        <p>
          {{ item.statement
          }}<span v-if="item.advice" class="findings__advice">{{ item.advice }}</span>
        </p>
        <p v-if="item.relief">{{ item.relief }}</p>
        <p v-if="placesText(item)" class="findings__note">{{ placesText(item) }}</p>
        <p v-for="note in item.notes" :key="note" class="findings__note">{{ note }}</p>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.findings {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.findings h3,
.findings h4 {
  font-size: 16px;
}

.findings ul {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.findings li {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 12px 16px;
  border: 1px solid var(--line);
  border-radius: 12px;
  background: var(--surface);
}

.findings__title {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 4px 10px;
}

.findings__title strong {
  font-family: var(--serif);
  color: var(--heading);
}

/* 每種方向同一個樣式：好壞一樣重要，也不靠顏色分辨。 */
.findings__direction {
  padding: 0 8px;
  border: 1px solid var(--line);
  border-radius: 4px;
  background: var(--tag-bg);
  font-size: 13px;
}

.findings__advice {
  display: block;
}

.findings__note {
  font-size: 13.5px;
  line-height: 1.6;
  color: var(--muted);
}
</style>
