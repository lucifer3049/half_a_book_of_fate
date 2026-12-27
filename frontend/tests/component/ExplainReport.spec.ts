/**
 * T029、T048：白話報告（US4；FR-006、FR-009、FR-021、FR-023、FR-027、FR-028、FR-030、FR-033）。
 */
import { flushPromises } from '@vue/test-utils';
import type { VueWrapper } from '@vue/test-utils';
import { describe, expect, it, vi } from 'vitest';
import { useExplainStore } from '../../src/stores/explain';
import {
  CHART_REQUEST,
  ENABLED,
  NEW_TERMS,
  TERMS,
  announcement,
  answer,
  ask,
  chooseView,
  clickButton,
  emptySection,
  hasButton,
  openConversation,
  openPage,
  openReport,
  report,
  section,
  sent,
  showChart,
  status,
  useExplainBackend,
  writeReport,
  type Report,
  type SentQuestion,
} from './explain-support';
import { must } from './us5-support';

useExplainBackend();

const WRITE = '產生白話報告';
const RETRY = '再試一次';
const TO_ASK = '改用提問';
const CANDIDATES = 'bazi-us5-2-lichun-candidates';

const panel = (wrapper: VueWrapper) => must(wrapper, '.report');
const sections = (wrapper: VueWrapper) => wrapper.findAll('[data-testid="report-section"]');
const message = (wrapper: VueWrapper) => must(wrapper, '[data-testid="report-message"]');
const focused = () => document.activeElement?.textContent?.trim();

async function openWritten(reply: Report = report()): Promise<VueWrapper> {
  const wrapper = await openReport();
  await (await writeReport(wrapper)).reply(reply);
  return wrapper;
}

describe('入口與同意（FR-006、FR-023）', () => {
  it('三個選項依序是命盤、白話報告、問 AI，預設仍是命盤', async () => {
    const wrapper = await openPage();
    const labels = wrapper.findAll('.explain-tabs label').map((label) => label.text());
    expect(labels).toEqual(['命盤', '白話報告', '問 AI']);
    expect(must(wrapper, '.chart-view').isVisible()).toBe(true);
    expect(wrapper.find('.report').exists()).toBe(false);
  });

  it('同意前不能產生；同意後也不自動產生，按下按鈕才送出一次', async () => {
    const wrapper = await openPage();
    await chooseView(wrapper, 'report');
    expect(wrapper.find('[data-testid="consent"]').exists()).toBe(true);
    expect(hasButton(wrapper, WRITE)).toBe(false);
    await useExplainStore().writeReport();
    expect(sent).toHaveLength(0);

    await clickButton(wrapper, '同意並開始');
    expect(sent).toHaveLength(0);
    expect(focused()).toBe('白話報告');
    const request = await writeReport(wrapper);
    expect(request.url).toBe('/api/v1/explain/bazi/reports');
    expect(request.body).toEqual({ chart_request: CHART_REQUEST, terms_id: TERMS.id });
  });

  it('和「問 AI」共用同一次同意', async () => {
    const wrapper = await openConversation();
    await chooseView(wrapper, 'report');
    expect(hasButton(wrapper, WRITE)).toBe(true);
    expect(sent).toHaveLength(0);
  });

  it('條款改變後重新同意，仍要自己再按一次', async () => {
    const wrapper = await openReport();
    status.next = { ...ENABLED, terms: NEW_TERMS };
    await (await writeReport(wrapper)).fail('EXPLAIN_CONSENT_REQUIRED', 409);
    expect(must(wrapper, '[data-testid="consent"]').text()).toContain('條款更新了');
    await clickButton(wrapper, '同意並開始');
    expect(sent).toHaveLength(1);
    expect((await writeReport(wrapper)).body.terms_id).toBe(NEW_TERMS.id);
  });

  it('模擬供應商在報告頁也標明是模擬的', async () => {
    const code = 'MOCK_NOTHING_SENT';
    status.next = { ...ENABLED, terms: { ...TERMS, retention_code: code, training_code: code } };
    const wrapper = await openReport();
    expect(must(wrapper, '[data-testid="mock-note"]').text()).toContain('模擬');
  });
});

