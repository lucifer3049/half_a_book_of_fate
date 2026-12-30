/**
 * T146（PartialNotice）：部分判定說明與「僅依已知的柱判定」的註記（FR-027、FR-037、FR-038、
 * FR-059、FR-060；SC-015；US5 #1、#3、#6、#7；tasks 檔末 2026-12-22 裁決）。
 *
 * - 部分判定說明只看 `partial_basis`：每個代碼寫標題、缺哪一柱、原因與連帶影響，排在四柱之前。
 *   等級 B 四柱齊全時 `is_partial` 為真，仍不顯示說明與註記。
 * - 月令格局、雜氣格候選、伏吟、與原局的事件沒有自帶納入柱位，在各自區塊註明只依已知的柱判定。
 * - 缺柱時從格、化氣標籤只是上限，依 `is_partial` 判斷，不看 `label_ceiling_applied`；
 *   空亡、化氣、通根等「沒有」不得寫成確定沒有。
 *
 * 資料來源：
 * - US5 合成 fixture（tasks T145）；四柱抄自 spec US5 #1～#3、#6。空亡依六甲旬空手算：丙戌屬
 *   甲申旬（午未）、丙子屬甲戌旬（申酉）、己未屬甲寅旬（子丑）、癸卯與戊戌屬甲午旬（辰巳）。
 * - 「沒有」類文案多數以 fixture 複本清空該清單得到，於各測試內註明。
 */
import { mount } from '@vue/test-utils';
import { createPinia, setActivePinia, type Pinia } from 'pinia';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import PartialNotice from '../../src/components/bazi/PartialNotice.vue';
import {
  AFTER_LICHUN,
  BEFORE_LICHUN,
  CHART_SECTIONS,
  COMPLETE,
  COMPLETE_TRUE_CONG,
  DAY_UNDETERMINED,
  FORBIDDEN_WORDS,
  HOUR_UNKNOWN,
  MONTH_PILLAR_ONLY,
  PARTIAL_CASES,
  SHICHEN_ONLY,
  candidateChart,
  chooseYear,
  expectAllSections,
  expectBefore,
  expectNoText,
  expectText,
  mountCase,
  must,
  pillarCells,
  section,
  squash,
  type BaziChart,
  type Scope,
  type UndeterminedField,
} from './us5-support';

type PartialBasis = components['schemas']['PartialBasis'];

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

const NOTICE = '[data-testid="partial-notice"]';
const NOTE = '[data-testid="basis-note"]';

const HOUR_ITEM = [
  '部分判定：未含時柱',
  '時柱無法判定（時辰不詳）',
  '依賴時柱的欄位也一併無法判定；沒有假設任何時辰。',
];
const DAY_ITEM = [
  '部分判定：日主無法判定',
  '日柱無法判定（夏令時間使日期不唯一）',
  '依賴日主的十神、長生、通根與格局也一併無法判定。',
];
const YEAR_ITEM = [
  '部分判定：未含年柱',
  '年柱無法判定（夏令時間使日期不唯一）',
  '大運方向要看年干，所以大運與流年也一併無法判定。',
];
const LAST_LINE = '其他內容只依已知的柱計算。標示「無法判定」的欄位都附上原因。';

/** `texts` 依序出現在 `scope` 內。 */
function expectInOrder(scope: Scope, texts: readonly string[]): void {
  let rest = squash(scope.text());
  for (const text of texts) {
    expect(rest).toContain(squash(text));
    rest = rest.slice(rest.indexOf(squash(text)) + squash(text).length);
  }
}

