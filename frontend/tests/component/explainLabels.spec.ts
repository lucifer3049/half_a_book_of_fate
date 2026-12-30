/**
 * T024、T058（文案與對照）：命盤事實、解讀依據、名詞、建議問題與固定說明（FR-003、FR-006、FR-028、
 * FR-030、FR-034～FR-039）。
 *
 * `explain/facts.json` 由後端的事實表對合成命盤產生，涵蓋每一種事實與全部名詞代碼；
 * 預期的文字另外手寫，不由被測程式推算。
 */
import { describe, expect, it } from 'vitest';
import {
  UNKNOWN_FACT,
  dataUseText,
  factText,
  fixedText,
  suggestedQuestions,
  termName,
  yearNoteText,
} from '../../src/labels/explain';
import { SHENSHA_LABELS } from '../../src/labels';
import facts from '../fixtures/explain/facts.json';
import {
  CONCLUSIONS,
  HEALTH,
  HEALTH_NONE,
  NOT_FROM_A_CHART,
  UNDETERMINED,
  URGENT,
  URGENT_TITLE,
  WARNINGS,
  conclusion,
  healthFinding,
  healthNone,
  inYear,
  ofCandidate,
  undetermined,
  warning,
} from '../fixtures/explain/findings';
import type { Fact } from './explain-support';

const FACTS = facts.facts as unknown as Fact[];

function fact(id: string, params: Fact['params'], candidate: Fact['candidate'] = null): Fact {
  return { id, params, candidate };
}

function sample(id: string): Fact {
  const found = FACTS.find((item) => item.id === id);
  if (!found) throw new Error(`fixture 沒有 ${id}`);
  return found;
}

describe('命盤事實的文字', () => {
  it.each([
    ['pillar.year.stem', '年干庚（比肩）', '年干：庚（比肩）'],
    ['pillar.day.stem', '日主庚金', '日主：庚金'],
    ['pillar.year.branch', '年支午', '年支：午'],
    ['pillar.year.hidden.benqi', '年支本氣丁（正官）', '年支本氣：丁（正官）'],
    ['pillar.year.growth_stage', '年柱的十二長生「沐浴」', '年柱的十二長生：沐浴'],
    ['pillar.year.nayin', '年柱納音「路旁土」', '年柱納音：路旁土'],
    ['root.month', '日主通根月柱的中氣庚', '日主通根：月柱的中氣庚'],
    ['ten_gods.bijian', '比肩 3 個', '十神計數：比肩 3 個'],
    [
      'elements.distribution',
      '五行分佈',
      '五行分佈：木 4.2%、火 29.7%、土 19.1%、金 44.5%、水 2.5%',
    ],
    ['void.day_xun', '日旬空亡「申、酉」', '日旬空亡：申、酉（四柱都沒有）'],
    [
      'relation.day_hour.branch_six_combination',
      '日柱與時柱的「地支六合」',
      '日柱、時柱：地支六合',
    ],
    ['shensha.guoyin_guiren.day', '日柱的國印貴人', '日柱神煞：國印貴人'],
    ['shensha.liujia_kongwang.hour', '時柱的六甲空亡', '時柱神煞：六甲空亡'],
    ['shensha.bazhuan_ri.day', '日柱的八專日', '日柱神煞：八專日'],
    ['geju.month_order.qisha_ge', '七殺格', '格局名稱：七殺格'],
    ['geju.candidate.shangguan_ge', '傷官格（候選）', '格局候選：傷官格（候選）'],
    ['geju.candidate.cong_shishang', '從食傷（假從候選）', '格局候選：從食傷（假從候選）'],
    ['dayun.current', '目前的大運甲申（偏財）', '目前的大運：甲申（偏財）'],
    ['liunian.current', '今年丙午（七殺）', '今年（2026）：丙午（七殺）'],
    [
      'liunian.next.relation.year_month.completes_three_meeting',
      '明年與年柱、月柱「與原局兩支補成三會局」',
      '明年與年柱、月柱：與原局兩支補成三會局',
    ],
    ['before.pillar.year.stem', '交接前的年干癸（正財）', '交接前・年干：癸（正財）'],
    ['after.dayun.next', '交接後的下一步大運丁卯（正印）', '交接後・下一步大運：丁卯（正印）'],
  ])('%s', (id, name, line) => {
    expect(factText(sample(id))).toEqual({ name, line });
  });

  it('空亡落在柱上、換運年與化氣候選', () => {
    const hit = fact('void.year_xun', {
      basis: 'year_xun',
      branches: [10, 11],
      hit_pillars: ['day', 'hour'],
    });
    expect(factText(hit).line).toBe('年旬空亡：戌、亥（落在日柱、時柱）');
    const changing = fact('dayun.current.already_changed', {
      when: 'current',
      stem: 0,
      branch: 0,
      condition: 'already_changed',
    });
    expect(factText(changing).line).toBe('目前的大運（若已交運）：甲子');
    const hua = fact('geju.candidate.true_hua_candidate', {
      geju: 'true_hua_candidate',
      is_candidate: true,
    });
    expect(factText(hua).line).toBe('格局候選：真化候選');
  });

  it('後端能給的每一種事實都有可讀的文字', () => {
    expect(FACTS.length).toBeGreaterThan(70);
    for (const item of FACTS) {
      const { name, line } = factText(item);
      expect(name, item.id).not.toBe(UNKNOWN_FACT.name);
      expect(name + line, item.id).not.toMatch(/[A-Za-z_？]|undefined|NaN/);
    }
  });

  it.each([
    ['不認得的種類', fact('weather.today', {})],
    ['不認得的代碼', fact('shensha.new_star.day', { shensha: 'new_star', pillar: 'day' })],
    ['物件內建的名稱', fact('shensha.x.day', { shensha: 'toString', pillar: 'day' })],
    ['缺少內容', fact('relation.day_hour.branch_clash', { relation: 'BRANCH_CLASH' })],
    ['型別不對', fact('elements.distribution', { elements: 'x', percents: 'y' })],
  ])('%s：換成固定的替代文字', (_title, item) => {
    expect(factText(item)).toEqual(UNKNOWN_FACT);
  });
});

