/**
 * T117（DayunTimeline）：大運時間軸（FR-058、FR-062、FR-067、FR-068；SC-015；US4 #1、#2；US3 #1、#5）。
 *
 * - 顯示大運方向、起運標籤（精確實歲＋虛歲）、交運日期與童限列；童限列干支只標「童限」。
 * - US4 #2（第十六、二十輪改寫）：10 步一次列出，沒有步數切換；另有「全部」「童限」。選擇只改流年清單、
 *   選定的流年、當步大運與流年，以及該步的事件，不呼叫 client（以 fetch 與 chart store 的 spy 驗證）、不改其他內容。
 * - 大運表有欄列標頭，寬表格只在自身容器內捲動。
 *
 * 資料來源：`bazi-18-1-default.json`（素材 2.4.6 §18.1 示範命盤，1990-05-15 10:30 Asia/Taipei 男）。
 * 預期值抄自 spec US3 #1（順行；壬午、癸未、甲申、乙酉、丙戌、丁亥、戊子、己丑、庚寅、辛卯）、
 * US4 #1、#2 與 fixture 字面值（起運 7 歲 3 個月 11 天、首步交運 1997-08-26 18:00、虛歲 8）。
 *
 * T146（FR-038、FR-039、FR-060；US5 #1、#3、#6）：起運與交運只知範圍、日主不明、整段大運無法判定。
 * 以 ChartView 掛載 US5 合成 fixture（tasks T145）。交運界限抄自 spec US5 #1、#6；起運歲數手算：
 * 小暑 1996-07-07 04:00 距出生窗口首尾（06-18 00:00、23:59）為 19 日 4 時、18 日 4 時 1 分，
 * 三日折一年，得 6 歲 4 個月 20 天與 6 歲 0 個月 20 天。
 *
 * T322（FR-037、FR-060、FR-062、FR-089；US4 #2、US10 #12；contracts/ui-content.md §10）：選定的一步與原局的事件。
 * 18.1 第 3 步的八筆抄自 US10 #12；其餘依素材的合沖刑害破對照手算，見各測試。
 */
import { mount } from '@vue/test-utils';
import { createPinia, setActivePinia, type Pinia } from 'pinia';
import { afterEach, beforeEach, describe, expect, it, vi, type MockInstance } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import DayunTimeline from '../../src/components/bazi/DayunTimeline.vue';
import { useChartStore } from '../../src/stores/chart';
import {
  COMPLETE,
  DAY_UNDETERMINED,
  DIGEST_CASE,
  HOUR_UNKNOWN,
  MONTH_PILLAR_ONLY,
  SHICHEN_ONLY,
  chooseLuck,
  expectBefore,
  expectNoText,
  expectText,
  factOf,
  mountCase,
  must,
  section,
  squash,
  type ChartCase,
  type Scope,
} from './us5-support';

type BaziChartResponse = components['schemas']['BaziChartResponse'];

const CHARTS = import.meta.glob<BaziChartResponse>('../fixtures/bazi-*.json', {
  eager: true,
  import: 'default',
});
const DAYUN = CHARTS['../fixtures/bazi-18-1-default.json']!.chart!.dayun!;

const TEN_STEPS = ['壬午', '癸未', '甲申', '乙酉', '丙戌', '丁亥', '戊子', '己丑', '庚寅', '辛卯'];
const STEP_EVENTS = '[data-testid="dayun-step-events"]';

let pinia: Pinia;
let fetchSpy: MockInstance<typeof fetch>;

beforeEach(() => {
  pinia = createPinia();
  setActivePinia(pinia);
  fetchSpy = vi.spyOn(globalThis, 'fetch').mockImplementation(() => {
    throw new Error('DayunTimeline must not send requests');
  });
});

afterEach(() => {
  vi.useRealTimers();
  vi.restoreAllMocks();
});

