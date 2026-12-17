# code 審查報告：001-calendar-foundation（共用曆法基礎層）

## 1. 審查資訊

| 項目 | 內容 |
|---|---|
| 角色 | code（tasks T169） |
| 審查 agent | Claude Code（claude-opus-5-5） |
| skill 版本 | sdd-review 1.0.0 |
| 專案設定檔 | 無（`docs/review-profile.md`、`.review-profile.md` 皆不存在；負責人 2026-12-15 決定暫不建立，plan「後續追蹤」）。暫用設定見下 |
| 日期 | 2026-12-17 |
| Feature | `specs/001-calendar-foundation/` |
| Commit | `53a6f44b22d3b24475eac275fd011cc428745459`（分支 `001-phase9-review`）；未提交變更：無（`git status --short` 為空） |
| 比較基準 | `git merge-base HEAD main` = `43455ada347c9d33d67eb593666273aaf1cd53cc`；`git diff --stat main...HEAD`：186 files, +45,993／−218（13 個 commit，`dd0286c`…`53a6f44`） |
| 涵蓋 task | T003–T168 中標 `[X]` 者（178 項，含 T099 補正、T124 追補）；T164 未勾選（未執行，見 §6） |
| 不在範圍 | 前端（本 Feature 無）；容器建置與 CI 實際執行（本機無 Docker、repo 無 remote，屬已知事實）；QA／資安滲透測試（T170 另行）；未逐檔細讀全部 74 個測試檔與 8 個 fixture 產生腳本（以抽查＋實跑為主） |
| 上一輪報告 | 無（首次 code 審查；未先讀其他 agent 對同一範圍的報告） |

**暫用專案設定**（依 `references/project-profile-template.md` 自行整理）：

- SDD 框架：Spec Kit（`.specify/`）；技術棧檢查清單：`python-fastapi`（無前端、無 LLM）。
- 必讀：`AGENTS.md`、`.specify/memory/constitution.md` v2.0.0、`spec.md`、`plan.md`、`tasks.md`、`data-model.md`、`research.md`、`contracts/openapi.json`、`contracts/python-interface.md`、`專案素材/li-fa-he-xin.md`、`ba-zi-kai-fa-zi-liao-gui-ge-shu.md`（v2.1.1）。
- 可執行：`backend/` 下 `.venv/Scripts/ruff.exe`、`pyright.exe`、`python -m pytest -p no:cacheprovider`（測試內建網路封鎖）；拋棄式腳本放系統暫存資料夾。
- 禁止：修改任何專案檔案、`git` 狀態變更、連網下載、Docker（未安裝）。
- 報告位置：`specs/001-calendar-foundation/reviews/`，檔名依 skill 規則 `<YYYYMMDD>-code-claude.md`。

## 2. 審查摘要

本次審查 Feature 001 全部實作（`backend/src/hbof/**` 約 7,400 行產品碼、74 個測試檔、CI／Docker 設定）與 constitution、spec、plan、contracts、data-model、research、tasks 的符合性。實跑全套測試 3,103 passed、ruff／format／pyright strict 全綠，並以獨立撰寫的拋棄式腳本對 US1–US5 驗收情境、DST／偏移變更窗口、國際換日線真太陽時、範圍端點、跨 `PYTHONHASHSEED` 確定性與 HTTP 安全層逐項重現，結果全部符合 spec 與素材（例：§19 案例、阿哲 1996-06-18、2025 閏六月 07-25 起、首爾 −32.0／烏魯木齊 −129.6／Apia −27.0 分鐘）。架構分層、領域純度、錯誤不回顯、日誌白名單、限流與反代理防偽皆有效。未發現 P0／P1；主要問題是 2026-12-17 數項負責人決議只寫入 data-model／research／tasks，未回寫 spec 與 plan，使 spec FR-008／FR-022／FR-030 的字面要求與實作行為不一致（P2）。另 CI 與容器從未實際執行，屬合併前（T172）必須補齊的已知缺口。

**結論：PASS WITH WARNINGS**