describe('解讀依據的文字（FR-034、FR-035、FR-038、FR-039）', () => {
  /** 做法之前的部分：它說了什麼。 */
  const statementOf = (says: readonly string[]) => says.map((text) => text.split('做法：')[0]!);

  it('每個代碼與每種值都有名稱，依據那一行說得出結論', () => {
    const findings = [...WARNINGS, ...CONCLUSIONS];
    const wrong = findings.flatMap(({ fact: item, says }) => {
      const { name, line } = factText(item);
      const isNamed = name !== UNKNOWN_FACT.name && !/[A-Za-z_。？]|undefined|NaN/.test(name);
      const isSaid = statementOf(says).every((text) => line.includes(text));
      return isNamed && isSaid ? [] : [`${item.id}（${String(item.params.value ?? '')}）`];
    });
    expect(findings).toHaveLength(64);
    expect(wrong, '沒有名稱，或那一行沒有說出結論').toEqual([]);
  });

  /**
   * AI 看到的是整句結論，頁面換成名稱。名稱沒有說出「沒有」時，句子讀起來意思相反，例如
   * 「看不出有特別要留意的健康方面，依據是要多留意的部位」。
   */
  it.each([
    ['work.style.none', { value: 'none' }, '做事傾向不明顯'],
    ['work.startup', { value: 'unclear' }, '創業傾向不明顯'],
    ['money.pattern', { value: 'unclear' }, '錢的型態不明顯'],
    ['work.natal.none', {}, '命盤上工作沒有明顯的好壞'],
    ['family.natal.none', {}, '命盤上家庭沒有明顯的好壞'],
    ['money.years.none', {}, '金錢沒有年份依據'],
  ])('看不出或沒有時，名稱就說出來：%s', (id, more, name) => {
    expect(factText(conclusion(id, more)).name).toBe(`「${name}」`);
  });

  it('沒有健康提醒的名稱，和有提醒的不同', () => {
    expect(factText(healthNone()).name).toBe('「健康沒有明顯跡象」');
    expect(factText(healthNone({ partial: true })).name).toBe('「健康沒有明顯跡象」');
    expect(factText(healthFinding('wood', 'clear')).name).toBe('「要多留意的部位」');
  });

  it.each([
    ['steady', '錢偏穩定累積'],
    ['swinging', '錢偏起伏'],
    ['mixed', '錢的來源兩種都有'],
  ])('錢的型態直接說是哪一種：%s', (value, name) => {
    expect(factText(conclusion('money.pattern', { value })).name).toBe(`「${name}」`);
  });

  it('資料不足時只說是哪一項，不說成沒有', () => {
    const open = (id: string) => factText(undetermined(id, 'HOUR_PILLAR_UNDETERMINED')).name;
    expect(open('money.pattern')).toBe('「錢的型態」');
    expect(open('money.natal.none')).toBe('「金錢在命盤上的傾向」');
    expect(open('love.partner_type')).toBe('「對象類型」');
  });

  it('同一個主題的不同規則名稱不同，讀者分得出來', () => {
    const ids = [
      ...new Map([...WARNINGS, ...CONCLUSIONS].map((item) => [item.fact.id, item])).values(),
    ];
    const names = ids.map(({ fact: item }) => factText(item).name);
    const repeated = names.filter((name, i) => names.indexOf(name) !== i);
    expect(repeated).toEqual([]);
  });

  it.each(['money.peer_rob', 'work.officer_seal', 'love.day_combine_mixed', 'work.clash_month'])(
    '%s 的年份由系統填入名稱與那一行',
    (id) => {
      for (const year of [2027, 2036]) {
        const { name, line } = factText(inYear(year, id));
        expect(name).toContain(String(year));
        expect(line).toContain(String(year));
      }
    },
  );

  it('健康依據說得出部位；沒有跡象與無法判定也有文字', () => {
    for (const [value, text] of Object.entries(HEALTH)) {
      const item = healthFinding(value as keyof typeof HEALTH, 'clear');
      expect(factText(item).line, value).toContain(text);
    }
    expect(factText(healthNone()).line).toContain(HEALTH_NONE);
    const open = factText(undetermined('health.controlled', 'DAY_PILLAR_UNDETERMINED'));
    expect(open.line).toContain(UNDETERMINED);
    expect(open.line).toContain('日柱');
    expect(open.line).not.toMatch(/[A-Za-z_]/);
  });

  it('兩張候選命盤的依據標明是哪一張', () => {
    for (const [candidate, prefix] of [
      ['before', '交接前'],
      ['after', '交接後'],
    ] as const) {
      const { name, line } = factText(ofCandidate(candidate, warning('money.peer_rob')));
      expect(name).toMatch(new RegExp(`^${prefix}的`));
      expect(line).toMatch(new RegExp(`^${prefix}・`));
      expect(line).toContain('錢比較容易被分走');
    }
  });

  it.each([
    ['不認得的規則', fact('signal.work.new_rule', { direction: 'unfavorable' })],
    ['物件內建的名稱', fact('signal.work.constructor', { direction: 'neutral' })],
    ['不認得的主題', fact('signal.new.natal.none', { direction: 'neutral' })],
    ['不認得的值', fact('signal.work.startup', { direction: 'neutral', value: 'toString' })],
  ])('%s：沒有代碼，也不冒充別的結論', (_title, item) => {
    const { name, line } = factText(item);
    expect(name + line).not.toMatch(/[A-Za-z_]|undefined/);
    const texts = [...WARNINGS, ...CONCLUSIONS].flatMap(({ says }) => statementOf(says));
    expect(texts.filter((text) => line.includes(text))).toEqual([]);
  });
});

