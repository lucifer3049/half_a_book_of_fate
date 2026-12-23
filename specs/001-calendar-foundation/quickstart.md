# Quickstart／驗證指南：共用曆法基礎層（001-calendar-foundation）

**Feature**: `001-calendar-foundation` | **Date**: 2026-12-14 | **Plan**: [plan.md](./plan.md)

本文件說明實作完成後，如何在本機與 CI 驗證本功能端到端可用。它是**驗證與執行指南**，不含實作程式碼。指令以 Windows PowerShell 為主（專案工作環境），CI 為 Linux。路徑與目錄見 [plan.md](./plan.md)「Project Structure」。

> 前提：`/speckit-tasks` 與實作完成，`backend/` 已建立。本文件的指令在實作前**不可執行**；實作階段若有指令或路徑變更，`MUST` 同步更新本文件。

## 1. 先決條件

| 項目 | 要求 |
|---|---|
| uv | 0.11.x 以上（本機已有 0.11.32） |
| Python | 3.14（由 `uv python install 3.14` 安裝，不使用系統 Python） |
| 網路 | 只有「下載星曆」與「產生參考 fixture」兩個準備步驟需要；測試本身全程離線 |
| 磁碟 | 星曆約 32 MB（`backend/.cache/ephemeris/de440s.bsp`，不進 Git） |
| Docker | 選用，用於驗證容器映像 |

## 2. 安裝與準備

```powershell
Set-Location backend
uv sync --locked                       # 依 uv.lock 安裝（含 dev group）
uv run python scripts/fetch_ephemeris.py   # 下載 DE440s（支援 --local-file／mirror 與逾時重試）並驗證 SHA-256；不符即刪檔並失敗
$env:HBOF_EPHEMERIS_PATH = (Resolve-Path .cache/ephemeris/de440s.bsp)
```

預期：fetch 腳本印出 `sha256 OK c1c7feea…49f2`（完整值見 `ephemeris_manifest.json`）。checksum 不符時，程式以非零碼結束，且不留下檔案。

## 3. 靜態檢查

```powershell
uv run ruff format --check .
uv run ruff check .          # 含 S（bandit）規則
uv run pyright               # strict，範圍 src/
```

預期：三者都以 0 結束。`MUST NOT` 以關閉規則或加 `# noqa`／`# type: ignore` 的方式讓它們通過（憲法 V）。

## 4. 測試分層與對應的成功標準

```powershell
uv run pytest tests/unit          # 領域純函式：干支、時辰、晚子時、GB/T 置閏、捨入與同分鐘規則、旗標反事實
uv run pytest tests/reference     # 獨立權威參考：SC-001、SC-002、SC-003、SC-005、SC-006
uv run pytest tests/contract      # OpenAPI 契約：每個端點、每個錯誤碼（FR-036、SC-007）
uv run pytest tests/integration   # HTTP↔service 一致（SC-010）、限流、CORS／Origin guard、日誌遮蔽（SC-008）、確定性（SC-004）
uv run pytest tests/perf -m perf -s -rA  # SC-009 延遲量測（印出硬體摘要與冷／熱 p50／p95／max；p95 ≥ 1 s 即失敗）
uv run pytest                     # 全部（perf 預設排除）
```

