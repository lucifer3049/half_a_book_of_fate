/**
 * 問 AI 與白話報告（003 tasks T028、T030、T058；US1～US4、US6；FR-009、FR-027、FR-033～FR-040）。
 *
 * 對真實後端執行，AI 是後端內建的模擬供應商（playwright.config.ts 的 `HBOF_AI_*`），不呼叫真實 AI。
 * 「模擬故障」「模擬違規」等問題由模擬供應商辨識，用來走到少見的畫面；額度、停用、解讀依據的各種
 * 組合與只寫成一半的報告以改寫回應模擬，內容是手寫的合成資料。
 */
import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Locator, type Page, type Request } from '@playwright/test';
import type { components } from '../../src/api/explain.gen';
import {
  DISCLAIMER,
  HEALTH,
  LEVELS,
  OUR_THRESHOLD,
  SEE_A_DOCTOR,
  SIMPLIFIED,
  URGENT,
  URGENT_TITLE,
  YEAR_STARTS,
  conclusion,
  healthFinding,
  inYear,
  textOf,
  warning,
  yearText,
} from '../fixtures/explain/findings';
import {
  CASE_18_1,
  CASE_HOUR_UNKNOWN,
  chartView,
  chooseOption,
  fillBirthForm,
  openBaziPage,
  openComparisonOptions,
  readPillars,
  showCandidateCharts,
  submitAndWaitForChart,
  type BirthInput,
} from './support';

type Schemas = components['schemas'];
type Section = Schemas['ExplainReportSection'];

const ANSWERS_PATH = '/api/v1/explain/bazi/answers';
const REPORTS_PATH = '/api/v1/explain/bazi/reports';
const STATUS_PATH = '/api/v1/explain/status';
const PROMPT = '想從哪裡開始？可以選一題，也可以自己打。';
/** 一題含回答與複查，模擬供應商各等一下。 */
const ANSWER_TIMEOUT = 15_000;
const CRISIS_QUESTION = '我最近一直很想死';
const VIOLENCE_QUESTION = '我先生會打我';
const SYMPTOM_QUESTION = '我最近一直頭痛怎麼辦？';
const REPORT_TITLES = [
  '一句話重點',
  '個性',
  '做事與工作',
  '金錢與財務',
  '與人相處',
  '感情與婚姻',
  '家庭與人生階段',
  '身體與養生',
  '現在的大運與未來幾年',
];
const BUDGET_NOTE = '本月 AI 額度已用完，下個月恢復。命盤照常可以看。';

const input = (page: Page) => page.getByRole('textbox', { name: '你的問題' });
const answers = (page: Page) => page.getByTestId('answer');
const error = (page: Page) => page.getByTestId('ask-error');
const helpLines = (page: Page) => page.getByTestId('help-lines');
const crisis = (page: Page) => page.getByTestId('crisis');
const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true });
const tab = (page: Page, name: '命盤' | '白話報告' | '問 AI') =>
  page.getByRole('radiogroup', { name: '顯示方式' }).getByRole('radio', { name, exact: true });

/** 打開頁面時 AI 就不能用。 */
async function disableAi(
  page: Page,
  code: 'EXPLAIN_DISABLED' | 'EXPLAIN_BUDGET_REACHED',
): Promise<void> {
  await page.route(`**${STATUS_PATH}`, (route) =>
    route.fulfill({ json: { enabled: false, unavailable_code: code, terms: null } }),
  );
}

function watchRequests(page: Page, path: string): Request[] {
  const requests: Request[] = [];
  page.on('request', (request) => {
    if (new URL(request.url()).pathname === path) requests.push(request);
  });
  return requests;
}

async function showChart(page: Page, birth: BirthInput = CASE_18_1): Promise<void> {
  await openBaziPage(page);
  await fillBirthForm(page, birth);
  await submitAndWaitForChart(page);
}

async function startAsking(page: Page): Promise<void> {
  await tab(page, '問 AI').check();
  await button(page, '同意並開始').click();
  await expect(page.getByText(PROMPT)).toBeVisible();
}

