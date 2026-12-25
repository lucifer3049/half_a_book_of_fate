/**
 * 一張命盤的編號與名稱（tasks T149；FR-067）：兩張候選命盤在同一頁，`id`、單選群組的 `name`
 * 與可及名稱要分得出是哪一張。各區塊元件以 `useChartScope` 取用；單張命盤不加前綴。
 */
import { inject, provide, type InjectionKey } from 'vue';
import type { components } from '../../api/schema.gen';
import { TRANSITION_CONDITION_LABELS } from '../../labels';
import type { ChartKey } from '../../stores/viewPrefs';

export type TransitionCondition = components['schemas']['ChartCandidate']['condition'];

export interface ChartScope {
  /** 顯示偏好中屬於這張命盤的那一份。 */
  readonly key: ChartKey;
  /** 全頁不重複的 `id` 或 `name`。 */
  id(name: string): string;
  /** 區塊的 `aria-labelledby`；`titleId` 是區塊標題未加前綴的 id。 */
  labelledBy(titleId: string): string;
  /** 沒有可見標題的元素（表格容器、註記）的 `aria-label`。 */
  label(text: string): string;
}

const SINGLE_CHART: ChartScope = {
  key: 'single',
  id: (name) => name,
  labelledBy: (titleId) => titleId,
  label: (text) => text,
};

const ID_PREFIXES: Readonly<Record<TransitionCondition, string>> = {
  before_transition: 'before-',
  after_transition: 'after-',
};

const CHART_SCOPE: InjectionKey<ChartScope> = Symbol('chart scope');

/** 候選命盤的範圍：名稱先說「交接前」或「交接後」，再說區塊。 */
export function candidateScope(condition: TransitionCondition): ChartScope {
  const id = (name: string): string => ID_PREFIXES[condition] + name;
  return {
    key: condition,
    id,
    labelledBy: (titleId) => `${id('candidate-title')} ${id(titleId)}`,
    label: (text) => `${TRANSITION_CONDITION_LABELS[condition]} ${text}`,
  };
}

export function provideChartScope(scope: ChartScope): void {
  provide(CHART_SCOPE, scope);
}

export function useChartScope(): ChartScope {
  return inject(CHART_SCOPE, SINGLE_CHART);
}
