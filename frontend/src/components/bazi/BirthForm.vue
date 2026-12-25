<script setup lang="ts">
/**
 * 出生資料表單（tasks T113、T208、T217、T240、T330；FR-056、FR-057、FR-067、FR-069、FR-076；US9 #1～#5、
 * #8、#11；contracts/ui-easy-input.md §1～§5）：平常只看得到生日、出生時間、出生地、性別四組；選填的
 * 幾點幾分收在出生時間組的一行裡，其餘收在「想和其他網站對照？」。只檢查有沒有填完整，日期、時刻是否
 * 成立由後端判定。設定存在 chart store，由對照選項改動；其他欄位按送出才生效。
 */
import { computed, reactive, ref, useTemplateRef, watch } from 'vue';
import type { components } from '../../api/schema.gen';
import { searchBirthPlaces, type Place } from '../../data/places';
import { timezoneOptions } from '../../labels';
import { toRequestSettings, useChartStore, type BirthData } from '../../stores/chart';
import ComparisonOptions, { type OptionsField } from './ComparisonOptions.vue';
import DateFields from './DateFields.vue';
import ExactClock from './ExactClock.vue';
import PlacePicker from './PlacePicker.vue';
import TimeFields from './TimeFields.vue';
import { birthDateStatus, readBirthDate } from './birthDate';
import { choiceOfHour, findChoice, readClock } from './birthTime';
import { parseLongitude } from './longitude';
import { useTypingPause } from './useTypingPause';

export type BirthFormField =
  | 'calendar'
  | 'date'
  | 'shichen'
  | 'time'
  | 'zi_part'
  | 'occurrence'
  | 'place'
  | 'gender'
  | OptionsField;

type BaziChartRequest = components['schemas']['BaziChartRequest'];
type AmbiguousTimeCandidate = components['schemas']['AmbiguousTimeCandidate'];

/** 收在對照選項裡的欄位。 */
const OPTIONS_FIELDS: readonly OptionsField[] = ['longitude', 'calendar_settings', 'bazi_settings'];

const props = withDefaults(
  defineProps<{
    submitting?: boolean;
    fieldErrors?: Partial<Record<BirthFormField, string>>;
    ambiguousCandidates?: readonly AmbiguousTimeCandidate[];
    timezones?: readonly string[] | undefined;
  }>(),
  {
    submitting: false,
    fieldErrors: () => ({}),
    ambiguousCandidates: () => [],
    timezones: undefined,
  },
);

const emit = defineEmits<{ submit: [payload: BaziChartRequest] }>();

const chart = useChartStore();

const calendar = ref<'gregorian' | 'lunar'>('gregorian');
const dateText = ref('');
const isLeapMonth = ref(false);
const hasLeftDate = ref(false);

const shichen = ref('');
/** 選填的幾點幾分（`HH:MM`）；填了就以它為準。 */
const clockText = ref('');

const placeQuery = ref('');
const place = ref<Place | null>(null);
const longitudeText = ref('');
const gender = ref<'' | 'male' | 'female'>('');

const occurrence = ref<'' | 'first' | 'second'>('');
/** 重複時刻的兩個選項；排盤成功後仍保留，只在出生資料與收到時相同才顯示。 */
const candidates = ref<readonly AmbiguousTimeCandidate[]>([]);
const candidatesKey = ref<string | null>(null);
/** 上次送出的出生資料；還沒送出過時為 null。 */
const submittedKey = ref<string | null>(null);

const localErrors = reactive<Partial<Record<BirthFormField, string>>>({});

const exactClock = useTemplateRef<InstanceType<typeof ExactClock>>('exactClock');
const placePicker = useTemplateRef<InstanceType<typeof PlacePicker>>('placePicker');
const comparisonOptions = useTemplateRef<InstanceType<typeof ComparisonOptions>>('options');

const cities = computed(() =>
  timezoneOptions(props.timezones ?? Intl.supportedValuesOf('timeZone')),
);

const date = computed(() => {
  const reading = readBirthDate(dateText.value);
  return reading && { year: reading.year, month: reading.month, day: reading.day };
});
const clock = computed(() => readClock(clockText.value));
const time = computed<BirthData['time'] | null>(() =>
  clock.value
    ? { precision: 'minute', ...clock.value }
    : (findChoice(shichen.value)?.input ?? null),
);
const longitude = computed(() => parseLongitude(longitudeText.value));
const isSolarChosen = computed(() => chart.formSettings.true_solar_time || chart.isSolarPending);

