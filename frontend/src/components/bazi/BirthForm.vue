<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue';
import type { components } from '../../api/schema.gen';
import type { SettingsChange } from '../../stores/chart';
import AdvancedSettings, { type AdvancedSettingsValue } from './AdvancedSettings.vue';

export type BirthFormField =
  | 'calendar'
  | 'date'
  | 'time'
  | 'shichen'
  | 'zi_part'
  | 'timezone'
  | 'longitude'
  | 'gender'
  | 'occurrence';

type BaziChartRequest = components['schemas']['BaziChartRequest'];
type AmbiguousTimeCandidate = components['schemas']['AmbiguousTimeCandidate'];
type TimeInput = components['schemas']['TimeInput'];

const SHICHEN_OPTIONS: readonly { branch: number; label: string }[] = [
  { branch: 0, label: '子時（23:00–01:00）' },
  { branch: 1, label: '丑時（01:00–03:00）' },
  { branch: 2, label: '寅時（03:00–05:00）' },
  { branch: 3, label: '卯時（05:00–07:00）' },
  { branch: 4, label: '辰時（07:00–09:00）' },
  { branch: 5, label: '巳時（09:00–11:00）' },
  { branch: 6, label: '午時（11:00–13:00）' },
  { branch: 7, label: '未時（13:00–15:00）' },
  { branch: 8, label: '申時（15:00–17:00）' },
  { branch: 9, label: '酉時（17:00–19:00）' },
  { branch: 10, label: '戌時（19:00–21:00）' },
  { branch: 11, label: '亥時（21:00–23:00）' },
];

function getDefaultIanaTimezones(): readonly string[] {
  if (typeof Intl !== 'undefined' && typeof Intl.supportedValuesOf === 'function') {
    return Intl.supportedValuesOf('timeZone');
  }
  return [];
}

function parseStrictInteger(raw: string): number | null {
  const trimmed = raw.trim();
  if (!/^-?\d+$/.test(trimmed)) {
    return null;
  }
  const parsed = Number.parseInt(trimmed, 10);
  return Number.isSafeInteger(parsed) ? parsed : null;
}

function parseTimeText(raw: string): { hour: number; minute: number } | null {
  const match = /^(\d{2}):(\d{2})$/.exec(raw.trim());
  if (!match) {
    return null;
  }
  const hour = Number.parseInt(match[1] ?? '', 10);
  const minute = Number.parseInt(match[2] ?? '', 10);
  if (hour < 0 || hour > 23 || minute < 0 || minute > 59) {
    return null;
  }
  return { hour, minute };
}

function joinIds(ids: readonly (string | undefined)[]): string | undefined {
  const filtered = ids.filter((id): id is string => Boolean(id));
  return filtered.length > 0 ? filtered.join(' ') : undefined;
}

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

const emit = defineEmits<{
  submit: [payload: BaziChartRequest];
  /** 切換任一流派設定；已有命盤時由頁面以新設定重新排盤（FR-063）。 */
  'settings-change': [change: SettingsChange];
}>();

const calendar = ref<'gregorian' | 'lunar'>('gregorian');
const yearText = ref('');
const monthText = ref('');
const dayText = ref('');
const isLeapMonth = ref(false);

const timePrecision = ref<'minute' | 'shichen' | 'unknown'>('minute');
const timeText = ref('');
const shichenBranch = ref('');
const ziPart = ref<'' | 'early' | 'late'>('');

const timezoneQuery = ref('');
const selectedTimezone = ref('');
const tzOpen = ref(false);
const activeTzIndex = ref(-1);

const longitudeText = ref('');
const trueSolarTime = ref(false);
const gender = ref<'' | 'male' | 'female'>('');
const occurrence = ref<'' | 'first' | 'second'>('');

const advancedSettings = ref<AdvancedSettingsValue>({
  year_boundary: null,
  late_zi_day: null,
  late_zi_hour_stem_basis: null,
  earth_growth: null,
  yangren_method: null,
  hidden_stem_order: null,
  shensha_self_seat: null,
  sanhe_shensha_basis: null,
  wu_wei_combination: null,
  qiyun_conversion: null,
  qiyun_display: null,
  shensha_set: 'core',
  xuetang_method: null,
  tongzi_sha: 'off',
  xueren_method: null,
  tiande_zhongyue: null,
});

