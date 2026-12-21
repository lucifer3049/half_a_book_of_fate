/**
 * 畫面內容掃描（tasks T122；FR-059、FR-065；SC-020、SC-021；US4 #4、#11）。
 * 在空白表單、表單錯誤、完整命盤（核心集；10 步大運；多個流年）、擴充集＋童子煞命盤、
 * 錯誤畫面中，禁用字串出現 0 次；每項神煞都附中性說明，神煞區塊沒有警示或恐慌性用語。
 * 掃描範圍：body 全部文字（含收合區塊）、可供輔助科技讀取的屬性與文件標題。
 * 對真實後端執行；§18.1 案例抄自 spec US4 #1、#11。
 */
import { expect, test, type Locator, type Page } from '@playwright/test';
import {
  CASE_18_1,
  errorPanel,
  fillBirthForm,
  liunianDetail,
  openBaziPage,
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

/** SC-021：神煞區塊的警示或恐慌性用語（神煞傳統名稱不含這些字）。 */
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
}

async function expectNeutralShensha(shensha: Locator): Promise<void> {
  const entries = shensha.locator('[data-shensha-item], [data-shensha-flag]');
  const count = await entries.count();
  expect(count).toBeGreaterThan(0);
  for (const entry of await entries.all()) {
    await expect(entry.locator('.shensha-note')).toHaveText(NEUTRAL_NOTE);
  }
  const text = (await shensha.textContent()) ?? '';
  expect(PANIC_WORDS.filter((word) => text.includes(word))).toEqual([]);
}

test('US4 #4：空白表單與表單錯誤沒有禁用字串', async ({ page }) => {
  await openBaziPage(page);
  await expectNoForbidden(page, '空白表單');
  await submitButton(page).click();
  await expect(page.locator('.birth .field-error').first()).toBeVisible();
  await expectNoForbidden(page, '表單錯誤');
});

test('US4 #4：完整命盤（核心集、10 步、多個流年）沒有禁用字串，神煞皆附中性說明', async ({
  page,
}) => {
  await openBaziPage(page);
  await fillBirthForm(page, CASE_18_1);
  await submitAndWaitForChart(page);
  await expectNoForbidden(page, '完整命盤');
  await page.getByRole('radio', { name: '10 步' }).check();
  for (const year of ['1990', '1994', '1997', '2006', '2024', '2097']) {
    await page.getByLabel('選擇流年').selectOption(year);
    await expect(liunianDetail(page)).toContainText(`${year} 年`);
    await expectNoForbidden(page, `流年 ${year}`);
  }
  await expectNeutralShensha(page.locator('section[aria-labelledby="shensha-title"]'));
});

test('US4 #11：擴充集＋童子煞命盤沒有禁用字串與恐慌性用語，每項神煞附中性說明', async ({
  page,
}) => {
  await openBaziPage(page);
  await fillBirthForm(page, { ...CASE_18_1, extendedShensha: true, tongziSha: true });
  await submitAndWaitForChart(page);
  await expectNoForbidden(page, '擴充集命盤');
  await expectNeutralShensha(page.locator('section[aria-labelledby="shensha-title"]'));
});

test('錯誤畫面沒有禁用字串', async ({ page }) => {
  await openBaziPage(page);
  await fillBirthForm(page, { ...CASE_18_1, month: '2', day: '30' });
  await submitAndWait(page);
  await expect(errorPanel(page)).toBeVisible();
  await expectNoForbidden(page, '錯誤畫面');
});
