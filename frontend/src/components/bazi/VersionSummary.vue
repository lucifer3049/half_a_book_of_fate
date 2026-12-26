<script setup lang="ts">
/**
 * 版本摘要（tasks T133；FR-041、FR-061）：素材版本、八字與曆法規則版本、版本摘要代碼，
 * 以及後端回報的採用設定（八字層 17 項、曆法層 5 項）。只對照代碼，不推定任何預設值。
 */
import { computed } from 'vue';
import type { components } from '../../api/schema.gen';
import {
  BAZI_SETTING_NAMES,
  BAZI_SETTING_VALUE_LABELS,
  CALENDAR_SETTING_NAMES,
  CALENDAR_SETTING_VALUE_LABELS,
} from '../../labels';

type BaziRuleSettings = components['schemas']['BaziRuleSettings'];
type CalendarRuleSettings = components['schemas']['CalendarRuleSettings'];

export interface VersionSummaryProps {
  meta: components['schemas']['BaziMeta'];
  calendarSettings: CalendarRuleSettings;
}

const props = defineProps<VersionSummaryProps>();

/** 契約保證每個設定值都有標籤；萬一缺漏只顯示占位符，不回顯代碼。 */
const UNKNOWN_VALUE = '？';

interface SettingRow {
  readonly key: string;
  readonly name: string;
  readonly value: string;
}

function settingRows<S extends object>(
  settings: S,
  names: Readonly<Record<keyof S, string>>,
  values: { readonly [K in keyof S]: Readonly<Record<string, string>> },
): SettingRow[] {
  return (Object.keys(names) as (keyof S & string)[]).map((key) => ({
    key,
    name: names[key],
    value: values[key][String(settings[key])] ?? UNKNOWN_VALUE,
  }));
}

const baziRows = computed(() =>
  settingRows<BaziRuleSettings>(
    props.meta.settings_applied,
    BAZI_SETTING_NAMES,
    BAZI_SETTING_VALUE_LABELS,
  ),
);

const calendarRows = computed(() =>
  settingRows<CalendarRuleSettings>(
    props.calendarSettings,
    CALENDAR_SETTING_NAMES,
    CALENDAR_SETTING_VALUE_LABELS,
  ),
);
</script>

<template>
  <section class="panel version" aria-labelledby="version-title">
    <div class="panel-head">
      <h2 id="version-title">版本摘要</h2>
    </div>

    <dl class="facts">
      <div>
        <dt>素材版本</dt>
        <dd>{{ meta.material_version }}</dd>
      </div>
      <div>
        <dt>八字規則版本</dt>
        <dd>{{ meta.bazi_rule_version }}</dd>
      </div>
      <div>
        <dt>曆法規則版本</dt>
        <dd>{{ meta.calendar_rule.calendar_rule_version }}</dd>
      </div>
      <div>
        <dt>時區資料版本</dt>
        <dd>{{ meta.calendar_rule.tzdb_version }}</dd>
      </div>
    </dl>

    <h3 class="version__sub">八字層採用設定</h3>
    <dl class="facts">
      <div v-for="row in baziRows" :key="row.key">
        <dt>{{ row.name }}</dt>
        <dd>{{ row.value }}</dd>
      </div>
    </dl>

    <h3 class="version__sub">曆法層採用設定</h3>
    <dl class="facts">
      <div v-for="row in calendarRows" :key="row.key">
        <dt>{{ row.name }}</dt>
        <dd>{{ row.value }}</dd>
      </div>
    </dl>

    <h3 class="version__sub">版本摘要代碼</h3>
    <dl class="version__codes">
      <div>
        <dt>八字</dt>
        <dd>
          <code>{{ meta.bazi_version_summary_code }}</code>
        </dd>
      </div>
      <div>
        <dt>曆法</dt>
        <dd>
          <code>{{ meta.calendar_rule.version_summary_code }}</code>
        </dd>
      </div>
    </dl>
  </section>
</template>

<style scoped>
.version__sub {
  margin: 18px 0 8px;
  font-size: 16px;
  letter-spacing: 0.08em;
}

/* 設定名稱不拆開：欄寬差一點時，由那一欄自己加寬；只放大文字而比整列還寬時，才在裡面換行。 */
.version .facts dd {
  overflow-wrap: break-word;
}

.version__codes {
  margin: 0;
  display: grid;
  gap: 6px;
  font-size: 13px;
  color: var(--muted);
}

.version__codes div {
  display: grid;
  grid-template-columns: 3em minmax(0, 1fr);
  gap: 8px;
}

.version__codes dd {
  margin: 0;
  overflow-wrap: anywhere;
}
</style>
