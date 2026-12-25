# code 審查報告：002-bazi-chart 第二十輪

## 1. 審查資訊

| 項目 | 內容 |
|---|---|
| 角色 | code |
| 審查 agent | Claude Code（claude-opus-5-6），未參與撰寫；qa 角色由另一個 agent 執行，沒有互相協調 |
| skill 版本 | sdd-review 1.0.1 |
| 專案設定檔 | 無，暫用設定見下 |
| 日期 | 2026-12-26 |
| Feature | `specs/002-bazi-chart` |
| Commit | `e664aa170de11e4262117d097232478306a5a65b`；未提交變更：無（本報告除外） |
| 比較基準 | `216e27391d78390cc313ee78836a878ee9d3f12a`（origin/main）；8 個 commit、113 個檔案，+4070／−625 |
| 涵蓋 task | T311～T330 |
| 不在範圍 | 沒有啟動瀏覽器，也沒有執行 E2E，所以實際顏色、360 px 換行、鍵盤操作沒有實測；全套後端測試、`perf`、`exhaustive` 沒有重跑；E2E 的 Red 紀錄沒有重現；NVDA、Firefox、Safari、實體手機；素材所引古籍的原文；T331～T334（尚未完成） |
| 上一輪報告 | 無（第二十輪首次實作審查）。形成結論之後才讀第二十輪的兩份設計審查與第十九輪的兩份 code 報告 |

暫用設定：Spec Kit 專案；依據是憲法 v2.0.1、`AGENTS.md` 與八字素材 2.7.1；檢查清單用 python-fastapi 與 vue-typescript（沒有 LLM 變更）；不使用 8000、4173 埠；報告位置與檔名依委託。

## 2. 審查摘要

後端只改一個判斷式與兩個版本號，與 FR-014、素材 §7.2 相符，和第十五輪基準的比對仍抓得到其他欄位的變動。頁面的固定文字、干支對照、閘門名稱與事件寫法，都用另外寫的程式和契約、真實後端的回應核對，沒有差異。表單的展開、焦點、沒填完、清空與收合時送出都符合契約。既有斷言的修改都有 spec 依據，沒有變弱；元件與後端測試的 Red 紀錄也重現得出來。

沒有發現 P0、P1、P2。三項 P3 是用字與測試檔的整理，不影響合併。

**結論：PASS**

| P0 | P1 | P2 | P3 | 待確認 |
|---|---|---|---|---|
| 0 | 0 | 0 | 3 | 0 |

## 3. 問題清單

### CODE20-001 [P3] 缺柱時，通根欄仍寫「無」，和同一頁其他「沒有」的寫法不一致

- **證據等級**：已重現（合成案例，真實後端的回應掛載在元件測試環境）
- **類型**：建議（兩份契約沒有對齊）
- **位置**：`frontend/src/components/bazi/TenGodStatusTable.vue:89`；`specs/002-bazi-chart/contracts/ui-content.md:311`；`specs/002-bazi-chart/contracts/ui-partial-candidates.md:69-80`
- **對應規範**：FR-091（`spec.md:972`）、FR-037；`ui-partial-candidates.md` §3
- **描述**：
  - `ui-partial-candidates.md` §3 規定，缺柱時「沒有」類文案要改成不會讀成確定沒有的寫法，例如「無通根」改為「已知的柱沒有通根」。本輪替大運事件補了一列，沒有提到新增的通根欄。
  - FR-091 與 `ui-content.md` §10 只寫「無」，沒有分缺柱的情形。程式照 FR-091 實作，所以不是實作錯誤。
- **發生條件**：缺柱，而某個十神有出現，但在已知的柱裡沒有根。例：2010-03-21、時辰不詳、台北、男（庚寅 己卯 庚午）。
- **實際影響**：同一件事有兩種說法。「日主與通根」寫「已知的柱沒有通根」，「十神透藏狀態」的比肩寫「無」。補上時柱後，十二個時辰中有五個（丑、巳、申、酉、戌）會讓比肩有根，所以「無」不是確定的結果。區塊開頭已有「僅依已知的柱判定，未含時柱。」，影響小，因此列為 P3。
- **證據**：

  ```text
  日主與通根　　…日主庚（陽金）…已知的柱沒有通根
  十神透藏狀態　僅依已知的柱判定，未含時柱。
  　比肩｜透干（年柱）・虛浮｜無
  ```

  US5 #1 的 1996-06-18（丙子 甲午 丙戌）也一樣：偏印寫「無」，寅、卯、辰、未、亥五個時辰會有根。
- **改善方向**：先由專案負責人決定。要改，就在 `ui-content.md` §10 與 `ui-partial-candidates.md` §3 寫明缺柱的用字（例如「已知的柱沒有」），再改元件與 `TenGodCounts.spec.ts`。不改，就在 §3 註明表格內的「無」由區塊開頭的註記涵蓋。同一列的「虛浮」也會因時柱改變，那是既有行為，可以一起決定。

