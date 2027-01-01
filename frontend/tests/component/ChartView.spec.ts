/**
 * T118（ChartView 與 BaziPage 組合）：命盤總覽、aria-live 宣告、無判斷層內容
 * （FR-058、FR-059、FR-064、FR-067；SC-015；US4 #1、#4、#7）。
 *
 * - ChartView 把後端回應原樣分派給 FR-058 的各區塊元件，不做任何計算。
 * - US4 #4：畫面沒有日主強弱、用神、喜忌、成敗或「怎麼看這張盤」類解讀段落。
 * - BaziPage：命盤載入完成以 aria-live 區域宣告；錯誤以 ErrorPanel（role="alert"）宣告；
 *   命盤旁固定顯示傳統文化提示。
 *
 * 資料來源：`bazi-18-1-default.json`（素材 2.4.6 §18.1）、`bazi-18-1-extended-tongzi.json`、
 * `bazi-late-zi-2024-02-10.json`、`bazi-us6-17-undetermined-main.json`、
 * `errors/BAZI_GENDER_REQUIRED.json`。
 *
 * T212（FR-058、FR-061、FR-065、FR-074；US9 #7；contracts/ui-simplified-page.md §3）：區塊次序、
 * 「進階資料」預設收合，以及哪些旗標與限制說明不得收合。旗標與限制說明的全部代碼抄自
 * data-model §1.15 與 001 契約，以 fixture 複本逐一代入。
 *
 * T273（FR-061、FR-074；SC-015；US10 #8、#10；contracts/ui-content.md §1）：新的次序、十個收合區塊、
 * 全部展開、標題列的未定提示，以及改設定與重新送出時的開合。
 *
 * T323、T324（FR-079、FR-088、FR-090；US4 #13、#14；contracts/ui-content.md §10）：造別的年干陰陽，以及
 * 「干支關係名詞說明」的十則與改寫的「神煞」「行運伏吟」。
 *
 * T378（FR-074、FR-086；US4 #12、US9 #6；contracts/ui-content.md §12）：四柱之後接「當步大運與流年」；
 * 命盤與表單都不寫「擴充」與「核心集」。
 */
import { mount } from '@vue/test-utils';
import { createPinia, setActivePinia, type Pinia } from 'pinia';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { components } from '../../src/api/schema.gen';
import BirthForm from '../../src/components/bazi/BirthForm.vue';
import BirthSummary from '../../src/components/bazi/BirthSummary.vue';
import BoundaryNotices from '../../src/components/bazi/BoundaryNotices.vue';
import ChartView from '../../src/components/bazi/ChartView.vue';
import CulturalNotice from '../../src/components/bazi/CulturalNotice.vue';
import DayMasterRoots from '../../src/components/bazi/DayMasterRoots.vue';
import DayunTimeline from '../../src/components/bazi/DayunTimeline.vue';
import ErrorPanel from '../../src/components/bazi/ErrorPanel.vue';
import FiveElementDistribution from '../../src/components/bazi/FiveElementDistribution.vue';
import GejuEvaluations from '../../src/components/bazi/GejuEvaluations.vue';
import GejuPanel from '../../src/components/bazi/GejuPanel.vue';
import LiunianViewer from '../../src/components/bazi/LiunianViewer.vue';
import NextModulesNav from '../../src/components/bazi/NextModulesNav.vue';
import PillarsTable from '../../src/components/bazi/PillarsTable.vue';
import RelationsList from '../../src/components/bazi/RelationsList.vue';
import ShenshaList from '../../src/components/bazi/ShenshaList.vue';
import TenGodCounts from '../../src/components/bazi/TenGodCounts.vue';
import TenGodStatusTable from '../../src/components/bazi/TenGodStatusTable.vue';
import VersionSummary from '../../src/components/bazi/VersionSummary.vue';
import {
  ADVANCED_SECTIONS,
  BEFORE_LICHUN,
  CHART_SECTIONS,
  COMMANDER_CHANGE,
  COMPLETE,
  COMPLETE_TRUE_CONG,
  CURRENT_LUCK,
  DAY_UNDETERMINED,
  DIGEST_CASE,
  FOLDS,
  HOUR_UNKNOWN,
  MONTH_PILLAR_ONLY,
  PARTIAL_CASES,
  SHICHEN_ONLY,
  ZHONGQI_CHANGE,
  candidateChart,
  expectBefore,
  expectNoText,
  expectText,
  factOf,
  fold,
  foldNotes,
  isFoldOpen,
  loadFixture,
  mountCase,
  must,
  section,
  setToday,
  squash,
  type FoldName,
  type Scope,
} from './us5-support';
import BaziPage from '../../src/pages/BaziPage.vue';
import { useChartStore } from '../../src/stores/chart';

type BaziChartResponse = components['schemas']['BaziChartResponse'];
type ErrorResponse = components['schemas']['ErrorResponse'];

const CHARTS = import.meta.glob<BaziChartResponse>('../fixtures/bazi-*.json', {
  eager: true,
  import: 'default',
});
const DEFAULT = CHARTS['../fixtures/bazi-18-1-default.json']!;
const GENDER_ERROR = Object.values(
  import.meta.glob<ErrorResponse>('../fixtures/errors/BAZI_GENDER_REQUIRED.json', {
    eager: true,
    import: 'default',
  }),
)[0]!;

