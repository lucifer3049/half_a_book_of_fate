/**
 * T160（AdvancedSettings）：13 項可切換設定與曆法層設定（FR-040、FR-056、FR-067；SC-015；
 * US5 #9、US7）。
 *
 * - 設定、選項與預設值的字面值抄自 spec FR-040 與 `contracts/openapi.json` 的 enum；選項文字是
 *   版本摘要已用的繁中名稱（VersionSummary.spec.ts、labels.spec.ts 已驗）。
 * - 不提供 4 項固定設定（小運、伏吟範圍；第十六輪加命身宮換月、胎元算法，T208）。
 * - 曆法層 5 項（001 FR-014）：年界、晚子時換日、晚子時時干在進階區；真太陽時是表單上的開關
 *   （FR-056）；農曆曆表只支援一種，只說明、不給選擇。
 */
import { mount, type VueWrapper } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import { beforeEach, describe, expect, it } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import BirthForm from '../../src/components/bazi/BirthForm.vue';
import { loadFixture, must, squash } from './us5-support';

type BaziChartRequest = components['schemas']['BaziChartRequest'];

interface SettingCase {
  readonly key: string;
  readonly id: string;
  readonly label: string;
  /** [設定值, 文字]；第一個是預設值。 */
  readonly options: readonly (readonly [string, string])[];
}

const BAZI_SETTINGS: readonly SettingCase[] = [
  {
    key: 'earth_growth',
    id: 'bazi-earth-growth',
    label: '土的長生',
    options: [
      ['fire_earth', '火土同宮'],
      ['water_earth', '水土同宮'],
    ],
  },
  {
    key: 'yangren_method',
    id: 'bazi-yangren-method',
    label: '羊刃取法（神煞標籤）',
    options: [
      ['lu_next', '祿前一位'],
      ['diwang', '帝旺說'],
      ['yang_stem_only', '僅陽干'],
    ],
  },
  {
    key: 'hidden_stem_order',
    id: 'bazi-hidden-stem-order',
    label: '藏干順序',
    options: [
      ['software', '軟體版（巳藏丙庚戊）'],
      ['book', '書本版（巳藏丙戊庚）'],
    ],
  },
  {
    key: 'shensha_self_seat',
    id: 'bazi-shensha-self-seat',
    label: '神煞自坐',
    options: [
      ['exclude_with_flag', '排除基準柱，另標自坐旗標'],
      ['include', '計入自坐'],
    ],
  },
  {
    key: 'sanhe_shensha_basis',
    id: 'bazi-sanhe-shensha-basis',
    label: '三合系神煞基準',
    options: [
      ['year_and_day', '年支與日支'],
      ['year_only', '只看年支'],
      ['day_only', '只看日支'],
    ],
  },
  {
    key: 'wu_wei_combination',
    id: 'bazi-wu-wei-combination',
    label: '午未合化',
    options: [
      ['earth', '化土'],
      ['fire', '化火'],
    ],
  },
  {
    key: 'qiyun_conversion',
    id: 'bazi-qiyun-conversion',
    label: '起運折算法',
    options: [
      ['minute', '分鐘法'],
      ['shichen', '時辰法'],
    ],
  },
  {
    key: 'qiyun_display',
    id: 'bazi-qiyun-display',
    label: '起運顯示',
    options: [
      ['exact_with_virtual_age', '精確實歲＋虛歲區間'],
      ['with_whole_year_shorthand', '另附整歲簡法標籤'],
    ],
  },
  {
    key: 'shensha_set',
    id: 'bazi-shensha-set',
    label: '神煞集合',
    options: [
      ['core', '核心集'],
      ['extended', '擴充集'],
    ],
  },
  {
    key: 'xuetang_method',
    id: 'bazi-xuetang-method',
    label: '學堂查法',
    options: [
      ['ziping', '子平本'],
      ['whole_pillar', '整柱本'],
      ['nayin', '納音本'],
    ],
  },
  {
    key: 'xueren_method',
    id: 'bazi-xueren-method',
    label: '血刃查法',
    options: [
      ['month_branch_common', '月支通行版'],
      ['year_branch_xingxue', '年支版（《星學大成》卷三）'],
    ],
  },
  {
    key: 'tiande_zhongyue',
    id: 'bazi-tiande-zhongyue',
    label: '天德四仲月取法',
    options: [
      ['swap_branch', '換支版'],
      ['not_taken', '不取天德'],
    ],
  },
];

