/**
 * T058：系統補上的依據與結論（US6 #7；FR-030、FR-031、FR-034、FR-035、FR-038、FR-039；SC-015；
 * 素材 §16.10.5、§16.10.6；data-model §1.3；contracts `added_signals`）。
 *
 * 負責人的規則：好壞都直接說，不必點開。每一項要讀得到：是什麼、有利還是不利、依據、來源與做法。
 * 報告裡的同一件事見 ExplainReport.spec.ts。
 */
import { describe, expect, it } from 'vitest';
import {
  CAUTION,
  COMPILED,
  CONCLUSIONS,
  HEALTH,
  HOUR_OPEN,
  NATAL_NONE,
  NOTHING_FOUND,
  RELIEF,
  SEE_A_DOCTOR,
  SIMPLIFIED,
  SOME_COMPILED,
  UNDETERMINED,
  WARNINGS,
  YEARS_NONE,
  YEAR_STARTS,
  caution,
  conclusion,
  healthFinding,
  inYear,
  ofCandidate,
  textOf,
  undetermined,
  warning,
  yearText,
  type Finding,
} from '../fixtures/explain/findings';
import {
  addedItems,
  aiText,
  announcement,
  answerWith,
  ask,
  askAndGet,
  disclaimers,
  expectHeadingOrder,
  expectInOrder,
  expectInTheOpen,
  expectNoCodes,
  headingOf,
  isInTheOpen,
  openConversation,
  timesSaid,
  useExplainBackend,
  type Answer,
  type AnswerSection,
  type Fact,
} from './explain-support';
import { must, squash } from './us5-support';

useExplainBackend();

const TEXT = '花錢前可以先想一晚再決定。';

async function openAnswer(content: Partial<AnswerSection>, over: Partial<Answer> = {}) {
  const wrapper = await openConversation();
  await askAndGet(wrapper, '我的財運怎麼樣？', answerWith(content, over));
  return { wrapper, card: must(wrapper, '[data-testid="answer"]') };
}

/** AI 有文字，另由系統補上這些依據；每一項應各有一個項目。 */
async function openAdded(...added_signals: Fact[]) {
  const page = await openAnswer({ ...aiText(TEXT), added_signals });
  return { ...page, items: addedItems(page.card) };
}

/** 只留系統固定文字以外的部分。 */
function without(text: string, says: readonly string[]): string {
  return says.reduce((rest, part) => rest.replaceAll(squash(part), ''), squash(text));
}

function directionIn(text: string): string {
  if (text.includes('好壞都有')) return 'mixed';
  if (text.includes('不利')) return 'unfavorable';
  return text.includes('有利') ? 'favorable' : 'neutral';
}

/** 一個項目實際說了什麼，和這一筆依據應該說的比較。 */
function saidBy(text: string, { fact, says }: Finding) {
  return {
    id: fact.id,
    value: fact.params.value,
    says: says.map((part) => timesSaid(text, part)),
    direction: directionIn(without(text, says)),
    isMarkedCompiled: squash(text).includes(squash(COMPILED)),
  };
}

function expected({ fact, says }: Finding): ReturnType<typeof saidBy> {
  return {
    id: fact.id,
    value: fact.params.value,
    says: says.map(() => 1),
    direction: String(fact.params.direction),
    isMarkedCompiled: fact.params.origin === 'compiled',
  };
}

