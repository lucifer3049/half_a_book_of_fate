<script setup lang="ts">
/**
 * 出生時間（tasks T208、T217、T240；FR-056、FR-076；contracts/ui-easy-input.md §3）：上午／下午與
 * 直接打字的時刻，或勾選「不確定幾點幾分」後改用時辰選單。預設插槽放同一組的其他欄位（重複時刻的
 * 選擇）。
 */
import { computed } from 'vue';
import type { Reading } from './birthDate';
import { SHICHEN_CHOICES, chooseHalf, typeClock, type ClockEntry } from './birthTime';
import FieldReading from './FieldReading.vue';

const HALVES = [
  { value: 'am', label: '上午' },
  { value: 'pm', label: '下午' },
] as const;

const props = defineProps<{
  reading: Reading;
  hasPaused: boolean;
  timeError?: string | undefined;
  shichenError?: string | undefined;
  disabled?: boolean;
}>();

const emit = defineEmits<{ leave: [] }>();

const clock = defineModel<ClockEntry>('clock', { required: true });
const isUnsure = defineModel<boolean>('isUnsure', { required: true });
const shichen = defineModel<string>('shichen', { required: true });

const shichenDescribedBy = computed(
  () =>
    [
      shichen.value === 'unknown' ? 'birth-time-unknown-note' : '',
      props.shichenError ? 'birth-shichen-error' : '',
    ]
      .filter(Boolean)
      .join(' ') || undefined,
);

function onInput(event: Event): void {
  clock.value = typeClock(clock.value, (event.target as HTMLInputElement).value);
}
</script>

<template>
  <fieldset class="field-group" data-field-group="time">
    <legend>出生時間</legend>
    <div v-if="!isUnsure" class="field" data-field="time">
      <div class="clock">
        <div class="seg" role="radiogroup" aria-label="上午或下午">
          <label v-for="half in HALVES" :key="half.value">
            <input
              type="radio"
              name="half"
              :value="half.value"
              :checked="clock.half === half.value"
              :disabled="props.disabled"
              @change="clock = chooseHalf(clock, half.value)"
            />
            {{ half.label }}
          </label>
        </div>
        <label class="sr-only" for="birth-time">出生時間（幾點幾分）</label>
        <input
          id="birth-time"
          type="text"
          inputmode="numeric"
          autocomplete="off"
          placeholder="630"
          :value="clock.text"
          :disabled="props.disabled"
          :aria-invalid="props.timeError ? 'true' : undefined"
          :aria-describedby="
            props.timeError ? 'birth-time-read birth-time-error' : 'birth-time-read'
          "
          @input="onInput"
          @blur="emit('leave')"
        />
      </div>
      <FieldReading id="birth-time-read" :reading="props.reading" :has-paused="props.hasPaused" />
      <p v-if="props.timeError" id="birth-time-error" class="field-error" role="alert">
        {{ props.timeError }}
      </p>
    </div>

    <div v-else class="field" data-field="shichen">
      <label class="sr-only" for="birth-shichen">出生時辰</label>
      <select
        id="birth-shichen"
        v-model="shichen"
        :disabled="props.disabled"
        :aria-invalid="props.shichenError ? 'true' : undefined"
        :aria-describedby="shichenDescribedBy"
      >
        <option value="" disabled>選一個大概的時段</option>
        <option v-for="choice in SHICHEN_CHOICES" :key="choice.value" :value="choice.value">
          {{ choice.label }}
        </option>
      </select>
      <small v-if="shichen === 'unknown'" id="birth-time-unknown-note">
        時柱與相關欄位會標示「無法判定」，不會用猜的補上。
      </small>
      <p v-if="props.shichenError" id="birth-shichen-error" class="field-error" role="alert">
        {{ props.shichenError }}
      </p>
    </div>

    <label class="check" for="birth-time-unsure">
      <input id="birth-time-unsure" v-model="isUnsure" type="checkbox" :disabled="props.disabled" />
      <span>不確定幾點幾分</span>
    </label>

    <slot />
  </fieldset>
</template>

<style scoped>
.clock {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

/* 欄寬固定，兩個選項不折成兩行。 */
.clock .seg {
  flex-wrap: nowrap;
}
</style>
