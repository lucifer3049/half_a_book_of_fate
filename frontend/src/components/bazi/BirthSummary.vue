<script setup lang="ts">
/**
 * 出生資料摘要（tasks T129；FR-055、FR-058、FR-067）。
 * 僅呈現後端回應的曆法層結果與造別，不做任何曆法或命盤推算。
 */
import { computed } from 'vue';
import type { components } from '../../api/schema.gen';
import {
  DATA_QUALITY_GRADE_LABELS,
  GENDER_LABELS,
  INPUT_CALENDAR_LABELS,
  JUDGMENT_BASIS_LABELS,
  LUNAR_TABLE_BASIS_LABELS,
  SHICHEN_LABELS,
  SOLAR_TERM_LABELS,
  TRUE_SOLAR_TIME_LABELS,
  TST_NOT_APPLIED_REASON_LABELS,
  ganzhiName,
} from '../../labels';

export interface BirthSummaryProps {
  calendar: components['schemas']['CalendarResult'];
  gender?: components['schemas']['Gender'] | undefined;
}

const props = defineProps<BirthSummaryProps>();

/** 後端 ISO 時刻只把 `T` 換成空格以便閱讀，值不變、不做時區或日期運算。 */
function readableIso(value: string): string {
  return value.replace('T', ' ');
}

const gregorianDisplay = computed(() => {
  const { moment } = props.calendar;
  if (moment.kind === 'instant' && moment.clock_local) {
    return readableIso(moment.clock_local);
  }
  if (moment.window_start_utc && moment.window_end_utc) {
    return `${readableIso(moment.window_start_utc)} ～ ${readableIso(moment.window_end_utc)}`;
  }
  return props.calendar.judgment_date ?? '無法判定';
});

const dateDifferenceNote = computed(() => {
  const { judgment_date: judgmentDate, effective_date: effectiveDate } = props.calendar;
  if (judgmentDate && effectiveDate && judgmentDate !== effectiveDate) {
    return `判定日 ${judgmentDate}／有效日 ${effectiveDate}`;
  }
  return null;
});

const shichenDisplay = computed(() => {
  const { shichen } = props.calendar;
  if (!shichen) {
    return '無法判定';
  }
  return `${SHICHEN_LABELS[shichen.code]}（${JUDGMENT_BASIS_LABELS[shichen.judgment_basis]}）`;
});

const lunarDisplay = computed(() => {
  const lunar = props.calendar.lunar_date_effective ?? props.calendar.lunar_date_original;
  if (!lunar) {
    return '無法判定';
  }
  const leapPrefix = lunar.is_leap_month ? '閏' : '';
  const yearGz = ganzhiName(lunar.year_ganzhi);
  const basis = LUNAR_TABLE_BASIS_LABELS[lunar.table_basis];
  return `${lunar.lunar_year} 年（${yearGz}）${leapPrefix}${lunar.month}月${lunar.day}日（${basis}）`;
});

const solarTermDisplay = computed(() => {
  const interval = props.calendar.jie_interval;
  if (!interval) {
    return '無法判定';
  }
  const start = SOLAR_TERM_LABELS[interval.start_jie.code];
  const end = SOLAR_TERM_LABELS[interval.end_jie.code];
  const zhongqi = SOLAR_TERM_LABELS[interval.zhongqi.code];
  return `${start} ～ ${end}（中氣：${zhongqi}）`;
});

const trueSolarTimeDisplay = computed(() => {
  const tst = props.calendar.true_solar_time;
  if (tst.applied && tst.corrected_local) {
    const parts = [tst.corrected_local];
    if (tst.total_correction_minutes !== null) {
      parts.push(`總校正 ${tst.total_correction_minutes} 分`);
    }
    if (tst.longitude !== null) {
      parts.push(`經度 ${tst.longitude}°`);
    }
    return parts.join('・');
  }
  const settingLabel = TRUE_SOLAR_TIME_LABELS[props.calendar.settings_applied.true_solar_time];
  if (tst.not_applied_reason) {
    return `${settingLabel}（${TST_NOT_APPLIED_REASON_LABELS[tst.not_applied_reason]}）`;
  }
  return settingLabel;
});
</script>

<template>
  <section class="panel birth-summary" aria-labelledby="birth-summary-title">
    <div class="panel-head">
      <h2 id="birth-summary-title">出生資料摘要</h2>
      <span>
        {{ INPUT_CALENDAR_LABELS[calendar.input_calendar] }}・{{
          DATA_QUALITY_GRADE_LABELS[calendar.data_quality_grade]
        }}
      </span>
    </div>

    <dl class="facts">
      <div>
        <dt>國曆時刻</dt>
        <dd>
          {{ gregorianDisplay }}
          <span class="fact-sub">
            UTC{{ calendar.moment.utc_offset
            }}{{
              calendar.moment.is_dst ? `（夏令時間，標準 ${calendar.moment.standard_offset}）` : ''
            }}
          </span>
          <span v-if="dateDifferenceNote" class="fact-sub">{{ dateDifferenceNote }}</span>
        </dd>
      </div>

      <div>
        <dt>時辰</dt>
        <dd>{{ shichenDisplay }}</dd>
      </div>

      <div>
        <dt>農曆</dt>
        <dd>{{ lunarDisplay }}</dd>
      </div>

      <div>
        <dt>節氣區間</dt>
        <dd>{{ solarTermDisplay }}</dd>
      </div>

      <div>
        <dt>真太陽時</dt>
        <dd>{{ trueSolarTimeDisplay }}</dd>
      </div>

      <div v-if="gender">
        <dt>造別</dt>
        <dd>{{ GENDER_LABELS[gender] }}</dd>
      </div>
    </dl>
  </section>
</template>

<style scoped>
.fact-sub {
  display: block;
  font: 400 13px / 1.5 var(--sans);
  color: var(--muted);
  margin-top: 2px;
}
</style>