const localErrors = reactive<Partial<Record<BirthFormField, string>>>({});

const allTimezones = computed<readonly string[]>(() =>
  props.timezones ? props.timezones : getDefaultIanaTimezones(),
);

const filteredTimezones = computed<readonly string[]>(() => {
  const query = timezoneQuery.value.trim().toLowerCase();
  if (query === '') {
    return allTimezones.value;
  }
  return allTimezones.value.filter((tz) => tz.toLowerCase().includes(query));
});

const activeTzOptionId = computed<string | undefined>(() => {
  if (!tzOpen.value || activeTzIndex.value < 0) {
    return undefined;
  }
  return tzOptionId(activeTzIndex.value);
});

const hasAmbiguousCandidates = computed<boolean>(() =>
  Boolean(props.ambiguousCandidates && props.ambiguousCandidates.length > 0),
);

watch([advancedSettings, trueSolarTime], () => {
  emit('settings-change', {
    ...ruleSettings(),
    // 經度只在採用真太陽時才有作用；還沒填好時送 null，由後端回報需要經度。
    ...(trueSolarTime.value ? { longitude: parseLongitude(longitudeText.value) } : {}),
  });
});

watch(shichenBranch, (branch) => {
  if (branch !== '0') {
    ziPart.value = '';
    delete localErrors.zi_part;
  }
});

watch(timePrecision, () => {
  delete localErrors.time;
  delete localErrors.shichen;
  delete localErrors.zi_part;
});

watch(calendar, (value) => {
  if (value === 'gregorian') {
    isLeapMonth.value = false;
  }
});

watch(
  () => props.ambiguousCandidates,
  (candidates) => {
    if (!candidates || candidates.length === 0) {
      occurrence.value = '';
      delete localErrors.occurrence;
    }
  },
);

function tzOptionId(index: number): string {
  return `birth-timezone-option-${index}`;
}

function resolveFieldError(field: BirthFormField): string | undefined {
  return localErrors[field] ?? props.fieldErrors?.[field];
}

const dateError = computed(() => resolveFieldError('date'));
const timeError = computed(() => resolveFieldError('time'));
const shichenError = computed(() => resolveFieldError('shichen'));
const ziPartError = computed(() => resolveFieldError('zi_part'));
const timezoneError = computed(() => resolveFieldError('timezone'));
const longitudeError = computed(() => resolveFieldError('longitude'));
const genderError = computed(() => resolveFieldError('gender'));
const occurrenceError = computed(() => resolveFieldError('occurrence'));

const timeDescribedBy = computed(() =>
  joinIds([
    timePrecision.value === 'unknown' ? 'birth-time-unknown-note' : undefined,
    timeError.value ? 'birth-time-error' : undefined,
  ]),
);

const ziPartDescribedBy = computed(() =>
  joinIds(['birth-zi-part-hint', ziPartError.value ? 'birth-zi-part-error' : undefined]),
);

const timezoneDescribedBy = computed(() =>
  joinIds(['birth-timezone-hint', timezoneError.value ? 'birth-timezone-error' : undefined]),
);

const longitudeDescribedBy = computed(() =>
  joinIds(['birth-longitude-hint', longitudeError.value ? 'birth-longitude-error' : undefined]),
);

const genderDescribedBy = computed(() =>
  joinIds(['birth-gender-why', genderError.value ? 'birth-gender-error' : undefined]),
);

function onTzFocus(): void {
  tzOpen.value = true;
}

function onTzBlur(): void {
  tzOpen.value = false;
  activeTzIndex.value = -1;
}

function onTzInput(event: Event): void {
  const value = (event.target as HTMLInputElement).value;
  timezoneQuery.value = value;
  tzOpen.value = true;
  activeTzIndex.value = -1;
  const trimmed = value.trim();
  selectedTimezone.value = allTimezones.value.includes(trimmed) ? trimmed : '';
  delete localErrors.timezone;
}

