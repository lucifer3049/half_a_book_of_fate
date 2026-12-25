/**
 * T116（GejuPanel）：格局名稱與候選（FR-058、FR-059、FR-064；SC-015；US4 #1；US6 #1、#3–#5、#7）。
 *
 * - 月令立格名稱（七殺格、月劫格）、透干取格與雜氣格候選，名稱旁標「傳統說法」「候選、非定論」。
 * - 元件只對照後端代碼，不做任何判定；不呈現成敗、清濁、用神、喜忌或日主強弱。
 *
 * 資料來源：
 * - `bazi-18-1-default.json`：素材 2.4.6 §18.1 示範命盤（庚午 辛巳 庚辰 辛巳，七殺格）。
 * - `bazi-late-zi-2024-02-10.json`：合成盤 2024-02-10 23:30（月劫格，建祿月劫）。
 * - 透干取格：spec US6 #7 宣統例（丙午 庚寅 壬午 壬寅；寅本氣甲不透、中氣丙透年干 → 偏財格），
 *   依契約 `MonthOrderGeju` 手寫的最小結構。
 * - 雜氣格候選：spec US6 #4 伍廷芳例（壬寅 丁未 己卯 乙亥；偏印〔丁，透月干〕、七殺〔乙，透時干，
 *   亥卯未木局會支〕）與 US6 #5 戊日辰月暫定比肩候選，依契約 `ZaqiCandidate` 手寫。
 */
import { mount } from '@vue/test-utils';
import { describe, expect, it } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import CongEvaluation from '../../src/components/bazi/CongEvaluation.vue';
import GejuEvaluations from '../../src/components/bazi/GejuEvaluations.vue';
import GejuPanel from '../../src/components/bazi/GejuPanel.vue';
import HuaqiEvaluation from '../../src/components/bazi/HuaqiEvaluation.vue';

type BaziChartResponse = components['schemas']['BaziChartResponse'];
type GejuResult = components['schemas']['GejuResult'];

const CHARTS = import.meta.glob<BaziChartResponse>('../fixtures/bazi-*.json', {
  eager: true,
  import: 'default',
});

function gejuOf(name: string): GejuResult {
  const geju = CHARTS[`../fixtures/${name}.json`]?.chart?.geju;
  if (!geju) throw new Error(`fixture ${name} has no geju`);
  return geju;
}

const FORBIDDEN = [
  '成敗',
  '清濁',
  '用神',
  '喜神',
  '忌神',
  '喜忌',
  '日主強弱',
  '旺衰',
  '身強',
  '身弱',
];

/** spec US6 #7 宣統例：透干取格。 */
const TRANSPARENT_STEM_GEJU: GejuResult = {
  month_order: {
    kind: 'named',
    names: ['piancai_ge'],
    category: null,
    basis: {
      month_branch: 2,
      hidden_stem: 2,
      qi_position: 'zhongqi',
      transparent_positions: ['year'],
      ten_god: 'piancai',
      lu_ren_jie_position: null,
    },
    exception_codes: ['TRANSPARENT_STEM_RULE'],
    rule_code: 'GEJU_TRANSPARENT_STEM',
  },
  zaqi_candidates: [],
  cong_evaluations: [],
  huaqi_evaluations: [],
  label_codes: ['TRADITIONAL_TERM', 'CANDIDATE_NOT_CONCLUSION'],
};

/** 戊日午月：月刃格只看刃位，沒有採用藏干。 */
const YUEREN_GEJU: GejuResult = {
  ...TRANSPARENT_STEM_GEJU,
  month_order: {
    kind: 'named',
    names: ['yueren_ge'],
    category: null,
    basis: {
      month_branch: 6,
      hidden_stem: null,
      qi_position: null,
      transparent_positions: [],
      ten_god: null,
      lu_ren_jie_position: 'ren',
    },
    exception_codes: [],
    rule_code: 'GEJU_YUEREN',
  },
};

