/**
 * 收合標題列的未定提示（tasks T276；FR-074；contracts/ui-content.md §1）：依後端
 * `undetermined_fields` 與各項實際顯示的區塊，寫「有兩種可能」或「部分無法判定」；沒有就不寫。
 */
import type { components } from '../../api/schema.gen';
import type { FoldName } from '../../stores/viewPrefs';
import { currentLuck } from './luckSelection';

type BaziChart = components['schemas']['BaziChart'];

const TWO_OUTCOMES = '有兩種可能';
const PARTLY_UNDETERMINED = '部分無法判定';

/** 各區塊顯示的欄位。從格、化氣的判定顯示在進階資料，不算格局名稱與候選。 */
const SHOWN_FIELDS: Readonly<Record<Exclude<FoldName, 'luck'>, RegExp>> = {
  support: /^\/(day_master|day_master_roots|seasonal_states)(\/|$)/,
  elements: /^\/(five_element_distribution|seasonal_states)(\/|$)/,
  commander: /^\/month_commander(\/|$)/,
  'ten-gods': /^\/ten_god_counts(\/|$)/,
  relations: /^\/(relations|fuyin_marks)(\/|$)/,
  geju: /^\/geju(?!\/(cong|huaqi)_)/,
  auxiliary: /^\/auxiliary_pillars(\/|$)/,
  basics: /^\/(dayun|void|void\/(day|year)_xun)$/,
  advanced: /^\/(day_master|day_master_roots|ten_god_counts|geju|shensha)(\/|$)/,
};

/** 這一項的兩種結果都列在畫面上。 */
function listsBothOutcomes(chart: BaziChart, path: string): boolean {
  if (path === '/month_commander') return chart.month_commander?.current.length === 2;
  return (
    path === '/auxiliary_pillars/palaces' && chart.auxiliary_pillars.palace_candidates !== null
  );
}

/** 大運與流年只看兩種情形；交運時刻只知範圍、其他年份歸屬未定都不寫。 */
function luckNote(chart: BaziChart): string | null {
  if (!chart.dayun) return PARTLY_UNDETERMINED;
  return currentLuck(chart.liunian ?? [])?.luck === 'undetermined' ? TWO_OUTCOMES : null;
}

/** 標題列的未定提示，零或一則。 */
export function undeterminedNotes(chart: BaziChart, section: FoldName): string[] {
  if (section === 'luck') return [luckNote(chart) ?? []].flat();
  const paths = chart.undetermined_fields
    .map(({ path }) => path)
    .filter((path) => SHOWN_FIELDS[section].test(path));
  if (paths.length === 0) return [];
  return [
    paths.every((path) => listsBothOutcomes(chart, path)) ? TWO_OUTCOMES : PARTLY_UNDETERMINED,
  ];
}