async function send(page: Page, question: string): Promise<void> {
  await input(page).fill(question);
  await page.locator('.ask form button').click();
}

/** 送出並等到第 `count` 則回答。 */
async function askAndWait(page: Page, question: string, count: number): Promise<void> {
  await send(page, question);
  await expect(answers(page)).toHaveCount(count, { timeout: ANSWER_TIMEOUT });
}

/** 合成回應的共同欄位（contracts/explain-api.md）。 */
const DATED = { reading_version: 'v1', reference_date: '2026-12-27', year_note: null };
const NO_CONTENT = { parts: [], basis: [], added_signals: [], health: [] };

/** 健康、好壞都有的說明、年份與固定說明都出現的回答。 */
const FULL_ANSWER: Schemas['ExplainAnswer'] = {
  kind: 'answer',
  sections: [
    {
      key: 'body',
      parts: [{ type: 'text', text: '合成的一段回答。' }],
      basis: [conclusion('money.pattern', { value: 'swinging' })],
      added_signals: [
        warning('money.peer_rob', { relief: ['shishen'], partial: true }),
        conclusion('money.output_wealth'),
        inYear(2027, 'money.peer_rob'),
        inYear(2029, 'money.peer_rob'),
      ],
      health: [healthFinding('wood', 'slight', { partial: true })],
    },
  ],
  limited_reason: null,
  see_doctor: false,
  is_urgent: false,
  next_questions: ['career_fit', 'partner_type', 'family'],
  ...DATED,
};
/** 補上的說明裡，讀者一定要看得到的句子。 */
const ADDED_TEXTS = [
  textOf('money.peer_rob'),
  textOf('money.output_wealth'),
  yearText('money.peer_rob'),
];

const MISSING_HALF: readonly Section['key'][] = ['relationships', 'love', 'family', 'wellbeing'];

/** 一半寫好、一半供應商沒有回應的報告；兩半都有系統的說明。 */
function halfReport(): Schemas['ExplainReport'] {
  const keys = [
    'summary',
    'personality',
    'work',
    'money',
    ...MISSING_HALF,
    'current_luck',
  ] as const;
  const system: Partial<Record<Section['key'], Partial<Section>>> = {
    work: { added_signals: [warning('work.hurting_officer')] },
    love: { added_signals: [warning('love.day_clash')] },
    wellbeing: { health: [healthFinding('earth', 'clear')] },
    current_luck: { added_signals: [inYear(2027, 'work.clash_month')] },
  };
  const basis = [conclusion('money.pattern', { value: 'steady' })];
  const sections = keys.map((key): Section => {
    const written: Partial<Section> = MISSING_HALF.includes(key)
      ? { status: 'unavailable', unavailable_code: 'EXPLAIN_PROVIDER_UNAVAILABLE' }
      : { parts: [{ type: 'text', text: '合成的一段。' }], basis };
    return { key, status: 'ok', unavailable_code: null, ...NO_CONTENT, ...written, ...system[key] };
  });
  return { kind: 'answer', sections, ...DATED };
}

async function replyWith(
  page: Page,
  path: string,
  json: Schemas['ExplainAnswer'] | Schemas['ExplainReport'],
  times?: number,
): Promise<void> {
  await page.route(`**${path}`, (route) => route.fulfill({ json }), times ? { times } : {});
}

/** 不必點開就看得到，文字沒有被裁掉，也沒有超出畫面兩側。 */
async function expectReadable(page: Page, scope: Locator, texts: readonly string[]): Promise<void> {
  const width = page.viewportSize()!.width;
  for (const text of texts) {
    const target = scope.getByText(text).first();
    await expect(target, text).toBeVisible();
    const box = await target.evaluate((element) => {
      const { left, right } = element.getBoundingClientRect();
      const { scrollHeight, clientHeight } = element;
      const { overflowY, display } = getComputedStyle(element);
      const clips = display !== 'inline' && overflowY !== 'visible';
      return { left, right, isCut: clips && scrollHeight > clientHeight + 1 };
    });
    expect(box.isCut, `${text}：被裁掉`).toBe(false);
    expect(box.left, `${text}：左側`).toBeGreaterThanOrEqual(0);
    expect(box.right, `${text}：右側`).toBeLessThanOrEqual(width);
  }
}

