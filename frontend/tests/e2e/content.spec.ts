/**
 * 摘要卡、收合區塊與新內容的端對端流程（tasks T274、T326、T378；FR-058、FR-061、FR-062、FR-074、FR-078～FR-084、
 * FR-089；SC-030、SC-032；US10 #3、#5～#12；contracts/ui-content.md）。對真實後端執行，資料皆為合成。
 *
 * 預期值抄自 spec US10 與 quickstart §5.7。裝置時間固定為 2026-12-25，摘要卡的目前大運與今年流年
 * 才有固定答案。無障礙、內容掃描與整頁水平捲動另在 a11y、content-scan、responsive 三個檔驗。
 */
import { expect, test, type Locator, type Page } from '@playwright/test';
import {
  CASE_18_1,
  CASE_HOUR_UNKNOWN,
  CASE_US10,
  affectedFields,
  appliedSetting,
  candidateChart,
  chartView,
  chooseOption,
  expandAll,
  expectText,
  fillBirthForm,
  currentLuck,
  foldOf,
  liunianDetail,
  luckCard,
  openBaziPage,
  openComparisonOptions,
  openFolds,
  partialNotice,
  pillarDetailsButton,
  readPillars,
  sectionOf,
  submitAndWaitForChart,
  type BirthInput,
  type FoldName,
} from './support';

const FOLDS: readonly [name: FoldName, heading: string][] = [
  ['luck', '大運與流年'],
  ['support', '日主有哪些支撐'],
  ['elements', '五行'],
  ['commander', '司令'],
  ['ten-gods', '十神計數'],
  ['relations', '干支關係與伏吟'],
  ['geju', '格局名稱與候選'],
  ['auxiliary', '胎元、胎息、命宮、身宮'],
  ['basics', '基本資料'],
  ['advanced', '進階資料'],
];

const UNDETERMINED_NOTE = /有兩種可能|部分無法判定/;

test.beforeEach(async ({ page }) => {
  await page.clock.setFixedTime(new Date('2026-12-25T12:00:00+08:00'));
});

async function show(page: Page, input: BirthInput): Promise<void> {
  await openBaziPage(page);
  await fillBirthForm(page, input);
  await submitAndWaitForChart(page);
}

test('T385：US10 #13～15，開合不送請求，幫、不幫與沒有的樣式一致', async ({ page }) => {
  const styles = [];
  for (const [input, value] of [
    [CASE_US10, '幫庚金'],
    [CASE_18_1, '不幫庚金'],
    [CASE_HOUR_UNKNOWN, '已知的柱裡沒有'],
  ] as const) {
    await show(page, input);
    const block = foldOf(page, 'support');
    await expect(block).toHaveCount(1);
    await expect(block).not.toHaveAttribute('open');
    const requests: string[] = [];
    const record = (r: import('@playwright/test').Request) => requests.push(r.method());
    page.on('request', record);
    const summary = block.locator('> summary');
    await summary.press('Enter');
    const result = block.getByText(value, { exact: true });
    await expect(result).toBeVisible();
    styles.push(
      await result.evaluate((el) => [getComputedStyle(el).color, getComputedStyle(el).fontWeight]),
    );
    await summary.press('Space');
    await expect(result).toBeHidden();
    page.off('request', record);
    expect(requests).toEqual([]);
  }
  expect(styles[1]).toEqual(styles[0]);
  expect(styles[2]).toEqual(styles[0]);
});

function squash(text: string): string {
  return text.replace(/\s+/g, '');
}

/** 摘要卡的每一項，名稱與內容連寫。 */
async function digestItems(scope: Page | Locator): Promise<string[]> {
  const items = scope.locator('[data-testid="chart-digest"] > dl > div');
  return (await items.allInnerTexts()).map(squash);
}

/** 有未定提示的區塊與提示文字。 */
async function foldNotes(scope: Page | Locator): Promise<Partial<Record<FoldName, string>>> {
  const notes: Partial<Record<FoldName, string>> = {};
  for (const [name] of FOLDS) {
    const text = (await foldOf(scope, name).locator('> summary').innerText()).match(
      UNDETERMINED_NOTE,
    );
    if (text) notes[name] = text[0];
  }
  return notes;
}

async function visibleTexts(target: Locator): Promise<string[]> {
  const texts: string[] = [];
  for (const item of await target.all()) {
    if (await item.isVisible()) texts.push((await item.innerText()).trim());
  }
  return texts;
}

