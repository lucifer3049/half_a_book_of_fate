<script setup lang="ts">
/**
 * 兩張候選命盤並列（tasks T149、T219、T220、T344；FR-039、FR-060～FR-062、FR-067、FR-068、FR-074；
 * US5 #2、#8、#10；research R-25、R-45）。
 * 各自標明分歧條件與交接時刻，內容與單張命盤相同；不預先選定、不合併，兩張外觀一致。
 * 寬度足夠時左右並列、同名區塊上緣對齊、四柱表逐列同高，否則依序排列；捲動時頂端都留著目前是哪一張。
 */
import { computed, useTemplateRef } from 'vue';
import type { components } from '../../api/schema.gen';
import {
  SOLAR_TERM_LABELS,
  TRANSITION_CONDITION_LABELS,
  ganzhiName,
  localDateTime,
} from '../../labels';
import { useViewPrefsStore } from '../../stores/viewPrefs';
import BoundaryNotices from './BoundaryNotices.vue';
import ChartFacts from './ChartFacts.vue';
import ChartFold from './ChartFold.vue';
import ChartSections from './ChartSections.vue';
import VersionSummary from './VersionSummary.vue';
import YearBoundaryNote from './YearBoundaryNote.vue';
import { candidateScope, type TransitionCondition } from './chartScope';
import { placeLimitations } from './limitationPlacement';
import { useEqualRows } from './useEqualRows';

type S = components['schemas'];

export interface CandidateChartsProps {
  candidates: readonly S['ChartCandidate'][];
  calendar: S['CalendarResult'];
  meta: S['BaziMeta'];
}

const props = defineProps<CandidateChartsProps>();

// 兩張共用一個選定年份，只在這裡預選一次。
useViewPrefsStore().preselectLiunianYear(
  props.candidates.flatMap(({ chart }) => chart.liunian?.map((entry) => entry.year) ?? []),
);

const equalizeRows = useEqualRows(useTemplateRef<HTMLElement>('charts'));

const limitations = computed(() => placeLimitations(props.calendar.limitations, true));

/** 兩張候選命盤分歧在同一次交接。 */
const transition = computed(() => props.candidates[0]?.transition);

function titleId(condition: TransitionCondition): string {
  return candidateScope(condition).id('candidate-title');
}

/** 交接當下的出生地鐘錶時刻與偏移，由後端提供，例如「2024-02-04 16:27（UTC+08:00）」。 */
function transitionTime(at: S['ChartCandidateTransition']): string {
  return `${localDateTime(at.clock_local)}（UTC${at.utc_offset}）`;
}

/** 候選命盤的兩種年干支在各自的候選上（001 FR-024）。 */
function yearPillars(condition: TransitionCondition): S['YearPillarByBoundary'] {
  const own = props.calendar.candidates.find((candidate) => candidate.condition === condition);
  return (own ?? props.calendar).year_pillar_by_boundary;
}

/** 例如「癸卯年 乙丑月」；年柱不明時照寫，不猜。 */
function yearAndMonth({ year, month }: S['Pillars']): string {
  const yearText = year ? `${ganzhiName(year.ganzhi)}年` : '年柱無法判定';
  return month ? `${yearText} ${ganzhiName(month.ganzhi)}月` : yearText;
}
</script>

