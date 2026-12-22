/**
 * 顯示偏好（tasks T126；FR-062；data-model §2.29）：大運顯示步數與選定流年。
 * 只影響顯示，不送往後端、不觸發請求、不保存（只存在頁面記憶體）。
 */
import { defineStore } from 'pinia';
import { ref } from 'vue';

export type DayunStepsShown = 8 | 10;

export const DEFAULT_DAYUN_STEPS_SHOWN: DayunStepsShown = 8;

export const useViewPrefsStore = defineStore('viewPrefs', () => {
  const dayunStepsShown = ref<DayunStepsShown>(DEFAULT_DAYUN_STEPS_SHOWN);
  const selectedLiunianYear = ref<number | null>(null);

  function setDayunStepsShown(steps: DayunStepsShown): void {
    dayunStepsShown.value = steps;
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
    dayunStepsShown.value = DEFAULT_DAYUN_STEPS_SHOWN;
    selectedLiunianYear.value = null;
  }

  return {
    dayunStepsShown,
    selectedLiunianYear,
    setDayunStepsShown,
    selectLiunianYear,
    preselectLiunianYear,
    reset,
  };
});
