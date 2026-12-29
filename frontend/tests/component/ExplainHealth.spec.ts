/**
 * T058：健康由系統說（FR-033、FR-035、FR-040；US6 #6；素材 §16.10.4；contracts `health`）。
 *
 * 部位、狀況、程度與就醫提醒都是核准的固定文字，不受 AI 文字影響，也不必點開。
 */
import type { DOMWrapper, VueWrapper } from '@vue/test-utils';
import { describe, expect, it } from 'vitest';
import {
  DISCLAIMER,
  HEALTH,
  HEALTH_NONE,
  HEALTH_NONE_YET,
  HOUR_OPEN,
  LEVELS,
  OUR_THRESHOLD,
  SEE_A_DOCTOR,
  SIMPLIFIED,
  UNDETERMINED,
  UNWELL,
  healthFinding,
  healthNone,
  ofCandidate,
  undetermined,
  warning,
} from '../fixtures/explain/findings';
import {
  aiText,
  announcement,
  answerWith,
  ask,
  askAndGet,
  emptySection,
  expectHeadingOrder,
  expectInOrder,
  expectInTheOpen,
  expectNoCodes,
  fixedAnswer,
  hasButton,
  headingOf,
  openConversation,
  openReport,
  report,
  section,
  textAnswer,
  timesSaid,
  useExplainBackend,
  writeReport,
  type Answer,
  type Fact,
  type Report,
  type ReportSection,
} from './explain-support';
import { must, squash } from './us5-support';

useExplainBackend();

const ADVICE = '忙的時候也替自己留一段休息時間。';
const QUESTION = '我要注意哪裡的健康？';
const HEALTH_BLOCK = '[data-testid="health"]';
const CLEAR = healthFinding('wood', 'clear');
const DAY_OPEN = undetermined('health.controlled', 'DAY_PILLAR_UNDETERMINED');

/** 問一題健康；回傳整頁、這一則回答與健康說明。 */
async function openHealth(health: Fact[], over: Partial<Answer> = {}) {
  const wrapper = await openConversation();
  const hasAiText = (over.kind ?? 'answer') === 'answer';
  const content = { ...(hasAiText && aiText(ADVICE)), health };
  await askAndGet(wrapper, QUESTION, answerWith(content, over));
  const card = must(wrapper, '[data-testid="answer"]');
  return { wrapper, card, block: must(card, HEALTH_BLOCK) };
}

/** 就醫提醒緊接在說明之後：中間只能有程度的門檻、時辰與依據，沒有別的說明。 */
function expectDoctorAfter(block: DOMWrapper<Element>, statement: string): void {
  expectInTheOpen(block, [statement, SEE_A_DOCTOR]);
  expectInOrder(block.text(), [statement, SEE_A_DOCTOR]);
}

describe('需要留意的部位', () => {
  it.each(Object.entries(HEALTH))('日主屬 %s：句子與核准的文字逐字相同', async (value, text) => {
    const { block } = await openHealth([healthFinding(value as keyof typeof HEALTH, 'clear')]);
    expectDoctorAfter(block, text);
    for (const other of Object.values(HEALTH)) {
      expect(timesSaid(block.text(), other), other).toBe(other === text ? 1 : 0);
    }
  });

  it.each([
    ['clear', LEVELS.clear, LEVELS.slight],
    ['slight', LEVELS.slight, LEVELS.clear],
  ] as const)('程度 %s：說出程度，旁邊寫明門檻由本站訂定', async (level, text, other) => {
    const { block } = await openHealth([healthFinding('earth', level)]);
    expectInTheOpen(block, [text, OUR_THRESHOLD]);
    expectInOrder(block.text(), [HEALTH.earth, text, OUR_THRESHOLD, SEE_A_DOCTOR]);
    expect(squash(block.text())).not.toContain(squash(other));
  });

  it('說明依據是命盤的哪幾個位置，並附上「沒有配合用神」的固定說明', async () => {
    const { card, block } = await openHealth([CLEAR]);
    expect(CLEAR.params.evidence).toEqual(['pillar.month.stem', 'pillar.year.hidden.benqi']);
    expect(block.text()).toMatch(/月干/);
    expect(block.text()).toMatch(/年支/);
    expectInTheOpen(card, [SIMPLIFIED]);
    expectNoCodes(card.text());
  });

  it('時辰不詳而程度可能改變時標明；已達「較明顯」時沒有這一句', async () => {
    const slight = await openHealth([healthFinding('water', 'slight', { partial: true })]);
    expectInTheOpen(slight.block, [HEALTH.water, LEVELS.slight, HOUR_OPEN, SEE_A_DOCTOR]);
    await askAndGet(slight.wrapper, QUESTION, answerWith({ health: [CLEAR] }));
    const clear = slight.wrapper.findAll(HEALTH_BLOCK).at(-1)!;
    expectInTheOpen(clear, [HEALTH.wood]);
    expect(clear.text()).not.toContain('時辰');
  });
});

