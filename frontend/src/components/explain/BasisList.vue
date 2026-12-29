<script setup lang="ts">
/** 命盤依據的清單，回答與報告共用（003 tasks T030；FR-003）。 */
import type { ExplainFact } from '../../api/explain';
import { factText } from '../../labels/explain';

defineProps<{ facts: readonly ExplainFact[] }>();
</script>

<template>
  <ul class="basis-list">
    <li v-for="(fact, index) in facts" :key="index">{{ factText(fact).line }}</li>
  </ul>
</template>

<style scoped>
.basis-list {
  margin: 4px 0 0;
  padding-left: 20px;
}
</style>
