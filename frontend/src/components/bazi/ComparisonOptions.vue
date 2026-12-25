<script setup lang="ts">
/**
 * 「想和其他網站對照？」（tasks T241、T249；FR-063、FR-073、FR-077；US7 #9；US9 #9、#10；research R-31；
 * contracts/ui-easy-input.md §3、§6）：選填的幾點幾分與四題白話問題，流派細項再收一層。設定存在 chart store，改動由它
 * 送出；第一題需要經度，何時送出見契約 §6.1。
 */
import { computed, nextTick, ref, useTemplateRef } from 'vue';
import type { Place } from '../../data/places';
import { INPUT_CALENDAR_LABELS } from '../../labels';
import { useChartStore, type BirthData } from '../../stores/chart';
import ExpertSettings from './ExpertSettings.vue';
import OptionQuestion from './OptionQuestion.vue';
import { parseLongitude } from './longitude';
import {
  factsOfRequest,
  isLateZiIrrelevant,
  isYearBoundaryIrrelevant,
  type BirthFacts,
} from './optionRelevance';
import {
  countChangedSettings,
  isSettingChanged,
  settingChange,
  settingValue,
} from './schoolSettings';
import { useFocusedSetting } from './useFocusedSetting';

export type OptionsField = 'time' | 'longitude' | 'calendar_settings' | 'bazi_settings';

const SOLAR_QUESTION = {
  title: '出生時間要換成太陽時間嗎？',
  why: '手錶是同一個時區共用的時間，太陽時間則依出生地微調。在台灣通常差二十幾分鐘以內；1945 年以前或夏令時間出生的人，可能差一小時以上。會改變四柱時，命盤上方會主動告訴你。',
  options: [
    { value: 'off', label: '不換', note: '多數網站的做法；夏令時間會先扣掉' },
    { value: 'on', label: '換成太陽時間', note: '時辰可能因此不同' },
  ],
} as const;

const CLOCK_WHY = '大運開始的日期會更準；換成太陽時間也需要它。填好後按「排出八字」。';

const NEEDS_CLOCK = '要先填上面的幾點幾分，才能換成太陽時間。';

const LATE_ZI_QUESTION = {
  title: '晚上 11 點到 12 點出生，算哪一天？',
  why: '傳統的一天從晚上 11 點開始，所以有兩種算法。夏令時間期間出生的人要先減一小時再看，例如半夜 0:30 算晚上 11:30。',
  options: [
    { value: 'advance', label: '算隔天', note: '日柱用隔天的' },
    { value: 'no_advance', label: '算當天', note: '日柱用當天的' },
  ],
} as const;

const YEAR_QUESTION = {
  title: '新的一年從哪天開始？',
  why: '只影響一、二月前後出生的人，年柱可能差一年；年柱不同時，大運的方向也會相反。',
  options: [
    { value: 'lichun', label: '立春，約 2 月 4 日', note: '八字常見的算法' },
    { value: 'lunar_new_year', label: '農曆正月初一', note: '和一般說的生肖年相同' },
  ],
} as const;

const SHENSHA_QUESTION = {
  title: '神煞要列多少？',
  why: '神煞是傳統的象徵標記，例如桃花、驛馬。只是多列或少列，不影響命盤其他部分。',
  options: [
    { value: 'extended', label: '多列一些', note: '常用的，加上較少見的，例如學堂、德秀' },
    { value: 'core', label: '只列常用的', note: '20 種' },
  ],
} as const;

/** 會自己送出或取消換算的控制項；焦點移到它們時，經度欄不先單獨換算。 */
const CONVERSION_DECIDERS =
  ':is(button[type="submit"], [data-testid="reset-settings"], input[name="true_solar_time"][value="off"])';

const props = defineProps<{
  /** 表單目前的出生資料；還沒填完時為 null。 */
  birth: BirthData | null;
  /** 表單上讀出來的月份與時間。 */
  facts: Omit<BirthFacts, 'isSolarTime'>;
  place: Place | null;
  errors: Partial<Record<OptionsField, string | undefined>>;
  /** 排盤途中停用幾點幾分；設定仍可切換。 */
  submitting: boolean;
}>();

const emit = defineEmits<{
  /** 離開經度欄，內容不是有效的經度；空白不算。 */
  invalidLongitude: [];
  /** 在幾點幾分按鍵後，欄位是空的或已填完整。 */
  clockSettled: [];
}>();

