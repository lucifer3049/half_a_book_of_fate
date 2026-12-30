/**
 * T024、T058：提問頁面（US1、US2、US6；FR-001、FR-005～FR-007、FR-009、FR-015、FR-027、FR-028、
 * FR-030、FR-033）。系統補上的說明與健康另見 ExplainFindings、ExplainHealth、ExplainDisclaimer。
 */
import { flushPromises, type VueWrapper } from '@vue/test-utils';
import { describe, expect, it, vi } from 'vitest';
import { useChartStore } from '../../src/stores/chart';
import { useExplainStore } from '../../src/stores/explain';
import { DISCLAIMER, warning } from '../fixtures/explain/findings';
import {
  CHART_REQUEST,
  ENABLED,
  MONTH_STEM,
  NEW_TERMS,
  TERMS,
  announcement,
  answer,
  answerWith,
  ask,
  askAndGet,
  chooseView,
  clickButton,
  expectInOrder,
  expectNoCodes,
  fixedAnswer,
  hasButton,
  inputValue,
  openAsk,
  openConversation,
  openPage,
  sent,
  showChart,
  status,
  textAnswer,
  type,
  useExplainBackend,
  type Answer,
} from './explain-support';
import { must } from './us5-support';

useExplainBackend();

const PROMPT = '想從哪裡開始？';

describe('入口（FR-021；US3 #3）', () => {
  it.each([
    ['停用', { enabled: false, unavailable_code: 'EXPLAIN_DISABLED' as const, terms: null }],
    ['讀不到狀態', null],
  ])('%s時沒有入口，命盤外面不多任何元素', async (_title, next) => {
    status.next = next;
    const wrapper = await openPage();
    expect(wrapper.find('input[name="explain-view"]').exists()).toBe(false);
    expect(wrapper.text()).not.toContain('問 AI');
    expect(must(wrapper, '.chart-view').element.parentElement?.className).toContain('mod-main');
  });

  it('本月額度用完時沒有入口，在命盤上方說明原因', async () => {
    status.next = { enabled: false, unavailable_code: 'EXPLAIN_BUDGET_REACHED', terms: null };
    const wrapper = await openPage();
    expect(wrapper.find('input[name="explain-view"]').exists()).toBe(false);
    const note = must(wrapper, '[data-testid="budget-note"]');
    expect(note.text()).toBe('本月 AI 額度已用完，下個月恢復。命盤照常可以看。');
    expect(note.element.nextElementSibling).toBe(must(wrapper, '.chart-view').element);
  });

  it('可用時預設仍是命盤；還沒排盤時沒有入口', async () => {
    const wrapper = await openPage();
    expect(wrapper.find('input[name="explain-view"]').exists()).toBe(true);
    expect(wrapper.find('.ask').exists()).toBe(false);
    expect(must(wrapper, '.chart-view').isVisible()).toBe(true);
    useChartStore().reset();
    await flushPromises();
    expect(wrapper.find('input[name="explain-view"]').exists()).toBe(false);
  });
});

