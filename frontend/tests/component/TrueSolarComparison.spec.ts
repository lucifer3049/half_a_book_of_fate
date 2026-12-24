/**
 * T210（TrueSolarComparison）：真太陽時對照（FR-061、FR-063、FR-073；US9 #3；SC-024；
 * contracts/ui-simplified-page.md §4；research R-27）。
 *
 * 資料來源：T206 由後端匯出的四筆合成輸入（台中市 120.68°E、男）：1988-04-25 06:58 卯→辰（只有
 * 時柱）、1990-02-11 00:05 早子→晚子（四柱不變）、1990-11-03 22:50 亥→晚子（日柱與時柱）、
 * 1979-09-20 07:56 夏令時間卯→辰。經度差（120.68−120）×4＝2.72 分，均時差依 US9 #3；兩側時辰
 * 抄自 spec US9 #3 與匯出腳本的案例表。文案抄自契約 §4。
 */
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils';
import { createPinia, setActivePinia, type Pinia } from 'pinia';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import BaziPage from '../../src/pages/BaziPage.vue';
import { useChartStore } from '../../src/stores/chart';
import {
  expectNoText,
  expectText,
  factOf,
  loadFixture,
  mountChart,
  must,
  squash,
  type BaziChartResponse,
} from './us5-support';

const HOUR = 'bazi-us9-3-true-solar-hour';
const MIDNIGHT = 'bazi-us9-3-true-solar-midnight';
const DAY = 'bazi-us9-3-true-solar-day';
const SUMMER_TIME = 'bazi-us9-3-true-solar-summer-time';
const BLOCK = '[data-testid="true-solar-comparison"]';
const ADVANCED = '[data-testid="advanced-data"]';

let pinia: Pinia;

beforeEach(() => {
  pinia = createPinia();
  setActivePinia(pinia);
});

function mountFixture(name: string, edit?: (response: BaziChartResponse) => void) {
  const response = loadFixture(name);
  edit?.(response);
  return mountChart(response, pinia);
}

/** 進階資料以外的畫面文字。 */
function textOutsideAdvanced(wrapper: VueWrapper): string {
  const copy = wrapper.element.cloneNode(true) as Element;
  for (const element of copy.querySelectorAll(ADVANCED)) element.remove();
  return squash(copy.textContent ?? '');
}

describe('對照文字（T210；FR-073；US9 #3）', () => {
  it.each([
    {
      name: '只有時柱',
      fixture: HOUR,
      accessibleName: '手錶時間與太陽時間',
      sentence:
        '手錶時間是卯時，換成出生地的太陽時間是辰時。換算後時柱會不同。目前用的是手錶時間。多數網站不做這項換算；兩種做法都有人用。',
    },
    {
      name: '日柱與時柱',
      fixture: DAY,
      accessibleName: '手錶時間與太陽時間',
      sentence:
        '手錶時間是亥時，換成出生地的太陽時間是晚子時。換算後日柱、時柱會不同。日柱改變，日主也跟著改變。目前用的是手錶時間。多數網站不做這項換算；兩種做法都有人用。',
    },
    {
      name: '夏令時間',
      fixture: SUMMER_TIME,
      accessibleName: '扣掉夏令時間後的時間與太陽時間',
      sentence:
        '扣掉夏令時間後的時間是卯時，換成出生地的太陽時間是辰時。換算後時柱會不同。目前用的是扣掉夏令時間後的時間。多數網站不做這項換算；兩種做法都有人用。',
    },
  ])('$name', ({ fixture, sentence, accessibleName }) => {
    const block = must(mountFixture(fixture), BLOCK);
    expect(block.attributes('role')).toBe('note');
    expect(block.element.closest('details')).toBeNull();
    expect(block.attributes('aria-label')).toBe(accessibleName);
    expectText(block, sentence);
    expect(must(block, 'button').text()).toBe('改用太陽時間');
  });

  it('只有時柱時不提日主', () => {
    const block = must(mountFixture(HOUR), BLOCK);
    expectText(block, '時柱會不同');
    expectNoText(block, '日主也跟著改變');
  });

  it.each([
    { fixture: HOUR, name: '手錶時間' },
    { fixture: SUMMER_TIME, name: '扣掉夏令時間後的時間' },
  ])('已改用太陽時間：寫目前的設定，按鈕改回「$name」', ({ fixture, name }) => {
    const wrapper = mountFixture(fixture, ({ calendar }) => {
      calendar.settings_applied.true_solar_time = 'on';
    });
    const block = must(wrapper, BLOCK);
    expectText(block, '目前用的是太陽時間。');
    expect(must(block, 'button').text()).toBe(`改回${name}`);
  });

  it('「哪些內容會不同」列出後端的受影響欄位，預設收合', () => {
    const response = loadFixture(HOUR);
    const pointers = response.chart!.boundary_flag_extensions.find(
      ({ code }) => code === 'TRUE_SOLAR_TIME_SENSITIVE',
    )!.bazi_affected_fields;
    const details = must(must(mountFixture(HOUR), BLOCK), 'details');
    expect(must(details, 'summary').text()).toBe('哪些內容會不同');
    expect((details.element as HTMLDetailsElement).open).toBe(false);
    const labels = details.findAll('[data-testid="affected-field"]').map((entry) => entry.text());
    expect(labels).toHaveLength(pointers.length);
    expect(labels[0]).toBe('時柱（整柱）');
    expect(labels).toContain('命宮與身宮');
  });

  it('這個旗標不在一般的邊界說明重複出現', () => {
    const wrapper = mountFixture(HOUR);
    must(wrapper, BLOCK);
    expect(wrapper.findAll('[data-flag="TRUE_SOLAR_TIME_SENSITIVE"]')).toHaveLength(0);
    must(wrapper, '[data-flag="NEAR_SHICHEN_BOUNDARY"]');
  });
});