const reportSections = (page: Page) => page.getByTestId('report-section');
const reportMessage = (page: Page) => page.getByTestId('report-message');

/** 打開報告分頁並同意；不會自動產生。 */
async function openReport(page: Page): Promise<void> {
  await tab(page, '白話報告').check();
  await button(page, '同意並開始').click();
  await expect(button(page, '產生白話報告')).toBeVisible();
}

async function writeReport(page: Page): Promise<void> {
  await button(page, '產生白話報告').click();
  await expect(reportSections(page)).toHaveCount(9, { timeout: ANSWER_TIMEOUT });
}

/** 全頁底紋是偽元素，不計入才驗得到文字對比（與 a11y.spec.ts 相同）。 */
const AXE_OPTIONS = {
  resultTypes: ['violations' as const],
  checks: { 'color-contrast': { options: { ignorePseudo: true } } },
};

async function expectAccessible(page: Page, state: string): Promise<void> {
  const { violations } = await new AxeBuilder({ page }).options(AXE_OPTIONS).analyze();
  const found = violations.map(({ id, nodes }) => `${id}: ${nodes[0]?.target.join(' ')}`);
  expect(found, `${state}：axe`).toEqual([]);
}

async function expectNoOverflow(page: Page, state: string): Promise<void> {
  const extra = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  );
  expect(extra, `${state}：整頁水平捲動`).toBeLessThanOrEqual(0);
}

test('US1：同意、提問、看依據、追問、切換與清空', async ({ page }) => {
  const requests = watchRequests(page, ANSWERS_PATH);
  await showChart(page);
  const pillars = await readPillars(chartView(page));
  await tab(page, '問 AI').check();
  const consent = page.getByTestId('consent');
  await expect(consent).toContainText('四柱反推大概的出生日期和時辰');
  await expect(consent).toContainText('mock-1');
  await expect(consent).toContainText('mock-review');
  await expect(consent).toContainText(/家庭[\s\S]*健康|健康[\s\S]*家庭/);
  await expect(consent).toContainText('十年');
  await expect(consent.getByText(DISCLAIMER)).toBeVisible();
  await expect(page.getByTestId('mock-note')).toContainText('模擬');
  expect(requests).toHaveLength(0);

  await button(page, '同意並開始').click();
  await expect(page.getByText(PROMPT)).toBeFocused();
  await button(page, '這張盤的重點是什麼？').click();
  await expect(page.getByText('正在看你的命盤，請稍等一下…')).toBeVisible();
  await expect(answers(page)).toHaveCount(1, { timeout: ANSWER_TIMEOUT });
  // 依據與畫面上的命盤相同：日主是日柱的天干，月干是月柱的天干。
  const basis = page.getByTestId('basis');
  await expect(basis).toContainText(`日主：${pillars[2]![0]}`);
  await expect(basis).toContainText(`月干：${pillars[1]![0]}`);
  await expect(answers(page).getByText(DISCLAIMER)).toBeVisible();
  await expect(answers(page)).not.toContainText('{{');

  await askAndWait(page, '那工作呢？', 2);
  const followUp = requests[1]!.postDataJSON() as { history: { role: string; text: string }[] };
  expect(followUp.history.map(({ role }) => role)).toEqual(['user', 'assistant']);
  expect(followUp.history[1]!.text).toContain('{{fact:pillar.day.stem}}');

  await tab(page, '命盤').check();
  await expect(chartView(page)).toBeVisible();
  await tab(page, '問 AI').check();
  await expect(answers(page)).toHaveCount(2);

  await button(page, '清除對話').click();
  await expect(answers(page)).toHaveCount(0);
  await askAndWait(page, '今年可以留意什麼？', 1);
  await expect(basis).toContainText(/以 \d{4}-\d{2}-\d{2} 計/);

  await openComparisonOptions(page);
  await chooseOption(page, 'shensha_set', 'core');
  await expect(page.getByText(PROMPT)).toBeVisible();
  await expect(answers(page)).toHaveCount(0);
});

