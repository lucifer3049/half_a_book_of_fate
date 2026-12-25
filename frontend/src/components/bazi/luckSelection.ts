/**
 * 選擇的大運與流年（tasks T211、T220、T276、T329；FR-062、FR-074、FR-078、FR-090；research R-25；
 * data-model §2.29）。
 *
 * 流年由兩張候選命盤共用，大運每張各選各的。哪一年屬於哪一步，一律讀後端流年分段的歸屬，不自行
 * 推算；換運年與歸屬未定的年份同時列在每一種可能的大運之下。
 */
import { computed, watch } from 'vue';
import type { components } from '../../api/schema.gen';
import { ATTRIBUTION_KIND_LABELS, SEGMENT_STATUS_LABELS } from '../../labels';
import { useViewPrefsStore, type ChartKey, type LuckChoice } from '../../stores/viewPrefs';

type S = components['schemas'];
type LiunianEntry = S['LiunianEntry'];
type Attribution = S['Attribution'];

/** 四柱表的大運欄或流年欄：一組干支，或說明為什麼沒有單一的干支。 */
export type LuckColumn = { readonly column: 'dayun' | 'liunian' } & (
  | { readonly message: string }
  | {
      readonly message: null;
      /** 欄標頭的年份，例如「2017 起」「約 2033 起」「2025」。 */
      readonly year: string;
      readonly ganzhi: S['GanZhi'];
      readonly stemTenGod: S['TenGod'] | null;
      readonly hiddenStems: readonly S['HiddenStem'][];
      /** 十神無法判定時，原因在 `undetermined_fields` 的路徑。 */
      readonly stemPath: string;
      readonly hiddenPath: string;
    }
);

function luckOf({ kind, step }: Attribution): LuckChoice {
  if (kind === 'childhood') return 'childhood';
  return kind === 'dayun' && step !== null ? step : 'all';
}

function belongsTo(entry: LiunianEntry, luck: LuckChoice): boolean {
  if (luck === 'all') return true;
  return entry.segments.some(({ attributions }) =>
    attributions.some(({ attribution }) => luckOf(attribution) === luck),
  );
}

/** 裝置的當地時刻，格式與分段的起訖相同，可以直接比先後。 */
function deviceLocalIso(now: Date): string {
  const pad = (value: number): string => String(value).padStart(2, '0');
  const date = [now.getFullYear(), pad(now.getMonth() + 1), pad(now.getDate())].join('-');
  return `${date}T${[now.getHours(), now.getMinutes(), now.getSeconds()].map(pad).join(':')}`;
}

function segmentsNow(entry: LiunianEntry, now: Date): S['LiunianSegment'][] {
  const instant = deviceLocalIso(now);
  return entry.segments.filter(({ start, end }) => start <= instant && instant < end);
}

/** 裝置的當年與此刻所屬的大運，不受選擇影響；當年不在流年清單時為 null。 */
export function currentLuck(
  entries: readonly LiunianEntry[],
): { readonly entry: LiunianEntry; readonly luck: LuckChoice | 'undetermined' } | null {
  const now = new Date();
  const entry = entries.find(({ year }) => year === now.getFullYear());
  if (!entry) return null;
  const [segment] = segmentsNow(entry, now);
  if (segment?.status === 'undetermined') return { entry, luck: 'undetermined' };
  const attribution = segment?.attributions[0]?.attribution;
  return { entry, luck: attribution ? luckOf(attribution) : 'all' };
}

/** 目前的時刻所屬的大運；選定的不是當年時，看那一整年。沒有唯一答案就不限大運。 */
function defaultLuck(entries: readonly LiunianEntry[], selected: LiunianEntry): LuckChoice {
  const now = new Date();
  if (!entries.some(({ year }) => year === now.getFullYear())) return 'all';
  const segments =
    selected.year === now.getFullYear() ? segmentsNow(selected, now) : selected.segments;
  const [only, ...others] = segments;
  if (!only || others.length > 0 || only.status === 'undetermined') return 'all';
  return only.attributions[0] ? luckOf(only.attributions[0].attribution) : 'all';
}

/** 這一步從哪一年開始；交運年只知範圍時取最早的一年，加「約」。 */
function startYearText({ earliest, is_unique }: S['IntRange']): string {
  return `${is_unique ? '' : '約 '}${earliest} 起`;
}