function mountTimeline() {
  return mount(DayunTimeline, { props: { dayun: DAYUN }, global: { plugins: [pinia] } });
}

function stepRows(wrapper: ReturnType<typeof mountTimeline>) {
  return wrapper.findAll('tbody tr[data-step]');
}

function shownGanzhi(wrapper: ReturnType<typeof mountTimeline>): string[] {
  return stepRows(wrapper).map((row) => row.find('th').text());
}

describe('DayunTimeline（T117）', () => {
  it('顯示大運方向與起運標籤：精確實歲＋交運日期＋虛歲（US3 #5、US4 #1）', () => {
    const text = mountTimeline().text();
    expect(text).toContain('順行');
    expect(text).toContain('7 歲 3 個月 11 天起運');
    expect(text).toContain('1997-08-26 18:00');
    expect(text).toContain('虛歲 8');
    expect(text).toContain('虛歲以西元年計，與農曆正月初一換歲可能相差');
  });

  it('童限列獨立一列，干支欄只標「童限」，不以月柱干支填入（US3 #5）', () => {
    const wrapper = mountTimeline();
    const row = wrapper.find('tbody tr[data-testid="childhood-row"]');
    expect(row.exists()).toBe(true);
    const text = row.text();
    expect(row.find('th').text()).toBe('童限');
    expect(text).not.toContain('辛巳');
    expect(text).toContain('1990-05-15');
    expect(text).toContain('1997-08-26 18:00');
    expect(text).toContain('0 歲');
    expect(text).toContain('7 歲 3 個月 11 天');
    expect(text).toContain('1990');
    expect(text).toContain('1997');
  });

  it('一次列出 10 步（壬午至辛卯），沒有步數切換（US4 #1）', () => {
    const wrapper = mountTimeline();
    expect(shownGanzhi(wrapper)).toEqual(TEN_STEPS);
    expect(wrapper.text()).not.toContain('大運顯示步數');
    const names = wrapper.findAll('input').map((input) => input.attributes('name'));
    expect(new Set(names).size).toBe(1);
  });

  it('每步顯示天干十神與交運日期', () => {
    const rows = stepRows(mountTimeline());
    expect(rows[0]!.text()).toContain('食神');
    expect(rows[0]!.text()).toContain('1997-08-26 18:00');
    expect(rows[1]!.text()).toContain('傷官');
    expect(rows[1]!.text()).toContain('2007-08-26 18:00');
  });

  it('US4 #2：選擇一步只改流年、當步大運與流年，以及該步的事件；大運內容不變，不呼叫 client', async () => {
    const chart = useChartStore();
    const spies = [vi.spyOn(chart, 'submit'), vi.spyOn(chart, 'applySettings')];
    const { scope } = mountCase(COMPLETE, pinia);
    const dayun = section(scope, 'dayun-title');
    const table = must(dayun, '.dayun__table tbody').text();
    const qiyun = must(dayun, '[data-testid="dayun-qiyun"]').text();
    const relations = section(scope, 'relations-title').html();

    await chooseLuck(scope, '3');
    // 第 3 步甲申：2017-08-26 至 2027-08-26（首步 1997 年，每步十年）。
    const years = section(scope, 'liunian-title').findAll('select option');
    expect(years.map((option) => option.attributes('value'))).toEqual(
      Array.from({ length: 11 }, (_, i) => String(2017 + i)),
    );
    expectText(must(dayun, STEP_EVENTS), '第 3 步大運（甲申）與原局的事件');
    expect(must(dayun, '.dayun__table tbody').text()).toBe(table);
    expect(must(dayun, '[data-testid="dayun-qiyun"]').text()).toBe(qiyun);
    expect(section(scope, 'relations-title').html()).toBe(relations);

    expect(fetchSpy).not.toHaveBeenCalled();
    for (const spy of spies) expect(spy).not.toHaveBeenCalled();
  });

  it('選擇控制有可程式判讀的群組標籤：「全部」「童限」與 10 步', () => {
    const fieldset = must(mountTimeline(), 'fieldset');
    expect(must(fieldset, 'legend').text()).toBe('選擇大運');
    const labels = fieldset.findAll('label').map((label) => squash(label.text()));
    expect(labels).toHaveLength(12);
    expect(labels[0]).toBe('全部');
    expect(labels[1]).toContain('童限');
    TEN_STEPS.forEach((ganzhi, index) => expect(labels[index + 2]).toContain(ganzhi));
    expect(fieldset.findAll('input').map((input) => input.attributes('value'))).toEqual([
      'all',
      'childhood',
      ...Array.from({ length: 10 }, (_, i) => String(i + 1)),
    ]);
  });

  it('大運表有欄列標頭，且表格只在自身容器內捲動（FR-067、FR-068）', () => {
    const wrapper = mountTimeline();
    const table = wrapper.find('table');
    expect(table.exists()).toBe(true);
    expect(table.findAll('thead th[scope="col"]').length).toBeGreaterThan(0);
    for (const row of stepRows(wrapper)) {
      expect(row.find('th[scope="row"]').exists()).toBe(true);
    }
    expect(table.element.parentElement?.classList.contains('table-scroll')).toBe(true);
  });

  it('不含喜忌、吉凶或小運', () => {
    const text = mountTimeline().text();
    for (const word of ['喜忌', '吉凶', '用神', '小運']) expect(text).not.toContain(word);
  });
});

