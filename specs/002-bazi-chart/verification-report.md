# 驗證報告：八字排盤（002-bazi-chart）

- 任務：T183。日期：2026-12-23。分支：`002-phase10-polish`。
- 原則：只記錄實際執行的指令與輸出。沒有執行或沒有完成的項目照實標示。
- **合併**：PR #5 於 2026-12-23 合併到 `main`（T187），PR 與合併後 `main` 的 CI 全部通過。獨立審查（T184～T186）已完成，最終裁決見 [T186 報告](reviews/20261223-coordinator-claude.md)。
- **第十六輪**（2026-12-24）：第 1～10 節是第十五輪以前的紀錄，保留原樣；第十六輪的結果見第 11 節。

## 1. 環境

| 項目 | 值 |
|---|---|
| 作業系統／硬體 | Windows 10 Home 10.0.19045（AMD64）、6 個邏輯 CPU |
| 後端 | CPython 3.14.9、uv 0.11.32（`UV_OFFLINE=1`、`--no-sync`） |
| 前端 | Node 24.18.1、pnpm 12.30.1、TypeScript 6.0.3（產生器獨立使用 5.9.3） |
| 容器 | WSL Ubuntu 24.04 內的 Docker 29.8.0、Trivy 0.77.0 |

## 2. 關卡結果（T181）

全部在 `0eb787c` 執行，這是審查修正後的最終程式。

| 指令 | 結果 |
|---|---|
| `pytest tests/unit` | 4,701 passed、1 skipped |
| `pytest tests/reference` | 1,515 passed、2 deselected |
| `pytest tests/contract` | 420 passed |
| `pytest tests/integration` | 324 passed |
| `pytest -m exhaustive` | 2 passed（446 秒） |
| `pytest -m perf tests/perf` | 5 passed（424 秒，其他檢查結束後單獨執行） |
| `ruff check .`、`ruff format --check .`、`pyright` | exit 0，pyright 0 錯誤 |
| `corepack pnpm typecheck`、`lint`、`format:check`、`build` | exit 0 |
| `corepack pnpm test` | 666 passed（30 檔；含複審後補的 1 項，補後重跑） |
| `corepack pnpm gen:api` 後比對 | 沒有差異 |
| `corepack pnpm test:e2e` | 54 passed |

- 後端四層合計 6,960 passed。略過的 1 項是既有的 POSIX 檔案權限測試，在 Windows 不適用。
- 審查前在 `ec0220d` 也完整跑過一次，全部通過；上表取代那次的數字。

## 3. 成功標準

下表的測試檔都包含在第 2 節通過的執行中，括號內是收集到的測試數。「—」表示沒有另外的觀察。

| 標準 | 主要證據 | 其他觀察 | 狀態 |
|---|---|---|---|
| SC-001 | `reference/test_bazi_material_cases.py`（108） | 1990-05-15 示範命盤經 API 實際呼叫，四柱、五行、格局、大運相符 | 通過 |
| SC-002 | `unit/bazi/test_tables_basic.py`（352）、`test_relations_tables.py`（332）、`test_shensha_core.py`（303）、`test_shensha_extended.py`（151）、`test_geju_names.py`（285） | — | 通過 |
| SC-003 | `reference/test_bazi_vs_shouxing.py`（14） | 520 組、12 個欄位，0 筆不一致 | 通過 |
| SC-004 | `reference/test_bazi_dayun_reference.py`（171）、`unit/bazi/test_qiyun_conversion.py`（22）、`test_jiaoyun_dates.py`（14） | — | 通過 |
| SC-005 | `reference/test_bazi_dayun_reference.py`、`reference/test_bazi_settings_reference.py`（14） | 2025-01-30 切換年界，年柱與大運方向一起改變 | 通過 |
| SC-006 | `integration/test_bazi_determinism.py`（13） | — | 通過 |
| SC-007 | `unit/bazi/test_undetermined.py`（62）、`contract/test_contract_bazi_partial.py` | 時辰不詳與立春候選經 API 和頁面實際操作 | 通過 |
| SC-008 | `contract/test_contract_bazi_errors.py`（28） | 錯誤碼經 API 逐項呼叫，見第 6 節 | 通過 |
| SC-009 | `integration/test_log_redaction.py`（37） | 走查期間的伺服器日誌，出生日期、性別、偽造 IP 出現 0 次 | 通過 |
| SC-010 | `contract/test_contract_bazi_content.py`（65） | 程式碼審查見 [T184 報告](reviews/20261223-code-claude.md) | 通過（T184 審查確認沒有旺衰、喜忌、吉凶或 LLM 路徑） |
| SC-011 | `perf/test_bazi_latency.py`（2） | p95：冷快取 511.44 ms、熱快取 258.25 ms | 通過 |
| SC-012 | `integration/test_bazi_http_service_parity.py`（7）、`test_http_security.py`（135）、`unit/shared/http/`（128） | 4,096 bytes 回 200、4,097 回 413；八字超限時曆法端點仍回 200 | 通過 |
| SC-013 | `unit/bazi/test_geju_names.py`、`test_geju_zaqi.py`（25）、`test_cong_evaluation.py`（39）、`test_cong_evidence.py`（26）、`test_huaqi_evaluation.py`（20） | — | 通過 |
| SC-014 | `unit/bazi/test_liunian_events.py`（31）、`test_liunian_segments.py`（12） | 2006、1994 年的事件在頁面上相符 | 通過 |
| SC-015 | `frontend/tests/component/`（666，含 `requirements-map.spec.ts`） | — | 通過 |
| SC-016 | `e2e/flows.spec.ts`（17） | — | 通過 |
| SC-017 | `e2e/a11y.spec.ts`（12） | NVDA 四項檢查正常（專案負責人操作，2026-12-23） | 通過 |
| SC-018 | `e2e/responsive.spec.ts`（17） | — | 通過 |
| SC-019 | `e2e/privacy.spec.ts`（1） | 走查時網址、Local Storage、IndexedDB、Cookie、主控台都是空的；Session Storage 只有 vue-router 的捲動位置 | 通過 |
| SC-020、SC-021 | `e2e/content-scan.spec.ts`（7） | 擴充神煞與童子煞的說明文字在頁面上相符 | 通過 |

SC-011 的量測方式是冷、熱快取各 1,000 筆依序請求（seed 20261223）。單筆最長 1,025.82 ms；審查前那次量測的單筆最長是 3,919 ms（冷快取的候選命盤）。回應大小 177～444 KiB，未壓縮。

## 4. 決策驗收（plan「核准條件與驗收項目」）

| 決策 | 證據 | 狀態 |
|---|---|---|
| OD-01 | `unit/calendar/test_jie_interval_at.py`（27）、`unit/bazi/test_dayun_window_bounds.py`（14）、`unit/test_architecture_boundaries.py`（99）；全站契約與 001 凍結回歸在 `tests/contract` | 通過 |
| OD-02 | 兩處 frozen install 與嚴格 peer 列在 `frontend-ci`，並有靜態測試；型別重新產生後沒有差異 | 本機通過，CI 待確認 |
| OD-03 | E2E 沒有第三方請求；1280 px 截圖可見水墨主視覺 | 通過 |
| OD-04 | `unit/test_frontend_container.py`（19）、`unit/shared/http/test_trusted_proxy.py`（23）；容器實測見第 7 節 | 通過 |
| OD-05 | `unit/bazi/test_qiyun_conversion.py`、`test_jiaoyun_dates.py`、`reference/test_bazi_dayun_reference.py` | 通過 |
| OD-06 | 獨立來源為 `lunar_python` 1.5.0；`reference/test_bazi_vs_shouxing.py`（14）逐欄比對 520 組，沒有排除欄位；`test_tools_independence.py` 檢查產生工具不匯入 `hbof` | 通過 |
| OD-07 | 518,400 盤回歸 2 passed；每週排程與手動觸發有靜態測試 | 本機通過，CI 待確認 |
| OD-08 | `unit/shared/http/test_rate_limit.py`（30）、`test_body_limit.py`（21）、`integration/test_http_security.py` | 通過 |

## 5. Red／Green

逐項紀錄在 [tasks.md](tasks.md) 的「Red／Green 紀錄」與各 Phase 紀錄。以下測試沒有真正的 Red，因為行為在寫測試時已經存在：

- T065、T151～T153、T167～T169：首次執行全部通過，或失敗原因是測試自己寫錯。
- T123：E2E 在元件完成後補寫，以暫時的空殼頁觀察失敗。

T151～T153 與 T167～T169 改以植入錯誤確認測試有效，全部抓到（子代理回報）。

## 6. 人工走查（T182）

**API（quickstart §5.1～§5.3）**，以本機後端實際呼叫：

- 示範命盤：庚午 辛巳 庚辰 辛巳；五行 5／35／22.5／52.5／3；七殺格；不入從；大運順行，壬午起 10 步。API 列出 12 筆神煞命中，合併同名後為 8 種，與 quickstart 的「8 項」相符。
- §5.2 的 6 組輸入全部符合預期。
- §5.3 的錯誤碼、4,097 bytes、外部 `Origin` 與限流全部符合預期。

