<script setup lang="ts">
/**
 * 一步大運的十個流年，或童限各年與小運（tasks T276；FR-062、FR-082、FR-083；US10 #1、#7、#11；
 * contracts/ui-content.md §4）。全部取自後端的流年清單與小運；點年份等同在年份選單選它，不送出請求。
 * 選「全部」時不列。
 */
import { computed } from 'vue';
import type { components } from '../../api/schema.gen';
import { CHILDHOOD_GANZHI_LABELS, TEN_GOD_LABELS, ganzhiName } from '../../labels';
import { useViewPrefsStore, type LuckChoice } from '../../stores/viewPrefs';
import { useChartScope } from './chartScope';
import Undetermined from './Undetermined.vue';

type S = components['schemas'];

const props = defineProps<{
  luck: LuckChoice;
  dayun: S['DayunTimeline'];
  liunian: readonly S['LiunianEntry'][];
  xiaoyun: S['BaziChart']['xiaoyun'];
  undeterminedFields: readonly S['UndeterminedField'][];
  /** 選擇的大運之下的年份，同年份選單。 */
  selectableYears: readonly number[];
}>();
const prefs = useViewPrefsStore();
const scope = useChartScope();

const YEARS_PER_STEP = 10;
const thisYear = new Date().getFullYear();

const step = computed(() => props.dayun.steps.find((item) => item.step === props.luck));
const isChildhood = computed(() => props.luck === 'childhood');

const childhoodYears = computed(
  () =>
    props.xiaoyun?.map(({ year }) => year) ??
    props.liunian
      .filter((entry) => entry.virtual_age >= 1 && props.selectableYears.includes(entry.year))
      .map(({ year }) => year),
);

/** 要列的年份：這一步由最早的交運年起十年，或童限虛歲 1 起的各年。 */
const years = computed<readonly number[]>(() => {
  if (isChildhood.value) return childhoodYears.value;
  const first = step.value?.year_range.start.earliest;
  if (first === undefined) return [];
  return Array.from({ length: YEARS_PER_STEP }, (_, i) => first + i);
});

const rows = computed(() =>
  props.liunian.flatMap((entry, index) =>
    years.value.includes(entry.year)
      ? [{ entry, index, small: props.xiaoyun?.find(({ year }) => year === entry.year) }]
      : [],
  ),
);

/** 十年之後、換運前仍屬這一步的年份。 */
const laterYears = computed(() => {
  const last = years.value.at(-1);
  if (isChildhood.value || last === undefined) return [];
  return props.selectableYears.filter((year) => year > last);
});

const caption = computed(() =>
  step.value
    ? `${ganzhiName(step.value.ganzhi)}大運的十個流年`
    : `${CHILDHOOD_GANZHI_LABELS[props.dayun.childhood.ganzhi_code]}各年`,
);
</script>

<template>
  <div v-if="rows.length > 0" class="luck-years" data-testid="luck-years">
    <table>
      <caption class="sr-only">
        {{
          scope.label(caption)
        }}
      </caption>
      <thead>
        <tr>
          <th scope="col">年份與干支</th>
          <th scope="col">天干十神</th>
          <th scope="col">虛歲</th>
          <th v-if="isChildhood && xiaoyun" scope="col">小運</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="{ entry, index, small } in rows" :key="entry.year">
          <th scope="row">
            <button
              type="button"
              :aria-pressed="entry.year === prefs.selectedLiunianYear"
              @click="prefs.selectLiunianYear(entry.year)"
            >
              <small>
                {{ entry.year }} <span v-if="entry.year === thisYear" class="now">今年</span>
              </small>
              <b>{{ ganzhiName(entry.ganzhi) }}</b>
            </button>
          </th>
          <td>
            <template v-if="entry.stem_ten_god">{{ TEN_GOD_LABELS[entry.stem_ten_god] }}</template>
            <Undetermined
              v-else
              :fields="undeterminedFields"
              :path="`/liunian/${index}/stem_ten_god`"
            />
          </td>
          <td>{{ entry.virtual_age }}</td>
          <td v-if="isChildhood && xiaoyun">
            <template v-if="small">
              <b>{{ ganzhiName(small.ganzhi) }}</b>
              {{ ' ' }}<span>{{ TEN_GOD_LABELS[small.stem_ten_god] }}</span>
            </template>
          </td>
        </tr>
      </tbody>
    </table>
    <template v-if="isChildhood">
      <p v-if="xiaoyun" class="foot wrap-by-clause">
        小運是第一步大運開始前，每年另配的一組干支；現代常見做法從時柱的下一組起算，只列出、不判讀。
      </p>
      <p v-else class="foot">
        <Undetermined :fields="undeterminedFields" path="/xiaoyun" subject="小運" />
      </p>
    </template>
    <p v-else-if="laterYears.length > 0" class="foot wrap-by-clause" data-testid="luck-years-later">
      {{ laterYears.join('、') }} 年換運前仍屬這一步，可在年份選單選到。
    </p>
  </div>
</template>

<style scoped>
.luck-years table {
  width: 100%;
  border-collapse: collapse;
  font-size: 14.5px;
}

.luck-years :is(th, td) {
  padding: 6px 8px;
  border-bottom: 1px solid var(--line);
  text-align: left;
}

.luck-years :is(th, td):first-child {
  padding-left: 0;
}

.luck-years thead th {
  font-size: 13px;
  font-weight: 600;
  color: var(--muted);
}

.luck-years button {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  min-width: 84px;
  min-height: 48px;
  padding: 3px 10px;
  border: 1px solid transparent;
  border-radius: 8px;
  text-align: left;
}

.luck-years button:hover {
  border-color: var(--line);
  background: var(--surface);
}

.luck-years button[aria-pressed='true'] {
  border-color: var(--jade);
  background: var(--highlight-bg);
}

.luck-years small {
  font: 400 12.5px / 1.5 var(--sans);
  white-space: nowrap;
  color: var(--muted);
}

.luck-years b {
  font: 600 19px / 1.3 var(--serif);
  color: var(--heading);
}

.luck-years .now {
  padding: 0 5px;
  border-radius: 4px;
  background: var(--accent);
  color: var(--accent-ink);
  font-weight: 600;
}

@media (max-width: 700px) {
  .luck-years :is(th, td) {
    padding-inline: 4px;
  }

  .luck-years button {
    min-width: 72px;
    padding-inline: 5px;
  }
}
</style>
