/**
 * 端對端流程（tasks T120、T147、T161、T326；FR-055、FR-060～FR-063、FR-089～FR-091；SC-016、SC-032；
 * US4 #1–#3、#6、#7、#11、#13、#14；US5 #1、#2、#6–#8；US7 #4、#9、#10）。
 * 對真實後端執行：`vite preview` 代理 `/api` 到 FastAPI（playwright.config.ts 的 webServer）。
 * 預期值抄自 spec.md US4 #1–#3、#6、#7、#11、#13、#14，US1 #3（晚子時），US2 #1、#9、#10，
 * US3 #11、#12，US5 #1、#2、#6，US7 #4、#9；規格沒有直接寫出的值依規格的規則手算，算式註明在該值旁。
 * 事件、固定說明與閘門名稱的文字抄自 contracts/ui-content.md §10。
 */
import { expect, test, type Locator, type Page } from '@playwright/test';
import {
  CASE_18_1,
  CASE_CLOCK_CHANGE_DAY,
  CASE_LATE_ZI,
  CASE_LICHUN_DAY,
  CASE_SHICHEN_CLOCK_CHANGE,
  CASE_YEAR_BOUNDARY,
  CHART_TIMEOUT,
  appliedSetting,
  candidateChart,
  chartAnnouncement,
  chartView,
  chooseYear,
  errorPanel,
  expandAll,
  expectText,
  fillBirthForm,
  holdNextChartRequest,
  liunianDetail,
  chooseOption,
  openComparisonOptions,
  openExpertSettings,
  openFolds,
  openBaziPage,
  partialNotice,
  pillarDetailsButton,
  previousSettingsNote,
  readDayunSteps,
  readPillars,
  rewriteChartRequest,
  sectionOf,
  showCandidateCharts,
  showPartialChart,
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

/**
 * US5 #2 的兩張候選命盤。四柱抄自 spec，其餘依規則手算（節的時刻取自後端測試的獨立參考
 * `backend/tests/reference/fixtures/solar_terms.csv`）：
 * - 格局（FR-025、FR-026）：戊日丑月，丑中癸透年干 → 雜氣格；戊日寅月，本氣甲透年干 → 七殺格。
 * - 大運（FR-028、FR-032）：癸年男命逆行，自乙丑往前；甲年男命順行，自丙寅往後。
 * - 首步交運（FR-029、FR-030、FR-039）：4,320 分折一年、360 分一月、12 分一日，餘數每分折 2 小時，
 *   時刻捨到整點。交接前 00:00～16:26 出生，距小寒 2024-01-06 04:49 為 41,471～42,457 分；
 *   交接後 16:27～23:59 出生，距驚蟄 2024-03-05 10:23 為 42,836～42,384 分。
 */
const CANDIDATES = [
  {
    condition: 'before_transition',
    titleId: 'before-candidate-title',
    title: '交接前',
    birthCondition: '若出生在立春交接之前',
    yearAndMonth: '癸卯年 乙丑月',
    pillars: ['癸卯', '乙丑', '戊戌'],
    geju: '雜氣格',
    direction: '逆行',
    steps: ['甲子', '癸亥', '壬戌', '辛酉', '庚申', '己未', '戊午', '丁巳'],
    lastTwoSteps: ['丙辰', '乙卯'],
    firstJiaoyun: '2033-09-09 22:00～2033-12-02 18:00',
    undeterminedIn2033: '2033-09-09 22:00 至 2033-12-02 18:00',
  },
  {
    condition: 'after_transition',
    titleId: 'after-candidate-title',
    title: '交接後',
    birthCondition: '若出生在立春交接當時或之後',
    yearAndMonth: '甲辰年 丙寅月',
    pillars: ['甲辰', '丙寅', '戊戌'],
    geju: '七殺格',
    direction: '順行',
    steps: ['丁卯', '戊辰', '己巳', '庚午', '辛未', '壬申', '癸酉', '甲戌'],
    lastTwoSteps: ['乙亥', '丙子'],
    firstJiaoyun: '2033-11-26 23:00～2034-01-03 08:00',
    // 流年只取到次年元旦（FR-034），區間的後段落在 2034 年。
    undeterminedIn2033: '2033-11-26 23:00 至 2034-01-01 00:00',
  },
] as const;

/** 用來強調的外觀；並列的可能不得有哪一個看起來已選定或較可能（US5 #8；約定 §4.5、§5）。 */
async function emphasisOf(block: Locator): Promise<Record<string, string>> {
  return block.evaluate((el) => {
    const { backgroundColor, boxShadow, color, fontWeight, opacity } = getComputedStyle(el);
    return { backgroundColor, boxShadow, color, fontWeight, opacity };
  });
}

async function distinctShenshaNames(shensha: Locator): Promise<string[]> {
  const names = await shensha.locator('[data-shensha-item] [data-shensha-name]').allInnerTexts();
  return [...new Set(names.map((name) => name.trim()))].sort();
}

test.describe('八字命盤頁流程（T120）', () => {
  test('US4 #1–#3：§18.1 完整排盤，大運列 10 步，選擇大運與流年不送出請求', async ({ page }) => {
    await openBaziPage(page);
    await fillBirthForm(page, CASE_18_1);
    const request = await submitAndWaitForChart(page);
    expect(request.method()).toBe('POST');

    // US4 #1：四柱、各區塊、版本摘要與傳統文化提示。
    expect(await readPillars(page)).toEqual(['庚午', '辛巳', '庚辰', '辛巳']);
    const view = chartView(page);
    const pillars = view.locator('section.pillars-panel');
    await pillarDetailsButton(view).click();
    for (const header of [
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
    ]) {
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
    await expect(view.locator('#version-title')).toHaveText('版本摘要');
    await expect(view.locator('#version-title')).not.toBeVisible();
    await openFolds(view, 'advanced');
    const shensha = view.locator('section[aria-labelledby="shensha-title"]');
    // US4 #1：核心恰為 8 項（US2 #1），擴充恰為 6 項（US2 #9）；同一項落在兩柱時逐柱列出。
    expect(await distinctShenshaNames(shensha.locator('[data-shensha-group="core"]'))).toEqual(
      CORE_SHENSHA,
    );
    expect(await distinctShenshaNames(shensha.locator('[data-shensha-group="extended"]'))).toEqual(
      ['學堂', '十惡大敗', '流霞', '弔客', '福星貴人', '德秀貴人'].sort(),
    );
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
      '庚寅',
      '辛卯',
    ]);
    await expect(page.getByTestId('childhood-row')).toBeVisible();
    await expect(page.getByTestId('dayun-qiyun')).toContainText('起運');
    await expect(page.getByTestId('dayun-qiyun')).toContainText('虛歲');
    await expect(view.getByRole('heading', { name: '版本摘要', exact: true })).toBeVisible();
    await expect(view.getByRole('note', { name: '傳統文化提示' })).toBeVisible();

    // US4 #2：選第 3 步甲申，流年只列那一步的年份，四柱表的大運欄跟著換；原局四柱不變。
    // 首步 1997 年起，每步 10 年（FR-034），第 3 步從 2017 年交運到 2027 年。
    const chartRequests = watchChartRequests(page);
    await page.locator('input[name="dayun-choice"][value="3"]').check();
    const years = page.getByLabel('選擇流年').locator('option:not([disabled])');
    await expect(years).toHaveCount(11);
    await expect(years.first()).toHaveAttribute('value', '2017');
    await expect(years.last()).toHaveAttribute('value', '2027');
    await expect(pillars.locator('td[data-luck="dayun"] .ganzhi-char')).toHaveText(['甲', '申']);
    expect(await readPillars(page)).toEqual(['庚午', '辛巳', '庚辰', '辛巳']);
    await expectText(
      page.getByTestId('dayun-step-events'),
      '第 3 步大運（甲申）與原局的事件',
      '天干相沖：大運甲、年干庚',
    );

    // US4 #3：流年 2006 丙戌（歲剋日）與 1994 甲戌（日剋歲＋反吟）。
    await chooseYear(page, '2006');
    await expect(liunianDetail(page)).toContainText('2006 年・丙戌');
    await expect(liunianDetail(page)).toContainText('七殺');
    await expectText(liunianDetail(page), '天剋地沖（歲剋日）：流年丙戌、日柱庚辰');
    await expect(liunianDetail(page)).not.toContainText('天剋地沖（日剋歲）');
    await chooseYear(page, '1994');
    await expect(liunianDetail(page)).toContainText('1994 年・甲戌');
    await expect(liunianDetail(page)).toContainText('偏財');
    await expectText(
      liunianDetail(page),
      '天剋地沖（日剋歲）：流年甲戌、日柱庚辰',
      '反吟：流年甲戌、日柱庚辰',
    );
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

  test('US4 #7：子時未指明午夜前後（繞過前端檢查）→ CAL_ZI_HOUR_UNSPECIFIED 並標示時辰欄', async ({
    page,
  }) => {
    await openBaziPage(page);
    await fillBirthForm(page, { ...CASE_18_1, time: undefined, shichen: 'early_zi' });
    await rewriteChartRequest(page, (body) => ({
      ...body,
      time: { precision: 'shichen', branch: 0, zi_part: null },
    }));
    await submitAndWait(page);
    await expect(errorPanel(page)).toContainText('子時需要指明午夜前後');
    await expect(page.locator('#birth-hour')).toHaveAttribute('aria-invalid', 'true');
    await expect(page.locator('#birth-hour-error')).toContainText(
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
      place: '紐約（美國）',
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
    await fillBirthForm(page, { ...CASE_18_1, tongziSha: true });
    await submitAndWaitForChart(page);
    await expandAll(page);
    const shensha = page.locator('section[aria-labelledby="shensha-title"]');
    for (const name of ['學堂', '十惡大敗', '流霞', '弔客', '福星貴人', '德秀貴人', '童子煞']) {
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
    // 擴充集另成立 6 項＋童子煞，核心 8 項不變（US2 #9、#10）。
    expect(await distinctShenshaNames(shensha)).toEqual(
      [
        ...CORE_SHENSHA,
        '學堂',
        '十惡大敗',
        '流霞',
        '弔客',
        '福星貴人',
        '德秀貴人',
        '童子煞',
      ].sort(),
    );
  });
});

/** 頁面上某個顏色變數的實際顏色，寫法與 `getComputedStyle` 相同。 */
async function tokenColor(page: Page, token: string): Promise<string> {
  return page.evaluate((name) => {
    const probe = document.createElement('span');
    probe.style.color = `var(${name})`;
    document.body.append(probe);
    const { color } = getComputedStyle(probe);
    probe.remove();
    return color;
  }, token);
}

/** 四柱表「天干」或「地支」列，含大運、流年兩欄：每格的文字，以及大字與陰陽五行文字的實際顏色。 */
async function ganzhiColors(page: Page, heading: '天干' | '地支') {
  const row = page
    .locator('table.pillars-table tbody tr')
    .filter({ has: page.getByRole('rowheader', { name: heading, exact: true }) });
  return row.locator('td').evaluateAll((cells) =>
    cells.map((cell) => {
      const colorOf = (el: Element | null | undefined) => el && getComputedStyle(el).color;
      const label = Array.from(cell.querySelectorAll('*'))
        .filter((el) => /^\s*[陰陽][木火土金水]\s*$/.test(el.textContent))
        .at(-1);
      return {
        text: cell.textContent.replace(/\s+/g, ''),
        char: colorOf(cell.querySelector('.ganzhi-char')),
        label: colorOf(label),
      };
    }),
  );
}

/** 表格每一列的文字，以及整列用到的文字顏色與透明度。 */
async function rowStyles(table: Locator) {
  return table.locator('tbody tr').evaluateAll((rows) =>
    rows.map((row) => {
      const cells = Array.from(row.querySelectorAll('*'), (el) => getComputedStyle(el));
      return {
        text: row.textContent.replace(/\s+/g, ''),
        colors: [...new Set(cells.map(({ color }) => color))],
        opacities: [...new Set([getComputedStyle(row), ...cells].map(({ opacity }) => opacity))],
      };
    }),
  );
}

test.describe('命盤標示（T326；FR-088、FR-090、FR-091）', () => {
  test('US4 #13：大字與五行文字同色，運年兩欄寫陰陽五行與年份，造別寫陽男', async ({ page }) => {
    await openBaziPage(page);
    await fillBirthForm(page, CASE_18_1);
    await submitAndWaitForChart(page);
    await openFolds(page, 'luck', 'basics');
    await page.locator('input[name="dayun-choice"][value="3"]').check();
    await page.getByLabel('選擇流年').selectOption('2025');
    const table = page.locator('table.pillars-table');
    await expect(table.locator('td[data-luck="liunian"] .ganzhi-char')).toHaveText(['乙', '巳']);

    const colors: Record<string, string> = {
      木: await tokenColor(page, '--wood'),
      火: await tokenColor(page, '--fire'),
      土: await tokenColor(page, '--earth'),
      金: await tokenColor(page, '--metal'),
    };
    expect(new Set(Object.values(colors)).size, '各行的顏色不同').toBe(4);
    const inElementColor = (text: string) => {
      const color = colors[text.slice(-1)];
      return { text, char: color, label: color };
    };
    // 依序是年、月、日、時柱，以及大運甲申、流年乙巳。
    expect(await ganzhiColors(page, '天干')).toEqual(
      '庚陽金 辛陰金 庚陽金 辛陰金 甲陽木 乙陰木'.split(' ').map(inElementColor),
    );
    expect(await ganzhiColors(page, '地支')).toEqual(
      '午陽火 巳陰火 辰陽土 巳陰火 申陽金 巳陰火'.split(' ').map(inElementColor),
    );

    const headers = table.locator('thead th');
    await expect(headers).toHaveCount(7);
    await expectText(headers.nth(5), '大運 2017 起');
    await expectText(headers.nth(6), '流年 2025');

    // 整格只有這幾個字，不附生肖。
    const gender = page
      .locator('section.birth-summary dl > div')
      .filter({ has: page.locator('dt').getByText('造別', { exact: true }) })
      .locator('dd');
    await expect(gender).toHaveText('陽男（乾造）');
  });

  test('US4 #14：日主所屬的五行、沒有出現的十神、通根、閘門名稱與沖刑害破的說明', async ({
    page,
  }) => {
    await openBaziPage(page);
    await fillBirthForm(page, CASE_18_1);
    await submitAndWaitForChart(page);
    await expandAll(page);

    const elements = sectionOf(page, 'five-elements-title');
    const marked = elements.locator('ul.bars > li', { hasText: '日主' });
    await expect(marked).toHaveCount(1);
    await expectText(marked, '金日主52.5');
    await expectText(
      elements,
      '這只是盤面組成的比例。某一行偏少或是 0，不代表好壞，也不表示需要補。',
    );

    // 只有沒有出現的兩列有淡色的字，而且整列都是；不用透明度。
    const muted = await tokenColor(page, '--muted');
    const counts = await rowStyles(sectionOf(page, 'ten-god-counts-title').locator('table'));
    expect(counts).toHaveLength(10);
    const mutedRows = counts.filter(({ colors }) => colors.includes(muted));
    expect(mutedRows.map(({ text }) => text)).toEqual(['食神0.00沒有出現', '偏財0.00沒有出現']);
    for (const { text, colors } of mutedRows) expect(colors, text).toEqual([muted]);
    for (const { text, opacities } of counts) expect(opacities, text).toEqual(['1']);

    const status = sectionOf(page, 'ten-god-status-title');
    await expect(status.getByRole('columnheader', { name: '通根', exact: true })).toBeVisible();
    const statusRow = (tenGod: string) =>
      status
        .getByRole('row')
        .filter({ has: page.getByRole('rowheader', { name: tenGod, exact: true }) });
    await expectText(statusRow('七殺'), '年支丁・本氣、月支丙・本氣、時支丙・本氣');
    for (const tenGod of ['食神', '偏財']) {
      await expect(statusRow(tenGod).getByRole('cell').last()).toHaveText('—');
    }

    // US6 #1：(a)(b)(e) 通過，其餘未通過。
    const gates = page.getByTestId('cong-evaluation').locator('[data-gate]');
    expect((await gates.allInnerTexts()).map((text) => text.replace(/\s+/g, ''))).toEqual([
      '(a)日主在年、日、時支無本氣根，也無祿刃根：通過',
      '(b)所從得月令或成局：通過',
      '(c)所從透干或成局：未通過',
      '(d)無透干且根達門檻的印比：未通過',
      '(e)所從五行分達門檻：通過',
      '(f)所從占比達門檻：未通過',
      '(g)年、日、時支的扶助分不超過門檻：未通過',
    ]);

    const guide = sectionOf(page, 'relations-title').locator('details', {
      hasText: '干支關係名詞說明',
    });
    await expect(guide.locator('dt')).toHaveText([
      '五合與六合',
      '三合與三會',
      '半合',
      '拱合',
      '沖、刑、害、破',
      '天干相沖',
      '六沖',
      '三刑、子卯刑、自刑',
      '六害',
      '六破',
    ]);
  });
});

test.describe('資料不完整的命盤（T147）', () => {
  // 裝置時區刻意與出生地不同：時刻依後端給的偏移改寫，不得跟著裝置走（約定 §4.6）。
  test.use({ timezoneId: 'America/New_York' });

  test('US5 #1、#7：時辰不詳 → 部分命盤，無法判定的欄位都寫明原因', async ({ page }) => {
    await showPartialChart(page);
    const view = chartView(page);
    await expectText(
      view.getByRole('note', { name: '部分判定說明' }),
      '部分判定：未含時柱',
      '時柱無法判定（時辰不詳）',
      '沒有假設任何時辰',
    );
    await expectText(
      view.locator('section.birth-summary'),
      '1996-06-18 00:00 ～ 1996-06-19 00:00',
      '時辰無法判定（時辰不詳）',
    );

    const pillars = sectionOf(page, 'pillars-title');
    expect(await readPillars(pillars)).toEqual(['丙子', '甲午', '丙戌']);
    await expectText(
      pillars.locator('table [data-undetermined="/pillars/hour"]'),
      '無法判定（時辰不詳）',
    );
    // 丙戌屬甲申旬、空午未，月柱午落空；丙子屬甲戌旬、空申酉，已知三柱都不落空。
    await expectText(
      pillars,
      '日旬空亡：午、未（落空：月柱）',
      '年旬空亡：申、酉（已知的柱未落空）',
    );
    for (const xun of ['day_xun', 'year_xun']) {
      await expectText(
        pillars.locator(`[data-undetermined="/void/${xun}/hit_positions"]`),
        '時柱是否落空無法判定（時辰不詳）',
      );
    }
    await expect(pillars).not.toContainText('四柱未落空');

    // US5 #1：丙日午月 → 月刃格；缺時柱仍只依已知的柱判定（FR-037）。
    await expectText(page.getByTestId('month-order'), '月刃格', '僅依已知的柱判定，未含時柱。');
    // FR-027：土 1.5、水 1.2 相差不到 0.5，月支火不在其中 → 兩筆並列。
    // 土：午月生土為相；年干丙透出且根 1.3 ≥ 0.5，擋住真從 → 上限是假從候選。
    // 水：午月不得令，只有子，補上時支也湊不齊三支 → 不入從，照寫。
    const cong = page.getByTestId('cong-evaluation');
    await expect(cong).toHaveCount(2);
    await expectText(cong.filter({ hasText: '所從土' }), '最高只到假從候選（未含時柱）');
    await expectText(cong.filter({ hasText: '所從水' }), '不入從');
    await expect(cong.filter({ hasText: '所從水' })).not.toContainText('最高只到');
    // 丙與辛才相合，年干丙、月干甲都不是；時干未知，所以不能寫成確定沒有化氣。
    const geju = sectionOf(page, 'geju-evaluations-title');
    await expectText(geju, '時干不明，時干的化氣無法判定（時辰不詳）', '已知的天干沒有化氣判定。');
    await expect(geju.getByTestId('huaqi-evaluation')).toHaveCount(0);
  });

  test('US5 #1：2002 年分三段，未定段並列兩種可能與條件事件，切換不送出請求', async ({ page }) => {
    await showPartialChart(page);
    const chartRequests = watchChartRequests(page);

    // 丙年男命順行，自甲午往後（FR-028、FR-032）。
    const tenSteps = '乙未 丙申 丁酉 戊戌 己亥 庚子 辛丑 壬寅 癸卯 甲辰'.split(' ');
    expect(await readDayunSteps(page)).toEqual(tenSteps);
    await expectText(
      page.getByTestId('dayun-range-note'),
      '出生時間只知範圍，起運與交運只列最早與最晚；實際時刻落在兩者之間。',
    );
    // 界限抄自 US5 #1；距小暑 26,161～27,600 分，折 6 年 0 月 20 天～6 年 4 月 20 天。
    await expectText(
      page.getByTestId('dayun-qiyun'),
      '6 歲 0 個月 20 天～6 歲 4 個月 20 天起運',
      '2002-07-09 01:00～2002-11-07 00:00',
    );
    await chooseYear(page, '2002');
    const detail = liunianDetail(page);
    await expectText(detail, '2002 年・壬午');
    const segments = detail.getByTestId('liunian-segment');
    await expect(segments).toHaveCount(3);
    await expectText(segments.nth(0), '2002-01-01 00:00 至 2002-07-09 01:00', '童限');
    await expectText(
      segments.nth(1),
      '2002-07-09 01:00 至 2002-11-07 00:00',
      '歸屬未定',
      '原因：交運時刻只知區間（時辰不詳）',
      '會隨實際交運時刻改變的，是所屬大運與大運事件；與原局的事件不變。',
    );
    await expectText(
      segments.nth(2),
      '2002-11-07 00:00 至 2003-01-01 00:00',
      '第 1 步大運（乙未）',
    );
    await expect(detail.locator('[data-status="undetermined"]')).toHaveCount(1);

    // 童限不比對大運；午未六合只列在「若已交運」之下，且不標示哪個較可能。
    const options = segments.nth(1).getByTestId('segment-option');
    await expect(options).toHaveCount(2);
    const notYet = segments.nth(1).locator('[data-condition="not_yet_changed"]');
    const already = segments.nth(1).locator('[data-condition="already_changed"]');
    await expectText(notYet, '若尚未交運', '所屬大運：童限', '大運事件：沒有');
    await expectText(already, '若已交運', '所屬大運：第 1 步大運（乙未）');
    await expectText(already, '地支六合：流年午、大運未');
    await expect(notYet).not.toContainText('地支六合');
    expect(await emphasisOf(notYet)).toEqual(await emphasisOf(already));

    // 壬午與年柱丙子天干相沖且地支相沖 → 反吟（FR-035）；與原局的事件整年只列一次。
    const natalEvents = detail.getByTestId('liunian-natal-events');
    await expectText(natalEvents, '僅依已知的柱判定，未含時柱。');
    await expect(natalEvents.locator('li', { hasText: '反吟' })).toHaveCount(1);
    await expectText(natalEvents, '反吟：流年壬午、年柱丙子');
    await expect(segments.filter({ hasText: '反吟' })).toHaveCount(0);

    expect(chartRequests.count()).toBe(0);
  });

  test('CODE-001：交接日當天時鐘調整 → 交接時刻與可能時段都是當地鐘錶時刻', async ({ page }) => {
    await showCandidateCharts(page, CASE_CLOCK_CHANGE_DAY);
    // 清明 18:37Z（solar_terms.csv）；紐約當日 02:00 起為 UTC-04:00，所以是 14:37。
    const shown = '1993-04-04 14:37（UTC-04:00）';
    await expectText(page.getByTestId('candidates'), `「清明」交接時刻（${shown}）`);
    for (const condition of ['before_transition', 'after_transition'] as const) {
      const transition = candidateChart(page, condition).getByTestId('candidate-transition');
      await expectText(transition, `清明交接時刻：${shown}`);
    }
    await expectText(
      chartView(page).locator('section.birth-summary'),
      '1993-04-04 00:00 ～ 1993-04-05 00:00',
    );
  });

  test('CODE-001：只知時辰且時辰內時鐘撥慢 → 可能時段的終點是當地鐘錶時刻', async ({ page }) => {
    await openBaziPage(page);
    await fillBirthForm(page, CASE_SHICHEN_CLOCK_CHANGE);
    await submitAndWaitForChart(page);
    // 紐約 2024-11-03 02:00 由 UTC-04:00 撥慢為 UTC-05:00；丑時到 03:00 為止。
    await expectText(
      chartView(page).locator('section.birth-summary'),
      '2024-11-03 01:00 ～ 2024-11-03 03:00',
      '當日時鐘有調整，偏移為時段開始時',
    );
  });

  test('US5 #2、#8：立春交接日時辰不詳 → 並列兩張完整的候選命盤，不預先選定', async ({ page }) => {
    await showCandidateCharts(page);
    const view = chartView(page);
    await expect(chartAnnouncement(page)).toHaveText('已排出兩張候選命盤。');

    const candidates = page.getByTestId('candidates');
    await expect(candidates.getByRole('heading', { name: '兩張候選命盤' })).toBeVisible();
    await expectText(
      candidates,
      '出生的可能時段跨過「立春」交接時刻（2024-02-04 16:27（UTC+08:00）），交接前後的月柱不同，所以並列兩張完整的命盤。',
      '頁面不預先選定任何一張；知道更準的出生時間後重新排盤，就能確定。',
    );

    for (const expected of CANDIDATES) {
      const chart = candidateChart(page, expected.condition);
      await expect(chart).toBeVisible();
      await expect(chart.locator(`h2#${expected.titleId}`)).toHaveText(expected.title);
      await expectText(
        candidates.locator(`a[href="#${expected.titleId}"]`),
        `${expected.title}：${expected.yearAndMonth}`,
      );
      await expectText(chart, expected.birthCondition, expected.yearAndMonth);
      const transition = chart.getByTestId('candidate-transition');
      await expectText(transition, '立春交接時刻：2024-02-04 16:27（UTC+08:00）');
      // 16:27（UTC+8）即 08:27Z。
      await expect(transition.locator('time')).toHaveAttribute('datetime', /^2024-02-04T08:27/);

      await expectText(partialNotice(chart), '部分判定：未含時柱', '時柱無法判定（時辰不詳）');
      expect(await readPillars(chart)).toEqual(expected.pillars);
      await expectText(
        chart.locator('table [data-undetermined="/pillars/hour"]'),
        '無法判定（時辰不詳）',
      );
      await expectText(chart.getByTestId('month-order'), expected.geju);
      expect(await readDayunSteps(chart)).toEqual([...expected.steps, ...expected.lastTwoSteps]);
      await expectText(chart.getByTestId('dayun-qiyun'), expected.direction, expected.firstJiaoyun);
      await expect(liunianDetail(chart)).toBeVisible();
    }

    // 沒有合併的第三張；兩張共用的內容各只有一份（約定 §5）。
    await expect(page.locator('table.pillars-table')).toHaveCount(2);
    await expect(view.locator('section.birth-summary')).toHaveCount(1);
    await expect(view.getByRole('note', { name: '傳統文化提示' })).toHaveCount(1);
    await expect(view.locator('section.version h2')).toHaveText(['版本摘要']);
    const limitations = await view
      .locator('[data-limitation]')
      .evaluateAll((items) => items.map((item) => item.getAttribute('data-limitation')));
    expect(limitations.length).toBeGreaterThan(0);
    expect(limitations).toEqual([...new Set(limitations)]);

    // US5 #8：沒有用來選一張的控制項或分頁，兩張都不在收合區內，沒有建議字樣，外觀也沒有主次。
    await expect(candidates.locator('input[type="radio"]:not([name$="dayun-choice"])')).toHaveCount(
      0,
    );
    // 四柱表的細項按鈕展開的是同一張命盤的列，不是用來選命盤（ui-content §3）。
    await expect(
      candidates.locator(
        '[role="tab"], [aria-selected], [aria-expanded]:not(section.pillars-panel button)',
      ),
    ).toHaveCount(0);
    await expect(page.locator('details [data-testid="candidate-chart"]')).toHaveCount(0);
    for (const word of ['建議', '較可能', '推薦']) {
      await expect(candidates).not.toContainText(word);
    }
    expect(await emphasisOf(candidateChart(page, 'before_transition'))).toEqual(
      await emphasisOf(candidateChart(page, 'after_transition')),
    );
  });

  test('US5 #8：流年由兩張共用、大運各自選擇，切換時不送出請求', async ({ page }) => {
    await showCandidateCharts(page);
    const chartRequests = watchChartRequests(page);
    const before = candidateChart(page, 'before_transition');
    const after = candidateChart(page, 'after_transition');

    await openFolds(before, 'luck');
    await before.getByRole('radio', { name: '全部', exact: true }).check();
    await chooseYear(after, '2033');
    for (const expected of CANDIDATES) {
      const chart = candidateChart(page, expected.condition);
      await expect(chart.getByLabel('選擇流年')).toHaveValue('2033');
      await expectText(liunianDetail(chart), '2033 年・癸丑');
      // US5 #2：未定段依各自的窗口計算，不共用整日區間。
      await expectText(
        chart.locator('[data-testid="liunian-segment"][data-status="undetermined"]'),
        expected.undeterminedIn2033,
      );
    }

    // 交接前屬 2023 立春年、第 10 步最晚 2133-12-02 結束；交接後屬 2024、最晚 2134-01-03 結束
    // （FR-034），所以 2134 年只有交接後那張有。共用的年份不因另一張沒有而改掉。
    await after.getByLabel('選擇流年').selectOption('2134');
    await expectText(liunianDetail(after), '2134 年・甲午');
    await expectText(
      before.getByTestId('liunian-out-of-range'),
      '2134 年不在這張命盤的流年範圍（2023～2133 年）內，請另選一年。',
    );
    await expect(liunianDetail(before)).toHaveCount(0);
    const hint = before.getByLabel('選擇流年').locator('option:checked');
    await expect(hint).toHaveText('請選擇流年');
    await expect(hint).toBeDisabled();
    await expect(after.getByLabel('選擇流年')).toHaveValue('2134');

    // 大運只屬於那一張：後一張選第 10 步，前一張仍是「全部」。
    await after.locator('input[name="after-dayun-choice"][value="10"]').check();
    await expect(before.getByRole('radio', { name: '全部', exact: true })).toBeChecked();

    await before.getByLabel('選擇流年').selectOption('2026');
    await expectText(liunianDetail(before), '2026 年・丙午');
    await expectText(liunianDetail(after), '2026 年・丙午');

    expect(chartRequests.count()).toBe(0);
  });

  test('US5 #6：只知時辰（等級 B、時辰法）→ 四柱齊全，不顯示部分判定，交運列最早與最晚', async ({
    page,
  }) => {
    await openBaziPage(page);
    await fillBirthForm(page, {
      ...CASE_LICHUN_DAY,
      unknownTime: false,
      shichen: 'wei',
      gender: 'female',
    });
    // 表單沒有「起運折算法」，改寫送出的請求（設定屬 US7）。
    await rewriteChartRequest(page, (body) => ({
      ...body,
      bazi_settings: { ...(body.bazi_settings as object), qiyun_conversion: 'shichen' },
    }));
    await submitAndWaitForChart(page);

    // 未時在立春 16:27 之前 → 癸卯年乙丑月；戊日未時依五鼠遁為己未。
    expect(await readPillars(page)).toEqual(['癸卯', '乙丑', '戊戌', '己未']);
    await expect(partialNotice(page)).toHaveCount(0);
    await expect(page.getByTestId('basis-note')).toHaveCount(0);
    await expectText(
      page.getByTestId('dayun-qiyun'),
      '時辰法',
      '2024-02-04 14:00～2024-02-14 14:00',
    );
    await chooseYear(page, '2024');
    await expectText(
      liunianDetail(page).locator('[data-testid="liunian-segment"][data-status="undetermined"]'),
      '2024-02-04 14:00 至 2024-02-14 14:00',
      '原因：交運時刻只知區間（只知時辰）',
    );
  });
});

/** §18.1 月支巳的藏干，依畫面次序。 */
async function monthHiddenStems(page: Page): Promise<string> {
  const row = sectionOf(page, 'pillars-title')
    .locator('tbody tr')
    .filter({ has: page.getByRole('rowheader', { name: '藏干', exact: true }) });
  const text = (await row.locator('td').nth(1).textContent()) ?? '';
  return (text.match(/[丙庚戊]/g) ?? []).join('');
}

/** 五行分佈的分數，依木、火、土、金、水。 */
async function elementScores(page: Page): Promise<string[]> {
  await openFolds(page, 'elements');
  const scores = await sectionOf(page, 'five-elements-title').locator('ul.bars b').allInnerTexts();
  return scores.map((text) => text.replace(/（.*$/s, '').trim());
}

async function weightedCount(page: Page, tenGod: string): Promise<string> {
  await openFolds(page, 'ten-gods');
  const row = sectionOf(page, 'ten-god-counts-title')
    .locator('tbody tr')
    .filter({ has: page.getByRole('rowheader', { name: tenGod, exact: true }) });
  return (await row.locator('td').first().innerText()).trim();
}

/** 等新設定的命盤換上：版本摘要是新值，舊命盤的標示已消失。 */
async function expectApplied(page: Page, name: string, value: string): Promise<void> {
  await expect(appliedSetting(page, name)).toHaveText(value, { timeout: CHART_TIMEOUT });
  await expect(previousSettingsNote(page)).toHaveCount(0);
}

test.describe('流派設定（T161）', () => {
  /** US2 #4 的預設值；US7 #4 書本版只有土、金改變。 */
  const SOFTWARE_SCORES = ['5', '35', '22.5', '52.5', '3'];
  const BOOK_SCORES = ['5', '35', '27.5', '47.5', '3'];

  test('US7 #4、#10：切換藏干順序，舊命盤標「依舊設定」，回應後整盤與版本摘要一起更新', async ({
    page,
  }) => {
    await openBaziPage(page);
    await fillBirthForm(page, CASE_18_1);
    await submitAndWaitForChart(page);
    await openComparisonOptions(page);
    await openExpertSettings(page);
    const summaryCode = page.locator('.version__codes code').first();
    const defaultCode = (await summaryCode.textContent()) ?? '';
    const chartRequests = watchChartRequests(page);

    const held = await holdNextChartRequest(page);
    await page.getByLabel('「巳」裡面天干的先後').selectOption('book');
    await expect(previousSettingsNote(page)).toContainText('依舊設定');
    await expect(chartAnnouncement(page)).toContainText('重新排盤');
    // 請求還沒回來：每個區塊都仍是舊設定。
    await expect(appliedSetting(page, '藏干順序')).toHaveText('軟體版（巳藏丙庚戊）');
    await expect(summaryCode).toHaveText(defaultCode);
    expect(await monthHiddenStems(page)).toBe('丙庚戊');
    expect(await elementScores(page)).toEqual(SOFTWARE_SCORES);

    held.release();
    await expectApplied(page, '藏干順序', '書本版（巳藏丙戊庚）');
    await expect(chartAnnouncement(page)).toHaveText('命盤已更新。');
    await expect(summaryCode).not.toHaveText(defaultCode);
    expect(await readPillars(page)).toEqual(['庚午', '辛巳', '庚辰', '辛巳']);
    expect(await monthHiddenStems(page)).toBe('丙戊庚');
    expect(await weightedCount(page, '比肩')).toBe('1.6');
    expect(await weightedCount(page, '偏印')).toBe('2.0');
    expect(await elementScores(page)).toEqual(BOOK_SCORES);

    // FR-031：1990-05-15 02:30Z 到芒種 1990-06-05 22:46Z 滿 21 天，除以 3 得 7，再加 1 為虛歲 8。
    await page.getByLabel('要不要另外標出整數歲').selectOption('with_whole_year_shorthand');
    await expectApplied(page, '起運顯示', '另附整歲簡法標籤');
    await expectText(page.getByTestId('dayun-qiyun'), '整歲簡法 8 歲（整歲簡法，只作標籤）');
    // 前一項設定仍然保留；一次切換只送出一次請求。
    expect(await elementScores(page)).toEqual(BOOK_SCORES);
    expect(chartRequests.count()).toBe(2);
  });

  test('US7 #10：連續快速切換兩次，只顯示最後一次的結果', async ({ page }) => {
    await openBaziPage(page);
    await fillBirthForm(page, CASE_18_1);
    await submitAndWaitForChart(page);
    await openComparisonOptions(page);
    await openExpertSettings(page);

    const held = await holdNextChartRequest(page);
    await page.getByLabel('「巳」裡面天干的先後').selectOption('book');
    await expect(previousSettingsNote(page)).toBeVisible();
    await page.getByLabel('「土」的十二階段跟著誰').selectOption('water_earth');
    await page.getByLabel('「巳」裡面天干的先後').selectOption('software');
    await expectApplied(page, '土的長生', '水土同宮');
    // 第一次的請求這時才放行，不得改掉最後一次的結果。
    held.release();
    await page.waitForTimeout(1_000);
    await expectApplied(page, '藏干順序', '軟體版（巳藏丙庚戊）');
    await expect(appliedSetting(page, '土的長生')).toHaveText('水土同宮');
    expect(await monthHiddenStems(page)).toBe('丙庚戊');
    expect(await elementScores(page)).toEqual(SOFTWARE_SCORES);
  });

  test('US7 #9：2025-01-30 的年界說明；改採農曆年界後年柱、大運方向與說明一起改變', async ({
    page,
  }) => {
    await openBaziPage(page);
    await fillBirthForm(page, CASE_YEAR_BOUNDARY);
    await submitAndWaitForChart(page);
    const note = page.getByTestId('year-boundary');
    const lichun = note.locator('[data-boundary="lichun"]');
    const lunarNewYear = note.locator('[data-boundary="lunar_new_year"]');
    const dayun = sectionOf(page, 'dayun-title').locator('.panel-head:has(#dayun-title)');

    expect((await readPillars(page)).slice(0, 2)).toEqual(['甲辰', '丁丑']);
    await expect(dayun).toContainText('順行');
    // 順行自丁丑往後，逆行往前（FR-032）。
    expect((await readDayunSteps(page))[0]).toBe('戊寅');
    await expectText(note, '本盤以立春換年，月柱以十二節換月。');
    await expectText(lichun, '甲辰年', '本盤採用');
    await expectText(lunarNewYear, '乙巳年');
    await expect(lunarNewYear).not.toContainText('本盤採用');
    await expectText(note, '紫微斗數預設以農曆正月初一換年，與本盤不同');
    await expect(page.locator('[data-flag="YEAR_BOUNDARY_DIFFERS"]')).toBeVisible();

    await openComparisonOptions(page);
    await chooseOption(page, 'year_boundary', 'lunar_new_year');
    await expectApplied(page, '年界', '農曆正月初一換年');
    expect((await readPillars(page)).slice(0, 2)).toEqual(['乙巳', '丁丑']);
    await expect(dayun).toContainText('逆行');
    expect((await readDayunSteps(page))[0]).toBe('丙子');
    await expectText(note, '本盤以農曆正月初一換年，月柱以十二節換月。');
    await expectText(lunarNewYear, '乙巳年', '本盤採用');
    await expectText(lichun, '甲辰年');
    await expect(lichun).not.toContainText('本盤採用');
    await expectText(note, '紫微斗數預設以農曆正月初一換年，與本盤相同');
  });
});
