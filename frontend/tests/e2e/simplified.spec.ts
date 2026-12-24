/**
 * 不懂八字的人也能走完的流程（tasks T214；FR-056、FR-057、FR-073～FR-075；SC-024；US8、US9）。
 * 全程不展開「專業設定」與「進階資料」，對真實後端執行。
 *
 * 合成案例 1988-04-25、台中市、男；預期值抄自素材 §19.0 的 P1（胎元丁未、胎息乙卯、命宮辛酉、
 * 身宮今法辛酉與古法乙卯）與 spec 的 US9 #3（06:58 是卯時，換成太陽時間是辰時）。
 */
import { expect, test, type Page } from '@playwright/test';
import {
  type BirthInput,
  CHART_PATH,
  CHART_TIMEOUT,
  choosePlace,
  appliedSetting,
  chartView,
  errorPanel,
  expectText,
  fillBirthForm,
  liunianDetail,
  openAdvancedSettings,
  openBaziPage,
  readDayunSteps,
  submitAndWait,
  submitAndWaitForChart,
  submitButton,
  watchChartRequests,
} from './support';

const TAICHUNG_CASE: BirthInput = {
  year: '1988',
  month: '4',
  day: '25',
  time: '06:30',
  place: '台中市',
  gender: 'male',
};

async function expectAdvancedPartsClosed(page: Page): Promise<void> {
  await expect(page.getByTestId('pro-settings')).not.toHaveAttribute('open');
  await expect(page.getByTestId('advanced-data')).not.toHaveAttribute('open');
}

for (const width of [360, 1280]) {
  test.describe(`${width} px`, () => {
    test.use({ viewport: { width, height: 900 } });

    test('US9 #1：初始畫面只有四組欄位，專業設定收合', async ({ page }) => {
      await openBaziPage(page);
      const groups = page.locator('[data-field-group]');
      expect(
        await groups.evaluateAll((all) => all.map((el) => el.getAttribute('data-field-group'))),
      ).toEqual(['birthday', 'time', 'place', 'gender']);
      await expect(page.getByTestId('pro-settings')).not.toHaveAttribute('open');
      await expect(page.locator('#birth-timezone')).not.toBeVisible();
      await expect(page.locator('#birth-longitude')).not.toBeVisible();
    });

    test('US9 #2、#6、US8 #1：不展開專業設定就能排盤、看命盤、選大運', async ({ page }) => {
      await openBaziPage(page);
      await fillBirthForm(page, TAICHUNG_CASE);
      await expectText(
        page.getByTestId('place-summary'),
        '時區：台北（台灣）｜經度：120.68°E（縣市代表值）',
      );
      await submitAndWaitForChart(page);
      await expectAdvancedPartsClosed(page);

      const auxiliary = page.getByTestId('auxiliary-pillars');
      for (const [key, ganzhi] of [
        ['tai_yuan', '丁未'],
        ['tai_xi', '乙卯'],
        ['ming_gong', '辛酉'],
      ]) {
        await expectText(auxiliary.locator(`[data-auxiliary="${key}"]`), ganzhi!);
      }
      await expectText(auxiliary.locator('[data-method="modern"]'), '今法', '辛酉');
      await expectText(auxiliary.locator('[data-method="classical"]'), '古法', '乙卯');
      expect(await readDayunSteps(page)).toHaveLength(10);

      const requests = watchChartRequests(page);
      const luckCells = page.locator('table.pillars-table td[data-luck]');
      await expect(luckCells.first()).toBeVisible();
      await page.locator('input[name="dayun-choice"][value="2"]').check();
      await expect(liunianDetail(page)).toBeVisible();
      await page.getByRole('checkbox', { name: '顯示大運與流年' }).uncheck();
      await expect(luckCells).toHaveCount(0);
      expect(requests.count()).toBe(0);
    });

    test('US9 #3：06:58 出現對照，按一下就換成太陽時間，專業設定同步', async ({ page }) => {
      await openBaziPage(page);
      await fillBirthForm(page, { ...TAICHUNG_CASE, time: '06:58' });
      await submitAndWaitForChart(page);
      const comparison = page.getByTestId('true-solar-comparison');
      await expectText(
        comparison,
        '手錶時間是卯時，換成出生地的太陽時間是辰時。換算後時柱會不同。',
        '目前用的是手錶時間。',
      );

      const requests = watchChartRequests(page);
      await comparison.getByRole('button', { name: '改用太陽時間' }).click();
      await expect(comparison.getByRole('button', { name: '改回手錶時間' })).toBeVisible({
        timeout: CHART_TIMEOUT,
      });
      await expectText(comparison, '目前用的是太陽時間。');
      expect(requests.count()).toBe(1);
      await expect(page.locator('#birth-true-solar-time')).toBeChecked();
      await expectAdvancedPartsClosed(page);
    });

    test('US9 #1：不確定幾點時改選時辰，完全不知道也能排盤', async ({ page }) => {
      await openBaziPage(page);
      await fillBirthForm(page, { ...TAICHUNG_CASE, time: undefined, unknownTime: true });
      await submitAndWaitForChart(page);
      await expect(page.getByTestId('partial-notice')).toBeVisible();
      await expectAdvancedPartsClosed(page);
    });
  });
}

