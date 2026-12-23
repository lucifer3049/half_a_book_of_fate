<script setup lang="ts">
/**
 * 進階流派設定（tasks T127、T163；FR-040、FR-056；US4 #11、US7）：八字層 13 項可切換設定與
 * 曆法層的年界、晚子時設定。真太陽時是表單上的開關；小運與伏吟範圍是固定設定，不提供。
 * 選項與名稱取自代碼對照表，與版本摘要的用語相同。請求進行中也能改，只採用最後一次。
 */
import { computed } from 'vue';
import type { components } from '../../api/schema.gen';
import {
  BAZI_SETTING_NAMES,
  BAZI_SETTING_VALUE_LABELS,
  CALENDAR_SETTING_NAMES,
  CALENDAR_SETTING_VALUE_LABELS,
} from '../../labels';

type BaziSettings = Omit<components['schemas']['BaziRuleSettings'], 'xiaoyun' | 'fuyin_scope'>;
type CalendarSettings = Pick<
  components['schemas']['CalendarRuleSettings'],
  'year_boundary' | 'late_zi_day' | 'late_zi_hour_stem_basis'
>;
type Settings = BaziSettings & CalendarSettings;
type SettingKey = keyof Settings;

/** null 表示還沒改過，由後端採預設值。 */
export type AdvancedSettingsValue = { readonly [K in SettingKey]: Settings[K] | null };

const NAMES = { ...CALENDAR_SETTING_NAMES, ...BAZI_SETTING_NAMES };
const VALUE_LABELS = { ...CALENDAR_SETTING_VALUE_LABELS, ...BAZI_SETTING_VALUE_LABELS };

/** 後端的預設值（FR-040；001 FR-027），只用來標示選單；元件測試與後端實際採用的值核對。 */
const DEFAULTS: Settings = {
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
  shensha_set: 'core',
  xuetang_method: 'ziping',
  tongzi_sha: 'off',
  xueren_method: 'month_branch_common',
  tiande_zhongyue: 'swap_branch',
};

const HINTS: Readonly<Record<SettingKey, string>> = {
  year_boundary: '年柱從哪一刻起換年；大運順逆看年干，可能跟著改變。',
  late_zi_day: '23:00 至 24:00 出生時，日柱算當日還是次日。',
  late_zi_hour_stem_basis: '晚子時的時干，依哪一天的日干推得。',
  earth_growth: '戊、己的十二長生，跟著火還是跟著水。',
  hidden_stem_order: '巳的中氣與餘氣誰先誰後；十神計數與五行分佈會跟著改變。',
  wu_wei_combination: '只影響午未六合的化五行候選。',
  qiyun_conversion: '出生到節氣交接的時間，依分鐘還是依滿時辰折算。',
  qiyun_display: '整歲簡法只是另外附上的標籤，不影響交運日期。',
  shensha_set:
    '擴充集另含學堂、詞館、陰陽差錯、十惡大敗、流霞、血刃、喪門、弔客、披麻等傳統象徵項目。',
  tongzi_sha: '僅於神煞集合為「擴充集」時生效；屬民間說法，無古籍明文出處。',
  xuetang_method: '學堂與詞館的查法；僅於神煞集合為「擴充集」時生效。',
  xueren_method: '僅於神煞集合為「擴充集」時生效。',
  yangren_method: '羊刃落在哪一支；「僅陽干」時，陰干日主不列羊刃。',
  sanhe_shensha_basis: '驛馬、桃花、華蓋、將星、劫煞、亡神以哪一支為基準。',
  shensha_self_seat: '查神煞時，作為基準的那一柱本身算不算命中。',
  tiande_zhongyue: '月支為子、卯、午、酉時，天德貴人的取法。',
};

const GROUPS: readonly { readonly title: string; readonly keys: readonly SettingKey[] }[] = [
  { title: '年界與晚子時', keys: ['year_boundary', 'late_zi_day', 'late_zi_hour_stem_basis'] },
  { title: '四柱與干支關係', keys: ['hidden_stem_order', 'earth_growth', 'wu_wei_combination'] },
  { title: '大運', keys: ['qiyun_conversion', 'qiyun_display'] },
  {
    title: '神煞',
    keys: [
      'shensha_set',
      'tongzi_sha',
      'xuetang_method',
      'xueren_method',
      'yangren_method',
      'sanhe_shensha_basis',
      'shensha_self_seat',
      'tiande_zhongyue',
    ],
  },
];