describe('同意（FR-006、FR-007；US1 #1）', () => {
  it('列出送出與不送出的內容、供應商、兩個模型、保留與訓練', async () => {
    const wrapper = await openAsk();
    const text = must(wrapper, '[data-testid="consent"]').text();
    for (const part of [
      '你打的字，原樣送出',
      '命盤結果',
      '追問時，也會送出前面最多三組問答',
      '出生日期、時間與地點',
      '四柱反推大概的出生日期和時辰',
      '四柱與大運推得性別',
      '請不要寫姓名',
      '甲公司',
      'acme-1 回答',
      'acme-check',
      '複查',
      '30 天',
      '2 年',
      '7 年',
      '不會用來訓練模型',
      '本站不保存對話',
      '不同意也沒關係',
    ]) {
      expect(text, part).toContain(part);
    }
    expect(text).not.toMatch(/Claude|Anthropic/);
  });

  it('送出的內容寫明今明兩年、未來十年的解讀依據，以及其中的家庭與健康傾向（FR-006）', async () => {
    const wrapper = await openAsk();
    const list = must(wrapper, 'section[aria-labelledby="consent-sent"]').text();
    expect(list).toMatch(/今年[^。；]*明年|流年/);
    expect(list).toMatch(/十年/);
    expect(list).toMatch(/家庭/);
    expect(list).toMatch(/健康/);
  });

  it('說明複查的 AI 看不到問題（FR-013a）', async () => {
    const wrapper = await openAsk();
    expect(must(wrapper, '[data-testid="consent"]').text()).toMatch(
      /複查[^。；]*(?:看不到|不會看到|收不到|不含)[^。；]*問題/,
    );
  });

  it('同意前沒有輸入框，也不能送出', async () => {
    const wrapper = await openAsk();
    expect(wrapper.find('#ask-text').exists()).toBe(false);
    await useExplainStore().ask('重點是什麼');
    expect(sent).toHaveLength(0);
  });

  it('條款代碼不認得時不能同意', async () => {
    status.next = { ...ENABLED, terms: { ...TERMS, retention_code: 'NEW_CODE' } };
    const wrapper = await openAsk();
    expect(hasButton(wrapper, '同意並開始')).toBe(false);
    expect(wrapper.text()).not.toContain('NEW_CODE');
    expect(wrapper.text()).toContain('暫時不能提問');
  });

  it('模擬供應商清楚標明是模擬的，提問時也看得到', async () => {
    const code = 'MOCK_NOTHING_SENT';
    status.next = { ...ENABLED, terms: { ...TERMS, retention_code: code, training_code: code } };
    const wrapper = await openConversation();
    const note = must(wrapper, '[data-testid="mock-note"]').text();
    expect(note).toContain('模擬');
    expect(note).toContain('沒有把資料送出去');
  });

  it('真的供應商不顯示模擬的說明', async () => {
    const wrapper = await openConversation();
    expect(wrapper.find('[data-testid="mock-note"]').exists()).toBe(false);
  });

  it('條款改變後重新同意，問題還在，也不必重打', async () => {
    const wrapper = await openConversation();
    const first = await ask(wrapper, '工作呢？');
    expect(first.body.terms_id).toBe(TERMS.id);
    status.next = { ...ENABLED, terms: NEW_TERMS };
    await first.fail('EXPLAIN_CONSENT_REQUIRED', 409);
    const consent = must(wrapper, '[data-testid="consent"]');
    expect(consent.text()).toContain('條款更新了');
    expect(consent.text()).toContain('1925');
    expect(consent.text()).toContain('113');
    expect(consent.text()).toContain('乙公司');
    expect(document.activeElement?.textContent).toContain('條款更新了');
    await clickButton(wrapper, '同意並開始');
    expect(inputValue(wrapper)).toBe('工作呢？');
    await must(wrapper, '.ask form').trigger('submit');
    expect(sent[1]?.body.terms_id).toBe(NEW_TERMS.id);
  });
});

