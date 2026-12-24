<script setup lang="ts">
/**
 * 出生資料表單（tasks T113、T208、T217；FR-056、FR-057、FR-067、FR-069；US9 #1～#5；
 * contracts/ui-simplified-page.md §1）：平常只看得到生日、出生時間、出生地、性別四組，其餘收在
 * 「專業設定」。只檢查有沒有填完整，日期、時刻是否成立由後端判定。
 * 設定存在 chart store，改動由 `applySettings` 送出；其他欄位按送出才生效。
 */
import { computed, nextTick, reactive, ref, watch } from 'vue';
import type { components } from '../../api/schema.gen';
import { searchPlaces, type Place } from '../../data/places';
import { findTimezone, searchTimezones, timezoneOptions } from '../../labels';
import { toRequestSettings, useChartStore } from '../../stores/chart';
import AdvancedSettings, { type AdvancedSettingsValue } from './AdvancedSettings.vue';
import PlacePicker from './PlacePicker.vue';
import SearchCombobox from './SearchCombobox.vue';
import TimeFields from './TimeFields.vue';
import { parseClockTime, parseShichen } from './birthTime';

export type BirthFormField =
  | 'calendar'
  | 'date'
  | 'time'
  | 'shichen'
  | 'zi_part'
  | 'occurrence'
  | 'place'
  | 'gender'
  | 'timezone'
  | 'longitude'
  | 'calendar_settings'
  | 'bazi_settings';

type BaziChartRequest = components['schemas']['BaziChartRequest'];
type AmbiguousTimeCandidate = components['schemas']['AmbiguousTimeCandidate'];
type TimeInput = components['schemas']['TimeInput'];

/** 民國 n 年是西元 n + 1911 年；189 年是支援範圍的最後一年（2100）。 */
const ROC_YEAR_OFFSET = 1911;
const LAST_ROC_YEAR = 189;

/** 專業設定內可能出錯的欄位，與出錯時移到的控制項。 */
const PRO_SETTINGS_CONTROLS: Partial<Record<BirthFormField, string>> = {
  timezone: 'birth-timezone',
  longitude: 'birth-longitude',
  calendar_settings: 'calendar-year-boundary',
  bazi_settings: 'bazi-hidden-stem-order',
};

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
const yearText = ref('');
const monthText = ref('');
const dayText = ref('');
const isLeapMonth = ref(false);

const timeText = ref('');
const isTimeUnsure = ref(false);
const shichen = ref('');
const occurrence = ref<'' | 'first' | 'second'>('');
/** 重複時刻的兩個選項；排盤成功後仍保留，直到日期、時間、出生地或時區改動。 */
const candidates = ref<readonly AmbiguousTimeCandidate[]>([]);
/** 送出後又改過日期、時間、出生地或時區時，收到的選項屬於舊資料，不採用。 */
const birthDataState = ref<'never-submitted' | 'submitted' | 'changed-since'>('never-submitted');
const isBirthDataChanged = computed(() => birthDataState.value === 'changed-since');

const placeQuery = ref('');
const timezoneQuery = ref('');
const longitudeText = ref('');
const gender = ref<'' | 'male' | 'female'>('');

const isProSettingsOpen = ref(false);

const localErrors = reactive<Partial<Record<BirthFormField, string>>>({});

const allTimezones = computed(() =>
  timezoneOptions(props.timezones ?? Intl.supportedValuesOf('timeZone')),
);
const timezoneChoices = computed(() =>
  searchTimezones(allTimezones.value, timezoneQuery.value).map(({ zone, label }) => ({
    key: zone,
    label,
  })),
);
/** 完整輸入中文地名或 IANA 名稱才算選定；沒有選定時為空字串。 */
const timezone = computed(() => findTimezone(allTimezones.value, timezoneQuery.value)?.zone ?? '');

const longitude = computed(() => parseLongitude(longitudeText.value));

const rocYear = computed(() => {
  const year = parseStrictInteger(yearText.value);
  const isRocYear = year !== null && year >= 1 && year <= LAST_ROC_YEAR;
  return calendar.value === 'gregorian' && isRocYear ? year : null;
});

