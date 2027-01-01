# Contract：部分命盤與候選命盤的頁面約定（002-bazi-chart，US5）

**Feature**: `002-bazi-chart` | **Date**: 2026-12-23 | **FR**: FR-037、FR-038、FR-055、FR-058～FR-062、FR-067、FR-068 | **Data Model**: [../data-model.md](../data-model.md) | **HTTP**: [openapi.json](./openapi.json)

本文件把 US5 #1～#3、#6～#8 與 2026-12-22 裁決落成具體的文案、元件介面、測試錨點與版面，由 T146～T149 共用。與 `spec.md`、`data-model.md` 不一致時，以後兩者為準。

前端只查表、排版、依後端清單顯示（FR-055），不由柱推算任何干支、十神或事件。

## 0. 名詞

- **清單**：該張命盤的 `undetermined_fields`（`path`、`reason`、`upstream_code`）。
- **缺少的柱**：由 `partial_basis` 對照，`WITHOUT_YEAR_PILLAR` 為年柱、`WITHOUT_DAY_MASTER` 為日柱、`WITHOUT_HOUR_PILLAR` 為時柱；固定依年、日、時的次序，以頓號連接，例如「日柱、時柱」。
- **上游標籤**：`LIMITATION_LABELS[upstream_code]`，例如「時辰不詳」「只知時辰」「夏令時間使日期不唯一」。
- **原因標籤**：`UNDETERMINED_REASON_LABELS[reason]`。
- 命盤上不出現英文代碼或 JSON Pointer。`data-*` 屬性不算畫面文字；版本摘要列出的設定與版本代碼不在此限。

## 1. `Undetermined.vue`：無法判定

```ts
export interface UndeterminedProps {
  /** 所屬命盤的 `undetermined_fields`。 */
  fields: readonly UndeterminedField[];
  /** 這個欄位的 JSON Pointer（相對於所屬 BaziChart）。 */
  path: string;
  /** 欄位名稱；有值時接在「無法判定」前面，例如「日主」→「日主無法判定」。 */
  subject?: string;
  /** 獨立成段的寫法，用在整個區塊都無法判定時。 */
  block?: boolean;
}
```

- 根元素帶 `data-undetermined="<path>"`。
- 查找次序：路徑完全相同 → 最近的祖先 → 第一個子孫（一行文字涵蓋多筆時，例如 `/pillars/year/hidden_stems`）。以 `/` 分段比對，`/liunian/1` 不得比對到 `/liunian/11`。
- 一般寫法：`{subject}無法判定（{上游標籤}）`；`upstream_code` 為 null 時改用原因標籤。
- `block` 寫法：`{subject}無法判定`，另起一行 `原因：{原因標籤}（{上游標籤}）`；沒有上游時為 `原因：{原因標籤}`。
- 清單查不到時只寫 `{subject}無法判定`，不編造原因。

## 2. `PartialNotice.vue`：部分判定說明

```ts
export interface PartialNoticeProps {
  partialBasis: readonly PartialBasis[];
  undeterminedFields: readonly UndeterminedField[];
}
```

- 只看 `partialBasis`，空陣列時不渲染；不看 `is_partial`（等級 B 四柱齊全時 `is_partial` 為真，但沒有缺柱）。
- 根元素 `role="note"`、`aria-label="部分判定說明"`、`data-testid="partial-notice"`，是每張命盤的第一個區塊，在「四柱」之前。
- 依 `partialBasis` 次序，每個代碼一項：標題 `PARTIAL_BASIS_LABELS[code]`；說明以 `Undetermined` 寫出該柱，後接 `PARTIAL_BASIS_DESCRIPTIONS[code]`：

  | 代碼 | 說明 |
  |---|---|
  | `WITHOUT_HOUR_PILLAR` | 依賴時柱的欄位也一併無法判定；沒有假設任何時辰。 |
  | `WITHOUT_DAY_MASTER` | 依賴日主的十神、長生、通根與格局也一併無法判定。 |
  | `WITHOUT_YEAR_PILLAR` | 大運方向要看年干，所以大運與流年也一併無法判定。 |