| P0 | P1 | P2 | P3 | 待確認 |
|---|---|---|---|---|
| 0 | 0 | 1 | 2 | 0 |

## 3. 問題清單

### CODE-001 [P2] 2026-12-17 負責人決議改變 spec 層級行為，但未回寫 spec.md 與 plan.md

- **證據等級**：已重現（行為）／程式碼確認（文件）
- **類型**：缺陷（可追蹤的文件不一致）
- **位置**：
  - `backend/src/hbof/calendar/domain/solar_terms.py:14-16, 88-94`（「該年立春」＝UTC+8 公曆年）
  - `backend/src/hbof/calendar/application/service.py:790-797`（`_reference_lichun`）、`:999-1007`（窗口以 UTC+8 元旦切段）、`:1141`（`is_after_lichun` 不唯一時為 `null`）
  - `backend/src/hbof/calendar/data/local_lunar_table_regions.py:16`（`ROK` 於 `1.0.0` 內加入）
  - `specs/001-calendar-foundation/data-model.md:389`、`research.md:366-367`、`tasks.md` Red／Green「T099 補正」「T124 追補」列
- **對應規範**：constitution 原則 I（「上下游文件或實作出現矛盾時，`MUST` 先釐清並更新上游文件」；權威順序 constitution ＞ spec ＞ plan ＞ tasks ＞ code）、spec FR-008、FR-022、FR-030
- **描述**：2026-12-17 負責人核准的三項決議只記在下游文件，spec.md 與 plan.md 對 2026-12-17 的引用數皆為 0（`grep -c 2026-12-17` → `plan.md:0`、`spec.md:0`，data-model 4、research 11、tasks 98）：
  1. FR-008「該年立春」改定義為「絕對時刻換成 UTC+8 後的公曆年之立春」（spec 未定義此詞）。
  2. 等級 B／C／D 窗口跨 UTC+8 元旦時 `is_after_lichun` 為 `null`、列入 `undetermined_fields`，但「不另附限制說明代碼」（data-model:389）。spec FR-022 要求「不能判定的欄位標示為不可判定，**並說明缺少什麼**」，FR-023／data-model §1.5 的其餘不可判定欄位都有對應 `Limitation`，唯獨此欄位沒有。
  3. `ROK` 加入「當地曆表可能不同」清單而不升規則版本（research:366-367，理由為 `1.0.0` 未發布）；spec FR-030 規定「規則、預設值或敏感區間變更 `MUST` 升規則版本號」，沒有「未發布可不升」的例外。
- **發生條件**：任何 UTC+8 以西時區在 12-31／01-01 的等級 B／C／D 查詢（第 2 點）；閱讀 spec 判斷行為的下游模組或審查者（第 1、3 點）。
- **實際影響**：計算結果本身正確、確定且經負責人同意；但以 spec 為準的驗收或下游模組（002 八字）會依 spec 字面預期不同行為（例如期待每個 `null` 欄位都有限制說明），而 spec 的權威高於 data-model，形成「依 spec 判定則實作不符」的狀態。
- **證據**：拋棄式腳本以真實 service 重現（等級 C，`America/New_York` 2023-12-31）：
  `undet ('hour_pillar', 'is_after_lichun', 'shichen')`、`lim ['HOUR_UNKNOWN', 'LATE_ZI_ADVANCE_POSSIBLE']`；`Etc/GMT+12` 2100-12-31 等級 C 結果相同。等級 A 同日 12:00 → `is_after_lichun False`（依 2024 立春）、年柱 癸卯，符合 data-model 定義。
- **改善方向**：由負責人核准後，在 spec 補「Clarifications Session 2026-12-17」：(a) FR-008 定義「該年立春」＝UTC+8 公曆年；(b) FR-022 明列 `is_after_lichun` 的例外（或改為新增一個限制說明代碼，則需改 data-model／契約）；(c) FR-030 註明「首次定版前的規則資料調整不升版」或改為升版。plan.md 依既有慣例新增「2026-12-17 決議」表，連同 python-interface 的 `rule_manifest`／`warm_up`／`settings` 型別決議一起登錄。

