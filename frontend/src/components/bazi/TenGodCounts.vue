<script setup lang="ts">
/**
 * 十神計數（tasks T129、T149；FR-055、FR-058、FR-060、FR-067）。
 * 依後端回傳順序分欄顯示加權與不加權次數及透藏狀態，不做前端重算；無法判定時寫明原因。
 */
import type { components } from '../../api/schema.gen';
import { PILLAR_POSITION_LABELS, TEN_GOD_LABELS } from '../../labels';
import BasisNote from './BasisNote.vue';
import { useChartScope } from './chartScope';
import Undetermined from './Undetermined.vue';

type TenGodStatus = components['schemas']['TenGodStatus'];

export interface TenGodCountsProps {
  tenGodCounts: components['schemas']['TenGodCounts'] | null;
  partialBasis?: readonly components['schemas']['PartialBasis'][];
  undeterminedFields?: readonly components['schemas']['UndeterminedField'][];
}

withDefaults(defineProps<TenGodCountsProps>(), {
  partialBasis: () => [],
  undeterminedFields: () => [],
});
const scope = useChartScope();

function statusSummary(item: TenGodStatus): string {
  const parts: string[] = [];
  if (item.is_transparent && item.transparent_positions.length > 0) {
    const positions = item.transparent_positions
      .map((pos) => PILLAR_POSITION_LABELS[pos])
      .join('、');
    parts.push(`透干（${positions}）`);
  }
  if (item.is_floating) {
    parts.push('虛浮');
  }
  if (item.is_hidden_only) {
    parts.push('藏而不透');
  }
  return parts.length > 0 ? parts.join('・') : '—';
}
</script>

<template>
  <section class="panel" :aria-labelledby="scope.labelledBy('ten-god-counts-title')">
    <div class="panel-head">
      <h2 :id="scope.id('ten-god-counts-title')">十神計數</h2>
      <span v-if="tenGodCounts">加權與不加權分欄</span>
    </div>

    <template v-if="tenGodCounts">
      <BasisNote :partial-basis="partialBasis" />
      <div
        class="table-scroll"
        tabindex="0"
        role="region"
        :aria-label="scope.label('十神計數表（可水平捲動）')"
      >
        <table class="tengod-table">
          <caption class="sr-only">
            十神加權與不加權計數
          </caption>
          <thead>
            <tr>
              <th scope="col">十神</th>
              <th scope="col">加權</th>
              <th scope="col">次數</th>
              <th scope="col">狀態</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in tenGodCounts.items" :key="item.ten_god">
              <th scope="row">{{ TEN_GOD_LABELS[item.ten_god] }}</th>
              <td class="num">{{ item.weighted.toFixed(1) }}</td>
              <td class="num">{{ item.count }}</td>
              <td>{{ statusSummary(item) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>
    <Undetermined
      v-else
      :fields="undeterminedFields"
      path="/ten_god_counts"
      subject="十神計數"
      block
    />
  </section>
</template>

<style scoped>
.tengod-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 14px;
}

.tengod-table th,
.tengod-table td {
  border: 1px solid var(--line);
  padding: 8px 10px;
  text-align: left;
}

.tengod-table thead th {
  background: var(--pill);
  font: 600 14px var(--serif);
  color: var(--heading);
}

.tengod-table tbody th {
  background: var(--surface);
  font-weight: 600;
  color: var(--ink);
  white-space: nowrap;
}

.tengod-table tbody td {
  background: var(--surface);
  word-break: keep-all;
}

.tengod-table .num {
  text-align: right;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}
</style>
