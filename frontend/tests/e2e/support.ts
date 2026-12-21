/**
 * E2E 共用輔助（tasks T120～T122）。只操作畫面與觀察網路，不計算命盤；
 * 預期值一律由各測試檔從 spec 字面值抄寫。
 *
 * 測試資料皆為合成或素材案例：
 * - §18.1 示範命盤：1990-05-15 10:30、Asia/Taipei、男（spec US4 #1）。
 * - 晚子時：2024-02-10 23:30、Asia/Taipei、男（spec US1 #3）。
 * - 隱私金絲雀：privacy.spec.ts 自訂的可辨識合成資料。
 */
import { expect, type Locator, type Page, type Request } from '@playwright/test';

export const CHART_PATH = '/api/v1/bazi/chart';

/** 首次排盤含後端暖機，給較寬的等待時間。 */
export const CHART_TIMEOUT = 45_000;

export interface BirthInput {
  year: string;
  month: string;
  day: string;
  /** `HH:MM`；省略時不填時間（只知時辰時改填 shichen）。 */
  time?: string | undefined;
  /** 只知時辰：0（子）～11（亥）。 */
  shichen?: string;
  ziPart?: 'early' | 'late';
  timezone: string;
  longitude?: string;
  gender?: 'male' | 'female';
  extendedShensha?: boolean;
  tongziSha?: boolean;
}

export const CASE_18_1: BirthInput = {
  year: '1990',
  month: '5',
  day: '15',
  time: '10:30',
  timezone: 'Asia/Taipei',
  gender: 'male',
};

export const CASE_LATE_ZI: BirthInput = {
  year: '2024',
  month: '2',
  day: '10',
  time: '23:30',
  timezone: 'Asia/Taipei',
  gender: 'male',
};

export async function openBaziPage(page: Page): Promise<void> {
  await page.goto('/bazi');
  await expect(page.getByRole('heading', { level: 1, name: '八字命盤' })).toBeVisible();
}

export async function fillBirthForm(page: Page, input: BirthInput): Promise<void> {
  await page.locator('#birth-year').fill(input.year);
  await page.locator('#birth-month').fill(input.month);
  await page.locator('#birth-day').fill(input.day);
  if (input.shichen !== undefined) {
    await page.getByRole('radio', { name: '只知時辰' }).check();
    await page.locator('#birth-shichen').selectOption(input.shichen);
    if (input.ziPart === 'early') {
      await page.getByRole('radio', { name: '早子時（午夜後）' }).check();
    } else if (input.ziPart === 'late') {
      await page.getByRole('radio', { name: '晚子時（午夜前）' }).check();
    }
  } else if (input.time !== undefined) {
    await page.locator('#birth-time').fill(input.time);
  }
  const timezone = page.getByRole('combobox', { name: '出生地時區（IANA）' });
  await timezone.fill(input.timezone);
  await timezone.press('Escape');
  if (input.longitude !== undefined) {
    await page.locator('#birth-longitude').fill(input.longitude);
  }
  if (input.gender === 'male') {
    await page.getByRole('radio', { name: '男', exact: true }).check();
  } else if (input.gender === 'female') {
    await page.getByRole('radio', { name: '女', exact: true }).check();
  }
  if (input.extendedShensha || input.tongziSha) {
    await page.locator('summary.adv-summary').click();
    if (input.extendedShensha) {
      await page.locator('#bazi-shensha-set').selectOption('extended');
    }
    if (input.tongziSha) {
      await page.locator('#bazi-tongzi-sha').check();
    }
  }
}

export function submitButton(page: Page): Locator {
  return page.getByRole('button', { name: '排出八字' });
}

export function chartView(page: Page): Locator {
  return page.locator('.chart-view');
}

export function errorPanel(page: Page): Locator {
  return page.locator('.error-panel');
}

/** 送出並等待後端回應；回傳該次命盤請求。 */
export async function submitAndWait(page: Page): Promise<Request> {
  const requestPromise = page.waitForRequest(
    (request) => new URL(request.url()).pathname === CHART_PATH,
  );
  const responsePromise = page.waitForResponse(
    (response) => new URL(response.url()).pathname === CHART_PATH,
    { timeout: CHART_TIMEOUT },
  );
  await submitButton(page).click();
  const request = await requestPromise;
  await responsePromise;
  return request;
}

export async function submitAndWaitForChart(page: Page): Promise<Request> {
  const request = await submitAndWait(page);
  await expect(chartView(page)).toBeVisible({ timeout: CHART_TIMEOUT });
  return request;
}

/** 四柱表依年、月、日、時順序讀出干支（只讀畫面文字）。 */
export async function readPillars(page: Page): Promise<string[]> {
  const rows = page.locator('table.pillars-table tbody tr');
  const stems = await rows.nth(1).locator('.ganzhi-char').allInnerTexts();
  const branches = await rows.nth(2).locator('.ganzhi-char').allInnerTexts();
  return stems.map((stem, i) => `${stem.trim()}${(branches[i] ?? '').trim()}`);
}

/** 大運表各步（不含童限列）的干支。 */
export async function readDayunSteps(page: Page): Promise<string[]> {
  const heads = page.locator('table.dayun__table tbody tr[data-step] th');
  return (await heads.allInnerTexts()).map((text) => text.trim());
}

export function liunianDetail(page: Page): Locator {
  return page.getByTestId('liunian-detail');
}

/** 只監看命盤端點的請求，用來確認顯示切換不送出請求。 */
export function watchChartRequests(page: Page): { count: () => number } {
  let count = 0;
  page.on('request', (request) => {
    if (new URL(request.url()).pathname === CHART_PATH) count += 1;
  });
  return { count: () => count };
}

/** 以 route 改寫已送出的請求本文，模擬「請求繞過前端檢查」。 */
export async function rewriteChartRequest(
  page: Page,
  rewrite: (body: Record<string, unknown>) => Record<string, unknown>,
): Promise<void> {
  await page.route(`**${CHART_PATH}`, async (route) => {
    const original = route.request().postData() ?? '{}';
    const body = JSON.parse(original) as Record<string, unknown>;
    await route.continue({ postData: JSON.stringify(rewrite(body)) });
  });
}
