<script setup lang="ts">
/**
 * 健康說明，回答與報告共用（003 tasks T060；FR-033、FR-040；US6 #6）。
 * 部位、程度與就醫提醒都是固定文字，AI 沒有寫成時照常顯示。
 */
import { computed } from 'vue';
import type { ExplainFact } from '../../api/explain';
import { HEALTH_THRESHOLD_NOTE, SEE_A_DOCTOR, findingsOf, placesText } from '../../labels/findings';

const props = defineProps<{ facts: readonly ExplainFact[]; heading: 'h3' | 'h4' }>();

const findings = computed(() => findingsOf(props.facts));
const hasLevel = computed(() => findings.value.some((item) => item.hasConclusion));
</script>

<template>
  <section v-if="facts.length > 0" class="health" data-testid="health">
    <component :is="heading">健康方面</component>
    <template v-for="(item, index) in findings" :key="index">
      <p>
        <strong v-if="item.chart">{{ item.chart }}：</strong>{{ item.statement
        }}<span v-if="item.level">{{ item.level }}</span>
      </p>
      <p v-if="placesText(item)" class="health__note">{{ placesText(item) }}</p>
      <p v-for="note in item.notes" :key="note" class="health__note">{{ note }}</p>
    </template>
    <p v-if="hasLevel" class="health__note">{{ HEALTH_THRESHOLD_NOTE }}</p>
    <p class="health__doctor">{{ SEE_A_DOCTOR }}</p>
  </section>
</template>

<style scoped>
.health {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 14px 16px;
  border: 1px solid var(--line);
  border-radius: 12px;
  background: var(--surface);
}

.health h3,
.health h4 {
  font-size: 16px;
}

.health__note {
  font-size: 13.5px;
  line-height: 1.6;
  color: var(--muted);
}

.health__doctor {
  font-weight: 600;
}
</style>
