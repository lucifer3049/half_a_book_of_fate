<script setup lang="ts">
/**
 * 四柱表（tasks T129、T149；FR-037、FR-055、FR-058、FR-060、FR-067、FR-068）。
 * 僅做代碼對照與排版，具備欄列標頭（th scope）。無法判定的柱合併成一格留白並寫原因，
 * 不顯示假設的干支；容器窄時縮小欄寬與字，四柱不必捲動就能全部看到。
 */
import { computed } from 'vue';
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
  isUndetermined,
  missingPillars,
  stemName,
} from '../../labels';
import { useChartScope } from './chartScope';
import Undetermined from './Undetermined.vue';

type PillarPosition = components['schemas']['PillarPosition'];
type PillarDetail = components['schemas']['PillarDetail'];
type VoidResult = components['schemas']['VoidResult'];
type XunVoid = components['schemas']['XunVoid'];
type Xun = keyof VoidResult;

export interface PillarsTableProps {
  pillars: components['schemas']['Pillars'];
  voidResult?: VoidResult | null | undefined;
  dayMaster?: components['schemas']['DayMaster'] | null | undefined;
  partialBasis?: readonly components['schemas']['PartialBasis'][];
  undeterminedFields?: readonly components['schemas']['UndeterminedField'][];
}

const props = withDefaults(defineProps<PillarsTableProps>(), {
  voidResult: null,
  dayMaster: null,
  partialBasis: () => [],
  undeterminedFields: () => [],
});
const scope = useChartScope();

const PILLAR_ORDER: readonly PillarPosition[] = ['year', 'month', 'day', 'hour'];
/** 合併格涵蓋的資料列：十神、天干、地支、藏干、長生、納音、空亡。 */
const DATA_ROW_COUNT = 7;

const XUN_ORDER: readonly Xun[] = ['day_xun', 'year_xun'];
const XUN_LABELS: Readonly<Record<Xun, string>> = { day_xun: '日旬', year_xun: '年旬' };

/** 可判定的柱。無法判定的柱在第一列已合併成一格，其餘各列不再有它的格子。 */
const knownPillars = computed(() =>
  PILLAR_ORDER.flatMap((pos) => {
    const pillar = props.pillars[pos];
    return pillar ? [{ pos, pillar }] : [];
  }),
);

const missing = computed(() => missingPillars(props.partialBasis));

/** 空亡格要寫出的旬：落空的，以及無法判定的。 */
function notableXuns(pillar: PillarDetail): Xun[] {
  return XUN_ORDER.filter((xun) => pillar.in_void[xun] !== false);
}

function formatXunVoid(xun: XunVoid): string {
  const branches = xun.void_branches.map(branchName).join('、');
  if (xun.hit_positions.length === 0) {
    return `${branches}（${missing.value ? '已知的柱' : '四柱'}未落空）`;
  }
  const hits = xun.hit_positions.map((pos) => PILLAR_POSITION_LABELS[pos]).join('、');
  return `${branches}（落空：${hits}）`;
}
</script>

