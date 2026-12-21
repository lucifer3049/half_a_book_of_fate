/**
 * 端對端流程（tasks T120；FR-055、FR-062；SC-016；US4 #1–#3、#6、#7、#11）。
 * 對真實後端執行：`vite preview` 代理 `/api` 到 FastAPI（playwright.config.ts 的 webServer）。
 * 預期值抄自 spec.md US4 #1–#3、#6、#7、#11，US1 #3（晚子時），US2 #1、#9、#10，US3 #11、#12。
 */
import { expect, test, type Locator } from '@playwright/test';
import {
  CASE_18_1,
  CASE_LATE_ZI,
  chartView,
  errorPanel,
  fillBirthForm,
  liunianDetail,
  openBaziPage,
  readDayunSteps,
  readPillars,
  rewriteChartRequest,
  submitAndWait,
  submitAndWaitForChart,
  watchChartRequests,
} from './support';

/** spec US2 #1 的核心集 8 項（排序後比對）。 */
const CORE_SHENSHA = [
  '天德貴人',
  '月德貴人',
  '國印貴人',
  '天醫',
  '寡宿',
  '魁罡',
  '劫煞',
  '亡神',
].sort();

async function distinctShenshaNames(shensha: Locator): Promise<string[]> {
  const names = await shensha.locator('[data-shensha-item] [data-shensha-name]').allInnerTexts();
  return [...new Set(names.map((name) => name.trim()))].sort();
}

