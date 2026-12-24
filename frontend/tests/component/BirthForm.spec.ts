/**
 * Component tests for BirthForm & AdvancedSettings (tasks T113; FR-056, FR-057, FR-067; US4 #5, #6, #11).
 *
 * Test data provenance:
 * - 1990-05-15 10:30 Asia/Taipei male: BaZi material v2.4.6 §18.1 benchmark case.
 * - 1979-07-01 00:30 Asia/Taipei, 2024-02-04 16:27 Asia/Taipei, 2024-02-30, 2023 leap month 2 day 15: synthetic fixtures.
 *
 * T208 (FR-056, FR-057, FR-073; US9 #1, #4, #5; contracts/ui-simplified-page.md §1): the simplified
 * form. Texts, the order of the 14 shichen choices and the Minguo years are copied from the contract;
 * Minguo n is Gregorian n + 1911, so 1, 85 and 189 are 1912, 1996 and 2100.
 */
import { mount, type VueWrapper } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import BirthForm from '../../src/components/bazi/BirthForm.vue';
import { must } from './us5-support';

type BaziChartRequest = components['schemas']['BaziChartRequest'];

const REPEATED_TIME = [
  { occurrence: 'first', utc_offset: '+09:00', is_dst: true },
  { occurrence: 'second', utc_offset: '+08:00', is_dst: false },
] as const;

function getDescribedByText(wrapper: VueWrapper, el: Element): string {
  const ids = (el.getAttribute('aria-describedby') ?? '')
    .split(/\s+/)
    .map((id) => id.trim())
    .filter(Boolean);
  return ids
    .map((id) => wrapper.element.querySelector(`#${id}`)?.textContent?.trim() ?? '')
    .join(' ');
}

function getControlByLabelText(
  wrapper: VueWrapper,
  labelPattern: RegExp,
): HTMLInputElement | HTMLSelectElement {
  const labels = wrapper.findAll('label');
  const match = labels.find((l) => labelPattern.test(l.text()));
  if (!match) {
    throw new Error(`Label matching ${labelPattern} not found`);
  }
  const forId = match.attributes('for');
  if (forId) {
    const target = wrapper.find(`#${forId}`);
    if (!target.exists()) {
      throw new Error(`Control #${forId} referenced by label not found`);
    }
    return target.element as HTMLInputElement | HTMLSelectElement;
  }
  const nested = match.find('input, select');
  if (!nested.exists()) {
    throw new Error(`No control associated with label matching ${labelPattern}`);
  }
  return nested.element as HTMLInputElement | HTMLSelectElement;
}

async function fillBaseGregorianForm(
  wrapper: VueWrapper,
  options: {
    year?: string;
    month?: string;
    day?: string;
    time?: string;
    timezone?: string;
    gender?: 'male' | 'female' | null;
  } = {},
): Promise<void> {
  const {
    year = '1990',
    month = '5',
    day = '15',
    time = '10:30',
    timezone = 'Asia/Taipei',
    gender = 'male',
  } = options;

  await wrapper.find('#birth-year').setValue(year);
  await wrapper.find('#birth-month').setValue(month);
  await wrapper.find('#birth-day').setValue(day);

  const timeInput = wrapper.find('#birth-time');
  if (timeInput.exists() && !(timeInput.element as HTMLInputElement).disabled) {
    await timeInput.setValue(time);
  }

  if (timezone !== '') {
    const tzInput = wrapper.find('#birth-timezone');
    await tzInput.trigger('focus');
    await tzInput.setValue(timezone);
    const matchingOption = wrapper
      .findAll('[role="option"]')
      .find((opt) => opt.text().trim() === timezone);
    if (matchingOption) {
      await matchingOption.trigger('mousedown');
    }
  }

  if (gender !== null) {
    await wrapper.find(`input[name="gender"][value="${gender}"]`).setValue(true);
  }
}

beforeEach(() => {
  setActivePinia(createPinia());
});