function selectTimezone(tz: string): void {
  timezoneQuery.value = tz;
  selectedTimezone.value = tz;
  tzOpen.value = false;
  activeTzIndex.value = -1;
  delete localErrors.timezone;
}

function onTzKeydown(event: KeyboardEvent): void {
  const list = filteredTimezones.value;
  if (event.key === 'ArrowDown') {
    event.preventDefault();
    tzOpen.value = true;
    if (list.length > 0) {
      activeTzIndex.value = activeTzIndex.value < list.length - 1 ? activeTzIndex.value + 1 : 0;
    }
    return;
  }
  if (event.key === 'ArrowUp') {
    event.preventDefault();
    tzOpen.value = true;
    if (list.length > 0) {
      activeTzIndex.value = activeTzIndex.value > 0 ? activeTzIndex.value - 1 : list.length - 1;
    }
    return;
  }
  if (event.key === 'Enter' && tzOpen.value) {
    event.preventDefault();
    const target = list[activeTzIndex.value >= 0 ? activeTzIndex.value : 0];
    if (target !== undefined) {
      selectTimezone(target);
    }
    return;
  }
  if (event.key === 'Escape' && tzOpen.value) {
    event.preventDefault();
    tzOpen.value = false;
    activeTzIndex.value = -1;
  }
}

function formatCandidateLabel(candidate: AmbiguousTimeCandidate): string {
  const orderLabel = candidate.occurrence === 'first' ? '較早一次' : '較晚一次';
  const dstLabel = candidate.is_dst ? '夏令時間' : '標準時間';
  return `${orderLabel}（UTC${candidate.utc_offset}，${dstLabel}）`;
}

function clearLocalErrors(): void {
  const keys = Object.keys(localErrors) as BirthFormField[];
  for (const key of keys) {
    delete localErrors[key];
  }
}

function validateAndBuildTime(): TimeInput | null {
  if (timePrecision.value === 'unknown') {
    return { precision: 'unknown' };
  }
  if (timePrecision.value === 'minute') {
    const parsed = parseTimeText(timeText.value);
    if (!parsed) {
      localErrors.time = '請填寫完整的出生時間（時與分）。';
      return null;
    }
    return { precision: 'minute', hour: parsed.hour, minute: parsed.minute };
  }
  const branch = parseStrictInteger(shichenBranch.value);
  if (branch === null || branch < 0 || branch > 11) {
    localErrors.shichen = '請選擇出生時辰。';
    return null;
  }
  if (branch === 0) {
    if (ziPart.value !== 'early' && ziPart.value !== 'late') {
      localErrors.zi_part = '子時須選擇午夜後（早子時）或午夜前（晚子時）。';
      return null;
    }
    return { precision: 'shichen', branch: 0, zi_part: ziPart.value };
  }
  return { precision: 'shichen', branch, zi_part: null };
}

/** 表單上的流派設定；還沒改過的項目送 null，由後端採預設值（FR-040）。 */
function ruleSettings(): Pick<SettingsChange, 'calendar_settings' | 'bazi_settings'> {
  const { year_boundary, late_zi_day, late_zi_hour_stem_basis, ...bazi } = advancedSettings.value;
  return {
    calendar_settings: {
      year_boundary,
      late_zi_day,
      late_zi_hour_stem_basis,
      true_solar_time: trueSolarTime.value ? 'on' : 'off',
      lunar_table_basis: null,
    },
    bazi_settings: { ...bazi, xiaoyun: null, fuyin_scope: null },
  };
}

/** 空白或不是數值時為 null。 */
function parseLongitude(raw: string): number | null {
  const parsed = Number(raw);
  return raw.trim() !== '' && Number.isFinite(parsed) ? parsed : null;
}

function validateAndBuildLongitude(): { ok: true; value: number | null } | { ok: false } {
  const raw = longitudeText.value.trim();
  if (raw === '') {
    if (trueSolarTime.value) {
      localErrors.longitude = '啟用真太陽時校正時，請填寫出生地經度。';
      return { ok: false };
    }
    return { ok: true, value: null };
  }
  const parsed = parseLongitude(raw);
  if (parsed === null) {
    localErrors.longitude = '請輸入有效的數值經度。';
    return { ok: false };
  }
  return { ok: true, value: parsed };
}

