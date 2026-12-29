<script setup lang="ts">
/**
 * 四柱表（tasks T129、T149、T220、T276、T301、T329、T362；FR-037、FR-055、FR-058、FR-060、FR-065、FR-067、
 * FR-068、FR-074、FR-080、FR-085、FR-086、FR-090、FR-092；contracts/ui-content.md §3、§8、§10、§11）。
 * 僅做代碼對照與排版，具備欄列標頭（th scope）。無法判定的柱合併成一格留白並寫原因，
 * 不顯示假設的干支；容器窄時縮小欄寬與字，四柱不必捲動就能全部看到。
 * 天干、地支依五行上色，下方都寫出陰陽與五行；大運、流年的標頭另寫年份。
 * 一開始只列十神、天干、地支、藏干；其餘各列與表下說明由按鈕展開。神煞名稱列在最後一列；大運、流年兩欄可以關掉，後端沒有提供的格子寫「—」。
 */
import { computed } from 'vue';
import type { components } from '../../api/schema.gen';
import {
  BRANCH_ELEMENTS,
  GROWTH_STAGE_LABELS,
  NAYIN_LABELS,
  PILLAR_POSITION_LABELS,
  QI_POSITION_LABELS,
  SHENSHA_LABELS,
  SHENSHA_NEUTRAL_NOTE,
  STEM_ELEMENTS,
  STEM_TEN_GOD_LABELS,
  TEN_GOD_LABELS,
  XUN_LABELS,
  XUN_ORDER,
  YIN_YANG_LABELS,
  branchName,
  branchTraits,
  elementName,
  isUndetermined,
  missingPillars,
  stemName,
  stemTraits,
} from '../../labels';
import { useChartScope } from './chartScope';
import type { LuckColumn } from './luckSelection';
import ShenshaNotes from './ShenshaNotes.vue';
import { uncountedSelfSeatFlags } from './shenshaSelfSeat';
import Undetermined from './Undetermined.vue';

type PillarPosition = components['schemas']['PillarPosition'];
type PillarDetail = components['schemas']['PillarDetail'];
type VoidResult = components['schemas']['VoidResult'];
type XunVoid = components['schemas']['XunVoid'];
type Xun = keyof VoidResult;
type ShenshaResult = components['schemas']['ShenshaResult'];
type ShenshaSet = components['schemas']['ShenshaSet'];

export interface PillarsTableProps {
  pillars: components['schemas']['Pillars'];
  voidResult?: VoidResult | null | undefined;
  dayMaster?: components['schemas']['DayMaster'] | null | undefined;
  partialBasis?: readonly components['schemas']['PartialBasis'][];
  undeterminedFields?: readonly components['schemas']['UndeterminedField'][];
  shensha?: ShenshaResult | null;
  /** 大運與流年兩欄；無法判定時是空清單，連開關也不顯示。 */
  luckColumns?: readonly LuckColumn[];
}

const props = withDefaults(defineProps<PillarsTableProps>(), {
  voidResult: null,
  dayMaster: null,
  partialBasis: () => [],
  undeterminedFields: () => [],
  shensha: null,
  luckColumns: () => [],
});
const showLuckColumns = defineModel<boolean>('showLuckColumns', { default: true });
const showDetails = defineModel<boolean>('showDetails', { default: false });
const scope = useChartScope();

const PILLAR_ORDER: readonly PillarPosition[] = ['year', 'month', 'day', 'hour'];
const LUCK_HEADINGS: Readonly<Record<LuckColumn['column'], string>> = {
  dayun: '大運',
  liunian: '流年',
};
const SHENSHA_SETS: readonly ShenshaSet[] = ['core', 'extended'];

const detailRows = computed(() => [
  'growth-stage',
  'own-growth-stage',
  'nayin',
  'void',
  'own-void',
  ...(props.shensha ? ['shensha'] : []),
]);
/** 合併格涵蓋的資料列：十神、天干、地支、藏干與各細項；沒展開的列不占高度。 */
const dataRowCount = computed(() => 4 + detailRows.value.length);

/** 按鈕展開的各列與表下說明。 */
const detailsText = computed(() => (showDetails.value ? '收起細項' : '展開長生、納音、神煞等細項'));
const detailIds = computed(() =>
  [...detailRows.value, 'notes'].map((name) => scope.id(`pillar-${name}`)).join(' '),
);

