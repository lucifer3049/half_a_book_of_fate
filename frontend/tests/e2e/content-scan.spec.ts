/**
 * 畫面內容掃描（tasks T122、T147、T161、T326、T360、T369、T378；FR-059、FR-065、FR-086、FR-092、FR-093；
 * SC-020、SC-021；US4 #4、#11、#12，US5 #7、#8）。
 * 在空白表單、表單錯誤、完整命盤（預設的擴充集；多個流年，全部展開）、擴充集＋童子煞命盤、
 * 部分命盤與候選命盤（多個流年）、錯誤畫面中，禁用字串出現 0 次；每項神煞都附
 * 中性說明，神煞區塊、四柱表的神煞列與下方逐項點開的神煞說明都沒有警示或恐慌性用語（逐個文字節點讀取，
 * 比對規則見 `../panicWords.ts`）。展開的幾點幾分、大運的事件與名詞說明也在內。
 * 同樣的畫面也不寫神煞兩組的內部名稱「擴充」「核心集」（ui-content §12）。
 * 掃描範圍：body 全部文字（含收合區塊）、可供輔助科技讀取的屬性與文件標題。
 * 對真實後端執行；§18.1 案例抄自 spec US4 #1、#11，部分與候選命盤抄自 US5 #1、#2。
 */
import { expect, test, type Locator, type Page } from '@playwright/test';
import { panicWordsIn, placedTexts } from '../panicWords';
import {
  CASE_18_1,
  CASE_US10,
  CASE_US2_15,
  CASE_YEAR_BOUNDARY,
  appliedSetting,
  candidateChart,
  chartView,
  chooseOption,
  chooseTime,
  chooseYear,
  errorPanel,
  expandAll,
  fillBirthForm,
  liunianDetail,
  openBaziPage,
  openComparisonOptions,
  pillarDetailsButton,
  sectionOf,
  shenshaNotes,
  showCandidateCharts,
  showPartialChart,
  submitAndWait,
  submitAndWaitForChart,
  submitButton,
} from './support';

/** FR-059、SC-020：日主強弱、用神、喜忌、吉凶、格局成敗或清濁、解讀段落相關字樣。 */
const FORBIDDEN = [
  '日主強弱',
  '強弱',
  '旺衰',
  '身強',
  '身弱',
  '用神',
  '喜神',
  '忌神',
  '喜忌',
  '吉凶',
  '格局成敗',
  '成敗',
  '清濁',
  '怎麼看這張盤',
  '解讀',
];

/** 神煞兩組的內部名稱：八字頁的固定文字都不寫，AI 說明的回答不在此限（FR-086；ui-content §12）。 */
const INTERNAL_SET_NAMES = ['擴充', '核心集'];

/** SC-021：神煞區塊與神煞說明的警示或恐慌性用語。元件測試與後端測試都讀這一份，格式不要改。 */
const PANIC_WORDS = ['凶', '災', '血光', '危險', '小心', '厄運'];

const NEUTRAL_NOTE = '傳統象徵說法，僅供文化參考';

async function screenText(page: Page): Promise<string> {
  return page.evaluate(() => {
    const parts = [document.title, document.body.textContent ?? ''];
    const attributes = ['aria-label', 'aria-description', 'title', 'alt', 'placeholder'];
    for (const el of Array.from(document.body.querySelectorAll('*'))) {
      for (const name of attributes) {
        const value = el.getAttribute(name);
        if (value) parts.push(value);
      }
    }
    return parts.join('\n');
  });
}

async function expectNoForbidden(page: Page, state: string): Promise<void> {
  const text = await screenText(page);
  const hits = FORBIDDEN.filter((word) => text.includes(word));
  expect(hits, `${state}：禁用字串`).toEqual([]);
  const names = INTERNAL_SET_NAMES.filter((word) => text.includes(word));
  expect(names, `${state}：神煞兩組的內部名稱`).toEqual([]);
}

/**
 * 約定 §0：命盤上不出現英文代碼或 JSON Pointer。版本摘要本來就列出設定與版本代碼，不在此列。
 */
async function expectNoCodes(page: Page, state: string): Promise<void> {
  const text = await chartView(page).evaluate((view) => {
    const copy = view.cloneNode(true) as Element;
    copy.querySelector('section.version')?.remove();
    return copy.textContent ?? '';
  });
  expect(text.match(/[A-Za-z]+_\w+|\/[a-z]\w*/g) ?? [], `${state}：代碼`).toEqual([]);
}

