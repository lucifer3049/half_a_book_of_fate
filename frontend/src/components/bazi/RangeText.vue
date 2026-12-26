<script setup lang="ts">
/**
 * 上下界（tasks T149、T345；FR-039、FR-067；US4 #15、US5 #1）：確定時只有一個值；只知範圍時寫成
 * 「最早～最晚」，只在「～」之後換行，不在一個日期時間或一個年齡中間斷開。例外是資料格（`.facts`）：
 * 只放大文字而放不下時，才在裡面換行（ink.css）。
 */
import { computed } from 'vue';

export interface RangeTextProps {
  /** 已寫成文字的界：確定時一個，只知範圍時依序為最早、最晚。 */
  bounds: readonly string[];
}

const props = defineProps<RangeTextProps>();

/** 「～」跟著前一個界，換行才會落在它後面。 */
const texts = computed(() =>
  props.bounds.map((bound, i) => (i < props.bounds.length - 1 ? `${bound}～` : bound)),
);
</script>

<template>
  <span v-for="(text, i) in texts" :key="i" class="range-bound">{{ text }}</span>
</template>

<style scoped>
.range-bound {
  white-space: nowrap;
}
</style>