describe('起運與交運只知範圍（T146；FR-039；US5 #1、#6）', () => {
  const RANGE_NOTE = '[data-testid="dayun-range-note"]';

  function dayunOf(testCase: ChartCase) {
    return section(mountCase(testCase, pinia).scope, 'dayun-title');
  }

  /** 大運表某列在 `column` 欄的格子；第一欄是列標頭，不計入 td。 */
  function cellOf(dayun: Scope, row: string, column: string) {
    const headers = dayun.findAll('.dayun__table thead th').map((header) => header.text());
    expect(headers).toContain(column);
    return must(dayun, row).findAll('td')[headers.indexOf(column) - 1]!;
  }

  /** 格子裡的文字分成 `lines`，每一行各自成為一個元素。 */
  function expectLines(cell: Scope, lines: readonly string[]): void {
    expect(squash(cell.text())).toBe(squash(lines.join('')));
    const texts = cell.findAll('*').map((element) => squash(element.text()));
    for (const line of lines) expect(texts).toContain(squash(line));
  }

  it('起運與首步交運寫成「最早～最晚」', () => {
    const dayun = dayunOf(HOUR_UNKNOWN);
    expect(squash(factOf(dayun, '起運').text())).toBe(
      squash('6 歲 0 個月 20 天～6 歲 4 個月 20 天起運'),
    );
    expect(squash(factOf(dayun, '首步交運').text())).toBe(
      squash('2002-07-09 01:00～2002-11-07 00:00'),
    );
  });

  it('實歲的起訖不唯一時分「起」「迄」兩行；童限的起點固定是 0 歲', () => {
    const dayun = dayunOf(HOUR_UNKNOWN);
    expectLines(cellOf(dayun, 'tr[data-step="1"]', '實歲'), [
      '起 6 歲 0 個月 20 天～6 歲 4 個月 20 天',
      '迄 16 歲 0 個月 20 天～16 歲 4 個月 20 天',
    ]);
    expectLines(cellOf(dayun, '[data-testid="childhood-row"]', '實歲'), [
      '起 0 歲 0 個月 0 天',
      '迄 6 歲 0 個月 20 天～6 歲 4 個月 20 天',
    ]);
  });

  it('交運欄與第 10 步結束時刻的上下界用「～」，起訖用「至」', () => {
    const dayun = dayunOf(HOUR_UNKNOWN);
    expect(squash(cellOf(dayun, 'tr[data-step="1"]', '交運').text())).toBe(
      squash('2002-07-09 01:00～2002-11-07 00:00'),
    );
    expect(squash(cellOf(dayun, '[data-testid="childhood-row"]', '交運').text())).toBe(
      squash('1996-06-18 至 2002-07-09 01:00～2002-11-07 00:00'),
    );
    expectText(dayun, '第 10 步結束於 2102-07-09 01:00～2102-11-07 00:00');
  });

  it('虛歲與年份的上下界也用「～」，不與起訖的連接號混淆', () => {
    // 1979 年出生，首步交運跨 1981、1982 年：虛歲 3 或 4，十年後 13 或 14。
    const dayun = dayunOf(DAY_UNDETERMINED);
    expectText(factOf(dayun, '虛歲'), '虛歲 3～4');
    const age = cellOf(dayun, 'tr[data-step="1"]', '虛歲');
    expectText(age, '3～4');
    expectText(age, '13～14');
    const years = cellOf(dayun, 'tr[data-step="1"]', '年份');
    expectText(years, '1981～1982');
    expectText(years, '1991～1992');
  });

  it.each([
    { testCase: HOUR_UNKNOWN, first: '2002-07-09 01:00～2002-11-07 00:00' },
    { testCase: SHICHEN_ONLY, first: '2024-02-04 14:00～2024-02-14 14:00' },
  ])('$testCase.title：表格之前說明只列最早與最晚', ({ testCase, first }) => {
    const dayun = dayunOf(testCase);
    expectText(factOf(dayun, '首步交運'), first);
    const note = must(dayun, RANGE_NOTE);
    expect(squash(note.text())).toBe(
      '出生時間只知範圍，起運與交運只列最早與最晚；實際時刻落在兩者之間。',
    );
    expectBefore(note, must(dayun, 'table'));
  });

  it('完整命盤維持單一值：沒有範圍說明，實歲仍是一行「… 至 …」', () => {
    const dayun = dayunOf(COMPLETE);
    expect(squash(factOf(dayun, '起運').text())).toBe(squash('7 歲 3 個月 11 天起運'));
    expect(squash(factOf(dayun, '首步交運').text())).toBe(squash('1997-08-26 18:00'));
    expect(squash(cellOf(dayun, 'tr[data-step="1"]', '實歲').text())).toBe(
      squash('7 歲 3 個月 11 天 至 17 歲 3 個月 11 天'),
    );
    expect(dayun.findAll(RANGE_NOTE)).toHaveLength(0);
    expectNoText(dayun, '～');
  });

  it('日主不明：天干與藏干十神寫無法判定，藏干照列；童限列的「—」不變（US5 #3）', () => {
    // 第 1 步辛未，未藏己丁乙。
    const dayun = dayunOf(DAY_UNDETERMINED);
    const step = 'tr[data-step="1"]';
    expect(must(dayun, `${step} th`).text()).toBe('辛未');
    const stem = cellOf(dayun, step, '天干十神');
    expect(squash(stem.text())).toBe('無法判定（夏令時間使日期不唯一）');
    expect(stem.findAll('[data-undetermined="/dayun/steps/0/stem_ten_god"]')).toHaveLength(1);
    const hidden = cellOf(dayun, step, '藏干十神');
    for (const name of ['己', '丁', '乙']) expectText(hidden, name);
    expect(squash(must(hidden, '[data-undetermined="/dayun/steps/0/hidden_stems"]').text())).toBe(
      '十神無法判定（夏令時間使日期不唯一）',
    );
    expect(hidden.text().split('無法判定')).toHaveLength(2);
    expect(cellOf(dayun, '[data-testid="childhood-row"]', '天干十神').text()).toBe('—');
  });

  it('大運方向無法判定：只留標題與原因，沒有大運表與選擇控制（US5 #3）', () => {
    const dayun = dayunOf(MONTH_PILLAR_ONLY);
    expect(must(dayun, 'h2').text()).toBe('大運');
    expectText(dayun, '大運無法判定');
    expectText(dayun, '原因：大運方向無法判定（夏令時間使日期不唯一）');
    expect(dayun.findAll('table, fieldset')).toHaveLength(0);
    expect(dayun.findAll(RANGE_NOTE)).toHaveLength(0);
  });
});