| 測試目錄 | 驗證內容 | 成功標準 |
|---|---|---|
| `tests/reference/test_fixture_cross_source.py` | 參考 fixture 之間的交叉一致（寿星 vs PyEphem〔SC-001 抽樣年份全 24 節氣＋1900–2100 全部「節」〕、CWA、USNO〔1900–2026〕；.NET vs 寿星、CWA），不使用產品程式碼 | SC-001、SC-002 的基準可信度 |
| `tests/reference/test_material_vs_independent.py` | 素材四柱基準案例 vs 寿星獨立 fixture（`sexagenary_cases.csv`），不使用產品程式碼 | SC-003（憲法 V-3） |
| `tests/reference/test_solar_terms_reference.py` | 23 個年份（1900、1910……2100、2024、2025）× 24 節氣，與獨立來源相差 ≤ 1 分鐘；USNO 官方抽樣涵蓋 1900–2026（\|Δ\| ≤ 60 秒，必過）；CWA 2026–2028 全 24 節氣（\|Δ\| ≤ 60 秒，必過） | SC-001 |
| `tests/reference/test_lunar_core_spot.py`、`test_lunar_daily_reference.py` | 月表核心抽查；1900-01-01～2100-12-31 逐日與權威參考（.NET 表為主、寿星交叉、CWA 抽樣；R-13）比對 100% 一致；全部日期往返一致 | SC-002、FR-013 |
| `tests/reference/test_material_tz_cases.py`、`test_material_bazi_cases.py`、`test_material_partial_cases.py`、`test_material_lunar_cases.py`、`test_material_tst_cases.py` | 八字素材 §19 案例 1–6；`li-fa-he-xin.md` §8.1–§8.7、§11.1–§11.4 屬本功能範圍的項目 | SC-003、SC-006 |
| `tests/reference/test_boundaries_jie_reference.py` | US1 抽樣年份之節氣前後 1 分鐘（節區間、立春判定）、中氣前後不換月與同分鐘規則（非模糊者） | US1、SC-005 |
| `tests/reference/test_boundaries_pillars_reference.py` | 1900–2100 全部「節」（約 2,412 個）**單次遍歷**同時驗證節區間、立春判定、月柱與年柱（參考交接分鐘 T 的 T−1／T+1；主要參考秒數與 :30 相差 ≤ 5 秒的捨入模糊者改用 `T_low − 1`／`T_high + 1`，R-08；非模糊者驗證同分鐘規則）；另涵蓋時辰交界前後 1 分鐘；報告列出模糊占比 | SC-005 |
| `tests/reference/test_equation_of_time_reference.py` | 均時差與 PyEphem 參考相差 ≤ 30 秒 | FR-024 |
| `tests/contract/`（含 `test_error_code_matrix.py`） | 回應符合 `contracts/openapi.json`（正規化規則見 R-17）；`app.openapi()` 與契約**整份文件**相等（T158 起不再限縮 operation）；FR-031 的 13 個 `CAL_*` 碼（12 個領域層＋`CAL_RATE_LIMITED`）與 8 個 `API_*` 碼經五個正式端點都至少有一個觸發案例，spec Edge Cases 每種錯誤情境各一列 | FR-036、SC-007 |
| `tests/integration/test_determinism.py` | 代表性輸入（等級 A–D、農曆輸入、真太陽時、候選、旗標、三個農曆換算與節氣）各重複 1,000 次，序列化結果完全相同；冷／熱快取與新建 service 一致；HTTP 重複時 body 相同、`X-Request-Id` 只在 header；多執行緒並行冷查詢（含同一年份同時冷查詢）與單執行緒逐位元組相同 | SC-004、FR-029 |
| `tests/integration/test_log_redaction.py` | 合成金絲雀（例：1987-06-05 04:32、經度 123.4567、`Asia/Kolkata`）在日誌、stderr、回應 header 與錯誤回應 body 中出現 0 次（全部 13 個 `CAL_*` 與 8 個 `API_*` 錯誤路徑；五個端點的成功路徑只檢查日誌、stderr 與 header，成功回應 body 本來就會回傳輸入衍生值，不檢查）；金絲雀作為未知欄位名稱時同樣不被回顯；未匹配 404 的日誌 `route` 為 `"<unmatched>"` | SC-008 |
| `tests/integration/test_http_security.py` | 五個端點：超限 100% 回 429＋`Retry-After`＋`CAL_RATE_LIMITED`；受信任代理下 `X-Forwarded-For` 由右向左剝除（偽造最左側 IP 無法繞過限流），非受信任 peer 的 `X-Forwarded-*` 一律忽略；非允許 Origin（含 `Origin: null`）100% 回 403 JSON 且無 `Access-Control-Allow-Origin`，不允許來源的預檢回 403 JSON；允許 Origin 遇 429 仍帶 `Access-Control-Allow-Origin`；正式模式下非 HTTPS 回 403＋HSTS；`Cache-Control` 分級（公開 GET 200 為 `public, max-age=86400`，POST、`/healthz` 與所有錯誤為 `no-store`）；`/healthz` 不受限流 | SC-010、FR-035 |
| `tests/integration/test_http_service_parity.py` | 同一輸入下 HTTP 回應 body == service 結果序列化 | SC-010、FR-034 |
| `tests/unit/calendar/test_rule_version.py` | 規則版本 `1.0.1` 與 `RuleManifest`；`1.0.1` golden snapshot（敏感區間、節氣捨入與同分鐘規則、時辰區間、節氣表、預設設定與摘要代碼、D-TIME、覆寫表內容雜湊與列、當地曆表時區清單與雜湊、星曆 SHA-256、Skyfield 與 tzdb 版本；T165） | FR-027、FR-030 |
| `tests/unit/calendar/test_standard_offset.py`、`test_tzdb_rules.py` | 標準時偏移取自 tzdb 原始規則（QA-001，2026-12-23）：五個時區與台北對照的時柱、日柱；全部 598 個時區名稱 1900–2100 年與 TZif 比對 | FR-002、FR-003 |
| `tests/perf/test_latency.py`（marker `perf`，預設排除） | 1,000 筆固定 seed 合成請求依序送出，行程內 service 與 HTTP smoke 的冷／熱 p95 都 `MUST` < 1 秒（量測條件見 research R-14） | SC-009 |