### CODE-002 [P3] 模組邊界 lint 只封鎖 `domain`／`astronomy`／`timezone`，`application`、`data` 等內部子套件可被下游模組直接匯入

- **證據等級**：已重現
- **類型**：風險
- **位置**：`backend/pyproject.toml:65-68`
- **對應規範**：`contracts/python-interface.md` §1（「其他模組 `MUST` 只從 `hbof.calendar` 匯入，`MUST NOT` 匯入 `hbof.calendar.domain`、`.astronomy`、`.timezone` **等內部子模組**」）；constitution 原則 VIII
- **描述**：`banned-api` 只列三個子套件；`tests/unit/test_architecture_boundaries.py` 也只檢查 domain 純度與 skyfield 位置，沒有檢查「calendar 以外的模組」的匯入。`hbof.calendar.application.service`（`CalendarTables`、`AstronomicalEventsProvider`、`EphemerisEventsProvider`）與 `hbof.calendar.data` 不受限制。
- **發生條件**：Feature 002 起新增的 `hbof.bazi`／`hbof.ziwei` 匯入 `hbof.calendar.application.*` 或 `hbof.calendar.data.*`。
- **實際影響**：目前沒有下游模組，影響為潛在；一旦發生，下游可繞過 `CalendarService` 的驗證與快取鎖，直接操作內部表格，違反單一入口約定而 CI 不會攔下。
- **證據**：在暫存資料夾以專案設定執行 `ruff check --config backend/pyproject.toml --select TID251`：`from hbof.calendar.domain.models import GanZhi`、`import hbof.calendar.timezone.resolver` 被攔下，`from hbof.calendar.application.service import CalendarTables` **未被攔下**（3 個錯誤，缺第 3 行）。
- **改善方向**：在 `banned-api` 加入 `hbof.calendar.application`、`hbof.calendar.data`（`hbof.calendar.api` 只允許 `hbof.main`，可用 per-file-ignores 放行），並在架構測試加一條「`hbof/` 下 calendar 以外的套件只匯入 `hbof.calendar` 與 `hbof.calendar.api`（限 main）」的 AST 檢查。

### CODE-003 [P3] 驗證與任務紀錄有過時或殘留內容

- **證據等級**：程式碼確認
- **類型**：建議
- **位置**：
  - `specs/001-calendar-foundation/verification-report.md:5`（「分支 `001-phase8-polish`…Phase 8 變更尚未提交」）、`:29`（3100 passed；目前全套為 3103，見 §5）
  - `specs/001-calendar-foundation/tasks.md:700`、`:706`、`:1049`（仍寫「T139 中研院人工查核另行追蹤／仍待完成〔未勾選〕」，但 `:699` T139 已 `[x]` 並記錄完成）
  - `specs/001-calendar-foundation/tasks.md:1053`（Red／Green 表殘留空白樣板列 `| T150 | | | | T154 | | |`）
- **對應規範**：constitution 原則 V「驗證誠信」、開發流程第 5 點；tasks「Red／Green 紀錄（不得捏造）」
- **描述**：Phase 8 commit 與 ROK 修正後，驗證報告的分支、提交狀態與測試數未更新；T139 狀態在三處互相矛盾；表尾有一列看似「T150→T154 尚未填寫」的空白列，但同表上方已有完整的 T150／T154 紀錄。
- **發生條件**：T172 合併核准時以這些文件核對狀態。
- **實際影響**：不影響程式；但合併關卡的核對者可能誤判 T139 未完成或 T150 沒有 Red 紀錄。
- **改善方向**：驗證報告補記目前 commit、分支與 3103 passed；刪除 T140／T142／Red-Green T142 列中「T139 另行追蹤」的過時語句（或改為「已於 2026-12-17 完成」）；刪除第 1053 行空白樣板列。

## 4. 審查內容

### 4.1 功能符合性（AC 對照）

狀態欄的「完成」表示：有實作、有對應測試且全套測試通過；標「★」者另經本審查以獨立拋棄式腳本重現（非專案測試）。

