<script setup lang="ts">
/**
 * 五行分佈（tasks T129、T149；FR-015、FR-037、FR-055、FR-058、FR-067）。
 * 明標「量化輔助」，直接顯示後端提供的分數、百分比與總分，不做任何前端計算。
 */
import type { components } from '../../api/schema.gen';
import { LABEL_CODE_LABELS, elementName } from '../../labels';
import BasisNote from './BasisNote.vue';
import { useChartScope } from './chartScope';

export interface FiveElementDistributionProps {
  distribution: components['schemas']['FiveElementDistribution'];
  partialBasis?: readonly components['schemas']['PartialBasis'][];
}

withDefaults(defineProps<FiveElementDistributionProps>(), { partialBasis: () => [] });
const scope = useChartScope();
</script>

<template>
  <section class="panel" :aria-labelledby="scope.labelledBy('five-elements-title')">
    <div class="panel-head">
      <h2 :id="scope.id('five-elements-title')">五行分佈</h2>
      <span class="aid-badge">{{ LABEL_CODE_LABELS[distribution.label_code] }}</span>
    </div>
    <BasisNote :partial-basis="partialBasis" />

    <ul class="bars">
      <li v-for="item in distribution.elements" :key="item.element">
        <span :class="['tag', 'e' + item.element]">{{ elementName(item.element) }}</span>
        <span class="track" aria-hidden="true">
          <span :class="['fill', 'e' + item.element]" :style="{ width: `${item.percent}%` }" />
        </span>
        <b>{{ item.score }}（{{ item.percent.toFixed(1) }}%）</b>
      </li>
    </ul>

    <p class="foot wrap-by-clause">
      總分 {{ distribution.total }}・月支藏干乘 {{ distribution.month_multiplier }}（{{
        LABEL_CODE_LABELS[distribution.label_code]
      }}，僅呈現結構比例）
    </p>
  </section>
</template>

<style scoped>
.aid-badge {
  display: inline-block;
  padding: 2px 10px;
  border-radius: var(--radius-pill);
  background: var(--pill);
  border: 1px solid var(--line);
  font-size: 13px;
  color: var(--ink);
}
</style>