describe('沒有明顯跡象與無法判定', () => {
  it('不明顯時直接說，仍附門檻與就醫提醒', async () => {
    const { block } = await openHealth([healthNone()]);
    expectDoctorAfter(block, HEALTH_NONE);
    expectInTheOpen(block, [OUR_THRESHOLD]);
    expect(block.text()).not.toMatch(/跡象較明顯|略有|時辰|較容易有/);
  });

  it('不明顯而且時辰不詳時，說的是目前看得到的柱', async () => {
    const { block } = await openHealth([healthNone({ partial: true })]);
    expectDoctorAfter(block, HEALTH_NONE_YET);
    expect(squash(block.text())).not.toContain(squash(HEALTH_NONE));
  });

  it('無法判定時說出原因，不說成沒有', async () => {
    const { card, block } = await openHealth([DAY_OPEN]);
    expectDoctorAfter(block, UNDETERMINED);
    expect(block.text()).toMatch(/日柱/);
    expect(block.text()).not.toMatch(/看不出|沒有明顯|較容易有/);
    expectNoCodes(card.text());
  });

  it('不認得的五行、程度與原因不會漏出代碼，就醫提醒還在', async () => {
    const unknown: Fact = { ...CLEAR, params: { ...CLEAR.params, value: 'aether', level: 'huge' } };
    const { wrapper } = await openHealth([unknown]);
    const reason = undetermined('health.controlled', 'NEW_REASON');
    await askAndGet(wrapper, QUESTION, answerWith({ health: [reason] }));
    const cards = wrapper.findAll('[data-testid="answer"]');
    expect(cards).toHaveLength(2);
    for (const card of cards) {
      expectInTheOpen(must(card, HEALTH_BLOCK), [SEE_A_DOCTOR]);
      expectNoCodes(card.text());
    }
  });
});

describe('兩張候選命盤', () => {
  it('各說各的，標明是哪一張，不合併成一個結論', async () => {
    const { card } = await openHealth([
      ofCandidate('before', healthNone({ partial: true })),
      ofCandidate('after', healthFinding('metal', 'slight', { partial: true })),
    ]);
    const said = card
      .findAll(HEALTH_BLOCK)
      .map((block) => block.text())
      .join('');
    expectInOrder(said, ['交接前', HEALTH_NONE_YET, '交接後', HEALTH.metal, LEVELS.slight]);
    expectInTheOpen(card, [HEALTH_NONE_YET, HEALTH.metal, SEE_A_DOCTOR]);
    expect(squash(said).lastIndexOf(squash(SEE_A_DOCTOR))).toBeGreaterThan(
      squash(said).indexOf(squash(HEALTH.metal)),
    );
    expectNoCodes(card.text());
  });
});