export function useLuckSelection(chart: () => S['BaziChart'], key: ChartKey) {
  const prefs = useViewPrefsStore();

  const entries = computed(() => chart().liunian ?? []);
  const selectedEntry = computed(() =>
    entries.value.find(({ year }) => year === prefs.selectedLiunianYear),
  );
  const luck = computed(() => prefs.selectedLuck[key] ?? 'all');

  function yearsUnder(choice: LuckChoice): number[] {
    return entries.value.filter((entry) => belongsTo(entry, choice)).map(({ year }) => year);
  }

  const selectableYears = computed(() => yearsUnder(luck.value));

  function isYearListed(): boolean {
    const year = prefs.selectedLiunianYear;
    return year !== null && selectableYears.value.includes(year);
  }

  /** 童限預選今年，今年不在內就選虛歲 1 的那一年；立春前出生的清單從虛歲 0 開始。 */
  function childhoodYear(): number | undefined {
    const thisYear = new Date().getFullYear();
    if (selectableYears.value.includes(thisYear)) return thisYear;
    return entries.value.find((entry) => entry.virtual_age === 1)?.year;
  }

  function choose(choice: LuckChoice): void {
    prefs.selectLuck(key, choice);
    if (isYearListed()) return;
    const year = (choice === 'childhood' ? childhoodYear() : undefined) ?? selectableYears.value[0];
    if (year !== undefined) prefs.selectLiunianYear(year);
  }

  /** 命盤剛顯示時：上一張（只差設定）選的大運仍列有這一年就沿用，否則依裝置的時刻選。 */
  function initialize(): void {
    // 候選命盤的年份要看兩張的範圍，由 CandidateCharts 預選。
    if (key === 'single') prefs.preselectLiunianYear(entries.value.map(({ year }) => year));
    if (prefs.selectedLuck[key] !== null && isYearListed()) return;
    const entry = selectedEntry.value;
    prefs.selectLuck(key, entry ? defaultLuck(entries.value, entry) : 'all');
  }

  // 另一張候選命盤換了年份，而這一張選的大運沒有那一年。
  watch(
    () => prefs.selectedLiunianYear,
    () => {
      if (!isYearListed()) prefs.selectLuck(key, 'all');
    },
  );

  function stepColumn(step: number): LuckColumn | null {
    const index = chart().dayun?.steps.findIndex((item) => item.step === step) ?? -1;
    const item = chart().dayun?.steps[index];
    if (!item) return null;
    return {
      column: 'dayun',
      message: null,
      year: startYearText(item.year_range.start),
      ganzhi: item.ganzhi,
      stemTenGod: item.stem_ten_god,
      hiddenStems: item.hidden_stems,
      stemPath: `/dayun/steps/${index}/stem_ten_god`,
      hiddenPath: `/dayun/steps/${index}/hidden_stems`,
    };
  }

  /** 選「全部」時，大運欄看選定的那一年屬於哪一步。 */
  function luckOfEntry(entry: LiunianEntry): LuckChoice | { readonly message: string } {
    if (luck.value !== 'all') return luck.value;
    if (entry.segments.some(({ status }) => status === 'undetermined')) {
      return { message: SEGMENT_STATUS_LABELS.undetermined };
    }
    const [only, ...others] = entry.segments;
    if (!only || others.length > 0) return { message: '此年換運' };
    return only.attributions[0] ? luckOf(only.attributions[0].attribution) : 'all';
  }

  function dayunColumn(entry: LiunianEntry): LuckColumn {
    const chosen = luckOfEntry(entry);
    if (typeof chosen === 'object') return { column: 'dayun', ...chosen };
    if (chosen === 'childhood')
      return { column: 'dayun', message: ATTRIBUTION_KIND_LABELS.childhood };
    const column = chosen === 'all' ? null : stepColumn(chosen);
    return column ?? { column: 'dayun', message: ATTRIBUTION_KIND_LABELS.out_of_range };
  }

  function liunianColumn(entry: LiunianEntry): LuckColumn {
    const path = `/liunian/${entries.value.indexOf(entry)}`;
    return {
      column: 'liunian',
      message: null,
      year: String(entry.year),
      ganzhi: entry.ganzhi,
      stemTenGod: entry.stem_ten_god,
      hiddenStems: entry.hidden_stem_ten_gods,
      stemPath: `${path}/stem_ten_god`,
      hiddenPath: `${path}/hidden_stem_ten_gods`,
    };
  }

  /** 大運或流年整段無法判定時沒有這兩欄。 */
  const columns = computed<readonly LuckColumn[]>(() => {
    if (!chart().dayun || entries.value.length === 0) return [];
    const entry = selectedEntry.value;
    if (entry) return [dayunColumn(entry), liunianColumn(entry)];
    const message = '這張命盤沒有這一年';
    return [
      { column: 'dayun', message },
      { column: 'liunian', message },
    ];
  });

  if (entries.value.length > 0) initialize();

  return { luck, selectableYears, columns, choose };
}
