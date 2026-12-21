<script setup lang="ts">
/**
 * 從格判定（tasks T131；FR-058、FR-059；US6）。
 * 依後端清單逐筆並列（未定主從時不預選、不合併），每筆列判定標籤、主從狀態、閘門 (a)–(g)
 * 四態、閘門證據值與正格備選。F、E、占比只以數字列出並標「閘門證據值」，
 * 不以日主強弱的名稱、量表或圖表呈現。
 */
import type { components } from '../../api/schema.gen';
import {
  CONG_LABEL_LABELS,
  CONG_TYPE_LABELS,
  GATE_STATE_LABELS,
  GEJU_NAME_LABELS,
  LABEL_CODE_LABELS,
  MAIN_STATUS_LABELS,
  PAIRING_GRADE_LABELS,
  PILLAR_POSITION_LABELS,
  YINBI_CONDITION_LABELS,
  elementName,
  stemName,
} from '../../labels';

type CongEvaluation = components['schemas']['CongEvaluation'];
type CongGates = components['schemas']['CongGates'];

export interface CongEvaluationProps {
  evaluations: readonly CongEvaluation[];
}

defineProps<CongEvaluationProps>();

const GATE_KEYS: readonly (keyof CongGates)[] = ['a', 'b', 'c', 'd', 'e', 'f', 'g'];

/** 後端以十分之一為單位的十進位值，固定顯示到小數一位。 */
function decimal(value: number): string {
  return value.toFixed(1);
}

function percent(value: number): string {
  return `${value.toFixed(1)}%`;
}
</script>

<template>
  <p v-if="evaluations.length === 0" class="cong__empty">沒有從格判定。</p>
  <ol v-else class="cong">
    <li
      v-for="evaluation in evaluations"
      :key="`${evaluation.rank}-${evaluation.cong_type}`"
      class="cong__item"
      data-testid="cong-evaluation"
    >
      <article :aria-label="`從格判定第 ${evaluation.rank} 筆`">
        <h4 class="cong__title">
          {{ CONG_TYPE_LABELS[evaluation.cong_type] }}（所從{{
            elementName(evaluation.followed_element)
          }}）：{{ CONG_LABEL_LABELS[evaluation.label] }}
          <span class="cong__tag">{{ LABEL_CODE_LABELS.CANDIDATE_NOT_CONCLUSION }}</span>
        </h4>
        <p class="cong__status">{{ MAIN_STATUS_LABELS[evaluation.main_status] }}</p>

        <p v-if="evaluation.parallel_followers.length > 0" class="cong__parallel">
          並列所從：
          <template v-for="(follower, i) in evaluation.parallel_followers" :key="i">
            <template v-if="i > 0">、</template>
            {{ elementName(follower.element) }}（{{ CONG_TYPE_LABELS[follower.cong_type] }}，E
            {{ decimal(follower.e) }}，占 {{ percent(follower.percent) }}）
          </template>
        </p>

        <h5 class="cong__sub">閘門</h5>
        <ul class="cong__gates">
          <li v-for="key in GATE_KEYS" :key="key" :data-gate="key">
            ({{ key }}) {{ GATE_STATE_LABELS[evaluation.gates[key].state] }}
          </li>
        </ul>

        <div class="cong__evidence" data-testid="gate-evidence">
          <h5 class="cong__sub">{{ LABEL_CODE_LABELS.GATE_EVIDENCE }}</h5>
          <dl class="facts">
            <div>
              <dt>F（日主扶助分）</dt>
              <dd>{{ decimal(evaluation.evidence_values.f.value) }}</dd>
            </div>
            <div>
              <dt>E（五行分）</dt>
              <dd>
                <template v-for="(item, i) in evaluation.evidence_values.e" :key="item.element">
                  <template v-if="i > 0">、</template>{{ elementName(item.element) }}
                  {{ decimal(item.value) }}
                </template>
              </dd>
            </div>
            <div>
              <dt>所從五行占比</dt>
              <dd>{{ percent(evaluation.evidence_values.followed_percent.percent) }}</dd>
            </div>
            <div>
              <dt>扶助占比</dt>
              <dd>{{ percent(evaluation.evidence_values.support_percent.percent) }}</dd>
            </div>
          </dl>
        </div>

        <div
          v-if="evaluation.evidence_values.yinbi_validations.length > 0"
          class="cong__yinbi"
          data-testid="yinbi-validations"
        >
          <h5 class="cong__sub">閘門 (d) 印比合化驗證</h5>
          <ul>
            <li v-for="(validation, i) in evaluation.evidence_values.yinbi_validations" :key="i">
              <template v-for="(stem, j) in validation.stems" :key="j">
                <template v-if="j > 0">、</template>{{ stemName(stem.stem) }}（{{
                  PILLAR_POSITION_LABELS[stem.position]
                }}）
              </template>
              化{{ elementName(validation.hua_element) }}：{{
                PAIRING_GRADE_LABELS[validation.pairing_grade]
              }}
              <ul class="cong__conditions">
                <li v-for="condition in validation.conditions" :key="condition.code">
                  {{ YINBI_CONDITION_LABELS[condition.code] }}：{{
                    GATE_STATE_LABELS[condition.state]
                  }}
                  <template v-for="sub in condition.sub_items" :key="sub.code">
                    ；{{ YINBI_CONDITION_LABELS[sub.code] }}：{{ GATE_STATE_LABELS[sub.state] }}
                  </template>
                </li>
              </ul>
            </li>
          </ul>
        </div>

        <p class="cong__alternative">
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
.cong {
  list-style: none;
  margin: 12px 0 0;
  padding: 0;
  display: grid;
  gap: 16px;
}

.cong__item {
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 14px 16px;
  min-width: 0;
}

.cong__title {
  font-size: 16px;
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 8px;
}

.cong__tag {
  padding: 0 6px;
  border: 1px solid var(--line);
  border-radius: 4px;
  font-size: 13px;
  font-weight: 400;
  color: var(--muted);
}

.cong__sub {
  margin-top: 12px;
  font-size: 14.5px;
}

.cong__gates {
  list-style: none;
  margin: 6px 0 0;
  padding: 0;
  display: flex;
  flex-wrap: wrap;
  gap: 6px 14px;
}

.cong__conditions {
  padding-left: 1.2em;
  font-size: 14px;
}

.cong__status,
.cong__parallel,
.cong__alternative,
.cong__empty {
  margin-top: 8px;
}
</style>