test('US9 #4：民國年只提示，按下按鈕才改成西元', async ({ page }) => {
  await openBaziPage(page);
  await page.locator('#birth-year').fill('77');
  const hint = page.getByTestId('roc-year-hint');
  await expectText(hint, '民國 77 年是西元 1988 年。');
  await expect(page.locator('#birth-year')).toHaveValue('77');
  await hint.getByRole('button', { name: '改成 1988' }).click();
  await expect(page.locator('#birth-year')).toHaveValue('1988');
  await expect(hint).toHaveCount(0);
  await expect(page.locator('#birth-year')).toBeFocused();
});

test('US9 #3：先改曆法與八字設定再按切換，兩邊的設定都保留，焦點在新按鈕（QA16-003、006）', async ({
  page,
}) => {
  await openBaziPage(page);
  await fillBirthForm(page, { ...TAICHUNG_CASE, time: '06:58' });
  await submitAndWaitForChart(page);
  await openAdvancedSettings(page);
  await page.locator('#calendar-year-boundary').selectOption('lunar_new_year');
  await expect(appliedSetting(page, '年界')).toHaveText('農曆正月初一換年');
  await page.locator('#bazi-hidden-stem-order').selectOption('book');
  await expect(appliedSetting(page, '藏干順序')).toHaveText('書本版（巳藏丙戊庚）');

  await page.getByRole('button', { name: '改用太陽時間' }).press('Enter');
  const switchBack = page.getByRole('button', { name: '改回手錶時間' });
  await expect(switchBack).toBeFocused({ timeout: CHART_TIMEOUT });
  await expect(appliedSetting(page, '年界')).toHaveText('農曆正月初一換年');
  await expect(appliedSetting(page, '藏干順序')).toHaveText('書本版（巳藏丙戊庚）');
  await expect(page.locator('#calendar-year-boundary')).toHaveValue('lunar_new_year');
  await expect(page.locator('#bazi-hidden-stem-order')).toHaveValue('book');
});

test.describe('換上新命盤時的焦點與捲動位置（QA16-010）', () => {
  /** 排出 06:58 的命盤並按下切換；回應先不送達，回傳送達用的函式。 */
  async function switchWithHeldResponse(page: Page): Promise<() => void> {
    await openBaziPage(page);
    await fillBirthForm(page, { ...TAICHUNG_CASE, time: '06:58' });
    await submitAndWaitForChart(page);
    let release: () => void = () => undefined;
    const held = new Promise<void>((resolve) => {
      release = resolve;
    });
    await page.route(`**${CHART_PATH}`, async (route) => {
      await held;
      await route.continue();
    });
    await page.getByRole('button', { name: '改用太陽時間' }).press('Enter');
    await expect(page.getByTestId('previous-settings-note')).toBeVisible();
    return release;
  }

  /** 捲到命盤中段，切換按鈕離開畫面。 */
  async function scrollAway(page: Page): Promise<number> {
    await page.evaluate(() => window.scrollTo(0, 1500));
    await expect(page.locator('#true-solar-switch')).not.toBeInViewport();
    return page.evaluate(() => window.scrollY);
  }

  test('焦點移到新的切換按鈕，畫面不捲回按鈕', async ({ page }) => {
    const release = await switchWithHeldResponse(page);
    const scrollY = await scrollAway(page);
    release();
    const switchBack = page.getByRole('button', { name: '改回手錶時間' });
    await expect(switchBack).toBeFocused({ timeout: CHART_TIMEOUT });
    await expect(switchBack).not.toBeInViewport();
    // 新舊命盤的說明長短不同，容許幾行的差距。
    expect(Math.abs((await page.evaluate(() => window.scrollY)) - scrollY)).toBeLessThan(120);
  });

  test('等待時按 Tab 移到舊命盤的收合標題：完成後焦點在命盤區，畫面不捲動', async ({ page }) => {
    const release = await switchWithHeldResponse(page);
    await page.keyboard.press('Tab');
    await expect(page.getByTestId('true-solar-comparison').locator('summary')).toBeFocused();
    const scrollY = await scrollAway(page);
    release();
    await expect(page.locator('section[aria-label="命盤"]')).toBeFocused({
      timeout: CHART_TIMEOUT,
    });
    expect(Math.abs((await page.evaluate(() => window.scrollY)) - scrollY)).toBeLessThan(120);
  });
});

