/**
 * 響應式版面（tasks T121、T147、T149、T161、T326、T335、T336、T340、T341、T378；FR-060、FR-067、FR-068；
 * SC-018、SC-032、SC-033；US4 #9、#12、#13、#15，US5 #8、#10）。
 * 360 px 與 1280 px 下，空白表單、表單錯誤、完整命盤（含大運與流年明細）、部分命盤與
 * 候選命盤（含歸屬未定段）、錯誤畫面，收合區收起與展開時都沒有整頁水平捲動；除了自身可水平捲動的
 * 容器（寬表格）內部，任何可見元素都不超出視窗。
 * 候選命盤與未定段的兩種可能：1280 px 左右並列、360 px 依序排列（約定 §6）。
 * 第一眼就要看得到的內容（約定 §6）：十神計數表與 1280 px 單張命盤的大運表不必水平捲動；五行
 * 分佈各列長條的滿格寬度相同；1920 px 的候選命盤每欄夠寬、標題不顯示第二次；固定列不蓋到卡片。
 * 1920 px 的候選命盤再次排盤時，頁面不左右跳動：請求進行中隱藏舊命盤（FR-063），寬度不變。
 * 選了一步大運（FR-089～FR-091）：四柱表仍不必捲動，事件與通根欄不撐寬頁面。
 * 當步大運與流年（ui-content §12）：320、360、1280 px 與文字放大到兩倍時，文字不超出兩格，也沒有整頁水平
 * 捲動；候選命盤並列時，兩張的這一塊同高，只有一張有這一塊時，後面的區塊仍對齊。
 * 候選命盤並列時，兩張四柱表都有的列一樣高，內容變矮時跟著變矮；依序排列時各列維持自己的高度。
 * 從候選命盤改排另一個生日時，沒有頁面錯誤。
 * 360、320 px 只把文字放大到兩倍時，沒有整頁水平捲動，五行分佈與十神透藏狀態不超出區塊（FR-067）；
 * 320～1280 px 選了交運年，文字 1、1.5、2 倍時，資料格的文字不超出格子、不被裁掉，也沒有整頁水平捲動；
 * 日期時間與年齡占滿一整列、仍然放不下時才換行。整頁的日期時間，一整行放得下就寫在一行，放不下時斷在
 * 日期與時刻之間；平常字級另外檢查格子最窄的一段寬度，以及句子與標題裡的日期時間。
 * 對真實後端執行；§18.1 案例抄自 spec US4 #1，部分與候選命盤抄自 US5 #1、#2；最寬的大運表另用
 * 兩個合成日期，不同行數的列用 US5 #10 的兩個日期，較寬的日期另用一個合成的出生時刻；時辰內遇到中氣
 * 交接的是 2024 雨水當天（US3 #15 的參考時刻 12:13）。
 */
import { expect, test, type Locator, type Page } from '@playwright/test';
import {
  CASE_18_1,
  CASE_HOUR_UNKNOWN,
  CASE_CLOCK_CHANGE_DAY,
  CASE_LICHUN_DAY,
  CASE_US2_15,
  CASE_YEAR_BOUNDARY,
  CHART_PATH,
  CHART_TIMEOUT,
  affectedFields,
  candidateChart,
  chartView,
  chooseTime,
  chooseYear,
  currentLuck,
  cutTexts,
  errorPanel,
  expandAll,
  expectText,
  fillBirthForm,
  foldOf,
  holdNextChartRequest,
  layoutReport,
  liunianDetail,
  luckCard,
  openComparisonOptions,
  openBaziPage,
  openFolds,
  partialNotice,
  pillarDetailsButton,
  previousSettingsNote,
  rewriteChartRequest,
  scaleText,
  sectionOf,
  showCandidateCharts,
  showPartialChart,
  submitAndWait,
  submitAndWaitForChart,
  submitButton,
  type FoldName,
} from './support';

async function expectNoHorizontalOverflow(page: Page, state: string): Promise<void> {
  await expectWithinViewport(page, `${state}（收合）`);
  await expandAll(page);
  await expectWithinViewport(page, `${state}（展開）`);
}

async function expectWithinViewport(page: Page, state: string): Promise<void> {
  const report = await layoutReport(page);
  expect(report.pageScrollWidth, `${state}：整頁水平捲動`).toBeLessThanOrEqual(
    report.viewportWidth,
  );
  expect(report.offenders, `${state}：超出視窗的元素`).toEqual([]);
}

for (const width of [360, 1280]) {
  test.describe(`${width} px（T121）`, () => {
    test.use({ viewport: { width, height: 900 } });

    test('空白表單、讀取結果與表單錯誤', async ({ page }) => {
      await openBaziPage(page);
      await expectNoHorizontalOverflow(page, '空白表單');
      // 欄位下方最長的文字，以及兩層選項全部顯示時（T238；FR-076、FR-077）。
      await page.locator('input[name="calendar"][value="lunar"]').check();
      await page.locator('#birth-leap-month').check();
      await page.locator('#birth-date').fill('1987年12月30日');
      await chooseTime(page, '23:30');
      await page.locator('#birth-place').fill('大阪');
      await expect(page.locator('input[name="shensha_set"][value="extended"]')).toBeChecked();
      await page.locator('input[name="true_solar_time"][value="on"]').check();
      await expect(page.locator('#birth-longitude')).toBeVisible();
      await expect(page.locator('#bazi-tongzi-sha')).toBeVisible();
      await expectWithinViewport(page, '讀取結果與兩層選項');
      await page.reload();
      await submitButton(page).click();
      await expect(page.locator('.birth .field-error').first()).toBeVisible();
      await expectNoHorizontalOverflow(page, '表單錯誤');
    });

    test('出生時間：每個選項的完整文字都放得下（T248；FR-076）', async ({ page }) => {
      await openBaziPage(page);
      // 瀏覽器自己算出的寬度：放得下最長的選項，含箭頭與內距。
      const [needed, actual] = await page.locator('#birth-hour').evaluate((el) => {
        const natural = el.cloneNode(true) as HTMLElement;
        natural.style.cssText = 'position: absolute; width: max-content; max-width: none';
        el.after(natural);
        const width = natural.getBoundingClientRect().width;
        natural.remove();
        return [width, el.getBoundingClientRect().width];
      });
      expect(needed).toBeLessThanOrEqual(actual!);
    });

    test('完整命盤（大運與流年明細）', async ({ page }) => {
      await openBaziPage(page);
      await fillBirthForm(page, CASE_18_1);
      await submitAndWaitForChart(page);
      await chooseYear(page, '1994');
      await expect(liunianDetail(page)).toContainText('1994 年・甲戌');
      const guide = page.locator('.pillars-tools summary');
      await guide.focus();
      await guide.press('Enter');
      await expect(page.locator('.pillars-tools dl')).toContainText('十二長生');
      await guide.press('Space');
      await expect(page.locator('.pillars-tools dl')).toBeHidden();
      if (width === 360) {
        const first = page.locator('.dayun__table tbody th').first();
        const before = await edgesOf(first);
        await page.locator('.dayun__scroll').evaluate((el) => (el.scrollLeft = el.scrollWidth));
        expect(Math.abs((await edgesOf(first)).left - before.left)).toBeLessThanOrEqual(1);
      }
      await expect(affectedFields(page).first()).toBeHidden();
      await expectNoHorizontalOverflow(page, '完整命盤');
      await expect(affectedFields(page).first()).toBeVisible();
      // 寬表格只在自身容器內捲動，容器本身可用（寬度不為 0）。
      for (const box of await page.locator('.table-scroll').all()) {
        const rect = await box.boundingBox();
        expect(rect?.width ?? 0).toBeGreaterThan(0);
      }
      await expectEqualTracks(page, 1);
      await expectTablesFit(page, width);
    });

    for (const { name, birth, longest } of [
      {
        name: '§18.1 開童子煞（日柱 11 筆）',
        birth: { ...CASE_18_1, tongziSha: true },
        longest: ['童子煞', '月德貴人（日上見）'],
      },
      { name: 'US2 #15', birth: CASE_US2_15, longest: ['六甲空亡', '勾絞煞'] },
    ]) {
      test(`四柱表展開細項：${name}（T299；FR-086；SC-031）`, async ({ page }) => {
        await openBaziPage(page);
        await fillBirthForm(page, birth);
        await submitAndWaitForChart(page);
        await pillarDetailsButton(page).click();
        const table = page.locator('table.pillars-table');
        await expect(table.getByRole('rowheader', { name: '柱空亡', exact: true })).toBeVisible();
        for (const text of longest) {
          await expect(table.getByText(text, { exact: true }).first()).toBeVisible();
        }
        await expectPillarsFit(page, 1);
        await expectNoHorizontalOverflow(page, name);
        await expectPillarsFit(page, 1);
      });
    }

    test('選一步大運：四柱下方標出運年，列出事件與通根欄（T326；FR-089～FR-091）', async ({
      page,
    }) => {
      await openBaziPage(page);
      await fillBirthForm(page, CASE_18_1);
      await submitAndWaitForChart(page);
      await openFolds(page, 'luck');
      await page.locator('input[name="dayun-choice"][value="3"]').check();
      await expect(page.getByTestId('dayun-step-events')).toBeVisible();
      await expectText(dayunHeading(page), '大運 2017 起');
      await expectPillarsFit(page, 1);
      await expectLuckFits(page, 1, '一步大運');
      await expectNoHorizontalOverflow(page, '一步大運的事件');
      const status = sectionOf(page, 'ten-god-status-title');
      await expect(status.getByRole('columnheader', { name: '通根', exact: true })).toBeVisible();
      await expectPillarsFit(page, 1);
    });

    test('錯誤畫面', async ({ page }) => {
      await openBaziPage(page);
      await fillBirthForm(page, { ...CASE_18_1, month: '2', day: '30' });
      await submitAndWait(page);
      await expect(errorPanel(page)).toBeVisible();
      await expectNoHorizontalOverflow(page, '錯誤畫面');
    });
  });
}

