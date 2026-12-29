# code＋qa 審查報告：002-bazi-chart 第二十二輪（血刃的預設改為年支版）

## 1. 審查資訊

| 項目 | 內容 |
|---|---|
| 角色 | code 與 qa（依委託合併成一份；問題編號依委託用 `R22-`） |
| 審查 agent | Claude Code（claude-opus-5-6），沒有參與撰寫 |
| skill 版本 | sdd-review 1.0.1 |
| 專案設定檔 | 無。暫用：`AGENTS.md`、憲法 v2.0.1、Spec Kit 框架對照、檢查清單 vue-typescript；報告放 `specs/002-bazi-chart/reviews/`；8000、4173 埠為獨占資源 |
| 日期 | 2026-12-28 |
| Feature | `specs/002-bazi-chart` |
| Commit | `cac54a19b5b1707d2c7607b5e1e004724cfd42c1`；未提交變更：有，就是本次審查的對象（`backend`、`frontend` 共 52 個檔案，加上 `contracts/openapi.json` 的兩處說明） |
| 比較基準 | `cac54a1`（委託指定；`backend`、`frontend` 與 main `be02beb` 的程式相同，見 T348 的報告） |
| 涵蓋 task | T349～T354 |
| 不在範圍 | 第二十三輪（`shensha-notes*.json`、`ui-content.md` §11、R-47、FR-092、T357 以後）、`drafts/`、`專案素材/ba-zi-wang-shuai-jiao-zhun-ming-li.md`。「要不要改預設」已由專案負責人決定，不審。古籍原文沒有重新查閱 |
| 上一輪報告 | 無（本輪第一次 code、qa 審查）。只讀過設計審查 `20261228-round22-spec-review.md` 的開頭 |

## 2. 審查摘要

產品程式只改了四處：後端的預設值、兩個版本號，前端的預設值與選項次序。查法與對照表沒有動，也沒有找到其他仍寫死舊預設的產品程式或文字。

我用自己照素材 §11.4 寫的表核對血刃，並讓新舊兩版後端排同一批命盤互相比對：

- 562 組輸入中，明確指定月支版或年支版時，新舊兩版的內容完全相同（版本欄位除外）。
- 新的預設與明確指定年支版逐位元組相同；與月支版相比，只有血刃和它的設定值不同。
- 28 份 fixture 只有應該變的欄位改變。

測試沒有被放寬。新增的兩項契約說明測試，在七種改壞的情況下都會失敗。驗證報告的測試數量與我重跑、清點的結果一致。只有兩個 P3，都是紀錄的正確性，不影響產品。

**結論：PASS**

| P0 | P1 | P2 | P3 | 待確認 |
|---|---|---|---|---|
| 0 | 0 | 0 | 2 | 0 |

## 3. 問題清單

### R22-001 [P3] 驗證報告 18.2 的 SC-002 證據寫錯位置

- **證據等級**：程式碼確認
- **類型**：缺陷（紀錄）
- **位置**：`verification-report.md:541`
- **對應規範**：SC-002；憲法原則 V（驗證誠信）
- **描述**：報告寫「SC-001、SC-002｜`reference/`（血刃的預期值取自素材 §11.4）」。`reference/` 只有 §18.1 示範命盤的血刃，對應 SC-001。SC-002 要求的查表驗證，也就是兩種查法各 12 支的全表、自坐與反例，在 `backend/tests/unit/bazi/test_shensha_extended.py` 的 `test_xueren`、`test_xueren_year_version_self_seat` 等。
- **發生條件**：依報告追查 SC-002 的證據。
- **實際影響**：查的人在 `reference/` 找不到全表。測試本身存在，也確實通過，所以結論「通過」沒有錯。
- **證據**：在 `backend/tests/reference/` 搜尋 `xueren`，只有 `bazi_material_cases.py` 的示範命盤。同一份報告第 45 行的首版紀錄，SC-002 就是引用 `unit/bazi/`。
- **改善方向**：SC-001 與 SC-002 分成兩列，SC-002 改引 `unit/bazi/test_shensha_extended.py`。

### R22-002 [P3] 本輪改寫的 US2 案例，來源版本仍寫「第十五輪裁決後」

