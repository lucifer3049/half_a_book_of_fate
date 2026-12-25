/**
 * T237（ComparisonOptions）：「想和其他網站對照？」（FR-063、FR-073、FR-077；US7 #9；US9 #9、#10；
 * SC-026；contracts/ui-easy-input.md §6）。與 ExpertSettings.spec.ts 一起取代 AdvancedSettings.spec.ts。
 * T325（第二十輪；US9 #11；SC-032）：幾點幾分移到出生時間組，這裡只剩四題。
 *
 * 文案逐字抄自契約 §6.1、§6.2。以 BaziPage 掛載，後端是只記錄請求的替身：回應固定用 §18.1 的
 * fixture，與送出的出生資料無關，這裡只看何時送出、送出什麼。合成案例 1988-04-25、台中市
 * （代表經度 120.68）與東京（沒有代表值，139.7 為手填）。
 */
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import BaziPage from '../../src/pages/BaziPage.vue';
import {
  chooseOption,
  chooseTime,
  clickSummary,
  fillBirth,
  isChecked,
  isOpen,
  option,
  pickPlace,
  submitForm,
  valueOf,
  type BirthEntry,
} from './birth-form-support';
import { loadFixture, must, squash } from './us5-support';

type BaziChartRequest = components['schemas']['BaziChartRequest'];

const TAICHUNG: BirthEntry = { date: '19880425', time: '0630', place: '台中市' };
const TOKYO: BirthEntry = { ...TAICHUNG, place: '東京（日本）' };
const LONGITUDE = '#birth-longitude';
const NOTE = '[data-testid="solar-note"]';
const SUMMARY = '[data-testid="pro-settings"] > summary';
const RESET = '[data-testid="reset-settings"]';

let wrapper: VueWrapper;
let bodies: BaziChartRequest[];
/** 設為 true 時，請求停在載入中，由 `release` 放行。 */
let isHeld: boolean;
/** 設為 true 時，請求以網路錯誤結束。 */
let isOffline: boolean;
let release: () => Promise<void>;

beforeEach(() => {
  const pinia = createPinia();
  setActivePinia(pinia);
  bodies = [];
  isHeld = false;
  isOffline = false;
  const waiting: (() => void)[] = [];
  release = async () => {
    for (const respond of waiting.splice(0)) respond();
    await flushPromises();
  };
  vi.stubGlobal(
    'fetch',
    vi.fn<typeof fetch>(async (_url, init) => {
      bodies.push(JSON.parse(String(init?.body)) as BaziChartRequest);
      if (isHeld) await new Promise<void>((resolve) => waiting.push(resolve));
      if (isOffline) throw new TypeError('Failed to fetch');
      return new Response(JSON.stringify(loadFixture('bazi-18-1-default')), { status: 200 });
    }),
  );
  wrapper = mount(BaziPage, { global: { plugins: [pinia] }, attachTo: document.body });
});

afterEach(() => {
  wrapper.unmount();
  vi.unstubAllGlobals();
});

async function submitBirth(birth: BirthEntry): Promise<void> {
  await fillBirth(wrapper, birth);
  await submitForm(wrapper);
  await flushPromises();
}

async function choose(setting: string, value: string): Promise<void> {
  await chooseOption(wrapper, setting, value);
  await flushPromises();
}

function question(setting: string) {
  return must(wrapper, `fieldset[data-setting="${setting}"]`);
}

/** 只剩一行「不用選」時的文字；照常顯示選項時為 null。 */
function skipText(setting: string): string | null {
  const fieldset = question(setting);
  const isAsked = fieldset.findAll('input[type="radio"]').length > 0;
  const skip = fieldset.find('[data-testid="option-skip"]');
  expect(skip.exists(), `${setting}：選項與「不用選」恰有一種`).toBe(!isAsked);
  return skip.exists() ? squash(skip.text()) : null;
}

function note(): string {
  return must(wrapper, NOTE).text();
}

async function leaveLongitude(text: string): Promise<void> {
  const field = must(wrapper, LONGITUDE);
  (field.element as HTMLInputElement).focus();
  await field.setValue(text);
  (field.element as HTMLInputElement).blur();
  await flushPromises();
}

/** 在經度欄按 Enter；回傳有沒有攔下表單送出（jsdom 不會自己送出）。 */
async function pressEnterInLongitude(): Promise<boolean> {
  const event = new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true });
  must(wrapper, LONGITUDE).element.dispatchEvent(event);
  await flushPromises();
  return event.defaultPrevented;
}

function solarTimes(): unknown[] {
  return bodies.map((body) => body.calendar_settings?.true_solar_time);
}

