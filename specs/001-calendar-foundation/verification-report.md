# 驗證報告：曆法基礎層（001-calendar-foundation）

- 任務：`T168`（集中留存 `T155`–`T165` 的驗證結果）；2026-12-17 依 T172 合併前補正（T171 裁決 R-012）更新；2026-12-18 依 PR #1 的 CI 結果與 T172 合併核准更新（§4、§5、§8、§9）；2026-12-18 依合併後首次推送到 `main` 的 `image-scan` 失敗與修正更新（§4、§5、§9、§10）；2026-12-18 依 PR #2 合併後 `main` 的 CI 結果結案 `image-scan` 合併後追蹤（§4、§5、§9、§10）；2026-12-18 依專案負責人決定讓 `image-scan` 也在 PR 上執行（plan M12）更新（§5、§11）
- 日期：2026-12-17
- 分支與 commit：§2–§6 的初版結果在分支 `001-phase8-polish`（基於 `5311908`）上執行，Phase 8 變更其後已提交為 `8af9df7`；`ROK` 補正為 `53a6f44`，Phase 9 審查報告為 `1048754`。目前分支為 `001-phase9-review`。§2a 的重跑在 `1048754` 加上 T172 合併前補正（尚未提交）的工作目錄上執行。
- 原則：本報告只記錄**實際執行**的指令與其輸出；未執行的項目明確標示「未執行」與原因（tasks「`MUST NOT` 捏造測試、建置、掃描或驗證結果」）。

## 1. 環境

| 項目 | 值 |
|---|---|
| 作業系統 | Windows 10 Home 10.0.19045（AMD64） |
| CPU／記憶體 | Intel Core i5-9400F @ 2.90 GHz，6 個邏輯 CPU；32 GB RAM |
| Python | CPython 3.14.9（`uv` 0.11.32 管理，`backend/.venv`，`uv sync --locked`） |
| 主要套件 | fastapi 0.168.0、uvicorn 0.57.0、skyfield 1.55、numpy 2.5.5、tzdata 2026.6（tzdb `2026f`）、pytest 9.2.0 |
| 工具 | ruff 0.17.7、pyright 1.1.414 |
| 星曆 | DE440s（`backend/.cache/ephemeris/de440s.bsp`，大小與 SHA-256 與 `ephemeris_manifest.json` 一致） |
| 未安裝 | Docker、Gitleaks、Trivy（`command not found`） |

所有指令都在 `backend/` 下執行。

## 2. 本機關卡結果（Phase 8 初版）

| # | 指令 | 結果 |
|---|---|---|
| 1 | `uv run --no-sync ruff format --check .` | `148 files already formatted` |
| 2 | `uv run --no-sync ruff check .` | `All checks passed!` |
| 3 | `uv run --no-sync pyright`（strict，`include = src`） | `0 errors, 0 warnings, 0 informations` |
| 4 | `uv run --no-sync pytest -q -p no:cacheprovider`（預設排除 `perf`） | `3100 passed, 3 deselected, 16 warnings in 177.62s (0:02:57)` |
| 5 | `uv run --no-sync pytest -q -p no:cacheprovider -m perf -s -rA` | `3 passed, 3100 deselected, 2 warnings in 134.85s (0:02:14)` |
| 6 | `uv run --no-sync pytest -q -p no:cacheprovider tests/reference` | `1047 passed, 16 warnings in 97.84s (0:01:37)` |
| 7 | `uv run --no-sync pytest -q -p no:cacheprovider tests/contract` | `242 passed in 14.26s` |
| 8 | `uv run --no-sync pytest -q -p no:cacheprovider tests/unit` | `1601 passed in 15.54s` |
| 9 | `uv run --no-sync pytest -q -p no:cacheprovider tests/integration` | `210 passed in 63.32s (0:01:03)` |

- 6–9 的合計 1047＋242＋1601＋210＝3100，與全套一致。
- 全套的 16 個警告都是既有的報告型警告（`BoundaryReport`、`SC005Report`、`EquationOfTimeReport`、`MaterialCaseReport`、`NotCoveredReport` 等，以 `warnings.warn` 輸出統計值），不是棄用或錯誤警告；perf 的 2 個警告為下節的 `LatencyReport`。
- Phase 7 結束時全套為 2893 passed；Phase 8 新增或改寫的測試使全套增加 207 項。
- `53a6f44`（`ROK` 回歸測試）使全套增加 3 項：T169 於該 commit 實跑 `3103 passed, 3 deselected, 16 warnings`（`reviews/20261217-code-claude.md` §5）。

## 2a. T172 合併前補正後重跑（2026-12-17）

補正內容：spec／plan／research 寫回 2026-12-17 決議（R-001）、末尾斜線回 404（R-003，新增 12 項回歸測試）、Trivy `--ignore-unfixed`（R-008）、模組邊界 lint 擴大與架構測試（R-011，新增 18 項測試）、本報告與 tasks 更新（R-012）。環境同 §1。

| # | 指令 | 結果 |
|---|---|---|
| 1 | `uv run --no-sync ruff check .` | `All checks passed!` |
| 2 | `uv run --no-sync ruff format --check .` | `148 files already formatted` |
| 3 | `uv run --no-sync pyright`（strict，`include = src`） | `0 errors, 0 warnings, 0 informations` |
| 4 | `uv run --no-sync pytest -q -p no:cacheprovider`（預設排除 `perf`） | `3133 passed, 3 deselected, 16 warnings in 172.07s (0:02:52)` |
| 5 | `uv lock --check --offline` | `Resolved 36 packages in 3ms`（exit 0） |