describe('BirthForm (T113 / FR-056, FR-057, FR-067)', () => {
  it('supports Intl.supportedValuesOf("timeZone") in jsdom and does not pre-select any timezone', () => {
    expect(typeof Intl.supportedValuesOf).toBe('function');
    const supported = Intl.supportedValuesOf('timeZone');
    expect(supported).toContain('Asia/Taipei');

    const wrapper = mount(BirthForm);
    const tzInput = wrapper.find('#birth-timezone');
    expect(tzInput.exists()).toBe(true);
    expect(tzInput.attributes('role')).toBe('combobox');
    expect((tzInput.element as HTMLInputElement).value).toBe('');
  });

  it('provides a searchable IANA timezone dropdown with click and keyboard selection', async () => {
    const wrapper = mount(BirthForm);
    const tzInput = wrapper.find('#birth-timezone');

    await tzInput.trigger('focus');
    await tzInput.setValue('Taipei');

    const options = wrapper.findAll('[role="option"]');
    expect(options.length).toBeGreaterThan(0);
    expect(options.some((o) => o.text().trim() === '台北（台灣）')).toBe(true);
    expect(options.some((o) => o.text().trim() === '紐約（美國）')).toBe(false);

    await tzInput.trigger('keydown', { key: 'ArrowDown' });
    await tzInput.trigger('keydown', { key: 'Enter' });

    expect((tzInput.element as HTMLInputElement).value).toBe('台北（台灣）');
    expect(tzInput.attributes('aria-expanded')).toBe('false');
  });

  it.each(['臺北', '台灣', 'taipei'])(
    'finds the timezone by "%s", shows the Chinese label and submits the IANA name',
    async (query) => {
      const wrapper = mount(BirthForm);
      await fillBaseGregorianForm(wrapper, { timezone: '' });

      const tzInput = wrapper.find('#birth-timezone');
      await tzInput.trigger('focus');
      await tzInput.setValue(query);
      const options = wrapper.findAll('[role="option"]');
      expect(options.map((option) => option.text())).toEqual(['台北（台灣）']);
      await options[0]!.trigger('mousedown');
      expect((tzInput.element as HTMLInputElement).value).toBe('台北（台灣）');

      // Reopening the list marks the chosen option as selected
      await tzInput.trigger('focus');
      expect(wrapper.find('[role="option"][aria-selected="true"]').text()).toBe('台北（台灣）');

      await wrapper.find('form').trigger('submit');
      expect((wrapper.emitted('submit')![0]![0] as BaziChartRequest).timezone).toBe('Asia/Taipei');
    },
  );

  it.each([
    ['America/New_York', 'America/New_York'],
    ['紐約（美國）', 'America/New_York'],
    ['香港', 'Asia/Hong_Kong'],
  ])('accepts the full text "%s" without picking an option', async (text, timezone) => {
    const wrapper = mount(BirthForm);
    await fillBaseGregorianForm(wrapper, { timezone: '' });
    await wrapper.find('#birth-timezone').setValue(text);
    await wrapper.find('form').trigger('submit');
    expect((wrapper.emitted('submit')![0]![0] as BaziChartRequest).timezone).toBe(timezone);
  });

  it('rejects a partial name with a plain message and never asks for IANA names', async () => {
    const wrapper = mount(BirthForm);
    await fillBaseGregorianForm(wrapper, { timezone: '' });
    const tzInput = wrapper.find('#birth-timezone');
    await tzInput.trigger('focus');
    const field = wrapper.find('[data-field="timezone"]');
    expect(field.find('label').text()).toBe('出生地時區');
    expect(field.html()).not.toMatch(/IANA|[A-Z][a-z]+\/[A-Z]/);

    await tzInput.setValue('不存在的地方');
    expect(field.find('.tz-empty').text()).toBe('找不到符合的城市或國家');
    await tzInput.setValue('台北');
    await wrapper.find('form').trigger('submit');
    expect(wrapper.emitted('submit')).toBeUndefined();
    expect(getDescribedByText(wrapper, tzInput.element)).toContain('請從清單中選擇出生地時區');
    expect(field.html()).not.toMatch(/IANA|[A-Z][a-z]+\/[A-Z]/);
  });

  it('emits a schema-compliant BaziChartRequest for complete gregorian input without calling fetch', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch');
    const wrapper = mount(BirthForm);

    await fillBaseGregorianForm(wrapper);
    await wrapper.find('form').trigger('submit');

    const emitted = wrapper.emitted('submit');
    expect(emitted).toHaveLength(1);
    const payload = emitted![0]![0] as BaziChartRequest;
    expect(payload).toEqual({
      calendar: 'gregorian',
      gregorian_date: { year: 1990, month: 5, day: 15 },
      lunar_date: null,
      time: { precision: 'minute', hour: 10, minute: 30 },
      timezone: 'Asia/Taipei',
      occurrence: null,
      longitude: null,
      date_uncertain: false,
      gender: 'male',
      calendar_settings: {
        year_boundary: null,
        late_zi_day: null,
        late_zi_hour_stem_basis: null,
        true_solar_time: 'off',
        lunar_table_basis: null,
      },
      bazi_settings: {
        earth_growth: null,
        yangren_method: null,
        hidden_stem_order: null,
        shensha_self_seat: null,
        sanhe_shensha_basis: null,
        wu_wei_combination: null,
        qiyun_conversion: null,
        qiyun_display: null,
        shensha_set: 'core',
        xuetang_method: null,
        tongzi_sha: 'off',
        xueren_method: null,
        tiande_zhongyue: null,
        xiaoyun: null,
        fuyin_scope: null,
        palace_month_change: null,
        tai_yuan_method: null,
      },
    });
    expect(fetchSpy).not.toHaveBeenCalled();
    fetchSpy.mockRestore();
  });

  it('supports lunar calendar with leap month option and emits lunar_date payload', async () => {
    const wrapper = mount(BirthForm);

    expect(wrapper.find('#birth-leap-month').exists()).toBe(false);

    await wrapper.find('input[name="calendar"][value="lunar"]').setValue(true);
    const leapCheckbox = wrapper.find('#birth-leap-month');
    expect(leapCheckbox.exists()).toBe(true);
    await leapCheckbox.setValue(true);

    await fillBaseGregorianForm(wrapper, {
      year: '2023',
      month: '2',
      day: '15',
      time: '09:15',
      timezone: 'Asia/Taipei',
      gender: 'female',
    });
    await wrapper.find('form').trigger('submit');

    const emitted = wrapper.emitted('submit');
    expect(emitted).toHaveLength(1);
    const payload = emitted![0]![0] as BaziChartRequest;
    expect(payload.calendar).toBe('lunar');
    expect(payload.gregorian_date).toBeNull();
    expect(payload.lunar_date).toEqual({
      year: 2023,
      month: 2,
      is_leap_month: true,
      day: 15,
    });
    expect(payload.gender).toBe('female');
  });

  it('replaces the time input and shows explanation when the time is completely unknown (US4 #5)', async () => {
    const wrapper = mount(BirthForm);

    await must(wrapper, '#birth-time-unsure').setValue(true);
    expect(wrapper.find('#birth-time').exists()).toBe(false);
    const shichenSelect = must(wrapper, '#birth-shichen');
    await shichenSelect.setValue('unknown');

    const describedText = getDescribedByText(wrapper, shichenSelect.element);
    expect(describedText).toContain('無法判定');

    await fillBaseGregorianForm(wrapper);
    await wrapper.find('form').trigger('submit');

    const emitted = wrapper.emitted('submit');
    expect(emitted).toHaveLength(1);
    const payload = emitted![0]![0] as BaziChartRequest;
    expect(payload.time).toEqual({ precision: 'unknown' });
  });

  it('requires a shichen choice and emits early and late Zi with their zi_part (US4 #5)', async () => {
    const wrapper = mount(BirthForm);

    await must(wrapper, '#birth-time-unsure').setValue(true);
    const shichenSelect = must(wrapper, '#birth-shichen');
    expect(shichenSelect.exists()).toBe(true);
    await fillBaseGregorianForm(wrapper);

    // Nothing is chosen for the user
    await wrapper.find('form').trigger('submit');
    expect(wrapper.emitted('submit')).toBeUndefined();
    expect(shichenSelect.attributes('aria-invalid')).toBe('true');
    expect(getDescribedByText(wrapper, shichenSelect.element)).toContain('請選擇出生時辰');

    await shichenSelect.setValue('wu');
    await wrapper.find('form').trigger('submit');
    expect(wrapper.emitted('submit')).toHaveLength(1);
    expect((wrapper.emitted('submit')![0]![0] as BaziChartRequest).time).toEqual({
      precision: 'shichen',
      branch: 6,
      zi_part: null,
    });

    // Early and late Zi are two separate choices
    await shichenSelect.setValue('early_zi');
    await wrapper.find('form').trigger('submit');
    expect((wrapper.emitted('submit')![1]![0] as BaziChartRequest).time).toEqual({
      precision: 'shichen',
      branch: 0,
      zi_part: 'early',
    });

    await shichenSelect.setValue('late_zi');
    await wrapper.find('form').trigger('submit');
    expect(wrapper.emitted('submit')).toHaveLength(3);
    expect((wrapper.emitted('submit')![2]![0] as BaziChartRequest).time).toEqual({
      precision: 'shichen',
      branch: 0,
      zi_part: 'late',
    });
  });

  it('always displays gender purpose note and flags gender required before submit (US4 #6)', async () => {
    const wrapper = mount(BirthForm);

    const genderFieldset = wrapper.find('[data-field="gender"]');
    expect(genderFieldset.exists()).toBe(true);
    expect(wrapper.text()).toContain('只用來決定大運順逆');
    expect(getDescribedByText(wrapper, genderFieldset.element)).toContain('只用來決定大運順逆');

    await fillBaseGregorianForm(wrapper, { gender: null });
    await wrapper.find('form').trigger('submit');

    expect(wrapper.emitted('submit')).toBeUndefined();
    expect(genderFieldset.attributes('aria-invalid')).toBe('true');
    const describedText = getDescribedByText(wrapper, genderFieldset.element);
    expect(describedText).toContain('性別');
    expect(describedText).toContain('只用來決定大運順逆');
  });

  it('handles optional longitude and true solar time switch', async () => {
    const wrapper = mount(BirthForm);
    await fillBaseGregorianForm(wrapper);

    const tstSwitch = wrapper.find('#birth-true-solar-time');
    expect(tstSwitch.exists()).toBe(true);
    expect(tstSwitch.attributes('role')).toBe('switch');
    await tstSwitch.setValue(true);

    // True solar time without longitude shows accessible error linked via aria-describedby
    await wrapper.find('form').trigger('submit');
    expect(wrapper.emitted('submit')).toBeUndefined();
    const lonInput = wrapper.find('#birth-longitude');
    expect(lonInput.attributes('aria-invalid')).toBe('true');
    expect(getDescribedByText(wrapper, lonInput.element)).toContain('經度');

    await lonInput.setValue('121.5');
    await wrapper.find('form').trigger('submit');
    expect(wrapper.emitted('submit')).toHaveLength(1);
    const payload = wrapper.emitted('submit')![0]![0] as BaziChartRequest;
    expect(payload.longitude).toBe(121.5);
    expect(payload.calendar_settings?.true_solar_time).toBe('on');
  });

  it('exposes shensha_set and tongzi_sha (US4 #11) and the US7 settings in AdvancedSettings', async () => {
    const wrapper = mount(BirthForm);

    const details = wrapper.find('details');
    expect(details.exists()).toBe(true);

    const shenshaSelect = wrapper.find('#bazi-shensha-set');
    const tongziToggle = wrapper.find('#bazi-tongzi-sha');
    expect(shenshaSelect.exists()).toBe(true);
    expect(tongziToggle.exists()).toBe(true);

    // Deferred in Phase 7, required since T163 (owner approved 2026-12-23)
    expect(wrapper.find('#bazi-earth-growth').exists()).toBe(true);
    expect(wrapper.find('#bazi-yangren-method').exists()).toBe(true);

    await shenshaSelect.setValue('extended');
    await tongziToggle.setValue(true);

    await fillBaseGregorianForm(wrapper);
    await wrapper.find('form').trigger('submit');

    const emitted = wrapper.emitted('submit');
    expect(emitted).toHaveLength(1);
    const payload = emitted![0]![0] as BaziChartRequest;
    expect(payload.bazi_settings?.shensha_set).toBe('extended');
    expect(payload.bazi_settings?.tongzi_sha).toBe('on');
  });

  it('does not judge date existence, DST gaps, or solar terms (FR-057)', async () => {
    const wrapper = mount(BirthForm);

    // Non-existent Gregorian date 2024-02-30 must still pass through to backend
    await fillBaseGregorianForm(wrapper, {
      year: '2024',
      month: '2',
      day: '30',
      time: '12:00',
      timezone: 'Asia/Taipei',
      gender: 'male',
    });
    await wrapper.find('form').trigger('submit');
    expect(wrapper.emitted('submit')).toHaveLength(1);
    expect((wrapper.emitted('submit')![0]![0] as BaziChartRequest).gregorian_date).toEqual({
      year: 2024,
      month: 2,
      day: 30,
    });

    // DST gap 1979-07-01 00:30 Asia/Taipei and solar term boundary 2024-02-04 16:27 must pass through unmodified
    await fillBaseGregorianForm(wrapper, {
      year: '1979',
      month: '7',
      day: '1',
      time: '00:30',
      timezone: 'Asia/Taipei',
      gender: 'female',
    });
    await wrapper.find('form').trigger('submit');
    expect(wrapper.emitted('submit')).toHaveLength(2);
    expect((wrapper.emitted('submit')![1]![0] as BaziChartRequest).time).toEqual({
      precision: 'minute',
      hour: 0,
      minute: 30,
    });

    await fillBaseGregorianForm(wrapper, {
      year: '2024',
      month: '2',
      day: '4',
      time: '16:27',
      timezone: 'Asia/Taipei',
      gender: 'male',
    });
    await wrapper.find('form').trigger('submit');
    expect(wrapper.emitted('submit')).toHaveLength(3);
    expect((wrapper.emitted('submit')![2]![0] as BaziChartRequest).time).toEqual({
      precision: 'minute',
      hour: 16,
      minute: 27,
    });
  });

  it('associates every form control with a programmatic label and links errors via aria-describedby (FR-067)', async () => {
    const wrapper = mount(BirthForm, {
      props: {
        fieldErrors: {
          timezone: '請確認出生地時區',
        },
      },
    });

    // Programmatic labels exist for key controls
    expect(getControlByLabelText(wrapper, /年/).id).toBe('birth-year');
    expect(getControlByLabelText(wrapper, /月/).id).toBe('birth-month');
    expect(getControlByLabelText(wrapper, /日/).id).toBe('birth-day');
    expect(getControlByLabelText(wrapper, /出生時間/).id).toBe('birth-time');
    expect(getControlByLabelText(wrapper, /時區/).id).toBe('birth-timezone');
    expect(getControlByLabelText(wrapper, /經度/).id).toBe('birth-longitude');
    expect(getControlByLabelText(wrapper, /真太陽時/).id).toBe('birth-true-solar-time');

    // External server field error is linked via aria-describedby
    const tzInput = wrapper.find('#birth-timezone');
    expect(tzInput.attributes('aria-invalid')).toBe('true');
    expect(getDescribedByText(wrapper, tzInput.element)).toContain('請確認出生地時區');

    // Empty submit flags missing required fields with aria-describedby
    await wrapper.find('form').trigger('submit');
    const yearInput = wrapper.find('#birth-year');
    expect(yearInput.attributes('aria-invalid')).toBe('true');
    expect(getDescribedByText(wrapper, yearInput.element)).not.toBe('');

    // Privacy notice present (FR-069)
    expect(wrapper.text()).toContain('不會');
  });

  it('lets no control be remembered by the browser, whatever the form shows (FR-069)', async () => {
    const wrapper = mount(BirthForm, {
      props: {
        ambiguousCandidates: [
          { occurrence: 'first', utc_offset: '+09:00', is_dst: true },
          { occurrence: 'second', utc_offset: '+08:00', is_dst: false },
        ],
      },
    });
    const seen = new Set<string>();
    function expectAllOff(): void {
      for (const { element } of wrapper.findAll<HTMLInputElement | HTMLSelectElement>(
        'input, select, textarea',
      )) {
        const name = element.id || element.name;
        seen.add(name);
        // HTML: a control without its own `autocomplete` takes the one of its form.
        const effective =
          element.getAttribute('autocomplete') ?? element.form?.getAttribute('autocomplete');
        expect(effective, name).toBe('off');
      }
    }

    expectAllOff();
    await wrapper.find('input[name="calendar"][value="lunar"]').setValue(true);
    // Changing the calendar withdraws the choice of a repeated time, so it was checked above.
    await must(wrapper, '#birth-time-unsure').setValue(true);
    expectAllOff();

    // Every field that holds birth data was on the form in one of the two states.
    expect([...seen]).toEqual(
      expect.arrayContaining([
        ...['calendar', 'birth-year', 'birth-month', 'birth-day', 'birth-leap-month'],
        ...['birth-time-unsure', 'birth-time', 'birth-shichen', 'occurrence', 'birth-place'],
        ...['birth-timezone', 'birth-longitude', 'birth-true-solar-time', 'gender'],
      ]),
    );
  });

  it('renders occurrence selector when ambiguousCandidates prop is provided and emits chosen occurrence', async () => {
    const wrapper = mount(BirthForm);
    await fillBaseGregorianForm(wrapper);
    await wrapper.setProps({ ambiguousCandidates: REPEATED_TIME });

    const firstRadio = wrapper.find('input[name="occurrence"][value="first"]');
    const secondRadio = wrapper.find('input[name="occurrence"][value="second"]');
    expect(firstRadio.exists()).toBe(true);
    expect(secondRadio.exists()).toBe(true);

    await secondRadio.setValue(true);
    await wrapper.find('form').trigger('submit');

    const emitted = wrapper.emitted('submit');
    expect(emitted).toHaveLength(1);
    expect((emitted![0]![0] as BaziChartRequest).occurrence).toBe('second');
  });
});