| AC | 實作位置 | 測試位置 | 狀態 |
|---|---|---|---|
| US1 #1、#2 立春前後節區間、絕對時刻 | `domain/solar_terms.py`、`service.py:_solar_state` | `reference/test_material_tz_cases.py`（`test_us1_1`、`test_us1_2`） | 完成 ★ |
| US1 #3、#4 節／中氣 ±1 分鐘 | `solar_terms.py:jie_interval_at`、`is_at_or_after` | `reference/test_boundaries_jie_reference.py`（SC-001 抽樣）、`test_boundaries_pillars_reference.py`（2,412 節全範圍） | 完成 |
| US1 #5、#6 1979 DST、1940 東九區 | `timezone/resolver.py` | `test_material_tz_cases.py`、`unit/calendar/test_timezone_resolver.py` | 完成 ★（07:30 → 標準 06:30；1940 → +09:00） |
| US1 #7 不同時區同絕對時刻 | `solar_terms.py`（只比絕對時刻） | `test_material_tz_cases.py`（`test_us1_7` ×2） | 完成 |
| US1 #8 年度 24 節氣 | `service.solar_terms`、`router.get_solar_terms` | `contract/test_contract_solar_terms.py`、`reference/test_solar_terms_reference.py` | 完成 |
| US2 #1 §19 案例 1–6（案例 4 v2.1.1） | `domain/sexagenary.py`、`shichen.py` | `reference/test_material_bazi_cases.py`、`test_material_vs_independent.py` | 完成 |
| US2 #2 日柱錨點 | `sexagenary.day_ganzhi` | `test_material_bazi_cases.py`、`unit/calendar/test_sexagenary.py` | 完成 |
| US2 #3 不進日／次日日干 | `shichen.judge_shichen` | `test_material_bazi_cases.py`、`unit/calendar/test_shichen.py` | 完成 ★（甲辰日 甲子時／丙子時） |
| US2 #4、#5 六個時刻、時辰交界 | `shichen.py` | `test_material_bazi_cases.py`、`test_boundaries_pillars_reference.py` | 完成 |
| US2 #6 年界並列（含春節在立春後） | `service._grade_a_result`（`YearPillarByBoundary`） | `test_material_bazi_cases.py`（`test_us2_6` ×2） | 完成 ★（2025-01-30 甲辰 丁丑／乙巳） |
| US2 #7 預設設定列出 | `domain/settings.py` | `test_material_bazi_cases.py`、`unit/calendar/test_settings.py` | 完成 |
| US3 #1 阿哲等級 C | `service._window_result`、`domain/data_quality.py` | `reference/test_material_partial_cases.py` | 完成 ★（丙子 甲午 丙戌、農曆五月初三、`LATE_ZI_ADVANCE_POSSIBLE`） |
| US3 #2 立春交接日兩組候選 | `service._candidates` | `test_material_partial_cases.py` | 完成 ★ |
| US3 #3 等級 B 時辰內跨節 | `_solar_pieces`、`_candidates` | `test_material_partial_cases.py`（×2） | 完成 ★（申時跨立春兩組候選；採農曆年界時頂層年柱癸卯保留） |
| US3 #4 子時未指明 | `service._require_zi_part` | `test_material_partial_cases.py`、`unit/calendar/test_input_validation.py` | 完成 |
| US3 #5 等級 D | `grade_of`、`_civil_date` | `test_material_partial_cases.py` | 完成 ★ |
| US3 #6 邊界旗標與受影響欄位 | `domain/flags.py` | `test_material_partial_cases.py`、`unit/calendar/test_flags.py` | 完成 |
| US4 #1 2025 閏六月 | `domain/lunar_builder.py`、`lunar_calendar.py` | `reference/test_material_lunar_cases.py` | 完成 ★（閏六月初一 2025-07-25） |
| US4 #2 往返一致 | `service.gregorian_to_lunar`／`lunar_to_gregorian` | `reference/test_lunar_daily_reference.py`（73,414 天雙向） | 完成 |
| US4 #3、#4 大小月、近午夜朔（含覆寫） | `lunar_builder.py`、`data/lunar_authority_overrides.csv`（4 列，T140 逐列核准） | `test_material_lunar_cases.py`、`test_lunar_daily_reference.py` | 完成 |
| US4 #5 不存在的農曆日期 | `lunar_calendar.to_gregorian`、`service._check_lunar_syntax_input` | `test_material_lunar_cases.py`、`unit/calendar/test_lunar_conversion_service.py` | 完成 |
| US4 #6 農曆輸入同一路徑 | `service._civil_date`、`_lunar_civil_date` | `unit/calendar/test_lunar_input_path.py` | 完成 ★（農曆癸卯十二月三十 23:30 → 甲辰日 甲子時） |
| US4 #7、#8 當地曆表旗標、非東八區基準 | `data/local_lunar_table_regions.py`、`settings.py` | `test_lunar_conversion_service.py`、`unit/calendar/test_flags.py` | 完成（見 CODE-001 第 3 點的程序問題） |
| US5 #1 經度修正量 | `domain/true_solar_time.py` | `reference/test_material_tst_cases.py` | 完成 ★（+6.4、−32.0、−129.6 分鐘） |
| US5 #2、#3 校正不影響節氣、依校正後時刻定時辰 | `service._grade_a_result` | `test_material_tst_cases.py` | 完成 |
| US5 #4 缺經度／等級 B–D | `service._validate_birth_moment`、`_window_result` | `test_material_tst_cases.py`、`unit/calendar/test_true_solar_time.py` | 完成 ★ |
| US5 #5 DST 期間 | `true_solar_time_applied`（以標準時刻為基準） | `test_material_tst_cases.py` | 完成 |
| US5 #6 真太陽時敏感旗標 | `flags.true_solar_time_sensitive` | `test_material_tst_cases.py`（×3） | 完成 ★ |
| Edge：跨午夜真太陽時、換日線 | `true_solar_time.longitude_correction_seconds` | `unit/calendar/test_true_solar_time.py` | 完成 ★（00:10 −15 分 → 進一日日柱不變／不進日為前一日；Apia −27.0） |
| Edge：B/C/D 窗口遇 DST／偏移變更／空集合 | `resolver.resolve_clock_window`、`data_quality.window_dates` | `unit/calendar/test_data_quality.py`、`test_candidates.py`、`test_limitations.py` | 完成 ★（1979-07-01 早子時空集合 → `CAL_NONEXISTENT_LOCAL_TIME`；1979-09-30 晚子時、1979-08-15、Sydney 2024-02-10、1945-09-21、St_Johns 2010-11-07、Apia 2011-12-30 皆符合 FR-022） |
| Edge：範圍端點 | `service.GREGORIAN_YEARS`、`_calendar_holding` | `test_material_bazi_cases.py`、`test_boundaries_jie_reference.py` | 完成 ★（2100-12-31 23:30、1900-01-01、UTC+14／UTC−12 端點） |
| FR-031／SC-007 錯誤碼矩陣 | `domain/errors.py`、`shared/errors.py` | `contract/test_error_code_matrix.py`（53 列、21 碼） | 完成 |
| FR-032／SC-008 日誌與錯誤不含個資 | `shared/logging.py`、`access_log.py`、`errors.py` | `integration/test_log_redaction.py` | 完成 ★（未知欄位名 → `body.<unknown>`、未知設定鍵 → `<unknown>`） |
| FR-033／FR-034／SC-010 單一實作、parity | `hbof/calendar/__init__.py`、`api/router.py` | `unit/calendar/test_public_interface.py`、`integration/test_http_service_parity.py` | 完成 |
| FR-035 限流、CORS／Origin、TLS、Body 上限 | `shared/http/*`、`main._middleware` | `integration/test_http_security.py`、`unit/shared/http/*` | 完成 ★ |
| FR-036 契約 | `api/schemas.py`、`main._install_contract_openapi` | `contract/*`（`app.openapi()` 與 `contracts/openapi.json` 0 差異） | 完成 |
| SC-001／SC-002／SC-005 參考比對 | `astronomy/events.py`、`lunar_builder.py` | `reference/*`（fixture 由禁止 import `hbof`／`skyfield`／`jplephem` 的獨立工具產生，`test_tools_independence.py` 強制） | 完成 |
| SC-004 確定性 | 全管線 | `integration/test_determinism.py` | 完成 ★（4 個 `PYTHONHASHSEED` 下 7 組輸入序列化雜湊相同） |
| SC-009 p95 < 1 秒 | 年度快取＋向量化求根 | `perf/test_latency.py` | 完成 ★（本機冷快取 p95 384–389 ms，見 §5） |

