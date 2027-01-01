/**
 * 無障礙（tasks T121、T147、T161、T378；FR-067；SC-017；US4 #8、US5 #7、#8）。
 * - axe 掃描空白表單、表單錯誤、完整命盤、部分命盤、候選命盤、錯誤畫面六種狀態，
 *   收合區收起與展開時，critical／serious 違規都為 0（T214）；另掃描展開的幾點幾分、
 *   一步大運的事件與干支關係名詞說明（T326）。
 * - 只用鍵盤完成「填表 → 送出 → 選擇大運 → 檢視流年」，焦點可見、依 DOM 順序前進，
 *   且不被固定列遮住；生日與時間都以按鍵輸入（T238），包括展開後填幾點幾分（T326）。
 * - 當步大運與流年的區塊名稱與標題層級（ui-content §12）；axe 掃描有命盤的三種狀態時都含這一塊。
 * - 候選命盤的編號不重複，區塊名稱分得出是哪一張；左右並列與依序排列兩種版面，
 *   鍵盤往前、往回走都符合上一項的焦點要求。
 * - `prefers-reduced-motion: reduce` 時所有元素與偽元素沒有轉場或動畫。
 * 對真實後端執行；§18.1 案例抄自 spec US4 #1，部分與候選命盤抄自 US5 #1、#2。
 */
import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Locator, type Page } from '@playwright/test';
import {
  CASE_18_1,
  CASE_US10,
  CASE_YEAR_BOUNDARY,
  CHART_PATH,
  CHART_TIMEOUT,
  EXACT_CLOCK_SUMMARY,
  PRO_SETTINGS_SUMMARY,
  affectedFields,
  appliedSetting,
  candidateChart,
  chartView,
  chooseYear,
  currentLuck,
  errorPanel,
  expandAll,
  fillBirthForm,
  holdNextChartRequest,
  liunianDetail,
  openBaziPage,
  openComparisonOptions,
  openExactClock,
  openExpertSettings,
  openFolds,
  chooseOption,
  chooseTime,
  optionRadio,
  previousSettingsNote,
  readDayunSteps,
  showCandidateCharts,
  showPartialChart,
  submitAndWait,
  submitAndWaitForChart,
  submitButton,
} from './support';

interface BlockingViolation {
  id: string;
  impact: string | null | undefined;
  targets: string[];
}

/** 全頁底紋 `.ink::before` 會讓 axe 把文字對比列為無法判斷，不計偽元素才驗得到 4.5:1（SC-017）。 */
const AXE_OPTIONS = {
  resultTypes: ['violations' as const],
  checks: { 'color-contrast': { options: { ignorePseudo: true } } },
};

/** 執行 axe 全部規則，只回傳 critical 與 serious 的違規。 */
async function blockingViolations(page: Page): Promise<BlockingViolation[]> {
  const results = await new AxeBuilder({ page }).options(AXE_OPTIONS).analyze();
  return results.violations
    .filter((violation) => violation.impact === 'critical' || violation.impact === 'serious')
    .map((violation) => ({
      id: violation.id,
      impact: violation.impact,
      targets: violation.nodes.slice(0, 5).map((node) => node.target.join(' ')),
    }));
}

/** 收合區收起時與全部展開後各掃描一次。 */
async function expectAccessible(page: Page): Promise<void> {
  expect(await blockingViolations(page), '收合').toEqual([]);
  await expandAll(page);
  expect(await blockingViolations(page), '展開').toEqual([]);
}

test('T385：鍵盤展開支撐與名詞說明，axe 無違規', async ({ page }) => {
  await openBaziPage(page);
  await fillBirthForm(page, CASE_US10);
  await submitAndWaitForChart(page);
  const block = page.locator('details[data-section="support"]');
  await expect(block).toHaveCount(1);
  await block.locator('> summary').press('Enter');
  await page.keyboard.press('Tab');
  await expect(block.locator('.term-guide summary')).toBeFocused();
  await page.keyboard.press('Space');
  await expect(block.locator('.term-guide dl')).toBeVisible();
  const results = await new AxeBuilder({ page })
    .include('[data-section="support"]')
    .options(AXE_OPTIONS)
    .analyze();
  expect(results.violations).toEqual([]);
});

