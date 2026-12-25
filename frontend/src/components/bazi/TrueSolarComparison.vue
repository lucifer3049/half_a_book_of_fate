<script setup lang="ts">
/**
 * 真太陽時對照（tasks T219；FR-061、FR-063、FR-073；US9 #3；contracts/ui-simplified-page.md §4）。
 * 手錶時間與出生地太陽時間會排出不同的柱時，兩種都寫出來，由使用者選。兩側時辰、會不同的柱與
 * 受影響欄位都由後端提供；按鈕只改這一項設定，其他設定由 store 保留。
 */
import { computed } from 'vue';
import type { components } from '../../api/schema.gen';
import { PILLAR_POSITION_LABELS, SHICHEN_LABELS, pointerLabel } from '../../labels';
import { useChartStore } from '../../stores/chart';
import { TRUE_SOLAR_SWITCH_ID, changedPillars } from './trueSolarTime';

type S = components['schemas'];

export interface TrueSolarComparisonProps {
  comparison: S['TrueSolarTimeComparison'];
  /** 旗標的 `bazi_affected_fields`。 */
  affectedFields: readonly string[];
  isDst: boolean;
  setting: S['CalendarRuleSettings']['true_solar_time'];
}

const props = defineProps<TrueSolarComparisonProps>();
const chart = useChartStore();

const uncorrectedName = computed(() => (props.isDst ? '扣掉夏令時間後的時間' : '手錶時間'));
const isCorrected = computed(() => props.setting === 'on');
const pillars = computed(() => changedPillars(props.affectedFields));
const pillarNames = computed(() =>
  pillars.value.map((position) => PILLAR_POSITION_LABELS[position]).join('、'),
);

const leadText = computed(() => {
  const { uncorrected, corrected } = props.comparison;
  return [
    `${uncorrectedName.value}是${SHICHEN_LABELS[uncorrected.code]}，`,
    `換成出生地的太陽時間是${SHICHEN_LABELS[corrected.code]}。`,
    `換算後${pillarNames.value}會不同。`,
    pillars.value.includes('day') ? '日柱改變，日主也跟著改變。' : '',
  ].join('');
});

function switchTime(): void {
  void chart.applySettings({ true_solar_time: !isCorrected.value });
}
</script>

<template>
  <div
    class="notice-box solar-comparison wrap-by-clause"
    role="note"
    :aria-label="`${uncorrectedName}與太陽時間`"
    data-testid="true-solar-comparison"
  >
    <p class="solar-comparison__lead">{{ leadText }}</p>
    <p>
      目前用的是{{
        isCorrected ? '太陽時間' : uncorrectedName
      }}。多數網站不做這項換算；兩種做法都有人用。
    </p>
    <button :id="TRUE_SOLAR_SWITCH_ID" type="button" class="text-button" @click="switchTime">
      {{ isCorrected ? `改回${uncorrectedName}` : '改用太陽時間' }}
    </button>
    <details>
      <summary>哪些內容會不同</summary>
      <ul class="field-tags">
        <li v-for="pointer in affectedFields" :key="pointer" data-testid="affected-field">
          {{ pointerLabel(pointer) }}
        </li>
      </ul>
    </details>
  </div>
</template>

<style scoped>
.solar-comparison {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 8px;
}

.solar-comparison__lead {
  font: 600 17px / 1.7 var(--serif);
  color: var(--heading);
}

.solar-comparison .text-button {
  min-height: 44px;
  padding-inline: 20px;
  font-size: 15px;
}
</style>