describe('不利與好壞都有的依據（FR-038；§16.10.5）', () => {
  it.each([
    ['命盤本身', WARNINGS.filter(({ fact }) => fact.params.year === undefined), 11],
    ['年份', WARNINGS.filter(({ fact }) => fact.params.year !== undefined), 5],
  ])('%s：固定說明與做法逐字相同，標明方向與來源', async (_title, warnings, count) => {
    expect(warnings).toHaveLength(count);
    const { items } = await openAdded(...warnings.map(({ fact }) => fact));
    expect(items, '補上的依據各有一個項目').toHaveLength(count);
    expect(items.map((item, i) => saidBy(item.text(), warnings[i]!))).toEqual(
      warnings.map(expected),
    );
    expect(items.every(isInTheOpen)).toBe(true);
  });

  it.each([
    ['money.peer_rob', ['shishen'], RELIEF.money],
    ['work.hurting_officer', ['zhengyin', 'zhengcai'], RELIEF.officer],
    ['work.talent_blocked', ['piancai'], RELIEF.talent],
  ])('%s：命盤有緩和時一起說，沒有時不說', async (id, relief, text) => {
    const { wrapper, items } = await openAdded(warning(id, { relief }));
    expect(items).toHaveLength(1);
    expectInOrder(items[0]!.text(), [textOf(id), text]);
    expectInTheOpen(items[0]!, [text]);
    await askAndGet(wrapper, '那要注意什麼？', answerWith({ added_signals: [warning(id)] }));
    const second = wrapper.findAll('[data-testid="answer"]')[1]!;
    expectInTheOpen(second, [textOf(id)]);
    expect(second.text()).not.toContain('緩和');
  });

  it('時辰不詳而結論可能改變時，標在那一項上', async () => {
    const { items } = await openAdded(
      warning('money.peer_rob', { partial: true }),
      warning('love.day_clash'),
    );
    expect(items.map((item) => timesSaid(item.text(), HOUR_OPEN))).toEqual([1, 0]);
  });

  it('說明依據是命盤的哪些位置', async () => {
    const { card, items } = await openAdded(
      warning('money.peer_rob'),
      warning('love.day_clash'),
      inYear(2027, 'work.travel_horse'),
    );
    expect(items).toHaveLength(3);
    const [robbed, clash, horse] = items.map((item) => item.text());
    expect(robbed).toMatch(/時干/);
    expect(robbed).toMatch(/月支/);
    expect(clash).toMatch(/日柱[^。]*時柱[^。]*六沖/);
    expect(horse).toMatch(/驛馬/);
    expectNoCodes(card.text());
  });
});

describe('同一項有多個年份（FR-038）', () => {
  it('合併成一句，列出所有年份；別的項目各自一句', async () => {
    const { items } = await openAdded(
      inYear(2027, 'money.peer_rob'),
      inYear(2029, 'money.peer_rob'),
      inYear(2033, 'money.peer_rob'),
      inYear(2027, 'work.clash_month'),
    );
    expect(items).toHaveLength(2);
    const [money, work] = items.map((item) => item.text());
    expect(timesSaid(money!, yearText('money.peer_rob'))).toBe(1);
    expect(money!.match(/\d{4}/g)).toEqual(['2027', '2029', '2033']);
    expect(timesSaid(work!, yearText('work.clash_month'))).toBe(1);
    expect(work!.match(/\d{4}/g)).toEqual(['2027']);
  });

  it('官印與殺印是不同的結論，不合併', async () => {
    const { card } = await openAdded(
      inYear(2027, 'work.officer_seal', { value: 'officer' }),
      inYear(2028, 'work.officer_seal', { value: 'killings' }),
    );
    const officer = yearText('work.officer_seal', 'officer');
    const killings = yearText('work.officer_seal', 'killings');
    expectInTheOpen(card, [officer, killings]);
    const pairs = addedItems(card).map((item) => [
      item.text().match(/\d{4}/g),
      timesSaid(item.text(), officer),
      timesSaid(item.text(), killings),
    ]);
    expect(pairs).toEqual([
      [['2027'], 1, 0],
      [['2028'], 0, 1],
    ]);
  });

  it('命盤本身和年份的同一條規則是兩件事', async () => {
    const { items } = await openAdded(warning('money.peer_rob'), inYear(2027, 'money.peer_rob'));
    expect(items).toHaveLength(2);
    expect(items[0]!.text()).toContain(textOf('money.peer_rob'));
    expect(items[1]!.text()).toContain(yearText('money.peer_rob'));
  });
});