**頁面（§5.4）**，以 `run-dev.mjs` 啟動，用 Chromium 腳本操作：

- 大運 8 步切到 10 步，沒有新的排盤請求。
- 2006 年顯示歲剋日；1994 年顯示日剋歲與反吟。
- 擴充集、童子煞、部分命盤、兩張候選命盤的顯示符合預期。
- 重新整理後，表單與命盤清空。
- 連續切換設定與全鍵盤流程由 E2E 驗證，沒有另外手動操作。

**走查發現並修正**：本機啟動指令缺 `--no-proxy-headers`，偽造的 `X-Forwarded-For` 可以繞過限流。修正後實測回 429。容器映像不受影響。

**NVDA**：專案負責人於 2026-12-23 操作並回報「四項正常」：表單標籤、錯誤宣告、排盤完成提示、四柱表欄列標頭。沒有提供 NVDA 與瀏覽器的版本。

**沒有檢查**：Firefox、Safari、macOS。

## 7. 容器（T180，子代理執行）

- 前端映像建置成功；nginx 由 1.30.6 升級為 1.30.9；Trivy 可修補的 HIGH／CRITICAL 為 0。
- `id -u` 為 101，檔案系統唯讀，`nginx -t` 通過。
- 三個安全標頭在 200、301、403、404、504 都有。
- 經 nginx 排盤回 200；外部 Origin 回 403；偽造的轉送標頭被覆寫。
- 8000 與 8080 當時被其他程式占用，因此用暫時的 port 覆寫執行。

另於 `0eb787c` 重建後端映像，以唯讀檔案系統、無網路、非 root（uid 10001）執行：`calendar_rule_version` 為 1.0.1；`Europe/London` 1944-07-02 00:30 排出丙寅日己亥時；日誌沒有錯誤。前端映像這次沒有重建。

## 8. 依賴稽核

| 範圍 | 結果 |
|---|---|
| 前端正式依賴（`audit --prod --audit-level high`） | 沒有已知漏洞 |
| OpenAPI 產生器（全部依賴） | 沒有已知漏洞 |
| 前端含開發依賴 | 3 則 moderate：`GHSA-g3hv-75wg-m249`、`GHSA-c859-jr93-m5j4`（minimatch）、`GHSA-qxr8-q827-836c`（glob） |

3 則都由 `@vue/test-utils` → `js-beautify` 引入，只用於測試，不進入產品。修補政策的時限只適用 Critical 與 High，因此持續追蹤上游，不強制覆寫版本。2026-12-19 記錄的是 4 則。

| 檔案 | SHA-256 |
|---|---|
| `frontend/pnpm-lock.yaml` | `c761d17bd0e1decb0e897a3a4acfdfdd6dd25f3260e3a7b1732172d12b86adc5` |
| `frontend/tools/openapi/pnpm-lock.yaml` | `b37e53ccd11fa02855631b511c777b6f60b641a9483284066c740eff6bc0f69d` |
| `backend/uv.lock` | `3e839218dd5ad08f3cde374b80e4a46689e7ef07435872beadbdfc709da93e49` |

## 8a. 審查後的修正

T185 初審結論為 FAIL，阻擋項是 QA-001。經負責人 2026-12-23 裁決，以下都在本分支修正，細節見 [tasks.md](tasks.md)「審查後裁決」：

- **QA-001**：標準時偏移改取自 tzdb 原始規則，`CALENDAR_RULE_VERSION` 升為 1.0.1。
- **CODE-001**：交接時刻與時段結束時間改用當地鐘錶時刻，回應增加三個欄位。
- **QA-002、QA-003、CODE-002、CODE-004**：補上回歸測試、表單設定、每週稽核與 E2E 設定。

CODE-003（兩處重複的錯誤轉換）在合併後整理，見 [tasks.md](tasks.md)「合併後收尾」。

## 9. 測試資料（FR-052）

- 交叉比對的 520 組由固定規則產生，來源與規則記在 `bazi_cases_shouxing.provenance.json`。
- 其餘 fixture 是素材案例或合成輸入，由 `reference/test_bazi_fixture_provenance.py`（153）檢查。
- 走查只用素材案例與 quickstart 的輸入。

## 10. 已知限制

- `compose.yaml` 沒有設定 `HBOF_TRUSTED_PROXIES`，經 nginx 的請求共用一個限流額度。只影響本機開發。
- 前端映像的套件版本隨建置日期改變，基底映像由 digest 固定。
- 沒有在 Firefox、Safari 確認瀏覽器是否會記住表單內容。
- 只有 GitHub 能確認：`frontend-ci` 在 Ubuntu 的完整執行、exhaustive 在 CI 的耗時、CodeQL 的 TypeScript 分析。

## 11. 第十六輪（輔助干支與簡化頁面，2026-12-24）

分支 `002-phase14-verification`，最終程式 `4f1c384`。環境同第 1 節。撰寫時尚未推送，也還沒有 CI 結果。後續：已隨 PR #8 合併（2026-12-25）。

### 11.1 關卡結果

| 指令 | 結果 |
|---|---|
| `pytest tests/unit` | 4,907 passed、1 skipped |
| `pytest tests/reference` | 1,565 passed、2 deselected |
| `pytest tests/contract` | 446 passed |
| `pytest tests/integration` | 383 passed |
| `pytest -m exhaustive` | 兩項分開執行，皆 1 passed（282.97 秒、193.50 秒） |
| `pytest -m perf tests/perf` | 5 passed（482 秒，其他檢查結束後單獨執行） |
| `ruff check`、`ruff format --check`、`pyright` | exit 0 |
| `corepack pnpm typecheck`、`lint`、`format:check`、`build` | exit 0 |
| `corepack pnpm test` | 897 passed（34 檔） |
| `corepack pnpm test:e2e` | 72 passed |
| `corepack pnpm gen:api` 後比對 | 沒有差異 |

- 後端四層合計 7,301 passed。略過的 1 項同第 2 節。
- exhaustive 在 `c2ceeee` 執行；`backend/src` 自 `bc2efe4` 起沒有變更，所以沒有重跑。
- 本輪沒有新增或更新依賴，鎖定檔與 `c364dec` 相同，所以沒有重跑第 8 節的依賴稽核。容器也沒有重建。

### 11.2 成功標準

| SC | 證據 | 結果 |
|---|---|---|
| SC-005 | `reference/test_bazi_dayun_reference.py`、`reference/test_bazi_settings_reference.py`，含在 11.1 的 `tests/reference` | 通過 |
| SC-011 | `perf/test_bazi_latency.py`（2），p95：冷快取 633.33 ms、熱快取 288.49 ms。 帶真太陽時旗標的請求各 1,000 筆，p95：冷 431.4 ms、熱 68.2 ms（T222，另以腳本量測） | 通過 |
| SC-015 | `frontend/tests/component/`（897，含 `requirements-map.spec.ts`） | 通過 |
| SC-016 | `e2e/flows.spec.ts`（17） | 通過 |
| SC-017 | `e2e/a11y.spec.ts`（12），收合與展開各掃描一次；獨立 QA 另以 axe 掃描 10 種狀態，0 項違規 | 自動化部分通過；**NVDA 尚未執行（T225）** |
| SC-018 | `e2e/responsive.spec.ts`（17），含全部展開 | 通過 |
| SC-019 | `e2e/privacy.spec.ts`（2），含地名不送出 | 通過 |
| SC-020、SC-021 | `e2e/content-scan.spec.ts`（7），含展開後的內容 | 通過 |
| SC-022 | `unit/bazi/test_auxiliary.py`、`test_auxiliary_partial.py`、`reference/test_bazi_auxiliary_reference.py`：P1–P6、古籍例、720 種組合對手推法、12 種中氣前後各一分鐘；288 組未過中氣的合成輸入與 `lunar_python` 1.5.0（壽星萬年曆）相同 | 通過，限制見 11.4 |
| SC-023 | `integration/test_bazi_round15_baseline.py`：534 組（520＋14）與 `c364dec` 的輸出相同，另驗真實 `is_partial` | 通過 |
| SC-024 | `e2e/simplified.spec.ts`（17）、`component/PlacePicker.spec.ts`、`places.spec.ts` | 通過 |

- SC-023 的基準是系統自身的輸出，只證明舊欄位沒有改變，不證明正確性。主 session 另以 `c364dec` 的原始碼重新產生一次，檔案逐位元組相同。

### 11.3 人工走查與獨立審查

- **走查（T224）**：依 quickstart §5.5 以真實後端操作七項，全部符合。走查在 T227a 之前進行；之後改動的行為由 E2E 與 QA 在實際頁面重測。
- **設計審查（T188、T189）**：首輪 FAIL，修正後 PASS WITH WARNINGS。
- **實作審查（T227）**：code 與 qa 兩位審查者各做首輪、複審、最終確認，皆 PASS WITH WARNINGS，沒有 P0、P1。QA 自行推算核對約 2,500 筆合成請求，沒有不符。最後三項 P3 在 `4f1c384` 修正，由主 session 核對，沒有再送獨立審查。

