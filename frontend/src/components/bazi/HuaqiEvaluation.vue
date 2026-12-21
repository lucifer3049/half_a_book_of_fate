<script setup lang="ts">
/**
 * 化氣判定（tasks T131；FR-058、FR-059；US6 #11）。
 * 每筆列判定標籤（「候選、非定論」）、閘門 (1)–(7) 四態、閘門證據值與正格備選；
 * 不改判干支關係的成化狀態，也不以日主強弱的名稱、量表或圖表呈現。
 */
import type { components } from '../../api/schema.gen';
import {
  GATE_STATE_LABELS,
  GEJU_NAME_LABELS,
  HUAQI_LABEL_LABELS,
  LABEL_CODE_LABELS,
  PILLAR_POSITION_LABELS,
  elementName,
  stemName,
} from '../../labels';

type HuaqiEvaluation = components['schemas']['HuaqiEvaluation'];
type HuaqiGates = components['schemas']['HuaqiGates'];

export interface HuaqiEvaluationProps {
  evaluations: readonly HuaqiEvaluation[];
}

defineProps<HuaqiEvaluationProps>();

const GATE_KEYS: readonly (keyof HuaqiGates)[] = [1, 2, 3, 4, '5a', '5b', 6, 7];

/** 後端以十分之一為單位的十進位值，固定顯示到小數一位。 */
function decimal(value: number): string {
  return value.toFixed(1);
}
</script>

<template>
  <p v-if="evaluations.length === 0" class="huaqi__empty">沒有化氣判定。</p>
  <ol v-else class="huaqi">
    <li
      v-for="(evaluation, index) in evaluations"
      :key="index"
      class="huaqi__item"
      data-testid="huaqi-evaluation"
    >
      <article :aria-label="`化氣判定第 ${index + 1} 筆`">
        <h4 class="huaqi__title">
          {{ stemName(evaluation.day_stem) }}{{ stemName(evaluation.partner.stem) }}化{{
            elementName(evaluation.hua_element)
          }}：{{ HUAQI_LABEL_LABELS[evaluation.label] }}
          <span class="huaqi__tag">{{ LABEL_CODE_LABELS.CANDIDATE_NOT_CONCLUSION }}</span>
        </h4>
        <p class="huaqi__partner">
          日干與{{ PILLAR_POSITION_LABELS[evaluation.partner.position] }}天干{{
            stemName(evaluation.partner.stem)
          }}相合
        </p>

        <h5 class="huaqi__sub">閘門</h5>
        <ul class="huaqi__gates">
          <li v-for="key in GATE_KEYS" :key="key" :data-gate="key">
            ({{ key }}) {{ GATE_STATE_LABELS[evaluation.gates[key].state] }}
          </li>
        </ul>

        <div class="huaqi__evidence" data-testid="gate-evidence">
          <h5 class="huaqi__sub">{{ LABEL_CODE_LABELS.GATE_EVIDENCE }}</h5>
          <dl class="facts">
            <div>
              <dt>化神根</dt>
              <dd>{{ decimal(evaluation.values.hua_root_weight) }}</dd>
            </div>
            <div>
              <dt>日主同我藏干</dt>
              <dd>{{ decimal(evaluation.values.dm_same_element_weight) }}</dd>
            </div>
            <div>
              <dt>化神 E</dt>
              <dd>{{ decimal(evaluation.values.hua_e) }}</dd>
            </div>
          </dl>
        </div>

        <p class="huaqi__alternative">
          正格備選：
          <template v-for="(name, i) in evaluation.regular_alternative.names" :key="name">
            <template v-if="i > 0">、</template>{{ GEJU_NAME_LABELS[name] }}
          </template>
        </p>
      </article>
    </li>
  </ol>
</template>

<style scoped>
.huaqi {
  list-style: none;
  margin: 12px 0 0;
  padding: 0;
  display: grid;
  gap: 16px;
}

.huaqi__item {
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 14px 16px;
  min-width: 0;
}

.huaqi__title {
  font-size: 16px;
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 8px;
}

.huaqi__tag {
  padding: 0 6px;
  border: 1px solid var(--line);
  border-radius: 4px;
  font-size: 13px;
  font-weight: 400;
  color: var(--muted);
}

.huaqi__sub {
  margin-top: 12px;
  font-size: 14.5px;
}

.huaqi__gates {
  list-style: none;
  margin: 6px 0 0;
  padding: 0;
  display: flex;
  flex-wrap: wrap;
  gap: 6px 14px;
}

.huaqi__partner,
.huaqi__alternative,
.huaqi__empty {
  margin-top: 8px;
}
</style>