describe('沒有問到時間：列出要留意的年份（§16.10.6 `years.caution`）', () => {
  it('一句話列出全部年份，並說明每一年從立春開始', async () => {
    const { card } = await openAnswer({
      ...aiText(TEXT),
      added_signals: [caution('money', [2027, 2030, 2034])],
    });
    const text = squash(card.text());
    const [before, after] = CAUTION.map(squash);
    expect(text).toContain(before);
    const listed = text.slice(text.indexOf(before!) + before!.length, text.indexOf(after!));
    expect(listed.match(/\d+/g)).toEqual(['2027', '2030', '2034']);
    expectInTheOpen(card, [CAUTION[1], YEAR_STARTS]);
    expectNoCodes(card.text());
  });

  it('同一主題有利的年份一起列出，看得出哪些有利、哪些要留意（FR-038、OD-14）', async () => {
    const { card, items } = await openAdded(
      inYear(2028, 'money.output_wealth'),
      inYear(2029, 'money.output_wealth'),
      caution('money', [2027, 2030]),
    );
    expect(items).toHaveLength(2);
    expect(items[0]!.text()).toContain(yearText('money.output_wealth'));
    expect(items[0]!.text()).toMatch(/有利/);
    expect(items[0]!.text()).toMatch(/2028.*2029/s);
    expect(items[0]!.text()).not.toMatch(/2027|2030/);
    expect(squash(items[1]!.text())).toContain(squash(CAUTION[0]!));
    expect(items[1]!.text()).toMatch(/2027.*2030/s);
    expect(items[1]!.text()).not.toMatch(/2028|2029/);
    expectNoCodes(card.text());
  });

  it('兩個主題都有時，看得出哪一句說的是哪個主題', async () => {
    const { card } = await openAnswer({
      ...aiText(TEXT),
      added_signals: [caution('money', [2027]), caution('love', [2031])],
    });
    expect(squash(card.text())).toMatch(/(?:金錢|財).*2027.*感情.*2031/);
  });
});

describe('AI 沒有給結論時由系統補上（FR-039；§16.10.6）', () => {
  it('每個代碼與每種值都有核准的文字，標明方向與來源', async () => {
    const wrapper = await openConversation();
    for (const { fact } of CONCLUSIONS) {
      await askAndGet(wrapper, '問題', answerWith({ ...aiText(TEXT), added_signals: [fact] }));
    }
    const cards = wrapper.findAll('[data-testid="answer"]');
    expect(cards).toHaveLength(CONCLUSIONS.length);
    const texts = cards.map((card) => addedItems(card).map((item) => item.text()));
    expect(texts.map((items, i) => saidBy(items.join(''), CONCLUSIONS[i]!))).toEqual(
      CONCLUSIONS.map(expected),
    );
    for (const card of cards) expectNoCodes(card.text());
  });

  it('「看不出」與「沒有」要看得出是哪個主題', async () => {
    const names: Record<string, RegExp> = {
      work: /工作|事業|做事/,
      money: /金錢|財/,
      love: /感情/,
      family: /家庭|家人/,
    };
    for (const { fact, says } of NOTHING_FOUND) expect(says, fact.id).toHaveLength(1);
    const facts = NOTHING_FOUND.map(({ fact }) => fact).filter(({ id }) => id.endsWith('.none'));
    const { items } = await openAdded(...facts);
    expect(items).toHaveLength(facts.length);
    for (const [i, { id }] of facts.entries()) {
      expect(items[i]!.text(), id).toMatch(names[id.split('.')[1]!]!);
    }
  });

  it('次序照後端的：問創業時，創業結論排第一', async () => {
    const startup = conclusion('work.startup', { value: 'not_fund_first' });
    const { card } = await openAdded(startup, conclusion('work.style.expert'));
    expectInOrder(card.text(), [
      TEXT,
      textOf('work.startup', 'not_fund_first'),
      textOf('work.style.expert'),
    ]);
  });

  it('AI 回答「沒有這項判定」時，先說明，再顯示結論', async () => {
    const added_signals = [
      conclusion('money.pattern', { value: 'unclear' }),
      warning('money.peer_rob'),
    ];
    const { wrapper, card } = await openAnswer({ added_signals }, { kind: 'not_available' });
    expectInOrder(card.text(), [
      '本站沒有這項判定',
      '和這一題有關的命盤說明列在下面',
      textOf('money.pattern', 'unclear'),
      textOf('money.peer_rob'),
    ]);
    expectInTheOpen(card, [textOf('money.peer_rob'), SIMPLIFIED]);
    // 系統補上的內容不帶回後端（contracts「前文」）。
    expect((await ask(wrapper, '那工作呢？')).body.history).toEqual([]);
  });

  it('投資問題有 AI 文字時，照樣補上金錢的不利依據', async () => {
    const { card } = await openAnswer(
      { ...aiText(TEXT), added_signals: [warning('money.peer_rob')] },
      { kind: 'limited', limited_reason: 'investment' },
    );
    expectInOrder(card.text(), ['這一題請找專業人員', TEXT, textOf('money.peer_rob')]);
  });
});