- 只知時辰而時柱的原因是 `HOUR_AMBIGUOUS_UNDER_DST` 時，`WITHOUT_HOUR_PILLAR` 的說明後加一句：「知道幾點幾分的話，在「出生時間」填好，就能確定。」其他原因不加（第十七輪，QA-013；文字第二十輪改）。
- 末行：「其他內容只依已知的柱計算。標示「無法判定」的欄位都附上原因。」

## 3. `BasisNote.vue`：只依已知的柱判定

- `partial_basis` 為空時不渲染；否則顯示「僅依已知的柱判定，未含{缺少的柱}。」，`data-testid="basis-note"`。
- 位置（該區塊整個為 null 時不出現，改用 §1 的 `block` 寫法）：
  - 日主與通根、十神計數、十神透藏狀態、五行分佈、神煞：標題下各一則。
  - 干支關係與伏吟：`[data-relations-general]`、`[data-relations-fuyin]` 各一則。
  - 格局：月令格局（`data-testid="month-order"`）一則；有雜氣格候選時該區塊（`data-testid="zaqi"`）一則；從格判定標題下一則。
  - 日主有哪些支撐：四項之前一則（第二十六輪）。
  - 流年：與原局的事件（`liunian-natal-events`）一則。
  - 大運：該步與原局的事件（`dayun-step-events`）一則（第二十輪）。
- 缺柱時，「沒有」類文案改成不會讀成確定沒有的寫法；四柱齊全時沿用原文案：

  | 四柱齊全 | 缺柱 |
  |---|---|
  | 無通根 | 已知的柱沒有通根 |
  | 沒有（日主的四項支撐，第二十六輪） | 已知的柱裡沒有 |
  | 無一般干支關係 | 已知的柱沒有一般干支關係 |
  | 無伏吟 | 已知的柱沒有伏吟 |
  | 無常用的神煞／無其他神煞（第二十五輪改字） | 已知的柱沒有常用的神煞／已知的柱沒有其他神煞 |
  | 無落在本柱的神煞 | 已知的柱沒有落在本柱的神煞 |
  | 沒有與原局的事件。（流年） | 已知的柱沒有與這一年的事件。 |
  | 沒有與原局的事件。（大運，第二十輪） | 已知的柱沒有與這一步大運的事件。 |
  | 沒有化氣判定。 | 已知的天干沒有化氣判定。（另見 §4.3） |

- 「十神計數」「十神透藏狀態」兩張表裡的「沒有出現」「虛浮」「藏而不透」「無」不改寫：整張表都只依已知的柱，由標題下的註記說明（第二十輪，CODE20-001）。

## 4. 各區塊

### 4.1 四柱表

- 整柱為 null：從「十神」列起合併成一格，涵蓋全部資料列；格內一個 `Undetermined`（`/pillars/{pos}`）。
- 柱存在而欄位為 null：十神、長生各一個 `Undetermined`（`/pillars/{pos}/stem_ten_god`、`/pillars/{pos}/growth_stage`）；藏干照列天干與權重，格尾一個 `Undetermined`（`/pillars/{pos}/hidden_stems`、`subject="十神"`）。
- 落空亡列（第十九輪前稱「空亡」）：`in_void.day_xun`、`in_void.year_xun` 為 null 時寫「日旬無法判定（…）」「年旬無法判定（…）」，可與已判定的「日旬空亡」「年旬空亡」並存；兩者都已判定且都不落空才寫「—」。
- 表下的空亡：
  - 旬為 null：「日旬空亡：無法判定（…）」（`/void/day_xun`、`/void/year_xun`）。
  - 清單列有 `/void/{day|year}_xun/hit_positions`：「午、未（落空：月柱）」或「申、酉（已知的柱未落空）」，後接 `Undetermined`（該路徑、`subject="{缺少的柱}是否落空"`）。
  - 「四柱未落空」只在四柱齊全時出現。