const clockText = defineModel<string>('clockText', { required: true });
const longitudeText = defineModel<string>('longitudeText', { required: true });

const chart = useChartStore();
const summary = useTemplateRef<HTMLElement>('summary');
const clockField = useTemplateRef<HTMLInputElement>('clockField');
const { focusedSetting, onFocusin, onFocusout } = useFocusedSetting();

const isOpen = ref(false);
const isExpertOpen = ref(false);
const isLongitudeFocused = ref(false);

const longitude = computed(() => parseLongitude(longitudeText.value));
const isSolarChosen = computed(() => chart.formSettings.true_solar_time || chart.isSolarPending);
/** 只有時辰時，後端不套用太陽時間。 */
const hasClock = computed(() => props.facts.time?.precision === 'minute');
const solarSkipReason = computed(() =>
  hasClock.value || isSolarChosen.value || focusedSetting.value === 'true_solar_time'
    ? null
    : NEEDS_CLOCK,
);
const changedCount = computed(() => countChangedSettings(chart.formSettings));

/** 設定的改動會套用到畫面上的命盤，所以表單與那次送出的資料都要符合「不用選」的條件。 */
const relevantFacts = computed<readonly BirthFacts[]>(() => {
  const ofForm = { ...props.facts, isSolarTime: isSolarChosen.value };
  if (!chart.response || !chart.latestRequest) return [ofForm];
  const ofChart = factsOfRequest(chart.latestRequest);
  return [ofForm, { ...ofChart, isSolarTime: ofChart.isSolarTime || isSolarChosen.value }];
});

const isNotLateZi = computed(() => relevantFacts.value.every(isLateZiIrrelevant));

function mustAsk(setting: 'late_zi_day' | 'year_boundary'): boolean {
  return (
    isSettingChanged(chart.formSettings, setting) ||
    focusedSetting.value === setting ||
    Boolean(props.errors.calendar_settings)
  );
}

const lateZiSkipReason = computed(() =>
  isNotLateZi.value && !mustAsk('late_zi_day') ? '你不是這個時段出生，這題不用選。' : null,
);

const yearSkipReason = computed(() => {
  const isIrrelevant = relevantFacts.value.every(isYearBoundaryIrrelevant);
  if (!isIrrelevant || mustAsk('year_boundary')) return null;
  const { calendar, month } = props.facts;
  return `你是${INPUT_CALENDAR_LABELS[calendar]} ${month} 月出生，這題不用選。`;
});

/** 經度沒有影響而且就是縣市的代表值時，不必看到它。 */
const isLongitudeShown = computed(() => {
  const isCustom =
    longitudeText.value.trim() !== '' &&
    (longitude.value === null || longitude.value !== props.place?.longitude);
  return (
    isSolarChosen.value || isCustom || isLongitudeFocused.value || Boolean(props.errors.longitude)
  );
});

const longitudeHint = computed(() => {
  if (!props.place) return '';
  return props.place.longitude === null
    ? '這個城市沒有代表值，請填經度，例如台北是 121.5。'
    : `已帶入${props.place.name}的代表值，知道更準的可以改。`;
});

/** 已採用太陽時間，而表單的經度與命盤用的不同。無效的經度已有欄位錯誤時，不再要求送出。 */
const isLongitudeModified = computed(() => {
  if (!chart.formSettings.true_solar_time || !chart.latestRequest) return false;
  if (longitude.value === null && props.errors.longitude) return false;
  return longitude.value !== chart.latestRequest.longitude;
});

/** 經度填好並離開欄位時會自動換算；沒有命盤，或已經離開而沒有換算時不會。 */
const willConvert = computed(
  () =>
    chart.isAwaitingLongitude &&
    chart.response !== null &&
    (longitude.value === null || isLongitudeFocused.value),
);

/** 太陽時間或新的經度還沒生效時，說明何時會換算。 */
const solarNote = computed(() => {
  if (isSolarChosen.value && !hasClock.value) return NEEDS_CLOCK;
  if (isLongitudeModified.value) return '經度已修改，請按「排出八字」。';
  if (!chart.isSolarPending) return '';
  if (chart.response && !chart.isLatestBirthData(props.birth)) {
    return '出生資料已修改，請按「排出八字」。';
  }
  if (willConvert.value) return '填好經度後就會換算。';
  return chart.latestRequest && !chart.isLoading ? '按「排出八字」後換算。' : '';
});

