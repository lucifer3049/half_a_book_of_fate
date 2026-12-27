<script setup lang="ts">
/**
 * 提問與報告共用的前提（003 tasks T030、T060；FR-006、FR-012、FR-012a）：先看危機或保護文案，再取得同意，之後才是內容。
 * `open` 表示目前的內容不需要同意；`written` 插槽是已經寫好的內容，重新同意時也留著。
 */
import { computed } from 'vue';
import { MOCK_NOTE, MOCK_TERMS_CODE } from '../../labels/explain';
import { useExplainStore } from '../../stores/explain';
import ConsentPanel from './ConsentPanel.vue';
import CrisisNotice from './CrisisNotice.vue';

defineProps<{ open?: boolean }>();
const emit = defineEmits<{ passed: [] }>();

const explain = useExplainStore();
const isMock = computed(() => explain.terms?.retention_code === MOCK_TERMS_CODE);

function agree(): void {
  explain.agree();
  emit('passed');
}

function resume(): void {
  explain.resume();
  emit('passed');
}
</script>

<template>
  <CrisisNotice v-if="explain.stopped" :kind="explain.stopped" @resume="resume" />
  <template v-else>
    <p v-if="isMock" class="notice-box" data-testid="mock-note">{{ MOCK_NOTE }}</p>
    <ConsentPanel
      v-if="!open && !explain.isAgreed && explain.terms"
      :terms="explain.terms"
      :changed="explain.termsChanged"
      @agree="agree"
    />
    <slot v-else />
    <slot name="written" />
  </template>
</template>
