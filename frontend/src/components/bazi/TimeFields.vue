<script setup lang="ts">
/**
 * 出生時間（tasks T249；FR-056、FR-076；contracts/ui-easy-input.md §3）：一個時辰選單，只有子時與
 * 「不知道」在下方說明。預設插槽放同一組的其他欄位（選填的幾點幾分、重複時刻的選擇）。
 */
import { SHICHEN_CHOICES, findChoice } from './birthTime';

const props = defineProps<{
  error?: string | undefined;
  disabled?: boolean;
}>();

const shichen = defineModel<string>('shichen', { required: true });
</script>

<template>
  <fieldset class="field-group" data-field-group="time">
    <legend>出生時間</legend>
    <div class="field" data-field="time">
      <label class="sr-only" for="birth-hour">出生時間</label>
      <select
        id="birth-hour"
        v-model="shichen"
        :disabled="props.disabled"
        :aria-invalid="props.error ? 'true' : undefined"
        :aria-describedby="props.error ? 'birth-hour-note birth-hour-error' : 'birth-hour-note'"
      >
        <option value="" disabled>請選</option>
        <option v-for="choice in SHICHEN_CHOICES" :key="choice.value" :value="choice.value">
          {{ choice.label }}
        </option>
      </select>
      <small id="birth-hour-note" role="status">{{ findChoice(shichen)?.note }}</small>
      <p v-if="props.error" id="birth-hour-error" class="field-error" role="alert">
        {{ props.error }}
      </p>
    </div>

    <slot />
  </fieldset>
</template>

<style scoped>
/* 沒有說明時仍留在頁面上供朗讀，但不佔位置。 */
small:empty {
  position: absolute;
}
</style>
