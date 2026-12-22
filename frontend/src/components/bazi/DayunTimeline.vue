<script setup lang="ts">
/**
 * 大運時間軸（tasks T132、T149；FR-039、FR-058、FR-060、FR-062、FR-067、FR-068；US3、
 * US4 #1、#2、US5 #1）。
 * 顯示方向、起運標籤（精確實歲＋虛歲）、童限列與各步交運日期。後端恆給 10 步，
 * 預設顯示前 8 步、可切換為 10 步；切換只改顯示偏好，不送出請求、不改其他內容。
 * 出生時間只知範圍時，起運與交運列出最早與最晚；大運方向無法判定時整個區塊只寫原因。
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
  localDateTime,
  stemName,
} from '../../labels';
import { useViewPrefsStore, type DayunStepsShown } from '../../stores/viewPrefs';
import { useChartScope } from './chartScope';
import PeriodText from './PeriodText.vue';
import RangeText from './RangeText.vue';
import Undetermined from './Undetermined.vue';

type YMD = components['schemas']['YMD'];
type HiddenStem = components['schemas']['HiddenStem'];

/** 後端 `IntRange`、`YMDRange`、`LocalDateTimeRange` 的共同形狀。 */
interface Range<T> {
  readonly earliest: T;
  readonly latest: T;
  readonly is_unique: boolean;
}

export interface DayunTimelineProps {
  dayun: components['schemas']['DayunTimeline'] | null;
  undeterminedFields?: readonly components['schemas']['UndeterminedField'][];
}

const props = withDefaults(defineProps<DayunTimelineProps>(), { undeterminedFields: () => [] });
const prefs = useViewPrefsStore();
const scope = useChartScope();

const STEP_OPTIONS: readonly DayunStepsShown[] = [8, 10];

const stepsShown = computed<string>({
  get: () => String(prefs.dayunStepsShown),
  set: (value) => {
    const match = STEP_OPTIONS.find((option) => String(option) === value);
    if (match) prefs.setDayunStepsShown(match);
  },
});

const visibleSteps = computed(() => props.dayun?.steps.slice(0, prefs.dayunStepsShown) ?? []);
const isJiaoyunCertain = computed(() => props.dayun?.qiyun.first_jiaoyun.is_unique ?? true);

/** 範圍的界寫成文字，供 `RangeText`、`PeriodText` 使用；確定時只有一個。 */
function bounds<T>(range: Range<T>, format: (value: T) => string): string[] {
  const values = range.is_unique ? [range.earliest] : [range.earliest, range.latest];
  return values.map(format);
}

function ymd(value: YMD): string {
  return `${value.years} 歲 ${value.months} 個月 ${value.days} 天`;
}

function hiddenStems(items: readonly HiddenStem[]): string {
  return items
    .map((item) => `${stemName(item.stem)}${item.ten_god ? TEN_GOD_LABELS[item.ten_god] : ''}`)
    .join('、');
}
</script>

