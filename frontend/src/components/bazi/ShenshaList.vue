<script setup lang="ts">
/**
 * 神煞清單（tasks T130、T149、T301；FR-037、FR-058、FR-064、FR-065、FR-086；SC-021；
 * contracts/ui-content.md §8）。
 * 核心集與擴充集分組呈現，視覺樣式完全一致、無警示色與警告圖示；
 * 落在本柱而不算命中的另列一區，該柱已有同一命中者不列，全部如此時整區不出現；每項固定附「傳統象徵說法，僅供文化參考」。
 */
import { computed } from 'vue';
import type { components } from '../../api/schema.gen';
import {
  LABEL_CODE_LABELS,
  PILLAR_POSITION_LABELS,
  SHENSHA_BASIS_LABELS,
  SHENSHA_LABELS,
  SHENSHA_METHOD_VERSION_LABELS,
  SHENSHA_NEUTRAL_NOTE,
  SHENSHA_NOTE_LABELS,
  SHENSHA_SET_LABELS,
  SOURCE_GROUP_LABELS,
  emptyListText,
} from '../../labels';
import BasisNote from './BasisNote.vue';
import { useChartScope } from './chartScope';
import { uncountedSelfSeatFlags } from './shenshaSelfSeat';

type ShenshaHit = components['schemas']['ShenshaHit'];
type ShenshaSet = components['schemas']['ShenshaSet'];

export interface ShenshaListProps {
  shensha: components['schemas']['ShenshaResult'];
  partialBasis?: readonly components['schemas']['PartialBasis'][];
}

const props = withDefaults(defineProps<ShenshaListProps>(), { partialBasis: () => [] });
const scope = useChartScope();

interface HitGroup {
  readonly set: ShenshaSet;
  readonly title: string;
  readonly emptyText: string;
  readonly items: readonly ShenshaHit[];
}

const hitGroups = computed<readonly HitGroup[]>(() => {
  const coreHits = props.shensha.hits.filter((hit) => hit.set === 'core');
  const groups: HitGroup[] = [
    {
      set: 'core',
      title: SHENSHA_SET_LABELS.core,
      emptyText: emptyListText('核心集命中', props.partialBasis),
      items: coreHits,
    },
  ];
  if (props.shensha.set === 'extended') {
    const extendedHits = props.shensha.hits.filter((hit) => hit.set === 'extended');
    groups.push({
      set: 'extended',
      title: SHENSHA_SET_LABELS.extended,
      emptyText: emptyListText('擴充集命中', props.partialBasis),
      items: extendedHits,
    });
  }
  return groups;
});

const uncountedFlags = computed(() => uncountedSelfSeatFlags(props.shensha));
/** 後端沒有給旗標時寫空清單；有旗標但各柱都已有同一命中時不寫，避免說成沒有。 */
const showsSelfSeat = computed(
  () => uncountedFlags.value.length > 0 || props.shensha.self_seat_flags.length === 0,
);

function basisLabels(hit: ShenshaHit): string {
  if (hit.grounds.length > 1) {
    const seen = new Set<string>();
    const labels: string[] = [];
    for (const ground of hit.grounds) {
      const label = SHENSHA_BASIS_LABELS[ground.basis];
      if (!seen.has(label)) {
        seen.add(label);
        labels.push(label);
      }
    }
    return labels.join('、');
  }
  return SHENSHA_BASIS_LABELS[hit.basis];
}

function sourceGroupText(hit: ShenshaHit): string | null {
  if (hit.year_day_both) {
    return '年日同見';
  }
  if (hit.source_groups.length > 0) {
    return hit.source_groups.map((group) => SOURCE_GROUP_LABELS[group]).join('、');
  }
  return null;
}
</script>