- 3133＝3103＋12（R-003 回歸測試）＋18（R-011 架構測試）。16 個警告同 §2 的報告型警告。
- 本次沒有重跑 `-m perf` 與各層子集；Docker、Gitleaks、Trivy 仍未安裝，未執行（§4、§5）。

## 3. 跨切面驗證（T155–T159、T165）

| 任務 | 檔案 | 單獨執行結果 | 重點 |
|---|---|---|---|
| T155 確定性 | `tests/integration/test_determinism.py` | 31 passed，56.33 s | 22 個查詢（10 個生日輸入涵蓋等級 A–D、農曆輸入、真太陽時、DST、候選、旗標；節氣 3 年；三種農曆換算各 3 筆）各 1,000 次逐位元組相同；冷／熱快取與新建 service 一致；五個端點 HTTP 各 1,000 次 body 相同、`X-Request-Id` 只在 header；8 執行緒交錯冷查詢 88 筆、14 個執行緒以 `threading.Barrier` 同時冷查詢 1950 年（3 個新建 service），結果與單執行緒逐位元組相同 |
| T156 日誌遮蔽 | `tests/integration/test_log_redaction.py` | 16 passed | 13 個 `CAL_*` 與 8 個 `API_*` 錯誤路徑：金絲雀在日誌、stderr、header、錯誤 body 出現 0 次；五個端點成功路徑：日誌、stderr、header 0 次（成功 body 依設計不檢查） |
| T157 HTTP 安全 | `tests/integration/test_http_security.py` | 122 passed，6.46 s | 429＋`Retry-After`、`X-Forwarded-For` 防偽造、`Origin`（含 `null`）與預檢 403 JSON、HTTPS guard＋HSTS、`Cache-Control` 分級、`/healthz` 不受限流 |
| T158 錯誤碼矩陣與契約 | `tests/contract/test_error_code_matrix.py` | 56 passed，3.32 s | 53 列矩陣涵蓋 21 個錯誤碼；**`app.openapi()` 與 `contracts/openapi.json` 整份文件經 R-17 差異器 0 差異**；`_scoping.py` 已刪除 |
| T159 延遲 | `tests/perf/test_latency.py`（`perf`） | 3 passed，134.85 s | 見下表 |
| T165 golden snapshot | `tests/unit/calendar/test_rule_version.py` | 17 passed，0.69 s | `1.0.0` 規則常數與資料雜湊；與文件無不符 |

T159（第 2 節指令 5 的輸出；毫秒；seed `20261217`、1,000 筆依序請求、單一行程、未設定 `HBOF_WARMUP_YEARS`）：

```text
hardware: Windows-10-10.0.19045-SP0 | AMD64 | Intel64 Family 6 Model 158 Stepping 10, GenuineIntel | logical CPUs 6 | Python 3.14.9 (CPython)
service cold: n=1000 p50=0.75 ms p95=382.78 ms max=776.13 ms
service hot: n=1000 p50=0.70 ms p95=2.52 ms max=3.26 ms
http cold: n=1000 p50=5.97 ms p95=394.64 ms max=770.74 ms
http hot: n=1000 p50=5.81 ms p95=8.18 ms max=77.82 ms
```

四項 p95 皆 < 1 秒，SC-009 通過。同日較早一次執行（記入 research R-14）為 service 冷 0.73／386.97／824.23、熱 0.70／2.56／3.40；HTTP 冷 5.92／388.55／810.03、熱 5.79／8.02／71.55，兩次一致。

**T160 彙整**：T155–T159 首次以正確測試執行即全部通過，未發現產品 bug，`backend/src/` 未修改。開發中出現的失敗都是測試本身的錯誤（T156 成功路徑的健全性斷言誤以為結果 body 含時區名稱；ruff E501、B023、S311），只修正測試寫法，預期值未變。

## 4. 容器（T161–T164）

| 項目 | 狀態 |
|---|---|
| T161 `backend/Dockerfile`、`backend/.dockerignore` | 已撰寫；本機未建置（無 Docker）；CI `docker` job 建置成功（第三次執行 `fb10d53`，§9） |
| T162 `compose.yaml` | 已撰寫；以 PyYAML 解析通過；**未執行**（CI 不使用 compose） |
| T163 CI `docker`、`image-scan` job | 已加入 `.github/workflows/backend-ci.yml`；以 PyYAML 解析通過（8 個 job、`on.push.tags: ["v*"]`）；已在 PR #1 執行：`docker` 第三次執行通過；`image-scan` 依設計於 PR 略過；合併後第一次推送到 `main`（run `50285535477`）失敗，修正後 PR #2 合併後推送到 `main`（merge commit `dae79f5`）的 `backend-ci` run `50290814650` 通過（§10） |
| T164 容器驗證 | 本機未執行（未安裝 Docker）。**首次 CI（PR #1，2026-12-17）`docker` job 失敗**：容器以 uid 10001 啟動時星曆檔權限不足，已修正；第二次（`4da4d5c`）與第三次（`fb10d53`，run `50107959916`）執行的 `docker` job 皆通過，T164 已勾選，見 §9 |