const FORBIDDEN = [
  '日主強弱',
  '身強',
  '身弱',
  '旺衰',
  '用神',
  '喜神',
  '忌神',
  '喜忌',
  '成敗',
  '清濁',
  '吉凶',
  '怎麼看這張盤',
];
const NOTICE_TEXT = '傳統命理僅供文化參考與自我探索，結果為傾向而非斷言';
/** 神煞兩組的內部名稱，頁面不寫（第二十五輪；ui-content §12）。 */
const INTERNAL_SET_NAMES = ['擴充', '核心集'];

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

function mountChart(response: BaziChartResponse) {
  return mount(ChartView, { props: { response }, global: { plugins: [pinia] } });
}

describe('ChartView（T118）', () => {
  it('把後端回應原樣分派給 FR-058 的各區塊元件', () => {
    const wrapper = mountChart(DEFAULT);
    const chart = DEFAULT.chart!;
    expect(wrapper.findComponent(BirthSummary).props('calendar')).toEqual(DEFAULT.calendar);
    expect(wrapper.findComponent(BirthSummary).props('windowEndUtcOffset')).toBeNull();
    expect(wrapper.findComponent(PillarsTable).props('pillars')).toEqual(chart.pillars);
    expect(wrapper.findComponent(DayMasterRoots).props('dayMasterRoots')).toEqual(
      chart.day_master_roots,
    );
    expect(wrapper.findComponent(TenGodCounts).props('tenGodCounts')).toEqual(chart.ten_god_counts);
    for (const part of [TenGodStatusTable, GejuEvaluations]) {
      expect(wrapper.findComponent(part).exists()).toBe(true);
    }
    expect(wrapper.findComponent(TenGodStatusTable).props('tenGodCounts')).toEqual(
      chart.ten_god_counts,
    );
    expect(wrapper.findComponent(GejuEvaluations).props('geju')).toEqual(chart.geju);
    expect(wrapper.findComponent(FiveElementDistribution).props('distribution')).toEqual(
      chart.five_element_distribution,
    );
    expect(wrapper.findComponent(RelationsList).props('relations')).toEqual(chart.relations);
    expect(wrapper.findComponent(RelationsList).props('fuyinMarks')).toEqual(chart.fuyin_marks);
    expect(wrapper.findComponent(ShenshaList).props('shensha')).toEqual(chart.shensha);
    expect(wrapper.findComponent(GejuPanel).props('geju')).toEqual(chart.geju);
    expect(wrapper.findComponent(DayunTimeline).props('dayun')).toEqual(chart.dayun);
    expect(wrapper.findComponent(LiunianViewer).props('liunian')).toEqual(chart.liunian);
    expect(wrapper.findComponent(LiunianViewer).props('dayunSteps')).toEqual(chart.dayun!.steps);
    expect(wrapper.findComponent(BoundaryNotices).props('flags')).toEqual(
      DEFAULT.calendar.boundary_flags,
    );
    expect(wrapper.findComponent(BoundaryNotices).props('extensions')).toEqual(
      chart.boundary_flag_extensions,
    );
    expect(wrapper.findComponent(BoundaryNotices).props('limitations')).toEqual(
      DEFAULT.calendar.limitations,
    );
    expect(wrapper.findComponent(VersionSummary).props('meta')).toEqual(DEFAULT.meta);
    expect(wrapper.findComponent(VersionSummary).props('calendarSettings')).toEqual(
      DEFAULT.calendar.settings_applied,
    );
    expect(wrapper.findComponent(CulturalNotice).props('noticeCodes')).toEqual(
      DEFAULT.meta.notice_codes,
    );
    expect(wrapper.findComponent(NextModulesNav).exists()).toBe(true);
  });

  it('把可能時段終點的偏移傳給出生資料摘要', () => {
    const response = loadFixture(SHICHEN_ONLY.fixture);
    // 合成 fixture 是臺北未時，當日沒有時鐘調整：UTC+8。
    expect(mountChart(response).findComponent(BirthSummary).props('windowEndUtcOffset')).toBe(
      '+08:00',
    );
  });

  it('命盤旁固定顯示傳統文化提示（FR-064）', () => {
    expect(mountChart(DEFAULT).text()).toContain(NOTICE_TEXT);
  });

  it.each(Object.keys(CHARTS))(
    'US4 #4：%s 畫面沒有日主強弱、用神、喜忌、成敗或解讀段落',
    (path) => {
      const wrapper = mountChart(CHARTS[path]!);
      const text = wrapper.text();
      for (const word of FORBIDDEN) expect(text).not.toContain(word);
      expect(wrapper.find('.reading, .readings').exists()).toBe(false);
    },
  );

  it.each(Object.keys(CHARTS))(
    '%s 的文字與標籤都沒有「擴充」「核心集」（T378；FR-086）',
    (path) => {
      // 收合的內容也在 DOM 裡；`html()` 連同 aria-label、title 等屬性一起看。
      const html = mountChart(CHARTS[path]!).html();
      expect(html).toContain('傳統說法・');
      for (const name of INTERNAL_SET_NAMES) expect(html).not.toContain(name);
    },
  );

  it('渲染命盤不發出任何請求', () => {
    mountChart(DEFAULT);
    expect(globalThis.fetch).not.toHaveBeenCalled();
  });
});

const DIGEST = '[data-testid="chart-digest"]';
const MORE = '[data-testid="chart-more"]';