### 11.4 已知限制

- **身宮古法，以及已過中氣後的命宮與身宮，沒有開源實作可以比對**。這些結果只由手推法、素材案例與古籍例驗證。
- 縣市經度是縣市政府所在地的代表值。採用太陽時間時，縣市內的位置差異可能改變時柱；頁面有說明，也可以自行填寫經度。
- 出生地清單只有台灣 22 縣市；其他地點要在專業設定選時區並填經度。
- 輸入農曆生日時沒有民國年提示（規格只要求國曆）。
- 沒有在 Firefox、Safari、實體手機或螢幕閱讀器測試。200% 縮放以 640 px 視窗模擬。

## 12. 第十七輪：好填的表單與白話對照選項（2026-12-25）

### 12.1 檢查

後端各項在實作完成時（`83b7807`）執行，之後後端沒有變更；前端各項在審查修正全部完成後，由主 session 重跑：

| 指令 | 結果 |
|---|---|
| `pytest`（後端預設四層，含新增的 `test_bazi_option_relevance.py`） | 7,309 passed，1 skipped，7 deselected（perf、exhaustive） |
| `ruff check`、`ruff format --check`、`pyright` | 通過；0 errors |
| `corepack pnpm typecheck`、`lint`、`format:check`、`build` | exit 0 |
| `corepack pnpm test` | 1,231 passed（38 檔） |
| E2E | 113 passed；以暫時設定檔在 8100、4273 埠執行（8000、4173 供負責人使用），其餘與正式設定相同，執行後刪除 |

- 後端程式碼、API 契約與依賴沒有變更，所以沒有重跑 exhaustive、perf 與依賴稽核。`gen:api` 由實作者比對，沒有差異。

### 12.2 成功標準

| SC | 證據 | 結果 |
|---|---|---|
| SC-015 | `frontend/tests/component/`（1,231） | 通過 |
| SC-016、SC-018～SC-021 | E2E（113） | 通過 |
| SC-017 | `e2e/a11y.spec.ts`：收合與兩層展開各掃描 | 自動化部分通過；**NVDA 尚未執行（T245）** |
| SC-024 | `e2e/simplified.spec.ts` | 通過 |
| SC-025 | `component/birthDate.spec.ts`、`birthTime.spec.ts`、`BirthForm.spec.ts` | 通過 |
| SC-026 | `integration/test_bazi_option_relevance.py`、`component/optionRelevance.spec.ts` | 通過 |

### 12.3 走查（T243）

依 quickstart §5.6 以真實後端操作六項，全部符合，沒有頁面錯誤。流派細項在「多列一些」時多出的三項沒有在走查中逐項核對，由 `ExpertSettings.spec.ts` 檢查。沒有在 Firefox、Safari、實體手機或螢幕閱讀器測試。

### 12.4 獨立審查（T244）

code 與 qa 兩位審查者各做三次，報告在 `reviews/20261225-round17-*.md`。

| 次別 | code | qa |
|---|---|---|
| 首輪 | PASS WITH WARNINGS | PASS WITH WARNINGS（P2 兩項、P3 五項） |
| 複審 | PASS WITH WARNINGS（P2 一項、P3 兩項） | PASS（P3 兩項） |
| 最終確認 | PASS（P3 一項） | PASS（P3 兩項） |

- 沒有 P0、P1。除 QA-010 與 QA 的部分改善建議外，問題都已修正。
- 最後兩項 P3（CODE17-011、QA-011）由主 session 核對並重跑測試，沒有再送獨立審查。

### 12.5 已知限制

- 按住滑鼠期間新命盤剛好換上時，命盤內被換掉的控制項收不到那次點擊，要再按一次（QA-010）。
- 離開欄位時版面仍可能上下移動，只保證點擊不落空。
- 沒有在 Firefox、Safari、實體手機、NVDA 或真實的注音輸入法測試。

## 13. 出生時間改為一個時辰選單（T247～T251，2026-12-25）

複審的最後兩項修正完成後，由實作者執行。

| 指令 | 結果 |
|---|---|
| `corepack pnpm typecheck`、`lint`、`format:check`、`build` | exit 0 |
| 元件測試（`vitest run`） | 1,221 passed（38 檔） |
| E2E（Chromium，對最後的 `dist`） | 119 passed；以暫時設定檔在 8100、4273 埠執行，執行後刪除 |

- 後端程式碼、API 契約與依賴沒有變更，所以沒有重跑後端測試。
- 首輪審查：code（P2 一項、P3 三項）與 qa（P2 兩項、P3 兩項）皆 PASS WITH WARNINGS，沒有 P0、P1。修正內容與 Red／Green 見 `tasks.md` 的 T251 紀錄。
- PR #8 的 CI（Linux）第一次執行時，E2E 的 QA-007 失敗：流派細項「桃花、驛馬等從哪一柱找」的選項比選單寬 4 px，Windows 上沒有出現。已把選項中的術語縮短為「年日兩支」。
- 複審：code（P3 兩項）與 qa（P3 一項）皆 PASS。這些 P3（QA-016 與 CODE17-016 是同一項，另有 CODE17-017）已修正，只由主 session 核對，沒有再送獨立審查。
- 幾點幾分沒填完的情形以中文介面的 Chromium 實際打字與刪除檢查。
- **沒有測試**：NVDA（T245）、Firefox、Safari、實體手機。這些瀏覽器的時間欄分格方式可能不同。

## 14. 第十八輪：內容補充（T256～T279，2026-12-25）

分支 `002-content-spec`。後端 `dd241c9`，頁面 `b736006`，審查修正 `460211c`。撰寫時尚未推送，還沒有 CI 結果。後續：已隨 PR #9 合併（2026-12-25）。以下由主 session 重跑。

### 14.1 檢查

| 指令 | 結果 |
|---|---|
| `pytest`（不含 perf、exhaustive），分三組 | 7,574 passed、1 skipped；在 `dd241c9` 執行，之後 `backend/` 沒有變更 |
| `pytest -m perf tests/perf`（單獨執行） | 5 passed |
| `ruff check`、`ruff format --check`、`pyright` | exit 0 |
| `corepack pnpm typecheck`、`lint`、`format:check`、`vite build` | exit 0 |
| 元件測試（`vitest run`） | 1,310 passed（41 檔） |
| E2E（Chromium，對最後的 `dist`） | 139 passed；以暫時設定檔在 8100、4273 埠執行，執行後刪除 |

- 略過的 1 項是只在 POSIX 執行的檔案權限測試。
- 第一次 E2E 因工作目錄沒有星曆檔，後端沒有啟動；放入同一份星曆檔後通過。
- 沒有新增或更新依賴，所以沒有重跑依賴稽核。`exhaustive` 也沒有重跑。

### 14.2 成功標準

| SC | 證據 | 結果 |
|---|---|---|
| SC-011 | `perf/test_bazi_latency.py`，p95：冷快取 811.82 ms、熱快取 364.28 ms，上限 1 秒 | 通過；比第十六輪的 633.33 ms、288.49 ms 慢，沒有分辨是新增內容還是機器負載造成 |
| SC-015、SC-016 | 元件測試與 `e2e/flows.spec.ts`、`e2e/content.spec.ts` | 通過 |
| SC-017 | `e2e/a11y.spec.ts`，收合與展開各掃描；QA 另以 axe 掃描 63 次，0 項違規 | 自動化部分通過；**NVDA 沒有測試** |
| SC-018～SC-021 | `e2e/responsive`、`privacy`、`content-scan` | 通過 |
| SC-024 | `e2e/simplified.spec.ts` | 通過 |
| SC-027 | `unit/bazi/test_seasonal.py`、`test_xiaoyun.py`、`reference/test_bazi_content_reference.py`：Q1～Q8、手抄對照表；小運 240 組與 `lunar_python` 一致 | 通過 |
| SC-028 | `reference/test_bazi_content_reference.py`：立春、中氣、司令界線前後各一分鐘 | 通過 |
| SC-029 | `integration/test_bazi_round15_baseline.py`：534 組不變，基準檔沒有重產 | 通過 |
| SC-030 | `e2e/content.spec.ts`、`component/ChartView.spec.ts` | 通過 |

### 14.3 走查（T278）

由獨立 QA 依 quickstart §5.7 以真實後端操作八項，1280 與 360 px 各一次，全部符合。

### 14.4 獨立審查（T279）

- **code**：後端 PASS，沒有問題；另以自寫程式核對 700 筆隨機出生時刻，沒有不符。頁面 PASS，P3 兩項。
- **qa**：PASS，P3 四項；另以自寫程式核對 597 筆，沒有不符。
- CODE18-001 與 QA18-001～004 已修正。CODE18-002（兩張命盤的流年對齊寫法可以更簡單）功能正確，保留現況。
- **複審**（`460211c`）：qa PASS，五項都已修正，沒有新問題。CODE18-001 也由 qa 複審，code 審查者沒有再看一次。320 px 寬時四柱表有兩處文字超出格子 3～5 px，低於驗收寬度，未處理。

### 14.5 已知限制

