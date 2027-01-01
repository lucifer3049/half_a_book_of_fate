/**
 * E2E 共用輔助（tasks T120～T122、T147、T161、T238、T326）。只操作畫面與觀察網路，不計算命盤；
 * 預期值一律由各測試檔從 spec 字面值抄寫。
 *
 * 測試資料皆為合成或素材案例：
 * - §18.1 示範命盤：1990-05-15 10:30、Asia/Taipei、男（spec US4 #1）。
 * - 晚子時：2024-02-10 23:30、Asia/Taipei、男（spec US1 #3）。
 * - 部分命盤（素材範例「阿哲」）：1996-06-18、時辰不詳、Asia/Taipei、男（spec US5 #1）。
 * - 候選命盤（立春交接日）：2024-02-04、時辰不詳、Asia/Taipei、男（spec US5 #2）。
 * - 候選命盤（交接日當天時鐘調整）：1993-04-04、時辰不詳、America/New_York、男（合成，CODE-001）。
 * - 只知時辰、時辰內時鐘調整：2024-11-03 丑時、America/New_York、男（合成，CODE-001）。
 * - 年界差異（立春前、春節後）：2025-01-30 12:00、Asia/Taipei、男（spec US7 #9）。
 * - 神煞擴充集：1984-09-17 12:00、Asia/Taipei、男（合成，spec US2 #15）。
 * - 隱私金絲雀：privacy.spec.ts 自訂的可辨識合成資料。
 *
 * 各測試檔註解中的「約定 §N」指 US5 頁面約定（文案、測試錨點與版面）的章節：
 * `specs/002-bazi-chart/contracts/ui-partial-candidates.md`。
 */
import { expect, type Locator, type Page, type Request } from '@playwright/test';

export const CHART_PATH = '/api/v1/bazi/chart';

export const PRO_SETTINGS_SUMMARY = '[data-testid="pro-settings"] > summary';

/** 出生時間組裡「知道幾點幾分？（選填）」那一行。 */
export const EXACT_CLOCK_SUMMARY = '[data-testid="exact-clock"] > summary';

/** 首次排盤含後端暖機，給較寬的等待時間。 */
export const CHART_TIMEOUT = 45_000;

/** 命盤出現後，各區塊在同一次畫面更新內就到齊；約定的元素等不到時提早失敗。 */
const RENDER_TIMEOUT = 2_000;

export interface BirthInput {
  year: string;
  month: string;
  day: string;
  /** `HH:MM`；省略時不填時間（只知時辰時改填 shichen，時辰不詳時改設 unknownTime）。 */
  time?: string | undefined;
  /** 時辰不詳：時間與時辰都不填。 */
  unknownTime?: boolean;
  /** 只知時辰：時辰選單的值，例如 `early_zi`（早子時）、`chou`（丑時）。 */
  shichen?: string;
  /** 出生地清單的完整名稱，例如「台中市」「紐約（美國）」。 */
  place?: string | undefined;
  /** 自行修改的經度；填好後仍選「不換成太陽時間」。 */
  longitude?: string;
  gender?: 'male' | 'female';
  tongziSha?: boolean;
}

export const CASE_18_1: BirthInput = {
  year: '1990',
  month: '5',
  day: '15',
  time: '10:30',
  place: '台北市',
  gender: 'male',
};

/** 只知時辰的 1988-04-25 卯時、台中市、男（spec US10 #1、#5；quickstart §5.7）。 */
export const CASE_US10: BirthInput = {
  year: '1988',
  month: '4',
  day: '25',
  shichen: 'mao',
  place: '台中市',
  gender: 'male',
};

/** 甲子 癸酉 甲寅 庚午：第十九輪新增的神煞成立九項，另有災煞（spec US2 #15）。 */
export const CASE_US2_15: BirthInput = {
  year: '1984',
  month: '9',
  day: '17',
  time: '12:00',
  place: '台北市',
  gender: 'male',
};

export const CASE_LATE_ZI: BirthInput = {
  year: '2024',
  month: '2',
  day: '10',
  time: '23:30',
  place: '台北市',
  gender: 'male',
};

export const CASE_HOUR_UNKNOWN: BirthInput = {
  year: '1996',
  month: '6',
  day: '18',
  unknownTime: true,
  place: '台北市',
  gender: 'male',
};

export const CASE_LICHUN_DAY: BirthInput = {
  year: '2024',
  month: '2',
  day: '4',
  unknownTime: true,
  place: '台北市',
  gender: 'male',
};

export const CASE_CLOCK_CHANGE_DAY: BirthInput = {
  year: '1993',
  month: '4',
  day: '4',
  unknownTime: true,
  place: '紐約（美國）',
  gender: 'male',
};