const advancedSettings = computed<AdvancedSettingsValue>(() => ({
  ...chart.formSettings.calendar_settings,
  ...chart.formSettings.bazi_settings,
}));

watch(calendar, (value) => {
  if (value === 'gregorian') isLeapMonth.value = false;
});

watch(isTimeUnsure, () => {
  delete localErrors.time;
  delete localErrors.shichen;
});

watch(
  () => props.ambiguousCandidates,
  (received) => {
    if (received.length > 0 && !isBirthDataChanged.value) candidates.value = received;
  },
  { immediate: true },
);

watch(
  [calendar, yearText, monthText, dayText, isLeapMonth, timeText, isTimeUnsure, shichen, timezone],
  onBirthDataChange,
);

watch(placeQuery, () => {
  delete localErrors.place;
});

// 只看哪些欄位有錯：說明文字會隨表單內容改變，那時不能把焦點從使用者手上移走。
watch(
  () => Object.keys(props.fieldErrors).join(),
  () => void revealProSettingsError(props.fieldErrors),
);

function onBirthDataChange(): void {
  if (birthDataState.value === 'submitted') birthDataState.value = 'changed-since';
  candidates.value = [];
  occurrence.value = '';
}

function errorOf(field: BirthFormField): string | undefined {
  return localErrors[field] ?? props.fieldErrors[field];
}

const dateError = computed(() => errorOf('date'));
const genderError = computed(() => errorOf('gender'));
const occurrenceError = computed(() => errorOf('occurrence'));
const timezoneError = computed(() => errorOf('timezone'));
const longitudeError = computed(() => errorOf('longitude'));

/** 中文輸入法的全形數字、負號與小數點換成半形。 */
function toHalfWidth(raw: string): string {
  return raw.replace(/[０-９－．]/g, (char) => String.fromCharCode(char.charCodeAt(0) - 0xfee0));
}

function parseStrictInteger(raw: string): number | null {
  const trimmed = toHalfWidth(raw).trim();
  const parsed = Number(trimmed);
  return /^-?\d+$/.test(trimmed) && Number.isSafeInteger(parsed) ? parsed : null;
}

/** 空白或不是數值時為 null。 */
function parseLongitude(raw: string): number | null {
  const text = toHalfWidth(raw).trim();
  const parsed = Number(text);
  return text !== '' && Number.isFinite(parsed) ? parsed : null;
}

/** 選了地點就帶入它的時區與經度；取消時只清掉仍是由它帶入的值。 */
function onPlaceChange(place: Place | null, previous: Place | null): void {
  delete localErrors.place;
  if (place?.id !== previous?.id) onBirthDataChange();
  if (place) {
    selectTimezone(place.timezone);
    longitudeText.value = String(place.longitude);
    delete localErrors.longitude;
  } else if (previous) {
    if (timezone.value === previous.timezone) timezoneQuery.value = '';
    if (longitude.value === previous.longitude) longitudeText.value = '';
  }
}

/** 選回同一個地點：只補空白的欄位，使用者改過的時區與經度不動。 */
function onPlaceRestore(place: Place): void {
  delete localErrors.place;
  onBirthDataChange();
  if (timezoneQuery.value.trim() === '') selectTimezone(place.timezone);
  if (longitudeText.value.trim() === '') {
    longitudeText.value = String(place.longitude);
    delete localErrors.longitude;
  }
}

function convertRocYear(year: number): void {
  yearText.value = String(year + ROC_YEAR_OFFSET);
  // 按鈕隨提示一起消失，焦點移回年份欄。
  document.getElementById('birth-year')?.focus();
}

function selectTimezone(zone: string): void {
  timezoneQuery.value = findTimezone(allTimezones.value, zone)?.label ?? zone;
  delete localErrors.timezone;
}

function onTimezoneInput(text: string): void {
  timezoneQuery.value = text;
  delete localErrors.timezone;
}

