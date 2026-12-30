<script setup lang="ts">
/**
 * 大運時間軸（tasks T132、T149、T220、T276、T328；FR-039、FR-058、FR-060、FR-062、FR-067、FR-068、
 * FR-089；US3、US4 #1、#2、US5 #1、US9 #6、US10 #12）。
 * 顯示方向、起運標籤（精確實歲＋虛歲）、童限列與 10 步的交運日期。選擇一步時，在選擇之下列出它與
 * 原局的事件；「童限」與「全部」不列。流年清單與「當步大運與流年」也隨選擇改變，由外層決定；不送出請求。
 * 事件之下、大運總表之上的插槽放這一步的十年與流年明細（contracts/ui-content.md §4、§10）。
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
import type { LuckChoice } from '../../stores/viewPrefs';
import BasisNote from './BasisNote.vue';
import { useChartScope } from './chartScope';
import EventList from './EventList.vue';
import PeriodText from './PeriodText.vue';
import RangeText from './RangeText.vue';
import Undetermined from './Undetermined.vue';
import { bounds, ymd } from './rangeBounds';

type HiddenStem = components['schemas']['HiddenStem'];

export interface DayunTimelineProps {
  dayun: components['schemas']['DayunTimeline'] | null;
  partialBasis?: readonly components['schemas']['PartialBasis'][];
  undeterminedFields?: readonly components['schemas']['UndeterminedField'][];
  luck?: LuckChoice;
}

const props = withDefaults(defineProps<DayunTimelineProps>(), {
  partialBasis: () => [],
  undeterminedFields: () => [],
  luck: 'all',
});
const emit = defineEmits<{ choose: [luck: LuckChoice] }>();
defineSlots<{
  /** 選擇與事件之下：這一步的十年。 */
  years?(): unknown;
  /** 十年之下：流年明細。 */
  default?(): unknown;
}>();
const scope = useChartScope();

interface LuckOption {
  readonly value: LuckChoice;
  readonly name: string;
  /** 首年，例如「1997 起」；交運年只知範圍時寫最早與最晚。 */
  readonly from: string;
}

const luckOptions = computed<readonly LuckOption[]>(() => {
  if (!props.dayun) return [];
  return [
    { value: 'all', name: '全部', from: '' },
    { value: 'childhood', name: '童限', from: '起運前' },
    ...props.dayun.steps.map((step) => ({
      value: step.step,
      name: ganzhiName(step.ganzhi),
      from: `${bounds(step.year_range.start, String).join('～')} 起`,
    })),
  ];
});

/** 選定的一步；選「童限」或「全部」時沒有。 */
const chosenStep = computed(() => props.dayun?.steps.find(({ step }) => step === props.luck));

const isJiaoyunCertain = computed(() => props.dayun?.qiyun.first_jiaoyun.is_unique ?? true);

function hiddenStems(items: readonly HiddenStem[]): string {
  return items
    .map((item) => `${stemName(item.stem)}${item.ten_god ? TEN_GOD_LABELS[item.ten_god] : ''}`)
    .join('、');
}
</script>

<template>
  <section class="panel dayun" :aria-labelledby="scope.labelledBy('dayun-title')">
    <!-- 三段各占一列，候選命盤並列時流年才會同高（CandidateCharts）。 -->
    <div>
      <div class="panel-head">
        <h2 :id="scope.id('dayun-title')">大運</h2>
        <span v-if="dayun">{{ DAYUN_DIRECTION_LABELS[dayun.direction] }}</span>
      </div>

      <template v-if="dayun">
        <p class="chart-note">
          大運每十年一步。第一步開始時稱為起運，出生到起運前稱為童限。交運時間標示每一步從何時開始。
        </p>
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
            <dd class="dayun__instant">
              <RangeText :bounds="bounds(dayun.qiyun.first_jiaoyun, localDateTime)" />
            </dd>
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

        <div class="dayun__choice-box">
          <fieldset class="dayun__choice">
            <legend>選擇大運</legend>
            <label v-for="option in luckOptions" :key="option.value">
              <input
                type="radio"
                :name="scope.id('dayun-choice')"
                :value="String(option.value)"
                :checked="option.value === luck"
                @change="emit('choose', option.value)"
              />
              <b>{{ option.name }}</b>
              <small v-if="option.from">{{ option.from }}</small>
            </label>
          </fieldset>
        </div>

        <div v-if="chosenStep" class="dayun__events" data-testid="dayun-step-events">
          <h3>
            第 {{ chosenStep.step }} 步大運（{{ ganzhiName(chosenStep.ganzhi) }}）與原局的事件
          </h3>
          <BasisNote :partial-basis="partialBasis" />
          <EventList
            v-if="chosenStep.events.length > 0"
            :events="chosenStep.events"
            transit="大運"
          />
          <p v-else>
            {{
              partialBasis.length > 0 ? '已知的柱沒有與這一步大運的事件。' : '沒有與原局的事件。'
            }}
          </p>
        </div>
      </template>
      <Undetermined v-else :fields="undeterminedFields" path="/dayun" subject="大運" block />
      <slot name="years" />
    </div>
    <slot />
    <div v-if="dayun" class="dayun__table-box">
      <p class="dayun__scroll-hint">左右捲動可查看歲數、年份和交運時間。</p>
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
            <tr data-testid="childhood-row" :class="{ 'is-chosen': luck === 'childhood' }">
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
            <tr
              v-for="(step, i) in dayun.steps"
              :key="step.step"
              :data-step="step.step"
              :class="{ 'is-chosen': luck === step.step }"
            >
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
    </div>
  </section>