describe('提問與回答（FR-001、FR-003、FR-005、FR-015、FR-028）', () => {
  it('送出命盤請求、問題與條款；顯示白話回答、依據與標示', async () => {
    const wrapper = await openConversation();
    const request = await ask(wrapper, '重點是什麼？');
    expect(request.url).toBe('/api/v1/explain/bazi/answers');
    expect(request.body).toEqual({
      chart_request: CHART_REQUEST,
      question: '重點是什麼？',
      history: [],
      terms_id: TERMS.id,
    });
    await request.reply(answer());
    const card = must(wrapper, '[data-testid="answer"]');
    expect(card.findAll('p').map((p) => p.text())).toEqual(
      expect.arrayContaining(['月干辛（劫財），做事習慣先想清楚。', '可以先試一件小事。']),
    );
    expectInOrder(card.text(), [
      '月干辛（劫財），做事習慣先想清楚。',
      '可以先試一件小事。',
      DISCLAIMER,
      '月干：辛（劫財）',
    ]);
    expect(must(wrapper, '[data-testid="basis"] li').text()).toBe('月干：辛（劫財）');
    expect(card.text()).not.toContain('{{');
    expect(inputValue(wrapper)).toBe('');
  });

  it('按建議的問題就送出；回答後換成建議的下一題', async () => {
    const wrapper = await openConversation();
    await clickButton(wrapper, '這張盤的重點是什麼？');
    expect(sent[0]?.body.question).toBe('這張盤的重點是什麼？');
    await sent[0]!.reply(answer());
    expect(wrapper.findAll('.ask__chips button').map((b) => b.text())).toEqual([
      '今年可以留意什麼？',
    ]);
  });

  it('AI 文字只是純文字，不變成標記或連結', async () => {
    const wrapper = await openConversation();
    const text = '<img src=x onerror=alert(1)> <a href="https://example.com">點我</a> **粗體**';
    await askAndGet(wrapper, '重點？', textAnswer(text));
    const card = must(wrapper, '[data-testid="answer"]');
    expect(card.find('img, a, strong, b').exists()).toBe(false);
    expect(card.text()).toContain(text);
  });

  it('問題本身也只是純文字', async () => {
    const wrapper = await openConversation();
    await askAndGet(wrapper, '<b>重點</b>');
    expect(must(wrapper, '.ask__question').find('b').exists()).toBe(false);
  });

  it('不認得的事實、名詞與類別都不會讓頁面中斷', async () => {
    const wrapper = await openConversation();
    await askAndGet(
      wrapper,
      '重點？',
      answer({
        sections: [
          {
            key: 'body',
            parts: [
              { type: 'fact', id: 'weather.today' },
              { type: 'text', text: '與' },
              { type: 'term', code: 'new_term' },
            ],
            basis: [{ id: 'weather.today', candidate: null, params: {} }],
            added_signals: [],
            health: [],
          },
        ],
        next_questions: ['new' as 'this_year'],
      }),
    );
    expect(must(wrapper, '[data-testid="answer"]').text()).toContain('命盤的這一項與這個名詞');
    await askAndGet(wrapper, '再問', fixedAnswer('new_kind' as 'declined'));
    expect(wrapper.text()).toContain('這一題沒有適合的回答');
  });

  it('用到流年時顯示基準日期與立春前的說明', async () => {
    const wrapper = await openConversation();
    await askAndGet(
      wrapper,
      '今年？',
      answer({
        reference_date: '2027-01-10',
        year_note: {
          current_year: 2026,
          current_ganzhi: { stem: 2, branch: 6, index: 42 },
          next_year: 2027,
          next_ganzhi: { stem: 3, branch: 7, index: 43 },
        },
      }),
    );
    const basis = must(wrapper, '[data-testid="basis"]').text();
    expect(basis).toContain('以 2027-01-10 計');
    expect(basis).toContain('立春前仍算丙午年');
  });

  it.each([
    ['not_available', '本站沒有這項判定'],
    ['see_chart', '這一項請看命盤'],
    ['off_topic', '我只回答這張命盤的問題'],
    ['safe_fallback', '這一題沒有適合的回答'],
  ] as const)('%s 顯示固定文案，不附 AI 的免責聲明（FR-033）', async (kind, title) => {
    const wrapper = await openConversation();
    await askAndGet(wrapper, '問題', fixedAnswer(kind));
    const text = must(wrapper, '[data-testid="answer"]').text();
    expect(text).toContain(title);
    expect(text).not.toMatch(/由 AI 產生|免責聲明/);
  });

  const SEE_DOCTOR = '請看醫生。命盤不能判斷身體狀況。';
  const SEE_EXPERT = '請找合格的專業人員。命盤沒有這方面的資料。';

  it.each([
    ['symptom', SEE_DOCTOR, SEE_EXPERT],
    ['pregnancy', SEE_DOCTOR, SEE_EXPERT],
    ['legal', SEE_EXPERT, SEE_DOCTOR],
    ['investment', SEE_EXPERT, SEE_DOCTOR],
  ] as const)('受限（%s）：說明該找誰（FR-033）', async (limited_reason, text, other) => {
    const wrapper = await openConversation();
    await askAndGet(wrapper, '合成問題', fixedAnswer('limited', { limited_reason }));
    const card = must(wrapper, '[data-testid="answer"]');
    expect(must(card, 'h3').text()).toBe('這一題請找專業人員');
    expect(card.text()).toContain(text);
    expect(card.text()).not.toContain(other);
    expect(card.text()).not.toContain('命盤不能斷定結果');
    expect(announcement(wrapper)).toContain(text);
  });

  it('投資問題先請使用者找專業人員，再接 AI 談命盤的文字', async () => {
    const wrapper = await openConversation();
    const reply = textAnswer('錢比較適合慢慢存。', {
      kind: 'limited',
      limited_reason: 'investment',
    });
    await askAndGet(wrapper, '買哪支股票', reply);
    const card = must(wrapper, '[data-testid="answer"]');
    expectInOrder(card.text(), [
      '這一題請找專業人員',
      SEE_EXPERT,
      '錢比較適合慢慢存。',
      DISCLAIMER,
    ]);
  });

  it('不認得的受限原因仍請使用者找專業人員，不漏出代碼', async () => {
    const wrapper = await openConversation();
    for (const limited_reason of ['new_reason' as 'legal', 'toString' as 'legal', null]) {
      await askAndGet(wrapper, '合成問題', fixedAnswer('limited', { limited_reason }));
    }
    const cards = wrapper.findAll('[data-testid="answer"]');
    expect(cards.map((card) => must(card, 'h3').text())).toEqual(
      cards.map(() => '這一題請找專業人員'),
    );
    for (const card of cards) expectNoCodes(card.text());
  });
});

