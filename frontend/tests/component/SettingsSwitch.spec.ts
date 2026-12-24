/**
 * T160（SettingsSwitch）：切換流派設定時整盤重算、一次替換（FR-056、FR-063；SC-015；US7 #10；
 * Edge Cases「頁面請求進行中再次切換設定或重送」）。
 *
 * - 切換任一設定就以「上次送出的出生資料＋新設定」重新排盤；尚未送出的表單修改不混進去。
 * - 請求期間舊命盤保持原樣並標「依舊設定」；回應後所有區塊與版本摘要在同一次畫面更新中替換。
 * - 連續切換只採用最後一次。改送另一筆出生資料時，舊命盤不是「依舊設定」，照舊隱藏。
 *
 * 資料來源：`bazi-18-1-default` 與 `bazi-us7-4-hidden-stem-book`（同一筆 §18.1 出生資料，只差藏干
 * 順序）；書本版的數值（比肩 1.6、偏印 2.0、土 27.5、金 47.5）抄自 spec US7 #4，預設值抄自
 * US2 #4（土 22.5、金 52.5）。`bazi-us7-9-year-boundary` 與 `bazi-us7-9-lunar-new-year` 是同一筆
 * 2025-01-30 的兩種年界，年柱與大運方向抄自 US7 #9。後端以可控制先後的 fetch 替身代替。
 */
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils';
import { createPinia, setActivePinia, type Pinia } from 'pinia';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import BaziPage from '../../src/pages/BaziPage.vue';
import ambiguousTime from '../fixtures/errors/CAL_AMBIGUOUS_LOCAL_TIME.json';
import missingLongitude from '../fixtures/errors/CAL_LONGITUDE_REQUIRED.json';
import {
  chooseYear,
  expectNoText,
  expectText,
  factOf,
  loadFixture,
  mountChart,
  must,
  pillarChars,
  section,
  squash,
  type BaziChartResponse,
} from './us5-support';

type BaziChartRequest = components['schemas']['BaziChartRequest'];

const DEFAULT = loadFixture('bazi-18-1-default');
const BOOK = loadFixture('bazi-us7-4-hidden-stem-book');
const EXTENDED = loadFixture('bazi-18-1-extended-tongzi');
const CANDIDATES = loadFixture('bazi-us5-2-lichun-candidates');
const YEAR_BOUNDARY = loadFixture('bazi-us7-9-year-boundary');
const LUNAR_NEW_YEAR = loadFixture('bazi-us7-9-lunar-new-year');

const HIDDEN_STEM_ORDER = '#bazi-hidden-stem-order';
const EARTH_GROWTH = '#bazi-earth-growth';
const PREVIOUS_NOTE = '[data-testid="previous-settings-note"]';

interface SentRequest {
  readonly body: BaziChartRequest;
  readonly signal: AbortSignal;
  respond(body: unknown, status?: number): Promise<void>;
}

let pinia: Pinia;
let sent: SentRequest[];
let mounted: VueWrapper[];

beforeEach(() => {
  pinia = createPinia();
  setActivePinia(pinia);
  sent = [];
  mounted = [];
  vi.stubGlobal(
    'fetch',
    vi.fn<typeof fetch>((_url, init) => {
      // 不理會中止信號：較早的回應照樣會到，才驗得到頁面有沒有丟棄它。
      return new Promise<Response>((resolve) => {
        sent.push({
          body: JSON.parse(String(init?.body)) as BaziChartRequest,
          signal: init!.signal!,
          respond: async (body, status = 200) => {
            resolve(new Response(JSON.stringify(body), { status }));
            await flushPromises();
          },
        });
      });
    }),
  );
});

afterEach(() => {
  for (const wrapper of mounted) wrapper.unmount();
  vi.unstubAllGlobals();
});

function mountPage() {
  const wrapper = mount(BaziPage, { global: { plugins: [pinia] }, attachTo: document.body });
  mounted.push(wrapper);
  return wrapper;
}