describe('simplified form (T208 / FR-056, FR-057, FR-073; US9 #1, #4, #5)', () => {
  const PRO_SETTINGS = 'details[data-testid="pro-settings"]';

  function isOpen(wrapper: VueWrapper): boolean {
    return (must(wrapper, PRO_SETTINGS).element as HTMLDetailsElement).open;
  }

  it('shows exactly four field groups, in order, and nothing of the professional settings', () => {
    const wrapper = mount(BirthForm);
    const groups = wrapper.findAll('fieldset[data-field-group]');
    expect(groups.map((group) => group.attributes('data-field-group'))).toEqual([
      'birthday',
      'time',
      'place',
      'gender',
    ]);
    expect(groups.map((group) => group.find('legend').text())).toEqual([
      '生日',
      '出生時間',
      '出生地',
      '性別',
    ]);
    const settings = must(wrapper, PRO_SETTINGS);
    expect(settings.find('summary').text()).toBe('專業設定（一般不用改）');
    expect(isOpen(wrapper)).toBe(false);
    // Every control outside the four groups is inside the collapsed settings.
    const outside = wrapper
      .findAll('input, select')
      .filter(
        ({ element }) => !element.closest('[data-field-group]') && !element.closest(PRO_SETTINGS),
      );
    expect(outside).toHaveLength(0);
  });

  it('orders the professional settings: timezone, longitude, true solar time, school settings', () => {
    const wrapper = mount(BirthForm);
    const ids = wrapper
      .findAll(`${PRO_SETTINGS} :is(input, select)`)
      .map((control) => control.attributes('id'));
    expect(ids.slice(0, 4)).toEqual([
      'birth-timezone',
      'birth-longitude',
      'birth-true-solar-time',
      'calendar-year-boundary',
    ]);
    expect(ids).toHaveLength(19);
  });

  it('offers 14 shichen choices in clock order', async () => {
    const wrapper = mount(BirthForm);
    await must(wrapper, '#birth-time-unsure').setValue(true);
    const choices = wrapper
      .findAll('#birth-shichen option')
      .filter((option) => option.attributes('value') !== '');
    expect(choices.map((option) => option.text())).toEqual([
      '完全不知道',
      '早子時（00:00–01:00）',
      '丑時（01:00–03:00）',
      '寅時（03:00–05:00）',
      '卯時（05:00–07:00）',
      '辰時（07:00–09:00）',
      '巳時（09:00–11:00）',
      '午時（11:00–13:00）',
      '未時（13:00–15:00）',
      '申時（15:00–17:00）',
      '酉時（17:00–19:00）',
      '戌時（19:00–21:00）',
      '亥時（21:00–23:00）',
      '晚子時（23:00–24:00）',
    ]);
  });

  it.each([
    ['1', '1912'],
    ['85', '1996'],
    ['189', '2100'],
  ])('Minguo year %s: hints %s and changes the field only on request', async (year, converted) => {
    const wrapper = mount(BirthForm);
    const field = wrapper.find('#birth-year');
    await field.setValue(year);
    const hint = must(wrapper, '[data-testid="roc-year-hint"]');
    expect(hint.exists()).toBe(true);
    expect(hint.text().replace(/\s+/g, '')).toContain(`民國${year}年是西元${converted}年。`);
    expect((field.element as HTMLInputElement).value).toBe(year);

    const button = hint.find('button');
    expect(button.text()).toBe(`改成 ${converted}`);
    await button.trigger('click');
    expect((field.element as HTMLInputElement).value).toBe(converted);
    expect(wrapper.find('[data-testid="roc-year-hint"]').exists()).toBe(false);
  });

  it.each(['0', '190', '1900'])('no Minguo hint for year %s', async (year) => {
    const wrapper = mount(BirthForm);
    await wrapper.find('#birth-year').setValue('85');
    expect(wrapper.find('[data-testid="roc-year-hint"]').exists()).toBe(true);
    await wrapper.find('#birth-year').setValue(year);
    expect(wrapper.find('[data-testid="roc-year-hint"]').exists()).toBe(false);
  });

  it('moves focus to the year field after the Minguo year is converted (QA16-006)', async () => {
    const wrapper = mount(BirthForm, { attachTo: document.body });
    try {
      await wrapper.find('#birth-year').setValue('77');
      const button = must(wrapper, '[data-testid="roc-year-hint"] button');
      (button.element as HTMLButtonElement).focus();
      await button.trigger('click');
      expect(document.activeElement?.id).toBe('birth-year');
      expect((document.activeElement as HTMLInputElement).value).toBe('1988');
    } finally {
      wrapper.unmount();
    }
  });

  it('reads full-width digits in the date and the longitude (QA16-008)', async () => {
    const wrapper = mount(BirthForm);
    await fillBaseGregorianForm(wrapper, { year: '１９８８', month: '４', day: '２５' });
    await wrapper.find('#birth-longitude').setValue('－１２０．６８');
    await wrapper.find('form').trigger('submit');
    const payload = wrapper.emitted('submit')![0]![0] as BaziChartRequest;
    expect(payload.gregorian_date).toEqual({ year: 1988, month: 4, day: 25 });
    expect(payload.longitude).toBe(-120.68);
  });

  it('recognises a full-width Minguo year (QA16-008)', async () => {
    const wrapper = mount(BirthForm);
    await wrapper.find('#birth-year').setValue('７７');
    const hint = must(wrapper, '[data-testid="roc-year-hint"]');
    expect(hint.text()).toContain('民國 77 年是西元 1988 年。');
  });

  it.each(['一九八八', '１９八八', '①⑨⑧⑧', '19²8'])('still rejects the year %s', async (year) => {
    const wrapper = mount(BirthForm);
    await fillBaseGregorianForm(wrapper, { year });
    await wrapper.find('form').trigger('submit');
    expect(wrapper.emitted('submit')).toBeUndefined();
    expect(must(wrapper, '#birth-date-error').text()).toBe('請以整數填寫完整的出生年、月、日。');
  });

  it('no Minguo hint for a lunar date', async () => {
    const wrapper = mount(BirthForm);
    await wrapper.find('#birth-year').setValue('85');
    expect(wrapper.find('[data-testid="roc-year-hint"]').exists()).toBe(true);
    await wrapper.find('input[name="calendar"][value="lunar"]').setValue(true);
    expect(wrapper.find('[data-testid="roc-year-hint"]').exists()).toBe(false);
  });

  it('does not submit without a place or a timezone, and says what to do', async () => {
    const wrapper = mount(BirthForm);
    await fillBaseGregorianForm(wrapper, { timezone: '' });
    await wrapper.find('form').trigger('submit');
    expect(wrapper.emitted('submit')).toBeUndefined();
    const place = must(wrapper, '#birth-place');
    expect(place.attributes('aria-invalid')).toBe('true');
    expect(getDescribedByText(wrapper, place.element)).toContain(
      '請選擇出生地。找不到時，可在專業設定直接選時區。',
    );
  });

  it('submits the timezone and longitude of the chosen place, never its name (US9 #2)', async () => {
    const wrapper = mount(BirthForm);
    await fillBaseGregorianForm(wrapper, { timezone: '' });
    await must(wrapper, '#birth-place').setValue('台中市');
    await wrapper.find('form').trigger('submit');
    const payload = wrapper.emitted('submit')![0]![0] as BaziChartRequest;
    expect(payload.timezone).toBe('Asia/Taipei');
    expect(payload.longitude).toBe(120.68);
    expect(JSON.stringify(payload)).not.toMatch(/台中|taichung/i);
  });

  describe('repeated local time', () => {
    const CHANGES: readonly [string, (wrapper: VueWrapper) => Promise<void>][] = [
      ['date', (wrapper) => wrapper.find('#birth-day').setValue('16')],
      ['time', (wrapper) => wrapper.find('#birth-time').setValue('10:31')],
      ['place', (wrapper) => must(wrapper, '#birth-place').setValue('台北市')],
      ['timezone', (wrapper) => wrapper.find('#birth-timezone').setValue('America/New_York')],
    ];

    it.each(CHANGES)(
      'appears inside the time group and leaves after the %s changes',
      async (_, change) => {
        const wrapper = mount(BirthForm);
        await fillBaseGregorianForm(wrapper);
        expect(wrapper.find('input[name="occurrence"]').exists()).toBe(false);
        await wrapper.setProps({ ambiguousCandidates: REPEATED_TIME });
        const choices = wrapper.findAll('[data-field-group="time"] input[name="occurrence"]');
        expect(choices).toHaveLength(2);
        await choices[1]!.setValue(true);

        await change(wrapper);
        expect(wrapper.find('input[name="occurrence"]').exists()).toBe(false);
        await wrapper.find('form').trigger('submit');
        expect((wrapper.emitted('submit')![0]![0] as BaziChartRequest).occurrence).toBeNull();
      },
    );

    it('keeps the choice after a chart is shown and when only the gender changes (QA16-005)', async () => {
      const wrapper = mount(BirthForm);
      await fillBaseGregorianForm(wrapper);
      await wrapper.setProps({ ambiguousCandidates: REPEATED_TIME });
      await must(wrapper, 'input[name="occurrence"][value="first"]').setValue(true);
      await wrapper.setProps({ ambiguousCandidates: [] });
      await must(wrapper, 'input[name="gender"][value="female"]').setValue(true);
      const first = must(wrapper, 'input[name="occurrence"][value="first"]');
      expect((first.element as HTMLInputElement).checked).toBe(true);
      await wrapper.find('form').trigger('submit');
      expect(wrapper.emitted('submit')![0]![0]).toMatchObject({
        occurrence: 'first',
        gender: 'female',
      });
    });

    it('keeps the choice when the same place is picked again (QA16-005)', async () => {
      const wrapper = mount(BirthForm);
      await fillBaseGregorianForm(wrapper, { timezone: '' });
      const place = must(wrapper, '#birth-place');
      await place.setValue('台中市');
      await wrapper.setProps({ ambiguousCandidates: REPEATED_TIME });
      await must(wrapper, 'input[name="occurrence"][value="first"]').setValue(true);
      await place.trigger('focus');
      await must(wrapper, '#birth-place-listbox [role="option"]').trigger('mousedown');
      await wrapper.find('form').trigger('submit');
      expect(wrapper.emitted('submit')![0]![0]).toMatchObject({ occurrence: 'first' });
    });

    it.each(CHANGES)(
      'forgets a choice kept after success once the %s changes (QA16-005)',
      async (_, change) => {
        const wrapper = mount(BirthForm);
        await fillBaseGregorianForm(wrapper);
        await wrapper.setProps({ ambiguousCandidates: REPEATED_TIME });
        await must(wrapper, 'input[name="occurrence"][value="first"]').setValue(true);
        await wrapper.setProps({ ambiguousCandidates: [] });
        await change(wrapper);
        expect(wrapper.find('input[name="occurrence"]').exists()).toBe(false);
        await wrapper.find('form').trigger('submit');
        expect(wrapper.emitted('submit')![0]![0]).toMatchObject({ occurrence: null });
      },
    );
  });

  it.each([
    ['timezone', 'birth-timezone'],
    ['longitude', 'birth-longitude'],
    ['calendar_settings', 'calendar-year-boundary'],
    ['bazi_settings', 'bazi-hidden-stem-order'],
  ])('opens the settings and moves focus when the backend rejects %s', async (field, id) => {
    const wrapper = mount(BirthForm, { attachTo: document.body });
    try {
      expect(isOpen(wrapper)).toBe(false);
      await wrapper.setProps({ fieldErrors: { [field]: '請重新填寫。' } });
      await wrapper.vm.$nextTick();
      expect(isOpen(wrapper)).toBe(true);
      expect(document.activeElement?.id).toBe(id);
    } finally {
      wrapper.unmount();
    }
  });

  it('keeps the settings collapsed when the error is in one of the four groups', async () => {
    const wrapper = mount(BirthForm);
    await wrapper.setProps({ fieldErrors: { date: '請檢查出生年、月、日與時間。' } });
    await wrapper.vm.$nextTick();
    expect(wrapper.find('#birth-year').attributes('aria-invalid')).toBe('true');
    expect(wrapper.find(PRO_SETTINGS).exists()).toBe(true);
    expect(isOpen(wrapper)).toBe(false);
  });
});