**網路隔離**：`tests/conftest.py` 以 autouse fixture 封鎖 socket 連線。任何測試試圖連網都會失敗，確保 CI 確定性。

**Red 驗證**（憲法 V）：每個使用者故事的測試在實作前執行一次，`MUST` 因「尚未實作」而失敗（不能因為語法錯誤或 import 錯誤而失敗），並在 tasks.md 記錄 Red 結果。

## 5. 啟動服務並手動驗證

```powershell
$env:HBOF_ENV = "development"
$env:HBOF_CORS_ALLOWED_ORIGINS = "http://localhost:5173"
uv run uvicorn hbof.main:app --host 127.0.0.1 --port 8000 --no-access-log --no-proxy-headers
```

> 本機開發只使用合成資料，以 `127.0.0.1` 監聽。正式環境 `MUST` 經 TLS 終止的反向代理對外提供服務，並設定 `HBOF_ENV=production` 與 `HBOF_TRUSTED_PROXIES`（由應用層單一 `TrustedProxyMiddleware` 解析，不啟用 Uvicorn `--proxy-headers`；啟用 HTTPS guard 與 HSTS）。

**環境變數**（皆為選用；由 `backend/src/hbof/shared/config.py` 的 `load_settings` 解析）。任一值不合法時拋出 `ConfigError`，訊息只列出變數名稱，不回顯其值。

| 變數 | 預設 | 規則 |
|---|---|---|
| `HBOF_ENV` | 未設定時為 `production`（預設安全） | 只接受 `development`、`test`、`production`（大小寫須相符）；其他值（含空字串）一律拒絕 |
| `HBOF_CORS_ALLOWED_ORIGINS` | 空（不允許任何跨來源） | 逗號分隔的完整 origin（`scheme://host[:port]`）。拒絕 `*` 等任何萬用字元、空白、路徑、query、fragment、user info 與不合法的主機或埠號；`production` 只接受 `https`，`development`／`test` 另接受明列的 `http`（例：`http://localhost:5173`）。預設埠（443／80）會被正規化移除，重複項目只保留一次 |
| `HBOF_TRUSTED_PROXIES` | 空（不信任任何代理） | 逗號分隔的 IPv4／IPv6 位址或 CIDR。主機位元不為 0 的 CIDR（例：`10.0.0.1/8`）與 `/0`（信任所有位址）一律拒絕 |
| `HBOF_RATE_LIMIT_PER_MINUTE` | `60` | 每個 client 每分鐘補充的 token 數；只接受正整數（純數字，`0` 拒絕）；空值使用預設 |
| `HBOF_RATE_LIMIT_BURST` | `20` | token bucket 容量；規則同上 |
| `HBOF_MAX_BODY_BYTES` | `65536`（64 KiB） | 全域請求 body 上限；規則同上。`/api/v1/calendar/` 前綴固定為 4 KiB（4096 bytes），不受此變數影響 |
| `HBOF_WARMUP_YEARS` | 空（不預熱） | `START-END`（四位數年份，例：`1950-2030`），須滿足 `1900 <= START <= END <= 2100` |
| `HBOF_EPHEMERIS_PATH` | 無 | 本機 DE440s 檔案路徑（見 §2）；載入前以 `ephemeris_manifest.json` 的 SHA-256 驗證 |