function moreButton(
  scope: Page | Locator,
  name: `${'' | '交接前 ' | '交接後 '}${'全部展開' | '全部收起'}`,
): Locator {
  return scope.getByRole('button', { name, exact: true });
}

/** 排盤之後的所有後端請求。 */
function watchApi(page: Page): { count: () => number } {
  let count = 0;
  page.on('request', (request) => {
    if (new URL(request.url()).pathname.startsWith('/api/')) count += 1;
  });
  return { count: () => count };
}

/** 四柱表某一列各柱的文字。 */
async function pillarRow(scope: Page | Locator, heading: string): Promise<string[]> {
  const row = scope
    .locator('table.pillars-table tbody tr')
    .filter({ has: scope.getByRole('rowheader', { name: heading, exact: true }) });
  return (await row.locator('td').allInnerTexts()).map(squash);
}

/** 大運十年表各列，欄位以空白相隔。 */
async function luckYears(scope: Page | Locator): Promise<string[]> {
  const rows = scope.locator('[data-testid="luck-years"] tbody tr');
  const lines: string[] = [];
  for (const row of await rows.all()) {
    lines.push((await row.locator('th, td').allInnerTexts()).map(squash).join(' '));
  }
  return lines;
}

/** 大運或流年與原局的事件，一筆一項。 */
async function eventTexts(events: Locator): Promise<string[]> {
  return (await events.getByRole('listitem').allInnerTexts()).map(squash);
}

