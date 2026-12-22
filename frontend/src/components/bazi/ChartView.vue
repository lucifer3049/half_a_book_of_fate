<script setup lang="ts">
/**
 * 命盤總覽（tasks T133、T149；FR-055、FR-058、FR-064、FR-067、FR-068）。
 * 把後端回應原樣分派給各區塊元件，只排版、不計算；不呈現日主強弱、用神、喜忌、
 * 成敗或任何解讀段落（FR-059）。傳統文化提示固定顯示在命盤旁；出生資料摘要與版本摘要
 * 屬於整個排盤結果，候選命盤時也只出現一次。
 */
import type { components } from '../../api/schema.gen';
import BirthSummary from './BirthSummary.vue';
import CandidateCharts from './CandidateCharts.vue';
import ChartSections from './ChartSections.vue';
import CulturalNotice from './CulturalNotice.vue';
import NextModulesNav from './NextModulesNav.vue';
import VersionSummary from './VersionSummary.vue';

export interface ChartViewProps {
  response: components['schemas']['BaziChartResponse'];
}

defineProps<ChartViewProps>();
</script>

<template>
  <div class="chart-view">
    <CulturalNotice :notice-codes="response.meta.notice_codes" />
    <BirthSummary :calendar="response.calendar" :gender="response.meta.gender" />

    <ChartSections v-if="response.chart" :chart="response.chart" :calendar="response.calendar" />
    <CandidateCharts
      v-else-if="response.candidates"
      :candidates="response.candidates"
      :calendar="response.calendar"
    />

    <VersionSummary :meta="response.meta" :calendar-settings="response.calendar.settings_applied" />
    <NextModulesNav />
  </div>
</template>

<style scoped>
.chart-view {
  display: flex;
  flex-direction: column;
  gap: 22px;
  min-width: 0;
  /* 末行不留單字。 */
  text-wrap: pretty;
}
</style>