interface Edges {
  top: number;
  bottom: number;
  left: number;
  right: number;
}

async function edgesOf(target: Locator): Promise<Edges> {
  await expect(target).toBeVisible();
  return target.evaluate((el) => {
    const { top, bottom, left, right } = el.getBoundingClientRect();
    return { top, bottom, left, right };
  });
}

async function expectSideBySide(first: Locator, second: Locator): Promise<void> {
  const [a, b] = [await edgesOf(first), await edgesOf(second)];
  expect(Math.abs(a.top - b.top), '左右並列：上緣同高').toBeLessThanOrEqual(1);
  expect(b.left, '左右並列：水平不重疊').toBeGreaterThanOrEqual(a.right);
}

async function expectStacked(first: Locator, second: Locator): Promise<void> {
  const [a, b] = [await edgesOf(first), await edgesOf(second)];
  expect(b.top, '依序排列：前一塊結束後才是下一塊').toBeGreaterThanOrEqual(a.bottom);
}

/** 「當步大運與流年」大運那一格的標題，連同年份。 */
function dayunHeading(scope: Page | Locator): Locator {
  return luckCard(scope, 'dayun').getByRole('heading', { level: 3 });
}

/**
 * 「當步大運與流年」恰有 `blocks` 塊，每塊兩格左右並排；每一行文字都在自己那一格的外框之內（容許半像素的
 * 進位），區塊的內容不比區塊寬。
 */
async function expectLuckFits(page: Page, blocks: number, state: string): Promise<void> {
  await expect(currentLuck(page)).toHaveCount(blocks);
  for (const block of await currentLuck(page).all()) {
    const { overflow, cards, outside } = await block.evaluate((el) => {
      const cards = Array.from(el.querySelectorAll('[data-luck]'));
      const range = document.createRange();
      const outside = cards.flatMap((card) => {
        const box = card.getBoundingClientRect();
        const walker = document.createTreeWalker(card, NodeFilter.SHOW_TEXT);
        const cut: string[] = [];
        while (walker.nextNode()) {
          const text = walker.currentNode.textContent!.trim();
          if (text === '') continue;
          range.selectNodeContents(walker.currentNode);
          const isInside = Array.from(range.getClientRects()).every(
            (line) =>
              line.left >= box.left - 0.5 &&
              line.right <= box.right + 0.5 &&
              line.top >= box.top - 0.5 &&
              line.bottom <= box.bottom + 0.5,
          );
          if (!isInside) cut.push(text);
        }
        return cut;
      });
      return {
        overflow: el.scrollWidth - el.clientWidth,
        cards: cards.map((card) => {
          const { left, right, top, height } = card.getBoundingClientRect();
          return { left, right, top, height };
        }),
        outside,
      };
    });
    expect.soft(overflow, `${state}：區塊的內容比區塊寬`).toBeLessThanOrEqual(0);
    expect.soft(outside, `${state}：超出格子的文字`).toEqual([]);
    const [dayun, liunian] = cards;
    expect(cards, `${state}：大運、流年各一格`).toHaveLength(2);
    expect.soft(liunian!.left, `${state}：兩格不重疊`).toBeGreaterThanOrEqual(dayun!.right);
    expect.soft(Math.abs(liunian!.top - dayun!.top), `${state}：兩格同高`).toBeLessThan(1);
    expect.soft(Math.abs(liunian!.height - dayun!.height), `${state}：兩格同高`).toBeLessThan(1);
  }
}

/** 四柱表看得到的一列。 */
interface PillarRow {
  name: string;
  top: number;
  height: number;
}

/** 四柱表一開始看得到的列，以及展開細項後多出的列（US4 #12）。 */
const BASE_ROWS = ['項目', '十神', '天干', '地支', '藏干'];
const DETAIL_ROWS = ['長生', '自坐', '納音', '落空亡', '柱空亡', '神煞'];

/**
 * 每張四柱表看得到的各列。列高在下一次畫面更新才設定，所以等到字型載入、連續幾個畫面都沒有再變才讀；
 * 一直在變就失敗。
 */
async function settledRows(page: Page): Promise<PillarRow[][]> {
  return page.evaluate(async () => {
    const UNCHANGED_FRAMES = 5;
    const MAX_FRAMES = 600;
    const read = () =>
      Array.from(document.querySelectorAll<HTMLTableElement>('table.pillars-table'), (table) =>
        Array.from(table.rows, (row) => {
          const { top, height } = row.getBoundingClientRect();
          return { name: row.cells[0]!.textContent.trim(), top, height };
        }).filter(({ height }) => height > 0),
      );
    let rows = read();
    let unchangedFrames = 0;
    for (let frame = 0; frame < MAX_FRAMES; frame += 1) {
      await new Promise(requestAnimationFrame);
      const next = read();
      const isUnchanged =
        document.fonts.status === 'loaded' && JSON.stringify(next) === JSON.stringify(rows);
      unchangedFrames = isUnchanged ? unchangedFrames + 1 : 0;
      rows = next;
      if (unchangedFrames === UNCHANGED_FRAMES) return rows;
    }
    throw new Error('四柱表的列高一直在變');
  });
}

/** 兩張四柱表都看得到的列，上緣與高度各差多少 px。 */
async function rowGaps(page: Page): Promise<PillarRow[]> {
  const [first, second] = await settledRows(page);
  return first!.flatMap(({ name, top, height }) => {
    const twin = second!.find((row) => row.name === name);
    if (!twin) return [];
    return [{ name, top: Math.abs(top - twin.top), height: Math.abs(height - twin.height) }];
  });
}