describe('四題（契約 §6、§6.1）', () => {
  it('預設收合；標題、旁註與開頭文字', () => {
    expect(isOpen(wrapper, 'pro-settings')).toBe(false);
    expect(squash(must(wrapper, SUMMARY).text())).toBe('想和其他網站對照？不用動，也能排盤');
    expect(squash(must(wrapper, '[data-testid="pro-settings"]').text())).toContain(
      '不同網站排出來不一樣，多半是下面四題的選擇不同。看不懂就別動，已經選好預設的做法。排盤後改動，命盤會立刻重排。',
    );
  });

  it.each([
    {
      setting: 'true_solar_time',
      title: '出生時間要換成太陽時間嗎？',
      why: '手錶是同一個時區共用的時間，太陽時間則依出生地微調。在台灣通常差二十幾分鐘以內；1945年以前或夏令時間出生的人，可能差一小時以上。會改變四柱時，命盤上方會主動告訴你。',
      options: [
        ['off', '不換預設多數網站的做法；夏令時間會先扣掉'],
        ['on', '換成太陽時間時辰可能因此不同'],
      ],
    },
    {
      setting: 'late_zi_day',
      title: '晚上11點到12點出生，算哪一天？',
      why: '傳統的一天從晚上11點開始，所以有兩種算法。夏令時間期間出生的人要先減一小時再看，例如半夜0:30算晚上11:30。',
      options: [
        ['advance', '算隔天預設日柱用隔天的'],
        ['no_advance', '算當天日柱用當天的'],
      ],
    },
    {
      setting: 'year_boundary',
      title: '新的一年從哪天開始？',
      why: '只影響一、二月前後出生的人，年柱可能差一年；年柱不同時，大運的方向也會相反。',
      options: [
        ['lichun', '立春，約2月4日預設八字常見的算法'],
        ['lunar_new_year', '農曆正月初一和一般說的生肖年相同'],
      ],
    },
    {
      setting: 'shensha_set',
      title: '神煞要列多少？',
      why: '神煞是傳統的象徵標記，例如桃花、驛馬。只是多列或少列，不影響命盤其他部分。',
      options: [
        ['extended', '多列一些預設常用的，加上較少見的，例如學堂、德秀'],
        ['core', '只列常用的20種'],
      ],
    },
  ])('$title', async ({ setting, title, why, options }) => {
    await chooseTime(wrapper, '0030');
    const fieldset = question(setting);
    expect(squash(must(fieldset, 'legend').text())).toBe(title);
    expect(squash(fieldset.text())).toContain(why);
    const radios = fieldset.findAll('input[type="radio"]');
    expect(
      radios.map((radio) => [
        radio.attributes('value'),
        squash(radio.element.closest('label')?.textContent ?? ''),
      ]),
    ).toEqual(options);
    // 第一個是預設，先選好。
    expect(radios.map((radio) => (radio.element as HTMLInputElement).checked)).toEqual([
      true,
      false,
    ]);
  });

  it('改選之後，「預設」仍標在原來的選項（CODE17-001）', async () => {
    await choose('year_boundary', 'lunar_new_year');
    const labels = question('year_boundary').findAll('label.option');
    expect(labels.map((label) => label.text().includes('預設'))).toEqual([true, false]);
  });

  it('四題的次序', () => {
    expect(
      wrapper.findAll('fieldset[data-setting]').map((item) => item.attributes('data-setting')),
    ).toEqual(['true_solar_time', 'late_zi_day', 'year_boundary', 'shensha_set']);
  });

  it('流派細項之外只有四題的欄位，沒有時間欄位（US9 #11）', async () => {
    // 填了幾點幾分，四題的選項才都在畫面上。
    await chooseTime(wrapper, '0030');
    const controls = must(wrapper, '[data-testid="pro-settings"]')
      .findAll('input, select')
      .filter(({ element }) => !element.closest('[data-testid="expert-settings"]'));
    const names = controls.map(({ element }) => element.getAttribute('name') ?? element.id);
    expect([...new Set(names)]).toEqual([
      'true_solar_time',
      'late_zi_day',
      'year_boundary',
      'shensha_set',
    ]);
  });

  it('改動神煞集合：排盤後立刻重排，只送一次', async () => {
    await submitBirth(TAICHUNG);
    await choose('shensha_set', 'core');
    expect(bodies).toHaveLength(2);
    expect(bodies[1]?.bazi_settings?.shensha_set).toBe('core');
  });
});