const shownLuckColumns = computed(() => (showLuckColumns.value ? props.luckColumns : []));
/** 有干支的欄；只有說明文字的欄在第一列已合併成一格。 */
const ganzhiLuckColumns = computed(() =>
  shownLuckColumns.value.flatMap((item) => (item.message === null ? [item] : [])),
);

/** 可判定的柱。無法判定的柱在第一列已合併成一格，其餘各列不再有它的格子。 */
const knownPillars = computed(() =>
  PILLAR_ORDER.flatMap((pos) => {
    const pillar = props.pillars[pos];
    return pillar ? [{ pos, pillar }] : [];
  }),
);

const missing = computed(() => missingPillars(props.partialBasis));

/** 落空亡格要寫出的旬：落空的，以及無法判定的。 */
function notableXuns(pillar: PillarDetail): Xun[] {
  return XUN_ORDER.filter((xun) => pillar.in_void[xun] !== false);
}

interface ShenshaLine {
  readonly set: ShenshaSet;
  readonly names: readonly string[];
}

/** 一柱命中的神煞名稱，核心集與擴充集各一行；同一項有多個依據時只寫一次。 */
function shenshaLines(position: PillarPosition): ShenshaLine[] {
  const hits = props.shensha?.hits.filter((hit) => hit.position === position) ?? [];
  return SHENSHA_SETS.flatMap((set) => {
    const names = hits
      .filter((hit) => hit.set === set)
      .map((hit) => SHENSHA_LABELS[hit.code] + (hit.is_day_stem_hit ? '（日上見）' : ''));
    return names.length > 0 ? [{ set, names: [...new Set(names)] }] : [];
  });
}