T164 驗證項目（CI `docker` job 逐項自動化；證據為第三次執行 `fb10d53`、`backend-ci` run `50107959916` 的 job 步驟，全部 success）：

- [x] `docker build` 成功（`uv sync --locked --no-dev --no-group tools`）——步驟「docker build (uv sync --locked --no-dev --no-group tools)」
- [x] 容器以非 root 執行（`id -u` ≠ 0）——步驟「Runs as a non-root user」
- [x] runtime image 內無法 import `lunar_python`、`ephem`——步驟「Tools group is not importable in the runtime image」
- [x] `--network none`＋唯讀檔案系統啟動後，以 Python 從容器內呼叫 `/healthz` 回 200／`ok`——步驟「/healthz from inside a --network none, read-only container」
- [x] 錯誤 checksum 的星曆使建置失敗——步驟「A wrong-checksum ephemeris fails the build」
- [x] Trivy image 掃描（`image-scan` job；HIGH／CRITICAL 即失敗）——PR #1 時依當時設計於 PR 略過（2026-12-18 起 PR 上亦執行，§11）。合併後首次執行（run `50285535477`）失敗，已修正並於本機 WSL2 驗證；分支手動觸發 run `50288472050`（`20322ff`）通過；PR #2 合併後推送到 `main`（merge commit `dae79f5`）的 `backend-ci` run `50290814650` 的步驟「Trivy image gate (fail on fixable HIGH / CRITICAL)」通過（§10）

其他未驗證之處：

- base image 以 tag 釘選（`python:3.14-slim`、`ghcr.io/astral-sh/uv:0.11.32`）。digest 無法離線驗證，未填寫；digest 釘選列為後續追蹤。
- `.dockerignore` 採允許清單（`**` 後以 `!` 加回 `pyproject.toml`、`uv.lock`、`src/`、`scripts/` 與選用的本機星曆）；實際送入 build context 的檔案須在有 Docker 的環境確認。
- Dockerfile 的 `RUN --mount=type=bind` 需要 BuildKit（Docker 23 起預設）。

## 5. 安全掃描與 CI

| 項目 | 狀態 |
|---|---|
| Gitleaks（`secrets` job） | **本機未執行**（未安裝）。首次 CI 1 筆誤報、第二次 2 筆自身造成的誤報，皆以指紋忽略；第三次執行（`fb10d53`）通過，見 §9 |
| Trivy 依賴掃描（`deps` job） | **本機未執行**（未安裝）；PR #1 三次 CI 皆通過（無已有修補的 HIGH／CRITICAL） |
| Trivy 映像掃描（`image-scan` job） | **本機未執行**（未安裝 Trivy）；PR #1、PR #2 時依當時設計於 PR 略過（2026-12-18 起 PR 上亦執行，plan M12，見 §11）；合併後第一次推送到 `main`（`4362e15`，run `50285535477`）**失敗**：3 筆已有修補的 HIGH（`passwd`／`login.defs` CVE-2026-150246、pip 內嵌 SBOM 的 `setuptools` 70.3.0 CVE-2025-47273）；已修正，本機 WSL2 Docker 驗證見 §10；分支手動觸發 run `50288472050`（`20322ff`）`image-scan` 通過；PR #2 合併後推送到 `main`（merge commit `dae79f5`）的 `backend-ci` run `50290814650` **通過**，合併後追蹤已結案 |
| Trivy 閘門政策 | 專案負責人 2026-12-17 決定：`deps` 與 `image-scan` 的閘門步驟加 `--ignore-unfixed`（只有已有修補的 HIGH／CRITICAL 阻擋），報告步驟仍列出全部發現（plan「依賴漏洞修補政策」）。workflow 已以 PyYAML 6.0.3（repo 外拋棄式環境）解析通過（8 個 job）。已在 GitHub 執行：`deps` 閘門於 PR #1 起各次 CI 通過；`image-scan` 閘門於 run `50285535477` 失敗（§10），修正後於 run `50288472050`（分支手動觸發）與 run `50290814650`（`main`，`dae79f5`）通過 |
| CodeQL（`codeql.yml`） | 首次與第二次 CI 各 1 筆 high（`py/clear-text-logging-sensitive-data`，來源為測試變數名稱啟發式），已修正；第三次執行（`fb10d53`，`codeql` run `50107959880`）通過，PR merge ref（`refs/pull/1/merge`）上開啟中的 CodeQL 告警 0，見 §9 |
| GitHub Actions 整體 | 首次在 GitHub 執行於 PR #1（2026-12-17 UTC），第二次執行於 `4da4d5c`，第三次執行於 `fb10d53` **全部通過**（`image-scan` 依設計於 PR 略過）；見 §9 |

## 6. 文件同步（T166、T167）

- `quickstart.md`：§4 指令與測試清單（補 `test_rule_version.py`、`tests/perf/test_latency.py`，更新 contract、determinism、log redaction、http security 的驗證內容）；§6 依實際 Dockerfile、compose 與 CI 檢查改寫。
- `research.md`：R-04（遠期真太陽時以凍結 UTC 計算的實作確認）、R-11（依時區名稱推定國別、1970 年前 `HISTORICAL_TZ_DATA_BASIS` 判定）、R-14（T159 實測值）。

