/**
 * T116（HuaqiEvaluation）：化氣判定（FR-058、FR-059、FR-064；SC-015；US6 #1、#11）。
 *
 * - 判定標籤明示「候選、非定論」；閘門 (1)–(7) 顯示四態；證據值標「閘門證據值」。
 * - 不以日主強弱的名稱、量表或圖表呈現。
 *
 * 資料來源：
 * - spec US6 #11 孫岳例（戊寅 乙卯 丁未 壬寅，日主丁）：丁壬化木、真化候選；化神木四支藏干
 *   w 3.5、日主同我藏干 w 1.5、化神木 E 4.5；「化神根不被沖合走」列未檢驗；正格備選偏印格。
 *   本 Feature 的 UI fixture 沒有化氣判定的命盤，依契約 `HuaqiEvaluation` 以上列 spec 字面值
 *   手寫最小結構。
 * - `bazi-18-1-default.json`：§18.1 沒有化氣判定（spec US6 #1：庚與辛不成五合）。
 *
 * T324（FR-091；US4 #14）：每道閘門在代號後寫出名稱，名稱抄自 contracts/ui-content.md §10。
 * - `bazi-us5-2-lichun-candidates.json` 交接前：時辰不詳的癸卯 乙丑 戊戌，戊癸隔月柱相合，同一筆
 *   有通過、未通過與無法判定。
 */
import { mount } from '@vue/test-utils';
import { describe, expect, it } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import HuaqiEvaluationView from '../../src/components/bazi/HuaqiEvaluation.vue';
import { squash } from './us5-support';

type BaziChartResponse = components['schemas']['BaziChartResponse'];
type HuaqiEvaluation = components['schemas']['HuaqiEvaluation'];
type GateResult = components['schemas']['GateResult'];

const CHARTS = import.meta.glob<BaziChartResponse>('../fixtures/bazi-*.json', {
  eager: true,
  import: 'default',
});
const DEFAULT_HUAQI = CHARTS['../fixtures/bazi-18-1-default.json']!.chart!.geju!.huaqi_evaluations;

const pass: GateResult = { state: 'pass', values: {}, note_codes: [] };

/** spec US6 #11 孫岳例。 */
const SUN_YUE: HuaqiEvaluation = {
  day_stem: 3,
  partner: { stem: 8, position: 'hour' },
  hua_element: 0,
  label: 'true_hua_candidate',
  gates: {
    1: pass,
    2: pass,
    3: pass,
    4: pass,
    '5a': pass,
    '5b': pass,
    6: pass,
    7: { state: 'pass', values: {}, note_codes: [] },
  },
  values: { hua_root_weight: 3.5, dm_same_element_weight: 1.5, hua_e: 4.5 },
  regular_alternative: { names: ['pianyin_ge'], zaqi: false },
  is_partial: false,
  label_ceiling_applied: false,
  label_codes: ['GATE_EVIDENCE', 'CANDIDATE_NOT_CONCLUSION'],
};

function mountHuaqi(evaluations: readonly HuaqiEvaluation[]) {
  return mount(HuaqiEvaluationView, { props: { evaluations } });
}

