/**
 * 打完字不按 Tab，直接用滑鼠點別的控制項（tasks T244；CODE17-008～010；FR-076、FR-077；
 * contracts/ui-easy-input.md §1、§5、§6.1）。按下滑鼠就離開欄位，出現或消失的說明會移動版面；那次點擊
 * 仍要有作用，而且離開欄位的結果（認出地點、換算）要先生效。jsdom 沒有版面，只能在這裡測。
 *
 * 每個情形按在版面移動後最容易落空的那一側。對真實後端執行；資料為合成案例 1988-04-25 06:30。
 */
import { expect, test, type Locator, type Page } from '@playwright/test';
import {
  CHART_PATH,
  CHART_TIMEOUT,
  appliedSetting,
  chooseOption,
  fillBirthForm,
  holdNextChartRequest,
  openBaziPage,
  openComparisonOptions,
  optionRadio,
  submitAndWaitForChart,
  type BirthInput,
} from './support';

const TAICHUNG: BirthInput = {
  year: '1988',
  month: '4',
  day: '25',
  time: '06:30',
  place: '台中市',
  gender: 'male',
};
const TOKYO: BirthInput = { ...TAICHUNG, place: '東京（日本）' };

interface ChartBody {
  longitude: number | null;
  calendar_settings: Record<string, unknown>;
  bazi_settings: Record<string, unknown>;
}

function chartBodies(page: Page): ChartBody[] {
  const bodies: ChartBody[] = [];
  page.on('request', (request) => {
    if (new URL(request.url()).pathname === CHART_PATH) {
      bodies.push(request.postDataJSON() as ChartBody);
    }
  });
  return bodies;
}

function labelOf(page: Page, input: string): Locator {
  return page.locator('label', { has: page.locator(input) });
}

function optionLabel(page: Page, setting: string, value: string): Locator {
  return labelOf(page, `input[name="${setting}"][value="${value}"]`);
}

/** 與真人相同，按下與放開之間有間隔；`edge` 是按在控制項的上緣或下緣。 */
async function press(page: Page, target: Locator, edge: 'top' | 'bottom'): Promise<void> {
  await target.scrollIntoViewIfNeeded();
  const box = (await target.boundingBox())!;
  const y = edge === 'top' ? box.y + 5 : box.y + box.height - 5;
  await page.mouse.move(box.x + box.width / 2, y);
  await page.mouse.down();
  await page.waitForTimeout(80);
  await page.mouse.up();
}

async function showChart(page: Page, birth: BirthInput): Promise<void> {
  await openBaziPage(page);
  await fillBirthForm(page, birth);
  await submitAndWaitForChart(page);
  await openComparisonOptions(page);
}

/** 只打字，不從清單選。 */
async function typePlace(page: Page, text: string): Promise<void> {
  await page.locator('#birth-place').fill(text);
  await page.keyboard.press('Escape');
}