## 7. 待專案負責人決定

- **`ROK` 時區連結**：鎖定的 tzdata 2026.6 含 backward 連結 `ROK`（＝`Asia/Seoul`），系統接受為合法時區，但不在「當地曆表可能不同」清單，因此不出 `LOCAL_LUNAR_TABLE_MAY_DIFFER`；與 `Asia/Saigon` 已納入清單的理由不一致。加入與否屬規則資料變更（FR-030、R-07：至少升 MINOR 並更新 T165 snapshot）。本次未變更（research R-11）。**後續（2026-12-17）**：專案負責人決定加入，`1.0.0` 未發布故不升版；已加入清單並更新 T165 snapshot，見 research R-11 與 tasks.md Red／Green 紀錄「T124 追補」。此「首次發布前不升版」例外已於同日寫回 spec FR-030 與 Clarifications Session 2026-12-17（plan M3）。
- **base image digest 釘選**：需在有 Docker 的機器取得並驗證 digest 後寫入 Dockerfile。

## 8. Phase 9 合併前獨立審查（T169–T171）

- 報告：`reviews/20261217-code-claude.md`（T169，code）、`reviews/20261217-qa-claude.md`（T170，qa）、`reviews/20261217-coordinator-claude.md`（T171，coordinator），審查 commit 皆為 `53a6f44`。
- 裁決：**APPROVED WITH WARNINGS**（P0 0、P1 0、P2 2、P3 10、待確認 1）。這是審查裁決，不代表可以合併：R-001（spec 未寫回 2026-12-17 決議）與 R-002（CI 與容器驗證從未執行）為合併阻擋項。
- 處理狀態（tasks T172「合併前補正」）：R-001、R-003、R-008（政策）、R-011、R-012 已於 2026-12-17 完成（見 §2a，提交於 `203c2df`）。R-002 已於 2026-12-18 處理：PR #1 的 CI 第三次執行全部通過，T164 已勾選（§4、§9）。首次 CI 的 Gitleaks 命中與 `docker` 失敗原會使 T171 裁決改判 REJECTED（T171 §6 第 10 項）；專案負責人 2026-12-18 裁定視為已清除，不需再次審查，**T171 裁決維持 APPROVED WITH WARNINGS**（plan M9；§9「T172 合併核准」）。

## 9. PR #1 的 CI 執行與 T172 合併核准（2026-12-17～2026-12-18）

- 執行：`backend-ci` run `50097898870`、`codeql` run `50097899324`，分支 `001-phase9-review`。這是 `backend-ci.yml` 與 `codeql.yml` 第一次在 GitHub 執行。
- 以下 CI 結果依審查者讀取的 GitHub 執行紀錄轉記；修正內容與本機驗證在 2026-12-18 完成，提交於 `4da4d5c`。

| Job | 首次結果 | 原因與處理 |
|---|---|---|
| `lint`、`type`、`test`、`perf`、`deps` | 通過 | — |
| `docker`（T163／T164） | **失敗** | 映像建置成功，但容器以 uid 10001 啟動時 lifespan 失敗：`PermissionError: [Errno 13] Permission denied: '/opt/hbof/ephemeris/de440s.bsp'` → `EphemerisIntegrityError: ephemeris file is unreadable`。根因：`scripts/fetch_ephemeris.py` 以 `tempfile.mkstemp`（mode 0600）寫入並 `os.replace`，builder 階段為 root，runtime 階段的 `COPY --from=builder` 保留 root 擁有的 0600。**修正**：`fetch_ephemeris.py` 在驗證通過後、`os.replace` 前將檔案設為 0444（只在 POSIX；Windows 的 chmod 只切換唯讀旗標，會使過期檔無法刪除替換）；`Dockerfile` runtime 階段改為 `COPY --from=builder --chown=root:root --chmod=0444`。回歸測試見 tasks.md Red／Green 紀錄「T164 首次 CI 回歸」 |
| CodeQL | **1 筆 high** | `py/clear-text-logging-sensitive-data`，`backend/src/hbof/shared/errors.py` 的 `log_unhandled_exception` 記錄 `request_id`：CodeQL 把 `secrets.token_hex(16)` 視為機密來源。`request_id` 是公開的關聯 ID（每個回應的 `X-Request-Id` 與錯誤 body 都含有），不是憑證。**修正**：`ensure_request_id` 改用 `uuid.uuid4().hex`（仍為 32 個小寫十六進位字元，122 bits 隨機），移除未再使用的 `secrets` 匯入；未加 CodeQL 抑制註解。**更正（第二次執行後）**：此處對來源的判斷有誤，CodeQL 標記的來源並不是 `secrets.token_hex`，第二次執行仍有同一告警，實際來源見下方「第二次執行」；`uuid4` 修改保留（語意上仍正確），但不是消除告警的原因。契約 `ErrorBody.request_id` 只規定 `type: string`；既有測試 `tests/unit/shared/http/test_access_log.py::test_every_response_has_a_random_request_id` 斷言 `^[0-9a-f]{32}$` 且三次互不相同，修正後仍通過（純重構，行為不變，無 Red） |
| `secrets`（Gitleaks 8.30.1） | **1 筆誤報** | 規則 `generic-api-key`，`backend/tests/contract/test_contract_solar_terms.py` 第 76 行，commit `772bde9`。以 `git show 772bde9:backend/tests/contract/test_contract_solar_terms.py` 確認該行只有一對測試程式識別字名稱（規則的關鍵字比對命中其中一個識別字的子字串，另一個常數名稱被當成值），不含任何憑證；該測試已於 `8af9df7` 刪除。**處理**：repo 根目錄新增 `.gitleaksignore`，只列此一指紋並附說明；未改規則集、未加 allowlist、未改 CI 指令（gitleaks v8.30.1 `cmd/root.go` 會載入 `--gitleaks-ignore-path`〔預設 `.`〕與掃描來源根目錄下的 `.gitleaksignore`） |
| `image-scan` | 略過 | 依設計只在 push（`main`、`v*` tag）與手動觸發時執行，PR 不執行 |

