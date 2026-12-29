/**
 * T058：免責聲明與神煞的中性說明（FR-005、FR-028、FR-033；US4 #1、US6 #10；SC-014）。
 */
import type { VueWrapper } from '@vue/test-utils';
import { describe, expect, it } from 'vitest';
import {
  DISCLAIMER,
  healthFinding,
  healthNone,
  inYear,
  warning,
} from '../fixtures/explain/findings';
import {
  aiText,
  answer,
  answerWith,
  askAndGet,
  disclaimers,
  emptySection,
  expectInTheOpen,
  fixedAnswer,
  openAsk,
  openConversation,
  openReport,
  report,
  saying,
  section,
  showChart,
  textAnswer,
  timesSaid,
  useExplainBackend,
  writeReport,
  type Answer,
  type AnswerSection,
  type Fact,
  type Report,
} from './explain-support';
import { expectBefore, must, squash } from './us5-support';

useExplainBackend();

const TEXT = '做事習慣先想清楚。';
const MONEY = warning('money.peer_rob');
const CLEAR = healthFinding('wood', 'clear');

const lastCard = (wrapper: VueWrapper) => wrapper.findAll('[data-testid="answer"]').at(-1)!;

async function openReportWith(reply: Report): Promise<VueWrapper> {
  const wrapper = await openReport();
  await (await writeReport(wrapper)).reply(reply);
  return wrapper;
}

describe('同意畫面', () => {
  it('全文都看得到，不必點開', async () => {
    const wrapper = await openAsk();
    expect(disclaimers(must(wrapper, '[data-testid="consent"]'))).toHaveLength(1);
  });
});

describe('提問', () => {
  it.each([
    ['一般回答', textAnswer(TEXT)],
    ['名詞解釋', textAnswer(TEXT, { kind: 'term' })],
    ['投資', textAnswer(TEXT, { kind: 'limited', limited_reason: 'investment' })],
  ])('%s：緊接在 AI 文字之後，取代原來的標示', async (_title, reply) => {
    const wrapper = await openConversation();
    await askAndGet(wrapper, '問題', reply);
    const card = lastCard(wrapper);
    expect(squash(card.text())).toContain(squash(TEXT + DISCLAIMER));
    expect(disclaimers(card)).toHaveLength(1);
    expect(card.text()).not.toContain('由 AI 產生，可能有錯');
  });

  it('同時有系統補上的說明、健康與依據時，仍緊接在 AI 文字之後，而且只有一份', async () => {
    const wrapper = await openConversation();
    const content = { ...aiText(TEXT), added_signals: [MONEY], health: [CLEAR] };
    await askAndGet(wrapper, '問題', answerWith(content));
    const card = lastCard(wrapper);
    expect(squash(card.text())).toContain(squash(TEXT + DISCLAIMER));
    expect(disclaimers(card)).toHaveLength(1);
  });

  it('每一則都有自己的一份', async () => {
    const wrapper = await openConversation();
    for (const n of ['一', '二', '三']) await askAndGet(wrapper, n, textAnswer(`第${n}則。`));
    const cards = wrapper.findAll('[data-testid="answer"]');
    expect(cards.map((card) => disclaimers(card).length)).toEqual([1, 1, 1]);
  });

  it.each<[Answer['kind'], string, Partial<AnswerSection>]>([
    ['answer', '補上的說明', { added_signals: [MONEY] }],
    ['not_available', '補上的說明', { added_signals: [MONEY] }],
    ['not_available', '健康說明', { health: [healthNone()] }],
    ['safe_fallback', '健康說明', { health: [CLEAR] }],
    ['declined', '健康說明', { health: [CLEAR] }],
  ])('%s 只有%s時也附上', async (kind, _content, content) => {
    const wrapper = await openConversation();
    await askAndGet(wrapper, '問題', answerWith(content, { kind }));
    expect(disclaimers(lastCard(wrapper))).toHaveLength(1);
  });

  it('沒有 AI 文字也沒有系統內容的回答不附', async () => {
    const wrapper = await openConversation();
    await askAndGet(wrapper, '重點？', answer());
    const fixed: Answer[] = [
      ...(['not_available', 'see_chart', 'off_topic', 'declined', 'safe_fallback'] as const).map(
        (kind) => fixedAnswer(kind),
      ),
      ...(['symptom', 'pregnancy', 'legal'] as const).map((limited_reason) =>
        fixedAnswer('limited', { limited_reason }),
      ),
    ];
    for (const reply of fixed) await askAndGet(wrapper, '問題', reply);
    const cards = wrapper.findAll('[data-testid="answer"]');
    expect(cards).toHaveLength(fixed.length + 1);
    expect(cards.map((card) => timesSaid(card.text(), DISCLAIMER))).toEqual([
      1,
      ...fixed.map(() => 0),
    ]);
  });

  it.each(['crisis', 'protection'] as const)('%s 的文案不附', async (kind) => {
    const wrapper = await openConversation();
    await askAndGet(wrapper, '重點？', answer());
    expect(disclaimers(wrapper)).toHaveLength(1);
    await askAndGet(wrapper, '合成句子', fixedAnswer(kind));
    expect(must(wrapper, '[data-testid="crisis"]').isVisible()).toBe(true);
    expect(wrapper.text()).not.toContain('免責聲明');
  });
});

