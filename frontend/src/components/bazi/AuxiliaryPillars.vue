<script setup lang="ts">
/**
 * 胎元、胎息、命宮、身宮（tasks T218；FR-073、FR-075；US8 #4～#6；
 * contracts/ui-simplified-page.md §5）。
 * 干支與納音都由後端提供。說明文字固定，不隨命盤改變；身宮的今法、古法並列，外觀相同。可能時段
 * 內遇到中氣交接時，交接前後兩組並列，不預選。
 */
import { computed } from 'vue';
import type { components } from '../../api/schema.gen';
import { NAYIN_LABELS, SOLAR_TERM_LABELS, ganzhiName, localDateTime } from '../../labels';
import { useChartScope } from './chartScope';
import PalaceList from './PalaceList.vue';
import Undetermined from './Undetermined.vue';

type S = components['schemas'];

export interface AuxiliaryPillarsProps {
  auxiliary: S['AuxiliaryPillars'];
  undeterminedFields: readonly S['UndeterminedField'][];
}

const props = defineProps<AuxiliaryPillarsProps>();
const scope = useChartScope();

const pillarItems = computed(
  () =>
    [
      {
        key: 'tai_yuan',
        name: '胎元',
        pillar: props.auxiliary.tai_yuan,
        description: '推算的受胎月份。傳統用來象徵出生前的根基，不是實際的受孕日期。',
      },
      {
        key: 'tai_xi',
        name: '胎息',
        pillar: props.auxiliary.tai_xi,
        description: '和日柱相合的一組干支。傳統當作胎元的補充，後來較少使用。',
      },
    ] as const,
);

const nearZhongqi = computed(() => {
  const basis = props.auxiliary.palaces?.basis;
  return basis?.is_near_zhongqi ? basis : null;
});

const nearZhongqiLead = computed(() => {
  if (!nearZhongqi.value) return '';
  const { zhongqi, zhongqi_distance_minutes: minutes } = nearZhongqi.value;
  const name = SOLAR_TERM_LABELS[zhongqi.code];
  return minutes === 0
    ? `出生時間正好在${name}交接的那一分鐘。`
    : `出生時間和${name}交接只差 ${minutes} 分鐘。`;
});
</script>

<template>
  <section
    class="panel"
    data-testid="auxiliary-pillars"
    :aria-labelledby="scope.labelledBy('auxiliary-title')"
  >
    <div class="panel-head">
      <h2 :id="scope.id('auxiliary-title')">胎元、胎息、命宮、身宮</h2>
    </div>

    <div class="aux-grid">
      <div
        v-for="{ key, name, pillar, description } in pillarItems"
        :key="key"
        class="aux-card"
        :data-auxiliary="key"
      >
        <h3>{{ name }}</h3>
        <p v-if="pillar" class="aux-value">
          <b>{{ ganzhiName(pillar.ganzhi) }}</b>
          <small>{{ NAYIN_LABELS[pillar.nayin.code] }}</small>
        </p>
        <Undetermined
          v-else
          :fields="undeterminedFields"
          :path="`/auxiliary_pillars/${key}`"
          :subject="name"
        />
        <p class="aux-description">{{ description }}</p>
      </div>
      <PalaceList v-if="auxiliary.palaces" :palaces="auxiliary.palaces" />
    </div>

    <p v-if="nearZhongqi" class="notice-box aux-note wrap-by-clause" data-testid="near-zhongqi">
      {{ nearZhongqiLead }}如果時間差了幾分鐘，命宮和身宮可能不同。
    </p>

    <template v-if="!auxiliary.palaces">
      <p class="aux-note">
        <Undetermined
          :fields="undeterminedFields"
          path="/auxiliary_pillars/palaces"
          subject="命宮與身宮"
        />
      </p>
      <template v-if="auxiliary.palace_candidates">
        <h3 class="aux-transition-title">
          這個時辰內遇到{{
            SOLAR_TERM_LABELS[auxiliary.palace_candidates.transition.term_code]
          }}交接<span
            class="instant"
            v-text="`（${localDateTime(auxiliary.palace_candidates.transition.clock_local)}）`"
          />
        </h3>
        <div class="aux-transitions">
          <div class="aux-transition" data-transition="before">
            <h4>交接前</h4>
            <PalaceList :palaces="auxiliary.palace_candidates.before_transition" />
          </div>
          <div class="aux-transition" data-transition="after">
            <h4>交接後</h4>
            <PalaceList :palaces="auxiliary.palace_candidates.after_transition" />
          </div>
        </div>
      </template>
    </template>

    <details class="aux-note">
      <summary>和其他網站不一樣？</summary>
      <p>
        這裡的命宮和身宮以「中氣」換月，例如穀雨、小滿；有些網站以「節」換月，例如清明、立夏，所以同一個生日可能得到不同結果。
      </p>
      <p>
        身宮有兩種算法。今法是現在多數網站的做法，還沒有找到古籍原文。古法出自《淵海子平》，書中沒有說明何時換月，這裡沿用命宮的做法。
      </p>
    </details>
  </section>
</template>

<style scoped>
.aux-grid,
.aux-transitions {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 12px;
}

.aux-note {
  margin-top: 14px;
}

.aux-note p {
  margin-top: 8px;
  font-size: 14.5px;
}

.aux-transition-title {
  margin: 16px 0 10px;
  font-size: 16px;
}

.aux-transition {
  display: grid;
  gap: 10px;
  align-content: start;
}

.aux-transition h4 {
  font-size: 15px;
}
</style>
