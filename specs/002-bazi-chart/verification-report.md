# 驗證報告：八字排盤（002-bazi-chart）

- 任務：T183。日期：2026-12-23。分支：`002-phase10-polish`。
- 原則：只記錄實際執行的指令與輸出。沒有執行或沒有完成的項目照實標示。
- **合併**：PR #5 於 2026-12-23 合併到 `main`（T187），PR 與合併後 `main` 的 CI 全部通過。獨立審查（T184～T186）已完成，最終裁決見 [T186 報告](reviews/20261223-coordinator-claude.md)。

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
