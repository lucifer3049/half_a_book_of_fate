/**
 * T116（CongEvaluation）：從格判定（FR-058、FR-059、FR-064；SC-015；US4 #1；US6 #1、#17）。
 *
 * - 判定標籤明示「候選、非定論」；依後端清單逐筆列出所從候選與主從狀態，未定主從時逐筆並列，
 *   不預選、不合併。
 * - 各閘門 (a)–(g) 顯示四態（通過、未通過、未檢查、無法判定）。
 * - F、E、占比標為「閘門證據值」，不以日主強弱的名稱、量表或圖表呈現。
 *
 * 資料來源：
 * - `bazi-18-1-default.json`：§18.1 示範命盤；預期值抄自 spec US6 #1（不入從、所從火 E 3.0、
 *   F＝2.3、(a)(b)(e) 通過、(c)(d)(f)(g) 未通過、火占 29.7%、扶助占比 63.6%）。
 * - `bazi-us6-17-undetermined-main.json`：spec US6 #17 合成盤甲子 己巳 丙子 己丑（土 E 3.3 從食傷
 *   真從候選、水 E 2.9 從官殺不入從、不定主從）。
 * - 四態中「未檢查」「無法判定」：以 US6 #17 第一筆為底，手改兩個閘門狀態的合成資料。
 *
 * T324（FR-091；US4 #14）：每道閘門在代號後寫出名稱，名稱抄自 contracts/ui-content.md §10。
 * - `bazi-us5-1-hour-unknown.json`：時辰不詳的丙子 甲午 丙戌，同一筆有通過、未通過與無法判定。
 */
import { mount } from '@vue/test-utils';
import { describe, expect, it } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import CongEvaluationView from '../../src/components/bazi/CongEvaluation.vue';
import { squash } from './us5-support';

type BaziChartResponse = components['schemas']['BaziChartResponse'];
type CongEvaluation = components['schemas']['CongEvaluation'];

const CHARTS = import.meta.glob<BaziChartResponse>('../fixtures/bazi-*.json', {
  eager: true,
  import: 'default',
});

function congOf(name: string): CongEvaluation[] {
  const geju = CHARTS[`../fixtures/${name}.json`]?.chart?.geju;
  if (!geju) throw new Error(`fixture ${name} has no geju`);
  return geju.cong_evaluations;
}

const DEFAULT_CONG = congOf('bazi-18-1-default');
const UNDETERMINED_CONG = congOf('bazi-us6-17-undetermined-main');

function mountCong(evaluations: readonly CongEvaluation[]) {
  return mount(CongEvaluationView, { props: { evaluations } });
}

function gateState(item: ReturnType<ReturnType<typeof mountCong>['find']>, gate: string): string {
  const row = item.find(`[data-gate="${gate}"]`);
  if (!row.exists()) throw new Error(`gate ${gate} not rendered`);
  return row.text();
}

