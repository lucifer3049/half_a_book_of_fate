/**
 * T026：各種錯誤（US3；FR-020、FR-021；contracts「錯誤碼」）。問題一律保留，命盤不受影響。
 */
import { describe, expect, it, vi } from 'vitest';
import {
  announcement,
  answer,
  ask,
  askAndGet,
  chooseView,
  clickButton,
  fixedAnswer,
  hasButton,
  inputValue,
  openConversation,
  sent,
  type,
  useExplainBackend,
} from './explain-support';
import { must } from './us5-support';

useExplainBackend();

const RETRY = '再試一次';

async function failWith(
  code: string | null,
  httpStatus: number,
  extra?: { details?: object; headers?: Record<string, string> },
) {
  const wrapper = await openConversation();
  await (await ask(wrapper, '重點是什麼？')).fail(code, httpStatus, extra);
  return { wrapper, error: must(wrapper, '[data-testid="ask-error"]') };
}

describe('逾時與供應商錯誤可以重試（US3 #1）', () => {
  it.each([
    ['EXPLAIN_PROVIDER_UNAVAILABLE', 503],
    ['API_INTERNAL_ERROR', 500],
    ['NEW_CODE', 503],
    [null, 504],
  ])('%s（%i）', async (code, httpStatus) => {
    const { wrapper, error } = await failWith(code, httpStatus);
    expect(error.attributes('role')).toBe('alert');
    expect(error.text()).toContain('AI 現在沒有回應');
    expect(error.text()).not.toContain('NEW_CODE');
    expect(inputValue(wrapper)).toBe('重點是什麼？');
    await must(wrapper, '.ask form').trigger('submit');
    expect(sent[1]?.body).toEqual(sent[0]?.body);
    await sent[1]!.reply(answer());
    expect(wrapper.find('[data-testid="ask-error"]').exists()).toBe(false);
    expect(wrapper.findAll('[data-testid="answer"]')).toHaveLength(1);
    expect(inputValue(wrapper)).toBe('');
  });

  it('連線中斷，或收到看不懂的成功回應', async () => {
    const wrapper = await openConversation();
    await (await ask(wrapper, '重點？')).disconnect();
    expect(must(wrapper, '[data-testid="ask-error"]').text()).toContain('AI 現在沒有回應');
    await (await ask(wrapper, '重點？')).reply({ hello: 1 });
    expect(must(wrapper, '[data-testid="ask-error"]').text()).toContain('AI 現在沒有回應');
  });

  it('按鈕寫「再試一次」；改了問題就恢復「送出」', async () => {
    const { wrapper } = await failWith('EXPLAIN_PROVIDER_UNAVAILABLE', 503);
    expect(hasButton(wrapper, RETRY)).toBe(true);
    await type(wrapper, '換一題');
    expect(hasButton(wrapper, RETRY)).toBe(false);
    expect(hasButton(wrapper, '送出')).toBe(true);
  });

  it('焦點回到輸入框，命盤照常', async () => {
    const { wrapper } = await failWith('EXPLAIN_PROVIDER_UNAVAILABLE', 503);
    expect(document.activeElement?.id).toBe('ask-text');
    await chooseView(wrapper, 'chart');
    expect(must(wrapper, '.chart-view').isVisible()).toBe(true);
  });

  it('失敗的一題不帶入前文', async () => {
    const wrapper = await openConversation();
    await askAndGet(wrapper, '一');
    await (await ask(wrapper, '二')).fail('EXPLAIN_PROVIDER_UNAVAILABLE', 503);
    const { history } = (await ask(wrapper, '三')).body;
    expect(history.map((entry) => entry.text)).toHaveLength(2);
    expect(history[0]?.text).toBe('一');
  });

  it('按建議的問題失敗時，不蓋掉已經打的字', async () => {
    const wrapper = await openConversation();
    await type(wrapper, '打到一半');
    await clickButton(wrapper, '這張盤的重點是什麼？');
    await sent[0]!.fail('EXPLAIN_PROVIDER_UNAVAILABLE', 503);
    expect(inputValue(wrapper)).toBe('打到一半');
    expect(hasButton(wrapper, '這張盤的重點是什麼？')).toBe(true);
  });

  it('人在命盤分頁時朗讀提示', async () => {
    const wrapper = await openConversation();
    const request = await ask(wrapper, '重點？');
    await chooseView(wrapper, 'chart');
    await request.fail('EXPLAIN_PROVIDER_UNAVAILABLE', 503);
    expect(announcement(wrapper)).toContain('AI 沒有回答');
  });
});

