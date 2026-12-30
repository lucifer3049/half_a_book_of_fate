/**
 * 不懂八字的人也能走完的流程（tasks T214；FR-056、FR-057、FR-073～FR-075；SC-024；US8、US9）。
 * 不展開「對照選項」與「進階資料」，對真實後端執行。
 * T238（第十七輪）：直接打字的生日與時間、國外城市、四題與流派細項、太陽時間何時送出（US9 #4、
 * #5、#8～#10；FR-076、FR-077；SC-025；contracts/ui-easy-input.md）。
 * T326（第二十輪）：幾點幾分是出生時間組內預設收合的一行（US9 #1、#8、#11；SC-032）。
 * T339（第二十一輪）：那一行收合時，標題旁寫已填的時刻（US9 #12；SC-033）。
 * T378（第二十五輪）：四柱下方直接看得到當步大運與流年，沒有開關（US9 #6；ui-content §12）。
 *
 * 合成案例 1988-04-25、台中市、男；預期值抄自素材 §19.0 的 P1（胎元丁未、胎息乙卯、命宮辛酉、
 * 身宮今法辛酉與古法乙卯）與 spec 的 US9 #3（06:58 是卯時，換成太陽時間是辰時）。
 */
import { expect, test, type Locator, type Page, type Request } from '@playwright/test';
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
  luckCard,
  chooseOption,
  chooseTime,
  EXACT_CLOCK_SUMMARY,
  openComparisonOptions,
  openExactClock,
  openExpertSettings,
  optionRadio,
  PRO_SETTINGS_SUMMARY,
  openBaziPage,
  partialNotice,
  readDayunSteps,
  readPillars,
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

    test('US9 #1：初始畫面只有四組欄位，幾點幾分與對照選項收合', async ({ page }) => {
      await openBaziPage(page);
      const groups = page.locator('[data-field-group]');
      expect(
        await groups.evaluateAll((all) => all.map((el) => el.getAttribute('data-field-group'))),
      ).toEqual(['birthday', 'time', 'place', 'gender']);
      const clockLine = page.locator('[data-field-group="time"]').getByTestId('exact-clock');
      await expect(clockLine).not.toHaveAttribute('open');
      await expect(clockLine.getByText('知道幾點幾分？（選填）', { exact: true })).toBeVisible();
      await expect(clockLine.locator('#birth-time')).toBeHidden();
      await expect(page.getByTestId('pro-settings')).not.toHaveAttribute('open');
      await expect(page.locator('#birth-timezone')).toHaveCount(0);
      await expect(page.locator('#birth-longitude')).toHaveCount(0);
      await expect(page.locator('fieldset[data-setting]').first()).not.toBeVisible();
    });

    test('US9 #2、#6、US8 #1：不展開對照選項就能排盤、看命盤、選大運', async ({ page }) => {
      await openBaziPage(page);
      await fillBirthForm(page, { ...TAICHUNG_CASE, time: undefined, shichen: 'mao' });
      await expectText(page.getByTestId('place-summary'), '台中市｜時差已自動處理');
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
      await expect(page.locator('table.pillars-table thead th')).toHaveCount(5);
      await expect(page.locator('.chart-view input[type="checkbox"]')).toHaveCount(0);
      for (const column of ['dayun', 'liunian'] as const) {
        await expect(luckCard(page, column)).toBeVisible();
      }
      await page.locator('input[name="dayun-choice"][value="2"]').check();
      await expect(liunianDetail(page)).toBeVisible();
      // 庚辰日、陽男順行，丙辰月之後第 1 步丁巳、第 2 步戊午（素材 §19.0 的 P1）。
      await expect(luckCard(page, 'dayun').locator('.ganzhi-char')).toHaveText(['戊', '午']);
      expect(requests.count()).toBe(0);
    });

    test('US9 #3：06:58 出現對照，按一下就換成太陽時間，對照選項同步', async ({ page }) => {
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
      await expect(optionRadio(page, 'true_solar_time', 'on')).toBeChecked();
      await expectAdvancedPartsClosed(page);
    });

    test('US9 #1：不知道幾點也能排盤', async ({ page }) => {
      await openBaziPage(page);
      await fillBirthForm(page, { ...TAICHUNG_CASE, time: undefined, unknownTime: true });
      await submitAndWaitForChart(page);
      await expect(page.getByTestId('partial-notice')).toBeVisible();
      await expectAdvancedPartsClosed(page);
    });
  });
}