async function submitBirth(
  wrapper: VueWrapper,
  year = '1990',
  timezone = 'Asia/Taipei',
): Promise<void> {
  await must(wrapper, '#birth-year').setValue(year);
  await must(wrapper, '#birth-month').setValue('5');
  await must(wrapper, '#birth-day').setValue('15');
  await must(wrapper, '#birth-time').setValue('10:30');
  await must(wrapper, '#birth-timezone').setValue(timezone);
  await must(wrapper, 'input[name="gender"][value="male"]').setValue(true);
  await must(wrapper, 'form').trigger('submit');
}

/** 頁面已顯示一張命盤（US7 #10 的前提）。 */
async function pageWithChart(response: BaziChartResponse = DEFAULT) {
  const wrapper = mountPage();
  await submitBirth(wrapper);
  await request(0).respond(response);
  must(wrapper, '.chart-view');
  return wrapper;
}

async function choose(wrapper: VueWrapper, selector: string, value: string): Promise<void> {
  await must(wrapper, `select${selector}`).setValue(value);
}

/** 第 `index` 次命盤請求（從 0 起）；先斷言次數，還沒送出時是斷言失敗。 */
function request(index: number): SentRequest {
  expect(sent.length, '命盤請求的次數').toBe(index + 1);
  return sent[index]!;
}

/** 命盤與單獨掛載這份回應的畫面完全相同：沒有任何區塊停在別的設定。 */
function expectWholeChart(wrapper: VueWrapper, response: BaziChartResponse): void {
  const expected = mountChart(response, pinia);
  mounted.push(expected);
  expect(must(wrapper, '.chart-view').html()).toBe(expected.html());
}

function status(wrapper: VueWrapper): string {
  return must(wrapper, '[role="status"][aria-live="polite"]').text();
}

/** 巳的藏干依序的天干（月柱）。 */
function monthHiddenStems(wrapper: VueWrapper): string {
  const row = section(wrapper, 'pillars-title')
    .findAll('tbody tr')
    .find((item) => item.find('th').text() === '藏干');
  return (
    row
      ?.findAll('td')[1]
      ?.text()
      .match(/[丙庚戊]/g) ?? []
  ).join('');
}

describe('切換設定重新排盤（US7 #10）', () => {
  it('以上次的出生資料加新設定送出一次請求', async () => {
    const wrapper = await pageWithChart();
    await choose(wrapper, HIDDEN_STEM_ORDER, 'book');
    const first = sent[0]!.body;
    expect(request(1).body).toEqual({
      ...first,
      bazi_settings: { ...first.bazi_settings, hidden_stem_order: 'book' },
    });
  });

  it('改了表單但還沒送出的出生資料不混進去', async () => {
    const wrapper = await pageWithChart();
    await must(wrapper, '#birth-year').setValue('2001');
    await choose(wrapper, HIDDEN_STEM_ORDER, 'book');
    expect(request(1).body.gregorian_date).toEqual({ year: 1990, month: 5, day: 15 });
  });

  it('設定會累計：再切換另一項時保留前一項', async () => {
    const wrapper = await pageWithChart();
    await choose(wrapper, HIDDEN_STEM_ORDER, 'book');
    await request(1).respond(BOOK);
    await choose(wrapper, '#calendar-year-boundary', 'lunar_new_year');
    const { bazi_settings: bazi, calendar_settings: calendar } = request(2).body;
    expect(bazi?.hidden_stem_order).toBe('book');
    expect(calendar?.year_boundary).toBe('lunar_new_year');
  });

  it('童子煞開關也會重新排盤', async () => {
    const wrapper = await pageWithChart();
    await must(wrapper, '#bazi-tongzi-sha').setValue(true);
    expect(request(1).body.bazi_settings?.tongzi_sha).toBe('on');
  });

  it('真太陽時開關也會重新排盤，經度只用上次送出的', async () => {
    const wrapper = await pageWithChart();
    await must(wrapper, '#birth-longitude').setValue('121.5');
    await must(wrapper, '#birth-true-solar-time').setValue(true);
    const { body } = request(1);
    expect(body.calendar_settings?.true_solar_time).toBe('on');
    expect(body.longitude).toBeNull();
  });

  it('還沒排過盤時，切換設定不送出請求', async () => {
    const wrapper = mountPage();
    await choose(wrapper, HIDDEN_STEM_ORDER, 'book');
    expect(sent).toHaveLength(0);
    await submitBirth(wrapper);
    expect(request(0).body.bazi_settings?.hidden_stem_order).toBe('book');
  });
});