### CODE20-002 [P3] 幾處測試檔的說明在寫改版經過，其中一句和內容相反

- **證據等級**：程式碼確認
- **類型**：建議
- **位置**：
  - `backend/tests/integration/test_bazi_round15_baseline.py:1`
  - `frontend/tests/component/BirthForm.spec.ts:18-19`、`birthTime.spec.ts:4`、`ComparisonOptions.spec.ts:4`
  - `frontend/tests/e2e/simplified.spec.ts:6`
- **對應規範**：無（委託要求註解說明原因，不寫改版經過）
- **描述**：
  - 第一處寫「later rounds change no existing field, value or order」，同一段的第 13 行寫「Round 20 changed one value」。改版前這一句只指第 16、18、19 輪，當時是對的。
  - 其餘幾處寫幾點幾分「由對照選項移到…」「no longer one of the comparison options」。讀測試的人只需要知道它現在在哪裡。
- **發生條件**：閱讀這些檔案時。
- **實際影響**：不影響執行。第一處會讓人以為既有的值從來沒有變過。
- **證據**：上列行號。產品程式的註解沒有這種寫法。
- **改善方向**：第一處改成「和基準不同的只有下列各項」之類的說法；其餘改寫現況，例如「幾點幾分是出生時間選單下方預設收合的一行」。

### CODE20-003 [P3] `labels.spec.ts` 留下一段不會失敗的檢查

- **證據等級**：程式碼確認
- **類型**：建議
- **位置**：`frontend/tests/component/labels.spec.ts:314-316`
- **對應規範**：無
- **描述**：迴圈只檢查三張對照表 `toBeDefined()`。它們是匯入的常數，前一個測試（`:285-303`）已經核對長度與每一個值。它大概只在實作之前有用，讓 Red 是斷言失敗，而不是讀取 undefined 的錯誤。
- **發生條件**：無。
- **實際影響**：沒有保護作用，讀的人會以為多檢查了一件事。
- **證據**：上列行號。
- **改善方向**：刪除這三行。

## 4. 審查結果

### 4.1 功能符合性

路徑省略共同的前段：後端 `backend/src/hbof/bazi/`、後端測試 `backend/tests/`、頁面 `frontend/src/components/bazi/`、元件測試 `frontend/tests/component/`、E2E `frontend/tests/e2e/`。E2E 只讀程式，沒有執行。

| 驗收與需求 | 實作 | 測試 | 狀態 |
|---|---|---|---|
| US2 #3；FR-014 藏而不透 | `domain/structure.py:129-130` | `unit/bazi/test_structure.py`、`reference/test_bazi_material_cases.py`、`contract/test_contract_bazi_chart.py` | 完成 |
| FR-041 版本 `1.4.0`、`2.7.1` | `domain/rule_version.py:15-16` | `unit/bazi/test_rule_version.py`、`test_chart_meta.py`；`VersionSummary.spec.ts` | 完成 |
| FR-042；SC-006、SC-023、SC-029、SC-032 與基準比對 | `backend/scripts/export_bazi_round15_baseline.py:109-114` | `integration/test_bazi_round15_baseline.py` | 完成 |
| US4 #2、US10 #12；FR-062、FR-089 事件 | `eventText.ts:39-64`、`EventList.vue`、`DayunTimeline.vue:78`、`:176-191`、`LiunianViewer.vue:145-147`、`:227-262` | `eventText.spec.ts`、`DayunTimeline.spec.ts:346`、`LiunianViewer.spec.ts:359`、`CandidateCharts.spec.ts:460`；`content.spec.ts:235` | 完成 |
| US4 #13；FR-090 四柱表與造別 | `PillarsTable.vue:243-246`、`:303-351`、`luckSelection.ts:81-84`、`BirthSummary.vue:202-207`、`frontend/src/labels/codes.ts:32-61` | `PillarsTable.spec.ts:379`、`labels.spec.ts:285`、`:305`、`BirthSummary.spec.ts:185`、`ChartView.spec.ts:414`；`flows.spec.ts:401` | 完成；實際顏色靠 E2E 比對 |
| US4 #14；FR-091 五行、十神、閘門 | `FiveElementDistribution.vue:59-62`、`:77-79`、`TenGodCounts.vue:83`、`:137-139`、`TenGodStatusTable.vue:51-58`、`:87-93`、`CongEvaluation.vue:106-113`、`HuaqiEvaluation.vue:85-92` | `FiveElementDistribution.spec.ts:174`、`TenGodCounts.spec.ts:139`、`CongEvaluation.spec.ts:170`、`HuaqiEvaluation.spec.ts:144`；`flows.spec.ts:443` | 完成；缺柱的用字見 CODE20-001 |
| US4 #14；FR-088 名詞說明 | `RelationsList.vue:43` 起、`PillarsTable.vue:209-214`、`LiunianViewer.vue:103-106` | `RelationsList.spec.ts:146`、`ChartView.spec.ts:362` | 完成 |
| US9 #1、#8、#11；FR-056、FR-076、FR-077 幾點幾分 | `ExactClock.vue`、`BirthForm.vue:186-313`、`:341-380`、`ComparisonOptions.vue` | `birthTime.spec.ts`、`BirthForm.spec.ts:536`、`ComparisonOptions.spec.ts:200`、`:264`；`simplified.spec.ts:169-304` | 完成 |
| US5；FR-037、FR-060 部分與候選命盤 | `DayunTimeline.vue:180-190`、`PartialNotice.vue:26` | `PartialNotice.spec.ts`、`CandidateCharts.spec.ts`、`Undetermined.spec.ts` | 完成 |

