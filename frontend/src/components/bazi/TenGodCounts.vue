<script setup lang="ts">
/**
 * 十神計數（tasks T129、T149、T219、T329；FR-055、FR-058、FR-060、FR-067、FR-074、FR-091）。
 * 依後端回傳順序分欄顯示加權與不加權次數，不做前端重算；沒有出現的十神整列淡化，無法判定時寫明原因。
 * 透藏狀態另在進階資料的 `TenGodStatusTable`。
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
    </div>

    <template v-if="tenGodCounts">
      <BasisNote :partial-basis="partialBasis" />
      <p class="chart-note">
        「加權」欄中，天干每次計 1，藏干按權重計。「次數」欄中，每出現一次就計 1。日干不計入這兩欄。
      </p>
      <details class="term-guide">
        <summary>十神的五組關係與別名</summary>
        <dl>
          <div>
            <dt>比劫</dt>
            <dd>與日主同五行。陰陽相同為比肩，相異為劫財。</dd>
          </div>
          <div>
            <dt>食傷</dt>
            <dd>日主所生的五行。陰陽相同為食神，相異為傷官。</dd>
          </div>
          <div>
            <dt>財星</dt>
            <dd>日主所剋的五行。陰陽相同為偏財，相異為正財。</dd>
          </div>
          <div>
            <dt>官殺</dt>
            <dd>剋制日主的五行。陰陽相同為七殺（偏官），相異為正官。</dd>
          </div>
          <div>
            <dt>印星</dt>
            <dd>生助日主的五行。陰陽相同為偏印（梟神），相異為正印。</dd>
          </div>
        </dl>
      </details>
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
            <tr
              v-for="item in tenGodCounts.items"
              :key="item.ten_god"
              :class="{ 'is-absent': item.count === 0 }"
            >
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

.tengod-table tbody .is-absent :is(th, td) {
  color: var(--muted);
}

.tengod-table thead th:not(:first-child),
.tengod-table .num {
  text-align: right;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.absent {
  float: left;
  margin-right: 8px;
  font-size: 13px;
}
</style>