- **證據等級**：程式碼確認
- **類型**：建議（可追溯性；第十九輪起就有，本輪又改寫同一批案例）
- **位置**：`backend/tests/reference/bazi_material_cases.py:43`、`:241-247`、`:559-561`
- **對應規範**：憲法原則 I（可追溯）；`test_bazi_fixture_provenance.py` 開頭寫明每個案例要記來源的檔案、章節與版本
- **描述**：`spec-us2-9`、`spec-us2-13`、`spec-us2-13-month` 引用的句子（「恰為以下 7 項」「血刃以年支午查得辰」）是第二十二輪才寫進 spec 的，來源版本卻是 `Draft（第十五輪裁決後）`。第十九輪的新案例有另用 `BAZI_SPEC_ROUND_19`，這幾個沒有跟著改。
- **發生條件**：依案例的來源版本回查 spec。
- **實際影響**：在第十五輪的 spec 找不到這幾句。來源測試只檢查句子在現行 spec 出現，所以不會失敗。
- **證據**：`_shensha_case` 一律使用 `_spec()`，而 `_spec()` 固定填入 `BAZI_SPEC_VERSION`。
- **改善方向**：比照 `BAZI_SPEC_ROUND_19` 加一個第二十二輪的版本字串，給改寫過的案例用。可以和下一次改動一起做。

## 4. 審查內容

### 4.1 功能符合性

| 需求 | 實作 | 測試 | 狀態 |
|---|---|---|---|
| FR-040 預設年支版 | `backend/src/hbof/bazi/domain/settings.py:53`；`frontend/src/components/bazi/schoolSettings.ts:27` | `test_settings.py`、`test_chart_meta.py`、`test_contract_bazi_settings.py`；`ExpertSettings.spec.ts` | 完成 |
| FR-022 兩種查法、不同時輸出 | `shensha.py:482-516`（沒有改）、`tables/shensha.py:267`、`:291`（沒有改） | `test_shensha_extended.py` 的 `test_xueren`（24 例）、`test_xueren_versions_never_both_output` | 完成 |
| FR-041、FR-042 版本 | `rule_version.py:15-16`（`1.5.0`、`2.9.0`） | `test_rule_version.py`、`test_chart_meta.py`；`VersionSummary.spec.ts` | 完成 |
| FR-037～FR-039 部分與候選命盤 | `shensha.py:482-516`、`:708-710` | `test_xueren_default_needs_the_year_pillar`；另見 §4.4 | 完成 |
| US2 #9～#11、#13 | 同上 | `bazi_material_cases.py`、`test_shensha_extended.py`、`test_settings_effects.py` | 完成 |
| US2 #12、#14 | 同上 | `test_xueren_month_self_seat_and_nayin_xuetang_year_self_seat`、`test_xueren_year_version_self_seat` | 完成 |
| US4 #1、#11 | `ShenshaList.vue`、`PillarsTable.vue`（沒有改） | `ShenshaList.spec.ts`、`PillarsTable.spec.ts`；`flows.spec.ts` | 完成 |
| `ui-easy-input.md` §6.3 選項次序 | `ExpertSettings.vue:98` | `ExpertSettings.spec.ts`（次序、預設標示、改動項數） | 完成 |
| `python-interface.md` §12 | 同 FR-040、FR-041 | `test_public_interface.py` | 完成 |
| SC-001、SC-002 | — | 通過；證據位置見 R22-001 | 完成 |
| SC-023、SC-029 | — | `test_bazi_round15_baseline.py`，我重跑通過 | 完成 |

沒有發現 spec 沒授權的功能。

### 4.2 Backend 審查

- **改動範圍**：`backend/src` 與 `cac54a1` 相比，忽略換行字元後只有 `settings.py`、`rule_version.py` 不同。
- **舊預設的殘留**：搜尋 `month_branch_common`、「月支通行版」、`2.7.1`、`1.4.0`。留下的都是列舉值、對照表、月支版的測試，以及寫明「第二十輪」的歷史說明。CLI 與腳本沒有寫死血刃的預設。`preview/report.ts:232` 的舊原型仍把月柱放在前面；它連第十九輪改過的神煞集合預設也沒有跟著改，是當時的原型，不算問題。
- **新舊比對**：把兩版 `backend/src` 放到系統暫存區，排第十五輪基準的 534 組與 28 份 fixture 的輸入，全部改用擴充集。

  | 比對 | 結果 |
  |---|---|
  | 明確指定月支版：新＝舊（版本欄位除外） | 562／562 |
  | 明確指定年支版：新＝舊（版本欄位除外） | 562／562 |
  | 新預設＝明確指定年支版（逐位元組） | 562／562 |
  | 新預設與月支版只差血刃和 `xueren_method` | 562／562 |
  | 566 張命盤的血刃命中與自坐旗標，和我照素材寫的表相同 | 三種設定都是 566／566，12 個基準支都有涵蓋 |