<template>
  <section class="candidates" data-testid="candidates" aria-labelledby="candidates-title">
    <div class="panel candidates__intro wrap-by-clause">
      <h2 id="candidates-title">兩張候選命盤</h2>
      <p v-if="transition">
        出生的可能時段跨過「{{ SOLAR_TERM_LABELS[transition.term_code] }}」交接時刻<span
          class="instant"
          v-text="`（${localDateTime(transition.clock_local)}`"
        />（UTC{{ transition.utc_offset }}）），交接前後的月柱不同，所以並列兩張完整的命盤。
      </p>
      <p>頁面不預先選定任何一張；知道更準的出生時間後重新排盤，就能確定。</p>
      <p>
        兩張命盤顯示同一個流年，改一張會同時套用到另一張，方便對照；大運各自選擇，因為兩張的起運時間可能不同。
      </p>
    </div>

    <!-- 固定的連結列以這一層為範圍：兩張命盤捲完就跟著離開。 -->
    <div class="candidates__body">
      <nav class="candidates__nav" aria-label="候選命盤">
        <a
          v-for="{ condition, chart } in candidates"
          :key="condition"
          :href="`#${titleId(condition)}`"
        >
          <b>{{ TRANSITION_CONDITION_LABELS[condition] }}</b>
          <span class="candidates__colon">：</span>
          <span>{{ yearAndMonth(chart.pillars) }}</span>
        </a>
      </nav>

      <div ref="charts" class="candidates__charts">
        <article
          v-for="candidate in candidates"
          :key="candidate.condition"
          class="candidate"
          data-testid="candidate-chart"
          :data-condition="candidate.condition"
          :aria-labelledby="titleId(candidate.condition)"
        >
          <div class="candidate__title">
            <h2 :id="titleId(candidate.condition)">
              {{ TRANSITION_CONDITION_LABELS[candidate.condition] }}
            </h2>
            <span>{{ yearAndMonth(candidate.chart.pillars) }}</span>
          </div>
          <div class="panel candidate__condition">
            <p class="candidate__when">
              若出生在{{ SOLAR_TERM_LABELS[candidate.transition.term_code] }}交接{{
                candidate.condition === 'before_transition' ? '之前' : '當時或之後'
              }}
            </p>
            <p data-testid="candidate-transition">
              <span>{{ SOLAR_TERM_LABELS[candidate.transition.term_code] }}交接時刻：</span>
              <time :datetime="candidate.transition.instant_utc">
                {{ transitionTime(candidate.transition) }}
              </time>
            </p>
          </div>
          <ChartSections
            :chart="candidate.chart"
            :calendar="calendar"
            :condition="candidate.condition"
            @toggled-all="equalizeRows"
          >
            <template #basics>
              <section
                class="panel"
                :aria-labelledby="
                  candidateScope(candidate.condition).labelledBy('chart-basics-title')
                "
              >
                <div class="panel-head">
                  <h2 :id="candidateScope(candidate.condition).id('chart-basics-title')">
                    基本資料
                  </h2>
                </div>
                <dl class="facts"><ChartFacts :chart="candidate.chart" /></dl>
                <YearBoundaryNote
                  :year-boundary="calendar.settings_applied.year_boundary"
                  :pillars="yearPillars(candidate.condition)"
                />
              </section>
            </template>
          </ChartSections>
        </article>
      </div>
    </div>

    <BoundaryNotices
      title="限制說明（兩張命盤共用）"
      title-id="candidate-limitations-title"
      :flags="[]"
      :extensions="[]"
      :limitations="limitations.visible"
    />
    <ChartFold class="advanced-data" section="advanced" title="進階資料（兩張命盤共用）">
      <BoundaryNotices
        title="其他限制說明"
        title-id="candidate-other-limitations-title"
        :flags="[]"
        :extensions="[]"
        :limitations="limitations.advanced"
      />
      <VersionSummary :meta="meta" :calendar-settings="calendar.settings_applied" />
    </ChartFold>
  </section>
</template>

<style scoped>
.candidates {
  /* 讓鍵盤焦點與連結到的標題避開固定列的高度。 */
  --sticky-clearance: 76px;

  container: candidates / inline-size;
  display: flex;
  flex-direction: column;
  gap: 22px;
  min-width: 0;
}

.candidates__intro h2 {
  margin-bottom: 10px;
  font-size: 21px;
  letter-spacing: 0.12em;
}

.candidates__intro p + p {
  margin-top: 6px;
}

/* 固定在頂端的標題列，內容捲到下緣時淡出：寬容器是頁內連結，窄容器是正在看的那一張的標題。 */
.candidates__nav,
.candidate__title {
  position: sticky;
  top: 0;
  z-index: 3;
  padding: 8px 0;
  background: var(--paper);
  box-shadow: 0 0 6px 5px var(--paper);
}

.candidates__nav a,
.candidate__title {
  display: flex;
  align-items: baseline;
  gap: 12px;
  font: 600 16px var(--serif);
  color: var(--accent);
}

.candidates__nav b,
.candidate__title h2 {
  font: 400 28px / 1.3 var(--hand);
  letter-spacing: 0.12em;
  color: var(--heading);
}

.candidates__nav a::after,
.candidate__title::after {
  content: '';
  flex: 1;
  align-self: center;
  height: 1px;
  background: linear-gradient(90deg, var(--gilt), transparent);
}

.candidates__nav {
  display: grid;
  gap: 8px 20px;
  margin-bottom: 14px;
}

.candidates__nav a {
  padding: 4px 0;
  border-radius: var(--radius-sm);
  text-decoration: none;
}

.candidates__charts {
  display: flex;
  flex-direction: column;
  gap: 40px;
}

.candidate {
  display: flex;
  flex-direction: column;
  gap: 22px;
  min-width: 0;
}

.candidate__title {
  margin-bottom: -8px;
}