test('上次送出沒有經度：開啟真太陽時不混用表單上的新地點，並指引重新送出（QA16-001）', async ({
  page,
}) => {
  const withoutPlace = { ...TAICHUNG_CASE, time: '07:30' };
  delete withoutPlace.place;
  await openBaziPage(page);
  await fillBirthForm(page, { ...withoutPlace, timezone: 'Asia/Tokyo' });
  await submitAndWaitForChart(page);
  await choosePlace(page, '高雄市');
  await openAdvancedSettings(page);
  await page.locator('#birth-true-solar-time').check();

  const message = '表單現在已經有了，請按「排出八字」重新排盤';
  await expect(errorPanel(page)).toContainText(message, { timeout: CHART_TIMEOUT });
  await expect(page.locator('#birth-longitude-error')).toContainText(message);
  const request = await submitAndWaitForChart(page);
  expect(request.postDataJSON()).toMatchObject({ timezone: 'Asia/Taipei', longitude: 120.31 });
});

test('重複時刻選好後，只改性別再送出仍沿用（QA16-005）', async ({ page }) => {
  await openBaziPage(page);
  await fillBirthForm(page, {
    ...TAICHUNG_CASE,
    year: '1975',
    month: '9',
    day: '30',
    time: '23:30',
  });
  await submitAndWait(page);
  await page.getByRole('radio', { name: /較早一次/ }).check();
  await submitAndWaitForChart(page);
  await page.getByRole('radio', { name: '女', exact: true }).check();
  const request = await submitAndWaitForChart(page);
  expect(request.postDataJSON()).toMatchObject({ occurrence: 'first', gender: 'female' });
  await expect(page.getByRole('radio', { name: /較早一次/ })).toBeChecked();
});

test('重複時刻之後改了年份再改設定：不要求選畫面上沒有的選項，指引重新送出（QA16-013）', async ({
  page,
}) => {
  await openBaziPage(page);
  await fillBirthForm(page, {
    ...TAICHUNG_CASE,
    year: '1975',
    month: '9',
    day: '30',
    time: '23:30',
  });
  await submitAndWait(page);
  await expect(errorPanel(page)).toContainText('請選擇出生在較早的一次，還是較晚的一次。');
  await page.locator('#birth-year').fill('1988');
  await openAdvancedSettings(page);
  const resent = page.waitForResponse((response) => response.url().endsWith(CHART_PATH));
  await page.locator('#bazi-shensha-set').selectOption('extended');
  expect((await resent).status()).toBe(422);

  const message = '這是上次送出的出生資料的問題；表單已經改過了，請按「排出八字」重新排盤。';
  await expect(errorPanel(page)).toContainText(message, { timeout: CHART_TIMEOUT });
  await expect(page.locator('#birth-occurrence-error')).toHaveText(message);
  await expect(page.getByRole('radio', { name: /較早一次/ })).toHaveCount(0);
  await submitAndWaitForChart(page);
  await expect(errorPanel(page)).toHaveCount(0);
});

test('US9 #5：找不到出生地時說明下一步，按鈕展開專業設定', async ({ page }) => {
  await openBaziPage(page);
  await page.locator('#birth-place').fill('東京');
  const message = page.getByTestId('place-no-match');
  await expectText(message, '清單目前只有台灣縣市。其他地點請在專業設定選時區並填經度。');
  await message.getByRole('button').click();
  await expect(page.getByTestId('pro-settings')).toHaveAttribute('open');
  await expect(page.locator('#birth-timezone')).toBeFocused();
});

test('沒有選出生地就不送出', async ({ page }) => {
  await openBaziPage(page);
  const withoutPlace = { ...TAICHUNG_CASE };
  delete withoutPlace.place;
  await fillBirthForm(page, withoutPlace);
  const requests = watchChartRequests(page);
  await submitButton(page).click();
  await expect(page.locator('#birth-place')).toHaveAttribute('aria-invalid', 'true');
  await expectText(
    page.locator('#birth-place-error'),
    '請選擇出生地。找不到時，可在專業設定直接選時區。',
  );
  expect(requests.count()).toBe(0);
  await expect(chartView(page)).toHaveCount(0);
});