/** spec US6 #4 伍廷芳例：雜氣格候選（未月）。 */
const ZAQI_GEJU: GejuResult = {
  month_order: {
    kind: 'zaqi',
    names: ['zaqi_ge'],
    category: null,
    basis: {
      month_branch: 7,
      hidden_stem: null,
      qi_position: null,
      transparent_positions: [],
      ten_god: null,
      lu_ren_jie_position: null,
    },
    exception_codes: [],
    rule_code: 'GEJU_ZAQI',
  },
  zaqi_candidates: [
    {
      hidden_stem: 3,
      qi_position: 'zhongqi',
      ten_god: 'pianyin',
      geju_name: 'pianyin_ge',
      material_undefined_name: false,
      grounds: [
        { kind: 'transparent', positions: ['month'], meeting_type: null, meeting_branches: [] },
      ],
      is_provisional: false,
      confidence: 'normal',
    },
    {
      hidden_stem: 1,
      qi_position: 'yuqi',
      ten_god: 'qisha',
      geju_name: 'qisha_ge',
      material_undefined_name: false,
      grounds: [
        { kind: 'transparent', positions: ['hour'], meeting_type: null, meeting_branches: [] },
        {
          kind: 'meeting',
          positions: ['month', 'day', 'hour'],
          meeting_type: 'BRANCH_THREE_HARMONY',
          meeting_branches: [11, 3, 7],
        },
      ],
      is_provisional: false,
      confidence: 'normal',
    },
  ],
  cong_evaluations: [],
  huaqi_evaluations: [],
  label_codes: ['TRADITIONAL_TERM', 'CANDIDATE_NOT_CONCLUSION'],
};

/** spec US6 #5：戊日辰月、辰中藏干都不透、不成局 → 暫定比肩候選、素材未定義格名、低信心。 */
const PROVISIONAL_ZAQI_GEJU: GejuResult = {
  ...ZAQI_GEJU,
  month_order: {
    ...ZAQI_GEJU.month_order,
    basis: { ...ZAQI_GEJU.month_order.basis!, month_branch: 4 },
  },
  zaqi_candidates: [
    {
      hidden_stem: 4,
      qi_position: 'benqi',
      ten_god: 'bijian',
      geju_name: null,
      material_undefined_name: true,
      grounds: [],
      is_provisional: true,
      confidence: 'low',
    },
  ],
};

function mountPanel(geju: GejuResult) {
  return mount(GejuPanel, { props: { geju } });
}