describe('上次送出沒有經度，之後開啟真太陽時（CODE16-001、QA16-001；data-model §2.28）', () => {
  const ASK_FOR_LONGITUDE = '請填寫出生地經度，或關閉真太陽時。';
  const ASK_TO_SUBMIT =
    '上次送出時沒有經度；表單現在已經有了，請按「排出八字」重新排盤，或關閉真太陽時。';

  /** 在專業設定只選時區、不填經度，排出命盤。 */
  async function pageWithoutLongitude(timezone: string) {
    const wrapper = mountPage();
    await submitBirth(wrapper, '1990', timezone);
    await request(0).respond(DEFAULT);
    return wrapper;
  }

  function longitudeError(wrapper: VueWrapper): string {
    return must(wrapper, '#birth-longitude-error').text();
  }

  it.each([
    { timezone: 'America/New_York', place: '台北市', longitude: 121.53 },
    { timezone: 'Asia/Tokyo', place: '高雄市', longitude: 120.31 },
  ])(
    '$timezone 的命盤，改選 $place 但沒送出：不混用兩地，並指引按「排出八字」',
    async ({ timezone, place, longitude }) => {
      const wrapper = await pageWithoutLongitude(timezone);
      await must(wrapper, '#birth-place').setValue(place);
      await must(wrapper, '#birth-true-solar-time').setValue(true);
      const { body } = request(1);
      expect(body).toMatchObject({ timezone, longitude: null });
      expect(body.calendar_settings?.true_solar_time).toBe('on');

      await request(1).respond(missingLongitude, 422);
      expect(longitudeError(wrapper)).toBe(ASK_TO_SUBMIT);
      expectText(must(wrapper, '.error-panel'), ASK_TO_SUBMIT);
      expectNoText(wrapper, ASK_FOR_LONGITUDE);

      await must(wrapper, 'form').trigger('submit');
      expect(request(2).body).toMatchObject({ timezone: 'Asia/Taipei', longitude });
      expect(request(2).body.calendar_settings?.true_solar_time).toBe('on');
    },
  );

  it('表單也沒有經度：請使用者填寫；之後選了出生地就改為指引送出，焦點不被移走', async () => {
    const wrapper = await pageWithoutLongitude('Asia/Tokyo');
    await must(wrapper, '#birth-true-solar-time').setValue(true);
    await request(1).respond(missingLongitude, 422);
    expect(longitudeError(wrapper)).toBe(ASK_FOR_LONGITUDE);
    expect(document.activeElement?.id).toBe('birth-longitude');

    const place = must(wrapper, '#birth-place');
    (place.element as HTMLInputElement).focus();
    await place.setValue('高雄市');
    await flushPromises();
    expect(longitudeError(wrapper)).toBe(ASK_TO_SUBMIT);
    expect(document.activeElement?.id).toBe('birth-place');
  });
});