describe('無法判定（FR-035：附原因，不說成沒有）', () => {
  const DAY = 'DAY_PILLAR_UNDETERMINED';
  const OPEN: Readonly<Record<string, readonly string[]>> = {
    work: [
      'style',
      'startup',
      'officer_seal',
      'hurting_officer',
      'mixed_officer',
      'talent_blocked',
    ],
    money: ['output_wealth', 'peer_rob', 'pattern'],
    love: ['day_combine', 'day_combine_mixed', 'day_clash', 'day_friction', 'partner_type'],
    family: ['child_combine', 'combine_mixed', 'child_clash', 'wealth_breaks_seal'],
  };

  it.each(Object.entries(OPEN))('%s 的每一項都不當成有，也不當成沒有', async (topic, rules) => {
    const facts = rules.map((name) => undetermined(`${topic}.${name}`, DAY));
    const { card } = await openAnswer({ ...aiText(TEXT), added_signals: facts });
    expectInTheOpen(card, [UNDETERMINED]);
    expect(card.text()).toMatch(/日柱/);
    const wrong = [...WARNINGS, ...CONCLUSIONS]
      .flatMap(({ says }) => says)
      .filter((text) => timesSaid(card.text(), text) > 0);
    expect(wrong, '無法判定的項目不能說成有或沒有').toEqual([]);
    expect(card.text()).not.toContain('命盤的其中一項');
    expectNoCodes(card.text());
  });

  it.each([
    ['work.style', /做事|工作/],
    ['work.startup', /創業/],
    ['money.pattern', /錢/],
    ['love.partner_type', /對象/],
    ['work.years', /工作[^。]*年/],
  ])('%s：說得出是哪一項', async (id, name) => {
    const { card } = await openAnswer({ added_signals: [undetermined(id, DAY)] });
    expectInTheOpen(card, [UNDETERMINED]);
    expect(card.text()).toMatch(name);
  });

  it('找到的年份照常說，其餘年份另外說明無法判定與原因', async () => {
    const { card } = await openAnswer({
      ...aiText(TEXT),
      added_signals: [
        inYear(2029, 'work.clash_month'),
        undetermined('work.years', 'HOUR_PILLAR_UNDETERMINED'),
        undetermined('money.years', 'LIUNIAN_OUT_OF_RANGE'),
      ],
    });
    expectInTheOpen(card, [yearText('work.clash_month'), UNDETERMINED]);
    expect(card.text()).toMatch(/時柱/);
    expect(card.text()).toMatch(/流年/);
    expect(squash(card.text())).not.toContain(squash(YEARS_NONE));
    expectNoCodes(card.text());
  });

  describe('主題已有結論，另有一部分要知道時辰才能判定（US6 #11）', () => {
    const HOUR = 'HOUR_PILLAR_UNDETERMINED';
    const CHILD = undetermined('family.child_combine', HOUR);
    const COMBINE = undetermined('love.day_combine', HOUR);
    const EARLY = warning('family.early_clash');
    const PARTNER = conclusion('love.partner_type', { value: 'zhengguan' });

    it.each<[string, Fact, readonly Fact[], readonly string[]]>([
      ['家庭', EARLY, [CHILD], ['時柱逢合']],
      ['感情', PARTNER, [COMBINE], ['配偶宮逢合']],
      [
        '家庭有好幾項',
        EARLY,
        [CHILD, undetermined('family.child_clash', HOUR)],
        ['時柱逢合', '時柱逢沖'],
      ],
      [
        '感情有好幾項',
        PARTNER,
        [COMBINE, undetermined('love.day_clash', HOUR), undetermined('love.day_friction', HOUR)],
        ['配偶宮逢合', '配偶宮逢沖', '配偶宮逢刑害'],
      ],
    ])('%s：合成一則，標題就說無法判定，再說原因與怎麼補', async (_title, found, open, names) => {
      const { wrapper, card, items } = await openAdded(found, ...open);
      expect(items).toHaveLength(2);
      const [known, unknown] = items;
      expect(known!.text()).not.toContain('無法判定');
      // 標題是「逢沖」這類名稱，旁邊沒有標明時會被當成命盤已經有的壞消息。
      expectInOrder(must(unknown!, '.findings__title').text(), [...names, '無法判定']);
      const rest = [
        UNDETERMINED,
        '原因：時柱無法判定。',
        '知道更準的出生時間後，可以重新排盤再看。',
      ];
      expectInTheOpen(unknown!, rest);
      expectInOrder(unknown!.text(), rest);
      expect(unknown!.text()).not.toMatch(/有利|不利|好壞都有|做法|看不出|沒有/);
      expectInOrder(announcement(wrapper), [...names, '無法判定', '原因：時柱無法判定。']);
      expectNoCodes(card.text());
    });

    it('兩張候選命盤各一則，標明是哪一張', async () => {
      const { items } = await openAdded(
        ofCandidate('before', COMBINE),
        ofCandidate('after', COMBINE),
      );
      expect(items).toHaveLength(2);
      expect(items[0]!.text()).toMatch(/^交接前/);
      expect(items[1]!.text()).toMatch(/^交接後/);
    });
  });
});

