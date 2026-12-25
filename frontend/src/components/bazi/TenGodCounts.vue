<script setup lang="ts">
/**
 * 十神計數（tasks T129、T149、T219；FR-055、FR-058、FR-060、FR-067、FR-074）。
 * 依後端回傳順序分欄顯示加權與不加權次數，不做前端重算；無法判定時寫明原因。透藏狀態另在進階
 * 資料的 `TenGodStatusTable`。
 */
import type { components } from '../../api/schema.gen';
import { TEN_GOD_LABELS } from '../../labels';
import BasisNote from './BasisNote.vue';
import { useChartScope } from './chartScope';
import Undetermined from './Undetermined.vue';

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
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in tenGodCounts.items" :key="item.ten_god">
              <th scope="row">{{ TEN_GOD_LABELS[item.ten_god] }}</th>
              <td class="num">{{ item.weighted.toFixed(1) }}</td>
              <td class="num">
                {{ item.count }}<span v-if="item.count === 0" class="absent">沒有出現</span>
              </td>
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

.absent {
  margin-left: 8px;
  font-size: 13px;
  color: var(--muted);
}
</style>
