# code 審查報告：002-bazi-chart 第 26 輪「日主有哪些支撐」

## 1. 審查資訊

| 項目 | 內容 |
|---|---|
| 角色 | code，依 T389 獨立審查 T383～T388 |
| 審查 agent | OpenAI Codex（GPT-6） |
| skill 版本 | sdd-review 1.0.1 |
| 專案設定檔 | 無，暫用設定見下 |
| 日期 | 2027-01-01 |
| Feature | `specs/002-bazi-chart/`，分支 `002-round26-strength-facts` |
| Commit | `76155cb59e1cb70ed7e170088e9e6c32e30f6967`，有未提交變更，清單見下。包含補上休、囚逐句斷言後的測試版本 |
| 比較基準 | `git merge-base HEAD main` 為 `76155cb59e1cb70ed7e170088e9e6c32e30f6967` |
| 涵蓋 task | T383、T384、T385、T386、T387、T388 |
| 不在範圍 | 後端與 003 既有實作、校準命例、本機設定、其他審查報告、重新執行測試與瀏覽器走查、CI、T390 |
| 上一輪報告 | 無，本輪首次實作審查 |

**未提交範圍**（依路徑分組，星號未用作萬用字元）

- `frontend/src/components/bazi/` 下的 CandidateCharts.vue、ChartSections.vue、foldNotes.ts、DayMasterSupport.vue（新增），以及 `frontend/src/labels/codes.ts`、`frontend/src/stores/viewPrefs.ts`。
- `frontend/tests/component/` 下的 CandidateCharts.spec.ts、ChartView.spec.ts、DayMasterSupport.spec.ts（新增）、Undetermined.spec.ts、labels.spec.ts、requirements-map.spec.ts、stores.spec.ts、us5-support.ts。另含 `frontend/tests/requirements-map.ts` 及 `frontend/tests/e2e/` 下的 a11y.spec.ts、content-scan.spec.ts、content.spec.ts、responsive.spec.ts、support.ts。
- Feature 目錄下的 checklists/requirements.md、contracts/ui-content.md、contracts/ui-partial-candidates.md、data-model.md、drafts/round23-classics-tabs.md、drafts/round23-ditian-tiangan.md、plan.md、quickstart.md、research.md、spec.md、tasks.md、verification-report.md。
- 範圍外的未追蹤檔為 `.claude/settings.local.json`、`specs/002-bazi-chart/reviews/20270101-round26-spec-review.md`、`專案素材/ba-zi-wang-shuai-jiao-zhun-ming-li.md`，未讀取內容。

**暫用設定**　Spec Kit、繁中、main、Feature 的 reviews/。依 AGENTS.md、憲法 3.0.0、002 規格及契約、plan OD-49～51、research R-50、八字素材 §2.3、§4.1、§7.1、§12.1，套用 Vue／TypeScript／Pinia 檢查表。Python／FastAPI 本輪無變更。檢查重點是後端排盤、前端顯示、缺漏明示、測試先行與隱私。此角色限唯讀 Git 與原始檔核對，不啟動固定埠服務、不寫入資料、不連正式環境。部署假設不適用，未見獨立審查教訓文件。主審回報圖索引端點拒絕存取，無可用世代與覆蓋資訊，本次直接核對完整變更、呼叫端與相依來源。

## 2. 審查摘要

四項內容取自既有回應，顯示分組、固定文字與候選命盤的收合符合 FR-094。合成測試僅移除月令狀態，尚未驗證整根月柱缺失時的畫面。核准紀錄已具備，但兩處摘要仍稱待核准。

**結論：PASS WITH WARNINGS**

| P0 | P1 | P2 | P3 | 待確認 |
|---|---|---|---|---|
| 0 | 0 | 2 | 0 | 0 |

## 3. 問題清單

### CODE-001 [P2] 月柱缺失的合成測試仍帶有完整月柱

- **證據等級**　程式碼確認
- **類型**　風險，測試缺口
- **位置**　`frontend/tests/component/DayMasterSupport.spec.ts:63–75`、`frontend/tests/component/us5-support.ts:193–203`、`frontend/src/components/bazi/DayMasterSupport.vue:21–24,47–66`
- **對應規範**　`spec.md:1076` FR-094、`contracts/ui-content.md:462`、`tasks.md:3724` T384
- **描述與發生條件**　使用完整命盤複本，將 `seasonal_states` 設成 null 並加上未定原因。`mountCase` 直接掛載該複本，`pillars.month` 仍有值。
- **實際影響**　此案例能驗證月份的未定原因，無法捕捉其他三項在月柱缺失時誤列月柱、遺漏已知柱或拋出例外。現行後端不會產生此情境，未發現正式流程錯誤。
- **證據**　原測試要求其餘三列與完整命盤相同。元件逐柱走訪，在第 48 行跳過空柱。完整月柱會繼續提供月干、根及藏干。
- **改善方向**　保留原案例，另以 `pillars.month = null`、空月令狀態與相應原因合成測試。逐列核對出生月份的原因及其餘已知柱的明細與筆數。

### CODE-002 [P2] OD-49～OD-51 的核准摘要與 T383 紀錄不一致

