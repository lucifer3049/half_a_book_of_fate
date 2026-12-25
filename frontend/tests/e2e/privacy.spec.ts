/**
 * 隱私與 CSP（tasks T122；FR-069；SC-019；US4 #10；OD-03；R-16）。
 * 以可辨識的合成金絲雀出生資料（1987-11-23 04:56、經度 121.4321、女）走完整流程後檢查：
 * - 金絲雀不得出現在網址（路徑、查詢、片段）、history.state、localStorage、sessionStorage、
 *   IndexedDB、cookie、主控台；只可出現在對 `/api/v1/bazi/chart` 的請求本文。
 * - 其他所有請求的網址與本文都不含金絲雀，且全為同源（沒有第三方、分析或 Google Fonts）。
 * - 在 `vite preview` 套用的 CSP 下，`securitypolicyviolation` 事件為 0。
 * - 重新整理後表單與命盤都清空（Edge Cases「頁面重新整理或離開」），幾點幾分那一行也收回（T326）。
 */
import { expect, test } from '@playwright/test';
import {
  CHART_PATH,
  type BirthInput,
  chartView,
  chooseOption,
  chooseTime,
  chooseYear,
  fillBirthForm,
  liunianDetail,
  openBaziPage,
  openComparisonOptions,
  openExactClock,
  submitAndWaitForChart,
} from './support';

/** 合成金絲雀：非真實個人資料，只為了能在各處被辨識。 */
const CANARY: BirthInput = {
  year: '1987',
  month: '11',
  day: '23',
  time: '04:56',
  place: '台北市',
  longitude: '121.4321',
  gender: 'female',
};

/** 金絲雀在網址、儲存、主控台與其他請求中可能的樣式。 */
const CANARY_TOKENS = [
  ...['1987', '11-23', '11/23', '04:56', '4:56', '0456', '121.4321', '4321', 'female'],
  ...['台北市', '臺北市'],
];

function canaryHits(text: string | null | undefined): string[] {
  if (!text) return [];
  const decoded = (() => {
    try {
      return decodeURIComponent(text);
    } catch {
      return text;
    }
  })();
  return CANARY_TOKENS.filter((token) => text.includes(token) || decoded.includes(token));
}

interface SeenRequest {
  url: string;
  method: string;
  postData: string | null;
}