- **版本摘要**：用 Node 的 `crypto` 重算。28 份 fixture 的摘要都相符。`test_rule_version.py` 的 29 段與 `test_chart_meta.py` 的 2 段字面 JSON 都能解析，和預設的差別正好是各案例宣稱的那幾項。預設值另以 `sha256sum` 計算，為 `be5b774c…81631ce86`，與測試和前端的字面值相同。

### 4.3 Frontend 與 API 整合審查

- 前端只改預設常數與選項次序，不計算神煞。沒有動過的設定仍送 `null`，由後端決定，所以前後端不會各用各的預設。`ExpertSettings.spec.ts` 會核對頁面標示的預設與後端實際採用的值。
- 以 `openapi-typescript` 重新產生型別到系統暫存區，與 `schema.gen.ts` 相同。
- 選項「年柱（年支版）（預設）」比原本的「月柱（月支通行版）（預設）」短，窄螢幕不會更擠。

### 4.4 部分命盤與候選命盤

另外排了 384 組合成輸入，血刃都和素材的表相同：

- **候選命盤**：1950～2050 年 2 月 3～5 日、不知道時辰，有 101 組出現兩張候選命盤。兩張的年支不同，血刃各依自己的年柱查；其中 56 組的兩張結果不同，例如 1953-02-04 只有第二張（巳年）標出落在本柱。
- **年柱無法判定**：農曆年界、出生地在外國時區，有 18 張只剩月柱。血刃沒有命中也沒有旗標，`undetermined_positions` 列出年柱。頁面的神煞區寫「僅依已知的柱判定，未含年柱、日柱、時柱」，與 R-46 相符。
- 實際輸入中沒有出現「年柱未知、日柱已知」的命盤；這個情況由單元測試直接組出來檢查。

### 4.5 測試品質

- **沒有放寬**：沒有新增 skip、xfail 或較寬的比對。第十五輪基準檔、匯出腳本與 `reference/fixtures/` 都沒有修改。
- **沒有抄輸出**：示範命盤的預期值與 US2 #9、#13 的文字、素材的表一致；多出來的每一筆我都獨立算過。
- **沒有變成空測試**：核心集不受擴充設定影響的那一項已改用月支版，仍然是「非預設值」。月支版的 12 支全表、自坐、互斥測試都保留，並明確指定月支版。
- **第十五輪基準**：送出時補上 `month_branch_common` 是必要的，因為採用設定也在比對範圍內；拿掉這一行，測試就會失敗。做法與 R-41、SC-023 的條文一致，沒有在比對時還原血刃。
- **變更測試**（系統暫存區的副本）：

  | 改壞的內容 | 結果 |
  |---|---|
  | 契約說明的血刃預設改回月支版 | 1 項失敗 |
  | 契約說明拿掉「預設」 | 1 項失敗 |
  | 契約說明的另一項設定（學堂）寫錯預設 | 1 項失敗 |
  | 契約說明的素材版本改回 `2.7.1` | 1 項失敗 |
  | 契約說明拿掉素材版本 | 1 項失敗 |
  | 只改程式的預設 | 1 項失敗（只跑兩項新測試） |
  | 只改程式的素材版本 | 1 項失敗（只跑兩項新測試） |
  | 程式的預設改回月支版 | 4 個測試檔 15 項失敗 |
  | 年柱未知時改看月支 | 2 項失敗 |
  | 年支表的午寫錯 | 5 項失敗 |
  | 月支表的丑寫錯 | 1 項失敗 |

### 4.6 fixture

28 份都有改。扣除血刃、`xueren_method`、兩個版本號與版本摘要後，新舊完全相同，次序也相同。血刃有變的是 12 份：8 份多出命中、3 份命中消失、1 份（`bazi-us7-9-lunar-new-year`）多出年柱的自坐旗標，與 tasks 的紀錄相符。30 張命盤的血刃都和素材的表相同；核心集的那一份沒有血刃。

### 4.7 QA：測試案例與資安

部署假設：公開網站，不需登入，不儲存出生資料。