for (const [typed, isRoc] of [
  ['770425', true],
  ['77/4/25', true],
  ['19880425', false],
] as const) {
  test(`US9 #4：生日逐鍵輸入 ${typed}，顯示與送出的都是 1988-04-25`, async ({ page }) => {
    await openBaziPage(page);
    await fillBirthForm(page, { ...TAICHUNG_CASE, year: '', month: '', day: '' });
    await page.locator('#birth-date').fill('');
    await page.locator('#birth-date').pressSequentially(typed);
    await page.locator('#birth-date').blur();
    const read = page.getByTestId('birth-date-read');
    await expectText(read, `1988 年 4 月 25 日${isRoc ? '（民國 77 年）' : ''}`);
    if (!isRoc) await expect(read).not.toContainText('民國');
    await expect(page.locator('#birth-date')).toHaveValue(typed);
    const request = await submitAndWaitForChart(page);
    expect(request.postDataJSON()).toMatchObject({
      gregorian_date: { year: 1988, month: 4, day: 25 },
    });
  });
}

test('US9 #4：讀不懂的日期說明原因，不送出', async ({ page }) => {
  await openBaziPage(page);
  await fillBirthForm(page, TAICHUNG_CASE);
  await page.locator('#birth-date').fill('19881340');
  await expectText(page.getByTestId('birth-date-read'), '這個日期讀不懂，請檢查年、月、日。');
  const requests = watchChartRequests(page);
  await submitButton(page).click();
  await expectText(page.locator('#birth-date-error'), '請填寫生日，例如 19880425 或 77/4/25。');
  expect(requests.count()).toBe(0);
});

test('US9 #8：選時辰就能送出；填幾點幾分會改選時辰，改選時辰會清掉它', async ({ page }) => {
  await openBaziPage(page);
  await fillBirthForm(page, { ...TAICHUNG_CASE, time: undefined });
  const menu = page.locator('#birth-hour');
  const requests = watchChartRequests(page);
  await submitButton(page).click();
  await expect(menu).toHaveAttribute('aria-invalid', 'true');
  expect(requests.count()).toBe(0);

  const mao = { time: { precision: 'shichen', branch: 3, zi_part: null } };
  await menu.selectOption({ label: '上午 5–7 點（卯時）' });
  expect((await submitAndWaitForChart(page)).postDataJSON()).toMatchObject(mao);

  await chooseTime(page, '18:30');
  await expect(menu).toHaveValue('you');
  expect((await submitAndWaitForChart(page)).postDataJSON()).toMatchObject({
    time: { precision: 'minute', hour: 18, minute: 30 },
  });

  await menu.selectOption('mao');
  await expect(page.locator('#birth-time')).toHaveValue('');
  expect((await submitAndWaitForChart(page)).postDataJSON()).toMatchObject(mao);
});

test('US9 #8：填好幾點幾分再收起，值還在，照樣送出；展開與收起不送出請求（SC-032）', async ({
  page,
}) => {
  await openBaziPage(page);
  await fillBirthForm(page, { ...TAICHUNG_CASE, time: undefined, shichen: 'mao' });
  await submitAndWaitForChart(page);
  const requests = watchChartRequests(page);
  const clock = page.locator('#birth-time');
  await openExactClock(page);
  await clock.fill('18:30');
  await page.locator(EXACT_CLOCK_SUMMARY).click();
  await expect(clock).toBeHidden();
  await expect(clock).toHaveValue('18:30');
  await expect(page.locator('#birth-hour')).toHaveValue('you');
  expect(requests.count()).toBe(0);

  expect((await submitAndWaitForChart(page)).postDataJSON()).toMatchObject({
    time: { precision: 'minute', hour: 18, minute: 30 },
  });
  await expect(page.getByTestId('exact-clock')).not.toHaveAttribute('open');
});

const CLOCK_TITLE = '知道幾點幾分？（選填）';

/** 幾點幾分收合時，標題旁寫的已填時刻。 */
function filledClock(page: Page): Locator {
  return page.locator(EXACT_CLOCK_SUMMARY).getByText('已填 14:35', { exact: true });
}

