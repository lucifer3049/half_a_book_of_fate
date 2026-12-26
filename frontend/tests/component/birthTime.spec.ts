/**
 * T248（birthTime）：以一個時辰選單填出生時間，幾點幾分選填（FR-056、FR-076；SC-025；US4 #5、
 * US9 #8；contracts/ui-easy-input.md §3）。
 * T325（第二十輪）：幾點幾分是同一組內、選單下方預設收合的一行（US9 #1、#8、#11）。
 * T339（第二十一輪）：那一行收合時，標題旁寫已填的時刻（US9 #12）。
 *
 * 透過表單操作，比對畫面文字與送出的值。選項與整點的對應逐列抄自契約 §3，不由受測程式產生。
 */
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import BirthForm from '../../src/components/bazi/BirthForm.vue';
import {
  chooseOption,
  clickSummary,
  fillBirth,
  isOpen,
  submitForm,
  valueOf,
} from './birth-form-support';
import { expectBefore, must, squash } from './us5-support';

type BaziChartRequest = components['schemas']['BaziChartRequest'];

const MENU = '#birth-hour';
const EXACT = '#birth-time';
const LONGITUDE = '#birth-longitude';

const EARLY_ZI = '半夜 12–1 點（早子時）';
const MAO = '上午 5–7 點（卯時）';
const YOU = '下午 5–7 點（酉時）';
const LATE_ZI = '晚上 11–12 點（晚子時）';

/** 選項文字、送出的 branch 與 zi_part、屬於它的整點。 */
const SHICHEN = [
  [EARLY_ZI, 0, 'early', [0]],
  ['凌晨 1–3 點（丑時）', 1, null, [1, 2]],
  ['凌晨 3–5 點（寅時）', 2, null, [3, 4]],
  [MAO, 3, null, [5, 6]],
  ['上午 7–9 點（辰時）', 4, null, [7, 8]],
  ['上午 9–11 點（巳時）', 5, null, [9, 10]],
  ['中午 11–1 點（午時）', 6, null, [11, 12]],
  ['下午 1–3 點（未時）', 7, null, [13, 14]],
  ['下午 3–5 點（申時）', 8, null, [15, 16]],
  [YOU, 9, null, [17, 18]],
  ['晚上 7–9 點（戌時）', 10, null, [19, 20]],
  ['晚上 9–11 點（亥時）', 11, null, [21, 22]],
  [LATE_ZI, 0, 'late', [23]],
] as const;

const HOURS = SHICHEN.flatMap(([label, , , hours]) => hours.map((hour) => [hour, label] as const));

const NOTES: Readonly<Record<string, string>> = {
  [EARLY_ZI]: '這是生日當天剛開始的時候。',
  [LATE_ZI]: '這是生日當天快結束的時候。',
};

let wrapper: VueWrapper;

beforeEach(async () => {
  setActivePinia(createPinia());
  // 掛在頁面上，焦點才會移動。
  wrapper = mount(BirthForm, { attachTo: document.body });
  await fillBirth(wrapper, { time: null });
});

afterEach(() => {
  wrapper.unmount();
});

/** 依畫面上的文字選，與使用者相同。 */
async function choose(label: string): Promise<void> {
  const option = wrapper.findAll(`${MENU} option`).find((item) => item.text() === label);
  expect(option, `選單應有「${label}」`).toBeDefined();
  await must(wrapper, MENU).setValue(option!.attributes('value'));
}

function chosen(): string | undefined {
  const { selectedOptions } = must(wrapper, MENU).element as HTMLSelectElement;
  return selectedOptions[0]?.text.trim();
}

/** 欄位以 `aria-describedby` 指向的說明與錯誤。 */
function describedText(selector: string): string {
  const ids = must(wrapper, selector).attributes('aria-describedby')?.split(' ') ?? [];
  return ids.map((id) => must(wrapper, `#${id}`).text()).join('');
}

/** 送出表單；沒有送出時為 undefined。 */
async function submittedTime(): Promise<BaziChartRequest['time'] | undefined> {
  await submitForm(wrapper);
  const payload = wrapper.emitted('submit')?.at(-1)?.[0] as BaziChartRequest | undefined;
  return payload?.time;
}

/** 幾點幾分與經度同時有錯：各自展開並說明，焦點在前面的幾點幾分（契約 §6.4）。 */
async function expectBothErrorsShown(clockError: string, longitudeError: string): Promise<void> {
  await flushPromises();
  expect(isOpen(wrapper, 'exact-clock')).toBe(true);
  expect(isOpen(wrapper, 'pro-settings')).toBe(true);
  expect(describedText(EXACT)).toContain(clockError);
  expect(describedText(LONGITUDE)).toContain(longitudeError);
  expect(document.activeElement).toBe(must(wrapper, EXACT).element);
}

