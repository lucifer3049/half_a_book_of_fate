/**
 * T160（YearBoundaryNote）：兩種年界說明與採用年柱（FR-061；SC-015；US7 #9）。
 *
 * - 每張命盤都寫明本盤的年界與「月柱以十二節換月」；年界取自後端的採用設定，不寫死預設值。
 * - 兩種年柱不同時並列、標出本盤採用者，並說明紫微斗數預設以農曆正月初一換年。
 * - 候選命盤頂層沒有年界差異旗標，差異由各候選的兩種年干支表達（001 spec FR-024）。
 *
 * 資料來源：`bazi-us7-9-year-boundary`（2025-01-30 12:00，立春年界）與 `bazi-us7-9-lunar-new-year`
 * （同一筆輸入，農曆年界）；甲辰、乙巳抄自 US7 #9。
 * `bazi-us5-2-lichun-candidates`（2024 立春日；兩張依 US5 #2 為癸卯、甲辰，而 2024 年春節是
 * 2 月 10 日，農曆界兩張都是癸卯）、`bazi-us5-3-month-pillar-only`（農曆年界、年柱不可判定）。
 */
import { mount } from '@vue/test-utils';
import { createPinia, setActivePinia, type Pinia } from 'pinia';
import { beforeEach, describe, expect, it } from 'vitest';
import YearBoundaryNote from '../../src/components/bazi/YearBoundaryNote.vue';
import {
  AFTER_LICHUN,
  BEFORE_LICHUN,
  FORBIDDEN_WORDS,
  candidateChart,
  expectBefore,
  fold,
  expectNoText,
  expectText,
  loadFixture,
  mountChart,
  must,
  section,
  squash,
  type BaziChartResponse,
  type Scope,
} from './us5-support';

const NOTE = '[data-testid="year-boundary"]';
const YEAR_BOUNDARY_FIXTURE = 'bazi-us7-9-year-boundary';
const LUNAR_NEW_YEAR_FIXTURE = 'bazi-us7-9-lunar-new-year';
const JIA_CHEN = { stem: 0, branch: 4, index: 40 };
const YI_SI = { stem: 1, branch: 5, index: 41 };

let pinia: Pinia;

beforeEach(() => {
  pinia = createPinia();
  setActivePinia(pinia);
});

function noteOf(response: BaziChartResponse) {
  return must(mountChart(response, pinia), NOTE);
}

function rowText(scope: Scope, boundary: 'lichun' | 'lunar_new_year'): string {
  return squash(must(scope, `[data-boundary="${boundary}"]`).text());
}

describe('YearBoundaryNote（T160；US7 #9）', () => {
  it('預設：甲辰、乙巳並列，立春換年標「本盤採用」，並說明紫微斗數的年界', () => {
    const note = noteOf(loadFixture(YEAR_BOUNDARY_FIXTURE));
    expectText(note, '本盤以立春換年，月柱以十二節換月。');
    expect(note.findAll('[data-boundary]')).toHaveLength(2);
    expect(rowText(note, 'lichun')).toBe('立春換年甲辰年本盤採用');
    expect(rowText(note, 'lunar_new_year')).toBe('農曆正月初一換年乙巳年');
    expectText(note, '紫微斗數預設以農曆正月初一換年，與本盤不同');
  });

  it('改採農曆年界：標出乙巳，保留甲辰對照，並說明與紫微斗數預設相同', () => {
    const note = noteOf(loadFixture(LUNAR_NEW_YEAR_FIXTURE));
    expectText(note, '本盤以農曆正月初一換年，月柱以十二節換月。');
    expectNoText(note, '本盤以立春換年');
    expect(rowText(note, 'lichun')).toBe('立春換年甲辰年');
    expect(rowText(note, 'lunar_new_year')).toBe('農曆正月初一換年乙巳年本盤採用');
    expectText(note, '紫微斗數預設以農曆正月初一換年，與本盤相同');
    expectNoText(note, '與本盤不同');
  });

  it('兩種年柱相同時只寫明本盤的年界與月界', () => {
    const note = noteOf(loadFixture('bazi-18-1-default'));
    expectText(note, '本盤以立春換年，月柱以十二節換月。');
    expect(note.findAll('[data-boundary]')).toHaveLength(0);
    expectNoText(note, '紫微斗數');
  });

  it('年柱不可判定時照樣寫明採用的年界，不列出猜測的年柱', () => {
    const note = noteOf(loadFixture('bazi-us5-3-month-pillar-only'));
    expectText(note, '本盤以農曆正月初一換年，月柱以十二節換月。');
    expect(note.findAll('[data-boundary]')).toHaveLength(0);
  });

  it.each([
    'bazi-18-1-default',
    'bazi-late-zi-2024-02-10',
    'bazi-us5-1-hour-unknown',
    'bazi-us5-6-shichen-only',
    YEAR_BOUNDARY_FIXTURE,
    LUNAR_NEW_YEAR_FIXTURE,
  ])('%s：只有後端帶年界差異旗標時才並列兩種年柱', (fixture) => {
    const response = loadFixture(fixture);
    const flagged = response.calendar.boundary_flags.some(
      (flag) => flag.code === 'YEAR_BOUNDARY_DIFFERS',
    );
    expect(noteOf(response).findAll('[data-boundary]')).toHaveLength(flagged ? 2 : 0);
  });

  it('候選命盤各依自己的年柱：交接前兩種年界相同，交接後甲辰與癸卯並列', () => {
    const wrapper = mountChart(loadFixture(AFTER_LICHUN.fixture), pinia);
    const before = must(candidateChart(wrapper, BEFORE_LICHUN.condition!), NOTE);
    const after = must(candidateChart(wrapper, AFTER_LICHUN.condition!), NOTE);
    expectText(before, '本盤以立春換年，月柱以十二節換月。');
    expect(before.findAll('[data-boundary]')).toHaveLength(0);
    expect(rowText(after, 'lichun')).toBe('立春換年甲辰年本盤採用');
    expect(rowText(after, 'lunar_new_year')).toBe('農曆正月初一換年癸卯年');
  });

  it('放在基本資料內，隨基本資料收合，不另外收合（契約 ui-content §1）', () => {
    const wrapper = mountChart(loadFixture(YEAR_BOUNDARY_FIXTURE), pinia);
    const note = must(section(wrapper, 'birth-summary-title'), NOTE);
    expect(note.element.closest('details')).toBe(fold(wrapper, 'basics').element);
    expectBefore(section(wrapper, 'pillars-title'), note);
  });

  it('只對照後端給的年干支，不推算；沒有判斷層字樣', () => {
    const wrapper = mount(YearBoundaryNote, {
      props: {
        yearBoundary: 'lichun',
        pillars: { lichun: YI_SI, lunar_new_year: JIA_CHEN },
      },
    });
    expect(rowText(wrapper, 'lichun')).toBe('立春換年乙巳年本盤採用');
    expect(rowText(wrapper, 'lunar_new_year')).toBe('農曆正月初一換年甲辰年');
    for (const word of FORBIDDEN_WORDS) expectNoText(wrapper, word);
  });
});