test('US4 #10：金絲雀只出現在命盤請求本文，CSP 違規為 0', async ({ page, context, baseURL }) => {
  const origin = new URL(baseURL ?? '').origin;
  const requests: SeenRequest[] = [];
  const consoleTexts: string[] = [];
  const navigatedUrls: string[] = [];

  page.on('request', (request) => {
    requests.push({ url: request.url(), method: request.method(), postData: request.postData() });
  });
  page.on('console', (message) => consoleTexts.push(`${message.type()}: ${message.text()}`));
  page.on('pageerror', (error) => consoleTexts.push(`pageerror: ${error.message}`));
  page.on('framenavigated', (frame) => navigatedUrls.push(frame.url()));
  await page.addInitScript(() => {
    const w = window as unknown as { __cspViolations: string[] };
    w.__cspViolations = [];
    document.addEventListener('securitypolicyviolation', (event) => {
      w.__cspViolations.push(`${event.effectiveDirective} ${event.blockedURI}`);
    });
  });

  const navigation = await page.goto('/bazi');
  // 對照組：確認頁面確實套用了 CSP，否則違規數為 0 沒有意義。
  expect(navigation?.headers()['content-security-policy'] ?? '').toContain("font-src 'self'");
  await expect(page.getByRole('heading', { level: 1, name: '八字命盤' })).toBeVisible();

  await fillBirthForm(page, CANARY);
  const chartRequest = await submitAndWaitForChart(page);
  await chooseYear(page, '2006');
  await expect(liunianDetail(page)).toContainText('2006');
  await page.mouse.wheel(0, 20_000);
  // 幾點幾分那一行是否展開也不保存（data-model §2.28）：展開後才檢查儲存與重新整理。
  await openExactClock(page);
  await expect(page.locator('#birth-time')).toHaveValue('04:56');

  // 對照組：金絲雀確實在命盤請求本文中（否則下列「不出現」的檢查沒有意義）。
  const chartBody = JSON.parse(chartRequest.postData() ?? '{}') as Record<string, unknown>;
  expect(chartBody.gregorian_date).toEqual({ year: 1987, month: 11, day: 23 });
  expect(chartBody.time).toMatchObject({ precision: 'minute', hour: 4, minute: 56 });
  expect(chartBody.longitude).toBe(121.4321);
  expect(chartBody.gender).toBe('female');
  expect(chartRequest.method()).toBe('POST');
  expect(chartRequest.url()).toBe(`${origin}${CHART_PATH}`);

  // 網址（路徑、查詢、片段）與 history.state。
  for (const url of [...navigatedUrls, page.url()]) {
    expect(canaryHits(url), `網址 ${url}`).toEqual([]);
  }
  expect(new URL(page.url()).search).toBe('');
  expect(new URL(page.url()).hash).toBe('');
  const historyState = await page.evaluate(() => JSON.stringify(history.state));
  expect(canaryHits(historyState), 'history.state').toEqual([]);

  // 瀏覽器儲存：完全沒有寫入。
  const storage = await page.evaluate(async () => {
    const dump = (store: Storage) =>
      Array.from({ length: store.length }, (_, i) => {
        const key = store.key(i) ?? '';
        return `${key}=${store.getItem(key) ?? ''}`;
      });
    const databases = typeof indexedDB.databases === 'function' ? await indexedDB.databases() : [];
    return {
      local: dump(localStorage),
      session: dump(sessionStorage),
      indexedDb: databases.map((db) => db.name ?? ''),
      documentCookie: document.cookie,
    };
  });
  expect(storage.local).toEqual([]);
  // sessionStorage 只允許 vue-router 的捲動位置快取（`vue-router:scroll`，不含出生資料）。
  expect(storage.session.every((entry) => entry.startsWith('vue-router:scroll='))).toBe(true);
  expect(canaryHits(storage.session.join('\n')), 'sessionStorage').toEqual([]);
  test.info().annotations.push({
    type: 'session-storage',
    description: storage.session.join(' | ') || '(empty)',
  });
  expect(storage.indexedDb).toEqual([]);
  expect(storage.documentCookie).toBe('');
  expect(await context.cookies()).toEqual([]);

  // 主控台。
  const consoleHits = consoleTexts.filter((text) => canaryHits(text).length > 0);
  expect(consoleHits, '主控台含金絲雀').toEqual([]);

  // 所有請求：只有一筆命盤請求帶金絲雀；其餘網址與本文都不含金絲雀，且全為同源。
  const chartRequests = requests.filter((r) => new URL(r.url).pathname === CHART_PATH);
  expect(chartRequests).toHaveLength(1);
  expect(canaryHits(chartRequests[0]?.url)).toEqual([]);
  const others = requests.filter((r) => new URL(r.url).pathname !== CHART_PATH);
  for (const request of others) {
    expect(canaryHits(request.url), `請求網址 ${request.url}`).toEqual([]);
    expect(canaryHits(request.postData), `請求本文 ${request.url}`).toEqual([]);
    expect(new URL(request.url).origin, `非同源請求 ${request.url}`).toBe(origin);
  }
  const fontHosts = requests.filter((r) => /fonts\.(googleapis|gstatic)\.com/.test(r.url));
  expect(fontHosts).toEqual([]);

  // 金絲雀實際出現位置（記錄用）：請求本文以外，只在畫面上的命盤內容。
  const locations = requests
    .filter((r) => canaryHits(r.postData).length > 0 || canaryHits(r.url).length > 0)
    .map((r) => `request ${r.method} ${new URL(r.url).pathname}`);
  const screenHits = canaryHits(await page.locator('body').innerText());
  if (screenHits.length > 0) locations.push(`screen: ${screenHits.join(', ')}`);
  test.info().annotations.push({ type: 'canary-locations', description: locations.join(' | ') });
  expect(locations.filter((l) => l.startsWith('request'))).toEqual([`request POST ${CHART_PATH}`]);

  // CSP 違規。
  const violations = await page.evaluate(
    () => (window as unknown as { __cspViolations: string[] }).__cspViolations,
  );
  expect(violations).toEqual([]);
  const cspConsole = consoleTexts.filter((text) => /Content Security Policy/i.test(text));
  expect(cspConsole).toEqual([]);

  // 重新整理後只剩空白表單：輸入與命盤只存在頁面記憶體。
  await page.reload();
  await expect(page.getByRole('heading', { level: 1, name: '八字命盤' })).toBeVisible();
  await expect(page.locator('#birth-date')).toHaveValue('');
  await expect(page.locator('#birth-hour')).toHaveValue('');
  await expect(page.locator('#birth-time')).toHaveValue('');
  await expect(page.getByTestId('exact-clock')).not.toHaveAttribute('open');
  await expect(page.locator('#birth-place')).toHaveValue('');
  // 沒有經度就不顯示經度欄；選了太陽時間再看，也是空的。
  await expect(page.locator('#birth-longitude')).toHaveCount(0);
  await openComparisonOptions(page);
  await chooseTime(page, '12:00');
  await chooseOption(page, 'true_solar_time', 'on');
  await expect(page.locator('#birth-longitude')).toHaveValue('');
  await expect(page.getByRole('radio', { name: '女', exact: true })).not.toBeChecked();
  await expect(chartView(page)).toHaveCount(0);
  expect(canaryHits(page.url())).toEqual([]);
  const afterReload = await page.evaluate(
    () => (window as unknown as { __cspViolations: string[] }).__cspViolations,
  );
  expect(afterReload).toEqual([]);
});

for (const { place, name, timezone, longitude } of [
  // GeoNames 1668399：120.6839°E，取兩位小數。
  { place: '台中市', name: /[台臺]中/, timezone: 'Asia/Taipei', longitude: 120.68 },
  { place: '東京（日本）', name: /東京|日本/, timezone: 'Asia/Tokyo', longitude: null },
]) {
  test(`US9 #2、#5：出生地名稱「${place}」不送出，也不寫入網址與瀏覽器儲存`, async ({ page }) => {
    const sent: string[] = [];
    page.on('request', (request) => {
      sent.push(decodeURIComponent(request.url()), request.postData() ?? '');
    });
    await openBaziPage(page);
    await fillBirthForm(page, {
      year: '1988',
      month: '4',
      day: '25',
      time: '06:30',
      place,
      gender: 'male',
    });
    const request = await submitAndWaitForChart(page);
    const body = JSON.parse(request.postData() ?? '{}') as Record<string, unknown>;
    expect(body.timezone).toBe(timezone);
    expect(body.longitude).toBe(longitude);
    const stored = await page.evaluate(() =>
      JSON.stringify([{ ...localStorage }, { ...sessionStorage }, history.state, document.cookie]),
    );
    for (const text of [...sent, stored, decodeURIComponent(page.url())]) {
      expect(text).not.toMatch(name);
    }
  });
}
