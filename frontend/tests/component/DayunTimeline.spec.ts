/**
 * T117（DayunTimeline）：大運時間軸（FR-058、FR-062、FR-067、FR-068；SC-015；US4 #1、#2；US3 #1、#5）。
 *
 * - 顯示大運方向、起運標籤（精確實歲＋虛歲）、交運日期與童限列；童限列干支只標「童限」。
 * - US4 #2：預設顯示 8 步；切換為 10 步時多出庚寅、辛卯，切回 8 步亦同；切換不呼叫 client
 *   （以 fetch 與 chart store 的 spy 驗證）、不改變其他內容。
 * - 大運表有欄列標頭，寬表格只在自身容器內捲動。
 *
 * 資料來源：`bazi-18-1-default.json`（素材 2.4.6 §18.1 示範命盤，1990-05-15 10:30 Asia/Taipei 男）。
 * 預期值抄自 spec US3 #1（順行；壬午、癸未、甲申、乙酉、丙戌、丁亥、戊子、己丑、庚寅、辛卯）、
 * US4 #1、#2 與 fixture 字面值（起運 7 歲 3 個月 11 天、首步交運 1997-08-26 18:00、虛歲 8）。
 */
import { mount } from '@vue/test-utils';
import { createPinia, setActivePinia, type Pinia } from 'pinia';
import { afterEach, beforeEach, describe, expect, it, vi, type MockInstance } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import DayunTimeline from '../../src/components/bazi/DayunTimeline.vue';
import { useChartStore } from '../../src/stores/chart';
import { useViewPrefsStore } from '../../src/stores/viewPrefs';

type BaziChartResponse = components['schemas']['BaziChartResponse'];

const CHARTS = import.meta.glob<BaziChartResponse>('../fixtures/bazi-*.json', {
  eager: true,
  import: 'default',
});
const DAYUN = CHARTS['../fixtures/bazi-18-1-default.json']!.chart!.dayun!;

const FIRST_EIGHT = ['壬午', '癸未', '甲申', '乙酉', '丙戌', '丁亥', '戊子', '己丑'];
const LAST_TWO = ['庚寅', '辛卯'];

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

  it('預設顯示前 8 步（壬午至己丑），不顯示庚寅、辛卯（US4 #1）', () => {
    expect(shownGanzhi(mountTimeline())).toEqual(FIRST_EIGHT);
  });

  it('每步顯示天干十神與交運日期', () => {
    const rows = stepRows(mountTimeline());
    expect(rows[0]!.text()).toContain('食神');
    expect(rows[0]!.text()).toContain('1997-08-26 18:00');
    expect(rows[1]!.text()).toContain('傷官');
    expect(rows[1]!.text()).toContain('2007-08-26 18:00');
  });

  it('US4 #2：切換為 10 步立即多出庚寅、辛卯，切回 8 步亦同；不呼叫 client', async () => {
    const chart = useChartStore();
    const submitSpy = vi.spyOn(chart, 'submit');
    const prefs = useViewPrefsStore();
    const wrapper = mountTimeline();
    const before = wrapper.find('[data-testid="dayun-qiyun"]').text();

    await wrapper.find('input[type="radio"][value="10"]').setValue(true);
    expect(prefs.dayunStepsShown).toBe(10);
    expect(shownGanzhi(wrapper)).toEqual([...FIRST_EIGHT, ...LAST_TWO]);
    expect(wrapper.find('[data-testid="dayun-qiyun"]').text()).toBe(before);

    await wrapper.find('input[type="radio"][value="8"]').setValue(true);
    expect(prefs.dayunStepsShown).toBe(8);
    expect(shownGanzhi(wrapper)).toEqual(FIRST_EIGHT);

    expect(fetchSpy).not.toHaveBeenCalled();
    expect(submitSpy).not.toHaveBeenCalled();
  });

  it('步數切換控制有可程式判讀的群組標籤，預設勾選 8 步', () => {
    const wrapper = mountTimeline();
    const fieldset = wrapper.find('fieldset');
    expect(fieldset.find('legend').text()).toContain('大運顯示步數');
    const eight = wrapper.find('input[type="radio"][value="8"]').element as HTMLInputElement;
    const ten = wrapper.find('input[type="radio"][value="10"]').element as HTMLInputElement;
    expect(eight.checked).toBe(true);
    expect(ten.checked).toBe(false);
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