### 5.1 健康檢查

```powershell
Invoke-RestMethod http://127.0.0.1:8000/healthz
```

預期：`status = ok`、`calendar_rule_version = 1.0.1`。

### 5.2 立春邊界（User Story 1 #1、#2）

```powershell
$body = @{ calendar="gregorian"; gregorian_date=@{year=2024;month=2;day=4};
           time=@{precision="minute";hour=17;minute=0}; timezone="Asia/Taipei" } | ConvertTo-Json -Depth 5
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/calendar/birth-moment `
  -ContentType "application/json" -Body $body
```

預期：

- `moment.instant_utc = 2024-02-04T09:00:00Z`、`is_after_lichun = true`。
- `jie_interval.start_jie.code = lichun`，其 `instant_utc = 2024-02-04T08:27:00Z`（台灣時間 16:27）。
- 年柱甲辰（index 40）、月柱丙寅（2）、日柱戊戌（34）、時柱辛酉（57）（八字素材 §19 案例 5）。

改成 16:00：`is_after_lichun = false`，年柱癸卯（39），月柱乙丑（1），月支為丑。

### 5.3 晚子時（User Story 2 #1、#3）

- 2024-02-10 23:30 `Asia/Taipei`，預設設定 → 甲辰（40）丙寅（2）乙巳（41）丙子（12）；`shichen.code = late_zi`、`late_zi_advanced = true`。
- 同一輸入加上 `settings.late_zi_day = "no_advance"` → 日柱甲辰（40）、時柱甲子（0）。
- 再加上 `late_zi_hour_stem_basis = "next_day"` → 日柱甲辰（40）、時柱丙子（12）。

### 5.4 時辰不詳（User Story 3 #1、#2）

- 1996-06-18、`time.precision = unknown` → 等級 `C`；年柱丙子、月柱甲午、日柱丙戌；`hour_pillar = null`；`lunar_date_original` 為 1996 年五月初三；`limitations` 含 `HOUR_UNKNOWN` 與 `LATE_ZI_ADVANCE_POSSIBLE`。
- 2024-02-04、`unknown` → `candidates` 兩組（癸卯年乙丑月／甲辰年丙寅月），`year_pillar = null`，`limitations` 含 `TRANSITION_WITHIN_WINDOW`。
- 1979-08-15、`unknown`、`Asia/Taipei`（DST 期間；標準時刻窗口為 08-14 23:00～08-15 22:59）→ 預設設定下日柱甲寅（50）、`effective_date = 1979-08-15`、`judgment_date = null`，`limitations` 含 `DATE_AMBIGUOUS_UNDER_DST`，**不含** `LATE_ZI_ADVANCE_POSSIBLE`；加上 `settings.late_zi_day = "no_advance"` → `day_pillar = null`（08-14 癸丑或 08-15 甲寅，不唯一）（spec FR-022，SPEC-R2-001）。

### 5.5 夏令時間與歷史時區（User Story 1 #5、#6）

- 1979-08-15 07:30 `Asia/Taipei` → `is_dst = true`、`moment.local_standard = 1979-08-15T06:30:00`、時辰卯；`boundary_flags` 含 `DST_IN_EFFECT`。
- 1940-05-01 12:00 `Asia/Taipei` → `utc_offset = +09:00`、`standard_offset = +09:00`、`instant_utc = 1940-05-01T03:00:00Z`。

### 5.6 農曆（User Story 4）

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/calendar/lunar/from-gregorian `
  -ContentType "application/json" -Body '{"date":"2025-08-01"}'