describe('HuaqiEvaluation（T116）', () => {
  it('孫岳例：丁壬化木「真化候選」，明示「候選、非定論」與正格備選偏印格（US6 #11）', () => {
    const items = mountHuaqi([SUN_YUE]).findAll('[data-testid="huaqi-evaluation"]');
    expect(items).toHaveLength(1);
    const text = items[0]!.text();
    expect(text).toContain('丁壬化木');
    expect(text).toContain('時柱');
    expect(text).toContain('真化候選');
    expect(text).toContain('候選、非定論');
    expect(text).toContain('正格備選');
    expect(text).toContain('偏印格');
  });

  it('閘門 (1)–(7) 共 8 項逐一顯示狀態', () => {
    const item = mountHuaqi([SUN_YUE]).find('[data-testid="huaqi-evaluation"]');
    const gates = item.findAll('[data-gate]');
    expect(gates.map((g) => g.attributes('data-gate'))).toEqual([
      '1',
      '2',
      '3',
      '4',
      '5a',
      '5b',
      '6',
      '7',
    ]);
    for (const gate of gates) {
      expect(gate.text()).toContain('通過');
      expect(gate.text()).not.toContain('未通過');
    }
  });

  it('閘門四態：未通過、未檢查、無法判定也逐一顯示', () => {
    const variant: HuaqiEvaluation = {
      ...SUN_YUE,
      label: 'false_hua',
      gates: {
        ...SUN_YUE.gates,
        2: { state: 'fail', values: {}, note_codes: [] },
        6: { state: 'not_checked', values: {}, note_codes: [] },
        7: { state: 'undeterminable', values: {}, note_codes: [] },
      },
    };
    const item = mountHuaqi([variant]).find('[data-testid="huaqi-evaluation"]');
    expect(item.text()).toContain('假化');
    expect(item.find('[data-gate="1"]').text()).toContain('通過');
    expect(item.find('[data-gate="2"]').text()).toContain('未通過');
    expect(item.find('[data-gate="6"]').text()).toContain('未檢查');
    expect(item.find('[data-gate="7"]').text()).toContain('無法判定');
  });

  it('化神根、日主同我藏干與化神 E 標為「閘門證據值」（US6 #11）', () => {
    const evidence = mountHuaqi([SUN_YUE]).find('[data-testid="gate-evidence"]');
    expect(evidence.exists()).toBe(true);
    const text = evidence.text();
    expect(text).toContain('閘門證據值');
    expect(text).toContain('3.5');
    expect(text).toContain('1.5');
    expect(text).toContain('4.5');
  });

  it('沒有化氣判定時說明沒有判定，不顯示任何候選（§18.1，US6 #1）', () => {
    expect(DEFAULT_HUAQI).toHaveLength(0);
    const wrapper = mountHuaqi(DEFAULT_HUAQI);
    expect(wrapper.findAll('[data-testid="huaqi-evaluation"]')).toHaveLength(0);
    expect(wrapper.text()).toContain('沒有化氣判定');
  });

  it('不以日主強弱的名稱、量表或圖表呈現（FR-058、FR-059）', () => {
    const wrapper = mountHuaqi([SUN_YUE]);
    for (const word of ['日主強弱', '旺衰', '身強', '身弱', '用神', '喜忌', '成敗', '清濁']) {
      expect(wrapper.text()).not.toContain(word);
    }
    expect(
      wrapper
        .find('meter, progress, svg, canvas, [role="meter"], [role="progressbar"], .track, .fill')
        .exists(),
    ).toBe(false);
  });
});

describe('閘門名稱（T324；FR-091；US4 #14）', () => {
  /** 第一筆判定各道閘門的文字，依畫面次序。 */
  function gatesShown(wrapper: ReturnType<typeof mountHuaqi>): string[] {
    return wrapper
      .find('[data-testid="huaqi-evaluation"]')
      .findAll('[data-gate]')
      .map((gate) => squash(gate.text()));
  }

  it('孫岳例：八道閘門依序寫代號、名稱與狀態', () => {
    expect(gatesShown(mountHuaqi([SUN_YUE]))).toEqual(
      [
        '(1) 緊貼五合：通過',
        '(2) 化神得令或成局：通過',
        '(3) 化神有引：通過',
        '(4) 化神通根達門檻：通過',
        '(5a) 日主在年、日、時支的根合計不超過門檻，也無祿刃根：通過',
        '(5b) 化神五行分達門檻：通過',
        '(6) 無剋化神之字：通過',
        '(7) 無緊貼爭合妒合：通過',
      ].map(squash),
    );
  });

  it('時辰不詳：無法判定的閘門仍寫名稱，後接原因', () => {
    const { geju, undetermined_fields: undeterminedFields } = CHARTS[
      '../fixtures/bazi-us5-2-lichun-candidates.json'
    ]!.candidates!.find(({ condition }) => condition === 'before_transition')!.chart;
    const wrapper = mount(HuaqiEvaluationView, {
      props: { evaluations: geju!.huaqi_evaluations, undeterminedFields },
    });
    expect(gatesShown(wrapper)).toEqual(
      [
        '(1) 緊貼五合：未通過',
        '(2) 化神得令或成局：未通過',
        '(3) 化神有引：通過',
        '(4) 化神通根達門檻：無法判定（時辰不詳）',
        '(5a) 日主在年、日、時支的根合計不超過門檻，也無祿刃根：無法判定（時辰不詳）',
        '(5b) 化神五行分達門檻：無法判定（時辰不詳）',
        '(6) 無剋化神之字：無法判定（時辰不詳）',
        '(7) 無緊貼爭合妒合：通過',
      ].map(squash),
    );
  });

  it('未檢查的閘門也寫名稱', () => {
    const notChecked: GateResult = { state: 'not_checked', values: {}, note_codes: [] };
    const gates = { ...SUN_YUE.gates, '5a': notChecked };
    expect(gatesShown(mountHuaqi([{ ...SUN_YUE, gates }]))[4]).toBe(
      squash('(5a) 日主在年、日、時支的根合計不超過門檻，也無祿刃根：未檢查'),
    );
  });
});
