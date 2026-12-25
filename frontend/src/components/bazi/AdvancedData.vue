<script setup lang="ts">
/**
 * 「進階資料」（tasks T219、T276；FR-058、FR-061、FR-074；contracts/ui-content.md §1 第 13 列）：
 * 判讀依據、口徑註記，以及不會改變命盤的旗標與說明，預設收合。預設插槽放採用設定與版本摘要。
 */
import type { components } from '../../api/schema.gen';
import BoundaryNotices from './BoundaryNotices.vue';
import ChartFold from './ChartFold.vue';
import DayMasterRoots from './DayMasterRoots.vue';
import GejuEvaluations from './GejuEvaluations.vue';
import ShenshaList from './ShenshaList.vue';
import TenGodStatusTable from './TenGodStatusTable.vue';
import { undeterminedNotes } from './foldNotes';

type S = components['schemas'];

export interface AdvancedDataProps {
  chart: S['BaziChart'];
  flags: readonly S['BoundaryFlag'][];
  extensions: readonly S['BoundaryFlagExtension'][];
  limitations: readonly S['Limitation'][];
  /** 後端回報已換算成太陽時間。 */
  isSolarTimeApplied: boolean;
}

defineProps<AdvancedDataProps>();
</script>

<template>
  <ChartFold
    class="advanced-data"
    data-testid="advanced-data"
    section="advanced"
    title="進階資料"
    :notes="undeterminedNotes(chart, 'advanced')"
  >
    <DayMasterRoots
      :partial-basis="chart.partial_basis"
      :undetermined-fields="chart.undetermined_fields"
      :day-master="chart.day_master"
      :day-master-roots="chart.day_master_roots"
    />
    <TenGodStatusTable
      :partial-basis="chart.partial_basis"
      :undetermined-fields="chart.undetermined_fields"
      :ten-god-counts="chart.ten_god_counts"
    />
    <GejuEvaluations
      :partial-basis="chart.partial_basis"
      :undetermined-fields="chart.undetermined_fields"
      :geju="chart.geju"
    />
    <ShenshaList :partial-basis="chart.partial_basis" :shensha="chart.shensha" />
    <BoundaryNotices
      title="其他邊界與限制說明"
      title-id="other-boundary-title"
      :flags="flags"
      :extensions="extensions"
      :limitations="limitations"
      :is-solar-time-applied="isSolarTimeApplied"
    />
    <slot />
  </ChartFold>
</template>
