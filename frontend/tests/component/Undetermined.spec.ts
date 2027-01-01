/**
 * T146（Undetermined）：每個不可判定欄位都顯示「無法判定」與原因（FR-037、FR-038、FR-060、FR-062；
 * SC-015；US5 #1～#3、#6、#7）。
 *
 * - 元件：以 JSON Pointer 查後端 `undetermined_fields`（相同 → 最近的祖先 → 第一個子孫，以「/」
 *   分段比對）；查不到時不編造原因；畫面不出現英文代碼或路徑。
 * - 整頁：以 ChartView 掛載，後端清單的每一筆都要在所屬命盤的所屬區塊寫出「無法判定」與上游
 *   原因；流年未定段寫「歸屬未定」與原因。候選命盤兩張各自核對。
 *
 * 資料來源：
 * - US5 合成 fixture（tasks T145）。四柱與缺柱抄自 spec US5 #1～#3、#6 與
 *   `backend/tests/reference/bazi_material_cases.py` 的 `BAZI_UI_INCOMPLETE_CASES`（附手算推導）；
 *   空亡依素材六甲旬空手算，藏干依素材藏干表。
 * - 原因與上游的中文抄自 spec US5 #1、#7 與 data-model §1.15（名稱見 T111 對照表）。
 * - 查找次序、印比合化與陰干從勢用手寫清單或 fixture 複本，於各測試內註明。
 */
import { mount, type DOMWrapper } from '@vue/test-utils';
import { createPinia, setActivePinia, type Pinia } from 'pinia';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import Undetermined, { type UndeterminedProps } from '../../src/components/bazi/Undetermined.vue';
import { LIMITATION_LABELS, UNDETERMINED_REASON_LABELS } from '../../src/labels';
import {
  AFTER_LICHUN,
  BEFORE_LICHUN,
  CHART_SECTIONS,
  COMPLETE_TRUE_CONG,
  DAY_UNDETERMINED,
  HOUR_UNKNOWN,
  MONTH_PILLAR_ONLY,
  PARTIAL_CASES,
  SHICHEN_ONLY,
  chooseLuck,
  chooseYear,
  expectBefore,
  expectNoText,
  expectText,
  mountCase,
  must,
  pillarCells,
  pillarChars,
  section,
  squash,
  type ChartCase,
  type Scope,
  type UndeterminedField,
} from './us5-support';

type Reason = UndeterminedField['reason'];
type Upstream = UndeterminedField['upstream_code'];
type GateResult = components['schemas']['GateResult'];

let pinia: Pinia;

beforeEach(() => {
  pinia = createPinia();
  setActivePinia(pinia);
  vi.spyOn(globalThis, 'fetch').mockImplementation(() => {
    throw new Error('rendering must not send requests');
  });
});

afterEach(() => {
  vi.restoreAllMocks();
});

function field(
  path: string,
  upstream: Upstream,
  reason: Reason = 'HOUR_PILLAR_UNDETERMINED',
): UndeterminedField {
  return { path, reason, upstream_code: upstream };
}