/** contracts/ui-content.md §8～§10、§13 的全部文字。 */
const TERM_GUIDES: readonly (readonly [string, readonly (readonly [string, string])[]])[] = [
  [
    '這四項是什麼？',
    [
      ['日主', '日柱的天干，八字用它代表本人。'],
      [
        '出生月份',
        '月份的五行和日主相同，或生日主，就寫「幫」，其他寫「不幫」。這一項不看月支裡藏的其他天干，所以寫「不幫」的月支，也可能列在「地支的根」。辰、未、戌、丑月整月算土，是現代常見做法。',
      ],
      ['地支的根', '地支裡藏有和日主五行相同的天干，古書叫通根。'],
      [
        '天干的幫手',
        '年、月、時的天干中，和日主五行相同的（比肩、劫財），或生日主的（正印、偏印）。',
      ],
      [
        '地支裡的印星',
        '地支裡藏有生日主的天干（正印、偏印），也幫日主。這裡只算藏在地支裡的，露在天干的列在「天干的幫手」。',
      ],
    ],
  ],
  [
    '四柱名詞說明',
    [
      ['四柱', '年、月、日、時各一柱。每柱上方是天干，下方是地支，合起來共八個字。'],
      ['日主與月令', '日柱的天干稱為日主，也叫日干。月柱的地支稱為月令，也叫月支。'],
      [
        '十神',
        '以日主為準，按五行生剋和陰陽異同分成十種關係。第一列看天干，藏干的十神另列在「藏干」列。',
      ],
      [
        '藏干',
        '地支中所含的天干。展開細項後會標出本氣、中氣、餘氣，這是藏干的層次，旁邊的數字是計算用的權重。',
      ],
      [
        '十二長生',
        '「長生」列標示日主在各地支對應的階段。沐浴、帝旺、養等都是階段名稱。「自坐」列的說明在表下。',
      ],
      ['納音', '每組干支都有傳統的五行名稱，最後一字表示納音五行。'],
      [
        '空亡',
        '每十組干支為一旬，這一旬沒排到的兩個地支稱為空亡。日旬以日柱為準，年旬以年柱為準。',
      ],
      ['落空亡', '這一柱的地支，是不是日旬或年旬的空亡地支。'],
      ['柱空亡', '改用這一柱自己的干支找所屬的旬，得到的兩個空亡地支。只列出，不表示這一柱落空。'],
      [
        '神煞',
        '按干支組合查得的傳統名稱。「日上見」只標在日干查到的天德貴人、月德貴人。「落在本柱」指有些神煞通常不算作為依據的那一柱，卻剛好查到那裡。德秀貴人（選「多列一些」才會列出）在多數命盤都會出現，不是稀有的標記。',
      ],
    ],
  ],
  [
    '十神的五組關係與別名',
    [
      ['比劫', '與日主同五行。陰陽相同為比肩，相異為劫財。'],
      ['食傷', '日主所生的五行。陰陽相同為食神，相異為傷官。'],
      ['財星', '日主所剋的五行。陰陽相同為偏財，相異為正財。'],
      ['官殺', '剋制日主的五行。陰陽相同為七殺（偏官），相異為正官。'],
      ['印星', '生助日主的五行。陰陽相同為偏印（梟神），相異為正印。'],
    ],
  ],
  [
    '干支關係名詞說明',
    [
      ['五合與六合', '五合看兩個天干，六合看兩個地支。「化五行候選」只列出可能轉化的五行。'],
      [
        '三合與三會',
        '三合取同一五行的長生、帝旺、墓三個地支，例如申、子、辰。三會取同一季節的三個地支，例如春季的寅、卯、辰。',
      ],
      ['半合', '三合中只出現兩支，且含帝旺那一支。以申、子、辰為例，申子是生半合，子辰是墓半合。'],
      [
        '拱合',
        '三合中缺了帝旺那一支。例如只有申和辰，就稱為拱合。缺少的子標為「虛拱」，不算入原局。',
      ],
      ['沖、刑、害、破', '古書對幾種固定組合的名稱。這裡只列出，不表示好壞。'],
      ['天干相沖', '甲庚、乙辛、丙壬、丁癸四組。戊、己沒有相沖的天干。'],
      ['六沖', '十二地支排成一圈，正好相對的兩支：子午、丑未、寅申、卯酉、辰戌、巳亥。'],
      [
        '三刑、子卯刑、自刑',
        '寅、巳、申是一組三刑，丑、戌、未是另一組：見到其中兩支寫「兩兩」，三支齊全再寫「整組」。子和卯是子卯刑。辰、午、酉、亥遇到相同的一支是自刑。',
      ],
      ['六害', '子未、丑午、寅巳、卯辰、申亥、酉戌六組。'],
      ['六破', '子酉、丑辰、寅亥、卯午、巳申、未戌六組。'],
    ],
  ],
  [
    '流年與干支關係說明',
    [
      ['流年', '每年一組干支，分別和出生四柱（原局）、當步大運比對。'],
      ['行運伏吟', '大運或流年與原局某一柱的天干、地支都相同。'],
      ['歲運並臨', '流年與大運的天干、地支都相同。'],
      ['反吟', '兩組干支的天干相沖，地支也相沖。'],
      [
        '天剋地沖',
        '流年與日柱的天干相剋、地支相沖。「歲剋日」是流年天干剋日干，「日剋歲」則相反。',
      ],
    ],
  ],
];
const FIXED_NOTES: readonly string[] = [
  '這四項只列出盤上有什麼，不加總，也不下結論；多不一定好，少也不一定壞。各家古書看重的地方不同，干支相合、相沖帶來的變化也沒有算進去。',
  '地支的藏干中有與日主相同的五行，就稱為通根。本氣根稱為強根，中氣根和餘氣根稱為弱根。',
  '大運每十年一步。第一步開始時稱為起運，出生到起運前稱為童限。交運時間標示每一步從何時開始。',
  '「加權」欄中，天干每次計 1，藏干按權重計。「次數」欄中，每出現一次就計 1。日干不計入這兩欄。',
  '十神出現在年干、月干或時干，稱為透干。地支藏干中有相同五行，稱為通根。透干而沒有通根稱為虛浮，只出現在藏干則稱為藏而不透。',
  '出生時的四柱稱為原局。兩柱的天干和地支都相同，稱為原局伏吟。地支相同、天干不同，則稱為支伏吟。',
  '月令是月柱的地支。依月令等條件為命盤分類，稱為取格。分類時採用的藏干列在「取格藏干」。',
];

