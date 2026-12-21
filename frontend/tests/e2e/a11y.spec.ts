/**
 * 無障礙（tasks T121；FR-067；SC-017；US4 #8）。
 * - axe 掃描空白表單、表單錯誤、完整命盤、錯誤畫面四種狀態，critical／serious 違規為 0。
 *   部分命盤與候選命盤兩種狀態在 US5 補上。
 * - 只用鍵盤完成「填表 → 送出 → 切換步數 → 檢視流年」，焦點可見且依 DOM 順序前進
 *   （例外：原生時間欄的值以 fill() 填入，原因見測試內註解）。
 * - `prefers-reduced-motion: reduce` 時所有元素與偽元素沒有轉場或動畫。
 * 對真實後端執行；§18.1 案例抄自 spec US4 #1。
 */
import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Page } from '@playwright/test';
import {
  CASE_18_1,
  CHART_PATH,
  CHART_TIMEOUT,
  chartView,
  errorPanel,
  fillBirthForm,
  liunianDetail,
  openBaziPage,
  readDayunSteps,
  submitAndWait,
  submitAndWaitForChart,
  submitButton,
} from './support';

interface BlockingViolation {
  id: string;
  impact: string | null | undefined;
  targets: string[];
}

/** 執行 axe 全部規則，只回傳 critical 與 serious 的違規。 */
async function blockingViolations(page: Page): Promise<BlockingViolation[]> {
  const results = await new AxeBuilder({ page }).analyze();
  return results.violations
    .filter((violation) => violation.impact === 'critical' || violation.impact === 'serious')
    .map((violation) => ({
      id: violation.id,
      impact: violation.impact,
      targets: violation.nodes.slice(0, 5).map((node) => node.target.join(' ')),
    }));
}

test.describe('axe 掃描四種狀態（T121）', () => {
  test('空白表單', async ({ page }) => {
    await openBaziPage(page);
    expect(await blockingViolations(page)).toEqual([]);
  });

  test('表單錯誤', async ({ page }) => {
    await openBaziPage(page);
    await submitButton(page).click();
    await expect(page.locator('.birth .field-error').first()).toBeVisible();
    expect(await page.locator('.birth [aria-invalid="true"]').count()).toBeGreaterThan(0);
    expect(await blockingViolations(page)).toEqual([]);
  });

  test('完整命盤', async ({ page }) => {
    await openBaziPage(page);
    await fillBirthForm(page, CASE_18_1);
    await submitAndWaitForChart(page);
    await page.getByRole('radio', { name: '10 步' }).check();
    expect(await blockingViolations(page)).toEqual([]);
  });

  test('錯誤畫面', async ({ page }) => {
    await openBaziPage(page);
    await fillBirthForm(page, { ...CASE_18_1, month: '2', day: '30' });
    await submitAndWait(page);
    await expect(errorPanel(page)).toBeVisible();
    expect(await blockingViolations(page)).toEqual([]);
  });
});

interface FocusInfo {
  description: string;
  visible: boolean;
  /** 相對前一個焦點元素：1 在後、-1 在前、0 相同或無前一個。 */
  direction: number;
}

