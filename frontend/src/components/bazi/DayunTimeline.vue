<script setup lang="ts">
/**
 * 大運時間軸（tasks T132；FR-058、FR-062、FR-067、FR-068；US3、US4 #1、#2）。
 * 顯示方向、起運標籤（精確實歲＋虛歲）、童限列與各步交運日期。後端恆給 10 步，
 * 預設顯示前 8 步、可切換為 10 步；切換只改顯示偏好，不送出請求、不改其他內容。
 */
import { computed } from 'vue';
import type { components } from '../../api/schema.gen';
import {
  AGE_NOTE_LABELS,
  CHILDHOOD_GANZHI_LABELS,
  DAYUN_DIRECTION_LABELS,
  GENDER_LABELS,
  QIYUN_CONVERSION_LABELS,
  SOLAR_TERM_LABELS,
  TEN_GOD_LABELS,
  YIN_YANG_LABELS,
  ganzhiName,
  stemName,
} from '../../labels';
import { useViewPrefsStore, type DayunStepsShown } from '../../stores/viewPrefs';

type IntRange = components['schemas']['IntRange'];
type YMD = components['schemas']['YMD'];
type YMDRange = components['schemas']['YMDRange'];
type LocalDateTimeRange = components['schemas']['LocalDateTimeRange'];
type HiddenStem = components['schemas']['HiddenStem'];

export interface DayunTimelineProps {
  dayun: components['schemas']['DayunTimeline'];
}

const props = defineProps<DayunTimelineProps>();
const prefs = useViewPrefsStore();

const STEP_OPTIONS: readonly DayunStepsShown[] = [8, 10];

const stepsShown = computed<string>({
  get: () => String(prefs.dayunStepsShown),
  set: (value) => {
    const match = STEP_OPTIONS.find((option) => String(option) === value);
    if (match) prefs.setDayunStepsShown(match);
  },
});

const visibleSteps = computed(() => props.dayun.steps.slice(0, prefs.dayunStepsShown));
const qiyun = computed(() => props.dayun.qiyun);

/** 後端 LocalDateTime（YYYY-MM-DDTHH:MM:SS）只換成易讀格式，不做時區或日期運算。 */
function localDateTime(value: string): string {
  return value.slice(0, 16).replace('T', ' ');
}

function dateTimeRange(range: LocalDateTimeRange): string {
  return range.is_unique
    ? localDateTime(range.earliest)
    : `${localDateTime(range.earliest)} 至 ${localDateTime(range.latest)}`;
}

function intRange(range: IntRange): string {
  return range.is_unique ? String(range.earliest) : `${range.earliest}–${range.latest}`;
}

function ymd(value: YMD): string {
  return `${value.years} 歲 ${value.months} 個月 ${value.days} 天`;
}

function ymdRange(range: YMDRange): string {
  return range.is_unique ? ymd(range.earliest) : `${ymd(range.earliest)} 至 ${ymd(range.latest)}`;
}

function hiddenStems(items: readonly HiddenStem[]): string {
  return items
    .map((item) => `${stemName(item.stem)}${item.ten_god ? TEN_GOD_LABELS[item.ten_god] : ''}`)
    .join('、');
}
</script>

