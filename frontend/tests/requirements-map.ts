/**
 * SC-015 需求對照表（tasks T119；R-18）：頁面每個展示區塊與互動 → 以固定合成回應驅動的
 * 測試檔。`status: '待補'` 供 User Story 標示還沒補上的測試；US5（T146）與 US7（T160）
 * 都已補上，T164 起不得再有「待補」。
 *
 * `sc015` 取自 spec SC-015 原文列舉的項目；FR-058 另列、SC-015 以「每個展示區塊」
 * 涵蓋的區塊（出生資料摘要、日主與通根、命盤總覽、接著看）另立列。
 */
export type Sc015Item =
  | '表單'
  | '四柱表'
  | '五行分佈'
  | '十神計數'
  | '關係'
  | '神煞與自坐旗標'
  | '格局與候選'
  | '大運 10 步與選擇'
  | '流年檢視'
  | '部分命盤'
  | '候選命盤'
  | '每個邊界旗標與限制說明'
  | '版本摘要'
  | '兩種年界說明與採用年柱'
  | '傳統文化提示'
  | '輔助干支'
  | '出生地'
  | '真太陽時對照'
  | '進階資料'
  | '摘要卡'
  | '收合與全部展開'
  | '旺相休囚死與司令'
  | '大運的十個流年與小運'
  | '17 個錯誤碼的錯誤顯示'
  | '其他展示區塊與互動';

export interface RequirementRow {
  /** 穩定識別碼。 */
  readonly id: string;
  readonly sc015: Sc015Item;
  /** 區塊或互動的說明（含需求出處）。 */
  readonly item: string;
  /** 相對於 `frontend/` 的測試檔路徑。 */
  readonly tests: readonly string[];
  readonly status: '已涵蓋' | '待補';
  /** 待補列由哪個 User Story 補上。 */
  readonly pendingStory?: 'US5' | 'US7';
}