async function onSolarTime(value: string): Promise<void> {
  if (value === 'off') {
    void chart.chooseClockTime();
    return;
  }
  void chart.chooseSolarTime(props.birth, longitude.value);
  if (!chart.isAwaitingLongitude) return;
  await nextTick();
  focusControl('#birth-longitude');
}

/** 等待經度時，填好了就換算；回傳有沒有換算。沒有命盤時由表單送出。 */
function convertWithLongitude(): boolean {
  const isReady = chart.isAwaitingLongitude && chart.response && longitude.value !== null;
  if (!isReady || !chart.isLatestBirthData(props.birth)) return false;
  void chart.chooseSolarTime(props.birth, longitude.value);
  return true;
}

/** 以表單目前的經度換算的請求還在進行。 */
function isConverting(): boolean {
  return (
    chart.isSwitchingSettings &&
    chart.formSettings.true_solar_time &&
    chart.isLatestBirthData(props.birth) &&
    longitude.value === chart.latestRequest?.longitude
  );
}

/** 換算時不另外送出表單；換算還沒完成就再按一次也一樣。 */
function onLongitudeEnter(event: KeyboardEvent): void {
  if (isConverting() || convertWithLongitude()) event.preventDefault();
}

function onLongitudeBlur(event: FocusEvent): void {
  // 切到別的視窗時也會觸發，但焦點仍在原處，經度可能只打到一半。
  if (event.target === document.activeElement) return;
  isLongitudeFocused.value = false;
  const next = event.relatedTarget as Element | null;
  // 有的瀏覽器按下按鈕時不移動焦點，另看哪個控制項正被按著。
  const isDecidedElsewhere =
    next?.matches(CONVERSION_DECIDERS) || document.querySelector(`${CONVERSION_DECIDERS}:active`);
  if (isDecidedElsewhere) return;
  if (longitude.value === null && longitudeText.value.trim() !== '') emit('invalidLongitude');
  convertWithLongitude();
}

function choose(setting: 'late_zi_day' | 'year_boundary' | 'shensha_set', value: string): void {
  void chart.applySettings(settingChange(setting, value));
}

/** 按鈕隨改動一起消失，焦點移到標題。 */
function onReset(): void {
  void chart.resetSettings();
  summary.value?.focus();
}

function onToggle(event: Event): void {
  isOpen.value = (event.target as HTMLDetailsElement).open;
}

function focusControl(selector: string): void {
  document.querySelector<HTMLElement>(selector)?.focus();
}

const ERROR_CONTROLS: Readonly<Record<OptionsField, string>> = {
  time: '#birth-time',
  longitude: '#birth-longitude',
  calendar_settings: 'input[name="year_boundary"]:checked',
  bazi_settings: '#bazi-hidden-stem-order',
};

/** 展開到有錯誤的欄位，並把焦點移過去。 */
async function reveal(field: OptionsField): Promise<void> {
  isOpen.value = true;
  if (field === 'bazi_settings') isExpertOpen.value = true;
  await nextTick();
  focusControl(ERROR_CONTROLS[field]);
}

/** 幾點幾分只填了一部分；這時欄位的值與沒填一樣是空字串。 */
function isClockIncomplete(): boolean {
  return clockField.value?.validity.badInput ?? false;
}

/** 從沒填完改成全部清空時，值前後都是空字串，瀏覽器不發出 `input`，所以看按鍵。 */
function onClockKeyup(): void {
  if (!isClockIncomplete()) emit('clockSettled');
}

/** 清掉畫面上沒填完的部分；綁定的值本來就是空字串，不會自己更新。 */
function clearClock(): void {
  if (clockField.value) clockField.value.value = '';
}

defineExpose({ reveal, isClockIncomplete, clearClock });
</script>