describe('重複時刻之後改了出生資料，但還沒送出（CODE16-009、QA16-011）', () => {
  const ASK_TO_CHOOSE = '請選擇出生在較早的一次，還是較晚的一次。';
  const ASK_TO_SUBMIT = '這是上次送出的出生資料的問題；表單已經改過了，請按「排出八字」重新排盤。';

  function choices(wrapper: VueWrapper): number {
    return wrapper.findAll('input[name="occurrence"]').length;
  }

  async function pageWithRepeatedTime() {
    const wrapper = mountPage();
    await submitBirth(wrapper);
    await request(0).respond(ambiguousTime, 422);
    expect(choices(wrapper)).toBe(2);
    return wrapper;
  }

  it('改日期再改設定：重送的是舊日期，選項不再出現；下次按「排出八字」才恢復', async () => {
    const wrapper = await pageWithRepeatedTime();
    await must(wrapper, '#birth-day').setValue('16');
    await choose(wrapper, HIDDEN_STEM_ORDER, 'book');
    expect(request(1).body.gregorian_date?.day).toBe(15);
    await request(1).respond(ambiguousTime, 422);
    expect(choices(wrapper)).toBe(0);

    await must(wrapper, 'form').trigger('submit');
    expect(request(2).body.gregorian_date?.day).toBe(16);
    await request(2).respond(ambiguousTime, 422);
    expect(choices(wrapper)).toBe(2);
  });

  function expectRemedy(wrapper: VueWrapper, expected: string, absent: string): void {
    expect(must(wrapper, '.error-panel__remedy').text()).toBe(expected);
    expect(must(wrapper, '[data-field-group="time"] #birth-occurrence-error').text()).toBe(
      expected,
    );
    const alerts = wrapper.findAll('[role="alert"]');
    expect(alerts).toHaveLength(2);
    for (const alert of alerts) expect(alert.text()).toContain(expected);
    expect(status(wrapper)).toBe('');
    expectNoText(wrapper, absent);
  }

  it('選項收起時，錯誤區、欄位與宣告都不要求選擇，改請使用者重新送出（QA16-013）', async () => {
    const wrapper = await pageWithRepeatedTime();
    expectRemedy(wrapper, ASK_TO_CHOOSE, ASK_TO_SUBMIT);

    await must(wrapper, '#birth-day').setValue('16');
    expect(choices(wrapper)).toBe(0);
    expectRemedy(wrapper, ASK_TO_SUBMIT, ASK_TO_CHOOSE);

    await choose(wrapper, HIDDEN_STEM_ORDER, 'book');
    await request(1).respond(ambiguousTime, 422);
    expect(choices(wrapper)).toBe(0);
    expectRemedy(wrapper, ASK_TO_SUBMIT, ASK_TO_CHOOSE);

    await must(wrapper, 'form').trigger('submit');
    await request(2).respond(ambiguousTime, 422);
    expect(choices(wrapper)).toBe(2);
    expectRemedy(wrapper, ASK_TO_CHOOSE, ASK_TO_SUBMIT);
  });

  it('出生資料沒有改，只改設定：選項與選擇都保留', async () => {
    const wrapper = await pageWithRepeatedTime();
    await must(wrapper, 'input[name="occurrence"][value="first"]').setValue(true);
    await choose(wrapper, HIDDEN_STEM_ORDER, 'book');
    await request(1).respond(ambiguousTime, 422);
    expect(choices(wrapper)).toBe(2);
    const first = must(wrapper, 'input[name="occurrence"][value="first"]');
    expect((first.element as HTMLInputElement).checked).toBe(true);
  });
});

