<script setup lang="ts">
/**
 * 這張命盤的神煞說明（tasks T362；FR-059、FR-065、FR-092；contracts/ui-content.md §11）。
 * 列出這張命盤查到的每一項神煞，點開才顯示固定的說明；只查表，不依命盤改字，也不寫合起來的結論。
 * 開合用原生的 `<details>`，不記在顯示偏好裡：「全部展開」不動它，重新排盤後整張命盤重建，自然收合。
 */
import { computed } from 'vue';
import type { components } from '../../api/schema.gen';
import {
  PILLAR_POSITION_LABELS,
  SHENSHA_LABELS,
  SHENSHA_NEUTRAL_NOTE,
  SHENSHA_NOTES,
  SHENSHA_NOTES_INTRO,
  SHENSHA_NOTES_TITLE,
  SHENSHA_NOTE_HEADINGS,
} from '../../labels';
import { useChartScope } from './chartScope';
import { uncountedSelfSeatFlags } from './shenshaSelfSeat';

type PillarPosition = components['schemas']['PillarPosition'];
type ShenshaCode = components['schemas']['ShenshaCode'];
type ShenshaSet = components['schemas']['ShenshaSet'];

export interface ShenshaNotesProps {
  shensha: components['schemas']['ShenshaResult'];
}

const props = defineProps<ShenshaNotesProps>();
const scope = useChartScope();

const PILLAR_ORDER: readonly PillarPosition[] = ['year', 'month', 'day', 'hour'];
const SHENSHA_SETS: readonly ShenshaSet[] = ['core', 'extended'];
const HEADINGS = Object.entries(SHENSHA_NOTE_HEADINGS) as [
  keyof typeof SHENSHA_NOTE_HEADINGS,
  string,
][];

const uncountedFlags = computed(() => uncountedSelfSeatFlags(props.shensha));

/** 每一項只列一次：各集合先列命中的，再列只落在本柱的，次序取第一次出現的位置。 */
const codes = computed(() => {
  const found = [...props.shensha.hits, ...uncountedFlags.value];
  const inOrder = SHENSHA_SETS.flatMap((set) => found.filter((item) => item.set === set));
  return [...new Set(inOrder.map((item) => item.code))];
});

function pillarNames(positions: readonly PillarPosition[]): string {
  return PILLAR_ORDER.filter((position) => positions.includes(position))
    .map((position) => PILLAR_POSITION_LABELS[position])
    .join('、');
}

/** 例如「日柱；年柱（落在本柱，不算命中）」。 */
function positionsText(code: ShenshaCode): string {
  const hits = props.shensha.hits.filter((hit) => hit.code === code);
  const flags = uncountedFlags.value.filter((flag) => flag.code === code);
  const texts: string[] = [];
  if (hits.length > 0) texts.push(pillarNames(hits.map((hit) => hit.position)));
  if (flags.length > 0) {
    const pillars = pillarNames(flags.map((flag) => flag.basis_position));
    texts.push(`${pillars}（落在本柱，不算命中）`);
  }
  return texts.join('；');
}
</script>

<template>
  <section
    v-if="codes.length > 0"
    class="shensha-notes"
    :aria-labelledby="scope.labelledBy('shensha-notes-title')"
    data-testid="shensha-notes"
  >
    <h3 :id="scope.id('shensha-notes-title')">{{ SHENSHA_NOTES_TITLE }}</h3>
    <p class="shensha-notes__intro">{{ SHENSHA_NOTES_INTRO }}</p>
    <details v-for="code in codes" :key="code" class="note">
      <summary>
        <span class="note__name">{{ SHENSHA_LABELS[code] }}</span>
        <span class="note__pillars wrap-by-clause">{{ positionsText(code) }}</span>
      </summary>
      <div class="note__body">
        <p class="note__summary">{{ SHENSHA_NOTES[code].summary }}</p>
        <dl>
          <div v-for="[field, heading] in HEADINGS" :key="field">
            <dt>{{ heading }}</dt>
            <dd>{{ SHENSHA_NOTES[code][field] }}</dd>
          </div>
        </dl>
        <p class="note__neutral">{{ SHENSHA_NEUTRAL_NOTE }}</p>
      </div>
    </details>
  </section>
</template>

<style scoped>
.shensha-notes {
  container-type: inline-size;
  margin-top: 18px;
  text-wrap: wrap;
}

.shensha-notes h3 {
  font-size: 16px;
  letter-spacing: 0.08em;
}

.shensha-notes__intro {
  margin-top: 6px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--line);
  font-size: 14px;
  line-height: 1.75;
  color: var(--muted);
}

.note {
  border-bottom: 1px solid var(--line);
}

/* 整列都能點，至少 44px 高；行高不寫 px，只放大文字時才會跟著變高。 */
.note > summary {
  position: relative;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  column-gap: 14px;
  width: auto;
  min-height: 44px;
  padding: 10px 4px 10px 26px;
  line-height: 1.6;
}

.note > summary::-webkit-details-marker {
  display: none;
}

/* 開合的記號：收合時朝右，點開後朝下，對齊第一行；每一項都相同。 */
.note > summary::before {
  content: '';
  position: absolute;
  top: calc(10px + 0.55em);
  left: 4px;
  width: 0.5em;
  height: 0.5em;
  border: solid var(--muted);
  border-width: 0 1.5px 1.5px 0;
  transform: translateX(-0.13em) rotate(-45deg);
}

.note[open] > summary::before {
  transform: translateY(-0.13em) rotate(45deg);
}

.note > summary:hover .note__name {
  color: var(--jade);
}

.note__pillars {
  min-width: 0;
  font: 400 14px / 1.6 var(--sans);
  color: var(--body);
}

.note__body {
  padding: 2px 4px 16px 26px;
  font-size: 14px;
  line-height: 1.75;
}

.note__summary {
  font-size: 15px;
  color: var(--ink);
}

.note dl {
  margin: 10px 0;
  border-block: 1px solid var(--line);
}

.note dl > div {
  padding: 8px 0;
}

.note dl > div + div {
  border-top: 1px dotted var(--line);
}

.note dt {
  font-weight: 600;
  color: var(--heading);
}

.note dd {
  margin: 0;
  color: var(--body);
}

.note__neutral {
  font-size: 13px;
  color: var(--muted);
}

/*
 * 末行不留單字（同命盤其他地方）。`pretty` 會少算行首「「」的寬度，一行只放得下幾個字時會超出區塊，所以
 * 區塊太窄時照一般方式換行。em 依區塊的字級計算，只放大文字時也會改變。
 */
@container (width >= 15em) {
  .shensha-notes > * {
    text-wrap: pretty;
  }
}

/* 寬的區塊：各項的柱位對齊成一欄，小標與內容並排。並列的候選命盤比視窗窄，所以看區塊自己的寬度。 */
@container (width >= 480px) {
  .note__name {
    flex: 0 0 7em;
  }

  .note__pillars {
    flex: 1;
  }

  .note dl > div {
    display: grid;
    grid-template-columns: 5.5em 1fr;
    gap: 12px;
  }
}
</style>
