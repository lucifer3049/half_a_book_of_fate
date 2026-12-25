<script setup lang="ts">
/**
 * 日主與通根（tasks T129、T149；FR-055、FR-058、FR-059、FR-060、FR-067）。
 * 僅呈現後端提供的日主與通根明細，不做加總或任何強弱評語；日主無法判定時寫明原因。
 */
import type { components } from '../../api/schema.gen';
import {
  PILLAR_POSITION_LABELS,
  QI_POSITION_LABELS,
  ROOT_STRENGTH_LABELS,
  YIN_YANG_LABELS,
  elementName,
  emptyListText,
  stemName,
} from '../../labels';
import BasisNote from './BasisNote.vue';
import { useChartScope } from './chartScope';
import Undetermined from './Undetermined.vue';

export interface DayMasterRootsProps {
  dayMaster: components['schemas']['DayMaster'] | null;
  dayMasterRoots: components['schemas']['DayMasterRoots'] | null;
  partialBasis?: readonly components['schemas']['PartialBasis'][];
  undeterminedFields?: readonly components['schemas']['UndeterminedField'][];
}

withDefaults(defineProps<DayMasterRootsProps>(), {
  partialBasis: () => [],
  undeterminedFields: () => [],
});
const scope = useChartScope();
</script>

<template>
  <section class="panel" :aria-labelledby="scope.labelledBy('day-master-roots-title')">
    <div class="panel-head">
      <h2 :id="scope.id('day-master-roots-title')">日主與通根</h2>
    </div>

    <template v-if="dayMaster">
      <BasisNote :partial-basis="partialBasis" />
      <div class="dm-row">
        <span class="dm-label">日主</span>
        <strong :class="['dm-value', 'e' + dayMaster.element]">
          {{ stemName(dayMaster.stem) }}（{{ YIN_YANG_LABELS[dayMaster.yin_yang]
          }}{{ elementName(dayMaster.element) }}）
        </strong>
      </div>
    </template>
    <Undetermined v-else :fields="undeterminedFields" path="/day_master" subject="日主" block />

    <template v-if="dayMasterRoots">
      <p class="chart-note">
        地支的藏干中有與日主相同的五行，就稱為通根。本氣根稱為強根，中氣根和餘氣根稱為弱根。
      </p>
      <ul v-if="dayMasterRoots.roots.length > 0" class="roots-list">
        <li
          v-for="(root, idx) in dayMasterRoots.roots"
          :key="`${root.position}-${root.stem}-${root.qi_position}-${idx}`"
          class="root-item"
          data-root-item
        >
          <span class="root-pos">{{ PILLAR_POSITION_LABELS[root.position] }}</span>
          <span class="root-stem">{{ stemName(root.stem) }}</span>
          <span class="root-meta">
            {{ QI_POSITION_LABELS[root.qi_position] }}・權重 {{ root.weight }}・{{
              ROOT_STRENGTH_LABELS[root.strength]
            }}
          </span>
        </li>
      </ul>
      <p v-else class="empty-note">{{ emptyListText('通根', partialBasis) }}</p>
    </template>
    <p v-else class="empty-note roots-undetermined">
      <Undetermined :fields="undeterminedFields" path="/day_master_roots" subject="通根" />
    </p>
  </section>
</template>

<style scoped>
.dm-row {
  display: flex;
  align-items: baseline;
  gap: 10px;
  margin-bottom: 12px;
}

.dm-label {
  font-size: 14px;
  color: var(--muted);
}

.dm-value {
  font: 600 18px var(--serif);
}

.roots-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.root-item {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 8px;
  padding: 8px 12px;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background: var(--surface);
  font-size: 14px;
}

.root-pos {
  font-weight: 600;
  color: var(--heading);
}

.root-stem {
  font: 600 15px var(--serif);
  color: var(--ink);
}

.root-meta {
  color: var(--muted);
}

.empty-note {
  font-size: 14px;
  color: var(--muted);
}

.roots-undetermined {
  margin-top: 12px;
}
</style>
