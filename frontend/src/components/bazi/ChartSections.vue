<script setup lang="ts">
/**
 * 一張命盤的全部區塊（tasks T133、T149、T163；FR-058、FR-060）：由部分判定說明起，到這張命盤的
 * 邊界旗標。單張命盤與兩張候選命盤共用同一份次序；只分派資料，不計算。
 */
import { computed } from 'vue';
import type { components } from '../../api/schema.gen';
import BoundaryNotices from './BoundaryNotices.vue';
import DayMasterRoots from './DayMasterRoots.vue';
import DayunTimeline from './DayunTimeline.vue';
import FiveElementDistribution from './FiveElementDistribution.vue';
import GejuPanel from './GejuPanel.vue';
import LiunianViewer from './LiunianViewer.vue';
import PartialNotice from './PartialNotice.vue';
import PillarsTable from './PillarsTable.vue';
import RelationsList from './RelationsList.vue';
import ShenshaList from './ShenshaList.vue';
import TenGodCounts from './TenGodCounts.vue';
import YearBoundaryNote from './YearBoundaryNote.vue';
import { candidateScope, provideChartScope, type TransitionCondition } from './chartScope';

export interface ChartSectionsProps {
  chart: components['schemas']['BaziChart'];
  calendar: components['schemas']['CalendarResult'];
  /** 候選命盤的分歧條件；單張命盤省略。 */
  condition?: TransitionCondition;
}

const props = defineProps<ChartSectionsProps>();

if (props.condition) provideChartScope(candidateScope(props.condition));

const partial = computed(() => ({
  partialBasis: props.chart.partial_basis,
  undeterminedFields: props.chart.undetermined_fields,
}));

/** 候選命盤的兩種年干支在各自的候選上（001 FR-024）；單張命盤在頂層。 */
const yearPillars = computed(() => {
  const own = props.calendar.candidates.find(({ condition }) => condition === props.condition);
  return (own ?? props.calendar).year_pillar_by_boundary;
});
</script>

<template>
  <PartialNotice v-bind="partial" />
  <PillarsTable
    v-bind="partial"
    :pillars="chart.pillars"
    :void-result="chart.void"
    :day-master="chart.day_master"
  />
  <YearBoundaryNote
    :year-boundary="calendar.settings_applied.year_boundary"
    :pillars="yearPillars"
  />
  <DayMasterRoots
    v-bind="partial"
    :day-master="chart.day_master"
    :day-master-roots="chart.day_master_roots"
  />
  <TenGodCounts v-bind="partial" :ten-god-counts="chart.ten_god_counts" />
  <FiveElementDistribution
    :partial-basis="chart.partial_basis"
    :distribution="chart.five_element_distribution"
  />
  <RelationsList
    :partial-basis="chart.partial_basis"
    :relations="chart.relations"
    :fuyin-marks="chart.fuyin_marks"
  />
  <ShenshaList :partial-basis="chart.partial_basis" :shensha="chart.shensha" />
  <GejuPanel v-bind="partial" :geju="chart.geju" />
  <DayunTimeline :undetermined-fields="chart.undetermined_fields" :dayun="chart.dayun" />
  <LiunianViewer
    v-bind="partial"
    :liunian="chart.liunian"
    :dayun-steps="chart.dayun?.steps ?? []"
    :year-preselected="condition !== undefined"
  />
  <!-- 限制說明屬於整個排盤結果；候選命盤由 CandidateCharts 在兩張之後列一次。 -->
  <BoundaryNotices
    v-if="condition"
    title="邊界說明"
    :flags="calendar.boundary_flags"
    :extensions="chart.boundary_flag_extensions"
    :limitations="[]"
  />
  <BoundaryNotices
    v-else
    :flags="calendar.boundary_flags"
    :extensions="chart.boundary_flag_extensions"
    :limitations="calendar.limitations"
  />
</template>