test('US9 #12：填 14:35 後收起，標題旁寫「已填 14:35」；展開或改選時辰就不寫，都不送出請求（SC-033）', async ({
  page,
}) => {
  await openBaziPage(page);
  await fillBirthForm(page, { ...TAICHUNG_CASE, time: undefined, shichen: 'mao' });
  await submitAndWaitForChart(page);
  const requests = watchChartRequests(page);
  const summary = page.locator(EXACT_CLOCK_SUMMARY);
  await openExactClock(page);
  await page.locator('#birth-time').fill('14:35');
  await expect(summary).toHaveText(CLOCK_TITLE);
  await summary.click();
  await expect(filledClock(page)).toBeVisible();
  await summary.click();
  await expect(summary).toHaveText(CLOCK_TITLE);

  await summary.click();
  await expect(filledClock(page)).toBeVisible();
  await page.locator('#birth-hour').selectOption('you');
  await expect(summary).toHaveText(CLOCK_TITLE);
  expect(requests.count()).toBe(0);
});

// 焦點進入欄位時在第一格。這個 Chromium 的 zh-TW 依序是時、分、上午／下午；各測試都以欄位的值
// 確認改到的是哪一格，次序不同時會失敗，不會誤測別的格子（CODE17-017）。
test.describe('幾點幾分沒填完（CODE17-012、QA-012；真實的分格欄位）', () => {
  test.use({ locale: 'zh-TW' });

  const INCOMPLETE = '幾點幾分還沒填完，請把上午或下午、時、分都填好，或清空。';

  function isIncomplete(page: Page): Promise<boolean> {
    return page
      .locator('#birth-time')
      .evaluate((field: HTMLInputElement) => field.value === '' && field.validity.badInput);
  }

  test.beforeEach(async ({ page }) => {
    await openBaziPage(page);
    await fillBirthForm(page, { ...TAICHUNG_CASE, time: undefined, shichen: 'mao' });
  });

  test('US9 #11：打 0630 沒選上午或下午就收起：不送出，展開並說明；選好就能送出', async ({
    page,
  }) => {
    const requests = watchChartRequests(page);
    await openExactClock(page);
    const clock = page.locator('#birth-time');
    await clock.focus();
    await page.keyboard.type('0630');
    expect(await isIncomplete(page)).toBe(true);
    await page.locator(EXACT_CLOCK_SUMMARY).click();
    await expect(clock).toBeHidden();

    await submitButton(page).click();
    await expect(page.locator('#birth-time-error')).toHaveText(INCOMPLETE);
    await expect(clock).toBeFocused();
    await expect(page.getByTestId('exact-clock')).toHaveAttribute('open');
    await expect(page.getByTestId('pro-settings')).not.toHaveAttribute('open');
    await expect(page.locator('#birth-hour')).not.toHaveAttribute('aria-invalid');
    expect(requests.count()).toBe(0);

    for (const key of ['ArrowRight', 'ArrowRight', 'ArrowUp']) await page.keyboard.press(key);
    await expect(clock).toHaveValue('06:30');
    await expect(page.locator('#birth-time-error')).toHaveCount(0);
    expect((await submitAndWaitForChart(page)).postDataJSON()).toMatchObject({
      time: { precision: 'minute', hour: 6, minute: 30 },
    });
  });

  test('US9 #12：只填了一部分就收起，標題旁不寫；填完整才寫，再刪掉「時」又不寫', async ({
    page,
  }) => {
    const summary = page.locator(EXACT_CLOCK_SUMMARY);
    const clock = page.locator('#birth-time');
    await openExactClock(page);
    await clock.focus();
    await page.keyboard.type('0630');
    expect(await isIncomplete(page)).toBe(true);
    await summary.click();
    await expect(clock).toBeHidden();
    await expect(summary).toHaveText(CLOCK_TITLE);

    await summary.click();
    await clock.fill('14:35');
    await summary.click();
    await expect(filledClock(page)).toBeVisible();

    await summary.click();
    await clock.focus();
    await page.keyboard.press('Backspace');
    expect(await isIncomplete(page)).toBe(true);
    await summary.click();
    await expect(clock).toBeHidden();
    await expect(summary).toHaveText(CLOCK_TITLE);
  });

  test('刪掉完整時間的「時」：不送出；改選時辰會清掉剩下的部分', async ({ page }) => {
    const requests = watchChartRequests(page);
    await openExactClock(page);
    const clock = page.locator('#birth-time');
    await clock.fill('18:30');
    await clock.focus();
    await page.keyboard.press('ArrowUp');
    await expect(clock).toHaveValue('19:30');
    await page.keyboard.press('Backspace');
    expect(await isIncomplete(page)).toBe(true);
    await submitButton(page).click();
    await expect(page.locator('#birth-time-error')).toHaveText(INCOMPLETE);
    expect(requests.count()).toBe(0);

    await page.locator('#birth-hour').selectOption('mao');
    expect(await isIncomplete(page)).toBe(false);
    await expect(page.locator('#birth-time-error')).toHaveCount(0);
    expect((await submitAndWaitForChart(page)).postDataJSON()).toMatchObject({
      time: { precision: 'shichen', branch: 3, zi_part: null },
    });
  });

  test('用刪除鍵清空每一格：錯誤消失，照時辰送出（QA-016、CODE17-016）', async ({ page }) => {
    await openExactClock(page);
    await page.locator('#birth-time').focus();
    await page.keyboard.type('0630');
    await submitButton(page).click();
    const error = page.locator('#birth-time-error');
    await expect(error).toHaveText(INCOMPLETE);

    await page.keyboard.press('Backspace');
    expect(await isIncomplete(page)).toBe(true);
    await expect(error).toHaveText(INCOMPLETE);
    await page.keyboard.press('ArrowRight');
    await page.keyboard.press('Backspace');
    expect(await isIncomplete(page)).toBe(false);
    await expect(error).toHaveCount(0);
    expect((await submitAndWaitForChart(page)).postDataJSON()).toMatchObject({
      time: { precision: 'shichen', branch: 3, zi_part: null },
    });
  });
});