describe('區塊次序與收合（T212、T273；FR-074；US9 #7、US10 #10）', () => {
  const ADVANCED = 'details[data-testid="advanced-data"]';
  const NOTICE = '[role="note"][aria-label="傳統文化提示"]';

  function isCollapsed(scope: Scope, selector: string): boolean {
    return must(scope, selector).element.closest('details') !== null;
  }

  it('單張命盤依 ui-content §1 的次序排列', () => {
    const wrapper = mountChart(loadFixture('bazi-us9-3-true-solar-hour'));
    const order = [
      must(wrapper, '[data-testid="true-solar-comparison"]'),
      section(wrapper, 'boundary-title'),
      must(wrapper, DIGEST),
      section(wrapper, 'pillars-title'),
      section(wrapper, CURRENT_LUCK.titleId),
      must(wrapper, MORE),
      ...FOLDS.map(({ name }) => fold(wrapper, name)),
      must(wrapper, NOTICE),
      must(wrapper, '[aria-label="接著看"]'),
    ];
    order.slice(1).forEach((current, index) => expectBefore(order[index]!, current));
  });

  it('部分判定說明在最前面', () => {
    const { wrapper } = mountCase(PARTIAL_CASES[0]!, pinia);
    const notice = must(wrapper, '[data-testid="partial-notice"]');
    expectBefore(notice, section(wrapper, 'boundary-title'));
    expectBefore(notice, section(wrapper, 'birth-summary-title'));
  });

  it('欄位說明可按需查閱，與實際盤面和流年事件分開（FR-047、FR-058、FR-074）', () => {
    const chart = mountChart(DEFAULT);
    const terms = [
      [
        'pillars-title',
        '日柱的天干',
        '月令',
        '藏干',
        '十二長生',
        '納音',
        '空亡',
        '落空亡',
        '柱空亡',
        '日上見',
        '落在本柱',
      ],
      ['ten-god-counts-title', '比劫', '食傷', '財星', '七殺（偏官）', '偏印（梟神）'],
      ['liunian-title', '伏吟', '反吟', '歲運並臨', '天剋地沖'],
      ['relations-title', '三合', '三會', '半合', '拱合', '虛拱'],
    ] as const;
    for (const [title, ...names] of terms) {
      const guide = must(section(chart, title), 'details');
      expect((guide.element as HTMLDetailsElement).open).toBe(false);
      for (const term of names) expectText(guide, term);
      expect(guide.find('table, [data-testid="liunian-detail"]').exists()).toBe(false);
    }
    expectText(section(chart, 'ten-god-counts-title'), '日干不計入');
    expectText(section(chart, 'five-elements-title'), '包含日干');
    expectText(section(chart, 'ten-god-status-title'), '透干而沒有通根');
    expectText(section(chart, 'day-master-roots-title'), '與日主相同的五行');
    expectText(section(chart, 'relations-title'), '地支相同、天干不同');
    expectText(section(chart, 'geju-title'), '月柱的地支');
  });

  it('名詞說明與固定說明逐字符合契約，名詞說明預設收合（T306、T324；FR-088；ui-content §8～§10、§13）', () => {
    const chart = mountChart(DEFAULT);
    const guides = chart.findAll('details.term-guide');
    const shown = guides.map((guide) => [
      squash(guide.get('summary').text()),
      guide
        .findAll('dl > div')
        .map((term) => [squash(term.get('dt').text()), squash(term.get('dd').text())]),
    ]);
    const byTitle = (a: readonly unknown[], b: readonly unknown[]) =>
      String(a[0]).localeCompare(String(b[0]));
    expect(shown.sort(byTitle)).toEqual(
      TERM_GUIDES.map(([title, terms]) => [
        title,
        terms.map(([term, text]) => [term, squash(text)]),
      ]).sort(byTitle),
    );
    for (const guide of guides) {
      expect((guide.element as HTMLDetailsElement).open).toBe(false);
    }

    const notes = chart.findAll('.chart-note').map((note) => squash(note.text()));
    expect(notes.sort()).toEqual(FIXED_NOTES.map(squash).sort());
    expectText(section(chart, 'dayun-title'), '左右捲動可查看歲數、年份和交運時間。');
    expectText(
      section(chart, 'five-elements-title'),
      '天干每個計 10 分，包含日干。藏干的權重先乘 10，月支藏干的分數再乘 1.5。',
    );
  });

  it('基本資料含造別、國曆、農曆、節氣、起運與空亡', () => {
    const basics = section(mountChart(DEFAULT), 'birth-summary-title');
    expect(must(basics, 'h2').text()).toBe('基本資料');
    // §18.1：7 歲 3 個月 11 天起運；庚辰屬甲戌旬，申酉空。
    for (const text of [
      '陽男（乾造）',
      '1990-05-15',
      '4月21日',
      '立夏',
      '7 歲 3 個月 11 天',
      '申、酉',
    ]) {
      expectText(basics, text);
    }
  });

  it.each([
    { name: '庚午年男命', fixture: COMPLETE.fixture, shown: '陽男（乾造）' },
    { name: '己未年男命', fixture: 'bazi-us9-3-true-solar-summer-time', shown: '陰男（乾造）' },
    { name: '癸卯年女命', fixture: SHICHEN_ONLY.fixture, shown: '陰女（坤造）' },
    { name: '年柱無法判定', fixture: MONTH_PILLAR_ONLY.fixture, shown: '男（乾造）' },
    { name: '兩張候選命盤共用', fixture: BEFORE_LICHUN.fixture, shown: '男（乾造）' },
  ])('$name：造別寫「$shown」（T323；FR-090；US4 #13）', ({ fixture, shown }) => {
    const basics = section(mountChart(loadFixture(fixture)), 'birth-summary-title');
    expect(factOf(basics, '造別').text()).toBe(shown);
  });

  it('基本資料不附生肖（FR-079、FR-090）', () => {
    // 庚午年屬馬，只寫在摘要卡。
    const wrapper = mountChart(DEFAULT);
    expectText(must(wrapper, DIGEST), '馬');
    const basics = fold(wrapper, 'basics');
    expectText(basics, '造別');
    for (const text of ['生肖', '馬']) expectNoText(basics, text);
  });

  it.each([COMPLETE_TRUE_CONG, ...PARTIAL_CASES])(
    '$title：摘要與四柱直接顯示，其餘十個區塊收合，內容各在自己的區塊',
    (testCase) => {
      const { scope } = mountCase(testCase, pinia);
      for (const shown of [must(scope, DIGEST), section(scope, 'pillars-title')]) {
        expect(shown.element.closest('details')).toBeNull();
      }
      const more = must(scope, MORE);
      expect(must(more, 'h2').text()).toBe('想看更多');
      expect(must(more, 'button').text()).toBe('全部展開');
      expect(more.element.closest('details')).toBeNull();

      expect(scope.findAll('details[data-section]')).toHaveLength(FOLDS.length);
      for (const { name, heading, titleIds } of FOLDS) {
        const block = fold(scope, name);
        expect((block.element as HTMLDetailsElement).open, name).toBe(false);
        expect(must(block, 'summary h2').text()).toBe(heading);
        for (const titleId of titleIds) section(block, titleId);
      }
      const advanced = must(scope, ADVANCED);
      expect(advanced.element).toBe(fold(scope, 'advanced').element);
      expect(must(advanced, 'summary h2').text()).toBe('進階資料');
      for (const { titleId } of ADVANCED_SECTIONS) section(advanced, titleId);
      for (const element of scope.findAll('[data-testid="partial-notice"]')) {
        expect(element.element.closest('details')).toBeNull();
      }
    },
  );

  it('版本摘要與採用設定在進階資料，格局的「候選、非定論」寫在標題列', () => {
    const wrapper = mountChart(DEFAULT);
    section(must(wrapper, ADVANCED), 'version-title');
    expectText(section(wrapper, 'geju-title'), '候選、非定論');
    expect(foldNotes(wrapper, 'geju')).toEqual(['候選、非定論']);
    for (const { heading } of CHART_SECTIONS) expect(wrapper.text()).toContain(heading);
  });

  type FlagCode = components['schemas']['BoundaryFlag']['code'];
  type LimitationCode = components['schemas']['Limitation']['code'];

  const FLAG_CODES: readonly FlagCode[] = [
    'NEAR_JIE_TRANSITION',
    'NEAR_SHICHEN_BOUNDARY',
    'LATE_ZI_HOUR',
    'YEAR_BOUNDARY_DIFFERS',
    'DST_IN_EFFECT',
    'TRUE_SOLAR_TIME_SENSITIVE',
    'LEAP_MONTH',
    'LOCAL_LUNAR_TABLE_MAY_DIFFER',
  ];

  function withFlag(code: FlagCode, affected: string[]) {
    const response = loadFixture('bazi-us6-17-undetermined-main');
    response.calendar.boundary_flags = [
      {
        code,
        affected_fields: [],
        distance_minutes: null,
        reference_instant_utc: null,
        related_setting: null,
        note_code: null,
      },
    ];
    response.chart!.boundary_flag_extensions = [{ code, bazi_affected_fields: affected }];
    return mountChart(response);
  }

  it.each(FLAG_CODES)('旗標 %s：會改變命盤欄位時不收合，否則放進階資料', (code) => {
    const selector = `[data-flag="${code}"]`;
    const affecting = withFlag(code, ['/pillars/hour']);
    expect(affecting.findAll(selector)).toHaveLength(1);
    expect(isCollapsed(affecting, selector)).toBe(false);
    const harmless = withFlag(code, []);
    expect(harmless.findAll(selector)).toHaveLength(1);
    expect(must(harmless, selector).element.closest(ADVANCED)).not.toBeNull();
  });

  const LIMITATION_CODES: readonly LimitationCode[] = [
    'MINUTE_UNKNOWN',
    'HOUR_UNKNOWN',
    'DATE_AMBIGUOUS_UNDER_DST',
    'HOUR_AMBIGUOUS_UNDER_DST',
    'TRANSITION_WITHIN_WINDOW',
    'LATE_ZI_ADVANCE_POSSIBLE',
    'TRUE_SOLAR_TIME_NOT_APPLIED',
    'HISTORICAL_TZ_DATA_BASIS',
  ];

  it.each(LIMITATION_CODES)('單獨的限制說明 %s：只知時辰與歷史時區資料依據放進階資料', (code) => {
    const response = loadFixture('bazi-us6-17-undetermined-main');
    response.calendar.limitations = [{ code, affected_fields: [] }];
    const wrapper = mountChart(response);
    const selector = `[data-limitation="${code}"]`;
    expect(wrapper.findAll(selector)).toHaveLength(1);
    expect(isCollapsed(wrapper, selector)).toBe(
      ['MINUTE_UNKNOWN', 'HISTORICAL_TZ_DATA_BASIS'].includes(code),
    );
  });

  describe('只知時辰（T249；FR-061）', () => {
    const MINUTE_UNKNOWN = '[data-limitation="MINUTE_UNKNOWN"]';

    it('沒有其他說明：不顯示卡片，基本資料寫出資料等級', () => {
      const wrapper = mountChart(loadFixture(SHICHEN_ONLY.fixture));
      const card = wrapper.findAll('h2').filter((title) => title.text() === '邊界與限制說明');
      expect(card).toHaveLength(0);
      expect(must(wrapper, MINUTE_UNKNOWN).element.closest(ADVANCED)).not.toBeNull();
      expectText(wrapper.findComponent(BirthSummary), '只知時辰');
    });

    it.each(LIMITATION_CODES.slice(1, -1))('同時有 %s：兩項都直接顯示', (code) => {
      const response = loadFixture(SHICHEN_ONLY.fixture);
      response.calendar.limitations.push({ code, affected_fields: [] });
      const wrapper = mountChart(response);
      expect(isCollapsed(wrapper, MINUTE_UNKNOWN)).toBe(false);
      expect(isCollapsed(wrapper, `[data-limitation="${code}"]`)).toBe(false);
    });

    it('同時有會改變命盤的旗標：直接顯示', () => {
      const response = loadFixture(SHICHEN_ONLY.fixture);
      const code = 'DST_IN_EFFECT';
      response.calendar.boundary_flags = [
        {
          code,
          affected_fields: [],
          distance_minutes: null,
          reference_instant_utc: null,
          related_setting: null,
          note_code: null,
        },
      ];
      response.chart!.boundary_flag_extensions = [
        { code, bazi_affected_fields: ['/pillars/hour'] },
      ];
      expect(isCollapsed(mountChart(response), MINUTE_UNKNOWN)).toBe(false);
    });

    it('只有八字層延伸的旗標要顯示：也直接顯示（QA-015）', () => {
      const response = loadFixture(SHICHEN_ONLY.fixture);
      response.calendar.boundary_flags = [];
      response.chart!.boundary_flag_extensions = [
        { code: 'DST_IN_EFFECT', bazi_affected_fields: ['/pillars/hour'] },
      ];
      expect(isCollapsed(mountChart(response), MINUTE_UNKNOWN)).toBe(false);
    });
  });
});