未實作或部分實作的 AC：無。

### 4.2 Backend 審查

- **分層與純度**：`calendar/domain/**` 只依賴標準庫與自身模型，沒有 FastAPI／Skyfield／zoneinfo／時鐘／環境變數；由 `tests/unit/test_architecture_boundaries.py` AST 掃描強制（含合成違規片段自我檢查）。Skyfield 只出現在 `astronomy/`；`hbof.shared` 不反向依賴 `hbof.calendar`。下游匯入邊界的缺口見 CODE-002。
- **曆法正確性（對照 `專案素材/`）**：五虎遁 `(2·年干+2) mod 10`、五鼠遁 `2·日干 mod 10`、甲子序號 `(6s−5b) mod 60`、日柱錨點 1949-10-01 甲子、年柱 `(year−4) mod 60` 皆與 `ba-zi…` §6.3–§6.6、`li-fa-he-xin.md` §2.4 一致；農曆依 GB/T 33661（冬至所在月為十一月、無中氣置閏、UTC+8 日界、精確時刻不捨入），與 `li-fa-he-xin.md` §2.2 一致；節氣捨入為 half-up 到分鐘、左閉右開，符合 FR-006–FR-008 與 Clarifications 2026-12-13。真太陽時公式 `((round(lon·240) − std_offset + 43200) mod 86400) − 43200` 符合 FR-025。
- **時區**：只讀鎖定 `tzdata` 套件資源（不受 `PYTHONTZPATH` 影響），以兩個 fold 判斷不存在／重複時刻；負 DST 視為標準時間（R3-06）；窗口以 15 分鐘取樣＋逐秒二分找偏移變更，只在「15 分鐘內來回」的情況會漏判（docstring 已說明 tzdb 無此情形）。
- **並行**：每年一把鎖的雙重檢查快取＋單一 provider 鎖，鎖順序固定（農曆年 → 節氣年 → provider），無死結路徑；失敗不寫入快取。路由為同步 `def`，`/healthz` 為 `async def`，冷年份計算不阻塞 event loop。
- **輸入驗證與錯誤**：請求 schema `strict`＋`extra=forbid`（`settings` 例外，未知鍵交領域回 `CAL_UNKNOWN_RULE_SETTING` 且不回顯名稱）；範圍與語意全部在領域層，優先序依 R-10；`days_in_gregorian_month` 不依賴 `datetime.date`，極端年份（3,000 位數整數）回 `CAL_YEAR_OUT_OF_RANGE` 而非 500。所有未預期例外由 `SecurityHeadersMiddleware`／通用 handler 轉為 `API_INTERNAL_ERROR`，日誌只記例外類別名稱。
- **確定性**：輸出中來自 `set` 的值只在唯一時取用，`undetermined_fields` 排序；跨程序雜湊種子一致（§4.1 SC-004）。
- **可維護性備註（非問題）**：`application/service.py` 1,395 行集中輸入驗證、等級 A 管線與窗口管線；目前結構清楚且有大量測試，不要求重構。