</template>

<style scoped>
/*
 * 欄寬跟著字級（16px 時是 140px），文字放大時減少欄數。日期時間比手機上的半欄略寬：各欄維持等寬，
 * 日期伸進右側內距。
 */
.dayun__facts div {
  flex-basis: 8.75em;
  min-width: 0;
}

/* 上下界較長，每欄加寬（16px 時是 195px）；放不下時減少欄數。 */
.dayun__facts.is-range div {
  flex-basis: 12.1875em;
}

/* 各行長度平均，「男（乾造）」不會從中間斷開。 */
.dayun__facts dd {
  text-wrap: balance;
}

/* 日期時間斷在日期與時刻之間；只知範圍時，前一個的「～」不單獨落在末行（同 ink.css 的 `.instant`）。 */
.dayun__facts .dayun__instant {
  text-wrap: pretty;
}

.dayun__instant :deep(.range-bound:last-child) {
  text-wrap: wrap;
}

.dayun__suffix {
  white-space: nowrap;
}

.dayun__range-note {
  margin-top: 12px;
  font-size: 13.5px;
  color: var(--muted);
}

.dayun__choice-box {
  container: dayun / inline-size;
}

.dayun__choice {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 8px;
  min-width: 0;
  margin: 16px 0 14px;
  padding: 0;
  border: 0;
}

.dayun__choice legend {
  margin-bottom: 8px;
  padding: 0;
  font-size: 14px;
  font-weight: 600;
  color: var(--ink);
}

.dayun__choice label {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 2px;
  min-height: 56px;
  padding: 6px 4px;
  border: 1px solid var(--line);
  border-radius: 10px;
  background: var(--surface);
  text-align: center;
  cursor: pointer;
}

.dayun__choice input {
  position: absolute;
  inset: 0;
  margin: 0;
  opacity: 0;
  cursor: pointer;
}

.dayun__choice b {
  font: 600 18px / 1.3 var(--serif);
  color: var(--heading);
}

.dayun__choice small {
  font-size: 12.5px;
  line-height: 1.4;
  color: var(--muted);
}

.dayun__choice label:has(input:checked) {
  border-color: var(--jade);
  background: var(--jade);
}

.dayun__choice label:has(input:checked) :is(b, small) {
  color: var(--jade-ink);
}

.dayun__choice label:has(input:focus-visible) {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}

.dayun__events {
  margin-bottom: 14px;
}

.dayun__events h3 {
  font-size: 15px;
}

.dayun__table-box {
  margin-top: 24px;
  container: dayun / inline-size;
}

.dayun__scroll-hint {
  display: none;
  color: var(--muted);
  font-size: 14px;
  margin-bottom: 8px;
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
  padding-left: 5px;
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
@container dayun (width < 760px) {
  .dayun__scroll-hint {
    display: block;
  }

  .dayun__table {
    min-width: max-content;
  }

  .dayun__table th:first-child {
    position: sticky;
    left: 0;
    background: var(--panel);
    box-shadow: 1px 0 var(--line);
    padding-inline: 6px;
  }
}

.dayun__table tbody .is-chosen > :is(th, td) {
  background: var(--highlight-bg);
}

.dayun__table tbody .is-chosen > th {
  box-shadow: inset 3px 0 var(--jade);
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

/* 12 個選項：寬容器排兩列，窄容器排三列。 */
@container dayun (width >= 560px) {
  .dayun__choice {
    grid-template-columns: repeat(6, minmax(0, 1fr));
  }
}
</style>