describe('Undetermined：以路徑查原因', () => {
  function textOf(props: UndeterminedProps): string {
    return squash(mount(Undetermined, { props }).text());
  }

  it('路徑完全相同：寫「無法判定（時辰不詳）」，根元素標明路徑', () => {
    const wrapper = mount(Undetermined, {
      props: { fields: [field('/pillars/hour', 'HOUR_UNKNOWN')], path: '/pillars/hour' },
    });
    expect(squash(wrapper.text())).toBe('無法判定（時辰不詳）');
    expect(wrapper.attributes('data-undetermined')).toBe('/pillars/hour');
  });

  // 四筆的上游都不同，才分得出查到哪一筆；依序拿掉優先的那一筆。
  const child = field('/liunian/3/segments/1', 'MINUTE_UNKNOWN');
  const far = field('/liunian', 'HOUR_UNKNOWN');
  const near = field('/liunian/3', 'HOUR_AMBIGUOUS_UNDER_DST');
  const same = field('/liunian/3/segments', 'DATE_AMBIGUOUS_UNDER_DST');

  it.each([
    { found: '相同的路徑', fields: [child, far, near, same], label: '夏令時間使日期不唯一' },
    { found: '最近的祖先', fields: [child, far, near], label: '夏令時間使時辰不唯一' },
    {
      found: '最近的祖先（清單次序相反）',
      fields: [near, far, child],
      label: '夏令時間使時辰不唯一',
    },
    { found: '較遠的祖先', fields: [child, far], label: '時辰不詳' },
    { found: '子孫', fields: [child], label: '只知時辰' },
  ])('查找次序：$found', ({ fields, label }) => {
    expect(textOf({ fields, path: '/liunian/3/segments' })).toBe(`無法判定（${label}）`);
  });

  it('一行文字涵蓋多筆子孫時，取清單上的第一筆', () => {
    const fields = [
      field('/pillars/year/hidden_stems/0/ten_god', 'DATE_AMBIGUOUS_UNDER_DST'),
      field('/pillars/year/hidden_stems/1/ten_god', 'HOUR_UNKNOWN'),
    ];
    expect(textOf({ fields, path: '/pillars/year/hidden_stems', subject: '十神' })).toBe(
      '十神無法判定（夏令時間使日期不唯一）',
    );
  });

  it('以「/」分段比對：/liunian/1 與 /liunian/11 互不相干', () => {
    const eleven = field('/liunian/11/stem_ten_god', 'HOUR_UNKNOWN');
    const one = field('/liunian/1/stem_ten_god', 'DATE_AMBIGUOUS_UNDER_DST');
    expect(textOf({ fields: [eleven], path: '/liunian/1' })).toBe('無法判定');
    expect(textOf({ fields: [eleven, one], path: '/liunian/1' })).toBe(
      '無法判定（夏令時間使日期不唯一）',
    );
    expect(textOf({ fields: [field('/liunian/1', 'HOUR_UNKNOWN')], path: '/liunian/11' })).toBe(
      '無法判定',
    );
  });

  it('沒有上游代碼：改寫原因標籤', () => {
    const fields = [field('/dayun', null, 'DIRECTION_UNDETERMINED')];
    expect(textOf({ fields, path: '/dayun', subject: '大運' })).toBe(
      '大運無法判定（大運方向無法判定）',
    );
    expect(textOf({ fields, path: '/dayun', subject: '大運', block: true })).toBe(
      '大運無法判定原因：大運方向無法判定',
    );
  });

  it('block 寫法：主詞一行，原因另起一行並附上游', () => {
    const wrapper = mount(Undetermined, {
      props: {
        fields: [field('/day_master', 'DATE_AMBIGUOUS_UNDER_DST', 'DAY_PILLAR_UNDETERMINED')],
        path: '/day_master',
        subject: '日主',
        block: true,
      },
    });
    const reason = '原因：日柱無法判定，連帶日主無法判定（夏令時間使日期不唯一）';
    expect(wrapper.attributes('data-undetermined')).toBe('/day_master');
    expect(squash(wrapper.text())).toBe(`日主無法判定${reason}`);
    const lines = wrapper.findAll('*').map((element) => squash(element.text()));
    expect(lines).toContain(reason);
  });

  it('清單查不到：只寫「無法判定」，不編造原因', () => {
    const fields = [field('/pillars/hour', 'HOUR_UNKNOWN')];
    expect(textOf({ fields, path: '/geju', subject: '格局名稱與候選' })).toBe(
      '格局名稱與候選無法判定',
    );
    expect(textOf({ fields, path: '/geju', subject: '格局名稱與候選', block: true })).toBe(
      '格局名稱與候選無法判定',
    );
  });

  it('每個原因代碼與上游代碼都寫成中文，不出現英文代碼或路徑', () => {
    // 鍵取自對照表（labels.spec.ts 已驗與契約列舉一致）；只比對文字的形式。
    const reasons = Object.keys(UNDETERMINED_REASON_LABELS) as Reason[];
    const upstreams = Object.keys(LIMITATION_LABELS) as NonNullable<Upstream>[];
    expect(reasons).toHaveLength(10);
    expect(upstreams).toHaveLength(8);
    const zh = '[\\p{Script=Han}\\d，「」]+';
    const inline = new RegExp(`^大運無法判定（${zh}）$`, 'u');
    const block = new RegExp(`^大運無法判定原因：${zh}（${zh}）$`, 'u');
    const blockWithoutUpstream = new RegExp(`^大運無法判定原因：${zh}$`, 'u');
    for (const reason of reasons) {
      const props = { path: '/dayun', subject: '大運' };
      const withoutUpstream = [field('/dayun', null, reason)];
      expect(textOf({ ...props, fields: withoutUpstream }), reason).toMatch(inline);
      expect(textOf({ ...props, fields: withoutUpstream, block: true }), reason).toMatch(
        blockWithoutUpstream,
      );
      for (const upstream of upstreams) {
        const fields = [field('/dayun', upstream, reason)];
        expect(textOf({ ...props, fields }), upstream).toMatch(inline);
        expect(textOf({ ...props, fields, block: true }), upstream).toMatch(block);
      }
    }
  });
});