const CALENDAR_SETTINGS: readonly SettingCase[] = [
  {
    key: 'year_boundary',
    id: 'calendar-year-boundary',
    label: '年界',
    options: [
      ['lichun', '立春換年'],
      ['lunar_new_year', '農曆正月初一換年'],
    ],
  },
  {
    key: 'late_zi_day',
    id: 'calendar-late-zi-day',
    label: '晚子時換日',
    options: [
      ['advance', '晚子時進一日'],
      ['no_advance', '晚子時不進日'],
    ],
  },
  {
    key: 'late_zi_hour_stem_basis',
    id: 'calendar-late-zi-hour-stem-basis',
    label: '晚子時時干',
    options: [
      ['follow_day_pillar', '時干隨日柱日干'],
      ['next_day', '時干依次日日干'],
      ['original_day', '時干依當日日干'],
    ],
  },
];

/** 童子煞是開關，其餘都是下拉選單。 */
const TONGZI = { key: 'tongzi_sha', id: 'bazi-tongzi-sha' } as const;
const FIXED_KEYS = ['xiaoyun', 'fuyin_scope', 'palace_month_change', 'tai_yuan_method'];
const SELECTS = [...BAZI_SETTINGS, ...CALENDAR_SETTINGS];

function mountForm() {
  const wrapper = mount(BirthForm);
  return { wrapper, panel: must(wrapper, '.adv-settings') };
}

beforeEach(() => {
  setActivePinia(createPinia());
});

function labelOf(wrapper: VueWrapper, id: string): string {
  return must(wrapper, `label[for="${id}"]`).text();
}

async function submitForm(wrapper: VueWrapper): Promise<BaziChartRequest> {
  await wrapper.find('#birth-year').setValue('1990');
  await wrapper.find('#birth-month').setValue('5');
  await wrapper.find('#birth-day').setValue('15');
  await wrapper.find('#birth-time').setValue('10:30');
  await wrapper.find('#birth-timezone').setValue('Asia/Taipei');
  await wrapper.find('input[name="gender"][value="male"]').setValue(true);
  await wrapper.find('form').trigger('submit');
  const sent = wrapper.emitted('submit') ?? [];
  expect(sent).toHaveLength(1);
  return sent[0]![0] as BaziChartRequest;
}

/** 送出的設定中，不是 null 的項目。 */
function chosen(settings: object | null | undefined): Record<string, unknown> {
  return Object.fromEntries(Object.entries(settings ?? {}).filter(([, value]) => value !== null));
}