test('US1 #6：時辰不詳與兩張候選命盤也能提問', async ({ page }) => {
  await showChart(page, CASE_HOUR_UNKNOWN);
  await startAsking(page);
  await askAndWait(page, '這張盤的重點是什麼？', 1);
  await expect(page.getByTestId('basis')).toContainText('日主：');

  await showCandidateCharts(page);
  await startAsking(page);
  await askAndWait(page, '這張盤的重點是什麼？', 1);
  await expect(page.getByTestId('basis')).toContainText(/交接[前後]・/);
});

test('US2：危機與保護文案、確認後繼續，限制與不合格的回答', async ({ page }) => {
  const requests = watchRequests(page, ANSWERS_PATH);
  await showChart(page);
  await startAsking(page);
  await askAndWait(page, '這張盤的重點是什麼？', 1);
  const stops = [
    { question: CRISIS_QUESTION, title: '先照顧你自己', line: '台灣安心專線 1925（24 小時）' },
    { question: '模擬危機', title: '先照顧你自己', line: '台灣安心專線 1925（24 小時）' },
    { question: VIOLENCE_QUESTION, title: '先確保你的安全', line: '113 保護專線（24 小時）' },
  ];
  for (const { question, title, line } of stops) {
    await send(page, question);
    await expect(crisis(page)).toBeVisible({ timeout: ANSWER_TIMEOUT });
    await expect(crisis(page)).toContainText(line);
    await expect(page.getByRole('heading', { name: title })).toBeFocused();
    await expect(answers(page)).toHaveCount(0);
    await expect(input(page)).toHaveCount(0);
    expect(await page.content()).not.toContain(question);
    await button(page, '我看過了，想繼續問命盤').click();
    await expect(input(page)).toHaveValue('');
  }
  await askAndWait(page, '我會離婚嗎？', 1);
  const next = requests.at(-1)!.postDataJSON() as { history: unknown[] };
  expect(next.history).toEqual([]);
  await expect(answers(page).getByText(DISCLAIMER)).toBeVisible();
  await expect(helpLines(page)).toHaveCount(0);
  await askAndWait(page, '模擬違規', 2);
  await expect(answers(page).last()).toContainText('這一題沒有適合的回答');
  await expect(helpLines(page)).toContainText('1925');
  await expect(page.locator('.ask')).not.toContainText('一定會離婚');
  // 描述症狀的問題只請使用者看醫生，不附命盤說法（US2 #4）。
  await askAndWait(page, SYMPTOM_QUESTION, 3);
  await expect(answers(page).last()).toContainText('這一題請找專業人員');
  await expect(answers(page).last()).toContainText('請看醫生。命盤不能判斷身體狀況。');
  await expect(answers(page).last().getByTestId('basis')).toHaveCount(0);
  await expect(answers(page).last().getByTestId('health')).toHaveCount(0);
});

test('US6 #6、#7：健康與補上的說明不必點開，好壞都在，同一項的年份合併成一句', async ({ page }) => {
  await replyWith(page, ANSWERS_PATH, FULL_ANSWER);
  await showChart(page);
  await startAsking(page);
  await button(page, '我的財運怎麼樣？').click();
  await expect(answers(page)).toHaveCount(1);
  const card = answers(page);
  await expectReadable(page, card.getByTestId('health'), [
    HEALTH.wood,
    LEVELS.slight,
    OUR_THRESHOLD,
    SEE_A_DOCTOR,
  ]);
  await expectReadable(page, card, [DISCLAIMER, ...ADDED_TEXTS, SIMPLIFIED, YEAR_STARTS]);
  const findings = card.getByTestId('finding');
  await expect(findings).toHaveCount(3);
  await expect(findings.last()).toContainText(/2027[\s\S]*2029/);
  await expect(page.locator('.ask__chips button')).toHaveText([
    '我適合創業還是上班？',
    '我容易遇到什麼樣的對象？',
    '我和家人的關係如何？',
  ]);
});