test.describe('八字命盤頁流程（T120）', () => {
  test('US4 #1–#3：§18.1 完整排盤，切換 8／10 步與流年不送出請求', async ({ page }) => {
    await openBaziPage(page);
    await fillBirthForm(page, CASE_18_1);
    const request = await submitAndWaitForChart(page);
    expect(request.method()).toBe('POST');

    // US4 #1：四柱、各區塊、版本摘要與傳統文化提示。
    expect(await readPillars(page)).toEqual(['庚午', '辛巳', '庚辰', '辛巳']);
    const view = chartView(page);
    const pillars = view.locator('section.pillars-panel');
    for (const header of ['十神', '天干', '地支', '藏干', '長生', '納音', '空亡']) {
      await expect(pillars.getByRole('rowheader', { name: header, exact: true })).toBeVisible();
    }
    const fiveElements = view.locator('section[aria-labelledby="five-elements-title"]');
    await expect(fiveElements).toContainText('量化輔助');
    // US2 #4：木 5、火 35、土 22.5、金 52.5、水 3。
    for (const [element, score] of [
      ['木', '5'],
      ['火', '35'],
      ['土', '22.5'],
      ['金', '52.5'],
      ['水', '3'],
    ] as const) {
      const bar = fiveElements.locator('ul.bars > li', {
        has: page.locator('.tag', { hasText: element }),
      });
      await expect(bar.locator('b')).toHaveText(new RegExp(`^${score.replace('.', '\\.')}（`));
    }
    const relations = view.locator('section[aria-labelledby="relations-title"]');
    await expect(relations.locator('[data-relations-fuyin]')).toContainText('月柱');
    await expect(relations.locator('[data-relations-fuyin]')).toContainText('時柱');
    const shensha = view.locator('section[aria-labelledby="shensha-title"]');
    // US2 #1：成立的神煞恰為 8 項（同一項落在兩柱時逐柱列出）。
    expect(await distinctShenshaNames(shensha)).toEqual(CORE_SHENSHA);
    await expect(shensha.locator('[data-shensha-flag]')).toHaveCount(2);
    await expect(
      shensha.locator('[data-shensha-item]', { hasText: '月德貴人' }).filter({ hasText: '日上見' }),
    ).toHaveCount(1);
    await expect(view).toContainText('七殺格');
    await expect(view).toContainText('不入從');
    await expect(view).toContainText('閘門證據值');
    expect(await readDayunSteps(page)).toEqual([
      '壬午',
      '癸未',
      '甲申',
      '乙酉',
      '丙戌',
      '丁亥',
      '戊子',
      '己丑',
    ]);
    await expect(page.getByTestId('childhood-row')).toBeVisible();
    await expect(page.getByTestId('dayun-qiyun')).toContainText('起運');
    await expect(page.getByTestId('dayun-qiyun')).toContainText('虛歲');
    await expect(view.getByRole('heading', { name: '版本摘要', exact: true })).toBeVisible();
    await expect(view.getByRole('note', { name: '傳統文化提示' })).toBeVisible();

    // US4 #2：切換 10 步多出庚寅、辛卯，不送出請求；切回 8 步亦同。
    const chartRequests = watchChartRequests(page);
    const pillarsBefore = await pillars.innerText();
    await page.getByRole('radio', { name: '10 步' }).check();
    expect(await readDayunSteps(page)).toEqual([
      '壬午',
      '癸未',
      '甲申',
      '乙酉',
      '丙戌',
      '丁亥',
      '戊子',
      '己丑',
      '庚寅',
      '辛卯',
    ]);
    await page.getByRole('radio', { name: '8 步' }).check();
    expect(await readDayunSteps(page)).toHaveLength(8);
    expect(await pillars.innerText()).toBe(pillarsBefore);

    // US4 #3：流年 2006 丙戌（歲剋日）與 1994 甲戌（日剋歲＋反吟）。
    const year = page.getByLabel('選擇流年');
    await year.selectOption('2006');
    await expect(liunianDetail(page)).toContainText('2006 年・丙戌');
    await expect(liunianDetail(page)).toContainText('七殺');
    await expect(liunianDetail(page)).toContainText('天剋地沖（歲剋日）');
    await expect(liunianDetail(page)).not.toContainText('天剋地沖（日剋歲）');
    await year.selectOption('1994');
    await expect(liunianDetail(page)).toContainText('1994 年・甲戌');
    await expect(liunianDetail(page)).toContainText('偏財');
    await expect(liunianDetail(page)).toContainText('天剋地沖（日剋歲）');
    await expect(liunianDetail(page)).toContainText('反吟');
    await expect(liunianDetail(page)).not.toContainText('天剋地沖（歲剋日）');
    for (const forbidden of ['吉', '凶', '喜忌', '用神']) {
      await expect(liunianDetail(page)).not.toContainText(forbidden);
    }

    expect(chartRequests.count()).toBe(0);
  });

  test('晚子時 2024-02-10 23:30：四柱甲辰 丙寅 乙巳 丙子，日主乙', async ({ page }) => {
    await openBaziPage(page);
    await fillBirthForm(page, CASE_LATE_ZI);
    await submitAndWaitForChart(page);
    expect(await readPillars(page)).toEqual(['甲辰', '丙寅', '乙巳', '丙子']);
    await expect(page.locator('section.pillars-panel .panel-head')).toContainText('日主');
    await expect(page.locator('section.pillars-panel .panel-head b')).toContainText('乙');
    await expect(page.locator('section.birth-summary')).toContainText('晚子時');
  });

  test('US4 #6：請求繞過前端檢查而缺性別時，後端回 BAZI_GENDER_REQUIRED 並標示性別欄', async ({
    page,
  }) => {
    await openBaziPage(page);
    await fillBirthForm(page, CASE_18_1);
    await rewriteChartRequest(page, (body) => {
      const rest = { ...body };
      delete rest.gender;
      return rest;
    });
    await submitAndWait(page);
    await expect(errorPanel(page)).toBeVisible();
    await expect(errorPanel(page)).toHaveAttribute('role', 'alert');
    await expect(errorPanel(page)).toContainText('請選擇性別');
    await expect(errorPanel(page)).toContainText('只用來決定大運順逆');
    const gender = page.locator('fieldset[data-field="gender"]');
    await expect(gender).toHaveAttribute('aria-invalid', 'true');
    await expect(page.locator('#birth-gender-error')).toContainText('請在「性別」選擇男或女。');
    await expect(chartView(page)).toHaveCount(0);
  });

  test('US4 #7：子時未指明午夜前後（繞過前端檢查）→ CAL_ZI_HOUR_UNSPECIFIED 並標示子時欄', async ({
    page,
  }) => {
    await openBaziPage(page);
    await fillBirthForm(page, { ...CASE_18_1, time: undefined, shichen: '0', ziPart: 'early' });
    await rewriteChartRequest(page, (body) => ({
      ...body,
      time: { precision: 'shichen', branch: 0, zi_part: null },
    }));
    await submitAndWait(page);
    await expect(errorPanel(page)).toContainText('子時需要指明午夜前後');
    await expect(page.locator('fieldset[data-field="zi_part"]')).toHaveAttribute(
      'aria-invalid',
      'true',
    );
    await expect(page.locator('#birth-zi-part-error')).toContainText(
      '請選擇出生在午夜前，還是午夜後。',
    );
  });

  test('US4 #7：不存在的日期（真實輸入 1990-02-30）→ 中文說明且不回顯輸入', async ({ page }) => {
    await openBaziPage(page);
    await fillBirthForm(page, { ...CASE_18_1, month: '2', day: '30' });
    await submitAndWait(page);
    await expect(errorPanel(page)).toBeVisible();
    const text = await errorPanel(page).innerText();
    expect(text).not.toContain('1990');
    expect(text).not.toContain('10:30');
    expect(text).not.toMatch(/[A-Za-z]{4,}/);
    await expect(page.locator('fieldset[data-field="date"]')).toHaveAttribute(
      'aria-invalid',
      'true',
    );
  });

  test('US4 #7：重複的當地時刻（真實輸入）→ 讓使用者選較早或較晚，選後可排盤', async ({ page }) => {
    // America/New_York 2021-11-07 01:30 於夏令時間結束時出現兩次（tzdb 事實）。
    await openBaziPage(page);
    await fillBirthForm(page, {
      year: '2021',
      month: '11',
      day: '7',
      time: '01:30',
      timezone: 'America/New_York',
      gender: 'female',
    });
    await submitAndWait(page);
    await expect(errorPanel(page)).toBeVisible();
    const occurrence = page.locator('fieldset[data-field="occurrence"]');
    await expect(occurrence).toBeVisible();
    await expect(occurrence.getByRole('radio')).toHaveCount(2);
    await occurrence.getByRole('radio', { name: /較早一次/ }).check();
    await submitAndWaitForChart(page);
    await expect(errorPanel(page)).toHaveCount(0);
  });

  test('US4 #11：擴充集＋童子煞，擴充項目附中性說明，童子煞標「民間說法」', async ({ page }) => {
    await openBaziPage(page);
    await fillBirthForm(page, { ...CASE_18_1, extendedShensha: true, tongziSha: true });
    await submitAndWaitForChart(page);
    const shensha = page.locator('section[aria-labelledby="shensha-title"]');
    for (const name of ['學堂', '十惡大敗', '流霞', '弔客', '童子煞']) {
      const items = shensha.locator('[data-shensha-item]', {
        has: page.locator('[data-shensha-name]', { hasText: name }),
      });
      expect(await items.count()).toBeGreaterThan(0);
      for (const item of await items.all()) {
        await expect(item.locator('[data-shensha-note]')).toHaveText('傳統象徵說法，僅供文化參考');
      }
    }
    const tongzi = shensha.locator('[data-shensha-item]', {
      has: page.locator('[data-shensha-name]', { hasText: '童子煞' }),
    });
    await expect(tongzi).toHaveCount(2);
    for (const item of await tongzi.all()) {
      await expect(item).toContainText('民間說法');
    }
    // 擴充集另成立 4 項＋童子煞，核心 8 項不變（US2 #9、#10）。
    expect(await distinctShenshaNames(shensha)).toEqual(
      [...CORE_SHENSHA, '學堂', '十惡大敗', '流霞', '弔客', '童子煞'].sort(),
    );
  });
});