- 沒有在 NVDA、Firefox、Safari、實體手機測試；Linux 字型較寬，要看 CI。
- 不支援 `::details-content` 的瀏覽器，兩張命盤的流年明細不會對齊，內容不受影響。

## 15. 第十九輪：柱空亡與十項神煞（T281～T302 走查，2026-12-25）

分支 `002-round19-pillar-shensha`。後端 `fb6c50e`，頁面 `73b3441`，審查修正 `fe1534a`。獨立審查（T302）已通過；PR #10 的 CI 全部通過（`exhaustive` 與另一流程的 `deps` 略過）；專案負責人核准合併（T304），2026-12-25 合併為 `23e40e1`。**NVDA（T303）由負責人決定跳過，未測試。**

### 15.1 檢查

| 指令 | 結果 |
|---|---|
| `pytest`（不含 perf、exhaustive） | 7,830 passed、1 skipped、7 deselected；T296 執行，頁面任務沒有修改 `backend/`，沒有重跑 |
| `pytest tests/perf` | 5 passed；T296 執行，沒有重跑 |
| `ruff check`、`ruff format --check`、`pyright` | 通過；T296 執行，沒有重跑 |
| `corepack pnpm run gen:api` | 重新產生後沒有差異 |
| `corepack pnpm run typecheck`、`build` | exit 0 |
| `corepack pnpm run lint` | exit 0 |
| `corepack pnpm run format:check` | exit 1，只有不進版控的暫時檔 `frontend/tmp/reading.config.ts` 格式不符；排除 `tmp` 後（`prettier --check . '!tmp'`）全部通過 |
| 元件測試（`vitest run`） | 1,349 passed（修正審查意見後）（41 檔） |
| E2E（Chromium，對最後的 `dist`） | 144 passed；以 `tmp/reading.config.ts` 在 18123、14173 埠執行 |

### 15.2 成功標準

| SC | 證據 | 結果 |
|---|---|---|
| SC-001～SC-003、SC-006、SC-023、SC-029 | 後端測試（T296） | 通過；沒有重跑 |
| SC-011 | T296：冷快取 p95 576 ms、熱快取 p95 416 ms，上限 1 秒 | 通過；沒有重跑 |
| SC-015、SC-016 | 元件測試、`e2e/flows.spec.ts`、`e2e/content.spec.ts` | 通過 |
| SC-017 | `e2e/a11y.spec.ts` | 自動化部分通過；**NVDA 沒有測試**（T303） |
| SC-018～SC-021 | `e2e/responsive`、`privacy`、`content-scan` | 通過 |
| SC-031 | `e2e/responsive.spec.ts`：§18.1 開童子煞與 US2 #15，360 與 1280 px | 通過 |

### 15.3 走查（quickstart §5.8）

以真實後端、暫時的 Playwright 腳本操作，360 與 1280 px 各一次，執行後刪除腳本。

| 步驟 | 看到的結果 |
|---|---|
| 1 §18.1 細項 | 列序為長生、自坐、納音、落空亡、柱空亡、神煞；柱空亡為戌亥、申酉、申酉、申酉；大運、流年為「—」 |
| 2 §18.1 神煞 | 年柱有福星，四柱都有德秀，沒有童子煞；表下「落在本柱（不算命中）：華蓋（日柱）、將星（年柱）」；全頁沒有「神煞自坐」 |
| 3 1984-09-17 台北 | 12:00 與 US2 #15 相符，男女的原局神煞相同；14:00 時柱有天官貴人，清單有「依通行表」註記 |
| 4 第四題 | 預設為「多列一些」；改「只列常用的」後擴充項目消失，自坐與柱空亡不變 |
| 5 羊刃改帝旺說 | 顯示「已改 1 項」，甲日的羊刃、飛刃不變 |
| 6 時辰不詳 | 時柱合併為「無法判定（時辰不詳）」；柱空亡只列年、月、日：申酉、辰巳、午未 |
| 7 計入命中 | 將星、華蓋列入神煞列，表下那一行消失，全頁沒有「不算命中」「未計為命中」 |
| 8 360 px | 展開細項後四柱表內外同寬（298 px），沒有左右捲動 |

截圖：360 px 時「落空亡」「柱空亡」各分兩行（落／空亡），沒有壓到年柱；日柱最多 10 筆神煞，都在格內。1280 px 時列名與神煞都在一行內。

### 15.4 已知限制

- 360 px 時日柱神煞多，展開後的四柱表很長（§18.1 開童子煞約 1,140 px）。
- 沒有在 NVDA、Firefox、Safari、實體手機測試；Linux 字型較寬，要看 CI（後續：PR #10 的 CI 在 Linux 通過）。
- NVDA（T303）：專案負責人 2026-12-25 決定跳過（原話「跳過 NVDA，push 開 PR」），本輪**未測試**，T303 不勾選。

## 16. 第二十輪：大運事件、命盤標示與幾點幾分（T308～T331 走查，2026-12-25～26）

分支 `002-round20-chart-details`。後端 `0535783`，頁面 `de24584`，審查修正 `dd6ded2`、`e4634da`。獨立審查與複審（T331）已通過；PR #12 的 CI 全部通過（`exhaustive` 與另一流程的 `deps` 略過）；2026-12-26 合併為 `3bbbbb2`。**NVDA 沒有測試**，SC-017 的這部分未驗證；專案負責人核准設計時已知道。

### 16.1 檢查

以下由主對話執行，後端與前端都是完整的一次。後端在 `de24584` 執行；前端在審查後的修正（T335～T337）完成後重跑。那次修正在後端只改一行測試說明，另外跑過 `ruff` 與該檔。

| 指令 | 結果 |
|---|---|
| `ruff format --check`、`ruff check`、`pyright` | 通過；269 個檔案，pyright 0 錯誤 |
| `pytest tests/unit` | 5,253 passed、1 skipped（只適用 POSIX 的權限測試） |
| `pytest tests/contract` | 485 passed |
| `pytest tests/reference` | 1,678 passed、2 deselected（`exhaustive`） |
| `pytest tests/integration` | 430 passed |
| `pytest tests/perf`、`-m exhaustive` | 本機沒有執行。`perf` 由 PR #12 的 CI 執行並通過；`exhaustive` 只在每週排程與手動觸發時執行。這輪的規則只多一個次數大於 0 的條件 |
| `corepack pnpm run gen:api` | T321 重新產生；差異只有兩處說明文字 |
| `lint`、`prettier --check` | exit 0；兩者都排除不進版控的暫存資料夾 `frontend/tmp` |
| `corepack pnpm run typecheck`、`build` | exit 0 |
| 元件測試（`vitest run`） | 1,446 passed（42 檔） |
| E2E（Chromium，對建置後的頁面） | 158 passed；以暫時的設定檔在 18123、14173 埠執行，避開 8000、4173 |

### 16.2 成功標準

| SC | 證據 | 結果 |
|---|---|---|
| SC-001 | `reference/test_bazi_material_cases.py` | 通過 |
| SC-006 | `integration/test_bazi_determinism.py` | 通過 |
| SC-008 | `contract/test_contract_bazi_errors.py` | 通過 |
| SC-015、SC-016 | 元件測試與 `requirements-map.ts`（FR-089～FR-091 各有一列）；`e2e/flows.spec.ts`、`content.spec.ts` | 通過 |
| SC-017 | `e2e/a11y.spec.ts`，掃描新增展開的幾點幾分、大運事件與名詞說明 | 自動化部分通過；**NVDA 沒有測試** |
| SC-018～SC-021 | `e2e/responsive`、`privacy`、`content-scan` | 通過 |
| SC-023、SC-029 | `integration/test_bazi_round15_baseline.py`：534 組先逐筆檢查藏而不透，再還原次數為 0 的十神比對雜湊；基準檔沒有重新產生 | 通過 |
| SC-024、SC-025 | `e2e/simplified.spec.ts`、`component/birthDate.spec.ts`、`birthTime.spec.ts` | 通過 |
| SC-026 | `integration/test_bazi_option_relevance.py`、`component/optionRelevance.spec.ts` | 通過 |
| SC-030 | `e2e/content.spec.ts` | 通過 |
| SC-032 | 藏而不透：同 SC-023 的 534 組；五行與陰陽對照：`component/labels.spec.ts`；20 種事件的寫法：`component/eventText.spec.ts`；各情境：`e2e/content`、`flows`、`simplified`；版面：`e2e/responsive`；不送出請求：`e2e/simplified`、`flows` | 通過 |

### 16.3 走查（quickstart §5.9）

以真實後端、暫時的 Playwright 腳本操作，360 與 1280 px 各一次，並逐張看過截圖；另以 1600 px 看兩張候選命盤並列。

