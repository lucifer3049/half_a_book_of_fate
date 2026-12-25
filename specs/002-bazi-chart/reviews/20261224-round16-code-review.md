# code 審查報告：002-bazi-chart 第十六輪

## 1. 審查資訊

| 項目 | 內容 |
|---|---|
| 角色 | code |
| 審查 agent | Claude Code（claude-opus-5-6），未參與本輪撰寫與實作 |
| skill 版本 | sdd-review 1.0.0 |
| 專案設定檔 | 無，暫用設定見下 |
| 日期 | 2026-12-24 |
| Feature | `specs/002-bazi-chart/`（第十六輪） |
| Commit | `a0f5472b4a02f5c5e71a5291446a52a5f59b1c65`；未提交變更：無（本報告除外） |
| 比較基準 | `c62c1f6`（任務指定）。`07c3993` 之後只改 `tasks.md` |
| 涵蓋 task | T191–T221a |
| 不在範圍 | E2E、效能、窮舉、NVDA、qa 角色；T222–T228 |
| 上一輪報告 | 無（本輪首次 code 審查） |

暫用設定：權威次序依 `AGENTS.md`（憲法 > spec > plan > tasks > 程式）；必讀為憲法、本輪 spec／plan／research R-23～R-28／data-model／contracts／tasks、素材 §6.9 與 §19.0；禁止啟動伺服器、執行 e2e、改動 git 狀態。

## 2. 審查摘要

後端的胎元、胎息、命宮、身宮、不可判定清單、旗標延伸與真太陽時對照，和素材 §6.9、data-model §2.30～2.31 一致，沒有找到產品缺陷；`backend/src/hbof/calendar/` 沒有變更。前端大致符合契約。最重要的問題是：在少見的操作順序下，還沒送出的出生地經度會和上次送出的時區、日期混成一張命盤（CODE16-001）。其餘 P2 是一處可及名稱違反 FR-073、基準檔位置與既有裁決衝突、一個既有斷言被放寬。

**結論：PASS WITH WARNINGS**

| P0 | P1 | P2 | P3 | 待確認 |
|---|---|---|---|---|
| 0 | 0 | 4 | 3 | 0 |

## 3. 問題清單

### CODE16-001 [P2] 還沒送出的經度會混進上次送出的出生資料

- **證據等級**：已重現
- **類型**：缺陷
- **位置**：`frontend/src/stores/chart.ts:141-143`；呼叫端 `frontend/src/components/bazi/BirthForm.vue:197`、`:202`
- **對應規範**：data-model §2.28「其餘欄位仍屬表單，按送出才生效；專業設定的時區與經度也是」
- **描述**：`applySettings` 在上次送出沒有經度、且真太陽時為開啟時，採用表單目前的經度，但時區、日期仍用上次送出的值。
- **發生條件**：只選時區、不填經度就排盤 → 在表單改選另一個出生地但不送出 → 開啟真太陽時。
- **實際影響**：得到不屬於任何一次輸入的命盤，沒有錯誤提示。校正量可差數小時，四柱可能全錯；這個經度之後也留在 `latestSent`。需要特定操作順序，所以列 P2。
- **證據**：暫存測試掛載 `BaziPage`。第一次請求為 `America/New_York`、經度 null；改選台北市但不送出，再開啟真太陽時，第二次請求為 `America/New_York`、經度 `121.53`、`true_solar_time: on`。曆法層只檢查經度範圍（`backend/src/hbof/calendar/application/service.py:501-503`），不會擋下。基準版本也會帶上表單經度，不是本輪新引入，但本輪新增的出生地清單會同時改動時區與經度，更容易遇到；`frontend/tests/component/SettingsSwitch.spec.ts:177` 固定了這個行為。
- **改善方向**：最小修正是移除 `formLongitude` 參數，缺經度時走既有的後端錯誤（展開專業設定並聚焦經度欄），並依 §2.28 改寫該測試，另加上述情境的回歸測試。若要保留一鍵開啟，須由負責人核准修改 §2.28，並限定表單的出生資料與上次送出完全相同時才採用。

### CODE16-002 [P2] 夏令時間時，對照區塊的可及名稱仍叫「手錶時間」

