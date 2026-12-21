<script setup lang="ts">
/**
 * 四柱表（tasks T129；FR-055、FR-058、FR-067、FR-068）。
 * 僅做代碼對照與排版；具備欄列標頭（th scope）並於自身容器內水平捲動。
 */
import type { components } from '../../api/schema.gen';
import {
  GROWTH_STAGE_LABELS,
  NAYIN_LABELS,
  PILLAR_POSITION_LABELS,
  QI_POSITION_LABELS,
  STEM_TEN_GOD_LABELS,
  TEN_GOD_LABELS,
  YIN_YANG_LABELS,
  branchName,
  elementName,
  stemName,
} from '../../labels';

type PillarPosition = components['schemas']['PillarPosition'];
type PillarDetail = components['schemas']['PillarDetail'];
type XunVoid = components['schemas']['XunVoid'];

export interface PillarsTableProps {
  pillars: components['schemas']['Pillars'];
  voidResult?: components['schemas']['VoidResult'] | null | undefined;
  dayMaster?: components['schemas']['DayMaster'] | null | undefined;
}

const props = defineProps<PillarsTableProps>();

const PILLAR_ORDER: readonly PillarPosition[] = ['year', 'month', 'day', 'hour'];

function pillarAt(pos: PillarPosition): PillarDetail | null {
  return props.pillars[pos];
}

function voidCellText(pillar: PillarDetail | null): string {
  if (!pillar) {
    return '無法判定';
  }
  const tags: string[] = [];
  if (pillar.in_void.day_xun === true) {
    tags.push('日旬空亡');
  }
  if (pillar.in_void.year_xun === true) {
    tags.push('年旬空亡');
  }
  if (tags.length > 0) {
    return tags.join('、');
  }
  if (pillar.in_void.day_xun === null && pillar.in_void.year_xun === null) {
    return '無法判定';
  }
  return '—';
}

function formatXunVoid(xun: XunVoid): string {
  const branches = xun.void_branches.map(branchName).join('、');
  if (xun.hit_positions.length === 0) {
    return `${branches}（四柱未落空）`;
  }
  const hits = xun.hit_positions.map((pos) => PILLAR_POSITION_LABELS[pos]).join('、');
  return `${branches}（落空：${hits}）`;
}
</script>