const hasDatePaused = useTypingPause(() => [dateText.value, calendar.value, isLeapMonth.value]);
const dateReading = computed(() =>
  birthDateStatus(
    dateText.value,
    { hasPaused: hasDatePaused.value, hasLeft: hasLeftDate.value },
    { isLunar: calendar.value === 'lunar', isLeapMonth: isLeapMonth.value },
  ),
);

/** 以讀出來的值代表出生資料；只改寫法而值相同，不算改過（ui-easy-input §3）。 */
const birthKey = computed(() =>
  JSON.stringify([calendar.value, date.value, isLeapMonth.value, time.value, place.value?.id]),
);
const isBirthDataChanged = computed(
  () => submittedKey.value !== null && submittedKey.value !== birthKey.value,
);
const shownCandidates = computed(() =>
  candidatesKey.value === birthKey.value ? candidates.value : [],
);

/** 表單目前的出生資料；還沒填完時為 null。 */
const birth = computed<BirthData | null>(() => {
  if (!date.value || !time.value || !place.value || gender.value === '') return null;
  const isLunar = calendar.value === 'lunar';
  const isRepeatedTime = shownCandidates.value.length > 0;
  return {
    calendar: calendar.value,
    gregorian_date: isLunar ? null : date.value,
    lunar_date: isLunar ? { ...date.value, is_leap_month: isLeapMonth.value } : null,
    time: time.value,
    timezone: place.value.timezone,
    occurrence: isRepeatedTime && occurrence.value !== '' ? occurrence.value : null,
    date_uncertain: false,
    gender: gender.value,
  };
});

/** 還沒打完而不顯示的日期，也不用來判斷哪一題不用選。 */
const facts = computed(() => ({
  calendar: calendar.value,
  month: dateReading.value.isRead ? (date.value?.month ?? null) : null,
  time: time.value,
}));

watch(calendar, (value) => {
  if (value === 'gregorian') isLeapMonth.value = false;
});

watch(dateText, () => {
  hasLeftDate.value = false;
  delete localErrors.date;
});

watch(clock, (value) => {
  if (value) shichen.value = choiceOfHour(value.hour);
});

watch(shichen, () => {
  delete localErrors.shichen;
});

watch(clockText, () => {
  delete localErrors.time;
});

watch(placeQuery, () => {
  delete localErrors.place;
});

watch([longitudeText, isSolarChosen], () => {
  delete localErrors.longitude;
});

watch(
  () => props.ambiguousCandidates,
  (received) => {
    if (received.length === 0) return;
    candidates.value = received;
    candidatesKey.value = submittedKey.value ?? birthKey.value;
  },
  { immediate: true },
);

// 只看哪些欄位有錯：說明文字會隨表單內容改變，那時不能把焦點從使用者手上移走。
watch(
  () => Object.keys(props.fieldErrors).join(),
  () => revealErrors(props.fieldErrors),
);

function errorOf(field: BirthFormField): string | undefined {
  return localErrors[field] ?? props.fieldErrors[field];
}

const genderError = computed(() => errorOf('gender'));
const occurrenceError = computed(() => errorOf('occurrence'));
const timeError = computed(
  () =>
    errorOf('shichen') ?? errorOf('zi_part') ?? (clock.value ? undefined : props.fieldErrors.time),
);
const clockError = computed(
  () => localErrors.time ?? (clock.value ? props.fieldErrors.time : undefined),
);
const optionsErrors = computed(() => ({
  longitude: errorOf('longitude'),
  calendar_settings: errorOf('calendar_settings'),
  bazi_settings: errorOf('bazi_settings'),
}));

/** 改選時辰就清掉幾點幾分，包括沒填完的部分。 */
function chooseShichen(value: string): void {
  shichen.value = value;
  clockText.value = '';
  exactClock.value?.clear();
  delete localErrors.time;
}

function setLongitude(value: number | null): void {
  longitudeText.value = value === null ? '' : String(value);
  // 換地點不算填好經度，改由使用者按「排出八字」時換算。
  if (value !== null && chart.isAwaitingLongitude) void chart.chooseSolarTime(null, null);
}