/** FR-086：「自坐」只指四柱表那一列、它的說明與「土的長生」的補充，不用來稱呼神煞。 */
async function expectNoShenshaSelfSeat(page: Page): Promise<void> {
  const text = await screenText(page);
  expect(text).toContain('落在本柱（不算命中）');
  expect(text).not.toContain('神煞自坐');
  const shensha = await page.locator('section[aria-labelledby="shensha-title"]').textContent();
  expect(shensha).not.toContain('自坐');
}

async function expectNoPanicWords(block: Locator): Promise<void> {
  expect(panicWordsIn(await block.evaluate(placedTexts), PANIC_WORDS)).toEqual([]);
}

/** 四柱表的神煞列；隨細項展開。 */
function shenshaRow(scope: Page | Locator): Locator {
  return scope.locator('tr[id$="pillar-shensha"]');
}

async function expectNeutralShensha(shensha: Locator): Promise<void> {
  const entries = shensha.locator('[data-shensha-item], [data-shensha-flag]');
  const count = await entries.count();
  expect(count).toBeGreaterThan(0);
  for (const entry of await entries.all()) {
    await expect(entry.locator('.shensha-note')).toHaveText(NEUTRAL_NOTE);
  }
  await expectNoPanicWords(shensha);
}

/** 四柱表的神煞列與下方的神煞說明（FR-092）：逐項點開後，每項都附中性說明，沒有恐慌性用語。 */
async function expectNeutralNotes(scope: Page | Locator): Promise<void> {
  const details = pillarDetailsButton(scope);
  if ((await details.getAttribute('aria-expanded')) === 'false') await details.click();
  await expect(shenshaRow(scope)).toBeVisible();
  await expectNoPanicWords(shenshaRow(scope));
  const notes = shenshaNotes(scope);
  await expect(notes).toBeVisible();
  const items = await notes.locator('details').all();
  expect(items.length).toBeGreaterThan(0);
  for (const item of items) {
    if ((await item.getAttribute('open')) === null) await item.locator('summary').click();
    await expect(item.locator('p').last()).toBeVisible();
    await expect(item.locator('p').last()).toHaveText(NEUTRAL_NOTE);
  }
  await expectNoPanicWords(notes);
}

test('US4 #4：空白表單與表單錯誤沒有禁用字串', async ({ page }) => {
  await openBaziPage(page);
  // 只填幾點幾分：四題的說明都照常顯示，連同流派細項一起掃描。
  await chooseTime(page, '00:30');
  await expect(page.locator('fieldset[data-setting] input[type="radio"]')).toHaveCount(8);
  await expect(page.locator('#calendar-late-zi-hour-stem-basis')).toHaveCount(1);
  await expectNoForbidden(page, '空白表單');
  await page.locator('#birth-date').fill('19881340');
  await page.locator('#birth-place').fill('大阪');
  await expect(page.getByTestId('birth-date-read')).toContainText('讀不懂');
  await expectNoForbidden(page, '讀不懂的輸入');
  for (const choice of ['early_zi', 'late_zi', 'unknown']) {
    await page.locator('#birth-hour').selectOption(choice);
    await expect(page.locator('#birth-hour-note')).not.toBeEmpty();
    await expectNoForbidden(page, `出生時間 ${choice}`);
  }
  await submitButton(page).click();
  await expect(page.locator('.birth .field-error').first()).toBeVisible();
  await expectNoForbidden(page, '表單錯誤');
});