const selfSeatText = computed(() => {
  const flags = props.shensha ? uncountedSelfSeatFlags(props.shensha) : [];
  const texts = flags.map(
    (flag) => `${SHENSHA_LABELS[flag.code]}（${PILLAR_POSITION_LABELS[flag.basis_position]}）`,
  );
  return [...new Set(texts)].join('、');
});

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

    <div class="pillars-tools">
      <details class="term-guide">
        <summary>四柱名詞說明</summary>
        <dl>
          <div>
            <dt>四柱</dt>
            <dd>年、月、日、時各一柱。每柱上方是天干，下方是地支，合起來共八個字。</dd>
          </div>
          <div>
            <dt>日主與月令</dt>
            <dd>日柱的天干稱為日主，也叫日干。月柱的地支稱為月令，也叫月支。</dd>
          </div>
          <div>
            <dt>十神</dt>
            <dd>
              以日主為準，按五行生剋和陰陽異同分成十種關係。第一列看天干，藏干的十神另列在「藏干」列。
            </dd>
          </div>
          <div>
            <dt>藏干</dt>
            <dd>
              地支中所含的天干。展開細項後會標出本氣、中氣、餘氣，這是藏干的層次，旁邊的數字是計算用的權重。
            </dd>
          </div>
          <div>
            <dt>十二長生</dt>
            <dd>
              「長生」列標示日主在各地支對應的階段。沐浴、帝旺、養等都是階段名稱。「自坐」列的說明在表下。
            </dd>
          </div>
          <div>
            <dt>納音</dt>
            <dd>每組干支都有傳統的五行名稱，最後一字表示納音五行。</dd>
          </div>
          <div>
            <dt>空亡</dt>
            <dd>
              每十組干支為一旬，這一旬沒排到的兩個地支稱為空亡。日旬以日柱為準，年旬以年柱為準。
            </dd>
          </div>
          <div>
            <dt>落空亡</dt>
            <dd>這一柱的地支，是不是日旬或年旬的空亡地支。</dd>
          </div>
          <div>
            <dt>柱空亡</dt>
            <dd>改用這一柱自己的干支找所屬的旬，得到的兩個空亡地支。只列出，不表示這一柱落空。</dd>
          </div>
          <div>
            <dt>神煞</dt>
            <dd>
              按干支組合查得的傳統名稱。「日上見」只標在日干查到的天德貴人、月德貴人。「落在本柱」指有些神煞通常不算作為依據的那一柱，卻剛好查到那裡。德秀貴人屬擴充項目，多數命盤都會出現，不是稀有的標記。
            </dd>
          </div>
        </dl>
      </details>
      <label v-if="luckColumns.length > 0" class="check luck-toggle">
        <input v-model="showLuckColumns" type="checkbox" />
        <span>顯示大運與流年</span>
      </label>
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
            <th v-for="luck in shownLuckColumns" :key="luck.column" scope="col" class="is-luck">
              {{ LUCK_HEADINGS[luck.column] }}
              <small v-if="luck.message === null">{{ luck.year }}</small>
            </th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">十神</th>
            <template v-for="pos in PILLAR_ORDER" :key="pos">
              <td v-if="!pillars[pos]" class="is-blank" :rowspan="dataRowCount">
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
            <template v-for="luck in shownLuckColumns" :key="luck.column">
              <td
                v-if="luck.message !== null"
                class="is-message"
                :data-luck="luck.column"
                :rowspan="dataRowCount"
              >
                <span class="message-slip">{{ luck.message }}</span>
              </td>
              <td v-else class="is-luck" :data-luck="luck.column">
                <template v-if="luck.stemTenGod">{{ TEN_GOD_LABELS[luck.stemTenGod] }}</template>
                <Undetermined
                  v-else
                  class="cell-note"
                  :fields="undeterminedFields"
                  :path="luck.stemPath"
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
              <span :class="['ganzhi-char', 'e' + pillar.stem_element]">
                {{ stemName(pillar.ganzhi.stem) }}
              </span>
              <span :class="['elem-badge', 'e' + pillar.stem_element]">
                {{ YIN_YANG_LABELS[pillar.stem_yin_yang] }}{{ elementName(pillar.stem_element) }}
              </span>
            </td>
            <td
              v-for="luck in ganzhiLuckColumns"
              :key="luck.column"
              class="is-luck"
              :data-luck="luck.column"
            >
              <span :class="['ganzhi-char', 'e' + STEM_ELEMENTS[luck.ganzhi.stem]]">
                {{ stemName(luck.ganzhi.stem) }}
              </span>
              <span :class="['elem-badge', 'e' + STEM_ELEMENTS[luck.ganzhi.stem]]">
                {{ stemTraits(luck.ganzhi.stem) }}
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
              <span :class="['ganzhi-char', 'e' + pillar.branch_element]">
                {{ branchName(pillar.ganzhi.branch) }}
              </span>
              <span :class="['elem-badge', 'e' + pillar.branch_element]">
                {{ YIN_YANG_LABELS[pillar.branch_yin_yang]
                }}{{ elementName(pillar.branch_element) }}
              </span>
            </td>
            <td
              v-for="luck in ganzhiLuckColumns"
              :key="luck.column"
              class="is-luck"
              :data-luck="luck.column"
            >
              <span :class="['ganzhi-char', 'e' + BRANCH_ELEMENTS[luck.ganzhi.branch]]">
                {{ branchName(luck.ganzhi.branch) }}
              </span>
              <span :class="['elem-badge', 'e' + BRANCH_ELEMENTS[luck.ganzhi.branch]]">
                {{ branchTraits(luck.ganzhi.branch) }}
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
                  <span v-show="showDetails" class="hidden-qi">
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
            <td
              v-for="luck in ganzhiLuckColumns"
              :key="luck.column"
              class="is-luck"
              :data-luck="luck.column"
            >
              <ul class="hidden-list">
                <li v-for="hidden in luck.hiddenStems" :key="hidden.stem" class="hidden-item">
                  <span :class="['hidden-stem', 'e' + hidden.element]">
                    {{ stemName(hidden.stem) }}{{ elementName(hidden.element) }}
                  </span>
                  <span v-if="hidden.ten_god" class="hidden-god">
                    {{ TEN_GOD_LABELS[hidden.ten_god] }}
                  </span>
                </li>
              </ul>
              <Undetermined
                v-if="luck.hiddenStems.some((hidden) => !hidden.ten_god)"
                class="cell-note hidden-note"
                :fields="undeterminedFields"
                :path="luck.hiddenPath"
                subject="十神"
              />
            </td>
          </tr>

          <tr v-show="showDetails" :id="scope.id('pillar-growth-stage')">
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
            <td
              v-for="{ column } in ganzhiLuckColumns"
              :key="column"
              class="is-luck"
              :data-luck="column"
            >
              <span role="img" aria-label="不列">—</span>
            </td>
          </tr>

          <tr v-show="showDetails" :id="scope.id('pillar-own-growth-stage')">
            <th scope="row">自坐</th>
            <td
              v-for="{ pos, pillar } in knownPillars"
              :key="pos"
              :class="{ 'is-day': pos === 'day' }"
            >
              {{ GROWTH_STAGE_LABELS[pillar.own_growth_stage] }}
            </td>
            <td
              v-for="{ column } in ganzhiLuckColumns"
              :key="column"
              class="is-luck"
              :data-luck="column"
            >
              <span role="img" aria-label="不列">—</span>
            </td>
          </tr>

          <tr v-show="showDetails" :id="scope.id('pillar-nayin')">
            <th scope="row">納音</th>
            <td
              v-for="{ pos, pillar } in knownPillars"
              :key="pos"
              :class="{ 'is-day': pos === 'day' }"
            >
              <span :class="['nayin', 'e' + pillar.nayin.element]">
                {{ NAYIN_LABELS[pillar.nayin.code] }}
                <span class="sr-only">，五行屬{{ elementName(pillar.nayin.element) }}</span>
              </span>
            </td>
            <td
              v-for="{ column } in ganzhiLuckColumns"
              :key="column"
              class="is-luck"
              :data-luck="column"
            >
              <span role="img" aria-label="不列">—</span>
            </td>
          </tr>

          <tr v-show="showDetails" :id="scope.id('pillar-void')">
            <th scope="row">落<wbr />空亡</th>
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
            <td
              v-for="{ column } in ganzhiLuckColumns"
              :key="column"
              class="is-luck"
              :data-luck="column"
            >
              <span role="img" aria-label="不列">—</span>
            </td>
          </tr>

          <tr v-show="showDetails" :id="scope.id('pillar-own-void')">
            <th scope="row">柱<wbr />空亡</th>
            <td
              v-for="{ pos, pillar } in knownPillars"
              :key="pos"
              :class="{ 'is-day': pos === 'day' }"
            >
              {{ pillar.pillar_void.void_branches.map(branchName).join('') }}
            </td>
            <td
              v-for="{ column } in ganzhiLuckColumns"
              :key="column"
              class="is-luck"
              :data-luck="column"
            >
              <span role="img" aria-label="不列">—</span>
            </td>
          </tr>

          <tr v-if="shensha" v-show="showDetails" :id="scope.id('pillar-shensha')">
            <th scope="row">神煞</th>
            <td v-for="{ pos } in knownPillars" :key="pos" :class="{ 'is-day': pos === 'day' }">
              <p
                v-for="line in shenshaLines(pos)"
                :key="line.set"
                class="shensha-line"
                :data-shensha-set="line.set"
              >
                <span v-if="line.set === 'extended'">擴充</span>
                <span v-for="name in line.names" :key="name">{{ name }}</span>
              </p>
              <template v-if="shenshaLines(pos).length === 0">—</template>
            </td>
            <td
              v-for="{ column } in ganzhiLuckColumns"
              :key="column"
              class="is-luck"
              :data-luck="column"
            >
              <span role="img" aria-label="不列">—</span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div class="pillars-more">
      <button
        type="button"
        class="text-button"
        :aria-expanded="showDetails"
        :aria-controls="detailIds"
        :aria-label="scope.label(detailsText)"
        @click="showDetails = !showDetails"
      >
        {{ detailsText }}
      </button>
    </div>

    <div v-show="showDetails" :id="scope.id('pillar-notes')" data-testid="pillar-notes">
      <div class="foot wrap-by-clause">
        <p>自坐：各柱天干對同柱地支的十二長生。名稱是古書用語，只供對照。</p>
        <template v-if="shensha">
          <p data-testid="shensha-neutral-note">神煞：{{ SHENSHA_NEUTRAL_NOTE }}。</p>
          <p v-if="selfSeatText" data-testid="self-seat-line">
            落在本柱（不算命中）：{{ selfSeatText }}
          </p>
        </template>
      </div>

      <ShenshaNotes v-if="shensha" :shensha="shensha" />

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
    </div>
  </section>