test('US9 #11：沒填幾點幾分，對照選項沒有時間欄位，並說明先到「出生時間」填；填了就能選', async ({
  page,
}) => {
  await openBaziPage(page);
  await fillBirthForm(page, { ...TAICHUNG_CASE, time: undefined, shichen: 'mao' });
  await openComparisonOptions(page);
  const options = page.getByTestId('pro-settings');
  await expect(options.locator('input[type="time"]')).toHaveCount(0);
  const solarTime = options.locator('fieldset[data-setting="true_solar_time"]');
  await expect(solarTime.getByTestId('option-skip')).toHaveText(
    '要先在「出生時間」填好幾點幾分，才能換成太陽時間。',
  );
  await expect(solarTime.getByRole('radio')).toHaveCount(0);

  await chooseTime(page, '06:30');
  await expect(solarTime.getByRole('radio')).toHaveCount(2);
});

test('後端說沒有這個時刻：展開幾點幾分，焦點移到該欄並說明，不展開對照選項（FR-076）', async ({
  page,
}) => {
  await openBaziPage(page);
  // America/New_York 2024-03-10 02:00 撥快到 03:00，當地沒有 02:30（tzdb 事實）。
  await fillBirthForm(page, {
    ...TAICHUNG_CASE,
    year: '2024',
    month: '3',
    day: '10',
    time: '02:30',
    place: '紐約（美國）',
  });
  await expect(page.locator('#birth-time')).toBeHidden();
  await submitAndWait(page);
  await expect(page.locator('#birth-time')).toHaveAttribute('aria-invalid', 'true');
  await expect(page.locator('#birth-time')).toBeFocused();
  await expect(page.locator('#birth-time-error')).toBeVisible();
  await expect(page.locator('#birth-hour')).not.toHaveAttribute('aria-invalid');
  await expect(page.getByTestId('pro-settings')).not.toHaveAttribute('open');
});

test('夏令時間只選時辰：說明填幾點幾分就能確定，照做就有時柱（QA-013）', async ({ page }) => {
  const hint = '知道幾點幾分的話，在「出生時間」填好，就能確定。';
  await openBaziPage(page);
  await fillBirthForm(page, {
    ...TAICHUNG_CASE,
    year: '1955',
    month: '7',
    day: '1',
    time: undefined,
    shichen: 'mao',
  });
  await submitAndWaitForChart(page);
  await expectText(partialNotice(page), hint);

  await chooseTime(page, '06:30');
  await submitAndWaitForChart(page);
  await expect(partialNotice(page)).toHaveCount(0);
  await expect.poll(async () => (await readPillars(page))[3]).toBe('乙卯');
});

