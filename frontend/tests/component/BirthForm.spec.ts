/**
 * Component tests for BirthForm (tasks T113; FR-056, FR-057, FR-067; US4 #5, #6, #11).
 *
 * Test data provenance:
 * - 1990-05-15 10:30 Asia/Taipei male: BaZi material v2.4.6 §18.1 benchmark case.
 * - 1979-07-01 00:30 Asia/Taipei, 2024-02-04 16:27 Asia/Taipei, 2024-02-30, 2023 leap month 2 day 15: synthetic fixtures.
 *
 * T208 (FR-056, FR-057, FR-073; US9 #1, #4, #5; contracts/ui-simplified-page.md §1): the simplified
 * form. Texts, the order of the 14 shichen choices and the Minguo years are copied from the contract;
 * Minguo n is Gregorian n + 1911, so 1, 85 and 189 are 1912, 1996 and 2100.
 *
 * T235 (FR-056, FR-057, FR-076; US9 #4, #8; contracts/ui-easy-input.md §1-§5): one text field for the
 * date, AM/PM and one text field for the time, no timezone field. Texts are copied from the contract.
 */
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import BirthForm from '../../src/components/bazi/BirthForm.vue';
import {
  chooseOption,
  fillBirth,
  isChecked,
  isOpen,
  option,
  pickPlace,
  placeOptions,
  searchPlace,
  submitForm,
  valueOf,
} from './birth-form-support';
import { must, squash } from './us5-support';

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

function payloads(wrapper: VueWrapper): BaziChartRequest[] {
  return (wrapper.emitted('submit') ?? []).map(([payload]) => payload as BaziChartRequest);
}

beforeEach(() => {
  setActivePinia(createPinia());
});

