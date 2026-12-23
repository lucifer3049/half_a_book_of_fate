/**
 * T118（ChartView 與 BaziPage 組合）：命盤總覽、aria-live 宣告、無判斷層內容
 * （FR-058、FR-059、FR-064、FR-067；SC-015；US4 #1、#4、#7）。
 *
 * - ChartView 把後端回應原樣分派給 FR-058 的各區塊元件，不做任何計算。
 * - US4 #4：畫面沒有日主強弱、用神、喜忌、成敗或「怎麼看這張盤」類解讀段落。
 * - BaziPage：命盤載入完成以 aria-live 區域宣告；錯誤以 ErrorPanel（role="alert"）宣告；
 *   命盤旁固定顯示傳統文化提示。
 *
 * 資料來源：`bazi-18-1-default.json`（素材 2.4.6 §18.1）、`bazi-18-1-extended-tongzi.json`、
 * `bazi-late-zi-2024-02-10.json`、`bazi-us6-17-undetermined-main.json`、
 * `errors/BAZI_GENDER_REQUIRED.json`。
 */
import { mount } from '@vue/test-utils';
import { createPinia, setActivePinia, type Pinia } from 'pinia';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import BirthSummary from '../../src/components/bazi/BirthSummary.vue';
import BoundaryNotices from '../../src/components/bazi/BoundaryNotices.vue';
import ChartView from '../../src/components/bazi/ChartView.vue';
import CulturalNotice from '../../src/components/bazi/CulturalNotice.vue';
import DayMasterRoots from '../../src/components/bazi/DayMasterRoots.vue';
import DayunTimeline from '../../src/components/bazi/DayunTimeline.vue';
import ErrorPanel from '../../src/components/bazi/ErrorPanel.vue';
import FiveElementDistribution from '../../src/components/bazi/FiveElementDistribution.vue';
import GejuPanel from '../../src/components/bazi/GejuPanel.vue';
import LiunianViewer from '../../src/components/bazi/LiunianViewer.vue';
import NextModulesNav from '../../src/components/bazi/NextModulesNav.vue';
import PillarsTable from '../../src/components/bazi/PillarsTable.vue';
import RelationsList from '../../src/components/bazi/RelationsList.vue';
import ShenshaList from '../../src/components/bazi/ShenshaList.vue';
import TenGodCounts from '../../src/components/bazi/TenGodCounts.vue';
import VersionSummary from '../../src/components/bazi/VersionSummary.vue';
import { SHICHEN_ONLY, loadFixture } from './us5-support';
import BaziPage from '../../src/pages/BaziPage.vue';
import { useChartStore } from '../../src/stores/chart';

type BaziChartResponse = components['schemas']['BaziChartResponse'];
type ErrorResponse = components['schemas']['ErrorResponse'];

const CHARTS = import.meta.glob<BaziChartResponse>('../fixtures/bazi-*.json', {
  eager: true,
  import: 'default',
});
const DEFAULT = CHARTS['../fixtures/bazi-18-1-default.json']!;
const GENDER_ERROR = Object.values(
  import.meta.glob<ErrorResponse>('../fixtures/errors/BAZI_GENDER_REQUIRED.json', {
    eager: true,
    import: 'default',
  }),
)[0]!;

const FORBIDDEN = [
  '日主強弱',
  '身強',
  '身弱',
  '旺衰',
  '用神',
  '喜神',
  '忌神',
  '喜忌',
  '成敗',
  '清濁',
  '吉凶',
  '怎麼看這張盤',
];
const NOTICE_TEXT = '傳統命理僅供文化參考與自我探索，結果為傾向而非斷言';

let pinia: Pinia;

beforeEach(() => {
  pinia = createPinia();
  setActivePinia(pinia);
  vi.spyOn(globalThis, 'fetch').mockImplementation(() => {
    throw new Error('rendering must not send requests');
  });
});

afterEach(() => {
  vi.restoreAllMocks();
});

function mountChart(response: BaziChartResponse) {
  return mount(ChartView, { props: { response }, global: { plugins: [pinia] } });
}

