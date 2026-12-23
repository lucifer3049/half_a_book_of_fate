<script setup lang="ts">
/**
 * 起訖（tasks T149；FR-039；US5 #1）：起與訖都確定時寫成一行；有一端只知範圍時分成
 * 「起」「迄」兩行，上下界的「～」才不會和起訖的連接號混在一起。
 */
import { computed } from 'vue';
import RangeText from './RangeText.vue';

export interface PeriodTextProps {
  /** 起點的界，寫法見 `RangeText` 的 `bounds`。 */
  start: readonly string[];
  /** 訖點的界。 */
  end: readonly string[];
  /** 寫成一行時，起與訖之間的連接文字。 */
  joiner: string;
}

const props = defineProps<PeriodTextProps>();

const isCertain = computed(() => props.start.length === 1 && props.end.length === 1);
</script>

<template>
  <template v-if="isCertain">{{ start[0] }}{{ joiner }}{{ end[0] }}</template>
  <template v-else>
    <div class="period-bound">
      <span class="period-mark">起</span> <RangeText :bounds="start" />
    </div>
    <div class="period-bound"><span class="period-mark">迄</span> <RangeText :bounds="end" /></div>
  </template>
</template>

<style scoped>
/* 上下界換行時，第二行對齊第一行的數字。 */
.period-bound {
  padding-left: 17px;
  text-indent: -17px;
}

.period-mark {
  font-size: 13px;
  color: var(--muted);
}
</style>