describe('和 AI 文字的關係', () => {
  it('提問時系統先說，AI 再給生活建議（US6 #6）', async () => {
    const { card } = await openHealth([CLEAR]);
    expectInOrder(card.text(), [HEALTH.wood, LEVELS.clear, SEE_A_DOCTOR, ADVICE]);
  });

  it.each([
    ['safe_fallback', '這一題沒有適合的回答'],
    ['declined', 'AI 不回答這一題'],
  ] as const)('%s 時照常顯示，求助管道也還在（FR-012b）', async (kind, title) => {
    const { wrapper, card, block } = await openHealth([CLEAR], { kind });
    expect(card.text()).toContain(title);
    expectInTheOpen(block, [HEALTH.wood, LEVELS.clear, SEE_A_DOCTOR]);
    expect(wrapper.findAll('[data-testid="help-lines"]')).toHaveLength(1);
    // 沒有 AI 文字的回合不帶入前文。
    expect((await ask(wrapper, '那工作呢？')).body.history).toEqual([]);
  });

  it('沒有談到健康時，沒有健康說明，也沒有就醫提醒', async () => {
    const { wrapper } = await openHealth([CLEAR]);
    await askAndGet(wrapper, '工作呢？', answerWith(aiText('先訂小目標。')));
    const last = wrapper.findAll('[data-testid="answer"]').at(-1)!;
    expect(last.find(HEALTH_BLOCK).exists()).toBe(false);
    expect(last.text()).not.toContain('請看醫生');
  });

  it('描述症狀或懷孕的問題只請使用者看醫生，不顯示健康說明（FR-040）', async () => {
    const { wrapper } = await openHealth([CLEAR]);
    for (const limited_reason of ['symptom', 'pregnancy'] as const) {
      await askAndGet(wrapper, '合成問題', fixedAnswer('limited', { limited_reason }));
      const last = wrapper.findAll('[data-testid="answer"]').at(-1)!;
      expect(last.text()).toContain('請看醫生');
      expect(last.find(HEALTH_BLOCK).exists()).toBe(false);
    }
  });
});

describe('問別的事而順帶提到症狀（FR-040，2026-12-28 核准）', () => {
  const WORK = '換工作前可以先列出最在意的三件事。';
  const LINE = '[data-testid="see-doctor"]';

  async function openBeside(reply: Answer) {
    const wrapper = await openConversation();
    await askAndGet(wrapper, '最近常頭痛，今年工作要不要換？', reply);
    return { wrapper, card: must(wrapper, '[data-testid="answer"]') };
  }

  it('在回答前面說一次，不必點開，也沒有健康說明', async () => {
    const { card } = await openBeside(textAnswer(WORK, { see_doctor: true }));
    expectInTheOpen(card, [UNWELL]);
    expect(must(card, LINE).text()).toBe(UNWELL);
    expect(timesSaid(card.text(), UNWELL)).toBe(1);
    expectInOrder(card.text(), [UNWELL, WORK, DISCLAIMER]);
    expect(card.find(HEALTH_BLOCK).exists()).toBe(false);
    // 「這是傳統說法」是說健康說明，這裡沒有。
    expect(card.text()).not.toContain('這是傳統說法，不是診斷');
  });

  it('和回答一起朗讀一次，次序和畫面相同', async () => {
    const { wrapper } = await openBeside(textAnswer(WORK, { see_doctor: true }));
    const spoken = announcement(wrapper);
    expectInOrder(spoken, [UNWELL, WORK]);
    expect(timesSaid(spoken, UNWELL)).toBe(1);
  });

  it.each([
    ['declined', null, 'AI 不回答這一題', true],
    ['safe_fallback', null, '這一題沒有適合的回答', true],
    ['off_topic', null, '我只回答這張命盤的問題', false],
    ['limited', 'investment', '這一題請找專業人員', false],
    ['limited', 'legal', '這一題請找專業人員', false],
  ] as const)(
    '沒有 AI 文字的 %s（%s）接在固定文案之後',
    async (kind, limited_reason, title, hasHelpLines) => {
      const reply = fixedAnswer(kind, { limited_reason, see_doctor: true });
      const { wrapper, card } = await openBeside(reply);
      expectInTheOpen(card, [UNWELL]);
      expectInOrder(card.text(), [title, UNWELL]);
      expectInOrder(announcement(wrapper), [title, UNWELL]);
      // 這一句不是 AI 寫的，也不是命盤的說明（FR-012b、FR-033）。
      expect(card.text()).not.toContain('免責聲明');
      expect(wrapper.findAll('[data-testid="help-lines"]')).toHaveLength(hasHelpLines ? 1 : 0);
    },
  );

  it('只有系統補上的說明時，聲明仍放在最後', async () => {
    const added_signals = [warning('work.hurting_officer')];
    const reply = answerWith({ added_signals }, { kind: 'safe_fallback', see_doctor: true });
    const { card } = await openBeside(reply);
    expectInOrder(card.text(), ['這一題沒有適合的回答', UNWELL, DISCLAIMER]);
    expect(timesSaid(card.text(), DISCLAIMER)).toBe(1);
  });

  it('沒有提到症狀時不顯示', async () => {
    const { wrapper, card } = await openBeside(textAnswer(WORK));
    expect(card.find(LINE).exists()).toBe(false);
    expect(card.text()).not.toContain('請看醫生');
    expect(announcement(wrapper)).not.toContain('請看醫生');
  });
});

