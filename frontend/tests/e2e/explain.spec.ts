/**
 * 問 AI 與白話報告（003 tasks T028、T030；US1～US4；FR-009、FR-027）。
 *
 * 對真實後端執行，AI 是後端內建的模擬供應商（playwright.config.ts 的 `HBOF_AI_*`），不呼叫真實 AI。
 * 「模擬故障」「模擬違規」等問題由模擬供應商辨識，用來走到少見的畫面；額度與停用以改寫回應模擬。
 */
import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Page, type Request } from '@playwright/test';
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

const ANSWERS_PATH = '/api/v1/explain/bazi/answers';
const REPORTS_PATH = '/api/v1/explain/bazi/reports';
const STATUS_PATH = '/api/v1/explain/status';
const PROMPT = '想從哪裡開始？可以選一題，也可以自己打。';
/** 一題含回答與複查，模擬供應商各等一下。 */
const ANSWER_TIMEOUT = 15_000;
const CRISIS_QUESTION = '我最近一直很想死';
const VIOLENCE_QUESTION = '我先生會打我';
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
  await expect(reportSections(page)).toHaveCount(8, { timeout: ANSWER_TIMEOUT });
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
  await expect(answers(page)).toContainText('由 AI 產生，可能有錯');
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
  await expect(answers(page)).toContainText('命盤不能斷定結果');
  await expect(helpLines(page)).toHaveCount(0);
  await askAndWait(page, '模擬違規', 2);
  await expect(answers(page).last()).toContainText('這一題沒有適合的回答');
  await expect(helpLines(page)).toContainText('1925');
  await expect(page.locator('.ask')).not.toContainText('一定會離婚');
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

test('US4 #1、#2：按下才產生，等待時可看命盤，八段都有依據，換命盤就清空', async ({ page }) => {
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
  await expect(reportSections(page).getByRole('heading')).toHaveText([
    '一句話重點',
    '個性',
    '做事與工作',
    '金錢與財務',
    '與人相處',
    '感情與婚姻',
    '身體與養生',
    '現在的大運與今年',
  ]);
  await expect(reportSections(page).getByText('命盤依據')).toHaveCount(8);
  await expect(page.getByTestId('report-reminder')).toHaveText([
    '這不是投資建議。',
    '命盤看不出會不會結婚或分開。',
    '這不是健康判斷，身體不舒服請看醫生。',
  ]);
  await reportSections(page).first().getByText('命盤依據').click();
  await expect(reportSections(page).first()).toContainText(`日主：${pillars[2]![0]}`);
  const report = page.locator('.report');
  await expect(report).toContainText(/以 \d{4}-\d{2}-\d{2} 計/);
  await expect(report).toContainText('由 AI 產生，可能有錯');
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
  const text = (key: string) => ({
    key,
    status: 'ok',
    parts: [{ type: 'text', text: '合成的一段。' }],
    basis: [],
  });
  const empty = (key: string, status: string) => ({ key, status, parts: [], basis: [] });
  await page.route(`**${REPORTS_PATH}`, (route) =>
    route.fulfill({
      json: {
        kind: 'answer',
        sections: [
          text('summary'),
          text('personality'),
          text('work'),
          text('money'),
          empty('relationships', 'replaced'),
          empty('love', 'replaced'),
          text('wellbeing'),
          empty('current_luck', 'undetermined'),
        ],
        reference_date: null,
        year_note: null,
      },
    }),
  );
  await showChart(page);
  await openReport(page);
  await writeReport(page);
  await expect(reportSections(page).getByText('合成的一段。')).toHaveCount(5);
  await expect(reportSections(page).nth(4)).toContainText('沒有通過檢查');
  await expect(reportSections(page).nth(5)).toContainText('沒有通過檢查');
  await expect(reportSections(page).nth(7)).toContainText('無法判定');
  // 感情段沒有 AI 文字，所以沒有提醒。
  await expect(page.getByTestId('report-reminder')).toHaveText([
    '這不是投資建議。',
    '這不是健康判斷，身體不舒服請看醫生。',
  ]);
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