describe('整歲簡法只知範圍（T149；FR-031、FR-039；US5 #9）', () => {
  /** 「起運顯示」的開關到 US7（T163）才有，fixture 都沒有這個標籤，所以填進複本。 */
  function dayunWithShorthand(label: components['schemas']['ShorthandLabel'] | null) {
    const { scope } = mountCase(HOUR_UNKNOWN, pinia, ({ dayun }) => {
      dayun!.qiyun.shorthand_label = label;
    });
    return section(scope, 'dayun-title');
  }

  it('上下界寫成「最早～最晚」，並註明只作標籤', () => {
    // 界限抄自 spec US5 #9。
    const dayun = dayunWithShorthand({
      years: { earliest: 7, latest: 8, is_unique: false },
      note_code: 'WHOLE_YEAR_SHORTHAND',
    });
    expect(squash(factOf(dayun, '整歲簡法').text())).toBe(squash('7～8 歲（整歲簡法，只作標籤）'));
  });

  it('沒有這個標籤時不列「整歲簡法」', () => {
    const dayun = dayunWithShorthand(null);
    expectText(factOf(dayun, '起運'), '6 歲 0 個月 20 天～6 歲 4 個月 20 天起運');
    expectNoText(dayun, '整歲簡法');
  });
});

describe('選擇、十年與流年明細的位置（T272；FR-083；ui-content §4）', () => {
  it('選擇之下依序是這一步的事件、十年的表、流年明細、大運總表', () => {
    vi.useFakeTimers({ toFake: ['Date'] });
    vi.setSystemTime(new Date(2026, 11, 25, 12, 0, 0));
    const dayun = section(mountCase(COMPLETE, pinia).scope, 'dayun-title');
    const order = [
      must(dayun, '[data-testid="dayun-qiyun"]'),
      must(dayun, 'fieldset'),
      must(dayun, STEP_EVENTS),
      must(dayun, '[data-testid="luck-years"]'),
      must(dayun, '[data-testid="liunian-detail"]'),
      must(dayun, '.dayun__table'),
    ];
    order.slice(1).forEach((current, index) => expectBefore(order[index]!, current));
    // 大運總表不再包一層收合：全部展開後就看得到（SC-030）。
    expect(must(dayun, '.dayun__table').element.closest('details')).toBe(
      dayun.element.closest('details'),
    );
  });
});