<template>
  <section class="panel" :aria-labelledby="scope.labelledBy('shensha-title')">
    <div class="panel-head">
      <h2 :id="scope.id('shensha-title')">神煞</h2>
      <span class="shensha-badge">
        {{ LABEL_CODE_LABELS[shensha.label_code] }}・{{ SHENSHA_SET_LABELS[shensha.set] }}
      </span>
    </div>
    <BasisNote :partial-basis="partialBasis" />

    <div
      v-for="group in hitGroups"
      :key="group.set"
      class="shensha-section"
      :data-shensha-group="group.set"
    >
      <h3 class="shensha-subtitle">{{ group.title }}</h3>
      <ul v-if="group.items.length > 0" class="shensha-list">
        <li
          v-for="(hit, idx) in group.items"
          :key="`${hit.code}-${hit.position}-${idx}`"
          class="shensha-item"
          data-shensha-item
        >
          <div class="shensha-head">
            <strong class="shensha-name" data-shensha-name>{{ SHENSHA_LABELS[hit.code] }}</strong>
            <span class="shensha-pos">{{ PILLAR_POSITION_LABELS[hit.position] }}</span>
          </div>
          <div class="shensha-meta">
            <span>{{ basisLabels(hit) }}</span>
            <span v-if="sourceGroupText(hit)">{{ sourceGroupText(hit) }}</span>
            <span v-if="hit.method_version">
              {{ SHENSHA_METHOD_VERSION_LABELS[hit.method_version] }}
            </span>
            <span v-if="hit.is_day_stem_hit">日上見</span>
            <span v-if="hit.is_self_seat">落在本柱</span>
            <span v-for="noteCode in hit.note_codes" :key="noteCode">
              {{ SHENSHA_NOTE_LABELS[noteCode] }}
            </span>
          </div>
          <p class="shensha-note" data-shensha-note>{{ SHENSHA_NEUTRAL_NOTE }}</p>
        </li>
      </ul>
      <p v-else class="empty-note">{{ group.emptyText }}</p>
    </div>

    <div v-if="showsSelfSeat" class="shensha-section" data-shensha-self-seat>
      <h3 class="shensha-subtitle">落在本柱（不算命中）</h3>
      <ul v-if="uncountedFlags.length > 0" class="shensha-list">
        <li
          v-for="(flag, idx) in uncountedFlags"
          :key="`${flag.code}-${flag.basis_position}-${idx}`"
          class="shensha-item"
          data-shensha-flag
        >
          <div class="shensha-head">
            <strong class="shensha-name">{{ SHENSHA_LABELS[flag.code] }}</strong>
            <span class="shensha-pos">{{ PILLAR_POSITION_LABELS[flag.basis_position] }}</span>
          </div>
          <div class="shensha-meta">
            <span>落在本柱（未計為命中）</span>
            <span v-if="flag.source_group">{{ SOURCE_GROUP_LABELS[flag.source_group] }}</span>
            <span v-if="flag.method_version">
              {{ SHENSHA_METHOD_VERSION_LABELS[flag.method_version] }}
            </span>
          </div>
          <p class="shensha-note">{{ SHENSHA_NEUTRAL_NOTE }}</p>
        </li>
      </ul>
      <p v-else class="empty-note">{{ emptyListText('落在本柱的神煞', partialBasis) }}</p>
    </div>
  </section>
</template>

<style scoped>
.shensha-badge {
  display: inline-block;
  padding: 2px 10px;
  border-radius: var(--radius-pill);
  background: var(--pill);
  border: 1px solid var(--line);
  font-size: 13px;
  color: var(--ink);
}

.shensha-section + .shensha-section {
  margin-top: 18px;
  padding-top: 16px;
  border-top: 1px solid var(--line);
}

.shensha-subtitle {
  font-size: 16px;
  margin-bottom: 10px;
  color: var(--heading);
}

.shensha-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.shensha-item {
  padding: 10px 12px;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background-color: var(--surface);
  color: var(--body);
  font-size: 14px;
  font-weight: 400;
}

.shensha-head {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 8px;
}

.shensha-name {
  font: 600 15px var(--serif);
  color: var(--heading);
}

.shensha-pos {
  font-size: 13px;
  color: var(--ink);
  padding: 1px 8px;
  border-radius: var(--radius-pill);
  background: var(--pill);
}

.shensha-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 12px;
  margin-top: 4px;
  font-size: 13px;
  color: var(--muted);
}

.shensha-note {
  margin-top: 4px;
  font-size: 12.5px;
  font-weight: 400;
  color: var(--muted);
}

.empty-note {
  font-size: 14px;
  color: var(--muted);
}
</style>
