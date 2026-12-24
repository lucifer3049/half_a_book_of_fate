<script setup lang="ts">
/**
 * 從格與化氣判定（tasks T219；FR-027、FR-058、FR-060、FR-074）：放在進階資料，格局名稱與候選
 * 直接顯示。清單由後端提供，原樣交給兩個判定元件；日主無法判定時整個區塊只寫原因。
 */
import type { components } from '../../api/schema.gen';
import BasisNote from './BasisNote.vue';
import { useChartScope } from './chartScope';
import CongEvaluation from './CongEvaluation.vue';
import HuaqiEvaluation from './HuaqiEvaluation.vue';
import Undetermined from './Undetermined.vue';

export interface GejuEvaluationsProps {
  geju: components['schemas']['GejuResult'] | null;
  partialBasis?: readonly components['schemas']['PartialBasis'][];
  undeterminedFields?: readonly components['schemas']['UndeterminedField'][];
}

withDefaults(defineProps<GejuEvaluationsProps>(), {
  partialBasis: () => [],
  undeterminedFields: () => [],
});
const scope = useChartScope();
</script>

<template>
  <section class="panel" :aria-labelledby="scope.labelledBy('geju-evaluations-title')">
    <div class="panel-head">
      <h2 :id="scope.id('geju-evaluations-title')">從格與化氣判定</h2>
    </div>

    <template v-if="geju">
      <h3 class="geju-evaluations__sub">從格判定</h3>
      <BasisNote :partial-basis="partialBasis" />
      <CongEvaluation
        :evaluations="geju.cong_evaluations"
        :partial-basis="partialBasis"
        :undetermined-fields="undeterminedFields"
      />

      <h3 class="geju-evaluations__sub">化氣判定</h3>
      <HuaqiEvaluation
        :evaluations="geju.huaqi_evaluations"
        :partial-basis="partialBasis"
        :undetermined-fields="undeterminedFields"
      />
    </template>
    <Undetermined v-else :fields="undeterminedFields" path="/geju" subject="從格與化氣判定" block />
  </section>
</template>

<style scoped>
.geju-evaluations__sub {
  margin: 18px 0 8px;
  font-size: 16px;
  letter-spacing: 0.08em;
}
</style>