describe('後端清單的每一筆都在畫面上寫出原因（FR-060、US5 #7）', () => {
  /** 路徑第一段 → 欄位所屬的區塊。「日主有哪些支撐」沒有獨立標題編號，原因另由 DayMasterSupport.spec.ts 核對。 */
  const TITLE_IDS: Readonly<Record<string, string>> = {
    pillars: 'pillars-title',
    void: 'pillars-title',
    day_master: 'day-master-roots-title',
    day_master_roots: 'day-master-roots-title',
    ten_god_counts: 'ten-god-counts-title',
    geju: 'geju-title',
    auxiliary_pillars: 'auxiliary-title',
    dayun: 'dayun-title',
    liunian: 'liunian-title',
    month_commander: 'month-commander-title',
    xiaoyun: 'dayun-title',
  };
  const UPSTREAM_TEXT = new Map<Upstream, string>([
    ['HOUR_UNKNOWN', '時辰不詳'],
    ['MINUTE_UNKNOWN', '只知時辰'],
    ['DATE_AMBIGUOUS_UNDER_DST', '夏令時間使日期不唯一'],
  ]);
  const SEGMENT_REASON_TEXT = new Map<Reason, string>([
    ['JIAOYUN_INSTANT_NOT_UNIQUE', '交運時刻只知區間'],
    ['DAYUN_END_NOT_UNIQUE', '第 10 步大運的結束時刻只知區間'],
  ]);

  /** 一組藏干的十神合寫成一行，其餘欄位各自一處。 */
  function displayPath(path: string): string {
    return path.replace(/\/\d+\/ten_god$/, '');
  }

  /** 從格與化氣判定在進階資料自成一個區塊（FR-074）。 */
  function titleIdOf(path: string): string {
    return /^\/geju\/(cong|huaqi)_evaluations/.test(path)
      ? 'geju-evaluations-title'
      : TITLE_IDS[path.split('/')[1]!]!;
  }

  function requiredTexts({ path, reason, upstream_code }: UndeterminedField): string[] {
    const upstream = UPSTREAM_TEXT.get(upstream_code);
    if (!upstream) throw new Error(`unexpected upstream code ${upstream_code}`);
    if (!path.includes('/segments/')) return ['無法判定', upstream];
    return ['歸屬未定', `原因：${SEGMENT_REASON_TEXT.get(reason)}（${upstream}）`];
  }

  /** 沒有在所屬區塊寫出原因的欄位；同一路徑出現多次時每一處都要寫。 */
  function unexplained(scope: Scope, fields: readonly UndeterminedField[]): string[] {
    const isExplained = (item: UndeterminedField): boolean => {
      const titleId = titleIdOf(item.path);
      const shown = scope.findAll(
        `section[aria-labelledby$="${titleId}"] [data-undetermined="${displayPath(item.path)}"]`,
      );
      const required = requiredTexts(item).map(squash);
      return (
        shown.length > 0 &&
        shown.every((element) => required.every((text) => squash(element.text()).includes(text)))
      );
    };
    return fields.filter((item) => !isExplained(item)).map((item) => item.path);
  }

  it.each(PARTIAL_CASES)('$title：流年以外的每一筆', async (testCase) => {
    const { scope, chart } = mountCase(testCase, pinia);
    // 小運列在童限的各年之下（ui-content §4）；大運無法判定時沒有選擇，直接寫原因。
    if (chart.dayun) await chooseLuck(scope, 'childhood');
    const fields = chart.undetermined_fields.filter(
      ({ path }) =>
        !/^\/liunian\/\d+\//.test(path) &&
        // 長生的依據不在畫面上顯示（只顯示長生本身），沒有對應的格子。
        !path.endsWith('/growth_stage_evidence'),
    );
    expect(fields.length).toBeGreaterThan(0);
    expect(unexplained(scope, fields)).toEqual([]);
  });

  const WITH_LIUNIAN: readonly ChartCase[] = [
    HOUR_UNKNOWN,
    BEFORE_LICHUN,
    AFTER_LICHUN,
    DAY_UNDETERMINED,
    SHICHEN_ONLY,
  ];

  // 只抽年份：有未定段的年份全部驗，一般年份驗頭、中、尾各一個（寫法相同，逐年全驗太慢）。
  it.each(WITH_LIUNIAN)('$title：流年各年的欄位與歸屬未定段', async (testCase) => {
    const { scope, chart } = mountCase(testCase, pinia);
    const liunian = chart.liunian!.map((entry, index) => ({
      index,
      year: entry.year,
      changing: entry.segments.some((segment) => segment.status === 'undetermined'),
    }));
    const ordinary = liunian.filter((entry) => !entry.changing);
    const sampled = [
      ...liunian.filter((entry) => entry.changing),
      ordinary[0]!,
      ordinary[Math.floor(ordinary.length / 2)]!,
      ordinary.at(-1)!,
    ];
    // 十步各交運一次，加上第 10 步結束，至少 11 年有未定段。
    expect(sampled.length).toBeGreaterThanOrEqual(14);

    const missing: string[] = [];
    for (const { index, year } of sampled) {
      await chooseYear(scope, year);
      missing.push(
        ...unexplained(
          scope,
          chart.undetermined_fields.filter(({ path }) => path.startsWith(`/liunian/${index}/`)),
        ),
      );
    }
    expect(missing).toEqual([]);
  });

  it.each(PARTIAL_CASES)('$title：值為 null 的格子不留空白，也不只寫「—」', (testCase) => {
    const { scope } = mountCase(testCase, pinia);
    // 落空亡列、神煞列的「—」表示已判定而沒有（另在四柱表核對）；童限列的「—」是不適用。
    const pillarRows = section(scope, 'pillars-title')
      .findAll('tbody tr')
      .filter((row) => !['落空亡', '神煞'].includes(row.find('th').text()));
    const cells = [
      ...pillarRows.flatMap((row) => row.findAll('td')),
      ...scope.findAll('[data-luck] :is(dd, p)'),
      ...scope.findAll('tr[data-step] td'),
      ...scope.findAll('[data-testid="liunian-detail"] dd'),
    ];
    expect(cells.length).toBeGreaterThan(0);
    const texts = cells.map((cell) => cell.text());
    expect(texts.filter((text) => text === '' || text === '—')).toEqual([]);
  });

  it.each([...PARTIAL_CASES, SHICHEN_ONLY])(
    '$title：各區塊不出現英文代碼或 JSON Pointer',
    (testCase) => {
      const { scope } = mountCase(testCase, pinia);
      for (const { titleId } of CHART_SECTIONS) {
        const text = section(scope, titleId).text();
        expect(text).not.toMatch(/[A-Z]{2,}_[A-Z]/);
        expect(text).not.toMatch(
          /\/(pillars|void|day_master|ten_god_counts|geju|dayun|liunian|auxiliary_pillars)/,
        );
      }
    },
  );
});