Invoke-RestMethod http://127.0.0.1:8000/api/v1/calendar/lunar/years/2033
```

預期：

- 2025-08-01 → `lunar_date.month = 6`、`is_leap_month = true`；`boundary_flags` 含 `LEAP_MONTH`。
- 2033 年資訊 → `leap_month = 11`（2033-11-22 與 2033-12-22 都是十一月；以 .NET 表與寿星的參考 fixture 為準）。
- 不存在的日期（例：該年沒有的閏月）→ 422 `CAL_INVALID_LUNAR_DATE`。

### 5.7 錯誤與安全

| 操作 | 預期 |
|---|---|
| 省略 `timezone` | 422 `CAL_TIMEZONE_MISSING` |
| `timezone = "Mars/Olympus"` | 422 `CAL_TIMEZONE_INVALID` |
| `gregorian_date = 2023-02-30` | 422 `CAL_INVALID_DATETIME` |
| 1899-12-31 | 422 `CAL_YEAR_OUT_OF_RANGE` |
| `time = {precision: shichen, branch: 0}` | 422 `CAL_ZI_HOUR_UNSPECIFIED` |
| `calendar = lunar`、`lunar_date = {year: 1996}`（只知農曆年份） | 422 `CAL_INSUFFICIENT_INPUT`（不是 400） |
| 1979-07-01、`time.precision = unknown`、`Asia/Taipei`（當日 00:00–00:59 因 DST 不存在） | 200、等級 `C`、`moment.kind = window`，不回 `CAL_NONEXISTENT_LOCAL_TIME`；`boundary_flags` 含 `DST_IN_EFFECT` |
| `settings.lunar_table_basis = "utc_plus_9"` | 422 `CAL_UNKNOWN_RULE_SETTING` |
| `Origin: https://evil.example` | 403 `API_ORIGIN_NOT_ALLOWED`，無 `Access-Control-Allow-Origin` |
| 短時間內送出超過限額的請求 | 429 `CAL_RATE_LIMITED`＋`Retry-After` |
| 任一錯誤回應 | body 不含輸入的日期時刻或經度；伺服器日誌只見 `route`、`status`、`error_code` 等白名單欄位 |

## 6. 容器驗證（選用；需要 Docker）

在 repo 根目錄執行（build context 為 `backend/`，只送入 `.dockerignore` 允許的 `pyproject.toml`、`uv.lock`、`src/`、`scripts/` 與可選的本機星曆）：

```powershell
docker build -f backend/Dockerfile -t hbof-calendar:dev backend
# 選用：以本機已驗證的星曆建置（不連 JPL；建置時仍強制 SHA-256 驗證）
docker build -f backend/Dockerfile -t hbof-calendar:dev `
  --build-arg EPHEMERIS_LOCAL_FILE=.cache/ephemeris/de440s.bsp backend
# 選用：JPL 失敗時的備援來源（https only）
#   --build-arg EPHEMERIS_MIRROR_URL=https://<mirror>/de440s.bsp

docker run --rm --name hbof-cal-dev -p 127.0.0.1:8000:8000 --read-only --tmpfs /tmp `
  -e HBOF_ENV=development -e HBOF_CORS_ALLOWED_ORIGINS=http://localhost:5173 `
  hbof-calendar:dev
# 或以 compose（只用開發設定；同樣唯讀、loopback）：
docker compose up --build
```

在另一個終端驗證（tasks T164；CI 的 `docker` job 執行相同檢查）：

```powershell
# 1. 容器以非 root 執行（輸出不得為 0）
docker run --rm --entrypoint id hbof-calendar:dev -u

# 2. 驗證容器內不可 import tools group 依賴（Dockerfile 使用 uv sync --locked --no-dev --no-group tools）
docker run --rm --network none --entrypoint python hbof-calendar:dev -c `
  "import importlib.util, sys; sys.exit(0 if all(importlib.util.find_spec(m) is None for m in ('lunar_python', 'ephem')) else 1)"

# 3. 以 --network none 啟動，使用 Python 執行容器內 /healthz 健康檢查（python:3.14-slim 不含 curl；啟動需數秒，失敗時稍候重試）
docker run -d --name hbof-cal-offline --network none --read-only --tmpfs /tmp -e HBOF_ENV=development hbof-calendar:dev
docker exec hbof-cal-offline python -c `
  "import urllib.request; r = urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=3); assert r.status == 200"
docker rm -f hbof-cal-offline