<template>
  <section class="panel pillars-panel" :aria-labelledby="scope.labelledBy('pillars-title')">
    <div class="panel-head">
      <h2 :id="scope.id('pillars-title')">四柱</h2>
      <span v-if="dayMaster">
        日主
        <b :class="'e' + dayMaster.element">
          {{ stemName(dayMaster.stem) }}{{ elementName(dayMaster.element) }}
        </b>
      </span>
    </div>

    <div
      class="table-scroll pillars-scroll"
      tabindex="0"
      role="region"
      :aria-label="scope.label('四柱表（可水平捲動）')"
    >
      <table class="pillars-table">
        <caption class="sr-only">
          八字四柱明細
        </caption>
        <thead>
          <tr>
            <th scope="col">項目</th>
            <th
              v-for="pos in PILLAR_ORDER"
              :key="pos"
              scope="col"
              :class="{ 'is-blank': !pillars[pos] }"
            >
              {{ PILLAR_POSITION_LABELS[pos] }}
            </th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">十神</th>
            <template v-for="pos in PILLAR_ORDER" :key="pos">
              <td v-if="!pillars[pos]" class="is-blank" :rowspan="DATA_ROW_COUNT">
                <Undetermined
                  class="blank-slip"
                  :fields="undeterminedFields"
                  :path="`/pillars/${pos}`"
                />
              </td>
              <td v-else :class="{ 'is-day': pos === 'day' }">
                <span
                  v-if="pillars[pos].stem_ten_god"
                  :class="{ 'seal-mini': pillars[pos].stem_ten_god === 'day_master' }"
                >
                  {{ STEM_TEN_GOD_LABELS[pillars[pos].stem_ten_god] }}
                </span>
                <Undetermined
                  v-else
                  class="cell-note"
                  :fields="undeterminedFields"
                  :path="`/pillars/${pos}/stem_ten_god`"
                />
              </td>
            </template>
          </tr>

          <tr>
            <th scope="row">天干</th>
            <td
              v-for="{ pos, pillar } in knownPillars"
              :key="pos"
              :class="{ 'is-day': pos === 'day' }"
            >
              <span class="ganzhi-char">{{ stemName(pillar.ganzhi.stem) }}</span>
              <span :class="['elem-badge', 'e' + pillar.stem_element]">
                {{ YIN_YANG_LABELS[pillar.stem_yin_yang] }}{{ elementName(pillar.stem_element) }}
              </span>
            </td>
          </tr>

          <tr>
            <th scope="row">地支</th>
            <td
              v-for="{ pos, pillar } in knownPillars"
              :key="pos"
              :class="{ 'is-day': pos === 'day' }"
            >
              <span class="ganzhi-char">{{ branchName(pillar.ganzhi.branch) }}</span>
              <span :class="['elem-badge', 'e' + pillar.branch_element]">
                {{ YIN_YANG_LABELS[pillar.branch_yin_yang]
                }}{{ elementName(pillar.branch_element) }}
              </span>
            </td>
          </tr>

          <tr>
            <th scope="row">藏干</th>
            <td
              v-for="{ pos, pillar } in knownPillars"
              :key="pos"
              :class="{ 'is-day': pos === 'day' }"
            >
              <ul class="hidden-list">
                <li
                  v-for="hidden in pillar.hidden_stems"
                  :key="`${pos}-${hidden.stem}-${hidden.qi_position}`"
                  class="hidden-item"
                >
                  <span :class="['hidden-stem', 'e' + hidden.element]">
                    {{ stemName(hidden.stem) }}{{ elementName(hidden.element) }}
                  </span>
                  <span v-if="hidden.ten_god" class="hidden-god">
                    {{ TEN_GOD_LABELS[hidden.ten_god] }}
                  </span>
                  <span class="hidden-qi">
                    {{ QI_POSITION_LABELS[hidden.qi_position] }} {{ hidden.weight }}
                  </span>
                </li>
              </ul>
              <Undetermined
                v-if="pillar.hidden_stems.some((hidden) => !hidden.ten_god)"
                class="cell-note hidden-note"
                :fields="undeterminedFields"
                :path="`/pillars/${pos}/hidden_stems`"
                subject="十神"
              />
            </td>
          </tr>

          <tr>
            <th scope="row">長生</th>
            <td
              v-for="{ pos, pillar } in knownPillars"
              :key="pos"
              :class="{ 'is-day': pos === 'day' }"
            >
              <template v-if="pillar.growth_stage">
                {{ GROWTH_STAGE_LABELS[pillar.growth_stage] }}
              </template>
              <Undetermined
                v-else
                class="cell-note"
                :fields="undeterminedFields"
                :path="`/pillars/${pos}/growth_stage`"
              />
            </td>
          </tr>

          <tr>
            <th scope="row">納音</th>
            <td
              v-for="{ pos, pillar } in knownPillars"
              :key="pos"
              :class="{ 'is-day': pos === 'day' }"
            >
              <span>{{ NAYIN_LABELS[pillar.nayin.code] }}</span>
              <span :class="['elem-badge', 'e' + pillar.nayin.element]">
                {{ elementName(pillar.nayin.element) }}
              </span>
            </td>
          </tr>

          <tr>
            <th scope="row">空亡</th>
            <td
              v-for="{ pos, pillar } in knownPillars"
              :key="pos"
              :class="{ 'is-day': pos === 'day' }"
            >
              <template v-for="(xun, i) in notableXuns(pillar)" :key="xun">
                <span v-if="i > 0" class="void-separator">、</span>
                <span v-if="pillar.in_void[xun]" class="void-tag">{{ XUN_LABELS[xun] }}空亡</span>
                <Undetermined
                  v-else
                  class="cell-note void-tag"
                  :fields="undeterminedFields"
                  :path="`/pillars/${pos}/in_void/${xun}`"
                  :subject="XUN_LABELS[xun]"
                />
              </template>
              <template v-if="notableXuns(pillar).length === 0">—</template>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-if="voidResult" class="foot wrap-by-clause">
      <p v-for="xun in XUN_ORDER" :key="xun">
        <template v-if="voidResult[xun]">
          {{ XUN_LABELS[xun] }}空亡：{{ formatXunVoid(voidResult[xun]) }}
          <Undetermined
            v-if="isUndetermined(undeterminedFields, `/void/${xun}/hit_positions`)"
            class="void-note"
            :fields="undeterminedFields"
            :path="`/void/${xun}/hit_positions`"
            :subject="`${missing}是否落空`"
          />
        </template>
        <Undetermined
          v-else
          :fields="undeterminedFields"
          :path="`/void/${xun}`"
          :subject="`${XUN_LABELS[xun]}空亡：`"
        />
      </p>
    </div>
  </section>