describe('CongEvaluation（T116）', () => {
  it('§18.1：從官殺「不入從」，判定標籤旁明示「候選、非定論」與正格備選七殺格', () => {
    const wrapper = mountCong(DEFAULT_CONG);
    const items = wrapper.findAll('[data-testid="cong-evaluation"]');
    expect(items).toHaveLength(1);
    const text = items[0]!.text();
    expect(text).toContain('從官殺');
    expect(text).toContain('不入從');
    expect(text).toContain('候選、非定論');
    expect(text).toContain('單一所從');
    expect(text).toContain('正格備選');
    expect(text).toContain('七殺格');
  });

  it('§18.1：閘門 (a)–(g) 依後端狀態顯示（US6 #1）', () => {
    const item = mountCong(DEFAULT_CONG).find('[data-testid="cong-evaluation"]');
    expect(gateState(item, 'a')).toContain('通過');
    expect(gateState(item, 'b')).toContain('通過');
    expect(gateState(item, 'c')).toContain('未通過');
    expect(gateState(item, 'd')).toContain('未通過');
    expect(gateState(item, 'e')).toContain('通過');
    expect(gateState(item, 'f')).toContain('未通過');
    expect(gateState(item, 'g')).toContain('未通過');
    expect(gateState(item, 'a')).not.toContain('未通過');
    expect(gateState(item, 'e')).not.toContain('未通過');
  });

  it('§18.1：F、E、占比標為「閘門證據值」（US4 #1、US6 #1）', () => {
    const item = mountCong(DEFAULT_CONG).find('[data-testid="cong-evaluation"]');
    const evidence = item.find('[data-testid="gate-evidence"]');
    expect(evidence.exists()).toBe(true);
    const text = evidence.text();
    expect(text).toContain('閘門證據值');
    expect(text).toContain('F');
    expect(text).toContain('2.3');
    expect(text).toContain('E');
    expect(text).toContain('火');
    expect(text).toContain('3.0');
    expect(text).toContain('29.7%');
    expect(text).toContain('63.6%');
  });

  it('不以日主強弱的名稱、量表或圖表呈現（FR-058、FR-059）', () => {
    for (const evaluations of [DEFAULT_CONG, UNDETERMINED_CONG]) {
      const wrapper = mountCong(evaluations);
      const text = wrapper.text();
      for (const word of ['日主強弱', '旺衰', '身強', '身弱', '用神', '喜忌', '成敗', '清濁']) {
        expect(text).not.toContain(word);
      }
      expect(
        wrapper
          .find('meter, progress, svg, canvas, [role="meter"], [role="progressbar"], .track, .fill')
          .exists(),
      ).toBe(false);
    }
  });

  it('US6 #17 未定主從：依後端次序逐筆並列，各自標主從未定，不預選、不合併', () => {
    const wrapper = mountCong(UNDETERMINED_CONG);
    const items = wrapper.findAll('[data-testid="cong-evaluation"]');
    expect(items).toHaveLength(2);
    expect(items[0]!.text()).toContain('從食傷');
    expect(items[0]!.text()).toContain('真從候選');
    expect(items[0]!.text()).toContain('3.3');
    expect(items[1]!.text()).toContain('從官殺');
    expect(items[1]!.text()).toContain('不入從');
    expect(items[1]!.text()).toContain('2.9');
    for (const item of items) {
      expect(item.text()).toContain('主從未定（逐筆並列）');
      expect(item.text()).toContain('候選、非定論');
      expect(item.findAll('[data-gate]')).toHaveLength(7);
    }
    expect(
      wrapper
        .find('[aria-selected="true"], [aria-current], [aria-checked="true"], input, select')
        .exists(),
    ).toBe(false);
  });

  it('US6 #17：第一筆閘門全部通過，第二筆 (b)(c)(e)(f) 未通過', () => {
    const items = mountCong(UNDETERMINED_CONG).findAll('[data-testid="cong-evaluation"]');
    for (const gate of ['a', 'b', 'c', 'd', 'e', 'f', 'g']) {
      expect(gateState(items[0]!, gate)).not.toContain('未通過');
    }
    expect(gateState(items[1]!, 'a')).not.toContain('未通過');
    expect(gateState(items[1]!, 'b')).toContain('未通過');
    expect(gateState(items[1]!, 'c')).toContain('未通過');
    expect(gateState(items[1]!, 'd')).not.toContain('未通過');
    expect(gateState(items[1]!, 'e')).toContain('未通過');
    expect(gateState(items[1]!, 'f')).toContain('未通過');
    expect(gateState(items[1]!, 'g')).not.toContain('未通過');
  });

  it('閘門 (d) 前置的印比合化驗證：顯示配對等級（US6 #17 合成盤）', () => {
    const text = mountCong(UNDETERMINED_CONG).find('[data-testid="cong-evaluation"]').text();
    expect(text).toContain('合而不化（不得令、不成局）');
    expect(text).toContain('合而不化（隔位）');
  });

  it('閘門四態：「未檢查」與「無法判定」也逐一顯示', () => {
    const base = UNDETERMINED_CONG[0]!;
    const variant: CongEvaluation = {
      ...base,
      gates: {
        ...base.gates,
        c: { ...base.gates.c, state: 'not_checked' },
        d: { ...base.gates.d, state: 'undeterminable' },
        f: { ...base.gates.f, state: 'fail' },
      },
    };
    const item = mountCong([variant]).find('[data-testid="cong-evaluation"]');
    expect(gateState(item, 'a')).toContain('通過');
    expect(gateState(item, 'c')).toContain('未檢查');
    expect(gateState(item, 'd')).toContain('無法判定');
    expect(gateState(item, 'f')).toContain('未通過');
  });
});

describe('閘門名稱（T324；FR-091；US4 #14）', () => {
  /** 第一筆判定各道閘門的文字，依畫面次序。 */
  function gatesShown(wrapper: ReturnType<typeof mountCong>): string[] {
    return wrapper
      .find('[data-testid="cong-evaluation"]')
      .findAll('[data-gate]')
      .map((gate) => squash(gate.text()));
  }

  it('§18.1：七道閘門依序寫代號、名稱與狀態', () => {
    expect(gatesShown(mountCong(DEFAULT_CONG))).toEqual(
      [
        '(a) 日主在年、日、時支無本氣根，也無祿刃根：通過',
        '(b) 所從得月令或成局：通過',
        '(c) 所從透干或成局：未通過',
        '(d) 無透干且根達門檻的印比：未通過',
        '(e) 所從五行分達門檻：通過',
        '(f) 所從占比達門檻：未通過',
        '(g) 年、日、時支的扶助分不超過門檻：未通過',
      ].map(squash),
    );
  });

  it('時辰不詳：無法判定的閘門仍寫名稱，後接原因', () => {
    const { geju, undetermined_fields: undeterminedFields } =
      CHARTS['../fixtures/bazi-us5-1-hour-unknown.json']!.chart!;
    const wrapper = mount(CongEvaluationView, {
      props: { evaluations: geju!.cong_evaluations, undeterminedFields },
    });
    expect(gatesShown(wrapper)).toEqual(
      [
        '(a) 日主在年、日、時支無本氣根，也無祿刃根：無法判定（時辰不詳）',
        '(b) 所從得月令或成局：通過',
        '(c) 所從透干或成局：無法判定（時辰不詳）',
        '(d) 無透干且根達門檻的印比：未通過',
        '(e) 所從五行分達門檻：無法判定（時辰不詳）',
        '(f) 所從占比達門檻：無法判定（時辰不詳）',
        '(g) 年、日、時支的扶助分不超過門檻：無法判定（時辰不詳）',
      ].map(squash),
    );
  });

  it('未檢查的閘門也寫名稱', () => {
    const base = UNDETERMINED_CONG[0]!;
    const gates = { ...base.gates, d: { ...base.gates.d, state: 'not_checked' as const } };
    expect(gatesShown(mountCong([{ ...base, gates }]))[3]).toBe(
      squash('(d) 無透干且根達門檻的印比：未檢查'),
    );
  });
});
