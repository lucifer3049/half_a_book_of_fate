/**
 * T160（原 AdvancedSettings）、T237（ExpertSettings）、T350（血刃的預設）、T369（災煞）：13 項可切換設定與曆法層設定（FR-040、FR-056、
 * FR-067、FR-077；SC-015；US5 #9、US7；contracts/ui-easy-input.md §6.3）。
 *
 * - 設定與選項的值、預設值的字面值抄自 spec FR-040 與 `contracts/openapi.json` 的 enum；白話名稱、
 *   補充與選項文字抄自契約 §6.3，括號內是版本摘要已用的繁中名稱（VersionSummary.spec.ts、
 *   labels.spec.ts 已驗）。
 * - 四題（真太陽時、晚子時換日、年界、神煞集合）的文字由 ComparisonOptions.spec.ts 驗證；這裡只驗
 *   16 項設定與真太陽時都找得到、預設值與後端一致、送到所屬的那一層。
 * - 不提供 4 項固定設定（小運、伏吟範圍；第十六輪加命身宮換月、胎元算法，T208）；農曆曆表只支援
 *   一種，只說明、不給選擇。
 */
import { mount, type VueWrapper } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import BirthForm from '../../src/components/bazi/BirthForm.vue';
import {
  chooseOption,
  chooseTime,
  fillBirth,
  isChecked,
  isOpen,
  option,
  submitForm as submitBirth,
} from './birth-form-support';
import { loadFixture, must, squash, type Scope } from './us5-support';

type BaziChartRequest = components['schemas']['BaziChartRequest'];

interface SettingCase {
  readonly key: string;
  readonly id: string;
  /** 白話名稱。 */
  readonly label: string;
  /** 原術語與補充。 */
  readonly hint: string;
  /** [設定值, 文字]；第一個是預設值，文字不含「（預設）」。 */
  readonly options: readonly (readonly [string, string])[];
}