</template>

<style scoped>
.pillars-scroll {
  container-type: inline-size;
}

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

/* 有留白的柱時固定欄寬：已知的柱等寬，留白較窄。 */
.pillars-table:has(.is-blank) {
  table-layout: fixed;
}

.pillars-table thead th:first-child {
  width: 72px;
}

.pillars-table thead th.is-blank {
  width: 96px;
}

.pillars-table td.is-day {
  background: var(--highlight-bg);
}

.pillars-table td.is-blank {
  background: var(--blank);
  vertical-align: middle;
}

/* 留白處的題籤：直排，自帶不透明底色。 */
.blank-slip {
  display: inline-block;
  padding: 14px 6px;
  border: 1px solid var(--line);
  background: var(--panel);
  writing-mode: vertical-rl;
  font: 600 15px / 1.4 var(--serif);
  letter-spacing: 0.14em;
  color: var(--ink);
}

.cell-note {
  display: block;
  font-size: 13px;
  line-height: 1.5;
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

.hidden-note {
  margin-top: 6px;
}

.void-note {
  display: inline-block;
}

/* 附原因時日旬、年旬各自成段，不用頓號。 */
td:has(.cell-note) > .void-separator {
  display: none;
}

.cell-note ~ .cell-note {
  margin-top: 4px;
}

/* 容器比表格原本的最小寬度還窄：欄寬固定、字縮小，四柱不必捲動（約定 §6）。 */
@container (width < 480px) {
  .pillars-table {
    min-width: 0;
    table-layout: fixed;
    font-size: 14px;
  }

  .pillars-table th,
  .pillars-table td {
    padding: 8px 3px;
  }

  .pillars-table thead th:first-child {
    width: 38px;
    font-size: 13px;
  }

  .pillars-table thead th.is-blank {
    width: 44px;
  }

  .pillars-table tbody th {
    width: auto;
    font-size: 13px;
  }

  .cell-note,
  .void-tag {
    font-size: 12.5px;
  }

  /* 氣位名稱只在括號與空格處換行。 */
  .hidden-qi {
    word-break: keep-all;
  }

  .void-tag {
    display: block;
  }

  .void-separator {
    display: none;
  }
}
</style>
