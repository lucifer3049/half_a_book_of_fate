<script setup lang="ts">
/**
 * 命盤總覽（tasks T133、T149、T163、T219、T329；FR-055、FR-058、FR-063、FR-064、FR-067、FR-068、
 * FR-074、FR-090）。
 * 把後端回應原樣分派給各區塊元件，只排版、不計算；不呈現日主強弱、用神、喜忌、
 * 成敗或任何解讀段落（FR-059）。傳統文化提示固定顯示在命盤之後；出生資料與版本摘要屬於整個
 * 排盤結果，候選命盤時也只出現一次。以新設定重新排盤時，`previousSettings` 讓整張
 * 命盤標明「依舊設定」，內容不動。
 */
import { computed } from 'vue';
import type { components } from '../../api/schema.gen';
import BirthSummary from './BirthSummary.vue';
import CandidateCharts from './CandidateCharts.vue';
import ChartFacts from './ChartFacts.vue';
import ChartSections from './ChartSections.vue';
import CulturalNotice from './CulturalNotice.vue';
import NextModulesNav from './NextModulesNav.vue';
import VersionSummary from './VersionSummary.vue';
import YearBoundaryNote from './YearBoundaryNote.vue';

export interface ChartViewProps {
  response: components['schemas']['BaziChartResponse'];
  /** 正在以新設定重新排盤，這張是依舊設定排出的。 */
  previousSettings?: boolean;
}

const props = defineProps<ChartViewProps>();

const birth = computed(() => ({
  calendar: props.response.calendar,
  windowEndUtcOffset: props.response.window_end_utc_offset,
  gender: props.response.meta.gender,
}));
</script>

<template>
  <div class="chart-view" :aria-busy="previousSettings ? 'true' : undefined">
    <!-- 開始與完成由頁面的 aria-live 區域宣告，這裡只供閱讀。 -->
    <p
      v-if="previousSettings"
      class="notice-box chart-view__previous wrap-by-clause"
      data-testid="previous-settings-note"
    >
      <strong>依舊設定</strong>：這張命盤還沒套用剛才的改動，正在重新排盤，完成後整張一起更換。
    </p>
    <ChartSections
      v-if="response.chart"
      :chart="response.chart"
      :calendar="response.calendar"
      :limitations="response.calendar.limitations"
      :comparison="response.true_solar_time_comparison"
    >
      <template #basics>
        <BirthSummary
          v-bind="birth"
          :year-stem-yin-yang="response.chart.pillars.year?.stem_yin_yang"
        >
          <template #facts><ChartFacts :chart="response.chart" /></template>
          <YearBoundaryNote
            :year-boundary="response.calendar.settings_applied.year_boundary"
            :pillars="response.calendar.year_pillar_by_boundary"
          />
        </BirthSummary>
      </template>
      <template #advanced>
        <VersionSummary
          :meta="response.meta"
          :calendar-settings="response.calendar.settings_applied"
        />
      </template>
    </ChartSections>
    <template v-else-if="response.candidates">
      <BirthSummary v-bind="birth" />
      <CandidateCharts
        :candidates="response.candidates"
        :calendar="response.calendar"
        :meta="response.meta"
      />
    </template>

    <CulturalNotice :notice-codes="response.meta.notice_codes" />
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

/* 在命盤中段切換設定時也看得到；蓋在候選命盤的固定列（z-index 3）之上。 */
.chart-view__previous {
  position: sticky;
  top: 8px;
  z-index: 4;
}
</style>