/** 依契約 §6.3 的組別與次序。 */
const EXPERT_SETTINGS: readonly SettingCase[] = [
  {
    key: 'late_zi_hour_stem_basis',
    id: 'calendar-late-zi-hour-stem-basis',
    label: '晚上 11 點後出生，時柱的天干怎麼推',
    hint: '晚子時時干；會改變時柱',
    options: [
      ['follow_day_pillar', '跟著日柱（隨日柱日干）'],
      ['next_day', '用隔天的日干（時干依次日日干）'],
      ['original_day', '用當天的日干（時干依當日日干）'],
    ],
  },
  {
    key: 'hidden_stem_order',
    id: 'bazi-hidden-stem-order',
    label: '「巳」裡面天干的先後',
    hint: '藏干順序；會影響十神和五行的比重',
    options: [
      ['software', '丙、庚、戊（軟體版）'],
      ['book', '丙、戊、庚（書本版）'],
    ],
  },
  {
    key: 'earth_growth',
    id: 'bazi-earth-growth',
    label: '「土」的十二階段跟著誰',
    hint: '土的長生；「長生」與「自坐」兩列都會變',
    options: [
      ['fire_earth', '跟著火（火土同宮）'],
      ['water_earth', '跟著水（水土同宮）'],
    ],
  },
  {
    key: 'wu_wei_combination',
    id: 'bazi-wu-wei-combination',
    label: '午和未相合時，可能變成什麼',
    hint: '午未合化',
    options: [
      ['earth', '土（化土）'],
      ['fire', '火（化火）'],
    ],
  },
  {
    key: 'qiyun_conversion',
    id: 'bazi-qiyun-conversion',
    label: '幾歲開始走大運，算到多細',
    hint: '起運折算法；會改變每步大運的起訖日期',
    options: [
      ['minute', '算到分鐘（分鐘法）'],
      ['shichen', '算到時辰（時辰法）'],
    ],
  },
  {
    key: 'qiyun_display',
    id: 'bazi-qiyun-display',
    label: '要不要另外標出整數歲',
    hint: '起運顯示；不影響日期',
    options: [
      ['exact_with_virtual_age', '不用（實歲＋虛歲區間）'],
      ['with_whole_year_shorthand', '要（另附整歲簡法標籤）'],
    ],
  },
  {
    key: 'yangren_method',
    id: 'bazi-yangren-method',
    label: '「羊刃」怎麼找',
    hint: '羊刃取法；「飛刃」跟著改',
    options: [
      ['lu_next', '祿的下一位（祿前一位）'],
      ['diwang', '帝旺的位置（帝旺說）'],
      ['yang_stem_only', '只看陽天干（僅陽干）'],
    ],
  },
  {
    key: 'sanhe_shensha_basis',
    id: 'bazi-sanhe-shensha-basis',
    label: '桃花、驛馬等從哪一柱找',
    hint: '三合系神煞基準；含六厄、災煞',
    options: [
      ['year_and_day', '年和日都看（年日兩支）'],
      ['year_only', '只看年（只看年支）'],
      ['day_only', '只看日（只看日支）'],
    ],
  },
  {
    key: 'shensha_self_seat',
    id: 'bazi-shensha-self-seat',
    label: '拿來對照的那一柱，自己算不算',
    hint: '神煞落在本柱；不算時會另外標示',
    options: [
      ['exclude_with_flag', '不算（排除基準柱）'],
      ['include', '算（計入命中）'],
    ],
  },
  {
    key: 'tiande_zhongyue',
    id: 'bazi-tiande-zhongyue',
    label: '月支是子、卯、午、酉時，要不要列「天德」',
    hint: '天德四仲月取法',
    options: [
      ['swap_branch', '要（換支版）'],
      ['not_taken', '不要（不取天德）'],
    ],
  },
  {
    key: 'xuetang_method',
    id: 'bazi-xuetang-method',
    label: '「學堂」「詞館」照哪一種',
    hint: '學堂查法',
    options: [
      ['ziping', '子平本'],
      ['whole_pillar', '整柱本'],
      ['nayin', '納音本'],
    ],
  },
  {
    key: 'xueren_method',
    id: 'bazi-xueren-method',
    label: '「血刃」從哪一柱找',
    hint: '血刃查法',
    options: [
      ['year_branch_xingxue', '年柱（年支版）'],
      ['month_branch_common', '月柱（月支通行版）'],
    ],
  },
  {
    key: 'tongzi_sha',
    id: 'bazi-tongzi-sha',
    label: '要不要列「童子煞」',
    hint: '民間說法，古籍沒有出處',
    options: [
      ['off', '不要（關閉）'],
      ['on', '要（開啟）'],
    ],
  },
];

/** 四題中屬於流派設定的三題：[設定, 值（第一個是預設）]；真太陽時另計。 */
const QUESTIONS = [
  ['late_zi_day', ['advance', 'no_advance'], 'calendar'],
  ['year_boundary', ['lichun', 'lunar_new_year'], 'calendar'],
  ['shensha_set', ['extended', 'core'], 'bazi'],
] as const;

const EXTENDED_ONLY = ['bazi-xuetang-method', 'bazi-xueren-method', 'bazi-tongzi-sha'];
const FIXED_KEYS = [
  'xiaoyun',
  'fuyin_scope',
  'palace_month_change',
  'tai_yuan_method',
  'zodiac_year_boundary',
  'seasonal_earth_months',
  'month_commander_method',
];

function mountForm() {
  const wrapper = mount(BirthForm, { attachTo: document.body });
  mounted.push(wrapper);
  return { wrapper, panel: must(wrapper, '[data-testid="expert-settings"]') };
}

let mounted: VueWrapper[] = [];

beforeEach(() => {
  setActivePinia(createPinia());
});

afterEach(() => {
  for (const wrapper of mounted) wrapper.unmount();
  mounted = [];
});