for (const width of [360, 1280]) {
  test.describe(`${width} px：從出生地直接點`, () => {
    test.use({ viewport: { width, height: 900 } });

    for (const { text, feedback } of [
      { text: '台中', feedback: '[data-testid="place-summary"]' },
      { text: '台北', feedback: '#birth-place-error' },
    ]) {
      test(`打「${text}」後點「男」`, async ({ page }) => {
        await openBaziPage(page);
        await typePlace(page, text);
        await press(page, labelOf(page, 'input[name="gender"][value="male"]'), 'top');
        const male = page.locator('input[name="gender"][value="male"]');
        await expect(male).toBeChecked();
        await expect(male).toBeFocused();
        await expect(page.locator(feedback)).toBeVisible();
      });
    }

    test('改打「高雄」後點「換成太陽時間」：以高雄市換算一次', async ({ page }) => {
      await showChart(page, TAICHUNG);
      const bodies = chartBodies(page);
      await typePlace(page, '高雄');
      await press(page, optionLabel(page, 'true_solar_time', 'on'), 'top');
      await expect(appliedSetting(page, '真太陽時')).toHaveText('採用真太陽時', {
        timeout: CHART_TIMEOUT,
      });
      await expect(page.locator('#birth-place')).toHaveValue('高雄市');
      await expect(page.getByTestId('solar-note')).toHaveText('');
      expect(bodies).toHaveLength(1);
      expect(bodies[0]!.longitude).toBe(120.31);
    });

    test('改打「高雄」後點後面的題目', async ({ page }) => {
      await showChart(page, TAICHUNG);
      const bodies = chartBodies(page);
      await typePlace(page, '高雄');
      await press(page, optionLabel(page, 'shensha_set', 'extended'), 'top');
      await expect(appliedSetting(page, '神煞集合')).toHaveText('擴充集', {
        timeout: CHART_TIMEOUT,
      });
      await expect(page.locator('#birth-place')).toHaveValue('高雄市');
      expect(bodies).toHaveLength(1);
    });
  });

  test.describe(`${width} px：從經度欄直接點`, () => {
    test.use({ viewport: { width, height: 900 } });

    /** 東京的命盤，等待經度並已填好，焦點還在經度欄。 */
    async function fillAwaitedLongitude(page: Page, text: string): Promise<ChartBody[]> {
      await showChart(page, TOKYO);
      await chooseOption(page, 'true_solar_time', 'on');
      const bodies = chartBodies(page);
      await expect(page.locator('#birth-longitude')).toBeFocused();
      await page.keyboard.type(text);
      return bodies;
    }

    async function expectConverted(page: Page): Promise<void> {
      await expect(appliedSetting(page, '真太陽時')).toHaveText('採用真太陽時', {
        timeout: CHART_TIMEOUT,
      });
    }

    test('填 139.7 後點「女」：換算一次，也選了女', async ({ page }) => {
      const bodies = await fillAwaitedLongitude(page, '139.7');
      // 換算還在進行，欄位也要能用。
      const held = await holdNextChartRequest(page);
      await press(page, labelOf(page, 'input[name="gender"][value="female"]'), 'bottom');
      await expect(page.locator('input[name="gender"][value="female"]')).toBeChecked();
      held.release();
      await expectConverted(page);
      expect(bodies).toHaveLength(1);
      expect(bodies[0]!.longitude).toBe(139.7);
    });

    test('填 139.7 後點後面的題目：兩項都生效', async ({ page }) => {
      const bodies = await fillAwaitedLongitude(page, '139.7');
      await press(page, optionLabel(page, 'shensha_set', 'extended'), 'bottom');
      await expect(optionRadio(page, 'shensha_set', 'extended')).toBeChecked();
      await expect(appliedSetting(page, '神煞集合')).toHaveText('擴充集', {
        timeout: CHART_TIMEOUT,
      });
      await expectConverted(page);
      const last = bodies.at(-1)!;
      expect(last.longitude).toBe(139.7);
      expect(last.calendar_settings['true_solar_time']).toBe('on');
      expect(last.bazi_settings['shensha_set']).toBe('extended');
      expect(bodies).toHaveLength(2);
    });

    test('填無效的 1397 後點後面的題目：欄位說明錯誤，也選了那一題', async ({ page }) => {
      const bodies = await fillAwaitedLongitude(page, '1397');
      await press(page, optionLabel(page, 'shensha_set', 'extended'), 'top');
      await expect(optionRadio(page, 'shensha_set', 'extended')).toBeChecked();
      await expect(page.locator('#birth-longitude-error')).toBeVisible();
      expect(bodies).toHaveLength(1);
      expect(bodies[0]!.calendar_settings['true_solar_time']).toBe('off');
    });

    test('改了經度後點「換成太陽時間」：以新的經度換算', async ({ page }) => {
      await showChart(page, TAICHUNG);
      await chooseOption(page, 'true_solar_time', 'on');
      await expectConverted(page);
      await page.locator('#birth-longitude').fill('120.9');
      await chooseOption(page, 'true_solar_time', 'off');
      await expect(appliedSetting(page, '真太陽時')).not.toHaveText('採用真太陽時', {
        timeout: CHART_TIMEOUT,
      });
      const bodies = chartBodies(page);
      await page.locator('#birth-longitude').fill('121');
      await press(page, optionLabel(page, 'true_solar_time', 'on'), 'bottom');
      await expectConverted(page);
      expect(bodies).toHaveLength(1);
      expect(bodies[0]!.longitude).toBe(121);
    });
  });

  test.describe(`${width} px：其他`, () => {
    test.use({ viewport: { width, height: 900 } });

    test('年界改回預設後直接點神煞：年界收成一行，神煞仍選得到', async ({ page }) => {
      await openBaziPage(page);
      await openComparisonOptions(page);
      await chooseOption(page, 'year_boundary', 'lunar_new_year');
      await fillBirthForm(page, TAICHUNG);
      await press(page, optionLabel(page, 'year_boundary', 'lichun'), 'top');
      await expect(optionRadio(page, 'year_boundary', 'lichun')).toBeFocused();
      await press(page, optionLabel(page, 'shensha_set', 'extended'), 'bottom');
      await expect(optionRadio(page, 'shensha_set', 'extended')).toBeChecked();
      await expect(optionRadio(page, 'year_boundary', 'lichun')).toHaveCount(0);
    });

    for (const edge of ['top', 'bottom'] as const) {
      test(`年界改回預設後，再按同一題另一個選項的邊緣（${edge}）：選得到`, async ({ page }) => {
        await openBaziPage(page);
        await openComparisonOptions(page);
        await chooseOption(page, 'year_boundary', 'lunar_new_year');
        await fillBirthForm(page, TAICHUNG);
        await press(page, optionLabel(page, 'year_boundary', 'lichun'), 'top');
        await expect(optionRadio(page, 'year_boundary', 'lichun')).toBeFocused();
        const other = optionLabel(page, 'year_boundary', 'lunar_new_year');
        const box = (await other.boundingBox())!;
        // 圓角以內、離邊緣 2 px；左右兩側最容易落在單選鈕外面。
        await page.mouse.move(box.x + 14, edge === 'top' ? box.y + 2 : box.y + box.height - 2);
        await page.mouse.down();
        await page.waitForTimeout(80);
        await page.mouse.up();
        const radio = optionRadio(page, 'year_boundary', 'lunar_new_year');
        await expect(radio).toBeChecked();
        await expect(radio).toBeFocused();
      });
    }

    test('拖曳選取的生日文字後，出生地打「台中」按 Tab：照常認出', async ({ page }) => {
      await openBaziPage(page);
      const date = page.locator('#birth-date');
      await date.fill('1988/04/25');
      await date.selectText();
      const box = (await date.boundingBox())!;
      const dragged = date.evaluate(
        (el) => new Promise((resolve) => el.addEventListener('dragend', () => resolve(true))),
      );
      await page.mouse.move(box.x + 40, box.y + box.height / 2);
      await page.mouse.down();
      await page.mouse.move(box.x + 60, box.y + box.height + 60, { steps: 8 });
      await page.mouse.up();
      expect(await dragged).toBe(true);
      await typePlace(page, '台中');
      await page.keyboard.press('Tab');
      await expect(page.locator('#birth-place')).toHaveValue('台中市');
      await expect(page.getByTestId('place-summary')).toBeVisible();
    });

    test('按下後拖到別處才放開：不算點擊', async ({ page }) => {
      await openBaziPage(page);
      await typePlace(page, '台中');
      const male = labelOf(page, 'input[name="gender"][value="male"]');
      const box = (await male.boundingBox())!;
      await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
      await page.mouse.down();
      await page.mouse.move(box.x + box.width / 2, box.y - 200, { steps: 5 });
      await page.mouse.up();
      await expect(page.getByTestId('place-summary')).toBeVisible();
      await expect(page.locator('input[name="gender"]:checked')).toHaveCount(0);
    });
  });
}