# 4. 錯誤 checksum 時建置失敗（pyproject.toml 不是 DE440s，大小與 SHA-256 皆不符；預期非零結束碼）
docker build -f backend/Dockerfile -t hbof-calendar:bad --build-arg EPHEMERIS_LOCAL_FILE=pyproject.toml backend
```

預期：
- Dockerfile 為多階段建置：builder 以 `uv sync --locked --no-dev --no-group tools` 安裝（排除開發與 fixture 工具依賴），並以 `scripts/fetch_ephemeris.py` 下載或從 build context 複製星曆，依 `ephemeris_manifest.json` 驗證大小與 SHA-256；不符即建置失敗。
- Runtime image（`python:3.14-slim`）設 `PYTHONDONTWRITEBYTECODE=1`、`PYTHONTZPATH=""`、`HBOF_EPHEMERIS_PATH=/opt/hbof/ephemeris/de440s.bsp`，以非 root 使用者（uid 10001）執行、相容唯讀檔案系統且執行期不連網；內建 Python `HEALTHCHECK`。啟動命令為 uvicorn 單 worker、`--no-access-log`、`--timeout-graceful-shutdown 15`，並以 `--no-proxy-headers` 明確停用 Uvicorn 預設開啟的代理標頭解析（不設定 `--forwarded-allow-ips`；代理標頭只由應用層 `TrustedProxyMiddleware` 依 `HBOF_TRUSTED_PROXIES` 解析）。未設定 `HBOF_ENV` 時為 `production`（HTTPS guard 開啟），本機請如上設定 `development`。
- 檢查 1–3 以結束碼 `0` 通過，檢查 4 以非零結束碼失敗。PR、main 分支與 `v*` 發版 tag 的 CI 另以 Trivy 掃描映像（`image-scan` job；**已有修補版本**的 HIGH／CRITICAL 即失敗；2026-12-18 起 PR 上亦執行，plan M12）。
- Trivy 對「上游尚無修補」漏洞的政策（專案負責人 2026-12-17 決定；plan「依賴漏洞修補政策」）：`deps` 與 `image-scan` 的閘門步驟加 `--ignore-unfixed`，只有已有修補版本的 HIGH／CRITICAL 會阻擋；報告步驟不加此旗標，仍列出全部發現（含尚無修補者）供追蹤。本機重現閘門時同樣加 `--ignore-unfixed`，例如 `trivy image --scanners vuln --severity HIGH,CRITICAL --ignore-unfixed --exit-code 1 hbof-calendar:dev`。

## 7. 參考 fixture 的更新（只在資料來源或規則升版時）

```powershell
uv sync --group tools                                          # 只在重新產生 fixture 時需要（lunar_python、ephem）
uv run python tests/reference/tools/build_lunar_dotnet.py      # .NET 農曆表（主要）
uv run python tests/reference/tools/build_lunar_shouxing.py    # 寿星農曆（交叉）
uv run python tests/reference/tools/fetch_cwa_calendar.py      # CWA 官方抽樣（農曆、節氣）
uv run python tests/reference/tools/build_solar_terms_shouxing.py  # 寿星節氣（主要；抽樣年份全 24 節氣＋1900–2100 全部「節」）
uv run python tests/reference/tools/build_solar_terms_pyephem.py   # PyEphem 節氣（交叉；抽樣年份全 24 節氣＋1900–2100 全部「節」）
uv run python tests/reference/tools/fetch_usno_seasons.py      # USNO 1900–2026 二分二至官方抽樣（不含 GSFC ΔT）
uv run python tests/reference/tools/build_sexagenary_cases_shouxing.py  # 寿星干支：素材基準案例交叉核對
uv run python tests/reference/tools/build_eot_reference.py     # PyEphem 均時差
```

- HKO、中研院、JPL Horizons 的資料不提交、不在 CI 使用（OD-06）。原始下載檔放在 git-ignored 的 `.cache/reference-raw/`。
- 以上 8 支腳本皆位於 `backend/tests/reference/tools/`，名稱已於 T166（2026-12-17）核對與實作一致。

- `tools/` 內的腳本 `MUST NOT` import `hbof`，也 `MUST NOT` import 被測系統的天文引擎 `skyfield`／`jplephem`（無例外全面禁止），由 `tests/reference/test_tools_independence.py` 檢查，避免以被測系統產生基準（憲法 V）。
- fixture 變更 `MUST` 在 PR 說明來源、取得日期與差異，並經審查；`MUST NOT` 為了讓測試通過而修改預期值。
