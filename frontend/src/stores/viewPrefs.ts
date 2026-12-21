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

  function reset(): void {
    dayunStepsShown.value = DEFAULT_DAYUN_STEPS_SHOWN;
    selectedLiunianYear.value = null;
  }

  return { dayunStepsShown, selectedLiunianYear, setDayunStepsShown, selectLiunianYear, reset };
});