function labelOf(wrapper: VueWrapper, id: string): string {
  return must(wrapper, `label[for="${id}"]`).text();
}

function idsIn(panel: Scope): (string | undefined)[] {
  return panel.findAll('input, select').map((control) => control.attributes('id'));
}

async function submitForm(wrapper: VueWrapper): Promise<BaziChartRequest> {
  await fillBirth(wrapper);
  await submitBirth(wrapper);
  const sent = wrapper.emitted('submit') ?? [];
  expect(sent).toHaveLength(1);
  return sent[0]![0] as BaziChartRequest;
}

/** 送出的設定中，不是 null 的項目。 */
function chosen(settings: object | null | undefined): Record<string, unknown> {
  return Object.fromEntries(Object.entries(settings ?? {}).filter(([, value]) => value !== null));
}

describe('ExpertSettings（T160、T237；FR-040、FR-056、FR-077）', () => {
  it('13 項流派細項加上四題，恰為 13 項八字層設定、3 項曆法層設定與真太陽時', async () => {
    const { wrapper, panel } = mountForm();
    await chooseTime(wrapper, '0030');
    expect(idsIn(panel)).toEqual(EXPERT_SETTINGS.map(({ id }) => id));
    const questions = QUESTIONS.map(([key, , layer]) => ({ key, layer }));
    for (const { key } of [...questions, { key: 'true_solar_time' }]) {
      expect(wrapper.findAll(`input[name="${key}"]`), key).toHaveLength(2);
    }
    const bazi = [
      ...EXPERT_SETTINGS.filter(({ id }) => id.startsWith('bazi-')),
      ...questions.filter(({ layer }) => layer === 'bazi'),
    ];
    expect(bazi).toHaveLength(13);
    expect(EXPERT_SETTINGS.length + questions.length).toBe(16);
  });

  it('設定清單與後端回報的採用設定一致：20 項扣掉 7 項固定設定', async () => {
    const { panel } = mountForm();
    const { meta } = loadFixture('bazi-18-1-default');
    const offered = idsIn(panel)
      .filter((id) => id?.startsWith('bazi-'))
      .map((id) => id!.replace('bazi-', '').replaceAll('-', '_'));
    expect([...offered, 'shensha_set', ...FIXED_KEYS].sort()).toEqual(
      Object.keys(meta.settings_applied).sort(),
    );
  });

  it.each(EXPERT_SETTINGS)(
    '$label：選項齊全，只有預設值標「（預設）」並先選好',
    async ({ id, label, hint, options }) => {
      const { wrapper } = mountForm();
      const select = must(wrapper, `select#${id}`);
      expect(labelOf(wrapper, id)).toBe(label);
      expect(must(wrapper, `#${select.attributes('aria-describedby')}`).text()).toContain(hint);
      expect(
        select.findAll('option').map((item) => [item.attributes('value'), item.text()]),
      ).toEqual(options.map(([value, text], i) => [value, i === 0 ? `${text}（預設）` : text]));
      expect((select.element as HTMLSelectElement).value).toBe(options[0]![0]);
    },
  );

  it('標為預設的值就是後端未收到設定時採用的值', async () => {
    const { meta, calendar } = loadFixture('bazi-18-1-default');
    const applied: Record<string, string> = {
      ...meta.settings_applied,
      ...calendar.settings_applied,
    };
    const { wrapper } = mountForm();
    await chooseTime(wrapper, '0030');
    for (const key of ['true_solar_time', ...QUESTIONS.map(([name]) => name)]) {
      expect(isChecked(wrapper, option(key, applied[key]!)), key).toBe(true);
    }
    for (const { key, id } of EXPERT_SETTINGS) {
      const select = must(wrapper, `select#${id}`).element as HTMLSelectElement;
      expect(select.value, key).toBe(applied[key]);
    }
  });

  it('不提供小運、伏吟範圍與第十八輪的固定設定', async () => {
    const { panel } = mountForm();
    expect(panel.findAll('select').length).toBeGreaterThan(1);
    const names = panel.findAll('label').map((label) => label.text());
    for (const name of ['小運', '伏吟範圍', '生肖換年', '辰未戌丑月', '司令'])
      expect(names).not.toContain(name);
    for (const value of [
      'not_shown',
      'shown',
      'after_hour_pillar',
      'natal_included',
      'whole_month',
      'xu_lewu_elapsed',
    ]) {
      expect(panel.find(`option[value="${value}"]`).exists()).toBe(false);
    }
  });

  it('收在預設收合的對照選項內，自己也預設收合（T208、T237；FR-056、FR-077）', () => {
    const { wrapper, panel } = mountForm();
    const details = panel.element.parentElement?.closest('details[data-testid="pro-settings"]');
    expect(details).not.toBeNull();
    expect((details as HTMLDetailsElement).open).toBe(false);
    expect(isOpen(wrapper, 'expert-settings')).toBe(false);
    expect(squash(must(panel, 'summary').text())).toBe('流派細項研究八字的人才需要');
  });

  it('真太陽時是第一題，不在流派細項；農曆曆表只說明唯一支援的一種', async () => {
    const { wrapper, panel } = mountForm();
    await chooseTime(wrapper, '1030');
    must(wrapper, option('true_solar_time', 'on'));
    expect(panel.find('input[name="true_solar_time"]').exists()).toBe(false);
    expect(squash(panel.text())).toContain('東八區農曆曆表');
  });

  it('每個控制項都有標籤與說明，且能以鍵盤操作（原生控制項、未停用）', async () => {
    const { wrapper, panel } = mountForm();
    const controls = panel.findAll('input, select');
    expect(controls).toHaveLength(13);
    for (const control of controls) {
      const id = control.attributes('id')!;
      expect(labelOf(wrapper, id), id).not.toBe('');
      const hint = must(wrapper, `#${control.attributes('aria-describedby') ?? 'missing'}`);
      expect(hint.text(), id).not.toBe('');
      expect(control.attributes('disabled'), id).toBeUndefined();
      expect(control.attributes('tabindex'), id).toBeUndefined();
    }
  });
});