- 首次修正提交為 `4da4d5c`（已推送到 PR #1）。

### 第二次執行（`4da4d5c`，2026-12-18）

- 執行：`backend-ci` run `50105258930`、`codeql` run `50105259044`。以下結果依審查者讀取的 GitHub 執行紀錄與 CodeQL SARIF 轉記。

| Job | 結果 | 原因與處理 |
|---|---|---|
| `lint`、`type`、`test`、`perf`、`deps` | 通過 | — |
| `docker`（T163／T164） | **通過** | 星曆檔權限修正生效（T164 的逐項紀錄以第三次執行為證據，見下） |
| `secrets`（Gitleaks 8.30.1） | **2 筆誤報（自身造成）** | `772bde9` 的原指紋已生效。新命中為 `4da4d5c` 中 `.gitleaksignore` 第 2 行的說明註解與本報告第 142 行：兩處都原文引用了同一對識別字，再次觸發同一規則，不含任何憑證。**處理**：改寫兩處說明，只描述而不引用該文字；兩個新指紋附一行說明加入 `.gitleaksignore`（原指紋保留）。因 `4da4d5c` 已推送到公開 PR，不改寫歷史。另以本機近似 `generic-api-key` 的檢查（同一 regex 與 entropy 3.5 門檻，Python 實作）掃描本次所有新增或修改的文字：可重現上述 3 筆命中，改寫後 0 筆 |
| CodeQL | **仍 1 筆 high** | `py/clear-text-logging-sensitive-data`，位置為 `backend/src/hbof/shared/errors.py` 的 `log_unhandled_exception` 的 `extra={...}`。依 SARIF code flow，**來源是測試程式的區域變數名稱**：`backend/tests/unit/shared/http/test_https_guard.py` 中存放 ASGI scope 的變數名為 `trusted`，CodeQL 以名稱啟發式（符合 `trusted` 且前面不是 `un`／`is`）把它視為機密；流向為該 scope → `run_asgi`（`tests/unit/shared/support.py`）→ `SecurityHeadersMiddleware` → `ensure_request_id` 的 `scope.get(...)` → `request_id` → 日誌 `extra`。這是命名造成的誤報，與 `request_id` 的產生方式無關。**處理**：把該測試變數改名為 `via_proxy`，對稱的 `untrusted` 改為 `direct`，行為不變；未排除測試目錄、未新增 CodeQL 設定或抑制註解 |
| `image-scan` | 略過 | 同首次執行，PR 不執行 |

- 第二次修正提交為 `fb10d53`（已推送到 PR #1）。修正後本機關卡（2026-12-18，環境同 §1）：見 tasks.md Red／Green 紀錄「T164 首次 CI 回歸」列。

### 第三次執行（`fb10d53`，2026-12-18）：全部通過

- 執行：`backend-ci` run `50107959916`（success）、`codeql` run `50107959880`（success）。以下結果依審查者讀取的 GitHub 執行紀錄轉記。

| Job | 結果 | 備註 |
|---|---|---|
| `lint`、`type`、`test`、`perf`、`deps` | 通過 | — |
| `secrets`（Gitleaks 8.30.1） | 通過 | `.gitleaksignore` 的 3 個指紋生效，沒有新命中 |
| `docker`（T163／T164） | 通過 | 步驟全部 success：「docker build (uv sync --locked --no-dev --no-group tools)」、「Runs as a non-root user」、「Tools group is not importable in the runtime image」、「/healthz from inside a --network none, read-only container」、「A wrong-checksum ephemeris fails the build」。T164 據此勾選（§4） |
| CodeQL（Analyze (python)、CodeQL check） | 通過 | `refs/pull/1/merge` 上開啟中的 CodeQL 告警 0 |
| `image-scan` | 略過 | 依設計只在 push（`main`、`v*` tag）與手動觸發時執行，PR 不執行 |

### T172 合併核准（2026-12-18）