describe('解讀依據旁的固定說明（FR-034、FR-035）', () => {
  const PATTERN = conclusion('money.pattern', { value: 'steady' });

  it.each<[string, Partial<AnswerSection>, boolean, boolean]>([
    ['AI 引用命盤本身的依據', { ...aiText(TEXT), basis: [PATTERN] }, true, false],
    ['AI 引用年份依據', { ...aiText(TEXT), basis: [inYear(2027, 'love.day_clash')] }, true, true],
    ['系統補上命盤本身的依據', { added_signals: [warning('love.day_clash')] }, true, false],
    ['系統補上年份依據', { added_signals: [inYear(2027, 'money.peer_rob')] }, true, true],
    ['健康依據', { health: [healthFinding('fire', 'clear')] }, true, false],
    ['只有命盤的事實', aiText(TEXT), false, false],
  ])('%s', async (_title, content, isSimplified, hasYears) => {
    const { card } = await openAnswer(content);
    // 沒有用到的說明不出現，用到的看得到；免責聲明每一種都有。
    expect(disclaimers(card)).toHaveLength(1);
    expect(timesSaid(card.text(), SIMPLIFIED) > 0, '沒有配合用神').toBe(isSimplified);
    expect(timesSaid(card.text(), YEAR_STARTS) > 0, '從立春開始').toBe(hasYears);
    expectInTheOpen(card, [
      ...(isSimplified ? [SIMPLIFIED] : []),
      ...(hasYears ? [YEAR_STARTS] : []),
    ]);
  });

  it('只有系統補上年份時，也顯示基準日期與立春前的說明（FR-030）', async () => {
    const { card } = await openAnswer(
      { added_signals: [inYear(2030, 'work.clash_month')] },
      {
        reference_date: '2027-01-10',
        year_note: {
          current_year: 2026,
          current_ganzhi: { stem: 2, branch: 6, index: 42 },
          next_year: 2027,
          next_ganzhi: { stem: 3, branch: 7, index: 43 },
        },
      },
    );
    expectInTheOpen(card, ['以 2027-01-10 計', '立春前仍算丙午年', YEAR_STARTS]);
  });
});