/** 兩張都有的列恰為 `names`，而且一樣高；傳回各列的差距，上緣由呼叫的一方檢查。 */
async function expectSameRowHeights(
  page: Page,
  names: string[],
  state: string,
): Promise<PillarRow[]> {
  const gaps = await rowGaps(page);
  expect(
    gaps.map(({ name }) => name),
    `${state}：兩張都有的列`,
  ).toEqual(names);
  expect
    .soft(
      gaps.filter(({ height }) => height >= 1),
      `${state}：不同高的列`,
    )
    .toEqual([]);
  return gaps;
}

/** 兩張都有的列恰為 `names`，每一列一樣高，也從同一個高度開始（US5 #10）。 */
async function expectEqualRows(page: Page, names: string[], state: string): Promise<void> {
  const gaps = await expectSameRowHeights(page, names, state);
  const shifted = gaps.filter(({ top }) => top >= 1);
  expect.soft(shifted, `${state}：上緣錯開的列`).toEqual([]);
}

/** 每張四柱表從第一列到最後一列的高度。 */
async function tableHeights(page: Page): Promise<number[]> {
  const tables = await settledRows(page);
  return tables.map((rows) => {
    const last = rows.at(-1)!;
    return last.top + last.height - rows[0]!.top;
  });
}

/** 表格沒有留著先前的高度：與視窗寬度改變再改回、重新排列的結果相同。 */
async function expectFreshHeights(page: Page, state: string): Promise<void> {
  const heights = await tableHeights(page);
  const viewport = page.viewportSize()!;
  await page.setViewportSize({ ...viewport, width: 600 });
  await settledRows(page);
  await page.setViewportSize(viewport);
  expectSameHeights(heights, await tableHeights(page), `${state}：和重新排列的表高相同`);
}

function expectSameHeights(actual: number[], expected: number[], state: string): void {
  const differences = actual.map((height, i) => Math.abs(height - expected[i]!));
  expect.soft(Math.max(...differences), `${state}（${actual}；${expected}）`).toBeLessThan(1);
}

/** 四柱表不必水平捲動就能全部看到（約定 §6），格子裡的字也不超出格子、互相重疊。 */
async function expectPillarsFit(page: Page, tables: number): Promise<void> {
  const scrollers = page.locator('section.pillars-panel .table-scroll');
  await expect(scrollers).toHaveCount(tables);
  for (const scroller of await scrollers.all()) {
    const { content, box, overflowing } = await scroller.evaluate((el) => ({
      content: el.scrollWidth,
      box: el.clientWidth,
      overflowing: Array.from(el.querySelectorAll('th, td'))
        .filter((cell) => cell.scrollWidth > cell.clientWidth + 1)
        .map((cell) => cell.textContent),
    }));
    expect(content, '四柱表的內容寬度').toBeLessThanOrEqual(box);
    expect(overflowing, '內容超出格子').toEqual([]);
  }
}

/** 十神計數表不必水平捲動；1280 px 單張命盤的大運表也是，才看得到最右邊的「交運」（約定 §6）。 */
async function expectTablesFit(page: Page, width: number): Promise<void> {
  await expectFitsWithoutScrolling(page, 'ten-god-counts-title');
  if (width >= 1280) await expectFitsWithoutScrolling(page, 'dayun-title');
}

async function expectFitsWithoutScrolling(page: Page, titleId: string): Promise<void> {
  const scrollers = await sectionOf(page, titleId).locator('.table-scroll').all();
  expect(scrollers.length).toBeGreaterThan(0);
  for (const scroller of scrollers) {
    const { content, box } = await scroller.evaluate((el) => ({
      content: el.scrollWidth,
      box: el.clientWidth,
    }));
    expect(content, `${titleId}：表格的內容寬度`).toBeLessThanOrEqual(box);
  }
}

/** 五行分佈各列長條的滿格寬度相同，長短才能互相比較（約定 §6）。 */
async function expectEqualTracks(page: Page, charts: number): Promise<void> {
  const lists = page.locator('ul.bars');
  await expect(lists).toHaveCount(charts);
  for (const list of await lists.all()) {
    const widths = await list
      .locator('.track')
      .evaluateAll((tracks) => tracks.map((track) => track.getBoundingClientRect().width));
    expect(widths, '五行各一列').toHaveLength(5);
    const difference = Math.max(...widths) - Math.min(...widths);
    expect(difference, '長條滿格寬度的差').toBeLessThanOrEqual(1);
  }
}

/**
 * 還沒占滿一整列，就在中間換行的日期時間與年齡（約定 ui-partial-candidates §6）；資料格看整格的寬度，流年
 * 未定段看起訖時刻自己的。
 */
async function splitTooEarly(page: Page): Promise<string[]> {
  const values = page.locator(
    '.facts dd :is(.range-bound, .instant), .open-segment__head .instant',
  );
  await expect(values.first()).toBeVisible();
  return values.evaluateAll((all) =>
    all
      .filter((value) => {
        const range = document.createRange();
        range.selectNodeContents(value);
        const lines = new Set(Array.from(range.getClientRects(), ({ top }) => Math.round(top)));
        const box = value.closest('.facts > div') ?? value;
        const row = value.closest('.facts, .open-segment__head')!;
        return lines.size > 1 && box.getBoundingClientRect().width < row.clientWidth - 1;
      })
      .map((value) => value.textContent!.trim()),
  );
}

/** 畫面上的一個日期時間，連同同一段文字裡緊接的括號、「～」或「至」。 */
interface ShownDateTime {
  /** 每一行寫了什麼。 */
  lines: string[];
  /** 寫在一行要多寬。 */
  width: number;
  /** 只有日期（連同前面的「（」）、寫在一行要多寬。 */
  dateWidth: number;
  /** 一整行有多寬；資料格算到格子的右緣，含右側內距。 */
  room: number;
}

/**
 * 區塊裡看得到的日期時間。寬度用暫時放進同一個元素的文字來量：和版面一樣進位到 1/64 px，剛好放得下時才
 * 不會誤判。
 */
async function dateTimesIn(scope: Locator): Promise<ShownDateTime[]> {
  return scope.evaluate((root) => {
    const range = document.createRange();

    const widthOnOneLine = (text: string, parent: Element): number => {
      const probe = document.createElement('span');
      probe.textContent = text;
      probe.style.cssText = 'position: absolute; white-space: nowrap';
      parent.append(probe);
      const { width } = probe.getBoundingClientRect();
      probe.remove();
      return width;
    };

    const linesOf = (node: Text, start: number, end: number): string[] => {
      const lines: string[] = [];
      let lineTop: number | undefined;
      for (let i = start; i < end; i += 1) {
        const char = node.data[i]!;
        // 行末的空格沒有位置可量，算在前一個字的那一行。
        if (char !== ' ') {
          range.setStart(node, i);
          range.setEnd(node, i + 1);
          const top = Math.round(range.getBoundingClientRect().top);
          if (top !== lineTop) lines.push('');
          lineTop = top;
        }
        lines[lines.length - 1] += char;
      }
      return lines.map((line) => line.trim());
    };

    const roomFor = (node: Text, start: number, end: number): number => {
      range.setStart(node, start);
      range.setEnd(node, end);
      const line = node.parentElement!.closest('.facts > div, p, h3, td')!;
      return line.getBoundingClientRect().right - range.getBoundingClientRect().left;
    };

    const found: ShownDateTime[] = [];
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
      const node = walker.currentNode as Text;
      const parent = node.parentElement!;
      const isShown = parent.checkVisibility({ visibilityProperty: true, opacityProperty: true });
      if (!isShown || parent.closest('.sr-only, option')) continue;
      for (const match of node.data.matchAll(/(（?\d{4}-\d\d-\d\d) \d\d:\d\d(?: ?[～至]|）)?/g)) {
        const [whole, date] = match;
        const end = match.index + whole.length;
        found.push({
          lines: linesOf(node, match.index, end),
          room: roomFor(node, match.index, end),
          width: widthOnOneLine(whole, parent),
          dateWidth: widthOnOneLine(date!, parent),
        });
      }
    }
    return found;
  });
}

