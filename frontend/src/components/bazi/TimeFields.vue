<script setup lang="ts">
/**
 * 出生時間（tasks T208、T217；FR-056；contracts/ui-simplified-page.md §1）：時刻，或勾選
 * 「不確定幾點」後改用時辰選單。預設插槽放同一組的其他欄位（重複時刻的選擇）。
 */
import { computed } from 'vue';
import { SHICHEN_CHOICES } from './birthTime';

const props = defineProps<{
  timeError?: string | undefined;
  shichenError?: string | undefined;
  disabled?: boolean;
}>();

const timeText = defineModel<string>('timeText', { required: true });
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
</script>

<template>
  <fieldset class="field-group" data-field-group="time">
    <legend>出生時間</legend>
    <div v-if="!isUnsure" class="field" data-field="time">
      <label class="sr-only" for="birth-time">出生時間（時與分）</label>
      <input
        id="birth-time"
        v-model="timeText"
        type="time"
        :disabled="props.disabled"
        :aria-invalid="props.timeError ? 'true' : undefined"
        :aria-describedby="props.timeError ? 'birth-time-error' : undefined"
      />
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
      <span>不確定幾點</span>
    </label>

    <slot />
  </fieldset>
</template>
