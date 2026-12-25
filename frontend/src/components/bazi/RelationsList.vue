<script setup lang="ts">
/**
 * 干支關係與原局伏吟（tasks T130、T149；FR-037、FR-055、FR-058）。
 * 一般關係與原局伏吟分開呈現；僅做代碼對照，不含成化分級或吉凶標籤。
 */
import type { components } from '../../api/schema.gen';
import {
  FUYIN_TYPE_LABELS,
  PILLAR_POSITION_LABELS,
  RELATION_TYPE_LABELS,
  TRANSFORMATION_STATUS_LABELS,
  branchName,
  elementName,
  emptyListText,
  stemName,
} from '../../labels';
import BasisNote from './BasisNote.vue';
import { useChartScope } from './chartScope';

type Member = components['schemas']['Member'];

export interface RelationsListProps {
  relations: components['schemas']['RelationsResult'];
  fuyinMarks: readonly components['schemas']['FuyinMark'][];
  partialBasis?: readonly components['schemas']['PartialBasis'][];
}

withDefaults(defineProps<RelationsListProps>(), { partialBasis: () => [] });
const scope = useChartScope();

function formatMember(member: Member): string {
  const posLabel = member.position ? PILLAR_POSITION_LABELS[member.position] : '';
  const char = member.kind === 'stem' ? stemName(member.value) : branchName(member.value);
  return `${posLabel}${char}`;
}
</script>

<template>
  <section class="panel" :aria-labelledby="scope.labelledBy('relations-title')">
    <div class="panel-head">
      <h2 :id="scope.id('relations-title')">干支關係與伏吟</h2>
    </div>
    <details class="term-guide">
      <summary>合、會與虛拱的差別</summary>
      <dl>
        <div>
          <dt>五合與六合</dt>
          <dd>五合看兩個天干，六合看兩個地支。「化五行候選」只列出可能轉化的五行。</dd>
        </div>
        <div>
          <dt>三合與三會</dt>
          <dd>
            三合取同一五行的長生、帝旺、墓三個地支，例如申、子、辰。三會取同一季節的三個地支，例如春季的寅、卯、辰。
          </dd>
        </div>
        <div>
          <dt>半合</dt>
          <dd>三合中只出現兩支，且含帝旺那一支。以申、子、辰為例，申子是生半合，子辰是墓半合。</dd>
        </div>
        <div>
          <dt>拱合</dt>
          <dd>
            三合中缺了帝旺那一支。例如只有申和辰，就稱為拱合。缺少的子標為「虛拱」，不算入原局。
          </dd>
        </div>
      </dl>
    </details>

    <div class="rel-section" data-relations-general>
      <h3 class="rel-subtitle">一般干支關係</h3>
      <BasisNote :partial-basis="partialBasis" />
      <ul v-if="relations.items.length > 0" class="rel-list">
        <li
          v-for="(item, idx) in relations.items"
          :key="`${item.rule_code}-${idx}`"
          class="rel-item"
          data-relation-item
        >
          <div class="rel-main">
            <strong class="rel-type">{{ RELATION_TYPE_LABELS[item.type] }}</strong>
            <span class="rel-members">{{ item.members.map(formatMember).join('、') }}</span>
            <span class="rel-tag">{{ item.is_adjacent ? '相鄰' : '非相鄰' }}</span>
          </div>
          <div class="rel-details">
            <span v-if="item.virtual_branch !== null" class="rel-detail">
              虛拱：{{ branchName(item.virtual_branch) }}
            </span>
            <span v-if="item.transform_element_candidate !== null" class="rel-detail">
              化五行候選：{{ elementName(item.transform_element_candidate) }}
            </span>
            <span v-if="item.transformation_status !== null" class="rel-detail">
              {{ TRANSFORMATION_STATUS_LABELS[item.transformation_status] }}
            </span>
          </div>
        </li>
      </ul>
      <p v-else class="empty-note">{{ emptyListText('一般干支關係', partialBasis) }}</p>
    </div>

    <div class="rel-section" data-relations-fuyin>
      <h3 class="rel-subtitle">原局伏吟</h3>
      <BasisNote :partial-basis="partialBasis" />
      <p class="chart-note">
        出生時的四柱稱為原局。兩柱的天干和地支都相同，稱為原局伏吟。地支相同、天干不同，則稱為支伏吟。
      </p>
      <ul v-if="fuyinMarks.length > 0" class="rel-list">
        <li
          v-for="(mark, idx) in fuyinMarks"
          :key="`${mark.rule_code}-${idx}`"
          class="rel-item"
          data-fuyin-item
        >
          <div class="rel-main">
            <strong class="rel-type">{{ FUYIN_TYPE_LABELS[mark.type] }}</strong>
            <span class="rel-members">
              {{ mark.positions.map((pos) => PILLAR_POSITION_LABELS[pos]).join('、') }}
            </span>
          </div>
        </li>
      </ul>
      <p v-else class="empty-note">{{ emptyListText('伏吟', partialBasis) }}</p>
    </div>
  </section>
</template>

<style scoped>
.rel-section + .rel-section {
  margin-top: 18px;
  padding-top: 16px;
  border-top: 1px solid var(--line);
}

.rel-subtitle {
  font-size: 16px;
  margin-bottom: 10px;
  color: var(--heading);
}

.rel-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.rel-item {
  padding: 10px 12px;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background: var(--surface);
  font-size: 14px;
}

.rel-main {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 8px;
}

.rel-type {
  font: 600 15px var(--serif);
  color: var(--heading);
}

.rel-members {
  color: var(--body);
}

.rel-tag {
  font-size: 12.5px;
  color: var(--muted);
  padding: 1px 8px;
  border-radius: var(--radius-pill);
  background: var(--pill);
}

.rel-details {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 14px;
  margin-top: 4px;
  font-size: 13px;
  color: var(--muted);
}

.empty-note {
  font-size: 14px;
  color: var(--muted);
}
</style>