describe('請求期間與替換（US7 #10；FR-063）', () => {
  it('請求期間舊命盤原樣保留，標「依舊設定」並以 aria-live 宣告', async () => {
    const wrapper = await pageWithChart();
    const before = squash(section(wrapper, 'version-title').text());
    await choose(wrapper, HIDDEN_STEM_ORDER, 'book');
    request(1);

    expectText(must(wrapper, PREVIOUS_NOTE), '依舊設定');
    expect(status(wrapper)).toContain('重新排盤');
    expect(must(wrapper, '.chart-view').attributes('aria-busy')).toBe('true');
    expect(squash(section(wrapper, 'version-title').text())).toBe(before);
    expect(factOf(wrapper, '藏干順序').text()).toBe('軟體版（巳藏丙庚戊）');
    expect(monthHiddenStems(wrapper)).toBe('丙庚戊');
  });

  it('回應後所有區塊與版本摘要一次替換，標示消失', async () => {
    const wrapper = await pageWithChart();
    expectText(section(wrapper, 'five-elements-title'), '22.5');
    await choose(wrapper, HIDDEN_STEM_ORDER, 'book');
    await request(1).respond(BOOK);

    expect(wrapper.find(PREVIOUS_NOTE).exists()).toBe(false);
    expect(must(wrapper, '.chart-view').attributes('aria-busy')).toBeUndefined();
    expect(status(wrapper)).toBe('命盤已更新。');
    // US7 #4：巳藏丙戊庚；比肩 1.6、偏印 2.0；土 27.5、金 47.5。
    expect(monthHiddenStems(wrapper)).toBe('丙戊庚');
    const counts = section(wrapper, 'ten-god-counts-title');
    for (const [name, value] of [
      ['比肩', '1.6'],
      ['偏印', '2.0'],
    ] as const) {
      const row = counts.findAll('tbody tr').find((item) => item.find('th').text() === name);
      expect(row?.find('td').text(), name).toBe(value);
    }
    const elements = section(wrapper, 'five-elements-title');
    expectText(elements, '27.5');
    expectText(elements, '47.5');
    expectNoText(elements, '22.5');
    expect(factOf(wrapper, '藏干順序').text()).toBe('書本版（巳藏丙戊庚）');
    expectText(section(wrapper, 'version-title'), BOOK.meta.bazi_version_summary_code);
    expectNoText(section(wrapper, 'version-title'), DEFAULT.meta.bazi_version_summary_code);
    expectWholeChart(wrapper, BOOK);
  });

  it('過程中的每次畫面更新，命盤都整張屬於同一組設定', async () => {
    const wrapper = await pageWithChart();
    const seen: string[] = [];
    const record = (): void => {
      if (!wrapper.find('.chart-view').exists()) return;
      const code = wrapper.text().includes(BOOK.meta.bazi_version_summary_code) ? '新' : '舊';
      const marked = wrapper.find(PREVIOUS_NOTE).exists() ? '，依舊設定' : '';
      seen.push(`摘要${code}、藏干${monthHiddenStems(wrapper)}${marked}`);
    };
    const observer = new MutationObserver(record);
    observer.observe(wrapper.element, { childList: true, subtree: true, characterData: true });
    await choose(wrapper, HIDDEN_STEM_ORDER, 'book');
    await flushPromises();
    await request(1).respond(BOOK);
    observer.disconnect();
    expect([...new Set(seen)]).toEqual(['摘要舊、藏干丙庚戊，依舊設定', '摘要新、藏干丙戊庚']);
  });

  it('US7 #9：改採農曆年界後，年柱、大運方向與年界說明一起更換', async () => {
    const wrapper = await pageWithChart(YEAR_BOUNDARY);
    const yearPillar = () => pillarChars(wrapper, '天干')[0]! + pillarChars(wrapper, '地支')[0]!;
    const direction = () => section(wrapper, 'dayun-title').find('.panel-head').text();
    await choose(wrapper, '#calendar-year-boundary', 'lunar_new_year');
    must(wrapper, PREVIOUS_NOTE);
    expect(yearPillar()).toBe('甲辰');
    expect(direction()).toContain('順行');
    expectText(must(wrapper, '[data-testid="year-boundary"]'), '本盤以立春換年');

    await request(1).respond(LUNAR_NEW_YEAR);
    expect(yearPillar()).toBe('乙巳');
    expect(direction()).toContain('逆行');
    expectText(must(wrapper, '[data-testid="year-boundary"]'), '本盤以農曆正月初一換年');
    expect(factOf(wrapper, '年界').text()).toBe('農曆正月初一換年');
    expectWholeChart(wrapper, LUNAR_NEW_YEAR);
  });

  it('單張與候選命盤互換時也整張替換', async () => {
    const wrapper = await pageWithChart(DEFAULT);
    await choose(wrapper, HIDDEN_STEM_ORDER, 'book');
    await request(1).respond(CANDIDATES);
    expect(wrapper.findAll('[data-testid="candidate-chart"]')).toHaveLength(2);
    expectWholeChart(wrapper, CANDIDATES);
    await choose(wrapper, HIDDEN_STEM_ORDER, 'software');
    must(wrapper, PREVIOUS_NOTE);
    await request(2).respond(DEFAULT);
    expect(wrapper.findAll('[data-testid="candidate-chart"]')).toHaveLength(0);
    expectWholeChart(wrapper, DEFAULT);
  });

  it('原本選的流年不在新命盤的範圍時，改選新命盤的年份', async () => {
    const wrapper = await pageWithChart(DEFAULT);
    await chooseYear(wrapper, 1994);
    await choose(wrapper, HIDDEN_STEM_ORDER, 'book');
    // 2025 年出生的命盤沒有 1994 年。
    await request(1).respond(YEAR_BOUNDARY);
    expect(wrapper.find('[data-testid="liunian-out-of-range"]').exists()).toBe(false);
    must(wrapper, '[data-testid="liunian-detail"]');
  });

  it('改送另一筆出生資料時，舊命盤隱藏，不標成「依舊設定」', async () => {
    const wrapper = await pageWithChart();
    await submitBirth(wrapper, '1991');
    request(1);
    expect(wrapper.find('.chart-view').exists()).toBe(false);
    // 這時再切換設定：舊命盤屬於另一筆出生資料，仍然隱藏。
    await choose(wrapper, HIDDEN_STEM_ORDER, 'book');
    expect(request(2).body.gregorian_date).toEqual({ year: 1991, month: 5, day: 15 });
    expect(request(2).body.bazi_settings?.hidden_stem_order).toBe('book');
    expect(wrapper.find('.chart-view').exists()).toBe(false);
  });
});

