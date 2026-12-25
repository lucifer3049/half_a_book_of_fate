<script setup lang="ts">
/**
 * 流年檢視（tasks T132、T149、T220；FR-035、FR-058、FR-060、FR-062；US3 #7、#11–#14；US4 #3；
 * US5 #1、#6）。
 * 年份清單由選擇的大運限定（`selectableYears`），選「全部」時是後端的整個流年範圍。
 * 選擇其中一年，顯示干支、十神、所屬大運分段（起訖時刻與歸屬）與事件；
 * 與原局的事件整年另列一次。天剋地沖的「歲剋日」「日剋歲」是不同的事件項目。
 * 交運時刻只知範圍時，歸屬未定的一段並列兩種可能，不標示哪一個較可能。
 * 選擇只影響顯示，不送出請求；不呈現吉凶、喜忌或斷言。
 */
import { computed } from 'vue';
import type { components } from '../../api/schema.gen';
import {
  ATTRIBUTION_KIND_LABELS,
  BOUNDARY_CONDITION_LABELS,
  BOUNDARY_MOMENT_LABELS,
  EVENT_TYPE_LABELS,
  MEMBER_KIND_LABELS,
  PILLAR_POSITION_LABELS,
  RELATION_TYPE_LABELS,
  SEGMENT_STATUS_LABELS,
  TEN_GOD_LABELS,
  branchName,
  findUndetermined,
  ganzhiName,
  localDateTime,
  stemName,
  undeterminedReason,
} from '../../labels';
import { useViewPrefsStore } from '../../stores/viewPrefs';
import BasisNote from './BasisNote.vue';
import { useChartScope } from './chartScope';
import Undetermined from './Undetermined.vue';

type LiunianEntry = components['schemas']['LiunianEntry'];
type DayunStep = components['schemas']['DayunStep'];
type ChartEvent = components['schemas']['ChartEvent'];
type Member = components['schemas']['Member'];
type Attribution = components['schemas']['Attribution'];

export interface LiunianViewerProps {
  liunian: readonly LiunianEntry[] | null;
  dayunSteps: readonly DayunStep[];
  partialBasis?: readonly components['schemas']['PartialBasis'][];
  undeterminedFields?: readonly components['schemas']['UndeterminedField'][];
  /** 選擇的大運之下的年份。 */
  selectableYears: readonly number[];
}

const props = withDefaults(defineProps<LiunianViewerProps>(), {
  partialBasis: () => [],
  undeterminedFields: () => [],
});
const prefs = useViewPrefsStore();
const scope = useChartScope();

const selectableEntries = computed(
  () => props.liunian?.filter(({ year }) => props.selectableYears.includes(year)) ?? [],
);

/** 選定年份在清單的索引，也是 `undetermined_fields` 路徑的索引；不在這張命盤的範圍時為 -1。 */
const selectedIndex = computed(
  () => props.liunian?.findIndex((entry) => entry.year === prefs.selectedLiunianYear) ?? -1,
);
const selected = computed(() => props.liunian?.[selectedIndex.value]);

const selectedYear = computed<string>({
  get: () => (selected.value ? String(selected.value.year) : ''),
  set: (value) => {
    const entry = props.liunian?.find((item) => String(item.year) === value);
    if (entry) prefs.selectLiunianYear(entry.year);
  },
});

function segmentPath(segmentIndex: number): string {
  return `/liunian/${selectedIndex.value}/segments/${segmentIndex}`;
}

/** 歸屬未定的原因；清單查不到時不寫。 */
function segmentReason(segmentIndex: number): string {
  const field = findUndetermined(props.undeterminedFields, segmentPath(segmentIndex));
  return field ? undeterminedReason(field.reason, field.upstream_code) : '';
}

function memberText(member: Member, nullPositionLabel: string | null): string {
  const char = member.kind === 'stem' ? stemName(member.value) : branchName(member.value);
  if (member.position) {
    return `${char}（${PILLAR_POSITION_LABELS[member.position]}${MEMBER_KIND_LABELS[member.kind]}）`;
  }
  return nullPositionLabel ? `${char}（${nullPositionLabel}）` : char;
}

function targetText(event: ChartEvent): string {
  const { target } = event;
  if (target.kind === 'dayun_step')
    return target.step === null ? '對大運' : `對第 ${target.step} 步大運`;
  return target.position ? `對${PILLAR_POSITION_LABELS[target.position]}` : '對原局';
}

/** 事件的文字，分成換行時不拆開的幾段，例如「地支六合：」「未、」「午，」「對第 1 步大運」。 */
function eventUnits(event: ChartEvent, nullPositionLabel: string | null): string[] {
  const members = event.members.map((m) => memberText(m, nullPositionLabel));
  const upgrade = event.upgrade_to ? `，升級為${RELATION_TYPE_LABELS[event.upgrade_to]}` : '';
  return [
    `${EVENT_TYPE_LABELS[event.type]}：`,
    ...members.map((text, i) => text + (i < members.length - 1 ? '、' : '，')),
    targetText(event) + upgrade,
  ];
}