| 步驟 | 看到的結果 |
|---|---|
| 1 第一次開啟 | 出生時間組只多一行收合的「知道幾點幾分？（選填）」；對照選項只有四題，太陽時間那一題寫「要先在「出生時間」填好幾點幾分，才能換成太陽時間。」 |
| 2 幾點幾分 | 只填「時」就收起再送出：請求數 0，那一行自動展開、焦點在欄位並說明。填 10:30 後選單為巳時；收起後送出，請求為 10 時 30 分 |
| 3 §18.1 四柱表 | 大字與旁邊的五行文字同色。標頭為「2017 起」「2025」；甲陽木、申陽金、乙陰木、巳陰火。造別為「陽男（乾造）」 |
| 4 事件 | 第 3 步甲申恰八筆，與 US10 #12 相同。2024 為「天干相沖：流年甲、年干庚」「天干相沖：流年甲、日干庚」「自刑：流年辰、日支辰」；2025 對大運甲申為六合、三刑（兩兩）、六破，都寫「流年巳、大運申」。童限、全部沒有大運事件。全程沒有新請求 |
| 5 五行、十神、閘門 | 「日主」在金旁；食神、偏財兩列較淡，仍看得清楚；七殺的通根為「年支丁・本氣、月支丙・本氣、時支丙・本氣」，食神、偏財為「—」；從格七道閘門都有名稱 |
| 6 名詞說明 | 「干支關係名詞說明」有十則 |
| 7 1988-04-25 卯時、台中 | 第 4 步庚申寫「沒有與原局的事件。」 |
| 8 化氣與時辰不詳 | 2025-01-30 的化氣八道閘門都有名稱。1996-06-18 時辰不詳，大運事件上方寫「僅依已知的柱判定，未含時柱。」 |
| 9 2024-02-04 時辰不詳 | 兩張各列自己那一步的事件；造別只有一處，寫「男（乾造）」；第 2 步的標頭，交接前為「2043 起」、交接後為「約 2043 起」 |
| 10 只用鍵盤 | 兩種寬度都完成填表、送出、選第 3 步、換 2024 與 2025、展開四個區塊；命盤請求只有一次 |

版面：

- 360、1280、1600 px 都沒有整頁水平捲動。事件只在冒號與頓號之後換行（2006 年的「天剋地沖（歲剋日）：流年丙戌、／日柱庚辰」）。
- 候選命盤並列、細項收合時，兩張四柱表各列的高低差為 0。並列的每一種頁面寬度（848～980、1235～1700 px）都量過，字型分別用 Noto Sans TC、微軟正黑體與 Arial（T335）。只有一張列出大運事件時，下方各區塊仍對齊。

### 16.4 已知限制

- 沒有在 NVDA、Firefox、Safari、實體手機測試；Linux 的字型較寬，要看 CI（後續：PR #12 的 CI 在 Linux 通過）。
- 360 px 時「約 2043 起」分成兩行，文字不超出格子。
- 電腦使用數字特別寬的字型時（以 Verdana 模擬），並列的候選命盤在 848～900、1235～1287、1527～1557 px 仍會換行，兩張表差一行高。（後續：第二十一輪改成逐列同高，已沒有這個差別，見 §17.4。）
- 並列的候選命盤展開細項後，兩張表「落空亡」的行數可能不同，下面的「柱空亡」「神煞」就高低不同。第十九輪就是如此，契約只要求同名區塊的上緣對齊（QA20-005）。（後續：第二十一輪已處理。）
- 瀏覽器整頁縮放 200% 正常。只放大文字到 200% 時有兩點：手機上五行分佈的長條縮到看不見，分數與百分比仍在；「大運」的起運文字在手機上被切掉，只填時辰時，首步交運的時刻在 1280 px 也會。後者是第二十輪之前就有的問題，本輪沒有處理。（更正：這裡寫的範圍太小。第二十一輪重新量過，桌面寬度也會，起運與首步交運幾乎每種寬度都被切掉；手機上還有國曆時刻與版本摘要的設定名稱。第二十一輪已處理，見 research R-45。五行長條縮到看不見的問題還在。）
- 「知道幾點幾分？」收合後看不出已經填了時刻（QA20-003），行為符合已核准的契約。（後續：第二十一輪已處理。）
- 360 px 時閘門 (g) 在「年、日、」之後換行。

## 17. 第二十一輪：三個顯示問題（T339～T346，2026-12-26）

分支 `002-round21-display-fixes`，基準 `dc832db`。頁面 `c574688`，審查修正 `353f125`、`1745b78`。獨立審查與兩次複審（T346）都已通過；PR #14 的 CI 全部通過（`exhaustive` 與另一流程的 `deps` 略過）；專案負責人 2026-12-27 核准合併（T347）。**NVDA 沒有測試**，專案負責人核准時已知道。只改頁面的呈現；後端、契約、型別與命盤數值都沒有改，本機沒有重跑後端測試，由 PR 的 CI 執行。

### 17.1 檢查

以下由主對話執行，前端是完整的一次。

| 指令 | 結果 |
|---|---|
| `corepack pnpm run typecheck`、`build` | exit 0 |
| `lint`、`prettier --check` | exit 0；兩者都排除不進版控的暫存資料夾 `frontend/tmp` |
| 元件測試（`vitest run`） | 1,450 passed（42 檔） |
| E2E（Windows 的 Chromium，對建置後的頁面） | 172 passed；以暫時的設定檔在 18123、14173 埠執行，避開 8000、4173 |
| E2E（Linux 的 Chromium，對同一份建置） | 172 passed。在本機的 WSL（Ubuntu 24.04）執行，瀏覽器版本與字型套件和 CI 相同；那裡沒有後端，改為回放在 Windows 錄下的回應 |
| 送審時新增的 10 項 E2E，改對 `dc832db` 的建置執行 | 10 failed，確認測試抓得到原本的問題 |
| 審查後補的測試，在修正前執行 | 選了交運年的 T341：3 項中 2 項因整頁水平捲動失敗；較寬的日期：兩種寬度都失敗；改排另一個生日：暫時拿掉卸載時的清理後失敗。修正後全部通過 |
| 複審後改寫與補上的測試，在修正前執行 | T341 的 6 項全部失敗：三種命盤與較寬的日期各有拆開的日期時間，例如「1997-08-」「26 18:00」；說明句在 393～450 px、命宮標題在 360 與 375 px 拆開。括號另外失敗一次：「（」和日期時間不在同一個元素裡。修正後全部通過 |

### 17.2 成功標準

| SC | 證據 | 結果 |
|---|---|---|
| SC-033 | 已填的時刻：`component/birthTime.spec.ts`、`e2e/simplified.spec.ts`；逐列同高與放大文字：`e2e/responsive.spec.ts` | 通過 |
| SC-017 | `e2e/a11y.spec.ts`；「完整命盤」收合時的掃描包含「已填」那一句 | 自動化部分通過；**NVDA 沒有測試** |
| SC-015、SC-018、SC-019（回歸） | 元件測試與 `requirements-map.ts`；`e2e/responsive`、`privacy` | 通過 |

### 17.3 走查（quickstart §5.10）

以真實後端、暫時的 Playwright 腳本操作，並看過改前與改後的截圖。

| 步驟 | 看到的結果 |
|---|---|
| 1 已填的時刻（320、360、1280 px） | 填 14:35 後收起，標題旁寫「已填 14:35」，選單為未時；再展開就不寫；改選酉時後收起也不寫。整行不超出表單，高度和原來一樣。全程沒有送出請求 |
| 2 逐列同高 | 1982-02-04（1280、1535 px）與 1984-01-06（880、1280 px），每一步兩張都有的列，高度與上緣都相差 0 px；只打開一張的名詞說明時，只有上緣錯開。關掉兩欄、文字縮回、收起細項後，表格回到該有的高度。改前都展開時，最多錯開 109 px（1982-02-04）與 51 px（1984-01-06） |
| 3 縮到 600 px | 上下排列，各列維持自己的高度 |
| 4 文字放大到 200%（320、360、1280 px） | 起運、首步交運、國曆時刻都看得到全部文字 |
| 5 縮回 100% | 「大運」的截圖和放大前、和改前的建置都逐點相同 |
| 6 較寬的日期（1212 px、平常字級） | Windows：首步交運「2009-05-20 00:00」寫在一行，截圖和改前的建置逐點相同。Linux：分成「2009-05-20」與「00:00」，不蓋到格線；改前最後一個字蓋到格線 |
| 7 選了交運年（360 px、200%） | 整頁不能左右捲動（改前多出 17 px）；起訖時刻各分兩行，清單的編號對齊第一行 |
| 8 句子與標題裡的日期（平常字級） | 393 px 的說明句：改前「（2024-」「02-04 16:27（UTC+08:00）），」，改後「（2024-02-04 16:27（UTC+08:00）），」整個在第二行。375 px 的命宮標題：改前「（2024-02-」「19 12:13）」，改後「（2024-02-19 12:13）」整個在第二行 |

### 17.4 另外量過的