describe('報告內容（US4 #1、#3、#4、#6）', () => {
  it('八段依序，各有標題、文字與命盤依據', async () => {
    const wrapper = await openWritten();
    expect(sections(wrapper).map((item) => must(item, 'h3').text())).toEqual([
      '一句話重點',
      '個性',
      '做事與工作',
      '金錢與財務',
      '與人相處',
      '感情與婚姻',
      '身體與養生',
      '現在的大運與今年',
    ]);
    expect(sections(wrapper).map((item) => item.findAll('p').map((p) => p.text()))).toEqual([
      ['月干辛（劫財），先想再做。'],
      ['個性的第一段。', '個性的第二段。'],
      ['工作的一段。'],
      ['金錢的一段。', '這不是投資建議。'],
      ['相處的一段。'],
      ['感情的一段。', '命盤看不出會不會結婚或分開。'],
      ['養生的一段。', '這不是健康判斷，身體不舒服請看醫生。'],
      ['大運的一段。'],
    ]);
    for (const item of sections(wrapper)) {
      expect(must(item, 'summary').text()).toBe('命盤依據');
      expect(must(item, 'details li').text()).toBe('月干：辛（劫財）');
    }
    expect(panel(wrapper).text()).toContain('由 AI 產生，可能有錯。傳統象徵說法，僅供文化參考。');
    expect(hasButton(wrapper, WRITE)).toBe(false);
  });

  it('固定提醒接在 AI 文字之後、命盤依據之前，螢幕閱讀器讀得到（FR-033）', async () => {
    const wrapper = await openWritten();
    const notes = panel(wrapper).findAll('[data-testid="report-reminder"]');
    expect(notes).toHaveLength(3);
    for (const note of notes) {
      expect(note.element.previousElementSibling?.tagName).toBe('P');
      expect(note.element.nextElementSibling?.tagName).toBe('DETAILS');
      expect(note.element.closest('[aria-hidden], [hidden]')).toBeNull();
    }
  });

  it.each(['replaced', 'undetermined'] as const)(
    '%s 的段落沒有 AI 文字，不附固定提醒（FR-033）',
    async (state) => {
      const wrapper = await openWritten(
        report({
          sections: [
            section('summary', '重點。'),
            emptySection('money', state),
            emptySection('love', state),
            emptySection('wellbeing', state),
          ],
        }),
      );
      expect(sections(wrapper)).toHaveLength(4);
      expect(panel(wrapper).text()).not.toMatch(/投資建議|結婚或分開|健康判斷/);
    },
  );

  it('AI 文字只是純文字', async () => {
    const text = '<b>粗體</b> [連結](https://example.com)';
    const wrapper = await openWritten(report({ sections: [section('summary', text)] }));
    expect(must(sections(wrapper)[0]!, 'p').text()).toBe(text);
    expect(panel(wrapper).find('b, a').exists()).toBe(false);
  });

  it('沒有通過檢查與資料不足的段落各有固定說明，其餘照常', async () => {
    const wrapper = await openWritten(
      report({
        sections: [
          section('summary', '重點。'),
          emptySection('relationships', 'replaced'),
          emptySection('current_luck', 'undetermined'),
        ],
      }),
    );
    const [first, replaced, undetermined] = sections(wrapper);
    expect(first!.text()).toContain('重點。');
    expect(replaced!.text()).toContain('沒有通過檢查');
    expect(undetermined!.text()).toContain('無法判定');
    expect(replaced!.find('details').exists()).toBe(false);
    expect(undetermined!.find('details').exists()).toBe(false);
  });

  it('不認得的段落略過，不讓頁面中斷', async () => {
    const wrapper = await openWritten(
      report({ sections: [section('summary', '重點。'), section('new_key' as 'work', '其他。')] }),
    );
    expect(sections(wrapper)).toHaveLength(1);
  });

  it('全部無法判定時，不說是 AI 寫的', async () => {
    const wrapper = await openWritten(
      report({ sections: [emptySection('summary', 'undetermined')] }),
    );
    expect(panel(wrapper).text()).not.toContain('由 AI 產生');
  });

  it('顯示基準日期與立春前的說明；沒有用到時不顯示', async () => {
    const wrapper = await openWritten(
      report({
        reference_date: '2027-01-10',
        year_note: {
          current_year: 2026,
          current_ganzhi: { stem: 2, branch: 6, index: 42 },
          next_year: 2027,
          next_ganzhi: { stem: 3, branch: 7, index: 43 },
        },
      }),
    );
    expect(panel(wrapper).text()).toContain('以 2027-01-10 計。');
    expect(panel(wrapper).text()).toContain('立春前仍算');

    await showChart();
    await (await writeReport(wrapper)).reply(report());
    expect(panel(wrapper).text()).not.toMatch(/計。|立春前/);
  });
});