describe('太陽時間需要幾點幾分（契約 §6.1）', () => {
  const NEEDS_TIME = '要先在「出生時間」填好幾點幾分，才能換成太陽時間。';

  it('只有時辰時只說明；填了幾點幾分才能選', async () => {
    expect(skipText('true_solar_time')).toBe(NEEDS_TIME);
    await fillBirth(wrapper, { ...TAICHUNG, time: null });
    await must(wrapper, '#birth-hour').setValue('mao');
    expect(skipText('true_solar_time')).toBe(NEEDS_TIME);
    expect(question('true_solar_time').findAll('input')).toHaveLength(0);
    await chooseTime(wrapper, '0630');
    expect(skipText('true_solar_time')).toBeNull();
    expect(question('true_solar_time').findAll('input[type="radio"]')).toHaveLength(2);
  });

  it('換算之後改選時辰：選項還在，並說明要先填', async () => {
    await submitBirth(TAICHUNG);
    await choose('true_solar_time', 'on');
    expect(note()).toBe('');
    await must(wrapper, '#birth-hour').setValue('chen');
    expect(skipText('true_solar_time')).toBeNull();
    expect(note()).toBe(NEEDS_TIME);
    await choose('true_solar_time', 'off');
    expect(note()).toBe('');
  });

  it('改選時辰後用不到經度：空白也照常送出，無效的仍要改正（CODE17-013）', async () => {
    await fillBirth(wrapper, TOKYO);
    await choose('true_solar_time', 'on');
    await must(wrapper, '#birth-hour').setValue('chen');
    await must(wrapper, LONGITUDE).setValue('abc');
    await submitForm(wrapper);
    expect(must(wrapper, '#birth-longitude-error').text()).toBe('請輸入有效的數值經度。');
    await must(wrapper, LONGITUDE).setValue('');
    await submitForm(wrapper);
    await flushPromises();
    expect(wrapper.find('#birth-longitude-error').exists()).toBe(false);
    expect(bodies).toHaveLength(1);
    expect(bodies[0]).toMatchObject({ time: { precision: 'shichen', branch: 4 }, longitude: null });
  });
});

it('有命盤時展開或收起出生時間組的幾點幾分：不送出請求（契約 §3；SC-032）', async () => {
  await submitBirth(TAICHUNG);
  for (const isShown of [true, false]) {
    await clickSummary(wrapper, 'exact-clock');
    expect(isOpen(wrapper, 'exact-clock')).toBe(isShown);
  }
  expect(bodies).toHaveLength(1);
});