/**
 * 拆開的日期時間：一整行放得下卻換行，或放不下時沒有斷在日期與時刻之間；連日期都放不下的不算（約定
 * ui-partial-candidates §6）。不反過來要求「放不下就換行」：只多出約 1/64 px 時，瀏覽器仍寫在一行。
 */
async function splitDateTimes(page: Page): Promise<string[]> {
  const dateTimes = await dateTimesIn(page.locator('body'));
  return dateTimes
    .filter(({ lines, width, dateWidth, room }) => {
      if (lines.length === 1) return false;
      const isSplitAfterDate = lines.length === 2 && /^（?\d{4}-\d\d-\d\d$/.test(lines[0]!);
      return width <= room || (dateWidth <= room && !isSplitAfterDate);
    })
    .map(
      ({ lines, width, room }) =>
        `${lines.join('｜')}（一行要 ${width.toFixed(2)} px，有 ${room.toFixed(2)} px）`,
    );
}

/** 捲到區塊中段，用來確認這時仍看得出是哪一張。 */
async function scrollToMiddle(target: Locator): Promise<void> {
  await target.evaluate((el) => {
    const { top, height } = el.getBoundingClientRect();
    window.scrollBy({ top: top + (height - window.innerHeight) / 2, behavior: 'instant' });
  });
}

/** 未捲動時，固定列（含淡出的範圍）不蓋到第一張卡片：藏起固定列前後，卡片的畫面相同（約定 §6）。 */
async function expectCardUncovered(stickyBar: Locator, chart: Locator): Promise<void> {
  const card = chart.locator('.panel').first();
  const shown = await card.screenshot();
  await stickyBar.evaluate((el) => {
    el.style.visibility = 'hidden';
  });
  expect(shown.equals(await card.screenshot()), '固定列蓋到第一張卡片').toBe(true);
}

test('T385：日主支撐與名詞說明在窄螢幕與兩倍字級完整可讀', async ({ page }) => {
  await openBaziPage(page);
  await fillBirthForm(page, CASE_18_1);
  await submitAndWaitForChart(page);
  const block = foldOf(page, 'support');
  await expect(block).toHaveCount(1);
  await openFolds(page, 'support');
  await block.locator('.term-guide summary').click();
  for (const width of [320, 360, 1280]) {
    await page.setViewportSize({ width, height: 900 });
    for (const factor of [1, 2]) {
      await scaleText(page, factor);
      const state = width + ' px / ' + factor;
      expect(await cutTexts(page), state).toEqual([]);
      await expectWithinViewport(page, state);
      expect(
        await block.evaluate((el) =>
          Array.from(el.querySelectorAll('dt,dd,p')).every(
            (node) => node.scrollWidth <= node.clientWidth,
          ),
        ),
        state,
      ).toBe(true);
    }
  }
});

/** 可展開的十個區塊，依閱讀次序（ui-content §1）。 */
const FOLD_NAMES: readonly FoldName[] = [
  'luck',
  'support',
  'elements',
  'commander',
  'ten-gods',
  'relations',
  'geju',
  'auxiliary',
  'basics',
  'advanced',
];

/** 兩張命盤都有的區塊（約定 §5）；候選命盤的標題編號加 `before-`／`after-` 前綴。 */
// 「日主有哪些支撐」只有收合標題，直接比對兩個 fold。
const SECTION_TITLE_IDS = [
  'digest-title',
  'pillars-title',
  'current-luck-title',
  'dayun-title',
  'liunian-title',
  'five-elements-title',
  'month-commander-title',
  'ten-god-counts-title',
  'relations-title',
  'geju-title',
  'auxiliary-title',
  'chart-basics-title',
];

/** 1280 px：同名區塊上緣對齊；捲動時兩個頁內連結留在頂端，各在自己那一欄的上方。 */
async function expectAlignedColumns(page: Page, before: Locator, after: Locator): Promise<void> {
  const pairs = [
    ['部分判定說明', partialNotice(before), partialNotice(after)] as const,
    ['日主有哪些支撐', foldOf(before, 'support'), foldOf(after, 'support')] as const,
    ...SECTION_TITLE_IDS.map(
      (id) => [id, sectionOf(page, `before-${id}`), sectionOf(page, `after-${id}`)] as const,
    ),
  ];
  for (const [name, left, right] of pairs) {
    const gap = Math.abs((await edgesOf(left)).top - (await edgesOf(right)).top);
    expect(gap, `${name}：同名區塊上緣對齊`).toBeLessThanOrEqual(1);
  }

  await scrollToMiddle(page.getByTestId('candidates'));
  for (const [href, chart] of [
    ['#before-candidate-title', before],
    ['#after-candidate-title', after],
  ] as const) {
    const link = page.locator(`a[href="${href}"]`);
    await expect(link).toBeInViewport();
    const [text, column] = [await edgesOf(link), await edgesOf(chart)];
    const center = (text.left + text.right) / 2;
    expect(center, `${href}：在自己那一欄的上方`).toBeGreaterThan(column.left);
    expect(center, `${href}：在自己那一欄的上方`).toBeLessThan(column.right);
  }
}

/** 360 px：看哪一張，頂端就留著哪一張的標題。 */
async function expectTitleStays(page: Page, before: Locator, after: Locator): Promise<void> {
  const beforeTitle = page.locator('#before-candidate-title');
  const afterTitle = page.locator('#after-candidate-title');
  await scrollToMiddle(before);
  await expect(beforeTitle).toBeInViewport();
  await expect(afterTitle).not.toBeInViewport();
  await scrollToMiddle(after);
  await expect(afterTitle).toBeInViewport();
  await expect(beforeTitle).not.toBeInViewport();
  await expectCardUncovered(before.locator('.candidate__title'), before);
}

for (const { width, expectArranged, expectOriented } of [
  { width: 360, expectArranged: expectStacked, expectOriented: expectTitleStays },
  { width: 1280, expectArranged: expectSideBySide, expectOriented: expectAlignedColumns },
]) {
  test.describe(`${width} px（T147）`, () => {
    test.use({ viewport: { width, height: 900 } });

    test('部分命盤（有歸屬未定段的 2002 年）', async ({ page }) => {
      await showPartialChart(page);
      await chooseYear(page, '2002');
      const options = page.getByTestId('segment-option');
      await expect(options).toHaveCount(2);
      await expectArranged(options.nth(0), options.nth(1));
      await expectPillarsFit(page, 1);
      await expectNoHorizontalOverflow(page, '部分命盤');
      await expectTablesFit(page, width);
    });

    test('US5 #8：候選命盤（兩張都有歸屬未定段的 2033 年）', async ({ page }) => {
      await showCandidateCharts(page);
      const before = candidateChart(page, 'before_transition');
      const after = candidateChart(page, 'after_transition');
      // 流年共用、大運各自選擇：後一張沒選「全部」，多一張各年的表，流年仍要同高。
      await openFolds(before, 'support');
      await openFolds(after, 'luck');
      await expect(after.getByTestId('luck-years')).toBeVisible();
      await chooseYear(before, '2033');
      await expect(page.getByTestId('segment-option')).toHaveCount(4);
      await expectNoHorizontalOverflow(page, '候選命盤');
      await expectPillarsFit(page, 2);
      await expectArranged(before, after);
      await expectOriented(page, before, after);
      await expectEqualTracks(page, 2);
    });

    test('候選命盤選一步大運：年份寫約；只有一張列出事件時仍對齊（T326；FR-089、FR-090）', async ({
      page,
    }) => {
      await showCandidateCharts(page);
      const before = candidateChart(page, 'before_transition');
      const after = candidateChart(page, 'after_transition');
      await openFolds(before, 'luck');
      await openFolds(after, 'luck');
      await before.locator('input[name="before-dayun-choice"][value="1"]').check();
      await after.locator('input[name="after-dayun-choice"][value="1"]').check();
      await expect(page.getByTestId('dayun-step-events')).toHaveCount(2);
      // 首步交運：交接前只會在 2033 年；交接後可能在 2033 或 2034 年，取最早的一年。
      await expectText(dayunHeading(before), '大運 2033 起');
      await expectText(dayunHeading(after), '大運 約 2033 起');
      await expectPillarsFit(page, 2);
      await expectLuckFits(page, 2, '兩張都選第 1 步');
      await expectNoHorizontalOverflow(page, '候選命盤，兩張都列出事件');
      await expectPillarsFit(page, 2);

      await before.getByRole('radio', { name: '全部', exact: true }).check();
      await expect(page.getByTestId('dayun-step-events')).toHaveCount(1);
      await expectWithinViewport(page, '候選命盤，一張列出事件');
      await expectOriented(page, before, after);
    });
  });
}