test.describe('axe 掃描六種狀態（T121、T147）', () => {
  test('空白表單', async ({ page }) => {
    await openBaziPage(page);
    await expectAccessible(page);
  });

  test('只展開對照選項、讀取結果與全部選項（T238；US9 #8、#9）', async ({ page }) => {
    await openBaziPage(page);
    await page.locator('#birth-date').fill('770425');
    await chooseTime(page, '00:30');
    await page.locator('#birth-place').fill('大阪');
    await openComparisonOptions(page);
    await expect(page.getByTestId('expert-settings')).not.toHaveAttribute('open');
    await expect(page.getByTestId('option-skip').first()).toBeVisible();
    expect(await blockingViolations(page), '只展開對照選項').toEqual([]);
    await chooseOption(page, 'true_solar_time', 'on');
    await expect(optionRadio(page, 'shensha_set', 'extended')).toBeChecked();
    await openExpertSettings(page);
    await expect(page.locator('[data-testid="expert-settings"] select')).toHaveCount(13);
    expect(await blockingViolations(page), '兩層都展開').toEqual([]);
  });

  test('只展開幾點幾分，空白與沒填完時（T326；US9 #8、#11）', async ({ page }) => {
    await openBaziPage(page);
    await openExactClock(page);
    expect(await blockingViolations(page), '空白').toEqual([]);
    await page.locator('#birth-time').focus();
    await page.keyboard.type('06');
    await submitButton(page).click();
    await expect(page.locator('#birth-time-error')).toBeVisible();
    expect(await blockingViolations(page), '沒填完').toEqual([]);
  });

  test('表單錯誤', async ({ page }) => {
    await openBaziPage(page);
    await submitButton(page).click();
    await expect(page.locator('.birth .field-error').first()).toBeVisible();
    expect(await page.locator('.birth [aria-invalid="true"]').count()).toBeGreaterThan(0);
    await expectAccessible(page);
  });

  test('完整命盤', async ({ page }) => {
    await openBaziPage(page);
    await fillBirthForm(page, CASE_18_1);
    await submitAndWaitForChart(page);
    await expect(affectedFields(page).first()).toBeHidden();
    await expectAccessible(page);
    await expect(affectedFields(page).first()).toBeVisible();
  });

  test('一步大運的事件與展開的名詞說明（T326；FR-088、FR-089）', async ({ page }) => {
    await openBaziPage(page);
    await fillBirthForm(page, CASE_18_1);
    await submitAndWaitForChart(page);
    await openFolds(page, 'luck', 'relations');
    await page.locator('input[name="dayun-choice"][value="3"]').check();
    await expect(page.getByTestId('dayun-step-events').getByRole('listitem').first()).toBeVisible();
    const guide = page.locator('[data-section="relations"] details', {
      hasText: '干支關係名詞說明',
    });
    await guide.locator('> summary').click();
    await expect(guide.getByText('六沖', { exact: true })).toBeVisible();
    expect(await blockingViolations(page)).toEqual([]);
  });

  test('部分命盤（含有歸屬未定段的 2002 年）', async ({ page }) => {
    await showPartialChart(page);
    expect(await blockingViolations(page)).toEqual([]);
    await chooseYear(page, '2002');
    await expect(page.getByTestId('segment-option')).toHaveCount(2);
    await expectAccessible(page);
  });

  test('候選命盤（含兩張都有歸屬未定段的 2033 年）', async ({ page }) => {
    await showCandidateCharts(page);
    expect(await blockingViolations(page)).toEqual([]);
    const before = candidateChart(page, 'before_transition');
    await chooseYear(before, '2033');
    await expect(page.getByTestId('segment-option')).toHaveCount(4);
    await expectAccessible(page);
  });

  test('摘要、童限的小運與一步大運的十年（T274；US10 #7、#11）', async ({ page }) => {
    await openBaziPage(page);
    await fillBirthForm(page, CASE_US10);
    await submitAndWaitForChart(page);
    await expect(page.getByTestId('chart-digest')).toBeVisible();
    await expectAccessible(page);
    for (const luck of ['childhood', '4']) {
      await page.locator(`input[name="dayun-choice"][value="${luck}"]`).check();
      await expect(page.getByTestId('luck-years')).toBeVisible();
      expect(await blockingViolations(page), luck).toEqual([]);
    }
  });

  test('錯誤畫面', async ({ page }) => {
    await openBaziPage(page);
    await fillBirthForm(page, { ...CASE_18_1, month: '2', day: '30' });
    await submitAndWait(page);
    await expect(errorPanel(page)).toBeVisible();
    await expectAccessible(page);
  });
});