### 4.3 Frontend 審查

本次無變更（Feature 001 不含前端）。

### 4.4 API 整合審查

- 5 個端點＋`/healthz` 的路徑、方法、`operationId`、回應模型與 `contracts/openapi.json` 一致（契約測試以 R-17 正規化後整份比對 0 差異）。
- 錯誤格式統一為 `ErrorResponse`；型別錯誤回 400 `API_REQUEST_MALFORMED`（欄位名只取契約已知名稱），範圍與語意錯誤回 422 `CAL_*`，與 TD-1 一致（實測 `year: 2024.0` → 400、`hour: 24` → 422 `CAL_INVALID_DATETIME`、`longitude: NaN` → 422 `CAL_LONGITUDE_INVALID`）。
- 公開 GET（節氣、農曆年）回 `Cache-Control: public, max-age=86400` 且帶 `Vary: Origin`；POST 與所有錯誤回 `no-store`。
- 前端尚未存在，無 TypeScript 型別同步可比對。

### 4.5 測試結果（摘要；指令見 §5）

- 全套（排除 perf）：**3103 passed, 3 deselected, 16 warnings**（180 s，exit 0）；警告皆為報告型 `UserWarning`（統計值），非棄用或錯誤。
- `ruff check`、`ruff format --check`、`pyright`（strict）：全部通過。
- 測試品質抽查：無 `skip`／`xfail`／`importorskip`；容差只見於均時差與時間尺度的浮點比較（1e-6～1e-9 秒級）；參考基準 fixture 全部來自獨立工具（寿星、PyEphem、.NET、USNO、CWA），產生腳本經 AST 檢查禁止 import 產品碼與 Skyfield；素材案例以字面量撰寫並與寿星交叉核對。
- **TDD／Red-Green 紀錄**：`tasks.md` Red／Green 表涵蓋 Phase 1、2A、2B、2D、2E、2F 與 US1–US5，每列都有失敗數、失敗原因（樁 `NotImplementedError` 或斷言）與 Green 指令；T099 補正、T141 覆寫套用範圍與 T124 追補（ROK）也各有先 Red 後 Green 的紀錄。Phase 8 明載「驗證既有行為，不預期 Red」。由於每個 Phase 以單一 commit 提交（測試與實作同 commit），Red 階段無法從 git 歷史獨立重現，只能依紀錄（見 §6）。紀錄本身的殘留問題見 CODE-003。