const props = withDefaults(
  defineProps<{
    modelValue: AdvancedSettingsValue;
    open?: boolean;
  }>(),
  {
    open: false,
  },
);

const emit = defineEmits<{
  'update:modelValue': [value: AdvancedSettingsValue];
}>();

/** 例如 `bazi-shensha-set`、`calendar-year-boundary`。 */
function controlId(key: SettingKey): string {
  const layer = key in CALENDAR_SETTING_NAMES ? 'calendar' : 'bazi';
  return `${layer}-${key.replaceAll('_', '-')}`;
}

const groups = computed(() =>
  GROUPS.map(({ title, keys }) => ({
    title,
    settings: keys.map((key) => ({
      key,
      id: controlId(key),
      name: NAMES[key],
      hint: HINTS[key],
      value: props.modelValue[key] ?? DEFAULTS[key],
      options: Object.entries(VALUE_LABELS[key]).map(([value, label]) => ({
        value,
        text: value === DEFAULTS[key] ? `${label}（預設）` : label,
      })),
    })),
  })),
);

function update(key: SettingKey, value: string): void {
  emit('update:modelValue', { ...props.modelValue, [key]: value });
}

function onSelect(key: SettingKey, event: Event): void {
  update(key, (event.target as HTMLSelectElement).value);
}

function onTongziChange(event: Event): void {
  update('tongzi_sha', (event.target as HTMLInputElement).checked ? 'on' : 'off');
}
</script>

<template>
  <details class="adv-settings" :open="props.open">
    <summary class="adv-summary">進階流派設定</summary>
    <div class="adv-body">
      <p class="adv-note">排出命盤後，改動任一項都會以新設定重新排出整張命盤。</p>

      <fieldset v-for="group in groups" :key="group.title" class="adv-group">
        <legend>{{ group.title }}</legend>
        <div v-for="setting in group.settings" :key="setting.key" class="field">
          <label v-if="setting.key === 'tongzi_sha'" class="check" :for="setting.id">
            <input
              :id="setting.id"
              type="checkbox"
              :checked="setting.value === 'on'"
              :aria-describedby="`${setting.id}-hint`"
              @change="onTongziChange"
            />
            <span>開啟童子煞</span>
          </label>
          <template v-else>
            <label :for="setting.id">{{ setting.name }}</label>
            <select
              :id="setting.id"
              :value="setting.value"
              :aria-describedby="`${setting.id}-hint`"
              @change="onSelect(setting.key, $event)"
            >
              <option v-for="option in setting.options" :key="option.value" :value="option.value">
                {{ option.text }}
              </option>
            </select>
          </template>
          <small :id="`${setting.id}-hint`">{{ setting.hint }}</small>
        </div>
      </fieldset>

      <p class="adv-note">
        {{ CALENDAR_SETTING_NAMES.lunar_table_basis }}固定採用{{
          CALENDAR_SETTING_VALUE_LABELS.lunar_table_basis.utc_plus_8
        }}；真太陽時請用上方的開關。
      </p>
    </div>
  </details>
</template>

<style scoped>
.adv-settings {
  border: 1px solid var(--line, #d9d1bf);
  border-radius: var(--radius-md, 8px);
  padding: 10px 14px;
  background: var(--surface, #ffffff);
}

.adv-summary {
  cursor: pointer;
  font: 600 15px var(--serif, 'Noto Serif TC', serif);
  color: var(--heading, #2c4646);
  letter-spacing: 0.08em;
  list-style-position: inside;
  min-height: 32px;
  display: flex;
  align-items: center;
}

.adv-summary:focus-visible {
  outline: var(--focus-ring, 2px solid #37595a);
  outline-offset: 2px;
  border-radius: 4px;
}

.adv-body {
  display: flex;
  flex-direction: column;
  gap: 18px;
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px dashed var(--line, #d9d1bf);
}

.adv-note {
  font-size: 12.5px;
  line-height: 1.6;
  color: var(--muted);
  text-wrap: pretty;
}

/* fieldset 預設不窄於內容；選單的長選項會把表單撐寬。 */
.adv-group {
  display: flex;
  flex-direction: column;
  gap: 14px;
  min-width: 0;
  margin: 0;
  padding: 0;
  border: 0;
}

.adv-group legend {
  margin-bottom: 8px;
  padding: 0;
  font: 600 15px var(--serif);
  letter-spacing: 0.08em;
  color: var(--accent);
}
</style>