<template>
  <details
    class="pro-settings"
    data-testid="pro-settings"
    :open="isOpen"
    @toggle="onToggle"
    @focusin="onFocusin"
    @focusout="onFocusout"
  >
    <summary ref="summary">
      想和其他網站對照？
      <small>{{ changedCount > 0 ? `已改 ${changedCount} 項` : '不用動，也能排盤' }}</small>
    </summary>
    <div class="pro-settings__body">
      <div class="field" data-field="clock">
        <label for="birth-time">知道幾點幾分？</label>
        <input
          id="birth-time"
          ref="clockField"
          v-model="clockText"
          type="time"
          :disabled="props.submitting"
          :aria-invalid="props.errors.time ? 'true' : undefined"
          :aria-describedby="
            props.errors.time ? 'birth-time-why birth-time-error' : 'birth-time-why'
          "
          @keyup="onClockKeyup"
        />
        <small id="birth-time-why">{{ CLOCK_WHY }}</small>
        <p v-if="props.errors.time" id="birth-time-error" class="field-error" role="alert">
          {{ props.errors.time }}
        </p>
      </div>

      <p class="intro">
        不同網站排出來不一樣，多半是下面四題的選擇不同。看不懂就別動，已經選好預設的做法。排盤後改動，命盤會立刻重排。
      </p>

      <OptionQuestion
        setting="true_solar_time"
        v-bind="SOLAR_QUESTION"
        :value="isSolarChosen ? 'on' : 'off'"
        :skip-reason="solarSkipReason"
        @choose="onSolarTime"
      >
        <div v-if="isLongitudeShown" class="field" data-field="longitude">
          <label for="birth-longitude">出生地的經度</label>
          <input
            id="birth-longitude"
            v-model="longitudeText"
            type="text"
            inputmode="decimal"
            autocomplete="off"
            placeholder="例如 121.5"
            :aria-invalid="props.errors.longitude ? 'true' : undefined"
            :aria-describedby="
              props.errors.longitude
                ? 'birth-longitude-hint birth-longitude-error'
                : 'birth-longitude-hint'
            "
            @focus="isLongitudeFocused = true"
            @blur="onLongitudeBlur"
            @keydown.enter="onLongitudeEnter"
          />
          <small id="birth-longitude-hint">{{ longitudeHint }}東經為正、西經為負。</small>
          <p
            v-if="props.errors.longitude"
            id="birth-longitude-error"
            class="field-error"
            role="alert"
          >
            {{ props.errors.longitude }}
          </p>
        </div>
        <p class="solar-note" role="status" data-testid="solar-note">{{ solarNote }}</p>
      </OptionQuestion>

      <OptionQuestion
        setting="late_zi_day"
        v-bind="LATE_ZI_QUESTION"
        :value="settingValue(chart.formSettings, 'late_zi_day')"
        :skip-reason="lateZiSkipReason"
        @choose="choose('late_zi_day', $event)"
      />

      <OptionQuestion
        setting="year_boundary"
        v-bind="YEAR_QUESTION"
        :value="settingValue(chart.formSettings, 'year_boundary')"
        :skip-reason="yearSkipReason"
        @choose="choose('year_boundary', $event)"
      >
        <p v-if="props.errors.calendar_settings" class="field-error" role="alert">
          {{ props.errors.calendar_settings }}
        </p>
      </OptionQuestion>

      <OptionQuestion
        setting="shensha_set"
        v-bind="SHENSHA_QUESTION"
        :value="settingValue(chart.formSettings, 'shensha_set')"
        @choose="choose('shensha_set', $event)"
      />

      <ExpertSettings
        v-model:open="isExpertOpen"
        :is-late-zi-irrelevant="isNotLateZi"
        :focused-setting="focusedSetting"
        :error="props.errors.bazi_settings"
      />

      <button
        v-if="changedCount > 0"
        type="button"
        class="text-button reset"
        data-testid="reset-settings"
        @click="onReset"
      >
        全部改回預設
      </button>

      <small class="credit">縣市代表經度取自 GeoNames（CC BY 4.0）</small>
    </div>
  </details>
</template>

<style scoped>
.pro-settings {
  border-top: 1px solid var(--line);
  padding-top: 12px;
}

.pro-settings > summary {
  min-height: 32px;
  cursor: pointer;
  font-size: 15px;
  font-weight: 600;
  color: var(--ink);
}

.pro-settings > summary small {
  font-size: 13px;
  font-weight: 400;
  color: var(--muted);
}

.pro-settings__body {
  display: flex;
  flex-direction: column;
  gap: 22px;
  margin-top: 10px;
}

.intro {
  margin: 0;
  font-size: 13.5px;
  line-height: 1.7;
  color: var(--body);
  text-wrap: pretty;
}

.solar-note {
  margin: 0;
  font-size: 13.5px;
  font-weight: 600;
  line-height: 1.6;
  color: var(--jade);
}

/* 沒有附註時仍留在頁面上供朗讀，但不佔位置。 */
.solar-note:empty {
  position: absolute;
}

.reset {
  align-self: flex-start;
  min-height: 36px;
}

.credit {
  font-size: 12.5px;
  color: var(--muted);
}
</style>