describe('時辰選單（契約 §3）', () => {
  it('只有一個選單：請選、13 個時辰、不知道', () => {
    const group = must(wrapper, '[data-field-group="time"]');
    // 選填的幾點幾分也在這一組，收在選單下方的一行裡（第二十輪）。
    expect(group.findAll('select, input').map((control) => control.attributes('id'))).toEqual([
      'birth-hour',
      'birth-time',
    ]);
    expect(group.findAll('optgroup')).toHaveLength(0);
    expect(group.findAll('option').map((option) => option.text())).toEqual([
      '請選',
      ...SHICHEN.map(([label]) => label),
      '不知道',
    ]);
  });

  it.each(SHICHEN)('%s：送出 branch %i、zi_part %s', async (label, branch, zi_part) => {
    await choose(label);
    expect(await submittedTime()).toEqual({ precision: 'shichen', branch, zi_part });
    // 一般的時辰下方沒有文字。
    expect(describedText(MENU)).toBe(NOTES[label] ?? '');
  });

  it('不知道：說明無法判定（US4 #5）', async () => {
    await choose('不知道');
    expect(await submittedTime()).toEqual({ precision: 'unknown' });
    expect(describedText(MENU)).toBe('時柱等內容會標示「無法判定」。');
  });

  it('沒選：不送出並說明；選了就消失', async () => {
    expect(describedText(MENU)).toBe('');
    expect(await submittedTime()).toBeUndefined();
    expect(must(wrapper, MENU).attributes('aria-invalid')).toBe('true');
    expect(describedText(MENU)).toBe('請選擇出生時間；不清楚就選「不知道」。');
    await choose(MAO);
    expect(must(wrapper, MENU).attributes('aria-invalid')).toBeUndefined();
    expect(describedText(MENU)).toBe('');
  });
});

describe('幾點幾分（選填；US9 #8）', () => {
  it('在同一組內、選單與說明下方的一行，預設收合，說明用途', () => {
    const group = must(wrapper, '[data-field-group="time"]');
    const line = must(group, 'details[data-testid="exact-clock"]');
    expectBefore(must(group, '#birth-hour-note'), line);
    expect(isOpen(wrapper, 'exact-clock')).toBe(false);
    expect(must(line, 'summary').text()).toBe('知道幾點幾分？（選填）');
    expect(must(line, 'input').attributes()).toMatchObject({ id: 'birth-time', type: 'time' });
    expect(must(line, 'label[for="birth-time"]').text()).toBe('幾點幾分');
    const why = '大運開始的日期會更準；換成太陽時間也需要它。填好後按「排出八字」。';
    expect(describedText(EXACT)).toBe(why);
    expect(line.text()).toContain(why);
  });

  it('展開填 18:30 再收起：值還在，照樣送出 18 時 30 分', async () => {
    await clickSummary(wrapper, 'exact-clock');
    expect(isOpen(wrapper, 'exact-clock')).toBe(true);
    await must(wrapper, EXACT).setValue('18:30');
    await clickSummary(wrapper, 'exact-clock');
    expect(isOpen(wrapper, 'exact-clock')).toBe(false);
    expect(valueOf(wrapper, EXACT)).toBe('18:30');
    expect(chosen()).toBe(YOU);
    expect(await submittedTime()).toEqual({ precision: 'minute', hour: 18, minute: 30 });
  });

  it.each([
    ['展開', true],
    ['收合', false],
  ])('%s時：填寫、送出、排盤途中與改選時辰都不改變開合', async (_, isShown) => {
    if (isShown) await clickSummary(wrapper, 'exact-clock');
    await must(wrapper, EXACT).setValue('18:30');
    await submitForm(wrapper);
    await wrapper.setProps({ submitting: true });
    await wrapper.setProps({ submitting: false });
    await choose(MAO);
    await flushPromises();
    expect(isOpen(wrapper, 'exact-clock')).toBe(isShown);
  });

  it('沒選時辰就送出：錯誤在選單，不展開這一行', async () => {
    expect(await submittedTime()).toBeUndefined();
    await flushPromises();
    expect(must(wrapper, MENU).attributes('aria-invalid')).toBe('true');
    expect(isOpen(wrapper, 'exact-clock')).toBe(false);
  });

  it('24 個整點齊全', () => {
    expect(HOURS.map(([hour]) => hour)).toEqual([...Array(24).keys()]);
  });

  it.each(HOURS)('%i 時：選單改為「%s」，送出精確時刻', async (hour, label) => {
    const clock = String(hour).padStart(2, '0');
    for (const minute of [0, 59]) {
      await must(wrapper, EXACT).setValue(`${clock}:${String(minute).padStart(2, '0')}`);
      expect(chosen()).toBe(label);
      expect(await submittedTime()).toEqual({ precision: 'minute', hour, minute });
    }
  });

  it('改選別的時辰或不知道就清掉', async () => {
    for (const [label, time] of [
      [MAO, { precision: 'shichen', branch: 3, zi_part: null }],
      ['不知道', { precision: 'unknown' }],
    ] as const) {
      await must(wrapper, EXACT).setValue('18:30');
      await choose(label);
      expect(valueOf(wrapper, EXACT)).toBe('');
      expect(await submittedTime()).toEqual(time);
    }
  });

  it('清掉幾點幾分，時辰還在', async () => {
    await must(wrapper, EXACT).setValue('18:30');
    await must(wrapper, EXACT).setValue('');
    expect(await submittedTime()).toEqual({ precision: 'shichen', branch: 9, zi_part: null });
  });

  it('排盤途中停用（QA-014）', async () => {
    await wrapper.setProps({ submitting: true });
    expect(must(wrapper, EXACT).attributes('disabled')).toBeDefined();
    await wrapper.setProps({ submitting: false });
    expect(must(wrapper, EXACT).attributes('disabled')).toBeUndefined();
  });
});