| ID | 情境 | 結果 |
|---|---|---|
| QA-1 | 真實後端與建置後的頁面：預設看年柱，日柱有血刃；改成月柱只送出 1 次請求，血刃消失、其他名稱不變；全部改回預設後恢復（`flows.spec.ts` 的 US2 #13） | PASS |
| QA-2 | 立春當天不知道時辰的兩張候選命盤 | PASS |
| QA-3 | 年柱無法判定 | PASS |
| QA-4 | 全部可切換設定改動後的版本摘要都不同 | PASS |
| QA-5 | 明確指定月支版，結果與改版前相同 | PASS |

資安：沒有新的輸入、端點、依賴、儲存或日誌，也沒有新的 HTML 插入點。血刃照舊附中性說明，沒有警示色或斷語。執行 QA-1 時看到的伺服器日誌只有路徑、狀態碼與耗時，沒有出生資料。其餘資安項目不適用。

### 4.8 `verification-report.md` 第 18 節

| 報告的說法 | 我的核對 |
|---|---|
| unit 5,256 通過、1 略過；reference 1,682、2 項不執行；contract 487；integration 430 | 清點到 5,257、1,682（另有 2 項排除）、487、430，相符。只重跑其中一部分，全部通過 |
| 元件測試 42 個檔案、1,451 通過 | 完整重跑一次，相符 |
| E2E 173 通過 | 清單為 173 項，相符；只重跑 1 項，通過 |
| `ruff`、`prettier` 通過 | 相符（prettier 只查本輪修改的檔案）；`tmp/reading.config.ts` 確實被 git 忽略，修改日期是 2026-12-25 |
| SC-023、SC-029 | 相符 |
| SC-002 的證據 | 位置寫錯，見 R22-001 |
| 18.3 走查 | 功能部分由 QA-1 重現；360 px 與截圖沒有重做 |

除了 R22-001，沒有發現寫得比證據多的地方。

### 4.9 測試覆蓋缺口（不列為問題）

- 第十五輪基準只有 1 組用擴充集，而且那張命盤在月支版下沒有血刃。所以「明確指定月支版時與 `1.4.0` 相同」在專案裡主要靠單元測試的全表支持；這次另以 562 組比對補足。
- 重新匯出後，沒有任何前端 fixture 含月支版的血刃命中，所以「源自《千金要方》血忌表」的顯示沒有測試資料。文字與程式都沒有改，型別也保證每個代碼都有名稱。
- 沒有自動化測試檢查「兩張候選命盤的血刃不同」；§4.4 已手動涵蓋。

## 5. 執行紀錄

後端指令都設 `PYTHONDONTWRITEBYTECODE=1`，並加 `-p no:cacheprovider`。

| 指令 | 結束代碼 | 結果摘要 |
|---|---|---|
| `pytest` 本輪修改的 11 個測試檔，加 `test_bazi_material_cases.py`、`test_contract_site.py` | 0 | 866 通過 |
| `pytest tests/integration/test_bazi_ui_fixtures_drift.py`、`test_bazi_round15_baseline.py`、`test_bazi_http_service_parity.py` | 0 | 148 通過 |
| `pytest --collect-only` 四個目錄 | 0 | 5,257／1,682（另 2 項排除）／487／430 |
| `ruff check --no-cache .`、`ruff format --no-cache --check .` | 0 | 通過 |
| `vitest run`（全部） | 0 | 42 個檔案、1,451 通過 |
| `prettier --check`（前端修改的檔案） | 0 | 通過 |
| `playwright test --list` | 0 | 173 項 |
| `playwright test tests/e2e/flows.spec.ts -g "US2 #13"` | 0 | 1 通過；伺服器由測試啟動並已關閉 |
| `openapi-typescript … -o <系統暫存區>`，再與 `schema.gen.ts` 比對 | 0 | 相同 |
| 暫存腳本：fixture 比對、新舊後端比對、部分與候選命盤 | 0 | 見 §4.2、§4.4、§4.6 |
| 變更測試（系統暫存區的副本） | 1（預期） | 見 §4.5；沒有改壞時 212 通過 |

沒有執行：完整 E2E、`pyright`、`eslint`、`vue-tsc`、`build`、`perf`、`exhaustive`、相依套件稽核、Gitleaks、Trivy、CodeQL、Docker、Linux、NVDA、Firefox、Safari、實體手機。T351 的 Red 數字（後端 70 項、元件 10 項失敗）沒有重現；只確認把預設改回舊值時，相關測試會失敗。

## 6. 需要人工確認

無。合併（T356）仍需專案負責人核准。
