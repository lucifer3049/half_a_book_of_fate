<script setup lang="ts">
/**
 * 「僅依已知的柱判定」的註記（tasks T149；FR-037；2026-12-22 裁決）：有值但可能因缺柱而不完整
 * 的區塊各放一則；四柱齊全時不渲染。
 */
import { computed } from 'vue';
import type { components } from '../../api/schema.gen';
import { missingPillars } from '../../labels';

export interface BasisNoteProps {
  partialBasis: readonly components['schemas']['PartialBasis'][];
}

const props = defineProps<BasisNoteProps>();

const missing = computed(() => missingPillars(props.partialBasis));
</script>

<template>
  <p v-if="missing" class="basis-note" data-testid="basis-note">
    僅依已知的柱判定，未含{{ missing }}。
  </p>
</template>

<style scoped>
.basis-note {
  margin-bottom: 12px;
  font-size: 13.5px;
  color: var(--muted);
}
</style>