describe('螢幕閱讀器（FR-027）', () => {
  it('有自己的標題，標題不跳層', async () => {
    const { wrapper, card, block } = await openHealth([CLEAR]);
    const heading = headingOf(card, block);
    expect(heading, '健康說明之前應有標題').not.toBeNull();
    expect(heading).not.toBe('命盤依據');
    expectHeadingOrder(must(wrapper, '.ask'));
  });

  it('和 AI 文字一起朗讀一次，次序和畫面相同', async () => {
    const { wrapper, card } = await openHealth([CLEAR]);
    const spoken = announcement(wrapper);
    expectInOrder(spoken, [HEALTH.wood, LEVELS.clear, SEE_A_DOCTOR, ADVICE]);
    for (const text of [HEALTH.wood, ADVICE]) expect(timesSaid(spoken, text), text).toBe(1);
    expectNoCodes(spoken);
    expect(card.find('[aria-live], [role="status"], [role="alert"]').exists()).toBe(false);
  });

  it('沒有 AI 文字時也會朗讀', async () => {
    const { wrapper } = await openHealth([CLEAR], { kind: 'declined' });
    expectInOrder(announcement(wrapper), ['AI 不回答這一題', HEALTH.wood]);
    expect(announcement(wrapper)).toContain('1925');
  });
});

describe('報告的「身體與養生」', () => {
  async function openWritten(sections: ReportSection[], over: Partial<Report> = {}) {
    const wrapper = await openReport();
    await (await writeReport(wrapper)).reply(report({ sections, ...over }));
    return wrapper;
  }
  const partOf = (wrapper: VueWrapper) => wrapper.findAll('[data-testid="report-section"]').at(-1)!;

  it.each<[string, ReportSection, string]>([
    ['ok', section('wellbeing', ADVICE), ADVICE],
    ['replaced', emptySection('wellbeing', 'replaced'), '沒有通過檢查'],
    [
      'unavailable',
      emptySection('wellbeing', 'unavailable', {
        unavailable_code: 'EXPLAIN_PROVIDER_UNAVAILABLE',
      }),
      '沒有回應',
    ],
  ])('%s 時健康說明都在同一段，不必點開', async (_status, wellbeing, text) => {
    const wrapper = await openWritten([
      section('summary', '重點。'),
      { ...wellbeing, health: [CLEAR] },
    ]);
    const part = partOf(wrapper);
    expect(part.text()).toContain('身體與養生');
    expect(part.text()).toContain(text);
    expectInTheOpen(part, [HEALTH.wood, LEVELS.clear, OUR_THRESHOLD, SEE_A_DOCTOR]);
    expectHeadingOrder(must(wrapper, '.report'));
  });

  it('日柱未定時說明原因（contracts：undetermined 也帶 health）', async () => {
    const wellbeing = emptySection('wellbeing', 'undetermined', { health: [DAY_OPEN] });
    const part = partOf(await openWritten([section('summary', '重點。'), wellbeing]));
    expectInTheOpen(part, [UNDETERMINED, SEE_A_DOCTOR]);
    expect(part.text()).toMatch(/日柱/);
    expectNoCodes(part.text());
  });

  it.each([
    ['declined', 'unavailable', 'declined', 'AI 不寫這份報告', false],
    ['safe_fallback', 'replaced', null, '沒有通過檢查', true],
  ] as const)(
    '整份為 %s 時仍顯示健康說明，連同原來的說明',
    async (kind, status, unavailable_code, text, canRetry) => {
      const wellbeing = emptySection('wellbeing', status, { unavailable_code, health: [CLEAR] });
      const wrapper = await openWritten([wellbeing], { kind });
      expect(must(wrapper, '[data-testid="report-message"]').text()).toContain(text);
      expect(hasButton(wrapper, '再試一次')).toBe(canRetry);
      expectInTheOpen(must(wrapper, '.report'), [HEALTH.wood, LEVELS.clear, SEE_A_DOCTOR]);
    },
  );
});