describe('「這題不用選」（契約 §6.2）', () => {
  const LATE_ZI_SKIP = '你不是這個時段出生，這題不用選。';

  it('還沒填出生資料：兩題都照常顯示', () => {
    expect(skipText('late_zi_day')).toBeNull();
    expect(skipText('year_boundary')).toBeNull();
  });

  it('國曆 4 月、上午 6:30：兩題都不用選（US9 #9）', async () => {
    await fillBirth(wrapper, TAICHUNG);
    expect(skipText('late_zi_day')).toBe(LATE_ZI_SKIP);
    expect(skipText('year_boundary')).toBe('你是國曆4月出生，這題不用選。');
    expect(question('late_zi_day').text()).not.toContain('傳統的一天');
  });

  it('農曆寫農曆月份；農曆 11 月照常顯示', async () => {
    await must(wrapper, 'input[name="calendar"][value="lunar"]').setValue(true);
    await fillBirth(wrapper, { ...TAICHUNG, date: '1988/10/5' });
    expect(skipText('year_boundary')).toBe('你是農曆10月出生，這題不用選。');
    await must(wrapper, '#birth-date').setValue('1988/11/5');
    expect(skipText('year_boundary')).toBeNull();
  });

  it('半夜 0:30：晚上 11 點那題恢復選項', async () => {
    await fillBirth(wrapper, TAICHUNG);
    expect(skipText('late_zi_day')).toBe(LATE_ZI_SKIP);
    await chooseTime(wrapper, '0030');
    expect(skipText('late_zi_day')).toBeNull();
  });

  it('改選時辰：寅時不用選，丑時照常顯示', async () => {
    await fillBirth(wrapper, { ...TAICHUNG, time: null });
    expect(skipText('late_zi_day')).toBeNull();
    await must(wrapper, '#birth-hour').setValue('yin');
    expect(skipText('late_zi_day')).toBe(LATE_ZI_SKIP);
    await must(wrapper, '#birth-hour').setValue('chou');
    expect(skipText('late_zi_day')).toBeNull();
  });

  it('選了換成太陽時間，還沒生效也算：晚上 11 點那題照常顯示', async () => {
    await fillBirth(wrapper, TAICHUNG);
    expect(skipText('late_zi_day')).toBe(LATE_ZI_SKIP);
    await choose('true_solar_time', 'on');
    expect(skipText('late_zi_day')).toBeNull();
    expect(skipText('year_boundary')).not.toBeNull();
  });

  it('已改離預設的題目照常顯示，改回預設才收起', async () => {
    await choose('year_boundary', 'lunar_new_year');
    await choose('late_zi_day', 'no_advance');
    await fillBirth(wrapper, TAICHUNG);
    expect(skipText('year_boundary')).toBeNull();
    expect(skipText('late_zi_day')).toBeNull();
    await choose('year_boundary', 'lichun');
    expect(skipText('year_boundary')).toBe('你是國曆4月出生，這題不用選。');
  });

  it('正在用鍵盤選的題目不會在改回預設時消失；離開後才收起', async () => {
    await choose('year_boundary', 'lunar_new_year');
    await fillBirth(wrapper, TAICHUNG);
    const radio = must(wrapper, option('year_boundary', 'lichun'));
    (radio.element as HTMLInputElement).focus();
    await radio.setValue(true);
    expect(skipText('year_boundary')).toBeNull();
    expect(document.activeElement).toBe(radio.element);
    must(wrapper, option('shensha_set', 'core'));
    (must(wrapper, option('shensha_set', 'core')).element as HTMLInputElement).focus();
    await flushPromises();
    expect(skipText('year_boundary')).not.toBeNull();
  });

  it('畫面上的命盤是一月出生，表單改成四月：仍照常顯示，因為改動會套用到那張命盤', async () => {
    await submitBirth({ ...TAICHUNG, date: '19880125', time: '2330' });
    expect(skipText('year_boundary')).toBeNull();
    await fillBirth(wrapper, TAICHUNG);
    expect(skipText('year_boundary')).toBeNull();
    expect(skipText('late_zi_day')).toBeNull();
    await submitForm(wrapper);
    await flushPromises();
    expect(skipText('year_boundary')).not.toBeNull();
    expect(skipText('late_zi_day')).not.toBeNull();
  });

  it('只影響顯示：送出的設定與沒有收起時相同', async () => {
    await submitBirth(TAICHUNG);
    expect(skipText('year_boundary')).not.toBeNull();
    expect(bodies[0]?.calendar_settings).toEqual({
      year_boundary: null,
      late_zi_day: null,
      late_zi_hour_stem_basis: null,
      true_solar_time: 'off',
      lunar_table_basis: null,
    });
  });
});

describe('經度欄（契約 §6.1）', () => {
  it('沒選太陽時間而且是代表值：不顯示', async () => {
    await fillBirth(wrapper, TAICHUNG);
    must(wrapper, option('true_solar_time', 'off'));
    expect(wrapper.find(LONGITUDE).exists()).toBe(false);
  });

  it('選了太陽時間：帶入縣市的代表值並說明可改', async () => {
    await fillBirth(wrapper, TAICHUNG);
    await choose('true_solar_time', 'on');
    expect(valueOf(wrapper, LONGITUDE)).toBe('120.68');
    const text = squash(question('true_solar_time').text());
    expect(text).toContain('出生地的經度');
    expect(text).toContain('已帶入台中市的代表值，知道更準的可以改。');
    expect(text).toContain('東經為正、西經為負。');
  });

  it('城市沒有代表值：說明要自己填', async () => {
    await fillBirth(wrapper, TOKYO);
    await choose('true_solar_time', 'on');
    expect(valueOf(wrapper, LONGITUDE)).toBe('');
    expect(squash(question('true_solar_time').text())).toContain(
      '這個城市沒有代表值，請填經度，例如台北是121.5。',
    );
  });

  it('改過的經度在選回「不換」後仍看得到；改回代表值並離開才收起', async () => {
    await fillBirth(wrapper, TAICHUNG);
    await choose('true_solar_time', 'on');
    await must(wrapper, LONGITUDE).setValue('120.9');
    await choose('true_solar_time', 'off');
    const field = must(wrapper, LONGITUDE);
    (field.element as HTMLInputElement).focus();
    await field.setValue('120.68');
    expect(document.activeElement).toBe(must(wrapper, LONGITUDE).element);
    (field.element as HTMLInputElement).blur();
    await flushPromises();
    expect(wrapper.find(LONGITUDE).exists()).toBe(false);
  });
});