describe('PartialNotice', () => {
  const FIELDS: readonly UndeterminedField[] = [
    {
      path: '/pillars/year',
      reason: 'YEAR_PILLAR_UNDETERMINED',
      upstream_code: 'DATE_AMBIGUOUS_UNDER_DST',
    },
    {
      path: '/pillars/day',
      reason: 'DAY_PILLAR_UNDETERMINED',
      upstream_code: 'DATE_AMBIGUOUS_UNDER_DST',
    },
    { path: '/pillars/hour', reason: 'HOUR_PILLAR_UNDETERMINED', upstream_code: 'HOUR_UNKNOWN' },
  ];

  function mountNotice(partialBasis: readonly PartialBasis[]) {
    return mount(PartialNotice, { props: { partialBasis, undeterminedFields: FIELDS } });
  }

  it.each<{ code: PartialBasis; path: string; texts: string[] }>([
    { code: 'WITHOUT_HOUR_PILLAR', path: '/pillars/hour', texts: HOUR_ITEM },
    { code: 'WITHOUT_DAY_MASTER', path: '/pillars/day', texts: DAY_ITEM },
    { code: 'WITHOUT_YEAR_PILLAR', path: '/pillars/year', texts: YEAR_ITEM },
  ])('$texts.0：寫標題、缺哪一柱與原因、連帶影響', ({ code, path, texts }) => {
    const notice = must(mountNotice([code]), NOTICE);
    expectInOrder(notice, [...texts, LAST_LINE]);
    expect(
      notice.findAll('[data-undetermined]').map((item) => item.attributes('data-undetermined')),
    ).toEqual([path]);
    expect(notice.text()).not.toMatch(/[A-Za-z]/);
  });

  it('同時缺多柱：依後端次序各寫一項，末行只寫一次', () => {
    const notice = must(
      mountNotice(['WITHOUT_HOUR_PILLAR', 'WITHOUT_DAY_MASTER', 'WITHOUT_YEAR_PILLAR']),
      NOTICE,
    );
    expectInOrder(notice, [...HOUR_ITEM, ...DAY_ITEM, ...YEAR_ITEM, LAST_LINE]);
    expect(squash(notice.text()).split(squash(LAST_LINE))).toHaveLength(2);
  });

  it('只有因夏令時間缺時柱時，說明填幾點幾分就能確定（QA-013）', () => {
    const hint = '知道幾點幾分的話，在「出生時間」填好，就能確定。';
    const mountHour = (upstream_code: UndeterminedField['upstream_code']) =>
      mount(PartialNotice, {
        props: {
          partialBasis: ['WITHOUT_HOUR_PILLAR'],
          undeterminedFields: [
            { path: '/pillars/hour', reason: 'HOUR_PILLAR_UNDETERMINED', upstream_code },
          ],
        },
      });
    expectInOrder(mountHour('HOUR_AMBIGUOUS_UNDER_DST'), [HOUR_ITEM[2]!, hint, LAST_LINE]);
    expect(squash(mountHour('HOUR_UNKNOWN').text())).not.toContain(squash(hint));
    expect(squash(mountNotice(['WITHOUT_DAY_MASTER']).text())).not.toContain(squash(hint));
  });

  it('以註記角色與名稱提供給輔助科技（FR-067）', () => {
    const notice = must(mountNotice(['WITHOUT_HOUR_PILLAR']), NOTICE);
    expect(notice.attributes('role')).toBe('note');
    expect(notice.attributes('aria-label')).toBe('部分判定說明');
  });

  it('沒有缺柱（空陣列）：不渲染任何元素', () => {
    const wrapper = mountNotice([]);
    expect(wrapper.findAll('*')).toHaveLength(0);
    expect(wrapper.text()).toBe('');
  });
});

