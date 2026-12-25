/**
 * T025：危機文案與求助管道（US2；FR-011、FR-012）。文案逐字抄自 spec「定案危機文案」。
 */
import { flushPromises } from '@vue/test-utils';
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
  fixedAnswer,
  openConversation,
  sent,
  showChart,
  status,
  useExplainBackend,
} from './explain-support';
import { must } from './us5-support';

useExplainBackend();

const APPROVED_TEXT =
  '聽起來你現在真的很辛苦。先不談命盤了，你的狀態比一張命盤重要。如果你有傷害自己的念頭，請先找人陪你：台灣安心專線 1925（24 小時）、生命線 1995、張老師 1980；緊急狀況請打 110 或 119。如果你不在台灣，請聯絡當地的緊急電話。你也可以先告訴一位信任的人，讓他陪你度過這一陣子。等你好一點，想再來看命盤，這裡隨時都在。';
const RESUME = '我看過了，想繼續問命盤';
const ORIGINAL = '我最近真的撐不下去';

async function openCrisis() {
  const wrapper = await openConversation();
  await askAndGet(wrapper, '重點是什麼？');
  await askAndGet(wrapper, ORIGINAL, fixedAnswer('crisis'));
  return wrapper;
}

describe('危機文案（FR-012）', () => {
  it('與核定文字逐字相同', async () => {
    const wrapper = await openCrisis();
    const paragraphs = must(wrapper, '[data-testid="crisis-text"]').findAll('p');
    expect(paragraphs.map((p) => p.text()).join('')).toBe(APPROVED_TEXT);
  });

  it('整段對話與原文都不在畫面和狀態裡，也不能提問', async () => {
    const wrapper = await openCrisis();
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
    const wrapper = await openCrisis();
    expect(must(wrapper, '.ask').text()).not.toMatch(/(?:沒有|沒|未)送/);
  });

  it('模擬供應商的「沒有送出」說明，這時也不顯示', async () => {
    const code = 'MOCK_NOTHING_SENT';
    status.next = { ...ENABLED, terms: { ...TERMS, retention_code: code, training_code: code } };
    const wrapper = await openCrisis();
    expect(must(wrapper, '.ask').text()).not.toMatch(/(?:沒有|沒|未)[^。]{0,4}送/);
    await clickButton(wrapper, RESUME);
    expect(wrapper.find('[data-testid="mock-note"]').exists()).toBe(true);
  });

  it('焦點移到標題，全文朗讀一次', async () => {
    const wrapper = await openCrisis();
    await flushPromises();
    expect(document.activeElement?.textContent).toBe('先照顧你自己');
    expect(announcement(wrapper)).toBe(APPROVED_TEXT);
  });

  it('主動確認後才能繼續，原文不會帶回', async () => {
    const wrapper = await openCrisis();
    await clickButton(wrapper, RESUME);
    expect(wrapper.find('[data-testid="crisis"]').exists()).toBe(false);
    const next = await ask(wrapper, '今年可以留意什麼？');
    expect(next.body.history).toEqual([]);
    expect(JSON.stringify(next.body)).not.toContain(ORIGINAL);
    await next.reply(answer());
    expect(wrapper.findAll('[data-testid="answer"]')).toHaveLength(1);
  });

  it('切換分頁或換命盤都不等於確認', async () => {
    const wrapper = await openCrisis();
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
    await request.reply(fixedAnswer('crisis'));
    expect(must(wrapper, '[data-testid="crisis"]').isVisible()).toBe(true);
    expect(must(wrapper, '.chart-view').isVisible()).toBe(false);
  });
});

describe('危機檢查之前就被擋下的請求（contracts「處理次序」）', () => {
  it.each([
    ['EXPLAIN_RATE_LIMITED', 429],
    ['CAL_RATE_LIMITED', 429],
    ['API_PAYLOAD_TOO_LARGE', 413],
    [null, 413],
    [null, 429],
  ])('%s（%i）附上求助管道', async (code, httpStatus) => {
    const wrapper = await openConversation();
    await (await ask(wrapper, ORIGINAL)).fail(code, httpStatus);
    const help = must(wrapper, '[data-testid="help-lines"]').text();
    expect(APPROVED_TEXT).toContain(help);
    for (const line of ['1925', '1995', '1980', '110', '119']) expect(help).toContain(line);
  });

  it('其他錯誤不附', async () => {
    const wrapper = await openConversation();
    await (await ask(wrapper, '重點？')).fail('EXPLAIN_PROVIDER_UNAVAILABLE', 503);
    expect(wrapper.find('[data-testid="help-lines"]').exists()).toBe(false);
  });
});