### 4.2 整個區塊為 null

標題照常顯示，內容用 §1 的 `block` 寫法。`subject`：日主（`/day_master`）、十神計數（`/ten_god_counts`）、格局名稱與候選（`/geju`）、大運（`/dayun`）、流年（`/liunian`）。通根（`/day_master_roots`）與日主同一區塊，用一般寫法。

### 4.3 格局

- **標籤是上限**：該筆 `is_partial` 為真時寫「最高只到{標籤}（未含{缺少的柱}）」，例如「最高只到假從候選（未含時柱）」；從格「不入從」、化氣「合而不化」照寫。不看 `label_ceiling_applied`（data-model §2.18）。
- 閘門、印比合化條件、配對等級為 `undeterminable` 時，各自附 `Undetermined`：`/geju/{cong|huaqi}_evaluations/{i}/gates/{key}`、`/geju/cong_evaluations/{i}/evidence_values/yinbi_validations/{v}/conditions/{c}`、`…/pairing_grade`。`i`、`v`、`c` 是後端清單的索引。
- `is_yin_stem_following_trend` 為 null 時，閘門之後加一行「陰干從勢無法判定（…）」；不是 null 時不顯示。
- 清單列有 `/geju/huaqi_evaluations`：寫「時干不明，時干的化氣無法判定（…）」（缺年柱時為年干）。化氣清單為空時，後接「已知的天干沒有化氣判定。」；不為空時接在各筆之後。

### 4.4 大運

- 天干十神為 null：`/dayun/steps/{i}/stem_ten_god`；藏干照列天干，後接 `/dayun/steps/{i}/hidden_stems`（`subject="十神"`）。`i` 從 0 起。童限列的「—」是不適用，不改。
- 不確定的上下界用「～」，起訖用「至」：
  - 起運「6 歲 0 個月 20 天～6 歲 4 個月 20 天起運」；首步交運「2002-07-09 01:00～2002-11-07 00:00」。
  - 實歲、虛歲、年份欄：起或訖不唯一時分「起 …」「迄 …」兩行；都唯一時維持單行。
  - 整歲簡法有值時另列一格，虛歲不唯一時寫「7～8 歲」（US5 #9）。
  - 每個日期時間與每個年齡不在中間斷行；格子放不下時例外，見 §6（第二十一輪）。
- 首步交運不唯一時，表格前說明（`data-testid="dayun-range-note"`）：「出生時間只知範圍，起運與交運只列最早與最晚；實際時刻落在兩者之間。」

### 4.5 流年

- 天干、藏干十神為 null：`/liunian/{i}/stem_ten_god`、`/liunian/{i}/hidden_stem_ten_gods`（`subject="十神"`）。
- 每段 `data-testid="liunian-segment"`，帶 `data-status="determined|undetermined"`。
- 未定段另帶 `data-undetermined="/liunian/{i}/segments/{j}"`，依序為：
  - 起訖時刻、「歸屬未定」、「原因：{原因標籤}（{上游標籤}）」。每個時刻不在中間斷行；只放大文字而放不下時例外，見 §6（第二十一輪）。
  - 「會隨{時刻}改變的，是所屬大運與大運事件；與原局的事件不變。」
  - 兩種可能各一塊（`data-testid="segment-option"`、`data-condition="not_yet_changed|already_changed"`），中間寫「或」；各寫條件、「所屬大運：…」、「大運事件：」與事件清單（沒有時寫「沒有」）。兩塊外觀相同，不標示哪個較可能。

  | 未定的界 | `{時刻}` | 條件 |
  |---|---|---|
  | 第 1～10 步交運 | 實際交運時刻 | 若尚未交運／若已交運 |
  | 第 10 步結束（不算換運，FR-034） | 第 10 步大運的實際結束時刻 | 若第 10 步大運尚未結束／若第 10 步大運已結束 |