- **合併核准：Approved 2026-12-18 — 專案負責人**（於對話中核准，AI 依負責人指示代填核准紀錄；plan「合併核准決議（2026-12-18，專案負責人核准）」M8–M11）。四項決議：
  1. 首次 CI 的 Gitleaks 命中與 `docker` 失敗視為已清除：Gitleaks 命中皆為已查證誤報，以只涵蓋該指紋的 `.gitleaksignore` 處理；`docker` 失敗已以回歸測試修正並經 CI 驗證。不需再次審查，T171 裁決維持 APPROVED WITH WARNINGS（M9）。
  2. spec FR-030「首次發布前」例外不構成對憲法原則 III「權重或預設值變更 `MUST` 升版」的偏離：未發布的版本沒有需要重算比對的歷史結果，`ROK` 屬地區規則資料；不需 Complexity Tracking 條目（M8）。
  3. 憲法 Sync Impact Report 的 PATCH 修訂 2.0.0 → 2.0.1 核准：已結案的 `TODO(MVP_SCOPE)`、`TODO(CALENDAR_LIB)` 移出 Deferred TODOs，不改原則條文（M10）。
  4. 沒有逾期未修補的 Critical／High 依賴漏洞：`deps` job 通過；`image-scan` 列為合併後追蹤（M11）。
- PR #1 合併到 `main` 由專案負責人執行；本紀錄撰寫時尚未合併，之後已於 2026-12-18 合併（merge commit `4362e15`）。

### 合併後追蹤

- **`image-scan`**：合併後第一次推送到 `main` 時 `image-scan` job 才會執行。`MUST` 確認其結果（已有修補的 HIGH／CRITICAL 即失敗），補記於本報告；在確認前不視為已完成。**2026-12-18 首次執行失敗**（3 筆已有修補的 HIGH），修正與本機驗證見 §10；分支手動觸發 run `50288472050` 全部 job 通過（含 `image-scan`）。**已完成 2026-12-18**：PR #2 合併後推送到 `main`（merge commit `dae79f5`）的 `backend-ci` run `50290814650` 全部 job 通過（含 `image-scan`）。
- base image digest 釘選（R-008 其餘部分）與 T171 §4.6 的 P3 追蹤項（R-004～R-007、R-009、R-010、R-013）維持合併後追蹤。

## 10. 合併後首次推送到 `main` 的 `image-scan`（2026-12-18）

- 執行：PR #1 合併後第一次推送到 `main`（merge commit `4362e15`），`backend-ci` run `50285535477`。以下結果依讀取的 GitHub 執行紀錄（`gh run view 50285535477 --log`）轉記。
- 結果：`lint`、`type`、`test`、`perf`、`secrets`、`deps`、`docker` 通過；**`image-scan` 失敗**於步驟「Trivy image gate (fail on fixable HIGH / CRITICAL)」（Trivy 0.77.0，`--scanners vuln --severity HIGH,CRITICAL --ignore-unfixed --exit-code 1 --skip-db-update`；映像 `hbof-calendar:scan`，Debian 13.8）。

| # | Trivy target | 套件 | CVE | 嚴重度 | 已安裝 | 修補版本 |
|---|---|---|---|---|---|---|
| 1 | `hbof-calendar:scan (debian 13.8)` | `login.defs`、`passwd`（shadow-utils） | CVE-2026-150246 | HIGH | 1:4.17.4-2 | 1:4.17.5-0+deb13u1 |
| 2 | `Python`（python-pkg） | `setuptools` | CVE-2025-47273 | HIGH | 70.3.0 | 78.1.1 |

### 根因

1. **`passwd`／`login.defs`**：來自 base image `python:3.14-slim`。該 tag 建置時的 apt 來源快照為 `20261123T000000Z`，尚未包含 Debian 安全更新 1:4.17.5-0+deb13u1（`trixie-security`）；runtime 階段原本未執行任何 apt 升級。
2. **`setuptools` 70.3.0**：不在 `backend/uv.lock`，也不在 `/opt/venv`。來源是 base image 的系統 pip 26.3：`/usr/local/lib/python3.14/site-packages/pip/_vendor/bom.cdx.json`（pip 隨附的 CycloneDX SBOM）宣告 `pkg:pypi/setuptools@70.3.0`（對應 pip 內嵌的 `pip/_vendor/pkg_resources`，`pip/_vendor/vendor.txt` 亦列 `setuptools==70.3.0`）。Trivy 把映像內的這個第三方 SBOM 當成套件來源，因此 target 名稱只有 `Python`、沒有檔案路徑；同一次 report 步驟的日誌有 `WARN Third-party SBOM may lead to inaccurate vulnerability detection`。映像內沒有任何 setuptools 的 `dist-info`／`egg-info`，此 SBOM 是映像內唯一的 `*.cdx.json`／`*.spdx.json`。應用程式在 `/opt/venv`（`include-system-site-packages = false`）執行，不使用系統 pip。

### 修正（`backend/Dockerfile` runtime 階段，均在 `USER 10001:10001` 之前以 root 執行）

