<script setup lang="ts">
/**
 * 對照選項的一題（tasks T241；FR-077；contracts/ui-easy-input.md §6.1、§6.2）：白話題目、說明與單選。
 * 這題對使用者沒有影響時，只留一行說明。預設插槽放同一題的其他欄位。
 */
export interface QuestionOption {
  readonly value: string;
  readonly label: string;
  /** 選項的小字。 */
  readonly note: string;
}

const props = defineProps<{
  /** 設定名稱；也是單選的 `name`。 */
  setting: string;
  title: string;
  why: string;
  /** 第一個是預設。 */
  options: readonly QuestionOption[];
  value: string;
  /** 不用選的原因；null 表示照常顯示。 */
  skipReason?: string | null;
}>();

const emit = defineEmits<{ choose: [value: string] }>();
</script>

<template>
  <fieldset
    class="question"
    :data-setting="props.setting"
    :aria-describedby="props.skipReason ? undefined : `option-${props.setting}-why`"
  >
    <legend>{{ props.title }}</legend>
    <p v-if="props.skipReason" class="note" data-testid="option-skip">{{ props.skipReason }}</p>
    <template v-else>
      <p :id="`option-${props.setting}-why`" class="note">{{ props.why }}</p>
      <label v-for="(option, index) in props.options" :key="option.value" class="option">
        <input
          type="radio"
          :name="props.setting"
          :value="option.value"
          :checked="option.value === props.value"
          @change="emit('choose', option.value)"
        />
        <b>{{ option.label }} <span v-if="index === 0" class="default">預設</span></b>
        <small>{{ option.note }}</small>
      </label>
    </template>
    <slot />
  </fieldset>
</template>

<style scoped>
/* fieldset 預設不窄於內容。 */
.question {
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-width: 0;
  margin: 0;
  padding: 0;
  border: 0;
}

.question legend {
  margin-bottom: 4px;
  padding: 0;
  font: 600 15.5px/1.5 var(--serif);
  color: var(--heading);
  text-wrap: pretty;
}

.note {
  margin: 0;
  font-size: 13px;
  line-height: 1.65;
  color: var(--muted);
  text-wrap: pretty;
}

.option {
  position: relative;
  display: block;
  min-height: 44px;
  padding: 9px 12px;
  border: 1px solid var(--control-border);
  border-radius: var(--radius-md);
  background: var(--surface);
  color: var(--body);
  cursor: pointer;
}

/* 點擊範圍蓋滿整個選項，含邊框；原生的單選鈕是圓的，四周會按不到。 */
.option input {
  position: absolute;
  inset: -1px;
  margin: 0;
  appearance: none;
  border-radius: 0;
  opacity: 0;
  cursor: pointer;
}

.option b,
.option small {
  display: block;
}

.option b {
  font-size: 15px;
  font-weight: 600;
}

.option small {
  font-size: 13px;
  line-height: 1.55;
  color: var(--muted);
}

.option .default {
  margin-left: 4px;
  font-size: 12px;
  font-weight: 400;
  color: var(--muted);
}

.option:has(:checked) {
  border-color: var(--jade);
  box-shadow: inset 0 0 0 1px var(--jade);
  background: #eef4f0;
}

.option:has(:focus-visible) {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}
</style>