</template>

<style scoped>
.pillars-panel .panel-head {
  margin-bottom: 4px;
}

.pillars-tools {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  flex-wrap: wrap;
  column-gap: 12px;
}

.pillars-tools details[open] {
  flex-basis: 100%;
}

.luck-toggle {
  margin-left: auto;
  margin-bottom: 8px;
}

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

/* 年份不撐寬這一欄：可以伸進格子的內距，離框線至少 2px，還放不下才換行。 */
.pillars-table thead small {
  display: block;
  contain: inline-size;
  margin-inline: -6px;
  font: 400 12.5px / 1.4 var(--sans);
  /* 空格縮到幾乎沒有，「約 2043 起」才留在一行：並列的候選命盤只有一張寫「約」，多一行就和另一張錯開。 */
  word-spacing: -0.22em;
  white-space: normal;
  color: var(--muted);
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

.pillars-table :is(thead th, tbody td).is-luck {
  background: var(--tag-bg);
}

.pillars-table td.is-message {
  background: var(--tag-bg);
  vertical-align: middle;
}

/* 整欄只有一句話時直排，像留白處的題籤。 */
.message-slip {
  display: inline-block;
  writing-mode: vertical-rl;
  font: 600 15px / 1.4 var(--serif);
  letter-spacing: 0.14em;
  color: var(--ink);
}

.shensha-line {
  display: flex;
  flex-direction: column;
  gap: 2px;
  font-size: 13px;
  line-height: 1.5;
}

.shensha-line + .shensha-line {
  margin-top: 6px;
  padding-top: 6px;
  border-top: 1px dashed var(--line);
}

.pillars-more {
  margin-top: 14px;
}

.pillars-more .text-button {
  min-height: 36px;
  text-align: left;
}

.nayin {
  display: inline-block;
  position: relative;
  font-weight: 600;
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
  line-height: 1.45;
}

.hidden-item + .hidden-item {
  padding-top: 5px;
  border-top: 1px dotted var(--line);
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

/* 避免神煞名稱長短改變各柱欄寬。寬欄可把藏干與十神並排。 */
@container (width >= 640px) {
  .pillars-table {
    table-layout: fixed;
  }

  .pillars-table thead .is-luck {
    width: 12%;
  }

  .hidden-item {
    flex-flow: row wrap;
    justify-content: center;
    column-gap: 6px;
    font-size: 14px;
  }

  .hidden-qi {
    flex-basis: 100%;
    font-size: 13px;
  }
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

  .pillars-table thead th {
    font-size: 13.5px;
    white-space: nowrap;
  }

  /* 年份可以伸進格子的內距，「約 2033」才放得進一行。 */
  .pillars-table thead small {
    margin-inline: -3px;
    font-size: 12px;
  }

  .seal-mini {
    padding-inline: 5px;
    white-space: nowrap;
  }

  /* 320 px 時日柱欄最窄，內距讓給印章。 */
  .pillars-table td:has(.seal-mini) {
    padding-inline: 0;
  }

  .pillars-table thead th:first-child {
    width: 34px;
    font-size: 13px;
  }

  .pillars-table thead th.is-blank {
    width: 42px;
  }

  /* 三個字的列名放不下，只在「空亡」之前換行。 */
  .pillars-table tbody th {
    width: auto;
    font-size: 13px;
    white-space: normal;
    word-break: keep-all;
  }

  .cell-note,
  .void-tag {
    font-size: 12.5px;
  }

  /* 欄寬放不下四個字，折成等長兩行。 */
  .cell-note :deep(.undetermined__verdict) {
    display: inline-block;
    white-space: normal;
    text-wrap: balance;
  }

  .blank-slip {
    padding-inline: 2px;
  }

  .pillars-table td:has(.hidden-list) {
    padding-inline: 2px;
  }

  .pillars-table td:has(.nayin) {
    padding-inline: 1px;
  }

  .nayin {
    font-size: 12.5px;
  }

  .shensha-line {
    gap: 0;
  }

  .shensha-line span + span {
    margin-top: 5px;
    padding-top: 5px;
    border-top: 1px dotted var(--line);
  }

  /* 氣位名稱只在括號與空格處換行；全形括號外側的空白可以伸進格子的內距。 */
  .hidden-qi {
    margin-inline: -3px;
    font-size: 11px;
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