test('US4 #4：完整命盤（預設設定、多個流年）沒有禁用字串，神煞皆附中性說明', async ({ page }) => {
  await openBaziPage(page);
  await fillBirthForm(page, CASE_18_1);
  await submitAndWaitForChart(page);
  await expectNoForbidden(page, '完整命盤');
  for (const year of ['1990', '1994', '1997', '2006', '2024', '2097']) {
    await chooseYear(page, year);
    await expect(liunianDetail(page)).toContainText(`${year} 年`);
    await expectNoForbidden(page, `流年 ${year}`);
  }
  await expandAll(page);
  // 第二十輪新增的內容都在畫面上，才不會空掃。
  await page.locator('input[name="dayun-choice"][value="3"]').check();
  await expect(page.getByTestId('dayun-step-events').getByRole('listitem')).toHaveCount(8);
  await expect(page.getByTestId('liunian-year-note')).toBeVisible();
  await expect(
    sectionOf(page, 'relations-title').getByText('干支關係名詞說明', { exact: true }),
  ).toBeVisible();
  await expect(page.getByTestId('exact-clock').locator('#birth-time')).toBeVisible();
  const support = page.locator('details[data-section="support"]');
  await expect(support.locator('dl').first()).toBeVisible();
  await support.locator('.term-guide summary').click();
  await expect(support).not.toContainText(/強|弱|得令|失令|得地|得勢|得助|總數|分數/);
  await expectNoForbidden(page, '完整命盤（全部展開）');
  await expectNoCodes(page, '完整命盤（全部展開）');
  await expectNoShenshaSelfSeat(page);
  // 兩組神煞與採用設定都在畫面上，也在上面掃描的範圍內。
  const shensha = page.locator('section[aria-labelledby="shensha-title"]');
  await expect(shensha.getByRole('heading', { level: 3 })).toHaveText([
    '常用的神煞',
    '其他神煞',
    '落在本柱（不算命中）',
  ]);
  await expect(appliedSetting(page, '神煞集合')).toHaveText('多列一些');
  await expectNeutralShensha(shensha);
  await expectNeutralNotes(page);
});

test('US4 #12：神煞只列常用的時，命盤與採用設定也不寫內部名稱（T378；FR-086）', async ({
  page,
}) => {
  await openBaziPage(page);
  await fillBirthForm(page, CASE_18_1);
  await openComparisonOptions(page);
  await chooseOption(page, 'shensha_set', 'core');
  await submitAndWaitForChart(page);
  await expandAll(page);
  await expect(appliedSetting(page, '神煞集合')).toHaveText('只列常用的');
  await expect(page.locator('[data-shensha-group] h3')).toHaveText(['常用的神煞']);
  await expectNoForbidden(page, '神煞只列常用的');
});

test('US2 #15、US4 #11：第十九輪新增的神煞與災煞沒有禁用字串與恐慌性用語（T299、T369；SC-021）', async ({
  page,
}) => {
  await openBaziPage(page);
  await fillBirthForm(page, CASE_US2_15);
  await submitAndWaitForChart(page);
  await expandAll(page);
  const shensha = page.locator('section[aria-labelledby="shensha-title"]');
  for (const name of [
    '福星貴人',
    '德秀貴人',
    '飛刃',
    '太極貴人',
    '六甲空亡',
    '紅艷煞',
    '八專日',
    '勾絞煞',
    '六厄',
    '災煞',
  ]) {
    await expect(shensha.getByText(name, { exact: true }).first()).toBeVisible();
  }
  // 四柱表的年柱、時柱各一個，說明列成一項；下面的掃描才有掃到。
  await expect(shenshaRow(page).getByText('災煞', { exact: true })).toHaveCount(2);
  await expect(shenshaNotes(page).getByText('災煞', { exact: true })).toHaveCount(1);
  await expectNoForbidden(page, 'US2 #15 命盤');
  await expectNoCodes(page, 'US2 #15 命盤');
  await expectNoShenshaSelfSeat(page);
  await expectNeutralShensha(shensha);
  await expectNeutralNotes(page);
});

test('US4 #11：擴充集＋童子煞命盤沒有禁用字串與恐慌性用語，每項神煞附中性說明', async ({
  page,
}) => {
  await openBaziPage(page);
  await fillBirthForm(page, { ...CASE_18_1, tongziSha: true });
  await submitAndWaitForChart(page);
  await expectNoForbidden(page, '擴充集命盤');
  await expectNeutralShensha(page.locator('section[aria-labelledby="shensha-title"]'));
  await expectNeutralNotes(page);
});