function attributionName(attribution: Attribution): string {
  if (attribution.kind !== 'dayun' || attribution.step === null) {
    return ATTRIBUTION_KIND_LABELS[attribution.kind];
  }
  const step = props.dayunSteps.find((item) => item.step === attribution.step);
  const name = step ? `（${ganzhiName(step.ganzhi)}）` : '';
  return `第 ${attribution.step} 步${ATTRIBUTION_KIND_LABELS.dayun}${name}`;
}
</script>

<template>
  <section class="panel liunian" :aria-labelledby="scope.labelledBy('liunian-title')">
    <div class="panel-head">
      <h2 :id="scope.id('liunian-title')">流年</h2>
    </div>

    <template v-if="liunian">
      <details class="term-guide">
        <summary>流年與干支關係說明</summary>
        <dl>
          <div>
            <dt>流年</dt>
            <dd>每年一組干支，分別和出生四柱（原局）、當步大運比對。</dd>
          </div>
          <div>
            <dt>行運伏吟</dt>
            <dd>流年與原局某一柱的天干、地支都相同。</dd>
          </div>
          <div>
            <dt>歲運並臨</dt>
            <dd>流年與大運的天干、地支都相同。</dd>
          </div>
          <div>
            <dt>反吟</dt>
            <dd>兩組干支的天干相沖，地支也相沖。</dd>
          </div>
          <div>
            <dt>天剋地沖</dt>
            <dd>流年與日柱的天干相剋、地支相沖。「歲剋日」是流年天干剋日干，「日剋歲」則相反。</dd>
          </div>
        </dl>
      </details>
      <div class="liunian__picker">
        <label :for="scope.id('liunian-year')">選擇流年</label>
        <select :id="scope.id('liunian-year')" v-model="selectedYear">
          <option v-if="!selected" value="" disabled>請選擇流年</option>
          <option v-for="entry in selectableEntries" :key="entry.year" :value="String(entry.year)">
            {{ entry.year }}（{{ ganzhiName(entry.ganzhi) }}）
          </option>
        </select>
      </div>
      <p
        v-if="!selected && prefs.selectedLiunianYear !== null"
        class="liunian__out-of-range wrap-by-clause"
        data-testid="liunian-out-of-range"
      >
        {{ prefs.selectedLiunianYear }} 年不在這張命盤的流年範圍（{{ liunian[0]?.year }}～{{
          liunian.at(-1)?.year
        }}
        年）內，請另選一年。
      </p>
    </template>
    <Undetermined v-else :fields="undeterminedFields" path="/liunian" subject="流年" block />

    <div v-if="selected" class="liunian__detail" data-testid="liunian-detail">
      <h3 class="liunian__year">{{ selected.year }} 年・{{ ganzhiName(selected.ganzhi) }}</h3>
      <dl class="facts">
        <div>
          <dt>天干十神</dt>
          <dd>
            <template v-if="selected.stem_ten_god">
              {{ TEN_GOD_LABELS[selected.stem_ten_god] }}
            </template>
            <Undetermined
              v-else
              class="liunian__fact-note"
              :fields="undeterminedFields"
              :path="`/liunian/${selectedIndex}/stem_ten_god`"
            />
          </dd>
        </div>
        <div>
          <dt>藏干十神</dt>
          <dd>
            <template v-for="(item, i) in selected.hidden_stem_ten_gods" :key="i">
              <template v-if="i > 0">、</template>{{ stemName(item.stem)
              }}{{ item.ten_god ? TEN_GOD_LABELS[item.ten_god] : '' }}
            </template>
            <Undetermined
              v-if="selected.hidden_stem_ten_gods.some((item) => !item.ten_god)"
              class="liunian__fact-note"
              :fields="undeterminedFields"
              :path="`/liunian/${selectedIndex}/hidden_stem_ten_gods`"
              subject="十神"
            />
          </dd>
        </div>
        <div>
          <dt>虛歲</dt>
          <dd>{{ selected.virtual_age }}</dd>
        </div>
        <div v-if="selected.is_change_year">
          <dt>換運</dt>
          <dd>換運年</dd>
        </div>
      </dl>

      <h4 class="liunian__sub">所屬大運</h4>
      <ol class="liunian__segments">
        <li
          v-for="(segment, i) in selected.segments"
          :key="i"
          class="liunian__segment"
          data-testid="liunian-segment"
          :data-status="segment.status"
          :data-undetermined="segment.status === 'undetermined' ? segmentPath(i) : undefined"
        >
          <!-- `boundary` 只有歸屬未定的一段才有值：未定的是這個界限的實際時刻。 -->
          <div v-if="segment.boundary" class="open-segment">
            <p class="open-segment__head">
              <span>
                <span class="open-segment__instant">{{ localDateTime(segment.start) }} 至</span>
                {{ ' ' }}<span class="open-segment__instant">{{ localDateTime(segment.end) }}</span>
              </span>
              <strong>{{ SEGMENT_STATUS_LABELS[segment.status] }}</strong>
            </p>
            <p v-if="segmentReason(i)" class="wrap-by-clause">原因：{{ segmentReason(i) }}</p>
            <p class="wrap-by-clause">
              會隨{{
                BOUNDARY_MOMENT_LABELS[segment.boundary.kind]
              }}改變的，是所屬大運與大運事件；與原局的事件不變。
            </p>
            <div class="open-segment__options">
              <template v-for="(item, j) in segment.attributions" :key="j">
                <span v-if="j > 0" class="open-segment__or">或</span>
                <div
                  class="open-segment__option wrap-by-clause"
                  data-testid="segment-option"
                  :data-condition="item.condition"
                >
                  <strong v-if="item.condition">
                    {{ BOUNDARY_CONDITION_LABELS[segment.boundary.kind][item.condition] }}
                  </strong>
                  <p>所屬大運：{{ attributionName(item.attribution) }}</p>
                  <p>大運事件：{{ item.dayun_events.length > 0 ? '' : '沒有' }}</p>
                  <ul v-if="item.dayun_events.length > 0" class="liunian__events">
                    <li v-for="(event, k) in item.dayun_events" :key="k">
                      <span
                        v-for="(unit, u) in eventUnits(event, null)"
                        :key="u"
                        class="liunian__unit"
                      >
                        {{ unit }}
                      </span>
                    </li>
                  </ul>
                </div>
              </template>
            </div>
          </div>
          <template v-else>
            <p>{{ localDateTime(segment.start) }} 至 {{ localDateTime(segment.end) }}</p>
            <ul class="liunian__attributions">
              <li v-for="(item, j) in segment.attributions" :key="j">
                {{ attributionName(item.attribution) }}
                <ul v-if="item.dayun_events.length > 0" class="liunian__events">
                  <li v-for="(event, k) in item.dayun_events" :key="k">
                    <span
                      v-for="(unit, u) in eventUnits(event, null)"
                      :key="u"
                      class="liunian__unit"
                    >
                      {{ unit }}
                    </span>
                  </li>
                </ul>
              </li>
            </ul>
          </template>
        </li>
      </ol>

      <div data-testid="liunian-natal-events">
        <h4 class="liunian__sub">與原局的事件（整年列一次）</h4>
        <BasisNote :partial-basis="partialBasis" />
        <ul v-if="selected.natal_events.length > 0" class="liunian__events">
          <li v-for="(event, i) in selected.natal_events" :key="i">
            <span v-for="(unit, u) in eventUnits(event, '流年')" :key="u" class="liunian__unit">
              {{ unit }}
            </span>
          </li>
        </ul>
        <p v-else>
          {{ partialBasis.length > 0 ? '已知的柱沒有與這一年的事件。' : '沒有與原局的事件。' }}
        </p>
      </div>
    </div>
  </section>