/** 按「全部展開」或「全部收起」。 */
async function toggleAll(scope: Scope): Promise<void> {
  await must(scope, `${MORE} button`).trigger('click');
}

function detailsButton(scope: Scope) {
  return must(section(scope, 'pillars-title'), 'button[aria-expanded]');
}

/** 展開的區塊；四柱表細項寫成 `pillar-details`。 */
function openParts(scope: Scope): string[] {
  const names: string[] = FOLDS.filter(({ name }) => isFoldOpen(scope, name)).map(
    ({ name }) => name,
  );
  return detailsButton(scope).attributes('aria-expanded') === 'true'
    ? ['pillar-details', ...names]
    : names;
}

const ALL_PARTS = ['pillar-details', ...FOLDS.map(({ name }) => name)];

/** 使用者點標題列：瀏覽器改 `open` 後送出 `toggle`。 */
async function clickFold(scope: Scope, name: FoldName): Promise<void> {
  const block = fold(scope, name);
  const details = block.element as HTMLDetailsElement;
  details.open = !details.open;
  await block.trigger('toggle');
}

describe('展開與收起（T273；FR-074；US10 #10）', () => {
  it('全部展開後按鈕改成「全部收起」，再按全部收起；不送出請求', async () => {
    const wrapper = mountChart(DEFAULT);
    expect(openParts(wrapper)).toEqual([]);
    await toggleAll(wrapper);
    expect(openParts(wrapper)).toEqual(ALL_PARTS);
    expect(must(wrapper, `${MORE} button`).text()).toBe('全部收起');
    await toggleAll(wrapper);
    expect(openParts(wrapper)).toEqual([]);
    expect(must(wrapper, `${MORE} button`).text()).toBe('全部展開');
    expect(globalThis.fetch).not.toHaveBeenCalled();
  });

  it('不展開更裡面的收合區', async () => {
    const wrapper = mountChart(loadFixture('bazi-us9-3-true-solar-hour'));
    await toggleAll(wrapper);
    const inner = wrapper.findAll('details:not([data-section])');
    expect(inner.length).toBeGreaterThan(1);
    for (const details of inner) {
      expect((details.element as HTMLDetailsElement).open).toBe(false);
    }
  });

  it('自己點開一個區塊只開那一個；還有沒開的，按鈕仍是「全部展開」', async () => {
    const wrapper = mountChart(DEFAULT);
    await clickFold(wrapper, 'elements');
    expect(openParts(wrapper)).toEqual(['elements']);
    expect(must(wrapper, `${MORE} button`).text()).toBe('全部展開');
    await toggleAll(wrapper);
    expect(openParts(wrapper)).toEqual(ALL_PARTS);
    await clickFold(wrapper, 'geju');
    expect(must(wrapper, `${MORE} button`).text()).toBe('全部展開');
  });

  it('只改設定而重排時維持原來的開合', async () => {
    const wrapper = mountChart(DEFAULT);
    await clickFold(wrapper, 'luck');
    await detailsButton(wrapper).trigger('click');
    wrapper.unmount();
    // 新命盤以新的 key 整張重建（BaziPage）。
    const next = mountChart(CHARTS['../fixtures/bazi-18-1-extended-tongzi.json']!);
    expect(openParts(next)).toEqual(['pillar-details', 'luck']);
  });

  it('候選命盤只改設定而重排時，共用的進階資料也維持展開（CODE18-001）', async () => {
    const sharedOf = (scope: Scope) => section(scope, 'version-title').element.closest('details')!;
    const wrapper = mountChart(loadFixture(BEFORE_LICHUN.fixture));
    const shared = sharedOf(wrapper);
    shared.open = true;
    shared.dispatchEvent(new Event('toggle'));
    wrapper.unmount();
    const next = mountChart(loadFixture(BEFORE_LICHUN.fixture));
    expect(sharedOf(next).open).toBe(true);
    for (const condition of ['before_transition', 'after_transition'] as const) {
      expect(openParts(candidateChart(next, condition))).toEqual([]);
    }
  });

  it('候選命盤各自展開，共用的進階資料不受影響', async () => {
    const wrapper = mountChart(loadFixture(BEFORE_LICHUN.fixture));
    const before = candidateChart(wrapper, 'before_transition');
    const after = candidateChart(wrapper, 'after_transition');
    const shared = section(wrapper, 'version-title').element.closest('details')!;
    await toggleAll(before);
    expect(openParts(before)).toEqual(ALL_PARTS);
    expect(openParts(after)).toEqual([]);
    expect(shared.open).toBe(false);
    await toggleAll(after);
    expect(openParts(after)).toEqual(ALL_PARTS);
    expect(shared.open).toBe(false);
    shared.open = true;
    await toggleAll(before);
    await toggleAll(after);
    expect(shared.open).toBe(true);
    const ids = wrapper.findAll('[id]').map((element) => element.attributes('id')!);
    expect(ids.filter((id, index) => ids.indexOf(id) !== index)).toEqual([]);
  });

  it('候選命盤與會改變結果的提示都不在收合區內（FR-061）', () => {
    const wrapper = mountChart(loadFixture(BEFORE_LICHUN.fixture));
    for (const selector of [
      '#candidates-title',
      '[data-testid="candidate-chart"]',
      '[data-testid="candidate-transition"]',
      '[data-testid="partial-notice"]',
      '[data-limitation="TRANSITION_WITHIN_WINDOW"]',
    ]) {
      const found = wrapper.findAll(selector);
      expect(found.length, selector).toBeGreaterThan(0);
      for (const item of found) expect(item.element.closest('details'), selector).toBeNull();
    }
  });
});

