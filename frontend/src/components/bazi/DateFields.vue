<script setup lang="ts">
/**
 * 生日（tasks T240；FR-056、FR-076；contracts/ui-easy-input.md §2）：國曆／農曆與一個文字欄，
 * 讀到的日期寫在欄位下方。
 */
import type { Reading } from './birthDate';
import FieldReading from './FieldReading.vue';

const props = defineProps<{
  reading: Reading;
  hasPaused: boolean;
  error?: string | undefined;
  disabled?: boolean;
}>();

const emit = defineEmits<{ leave: [] }>();

const calendar = defineModel<'gregorian' | 'lunar'>('calendar', { required: true });
const text = defineModel<string>('text', { required: true });
const isLeapMonth = defineModel<boolean>('isLeapMonth', { required: true });
</script>

<template>
  <fieldset
    class="field-group"
    data-field-group="birthday"
    data-field="date"
    :aria-invalid="props.error ? 'true' : undefined"
    :aria-describedby="props.error ? 'birth-date-error' : undefined"
  >
    <legend>生日</legend>
    <div class="seg" role="radiogroup" aria-label="曆法" data-field="calendar">
      <label>
        <input
          v-model="calendar"
          type="radio"
          name="calendar"
          value="gregorian"
          :disabled="props.disabled"
        />
        國曆
      </label>
      <label>
        <input
          v-model="calendar"
          type="radio"
          name="calendar"
          value="lunar"
          :disabled="props.disabled"
        />
        農曆
      </label>
    </div>

    <div class="field">
      <label class="sr-only" for="birth-date">生日（年月日）</label>
      <input
        id="birth-date"
        v-model="text"
        type="text"
        inputmode="numeric"
        autocomplete="off"
        placeholder="19880425"
        :disabled="props.disabled"
        :aria-invalid="props.error ? 'true' : undefined"
        :aria-describedby="props.error ? 'birth-date-read birth-date-error' : 'birth-date-read'"
        @blur="emit('leave')"
      />
      <FieldReading id="birth-date-read" :reading="props.reading" :has-paused="props.hasPaused" />
    </div>

    <label v-if="calendar === 'lunar'" class="check" for="birth-leap-month">
      <input
        id="birth-leap-month"
        v-model="isLeapMonth"
        type="checkbox"
        :disabled="props.disabled"
      />
      <span>閏月</span>
    </label>

    <p v-if="props.error" id="birth-date-error" class="field-error" role="alert">
      {{ props.error }}
    </p>
  </fieldset>
</template>
