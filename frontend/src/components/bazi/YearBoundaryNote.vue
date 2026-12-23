<script setup lang="ts">
/**
 * 年界說明（tasks T163；FR-061；US7 #9；`li-fa-he-xin.md` §8.3、§10）。
 * 每張命盤都寫明本盤採用的年界，以及月柱以十二節換月。後端給的兩種年柱不同時並列，標出本盤
 * 採用者，並說明紫微斗數預設的年界。只對照與比較後端的值，不推算年柱。
 */
import { computed } from 'vue';
import type { components } from '../../api/schema.gen';
import { YEAR_BOUNDARY_LABELS, ganzhiName } from '../../labels';
import { useChartScope } from './chartScope';

type S = components['schemas'];
type YearBoundary = S['CalendarRuleSettings']['year_boundary'];

export interface YearBoundaryNoteProps {
  /** 本盤採用的年界（後端 `settings_applied.year_boundary`）。 */
  yearBoundary: YearBoundary;
  /** 兩種年界的年干支；候選命盤用該候選自己的。 */
  pillars: S['YearPillarByBoundary'];
}

const props = defineProps<YearBoundaryNoteProps>();
const scope = useChartScope();

/** 紫微斗數預設的年界（`li-fa-he-xin.md` §10）。 */
const ZIWEI_DEFAULT: YearBoundary = 'lunar_new_year';

/** 兩種年柱都可判定且不同：與後端年界差異旗標的條件相同；候選命盤沒有這個旗標可看（001 FR-024）。 */
const differing = computed(() => {
  const { lichun, lunar_new_year: lunarNewYear } = props.pillars;
  if (!lichun || !lunarNewYear || lichun.index === lunarNewYear.index) return [];
  return [
    { boundary: 'lichun', year: ganzhiName(lichun) },
    { boundary: 'lunar_new_year', year: ganzhiName(lunarNewYear) },
  ] as const;
});
</script>

<template>
  <section class="panel" :aria-labelledby="scope.labelledBy('year-boundary-title')">
    <div class="panel-head">
      <h2 :id="scope.id('year-boundary-title')">年界說明</h2>
    </div>

    <p class="wrap-by-clause">本盤以{{ YEAR_BOUNDARY_LABELS[yearBoundary] }}，月柱以十二節換月。</p>

    <template v-if="differing.length > 0">
      <dl class="facts year-boundary__pillars">
        <div v-for="{ boundary, year } in differing" :key="boundary" :data-boundary="boundary">
          <dt>{{ YEAR_BOUNDARY_LABELS[boundary] }}</dt>
          <dd>
            {{ year }}年
            <span v-if="boundary === yearBoundary" class="year-boundary__adopted">本盤採用</span>
          </dd>
        </div>
      </dl>
      <p class="wrap-by-clause">
        這個出生時刻，兩種年界得到的年柱不同。紫微斗數預設以{{
          YEAR_BOUNDARY_LABELS[ZIWEI_DEFAULT]
        }}，與本盤{{ yearBoundary === ZIWEI_DEFAULT ? '相同' : '不同' }}。
      </p>
    </template>
  </section>
</template>

<style scoped>
.year-boundary__pillars {
  margin: 12px 0;
}

.year-boundary__adopted {
  display: inline-block;
  margin-left: 6px;
  padding: 1px 10px;
  border: 1px solid var(--line);
  border-radius: var(--radius-pill);
  background: var(--pill);
  font: 600 13px var(--sans);
  color: var(--ink);
}
</style>