test('US9 #9：4 月、上午 6:30 展開對照選項，兩題寫明不用選；流派細項預設收合', async ({ page }) => {
  await openBaziPage(page);
  await fillBirthForm(page, TAICHUNG_CASE);
  await submitAndWaitForChart(page);
  await openComparisonOptions(page);
  await expect(page.locator('fieldset[data-setting] legend')).toHaveText([
    '出生時間要換成太陽時間嗎？',
    '晚上 11 點到 12 點出生，算哪一天？',
    '新的一年從哪天開始？',
    '神煞要列多少？',
  ]);
  await expect(page.getByTestId('option-skip')).toHaveText([
    '你不是這個時段出生，這題不用選。',
    '你是國曆 4 月出生，這題不用選。',
  ]);
  await expect(page.getByTestId('expert-settings')).not.toHaveAttribute('open');
  await openExpertSettings(page);
  await page.getByLabel('「羊刃」怎麼找').selectOption('diwang');
  await expect(appliedSetting(page, '羊刃取法（神煞標籤）')).toHaveText('帝旺說');

  await chooseTime(page, '00:30');
  await expect(page.getByTestId('option-skip')).toHaveCount(1);
  await expect(optionRadio(page, 'late_zi_day', 'advance')).toBeVisible();
});

test('US9 #10：改過數項設定後按「全部改回預設」，只送出一次請求，焦點移到標題', async ({
  page,
}) => {
  await openBaziPage(page);
  await fillBirthForm(page, TAICHUNG_CASE);
  const first = await submitAndWaitForChart(page);
  const summary = page.locator(PRO_SETTINGS_SUMMARY);
  await openComparisonOptions(page);
  await chooseOption(page, 'shensha_set', 'core');
  await expect(appliedSetting(page, '神煞集合')).toHaveText('只列常用的');
  await chooseOption(page, 'true_solar_time', 'on');
  await expectText(summary, '已改 2 項');
  await expect(page.getByTestId('previous-settings-note')).toHaveCount(0, {
    timeout: CHART_TIMEOUT,
  });

  const requests: Request[] = [];
  page.on('request', (request) => {
    if (new URL(request.url()).pathname === CHART_PATH) requests.push(request);
  });
  await page.getByRole('button', { name: '全部改回預設' }).press('Enter');
  await expect(appliedSetting(page, '神煞集合')).toHaveText('多列一些', {
    timeout: CHART_TIMEOUT,
  });
  await expect(page.getByTestId('previous-settings-note')).toHaveCount(0);
  await expect(summary).toBeFocused();
  await expectText(summary, '不用動，也能排盤');
  await expect(optionRadio(page, 'true_solar_time', 'off')).toBeChecked();
  await expect(optionRadio(page, 'shensha_set', 'extended')).toBeChecked();
  expect(requests).toHaveLength(1);
  expect(requests[0]!.postDataJSON()).toEqual(first.postDataJSON());
});

test.describe('國外城市換成太陽時間：等待經度（ui-easy-input §6.1）', () => {
  /** 東京的命盤，選了「換成太陽時間」，還沒有經度。 */
  async function waitForLongitude(page: Page) {
    await openBaziPage(page);
    await fillBirthForm(page, { ...TAICHUNG_CASE, place: '東京（日本）' });
    await submitAndWaitForChart(page);
    await openComparisonOptions(page);
    const requests = watchChartRequests(page);
    await chooseOption(page, 'true_solar_time', 'on');
    await expect(page.locator('#birth-longitude')).toBeFocused();
    await expect(page.getByTestId('solar-note')).toHaveText('填好經度後就會換算。');
    await expect(chartView(page)).toBeVisible();
    await expect(errorPanel(page)).toHaveCount(0);
    expect(requests.count()).toBe(0);
    await page.keyboard.type('139.7');
    return requests;
  }

  async function expectConverted(page: Page): Promise<void> {
    await expect(appliedSetting(page, '真太陽時')).toHaveText('採用真太陽時', {
      timeout: CHART_TIMEOUT,
    });
    await expect(page.getByTestId('previous-settings-note')).toHaveCount(0);
  }

  test('填好後離開欄位，只送出一次', async ({ page }) => {
    const requests = await waitForLongitude(page);
    await page.keyboard.press('Tab');
    await expectConverted(page);
    expect(requests.count()).toBe(1);
  });

  test('按 Enter 只換算一次，不另外送出表單', async ({ page }) => {
    const requests = await waitForLongitude(page);
    await page.keyboard.press('Enter');
    await expectConverted(page);
    await page.locator('#birth-longitude').blur();
    expect(requests.count()).toBe(1);
  });

  test('直接用滑鼠按「排出八字」，由表單送出一次', async ({ page }) => {
    const requests = await waitForLongitude(page);
    await submitButton(page).click();
    await expectConverted(page);
    expect(requests.count()).toBe(1);
  });
});

