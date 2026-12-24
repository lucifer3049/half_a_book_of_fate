/**
 * 換算成出生地太陽時間會改變哪些柱（tasks T219；FR-073；contracts/ui-simplified-page.md §4）。
 * 只讀後端旗標的受影響欄位，不比較兩種時刻。
 */
import type { components } from '../../api/schema.gen';

type S = components['schemas'];

/** 切換手錶時間與太陽時間的按鈕；整頁最多一個，命盤重建後頁面以此找回焦點。 */
export const TRUE_SOLAR_SWITCH_ID = 'true-solar-switch';

/** 契約 §4 列出的次序；月柱不受時刻換算影響。 */
const PILLARS: readonly S['PillarPosition'][] = ['year', 'day', 'hour'];

export function trueSolarFields(extensions: readonly S['BoundaryFlagExtension'][]): string[] {
  const flag = extensions.find(({ code }) => code === 'TRUE_SOLAR_TIME_SENSITIVE');
  return flag?.bazi_affected_fields ?? [];
}

export function changedPillars(fields: readonly string[]): S['PillarPosition'][] {
  return PILLARS.filter((position) => fields.includes(`/pillars/${position}`));
}
