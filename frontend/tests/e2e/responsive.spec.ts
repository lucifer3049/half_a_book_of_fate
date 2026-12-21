/**
 * 響應式版面（tasks T121；FR-068；SC-018；US4 #9）。
 * 360 px 與 1280 px 下，空白表單、表單錯誤、完整命盤（含 10 步大運與流年明細）、錯誤畫面
 * 都沒有整頁水平捲動；除了自身可水平捲動的容器（寬表格）內部，任何可見元素都不超出視窗。
 * 對真實後端執行；§18.1 案例抄自 spec US4 #1。
 */
import { expect, test, type Page } from '@playwright/test';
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

interface LayoutReport {
  viewportWidth: number;
  pageScrollWidth: number;
  offenders: string[];
}

async function layoutReport(page: Page): Promise<LayoutReport> {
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

async function expectNoHorizontalOverflow(page: Page, state: string): Promise<void> {
  const report = await layoutReport(page);
  expect(report.pageScrollWidth, `${state}：整頁水平捲動`).toBeLessThanOrEqual(
    report.viewportWidth,
  );
  expect(report.offenders, `${state}：超出視窗的元素`).toEqual([]);
}

for (const width of [360, 1280]) {
  test.describe(`${width} px（T121）`, () => {
    test.use({ viewport: { width, height: 900 } });

    test('空白表單與表單錯誤', async ({ page }) => {
      await openBaziPage(page);
      await expectNoHorizontalOverflow(page, '空白表單');
      await submitButton(page).click();
      await expect(page.locator('.birth .field-error').first()).toBeVisible();
      await expectNoHorizontalOverflow(page, '表單錯誤');
    });

    test('完整命盤（10 步大運與流年明細）', async ({ page }) => {
      await openBaziPage(page);
      await fillBirthForm(page, CASE_18_1);
      await submitAndWaitForChart(page);
      await page.getByRole('radio', { name: '10 步' }).check();
      await page.getByLabel('選擇流年').selectOption('1994');
      await expect(liunianDetail(page)).toContainText('1994 年・甲戌');
      await expectNoHorizontalOverflow(page, '完整命盤');
      // 寬表格只在自身容器內捲動，容器本身可用（寬度不為 0）。
      for (const box of await page.locator('.table-scroll').all()) {
        const rect = await box.boundingBox();
        expect(rect?.width ?? 0).toBeGreaterThan(0);
      }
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
