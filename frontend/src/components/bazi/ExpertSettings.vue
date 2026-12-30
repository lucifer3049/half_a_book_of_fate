<script setup lang="ts">
/**
 * 流派細項（tasks T127、T163、T241；FR-040、FR-056、FR-077；US4 #11、US7；
 * contracts/ui-easy-input.md §6.3）：四題以外的 13 項可切換設定。名稱與選項寫白話，括號內是代碼
 * 對照表的名稱，與版本摘要相同。小運、伏吟範圍、命宮身宮換月與胎元算法是固定設定，不提供。
 * 請求進行中也能改，只採用最後一次。
 */
import { computed } from 'vue';
import {
  BAZI_SETTING_VALUE_LABELS,
  CALENDAR_SETTING_NAMES,
  CALENDAR_SETTING_VALUE_LABELS,
} from '../../labels';
import { useChartStore } from '../../stores/chart';
import {
  isDefaultValue,
  isSettingChanged,
  settingChange,
  settingControlId,
  settingValue,
  type SettingKey,
} from './schoolSettings';

/** 四題（ComparisonOptions）以外的設定。 */
type ExpertKey = Exclude<SettingKey, 'late_zi_day' | 'year_boundary' | 'shensha_set'>;

interface ExpertSetting {
  readonly name: string;
  /** 原術語與補充。 */
  readonly hint: string;
  /** 設定值 → 白話選項，依顯示次序。 */
  readonly options: Readonly<Record<string, string>>;
}

const SETTINGS: Readonly<Record<ExpertKey, ExpertSetting>> = {
  late_zi_hour_stem_basis: {
    name: '晚上 11 點後出生，時柱的天干怎麼推',
    hint: '晚子時時干；會改變時柱。夏令時間期間出生的人要先減一小時再看，例如半夜 0:30 算晚上 11:30。',
    options: {
      follow_day_pillar: '跟著日柱',
      next_day: '用隔天的日干',
      original_day: '用當天的日干',
    },
  },
  hidden_stem_order: {
    name: '「巳」裡面天干的先後',
    hint: '藏干順序；會影響十神和五行的比重',
    options: { software: '丙、庚、戊', book: '丙、戊、庚' },
  },
  earth_growth: {
    name: '「土」的十二階段跟著誰',
    hint: '土的長生；「長生」與「自坐」兩列都會變',
    options: { fire_earth: '跟著火', water_earth: '跟著水' },
  },
  wu_wei_combination: {
    name: '午和未相合時，可能變成什麼',
    hint: '午未合化',
    options: { earth: '土', fire: '火' },
  },
  qiyun_conversion: {
    name: '幾歲開始走大運，算到多細',
    hint: '起運折算法；會改變每步大運的起訖日期',
    options: { minute: '算到分鐘', shichen: '算到時辰' },
  },
  qiyun_display: {
    name: '要不要另外標出整數歲',
    hint: '起運顯示；不影響日期',
    options: { exact_with_virtual_age: '不用', with_whole_year_shorthand: '要' },
  },
  yangren_method: {
    name: '「羊刃」怎麼找',
    hint: '羊刃取法；「飛刃」跟著改',
    options: { lu_next: '祿的下一位', diwang: '帝旺的位置', yang_stem_only: '只看陽天干' },
  },
  sanhe_shensha_basis: {
    name: '桃花、驛馬等從哪一柱找',
    hint: '三合系神煞基準；含六厄、災煞',
    options: { year_and_day: '年和日都看', year_only: '只看年', day_only: '只看日' },
  },
  shensha_self_seat: {
    name: '拿來對照的那一柱，自己算不算',
    hint: '神煞落在本柱；不算時會另外標示',
    options: { exclude_with_flag: '不算', include: '算' },
  },
  tiande_zhongyue: {
    name: '月支是子、卯、午、酉時，要不要列「天德」',
    hint: '天德四仲月取法',
    options: { swap_branch: '要', not_taken: '不要' },
  },
  xuetang_method: {
    name: '「學堂」「詞館」照哪一種',
    hint: '學堂查法',
    options: { ziping: '子平本', whole_pillar: '整柱本', nayin: '納音本' },
  },
  xueren_method: {
    name: '「血刃」從哪一柱找',
    hint: '血刃查法',
    options: { year_branch_xingxue: '年柱', month_branch_common: '月柱' },
  },
  tongzi_sha: {
    name: '要不要列「童子煞」',
    hint: '民間說法，古籍沒有出處',
    options: { off: '不要', on: '要' },
  },
};

const GROUPS: readonly { readonly title: string; readonly keys: readonly ExpertKey[] }[] = [
  {
    title: '四柱與五行',
    keys: ['late_zi_hour_stem_basis', 'hidden_stem_order', 'earth_growth', 'wu_wei_combination'],
  },
  { title: '大運', keys: ['qiyun_conversion', 'qiyun_display'] },
  {
    title: '神煞',
    keys: [
      'yangren_method',
      'sanhe_shensha_basis',
      'shensha_self_seat',
      'tiande_zhongyue',
      'xuetang_method',
      'xueren_method',
      'tongzi_sha',
    ],
  },
];

