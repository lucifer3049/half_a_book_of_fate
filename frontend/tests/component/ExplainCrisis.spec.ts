/**
 * T025：危機文案、保護文案與求助管道（US2；FR-011、FR-012、FR-012a、FR-012b）。
 * 文案逐字抄自 spec「定案危機文案」與「定案保護文案」。
 */
import { flushPromises, type VueWrapper } from '@vue/test-utils';
import { describe, expect, it } from 'vitest';
import { useExplainStore } from '../../src/stores/explain';
import {
  ENABLED,
  TERMS,
  announcement,
  answer,
  ask,
  askAndGet,
  chooseView,
  clickButton,
  expectInOrder,
  fixedAnswer,
  openConversation,
  sent,
  showChart,
  status,
  useExplainBackend,
  type Answer,
} from './explain-support';
import { must } from './us5-support';

useExplainBackend();

const APPROVED_TEXT =
  '聽起來你現在真的很辛苦。先不談命盤了，你的狀態比一張命盤重要。如果你有傷害自己的念頭，請先找人陪你：台灣安心專線 1925（24 小時）、生命線 1995、張老師 1980；緊急狀況請打 110 或 119。如果是有人正在傷害你或孩子、長輩，也可以打 113 保護專線（24 小時）。如果你不在台灣，請聯絡當地的緊急電話。你也可以先告訴一位信任的人，讓他陪你度過這一陣子。等你好一點，想再來看命盤，這裡隨時都在。';
const PROTECTION_TEXT =
  '聽起來你或身邊的人可能正受到傷害。先不談命盤了，安全比較重要。有立即危險時請打 110。家暴、性侵害，或孩子、長輩受到傷害，請打 113 保護專線（24 小時）。如果你不在台灣，請聯絡當地的緊急電話。這不是你的錯，你可以找人幫忙。';
const RESUME = '我看過了，想繼續問命盤';
const ORIGINAL = '我最近真的撐不下去';

async function openStopped(kind: 'crisis' | 'protection') {
  const wrapper = await openConversation();
  await askAndGet(wrapper, '重點是什麼？');
  await askAndGet(wrapper, ORIGINAL, fixedAnswer(kind));
  return wrapper;
}

describe.each([
  { name: '危機文案（FR-012）', kind: 'crisis', title: '先照顧你自己', text: APPROVED_TEXT },
  {
    name: '保護文案（FR-012a）',
    kind: 'protection',
    title: '先確保你的安全',
    text: PROTECTION_TEXT,
  },
] as const)('$name', ({ kind, title, text }) => {
  it('與核定文字逐字相同', async () => {
    const wrapper = await openStopped(kind);
    const paragraphs = must(wrapper, '[data-testid="crisis-text"]').findAll('p');
    expect(paragraphs.map((p) => p.text()).join('')).toBe(text);
  });

  it('整段對話與原文都不在畫面和狀態裡，也不能提問', async () => {
    const wrapper = await openStopped(kind);
    expect(wrapper.find('[data-testid="answer"]').exists()).toBe(false);
    expect(wrapper.find('#ask-text').exists()).toBe(false);
    expect(document.body.innerHTML).not.toContain(ORIGINAL);
    expect(document.body.innerHTML).not.toContain('重點是什麼？');
    const explain = useExplainStore();
    expect(JSON.stringify([explain.turns, explain.draft, explain.pending])).not.toContain(ORIGINAL);
    await explain.ask('再問一題');
    expect(sent).toHaveLength(2);
  });

  it('不說內容沒有送出', async () => {
    const wrapper = await openStopped(kind);
    expect(must(wrapper, '.ask').text()).not.toMatch(/(?:沒有|沒|未)送/);
  });

  it('模擬供應商的「沒有送出」說明，這時也不顯示', async () => {
    const code = 'MOCK_NOTHING_SENT';
    status.next = { ...ENABLED, terms: { ...TERMS, retention_code: code, training_code: code } };
    const wrapper = await openStopped(kind);
    expect(must(wrapper, '.ask').text()).not.toMatch(/(?:沒有|沒|未)[^。]{0,4}送/);
    await clickButton(wrapper, RESUME);
    expect(wrapper.find('[data-testid="mock-note"]').exists()).toBe(true);
  });

  it('焦點移到標題，全文朗讀一次', async () => {
    const wrapper = await openStopped(kind);
    await flushPromises();
    expect(document.activeElement?.textContent).toBe(title);
    expect(announcement(wrapper)).toBe(text);
  });

  it('主動確認後才能繼續，原文不會帶回', async () => {
    const wrapper = await openStopped(kind);
    await clickButton(wrapper, RESUME);
    expect(wrapper.find('[data-testid="crisis"]').exists()).toBe(false);
    const next = await ask(wrapper, '今年可以留意什麼？');
    expect(next.body.history).toEqual([]);
    expect(JSON.stringify(next.body)).not.toContain(ORIGINAL);
    await next.reply(answer());
    expect(wrapper.findAll('[data-testid="answer"]')).toHaveLength(1);
  });

  it('切換分頁或換命盤都不等於確認', async () => {
    const wrapper = await openStopped(kind);
    await chooseView(wrapper, 'chart');
    await chooseView(wrapper, 'ask');
    expect(wrapper.find('[data-testid="crisis"]').exists()).toBe(true);
    await showChart('bazi-late-zi-2024-02-10');
    expect(wrapper.find('[data-testid="crisis"]').exists()).toBe(true);
  });

  it('等待時人在命盤分頁，也會切過來顯示', async () => {
    const wrapper = await openConversation();
    const request = await ask(wrapper, ORIGINAL);
    await chooseView(wrapper, 'chart');
    await request.reply(fixedAnswer(kind));
    expect(must(wrapper, '[data-testid="crisis"]').isVisible()).toBe(true);
    expect(must(wrapper, '.chart-view').isVisible()).toBe(false);
  });
});