describe('選「換成太陽時間」時何時送出（契約 §6.1；FR-063、FR-077）', () => {
  it('還沒有命盤：只記下選擇；按「排出八字」時一起生效', async () => {
    await fillBirth(wrapper, TAICHUNG);
    await choose('true_solar_time', 'on');
    expect(isChecked(wrapper, option('true_solar_time', 'on'))).toBe(true);
    expect(bodies).toHaveLength(0);
    await submitForm(wrapper);
    await flushPromises();
    expect(bodies).toHaveLength(1);
    expect(bodies[0]).toMatchObject({ longitude: 120.68 });
    expect(solarTimes()).toEqual(['on']);
    expect(note()).toBe('');
  });

  it('第一次排盤還在載入：不送出；載入完成後說明何時生效', async () => {
    isHeld = true;
    await submitBirth(TAICHUNG);
    await choose('true_solar_time', 'on');
    expect(note()).toBe('');
    isHeld = false;
    await release();
    expect(solarTimes()).toEqual(['off']);
    expect(note()).toBe('按「排出八字」後換算。');
    await submitForm(wrapper);
    await flushPromises();
    expect(solarTimes()).toEqual(['off', 'on']);
    expect(note()).toBe('');
  });

  it('載入期間選了而沒有經度：按「排出八字」時在經度欄顯示錯誤，不送出', async () => {
    isHeld = true;
    await submitBirth(TOKYO);
    await choose('true_solar_time', 'on');
    isHeld = false;
    await release();
    expect(note()).toBe('按「排出八字」後換算。');
    await submitForm(wrapper);
    await flushPromises();
    expect(bodies).toHaveLength(1);
    expect(must(wrapper, '#birth-longitude-error').text()).toContain('請填經度');
    expect(document.activeElement?.id).toBe('birth-longitude');
    must(wrapper, '.chart-view');
  });

  it('有命盤、資料相同、有經度：併入表單的經度，送出一次', async () => {
    await submitBirth(TAICHUNG);
    await choose('true_solar_time', 'on');
    expect(bodies).toHaveLength(2);
    expect(bodies[1]).toEqual({
      ...bodies[0],
      ...{ calendar_settings: { ...bodies[0]!.calendar_settings, true_solar_time: 'on' } },
    });
    expect(note()).toBe('');
  });

  it('資料相同時，改過而沒送出的經度也一起送出', async () => {
    await submitBirth(TAICHUNG);
    // 同一時區的另一個縣市：除了經度，送出的出生資料相同。
    await pickPlace(wrapper, '高雄市');
    await choose('true_solar_time', 'on');
    expect(bodies).toHaveLength(2);
    expect(bodies[1]).toMatchObject({ longitude: 120.31, timezone: 'Asia/Taipei' });
  });

  describe('有命盤、沒有經度：等待經度', () => {
    beforeEach(async () => {
      await submitBirth(TOKYO);
      await choose('true_solar_time', 'on');
    });

    it('不送出，命盤還在，焦點移到經度欄', () => {
      expect(bodies).toHaveLength(1);
      must(wrapper, '.chart-view');
      expect(document.activeElement?.id).toBe('birth-longitude');
      expect(note()).toBe('填好經度後就會換算。');
      expect(squash(must(wrapper, SUMMARY).text())).toContain('不用動，也能排盤');
    });

    it('填好後離開欄位：送出一次', async () => {
      await must(wrapper, LONGITUDE).setValue('139.7');
      expect(bodies).toHaveLength(1);
      (must(wrapper, LONGITUDE).element as HTMLInputElement).blur();
      await flushPromises();
      expect(bodies).toHaveLength(2);
      expect(bodies[1]).toMatchObject({ timezone: 'Asia/Tokyo', longitude: 139.7 });
      expect(solarTimes()).toEqual(['off', 'on']);
      expect(squash(must(wrapper, SUMMARY).text())).toContain('已改1項');
    });

    it('按 Enter：送出一次，不另外送出表單；之後離開欄位也不再送', async () => {
      const field = must(wrapper, LONGITUDE);
      await field.setValue('139.7');
      const event = new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true });
      field.element.dispatchEvent(event);
      await flushPromises();
      expect(event.defaultPrevented).toBe(true);
      expect(bodies).toHaveLength(2);
      (field.element as HTMLInputElement).blur();
      await flushPromises();
      expect(bodies).toHaveLength(2);
    });

    it('換算還在進行時再按 Enter：不送出表單；改了經度才由表單送出（CODE17-011）', async () => {
      await must(wrapper, LONGITUDE).setValue('139.7');
      isHeld = true;
      expect(await pressEnterInLongitude()).toBe(true);
      expect(await pressEnterInLongitude()).toBe(true);
      expect(bodies).toHaveLength(2);

      await must(wrapper, LONGITUDE).setValue('139.8');
      expect(await pressEnterInLongitude()).toBe(false);
      isHeld = false;
      await release();
    });

    it.each(['', '東京', '一百三十九'])('經度是「%s」就離開：不送出，繼續等待', async (text) => {
      const field = must(wrapper, LONGITUDE);
      await field.setValue(text);
      (field.element as HTMLInputElement).blur();
      await flushPromises();
      expect(bodies).toHaveLength(1);
      expect(note()).toBe('填好經度後就會換算。');
    });

    it('打到一半切換視窗：焦點還在欄位，不換算；填完離開才送出一次（CODE17-002）', async () => {
      const field = must(wrapper, LONGITUDE);
      await field.setValue('13');
      expect(document.activeElement).toBe(field.element);
      field.element.dispatchEvent(new FocusEvent('blur'));
      await flushPromises();
      expect(bodies).toHaveLength(1);
      expect(note()).toBe('填好經度後就會換算。');

      await leaveLongitude('139.7');
      expect(bodies).toHaveLength(2);
      expect(bodies[1]).toMatchObject({ longitude: 139.7 });
    });

    it.each(['1397', '-181', '180.01', 'abc', '0x79', '1e2', '1.2.3', '+-5', '.'])(
      '經度「%s」無效就離開：在欄位說明，不送出，命盤還在（CODE17-004、QA-005、QA-006）',
      async (text) => {
        await leaveLongitude(text);
        expect(bodies).toHaveLength(1);
        expect(must(wrapper, '#birth-longitude-error').text()).toBe('請輸入有效的數值經度。');
        expect(note()).toBe('填好經度後就會換算。');
        must(wrapper, '.chart-view');

        await leaveLongitude('139.7');
        expect(wrapper.find('#birth-longitude-error').exists()).toBe(false);
        expect(bodies).toHaveLength(2);
      },
    );

    it('經度超出範圍時按 Enter：由表單說明錯誤，不送出（CODE17-004）', async () => {
      await must(wrapper, LONGITUDE).setValue('1397');
      expect(await pressEnterInLongitude()).toBe(false);
      await submitForm(wrapper);
      await flushPromises();
      expect(bodies).toHaveLength(1);
      expect(must(wrapper, '#birth-longitude-error').text()).toBe('請輸入有效的數值經度。');
      must(wrapper, '.chart-view');
    });

    it.each([
      ['１３９．７', 139.7],
      ['+139.7', 139.7],
      ['－７４', -74],
      ['139.', 139],
    ])('經度「%s」是十進位數字：照常換算（QA-006）', async (text, value) => {
      await leaveLongitude(text);
      expect(bodies).toHaveLength(2);
      expect(bodies[1]).toMatchObject({ longitude: value });
    });

    it.each([180, -180])('經度 %i 在範圍內：照常換算（CODE17-004）', async (value) => {
      await leaveLongitude(String(value));
      expect(bodies).toHaveLength(2);
      expect(bodies[1]).toMatchObject({ longitude: value });
    });

    it('等待期間重排失敗：不承諾換算；填好按一次 Enter 就由表單送出（CODE17-005）', async () => {
      isOffline = true;
      await choose('shensha_set', 'core');
      expect(bodies).toHaveLength(2);
      expect(wrapper.find('.chart-view').exists()).toBe(false);
      expect(note()).toBe('按「排出八字」後換算。');

      isOffline = false;
      await must(wrapper, LONGITUDE).setValue('139.7');
      expect(await pressEnterInLongitude()).toBe(false);
      await submitForm(wrapper);
      await flushPromises();
      expect(bodies).toHaveLength(3);
      expect(bodies[2]).toMatchObject({ longitude: 139.7 });
      expect(solarTimes()).toEqual(['off', 'off', 'on']);
      expect(note()).toBe('');
    });

    it('重排失敗期間已填好經度，之後命盤回來：指引按「排出八字」（CODE17-005）', async () => {
      isOffline = true;
      await choose('shensha_set', 'core');
      await leaveLongitude('139.7');
      isOffline = false;
      await choose('shensha_set', 'extended');
      must(wrapper, '.chart-view');
      expect(solarTimes()).toEqual(['off', 'off', 'off']);
      expect(note()).toBe('按「排出八字」後換算。');
    });

    it('焦點移到「排出八字」：不先單獨換算，由表單送出一次', async () => {
      await must(wrapper, LONGITUDE).setValue('139.7');
      (must(wrapper, 'button[type="submit"]').element as HTMLButtonElement).focus();
      await flushPromises();
      expect(bodies).toHaveLength(1);
      await submitForm(wrapper);
      await flushPromises();
      expect(bodies).toHaveLength(2);
      expect(bodies[1]).toMatchObject({ longitude: 139.7 });
      expect(solarTimes()).toEqual(['off', 'on']);
    });

    it('沒有經度就按「排出八字」：在經度欄顯示錯誤，命盤不變', async () => {
      await submitForm(wrapper);
      await flushPromises();
      expect(bodies).toHaveLength(1);
      expect(must(wrapper, '#birth-longitude-error').text()).toContain('請填經度');
      must(wrapper, '.chart-view');
    });

    it('「請填經度」在填了經度或改選「不換」之後就消失', async () => {
      await submitForm(wrapper);
      must(wrapper, '#birth-longitude-error');
      await must(wrapper, LONGITUDE).setValue('1');
      expect(wrapper.find('#birth-longitude-error').exists()).toBe(false);

      await must(wrapper, LONGITUDE).setValue('');
      await submitForm(wrapper);
      must(wrapper, '#birth-longitude-error');
      await chooseClockTime();
      expect(wrapper.find(LONGITUDE).exists()).toBe(false);
      expect(bodies).toHaveLength(1);
    });

    it('等待期間改其他設定：仍以「不換」送出，這一題不算已改動', async () => {
      await choose('shensha_set', 'core');
      expect(solarTimes()).toEqual(['off', 'off']);
      expect(squash(must(wrapper, SUMMARY).text())).toContain('已改1項');
      expect(isChecked(wrapper, option('true_solar_time', 'on'))).toBe(true);
    });

    async function chooseClockTime(): Promise<void> {
      const radio = must(wrapper, option('true_solar_time', 'off'));
      (radio.element as HTMLInputElement).focus();
      await radio.setValue(true);
      await flushPromises();
    }

    it('改選「不換」：取消等待，不送出，經度欄收起', async () => {
      await chooseClockTime();
      expect(note()).toBe('');
      expect(wrapper.find(LONGITUDE).exists()).toBe(false);
      expect(bodies).toHaveLength(1);
    });

    it('填好經度後直接改選「不換」：不先換算，也不送出', async () => {
      await must(wrapper, LONGITUDE).setValue('139.7');
      await chooseClockTime();
      expect(note()).toBe('');
      expect(bodies).toHaveLength(1);
    });

    it('按「全部改回預設」：取消等待，只送出一次', async () => {
      await choose('shensha_set', 'core');
      await must(wrapper, RESET).trigger('click');
      await flushPromises();
      expect(bodies).toHaveLength(3);
      expect(solarTimes()).toEqual(['off', 'off', 'off']);
      expect(isChecked(wrapper, option('true_solar_time', 'off'))).toBe(true);
      expect(note()).toBe('');
    });

    it('等待期間改了生日：填好經度也不送出，改為指引按「排出八字」', async () => {
      await must(wrapper, '#birth-date').setValue('19880426');
      expect(note()).toBe('出生資料已修改，請按「排出八字」。');
      const field = must(wrapper, LONGITUDE);
      await field.setValue('139.7');
      (field.element as HTMLInputElement).blur();
      await flushPromises();
      expect(bodies).toHaveLength(1);
    });

    it('改了生日時填好經度，再把生日改回來：指引按「排出八字」（QA-005）', async () => {
      await must(wrapper, '#birth-date').setValue('19880426');
      await leaveLongitude('139.7');
      await must(wrapper, '#birth-date').setValue('19880425');
      expect(bodies).toHaveLength(1);
      expect(note()).toBe('按「排出八字」後換算。');
    });
  });

  it('有命盤、資料不同：不送出、不併入；下次送出時生效', async () => {
    await submitBirth(TAICHUNG);
    await must(wrapper, '#birth-date').setValue('19880426');
    await choose('true_solar_time', 'on');
    expect(bodies).toHaveLength(1);
    expect(note()).toBe('出生資料已修改，請按「排出八字」。');

    await choose('shensha_set', 'core');
    expect(bodies[1]?.gregorian_date?.day).toBe(25);
    expect(solarTimes()).toEqual(['off', 'off']);

    await submitForm(wrapper);
    await flushPromises();
    expect(bodies[2]?.gregorian_date?.day).toBe(26);
    expect(solarTimes()).toEqual(['off', 'off', 'on']);
    expect(note()).toBe('');
  });

  it('只改寫法而值相同，不算資料不同', async () => {
    await submitBirth(TAICHUNG);
    await must(wrapper, '#birth-date').setValue('77/4/25');
    for (const time of ['0730', '0630']) await chooseTime(wrapper, time);
    await choose('true_solar_time', 'on');
    expect(bodies).toHaveLength(2);
    expect(solarTimes()).toEqual(['off', 'on']);
  });

  it('已採用後把經度清空：不立即送出；按「排出八字」時要求填', async () => {
    await submitBirth(TAICHUNG);
    await choose('true_solar_time', 'on');
    const field = must(wrapper, LONGITUDE);
    await field.setValue('');
    (field.element as HTMLInputElement).blur();
    await flushPromises();
    expect(bodies).toHaveLength(2);
    await submitForm(wrapper);
    expect(bodies).toHaveLength(2);
    expect(must(wrapper, '#birth-longitude-error').text()).toContain('請填經度');
  });

  describe('已採用後修改經度（CODE17-003）', () => {
    const MODIFIED = '經度已修改，請按「排出八字」。';

    beforeEach(async () => {
      await submitBirth(TAICHUNG);
      await choose('true_solar_time', 'on');
    });

    it('不送出，附註要按「排出八字」；送出後附註消失', async () => {
      expect(note()).toBe('');
      await leaveLongitude('121');
      expect(bodies).toHaveLength(2);
      expect(note()).toBe(MODIFIED);

      await choose('shensha_set', 'core');
      expect(bodies[2]).toMatchObject({ longitude: 120.68 });
      expect(note()).toBe(MODIFIED);

      await submitForm(wrapper);
      await flushPromises();
      expect(bodies[3]).toMatchObject({ longitude: 121 });
      expect(note()).toBe('');
    });

    it('改回上次送出的值（寫法不同也算相同）：附註消失', async () => {
      await leaveLongitude('121');
      expect(note()).toBe(MODIFIED);
      await leaveLongitude('120.680');
      expect(note()).toBe('');
    });

    it('改選「不換」後經度不影響命盤：沒有附註', async () => {
      await leaveLongitude('121');
      expect(note()).toBe(MODIFIED);
      await choose('true_solar_time', 'off');
      expect(note()).toBe('');
    });

    it('改成無效的經度：只顯示欄位錯誤，不要求按「排出八字」', async () => {
      await leaveLongitude('121');
      expect(note()).toBe(MODIFIED);
      await leaveLongitude('1397');
      expect(must(wrapper, '#birth-longitude-error').text()).toBe('請輸入有效的數值經度。');
      expect(note()).toBe('');
      expect(bodies).toHaveLength(2);
    });
  });

  it('已採用後改回「不換」：送出一次', async () => {
    await submitBirth(TAICHUNG);
    await choose('true_solar_time', 'on');
    await choose('true_solar_time', 'off');
    expect(solarTimes()).toEqual(['off', 'on', 'off']);
  });
});