- 選定的年份不在這張命盤的範圍內：選單顯示停用的「請選擇流年」，並寫（`data-testid="liunian-out-of-range"`）「{年} 年不在這張命盤的流年範圍（{首年}～{末年} 年）內，請另選一年。」不自動改年份。

### 4.6 出生資料摘要

- 可能時段：以後端的 `moment.utc_offset` 把 UTC 時刻改寫成同一瞬間的出生地記法，例如「1996-06-18 00:00 ～ 1996-06-19 00:00」，並標出偏移。這只是改寫記法：不查時區資料、不判斷日期、不受裝置時區影響。偏移可能帶秒（`+08:05:43`）或為負；時刻只顯示到分，捨去秒。
  - `moment.utc_offset` 只代表時段起點（001 data-model §2.3），所以等級 C、D 的終點不用它換算：這兩級的時段依定義就是整個民用日，直接寫起點日期的次日 00:00（2026-12-23，CODE-001）。例：紐約 2024-03-10 寫「2024-03-10 00:00 ～ 2024-03-11 00:00」，不寫「～ 23:00」。
  - 等級 B 的終點以後端的 `window_end_utc_offset` 改寫（專案負責人 2026-12-23 核准增補，CODE-001）。例：紐約 2024-11-03 丑時寫「2024-11-03 01:00 ～ 2024-11-03 03:00」。時辰的後段被撥快跳過時，終點寫實際存在的最後一分鐘之後：紐約 2024-03-10 丑時寫「～ 2024-03-10 02:00」。
  - `window_end_utc_offset` 與 `moment.utc_offset` 不同時（等級 B、C、D），表示時段內時鐘有調整，在偏移之後加一行「當日時鐘有調整，偏移為時段開始時」。
- 時辰、農曆、節氣區間為 null：「無法判定（{上游標籤}）」。原因取 `calendar.limitations` 中 `affected_fields` 含該欄位的那一筆，略過 `LATE_ZI_ADVANCE_POSSIBLE`（它不會讓欄位變成 null）。

## 5. `CandidateCharts.vue`：候選命盤

```ts
export interface CandidateChartsProps {
  candidates: readonly ChartCandidate[];
  calendar: CalendarResult;
}
```

- 根元素 `<section data-testid="candidates" aria-labelledby="candidates-title">`，標題（`h2`）「兩張候選命盤」，說明三句：
  - 「出生的可能時段跨過「{節}」交接時刻（{時刻}），交接前後的月柱不同，所以並列兩張完整的命盤。」
  - 「頁面不預先選定任何一張；知道更準的出生時間後重新排盤，就能確定。」
  - 「兩張命盤顯示同一個流年，改一張會同時套用到另一張，方便對照；大運各自選擇，因為兩張的起運時間可能不同。」
- `{時刻}`：照寫後端的 `transition.clock_local`（只到分）與 `transition.utc_offset`，例如「2024-02-04 16:27（UTC+08:00）」。兩者是交接當下出生地的鐘錶時刻與偏移（專案負責人 2026-12-23 核准增補，CODE-001）；不用 `moment.utc_offset` 換算，當日時鐘有調整時它可能差一小時。例：紐約 1993-04-04 的清明是「1993-04-04 14:37（UTC-04:00）」。
- 頁內連結兩個，指向 `#before-candidate-title`、`#after-candidate-title`，文字「交接前：癸卯年 乙丑月」「交接後：甲辰年 丙寅月」；年柱為 null 時寫「年柱無法判定」。
- 每張一個 `<article data-testid="candidate-chart" data-condition="before_transition|after_transition">`，依後端次序：
  - 標題（`h2`，與各區塊同層）「交接前」「交接後」；左右並列時不重複顯示（§6）。
  - 條件「若出生在{節}交接之前」「若出生在{節}交接當時或之後」。
  - 「{節}交接時刻：{時刻}」（`data-testid="candidate-transition"`，時刻用 `<time datetime="{instant_utc}">`）與年月柱。
  - 這張命盤的全部區塊，內容與次序同單張命盤，含自己的 `PartialNotice` 與邊界旗標。