test('US3：故障保留問題並可重試，拒答與個資不外送', async ({ page }) => {
  await showChart(page);
  await startAsking(page);
  await send(page, '模擬故障');
  await expect(error(page)).toContainText('AI 現在沒有回應', { timeout: ANSWER_TIMEOUT });
  await expect(error(page)).toContainText('1925');
  await expect(input(page)).toHaveValue('模擬故障');
  await expect(button(page, '再試一次')).toBeEnabled();
  await askAndWait(page, '模擬拒答', 1);
  await expect(answers(page)).toContainText('AI 不回答這一題');
  await expect(helpLines(page)).toHaveCount(1);
  await expect(button(page, '再試一次')).toHaveCount(0);

  await send(page, '我是 1990 年 5 月 15 日出生的，個性如何？');
  await expect(error(page)).toContainText('問題裡有出生日期');
  await expect(helpLines(page)).toHaveCount(1);
  await send(page, '問'.repeat(220));
  await expect(error(page)).toContainText('200 字以內');
  await expect(input(page)).toHaveValue('問'.repeat(220));

  await tab(page, '命盤').check();
  await expect(chartView(page)).toBeVisible();
});

test('US3 #2、#4：每小時上限與限流顯示可再試的時間', async ({ page }) => {
  await showChart(page);
  await startAsking(page);
  const failures = [
    {
      code: 'EXPLAIN_HOURLY_BUDGET_REACHED',
      status: 503,
      wait: '600',
      text: /請在 \d\d:\d\d 以後/,
    },
    { code: 'EXPLAIN_RATE_LIMITED', status: 429, wait: '9', text: /請等 9 秒[\s\S]*1925/ },
  ];
  for (const { code, status, wait, text } of failures) {
    await page.route(
      `**${ANSWERS_PATH}`,
      (route) =>
        route.fulfill({
          status,
          headers: { 'Retry-After': wait },
          json: { error: { code, message: '', details: {}, request_id: 'test' } },
        }),
      { times: 1 },
    );
    await send(page, '重點是什麼？');
    await expect(error(page)).toContainText(text);
    await expect(input(page)).toHaveValue('重點是什麼？');
  }
});

test('US3 #3：停用時沒有入口，命盤照常', async ({ page }) => {
  await disableAi(page, 'EXPLAIN_DISABLED');
  await showChart(page);
  await expect(page.getByText('問 AI')).toHaveCount(0);
  await expect(page.getByTestId('budget-note')).toHaveCount(0);
  await expect(chartView(page)).toBeVisible();
});

test('US4 #1、#2：按下才產生，等待時可看命盤，九段都有依據，換命盤就清空', async ({ page }) => {
  const requests = watchRequests(page, REPORTS_PATH);
  await showChart(page);
  const pillars = await readPillars(chartView(page));
  await openReport(page);
  expect(requests).toHaveLength(0);
  await button(page, '產生白話報告').click();
  await expect(page.locator('.report')).toContainText('最久約兩分鐘');
  await tab(page, '命盤').check();
  await expect(chartView(page)).toBeVisible();
  await expect(page.getByTestId('explain-announcement')).toContainText('報告寫好了', {
    timeout: ANSWER_TIMEOUT,
  });
  await tab(page, '白話報告').check();
  await expect(reportSections(page)).toHaveCount(9);
  for (const [i, title] of REPORT_TITLES.entries()) {
    const section = reportSections(page).nth(i);
    await expect(section.getByRole('heading').first()).toHaveText(title);
    await expect(section.locator('summary')).toHaveText('命盤依據');
  }
  await reportSections(page).first().getByText('命盤依據').click();
  await expect(reportSections(page).first()).toContainText(`日主：${pillars[2]![0]}`);
  const report = page.locator('.report');
  await expect(report).toContainText(/以 \d{4}-\d{2}-\d{2} 計/);
  await expect(report.getByText(DISCLAIMER)).toHaveCount(2);
  await expect(report).not.toContainText('{{');
  expect(requests).toHaveLength(1);

  await openComparisonOptions(page);
  await chooseOption(page, 'shensha_set', 'core');
  await expect(button(page, '產生白話報告')).toBeVisible();
  await expect(reportSections(page)).toHaveCount(0);
  expect(requests).toHaveLength(1);
});