- **證據等級**：已重現
- **類型**：缺陷
- **位置**：`frontend/src/components/bazi/TrueSolarComparison.vue:52`
- **對應規範**：FR-073「夏令時間期間，未校正的一側…`MUST NOT` 稱為手錶時間」；FR-067
- **描述**：`aria-label` 固定為「手錶時間與太陽時間」，可見文字則正確改用「扣掉夏令時間後的時間」。
- **發生條件**：`moment.is_dst` 為真且出現對照區塊。
- **實際影響**：螢幕閱讀器使用者聽到與內容矛盾、且規範禁止的名稱。
- **證據**：以 `bazi-us9-3-true-solar-summer-time` 掛載，`aria-label` 為「手錶時間與太陽時間」，內文為「扣掉夏令時間後的時間是卯時…」。`TrueSolarComparison.spec.ts` 只檢查可見文字。
- **改善方向**：可及名稱改用既有的 `uncorrectedName`；在夏令時間案例加一項 `aria-label` 斷言。

### CODE16-003 [P2] 回歸基準的位置與白名單例外違反 IMPL-02

- **證據等級**：程式碼確認
- **類型**：缺陷（治理與文件一致性）
- **位置**：`backend/tests/reference/test_fixture_provenance.py:55-56`、`:78`；`backend/tests/reference/fixtures/bazi_round15_baseline.json`
- **對應規範**：`tasks.md:1765` IMPL-02「001 測試零修改、不加白名單例外」；research R-24；T191
- **描述**：R-24 與 T191 指定了這個路徑並經 T190 核准，但都沒有提到要取代 IMPL-02。實作因此修改 001 測試並加了例外。
- **發生條件**：恆常存在。
- **實際影響**：兩份已核准的文件互相矛盾。參考資料夾也混入系統自身的輸出，容易被誤認為獨立參考值。產品行為不受影響。
- **證據**：上述兩份文件與測試差異。例外只比對單一檔名，沒有放寬其他檔案。
- **改善方向**：把 JSON 原封不動移到 `backend/tests/integration/` 之下，改匯出腳本的路徑常數與 R-24、T191 的路徑，並還原 001 測試；雜湊不變，不必重新產生。或由負責人記錄一則裁決，明示 R-24 是 IMPL-02 的唯一例外。

### CODE16-004 [P2] 十神次數的既有斷言由「等於」放寬為「包含」

- **證據等級**：程式碼確認
- **類型**：缺陷（測試）
- **位置**：`frontend/tests/component/TenGodCounts.spec.ts:64`
- **對應規範**：`AGENTS.md`「Never … lower test expectations」；FR-058
- **描述**：`expect(cells[1]).toBe(expected.count)` 改成 `toContain`。只有次數為 0 的兩列需要多接受「沒有出現」，但全部十列都被放寬。
- **發生條件**：次數顯示錯誤而仍含原數字，例如 3 顯示成 13。
- **實際影響**：八列非零次數的錯誤可能漏掉。目前畫面正確。`tasks.md` 的「既有斷言修改（全部）」表沒有列出這項放寬。
- **證據**：`git diff c62c1f6..HEAD -- frontend/tests/component/TenGodCounts.spec.ts`。
- **改善方向**：非零列恢復 `toBe`；零列精確比對「0沒有出現」。並補正 `tasks.md` 的表。

### CODE16-005 [P3] 用詞掃描把合法的十二長生代碼 `shuai` 當成旺衰判定

- **證據等級**：已重現
- **類型**：缺陷（測試誤報）
- **位置**：`backend/tests/contract/test_contract_bazi_content.py:244`、`:268-271`
- **對應規範**：data-model §1.3；FR-045～FR-048
- **描述**：`VERDICT_WORDS` 含 `shuai`，允許值沒有排除 `growth_stage`。
- **發生條件**：掃描的命盤有任一柱長生為「衰」。
- **實際影響**：產品不受影響，掃描也沒有變鬆。但素材 P1 不能當掃描輸入，日後加案例會無故失敗。
- **證據**：以 1988-04-25 06:30 執行 `value_violations`，唯一結果為 `chart/pillars/day/growth_stage = shuai`。
- **改善方向**：在 `ALLOWED_VERDICT_VALUES` 只對 `growth_stage` 路徑允許 `shuai` 一個值，並加入一筆含「衰」的輸入。不要從 `VERDICT_WORDS` 移除該字。

