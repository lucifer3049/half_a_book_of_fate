<script setup lang="ts">
/**
 * 可展開的區塊（tasks T276；FR-074；contracts/ui-content.md §1）：標題列直接可見，內容照搬既有元件。
 * 開合記在顯示偏好，只改設定而重排時維持；展開或收合不送出請求。
 */
import { computed } from 'vue';
import { useViewPrefsStore, type FoldName } from '../../stores/viewPrefs';
import { useChartScope } from './chartScope';

export interface ChartFoldProps {
  section: FoldName;
  title: string;
  /** 標題列的短字，例如「候選、非定論」「有兩種可能」。 */
  notes?: readonly string[];
}

const props = withDefaults(defineProps<ChartFoldProps>(), { notes: () => [] });
const prefs = useViewPrefsStore();
const { key } = useChartScope();

const isOpen = computed(() => prefs.isOpen(key, props.section));

function onToggle(event: Event): void {
  prefs.setOpen(key, props.section, (event.currentTarget as HTMLDetailsElement).open);
}
</script>

<template>
  <details class="panel fold" :data-section="section" :open="isOpen" @toggle="onToggle">
    <summary>
      <h2>{{ title }}</h2>
      <span v-for="note in notes" :key="note">{{ note }}</span>
    </summary>
    <div class="fold__body"><slot /></div>
  </details>
</template>