function onAdvancedSettings(value: AdvancedSettingsValue): void {
  const { year_boundary, late_zi_day, late_zi_hour_stem_basis, ...bazi_settings } = value;
  const calendar_settings = { year_boundary, late_zi_day, late_zi_hour_stem_basis };
  void chart.applySettings({ calendar_settings, bazi_settings });
}

function onTrueSolarTime(event: Event): void {
  const isOn = (event.target as HTMLInputElement).checked;
  void chart.applySettings({ true_solar_time: isOn });
}

function onProSettingsToggle(event: Event): void {
  isProSettingsOpen.value = (event.target as HTMLDetailsElement).open;
}

async function openProSettings(controlId: string): Promise<void> {
  isProSettingsOpen.value = true;
  await nextTick();
  document.getElementById(controlId)?.focus();
}

/** 錯誤在收起的專業設定裡時，展開並把焦點移到那一欄。 */
async function revealProSettingsError(
  errors: Partial<Record<BirthFormField, string>>,
): Promise<void> {
  const fields = Object.keys(PRO_SETTINGS_CONTROLS) as BirthFormField[];
  const controlId = fields.filter((field) => errors[field]).map((f) => PRO_SETTINGS_CONTROLS[f])[0];
  if (controlId) await openProSettings(controlId);
}

function candidateLabel(candidate: AmbiguousTimeCandidate): string {
  const order = candidate.occurrence === 'first' ? '較早一次' : '較晚一次';
  const clock = candidate.is_dst ? '夏令時間' : '標準時間';
  return `${order}（UTC${candidate.utc_offset}，${clock}）`;
}

function readDate(): { year: number; month: number; day: number } | null {
  const year = parseStrictInteger(yearText.value);
  const month = parseStrictInteger(monthText.value);
  const day = parseStrictInteger(dayText.value);
  if (year !== null && month !== null && day !== null) return { year, month, day };
  localErrors.date = '請以整數填寫完整的出生年、月、日。';
  return null;
}

function readTime(): TimeInput | null {
  if (isTimeUnsure.value) {
    const time = parseShichen(shichen.value);
    if (!time) localErrors.shichen = '請選擇出生時辰。';
    return time;
  }
  const time = parseClockTime(timeText.value);
  if (!time) localErrors.time = '請填寫完整的出生時間（時與分）。';
  return time;
}

function placeError(): string {
  const matchCount = placeQuery.value.trim() === '' ? 0 : searchPlaces(placeQuery.value).length;
  return matchCount > 0
    ? `有 ${matchCount} 個符合的縣市，請從清單選一個。`
    : '請選擇出生地。找不到時，可在專業設定直接選時區。';
}

function readTimezone(): string | null {
  if (timezone.value !== '') return timezone.value;
  if (timezoneQuery.value.trim() === '') {
    localErrors.place = placeError();
  } else {
    localErrors.timezone = '請從清單中選擇出生地時區，例如「台北（台灣）」。';
  }
  return null;
}

function isLongitudeValid(): boolean {
  if (longitude.value !== null) return true;
  if (longitudeText.value.trim() !== '') {
    localErrors.longitude = '請輸入有效的數值經度。';
  } else if (chart.formSettings.true_solar_time) {
    localErrors.longitude = '啟用真太陽時校正時，請填寫出生地經度。';
  }
  return localErrors.longitude === undefined;
}

function readGender(): 'male' | 'female' | null {
  if (gender.value !== '') return gender.value;
  localErrors.gender = '請選擇性別（必填，只用來決定大運順逆）。';
  return null;
}

