<script setup lang="ts">
/**
 * 四柱下方的當步大運與流年（FR-062、FR-074、FR-090；contracts/ui-content.md §12）。
 * 選了哪一步、哪一年由外層決定；沒有單一的干支時寫原因。只做代碼對照與排版。
 */
import type { components } from '../../api/schema.gen';
import {
  BRANCH_ELEMENTS,
  STEM_ELEMENTS,
  TEN_GOD_LABELS,
  branchName,
  branchTraits,
  elementName,
  stemName,
  stemTraits,
} from '../../labels';
import { useChartScope } from './chartScope';
import type { LuckColumn } from './luckSelection';
import Undetermined from './Undetermined.vue';

export interface CurrentLuckProps {
  luckColumns: readonly LuckColumn[];
  undeterminedFields?: readonly components['schemas']['UndeterminedField'][];
}

withDefaults(defineProps<CurrentLuckProps>(), { undeterminedFields: () => [] });
const scope = useChartScope();

const LUCK_HEADINGS: Readonly<Record<LuckColumn['column'], string>> = {
  dayun: '大運',
  liunian: '流年',
};
</script>

<template>
  <section class="panel current-luck" :aria-labelledby="scope.labelledBy('current-luck-title')">
    <div class="panel-head">
      <h2 :id="scope.id('current-luck-title')">當步大運與流年</h2>
    </div>
    <div class="current-luck__cards">
      <div
        v-for="luck in luckColumns"
        :key="luck.column"
        class="current-luck__card"
        :data-luck="luck.column"
      >
        <h3>
          {{ LUCK_HEADINGS[luck.column] }}
          <small v-if="luck.message === null">{{ luck.year }}</small>
        </h3>
        <p v-if="luck.message !== null" class="current-luck__message">{{ luck.message }}</p>
        <dl v-else>
          <div>
            <dt>十神</dt>
            <dd>
              <template v-if="luck.stemTenGod">{{ TEN_GOD_LABELS[luck.stemTenGod] }}</template>
              <Undetermined v-else :fields="undeterminedFields" :path="luck.stemPath" />
            </dd>
          </div>
          <div>
            <dt>天干</dt>
            <dd :class="'e' + STEM_ELEMENTS[luck.ganzhi.stem]">
              <span class="ganzhi-char">{{ stemName(luck.ganzhi.stem) }}</span>
              <span class="current-luck__traits">{{ stemTraits(luck.ganzhi.stem) }}</span>
            </dd>
          </div>
          <div>
            <dt>地支</dt>
            <dd :class="'e' + BRANCH_ELEMENTS[luck.ganzhi.branch]">
              <span class="ganzhi-char">{{ branchName(luck.ganzhi.branch) }}</span>
              <span class="current-luck__traits">{{ branchTraits(luck.ganzhi.branch) }}</span>
            </dd>
          </div>
          <div>
            <dt>藏干</dt>
            <dd>
              <ul>
                <li v-for="hidden in luck.hiddenStems" :key="hidden.stem">
                  <b :class="'e' + hidden.element">
                    {{ stemName(hidden.stem) }}{{ elementName(hidden.element) }}
                  </b>
                  <span v-if="hidden.ten_god">{{ TEN_GOD_LABELS[hidden.ten_god] }}</span>
                </li>
              </ul>
              <Undetermined
                v-if="luck.hiddenStems.some((hidden) => !hidden.ten_god)"
                :fields="undeterminedFields"
                :path="luck.hiddenPath"
                subject="十神"
              />
            </dd>
          </div>
        </dl>
      </div>
    </div>
    <p class="foot wrap-by-clause">這裡會跟著下方「大運與流年」的選擇改變。</p>
  </section>
</template>

<style scoped>
.current-luck__cards {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.current-luck__card {
  padding: 12px 16px;
  border: 1px solid var(--line);
  background: var(--tag-bg);
}

h3 {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 0 8px;
  padding-bottom: 6px;
  border-bottom: 1px solid var(--line);
  font: 600 16px var(--serif);
  color: var(--heading);
}

h3 small {
  font: 400 13px var(--sans);
  color: var(--muted);
}

.current-luck__message {
  padding: 14px 0;
  font: 600 15px var(--serif);
}

dl {
  margin: 8px 0 0;
}

dl > div {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 0 12px;
  padding: 3px 0;
}

dt {
  flex: none;
  font-size: 13px;
  color: var(--muted);
}

/* 文字放大到名稱旁邊太窄時，內容才移到名稱下面；平常大小在 320 px 仍並排。 */
dd {
  flex: 1 1 3.5em;
  min-width: 0;
  margin: 0;
}

/* 格子放不下四個字時折成等長兩行；左邊的名稱對齊第一行。 */
dd :deep(.undetermined__verdict) {
  display: inline-block;
  vertical-align: top;
  white-space: normal;
  text-wrap: balance;
}

.ganzhi-char {
  margin-right: 8px;
  font: 600 24px / 1.2 var(--serif);
}

.current-luck__traits {
  display: inline-block;
  font-size: 13px;
  font-weight: 600;
}

ul {
  display: flex;
  flex-wrap: wrap;
  gap: 2px 16px;
  margin: 0;
  padding: 0;
  list-style: none;
  font-size: 14px;
}

li b {
  margin-right: 4px;
  font-weight: 600;
}

@media (width < 480px) {
  .current-luck__card {
    padding: 10px;
  }

  /* 320 px 時剛好放得下「無法判定」四個字。 */
  dl > div {
    column-gap: 10px;
  }
}
</style>