/** 只在神煞選「多列一些」（預設）時有作用。 */
const EXTENDED_SET_ONLY: readonly ExpertKey[] = ['xuetang_method', 'xueren_method', 'tongzi_sha'];

const VALUE_NAMES: Readonly<Record<string, Readonly<Record<string, string>>>> = {
  ...CALENDAR_SETTING_VALUE_LABELS,
  ...BAZI_SETTING_VALUE_LABELS,
};

/** 對照表的名稱太長，手機上的選單放不下時改用的短名；完整名稱在版本摘要。 */
const SHORT_NAMES: Readonly<Record<string, string>> = {
  follow_day_pillar: '隨日柱日干',
  software: '軟體版',
  book: '書本版',
  exact_with_virtual_age: '實歲＋虛歲區間',
  year_and_day: '年日兩支',
  exclude_with_flag: '排除基準柱',
  year_branch_xingxue: '年支版',
};

const props = defineProps<{
  /** 確定不是晚上 11 點前後出生。 */
  isLateZiIrrelevant: boolean;
  /** 焦點所在的設定；不必再顯示的項目，等焦點離開才收起。 */
  focusedSetting: string | null;
  /** 後端拒絕其中某一項設定時的說明。 */
  error?: string | undefined;
}>();

const isOpen = defineModel<boolean>('open', { required: true });

const chart = useChartStore();

function isRelevant(key: ExpertKey): boolean {
  if (key === 'late_zi_hour_stem_basis') return !props.isLateZiIrrelevant;
  if (!EXTENDED_SET_ONLY.includes(key)) return true;
  return settingValue(chart.formSettings, 'shensha_set') === 'extended';
}

function isShown(key: ExpertKey): boolean {
  return (
    isRelevant(key) || isSettingChanged(chart.formSettings, key) || props.focusedSetting === key
  );
}

function optionText(key: ExpertKey, value: string, plain: string): string {
  const name = SHORT_NAMES[value] ?? VALUE_NAMES[key]?.[value] ?? plain;
  const text = name === plain ? plain : `${plain}（${name}）`;
  return isDefaultValue(key, value) ? `${text}（預設）` : text;
}

const groups = computed(() =>
  GROUPS.map(({ title, keys }) => ({
    title,
    settings: keys.filter(isShown).map((key) => {
      const { name, hint, options } = SETTINGS[key];
      return {
        key,
        id: settingControlId(key),
        name,
        hint,
        value: settingValue(chart.formSettings, key),
        options: Object.entries(options).map(([value, plain]) => ({
          value,
          text: optionText(key, value, plain),
        })),
      };
    }),
  })),
);

/** 唯一會改變四柱的一項；沒有顯示時不必提。 */
const pillarException = computed(() =>
  isShown('late_zi_hour_stem_basis') ? '只有「時柱的天干怎麼推」例外。' : '',
);

function onSelect(key: ExpertKey, event: Event): void {
  const { value } = event.target as HTMLSelectElement;
  void chart.applySettings(settingChange(key, value));
}

function onToggle(event: Event): void {
  isOpen.value = (event.target as HTMLDetailsElement).open;
}
</script>

<template>
  <details class="expert" data-testid="expert-settings" :open="isOpen" @toggle="onToggle">
    <summary>流派細項 <small>研究八字的人才需要</small></summary>
    <div class="expert__body">
      <p class="note">
        這些不會改變年、月、日、時四柱，但可能改變大運日期、五行比重或神煞。{{ pillarException }}
      </p>
      <p v-if="props.error" class="field-error" role="alert">{{ props.error }}</p>

      <fieldset v-for="group in groups" :key="group.title" class="group">
        <legend>{{ group.title }}</legend>
        <div
          v-for="setting in group.settings"
          :key="setting.key"
          class="field"
          :data-setting="setting.key"
        >
          <label :for="setting.id">{{ setting.name }}</label>
          <small :id="`${setting.id}-hint`">{{ setting.hint }}</small>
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
        </div>
      </fieldset>

      <p class="note">
        {{ CALENDAR_SETTING_NAMES.lunar_table_basis }}固定採用{{
          CALENDAR_SETTING_VALUE_LABELS.lunar_table_basis.utc_plus_8
        }}。
      </p>
    </div>
  </details>
</template>

<style scoped>
.expert {
  padding-top: 12px;
  border-top: 1px solid var(--line);
}

.expert summary {
  min-height: 32px;
  cursor: pointer;
  font-size: 15px;
  font-weight: 600;
  color: var(--ink);
}

.expert summary small {
  font-size: 13px;
  font-weight: 400;
  color: var(--muted);
}

.expert__body {
  display: flex;
  flex-direction: column;
  gap: 18px;
  padding-top: 10px;
}

.note {
  margin: 0;
  font-size: 13px;
  line-height: 1.65;
  color: var(--muted);
  text-wrap: pretty;
}

/* fieldset 預設不窄於內容；選單的長選項會把表單撐寬。 */
.group {
  display: flex;
  flex-direction: column;
  gap: 14px;
  min-width: 0;
  margin: 0;
  padding: 0;
  border: 0;
}

.group legend {
  margin-bottom: 8px;
  padding: 0;
  font: 600 15px var(--serif);
  letter-spacing: 0.08em;
  color: var(--accent);
}
</style>
