<script setup lang="ts">
/** 命宮與身宮兩張卡片，供單一結果與中氣交接前後共用（contracts/ui-simplified-page.md §5）。 */
import { computed } from 'vue';
import type { components } from '../../api/schema.gen';
import { NAYIN_LABELS, ganzhiName } from '../../labels';

const props = defineProps<{ palaces: components['schemas']['Palaces'] }>();

const shenGongMethods = computed(
  () =>
    [
      { method: 'modern', name: '今法', pillar: props.palaces.shen_gong.modern },
      { method: 'classical', name: '古法', pillar: props.palaces.shen_gong.classical },
    ] as const,
);
</script>

<template>
  <div class="aux-card" data-auxiliary="ming_gong">
    <h3>命宮</h3>
    <p class="aux-value">
      <b>{{ ganzhiName(palaces.ming_gong.ganzhi) }}</b>
      <small>{{ NAYIN_LABELS[palaces.ming_gong.nayin.code] }}</small>
    </p>
    <p class="aux-description">由出生月份和時辰定位。傳統用來看主要性向和人生重心。</p>
  </div>
  <div class="aux-card" data-auxiliary="shen_gong">
    <h3>身宮</h3>
    <div class="aux-methods">
      <p
        v-for="{ method, name, pillar } in shenGongMethods"
        :key="method"
        class="aux-value"
        :data-method="method"
      >
        <span class="aux-method">{{ name }}</span>
        <b>{{ ganzhiName(pillar.ganzhi) }}</b>
        <small>{{ NAYIN_LABELS[pillar.nayin.code] }}</small>
      </p>
    </div>
    <p class="aux-description">和命宮搭配來看。傳統用來看後天的作為。</p>
  </div>
</template>

<style scoped>
.aux-methods {
  display: flex;
  justify-content: center;
  gap: 18px;
}

.aux-method {
  font-size: 13px;
  color: var(--ink);
}
</style>