describe('四柱表：缺柱與缺日主（FR-037、FR-038；US5 #1、#3）', () => {
  const ROWS = ['十神', '天干', '地支', '藏干', '長生', '自坐', '納音', '落空亡', '柱空亡', '神煞'];
  const DATE = '無法判定（夏令時間使日期不唯一）';
  const HOUR = '無法判定（時辰不詳）';

  /** 整柱合併的格子：從第一列「十神」起涵蓋全部資料列，格內只寫一次。 */
  function expectMerged(cell: DOMWrapper<Element> | undefined, path: string, text: string): void {
    expect(cell).toBeDefined();
    expect(cell!.attributes('rowspan')).toBe(String(ROWS.length));
    expect(squash(cell!.text())).toBe(squash(text));
    expect(
      cell!.findAll('[data-undetermined]').map((item) => item.attributes('data-undetermined')),
    ).toEqual([path]);
  }

  it('時辰不詳：時柱合併成一格寫原因，其他列不再有時柱的格子，也沒有假設的時柱', () => {
    const { scope } = mountCase(HOUR_UNKNOWN, pinia);
    const first = pillarCells(scope, '十神');
    expect(first).toHaveLength(4);
    expectMerged(first[3], '/pillars/hour', HOUR);
    for (const heading of ROWS.slice(1)) expect(pillarCells(scope, heading)).toHaveLength(3);
    // 丙子、甲午、丙戌（spec US5 #1）。
    expect(pillarChars(scope, '天干')).toBe('丙甲丙');
    expect(pillarChars(scope, '地支')).toBe('子午戌');
  });

  it('日柱、時柱不明：各自合併，原因分別是日期不唯一與時辰不詳', () => {
    const { scope } = mountCase(DAY_UNDETERMINED, pinia);
    const first = pillarCells(scope, '十神');
    expect(first).toHaveLength(4);
    expectMerged(first[2], '/pillars/day', DATE);
    expectMerged(first[3], '/pillars/hour', HOUR);
    // 己未、壬申（BAZI_UI_INCOMPLETE_CASES「spec-us5-3-day-undetermined」）。
    expect(pillarChars(scope, '天干')).toBe('己壬');
    expect(pillarChars(scope, '地支')).toBe('未申');
    // 納音不依賴日主，照常顯示：己未天上火、壬申劍鋒金（六十甲子納音）。
    const [yearNayin, monthNayin] = pillarCells(scope, '納音');
    expectText(yearNayin!, '天上火');
    expectText(monthNayin!, '劍鋒金');
  });

  it('日主不明：年柱、月柱的十神與長生寫原因；藏干照列，十神只在格尾寫一次', () => {
    const { scope } = mountCase(DAY_UNDETERMINED, pinia);
    for (const heading of ['十神', '長生']) {
      const [year, month] = pillarCells(scope, heading);
      expect(squash(year!.text())).toBe(DATE);
      expect(squash(month!.text())).toBe(DATE);
    }
    // 未藏己丁乙、申藏庚壬戊。
    const hidden = pillarCells(scope, '藏干');
    for (const [cell, stems] of [
      [hidden[0]!, ['己', '丁', '乙']],
      [hidden[1]!, ['庚', '壬', '戊']],
    ] as const) {
      const text = squash(cell.text());
      for (const stem of stems) expect(text).toContain(stem);
      expect(text.endsWith(`十神${DATE}`)).toBe(true);
      expect(text.split('無法判定')).toHaveLength(2);
    }
  });

  it('只剩月柱：年、日、時三柱各自合併；落空亡列與表下各寫日旬、年旬的原因', () => {
    const { scope } = mountCase(MONTH_PILLAR_ONLY, pinia);
    const first = pillarCells(scope, '十神');
    expect(first).toHaveLength(4);
    expectMerged(first[0], '/pillars/year', DATE);
    expectMerged(first[2], '/pillars/day', DATE);
    expectMerged(first[3], '/pillars/hour', HOUR);
    expect(pillarChars(scope, '天干')).toBe('丙');
    expect(pillarChars(scope, '地支')).toBe('寅');
    const [month] = pillarCells(scope, '落空亡');
    expectText(month!, `日旬${DATE}`);
    expectText(month!, `年旬${DATE}`);
    const pillars = section(scope, 'pillars-title');
    expectText(pillars, `日旬空亡：${DATE}`);
    expectText(pillars, `年旬空亡：${DATE}`);
  });

  it('落空亡列：日旬無法判定與已判定的年旬空亡並存', () => {
    // 合成：把月柱改成落在年旬空亡；日旬仍因日柱不明而無法判定。
    const { scope } = mountCase(DAY_UNDETERMINED, pinia, (chart) => {
      chart.pillars.month!.in_void.year_xun = true;
    });
    const [year, month] = pillarCells(scope, '落空亡');
    expect(squash(year!.text())).toBe(`日旬${DATE}`);
    expectText(month!, '年旬空亡');
    expectText(month!, `日旬${DATE}`);
    expectText(section(scope, 'pillars-title'), `日旬空亡：${DATE}`);
  });
});