export const REQUIREMENTS_MAP: readonly RequirementRow[] = [
  {
    id: 'form',
    sc015: '表單',
    item: '出生資料表單：生日直接打字，出生時間用一個選單，選填的幾點幾分收在同一組的一行，收合時標題旁寫已填的時刻（FR-056、FR-057、FR-076；US4 #5、#6；US9 #1、#4、#8、#11、#12）',
    tests: [
      'tests/component/BirthForm.spec.ts',
      'tests/component/birthDate.spec.ts',
      'tests/component/birthTime.spec.ts',
    ],
    status: '已涵蓋',
  },
  {
    id: 'pillars',
    sc015: '四柱表',
    item: '四柱表：只列四柱，沒有開關；天干、地支、五行、十神、藏干與十神，以及收合的長生、自坐、納音、落空亡、柱空亡、神煞（FR-058、FR-074、FR-080、FR-085、FR-086；US4 #1、#12；US10 #4）',
    tests: ['tests/component/PillarsTable.spec.ts'],
    status: '已涵蓋',
  },
  {
    id: 'day-master-support',
    sc015: '其他展示區塊與互動',
    item: '日主有哪些支撐，四項與缺柱、無法判定、候選、名詞說明（FR-094、FR-088；US10 #13～#15；SC-036）',
    tests: [
      'tests/component/DayMasterSupport.spec.ts',
      'tests/component/ChartView.spec.ts',
      'tests/component/CandidateCharts.spec.ts',
      'tests/component/labels.spec.ts',
    ],
    status: '已涵蓋',
  },
  {
    id: 'current-luck',
    sc015: '大運 10 步與選擇',
    item: '四柱下方的當步大運與流年：位置與標題、跟著選擇而變、沒有單一干支或無法判定時的寫法、整段無法判定時不出現（FR-062、FR-074、FR-090；US4 #2；US9 #6）；寬度、文字放大與並列對齊由 E2E `responsive.spec.ts` 檢查（US5 #10）',
    tests: [
      'tests/component/CurrentLuck.spec.ts',
      'tests/component/LiunianViewer.spec.ts',
      'tests/component/CandidateCharts.spec.ts',
      'tests/component/ChartView.spec.ts',
    ],
    status: '已涵蓋',
  },
  {
    id: 'pillar-marks',
    sc015: '四柱表',
    item: '大字與五行文字同色；當步大運與流年的陰陽五行與標題的年份；造別的年干陰陽（FR-090；US4 #13）',
    tests: [
      'tests/component/PillarsTable.spec.ts',
      'tests/component/CurrentLuck.spec.ts',
      'tests/component/labels.spec.ts',
      'tests/component/BirthSummary.spec.ts',
      'tests/component/ChartView.spec.ts',
    ],
    status: '已涵蓋',
  },
  {
    id: 'five-elements',
    sc015: '五行分佈',
    item: '五行分佈，標「量化輔助」（FR-015、FR-058）',
    tests: ['tests/component/FiveElementDistribution.spec.ts'],
    status: '已涵蓋',
  },
  {
    id: 'ten-gods',
    sc015: '十神計數',
    item: '十神計數，加權與不加權分欄（FR-058）',
    tests: ['tests/component/TenGodCounts.spec.ts'],
    status: '已涵蓋',
  },
  {
    id: 'relations',
    sc015: '關係',
    item: '干支關係與原局伏吟（FR-058）',
    tests: ['tests/component/RelationsList.spec.ts'],
    status: '已涵蓋',
  },
  {
    id: 'shensha',
    sc015: '神煞與自坐旗標',
    item: '神煞、來源組、日上見、口徑註記、落在本柱、常用的與其他的兩組（頁面不寫「擴充」「核心集」；其他的含第十九輪十項與第二十四輪的災煞與童子煞）（FR-058、FR-065、FR-086、FR-087、FR-093；US4 #11；US7 #3）',
    tests: [
      'tests/component/ShenshaList.spec.ts',
      'tests/component/PillarsTable.spec.ts',
      'tests/component/VersionSummary.spec.ts',
      'tests/component/ChartView.spec.ts',
    ],
    status: '已涵蓋',
  },
  {
    id: 'shensha-notes',
    sc015: '神煞與自坐旗標',
    item: '四柱表下方點開才顯示的神煞說明：每項一行、固定文字、不受「全部展開」控制（FR-059、FR-065、FR-074、FR-092；US4 #16、#17）；鍵盤、寬度與文字放大由 E2E `flows.spec.ts` 檢查（US4 #18）',
    tests: [
      'tests/component/ShenshaNotes.spec.ts',
      'tests/component/shenshaNotesText.spec.ts',
      'tests/component/PillarsTable.spec.ts',
    ],
    status: '已涵蓋',
  },
  {
    id: 'term-guides',
    sc015: '其他展示區塊與互動',
    item: '名詞說明與固定說明，干支關係的說明涵蓋沖、刑、害、破（FR-074、FR-088；US4 #14；US10 #10）',
    tests: [
      'tests/component/ChartView.spec.ts',
      'tests/component/PillarsTable.spec.ts',
      'tests/component/RelationsList.spec.ts',
    ],
    status: '已涵蓋',
  },
  {
    id: 'geju',
    sc015: '格局與候選',
    item: '格局名稱與候選、同分候選、未定主從各筆標籤、從格與化氣閘門狀態與證據值（FR-058、FR-059）',
    tests: [
      'tests/component/GejuPanel.spec.ts',
      'tests/component/CongEvaluation.spec.ts',
      'tests/component/HuaqiEvaluation.spec.ts',
    ],
    status: '已涵蓋',
  },
  {
    id: 'element-ten-god-gate-marks',
    sc015: '其他展示區塊與互動',
    item: '五行分佈的日主標示與固定說明、沒有出現的十神淡化、十神透藏狀態的通根、從格與化氣的閘門名稱（FR-091；US4 #14）',
    tests: [
      'tests/component/FiveElementDistribution.spec.ts',
      'tests/component/TenGodCounts.spec.ts',
      'tests/component/CongEvaluation.spec.ts',
      'tests/component/HuaqiEvaluation.spec.ts',
    ],
    status: '已涵蓋',
  },
  {
    id: 'dayun-choice',
    sc015: '大運 10 步與選擇',
    item: '大運 10 步、童限列、起運標籤、交運日期；選擇大運不發請求（FR-062；US4 #2；US9 #6）',
    tests: [
      'tests/component/DayunTimeline.spec.ts',
      'tests/component/LiunianViewer.spec.ts',
      'tests/component/CurrentLuck.spec.ts',
      'tests/component/stores.spec.ts',
    ],
    status: '已涵蓋',
  },
  {
    id: 'liunian',
    sc015: '流年檢視',
    item: '流年檢視：干支、十神、所屬大運分段、事件、天剋地沖分兩向、原局事件另列（FR-062；US4 #3）',
    tests: ['tests/component/LiunianViewer.spec.ts'],
    status: '已涵蓋',
  },
  {
    id: 'luck-events',
    sc015: '大運 10 步與選擇',
    item: '選定的大運與原局的事件、大運與流年事件的寫法、流年明細的年份說明（FR-089；US4 #2；US10 #12）',
    tests: [
      'tests/component/eventText.spec.ts',
      'tests/component/DayunTimeline.spec.ts',
      'tests/component/LiunianViewer.spec.ts',
      'tests/component/CandidateCharts.spec.ts',
    ],
    status: '已涵蓋',
  },
  {
    id: 'liunian-undetermined',
    sc015: '流年檢視',
    item: '流年歸屬未定段、換運前後的條件事件與不變的原局事件（FR-062；US5 #1）',
    tests: ['tests/component/LiunianViewer.spec.ts', 'tests/component/Undetermined.spec.ts'],
    status: '已涵蓋',
  },
  {
    id: 'partial',
    sc015: '部分命盤',
    item: '部分命盤：每個不可判定欄位顯示「無法判定」與原因，並有部分判定說明（FR-060；US5 #7）',
    tests: [
      'tests/component/PartialNotice.spec.ts',
      'tests/component/Undetermined.spec.ts',
      'tests/component/DayunTimeline.spec.ts',
      'tests/component/LiunianViewer.spec.ts',
      'tests/component/BirthSummary.spec.ts',
    ],
    status: '已涵蓋',
  },
  {
    id: 'candidates',
    sc015: '候選命盤',
    item: '候選命盤並列、各自標明分歧條件與交接時刻，不預選、不合併；並列時四柱表逐列同高、同名區塊上緣對齊，由 E2E `responsive.spec.ts` 檢查（FR-060；US5 #8、#10）',
    tests: [
      'tests/component/CandidateCharts.spec.ts',
      'tests/component/PartialNotice.spec.ts',
      'tests/component/Undetermined.spec.ts',
    ],
    status: '已涵蓋',
  },
  {
    id: 'boundary-notices',
    sc015: '每個邊界旗標與限制說明',
    item: '邊界旗標與限制說明以繁中呈現並列出受影響欄位（46 項 pointer）（FR-061）',
    tests: ['tests/component/BoundaryNotices.spec.ts', 'tests/component/labels.spec.ts'],
    status: '已涵蓋',
  },
  {
    id: 'version-summary',
    sc015: '版本摘要',
    item: '版本摘要：素材版本、八字與曆法規則版本、採用設定（FR-061）',
    tests: ['tests/component/VersionSummary.spec.ts'],
    status: '已涵蓋',
  },
  {
    id: 'year-boundary',
    sc015: '兩種年界說明與採用年柱',
    item: '兩種年柱與本盤採用者、紫微斗數年界說明、月柱以十二節換月（FR-061；US7 #9）',
    tests: ['tests/component/YearBoundaryNote.spec.ts'],
    status: '已涵蓋',
  },
  {
    id: 'cultural-notice',
    sc015: '傳統文化提示',
    item: '傳統文化提示固定顯示、不可關閉（FR-064）',
    tests: ['tests/component/CulturalNotice.spec.ts', 'tests/component/labels.spec.ts'],
    status: '已涵蓋',
  },
  {
    id: 'auxiliary-pillars',
    sc015: '輔助干支',
    item: '胎元、胎息、命宮、身宮（今法、古法並列）、接近中氣與時段內有中氣（FR-073、FR-075；US8 #4～#6）',
    tests: ['tests/component/AuxiliaryPillars.spec.ts'],
    status: '已涵蓋',
  },
  {
    id: 'place',
    sc015: '出生地',
    item: '出生地清單：22 縣市、舊縣名與「臺」字；帶入時區與經度（FR-056；US9 #2、#5）',
    tests: ['tests/component/PlacePicker.spec.ts', 'tests/component/places.spec.ts'],
    status: '已涵蓋',
  },
  {
    id: 'true-solar-comparison',
    sc015: '真太陽時對照',
    item: '真太陽時會改變任何一柱時的對照與切換（FR-073；US9 #3）',
    tests: ['tests/component/TrueSolarComparison.spec.ts'],
    status: '已涵蓋',
  },
  {
    id: 'advanced-data',
    sc015: '進階資料',
    item: '進階資料預設收合；部分、候選與會改變結果的提示不收合（FR-074；US9 #7）',
    tests: ['tests/component/ChartView.spec.ts', 'tests/component/CandidateCharts.spec.ts'],
    status: '已涵蓋',
  },
  {
    id: 'digest',
    sc015: '摘要卡',
    item: '摘要卡五項與名詞說明：日主、生肖、星座、目前大運、今年流年（FR-078、FR-079；US10 #3、#6、#8）',
    tests: ['tests/component/ChartDigest.spec.ts'],
    status: '已涵蓋',
  },
  {
    id: 'folds',
    sc015: '收合與全部展開',
    item: '區塊次序與初始狀態、全部展開與收起、標題列的未定提示、改設定時維持開合（FR-074；US10 #8、#10）',
    tests: ['tests/component/ChartView.spec.ts', 'tests/component/stores.spec.ts'],
    status: '已涵蓋',
  },
  {
    id: 'month-state',
    sc015: '旺相休囚死與司令',
    item: '五行在出生月份的狀態，司令的天干、日數與目前的段（FR-080、FR-081；US10 #4、#6）',
    tests: [
      'tests/component/FiveElementDistribution.spec.ts',
      'tests/component/MonthCommander.spec.ts',
    ],
    status: '已涵蓋',
  },
  {
    id: 'luck-years',
    sc015: '大運的十個流年與小運',
    item: '每一步的十個流年、童限各年與小運、小運無法判定（FR-082、FR-083；US10 #1、#7、#11）',
    tests: ['tests/component/LuckYears.spec.ts', 'tests/component/LiunianViewer.spec.ts'],
    status: '已涵蓋',
  },
  {
    id: 'errors',
    sc015: '17 個錯誤碼的錯誤顯示',
    item: '17 個錯誤碼（含 CAL_RATE_LIMITED）的說明、修正方式與對應欄位，不回顯輸入（FR-066；US4 #7）',
    tests: ['tests/component/ErrorPanel.spec.ts', 'tests/component/labels.spec.ts'],
    status: '已涵蓋',
  },
  {
    id: 'birth-summary',
    sc015: '其他展示區塊與互動',
    item: '出生資料摘要（FR-058）',
    tests: ['tests/component/BirthSummary.spec.ts'],
    status: '已涵蓋',
  },
  {
    id: 'day-master-roots',
    sc015: '其他展示區塊與互動',
    item: '日主與通根（FR-058）',
    tests: ['tests/component/DayMasterRoots.spec.ts'],
    status: '已涵蓋',
  },
  {
    id: 'chart-view',
    sc015: '其他展示區塊與互動',
    item: '命盤總覽、aria-live 宣告、無判斷層內容；只放大文字時資料格不切字，由 E2E `responsive.spec.ts` 檢查（FR-058、FR-059、FR-067；US4 #4、#15）',
    tests: ['tests/component/ChartView.spec.ts'],
    status: '已涵蓋',
  },
  {
    id: 'next-modules',
    sc015: '其他展示區塊與互動',
    item: '「接著看」：紫微斗數、元辰宮標「尚未開放」且不可點（FR-058）',
    tests: ['tests/component/NextModulesNav.spec.ts'],
    status: '已涵蓋',
  },
  {
    id: 'request-latest-only',
    sc015: '其他展示區塊與互動',
    item: '只採用最後一次請求、請求只送往命盤端點、只存在記憶體（FR-063、FR-069）',
    tests: ['tests/component/client.spec.ts', 'tests/component/stores.spec.ts'],
    status: '已涵蓋',
  },
  {
    id: 'settings-switch',
    sc015: '其他展示區塊與互動',
    item: '對照選項四題與流派細項，裡面沒有時間欄位；切換設定整盤重算、請求期間依舊設定（FR-056、FR-063、FR-077；US7 #10；US9 #9～#11）',
    tests: [
      'tests/component/ComparisonOptions.spec.ts',
      'tests/component/ExpertSettings.spec.ts',
      'tests/component/SettingsSwitch.spec.ts',
    ],
    status: '已涵蓋',
  },
];
