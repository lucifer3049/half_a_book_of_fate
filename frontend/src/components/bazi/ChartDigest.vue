<script setup lang="ts">
/**
 * 摘要卡（tasks T276；FR-078、FR-079；US10 #3、#6、#8；contracts/ui-content.md §2）：日主、生肖、
 * 星座、目前大運、今年流年。只把後端代碼換成名稱；目前大運與今年流年看裝置的時刻，不跟著選擇走。
 */
import { computed } from 'vue';
import type { components } from '../../api/schema.gen';
import {
  ATTRIBUTION_KIND_LABELS,
  SEGMENT_STATUS_LABELS,
  elementName,
  ganzhiName,
  stemName,
  sunSignName,
  zodiacName,
} from '../../labels';
import { useChartScope } from './chartScope';
import { currentLuck } from './luckSelection';
import Undetermined from './Undetermined.vue';

const props = defineProps<{ chart: components['schemas']['BaziChart'] }>();
const scope = useChartScope();

interface DigestItem {
  readonly term: string;
  /** null 表示無法判定，原因依 `path` 查。 */
  readonly value: string | null;
  readonly note?: string;
  readonly path: string;
}

const TERMS = [
  { term: '日主', text: '日柱的天干，八字用它代表本人。' },
  {
    term: '生肖',
    text: '這裡以立春換年，是八字現代常見做法；民間多從農曆正月初一換。',
  },
  { term: '星座', text: '依出生時太陽的位置，每 30 度一座；和八字無關，只供對照。' },
  { term: '大運、流年', text: '大運十年一組，流年一年一組，用來標記時間。' },
] as const;

const natalItems = computed<DigestItem[]>(() => {
  const { day_master: dayMaster, zodiac_branch: zodiac, sun_signs: signs } = props.chart;
  return [
    {
      term: '日主',
      value: dayMaster && stemName(dayMaster.stem) + elementName(dayMaster.element),
      path: '/day_master',
    },
    {
      term: '生肖',
      value: zodiac === null ? null : zodiacName(zodiac),
      note: '以立春換年',
      path: '/zodiac_branch',
    },
    {
      term: '星座',
      value: signs.map(sunSignName).join('或'),
      note: signs.length > 1 ? '可能的時間內有節氣交接' : '',
      path: '/sun_signs',
    },
  ];
});

type CurrentLuck = NonNullable<ReturnType<typeof currentLuck>>['luck'];

function luckItem(luck: CurrentLuck): Omit<DigestItem, 'term' | 'path'> {
  if (luck === 'undetermined') return { value: SEGMENT_STATUS_LABELS.undetermined };
  if (luck === 'childhood') return { value: ATTRIBUTION_KIND_LABELS.childhood };
  const step = props.chart.dayun?.steps.find((item) => item.step === luck);
  if (!step) return { value: ATTRIBUTION_KIND_LABELS.out_of_range };
  const { start, end } = step.year_range;
  // 只知範圍時取最早的起訖；完整範圍列在大運區塊。
  const about = start.is_unique && end.is_unique ? '' : '約 ';
  return {
    value: ganzhiName(step.ganzhi),
    note: `${about}${start.earliest}–${end.earliest} 年`,
  };
}

/** 裝置的年份不在流年清單時沒有這兩項。 */
const currentItems = computed<DigestItem[]>(() => {
  const luck = { term: '目前大運', path: '/dayun' };
  const year = { term: '今年流年', path: '/liunian' };
  if (!props.chart.liunian) {
    return [
      { ...luck, value: null },
      { ...year, value: null },
    ];
  }
  const current = currentLuck(props.chart.liunian);
  if (!current) return [];
  return [
    { ...luck, ...luckItem(current.luck) },
    {
      ...year,
      value: ganzhiName(current.entry.ganzhi),
      note: `${current.entry.year} 年，立春起`,
    },
  ];
});
</script>

<template>
  <section
    class="panel digest"
    data-testid="chart-digest"
    :aria-labelledby="scope.labelledBy('digest-title')"
  >
    <h2 :id="scope.id('digest-title')">摘要</h2>
    <dl class="digest__facts">
      <div v-for="item in [...natalItems, ...currentItems]" :key="item.term">
        <dt>{{ item.term }}</dt>
        <dd v-if="item.value === null">
          <Undetermined
            class="digest__undetermined"
            :fields="chart.undetermined_fields"
            :path="item.path"
          />
        </dd>
        <dd v-else>
          {{ item.value }} <small v-if="item.note">{{ item.note }}</small>
        </dd>
      </div>
    </dl>
    <details class="digest__terms">
      <summary>這些是什麼？</summary>
      <dl>
        <div v-for="{ term, text } in TERMS" :key="term">
          <dt>{{ term }}</dt>
          <dd>{{ text }}</dd>
        </div>
      </dl>
    </details>
  </section>
</template>

<style scoped>
.digest {
  container-type: inline-size;
}

.digest h2 {
  font-size: 21px;
  letter-spacing: 0.12em;
}

.digest__facts {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1px;
  margin: 14px 0 0;
  border: 1px solid var(--line);
  border-radius: 12px;
  background: var(--line);
  overflow: hidden;
}

.digest__facts > div {
  padding: 10px 12px;
  background: var(--panel);
}

/* 兩欄時項目是單數，第一項占滿一列。 */
.digest__facts > div:first-child {
  grid-column: 1 / -1;
}

.digest__facts dt {
  font-size: 13px;
  letter-spacing: 0.06em;
  color: var(--muted);
}

.digest__facts dd {
  margin: 2px 0 0;
  font: 600 18px / 1.5 var(--serif);
  color: var(--heading);
}

.digest__facts small,
.digest__undetermined {
  font: 400 13px / 1.5 var(--sans);
  color: var(--muted);
}

.digest__facts small {
  display: block;
}

.digest__terms {
  margin-top: 12px;
}

.digest__terms dl {
  display: grid;
  gap: 8px;
  margin: 8px 0 0;
  font-size: 14.5px;
  line-height: 1.75;
}

.digest__terms dt {
  font-weight: 600;
  color: var(--heading);
}

.digest__terms dd {
  margin: 0;
}

@container (width >= 620px) {
  .digest__facts {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  .digest__facts:has(> :nth-child(5)) {
    grid-template-columns: repeat(5, minmax(0, 1fr));
  }

  .digest__facts > div:first-child {
    grid-column: auto;
  }

  .digest__facts > div {
    padding: 12px 16px;
  }

  .digest__terms dl > div {
    display: grid;
    grid-template-columns: 7.5em minmax(0, 1fr);
    gap: 12px;
  }
}
</style>