### 4.6 安全性與效能風險

- **個資**：錯誤回應不含日期時刻、時區名稱與經緯度；未知欄位名稱以 `<unknown>` 表示；存取日誌只記 request id、方法、路由樣板、狀態碼、耗時與錯誤碼，不記 client IP、query 或 body；`logging.raiseExceptions = False` 防止 handler 失敗把訊息印到 stderr。
- **HTTP 防護**（實測）：不允許的 Origin 與 `Origin: null` → 403；5,000 bytes body → 413；正式模式 http → 403 並帶 HSTS，`/docs` 不可用、`/healthz` 豁免；未設受信任代理時偽造 `X-Forwarded-For` 不能換取新的限流桶（burst 3 → `[200, 200, 200, 429, 429, 429]`）。
- **組態預設安全**：`HBOF_ENV` 預設 `production`；CORS 拒絕萬用字元；受信任代理拒絕 `/0`。正式部署在反向代理後若未設定 `HBOF_TRUSTED_PROXIES`，所有使用者會共用代理 IP 的限流桶（可用性風險，屬部署設定，quickstart 已說明）。
- **效能**：冷快取求根集中在第一次查詢某年份；`HBOF_WARMUP_YEARS` 可預熱。SC-009 實測見 §5。
- **供應鏈**：依賴以 `uv.lock` 鎖定、CI 動作釘選 commit SHA、Gitleaks／Trivy 二進位以 SHA-256 驗證；但 CI 與容器掃描從未實際執行（§6）。

## 5. 執行紀錄

所有指令在 `backend/` 下執行；拋棄式腳本與輸出放在系統暫存資料夾（不在專案目錄）。

