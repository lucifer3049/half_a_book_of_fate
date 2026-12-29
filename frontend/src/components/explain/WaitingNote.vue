<script setup lang="ts">
/** 等待 AI 的提示與「取消」，提問與報告共用（003 tasks T030；FR-027）。 */
defineEmits<{ cancel: [] }>();
</script>

<template>
  <div class="waiting">
    <p><slot /></p>
    <button type="button" class="text-button" @click="$emit('cancel')">取消</button>
  </div>
</template>

<style scoped>
.waiting {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 16px;
}

.waiting p {
  animation: waiting 2.4s ease-in-out infinite;
}

.waiting .text-button {
  min-height: 44px;
  padding: 4px 16px;
}

@keyframes waiting {
  50% {
    opacity: 0.6;
  }
}
</style>