describe('部分判定說明在命盤中的位置與出現條件（FR-060、US5 #7）', () => {
  it.each([
    { testCase: HOUR_UNKNOWN, items: [HOUR_ITEM] },
    { testCase: BEFORE_LICHUN, items: [HOUR_ITEM] },
    { testCase: AFTER_LICHUN, items: [HOUR_ITEM] },
    { testCase: DAY_UNDETERMINED, items: [HOUR_ITEM, DAY_ITEM] },
    { testCase: MONTH_PILLAR_ONLY, items: [HOUR_ITEM, DAY_ITEM, YEAR_ITEM] },
  ])('$testCase.title：說明只有一則，排在四柱與其他區塊之前', ({ testCase, items }) => {
    const { scope } = mountCase(testCase, pinia);
    const notice = must(scope, NOTICE);
    expect(scope.findAll(NOTICE)).toHaveLength(1);
    expectInOrder(notice, [...items.flat(), LAST_LINE]);
    for (const { titleId } of CHART_SECTIONS) expectBefore(notice, section(scope, titleId));
  });

  it.each([
    { testCase: SHICHEN_ONLY, isPartial: true },
    { testCase: COMPLETE, isPartial: false },
  ])(
    '$testCase.title：四柱齊全，不顯示部分判定說明與註記（is_partial＝$isPartial）',
    ({ testCase, isPartial }) => {
      const { scope, chart } = mountCase(testCase, pinia);
      expect(chart.is_partial).toBe(isPartial);
      expectAllSections(scope);
      must(scope, '[data-testid="month-order"]');
      expect(scope.findAll(NOTICE)).toHaveLength(0);
      expect(scope.findAll(NOTE)).toHaveLength(0);
      expectNoText(scope, '部分判定');
      expectNoText(scope, '已知的柱');
    },
  );
});

describe('僅依已知的柱判定的註記（2026-12-22 裁決；FR-037）', () => {
  /** 註記所在的區塊：一個區塊恰好一則。 */
  const PLACES = {
    日主與通根: 'section[aria-labelledby$="day-master-roots-title"]',
    十神計數: 'section[aria-labelledby$="ten-god-counts-title"]',
    十神透藏狀態: 'section[aria-labelledby$="ten-god-status-title"]',
    五行分佈: 'section[aria-labelledby$="five-elements-title"]',
    神煞: 'section[aria-labelledby$="shensha-title"]',
    一般干支關係: '[data-relations-general]',
    原局伏吟: '[data-relations-fuyin]',
    月令格局: '[data-testid="month-order"]',
    雜氣格候選: '[data-testid="zaqi"]',
    與原局的事件: '[data-testid="liunian-natal-events"]',
  } as const;
  type Place = keyof typeof PLACES;

  function expectNote(scope: Scope, place: Place, text: string): void {
    const notes = must(scope, PLACES[place]).findAll(NOTE);
    expect(notes.map((note) => squash(note.text()))).toEqual([text]);
  }

  it.each<Place>([
    '日主與通根',
    '十神計數',
    '十神透藏狀態',
    '五行分佈',
    '神煞',
    '一般干支關係',
    '原局伏吟',
    '月令格局',
    '與原局的事件',
  ])('時辰不詳：%s註明未含時柱', (place) => {
    const { scope } = mountCase(HOUR_UNKNOWN, pinia);
    expectNote(scope, place, '僅依已知的柱判定，未含時柱。');
  });

  it('時辰不詳：從格判定標題下也有一則（閘門證據值只計入已知的柱）', () => {
    const { scope } = mountCase(HOUR_UNKNOWN, pinia);
    const geju = section(scope, 'geju-evaluations-title');
    const heading = geju.findAll('h3').find((item) => item.text() === '從格判定');
    expect(heading).toBeDefined();
    const notes = geju
      .findAll(NOTE)
      .filter((note) => note.element.closest(PLACES.月令格局) === null);
    expect(notes.map((note) => squash(note.text()))).toEqual(['僅依已知的柱判定，未含時柱。']);
    expectBefore(heading!, notes[0]!);
    expectBefore(notes[0]!, must(geju, '[data-testid="cong-evaluation"]'));
  });

  it('有雜氣格候選時該區塊另有一則；沒有候選時不出現該區塊', () => {
    // 交接前丑月、癸透年干，有雜氣格候選；交接後寅月，沒有。
    const { wrapper, scope: before } = mountCase(BEFORE_LICHUN, pinia);
    expect(must(before, PLACES.雜氣格候選).findAll('[data-testid="zaqi-candidate"]')).toHaveLength(
      1,
    );
    expectNote(before, '雜氣格候選', '僅依已知的柱判定，未含時柱。');
    expectNote(before, '月令格局', '僅依已知的柱判定，未含時柱。');
    const after = candidateChart(wrapper, 'after_transition');
    expectNote(after, '月令格局', '僅依已知的柱判定，未含時柱。');
    expect(after.findAll(PLACES.雜氣格候選)).toHaveLength(0);
  });

  it.each<Place>(['五行分佈', '神煞', '一般干支關係', '原局伏吟', '與原局的事件'])(
    '日柱、時柱不明：%s依年、日、時的次序列出缺少的柱',
    (place) => {
      const { scope } = mountCase(DAY_UNDETERMINED, pinia);
      expectNote(scope, place, '僅依已知的柱判定，未含日柱、時柱。');
    },
  );

  it.each<Place>(['五行分佈', '神煞', '一般干支關係', '原局伏吟'])(
    '只剩月柱：%s列出三個缺少的柱',
    (place) => {
      const { scope } = mountCase(MONTH_PILLAR_ONLY, pinia);
      expectNote(scope, place, '僅依已知的柱判定，未含年柱、日柱、時柱。');
    },
  );
});