.candidate__condition {
  font-size: 14px;
  color: var(--muted);
}

.candidate__when {
  font: 600 17px / 1.6 var(--serif);
  color: var(--heading);
}

.candidate__condition time {
  display: inline-block;
}

.candidate :deep(:is(a, button, input, select, summary, [tabindex])) {
  scroll-margin-top: var(--sticky-clearance);
}

/* 依序排列：頁內連結是兩個按鈕，不固定。 */
@container candidates (width < 780px) {
  .candidates__nav {
    position: static;
    padding: 0;
    background: none;
    box-shadow: none;
  }

  .candidates__nav a {
    align-items: center;
    justify-content: center;
    gap: 0;
    min-height: 44px;
    padding-inline: 12px;
    border: 1px solid var(--line);
    border-radius: var(--radius-pill);
    background: var(--pill);
    font-size: 15px;
    letter-spacing: 0.06em;
    color: var(--heading);
  }

  .candidates__nav a:hover {
    border-color: var(--gilt);
  }

  .candidates__nav b {
    font: inherit;
    letter-spacing: inherit;
  }

  .candidates__nav a::after {
    content: none;
  }
}

@container candidates (width >= 780px) {
  .candidates__nav,
  .candidates__charts {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    column-gap: 20px;
  }

  .candidates__nav a:hover b {
    text-decoration: underline 2px var(--gilt);
    text-underline-offset: 6px;
  }

  .candidates__charts {
    row-gap: 22px;
  }

  /* 兩張共用列高，同名區塊才會對齊：條件、部分判定說明、摘要、四柱、當步大運與流年、「想看更多」與十個收合區塊，共 16 列。 */
  .candidate {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    grid-template-rows: subgrid;
    grid-row: span calc(16 + var(--luck-rows, 0));
  }

  .candidate:has(> .boundary) {
    grid-row: span calc(17 + var(--luck-rows, 0));
  }

  /* 大運無法判定的候選沒有當步大運與流年，由四柱補滿那一列。 */
  .candidate:not(:has(> .current-luck)) :deep(> .pillars-panel) {
    grid-row: span 2;
  }

  /*
   * 大運與流年內部分成四列：標題；選擇、這一步的事件與十年；流年明細；大運總表。任一張展開時兩張都
   * 照這四列排，兩張選的大運不同，流年明細也同高。不支援的瀏覽器只是不對齊。
   */
  @supports selector(::details-content) {
    .candidates__charts:has(> .candidate > [data-section='luck'][open]) {
      --luck-rows: 3;
    }

    .candidate :deep(> [data-section='luck']) {
      grid-row: span calc(1 + var(--luck-rows, 0));
    }

    .candidate :deep(> [data-section='luck'][open]),
    .candidate :deep(> [data-section='luck'][open])::details-content,
    .candidate :deep(> [data-section='luck'][open] > .fold__body),
    .candidate :deep(> [data-section='luck'][open] .dayun) {
      display: grid;
      grid-template-columns: minmax(0, 1fr);
      grid-template-rows: subgrid;
      row-gap: 0;
    }

    .candidate :deep(> [data-section='luck'][open])::details-content,
    .candidate :deep(> [data-section='luck'][open] > .fold__body),
    .candidate :deep(> [data-section='luck'][open] .dayun) {
      grid-row: span 3;
    }
  }

  /* 四柱齊全的候選沒有部分判定說明，由條件補滿那一列。 */
  .candidate:not(:has(> .partial-notice)) > .candidate__condition {
    grid-row: span 2;
  }

  /*
   * 連結列已經是標題，每張命盤自己的標題只留給輔助技術與連結定位，不佔列高。
   * 用透明而不用裁切：裁切後瀏覽器會判定連結到的標題不在畫面上。
   */
  .candidate__title {
    display: contents;
  }

  .candidate__title::after {
    content: none;
  }

  .candidate__title > *,
  .candidates__colon {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    opacity: 0;
    white-space: nowrap;
  }

  .candidate__title h2 {
    scroll-margin-top: var(--sticky-clearance);
  }

  .candidate :deep(> .panel:not(.fold)) {
    padding: 18px 16px;
  }

  .candidate :deep(> .fold > :is(summary, .fold__body)) {
    padding-left: 16px;
  }

  .candidate :deep(> .fold > .fold__body) {
    padding-right: 16px;
  }

  /* 只展開一張的區塊時，另一張同名的標題列不跟著拉高。 */
  .candidate :deep(> .fold:not([open])) {
    align-self: start;
  }
}
</style>
