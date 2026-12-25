<script setup lang="ts">
/**
 * 五行分佈（tasks T129、T149、T276；FR-015、FR-037、FR-055、FR-058、FR-067、
 * FR-080；contracts/ui-content.md §5）。
 * 明標「量化輔助」，直接顯示後端提供的分數、百分比與總分，不做任何前端計算。
 * 五行在出生月份的狀態只以文字列出，不用長條、分數或顏色表示。
 */
import { computed } from 'vue';
import type { components } from '../../api/schema.gen';
import { LABEL_CODE_LABELS, SEASONAL_STATE_LABELS, branchName, elementName } from '../../labels';
import BasisNote from './BasisNote.vue';
import { useChartScope } from './chartScope';
import Undetermined from './Undetermined.vue';

type S = components['schemas'];

export interface FiveElementDistributionProps {
  distribution: components['schemas']['FiveElementDistribution'];
  partialBasis?: readonly components['schemas']['PartialBasis'][];
  /** 五行在出生月份的狀態；月柱無法判定時為 null，不給就不列。 */
  seasonalStates?: S['BaziChart']['seasonal_states'] | undefined;
  /** 月柱的地支。 */
  monthBranch?: number | undefined;
  undeterminedFields?: readonly S['UndeterminedField'][];
}

const props = withDefaults(defineProps<FiveElementDistributionProps>(), {
  partialBasis: () => [],
  seasonalStates: undefined,
  monthBranch: undefined,
  undeterminedFields: () => [],
});
const scope = useChartScope();

const STATE_ORDER: readonly S['SeasonalState'][] = ['wang', 'xiang', 'xiu', 'qiu', 'si'];

/** 例如「土旺、金相、火休、木囚、水死」；後端的清單依木、火、土、金、水。 */
const seasonalText = computed(() => {
  const states = props.seasonalStates?.states ?? [];
  return STATE_ORDER.map(
    (state) => elementName(states.indexOf(state)) + SEASONAL_STATE_LABELS[state],
  ).join('、');
});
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
      總分 {{ distribution.total }}（{{
        LABEL_CODE_LABELS[distribution.label_code]
      }}，僅呈現結構比例）。<br />
      天干每個計 10 分，包含日干。藏干的權重先乘 10，月支藏干的分數再乘
      {{ distribution.month_multiplier }}。
    </p>

    <template v-if="seasonalStates && monthBranch !== undefined">
      <p class="seasonal wrap-by-clause" data-testid="seasonal-states">
        {{ branchName(monthBranch) }}月：{{ seasonalText }}
      </p>
      <p class="foot wrap-by-clause">
        古書用這五個字排出五行在出生月份的次序，只看月份，不看整張命盤。辰、未、戌、丑月整月算土旺，是現代常見做法。
      </p>
    </template>
    <p v-else-if="seasonalStates === null" class="seasonal">
      <Undetermined
        :fields="undeterminedFields"
        path="/seasonal_states"
        subject="五行在出生月份的狀態"
      />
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

.seasonal {
  margin-top: 18px;
  font: 600 18px / 1.6 var(--serif);
  color: var(--heading);
}
</style>