describe('缺柱時從格與化氣標籤只是上限（FR-027；2026-12-22 裁決 2）', () => {
  function titlesOf(scope: Scope, testId: string) {
    return section(scope, 'geju-evaluations-title').findAll(`[data-testid="${testId}"]`);
  }

  it.each([true, false])(
    '「假從候選」寫成「最高只到假從候選（未含時柱）」，「不入從」照寫（label_ceiling_applied＝%s）',
    (ceilingApplied) => {
      // 丙日三柱：從食傷為假從候選、從官殺不入從。改寫旗標，證明畫面只看 is_partial。
      const { scope } = mountCase(HOUR_UNKNOWN, pinia, (chart) => {
        for (const row of chart.geju!.cong_evaluations) row.label_ceiling_applied = ceilingApplied;
      });
      const rows = titlesOf(scope, 'cong-evaluation');
      expect(rows).toHaveLength(2);
      const [first, second] = rows.map((row) => squash(row.text()));
      const ceiling = '最高只到假從候選（未含時柱）';
      expect(first).toContain(`從食傷（所從土）：${ceiling}`);
      expect(first!.replace(ceiling, '')).not.toContain('假從候選');
      expect(second).toContain('從官殺（所從水）：不入從');
      expect(second).not.toContain('最高只到');
    },
  );

  it('「合而不化」照寫；「假化」寫成「最高只到假化（未含時柱）」', () => {
    const asIs = titlesOf(mountCase(BEFORE_LICHUN, pinia).scope, 'huaqi-evaluation');
    expect(asIs).toHaveLength(1);
    expectText(asIs[0]!, '戊癸化火：合而不化');
    expectNoText(asIs[0]!, '最高只到');

    // 合成：同一筆改成假化。
    const falseHua = titlesOf(
      mountCase(BEFORE_LICHUN, pinia, (chart) => {
        chart.geju!.huaqi_evaluations[0]!.label = 'false_hua';
      }).scope,
      'huaqi-evaluation',
    );
    expectText(falseHua[0]!, '戊癸化火：最高只到假化（未含時柱）');
  });

  it('四柱齊全的命盤照寫標籤，不寫上限', () => {
    const { scope } = mountCase(COMPLETE_TRUE_CONG, pinia);
    const rows = titlesOf(scope, 'cong-evaluation');
    expect(rows).toHaveLength(2);
    expectText(rows[0]!, '：真從候選');
    expectNoText(section(scope, 'geju-evaluations-title'), '最高只到');
  });
});