| 指令 | 結束代碼 | 結果摘要 |
|---|---|---|
| `.venv/Scripts/ruff.exe check --no-cache .` | 0 | `All checks passed!` |
| `.venv/Scripts/ruff.exe format --check --no-cache .` | 0 | `148 files already formatted` |
| `.venv/Scripts/pyright.exe` | 0 | `0 errors, 0 warnings, 0 informations` |
| `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider` | 0 | `3103 passed, 3 deselected, 16 warnings in 180.02s` |
| `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider -m perf -s -rA tests/perf` | 0 | `3 passed in 133.78s`；service cold p50 0.73 ms／p95 383.98 ms／max 836.75 ms，hot p95 2.55 ms；HTTP cold p95 389.32 ms／max 790.44 ms，hot p95 8.06 ms（1,000 次循序請求，6 邏輯核心） |
| 拋棄式腳本：US1–US5 驗收情境、DST／偏移窗口、範圍端點、真太陽時（真實 DE440s service） | 0 | 全部符合 spec 預期值；`America/New_York` 2023-12-31 等級 C 重現 CODE-001 |
| 拋棄式腳本：同 7 組輸入在 `PYTHONHASHSEED=0/1/12345/random` 下序列化後 SHA-256 | 0 | 4 次皆為 `1dd5a7b4…1f30e` |
| 拋棄式腳本：TestClient 安全與錯誤路徑（未知欄位／設定、非法時區、深層巢狀、超大整數、NaN、Origin、413、HTTPS guard、XFF 偽造、Cache-Control／Vary） | 0 | 狀態碼與錯誤碼全部符合契約，回應未回顯任何使用者字串 |
| `ruff check --config backend/pyproject.toml --select TID251`（暫存資料夾內的合成匯入檔） | 1 | 3 個錯誤；`hbof.calendar.application.service` 的匯入未被攔下（CODE-002） |

未執行：`docker build`／容器驗證（本機無 Docker）、Gitleaks、Trivy、CodeQL、GitHub Actions（repo 無 remote）——均屬已知事實，見 §6。

## 6. 需要人工確認

1. **CI 與容器從未執行（合併阻擋項）**：`backend-ci.yml`（lint、type、test、perf、secrets、deps、docker、image-scan）與 `codeql.yml` 從未在 GitHub 跑過，T164 容器驗證未執行。constitution「PR 合併關卡」要求 SAST、密鑰掃描、依賴漏洞掃描全數通過，T172 也要求 CI 全綠。本審查讀過 Dockerfile、`.dockerignore`、compose 與 workflow，未見明確錯誤（允許清單式 `.dockerignore`、BuildKit bind mount、非 root、`--no-proxy-headers`、Python healthcheck 的寫法都合理），但以下屬首次執行才會暴露的風險：base image 未以 digest 釘選；`perf` job 在共用 runner 上以 p95 < 1 s 為硬門檻，本機冷快取 p95 約 0.38–0.39 s，若 runner 慢 2–3 倍可能不穩定；三處「exit code 5 容忍」區塊已因測試檔存在而自動失效，可擇期移除。建議第一次推送後逐 job 確認，並把結果補記於 `verification-report.md`。
2. **Red 紀錄的可驗證性**：各 Phase 以單一 commit 提交測試與實作，Red 階段無法由 git 歷史重建；本審查只能確認紀錄內容完整、與任務順序一致且無矛盾（除 CODE-003）。若負責人希望日後可稽核，可考慮在 Red 確認後先提交測試（或保存 Red 執行輸出）。
3. **CODE-001 的處理方式**：需負責人決定是把三項 2026-12-17 決議寫回 spec（Clarifications＋plan 決議表），還是調整實作（例如為 `is_after_lichun` 新增限制說明代碼、ROK 變更改為升版）。前者只改文件；後者屬契約／規則版本變更。
4. **憲法 Sync Impact Report**：`TODO(CALENDAR_LIB)` 已結案但憲法頂部仍列為 Deferred TODO；plan 已排定於 T172 一併提請核准（憲法 PATCH）。
5. **審查設定檔**：本次依 skill 規則自行整理暫用設定（§1）。若後續仍有多輪 `sdd-review`，建議建立 `docs/review-profile.md` 固定必讀清單、可執行指令與報告命名（負責人 2026-12-15 曾決定暫不建立，維持建議）。
