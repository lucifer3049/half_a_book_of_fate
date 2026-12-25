<script setup lang="ts">
/**
 * 一張命盤的全部區塊（tasks T133、T149、T163、T219；FR-058、FR-060、FR-061、FR-074；
 * contracts/ui-simplified-page.md §3）。單張命盤與兩張候選命盤共用同一份次序；只分派資料，不計算。
 * 會改變命盤的旗標與限制說明直接顯示，其餘放進階資料。
 */
import { computed } from 'vue';
import type { components } from '../../api/schema.gen';
import { useViewPrefsStore } from '../../stores/viewPrefs';
import AdvancedData from './AdvancedData.vue';
import AuxiliaryPillars from './AuxiliaryPillars.vue';
import BoundaryNotices from './BoundaryNotices.vue';
import DayunTimeline from './DayunTimeline.vue';
import FiveElementDistribution from './FiveElementDistribution.vue';
import GejuPanel from './GejuPanel.vue';
import LiunianViewer from './LiunianViewer.vue';
import PartialNotice from './PartialNotice.vue';
import PillarsTable from './PillarsTable.vue';
import RelationsList from './RelationsList.vue';
import TenGodCounts from './TenGodCounts.vue';
import TrueSolarComparison from './TrueSolarComparison.vue';
import { candidateScope, provideChartScope, type TransitionCondition } from './chartScope';
import { placeLimitations } from './limitationPlacement';
import { useLuckSelection } from './luckSelection';
import { changedPillars, trueSolarFields } from './trueSolarTime';

type S = components['schemas'];

export interface ChartSectionsProps {
  chart: S['BaziChart'];
  calendar: S['CalendarResult'];
  /** 這張命盤要列的限制說明；兩張候選命盤的由 `CandidateCharts` 列一次。 */
  limitations?: readonly S['Limitation'][];
  comparison?: S['TrueSolarTimeComparison'] | null;
  /** 候選命盤的分歧條件；單張命盤為 null。 */
  condition?: TransitionCondition | null;
}

const props = withDefaults(defineProps<ChartSectionsProps>(), {
  limitations: () => [],
  comparison: null,
  condition: null,
});
defineSlots<{
  /** 基本資料，在四柱之前。 */
  basics(): unknown;
  /** 進階資料的最後。 */
  advanced?(): unknown;
}>();

if (props.condition) provideChartScope(candidateScope(props.condition));

const prefs = useViewPrefsStore();
const { luck, selectableYears, columns, choose } = useLuckSelection(
  () => props.chart,
  props.condition ?? 'single',
);

const partial = computed(() => ({
  partialBasis: props.chart.partial_basis,
  undeterminedFields: props.chart.undetermined_fields,
}));

const solarFields = computed(() => trueSolarFields(props.chart.boundary_flag_extensions));
/** 換算會改變任何一柱時，這個旗標改由對照呈現。 */
const shownComparison = computed(() =>
  changedPillars(solarFields.value).length > 0 ? props.comparison : null,
);

const notices = computed(() => {
  const changing = new Set(
    props.chart.boundary_flag_extensions
      .filter((extension) => extension.bazi_affected_fields.length > 0)
      .map(({ code }) => code),
  );
  const isListed = ({ code }: { code: S['BoundaryFlag']['code'] }): boolean =>
    !(shownComparison.value && code === 'TRUE_SOLAR_TIME_SENSITIVE');
  const flags = props.calendar.boundary_flags.filter(isListed);
  const extensions = props.chart.boundary_flag_extensions.filter(isListed);
  const visibleFlags = flags.filter(({ code }) => changing.has(code));
  const visibleExtensions = extensions.filter(({ code }) => changing.has(code));
  const hasVisibleFlags = visibleFlags.length + visibleExtensions.length > 0;
  const limitations = placeLimitations(props.limitations, hasVisibleFlags);
  const isSolarTimeApplied = props.calendar.true_solar_time.applied;
  return {
    visible: {
      isSolarTimeApplied,
      flags: visibleFlags,
      extensions: visibleExtensions,
      limitations: limitations.visible,
    },
    advanced: {
      isSolarTimeApplied,
      flags: flags.filter(({ code }) => !changing.has(code)),
      extensions: extensions.filter(({ code }) => !changing.has(code)),
      limitations: limitations.advanced,
    },
  };
});
</script>

<template>
  <PartialNotice v-bind="partial" />
  <TrueSolarComparison
    v-if="shownComparison"
    :comparison="shownComparison"
    :affected-fields="solarFields"
    :is-dst="calendar.moment.is_dst"
    :setting="calendar.settings_applied.true_solar_time"
  />
  <BoundaryNotices v-bind="notices.visible" :title="condition ? '邊界說明' : '邊界與限制說明'" />
  <slot name="basics" />
  <PillarsTable
    v-bind="partial"
    v-model:show-luck-columns="prefs.showLuckColumns"
    :pillars="chart.pillars"
    :void-result="chart.void"
    :day-master="chart.day_master"
    :shensha="chart.shensha"
    :luck-columns="columns"
  />
  <AuxiliaryPillars
    :auxiliary="chart.auxiliary_pillars"
    :undetermined-fields="chart.undetermined_fields"
  />
  <DayunTimeline
    :undetermined-fields="chart.undetermined_fields"
    :dayun="chart.dayun"
    :luck="luck"
    @choose="choose"
  />
  <LiunianViewer
    v-bind="partial"
    :liunian="chart.liunian"
    :dayun-steps="chart.dayun?.steps ?? []"
    :selectable-years="selectableYears"
  />
  <FiveElementDistribution
    :partial-basis="chart.partial_basis"
    :distribution="chart.five_element_distribution"
  />
  <TenGodCounts v-bind="partial" :ten-god-counts="chart.ten_god_counts" />
  <RelationsList
    :partial-basis="chart.partial_basis"
    :relations="chart.relations"
    :fuyin-marks="chart.fuyin_marks"
  />
  <GejuPanel v-bind="partial" :geju="chart.geju" />
  <AdvancedData v-bind="notices.advanced" :chart="chart">
    <slot name="advanced" />
  </AdvancedData>
</template>