for (const width of [360, 1280]) {
  test.describe(`${width} px`, () => {
    test.use({ viewport: { width, height: 900 } });

    test('US10 #5、#10：首次只看到摘要、四柱、當步大運與流年和標題；全部展開後都看得到，不發請求', async ({
      page,
    }) => {
      await show(page, CASE_US10);
      const requests = watchApi(page);
      const view = chartView(page);

      expect(await digestItems(page)).toEqual([
        '日主庚金',
        '生肖龍以立春換年',
        '星座金牛座',
        '目前大運庚申2021–2031年',
        '今年流年丙午2026年，立春起',
      ]);
      const headings = view.locator('h2, h3');
      const shownHeadings = async () => (await visibleTexts(headings)).map(squash);
      const firstHeadings = [
        '摘要',
        '四柱',
        '當步大運與流年',
        '大運2021起',
        '流年2026',
        '想看更多',
        ...FOLDS.map(([, heading]) => heading),
      ];
      expect(await shownHeadings()).toEqual(firstHeadings);
      // 日主庚：庚申比肩，藏庚壬戊；丙午七殺，藏丁己（手查藏干與十神）。
      await expect(currentLuck(page)).toBeVisible();
      await expectText(luckCard(page, 'dayun'), '十神比肩天干庚陽金地支申陽金');
      await expectText(luckCard(page, 'dayun'), '藏干庚金比肩壬水食神戊土偏印');
      await expectText(luckCard(page, 'liunian'), '十神七殺天干丙陽火地支午陽火');
      await expectText(luckCard(page, 'liunian'), '藏干丁火正官己土正印');
      await expect(view.getByRole('checkbox')).toHaveCount(0);
      expect(await visibleTexts(view.locator('table.pillars-table tbody th'))).toEqual([
        '十神',
        '天干',
        '地支',
        '藏干',
      ]);
      // 名詞說明只看得到四柱的標題，內容收合（FR-074、FR-088）。
      expect(await visibleTexts(view.locator('.term-guide > summary'))).toEqual(['四柱名詞說明']);
      expect(await visibleTexts(view.locator('.term-guide dt'))).toEqual([]);
      await expect(view.getByRole('note', { name: '傳統文化提示' })).toBeVisible();
      await expect(view.getByRole('navigation', { name: '接著看' })).toBeVisible();
      // 只知時辰、沒有未定內容：不多出提示卡，也沒有短字（US10 #5、#6）。
      await expect(partialNotice(page)).toHaveCount(0);
      expect(await foldNotes(page)).toEqual({});
      await expectText(foldOf(page, 'basics').locator('> summary'), '只知時辰');
      await expectText(foldOf(page, 'geju').locator('> summary'), '候選、非定論');

      const columns = await page
        .locator('[data-testid="chart-digest"] > dl')
        .evaluate((list) => getComputedStyle(list).gridTemplateColumns.split(' ').length);
      expect(columns, '摘要的欄數').toBe(width === 360 ? 2 : 5);

      await moreButton(page, '全部展開').click();
      for (const [name] of FOLDS) await expect(foldOf(page, name)).toHaveAttribute('open');
      const sections = view.locator('section[aria-labelledby]');
      expect(await sections.count()).toBeGreaterThan(FOLDS.length);
      for (const section of await sections.all()) await expect(section).toBeVisible();
      expect(await visibleTexts(view.locator('table.pillars-table tbody th'))).toEqual([
        '十神',
        '天干',
        '地支',
        '藏干',
        '長生',
        '自坐',
        '納音',
        '落空亡',
        '柱空亡',
        '神煞',
      ]);
      await expectText(page.getByTestId('seasonal-states'), '辰月：土旺、金相、火休、木囚、水死');
      await expect(page.getByTestId('commander-current')).toHaveText(/^\s*戊土\s*$/);
      expect(await pillarRow(page, '自坐')).toEqual(['冠帶', '冠帶', '衰', '病']);
      // 戊辰、丙辰、庚戌、己卯，依六甲旬空手查（FR-085）。
      expect(await pillarRow(page, '柱空亡')).toEqual(['戌亥', '子丑', '寅卯', '申酉']);

      await moreButton(page, '全部收起').click();
      expect(await shownHeadings()).toEqual(firstHeadings);
      expect(requests.count()).toBe(0);
    });

    test('US10 #11：選一步大運列十年，點年份同步；童限列小運，不發請求', async ({ page }) => {
      await show(page, CASE_US10);
      const requests = watchApi(page);
      await openFolds(page, 'luck');
      const luck = (value: string) => page.locator(`input[name="dayun-choice"][value="${value}"]`);
      await luck('4').check();
      const pillars = await page.locator('table.pillars-table').innerText();
      const rows = await luckYears(page);
      expect(rows).toHaveLength(10);
      expect(rows[0]).toMatch(/^2021辛丑 /);
      expect(rows[5]).toBe('2026今年丙午 七殺 39');
      expect(rows[9]).toMatch(/^2030庚戌 /);
      await expectText(
        page.getByTestId('luck-years-later'),
        '2031 年換運前仍屬這一步，可在年份選單選到。',
      );

      const year2025 = page.getByTestId('luck-years').getByRole('button', { name: /2025/ });
      await year2025.click();
      await expect(year2025).toHaveAttribute('aria-pressed', 'true');
      await expect(luckCard(page, 'liunian').locator('.ganzhi-char')).toHaveText(['乙', '巳']);
      await expectText(luckCard(page, 'liunian').getByRole('heading'), '流年 2025');
      await expect(page.getByLabel('選擇流年')).toHaveValue('2025');
      await expect(liunianDetail(page)).toContainText('2025 年・乙巳');

      await luck('childhood').check();
      expect(await luckYears(page)).toEqual([
        '1988戊辰 偏印 1 庚辰比肩',
        '1989己巳 正印 2 辛巳劫財',
        '1990庚午 比肩 3 壬午食神',
        '1991辛未 劫財 4 癸未傷官',
      ]);
      await expectText(luckCard(page, 'dayun'), '大運 童限');
      await luck('all').check();
      await expect(page.getByTestId('luck-years')).toHaveCount(0);
      expect(await page.locator('table.pillars-table').innerText(), '四柱表不變').toBe(pillars);
      expect(requests.count()).toBe(0);
    });
  });
}

test('US10 #12：選一步大運就列出它與原局的事件，流年用同一種寫法，不發請求', async ({ page }) => {
  await show(page, CASE_18_1);
  const requests = watchApi(page);
  await openFolds(page, 'luck');
  const luck = (value: string) => page.locator(`input[name="dayun-choice"][value="${value}"]`);
  const stepEvents = page.getByTestId('dayun-step-events');
  await luck('all').check();
  await expect(stepEvents).toHaveCount(0);

  await luck('3').check();
  await expectText(stepEvents.getByRole('heading'), '第 3 步大運（甲申）與原局的事件');
  expect(await eventTexts(stepEvents)).toEqual([
    '天干相沖：大運甲、年干庚',
    '天干相沖：大運甲、日干庚',
    '地支六合：大運申、月支巳',
    '地支六合：大運申、時支巳',
    '三刑（兩兩）：大運申、月支巳',
    '三刑（兩兩）：大運申、時支巳',
    '六破：大運申、月支巳',
    '六破：大運申、時支巳',
  ]);

  await page.getByLabel('選擇流年').selectOption('2024');
  await expectText(liunianDetail(page), '2024 年・甲辰');
  expect(await eventTexts(page.getByTestId('liunian-natal-events'))).toEqual([
    '天干相沖：流年甲、年干庚',
    '天干相沖：流年甲、日干庚',
    '自刑：流年辰、日支辰',
  ]);
  await expectText(
    page.getByTestId('liunian-year-note'),
    '年份按西元年列出；干支從當年立春起算，立春前仍屬前一年的干支。所屬大運以交運時刻分段。',
  );

  await luck('childhood').check();
  await expect(stepEvents).toHaveCount(0);
  await luck('3').check();
  await expect(stepEvents).toBeVisible();
  await luck('all').check();
  await expect(stepEvents).toHaveCount(0);
  expect(requests.count()).toBe(0);
});