describe('名詞與建議問題', () => {
  it('每個神煞都在後端的名詞代碼裡', () => {
    expect(Object.keys(facts.terms)).toEqual(expect.arrayContaining(Object.keys(SHENSHA_LABELS)));
  });

  it('每個名詞代碼的名稱都與後端相同', () => {
    for (const [code, name] of Object.entries(facts.terms)) expect(termName(code), code).toBe(name);
  });

  it('不認得的名詞有替代文字', () => {
    expect(termName('new_term')).toBe('這個名詞');
    expect(termName('constructor')).toBe('這個名詞');
  });

  it('開放的主題都有建議問題；十神仍可由 AI 建議（R-15、R-16）', () => {
    expect(
      suggestedQuestions([
        'career_fit',
        'career_timing',
        'money',
        'love',
        'partner_type',
        'family',
        'wellbeing',
      ]),
    ).toEqual([
      '我適合創業還是上班？',
      '哪幾年工作容易變動？',
      '我的財運怎麼樣？',
      '我的感情要注意什麼？',
      '我容易遇到什麼樣的對象？',
      '我和家人的關係如何？',
      '我要注意哪裡的健康？',
    ]);
    expect(suggestedQuestions(['ten_gods'])).toEqual(['十神是什麼意思？']);
  });

  it('不認得的問題代碼略過；全都不認得時用開場的問題', () => {
    expect(suggestedQuestions(['new', 'this_year'])).toEqual(['今年可以留意什麼？']);
    expect(suggestedQuestions([])).toEqual([
      '這張盤的重點是什麼？',
      '我適合創業還是上班？',
      '我的財運怎麼樣？',
      '我的感情要注意什麼？',
      '我要注意哪裡的健康？',
      '今年可以留意什麼？',
    ]);
    expect(suggestedQuestions(['new'])).toEqual(suggestedQuestions([]));
  });
});

