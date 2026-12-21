/**
 * T117（LiunianViewer）：流年檢視（FR-058、FR-062；SC-015；US4 #3；US3 #7、#11、#12、#13）。
 *
 * - 選擇流年範圍內任一年，顯示干支、天干十神、所屬大運分段（起訖時刻與歸屬）與事件。
 * - 天剋地沖分「歲剋日」「日剋歲」兩向顯示；與原局的事件整年另列一次。
 * - 依裝置當前日期預選當年，只影響顯示、不觸發請求。
 *
 * 資料來源：`bazi-18-1-default.json`（素材 2.4.6 §18.1 示範命盤）。預期值抄自 spec US3 #7（2024 甲辰、
 * 偏財、甲庚天干相沖對年干日干、辰辰自刑對日支）、#11（2006 丙戌、歲剋日、無日剋歲）、
 * #12（1994 甲戌、日剋歲、無歲剋日、另列反吟）與 fixture 字面值（1997 換運年：童限段
 * 1997-01-01 00:00 至 1997-08-26 18:00，其後屬第 1 步大運壬午；流年 1990–2097 共 108 年）。
 */
import { mount } from '@vue/test-utils';
import { createPinia, setActivePinia, type Pinia } from 'pinia';
import { afterEach, beforeEach, describe, expect, it, vi, type MockInstance } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import LiunianViewer from '../../src/components/bazi/LiunianViewer.vue';
import { useChartStore } from '../../src/stores/chart';
import { useViewPrefsStore } from '../../src/stores/viewPrefs';

type BaziChartResponse = components['schemas']['BaziChartResponse'];

const CHARTS = import.meta.glob<BaziChartResponse>('../fixtures/bazi-*.json', {
  eager: true,
  import: 'default',
});
const CHART = CHARTS['../fixtures/bazi-18-1-default.json']!.chart!;
const LIUNIAN = CHART.liunian!;
const STEPS = CHART.dayun!.steps;

let pinia: Pinia;
let fetchSpy: MockInstance<typeof fetch>;

beforeEach(() => {
  pinia = createPinia();
  setActivePinia(pinia);
  fetchSpy = vi.spyOn(globalThis, 'fetch').mockImplementation(() => {
    throw new Error('LiunianViewer must not send requests');
  });
});

afterEach(() => {
  vi.useRealTimers();
  vi.restoreAllMocks();
});

function mountViewer() {
  return mount(LiunianViewer, {
    props: { liunian: LIUNIAN, dayunSteps: STEPS },
    global: { plugins: [pinia] },
  });
}

async function selectYear(wrapper: ReturnType<typeof mountViewer>, year: number) {
  await wrapper.find('select#liunian-year').setValue(String(year));
}

function natalSection(wrapper: ReturnType<typeof mountViewer>) {
  const section = wrapper.find('[data-testid="liunian-natal-events"]');
  if (!section.exists()) throw new Error('natal events section not rendered');
  return section;
}