describe('標題列的短字（T273；US10 #8；ui-content §1）', () => {
  beforeEach(() => setToday(2026, 12, 25));
  afterEach(() => {
    vi.useRealTimers();
  });

  /** 有短字的區塊；「候選、非定論」與資料等級固定出現，另外驗。 */
  function undeterminedNotes(scope: Scope): Record<string, string> {
    const notes = FOLDS.map(({ name }) => {
      const texts = foldNotes(scope, name).filter((text) => /可能|無法/.test(text));
      expect(texts.length, name).toBeLessThanOrEqual(1);
      return [name, texts[0]];
    });
    return Object.fromEntries(notes.filter(([, text]) => text !== undefined));
  }

  it('時刻精確、沒有未定內容：不加短字', () => {
    const { scope } = mountCase(DIGEST_CASE, pinia);
    expect(undeterminedNotes(scope)).toEqual({});
    expect(foldNotes(scope, 'geju')).toEqual(['候選、非定論']);
    expect(foldNotes(scope, 'basics')).toEqual(['精確時刻']);
    for (const name of ['luck', 'elements', 'commander', 'advanced'] as const) {
      expect(foldNotes(scope, name), name).toEqual([]);
    }
  });

  it('只知時辰的一般命盤：大運不加短字，基本資料寫「只知時辰」', () => {
    const { scope } = mountCase(SHICHEN_ONLY, pinia);
    expect(undeterminedNotes(scope)).toEqual({});
    expect(foldNotes(scope, 'basics')).toEqual(['只知時辰']);
  });

  it.each([
    { testCase: COMMANDER_CHANGE, notes: { commander: '有兩種可能' } },
    { testCase: ZHONGQI_CHANGE, notes: { auxiliary: '有兩種可能' } },
    // 從格、化氣的判定顯示在進階資料，不算格局名稱與候選。
    { testCase: HOUR_UNKNOWN, notes: { auxiliary: '部分無法判定', advanced: '部分無法判定' } },
    {
      testCase: DAY_UNDETERMINED,
      notes: {
        support: '部分無法判定',
        'ten-gods': '部分無法判定',
        geju: '部分無法判定',
        auxiliary: '部分無法判定',
        basics: '部分無法判定',
        advanced: '部分無法判定',
      },
    },
    {
      testCase: MONTH_PILLAR_ONLY,
      notes: {
        luck: '部分無法判定',
        support: '部分無法判定',
        'ten-gods': '部分無法判定',
        geju: '部分無法判定',
        auxiliary: '部分無法判定',
        basics: '部分無法判定',
        advanced: '部分無法判定',
      },
    },
  ])('$testCase.title', ({ testCase, notes }) => {
    expect(undeterminedNotes(mountCase(testCase, pinia).scope)).toEqual(notes);
  });

  it('同一區塊有兩種可能，也有無法判定的項目：寫「部分無法判定」', () => {
    const { scope } = mountCase(ZHONGQI_CHANGE, pinia, (chart) => {
      chart.auxiliary_pillars.tai_xi = null;
      chart.undetermined_fields.push({
        path: '/auxiliary_pillars/tai_xi',
        reason: 'DAY_PILLAR_UNDETERMINED',
        upstream_code: 'DATE_AMBIGUOUS_UNDER_DST',
      });
    });
    expect(undeterminedNotes(scope)).toEqual({ auxiliary: '部分無法判定' });
  });

  it('大運與流年：目前大運歸屬未定時寫「有兩種可能」', () => {
    setToday(2024, 2, 9);
    expect(undeterminedNotes(mountCase(SHICHEN_ONLY, pinia).scope)).toEqual({
      luck: '有兩種可能',
    });
  });
});