/** 選了地點就帶入它的代表經度，城市則清空；取消時只清掉仍是由它帶入的值。 */
function onPlaceChange(next: Place | null, previous: Place | null): void {
  delete localErrors.place;
  place.value = next;
  if (next) setLongitude(next.longitude);
  else if (previous && longitude.value === previous.longitude) setLongitude(null);
}

/** 選回同一個地點：只補空白的經度，使用者改過的不動。 */
function onPlaceRestore(restored: Place): void {
  delete localErrors.place;
  place.value = restored;
  if (longitudeText.value.trim() === '') setLongitude(restored.longitude);
}

/** 錯誤在收起的地方時，展開並把焦點移到那一欄；兩處都有時，焦點只移到前面的幾點幾分（契約 §6.4）。 */
function revealErrors(errors: Partial<Record<BirthFormField, string>>): void {
  const optionsField = OPTIONS_FIELDS.find((name) => errors[name] && optionsErrors.value[name]);
  if (errors.time && clockError.value) {
    if (optionsField) comparisonOptions.value?.expand(optionsField);
    void exactClock.value?.reveal();
  } else if (optionsField) {
    void comparisonOptions.value?.reveal(optionsField);
  }
}

function candidateLabel(candidate: AmbiguousTimeCandidate): string {
  const order = candidate.occurrence === 'first' ? '較早一次' : '較晚一次';
  const clock = candidate.is_dst ? '夏令時間' : '標準時間';
  return `${order}（UTC${candidate.utc_offset}，${clock}）`;
}

function placeError(): string {
  const matchCount =
    placeQuery.value.trim() === '' ? 0 : searchBirthPlaces(placeQuery.value, cities.value).length;
  return matchCount > 0 ? `有 ${matchCount} 個符合的地點，請從清單選一個。` : '請選擇出生地。';
}

function longitudeError(): string | null {
  if (longitude.value !== null) return null;
  if (longitudeText.value.trim() !== '') return '請輸入有效的數值經度。';
  // 沒有幾點幾分時，後端不換算太陽時間，用不到經度。
  return isSolarChosen.value && clock.value ? '請填經度。' : null;
}

/** 離開經度欄時，讀不懂的內容不等送出就說明。 */
function showLongitudeError(): void {
  const problem = longitudeError();
  if (problem) localErrors.longitude = problem;
}

/** 一次列出所有要補的欄位；日期、時刻是否成立由後端判定。 */
function findErrors(): Partial<Record<BirthFormField, string>> {
  const errors: Partial<Record<BirthFormField, string>> = {};
  if (!date.value) errors.date = '請填寫生日，例如 19880425 或 77/4/25。';
  if (exactClock.value?.isIncomplete()) {
    errors.time = '幾點幾分還沒填完，請把上午或下午、時、分都填好，或清空。';
  } else if (!time.value) {
    errors.shichen = '請選擇出生時間；不清楚就選「不知道」。';
  }
  if (!place.value) errors.place = placeError();
  if (gender.value === '') errors.gender = '請選擇性別（必填，只用來決定大運順逆）。';
  const longitudeProblem = longitudeError();
  if (longitudeProblem) errors.longitude = longitudeProblem;
  return errors;
}

function onSubmit(): void {
  hasLeftDate.value = true;
  placePicker.value?.settle();

  const errors = findErrors();
  for (const field of Object.keys(localErrors) as BirthFormField[]) delete localErrors[field];
  Object.assign(localErrors, errors);
  if (!birth.value || Object.keys(errors).length > 0) {
    revealErrors(errors);
    return;
  }

  const birthData = birth.value;
  if (birthData.occurrence === null) occurrence.value = '';
  submittedKey.value = birthKey.value;
  chart.adoptPendingSolarTime();
  emit('submit', {
    ...birthData,
    longitude: longitude.value,
    ...toRequestSettings(chart.formSettings),
  });
}

/** 供頁面判斷上次送出的錯誤要在欄位上修正，還是表單已經改好、只差送出。 */
defineExpose({ longitude, isBirthDataChanged });
</script>

