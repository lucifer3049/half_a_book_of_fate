/**
 * 顯示偏好（tasks T126、T216a；FR-062、FR-074；data-model §2.29；research R-25）：選擇的大運、
 * 選定流年與是否顯示大運、流年兩欄。只影響顯示，不送往後端、不觸發請求、不保存（只存在頁面記憶體）。
 */
import { defineStore } from 'pinia';
import { ref } from 'vue';
import type { components } from '../api/schema.gen';

/** `all`：不限大運；`childhood`：起運前；數字是第幾步大運。 */
export type LuckChoice = 'all' | 'childhood' | components['schemas']['DayunStep']['step'];

/** 單張命盤，或候選命盤的其中一張。 */
export type ChartKey = 'single' | components['schemas']['ChartCandidate']['condition'];

type SelectedLuck = Readonly<Record<ChartKey, LuckChoice | null>>;

const NO_LUCK: SelectedLuck = { single: null, before_transition: null, after_transition: null };

export const useViewPrefsStore = defineStore('viewPrefs', () => {
  /** 每張命盤一份：兩張候選命盤的起運時間可能不同，同一年落在不同步。 */
  const selectedLuck = ref<SelectedLuck>(NO_LUCK);
  /** 候選命盤共用。 */
  const selectedLiunianYear = ref<number | null>(null);
  const showLuckColumns = ref(true);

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

  function reset(): void {
    selectedLuck.value = NO_LUCK;
    selectedLiunianYear.value = null;
    showLuckColumns.value = true;
  }

  return {
    selectedLuck,
    selectedLiunianYear,
    showLuckColumns,
    selectLuck,
    selectLiunianYear,
    preselectLiunianYear,
    reset,
  };
});