test('US10 #6：寅時有穀雨，列出兩個星座；大運的標題列不加註', async ({ page }) => {
  await show(page, { ...CASE_US10, day: '20', shichen: 'yin' });
  expect((await digestItems(page))[2]).toBe('星座牡羊座或金牛座可能的時間內有節氣交接');
  const notes = await foldNotes(page);
  expect(notes.luck).toBeUndefined();
  expect(notes.auxiliary).toBe('有兩種可能');
});

test('US10 #6：亥時換司令，列出兩個，標題列寫「有兩種可能」', async ({ page }) => {
  await show(page, { ...CASE_US10, day: '13', shichen: 'hai' });
  expect(await foldNotes(page)).toEqual({ commander: '有兩種可能' });
  await openFolds(page, 'commander');
  await expectText(page.getByTestId('commander-current'), '乙木或癸水', '可能的時間內換了司令');
});

test('US10 #7：時辰不詳，小運寫明無法判定，其他新項目照常', async ({ page }) => {
  await show(page, { ...CASE_US10, shichen: 'unknown' });
  await expect(partialNotice(page)).toBeVisible();
  expect((await digestItems(page)).slice(0, 3)).toEqual([
    '日主庚金',
    '生肖龍以立春換年',
    '星座金牛座',
  ]);
  await moreButton(page, '全部展開').click();
  expect(await pillarRow(page, '自坐')).toEqual(['冠帶', '冠帶', '衰']);
  await expectText(page.getByTestId('seasonal-states'), '辰月：土旺、金相、火休、木囚、水死');
  await expectText(page.getByTestId('commander-current'), '戊土');
  await page.locator('input[name="dayun-choice"][value="childhood"]').check();
  const table = page.getByTestId('luck-years');
  await expectText(table, '小運無法判定（時辰不詳）');
  await expect(table.getByRole('columnheader', { name: '小運' })).toHaveCount(0);
  expect((await luckYears(page))[0]).toBe('1988戊辰 偏印 1');
});

test('US10 #8：立春當天時辰不詳，兩張各有摘要，全部展開只管自己那一張', async ({ page }) => {
  await show(page, { ...CASE_US10, month: '2', day: '4', shichen: 'unknown' });
  const before = candidateChart(page, 'before_transition');
  const after = candidateChart(page, 'after_transition');
  expect((await digestItems(before))[1]).toBe('生肖兔以立春換年');
  expect((await digestItems(after))[1]).toBe('生肖龍以立春換年');
  await expect(page.locator('details [data-testid="candidate-chart"]')).toHaveCount(0);

  await moreButton(before, '交接前 全部展開').click();
  await expect(sectionOf(page, 'before-month-commander-title')).toBeVisible();
  await expect(sectionOf(page, 'after-month-commander-title')).toBeHidden();
  await expect(page.locator('#version-title')).toBeHidden();
});

test('US10 #9：1988-01-10 選童限預選 1988 年，1987 年仍可在年份選單選到', async ({ page }) => {
  await show(page, { ...CASE_18_1, year: '1988', month: '1', day: '10', time: '12:00' });
  await openFolds(page, 'luck');
  await page.locator('input[name="dayun-choice"][value="childhood"]').check();
  const rows = await luckYears(page);
  expect(rows[0]).toMatch(/^1988戊辰 \S+ 1 己巳/);
  expect(rows[1]).toMatch(/^1989己巳 \S+ 2 戊辰/);
  await expect(page.getByLabel('選擇流年')).toHaveValue('1988');
  await page.getByLabel('選擇流年').selectOption('1987');
  await expect(liunianDetail(page)).toContainText('1987 年');
});