/** 按 Tab 直到焦點落在 selector；每一步都確認焦點可見且依 DOM 順序前進。 */
async function tabTo(page: Page, selector: string, maxTabs = 400): Promise<FocusInfo[]> {
  const steps: FocusInfo[] = [];
  for (let i = 0; i < maxTabs; i += 1) {
    await page.keyboard.press('Tab');
    const info = await page.evaluate((target) => {
      const w = window as unknown as { __lastFocus?: Element | null };
      const el = document.activeElement;
      const previous = w.__lastFocus ?? null;
      let direction = 0;
      if (el && previous && el !== previous && previous.isConnected) {
        const position = previous.compareDocumentPosition(el);
        direction = position & Node.DOCUMENT_POSITION_FOLLOWING ? 1 : -1;
      }
      if (el && el !== document.body) w.__lastFocus = el;
      const candidates = [el, el?.closest('label') ?? null].filter(
        (node): node is Element => node !== null,
      );
      const visible =
        el !== null &&
        el !== document.body &&
        el.matches(':focus-visible') &&
        candidates.some((node) => {
          const style = getComputedStyle(node);
          const outline = style.outlineStyle !== 'none' && parseFloat(style.outlineWidth) > 0;
          return outline || style.boxShadow !== 'none';
        });
      const description = el
        ? `${el.tagName.toLowerCase()}${el.id ? `#${el.id}` : ''}${
            el.getAttribute('name') ? `[name=${el.getAttribute('name')}]` : ''
          }`
        : 'null';
      const same = el !== null && el === previous;
      return { description, visible, direction, same, reached: el?.matches(target) ?? false };
    }, selector);
    // 在同一元件內移動（例如原生時間欄的分段）不算新的焦點目標。
    if (!info.same) {
      steps.push({
        description: info.description,
        visible: info.visible,
        direction: info.direction,
      });
    }
    if (info.reached) return steps;
  }
  throw new Error(`Tab ${maxTabs} 次仍未到達 ${selector}`);
}

function expectFocusOk(steps: FocusInfo[]): void {
  const hidden = steps.filter((step) => step.description !== 'body' && !step.visible);
  expect(hidden, '焦點不可見的元素').toEqual([]);
  const backwards = steps.filter((step) => step.direction < 0);
  expect(backwards, '焦點逆 DOM 順序移動').toEqual([]);
}

test('US4 #8：只用鍵盤完成填表、送出、切換步數、檢視流年', async ({ page }) => {
  await openBaziPage(page);
  const steps: FocusInfo[] = [];

  steps.push(...(await tabTo(page, '#birth-year')));
  await page.keyboard.type(CASE_18_1.year);
  steps.push(...(await tabTo(page, '#birth-month')));
  await page.keyboard.type(CASE_18_1.month);
  steps.push(...(await tabTo(page, '#birth-day')));
  await page.keyboard.type(CASE_18_1.day);
  // 時間欄以 Tab 到達。例外：headless Chromium 不接受合成按鍵輸入原生 `<input type="time">`
  // 的分段欄位（Edge 159、Chromium 156 headless shell 對空白頁的裸 time 欄位實測皆然），
  // 故只有時間值以 fill() 填入；其餘全部以鍵盤操作。原生時間元件的實體鍵盤操作屬人工驗收。
  // 「只知時辰」不能替代：等級 B 命盤屬 US5，目前後端尚未實作。
  steps.push(...(await tabTo(page, '#birth-time')));
  await page.locator('#birth-time').fill('10:30');
  steps.push(...(await tabTo(page, '#birth-timezone')));
  await page.keyboard.type('Taipei');
  await page.keyboard.press('ArrowDown');
  await page.keyboard.press('Enter');
  await expect(page.locator('#birth-timezone')).toHaveValue('Asia/Taipei');
  steps.push(...(await tabTo(page, 'input[name="gender"]')));
  await page.keyboard.press('Space');
  await expect(page.getByRole('radio', { name: '男', exact: true })).toBeChecked();
  steps.push(...(await tabTo(page, 'button.action')));

  const response = page.waitForResponse((r) => new URL(r.url()).pathname === CHART_PATH, {
    timeout: CHART_TIMEOUT,
  });
  await page.keyboard.press('Enter');
  await response;
  await expect(chartView(page)).toBeVisible({ timeout: CHART_TIMEOUT });

  steps.push(...(await tabTo(page, 'input[name="dayun-steps"]')));
  await page.keyboard.press('ArrowRight');
  await expect(page.getByRole('radio', { name: '10 步' })).toBeChecked();
  expect(await readDayunSteps(page)).toHaveLength(10);

  steps.push(...(await tabTo(page, '#liunian-year')));
  await page.keyboard.type('2006');
  await expect(page.locator('#liunian-year')).toHaveValue('2006');
  await expect(liunianDetail(page)).toContainText('2006 年・丙戌');

  test.info().annotations.push({
    type: 'focus-path',
    description: steps.map((step) => step.description).join(' → '),
  });
  expectFocusOk(steps);
});

test('prefers-reduced-motion：減少動態時沒有轉場與動畫', async ({ page }) => {
  await openBaziPage(page);
  await fillBirthForm(page, CASE_18_1);
  await submitAndWaitForChart(page);

  const motionSummary = () =>
    page.evaluate(() => {
      const moving: string[] = [];
      const seconds = (value: string) =>
        Math.max(...value.split(',').map((part) => parseFloat(part) || 0));
      for (const el of Array.from(document.querySelectorAll('*'))) {
        for (const pseudo of [null, '::before', '::after']) {
          const style = getComputedStyle(el, pseudo);
          const transition = seconds(style.transitionDuration);
          const animated = style.animationName !== 'none' && seconds(style.animationDuration) > 0;
          if (transition > 0 || animated) {
            moving.push(`${el.tagName.toLowerCase()}${pseudo ?? ''}.${el.className}`);
          }
        }
      }
      return moving;
    });

  // 對照組：未要求減少動態時，頁面確實有轉場（否則本測試沒有意義）。
  await page.emulateMedia({ reducedMotion: 'no-preference' });
  expect((await motionSummary()).length).toBeGreaterThan(0);

  await page.emulateMedia({ reducedMotion: 'reduce' });
  expect(await motionSummary()).toEqual([]);
});