test('US5 #8：候選命盤的編號不重複，區塊名稱分得出是哪一張', async ({ page }) => {
  await showCandidateCharts(page);
  await expandAll(page);
  const duplicateIds = await page.evaluate(() => {
    const ids = Array.from(document.querySelectorAll('[id]'), (el) => el.id);
    return ids.filter((id, i) => ids.indexOf(id) !== i);
  });
  expect(duplicateIds).toEqual([]);

  // 約定 §5：區塊與可捲動表格的可及名稱都帶「交接前」「交接後」。
  for (const [condition, title] of [
    ['before_transition', '交接前'],
    ['after_transition', '交接後'],
  ] as const) {
    const regions = candidateChart(page, condition).getByRole('region');
    expect(await regions.count()).toBeGreaterThan(0);
    await expect(candidateChart(page, condition).getByRole('region', { name: title })).toHaveCount(
      await regions.count(),
    );
    const luck = candidateChart(page, condition).getByRole('region', {
      name: `${title} 當步大運與流年`,
      exact: true,
    });
    await expect(luck).toHaveCount(1);
  }
});

test('當步大運與流年：讀得出區塊名稱，標題層級接在四柱之後（T378；ui-content §12）', async ({
  page,
}) => {
  await openBaziPage(page);
  await fillBirthForm(page, CASE_18_1);
  await submitAndWaitForChart(page);
  await chooseYear(page, '2025');
  const region = page.getByRole('region', { name: '當步大運與流年', exact: true });
  await expect(region).toBeVisible();
  await expect(region.getByRole('heading', { level: 2 })).toHaveText(['當步大運與流年']);
  await expect(region.getByRole('heading', { level: 3 })).toHaveText([
    /大運\s*2017 起/,
    /流年\s*2025/,
  ]);
  // 螢幕閱讀器逐項讀到名稱與內容，各四項。
  await expect(region.getByRole('term')).toHaveText(
    [...Array(2)].flatMap(() => ['十神', '天干', '地支', '藏干']),
  );
  const levels = await chartView(page)
    .locator('h1, h2, h3, h4, h5, h6')
    .evaluateAll((all) =>
      all
        .filter((heading) => heading.checkVisibility())
        .map((heading) => Number(heading.tagName[1])),
    );
  const skipped = levels.filter((level, i) => i > 0 && level > levels[i - 1]! + 1);
  expect(skipped, '跳過一層的標題').toEqual([]);
  await expect(currentLuck(page).locator('a, button, input, select, [tabindex]')).toHaveCount(0);
});

interface FocusInfo {
  description: string;
  visible: boolean;
  /** 相對前一個焦點元素：1 在後、-1 在前、0 相同或無前一個。 */
  direction: number;
  /** 被焦點元素以外的固定列遮住（WCAG 2.4.11）。 */
  obscured: boolean;
}

/**
 * 元素是否被別的 sticky／fixed 容器遮住：在元素範圍內取九點，看最上層是誰。
 * 比半個視窗還高的捲動區不一定放得進固定列以外的空間，只要求沒有全部被遮住；
 * 其他元素遮到一點就算（約定 §6：固定列不得遮住鍵盤焦點）。
 */
async function isObscured(target: Locator): Promise<boolean> {
  return target.evaluate((el) => {
    const coveredAt = (x: number, y: number): boolean => {
      const top = document.elementFromPoint(x, y);
      if (el.contains(top)) return false;
      for (let node = top; node && !node.contains(el); node = node.parentElement) {
        if (['sticky', 'fixed'].includes(getComputedStyle(node).position)) return true;
      }
      return false;
    };
    const { left, right, top, bottom, width, height } = el.getBoundingClientRect();
    const covered = [top + 2, top + height / 2, bottom - 2].flatMap((y) =>
      [left + 2, left + width / 2, right - 2].map((x) => coveredAt(x, y)),
    );
    return height > window.innerHeight / 2 ? covered.every(Boolean) : covered.some(Boolean);
  });
}

/**
 * 按 Tab（或 Shift+Tab）直到焦點落在 selector；記下每一步的焦點是否可見、次序與遮擋。
 * 往回走時先把目標捲到視窗頂端：元素已在視窗內時瀏覽器不會再捲動，固定列有沒有讓開
 * （約定 §6 的 `scroll-margin-top`）在這個位置才看得出來。
 */