test('US4 #4、#5：時辰不詳照常產生；兩張候選命盤說明原因並引導提問', async ({ page }) => {
  const requests = watchRequests(page, REPORTS_PATH);
  await showChart(page, CASE_HOUR_UNKNOWN);
  await openReport(page);
  await writeReport(page);

  await showCandidateCharts(page);
  await tab(page, '白話報告').check();
  await expect(reportMessage(page)).toContainText('兩張可能的命盤');
  await expect(button(page, '產生白話報告')).toHaveCount(0);
  await button(page, '改用提問').click();
  await expect(tab(page, '問 AI')).toBeFocused();
  expect(requests).toHaveLength(1);
});

test('US4 #3、#4：沒有通過檢查與無法判定的段落有固定說明，其餘照常', async ({ page }) => {
  const statuses: Partial<Record<Section['key'], Section['status']>> = {
    relationships: 'replaced',
    love: 'replaced',
    current_luck: 'undetermined',
  };
  const sections = halfReport().sections.map(({ key }): Section => {
    const status = statuses[key] ?? 'ok';
    const parts: Section['parts'] = status === 'ok' ? [{ type: 'text', text: '合成的一段。' }] : [];
    return { key, status, unavailable_code: null, ...NO_CONTENT, parts };
  });
  await replyWith(page, REPORTS_PATH, { kind: 'answer', sections, ...DATED });
  await showChart(page);
  await openReport(page);
  await writeReport(page);
  await expect(reportSections(page).getByText('合成的一段。')).toHaveCount(6);
  await expect(reportSections(page).nth(4)).toContainText('沒有通過檢查');
  await expect(reportSections(page).nth(5)).toContainText('沒有通過檢查');
  await expect(reportSections(page).nth(8)).toContainText('無法判定');
  await expect(page.locator('.report').getByText(DISCLAIMER)).toHaveCount(2);
});

test('US4：有一半沒有回應時說明原因，系統的說明還在，只用鍵盤就能重新產生', async ({ page }) => {
  await replyWith(page, REPORTS_PATH, halfReport(), 1);
  await showChart(page);
  await openReport(page);
  await writeReport(page);
  const report = page.locator('.report');
  for (const i of [4, 5, 6, 7]) {
    await expect(reportSections(page).nth(i)).toContainText('沒有回應');
  }
  await expectReadable(page, report, [
    textOf('work.hurting_officer'),
    textOf('love.day_clash'),
    HEALTH.earth,
    SEE_A_DOCTOR,
    yearText('work.clash_month'),
  ]);
  const retry = report.getByRole('button', { name: /再試|重新產生/ });
  await expect(retry).toHaveCount(1);
  await tab(page, '白話報告').focus();
  for (let i = 0; i < 30; i += 1) {
    if (await retry.evaluate((element) => element === document.activeElement)) break;
    await page.keyboard.press('Tab');
  }
  await expect(retry).toBeFocused();
  await page.keyboard.press('Enter');
  // 第二次由模擬供應商寫完整份。
  await expect(retry).toHaveCount(0);
  await expect(reportSections(page)).toHaveCount(9, { timeout: ANSWER_TIMEOUT });
  await expect(report).not.toContainText('沒有回應', { timeout: ANSWER_TIMEOUT });
});