test('候選命盤並列：只有一張的年份寫「約」，兩張的當步大運與流年仍同高（QA20-001、T378；FR-090）', async ({
  page,
}) => {
  await showCandidateCharts(page);
  // 固定字型，結果不隨電腦而變；CI 的 Liberation Sans 和 Arial 等寬。
  await page.evaluate(() => {
    document.documentElement.style.setProperty('--sans', 'Arial, sans-serif');
  });
  const before = candidateChart(page, 'before_transition');
  const after = candidateChart(page, 'after_transition');
  await openFolds(before, 'luck');
  await openFolds(after, 'luck');
  await before.locator('input[name="before-dayun-choice"][value="2"]').check();
  await after.locator('input[name="after-dayun-choice"][value="2"]').check();
  await expectText(dayunHeading(before), '大運 2043 起');
  await expectText(dayunHeading(after), '大運 約 2043 起');
  // 1265 px 是 1280 px 的視窗扣掉捲軸。
  for (const width of [880, 1265, 1535]) {
    await page.setViewportSize({ width, height: 900 });
    await expectSideBySide(before, after);
    await expectLuckFits(page, 2, `${width} px`);
    for (const [name, left, right] of [
      ['標題', dayunHeading(before), dayunHeading(after)],
      ['整塊', currentLuck(before), currentLuck(after)],
    ] as const) {
      const [a, b] = [await edgesOf(left), await edgesOf(right)];
      expect.soft(Math.abs(a.top - b.top), `${width} px，${name}：上緣`).toBeLessThanOrEqual(0.5);
      expect
        .soft(Math.abs(a.bottom - b.bottom), `${width} px，${name}：下緣`)
        .toBeLessThanOrEqual(0.5);
    }
  }
});

/** 把後端回應的一張候選命盤改成大運、流年無法判定（合成複本；真實的日期很難只讓一張如此）。 */
async function withoutLuck(page: Page, condition: 'before_transition' | 'after_transition') {
  await page.route(`**${CHART_PATH}`, async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    const { chart } = body.candidates.find(
      (candidate: { condition: string }) => candidate.condition === condition,
    );
    Object.assign(chart, { dayun: null, liunian: null });
    for (const path of ['/dayun', '/liunian']) {
      chart.undetermined_fields.push({
        path,
        reason: 'DAYUN_DIRECTION_UNDETERMINED',
        upstream_code: 'DATE_AMBIGUOUS_UNDER_DST',
      });
    }
    await route.fulfill({ response, json: body });
  });
}

/** 每張命盤的區塊依序往下排，下一塊的上緣不高於上一塊的下緣（容許半像素的進位）。 */
async function expectNoOverlap(page: Page, state: string): Promise<void> {
  for (const chart of await page.getByTestId('candidate-chart').all()) {
    const overlaps = await chart.evaluate((el) => {
      const blocks = Array.from(el.children)
        .map((child) => ({ name: child.className, box: child.getBoundingClientRect() }))
        .filter(({ box }) => box.height > 0);
      return blocks.flatMap(({ name, box }, i) => {
        const previous = blocks[i - 1];
        return previous && box.top < previous.box.bottom - 0.5 ? [`${previous.name}／${name}`] : [];
      });
    });
    expect.soft(overlaps, `${state}：重疊的區塊`).toEqual([]);
  }
}

// 並列時共用的列數要和區塊數一樣，少一列時最後兩塊會疊在一起；有邊界說明的命盤多一塊。
for (const { name, birth, boundaries } of [
  { name: '沒有邊界說明', birth: CASE_LICHUN_DAY, boundaries: 0 },
  { name: '有邊界說明', birth: CASE_CLOCK_CHANGE_DAY, boundaries: 2 },
]) {
  test(`候選命盤並列：每張的區塊依序排列，不互相重疊：${name}（T380；US5 #10）`, async ({
    page,
  }) => {
    await showCandidateCharts(page, birth);
    await expect(page.locator('.candidate > .boundary')).toHaveCount(boundaries);
    for (const state of ['收合', '全部展開']) {
      if (state === '全部展開') await expandAll(page);
      for (const width of [880, 1280]) {
        await page.setViewportSize({ width, height: 900 });
        await expectSideBySide(
          candidateChart(page, 'before_transition'),
          candidateChart(page, 'after_transition'),
        );
        await expectNoOverlap(page, `${width} px，${state}`);
      }
    }
  });
}

for (const condition of ['before_transition', 'after_transition'] as const) {
  test(`候選命盤並列：${condition} 那一張沒有當步大運與流年時，後面的區塊仍對齊（合成；T378；US5 #10）`, async ({
    page,
  }) => {
    await withoutLuck(page, condition);
    await showCandidateCharts(page);
    const before = candidateChart(page, 'before_transition');
    const after = candidateChart(page, 'after_transition');
    const other = condition === 'before_transition' ? after : before;
    await expect(currentLuck(candidateChart(page, condition))).toHaveCount(0);
    await expect(currentLuck(other)).toHaveCount(1);

    const blocks = [
      ['摘要', (chart: Locator) => chart.getByTestId('chart-digest')],
      ['四柱', (chart: Locator) => chart.locator('section.pillars-panel')],
      ['想看更多', (chart: Locator) => chart.getByTestId('chart-more')],
      ...FOLD_NAMES.map((name) => [name, (chart: Locator) => foldOf(chart, name)] as const),
    ] as const;
    for (const width of [880, 1280, 1920]) {
      await page.setViewportSize({ width, height: 900 });
      await expectSideBySide(before, after);
      for (const [name, blockOf] of blocks) {
        const gap = (await edgesOf(blockOf(before))).top - (await edgesOf(blockOf(after))).top;
        expect.soft(Math.abs(gap), `${width} px，${name}：上緣對齊`).toBeLessThanOrEqual(1);
      }
      // 少一塊的那一張由四柱補滿，不留空白。
      const pillars = await edgesOf(candidateChart(page, condition).locator('.pillars-panel'));
      const luck = await edgesOf(currentLuck(other));
      expect
        .soft(Math.abs(pillars.bottom - luck.bottom), `${width} px：下緣`)
        .toBeLessThanOrEqual(1);
      await expectNoOverlap(page, `${width} px`);
      await expectWithinViewport(page, `${width} px`);
    }
    // 依序排列時沒有列要補，各自維持自己的高度。
    await page.setViewportSize({ width: 360, height: 900 });
    await expectStacked(before, after);
    await expectWithinViewport(page, '360 px');
  });
}