describe('上限與停用（US3 #2～#4）', () => {
  it('本小時上限：顯示可以再試的時間', async () => {
    vi.useFakeTimers({ toFake: ['Date'], now: new Date(2026, 11, 25, 14, 37, 12) });
    const { wrapper, error } = await failWith('EXPLAIN_HOURLY_BUDGET_REACHED', 503, {
      headers: { 'Retry-After': '1368' },
    });
    expect(error.text()).toContain('現在使用的人較多');
    expect(error.text()).toContain('15:00');
    expect(inputValue(wrapper)).toBe('重點是什麼？');
    expect(hasButton(wrapper, RETRY)).toBe(false);
  });

  it('本小時上限：沒有附時間時說下一個整點', async () => {
    const { error } = await failWith('EXPLAIN_HOURLY_BUDGET_REACHED', 503);
    expect(error.text()).toContain('下一個整點');
  });

  it('送得太快：顯示要等的秒數', async () => {
    const { wrapper, error } = await failWith('EXPLAIN_RATE_LIMITED', 429, {
      headers: { 'Retry-After': '7' },
    });
    expect(error.text()).toContain('請等 7 秒再試');
    expect(inputValue(wrapper)).toBe('重點是什麼？');
  });

  it.each([
    ['EXPLAIN_BUDGET_REACHED', '本月 AI 額度已用完'],
    ['EXPLAIN_DISABLED', 'AI 暫停服務'],
  ])('%s：說明暫停，問題還在', async (code, title) => {
    const { wrapper, error } = await failWith(code, 503);
    expect(error.text()).toContain(title);
    expect(error.text()).toContain('命盤照常可以看');
    expect(inputValue(wrapper)).toBe('重點是什麼？');
    expect(hasButton(wrapper, RETRY)).toBe(false);
  });
});

describe('問題需要修改', () => {
  it('個資：說明找到的類別，不說內容', async () => {
    const { wrapper, error } = await failWith('EXPLAIN_PERSONAL_DATA', 422, {
      details: { categories: ['birth_date', 'phone', 'new_category'] },
    });
    expect(error.text()).toContain('問題裡有出生日期、電話、個人資料');
    expect(error.text()).toContain('請刪掉再送出');
    expect(inputValue(wrapper)).toBe('重點是什麼？');
    expect(hasButton(wrapper, RETRY)).toBe(false);
  });

  it('過長：整段還在輸入框', async () => {
    const wrapper = await openConversation();
    const long = '問'.repeat(230);
    const request = await ask(wrapper, long);
    await request.fail('EXPLAIN_INVALID_QUESTION', 422, { details: { field: 'question' } });
    expect(must(wrapper, '[data-testid="ask-error"]').text()).toContain('200 字以內');
    expect(inputValue(wrapper)).toBe(long);
  });

  it('前文不被接受：請使用者清除對話', async () => {
    const { error } = await failWith('EXPLAIN_INVALID_QUESTION', 422, {
      details: { field: 'history' },
    });
    expect(error.text()).toContain('請清除對話');
  });

  it('命盤無法重新計算', async () => {
    const { error } = await failWith('CAL_LONGITUDE_REQUIRED', 422);
    expect(error.text()).toContain('請重新排盤');
  });
});

describe('拒答（FR-021）', () => {
  it('顯示固定說明，沒有重送同一題的按鈕，輸入框是空的', async () => {
    const wrapper = await openConversation();
    await askAndGet(wrapper, '重點是什麼？', fixedAnswer('declined'));
    expect(must(wrapper, '[data-testid="answer"]').text()).toContain('AI 不回答這一題');
    expect(hasButton(wrapper, RETRY)).toBe(false);
    expect(inputValue(wrapper)).toBe('');
    expect(sent).toHaveLength(1);
  });
});
