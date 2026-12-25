<script setup lang="ts">
/**
 * 基本資料（tasks T129、T149、T219、T329；FR-055、FR-058、FR-060、FR-067、FR-073、FR-074、FR-090）。
 * 僅呈現後端回應的曆法層結果與造別，不做任何曆法或命盤推算。可能時段依後端給的偏移
 * 改寫成出生地時間；時刻寫到分，偏移只在國曆時刻下方寫一次；無法判定的欄位寫明原因。沒有開啟
 * 校正時不提太陽時間。`facts` 插槽接在同一組項目之後，預設插槽接在下方，放依命盤而異的內容。
 */
import { computed } from 'vue';
import type { components } from '../../api/schema.gen';
import {
  DATA_QUALITY_GRADE_LABELS,
  GENDER_LABELS,
  INPUT_CALENDAR_LABELS,
  JUDGMENT_BASIS_LABELS,
  LIMITATION_LABELS,
  LUNAR_TABLE_BASIS_LABELS,
  SHICHEN_LABELS,
  SOLAR_TERM_LABELS,
  TRUE_SOLAR_TIME_LABELS,
  TST_NOT_APPLIED_REASON_LABELS,
  YIN_YANG_LABELS,
  endOfCivilDay,
  ganzhiName,
  instantAtOffset,
  localDateTime,
} from '../../labels';

export interface BirthSummaryProps {
  calendar: components['schemas']['CalendarResult'];
  /** 可能時段最後一分鐘的偏移；精確時刻為 null。 */
  windowEndUtcOffset: components['schemas']['UtcOffset'] | null;
  gender?: components['schemas']['Gender'] | undefined;
  /** 年柱天干的陰陽；年柱無法判定，或兩張候選命盤共用基本資料時不給，造別就不寫陰陽。 */
  yearStemYinYang?: components['schemas']['YinYang'] | null | undefined;
}

const props = defineProps<BirthSummaryProps>();

/**
 * 曆法層沒有值的欄位附上原因：第一筆影響它的限制，沒有就不寫。`LATE_ZI_ADVANCE_POSSIBLE`
 * 只是提醒，不會讓欄位沒有值，所以略過。
 */
function causeOf(field: 'shichen' | 'lunar_date_effective' | 'jie_interval'): string {
  const cause = props.calendar.limitations.find(
    ({ code, affected_fields: affected }) =>
      code !== 'LATE_ZI_ADVANCE_POSSIBLE' && affected.includes(field),
  );
  return cause ? `（${LIMITATION_LABELS[cause.code]}）` : '';
}

/**
 * 可能時段的起訖（出生地時間）；精確時刻沒有時段。`moment.utc_offset` 只代表起點：當日時鐘有調整
 * 時，用它換算的終點不是當地鐘錶時刻。等級 C、D 的時段就是整個民用日，所以終點直接寫次日 00:00；
 * 等級 B 用後端給的終點偏移換算。
 */
const gregorianWindow = computed(() => {
  const { moment, data_quality_grade: grade } = props.calendar;
  const endOffset = props.windowEndUtcOffset;
  if (!moment.window_start_utc || !moment.window_end_utc || !endOffset) return null;
  const start = instantAtOffset(moment.window_start_utc, moment.utc_offset);
  const end =
    grade === 'B' ? instantAtOffset(moment.window_end_utc, endOffset) : endOfCivilDay(start);
  return { start, end, clocksChange: endOffset !== moment.utc_offset };
});

const gregorianDisplay = computed(() => {
  const { moment, judgment_date: judgmentDate } = props.calendar;
  return moment.clock_local ? localDateTime(moment.clock_local) : (judgmentDate ?? '無法判定');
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

const lunarDate = computed(
  () => props.calendar.lunar_date_effective ?? props.calendar.lunar_date_original,
);

const lunarDisplay = computed(() => {
  const lunar = lunarDate.value;
  if (!lunar) {
    return '無法判定';
  }
  const leapPrefix = lunar.is_leap_month ? '閏' : '';
  const yearGz = ganzhiName(lunar.year_ganzhi);
  return `${lunar.lunar_year} 年（${yearGz}）${leapPrefix}${lunar.month}月${lunar.day}日`;
});

/** 農曆日期附上採用的曆表；沒有日期時附上原因。 */
const lunarNote = computed(() =>
  lunarDate.value
    ? `（${LUNAR_TABLE_BASIS_LABELS[lunarDate.value.table_basis]}）`
    : causeOf('lunar_date_effective'),
);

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
    const parts = [localDateTime(tst.corrected_local)];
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
      <h2 id="birth-summary-title">基本資料</h2>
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
          <template v-if="gregorianWindow">
            <span class="fact-instant">{{ gregorianWindow.start }} ～</span>
            {{ ' ' }}<span class="fact-instant">{{ gregorianWindow.end }}</span>
          </template>
          <span v-else class="fact-instant">{{ gregorianDisplay }}</span>
          <span class="fact-sub">
            UTC{{ calendar.moment.utc_offset
            }}{{
              calendar.moment.is_dst
                ? `（夏令時間，標準\u00a0${calendar.moment.standard_offset}）`
                : ''
            }}
          </span>
          <span v-if="gregorianWindow?.clocksChange" class="fact-sub">
            當日時鐘有調整，偏移為時段開始時
          </span>
          <span v-if="dateDifferenceNote" class="fact-sub">{{ dateDifferenceNote }}</span>
        </dd>
      </div>

      <div>
        <dt>時辰</dt>
        <dd>
          {{ shichenDisplay
          }}<span v-if="!calendar.shichen" class="cause">{{ causeOf('shichen') }}</span>
        </dd>
      </div>

      <div>
        <dt>農曆</dt>
        <dd>
          {{ lunarDisplay }}<span :class="lunarDate ? 'fact-sub' : 'cause'">{{ lunarNote }}</span>
        </dd>
      </div>

      <div>
        <dt>節氣區間</dt>
        <dd>
          {{ solarTermDisplay
          }}<span v-if="!calendar.jie_interval" class="cause">{{ causeOf('jie_interval') }}</span>
        </dd>
      </div>

      <div v-if="calendar.settings_applied.true_solar_time === 'on'">
        <dt>真太陽時</dt>
        <dd>{{ trueSolarTimeDisplay }}</dd>
      </div>

      <div v-if="gender">
        <dt>造別</dt>
        <dd>
          {{ yearStemYinYang ? YIN_YANG_LABELS[yearStemYinYang] : '' }}{{ GENDER_LABELS[gender] }}
        </dd>
      </div>
      <slot name="facts" />
    </dl>
    <slot />
  </section>
</template>

<style scoped>
.fact-instant {
  white-space: nowrap;
}

/* 原因整段換行；比欄寬長時折成等長的幾行。 */
.cause {
  display: inline-block;
  text-wrap: balance;
  word-break: normal;
}

.fact-sub {
  display: block;
  font: 400 13px / 1.5 var(--sans);
  color: var(--muted);
  margin-top: 2px;
}
</style>