describe('BirthForm (T113 / FR-056, FR-057, FR-067)', () => {
  it('supports Intl.supportedValuesOf("timeZone") in jsdom and does not pre-select any place', async () => {
    expect(typeof Intl.supportedValuesOf).toBe('function');
    const supported = Intl.supportedValuesOf('timeZone');
    expect(supported).toContain('Asia/Taipei');

    const wrapper = mount(BirthForm);
    const place = must(wrapper, '#birth-place');
    expect(place.attributes('role')).toBe('combobox');
    expect((place.element as HTMLInputElement).value).toBe('');
    // No separate timezone field (T235; ui-easy-input §5).
    expect(wrapper.find('#birth-timezone').exists()).toBe(false);
    await fillBirth(wrapper, { place: null });
    await submitForm(wrapper);
    expect(payloads(wrapper)).toHaveLength(0);
  });

  it('finds a city by its IANA name with click and keyboard selection', async () => {
    const wrapper = mount(BirthForm);
    const place = must(wrapper, '#birth-place');
    await searchPlace(wrapper, 'Asia/Tokyo');

    const options = placeOptions(wrapper);
    expect(options.length).toBeGreaterThan(0);
    expect(options).toContain('東京（日本）');
    expect(options).not.toContain('紐約（美國）');

    await place.trigger('keydown', { key: 'ArrowDown' });
    await place.trigger('keydown', { key: 'Enter' });

    expect((place.element as HTMLInputElement).value).toBe('東京（日本）');
    expect(place.attributes('aria-expanded')).toBe('false');
  });

  it.each(['東京', '日本', 'tokyo'])(
    'finds the city by "%s", shows the Chinese label and submits the IANA name',
    async (query) => {
      const wrapper = mount(BirthForm);
      await fillBirth(wrapper, { place: null });
      await searchPlace(wrapper, query);
      expect(placeOptions(wrapper)).toEqual(['東京（日本）']);
      await must(wrapper, '#birth-place-listbox [role="option"]').trigger('mousedown');
      expect(valueOf(wrapper, '#birth-place')).toBe('東京（日本）');

      // Reopening the list marks the chosen option as selected
      await must(wrapper, '#birth-place').trigger('focus');
      expect(must(wrapper, '[role="option"][aria-selected="true"]').text()).toBe('東京（日本）');

      await submitForm(wrapper);
      expect(payloads(wrapper)[0]?.timezone).toBe('Asia/Tokyo');
    },
  );

  it.each([
    ['紐約', 'America/New_York'],
    ['紐約（美國）', 'America/New_York'],
    ['香港', 'Asia/Hong_Kong'],
  ])('accepts the full text "%s" without picking an option', async (text, timezone) => {
    const wrapper = mount(BirthForm);
    await fillBirth(wrapper, { place: null });
    await must(wrapper, '#birth-place').setValue(text);
    // Submitted with Enter: the field has not been left yet.
    await submitForm(wrapper);
    expect(payloads(wrapper)[0]?.timezone).toBe(timezone);
  });

  it('rejects a partial name with a plain message and never asks for IANA names', async () => {
    const wrapper = mount(BirthForm);
    await fillBirth(wrapper, { place: null });
    const field = must(wrapper, '[data-field="place"]');
    expect(field.find('label').text()).toBe('出生地');
    await searchPlace(wrapper, '不存在的地方');
    expect(squash(field.text())).toContain('清單沒有這個地方。');
    expect(field.html()).not.toMatch(/IANA|[A-Z][a-z]+\/[A-Z]/);

    await searchPlace(wrapper, '紐');
    await submitForm(wrapper);
    expect(wrapper.emitted('submit')).toBeUndefined();
    expect(getDescribedByText(wrapper, must(wrapper, '#birth-place').element)).toContain(
      '請從清單選一個',
    );
    expect(must(wrapper, '#birth-place-error').text()).not.toMatch(/IANA|[A-Z][a-z]+\/[A-Z]/);
  });

  it('emits a schema-compliant BaziChartRequest for complete gregorian input without calling fetch', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch');
    const wrapper = mount(BirthForm);

    // A city has no representative longitude, so none is sent.
    await fillBirth(wrapper, { place: '東京（日本）' });
    await wrapper.find('form').trigger('submit');

    const emitted = wrapper.emitted('submit');
    expect(emitted).toHaveLength(1);
    const payload = emitted![0]![0] as BaziChartRequest;
    expect(payload).toEqual({
      calendar: 'gregorian',
      gregorian_date: { year: 1990, month: 5, day: 15 },
      lunar_date: null,
      time: { precision: 'minute', hour: 10, minute: 30 },
      timezone: 'Asia/Tokyo',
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

    await fillBirth(wrapper, { date: '20230215', time: '0915', gender: 'female' });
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

    await fillBirth(wrapper);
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
    await fillBirth(wrapper);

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

    await fillBirth(wrapper, { gender: null });
    await wrapper.find('form').trigger('submit');

    expect(wrapper.emitted('submit')).toBeUndefined();
    expect(genderFieldset.attributes('aria-invalid')).toBe('true');
    const describedText = getDescribedByText(wrapper, genderFieldset.element);
    expect(describedText).toContain('性別');
    expect(describedText).toContain('只用來決定大運順逆');
  });

  it('asks for the longitude when solar time is chosen for a city', async () => {
    const wrapper = mount(BirthForm);
    await fillBirth(wrapper, { place: '東京（日本）' });
    expect(wrapper.find('#birth-longitude').exists()).toBe(false);
    await chooseOption(wrapper, 'true_solar_time', 'on');

    // True solar time without longitude shows accessible error linked via aria-describedby
    await wrapper.find('form').trigger('submit');
    expect(wrapper.emitted('submit')).toBeUndefined();
    const lonInput = must(wrapper, '#birth-longitude');
    expect(lonInput.attributes('aria-invalid')).toBe('true');
    expect(must(wrapper, '#birth-longitude-error').text()).toContain('請填經度');
    expect(getDescribedByText(wrapper, lonInput.element)).toContain('請填經度');

    await lonInput.setValue('139.7');
    await wrapper.find('form').trigger('submit');
    expect(wrapper.emitted('submit')).toHaveLength(1);
    const payload = wrapper.emitted('submit')![0]![0] as BaziChartRequest;
    expect(payload.longitude).toBe(139.7);
    expect(payload.calendar_settings?.true_solar_time).toBe('on');
  });

  it('exposes shensha_set and tongzi_sha (US4 #11) and the US7 settings', async () => {
    const wrapper = mount(BirthForm);

    const details = wrapper.find('details');
    expect(details.exists()).toBe(true);

    // Deferred in Phase 7, required since T163 (owner approved 2026-12-23)
    expect(wrapper.find('#bazi-earth-growth').exists()).toBe(true);
    expect(wrapper.find('#bazi-yangren-method').exists()).toBe(true);

    await chooseOption(wrapper, 'shensha_set', 'extended');
    await must(wrapper, '#bazi-tongzi-sha').setValue('on');

    await fillBirth(wrapper);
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
    await fillBirth(wrapper, { date: '20240230', half: 'pm', time: '1200' });
    await wrapper.find('form').trigger('submit');
    expect(wrapper.emitted('submit')).toHaveLength(1);
    expect((wrapper.emitted('submit')![0]![0] as BaziChartRequest).gregorian_date).toEqual({
      year: 2024,
      month: 2,
      day: 30,
    });

    // DST gap 1979-07-01 00:30 Asia/Taipei and solar term boundary 2024-02-04 16:27 must pass through unmodified
    await fillBirth(wrapper, { date: '19790701', time: '0030', gender: 'female' });
    await wrapper.find('form').trigger('submit');
    expect(wrapper.emitted('submit')).toHaveLength(2);
    expect((wrapper.emitted('submit')![1]![0] as BaziChartRequest).time).toEqual({
      precision: 'minute',
      hour: 0,
      minute: 30,
    });

    await fillBirth(wrapper, { date: '20240204', time: '1627' });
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
          place: '請確認出生地',
        },
      },
    });

    // Programmatic labels exist for key controls
    must(wrapper, '#birth-date');
    expect(getControlByLabelText(wrapper, /生日/).id).toBe('birth-date');
    expect(getControlByLabelText(wrapper, /出生時間/).id).toBe('birth-time');
    expect(getControlByLabelText(wrapper, /出生地/).id).toBe('birth-place');
    await chooseOption(wrapper, 'true_solar_time', 'on');
    expect(getControlByLabelText(wrapper, /經度/).id).toBe('birth-longitude');
    expect(getControlByLabelText(wrapper, /換成太陽時間/).getAttribute('name')).toBe(
      'true_solar_time',
    );

    // External server field error is linked via aria-describedby
    const place = must(wrapper, '#birth-place');
    expect(place.attributes('aria-invalid')).toBe('true');
    expect(getDescribedByText(wrapper, place.element)).toContain('請確認出生地');

    // Empty submit flags missing required fields with aria-describedby
    await wrapper.find('form').trigger('submit');
    const dateInput = must(wrapper, '#birth-date');
    expect(dateInput.attributes('aria-invalid')).toBe('true');
    expect(getDescribedByText(wrapper, dateInput.element)).toContain(
      '請填寫生日，例如 19880425 或 77/4/25。',
    );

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
        const name = element.id || element.getAttribute('name')!;
        seen.add(name);
        // HTML: a control without its own `autocomplete` takes the one of its form.
        const effective =
          element.getAttribute('autocomplete') ?? element.form?.getAttribute('autocomplete');
        expect(effective, name).toBe('off');
      }
    }

    await chooseOption(wrapper, 'true_solar_time', 'on');
    expectAllOff();
    await wrapper.find('input[name="calendar"][value="lunar"]').setValue(true);
    // Changing the calendar withdraws the choice of a repeated time, so it was checked above.
    await must(wrapper, '#birth-time-unsure').setValue(true);
    expectAllOff();

    // Every field that holds birth data was on the form in one of the two states.
    expect([...seen]).toEqual(
      expect.arrayContaining([
        ...['calendar', 'birth-date', 'birth-leap-month', 'half'],
        ...['birth-time-unsure', 'birth-time', 'birth-shichen', 'occurrence', 'birth-place'],
        ...['birth-longitude', 'true_solar_time', 'gender'],
      ]),
    );
  });

  it('renders occurrence selector when ambiguousCandidates prop is provided and emits chosen occurrence', async () => {
    const wrapper = mount(BirthForm);
    await fillBirth(wrapper);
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

  it('shows exactly four field groups, in order, and nothing of the comparison options', () => {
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
    expect(squash(settings.find('summary').text())).toBe('想和其他網站對照？不用動，也能排盤');
    expect(isOpen(wrapper, 'pro-settings')).toBe(false);
    // Every control outside the four groups is inside the collapsed settings.
    const outside = wrapper
      .findAll('input, select')
      .filter(
        ({ element }) => !element.closest('[data-field-group]') && !element.closest(PRO_SETTINGS),
      );
    expect(outside).toHaveLength(0);
  });

  it('orders the form: four groups, submit button, comparison options, privacy (ui-easy-input §1)', () => {
    const wrapper = mount(BirthForm);
    const parts = wrapper
      .findAll('[data-field-group], button[type="submit"], [data-testid="pro-settings"], .privacy')
      .map(({ element }) => element.getAttribute('data-field-group') ?? element.className);
    expect(parts).toHaveLength(7);
    expect(parts.slice(0, 4)).toEqual(['birthday', 'time', 'place', 'gender']);
    expect(parts[4]).toContain('action');
    expect(parts[5]).toContain('pro-settings');
    expect(parts[6]).toContain('privacy');
  });

  it('offers 14 shichen choices in clock order', async () => {
    const wrapper = mount(BirthForm);
    await must(wrapper, '#birth-time-unsure').setValue(true);
    const choices = wrapper
      .findAll('#birth-shichen option')
      .filter((option) => option.attributes('value') !== '');
    expect(choices.map((option) => option.text())).toEqual([
      '完全不知道',
      '00:00–01:00（早子時）',
      '01:00–03:00（丑時）',
      '03:00–05:00（寅時）',
      '05:00–07:00（卯時）',
      '07:00–09:00（辰時）',
      '09:00–11:00（巳時）',
      '11:00–13:00（午時）',
      '13:00–15:00（未時）',
      '15:00–17:00（申時）',
      '17:00–19:00（酉時）',
      '19:00–21:00（戌時）',
      '21:00–23:00（亥時）',
      '23:00–24:00（晚子時）',
    ]);
  });

  it.each([
    ['1/1/1', '1912 年 1 月 1 日（民國 1 年）', 1912],
    ['85/1/1', '1996 年 1 月 1 日（民國 85 年）', 1996],
    ['189/1/1', '2100 年 1 月 1 日（民國 189 年）', 2100],
  ])('Minguo date %s: shows %s and submits that year (FR-076)', async (date, shown, year) => {
    const wrapper = mount(BirthForm);
    await fillBirth(wrapper, { date });
    expect(must(wrapper, '[data-testid="birth-date-read"]').text()).toContain(shown);
    // The typed text stays as it is.
    expect(valueOf(wrapper, '#birth-date')).toBe(date);
    await submitForm(wrapper);
    expect(payloads(wrapper)[0]?.gregorian_date).toEqual({ year, month: 1, day: 1 });
  });

  it.each(['190/1/1', '1900/1/1'])('no Minguo note for %s', async (date) => {
    const wrapper = mount(BirthForm);
    const read = () => must(wrapper, '[data-testid="birth-date-read"]').text();
    await must(wrapper, '#birth-date').setValue('85/1/1');
    expect(read()).toContain('民國');
    await must(wrapper, '#birth-date').setValue(date);
    expect(read()).toContain(`${date.split('/')[0]} 年 1 月 1 日`);
    expect(read()).not.toContain('民國');
  });

  it('reads full-width digits in the date and the longitude (QA16-008)', async () => {
    const wrapper = mount(BirthForm);
    await fillBirth(wrapper, { date: '１９８８／４／２５' });
    await chooseOption(wrapper, 'true_solar_time', 'on');
    await must(wrapper, '#birth-longitude').setValue('－１２０．６８');
    await wrapper.find('form').trigger('submit');
    const payload = wrapper.emitted('submit')![0]![0] as BaziChartRequest;
    expect(payload.gregorian_date).toEqual({ year: 1988, month: 4, day: 25 });
    expect(payload.longitude).toBe(-120.68);
  });

  it('recognises a full-width Minguo year (QA16-008)', async () => {
    const wrapper = mount(BirthForm);
    await must(wrapper, '#birth-date').setValue('７７/4/25');
    expect(must(wrapper, '[data-testid="birth-date-read"]').text()).toContain(
      '1988 年 4 月 25 日（民國 77 年）',
    );
  });

  it.each(['一九八八', '１９八八', '①⑨⑧⑧', '19²8'])('still rejects the year %s', async (year) => {
    const wrapper = mount(BirthForm);
    await fillBirth(wrapper, { date: `${year}/4/25` });
    await wrapper.find('form').trigger('submit');
    expect(wrapper.emitted('submit')).toBeUndefined();
    expect(must(wrapper, '#birth-date-error').text()).toBe(
      '請填寫生日，例如 19880425 或 77/4/25。',
    );
  });

  it('converts a Minguo year in a lunar date too, and marks it as lunar (FR-076)', async () => {
    const wrapper = mount(BirthForm);
    await must(wrapper, 'input[name="calendar"][value="lunar"]').setValue(true);
    await must(wrapper, '#birth-leap-month').setValue(true);
    await fillBirth(wrapper, { date: '76/6/1' });
    expect(must(wrapper, '[data-testid="birth-date-read"]').text()).toContain(
      '農曆 1987 年閏 6 月 1 日（民國 76 年）',
    );
    await submitForm(wrapper);
    expect(payloads(wrapper)[0]?.lunar_date).toEqual({
      year: 1987,
      month: 6,
      day: 1,
      is_leap_month: true,
    });
  });

  it('does not submit without a place, and says what to do', async () => {
    const wrapper = mount(BirthForm);
    await fillBirth(wrapper, { place: null });
    await wrapper.find('form').trigger('submit');
    expect(wrapper.emitted('submit')).toBeUndefined();
    const place = must(wrapper, '#birth-place');
    expect(place.attributes('aria-invalid')).toBe('true');
    expect(must(wrapper, '#birth-place-error').text()).toBe('請選擇出生地。');
    expect(getDescribedByText(wrapper, place.element)).toContain('請選擇出生地。');
  });

  it('submits the timezone and longitude of the chosen place, never its name (US9 #2)', async () => {
    const wrapper = mount(BirthForm);
    await fillBirth(wrapper, { place: null });
    await must(wrapper, '#birth-place').setValue('台中市');
    await wrapper.find('form').trigger('submit');
    const payload = wrapper.emitted('submit')![0]![0] as BaziChartRequest;
    expect(payload.timezone).toBe('Asia/Taipei');
    expect(payload.longitude).toBe(120.68);
    expect(JSON.stringify(payload)).not.toMatch(/台中|taichung/i);
  });

  describe('repeated local time', () => {
    const CHANGES: readonly [string, (wrapper: VueWrapper) => Promise<void>][] = [
      ['date', (wrapper) => must(wrapper, '#birth-date').setValue('19900516')],
      ['time', (wrapper) => must(wrapper, '#birth-time').setValue('1031')],
      ['half', (wrapper) => must(wrapper, 'input[name="half"][value="pm"]').setValue(true)],
      ['place', (wrapper) => pickPlace(wrapper, '台中市')],
      ['timezone', (wrapper) => pickPlace(wrapper, '紐約（美國）')],
    ];

    it.each(CHANGES)(
      'appears inside the time group and leaves after the %s changes',
      async (_, change) => {
        const wrapper = mount(BirthForm);
        await fillBirth(wrapper);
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
      await fillBirth(wrapper);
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
      await fillBirth(wrapper, { place: null });
      const place = must(wrapper, '#birth-place');
      await place.setValue('台中市');
      await wrapper.setProps({ ambiguousCandidates: REPEATED_TIME });
      await must(wrapper, 'input[name="occurrence"][value="first"]').setValue(true);
      await place.trigger('focus');
      await must(wrapper, '#birth-place-listbox [role="option"]').trigger('mousedown');
      await wrapper.find('form').trigger('submit');
      expect(wrapper.emitted('submit')![0]![0]).toMatchObject({ occurrence: 'first' });
    });

    it('rewriting the same values is not a change (T235; ui-easy-input §3)', async () => {
      const wrapper = mount(BirthForm);
      await fillBirth(wrapper);
      await submitForm(wrapper);
      await wrapper.setProps({ ambiguousCandidates: REPEATED_TIME });
      await must(wrapper, 'input[name="occurrence"][value="first"]').setValue(true);
      for (const text of ['1990/5', '79/5/15']) await must(wrapper, '#birth-date').setValue(text);
      for (const text of ['10', '10:30']) await must(wrapper, '#birth-time').setValue(text);
      expect(isChecked(wrapper, 'input[name="occurrence"][value="first"]')).toBe(true);
      await submitForm(wrapper);
      expect(payloads(wrapper)[1]).toMatchObject({
        occurrence: 'first',
        gregorian_date: { year: 1990, month: 5, day: 15 },
        time: { hour: 10, minute: 30 },
      });
    });

    it.each(CHANGES)(
      'forgets a choice kept after success once the %s changes (QA16-005)',
      async (_, change) => {
        const wrapper = mount(BirthForm);
        await fillBirth(wrapper);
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
    ['longitude', '#birth-longitude'],
    ['calendar_settings', option('year_boundary', 'lichun')],
    ['bazi_settings', '#bazi-hidden-stem-order'],
  ])('opens the options and moves focus when the backend rejects %s', async (field, selector) => {
    const wrapper = mount(BirthForm, { attachTo: document.body });
    try {
      // The year boundary question is hidden for this date, and shown again for the error.
      await fillBirth(wrapper, { date: '19880425' });
      expect(isOpen(wrapper, 'pro-settings')).toBe(false);
      await wrapper.setProps({ fieldErrors: { [field]: '請重新填寫。' } });
      await flushPromises();
      expect(isOpen(wrapper, 'pro-settings')).toBe(true);
      expect(isOpen(wrapper, 'expert-settings')).toBe(field === 'bazi_settings');
      expect(document.activeElement).toBe(must(wrapper, selector).element);
      expect(must(wrapper, '[data-testid="pro-settings"] [role="alert"]').text()).toBe(
        '請重新填寫。',
      );
    } finally {
      wrapper.unmount();
    }
  });

  it('keeps the settings collapsed when the error is in one of the four groups', async () => {
    const wrapper = mount(BirthForm);
    await wrapper.setProps({
      fieldErrors: { date: '請檢查出生年、月、日與時間。', place: '請選擇出生地。' },
    });
    await wrapper.vm.$nextTick();
    expect(must(wrapper, '#birth-date').attributes('aria-invalid')).toBe('true');
    expect(must(wrapper, '#birth-place').attributes('aria-invalid')).toBe('true');
    expect(wrapper.find(PRO_SETTINGS).exists()).toBe(true);
    expect(isOpen(wrapper, 'pro-settings')).toBe(false);
  });
});

describe('reading results (T235 / FR-076; US9 #4, #8; ui-easy-input §2-§4)', () => {
  const DATE = '[data-testid="birth-date-read"]';
  const TIME = '[data-testid="birth-time-read"]';
  const DATE_HINT = '年月日連著打就好，民國年也可以，例如 770425。';

  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  async function pause(wrapper: VueWrapper, milliseconds: number): Promise<void> {
    vi.advanceTimersByTime(milliseconds);
    await wrapper.vm.$nextTick();
  }

  function announced(wrapper: VueWrapper, group: string): string {
    return must(wrapper, `[data-field-group="${group}"] .sr-only[role="status"]`).text();
  }

  it('shows hints first, linked to the fields', () => {
    const wrapper = mount(BirthForm);
    expect(must(wrapper, DATE).text()).toBe(DATE_HINT);
    expect(must(wrapper, TIME).text()).toBe('直接打數字，630 就是 6:30；也可以打 1830。');
    for (const [field, read] of [
      ['#birth-date', DATE],
      ['#birth-time', TIME],
    ] as const) {
      expect(must(wrapper, field).attributes('aria-describedby')?.split(' ')).toContain(
        must(wrapper, read).attributes('id'),
      );
    }
    expect(must(wrapper, '#birth-date').attributes()).toMatchObject({
      type: 'text',
      inputmode: 'numeric',
      autocomplete: 'off',
    });
  });

  it('hides the check mark from assistive technology', async () => {
    const wrapper = mount(BirthForm);
    await fillBirth(wrapper, { date: '19880425' });
    for (const [read, text] of [
      [DATE, '✓ 1988 年 4 月 25 日'],
      [TIME, '✓ 上午 10:30'],
      ['[data-testid="place-summary"]', '✓ 台北市｜時差已自動處理'],
    ] as const) {
      expect(squash(must(wrapper, read).text())).toBe(squash(text));
      expect(must(wrapper, `${read} [aria-hidden="true"]`).text()).toBe('✓');
    }
  });

  it('waits one second before it shows 6 or 7 digits, and shows them on leaving', async () => {
    const wrapper = mount(BirthForm);
    const field = must(wrapper, '#birth-date');
    await field.setValue('200112');
    await pause(wrapper, 999);
    expect(must(wrapper, DATE).text()).toBe(DATE_HINT);
    await pause(wrapper, 1);
    expect(must(wrapper, DATE).text()).toContain('1931 年 1 月 12 日（民國 20 年）');

    await field.setValue('2001122');
    expect(must(wrapper, DATE).text()).toBe(DATE_HINT);
    await field.setValue('20011225');
    expect(must(wrapper, DATE).text()).toContain('2001 年 12 月 25 日');

    await field.setValue('770425');
    expect(must(wrapper, DATE).text()).toBe(DATE_HINT);
    await field.trigger('blur');
    expect(must(wrapper, DATE).text()).toContain('1988 年 4 月 25 日（民國 77 年）');
  });

  it('submits what 6 digits mean at once, and shows it at once', async () => {
    const wrapper = mount(BirthForm);
    await fillBirth(wrapper, { date: '770425' });
    expect(must(wrapper, DATE).text()).toBe(DATE_HINT);
    await submitForm(wrapper);
    expect(payloads(wrapper)[0]?.gregorian_date).toEqual({ year: 1988, month: 4, day: 25 });
    expect(must(wrapper, DATE).text()).toContain('1988 年 4 月 25 日（民國 77 年）');
  });

  it('announces a result once, one second after the last key (ui-easy-input §4)', async () => {
    const wrapper = mount(BirthForm);
    expect(announced(wrapper, 'birthday')).toBe('');
    for (const text of ['1988042', '19880425']) {
      await must(wrapper, '#birth-date').setValue(text);
      await pause(wrapper, 600);
      expect(announced(wrapper, 'birthday'), text).toBe('');
    }
    await pause(wrapper, 400);
    expect(announced(wrapper, 'birthday')).toBe('1988 年 4 月 25 日');

    await must(wrapper, '#birth-time').setValue('1830');
    expect(announced(wrapper, 'time')).toBe('');
    await pause(wrapper, 1000);
    expect(announced(wrapper, 'time')).toBe('晚上 6:30');
  });

  it('1830 selects PM by itself; 630 asks and is not submitted until answered (US9 #8)', async () => {
    const wrapper = mount(BirthForm);
    await fillBirth(wrapper, { half: null, time: '1830' });
    expect(isChecked(wrapper, 'input[name="half"][value="pm"]')).toBe(true);
    expect(must(wrapper, TIME).text()).toContain('晚上 6:30');

    await must(wrapper, '#birth-time').setValue('630');
    expect(isChecked(wrapper, 'input[name="half"][value="am"]')).toBe(false);
    expect(isChecked(wrapper, 'input[name="half"][value="pm"]')).toBe(false);
    expect(must(wrapper, TIME).text()).toBe('6:30，請選上午或下午。');
    await submitForm(wrapper);
    expect(payloads(wrapper)).toHaveLength(0);
    expect(must(wrapper, '#birth-time').attributes('aria-invalid')).toBe('true');

    await must(wrapper, 'input[name="half"][value="pm"]').setValue(true);
    await submitForm(wrapper);
    expect(payloads(wrapper)[0]?.time).toEqual({ precision: 'minute', hour: 18, minute: 30 });
  });

  it('PM first and then 0630 is 18:30; the other half of 1830 rewrites the text (US9 #8)', async () => {
    const wrapper = mount(BirthForm);
    await fillBirth(wrapper, { half: 'pm', time: '0630' });
    expect(must(wrapper, TIME).text()).toContain('晚上 6:30');
    await must(wrapper, '#birth-time').setValue('1830');
    await must(wrapper, 'input[name="half"][value="am"]').setValue(true);
    expect(valueOf(wrapper, '#birth-time')).toBe('6:30');
    await submitForm(wrapper);
    expect(payloads(wrapper)[0]?.time).toEqual({ precision: 'minute', hour: 6, minute: 30 });
  });

  it.each(['19881340', '1988/4', '民國1988年4月25日'])(
    'does not submit the unreadable date %s',
    async (date) => {
      const wrapper = mount(BirthForm);
      await fillBirth(wrapper, { date });
      await submitForm(wrapper);
      expect(payloads(wrapper)).toHaveLength(0);
      expect(must(wrapper, '#birth-date-error').text()).toBe(
        '請填寫生日，例如 19880425 或 77/4/25。',
      );
      expect(must(wrapper, DATE).text()).toBe('這個日期讀不懂，請檢查年、月、日。');
    },
  );
});
