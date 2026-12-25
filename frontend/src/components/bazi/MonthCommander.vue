<script setup lang="ts">
/**
 * 司令（tasks T276；FR-081；US10 #4、#6；contracts/ui-content.md §6）：出生月份各段的天干與日數，
 * 目前的段以文字標出；可能的時間內換司令時列出兩個，不預選。只列出，不判讀。
 */
import { computed } from 'vue';
import type { components } from '../../api/schema.gen';
import { SOLAR_TERM_LABELS, commanderName } from '../../labels';
import { useChartScope } from './chartScope';
import Undetermined from './Undetermined.vue';

type S = components['schemas'];

const props = defineProps<{
  commander: S['BaziChart']['month_commander'];
  undeterminedFields: readonly S['UndeterminedField'][];
}>();
const scope = useChartScope();

const names = computed(() =>
  props.commander?.current
    .map((index) => commanderName(props.commander?.segments[index]?.stems ?? []))
    .join('或'),
);

const note = computed(() => {
  if (!props.commander) return '';
  const { current, elapsed_days: days, jie } = props.commander;
  if (current.length > 1) return '可能的時間內換了司令';
  if (days === null) return '';
  return `${SOLAR_TERM_LABELS[jie.code]}後${days < 1 ? '不滿 1 天' : `滿 ${days} 天`}`;
});
</script>

<template>
  <section class="panel" :aria-labelledby="scope.labelledBy('month-commander-title')">
    <div class="panel-head">
      <h2 :id="scope.id('month-commander-title')">司令</h2>
    </div>
    <template v-if="commander">
      <p class="commander__current" data-testid="commander-current">
        <b>{{ names }}</b> <span v-if="note">{{ note }}</span>
      </p>
      <table class="commander__table">
        <caption class="sr-only">
          出生月份各段的司令與日數
        </caption>
        <thead>
          <tr>
            <th scope="col">天干</th>
            <th scope="col">日數</th>
            <th scope="col"><span class="sr-only">目前</span></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(segment, i) in commander.segments" :key="i">
            <th scope="row">{{ commanderName(segment.stems) }}</th>
            <td>{{ segment.days }} 日</td>
            <td>{{ commander.current.includes(i) ? '目前' : '' }}</td>
          </tr>
        </tbody>
      </table>
      <p class="foot wrap-by-clause">
        古書把一個月分給幾個天干輪流當令。日數用現代常見的徐樂吾表，從節氣交接時刻起算，滿 30
        日後仍算最後一個。
      </p>
    </template>
    <Undetermined
      v-else
      :fields="undeterminedFields"
      path="/month_commander"
      subject="司令"
      block
    />
  </section>
</template>

<style scoped>
.commander__current b {
  margin-right: 8px;
  font: 600 20px / 1.5 var(--serif);
  color: var(--heading);
}

.commander__current span {
  font-size: 14px;
  color: var(--muted);
}

.commander__table {
  width: 100%;
  margin-top: 12px;
  border-collapse: collapse;
  font-size: 14.5px;
}

.commander__table :is(th, td) {
  padding: 7px 8px 7px 0;
  border-bottom: 1px solid var(--line);
  text-align: left;
}

.commander__table thead th {
  font-size: 13px;
  font-weight: 600;
  color: var(--muted);
}

.commander__table tbody th {
  font: 600 16px var(--serif);
  color: var(--heading);
}

.commander__table td:last-child {
  font-weight: 600;
  color: var(--jade);
}
</style>