test('US9 #3：先改曆法與八字設定再按切換，兩邊的設定都保留，焦點在新按鈕（QA16-003、006）', async ({
  page,
}) => {
  await openBaziPage(page);
  await fillBirthForm(page, { ...TAICHUNG_CASE, month: '1', time: '07:05' });
  await submitAndWaitForChart(page);
  await openComparisonOptions(page);
  await openExpertSettings(page);
  await chooseOption(page, 'year_boundary', 'lunar_new_year');
  await expect(appliedSetting(page, '年界')).toHaveText('農曆正月初一換年');
  await page.locator('#bazi-hidden-stem-order').selectOption('book');
  await expect(appliedSetting(page, '藏干順序')).toHaveText('書本版（巳藏丙戊庚）');

  await page.getByRole('button', { name: '改用太陽時間' }).press('Enter');
  const switchBack = page.getByRole('button', { name: '改回手錶時間' });
  await expect(switchBack).toBeFocused({ timeout: CHART_TIMEOUT });
  await expect(appliedSetting(page, '年界')).toHaveText('農曆正月初一換年');
  await expect(appliedSetting(page, '藏干順序')).toHaveText('書本版（巳藏丙戊庚）');
  await expect(optionRadio(page, 'year_boundary', 'lunar_new_year')).toBeChecked();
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

test('出生地改過而沒送出：選太陽時間不送出、不混用兩地資料，指引按「排出八字」（QA16-001、FR-077）', async ({
  page,
}) => {
  await openBaziPage(page);
  await fillBirthForm(page, { ...TAICHUNG_CASE, time: '07:30', place: '東京（日本）' });
  await submitAndWaitForChart(page);
  await choosePlace(page, '高雄市');
  await openComparisonOptions(page);
  const requests = watchChartRequests(page);
  await chooseOption(page, 'true_solar_time', 'on');
  await expect(page.getByTestId('solar-note')).toHaveText('出生資料已修改，請按「排出八字」。');
  expect(requests.count()).toBe(0);
  const request = await submitAndWaitForChart(page);
  expect(request.postDataJSON()).toMatchObject({
    timezone: 'Asia/Taipei',
    longitude: 120.31,
    calendar_settings: { true_solar_time: 'on' },
  });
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
  await page.locator('#birth-date').fill('1988/9/30');
  await openComparisonOptions(page);
  const resent = page.waitForResponse((response) => response.url().endsWith(CHART_PATH));
  await chooseOption(page, 'shensha_set', 'core');
  expect((await resent).status()).toBe(422);

  const message = '這是上次送出的出生資料的問題；表單已經改過了，請按「排出八字」重新排盤。';
  await expect(errorPanel(page)).toContainText(message, { timeout: CHART_TIMEOUT });
  await expect(page.locator('#birth-occurrence-error')).toHaveText(message);
  await expect(page.getByRole('radio', { name: /較早一次/ })).toHaveCount(0);
  await submitAndWaitForChart(page);
  await expect(errorPanel(page)).toHaveCount(0);
});

test('US9 #5：台灣以外的出生地可直接選取並送出，不含地名與經度', async ({ page }) => {
  await openBaziPage(page);
  await fillBirthForm(page, { ...TAICHUNG_CASE, place: undefined });
  await page.locator('#birth-place').pressSequentially('東京');
  await page.getByRole('option', { name: '東京（日本）', exact: true }).click();
  await expectText(page.getByTestId('place-summary'), '東京（日本）｜時差已自動處理');
  const request = await submitAndWaitForChart(page);
  expect(request.postDataJSON()).toMatchObject({ timezone: 'Asia/Tokyo', longitude: null });
  expect(request.postData()).not.toMatch(/東京|日本/);
});

test('US9 #5：清單沒有的地方，說明改選同一國家、時區相同的城市', async ({ page }) => {
  await openBaziPage(page);
  await page.locator('#birth-place').fill('大阪');
  await expectText(
    page.getByTestId('place-no-match'),
    '清單沒有這個地方。請改選同一個國家、時區相同的城市，例如大阪可選東京。',
  );
});

test('沒有選出生地就不送出', async ({ page }) => {
  await openBaziPage(page);
  const withoutPlace = { ...TAICHUNG_CASE };
  delete withoutPlace.place;
  await fillBirthForm(page, withoutPlace);
  const requests = watchChartRequests(page);
  await submitButton(page).click();
  await expect(page.locator('#birth-place')).toHaveAttribute('aria-invalid', 'true');
  await expect(page.locator('#birth-place-error')).toHaveText('請選擇出生地。');
  expect(requests.count()).toBe(0);
  await expect(chartView(page)).toHaveCount(0);
});