function onSubmit(): void {
  clearLocalErrors();

  const year = parseStrictInteger(yearText.value);
  const month = parseStrictInteger(monthText.value);
  const day = parseStrictInteger(dayText.value);
  if (year === null || month === null || day === null) {
    localErrors.date = '請以整數填寫完整的出生年、月、日。';
  }

  const timeInput = validateAndBuildTime();

  const trimmedTz = timezoneQuery.value.trim();
  const resolvedTz =
    selectedTimezone.value !== ''
      ? selectedTimezone.value
      : allTimezones.value.includes(trimmedTz)
        ? trimmedTz
        : '';
  if (trimmedTz === '') {
    localErrors.timezone = '請選擇出生地時區。';
  } else if (resolvedTz === '') {
    localErrors.timezone = '請從清單中選擇有效的 IANA 時區（例如 Asia/Taipei）。';
  }

  const longitudeResult = validateAndBuildLongitude();

  if (gender.value !== 'male' && gender.value !== 'female') {
    localErrors.gender = '請選擇性別（必填，只用來決定大運順逆）。';
  }

  if (
    year === null ||
    month === null ||
    day === null ||
    timeInput === null ||
    resolvedTz === '' ||
    !longitudeResult.ok ||
    (gender.value !== 'male' && gender.value !== 'female')
  ) {
    return;
  }

  const payload: BaziChartRequest = {
    calendar: calendar.value,
    gregorian_date: calendar.value === 'gregorian' ? { year, month, day } : null,
    lunar_date:
      calendar.value === 'lunar' ? { year, month, is_leap_month: isLeapMonth.value, day } : null,
    time: timeInput,
    timezone: resolvedTz,
    occurrence:
      hasAmbiguousCandidates.value &&
      (occurrence.value === 'first' || occurrence.value === 'second')
        ? occurrence.value
        : null,
    longitude: longitudeResult.value,
    date_uncertain: false,
    gender: gender.value,
    ...ruleSettings(),
  };

  emit('submit', payload);
}
</script>

