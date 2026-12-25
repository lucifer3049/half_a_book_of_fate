/**
 * 流派設定的預設值、所屬的層與改動項數（tasks T241；FR-040、FR-077；data-model §1.18）。預設值只用來
 * 標示選項與計算改動，元件測試與後端實際採用的值核對。
 */
import { CALENDAR_SETTING_NAMES } from '../../labels';
import type { FormSettings, FormSettingsChange } from '../../stores/chart';

type SchoolSettings = FormSettings['calendar_settings'] & FormSettings['bazi_settings'];

export type SettingKey = keyof SchoolSettings;

const DEFAULTS: { readonly [K in SettingKey]: NonNullable<SchoolSettings[K]> } = {
  year_boundary: 'lichun',
  late_zi_day: 'advance',
  late_zi_hour_stem_basis: 'follow_day_pillar',
  earth_growth: 'fire_earth',
  yangren_method: 'lu_next',
  hidden_stem_order: 'software',
  shensha_self_seat: 'exclude_with_flag',
  sanhe_shensha_basis: 'year_and_day',
  wu_wei_combination: 'earth',
  qiyun_conversion: 'minute',
  qiyun_display: 'exact_with_virtual_age',
  shensha_set: 'extended',
  xuetang_method: 'ziping',
  tongzi_sha: 'off',
  xueren_method: 'month_branch_common',
  tiande_zhongyue: 'swap_branch',
};

function isCalendarSetting(key: SettingKey): boolean {
  return key in CALENDAR_SETTING_NAMES;
}

/** 目前採用的值；還沒改過時是預設值。 */
export function settingValue(settings: FormSettings, key: SettingKey): string {
  const values: SchoolSettings = { ...settings.calendar_settings, ...settings.bazi_settings };
  return values[key] ?? DEFAULTS[key];
}

export function isDefaultValue(key: SettingKey, value: string): boolean {
  return DEFAULTS[key] === value;
}

export function isSettingChanged(settings: FormSettings, key: SettingKey): boolean {
  return !isDefaultValue(key, settingValue(settings, key));
}

/** 與預設不同的設定數，含真太陽時。 */
export function countChangedSettings(settings: FormSettings): number {
  const keys = Object.keys(DEFAULTS) as SettingKey[];
  const changed = keys.filter((key) => isSettingChanged(settings, key)).length;
  return changed + (settings.true_solar_time ? 1 : 0);
}

/** 只改一項設定的變更；`value` 來自選項清單。 */
export function settingChange(key: SettingKey, value: string): FormSettingsChange {
  const layer = isCalendarSetting(key) ? 'calendar_settings' : 'bazi_settings';
  return { [layer]: { [key]: value } };
}

/** 例如 `bazi-earth-growth`、`calendar-late-zi-hour-stem-basis`。 */
export function settingControlId(key: SettingKey): string {
  return `${isCalendarSetting(key) ? 'calendar' : 'bazi'}-${key.replaceAll('_', '-')}`;
}
