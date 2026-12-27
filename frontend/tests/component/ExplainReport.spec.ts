/**
 * T029、T048、T058：白話報告（US4、US6；FR-006、FR-009、FR-021、FR-023、FR-027、FR-028、FR-030、
 * FR-033～FR-035、FR-038、FR-039）。免責聲明與健康另見 ExplainDisclaimer、ExplainHealth。
 */
import { flushPromises } from '@vue/test-utils';
import type { VueWrapper } from '@vue/test-utils';
import { describe, expect, it, vi } from 'vitest';
import { useExplainStore } from '../../src/stores/explain';
import {
  COMPILED,
  HOUR_OPEN,
  SIMPLIFIED,
  SOME_COMPILED,
  UNDETERMINED,
  YEAR_STARTS,
  conclusion,
  healthFinding,
  inYear,
  textOf,
  undetermined,
  warning,
  yearText,
} from '../fixtures/explain/findings';
import {
  CHART_REQUEST,
  ENABLED,
  NEW_TERMS,
  TERMS,
  addedItems,
  announcement,
  answer,
  ask,
  chooseView,
  clickButton,
  emptySection,
  expectHeadingOrder,
  expectInOrder,
  expectInTheOpen,
  expectNoCodes,
  hasButton,
  openConversation,
  openPage,
  openReport,
  report,
  section,
  sent,
  showChart,
  status,
  timesSaid,
  useExplainBackend,
  writeReport,
  type Report,
  type ReportSection,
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
  it('九段依序，各有標題、文字與命盤依據', async () => {
    const wrapper = await openWritten();
    expect(sections(wrapper).map((item) => must(item, 'h3').text())).toEqual([
      '一句話重點',
      '個性',
      '做事與工作',
      '金錢與財務',
      '與人相處',
      '感情與婚姻',
      '家庭與人生階段',
      '身體與養生',
      '現在的大運與未來幾年',
    ]);
    const texts = [
      ['月干辛（劫財），先想再做。'],
      ['個性的第一段。', '個性的第二段。'],
      ['工作的一段。'],
      ['金錢的一段。'],
      ['相處的一段。'],
      ['感情的一段。'],
      ['家庭的一段。'],
      ['養生的一段。'],
      ['大運的一段。'],
    ];
    for (const [i, item] of sections(wrapper).entries()) {
      const paragraphs = item.findAll('p').map((p) => p.text());
      expect(paragraphs).toEqual(expect.arrayContaining(texts[i]!));
      expectInOrder(item.text(), [...texts[i]!, '月干：辛（劫財）']);
    }
    for (const item of sections(wrapper)) {
      expect(must(item, 'summary').text()).toBe('命盤依據');
      expect(must(item, 'details li').text()).toBe('月干：辛（劫財）');
    }
    expectHeadingOrder(panel(wrapper));
    expect(hasButton(wrapper, WRITE)).toBe(false);
  });

  it('原來三段的固定提醒由免責聲明取代（R-16）', async () => {
    const wrapper = await openWritten();
    expect(sections(wrapper)).toHaveLength(9);
    expect(panel(wrapper).text()).not.toMatch(
      /這不是投資建議|看不出會不會結婚或分開|這不是健康判斷/,
    );
  });

  it('現在的大運一段註明其他年份請用提問（FR-038）', async () => {
    const wrapper = await openWritten();
    expect(sections(wrapper).at(-1)!.text()).toMatch(/其他年份[^。]*問/);
  });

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
    expect(panel(wrapper).text()).not.toMatch(/由 AI 產生|免責聲明/);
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

describe('系統補上的依據與結論（FR-034、FR-035、FR-038、FR-039；US6 #7）', () => {
  const openWith = (...parts: ReportSection[]) =>
    openWritten(report({ sections: [section('summary', '重點。'), ...parts] }));

  it('接在該段 AI 文字之後，不必點開；好壞都在，次序照後端的', async () => {
    const added_signals = [warning('money.peer_rob'), conclusion('money.output_wealth')];
    const wrapper = await openWith(
      section('money', '錢的一段。', { added_signals }),
      section('love', '感情的一段。'),
    );
    const [, money, love] = sections(wrapper);
    const texts = [textOf('money.peer_rob'), textOf('money.output_wealth')];
    expectInTheOpen(money!, texts);
    expectInOrder(money!.text(), ['錢的一段。', ...texts]);
    expect(addedItems(money!)).toHaveLength(2);
    expect(addedItems(love!)).toHaveLength(0);
    for (const item of addedItems(money!)) expect(item.element.closest('details')).toBeNull();
    expectHeadingOrder(panel(wrapper));
    expectNoCodes(money!.text());
  });

  it.each([
    ['replaced', null, '沒有通過檢查'],
    ['unavailable', 'EXPLAIN_PROVIDER_UNAVAILABLE', '沒有回應'],
  ] as const)('%s 的段落仍顯示系統的說明', async (state, unavailable_code, text) => {
    const added_signals = [warning('family.early_clash')];
    const wrapper = await openWith(
      emptySection('family', state, { unavailable_code, added_signals }),
    );
    expect(sections(wrapper).map((item) => must(item, 'h3').text())).toEqual([
      '一句話重點',
      '家庭與人生階段',
    ]);
    const family = sections(wrapper)[1]!;
    expect(family.text()).toContain(text);
    expectInTheOpen(family, [textOf('family.early_clash')]);
  });

  it('大運一段的年份依據：同一項合併成一句，並說明從立春開始', async () => {
    const added_signals = [
      inYear(2027, 'work.clash_month'),
      inYear(2028, 'work.clash_month'),
      inYear(2028, 'love.day_clash'),
    ];
    const wrapper = await openWith(section('current_luck', '大運的一段。', { added_signals }));
    const luck = sections(wrapper)[1]!;
    const items = addedItems(luck);
    expect(items).toHaveLength(2);
    expect(timesSaid(luck.text(), yearText('work.clash_month'))).toBe(1);
    expect(items.map((item) => item.text().match(/\d{4}/g))).toEqual([['2027', '2028'], ['2028']]);
    expectInTheOpen(panel(wrapper), [YEAR_STARTS, SIMPLIFIED]);
  });

  it('整理的、時辰不詳的與無法判定的各自標明', async () => {
    const wrapper = await openWith(
      section('money', '錢的一段。', {
        added_signals: [conclusion('money.pattern', { value: 'steady', partial: true })],
      }),
      section('work', '工作的一段。', {
        added_signals: [undetermined('work.style', 'DAY_PILLAR_UNDETERMINED')],
      }),
    );
    const [, money, work] = sections(wrapper);
    expectInTheOpen(money!, [textOf('money.pattern', 'steady'), COMPILED, HOUR_OPEN]);
    expectInTheOpen(work!, [UNDETERMINED]);
    expect(work!.text()).toMatch(/日柱/);
    expectNoCodes(panel(wrapper).text());
  });

  it('AI 引用解讀依據時，報告也有固定說明；只用命盤的事實時沒有', async () => {
    const wrapper = await openWith(
      section('love', '感情的一段。', { basis: [inYear(2028, 'love.day_clash')] }),
    );
    expect(timesSaid(panel(wrapper).text(), SIMPLIFIED)).toBeGreaterThan(0);
    expect(timesSaid(panel(wrapper).text(), YEAR_STARTS)).toBeGreaterThan(0);
    await showChart();
    await (await writeReport(wrapper)).reply(report());
    expect(sections(wrapper)).toHaveLength(9);
    expect(timesSaid(panel(wrapper).text(), SIMPLIFIED)).toBe(0);
    expect(timesSaid(panel(wrapper).text(), YEAR_STARTS)).toBe(0);
  });

  describe('命盤依據收合，整理的與時辰不詳的在報告結尾各說一次（FR-035）', () => {
    const STARTUP = conclusion('work.startup', { value: 'self', partial: true });
    const PATTERN = conclusion('money.pattern', { value: 'steady', partial: true });
    /** 報告結尾的固定說明裡，兩句各出現幾次。 */
    const saidAtEnd = (wrapper: VueWrapper) => {
      const notes = must(panel(wrapper), '.fixed-notes');
      expect(notes.element.closest('details')).toBeNull();
      return [SOME_COMPILED, HOUR_OPEN].map((text) => timesSaid(notes.text(), text));
    };

    it.each<[string, Partial<ReportSection>, Partial<ReportSection>]>([
      ['AI 引用', { basis: [STARTUP] }, { basis: [PATTERN] }],
      ['系統補上', { added_signals: [STARTUP] }, { added_signals: [PATTERN] }],
      ['一段引用、一段補上', { basis: [STARTUP] }, { added_signals: [PATTERN] }],
    ])('%s的依據', async (_title, work, money) => {
      const wrapper = await openWith(
        section('work', '工作的一段。', work),
        section('money', '錢的一段。', money),
      );
      expect(saidAtEnd(wrapper)).toEqual([1, 1]);
      expectInTheOpen(panel(wrapper), [SOME_COMPILED, HOUR_OPEN]);
    });

    it('只說用得到的那一句', async () => {
      const compiled = conclusion('work.startup', { value: 'self' });
      const wrapper = await openWith(section('work', '工作的一段。', { basis: [compiled] }));
      expect(saidAtEnd(wrapper)).toEqual([1, 0]);
      await showChart();
      const robbed = warning('money.peer_rob', { partial: true });
      const money = section('money', '錢的一段。', { basis: [robbed] });
      await (await writeReport(wrapper)).reply(report({ sections: [money] }));
      expect(saidAtEnd(wrapper)).toEqual([0, 1]);
    });

    it('傳統的、時辰已知的依據不說；健康說明自己標明，不重複', async () => {
      const wrapper = await openWith(
        section('money', '錢的一段。', { basis: [warning('money.peer_rob')] }),
        section('wellbeing', '養生的一段。', {
          health: [healthFinding('water', 'slight', { partial: true })],
        }),
      );
      expect(saidAtEnd(wrapper)).toEqual([0, 0]);
      expectInTheOpen(sections(wrapper).at(-1)!, [HOUR_OPEN]);
    });
  });
});

describe('有一半沒有產生（contracts「結果」；FR-021）', () => {
  type UnavailableCode = ReportSection['unavailable_code'];
  const MISSING = ['relationships', 'love', 'family', 'wellbeing'] as const;

  function halfReport(unavailable_code: UnavailableCode): Report {
    const written = report().sections.filter(({ key }) => !MISSING.some((name) => name === key));
    const missing = MISSING.map((key) => emptySection(key, 'unavailable', { unavailable_code }));
    const luck = written.pop()!;
    return report({ sections: [...written, ...missing, luck] });
  }
  const retries = (wrapper: VueWrapper) =>
    panel(wrapper)
      .findAll('button')
      .filter((item) => /再試|重新產生/.test(item.text()));

  it.each([
    ['EXPLAIN_PROVIDER_UNAVAILABLE' as const, /沒有回應/],
    ['EXPLAIN_HOURLY_BUDGET_REACHED' as const, /使用的人較多|整點/],
    ['EXPLAIN_BUDGET_REACHED' as const, /本月[^。]*(?:額度|暫停)/],
    ['EXPLAIN_DISABLED' as const, /暫停服務/],
    ['declined' as const, /不寫|不回答|拒/],
  ])('%s：失敗的段落各自說明原因，寫好的照常顯示', async (code, reason) => {
    const wrapper = await openWritten(halfReport(code));
    expect(sections(wrapper)).toHaveLength(9);
    for (const item of sections(wrapper).slice(4, 8)) {
      expect(item.text()).toMatch(reason);
      expect(item.text()).not.toContain('沒有通過檢查');
      expect(item.find('details').exists()).toBe(false);
    }
    expect(sections(wrapper)[2]!.text()).toContain('工作的一段。');
    expect(sections(wrapper)[8]!.text()).toContain('大運的一段。');
    expectNoCodes(panel(wrapper).text());
  });

  it.each(['EXPLAIN_PROVIDER_UNAVAILABLE', 'EXPLAIN_HOURLY_BUDGET_REACHED'] as const)(
    '%s：有一個按鈕可以重新產生整份',
    async (code) => {
      const wrapper = await openWritten(halfReport(code));
      expect(retries(wrapper)).toHaveLength(1);
      await retries(wrapper)[0]!.trigger('click');
      expect(sent).toHaveLength(2);
      expect(sent[1]!.body).toEqual(sent[0]!.body);
      await sent[1]!.reply(report());
      expect(sections(wrapper)[5]!.text()).toContain('感情的一段。');
      expect(retries(wrapper)).toHaveLength(0);
    },
  );

  it.each(['EXPLAIN_DISABLED' as const, 'EXPLAIN_BUDGET_REACHED' as const, 'declined' as const])(
    '%s：不給無效的重試',
    async (code) => {
      const wrapper = await openWritten(halfReport(code));
      expect(sections(wrapper)[5]!.text()).not.toContain('沒有通過檢查');
      expect(retries(wrapper)).toHaveLength(0);
    },
  );

  describe('重新產生沒有成功時，先前寫好的一半還在', () => {
    /** 只有一半的報告，按下重試後的請求。 */
    async function openRetry() {
      const wrapper = await openWritten(halfReport('EXPLAIN_PROVIDER_UNAVAILABLE'));
      expect(retries(wrapper)).toHaveLength(1);
      await retries(wrapper)[0]!.trigger('click');
      return { wrapper, request: sent[1]! };
    }
    function expectKept(wrapper: VueWrapper): void {
      expect(sections(wrapper)).toHaveLength(9);
      expectInTheOpen(panel(wrapper), ['工作的一段。', '大運的一段。']);
    }

    it('等待時看得到；失敗時說明這次沒有寫成，可以再試，成功才換成新的', async () => {
      const { wrapper, request } = await openRetry();
      expect(hasButton(wrapper, '取消')).toBe(true);
      expect(retries(wrapper)).toHaveLength(0);
      expectKept(wrapper);

      await request.fail('EXPLAIN_PROVIDER_UNAVAILABLE', 503);
      expectKept(wrapper);
      expect(message(wrapper).attributes('role')).toBe('alert');
      expect(message(wrapper).text()).toContain('沒有回應');
      expect(message(wrapper).text()).toMatch(/新的報告沒有寫成[^。]*還在/);
      expect(announcement(wrapper)).toBe('');
      expect(retries(wrapper)).toHaveLength(1);

      await retries(wrapper)[0]!.trigger('click');
      expect(wrapper.find('[data-testid="report-message"]').exists()).toBe(false);
      await sent[2]!.reply(report());
      expect(sections(wrapper)[5]!.text()).toContain('感情的一段。');
      expect(announcement(wrapper)).toBe('報告寫好了。');
      expect(retries(wrapper)).toHaveLength(0);
    });

    it('這時額度用完就不能再試，寫好的照常可以看', async () => {
      const { wrapper, request } = await openRetry();
      await request.fail('EXPLAIN_BUDGET_REACHED', 503);
      expectKept(wrapper);
      expect(message(wrapper).text()).toContain('下個月恢復');
      expect(retries(wrapper)).toHaveLength(0);
    });

    it.each([
      ['safe_fallback', '沒有通過檢查', 1],
      ['declined', 'AI 不寫這份報告', 0],
    ] as const)('新的整份為 %s 時不蓋掉寫好的', async (kind, text, retryCount) => {
      const { wrapper, request } = await openRetry();
      await request.reply(report({ kind, sections: [] }));
      expectKept(wrapper);
      expect(message(wrapper).text()).toContain(text);
      expect(message(wrapper).text()).toMatch(/新的報告沒有寫成[^。]*還在/);
      expect(announcement(wrapper)).toBe('報告沒有寫成。');
      expect(retries(wrapper)).toHaveLength(retryCount);
    });

    it('取消後回到原來的報告，不朗讀成寫好了', async () => {
      const { wrapper, request } = await openRetry();
      await clickButton(wrapper, '取消');
      expect(request.signal.aborted).toBe(true);
      expectKept(wrapper);
      expect(announcement(wrapper)).toBe('');
      expect(retries(wrapper)).toHaveLength(1);
    });

    it('人在別的分頁時朗讀的是沒有寫成', async () => {
      const { wrapper, request } = await openRetry();
      await chooseView(wrapper, 'chart');
      await request.fail('EXPLAIN_PROVIDER_UNAVAILABLE', 503);
      expect(announcement(wrapper)).toContain('報告沒有寫成');
      await chooseView(wrapper, 'report');
      expectKept(wrapper);
    });

    it('條款改變時重新同意，寫好的還看得到；同意後自己再按一次', async () => {
      const { wrapper, request } = await openRetry();
      status.next = { ...ENABLED, terms: NEW_TERMS };
      await request.fail('EXPLAIN_CONSENT_REQUIRED', 409);
      expect(must(wrapper, '[data-testid="consent"]').text()).toContain('條款更新了');
      expectKept(wrapper);
      expect(retries(wrapper)).toHaveLength(0);
      await clickButton(wrapper, '同意並開始');
      expect(sent).toHaveLength(2);
      await retries(wrapper)[0]!.trigger('click');
      expect(sent[2]!.body.terms_id).toBe(NEW_TERMS.id);
    });

    it('這次換成另一半沒有寫成時，兩次寫好的都留著', async () => {
      const { wrapper, request } = await openRetry();
      const written = report().sections;
      const missing = written
        .filter(({ key }) => !MISSING.some((name) => name === key))
        .map(({ key }) =>
          emptySection(key, 'unavailable', { unavailable_code: 'EXPLAIN_PROVIDER_UNAVAILABLE' }),
        );
      const replied = written.map((item) => missing.find(({ key }) => key === item.key) ?? item);
      await request.reply(report({ sections: replied }));
      expectKept(wrapper);
      expectInTheOpen(panel(wrapper), ['感情的一段。', '家庭的一段。']);
      expect(panel(wrapper).text()).not.toContain('沒有回應');
      expect(retries(wrapper)).toHaveLength(0);
    });

    it('兩次的基準日期不同時不混在一起', async () => {
      const first = { ...halfReport('EXPLAIN_PROVIDER_UNAVAILABLE'), reference_date: '2026-12-31' };
      const wrapper = await openWritten(first);
      await retries(wrapper)[0]!.trigger('click');
      const second = { ...halfReport('EXPLAIN_BUDGET_REACHED'), reference_date: '2027-01-01' };
      const [summary, ...rest] = second.sections;
      const sectionsNow = [
        emptySection(summary!.key, 'unavailable', { unavailable_code: 'EXPLAIN_BUDGET_REACHED' }),
        ...rest,
      ];
      await sent[1]!.reply({ ...second, sections: sectionsNow });
      expect(sections(wrapper)[0]!.text()).toContain('沒有寫成');
      expect(panel(wrapper).text()).toContain('以 2027-01-01 計');
      expect(panel(wrapper).text()).not.toContain('2026-12-31');
    });

    it('換了命盤就清空，遲到的結果不顯示', async () => {
      const { wrapper, request } = await openRetry();
      await showChart();
      expect(request.signal.aborted).toBe(true);
      await request.reply(report());
      expect(sections(wrapper)).toHaveLength(0);
      expect(hasButton(wrapper, WRITE)).toBe(true);
    });
  });

  it('不認得的原因仍說明沒有產生，不漏出代碼', async () => {
    const wrapper = await openWritten(halfReport('NEW_CODE' as 'declined'));
    expect(sections(wrapper)).toHaveLength(9);
    expect(sections(wrapper)[5]!.text()).not.toContain('沒有通過檢查');
    expect(sections(wrapper)[5]!.text()).not.toBe('感情與婚姻');
    expectNoCodes(panel(wrapper).text());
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
    expect(sections(wrapper)).toHaveLength(9);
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
    expect(sections(wrapper)).toHaveLength(9);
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
    expect(sections(wrapper)).toHaveLength(9);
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
    expect(sections(wrapper)).toHaveLength(9);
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