describe('BaziPage 組合（T133）', () => {
  function mountPage() {
    return mount(BaziPage, { global: { plugins: [pinia] } });
  }

  it('頁面套用水墨外框：.ink 根元素、header 與 .mod-head 標題區', () => {
    const wrapper = mountPage();
    expect(wrapper.find('.ink').exists()).toBe(true);
    expect(wrapper.find('.ink header').exists()).toBe(true);
    expect(wrapper.find('.mod-head .mod-title h1').text()).toBe('八字命盤');
  });

  it('尚未排盤時不顯示命盤區塊', () => {
    const wrapper = mountPage();
    expect(wrapper.findComponent(ChartView).exists()).toBe(false);
    expect(wrapper.findComponent(ErrorPanel).exists()).toBe(false);
  });

  it('命盤載入完成：顯示 ChartView，並以 aria-live 區域宣告', async () => {
    const wrapper = mountPage();
    const live = wrapper.find('[aria-live="polite"]');
    expect(live.exists()).toBe(true);
    const chart = useChartStore();
    chart.response = DEFAULT;
    chart.status = 'success';
    await wrapper.vm.$nextTick();
    expect(wrapper.findComponent(ChartView).exists()).toBe(true);
    expect(wrapper.find('[aria-live="polite"]').text()).toContain('命盤已更新');
    expect(wrapper.text()).toContain(NOTICE_TEXT);
  });

  it('錯誤：顯示 ErrorPanel 並以 role="alert" 宣告，不顯示命盤', async () => {
    const wrapper = mountPage();
    const chart = useChartStore();
    chart.response = null;
    chart.failure = { status: 422, code: GENDER_ERROR.error.code, details: null };
    chart.status = 'error';
    await wrapper.vm.$nextTick();
    const panel = wrapper.findComponent(ErrorPanel);
    expect(panel.exists()).toBe(true);
    expect(panel.props('code')).toBe('BAZI_GENDER_REQUIRED');
    expect(panel.find('[role="alert"]').text()).toContain('請選擇性別');
    expect(wrapper.findComponent(ChartView).exists()).toBe(false);
  });

  it('重新送出表單後全部收合（T273；FR-074）', async () => {
    const wrapper = mountPage();
    const chart = useChartStore();
    chart.response = DEFAULT;
    chart.status = 'success';
    await wrapper.vm.$nextTick();
    await toggleAll(wrapper);
    expect(openParts(wrapper)).toEqual(ALL_PARTS);
    vi.spyOn(chart, 'submit').mockResolvedValue(undefined);
    wrapper.findComponent(BirthForm).vm.$emit('submit', {});
    await wrapper.vm.$nextTick();
    expect(openParts(wrapper)).toEqual([]);
  });

  it('表單、對照選項與流派細項都沒有「擴充」「核心集」（T378；FR-086）', () => {
    const wrapper = mountPage();
    // 神煞的題目與只在「多列一些」時出現的細項都在，才不會空掃。
    must(wrapper, 'input[name="shensha_set"][value="extended"]');
    must(wrapper, '#bazi-tongzi-sha');
    for (const name of INTERNAL_SET_NAMES) expect(wrapper.html()).not.toContain(name);
  });

  it('頁面說明資料不會被保存', () => {
    expect(mountPage().text()).toContain('不會被保存');
  });
});