- **Debian 安全更新**：`apt-get update; DEBIAN_FRONTEND=noninteractive apt-get upgrade -y --no-install-recommends; apt-get clean; rm -rf /var/lib/apt/lists/*`，放在 `useradd` 之前。採一般性 `upgrade` 而非逐套件釘選：不增刪套件、只升級既有套件，每次重建都會取得之後的 Debian 安全修補；逐套件釘選版本會在下一次安全更新後失效，且漏掉其他套件的修補。代價：同一 Dockerfile 在不同日期建置的套件版本可能不同（base image 本身以 tag 釘選，已有相同性質；digest 釘選仍為合併後追蹤）。apt 來源與簽章驗證維持 base image 預設，未變更。
- **移除系統 pip**：`python -m pip uninstall --yes --no-input --disable-pip-version-check --root-user-action=ignore pip`，連同 `pip/_vendor/bom.cdx.json` 與內嵌的 `pkg_resources` 一併移除。未新增 `.trivyignore`、未調整嚴重度或閘門參數。`ensurepip/_bundled/pip-26.3-py3-none-any.whl` 保留（wheel 壓縮檔，Trivy 本次未將其列為 target）。
- **附帶修正（本機驗證時發現，非本次 Trivy 發現）**：在本機 Docker 29.8.0（buildx 0.37.0）建置時，修正前後的映像都無法 `import hbof.main`（`PermissionError: [Errno 13] Permission denied: '.'`，skyfield `Loader('.')`）：`/opt/hbof` 與 `/opt/hbof/ephemeris` 被建立為 `dr--r--r--`。以最小重現（busybox，`COPY --chmod=0444 f /a/b/f`）確認此版本的 BuildKit 會把 `COPY --chmod` 套用到 COPY 自行建立的上層目錄；CI runner 的 Docker 28.0.4 不會，因此 CI `docker` job 通過。修正：在星曆 COPY 之前 `install -d -o root -g root -m 0755 /opt/hbof /opt/hbof/ephemeris`，避免 runner 升級 Docker 後 `docker` job 失敗。
- 回歸測試：`backend/tests/unit/test_dockerfile.py` 新增 4 項靜態測試，先 Red 後 Green，見 tasks.md Red／Green 紀錄「image-scan 合併後回歸」。
- **CodeQL `py/redos`（HIGH，PR #2）**：上述新測試以 regex（`(?:--?\S+ )*` 等重疊的巢狀量詞）比對 `pip uninstall` 與 `install -d`，CodeQL 判定可能指數回溯。已改為以 `shlex`（`punctuation_chars=True`）把 RUN 指令切成 token 並在 `;`、`&&`、`||`、`|` 處分成簡單指令後比對，不再使用 regex；未加抑制註解、未改 CodeQL 設定。另加 2 項自我檢查（token 切分與合成 Dockerfile：缺 uninstall、缺 `--yes`、套件為 `pipx` 皆失敗）；以記憶體中移除 uninstall 那一行的 Dockerfile 副本執行同一檢查得 `AssertionError: runtime stage must uninstall the base image's pip (vendored setuptools 70.3.0 via pip/_vendor/bom.cdx.json)`，真實 Dockerfile 通過；移除 `install -d` 行的副本找不到目錄模式，真實檔得 `0o755`。修正提交為 `a3b533e`：PR #2 的 `codeql` run `50290281332` 通過，`refs/pull/2/merge` 上開啟中的 CodeQL 告警 0。

### 本機驗證（2026-12-18，WSL2 Ubuntu，Docker Engine 29.8.0，buildx 0.37.0；未安裝或下載 Trivy）

- 修正前映像（`main` 的 Dockerfile，`--build-arg EPHEMERIS_LOCAL_FILE=.cache/ephemeris/de440s.bsp`）：`dpkg-query -W` 得 `login.defs 1:4.17.4-2`、`passwd 1:4.17.4-2`；`pip/_vendor/bom.cdx.json` 與 `vendor.txt` 含 `setuptools@70.3.0`／`setuptools==70.3.0`。
- 修正後 `docker build --no-cache`（同一 build arg）成功：建置日誌 `2 upgraded, 0 newly installed, 0 to remove and 0 not upgraded`、`Setting up login.defs (1:4.17.5-0+deb13u1)`、`Setting up passwd (1:4.17.5-0+deb13u1)`（來源 `trixie-security`）、`Successfully uninstalled pip-26.3`。
- 修正後映像檢查：

| 檢查 | 結果 |
|---|---|
| `dpkg-query -W passwd login.defs` | `login.defs 1:4.17.5-0+deb13u1`、`passwd 1:4.17.5-0+deb13u1` |
| `/var/lib/apt/lists` 項目數 | 0 |
| 全映像搜尋 `*setuptools*`、`pkg_resources`、`*.cdx.json`、`*.spdx.json`、`pip`、`pip-*.dist-info`、`pip3*`，及 `Name: setuptools` 的 METADATA／PKG-INFO、`/usr`／`/opt` 內含 `setuptools@`／`setuptools==` 的檔案 | 皆無 |
| `ls -ld` | `/opt/hbof`、`/opt/hbof/ephemeris` 為 `drwxr-xr-x root root`；`de440s.bsp` 為 `-r--r--r-- root root` |
| 容器內 `import hbof.main`（`--network none`） | 成功；`find_spec` 的 `pip`、`setuptools`、`pkg_resources` 皆為 `None`，`sys.modules` 中無三者 |
| CI 步驟「Runs as a non-root user」（指令照抄 `backend-ci.yml`） | `uid=10001`，通過 |
| CI 步驟「Tools group is not importable in the runtime image」 | 結束碼 0，通過 |
| CI 步驟「/healthz from inside a --network none, read-only container」（`--read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges:true`） | 第 1 次輪詢 connection refused（啟動中），第 2 次 200；回應 `{'status': 'ok', 'calendar_rule_version': '1.0.0'}`，通過 |
| CI 步驟「A wrong-checksum ephemeris fails the build」 | 建置失敗如預期：`error: got 3198 bytes, expected 32726016` |