test.describe('候選命盤：兩張四柱表逐列同高（T340；US5 #10；SC-033）', () => {
  const ALL_ROWS = [...BASE_ROWS, ...DETAIL_ROWS];
  /** 合成的出生日期，時辰不詳。 */
  const VOID_ROW_DIFFERS = { ...CASE_LICHUN_DAY, year: '1982' };
  const HIDDEN_STEM_ROW_DIFFERS = { ...CASE_LICHUN_DAY, year: '1984', month: '1', day: '6' };

  async function toggleBothDetails(page: Page): Promise<void> {
    for (const button of await pillarDetailsButton(page).all()) await button.click();
  }

  for (const [name, birth] of [
    ['1982-02-04，「落空亡」行數不同', VOID_ROW_DIFFERS],
    ['1984-01-06，「藏干」行數不同', HIDDEN_STEM_ROW_DIFFERS],
  ] as const) {
    test(`${name}：並列時，收合、只展開一張、都展開、只打開一張的名詞說明都同高`, async ({
      page,
    }) => {
      await showCandidateCharts(page, birth);
      const before = candidateChart(page, 'before_transition');
      const after = candidateChart(page, 'after_transition');
      const guide = before.getByText('四柱名詞說明', { exact: true });
      for (const width of [880, 1265, 1535]) {
        await page.setViewportSize({ width, height: 900 });
        await expectSideBySide(before, after);
        await expectEqualRows(page, BASE_ROWS, `${width} px，都收合`);
        await pillarDetailsButton(after).click();
        await expectEqualRows(page, BASE_ROWS, `${width} px，只展開一張`);
        await pillarDetailsButton(before).click();
        await expectEqualRows(page, ALL_ROWS, `${width} px，都展開`);
        await toggleBothDetails(page);

        // 名詞說明開著時才展開細項：列的大小有變，才會重新量高度。
        await guide.click();
        await toggleBothDetails(page);
        const gaps = await expectSameRowHeights(
          page,
          ALL_ROWS,
          `${width} px，只打開一張的名詞說明`,
        );
        const shift = Math.min(...gaps.map(({ top }) => top));
        expect(shift, '名詞說明把整張表往下推').toBeGreaterThan(1);
        await guide.click();
        await toggleBothDetails(page);
      }
    });

    test(`${name}：內容變矮時，表格跟著變矮`, async ({ page }) => {
      await showCandidateCharts(page, birth);
      for (const width of [1265, 1535]) {
        await page.setViewportSize({ width, height: 900 });
        const collapsed = await tableHeights(page);
        await toggleBothDetails(page);
        const expanded = await tableHeights(page);

        await scaleText(page, 2);
        await expectEqualRows(page, ALL_ROWS, `${width} px，文字兩倍`);
        await scaleText(page, 1);
        await expectEqualRows(page, ALL_ROWS, `${width} px，文字縮回`);
        expectSameHeights(
          await tableHeights(page),
          expanded,
          `${width} px，文字縮回：和放大前相同`,
        );
        await expectFreshHeights(page, `${width} px，文字縮回`);

        await toggleBothDetails(page);
        await expectEqualRows(page, BASE_ROWS, `${width} px，收起細項`);
        expectSameHeights(
          await tableHeights(page),
          collapsed,
          `${width} px，收起細項：和展開前相同`,
        );
        await expectFreshHeights(page, `${width} px，收起細項`);
      }
    });
  }

  test('1982-02-04：依序排列時，兩張的「落空亡」維持各自的高度；由並列縮窄而來時也是', async ({
    page,
  }) => {
    const rowHeights = async () =>
      (await settledRows(page)).map((rows) => rows.map(({ name, height }) => ({ name, height })));
    await page.setViewportSize({ width: 600, height: 900 });
    await showCandidateCharts(page, VOID_ROW_DIFFERS);
    await toggleBothDetails(page);
    const before = candidateChart(page, 'before_transition');
    const after = candidateChart(page, 'after_transition');
    await expectStacked(before, after);
    const own = await rowHeights();
    const [first, second] = own.map((rows) => rows.find(({ name }) => name === '落空亡')!.height);
    expect(Math.abs(first! - second!), '「落空亡」的高度差').toBeGreaterThanOrEqual(1);

    await page.setViewportSize({ width: 1265, height: 900 });
    await expectSideBySide(before, after);
    await expectEqualRows(page, ALL_ROWS, '並列');
    await page.setViewportSize({ width: 600, height: 900 });
    await expectStacked(before, after);
    expect(await rowHeights(), '縮窄後各列的高度').toEqual(own);
  });

  test('從候選命盤改排另一個生日時，沒有頁面錯誤（QA21-003）', async ({ page }) => {
    const errors: string[] = [];
    page.on('pageerror', ({ message }) => errors.push(message));
    await showCandidateCharts(page, VOID_ROW_DIFFERS);
    await fillBirthForm(page, CASE_18_1);
    await submitAndWaitForChart(page);
    await expect(page.getByTestId('candidate-chart')).toHaveCount(0);
    // 調整列高排在下一次畫面更新：候選命盤移除後還在執行的話，過幾個畫面才會出錯。
    await settledRows(page);
    expect(errors).toEqual([]);
  });
});

/** 大運表最寬的兩種單張命盤；合成的出生日期，時辰不詳。 */
test.describe('1280 px 最寬的大運表（T149）', () => {
  test.use({ viewport: { width: 1280, height: 900 } });

  for (const { name, date, calendarSettings } of [
    {
      name: '交運跨年，虛歲與年份也有上下界',
      date: { year: '2024', month: '1', day: '8' },
      calendarSettings: {},
    },
    {
      name: '日柱無法判定，十神寫明原因',
      date: { year: '1979', month: '7', day: '3' },
      calendarSettings: { late_zi_day: 'no_advance' },
    },
  ]) {
    test(`${name}：不必水平捲動就看得到「交運」`, async ({ page }) => {
      await rewriteChartRequest(page, (body) => ({
        ...body,
        calendar_settings: { ...(body.calendar_settings as object), ...calendarSettings },
      }));
      await openBaziPage(page);
      await fillBirthForm(page, { ...CASE_HOUR_UNKNOWN, ...date, gender: 'female' });
      await submitAndWaitForChart(page);
      await openFolds(page, 'luck');
      await expectFitsWithoutScrolling(page, 'dayun-title');
    });
  }
});

test.describe('1920 px 候選命盤（T149）', () => {
  test.use({ viewport: { width: 1920, height: 1080 } });

  test('US5 #8：每欄夠寬，標題不顯示第二次，固定列不蓋到卡片', async ({ page }) => {
    await showCandidateCharts(page);
    const before = candidateChart(page, 'before_transition');
    const after = candidateChart(page, 'after_transition');
    await expectSideBySide(before, after);
    for (const chart of [before, after]) {
      const { left, right } = await edgesOf(chart);
      expect(right - left, '每欄的寬度').toBeGreaterThanOrEqual(600);
    }
    // 固定的連結列就是標題；`h2` 留給輔助技術與連結定位，不佔畫面。
    for (const id of ['before-candidate-title', 'after-candidate-title']) {
      const { top, bottom, left, right } = await edgesOf(page.locator(`#${id}`));
      expect(right - left, `${id}：不佔畫面`).toBeLessThanOrEqual(1);
      expect(bottom - top, `${id}：不佔畫面`).toBeLessThanOrEqual(1);
    }
    await expectCardUncovered(page.locator('.candidates__nav'), before);
  });

  test('再次排盤時頁面不左右跳動（FR-063）', async ({ page }) => {
    await showCandidateCharts(page);
    const form = page.locator('.mod-side');
    const before = await edgesOf(form);

    // 攔住第二次請求，量完「排盤中」的版面才送往後端。
    let release: () => void = () => undefined;
    const released = new Promise<void>((resolve) => (release = resolve));
    await page.route(`**${CHART_PATH}`, async (route) => {
      await released;
      await route.continue();
    });
    await submitButton(page).click();
    await expect(page.locator('.mod-main .empty')).toHaveText('排盤中，請稍候。');
    const loading = await edgesOf(form);
    release();
    await expect(page.getByTestId('candidate-chart')).toHaveCount(2, { timeout: CHART_TIMEOUT });
    const after = await edgesOf(form);

    expect(Math.abs(loading.left - before.left), '排盤中：表單左緣的位移').toBeLessThanOrEqual(1);
    expect(Math.abs(after.left - before.left), '排盤後：表單左緣的位移').toBeLessThanOrEqual(1);
  });
});