describe('AdvancedSettings（T160；FR-040、FR-056）', () => {
  it('進階區恰有 13 項八字層設定與 3 項曆法層設定', () => {
    const { panel } = mountForm();
    const ids = panel.findAll('input, select').map((control) => control.attributes('id'));
    expect(ids.filter((id) => id?.startsWith('bazi-'))).toHaveLength(13);
    expect([...ids].sort()).toEqual([...SELECTS.map(({ id }) => id), TONGZI.id].sort());
  });

  it('設定清單與後端回報的採用設定一致：17 項扣掉 4 項固定設定', () => {
    const { meta } = loadFixture('bazi-18-1-default');
    const offered = [...BAZI_SETTINGS.map(({ key }) => key), TONGZI.key];
    expect([...offered, ...FIXED_KEYS].sort()).toEqual(Object.keys(meta.settings_applied).sort());
  });

  it.each(SELECTS)(
    '$label：選項齊全，只有預設值標「（預設）」並先選好',
    ({ id, label, options }) => {
      const { wrapper } = mountForm();
      const select = must(wrapper, `select#${id}`);
      expect(labelOf(wrapper, id)).toBe(label);
      expect(
        select.findAll('option').map((option) => [option.attributes('value'), option.text()]),
      ).toEqual(options.map(([value, text], i) => [value, i === 0 ? `${text}（預設）` : text]));
      expect((select.element as HTMLSelectElement).value).toBe(options[0]![0]);
    },
  );

  it('標為預設的值就是後端未收到設定時採用的值', () => {
    const { meta, calendar } = loadFixture('bazi-18-1-default');
    const applied: Record<string, string> = {
      ...meta.settings_applied,
      ...calendar.settings_applied,
    };
    const { wrapper } = mountForm();
    for (const { key, id } of SELECTS) {
      const select = must(wrapper, `select#${id}`).element as HTMLSelectElement;
      expect(select.value, key).toBe(applied[key]);
    }
    const tongzi = must(wrapper, `#${TONGZI.id}`).element as HTMLInputElement;
    expect(tongzi.checked ? 'on' : 'off').toBe(applied[TONGZI.key]);
  });

  it('不提供小運與伏吟範圍', () => {
    const { panel } = mountForm();
    expect(panel.findAll('select').length).toBeGreaterThan(1);
    const names = panel.findAll('label').map((label) => label.text());
    for (const name of ['小運', '伏吟範圍']) expect(names).not.toContain(name);
    for (const value of ['not_shown', 'shown', 'natal_included']) {
      expect(panel.find(`option[value="${value}"]`).exists()).toBe(false);
    }
  });

  it('流派設定收在預設收合的「專業設定」內（T208；FR-056）', () => {
    const { panel } = mountForm();
    const details = panel.element.closest('details[data-testid="pro-settings"]');
    expect(details).not.toBeNull();
    expect((details as HTMLDetailsElement).open).toBe(false);
  });

  it('真太陽時是表單上的開關，農曆曆表只說明唯一支援的一種', () => {
    const { wrapper, panel } = mountForm();
    expect(must(wrapper, '#birth-true-solar-time').attributes('role')).toBe('switch');
    expect(panel.find('#birth-true-solar-time').exists()).toBe(false);
    expect(squash(panel.text())).toContain('東八區農曆曆表');
  });

  it('每個控制項都有標籤與說明，且能以鍵盤操作（原生控制項、未停用）', () => {
    const { wrapper, panel } = mountForm();
    const controls = panel.findAll('input, select');
    expect(controls).toHaveLength(16);
    for (const control of controls) {
      const id = control.attributes('id')!;
      expect(labelOf(wrapper, id), id).not.toBe('');
      const hint = must(wrapper, `#${control.attributes('aria-describedby') ?? 'missing'}`);
      expect(hint.text(), id).not.toBe('');
      expect(control.attributes('disabled'), id).toBeUndefined();
      expect(control.attributes('tabindex'), id).toBeUndefined();
    }
  });

  it.each(['學堂查法', '血刃查法'])('%s 註明只在擴充集時作用', (label) => {
    const { wrapper } = mountForm();
    const setting = BAZI_SETTINGS.find((item) => item.label === label)!;
    const describedBy = must(wrapper, `#${setting.id}`).attributes('aria-describedby');
    expect(must(wrapper, `#${describedBy}`).text()).toContain('擴充集');
  });
});

describe('送出的設定（T160；FR-040、R-05）', () => {
  const cases = SELECTS.flatMap(({ key, id, label, options }) =>
    options.slice(1).map(([value, text]) => ({ key, id, label, value, text })),
  );

  it.each(cases)('$label 選「$text」：只有這一項改變，且送到所屬的那一層', async (item) => {
    const { wrapper } = mountForm();
    await must(wrapper, `select#${item.id}`).setValue(item.value);
    const request = await submitForm(wrapper);
    const isCalendar = item.id.startsWith('calendar-');
    expect(chosen(request.bazi_settings)).toEqual({
      shensha_set: 'core',
      tongzi_sha: 'off',
      ...(isCalendar ? {} : { [item.key]: item.value }),
    });
    expect(chosen(request.calendar_settings)).toEqual({
      true_solar_time: 'off',
      ...(isCalendar ? { [item.key]: item.value } : {}),
    });
  });

  it('改過再選回預設值，送出的就是預設值', async () => {
    const { wrapper } = mountForm();
    const select = must(wrapper, 'select#bazi-hidden-stem-order');
    await select.setValue('book');
    await select.setValue('software');
    const request = await submitForm(wrapper);
    expect([null, 'software']).toContain(request.bazi_settings?.hidden_stem_order);
  });
});
