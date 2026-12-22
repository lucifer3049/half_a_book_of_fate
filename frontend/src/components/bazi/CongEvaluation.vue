<script setup lang="ts">
/**
 * 從格判定（tasks T131、T149；FR-027、FR-058、FR-059、FR-060；US6）。
 * 依後端清單逐筆並列（未定主從時不預選、不合併），每筆列判定標籤、主從狀態、閘門 (a)–(g)
 * 四態、閘門證據值與正格備選。F、E、占比只以數字列出並標「閘門證據值」，
 * 不以日主強弱的名稱、量表或圖表呈現。缺柱時標籤只是上限，無法判定的項目各自寫明原因。
 */
import type { components } from '../../api/schema.gen';
import {
  CONG_LABEL_LABELS,
  CONG_TYPE_LABELS,
  GATE_STATE_LABELS,
  LABEL_CODE_LABELS,
  MAIN_STATUS_LABELS,
  PAIRING_GRADE_LABELS,
  PILLAR_POSITION_LABELS,
  YINBI_CONDITION_LABELS,
  ceilingLabel,
  elementName,
  gejuNames,
  stemName,
} from '../../labels';
import { useChartScope } from './chartScope';
import Undetermined from './Undetermined.vue';

type CongEvaluation = components['schemas']['CongEvaluation'];
type CongGates = components['schemas']['CongGates'];
type ParallelFollower = components['schemas']['ParallelFollower'];
type YinbiValidation = components['schemas']['YinbiCombinationValidation'];

export interface CongEvaluationProps {
  evaluations: readonly CongEvaluation[];
  partialBasis?: readonly components['schemas']['PartialBasis'][];
  undeterminedFields?: readonly components['schemas']['UndeterminedField'][];
}

const props = withDefaults(defineProps<CongEvaluationProps>(), {
  partialBasis: () => [],
  undeterminedFields: () => [],
});
const scope = useChartScope();

const GATE_KEYS: readonly (keyof CongGates)[] = ['a', 'b', 'c', 'd', 'e', 'f', 'g'];

/** 「不入從」已經確定，不是上限，照寫。 */
function labelText(evaluation: CongEvaluation): string {
  const label = CONG_LABEL_LABELS[evaluation.label];
  return evaluation.is_partial && evaluation.label !== 'not_cong'
    ? ceilingLabel(label, props.partialBasis)
    : label;
}

/** 後端以十分之一為單位的十進位值，固定顯示到小數一位。 */
function decimal(value: number): string {
  return value.toFixed(1);
}

function percent(value: number): string {
  return `${value.toFixed(1)}%`;
}

/** 例如「木（從財，E 3.0，占 20.0%）」。 */
function followerText({ element, cong_type: type, e, percent: share }: ParallelFollower): string {
  return `${elementName(element)}（${CONG_TYPE_LABELS[type]}，E ${decimal(e)}，占 ${percent(share)}）`;
}

/** 例如「丁（年柱）、壬（月柱）化木」。 */
function combinationText({ stems, hua_element: huaElement }: YinbiValidation): string {
  const names = stems.map(
    ({ stem, position }) => `${stemName(stem)}（${PILLAR_POSITION_LABELS[position]}）`,
  );
  return `${names.join('、')}化${elementName(huaElement)}`;
}

/** 印比合化驗證在 `undetermined_fields` 的路徑；兩個索引都是後端清單的索引。 */
function validationPath(evaluationIndex: number, validationIndex: number): string {
  return `/geju/cong_evaluations/${evaluationIndex}/evidence_values/yinbi_validations/${validationIndex}`;
}
</script>