describe('化氣清單可能不完整（FR-060；2026-12-22 裁決 4）', () => {
  const HUAQI = '[data-undetermined="/geju/huaqi_evaluations"]';
  const HOUR_STEM = '時干不明，時干的化氣無法判定（時辰不詳）';

  it.each([HOUR_UNKNOWN, AFTER_LICHUN])(
    '$title：清單為空，先說時干的化氣無法判定，再說已知的天干沒有化氣判定',
    (testCase) => {
      const { scope } = mountCase(testCase, pinia);
      const geju = section(scope, 'geju-evaluations-title');
      expect(geju.findAll('[data-testid="huaqi-evaluation"]')).toHaveLength(0);
      expect(squash(must(geju, HUAQI).text())).toBe(HOUR_STEM);
      expectInOrder(geju, ['化氣判定', HOUR_STEM, '已知的天干沒有化氣判定。']);
    },
  );

  it('清單不為空：接在各筆之後仍說時干的化氣無法判定', () => {
    const { scope } = mountCase(BEFORE_LICHUN, pinia);
    const geju = section(scope, 'geju-evaluations-title');
    const rows = geju.findAll('[data-testid="huaqi-evaluation"]');
    expect(rows).toHaveLength(1);
    const line = must(geju, HUAQI);
    expect(squash(line.text())).toBe(HOUR_STEM);
    expectBefore(rows[0]!, line);
    expectNoText(geju, '沒有化氣判定');
  });

  it('四柱齊全：清單為空時沿用「沒有化氣判定。」，不說時干不明', () => {
    for (const testCase of [COMPLETE, SHICHEN_ONLY]) {
      const geju = section(mountCase(testCase, pinia).scope, 'geju-evaluations-title');
      expect(geju.findAll(HUAQI)).toHaveLength(0);
      expectNoText(geju, '時干不明');
      expectNoText(geju, '已知的天干');
    }
    expectText(
      section(mountCase(COMPLETE, pinia).scope, 'geju-evaluations-title'),
      '沒有化氣判定。',
    );
  });
});