- 不預選、不合併：沒有選擇命盤的控制項、分頁、收合，也沒有「建議」「較可能」「推薦」等字樣；兩張的外觀與標記相同。
- 出生資料摘要、傳統文化提示、版本摘要各一次。限制說明由兩張共用，在兩張之後另成一個區塊「限制說明（兩張命盤共用）」。
- 編號不重複：候選命盤的 `id`、`name` 加前綴 `before-`、`after-`；單張命盤不加。區塊、可捲動表格與註記的可及名稱都帶「交接前」或「交接後」，例如 `aria-labelledby="before-candidate-title before-pillars-title"`。
- 選定的流年是全頁共用，大運每張各自選擇（research R-25），都是顯示偏好（data-model §2.29），切換不送出請求。
- 預選年份只做一次：已選年份在任一張的範圍內就沿用；否則用裝置的當年（在任一張的範圍內時）；再否則用第一張的第一年。
- 排盤完成的 `aria-live` 宣告為「已排出兩張候選命盤。」；單張命盤維持「命盤已更新。」

## 6. 版面

- 沿用水墨 token（`src/styles/tokens.css`、`ink.css`），不新增顏色、字型或依賴。
- 候選命盤以候選區塊自身的寬度決定排列：足夠時左右並列，不足時先「交接前」整張、再「交接後」整張。1280 px 視窗並列，360 px 依序排列。
- 並列時兩張的同名區塊上緣對齊，方便逐區對照；四柱表中兩張都有的列也一樣高，矮的那一列在文字下方留白，內容變矮時跟著變矮（第二十一輪，plan OD-35）。只有一張展開細項時，只對齊兩張都有的列；依序排列時各列維持自己的高度。視窗夠寬時，候選命盤的頁面內容放寬到 1640 px，讓每欄不擠；重新排盤的請求進行中沿用上一次結果的寬度，頁面不左右跳動。其他狀態維持原本的寬度。
- 捲動時看得出是哪一張：
  - 並列時頁內連結列固定在頂端，各在自己那一欄上方，並以標題的樣子呈現（手寫體「交接前」、年月柱、金線）。同樣的字不顯示第二次：`h2` 只留給輔助技術與連結定位。
  - 依序排列時，固定的是正在看的那一張的標題。
  - 固定列不得遮住鍵盤焦點與連結到的標題（以 `scroll-margin-top` 讓開）；未捲動時也不得蓋到下方卡片的邊框。
- 窄容器（含 360 px 視窗與並列的半欄）的四柱表不需水平捲動就能看到全部四柱。大運表在 1280 px 視窗的單張命盤（含完整命盤）不需捲動就能看到「交運」欄；窄容器可在表格自身的容器內捲動。
- 五行分佈各列長條的滿格寬度相同，長短才能互相比較。
- 斷行：完整、部分與候選命盤用同一套規則。說明句在標點處換行；詞、日期時間與一筆數值（例如「土 2.1」）不拆開；末行不留單字。例外：一整行（資料格則是整格）放不下一個日期時間、年齡或設定名稱時，才在裡面換行，例如使用者只放大文字，或系統把字畫得比較寬；日期時間斷在日期與時刻之間，連日期都放不下時才從日期中間斷開。`MUST NOT` 切掉、超出格子，或讓整頁水平捲動（第二十一輪，plan OD-36）。尚未處理的有兩處（驗證報告 §17.5）：「真太陽時」一格把時刻、總校正與經度寫成一段，日期時間仍可能拆開；23 點後出生時，「判定日／有效日」的註記仍可能從日期中間斷開。
- 缺柱的合併格以「留白」呈現（淡斜紋、直排字）。文字底下用不透明底色，對比至少 4.5:1，並讓自動檢查量得到。
- 流年未定段是一張有邊框的卡片，兩種可能左右並列，窄時上下排列。
