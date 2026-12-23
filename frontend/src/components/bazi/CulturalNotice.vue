<script setup lang="ts">
/**
 * 傳統文化提示（tasks T133；FR-049、FR-064）：每張命盤旁固定顯示、不可關閉。
 * 文案取自後端提示代碼；即使代碼清單缺漏，仍固定顯示 `TRADITIONAL_CULTURE_REFERENCE`。
 */
import { computed } from 'vue';
import type { components } from '../../api/schema.gen';
import { NOTICE_LABELS } from '../../labels';

type NoticeCode = components['schemas']['NoticeCode'];

export interface CulturalNoticeProps {
  noticeCodes: readonly NoticeCode[];
}

const props = defineProps<CulturalNoticeProps>();

const codes = computed<NoticeCode[]>(() => [
  ...new Set<NoticeCode>(['TRADITIONAL_CULTURE_REFERENCE', ...props.noticeCodes]),
]);
</script>

<template>
  <div class="notice-box cultural-notice wrap-by-clause" role="note" aria-label="傳統文化提示">
    <p v-for="code in codes" :key="code">{{ NOTICE_LABELS[code] }}</p>
  </div>
</template>