describe('改動項數與全部改回預設（契約 §6、§6.4；US9 #10）', () => {
  it('計入四題、流派細項與太陽時間，不含經度；改回預設就不算', async () => {
    await submitBirth(TAICHUNG);
    expect(wrapper.find(RESET).exists()).toBe(false);
    await choose('shensha_set', 'core');
    await must(wrapper, '#bazi-hidden-stem-order').setValue('book');
    await choose('true_solar_time', 'on');
    await must(wrapper, LONGITUDE).setValue('120.9');
    expect(squash(must(wrapper, SUMMARY).text())).toBe('想和其他網站對照？已改3項');
    await must(wrapper, '#bazi-hidden-stem-order').setValue('software');
    expect(squash(must(wrapper, SUMMARY).text())).toBe('想和其他網站對照？已改2項');
  });

  it('只送出一次請求；設定回到預設、經度不變，焦點移到標題', async () => {
    await submitBirth(TAICHUNG);
    await choose('true_solar_time', 'on');
    await choose('shensha_set', 'core');
    await must(wrapper, '#bazi-hidden-stem-order').setValue('book');
    await flushPromises();
    expect(bodies).toHaveLength(4);

    const summary = must(wrapper, SUMMARY).element as HTMLElement;
    summary.tabIndex = 0; // jsdom 不把 summary 視為可聚焦，瀏覽器可以。
    expect(must(wrapper, RESET).text()).toBe('全部改回預設');
    (must(wrapper, RESET).element as HTMLButtonElement).focus();
    await must(wrapper, RESET).trigger('click');
    await flushPromises();
    expect(bodies).toHaveLength(5);
    expect(bodies[4]).toEqual(bodies[0]);
    expect(isChecked(wrapper, option('true_solar_time', 'off'))).toBe(true);
    expect(isChecked(wrapper, option('shensha_set', 'extended'))).toBe(true);
    expect(valueOf(wrapper, '#bazi-hidden-stem-order')).toBe('software');
    expect(squash(must(wrapper, SUMMARY).text())).toBe('想和其他網站對照？不用動，也能排盤');
    expect(wrapper.find(RESET).exists()).toBe(false);
    expect(document.activeElement).toBe(summary);
  });
});
