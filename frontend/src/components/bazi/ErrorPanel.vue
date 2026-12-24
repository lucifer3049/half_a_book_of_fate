<script setup lang="ts">
/**
 * 錯誤顯示（tasks T133；FR-066、FR-067；US4 #7）。
 * 依錯誤碼顯示繁中說明與修正方式；`API_*`、未知代碼與無法解析的回應顯示通用說明。
 * 以 `role="alert"` 宣告。只用固定文案，不顯示後端 message、details 或任何使用者輸入。
 */
import { computed } from 'vue';
import { errorLabel } from '../../labels';

export interface ErrorPanelProps {
  /** 錯誤碼；網路失敗或回應無法解析時為 null（顯示通用說明）。 */
  code: string | null;
  /** 依表單目前內容改寫的修正方式；省略時用該代碼的固定說明。 */
  remedy?: string | undefined;
}

const props = defineProps<ErrorPanelProps>();

const label = computed(() => errorLabel(props.code));
</script>

<template>
  <section class="panel error-panel" role="alert" aria-live="assertive" aria-atomic="true">
    <h2 class="error-panel__title">{{ label.title }}</h2>
    <p>{{ label.description }}</p>
    <p class="error-panel__remedy">{{ props.remedy ?? label.remedy }}</p>
  </section>
</template>

<style scoped>
.error-panel {
  border-color: var(--error-border);
  background: var(--error-bg);
}

.error-panel__title {
  font-size: 19px;
  letter-spacing: 0.08em;
  margin-bottom: 8px;
}

.error-panel__remedy {
  margin-top: 6px;
  font-weight: 600;
}
</style>