- **平常字級的版面**：逐行文字、逐個區塊比對改前（`dc832db`）與改後（`1745b78`）的建置。共 40 種命盤：9 種情況收合與展開各一次（含打開真太陽時、時辰內遇到中氣交接、三種候選命盤），24 張有幾點幾分而日期各不相同，4 張選了交運年，3 張選了「另外標出整數歲」。19 種寬度（320～1920 px，包含資料格最窄的幾種），Windows 與 Linux 各約 213 萬項。不同的只有下列各項，沒有計畫外的差異：
  - 「知道幾點幾分？」旁新加的那一句。
  - 並列的候選命盤：四柱表的列高，以及因此往下移的內容；左右位置與寬度都沒有變。
  - 原本會拆開日期的三處，整個日期時間改到下一行：候選命盤的說明句（393～450 px）、命宮的節氣標題（320～375 px）、已確定的流年時段（320、346 px）。
  - 命宮的節氣標題，在 Windows 的 389～396 px 原本剛好寫成一行，現在分成兩行，斷在括號前。原本能寫成一行，是因為行末的「）」縮成半形；括號和日期時間放在同一個元素後，就不會縮。
  - 選了「另外標出整數歲」時，57 種命盤與寬度的組合中有 6 種（Linux 有 5 種），「（整歲簡法，只作標籤）」不再從中間斷開。
  - 只在 Linux：資料格最窄的 6 種寬度（346、488、630、826、1060、1212 px），較寬的首步交運由蓋到格線改為換行。
- **較寬的日期**：2006-11-15 與 2015-08-22 兩張命盤，320～1920 px 逐一量 1,601 種寬度。Windows 上，首步交運都寫在一行，也沒有超出格子。Linux 上有 72 種寬度換行，另有一種（838 px）差 0.02 px，仍寫在一行；沒有放得下卻換行的。改前在 Linux 有 73 種寬度超出格子，最多 3 px。
- **日期斷在哪裡**：9 種命盤、22 種寬度，文字 1、1.25、1.5、2 倍，掃過整頁的日期。除了 §17.5 列出的兩處，Windows 與 Linux 都沒有從日期中間斷開的。其中「判定日／有效日」的註記由審查者找到，這 9 種命盤沒有 23 點後出生的。
- **放大文字**：8 種命盤（含打開真太陽時）、21 種寬度，放大到 1、1.25、1.5、2 倍，Windows 與 Linux 上超出資料格或被外框裁掉的文字都是 0 處，整頁也沒有水平捲動。
- **字型**：預設字型、Verdana、Arial 與微軟正黑體，三個候選日期、並列的 101 種寬度，收合與都展開時，各列都相差 0 px。

### 17.5 已知限制

- 沒有在 NVDA、Firefox、Safari、實體手機測試。放大文字是以程式把字級加倍，沒有用瀏覽器的「只縮放文字」實測。
- 只放大文字時，流派細項的下拉選單放不下選到的文字（1.25 倍起；平常字級只有 320 px，差 4～20 px），點開選單才看得到全部。「出生時間」的選單也是，最長的選項是晚子時：1.25 倍時 320～330 px 放不下，1.5 倍時 320～375 px 與約 1000 px 以上，2 倍時 320～465 px 與約 1000 px 以上（QA21-004、QA21-006）。以上改前相同。
- 還有兩處日期會拆開，改前就有，本輪沒有處理（R-45）：
  - 「真太陽時」一格把時刻、總校正與經度寫成一段，平常字級就會拆開日期與時刻，也會拆開「9.8 分」。要重新設計這一格怎麼分行。
  - 23 點後出生、判定日與有效日不同時，「國曆時刻」下方的註記會寫成「判定日 2024-02-10／有效日 2024-」「02-11」。平常字級在 320～326 px；放大文字時較寬的畫面也會，Linux 的 1.5 與 2 倍是多數寬度（CODE21-003）。只有 Windows 的 2 倍、320～335 px 是本輪才開始：改前格子比資料列寬，320 px 時最後一個字被切掉約 2 px；現在格子不超出資料列，文字多換一行。
- 以下在改前就有，本輪沒有處理：版本摘要「時柱的下一組為虛歲 1」的「1」在 21 種寬度中有 15 種單獨落在最後一行；虛歲說明的「）」在兩種情況下單獨落在最後一行；資料格最窄時（例如 346、1212 px），虛歲說明的第一個逗號單獨落在一行；「巳時（當地標準時間）」與「（東八區農曆曆表）」的「）」在 1,601 種寬度中各有 89 種與 56 種單獨落在一行，前者包含 360 px（審查者量測）。

## 18. 第二十二輪：血刃的預設（T349～T354，2026-12-28）

程式碼為工作目錄中尚未提交的第二十二輪修改（分支 `002-classics-tabs-drafts`，基準 `cac54a1`）。以下由主對話在實作完成後重跑。

### 18.1 檢查

| 檢查 | 結果 |
|---|---|
| `ruff format --check`、`ruff check`、`pyright` | 通過，0 錯誤 |
| `pytest tests/unit` | 5,256 通過、1 略過（POSIX 權限，Windows 不適用） |
| `pytest tests/reference` | 1,682 通過、2 項依設定不執行 |
| `pytest tests/contract` | 487 通過 |
| `pytest tests/integration` | 430 通過 |
| 前端 `lint`、`typecheck`、`build` | 通過 |
| 前端 `test` | 42 個檔案、1,451 通過 |
| 前端 `test:e2e`（Windows、Chromium） | 173 通過 |
| `prettier --check` | 有版本控制的修改檔案全部通過。整個目錄執行時，`tmp/reading.config.ts` 有一個警告；它是 2026-12-25 留下、被 git 忽略的暫存檔 |

### 18.2 成功標準

| 標準 | 證據 | 結果 |
|---|---|---|
| SC-001 | `reference/`（示範命盤的血刃，預期值取自 spec US2 #9、#13） | 通過 |
| SC-002 | `unit/bazi/test_shensha_extended.py`（兩種查法的 12 地支全表，預期值取自素材 §11.4） | 通過 |
| SC-023、SC-029 | 第十五輪基準明確帶 `month_branch_common` 後，結果與基準相同；基準檔沒有修改 | 通過 |

### 18.3 走查（quickstart §5.11）

真實後端與建置後的頁面，暫時的 Playwright 腳本，1280 與 360 px 各一次，並看過截圖。

| 步驟 | 看到的結果 |
|---|---|
| 1 §18.1 示範命盤 | 日柱多了血刃，寫「以年支查」「年支版（《星學大成》卷三）」與中性說明；其他神煞不變 |
| 2 「血刃」從哪一柱找 | 選項依序為「年柱（年支版）（預設）」「月柱（月支通行版）」，一開始是年柱 |
| 2 改成月柱 | 送出 1 次請求，血刃消失，其他神煞不變，旁註「已改 1 項」 |
| 2 全部改回預設 | 再送出 1 次請求，血刃恢復，旁註消失 |
| 版面 | 兩種寬度都沒有整頁水平捲動 |

### 18.4 沒有執行

- `perf`、`exhaustive`、相依套件稽核、Gitleaks、Trivy、CodeQL、Docker 與 Linux 上的 E2E，留給 CI。
- NVDA、Firefox、Safari、實體手機。

## 19. 第二十三輪：神煞說明（T358～T362，2026-12-28）

程式碼為工作目錄中尚未提交的修改（分支 `002-classics-tabs-drafts`，基準 `cac54a1`，疊在第二十二輪之上）。19.1 由主對話在實作完成後重跑。

### 19.1 檢查

| 檢查 | 結果 |
|---|---|
| `ruff format --check`、`ruff check`、`pyright` | 通過，0 錯誤 |
| `pytest tests/unit` | 5,256 通過、1 略過（POSIX 權限，Windows 不適用） |
| `pytest tests/reference` | 1,682 通過、2 項依設定不執行 |
| `pytest tests/contract` | 528 通過（含紅線測試 41 項）；審查修正後 620 通過（紅線測試 133 項） |
| `pytest tests/integration` | 430 通過 |
| 前端 `lint`、`typecheck`、`build` | 通過 |
| 前端 `test` | 1,522 通過；審查修正後重跑，數量相同 |
| 前端 `test:e2e`（Windows、Chromium） | 179 通過；審查修正後重跑，179 通過 |
| `prettier --check`（有版本控制與新增的檔案） | 通過 |

### 19.2 成功標準

| 標準 | 證據 | 結果 |
|---|---|---|
| SC-034 文字與紅線 | `backend/tests/contract/test_shensha_notes_redlines.py`；`component/shenshaNotesText.spec.ts` 逐字比對 | 通過 |
| SC-034 開合與請求 | `component/ShenshaNotes.spec.ts`；`e2e/flows.spec.ts` US4 #16～#18 | 通過 |
| SC-020、SC-021 | `e2e/content-scan.spec.ts`，先逐項點開說明 | 通過 |

### 19.3 走查（quickstart §5.12）

實作代理以真實後端與建置後的頁面操作，1280 與 360 px 各一次；主對話看過截圖。

| 步驟 | 看到的結果 |
|---|---|
| 1 展開細項 | 17 項，每項一行，全部收合；兩種寬度都沒有水平捲動 |
| 2 點開兩項 | 六段文字與中性說明；沒有新的請求。寬的區塊小標與內容並排，窄的上下排列 |
| 3 按「全部展開」 | 個別說明仍收合 |
| 5 改一個流派設定 | 重新排盤後全部收合 |
| 4、6 鍵盤與兩張候選命盤 | 沒有手動走查，由 E2E 驗證 |