describe('整個區塊無法判定：標題照常，內容寫主詞與原因（FR-038、FR-060；US5 #3）', () => {
  const NO_DAY = '原因：日柱無法判定，連帶日主無法判定（夏令時間使日期不唯一）';
  const NO_DIRECTION = '原因：大運方向無法判定（夏令時間使日期不唯一）';

  it.each([
    { testCase: DAY_UNDETERMINED, path: '/day_master', subject: '日主', reason: NO_DAY },
    { testCase: DAY_UNDETERMINED, path: '/ten_god_counts', subject: '十神計數', reason: NO_DAY },
    { testCase: DAY_UNDETERMINED, path: '/geju', subject: '格局名稱與候選', reason: NO_DAY },
    { testCase: MONTH_PILLAR_ONLY, path: '/day_master', subject: '日主', reason: NO_DAY },
    { testCase: MONTH_PILLAR_ONLY, path: '/geju', subject: '格局名稱與候選', reason: NO_DAY },
    { testCase: MONTH_PILLAR_ONLY, path: '/dayun', subject: '大運', reason: NO_DIRECTION },
    { testCase: MONTH_PILLAR_ONLY, path: '/liunian', subject: '流年', reason: NO_DIRECTION },
  ])('$testCase.title：$subject', ({ testCase, path, subject, reason }) => {
    const { scope } = mountCase(testCase, pinia);
    const titleIds = {
      '/day_master': 'day-master-roots-title',
      '/ten_god_counts': 'ten-god-counts-title',
      '/geju': 'geju-title',
      '/dayun': 'dayun-title',
      '/liunian': 'liunian-title',
    } as const;
    const block = section(scope, titleIds[path as keyof typeof titleIds]);
    expect(squash(must(block, `[data-undetermined="${path}"]`).text())).toBe(
      squash(`${subject}無法判定${reason}`),
    );
    // 整個區塊沒有內容，不再加「僅依已知的柱判定」。
    expect(block.findAll('[data-testid="basis-note"]')).toHaveLength(0);
  });

  it('通根與日主同一區塊，各自寫無法判定', () => {
    const { scope } = mountCase(DAY_UNDETERMINED, pinia);
    const roots = must(
      section(scope, 'day-master-roots-title'),
      '[data-undetermined="/day_master_roots"]',
    );
    expectText(roots, '通根無法判定');
    expectText(roots, '夏令時間使日期不唯一');
  });
});

