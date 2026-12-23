<script setup lang="ts">
/**
 * 格局名稱與候選（tasks T131、T149；FR-037、FR-058、FR-059、FR-060、FR-064；US6）。
 * 只把後端 `GejuResult` 的代碼換成繁中名稱並排版；不判定、不選定主格，
 * 不呈現成敗、清濁、用神、喜忌或日主強弱。日主無法判定時整個區塊只寫原因。
 */
import { computed } from 'vue';
import type { components } from '../../api/schema.gen';
import {
  CONFIDENCE_LABELS,
  GEJU_CATEGORY_LABELS,
  GEJU_EXCEPTION_LABELS,
  GEJU_NAME_LABELS,
  LABEL_CODE_LABELS,
  LU_REN_JIE_LABELS,
  PILLAR_POSITION_LABELS,
  QI_POSITION_LABELS,
  RELATION_TYPE_LABELS,
  TEN_GOD_LABELS,
  ZAQI_GROUND_KIND_LABELS,
  branchName,
  gejuNames,
  stemName,
} from '../../labels';
import BasisNote from './BasisNote.vue';
import { useChartScope } from './chartScope';
import CongEvaluation from './CongEvaluation.vue';
import HuaqiEvaluation from './HuaqiEvaluation.vue';
import Undetermined from './Undetermined.vue';

type MonthOrderGeju = components['schemas']['MonthOrderGeju'];
type MonthOrderBasis = components['schemas']['MonthOrderBasis'];
type ZaqiCandidate = components['schemas']['ZaqiCandidate'];
type ZaqiGround = components['schemas']['ZaqiGround'];
type PillarPosition = components['schemas']['PillarPosition'];

export interface GejuPanelProps {
  geju: components['schemas']['GejuResult'] | null;
  partialBasis?: readonly components['schemas']['PartialBasis'][];
  undeterminedFields?: readonly components['schemas']['UndeterminedField'][];
}

const props = withDefaults(defineProps<GejuPanelProps>(), {
  partialBasis: () => [],
  undeterminedFields: () => [],
});
const scope = useChartScope();

const basis = computed(() => props.geju?.month_order.basis ?? null);

/** 例如「七殺格」「月劫格（建祿月劫）」。 */
function monthGejuText({ names, category }: MonthOrderGeju): string {
  return gejuNames(names) + (category ? `（${GEJU_CATEGORY_LABELS[category]}）` : '');
}

/** 例如「巳」「午（刃位）」。 */
function monthBranchText({ month_branch: branch, lu_ren_jie_position: position }: MonthOrderBasis) {
  return branchName(branch) + (position ? `（${LU_REN_JIE_LABELS[position]}位）` : '');
}

/** 例如「丙（本氣）・七殺」。 */
function hiddenStemText(stem: number, { qi_position: qi, ten_god: tenGod }: MonthOrderBasis) {
  const position = qi ? `（${QI_POSITION_LABELS[qi]}）` : '';
  return stemName(stem) + position + (tenGod ? `・${TEN_GOD_LABELS[tenGod]}` : '');
}

/** 雜氣候選格名後面的說明，例如「丁（中氣）・偏印」。 */
function candidateText(candidate: ZaqiCandidate): string {
  const parts = [
    `${stemName(candidate.hidden_stem)}（${QI_POSITION_LABELS[candidate.qi_position]}）`,
    TEN_GOD_LABELS[candidate.ten_god],
  ];
  if (candidate.geju_name && candidate.material_undefined_name) parts.push('素材未定義格名');
  if (candidate.confidence === 'low') parts.push(CONFIDENCE_LABELS[candidate.confidence]);
  return parts.join('・');
}

function positionsText(positions: readonly PillarPosition[]): string {
  return positions.map((p) => PILLAR_POSITION_LABELS[p]).join('、');
}

