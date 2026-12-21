<script setup lang="ts">
/**
 * 命盤總覽（tasks T133；FR-055、FR-058、FR-064、FR-067、FR-068）。
 * 把後端回應原樣分派給各區塊元件，只排版、不計算；不呈現日主強弱、用神、喜忌、
 * 成敗或任何解讀段落（FR-059）。傳統文化提示固定顯示在命盤旁。
 * 部分命盤與候選命盤的專屬呈現屬 US5（PartialNotice、CandidateCharts）。
 */
import { computed } from 'vue';
import type { components } from '../../api/schema.gen';
import BirthSummary from './BirthSummary.vue';
import BoundaryNotices from './BoundaryNotices.vue';
import CulturalNotice from './CulturalNotice.vue';
import DayMasterRoots from './DayMasterRoots.vue';
import DayunTimeline from './DayunTimeline.vue';
import FiveElementDistribution from './FiveElementDistribution.vue';
import GejuPanel from './GejuPanel.vue';
import LiunianViewer from './LiunianViewer.vue';
import NextModulesNav from './NextModulesNav.vue';
import PillarsTable from './PillarsTable.vue';
import RelationsList from './RelationsList.vue';
import ShenshaList from './ShenshaList.vue';
import TenGodCounts from './TenGodCounts.vue';
import VersionSummary from './VersionSummary.vue';

export interface ChartViewProps {
  response: components['schemas']['BaziChartResponse'];
}

const props = defineProps<ChartViewProps>();

const chart = computed(() => props.response.chart);
const calendar = computed(() => props.response.calendar);
</script>

<template>
  <div class="chart-view">
    <CulturalNotice :notice-codes="response.meta.notice_codes" />
    <BirthSummary :calendar="calendar" :gender="response.meta.gender" />

    <template v-if="chart">
      <PillarsTable
        :pillars="chart.pillars"
        :void-result="chart.void"
        :day-master="chart.day_master"
      />
      <DayMasterRoots :day-master="chart.day_master" :day-master-roots="chart.day_master_roots" />
      <TenGodCounts :ten-god-counts="chart.ten_god_counts" />
      <FiveElementDistribution :distribution="chart.five_element_distribution" />
      <RelationsList :relations="chart.relations" :fuyin-marks="chart.fuyin_marks" />
      <ShenshaList :shensha="chart.shensha" />
      <GejuPanel v-if="chart.geju" :geju="chart.geju" />
      <DayunTimeline v-if="chart.dayun" :dayun="chart.dayun" />
      <LiunianViewer
        v-if="chart.liunian"
        :liunian="chart.liunian"
        :dayun-steps="chart.dayun?.steps ?? []"
      />
      <BoundaryNotices
        :flags="calendar.boundary_flags"
        :extensions="chart.boundary_flag_extensions"
        :limitations="calendar.limitations"
      />
    </template>

    <VersionSummary :meta="response.meta" :calendar-settings="calendar.settings_applied" />
    <NextModulesNav />
  </div>
</template>

<style scoped>
.chart-view {
  display: flex;
  flex-direction: column;
  gap: 22px;
  min-width: 0;
}
</style>