describe('選定的大運與原局的事件（T322；FR-060、FR-089；US10 #12）', () => {
  const BASIS_NOTE = '[data-testid="basis-note"]';

  /** 選一步，回傳那一步的事件區。 */
  async function chooseStep(scope: Scope, step: number) {
    await chooseLuck(scope, String(step));
    return must(section(scope, 'dayun-title'), STEP_EVENTS);
  }

  function itemTexts(events: Scope): string[] {
    return events.findAll('li').map((item) => squash(item.text()));
  }

  it('第 3 步甲申恰有八筆，不呼叫 client（US10 #12）', async () => {
    const { scope } = mountCase(COMPLETE, pinia);
    const events = await chooseStep(scope, 3);
    expect(squash(must(events, 'h3').text())).toBe(squash('第 3 步大運（甲申）與原局的事件'));
    expect(itemTexts(events)).toEqual([
      '天干相沖：大運甲、年干庚',
      '天干相沖：大運甲、日干庚',
      '地支六合：大運申、月支巳',
      '地支六合：大運申、時支巳',
      '三刑（兩兩）：大運申、月支巳',
      '三刑（兩兩）：大運申、時支巳',
      '六破：大運申、月支巳',
      '六破：大運申、時支巳',
    ]);
    expect(events.findAll(BASIS_NOTE)).toHaveLength(0);
    expect(fetchSpy).not.toHaveBeenCalled();
  });

  it('次序照後端回應，不自行排序（合成，事件倒序的複本）', async () => {
    const { scope } = mountCase(COMPLETE, pinia, ({ dayun }) => {
      dayun!.steps[2]!.events.reverse();
    });
    const texts = itemTexts(await chooseStep(scope, 3));
    expect(texts).toHaveLength(8);
    expect(texts[0]).toBe('六破：大運申、時支巳');
    expect(texts.at(-1)).toBe('天干相沖：大運甲、年干庚');
  });

  it('改選第 4 步乙酉，標題與事件一起更換', async () => {
    // 乙庚五合、乙辛相沖、辰酉六合、巳酉生半合；原局庚午、辛巳、庚辰、辛巳。
    const { scope } = mountCase(COMPLETE, pinia);
    await chooseStep(scope, 3);
    const events = await chooseStep(scope, 4);
    expect(squash(must(events, 'h3').text())).toBe(squash('第 4 步大運（乙酉）與原局的事件'));
    expect(itemTexts(events)).toEqual([
      '天干五合：大運乙、年干庚',
      '天干五合：大運乙、日干庚',
      '天干相沖：大運乙、月干辛',
      '天干相沖：大運乙、時干辛',
      '地支六合：大運酉、日支辰',
      '生半合：大運酉、月支巳',
      '生半合：大運酉、時支巳',
    ]);
  });

  it.each([
    { name: '童限', luck: 'childhood' },
    { name: '全部', luck: 'all' },
  ])('改選「$name」就不列大運的事件', async ({ luck }) => {
    const { scope } = mountCase(COMPLETE, pinia);
    await chooseStep(scope, 3);
    await chooseLuck(scope, luck);
    expect(scope.findAll(STEP_EVENTS)).toHaveLength(0);
  });

  it.each([
    { step: 1, ganzhi: '丁巳' },
    { step: 4, ganzhi: '庚申' },
  ])('第 $step 步$ganzhi 與原局沒有事件時寫明沒有', async ({ step, ganzhi }) => {
    // 原局戊辰、丙辰、庚戌、己卯。
    const { scope } = mountCase(DIGEST_CASE, pinia);
    const events = await chooseStep(scope, step);
    expect(squash(events.text())).toBe(
      squash(`第 ${step} 步大運（${ganzhi}）與原局的事件 沒有與原局的事件。`),
    );
  });

  it('缺時柱：先寫只依已知的柱，再列事件', async () => {
    // 原局丙子、甲午、丙戌；乙未的乙與丙、甲不成五合或相沖。
    const { scope } = mountCase(HOUR_UNKNOWN, pinia);
    const events = await chooseStep(scope, 1);
    const note = must(events, BASIS_NOTE);
    expect(squash(note.text())).toBe('僅依已知的柱判定，未含時柱。');
    expect(itemTexts(events)).toEqual([
      '地支六合：大運未、月支午',
      '六害：大運未、年支子',
      '三刑（兩兩）：大運未、日支戌',
      '六破：大運未、日支戌',
    ]);
    expectBefore(must(events, 'h3'), note);
    expectBefore(note, must(events, 'li'));
  });

  it('缺柱而已知的柱沒有事件：寫明只是已知的柱沒有', async () => {
    // 只知己未、壬申；第 1 步辛未與兩柱都沒有合沖刑害破。
    const { scope } = mountCase(DAY_UNDETERMINED, pinia);
    const events = await chooseStep(scope, 1);
    expect(squash(events.text())).toBe(
      squash(`第 1 步大運（辛未）與原局的事件
        僅依已知的柱判定，未含日柱、時柱。
        已知的柱沒有與這一步大運的事件。`),
    );
  });
});
