<script setup lang="ts">
/**
 * 格局名稱與候選（tasks T131；FR-058、FR-059、FR-064；US6）。
 * 只把後端 `GejuResult` 的代碼換成繁中名稱並排版；不判定、不選定主格，
 * 不呈現成敗、清濁、用神、喜忌或日主強弱。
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
  stemName,
} from '../../labels';
import CongEvaluation from './CongEvaluation.vue';
import HuaqiEvaluation from './HuaqiEvaluation.vue';

type ZaqiGround = components['schemas']['ZaqiGround'];
type PillarPosition = components['schemas']['PillarPosition'];

export interface GejuPanelProps {
  geju: components['schemas']['GejuResult'];
}

const props = defineProps<GejuPanelProps>();

const monthOrder = computed(() => props.geju.month_order);
const basis = computed(() => monthOrder.value.basis);
const qiPositionText = computed(() =>
  basis.value?.qi_position ? `（${QI_POSITION_LABELS[basis.value.qi_position]}）` : '',
);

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
  <section class="panel geju" aria-labelledby="geju-title">
    <div class="panel-head">
      <h2 id="geju-title">格局名稱與候選</h2>
      <span>
        <template v-for="(code, i) in geju.label_codes" :key="code">
          <template v-if="i > 0">・</template>{{ LABEL_CODE_LABELS[code] }}
        </template>
      </span>
    </div>

    <dl class="facts geju__month">
      <div>
        <dt>月令格局</dt>
        <dd>
          <template v-for="(name, i) in monthOrder.names" :key="name">
            <template v-if="i > 0">、</template><b>{{ GEJU_NAME_LABELS[name] }}</b>
          </template>
          <template v-if="monthOrder.category">
            （{{ GEJU_CATEGORY_LABELS[monthOrder.category] }}）
          </template>
        </dd>
      </div>
      <div v-if="basis">
        <dt>月支</dt>
        <dd>
          {{ branchName(basis.month_branch) }}
          <template v-if="basis.lu_ren_jie_position">
            （{{ LU_REN_JIE_LABELS[basis.lu_ren_jie_position] }}位）
          </template>
        </dd>
      </div>
      <div v-if="basis && basis.hidden_stem !== null">
        <dt>取格藏干</dt>
        <dd>
          {{ stemName(basis.hidden_stem) }}{{ qiPositionText }}
          <template v-if="basis.ten_god">・{{ TEN_GOD_LABELS[basis.ten_god] }}</template>
        </dd>
      </div>
      <div v-if="basis && basis.transparent_positions.length > 0">
        <dt>透出柱位</dt>
        <dd>{{ positionsText(basis.transparent_positions) }}</dd>
      </div>
    </dl>

    <ul v-if="monthOrder.exception_codes.length > 0" class="geju__notes">
      <li v-for="code in monthOrder.exception_codes" :key="code">
        {{ GEJU_EXCEPTION_LABELS[code] }}
      </li>
    </ul>

    <template v-if="geju.zaqi_candidates.length > 0">
      <h3 class="geju__sub">雜氣格候選</h3>
      <ul class="geju__candidates">
        <li v-for="(candidate, i) in geju.zaqi_candidates" :key="i" data-testid="zaqi-candidate">
          <span class="geju__tag">候選</span>
          <b>{{
            candidate.geju_name ? GEJU_NAME_LABELS[candidate.geju_name] : '素材未定義格名'
          }}</b>
          ：{{ stemName(candidate.hidden_stem) }}（{{
            QI_POSITION_LABELS[candidate.qi_position]
          }}）・{{ TEN_GOD_LABELS[candidate.ten_god] }}
          <template v-if="candidate.geju_name && candidate.material_undefined_name">
            ・素材未定義格名
          </template>
          <template v-if="candidate.confidence === 'low'">
            ・{{ CONFIDENCE_LABELS[candidate.confidence] }}
          </template>
          <ul v-if="candidate.grounds.length > 0" class="geju__grounds">
            <li v-for="(ground, j) in candidate.grounds" :key="j">{{ groundText(ground) }}</li>
          </ul>
        </li>
      </ul>
    </template>

    <h3 class="geju__sub">從格判定</h3>
    <CongEvaluation :evaluations="geju.cong_evaluations" />

    <h3 class="geju__sub">化氣判定</h3>
    <HuaqiEvaluation :evaluations="geju.huaqi_evaluations" />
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