### 19.4 沒有執行

- NVDA、Firefox、Safari、實體手機。開合狀態只查了瀏覽器的無障礙樹。
- `perf`、`exhaustive`、相依套件稽核、Gitleaks、Trivy、CodeQL、Docker 與 Linux 上的 E2E，留給 CI。
- 003 的共用紅線檢查當時還沒合併；2026-12-29 已執行，見第 20 節。

## 20. 第二十二、二十三輪與 Feature 003 合併（T364，2026-12-29）

把本機的 `main`（`99ec2e3`，含 003 第一階段）併入 `002-classics-tabs-drafts`（`5252086`）之後，在 Windows 10 執行。AI 一律用模擬供應商，沒有使用 API key。

### 20.1 檢查

| 項目 | 結果 |
|---|---|
| 後端 `ruff check`、`ruff format --check`、`pyright` | 通過，0 錯誤 |
| 後端 `pytest`（unit、reference、contract、integration，分五組同時跑） | 23,361 通過、1 略過（只適用於 Linux 的檔案權限） |
| 其中的資料庫測試（臨時 PostgreSQL 16，用完即停） | 三個檔案 113 通過，沒有略過；32 項已計入上一列 |
| 前端 `lint`、`typecheck`、`build` | 通過 |
| 前端 `test` | 1,924 通過 |
| 前端 `test:e2e`（Windows、Chromium） | 199 通過 |

- 資料庫測試第一次有 32 項連線錯誤：預定的連接埠已經被別的程式使用，臨時資料庫沒有啟動。換連接埠後重跑通過，程式沒有修改。

### 20.2 合併結果

| 項目 | 結果 |
|---|---|
| 版本 | 八字規則 `1.5.0`、素材 `2.10.0` |
| 28 份頁面 fixture | 和第二十二輪相比，只差 `material_version` |
| 產生的型別 | `schema.gen.ts` 只差素材版本的說明；`explain.gen.ts` 只差血刃預設的說明 |
| 003 的 `find_redlines` 檢查 40 項說明 | 只有兩處篇名〈論劫煞亡神〉的誤判，已列為例外 |

### 20.3 沒有執行

- CI 還沒有執行。相依套件稽核、Gitleaks、Trivy、CodeQL、Docker 與 Linux 上的測試都還沒有跑，推送到 GitHub 的 `main` 前必須通過。（2026-12-29 補記：PR #16 的檢查全部通過後才合併，見第 21 節開頭。）
- `perf`、`exhaustive`；以真實 AI 重跑 003 的評估題目。血刃的預設改變後，003 的 21 張評估命盤有 7 張交給 AI 的血刃不同，最多少三筆或多兩筆（見 tasks 第二十三輪紀錄），提示詞沒有改。
- NVDA、Firefox、Safari、實體手機。

### 20.4 併入 PR #15 之後重跑（2026-12-29）

003 以 PR #15 合併到 GitHub 的 `main`（`3926d31`），多一個修正提交。併入本分支（`c24e903`）沒有衝突，之後重跑：

| 項目 | 結果 |
|---|---|
| 後端 `pytest`，CPython 3.14.6（和 CI 相同），含資料庫測試 | 23,365 通過、1 略過（只適用於 Linux 的檔案權限） |
| 前端 `test` | 1,924 通過 |
| 前端 `test:e2e`（Windows、Chromium） | 完整執行 197 通過、2 項超過 30 秒的時限；這 2 項單獨重跑都通過 |
| Gitleaks 8.30.1 掃描本分支的全部歷史 | 0 筆 |

- 超時的是同一個測試的兩種寬度（`a11y.spec.ts`「候選命盤的鍵盤操作」，用 Tab 走完整頁）。上一次完整執行各約 19 秒，這次約 32 秒，當時電腦負載高，其他測試也變慢。測試與時限都沒有修改，由 CI 再確認一次。
- 第 20.1 節的結果是在 CPython 3.14.9 執行的。第 20.3 節的 Gitleaks 已在本機執行，其餘項目仍待 CI。

### 20.5 加上免責聲明之後（OD-40，2026-12-29）

在 `5ed0166` 執行。這次只改神煞說明的開頭文字、規則檔的例外、測試與文件，後端產品程式沒有改。

| 項目 | 結果 |
|---|---|
| 後端 `ruff`、`pyright` | 通過，0 錯誤 |
| 後端 `tests/contract` | 682 通過（多一項免責聲明的測試）；其他後端測試沿用第 20.4 節 |
| 前端 `lint`、`typecheck`、`build` | 通過 |
| 前端 `test` | 1,924 通過 |
| 前端 `test:e2e`（Windows、Chromium） | 199 通過，沒有超時 |

- E2E 第一次有 2 項失敗：改完文字後沒有重新建置，測到舊的頁面。重新建置後完整重跑，全部通過。
- 獨立複查 PASS WITH WARNINGS，兩項 P3 都是紀錄，已補上（`reviews/20261229-merge-003-review.md` 第 7 節）。

## 21. 第二十四輪：天官貴人改表與災煞（T372～T374，2026-12-30）

第 20.3 節列為待 CI 的項目，已在 PR #16 執行並通過（`7e6832b`），合併後 `main` 的三個工作流程也通過。

以下在 Windows 10 執行，AI 一律用模擬供應商，沒有使用 API key。

### 21.1 檢查

| 項目 | 結果 |
|---|---|
| 後端 `ruff check`、`ruff format --check`、`pyright` | 通過，0 錯誤 |
| 後端 `pytest`（分四組同時跑，含資料庫測試） | 23,466 通過、3 略過 |
| 略過的 3 項 | 2 項找不到 `pg_dump`，補上路徑後單獨執行通過；1 項是只適用於 Linux 的檔案權限 |
| 其中 003 的 `tests/unit/explain` | 10,105 通過 |
| 前端 `lint`、`typecheck`、`build` | 通過 |
| 前端 `test` | 1,970 通過 |
| 前端 `test:e2e`（Windows、Chromium） | 200 通過 |
| 型別與 fixture 再產生一次 | 內容不變 |

- 前端 `format:check` 在本機會被 `frontend/tmp/` 的一個舊暫存檔擋下；該目錄不進版控，排除後通過。
- 全部檢查之後改了兩處：`panicWords.ts` 的選擇器與 `codes.py` 的說明。改後重跑相關元件測試 172 項、`content-scan.spec.ts` 9 項與 `ruff`，全部通過。
- 臨時 PostgreSQL 16 用完即停。

### 21.2 依 quickstart §5.13 走查

| 步驟 | 看到的結果 |
|---|---|
| 1（1280 與 360 px） | 年柱多了災煞，進階資料寫「以日支查 日支組」；其他神煞不變。說明的六段文字與中性說明完整，樣式和其他項目相同，沒有水平捲動 |
| 2 | 年柱、時柱都有災煞；改成只看年後只剩時柱，六厄也消失；改回後恢復 |
| 3 | 天官貴人都在時柱，分別附戊與丁的註記 |
| 4 | 年柱有災煞，時柱有天官貴人（年日同見、沒有註記）；選「只列常用的」後兩項都消失，核心 7 筆不變 |

### 21.3 成功標準

| 項目 | 證據 | 結果 |
|---|---|---|
| SC-035 天官貴人 240 組與註記 | `unit/bazi/test_shensha_round19.py`（預期值取自素材 §11.4） | 通過 |
| SC-035 災煞 12 × 12 × 三種基準、核心集不輸出、情境 | `unit/bazi/test_shensha_round24.py`；`reference/`（示範命盤）；`integration/test_bazi_ui_fixtures_drift.py`（情境 #15、#16） | 通過 |
| SC-035 其他神煞與第二十三輪相同 | 獨立審查把改版前後的程式各算一次全部 518,400 種四柱，扣除這兩項後完全相同；28 份 fixture 的其他差異只有版本欄位 | 通過 |
| SC-031（改寫：天官改表） | `unit/bazi/test_shensha_round19.py` | 通過 |
| SC-023、SC-029 | 第十五輪基準移除 `zaisha` 後，534 組的結果與基準相同；基準檔沒有修改 | 通過 |
| SC-021 | `component/panicWords.spec.ts`、`e2e/content-scan.spec.ts`（含四柱表的神煞列） | 通過 |
| SC-034 | `contract/test_shensha_notes_redlines.py`；`component/shenshaNotesText.spec.ts` 逐字比對 41 項 | 通過 |

### 21.4 併入 PR #17 之後重跑（2026-12-30）

003 的後續修改以 PR #17 合併到 GitHub 的 `main`（`8c5c10a`，素材 `2.10.1`）。併入本分支（`58f2223`）有 43 個檔案衝突，都是版本號：八字規則取 `1.6.0`、素材取 `2.11.0`，版本沿革兩邊都保留。同時修正獨立審查的 R24-001（`explain/domain/checks.py`）。