function onSubmit(): void {
  for (const field of Object.keys(localErrors) as BirthFormField[]) delete localErrors[field];

  // 先全部檢查過再決定送不送，一次列出所有要補的欄位。
  const date = readDate();
  const time = readTime();
  const zone = readTimezone();
  const hasValidLongitude = isLongitudeValid();
  const chosenGender = readGender();
  if (!date || !time || !zone || !hasValidLongitude || !chosenGender) {
    void revealProSettingsError(localErrors);
    return;
  }

  birthDataState.value = 'submitted';
  const isLunar = calendar.value === 'lunar';
  emit('submit', {
    calendar: calendar.value,
    gregorian_date: isLunar ? null : date,
    lunar_date: isLunar ? { ...date, is_leap_month: isLeapMonth.value } : null,
    time,
    timezone: zone,
    occurrence: occurrence.value === '' ? null : occurrence.value,
    longitude: longitude.value,
    date_uncertain: false,
    gender: chosenGender,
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
    <!-- 表單層的 autocomplete 涵蓋每個欄位，單選與時間欄也不讓瀏覽器保存（FR-069）。 -->
    <h2 id="birth-form-title">出生資料</h2>

    <fieldset
      class="field-group"
      data-field-group="birthday"
      data-field="date"
      :aria-invalid="dateError ? 'true' : undefined"
      :aria-describedby="dateError ? 'birth-date-error' : undefined"
    >
      <legend>生日</legend>
      <div class="seg" role="radiogroup" aria-label="曆法" data-field="calendar">
        <label>
          <input
            v-model="calendar"
            type="radio"
            name="calendar"
            value="gregorian"
            :disabled="props.submitting"
          />
          國曆
        </label>
        <label>
          <input
            v-model="calendar"
            type="radio"
            name="calendar"
            value="lunar"
            :disabled="props.submitting"
          />
          農曆
        </label>
      </div>

      <div class="date-parts">
        <div class="field">
          <label for="birth-year">{{ calendar === 'lunar' ? '農曆年' : '西元年' }}</label>
          <input
            id="birth-year"
            v-model="yearText"
            type="text"
            inputmode="numeric"
            autocomplete="off"
            placeholder="例如 1990"
            :disabled="props.submitting"
            :aria-invalid="dateError ? 'true' : undefined"
            :aria-describedby="dateError ? 'birth-date-error' : undefined"
          />
        </div>
        <div class="field">
          <label for="birth-month">月</label>
          <input
            id="birth-month"
            v-model="monthText"
            type="text"
            inputmode="numeric"
            autocomplete="off"
            placeholder="1–12"
            :disabled="props.submitting"
            :aria-invalid="dateError ? 'true' : undefined"
            :aria-describedby="dateError ? 'birth-date-error' : undefined"
          />
        </div>
        <div class="field">
          <label for="birth-day">日</label>
          <input
            id="birth-day"
            v-model="dayText"
            type="text"
            inputmode="numeric"
            autocomplete="off"
            placeholder="1–31"
            :disabled="props.submitting"
            :aria-invalid="dateError ? 'true' : undefined"
            :aria-describedby="dateError ? 'birth-date-error' : undefined"
          />
        </div>
      </div>

      <div v-if="rocYear !== null" class="roc-hint" data-testid="roc-year-hint">
        <small>民國 {{ rocYear }} 年是西元 {{ rocYear + ROC_YEAR_OFFSET }} 年。</small>
        <button type="button" class="text-button" @click="convertRocYear(rocYear)">
          改成 {{ rocYear + ROC_YEAR_OFFSET }}
        </button>
      </div>

      <label v-if="calendar === 'lunar'" class="check" for="birth-leap-month">
        <input
          id="birth-leap-month"
          v-model="isLeapMonth"
          type="checkbox"
          :disabled="props.submitting"
        />
        <span>閏月</span>
      </label>

      <p v-if="dateError" id="birth-date-error" class="field-error" role="alert">
        {{ dateError }}
      </p>
    </fieldset>

    <TimeFields
      v-model:time-text="timeText"
      v-model:is-unsure="isTimeUnsure"
      v-model:shichen="shichen"
      :time-error="errorOf('time')"
      :shichen-error="errorOf('shichen') ?? errorOf('zi_part')"
      :disabled="props.submitting"
    >
      <fieldset
        v-if="candidates.length > 0"
        class="occurrence"
        data-field="occurrence"
        :aria-invalid="occurrenceError ? 'true' : undefined"
        :aria-describedby="occurrenceError ? 'birth-occurrence-error' : undefined"
      >
        <legend>這個時刻當天出現兩次，是哪一次？</legend>
        <label v-for="candidate in candidates" :key="candidate.occurrence" class="check">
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
      v-model:query="placeQuery"
      :timezone="timezone"
      :longitude="longitude"
      :error="errorOf('place')"
      :disabled="props.submitting"
      @change="onPlaceChange"
      @restore="onPlaceRestore"
      @open-settings="openProSettings('birth-timezone')"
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

    <details
      class="pro-settings"
      data-testid="pro-settings"
      :open="isProSettingsOpen"
      @toggle="onProSettingsToggle"
    >
      <summary>專業設定（一般不用改）</summary>
      <div class="pro-settings__body">
        <div class="field" data-field="timezone">
          <label for="birth-timezone">出生地時區</label>
          <SearchCombobox
            id="birth-timezone"
            :model-value="timezoneQuery"
            list-label="出生地時區清單"
            placeholder="搜尋城市或國家，例如 台北"
            empty-text="找不到符合的城市或國家"
            :options="timezoneChoices"
            :selected-key="timezone"
            :invalid="Boolean(timezoneError)"
            :described-by="
              timezoneError ? 'birth-timezone-hint birth-timezone-error' : 'birth-timezone-hint'
            "
            :disabled="props.submitting"
            @update:model-value="onTimezoneInput"
            @select="selectTimezone"
          />
          <small id="birth-timezone-hint">找不到出生地時，請選同一國家、時區相同的城市。</small>
          <p v-if="timezoneError" id="birth-timezone-error" class="field-error" role="alert">
            {{ timezoneError }}
          </p>
        </div>

        <div class="field" data-field="longitude">
          <label for="birth-longitude">出生地經度（選填）</label>
          <input
            id="birth-longitude"
            v-model="longitudeText"
            type="text"
            inputmode="decimal"
            autocomplete="off"
            placeholder="例如 121.5（東經為正、西經為負）"
            :disabled="props.submitting"
            :aria-invalid="longitudeError ? 'true' : undefined"
            :aria-describedby="
              longitudeError ? 'birth-longitude-hint birth-longitude-error' : 'birth-longitude-hint'
            "
          />
          <small id="birth-longitude-hint">
            範圍 −180 至 180；啟用真太陽時校正時為必填。縣市代表經度取自 GeoNames（CC BY 4.0）
          </small>
          <p v-if="longitudeError" id="birth-longitude-error" class="field-error" role="alert">
            {{ longitudeError }}
          </p>
        </div>

        <div class="field">
          <label class="switch-row" for="birth-true-solar-time">
            <input
              id="birth-true-solar-time"
              type="checkbox"
              role="switch"
              :checked="chart.formSettings.true_solar_time"
              :aria-checked="chart.formSettings.true_solar_time ? 'true' : 'false'"
              aria-describedby="birth-tst-hint"
              @change="onTrueSolarTime"
            />
            <span>啟用真太陽時校正</span>
          </label>
          <small id="birth-tst-hint">依出生地經度與均時差校正出生時刻。</small>
        </div>

        <AdvancedSettings
          :model-value="advancedSettings"
          :error="errorOf('calendar_settings') ?? errorOf('bazi_settings')"
          @update:model-value="onAdvancedSettings"
        />
      </div>
    </details>

    <button class="action" type="submit" :disabled="props.submitting">
      {{ props.submitting ? '排盤中…' : '排出八字' }}
    </button>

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

.date-parts {
  display: grid;
  grid-template-columns: 1.4fr 1fr 1fr;
  gap: 8px;
}

.roc-hint {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 10px;
}

.roc-hint small {
  font-size: 13px;
  color: var(--body);
}

.pro-settings {
  border-top: 1px solid var(--line);
  padding-top: 10px;
}

.pro-settings summary {
  min-height: 32px;
  cursor: pointer;
  font-size: 14px;
  color: var(--muted);
}

.pro-settings__body {
  display: flex;
  flex-direction: column;
  gap: 16px;
  margin-top: 12px;
}

.birth .field-error {
  margin: 4px 0 0;
}
</style>