<template>
  <p v-if="evaluations.length === 0" class="cong__empty">沒有從格判定。</p>
  <ol v-else class="cong">
    <li
      v-for="(evaluation, index) in evaluations"
      :key="`${evaluation.rank}-${evaluation.cong_type}`"
      class="cong__item"
      data-testid="cong-evaluation"
    >
      <article :aria-label="scope.label(`從格判定第 ${evaluation.rank} 筆`)">
        <h4 class="cong__title">
          {{ CONG_TYPE_LABELS[evaluation.cong_type] }}（所從{{
            elementName(evaluation.followed_element)
          }}）：{{ labelText(evaluation) }}
          <span class="cong__tag">{{ LABEL_CODE_LABELS.CANDIDATE_NOT_CONCLUSION }}</span>
        </h4>
        <p class="cong__status">{{ MAIN_STATUS_LABELS[evaluation.main_status] }}</p>

        <p v-if="evaluation.parallel_followers.length > 0" class="cong__parallel">
          並列所從：{{ evaluation.parallel_followers.map(followerText).join('、') }}
        </p>

        <h5 class="cong__sub">閘門</h5>
        <ul class="cong__gates">
          <li v-for="key in GATE_KEYS" :key="key" :data-gate="key">
            ({{ key }})
            <Undetermined
              v-if="evaluation.gates[key].state === 'undeterminable'"
              :fields="undeterminedFields"
              :path="`/geju/cong_evaluations/${index}/gates/${key}`"
            />
            <template v-else>{{ GATE_STATE_LABELS[evaluation.gates[key].state] }}</template>
          </li>
        </ul>
        <p v-if="evaluation.is_yin_stem_following_trend === null" class="cong__trend">
          <Undetermined
            :fields="undeterminedFields"
            :path="`/geju/cong_evaluations/${index}/is_yin_stem_following_trend`"
            subject="陰干從勢"
          />
        </p>

        <div class="cong__evidence" data-testid="gate-evidence">
          <h5 class="cong__sub">{{ LABEL_CODE_LABELS.GATE_EVIDENCE }}</h5>
          <dl class="facts">
            <div>
              <dt>F（日主扶助分）</dt>
              <dd>{{ decimal(evaluation.evidence_values.f.value) }}</dd>
            </div>
            <div>
              <dt>E（五行分）</dt>
              <dd class="cong__elements">
                <template v-for="(item, i) in evaluation.evidence_values.e" :key="item.element">
                  <template v-if="i > 0">、</template>
                  <span class="cong__element">
                    {{ elementName(item.element) }} {{ decimal(item.value) }}
                  </span>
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
              {{ combinationText(validation) }}：<Undetermined
                v-if="validation.pairing_grade === 'undeterminable'"
                :fields="undeterminedFields"
                :path="`${validationPath(index, i)}/pairing_grade`"
              />
              <template v-else>{{ PAIRING_GRADE_LABELS[validation.pairing_grade] }}</template>
              <ul class="cong__conditions">
                <li v-for="(condition, c) in validation.conditions" :key="condition.code">
                  {{ YINBI_CONDITION_LABELS[condition.code] }}：<Undetermined
                    v-if="condition.state === 'undeterminable'"
                    :fields="undeterminedFields"
                    :path="`${validationPath(index, i)}/conditions/${c}`"
                  />
                  <template v-else>{{ GATE_STATE_LABELS[condition.state] }}</template>
                  <template v-for="sub in condition.sub_items" :key="sub.code">
                    {{ `；${YINBI_CONDITION_LABELS[sub.code]}：${GATE_STATE_LABELS[sub.state]}` }}
                  </template>
                </li>
              </ul>
            </li>
          </ul>
        </div>

        <p class="cong__alternative">
          正格備選：{{ gejuNames(evaluation.regular_alternative.names) }}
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
  /* 上限的寫法較長：從括號處換行，不斷在標籤中間。 */
  word-break: keep-all;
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
  margin: 12px 0 6px;
  font-size: 14.5px;
}

.cong__gates {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-wrap: wrap;
  gap: 6px 14px;
}

/* 附原因的項目長短差很多，改排成欄才對得齊。 */
.cong__gates:has([data-undetermined]) {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
}

/* 由前往後排滿，每行筆數才一致。 */
.cong__elements {
  text-wrap: wrap;
}

.cong__element {
  white-space: nowrap;
}

.cong__conditions {
  padding-left: 1.2em;
  font-size: 14px;
}

.cong__status,
.cong__trend,
.cong__parallel,
.cong__alternative,
.cong__empty {
  margin-top: 8px;
}
</style>