describe('等待（US4 #2；FR-027）', () => {
  it('說明要等多久並朗讀，焦點不遺失；完成後朗讀一次', async () => {
    const wrapper = await openReport();
    const request = await writeReport(wrapper);
    expect(panel(wrapper).text()).toContain('兩分鐘');
    expect(announcement(wrapper)).toContain('兩分鐘');
    expect(hasButton(wrapper, WRITE)).toBe(false);
    expect(focused()).toBe('白話報告');
    (must(wrapper, '.report button').element as HTMLElement).focus();
    expect(focused()).toBe('取消');
    await request.reply(report());
    expect(announcement(wrapper)).toBe('報告寫好了。');
    expect(focused()).toBe('白話報告');
  });

  it('等待中再要求一次也只送一個請求', async () => {
    const wrapper = await openReport();
    await writeReport(wrapper);
    await useExplainStore().writeReport();
    expect(sent).toHaveLength(1);
  });

  it.each(['chart', 'ask'] as const)('切到 %s 不會中斷，寫好時朗讀提示', async (view) => {
    const wrapper = await openReport();
    const request = await writeReport(wrapper);
    await chooseView(wrapper, view);
    expect(request.signal.aborted).toBe(false);
    await request.reply(report());
    expect(announcement(wrapper)).toContain('切到「白話報告」');
    await chooseView(wrapper, 'report');
    expect(sections(wrapper)).toHaveLength(8);
    expect(sent).toHaveLength(1);
  });

  it('切走再回來仍在等待', async () => {
    const wrapper = await openReport();
    await writeReport(wrapper);
    await chooseView(wrapper, 'chart');
    await chooseView(wrapper, 'report');
    expect(hasButton(wrapper, '取消')).toBe(true);
  });

  it('取消後可以再產生，遲到的報告不顯示', async () => {
    const wrapper = await openReport();
    const request = await writeReport(wrapper);
    await clickButton(wrapper, '取消');
    expect(request.signal.aborted).toBe(true);
    expect(focused()).toBe('白話報告');
    await request.reply(report());
    expect(sections(wrapper)).toHaveLength(0);
    expect(hasButton(wrapper, WRITE)).toBe(true);
  });

  it('報告和提問互不影響', async () => {
    const wrapper = await openReport();
    const writing = await writeReport(wrapper);
    await chooseView(wrapper, 'ask');
    const asking = await ask(wrapper, '重點是什麼？');
    await clickButton(wrapper, '取消');
    expect(asking.signal.aborted).toBe(true);
    expect(writing.signal.aborted).toBe(false);
    await writing.reply(report());
    await (await ask(wrapper, '工作呢？')).reply(answer());
    await clickButton(wrapper, '清除對話');
    await chooseView(wrapper, 'report');
    expect(sections(wrapper)).toHaveLength(8);
  });
});

