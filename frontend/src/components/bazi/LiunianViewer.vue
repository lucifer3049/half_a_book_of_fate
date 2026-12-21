<script setup lang="ts">
/**
 * 流年檢視（tasks T132；FR-058、FR-062；US3 #7、#11–#14；US4 #3）。
 * 選擇後端流年範圍內任一年，顯示干支、十神、所屬大運分段（起訖時刻與歸屬）與事件；
 * 與原局的事件整年另列一次。天剋地沖的「歲剋日」「日剋歲」是不同的事件項目。
 * 依裝置日期預選當年只影響顯示，不送出請求；不呈現吉凶、喜忌或斷言。
 */
import { computed } from 'vue';
import type { components } from '../../api/schema.gen';
import {
  ATTRIBUTION_KIND_LABELS,
  BOUNDARY_KIND_LABELS,
  EVENT_TYPE_LABELS,
  MEMBER_KIND_LABELS,
  PILLAR_POSITION_LABELS,
  RELATION_TYPE_LABELS,
  SEGMENT_CONDITION_LABELS,
  SEGMENT_STATUS_LABELS,
  TEN_GOD_LABELS,
  UNDETERMINED_REASON_LABELS,
  branchName,
  ganzhiName,
  stemName,
} from '../../labels';
import { useViewPrefsStore } from '../../stores/viewPrefs';

type LiunianEntry = components['schemas']['LiunianEntry'];
type DayunStep = components['schemas']['DayunStep'];
type ChartEvent = components['schemas']['ChartEvent'];
type Member = components['schemas']['Member'];
type Attribution = components['schemas']['Attribution'];
type SegmentAttribution = components['schemas']['SegmentAttribution'];

export interface LiunianViewerProps {
  liunian: readonly LiunianEntry[];
  dayunSteps: readonly DayunStep[];
}

const props = defineProps<LiunianViewerProps>();
const prefs = useViewPrefsStore();

function hasYear(year: number | null): year is number {
  return year !== null && props.liunian.some((entry) => entry.year === year);
}

// 預選：沿用已選年份；否則依裝置日期選當年（不在範圍內時選第一年）。只改顯示偏好。
if (!hasYear(prefs.selectedLiunianYear)) {
  const thisYear = new Date().getFullYear();
  prefs.selectLiunianYear(hasYear(thisYear) ? thisYear : (props.liunian[0]?.year ?? null));
}

const selectedYear = computed<string>({
  get: () => (prefs.selectedLiunianYear === null ? '' : String(prefs.selectedLiunianYear)),
  set: (value) => {
    const entry = props.liunian.find((item) => String(item.year) === value);
    if (entry) prefs.selectLiunianYear(entry.year);
  },
});

const selected = computed(() =>
  props.liunian.find((entry) => entry.year === prefs.selectedLiunianYear),
);

/** 後端 LocalDateTime（YYYY-MM-DDTHH:MM:SS）只換成易讀格式，不做時區或日期運算。 */
function localDateTime(value: string): string {
  return value.slice(0, 16).replace('T', ' ');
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

function eventText(event: ChartEvent, nullPositionLabel: string | null): string {
  const members = event.members.map((m) => memberText(m, nullPositionLabel)).join('、');
  const upgrade = event.upgrade_to ? `，升級為${RELATION_TYPE_LABELS[event.upgrade_to]}` : '';
  return `${EVENT_TYPE_LABELS[event.type]}：${members}，${targetText(event)}${upgrade}`;
}

function attributionName(attribution: Attribution): string {
  if (attribution.kind !== 'dayun' || attribution.step === null) {
    return ATTRIBUTION_KIND_LABELS[attribution.kind];
  }
  const step = props.dayunSteps.find((item) => item.step === attribution.step);
  const name = step ? `（${ganzhiName(step.ganzhi)}）` : '';
  return `第 ${attribution.step} 步${ATTRIBUTION_KIND_LABELS.dayun}${name}`;
}

/** 歸屬未定段的每種可能前綴條件（若尚未交運／若已交運）。 */
function attributionText(item: SegmentAttribution): string {
  const condition = item.condition ? `${SEGMENT_CONDITION_LABELS[item.condition]}：` : '';
  return condition + attributionName(item.attribution);
}
</script>

<template>
  <section class="panel liunian" aria-labelledby="liunian-title">
    <div class="panel-head">
      <h2 id="liunian-title">流年</h2>
    </div>

    <div class="liunian__picker">
      <label for="liunian-year">選擇流年</label>
      <select id="liunian-year" v-model="selectedYear">
        <option v-for="entry in liunian" :key="entry.year" :value="String(entry.year)">
          {{ entry.year }}（{{ ganzhiName(entry.ganzhi) }}）
        </option>
      </select>
    </div>

    <div v-if="selected" class="liunian__detail" data-testid="liunian-detail">
      <h3 class="liunian__year">{{ selected.year }} 年・{{ ganzhiName(selected.ganzhi) }}</h3>
      <dl class="facts">
        <div>
          <dt>天干十神</dt>
          <dd>{{ selected.stem_ten_god ? TEN_GOD_LABELS[selected.stem_ten_god] : '—' }}</dd>
        </div>
        <div>
          <dt>藏干十神</dt>
          <dd>
            <template v-for="(item, i) in selected.hidden_stem_ten_gods" :key="i">
              <template v-if="i > 0">、</template>{{ stemName(item.stem)
              }}{{ item.ten_god ? TEN_GOD_LABELS[item.ten_god] : '' }}
            </template>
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
        >
          <p>
            {{ localDateTime(segment.start) }} 至 {{ localDateTime(segment.end) }}
            <template v-if="segment.status === 'undetermined'">
              ・{{ SEGMENT_STATUS_LABELS[segment.status] }}
              <template v-if="segment.undetermined_reason">
                （{{ UNDETERMINED_REASON_LABELS[segment.undetermined_reason] }}）
              </template>
            </template>
            <template v-if="segment.boundary">
              ・{{ BOUNDARY_KIND_LABELS[segment.boundary.kind] }}
            </template>
          </p>
          <ul class="liunian__attributions">
            <li v-for="(item, j) in segment.attributions" :key="j">
              {{ attributionText(item) }}
              <ul v-if="item.dayun_events.length > 0" class="liunian__events">
                <li v-for="(event, k) in item.dayun_events" :key="k">
                  {{ eventText(event, null) }}
                </li>
              </ul>
            </li>
          </ul>
        </li>
      </ol>

      <div data-testid="liunian-natal-events">
        <h4 class="liunian__sub">與原局的事件（整年列一次）</h4>
        <ul v-if="selected.natal_events.length > 0" class="liunian__events">
          <li v-for="(event, i) in selected.natal_events" :key="i">
            {{ eventText(event, '流年') }}
          </li>
        </ul>
        <p v-else>沒有與原局的事件。</p>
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

.liunian__year {
  margin-top: 16px;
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
</style>