describe('GejuPanel（T116）', () => {
  it('§18.1：月令立格名稱為七殺格，附比劫透干不取格的例外說明', () => {
    const wrapper = mountPanel(gejuOf('bazi-18-1-default'));
    const text = wrapper.text();
    expect(text).toContain('格局名稱與候選');
    expect(text).toContain('七殺格');
    expect(text).toContain('透出的中氣或餘氣為比劫，不據以取格');
  });

  it('格局名稱旁標「傳統說法」與「候選、非定論」（FR-064）', () => {
    const text = mountPanel(gejuOf('bazi-18-1-default')).text();
    expect(text).toContain('傳統說法');
    expect(text).toContain('候選、非定論');
  });

  it('月劫格：顯示格名與「建祿月劫」類別（晚子時合成盤）', () => {
    const text = mountPanel(gejuOf('bazi-late-zi-2024-02-10')).text();
    expect(text).toContain('月劫格');
    expect(text).toContain('建祿月劫');
  });

  it('透干取格：顯示格名、取格例外與透出的藏干和柱位（US6 #7）', () => {
    const text = mountPanel(TRANSPARENT_STEM_GEJU).text();
    expect(text).toContain('偏財格');
    expect(text).toContain('月令本氣不透，以透出者取格');
    expect(text).toContain('丙');
    expect(text).toContain('年柱');
  });

  it('雜氣格：逐筆列出候選格名、十神與透干柱位或會支（US6 #4）', () => {
    const wrapper = mountPanel(ZAQI_GEJU);
    const text = wrapper.text();
    expect(text).toContain('雜氣格');
    const items = wrapper.findAll('[data-testid="zaqi-candidate"]');
    expect(items).toHaveLength(2);
    expect(items[0]!.text()).toContain('偏印格');
    expect(items[0]!.text()).toContain('丁');
    expect(items[0]!.text()).toContain('透干');
    expect(items[0]!.text()).toContain('月柱');
    expect(items[1]!.text()).toContain('七殺格');
    expect(items[1]!.text()).toContain('乙');
    expect(items[1]!.text()).toContain('時柱');
    expect(items[1]!.text()).toContain('會支成局');
    expect(items[1]!.text()).toContain('三合局');
    expect(items[1]!.text()).toContain('亥卯未');
    for (const item of items) expect(item.text()).toContain('候選');
  });

  it('雜氣格暫定候選：標「素材未定義格名」與低信心，不選定主格（US6 #5）', () => {
    const wrapper = mountPanel(PROVISIONAL_ZAQI_GEJU);
    const items = wrapper.findAll('[data-testid="zaqi-candidate"]');
    expect(items).toHaveLength(1);
    expect(items[0]!.text()).toContain('比肩');
    expect(items[0]!.text()).toContain('素材未定義格名');
    expect(items[0]!.text()).toContain('暫定（低信心）');
    expect(wrapper.find('[aria-selected="true"], [aria-current], input:checked').exists()).toBe(
      false,
    );
  });

  it('有「取格藏干」欄位時，說明才提到它（round 19 CODE-002）', () => {
    const NOTE = '採用的藏干列在「取格藏干」';
    for (const geju of [gejuOf('bazi-18-1-default'), TRANSPARENT_STEM_GEJU]) {
      const wrapper = mountPanel(geju);
      expect(wrapper.findAll('dt').map((term) => term.text())).toContain('取格藏干');
      expect(wrapper.get('.chart-note').text()).toContain(NOTE);
    }
    for (const geju of [YUEREN_GEJU, ZAQI_GEJU]) {
      const wrapper = mountPanel(geju);
      expect(wrapper.get('.chart-note').text()).toContain('月令是月柱的地支');
      expect(wrapper.text()).not.toContain('取格藏干');
    }
  });

  it('從格與化氣判定交由 CongEvaluation、HuaqiEvaluation 呈現，傳入後端清單原樣', () => {
    const geju = gejuOf('bazi-us6-17-undetermined-main');
    const wrapper = mount(GejuEvaluations, { props: { geju } });
    const cong = wrapper.findComponent(CongEvaluation);
    expect(cong.exists()).toBe(true);
    expect(cong.props('evaluations')).toEqual(geju.cong_evaluations);
    const huaqi = wrapper.findComponent(HuaqiEvaluation);
    expect(huaqi.exists()).toBe(true);
    expect(huaqi.props('evaluations')).toEqual(geju.huaqi_evaluations);
    // 收在進階資料；直接顯示的區塊只留格局名稱與候選（FR-074）。
    const panel = mountPanel(geju);
    expect(panel.text()).toContain('格局名稱與候選');
    expect(panel.findComponent(CongEvaluation).exists()).toBe(false);
    expect(panel.findComponent(HuaqiEvaluation).exists()).toBe(false);
  });

  it('不呈現成敗、清濁、用神、喜忌或日主強弱（FR-059）', () => {
    for (const geju of [
      gejuOf('bazi-18-1-default'),
      gejuOf('bazi-us6-17-undetermined-main'),
      TRANSPARENT_STEM_GEJU,
      ZAQI_GEJU,
    ]) {
      const text = mountPanel(geju).text() + mount(GejuEvaluations, { props: { geju } }).text();
      for (const word of FORBIDDEN) expect(text).not.toContain(word);
    }
  });
});
