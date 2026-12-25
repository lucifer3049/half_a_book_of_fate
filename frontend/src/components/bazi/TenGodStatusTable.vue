<script setup lang="ts">
/**
 * 十神透藏狀態（tasks T219；FR-058、FR-060、FR-074）：透干柱位、虛浮、藏而不透，都由後端判定；
 * 沒有出現的十神寫「沒有出現」。放在進階資料。
 */
import type { components } from '../../api/schema.gen';
import { PILLAR_POSITION_LABELS, TEN_GOD_LABELS } from '../../labels';
import BasisNote from './BasisNote.vue';
import { useChartScope } from './chartScope';
import Undetermined from './Undetermined.vue';

type TenGodStatus = components['schemas']['TenGodStatus'];

export interface TenGodStatusTableProps {
  tenGodCounts: components['schemas']['TenGodCounts'] | null;
  partialBasis?: readonly components['schemas']['PartialBasis'][];
  undeterminedFields?: readonly components['schemas']['UndeterminedField'][];
}

withDefaults(defineProps<TenGodStatusTableProps>(), {
  partialBasis: () => [],
  undeterminedFields: () => [],
});
const scope = useChartScope();

/** 後端的「藏而不透」只看有沒有透干，計數為 0 的十神也會成立，所以先看計數（FR-058）。 */
function statusSummary(item: TenGodStatus): string {
  if (item.count === 0) return '沒有出現';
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
  <section class="panel" :aria-labelledby="scope.labelledBy('ten-god-status-title')">
    <div class="panel-head">
      <h2 :id="scope.id('ten-god-status-title')">十神透藏狀態</h2>
    </div>

    <template v-if="tenGodCounts">
      <BasisNote :partial-basis="partialBasis" />
      <p class="chart-note">
        十神出現在年干、月干或時干，稱為透干。地支藏干中有相同五行，稱為通根。透干而沒有通根稱為虛浮，只出現在藏干則稱為藏而不透。
      </p>
      <table class="tengod-table">
        <caption class="sr-only">
          十神透干與藏干狀態
        </caption>
        <thead>
          <tr>
            <th scope="col">十神</th>
            <th scope="col">狀態</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in tenGodCounts.items" :key="item.ten_god">
            <th scope="row">{{ TEN_GOD_LABELS[item.ten_god] }}</th>
            <td>{{ statusSummary(item) }}</td>
          </tr>
        </tbody>
      </table>
    </template>
    <Undetermined
      v-else
      :fields="undeterminedFields"
      path="/ten_god_counts"
      subject="十神透藏狀態"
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
</style>
