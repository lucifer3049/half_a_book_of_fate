<script setup lang="ts">
/**
 * 「接著看」的其他模組導覽位置（tasks T133；FR-058；R-16）。
 * 紫微斗數與元辰宮尚未開放：只是導覽位置，不是連結或按鈕，也不可聚焦。
 */
const MODULES = [
  { key: 'ziwei', name: '紫微斗數', hint: '十二宮與星曜' },
  { key: 'yuanchen', name: '元辰宮', hint: '不用生日，聊聊近況' },
] as const;
</script>

<template>
  <nav class="next" aria-label="接著看">
    <div
      v-for="module in MODULES"
      :key="module.key"
      class="next-item next-item--closed"
      :data-module="module.key"
      aria-disabled="true"
    >
      <span>
        <strong>{{ module.name }}</strong>
        <small>{{ module.hint }}</small>
      </span>
      <span class="next-item__state">尚未開放</span>
    </div>
  </nav>
</template>

<style scoped>
.next-item--closed {
  color: var(--muted);
}

.next-item__state {
  flex: none;
  padding: 2px 10px;
  border: 1px solid var(--line);
  border-radius: var(--radius-pill);
  font-size: 13px;
  color: var(--muted);
}
</style>