describe('LiunianViewer（T117）', () => {
  it('年份選單有標籤，涵蓋後端回傳的全部流年（1990–2097）', () => {
    const wrapper = mountViewer();
    const select = wrapper.find('select#liunian-year');
    expect(select.exists()).toBe(true);
    expect(wrapper.find('label[for="liunian-year"]').text()).toContain('流年');
    const values = select.findAll('option').map((o) => o.attributes('value'));
    expect(values).toHaveLength(108);
    expect(values[0]).toBe('1990');
    expect(values[107]).toBe('2097');
  });

  it('US3 #11：2006 丙戌，顯示「天剋地沖（歲剋日）」，不顯示「日剋歲」', async () => {
    const wrapper = mountViewer();
    await selectYear(wrapper, 2006);
    const detail = wrapper.find('[data-testid="liunian-detail"]');
    expect(detail.text()).toContain('丙戌');
    expect(detail.text()).toContain('七殺');
    const natal = natalSection(wrapper).text();
    expect(natal).toContain('天剋地沖（歲剋日）');
    expect(natal).not.toContain('天剋地沖（日剋歲）');
    expect(natal).not.toContain('反吟');
    expect(detail.text()).toContain('第 1 步大運');
    expect(detail.text()).toContain('壬午');
  });

  it('US3 #12：1994 甲戌，顯示「天剋地沖（日剋歲）」與反吟並存，不顯示「歲剋日」', async () => {
    const wrapper = mountViewer();
    await selectYear(wrapper, 1994);
    const detail = wrapper.find('[data-testid="liunian-detail"]');
    expect(detail.text()).toContain('甲戌');
    expect(detail.text()).toContain('偏財');
    expect(detail.text()).toContain('童限');
    const natal = natalSection(wrapper).text();
    expect(natal).toContain('天剋地沖（日剋歲）');
    expect(natal).not.toContain('天剋地沖（歲剋日）');
    expect(natal).toContain('反吟');
  });

  it('天剋地沖兩向分欄：各自成為獨立的事件項目', async () => {
    const wrapper = mountViewer();
    await selectYear(wrapper, 1994);
    const items = natalSection(wrapper).findAll('li');
    const tkdc = items.filter((li) => li.text().includes('天剋地沖'));
    expect(tkdc).toHaveLength(1);
    expect(tkdc[0]!.text()).toContain('日剋歲');
  });

  it('US3 #7：2024 甲辰偏財；天干相沖對年柱、日柱，辰辰自刑對日柱，每筆附參與干支與柱位', async () => {
    const wrapper = mountViewer();
    await selectYear(wrapper, 2024);
    const detail = wrapper.find('[data-testid="liunian-detail"]');
    expect(detail.text()).toContain('甲辰');
    expect(detail.text()).toContain('偏財');
    const items = natalSection(wrapper).findAll('li');
    const clashes = items.filter((li) => li.text().includes('天干相沖'));
    expect(clashes).toHaveLength(2);
    expect(clashes[0]!.text()).toContain('庚');
    expect(clashes[0]!.text()).toContain('甲');
    expect(clashes[0]!.text()).toContain('年柱');
    expect(clashes[1]!.text()).toContain('日柱');
    const self = items.filter((li) => li.text().includes('自刑'));
    expect(self).toHaveLength(1);
    expect(self[0]!.text()).toContain('辰');
    expect(self[0]!.text()).toContain('日柱');
  });

  it('US3 #13：換運年 1997 分兩段，各標所屬大運與起訖時刻；原局事件整年只列一次', async () => {
    const wrapper = mountViewer();
    await selectYear(wrapper, 1997);
    const detail = wrapper.find('[data-testid="liunian-detail"]');
    expect(detail.text()).toContain('換運年');
    const segments = wrapper.findAll('[data-testid="liunian-segment"]');
    expect(segments).toHaveLength(2);
    expect(segments[0]!.text()).toContain('1997-01-01 00:00');
    expect(segments[0]!.text()).toContain('1997-08-26 18:00');
    expect(segments[0]!.text()).toContain('童限');
    expect(segments[1]!.text()).toContain('1997-08-26 18:00');
    expect(segments[1]!.text()).toContain('1998-01-01 00:00');
    expect(segments[1]!.text()).toContain('第 1 步大運');
    expect(segments[1]!.text()).toContain('天干五合');
    expect(segments[1]!.text()).toContain('六害');
    for (const segment of segments) expect(segment.text()).not.toContain('六破');
    const natal = natalSection(wrapper);
    expect(natal.findAll('li').filter((li) => li.text().includes('六害'))).toHaveLength(1);
    expect(natal.findAll('li').filter((li) => li.text().includes('六破'))).toHaveLength(1);
  });

  it('依裝置日期預選當年；預選只影響顯示，不觸發請求', async () => {
    vi.useFakeTimers({ toFake: ['Date'] });
    vi.setSystemTime(new Date(2024, 5, 1, 12, 0, 0));
    const chart = useChartStore();
    const submitSpy = vi.spyOn(chart, 'submit');
    const prefs = useViewPrefsStore();
    const wrapper = mountViewer();
    await wrapper.vm.$nextTick();
    expect((wrapper.find('select#liunian-year').element as HTMLSelectElement).value).toBe('2024');
    expect(prefs.selectedLiunianYear).toBe(2024);
    expect(wrapper.find('[data-testid="liunian-detail"]').text()).toContain('甲辰');
    await selectYear(wrapper, 2006);
    expect(prefs.selectedLiunianYear).toBe(2006);
    expect(fetchSpy).not.toHaveBeenCalled();
    expect(submitSpy).not.toHaveBeenCalled();
  });

  it('已有選定年份時沿用，不以當年覆蓋', () => {
    vi.useFakeTimers({ toFake: ['Date'] });
    vi.setSystemTime(new Date(2024, 5, 1, 12, 0, 0));
    useViewPrefsStore().selectLiunianYear(1994);
    const wrapper = mountViewer();
    expect((wrapper.find('select#liunian-year').element as HTMLSelectElement).value).toBe('1994');
  });

  it('沒有吉凶、喜忌或斷言字樣（US4 #3）', async () => {
    const wrapper = mountViewer();
    for (const year of [1994, 1997, 2006, 2024]) {
      await selectYear(wrapper, year);
      for (const word of ['吉凶', '喜忌', '用神', '喜神', '忌神', '大吉', '大凶']) {
        expect(wrapper.text()).not.toContain(word);
      }
    }
  });
});