| 項目 | 結果 |
|---|---|
| 後端 `ruff check`、`ruff format --check`、`pyright` | 通過，0 錯誤 |
| 後端 `pytest`（含資料庫測試） | 23,631 通過、1 略過（只適用於 Linux 的檔案權限） |
| 前端 `lint`、`typecheck`、`build` | 通過 |
| 前端 `test` | 1,969 通過；比併入前少 1 項，是 PR #17 改寫 `ExplainFindings.spec.ts` |
| 前端 `test:e2e`（Windows、Chromium） | 200 通過 |
| 型別與 fixture 重新產生 | 內容不變 |

- 後端分組執行。003 的整合測試第一次有 1 項收尾錯誤：兩組同時使用同一個臨時資料庫的帳號，刪除帳號時互相卡住；單獨重跑通過，程式沒有修改。
- 複查後 `checks.py` 又收窄一次（R24-003，多 4 項測試）。每次修正 `checks.py` 之後，都重跑會用到它的測試：`unit/explain`（最後一次連同 003 的契約測試 10,286 通過）與 003 的整合測試（999 通過）；`unit/scripts` 在第一次修正後重跑。其餘結果沿用修正前的執行。

### 21.5 沒有執行

- `perf`、`exhaustive`、相依套件稽核、Trivy、CodeQL、Docker 與 Linux 上的測試，留給 CI。
- 付費的 AI 評估（OD-45）；NVDA、Firefox、Safari、實體手機。

## 22. 第二十五輪：大運、流年移出四柱表（T378、T379，2026-12-30）

範圍：只改前端的呈現與文件。後端、契約、fixture、規則版本與素材版本不變，所以沿用第 21 節的後端結果，沒有重跑。這一點只適用於 `dc29bf9`；併入 PR #18 之後全部重跑，見第 22.5 節。

### 22.1 檢查

| 項目 | 結果 |
|---|---|
| 前端 `lint`、`typecheck`、`build`、`prettier --check` | 通過 |
| 前端 `test` | 2,019 通過（55 檔） |
| 前端 `test:e2e`（Windows、Chromium） | 209 通過 |
| 新測試套在改版前的程式（`32f99f4`） | 元件測試 101 項失敗；挑 21 項 E2E，20 項失敗。分類見 `tasks.md` 的 T378 紀錄 |

- 子代理第一次跑的 E2E 作廢：003 的工作同時使用 8000 與 4173 埠，頁面可能連到另一邊的後端。之後兩邊約定輪流使用。上表是審查意見修正之後單獨跑的整套結果；修正前也跑過一次整套，207 項通過，之後多 2 項是檢查區塊不重疊。
- 測試找到的問題：日主無法判定時，文字放大到兩倍，「無法判定」與原因在 320、360 px 超出格子，整頁也能左右捲動。修正後重跑通過。平常大小的排版不變，只有 320 px 且日主無法判定時，名稱與內容的間距少 2 px，讓四個字放得下（R25-005）。
- 檢查區塊不重疊的新測試：把並列時共用的列數各減 1，4 項全部失敗；還原後通過。

### 22.2 依 quickstart §5.14 走查

以端對端測試逐項對應；電腦與手機的畫面另以截圖看過，沒有另外手動操作。

| 步驟 | 對應的測試 | 結果 |
|---|---|---|
| 1. 四柱表只有四柱、當步大運與流年、神煞一串 | `flows.spec.ts`、`content.spec.ts` | 相符 |
| 2. 2027 年寫「此年換運」、選童限；四柱表不變、不送出請求 | `flows.spec.ts` | 相符 |
| 3. 全部展開後沒有「擴充」與「核心集」 | `content-scan.spec.ts` | 相符 |
| 4. 兩張候選命盤左右對齊 | `responsive.spec.ts` | 相符 |
| 5. 320、360 px 與文字放大到 200% | `responsive.spec.ts` | 相符 |

### 22.3 成功標準

本輪有關的項目如下，其餘沿用第 21.3 節與先前各輪。

| 項目 | 證據 | 結果 |
|---|---|---|
| SC-017 | `e2e/a11y.spec.ts`（六種狀態的 axe 掃描、鍵盤流程、新區塊的名稱與標題層級） | 自動檢查通過；NVDA 未測 |
| SC-018 | `e2e/responsive.spec.ts`（360、1280 px 的主要狀態） | 通過 |
| SC-020、SC-021 | `e2e/content-scan.spec.ts`、`component/panicWords.spec.ts`、`component/ShenshaList.spec.ts` | 通過 |
| SC-030 | `e2e/content.spec.ts`（首次顯示的標題與內容，含新區塊） | 通過 |
| SC-032 | `component/CurrentLuck.spec.ts`、`e2e/flows.spec.ts`（五行、陰陽、年份；改選不送出請求） | 通過 |
| SC-033 | `e2e/responsive.spec.ts`（文字放大到 200%；並列的四柱表逐列同高） | 通過 |

### 22.4 沒有執行

- NVDA、Firefox、Safari、實體手機。

### 22.5 併入 PR #18 之後重跑（2026-12-30）

003 的健康提醒以 PR #18 合併到 GitHub 的 `main`（`251c676`），併入本分支（`fa3b536`）沒有衝突。

| 項目 | 結果 |
|---|---|
| 後端 `ruff check`、`ruff format --check`、`pyright` | 通過，0 錯誤 |
| 後端 `pytest`（含資料庫測試，分三組） | 25,242 通過、1 略過（只適用於 Linux 的檔案權限） |
| 前端 `lint`、`typecheck`、`build`、`prettier --check` | 通過 |
| 前端 `test` | 2,039 通過（55 檔） |
| 前端 `test:e2e`（Windows、Chromium） | 211 通過 |
| 型別重新產生 | 內容不變 |

前端各項在修正四柱表的列名之後執行（Codex 的審查意見，見 `tasks.md`）：

- 問題：容器寬 480 px 以下，文字放大到兩倍時，列名超出格子 22 px；時辰不詳時，時柱欄也超出。`main` 已有這個問題。
- 修正後，320、360 px 配 1、1.5、2 倍的完整命盤與時辰不詳，看得見的文字都在格子內。
- 文字 1 倍時，四張命盤在 320～1280 px 的六種寬度，各元素的位置與修正前相差不到 0.05 px。
- E2E 的 `cutTexts` 加上四柱表的每一格；在修正前的程式上失敗。

## 23. 第二十六輪「日主有哪些支撐」（T384～T388，2027-01-01）

`002-round26-strength-facts`，基準與遠端 main 均為 `76155cb`。限前端，沿用後端與規則版本。以下指令在 `frontend/` 以 Node 24.18.1、pnpm 12.30.1 執行，本機 Windows、Chromium，AI 為 mock。

| 指令（前綴 corepack pnpm） | 結果 |
|---|---|
| `test --maxWorkers=3` | exit 0，56 檔 2,080 通過。Red 與七檔重跑見 tasks T386、T387 |
| `test --maxWorkers=4` | exit 0，56 檔 2,083 通過。再加上休、囚兩句逐字比對和整個月柱缺失的合成回歸。另跑 DayMasterSupport.spec.ts，40 通過 |
| `run test:e2e --workers=4` | exit 0，214 通過，含 SC-017、SC-018、SC-020、SC-036 |
| `lint`、`typecheck`、`build` | 均 exit 0。初次 lint 指出預覽腳本及 template 換行，移出暫存腳本並修正排版後重跑 lint 通過 |
| `gen:api` | 002、003 重新產生，git diff --exit-code -- src/api 無差異 |
| `audit --prod --audit-level high`、`--dir tools/openapi audit` | 均 exit 0，未報告已知漏洞 |
| `format:check` | 本機 exit 1，唯一差異為原有且 Git 忽略的 tmp/reading.config.ts，未修改。另以 `exec prettier --check --ignore-path ../.gitignore --ignore-path .prettierignore .` 通過。將 git ls-files --cached --others --exclude-standard 的 248 個前端檔案複製到暫存目錄，用同一版 prettier --check . 再驗，exit 0 |

- SC-036 的獨立查表只取四柱與藏干順序，28 份 fixture 共 30 張命盤全數相符。五個狀態與十個十神逐項驗，固定文案、未知原因、缺柱與專氣另測。
- quickstart §5.15 以暫存 Playwright 腳本操作本機建置與後端，首次截取候選圖超出視窗，修正截圖座標範圍後重跑 1 通過。辰月顯示 1 處根、2 個幫手、3 處印星與月干丙七殺。巳月兩處根切換書本版後從中氣變成餘氣。時辰不詳顯示缺柱與「已知的柱裡沒有」。立春兩張分列幫戊土與不幫戊土，下一區塊對齊。截圖留在本機 tmp/round26/。
- 瀏覽器測試核對開合無請求、鍵盤操作、展開名詞後 axe、320／360／1280 px 及文字放大兩倍。本機未執行 NVDA 與後端全套測試。T390 已於 2027-01-01 核准，合併以 GitHub CI 全部通過為條件。
- T389 獨立審查已完成。[code 初審](reviews/20270101-code-codex.md) 的兩項 P2 已修正，[複審](reviews/20270101-code-codex-2.md) 與 [QA 審查](reviews/20270101-qa-codex.md) 均 PASS。QA 另跑七檔 489 項通過。
