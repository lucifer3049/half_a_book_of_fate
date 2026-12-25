<script setup lang="ts">
/**
 * 事件清單，大運區與流年檢視共用（tasks T328；FR-089；contracts/ui-content.md §10）。次序照後端，一筆
 * 一項。
 */
import type { components } from '../../api/schema.gen';
import { eventUnits, type Transit } from './eventText';

defineProps<{
  events: readonly components['schemas']['ChartEvent'][];
  transit: Transit;
}>();
</script>

<template>
  <ul class="events">
    <li v-for="(event, i) in events" :key="i">
      <span v-for="(unit, u) in eventUnits(event, transit)" :key="u" class="events__unit">
        {{ unit }}
      </span>
    </li>
  </ul>
</template>

<style scoped>
.events {
  margin: 6px 0 0;
  padding-left: 1.2em;
  line-height: 1.8;
}

/* 放不下時只在各段之間換行。 */
.events__unit {
  display: inline-block;
}
</style>