- **證據等級**　程式碼確認（文件交叉比對）
- **類型**　缺陷，核准狀態記載
- **位置**　`plan.md:29,1029,1072–1074`、`checklists/requirements.md:164`、`spec.md:7`、`tasks.md:3764`
- **對應規範**　憲法原則 I、T383
- **描述與發生條件**　查閱 plan 頁首會看到「尚未核准」，查閱清單會看到「待專案負責人核准（OD-49～OD-51）」。
- **實際影響**　只看摘要會誤以為 Phase 46 尚不能開始，增加合併前確認核准狀態的成本。
- **證據**　plan 增補及三項決策、spec 狀態、T383 紀錄均載明 2027-01-01 已核准。
- **改善方向**　將兩處摘要同步至 T383 已核准，保留 T390 的合併核准關卡。

## 4. 實作審查

### 4.1 功能符合性

| AC／規範 | 實作位置 | 測試位置 | 狀態 |
|---|---|---|---|
| US10 #13 辰月、分列非幫手與藏印 | DayMasterSupport.vue 的 month、groups | DayMasterSupport.spec.ts 的 #13 | 完成 |
| US10 #14 巳月、兩處根、書本版 | 同元件依後端 qi_position 呈現 | DayMasterSupport.spec.ts 的 #14 | 完成 |
| US10 #15 缺時、日主未定 | BasisNote、Undetermined、foldNotes.ts | DayMasterSupport.spec.ts 的 #15、ChartView.spec.ts | 完成 |
| FR-094 月柱未定 | DayMasterSupport.vue 的月份與逐柱迴圈 | DayMasterSupport.spec.ts 合成測試 | 部分，見 CODE-001 |
| SC-036 分組、獨立查表、固定文案 | codes.ts、DayMasterSupport.vue | labels.spec.ts、DayMasterSupport.spec.ts、ChartView.spec.ts | 完成 |
| FR-074、FR-088、SC-017、SC-018、SC-020、SC-036 開合、兩盤、無障礙、版面與掃描 | ChartSections.vue、ChartFold.vue、CandidateCharts.vue、viewPrefs.ts | stores、CandidateCharts、content、responsive、a11y、content-scan 各 spec | 完成 |

### 4.2 Backend 審查

本次無變更。

### 4.3 Frontend 審查

`ChartView.vue:46–78` 分派單盤與候選，候選由 `CandidateCharts.vue:129` 進入同一份 ChartSections。新區塊位於大運與流年之後、五行之前，沿用原生 details 與依命盤鍵分開的 Pinia 開合狀態。兩盤共用列數增至 16，有邊界說明時 17，保留大運額外列。窄容器調為單欄，結果共用相同字重與色彩。

### 4.4 API 整合審查

本次無 API 變更。型別沿用 schema.gen.ts 的 BaziChart、PillarDetail、SeasonalStates。月份以日主五行索引既有狀態，通根依柱位取地支，天干排除日干，藏印只讀藏干十神。沒有在產品程式由干支推算、加權或合成評語。日主未定優先顯示原因，未知根與零筆分開處理。

### 4.5 測試結果

T386 紀錄元件與 E2E 分別有 63、8 項 Red。verification-report §23 記載其後前端 2,080 項及 Chromium 214 項通過，另記載格式檢查受忽略的暫存檔影響，僅專案檔案重驗通過。以上均為既有紀錄。本次已讀新增的休、囚完整句斷言，未據先前總數推定新增斷言已執行。測試中的獨立查表取四柱及藏干順序，既有斷言未見放寬。

### 4.6 安全性與效能風險

新增內容透過 Vue 文字插值呈現。區塊與開合事件未新增外部請求、日誌、保存、自由文字輸入或 LLM 呼叫。分組僅走訪四柱及其有限的通根和藏干清單，未新增常駐監聽。未發現憲法 II、V、VI 或 VII 核心安全底線的違反。

## 5. 執行紀錄

| 指令 | 結束代碼 | 結果摘要 |
|---|---|---|
| `git -c safe.directory='D:/專案練習/half_a_book_of_fate' rev-parse HEAD main` | 0 | 兩者同為 76155cb |
| `git -c safe.directory='D:/專案練習/half_a_book_of_fate' merge-base HEAD main` | 0 | 同上 |
| `git -c safe.directory='D:/專案練習/half_a_book_of_fate' diff --stat main...HEAD` | 0 | 無已提交差異 |
| `git -c safe.directory='D:/專案練習/half_a_book_of_fate' status --short` | 0 | 30 個修改、5 個未追蹤，清單見 §1 |
| `git -c safe.directory='D:/專案練習/half_a_book_of_fate' diff --stat HEAD` | 0 | 30 檔，新增 517 行、刪除 30 行，另讀兩個未追蹤前端檔 |
| `git -c safe.directory='D:/專案練習/half_a_book_of_fate' diff HEAD -- frontend/src` | 0 | 五個既有來源檔 |
| `git -c safe.directory='D:/專案練習/half_a_book_of_fate' diff HEAD -- frontend/tests` | 0 | 十三個既有測試與輔助檔 |
| `git -c safe.directory='D:/專案練習/half_a_book_of_fate' diff --check HEAD` | 0 | 無空白錯誤，Git 提示全域 ignore 存取與換行轉換 |

另以 PowerShell Get-Content、Select-String 核對上述檔案與行號。本角色依分工僅做靜態核對，沒有重跑測試、建置或實際走查。

## 6. 需要人工確認

本輪程式碼無待裁決事項。建議日後在 `docs/review-profile.md` 統一記錄審查設定與獨占指令。本報告不替代 QA、CI 或 T390 的合併核准。