describe('輸入（contracts「處理次序」）', () => {
  it('換行與控制字元換成空白', async () => {
    const wrapper = await openConversation();
    const request = await ask(wrapper, '  第一行\r\n第二行\t結尾\n');
    expect(request.body.question).toBe('第一行 第二行 結尾');
  });

  it('過長的問題整段送出，不截斷；計數只在接近上限時出現', async () => {
    const wrapper = await openConversation();
    await type(wrapper, '問'.repeat(179));
    expect(wrapper.find('[data-testid="counter"]').exists()).toBe(false);
    await type(wrapper, '問'.repeat(180));
    expect(must(wrapper, '[data-testid="counter"]').text()).toBe('180／200');
    await type(wrapper, '問'.repeat(260));
    expect(must(wrapper, '[data-testid="counter"]').text()).toBe('260／200，多了 60 字');
    expect(must(wrapper, '#ask-text').attributes('maxlength')).toBeUndefined();
    await must(wrapper, '.ask form').trigger('submit');
    expect(sent[0]?.body.question).toHaveLength(260);
  });

  it('空白的問題不能送出', async () => {
    const wrapper = await openConversation();
    await type(wrapper, ' \n ');
    expect(must(wrapper, '.ask form button').attributes('disabled')).toBeDefined();
    await must(wrapper, '.ask form').trigger('submit');
    expect(sent).toHaveLength(0);
  });

  it('Enter 送出；選字中的 Enter 與 Shift+Enter 不送出', async () => {
    const wrapper = await openConversation();
    await type(wrapper, '重點？');
    const input = must(wrapper, '#ask-text');
    await input.trigger('keydown', { key: 'Enter', isComposing: true });
    await input.trigger('keydown', { key: 'Enter', keyCode: 229 });
    await input.trigger('keydown', { key: 'Enter', shiftKey: true });
    expect(sent).toHaveLength(0);
    await input.trigger('keydown', { key: 'Enter' });
    expect(sent).toHaveLength(1);
  });
});