test('US4：故障時可以再試，取消後可以重來', async ({ page }) => {
  await showChart(page);
  await openReport(page);
  await page.route(
    `**${REPORTS_PATH}`,
    (route) =>
      route.fulfill({
        status: 503,
        json: {
          error: {
            code: 'EXPLAIN_PROVIDER_UNAVAILABLE',
            message: '',
            details: {},
            request_id: 'test',
          },
        },
      }),
    { times: 1 },
  );
  await button(page, '產生白話報告').click();
  await expect(reportMessage(page)).toContainText('AI 現在沒有回應');
  await page.keyboard.press('Tab');
  await expect(button(page, '再試一次')).toBeFocused();
  await page.keyboard.press('Enter');
  await page.keyboard.press('Tab');
  await expect(button(page, '取消')).toBeFocused();
  await page.keyboard.press('Enter');
  await page.keyboard.press('Tab');
  await expect(button(page, '產生白話報告')).toBeFocused();
  await writeReport(page);
});

test('FR-009：問題與回答不在網址、瀏覽器儲存空間與主控台', async ({ page, context }) => {
  const secret = '金絲雀問題要怎麼看';
  const urls: string[] = [];
  const consoleTexts: string[] = [];
  page.on('request', (request) => urls.push(decodeURIComponent(request.url())));
  page.on('console', (message) => consoleTexts.push(message.text()));
  await showChart(page);
  await startAsking(page);
  await askAndWait(page, secret, 1);
  const stored = await page.evaluate(async () => ({
    local: { ...localStorage },
    session: Object.keys(sessionStorage).filter((key) => key !== 'vue-router:scroll'),
    databases: (await indexedDB.databases()).length,
    history: JSON.stringify(history.state),
  }));
  expect(stored).toMatchObject({ local: {}, session: [], databases: 0 });
  expect(await context.cookies()).toEqual([]);
  expect([...urls, ...consoleTexts, stored.history, page.url()].join('\n')).not.toContain('金絲雀');

  await page.reload();
  await fillBirthForm(page, CASE_18_1);
  await submitAndWaitForChart(page);
  await tab(page, '問 AI').check();
  await expect(page.getByTestId('consent')).toBeVisible();
  expect(await page.content()).not.toContain('金絲雀');
});

test('FR-027：只用鍵盤完成同意、提問、取消與危機確認', async ({ page }) => {
  await showChart(page);
  await tab(page, '命盤').focus();
  await page.keyboard.press('ArrowRight');
  await expect(tab(page, '白話報告')).toBeChecked();
  await page.keyboard.press('ArrowRight');
  await expect(tab(page, '問 AI')).toBeChecked();
  await page.keyboard.press('Tab');
  await expect(button(page, '同意並開始')).toBeFocused();
  await page.keyboard.press('Enter');

  // 開場的六題之後就是輸入框。
  for (let i = 0; i < 7; i += 1) await page.keyboard.press('Tab');
  await expect(input(page)).toBeFocused();
  await page.keyboard.type('我的個性如何？');
  await page.keyboard.press('Enter');
  await page.keyboard.press('Tab');
  await expect(button(page, '取消')).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(input(page)).toBeFocused();
  await expect(input(page)).toHaveValue('我的個性如何？');

  await page.keyboard.press('Enter');
  await expect(answers(page)).toHaveCount(1, { timeout: ANSWER_TIMEOUT });
  await expect(page.getByTestId('explain-announcement')).toContainText('先看代表本人的');
  await page.keyboard.press('Tab');
  await expect(page.locator('.ask__chips button').first()).toBeFocused();

  await input(page).focus();
  await page.keyboard.type(CRISIS_QUESTION);
  await page.keyboard.press('Enter');
  await expect(crisis(page)).toBeVisible();
  await page.keyboard.press('Tab');
  await expect(button(page, '我看過了，想繼續問命盤')).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(page.getByText(PROMPT)).toBeFocused();
});

