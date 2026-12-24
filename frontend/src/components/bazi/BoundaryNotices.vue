<script setup lang="ts">
/**
 * 邊界旗標與限制說明（tasks T133、T149、T219；FR-061、FR-073；data-model §2.26.2）。
 * 每個旗標以繁中名稱與說明呈現，受影響欄位只渲染後端 `bazi_affected_fields` 的清單
 * （依 41 項 pointer 標籤，不自行推算依賴、不回顯 pointer 原字串），收在預設收合的清單。
 * 哪些直接顯示、哪些放進階資料，以及標題，都由外層決定。
 */
import { computed } from 'vue';
import type { components } from '../../api/schema.gen';
import {
  BOUNDARY_FLAG_DESCRIPTIONS,
  BOUNDARY_FLAG_LABELS,
  LIMITATION_DESCRIPTIONS,
  LIMITATION_LABELS,
  NEAR_SHICHEN_SOLAR_DESCRIPTION,
  pointerLabel,
} from '../../labels';
import { useChartScope } from './chartScope';
import { changedPillars } from './trueSolarTime';

type BoundaryFlag = components['schemas']['BoundaryFlag'];
type BoundaryFlagExtension = components['schemas']['BoundaryFlagExtension'];
type FlagCode = BoundaryFlag['code'];

export interface BoundaryNoticesProps {
  flags: readonly BoundaryFlag[];
  extensions: readonly BoundaryFlagExtension[];
  limitations: readonly components['schemas']['Limitation'][];
  /** 後端回報已換算成太陽時間。 */
  isSolarTimeApplied?: boolean;
  title?: string;
  titleId?: string;
}

const props = withDefaults(defineProps<BoundaryNoticesProps>(), {
  isSolarTimeApplied: false,
  title: '邊界與限制說明',
  titleId: 'boundary-title',
});
const scope = useChartScope();

interface FlagNotice {
  readonly code: FlagCode;
  readonly title: string;
  readonly description: string;
  readonly pointers: readonly string[];
}

/** 依曆法層旗標次序列出，後接只出現在延伸清單中的旗標。 */
const notices = computed<FlagNotice[]>(() => {
  const codes: FlagCode[] = [];
  for (const item of [...props.flags, ...props.extensions]) {
    if (!codes.includes(item.code)) codes.push(item.code);
  }
  return codes.map((code) => {
    const pointers =
      props.extensions.find((extension) => extension.code === code)?.bazi_affected_fields ?? [];
    // 一般的標籤寫「會改變結果」，四柱都不變時不成立（FR-073）。
    if (code === 'TRUE_SOLAR_TIME_SENSITIVE' && changedPillars(pointers).length === 0) {
      return {
        code,
        title: '太陽時間換算',
        description: '換成出生地的太陽時間，四柱不變。',
        pointers,
      };
    }
    const isNearShichenOnSolarTime = code === 'NEAR_SHICHEN_BOUNDARY' && props.isSolarTimeApplied;
    return {
      code,
      title: BOUNDARY_FLAG_LABELS[code],
      description: isNearShichenOnSolarTime
        ? NEAR_SHICHEN_SOLAR_DESCRIPTION
        : BOUNDARY_FLAG_DESCRIPTIONS[code],
      pointers,
    };
  });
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
        <strong>{{ notice.title }}</strong>
        <p>{{ notice.description }}</p>
        <details v-if="notice.pointers.length > 0">
          <!-- 各旗標的標題看起來相同，螢幕閱讀器另外念出是哪一個旗標、哪一張命盤。 -->
          <summary>
            哪些內容可能不同<span class="sr-only">：{{ scope.label(notice.title) }}</span>
          </summary>
          <ul class="field-tags">
            <li v-for="(pointer, i) in notice.pointers" :key="i" data-testid="affected-field">
              {{ pointerLabel(pointer) }}
            </li>
          </ul>
        </details>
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

.boundary__list details {
  margin-top: 4px;
}
</style>