describe('收合時的已填時刻（US9 #12）', () => {
  const TITLE = '知道幾點幾分？（選填）';
  const WITH_CLOCK = `${TITLE}已填14:35`;

  /** 那一行的標題，連同旁邊的字。 */
  function titleText(): string {
    return squash(must(wrapper, 'details[data-testid="exact-clock"] > summary').text());
  }

  it('填 14:35 後收起：標題旁寫「已填 14:35」；再展開就不寫', async () => {
    await clickSummary(wrapper, 'exact-clock');
    await must(wrapper, EXACT).setValue('14:35');
    expect(titleText()).toBe(TITLE);
    await clickSummary(wrapper, 'exact-clock');
    expect(titleText()).toBe(WITH_CLOCK);
    await clickSummary(wrapper, 'exact-clock');
    expect(titleText()).toBe(TITLE);
  });

  it.each([YOU, '不知道'])('收合時改選「%s」：幾點幾分清掉了，這句跟著消失', async (label) => {
    await must(wrapper, EXACT).setValue('14:35');
    expect(titleText()).toBe(WITH_CLOCK);
    await choose(label);
    expect(titleText()).toBe(TITLE);
  });

  it('沒有填，或填了又清空：收起後標題不變', async () => {
    for (const typed of [[], ['14:35', '']]) {
      await clickSummary(wrapper, 'exact-clock');
      for (const value of typed) await must(wrapper, EXACT).setValue(value);
      await clickSummary(wrapper, 'exact-clock');
      expect(isOpen(wrapper, 'exact-clock')).toBe(false);
      expect(titleText()).toBe(TITLE);
    }
  });
});