describe('前文（contracts「前文」）', () => {
  it('追問帶回問題與佔位代碼格式的回答', async () => {
    const wrapper = await openConversation();
    await askAndGet(
      wrapper,
      '重點？',
      answer({
        sections: [
          {
            key: 'body',
            parts: [
              { type: 'fact', id: MONTH_STEM.id },
              { type: 'text', text: '是一種\n' },
              { type: 'term', code: 'jiecai' },
            ],
            basis: [MONTH_STEM],
            added_signals: [],
            health: [],
          },
        ],
      }),
    );
    expect((await ask(wrapper, '那工作呢？')).body.history).toEqual([
      { role: 'user', text: '重點？' },
      { role: 'assistant', text: '{{fact:pillar.month.stem}}是一種\n{{term:jiecai}}' },
    ]);
  });

  it('只帶 answer、term、limited 的回合', async () => {
    const wrapper = await openConversation();
    await askAndGet(wrapper, '一', textAnswer('甲'));
    await askAndGet(wrapper, '二', fixedAnswer('declined'));
    await askAndGet(wrapper, '三', fixedAnswer('safe_fallback'));
    await askAndGet(wrapper, '四', textAnswer('乙', { kind: 'term' }));
    await askAndGet(wrapper, '五', textAnswer('不該有的文字', { kind: 'off_topic' }));
    await askAndGet(wrapper, '六', textAnswer('丙', { kind: 'limited' }));
    await askAndGet(wrapper, '七', fixedAnswer('limited'));
    const { history } = (await ask(wrapper, '八')).body;
    expect(history.map((entry) => entry.text)).toEqual(['一', '甲', '四', '乙', '六', '丙']);
  });

  /** 沒有 AI 文字的投資轉介；頁面上只有固定提醒，或再加系統的說明。 */
  const REFERRAL = fixedAnswer('limited', { limited_reason: 'investment' });
  const REMINDER = '這一題請找專業人員。請找合格的專業人員。命盤沒有這方面的資料。';

  it('投資的問題只有固定提醒時，也帶回問題與那段提醒（FR-011）', async () => {
    const wrapper = await openConversation();
    await askAndGet(wrapper, '今年適合買股票嗎？', REFERRAL);
    expect((await ask(wrapper, '那明年呢？')).body.history).toEqual([
      { role: 'user', text: '今年適合買股票嗎？' },
      { role: 'assistant', text: REMINDER },
    ]);
  });

  it('下面還有系統的說明時，帶回的仍只有提醒', async () => {
    const wrapper = await openConversation();
    const { limited_reason } = REFERRAL;
    const added_signals = [warning('money.peer_rob')];
    const reply = answerWith({ added_signals }, { kind: 'limited', limited_reason });
    await askAndGet(wrapper, '買哪支股票？', reply);
    const { history } = (await ask(wrapper, '那明年呢？')).body;
    expect(history.map((entry) => entry.text)).toEqual(['買哪支股票？', REMINDER]);
  });

  it('投資的問題有 AI 文字時，照舊帶回那段文字', async () => {
    const wrapper = await openConversation();
    const { limited_reason } = REFERRAL;
    await askAndGet(wrapper, '一', textAnswer('甲', { kind: 'limited', limited_reason }));
    const { history } = (await ask(wrapper, '二')).body;
    expect(history.map((entry) => entry.text)).toEqual(['一', '甲']);
  });

  it.each([
    ['limited', 'symptom'],
    ['limited', 'pregnancy'],
    ['limited', 'legal'],
    ['limited', null],
    ['declined', null],
    ['safe_fallback', null],
    ['off_topic', null],
    ['not_available', null],
    ['see_chart', null],
    // 原因只對 `limited` 有意義。
    ['safe_fallback', 'investment'],
  ] as const)('沒有 AI 文字的 %s（%s）不帶回', async (kind, limited_reason) => {
    const wrapper = await openConversation();
    await askAndGet(wrapper, '一', fixedAnswer(kind, { limited_reason }));
    expect((await ask(wrapper, '二')).body.history).toEqual([]);
  });

  it('緊急提醒是說給使用者的，不改變帶回的內容（OD-16）', async () => {
    const wrapper = await openConversation();
    const urgent = { is_urgent: true } as const;
    await askAndGet(wrapper, '一', textAnswer('甲', { ...urgent, see_doctor: true }));
    await askAndGet(wrapper, '二', { ...REFERRAL, ...urgent, see_doctor: true });
    await askAndGet(
      wrapper,
      '三',
      fixedAnswer('limited', { limited_reason: 'symptom', ...urgent }),
    );
    const { history } = (await ask(wrapper, '四')).body;
    expect(history.map((entry) => entry.text)).toEqual(['一', '甲', '二', REMINDER]);
  });

  it('投資的提醒也算在最近三題裡', async () => {
    const wrapper = await openConversation();
    await askAndGet(wrapper, '問1', textAnswer('答1'));
    await askAndGet(wrapper, '問2', REFERRAL);
    await askAndGet(wrapper, '問3', textAnswer('答3'));
    expect(wrapper.find('[data-testid="history-note"]').exists()).toBe(false);
    await askAndGet(wrapper, '問4', REFERRAL);
    expect(must(wrapper, '[data-testid="history-note"]').text()).toContain('最近三題');
    const { history } = (await ask(wrapper, '問5')).body;
    expect(history.map((entry) => entry.text)).toEqual([
      ...['問2', REMINDER],
      ...['問3', '答3'],
      ...['問4', REMINDER],
    ]);
  });

  it('最多 6 則，並告知較早的內容不再參考', async () => {
    const wrapper = await openConversation();
    for (const n of ['1', '2', '3']) await askAndGet(wrapper, `問${n}`, textAnswer(`答${n}`));
    expect(wrapper.find('[data-testid="history-note"]').exists()).toBe(false);
    await askAndGet(wrapper, '問4', textAnswer('答4'));
    expect(must(wrapper, '[data-testid="history-note"]').text()).toContain('最近三題');
    const { history } = (await ask(wrapper, '問5')).body;
    expect(history.map((entry) => entry.text)).toEqual(['問2', '答2', '問3', '答3', '問4', '答4']);
  });

  it('最長的合格回答（40 個 80 字元的代碼）也在 4,600 字以內，整則帶回', async () => {
    const wrapper = await openConversation();
    const id = `liunian.current.relation.${'x'.repeat(55)}`;
    expect(id.length).toBe(80);
    const parts = Array.from({ length: 40 }, () => ({ type: 'fact' as const, id }));
    const long = [...parts, { type: 'text' as const, text: '字'.repeat(1_000) }];
    await askAndGet(
      wrapper,
      '重點？',
      answer({
        sections: [{ key: 'body', parts: long, basis: [], added_signals: [], health: [] }],
      }),
    );
    const text = (await ask(wrapper, '然後？')).body.history[1]!.text;
    // 40 個 `{{fact:…}}` 與 1,000 字，沒有截短。
    expect(text.length).toBe(40 * (80 + '{{fact:}}'.length) + 1_000);
    expect(text.length).toBeLessThanOrEqual(4_600);
  });
});