test('US10 #3：改用農曆年界，年柱改變而生肖不變', async ({ page }) => {
  await show(page, { ...CASE_18_1, year: '1988', month: '2', day: '10', time: '12:00' });
  expect((await digestItems(page))[1]).toBe('生肖龍以立春換年');
  expect((await readPillars(page))[0]).toBe('戊辰');
  await openComparisonOptions(page);
  await chooseOption(page, 'year_boundary', 'lunar_new_year');
  await expect(appliedSetting(page, '年界')).toHaveText('農曆正月初一換年');
  expect((await readPillars(page))[0]).toBe('丁卯');
  expect((await digestItems(page))[1]).toBe('生肖龍以立春換年');
});

test('只改設定時維持開合，重新送出表單才全部收合；會改變結果的旗標不收合（FR-061、FR-074）', async ({
  page,
}) => {
  await show(page, CASE_18_1);
  await expect(page.locator('details [data-flag="NEAR_SHICHEN_BOUNDARY"]')).toHaveCount(0);
  await expect(page.locator('[data-flag="NEAR_SHICHEN_BOUNDARY"]')).toBeVisible();
  await openFolds(page, 'elements');
  await pillarDetailsButton(page).click();
  await openComparisonOptions(page);
  await chooseOption(page, 'shensha_set', 'core');
  await expect(appliedSetting(page, '神煞集合')).toHaveText('只列常用的');
  await expect(foldOf(page, 'elements')).toHaveAttribute('open');
  await expect(foldOf(page, 'luck')).not.toHaveAttribute('open');
  await expect(pillarDetailsButton(page)).toHaveAttribute('aria-expanded', 'true');

  await submitAndWaitForChart(page);
  await expect(foldOf(page, 'elements')).not.toHaveAttribute('open');
  await expect(pillarDetailsButton(page)).toHaveAttribute('aria-expanded', 'false');
});

test('候選命盤：共用的進階資料改設定時維持開合，重新送出才收合（CODE18-001）', async ({ page }) => {
  await show(page, { ...CASE_US10, month: '2', day: '4', shichen: 'unknown' });
  const shared = page.locator('details:has(#version-title)');
  await shared.locator('> summary').click();
  await expect(page.locator('#version-title')).toBeVisible();
  await openComparisonOptions(page);
  await chooseOption(page, 'shensha_set', 'core');
  await expect(appliedSetting(page, '神煞集合')).toHaveText('只列常用的');
  await expect(shared).toHaveAttribute('open');
  await submitAndWaitForChart(page);
  await expect(shared).not.toHaveAttribute('open');
});

/** 按鈕整個在畫面內，四個角與中心都沒有被固定列蓋住。 */
async function expectUncovered(button: Locator, state: string): Promise<void> {
  const problems = await button.evaluate((el) => {
    const { left, right, top, bottom } = el.getBoundingClientRect();
    if (top < 0 || bottom > window.innerHeight) return [`在畫面外：${top}～${bottom}`];
    const [x, y] = [(left + right) / 2, (top + bottom) / 2];
    return [
      [x, y],
      [x, top + 1],
      [x, bottom - 1],
    ].flatMap(([px, py]) =>
      el.contains(document.elementFromPoint(px!, py!)) ? [] : [`(${px}, ${py}) 被蓋住`],
    );
  });
  expect(problems, state).toEqual([]);
}

for (const { width, height } of [
  { width: 360, height: 740 },
  { width: 1280, height: 900 },
]) {
  test.describe(`${width}×${height}（QA18-001）`, () => {
    test.use({ viewport: { width, height } });

    for (const { name, input } of [
      { name: '單張命盤', input: CASE_US10 },
      { name: '候選命盤', input: { ...CASE_US10, month: '2', day: '4', shichen: 'unknown' } },
    ]) {
      test(`${name}：按「全部展開」「全部收起」後，按鈕與焦點留在畫面上`, async ({ page }) => {
        await show(page, input);
        const button = page.getByTestId('chart-more').last().getByRole('button');
        for (const next of ['全部收起', '全部展開'] as const) {
          await button.evaluate((el) => el.scrollIntoView({ block: 'center' }));
          await button.press('Enter');
          await expect(button).toHaveText(next);
          await expect(button).toBeFocused();
          await expectUncovered(button, next);
        }
      });
    }
  });
}

test('「全部展開」不展開更裡面的收合區', async ({ page }) => {
  await show(page, CASE_18_1);
  await moreButton(page, '全部展開').click();
  await expect(affectedFields(page).first()).toBeHidden();
  await expandAll(page);
  await expect(affectedFields(page).first()).toBeVisible();
});