test('US5 #7：部分命盤（多個流年）沒有禁用字串與代碼，神煞皆附中性說明', async ({ page }) => {
  await showPartialChart(page);
  await expectNoForbidden(page, '部分命盤');
  // 出生年、首步與第 2 步交運年、一般年份、第 10 步結束年（首步 2002 年加 100 年，FR-034）。
  for (const year of ['1996', '2002', '2012', '2026', '2102']) {
    await chooseYear(page, year);
    await expect(liunianDetail(page)).toContainText(`${year} 年`);
    await expectNoForbidden(page, `部分命盤，流年 ${year}`);
    await expectNoCodes(page, `部分命盤，流年 ${year}`);
  }
  await expectNeutralShensha(sectionOf(page, 'shensha-title'));
  await expectNeutralNotes(page);
});

test('US5 #8：候選命盤（多個流年）沒有禁用字串與代碼，兩張的神煞皆附中性說明', async ({ page }) => {
  await showCandidateCharts(page);
  await expectNoForbidden(page, '候選命盤');
  const before = candidateChart(page, 'before_transition');
  const after = candidateChart(page, 'after_transition');
  // 2023 年只有交接前那張有，2134 年只有交接後那張有（FR-034）；2033 年兩張都有未定段。
  for (const [year, chart] of [
    ['2023', before],
    ['2033', before],
    ['2134', after],
  ] as const) {
    await chooseYear(chart, year);
    await expect(liunianDetail(chart)).toContainText(`${year} 年`);
    await expectNoForbidden(page, `候選命盤，流年 ${year}`);
    await expectNoCodes(page, `候選命盤，流年 ${year}`);
  }
  await expectNeutralShensha(sectionOf(page, 'before-shensha-title'));
  await expectNeutralShensha(sectionOf(page, 'after-shensha-title'));
  await expectNeutralNotes(before);
  await expectNeutralNotes(after);
});

test('US7 #9、US9 #9：兩層對照選項與年界說明沒有禁用字串與代碼', async ({ page }) => {
  await openBaziPage(page);
  await fillBirthForm(page, CASE_YEAR_BOUNDARY);
  await submitAndWaitForChart(page);
  // 掃描含收合的兩層選項；先確認設定與說明都在畫面上，才不會空掃。
  await expect(page.locator('fieldset[data-setting]')).toHaveCount(4);
  // 中午 12 點出生：「時柱的天干怎麼推」不顯示。其餘 12 項在神煞選「多列一些」（預設）時都在。
  const selects = page.locator('[data-testid="expert-settings"] select');
  await expect(selects).toHaveCount(12);
  await openComparisonOptions(page);
  await chooseOption(page, 'shensha_set', 'core');
  await expect(selects).toHaveCount(9);
  await chooseOption(page, 'shensha_set', 'extended');
  await expect(selects).toHaveCount(12);
  await expect(page.getByTestId('year-boundary')).toContainText('紫微斗數');
  await expectNoForbidden(page, '年界差異命盤');
  await expectNoCodes(page, '年界差異命盤');
});

test('US10 #10：收合與全部展開時，各種命盤都沒有禁用字串與代碼（T274；SC-020）', async ({
  page,
}) => {
  for (const [state, show] of [
    [
      '1988-04-25 卯時',
      async () => {
        await openBaziPage(page);
        await fillBirthForm(page, CASE_US10);
        await submitAndWaitForChart(page);
      },
    ],
    ['部分命盤', () => showPartialChart(page)],
    ['候選命盤', () => showCandidateCharts(page)],
  ] as const) {
    await show();
    await expectNoForbidden(page, `${state}（收合）`);
    await expandAll(page);
    await expect(page.getByTestId('seasonal-states').first()).toBeVisible();
    await expect(page.getByTestId('commander-current').first()).toBeVisible();
    for (const luck of ['childhood', '1']) {
      await page.locator(`input[name$="dayun-choice"][value="${luck}"]`).first().check();
      await expect(page.getByTestId('luck-years').first()).toBeVisible();
      await expectNoForbidden(page, `${state}（全部展開，${luck}）`);
      await expectNoCodes(page, `${state}（全部展開，${luck}）`);
    }
    // 最後掃描的是第 1 步，含這一步的事件（T326）。
    await expect(page.getByTestId('dayun-step-events').first()).toBeVisible();
  }
});

test('錯誤畫面沒有禁用字串', async ({ page }) => {
  await openBaziPage(page);
  await fillBirthForm(page, { ...CASE_18_1, month: '2', day: '30' });
  await submitAndWait(page);
  await expect(errorPanel(page)).toBeVisible();
  await expectNoForbidden(page, '錯誤畫面');
});