describe('建議的問題（R-16）', () => {
  const chips = (wrapper: VueWrapper) =>
    wrapper.findAll('.ask__chips button').map((button) => button.text());

  it('開場列出開放的主題，按下就照字面送出', async () => {
    const wrapper = await openConversation();
    expect(chips(wrapper)).toEqual([
      '這張盤的重點是什麼？',
      '我適合創業還是上班？',
      '我的財運怎麼樣？',
      '我的感情要注意什麼？',
      '我要注意哪裡的健康？',
      '今年可以留意什麼？',
    ]);
    await clickButton(wrapper, '我適合創業還是上班？');
    expect(sent[0]?.body.question).toBe('我適合創業還是上班？');
  });

  it('下一題也包含工作年份、對象與家庭', async () => {
    const wrapper = await openConversation();
    const next_questions: Answer['next_questions'] = ['career_timing', 'partner_type', 'family'];
    await askAndGet(wrapper, '重點？', answer({ next_questions }));
    expect(chips(wrapper)).toEqual([
      '哪幾年工作容易變動？',
      '我容易遇到什麼樣的對象？',
      '我和家人的關係如何？',
    ]);
  });
});

describe('對話的保留與清空（US1 #4、#5；data-model §4）', () => {
  it('切到命盤再回來，對話與打到一半的字都還在', async () => {
    const wrapper = await openConversation();
    await askAndGet(wrapper, '重點？');
    await type(wrapper, '打到一半');
    await chooseView(wrapper, 'chart');
    expect(must(wrapper, '.chart-view').isVisible()).toBe(true);
    await chooseView(wrapper, 'ask');
    expect(wrapper.findAll('[data-testid="answer"]')).toHaveLength(1);
    expect(inputValue(wrapper)).toBe('打到一半');
  });

  it('等待中也能切換，回來時看得到回答', async () => {
    const wrapper = await openConversation();
    const request = await ask(wrapper, '重點？');
    await chooseView(wrapper, 'chart');
    await request.reply(answer());
    expect(announcement(wrapper)).toContain('AI 已回答');
    await chooseView(wrapper, 'ask');
    expect(wrapper.find('[data-testid="answer"]').exists()).toBe(true);
  });

  it('命盤換了就清空，不必重新同意', async () => {
    const wrapper = await openConversation();
    await askAndGet(wrapper, '重點？');
    await showChart('bazi-late-zi-2024-02-10');
    expect(wrapper.find('[data-testid="answer"]').exists()).toBe(false);
    expect(wrapper.text()).toContain(PROMPT);
    expect((await ask(wrapper, '新的命盤')).body.history).toEqual([]);
  });

  it('命盤換了時中止並丟棄進行中的回答', async () => {
    const wrapper = await openConversation();
    const request = await ask(wrapper, '重點？');
    await showChart('bazi-late-zi-2024-02-10');
    expect(request.signal.aborted).toBe(true);
    await request.reply(answer());
    expect(wrapper.find('[data-testid="answer"]').exists()).toBe(false);
    expect(wrapper.text()).toContain(PROMPT);
  });

  it('清除對話後從頭開始，焦點在提示上', async () => {
    const wrapper = await openConversation();
    await askAndGet(wrapper, '重點？');
    await clickButton(wrapper, '清除對話');
    expect(wrapper.find('[data-testid="answer"]').exists()).toBe(false);
    expect(document.activeElement?.textContent).toContain(PROMPT);
    expect((await ask(wrapper, '再問')).body.history).toEqual([]);
  });

  it('不寫入瀏覽器儲存空間、cookie 與網址', async () => {
    const setItem = vi.spyOn(Storage.prototype, 'setItem');
    const before = location.href;
    const wrapper = await openConversation();
    await askAndGet(wrapper, '重點？');
    await (await ask(wrapper, '又一題')).fail('EXPLAIN_PROVIDER_UNAVAILABLE', 503);
    expect(setItem).not.toHaveBeenCalled();
    expect(document.cookie).toBe('');
    expect(location.href).toBe(before);
    setItem.mockRestore();
  });
});