describe('保留與清空（data-model §4；FR-009）', () => {
  it('命盤換了就清空，不自動重寫，也不必重新同意', async () => {
    const wrapper = await openWritten();
    await showChart();
    expect(sections(wrapper)).toHaveLength(0);
    expect(hasButton(wrapper, WRITE)).toBe(true);
    expect(sent).toHaveLength(1);
  });

  it('命盤換了時中止並丟棄進行中的報告', async () => {
    const wrapper = await openReport();
    const request = await writeReport(wrapper);
    await showChart();
    expect(request.signal.aborted).toBe(true);
    await request.reply(report());
    expect(sections(wrapper)).toHaveLength(0);
    expect(hasButton(wrapper, WRITE)).toBe(true);
  });

  it('命盤換了時錯誤也清掉', async () => {
    const wrapper = await openReport();
    await (await writeReport(wrapper)).fail('EXPLAIN_BUDGET_REACHED', 503);
    await showChart();
    expect(wrapper.find('[data-testid="report-message"]').exists()).toBe(false);
  });

  it('不寫入瀏覽器儲存空間、cookie 與網址', async () => {
    const before = window.location.href;
    await openWritten();
    expect(localStorage.length + sessionStorage.length).toBe(0);
    expect(document.cookie).toBe('');
    expect(window.location.href).toBe(before);
  });
});

describe('不提供報告的情形', () => {
  it('兩張候選命盤：不必同意就說明原因，並引導改用提問（US4 #5）', async () => {
    const wrapper = await openPage();
    await showChart(CANDIDATES);
    await chooseView(wrapper, 'report');
    expect(message(wrapper).text()).toContain('兩張');
    expect(wrapper.find('[data-testid="consent"]').exists()).toBe(false);
    expect(hasButton(wrapper, WRITE)).toBe(false);
    await clickButton(wrapper, TO_ASK);
    expect(wrapper.find('.ask').exists()).toBe(true);
    expect(document.activeElement?.getAttribute('value')).toBe('ask');
    expect(sent).toHaveLength(0);
  });

  it('後端回 EXPLAIN_REPORT_NOT_SUPPORTED 時說明相同', async () => {
    const wrapper = await openReport();
    await (await writeReport(wrapper)).fail('EXPLAIN_REPORT_NOT_SUPPORTED', 409);
    expect(message(wrapper).text()).toContain('兩張');
    expect(hasButton(wrapper, TO_ASK)).toBe(true);
    expect(hasButton(wrapper, RETRY)).toBe(false);
  });

  it('AI 拒答：不能重送，可以改用提問（FR-021）', async () => {
    const wrapper = await openWritten(report({ kind: 'declined', sections: [] }));
    expect(message(wrapper).text()).toContain('AI 不寫這份報告');
    expect(hasButton(wrapper, RETRY) || hasButton(wrapper, WRITE)).toBe(false);
    expect(hasButton(wrapper, TO_ASK)).toBe(true);
  });

  it('整份沒有通過檢查：可以再試一次', async () => {
    const wrapper = await openWritten(report({ kind: 'safe_fallback', sections: [] }));
    expect(message(wrapper).text()).toContain('沒有通過檢查');
    await (await writeReport(wrapper, RETRY)).reply(report());
    expect(sections(wrapper)).toHaveLength(8);
  });
});