</template>

<style scoped>
.liunian__picker {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}

.liunian__picker select {
  min-height: 44px;
  max-width: 100%;
  padding: 6px 10px;
  border: 1px solid var(--control-border);
  border-radius: var(--radius-sm);
  background: var(--surface);
  font: inherit;
}

.liunian__picker select:focus-visible {
  outline: var(--focus-ring);
  outline-offset: 2px;
}

.liunian__out-of-range {
  margin-top: 16px;
  padding: 14px 16px;
  border: 1px dashed var(--control-border);
  border-radius: var(--radius-md);
  color: var(--muted);
}

.liunian__detail {
  container-type: inline-size;
}

.liunian__year {
  margin: 16px 0 8px;
  font-size: 19px;
  letter-spacing: 0.08em;
}

.liunian__sub {
  margin-top: 14px;
  font-size: 15px;
}

.liunian__segments,
.liunian__attributions,
.liunian__events {
  margin: 6px 0 0;
  padding-left: 1.2em;
  line-height: 1.8;
  overflow-wrap: anywhere;
}

.liunian__unit {
  white-space: nowrap;
}

.liunian__fact-note {
  display: block;
  font: 400 13.5px / 1.5 var(--sans);
}

/* 歸屬未定的一段是一張卡片；兩種可能外觀相同，不分主次（約定 §4.5）。 */
.open-segment {
  margin: 6px 0;
  padding: 14px 16px;
  border: 1px solid var(--control-border);
  border-radius: var(--radius-md);
  background: var(--surface);
  line-height: 1.7;
}

.open-segment__head {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 2px 12px;
}

.open-segment__instant {
  white-space: nowrap;
}

.open-segment__head strong {
  font-family: var(--serif);
  color: var(--accent);
}

.open-segment__options {
  display: grid;
  gap: 8px;
  margin-top: 12px;
}

.open-segment__option {
  padding: 10px 12px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  background: var(--panel);
}

.open-segment__option strong {
  font-family: var(--serif);
  color: var(--heading);
}

.open-segment__or {
  justify-self: center;
  align-self: center;
  font: 600 15px var(--serif);
  color: var(--muted);
}

@container (width >= 480px) {
  .open-segment__options {
    grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr);
    column-gap: 12px;
  }
}
</style>