describe('只採用最後一次請求（US7 #10）', () => {
  it('請求期間設定仍可切換，較早的請求被中止', async () => {
    const wrapper = await pageWithChart();
    await choose(wrapper, HIDDEN_STEM_ORDER, 'book');
    expect(must(wrapper, HIDDEN_STEM_ORDER).attributes('disabled')).toBeUndefined();
    await choose(wrapper, EARTH_GROWTH, 'water_earth');
    const last = request(2);
    expect(sent[1]!.signal.aborted).toBe(true);
    expect(last.signal.aborted).toBe(false);
    expect(last.body.bazi_settings).toMatchObject({
      hidden_stem_order: 'book',
      earth_growth: 'water_earth',
    });
  });

  it('較早的回應先到：不顯示，舊命盤繼續標「依舊設定」', async () => {
    const wrapper = await pageWithChart();
    await choose(wrapper, HIDDEN_STEM_ORDER, 'book');
    await choose(wrapper, '#bazi-shensha-set', 'extended');
    request(2);
    await sent[1]!.respond(BOOK);
    must(wrapper, PREVIOUS_NOTE);
    expect(monthHiddenStems(wrapper)).toBe('丙庚戊');
    await sent[2]!.respond(EXTENDED);
    expect(wrapper.find(PREVIOUS_NOTE).exists()).toBe(false);
    expectWholeChart(wrapper, EXTENDED);
  });

  it('較早的回應後到：不覆蓋最後一次的命盤', async () => {
    const wrapper = await pageWithChart();
    await choose(wrapper, HIDDEN_STEM_ORDER, 'book');
    await choose(wrapper, '#bazi-shensha-set', 'extended');
    await request(2).respond(EXTENDED);
    await sent[1]!.respond(BOOK);
    expectWholeChart(wrapper, EXTENDED);
    expect(status(wrapper)).toBe('命盤已更新。');
  });
});

describe('切換設定失敗', () => {
  const RATE_LIMITED = {
    error: {
      code: 'BAZI_RATE_LIMITED',
      message: 'rate limited',
      details: null,
      request_id: '00000000-0000-4000-8000-000000000000',
    },
  };

  it('不留下舊設定的命盤；改回設定就能重新排出', async () => {
    const wrapper = await pageWithChart();
    await choose(wrapper, HIDDEN_STEM_ORDER, 'book');
    await request(1).respond(RATE_LIMITED, 429);
    expect(wrapper.find('.chart-view').exists()).toBe(false);
    must(wrapper, '.error-panel[role="alert"]');
    await choose(wrapper, HIDDEN_STEM_ORDER, 'software');
    await request(2).respond(DEFAULT);
    expect(wrapper.find('.error-panel').exists()).toBe(false);
    expectWholeChart(wrapper, DEFAULT);
  });
});