<template>
  <section class="panel pillars-panel" aria-labelledby="pillars-title">
    <div class="panel-head">
      <h2 id="pillars-title">四柱</h2>
      <span v-if="dayMaster">
        日主
        <b :class="'e' + dayMaster.element">
          {{ stemName(dayMaster.stem) }}{{ elementName(dayMaster.element) }}
        </b>
      </span>
    </div>

    <div class="table-scroll" tabindex="0" role="region" aria-label="四柱表（可水平捲動）">
      <table class="pillars-table">
        <caption class="sr-only">
          八字四柱明細
        </caption>
        <thead>
          <tr>
            <th scope="col">項目</th>
            <th v-for="pos in PILLAR_ORDER" :key="pos" scope="col">
              {{ PILLAR_POSITION_LABELS[pos] }}
            </th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">十神</th>
            <td v-for="pos in PILLAR_ORDER" :key="pos" :class="{ 'is-day': pos === 'day' }">
              <template v-if="pillarAt(pos)?.stem_ten_god">
                <span :class="{ 'seal-mini': pillarAt(pos)?.stem_ten_god === 'day_master' }">
                  {{ STEM_TEN_GOD_LABELS[pillarAt(pos)!.stem_ten_god!] }}
                </span>
              </template>
              <template v-else>無法判定</template>
            </td>
          </tr>

          <tr>
            <th scope="row">天干</th>
            <td v-for="pos in PILLAR_ORDER" :key="pos" :class="{ 'is-day': pos === 'day' }">
              <template v-if="pillarAt(pos)">
                <span class="ganzhi-char">{{ stemName(pillarAt(pos)!.ganzhi.stem) }}</span>
                <span :class="['elem-badge', 'e' + pillarAt(pos)!.stem_element]">
                  {{ YIN_YANG_LABELS[pillarAt(pos)!.stem_yin_yang]
                  }}{{ elementName(pillarAt(pos)!.stem_element) }}
                </span>
              </template>
              <template v-else>無法判定</template>
            </td>
          </tr>

          <tr>
            <th scope="row">地支</th>
            <td v-for="pos in PILLAR_ORDER" :key="pos" :class="{ 'is-day': pos === 'day' }">
              <template v-if="pillarAt(pos)">
                <span class="ganzhi-char">{{ branchName(pillarAt(pos)!.ganzhi.branch) }}</span>
                <span :class="['elem-badge', 'e' + pillarAt(pos)!.branch_element]">
                  {{ YIN_YANG_LABELS[pillarAt(pos)!.branch_yin_yang]
                  }}{{ elementName(pillarAt(pos)!.branch_element) }}
                </span>
              </template>
              <template v-else>無法判定</template>
            </td>
          </tr>

          <tr>
            <th scope="row">藏干</th>
            <td v-for="pos in PILLAR_ORDER" :key="pos" :class="{ 'is-day': pos === 'day' }">
              <ul v-if="pillarAt(pos)" class="hidden-list">
                <li
                  v-for="hidden in pillarAt(pos)!.hidden_stems"
                  :key="`${pos}-${hidden.stem}-${hidden.qi_position}`"
                  class="hidden-item"
                >
                  <span :class="['hidden-stem', 'e' + hidden.element]">
                    {{ stemName(hidden.stem) }}{{ elementName(hidden.element) }}
                  </span>
                  <span class="hidden-god">
                    {{ hidden.ten_god ? TEN_GOD_LABELS[hidden.ten_god] : '無法判定' }}
                  </span>
                  <span class="hidden-qi">
                    {{ QI_POSITION_LABELS[hidden.qi_position] }} {{ hidden.weight }}
                  </span>
                </li>
              </ul>
              <template v-else>無法判定</template>
            </td>
          </tr>

          <tr>
            <th scope="row">長生</th>
            <td v-for="pos in PILLAR_ORDER" :key="pos" :class="{ 'is-day': pos === 'day' }">
              <template v-if="pillarAt(pos)?.growth_stage">
                {{ GROWTH_STAGE_LABELS[pillarAt(pos)!.growth_stage!] }}
              </template>
              <template v-else>無法判定</template>
            </td>
          </tr>

          <tr>
            <th scope="row">納音</th>
            <td v-for="pos in PILLAR_ORDER" :key="pos" :class="{ 'is-day': pos === 'day' }">
              <template v-if="pillarAt(pos)">
                <span>{{ NAYIN_LABELS[pillarAt(pos)!.nayin.code] }}</span>
                <span :class="['elem-badge', 'e' + pillarAt(pos)!.nayin.element]">
                  {{ elementName(pillarAt(pos)!.nayin.element) }}
                </span>
              </template>
              <template v-else>無法判定</template>
            </td>
          </tr>

          <tr>
            <th scope="row">空亡</th>
            <td v-for="pos in PILLAR_ORDER" :key="pos" :class="{ 'is-day': pos === 'day' }">
              {{ voidCellText(pillarAt(pos)) }}
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-if="voidResult" class="foot">
      <p v-if="voidResult.day_xun">日旬空亡：{{ formatXunVoid(voidResult.day_xun) }}</p>
      <p v-if="voidResult.year_xun">年旬空亡：{{ formatXunVoid(voidResult.year_xun) }}</p>
    </div>
  </section>
</template>

<style scoped>
.pillars-table {
  width: 100%;
  min-width: 480px;
  border-collapse: collapse;
  text-align: center;
}

.pillars-table th,
.pillars-table td {
  border: 1px solid var(--line);
  padding: 10px 8px;
  vertical-align: top;
}

.pillars-table thead th {
  background: var(--pill);
  font: 600 15px var(--serif);
  color: var(--heading);
}

.pillars-table tbody th {
  background: var(--pill);
  font: 600 14px var(--serif);
  color: var(--ink);
  width: 72px;
  white-space: nowrap;
}

.pillars-table td {
  background: var(--surface);
}

.pillars-table td.is-day {
  background: var(--highlight-bg);
}

.seal-mini {
  display: inline-block;
  padding: 2px 8px;
  border-radius: var(--radius-pill);
  background: var(--accent);
  color: var(--accent-ink);
  font: 600 13px var(--serif);
}

.ganzhi-char {
  display: block;
  font: 600 24px / 1.2 var(--serif);
  color: var(--heading);
}

.elem-badge {
  display: inline-block;
  margin-top: 2px;
  font-size: 13px;
  font-weight: 600;
}

.hidden-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.hidden-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 1px;
  font-size: 13px;
}

.hidden-stem {
  font-weight: 600;
}

.hidden-god {
  color: var(--body);
}

.hidden-qi {
  font-size: 12px;
  color: var(--muted);
}
</style>