function groundText(ground: ZaqiGround): string {
  const kind = ZAQI_GROUND_KIND_LABELS[ground.kind];
  if (ground.kind === 'transparent') return `${kind}（${positionsText(ground.positions)}）`;
  const type = ground.meeting_type ? RELATION_TYPE_LABELS[ground.meeting_type] : '';
  const branches = ground.meeting_branches.map(branchName).join('');
  return `${kind}：${type} ${branches}（${positionsText(ground.positions)}）`;
}
</script>

<template>
  <section class="panel geju" :aria-labelledby="scope.labelledBy('geju-title')">
    <div class="panel-head">
      <h2 :id="scope.id('geju-title')">格局名稱與候選</h2>
      <span v-if="geju">
        <template v-for="(code, i) in geju.label_codes" :key="code">
          <template v-if="i > 0">・</template>{{ LABEL_CODE_LABELS[code] }}
        </template>
      </span>
    </div>

    <template v-if="geju">
      <div data-testid="month-order">
        <BasisNote :partial-basis="partialBasis" />
        <dl class="facts geju__month">
          <div>
            <dt>月令格局</dt>
            <dd>{{ monthGejuText(geju.month_order) }}</dd>
          </div>
          <div v-if="basis">
            <dt>月支</dt>
            <dd>{{ monthBranchText(basis) }}</dd>
          </div>
          <div v-if="basis && basis.hidden_stem !== null">
            <dt>取格藏干</dt>
            <dd>{{ hiddenStemText(basis.hidden_stem, basis) }}</dd>
          </div>
          <div v-if="basis && basis.transparent_positions.length > 0">
            <dt>透出柱位</dt>
            <dd>{{ positionsText(basis.transparent_positions) }}</dd>
          </div>
        </dl>

        <ul v-if="geju.month_order.exception_codes.length > 0" class="geju__notes">
          <li v-for="code in geju.month_order.exception_codes" :key="code">
            {{ GEJU_EXCEPTION_LABELS[code] }}
          </li>
        </ul>
      </div>

      <div v-if="geju.zaqi_candidates.length > 0" data-testid="zaqi">
        <h3 class="geju__sub">雜氣格候選</h3>
        <BasisNote :partial-basis="partialBasis" />
        <ul class="geju__candidates">
          <li v-for="(candidate, i) in geju.zaqi_candidates" :key="i" data-testid="zaqi-candidate">
            <span class="geju__tag">候選</span>
            <b>{{
              candidate.geju_name ? GEJU_NAME_LABELS[candidate.geju_name] : '素材未定義格名'
            }}</b>：{{ candidateText(candidate) }}
            <ul v-if="candidate.grounds.length > 0" class="geju__grounds">
              <li v-for="(ground, j) in candidate.grounds" :key="j">{{ groundText(ground) }}</li>
            </ul>
          </li>
        </ul>
      </div>

      <h3 class="geju__sub">從格判定</h3>
      <BasisNote :partial-basis="partialBasis" />
      <CongEvaluation
        :evaluations="geju.cong_evaluations"
        :partial-basis="partialBasis"
        :undetermined-fields="undeterminedFields"
      />

      <h3 class="geju__sub">化氣判定</h3>
      <HuaqiEvaluation
        :evaluations="geju.huaqi_evaluations"
        :partial-basis="partialBasis"
        :undetermined-fields="undeterminedFields"
      />
    </template>
    <Undetermined v-else :fields="undeterminedFields" path="/geju" subject="格局名稱與候選" block />
  </section>
</template>

<style scoped>
.geju__notes,
.geju__candidates,
.geju__grounds {
  margin: 12px 0 0;
  padding-left: 1.2em;
  line-height: 1.8;
}

/* 依據貼著自己的候選，間距留在各筆候選之間。 */
.geju__grounds {
  margin-top: 0;
}

.geju__candidates > li + li {
  margin-top: 8px;
}

.geju__sub {
  margin-top: 20px;
  font-size: 17px;
  letter-spacing: 0.08em;
}

.geju__tag {
  display: inline-block;
  margin-right: 6px;
  padding: 0 6px;
  border: 1px solid var(--line);
  border-radius: 4px;
  font-size: 13px;
  color: var(--muted);
}
</style>