describe('錯誤（FR-021；contracts「錯誤碼」）', () => {
  async function failWith(...args: Parameters<SentQuestion['fail']>): Promise<VueWrapper> {
    const wrapper = await openReport();
    await (await writeReport(wrapper)).fail(...args);
    return wrapper;
  }

  it.each([
    ['EXPLAIN_PROVIDER_UNAVAILABLE', 503],
    ['NEW_CODE', 500],
    [null, 504],
  ])('%s（%i）可以再試', async (code, httpStatus) => {
    const wrapper = await failWith(code, httpStatus);
    expect(message(wrapper).attributes('role')).toBe('alert');
    expect(message(wrapper).text()).toContain('AI 現在沒有回應');
    expect(message(wrapper).text()).not.toMatch(/問題還在|NEW_CODE/);
    expect(focused()).toBe('白話報告');
    const again = await writeReport(wrapper, RETRY);
    expect(again.body).toEqual(sent[0]?.body);
    expect(wrapper.find('[data-testid="report-message"]').exists()).toBe(false);
    await again.reply(report());
    expect(sections(wrapper)).toHaveLength(8);
  });

  it('連線中斷，或收到看不懂的成功回應', async () => {
    const wrapper = await openReport();
    await (await writeReport(wrapper)).disconnect();
    expect(message(wrapper).text()).toContain('AI 現在沒有回應');
    await (await writeReport(wrapper, RETRY)).reply({ hello: 1 });
    expect(message(wrapper).text()).toContain('AI 現在沒有回應');
  });

  it('本小時上限顯示可以再試的時間', async () => {
    const wrapper = await openReport();
    const request = await writeReport(wrapper);
    vi.useFakeTimers({ toFake: ['Date'], now: new Date(2026, 11, 25, 14, 50, 0) });
    await request.fail('EXPLAIN_HOURLY_BUDGET_REACHED', 503, { headers: { 'Retry-After': '600' } });
    expect(message(wrapper).text()).toContain('請在 15:00 以後再試');
    expect(message(wrapper).text()).not.toContain('問題還在');
    expect(hasButton(wrapper, RETRY)).toBe(true);
  });

  it('送得太快顯示秒數；報告沒有使用者的文字，不附求助管道', async () => {
    const wrapper = await failWith('EXPLAIN_RATE_LIMITED', 429, {
      headers: { 'Retry-After': '9' },
    });
    expect(message(wrapper).text()).toContain('請等 9 秒再試');
    expect(message(wrapper).text()).not.toContain('問題還在');
    expect(message(wrapper).text()).not.toContain('1925');
    expect(hasButton(wrapper, RETRY)).toBe(true);
  });

  it.each([
    ['EXPLAIN_BUDGET_REACHED', 503, '下個月恢復'],
    ['EXPLAIN_DISABLED', 503, 'AI 暫停服務'],
    ['CAL_INVALID_DATE', 422, '請重新排盤'],
    ['BAZI_INVALID_SETTING', 422, '請重新排盤'],
  ])('%s 說明原因，不給無效的重試', async (code, httpStatus, text) => {
    const wrapper = await failWith(code, httpStatus);
    expect(message(wrapper).text()).toContain(text);
    expect(hasButton(wrapper, RETRY) || hasButton(wrapper, WRITE)).toBe(false);
    await chooseView(wrapper, 'chart');
    expect(must(wrapper, '.chart-view').isVisible()).toBe(true);
  });

  it('人在別的分頁時朗讀提示；在報告分頁由錯誤畫面宣告', async () => {
    const wrapper = await openReport();
    const first = await writeReport(wrapper);
    await chooseView(wrapper, 'chart');
    await first.fail('EXPLAIN_PROVIDER_UNAVAILABLE', 503);
    expect(announcement(wrapper)).toContain('切到「白話報告」');
    await chooseView(wrapper, 'report');
    await (await writeReport(wrapper, RETRY)).fail('EXPLAIN_PROVIDER_UNAVAILABLE', 503);
    expect(announcement(wrapper)).toBe('');
  });
});

describe('危機文案優先（FR-012）', () => {
  it('還沒確認前，報告分頁也顯示危機文案，不能產生', async () => {
    const wrapper = await openConversation();
    await (await ask(wrapper, '合成句子')).reply(answer({ kind: 'crisis', sections: [] }));
    await chooseView(wrapper, 'report');
    expect(panel(wrapper).find('[data-testid="crisis"]').exists()).toBe(true);
    await useExplainStore().writeReport();
    expect(sent).toHaveLength(1);
    await clickButton(wrapper, '我看過了，想繼續問命盤');
    expect(hasButton(wrapper, WRITE)).toBe(true);
  });

  it('寫好的報告不蓋掉危機文案的朗讀', async () => {
    const wrapper = await openReport();
    const writing = await writeReport(wrapper);
    await chooseView(wrapper, 'ask');
    await (await ask(wrapper, '合成句子')).reply(answer({ kind: 'crisis', sections: [] }));
    const spoken = announcement(wrapper);
    expect(spoken).toContain('1925');
    await writing.reply(report());
    await flushPromises();
    expect(announcement(wrapper)).toBe(spoken);
  });

  it('提問的回答在報告分頁也有提示', async () => {
    const wrapper = await openConversation();
    const request = await ask(wrapper, '重點？');
    await chooseView(wrapper, 'report');
    await request.reply(answer());
    expect(announcement(wrapper)).toContain('切到「問 AI」');
  });
});
