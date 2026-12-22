<script setup lang="ts">
/**
 * 邊界旗標與限制說明（tasks T133、T149；FR-061；data-model §2.26.2）。
 * 每個旗標以繁中名稱與說明呈現，受影響欄位只渲染後端 `bazi_affected_fields` 的清單
 * （依 38 項 pointer 標籤，不自行推算依賴、不回顯 pointer 原字串）。
 * 候選命盤的旗標各自列在所屬命盤、限制說明由兩張共用，標題由外層指定。
 */
import { computed } from 'vue';
import type { components } from '../../api/schema.gen';
import {
  BOUNDARY_FLAG_DESCRIPTIONS,
  BOUNDARY_FLAG_LABELS,
  LIMITATION_DESCRIPTIONS,
  LIMITATION_LABELS,
  pointerLabel,
} from '../../labels';
import { useChartScope } from './chartScope';

type BoundaryFlag = components['schemas']['BoundaryFlag'];
type BoundaryFlagExtension = components['schemas']['BoundaryFlagExtension'];
type FlagCode = BoundaryFlag['code'];

export interface BoundaryNoticesProps {
  flags: readonly BoundaryFlag[];
  extensions: readonly BoundaryFlagExtension[];
  limitations: readonly components['schemas']['Limitation'][];
  title?: string;
  titleId?: string;
}

const props = withDefaults(defineProps<BoundaryNoticesProps>(), {
  title: '邊界與限制說明',
  titleId: 'boundary-title',
});
const scope = useChartScope();

interface FlagNotice {
  readonly code: FlagCode;
  readonly pointers: readonly string[];
}

/** 依曆法層旗標次序列出，後接只出現在延伸清單中的旗標。 */
const notices = computed<FlagNotice[]>(() => {
  const codes: FlagCode[] = [];
  for (const item of [...props.flags, ...props.extensions]) {
    if (!codes.includes(item.code)) codes.push(item.code);
  }
  return codes.map((code) => ({
    code,
    pointers: props.extensions.find((ext) => ext.code === code)?.bazi_affected_fields ?? [],
  }));
});
</script>

<template>
  <section
    v-if="notices.length > 0 || limitations.length > 0"
    class="panel boundary"
    :aria-labelledby="scope.labelledBy(titleId)"
  >
    <div class="panel-head">
      <h2 :id="scope.id(titleId)">{{ title }}</h2>
    </div>

    <ul class="boundary__list wrap-by-clause">
      <li v-for="notice in notices" :key="notice.code" :data-flag="notice.code">
        <strong>{{ BOUNDARY_FLAG_LABELS[notice.code] }}</strong>
        <p>{{ BOUNDARY_FLAG_DESCRIPTIONS[notice.code] }}</p>
        <template v-if="notice.pointers.length > 0">
          <p class="boundary__fields-title">受影響的命盤欄位：</p>
          <ul class="boundary__fields">
            <li v-for="(pointer, i) in notice.pointers" :key="i" data-testid="affected-field">
              {{ pointerLabel(pointer) }}
            </li>
          </ul>
        </template>
      </li>
      <li
        v-for="limitation in limitations"
        :key="limitation.code"
        :data-limitation="limitation.code"
      >
        <strong>{{ LIMITATION_LABELS[limitation.code] }}</strong>
        <p>{{ LIMITATION_DESCRIPTIONS[limitation.code] }}</p>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.boundary__list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  gap: 14px;
}

.boundary__list p {
  margin-top: 4px;
  line-height: 1.75;
}

.boundary__fields-title {
  font-size: 14px;
  color: var(--muted);
}

.boundary__fields {
  margin: 4px 0 0;
  padding: 0;
  list-style: none;
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.boundary__fields li {
  padding: 1px 8px;
  border: 1px solid var(--line);
  border-radius: var(--radius-pill);
  font-size: 13.5px;
}
</style>