<template>
  <form class="birth" novalidate aria-labelledby="birth-form-title" @submit.prevent="onSubmit">
    <h2 id="birth-form-title">出生資料</h2>

    <fieldset class="seg" data-field="calendar">
      <legend>曆法</legend>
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
    </fieldset>

    <fieldset
      class="date-group"
      data-field="date"
      :aria-invalid="dateError ? 'true' : undefined"
      :aria-describedby="dateError ? 'birth-date-error' : undefined"
    >
      <legend>{{ calendar === 'lunar' ? '出生日期（農曆）' : '出生日期（國曆）' }}</legend>
      <div class="date-parts">
        <div class="field date-year">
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

      <label v-if="calendar === 'lunar'" class="check leap-check" for="birth-leap-month">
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

    <fieldset class="seg" data-field="time-precision">
      <legend>時間精度</legend>
      <label>
        <input
          v-model="timePrecision"
          type="radio"
          name="time-precision"
          value="minute"
          :disabled="props.submitting"
        />
        精確時刻
      </label>
      <label>
        <input
          v-model="timePrecision"
          type="radio"
          name="time-precision"
          value="shichen"
          :disabled="props.submitting"
        />
        只知時辰
      </label>
      <label>
        <input
          v-model="timePrecision"
          type="radio"
          name="time-precision"
          value="unknown"
          :disabled="props.submitting"
        />
        時辰不詳
      </label>
    </fieldset>

    <div v-if="timePrecision !== 'shichen'" class="field" data-field="time">
      <label for="birth-time">出生時間</label>
      <input
        id="birth-time"
        v-model="timeText"
        type="time"
        :disabled="timePrecision === 'unknown' || props.submitting"
        :aria-invalid="timeError ? 'true' : undefined"
        :aria-describedby="timeDescribedBy"
      />
      <small v-if="timePrecision === 'unknown'" id="birth-time-unknown-note">
        時柱與相關欄位會標示「無法判定」，不會用猜的補上。
      </small>
      <p v-if="timeError" id="birth-time-error" class="field-error" role="alert">
        {{ timeError }}
      </p>
    </div>

    <template v-else>
      <div class="field" data-field="shichen">
        <label for="birth-shichen">出生時辰</label>
        <select
          id="birth-shichen"
          v-model="shichenBranch"
          :disabled="props.submitting"
          :aria-invalid="shichenError ? 'true' : undefined"
          :aria-describedby="shichenError ? 'birth-shichen-error' : undefined"
        >
          <option value="">請選擇時辰</option>
          <option v-for="item in SHICHEN_OPTIONS" :key="item.branch" :value="String(item.branch)">
            {{ item.label }}
          </option>
        </select>
        <p v-if="shichenError" id="birth-shichen-error" class="field-error" role="alert">
          {{ shichenError }}
        </p>
      </div>

      <fieldset
        v-if="shichenBranch === '0'"
        class="seg"
        data-field="zi_part"
        :aria-invalid="ziPartError ? 'true' : undefined"
        :aria-describedby="ziPartDescribedBy"
      >
        <legend>子時午夜前後（必填）</legend>
        <label>
          <input
            v-model="ziPart"
            type="radio"
            name="zi-part"
            value="early"
            :disabled="props.submitting"
          />
          早子時（午夜後）
        </label>
        <label>
          <input
            v-model="ziPart"
            type="radio"
            name="zi-part"
            value="late"
            :disabled="props.submitting"
          />
          晚子時（午夜前）
        </label>
        <small id="birth-zi-part-hint" class="field-hint">
          子時跨午夜，請指明午夜後（00:00–01:00）或午夜前（23:00–24:00）。
        </small>
        <p v-if="ziPartError" id="birth-zi-part-error" class="field-error" role="alert">
          {{ ziPartError }}
        </p>
      </fieldset>
    </template>

    <fieldset
      v-if="hasAmbiguousCandidates"
      class="occurrence-group"
      data-field="occurrence"
      :aria-invalid="occurrenceError ? 'true' : undefined"
      :aria-describedby="occurrenceError ? 'birth-occurrence-error' : undefined"
    >
      <legend>重複當地時刻選擇</legend>
      <label
        v-for="candidate in props.ambiguousCandidates"
        :key="candidate.occurrence"
        class="check"
      >
        <input
          v-model="occurrence"
          type="radio"
          name="occurrence"
          :value="candidate.occurrence"
          :disabled="props.submitting"
        />
        <span>{{ formatCandidateLabel(candidate) }}</span>
      </label>
      <p v-if="occurrenceError" id="birth-occurrence-error" class="field-error" role="alert">
        {{ occurrenceError }}
      </p>
    </fieldset>

    <div class="field tz-field" data-field="timezone">
      <label for="birth-timezone">出生地時區（IANA）</label>
      <div class="tz-combobox">
        <input
          id="birth-timezone"
          type="text"
          role="combobox"
          autocomplete="off"
          aria-autocomplete="list"
          :aria-expanded="tzOpen ? 'true' : 'false'"
          :aria-controls="tzOpen ? 'birth-timezone-listbox' : undefined"
          :aria-activedescendant="activeTzOptionId"
          :aria-invalid="timezoneError ? 'true' : undefined"
          :aria-describedby="timezoneDescribedBy"
          :value="timezoneQuery"
          :disabled="props.submitting"
          placeholder="搜尋並選擇，例如 Asia/Taipei"
          @focus="onTzFocus"
          @blur="onTzBlur"
          @input="onTzInput"
          @keydown="onTzKeydown"
        />
        <ul
          v-if="tzOpen"
          id="birth-timezone-listbox"
          class="tz-listbox"
          role="listbox"
          aria-label="IANA 時區清單"
        >
          <li
            v-for="(tz, idx) in filteredTimezones"
            :id="tzOptionId(idx)"
            :key="tz"
            role="option"
            class="tz-option"
            :class="{ active: idx === activeTzIndex, selected: tz === selectedTimezone }"
            :aria-selected="tz === selectedTimezone ? 'true' : 'false'"
            @mousedown.prevent="selectTimezone(tz)"
          >
            {{ tz }}
          </li>
          <li v-if="filteredTimezones.length === 0" class="tz-empty" role="presentation">
            找不到符合的 IANA 時區
          </li>
        </ul>
      </div>
      <small id="birth-timezone-hint">不預選時區，請搜尋並選取標準 IANA 時區名稱。</small>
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
        :aria-describedby="longitudeDescribedBy"
      />
      <small id="birth-longitude-hint"> 選填；範圍 −180 至 180。啟用真太陽時校正時為必填。 </small>
      <p v-if="longitudeError" id="birth-longitude-error" class="field-error" role="alert">
        {{ longitudeError }}
      </p>
    </div>

    <div class="field">
      <label class="switch-row" for="birth-true-solar-time">
        <input
          id="birth-true-solar-time"
          v-model="trueSolarTime"
          type="checkbox"
          role="switch"
          :aria-checked="trueSolarTime ? 'true' : 'false'"
          aria-describedby="birth-tst-hint"
        />
        <span>啟用真太陽時校正</span>
      </label>
      <small id="birth-tst-hint">依出生地經度與均時差校正出生時刻。</small>
    </div>

    <fieldset
      class="seg"
      data-field="gender"
      :aria-invalid="genderError ? 'true' : undefined"
      :aria-describedby="genderDescribedBy"
    >
      <legend>性別（必填）</legend>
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
      <small id="birth-gender-why" class="why">只用來決定大運順逆。</small>
      <p v-if="genderError" id="birth-gender-error" class="field-error" role="alert">
        {{ genderError }}
      </p>
    </fieldset>

    <AdvancedSettings v-model="advancedSettings" />

    <button class="action" type="submit" :disabled="props.submitting">
      {{ props.submitting ? '排盤中…' : '排出八字' }}
    </button>

    <p class="privacy">出生資料僅用於本次排盤計算，不會被保存、記錄或寫入網址。</p>
  </form>
