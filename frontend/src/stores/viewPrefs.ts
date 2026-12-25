/**
 * 顯示偏好（tasks T126、T216a、T276；FR-062、FR-074；data-model §2.29；research R-25）：選擇的大運、
 * 選定流年、是否顯示大運與流年兩欄，以及展開了哪些區塊。只影響顯示，不送往後端、不觸發請求、不保存（只存在頁面記憶體）。
 */
import { defineStore } from 'pinia';
import { ref } from 'vue';
import type { components } from '../api/schema.gen';

/** `all`：不限大運；`childhood`：起運前；數字是第幾步大運。 */
export type LuckChoice = 'all' | 'childhood' | components['schemas']['DayunStep']['step'];

/** 單張命盤，或候選命盤的其中一張。 */
export type ChartKey = 'single' | components['schemas']['ChartCandidate']['condition'];

/** 可展開的區塊，依閱讀次序（contracts/ui-content.md §1 第 5～13 列）。 */
export type FoldName =
  | 'luck'
  | 'elements'
  | 'commander'
  | 'ten-gods'
  | 'relations'
  | 'geju'
  | 'auxiliary'
  | 'basics'
  | 'advanced';

/** 「全部展開」管的項目：各區塊與四柱表的細項。 */
export type OpenPart = FoldName | 'pillar-details';

const OPEN_PARTS: readonly OpenPart[] = [
  'pillar-details',
  'luck',
  'elements',
  'commander',
  'ten-gods',
  'relations',
  'geju',
  'auxiliary',
  'basics',
  'advanced',
];

type OpenParts = Readonly<Record<ChartKey, readonly OpenPart[]>>;

const NONE_OPEN: OpenParts = { single: [], before_transition: [], after_transition: [] };

type SelectedLuck = Readonly<Record<ChartKey, LuckChoice | null>>;

const NO_LUCK: SelectedLuck = { single: null, before_transition: null, after_transition: null };

export const useViewPrefsStore = defineStore('viewPrefs', () => {
  /** 每張命盤一份：兩張候選命盤的起運時間可能不同，同一年落在不同步。 */
  const selectedLuck = ref<SelectedLuck>(NO_LUCK);
  /** 候選命盤共用。 */
  const selectedLiunianYear = ref<number | null>(null);
  const showLuckColumns = ref(true);
  /** 每張命盤一份；只改設定而重排時維持，重新送出表單才清空。 */
  const openParts = ref<OpenParts>(NONE_OPEN);

  function selectLuck(chart: ChartKey, luck: LuckChoice): void {
    selectedLuck.value = { ...selectedLuck.value, [chart]: luck };
  }

  function selectLiunianYear(year: number | null): void {
    selectedLiunianYear.value = year;
  }

  /**
   * 命盤剛顯示時預選一年：已選年份在 `years` 內就沿用，否則選裝置的當年，當年也不在內時選
   * 第一年。候選命盤共用一個年份，`years` 要含兩張的年份。
   */
  function preselectLiunianYear(years: readonly number[]): void {
    const selected = selectedLiunianYear.value;
    if (selected !== null && years.includes(selected)) return;
    const thisYear = new Date().getFullYear();
    selectedLiunianYear.value = years.includes(thisYear) ? thisYear : (years[0] ?? null);
  }

  function isOpen(chart: ChartKey, part: OpenPart): boolean {
    return openParts.value[chart].includes(part);
  }

  function setOpen(chart: ChartKey, part: OpenPart, open: boolean): void {
    const others = openParts.value[chart].filter((item) => item !== part);
    openParts.value = { ...openParts.value, [chart]: open ? [...others, part] : others };
  }

  function isAllOpen(chart: ChartKey): boolean {
    return OPEN_PARTS.every((part) => isOpen(chart, part));
  }

  function setAllOpen(chart: ChartKey, open: boolean): void {
    openParts.value = { ...openParts.value, [chart]: open ? OPEN_PARTS : [] };
  }

  function reset(): void {
    selectedLuck.value = NO_LUCK;
    selectedLiunianYear.value = null;
    showLuckColumns.value = true;
    openParts.value = NONE_OPEN;
  }

  return {
    selectedLuck,
    selectedLiunianYear,
    showLuckColumns,
    selectLuck,
    selectLiunianYear,
    preselectLiunianYear,
    isOpen,
    setOpen,
    isAllOpen,
    setAllOpen,
    reset,
  };
});