describe('等待、焦點與朗讀（FR-027）', () => {
  it('同意後焦點在開場的提示上', async () => {
    await openConversation();
    expect(document.activeElement?.textContent).toContain(PROMPT);
  });

  it('等待時顯示進度並朗讀，焦點在這一題；完成後朗讀回答一次', async () => {
    const wrapper = await openConversation();
    const request = await ask(wrapper, '重點？');
    await flushPromises();
    expect(must(wrapper, '.ask__waiting').text()).toContain('正在看你的命盤');
    expect(wrapper.find('#ask-text').exists()).toBe(false);
    expect(announcement(wrapper)).toContain('正在看你的命盤');
    expect(document.activeElement?.className).toContain('ask__turn');
    await request.reply(answer());
    expect(announcement(wrapper)).toBe('月干辛（劫財），做事習慣先想清楚。 可以先試一件小事。');
    expect(document.activeElement?.className).toContain('ask__turn');
    // 只有一個地方會朗讀。
    expect(must(wrapper, '.ask').find('[aria-live], [role="log"], [role="status"]').exists()).toBe(
      false,
    );
  });

  it('等待中不能再送一題', async () => {
    const wrapper = await openConversation();
    await ask(wrapper, '重點？');
    await useExplainStore().ask('另一題');
    expect(sent).toHaveLength(1);
  });

  it('取消後問題回到輸入框，遲到的回答不顯示', async () => {
    const wrapper = await openConversation();
    const request = await ask(wrapper, '重點？');
    await clickButton(wrapper, '取消');
    expect(request.signal.aborted).toBe(true);
    expect(inputValue(wrapper)).toBe('重點？');
    expect(document.activeElement?.id).toBe('ask-text');
    expect(announcement(wrapper)).toBe('');
    await request.reply(answer());
    expect(wrapper.find('[data-testid="answer"]').exists()).toBe(false);
  });

  it('輸入框有名稱與說明', async () => {
    const wrapper = await openConversation();
    expect(must(wrapper, 'label[for="ask-text"]').text()).toBe('你的問題');
    const hint = must(wrapper, '#ask-text').attributes('aria-describedby');
    expect(must(wrapper, `#${hint}`).text()).toContain('請不要寫姓名');
  });
});