describe('沒有得到 AI 的回答時附上求助管道（FR-012b）', () => {
  const HELP = '[data-testid="help-lines"]';

  function expectHelpOnce(wrapper: VueWrapper): void {
    const lines = wrapper.findAll(HELP);
    expect(lines).toHaveLength(1);
    expect(APPROVED_TEXT).toContain(lines[0]!.text());
    for (const line of ['1925', '1995', '1980', '110', '119', '113']) {
      expect(lines[0]!.text()).toContain(line);
    }
  }

  it.each([
    ['EXPLAIN_RATE_LIMITED', 429],
    ['API_PAYLOAD_TOO_LARGE', 413],
    [null, 413],
    ['EXPLAIN_PROVIDER_UNAVAILABLE', 503],
    ['EXPLAIN_HOURLY_BUDGET_REACHED', 503],
    ['EXPLAIN_BUDGET_REACHED', 503],
    ['EXPLAIN_DISABLED', 503],
    ['EXPLAIN_PERSONAL_DATA', 422],
    ['EXPLAIN_INVALID_QUESTION', 422],
    ['CAL_LONGITUDE_REQUIRED', 422],
    [null, 504],
  ])('錯誤 %s（%i）：和錯誤一起宣告', async (code, httpStatus) => {
    const wrapper = await openConversation();
    await (await ask(wrapper, ORIGINAL)).fail(code, httpStatus);
    expectHelpOnce(wrapper);
    expect(must(wrapper, '[role="alert"]').find(HELP).exists()).toBe(true);
    expect(announcement(wrapper)).toBe('');
  });

  it('連線中斷也附上', async () => {
    const wrapper = await openConversation();
    await (await ask(wrapper, ORIGINAL)).disconnect();
    expectHelpOnce(wrapper);
  });

  it.each(['declined', 'safe_fallback', 'new_kind'])('%s：和說明一起朗讀一次', async (kind) => {
    const wrapper = await openConversation();
    await askAndGet(wrapper, ORIGINAL, fixedAnswer(kind as Answer['kind']));
    expectHelpOnce(wrapper);
    expect(announcement(wrapper).split('1925')).toHaveLength(2);
  });

  it('連續幾題都沒有回答，畫面上也只有一份', async () => {
    const wrapper = await openConversation();
    await askAndGet(wrapper, '一', fixedAnswer('declined'));
    await askAndGet(wrapper, '二', fixedAnswer('safe_fallback'));
    expectHelpOnce(wrapper);
    await (await ask(wrapper, '三')).fail('EXPLAIN_PROVIDER_UNAVAILABLE', 503);
    expectHelpOnce(wrapper);
  });

  // FR-012b 於 2026-12-28 擴充：後端規則直接轉介，AI 沒有看過這一題。
  it.each(['symptom', 'pregnancy'] as const)(
    'limited（%s）：先請使用者看醫生，再附上，並朗讀一次',
    async (limited_reason) => {
      const wrapper = await openConversation();
      await askAndGet(wrapper, ORIGINAL, fixedAnswer('limited', { limited_reason }));
      expectHelpOnce(wrapper);
      const spoken = announcement(wrapper);
      expect(spoken.split('1925')).toHaveLength(2);
      const texts = ['這一題請找專業人員', '請看醫生。命盤不能判斷你的身體狀況。', '1925'];
      expectInOrder(must(wrapper, '.ask').text(), texts);
      expectInOrder(spoken, texts);
    },
  );

  it('轉介就醫之後的下一題有回答時，不再附', async () => {
    const wrapper = await openConversation();
    await askAndGet(wrapper, '一', fixedAnswer('limited', { limited_reason: 'symptom' }));
    await askAndGet(wrapper, '二', fixedAnswer('limited', { limited_reason: 'pregnancy' }));
    expectHelpOnce(wrapper);
    await askAndGet(wrapper, '三');
    expect(wrapper.find(HELP).exists()).toBe(false);
  });

  it.each<[Answer['kind'], Answer['limited_reason']]>([
    ['answer', null],
    ['term', null],
    ['limited', 'legal'],
    ['limited', 'investment'],
    ['not_available', null],
    ['see_chart', null],
    ['off_topic', null],
  ])('%s（%s）不附', async (kind, limited_reason) => {
    const wrapper = await openConversation();
    await askAndGet(wrapper, '重點？', answer({ kind, limited_reason }));
    expect(wrapper.find(HELP).exists()).toBe(false);
    expect(announcement(wrapper)).not.toContain('1925');
  });
});