describe('AI 引用的依據', () => {
  it('依據裡看得到每一項的結論；整理與時辰不詳標在那一項上', async () => {
    const startup = conclusion('work.startup', { value: 'not_fund_first', partial: true });
    const facts = [startup, warning('money.peer_rob'), inYear(2030, 'work.clash_month')];
    const parts = facts.flatMap(({ id }) => [
      { type: 'fact' as const, id },
      { type: 'text' as const, text: '，可以先想好下一步。' },
    ]);
    const { card } = await openAnswer({ parts, basis: facts });
    const lines = must(card, '[data-testid="basis"]')
      .findAll('li')
      .map((line) => line.text());
    expect(lines).toHaveLength(3);
    expect(lines[0]).toContain('比較不適合一開始就自己出資');
    expect(lines[1]).toContain('錢比較容易被分走，合夥或借貸也比較容易有糾紛');
    expect(lines[2]).toContain('工作或生活環境比較容易變動');
    expect(lines[2]).toContain('2030');
    expect(lines.map((line) => timesSaid(line, COMPILED))).toEqual([1, 0, 1]);
    expect(lines.map((line) => timesSaid(line, HOUR_OPEN))).toEqual([1, 0, 0]);
    // 提問的命盤依據沒有收合，不像報告要在結尾再說一次。
    expect(timesSaid(card.text(), HOUR_OPEN)).toBe(1);
    expect(card.text()).not.toContain(SOME_COMPILED);
    // 句子裡的代碼換成名稱；年份由系統填入（FR-034）。
    const text = card.text();
    expect(text).not.toContain('命盤的這一項');
    expect(squash(text)).toMatch(/2030[^。]*，可以先想好下一步。/);
    expectNoCodes(text);
  });
});

describe('兩張候選命盤', () => {
  it('標明是哪一張；不同張的同一項不合併', async () => {
    const { card, items } = await openAdded(
      ofCandidate('before', inYear(2030, 'work.clash_month')),
      ofCandidate('after', inYear(2031, 'work.clash_month')),
      ofCandidate('after', warning('money.peer_rob')),
    );
    expect(items).toHaveLength(3);
    const texts = items.map((item) => squash(item.text()));
    expect(texts[0]).toMatch(/交接前.*2030|2030.*交接前/);
    expect(texts[0]).not.toMatch(/交接後|2031/);
    expect(texts[1]).toMatch(/交接後.*2031|2031.*交接後/);
    expect(texts[2]).toContain('交接後');
    expect(texts[2]).toContain(squash(textOf('money.peer_rob')));
    expectNoCodes(card.text());
  });

  it('AI 寫的「換節」和命盤頁一樣說成「交接」，也這樣朗讀', async () => {
    const { wrapper, card } = await openAnswer({
      parts: [{ type: 'text', text: '時間靠近換節，換節前偏穩定，換節後偏起伏。工作可以換節奏。' }],
    });
    const text = '時間靠近交接，交接前偏穩定，交接後偏起伏。工作可以換節奏。';
    expect(card.text()).toContain(text);
    expect(announcement(wrapper)).toContain(text);
  });

  it('AI 只引用一張時，補上的另一張標明是哪一張，也這樣朗讀', async () => {
    const cited = ofCandidate('before', conclusion('work.startup', { value: 'self' }));
    const other = ofCandidate('after', conclusion('work.startup', { value: 'with_partners' }));
    const { wrapper, card } = await openAnswer({
      parts: [
        { type: 'fact', id: cited.id },
        { type: 'text', text: '，可以先在職試做。' },
      ],
      basis: [cited],
      added_signals: [other],
    });
    expect(card.text()).toContain('交接前的「創業傾向」，可以先在職試做。');
    expect(must(card, '[data-testid="basis"] li').text()).toMatch(/^交接前・創業傾向/);
    const items = addedItems(card);
    expect(items).toHaveLength(1);
    expect(items[0]!.text()).toMatch(/^交接後・創業傾向/);
    expect(items[0]!.text()).not.toContain('交接前');
    expectInTheOpen(items[0]!, [textOf('work.startup', 'with_partners')]);
    expectInOrder(announcement(wrapper), [
      '交接前的「創業傾向」',
      '交接後・創業傾向',
      textOf('work.startup', 'with_partners'),
    ]);
  });
});