- 本機關卡（`backend/`，Windows）：`uv run ruff check .` 通過；`uv run ruff format --check .` 149 files 已格式化；`uv run pyright` 0 errors；`uv run pytest -q -p no:cacheprovider` 3140 passed、1 skipped、3 deselected（173.40 s；3140＝3136＋4 項新 Dockerfile 靜態測試）。CodeQL `py/redos` 修正後重跑：`ruff check .`、`ruff format --check .`（149 files）、`pyright` 0 errors 皆通過；全套 3142 passed、1 skipped、3 deselected（177.18 s；另加 2 項自我檢查）。

### CI 結果

- **分支層級 CI：已通過**。修正提交為 `20322ff`（PR #2），在分支 `001-postmerge-image-scan` 手動觸發 `backend-ci` run `50288472050`（workflow_dispatch）：`lint`、`type`、`test`、`perf`、`secrets`、`deps`、`docker`、`image-scan` 全部 success（依 `gh run view 50288472050` 轉記）。本機未執行 Trivy，Trivy 閘門不再命中由此次 CI 確認。
- **PR #2 的 CI（`a3b533e`）**：`backend-ci` run `50290281340` 的 `lint`、`type`、`test`、`perf`、`secrets`、`deps`、`docker` 通過，`image-scan` 依設計於 PR 略過；`codeql` run `50290281332` 通過，`refs/pull/2/merge` 上開啟中的 CodeQL 告警 0。
- **合併後推送到 `main`：已通過（2026-12-18）**。PR #2 由專案負責人合併到 `main`（merge commit `dae79f5`）：`backend-ci` run `50290814650` 結論 success，`lint`、`type`、`test`、`perf`、`deps`、`secrets`、`docker`、`image-scan` 全部 success；`codeql` run `50290814751` success。`image-scan` 合併後追蹤據此結案。以上 run 結果依 `gh run view` 轉記。
- 之後的建置可能因 Trivy 漏洞資料庫更新而出現新的發現（例如 base image 其他套件），屆時依 plan「依賴漏洞修補政策」處理。

## 11. `image-scan` 改於 PR 上執行（2026-12-18）

- **決定**：專案負責人 2026-12-18 於對話中決定（AI 依負責人指示代填；plan M12）：`image-scan` job `MUST` 也在 `pull_request` 上執行，讓已有修補的 HIGH／CRITICAL 映像漏洞在合併前即被攔下。背景：PR #1 時 `image-scan` 依當時設計於 PR 略過，合併後 `main` 才因 3 筆已有修補的 HIGH 轉紅（§10）。
- **變更**：`.github/workflows/backend-ci.yml` 的 `image-scan` 由 `if: github.event_name == 'push' || github.event_name == 'workflow_dispatch'` 改為 `if: github.event_name != 'schedule'`（與 `docker` 等 job 相同寫法）：PR、push 到 `main`／`v*` tag、手動觸發皆執行，每週排程不執行。閘門旗標（`--severity HIGH,CRITICAL --ignore-unfixed --exit-code 1`）、job 權限（workflow 層級 `contents: read`）、`needs`（無）、concurrency 皆不變；未新增或變更任何 action 釘選。`image-scan` 仍自行建置映像，不重用 `docker` job 的映像（重用需 `docker save` 加 artifact 上傳／下載 action，本 workflow 未釘選）；job 不使用 secrets，觸發為 `pull_request`（非 `pull_request_target`），fork PR 照常執行且拿不到 secrets。檔頭註解同步更新。
- **測試**：新增 `backend/tests/unit/test_backend_ci_workflow.py`（8 項；PyYAML 不是專案依賴，依檔案固定的兩格縮排讀取所需的行）：`image-scan` 在 `pull_request`、`push`、`workflow_dispatch` 執行、排程不執行、不使用 secrets、閘門旗標不變。Red：workflow 變更前 1 failed／7 passed（`test_image_scan_runs_on[pull_request]`），Green：8 passed，見 tasks.md Red／Green 紀錄。
- **YAML 解析**：以 repo 外的系統 Python（PyYAML 6.0.3）`yaml.safe_load` 解析通過：`on` 觸發為 `pull_request`、`push`、`schedule`、`workflow_dispatch`；`image-scan` 的 `if` 為 `github.event_name != 'schedule'`，閘門指令如預期。
- **本機關卡（`backend/`，Windows）**：`uv run ruff check .` 通過；`uv run ruff format --check .` 150 files 已格式化；`uv run pyright` 0 errors；`uv run pytest -q -p no:cacheprovider` 3150 passed、1 skipped、3 deselected（180.83 s；3150＝3142＋8 項新 workflow 靜態測試）。
- **CI 結果**（PR #4，`8fe273b`）：`backend-ci` run `50295446582`（event `pull_request`）conclusion success，`image-scan` 首次在 `pull_request` 事件執行並通過（36 s），其餘 job（lint、type、test、perf、deps、secrets、docker）皆通過；`codeql` run `50295446809` 通過，`refs/pull/4/merge` 上開啟中 CodeQL 告警 0。`secrets` job 在 GitHub check 清單一度顯示 pending，但 job API 回報 conclusion success（12:29:29Z 完成），日誌為 `33 commits scanned` / `no leaks found`，屬 GitHub 端狀態顯示不一致。