### CODE16-006 [P3] 候選命盤的進階資料，兩份契約說法不同

- **證據等級**：程式碼確認
- **類型**：建議（文件）
- **位置**：`specs/002-bazi-chart/contracts/ui-simplified-page.md:55`；`specs/002-bazi-chart/contracts/ui-partial-candidates.md:157`；`frontend/src/components/bazi/CandidateCharts.vue:160-172`
- **對應規範**：FR-061、FR-074
- **描述**：前者要求每張有完整區塊，後者要求基本資料、提示與版本摘要各一次。實作合理調和兩者，但契約沒有記載共用的收合區。
- **發生條件**：閱讀或依契約寫測試時。
- **實際影響**：後續維護者可能依其中一份改錯；使用者沒有缺少內容。
- **證據**：每張各有 `advanced-data`；共用版本摘要與歷史時區說明在「進階資料（兩張命盤共用）」。
- **改善方向**：在 `ui-simplified-page.md` §3 的候選命盤一項補一句，寫明哪些內容共用一份與該收合區的標題。程式不必改。

### CODE16-007 [P3] 回歸基準比對會遮住 `is_partial` 的實際值

- **證據等級**：已重現
- **類型**：建議（測試）
- **位置**：`backend/scripts/export_bazi_round15_baseline.py:74`
- **對應規範**：SC-023；research R-24
- **描述**：正規化時以清單重算並覆寫 `is_partial`，所以回應中的實際值寫錯也不會被基準測試發現。
- **發生條件**：`is_partial` 與 `undetermined_fields` 不一致。
- **實際影響**：低。`backend/tests/unit/bazi/test_chart_assembly_guard.py:177` 已直接檢查兩者一致，只是基準測試的涵蓋範圍比敘述小。
- **證據**：把回應的 `is_partial` 反轉，雜湊不變。
- **改善方向**：在基準測試比對雜湊前，先斷言實際 `is_partial` 等於「清單非空」。基準檔不必重產。

## 4. 角色章節

### 4.1 指定五點的裁定

1. **候選命盤的區塊與共用版本摘要：接受。** 每張保有自己的通根、透藏狀態、從格與化氣、神煞依據和旗標；兩張相同的版本摘要只列一次。沒有遺漏內容，也沒有預選。只需補契約文字（CODE16-006）。
2. **`applySettings` 採用表單經度：不接受現狀。** 違反 data-model §2.28，且能重現混合輸入（CODE16-001）。已送出過經度時沿用該值，這部分正確。
3. **基準 JSON 的位置：不接受沒有裁決的例外。** R-24 核准了路徑，但沒有取代 IMPL-02；建議搬移（CODE16-003）。基準內容與用途本身沒有問題。
4. **`shuai`：是掃描誤報，不是產品問題。** 避開日期沒有放寬檢查，但留下測試缺口（CODE16-005）。
5. **既有斷言：發現一處不必要的放寬**（CODE16-004）。其餘修改都有本輪條文依據：版本、設定 15→17、pointer 38→41、10 步大運、時辰選單、專業設定、進階資料、時刻只到分。候選命盤移除 `details` 禁用標記時，另加了「命盤本身不在收合區」；`Undetermined` 排除的「—」是契約允許的不適用格；匯出漂移測試排除的八組，另以字面輸入核對。

### 4.2 功能符合性

