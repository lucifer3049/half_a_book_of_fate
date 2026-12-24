<script setup lang="ts">
/**
 * 欄位下方的讀取結果（tasks T240；FR-067、FR-076；contracts/ui-easy-input.md §2～§4）。看得到的文字
 * 立即更新；朗讀用的另一份等停止輸入後才更新，不必每打一個字就讀一次。
 */
import type { Reading } from './birthDate';

const props = defineProps<{
  id: string;
  reading: Reading;
  /** 停止輸入 1 秒，可以朗讀了。 */
  hasPaused: boolean;
}>();
</script>

<template>
  <small
    :id="props.id"
    :data-testid="props.id"
    class="reading"
    :class="{ read: props.reading.isRead }"
  >
    <span v-if="props.reading.isRead" aria-hidden="true">✓ </span>{{ props.reading.text }}
  </small>
  <span class="sr-only" role="status">{{ props.hasPaused ? props.reading.text : '' }}</span>
</template>

<style scoped>
.reading {
  min-height: 1.6em;
}

.field .reading.read {
  font-size: 14px;
  font-weight: 600;
  color: var(--jade);
}
</style>
