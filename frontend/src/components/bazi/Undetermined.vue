<script setup lang="ts">
/**
 * 共用的「無法判定」文字（tasks T149；FR-060；US5 #7）：以 JSON Pointer 到所屬命盤的
 * `undetermined_fields` 查原因與上游限制；清單查不到時不編造原因。
 */
import { computed } from 'vue';
import type { components } from '../../api/schema.gen';
import {
  LIMITATION_LABELS,
  UNDETERMINED_REASON_LABELS,
  findUndetermined,
  undeterminedReason,
} from '../../labels';

type UndeterminedField = components['schemas']['UndeterminedField'];

export interface UndeterminedProps {
  /** 所屬命盤的 `undetermined_fields`。 */
  fields: readonly UndeterminedField[];
  /** 這個欄位的 JSON Pointer（相對於所屬 BaziChart）。 */
  path: string;
  /** 欄位名稱；有值時接在「無法判定」前面，例如「日主」→「日主無法判定」。 */
  subject?: string;
  /** 獨立成段的寫法，用在整個區塊都無法判定時。 */
  block?: boolean;
}

// 檔名由 tasks T148 指定為單字；元件名稱另給多字，符合 vue/multi-word-component-names。
defineOptions({ name: 'UndeterminedText' });
const props = defineProps<UndeterminedProps>();

const field = computed(() => findUndetermined(props.fields, props.path));

/** 行內寫法只寫一個原因：先寫使用者看得懂的上游限制，沒有才寫原因標籤。 */
const cause = computed(() => {
  if (!field.value) return '';
  const { reason, upstream_code: upstreamCode } = field.value;
  return upstreamCode ? LIMITATION_LABELS[upstreamCode] : UNDETERMINED_REASON_LABELS[reason];
});
</script>

<template>
  <div v-if="block" class="undetermined-block" :data-undetermined="path">
    <p class="undetermined-block__text wrap-by-clause">
      <strong>{{ subject }}無法判定</strong>
      <span v-if="field">原因：{{ undeterminedReason(field.reason, field.upstream_code) }}</span>
    </p>
  </div>
  <span v-else class="undetermined" :data-undetermined="path">
    {{ subject }}<span class="undetermined__verdict">無法判定</span>
    <span v-if="cause" class="undetermined__reason">（{{ cause }}）</span>
  </span>
</template>

<style scoped>
.undetermined {
  color: var(--muted);
}

.undetermined__verdict {
  white-space: nowrap;
}

/* 原因整段換行，不在括號中間斷開；比容器寬時才在內部折成等長的幾行。 */
.undetermined__reason {
  display: inline-block;
  text-wrap: balance;
  word-break: normal;
}

.undetermined-block {
  padding: 18px;
  border: 1px dashed var(--control-border);
  border-radius: var(--radius-md);
  background: var(--blank);
}

/* 斜紋是漸層，文字另鋪不透明底色，才有可量測的對比。 */
.undetermined-block__text {
  display: grid;
  gap: 2px;
  width: fit-content;
  max-width: 100%;
  margin-inline: auto;
  padding: 10px 18px;
  border-radius: var(--radius-sm);
  background: var(--panel);
  text-align: center;
  font-size: 14px;
  color: var(--muted);
}

.undetermined-block__text strong {
  font: 600 16px var(--serif);
  letter-spacing: 0.08em;
  color: var(--heading);
}
</style>