// jsdom 沒有分格的時間欄，這裡以替身表示沒填完；真實的欄位由 E2E `simplified.spec.ts` 檢查。
describe('幾點幾分沒填完（CODE17-012、QA-012）', () => {
  const INCOMPLETE = '幾點幾分還沒填完，請把上午或下午、時、分都填好，或清空。';

  function setIncomplete(badInput: boolean): void {
    const field = must(wrapper, EXACT).element;
    Object.defineProperty(field, 'validity', { configurable: true, value: { badInput } });
  }

  it.each([
    ['已選時辰', MAO],
    ['還沒選時辰', null],
  ])('%s：不送出，展開並說明', async (_, label) => {
    if (label) await choose(label);
    setIncomplete(true);
    expect(await submittedTime()).toBeUndefined();
    expect(isOpen(wrapper, 'exact-clock')).toBe(true);
    expect(isOpen(wrapper, 'pro-settings')).toBe(false);
    expect(must(wrapper, EXACT).attributes('aria-invalid')).toBe('true');
    expect(describedText(EXACT)).toContain(INCOMPLETE);
    expect(must(wrapper, MENU).attributes('aria-invalid')).toBeUndefined();
  });

  it('填了一部分就收起：每次送出都再展開，焦點移到那一欄並說明（US9 #11）', async () => {
    await choose(MAO);
    await clickSummary(wrapper, 'exact-clock');
    setIncomplete(true);
    for (const attempt of ['第一次', '第二次']) {
      await clickSummary(wrapper, 'exact-clock');
      expect(isOpen(wrapper, 'exact-clock'), `${attempt}收起`).toBe(false);
      (must(wrapper, 'button[type="submit"]').element as HTMLButtonElement).focus();

      expect(await submittedTime(), attempt).toBeUndefined();
      await flushPromises();
      expect(isOpen(wrapper, 'exact-clock'), attempt).toBe(true);
      expect(document.activeElement, attempt).toBe(must(wrapper, EXACT).element);
      expect(describedText(EXACT), attempt).toContain(INCOMPLETE);
      expect(isOpen(wrapper, 'pro-settings'), attempt).toBe(false);
    }
  });

  it('經度也無效：不送出，兩處都展開並說明，焦點在幾點幾分', async () => {
    // 填好幾點幾分、選了太陽時間才有經度欄；之後刪掉其中一格。
    await must(wrapper, EXACT).setValue('10:30');
    await chooseOption(wrapper, 'true_solar_time', 'on');
    await must(wrapper, LONGITUDE).setValue('abc');
    await must(wrapper, EXACT).setValue('');
    setIncomplete(true);
    expect(await submittedTime()).toBeUndefined();
    await expectBothErrorsShown(INCOMPLETE, '請輸入有效的數值經度。');
  });

  it('用鍵盤整欄清空，錯誤就消失；還剩一部分時留著（QA-016、CODE17-016）', async () => {
    await choose(MAO);
    setIncomplete(true);
    await submitForm(wrapper);
    await must(wrapper, EXACT).trigger('keyup', { key: 'Backspace' });
    expect(describedText(EXACT)).toContain(INCOMPLETE);
    setIncomplete(false);
    await must(wrapper, EXACT).trigger('keyup', { key: 'Backspace' });
    expect(must(wrapper, EXACT).attributes('aria-invalid')).toBeUndefined();
    expect(await submittedTime()).toEqual({ precision: 'shichen', branch: 3, zi_part: null });
  });

  it('填完整或改選時辰，錯誤就消失', async () => {
    for (const fix of [() => must(wrapper, EXACT).setValue('06:30'), () => choose('不知道')]) {
      setIncomplete(true);
      await submitForm(wrapper);
      expect(must(wrapper, EXACT).attributes('aria-invalid')).toBe('true');
      setIncomplete(false);
      await fix();
      expect(must(wrapper, EXACT).attributes('aria-invalid')).toBeUndefined();
    }
  });
});

describe('後端的時間錯誤', () => {
  it.each(['time', 'zi_part'])('只選時辰時，%s 顯示在選單', async (field) => {
    await choose(EARLY_ZI);
    await wrapper.setProps({ fieldErrors: { [field]: '請確認' } });
    await wrapper.vm.$nextTick();
    expect(must(wrapper, MENU).attributes('aria-invalid')).toBe('true');
    expect(describedText(MENU)).toContain('請確認');
    expect(must(wrapper, EXACT).attributes('aria-invalid')).toBeUndefined();
    expect(isOpen(wrapper, 'exact-clock')).toBe(false);
    expect(isOpen(wrapper, 'pro-settings')).toBe(false);
  });

  it('填了幾點幾分時，展開那一行，焦點移到那一欄並說明，不展開對照選項', async () => {
    await must(wrapper, EXACT).setValue('00:30');
    await wrapper.setProps({ fieldErrors: { time: '請確認' } });
    await flushPromises();
    expect(isOpen(wrapper, 'exact-clock')).toBe(true);
    expect(isOpen(wrapper, 'pro-settings')).toBe(false);
    expect(must(wrapper, EXACT).attributes('aria-invalid')).toBe('true');
    expect(describedText(EXACT)).toContain('請確認');
    expect(document.activeElement).toBe(must(wrapper, EXACT).element);
    expect(must(wrapper, MENU).attributes('aria-invalid')).toBeUndefined();
  });

  it('經度也有錯：兩處都展開並說明，焦點在幾點幾分', async () => {
    await must(wrapper, EXACT).setValue('00:30');
    await wrapper.setProps({ fieldErrors: { longitude: '請確認經度', time: '請確認時間' } });
    await expectBothErrorsShown('請確認時間', '請確認經度');
  });
});
