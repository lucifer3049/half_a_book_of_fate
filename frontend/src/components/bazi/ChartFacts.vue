<script setup lang="ts">
/**
 * 基本資料中依命盤而異的項目：起運與空亡（tasks T219；FR-074；contracts/ui-simplified-page.md §3）。
 * 單張命盤接在出生資料之後，候選命盤各自成為一個區塊。放在 `<dl class="facts">` 內。
 */
import type { components } from '../../api/schema.gen';
import { XUN_LABELS, XUN_ORDER, branchName } from '../../labels';
import RangeText from './RangeText.vue';
import Undetermined from './Undetermined.vue';
import { bounds, ymd } from './rangeBounds';

defineProps<{ chart: components['schemas']['BaziChart'] }>();
</script>

<template>
  <div>
    <dt>起運</dt>
    <dd>
      <RangeText v-if="chart.dayun" :bounds="bounds(chart.dayun.qiyun.age_label, ymd)" />
      <Undetermined v-else :fields="chart.undetermined_fields" path="/dayun" />
    </dd>
  </div>
  <div>
    <dt>空亡</dt>
    <dd v-for="xun in XUN_ORDER" :key="xun">
      <template v-if="chart.void?.[xun]">
        {{ chart.void?.[xun].void_branches.map(branchName).join('、') }}（{{ XUN_LABELS[xun] }}）
      </template>
      <Undetermined
        v-else
        :fields="chart.undetermined_fields"
        :path="`/void/${xun}`"
        :subject="XUN_LABELS[xun]"
      />
    </dd>
  </div>
</template>