沒有發現 spec 沒授權的功能。T311～T330 都有對應的程式、測試或執行紀錄。

### 4.2 Backend 審查

- **規則**：新條件只影響次數為 0 的十神。`roots`、`is_floating`、計數與權重沒有變。另寫的程式依素材的藏干表重算 28 份頁面 fixture 的 280 個十神，沒有差異。
- **版本**：兩個常數與素材檔首、FR-041、契約說明一致。版本摘要代碼以自己組的正規化 JSON 重算，28 份都相符。
- **fixture**：逐值比對兩個 commit，150 處差異恰好是 66 個次數為 0 的 `is_hidden_only`（真變假），以及規則版本、素材版本、摘要代碼各 28 處。
- **第十五輪基準**：基準檔沒有重產。測試先檢查原始回應，再只還原次數為 0 的十神。把規則改錯實測：

  | 錯誤的規則 | 結果 |
  |---|---|
  | 不看透干 | 8 個測試失敗 |
  | 仍依有沒有根判定 | 5 個測試失敗 |
  | 改用權重門檻 | 7 個測試失敗 |
  | 沒有出現的十神誤標虛浮 | 由基準比對抓到 |

- 路由、輸入驗證、錯誤處理、日誌與依賴都沒有變更，也沒有資料庫變更。

### 4.3 Frontend 審查

- **固定文字**：名詞說明、固定說明、15 個閘門名稱、表單與四題的文字、14 個時辰選項，以程式逐字比對契約與原始碼，沒有差異。閘門名稱也與後端 `domain/cong_huaqi.py` 實際檢查的條件相符。
- **事件寫法**：把 79 份真實回應（81 張命盤）的 34,853 筆事件交給 `eventText.ts`，涵蓋後端的 20 種類型，沒有一筆不同。預期文字由四柱、該步大運與該年的干支推出，不看 `members` 的字，所以流年與大運對調也查得出來。
- **整頁核對**：以真實回應掛載整張命盤頁面，共 40 張命盤（含時辰不詳、日柱無法判定、候選命盤），逐一切換 390 步大運與 482 個流年。標頭年份、陰陽五行、事件、380 格通根、371 道閘門、造別、日主標記與淡化的列，都和另外算出的值相同；畫面上沒有代碼、`undefined`、`NaN` 或禁用字。
- **表單**：
  - 後端連續三次拒絕同一個時刻，每次都重新展開並把焦點移到該欄。
  - 沒填完時送出：不發請求，已顯示的命盤保留；改選時辰後錯誤消失。
  - 沒填完時改流派設定：仍用上次送出的時間重排。
  - 重複時刻：選擇緊接在幾點幾分那一行之下，不展開對照選項。
- **不計算命盤（FR-055）**：這一輪前端只新增干支的五行、陰陽對照表，值與後端給四柱的相同。事件、根、閘門與年份都取自回應。
- **不評斷（FR-047、FR-059）**：新文字沒有旺衰、吉凶或用神的說法。「不表示好壞」一類的句子是契約要求的否定說明。
- **對比**：依樣式檔的色碼計算，五行色最低 5.26:1，淡化文字最低 5.47:1，「日主」標籤 5.95:1。
- **殘留**：沒有發現用不到的樣式或函式。現行的畫面文字、契約與 quickstart 都不再把幾點幾分寫在對照選項裡。

### 4.4 API 整合審查

- `openapi.json` 只改兩處說明文字。用專案鎖定的產生器重新產生型別，與 `frontend/src/api/schema.gen.ts` 完全相同。
- 流年對大運的事件，後端固定大運在前、流年在後，兩者的 `position` 都是 `null`。頁面依 data-model §1.14 取前半與後半，字的歸屬正確。
- 請求的欄位與送出的值沒有變。展開、收起、選大運都不發請求。
- 切換設定與較早回應的處理沒有改動，`SettingsSwitch.spec.ts` 通過。