describe('四柱不變時（T210；FR-073）', () => {
  it('跨午夜：不渲染對照；旗標在進階資料用專屬文字', () => {
    const wrapper = mountFixture(MIDNIGHT);
    expect(wrapper.find(BLOCK).exists()).toBe(false);
    const flag = must(must(wrapper, ADVANCED), '[data-flag="TRUE_SOLAR_TIME_SENSITIVE"]');
    expectText(flag, '太陽時間換算');
    expectText(flag, '換成出生地的太陽時間，四柱不變。');
    expectNoText(wrapper, '會改變結果');
    expectNoText(wrapper, '會使時辰、日期或日柱不同');
  });

  it.each(['bazi-18-1-default', 'bazi-us8-1-auxiliary-p1', MIDNIGHT])(
    '%s：未開啟校正且沒有對照時，進階資料以外沒有太陽時間的字樣',
    (fixture) => {
      const text = textOutsideAdvanced(mountFixture(fixture));
      expect(text).toContain('國曆');
      expect(text).not.toContain('真太陽時');
      expect(text).not.toContain('太陽時間');
    },
  );

  it('自行開啟校正後，基本資料列出校正後的時刻（合成）', () => {
    const wrapper = mountFixture('bazi-us8-1-auxiliary-p1', ({ calendar }) => {
      calendar.settings_applied.true_solar_time = 'on';
      Object.assign(calendar.true_solar_time, {
        applied: true,
        not_applied_reason: null,
        corrected_local: '1988-04-25T06:34:44',
      });
    });
    expect(factOf(wrapper, '真太陽時').text()).toMatch(/^1988-04-25 06:34(?!:)/);
  });
});

describe('「接近時辰交界」的說明依後端有沒有套用太陽時間（QA16-009；research R-26）', () => {
  const NEAR_BOUNDARY = '[data-flag="NEAR_SHICHEN_BOUNDARY"]';
  const WITHOUT_SOLAR_TIME =
    '排盤用的時間靠近兩個時辰的交界。如果確定出生時間沒有記錯，就不用理會；如果只記得大概，時柱可能不同，午夜前後出生的話，日柱也可能不同。';
  const WITH_SOLAR_TIME =
    '換算後的太陽時間靠近兩個時辰的交界。出生時間或出生地經度差一點，時柱就可能不同；換算後在午夜前後的話，日柱也可能不同。從縣市帶入的經度只是代表值，可以在專業設定改成出生地的經度。';

  function setApplied(applied: boolean) {
    return ({ calendar }: BaziChartResponse) => {
      calendar.true_solar_time.applied = applied;
    };
  }

  it.each([
    { name: '沒有套用', applied: false, expected: WITHOUT_SOLAR_TIME },
    { name: '已套用', applied: true, expected: WITH_SOLAR_TIME },
  ])('$name', ({ applied, expected }) => {
    // 表單開關刻意相反：以後端回報為準。
    void useChartStore().applySettings({ true_solar_time: !applied });
    const wrapper = mountFixture(HOUR, setApplied(applied));
    expect(must(wrapper, `${NEAR_BOUNDARY} p`).text()).toBe(expected);
  });

  it('旗標不改變任何柱而放在進階資料時，也用同一套說明', () => {
    const wrapper = mountFixture(HOUR, (response) => {
      setApplied(true)(response);
      const flag = response.chart!.boundary_flag_extensions.find(
        ({ code }) => code === 'NEAR_SHICHEN_BOUNDARY',
      )!;
      flag.bazi_affected_fields = [];
    });
    expect(must(must(wrapper, ADVANCED), `${NEAR_BOUNDARY} p`).text()).toBe(WITH_SOLAR_TIME);
  });
});