test.describe('360 px 完整命盤（T147）', () => {
  test.use({ viewport: { width: 360, height: 900 } });

  test('QA-007：流派細項的選單放得下每個選項的完整文字', async ({ page }) => {
    await openBaziPage(page);
    await openComparisonOptions(page);
    await expect(page.locator('input[name="shensha_set"][value="extended"]')).toBeChecked();
    await page.getByTestId('expert-settings').locator('summary').click();
    const selects = page.getByTestId('expert-settings').locator('select');
    await expect(selects).toHaveCount(13);
    // 瀏覽器自己算出的寬度：放得下最長的選項，含箭頭與內距。
    const cut = await selects.evaluateAll((elements) =>
      elements.flatMap((el) => {
        const natural = el.cloneNode(true) as HTMLElement;
        natural.style.cssText = 'position: absolute; width: max-content; max-width: none';
        el.after(natural);
        const needed = natural.getBoundingClientRect().width;
        natural.remove();
        const actual = el.getBoundingClientRect().width;
        return needed > actual ? [`${el.id}：需要 ${needed}，只有 ${actual}`] : [];
      }),
    );
    expect(cut, '放不下的選單').toEqual([]);
  });

  test('日期不唯一時，四柱表的「無法判定」留在自己的格內（QA18-004）', async ({ page }) => {
    await openBaziPage(page);
    await fillBirthForm(page, {
      year: '1975',
      month: '9',
      day: '30',
      shichen: 'late_zi',
      place: '台中市',
      gender: 'male',
    });
    await submitAndWaitForChart(page);
    await expandAll(page);
    const notes = page.locator('table.pillars-table td .cell-note');
    expect(await notes.count()).toBeGreaterThan(0);
    // 每行文字與格線之間至少留 2 px，字型較寬時也放得下。
    const cut = await notes.evaluateAll((elements) =>
      elements.flatMap((el) => {
        const cell = el.closest('td')!.getBoundingClientRect();
        const range = document.createRange();
        range.selectNodeContents(el);
        return Array.from(range.getClientRects())
          .filter((line) => line.left < cell.left + 2 || line.right > cell.right - 2)
          .map((line) => `${el.textContent.trim()}：${line.left}～${line.right}`);
      }),
    );
    expect(cut, '超出格子的文字').toEqual([]);
  });

  test('四柱齊全時也不必水平捲動就能看到四柱', async ({ page }) => {
    await openBaziPage(page);
    await fillBirthForm(page, CASE_18_1);
    await submitAndWaitForChart(page);
    await expectPillarsFit(page, 1);
    await page.setViewportSize({ width: 320, height: 900 });
    await expectPillarsFit(page, 1);
  });

  test('只把文字放大到兩倍時，五行分佈與十神透藏狀態不超出區塊（QA20-002；FR-067）', async ({
    page,
  }) => {
    await openBaziPage(page);
    await fillBirthForm(page, CASE_18_1);
    await submitAndWaitForChart(page);
    await expandAll(page);
    await scaleText(page, 2);
    // 360 px 時，分數與「日主」只要有一個換行就放得下；320 px 時兩個都要換行。
    for (const width of [360, 320]) {
      await page.setViewportSize({ width, height: 900 });
      // 在自己的容器內捲動的表格，不算進區塊的內容寬度。
      for (const id of ['five-elements-title', 'ten-god-status-title']) {
        const { content, box } = await sectionOf(page, id).evaluate((el) => ({
          content: el.scrollWidth,
          box: el.clientWidth,
        }));
        expect.soft(content, `${width} px，${id}：區塊的內容寬度`).toBeLessThanOrEqual(box);
      }
      const { pageScrollWidth, viewportWidth } = await layoutReport(page);
      expect.soft(pageScrollWidth, `${width} px：整頁水平捲動`).toBeLessThanOrEqual(viewportWidth);
    }
  });
});

/**
 * 「當步大運與流年」最寬的幾種內容：四項都有而且藏干三個、只寫原因、日主無法判定而十神寫原因，以及兩張
 * 候選命盤（一張寫「約」）。日柱無法判定的命盤是合成的，同「1280 px 最寬的大運表」。
 */
for (const { name, birth, blocks, choices, calendarSettings } of [
  {
    name: '§18.1',
    birth: CASE_18_1,
    blocks: 1,
    choices: [
      { luck: '3', year: '2025', dayun: '大運 2017 起 十神 偏財' },
      { luck: 'all', year: '2027', dayun: '大運 此年換運' },
      { luck: 'childhood', year: '1994', dayun: '大運 童限' },
    ],
    calendarSettings: {},
  },
  {
    name: '日主無法判定',
    birth: { ...CASE_HOUR_UNKNOWN, year: '1979', month: '7', day: '3', gender: 'female' as const },
    blocks: 1,
    choices: [{ luck: '1', year: '1990', dayun: '十神 無法判定（夏令時間使日期不唯一）' }],
    calendarSettings: { late_zi_day: 'no_advance' },
  },
  {
    name: '兩張候選命盤',
    birth: CASE_LICHUN_DAY,
    blocks: 2,
    choices: [{ luck: '2', year: '2045', dayun: '2043 起' }],
    calendarSettings: {},
  },
]) {
  test(`當步大運與流年：320、360、1280 px，文字放大到 200% 時都在格子內，整頁不左右捲動：${name}（T378；FR-067、FR-068）`, async ({
    page,
  }) => {
    await rewriteChartRequest(page, (body) => ({
      ...body,
      calendar_settings: { ...(body.calendar_settings as object), ...calendarSettings },
    }));
    await openBaziPage(page);
    await fillBirthForm(page, birth);
    await submitAndWaitForChart(page);
    for (const fold of await page.locator('details[data-section="luck"] > summary').all()) {
      await fold.click();
    }
    for (const { luck, year, dayun } of choices) {
      await scaleText(page, 1);
      for (const radio of await page
        .locator(`input[name$="dayun-choice"][value="${luck}"]`)
        .all()) {
        await radio.check();
      }
      // 流年由候選命盤的兩張共用，選一次就好。
      await page.getByLabel('選擇流年').first().selectOption(year);
      await expectText(luckCard(page, 'dayun').last(), dayun);
      await expectText(luckCard(page, 'liunian').last(), `流年 ${year}`);
      for (const width of [320, 360, 1280]) {
        await page.setViewportSize({ width, height: 900 });
        for (const factor of [1, 2]) {
          await scaleText(page, factor);
          const state = `${dayun}，${width} px，文字 ${factor} 倍`;
          await expectLuckFits(page, blocks, state);
          expect.soft(await cutTexts(page), `${state}：被切掉的文字`).toEqual([]);
          const { pageScrollWidth, viewportWidth, offenders } = await layoutReport(page);
          expect.soft(pageScrollWidth, `${state}：整頁水平捲動`).toBeLessThanOrEqual(viewportWidth);
          expect.soft(offenders, `${state}：超出視窗的元素`).toEqual([]);
        }
      }
    }
  });
}