| 驗收情境 | 實作 | 測試 | 狀態 |
|---|---|---|---|
| US8 #1～#3 四項干支、中氣與立春 | `backend/src/hbof/bazi/domain/auxiliary.py` | `test_auxiliary.py`、`test_bazi_auxiliary_reference.py` | 符合 |
| US8 #4、#5 不可判定與時段內中氣 | `auxiliary.py`、`chart.py`、`AuxiliaryPillars.vue` | `test_auxiliary_partial.py`、`AuxiliaryPillars.spec.ts` | 符合 |
| US8 #6 中性說明 | `AuxiliaryPillars.vue` | `AuxiliaryPillars.spec.ts` | 符合 |
| US9 #1、#2、#4、#5 表單與出生地 | `BirthForm.vue`、`PlacePicker.vue`、`places.ts` | `BirthForm.spec.ts`、`PlacePicker.spec.ts`、`places.spec.ts` | 符合 |
| US9 #3 真太陽時對照 | `service.py`、`TrueSolarComparison.vue`、`chart.ts` | `test_bazi_true_solar_comparison.py`、`TrueSolarComparison.spec.ts` | 部分符合（CODE16-001、002） |
| US9 #6 大運與流年 | `luckSelection.ts`、`PillarsTable.vue`、`DayunTimeline.vue` | `LiunianViewer.spec.ts`、`PillarsTable.spec.ts` | 符合 |
| US9 #7 收合 | `AdvancedData.vue`、`ChartSections.vue`、`CandidateCharts.vue` | `ChartView.spec.ts`、`CandidateCharts.spec.ts` | 符合 |
| FR-072／SC-023 既有欄位不變 | `chart.py` | `test_bazi_round15_baseline.py` | 符合（CODE16-007 為範圍說明） |

### 4.3 Backend

中氣比較含等號、接近門檻 30 分鐘含端點、等級 B 不給距離、宮干固定用立春年干、不可判定原因的次序，都與規範相符。測試的預期值來自逐宮手推、素材字面量與 `lunar_python`，不是由受測程式產生。身宮古法與已過中氣的結果沒有開源實作可對照，`tasks.md` 已揭露。

### 4.4 Frontend 與 API 整合

頁面不計算命盤，對照的兩側時辰與受影響的柱都取自後端。大運預設選擇查核後符合 R-25：流年分段以元旦裁切，元旦至立春之間不會落在分段外。

觀察（不列問題）：重複時刻排盤成功後，較早／較晚的選擇會清除，只改性別再送出時要重選一次。基準版本也是如此。

### 4.5 安全性與效能風險

出生地名稱不進請求。沒有新增儲存、日誌或外部請求。真太陽時旗標存在時才多查一次曆法層。效能數字未重跑。

## 5. 執行紀錄

後端在 `backend/` 執行，設定 `HBOF_EPHEMERIS_PATH`，前綴 `uv run --no-sync`，分五組平行；前端在 `frontend/` 執行，前綴 `corepack pnpm run`。

| 指令 | 結束代碼 | 結果摘要 |
|---|---|---|
| `pytest tests/unit/bazi` | 0 | 2926 passed |
| `pytest tests/reference/test_bazi_auxiliary_reference.py tests/reference/test_fixture_provenance.py` | 0 | 112 passed |
| `pytest tests/integration/test_bazi_round15_baseline.py tests/integration/test_bazi_true_solar_comparison.py` | 0 | 24 passed |
| `pytest tests/integration/test_bazi_ui_fixtures_drift.py` | 0 | 92 passed |
| `pytest tests/contract/*bazi*.py` | 0 | 175 passed |
| `typecheck`、`lint` | 0、0 | 沒有錯誤 |
| `test` | 0 | 34 檔、850 passed |
| 暫存的 Vitest 重現（CODE16-001、002） | 0 | 兩項皆重現 |
| 暫存的 Python 重現（CODE16-005、007） | 0 | 兩項皆重現；第一次因沒有傳入星曆路徑而失敗，修正後重跑 |
| `git diff --stat c62c1f6..HEAD -- backend/src/hbof/calendar` | 0 | 沒有變更 |

**未執行**：其餘後端測試、`ruff`、`pyright`、`format:check`、`build`、`gen:api`、`test:e2e`、perf、exhaustive。E2E 只讀了程式碼差異。

## 6. 需要人工確認

- CODE16-001：依 §2.28 移除表單經度，或核准修改 §2.28。
- CODE16-003：搬移基準檔，或記錄 IMPL-02 的例外。
- 無法驗證：`tasks.md` 的 Red 數字、T191 的操作經過、GeoNames 與 OSM 的經度核對、T222～T224 的結果，本次都沒有重做。
- 建議建立專案審查設定檔 `docs/review-profile.md`。