describe('切換流程：一次操作送出一次請求，其他設定保留（T210；FR-063；R-27）', () => {
  type BaziChartRequest = components['schemas']['BaziChartRequest'];
  let bodies: BaziChartRequest[];
  let wrapper: VueWrapper;
  /** 後端對切換請求的回應；預設照送出的設定排盤。 */
  let respondToSwitch: (() => Response | Promise<Response>) | null;

  beforeEach(() => {
    bodies = [];
    respondToSwitch = null;
    vi.stubGlobal(
      'fetch',
      vi.fn<typeof fetch>(async (_url, init) => {
        bodies.push(JSON.parse(String(init?.body)) as BaziChartRequest);
        if (bodies.length > 1 && respondToSwitch) return respondToSwitch();
        const response = loadFixture(HOUR);
        const { calendar_settings: settings } = bodies.at(-1)!;
        response.calendar.settings_applied.true_solar_time =
          settings!.true_solar_time === 'on' ? 'on' : 'off';
        return new Response(JSON.stringify(response), { status: 200 });
      }),
    );
    wrapper = mount(BaziPage, { global: { plugins: [pinia] }, attachTo: document.body });
  });

  afterEach(() => {
    wrapper.unmount();
    vi.unstubAllGlobals();
  });

  function solarSwitch(): boolean {
    return (must(wrapper, '#birth-true-solar-time').element as HTMLInputElement).checked;
  }

  async function submitBirth(): Promise<void> {
    await must(wrapper, '#birth-year').setValue('1988');
    await must(wrapper, '#birth-month').setValue('4');
    await must(wrapper, '#birth-day').setValue('25');
    await must(wrapper, '#birth-time').setValue('06:58');
    await must(wrapper, '#birth-place').setValue('台中市');
    await must(wrapper, 'input[name="gender"][value="male"]').setValue(true);
    await must(wrapper, 'form').trigger('submit');
    await flushPromises();
  }

  function switchButton(): HTMLButtonElement {
    return must(wrapper, `${BLOCK} button`).element as HTMLButtonElement;
  }

  /** 焦點在按鈕上時按下，如同鍵盤或滑鼠操作。 */
  async function pressSwitch(): Promise<void> {
    switchButton().focus();
    switchButton().click();
    await flushPromises();
  }

  it('切換前改過的曆法與八字設定都保留（QA16-003）', async () => {
    await submitBirth();
    await must(wrapper, '#calendar-late-zi-day').setValue('no_advance');
    await must(wrapper, '#bazi-hidden-stem-order').setValue('book');
    await must(wrapper, '#bazi-shensha-set').setValue('extended');
    await flushPromises();
    expect(bodies).toHaveLength(4);

    await pressSwitch();
    expect(bodies).toHaveLength(5);
    expect(bodies[4]!.calendar_settings).toMatchObject({
      late_zi_day: 'no_advance',
      true_solar_time: 'on',
    });
    expect(bodies[4]!.bazi_settings).toMatchObject({
      hidden_stem_order: 'book',
      shensha_set: 'extended',
    });

    await pressSwitch();
    expect(bodies[5]).toEqual({
      ...bodies[4],
      calendar_settings: { ...bodies[4]!.calendar_settings, true_solar_time: 'off' },
    });
  });

  describe('切換後的焦點（QA16-006；FR-067）', () => {
    it('新命盤排出後，焦點在新的切換按鈕', async () => {
      await submitBirth();
      const previous = switchButton();
      await pressSwitch();
      expect(switchButton()).not.toBe(previous);
      expect(switchButton().textContent.trim()).toBe('改回手錶時間');
      expect(document.activeElement).toBe(switchButton());
    });

    /** 切換的回應先不送達；回傳送達用的函式。 */
    function holdSwitchResponse(): () => Promise<void> {
      let release: () => void = () => undefined;
      respondToSwitch = () =>
        new Promise((resolve) => {
          release = () => resolve(new Response(JSON.stringify(loadFixture(HOUR))));
        });
      return async () => {
        release();
        await flushPromises();
      };
    }

    it('請求期間焦點移進舊命盤的其他控制項：舊命盤換掉後，焦點移到命盤區（QA16-010）', async () => {
      await submitBirth();
      const release = holdSwitchResponse();
      await pressSwitch();
      const summary = must(wrapper, `${BLOCK} summary`).element as HTMLElement;
      summary.tabIndex = 0;
      summary.focus();
      expect(document.activeElement).toBe(summary);
      await release();
      expect(summary.isConnected).toBe(false);
      expect(document.activeElement).toBe(must(wrapper, 'section[aria-label="命盤"]').element);
    });

    it('請求期間焦點留在原按鈕；已移到別處時不搶回來', async () => {
      await submitBirth();
      const release = holdSwitchResponse();
      await pressSwitch();
      expect(document.activeElement).toBe(switchButton());
      const elsewhere = must(wrapper, '#bazi-hidden-stem-order').element as HTMLSelectElement;
      elsewhere.focus();
      await release();
      expect(document.activeElement).toBe(elsewhere);
    });

    it.each([
      { name: '請求失敗', respond: () => new Response('', { status: 500 }) },
      {
        name: '新命盤沒有對照',
        respond: () => new Response(JSON.stringify(loadFixture('bazi-us8-1-auxiliary-p1'))),
      },
    ])('$name：焦點移到命盤區', async ({ respond }) => {
      await submitBirth();
      respondToSwitch = respond;
      await pressSwitch();
      expect(wrapper.find(BLOCK).exists()).toBe(false);
      expect(document.activeElement).toBe(must(wrapper, 'section[aria-label="命盤"]').element);
    });
  });

  it('改年界 → 按切換 → 再改藏干順序：三項都保留，表單開關同步', async () => {
    await submitBirth();
    expect(bodies).toHaveLength(1);

    await must(wrapper, '#calendar-year-boundary').setValue('lunar_new_year');
    await flushPromises();
    expect(bodies).toHaveLength(2);
    expect(bodies[1]!.calendar_settings).toMatchObject({
      year_boundary: 'lunar_new_year',
      true_solar_time: 'off',
    });

    await must(wrapper, `${BLOCK} button`).trigger('click');
    await flushPromises();
    expect(bodies).toHaveLength(3);
    expect(bodies[2]).toEqual({
      ...bodies[1],
      calendar_settings: { ...bodies[1]!.calendar_settings, true_solar_time: 'on' },
    });
    expect(solarSwitch()).toBe(true);
    expect(must(wrapper, `${BLOCK} button`).text()).toBe('改回手錶時間');

    await must(wrapper, '#bazi-hidden-stem-order').setValue('book');
    await flushPromises();
    expect(bodies).toHaveLength(4);
    expect(bodies[3]).toEqual({
      ...bodies[2],
      bazi_settings: { ...bodies[2]!.bazi_settings, hidden_stem_order: 'book' },
    });
    expect(bodies[3]!.calendar_settings).toMatchObject({
      year_boundary: 'lunar_new_year',
      true_solar_time: 'on',
    });
    expect(bodies[3]!.longitude).toBe(120.68);
    expect(factOf(wrapper, '年界').text()).not.toBe('');
  });

  it('從表單開關切換也只送一次，且送出內容沒有地名', async () => {
    await submitBirth();
    await must(wrapper, '#birth-true-solar-time').setValue(true);
    await flushPromises();
    expect(bodies).toHaveLength(2);
    expect(JSON.stringify(bodies)).not.toContain('台中');
    expect(must(wrapper, `${BLOCK} button`).text()).toBe('改回手錶時間');
  });
});