/**
 * 選第一步大運與交運的那一年：流年的起訖時刻最多，逐年的表與大運事件也都顯示，而且不隨執行的日期改變。
 * 出生時刻確定時，交運時刻也確定，沒有歸屬未定段；候選命盤的兩張各有一段。
 */
for (const { name, birth, transitionYear, undeterminedSegments } of [
  { name: '§18.1', birth: CASE_18_1, transitionYear: '1997', undeterminedSegments: 0 },
  { name: '時辰不詳', birth: CASE_HOUR_UNKNOWN, transitionYear: '2002', undeterminedSegments: 1 },
  {
    name: '2024-02-04 候選',
    birth: CASE_LICHUN_DAY,
    transitionYear: '2033',
    undeterminedSegments: 2,
  },
]) {
  test(`選了交運年，只把文字改成 1、1.5、2 倍時，資料格的文字不超出格子，也不被裁掉，整頁不左右捲動：${name}（T341；US4 #15；FR-068；SC-033）`, async ({
    page,
  }) => {
    await openBaziPage(page);
    await fillBirthForm(page, birth);
    await submitAndWaitForChart(page);
    await expandAll(page);
    await expect(page.locator('.facts > div').filter({ hasText: '國曆時刻' })).toBeVisible();
    const firstSteps = page.locator('input[name$="dayun-choice"][value="1"]');
    for (const firstStep of await firstSteps.all()) await firstStep.check();
    // 流年由候選命盤的兩張共用，選一次就好。
    await page.getByLabel('選擇流年').first().selectOption(transitionYear);
    await expect(
      page.locator('[data-testid="liunian-segment"][data-status="undetermined"]'),
    ).toHaveCount(undeterminedSegments);
    // 文字兩倍時，340 px 放得下首步交運的日期時間，放不下後面的「～」；375 px 的未定段剛好放不下一個日期時間。
    for (const width of [320, 340, 360, 375, 768, 1280]) {
      await page.setViewportSize({ width, height: 900 });
      for (const factor of [1, 1.5, 2]) {
        await scaleText(page, factor);
        const state = `${width} px，文字 ${factor} 倍`;
        expect.soft(await cutTexts(page), `${state}：被切掉的文字`).toEqual([]);
        expect.soft(await splitTooEarly(page), `${state}：太早換行的日期時間與年齡`).toEqual([]);
        expect.soft(await splitDateTimes(page), `${state}：拆開的日期時間`).toEqual([]);
        const { pageScrollWidth, viewportWidth } = await layoutReport(page);
        expect.soft(pageScrollWidth, `${state}：整頁水平捲動`).toBeLessThanOrEqual(viewportWidth);
      }
    }
  });
}

test('平常字級、格子最窄時，日期時間放得下就寫在一行（T341；CODE21-001、QA21-005；FR-067）', async ({
  page,
}) => {
  await openBaziPage(page);
  // 首步交運是 2009-05-20 00:00：沒有最窄的數字「1」，是較寬的日期。
  await fillBirthForm(page, {
    ...CASE_18_1,
    year: '2006',
    month: '11',
    day: '15',
    gender: 'female',
  });
  await submitAndWaitForChart(page);
  await expandAll(page);
  const qiyun = page.getByTestId('dayun-qiyun');
  await expectText(qiyun, '2009-05-20 00:00');
  // 345、1209 px 起多一欄，格子最窄，約 140 px。字寬隨平台而不同，所以逐一檢查；視窗每寬 1 px，格子寬 0.5 px。
  const widths = [...Array.from({ length: 12 }, (_, i) => 345 + i), 1212];
  const spares: number[] = [];
  for (const width of widths) {
    await page.setViewportSize({ width, height: 900 });
    expect.soft(await splitDateTimes(page), `${width} px：拆開的日期時間`).toEqual([]);
    expect.soft(await cutTexts(page), `${width} px：被切掉的文字`).toEqual([]);
    const [firstTransition] = await dateTimesIn(qiyun);
    spares.push(firstTransition!.room - firstTransition!.width);
  }
  // 有一種寬度剛好放得下，才檢查得出寬度上限少了 2 px。
  const smallestSpare = Math.min(...spares.filter((spare) => spare >= 0));
  expect(smallestSpare, `放得下時最少剩幾 px（${spares.join('、')}）`).toBeLessThan(2);
});

for (const { name, birth, shown, dateTime, widths } of [
  {
    name: '候選命盤的說明句',
    birth: CASE_LICHUN_DAY,
    shown: '「立春」交接時刻（2024-02-04 16:27（UTC+08:00））',
    dateTime: '（2024-02-04 16:27',
    widths: [375, 393, 412, 430, 450],
  },
  {
    name: '時辰內遇到中氣交接的標題',
    birth: { ...CASE_LICHUN_DAY, day: '19', unknownTime: false, shichen: 'wu' },
    shown: '雨水交接（2024-02-19 12:13）',
    dateTime: '（2024-02-19 12:13）',
    widths: [360, 375],
  },
]) {
  test(`平常字級：${name}不拆開日期時間，行末不留單獨的「（」（T341；CODE21-002；FR-067）`, async ({
    page,
  }) => {
    await openBaziPage(page);
    await fillBirthForm(page, birth);
    await submitAndWaitForChart(page);
    await expandAll(page);
    await expect(page.getByText(shown)).toBeVisible();
    // 括號和日期時間在同一個元素裡，才不會被拆到兩行；寫在外面的括號，下面的檢查看不到。
    await expect(page.getByText(dateTime, { exact: true })).toBeVisible();
    for (const width of widths) {
      await page.setViewportSize({ width, height: 900 });
      expect.soft(await splitDateTimes(page), `${width} px：拆開的日期時間`).toEqual([]);
    }
  });
}

for (const width of [360, 1280]) {
  test.describe(`${width} px 流派設定（T161）`, () => {
    test.use({ viewport: { width, height: 900 } });

    test('US7 #9、#10：展開設定並顯示年界說明與「依舊設定」時，沒有整頁水平捲動', async ({
      page,
    }) => {
      await openBaziPage(page);
      await fillBirthForm(page, CASE_YEAR_BOUNDARY);
      await submitAndWaitForChart(page);
      await openComparisonOptions(page);
      await openFolds(page, 'basics');
      await expect(page.getByTestId('year-boundary')).toBeVisible();
      await expectNoHorizontalOverflow(page, '展開流派設定');

      const lastSetting = page.locator('#bazi-tiande-zhongyue');
      if (width === 1280) {
        // 看著命盤中段也能切換設定：表單自己捲動，命盤不跟著離開。
        await scrollToMiddle(chartView(page));
        const scrolled = await page.evaluate(() => window.scrollY);
        await lastSetting.scrollIntoViewIfNeeded();
        await expect(lastSetting).toBeInViewport({ ratio: 1 });
        expect(await page.evaluate(() => window.scrollY), '頁面的捲動位置').toBe(scrolled);
      }

      const held = await holdNextChartRequest(page);
      await lastSetting.selectOption('not_taken');
      await expect(previousSettingsNote(page)).toBeVisible();
      if (width === 1280) await expect(previousSettingsNote(page)).toBeInViewport({ ratio: 1 });
      await expectNoHorizontalOverflow(page, '依舊設定');
      held.release();
      await expect(previousSettingsNote(page)).toHaveCount(0, { timeout: CHART_TIMEOUT });
      await expect(chartView(page)).toBeVisible();
    });
  });
}