<template>
  <form
    class="birth"
    novalidate
    autocomplete="off"
    aria-labelledby="birth-form-title"
    @submit.prevent="onSubmit"
  >
    <!-- 表單層的 autocomplete 涵蓋每個欄位，單選與選單也不讓瀏覽器保存（FR-069）。 -->
    <h2 id="birth-form-title">出生資料</h2>

    <DateFields
      v-model:calendar="calendar"
      v-model:text="dateText"
      v-model:is-leap-month="isLeapMonth"
      :reading="dateReading"
      :has-paused="hasDatePaused"
      :error="errorOf('date')"
      :disabled="props.submitting"
      @leave="hasLeftDate = true"
    />

    <TimeFields
      :shichen="shichen"
      :error="timeError"
      :disabled="props.submitting"
      @update:shichen="chooseShichen"
    >
      <ExactClock
        ref="exactClock"
        v-model="clockText"
        :error="clockError"
        :disabled="props.submitting"
        @settled="delete localErrors.time"
      />

      <fieldset
        v-if="shownCandidates.length > 0"
        class="occurrence"
        data-field="occurrence"
        :aria-invalid="occurrenceError ? 'true' : undefined"
        :aria-describedby="occurrenceError ? 'birth-occurrence-error' : undefined"
      >
        <legend>這個時刻當天出現兩次，是哪一次？</legend>
        <label v-for="candidate in shownCandidates" :key="candidate.occurrence" class="check">
          <input
            v-model="occurrence"
            type="radio"
            name="occurrence"
            :value="candidate.occurrence"
            :disabled="props.submitting"
          />
          <span>{{ candidateLabel(candidate) }}</span>
        </label>
        <p v-if="occurrenceError" id="birth-occurrence-error" class="field-error" role="alert">
          {{ occurrenceError }}
        </p>
      </fieldset>
      <p v-else-if="occurrenceError" id="birth-occurrence-error" class="field-error" role="alert">
        {{ occurrenceError }}
      </p>
    </TimeFields>

    <PlacePicker
      ref="placePicker"
      v-model:query="placeQuery"
      :cities="cities"
      :error="errorOf('place')"
      :disabled="props.submitting"
      @change="onPlaceChange"
      @restore="onPlaceRestore"
      @ambiguous="localErrors.place = placeError()"
    />

    <fieldset
      class="field-group"
      data-field-group="gender"
      data-field="gender"
      :aria-invalid="genderError ? 'true' : undefined"
      :aria-describedby="genderError ? 'birth-gender-why birth-gender-error' : 'birth-gender-why'"
    >
      <legend>性別</legend>
      <div class="seg">
        <label>
          <input
            v-model="gender"
            type="radio"
            name="gender"
            value="male"
            :disabled="props.submitting"
          />
          男
        </label>
        <label>
          <input
            v-model="gender"
            type="radio"
            name="gender"
            value="female"
            :disabled="props.submitting"
          />
          女
        </label>
      </div>
      <small id="birth-gender-why" class="why">只用來決定大運順逆。</small>
      <p v-if="genderError" id="birth-gender-error" class="field-error" role="alert">
        {{ genderError }}
      </p>
    </fieldset>

    <button class="action" type="submit" :disabled="props.submitting">
      {{ props.submitting ? '排盤中…' : '排出八字' }}
    </button>

    <ComparisonOptions
      ref="options"
      v-model:longitude-text="longitudeText"
      :birth="birth"
      :facts="facts"
      :place="place"
      :errors="optionsErrors"
      @invalid-longitude="showLongitudeError"
    />

    <p class="privacy">出生資料僅用於本次排盤計算，不會被保存、記錄或寫入網址。</p>
  </form>
</template>

<style scoped>
.birth :deep(.field-group),
.occurrence {
  display: flex;
  flex-direction: column;
  gap: 8px;
  /* fieldset 預設不窄於內容。 */
  min-width: 0;
  margin: 0;
  padding: 0;
  border: 0;
}

.birth :deep(.field-group > legend) {
  margin-bottom: 8px;
  padding: 0;
  font: 600 16px var(--serif);
  letter-spacing: 0.08em;
  color: var(--heading);
}

.occurrence legend {
  margin-bottom: 4px;
  padding: 0;
  font-size: 14px;
  font-weight: 600;
  color: var(--ink);
}

.birth .field-error {
  margin: 4px 0 0;
}
</style>