async function tabTo(
  page: Page,
  selector: string,
  key: 'Tab' | 'Shift+Tab' = 'Tab',
  maxTabs = 400,
): Promise<FocusInfo[]> {
  const steps: FocusInfo[] = [];
  for (let i = 0; i < maxTabs; i += 1) {
    if (key === 'Shift+Tab') {
      const target = page.locator(selector).first();
      await target.evaluate((el) => window.scrollBy(0, el.getBoundingClientRect().top));
    }
    await page.keyboard.press(key);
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
        obscured: info.description !== 'body' && (await isObscured(page.locator(':focus'))),
      });
    }
    if (info.reached) return steps;
  }
  throw new Error(`${key} ${maxTabs} 次仍未到達 ${selector}`);
}

/** `order` 是這段路徑應有的 DOM 方向：Tab 為 1，Shift+Tab 為 -1。 */
function expectFocusOk(steps: FocusInfo[], order: 1 | -1 = 1): void {
  const hidden = steps.filter((step) => step.description !== 'body' && !step.visible);
  expect(hidden, '焦點不可見的元素').toEqual([]);
  const against = steps.filter((step) => step.direction === -order);
  expect(against, '焦點不依 DOM 順序移動').toEqual([]);
  const obscured = steps.filter((step) => step.obscured);
  expect(obscured, '焦點被固定列遮住').toEqual([]);
}

test('US4 #8：只用鍵盤完成填表、送出、選擇大運、檢視流年', async ({ page }) => {
  await openBaziPage(page);
  const steps: FocusInfo[] = [];

  steps.push(...(await tabTo(page, '#birth-date')));
  await page.keyboard.type('19900515');
  await expect(page.getByTestId('birth-date-read')).toContainText('1990 年 5 月 15 日');
  // 選單以方向鍵換一項。
  steps.push(...(await tabTo(page, '#birth-hour')));
  const hour = page.locator('#birth-hour');
  for (let i = 0; i < 6; i += 1) await page.keyboard.press('ArrowDown');
  await expect(hour).toHaveValue('si');
  // 展開選單下方的幾點幾分：打完時、分，焦點在最後一格，以方向鍵選上午（US9 #8）。
  steps.push(...(await tabTo(page, EXACT_CLOCK_SUMMARY)));
  await page.keyboard.press('Enter');
  steps.push(...(await tabTo(page, '#birth-time')));
  await page.keyboard.type('1030');
  await page.keyboard.press('ArrowUp');
  await expect(page.locator('#birth-time')).toHaveValue('10:30');
  await expect(hour).toHaveValue('si');
  steps.push(...(await tabTo(page, '#birth-place')));
  await page.keyboard.type('臺北市');
  await page.keyboard.press('ArrowDown');
  await page.keyboard.press('Enter');
  await expect(page.locator('#birth-place')).toHaveValue('台北市');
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

  // 大運與流年收合在標題之下，用鍵盤展開（ui-content §1）。
  steps.push(...(await tabTo(page, '[data-section="luck"] > summary')));
  await page.keyboard.press('Enter');
  expect(await readDayunSteps(page)).toHaveLength(10);
  // 進入單選組時焦點在已選的一步；§18.1 第 2 步癸未在 2006 年前後（US4 #1、#3）。
  steps.push(...(await tabTo(page, 'input[name="dayun-choice"]')));
  const steps10 = page.locator('input[name="dayun-choice"]');
  await expect(steps10).toHaveCount(12);
  for (let i = 0; i < 12 && !(await steps10.nth(3).isChecked()); i += 1) {
    await page.keyboard.press('ArrowLeft');
  }
  await expect(steps10.nth(3)).toBeChecked();

  steps.push(...(await tabTo(page, '#liunian-year')));
  await page.keyboard.type('2010');
  await expect(page.locator('#liunian-year')).toHaveValue('2010');
  await expect(liunianDetail(page)).toContainText('2010 年・庚寅');

  test.info().annotations.push({
    type: 'focus-path',
    description: steps.map((step) => step.description).join(' → '),
  });
  expectFocusOk(steps);
});