describe('格局判定的原因寫在該筆、該項之內（FR-037、FR-060）', () => {
  it.each([HOUR_UNKNOWN, BEFORE_LICHUN])(
    '$title：無法判定的閘門各自附原因，已判定的不附',
    (testCase) => {
      const { scope, chart } = mountCase(testCase, pinia);
      const { cong_evaluations: cong, huaqi_evaluations: huaqi } = chart.geju!;
      const lists: { testId: string; path: string; gates: Record<string, GateResult>[] }[] = [
        {
          testId: 'cong-evaluation',
          path: '/geju/cong_evaluations',
          gates: cong.map((row) => row.gates),
        },
        {
          testId: 'huaqi-evaluation',
          path: '/geju/huaqi_evaluations',
          gates: huaqi.map((row) => row.gates),
        },
      ];
      const shown: string[] = [];
      const expected: string[] = [];
      for (const { testId, path, gates } of lists) {
        const items = scope.findAll(`[data-testid="${testId}"]`);
        expect(items).toHaveLength(gates.length);
        gates.forEach((row, index) => {
          for (const [key, gate] of Object.entries(row)) {
            const cell = must(items[index]!, `[data-gate="${key}"]`);
            if (gate.state === 'undeterminable') {
              expected.push(`${path}/${index}/gates/${key}：無法判定（時辰不詳）`);
            }
            for (const reason of cell.findAll('[data-undetermined]')) {
              shown.push(`${reason.attributes('data-undetermined')}：${squash(reason.text())}`);
            }
          }
        });
      }
      expect(expected.length).toBeGreaterThan(0);
      expect(shown).toEqual(expected);
    },
  );

  it('印比合化的條件與配對等級無法判定時，各自附原因', () => {
    // 合成：借 US6 #17 的印比驗證，改成缺時柱、條件 (4) 與配對等級待定。
    const base = '/geju/cong_evaluations/0/evidence_values/yinbi_validations/0';
    const { scope } = mountCase(COMPLETE_TRUE_CONG, pinia, (chart) => {
      const validation = chart.geju!.cong_evaluations[0]!.evidence_values.yinbi_validations[0]!;
      expect(validation.conditions[3]!.code).toBe('c4');
      validation.conditions[3]!.state = 'undeterminable';
      validation.pairing_grade = 'undeterminable';
      chart.partial_basis = ['WITHOUT_HOUR_PILLAR'];
      chart.undetermined_fields = [
        field(`${base}/conditions/3`, 'HOUR_UNKNOWN'),
        field(`${base}/pairing_grade`, 'HOUR_UNKNOWN'),
      ];
    });
    const items = scope.findAll('[data-testid="cong-evaluation"]');
    expect(items).toHaveLength(2);
    const validations = must(items[0]!, '[data-testid="yinbi-validations"]');
    for (const path of [`${base}/conditions/3`, `${base}/pairing_grade`]) {
      expect(squash(must(validations, `[data-undetermined="${path}"]`).text())).toBe(
        '無法判定（時辰不詳）',
      );
    }
    expectText(validations, '化神通根：無法判定（時辰不詳）');
    expect(items[1]!.findAll('[data-undetermined]')).toHaveLength(0);
  });

  it('陰干從勢無法判定：閘門之後加一行原因', () => {
    // 合成：只改這個欄位為 null 並列入清單。
    const path = '/geju/cong_evaluations/0/is_yin_stem_following_trend';
    const { scope } = mountCase(HOUR_UNKNOWN, pinia, (chart) => {
      chart.geju!.cong_evaluations[0]!.is_yin_stem_following_trend = null;
      chart.undetermined_fields.push(field(path, 'HOUR_UNKNOWN'));
    });
    const items = scope.findAll('[data-testid="cong-evaluation"]');
    expect(items).toHaveLength(2);
    const line = must(items[0]!, `[data-undetermined="${path}"]`);
    expect(squash(line.text())).toBe('陰干從勢無法判定（時辰不詳）');
    expectBefore(must(items[0]!, '[data-gate="g"]'), line);
    expectNoText(items[1]!, '陰干從勢');
  });

  it.each([true, false])('陰干從勢已判定（%s）時不顯示', (value) => {
    const { scope } = mountCase(HOUR_UNKNOWN, pinia, (chart) => {
      for (const row of chart.geju!.cong_evaluations) row.is_yin_stem_following_trend = value;
    });
    const geju = section(scope, 'geju-evaluations-title');
    expect(geju.findAll('[data-testid="cong-evaluation"]')).toHaveLength(2);
    expectNoText(geju, '陰干從勢');
  });
});