</template>

<style scoped>
.date-group,
.occurrence-group {
  border: 0;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.date-group legend,
.occurrence-group legend {
  font-size: 14px;
  font-weight: 600;
  color: var(--ink, #344747);
  padding: 0;
  margin-bottom: 4px;
}

.date-parts {
  display: grid;
  grid-template-columns: 1.4fr 1fr 1fr;
  gap: 8px;
}

.leap-check {
  margin-top: 2px;
}

.field-hint {
  width: 100%;
  margin-top: 6px;
  font-size: 12.5px;
  font-weight: 400;
  color: var(--muted, #56625f);
  line-height: 1.6;
  text-wrap: pretty;
}

.why {
  width: 100%;
  margin-top: 6px;
}

.tz-combobox {
  position: relative;
}

.tz-listbox {
  position: absolute;
  left: 0;
  right: 0;
  top: calc(100% + 4px);
  z-index: 15;
  max-height: 220px;
  overflow-y: auto;
  margin: 0;
  padding: 4px 0;
  list-style: none;
  background: var(--surface, #ffffff);
  border: 1px solid var(--control-border, #8c8372);
  border-radius: var(--radius-md, 8px);
  box-shadow: 0 8px 24px #34474724;
}

.tz-option {
  padding: 8px 12px;
  font-size: 14px;
  font-weight: 400;
  color: var(--body, #2f3e3e);
  cursor: pointer;
}

.tz-option:hover,
.tz-option.active {
  background: var(--highlight-bg, #eef2ee);
  color: var(--jade, #37595a);
}

.tz-option.selected {
  font-weight: 600;
  background: var(--jade, #37595a);
  color: var(--jade-ink, #fffaf0);
}

.tz-empty {
  padding: 8px 12px;
  font-size: 13.5px;
  font-weight: 400;
  color: var(--muted, #56625f);
}

.birth .field-error {
  width: 100%;
  margin: 4px 0 0;
}
</style>