describe('ChartView（T118）', () => {
  it('把後端回應原樣分派給 FR-058 的各區塊元件', () => {
    const wrapper = mountChart(DEFAULT);
    const chart = DEFAULT.chart!;
    expect(wrapper.findComponent(BirthSummary).props('calendar')).toEqual(DEFAULT.calendar);
    expect(wrapper.findComponent(BirthSummary).props('windowEndUtcOffset')).toBeNull();
    expect(wrapper.findComponent(PillarsTable).props('pillars')).toEqual(chart.pillars);
    expect(wrapper.findComponent(DayMasterRoots).props('dayMasterRoots')).toEqual(
      chart.day_master_roots,
    );
    expect(wrapper.findComponent(TenGodCounts).props('tenGodCounts')).toEqual(chart.ten_god_counts);
    expect(wrapper.findComponent(FiveElementDistribution).props('distribution')).toEqual(
      chart.five_element_distribution,
    );
    expect(wrapper.findComponent(RelationsList).props('relations')).toEqual(chart.relations);
    expect(wrapper.findComponent(RelationsList).props('fuyinMarks')).toEqual(chart.fuyin_marks);
    expect(wrapper.findComponent(ShenshaList).props('shensha')).toEqual(chart.shensha);
    expect(wrapper.findComponent(GejuPanel).props('geju')).toEqual(chart.geju);
    expect(wrapper.findComponent(DayunTimeline).props('dayun')).toEqual(chart.dayun);
    expect(wrapper.findComponent(LiunianViewer).props('liunian')).toEqual(chart.liunian);
    expect(wrapper.findComponent(LiunianViewer).props('dayunSteps')).toEqual(chart.dayun!.steps);
    expect(wrapper.findComponent(BoundaryNotices).props('flags')).toEqual(
      DEFAULT.calendar.boundary_flags,
    );
    expect(wrapper.findComponent(BoundaryNotices).props('extensions')).toEqual(
      chart.boundary_flag_extensions,
    );
    expect(wrapper.findComponent(BoundaryNotices).props('limitations')).toEqual(
      DEFAULT.calendar.limitations,
    );
    expect(wrapper.findComponent(VersionSummary).props('meta')).toEqual(DEFAULT.meta);
    expect(wrapper.findComponent(VersionSummary).props('calendarSettings')).toEqual(
      DEFAULT.calendar.settings_applied,
    );
    expect(wrapper.findComponent(CulturalNotice).props('noticeCodes')).toEqual(
      DEFAULT.meta.notice_codes,
    );
    expect(wrapper.findComponent(NextModulesNav).exists()).toBe(true);
  });

  it('把可能時段終點的偏移傳給出生資料摘要', () => {
    const response = loadFixture(SHICHEN_ONLY.fixture);
    // 合成 fixture 是臺北未時，當日沒有時鐘調整：UTC+8。
    expect(mountChart(response).findComponent(BirthSummary).props('windowEndUtcOffset')).toBe(
      '+08:00',
    );
  });

  it('命盤旁固定顯示傳統文化提示（FR-064）', () => {
    expect(mountChart(DEFAULT).text()).toContain(NOTICE_TEXT);
  });

  it.each(Object.keys(CHARTS))(
    'US4 #4：%s 畫面沒有日主強弱、用神、喜忌、成敗或解讀段落',
    (path) => {
      const wrapper = mountChart(CHARTS[path]!);
      const text = wrapper.text();
      for (const word of FORBIDDEN) expect(text).not.toContain(word);
      expect(wrapper.find('.reading, .readings').exists()).toBe(false);
    },
  );

  it('渲染命盤不發出任何請求', () => {
    mountChart(DEFAULT);
    expect(globalThis.fetch).not.toHaveBeenCalled();
  });
});

describe('BaziPage 組合（T133）', () => {
  function mountPage() {
    return mount(BaziPage, { global: { plugins: [pinia] } });
  }

  it('頁面套用水墨外框：.ink 根元素、header 與 .mod-head 標題區', () => {
    const wrapper = mountPage();
    expect(wrapper.find('.ink').exists()).toBe(true);
    expect(wrapper.find('.ink header').exists()).toBe(true);
    expect(wrapper.find('.mod-head .mod-title h1').text()).toBe('八字命盤');
  });

  it('尚未排盤時不顯示命盤區塊', () => {
    const wrapper = mountPage();
    expect(wrapper.findComponent(ChartView).exists()).toBe(false);
    expect(wrapper.findComponent(ErrorPanel).exists()).toBe(false);
  });

  it('命盤載入完成：顯示 ChartView，並以 aria-live 區域宣告', async () => {
    const wrapper = mountPage();
    const live = wrapper.find('[aria-live="polite"]');
    expect(live.exists()).toBe(true);
    const chart = useChartStore();
    chart.response = DEFAULT;
    chart.status = 'success';
    await wrapper.vm.$nextTick();
    expect(wrapper.findComponent(ChartView).exists()).toBe(true);
    expect(wrapper.find('[aria-live="polite"]').text()).toContain('命盤已更新');
    expect(wrapper.text()).toContain(NOTICE_TEXT);
  });

  it('錯誤：顯示 ErrorPanel 並以 role="alert" 宣告，不顯示命盤', async () => {
    const wrapper = mountPage();
    const chart = useChartStore();
    chart.response = null;
    chart.failure = { status: 422, code: GENDER_ERROR.error.code, details: null };
    chart.status = 'error';
    await wrapper.vm.$nextTick();
    const panel = wrapper.findComponent(ErrorPanel);
    expect(panel.exists()).toBe(true);
    expect(panel.props('code')).toBe('BAZI_GENDER_REQUIRED');
    expect(panel.find('[role="alert"]').text()).toContain('請選擇性別');
    expect(wrapper.findComponent(ChartView).exists()).toBe(false);
  });

  it('頁面說明資料不會被保存', () => {
    expect(mountPage().text()).toContain('不會被保存');
  });
});