export const CASE_SHICHEN_CLOCK_CHANGE: BirthInput = {
  year: '2024',
  month: '11',
  day: '3',
  shichen: 'chou',
  place: '紐約（美國）',
  gender: 'male',
};

export const CASE_YEAR_BOUNDARY: BirthInput = {
  year: '2025',
  month: '1',
  day: '30',
  time: '12:00',
  place: '台北市',
  gender: 'male',
};

export async function openBaziPage(page: Page): Promise<void> {
  await page.goto('/bazi');
  await expect(page.getByRole('heading', { level: 1, name: '八字命盤' })).toBeVisible();
}

/** 在出生時間組填幾點幾分；原本收合的，填好後收回。 */
export async function chooseTime(page: Page, time: string): Promise<void> {
  const isOpen = (await page.getByTestId('exact-clock').getAttribute('open')) !== null;
  if (!isOpen) await openExactClock(page);
  await page.locator('#birth-time').fill(time);
  if (!isOpen) await page.locator(EXACT_CLOCK_SUMMARY).click();
}

export async function openExactClock(page: Page): Promise<void> {
  await page.locator(EXACT_CLOCK_SUMMARY).click();
  await expect(page.getByTestId('exact-clock')).toHaveAttribute('open');
}

export async function fillBirthForm(page: Page, input: BirthInput): Promise<void> {
  await page.locator('#birth-date').fill(`${input.year}/${input.month}/${input.day}`);
  const shichen = input.unknownTime ? 'unknown' : input.shichen;
  if (shichen !== undefined) {
    await page.locator('#birth-hour').selectOption(shichen);
  } else if (input.time !== undefined) {
    await chooseTime(page, input.time);
  }
  if (input.place !== undefined) await choosePlace(page, input.place);
  if (input.gender === 'male') {
    await page.getByRole('radio', { name: '男', exact: true }).check();
  } else if (input.gender === 'female') {
    await page.getByRole('radio', { name: '女', exact: true }).check();
  }
  await fillOptions(page, input);
}

export async function choosePlace(page: Page, name: string): Promise<void> {
  await page.getByRole('combobox', { name: '出生地', exact: true }).fill(name);
  await page.getByRole('option', { name, exact: true }).click();
}

/** 填對照選項內的欄位後收回；沒有要填的欄位就不展開。 */
async function fillOptions(page: Page, input: BirthInput): Promise<void> {
  const { longitude, tongziSha } = input;
  if (longitude === undefined && !tongziSha) return;
  await openComparisonOptions(page);
  if (longitude !== undefined) {
    await chooseOption(page, 'true_solar_time', 'on');
    await page.locator('#birth-longitude').fill(longitude);
    await chooseOption(page, 'true_solar_time', 'off');
  }
  if (tongziSha) {
    await openExpertSettings(page);
    await page.locator('#bazi-tongzi-sha').selectOption('on');
  }
  await page.locator(PRO_SETTINGS_SUMMARY).click();
}

/** 對照選項四題的單選。 */
export function optionRadio(page: Page, setting: string, value: string): Locator {
  return page.locator(`input[name="${setting}"][value="${value}"]`);
}

