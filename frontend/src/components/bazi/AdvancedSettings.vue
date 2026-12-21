<script setup lang="ts">
import type { components } from '../../api/schema.gen';

export interface AdvancedSettingsValue {
  shensha_set: components['schemas']['BaziRuleSettings']['shensha_set'];
  tongzi_sha: components['schemas']['BaziRuleSettings']['tongzi_sha'];
}

const props = withDefaults(
  defineProps<{
    modelValue: AdvancedSettingsValue;
    disabled?: boolean;
    open?: boolean;
  }>(),
  {
    disabled: false,
    open: false,
  },
);

const emit = defineEmits<{
  'update:modelValue': [value: AdvancedSettingsValue];
}>();

function onShenshaSetChange(event: Event): void {
  const value = (event.target as HTMLSelectElement).value;
  if (value !== 'core' && value !== 'extended') {
    return;
  }
  emit('update:modelValue', {
    ...props.modelValue,
    shensha_set: value,
  });
}

function onTongziChange(event: Event): void {
  const checked = (event.target as HTMLInputElement).checked;
  emit('update:modelValue', {
    ...props.modelValue,
    tongzi_sha: checked ? 'on' : 'off',
  });
}
</script>

<template>
  <details class="adv-settings" :open="props.open">
    <summary class="adv-summary">進階流派設定</summary>
    <div class="adv-body">
      <div class="field">
        <label for="bazi-shensha-set">神煞集合</label>
        <select
          id="bazi-shensha-set"
          :value="props.modelValue.shensha_set"
          :disabled="props.disabled"
          aria-describedby="bazi-shensha-set-hint"
          @change="onShenshaSetChange"
        >
          <option value="core">核心集（預設）</option>
          <option value="extended">擴充集</option>
        </select>
        <small id="bazi-shensha-set-hint">
          擴充集另含學堂、詞館、陰陽差錯、十惡大敗、流霞、血刃、喪門、弔客、披麻等傳統象徵項目。
        </small>
      </div>

      <div class="field">
        <label class="check" for="bazi-tongzi-sha">
          <input
            id="bazi-tongzi-sha"
            type="checkbox"
            :checked="props.modelValue.tongzi_sha === 'on'"
            :disabled="props.disabled"
            aria-describedby="bazi-tongzi-sha-hint"
            @change="onTongziChange"
          />
          <span>開啟童子煞</span>
        </label>
        <small id="bazi-tongzi-sha-hint">
          僅於神煞集合為「擴充集」時生效；屬民間說法，無古籍明文出處。
        </small>
      </div>
    </div>
  </details>
</template>

<style scoped>
.adv-settings {
  border: 1px solid var(--line, #d9d1bf);
  border-radius: var(--radius-md, 8px);
  padding: 10px 14px;
  background: var(--surface, #ffffff);
}

.adv-summary {
  cursor: pointer;
  font: 600 15px var(--serif, 'Noto Serif TC', serif);
  color: var(--heading, #2c4646);
  letter-spacing: 0.08em;
  list-style-position: inside;
  min-height: 32px;
  display: flex;
  align-items: center;
}

.adv-summary:focus-visible {
  outline: var(--focus-ring, 2px solid #37595a);
  outline-offset: 2px;
  border-radius: 4px;
}

.adv-body {
  display: flex;
  flex-direction: column;
  gap: 14px;
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px dashed var(--line, #d9d1bf);
}
</style>