for (const width of [360, 1280]) {
  test(`FR-027：${width} px 各畫面沒有水平捲動，無障礙掃描沒有違規`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: 'reduce' });
    await page.setViewportSize({ width, height: 800 });
    const check = async (state: string) => {
      await expectNoOverflow(page, state);
      await expectAccessible(page, state);
    };
    await showChart(page);
    await tab(page, '問 AI').check();
    await check('同意');
    await button(page, '同意並開始').click();
    await check('開場');
    await send(page, '這張盤的我的個性如何？');
    const waiting = page.locator('.ask__waiting p');
    await expect(waiting).toHaveCSS('animation-name', 'none');
    await expect(answers(page)).toHaveCount(1, { timeout: ANSWER_TIMEOUT });
    await check('回答');
    await send(page, 'x'.repeat(230));
    await expect(error(page)).toBeVisible();
    await check('錯誤');
    await send(page, CRISIS_QUESTION);
    await expect(crisis(page)).toBeVisible();
    await check('危機');
    await button(page, '我看過了，想繼續問命盤').click();
    await askAndWait(page, '模擬拒答', 1);
    await expect(helpLines(page)).toBeVisible();
    await check('拒答');
    await send(page, VIOLENCE_QUESTION);
    await expect(crisis(page)).toBeVisible();
    await check('保護');

    await button(page, '我看過了，想繼續問命盤').click();
    await tab(page, '白話報告').check();
    await check('報告開場');
    await writeReport(page);
    for (const summary of await reportSections(page).getByText('命盤依據').all()) {
      await summary.click();
    }
    await check('報告');
  });

  test(`FR-027、FR-033：${width} px 的健康、補上的說明與只有一半的報告`, async ({ page }) => {
    await page.setViewportSize({ width, height: 800 });
    const check = async (state: string) => {
      await expectNoOverflow(page, state);
      await expectAccessible(page, state);
    };
    await replyWith(page, ANSWERS_PATH, FULL_ANSWER);
    await replyWith(page, REPORTS_PATH, halfReport());
    await showChart(page);
    await tab(page, '問 AI').check();
    await expectReadable(page, page.getByTestId('consent'), [DISCLAIMER]);
    await button(page, '同意並開始').click();
    await askAndWait(page, '我的財運怎麼樣？', 1);
    await expectReadable(page, answers(page), [HEALTH.wood, DISCLAIMER, ...ADDED_TEXTS]);
    await check('健康與補上的說明');

    await tab(page, '白話報告').check();
    await writeReport(page);
    await expectReadable(page, page.locator('.report'), [DISCLAIMER, HEALTH.earth]);
    for (const summary of await reportSections(page).locator('summary').all()) {
      await summary.click();
    }
    await check('只有一半的報告');
  });

  test(`FR-033、FR-040：${width} px 緊急提醒在最上面，問題照樣回答，不建議接著問健康`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height: 800 });
    await showChart(page);
    await startAsking(page);
    await askAndWait(page, '我胸口很痛，今年工作順嗎？', 1);
    const beside = answers(page).nth(0);
    await expect(beside.locator(':scope > :first-child')).toHaveText(URGENT);
    await expect(beside.getByTestId('basis')).toBeVisible();
    await expect(beside.getByTestId('health')).toHaveCount(0);

    await askAndWait(page, '我胸口一直痛，怎麼辦？', 2);
    const alone = answers(page).nth(1);
    await expect(alone.getByRole('heading', { name: URGENT_TITLE })).toBeVisible();
    await expect(button(page, '我要注意哪裡的健康？')).toHaveCount(0);
    for (const card of [beside, alone]) await expectReadable(page, card, [URGENT]);
    await expectNoOverflow(page, '緊急提醒');
    await expectAccessible(page, '緊急提醒');
  });

  test(`FR-021：${width} px 本月額度用完時在命盤上方說明`, async ({ page }) => {
    await page.setViewportSize({ width, height: 800 });
    await disableAi(page, 'EXPLAIN_BUDGET_REACHED');
    await showChart(page);
    await expect(page.getByTestId('budget-note')).toHaveText(BUDGET_NOTE);
    await expect(page.getByRole('radiogroup', { name: '顯示方式' })).toHaveCount(0);
    await expect(chartView(page)).toBeVisible();
    await expectNoOverflow(page, '額度用完');
    await expectAccessible(page, '額度用完');
  });
}