<template>
  <section class="panel dayun" :aria-labelledby="scope.labelledBy('dayun-title')">
    <div class="panel-head">
      <h2 :id="scope.id('dayun-title')">大運</h2>
      <span v-if="dayun">{{ DAYUN_DIRECTION_LABELS[dayun.direction] }}</span>
    </div>

    <template v-if="dayun">
      <dl
        class="facts dayun__facts"
        :class="{ 'is-range': !isJiaoyunCertain }"
        data-testid="dayun-qiyun"
      >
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
          <dd>
            <RangeText :bounds="bounds(dayun.qiyun.age_label, ymd)" />
            <span class="dayun__suffix">起運</span>
          </dd>
        </div>
        <div>
          <dt>首步交運</dt>
          <dd><RangeText :bounds="bounds(dayun.qiyun.first_jiaoyun, localDateTime)" /></dd>
        </div>
        <div>
          <dt>虛歲</dt>
          <dd>
            虛歲 <RangeText :bounds="bounds(dayun.qiyun.virtual_age, String)" /> {{ ' '
            }}<small>（{{ AGE_NOTE_LABELS[dayun.qiyun.virtual_age.note_code] }}）</small>
          </dd>
        </div>
        <div v-if="dayun.qiyun.shorthand_label">
          <dt>整歲簡法</dt>
          <dd>
            <RangeText :bounds="bounds(dayun.qiyun.shorthand_label.years, String)" /> 歲
            <small>（{{ AGE_NOTE_LABELS[dayun.qiyun.shorthand_label.note_code] }}）</small>
          </dd>
        </div>
        <div>
          <dt>起運依據</dt>
          <dd>
            {{ SOLAR_TERM_LABELS[dayun.qiyun.jie_code] }}・{{
              QIYUN_CONVERSION_LABELS[dayun.qiyun.conversion]
            }}
          </dd>
        </div>
      </dl>
      <p
        v-if="!isJiaoyunCertain"
        class="dayun__range-note wrap-by-clause"
        data-testid="dayun-range-note"
      >
        出生時間只知範圍，起運與交運只列最早與最晚；實際時刻落在兩者之間。
      </p>

      <fieldset class="seg dayun__toggle">
        <legend>大運顯示步數</legend>
        <label v-for="option in STEP_OPTIONS" :key="option">
          <input
            v-model="stepsShown"
            type="radio"
            :name="scope.id('dayun-steps')"
            :value="String(option)"
          />
          {{ option }} 步
        </label>
      </fieldset>

      <div
        class="table-scroll dayun__scroll"
        tabindex="0"
        role="region"
        :aria-label="scope.label('大運表（可水平捲動）')"
      >
        <table class="dayun__table" :class="{ 'is-range': !isJiaoyunCertain }">
          <caption class="sr-only">
            大運各步與童限
          </caption>
          <thead>
            <tr>
              <th scope="col">大運</th>
              <th scope="col" class="dayun__narrow">天干<wbr />十神</th>
              <th scope="col">藏干十神</th>
              <th scope="col">實歲</th>
              <th scope="col">虛歲</th>
              <th scope="col">年份</th>
              <th scope="col" class="dayun__narrow">交運</th>
            </tr>
          </thead>
          <tbody>
            <tr data-testid="childhood-row">
              <th scope="row">{{ CHILDHOOD_GANZHI_LABELS[dayun.childhood.ganzhi_code] }}</th>
              <td>—</td>
              <td>—</td>
              <td class="dayun__ages">
                <PeriodText
                  :start="bounds(dayun.childhood.real_age.start, ymd)"
                  :end="bounds(dayun.childhood.real_age.end, ymd)"
                  joiner=" 至 "
                />
              </td>
              <td>
                <PeriodText
                  :start="bounds(dayun.childhood.virtual_age_range.start, String)"
                  :end="bounds(dayun.childhood.virtual_age_range.end, String)"
                  joiner="–"
                />
              </td>
              <td>
                <PeriodText
                  :start="bounds(dayun.childhood.year_range.start, String)"
                  :end="bounds(dayun.childhood.year_range.end, String)"
                  joiner="–"
                />
              </td>
              <td class="dayun__jiaoyun">
                <span class="dayun__childhood-start">{{ dayun.childhood.start_date }} 至</span>
                <RangeText :bounds="bounds(dayun.childhood.end, localDateTime)" />
              </td>
            </tr>
            <tr v-for="(step, i) in visibleSteps" :key="step.step" :data-step="step.step">
              <th scope="row">{{ ganzhiName(step.ganzhi) }}</th>
              <td>
                <template v-if="step.stem_ten_god">
                  {{ TEN_GOD_LABELS[step.stem_ten_god] }}
                </template>
                <Undetermined
                  v-else
                  class="dayun__cell-note"
                  :fields="undeterminedFields"
                  :path="`/dayun/steps/${i}/stem_ten_god`"
                />
              </td>
              <td class="dayun__stems">
                {{ hiddenStems(step.hidden_stems) }}
                <Undetermined
                  v-if="step.hidden_stems.some((hidden) => !hidden.ten_god)"
                  class="dayun__cell-note"
                  :fields="undeterminedFields"
                  :path="`/dayun/steps/${i}/hidden_stems`"
                  subject="十神"
                />
              </td>
              <td class="dayun__ages">
                <PeriodText
                  :start="bounds(step.real_age.start, ymd)"
                  :end="bounds(step.real_age.end, ymd)"
                  joiner=" 至 "
                />
              </td>
              <td>
                <PeriodText
                  :start="bounds(step.virtual_age_range.start, String)"
                  :end="bounds(step.virtual_age_range.end, String)"
                  joiner="–"
                />
              </td>
              <td>
                <PeriodText
                  :start="bounds(step.year_range.start, String)"
                  :end="bounds(step.year_range.end, String)"
                  joiner="–"
                />
              </td>
              <td class="dayun__jiaoyun">
                <RangeText :bounds="bounds(step.jiaoyun, localDateTime)" />
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <p class="foot wrap-by-clause">
        實歲終界不含；第 {{ dayun.steps.length }} 步結束於
        <RangeText :bounds="bounds(dayun.end_boundary, localDateTime)" />。
      </p>
    </template>
    <Undetermined v-else :fields="undeterminedFields" path="/dayun" subject="大運" block />
  </section>