export async function chooseOption(page: Page, setting: string, value: string): Promise<void> {
  await optionRadio(page, setting, value).check();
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

/** 比對畫面文案；空白與換行屬排版，不計（與 US5 的元件測試相同）。 */
export async function expectText(target: Locator, ...expected: string[]): Promise<void> {
  const squash = (text: string | null) => (text ?? '').replace(/\s+/g, '');
  for (const text of expected) {
    await expect.poll(async () => squash(await target.textContent())).toContain(squash(text));
  }
}

/** 命盤區的載入與完成宣告；表單的讀取結果另有自己的朗讀區（ui-easy-input §4）。 */
export function chartAnnouncement(page: Page): Locator {
  return page.getByRole('region', { name: '命盤', exact: true }).getByRole('status');
}

/** 部分判定說明（約定 §2）；候選命盤兩張各有一則，以所屬的那一張為範圍。 */
export function partialNotice(scope: Page | Locator): Locator {
  return scope.getByTestId('partial-notice');
}

/** 候選命盤的其中一張（約定 §5）；兩張的區塊同名，讀取時以它為範圍。 */
export function candidateChart(
  page: Page,
  condition: 'before_transition' | 'after_transition',
): Locator {
  return page.locator(`[data-testid="candidate-chart"][data-condition="${condition}"]`);
}

/** 標題編號所屬的區塊；候選命盤的編號帶 `before-`／`after-` 前綴，分得出是哪一張（約定 §5）。 */
export function sectionOf(page: Page, titleId: string): Locator {
  return page.locator(`#${titleId}`).locator('xpath=ancestor::section[1]');
}

/** 排出部分命盤，並等到缺柱的說明出現。 */
export async function showPartialChart(page: Page): Promise<void> {
  await openBaziPage(page);
  await fillBirthForm(page, CASE_HOUR_UNKNOWN);
  await submitAndWaitForChart(page);
  await expect(partialNotice(page)).toBeVisible({ timeout: RENDER_TIMEOUT });
}

/** 排出候選命盤，並等到兩張都出現。 */
export async function showCandidateCharts(page: Page, input = CASE_LICHUN_DAY): Promise<void> {
  await openBaziPage(page);
  await fillBirthForm(page, input);
  await submitAndWaitForChart(page);
  await expect(page.getByTestId('candidate-chart')).toHaveCount(2, { timeout: RENDER_TIMEOUT });
}

/** 四柱表依年、月、日、時順序讀出干支（只讀畫面文字）；無法判定的柱不列。 */
export async function readPillars(scope: Page | Locator): Promise<string[]> {
  const rows = scope.locator('table.pillars-table tbody tr');
  const stems = await rows.nth(1).locator('td .ganzhi-char').allInnerTexts();
  const branches = await rows.nth(2).locator('td .ganzhi-char').allInnerTexts();
  return stems.map((stem, i) => `${stem.trim()}${(branches[i] ?? '').trim()}`);
}

/** 四柱下方的「當步大運與流年」（ui-content §12）；候選命盤每張各一塊。 */
export function currentLuck(scope: Page | Locator): Locator {
  return scope.locator('section[aria-labelledby$="current-luck-title"]');
}

/** 「當步大運與流年」的一格。 */
export function luckCard(scope: Page | Locator, column: 'dayun' | 'liunian'): Locator {
  return currentLuck(scope).locator(`[data-luck="${column}"]`);
}

/** 大運表各步（不含童限列）的干支；大運與流年沒有展開時先點開。 */
export async function readDayunSteps(scope: Page | Locator): Promise<string[]> {
  await openFolds(scope, 'luck');
  const heads = scope.locator('table.dayun__table tbody tr[data-step] th');
  return (await heads.allInnerTexts()).map((text) => text.trim());
}

export function liunianDetail(scope: Page | Locator): Locator {
  return scope.getByTestId('liunian-detail');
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

export async function openComparisonOptions(page: Page): Promise<void> {
  await page.locator(PRO_SETTINGS_SUMMARY).click();
  await expect(page.getByTestId('pro-settings')).toHaveAttribute('open');
}

/** 展開流派細項；對照選項須已展開。 */
export async function openExpertSettings(page: Page): Promise<void> {
  await page.getByTestId('expert-settings').locator('> summary').click();
  await expect(page.getByTestId('expert-settings')).toHaveAttribute('open');
}

/** 命盤可展開的區塊（ui-content §1 第 5～13 列，含 5-1）。 */
export type FoldName =
  | 'luck'
  | 'support'
  | 'elements'
  | 'commander'
  | 'ten-gods'
  | 'relations'
  | 'geju'
  | 'auxiliary'
  | 'basics'
  | 'advanced';

export function foldOf(scope: Page | Locator, name: FoldName): Locator {
  return scope.locator(`details[data-section="${name}"]`);
}

/** 點開命盤的區塊；已經展開的不動。 */
export async function openFolds(scope: Page | Locator, ...names: FoldName[]): Promise<void> {
  for (const name of names) {
    const fold = foldOf(scope, name);
    if ((await fold.getAttribute('open')) === null) await fold.locator('> summary').click();
    await expect(fold).toHaveAttribute('open');
  }
}

/** 四柱表的「展開長生、納音、神煞等細項」。 */
export function pillarDetailsButton(scope: Page | Locator): Locator {
  return scope.locator('section.pillars-panel button[aria-expanded]');
}

/** 展開頁面上所有收合區（幾點幾分、對照選項、流派細項、命盤各區塊、四柱表細項與說明），檢查收起來的內容。 */
export async function expandAll(page: Page): Promise<void> {
  await page.locator('details').evaluateAll((all) => {
    for (const details of all) (details as HTMLDetailsElement).open = true;
  });
  for (const button of await pillarDetailsButton(page).all()) {
    if ((await button.getAttribute('aria-expanded')) === 'false') await button.click();
  }
}

/** 邊界旗標的受影響欄位，收在各旗標的「哪些內容可能不同」（T221a）。 */
export function affectedFields(page: Page): Locator {
  return page.locator('[data-flag] details [data-testid="affected-field"]');
}

/** 選「全部」後流年清單列出整個範圍，再選年份；兩者都只在本機切換。沒有展開時先點開。 */
export async function chooseYear(scope: Page | Locator, year: string): Promise<void> {
  await openFolds(scope, 'luck');
  await scope.getByRole('radio', { name: '全部', exact: true }).check();
  await scope.getByLabel('選擇流年').selectOption(year);
}

/** 請求期間留在畫面上的舊命盤標示（US7 #10）。 */
export function previousSettingsNote(page: Page): Locator {
  return page.getByTestId('previous-settings-note');
}

/** 攔住下一次命盤請求，呼叫 `release` 才送往後端；之後的請求照常。 */
export async function holdNextChartRequest(page: Page): Promise<{ release: () => void }> {
  let release: () => void = () => undefined;
  const released = new Promise<void>((resolve) => (release = resolve));
  await page.route(
    `**${CHART_PATH}`,
    async (route) => {
      await released;
      // 已被較新的請求中止時，瀏覽器不再需要這個回應。
      await route.continue().catch(() => undefined);
    },
    { times: 1 },
  );
  return { release };
}

/** 版本摘要中某一項採用設定的值。 */
export function appliedSetting(page: Page, name: string): Locator {
  return page
    .locator('section.version dl > div')
    .filter({ has: page.locator('dt').getByText(name, { exact: true }) })
    .locator('dd');
}

/** 四柱表下方的神煞說明（ui-content §11），每一項是一個 `<details>`；隨四柱表的細項顯示。 */
export function shenshaNotes(scope: Page | Locator): Locator {
  return scope.getByTestId('shensha-notes');
}

export interface LayoutReport {
  viewportWidth: number;
  pageScrollWidth: number;
  offenders: string[];
}

export async function layoutReport(page: Page): Promise<LayoutReport> {
  return page.evaluate(() => {
    const root = document.documentElement;
    const viewportWidth = root.clientWidth;
    const offenders: string[] = [];
    const insideScroller = (el: Element): boolean => {
      for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
        const overflowX = getComputedStyle(p).overflowX;
        if (overflowX === 'auto' || overflowX === 'scroll') return true;
      }
      return false;
    };
    for (const el of Array.from(document.body.querySelectorAll('*'))) {
      const style = getComputedStyle(el);
      if (style.display === 'none' || style.visibility === 'hidden') continue;
      if (el.closest('.sr-only')) continue;
      const rect = el.getBoundingClientRect();
      if (rect.width === 0 || rect.height === 0) continue;
      if (insideScroller(el)) continue;
      if (rect.right > viewportWidth + 1 || rect.left < -1) {
        const name = `${el.tagName.toLowerCase()}${el.id ? `#${el.id}` : ''}.${String(
          el.getAttribute('class') ?? '',
        )}`;
        offenders.push(`${name} [${Math.round(rect.left)}, ${Math.round(rect.right)}]`);
      }
    }
    return { viewportWidth, pageScrollWidth: root.scrollWidth, offenders };
  });
}

/**
 * 只放大文字、不放大版面，像瀏覽器的「只縮放文字」；`factor` 為 1 時縮回原本的大小。
 * 全部讀完才改，字級不會隨上層重複放大。
 */
export async function scaleText(page: Page, factor: number): Promise<void> {
  await page.evaluate((factor) => {
    const elements = Array.from(document.body.querySelectorAll<HTMLElement>('*'));
    for (const el of elements) el.style.fontSize = '';
    if (factor === 1) return;
    const scaled = elements.map(
      (el) => [el, factor * parseFloat(getComputedStyle(el).fontSize)] as const,
    );
    for (const [el, size] of scaled) el.style.fontSize = `${size}px`;
  }, factor);
}

/** 超出自己的資料格（含四柱表的格子與「當步大運與流年」的兩格），或被外框裁掉的文字；看不見的，以及在容器內捲動的不算。 */
export async function cutTexts(page: Page): Promise<string[]> {
  return page.evaluate(() => {
    const isOutside = (text: DOMRect, box: DOMRect) =>
      text.left < box.left - 1 ||
      text.right > box.right + 1 ||
      text.top < box.top - 1 ||
      text.bottom > box.bottom + 1;
    const cut: string[] = [];
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
      const node = walker.currentNode;
      const parent = node.parentElement!;
      const isShown = parent.checkVisibility({ visibilityProperty: true, opacityProperty: true });
      if (!node.textContent!.trim() || !isShown || parent.closest('.sr-only')) continue;
      const range = document.createRange();
      range.selectNodeContents(node);
      const text = range.getBoundingClientRect();
      for (let box = parent; box !== document.body; box = box.parentElement!) {
        const { overflowX } = getComputedStyle(box);
        if (overflowX === 'auto' || overflowX === 'scroll') break;
        const isBound =
          box.matches('.facts > div, .pillars-table :is(th, td), [data-luck]') ||
          overflowX === 'hidden' ||
          overflowX === 'clip';
        if (isBound && isOutside(text, box.getBoundingClientRect())) {
          cut.push(`${node.textContent!.trim()}（${box.className || box.tagName}）`);
          break;
        }
      }
    }
    return cut;
  });
}
