<script setup lang="ts">
/** FR-094，ui-content §13。呈現後端的四項事實，不由干支反推關係或計分。 */
import { computed } from 'vue';
import type { components } from '../../api/schema.gen';
import {
  BRANCH_POSITION_LABELS,
  STEM_POSITION_LABELS,
  TEN_GOD_LABELS,
  QI_POSITION_LABELS,
  SUPPORT_GROUP,
  SUPPORT_MONTH,
  branchName,
  elementName,
  stemName,
} from '../../labels';
import BasisNote from './BasisNote.vue';
import Undetermined from './Undetermined.vue';

const props = defineProps<{ chart: components['schemas']['BaziChart'] }>();

const month = computed(() => {
  const { day_master: master, seasonal_states: season, pillars } = props.chart;
  if (!master || !season || !pillars.month) return null;
  const state = season.states[master.element];
  if (!state) return null;
  const name = stemName(master.stem) + elementName(master.element);
  const current = elementName(season.month_element);
  const relation = {
    wang: `和${name}同屬${current}`,
    xiang: `${current}生${name}`,
    xiu: `${name}生${current}`,
    qiu: `${name}剋${current}`,
    si: `${current}剋${name}`,
  }[state];
  return {
    result: SUPPORT_MONTH[state] + name,
    detail: `${branchName(pillars.month.ganzhi.branch)}月${current}旺，${relation}`,
  };
});

const groups = computed(() => {
  const { pillars, day_master_roots } = props.chart;
  const roots: string[] = [];
  const helpers: string[] = [];
  const others: string[] = [];
  const resources: string[] = [];
  for (const pillar of [pillars.year, pillars.month, pillars.day, pillars.hour]) {
    if (!pillar) continue;
    const { position, ganzhi, stem_ten_god: god } = pillar;
    const branch = BRANCH_POSITION_LABELS[position] + branchName(ganzhi.branch) + '藏';
    for (const root of day_master_roots?.roots ?? []) {
      if (root.position !== position) continue;
      const qi = root.qi_position === 'zhuanqi' ? '本氣' : QI_POSITION_LABELS[root.qi_position];
      roots.push(`${branch}${stemName(root.stem)}（${qi}）`);
    }
    if (position !== 'day' && god && god !== 'day_master') {
      const list = SUPPORT_GROUP[god] === 'other' ? others : helpers;
      list.push(
        `${STEM_POSITION_LABELS[position]}${stemName(ganzhi.stem)}（${TEN_GOD_LABELS[god]}）`,
      );
    }
    for (const hidden of pillar.hidden_stems) {
      if (hidden.ten_god && SUPPORT_GROUP[hidden.ten_god] === 'resource') {
        resources.push(`${branch}${stemName(hidden.stem)}（${TEN_GOD_LABELS[hidden.ten_god]}）`);
      }
    }
  }
  return [
    { title: '地支的根', items: day_master_roots ? roots : null, unit: '處' },
    { title: '天干的幫手', items: helpers, unit: '個', others: others.join('、') },
    { title: '地支裡的印星', items: resources, unit: '處' },
  ];
});
const empty = computed(() => (props.chart.partial_basis.length ? '已知的柱裡沒有' : '沒有'));
</script>

<template>
  <Undetermined
    v-if="!chart.day_master"
    :fields="chart.undetermined_fields"
    path="/day_master"
    block
  />
  <template v-else>
    <BasisNote :partial-basis="chart.partial_basis" />
    <dl class="support">
      <div>
        <dt>出生月份</dt>
        <dd>
          <template v-if="month">
            <strong>{{ month.result }}</strong>
            <p>{{ month.detail }}</p>
          </template>
          <Undetermined v-else :fields="chart.undetermined_fields" path="/seasonal_states" />
        </dd>
      </div>
      <div v-for="group in groups" :key="group.title">
        <dt>{{ group.title }}</dt>
        <dd>
          <template v-if="group.items">
            <strong>{{
              group.items.length ? `${group.items.length} ${group.unit}` : empty
            }}</strong>
            <p v-for="item in group.items" :key="item">{{ item }}</p>
            <p v-if="group.others">不是幫手：{{ group.others }}</p>
          </template>
          <Undetermined v-else :fields="chart.undetermined_fields" path="/day_master_roots" />
        </dd>
      </div>
    </dl>
    <p class="chart-note">
      這四項只列出盤上有什麼，不加總，也不下結論；多不一定好，少也不一定壞。各家古書看重的地方不同，干支相合、相沖帶來的變化也沒有算進去。
    </p>
    <details class="term-guide">
      <summary>這四項是什麼？</summary>
      <dl>
        <div>
          <dt>日主</dt>
          <dd>日柱的天干，八字用它代表本人。</dd>
        </div>
        <div>
          <dt>出生月份</dt>
          <dd>
            月份的五行和日主相同，或生日主，就寫「幫」，其他寫「不幫」。這一項不看月支裡藏的其他天干，所以寫「不幫」的月支，也可能列在「地支的根」。辰、未、戌、丑月整月算土，是現代常見做法。
          </dd>
        </div>
        <div>
          <dt>地支的根</dt>
          <dd>地支裡藏有和日主五行相同的天干，古書叫通根。</dd>
        </div>
        <div>
          <dt>天干的幫手</dt>
          <dd>年、月、時的天干中，和日主五行相同的（比肩、劫財），或生日主的（正印、偏印）。</dd>
        </div>
        <div>
          <dt>地支裡的印星</dt>
          <dd>
            地支裡藏有生日主的天干（正印、偏印），也幫日主。這裡只算藏在地支裡的，露在天干的列在「天干的幫手」。
          </dd>
        </div>
      </dl>
    </details>
  </template>
</template>
<style scoped>
.support,
.term-guide {
  container-type: inline-size;
  overflow-wrap: anywhere;
}
.support {
  margin: 0 0 16px;
  border-block: 1px solid var(--line);
}
.support > div {
  display: grid;
  grid-template-columns: 10em minmax(0, 1fr);
  padding: 12px 0;
  gap: 4px;
}
.support > div + div {
  border-top: 1px dotted var(--line);
}
.support dt,
.support strong {
  color: var(--heading);
  font-weight: 600;
}
.support dd {
  margin: 0;
}
.support strong {
  font-size: 17px;
}
.term-guide dl > div {
  grid-template-columns: 7em minmax(0, 1fr);
}
@container (width < 30em) {
  .support > div,
  .term-guide dl > div {
    grid-template-columns: 1fr;
    gap: 4px;
  }
  .support dt {
    font-size: 14px;
    color: var(--muted);
  }
}
</style>