describe('有作用時才顯示的項目（契約 §6.3）', () => {
  it('學堂、血刃、童子煞只在「多列一些」或已改離預設時顯示', async () => {
    const { wrapper, panel } = mountForm();
    // 「多列一些」是預設，一開始就看得到。
    expect(idsIn(panel)).toHaveLength(13);
    expect(idsIn(panel)).toEqual(expect.arrayContaining(EXTENDED_ONLY));

    await chooseOption(wrapper, 'shensha_set', 'core');
    expect(idsIn(panel)).toHaveLength(10);
    for (const id of EXTENDED_ONLY) expect(idsIn(panel)).not.toContain(id);

    await chooseOption(wrapper, 'shensha_set', 'extended');
    expect(idsIn(panel)).toEqual(expect.arrayContaining(EXTENDED_ONLY));

    await must(wrapper, '#bazi-xueren-method').setValue('month_branch_common');
    await chooseOption(wrapper, 'shensha_set', 'core');
    expect(idsIn(panel)).toContain('bazi-xueren-method');
    expect(idsIn(panel)).not.toContain('bazi-xuetang-method');
    expect(idsIn(panel)).not.toContain('bazi-tongzi-sha');
  });

  const STEM = 'calendar-late-zi-hour-stem-basis';
  const INTRO = '這些不會改變年、月、日、時四柱，但可能改變大運日期、五行比重或神煞。';
  const EXCEPTION = '只有「時柱的天干怎麼推」例外。';

  it('時柱的天干怎麼推：確定與晚上 11 點無關時不顯示，已改離預設時照常顯示', async () => {
    const { wrapper, panel } = mountForm();
    expect(idsIn(panel)).toContain(STEM);
    expect(squash(panel.text())).toContain(squash(INTRO + EXCEPTION));
    expect(must(wrapper, `#${STEM}-hint`).text()).toContain('夏令時間');
    expect(must(wrapper, `#${STEM}-hint`).text()).toContain('減一小時');

    await fillBirth(wrapper);
    expect(idsIn(panel)).not.toContain(STEM);
    expect(squash(panel.text())).toContain(squash(INTRO));
    expect(squash(panel.text())).not.toContain(squash(EXCEPTION));

    await chooseTime(wrapper, '2330');
    await must(wrapper, `#${STEM}`).setValue('next_day');
    await chooseTime(wrapper, '1130');
    expect(idsIn(panel)).toContain(STEM);
  });

  it('正在用鍵盤選的項目不會在改回預設時消失', async () => {
    const { wrapper, panel } = mountForm();
    const select = must(wrapper, '#bazi-tongzi-sha');
    await select.setValue('on');
    await chooseOption(wrapper, 'shensha_set', 'core');
    (select.element as HTMLSelectElement).focus();
    await select.setValue('off');
    expect(document.activeElement).toBe(select.element);
    (must(wrapper, '#bazi-earth-growth').element as HTMLSelectElement).focus();
    await wrapper.vm.$nextTick();
    expect(idsIn(panel)).not.toContain('bazi-tongzi-sha');
  });
});

