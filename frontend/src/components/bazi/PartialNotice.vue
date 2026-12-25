<script setup lang="ts">
/**
 * 部分判定說明（tasks T149；FR-060；US5 #7）：每張命盤的第一個區塊，說明缺了哪一柱、原因與
 * 連帶影響。只看 `partial_basis`：等級 B 四柱齊全時 `is_partial` 為真，但沒有缺柱，不顯示。
 */
import { computed } from 'vue';
import type { components } from '../../api/schema.gen';
import {
  PARTIAL_BASIS_DESCRIPTIONS,
  PARTIAL_BASIS_LABELS,
  PARTIAL_BASIS_PILLARS,
  PILLAR_POSITION_LABELS,
  findUndetermined,
} from '../../labels';
import { useChartScope } from './chartScope';
import Undetermined from './Undetermined.vue';

type PartialBasis = components['schemas']['PartialBasis'];
type UndeterminedField = components['schemas']['UndeterminedField'];

export interface PartialNoticeProps {
  partialBasis: readonly PartialBasis[];
  undeterminedFields: readonly UndeterminedField[];
}

const CLOCK_HINT = '知道幾點幾分的話，填在「想和其他網站對照？」裡，就能確定。';

const props = defineProps<PartialNoticeProps>();
const scope = useChartScope();

/** 只知時辰，因夏令時間而沒有時柱；填幾點幾分就能確定。 */
const isClockNeeded = computed(
  () =>
    findUndetermined(props.undeterminedFields, '/pillars/hour')?.upstream_code ===
    'HOUR_AMBIGUOUS_UNDER_DST',
);
</script>

<template>
  <div
    v-if="partialBasis.length > 0"
    class="notice-box partial-notice wrap-by-clause"
    role="note"
    :aria-label="scope.label('部分判定說明')"
    data-testid="partial-notice"
  >
    <ul class="partial-notice__items">
      <li v-for="code in partialBasis" :key="code">
        <strong>{{ PARTIAL_BASIS_LABELS[code] }}</strong>
        <p>
          <Undetermined
            class="partial-notice__cause"
            :fields="undeterminedFields"
            :path="`/pillars/${PARTIAL_BASIS_PILLARS[code]}`"
            :subject="PILLAR_POSITION_LABELS[PARTIAL_BASIS_PILLARS[code]]"
          />。{{ PARTIAL_BASIS_DESCRIPTIONS[code] }}
          <span v-if="code === 'WITHOUT_HOUR_PILLAR' && isClockNeeded">{{ CLOCK_HINT }}</span>
        </p>
      </li>
    </ul>
    <p>
      <span class="partial-notice__sentence">其他內容只依已知的柱計算。</span>
      <span class="partial-notice__sentence">標示「無法判定」的欄位都附上原因。</span>
    </p>
  </div>
</template>

<style scoped>
.partial-notice__items {
  list-style: none;
  margin: 0 0 8px;
  padding: 0;
  display: grid;
  gap: 8px;
}

.partial-notice__items strong {
  font: 600 16px var(--serif);
  letter-spacing: 0.06em;
}

.partial-notice__cause {
  color: inherit;
}

/* 放不下時整句換行，不斷在引號前後。 */
.partial-notice__sentence {
  display: inline-block;
}
</style>