describe('固定說明', () => {
  it('立春前說明今年仍是前一個干支年', () => {
    const note = {
      current_year: 2026,
      current_ganzhi: { stem: 2, branch: 6, index: 42 },
      next_year: 2027,
      next_ganzhi: { stem: 3, branch: 7, index: 43 },
    };
    expect(yearNoteText(note)).toBe('立春前仍算丙午年；命盤頁的 2027 丁未從立春開始。');
  });

  it('不認得的回答類別當作沒有合適的回答', () => {
    expect(fixedText('answer')).toBeNull();
    expect(fixedText('term')).toBeNull();
    expect(fixedText('new_kind')).toEqual(fixedText('safe_fallback'));
  });

  it('緊急的版本只用在症狀與懷孕的轉介（FR-033）', () => {
    for (const reason of ['symptom', 'pregnancy']) {
      expect(fixedText('limited', reason, true)).toEqual({
        title: URGENT_TITLE,
        text: URGENT + NOT_FROM_A_CHART,
      });
      expect(fixedText('limited', reason)?.title).toBe('這一題請找專業人員');
    }
    for (const reason of ['legal', 'investment', null]) {
      expect(fixedText('limited', reason, true)).toEqual(fixedText('limited', reason));
    }
    expect(fixedText('safe_fallback', null, true)).toEqual(fixedText('safe_fallback'));
    expect(fixedText('answer', null, true)).toBeNull();
  });

  it('保留說明寫出例外的年數；不認得的代碼沒有說明', () => {
    const known = {
      retention_code: 'RETENTION_30_DAYS_WITH_EXCEPTIONS',
      training_code: 'NOT_USED_FOR_TRAINING',
    };
    for (const part of ['至少保留資料 30 天', '更久', '2 年', '7 年', '不會用來訓練']) {
      expect(dataUseText(known)).toContain(part);
    }
    expect(dataUseText({ ...known, retention_code: 'NEW' })).toBeNull();
    expect(dataUseText({ ...known, training_code: 'NEW' })).toBeNull();
  });
});