describe('送出的設定（T160；FR-040、R-05）', () => {
  const cases = EXPERT_SETTINGS.flatMap(({ key, id, label, options }) =>
    options.slice(1).map(([value, text]) => ({ key, id, label, value, text })),
  );

  it.each(cases)('$label 選「$text」：只有這一項改變，且送到所屬的那一層', async (item) => {
    const { wrapper } = mountForm();
    await must(wrapper, `select#${item.id}`).setValue(item.value);
    const request = await submitForm(wrapper);
    const isCalendar = item.id.startsWith('calendar-');
    expect(chosen(request.bazi_settings)).toEqual({
      shensha_set: 'extended',
      tongzi_sha: 'off',
      ...(isCalendar ? {} : { [item.key]: item.value }),
    });
    expect(chosen(request.calendar_settings)).toEqual({
      true_solar_time: 'off',
      ...(isCalendar ? { [item.key]: item.value } : {}),
    });
  });

  it.each(QUESTIONS)(
    '四題的 %s：只有這一項改變，且送到所屬的那一層',
    async (key, values, layer) => {
      const { wrapper } = mountForm();
      await chooseOption(wrapper, key, values[1]);
      const request = await submitForm(wrapper);
      expect(chosen(request.bazi_settings)).toEqual({
        shensha_set: 'extended',
        tongzi_sha: 'off',
        ...(layer === 'bazi' ? { [key]: values[1] } : {}),
      });
      expect(chosen(request.calendar_settings)).toEqual({
        true_solar_time: 'off',
        ...(layer === 'calendar' ? { [key]: values[1] } : {}),
      });
    },
  );

  it('改過再選回預設值，送出的就是預設值', async () => {
    const { wrapper } = mountForm();
    const select = must(wrapper, 'select#bazi-hidden-stem-order');
    await select.setValue('book');
    await select.setValue('software');
    const request = await submitForm(wrapper);
    expect([null, 'software']).toContain(request.bazi_settings?.hidden_stem_order);
  });

  it('血刃改成月柱算一項改動；改回年柱就不算，送出的是預設值（T350；US2 #13）', async () => {
    const { wrapper } = mountForm();
    const select = must(wrapper, 'select#bazi-xueren-method');
    const summary = must(wrapper, '[data-testid="pro-settings"] > summary');
    await select.setValue('month_branch_common');
    expect(squash(summary.text())).toContain('已改1項');
    await select.setValue('year_branch_xingxue');
    expect(squash(summary.text())).not.toContain('已改');
    const request = await submitForm(wrapper);
    expect([null, 'year_branch_xingxue']).toContain(request.bazi_settings?.xueren_method);
  });
});
