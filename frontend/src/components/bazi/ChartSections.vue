<script setup lang="ts">
/**
 * 一張命盤的全部區塊（tasks T133、T149、T163、T219、T276、T328、T329；FR-058、FR-060、FR-061、FR-074；
 * contracts/ui-content.md §1）。單張命盤與兩張候選命盤共用同一份次序；只分派資料，不計算。
 * 一開始只見摘要卡、四柱、當步大運與流年和各區塊的標題，其餘內容各自收合。會改變命盤的旗標與限制說明直接顯示，
 * 其餘放進階資料。
 */
import { computed, nextTick } from 'vue';
import type { components } from '../../api/schema.gen';
import { DATA_QUALITY_GRADE_NAMES, LABEL_CODE_LABELS } from '../../labels';
import { useViewPrefsStore } from '../../stores/viewPrefs';
import AdvancedData from './AdvancedData.vue';
import AuxiliaryPillars from './AuxiliaryPillars.vue';
import BoundaryNotices from './BoundaryNotices.vue';
import ChartDigest from './ChartDigest.vue';
import ChartFold from './ChartFold.vue';
import CurrentLuck from './CurrentLuck.vue';
import DayMasterSupport from './DayMasterSupport.vue';
import DayunTimeline from './DayunTimeline.vue';
import FiveElementDistribution from './FiveElementDistribution.vue';
import GejuPanel from './GejuPanel.vue';
import LiunianViewer from './LiunianViewer.vue';
import LuckYears from './LuckYears.vue';
import MonthCommander from './MonthCommander.vue';
import PartialNotice from './PartialNotice.vue';
import PillarsTable from './PillarsTable.vue';
import RelationsList from './RelationsList.vue';
import TenGodCounts from './TenGodCounts.vue';
import TrueSolarComparison from './TrueSolarComparison.vue';
import Undetermined from './Undetermined.vue';
import {
  candidateScope,
  provideChartScope,
  useChartScope,
  type TransitionCondition,
} from './chartScope';
import { undeterminedNotes } from './foldNotes';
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
const emit = defineEmits<{
  /** 「全部展開」「全部收起」已經生效，還沒捲動：會移動按鈕的調整要在這時做完。 */
  toggledAll: [];
}>();
defineSlots<{
  /** 基本資料。 */
  basics(): unknown;
  /** 進階資料的最後。 */
  advanced?(): unknown;
}>();

const scope = props.condition ? candidateScope(props.condition) : useChartScope();
provideChartScope(scope);

const prefs = useViewPrefsStore();
const { key } = scope;
const { luck, selectableYears, columns, choose } = useLuckSelection(() => props.chart, key);

const isAllOpen = computed(() => prefs.isAllOpen(key));
const toggleAllText = computed(() => (isAllOpen.value ? '全部收起' : '全部展開'));

/** 上方的四柱表細項也會開合，按鈕跟著移動；移出畫面時捲回來。 */
async function toggleAll(event: MouseEvent): Promise<void> {
  const button = event.currentTarget as HTMLElement;
  prefs.setAllOpen(key, !isAllOpen.value);
  await nextTick();
  emit('toggledAll');
  // jsdom 沒有 scrollIntoView。
  button.scrollIntoView?.({ block: 'nearest' });
}

const showPillarDetails = computed({
  get: () => prefs.isOpen(key, 'pillar-details'),
  set: (open) => prefs.setOpen(key, 'pillar-details', open),
});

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
  <ChartDigest :chart="chart" />
  <PillarsTable
    v-bind="partial"
    v-model:show-details="showPillarDetails"
    :pillars="chart.pillars"
    :void-result="chart.void"
    :day-master="chart.day_master"
    :shensha="chart.shensha"
  />
  <CurrentLuck
    v-if="columns.length > 0"
    :luck-columns="columns"
    :undetermined-fields="chart.undetermined_fields"
  />
  <div class="fold-bar" data-testid="chart-more">
    <h2 class="sec-title">想看更多</h2>
    <button
      type="button"
      class="text-button"
      :aria-label="scope.label(toggleAllText)"
      @click="toggleAll"
    >
      {{ toggleAllText }}
    </button>
  </div>
  <ChartFold section="luck" title="大運與流年" :notes="undeterminedNotes(chart, 'luck')">
    <DayunTimeline v-bind="partial" :dayun="chart.dayun" :luck="luck" @choose="choose">
      <template #years>
        <LuckYears
          v-if="chart.dayun && chart.liunian"
          :luck="luck"
          :dayun="chart.dayun"
          :liunian="chart.liunian"
          :xiaoyun="chart.xiaoyun"
          :undetermined-fields="chart.undetermined_fields"
          :selectable-years="selectableYears"
        />
        <p v-else-if="!chart.xiaoyun" class="foot">
          <Undetermined :fields="chart.undetermined_fields" path="/xiaoyun" subject="小運" />
        </p>
      </template>
      <LiunianViewer
        v-bind="partial"
        :liunian="chart.liunian"
        :dayun-steps="chart.dayun?.steps ?? []"
        :selectable-years="selectableYears"
      />
    </DayunTimeline>
  </ChartFold>
  <ChartFold section="support" title="日主有哪些支撐" :notes="undeterminedNotes(chart, 'support')">
    <DayMasterSupport :chart="chart" />
  </ChartFold>
  <ChartFold section="elements" title="五行" :notes="undeterminedNotes(chart, 'elements')">
    <FiveElementDistribution
      v-bind="partial"
      :distribution="chart.five_element_distribution"
      :day-master-element="chart.day_master?.element"
      :seasonal-states="chart.seasonal_states"
      :month-branch="chart.pillars.month?.ganzhi.branch"
    />
  </ChartFold>
  <ChartFold section="commander" title="司令" :notes="undeterminedNotes(chart, 'commander')">
    <MonthCommander
      :commander="chart.month_commander"
      :undetermined-fields="chart.undetermined_fields"
    />
  </ChartFold>
  <ChartFold section="ten-gods" title="十神計數" :notes="undeterminedNotes(chart, 'ten-gods')">
    <TenGodCounts v-bind="partial" :ten-god-counts="chart.ten_god_counts" />
  </ChartFold>
  <ChartFold
    section="relations"
    title="干支關係與伏吟"
    :notes="undeterminedNotes(chart, 'relations')"
  >
    <RelationsList
      :partial-basis="chart.partial_basis"
      :relations="chart.relations"
      :fuyin-marks="chart.fuyin_marks"
    />
  </ChartFold>
  <ChartFold
    section="geju"
    title="格局名稱與候選"
    :notes="[LABEL_CODE_LABELS.CANDIDATE_NOT_CONCLUSION, ...undeterminedNotes(chart, 'geju')]"
  >
    <GejuPanel v-bind="partial" :geju="chart.geju" />
  </ChartFold>
  <ChartFold
    section="auxiliary"
    title="胎元、胎息、命宮、身宮"
    :notes="undeterminedNotes(chart, 'auxiliary')"
  >
    <AuxiliaryPillars
      :auxiliary="chart.auxiliary_pillars"
      :undetermined-fields="chart.undetermined_fields"
    />
  </ChartFold>
  <ChartFold
    section="basics"
    title="基本資料"
    :notes="[
      DATA_QUALITY_GRADE_NAMES[chart.data_quality_grade],
      ...undeterminedNotes(chart, 'basics'),
    ]"
  >
    <slot name="basics" />
  </ChartFold>
  <AdvancedData v-bind="notices.advanced" :chart="chart">
    <slot name="advanced" />
  </AdvancedData>
</template>