describe('好壞一樣直接（負責人 2026-12-27；FR-038）', () => {
  it('有利、不利與好壞都有的都不必點開，照後端的次序，不把壞消息挪到最後', async () => {
    const facts = [
      warning('money.peer_rob'),
      conclusion('money.output_wealth'),
      warning('love.day_combine_mixed'),
      conclusion('love.day_combine'),
    ];
    const texts = [
      textOf('money.peer_rob'),
      textOf('money.output_wealth'),
      textOf('love.day_combine_mixed'),
      textOf('love.day_combine'),
    ];
    const { card, items } = await openAdded(...facts);
    expect(items).toHaveLength(4);
    expectInTheOpen(card, texts);
    expectInOrder(card.text(), [TEXT, ...texts]);
    // 同一種項目，讀者看到的份量相同。
    expect(new Set(items.map(({ element }) => element.tagName)).size).toBe(1);
    expect(card.find('details').exists()).toBe(false);
  });
});

describe('不認得的代碼', () => {
  it('不漏出代碼，也不影響其他項目', async () => {
    const startup = conclusion('work.startup');
    const made = (id: string, params: Fact['params']): Fact => ({ id, candidate: null, params });
    const strange: Fact[] = [
      made('signal.work.new_rule', { direction: 'unfavorable', origin: 'traditional' }),
      made('signal.new_topic.new_rule', { direction: 'favorable', origin: 'compiled' }),
      made('signal.y2031.work.new_rule', { direction: 'unfavorable', year: 2031 }),
      { ...startup, params: { ...startup.params, value: 'new_value' } },
      { ...startup, params: { ...startup.params, value: 'constructor' } },
      warning('love.day_clash', { direction: 'toString', origin: 'new_origin' }),
      warning('family.early_clash', { evidence: ['weather.today', 'toString', 'pillar.new.stem'] }),
      warning('work.talent_blocked', { relief: ['new_god'] }),
      undetermined('love.day_friction', 'NEW_REASON'),
      made('signal.work.years.new_note', { years: [2030] }),
    ];
    const basis = [...strange, conclusion('money.output_wealth')];
    const parts = strange.map(({ id }) => ({ type: 'fact' as const, id }));
    const { wrapper, card } = await openAnswer({
      parts: [...parts, { type: 'text', text: TEXT }],
      basis,
      added_signals: [...strange, warning('money.peer_rob')],
    });
    expect(card.text()).toContain(TEXT);
    expectInTheOpen(card, [textOf('money.peer_rob')]);
    expectNoCodes(card.text());
    expectNoCodes(announcement(wrapper));
  });
});

describe('螢幕閱讀器（FR-027）', () => {
  it('補上的說明有自己的標題，標題不跳層', async () => {
    const { wrapper, card, items } = await openAdded(warning('money.peer_rob'));
    expect(items).toHaveLength(1);
    const heading = headingOf(card, items[0]!);
    expect(heading, '補上的說明之前應有標題').not.toBeNull();
    expect(heading).not.toBe('命盤依據');
    expectHeadingOrder(must(wrapper, '.ask'));
  });

  it('回答完成時朗讀一次：健康、AI 文字與補上的不利說明都在內，次序和畫面相同', async () => {
    const { wrapper, card } = await openAnswer({
      ...aiText(TEXT),
      health: [healthFinding('metal', 'slight')],
      added_signals: [warning('money.peer_rob'), inYear(2027, 'money.peer_rob')],
    });
    const spoken = announcement(wrapper);
    const texts = [
      HEALTH.metal,
      SEE_A_DOCTOR,
      TEXT,
      textOf('money.peer_rob'),
      yearText('money.peer_rob'),
    ];
    expectInOrder(spoken, texts);
    expectInOrder(card.text(), texts);
    expect(texts.map((text) => timesSaid(spoken, text))).toEqual(texts.map(() => 1));
    expectNoCodes(spoken);
    // 只有一個地方會朗讀。
    const live = '[aria-live], [role="log"], [role="status"], [role="alert"]';
    expect(must(wrapper, '.ask').find(live).exists()).toBe(false);
  });

  it('只有系統的內容時，朗讀固定文案與結論', async () => {
    const { wrapper } = await openAnswer(
      { added_signals: [conclusion('love.natal.none')] },
      { kind: 'not_available' },
    );
    expectInOrder(announcement(wrapper), ['本站沒有這項判定', NATAL_NONE]);
  });
});