describe('缺柱時「沒有」不寫成確定沒有（FR-037；2026-12-22 裁決 4）', () => {
  const DAY_XUN = '[data-undetermined="/void/day_xun/hit_positions"]';
  const YEAR_XUN = '[data-undetermined="/void/year_xun/hit_positions"]';

  it('空亡（時辰不詳）：日旬落月柱、年旬已知的柱未落空，都說時柱是否落空無法判定', () => {
    const { scope } = mountCase(HOUR_UNKNOWN, pinia);
    const pillars = section(scope, 'pillars-title');
    const hour = '時柱是否落空無法判定（時辰不詳）';
    expect(squash(must(pillars, DAY_XUN).text())).toBe(hour);
    expect(squash(must(pillars, YEAR_XUN).text())).toBe(hour);
    expectInOrder(pillars, [
      '日旬空亡：午、未（落空：月柱）',
      hour,
      '年旬空亡：申、酉（已知的柱未落空）',
      hour,
    ]);
    expectNoText(scope, '四柱未落空');
    // 「—」只表示已判定且未落空：年支子、日支戌都不在午未、申酉之內。
    const row = pillarCells(scope, '落空亡').map((cell) => squash(cell.text()));
    expect(row).toEqual(['—', '日旬空亡', '—']);
  });

  it('空亡（日柱、時柱不明）：年旬子、丑，已知的柱未落空', () => {
    const { scope } = mountCase(DAY_UNDETERMINED, pinia);
    const pillars = section(scope, 'pillars-title');
    expectText(pillars, '年旬空亡：子、丑（已知的柱未落空）');
    expect(squash(must(pillars, YEAR_XUN).text())).toBe('日柱、時柱是否落空無法判定（時辰不詳）');
    expect(pillars.findAll(DAY_XUN)).toHaveLength(0);
    expectNoText(scope, '四柱未落空');
  });

  it('等級 B 四柱齊全：空亡與伏吟維持原文案', () => {
    const { scope } = mountCase(SHICHEN_ONLY, pinia);
    const pillars = section(scope, 'pillars-title');
    expectText(pillars, '日旬空亡：辰、巳（四柱未落空）');
    expectText(pillars, '年旬空亡：辰、巳（四柱未落空）');
    expectNoText(pillars, '是否落空');
    expect(squash(must(scope, '[data-relations-fuyin]').text())).toContain('無伏吟');
  });

  /** 清單為空的情境；`edit` 省略者 fixture 本來就是空的。 */
  const EMPTY_LISTS: {
    name: string;
    testCase: typeof HOUR_UNKNOWN;
    selector: string;
    text: string;
    original: string;
    edit?: (chart: BaziChart) => void;
  }[] = [
    {
      name: '通根（複本清空）',
      testCase: HOUR_UNKNOWN,
      selector: 'section[aria-labelledby$="day-master-roots-title"]',
      text: '已知的柱沒有通根',
      original: '無通根',
      edit: (chart) => {
        chart.day_master_roots!.roots = [];
      },
    },
    {
      // 己、壬不合不沖，未、申無合沖刑害。
      name: '一般干支關係',
      testCase: DAY_UNDETERMINED,
      selector: '[data-relations-general]',
      text: '已知的柱沒有一般干支關係',
      original: '無一般干支關係',
    },
    {
      name: '伏吟',
      testCase: HOUR_UNKNOWN,
      selector: '[data-relations-fuyin]',
      text: '已知的柱沒有伏吟',
      original: '無伏吟',
    },
    {
      name: '常用的神煞（複本清空）',
      testCase: HOUR_UNKNOWN,
      selector: '[data-shensha-group="core"]',
      text: '已知的柱沒有常用的神煞',
      original: '無常用的神煞',
      edit: (chart) => {
        chart.shensha.hits = [];
      },
    },
    {
      name: '其他神煞（複本移除 extended 的命中）',
      testCase: HOUR_UNKNOWN,
      selector: '[data-shensha-group="extended"]',
      text: '已知的柱沒有其他神煞',
      original: '無其他神煞',
      edit: (chart) => {
        chart.shensha.hits = chart.shensha.hits.filter((hit) => hit.set !== 'extended');
      },
    },
    {
      name: '落在本柱（複本清空）',
      testCase: HOUR_UNKNOWN,
      selector: '[data-shensha-self-seat]',
      text: '已知的柱沒有落在本柱的神煞',
      original: '無落在本柱的神煞',
      edit: (chart) => {
        chart.shensha.self_seat_flags = [];
      },
    },
  ];

  it.each(EMPTY_LISTS)('$name：寫「$text」', ({ testCase, selector, text, original, edit }) => {
    const { scope } = mountCase(testCase, pinia, edit);
    const place = must(scope, selector);
    expectText(place, text);
    expectNoText(place, original);
  });

  it('與原局的事件：寫「已知的柱沒有與這一年的事件。」', async () => {
    // 1993 癸酉對己未、壬申：癸不合沖己、壬，酉與未、申無合沖刑害（手算）。
    const { scope } = mountCase(DAY_UNDETERMINED, pinia);
    await chooseYear(scope, 1993);
    expectText(must(scope, '[data-testid="liunian-detail"]'), '1993 年・癸酉');
    const natal = must(scope, '[data-testid="liunian-natal-events"]');
    expectText(natal, '已知的柱沒有與這一年的事件。');
    expectNoText(natal, '沒有與原局的事件');
  });

  it('從格判定清單為空：文案不變', () => {
    const { scope } = mountCase(HOUR_UNKNOWN, pinia, (chart) => {
      chart.geju!.cong_evaluations = [];
    });
    expectText(section(scope, 'geju-evaluations-title'), '沒有從格判定。');
  });
});

describe('部分命盤沒有判斷層內容（FR-059；US4 #4）', () => {
  it.each([...PARTIAL_CASES, SHICHEN_ONLY])(
    '$title：每個區塊與限制說明都在畫面上，且沒有判斷層字樣',
    (testCase) => {
      const { wrapper, scope } = mountCase(testCase, pinia);
      expectAllSections(scope);
      must(wrapper, '[data-limitation]');
      for (const word of FORBIDDEN_WORDS) expectNoText(wrapper, word);
      expect(wrapper.findAll('.reading, .readings')).toHaveLength(0);
    },
  );
});