for (const { name, text } of [
  { name: '沒打字，列出 22 縣市', text: '' },
  { name: '「美國」有很多城市', text: '美國' },
]) {
  test(`QA-002：出生地清單可捲動時（${name}），按 Tab 直接到性別`, async ({ page }) => {
    await openBaziPage(page);
    await page.locator('#birth-place').focus();
    await page.keyboard.type(text);
    const list = page.locator('#birth-place-listbox');
    await expect(list).toBeVisible();
    expect(await list.evaluate((el) => el.scrollHeight > el.clientHeight), '清單可捲動').toBe(true);
    await page.keyboard.press('Tab');
    await expect(page.locator('input[name="gender"]').first()).toBeFocused();
    await expect(list).toHaveCount(0);
  });
}

test('US7 #9、#10：只用鍵盤切換年界，焦點留在選項；舊命盤標示期間與換上後 axe 都沒有違規', async ({
  page,
}) => {
  await openBaziPage(page);
  await fillBirthForm(page, CASE_YEAR_BOUNDARY);
  await submitAndWaitForChart(page);

  // 剛按過「排出八字」，對照選項就在它後面。
  const steps: FocusInfo[] = [];
  steps.push(...(await tabTo(page, PRO_SETTINGS_SUMMARY)));
  await page.keyboard.press('Enter');
  steps.push(...(await tabTo(page, 'input[name="year_boundary"]')));
  const select = optionRadio(page, 'year_boundary', 'lunar_new_year');
  const held = await holdNextChartRequest(page);
  await page.keyboard.press('ArrowDown');
  await expect(select).toBeChecked();
  await expect(previousSettingsNote(page)).toBeVisible();
  await expect(select).toBeFocused();
  expect(await blockingViolations(page)).toEqual([]);

  held.release();
  await expect(appliedSetting(page, '年界')).toHaveText('農曆正月初一換年', {
    timeout: CHART_TIMEOUT,
  });
  await expect(select).toBeFocused();
  expect(await blockingViolations(page)).toEqual([]);

  // 流派細項也都能以 Tab 依序走到，焦點可見。
  steps.push(...(await tabTo(page, '[data-testid="expert-settings"] > summary')));
  await page.keyboard.press('Enter');
  steps.push(...(await tabTo(page, '#bazi-tiande-zhongyue')));
  expectFocusOk(steps);
});

/** 候選命盤的鍵盤路徑，依 DOM 次序（約定 §5）；中間經過的可捲動表格由 tabTo 一併檢查。 */
const CANDIDATE_STOPS = [
  'a[href="#before-candidate-title"]',
  'a[href="#after-candidate-title"]',
  '[data-condition="before_transition"] [data-section="luck"] > summary',
  'input[name="before-dayun-choice"]',
  '#before-liunian-year',
  '[data-condition="after_transition"] [data-section="luck"] > summary',
  'input[name="after-dayun-choice"]',
  '#after-liunian-year',
];

for (const { width, layout } of [
  { width: 1280, layout: '左右並列' },
  { width: 360, layout: '依序排列' },
]) {
  test.describe(`候選命盤的鍵盤操作：${width} px ${layout}（T147）`, () => {
    test.use({ viewport: { width, height: 720 } });

    test('US5 #8：往前、往回走焦點都可見、依序，且不被固定列遮住', async ({ page }) => {
      await showCandidateCharts(page);
      const forward: FocusInfo[] = [];
      for (const stop of CANDIDATE_STOPS) {
        forward.push(...(await tabTo(page, stop)));
        // 大運與流年要先展開，才走得到裡面的選項（ui-content §1）。
        if (stop.endsWith('> summary')) await page.keyboard.press('Enter');
      }
      // 兩張的「全部」都列出 2033 年；用鍵盤在後一張選年份，前一張跟著換。
      await page.keyboard.type('2033');
      for (const condition of ['before_transition', 'after_transition'] as const) {
        await expect(liunianDetail(candidateChart(page, condition))).toContainText('2033 年・癸丑');
      }
      expectFocusOk(forward);

      const backward: FocusInfo[] = [];
      for (const stop of CANDIDATE_STOPS.slice(0, -1).reverse()) {
        backward.push(...(await tabTo(page, stop, 'Shift+Tab')));
      }
      expectFocusOk(backward, -1);

      // 頁內連結用鍵盤就能跳到那一張，標題不落在固定列後面。
      await tabTo(page, 'a[href="#after-candidate-title"]');
      await page.keyboard.press('Enter');
      const title = page.locator('#after-candidate-title');
      await expect(title).toBeInViewport();
      expect(await isObscured(title)).toBe(false);
    });
  });
}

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