</template>

<style scoped>
/* 日期時間不斷行，比手機上的半欄略寬：各欄維持等寬，日期伸進右側內距。 */
.dayun__facts div {
  min-width: 0;
}

/* 上下界較長，每欄加寬；放不下時減少欄數。 */
.dayun__facts.is-range div {
  flex-basis: 195px;
}

/* 各行長度平均，「男（乾造）」不會從中間斷開。 */
.dayun__facts dd {
  text-wrap: balance;
}

.dayun__suffix {
  white-space: nowrap;
}

.dayun__range-note {
  margin-top: 12px;
  font-size: 13.5px;
  color: var(--muted);
}

.dayun__toggle {
  margin: 16px 0 12px;
}

.dayun__scroll {
  container-type: inline-size;
}

.dayun__table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13.5px;
}

.dayun__table :is(th, td) {
  padding: 8px 5px;
  border-bottom: 1px solid var(--line);
  text-align: left;
  white-space: nowrap;
}

.dayun__table :is(th, td):first-child {
  padding-left: 0;
}

.dayun__table :is(th, td):last-child {
  padding-right: 0;
}

.dayun__table thead th {
  font-weight: 600;
  vertical-align: bottom;
  color: var(--muted);
}

/* 單張命盤不必捲動就看得到最右邊的「交運」：放不下時這幾欄換行，但詞、年齡與日期時間不拆開。 */
.dayun__table :is(thead th, .dayun__stems, .dayun__jiaoyun),
.dayun__table.is-range .dayun__ages {
  white-space: normal;
  word-break: keep-all;
}

/* 只占內容的最小寬度，其餘讓給藏干與實歲。 */
.dayun__table .dayun__narrow {
  width: 1px;
}

/* 由前往後排滿一行才換行。 */
.dayun__table .dayun__stems {
  text-wrap: wrap;
}

/* 實歲有上下界時較長：藏干固定兩組一行，每個起訖才能寫在一行。 */
.dayun__table.is-range .dayun__stems {
  width: calc(8em + 10px);
}

/* 候選的半欄與手機放不下整張表：各欄照內容排開，在容器內捲動。 */
@container (width < 760px) {
  .dayun__table {
    min-width: max-content;
  }
}

.dayun__childhood-start {
  display: block;
}

.dayun__table tbody th {
  font: 600 17px var(--serif);
  color: var(--heading);
}

.dayun__cell-note {
  display: block;
  width: 6.2em;
  font-size: 13px;
  white-space: normal;
}
</style>