### 4.5 測試結果

- **執行**：元件測試 42 個檔案分五次跑完，1,445 項通過，與驗證報告 §16.1 相同；後端 9 個相關檔案 544 項通過；靜態檢查都通過。
- **Red 紀錄**：以舊程式配新測試重跑。T322～T324 為 93 失敗、459 通過，T325 為 25 失敗、232 通過，T314 為 12 失敗、17 錯誤、1 通過，都與 `tasks.md` 相同。T311～T313、T315 為 36 失敗、475 通過，紀錄是 474，差的 1 項是 T320 後來加的測試。
- **測試的保護力**：在副本裡把頁面改錯 25 種，例如流年與大運對調、替沒有出現的十神列出根、有錯誤時不展開，全部有測試失敗。
- **預期值來源**：抄自 spec、素材與契約，或在註解寫出手算過程。我另外手算了大運、流年事件與通根的案例，都相符。
- **既有斷言**：改動都對得到 FR-041、FR-056、FR-089～FR-091。多數變嚴格，例如由「含有年柱」改為整句相等。沒有新增 skip，也沒有找到缺少依據的放寬。
- **日期與時區**：22 個相關檔案在 2017、2027、2032 年的日期與 UTC 時區下都通過，不會因執行當天的日期而失敗。

### 4.6 安全性與效能風險

- 沒有新的輸入、依賴、儲存或日誌。沒有把資料當成 HTML 渲染。幾點幾分仍只存在頁面記憶體。
- 每次只渲染選定那一步的事件，不增加請求。沒有發現效能風險；`perf` 沒有執行。

## 5. 執行紀錄

腳本、副本與改錯的程式都放在專案外的暫存資料夾。後端指令在 `backend/`、前端指令在 `frontend/` 執行。

| 指令 | 結束代碼 | 結果摘要 |
|---|---|---|
| `uv run --no-sync pytest tests/unit/bazi/test_{structure,rule_version,chart_meta,chart_invariants,public_interface}.py -q -p no:cacheprovider` | 0 | 228 passed |
| `uv run --no-sync pytest tests/integration/test_bazi_round15_baseline.py tests/integration/test_bazi_ui_fixtures_drift.py tests/contract/test_contract_bazi_chart.py tests/reference/test_bazi_fixture_provenance.py -q -p no:cacheprovider` | 0 | 316 passed |
| `corepack pnpm exec vitest run <檔案> --maxWorkers=2`（分五次） | 0 | 42 檔，1,445 passed |
| `corepack pnpm run typecheck`；變更檔案的 `eslint`、`prettier --check` | 0 | 沒有錯誤 |
| `ruff check`、`ruff format --check`（12 個變更檔案）、`pyright` | 0 | 通過；0 errors |
| `pytest --collect-only`、`playwright test --list` | 0 | unit 5,254、contract 485、reference 1,680（含 2 項 `exhaustive`）、integration 430、E2E 156，與 §16.1 相同 |
| `openapi-typescript` 輸出到暫存資料夾後比對 | 0 | 與 `schema.gen.ts` 相同 |
| 舊程式配新測試（Red 重現） | 沒有單獨記錄；測試如預期失敗 | 數字見 4.5 |
| 暫存腳本：文字、fixture、十神、摘要代碼、事件、整頁與表單核對 | 0 | 見 4.2、4.3，沒有差異 |
| 暫存腳本：把規則與頁面改錯後跑測試 | 沒有單獨記錄；測試如預期失敗 | 後端 4 種、頁面 25 種都有測試失敗；其中 1 種頁面錯誤是執行錯誤，不是斷言失敗 |
| 暫存腳本：依素材 §11.4 枚舉德秀貴人 | 0 | 456,300／518,400，即 88.0%，「多數命盤都會出現」成立 |

我的腳本有幾次寫錯（欄位名稱、選取範圍、少了專案的 `eslint` 旗標），表中是修正後的結果。每次執行後專案的工作樹都沒有變更。

## 6. 需要人工確認

1. **CODE20-001 的用字**：FR-091 已核准寫「無」。要改的話，須先改 spec 與契約。
2. **螢幕閱讀器**：SC-017 的 NVDA 部分沒有驗證，驗證報告 §16 已寫明，專案負責人也已知道。
3. **核准紀錄**：OD-30～OD-33 的核准只依 plan 與 tasks 的紀錄，沒有另外查證。
4. **審查設定檔**：`docs/review-profile.md` 仍不存在。skill 建議建立；專案負責人在 001 時決定不建立，要不要維持由專案負責人決定。