<template>
  <section class="panel dayun" aria-labelledby="dayun-title">
    <div class="panel-head">
      <h2 id="dayun-title">大運</h2>
      <span>{{ DAYUN_DIRECTION_LABELS[dayun.direction] }}</span>
    </div>

    <dl class="facts" data-testid="dayun-qiyun">
      <div>
        <dt>方向</dt>
        <dd>
          {{ DAYUN_DIRECTION_LABELS[dayun.direction] }}（年干{{
            stemName(dayun.direction_basis.year_stem)
          }}屬{{ YIN_YANG_LABELS[dayun.direction_basis.year_stem_yin_yang] }}、{{
            GENDER_LABELS[dayun.direction_basis.gender]
          }}）
        </dd>
      </div>
      <div>
        <dt>起運</dt>
        <dd>{{ ymdRange(qiyun.age_label) }}起運</dd>
      </div>
      <div>
        <dt>首步交運</dt>
        <dd>{{ dateTimeRange(qiyun.first_jiaoyun) }}</dd>
      </div>
      <div>
        <dt>虛歲</dt>
        <dd>
          虛歲 {{ intRange(qiyun.virtual_age) }}
          <small>（{{ AGE_NOTE_LABELS[qiyun.virtual_age.note_code] }}）</small>
        </dd>
      </div>
      <div v-if="qiyun.shorthand_label">
        <dt>整歲簡法</dt>
        <dd>
          {{ intRange(qiyun.shorthand_label.years) }} 歲
          <small>（{{ AGE_NOTE_LABELS[qiyun.shorthand_label.note_code] }}）</small>
        </dd>
      </div>
      <div>
        <dt>起運依據</dt>
        <dd>
          {{ SOLAR_TERM_LABELS[qiyun.jie_code] }}・{{ QIYUN_CONVERSION_LABELS[qiyun.conversion] }}
        </dd>
      </div>
    </dl>

    <fieldset class="seg dayun__toggle">
      <legend>大運顯示步數</legend>
      <label v-for="option in STEP_OPTIONS" :key="option">
        <input v-model="stepsShown" type="radio" name="dayun-steps" :value="String(option)" />
        {{ option }} 步
      </label>
    </fieldset>

    <div class="table-scroll" tabindex="0" role="region" aria-label="大運表（可水平捲動）">
      <table class="dayun__table">
        <caption class="sr-only">
          大運各步與童限
        </caption>
        <thead>
          <tr>
            <th scope="col">大運</th>
            <th scope="col">天干十神</th>
            <th scope="col">藏干十神</th>
            <th scope="col">實歲</th>
            <th scope="col">虛歲</th>
            <th scope="col">年份</th>
            <th scope="col">交運</th>
          </tr>
        </thead>
        <tbody>
          <tr data-testid="childhood-row">
            <th scope="row">{{ CHILDHOOD_GANZHI_LABELS[dayun.childhood.ganzhi_code] }}</th>
            <td>—</td>
            <td>—</td>
            <td>
              {{ ymdRange(dayun.childhood.real_age.start) }} 至
              {{ ymdRange(dayun.childhood.real_age.end) }}
            </td>
            <td>
              {{ intRange(dayun.childhood.virtual_age_range.start) }}–{{
                intRange(dayun.childhood.virtual_age_range.end)
              }}
            </td>
            <td>
              {{ intRange(dayun.childhood.year_range.start) }}–{{
                intRange(dayun.childhood.year_range.end)
              }}
            </td>
            <td>{{ dayun.childhood.start_date }} 至 {{ dateTimeRange(dayun.childhood.end) }}</td>
          </tr>
          <tr v-for="step in visibleSteps" :key="step.step" :data-step="step.step">
            <th scope="row">{{ ganzhiName(step.ganzhi) }}</th>
            <td>{{ step.stem_ten_god ? TEN_GOD_LABELS[step.stem_ten_god] : '—' }}</td>
            <td>{{ hiddenStems(step.hidden_stems) }}</td>
            <td>{{ ymdRange(step.real_age.start) }} 至 {{ ymdRange(step.real_age.end) }}</td>
            <td>
              {{ intRange(step.virtual_age_range.start) }}–{{
                intRange(step.virtual_age_range.end)
              }}
            </td>
            <td>{{ intRange(step.year_range.start) }}–{{ intRange(step.year_range.end) }}</td>
            <td>{{ dateTimeRange(step.jiaoyun) }}</td>
          </tr>
        </tbody>
      </table>
    </div>
    <p class="foot">
      實歲終界不含；第 {{ dayun.steps.length }} 步結束於 {{ dateTimeRange(dayun.end_boundary) }}。
    </p>
  </section>
</template>

<style scoped>
.dayun__toggle {
  margin: 16px 0 12px;
}

.dayun__table {
  width: 100%;
  min-width: 640px;
  border-collapse: collapse;
  font-size: 14.5px;
}

.dayun__table :is(th, td) {
  padding: 8px 10px;
  border-bottom: 1px solid var(--line);
  text-align: left;
  white-space: nowrap;
}

.dayun__table thead th {
  font-weight: 600;
  color: var(--muted);
}

.dayun__table tbody th {
  font: 600 17px var(--serif);
  color: var(--heading);
}
</style>