describe('報告', () => {
  it('開頭與結尾各一次，取代原來的標示', async () => {
    const wrapper = await openReportWith(report());
    const found = disclaimers(wrapper);
    expect(found).toHaveLength(2);
    const parts = wrapper.findAll('[data-testid="report-section"]');
    expectBefore(found[0]!, saying(parts[0]!, '先想再做。')[0]!);
    expectBefore(saying(parts.at(-1)!, '大運的一段。')[0]!, found[1]!);
    expect(wrapper.text()).not.toContain('由 AI 產生，可能有錯');
  });

  it('沒有 AI 文字、只有系統補上的說明時也附上', async () => {
    const replaced = emptySection('money', 'replaced', { added_signals: [MONEY] });
    const wrapper = await openReportWith(report({ sections: [replaced] }));
    expect(disclaimers(wrapper)).toHaveLength(2);
  });

  it.each([
    ['declined', emptySection('wellbeing', 'unavailable', { unavailable_code: 'declined' })],
    ['safe_fallback', emptySection('wellbeing', 'replaced')],
  ] as const)('%s 仍有健康說明時也附上', async (kind, wellbeing) => {
    const sections = [{ ...wellbeing, health: [CLEAR] }];
    const wrapper = await openReportWith(report({ kind, sections }));
    expect(disclaimers(wrapper).length).toBeGreaterThan(0);
  });

  it('沒有 AI 文字也沒有系統內容時不附', async () => {
    const wrapper = await openReportWith(report());
    expect(disclaimers(wrapper)).toHaveLength(2);
    await showChart();
    const sections = [emptySection('summary', 'undetermined'), emptySection('work', 'replaced')];
    await (await writeReport(wrapper)).reply(report({ sections }));
    expect(wrapper.findAll('[data-testid="report-section"]')).toHaveLength(2);
    expect(wrapper.text()).not.toContain('免責聲明');
  });

  it('等待與錯誤的畫面不附', async () => {
    const wrapper = await openReport();
    const request = await writeReport(wrapper);
    expect(wrapper.text()).not.toContain('免責聲明');
    await request.fail('EXPLAIN_PROVIDER_UNAVAILABLE', 503);
    expect(wrapper.text()).not.toContain('免責聲明');
    await (await writeReport(wrapper, '再試一次')).reply(report());
    expect(disclaimers(wrapper)).toHaveLength(2);
  });
});

describe('提到神煞時附上 002 的中性說明（FR-028）', () => {
  const NEUTRAL = '傳統象徵說法，僅供文化參考';
  const GUIREN: Fact = {
    id: 'shensha.guoyin_guiren.day',
    candidate: null,
    params: { shensha: 'guoyin_guiren', pillar: 'day' },
  };
  const HORSE = inYear(2029, 'work.travel_horse');

  it.each([
    ['引用神煞', answerWith({ ...aiText(TEXT), basis: [GUIREN] })],
    ['解釋神煞', answerWith({ parts: [{ type: 'term', code: 'yima' }] }, { kind: 'term' })],
    ['補上的依據用到驛馬', answerWith({ added_signals: [HORSE] })],
  ])('%s', async (_title, reply) => {
    const wrapper = await openConversation();
    await askAndGet(wrapper, '問題', reply);
    expectInTheOpen(lastCard(wrapper), [NEUTRAL]);
  });

  it('報告也一樣', async () => {
    const sections = [section('work', TEXT, { basis: [GUIREN] })];
    expectInTheOpen(await openReportWith(report({ sections })), [NEUTRAL]);
  });
});
