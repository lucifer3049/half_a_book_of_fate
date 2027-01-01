---
description: "Feature 002 八字命盤（BaZi Chart）實作任務清單"
---

# Tasks: 八字命盤（BaZi Chart）

**Input**: `specs/002-bazi-chart/` 的設計文件——[spec.md](./spec.md)、[plan.md](./plan.md)（v1.1.0，OD-01～OD-08）、[research.md](./research.md)（R-01～R-21）、[data-model.md](./data-model.md)、[contracts/openapi.json](./contracts/openapi.json)、[contracts/python-interface.md](./contracts/python-interface.md)、[quickstart.md](./quickstart.md)、[reviews/20261219-od-verification.md](./reviews/20261219-od-verification.md)

**Prerequisites**: 憲法 v2.0.1（`.specify/memory/constitution.md`）；Feature 001 曆法基礎層已合併；OD-01～05、OD-08 已於 2026-12-19 核准，OD-06、07 為非阻擋並依 plan 採用

**Tests**: 本 Feature 全部是核心領域、曆法、命理演算法、安全防護與 API 契約，測試 `MUST` 排在實作之前，先執行並記錄 Red，再實作到 Green（憲法「紅燈先行」）。

## 格式與慣例

- 任務格式：`- [ ] T### [P] [US#] 描述（含確切檔案路徑）〔追溯〕`。
  - `[P]`：檔案不同、且沒有未完成的依賴，可平行。
  - `[US#]`：只用在 User Story 階段；Phase 0、1、2、10 不加。
  - 〔追溯〕列出 FR、SC、US 情境（例：US3 #16）、OD、R 編號。
- 🔒：需專案負責人親自核准，代理不得代為核准或推定核准。⛔：停止規則，條件成立時停止並提報，不得繞過。
- **Red 的認定**（沿用 001 慣例）：測試要可收集、可執行。待實作的函式先建 `raise NotImplementedError` 樁。Red 的失敗原因 `MUST` 是 `NotImplementedError` 或斷言失敗，`MUST NOT` 是 `ImportError` 或收集錯誤。每個「確認 Red」任務都要把執行日期、失敗數／總數與失敗原因摘要寫進文末「Red／Green 紀錄」。
- **預期值來源**：
  - 預期值 `MUST NOT` 由被測系統自算。
  - 查表類：從素材（`專案素材/ba-zi-kai-fa-zi-liao-gui-ge-shu.md`，版本 2.4.6）逐格抄成測試內字面量。
  - 天文與交運類：由 001 的獨立節氣參考 fixture `backend/tests/reference/fixtures/solar_terms.csv`，經測試端獨立寫成的折算函式（不得 import `hbof.bazi`）或手算字面量推得。
  - 素材案例：寫成字面量 fixture，並附 provenance（素材檔名、章節、版本）。
- **資料**：只用素材基準案例、素材 §19.1 參考命例或合成資料，禁止真實使用者個資（FR-052、憲法 VII）。
- **禁止事項**：不得以任何方式降低或改寫預期值、跳過或停用測試、停用 lint、型別檢查或安全掃描；也不得捏造驗證輸出。遇到不一致時，依 ⛔ 停止並提報。
- 後端指令都在 `backend/` 執行（`uv run …`）；前端指令都在 `frontend/` 執行（`corepack pnpm …`）。Shell 為 Windows PowerShell。

## Path Conventions

- 後端：`backend/src/hbof/bazi/{domain,application,api}/`；001 的擴充只動 `backend/src/hbof/calendar/` 中 OD-01 列出的檔案。
- 後端測試：`backend/tests/{unit,unit/bazi,unit/calendar,contract,integration,reference,perf}/`。
- 前端：`frontend/src/`、`frontend/tests/{fixtures,component,e2e}/`。
- 設定與 CI：`compose.yaml`、`.github/workflows/`。

---

## Phase 0: 設計定案審查關卡（實作前）

**Purpose**: 依 AGENTS.md「兩個獨立審查關卡」的第一關，在 spec、plan、tasks 都備齊之後、任何實作開始之前，凍結設計。

- [x] T001 以 `sdd-review` 的 spec 角色獨立審查 `specs/002-bazi-chart/` 全部設計文件（spec、plan、research、data-model、contracts、quickstart、本 tasks.md），報告寫入 `specs/002-bazi-chart/reviews/<YYYYMMDD>-design-freeze-spec-review.md`。
  - 審查員不得是撰寫本 tasks 的代理。
  - `MUST` 逐條處理本檔末節「撰寫時發現的上游問題」U-01～U-08，並核對文末需求追溯表是否完整。
  - 首輪報告 `reviews/20261219-design-freeze-spec-review.md` 結論 FAIL（SPEC-001～009）；修正後 `MUST` 以同一角色複審，複審報告另存新檔，不改寫首輪報告。
  - 〔憲法「審查關卡」；AGENTS.md〕
- [x] T002 🔒 專案負責人核准設計定案；核准日期記入 T001 報告。
  - ✅ 2026-12-19 專案負責人核准設計定案（首輪 FAIL → 修正 `2be4a9b` → 複審 PASS WITH WARNINGS → SPEC-010、011 修正 `f66b7f8`）；紀錄見 `reviews/20261219-design-freeze-spec-review-2.md` §7。
  - U-01～U-08 已於 2026-12-19 由負責人全部依建議核准（見本檔末節），T001 審查只需確認上游文件已照裁決更新。
  - T001 首輪報告的 SPEC-001～009 已於 2026-12-19 由負責人核准修正，上游文件與本檔已同步（見本檔末節「設計定案審查（T001）修正紀錄」）。T002 確認設計定案與 T001 複審結果。
  - ⛔ 未核准前不得開始 Phase 1。
  - 裁決若要求修改上游文件，先修上游，再依裁決更新本檔受影響的任務。
  - 〔憲法 Governance〕

---

## Phase 1: Setup（共用基礎設施）

**Purpose**: 在已提交的前端依賴（`frontend/package.json`、`pnpm-lock.yaml`、`tools/openapi/`、`src/api/schema.gen.ts`）上補齊工程骨架，並調整後端的測試設定與套件目錄。

- [x] T003 移除 `frontend/pnpm-workspace.yaml` 中的 `minimumReleaseAgeExclude: [vue-router@5.7.6]`，之後在 `frontend/` 與 `frontend/tools/openapi/` 分別執行 `corepack pnpm install --frozen-lockfile --strict-peer-dependencies`，兩處都必須通過。
  - ⛔ 臺北時間 2026-12-20 01:42:55 之前不得執行。
  - 再以 `Get-FileHash` 核對 SHA-256，不同即停止並提報：
    - 兩份 lockfile 須與 `reviews/20261219-od-verification.md` 所載值相同（`C761D17B…`、`B37E53CC…`）。
    - `src/api/schema.gen.ts` 已因 SPEC-001 契約修正（2026-12-19 核准）以 `gen:api` 重新產生，須為 `DC90F53246322933605B3E4ECB55A3EBF51B01DE0915B312673BCBA2C030239B`（od-verification 所載 `D381A883…` 是修正前的值，已失效）。
  - 〔OD-02；R-15「發布時間」〕
  - ✅ 2026-12-20 18:40（臺北）執行，依負責人要求先做惡意程式檢查：`vue-router@5.7.6` registry 完整性雜湊與 lockfile 相同、無安裝腳本、未棄用，SLSA provenance 指向 `github.com/vuejs/router` tag `v5.7.6`（commit `c9f603db`）官方 release workflow；兩份 lockfile 均無 `requiresBuild` 套件。`pnpm audit`：openapi 工具 0 件；主專案 4 件 moderate（`minimatch`、`glob` 的 DoS／比對問題，僅經 dev 依賴 `@vue/test-utils → js-beautify` 引入，不進正式建置，非惡意程式），依 T003 不更動依賴，留待負責人決定。移除例外後兩處 frozen install 皆 exit 0；SHA-256 三項全符（`C761D17B…ADC5`、`B37E53CC…F69D`、`DC90F532…239B`）。pnpm 12 提示 `vue-router` 附帶 agent skill（`migrate-v5-experimental-router`）待核准；未核准，不會連結進任何代理設定。
- [x] T004 在 `frontend/package.json` 的 `scripts` 加入下列指令，保留既有的 `gen:api`，不新增也不更動任何依賴版本：
  - `dev`、`build`（`vue-tsc --noEmit && vite build`）、`preview`
  - `typecheck`（`vue-tsc --noEmit`）
  - `lint`（`eslint .`）、`format:check`（`prettier --check .`）
  - `test`（`vitest run`）、`test:e2e`（`playwright test`）
  - 〔OD-02；R-15、R-20〕
  - ✅ 2026-12-19 負責人核准：`lint` 改為 `eslint --flag unstable_native_nodejs_ts_config .`，並在 `package.json` 加 `"type": "module"`（見 T007）。
- [x] T005 [P] 建立 `frontend/tsconfig.json`、`frontend/tsconfig.app.json`、`frontend/tsconfig.node.json`。
  - 開啟 `strict`、`noUncheckedIndexedAccess`、`exactOptionalPropertyTypes`。
  - `include` 涵蓋 `src/**`、`tests/**`。
  - 以 TypeScript 6.0.3 編譯 `src/api/schema.gen.ts`，不得出錯。
  - 〔OD-02；R-15〕
- [x] T006 [P] 建立 `frontend/vite.config.ts`：
  - 使用 `@vitejs/plugin-vue`。
  - `server.proxy` 與 `preview.proxy` 都把 `/api` 轉到 `http://127.0.0.1:8000`，以維持同源。
  - `preview.headers` 設定 R-16 的完整 CSP 字串與 `Referrer-Policy: no-referrer`，讓 E2E 在相同 CSP 下執行。
  - `test` 區段：`environment: 'jsdom'`，`include: ['tests/component/**/*.spec.ts']`。
  - 建置產物不得含 inline script。
  - 〔R-16、R-17、R-18；FR-069〕
- [x] T007 [P] 建立 `frontend/eslint.config.ts`（flat config）、`frontend/.prettierrc`、`frontend/.prettierignore`。
  - ESLint 套用 typescript-eslint 與 eslint-plugin-vue 的 recommended 規則，並啟用 `vue/no-v-html: error`、`no-console: error`。
  - `.prettierignore` 排除 `src/api/schema.gen.ts`、`dist/`、`node_modules/`、`tools/openapi/node_modules/`。
  - ⛔ 如果 `eslint.config.ts` 要多裝依賴（例如 jiti）才能載入，停止並提報，不得自行新增依賴。
  - ✅ 已觸發此停止條件：ESLint 10.17.0 載入 `eslint.config.ts` 需要 jiti。2026-12-19 負責人核准不加依賴，改用 Node 24 原生 TypeScript 載入（ESLint 旗標 `unstable_native_nodejs_ts_config`），保留 `.ts` 設定檔；升級 ESLint 時須確認此旗標仍有效。另核准新增 `frontend/.gitattributes`（`* text=auto eol=lf`），避免 `core.autocrlf=true` 讓 `prettier --check` 與 T003 雜湊比對失敗。
  - 〔OD-02；R-15、R-16〕
- [x] T008 [P] 建立 `frontend/playwright.config.ts`：
  - 只用 Chromium，`testDir: 'tests/e2e'`。
  - `webServer` 兩項：後端在 `../backend` 執行 `uv run uvicorn hbof.main:app --host 127.0.0.1 --port 8000 --no-access-log`（`HBOF_ENV=development`、`HBOF_CORS_ALLOWED_ORIGINS` 明列 preview 來源），前端執行 `vite preview`。
  - 不設 retries 來掩蓋不穩定的測試。
  - 〔R-18〕
- [x] T009 建立最小前端殼：`frontend/index.html`（`lang="zh-Hant-TW"`，沒有 inline script）、`frontend/src/main.ts`、`frontend/src/App.vue`（空殼）。
  - 依序執行 `typecheck`、`lint`、`format:check`、`build`，全部要通過；把結果記入 Red／Green 紀錄的 Setup 列。
  - 〔OD-02〕
- [x] T010 [P] 修改 `backend/pyproject.toml` 的 `[tool.pytest.ini_options]`：
  - `markers` 新增 `exhaustive: R-14 518,400-chart regression (weekly schedule and manual dispatch only)`。
  - `addopts` 改為 `["--strict-markers", "-m", "not perf and not exhaustive"]`。
  - 修改前後各執行一次 `uv run pytest --collect-only -q`，確認既有測試的收集數不變。
  - 〔OD-07；R-14、R-20〕
- [x] T011 [P] 建立後端套件骨架：
  - `backend/src/hbof/bazi/__init__.py`（暫為 `__all__: list[str] = []`）、`backend/src/hbof/bazi/domain/__init__.py`、`backend/src/hbof/bazi/domain/tables/__init__.py`、`backend/src/hbof/bazi/application/__init__.py`、`backend/src/hbof/bazi/api/__init__.py`。
  - 測試目錄 `backend/tests/unit/bazi/__init__.py`。
  - `uv run ruff check`、`uv run pyright` 須通過。
  - 〔plan Project Structure〕

**Checkpoint**: 前端骨架可以型別檢查、lint 與建置；後端預設不跑 exhaustive 測試；`hbof.bazi` 套件可以匯入。

---

## Phase 2: Foundational（阻擋所有 User Story）

**Purpose**: 完成 OD-01 的 001 介面擴充、001 凍結回歸、匯入邊界、全站契約合併、共用錯誤碼、限流分桶、本文上限，以及 `hbof.bazi` 的代碼、模型、設定、版本、錯誤與路由骨架。

**⚠️ CRITICAL**: 本階段完成之前，任何 User Story 都不得開始。

### 2A. OD-01：001 曆法層介面擴充與凍結回歸

- [x] T012 建立 001 凍結基線：在任何程式碼變更之前，於 `backend/` 執行下列指令並把結果記入 Red／Green 紀錄。
  - `uv run pytest`（預設篩選）、`uv run ruff check`、`uv run pyright`。
  - `uv run python -c "import hbof.calendar as c; print(c.CALENDAR_RULE_VERSION)"`。
  - 產生並保存 001 預設設定的 `version_summary_code`。
  - 〔OD-01；R-02「版本」〕
- [x] T013 修訂 `specs/001-calendar-foundation/contracts/python-interface.md`（OD-01 已核准）：
  - §1 匯入清單加入 `ganzhi_of`、`year_ganzhi`、`ganzhi_offset`、`MomentInstant`。
  - §3 方法表加入 `jie_interval_at`、`moment_instants`，簽章、例外與筆數上限照 002 `contracts/python-interface.md` §7。
  - 標註修訂日期與條目。
  - 修訂後，既有的 `backend/tests/unit/calendar/test_public_interface.py` 會解析這份契約，因此應轉紅（`__all__` 不符；第 66 行的匯出數斷言由 T014 依 SPEC-002 擴充）。
  - 〔OD-01；FR-033；R-02〕
- [x] T014 [P] 擴充 `backend/tests/unit/calendar/test_public_interface.py`（SPEC-002，2026-12-19 負責人核准；比照 U-03、U-04，只擴充不放寬）。
  - 第 66 行 `len(names) == len(set(names)) == 41` 改為 45。
  - 001 原有的 41 個名稱以字面量清單保留，斷言全數仍在契約清單中；另斷言新增的恰為 `ganzhi_of`、`year_ganzhi`、`ganzhi_offset`、`MomentInstant` 4 個。
  - 同檔其他斷言（含 `SPEC_008_ADDITIONS`、`__all__` 與契約一致）不改。
  - 〔OD-01；FR-033；R-02；SPEC-002〕
- [x] T015 [P] 撰寫 `backend/tests/unit/calendar/test_ganzhi_offset.py`，測 `ganzhi_offset(gz, steps)`：
  - steps 取 0、±1、±59、±60、±61、±600，結果依 mod 60 循環。
  - 甲子 −1 為癸亥。
  - 傳入 `bool` 或非 `int` 時拋 `TypeError`。
  - 結果可以超出 1900–2100（純序號運算）。
  - 預期值：在測試內寫入素材 §5.1 的六十甲子字面量序列，`MUST NOT` 以 `ganzhi_of` 推算。
  - 〔FR-033；OD-01；R-02〕
- [x] T016 [P] 撰寫 `backend/tests/unit/calendar/test_jie_interval_at.py`，測 `CalendarService.jie_interval_at(instant_utc)`：
  - naive datetime 拋 `ValueError`。
  - 查詢範圍是 `[1898 小寒, 2101 大雪)`：首界本身可以查；末界與末界之後、首界之前都拋 `ValueError`。
  - 涵蓋跨 1900 年與 2100 年的區間。
  - 帶秒的時刻與 001 對外的整分鐘節時刻比較：公開分鐘 T 的前 1 秒屬前一區間，T 本身屬新區間（左閉右開）。
  - 預期的節時刻取 `solar_terms.csv` 中 `rounding_ambiguous=false` 的列的 `rounded_minute_utc`，不取系統輸出。
  - 回傳結構依 002 `contracts/python-interface.md` §7。
  - 〔OD-01；FR-029、FR-039；R-02；Edge Cases「支援範圍端點」〕
  - ✅ 2026-12-19 主代理審查接受：`solar_terms.csv` 只涵蓋 1899 大雪～2101 小寒，缺 1898 小寒、2101 立冬、2101 大雪。三個界的預期值改以該 fixture 自己的兩支獨立產生工具（`build_solar_terms_shouxing.py`、`build_solar_terms_pyephem.py` 的 `rows_for_year`，不用 Skyfield、不用被測系統）離線算出，兩來源取到的分鐘相同且不在模糊區間，寫成字面量並在 docstring 註明出處；工具與 fixture 未改。
- [x] T017 [P] 撰寫 `backend/tests/unit/calendar/test_moment_instants.py`，測 `CalendarService.moment_instants(inp)`。筆數：
  - 等級 A：1 筆，`instant_utc` 與 `CalendarResult.moment.instant_utc` 相同，`clock_local` 是去掉偏移後的同一個鐘面讀數。
  - 等級 B：一般時辰 120 筆；早子、晚子各 60 筆。
  - 等級 C、D：一般日 1,440 筆。

  夏令時間與時區不連續：
  - 春季跳時日（`America/New_York` 2024-03-10）1,380 筆，不補跳過的分鐘。
  - 秋季回撥日（同區 2024-11-03）1,500 筆：重複的讀數保留兩次，依 UTC 排序並去重。
  - `Australia/Lord_Howe` 2024-10-06 的 30 分鐘不連續，1,410 筆。
  - 全空窗口（`Pacific/Apia` 2011-12-30 整日被跳過）回 `CAL_NONEXISTENT_LOCAL_TIME`。

  其他：
  - 窗口跨元旦（12-31 晚子時）。
  - `Asia/Kolkata` 1900-01-15 07:30 的 `instant_utc` 為 02:08:50，秒數保留，不截斷。
  - 每筆 `clock_local` 的秒都為 0。
  - 所有筆數都不超過上限：B 240 筆；早子、晚子各 120 筆；C、D 2,880 筆。
  - 無效輸入回傳的錯誤碼與 `resolve_birth_moment` 相同（以字面量錯誤碼斷言）。

  預期值依 IANA tzdb 轉換表手算，推導寫在測試 docstring。
  〔OD-01；FR-039；R-02、R-07〕
- [x] T018 建立 Red 樁並確認 Red：
  - 在 `backend/src/hbof/calendar/domain/sexagenary.py` 加入 `ganzhi_offset` 樁。
  - 在 `backend/src/hbof/calendar/domain/models.py` 加入 `MomentInstant`（frozen dataclass：`instant_utc`、`clock_local`）。
  - 在 `backend/src/hbof/calendar/application/service.py` 加入 `jie_interval_at`、`moment_instants` 樁（`raise NotImplementedError`）。
  - 在 `backend/src/hbof/calendar/__init__.py` 匯出上述名稱。
  - 執行 T015～T017 的測試並記錄 Red。T014 與 `__all__` 的契約比對屬契約解析，樁匯出後即通過，照實記錄，不要求 Red。
  - 〔OD-01〕
- [x] T019 實作 `ganzhi_offset`，並在 `backend/src/hbof/calendar/__init__.py` 公開匯出 `ganzhi_of`、`year_ganzhi`、`ganzhi_offset`。
  - 只新增，不改變既有函式的行為。
  - 〔FR-033；OD-01；R-02〕
- [x] T020 實作 `CalendarService.jie_interval_at`：
  - 包裝既有的 `hbof.calendar.domain.solar_terms.jie_interval_at`（`solar_terms.py:97`），沿用 1898–2101 年度快取。
  - 輸入正規化為 UTC 並保留秒；不合法時拋 `ValueError`。
  - 〔FR-029；OD-01；R-02〕
- [x] T021 實作 `CalendarService.moment_instants`：
  - 依 001 `clock_window` 在當地 `[start, end)` 逐個 :00 整分鐘列舉，取有效的 UTC 對應，依絕對時刻排序並去重。
  - 驗證與錯誤路徑和 `resolve_birth_moment` 共用同一段程式（必要的抽取重構不得改變任何既有結果）。
  - 〔FR-039；OD-01；R-02〕
- [x] T022 確認 OD-01 的 Green 與 001 凍結回歸。
  - T014～T017 全綠。
  - 001 全部既有測試的通過數與 T012 基線相同。
  - `CALENDAR_RULE_VERSION` 仍是 `1.0.0`；預設設定的 `version_summary_code` 與 T012 相同。
  - 001 契約測試照常通過（此時尚未掛 bazi router）。
  - `git diff --stat` 顯示 `backend/tests/` 中 001 既有測試檔只有已核准的擴充改寫（U-03、U-04、SPEC-002；此時只有 T014 的 `test_public_interface.py`），其餘零修改。
  - ruff、pyright 通過。
  - 〔OD-01；R-02〕

### 2B. 匯入邊界、全站契約、錯誤碼、限流與本文上限

- [x] T023 [P] 擴充 `backend/tests/unit/test_architecture_boundaries.py`，新增八字邊界掃描 `scan_bazi_boundary`。

  合法：
  - 唯一的例外配對是 `hbof.bazi.api` 匯入 `hbof.calendar.api.schemas`。
  - `CALENDAR_API_IMPORTERS` 仍等於 `{"hbof.main"}`。

  既有 001 掃描的擴充（SPEC-002，2026-12-19 負責人核准；只擴充不放寬）：
  - 同檔第 192–204 行的 `scan_calendar_boundary` 明確放行唯一配對 `(hbof.bazi.api.*, hbof.calendar.api.schemas)`，不把 `hbof.bazi.api` 加進 `CALENDAR_API_IMPORTERS`。
  - 新增正例：`hbof.bazi.api.schemas` 匯入 `hbof.calendar.api.schemas` 不判違規。001 原有的判定與反例全數保留。

  `hbof.bazi.domain` 不得匯入下列任何一項：
  - `fastapi`、`pydantic`、`starlette`、`skyfield`、`zoneinfo`。
  - `hbof.calendar` 的 domain、astronomy、timezone、application、data 子套件。

  其他匯入限制：
  - `hbof.bazi` 以外的模組只能匯入 `hbof.bazi` 頂層。
  - 只有 `hbof.main` 可以匯入 `hbof.bazi.api`。
  - `import hbof.bazi` 不得載入 FastAPI。

  反例（以記憶體中的合成原始碼餵給掃描器，每一例都 `MUST` 判為違規）：
  - `hbof.bazi.api` 匯入 `hbof.calendar.api.router`。
  - `hbof.bazi.api` 匯入 `hbof.calendar.api` 套件本身。
  - `hbof.bazi.domain` 或 `hbof.bazi.application` 匯入 `hbof.calendar.api.schemas`。

  〔R-01；OD-01；FR-053〕
- [x] T024 [P] 撰寫 `backend/tests/contract/test_contract_merge.py`，測合併規則（合併函式放在 `backend/tests/contract/conftest.py`）。
  - 三種失敗情形各一案例：同一 path＋method 同時出現在兩份契約；白名單以外的同名 schema 內容不同；共用 schema 缺少 001 既有的列舉值或欄位。
  - 正向案例：合併 001 與 002 兩份 `contracts/openapi.json`，paths 為兩者聯集且不重複，同名 schema 共 36 個；只有 `ErrorCode`、`ErrorDetails` 兩者不同，且都在白名單內；合併後 `ErrorCode` 共 25 個（001 的 21 個加 4 個 `BAZI_*`），與 002 契約所載版本相同。
  - 〔R-12；OD-01〕
- [x] T025 [P] 撰寫 `backend/tests/contract/test_contract_site.py`。

  全站層：
  - `create_app(...).openapi()` 與合併後的全站契約以既有 `diff_openapi`（`backend/tests/contract/conftest.py:135`）完整比對，結果要是空清單。
  - 比對規則不得放寬，也不設忽略清單。

  模組層：
  - 001 契約所載的五條 `/api/v1/calendar/` 路徑與 `/healthz`，其請求與回應 schema 逐項比對 001 契約。
  - `/api/v1/bazi/chart` 比對 002 契約。
  - 錯誤碼歸屬：曆法端點的回應 `MUST NOT` 出現 `BAZI_*`。

  既有測試的處理（U-04 已於 2026-12-19 經負責人核准）：
  - `backend/tests/contract/test_contract_solar_terms.py:43–49` 與 `backend/tests/contract/test_error_code_matrix.py:765–772` 目前是以 001 契約比對整份應用程式文件，改為上述模組層比對。
  - 全站完整性由本檔的全站層比對承擔，001 原有的每一項斷言都要保留。

  〔R-12；OD-01；FR-053、FR-054〕
- [x] T026 [P] 擴充 `backend/tests/unit/shared/test_errors_http.py`。
  - 4 個新錯誤碼及其 HTTP 狀態：`BAZI_GENDER_REQUIRED`、`BAZI_GENDER_INVALID`、`BAZI_UNKNOWN_RULE_SETTING` 為 422，`BAZI_RATE_LIMITED` 為 429。
  - 以字面量清單斷言 001 的 21 個錯誤碼及其狀態完全不變。
  - 全集共 25 個。
  - 第 141 行的 `len(ErrorCode) == 21`，依 U-03（2026-12-19 負責人核准）改寫為「001 子集 21 碼不變、全集 25 碼」。
  - 同檔另兩處依 SPEC-002（2026-12-19 負責人核准，只擴充不放寬）改寫：
    - 第 139–140 行以 001 契約比對整個 `ErrorCode`：改為 001 契約的 21 碼（順序與值）以保序子序列保留於全集中且不變（濾出全集中屬於 001 契約的碼，順序與值等於 001 契約；`BAZI_*` 依 002 契約排在 `CAL_*` 與 `API_*` 之間，不是前 21 碼），全集 25 碼與 002 契約的 `ErrorCode.enum` 相同。
    - 第 158–174 行 `test_error_models_match_contract_components`：`ErrorCode`、`ErrorDetails` 改比對 002 契約（全站版本），並斷言 001 契約版本的列舉值與欄位全數保留；其餘 schema（`ErrorResponse`、`ErrorBody`、`AmbiguousTimeCandidate`、`Occurrence`、`UtcOffset`）照舊比對 001 契約。
  - 〔FR-050；R-12；SPEC-002〕
- [x] T027 [P] 擴充 `backend/tests/unit/shared/http/test_rate_limit.py`，測依前綴分桶。

  兩桶互不消耗：
  - 同一來源用盡 `/api/v1/calendar/` 的額度後，`/api/v1/bazi/` 仍可通過；反向亦同。
  - 兩桶都套用 `HBOF_RATE_LIMIT_PER_MINUTE`（60）與 `HBOF_RATE_LIMIT_BURST`（20）：第 21 個突發請求被拒。

  429 回應：
  - 錯誤碼依前綴：曆法回 `CAL_RATE_LIMITED`，八字回 `BAZI_RATE_LIMITED`。
  - 都帶 `Retry-After`。

  其他：
  - `/healthz` 不受限流。
  - 不同來源各自計數（含 IPv6 以 /64 分桶）。
  - 兩前綴以外的路徑（`/api/v1/calendar/`、404 路徑、`/docs` 等）維持共用曆法 bucket、回 `CAL_RATE_LIMITED`，行為不變（U-02，2026-12-19 核准）。

  〔OD-08；FR-050、FR-054；SC-012；R-12〕
- [x] T028 [P] 擴充 `backend/tests/unit/shared/http/test_body_limit.py` 與 `backend/tests/unit/shared/test_config.py`。
  - `body_limit_overrides` 含 `("/api/v1/bazi/", 4096)`，且優先於 `HBOF_MAX_BODY_BYTES`。
  - `/api/v1/bazi/chart` 本文 4,096 bytes 通過大小檢查；4,097 bytes 回 413 `API_PAYLOAD_TOO_LARGE`。
  - 沒有 `Content-Length` 的分塊傳輸超過上限時，同樣回 413。
  - `backend/tests/unit/shared/test_config.py:274–276` 的 `body_limit_overrides` 精確斷言，依 SPEC-002（2026-12-19 負責人核准，只擴充不放寬）改為：保留 `(CALENDAR_API_PREFIX, CALENDAR_MAX_BODY_BYTES)`，新增 `("/api/v1/bazi/", 4096)`；同函式其餘斷言不改。
  - 〔OD-08；R-12；SPEC-002〕
- [x] T029 確認 T023～T028 為 Red。
  - 掃描器 `scan_bazi_boundary` 與合併函式先建 `raise NotImplementedError` 樁；錯誤碼與設定以斷言失敗呈現。
  - 記錄 Red。
  - 〔憲法紅燈先行〕
- [x] T030 [P] 實作 `backend/tests/unit/test_architecture_boundaries.py` 中的 `scan_bazi_boundary`，並在 `scan_calendar_boundary` 加入 T023 的唯一配對放行（SPEC-002）。
  - `CALENDAR_API_IMPORTERS` 維持 `{"hbof.main"}`。
  - `hbof.bazi.*` 內部路徑的禁令只由 AST 測試強制；Ruff `TID251` 維持只對 001 內部子模組的禁令，不修改 `backend/pyproject.toml`（SPEC-006）。
  - 〔R-01；SPEC-002、SPEC-006〕
- [x] T031 [P] 在 `backend/tests/contract/conftest.py` 實作合併函式與 fixture `site_contract`（讀 001、002 兩份契約），以及模組層比對的 helper。
  - `diff_openapi` 本身的規則不改。
  - 〔R-12〕
- [x] T032 [P] 在 `backend/src/hbof/shared/errors.py` 的 `ErrorCode` 新增 4 個 `BAZI_*`（順序依 002 契約 `ErrorCode.enum`），並加入狀態對應（`_STATUS`）與固定英文開發者訊息（`_MESSAGES`；`test_errors_http.py:150–156` 會遍歷全部錯誤碼）。
  - 001 的錯誤碼與對應不動。
  - 〔FR-050；R-12〕
- [x] T033 修改 `backend/src/hbof/shared/http/rate_limit.py`：`RateLimitMiddleware` 依路徑前綴選擇 token bucket 與錯誤碼。
  - 兩組 bucket 共用同一組 `AppSettings` 限流值，不新增環境變數。
  - 必要時同步 `backend/src/hbof/main.py` 中介層的組裝。
  - 〔OD-08；R-12〕
- [x] T034 [P] 在 `backend/src/hbof/shared/config.py` 新增 `BAZI_API_PREFIX = "/api/v1/bazi/"`、`BAZI_MAX_BODY_BYTES = 4 * 1024`，並把它加入 `body_limit_overrides`。
  - 〔OD-08；R-12〕

### 2C. `hbof.bazi` 骨架：代碼、模型、設定、版本、錯誤、服務與路由

- [x] T035 [P] 撰寫 `backend/tests/unit/bazi/test_codes.py`：`hbof.bazi.domain.codes` 中每個列舉的值集合，必須等於 `specs/002-bazi-chart/contracts/openapi.json` 對應 schema 的 `enum`（測試解析契約 JSON），且與 data-model §1.1～§1.19 一致。
  - 涵蓋 `TenGod`、`QiPosition`、`GrowthStage`、`NayinCode`、`PillarPosition`、`RelationType`、`FuyinType`、`ShenshaCode`、`GejuName`、從格與化氣代碼（含 `CongGates` a–g、`HuaqiGates` 1、2、3、4、5a、5b、6、7）、流年歸屬與段狀態、`EventType`、`EventTargetKind`、`UndeterminedReason`、`PartialBasis`、提示代碼、`BaziErrorCode`。
  - 代碼只能是語言中立的識別字（正則 `^[A-Z0-9_]+$` 或契約列舉原值）。
  - 〔FR-042、FR-047；data-model §1〕
- [x] T036 [P] 撰寫 `backend/tests/unit/bazi/test_settings.py`。

  設定項目與預設：
  - 共 15 個鍵：13 項可切換，加 2 項固定（`xiaoyun=not_shown`、`fuyin_scope=natal_included`）。
  - 各項預設值等於 FR-040 括號內的字面量。
  - `settings_applied` 一律是完整的 15 項。
  - 曆法層預設補入：未提供時補 `lichun`／`advance`／`follow_day_pillar`／`off`／`utc_plus_8`；只提供部分時，使用者提供的值保留。

  性別：
  - 省略或 `null` → `BAZI_GENDER_REQUIRED`。
  - `""` 或 `"x"` → `BAZI_GENDER_INVALID`。

  設定錯誤：
  - 固定設定給其他值（`xiaoyun=show`、`fuyin_scope=yun_only`），或給未支援的值（學堂「只看支放寬版」、詞館「日干臨官支」推導）→ `BAZI_UNKNOWN_RULE_SETTING`。
  - 未知鍵 → 細節以 `<unknown>` 遮蔽，不回顯原鍵名。
  - 有多個錯誤時，以鍵名字母序回第一個；兩種送出順序的結果相同。

  錯誤判定順序：性別必填 → 性別值 → `bazi_settings` → 曆法層。例如缺性別且時區不合法時，回 `BAZI_GENDER_REQUIRED`。

  〔FR-040、FR-041、FR-050；US7 #8；R-05〕
- [x] T037 [P] 撰寫 `backend/tests/unit/bazi/test_rule_version.py`。
  - `BAZI_RULE_VERSION == "1.0.0"`，`BAZI_MATERIAL_VERSION == "2.4.6"`。
  - 版本摘要（2026-12-20 負責人裁決，research R-04）：`{"bazi_rule_version":"1.0.0","settings":{15 項}}` 的正規化 JSON（遞迴鍵名排序、緊湊分隔、UTF-8、非 ASCII 不跳脫、無 BOM、無尾端換行）取 SHA-256，輸出 64 字元小寫十六進位；001 `version_summary_code` 不變。預期值由測試以 `hashlib` 對手寫的字面量 JSON 字串自行計算，不呼叫系統的正規化函式。
  - 涵蓋：預設設定、每一項可切換設定逐一改值、固定設定（`xiaoyun`、`fuyin_scope`）出現在 JSON 中、規則版本變更會改變摘要。
  - 只要任一設定不同，摘要就不同；鍵的順序不影響摘要。
  - 實作不得 import 曆法內部套件（由 T023 把關）。
  - 〔FR-041、FR-042；US1 #5；R-04〕
- [x] T038 [P] 撰寫 `backend/tests/unit/bazi/test_public_interface.py`。
  - `hbof.bazi.__all__` 等於 002 `contracts/python-interface.md` §1 的匯入清單；測試直接解析契約文件（比照 001 T082 的作法）。
  - `BaziService` 的方法 `chart`、`rule_version`、`default_settings` 的簽章符合 §3。
  - `BaziChartInput(moment, gender, bazi_settings)` 符合 §3.1。
  - `BaziError` 帶 `code` 與白名單 `details`。
  - `import hbof.bazi` 不載入 FastAPI。
  - 〔FR-053；python-interface §1、§3、§4〕
- [x] T039 [P] 撰寫 `backend/tests/contract/test_contract_bazi_errors.py`，以 HTTP 呼叫 `POST /api/v1/bazi/chart`。

  錯誤碼：
  - 16 個錯誤碼（12 個 `CAL_*` 領域碼、4 個 `BAZI_*`）逐一觸發。
  - `CAL_*` 的碼與 `details` 須與 001 `resolve_birth_moment` 對同一輸入拋出的 `CalendarError` 完全相同。

  傳輸層錯誤：
  - `gender` 為 `123`、`true`、`[]`、`{}` 時回 400 `API_REQUEST_MALFORMED`。
  - 4,097 bytes 回 413。
  - 不允許的 `Origin` 回 403 `API_ORIGIN_NOT_ALLOWED`。
  - 錯誤的方法回 405，帶尾斜線的路徑回 404。
  - 超過限流回 429 `BAZI_RATE_LIMITED` 並帶 `Retry-After`。

  錯誤回應的結構與限制：
  - 所有錯誤回應都通過 002 契約的 `ErrorResponse` 驗證。
  - 錯誤時不產出任何命盤欄位。
  - 回應本文不回顯出生時刻、經度、性別或時區名稱。
  - 錯誤順序與 T036 相同（以 HTTP 驗證）。

  〔FR-004、FR-050、FR-051、FR-054；SC-008；US5 #4；R-05、R-12〕
- [x] T040 [P] 建立字面量 fixture 模組 `backend/tests/reference/bazi_material_cases.py`（2026-12-20 負責人裁決：001 `test_fixture_provenance.py` 規定 `fixtures/` 只收 `.csv`、`.provenance.json` 與授權聲明，故移出 `fixtures/`；001 測試零修改、不加白名單例外），並撰寫 `backend/tests/reference/test_bazi_fixture_provenance.py`。
  - 模組先收錄 §18.1 示範命盤（1990-05-15 10:30 Asia/Taipei、男）、§19 案例 1–6、US1 #3（2024-02-10 23:30）。
  - 每筆 case 都附 provenance：素材檔名、章節、版本 2.4.6，或「spec 情境編號／合成」。
  - provenance 測試檢查每筆 case 欄位齊全，且不含任何真實個資欄位（例如姓名）。
  - 後續 Story 會在同一模組追加 case。
  - 〔FR-052；R-13「素材案例」〕
- [x] T041 確認 T035～T040 為 Red。
  - 在 `backend/src/hbof/bazi/domain/{codes,errors,rule_version,settings,models}.py`、`backend/src/hbof/bazi/application/service.py`、`backend/src/hbof/bazi/api/{schemas,router}.py` 建立樁，未實作的部分 `raise NotImplementedError`。
  - T040 的 provenance 自檢屬夾具結構檢查，fixture 建好即通過，不要求 Red；照實記錄首次結果。
  - 記錄 Red。
  - 〔憲法紅燈先行〕
- [x] T042 [P] 實作 `backend/src/hbof/bazi/domain/codes.py`：data-model §1 的全部代碼都寫成 `StrEnum`。
  - 〔FR-042；data-model §1〕
- [x] T043 [P] 實作 `backend/src/hbof/bazi/domain/errors.py`：`BaziErrorCode` 與 `BaziError`。
  - `details` 只允許白名單欄位，未知名稱以 `<unknown>` 表示。
  - 〔FR-050、FR-051；data-model §1.19、§4〕
- [x] T044 實作 `backend/src/hbof/bazi/domain/rule_version.py` 與 `backend/src/hbof/bazi/domain/settings.py`。
  - 15 項設定的驗證與預設、曆法預設補入、錯誤順序、版本摘要（依 T037 與 research R-04 的正規化規則，自行以 `hashlib`、`json` 實作，不 import 曆法內部）。
  - 〔FR-003、FR-040、FR-041；R-04、R-05；data-model §1.18、§2.2〕
- [x] T045 實作 `backend/src/hbof/bazi/domain/models.py`：data-model §2.1～§2.27 的不可變模型。
  - 全部是 frozen dataclass，以整數內部單位運算（R-03）；對外以 `Decimal` 與 `Percent(percent, numerator, denominator)` 表示。
  - 每個可為 null 的欄位都要對應 `UndeterminedField`。
  - 〔FR-043、FR-044；R-03、R-06；data-model §0、§2〕
- [x] T046 實作 `backend/src/hbof/bazi/api/schemas.py`：Pydantic request／response 模型，產生的 schema 要與 `contracts/openapi.json` 逐欄一致。
  - 曆法段直接重用 `hbof.calendar.api.schemas` 的 schema 與序列化函式，不另寫。
  - `bazi_settings` 允許額外欄位進入領域層驗證；`gender` 為可選字串。
  - 〔FR-001、FR-054；R-01、R-05、R-12〕
- [x] T047 實作 `backend/src/hbof/bazi/application/service.py` 的 `BaziService` 骨架，並在 `backend/src/hbof/bazi/__init__.py` 匯出 python-interface §1 的清單。
  - 流程：依 R-05 順序驗證 → 補曆法預設 → 呼叫 001 `CalendarService.resolve_birth_moment`（`CalendarError` 原碼與原 `details` 透傳）→ 把命盤組裝交給 `domain/chart.py`。組裝目前是樁（`raise NotImplementedError`），由各 Story 逐步完成。
  - 不寫任何含輸入內容的日誌。
  - 〔FR-002、FR-003、FR-004、FR-051、FR-053；R-05、R-21〕
- [x] T048 實作 `backend/src/hbof/bazi/api/router.py`，並在 `backend/src/hbof/main.py` 掛載 router、更新 API 標題，以及 `BaziError` 的錯誤處理。
  - `POST /api/v1/bazi/chart` 用同步 `def`；錯誤回應格式與 001 一致。
  - 〔FR-050、FR-054；R-12；python-interface §5〕
- [x] T049 確認 Phase 2 的 Green。
  - T023～T040 全綠，含 T025 全站契約與模組層比對。
  - 全部既有測試通過；與 T012 基線相比，001 測試只允許已核准的擴充改寫（U-03、U-04、SPEC-002：T014、T023、T025、T026、T028 所列各處），其餘零修改。
  - `uv run ruff check`、`uv run pyright` 通過。
  - 〔憲法驗證誠信〕

**Checkpoint**:
- 001 擴充完成且凍結行為不變。
- 全站 OpenAPI 合併契約通過。
- 八字端點的驗證、錯誤透傳、限流、本文上限都可以經 HTTP 驗證。
- 命盤組裝仍是樁。

---

## Phase 3: User Story 1 - 完整出生資料排出四柱與每柱衍生欄位（Priority: P1）🎯 MVP

**Goal**: 以曆法層回傳的四柱為基礎，產出日主與每柱衍生欄位（十神、藏干與藏干十神、十二長生、納音、空亡），並附採用設定、版本、提示代碼與邊界旗標延伸。

**Independent Test**: 以八字素材 §19 案例 1–6（Asia/Taipei、預設設定）排盤，比對四柱；再以 §18.1 示範命盤逐欄比對每柱的十神、藏干十神、長生、納音，以及空亡。

### Tests for User Story 1（MANDATORY — 先寫，實作前確認 FAIL）⚠️

> **RED GATE**：T050～T053 須先執行，並記錄失敗（`NotImplementedError` 或斷言失敗）。

- [x] T050 [P] [US1] 撰寫 `backend/tests/unit/bazi/test_tables_basic.py`，逐格比對全查表；預期值全部從素材抄成字面量。
  - 十神 10×10（素材 §7.1）。
  - 藏干 12 支，預設軟體版：巳為丙（本氣）、庚（中氣）、戊（餘氣），附各氣位與權重 w（專氣 12、本氣 10、中氣 5、餘氣 3，十分之一單位）（§4.1）。
  - 十二長生 10×12，預設火土同宮（§9）。
  - 納音 60（§5.2），含納音五行。
  - 旬空 60（§11.3）。
  - 〔FR-008～FR-012；SC-002；R-03、R-04〕
- [x] T051 [P] [US1] 撰寫 `backend/tests/unit/bazi/test_pillars.py`，以 §18.1 四柱（庚午 辛巳 庚辰 辛巳）直接呼叫 `domain/pillars.py` 的建構函式，逐欄斷言。
  - 日主：庚、陽金。
  - 每柱：天干、地支、甲子序號、干支五行、陰陽；天干十神（日柱標日主）；藏干列表（含順序、氣位、w、藏干十神）；日主在該柱地支的長生；納音代碼與納音五行；`in_void`（主空亡依日柱旬、輔空亡依年柱旬）。
  - FR-044 證據：十神與長生附日主與對照干支；藏干與納音附查表代碼；空亡附所屬旬。
  - 預期值取 §18.1 與 US1 #1 的字面量。
  - 〔FR-006～FR-012、FR-044；US1 #1；SC-001〕
- [x] T052 [P] [US1] 撰寫 `backend/tests/reference/test_bazi_material_cases.py`（以 `reference` marker 標記），使用 T040 的 fixture，以真實 `CalendarService` 取得四柱，再交給 `pillars` 建構函式。
  - US1 #2：§19 案例 1–6 的四柱與素材一致（案例 4 為癸卯 乙丑 丁酉 丙午）。
  - US1 #1：§18.1 每柱衍生欄位。
  - US1 #3：2024-02-10 23:30 為甲辰 丙寅 乙巳 丙子，日主乙；晚子時進一日，時干跟隨日柱日干。
  - 〔FR-002、FR-006、FR-007；SC-001；US1 #1–#3〕
- [x] T053 [P] [US1] 撰寫 `backend/tests/unit/bazi/test_chart_meta.py`（中繼資料）與 `backend/tests/unit/bazi/test_boundary_flag_extensions.py`（旗標延伸的 US1 階段範圍，由 `test_chart_meta.py` 拆出），測 `domain/chart.py`。
  - `test_chart_meta.py`（中繼資料）：
    - US1 #5：`settings_applied` 列出曆法 5 項加八字 15 項（含預設值）、`BAZI_RULE_VERSION`、`BAZI_MATERIAL_VERSION`、八字版本摘要、曆法 `RuleManifest` 原樣內嵌。
    - FR-041：採用設定與版本摘要。
    - FR-049：固定的文化提示代碼一律出現。
    - FR-043：輸出沒有任何時間戳、請求識別碼或隨時間變動的鍵。
    - US1 #4 的柱層部分：只改性別時，四柱、每柱衍生欄位與設定摘要完全相同。
  - `test_boundary_flag_extensions.py`（FR-005，依 data-model §2.26；US1 階段只驗依賴規則，不驗整盤組裝）：
    - US1 階段的案例：BF-01～BF-16、BF-20～BF-26、BF-30、BF-32；BF-31 的詞彙、RFC 6901 語法、無萬用字元與排序部分；BF-17～BF-19 的依賴集合（可解析規則去除前），以及可解析規則本身（以合成的 null 祖先輸入驗證）。
    - 留給 T138 的案例：BF-17～BF-19 的端對端結果（實際部分命盤上的去除）、BF-27～BF-29，以及 BF-31 在實際命盤實例上的可解析性。不得在 US1 宣告這些案例已驗證。
    - 輸入只用 001 公開介面（`CalendarService.resolve_birth_moment`，data-model §2.26.9 的 E1～E21 與多旗標例）或合成 `BoundaryFlag`。合成旗標 `MUST` 與底盤的 `settings_applied`、`data_quality_grade` 一致（例如含 `year_pillar` 的 `TRUE_SOLAR_TIME_SENSITIVE`、`LOCAL_LUNAR_TABLE_MAY_DIFFER` 只能配農曆年界）。節交接時刻只取 `backend/tests/reference/fixtures/solar_terms.csv`（驚蟄 `:1652`、立春 `:1650`），遵守 ±1 分鐘邊界測試要求。
    - 測試獨立性：預期清單一律人工撰寫為字面量，依 data-model §2.26 確認；核對完整集合與次序，並斷言不應出現的 pointer（例如 E1 不得有 `/pillars/year`、`/dayun/direction`；E9 不得有 `/pillars/hour`）；只用素材、公開參考 fixture 或合成資料。`MUST NOT` import 正式依賴表或呼叫待測函式產生預期，`MUST NOT` 複製舊 Gemini 清單，`MUST NOT` 只驗非空或部分欄位，`MUST NOT` 刪除正確斷言換取 Green。
    - BF-30：以字面量列出 001 出生時刻情境的 16 個 `affected_fields` 欄位與分類（data-model §2.26.4），以 001 公開介面語料至少觸發每個欄位一次；並斷言 `lunar_date`、`lunar_year_info` 與任一虛構欄位會 fail loud（拋例外），不得回空清單。不讀 001 私有快照。
    - BF-32：延伸前後 `calendar.boundary_flags` 與 `calendar.limitations` 相等。
    - 既有 `test_chart_meta.py` 的旗標延伸測試搬入本檔並依 §2.26 修正預期（裁決 H-10，差異見檔末「FR-005 依賴規則裁決」）；仍然正確的斷言保留（例如等級 C 1996-06-18 無旗標 → `()`）。
  - 〔FR-005、FR-041、FR-043、FR-049；US1 #4、#5；data-model §2.26；research R-22〕
- [x] T054 [US1] 確認 Red。
  - 在 `backend/src/hbof/bazi/domain/tables/{hidden_stems,ten_gods,growth,nayin,xunkong}.py`、`backend/src/hbof/bazi/domain/pillars.py`、`backend/src/hbof/bazi/domain/chart.py` 建立樁（`raise NotImplementedError`），再執行 T050～T053 並記錄。

### Implementation for User Story 1

- [x] T055 [P] [US1] 實作 `backend/src/hbof/bazi/domain/tables/hidden_stems.py`（預設軟體版藏干與氣位、w）與 `backend/src/hbof/bazi/domain/tables/ten_gods.py`（十神 10×10）。
  - 皆為不可變常數。
  - 〔FR-008、FR-009；R-03、R-04〕
- [x] T056 [P] [US1] 實作 `backend/src/hbof/bazi/domain/tables/growth.py`（預設火土同宮）、`backend/src/hbof/bazi/domain/tables/nayin.py`、`backend/src/hbof/bazi/domain/tables/xunkong.py`。
  - 〔FR-010～FR-012；R-04〕
- [x] T057 [US1] 實作 `backend/src/hbof/bazi/domain/pillars.py`：`DayMaster`、`PillarDetail`、`HiddenStem`、`VoidResult` 的建構，以及 FR-044 證據。
  - 干支工具只用 `hbof.calendar` 公開匯出的 `ganzhi_of`。
  - 〔FR-006～FR-012、FR-033、FR-044；data-model §2.6～§2.8、§2.11〕
- [x] T058 [US1] 在 `backend/src/hbof/bazi/domain/chart.py` 實作 `BaziMeta` 組裝、提示代碼與 `BoundaryFlagExtension`。
  - 各衍生區段（整盤結構、關係、神煞、格局、大運、流年）此時仍是樁。
  - 旗標延伸依 data-model §2.26 的統一依賴規則實作：38 項 pointer 詞彙與次序、具名集合 Y／M／D／H／J／L、`deps(field, ctx)` 對照表（`ctx` 只取 `settings_applied.year_boundary` 與 `data_quality_grade`）、父子吸收、可解析規則（輸入為該命盤中為 null 的柱與 `dayun`）。
  - 以資料表加少量條件實作，純函式、只用標準函式庫；`MUST NOT` 依旗標名稱分支，`MUST NOT` import `hbof.calendar` 內部模組，`MUST NOT` 改寫 001 結果物件。不建立規則引擎；檔案過長時可拆出 `domain/flag_extension.py`。
  - 對照表沒有的上游欄位拋內部例外（回 `API_INTERNAL_ERROR`），不得靜默忽略或回空清單。
  - 〔FR-005、FR-041、FR-049；data-model §2.3、§2.26；research R-22〕
- [x] T059 [US1] 確認 US1 Green：T050～T053 全綠，ruff 與 pyright 通過，記錄。

**Checkpoint（MVP）**:
- 四柱與每柱衍生欄位可在領域層產出，並以素材 §18.1、§19 驗證。
- 中繼資料、提示代碼與旗標延伸的依賴規則已完成；旗標延伸在部分命盤與候選命盤上的端對端驗證在 T138。
- 依 openapi，`BaziChart` 的 `relations`、`shensha`、`five_element_distribution` 必填，`geju`、`dayun`、`liunian` 只在不可判定時才可為 null。因此要到 Phase 6（US6）結束，HTTP 才會回完整命盤（見 U-08）。

---

## Phase 4: User Story 2 - 整盤結構：通根、十神計數、五行分佈、干支關係與神煞（Priority: P2）

**Goal**: 產出日主通根、十神計數（加權與不加權）、五行力量分佈、原局干支關係與伏吟、神煞核心集與擴充集，以及自坐旗標。只輸出代碼與依據，不附任何價值標籤。

**Independent Test**: 以全查表測試驗證關係偵測（每種關係的每個組合），以及神煞核心集、擴充集（每項至少一個正例、一個反例）；以 §18.1 驗證核心集與擴充集完整的成立、不成立與自坐旗標清單；以手算案例驗證十神計數與五行分佈。

### Tests for User Story 2（MANDATORY — 先寫，實作前確認 FAIL）⚠️

> **RED GATE**：T060～T065 須先執行並記錄失敗。

- [x] T060 [P] [US2] 撰寫 `backend/tests/unit/bazi/test_structure.py`。
  - 日主通根：柱位、藏干、氣位、w，以及本氣根（含專氣）與中氣、餘氣根的區分。
  - US2 #3：十神計數的加權值（年、月、時天干各計 1，藏干依 w）與不加權次數兩欄，日干不計入。
  - US2 #4：五行分佈為木 5、火 35、土 22.5、金 52.5、水 3。內部以二十分之一為單位，月支藏干乘 3/2。占比以 half-up 捨入到一位小數，並附整數分子與分母。
  - 預期值取 spec 情境的字面量，以及測試內逐項列出的手算明細。
  - 〔FR-013～FR-015、FR-044；SC-002；US2 #3、#4；R-03〕
- [x] T061 [P] [US2] 撰寫 `backend/tests/unit/bazi/test_relations_tables.py`，從素材 §10.1～§10.3 抄字面量，逐一窮舉每種關係的全部組合。
  - 涵蓋：天干五合、天干沖、地支六合、六沖、六害、六破、三刑兩兩、子卯刑、自刑、三合、三會、寅巳申與丑戌未整組、半合、拱合。
  - 〔FR-016；SC-002；R-10〕
- [x] T062 [P] [US2] 撰寫 `backend/tests/unit/bazi/test_relations.py`，測原局偵測。
  - US2 #2：§18.1 只有一筆原局伏吟（月–時），沒有其他一般關係。
  - US2 #5：子丑六合，化五行候選為土，成化狀態固定為 `NOT_DETERMINED_IN_THIS_RULE_VERSION`。
  - US2 #6：申辰拱子與半合分列；虛拱的子不參與沖、刑、害、破或神煞。
  - US2 #7：寅亥同時列合與破；巳申列合、刑、破。
  - US2 #8：支伏吟為次級標記，與一般關係分欄。
  - 成局時只列一筆，抑制其子集的半合與拱合。
  - 任何關係都不帶真化、假化、合絆等分級。
  - 〔FR-016～FR-018；US2 #2、#5–#8；Edge Cases「原局重複柱」「關係重疊」「拱合的虛支」〕
- [x] T063 [P] [US2] 撰寫 `backend/tests/unit/bazi/test_shensha_core.py`。
  - 核心集每一項至少一個正例、一個反例，查法依素材 §11.1 抄成字面量表。
  - US2 #1：§18.1 恰成立 8 項，另有 2 個自坐旗標（將星年支、華蓋日支），並附來源組、日上見與口徑註記。
  - 預設查法：三合系神煞基準、羊刃取「祿前一位」、天德四仲月取「換支版」（US7 #11 的預設部分）。
  - SC-002：將星、華蓋自坐的排除與計入兩種口徑（`shensha_self_seat=include` 在本 Story 實作，SPEC-003）。
  - 輸出沒有吉凶、強弱、喜忌或吉凶煞分類欄位。
  - 〔FR-019、FR-024；SC-002；US2 #1；US7 #11（預設）〕
- [x] T064 [P] [US2] 撰寫 `backend/tests/unit/bazi/test_shensha_extended.py`。
  - 擴充集每一項至少一個正例、一個反例（素材 §11.4）。
  - US2 #9：擴充集，學堂用子平本，童子煞關閉。
  - US2 #10：童子煞開啟，另成立兩筆並標「民間說法」。
  - US2 #11：學堂整柱本（月柱、時柱成立，詞館仍不成立）；納音本以年柱納音路旁土（土）查學堂戊申、詞館丁亥，皆不成立。
  - US2 #12：月支自坐血刃旗標；學堂納音本、年柱辛巳（白蠟金）而其他三柱沒有辛巳時，輸出「年柱自坐學堂（納音本）」旗標；神煞自坐設為「計入自坐」（`shensha_self_seat=include`）時，兩者都改列為命中並標明自坐。
  - US2 #13、#14：血刃年支版；#14 的年支自坐旗標、日支也為巳時日支命中且年支自坐旗標仍輸出，以及「計入自坐」時年柱改列為命中並標明自坐（亥年同理）。
  - SC-002：學堂與詞館三套查法各自正反例及三種配對，含整柱本詞館「癸見壬戌」。
  - 學堂查法三套，皆附查法代碼。
  - 神煞集合為核心集時，擴充設定照常記錄，但不產生輸出。
  - 日干系項目查到自身柱。
  - 〔FR-020～FR-024、FR-040；SC-002；US2 #9–#14；Edge Cases「擴充神煞的設定組合」「擴充神煞查到自身柱」；SPEC-003〕
- [x] T065 [P] [US2] 在 `backend/tests/reference/test_bazi_material_cases.py` 追加 §18.1 的通根、十神計數、五行分佈、關係與伏吟、神煞（核心集，以及擴充集預設與整柱本）。
  - 預期值取 T040 fixture 的字面量，並把本 Story 用到的 case 補進 fixture 模組。
  - 〔SC-001；US2 #1–#4、#9–#11、#13〕
- [x] T066 [US2] 確認 Red。
  - 在 `backend/src/hbof/bazi/domain/{structure,relations,shensha}.py` 與 `backend/src/hbof/bazi/domain/tables/{relations,shensha}.py` 建樁，執行 T060～T065 並記錄。

### Implementation for User Story 2

- [x] T067 [P] [US2] 實作 `backend/src/hbof/bazi/domain/structure.py`：通根、十神計數、五行分佈，全部用整數單位與交叉相乘比較。
  - 〔FR-013～FR-015；R-03；data-model §2.9、§2.10、§2.12〕
- [x] T068 [P] [US2] 實作 `backend/src/hbof/bazi/domain/tables/relations.py`：兩兩關係表與三支關係表。原局、大運、流年共用這一份。
  - 〔FR-016；R-10〕
- [x] T069 [US2] 實作 `backend/src/hbof/bazi/domain/relations.py`：原局偵測、成局抑制、拱合虛支隔離、伏吟分欄、固定的成化狀態。
  - 〔FR-016～FR-018；R-10；data-model §2.13、§2.14〕
- [x] T070 [P] [US2] 實作 `backend/src/hbof/bazi/domain/tables/shensha.py`：核心集與擴充集的查法表，含學堂三套、血刃兩版、童子煞季節表。
  - 〔FR-019～FR-023；R-04〕
- [x] T071 [US2] 實作 `backend/src/hbof/bazi/domain/shensha.py`：命中、自坐旗標、日上見、口徑註記與設定開關。只輸出代碼。
  - 含神煞自坐「計入自坐」（`shensha_self_seat=include`）：核心集與擴充集一體適用，改列為命中並標明自坐（SPEC-003，由 Phase 9 移入本 Story）。
  - 〔FR-019～FR-024、FR-040；data-model §2.15；SPEC-003〕
- [x] T072 [US2] 確認 US2 Green：T060～T065 全綠，T050～T053 不退步，ruff 與 pyright 通過，記錄。

**Checkpoint**: 整盤結構、關係與神煞可在領域層獨立驗證。

---

## Phase 5: User Story 3 - 大運與流年時間軸（Priority: P3）

**Goal**: 依方向產出 10 步正式大運與童限列，以及起運間隔、起運標籤、交運日期與各步實歲、虛歲、年份；並產出流年清單（範圍、干支、十神、所屬大運分段、事件）。

**Independent Test**: 以陽男、陰女（順行）與陰男、陽女（逆行）四種組合驗證方向與干支序列；以經獨立天文來源核實的節氣參考時刻手算起運與交運日期；以合成命盤驗證流年干支序列、所屬大運與事件清單。

### Tests for User Story 3（MANDATORY — 先寫，實作前確認 FAIL）⚠️

> **RED GATE**：T073～T079 須先執行並記錄失敗。

- [x] T073 [P] [US3] 撰寫 `backend/tests/unit/bazi/test_dayun_sequence.py`。
  - 四種性別與年干陰陽組合的方向。
  - US3 #1：§18.1（年干庚陽、男）順行，10 步為壬午、癸未、甲申、乙酉…。
  - US3 #2：同一時刻改為女則逆行，10 步為庚辰、己卯、戊寅、丁丑、丙子、乙亥、甲戌、癸…。
  - 童限列存在且不計步數。
  - 序號運算超過 2100 年也成立。
  - 預期序列取 spec 字面量與素材 §5.1 甲子表。
  - 〔FR-028、FR-032、FR-033；SC-002；US3 #1、#2；Edge Cases「大運與流年超過 2100 年」〕
- [x] T074 [P] [US3] 撰寫 `backend/tests/unit/bazi/test_qiyun_conversion.py`（純函式，輸入為字面量秒差 S）。
  - 分鐘法：m = (S+30)//60；年 = m//4320、月 = (m%4320)//360、日 = (m%360)//12、時 = (m%12)×2（US3 #3）。
  - US3 #16 的秒數邊界：29、30、31 秒驗證分鐘法 half-up；7,199、7,200 秒驗證時辰法 `S//7200` 的整商邊界。
  - 時辰法：總天數 = q×10，30 天為一個月，12 個月為一年；時恆為 0（US7 #6）。
  - US3 #5：起運標籤「X 歲 Y 個月 Z 天」；虛歲 = 交運西元年 − 出生西元年 + 1，並附 `VIRTUAL_AGE_BY_GREGORIAN_YEAR`。
  - 整歲簡法：整天數除以三，餘一天捨、餘兩天進一年，再加一；`shorthand_label` 只在「起運顯示」設為簡法時輸出。
  - `seconds_diff` 與 `minutes_diff` 分別依兩種方法給值。
  - 〔FR-029、FR-031；SC-002；US3 #3、#5、#16；US7 #6；OD-05；R-07〕
- [x] T075 [P] [US3] 撰寫 `backend/tests/unit/bazi/test_jiaoyun_dates.py`，以 naive `clock_local` 字面量做曆法加法。
  - 加法順序：年 → 曆法月 → 天 → 時。
  - US3 #4：1 月 31 日加 1 個月夾到 2 月底（平年 28 日、閏年 29 日）。
  - 2 月 29 日加年遇平年取 2 月 28 日。
  - 第 k 步 = 第 1 步 + 10(k−1) 年；第 10 步結束界 = 第 1 步 + 100 年。
  - 全部加完才捨去分鐘。
  - US3 #17：1979-08-15 臺北 07:30 以 07:30 起算，不以 06:30 起算。
  - `Australia/Lord_Howe` 差 30 分鐘時：捨去分鐘後同一小時、差一小時各一例。
  - 起點跨日一例。
  - 各步的實歲、虛歲、西元年起訖（data-model §2.22）。
  - 〔FR-030、FR-031、FR-032；SC-002；US3 #4、#17；OD-05；R-07 第 4、6 點；R-08；Edge Cases「月底夾日與閏日」〕
- [x] T076 [P] [US3] 撰寫 `backend/tests/reference/test_bazi_dayun_reference.py`（`reference` marker）。

  預期值來源：
  - 預期值一律由 `solar_terms.csv` 的參考節時刻，經測試檔內獨立寫成的折算與曆法加法函式推得；該函式不 import `hbof.bazi`。
  - 系統輸出的交接時刻 `MUST NOT` 作為預期值。

  案例：
  - US3 #6：節交接後 1 分鐘出生且逆行，起運間隔 2 小時。
  - US3 #15：台北、男，2024 雨水（2 月 19 日 12:13，UTC+8）前後各 1 分鐘。
  - US3 #16：以參考節時刻為基準的合成絕對時刻。
  - Kolkata 1900-01-15 07:30：順行餘 10 秒、逆行餘 50 秒，兩種折算法各測。
  - 支援範圍端點：1900-01-01 逆行取 1899 年的節；2100-12-31 順行取 2101 年的節。
  - 出生恰在節交接分鐘時屬交接後。

  SC-005：
  - 至少 50 個「節」交接（含 1900 與 2100 年附近），前後各 1 分鐘，兩種年界都排盤。
  - 年柱、月柱、月柱衍生欄位、五行分佈與大運序列彼此不矛盾。
  - 五行分佈另比對預期值，由測試檔內獨立寫成的計分函式（字面量藏干表與權重，不 import `hbof.bazi`）推得（SPEC-004）。
  - 格局名稱要等格局層完成，由 Phase 6 的 T096 補上（SPEC-004）。

  〔FR-029、FR-030；SC-004、SC-005；US3 #6、#15、#16；OD-05；R-07、R-13；Edge Cases「出生時刻恰等於節交接分鐘」「支援範圍端點」〕
- [x] T077 [P] [US3] 撰寫 `backend/tests/unit/bazi/test_liunian_events.py`。

  範圍與干支：
  - 範圍自出生所屬的立春年，至第 10 步結束的西元年（US3 #10）。
  - 流年干支序列與測試內獨立以 `(Y − 4) mod 60` 對照字面量甲子表的結果一致。
  - 流年天干十神。

  事件：
  - US3 #7：2024 甲辰為偏財，含甲庚天干相沖。
  - US3 #8：歲運並臨；流年與原局柱完全相同時另列。
  - US3 #9：拱合填實，並標升級為三合。
  - US3 #11：2006 丙戌，天剋地沖（歲剋日）。
  - US3 #12：1994 甲戌，天剋地沖（日剋歲），另列反吟。
  - 原局事件每年只列一次。

  所有列都不含吉凶標籤、喜忌方向或事件斷言。

  〔FR-034～FR-036；SC-014；US3 #7–#12；R-09、R-10〕
- [x] T078 [P] [US3] 撰寫 `backend/tests/unit/bazi/test_liunian_segments.py`，以 `[L, U)` 界限的字面量合成資料測 R-09 分段。
  - US3 #13：唯一交運時刻落在年中。
  - US3 #14：合成甲辰年，交運區間 7/1 08:00～11/1 08:00，9 月屬「歸屬未定」並列兩種可能。
  - 跨年區間（12/20 08:00～次年 1/5 12:00）兩年都標換運年。
  - 交運恰為元旦 00:00 時整年屬新運，不列空段。
  - 第 10 步結束界。
  - 每個界限的前一小時、界上、後一小時。
  - L = U 時不產生未定段。
  - 〔FR-034、FR-035；SC-014；US3 #13、#14；R-09；Edge Cases「換運年」〕
- [x] T079 [P] [US3] 在 `backend/tests/reference/test_bazi_material_cases.py` 追加 §18.1 的 10 步大運干支，以及起運與交運日期。
  - 起運與交運的預期值依 T076 的獨立折算函式，由 `solar_terms.csv` 的 1990 立夏與芒種推得。
  - 〔SC-001、SC-004；US3 #1〕
- [x] T080 [US3] 確認 Red。
  - 在 `backend/src/hbof/bazi/domain/{dayun,liunian}.py` 建樁，執行 T073～T079 並記錄。

### Implementation for User Story 3

- [x] T081 [US3] 在 `backend/src/hbof/bazi/domain/dayun.py` 實作方向、10 步干支序列（只用公開的 `ganzhi_offset`）與童限列骨架。
  - 〔FR-028、FR-032、FR-033；R-07 第 1 點〕
- [x] T082 [US3] 在 `backend/src/hbof/bazi/domain/dayun.py` 實作起運。
  - 以 `MomentInstant.instant_utc`（含秒）呼叫 `CalendarService.jie_interval_at` 選節，求非負秒差 S。
  - 實作分鐘法與時辰法折算、起運標籤、虛歲與整歲簡法。
  - 等級 A 為單一分鐘（L = U）。
  - 〔FR-029、FR-031；OD-05；R-07 第 2、3 點〕
- [x] T083 [US3] 在 `backend/src/hbof/bazi/domain/dayun.py` 實作交運日期。
  - 從 `clock_local` 出發，依序做年 → 月 → 天 → 時的曆法加法，月底夾日，最後捨去分鐘。
  - 各步與第 10 步結束界的 `real_age`、`virtual_age_range`、`year_range`。
  - 形狀依 `YMDRange`、`IntRange`（等級 A 時 `is_unique=true`）。
  - 〔FR-030～FR-032；OD-05；R-07 第 4、6 點；R-08；data-model §2.21、§2.22〕
- [x] T084 [US3] 實作 `backend/src/hbof/bazi/domain/liunian.py`。
  - 範圍、`year_ganzhi` 干支（公開匯出）、天干十神。
  - 以 `[Y-01-01, Y+1-01-01)` 裁切界限，產生分段與歸屬（大運序號、`CHILDHOOD`、`OUT_OF_RANGE`）。
  - 事件以 T068 的共用關係表查詢。
  - 不讀系統時鐘。
  - 〔FR-034～FR-036、FR-043；R-09、R-10；data-model §2.23〕
- [x] T085 [US3] 修改 `backend/src/hbof/bazi/application/service.py` 與 `backend/src/hbof/bazi/domain/chart.py`。
  - service 把 `CalendarService`（`jie_interval_at`、`moment_instants`）以參數傳給大運建構；domain 不 import 曆法內部（T023 把關）。
  - chart.py 接上大運與流年區段。
  - 〔FR-002、FR-053；R-01、R-07〕
- [x] T086 [US3] 確認 US3 Green：T073～T079 全綠，先前 Story 的測試不退步，ruff 與 pyright 通過，記錄。

**Checkpoint**: 大運與流年可在 service 層獨立驗證，起運與交運都通過獨立節氣參考比對。

---

## Phase 6: User Story 6 - 基本格局名稱與候選（Priority: P6）

> **排程說明**：本 Phase 排在 US4 之前執行。openapi `BaziChart.required` 含 `geju`（`contracts/openapi.json:5773`），而 data-model §2.5（`data-model.md:377`）規定 `geju` 只在日主不可判定時才可為 null。因此頁面（US4）需要的完整命盤回應，要等格局層完成才能產生。詳見 U-08，已於 2026-12-19 經負責人核准。

**Goal**: 依月令給出格局名稱（建祿 → 月刃 → 月劫 → 雜氣 → 本氣／透干）、雜氣格候選，以及從格與化氣判定（候選層級，四態閘門）；並在本 Phase 首次經 HTTP 回傳完整命盤。

**Independent Test**: 對 10 天干 × 12 月支共 120 種組合（月支藏干皆不透、月支不成局）比對月令立格名稱表；以四柱為輸入的單元測試驗證透干取格、雜氣格候選與土日主例外，以及從格與化氣判定（§19.1 六例作閘門覆蓋夾具；B1–B3、R1–R10 作閘門 (d) 回歸夾具）。

### Tests for User Story 6（MANDATORY — 先寫，實作前確認 FAIL）⚠️

> **RED GATE**：T087～T100 須先執行並記錄失敗。T095（exhaustive）至少以 `-m exhaustive` 執行一次。

- [x] T087 [P] [US6] 撰寫 `backend/tests/unit/bazi/test_geju_names.py`。
  - 120 種組合的名稱表，依 FR-025 手工抄成字面量。
  - 判定順序與兩項例外（戊日巳月、己日午月）。
  - US6 #1：§18.1 為七殺格（巳中庚透不據以取格）。
  - US6 #2：建祿與月刃。
  - US6 #3：乙日寅月等為月劫格。
  - 透干取格：月令本氣不透、中氣或餘氣透時，以透者取格；兩者都透時的處理；比劫透干不取格。
  - 〔FR-025；SC-013；US6 #1–#3；Edge Cases「月令本氣為劫財且非祿位」「透干取格」〕
- [x] T088 [P] [US6] 撰寫 `backend/tests/unit/bazi/test_geju_zaqi.py`。
  - US6 #4：辰戌丑未月輸出雜氣格與候選清單（透干、會支）。
  - US6 #5：戊日丑月、時干癸時，候選為正財。
  - 沒有比劫以外的透干或會支候選時，以月支本氣暫定並標低信心；本氣為比肩時標 `material_undefined_name`。
  - 〔FR-026；SC-013；US6 #4、#5；Edge Cases「雜氣月」〕
- [x] T089 [P] [US6] 撰寫 `backend/tests/unit/bazi/test_cong_evidence.py`，對應 R-11 第 1、5 步。
  - E、F、原始印比透根，以及占比的分子分母（整數單位）。
  - 所從排序與並列：E 差恰為 0.5 時不並列，差小於 0.5 時列入。
  - 主從狀態。
  - US6 #15：R9、R10 的墓庫支本氣照計。
  - US6 #16～#19：同分與未定主從的字面量。
  - 門檻等號邊界：F ≤ 0.5／≤ 1.0、E ≥ 3.0、同我 w ≤ 1.5、根 ≥ 0.5、化神根 ≥ 1.5。
  - 〔FR-027；SC-013；US6 #15–#19；R-03、R-11；Edge Cases「從格與化氣判定的邊界」「墓庫支本氣的邊界」〕
- [x] T090 [P] [US6] 撰寫 `backend/tests/unit/bazi/test_cong_evaluation.py`，對應 R-11 第 6 步。
  - 閘門 a～g 的四態：`pass`／`fail`／`not_checked`／`undeterminable`。
  - US6 #6～#10：§19.1 六例的標籤（真從候選、假從候選、不入從）、正格備選與各閘門狀態。
  - 閘門 (g) 在 F = 0.5 時一律通過。
  - 有不可判定閘門時，標籤上限為假從候選（以合成的不可判定輸入測試）。
  - 〔FR-027；SC-013；US6 #6–#10；R-06、R-11〕
- [x] T091 [P] [US6] 撰寫 `backend/tests/unit/bazi/test_yinbi_validation.py`，對應 R-11 第 2～4 步。
  - US6 #12、#13：B1～B3、R1～R10 逐欄比對七條件 (1)(2)(3)(4)(5a)(5b)(6)(7)、化神根與化神 E、配對等級、合化後的印比值。
  - 合化後的印比值只在合化成功時計算。
  - 不產生日干配對紀錄（日干與年干相同時記爭合）。
  - US6 #14：觸發驗證的命盤，其天干十神、藏干十神、五行分佈、十神計數與干支關係紀錄完全不受影響。以型別（參數型別）與整盤比對兩種方式驗證。
  - 〔FR-027；SC-013；US6 #12–#14；R-11；Edge Cases「印比合化驗證不涉日干」〕
- [x] T092 [P] [US6] 撰寫 `backend/tests/unit/bazi/test_huaqi_evaluation.py`。
  - 閘門 1、2、3、4、5a、5b、6、7 的四態。
  - US6 #11：孫岳例丁壬化木為真化候選。
  - R1、R2 的化氣端。
  - 化氣結果不回寫關係紀錄。
  - 〔FR-027、FR-018；SC-013；US6 #11；R-10、R-11〕
- [x] T093 [P] [US6] 撰寫 `backend/tests/unit/bazi/test_geju_content_scan.py`。
  - 掃描 `backend/src/hbof/bazi/` 原始碼與 §19.1、B、R 案例的序列化輸出：墓庫排除標記（成局轉化根分支與對應代碼）出現 0 次。
  - 輸出沒有格局成敗、清濁或日主強弱欄位。
  - 〔FR-027、FR-045；SC-013；R-11〕
- [x] T094 [P] [US6] 在 `backend/tests/reference/bazi_material_cases.py` 追加字面量 case 並附 provenance：§19.1 六例、spec 測試案例表 B1–B3、R1–R10、US6 #16～#19 合成盤，以及 §18.1 的格局預期（七殺格、不入從，F 2.3、火 E 3.0）。
  - 同時在 `backend/tests/reference/test_bazi_material_cases.py` 追加這些 case 的整盤比對。
  - 〔SC-001、SC-013；R-13「素材案例」〕
- [x] T095 [P] [US6] 撰寫 `backend/tests/reference/test_bazi_exhaustive.py`（`@pytest.mark.exhaustive`），只跑格局層，不經曆法層。
  - 列舉 60 年柱 × 12 月支 × 60 日柱 × 12 時支，共 518,400 盤。
  - 歷史計票（每盤一票）：不入從 480,729、假從候選 23,703、真從候選 13,968。
  - 對外清單的候選集合大小分佈（主所從計 1＋並列所從數；來源審查報告 codex-2 §5「候選集合」）：一行 387,053、二行 125,260、三行 6,087。
  - 墓庫排除標記出現 0 次。
  - 結果不符時 ⛔：先查實作與 spec 的對應再提報，不得修改預期值或刪減候選。
  - 〔FR-027；SC-013；OD-07；R-14〕
- [x] T096 [P] [US6] 擴充 `backend/tests/reference/test_bazi_dayun_reference.py` 的 SC-005 節交接案例（T076 的至少 50 個「節」交接，前後各 1 分鐘、兩種年界），補「格局名稱」斷言（SPEC-004）。
  - 預期值以 T087 的 120 組字面量名稱表為基礎；透干取格與雜氣格依 FR-025、FR-026 在測試檔內以字面量藏干表獨立推得，不 import `hbof.bazi`，`MUST NOT` 取系統輸出。
  - 同一張命盤內，格局名稱所據的月支與月柱一致。
  - 〔FR-025、FR-026；SC-005；R-13；SPEC-004〕
- [x] T097 [P] [US6] 撰寫 `backend/tests/contract/test_contract_bazi_chart.py`。
  - US1 #1：§18.1 的 `POST /api/v1/bazi/chart` 回 200；以 002 契約的 response validator 驗證；`result_kind=chart`、`candidates=null`。
  - 回應中的 `calendar` 段與 001 `/api/v1/calendar/birth-moment` 對同一輸入的回應逐欄相同。
  - 農曆輸入（含閏月）、啟用真太陽時、重複時刻選擇、經度等 001 輸入欄位都能透傳。
  - 〔FR-001、FR-002、FR-053、FR-054；US1 #1；R-01、R-02；Edge Cases「農曆輸入」「真太陽時校正」〕
- [x] T098 [P] [US6] 撰寫 `backend/tests/integration/test_bazi_http_service_parity.py`：以一組合成輸入比對 HTTP 回應本文與 `BaziService.chart` 的序列化結果，須逐位元相同。US5 完成後再追加部分命盤與候選命盤。
  - 〔FR-053、FR-054；SC-012〕
- [x] T099 [P] [US6] 撰寫 `backend/tests/integration/test_bazi_determinism.py`。
  - 同一輸入重複 1,000 次，序列化結果完全相同。
  - 沿用 001 `backend/tests/integration/test_determinism.py` 的作法，在凍結的不同系統日期下執行，流年範圍不變。
  - 〔FR-043；SC-006〕
- [x] T100 [P] [US6] 撰寫 `backend/tests/unit/bazi/test_chart_invariants.py`，以整盤驗證 US1 #4、#5。
  - 只改性別時，只有大運方向、大運序列、起運與交運，以及流年歸屬改變，其餘欄位逐欄相同。流年筆數可因第 10 步結束年不同而不同（2026-12-21 裁決，見檔末 Phase 6 第二階段紀錄）。
  - 性別不參與任何其他計算。
  - `settings_applied` 完整。
  - 〔FR-041、FR-048；US1 #4、#5〕
- [x] T101 [US6] 確認 Red。
  - 在 `backend/src/hbof/bazi/domain/{geju,cong_huaqi}.py` 與 `backend/src/hbof/bazi/domain/tables/{geju,huaqi_months}.py` 建樁，執行 T087～T100 並記錄。T095 另以 `-m exhaustive` 執行。

### Implementation for User Story 6

- [x] T102 [P] [US6] 實作 `backend/src/hbof/bazi/domain/tables/geju.py`（月令名稱表與例外）與 `backend/src/hbof/bazi/domain/tables/huaqi_months.py`（化神月份）。
  - 〔FR-025、FR-027；R-04〕
- [x] T103 [US6] 實作 `backend/src/hbof/bazi/domain/geju.py`：月令格局名稱與雜氣格候選。
  - 〔FR-025、FR-026；data-model §2.16、§2.17〕
- [x] T104 [US6] 在 `backend/src/hbof/bazi/domain/cong_huaqi.py` 實作 R-11 第 1、2 步：`evidence_values`、`combinations`（含 §10.3 成局判定）。
  - 〔FR-027；R-11〕
- [x] T105 [US6] 在 `backend/src/hbof/bazi/domain/cong_huaqi.py` 實作 R-11 第 3、4 步：`validate_yinbi_combination`（七條件、配對等級）、`effective_yinbi_roots`（只在合化成功時）。
  - 結果只流向閘門 (d)。
  - 〔FR-027；R-11；data-model §2.19〕
- [x] T106 [US6] 在 `backend/src/hbof/bazi/domain/cong_huaqi.py` 實作 R-11 第 5、6 步：`cong_candidates`、`cong_evaluation`、`huaqi_evaluation`，含四態閘門與標籤上限。
  - 不實作成局轉化根。
  - 〔FR-027；R-06、R-11；data-model §2.18、§2.20〕
- [x] T106a [US7] 從 T151 拆出神煞替代設定的領域層測試，寫入 `backend/tests/unit/bazi/test_shensha_settings.py`，執行並記錄 Red（2026-12-20 負責人裁決，比照 SPEC-003）。
  - 涵蓋：US7 #2（日主乙，羊刃三種取法，目標分別為辰、寅、無）、US7 #7（三合系只取年支）、三合系只取日支（`sanhe_shensha_basis=day_only`）、US7 #11（天德四仲月不取）。
  - 預期值為素材與 spec 的字面量；Red 原因須為目前實作拋出的 `NotImplementedError` 或斷言失敗。
  - 新查法的 `rule_code` 依 data-model §2.27 的變體表格式，先列入該表並經負責人定案。
  - 〔FR-019、FR-040；US7 #2、#7、#11；SPEC-003〕
- [x] T106b [US7] 提前完成 T156：在 `backend/src/hbof/bazi/domain/tables/shensha.py` 與 `backend/src/hbof/bazi/domain/shensha.py` 實作上述替代設定，T106a 轉綠，T060～T065 不退步。
  - 目的：T107 接上完整命盤後，這些設定不得造成 500。
  - 〔FR-019、FR-040；SPEC-003〕
- [x] T106c [US7] 撰寫三個非預設設定的領域層測試，執行並記錄 Red（2026-12-20 負責人裁決：提前實作）。
  - `backend/tests/unit/bazi/test_settings_tables.py`：書本版藏干順序（`hidden_stem_order=book`）與水土同宮（`earth_growth=water_earth`）的查表全組合，從素材抄字面量。
  - `backend/tests/unit/bazi/test_settings_domain.py`：US7 #4（§18.1 書本版：巳藏干依序丙、戊 0.5、庚 0.3；比肩 1.6、偏印 2.0；土 27.5、金 47.5，其他不變）、US7 #5（戊日主水土同宮長生在申，預設在寅）、午未合化化火（`wu_wei_combination=fire`，只改該筆 `transform_element_candidate`，成化狀態與其他關係不變）。
  - 新規則代碼依 data-model §2.27 格式提出，經負責人定案後寫入。
  - 〔FR-009、FR-010、FR-016、FR-040；US7 #4、#5；SPEC-003〕
- [x] T106d [US7] 提前完成 T155、T157：依設定選表，T106c 轉綠，T050～T065 不退步。
  - 目的：T107 接上完整命盤後，這些設定不得回傳以預設值計算、卻標示為非預設設定的結果。
  - 〔FR-009、FR-010、FR-016、FR-040〕
- [x] T107 [US6] （2026-12-21 裁決二：只支援等級 A 單張完整四柱命盤。`assemble_bazi_chart` 入口在 `data_quality_grade` 非 A、`is_partial`、有 `candidates`、任一柱為 `null` 或 `moment_instants` 不只一筆時，明確拋 `NotImplementedError`（經既有 handler 為 500 `API_INTERNAL_ERROR`，不新增錯誤碼），並先寫測試鎖定；部分與候選命盤待 Phase 8（T141～T143），Phase 8 完成前不得對外開放或合併。）（2026-12-21 裁決：完成後把 `test_bazi_dayun_reference.py` 與 `test_bazi_material_cases.py` 改走 `BaziService.chart()`，並刪除 `BaziService.timeline`，不得留成無用的私有方法；領域層 `chart.build_timeline` 保留供 `assemble_bazi_chart` 呼叫。`timeline` 不寫進契約）在 `backend/src/hbof/bazi/domain/chart.py` 完成單張命盤組裝（所有區段，`result_kind=chart`），`BaziService.chart` 回傳完整結果，router 回 200。
  - 〔FR-053、FR-054；data-model §2.4、§2.5、§3.1〕
- [x] T108 [US6] 確認 US6 Green。
  - T087～T100 全綠。
  - T095 以 `uv run pytest -m exhaustive` 執行一次並記錄耗時。
  - 先前 Story 與 Phase 2 的測試不退步，ruff 與 pyright 通過，記錄。

**Checkpoint**: 完整命盤首度經 HTTP 回傳，通過 002 契約驗證，且與 service 結果一致、具確定性。

---

## Phase 7: User Story 4 - 八字命盤頁面：輸入出生資料並查看完整命盤（Priority: P4）

**Goal**: `/bazi` 頁面只透過 `POST /api/v1/bazi/chart` 取得命盤，只做代碼對照與排版，呈現 FR-058 的全部區塊；符合無障礙、響應式與隱私要求。部分命盤與候選命盤的呈現在 US5，設定切換與年界說明在 US7。

**Independent Test**: 以固定的合成端點回應（完整命盤、各錯誤碼）做元件測試；以 E2E 走完「填表 → 送出 → 看到命盤 → 切換 8／10 步 → 檢視流年」；以自動化與人工方式檢查無障礙、響應式版面與隱私。

### Tests for User Story 4（MANDATORY — 先寫，實作前確認 FAIL）⚠️

> **RED GATE**：T109、T111～T122 須先執行並記錄失敗。T110 是 T109 的實作。

- [x] T109 [US4] 撰寫 `backend/tests/integration/test_bazi_ui_fixtures_drift.py`。
  - 在記憶體中執行 `backend/scripts/export_bazi_ui_fixtures.py` 的匯出函式，結果須與已提交的 `frontend/tests/fixtures/*.json` 逐位元相同；不同即失敗，並提示重新匯出、審查差異。
  - `frontend/tests/fixtures/errors/*.json` 的 17 個手寫錯誤回應（002 端點 16 碼，加上 `CAL_RATE_LIMITED`）都通過 002 契約的 `ErrorResponse` 驗證。
  - 匯出輸入只能是合成資料或素材案例。
  - 〔FR-052；SC-015；R-18〕
- [x] T110 [US4] 實作 `backend/scripts/export_bazi_ui_fixtures.py`，呼叫 `BaziService` 匯出 JSON 到 `frontend/tests/fixtures/`，並手寫 `frontend/tests/fixtures/errors/` 的 17 個錯誤回應。
  - 匯出的情境：§18.1 預設；§18.1 擴充集＋童子煞；2024-02-10 23:30 晚子時；US6 #17 未定主從合成盤。
  - 執行後 T109 轉綠。
  - 〔FR-052；R-18〕
- [x] T111 [P] [US4] 撰寫 `frontend/tests/component/labels.spec.ts`。
  - 由 `src/api/schema.gen.ts` 取出的每個代碼列舉，在 `src/labels/` 都有繁體中文名稱（以型別加執行期雙重檢查）。
  - 17 個錯誤碼各有說明、修正方式與對應欄位：`CAL_AMBIGUOUS_LOCAL_TIME` 讓使用者選較早或較晚；`CAL_ZI_HOUR_UNSPECIFIED` 要求選午夜前後；`BAZI_RATE_LIMITED` 提示稍後再試。
  - 未知錯誤碼與 `API_*` 顯示通用說明。
  - 〔FR-066；SC-015；US4 #7；R-16〕
- [x] T112 [P] [US4] 撰寫 `frontend/tests/component/client.spec.ts` 與 `frontend/tests/component/stores.spec.ts`。

  client：
  - 只對固定網址 `/api/v1/bazi/chart` 發 POST，出生資料只在本文。
  - 連續送出時，前一個請求被 abort，較早的回應被丟棄（序號機制）。

  store：
  - 不寫 localStorage、sessionStorage、IndexedDB、cookie（以 spy 驗證）。
  - 不呼叫 console。
  - 重新建立 store 後，表單與命盤都清空。

  〔FR-063、FR-069；US4 #10；R-16；Edge Cases「頁面請求進行中再次切換設定或重送」「頁面重新整理或離開」〕
- [x] T113 [P] [US4] 撰寫 `frontend/tests/component/BirthForm.spec.ts`。

  欄位（FR-056）：
  - 國曆／農曆，含閏月。
  - 時間精度三種。
  - 子時須選午夜前後。
  - 時區為可搜尋的 IANA 下拉選單，不預選（2026-12-23 起以中文顯示，見檔末紀錄）。
  - 經度選填、真太陽時開關。
  - 性別必填，旁邊固定說明「只用來決定大運順逆」。

  互動：
  - US4 #5：勾選時辰不詳時，時間欄停用並顯示說明。
  - US4 #6：未選性別時，送出前標示必填。

  表單不判斷夏令時間、節氣或日期是否存在；所有欄位都有可程式判讀的標籤，錯誤與欄位關聯。

  〔FR-056、FR-057、FR-067；US4 #5、#6〕
- [x] T114 [P] [US4] 撰寫 `frontend/tests/component/PillarsTable.spec.ts`、`BirthSummary.spec.ts`、`DayMasterRoots.spec.ts`、`TenGodCounts.spec.ts`、`FiveElementDistribution.spec.ts`（皆在 `frontend/tests/component/`），以 T110 的 §18.1 fixture 驅動。
  - 四柱表有欄列標頭，列出天干、地支、五行、十神、藏干與十神、長生、納音、空亡。
  - 十神計數分加權、不加權兩欄。
  - 五行分佈標「量化輔助」，以顏色表示的資訊同時有文字。
  - 元件不做任何計算，只顯示 fixture 中的值。
  - 〔FR-055、FR-058、FR-067；SC-015；US4 #1〕
- [x] T115 [P] [US4] 撰寫 `frontend/tests/component/RelationsList.spec.ts` 與 `frontend/tests/component/ShenshaList.spec.ts`。
  - 原局伏吟與一般關係分開呈現。
  - 神煞附來源組、日上見與口徑註記，自坐旗標與命中明顯區分。
  - US4 #11：擴充項目分組呈現，每項附「傳統象徵說法，僅供文化參考」，童子煞標「民間說法」。
  - 擴充項目與核心項目使用相同的 class、顏色、字重與圖示（以計算後樣式比對）。
  - 沒有警示色或警告圖示。
  - 〔FR-058、FR-064、FR-065；SC-021；US4 #11〕
- [x] T116 [P] [US4] 撰寫 `frontend/tests/component/GejuPanel.spec.ts`、`CongEvaluation.spec.ts`、`HuaqiEvaluation.spec.ts`。
  - 格局名稱與候選（月劫格、透干取格、雜氣候選）。
  - 從格與化氣判定標「候選、非定論」。
  - 未定主從時逐筆並列，不預選、不合併。
  - 各閘門顯示四態；F、E、占比標為「閘門證據值」。
  - 不以日主強弱的名稱、量表或圖表呈現。
  - 〔FR-058、FR-059、FR-064；SC-015〕
- [x] T117 [P] [US4] 撰寫 `frontend/tests/component/DayunTimeline.spec.ts` 與 `frontend/tests/component/LiunianViewer.spec.ts`。
  - DayunTimeline：顯示童限列、起運標籤與交運日期。US4 #2：預設顯示 8 步，切換為 10 步時多出庚寅、辛卯，且不呼叫 client（以 spy 驗證）。
  - LiunianViewer：US4 #3：選擇任一年份後，顯示干支、十神、所屬大運分段與事件；天剋地沖分兩向；原局事件另列一次。
  - 預選當年只影響顯示，不觸發請求。
  - 〔FR-058、FR-062；SC-015；US4 #2、#3〕
- [x] T118 [P] [US4] 撰寫 `frontend/tests/component/ChartView.spec.ts`、`CulturalNotice.spec.ts`、`VersionSummary.spec.ts`、`BoundaryNotices.spec.ts`、`ErrorPanel.spec.ts`、`NextModulesNav.spec.ts`。
  - 文化提示固定顯示，不可關閉。
  - 版本摘要列出素材版本、八字與曆法規則版本，以及採用設定。
  - 邊界旗標與限制說明以繁體中文呈現，並列出受影響欄位。`bazi_affected_fields` 的 38 項 pointer（data-model §2.26.2）各有繁體中文標籤；子欄位 pointer（如 `/pillars/hour/stem_ten_god`）的標籤不得寫成整柱干支改變；陣列級 `/dayun/steps`、`/liunian` 表示「部分項目可能受影響」。前端只渲染後端清單，不自行推算依賴。
  - US4 #7：ErrorPanel 逐一以 17 個錯誤 fixture 驗證顯示，不回顯輸入。
  - 「接著看」中，紫微斗數與元辰宮標「尚未開放」，且不可點。
  - 載入完成與錯誤以 `aria-live` 宣告。
  - US4 #4：畫面沒有日主強弱、用神、喜忌、成敗或解讀段落。
  - 〔FR-058、FR-059、FR-061、FR-064、FR-066、FR-067；SC-015；US4 #4、#7〕
- [x] T119 [P] [US4] 建立 `frontend/tests/requirements-map.ts`，並撰寫 `frontend/tests/component/requirements-map.spec.ts`。
  - 對照表列出 SC-015 的每個區塊與互動，以及對應的測試檔（含 US5、US7 會補上的項目，先標為待補）。
  - spec 檢查每一列指向的檔案都存在，且沒有「待補」殘留。這項在 US7 結束時才全綠，期間的紅燈須如實記錄。
  - 〔SC-015；R-18〕
- [x] T120 [P] [US4] 撰寫 `frontend/tests/e2e/flows.spec.ts`，對真實後端執行。
  - US4 #1：完整排盤，1990-05-15 10:30、Asia/Taipei、男。
  - US4 #2：8／10 步切換時，網路面板沒有新請求。
  - US4 #3：流年選 2006 與 1994。
  - 晚子時 2024-02-10 23:30。
  - US4 #6：請求繞過前端檢查時，後端回 `BAZI_GENDER_REQUIRED`。
  - US4 #7：可由真實輸入觸發的錯誤碼，例如 `CAL_ZI_HOUR_UNSPECIFIED`。
  - US4 #11：擴充神煞與童子煞。
  - 〔FR-055、FR-062；SC-016；US4 #1–#3、#6、#7、#11〕
- [x] T121 [P] [US4] 撰寫 `frontend/tests/e2e/a11y.spec.ts` 與 `frontend/tests/e2e/responsive.spec.ts`。
  - 以 axe 掃描空白表單、表單錯誤、完整命盤、錯誤畫面四種狀態，嚴重與重大違規為 0。部分命盤與候選命盤兩種狀態在 US5 補上。
  - US4 #8：只用鍵盤完成「填表 → 送出 → 切換步數 → 檢視流年」，焦點可見且順序合理。
  - 驗證 `prefers-reduced-motion`。
  - US4 #9：360 px 與 1280 px 下內容不截斷，沒有整頁水平捲動。
  - 〔FR-067、FR-068；SC-017、SC-018；US4 #8、#9〕
- [x] T122 [P] [US4] 撰寫 `frontend/tests/e2e/privacy.spec.ts` 與 `frontend/tests/e2e/content-scan.spec.ts`。

  privacy（US4 #10）：
  - 以可辨識的合成金絲雀出生資料執行。
  - 金絲雀不得出現在網址（路徑、查詢、片段）、localStorage、sessionStorage、IndexedDB、cookie、主控台。
  - 金絲雀只可出現在對 `/api/v1/bazi/chart` 的請求本文中。
  - 除此之外的所有請求，網址與本文都不含金絲雀，且沒有第三方、分析或 Google Fonts 請求。
  - 在 `vite preview` 套用的 CSP 下，`securitypolicyviolation` 事件為 0。

  content-scan（US4 #4）：
  - 禁用字串（日主強弱、用神、喜神、忌神、喜忌、吉凶、格局成敗、清濁、解讀段落相關字樣）出現 0 次。
  - 每項神煞都附中性說明。

  〔FR-059、FR-065、FR-069；SC-019、SC-020、SC-021；US4 #4、#10；OD-03；R-16〕
- [x] T123 [US4] 確認 Red。
  - 在 `frontend/src/{api/client.ts,stores/chart.ts,stores/viewPrefs.ts,labels/index.ts,router.ts,pages/BaziPage.vue}` 與 `frontend/src/components/bazi/` 下建立元件空殼：只有 props 型別，不渲染內容；函式 `throw new Error('not implemented')`。
  - 執行 `corepack pnpm test` 與 `corepack pnpm test:e2e` 並記錄。

### Implementation for User Story 4

- [x] T124 [P] [US4] 建立 `frontend/src/styles/tokens.css` 與 `frontend/src/styles/ink.css`，從 `preview/tang.css`、`preview/module.css` 只移植八字頁用到的水墨樣式與色票。
  - 把用到的點陣圖 `preview/art/gorge.png` 一次性轉成 WebP（2026-12-21 裁決：`brush.png` 只用於原型首頁書法標題，八字頁未使用，本階段不轉換、不提交，依 OD-03、R-15「只轉八字頁實際用到的圖」）；`preview/art/lotus.svg` 以原 SVG 提交，不轉檔（SPEC-009）。三者都提交到 `frontend/public/art/`；檢查遮罩圖的透明度有保留；轉換前後的大小記入驗收報告。
  - 以本機 libwebp `cwebp` 轉檔，不加入建置依賴；工具版本與參數記入 provenance（U-05，2026-12-19 核准）。
  - 字型以 `@fontsource/iansui`、`@fontsource/noto-serif-tc` 自架，只引入用到的字重。
  - 不用 UI 元件庫或 CSS 框架；文字與圖形的對比度符合 WCAG 2.2 AA。
  - 〔OD-03；FR-067；R-15〕
- [x] T125 [P] [US4] 實作 `frontend/src/labels/`（`index.ts`、`codes.ts`、`errors.ts`）：以 `Record<代碼型別, string>` 對照繁體中文名稱與說明，型別取自 `src/api/schema.gen.ts`。
  - 錯誤碼共 17 個，含修正方式與對應欄位。
  - 〔FR-066；R-16〕
- [x] T126 [P] [US4] 實作 `frontend/src/api/client.ts`（原生 fetch、`AbortController`、遞增序號、只採用最新的回應、不寫 log）、`frontend/src/stores/chart.ts`、`frontend/src/stores/viewPrefs.ts`（只存在記憶體，不用任何持久化外掛）。
  - 〔FR-063、FR-069；R-16〕
- [x] T127 [US4] 實作 `frontend/src/router.ts`（history 模式；`/bazi`；`/` 轉址到 `/bazi`；路由不帶任何參數）、`frontend/src/main.ts`、`frontend/src/App.vue`、`frontend/src/pages/BaziPage.vue`（頁面說明資料不會被保存）。
  - 〔FR-055、FR-069；R-16〕
- [x] T128 [P] [US4] 實作 `frontend/src/components/bazi/BirthForm.vue` 與 `frontend/src/components/bazi/AdvancedSettings.vue`。
  - 本 Story 中，AdvancedSettings 先提供神煞集合與童子煞；其餘設定在 US7 補齊。
  - 〔FR-056、FR-057；US4 #5、#6、#11〕
- [x] T129 [P] [US4] 實作 `frontend/src/components/bazi/` 的 `BirthSummary.vue`、`PillarsTable.vue`、`DayMasterRoots.vue`、`TenGodCounts.vue`、`FiveElementDistribution.vue`。
  - 〔FR-055、FR-058、FR-067〕
- [x] T130 [P] [US4] 實作 `frontend/src/components/bazi/RelationsList.vue` 與 `frontend/src/components/bazi/ShenshaList.vue`。
  - 〔FR-058、FR-064、FR-065〕
- [x] T131 [P] [US4] 實作 `frontend/src/components/bazi/GejuPanel.vue`、`CongEvaluation.vue`、`HuaqiEvaluation.vue`。
  - 〔FR-058、FR-059〕
- [x] T132 [P] [US4] 實作 `frontend/src/components/bazi/DayunTimeline.vue` 與 `frontend/src/components/bazi/LiunianViewer.vue`。
  - 〔FR-058、FR-062〕
- [x] T133 [US4] 實作 `frontend/src/components/bazi/` 的 `ChartView.vue`、`CulturalNotice.vue`、`VersionSummary.vue`、`BoundaryNotices.vue`、`ErrorPanel.vue`、`NextModulesNav.vue`，並組進 `BaziPage.vue`。
  - 寬表格只在自身容器內捲動。
  - `BoundaryNotices.vue` 依 `src/labels/` 的 38 項 pointer 繁中標籤顯示 `bazi_affected_fields`（data-model §2.26.2）。
  - 〔FR-058、FR-061、FR-064、FR-066、FR-067、FR-068〕
- [x] T134 [US4] 確認 US4 Green。
  - 依序執行 `typecheck`、`lint`、`format:check`、`test`。
  - 執行 `gen:api` 後 `git diff --exit-code src/api/schema.gen.ts` 無差異（以 TS 6.0.3 驗證）。
  - 執行 `build` 與 `test:e2e`。
  - T119 預期仍標著 US5、US7 的待補項目，如實記錄。
  - 〔OD-02；憲法「前端型別與 OpenAPI 同步」〕

**Checkpoint**: 完整命盤可以從頁面端對端使用，且通過無障礙、響應式、隱私與內容掃描。

---

## Phase 8: User Story 5 - 資料不完整與邊界情境下的部分命盤與候選命盤（Priority: P5）

**Goal**:
- 時辰或日期不可判定時，對應欄位為 null，並列入 `undetermined_fields`（JSON Pointer、原因、上游代碼），不補造任何值。
- 窗口跨節時回兩張候選命盤。
- 等級 B、C、D 的起運與交運，逐分鐘計算後每個欄位各自取上下界。
- 頁面呈現「無法判定」與並列的候選命盤。

**Independent Test**: 用阿哲（1996-06-18，時辰不詳）、2024-02-04（立春交接日，時辰不詳）、只知時辰的輸入，以及夏令時間期間日期不唯一的輸入，確認部分命盤、不可判定欄位清單、候選命盤與頁面呈現。

### 8A. 後端：部分命盤與候選命盤

#### Tests for User Story 5（後端；MANDATORY — 先寫，實作前確認 FAIL）⚠️

> **RED GATE（後端）**：T135～T139 須先執行並記錄失敗。

- [x] T135 [P] [US5] 撰寫 `backend/tests/unit/bazi/test_undetermined.py`。

  時柱不可判定（FR-037）：
  - 適用等級 C、D，以及等級 B 的 `HOUR_AMBIGUOUS_UNDER_DST`。
  - 時柱與所有依賴時柱的欄位為 null，各列一筆：JSON Pointer、`HOUR_PILLAR_UNDETERMINED`、上游 `LimitationCode`。
  - 整盤結構只以三柱計算，並帶 `partial_basis: WITHOUT_HOUR_PILLAR`。

  日柱不可判定：
  - US5 #3：`DATE_AMBIGUOUS_UNDER_DST` 時，日主與所有依賴日主的欄位（含格局、候選、大運與流年十神）都標不可判定，且不並列日柱候選。
  - 同一情境下，每步 `DayunStep.stem_ten_god`、每年 `LiunianEntry.stem_ten_god` 與其藏干 `ten_god` 都為 null，各列入 `undetermined_fields`（`DAY_PILLAR_UNDETERMINED`、上游 `DATE_AMBIGUOUS_UNDER_DST`）；大運方向、干支、起運與交運，以及流年干支與分段照常輸出且不為 null（FR-038；SPEC-001）。

  年柱不可判定：
  - 以合成輸入（上游 `year_pillar = null`）驗證 `VoidResult.year_xun` 與各柱 `in_void.year_xun` 為 null，並列入 `undetermined_fields`（`YEAR_PILLAR_UNDETERMINED`）（SPEC-001）。

  依賴時柱的細項：
  - 以時支或時柱為目標的擴充神煞項目不可判定。
  - 印比合化驗證中，依賴時柱的條件標 `undeterminable`。
  - 標籤上限生效。
  - 2026-12-22 裁決（data-model §0.2、§1.16、§2.18、§2.25）：
    - 閘門 (d) 在合化等級不可判定、化神五行既非同我也非生我時標 `undeterminable`；不可能成局時依「未成局」判定。
    - `/void/day_xun/hit_positions`、`/void/year_xun/hit_positions`、`/geju/huaqi_evaluations` 列入清單。
    - 年柱不可判定時 `partial_basis` 含 `WITHOUT_YEAR_PILLAR`。
    - 日柱的 `upstream_code` 略過 `LATE_ZI_ADVANCE_POSSIBLE`。

  統計：在合成的 B、C、D 與日期不唯一測試集中，補造值出現 0 次。

  〔FR-037、FR-038；SC-007；US5 #3；R-06；Edge Cases「時辰不詳」「等級 B 時辰換算後跨兩個時辰」「日柱不可判定」「擴充神煞與部分命盤」「印比合化驗證與部分命盤」〕
- [x] T136 [P] [US5] 撰寫 `backend/tests/unit/bazi/test_candidates.py`。
  - 窗口跨「節」時，`result_kind=candidates`，恰兩張（`before_transition`、`after_transition`）。
  - 每張都以自己的四柱計算全部衍生欄位、格局與大運流年；大運只取自己窗口內的分鐘。
  - 附分歧的節代碼與交接時刻。
  - 頂層 `chart=null`，不給任何單張命盤的欄位。
  - 〔FR-039；SC-007；US5 #2；R-06〕
- [x] T137 [P] [US5] 撰寫 `backend/tests/unit/bazi/test_dayun_window_bounds.py`。
  - 以 `moment_instants` 逐分鐘計算，每個欄位各自取 `{earliest, latest, is_unique}`（R-07 第 5、6 點）。
  - US5 #6：時辰法的非單調性，交運界限為 2 月 4 日 14:00 與 2 月 14 日 14:00。
  - US5 #9：整歲簡法為 `{earliest: 7, latest: 8, is_unique: false}`。
  - 夏令時間回撥窗口。
  - 流年「歸屬未定」段列兩種可能的所屬大運與條件事件，並列入 `JIAOYUN_INSTANT_NOT_UNIQUE`。
  - US5 #1：2002 年午未六合只在「已交運」的可能下出現。
  - 〔FR-031、FR-034、FR-039；SC-007、SC-014；US5 #1、#6、#9；OD-05；R-07、R-09〕
- [x] T138 [P] [US5] 擴充 `backend/tests/reference/test_bazi_material_cases.py` 與 `backend/tests/reference/test_bazi_dayun_reference.py`。
  - US5 #1：阿哲三柱為丙子 甲午 丙戌，月刃格，2002 年有歸屬未定段。
  - US5 #2：交接前為癸卯 乙丑，交接後為甲辰 丙寅。
  - US5 #5：等級 A 接近節交接時帶旗標，受影響欄位依 data-model §2.26 延伸（2024 驚蟄 10:22／10:23／10:24 為 E1 的 14 項，含 `/ten_god_counts`；2024 立春 16:26 立春年界為 E2 的 19 項、農曆年界為 E3 的 14 項），整盤組裝後逐項可解析。
  - FR-005 端對端（完整組裝的命盤，預期清單人工撰寫，規則同 T053）：
    - BF-17、BF-18：1979-08-15 辰時（等級 B，E17 的 26 項，`/pillars/hour` 值為 null 照列）與時辰不詳（等級 C，E16 的 25 項，`/pillars/hour/…` 子路徑去除）；`late_zi_day = no_advance` 時 `/pillars/day`、`/day_master` 值為 null 照列，並同時出現在 `undetermined_fields`。
    - BF-19：1979-07-01（跳過分鐘）與 1979-09-30（重複分鐘）等級 C，延伸同 E16 規則；分鐘集合只取自 `moment_instants`，不由窗口起訖推算。
    - BF-27：等級 C 跨節候選（2024-02-04 Asia/Taipei 兩種年界；Asia/Seoul 2024-03-05 農曆年界為 E21，每張 18 項）：兩張候選依同一組頂層旗標逐筆延伸、次序相同、pointer 相對於各自命盤；不得出現 `NEAR_JIE_TRANSITION` 或其他 001 未輸出的旗標，`TRANSITION_WITHIN_WINDOW` 只留在 `calendar.limitations`。
    - BF-28：日柱不可判定的部分命盤，延伸照列值為 null 的 `/pillars/day`、`/day_master`，不補造日柱。
    - BF-29：年柱或大運方向不可判定時，`/dayun/…` 依可解析規則去除，不補造年柱或方向。以真實 001 輸入驗證：2024-02-10 `Australia/Sydney`、時辰不詳、農曆年界、`late_zi_day = no_advance`（年、日、時三柱皆不可判定）；候選內年柱不可判定用 2038-02-04 `Australia/Sydney`、同設定（2026-12-22 裁決；原「產生不出」的假設不成立）。
    - BF-31：上列所有命盤的每個 pointer 都能在該命盤實例上解析，且祖先不為 null。
  - US5 #6、#9：預期值依 T076 的獨立折算函式，由 `solar_terms.csv` 推得（1996 小暑在 `solar_terms.csv:1282`）。
  - 〔FR-005、FR-037、FR-039；SC-004、SC-007；US5 #1、#2、#5、#6、#9；R-13、R-22；data-model §2.26〕
- [x] T139 [P] [US5] 撰寫 `backend/tests/contract/test_contract_bazi_partial.py`，並擴充 T098 的 parity 測試。
  - 部分命盤與候選命盤的 200 回應通過 002 契約驗證。
  - US5 #4：`CAL_ZI_HOUR_UNSPECIFIED` 原樣透傳，不產出任何命盤欄位。
  - US5 #3：日柱不可判定的部分命盤 200 回應通過 002 契約驗證；`dayun.steps[*].stem_ten_god` 與 `liunian[*].stem_ten_god` 為 null，同列的 `ganzhi` 照常輸出（FR-038；SPEC-001）。
  - 部分命盤與候選命盤的 HTTP 結果與 service 結果相同。
  - 〔FR-004、FR-037～FR-039；SC-008、SC-012；US5 #3、#4；SPEC-001〕
- [x] T140 [US5] 確認後端 Red。
  - 在 `backend/src/hbof/bazi/domain/undetermined.py` 建樁，執行 T135～T139 並記錄。

#### Implementation for User Story 5（後端）

- [x] T141 [US5] 實作 `backend/src/hbof/bazi/domain/undetermined.py`：可判定柱集合、JSON Pointer 清單、原因與上游代碼。
  - 修改 `structure.py`、`shensha.py`、`geju.py`、`cong_huaqi.py`，讓它們接受可判定柱集合並帶出 `partial_basis`。
  - 依 2026-12-22 裁決修正閘門 (d)、成局判定、清單範圍、`WITHOUT_YEAR_PILLAR` 與 `upstream_code`（先改測試並確認失敗）。
  - 〔FR-037、FR-038；R-06；data-model §0.2、§2.25〕
- [x] T142 [US5] 修改 `backend/src/hbof/bazi/domain/dayun.py` 與 `backend/src/hbof/bazi/domain/liunian.py`。
  - 等級 B、C、D 逐分鐘計算，每個欄位各自取界。
  - 流年未定段的兩種歸屬與條件事件。
  - 方向、節、立春年不可判定時，給出對應的原因代碼。
  - 〔FR-031、FR-034、FR-039；R-07 第 5、6 點；R-09〕
- [x] T143 [US5] （2026-12-21 裁決：流年起年改由 `candidate.year_pillar_by_boundary.lichun` 傳入，`chart._lichun_year` 改收 `GanZhi | None`；見 research R-09）修改 `backend/src/hbof/bazi/application/service.py` 與 `backend/src/hbof/bazi/domain/chart.py`，實作候選命盤：兩個窗口各自取分鐘、各自完整組裝，`result_kind=candidates`。
  - 2026-12-22 裁決：未定段的 `upstream_code` 等級 B 為 `MINUTE_UNKNOWN`、等級 C、D 為 `HOUR_UNKNOWN`；`is_partial` 等於清單非空；大運、流年為 `null` 時各列一筆。
  - 移除 T107 的入口防呆，改寫 `test_chart_assembly_guard.py`；`chart.py` 與 `geju.py`、`liunian.py` 重複的輔助函式擇一保留。
  - 〔FR-039；R-06；data-model §2.24、§3.1〕
- [x] T144 [US5] 確認後端 Green：T135～T139 全綠，先前 Story 與 Phase 2 的後端測試不退步，ruff 與 pyright 通過，記錄。

### 8B. UI fixture 與頁面

> 順序（SPEC-005）：後端 Green（T144）→ 匯出 UI fixture（T145）→ 前端測試 → 前端 Red → 前端實作與 Green。

- [x] T145 [US5] 擴充 `backend/scripts/export_bazi_ui_fixtures.py`，新增以下情境的匯出：阿哲部分命盤、2024-02-04 候選命盤、夏令時間日期不唯一的合成部分命盤、等級 B 只知時辰。
  - 以 T144 已 Green 的後端匯出；重新匯出後，以 T109 漂移測試確認。
  - 「夏令時間日期不唯一」匯出兩份：日柱未定（1979-08-15 `Asia/Taipei`）與只剩月柱（2024-02-10 `Australia/Sydney`、農曆年界）。後者是唯一格局、大運、流年都為 null 的狀態。
  - 前端測試（T146、T147）要等本任務完成後才撰寫，Red 不得因缺檔或載入錯誤造成（SPEC-005）。
  - 〔R-18；FR-052〕

#### Tests for User Story 5（前端；MANDATORY — 先寫，實作前確認 FAIL）⚠️

> **RED GATE（前端）**：T146、T147 須先執行並記錄失敗；所用 fixture 已由 T145 匯出。
>
> 文案、元件介面、測試錨點與版面依 `contracts/ui-partial-candidates.md`（T146～T149 共用）。

- [x] T146 [P] [US5] 撰寫 `frontend/tests/component/PartialNotice.spec.ts`、`CandidateCharts.spec.ts`、`Undetermined.spec.ts`，以及 `LiunianViewer.spec.ts` 的歸屬未定案例。
  - US5 #7：每個不可判定欄位都顯示「無法判定」與原因，不留空白，並顯示部分判定說明。
  - US5 #8：兩張候選並列，各自標明分歧條件與交接時刻，不預選、不合併；窄螢幕時依序排列。
  - 流年歸屬未定段標「歸屬未定」並說明原因，分列兩種可能與會改變的事件。
  - 2026-12-22 裁決（FR-027、FR-060）：
    - 部分命盤的「假從候選」「假化」寫成上限，例如「最高只到假從候選（未含時柱）」；依 `is_partial` 判斷，不看 `label_ceiling_applied`。
    - 部分判定說明只依 `partial_basis`；等級 B 四柱齊全的命盤不顯示。
    - 缺時柱且化氣清單為空時，寫「時干不明，時干的化氣無法判定」。
    - 三柱盤的空亡不得寫「四柱未落空」。
  - 月令格名、雜氣候選、伏吟與歲運事件沒有自帶納入柱位，缺柱時在該區塊註明只依已知的柱判定，不列入不可判定清單（FR-037；data-model §0.2；負責人 2026-12-22 裁決）。
  - 〔FR-060、FR-062、FR-068；SC-015；US5 #7、#8〕
- [x] T147 [P] [US5] 擴充 `frontend/tests/e2e/flows.spec.ts`、`a11y.spec.ts`、`responsive.spec.ts`、`content-scan.spec.ts`。
  - 流程：時辰不詳的部分命盤（含 US5 #1 的歸屬未定與兩種可能）、立春交接日時辰不詳的兩張候選。
  - axe 補上部分命盤與候選命盤兩種狀態，湊滿 SC-017 的六種狀態。
  - 360 px 與 1280 px 驗證這兩種狀態。
  - 內容掃描涵蓋這兩種狀態。
  - 〔SC-016、SC-017、SC-018、SC-020；US5 #7、#8〕
- [x] T148 [US5] 確認前端 Red。
  - 建 `frontend/src/components/bazi/PartialNotice.vue`、`CandidateCharts.vue`、`Undetermined.vue` 空殼。
  - 執行 T146、T147（`corepack pnpm test`、`corepack pnpm test:e2e`）並記錄。

#### Implementation for User Story 5（前端）

- [x] T149 [US5] 實作前端：
  - `frontend/src/components/bazi/PartialNotice.vue`、`CandidateCharts.vue`。
  - 共用的 `frontend/src/components/bazi/Undetermined.vue`，以 JSON Pointer 對應原因。
  - 修改 US4 各元件，對 null 欄位一律顯示「無法判定」；LiunianViewer 加上歸屬未定段。
  - 依 T146 所列 2026-12-22 裁決調整標籤上限、部分判定說明、化氣空清單與空亡文案，並在月令格名、雜氣候選、伏吟與歲運事件註明只依已知的柱判定。
  - 〔FR-060、FR-062、FR-068〕
- [x] T150 [US5] 確認 US5 Green：後端與前端的全部測試、型別檢查、lint 與 E2E 都通過，記錄。

**Checkpoint**: 缺資料時明示缺什麼，不補造值；候選命盤並列，且不預選。

---

## Phase 9: User Story 7 - 流派設定、版本與跨系統說明（Priority: P7）

**Goal**: 所有替代流派設定都能生效，且只改變受影響的欄位；結果明列設定與版本摘要；頁面可以切換設定並整盤重算，並說明年界差異。

**Independent Test**: 對同一輸入分別以預設與各替代設定排盤，確認只有受該設定影響的欄位改變，且結果明列設定；送出未知或未支援的設定值時回錯誤；在頁面切換設定，確認整張命盤與版本摘要一起更新。

### 9A. 後端：替代設定

#### Tests for User Story 7（後端；MANDATORY — 先寫，實作前確認 FAIL）⚠️

> **RED GATE（後端）**：T151～T153 須先執行並記錄失敗。
>
> 以下行為已由先前 Phase 的實作提供，屬回歸驗證，不要求 Red，但要在紀錄中逐項註明由哪個任務實作：
> - US7 #1：晚子時設定透傳，T047、T057。
> - US7 #3 與 US2 #12、#14 的神煞自坐「計入自坐」（`shensha_self_seat=include`）：T071（SPEC-003）。
> - US7 #6：時辰法，T082。
> - US7 #4、#5 與午未合化化火：T106c（領域層 Red）、T106d（實作）；T151 保留整盤差異比對，屬回歸驗證（2026-12-20 裁決）。
> - US7 #2、#7、#11 與三合系只取日支的神煞替代設定：T106a（領域層 Red）、T106b（實作）；T151 保留整盤差異比對，屬回歸驗證（2026-12-20 裁決）。
> - US7 #9、#12 的後端部分：年界設定透傳，T047、T081。
>
> 其餘案例 `MUST` 為 Red。

- [x] T151 [P] [US7] 撰寫 `backend/tests/unit/bazi/test_settings_effects.py`。
  - 每個替代設定與預設排出的整盤 JSON 相比，差異路徑集合只能落在 spec 指明的受影響欄位（字面量清單）。
  - 版本摘要會改變，`settings_applied` 反映新值。
  - 涵蓋情境：
    - US7 #2：日主乙，羊刃三種取法，目標分別為辰、寅、無。
    - US7 #3：計入自坐時，將星與華蓋改為命中（回歸，T071 已實作）。
    - US7 #4：書本版藏干，巳為丙戊庚，w 隨之改變，十神計數與五行分佈連動。
    - US7 #5：水土同宮，戊長生在申。
    - US7 #6：時辰法，只有起運與交運相關欄位改變。
    - US7 #7：三合系神煞只取年支。
    - 三合系神煞只取日支（`sanhe_shensha_basis=day_only`）：以合成命盤驗證命中只以日支為基準，差異只落在三合系神煞（SPEC-003）。
    - 午未合化化火（`wu_wei_combination=fire`）：含午未六合的合成命盤，該筆 `transform_element_candidate` 由預設的土改為火；成化狀態、其他關係與其餘欄位不變（data-model §1.6、§1.18；SPEC-003）。
    - US7 #11：天德四仲月的替代取法。
  - 〔FR-009、FR-010、FR-016、FR-019、FR-040、FR-041；SC-002；US7 #2–#7、#11；SPEC-003〕
- [x] T152 [P] [US7] 撰寫 `backend/tests/reference/test_bazi_settings_reference.py`（`reference` marker）。
  - US7 #1：2024-02-10 23:30 晚子時設為不進日，日柱甲辰、時柱甲子、日主甲，所有衍生欄位依新日主重算。
  - US7 #9：2025-01-30 12:00，預設為甲辰、丁丑、順行，並帶 `YEAR_BOUNDARY_DIFFERS`；改為農曆年界後為乙巳、丁丑、逆行。
  - US7 #12：2024 立春（2 月 4 日 16:27，UTC+8）前後各 1 分鐘，兩種年界下的年柱、月柱與大運方向；預期值由 `solar_terms.csv` 推得。
  - 〔FR-003、FR-040；SC-005；US7 #1、#9、#12；R-13〕
- [x] T153 [P] [US7] 撰寫 `backend/tests/contract/test_contract_bazi_settings.py`，以 HTTP 驗證。
  - US7 #8：小運「顯示」、伏吟範圍「僅行運伏吟」、學堂「只看支放寬版」、詞館「日干臨官支」推導，皆回 422 `BAZI_UNKNOWN_RULE_SETTING`。
  - `calendar_settings.lunar_table_basis = "utc_plus_9"` 回 `CAL_UNKNOWN_RULE_SETTING`（原樣透傳）。
  - 多個錯誤時依鍵名字母序回第一個；未知鍵以 `<unknown>` 遮蔽。
  - 〔FR-040、FR-050；SC-008；US7 #8；R-05〕
- [x] T154 [US7] 確認後端 Red。
  - 替代設定的分支先 `raise NotImplementedError`（RED GATE 所列已實作者除外）。
  - 執行 T151～T153 並記錄，回歸例外依本 Phase RED GATE 註明。

#### Implementation for User Story 7（後端）

- [x] T155 [P] [US7] （已由 T106d 提前完成，本任務只作回歸確認；2026-12-20 裁決）在 `backend/src/hbof/bazi/domain/tables/hidden_stems.py` 與 `backend/src/hbof/bazi/domain/tables/growth.py` 加入書本版藏干順序與水土同宮表，並在 `pillars.py`、`structure.py` 依設定選表。
  - 〔FR-009、FR-010、FR-040〕
- [x] T156 [P] [US7] （已由 T106b 提前完成，本任務只作回歸確認；2026-12-20 裁決）在 `backend/src/hbof/bazi/domain/tables/shensha.py` 與 `backend/src/hbof/bazi/domain/shensha.py` 加入替代設定：羊刃三種取法、三合系只取年支與只取日支、天德替代取法。
  - 「計入自坐」已於 T071 實作，不在本任務（SPEC-003）。
  - 〔FR-019、FR-040；SPEC-003〕
- [x] T157 [P] [US7] （已由 T106d 提前完成，本任務只作回歸確認；2026-12-20 裁決）在 `backend/src/hbof/bazi/domain/tables/relations.py` 與 `backend/src/hbof/bazi/domain/relations.py` 依 `wu_wei_combination` 選擇午未六合的化五行候選標籤（`earth` 為土、`fire` 為火）。
  - 只改該筆 `transform_element_candidate`；成化狀態仍固定為 `NOT_DETERMINED_IN_THIS_RULE_VERSION`，其他關係與事件不變。
  - 〔FR-016、FR-040；data-model §1.6、§1.18；SPEC-003〕
- [x] T158 [US7] 確認後端 Green：T151～T153 全綠，先前 Story 與 Phase 2 的後端測試不退步，ruff 與 pyright 通過，記錄。

### 9B. UI fixture 與頁面

> 順序（SPEC-005）：後端 Green（T158）→ 匯出 UI fixture（T159）→ 前端測試 → 前端 Red → 前端實作與 Green。

- [x] T159 [US7] 擴充 `backend/scripts/export_bazi_ui_fixtures.py`，新增以下匯出：2025-01-30 年界差異、§18.1 書本版藏干、羊刃帝旺說。
  - 以 T158 已 Green 的後端匯出；重新匯出並以 T109 確認。
  - 前端測試（T160、T161）要等本任務完成後才撰寫，Red 不得因缺檔或載入錯誤造成（SPEC-005）。
  - 〔R-18；SC-015〕

#### Tests for User Story 7（前端；MANDATORY — 先寫，實作前確認 FAIL）⚠️

> **RED GATE（前端）**：T160、T161 須先執行並記錄失敗；所用 fixture 已由 T159 匯出。

- [x] T160 [P] [US7] 撰寫 `frontend/tests/component/AdvancedSettings.spec.ts`、`YearBoundaryNote.spec.ts`、`SettingsSwitch.spec.ts`。
  - AdvancedSettings：提供 13 項可切換設定與曆法層設定，不提供 2 項固定設定。
  - US7 #9：YearBoundaryNote 列出兩種年柱並標出本盤採用者，說明紫微斗數預設以農曆正月初一換年，月柱以十二節換月。
  - US7 #10：切換設定時，請求期間舊命盤標「依舊設定」或隱藏；回應後一次替換所有區塊；版本摘要同步更新；不出現新舊混合的畫面；只採用最後一次請求。
  - 〔FR-056、FR-061、FR-063；SC-015；US7 #9、#10〕
- [x] T161 [P] [US7] 擴充 `frontend/tests/e2e/flows.spec.ts`。
  - 切換流派設定後整盤重算，版本摘要隨之更新。
  - 連續快速切換兩次，只顯示最後一次的結果。
  - 2025-01-30 的年界說明。
  - 〔FR-061、FR-063；SC-016；US7 #9、#10〕
- [x] T162 [US7] 確認前端 Red。
  - 前端建 `YearBoundaryNote.vue` 空殼。
  - 執行 T160、T161 並記錄。

#### Implementation for User Story 7（前端）

- [x] T163 [US7] 前端：
  - 補齊 `AdvancedSettings.vue` 的全部可切換設定。
  - 實作 `YearBoundaryNote.vue`。
  - 在 `frontend/src/stores/chart.ts` 與 `ChartView.vue` 實作「依舊設定」標示，以及整盤一次替換。
  - 〔FR-056、FR-061、FR-063〕
- [x] T164 [US7] 確認 US7 Green：後端與前端的全部測試都通過；`frontend/tests/requirements-map.ts` 不再有「待補」項目，T119 全綠，記錄。

**Checkpoint**: 所有 User Story 都可以獨立運作，並已整合。

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: 規則版本快照、SC-003 獨立來源、內容與隱私、安全、效能、容器、CI，以及合併前審查。

### 測試（先寫）

- [x] T165 [P] 在 `backend/tests/unit/bazi/test_rule_version.py` 加入 1.0.0 golden snapshot（比照 001 T165，只放在測試端）。
  - 釘住：w 常數、分數單位、所有門檻、FR-040 預設值與預設摘要、各查表的內容雜湊與列數。
  - 每個預期值都是取自素材或 spec 的字面量，或是已通過全查表測試的表格雜湊。
  - 這是變更偵測，不屬紅燈先行；任何常數改變而 `BAZI_RULE_VERSION` 沒有升版，就會失敗。
  - 〔FR-042；R-04〕
- [x] T166 [P] 擴充 `backend/tests/reference/test_tools_independence.py`，納入 `build_bazi_cases_shouxing.py`：不得 import `hbof`、`skyfield`、`jplephem`。
  - 並撰寫 `backend/tests/reference/test_bazi_vs_shouxing.py`：
    - 讀取 `bazi_cases_shouxing.csv`，至少 500 組相同的完整輸入（等級 A，1900–2100，四種大運方向組合，含晚子時與各時辰）。
    - 逐欄比對：四柱、每柱五行陰陽、十神、藏干（含順序）、藏干十神、長生、納音、空亡、10 步大運干支、流年干支。
    - 斷言 provenance 記錄的每欄有效比對數都 ≥ 500。
    - 流年年份清單：起年由 `solar_terms.csv` 的立春判定，迄年由測試端的獨立折算函式推得，不沿用來源的 `Yun` 年份。
    - 同口徑不一致時 ⛔：停止、查證並提報，不得排除欄位或修改預期值。
  - 〔SC-003；OD-06；R-13〕
- [x] T167 [P] 撰寫 `backend/tests/contract/test_contract_bazi_content.py`。

  回應內容掃描（完整、部分、候選、擴充神煞）：
  - 沒有自然語言解讀、吉凶、喜忌標籤、事件斷言、準確率或旺衰欄位。
  - 所有字串值都是代碼、日期或時刻。

  原始碼掃描（`backend/src/hbof/bazi/`）：
  - 沒有旺衰計算（strength）路徑或旗標。
  - 沒有任何 LLM SDK 匯入。
  - 性別只在大運方向使用。

  〔FR-036、FR-045～FR-048；SC-010；R-11〕
- [x] T168 [P] 擴充 `backend/tests/integration/test_log_redaction.py`。
  - 對八字端點的成功與各種錯誤請求（含 422、400、413、429、500）送出可辨識的金絲雀出生時刻、經度、性別與時區。
  - 這些值在日誌、錯誤回應與錯誤追蹤中都出現 0 次。
  - 〔FR-051；SC-009；R-21〕
- [x] T169 [P] 擴充 `backend/tests/integration/test_http_security.py`，對八字端點驗證：
  - 不允許的 `Origin` 回 403，預檢不放行。
  - 非受信任來源送出偽造的 `X-Forwarded-For` 時，標頭被忽略。
  - 多跳代理時，由右向左跳過受信任代理，取第一個不受信任的 IP。
  - 不同來源的限流各自獨立。
  - 超過限流時回 429 `BAZI_RATE_LIMITED` 並帶 `Retry-After`，同一時段的曆法端點不受影響。
  - 〔FR-054；SC-012；OD-04、OD-08；R-12、R-17〕
- [x] T170 [P] 撰寫 `backend/tests/perf/test_bazi_latency.py`（`perf` marker）。
  - 單一實例、啟動就緒後開始計時，冷快取與熱快取各送 1,000 筆合成請求（含 10 步大運與完整流年），p95 < 1 秒。
  - 印出回應大小。
  - 〔SC-011；R-19〕
- [x] T171 [P] 撰寫 `backend/tests/unit/test_frontend_container.py`（靜態檢查，比照 `test_dockerfile.py`）。

  `frontend/Dockerfile`：
  - 兩個 FROM 完全等於 R-17 的標籤加 digest：
    - `node:24.18.1-bookworm-slim@sha256:235600a8101ab264e117b1768e925532262668dc9b581ef1dd7d96ced463b8e7`
    - `nginxinc/nginx-unprivileged:1.30.6-alpine@sha256:f5116ed4606f3eb015dd4a8e28cb9b351476dc0ad4bc6e9f93b19cec130cdf03`
  - 執行階段為非 root。

  `frontend/nginx.conf`：
  - CSP 字串與 `vite.config.ts` 的 `preview.headers` 完全相同。
  - 含 `Referrer-Policy: no-referrer`、`X-Content-Type-Options: nosniff`。
  - `/api/` 轉發時以覆寫方式設定 `X-Forwarded-For`、`X-Forwarded-Proto`，不附加。
  - 只含 server 區段，Dockerfile 把它複製到 `/etc/nginx/conf.d/default.conf`，不覆蓋映像的主 `/etc/nginx/nginx.conf`（映像已把 pid 與各 `*_temp_path` 放在 `/tmp`）。若 Dockerfile 覆蓋主設定，`pid` 與所有 `*_temp_path` 都 `MUST` 指向 `/tmp`（SPEC-008）。

  `compose.yaml`：
  - 既有 `calendar` 服務的名稱與安全設定逐項不變。
  - 新增的 frontend 服務綁 `127.0.0.1:8080`，並設 `read_only: true`、`tmpfs: [/tmp]`、`cap_drop: ALL`、`no-new-privileges`（SPEC-008）。
  - `HBOF_CORS_ALLOWED_ORIGINS` 明列前端來源，不用萬用字元。

  〔OD-04；R-16、R-17；SPEC-008〕
- [x] T172 [P] 擴充 `backend/tests/unit/test_backend_ci_workflow.py`，並新增 `backend/tests/unit/test_frontend_ci_workflow.py`、`backend/tests/unit/test_codeql_workflow.py`（皆為靜態檢查）。

  backend-ci：
  - `exhaustive` job 只在 `schedule` 與 `workflow_dispatch` 執行完整的 `-m exhaustive`，PR 與 push 不執行。
  - `image-scan` 的條件不變。

  frontend-ci：
  - paths 為 `frontend/**`、`backend/src/**`、`backend/pyproject.toml`、`backend/uv.lock`、`specs/002-bazi-chart/contracts/**` 與 `.github/workflows/frontend-ci.yml`（U-06、SPEC-007，2026-12-19 核准）；Node 24.18.1、pnpm 12.30.1；actions 以 SHA 釘選。
  - 步驟順序：兩處 frozen install（嚴格 peer）→ ESLint、Prettier `--check`、`vue-tsc --noEmit` → 重新產生型別並 `git diff --exit-code` → Vitest → `vite build` → Playwright 與 axe（含星曆 cache）→ 兩處 `pnpm audit`（主專案 `--prod --audit-level high`，工具專案全部）→ 前端映像 Trivy 掃描。

  codeql：languages 含 `javascript-typescript`。

  〔OD-02、OD-04、OD-07；R-20；SPEC-007〕
- [x] T173 確認 T166～T172 為 Red（尚未有工具輸出、Dockerfile、nginx、compose 擴充與 workflow），記錄。
  - T165 與 T170 屬快照與量測，照實記錄首次結果。

### 實作

- [x] T174 實作 `backend/tests/reference/tools/build_bazi_cases_shouxing.py`（`lunar_python==1.5.0`，固定種子），產生 `backend/tests/reference/fixtures/bazi_cases_shouxing.csv` 與 `bazi_cases_shouxing.provenance.json`。
  - 對齊口徑並記錄：`setSect` 對應晚子時、`getYun(性別)`、軟體版藏干、火土同宮。
  - 記錄正規化規則與逐欄有效比對數。
  - 在 `backend/tests/reference/fixtures/THIRD_PARTY_NOTICES.md` 補上來源聲明。
  - 執行方式：`uv run --group tools python tests/reference/tools/build_bazi_cases_shouxing.py`。
  - 〔SC-003；OD-06；R-13〕
- [x] T175 [P] 建立 `frontend/Dockerfile`（多階段，兩個 FROM 依 R-17，執行階段為非 root，只放靜態檔）與 `frontend/nginx.conf`。
  - nginx 負責服務靜態檔、history fallback 到 `index.html`，並轉發 `/api/` 到後端。
  - 設定 R-16 的安全標頭，並覆寫轉送標頭。
  - `nginx.conf` 只提供 server 區段，放在 `/etc/nginx/conf.d/default.conf`，不覆蓋映像的主 `nginx.conf`；若需覆蓋主設定，`pid` 與所有 `*_temp_path` 都指向 `/tmp`（SPEC-008）。
  - 〔OD-04；R-16、R-17；SPEC-008〕
- [x] T176 擴充根目錄的 `compose.yaml`：新增 frontend 服務（`127.0.0.1:8080`，安全限制比照 calendar：`read_only: true`、`tmpfs: [/tmp]`、`cap_drop: ALL`、`no-new-privileges`），並在 `calendar` 的 `HBOF_CORS_ALLOWED_ORIGINS` 加入前端來源。
  - 既有服務的其他設定不動。
  - 〔OD-04；R-17；SPEC-008〕
- [x] T177 [P] 修改 `.github/workflows/backend-ci.yml`：新增 `exhaustive` job（`if: github.event_name == 'schedule' || github.event_name == 'workflow_dispatch'`，沿用星曆 cache 與 `uv run --no-sync`）。
  - 同步更新檔頭的「weekly schedule runs the dependency scan only」註解。
  - 〔OD-07；R-14、R-20〕
- [x] T178 [P] 建立 `.github/workflows/frontend-ci.yml`，內容依 T172 所列的觸發條件、版本與步驟順序。
  - paths 含工作流本身 `.github/workflows/frontend-ci.yml` 與後端依賴檔 `backend/pyproject.toml`、`backend/uv.lock`（SPEC-007）。
  - 第三方 action 以完整 commit SHA 釘選；Trivy binary 沿用 backend-ci 已驗證的 SHA-256。
  - 〔OD-02、OD-04；R-20；SPEC-007〕
- [x] T179 [P] 修改 `.github/workflows/codeql.yml`：languages 加入 `javascript-typescript`。
  - 〔R-20〕
- [x] T180 建置前端映像，並以 Trivy 掃描（`--ignore-unfixed --exit-code 1 --severity HIGH,CRITICAL`）。
  - 以 `docker compose -f compose.yaml up -d` 啟動；frontend 服務在 `read_only: true` 下正常啟動並回應 `/`，日誌沒有 `Read-only file system` 錯誤（SPEC-008）。
  - `docker compose exec frontend id -u` 不是 0。
  - 依 quickstart §6 驗證回應標頭：CSP、`nosniff`、`Referrer-Policy`、`frame-ancestors 'none'`。
  - 結果記入驗收報告。
  - 〔OD-04；R-17；SPEC-008〕
- [x] T181 全面確認 Green，並記錄每一項的結果：
  - 後端：`uv run pytest`、`-m perf`、`-m exhaustive`、`ruff`、`pyright`。
  - 前端：`typecheck`、`lint`、`format:check`、`test`、`build`、`test:e2e`。
  - 依賴稽核：兩處 `pnpm audit`。`reviews/20261219-od-verification.md` 所載 4 則 moderate 開發依賴公告，依憲法「依賴漏洞修補政策」處理並記錄。
  - 〔憲法驗證誠信〕
- [x] T182 依 `specs/002-bazi-chart/quickstart.md` §1～§7 完整走一遍，含 §5.1～§5.3 的 API 驗證與 §5.4 的頁面手動驗證。
  - 以 Windows NVDA 人工檢查表單標籤、錯誤宣告與四柱表欄列標頭。
  - 檢查 WebP 遮罩與水墨視覺。
  - 結果只記實際觀察，不得推定。
  - 〔SC-017；OD-03；FR-067〕
- [x] T183 撰寫 `specs/002-bazi-chart/verification-report.md`，內容包括：
  - SC-001～SC-021 逐項的證據（測試檔、執行指令、結果）。
  - plan「核准條件與驗收項目」中 OD-01～05、OD-08 每一條的證據；OD-06、07 的結果。
  - 本檔的 Red／Green 紀錄摘要、人工檢查紀錄、依賴稽核結果與 lockfile 雜湊。
  - FR-052 確認：測試資料只有素材與合成資料。
  - 〔憲法 V〕
- [x] T184 以 `sdd-review` 的 code 角色獨立審查實作，比對 spec、plan 與本 tasks。須含 SC-010「沒有旺衰或 LLM 路徑」的程式碼審查。
  - 報告寫入 `specs/002-bazi-chart/reviews/`。
  - 〔憲法「審查關卡」〕
- [x] T185 以 `sdd-review` 的 qa 角色獨立審查測試與資安，涵蓋紅燈紀錄真實性、預期值來源、隱私與安全標頭，報告寫入 `specs/002-bazi-chart/reviews/`。
  - 〔憲法「審查關卡」〕
- [x] T186 以 `sdd-review` 的 coordinator 角色整合 T184、T185 的報告並裁決，報告寫入 `specs/002-bazi-chart/reviews/`。
  - 有阻擋項時，回到對應任務修正並重跑 T181。
- [x] T187 🔒 專案負責人核准合併。⛔ 未核准不得合併到 main。

---

## Dependencies & Execution Order

### Phase 依賴

```text
Phase 0 設計定案審查（T001 → 🔒T002）
  └─> Phase 1 Setup（T003–T011；T003 受發布時間限制）
        └─> Phase 2 Foundational（2A OD-01 → 2B 共用 HTTP 與契約 → 2C bazi 骨架）
              └─> Phase 3 US1 🎯 MVP
                    └─> Phase 4 US2
                          └─> Phase 5 US3
                                └─> Phase 6 US6（完整命盤首度可經 HTTP 取得；見 U-08）
                                      └─> Phase 7 US4（頁面）
                                            └─> Phase 8 US5（部分與候選：8A 後端 → 8B UI fixture 與頁面）
                                                  └─> Phase 9 US7（流派設定：9A 後端 → 9B UI fixture 與頁面）
                                                        └─> Phase 10 Polish → 合併前審查 → 🔒T187
```

- **Phase 執行順序與 spec 優先序不同**：US6 排在 US4 之前，原因是 openapi 規定完整命盤必須含 `geju`（U-08），已於 2026-12-19 經負責人核准。若負責人日後另有裁決（例如修改契約，讓 US4 可以先行），依裁決調整本段與 Phase 6、7 的順序。
- **US 之間的依賴**：
  - US2 依賴 US1（四柱與藏干）。
  - US3 依賴 US1（日主、月柱）、US2（T068 的共用關係表），以及 Phase 2A（`jie_interval_at`、`moment_instants`）。
  - US6 依賴 US1、US2（結構、關係）。
  - US4 依賴 US1～US3 與 US6。
  - US5 依賴 US1～US4、US6。
  - US7 依賴全部前述 Story。
- **Phase 2 內部**：
  - T012 必須是第一個執行的程式相關任務，以取得乾淨基線。
  - T013～T022 依序進行。
  - 2B 的測試（T023～T028）可以和 2A 的實作並行撰寫，但 T025 的 Green 要等 T046～T048。
  - 2C 的 T042～T048 依序進行；T042、T043 可以並行。
- **Story 內部**：測試 → 確認 Red → 實作（tables 先於使用它的模組，domain 先於 service 與 router）→ Green → Checkpoint。
  - US4 的 T128～T132 標 `[P]`，表示它們彼此可並行；但都要等 T125（labels）、T126（client 與 store）完成後才開始。
  - US5、US7 分兩段（SPEC-005）：後端測試 → 後端 Red → 後端實作與 Green → 匯出 UI fixture（T145、T159）→ 前端元件與 E2E 測試 → 前端 Red → 前端實作與 Green。前端測試要在 fixture 匯出之後才寫，Red 不得因缺檔造成。
- **Polish**：T165～T172 可並行撰寫 → T173 → T174～T179 可並行 → T180 → T181 → T182 → T183 → T184、T185 可並行 → T186 → T187。

### 人工核准與停止規則

| 任務 | 類型 | 條件 |
|---|---|---|
| T002 | 🔒 | 確認設計定案與 T001 複審結果（U-01～U-08、SPEC-001～009 已於 2026-12-19 核准並同步）；未核准不得進入 Phase 1 |
| T003 | ⛔ | 臺北時間 2026-12-20 01:42:55 前不得移除 vue-router 例外；雜湊不符時停止 |
| T007 | ⛔ | ESLint TS 設定檔需要新依賴時停止並提報 |
| T095 | ⛔ | 518,400 盤的數字不符時，先查實作再提報；不得修改預期值 |
| T166、T174 | ⛔ | 與 `lunar_python` 同口徑比對不一致時停止並提報；不得排除欄位 |
| 任一 Red 任務 | ⛔ | Red 的原因若是 `ImportError` 或收集錯誤，先修測試，再記錄 Red |
| T187 | 🔒 | 合併核准 |

---

## Parallel Example: 各 User Story

```text
# US1：測試可並行
T050 test_tables_basic.py ｜ T051 test_pillars.py ｜ T052 test_bazi_material_cases.py ｜ T053 test_chart_meta.py
# US1：查表可並行
T055 hidden_stems.py＋ten_gods.py ｜ T056 growth.py＋nayin.py＋xunkong.py

# US2：測試可並行
T060 ｜ T061 ｜ T062 ｜ T063 ｜ T064 ｜ T065
# US2：實作的並行組
T067 structure.py ｜ T068 tables/relations.py ｜ T070 tables/shensha.py
# 之後依序執行 T069 relations.py、T071 shensha.py

# US3：測試可並行
T073 ｜ T074 ｜ T075 ｜ T076 ｜ T077 ｜ T078 ｜ T079
# US3：實作依序
T081 → T082 → T083（同一檔 dayun.py）→ T084 → T085

# US6：測試可並行
T087 ｜ T088 ｜ T089 ｜ T090 ｜ T091 ｜ T092 ｜ T093 ｜ T094 ｜ T095 ｜ T096 ｜ T097 ｜ T098 ｜ T099 ｜ T100
# US6：實作
T102 → T103，T104 → T105 → T106（同一檔 cong_huaqi.py）→ T107

# US4：測試可並行
T111 ｜ T112 ｜ T113 ｜ T114 ｜ T115 ｜ T116 ｜ T117 ｜ T118 ｜ T119 ｜ T120 ｜ T121 ｜ T122
# US4：基礎可並行
T124 ｜ T125 ｜ T126
# T125、T126 完成後，元件可並行（都用到 labels 與 store）
T128 ｜ T129 ｜ T130 ｜ T131 ｜ T132
# 之後依序執行 T127 → T133

# US5：後端測試可並行
T135 ｜ T136 ｜ T137 ｜ T138 ｜ T139
# US5：T145 匯出 fixture 之後，前端測試可並行
T146 ｜ T147

# US7：後端測試可並行
T151 ｜ T152 ｜ T153
# US7：後端實作可並行
T155 ｜ T156 ｜ T157
# US7：T159 匯出 fixture 之後，前端測試可並行
T160 ｜ T161
```

---

## Implementation Strategy

### 前置關卡

先完成 Phase 0：設計定案的獨立審查（T001）與 🔒 負責人核准（T002）。未通過前，不得開始任何實作。

### MVP First（Setup ＋ Foundational ＋ US1）

1. Phase 1 Setup。
2. Phase 2 Foundational（阻擋所有 Story）。完成時，001 擴充與凍結回歸、全站合併契約、錯誤透傳、限流分桶與本文上限都可驗證。
3. Phase 3 US1：四柱與每柱衍生欄位、中繼資料、提示代碼與旗標延伸。
4. **停下驗證**：以 §18.1、§19 素材案例確認 US1 的參考測試與單元測試全綠。
   - MVP 的交付物是可核對、可重現的四柱與每柱衍生欄位（領域層加曆法整合）。
   - HTTP 端點要到 Phase 6 結束才回完整命盤（U-08）。

### Incremental Delivery

1. US2 → 整盤結構、關係與神煞可驗證。
2. US3 → 大運與流年通過獨立節氣參考比對。
3. US6 → 格局完成，完整命盤可經 HTTP 取得。這是第一個可對外展示的 API 增量。
4. US4 → 頁面端對端可用。這是第一個可對外展示的使用者增量。
5. US5 → 部分命盤與候選命盤。
6. US7 → 流派設定與跨系統說明。
7. Polish → 獨立來源、效能、容器、CI、驗收報告 → 合併前審查 → 🔒 合併。

### 執行分工（依專案慣例）

由 Opus 子代理依 Phase 實作，每個 Phase 開一個分支；主代理負責審查與驗證，修正一輪後才提交。每個 Phase 的 Checkpoint 都要以 Red／Green 紀錄佐證。

---

## 需求追溯

### FR → 任務

| FR | 任務 |
|---|---|
| FR-001 | T046、T047、T097 |
| FR-002 | T047、T052、T085、T097 |
| FR-003 | T036、T044、T047、T152 |
| FR-004 | T039、T047、T139 |
| FR-005 | T053、T058、T138 |
| FR-006、FR-007 | T051、T052、T057 |
| FR-008 | T050、T055 |
| FR-009 | T050、T055、T151、T155 |
| FR-010 | T050、T056、T151、T155 |
| FR-011 | T050、T056 |
| FR-012 | T050、T051、T056、T057 |
| FR-013～FR-015 | T060、T067 |
| FR-016 | T061、T062、T068、T069、T151、T157 |
| FR-017、FR-018 | T062、T069、T092 |
| FR-019 | T063、T070、T071、T151、T156 |
| FR-020～FR-023 | T064、T070、T071 |
| FR-024 | T063、T064、T071 |
| FR-025 | T087、T096、T102、T103 |
| FR-026 | T088、T096、T103 |
| FR-027 | T089～T095、T102、T104～T106 |
| FR-028 | T073、T081 |
| FR-029 | T016、T074、T076、T082 |
| FR-030 | T075、T076、T083 |
| FR-031 | T074、T082、T083、T137、T142 |
| FR-032 | T073、T075、T081、T083 |
| FR-033 | T013、T014、T015、T019、T057、T073、T081 |
| FR-034、FR-035 | T077、T078、T084、T137、T142 |
| FR-036 | T077、T084、T167 |
| FR-037、FR-038 | T135、T139、T141、T142 |
| FR-039 | T016、T017、T021、T136、T137、T142、T143 |
| FR-040 | T036、T044、T063、T064、T071、T151～T153、T155、T156、T157 |
| FR-041 | T036、T037、T044、T053、T058、T100 |
| FR-042 | T035、T037、T042、T165 |
| FR-043 | T045、T053、T084、T099 |
| FR-044 | T045、T051、T057 |
| FR-045 | T093、T167 |
| FR-046、FR-047 | T035、T167、T184 |
| FR-048 | T100、T167 |
| FR-049 | T053、T058 |
| FR-050 | T026、T032、T036、T039、T043、T048、T153 |
| FR-051 | T039、T043、T047、T168 |
| FR-052 | T040、T109、T110、T145、T183 |
| FR-053 | T023、T038、T047、T097、T098 |
| FR-054 | T027、T028、T039、T048、T097、T098、T169 |
| FR-055 | T114、T120、T127、T129 |
| FR-056 | T113、T128、T160、T163 |
| FR-057 | T113、T128 |
| FR-058 | T114～T118、T129～T133 |
| FR-059 | T116、T118、T122 |
| FR-060 | T146、T149 |
| FR-061 | T118、T133、T160、T161、T163 |
| FR-062 | T117、T132、T146、T149 |
| FR-063 | T112、T126、T160、T161、T163 |
| FR-064 | T115、T118、T133 |
| FR-065 | T115、T122、T130 |
| FR-066 | T111、T118、T125、T133 |
| FR-067 | T113、T114、T118、T121、T124、T147、T182 |
| FR-068 | T121、T133、T146、T147、T149 |
| FR-069 | T006、T112、T122、T126、T127 |

### SC → 任務

| SC | 任務 |
|---|---|
| SC-001 | T051、T052、T065、T079、T094 |
| SC-002 | T050、T060、T061、T063、T064、T071、T073～T075、T087、T151 |
| SC-003 | T166、T174 |
| SC-004 | T076、T079、T138 |
| SC-005 | T076、T096、T152 |
| SC-006 | T099 |
| SC-007 | T135～T139 |
| SC-008 | T039、T139、T153 |
| SC-009 | T168 |
| SC-010 | T167、T184 |
| SC-011 | T170 |
| SC-012 | T027、T098、T139、T169 |
| SC-013 | T087～T095 |
| SC-014 | T077、T078、T137 |
| SC-015 | T109、T111～T119、T146、T160、T159 |
| SC-016 | T120、T147、T161 |
| SC-017 | T121、T147、T182 |
| SC-018 | T121、T147 |
| SC-019 | T122 |
| SC-020 | T122、T147 |
| SC-021 | T115、T122 |

### OD 與驗收條件 → 任務

| OD | 驗收條件（plan「核准條件與驗收項目」） | 任務 |
|---|---|---|
| OD-01 | `jie_interval_at`：只收 tz-aware；範圍 [1898 小寒, 2101 大雪)；首界可查，末界與範圍外拋錯；與對外節時刻比較 | T016、T020 |
| OD-01 | `moment_instants`：A 1 筆；B 至多 240 筆；早子、晚子各至多 120 筆；C、D 至多 2,880 筆；整分鐘列舉、UTC 排序去重、不補空洞、保留重疊；跳時、回撥、不連續、全空、年界 | T017、T021 |
| OD-01 | 匯出干支工具與 `ganzhi_offset` | T015、T019 |
| OD-01 | 修訂 001 python-interface（含 `test_public_interface.py` 匯出數 41 → 45，SPEC-002） | T013、T014 |
| OD-01 | AST 例外（含 `scan_calendar_boundary` 唯一配對放行，SPEC-002） | T023、T030 |
| OD-01 | 全站契約聯集 | T024、T025、T031 |
| OD-01 | 001 凍結回歸（001 測試只允許 U-03、U-04、SPEC-002 核准的擴充改寫） | T012、T022、T049 |
| OD-02 | 兩處 manifest、lockfile、嚴格 peer、frozen install | T003、T178 |
| OD-02 | 產生型別、可重現性、以 TS 6.0.3 驗證 | T005、T134、T172、T178 |
| OD-02 | 依賴稽核 | T181 |
| OD-03 | scoped CSS 與全域變數；只轉用到的 PNG；WebP 遮罩；字型自架 | T124 |
| OD-03 | 沒有 Google Fonts 請求 | T122 |
| OD-03 | 視覺、無障礙與實際操作驗收 | T121、T182 |
| OD-04 | 映像標籤加 digest 鎖定、非 root、Trivy；唯讀根目錄與 `/tmp` tmpfs（SPEC-008） | T171、T175、T176、T180 |
| OD-04 | 代理重設轉送標頭；只信任 `HBOF_TRUSTED_PROXIES`；偽造標頭、多跳、來源隔離 | T169、T171、T175 |
| OD-04 | 只擴充既有 compose.yaml | T171、T176 |
| OD-05 | 方向；含秒 UTC 選節；非負 S；分鐘法 `(S+30)//60`、時辰法 `S//7200` | T074、T076、T082 |
| OD-05 | `clock_local` 錨點 | T075、T083 |
| OD-05 | 29／30／31 秒、7,199／7,200 秒；雙方向 | T074、T076 |
| OD-05 | 非整小時夏令時間；夾日 | T075 |
| OD-05 | 逐欄區間（US3 #16–17、US5 #9） | T137、T138、T142 |
| OD-06 | `lunar_python` 工具與逐欄覆蓋矩陣（≥500） | T166、T174 |
| OD-07 | 518,400 盤 exhaustive；marker；每週與手動觸發 | T010、T095、T172、T177 |
| OD-08 | 依前綴分桶；共用兩個限流變數；雙向互不影響；429 錯誤碼與 Retry-After；healthz 豁免 | T027、T033、T169 |
| OD-08 | 4,096 bytes 通過、4,097 bytes 回 413（含分塊傳輸）；`test_config.py` 覆寫斷言擴充（SPEC-002） | T028、T034、T039 |

### 驗收情境 → 測試任務（87 個）

| Story | 情境 → 測試任務 |
|---|---|
| US1（5） | #1 T051、T052、T097；#2 T052；#3 T052；#4 T053、T100；#5 T053、T100 |
| US2（14） | #1 T063、T065；#2 T062、T065；#3 T060、T065；#4 T060、T065；#5～#8 T062；#9 T064、T065；#10 T064；#11 T064、T065；#12 T064（含計入自坐）；#13 T064、T065；#14 T064（含計入自坐） |
| US3（17） | #1、#2 T073、T079；#3 T074；#4 T075；#5 T074；#6 T076；#7～#12 T077；#13、#14 T078；#15 T076；#16 T074、T076；#17 T075 |
| US4（11） | #1 T114、T120；#2 T117、T120；#3 T117、T120；#4 T118、T122；#5 T113；#6 T113、T120；#7 T111、T118、T120；#8 T121；#9 T121；#10 T112、T122；#11 T115、T120 |
| US5（9） | #1 T137、T138、T147；#2 T136、T138、T147；#3 T135、T139；#4 T039、T139；#5 T138；#6 T137、T138；#7 T146、T147；#8 T146、T147；#9 T137、T138 |
| US6（19） | #1～#3 T087；#4、#5 T088；#6～#10 T090、T094；#11 T092；#12、#13 T091；#14 T091；#15 T089；#16～#19 T089、T094 |
| US7（12） | #1 T152；#2 T151；#3 T063、T151；#4、#5 T151；#6 T074、T151；#7 T151；#8 T036、T153；#9 T152、T160、T161；#10 T160、T161；#11 T063、T151；#12 T076、T152 |

### Edge Cases → 任務

| Edge Case | 任務 |
|---|---|
| 晚子時 | T052、T120、T152 |
| 立春交接前後各一分鐘 | T076、T152 |
| 其他節交接 | T076、T138 |
| 中氣交接前後 | T076（以中氣前後 1 分鐘的原局衍生欄位不變為案例） |
| 出生恰等於節交接分鐘 | T016、T076 |
| 真太陽時校正 | T097 |
| 夏令時間與歷史時區 | T017、T075、T137 |
| 時辰不詳 | T135、T138 |
| 等級 B 跨兩個時辰 | T135 |
| 日柱不可判定 | T135、T139 |
| 原局重複柱 | T062 |
| 關係重疊 | T062 |
| 拱合的虛支 | T062、T077 |
| 雜氣月沒有候選 | T088 |
| 月令本氣為劫財 | T087 |
| 透干取格 | T087 |
| 從格與化氣判定的邊界 | T089、T090 |
| 印比合化驗證與部分命盤 | T135 |
| 墓庫支本氣的邊界 | T089、T093、T095 |
| 印比合化驗證不涉日干 | T091 |
| 擴充神煞的設定組合 | T064 |
| 擴充神煞與部分命盤 | T135 |
| 擴充神煞查到自身柱 | T064 |
| 換運年 | T078 |
| 大運與流年超過 2100 年 | T015、T073 |
| 支援範圍端點 | T016、T076 |
| 月底夾日與閏日 | T075 |
| 農曆輸入 | T097、T113 |
| 缺性別或性別值不合法 | T036、T039 |
| 曆法層錯誤原樣透傳 | T039 |
| 頁面請求中再次切換 | T112、T160、T161 |
| 頁面重新整理或離開 | T112、T122 |

---

## Red／Green 紀錄（實作時填寫；不得捏造）

| Red 任務 | 執行日期 | 失敗數／總數 | 失敗原因摘要 | Green 任務 | 執行日期 | 結果 |
|---|---|---|---|---|---|---|
| T009（Setup 基線） | 2026-12-19 | 不適用（基線） | Setup 無 Red；`typecheck`、`lint`、`format:check`、`build` 全部 exit 0，建置產物無 inline script；後端 ruff、pyright 0 錯誤，pytest 收集 3151 個（與修改前相同、exhaustive 0 個） | — | 2026-12-19 | 通過（T003 待 2026-12-20 01:42:55 後執行） |
| T012（001 基線） | 2026-12-19 | 0／3154（基線） | 改動前：`pytest` 3150 passed、1 skipped（Windows POSIX 權限測試）、3 deselected（perf），181.89 s；ruff、pyright 0 錯誤；`CALENDAR_RULE_VERSION` 1.0.0；預設 `version_summary_code` = `1.0.0\|YB:LICHUN\|LZ:ADVANCE\|LZS:FOLLOW_DAY_PILLAR\|TST:OFF\|LT:UTC8` | T022、T049 | | |
| T018 | 2026-12-19 | 143／145 | `test_ganzhi_offset.py` 57／59、`test_jie_interval_at.py` 27／27、`test_moment_instants.py` 59／59，全為 `NotImplementedError`（通過的 2 個是字面量序列自檢與匯出同一性）；`test_public_interface.py` 屬契約解析、不要求 Red | T022 | 2026-12-19 | 四檔 151 passed；完整 pytest 3361 passed、1 failed（T025 全站層待 T048）、1 skipped；001 未改測試 2845 passed + 1 skipped；規則 1.0.0 與 `version_summary_code` 同 T012；ruff、pyright 0 錯誤（主代理重跑確認） |
| T029 | 2026-12-19 | 59／366 | 邊界掃描與合併函式樁 `NotImplementedError`；錯誤碼仍 21 碼、八字本文上限與限流分桶未實作（斷言失敗）；無收集錯誤 | T049 | 2026-12-19（中間結果） | T030～T034 後 365／366；唯一失敗 T025 `test_site_openapi`：缺 `POST /api/v1/bazi/chart` 與 130 個 002 schema，待 T046、T048 |
| T041 | 2026-12-19／2026-12-20 | 158／167 | Gemini：T035～T039 共 132／138（`test_codes` 66／67、`test_settings` 29／29、`test_rule_version` 2／2、`test_public_interface` 10／12、`test_contract_bazi_errors` 25／28；空列舉樁斷言失敗、`NotImplementedError`、未掛路由回 404），無收集錯誤。IMPL-01 後重寫 `test_rule_version` 26／29（`NotImplementedError`）。T040 provenance 自檢不要求 Red，首次 27 passed | T049 | 2026-12-20 | 完整 pytest 3554 passed、1 skipped、3 deselected（含 T025 全站契約）；ruff check、ruff format、pyright 0 錯誤；規則 1.0.0 與 `version_summary_code` 同 T012；`hbof/calendar`、`hbof/shared`、001 既有測試相對 `215c261` 零修改（主代理重跑確認） |
| T054 | 2026-12-20 | 查表 352／352；pillars 27／27；meta 18／18；旗標延伸 69／84 | 查表 `test_tables_basic` 352／352（`NotImplementedError`）；`test_pillars` 12／12、`test_bazi_material_cases` 15／15（`NotImplementedError`）；Gemini 首版 `test_chart_meta` 18／18（`NotImplementedError`）。FR-005 裁決後重寫：`test_boundary_flag_extensions` 69／84（55 依賴清單不符、1 裸 `/dayun`、6 未知欄位未報錯、7 `prune_unresolvable` 不存在之 `pytest.fail`），`test_chart_meta` 9／9 通過；無收集錯誤、無 skip／xfail | T059 | 2026-12-20 | 查表 352、pillars＋素材案例 27、meta 9、旗標延伸 84 全綠；完整 pytest 4026 passed、1 skipped、3 deselected；ruff、ruff format、pyright 0 錯誤；`hbof/calendar`、`hbof/shared`、001 既有測試相對 `2b1f349` 零修改（主代理重跑確認）。BF-17～19 端對端、BF-27～29、BF-31 實例可解析性留待 T138 |
| T066 | 2026-12-20 | 818／818 | 建樁後：`test_structure` 11／11（Codex）、`test_relations_tables` 332／332 與 `test_relations` 21／21（Gemini）、`test_shensha_core` 303／303 與 `test_shensha_extended` 151／151（Opus 子代理），全為 `NotImplementedError`；無收集錯誤、無 skip／xfail。T065 於實作後撰寫，無 Red（首次執行 10／10 通過，照實記錄） | T072 | 2026-12-20 | structure 11、relations 353、shensha 454、素材案例新增 10 全綠。Gemini 首次 Green 時 2 筆失敗，為測試預期漏列月干丙與時干壬的 `STEM_CLASH`（素材 §10.1 第 449 行「相沖：甲庚、乙辛、丙壬、丁癸」），補入後預期更嚴格，主代理已核對素材。完整 pytest 見下方 Phase 4 裁決節 |
| T080 | 2026-12-20 | 大運 45→35、流年 30／30、參考 155／185 | 大運（Codex）建樁後 `test_dayun_sequence` 12、`test_qiyun_conversion` 21、`test_jiaoyun_dates` 12 failed，測試調整後 22、13 重跑確認；流年（Gemini）18／18、12／12；皆 `NotImplementedError`。T076 `test_bazi_dayun_reference` 153／158、T079 新增 2／27（service `timeline` 樁 `NotImplementedError`）；T076 有 4 個直接呼叫已完成 `build_dayun` 的測試與 1 個選樣自檢無法 Red（照實記錄）。首輪另有 121 個五行斷言失敗，原因為參考函式本身單位寫錯（×2 應為 ×20），修正參考函式後重跑 | T086 | 2026-12-21 | 主代理獨立重跑：完整 pytest 5457 passed、1 skipped、3 deselected，ruff、ruff format（209 檔）、pyright 0 錯誤，exit 0；`hbof/calendar`、`hbof/shared`、`tests/unit`、contract、integration 相對 `271a7a5` 零修改；`chart.py` 只加 import 與檔尾 `build_timeline`，FR-005 程式零修改；參考函式（`ref_*`）經 AST 檢查不使用任何 `hbof` 名稱 |
| T101 | 2026-12-21 | 見 Phase 6 紀錄 | 見 Phase 6 紀錄 | T108 | 2026-12-21 | 見 Phase 6 紀錄 |
| T123 | 2026-12-21 | 見 Phase 7 第三批紀錄 | 見 Phase 7 第三批紀錄 | T134 | 2026-12-21 | 見 Phase 7 第三批紀錄 |
| T140（US5 後端） | 2026-12-21／2026-12-22 | T135 35／37；T136 3／3；T137 14／14；T138 素材 18／108、大運 6／171；T139 契約 5／7、parity 5／7；T143 防呆改寫 27／29、契約 3／10 | 12-21 首次執行 T135～T137，12-22 重現。T135～T138 與防呆為 `NotImplementedError`（T137 有 9 個是等級 A 版本取窗口分鐘時的 `ValueError`）；T139 與 `test_contract_bazi_chart` 為 500 ≠ 200。未失敗的是既有測試、選樣自檢與等級 A 案例（照實記錄）；無收集錯誤。2026-12-22 裁決後另有一輪：`test_undetermined` 35／62、`test_codes` 1／67、三柱窮舉不變條件 1／1（393 個已定事實會隨時柱改變，全在閘門 (d)），皆為斷言失敗 | T144 | 2026-12-22 | 後端 6,371 個收集：6,370 passed、1 skipped（Windows POSIX 權限測試）；另跑 `-m exhaustive` 2 passed（完整四柱 518,400 種 423 秒、三柱 43,200 種 262 秒）；ruff、format、pyright 0 錯誤。前端 typecheck、lint、format、build 通過，337 passed、2 failed（T119 的 US5、US7 待補項目，預期內）；`schema.gen.ts` 與契約重新產生的結果相同 |
| T148（US5 前端） | 2026-12-23 | 元件 160／516（US5 新增 158／172；另 2 個為 T119 的 US7 待補）：Undetermined 46／52、PartialNotice 51／57、CandidateCharts 32／33、LiunianViewer 8／17、DayunTimeline 8／17、BirthSummary 13／17。E2E 17／41：flows 5／12、a11y 5／11、responsive 5／11、content-scan 2／6、privacy 0／1 | 元件全為斷言失敗：空殼沒有文字、缺原因、null 的區塊整塊消失、候選命盤不渲染、區間寫成「至」、可能時段顯示 UTC。E2E 為等不到部分判定說明或兩張候選命盤、交運區間寫法不符，以及 360 px 四柱表寬 480 px 而容器只有 298 px。既有測試沒有新增失敗 | T150 | 2026-12-23 | 前端 `typecheck`、`lint`、`format:check`、`build` exit 0；元件 518 個：516 passed、2 failed（T119 的 US7 待補項目，預期內）；E2E 45／45。後端 6,395 passed、1 skipped（Windows POSIX 權限測試），ruff、format、pyright 0 錯誤；`schema.gen.ts` 重新產生的結果相同。以上由主代理重跑確認 |
| T154（US7 後端） | 2026-12-23 | T151 0／93；T152 0／14；T153 0／45；T159 漂移測試 10／54，補農曆年界後另 4／57 | T151～T153 首次執行全部通過，沒有 Red：行為都已由先前任務實作（逐項見 Phase 9 紀錄）。改以植入錯誤驗證測試：在副本中植入 32 種，全部抓到（子代理回報）。T159 為斷言失敗（缺情境、缺檔、內容），無收集錯誤 | T158 | 2026-12-23 | 後端 6,571 passed、1 skipped（Windows POSIX 權限測試）、2 deselected；ruff、format、pyright 0 錯誤；`backend/src` 零修改（主代理重跑確認） |
| T162（US7 前端） | 2026-12-23 | AdvancedSettings 40／43；SettingsSwitch 17／17；YearBoundaryNote 13／13；requirements-map 1／5；E2E 新增 7／7 | 元件皆為斷言失敗（缺選單、請求次數不符、缺說明或年柱列、US7 仍待補）；E2E 為缺選單或說明，flows 為等候逾時。未失敗的 3 個為自檢與既有行為。無匯入、編譯或缺檔錯誤 | T164 | 2026-12-23 | `typecheck`、`lint`、`format:check`、`build` exit 0；元件 595／595（T119 全綠，無待補）；E2E 52／52，沒有遇到 429；後端同 T158（主代理重跑確認） |
| T173 | 2026-12-23 | T166 15／48；T167 12／65；T168 1／37；T169 0；T171、T172 38／51，補升級步驟後另 2／61 | T166 缺工具腳本與 CSV；T171、T172 缺 Dockerfile、nginx、compose 服務與 workflow，皆為斷言失敗。T167、T168 的失敗是新測試自己寫錯，不是產品缺行為；T167～T169 屬回歸，見 Phase 10 紀錄 | T181 | 2026-12-23 | 審查修正後於 `0eb787c` 重跑：後端 6,960 passed、1 skipped；exhaustive 2、perf 5 passed；前端元件 665、E2E 54 passed；ruff、pyright、typecheck、lint、format、build exit 0；兩處 `pnpm audit` exit 0（主專案為 `--prod`）。詳見 verification-report.md §2、§8 |

---

## Notes

- `[P]` 表示檔案不同、沒有未完成的依賴；同一檔案的連續任務（例如 `dayun.py`、`cong_huaqi.py`、`chart.py`）一律依序執行。
- 每個任務完成後都執行 ruff、pyright（後端）或 typecheck、lint（前端），並以 Phase 為單位提交。
- 預期值的來源寫在每個測試檔的 docstring 或檔頭註解中（素材章節、spec 情境、參考 fixture 列號），方便審查追溯。
- 遇到上游不一致時，依 ⛔ 停止並提報，不得自行補規則或修改上游文件。

---

## 撰寫時發現的上游問題

**裁決**：2026-12-19 專案負責人於對話中全部依下列建議核准。上游文件已同步：research R-06（U-01）、R-12（U-02、U-03、U-04、行號）、R-15（U-05）、R-20（U-06）；spec US4 Why this priority（U-08）。U-07 由 T177 處理。

| 編號 | 核准的處理 |
|---|---|
| U-01 | research.md 改用 `HOUR_PILLAR_UNDETERMINED`、`DAY_PILLAR_UNDETERMINED`；`diff_openapi` 行號改為 135 |
| U-02 | 只把 `/api/v1/bazi/` 拆成獨立 bucket，其他非 `/healthz` 路徑維持共用曆法 bucket、回 `CAL_RATE_LIMITED` |
| U-03 | 001 的 21 碼與狀態以字面量清單斷言不變，全集 25 碼 |
| U-04 | 兩個既有整份比對改為 001 模組層比對，全站完整性由 T025 全站層承擔 |
| U-05 | 本機 libwebp `cwebp` 一次性轉檔，版本與參數記入 provenance |
| U-06 | `frontend-ci.yml` 的 paths 加入 `backend/src/**` |
| U-07 | T177 同步更新 backend-ci 檔頭註解 |
| U-08 | 執行順序 US1→US2→US3→US6→US4→US5→US7；spec US4 的依賴說明已更正 |

以下為撰寫時的原始紀錄。

- **U-01　不可判定原因代碼名稱不一致**
  - `research.md:122`（R-06）寫 `HOUR_UNDETERMINED`、`DAY_UNDETERMINED`。
  - `data-model.md:250–259`（§1.15）與 `contracts/openapi.json:2413` 起的 `UndeterminedReason` 都是 `HOUR_PILLAR_UNDETERMINED`、`DAY_PILLAR_UNDETERMINED`。
  - 本檔暫以 openapi 與 data-model 為準（T035、T135）。建議修正 research.md:122。
- **U-02　兩個前綴以外路徑的限流歸桶未定義**
  - `research.md:242、246`（R-12）與 plan OD-08 只規定兩個前綴分桶，以及「兩個前綴以外的路徑行為不變」。
  - 現行 `backend/src/hbof/shared/http/rate_limit.py` 讓所有非 `/healthz` 路徑共用一個 bucket，並一律回 `CAL_RATE_LIMITED`。
  - 分桶後，非兩前綴路徑（例如 404 路徑、`/docs`）要沿用曆法桶、另設一桶，還是不限流，文件沒有定義。T027、T033 依裁決實作。
- **U-03　既有測試斷言與錯誤碼擴充衝突**
  - `backend/tests/unit/shared/test_errors_http.py:141` 斷言 `len(ErrorCode) == 21`。
  - R-12（`research.md:253`）要求 `ErrorCode` 變為 25 碼，同時要求「001 的 21 個錯誤碼、各自的 HTTP 狀態與錯誤碼矩陣測試原樣保留」（`research.md:255`）。兩者在字面上無法同時成立。
  - T026 擬改為「001 子集 21 碼與狀態不變，全集 25 碼」。因為這涉及修改既有測試的預期值，須負責人確認（憲法禁止擅自修改預期值）。
- **U-04　既有的整份文件契約比對會因掛上 bazi router 而必然失敗**
  - `backend/tests/contract/test_contract_solar_terms.py:43–49` 與 `backend/tests/contract/test_error_code_matrix.py:765–772`，都以 001 契約對 `app.openapi()` 做整份比對。
  - R-12 已規定改為「全站層加模組層」兩層斷言，但沒有點名這兩個既有測試要怎麼改。T025 擬把它們改為模組層比對，由新的全站層承擔完整性，須負責人確認。
  - 另外，`research.md:248` 寫 `diff_openapi` 在 `conftest.py:141`，實際位置是第 135 行（行號誤植）。
- **U-05　WebP 轉檔工具未指定**
  - `research.md:334`（OD-03、R-15）要求把原型 PNG 一次性轉成 WebP，並且「不加入建置依賴」，但沒有指定轉檔工具（例如 cwebp 或其他本機工具），也沒有說明工具版本與參數是否要記錄。T124 待裁決。
- **U-06　frontend-ci 不會因後端變更而觸發**
  - `research.md:423`（R-20）的 `frontend-ci.yml` paths 只有 `frontend/**` 與 `specs/002-bazi-chart/contracts/**`。
  - E2E 依賴真實後端，但 `backend/**` 的變更不會觸發前端 E2E，後端回應改變可能要到下一次前端 PR 才被發現。請負責人決定是否把 `backend/**` 加入 paths（屬觀察項，T178 依現文實作）。
- **U-07　backend-ci 檔頭註解需要同步**
  - `.github/workflows/backend-ci.yml:10` 註明「The weekly schedule runs the dependency scan only」，與 R-14、R-20 新增的每週 exhaustive job 衝突。
  - T177 會同步更新註解，T172 會同步更新 `test_backend_ci_workflow.py`。只列出供確認，不另補規則。
- **U-08　「US4 只依賴 US1–US3」與契約的必填區段衝突**
  - `spec.md:242`（US4 Why this priority）寫「只要 US1–US3 完成，就能端對端展示一張完整命盤」。
  - 但 `contracts/openapi.json:5728–5746` 的 `BaziChart.required` 含 `geju`，`data-model.md:376` 又規定 `geju` 只在日主不可判定時才可為 null；FR-058 也要求頁面呈現格局與從格、化氣判定。
  - 因此沒有 US6，就無法產生符合契約的完整命盤回應。以 null 頂替則是補造的不可判定，違反憲法 IV 與 R-06。
  - 本檔把 Phase 6（US6）排在 Phase 7（US4）之前執行，MVP 的交付範圍也據此說明（HTTP 完整命盤要到 Phase 6 結束才有）。這偏離了「依 US1→US7 排 Phase」的要求，須 T002 核准，或由負責人改以修改契約等方式處理。

---

## 設計定案審查（T001）修正紀錄

**裁決**：T001 首輪報告 `reviews/20261219-design-freeze-spec-review.md`（結論 FAIL）經主代理逐項核實，2026-12-19 專案負責人全部核准下列修正（SPEC-008 由主代理降為 P3）。上游文件已同步：spec（頁首狀態、Clarifications 第十四輪）、plan（頁首）、research R-01、R-02、R-06、R-12、R-17、R-20、data-model §0.2、§2.7、§2.11、§2.22、§2.23、§5、contracts/openapi.json、contracts/python-interface.md §1，以及 `frontend/src/api/schema.gen.ts`（以 `gen:api` 重新產生）。任務編號已全檔重排，本檔全部引用與下表都是重排後的編號。首輪審查報告使用舊編號，對照如下：舊 T001～T013 不變；舊 T014～T094 各加 1（新增 T014）；舊 T095～T137 各加 2（新增 T096）；Phase 8、9 依兩段式重排——舊 T141～T143 不變、T144→T145、T138→T146、T139→T147、T140→T148、T145→T149、T146→T150、T147～T149→T151～T153、T153→T155、T154→T156、T156→T159、T150→T160、T151→T161、T152→T162、T155→T163、T157→T164（新增 T140、T144、T154、T157、T158）；舊 T158～T180 各加 7（T165～T187）。

| 編號 | 核准的處理 | 受影響任務 |
|---|---|---|
| SPEC-001 | `DayunStep.stem_ten_god`、`LiunianEntry.stem_ten_god`、`VoidResult.year_xun`、`InVoid.year_xun` 改為 nullable（`anyOf` 加 null，仍為 required）；data-model 同步；`gen:api` 重新產生 `schema.gen.ts`，新 SHA-256 為 `DC90F532…`；部分命盤測試補「日柱不可判定時大運、流年 `stem_ten_god` 為 null 且干支照常輸出」與 `year_xun` 為 null 的斷言 | T003、T135、T139 |
| SPEC-002 | 4 處 001 既有測試以「001 原斷言保留＋新增 002 擴充」改寫，不放寬：`test_public_interface.py:67`（41 → 45）、`test_errors_http.py:139–140、158–174`（併 U-03 的第 141 行）、`test_config.py:274–276`（保留曆法 4 KiB、新增八字 4 KiB）、`test_architecture_boundaries.py:192–204`（`scan_calendar_boundary` 唯一配對放行，`CALENDAR_API_IMPORTERS` 不變）；「001 測試零修改」改為只允許已核准的擴充改寫 | T013、T014（新增）、T018、T022、T023、T026、T028、T030、T049 |
| SPEC-003 | `shensha_self_seat=include` 移到 US2 實作，US7 只作回歸；US2 #11 納音本學堂與詞館、#12 年柱自坐學堂（納音本）、SC-002 整柱本詞館「癸見壬戌」補入測試；新增 `wu_wei_combination=fire` 與 `sanhe_shensha_basis=day_only` 的測試與實作 | T063、T064、T071、T151、T156、T157（新增）、Phase 9 RED GATE |
| SPEC-004 | SC-005 節交接測試補五行分佈（Phase 5）與格局名稱（Phase 6 新增任務） | T076、T096（新增） |
| SPEC-005 | Phase 8、9 改為兩段：後端測試 → 後端 Red → 後端實作與 Green → 匯出 UI fixture → 前端測試 → 前端 Red → 前端實作與 Green；前端 Red 補 `Undetermined.vue` 空殼 | Phase 8、9 全部任務；T140、T144、T154、T158（新增） |
| SPEC-006 | python-interface §1 改為：`hbof.bazi.*` 內部路徑禁令由 AST 測試強制，Ruff `TID251` 維持只對 001 內部子模組 | T030 |
| SPEC-007 | `frontend-ci.yml` paths 加入 `.github/workflows/frontend-ci.yml`、`backend/pyproject.toml`、`backend/uv.lock` | T172、T178 |
| SPEC-008 | frontend 服務 `read_only: true`＋`tmpfs: [/tmp]`；`nginx.conf` 只提供 server 區段（`conf.d/default.conf`），不覆蓋主設定，若覆蓋則 pid 與 temp path 指向 `/tmp`；靜態檢查納入、實際啟動驗證 | T171、T175、T176、T180 |
| SPEC-009 | spec、plan 頁首更新到第十四輪；T002 列同步；T040 provenance 自檢不要求 Red；data-model §5 補 FR-052；T124 改為兩張 PNG 轉 WebP、`lotus.svg` 以原 SVG 提交 | T001、T002、T041、T124 |
| SPEC-010（複審） | T026 改為「001 的 21 碼以保序子序列保留於全集中」，不是前 21 碼（`BAZI_*` 排在 `CAL_*` 與 `API_*` 之間） | T026 |
| SPEC-011（複審） | T032 補 `_STATUS` 與 `_MESSAGES`；Phase 6 排程說明行號更新為 `openapi.json:5773`、`data-model.md:377`；`test_public_interface.py` 行號更正為 67 | T032、Phase 6 說明、T013、T014、research R-02 |

## Phase 2C 實作衝突裁決（2026-12-20）

2C 實作時發現兩處上游文件與既有程式衝突，代理依規則停止並回報，主代理核實後由專案負責人於 2026-12-20 裁決如下。

| 編號 | 衝突 | 裁決 | 影響文件 |
|---|---|---|---|
| IMPL-01 | research R-04、data-model §2.3、T037 寫八字版本摘要「正規化 JSON 取 SHA-256，取法與長度比照 001 `version_summary_code`」，但 001 實作與 001 research R-07 是可讀管線字串，沒有雜湊，比照對象不存在 | 採 SHA-256 全長：`{"bazi_rule_version":"1.0.0","settings":{15 項}}`，含預設與固定設定、列舉實際值；遞迴鍵名排序、緊湊分隔、UTF-8、非 ASCII 不跳脫、無 BOM、無尾端換行；輸出 64 字元小寫十六進位。001 格式與曆法模組不變；FR-041、FR-042、FR-061 與 API 契約不變 | research R-04、data-model §2.3、T037、T044 |
| IMPL-02 | T040 把字面量 fixture 模組放 `tests/reference/fixtures/`，但 001 `test_fixture_provenance.py` 只允許該目錄放 `.csv`、`.provenance.json` 與授權聲明 | fixture 模組改放 `backend/tests/reference/bazi_material_cases.py`；provenance 與個資檢查要求不變；T174 的 CSV 與 provenance.json 路徑不變；001 測試零修改、不加白名單例外 | plan.md 結構圖、T040、T094 |

## FR-005 依賴規則裁決（2026-12-20）

US1 實作 T053、T058 時發現原 data-model §2.26 只有兩個不完整的舉例，Gemini 實作與測試自訂了沒有規格依據的 pointer 清單。主代理委派唯讀查核，以 001 公開介面與 `solar_terms.csv` 獨立核對回歸案例後提出草案，專案負責人於 2026-12-20 全部依建議核准。上游文件已同步：data-model §0（出生當地日期）、§0.2、§2.6、§2.7、§2.8、§2.21、§2.23、§2.26（整節重寫）、§2.27、§3.1；research R-06、R-22（新增）；本檔 T053、T058、T118、T133、T138 與 Phase 3 Checkpoint。contracts（openapi.json、python-interface.md）、001 文件與程式、憲法皆未修改。

| 編號 | 裁決 | 影響文件 |
|---|---|---|
| H-1 | DST 等級 A（`moment.local_standard`）延伸為 D ∪ H，農曆年界時再 ∪ Y；不列節區間依賴 | data-model §2.26.4；R-22 #4 |
| H-2 | DST 窗口（`moment.window_start_utc`、`window_end_utc`）延伸為 J ∪ D，等級 B 時再 ∪ H，農曆年界時再 ∪ Y | data-model §2.26.4；R-22 #5 |
| H-3 | 可解析規則：祖先為 null 的 pointer 不列，本身為 null 的照列 | data-model §0.2、§2.26.6、§3.1；R-22 #6 |
| H-4 | 38 項封閉 pointer 詞彙、固定次序、祖先吸收子路徑、不用裸 `/pillars`／`/dayun`、`/dayun/steps` 與 `/liunian` 只用陣列級 | data-model §2.26.2、§2.26.5；R-22 #3 |
| H-5 | 童限 `start_date` 與全部虛歲的出生西元年取 `clock_local` 的鐘面日期 | data-model §0、§2.21、§2.23、§2.26.4；R-22 #7 |
| H-6 | 對照表沒有的上游欄位 fail loud（內部例外 → 既有 `API_INTERNAL_ERROR`），不新增錯誤碼；測試端以字面量清單檢查完整性 | data-model §2.26.4、§3.1；R-22 #8；T053（BF-30）、T058 |
| H-7 | `year_pillar_by_boundary.lichun` 對應 L（`/liunian` 起年） | data-model §2.26.4；R-22 #2 |
| H-8 | 候選命盤沿用同一組 001 頂層旗標，不依子窗口重判 DST，不補造旗標 | data-model §2.26.8；R-22 #9；T138（BF-27） |
| H-9 | 本次不改 openapi 描述或列舉；`schema.gen.ts` 與其 SHA-256 不變 | R-22 #10 |
| H-10 | 核准依新 §2.26 修正 Gemini `test_chart_meta.py:129-202` 七組舊常數及相關測試（差異見下表） | T053 |
| H-11 | 經大運方向的間接依賴列為 O，不以年干陰陽實際翻轉為條件 | data-model §2.26.1、§2.26.3；R-22 #1 |
| P-1 | 規則代碼命名定案：藏干 `HIDDEN_STEMS_SOFTWARE_<地支代碼>`；長生證據 `GROWTH_STAGE_FIRE_EARTH`（positions＝本柱、stems＝日主、branches＝本柱地支、values＝`{"day_master": 日干, "earth_growth": "fire_earth"}`）；日主證據 `DAY_MASTER_FROM_DAY_STEM`。2026-12-20 補定：`hidden_stem_order=book` 時十二支一律 `HIDDEN_STEMS_BOOK_<地支代碼>`；`earth_growth=water_earth` 時長生證據 `GROWTH_STAGE_WATER_EARTH`（適用所有日主，values＝`{"day_master": 日干, "earth_growth": "water_earth"}`）。理由：`rule_code` 是 FR-044 證據，標示實際查的表與設定，不標示該格是否與預設版不同 | data-model §2.6、§2.7、§2.8、§2.27；T051、T057、T106c、T106d |
| P-2 | 天干十神的 FR-044 證據由同盤 `day_master`（含其 `evidence`）加本柱 `ganzhi` 構成，不改契約 | data-model §2.7、§2.27；T051、T057 |

**H-10 舊常數 → 新規則差異**（舊值見 `backend/tests/unit/bazi/test_chart_meta.py:129-202`；新集合定義見 data-model §2.26.4）：

| 舊常數 | 舊值摘要 | 新規則 | 修正理由 |
|---|---|---|---|
| `NEAR_JIE_MONTH_ONLY_POINTERS` | 月柱、五行分佈、格局、`/dayun`、`/liunian`（5 項） | J ∪ M（14 項，E1） | 漏通根、十神計數、空亡、關係、伏吟、神煞（驚蟄案例只換月柱，十神加權就有 5 項改變）；整個 `/dayun` 過度延伸到方向，改列 `/dayun/qiyun`、`childhood`、`steps`、`end_boundary`（節區間決定起運所依據的節） |
| `NEAR_JIE_WITH_YEAR_POINTERS` | 上列加 `/pillars/year`、`/dayun/direction`（7 項，`/dayun` 與子路徑並存） | 立春年界 J ∪ L ∪ Y ∪ M（19 項，E2）；農曆年界 J ∪ L ∪ M（14 項，E3） | 漏年柱依賴的其他柱 `in_void/year_xun`、整盤結構、方向證據；父子並存；農曆年界下不得列採用年柱與方向 |
| `YEAR_BOUNDARY_DIFFERS_POINTERS` | `/pillars/year`、`/dayun/direction`、`/dayun/steps`（3 項） | Y（19 項，E11） | 漏整盤結構、方向證據、經方向的起運、童限、結束界，以及 `/liunian` |
| `HOUR_PILLAR_DERIVED_POINTERS` | 時柱、整盤結構 8 項、`/dayun`、`/liunian`（11 項） | H（11 項，E4） | 整個 `/dayun` 過度延伸（時柱不影響方向與起運），改列 `/dayun/steps` |
| `DAY_AND_HOUR_PILLAR_DERIVED_POINTERS` | 日柱、時柱、日主、整盤結構 8 項、`/dayun`、`/liunian`（13 項） | D ∪ H（23 項，E5、E8） | 漏年柱、月柱的日主相依子欄位（天干十神、藏干、長生與證據、`in_void/day_xun`）；整個 `/dayun` 過度延伸 |
| `YEAR_DAY_HOUR_DERIVED_POINTERS` | 年、日、時柱、日主、整盤結構、`/dayun` 與 `/dayun/direction`、`/dayun/steps`、`/liunian`（16 項） | 農曆年界 Y ∪ D ∪ H（25 項，E7）；立春年界下 001 不列 `year_pillar`，為 D ∪ H（23 項） | 同上兩列；父子並存；測試底盤採立春年界卻合成含 `year_pillar` 的 `TRUE_SOLAR_TIME_SENSITIVE`、`LOCAL_LUNAR_TABLE_MAY_DIFFER`（001 不會輸出），改用農曆年界底盤 |
| `DST_AFFECTED_POINTERS` | 日柱、時柱、`/dayun`、`/liunian`（4 項，不分等級） | 等級 A：D ∪ H（23 項）或農曆年界 D ∪ H ∪ Y（25 項）；窗口：依 H-2 | 沒有依據的固定清單；漏日主相依欄位；整個 `/dayun` 與 FR-029、FR-030 衝突；不分等級 A 與窗口 |

另外修正：測試名稱去掉「matches_data_model_2_26」的誤稱；合法性檢查由「不重複、以 `/` 開頭」改為詞彙、語法、次序與可解析性（BF-31）；同一時刻有多個旗標的案例（2024-06-18 23:30、1979-08-15 07:30、2024-02-04 16:27）改為斷言完整的延伸清單（BF-24）。

### BF 案例矩陣與測試對照（2026-12-20，負責人 FR-005 要求 10.2）

測試檔：`backend/tests/unit/bazi/test_boundary_flag_extensions.py`（下稱 BFE）。預期值依 data-model §2.26 人工撰寫為字面量；E 編號見 §2.26.9。

| BF | 情境（負責人定義） | 測試 | 階段 |
|---|---|---|---|
| BF-01 | 無旗標 | BFE `test_no_flags` | US1 ✅ |
| BF-02 | 一般節交接，只有月柱變動 | BFE `test_jingzhe`（E1，±1 分鐘） | US1 ✅ |
| BF-03 | 立春交接，立春年界 | BFE `test_lichun[lichun]`（E2） | US1 ✅ |
| BF-04 | 立春交接，農曆年界 | BFE `test_lichun[lunar]`（E3） | US1 ✅ |
| BF-05 | 一般時辰交界 | BFE `test_near_shichen[hour]` | US1 ✅ |
| BF-06 | 跨晚子時 | BFE `test_near_shichen[day-hour]` | US1 ✅ |
| BF-07 | 午夜交界但四柱未變（回歸案例 D） | BFE `test_near_shichen[display]` | US1 ✅ |
| BF-08 | 晚子時跟隨日干 | BFE `test_late_zi_follow_day[E8/US1-3/late-B/no-advance]` | US1 ✅ |
| BF-09 | 晚子時固定原日日干（回歸案例 B） | BFE `test_late_zi_fixed_stem[E9-original]` | US1 ✅ |
| BF-10 | 晚子時固定次日日干 | BFE `test_late_zi_fixed_stem[E9-next]` | US1 ✅ |
| BF-11 | 晚子時跨農曆年界 | BFE `test_late_zi_fixed_stem[E10]`、`test_near_shichen[lunar-eve]` | US1 ✅ |
| BF-12 | 年界差異 | BFE `test_year_boundary_differs[E11/E11-lunar]` | US1 ✅ |
| BF-13 | 真太陽時只改變時柱 | BFE `test_true_solar[hour]`（E12）；四柱未變 `[display]`（E13） | US1 ✅ |
| BF-14 | 真太陽時跨日 | BFE `test_true_solar[eve]` | US1 ✅ |
| BF-15 | 真太陽時跨農曆年界 | BFE `test_true_solar[eve-lunar]` | US1 ✅ |
| BF-16 | DST 等級 A（回歸案例 E） | BFE `test_dst_minute[E14/E15]` | US1 ✅ |
| BF-17 | DST 等級 B | BFE `test_dst_window_before_pruning[B/B-lunar]`（依賴集合，去除前） | US1 部分；端對端 T138 |
| BF-18 | DST 等級 C／D | BFE `test_dst_window_before_pruning[C/C-lunar/C-fixed/C-fixed-lunar/D/D-lunar]`、`test_prune_unresolvable`（合成 null 祖先） | US1 部分；端對端 T138 |
| BF-19 | DST 跳過或重複分鐘 | BFE `test_dst_window_before_pruning[gap/fold]` | US1 部分；端對端 T138 |
| BF-20 | 閏月 | BFE `test_leap_month` | US1 ✅ |
| BF-21 | 當地曆表，立春年界 | BFE `test_local_lunar_table[E19]` | US1 ✅ |
| BF-22 | 當地曆表，農曆年界 | BFE `test_local_lunar_table[E20]` | US1 ✅ |
| BF-23 | 一個旗標含多個受影響欄位 | BFE `test_lichun`、`test_parent_absorbs_children`（聯集、去重、父子吸收） | US1 ✅ |
| BF-24 | 多個旗標同時出現 | BFE `test_multiple_flags_stay_separate[late/fixed/dst/lichun]` | US1 ✅ |
| BF-25 | `affected_fields` 排列順序不同 | BFE `test_parent_absorbs_children`（反轉輸入順序）、`test_same_fields_across_codes` | US1 ✅ |
| BF-26 | 相同輸入重複運算 | BFE `test_extension_schema_and_determinism` | US1 ✅ |
| BF-27 | 等級 B／C／D 跨節候選 | — | T138 |
| BF-28 | 日柱不可判定 | — | T138 |
| BF-29 | 年柱不可判定 | — | T138 |
| BF-30 | 上游欄位完整性 | BFE `test_public_field_inventory`、`test_single_field`（16 欄位）、`test_unknown_field_raises` | US1 ✅ |
| BF-31 | JSON Pointer 合法性 | BFE `test_pointer_vocabulary_and_order`（詞彙、RFC 6901、次序）；實例可解析性 | US1 部分；T138 |
| BF-32 | 原始曆法資料不變 | BFE `test_calendar_unchanged` 與每案 `_check` | US1 ✅ |

回歸案例 A（驚蟄十神加權）屬 `/ten_god_counts` 的數值，於 US2 十神計數測試（T060 `test_structure.py`）另以字面量核對；負責人與草案已獨立手算核對（比肩 2.6→2.3、偏印 2.5→1.0、七殺 2.0→1.0、正官 1.0→2.2、正印 1.0→2.0）；本表只驗其旗標延伸（BF-02）。

## Phase 4（US2）裁決與審查紀錄（2026-12-20）

負責人於 2026-12-20 裁決：

1. **規則代碼**：採 `DAY_MASTER_ROOTS_BY_ELEMENT`、`REL_<RelationType>`、`FUYIN_NATAL`、`FUYIN_BRANCH`、`SHENSHA_<CODE>`、`SHENSHA_<CODE>_<VARIANT>`；變體後綴明列於 data-model §2.27，新增變體須先列表並經負責人定案。
2. **三支關係 `is_adjacent`**：參與柱依柱位順序連續、中間無隔柱時為 `true`；`adjacency_pairs` 一律列出實際相鄰的柱對（data-model §2.13）。
3. **神煞非預設設定**：Phase 4 維持範圍（目前拋 `NotImplementedError`）。最遲在 T107 之前，由 T106a 拆出領域層測試並驗證 Red，T106b 提前完成 T156；T151 保留整盤差異與回歸。憲法原則 V 不可豁免，不採「記錄 Red 豁免」。
4. **合併與排序**：同神煞同柱只輸出一筆；計入自坐且另一組也命中時 `year_day_both = true`、`is_self_seat = true`，保留兩組來源與依據並照常輸出旗標；預設排除自坐時另一組正常命中須保留。關係、伏吟、神煞命中與旗標的排序依文件列舉順序與年月日時（data-model §2.13～§2.15）。

主代理審查：

- 主代理獨立重跑（含 T065）：ruff、ruff format（198 檔）、pyright 0 錯誤；完整 pytest 4872 passed、1 skipped、3 deselected，exit 0；`hbof/calendar`、`hbof/shared`、001 既有測試與 US1 的 `chart.py`、`pillars.py` 及其測試相對 `0031e8f` 零修改。
- §18.1 神煞實跑結果與 US2 #1 逐項一致：8 項命中，另有年支自坐將星、日支自坐華蓋兩個旗標。
- 十神「通根」依素材 §7.2「十神五行出現在任一地支藏干」，只看同五行（示範盤劫財有兩處庚根，出現次數仍為 2）；屬素材既有定義，不另行裁決。
- 合類的 `transformation_status` 範圍依 FR-018 寫入 data-model §2.13（七種帶化五行候選的關係）。
- **已裁決（2026-12-20）：提前實作，排入 T106c、T106d。** 原問題：`hidden_stem_order=book`、`earth_growth=water_earth`、`wu_wei_combination=fire` 目前由查表與關係模組直接採預設值、不報錯（T153、T155、T157 才實作）。T107 接上完整命盤後，若未處理，這些設定會回傳以預設值計算、卻標示為非預設設定的結果。

### T106c／T106d 紀錄（2026-12-20，三個非預設設定提前實作）

- Red：替代分支建 `NotImplementedError` 樁後，`test_settings_tables` 281／307（書本版 12、水土同宮 120、化火 149；其餘 26 為預設對照組通過）、`test_settings_domain` 11／20（其餘 9 為預設對照組），皆為 `NotImplementedError`，無收集錯誤。
- Green：兩檔 327 passed；主代理獨立重跑完整 pytest 5199 passed、1 skipped、3 deselected，ruff、ruff format、pyright 0 錯誤，exit 0；`hbof/calendar`、`hbof/shared`、`chart.py`、`structure.py`、`shensha.py` 零修改。
- 介面：設定參數一律必填、無預設 fallback（`hidden_stems`、`growth_stage`、`branch_pair_relations`、`build_pillars`、`build_hidden_stems`、`build_natal_relations`、`detect_relations`）。既有測試只做機械式補參數，主代理逐檔核對無預期值變動、無刪測試。
- 負責人裁決（2026-12-20）：
  - 規則代碼 `HIDDEN_STEMS_BOOK_<地支代碼>`（十二支一律）、`GROWTH_STAGE_WATER_EARTH` 定案，見 data-model §2.8、§2.27 與上方 P-1。
  - 化火的 142 組支對與 47 筆總表比對，預期值改由 T061 字面量表 `EXPECTED_BRANCH_PAIR_MAP`（移至 `backend/tests/unit/bazi/_relation_expectations.py` 共用，內容逐字不變）只換午未一格為火（1），不得以 `WuWeiCombination.EARTH` 的查表結果作預期值（本檔「格式與慣例」：預期值 `MUST NOT` 由被測系統自算）。改寫後 `test_relations_tables` 仍 332 項。
- 未涵蓋：US7 #5「建祿格、月刃格判定不受水土同宮影響」待格局模組（T103）完成後由 T151 補驗。

## Phase 5（US3）裁決紀錄（2026-12-20）

負責人於 2026-12-20 裁決：

1. **規則代碼**：起運 `QIYUN_MINUTE`／`QIYUN_SHICHEN`；8 種非關係事件 `EVENT_<EventType>`；關係類事件沿用 `REL_<RelationType>`；`jie_code` 列入 §2.27 證據合法鍵（data-model §2.27）。
2. **流年×當步大運**：照 FR-035 字面，不列生半合、墓半合、自刑；「三刑」含三刑兩兩與子卯刑。理由：素材 §15.4 未細分，FR-035 為唯一依據，spec 優先於程式。以流年×大運專用的字面量對照表實作，不與原局共用；先補 Red（甲辰×甲辰只列歲運並臨、生半合、墓半合）再改實作（data-model §2.23）。
3. **大運×原局**：改用字面量白名單（§1.6 關係類型＋補成三合、補成三會、拱合填實、行運伏吟、反吟），刪除黑名單；依據為 §1.13 ＋ FR-032／§2.22（data-model §2.22）。
4. **兩柱事件的 target**：`position` 為 `null`，原局柱位依年月日時列在 `members`，行運支（流年或大運）放最後；柱位從 `members` 讀，不改契約（data-model §1.14、§2.22、§2.23）。

其他紀錄：

- Codex 於大運實作中途額度用盡；由 Opus 子代理接手審查並完成（預期值逐一手算核對無誤；補 US3 #17 走 `build_dayun` 路徑的測試，於實作後補寫，首次執行即通過，無 Red）。
- 已知限制：`build_dayun` 目前只處理單一分鐘（等級 A）；多分鐘窗口待 T142。
- Red／Green 紀錄（大運、流年領域層；T076、T079、T085 另記）：
  - 大運（Codex）：建樁後 `test_dayun_sequence` 12、`test_qiyun_conversion` 21、`test_jiaoyun_dates` 12 failed（皆 `NotImplementedError`）；測試調整後 22、13 failed 重跑確認；Green 三檔 47 passed。之後補 `test_dayun_excludes_annual_only_events`：2 failed／49（斷言失敗），由 Opus 接手修正轉綠。
  - 流年（Gemini）：`test_liunian_events` 18／18、`test_liunian_segments` 12／12 failed（皆 `NotImplementedError`）；Green 30 passed。
  - 裁決 2、3 的補測：`test_liunian_events` 4 failed／31（甲辰×甲辰多自刑、甲辰×丙辰多自刑、甲子×丙申多生半合、甲子×丙辰多墓半合）；`test_dayun_sequence` 2 failed／19（`SUIYUN_BINGLIN` 未被濾掉）；皆斷言失敗。另 9 個正例在舊實作下即通過（照實記錄）。既有斷言未改。
  - Green：Phase 5 五個測試檔 98 passed；完整 pytest 5297 passed、1 skipped、3 deselected；ruff、ruff format、pyright 0 錯誤，exit 0。
- 2026-12-21 裁決：
  5. **`BaziService.timeline`**：不寫進契約（憲法原則 I、VIII；簽章只支援等級 A，不宜受 SemVer 保護）。暫留供參考測試使用；T107 遷移參考測試改走 `chart()` 後刪除，不留私有殘留（已註記於 T107）。
  6. **流年起年**：讀 001 `year_pillar_by_boundary.lichun`，在鐘面年 ±1 年內比對 `year_ganzhi`；同步修訂 research R-09 與 data-model §2.23；虛歲出生年沿用 H-5；T143 改由候選命盤傳入（已註記於 T143）。
- T076 涵蓋：指名案例 24 個（US3 #6、#15、#16、Kolkata 1900、支援範圍端點、恰在交接分鐘）；US3 #16 的「交接前 29 秒順行」與 7199 秒因 tzdata 無對應偏移，改以 `build_dayun` 搭配真實 `jie_interval_at` 與合成 `MomentInstant` 測（4 個）。SC-005：1900、1901、1950、2000、2099、2100 年的 60 個非模稜節 × 前後 1 分鐘 × 兩種年界 × 兩種性別，共 480 次排盤。模稜列比照 001 T092 以 `T_low`／`T_high` 各算一組預期。

## Phase 6（US6）裁決與紀錄（2026-12-21）

負責人於 2026-12-21 裁決：

1. **規則代碼**：`GEJU_JIANLU`、`GEJU_YUEREN`、`GEJU_YUEJIE`、`GEJU_ZAQI`、`GEJU_MONTH_BENQI`、`GEJU_TRANSPARENT_STEM`、`YINBI_COMBINATION_VALIDATION`、`SHENSHA_YANGREN_DIWANG`（十干一律）、`SHENSHA_YANGREN_YANG_STEM_ONLY`（五陽干；陰干無刃）；三合系只取年支／日支與天德四仲月不取不立代碼（data-model §2.27）。
2. **格局細節**：`MonthOrderBasis` 填法、雜氣暫定候選原地標記並保留 grounds、`JI_SI_ZHENGYIN` 附掛條件（data-model §2.16、§2.17）。
3. **從格化氣解讀**：化氣 2 採素材 §10.3、5a 只看年日時、爭合與妒合定義、閘門 (f) 含同分、`label_ceiling_applied` 條件、15 閘 `values` 鍵名表；不可判定閘門不得填 `null`（data-model §2.18、§2.20）。
4. **部分命盤**：T107 只支援等級 A 完整四柱，入口明確拋 `NotImplementedError` 並先以測試鎖定；部分與候選命盤待 Phase 8，Phase 8 完成前不得對外開放或合併（已註記於 T107）。

T095 用詞修正：「候選行數」改為「候選集合大小」（主所從計 1＋並列所從數），與 OD-07 的來源審查報告 codex-2 §5 一致。從格化氣代理首跑以判定列數計量得 {1: 452,392, 2: 63,159, 3: 2,849}，經查 FR-027（單一或已定主從恰一筆）與 codex-2 §5 後改正計量方式；預期值與候選未改，主代理已核對來源。

第一階段 Red／Green（T101 中 geju、cong_huaqi、huaqi_months 部分，與 T106a）：

- 格局名稱（Gemini）：`test_geju_names` 284／285、`test_geju_zaqi` 24／25（23 為 `NotImplementedError`；1 為夾具非法干支「庚卯」造成的 `ValueError`，轉綠前改為「辛卯」，預期由正財改偏財，主代理手算核對：辛日見亥卯未取未中乙木，同陰為偏財）。另 US6 #5 夾具原四柱意外成亥子丑三會，日柱改為戊午（spec 只指定戊日、丑月、時干癸），預期不變。通過的 2 項為模型欄位紅線檢查。Green 310 passed。
- 從格化氣（Opus）：`test_cong_evidence` 26／26、`test_cong_evaluation` 39／39、`test_yinbi_validation` 39／40、`test_huaqi_evaluation` 18／18、`test_geju_content_scan` 17／19（通過者為「不得出現」類檢查），皆 `NotImplementedError`；T095 以 `-m exhaustive` 1／1。Green 142 passed；T095 計票 480,729／23,703／13,968、候選集合 387,053／125,260／6,087、墓庫排除標記 0。
- 神煞替代設定（Opus，T106a）：`test_shensha_settings` 66／81（`NotImplementedError`；其餘 15 為預設對照組）。Green 81 passed；既有神煞測試零修改。
- 主代理獨立重跑：完整 pytest 5990 passed、1 skipped、4 deselected；`-m exhaustive` 1 passed（230 秒）；ruff、ruff format、pyright 0 錯誤，exit 0；`hbof/calendar`、`hbof/shared`、`chart.py`、`models.py`、`codes.py`、contract、integration 零修改。

### Phase 6 第二階段（T094、T096～T101、T107、T108）紀錄與裁決（2026-12-21）

負責人於 2026-12-21 裁決：

1. **`assemble_bazi_chart` 簽章**：接受新增 `moment` 與 `jie_interval_at`（由 application service 注入，符合原則 VIII 與共用曆法基礎層）。不在 python-interface 公開契約內，`BaziService.chart()` 不變，不需改契約或規則版本。
2. **T100 性別不變式**：原預期「改性別後流年筆數相同」錯誤。依 FR-028、FR-029、FR-034、FR-048，性別只決定大運方向，但方向影響起運、交運與第 10 步結束年，流年筆數可以不同。改為：男女流年起年相同且等於出生所屬立春年；各自完整涵蓋至第 10 步結束年（含首尾、連續、無重複與缺漏）；共同年份除 `segments`、`is_change_year` 外逐欄相同；§18.1 示範盤男 1990–2097 共 108 筆、女 1990–2093 共 104 筆（字面量，由 US3 交運字面量手推）。獨立審查發現舊測試刪掉男盤最後一筆仍通過，已修補。
3. **T099 確定性**：保留三組代表輸入各 1,000 次與 1900、2026、2099 三個凍結日期，PR CI 必跑，不得降次或改選跑。凍結時鐘固定測試本地時區為 UTC；修正 Windows 1900 年 OSError 22、2099 年末 `date.today()` 與 `datetime.now().date()` 不一致、無參數 `time.gmtime()` 等入口未涵蓋；補凍結正向驗證、離開後還原驗證與 `src/hbof/bazi/` 靜態掃描（不得讀系統時鐘）。`monotonic`、`perf_counter`、`process_time` 只量時長、不產生日期，不凍結。
4. **T094 合成輸入**：接受以獨立腳本挑選能排出來源四柱的合成日期（provenance 標 `SYNTHETIC`，與真實出生資料區分；宣統例用 2086-02-22）。`material-19.1-yu-hede` 與 `spec-us6-table-b3` 在 UTC 下距小暑僅 45:30:36，改用 `Asia/Taipei`（同一鐘面 2047-07-05 06:00，距 53:30:36）。新增以獨立 `solar_terms.csv` 按實際時間差驗證每個合成輸入距最近「節」至少 48 小時的檢查；此檢查不取代 SC-003。

T101 Red（組裝為 `NotImplementedError` 樁；無 ImportError 或收集錯誤）：

| 測試檔 | 失敗／總數 | 原因 |
|---|---|---|
| `test_bazi_material_cases` | 28／56 | `NotImplementedError`（通過者為不經組裝的既有測試） |
| `test_bazi_dayun_reference` | 120／164 | SC-005 參數組，`NotImplementedError` |
| `test_contract_bazi_chart` | 7／10 | 斷言失敗：500 非 200 |
| `test_bazi_http_service_parity` | 2／2 | 斷言失敗：500 非 200 |
| `test_bazi_determinism` | 1 failed＋7 errors／8 | module fixture `NotImplementedError`；另 1 為 500≠200 |
| `test_chart_invariants` | 6／6 | `NotImplementedError` |
| `test_chart_assembly_guard` | 1／11 | 正向對照組失敗；10 個負向測試在樁上即通過（樁本就拋 `NotImplementedError`），無法 Red |

- 化氣閘門 2 對照組（`test_huaqi_evaluation`，負責人建議補）：實作已存在，於實作後補寫，首次執行即 2 passed（辛卯 己亥 丁未 壬寅 → fail；辛卯 乙未 丁亥 壬寅 → pass）。
- 裁決後補強的變異驗證：T100 暫改 `chart.py` 為「男盤刪最後一筆流年」得 11 failed／14 passed，還原後逐位元組相同、25 passed；另含 22 個測試內變異斷言。T094 兩例改回 UTC 時 48 小時檢查失敗（45:30:36），`Asia/Taipei` 通過。

T107：`assemble_bazi_chart` 組裝等級 A 單張完整命盤，入口防呆（非 A、`is_partial`、有候選、缺柱、瞬間數 ≠ 1）拋 `NotImplementedError`，HTTP 為 500 `API_INTERNAL_ERROR`、本文不含輸入。FR-005 程式（`_deps`、`_subsume`、`_canonical_order`、`prune_unresolvable`、`extend_boundary_flags`）未修改。兩個參考測試改經 `BaziService.chart()` 取大運與流年（斷言不變），`BaziService.timeline` 已刪除；`chart.build_timeline` 保留。

**已知限制**：T107 只支援等級 A 單張完整四柱；等級 B／C／D 部分命盤與跨節候選命盤待 Phase 8（T141～T143）。Phase 8 完成前不得對外開放或合併。

T108 Green（主代理獨立重跑，裁決修補後）：完整 pytest 6200 passed、1 skipped、4 deselected（310 秒）；`-m exhaustive` 1 passed（217 秒）；ruff、ruff format（227 檔）、pyright 0 錯誤，exit 0；`hbof/calendar`、`hbof/shared`、`models.py`、`codes.py`、contracts、001 測試零修改。

## Phase 7（US4）裁決與紀錄（2026-12-21）

負責人於 2026-12-21 裁決：

1. **ESLint 與 Prettier 衝突**：lint 原有 84 個警告（`vue/max-attributes-per-line` 51、`vue/singleline-html-element-content-newline` 14、`vue/html-self-closing` 19），皆為 eslint-plugin-vue `flat/recommended` 的排版規則與 Prettier 互相衝突，照任一方修改都會讓另一方失敗。`eslint.config.ts` 對 `.vue` 只調整這三條：前兩條關閉，`vue/html-self-closing` 改為 `['warn', { html: { void: 'always' } }]`；其他 recommended 規則、全部語意與安全規則、`vue/no-v-html: error`、`no-console: error` 保留；`lint` 指令加入 `--max-warnings 0`，保留 `--flag unstable_native_nodejs_ts_config`；Prettier `format:check` 仍強制。不新增依賴。調整後主代理實測 lint 0 errors、0 warnings，exit 0；`prettier --check` 通過。
2. **T124 WebP 轉換**：只轉八字頁實際用到的 `gorge.png`；`brush.png` 不轉換、不提交；`lotus.svg` 原樣提交（與 `preview/art/lotus.svg` 逐位元組相同，`cmp` 確認）。授權使用 Google 官方 Windows 預編譯 libwebp，下載到暫存目錄執行，不永久安裝、不加入建置依賴。

T124 轉檔 provenance：

- 工具：libwebp 1.6.0 官方 Windows 預編譯版 `libwebp-1.6.0-windows-x64.zip`（來源 `https://storage.googleapis.com/downloads.webmproject.org/releases/webp/`；SHA-256 `48886f506b21f62e4661f0f4cbfca19800897c385128e8902542d29a950c93f1`；GPG 簽章驗證為 Good signature，簽署者「WebP release signing key」，主金鑰指紋 `6B0E 6B70 976D E303 EDF2 F601 F9C3 D6BD B823 2B5D`）；`cwebp -version` 1.6.0（libsharpyuv 0.4.2）。
- 參數：`cwebp -q 80 -m 6 -metadata none preview/art/gorge.png -o frontend/public/art/gorge.webp`。
- 大小：2,274,146 → 99,518 bytes（為原檔 4.38%，減少 95.6%）；2172×724，有損 WebP。
- 透明度：來源 PNG 為 RGB（color type 2），沒有 alpha 通道；遮罩由 CSS 漸層提供，不依賴圖檔透明度。
- 畫質：`get_disto` PSNR 39.29 dB、SSIM 13.85 dB（約 0.96），且圖片以 42% 不透明度作背景顯示。
- 樣式：`tokens.css` 以 `--head-art` 取代原本暫代的 `--head-wash` 漸層；`.mod-head::before` 照原型移植背景位置、`opacity: 0.42` 與雙層 `mask-image`（`mask-composite: intersect`）。原型的 `inset: 0 -6vw` 改為 `inset: 0`，避免 360 px 下產生整頁水平捲動（US4 #9）。`preview/` 來源檔未修改。

### Phase 7 第一、二批（元件測試與實作）紀錄（2026-12-21）

Red（正式檔為空殼；失敗原因皆為 not implemented 或斷言失敗，無 import、編譯或收集錯誤）：

| 測試檔 | 失敗／總數 |
|---|---|
| `test_bazi_ui_fixtures_drift.py`（T109） | 28／30（1 為匯出函式 `NotImplementedError`，27 為缺 fixture、情境或錯誤碼的斷言；通過 2 為自我檢查） |
| `client.spec` | 10／10 |
| `stores.spec` | 12／12 |
| `labels.spec` | 161／164（首跑 5 個讀 undefined 的 TypeError，改為先斷言存在後重跑皆為斷言失敗） |
| `requirements-map.spec`（T119） | 2／5 |
| `BirthForm.spec` | 12／12 |
| T114、T115 七檔（BirthSummary、PillarsTable、DayMasterRoots、TenGodCounts、FiveElementDistribution、RelationsList、ShenshaList） | 23／26（通過 3 為空畫面上的禁用詞反向檢查） |
| T116～T118 十一檔 | 75／110（首跑 NextModulesNav 空殼 `<script setup>` 為空造成 SFC 編譯錯誤，修正空殼後重跑；分檔：Cong 7/8、Geju 7/8、Dayun 7/8、Liunian 9/9、Huaqi 5/6、ChartView 5/12、CulturalNotice 2/3、VersionSummary 5/5、BoundaryNotices 5/7、ErrorPanel 22/41、NextModulesNav 1/3） |

- `labels.spec` 中「子欄位 pointer 共 17 項」為代理計數錯誤，依 data-model §2.26.2 第 1～22 項扣 4 個整柱 pointer 為 18 項，改正；38 項清單本身未改。
- T116 中 fixture 未涵蓋的情境（透干取格 US6 #7、雜氣候選 US6 #4／#5、化氣 US6 #11、閘門「未檢查」「無法判定」）依契約型別與 spec 字面值手寫最小資料。
- 未呈現欄位（無對應標籤或不在 FR-058 範圍）：大運各步 `events`、`GateResult.values` 與 `note_codes`、從格 `is_yin_stem_following_trend`、`label_ceiling_applied`、曆法層 `affected_fields`。FR-058 對大運只要求童限列、起運標籤、交運日期。

Green（主代理獨立重跑）：`typecheck`、`lint`（`--max-warnings 0`）、`format:check`、`build` 皆 exit 0；`test` 23 檔 337 passed、2 failed，失敗的 2 項皆為 T119 依設計保留的紅燈（US5 的 CandidateCharts、PartialNotice、Undetermined，US7 的 AdvancedSettings、SettingsSwitch、YearBoundaryNote 尚待補）。後端 drift 測試 30 passed；ruff、ruff format、pyright 0 錯誤。

主代理審查修正：

- **CSP 字型**：瀏覽器實測發現 Vite 把小於 4 KB 的字型檔內嵌成 `data:` URI，被 `font-src 'self'` 擋下 19 次（違反 T122 的 `securitypolicyviolation` 為 0）。`vite.config.ts` 設 `build.assetsInlineLimit: 0`，不放寬 CSP；重建後 `dist` CSS 中 `data:font` 為 0。
- **favicon**：`index.html` 加 `<link rel="icon" href="/art/lotus.svg">`（同源），消除 `/favicon.ico` 404。
- **瀏覽器驗收**（真實後端＋`vite preview`，§18.1 1990-05-15 10:30 Asia/Taipei 男）：四柱庚午、辛巳、庚辰、辛巳；`.mod-head::before` 背景為 `gorge.webp`（200）、opacity 0.42、雙層遮罩生效；`.ink header::before` 的 `lotus.svg` 生效；主控台 0 錯誤 0 警告；1280 px 與 360 px 皆無整頁水平捲動。
- 本機啟動後端需 `HBOF_EPHEMERIS_PATH`（`backend/.cache/ephemeris/de440s.bsp`）；`playwright.config.ts` 的 webServer 未設定此變數，T120 執行 E2E 時須處理。

### Phase 7 第三批（T120～T123、T134）紀錄（2026-12-21）

- **T123 Red（照實記錄）**：E2E 於元件實作後補寫，以暫時空殼頁觀察 Red。`BaziPage.vue` 暫改為 `<template><div /></template>` 並重新 build：24／24 失敗（flows 7/7、a11y 6/6、responsive 6/6、privacy 1/1、content-scan 4/4），原因皆為找不到 h1「八字命盤」的斷言失敗，後端與 preview 正常啟動。還原後 `git diff --exit-code src/pages/BaziPage.vue` exit 0。
- **E2E 發現並修正的產品缺陷**：axe `scrollable-region-focusable`（serious）——大運表的水平捲動容器鍵盤無法到達。大運、四柱、十神計數三個寬表格容器加 `tabindex="0" role="region" aria-label="…表（可水平捲動）"`；修前「完整命盤」axe 測試失敗，修後通過，元件測試仍全綠。
- **BirthSummary 國曆時刻**（主代理審查發現）：原顯示 ISO 字串，改為只把 `T` 換成空格（不改值、不做時區計算）；先補斷言得 Red 1/4，修後 4/4。
- `playwright.config.ts`：webServer 加 `HBOF_EPHEMERIS_PATH`（相對 config 換算的 `backend/.cache/ephemeris/de440s.bsp` 絕對路徑），其餘設定未動。
- `.prettierignore` 加 `test-results/`、`playwright-report/`（負責人 2026-12-21 核准；與 .gitignore、eslint 一致，避免 E2E 失敗產物讓 format:check 失敗）。
- **瀏覽器**：Playwright 1.66.1 需 chromium build 1260，本機原只有 1228～1248。負責人 2026-12-21 授權由主代理執行 `corepack pnpm exec playwright install chromium`（下載到使用者快取，不動專案依賴）。安裝前曾以 scratchpad 的 Edge 包裝設定跑通 24／24（不在 repo）。
- **axe**：空白表單、表單錯誤、完整命盤（10 步）、錯誤畫面四態，critical 與 serious 違規皆 0。
- **隱私**（合成金絲雀 1987-11-23 04:56、Asia/Taipei、經度 121.4321、女）：金絲雀只出現在 `POST /api/v1/bazi/chart` 請求本文與畫面命盤內容；網址、history.state、localStorage、IndexedDB、cookie、主控台、其他請求皆 0；sessionStorage 只有 vue-router 的 `vue-router:scroll={}`；全部同源，無 Google Fonts；`securitypolicyviolation` 為 0；重新整理後表單與命盤清空。
- **規格未明而由實作訂定**：headless 下原生 `<input type="time">` 收不到合成按鍵，鍵盤測試的時間欄改用 `fill()`，仍斷言 Tab 可到達（原生時間元件的實體鍵盤操作待人工驗收）；`CAL_ZI_HOUR_UNSPECIFIED` 與 `BAZI_GENDER_REQUIRED` 以 `page.route` 改寫請求本文觸發，另以真實輸入觸發 `CAL_INVALID_DATETIME` 與 `CAL_AMBIGUOUS_LOCAL_TIME`；禁用字串依 FR-059 另加強弱、旺衰、身強、身弱、成敗、怎麼看這張盤、解讀，神煞區另掃 SC-021 恐慌用語。
- **已知限制**：表單選「只知時辰」或「時辰不詳」時後端回 500 `API_INTERNAL_ERROR`（T107 裁決二，待 Phase 8）。E2E 約送 20 次命盤請求，目前單一 worker 在速率限制內；CI 若改多 worker 可能觸發 `BAZI_RATE_LIMITED`。

T134 Green（主代理獨立重跑）：`typecheck`、`lint`、`format:check` exit 0；`test` 23 檔 337 passed、2 failed（T119 依設計的紅燈，US5、US7 待補）；`gen:api` 後 `git diff --exit-code src/api/schema.gen.ts` exit 0（TS 6.0.3）；`build` exit 0；正式 `test:e2e` 24 passed、exit 0。


## Phase 8（US5）裁決與紀錄（2026-12-22）

後端做到一半時有四題待裁決。專案負責人先要求另一個 Opus 5.6 代理獨立驗證前提與後果（唯讀，不告知主代理的結論），主代理再以自己的腳本重跑窮舉與關鍵例子，兩邊一致。負責人於 2026-12-22 依建議裁決：

1. **起運證據**：`seconds_diff`、`minutes_diff` 在窗口內上下界不同時，證據省略該鍵，以 `QiyunDetail` 的區間欄位為準（data-model §2.27）。
2. **缺時柱的閘門**：不列舉時柱；修正閘門 (d)，並加入成局規則（spec FR-027、Edge Cases「印比合化驗證與部分命盤」；data-model §2.18）。原做法假設「缺柱只會讓根與分數增加」，對 (d) 不成立：年月干合化成功會移走印比透根。
   - 窮舉 43,200 種三柱（60 年柱 × 12 月支 × 60 日柱），各配五鼠遁的 12 種時柱，以及晚子時 `no_advance` 加 `next_day` 的第 13 種；完整四柱以 `5cf8713` 的 `cong_huaqi.py` 為準：

     | 做法 | 判錯的從格列 | 「假從候選」列 | 「假化」列 |
     |---|---|---|---|
     | 原做法 | 155（第 13 種時柱另計 28；全在 (d)） | 16,831 | 2,907 |
     | 只修 (d) | 0 | 16,831 | 2,907 |
     | 修 (d) 加成局規則（採用） | 0 | 11,604 | 773 |
     | 再加 E 與藏干根的數值上界 | 0 | 11,604 | 773 |

   - 數值上界規則不改變任何標籤，不採用。
   - 採用後，把 12 種時柱等權計算，「假從候選」列仍有 73% 實際為「不入從」，所以頁面須寫明標籤只是上限。
3. **年柱不可判定**：新增 `WITHOUT_YEAR_PILLAR`（data-model §1.16；契約列舉加一個值，002 尚未發布，契約版本與規則版本不變）。原理由「001 幾乎產生不出沒有候選而年柱為 null 的結果」不成立：農曆年界、`no_advance`、時辰不詳時，`Pacific/Auckland` 1900–2100 年的 201 個春節有 141 個會發生，`Asia/Taipei` 為 0；立春年界不會發生。
4. **其餘解讀**：
   - 日柱不可判定時保留 `void`，只有 `day_xun` 為 null。
   - 月柱為 null 時用 `JIE_UNDETERMINED`；001 目前不會產生這種結果。
   - 流年未定段的路徑為 `/liunian/{i}/segments/{j}`，上游代碼等級 B 為 `MINUTE_UNKNOWN`、等級 C、D 為 `HOUR_UNKNOWN`。`is_partial` 的定義不變；頁面的部分判定說明只看 `partial_basis`。
   - 缺柱時把 `/geju/huaqi_evaluations` 與空亡 `hit_positions` 列入清單。缺時柱的三柱盤有 81% 化氣清單為空，不標示會被誤讀成確定沒有化氣。
     - 實作時查出：裁決時所說「其他整盤結構都自帶納入柱位」不正確，月令格局、雜氣候選、伏吟與歲運事件沒有。43,200 種三柱中，補上時柱後月令格名可能改變的有 11,110 種（建祿、月刃不變），四庫月 14,400 種的雜氣候選都可能改變，伏吟全部可能增加。負責人 2026-12-22 裁決：這四項只在頁面的對應區塊註明只依已知的柱判定（T146、T149），不列入 `undetermined_fields`；後端仍由頂層 `partial_basis` 標示。
   - 上游代碼略過 `LATE_ZI_ADVANCE_POSSIBLE`。反例：1988-10-29 `America/St_Johns` 時辰不詳，日柱應取 `DATE_AMBIGUOUS_UNDER_DST`。

實作中的決定（不改規格）：

- `resolve_dayun` 併入 `build_dayun`，方向或節不可判定時回傳 `DayunUndetermined`，不再拋 `ValueError`；呼叫端以型別收窄。
- 單張與候選命盤共用 `chart._build_chart`，各自傳入自己的柱、分鐘與立春年柱；任一窗口分不到分鐘就拋錯，不組出沒有依據的命盤。
- `cong_gates` 直接接收印比有效根的完整結果。原本用有預設值的旗標傳「根可能移走」，呼叫端漏傳時閘門 (d) 會悄悄判錯。
- `structure.py`、`shensha.py` 在 Phase 4 已支援缺柱，T141 不需修改。
- 閘門 (d) 在印比條件已失敗的 98 列仍標 `undeterminable`，依裁決文字從寬；標籤不變。

主代理驗收（2026-12-22）：讀完全部 diff，並以獨立腳本把部分與候選命盤和窗口內真實分鐘的完整命盤逐項比對。1,313 組輸入（69 組跨節）、5,084 個分鐘、67 萬筆大運段重疊，無不符；同一腳本對三種刻意植入的錯誤都能報錯。

T145（2026-12-22）：字面案例放在 `bazi_material_cases.py` 的 `BAZI_UI_INCOMPLETE_CASES`，附手算推導，主代理以日期差、餘數與 `solar_terms.csv` 逐項核對無誤。Red：漂移測試 16／45 失敗（缺情境或缺檔）；Green：漂移、出處、素材三檔 292 passed，ruff 與 pyright 通過；原有四份 fixture 位元組不變。

前端（2026-12-23）：

- **頁面約定**：文案、元件介面、錨點與版面收在 `contracts/ui-partial-candidates.md`，測試與實作共用。
- **時刻的寫法**：後端的窗口與節氣交接只有 UTC 時刻。頁面用後端給的 `moment.utc_offset` 改寫成同一瞬間的出生地記法，並一律標出偏移；不查時區資料、不判斷日期，屬排版而非曆法計算（FR-055）。原本的可能時段直接顯示 UTC，1996-06-18 出生會寫成從 6 月 17 日 16:00Z 起。
- **第 10 步結束的未定段**：依 FR-034 不算換運，條件寫「若第 10 步大運尚未結束／已結束」，不寫「交運」。
- **文字對比**：全頁底紋 `.ink::before` 讓 axe 把幾乎所有文字的對比列為「無法判斷」，T121 的四種狀態其實沒有驗到 SC-017 的 4.5:1。`a11y.spec.ts` 對 `color-contrast` 改用 `ignorePseudo`，既有四種狀態仍為 0 違規。
- **測試的驗證**：元件測試以拋棄式原型轉綠，並植入 38 種錯誤，全部抓到；E2E 同樣做法 41／41 通過，植入 21 種錯誤抓到 20 種，漏掉的是對比不足，改用 `ignorePseudo` 後抓得到。
- **新增的共用檔案**：`ChartSections.vue`（單張與候選命盤共用的區塊與次序）、`BasisNote.vue`、`RangeText.vue`、`PeriodText.vue`、`chartScope.ts`（候選命盤的編號前綴與可及名稱）、`labels/partial.ts`、`labels/datetime.ts`。沒有新增依賴。
- **版面審查**：測試全綠後，主代理看實際畫面，分兩輪修正。能量測的問題都先加 E2E 斷言，確認失敗後才改：

  | 問題 | 修正前 | 修正後 |
  |---|---|---|
  | 1280 px 單張命盤的大運表要捲動才看得到「交運」（容器 772 px） | 完整 979、部分 916、交運跨年 978、日柱未定 914 px | 都是 772 px |
  | 五行各列長條的滿格寬度不同，長短無法比較 | 完整差 31 px、候選差 27.6 px | 0 |
  | 360 px 的十神計數表要捲動（容器 298 px） | 340 px | 298 px |
  | 1920 px 候選命盤的每一欄太窄 | 432 px | 632 px（斷言至少 600） |
  | 候選命盤左右並列時標題重複顯示 | `h2` 寬 94 px | 1 px，只留給輔助技術與連結定位 |
  | 固定列蓋到第一張卡片（360、1920 px） | 蓋到 | 沒有蓋到 |
  | 1920 px 重新排盤時頁面左右跳動 | 位移 200 px | 0 |

- **也改到完整命盤的版面**：斷行規則、大運表的字級（14.5 → 13.5 px）與內距、五行長條、360 px 的十神計數表、小標題與雜氣格候選的間距、表單說明的末行。與 Phase 7 的頁面逐區塊比對，1280 px 與 360 px 的 14 個區塊文字全部相同。
- **對比量測**：主代理另以像素量測 10 種狀態（六種命盤情境，360、1280、1920 px），看得到的文字最低 5.40:1，axe 0 違規。
- **整歲簡法**：頁面的開關要到 T163 才有，範圍的寫法「7～8 歲」（US5 #9）先以元件測試涵蓋；暫時改壞四種寫法，測試都抓得到。
- **沒有驗證**：實體手機、Chromium 以外的瀏覽器、實際的螢幕閱讀器（T182 以 NVDA 人工檢查）。
- **速率限制**：一輪 E2E 有 42 次排盤，沒有遇到 429；後端允許突發 20 次、每分鐘 60 次，T161 增加案例時要留意。
- **T107 的限制**：等級 A 以外回 500 的限制已隨本 Phase 消除；合併仍依 T184～T187。

留給 T170：等級 C 要逐分鐘查節氣，熱快取 p50 約 0.23 秒（等級 A 約 0.04 秒）。各等級 24 筆抽測，冷快取 p95 為等級 A 0.94 秒、等級 C 0.85 秒，接近 SC-011 的 1 秒，量測須包含等級 C 與候選命盤。

發現但不在本 Phase 處理：001 以 Python `zoneinfo` 的 `dst()` 反推標準時，遇雙重夏令時間會差一小時。`Europe/London` 1944-07-02 00:30 的 UTC 是前一日 22:30，應為丙寅日亥時，001 給丁卯日子時。待另開修正（已於 2026-12-23 隨 QA-001 修正，見「審查後裁決」）。

## Phase 9（US7）裁決與紀錄（2026-12-23）

負責人裁決（2026-12-23）：`BirthForm.spec.ts` 在 Phase 7 斷言「土的長生」「羊刃取法」不可出現（當時註明延後到 US7），與 T163 矛盾，改為斷言兩者必須存在；其餘斷言不變。

後端（T151～T159）：

- **T151**：整盤 JSON 的差異必須等於手寫的「路徑、前值、後值」清單，兩個方向都驗。33 個案例、10 張手算命盤，涵蓋 13 項可切換設定的全部 16 個非預設值。
- **T106c／T106d 的未涵蓋項已補驗**：戊巳、己午仍為建祿格，戊午仍為月刃格；水土同宮下戊亥、戊子不成建祿、月刃。
- **沒有 Red 的案例**：RED GATE 列出的例外之外，T153 全部（設定驗證 T044、服務 T047）、US7 #12（T047、T081），以及 `qiyun_display`、`shensha_set`、`xuetang_method`、`tongzi_sha`、`xueren_method` 也在首次執行就通過。
- **書本版藏干的影響範圍**：除 US7 #4 所列的十神計數與五行分佈，通根權重、從格閘門的證據、大運與流年藏干，以及藏干規則代碼也跟著改變（FR-009、FR-027、data-model §2.27）。US7 #4 的「其他不變」解讀為十神與五行的其他數值不變。
- **T159 多匯出一份**：US7 #9 後半需要採農曆年界的命盤，任務只列立春界，主代理補 `bazi-us7-9-lunar-new-year.json`。日、時柱（己亥、庚午）為手算。原有 fixture 位元組不變。

前端（T160～T164、T119），規格未明而由實作訂定：

- 切換設定時，以上次送出的出生資料加新設定重送，不帶入表單上還沒送出的修改；還沒排過盤時不送請求。
- 切換期間舊命盤留在畫面並標「依舊設定」；改送另一筆出生資料時，舊命盤隱藏。設定選單在請求期間可以繼續切換。
- 真太陽時維持表單上的開關，切換時也重新排盤；經度空白時由後端回報。
- 曆法層提供年界與兩項晚子時設定；農曆曆表只有一種，只以文字說明。
- 年界說明接在四柱之後，每張命盤都有；兩種年柱不同時才並列。候選命盤各用自己的年柱。
- 桌機版表單比視窗高，改為自己捲動。
- 植入 17 種錯誤，元件測試抓到 14 種、E2E 抓到 3 種（子代理回報）。其中兩種「區塊停在舊設定」要連同整張重建一起移除才看得出來。

主代理驗收：讀完全部 diff，重跑前後端與 E2E，並以真實後端看 1280 px 與 360 px 的畫面：沒有整頁水平捲動，主控台 0 錯誤。

已知限制：1280 px 時「藏干順序」選單收合後，結尾的「（預設）」會截到一個字；沒有以實際的螢幕閱讀器驗證（T182）。

## 出生地時區改為中文顯示（2026-12-23）

負責人要求：出生地時區以中文顯示。追溯 FR-055、FR-056，不改 API 與排盤結果。

- 選單與選取後顯示「城市（國家或地區）」，例如「台北（台灣）」；可用中文城市、國家、IANA 名稱搜尋，「臺」與「台」視為相同。送出的值仍是 IANA 名稱。
- 名稱放在 `frontend/src/labels/timezones.ts`，取自 Unicode CLDR 48.0.0 `zh-Hant` 與 tzdb 2026b，不用瀏覽器內建名稱（Chromium 會出現「Urumqi時間」「CT」）。授權見 `frontend/THIRD_PARTY_NOTICES.md`。
- Red：71 個測試中 59 個失敗（子代理回報）。Green：元件 654／654、E2E 52／52，`typecheck`、`lint`、`format:check`、`build` exit 0（主代理重跑確認）。
- 因這項要求更新的既有預期共 5 處：`BirthForm.spec.ts` 的選項文字 2 處與選取後的值 1 處、`e2e/a11y.spec.ts` 選取後的值、`e2e/support.ts` 的欄位名稱，都改為對應的中文。
- JavaScript 壓縮後約增加 11 kB。沒有測試 Firefox 與 Safari。

## Phase 10 裁決與紀錄（2026-12-23）

負責人裁決（2026-12-23）：核准的 nginx 映像（1.30.6）掃出 39 個可修補的 HIGH／CRITICAL 弱點，且沒有較新的映像可換。採建置時升級：兩個核准的 digest 不變，執行階段以 root 執行一個步驟，解除映像對 nginx 的版本鎖定並由 nginx 官方套件庫升級（nginx 1.30.6 → 1.30.9），再切回 `101:101`；nginx 低於 1.30.7 時建置失敗。測試只放行這一個步驟（R-17）。

- **T165**：釘住全部常數、預設摘要、30 餘張表的列數與雜湊；新增常數而沒有列入也會失敗。雜湊由現行表格產生，每張都對應既有的全查表測試。
- **T166／T174（SC-003）**：520 組，12 個欄位各 520 組，0 筆不一致；1900～2100 年，四種方向各 130 組，13 段時辰（含晚子時）。選例規則在比對前訂定：距任何「節」至少 10 分鐘，沒有案例因此被剔除，最近者 28.35 分鐘。第一次比對後改過一次規則（方向分配），因為原規則最晚只到 2099 年；那次也是 0 筆不一致。
- **T167～T169 是回歸**：行為都已由先前任務實作。T167 首次 12 個失敗：藏干規則代碼格式寫錯 10 個、漏列契約欄位 1 個、掃描器漏掉動態匯入 1 個。T168 首次 1 個失敗：未知設定名稱依規格回 422，測試誤寫 400。皆依規格文件更正測試，沒有配合系統輸出。改以植入錯誤驗證：41 種全部抓到（子代理回報）。
- **T168**：`BAZI_GENDER_INVALID` 依契約固定列出 `male`、`female`，與送出的值無關；送出的值出現 0 次。日誌與標頭 0 次。
- **T170（SC-011）**：機器閒置時量測，冷快取 p95 542 ms、熱快取 p95 264 ms（各 1,000 筆）；單筆最長 3,919 ms，出現在冷快取的候選命盤。回應 177～444 KiB，未壓縮。等級 C 與候選命盤 p95 674 ms、572 ms。
- **T171、T172**：植入 32 種錯誤全部抓到（子代理回報）。
- **T177**：每週與手動的 exhaustive 不會被 main 的 push 取消（併發群組加上事件名稱）。
- **發布標籤**：負責人裁決（2026-12-23）`frontend-ci` 在 `v*` 標籤也執行，以符合憲法的發版關卡（E2E 與映像掃描）；GitHub 對標籤推送不套用 `paths`。先寫測試，Red 1 個，實作後轉綠。
- **T180**（子代理執行）：Trivy 0.77.0 掃描 0 個弱點。`compose` 以暫時的 port 覆寫啟動（8000、8080 被其他程式占用），其餘設定不變：`/`、`/bazi` 回 200，`id -u` 為 101，`nginx -t` 通過，三個安全標頭在 200、301、403、404、504 都有；經 nginx 排盤 200，外部 Origin 回 403，偽造的 `X-Forwarded-For`、`X-Forwarded-Proto` 被覆寫；瀏覽器主控台沒有 CSP 違規。
- **T180 的日誌**：沒有 `Read-only file system` 錯誤；映像啟動腳本有一行 `info: can not modify … (read-only file system?)`，是略過選用的 IPv6 設定，不影響運作。
- **已知限制**：compose 沒有設定 `HBOF_TRUSTED_PROXIES`，經 8080 的請求共用同一個限流桶。前端映像的套件版本隨建置日期改變。
- **T182 發現並修正**：本機啟動指令（`run-dev.mjs`、Playwright 設定、001 與 002 的 quickstart）缺 `--no-proxy-headers`。Uvicorn 預設採信來自 127.0.0.1 的 `X-Forwarded-For`，實測偽造標頭可繞過限流；加上參數後，偽造標頭與一般請求同樣回 429。容器映像原本就有此參數，不受影響。002 quickstart §5 另補上漏列的 `HBOF_EPHEMERIS_PATH`。修正後 E2E 52／52 通過。

### 審查後裁決（2026-12-23）

T184 結論 PASS WITH WARNINGS，T185 結論 FAIL（QA-001）。負責人裁決（2026-12-23）：

- **QA-001（001 標準時偏移）**：在本分支修正。標準時改由鎖定的 tzdata 套件內附的 tzdb 原始規則（`tzdata.zi`）取得，不再由 `ZoneInfo.dst()` 反推，不新增依賴。`1.0.0` 已合併至 `main`，依 FR-030 升版為 `CALENDAR_RULE_VERSION` 1.0.1。
- **CODE-001（候選命盤的交接時刻）**：在本分支修正。候選命盤的交接資訊增加當地鐘錶時刻與當時偏移，頁面直接顯示；只增加欄位，現有欄位不變。
- 其餘 QA-002、QA-003、CODE-002、CODE-004 屬補齊既有規定，一併修正。CODE-003 留待之後整理。QA-004 只是紀錄方式的建議，不需改程式。
- **時段結束時間（2026-12-23 補充裁決）**：只知時辰、該時辰內時鐘又有調整時，摘要的結束時間會差一小時。負責人核准在八字回應增加 `window_end_utc_offset`，在本分支修正。

修正結果（實作由子代理完成，主代理審查差異並重跑全部檢查）：

| 項目 | Red | 結果 |
|---|---|---|
| QA-001 | `test_standard_offset` 27／34，為標準時、日柱、時柱與窗口錯誤。`test_tzdb_rules` 首次只有 ImportError，不算 Red；改以舊邏輯接上新介面驗證，兩檔共 29 個失敗 | 598 個時區名稱、1900～2100 年每次轉換都與 TZif 一致；45 個名稱的部分期間改變，其餘 553 個不變。植入 17 種錯誤全部抓到（子代理回報） |
| CODE-001 交接時刻 | 後端 13、前端元件 8 | 回應增加 `clock_local`、`utc_offset`。紐約 1993-04-04 顯示 14:37（UTC-04:00） |
| CODE-001 時段結束 | 後端 25／107、前端元件 2／47 | 紐約 2024-11-03 丑時顯示 01:00 ～ 03:00 |
| QA-002 | 沒有自然的 Red（參數已存在）；逐一從 5 個檔案移除參數，對應測試都失敗 | `test_start_commands.py` 15 項 |
| QA-003 | 1 | 整張表單 `autocomplete="off"`；沒有在 Firefox、Safari 實際確認 |
| CODE-002 | 17／21，多數是共用輔助函式改為預期兩個 job | 每週一只執行兩處 `pnpm audit` |
| CODE-004 | 無（測試設定） | 只提高 E2E 後端的限流額度 |

既有測試只改了三類斷言，沒有放寬：版本字串 1.0.0 → 1.0.1；新增欄位造成的完整鍵集合與測試輸入；`frontend-ci` 新增的觸發與 job。

T185 複審（`reviews/20261223-qa-claude-2.md`）：QA-001～QA-003 已關閉，結論 PASS WITH WARNINGS。兩個新的 P3 已補：`ChartView.spec.ts` 增加有偏移值的案例（把該屬性寫死為 null 時會失敗）；三處「維持 1.0.0」的敘述加註後來升版。

T186 最終裁決（`reviews/20261223-coordinator-claude.md`）：APPROVED WITH WARNINGS，沒有阻擋開 PR 的問題。它指出驗收報告四處寫錯或過時的敘述（R-009），已更正。T183 的報告在 NVDA 與 CI 結果出來後再補上。

T182：專案負責人 2026-12-23 回報 NVDA 四項檢查正常（未提供 NVDA 與瀏覽器版本）；API、頁面與容器走查見 verification-report.md §6、§7。

T187：PR #5 於 2026-12-23 23:15（UTC+8）由專案負責人的 GitHub 帳號合併到 `main`（`1e6ebdf`）。PR 與合併後 `main` 的 `backend-ci`、`frontend-ci`、`codeql` 全部通過。

### 合併後收尾

- **CODE-003**：依負責人要求整理。`CalendarError` 轉成 API 錯誤的程式只留一份，放在 `hbof.calendar.api.schemas.calendar_api_error`，兩個 router 共用；回應不變。先寫測試：檢查 router 不自行組裝 `ErrorDetails` 的 2 項為 Red，實作後轉綠；另 8 項固定兩個端點的錯誤細節，改前改後都通過。獨立審查 PASS WITH WARNINGS：以 4,804 組錯誤輸入比對新舊程式，結果一致，OpenAPI 輸出相同。它指出的兩個測試缺口已補（新增錯誤細節欄位時、以別名繞過檢查時，測試都會失敗）；兩份 `python-interface.md` 對匯入例外的用詞原本只提到序列化，2026-12-23 專案負責人核准補上錯誤轉換；允許匯入的模組不變。
- **`reviews/20261221-code-codex.md`**：Phase 6 期間的獨立審查報告，原本沒有提交，現補入。它只涵蓋 T094、T099、T100、T107，不屬於合併前審查，T184～T186 也沒有引用；報告的三個 P2 都是測試問題，對照目前的測試碼都已修正：流年改為逐盤檢查完整年份、凍結時鐘固定本地時區、合成案例距節交接至少 48 小時。

---

# 第十六輪任務（2026-12-24）

依據 plan v1.2.0「第十六輪增補」、research R-23～R-28、data-model §2.30～§2.32、[contracts/ui-simplified-page.md](./contracts/ui-simplified-page.md)。格式、Red 認定、預期值來源、禁止事項與 🔒⛔ 規則沿用文首，素材版本改為 2.5.0。既有任務 T001～T187 的紀錄不改寫；其中與第十六輪不同的要求（大運 8／10 切換、38 項詞彙、版本字串）以本節為準。

**改寫既有測試的規則**：只能因第十六輪條文而改，每一處在「Red／Green 紀錄」列出檔案、原斷言、新斷言與對應 FR。仍有效的斷言 `MUST` 保留；只是移到收合區的內容，要先展開再照原斷言檢查。

## Phase 11：設計定案關卡（第十六輪）

- [x] T188 以 `sdd-review` 的 spec 角色獨立審查第十六輪的 spec、plan、research、data-model、contracts、quickstart 與本節，報告寫入 `specs/002-bazi-chart/reviews/<YYYYMMDD>-round16-spec-review.md`。審查員不得是撰寫者。〔憲法「審查關卡」〕
- [x] T189 依 T188 修正文件並由同一角色複審，直到沒有阻擋項；複審報告另存新檔。
- [x] T190 🔒 專案負責人核准設計定案，連同 plan OD-09～OD-12。✅ 2026-12-24 核准。⛔ 未核准不得開始 Phase 12。

## Phase 12：US8 後端 - 胎元、胎息、命宮、身宮（Priority: P8）

**Goal**: API 回傳四項輔助干支與真太陽時對照，既有欄位不變。
**Independent Test**: T193～T199 全綠；不需要前端。

### 準備（在任何實作之前）

- [x] T191 新增 `backend/scripts/export_bazi_round15_baseline.py`，以 `c364dec` 版的後端程式產生 `backend/tests/integration/baselines/bazi_round15_baseline.json`（原置於 `tests/reference/fixtures/`；依 IMPL-02 於 2026-12-24 原檔移至此處，CODE16-003）。
  - 輸入為 `bazi_cases_shouxing.csv` 的 520 組與 `export_bazi_ui_fixtures.py` 的 14 組；每組存識別碼、請求本文與正規化 JSON 的 SHA-256；檔頭記錄 commit。
  - ⛔ `backend/src/` 與 `c364dec` 不同（含未提交的變更），或基準檔已存在時，腳本自行拒絕。
  - 〔SC-023；R-24〕
- [x] T192 [P] 列出素材 2.4.6 → 2.5.0 與規則版本 1.0.0 → 1.1.0 影響的測試與 fixture（`backend/tests/`、`frontend/tests/`），寫入本檔「第十六輪紀錄」。內容未變的章節只改版本字串；不得順便改動預期值。〔憲法「素材升版」；FR-041、FR-042〕
- [x] T193 [P] 新增 `backend/tests/reference/tools/build_bazi_auxiliary_shouxing.py`，產生 `bazi_auxiliary_shouxing.csv`（≥200 組）、`zhongqi_1996_guyu_shouxing.csv` 與各自的 provenance，並更新 `backend/tests/reference/fixtures/THIRD_PARTY_NOTICES.md`（`test_fixture_provenance.py` 會檢查）。
  - 工具不得 import `hbof`。輸入以固定種子產生，涵蓋 1900～2100 年、12 個月支、12 個時支；只收距「節」與「中氣」都超過 30 分鐘、且未過中氣者；選例規則在比對前寫定，剔除數寫入 provenance。
  - 排除晚子時，或以套件對應的換日設定對齊，並寫明作法。
  - 〔SC-022；R-23〕

### 測試（先寫，確認 Red）⚠️

- [x] T194 [P] [US8] 撰寫 `backend/tests/unit/bazi/test_auxiliary.py`。
  - 720 組（5 組年干 × 12 定宮月支 × 12 時支）與測試內另寫的手推法比對。手推法逐宮數，`MUST NOT` 使用餘數公式，也 `MUST NOT` import `hbof`。
  - 胎元 60 種月柱、胎息 60 種日柱：天干五合與地支六合以字面量對照表驗證。
  - 古籍例 6 筆（素材 §19.0），字面量。
  - `palaces` 不可判定的四種原因與先後次序；交接時刻恰等於出生時刻算已過。
  - 接近中氣：29、30、31 分鐘，前後各一次；等級 B 恆為 false。
  - 〔FR-070、FR-071、FR-073；US8 #1；data-model §2.30〕
- [x] T195 [P] [US8] 撰寫 `backend/tests/reference/test_bazi_auxiliary_reference.py`。
  - P1～P6 四柱、四項與納音，字面量＋provenance。
  - T193 的 ≥200 組，四項（身宮取今法）100% 一致。
  - 12 種中氣各至少一筆，取 `solar_terms.csv` 的獨立時刻，另加 1996 年穀雨，各測前後一分鐘（捨入模糊者用 `T_low`、`T_high`）：命宮與身宮依預期改變；`BaziChart` 中 `pillars` 到 `geju` 的全部原局欄位與胎元、胎息完全相同；`dayun`、`liunian` 不列入相等比對，起運差依 US3 #15 驗證。1996 年穀雨的六個結果用素材字面量。
  - 節交接（非立春）前後各一分鐘：命宮、身宮的干支與納音不變（`basis` 的中氣會換，另行斷言）；立春前後宮干隨年干改變。
  - 1967-01-25 16:00 分別採立春與農曆年界，命宮皆為乙未。
  - 真太陽時改變時支時，命宮、身宮隨之改變，`is_after_zhongqi` 不變。
  - 〔SC-022；US8 #1～#3；FR-071〕
- [x] T196 [P] [US8] 撰寫 `backend/tests/unit/bazi/test_auxiliary_partial.py`：等級 C、D 只有 `palaces` 不可判定；日柱不可判定時胎息不可判定；等級 B 時段內有中氣（1996-04-20 寅時）列出兩種結果、交接的 UTC 與當地鐘錶時刻，`palaces` 為 null；中氣恰在時段第一分鐘時唯一判定為已過；立春候選兩張各自計算，以等級 B 的 2024-02-04 申時（台北）為例：交接前命宮己未、身宮今癸亥、古乙丑，交接後命宮辛未、身宮今乙亥、古丁丑；新項目附加在清單最後。〔FR-037～FR-039、FR-073；US8 #4、#5〕
- [x] T197 [P] [US8] 擴充 `backend/tests/unit/bazi/test_boundary_flag_extensions.py`：詞彙 41 項與固定次序；E1～E21 依 data-model §2.26.9 的新項數；新項目以字面量寫出，不由程式集合推導。〔FR-005；R-23〕
- [x] T198 [P] [US8] 撰寫 `backend/tests/integration/test_bazi_round15_baseline.py`：以基準檔為輸入來源，斷言恰 534 組且 commit 為 `c364dec`；依 R-24 移除新項目後，雜湊與基準相同；另以植入錯誤確認測試會失敗（改一個既有欄位、改一筆既有清單項目的次序）。〔SC-023；FR-072〕
- [x] T199 [P] [US8] 契約與中繼資料測試：
  - `backend/tests/contract/test_contract_bazi_chart.py`、`test_contract_bazi_partial.py`、`test_contract_bazi_content.py`：新 schema、新列舉值、禁止欄位掃描涵蓋新區塊。
  - `backend/tests/unit/bazi/{test_codes,test_public_interface,test_rule_version,test_chart_meta}.py`：匯出名單、`1.1.0`、`2.5.0`、golden snapshot 與版本摘要；`test_settings*.py`：設定 17 項，兩項新固定設定的其他值回 `BAZI_UNKNOWN_RULE_SETTING`。
  - 新增 `backend/tests/integration/test_bazi_true_solar_comparison.py`：旗標存在時有值、不存在時為 null；兩側與分別以 on、off 直接呼叫 001 的 `shichen` 相同；目前設定為 on 或 off 時兩側意義不變；以 1988-04-25 06:58 台中市經度為例；另測 1990-02-11 00:05（跨午夜，延伸清單為空、兩盤四柱相同）、1990-11-03 22:50（跨 23:00，日柱與時柱都在清單內）、1979-09-20 07:56（夏令時間，`uncorrected` 為卯時）；沒有旗標時 001 只被呼叫一次。
  - 〔FR-053、FR-054、FR-073；US9 #3；data-model §2.31〕
- [x] T200 確認 Red：執行 T194～T199，記錄失敗數與原因。T198 在尚無新欄位時應為綠，記為回歸而非 Red。

### 實作

- [x] T201 [US8] 新增 `backend/src/hbof/bazi/domain/auxiliary.py`，並在 `codes.py`、`models.py`、`__init__.py` 加型別與匯出。納音沿用 `tables/nayin.py`，干支運算沿用 001 匯出的工具；不得另寫曆法計算。〔FR-070、FR-071〕
- [x] T202 [US8] 在 `domain/chart.py` 組裝新欄位、不可判定項目與旗標依賴集合。〔FR-005、FR-073〕
- [x] T203 [US8] 在 `application/service.py` 加入真太陽時對照。〔FR-073；R-27〕
- [x] T204 [US8] 更新 `domain/rule_version.py`（1.1.0、2.5.0）、`domain/settings.py`（兩項固定設定）、`api/schemas.py`，並依 T192 清單更新版本字串；重新匯出既有 14 份頁面 fixture，差異只能是新欄位、新項目、設定與版本。〔FR-040～FR-042〕
- [x] T205 後端 Green：`uv run pytest`（不含 perf、exhaustive）、`ruff check`、`ruff format --check`、型別檢查皆 exit 0；`git diff` 確認 `backend/src/hbof/calendar/` 沒有變更。獨立的測試群組可平行執行。

**Checkpoint**：API 可回傳新欄位，SC-022、SC-023 通過，才進入 Phase 13。

## Phase 13：US8 頁面與 US9 - 簡化表單與命盤排版（Priority: P9）

**Goal**: 只填四組欄位就能看到命盤；命盤一張表看完，專業細節收合。
**Independent Test**: T207～T214 全綠。

- [x] T206 重新產生 `frontend/src/api/schema.gen.ts`（`gen:api`）；`export_bazi_ui_fixtures.py` 新增八組合成輸入並匯出：1988-04-25 06:30（P1）、06:58（真太陽時對照）、1990-02-11 00:05（跨午夜）、1990-11-03 22:50（跨 23:00）、1979-09-20 07:56（夏令時間）、接近中氣、等級 B 時段內有中氣、十神有兩項皆為 0。漂移測試同步擴充。〔R-18；SC-015〕

### 測試（先寫，確認 Red）⚠️

- [x] T207 [P] [US9] 撰寫 `frontend/tests/component/PlacePicker.spec.ts` 與 `places.spec.ts`：22 縣市恰好一次；五個舊縣名、「臺」字寫法全部命中；「新竹」「嘉義」同時列出縣與市；經度都在 118～123；選取、修改、重選後的顯示；找不到時的文字與按鈕；專業設定內的 GeoNames 出處文字；combobox 的 ARIA 與鍵盤操作。〔FR-056；US9 #2、#5；SC-024〕
- [x] T208 [P] [US9] 改寫 `BirthForm.spec.ts`、`AdvancedSettings.spec.ts`：初始可見的 `data-field-group` 恰四組；時辰選單 14 項的次序與送出值；民國年 1、85、189 有提示，0、190、1900、農曆沒有提示，未按按鈕不更改；重複時刻的出現與清除；專業設定預設收合、錯誤時展開並移動焦點；未選出生地也未選時區時不送出；送出內容不含地名。〔FR-056、FR-057、FR-073；US9 #1、#4、#5；US4 #5〕
- [x] T209 [P] [US8] 撰寫 `AuxiliaryPillars.spec.ts`：四項干支、納音與固定說明；今法與古法的樣式類別相同；接近中氣提示；不可判定原因；中氣前後兩種結果；說明文字在不同命盤下相同；沒有「較準」「懷孕」「健康」「壽命」等斷言（「不是實際的受孕日期」為唯一例外）。〔FR-075；US8 #4～#6〕
- [x] T210 [P] [US9] 撰寫 `TrueSolarComparison.spec.ts`：以 T206 後端匯出的 fixture 測試：只有時柱、日柱加時柱、夏令時間三種文字；跨午夜不渲染，旗標在進階資料使用專屬文字，全頁沒有「會改變結果」「會使時辰、日期或日柱不同」；受影響欄位清單；目前設定的文字；未開啟校正且沒有對照時，專業設定與進階資料以外沒有「真太陽時」「太陽時間」；自行開啟後基本資料列出校正後時刻。流程：改年界 → 按切換 → 再改另一項設定，三者都保留且表單開關同步，每次操作恰送出一次請求。〔FR-073；US9 #3〕
- [x] T211 [P] [US9] 改寫 `PillarsTable.spec.ts`、`DayunTimeline.spec.ts`、`LiunianViewer.spec.ts`、`stores.spec.ts`：大運、流年欄與開關；後端沒有的儲存格為「—」；10 步一次列出、沒有步數切換；選擇大運只改流年範圍、選定流年與表中兩欄，且不呼叫 API；預設選擇的五種情形（一般、換運年、童限、歸屬未定、超出範圍），以固定時鐘測試；選第 3 步後仍能到達流年範圍的第一年與最後一年；換運年同時列在前後兩步；候選命盤共用流年、大運各自選擇，以兩張步次差一步的 1993 年紐約 fixture（`bazi-us5-2-clock-change-candidates.json`）驗證：同一年在兩張顯示各自的大運，改一張的年份後另一張不出現不相符的組合。〔FR-058、FR-062、FR-074；US3 #10；US4 #1、#2；US9 #6〕
- [x] T212 [P] [US9] 改寫 `ChartView.spec.ts`、`BirthSummary.spec.ts`、`BoundaryNotices.spec.ts`、`CandidateCharts.spec.ts`、`VersionSummary.spec.ts`、`TenGodCounts.spec.ts`、`ShenshaList.spec.ts`、`GejuPanel.spec.ts`：contracts/ui-simplified-page.md §3 的區塊次序；進階資料預設收合，展開後原有內容的斷言全部保留；每一種 `bazi_affected_fields` 非空的旗標與每一種限制說明都不在收合區；空清單旗標在進階資料；自坐旗標、日上見、擴充集分組的位置依契約 §3；皆為 0 的十神顯示「沒有出現」。〔FR-058、FR-061、FR-065、FR-074；US9 #6、#7〕
- [x] T213 [P] [US9] 更新 `frontend/tests/requirements-map.ts` 與 `labels.spec.ts`：「大運 8／10 切換」改為「大運 10 步與選擇」，新增輔助干支、出生地、真太陽時對照、進階資料；新代碼與新 pointer 都有中文名稱。〔SC-015〕
- [x] T214 [P] [US9] E2E：新增 `frontend/tests/e2e/simplified.spec.ts`（不展開專業設定走完全程；SC-024 各項）；改寫 `flows`、`a11y`、`responsive`、`privacy`、`content-scan`：六種狀態各檢查收合與展開；360 px 與 1280 px；網路請求全文不含地名；新區塊納入禁用字串掃描。〔SC-016～SC-021、SC-024〕
- [x] T215 確認 Red：執行 T207～T214 並記錄；同時列出每處改寫的既有斷言與對應 FR。

### 實作

- [x] T216 [US9] 新增 `frontend/src/data/places.ts`。經度取自 GeoNames 各縣市政府所在地，以第二個獨立來源核對（差 ≤0.05°）；來源、日期、授權寫入檔頭與 `frontend/THIRD_PARTY_NOTICES.md`。⛔ 兩個來源不一致且查不出原因時停止提報。〔FR-056；OD-10；R-26〕
- [x] T216a [US9] 改寫 `frontend/src/stores/chart.ts`（`formSettings`、`applySettings`）與 `stores/viewPrefs.ts`（data-model §2.28、§2.29）。`applySettings` 是唯一送出設定變更的入口。〔FR-062、FR-063、FR-073；R-25、R-27〕
- [x] T217 [US9] 新增 `PlacePicker.vue`，改寫 `BirthForm.vue`（移除自行重送設定的 watcher）、`AdvancedSettings.vue`（含 GeoNames 出處文字）。`BirthForm.vue` 已近 900 行，時間與出生地欄位拆成獨立元件。〔FR-056、FR-057〕
- [x] T218 [US8] 新增 `AuxiliaryPillars.vue` 與 `labels/` 文案。〔FR-075〕
- [x] T219 [US9] 新增 `TrueSolarComparison.vue`、`AdvancedData.vue`，改寫 `ChartView.vue`、`ChartSections.vue`、`BirthSummary.vue`、`BoundaryNotices.vue`、`TenGodCounts.vue`、`ShenshaList.vue`、`GejuPanel.vue`、`CandidateCharts.vue`。樣式參考 `preview/` 原型。〔FR-058、FR-061、FR-074〕
- [x] T220 [US9] 改寫 `PillarsTable.vue`、`DayunTimeline.vue`、`LiunianViewer.vue`。〔FR-062、FR-074〕
- [x] T221 前端 Green：`typecheck`、`lint`、`format:check`、`test`、`build`、`test:e2e` 皆 exit 0；`gen:api` 後沒有差異。

**Checkpoint**：SC-015～SC-021、SC-024 的自動化部分通過。

## Phase 14：驗證與合併關卡（第十六輪）

- [x] T221a 看過實作畫面後的兩項簡化（專案負責人 2026-12-24 核准）：先改測試並觀察 Red，再改 `BoundaryNotices`（受影響欄位收進 `<details>`「哪些內容可能不同」）與 `BirthSummary`（時刻只寫到分、不接偏移）；T221 的前端檢查全部重跑。〔FR-058、FR-061、FR-074；contracts/ui-simplified-page.md §3〕
- [x] T222 [P] 重跑 SC-011 效能測試；另量測帶真太陽時旗標的請求（多一次曆法查詢），p95 < 1 秒。〔SC-011；R-27〕
- [x] T223 [P] 重跑 `-m exhaustive`，結果與既有基準相同。〔R-14；FR-072〕
- [x] T224 依 quickstart §5.5 實際操作頁面（1280 px 與 360 px），記錄結果。〔憲法「前端經實際操作驗收」〕
- [ ] T225 🔒（延到第十七輪完成後，與 T245 一起做）專案負責人以 NVDA 確認：四組欄位、出生地清單、專業設定與進階資料的展開收合、四柱表、當步大運與流年（第二十五輪起取代四柱表的兩欄）可正確朗讀。〔SC-017〕
- [x] T226 更新 `verification-report.md`：SC-022～SC-024 與受影響的 SC-005、SC-015～SC-021；註明身宮古法與已過中氣沒有開源實作可比對。〔SC-022〕
- [x] T227 以 `sdd-review` 的 code 與 qa 角色各做一次獨立審查，修正後複審。〔憲法「審查關卡」〕
- [x] T227a 修正 CODE16-001～007 與 QA16-001～008（專案負責人 2026-12-24 指示審查後直接修、修完複審）：可重現的缺陷先寫失敗的回歸測試；QA16-008 的農曆民國年提示不在規格內，不做。
- [x] T227b 修正複審的 CODE16-008、009 與 QA16-009～012（QA16-012 與 CODE16-008 同一件，依 FR-056 以新輸入的地點為準；QA16-011 與 CODE16-009 同一件）。
- [x] T227c 修正最終確認的 CODE16-010／QA16-014（清空出生地後離開欄位即忘記上次地點）、CODE16-011（合約補列）與 QA16-013（選項已收起時的錯誤訊息）。
- [x] T228 🔒（延到第十七輪完成後，與 T246 一起做）專案負責人核准合併。⛔ 未核准不得合併到 `main`。

## 第十六輪依賴

- T188 → T189 → T190 → Phase 12。T191 必須在 T201 之前完成；T191～T193 可平行。
- T194～T199 → T200 → T201 → T202 → T203、T204 → T205。
- T205 → T206 → T207～T214（可平行）→ T215 → T216、T216a（可平行）→ T217；T218～T220 在 T216a 之後可與 T217 平行，但 T219 與 T220 都動到命盤版面，由同一個子代理依序做。
- T221 → Phase 14。T221a 在 T224 之前完成；T222～T224 可平行。

## 第十六輪需求追溯

| 需求 | 任務 |
|---|---|
| FR-005（新 pointer） | T197、T202 |
| FR-040～FR-042（設定與版本） | T192、T199、T204 |
| FR-055 | T211、T219、T220 |
| FR-056、FR-057 | T207、T208、T216、T216a、T217 |
| FR-058 | T211、T212、T219 |
| FR-061 | T212、T219 |
| FR-062 | T211、T216a、T220 |
| FR-070 | T194、T195、T201 |
| FR-071 | T194、T195、T201 |
| FR-072 | T198、T202、T223 |
| FR-073 | T194、T196、T199、T202、T203、T209、T210、T218、T219 |
| FR-074 | T211、T212、T219、T220 |
| FR-075 | T209、T218 |
| SC-005（中氣例外） | T195 |
| SC-015 | T206～T213 |
| SC-016～SC-021 | T214、T221、T224、T225 |
| SC-022 | T193～T195、T226 |
| SC-023 | T191、T198 |
| SC-024 | T207、T208、T212、T214 |
| OD-09 | T190、T196～T198 |
| OD-10 | T190、T207、T216、T217 |
| OD-11 | T190、T199、T204 |
| OD-12 | T190、T199、T210 |

| 驗收情境 | 任務 |
|---|---|
| US3 #10（改寫） | T211 |
| US4 #1、#2、#5（改寫） | T208、T211、T212、T214 |
| US8 #1 | T194、T195 |
| US8 #2、#3 | T195 |
| US8 #4 | T196、T209 |
| US8 #5 | T196、T209 |
| US8 #6 | T209 |
| US9 #1 | T208、T214 |
| US9 #2 | T207、T208、T214 |
| US9 #3 | T199、T210、T214 |
| US9 #4 | T208 |
| US9 #5 | T207、T208、T214 |
| US9 #6 | T211、T212、T214 |
| US9 #7 | T212、T214 |

| Edge Case（本輪新增或改寫） | 任務 |
|---|---|
| 中氣交接前後（命宮、身宮改變，其餘不變） | T195 |
| 出生恰等於中氣交接分鐘 | T194、T196 |
| 節交接前後命宮不變；立春改變宮干 | T195 |
| 重複當地時刻的選擇 | T208、T214 |

## 第十六輪紀錄（實作時填寫；不得捏造）

- **T188、T189（2026-12-24）**：首輪 FAIL（2 個 P1、8 個 P2、6 個 P3），修正於 `8b519c2`。複審 PASS WITH WARNINGS（4 個 P2、1 個 P3，R16-017～021），沒有阻擋項；依複審意見，由撰寫者修正後自行核對，未再送第三輪審查。
- **T190（2026-12-24）**：專案負責人在對話中核准設計定案與 OD-09～OD-12，並同意開始實作。
- **T191（2026-12-24）**：`backend/src` 與 `c364dec` 無差異（`git diff --quiet` exit 0）時產生基準一次，534 組，檔案 SHA-256 `bf71302a1fb5b442aa454ca618078aec9bec9cf9c00fa854bbc965a1c9605435`。它是系統自身輸出的回歸快照，不是正確性證明。
  - 拒絕執行的驗證（隔離 clone）：`hbof` 由別處匯入、未暫存變更、已暫存變更、已提交變更、未追蹤檔案、基準檔已存在，六種情形皆 exit 1，且既有檔案內容不變；乾淨狀態 exit 0，產出與正式檔雜湊相同。正式工作區第二次執行也 exit 1。
  - **操作失誤**：第一次驗證時 clone 失敗而腳本沒有中止，後續命令落在正式工作區：曾在本機建立測試提交 `243673d`（只在 `rule_version.py` 加一行註解），隨即以 `git reset --hard HEAD~1` 還原，並刪除當時產生的基準檔。事後確認 HEAD 為 `c62c1f6`、`backend/src` 與 `c364dec` 無差異、沒有推送。該提交仍在本機 reflog。基準檔因此在正式工作區產生過兩次，留下的是第二次；兩次之間原始碼相同。
- **T192（2026-12-24）**：版本變更影響清單。素材 2.4.6 → 2.5.0 只有新增內容，既有章節未變。
  - 有斷言或字面量：`backend/tests/contract/test_contract_bazi_{chart,errors,settings}.py`、`backend/tests/reference/bazi_material_cases.py`、`backend/tests/unit/bazi/test_{rule_version,chart_meta,chart_invariants,public_interface,settings,codes}.py`；頁面 fixture 14 份；`frontend/tests/component/VersionSummary.spec.ts` 第 6、40、41 行（前端，留待 Phase 13）。
  - 只有註解或 docstring 引用素材版本：`backend/tests/reference/test_bazi_{fixture_provenance,material_cases}.py`；`backend/tests/unit/bazi/` 的 `_relation_expectations.py` 與 `test_{cong_evaluation,cong_evidence,dayun_sequence,geju_names,geju_zaqi,huaqi_evaluation,jiaoyun_dates,liunian_events,pillars,qiyun_conversion,relations,relations_tables,settings_domain,settings_effects,settings_tables,shensha_core,shensha_extended,shensha_settings,structure,tables_basic,yinbi_validation}.py`；`backend/tests/unit/calendar/test_ganzhi_offset.py`；`backend/src/hbof/bazi/domain/tables/shensha.py`。以上只改版本字串。
  - 前端只有註解引用（未改）：`BirthForm`、`BirthSummary`、`ChartView`、`DayMasterRoots`、`DayunTimeline`、`FiveElementDistribution`、`GejuPanel`、`LiunianViewer`、`PillarsTable`、`RelationsList`、`ShenshaList`、`TenGodCounts` 的 `.spec.ts`；`frontend/src/api/schema.gen.ts` 第 1492 行由 T206 重新產生。
- **T193（2026-12-24）**：`bazi_auxiliary_shouxing.csv` 288 組（種子 20261224），重跑結果逐位元組相同。產生時重抽：已過中氣 145、未到該月的節 118、距中氣 30 分鐘內 1、距節 30 分鐘內 2；晚子時不抽。比對後剔除 0 組。`zhongqi_1996_guyu_shouxing.csv` 1 筆（19:09:53Z，捨入為 19:10Z，無捨入歧義）。
  - 限制：身宮古法與過中氣後的命宮、身宮沒有開源套件可對照，只由手推法與素材例驗證。
- **T200 Red（2026-12-24）**：以只丟 `NotImplementedError` 的樁執行 T194～T199 相關檔案：363 failed、734 passed，沒有 import 或 collection 錯誤。原因：`AssertionError`／`assert` 205、`NotImplementedError` 157、`pytest.raises` 未拋出 1（真太陽時第二次查詢失敗不得被吞掉）。T198 全綠（8 passed），記為回歸。第一次執行時 T198 有 6 個 error，是測試寫錯基準案例名稱，修正後重跑才得上述數字。
  - 樁期間新列舉與型別已是定案內容，所以 `test_codes.py` 與部分匯出測試在樁階段已綠；加樁之前它們的 5 項（含 `test_site_openapi`）為紅。
  - 實作後才發現自己新寫的 `test_auxiliary_partial.py` 日柱不可判定一例漏設 `late_zi_day=no_advance`，輸入仍有日柱；已補設定，預期值未改。
- **T201～T204（2026-12-24）**：完成。14 份頁面 fixture 逐欄比對：新增 `auxiliary_pillars`、`true_solar_time_comparison`、兩項設定，`undetermined_fields` 與 `bazi_affected_fields` 只在尾端多出 `/auxiliary_pillars/…`；改值的只有 `bazi_rule_version`、`material_version`、`bazi_version_summary_code`。
  - `domain/errors.py` 的 `allowed_values` 白名單補上兩個新列舉（FR-040；tasks 未列此檔）。
  - 植入 6 種錯誤（中氣比較改為 `>`、接近門檻改為 `<`、等級 B 也算距離、五虎遁不取餘數、新項目不在清單最後、真太陽時兩側不隨設定對調），測試皆轉紅。
- **既有斷言修改（第十六輪，全部）**：
  | 檔案（`backend/tests/`） | 舊 → 新 | 依據 |
  |---|---|---|
  | `contract/test_contract_bazi_chart.py` | `material_version` `2.4.6` → `2.5.0` | FR-041 |
  | `contract/test_contract_bazi_errors.py` | `CHART_KEYS` 加 `true_solar_time_comparison`；`allowed_values` 15 → 17 | FR-073；FR-040 |
  | `contract/test_contract_bazi_partial.py` | `CHART_KEYS` 加 `true_solar_time_comparison` | FR-073 |
  | `contract/test_contract_bazi_settings.py` | `ALLOWED_VALUES` 加兩項固定設定 | FR-040 |
  | `contract/test_contract_bazi_content.py` | 掃描種類字典加兩組請求 | FR-070～FR-073 |
  | `integration/test_bazi_ui_fixtures_drift.py` | 頂層鍵加 `true_solar_time_comparison` | FR-073 |
  | `reference/bazi_material_cases.py` | `BAZI_MATERIAL_VERSION` `2.4.6` → `2.5.0` | FR-041 |
  | `reference/test_bazi_material_cases.py` | E1、E2、E3、E16、E17 與兩份 BF-29 清單尾端加新 pointer；項數 `[14, 19, 14, 25, 26, 18]` → `[15, 21, 16, 26, 28, 18]` | FR-005；data-model §2.26.9 |
  | `reference/test_fixture_provenance.py` | 可提交檔案除 `.gitkeep` 外，曾另允許 `bazi_round15_baseline.json`；T227a 移走檔案後已還原，與 `c62c1f6` 逐位元組相同 | IMPL-02；CODE16-003 |
  | `unit/bazi/test_boundary_flag_extensions.py` | 詞彙 38 → 41；M、D、H、L 與各聯集、修剪清單加新 pointer；E3 由 `J_M` 改用 `J_L_M` | FR-005；R-23 |
  | `unit/bazi/test_chart_assembly_guard.py` | 無年柱命盤的不可判定清單加 `/auxiliary_pillars/tai_xi`、`/auxiliary_pillars/palaces` | FR-073；data-model §2.25 |
  | `unit/bazi/test_chart_invariants.py` | 設定 15 → 17；版本 `1.0.0` → `1.1.0`、`2.4.6` → `2.5.0` | FR-040～FR-042 |
  | `unit/bazi/test_chart_meta.py` | 同上；預設設定與兩份規範 JSON 加兩鍵 | FR-040～FR-042 |
  | `unit/bazi/test_codes.py` | 列舉對照加 `AuxiliaryPillarRule`、`PalaceMonthChange`、`TaiYuanMethod` | FR-040；FR-070 |
  | `unit/bazi/test_public_interface.py` | `1.0.0` → `1.1.0`；設定 15 → 17 | FR-040；FR-042 |
  | `unit/bazi/test_rule_version.py` | 版本常數、規範 JSON 字面量、`GOLDEN_DEFAULT_DIGEST`、`FIXED_SETTINGS`（2 → 4 項）；golden table 新增胎元、胎息、命宮身宮三表，雜湊取自手推法 | FR-040～FR-042 |
  | `unit/bazi/test_settings.py` | 設定 15 → 17；預設值與無效值參數加兩項 | FR-040 |
- **待負責人知悉（2026-12-24）**：
  - R-24 指定基準 JSON 放在 `backend/tests/reference/fixtures/`，但 IMPL-02（2026-12-20）的裁定是該目錄不放 CSV 與 provenance 以外的檔案。目前依 T191 路徑放置，並只豁免這一個檔名。
  - `test_contract_bazi_content.py` 的用詞掃描會把十二長生的合法代碼 `shuai`（衰）當成旺衰判定。既有輸入剛好沒有這個代碼；本輪未放寬掃描，新增的兩組輸入改用不含 `shuai` 的日期。
- **T205 Green（2026-12-24）**：分四組平行執行 `uv run --no-sync pytest`（預設不含 perf、exhaustive），皆 exit 0：`tests/unit` 4907 passed、1 skipped（實作前即有）；`tests/reference`＋`tests/perf` 1565 passed、7 deselected；`tests/contract` 436 passed；`tests/integration` 348 passed。合計 7256 passed、1 skipped、7 deselected。`ruff check`、`ruff format --check`（259 檔）、`pyright`（0 errors）皆 exit 0。`git diff --exit-code -- src/hbof/calendar` exit 0。基準檔雜湊未變。
- **T206（2026-12-24）**：`gen:api` 重新產生 `schema.gen.ts`；匯出腳本新增八組合成輸入。`test_bazi_ui_fixtures_drift.py` 同步擴充。
- **T215 Red（2026-12-24）**：以樁元件執行。
  - 元件測試：844 項中 271 項失敗、573 項通過，失敗全部是 `AssertionError`。第一次執行有 13 項是取不到元素而丟出的 `Error`／`TypeError`，改成先斷言再取值後重跑，才得上述數字。
  - E2E（`--timeout=15000`）：66 項中 61 項失敗、5 項通過。沒有 import 或 collection 錯誤，但其中 56 項是操作新畫面上還不存在的控制項而逾時（`click` 25、`check` 25、`fill` 6），不是斷言失敗；其餘 5 項為斷言不符、等不到狀態或鍵盤到不了 `#birth-place`。
  - Red 之後修正的測試：`simplified.spec.ts` 的胎元、胎息預期值誤植為辛未、辛酉，依素材 §19.0 P1 改為丁未、乙卯；`Undetermined.spec.ts` 的從格與化氣路徑改在 `geju-evaluations-title` 尋找；`flows.spec.ts` 讀神煞依據前先展開進階資料；`TrueSolarComparison.spec.ts` 的替身只改型別寫法。
- **T216（2026-12-24）**：經度取自 GeoNames `TW.zip`（CC BY 4.0），取到小數二位；以 OpenStreetMap 的縣市政府建物位置核對（只核對，不寫入 OSM 數值）。最大差距 0.0393°（嘉義縣），全部 ≤0.05°。GeoNames 取的是縣市政府所在地的聚落：新北市取板橋、新竹縣取竹北、雲林縣取斗六、嘉義縣取太保、澎湖縣取馬公、金門縣取金城、連江縣取南竿。桃園市政府主建物在 OSM 沒有標名稱，改用同址的市政府工務局。
  | 縣市 | GeoNames 編號 | GeoNames 經度 | 採用 | OSM 經度 | 差 |
  |---|---|---|---|---|---|
  | 基隆市 | 1678228 | 121.74094 | 121.74 | 121.7444 | 0.0035 |
  | 台北市 | 1668341 | 121.52639 | 121.53 | 121.5645 | 0.0381 |
  | 新北市 | 1670029 | 121.46719 | 121.47 | 121.4654 | 0.0018 |
  | 桃園市 | 6696918 | 121.29696 | 121.30 | 121.3010 | 0.0040 |
  | 新竹市 | 1675151 | 120.96861 | 120.97 | 120.9690 | 0.0004 |
  | 新竹縣 | 1677112 | 121.00778 | 121.01 | 121.0137 | 0.0059 |
  | 苗栗縣 | 1671971 | 120.82367 | 120.82 | 120.8208 | 0.0029 |
  | 台中市 | 1668399 | 120.6839 | 120.68 | 120.6468 | 0.0371 |
  | 彰化縣 | 1679136 | 120.56276 | 120.56 | 120.5448 | 0.0180 |
  | 南投縣 | 1671566 | 120.66387 | 120.66 | 120.6901 | 0.0262 |
  | 雲林縣 | 1665196 | 120.54333 | 120.54 | 120.5265 | 0.0168 |
  | 嘉義市 | 1678836 | 120.44889 | 120.45 | 120.4536 | 0.0047 |
  | 嘉義縣 | 1668347 | 120.33222 | 120.33 | 120.2929 | 0.0393 |
  | 台南市 | 1668355 | 120.20507 | 120.21 | 120.1852 | 0.0199 |
  | 高雄市 | 1673820 | 120.31333 | 120.31 | 120.3119 | 0.0014 |
  | 屏東縣 | 1670481 | 120.48814 | 120.49 | 120.4885 | 0.0004 |
  | 宜蘭縣 | 1674199 | 121.753 | 121.75 | 121.7631 | 0.0101 |
  | 花蓮縣 | 1674504 | 121.60444 | 121.60 | 121.6193 | 0.0149 |
  | 台東縣 | 1668295 | 121.14457 | 121.14 | 121.1500 | 0.0054 |
  | 澎湖縣 | 1672228 | 119.58627 | 119.59 | 119.5665 | 0.0198 |
  | 金門縣 | 1678008 | 118.31712 | 118.32 | 118.3191 | 0.0020 |
  | 連江縣 | 7552914 | 119.93284 | 119.93 | 119.9520 | 0.0192 |
- **T216a～T220（2026-12-24）**：完成。`BirthForm` 拆出 `TimeFields`、`SearchCombobox`、`birthTime.ts`；大運與流年的選擇在 `luckSelection.ts`；從格與化氣判定、十神透藏狀態各自成為 `GejuEvaluations`、`TenGodStatusTable`，放在進階資料。
- **既有斷言修改（第十六輪前端，全部）**：
  | 檔案（`frontend/tests/`，另註明者除外） | 舊 → 新 | 依據 |
  |---|---|---|
  | `backend/tests/integration/test_bazi_ui_fixtures_drift.py` | 「匯出輸入為素材或合成案例」的參數排除本輪八組，改由新測試以字面輸入核對 | SC-015；R-18 |
  | `component/AdvancedSettings.spec.ts` | 容器 `details.adv-settings` → `.adv-settings`；固定設定 2 → 4 項、採用設定 15 → 17 項 | FR-056；FR-040 |
  | `component/BirthForm.spec.ts` | 時間精度單選＋子時早晚單選 → 「不確定幾點」＋14 項時辰選單（送出值不變）；時區空白的錯誤改在出生地欄；重複時刻的選項在改動出生資料後消失；設定改動由 `settings-change` 事件改為 `applySettings` | FR-056；FR-057；FR-063；R-27 |
  | `component/BirthSummary.spec.ts` | 標題「出生資料摘要」→「基本資料」；未開啟校正時「不採用真太陽時」→ 不出現 | FR-074；FR-073 |
  | `component/BoundaryNotices.spec.ts` | 受影響欄位 11 → 12、23 → 25 項；pointer 38 → 41 | FR-005 |
  | `component/CandidateCharts.spec.ts` | 共用說明改寫；單選群組 `dayun-steps` → `dayun-choice`；大運步數共用（8／10）→ 各列 10 步、各自選擇；禁用標記清單移除 `details`，另斷言命盤本身不在收合區；版本摘要在收合的共用進階資料 | FR-062；FR-074；R-25 |
  | `component/ChartView.spec.ts` | 只新增斷言（區塊次序、收合、兩個新元件的 props） | FR-074 |
  | `component/DayunTimeline.spec.ts` | 預設 8 步、切換 10 步 → 恆列 10 步、12 個大運選項；`dayunStepsShown` 移除 | FR-062；FR-074 |
  | `component/LiunianViewer.spec.ts` | 掛載整張命盤，選「全部」後再驗原有年份 | FR-062；R-25 |
  | `component/ErrorPanel.spec.ts` | 補救文字「進階設定」→「專業設定」；時區缺漏的補救改寫 | FR-056 |
  | `component/GejuPanel.spec.ts`、`PartialNotice.spec.ts` | 從格與化氣的斷言改在 `geju-evaluations-title`；`PartialNotice` 另加十神透藏狀態 | FR-074 |
  | `component/PillarsTable.spec.ts` | 原斷言不變，新增神煞列與大運、流年欄 | FR-074 |
  | `component/SettingsSwitch.spec.ts`、`YearBoundaryNote.spec.ts` | 年界說明由獨立區塊（四柱之後，標題「年界說明」）→ 基本資料內（四柱之前）；換年先選「全部」 | FR-074；FR-061 |
  | `component/TenGodCounts.spec.ts` | 欄位去掉「狀態」，狀態移到 `TenGodStatusTable`；食神、偏財計數 0：「藏而不透」→「沒有出現」 | FR-058；FR-074 |
  | `component/Undetermined.spec.ts` | 原因 8 → 9；四柱表加神煞列；大運、流年欄與神煞列的「—」不算漏寫；不再切換 10 步 | FR-073；FR-074 |
  | `component/VersionSummary.spec.ts` | `2.4.6` → `2.5.0`、`1.0.0` → `1.1.0`；設定 15 → 17；版本摘要代碼 `103efb90…` → `fccb5bce…`（fixture） | FR-040～FR-042 |
  | `component/labels.spec.ts` | pointer 38 → 41 | FR-005 |
  | `component/stores.spec.ts` | 大運步數 → 大運選擇；`switchSettings` → `applySettings` | FR-062；R-25；R-27 |
  | `requirements-map.ts`、`component/requirements-map.spec.ts` | 「大運 8／10 切換」→「大運 10 步與選擇」，新增本輪項目 | SC-015 |
  | `e2e/flows.spec.ts` | 8／10 步切換 → 10 步與選擇；子時未指明的錯誤標示由子時欄 → 時辰選單；候選命盤的大運各自選擇；進階資料先展開再驗 | FR-056；FR-062；FR-074 |
  | `e2e/a11y.spec.ts` | 掃描改為收合與展開各一次；鍵盤流程改填出生地、改選大運與 2010 年 | FR-056；FR-062；FR-067 |
  | `e2e/responsive.spec.ts`、`content-scan.spec.ts`、`privacy.spec.ts` | 不再切換 10 步；溢出與字串掃描含展開後；區塊清單依新次序；隱私另驗地名不送出 | FR-068；FR-069；FR-074 |
- **待負責人知悉（第十六輪前端，2026-12-24）**：
  - ui-simplified-page §3 說候選命盤各有一整份區塊，ui-partial-candidates §5 說版本摘要由兩張共用、只出現一次。目前做法：每張各有「進階資料」，共用的版本摘要與歷史時區說明另收在「進階資料（兩張命盤共用）」。
  - data-model §2.28 說經度按送出才生效。目前做法：已送出過經度時沿用該值；沒有送出過而使用者直接開啟校正時，採用表單上的經度，否則一定出錯。
  - 出生地與時區的搜尋框按 Enter 時，只有一筆符合才採用；原本會採用清單第一筆，容易選錯縣市。
- **T221 Green（2026-12-24）**：`typecheck`、`lint`、`format:check`、`build` 皆 exit 0；`test` 34 檔 844 passed；`test:e2e` 66 passed；`gen:api` 後 `schema.gen.ts` 雜湊不變。後端漂移、回歸基準與 fixture 出處測試 175 passed；`ruff check`、`ruff format --check`、`pyright` 皆 exit 0；`backend/src` 沒有變更。
- **T221a Red（2026-12-24）**：先改測試，元件未動。
  - 元件測試（`BoundaryNotices`、`BirthSummary`、`CandidateCharts`、`TrueSolarComparison` 四檔）exit 1：89 項中 13 項失敗、76 項通過，失敗全部是 `AssertionError`（沒有 `<details>`；時刻帶秒、`T` 或偏移）。
  - E2E（`-g "完整命盤"`，用改動前的建置）exit 1：5 項中 3 項失敗、2 項通過，失敗都是旗標下找不到收合區內的受影響欄位。
  - Red 之後修正的測試：`BoundaryNotices.spec.ts` 輔助函式的參數型別；`BirthSummary.spec.ts` 一個測試標題的變數寫法。斷言不變。
- **T221a 實作（2026-12-24）**：`BoundaryNotices` 的欄位清單收進 `<details>`；標題後以 `.sr-only` 接旗標名稱，候選命盤另接「交接前」「交接後」。`BirthSummary` 改用既有的 `localDateTime`（只截取字串）；國曆時刻加上既有的 `fact-instant`（不換行），否則 1280 px 會在日期中間斷行。
- **T221a 既有斷言修改（全部）**：
  | 檔案（`frontend/tests/`） | 舊 → 新 | 依據 |
  |---|---|---|
  | `component/BoundaryNotices.spec.ts` | 受影響欄位在旗標內讀取 → 在該旗標的 `<details>` 內讀取；清單預期值不變。新增三項：預設收合且名稱與說明在外、兩個旗標的標題分得出來、沒有欄位時不渲染 | FR-061；FR-074 |
  | `component/CandidateCharts.spec.ts` | 同上，改在 `<details>` 內讀取，預期值不變；新增兩張的標題以「交接前」「交接後」區分 | FR-061；FR-067 |
  | `component/BirthSummary.spec.ts` | 含 `1990-05-15 10:30:00+08:00`、不含 `1990-05-15T10:30:00+08:00` → 國曆時刻整欄等於 `1990-05-15 10:30 UTC+08:00`；含 `1990-05-15T10:39:48` → 真太陽時以 `1990-05-15 10:39・` 開頭（測試標題同步改寫）。新增三項：06:59:59 寫 06:59 且為卯時、07:00:00 寫 07:00 且為辰時、夏令時間註記不變 | FR-058 |
  | `component/TrueSolarComparison.spec.ts` | 基本資料含 `1988-04-25T06:34:44` → 真太陽時以 `1988-04-25 06:34` 開頭，後面沒有秒 | FR-058 |
  | `e2e/a11y.spec.ts`、`e2e/responsive.spec.ts`、`e2e/support.ts` | 沒有改既有斷言；「完整命盤」新增：受影響欄位起初收合，掃描與溢出檢查完時已展開 | FR-067；FR-068；FR-074 |
- **T221a Green（2026-12-24）**：`typecheck`、`lint`、`format:check`、`build` 皆 exit 0；`test` exit 0，34 檔 850 passed；`test:e2e` exit 0，66 passed。
- **T222（2026-12-24）**：`pytest tests/perf -m perf` 5 passed（500.79 秒），冷、熱快取 p95 皆 < 1 秒。另量帶 `TRUE_SOLAR_TIME_SENSITIVE` 的請求（合成輸入，種子 20261224，1,124 次中取帶旗標的 1,000 筆；全新服務、放寬限流，與既有效能測試相同）：冷 p50 34.6 ms、p95 431.4 ms、最大 908.3 ms；熱 p50 34.4 ms、p95 68.2 ms、最大 209.2 ms。第一次量測因腳本沒有放寬限流而收到 429，未取得數據，改正後重跑。
- **T223（2026-12-24）**：`-m exhaustive` 兩項分開平行執行，皆 exit 0：518,400 盤（282.97 秒）、43,200 種三柱（193.50 秒），預期值未改。
- **T224（2026-12-24）**：主 session 以建置後的頁面與真實後端，用 Playwright 操作 quickstart §5.5 全部七項，結果都符合：四組欄位；「臺中」「台中縣」找到台中市；P1 四柱與四項輔助干支；民國 77 年提示按下才改；06:58 出現對照，切換只送出一次請求，再改年界仍維持太陽時間；1990-02-11 00:05 不出現對照，進階資料寫「四柱不變」；1996-04-20 寅時並列穀雨前後結果；360 px 全部展開後沒有整頁水平捲動；請求沒有地名，網址、localStorage、Cookie、IndexedDB 沒有輸入資料，`sessionStorage` 只有 `vue-router:scroll`（空物件），重新整理後清空；主控台沒有錯誤。
- **T227 首輪（2026-12-24）**：code 與 qa 兩份獨立審查皆 PASS WITH WARNINGS（code：P2 4、P3 3；qa：P2 3、P3 5），沒有阻擋項。專案負責人指示「審查完就直接修，修完再複審」。
- **T227a（2026-12-24）**：
  - CODE16-001／QA16-001：移除 `applySettings` 的表單經度補值，設定變更只沿用上次送出的出生資料；表單已有經度時改提示按「排出八字」。取代前述「待負責人知悉」的經度做法。
  - CODE16-002：對照區塊的可及名稱隨夏令時間改用「扣掉夏令時間後的時間」。CODE16-003：基準檔原檔移到 `backend/tests/integration/baselines/`（SHA-256 不變、未重產），001 的測試還原。CODE16-004：`TenGodCounts.spec.ts` 恢復逐列完全相符；同類放寬另查到 `CandidateCharts.spec.ts` 一處（`Set` 取代清單），一併恢復。
  - CODE16-005：用詞掃描只在 `growth_stage` 接受 `shuai`，並新增含該代碼的輸入。取代前述「待負責人知悉」的用詞掃描一項。CODE16-006：合約補上共用進階資料的說明。CODE16-007：534 組另驗真實 `is_partial`。
  - QA16-002：再選同一地點會重新帶入；離開欄位的自動選定只補空白欄位，也不配上別的時區的經度。QA16-003：元件與 E2E 測試各證明切換時保留其他設定。QA16-004：多筆符合時提示筆數。QA16-005：重複時刻的選擇保留到日期、時間、出生地或時區改動。QA16-006：切換後焦點移到新按鈕，民國年改填後回到年份欄。QA16-007：改寫「接近時辰交界」說明。QA16-008：0 分鐘用專屬句子；接受全形數字；農曆的民國年提示不在規格內，未做。
  - 既有斷言修改：`SettingsSwitch.spec.ts` 切換時的 `longitude` `121.5` → `null`（data-model §2.28）；`BoundaryNotices.spec.ts` 說明文字改為新文案並由包含改為完全相符（QA16-007）；`TenGodCounts.spec.ts`、`CandidateCharts.spec.ts` 只收緊。
  - Green：後端 `tests/unit` 4907 passed、1 skipped，`tests/reference` 1565 passed，`tests/contract` 446 passed，`tests/integration` 383 passed，`ruff`、`pyright` exit 0；前端 `typecheck`、`lint`、`format:check`、`build` exit 0，`test` 885 passed，`test:e2e` 69 passed。
- **T227 複審（2026-12-24）**：code 與 qa 皆 PASS WITH WARNINGS，沒有阻擋項。CODE16-001～007 全部關閉；QA16-001～005、008 關閉，006、007 部分關閉；新增 CODE16-008、009 與 QA16-009～012，合併為四件。
- **T227b（2026-12-24）**：
  - CODE16-008／QA16-012：離開欄位時自動選定的若是另一個地點，整組帶入時區與經度；同一個地點才保留手動修改。T227a 的「不配上別的時區的經度」隨之移除。
  - CODE16-009／QA16-011：送出後改過出生資料，就不再採用舊資料重送得到的重複時刻選項，直到下次按「排出八字」。
  - QA16-009：後端回報已換算太陽時間時，「接近時辰交界」改用專屬說明，不再說出生時間確定就不用理會。
  - QA16-010：焦點原在命盤區而因重建遺失時，移回命盤區；`preventScroll` 由 E2E 覆蓋。
  - 既有斷言修改：`PlacePicker.spec.ts` 兩例（119°E 後輸入「高雄」、手動紐約時區後輸入「台中」）由保留手動值改為帶入新地點（FR-056）。
  - Green：前端 `typecheck`、`lint`、`format:check`、`build` exit 0，`test` 894 passed，`test:e2e` 71 passed。後端未變更。
- **T227 最終確認（2026-12-24）**：code 與 qa 對 T227b 皆 PASS WITH WARNINGS，並明確表示沒有事項應阻擋合併；CODE16-008、009 與 QA16-006、007、009～012 全部關閉。新增 P3：CODE16-010（同 QA16-014）、CODE16-011、QA16-013。
- **T227c（2026-12-24）**：三項 P3 修正完成，由主 session 審查差異並重跑檢查，未再送第四輪獨立審查。沒有修改既有斷言。前端 `typecheck`、`lint`、`format:check`、`build` exit 0，`test` 897 passed，`test:e2e` 72 passed；`gen:api` 後沒有差異；`backend/src` 與 `bc2efe4` 相同。

- **本機啟動腳本（2026-12-25，專案負責人要求）**：`run-dev.mjs` 遇 port 被占用時往下找，並以 `HBOF_DEV_BACKEND_ORIGIN` 告知前端 proxy（`40f3709`）。不改規格行為。

---

# 第十七輪任務（2026-12-25）

依據 plan v1.3.0「第十七輪增補」、research R-29～R-31、[contracts/ui-easy-input.md](./contracts/ui-easy-input.md)。格式、Red 認定、改寫既有測試的規則與 🔒⛔ 規則沿用第十六輪。後端程式與契約 `MUST NOT` 變更。

## Phase 15：設計定案關卡（第十七輪）

- [x] T229 以 `sdd-review` 的 spec 角色獨立審查第十七輪的文件，報告寫入 `reviews/<YYYYMMDD>-round17-spec-review.md`。審查員不得是撰寫者。〔憲法「審查關卡」〕
- [x] T230 依 T229 修正並由同一角色複審，直到沒有阻擋項。
- [x] T231 🔒 專案負責人核准設計定案，連同 plan OD-13～OD-15。（2026-12-25 核准）⛔ 未核准不得開始 Phase 16。

## Phase 16：US9 - 好輸入的表單與對照選項（Priority: P9）

**Goal**: 不懂命理的人能直接打字填完，看得懂的才需要選。
**Independent Test**: T232～T238 全綠。

### 測試（先寫，先看到 Red）

- [x] T232 [P] [US9] 新增 `backend/tests/integration/test_bazi_option_relevance.py`：年界逐年檢查國曆 3-1、12-31 與農曆二月初一、十月最後一日；晚子時以 001 的解析結果檢查所有時區的夏令時間偏移，再以偏移最大與最小的時區及台北，在 03:00、21:59 及寅時、戌時實際排盤；界限讀自 `contracts/option-relevance.json`；另含範圍外必有差異的反例（台北 1975-07-10 00:30、國曆 2-12）。這是既有後端行為的驗證，預期直接通過；以改壞範圍常數確認測試會失敗。〔FR-077；SC-026〕
- [x] T233 [P] [US9] 新增 `frontend/tests/component/birthDate.spec.ts`、`birthTime.spec.ts`：合約 §2、§3 的每一列與每一條規則，含全形、邊界、12 時與 0 時；§3 操作次序表逐列測試，並以真實逐鍵輸入檢查選下午後的 `0100`～`0959` 全部維持下午；6、7 碼延後顯示。〔FR-076；SC-025〕
- [x] T234 [P] [US9] 新增 `optionRelevance.spec.ts`：界限讀自 `contracts/option-relevance.json`，檢查兩側；另含表單與已送出資料不同、太陽時間、時辰、農曆、已改離預設。〔FR-077；SC-026〕
- [x] T235 [P] [US9] 改寫 `BirthForm.spec.ts`、`SettingsSwitch.spec.ts`、`ErrorPanel.spec.ts`：讀取結果與送出值相同；延後朗讀；重複時刻以讀出的值判斷是否改過；欄位次序；錯誤文案與焦點。〔FR-056、FR-057、FR-076〕
- [x] T236 [P] [US9] 改寫 `PlacePicker.spec.ts`、`places.spec.ts`：縣市優先、城市搜尋、台北不重複；22 縣市與別名加入城市後仍唯一命中；「台灣」「Taipei」列出 22 縣市、「馬祖」；城市只認完整名稱；再選同一縣市的兩種情形；城市的經度為空；找不到的文案。〔FR-056；SC-024〕
- [x] T237 [P] [US9] 以 `ComparisonOptions.spec.ts`、`ExpertSettings.spec.ts` 取代 `AdvancedSettings.spec.ts`：四題、不用選、條件顯示、改動項數、一次改回預設只送出一次請求、經度欄的顯示條件；§6.1 太陽時間的四種送出情形、取消等待、Enter 與直接按「排出八字」都只送一次；16 項設定與真太陽時都找得到、預設值與後端一致（原斷言保留）。〔FR-077；US7 #9〕
- [x] T237a [P] [US9] 改寫 `stores.spec.ts`：`applySettings` 併入經度；從對照選項選太陽時間而出生資料與上次送出的不同時，不送出、不混用兩地資料（其他設定與命盤上方的「改用太陽時間」照常以上次資料重送）；等待期間改其他設定仍以「不換」送出。〔FR-063、FR-077〕
- [x] T238 [P] [US9] 改寫 E2E `simplified`、`flows`、`a11y`、`responsive`、`privacy`、`content-scan`：US9 #4、#5、#8～#10；收合與兩層展開各掃描；城市名不送出；禁用字串含新文案。〔SC-016～SC-021、SC-024、SC-025〕

### 實作

- [x] T239 [US9] 實作 `birthDate.ts`、`birthTime.ts`、`optionRelevance.ts`。
- [x] T240 [US9] 改寫 `TimeFields.vue`、`PlacePicker.vue`、`BirthForm.vue`。
- [x] T241 [US9] 新增 `ComparisonOptions.vue`、`ExpertSettings.vue`，移除 `AdvancedSettings.vue`；更新 `stores/chart.ts`（併入經度、等待經度）、`BaziPage.vue`（錯誤欄位加入 `place`）、 `labels/errors.ts`、`labels/codes.ts` 與 `requirements-map.ts`。
- [x] T242 執行全部前端檢查與 `gen:api` 比對，記錄 Red／Green 與既有斷言的修改。

## Phase 17：驗證與合併關卡（第十七輪）

- [x] T243 依 quickstart §5.6 以真實後端走查；重跑後端四層測試；更新 `verification-report.md`（SC-015～SC-021、SC-024～SC-026）。
- [x] T244 以 `sdd-review` 的 code、qa 角色獨立審查；修正後複審，直到沒有阻擋項。
- [ ] T245 🔒 專案負責人以 NVDA 確認（含 T225 的項目）：讀取結果的朗讀、時辰選單與選填的幾點幾分、四題與流派細項、出生地清單。〔SC-017〕
- [x] T246 🔒 專案負責人核准合併第十六、十七輪（含 T228）。⛔ 未核准不得合併到 `main`。（2026-12-25 核准，原話：「時辰可以了 這部分可以合併了」。T225、T245 的 NVDA 確認沒有做，留待日後。）

### 出生時間改為選單（專案負責人 2026-12-25 要求）

- [x] T247 [US9] 更新 `spec.md`（Clarifications、US4 #5、US9 #8、FR-056、FR-076、FR-077、SC-025）、`contracts/ui-easy-input.md` §3、§4、§6、`quickstart.md`、`data-model.md`、`research.md` R-29。〔FR-056、FR-076〕
- [x] T248 [US9] 先寫測試並看到 Red：改寫 `birthTime.spec.ts`（14 個選項、24 個整點的對應、幾點幾分、錯誤），更新 `BirthForm.spec.ts`、`ComparisonOptions.spec.ts`、`ExpertSettings.spec.ts` 與 E2E。〔FR-076；SC-017、SC-018、SC-025〕
- [x] T249 [US9] 改寫 `birthTime.ts`、`TimeFields.vue`、`BirthForm.vue`、`ComparisonOptions.vue`，刪除時間的文字解析與上午／下午；「只知時辰」沒有其他說明時移到進階資料。〔FR-056、FR-061、FR-076、FR-077〕
- [x] T250 執行全部前端檢查與 E2E，記錄 Red／Green 與既有斷言的修改。
- [x] T251 以 `sdd-review` 的 code、qa 角色獨立審查 T247～T250；修正後複審，直到沒有阻擋項。

依賴：T229 → T230 → T231 → T232～T238 → T239 → T240、T241 → T242 → T243 → T244 → T247 → T248 → T249 → T250 → T251 → T245、T246。

## 第十七輪需求追溯

| 需求 | 任務 |
|---|---|
| FR-056、FR-057（改寫） | T235、T236、T240、T247～T249 |
| FR-073（改寫） | T236、T237、T241 |
| FR-063（改寫） | T237、T237a、T241 |
| FR-076 | T233、T235、T239、T240、T247～T249 |
| FR-077 | T232、T234、T237、T237a、T239、T241 |
| SC-016～SC-021 | T238、T242、T245、T248、T250 |
| SC-024（改寫） | T236、T238 |
| SC-025 | T233、T235、T238、T248 |
| SC-026 | T232、T234 |
| OD-13～OD-15 | T231 |
| US9 #1、#2 | T235、T236、T238 |
| US9 #4、#8 | T233、T235、T238、T248 |
| US9 #5 | T236、T238 |
| US9 #9、#10 | T234、T237、T238 |

## 第十七輪紀錄（實作時填寫；不得捏造）

- **T232（2026-12-25）**：既有後端行為的驗證，8 passed，直接通過。暫時改壞 `option-relevance.json` 的界限再還原（逐位元組相同），測試都會失敗：國曆起月 3→2，1 failed；農曆迄月 10→12，1 failed；`clock_from` 03:00→00:30，2 failed；`clock_to` 21:59→23:30，2 failed。
  - 年初的邊界在 01:00 檢查，不用 00:00：台北 1952-03-01 的 00:00～01:00 因夏令時間不存在。
- **T233～T237a Red（2026-12-25）**：以不做事的樁執行全部元件測試，1181 項中 437 項失敗、744 項通過，失敗全部是 `AssertionError`，沒有 import 或 collection 錯誤。在此之前，`BirthForm.spec.ts` 有 1 項是找不到標籤而丟出的 `Error`，已改成先斷言再取值。
- **T238 Red（2026-12-25）**：以改版前的 `dist`、每項 8 秒逾時執行，84 項中 82 項失敗、2 項通過。其中 77 項是等不到新欄位而逾時（`fill`），不是斷言失敗；其餘 5 項為斷言不符或等不到狀態。
- **Red 之後修正的測試**：
  - `labels.spec.ts` 的兩項時區錯誤欄位，實作後才發現要改（見下表）。
  - `ComparisonOptions.spec.ts`：「改選不換」先把焦點移到單選，與瀏覽器相同；另拆出「填好經度後直接改選不換」。新增「請填經度」會消失一項，先看到失敗才修正 `BirthForm.vue`。
  - `stores.spec.ts`：出生資料改為逐欄列出，只改寫法。
  - E2E 第一次 Green 執行為 80 passed、4 failed，原因都在測試：兩項以 `getByRole('status')` 取命盤宣告，表單新增朗讀區後不唯一，改以命盤區為範圍；一項的版本摘要名稱應為「羊刃取法（神煞標籤）」；一項斷言送出失敗後焦點在生日欄，合約沒有規定，已移除（本輪新寫的斷言）。
- **T239～T241（2026-12-25）**：完成。tasks 未列的新檔：`DateFields.vue`、`FieldReading.vue`、`OptionQuestion.vue`、`halfWidth.ts`、`longitude.ts`、`schoolSettings.ts`、`useTypingPause.ts`、`useFocusedSetting.ts`。`optionRelevance.ts` 的界限是抄寫的，因為部署時只有 `frontend/`；測試檢查它與 `option-relevance.json` 相同。
- **T242 Green（2026-12-25）**：`typecheck`、`lint`、`format:check`、`build` 皆 exit 0；元件測試 38 檔 1183 passed；E2E 84 passed；`gen:api` 重跑後 `schema.gen.ts` 雜湊不變；T232 重跑 8 passed，`ruff` 通過。後端程式碼、API 契約與相依套件沒有變更。
  - E2E 以暫時的設定檔在 8100、4273 埠執行，因為設定檔固定的 8000、4173 正由負責人使用。與正式設定只差埠號、代理目標與 `uv run --no-sync`；執行後已刪除。
- **既有斷言修改（第十七輪，全部）**：填寫步驟改為新欄位的不逐項列出（`fillBirth`、`fillBirthForm`；FR-056、FR-076）。
  | 檔案（`frontend/tests/`） | 舊 → 新 | 依據 |
  |---|---|---|
  | `component/BirthForm.spec.ts` | 時區選單的搜尋、鍵盤、完整文字與部分文字 → 出生地欄的同一組檢查（台北改用東京）；沒有獨立時區欄 | FR-056；合約 §5 |
  | 同上 | 年、月、日三欄的標籤與錯誤 → `#birth-date`；日期錯誤文字改為「請填寫生日，例如 19880425 或 77/4/25。」 | FR-076；合約 §2 |
  | 同上 | 民國年提示與「改成」按鈕（含農曆不提示、按後焦點）→ 欄位下方直接顯示換算結果，國曆、農曆相同；送出值與顯示相同。190、1900 仍不當民國年，0 年由 `birthDate.spec.ts` 檢查 | FR-076；US9 #4 |
  | 同上 | 真太陽時開關與必填經度 → 第一題單選與「請填經度。」；神煞集合改單選、童子煞改下拉選單 | FR-077；合約 §6.1、§6.3 |
  | 同上 | 專業設定的標題與 19 個控制項次序 → 新標題與「四組、送出、對照選項、隱私」次序；設定本身由 `ComparisonOptions`、`ExpertSettings` 檢查 | FR-077；合約 §1、§6 |
  | 同上 | 時辰選單文字改為時間在前 | FR-076；合約 §3 |
  | 同上 | 錯誤展開與焦點：時區 → 留在出生地欄、不展開；年界 → 單選；八字設定另展開流派細項 | FR-077；合約 §6.4 |
  | 同上 | 出生地錯誤文字 → 「請選擇出生地。」 | FR-056；合約 §5 |
  | `component/PlacePicker.spec.ts` | 摘要的時區與經度 → 「時差已自動處理」；時區與經度改由送出值與經度欄檢查。只針對「另外手改時區」的三項移除，該欄已不存在 | FR-056；合約 §5 |
  | 同上 | 找不到地點的文字；按鈕移除；例子由東京改大阪；「有 n 個符合的縣市」→「地點」；「市」9 → 12（加三個外國城市） | FR-056；US9 #5 |
  | 同上 | GeoNames 出處由經度欄移到對照選項最下方 | 合約 §6.1 |
  | `component/AdvancedSettings.spec.ts` | 由 `ComparisonOptions.spec.ts`、`ExpertSettings.spec.ts` 取代：設定齊全、預設與後端一致、只改一項、固定設定不提供、標籤與鍵盤的斷言保留；名稱與選項文字改為白話；童子煞改下拉選單 | FR-077；合約 §6.3 |
  | `component/SettingsSwitch.spec.ts` | 選太陽時間：「只用上次送出的經度」→ 出生資料相同時併入表單的經度 | FR-063、FR-077；合約 §6.1 |
  | 同上 | 改過地點而沒送出時選太陽時間：送出後由錯誤指引 → 不送出，直接附註；送出後的斷言不變。原本的錯誤指引改由 store 直接觸發，仍有檢查 | FR-063、FR-077 |
  | `component/ErrorPanel.spec.ts` | 三項補救文字：專業設定 → 對照選項；時區缺漏改為「請選擇出生地。」 | 合約 §6.4 |
  | `component/labels.spec.ts` | 兩項時區錯誤的欄位 `timezone` → `place` | FR-056；合約 §5 |
  | `component/TrueSolarComparison.spec.ts` | 「接近時辰交界」的末句；兩項年界測試的合成生日改為 1988-01-25 23:30，否則題目不顯示 | 合約 §6.2、§7 |
  | `requirements-map.ts` | 設定切換一列的說明與檔名 | FR-077 |
  | `e2e/flows.spec.ts` | 設定改以白話名稱選取；命盤宣告以命盤區為範圍；預期結果不變 | FR-077；合約 §4、§6.3 |
  | `e2e/a11y.spec.ts` | 對照選項改在送出按鈕之後，走訪由 Shift+Tab 改為 Tab；年界改單選；時間改為真的逐鍵輸入，不再有例外 | FR-076、FR-077；合約 §1 |
  | `e2e/content-scan.spec.ts` | 15 個選單 → 四題，加流派細項 9 個（列常用的）與 12 個（多列一些） | 合約 §6.3 |
  | `e2e/privacy.spec.ts` | 重新整理後檢查生日、時間、出生地三欄；經度欄先確認不存在，選太陽時間後確認是空的 | FR-076；合約 §6.1 |
  | `e2e/simplified.spec.ts` | US9 #4、#5 依新的驗收情境改寫；出生地摘要與錯誤文字；時區欄與經度欄由「看不到」改為「不存在」；QA16-001 改為不送出並附註；年界測試的生日改為一月 | FR-056、FR-063、FR-076、FR-077 |
- **待負責人知悉（2026-12-25）**：
  - `CAL_TIMEZONE_INVALID` 的補救原為「請從時區清單重新選擇。」，頁面已沒有時區清單，已改為「請重新選擇出生地。」（主審檢查時修正，合約 §6.4 同步）。
  - 三碼而分鐘不成立、但再打一碼就成立的時間（例如 `183`），輸入中視為還沒打完，離開欄位才說讀不懂；合約 §3 沒有寫明。
  - 流派細項保留一行「農曆曆表固定採用東八區農曆曆表」，因為原斷言要求保留；合約 §6.3 沒有提到。
  - 等待經度時改選有代表經度的地點，不立即換算，附註改為按「排出八字」；合約 §6.1 沒有寫明。
- **T244 第一次 code 審查的修正（2026-12-25，已複審）**：CODE17-001～007 全部處理，報告見 `reviews/20261225-round17-code-review.md`。
  - Red：三個測試檔 200 項中 21 項失敗、179 項通過，失敗都是 `AssertionError`。新增而一開始就通過的有四項：`new_york` 搜尋、經度 180 與 −180，以及「重排失敗期間已填好經度，之後命盤回來」，用來防止修正時改壞。
  - Green：元件測試 38 檔 1204 passed；`typecheck`、`lint`、`format:check` 皆 exit 0。
  - 001 標出「預設」；002 切換視窗不換算；003 改經度後附註要按「排出八字」；004 超出 −180～180 視為無效，離開欄位就說明；005 沒有命盤時不承諾換算、不攔 Enter；006 重打全名保留手動改過的經度；007 城市搜尋不分空格與底線。合約 §5、§6.1 同步。
  - 沒有重建 `dist`，沒有執行 E2E。E2E 以設定值選取選項，沒有讀取選項文字，原始碼不必修改。
  - 既有斷言修改：`ComparisonOptions.spec.ts` 四題的選項文字，預設選項多了「預設」（FR-077；合約 §6.1）。操作步驟修改：`SettingsSwitch.spec.ts`「換成太陽時間也會重新排盤」由只觸發 `blur` 事件改為真的離開欄位，因為焦點仍在欄位時的 `blur` 就是切換視窗（FR-077；CODE17-002）；斷言不變。
- **T244 第一次 QA 審查的修正（2026-12-25，已複審）**：QA-001～007 與建議 S-5 已處理，報告見 `reviews/20261225-round17-qa-review.md`；其餘建議不處理。
  - QA-001、QA-004、QA-005：上一次修正已涵蓋，以新的建置照 QA 步驟重做，都符合。補上原本沒有的測試：`Ho Chi Minh`、經度 `abc`、改生日再改回來。
  - 元件測試 Red：第一批五個檔案 333 項中 12 項失敗（QA-003 六項、S-5 一項、QA-006 兩項、QA-007 三項）；QA-007 再加兩個選項後，`ExpertSettings.spec.ts` 44 項中 5 項失敗；清單按滑鼠一項另外失敗。都是 `AssertionError`。
  - E2E Red：QA-002 兩項、QA-007 一項、滑鼠點擊三項，修正前都失敗。QA-007 的測試檢查每個選項，另外找出 `late_zi_hour_stem_basis`、`qiyun_display`、`xueren_method` 也放不下。
  - QA-003 窮舉（暫時的測試，已刪除）：以 `0`、`1`、`2`、`3`、`6`、`9`、`:` 在五個字以內任意位置增刪，加上隨時改選，走遍所有狀態；另以兩個時間逐鍵輸入的所有組合檢查。同一份檢查在舊程式分別找到 31,560 與 27,072 次「變成另一半」，新程式都是 0。固定種子的隨機版本留在 `birthTime.spec.ts`。
  - 修正時發現並一併處理：(a) 清單只加 `tabindex="-1"` 會讓拖曳捲軸時清單收起，所以清單另外攔下 `mousedown`；(b) 離開欄位時出現的說明會讓版面下移，按下滑鼠點性別或下一題時點擊落空，出生地的「✓」說明與經度錯誤原本就有這個問題，改為放開滑鼠後才更新（`useAfterPress.ts`）。
  - 既有斷言修改：`ExpertSettings.spec.ts` 六個選項文字改為短名（SC-018；合約 §6.3）。
  - Green：元件測試 38 檔 1230 passed；`typecheck`、`lint`、`format:check`、`build` 皆 exit 0；以最後的原始碼重建 `dist` 後，E2E 90 passed（暫時的設定檔，8100、4273 埠，執行後已刪除）。
- **T244 第二次 code 審查的修正（2026-12-25，已複審）**：CODE17-008～010，報告見 `reviews/20261225-round17-code-review-2.md`。
  - 作法：移除 `useAfterPress.ts`，離開欄位的結果立刻生效（009），也不再有「滑鼠還按著」的狀態（010）。頁面層的 `usePressedControl.ts` 記下按下的控制項與位置；版面移動使點擊落在外層時，改點按下的那一個（008）。沒有採用預留高度，因為會移動版面的不只一行說明：年界題收成一行、經度說明在 360 px 折成兩行，也會讓點擊落空。
  - 另外發現並修正：換算進行中，整個表單會停用，所以從經度欄點「女」會落空。只改設定的重排期間，表單改為照常可用。
  - E2E Red：新增 `leave-by-click.spec.ts`，360 與 1280 px 各 11 項。以修正前的程式執行，22 項中 8 項失敗（008、009、010，以及年界題收起，兩種寬度各四項）；「填 139.7 後點「女」」加上延遲回應後，兩種寬度也都失敗。其餘 12 項修正前就通過，用來防止退步。
  - `simplified.spec.ts` 的「用滑鼠離開欄位」三項移到新檔，檢查更多；沒有放寬既有斷言。
  - Green：元件測試 38 檔 1230 passed；`typecheck`、`lint`、`format:check` 皆 exit 0；E2E 109 passed（建置在專案外的暫存資料夾，8100、4273 埠，暫時的設定檔已刪除）。沒有重建 `dist`，審查者正在使用。
- **T244 第三次審查的修正（2026-12-25，由主 session 核對，沒有再送獨立審查）**：CODE17-011、QA-011，報告見 `reviews/20261225-round17-code-review-3.md`、`20261225-round17-qa-review-3.md`。QA-010 不修正，已在合約 §1 寫明限制。
  - CODE17-011：換算還在進行，而且出生資料與經度都沒改時，經度欄再按 Enter 不送出表單。QA-011：單選鈕的點擊範圍蓋滿整個選項，含邊框。
  - Red：`ComparisonOptions.spec.ts` 新增一項，1 failed；`leave-by-click.spec.ts` 新增上緣與下緣兩項，360 與 1280 px 共 4 failed，都是整題收起而找不到選項。
  - Green：元件測試 38 檔 1231 passed；`typecheck`、`lint`、`format:check`、`build` 皆 exit 0；以最後的原始碼重建 `dist` 後，E2E 113 passed（8100、4273 埠，暫時的設定檔已刪除）。
- **T247～T250 出生時間改為一個時辰選單（2026-12-25）**：先做了「幾點」「幾分」兩個選單，專案負責人看過後要求簡化，改為本版；兩個選單的版本沒有提交。
  - Red（元件）：表單 1205 項中 224 failed，找不到新欄位或選項；其中一項是找不到標籤而丟出的 `Error`，其餘為 `AssertionError`。「只知時辰」的卡片 1213 項中 2 failed，皆為斷言失敗。
  - Red（E2E）：以兩個選單的版本執行相關的 17 項，每項 15 秒逾時，11 failed，其中 8 項是等不到新欄位而逾時。
  - Green：元件測試 38 檔 1213 passed；`typecheck`、`lint`、`format:check` 皆 exit 0；以最後的原始碼重建 `dist` 後，E2E 115 passed（8100、4273 埠，暫時的設定檔已刪除）。
  - 後端行為（合成輸入實測）：只有時辰而選太陽時間時回 200，不套用並附 `TRUE_SOLAR_TIME_NOT_APPLIED`；台北 1975-07-10 卯時（夏令時間）附 `HOUR_AMBIGUOUS_UNDER_DST`，時柱無法判定。
  - 修改的既有斷言：

    | 檔案 | 修改 | 依據 |
    |---|---|---|
    | `birthTime.spec.ts` | 全部改寫：14 個選項、24 個整點的對應、幾點幾分、錯誤位置 | FR-076、SC-025 |
    | `BirthForm.spec.ts` | 刪除「1830 自動選下午」「先選下午再打 0630」「14 個時辰選項」三項，由 `birthTime.spec.ts` 取代；刪除時間的 ✓ 文字、提示與延後朗讀（已沒有這些文字）；重複時刻改為「改時辰、改幾點幾分」；欄位名單與錯誤文字 | FR-056、FR-076 |
    | `ComparisonOptions`、`ExpertSettings`、`PlacePicker` | 選太陽時間之前先填幾點幾分；其餘斷言不變。`ComparisonOptions` 新增沒有幾點幾分的兩項 | FR-077 |
    | `ChartView.spec.ts` | 單獨的 `MINUTE_UNKNOWN` 改為在進階資料；新增與其他說明並存時仍直接顯示 | FR-061 |
    | E2E `simplified` | US9 #8 改寫；US9 #2 改用時辰，不展開對照選項 | US9 #2、#8 |
    | E2E `a11y`、`flows`、`privacy`、`responsive`、`content-scan`、`support.ts` | 輸入步驟與欄位 id；鍵盤流程改選巳時；「2575」改為掃描三種說明；四題的說明先填幾點幾分再掃描；`responsive` 新增選單寬度檢查 | FR-076、SC-017～SC-020 |
- **T251 首輪審查的修正（2026-12-25，複審 code 與 qa 皆 PASS）**：code 與 qa 皆 PASS WITH WARNINGS，報告見 `reviews/20261225-birth-time-menu-code-review.md`、`20261225-birth-time-menu-qa-review.md`。
  - CODE17-012、QA-012：幾點幾分只填一部分時不送出，展開對照選項、移動焦點並說明；改選時辰時一併清掉畫面上剩下的部分。〔FR-076〕
  - QA-013：只知時辰、因夏令時間沒有時柱時，部分判定說明加一句，指引填幾點幾分。〔FR-060〕
  - QA-014：排盤途中停用幾點幾分。QA-015：判斷「只知時辰」是否單獨出現時，一併計入八字層延伸的旗標。〔FR-061〕
  - CODE17-013：有幾點幾分時才要求經度。〔FR-077〕 CODE17-014：說明加「填好後按「排出八字」。」〔FR-076〕
  - CODE17-015：改正 `spec.md` 範圍說明與 FR-074、`plan.md` 第十七輪摘要、T245 的舊文字。
  - Red：四個元件測試檔 251 項中 8 failed，皆為斷言失敗。其中 CODE17-013 那項的測試步驟有誤（選了同一個時辰，等於沒有改選），改正後只還原該項修正再跑，仍在同一個斷言失敗。E2E 新增 3 項對修正前的 `dist` 執行，3 failed；「改選時辰清掉剩下的部分」另以拿掉該行的建置執行，在該斷言失敗。
  - Green：元件測試 38 檔 1220 passed；`typecheck`、`lint`、`format:check` 皆 exit 0；重建 `dist` 後 E2E 118 passed（8100、4273 埠，暫時的設定檔已刪除）。
  - 修改的既有斷言只有一項：`birthTime.spec.ts` 的幾點幾分說明文字（FR-076、CODE17-014）。其餘為新增。
- **T251 複審的最後兩項（2026-12-25，交由主 session 核對，沒有再送獨立審查）**：
  - QA-016、CODE17-016：用鍵盤把幾點幾分整欄清空後，「還沒填完」的錯誤就消失。審查建議用 `input` 事件，但實測 Chromium 在這個情形不發出 `input`，所以改看 `keyup`；還剩一部分時錯誤留著。〔FR-076〕
  - CODE17-017：E2E 不再假設第一格是上午／下午。改以欄位的值確認改到的格子：打 0630 後選上午得到 06:30；刪除前先按上鍵，18:30 變成 19:30，確認是「時」。
  - Red：`birthTime.spec.ts` 52 項中 1 failed；E2E 新增的清空一項對修正前的 `dist` 執行，1 failed，皆在錯誤應消失的斷言。改寫的兩項 E2E 對同一個 `dist` 通過，因為只改測試步驟。
  - Green：元件測試 38 檔 1221 passed；`typecheck`、`lint`、`format:check` 皆 exit 0；重建 `dist` 後 E2E 119 passed（8100、4273 埠，暫時的設定檔已刪除）。
  - 沒有改動既有的預期值；CODE17-017 只改兩項 E2E 的操作步驟，並各加一個格子的檢查。

## Phase 18：設計定案關卡（第十八輪）

- [x] T252 以 `sdd-review` 的 spec 角色獨立審查第十八輪的素材草稿、spec、plan、research、data-model、contracts、quickstart 與本節，報告寫入 `specs/002-bazi-chart/reviews/<YYYYMMDD>-round18-spec-review.md`。審查員不得是撰寫者。
- [x] T253 依 T252 修正文件並由同一角色複審，直到沒有阻擋項。
- [x] T254 🔒 專案負責人核定素材 2.6.0 的文字（OD-16）。核定後寫入 `專案素材/ba-zi-kai-fa-zi-liao-gui-ge-shu.md`，附錄 B 記錄裁決。⛔ 未核定不得修改素材。
- [x] T255 🔒 專案負責人核准設計定案，連同 OD-17～OD-19。⛔ 未核准不得開始 Phase 19。

## Phase 19：US10 後端 - 新內容（Priority: P10）

**Goal**: API 回傳生肖、星座、旺相休囚死、自坐、司令、小運；既有欄位不變。
**Independent Test**: T258～T264 全綠；不需要前端。

### 準備

- [x] T256 [P] 列出素材 2.5.0 → 2.6.0、規則 1.1.0 → 1.2.0、設定 17 → 20 項、`xiaoyun` 由 `not_shown` 改值、旗標詞彙 41 → 46 項影響的測試與 fixture，寫入「第十八輪紀錄」。已知含 `backend/tests/contract/test_contract_bazi_{content,errors,settings}.py`、`backend/tests/integration/test_bazi_ui_fixtures_drift.py`（`EXPECTED_SCENARIOS` 與兩份新 fixture 的手寫案例）、`backend/tests/unit/bazi/test_{chart_invariants,chart_meta,codes,public_interface,rule_version,settings,boundary_flag_extensions}.py`、`frontend/tests/component/ExpertSettings.spec.ts`、`DayunTimeline.spec.ts`（斷言不含「小運」）與 `frontend/tests/fixtures/`。不得順便改動其他預期值。〔FR-040～FR-042〕
- [x] T257 [P] 新增 `backend/tests/reference/tools/build_bazi_xiaoyun.py`，以 `lunar_python` 產生 `backend/tests/reference/fixtures/bazi_xiaoyun_lunar_python.csv`（≥200 組）與 provenance，並更新 `THIRD_PARTY_NOTICES.md`。
  - 工具不得 import `hbof`；固定種子；兩個性別、順逆行、跨癸亥與甲子都要有；排除晚子時；選例規則在比對前寫定，剔除數寫入 provenance。
  - 另以 `build_bazi_auxiliary_shouxing.py` 比照 1996 年的做法，加上 1988 年穀雨的交接時刻與 provenance（案例 Q7 用；`solar_terms.csv` 沒有這一筆）。修改工具會使它既有 fixture 的腳本雜湊過期，所以要重跑工具並更新 provenance；既有 CSV 內容不得改變。
  - 〔SC-027；R-35〕

### 測試（先寫，確認 Red）⚠️

先建立不做事的型別與欄位樁，Red 必須是斷言失敗，不得是 `ImportError`。

- [x] T258 [P] [US10] 撰寫 `backend/tests/unit/bazi/test_seasonal.py`：
  - 旺相休囚死 12 × 5、司令 12 個月的天干與日數：由素材 §2.3、§14.2 人工抄成字面量，不由程式推出；日數各合計 30；申月第一段為戊、己。
  - 司令界線：經過時間為累計日數減一秒、恰好、加一秒；滿 30 日與 31 日仍為最後一段；`elapsed_days` 向下取整。
  - 自坐：六十甲子 × 兩種土的長生，由素材 §9 人工抄成字面量；日柱的自坐等於日柱的長生。
  - 〔FR-080、FR-081；SC-027〕
- [x] T259 [P] [US10] 撰寫 `backend/tests/unit/bazi/test_xiaoyun.py`：醉醒子甲子時例；順、逆行各一；跨癸亥與甲子各一；虛歲由 1 起連續；1988-01-10 不列 1987 年；交運只知範圍時列到最晚一年，並找一個範圍跨西元年的合成案例；恰在元旦交運不列該年。〔FR-082；US10 #1、#2、#9〕
- [x] T260 [P] [US10] 撰寫 `backend/tests/reference/test_bazi_content_reference.py`，時刻取自 `solar_terms.csv`，前後各一分鐘（捨入模糊者用 `T_low`、`T_high` 外側）：
  - 立春 ≥10 年：生肖改變；早於、晚於正月初一各至少一例；兩種年界結果相同。
  - 12 個中氣：星座改變；同一月日在不同年份得到不同星座至少一例。
  - 12 個月的每一段司令界線（節時刻加整日數）；界線到下一個「節」之間已滿 30 日至少 3 例。
  - 素材案例 Q1～Q8，字面量；T257 的 ≥200 組小運 100% 一致。
  - 〔SC-027、SC-028；US10 #1～#4〕
- [x] T261 [P] [US10] 撰寫 `backend/tests/unit/bazi/test_content_partial.py`：等級 B、C、D、日期不唯一與候選命盤，逐格對照 spec Edge Cases 的表；兩個可能時的原因、`upstream_code`（等級 B 與 C、D 不同）與次序；新項目附加在 `undetermined_fields` 最後，既有項目與次序不變。〔FR-084；US10 #5～#8；SC-007〕
- [x] T262 [P] [US10] 擴充 `backend/tests/unit/bazi/test_boundary_flag_extensions.py`：詞彙 46 項與次序；E1～E21 依 data-model §2.26.9 的新項數；以字面量寫出。〔FR-005〕
- [x] T263 [P] [US10] 更新 `backend/scripts/export_bazi_round15_baseline.py` 的正規化：移除第十八輪的欄位、清單項目與三項新固定設定，並把 `xiaoyun` 還原為 `not_shown`。擴充 `backend/tests/integration/test_bazi_round15_baseline.py`：534 組雜湊相同；另以植入錯誤確認會失敗。⛔ 不得重產基準檔。〔SC-029；FR-084〕
- [x] T264 [P] [US10] 契約與中繼資料測試（檔案依 T256）：新 schema 與 `contracts/openapi.json` 相同；`1.2.0`、`2.6.0`；設定 20 項，`xiaoyun`（含 `not_shown`）與三項新固定設定的其他值回 `BAZI_UNKNOWN_RULE_SETTING`；禁止欄位掃描涵蓋新欄位。掃描規則只允許下列調整，其餘不得放寬，每一項都加植入錯誤，證明同一個字出現在別處仍會失敗：
  - `seasonal_states/states` 只放行 `wang`；`own_growth_stage` 只放行 `shuai`。
  - 規則代碼只加 `SEASONAL_STATES_MONTH_BRANCH`、`MONTH_COMMANDER_XU_LEWU` 兩個完整名稱。
  - 〔FR-040～FR-048〕
- [x] T265 確認 Red：執行 T258～T264，記錄失敗數與原因。T263 的既有欄位比對在實作前應為綠，記為回歸而非 Red。

### 實作

- [x] T266 [US10] 新增 `backend/src/hbof/bazi/domain/{seasonal,xiaoyun}.py` 與 `domain/tables/seasonal.py`，並在 `codes.py`、`models.py` 加型別；`__all__` 以 `contracts/python-interface.md` §1 為準，不新增匯出。自坐沿用 `tables/growth.py`；節氣時刻只讀 001 的結果；不用浮點數比較時間。〔FR-079～FR-082〕
- [x] T267 [US10] 在 `domain/chart.py` 組裝新欄位、不可判定項目與旗標依賴集合。〔FR-005、FR-084〕
- [x] T268 [US10] 更新 `domain/rule_version.py`、`domain/settings.py`、`api/schemas.py`，並依 T256 更新版本字串；重新匯出頁面 fixture，差異只能是新欄位、新項目、設定與版本；另加寅時穀雨、亥時換司令兩份 fixture。〔FR-040～FR-042〕
- [x] T269 後端 Green：`uv run pytest`（不含 perf、exhaustive）、`ruff check`、`ruff format --check`、型別檢查皆 exit 0；`backend/src/hbof/calendar/` 沒有變更。

**Checkpoint**：SC-027～SC-029 通過，才進入 Phase 20。

## Phase 20：US10 頁面 - 摘要卡與收合（Priority: P10）

**Goal**: 第一眼只有摘要卡與四柱，其餘自己點開。
**Independent Test**: T271～T274 全綠。

- [x] T270 執行 `corepack pnpm run gen:api`，更新 `frontend/src/api/schema.gen.ts`。
- [x] T271 [P] [US10] 先寫 `frontend/tests/component/ChartDigest.spec.ts`：恰五項（年份不在清單時三項）與順序；無法判定、兩個星座、童限、歸屬未定、年份不在範圍；只顯示一個生肖並寫「以立春換年」；年界改為農曆時生肖不變。〔FR-078、FR-079；US10 #3、#6、#8〕
- [x] T272 [P] [US10] 先寫元件測試：`MonthCommander.spec.ts`、`LuckYears.spec.ts`，並擴充 `PillarsTable.spec.ts`、`FiveElementDistribution.spec.ts`、`DayunTimeline.spec.ts`、`LiunianViewer.spec.ts`、`labels.spec.ts`。涵蓋 ui-content §3～§7 的每一句固定文字、恰十列、童限與小運欄、小運無法判定、自坐與「神煞自坐」用語；1988-01-10 出生選童限時預選 1988 年，1987 年仍可選；沒有第十一年時不寫該句；司令不到一天寫「不滿 1 天」。〔FR-080～FR-083；US10 #1、#7、#11〕
- [x] T273 [P] [US10] 先寫 `ChartView.spec.ts` 的次序與收合：ui-content §1 每一列的次序與初始狀態；全部展開與收起；部分判定、候選與會改變結果的提示不在任何 `<details>` 內；候選兩張的 id 不重複；標題列的「有兩種可能」與「部分無法判定」只在該區塊有未定內容時出現；大運與流年只在大運無法判定、目前大運歸屬未定時出現，只知時辰的一般命盤不出現；只改設定時維持開合，重新送出表單後全部收合；共用的進階資料不受「全部展開」影響。更新 `frontend/tests/requirements-map.ts`。〔FR-074；SC-015；US10 #8、#10〕
- [x] T274 [P] [US10] 先寫 E2E（`frontend/tests/e2e/`）：US10 #5～#8、#10、#11；選大運、點流年、全部展開都不發新請求；無障礙、內容掃描、360 與 1280 px 各在收合與全部展開兩種狀態執行。〔SC-016～SC-020、SC-030〕
- [x] T275 確認 Red 並記錄。既有測試因收合而需要的展開步驟在這裡一併加入；斷言不得放寬，逐處記錄。
- [x] T276 [US10] 新增 `ChartDigest.vue`、`ChartFold.vue`、`MonthCommander.vue`、`LuckYears.vue`，修改 `ChartSections.vue`、`PillarsTable.vue`、`DayunTimeline.vue`、`FiveElementDistribution.vue`、`BirthSummary.vue`、`ShenshaList.vue`；`stores/viewPrefs.ts` 加展開狀態，`labels/codes.ts` 加新名稱。沿用既有樣式；不加依賴。〔FR-074、FR-078～FR-083〕
- [x] T277 前端 Green：`typecheck`、`lint`、`format:check`、`build`、元件測試與 E2E 皆 exit 0；`gen:api` 重跑無差異。

## Phase 21：驗證與合併關卡（第十八輪）

- [x] T278 依 quickstart §5.7 以真實後端走查；重跑後端四層測試；更新 `verification-report.md`（SC-015～SC-021、SC-024、SC-027～SC-030）。
- [x] T279 以 `sdd-review` 的 code、qa 角色獨立審查；修正後複審，直到沒有阻擋項。
- [x] T280 🔒 專案負責人看過正式頁面並核准合併。⛔ 未核准不得合併到 `main`。

依賴：T252 → T253 → T254 → T255 → T256、T257 → T258～T264 → T265 → T266 → T267 → T268 → T269 → T270 → T271～T274 → T275 → T276 → T277 → T278 → T279 → T280。

## 第十八輪需求追溯

| 需求 | 任務 |
|---|---|
| FR-005（擴充） | T262、T267 |
| FR-032、FR-036、FR-045（改寫） | T259、T264 |
| FR-040～FR-042（改寫） | T256、T264、T268 |
| FR-058、FR-061、FR-074（改寫） | T273、T274、T276 |
| FR-062、FR-083 | T272、T274、T276 |
| FR-078 | T271、T273、T276 |
| FR-079 | T260、T261、T266、T271 |
| FR-080 | T258、T266、T272 |
| FR-081 | T258、T260、T261、T266、T272 |
| FR-082 | T257、T259、T260、T266、T272 |
| FR-084 | T261、T263、T267 |
| SC-027 | T257～T260 |
| SC-028 | T260 |
| SC-029 | T263 |
| SC-030 | T273、T274 |
| US10 #1～#4 | T258～T260 |
| US10 #5～#8 | T261、T271、T272、T274 |
| US10 #9 | T259 |
| US10 #10、#11 | T272～T274 |
| Edge Cases（第十八輪四項） | T259、T261、T271、T272 |
| OD-16 | T254 |
| OD-17～OD-19 | T255 |

## 第十八輪紀錄（實作時填寫；不得捏造）

- T252 第一次審查（`reviews/20261225-round18-spec-review.md`）結論為 FAIL：2 項 P1、6 項 P2、7 項 P3。15 項都已修改文件或原型。
- T253 同一角色於 2026-12-25 複審 `379b2f5`（同一份報告第 7 節），結論為 PASS WITH WARNINGS，沒有阻擋項。另列四項 P3（SPEC-016～019），文件已修正，這四項的修正沒有再送複審。
- T254、T255：專案負責人 2026-12-25 在對話中核准摘要卡五項、其他內容預設收合、列出小運、更新素材四件事，原文「可以，四件事都同意，開始寫程式」。素材已升 2.6.0。
- **T256（2026-12-25）**：受影響的測試與 fixture 如下。前四列是既有斷言的修改，逐項列在後面的表。
  - 契約：`test_contract_bazi_{chart,content,errors,partial,settings}.py`。
  - 單元：`test_{auxiliary_partial,boundary_flag_extensions,chart_assembly_guard,chart_invariants,chart_meta,codes,pillars,public_interface,rule_version,settings,settings_effects}.py`。
  - 對照：`bazi_material_cases.py`、`test_bazi_{material_cases,settings_reference,fixture_provenance}.py`。
  - 整合：`test_bazi_{round15_baseline,ui_fixtures_drift}.py`；頁面 fixture 22 份重新匯出，另加 2 份。
  - 前端（本階段不改，留給 Phase 20；沒有執行）：`VersionSummary.spec.ts`（`2.5.0`、`1.1.0`、17 項、小運「不顯示」）、`ExpertSettings.spec.ts`（17 扣 4）、`DayunTimeline.spec.ts`（不含「小運」），以及 `src/labels/codes.ts` 的 `xiaoyun: { not_shown }` 與 `UndeterminedReason` 對照表。
  - T256 已知清單沒有、實作時才找到的：`test_contract_bazi_{chart,partial}.py`、`test_{auxiliary_partial,chart_assembly_guard,pillars,settings_effects}.py`、`tests/reference/` 四個檔案、`VersionSummary.spec.ts`。
  - 其他測試的說明文字引用「素材 2.5.0 §…」，引用的規則沒有變，未改。
- **T257（2026-12-25）**：`bazi_xiaoyun_lunar_python.csv` 240 組，種子 20261225，順行、逆行各 120；順行跨癸亥→甲子 10 組，逆行跨甲子→癸亥 6 組。抽樣時重抽：年干陰陽不合 284 次、交運在元旦前後三日內 2 次、距「節」10 分鐘內 0 次。比對後剔除 0 組。
  - 1988 年穀雨為 1988-04-19T20:44:47Z。重跑 `build_bazi_auxiliary_shouxing.py` 後，既有兩份 CSV 內容不變，只更新 provenance。
- **T258～T265 Red（2026-12-25）**：以不做事的型別與欄位樁執行，共 424 項失敗，沒有 `ImportError` 或 collection 錯誤。其中 7 項是回應沒有新欄位而出現的 `KeyError`，4 項是新設定值被拒絕而丟出的 `BaziError`，1 項是應拒絕 `not_shown` 而沒有拒絕，其餘為斷言失敗。

  | 任務 | 失敗 | 說明 |
  |---|---|---|
  | T258 | 87 | `test_seasonal.py` 81；`test_pillars.py` 6（自坐） |
  | T259 | 17 | `test_xiaoyun.py` |
  | T260 | 87 | `test_bazi_content_reference.py`；另 2 項通過，只檢查對照資料 |
  | T261 | 14 | `test_content_partial.py` |
  | T262 | 73 | `test_boundary_flag_extensions.py` 詞彙、依賴集合與項數 |
  | T263 | 0 | 17 passed；既有欄位比對與植入錯誤，屬回歸，不是 Red |
  | T264 | 146 | 契約 60、單元 59、對照 15、頁面 fixture 12 |

  - 契約測試中有 18 項在修改測試之前就失敗，因為凍結設計時 `contracts/openapi.json` 已先更新。
  - Red 期間修正測試本身的錯誤一次：T260 的正月初一原取自一份沒有 1900 年的表，改用 `lunar_month_starts_shouxing.csv`。
- **T266～T268（2026-12-25）**：完成。旗標依賴另拆出 `_DEPS_TIMELINE`，因為 Y 不含 `/month_commander` 而 J 含有。
  - `__init__.py` 沒有匯出新型別：T266 要求匯出，但 `contracts/python-interface.md` §1 的 `__all__` 沒有列出新名稱，而 `test_public_interface.py` 要求兩者完全相同。依權威次序以合約為準；主要工作階段審查後同意，T266 的文字與合約第 3 節的版本註解已改正。
  - 重新匯出的 22 份 fixture 逐欄比對：只多出新欄位、清單最後的新項目、旗標延伸的新 pointer 與三項新設定；改值的只有 `bazi_rule_version`、`material_version`、`bazi_version_summary_code` 與 `settings_applied.xiaoyun`。沒有其他差異。
  - 新 fixture：`bazi-us10-6-zhongqi-in-window.json`（寅時穀雨）、`bazi-us10-6-commander-in-window.json`（亥時換司令）。
- **既有斷言修改（第十八輪後端，全部）**：版本 `1.1.0`→`1.2.0`、`2.5.0`→`2.6.0`，設定 17→20 項，`xiaoyun` `not_shown`→`after_hour_pillar`，三項新固定設定，都依 FR-040～FR-042，下表不逐處重列。

  | 檔案（`backend/tests/`） | 舊 → 新 | 依據 |
  |---|---|---|
  | `unit/bazi/test_rule_version.py`、`test_chart_meta.py` | 手寫的設定 JSON 加三項設定；預設摘要的雜湊由手寫 JSON 重算；新表與規則代碼以字面量列入快照 | FR-041、FR-042 |
  | `unit/bazi/test_chart_invariants.py`、`contract/test_contract_bazi_content.py` | 性別只影響大運與流年 → 另含小運 | FR-082 |
  | `contract/test_contract_bazi_content.py` | 掃描只放行 T264 列出的項目，每一項都有植入錯誤 | FR-080、FR-081；T264 |
  | `contract/test_contract_bazi_partial.py` | 清單最後一項為 `/auxiliary_pillars/palaces` → 最後兩項為它與 `/sun_signs` | FR-084 |
  | `unit/bazi/test_auxiliary_partial.py` | 輔助干支的項目在清單最後 → 其後只能是第十八輪的項目 | data-model §2.35 |
  | `unit/bazi/test_chart_assembly_guard.py`、`reference/bazi_material_cases.py` | 沒有時柱的命盤另列 `/xiaoyun`，欄位為 null | FR-084 |
  | `unit/bazi/test_boundary_flag_extensions.py`、`reference/test_bazi_material_cases.py` | 41 項 → 46 項；E1、E2、E3、E16、E17、E21 為 18、25、20、29、31、19 項 | data-model §2.26.9 |
  | `unit/bazi/test_pillars.py`、`test_settings_effects.py` | 柱明細多自坐；水土同宮時戊、己柱的自坐也會變 | FR-080 |
  | `reference/test_bazi_settings_reference.py` | 改年界時會變的欄位另含小運；生肖、星座、五行狀態、司令不得變 | FR-079、FR-082 |
  | `integration/test_bazi_ui_fixtures_drift.py` | 多兩份 fixture；手寫案例的類別與函式改名 | T268 |

  - `test_settings_effects.py` 的 5 項是實作後才失敗的，不在 Red 計數內；新值由素材 §9 寫出，不是抄程式輸出。
- **T269 後端 Green（2026-12-25）**：`pytest`（不含 perf、exhaustive）分四組執行，合計 7574 passed、1 skipped、7 deselected，四組皆 exit 0：對照兩組 1333、334，整合 405，其餘 5502。略過的 1 項是只在 POSIX 檢查檔案權限的既有測試。`ruff check`、`ruff format --check`、`pyright` 皆 exit 0。
  - 執行期 OpenAPI 與 `contracts/openapi.json` 相同；小運 240 組全部一致；534 組基準雜湊在正規化後不變，基準檔沒有重產；`backend/src/hbof/calendar/` 沒有變更。
- **T270（2026-12-25）**：`gen:api` 更新 `schema.gen.ts`（+83／−6）。更新後、改測試前的元件測試為 19 failed、1208 passed，都是新列舉、版本與設定項數尚未對應。
- **T271～T275 Red（2026-12-25）**：四個新元件先放空樁再執行，沒有匯入錯誤。
  - 元件測試 139 failed、1167 passed（共 1306）。其中 3 項是呼叫還沒有的函式或取不到「自坐」列而出現的 `TypeError`，其餘為斷言失敗。
  - E2E 43 failed、90 passed（共 133）。多數是等不到 `details[data-section]` 而逾時。

  | 檔案（`frontend/tests/component/`） | 失敗 | 檔案 | 失敗 |
  |---|---|---|---|
  | `ChartView` | 23 | `CandidateCharts` | 8 |
  | `labels` | 17 | `MonthCommander` | 8 |
  | `PartialNotice` | 14 | `FiveElementDistribution` | 5 |
  | `Undetermined` | 14 | `stores` | 4 |
  | `ChartDigest` | 13 | `ShenshaList` | 3 |
  | `LuckYears` | 13 | `LiunianViewer`、`BoundaryNotices` | 各 2 |
  | `PillarsTable` | 9 | `BirthForm`、`DayunTimeline`、`VersionSummary`、`YearBoundaryNote` | 各 1 |

  - 實作後才失敗的既有斷言 3 項，不在 Red 計數內：`AuxiliaryPillars` 2 項、`Undetermined` 的原因代碼數。
- **T276（2026-12-25）**：完成。另加 `foldNotes.ts`（標題列的未定提示）；`luckSelection.ts` 改童限的預選，並提供「裝置此刻的大運」。
  - `BirthSummary.vue` 不必修改，由外層收合。
  - 「大運與流年」內分三段排列，候選命盤並列時，兩張選的大運不同，流年明細仍同高。
- **既有測試修改（第十八輪前端，全部）**：沒有刪除或略過測試。版本 `2.6.0`／`1.2.0`、設定 20 項（固定 7 項）、預設摘要雜湊（與後端 `test_rule_version.py` 相同）、送出的設定多三個 `null`、pointer 46 項、原因 10 項，都依後端本輪變更，下表不逐處重列。

  | 檔案（`frontend/tests/`） | 舊 → 新 | 依據 |
  |---|---|---|
  | `component/us5-support.ts`、`ChartView.spec.ts` | 舊次序、只有進階資料收合 → ui-content §1 的次序，九個區塊收合；標題讀 `summary h2` | FR-074 |
  | `component/CandidateCharts.spec.ts` | 基本資料在四柱之前 → 之後且在自己的收合區；「沒有選命盤的 `aria-pressed`」不計大運十年表的年份按鈕 | ui-content §1、§4 |
  | `component/YearBoundaryNote.spec.ts` | 在四柱之前、不收合 → 在「基本資料」收合區內 | ui-content §1 |
  | `component/AuxiliaryPillars.spec.ts`（2 處） | 不在任何 `<details>` 內 → 最近的 `<details>` 是該區塊本身，不是更裡面的說明 | ui-content §1 |
  | `component/PillarsTable.spec.ts`、`Undetermined.spec.ts` | 多一列「自坐」，合併格 8 → 9 列；選童限後才讀小運的原因 | ui-content §3、§4 |
  | `component/PillarsTable`、`ShenshaList`、`PartialNotice` | 「自坐…」→「神煞自坐…」 | ui-content §3 |
  | `component/DayunTimeline.spec.ts`（3 處） | 選擇器由第一個 `tbody` 改指大運總表 | ui-content §4 |
  | `component/BoundaryNotices.spec.ts` | 受影響欄位 12、25 項 → 13、26 項（多小運） | data-model §2.26 |
  | `component/requirements-map.spec.ts`、`requirements-map.ts` | 另加四個展示區塊 | SC-015 |
  | `e2e/support.ts` | `chooseYear`、`readDayunSteps` 先展開大運；`expandAll` 也展開四柱表細項 | FR-074 |
  | `e2e/flows.spec.ts` | 加展開步驟；`[aria-expanded]` 為 0 不計四柱表細項按鈕；大運標題列改以標題編號選取 | ui-content §3 |
  | `e2e/a11y.spec.ts` | 鍵盤路徑多走大運的標題列並按 Enter | FR-074 |
  | `e2e/responsive.spec.ts` | 同高的區塊清單改新次序，多摘要與司令；加展開步驟；表格寬度改為逐張檢查；候選命盤另驗兩張大運選擇不同時仍同高 | ui-content §1 |

- **T277 前端 Green（2026-12-25）**：`typecheck`、`lint`、`format:check`、`build` 皆 exit 0；元件測試 41 個檔案、1306 passed；E2E 133 passed；`gen:api` 重跑無差異。E2E 以本工作樹的 build 與後端在 8100、4273 埠執行。
  - 中途一次 E2E 有 5 項失敗，修正後全綠：固定列遮住標題列的焦點、摘要多一欄、候選命盤的流年不同高，以及一處選擇器。摘要欄數與焦點、同高三項是實作錯誤。
- **與原型不同之處**：大運總表直接列在流年明細之後，不再多包一層收合，因為「全部展開」不展開更裡面的 `<details>`，而 SC-030 要求展開後全部可見；十年表不列干支關係，依 ui-content §4 的欄位。
- **審查修正（2026-12-25）：CODE18-001、QA18-001～004**。先寫測試再修正，沒有新增依賴或選項。
  - Red：元件測試 5 failed、1305 passed（共 1310）；只跑新增的 E2E，6 failed、0 passed。都是斷言失敗，內容與審查報告的重現相同。

  | 編號 | 修正前 | 修正後 |
  |---|---|---|
  | CODE18-001 | 候選命盤改設定後，共用的進階資料收起 | 改用 `ChartFold`，維持展開；重新送出才收合，不受「全部展開」影響 |
  | QA18-001 | 按「全部展開」後按鈕在 y=859～895（360×740），已在畫面外 | 更新後以 `scrollIntoView({ block: 'nearest' })` 捲回，避開固定列；沒有捲動動畫 |
  | QA18-002 | 「2017～2018–2027～2028 年」 | 「約 2017–2027 年」；`contracts/ui-content.md` §2 的目前大運同步更新 |
  | QA18-003 | 兩張的按鈕名稱相同 | 「交接前 全部展開」「交接後 收起細項」等；單張命盤的名稱不變 |
  | QA18-004 | 360 px 時「無法判定」一行 50 px，超出 44 px 的格子 | 在格內折成兩行 |

  - 既有斷言修改 2 處：`component/ChartDigest.spec.ts` 只知範圍時的年份由「1981～1982–1991～1992年」改為「約1981–1991年」（QA18-002）；`e2e/content.spec.ts` 候選命盤的按鈕名稱由「全部展開」改為「交接前 全部展開」（QA18-003）。
  - Green：`typecheck`、`lint`、`format:check`、`build` 皆 exit 0；元件測試 41 個檔案、1310 passed；E2E 139 passed。
- **T278、T279（2026-12-25）**：走查八項全部符合；code 與 qa 審查皆 PASS，五項 P3 修正後 qa 複審 PASS。CODE18-002 保留現況。結果見 `verification-report.md` 第 14 節。
- **T280（2026-12-25）**：專案負責人看過正式頁面後核准合併，原文「可以 合併吧 目前應該可以」。

---

# 第十九輪任務（2026-12-25）

依據 plan v1.5.0「第十九輪增補」、research R-39～R-41、data-model §1.8、§1.18、§2.7、§2.15、§2.27、[contracts/ui-content.md](./contracts/ui-content.md) §3、§8。編號由 `95ea34b` 的第十八輪草案改編（對照見 plan）。格式、Red 認定、改寫既有測試的規則與 🔒⛔ 規則沿用第十六輪。

- 預期值一律取自素材 2.7.0 的表、spec 的情境或獨立 fixture，以字面量寫在測試裡；`MUST NOT` 執行程式後抄結果，也 `MUST NOT` import 產品的查表常數。
- 測試與 fixture 只用素材 §18.1、spec 既有案例與合成命盤。
- 因預設改變而失敗的既有測試：驗證核心集的，改為明確指定 `shensha_set = core`，原斷言保留；驗證預設值的才改預期。逐處記入本輪紀錄。
- 前端元件測試讀匯出的固定回應，無法在測試裡指定神煞集合：驗證核心集的改讀 T295a 的 §18.1 核心集 fixture；驗證空清單的先在複本中清掉命中。兩者都 `MUST NOT` 刪除或放寬原斷言。

## Phase 22：設計定案關卡（第十九輪）

- [x] T281 以 `sdd-review` 的 spec 角色獨立審查第十九輪的文件（素材 2.7.0、spec、plan、research、data-model、contracts、tasks），逐格核對 FR-087 與素材 §11.4 的表及各情境預期值，並核對與第十八輪已核准內容的銜接（plan OD-27、FR-074、FR-080、FR-084、SC-029）。報告寫入 `reviews/<YYYYMMDD>-round19-spec-review.md`。審查員不得是撰寫者。〔憲法「審查關卡」〕
- [x] T282 依 T281 修正並由同一角色複審，直到沒有阻擋項。
- [x] T283 🔒 專案負責人核准設計定案，連同素材 2.7.0 的定稿文字與 plan OD-21～OD-27（OD-20 已於 2026-12-25 核准）。⛔ 未核准不得開始 Phase 23。

## Phase 23：US1、US2、US5、US7 - 後端（Priority: P1、P2）

**Goal**: 每柱有柱空亡，預設列出擴充集並含新增十項，選核心集時結果與 1.2.0 相同。
**Independent Test**: T284～T290 全綠。

### 測試（先寫，確認 Red）⚠️

- [x] T284 [P] [US1] 擴充 `backend/tests/unit/bazi/test_pillars.py`：柱空亡 60 甲子（旬首與兩個地支）；改變性別與土的長生取法時不變；日柱旬、年柱旬的空亡與 `in_void` 不變。自坐已有第十八輪的測試，不重寫。〔FR-085、FR-044；US1 #6；SC-002〕
- [x] T285 [P] [US1] 擴充參考測試：
  - `backend/tests/reference/{bazi_material_cases,test_bazi_material_cases}.py`：§18.1 的自坐與柱空亡（US1 #1）、US2 #9 完整清單；US2 #1 改為明確指定核心集。`bazi_material_cases.py` 的 `BAZI_MATERIAL_VERSION` 由 `2.6.0` 改為 `2.7.0`；出處測試只和這個常數比較，漏改不會失敗，所以另加一項斷言，核對它與素材檔開頭的 `version` 相同。
  - `backend/tests/reference/test_bazi_settings_reference.py`（US7 #1）：晚子時「進日」的案例（甲辰 丙寅 乙巳 丙子）在以日干查的預期命中加入 `tianguan_guiren@year`，依據是素材 §11.4「天官貴人 乙辰」，年支為辰；註解同步說明。測試仍用預設設定，原有命中與其他斷言保留。「不進日」的案例不加：甲查天官得未，四柱沒有未。兩個案例的福星、太極若成立都有年干依據，`basis` 為 `year_stem`，不在這份清單內。
  - `backend/tests/reference/test_bazi_vs_shouxing.py`：以既有 `bazi_cases_shouxing.csv` 的日柱旬空，建立 60 甲子對照並核對每柱的柱空亡；先斷言 60 種日柱齊全、同一日柱的值一致。另立測試函式，`MUST NOT` 加入 `FIELDS`：`FIELDS` 必須與 provenance 記錄的欄位集合相同，而 fixture 與 provenance 都不重產。
  - 〔FR-041、FR-085、FR-087；US7 #1；SC-001、SC-003；R-39〕
- [x] T286 [P] [US2] 新增 `backend/tests/unit/bazi/test_shensha_round19.py`：
  - 五個天干表各 10 干 × 12 支；飛刃含三種羊刃取法，陰干在僅陽干時不輸出；德秀 12 月支 × 10 干，藏干不算、不標日上見；八專 60 日柱；勾絞 12 年支 × 12 支，年柱本身不算；六厄 12 支 × 12 支與三種三合系基準；六甲空亡與 `VoidResult.day_xun.hit_positions` 一致，年柱旬空不列。
  - US2 #15～#18 完整清單；性別改變時神煞完全相同；年日同見的合併、來源組次序、兩筆依據、註記聯集、`target` 完整；三個口徑註記的正反例；新項目不產生自坐旗標，`shensha_self_seat = include` 時也不變。
  - 列舉次序與排序；結果不含吉凶欄位。
  - 〔FR-020、FR-024、FR-048、FR-087；US2 #15～#18；US7 #2、#7；SC-031〕
- [x] T287 [P] [US7] 預設與版本：`test_settings.py`、`test_settings_domain.py`、`test_settings_effects.py`、`test_settings_tables.py`、`test_shensha_core.py`、`test_shensha_extended.py`、`test_shensha_settings.py`、`test_rule_version.py`、`test_chart_meta.py`、`test_chart_invariants.py`（寫死的兩個版本號）、`test_codes.py`、`test_public_interface.py`（皆在 `backend/tests/unit/bazi/`）：預設 `extended` 且童子煞關閉；設定仍為 20 項；`1.3.0`、`2.7.0`；golden snapshot；匯出名單增加 `PillarVoid`；明確指定核心集時不輸出任何擴充項目。〔FR-020、FR-023、FR-040～FR-042；R-41〕
- [x] T288 [P] [US5] 擴充 `test_undetermined.py`、`test_boundary_flag_extensions.py`、`test_candidates.py`：US5 #1 的自坐、柱空亡與四項神煞；日柱不可判定時已知柱的自坐與柱空亡照常、只以年干查福星、太極、天官；年柱不可判定時只以日干查；缺柱不新增 `undetermined_fields` 項目；詞彙仍為 46 項；候選命盤各自計算。〔FR-005、FR-037～FR-039；US5 #1、#3；data-model §2.7、§2.26.2〕
- [x] T289 [P] [US2] 改寫 `backend/tests/integration/test_bazi_round15_baseline.py`：依 R-41 明確指定核心集，並在共用的 `normalised_response`（`backend/scripts/export_bazi_round15_baseline.py`）移除新欄位與新代碼後，534 組雜湊與基準相同；腳本拒絕重產的檢查不變；基準檔的內容雜湊不變；植入錯誤（改一個既有欄位、改一筆既有神煞、改次序）會失敗。另更新 `test_bazi_determinism.py`、`test_log_redaction.py` 涵蓋新欄位。〔FR-042；SC-006、SC-009、SC-023〕
- [x] T290 [P] [US1] 契約測試 `backend/tests/contract/test_contract_bazi_{chart,partial,settings,content}.py`：新 schema 與列舉、必填的 `pillar_void`、預設說明、素材版本 `2.7.0`、禁止欄位掃描涵蓋新項目。〔FR-053、FR-054；SC-008、SC-010〕
- [x] T291 確認 Red：執行 T284～T290，記錄失敗數與原因，確認是缺少功能而非測試寫錯。T289 在加入新欄位前，明確指定核心集的比對應為綠，記為回歸而非 Red。⛔

### 實作

- [x] T292 [US1] 在 `backend/src/hbof/bazi/domain/{models,pillars,chart}.py` 加入柱空亡，沿用既有旬空表；`PillarVoid` 加入 `backend/src/hbof/bazi` 的匯出名單。〔FR-085〕
- [x] T293 [US2] 在 `backend/src/hbof/bazi/domain/{codes,shensha}.py`、`tables/shensha.py` 加入十項神煞、`year_stem` 基準、來源組與註記；飛刃由採用中的羊刃支取沖，六甲空亡由 `build_shensha` 內部呼叫既有的 `build_void` 取 `day_xun.hit_positions` 轉出，簽章與 `chart.py` 的呼叫不變；核心集時不計算六厄。〔FR-087〕
- [x] T294 [US7] 改 `settings.py` 的預設與 `rule_version.py` 的版本，更新 golden snapshot。〔FR-040～FR-042〕
- [x] T295 [US1] 更新 `backend/src/hbof/bazi/api/schemas.py`，與 `contracts/openapi.json` 嚴格一致。〔FR-054〕
- [x] T295a [US4] 在 `backend/scripts/export_bazi_ui_fixtures.py` 新增甲子 癸酉 甲寅 庚午、辛未，以及 §18.1「計入自坐」、§18.1「核心集」（`shensha_set = core`）共四組輸入，重新匯出 `frontend/tests/fixtures/`；逐項檢視差異，只能出現本輪的欄位、神煞、預設與版本，並更新 provenance 與 `backend/tests/integration/test_bazi_ui_fixtures_drift.py`。必須在 T296 之前完成，否則漂移測試不會通過。〔R-18；SC-015〕
- [x] T296 執行後端四層測試、`ruff`、型別檢查與 SC-011 效能測試，記錄 Green 與既有斷言的修改。

## Phase 24：US4、US9 - 頁面（Priority: P4、P9）

**Goal**: 展開四柱表細項看得到柱空亡，名稱不混淆，預設多列神煞。
**Independent Test**: T298、T299 全綠。

- [x] T297 以 `gen:api` 重新產生 `frontend/src/api/schema.gen.ts`，確認與契約沒有漂移（頁面 fixture 已於 T295a 更新）。〔R-18；SC-015〕

### 測試（先寫，確認 Red）⚠️

- [x] T298 [P] [US4] 元件測試（`frontend/tests/component/`）：
  - `PillarsTable.spec.ts`：列的次序與名稱、細項預設收合、落空亡與柱空亡的值、大運與流年欄為「—」、缺柱合併格、日主不可判定時照常顯示、名詞說明的詞條次序與文字（自坐不另立詞條）、「落在本柱（不算命中）」。
  - `Undetermined.spec.ts`：列名「空亡」改為「落空亡」、列清單改為十列；「—」的例外只含落空亡與神煞，自坐與柱空亡不得為「—」。
  - **計入自坐**（§18.1，`PillarsTable.spec.ts`、`ShenshaList.spec.ts`）：將星、華蓋列為命中，表下那一行與旗標區都不渲染，全頁沒有「不算命中」「未計為命中」；命中列註「落在本柱」。另測只有部分旗標有對應命中的複本，其餘旗標照列（FR-086；US7 #3）。
  - `ShenshaList.spec.ts`、`PartialNotice.spec.ts`、`labels.spec.ts`：十項名稱、三個註記、年干與日干來源、「改字一覽」的每一列；畫面沒有「神煞自坐」，也沒有以「自坐」稱呼神煞；新項目與核心項目同樣式。
  - **核心集與空清單**：`PillarsTable.spec.ts`、`ShenshaList.spec.ts` 中驗證「只有核心集」的測試改讀 §18.1 核心集 fixture，原斷言保留。`PartialNotice.spec.ts` 的「已知的柱沒有擴充集命中」用 US5 情境 1 的命盤，它現在有擴充命中；先在複本中移除 `set = extended` 的命中再斷言，作法同該檔的「核心集（複本清空）」。
  - `ComparisonOptions.spec.ts`、`ExpertSettings.spec.ts`、`SettingsSwitch.spec.ts`、`stores.spec.ts`、`BirthForm.spec.ts`：第四題預設與次序、預設時顯示學堂、血刃、童子煞、改動項數、改回預設；`ExpertSettings.spec.ts` 核對「神煞落在本柱…」與「算（計入命中）」。
  - `ChartView.spec.ts`、`CandidateCharts.spec.ts`、`VersionSummary.spec.ts`、`requirements-map.spec.ts`：新列、版本與 FR-085～FR-087 的對照；`VersionSummary.spec.ts` 核對「神煞落在本柱：排除基準柱，另外標示」、「計入命中」與「神煞集合：擴充集」。
  - `TrueSolarComparison.spec.ts` 等以選 `extended` 代表「改了一項設定」的測試：改選 `core`，請求數與其餘斷言保留。
  - 〔FR-055、FR-058、FR-065、FR-074、FR-077、FR-086；US4 #1、#11、#12；SC-015、SC-021〕
- [x] T299 [P] [US4] E2E（`frontend/tests/e2e/`）：`responsive.spec.ts` 以 §18.1 開童子煞（單格最多：日柱 10 筆）與 US2 #15 兩張命盤展開細項後檢查 360 px 與 1280 px，既有的 320 px 檢查保留；`simplified.spec.ts`、`flows.spec.ts`、`a11y.spec.ts`、`content-scan.spec.ts` 更新預設與名稱，內容掃描在預設設定、全部展開後執行；`content.spec.ts`、`support.ts` 有用到神煞集合或「神煞自坐」處一併更新；`leave-by-click.spec.ts` 中以點選 `extended` 代表「改了後面的題目」的測試改點 `core`，勾選、送出內容與請求數的斷言保留。`MUST NOT` 只放寬斷言，因為 `extended` 成為預設後，點它不會送出請求。〔FR-086；SC-016～SC-018、SC-020、SC-021、SC-031〕
- [x] T300 確認 Red：執行 T298、T299，記錄失敗數與原因。⛔

### 實作

- [x] T301 [US4] 改 `PillarsTable.vue`、`ShenshaList.vue`、`ComparisonOptions.vue`、`ExpertSettings.vue`、`PartialNotice` 相關文案、`schoolSettings.ts`、`stores/chart.ts`、`labels/codes.ts`、`requirements-map.ts`；執行全部前端檢查與 E2E，記錄 Green 與既有斷言的修改。〔FR-055、FR-065、FR-077、FR-086〕

## Phase 25：驗證與合併關卡（第十九輪）

- [x] T302 依 quickstart §5.8 以真實後端走查並看過 360 px 與 1280 px 截圖；重跑全部測試；更新 `verification-report.md`（SC-001～SC-003、SC-006、SC-011、SC-015～SC-021、SC-023、SC-029、SC-031）。再以 `sdd-review` 的 code、qa 角色獨立審查；修正後複審，直到沒有阻擋項。
- [x] T305 [US4] 修正實作審查 CODE-001（OD-28）：先改 FR-086 與 `contracts/ui-content.md` §8，再於 `PillarsTable.spec.ts`、`ShenshaList.spec.ts` 以合成命盤甲子 己巳 丙子 己丑（`bazi-us6-17-undetermined-main.json`）寫失敗測試，最後改 `shenshaSelfSeat.ts`。〔FR-086〕
- [x] T306 [US4] 追認名詞說明（CODE-003；OD-29）：補 FR-088、FR-074、US10 #10 與 `contracts/ui-content.md` §1、§9；`ChartView.spec.ts` 逐字核對全部文字，`content.spec.ts` 核對首次顯示只有收合的標題。實作為 `a8bfe27`，本任務沒有改行為。〔FR-074、FR-088；US10 #10〕
- [x] T307 [US4] 修正 CODE-002（格局說明只在有「取格藏干」時提到它）、CODE-004（「日上見」「落在本柱」的說明）與 CODE-005（過時的文件與註解）。前兩項先寫失敗測試。〔FR-058、FR-086、FR-088〕
- [ ] T303 🔒 專案負責人以 NVDA 確認新增的列與改名（可與 T225、T245 一起做）。〔SC-017〕
- [x] T304 🔒 專案負責人核准合併第十九輪。⛔ 未核准不得合併到 `main`。

依賴：T281 → T282 → T283 → T284～T290 → T291 → T292 → T293 → T294 → T295 → T295a → T296 → T297 → T298、T299 → T300 → T301 → T302（審查）→ T305～T307 → T302（複審）→ T303、T304。

## 第十九輪需求追溯

| 需求 | 任務 |
|---|---|
| FR-085 | T284、T285、T288、T290、T292、T295 |
| FR-080（改字；自坐的值不變，回歸） | T285、T298、T301 |
| FR-086 | T298、T299、T301、T305、T307 |
| FR-087 | T285、T286、T288、T290、T293 |
| FR-088 | T306、T307 |
| FR-007、FR-044（改寫） | T284、T286、T290、T292 |
| FR-020、FR-023、FR-040、FR-041（改寫） | T285、T286、T287、T294 |
| FR-042 | T287、T289、T294 |
| FR-055、FR-058、FR-065、FR-074、FR-077（改寫） | T298、T299、T301 |
| FR-024、FR-048（不變，回歸） | T286、T290 |
| SC-001～SC-003（改寫） | T284～T286 |
| SC-006、SC-009、SC-010、SC-011（回歸） | T289、T290、T296 |
| SC-015～SC-018、SC-020、SC-021 | T295a、T297～T299、T302、T303 |
| SC-023、SC-029（改寫） | T289 |
| SC-031 | T284～T287、T299 |
| OD-20～OD-27 | T283 |
| OD-28、OD-29 | T305、T306 |
| US10 #10（改寫） | T306 |
| US1 #1、#5、#6 | T284、T285、T287 |
| US2 #1、#9、#15～#18 | T285、T286 |
| US4 #1、#11、#12 | T298、T299 |
| US5 #1、#3 | T288 |
| US7 #1（回歸） | T285 |
| US7 #2、#7 | T286、T287 |
| US7 #3（頁面部分） | T295a、T298、T301 |

## 第十九輪紀錄（實作時填寫；不得捏造）

- **文件移植（2026-12-25）**：第十九輪的文件由 `95ea34b`（原編第十八輪）移到 `a8bfe27` 之上並改編號。與 `main` 重複或衝突處的處理見 plan「第十九輪增補」與 OD-27。
  - 原文件曾通過獨立審查（PASS WITH WARNINGS，修正後複審 PASS）。兩份報告用的是舊編號，當時沒有移入；第二十輪改名移入 `reviews/20261225-round18-draft-spec-review.md` 與 `reviews/20261225-round18-draft-spec-rereview.md`（T332）。
  - 移植後的文字沒有經過審查，所以 T281 重新執行。
  - `contracts/openapi.json` 已先更新；T295 完成前，契約測試與型別漂移檢查會失敗，屬預期的 Red（R-41）。
  - `85da153` 是未經審查的半成品，它的測試、fixture 與文件修改都沒有採用。它自編的 OD-23～OD-25 沒有經專案負責人確認，與本輪同編號的決定無關。（後續：這三項重新整理為第二十輪；原分支合併後刪除，`95ea34b` 與 `85da153` 不再保留。）
- **T281（2026-12-25）**：獨立審查 PASS WITH WARNINGS，P2 一項、P3 三項，沒有阻擋項（`reviews/20261225-round19-spec-review.md`）。
- **T282（2026-12-25）**：SPEC-001～SPEC-004 已修正文件，同一角色複審 PASS（`reviews/20261225-round19-spec-rereview.md`）。
  - SPEC-001、SPEC-002：T285 補列 `test_bazi_settings_reference.py` 與測試端的素材版本常數。
  - SPEC-003：FR-041 的「目前 `2.4.6`」改為「第十五輪以前 `2.4.6`」。
  - SPEC-004：T295a 加 §18.1 核心集 fixture；T298 寫明核心集與空清單測試的資料來源。
- **T283（2026-12-25）**：專案負責人看過 OD-21～OD-27 與素材 2.7.0 的建議選項表後核准，原文「可以 開始吧」。核准內容：
  - 紅艷煞取戊辰、壬子（OD-26）；柱空亡放在預設收合的細項內，且改為列入本輪；神煞的「自坐」改稱「落在本柱」（OD-25、OD-27）。
  - 勾絞煞不分勾、絞（OD-21）；六甲空亡只取日柱旬（OD-22）；福星、太極、天官貴人年干與日干都查（OD-23）；用字與代碼照文件（OD-24、OD-25）。
  - 另一個工具半成品裡多出的三項修改（`85da153` 自編的 OD-23～OD-25）不列入本輪。
- **T284～T291 Red（2026-12-25）**：分兩次執行。
  - 產品碼未改時（不含 T289 的基準檔測試）：111 failed、7273 passed，另 4 個檔案因缺少 `PillarVoid` 與新列舉而無法收集。文件凍結時已先更新契約與 spec，所以其中 8 項在改測試之前就失敗。
  - 加入新列舉與不做事的 `pillar_void` 樁後，執行上述 4 個檔案與 `test_candidates.py`、`test_boundary_flag_extensions.py`：208 failed、335 passed。

    | 檔案（`backend/tests/unit/bazi/`） | 失敗 |
    |---|---|
    | `test_shensha_round19.py` | 133 |
    | `test_pillars.py` | 66 |
    | `test_shensha_extended.py` | 4 |
    | `test_undetermined.py` | 4 |
    | `test_candidates.py` | 1 |

  - 其中六厄 36 項是測試本身寫錯（沒有命中時取空清單的第一項，`IndexError`），不是缺少功能，實作後才發現。改正測試後，暫時移除六厄的查法重跑，`-k liue` 37 項全部以斷言失敗；放回後通過。
  - T289：產品碼未改時 19 passed，明確指定核心集的 534 組雜湊與基準相同，記為回歸，不是 Red。
- **T292～T295（2026-12-25）**：完成。`chart.py` 不必修改，`pillars.py` 直接帶出柱空亡。快照新表的雜湊由素材 §11.4 的手寫字面量算出，不是取程式輸出。
- **T295a（2026-12-25）**：既有 24 份 fixture 重新匯出，逐欄比對：只多出 `pillar_void` 與擴充神煞；改值的只有神煞集、`shensha_set`、兩個版本號與摘要。核心神煞、自坐旗標與次序都沒有變。
  - 新增 `bazi-us2-15-extended-shensha.json`、`bazi-us2-16-tianguan.json`、`bazi-us7-3-self-seat-include.json`、`bazi-us2-1-core-shensha.json`；出處為 `bazi_material_cases.py` 的 `spec-us2-15`、`spec-us2-16`、`spec-us7-3`、`spec-us2-1`。前兩份的輸入是合成的 1984-09-17 12:00 與 14:00。
- **既有斷言修改（第十九輪後端，全部）**：版本 `1.2.0`→`1.3.0`、`2.6.0`→`2.7.0`，`shensha_set` 預設 `core`→`extended`，都依 FR-020、FR-040～FR-042，下表不逐處重列。

  | 檔案（`backend/tests/`） | 舊 → 新 | 依據 |
  |---|---|---|
  | `unit/bazi/test_rule_version.py`、`test_chart_meta.py`、`test_settings.py` | 手寫設定 JSON 與預設摘要重算；改一項設定的案例由 `extended` 換成 `core`；`DAY_PILLAR_SETS` 的快照 3 列→4 列（加八專日） | FR-040～FR-042、FR-087 |
  | `unit/bazi/test_shensha_core.py`、`test_shensha_settings.py` | 沒有指定神煞集時改為明確用核心集，預期值不變 | R-41 |
  | `unit/bazi/test_shensha_extended.py`、`reference/bazi_material_cases.py` | US2 #9、#10、#11、#13 的清單加福星一筆、德秀四筆；US2 #1 明確指定核心集；US2 #9 改用預設設定 | US2 #1、#9 |
  | `reference/test_bazi_material_cases.py` | `year_day_both` 由固定 `False` 改為比對字面量 | FR-087 |
  | `reference/test_bazi_settings_reference.py` | 「進日」案例加 `tianguan_guiren@year` | US7 #1 |
  | `unit/bazi/test_settings_effects.py` | 「改為擴充集」改成「改為核心集」；擴充設定的案例不再另外指定擴充集；「核心集下不作用」的案例明確指定核心集 | FR-040、R-41 |
  | `unit/bazi/test_pillars.py` | 完整的柱明細加 `pillar_void` | FR-085 |
  | `contract/test_contract_bazi_settings.py` | 預設值由「第一個允許值」改為另列 `shensha_set`；測試的替代值因此是 `core` | FR-020 |
  | `contract/test_contract_bazi_content.py` | 允許的規則代碼字尾加 `DIWANG`、`YANG_STEM_ONLY`；掃描的命盤加三種 | FR-087；T290 |
  | `integration/test_bazi_round15_baseline.py` | 沒有指定神煞集的請求補 `core`；正規化另移除 `pillar_void` 與十個新代碼；加基準檔的內容雜湊 | R-41 |
  | `integration/test_bazi_ui_fixtures_drift.py` | 24 份 → 28 份 | T295a |

  - `test_settings_domain.py`、`test_settings_tables.py`、`test_codes.py` 不必修改：前兩個不測神煞集，後者直接和契約比對。
- **T296 後端 Green（2026-12-25）**：`pytest`（不含 perf、exhaustive）7830 passed、1 skipped、7 deselected；`ruff check`、`ruff format --check`、`pyright` 皆通過。
  - SC-011：冷快取 p95 576 ms、熱快取 p95 416 ms（各 1,000 筆），`tests/perf` 5 passed。回應 182～456 KiB，未壓縮。
- **T297（2026-12-25）**：`gen:api` 重新產生型別，差異只有第十九輪的欄位與代碼；實作後再產生一次，沒有漂移。
- **T298～T300 Red（2026-12-25）**：產品程式只更新了產生的型別，其餘未改。
  - 元件測試：1,346 項中 109 項失敗、1,237 項通過，15 檔有失敗。原因是新列、改名、十項標籤與新預設都還不存在；其中 2 項是找不到「落空亡」列而讀到 `undefined`。沒有匯入錯誤。
  - E2E：144 項中 24 項失敗、120 項通過。原因是預設仍為核心集（`extended` 沒有勾選、點 `core` 不送出請求、少三個條件選項）與新列名、新文字不存在。
- **T301 Green（2026-12-25）**：元件測試 1,346 passed（41 檔）；E2E 144 passed；`typecheck`、`build` 通過。`lint` 與 `format:check` 的結果見 `verification-report.md` 第 15 節。
  - 落在本柱的篩選放在新檔 `components/bazi/shenshaSelfSeat.ts`，四柱表與神煞清單共用，不讀設定。`PartialNotice` 本身不必修改，文字由神煞清單提供。
  - 第一次 E2E 有 5 項失敗，都已處理：
    - 4 項是真的版面問題：「落空亡」「柱空亡」在 360 px 與並排候選命盤的列名格放不下，壓到年柱。改為只在「空亡」之前換行。測試沒有修改。
    - 1 項是 Red 時漏改的斷言（`flows.spec.ts` US4 #1，列在下表）。它在 Red 時因較早的斷言先失敗，所以沒有露出。
- **既有斷言修改（第十九輪頁面，全部）**：依據為 FR-020、FR-040～FR-042、FR-055、FR-085～FR-087、`contracts/ui-content.md` §8 與 T298、T299。

  | 檔案 | 修改 |
  |---|---|
  | `component/PillarsTable` | 「空亡」列改「落空亡」，列清單加「柱空亡」；細項由五列改六列；§18.1 開童子煞的神煞格加福星、德秀；「神煞自坐…」改「落在本柱…」；只驗核心集的測試改讀核心集 fixture，斷言保留 |
  | `component/Undetermined` | 列名與列清單同上，合併格 9 列改 10 列 |
  | `component/PartialNotice` | 列名；「神煞自坐旗標」空清單文字改「落在本柱的神煞」；擴充集空清單改在複本移除擴充命中後斷言 |
  | `component/ShenshaList` | 自坐文字改「落在本柱」；擴充命中 7 筆改 12 筆；核心集測試改讀核心集 fixture；同樣式測試由 1 份 fixture 擴為 3 份，斷言保留 |
  | `component/VersionSummary` | 版本 `1.2.0`→`1.3.0`、`2.6.0`→`2.7.0`、預設設定摘要值、神煞集合「擴充集」、「神煞落在本柱：排除基準柱，另外標示」 |
  | `component/labels` | `ShenshaCode` 30 項改 40 項 |
  | `component/ChartView` | 名詞說明詞條加「落空亡」「柱空亡」 |
  | `component/ComparisonOptions` | 第四題次序、文字與預設；代表「改了一項」的選項由 `extended` 改 `core`，項數與請求數不變 |
  | `component/ExpertSettings` | 四個小字與「算（計入命中）」；預設即顯示 13 項，選 `core` 後 10 項 |
  | `component/SettingsSwitch` | 改選 `core`；童子煞測試少一步（預設已是擴充集，點了不送請求），請求序號 2 改 1 |
  | `component/BirthForm`、`stores`、`TrueSolarComparison` | 預設 `core` 改 `extended`；代表「改了一項」的選項改 `core` |
  | `e2e/flows` | 列名；US4 #1 的神煞由「全部恰為核心 8 項」改為「核心組恰為 8 項、擴充組恰為 6 項」；US4 #11 加福星、德秀 |
  | `e2e/content` | 列名；改選 `core`，摘要文字「擴充集」改「核心集」 |
  | `e2e/content-scan` | 選單數 9 改為預設 12、選 `core` 後 9、改回後 12 |
  | `e2e/simplified`、`leave-by-click` | 改選 `core`；勾選、送出內容與請求數的斷言保留 |
  | `e2e/a11y`、`responsive` | 點選 `extended` 改為斷言它已勾選；檢查項目不變，`responsive` 另加兩張命盤 |
  | `requirements-map.ts` | 兩個項目的說明加新列名與 FR-085～FR-087 |
- **T302 走查部分（2026-12-25）**：quickstart §5.8 八步在 360 px 與 1280 px 各走一次，全部符合，並看過截圖，見 `verification-report.md` 第 15 節。**獨立審查尚未執行**，所以 T302 不勾選。
- **T305～T307 審查後修正（2026-12-25）**：
  - 核准：專案負責人對 CODE-001、CODE-003 的建議答覆「按照建議」（OD-28、OD-29）。
  - Red：T307 兩項失敗（格局說明在月刃格仍提到「取格藏干」；神煞詞條文字）。T305 兩項失敗（四柱表寫「落在本柱（不算命中）：將星（年柱）、將星（日柱）」；進階資料仍有旗標區）。T306 核對既有文字，一開始就通過，不是 Red。
  - 既有斷言修改：`PillarsTable.spec.ts` 的神煞詞條改新文字（CODE-004）；「命中不是自坐時旗標照列」一例與 OD-28 相反，已移除，改由甲子 己巳 丙子 己丑的新測試驗證相反的結果；「命中在別柱時旗標照列」保留。
  - Green：`lint`、`typecheck`、`build`、`prettier --check src tests` 通過；元件測試 1,349 passed（41 檔）。
  - E2E：3 個 worker 執行兩次，各 142 passed、2 failed，都是 `a11y.spec.ts` US5 #8（1280、360 px）超過 30 秒逾時；單獨執行兩次都通過（後一次 16.8 秒、13.8 秒）。改用 2 個 worker 執行完整套件，144 passed。當時本機 CPU 約 70% 被其他程式占用，沒有改測試或逾時設定。
- **T303（2026-12-25）**：專案負責人決定跳過 NVDA，未測試，任務維持未勾選。
- **T304（2026-12-25）**：專案負責人看過 PR #10 的 CI 結果後核准合併（原話「合併 PR #10 進 main」）。CI 全部通過（`exhaustive` 與另一流程的 `deps` 略過），合併 commit `23e40e1`。

---

# 第二十輪任務（2026-12-25）

依據 plan v1.6.0「第二十輪增補」、research R-42～R-44、data-model §2.10、[contracts/ui-content.md](./contracts/ui-content.md) §10、[contracts/ui-easy-input.md](./contracts/ui-easy-input.md) §3、§6、[contracts/ui-partial-candidates.md](./contracts/ui-partial-candidates.md) §3、§4。格式、Red 認定、改寫既有測試的規則與 🔒⛔ 規則沿用第十六輪。

- 預期值一律取自素材 2.7.1、spec 的情境、合約的文字或手推，以字面量寫在測試裡；`MUST NOT` 執行程式後抄結果，也 `MUST NOT` import 產品的查表常數。干支五行與陰陽的對照表例外：另以頁面 fixture 中後端的值核對（SC-032）。
- 測試與 fixture 只用素材 §18.1、spec 既有案例與合成命盤。既有 28 份頁面 fixture 的輸入不變，本輪不增加新的 fixture。
- 因文字、位置或版本改變而失敗的既有測試：只改寫本輪條文改到的部分，筆數、次序、所屬與請求數的斷言保留，逐處記入本輪紀錄。
- `frontend/src/pages/BaziPage.vue`、`frontend/src/main.ts`、`frontend/playwright.config.ts` 與 `backend/tests/contract/test_contract_bazi_content.py` 正由 003 的分支修改，本輪不改這四個檔案；確有必要時先記錄原因。
- 螢幕閱讀器的人工確認沿用未完成的 T303，不另立任務；範圍加上本輪的欄標頭年份、通根欄與幾點幾分。

## Phase 26：設計定案關卡（第二十輪）

- [x] T308 以 `sdd-review` 的 spec 角色獨立審查第二十輪的文件（素材 2.7.1、spec、plan、research、data-model、contracts、tasks）。重點：FR-014 與素材 §7.2；FR-089～FR-091 與 ui-content §10 的文字是否一致且沒有判斷層用語；名詞說明的沖、刑、害、破與素材 §10 相符；US4 #13、#14 與 US10 #12 的預期值以手推核對；第十六、十七、十八輪已核准的條文是否被無意改變。報告寫入 `reviews/<YYYYMMDD>-round20-spec-review.md`。審查員不得是撰寫者。〔憲法「審查關卡」〕
- [x] T309 依 T308 修正並由同一角色複審，直到沒有阻擋項。
- [x] T310 🔒 專案負責人核准設計定案，連同素材 2.7.1 的文字與 plan OD-30～OD-33。送核准時寫明和半成品提案不同的三處，以及半成品的文件曾把「造別附生肖」記為已核准。核准後把素材更新紀錄的「待專案負責人核准」改為已核准。⛔ 未核准不得開始 Phase 27。

## Phase 27：US2、US7 - 後端（Priority: P2）

**Goal**: 沒有出現的十神不再標為藏而不透，其他輸出不變。
**Independent Test**: T311～T315 全綠。

### 測試（先寫，確認 Red）⚠️

- [x] T311 [P] [US2] 擴充 `backend/tests/unit/bazi/test_structure.py`：§18.1 藏而不透恰為七殺、正官、偏印、正印、正財、傷官；食神、偏財 `count` 為 0、`roots` 不是空的、`is_floating` 與 `is_hidden_only` 都為假；另以既有合成四柱核對每個十神都符合「`count` 大於 0 而且沒有透干」，且虛浮與藏而不透不同時為真。〔FR-014；US2 #3；R-42〕
- [x] T312 [P] [US2] `backend/tests/reference/bazi_material_cases.py`：`DEMO_TEN_GODS` 的食神、偏財兩列最後一欄改為 `False`，註解引用素材 §7.2；`BAZI_MATERIAL_VERSION` 改為 `2.7.1`。〔FR-014、FR-041；US2 #3；SC-001〕
- [x] T313 [P] [US7] 版本：`test_rule_version.py`（手寫的正規化 JSON、預設摘要、golden snapshot 的兩個版本號）、`test_chart_meta.py`、`test_chart_invariants.py`、`test_public_interface.py`（皆在 `backend/tests/unit/bazi/`）與 `backend/tests/reference/test_bazi_fixture_provenance.py` 的說明文字：`1.4.0`、`2.7.1`；設定仍為 20 項，查表內容的雜湊都不變。〔FR-041、FR-042〕
- [x] T314 [P] [US2] 改寫 `backend/tests/integration/test_bazi_round15_baseline.py` 與 `backend/scripts/export_bazi_round15_baseline.py`（依 R-42）：
  - 先檢查原始回應的每張命盤，每個十神的 `is_hidden_only` 等於「`count` 大於 0 而且 `is_transparent` 為假」。日主有值的命盤 `MUST` 恰有十項可查，`ten_god_counts` 只有在日主無法判定時才能是 `null`；並斷言 534 組都做了這項檢查，避免略過 `null` 而空過。再由 `normalised_response` 只還原 `count` 為 0 的項目後比對雜湊。
  - 植入錯誤：把 `count` 為 0 的項目改成藏而不透、把 `count` 大於 0 的項目反過來、改 `count` 為 0 的項目的 `is_floating`、候選命盤中的同類錯誤，都 `MUST` 失敗。
  - 基準檔的內容雜湊 `bf71302a…`、534 組與請求本文不變；腳本拒絕重產的檢查不變。
  - 〔FR-042、FR-072；SC-006、SC-023、SC-029、SC-032〕
- [x] T315 [P] [US2] 契約測試 `backend/tests/contract/test_contract_bazi_chart.py`：素材與規則版本；回應與 `contracts/openapi.json` 仍嚴格一致。〔FR-053、FR-054；SC-008〕
- [x] T316 確認 Red：執行 T311～T315，記錄失敗數與原因，確認是缺少功能而非測試寫錯。T314 的還原步驟單獨執行時，534 組雜湊應維持相同，記為回歸而非 Red。⛔

### 實作

- [x] T317 [US2] 改 `backend/src/hbof/bazi/domain/structure.py` 的 `build_ten_god_counts`：`is_hidden_only` 依次數與透干判定。〔FR-014〕
- [x] T318 [US7] 改 `backend/src/hbof/bazi/domain/rule_version.py` 為 `1.4.0`、`2.7.1`，更新 golden snapshot。〔FR-041、FR-042〕
- [x] T319 [US4] 以 `backend/scripts/export_bazi_ui_fixtures.py` 重新匯出 28 份 `frontend/tests/fixtures/`，逐欄檢視差異：只能是 `count` 為 0 的十神的 `is_hidden_only`、兩個版本號與版本摘要代碼。同時更新 `frontend/tests/component/VersionSummary.spec.ts` 的兩個版本號與摘要；摘要以 T313 手寫的正規化 JSON 計算，`MUST NOT` 從 fixture 抄。〔R-18；SC-015〕
- [x] T320 執行後端四層測試、`ruff check`、`ruff format --check` 與 `pyright`，記錄 Green 與既有斷言的修改。

## Phase 28：US4、US9、US10 - 頁面（Priority: P4、P9、P10）

**Goal**: 選了大運看得到它與原局的事件，命盤各處標示清楚，幾點幾分在出生時間組就填得到。
**Independent Test**: T322～T326 全綠。

- [x] T321 以 `gen:api` 重新產生 `frontend/src/api/schema.gen.ts`；差異只有說明文字。〔R-18；SC-015〕

### 測試（先寫，確認 Red）⚠️

T322～T324 共用 `LiunianViewer.spec.ts`、`ChartView.spec.ts` 與 `PillarsTable.spec.ts`，由同一人依序修改；T325、T326 可平行。

- [x] T322 [US10] 事件（`frontend/tests/component/`）：
  - 新增 `eventText.spec.ts`：ui-content §10 表中五種情形；`EVENT_TYPE_LABELS` 的 20 種事件類型各至少一例，另加三支、整柱與流年對大運；拱合填實的升級；片段的切法（換行時不拆開位置與干支）。每一種都以手寫的事件物件與字面量預期值測試。
  - `DayunTimeline.spec.ts`：§18.1 選第 3 步列出恰八筆，標題、次序與回應相同；選 `童限`、`全部` 不列；`bazi-us8-1-auxiliary-p1.json`（戊辰 丙辰 庚戌 己卯）第 1、4 步寫「沒有與原局的事件。」；選擇時不呼叫 client。
  - `LiunianViewer.spec.ts`：既有各例改為新寫法，筆數、次序與所屬保留；年份說明一句；流年對大運的事件寫「流年…、大運…」，並以 §18.1 的 2025 年核對「地支六合：流年巳、大運申」（後端的成員次序是大運在前）。
  - `DayunTimeline.spec.ts`、`CandidateCharts.spec.ts`：缺柱時大運事件的 `BasisNote` 與「已知的柱沒有與這一步大運的事件。」；候選命盤各自列出自己那一步，名稱不重複。
  - 〔FR-037、FR-060、FR-062、FR-089；US4 #2；US10 #12；SC-032〕
- [x] T323 [US4] 四柱表與基本資料：
  - `PillarsTable.spec.ts`：四柱與兩欄運年的大字帶 `e{五行}` 類別；§18.1 第 3 步與 2025 年的陽木、陽金、陰木、陰火；標頭 2017 起、2025；交運年不唯一（`bazi-us5-2-lichun-candidates.json` 交接後那張）寫「約」；只有說明文字的欄依 ui-content §10 的表不寫年份。`LiunianViewer.spec.ts` 比對大運、流年欄整格文字的各例同步。
  - `labels.spec.ts`：天干五行與陰陽、地支五行與陰陽的字面量；與全部頁面 fixture 的四柱核對，並先斷言 10 個天干、12 個地支都有出現。
  - `BirthSummary.spec.ts`、`ChartView.spec.ts`：「陽男（乾造）」、陰年與女命各一例；年柱無法判定與候選命盤只寫「男（乾造）」；沒有生肖。
  - 〔FR-055、FR-067、FR-090；US4 #13；SC-032〕
- [x] T324 [US4] 五行、十神、閘門與名詞：
  - `FiveElementDistribution.spec.ts`：§18.1 只在「金」旁標「日主」；日主無法判定時不標；固定說明一句。
  - `TenGodCounts.spec.ts`（含十神透藏狀態）：沒有出現的列帶淡化的類別，文字與數值不變；通根欄的「—」「無」與完整清單，§18.1 七殺為「年支丁・本氣、月支丙・本氣、時支丙・本氣」；「無」以改過的複本測試。
  - `CongEvaluation.spec.ts`、`HuaqiEvaluation.spec.ts`：七道與八道閘門的「代號＋名稱＋狀態」逐字核對；無法判定時名稱仍在；名稱不含日主強弱的說法。
  - `RelationsList.spec.ts`、`ChartView.spec.ts`：名詞說明改名，十則的次序與文字逐字核對；`RELATION_TYPE_LABELS` 的每一類都有對應的詞條。「行運伏吟」與「神煞」兩則改用新文字；「神煞」另在 `PillarsTable.spec.ts` 逐字核對，一併改寫。
  - `requirements-map.spec.ts`：FR-089～FR-091 有對照。
  - 〔FR-058、FR-059、FR-088、FR-091；US4 #14；SC-015〕
- [x] T325 [P] [US9] 表單：`birthTime.spec.ts`、`BirthForm.spec.ts`、`ComparisonOptions.spec.ts`、`PartialNotice.spec.ts`、`birth-form-support.ts`：
  - 出生時間組內有預設收合的 `exact-clock`，標題、標籤與說明逐字核對；仍只有四個 `data-field-group`；對照選項裡沒有時間欄位，只有四題。
  - 填 18:30 → 選單改為酉時、送出分鐘；改選時辰 → 清掉；收起不清掉已填的值，照樣送出。
  - 只填一部分且已收起 → 不送出，展開、焦點在該欄並有說明；後端的時間錯誤有填時同樣展開，沒填時顯示在選單。兩種情形都 `MUST NOT` 展開對照選項。
  - 太陽時間那一題的新說明；部分判定的新提示。
  - 排盤途中停用；展開或收起不送出請求。
  - 〔FR-056、FR-067、FR-076、FR-077；US9 #1、#8、#11〕
- [x] T326 [P] [US4] E2E（`frontend/tests/e2e/`）：
  - `support.ts` 的 `chooseTime` 改為展開 `exact-clock`；`simplified.spec.ts` 的幾點幾分各例改到新位置，並加「收起後送出」一例；`privacy.spec.ts`、`a11y.spec.ts`（只用鍵盤）同步。
  - `content.spec.ts`：US10 #12；`flows.spec.ts`：US4 #13、#14 與流年事件的新寫法。「同色」與「淡化」以 `getComputedStyle` 比較實際顏色：大字與旁邊的五行文字相同；沒有出現的列，十神名稱與各欄都是 `--muted` 的顏色。
  - `responsive.spec.ts`：360 px、1280 px 的四柱表含運年標示與「約」的年份，不需水平捲動、字不超出格子；大運事件與三欄的透藏狀態不造成整頁捲動。
  - `a11y.spec.ts`、`content-scan.spec.ts`：掃描涵蓋展開的幾點幾分、大運事件與名詞說明。
  - 〔FR-067、FR-068、FR-089～FR-091；US4 #13、#14；US9 #1、#8、#11；US10 #12；SC-016～SC-018、SC-020、SC-032〕
- [x] T327 確認 Red：執行 T322～T326，記錄失敗數與原因。⛔

### 實作

- [x] T328 [US10] 新增 `frontend/src/components/bazi/eventText.ts` 與 `EventList.vue`（大運、流年共用的事件清單），`LiunianViewer.vue` 改用它們、加年份說明，並改「行運伏吟」的說明；`DayunTimeline.vue` 在選擇之下列出該步的事件（`ChartSections.vue` 傳入 `partialBasis`）。〔FR-062、FR-089〕
- [x] T329 [US4] 標示：`labels/codes.ts` 與 `labels/index.ts`（固定對照與閘門名稱）、`PillarsTable.vue`、`luckSelection.ts`、`BirthSummary.vue`、`ChartView.vue`、`ChartSections.vue`、`FiveElementDistribution.vue`、`TenGodCounts.vue`、`TenGodStatusTable.vue`、`CongEvaluation.vue`、`HuaqiEvaluation.vue`、`RelationsList.vue`；`TenGodStatusTable.vue` 說「計數為 0 也會成立」的註解已過時，一併更新。〔FR-058、FR-088、FR-090、FR-091〕
- [x] T330 [US9] 新增 `frontend/src/components/bazi/ExactClock.vue`，放進 `TimeFields` 的插槽；`ComparisonOptions.vue` 移除幾點幾分，`BirthForm.vue`、`PartialNotice.vue` 同步；更新 `frontend/tests/requirements-map.ts`；執行全部前端檢查與 E2E，記錄 Green 與既有斷言的修改。〔FR-056、FR-076、FR-077〕

## Phase 29：驗證與合併關卡（第二十輪）

- [x] T331 依 quickstart §5.9 以真實後端走查並看過 360 px 與 1280 px 截圖；重跑全部測試；更新 `verification-report.md`（SC-001、SC-006、SC-008、SC-015～SC-021、SC-023～SC-026、SC-029、SC-030、SC-032）；螢幕閱讀器沒有實測時，SC-017 的這部分寫明未驗證。再以 `sdd-review` 的 code、qa 角色獨立審查；修正後複審，直到沒有阻擋項。
- [x] T335 [US4] 修正 QA20-001：只有一張命盤的年份寫「約」時，並列的兩張四柱表差一行高。先於 `responsive.spec.ts` 寫失敗測試，再改 `PillarsTable.vue` 的年份樣式；文字不變。〔FR-090；ui-partial-candidates §6〕
- [x] T336 [US4] 修正 QA20-002：360 px 寬、只把文字放大到 200% 時，五行分數與十神透藏狀態表超出卡片。先於 `responsive.spec.ts` 寫失敗測試，再改 `ink.css`、`FiveElementDistribution.vue`、`TenGodStatusTable.vue`。〔FR-067、FR-068〕
- [x] T337 整理，不改行為：ui-partial-candidates §3 寫明表格裡的「無」不另改寫（CODE20-001）；測試檔的說明改寫現況（CODE20-002）；刪除不可能失敗的檢查（CODE20-003）與沒有作用的樣式。
- [x] T332 把 `95ea34b` 的兩份審查報告改名移入 `reviews/`，更新 plan 與 tasks 中指向該 commit 的說明，使刪除分支後仍查得到。〔專案負責人 2026-12-25 要求刪除分支〕
- [x] T333 🔒 合併第二十輪。專案負責人已於 2026-12-25 指示做完後合併（原文「先把這個分支需要做好的內容最好然後合併之後刪掉吧」）；T310、T331 完成且 CI 全部通過後才合併。⛔
- [x] T334 合併後刪除本機分支 `002-round18-pillar-shensha`（遠端沒有這個分支）。刪除前再確認 T332 的兩份報告已在 `main`。〔同上〕

依賴：T308 → T309 → T310 → T311～T315 → T316 → T317 → T318 → T319 → T320 → T321 → T322～T326 → T327 → T328、T329、T330 → T331（走查、審查）→ T335、T336、T337 → T331（複審）→ T333 → T334。T332 不依賴其他任務。

## 第二十輪需求追溯

| 需求 | 任務 |
|---|---|
| FR-014、FR-041（改寫） | T311、T312、T313、T317、T318 |
| FR-042（回歸） | T313、T314、T318 |
| FR-056、FR-076、FR-077（改寫） | T325、T326、T330 |
| FR-062（改寫） | T322、T328 |
| FR-088（改寫） | T324、T329 |
| FR-089 | T322、T326、T328 |
| FR-090 | T323、T326、T329、T335 |
| FR-091 | T324、T326、T329 |
| FR-037、FR-060 | T322 |
| FR-053～FR-055 | T315、T323 |
| FR-058、FR-059、FR-067、FR-068（回歸） | T324、T326、T336 |
| SC-001、SC-006、SC-008 | T312、T314、T315、T320 |
| SC-015～SC-021、SC-024～SC-026、SC-030 | T319、T321～T326、T330、T331 |
| SC-023、SC-029（改寫） | T314 |
| SC-032 | T311、T314、T322、T323、T326 |
| OD-30～OD-33 | T310 |
| US2 #3 | T311、T312 |
| US4 #2、#13、#14 | T322～T324、T326 |
| US9 #1、#8、#11 | T325、T326 |
| US10 #12 | T322、T326 |

## 第二十輪紀錄（實作時填寫；不得捏造）

- **範圍（2026-12-25）**：專案負責人問 `002-round18-pillar-shensha` 還剩什麼，得知剩下 `85da153` 自編的三項提案後，要求做完、合併、再刪除分支。文件由 `216e273` 起重新撰寫，沒有沿用半成品的文字、程式或測試。
- **T332（2026-12-25）**：`95ea34b` 的兩份報告改名為 `reviews/20261225-round18-draft-spec-review.md` 與 `reviews/20261225-round18-draft-spec-rereview.md`。檔首各加一段移入說明，其餘逐字不變。
- **T308（2026-12-25）**：獨立審查 PASS WITH WARNINGS，P2 三項、P3 四項，沒有阻擋項（`reviews/20261225-round20-spec-review.md`）。
- **T309（2026-12-25）**：SPEC20-001～007 修正後由同一角色複審，七項都已修正；另發現 P2 一項、P3 兩項，沒有阻擋項（`reviews/20261225-round20-spec-rereview.md`），同日修正，審查員說明不需再複審：
  - SPEC20-008：閘門 (g) 的名稱寫出只看年、日、時支。
  - SPEC20-009：T324 補列 `PillarsTable.spec.ts`。
  - SPEC20-010：US1 情境 5 的素材版本改為「見 FR-041」。
  - 兩點建議也採納：德秀貴人那一句寫明屬擴充項目；OD-33 寫明提案原為一整類項目。
- **T310（2026-12-25）**：專案負責人看過四項內容的摘要後，在三個選項中選「核准，照設計做（建議）」，核准 OD-30～OD-33 與素材 2.7.1。
  - 送核准時寫明造別不附生肖和舊分支的提案不同，以及舊分支的文件與第十九輪紀錄對「是否已核准」說法不一。另外兩個選項是「核准，但造別附生肖」與「只做藏而不透和幾點幾分」。
  - 螢幕閱讀器沿用第十九輪的決定不測，驗證報告寫明未驗證；送核准時已告知。
- **T321（2026-12-25）**：差異只有兩處說明文字（`is_hidden_only`、`material_version`）。為了讓頁面的測試能與後端同時撰寫，提前到 Phase 27 之前執行；它只依賴已凍結的契約。
- **契約補充（2026-12-25，撰寫 T325 時）**：ui-easy-input 有三處沒寫明，依既有行為補上，沒有新的行為：後端的時間錯誤也移動焦點（§3）；重複時刻的選擇排在幾點幾分之下（§3）；幾點幾分與對照選項同時有錯時兩處都展開，焦點在幾點幾分（§6.4，原本兩欄在同一區，展開一次就都看得到）。
- **T311～T316（Red，2026-12-25）**：產品碼未改時執行。
  - T311、T312、T313、T315：36 failed、474 passed，都是值不同，沒有匯入、型別或查找錯誤。原因是盤中沒有而同五行有根的十神仍算藏而不透（§18.1 的食神、偏財；甲日例的劫財；戊日例的劫財、傷官、偏財），以及版本仍是 `1.3.0`、`2.7.0`。庚日那一例沒有這種十神，改前就通過，記為回歸。
  - T314：新加的原始回應比對判定 534 筆中 494 筆不合（12 failed、17 errors、1 passed）。單獨執行還原步驟時 534 筆雜湊都與基準相同，記為回歸，不是 Red。
  - `VersionSummary.spec.ts`：2 failed、3 passed，原因是 fixture 的版本與摘要代碼仍是舊值。
- **T317～T319（2026-12-25）**：`structure.py` 只改一個判斷式，`rule_version.py` 只改兩個版本。28 份頁面 fixture 重新匯出，差異 150 處：`is_hidden_only` 由真改假 66 處（都是次數為 0 而有根的十神），規則版本、素材版本、摘要代碼各 28 處；沒有其他差異。新的預設摘要代碼 `a43e0fe3…` 由手寫的正規化 JSON 以 `sha256sum` 算出；同一方法可重現 `1.3.0` 的舊值。
- **T320（Green，2026-12-25）**：`ruff format --check`、`ruff check`、`pyright` 通過；unit 5,253 passed、1 skipped（只適用 POSIX 的權限測試），contract 485 passed，reference 1,678 passed、2 deselected（`exhaustive`），integration 430 passed。unit 的數字含下面新增的一例，由實作者跑完全部後另跑該檔。主對話另外重跑 `tests/unit/bazi`、相關的 contract 與 reference、fixture 漂移及基準比對：3,867 passed。
  - 新測試會失敗：在記憶體中換上六種寫錯的規則，每一種都有 4～7 個測試失敗。只比對雜湊時，漏掉「沒有出現的十神被標成藏而不透」；只做原始回應比對時，漏掉 `is_floating` 的錯誤，所以兩步都需要。
  - 既有斷言的修改：`DEMO_TEN_GODS` 的食神、偏財最後一欄改為 `False`；版本與摘要代碼的字面量改為新值；基準比對多一道原始回應的檢查。其他斷言不變。
  - 順帶修正第十九輪的疏漏：`test_rule_version.py` 有三個「少一項設定」的 JSON 仍寫 `"shensha_set":"core"`，和預設不同，所以就算摘要真的漏掉那一項設定，測試也會通過。已改為 `extended`，並加一個測試核對這八個 JSON 與預設只差所列的設定。
- **T322～T327（Red，2026-12-25）**：頁面程式未改時執行（`eventText.ts` 只有回傳空陣列的樁，讓測試能以斷言失敗）。主對話逐檔看過測試、手算核對預期值，並自行重跑。
  - 元件測試：T322～T324 共 93 failed、459 passed（14 檔）；T325 共 25 failed、232 passed（4 檔）。都是比對不符或找不到新元素，沒有匯入或收集錯誤。
  - E2E（T326）對另外建置的舊頁面執行：表單 13 failed、2 passed（通過的兩個沒有修改）；事件與標示 12 failed、3 passed（通過的沒有修改）。後者另用一份把 `chooseTime` 改回舊位置的暫時複本，否則會先停在找不到新欄位，看不到要測的行為。
  - T324 的「淡化」只指十神計數（FR-091、ui-content §10）；十神透藏狀態只加通根欄。
- **T328～T330（Green，2026-12-25）**：元件測試 1,445 passed（42 檔；第十九輪 1,349），E2E 156 passed（第十九輪 144），lint、format、typecheck、build 通過。lint 與 format 排除不進版控的 `frontend/tmp`。實作期間沒有修改測試。
  - 任務沒列到的檔案：`EventList.vue`，不另立元件就要把同一段標記寫四次；`styles/ink.css`，五行長條的名稱欄改為依內容加寬，才放得下「日主」；`CandidateCharts.vue` 只改註解。
  - 主對話看過 360、1280、1600 px 的截圖後修正兩處：1600 px 時候選命盤的「約 2033 起」換成兩行，使兩張四柱表差一行高；360 px 時名詞「子卯刑」被拆成兩行。
  - 新測試會失敗：把表單的程式改錯 14 處，元件測試抓到 13 處。抓不到的是「改選時辰時清掉沒填完的時間」，因為 jsdom 存不住填到一半的時間欄；由 `simplified.spec.ts` 在真實瀏覽器驗證。
  - 既有斷言的修改，都因規格改寫，筆數、次序與所屬不變：
    - 事件由只比對名稱改為比對整句新寫法（`LiunianViewer.spec.ts`、`flows.spec.ts`）。
    - 運年兩欄多了「陽木」等文字，標頭多了年份（`LiunianViewer.spec.ts`、`PillarsTable.spec.ts`）；帶 `e{n}` 的大字本身只有一個字，改為核對同一格裡有五行名稱。
    - 透藏狀態多一欄通根（`TenGodCounts.spec.ts`）；造別改為「陽男（乾造）」，三則名詞說明換新文字（`ChartView.spec.ts`、`PillarsTable.spec.ts`）。
    - 幾點幾分的位置、標題與展開的區塊，以及兩句提示（`birthTime.spec.ts`、`ComparisonOptions.spec.ts`、`PartialNotice.spec.ts`、`simplified.spec.ts`）。
- **T331 走查與獨立審查（2026-12-26）**：走查見 `verification-report.md` §16.3。code、qa 兩個角色都是 PASS，各有三項 P3，沒有阻擋項（`reviews/20261226-round20-code-review.md`、`reviews/20261226-round20-qa-review.md`）。主對話逐項核對後的處理：
  - CODE20-001：維持 FR-091 核准的「無」。同一張表的「沒有出現」「虛浮」「藏而不透」也只依已知的柱，標題下已有註記；只改通根一欄，同一列會有兩種寫法。ui-partial-candidates §3 補上這一點（T337）。
  - CODE20-002、CODE20-003：照建議修正（T337）。
  - QA20-001：屬實（T335）。走查只量了 1280、1600 px 兩種寬度，也沒有算一般捲軸占去的 15 px，所以沒有發現。
  - QA20-002：屬實（T336）。
  - QA20-003：不改。標題固定、收起不清掉已填的值，是已核准的契約（ui-easy-input §3）；要在標題旁顯示已填的時刻，須由專案負責人決定。
- **T335～T337（2026-12-26）**：
  - Red（對 `e664aa1` 的建置）：T335 在三種寬度的標頭高度差為 16.8、16.8、17.5 px。T336 的五行分佈與十神透藏狀態，內容寬 336、344 px，超過區塊的 298 px；整頁寬 375 px，超過 360 px。元件測試找不到可捲動的容器。
  - T335 只縮短年份裡的空格，文字與欄寬不變。T336 讓分數與「日主」在放不下時換行，十神透藏狀態表比照十神計數，放進可水平捲動的容器。正常字級下，320～1700 px 都沒有因此換行，各列長條仍等長。
  - Green：元件測試 1,446 passed（42 檔），E2E 158 passed，lint、format、typecheck、build 通過。後端只改一行測試說明，`ruff` 與該檔的 30 項通過。沒有修改既有斷言。
  - 主對話另以腳本量了兩張命盤並列的每一種頁面寬度（848～980、1235～1700 px）：細項收合時，Noto Sans TC、微軟正黑體、Arial 的列高差都是 0；數字特別寬的字型（以 Verdana 模擬）在部分寬度仍差一行，記入驗證報告 §16.4。
  - 實作者另外發現一個更早的問題：手機只放大文字到 200% 時，「大運」的起運文字被切掉。那裡的樣式在第二十輪沒有改過，記入 §16.4，不在本輪處理。
- **T331 複審（2026-12-26）**：由沒有參與第二十輪的另一個代理以 code、qa 兩個角色複審 `e664aa1..dd6ded2`，PASS，六項的修正或不改的理由都屬實（`reviews/20261226-round20-rereview.md`）。另有兩項 P3，都已處理；沒有改產品程式，所以不再複審：
  - QA20-004：T336 的測試只量 360 px，兩條換行規則少一條也不會失敗。已在同一個測試加量 320 px，各還原一條規則都會失敗。
  - QA20-005：「列高差是 0」只在細項收合時成立，紀錄漏寫條件。已更正本檔與驗證報告 §16.3、§16.4。
- **CI（2026-12-26，PR #12，`dd6ded2`）**：全部通過（`exhaustive` 與 `frontend-ci` 的 `deps` 略過）。Linux 上 unit 5,254、contract 485、reference 1,678、integration 430、元件測試 1,446、E2E 158，沒有重試。
- **T333（2026-12-26）**：T310、T331 已完成，最後的 `e4634da` 在 CI 全部通過，測試數量與上一項相同。依專案負責人 2026-12-25 的指示合併，合併 commit `3bbbbb2`。
- **T334（2026-12-26）**：先確認 T332 的兩份報告已在 `main`，再刪除本機分支 `002-round18-pillar-shensha`。刪除時最後的 commit 是 `85da153`；遠端沒有這個分支。

---

# 第二十一輪任務（2026-12-26）

依據 plan v1.7.0「第二十一輪增補」、research R-45、[contracts/ui-easy-input.md](./contracts/ui-easy-input.md) §3、[contracts/ui-partial-candidates.md](./contracts/ui-partial-candidates.md) §6。格式、Red 認定與 🔒⛔ 規則沿用第十六輪。

- 只改頁面的呈現。後端、契約、型別、頁面 fixture 與命盤數值不變。
- 預期值取自 spec 的情境與合約；`MUST NOT` 執行程式後抄結果。
- 測試只用素材 §18.1、spec 既有案例與合成日期（1982-02-04、1984-01-06，時辰不詳、台北；2006-11-15 10:30、台北、女；2024-02-19 午時、台北、男）。
- 不改 003 的分支改過的檔案（`BaziPage.vue`、`main.ts`、`playwright.config.ts`、`eslint.config.ts` 等）；確有必要時先記錄原因。

## Phase 30：設計審查（第二十一輪）

- [x] T338 以 `sdd-review` 的 spec 角色獨立審查第二十一輪的文件。重點：三項是否只改呈現；和已核准的條文（標題固定、收起不清值、日期時間不拆開、區塊對齊）有沒有衝突；情境能不能測。報告寫入 `reviews/<YYYYMMDD>-round21-spec-review.md`。有阻擋項就修正後複審。⛔ 未通過不得開始 Phase 31。

## Phase 31：US4、US5、US9 - 頁面呈現（Priority: P4、P5、P9）

**Goal**: 收合時看得到已填的時刻；並列的四柱表逐列同高；放大文字時不切字。
**Independent Test**: T339～T341 全綠，既有測試不改斷言也全綠。

### 測試（先寫，確認 Red）⚠️

- [x] T339 [P] [US9] 已填的時刻（`frontend/tests/component/birthTime.spec.ts`、`frontend/tests/e2e/simplified.spec.ts`）：填 14:35 後收起，標題旁寫「已填 14:35」；再展開、改選時辰後不寫；沒有填時標題只有「知道幾點幾分？（選填）」。只填一部分時不寫，在真實瀏覽器測（jsdom 存不住填到一半的時間欄）。展開或收合不發請求。〔FR-076；US9 #12；ui-easy-input §3〕
- [x] T340 [US5] 逐列同高（`frontend/tests/e2e/responsive.spec.ts`）：1982-02-04 與 1984-01-06、時辰不詳、台北、男。〔FR-060；US5 #10；ui-partial-candidates §6〕
  - 並列（880、1265、1535 px）：都收合、只展開一張、都展開時，兩張都有的列上緣與高度相差不到 1 px。
  - 只打開一張的「四柱名詞說明」：各列高度仍相同（上緣不比）。
  - 內容變矮：收起細項、關掉兩張的「顯示大運與流年」、文字放大到 200% 再縮回，表高都和重新排列（視窗寬度改變再改回）的結果相同；收起細項與文字縮回後，也和操作前相同。
  - 依序排列（600 px）：1982-02-04 兩張的「落空亡」維持各自的高度；由並列縮窄而來時也是。
  - 從候選命盤改排另一個生日：沒有頁面錯誤（實作審查 QA21-003 補上）。
- [x] T341 [US4] 放大文字（`frontend/tests/e2e/responsive.spec.ts`）：§18.1、時辰不詳、2024-02-04 候選三種命盤展開全部區塊，各選第一步大運與交運的那一年，文字 1、1.5 與 2 倍，寬度 320、340、360、375、768、1280 px：資料格的文字不超出自己的格子，也不被外框裁掉；日期時間與年齡只在格子占滿一整列、仍放不下時才換行，流年未定段的起訖時刻也是；整頁沒有水平捲動。整頁的日期時間，一整行放得下就寫在一行，放不下就斷在日期與時刻之間，連日期都放不下的不算。字寬隨系統而不同，寬度都由測試當場量。平常字級另外檢查：
  - 2006-11-15 10:30、台北、女（首步交運的日期較寬）：格子最窄的 345～356 px 逐一檢查，加上 1212 px。其中至少有一種寬度放得下而剩不到 2 px，否則測試失敗。
  - 2024-02-04 候選的說明句（375、393、412、430、450 px），以及 2024-02-19 午時的命宮標題（360、375 px）。
  - 平常字級、交運年、較寬的日期與整頁的日期時間，由實作審查與 Linux 的 CI 補上（CODE21-001、CODE21-002、QA21-001、QA21-002、QA21-005）。〔FR-067、FR-068；US4 #15；ui-partial-candidates §6〕

T340、T341 改同一個檔案，由同一人依序修改；T339 可平行。

- [x] T342 確認 Red：執行 T339～T341，記錄失敗數與原因。⛔

### 實作

- [x] T343 [US9] `ExactClock.vue`：收合而且填好時，標題旁加「已填 {HH:MM}」。〔FR-076〕
- [x] T344 [US5] 新增 `useEqualRows.ts`，`CandidateCharts.vue` 使用它；`frontend/tests/component/setup.ts` 補上 jsdom 沒有的 `ResizeObserver`，由 `frontend/vite.config.ts` 載入。`ChartSections.vue` 在「全部展開」「全部收起」捲動之前先通知它調整一次（實作時補上，見紀錄）。〔FR-060〕
- [x] T345 [US4] 資料格的換行與欄寬：`ink.css`、`DayunTimeline.vue`、`BirthSummary.vue`、`RangeText.vue`、`VersionSummary.vue`；流年的起訖時刻：`LiunianViewer.vue`（實作審查 QA21-002、CODE21-002 補上）；候選命盤的說明句與命宮標題的日期時間：`CandidateCharts.vue`、`AuxiliaryPillars.vue`（CODE21-002 補上）。更新 `frontend/tests/requirements-map.ts`；執行全部前端檢查與 E2E，記錄 Green。〔FR-067、FR-068〕

## Phase 32：驗證與合併關卡（第二十一輪）

- [x] T346 驗證：依 quickstart §5.10 走查並看過截圖；以改前與改後的建置比對平常字級的版面（並列時四柱表的列高，以及因此下移的內容除外）；重跑全部前端測試；更新 `verification-report.md`，並更正 §16.4 對放大文字範圍的說明。再以 `sdd-review` 的 code、qa 角色獨立審查；有阻擋項就修正後複審。
- [x] T347 🔒 專案負責人確認 OD-34～OD-36 並核准合併。T346 完成且 CI 全部通過後才合併。⛔

依賴：T338 → T339～T341 → T342 → T343、T344、T345 → T346 → T347。

## 第二十一輪需求追溯

| 需求 | 任務 |
|---|---|
| FR-060（改寫） | T340、T344 |
| FR-067（改寫） | T341、T345 |
| FR-068（回歸） | T341、T345 |
| FR-076（改寫） | T339、T343 |
| SC-033 | T339～T341 |
| SC-015、SC-017～SC-019（回歸） | T345、T346 |
| OD-34～OD-36 | T347 |
| US4 #15 | T341 |
| US5 #10 | T340 |
| US9 #12 | T339 |

## 第二十一輪紀錄（實作時填寫；不得捏造）

- **範圍（2026-12-26）**：專案負責人看過第二十輪留下的三個小問題後，要求一起處理（原文「3個問題憶起處理吧」）。QA20-003 當時記為「須由專案負責人決定」，這次的要求就是決定。
- **T338（2026-12-26）**：獨立審查 PASS WITH WARNINGS，P2 三項、P3 三項、待確認一項，沒有阻擋項（`reviews/20261226-round21-spec-review.md`）。主對話逐項核對後的處理：
  - SPEC21-001：屬實。兩列都設高度時，內容變矮不會重新量。改為只撐高較矮的列、逐列觀察（R-45），T340 加三種變矮的情況。改後的做法在 6 組命盤與寬度試做，每組 14 個操作都同高，沒有留下舊的高度。
  - SPEC21-002：屬實。改以兩張命盤的上緣判斷並列；US5 #10 與 T340 加上只打開一張名詞說明的情況。
  - SPEC21-003～006：照建議修正。
  - SPEC21-007：專案負責人看到的說明只有問題，沒有做法。三條新條文就是「不再有這三個問題」，依專案負責人的要求寫入；做法在分支上實作後，連同實際畫面於 T347 確認，確認前不合併。
- **T339～T342（2026-12-26）**：測試由實作代理撰寫，主對話審查。改產品程式之前執行，都因為預期的原因失敗：
  - T339：元件測試 3 failed、60 passed，E2E 2 failed。標題旁沒有「已填 14:35」。
  - T340：E2E 5 failed。只展開一張時「藏干」不同高；都展開後，「落空亡」或「藏干」以下的列錯開。
  - T341：E2E 3 failed，三種命盤都有被切掉的文字，例如「7 歲 3 個月 11 天」「1997-08-26 18:00」。
  - 主對話另以 `dc832db` 的建置執行這 10 項 E2E，也全部失敗。
- **T343～T345（2026-12-26）**：主對話重跑，元件測試 1,450 passed（42 檔），E2E 168 passed，型別、lint、格式與建置都通過。既有測試沒有改斷言。
- **實作時發現**：列高原本等到下一次畫面更新才調整，「全部展開」「全部收起」卻在按下後馬上依按鈕的位置捲動。1280 px 的候選命盤按「全部收起」後，按鈕又上移 51 px，落在固定的標題底下，既有的 `content.spec.ts`（QA18-001）因此失敗。沒有放寬測試，改成捲動之前先調整一次（R-45）。
- **T346（2026-12-26）**：獨立的 code、qa 審查 PASS WITH WARNINGS，P2 三項、P3 兩項，沒有阻擋項（`reviews/20261226-round21-code-qa-review.md`）。主對話自己重現 CODE21-001 與 QA21-002，數字相同。處理：
  - CODE21-001：屬實，本輪造成。寬度上限由 14 px 改為整個右側內距 16 px（R-45）。
  - QA21-001：T341 加上平常字級，另加一張日期較寬的命盤；修正前兩種寬度都失敗。
  - QA21-002：屬實，改前就有。起訖時刻改為放不下才換行；T341 固定選交運的那一年，結果不隨執行的年份改變。
  - QA21-003：加一項 E2E，從候選命盤改排另一個生日；暫時拿掉卸載時的清理後會失敗。
  - QA21-004：屬實。主對話重新量過，最長的選項在 320 px 從 1.25 倍就放不下，寫進驗證報告 §17.5。
  - 主對話看截圖時發現，起訖時刻換行後，清單的編號落在第二行旁邊；加上 `vertical-align: top` 後對齊第一行。
  - 修正後重跑：元件測試 1,450 passed，E2E 170 passed，型別、lint、格式與建置都通過。
- **Linux 的 CI（2026-12-26，PR #14，`2cb5be9`）**：`frontend` 1 failed、169 passed。「較寬的日期也寫在一行」在 346、1212 px 都失敗；之後的依賴稽核與映像掃描因此沒有執行。原因：Linux 的 Chromium 把字寬取成整數，這個日期要 127 px，最窄的格子放得下 124 px。畫面沒有切字，是測試寫死了只在 Windows 成立的結果（R-45）。
- **T346 複審（2026-12-26，`2cb5be9`）**：PASS WITH WARNINGS，首輪五項都已修正；新的 P2 一項、P3 兩項，沒有阻擋項（`reviews/20261226-round21-rereview.md`）。處理：
  - QA21-005（上一項的測試）：改為當場量字寬，檢查「放得下就寫在一行」，寬度逐一檢查。寬度上限改回 14 px 時會失敗。
  - CODE21-002：屬實，改前就有。審查者找到候選命盤的說明句與已確定的流年時段；主對話掃過整頁的日期，又找到命宮的節氣標題。日期時間改用同一條規則（R-45），三處都不再拆開。
  - QA21-006：屬實，補進驗證報告 §17.5。
  - 實作時發現，「（」寫在日期時間的元素外面會單獨留在行末；改為寫在裡面。命宮標題在 Windows 的 389～396 px 因此由一行變成兩行，斷在括號前（驗證報告 §17.4）。
  - 主對話發現自己的版面比對少了一種情況：標為「太陽時間」的命盤只改了經度，沒有打開真太陽時。改正後重新比對，沒有計畫外的差異（驗證報告 §17.4）。
  - 修正後重跑（`1745b78`）：元件測試 1,450 passed，E2E 在 Windows 與 Linux 都是 172 passed，型別、lint、格式與建置都通過。
- **T346 最後複審（2026-12-27，`5f83c1a`）**：PASS，前一次的三項都已修正；新的 P3 三項，不擋合併（`reviews/20261227-round21-final-review.md`）。處理：
  - QA21-007：屬實。1,226 種是格寬會變的寬度數，資料列的高度只有 404 種會變。主對話重新量過，更正 R-45 與驗證報告 §17.5；「真太陽時」一格仍留到以後。
  - CODE21-003：屬實，改前就有。只補文件（契約 §6、R-45、驗證報告 §17.4 與 §17.5），和「真太陽時」一格一起留到以後。
  - QA21-008：屬實。plan 的例外補上命宮標題由一行變兩行；OD-36 改為指向那份清單。
- **CI（2026-12-27，PR #14，`5f83c1a`）**：全部通過，E2E 172 passed（Linux），上次沒有執行到的依賴稽核與映像掃描也通過。之後的提交只改文件，合併前同樣要等 CI 全部通過。
- **T347（2026-12-27）**：主對話列出三項的做法、另外修好的、還沒處理的與沒有測試的，並附改前與改後的對照頁。專案負責人回覆「同意 合併吧」，確認 OD-34～OD-36 並核准合併 PR #14。

---

# 第二十二輪任務（2026-12-28）

依據 plan v1.8.0「第二十二輪增補」、research R-46、[contracts/python-interface.md](./contracts/python-interface.md) §13、[contracts/ui-easy-input.md](./contracts/ui-easy-input.md) §6.3。格式、Red 認定與 🔒⛔ 規則沿用第十六輪。

- 只改血刃的預設與相關文字。查法、對照表、註記代碼、API 欄位與其他神煞不變。
- 預期值取自素材 §11.4 的表與 spec 的情境；`MUST NOT` 執行程式後抄結果。版本摘要的雜湊由測試中的字面 JSON 以獨立工具計算。
- 測試只用素材 §18.1、spec 既有案例與合成日期。
- 不動 003 的工作目錄與分支。

## Phase 33：設計審查（第二十二輪）

- [x] T348 以 `sdd-review` 的 spec 角色獨立審查第二十二輪的文件（素材 2.9.0、spec、plan、research、data-model、contracts、quickstart、tasks）。重點：預設改變後，還有沒有條文、情境或數量沒有跟著改；月支版的既有條文是否都保留。報告寫入 `reviews/20261228-round22-spec-review.md`。有阻擋項就修正後複審。⛔ 未通過不得開始 Phase 34。

## Phase 34：US2、US7 - 血刃的預設（Priority: P2、P7）

**Goal**: 沒有指定查法時，血刃看年支；仍可改回月支版。
**Independent Test**: §18.1 示範命盤用預設設定時，血刃成立於日支；改為月支通行版時沒有血刃，其餘神煞相同。

### 測試（先寫，確認 Red）⚠️

- [x] T349 [P] [US2] 後端（`backend/tests/`）。〔FR-022、FR-040～FR-042；SC-001、SC-002、SC-023、SC-029；US2 #9～#14〕
  - 預設與版本：`unit/bazi/test_settings.py`、`test_chart_meta.py`、`test_rule_version.py`（字面 JSON、摘要、`xueren_method` 的案例改為月支版）、`test_chart_invariants.py`、`test_public_interface.py`、`test_structure.py`、`contract/test_contract_bazi_chart.py`、`contract/test_contract_bazi_settings.py`（預設不是第一個列舉值，比照 `shensha_set` 列為例外）。
  - 情境：`reference/bazi_material_cases.py` 與 `test_bazi_fixture_provenance.py`（US2 #9、#10、#11、#13）、`unit/bazi/test_shensha_extended.py`、`test_settings_effects.py`。`test_shensha_extended.py` 檢查核心集不受擴充設定影響的那一項，「非預設值」改用月支版，否則對血刃不再檢查任何東西。
  - 新增：年柱無法判定、月柱已知時，預設設定不列血刃命中與旗標（R-46）；`contracts/openapi.json` 中 `xueren_method` 的說明寫的預設，與 `BaziRuleSettings` 的預設相同，素材版本的說明與 `BAZI_MATERIAL_VERSION` 相同。
  - 回歸（實作前就會通過，不算 Red）：`integration/test_bazi_round15_baseline.py` 送出時帶 `month_branch_common`；明確指定月支版的 12 月支與 US2 #12；US2 #14。
- [x] T350 [P] [US7] 前端（`frontend/tests/`）。〔FR-040、FR-055、FR-065、FR-077；US4 #1、#11〕
  - `component/ExpertSettings.spec.ts`：選項次序與預設、改成月柱、改回預設；`setValue` 那一項改用月支版。`component/VersionSummary.spec.ts` 的顯示。
  - `component/PillarsTable.spec.ts`、`component/ShenshaList.spec.ts`、`e2e/flows.spec.ts`：§18.1 多一項血刃，附查法版本與中性說明，呈現和其他神煞相同；改成月柱只送出一次請求，血刃消失。
- [x] T351 確認 Red：執行 T349、T350，記錄失敗數與原因，並列出哪些是回歸。⛔

### 實作

- [x] T352 [US2] `settings.py` 的預設、`rule_version.py` 的兩個版本；以 `gen:api` 產生 `schema.gen.ts`（`contracts/openapi.json` 是手寫契約，兩處說明已在設計階段改好）；以匯出腳本重新產生頁面 fixture，確認差異只有血刃、`xueren_method`、兩個版本號與版本摘要；再執行全部後端檢查。
- [x] T353 [US7] `schoolSettings.ts` 的預設、`ExpertSettings.vue` 的選項次序；執行全部前端檢查與 E2E。

## Phase 35：驗證與合併關卡（第二十二輪）

- [x] T354 依 quickstart §5.11 走查；更新 `verification-report.md`。
- [x] T355 以 `sdd-review` 的 code、qa 角色獨立審查；有阻擋項就修正後複審。
- [x] T356 🔒 專案負責人核准合併。T355 完成且 CI 全部通過後才合併；和 003 的合併次序一起確認。⛔（2026-12-29：負責人答覆「可以 等她和病好後 你接著合併」，次序定為 003 先；003 以 PR #15 送出，合併後本分支再併入一次並重測。PR #16 的 CI 全部通過後，同日合併到 `main`。）

依賴：T348 → T349、T350 → T351 → T352 → T353 → T354 → T355 → T356。

## 第二十二輪需求追溯

| 需求 | 任務 |
|---|---|
| FR-022、FR-040（改寫） | T349、T350、T352、T353 |
| FR-041、FR-042（版本） | T349、T352 |
| FR-037、FR-038（年柱無法判定） | T349 |
| FR-053、FR-054（契約說明） | T349、T352 |
| FR-055、FR-065、FR-077（回歸） | T350、T353 |
| US2 #9～#14 | T349 |
| US4 #1、#11 | T350、T353 |
| SC-001、SC-002、SC-023、SC-029 | T349、T352 |
| OD-37 | T348、T356 |

## 第二十二輪紀錄（實作時填寫；不得捏造）

- **範圍（2026-12-28）**：主對話問「命盤頁的血刃要不要改成看出生年？」，並建議先不動。專案負責人答覆「改了吧 不然又要拖」。提問時寫「預設的月支版在素材裡沒寫古書出處」，並不正確：素材 §11.4 寫明源自《千金要方》血忌表，也寫了選它當預設是為了和問真一致。主對話發現後立即更正並告知專案負責人，再照要求進行。
- **T348（2026-12-28）**：獨立審查 PASS WITH WARNINGS，P2 七項、P3 一項，沒有阻擋項（`reviews/20261228-round22-spec-review.md`）。主對話逐項核對，全部屬實，處理如下。修正後沒有再送複審。
  - SPEC22-001：US4 #1 改為 7 項，US4 #11 加上血刃；素材的影響清單與追溯表補上。
  - SPEC22-002：SC-023、SC-029、R-24 與 quickstart 補上本輪的比對方式。
  - SPEC22-003：R-46 原寫「標為無法判定」，與程式不符，改為現況；Edge Cases 補上只看年支的項目；T349 加一例。
  - SPEC22-004：`openapi.json` 是手寫契約，兩處說明直接改好；T349 加檢查，避免以後漏改。
  - SPEC22-005：匯出 fixture 移到 T352 執行後端檢查之前。
  - SPEC22-006：T349、T350 逐檔列出，並寫明哪些是回歸。
  - SPEC22-007：plan 寫明合併規則，重疊檔案改列實際的範圍。
  - SPEC22-008：補檢核紀錄；草稿和本輪文件一起提交。
- **T349～T351（2026-12-28，實作代理執行）**：產品程式未動時，後端 70 失敗、5,804 通過（`unit/bazi`、`reference`、`contract`、`integration`）；元件測試 4 個檔案 10 失敗、101 通過。原因都是預設值、兩個版本號、版本摘要、血刃命中或選項次序仍為舊值。
  - 實作前就通過的回歸：第十五輪基準（明確帶月支版）、月支版全表與 US2 #12、#14、#13 後半、只有月柱的部分命盤、核心集不輸出、fixture 一致性。
  - E2E 沒有在實作前先跑 Red。
- **T352、T353（2026-12-28）**：產品程式只改 `settings.py`、`rule_version.py`、`schoolSettings.ts`、`ExpertSettings.vue`；`schema.gen.ts` 由 `gen:api` 產生，差異只有兩處說明。
  - 28 份頁面 fixture 重新匯出。主對話另外逐份比對：扣除血刃、`xueren_method`、兩個版本號與版本摘要後完全相同；血刃有變的 12 份（8 份多出命中、3 份命中消失、1 份多出落在本柱的旗標）。
  - T350 沒列的 `e2e/responsive.spec.ts` 只改測試名稱（日柱 10 筆改為 11 筆），斷言不變。
- **T354（2026-12-28）**：主對話重跑全部檢查並走查 quickstart §5.11，結果見 `verification-report.md` 第 18 節。
- **T355（2026-12-28）**：獨立審查 PASS，P3 兩項（`reviews/20261228-round22-code-qa-review.md`）。主對話核對屬實並修正：SC-002 的證據改指 `unit/bazi/test_shensha_extended.py`；本輪改寫的三個 US2 案例，來源版本改為第二十二輪。

# 第二十三輪任務（2026-12-28）

依據 plan v1.9.0「第二十三輪增補」、research R-47、[contracts/ui-content.md](./contracts/ui-content.md) §11、[contracts/shensha-notes.json](./contracts/shensha-notes.json)。格式、Red 認定與 🔒⛔ 沿用第十六輪的規則。前提：第二十二輪已實作（示範命盤含血刃）。

## Phase 36：設計審查（第二十三輪）

- [x] T357 以 `sdd-review` 的 spec 角色獨立審查第二十三輪的文件。重點：FR-065 放寬後和 FR-024、FR-047、FR-059、SC-021 有沒有矛盾；40 項文字是否符合 FR-092 與憲法原則 VI；版面規則能不能直接寫成測試。結果寫進 `reviews/`。🔒⛔

## Phase 37：測試與實作（第二十三輪）

### 測試先行 🔒

- [x] T358 [P] [US4] 〔FR-092；SC-021、SC-034；憲法原則 VI〕
  - 後端 `backend/tests/contract/test_shensha_notes_redlines.py`：讀 `contracts/shensha-notes.json` 與 `shensha-notes-rules.json`；代碼與 openapi 的 `ShenshaCode` 相同、六段都不是空的；`intro` 與每一句都沒有違規；例外都有用到；必備句子與出處種類齊全；每句對照句都被自己那一類抓到；規則涵蓋 `content-scan.spec.ts` 的詞彙。文字在設計階段已定，所以前述檢查實作前就會通過，記為回歸；Red 以對照句先用空的檢查函式證明。
  - 前端 `component/shenshaNotesText.spec.ts`：40 項與開頭文字和 JSON 逐字相同。
- [x] T359 [P] [US4] `frontend/tests/component/ShenshaNotes.spec.ts` 與 `PillarsTable.spec.ts`：同一代碼合併、柱位次序、四段排序（示範命盤的華蓋、將星只落在本柱，排在核心集命中之後、擴充集之前）、沒有項目時不渲染、部分命盤與候選命盤、預設收合、按「全部展開」後仍收合、重新排盤後收合、不發請求、樣式一致；性別與四柱不同時文字相同。`requirements-map.ts` 加上 FR-092。〔FR-065、FR-074、FR-092；US4 #16、#17〕
- [x] T360 [US4] E2E：`flows.spec.ts` 加 US4 #16～#18（鍵盤、320／360／1280 px、並列的候選命盤、200% 文字、標題列至少 44 px）；`content-scan.spec.ts` 的恐慌用語掃描加上新區塊，並先點開全部說明。`support.ts` 的 `expandAll` 會直接打開每個 `<details>`，所以 SC-034「全部展開後仍收合」`MUST` 用頁面上的按鈕測。〔SC-021、SC-034〕
- [x] T361 先建空殼（`labels/shenshaNotes.ts`、`ShenshaNotes.vue` 只有型別與 props），再執行 T358～T360，記錄失敗數、原因與回歸項目。⛔

### 實作

- [x] T362 [US4] `labels/shenshaNotes.ts`、`ShenshaNotes.vue`、`PillarsTable.vue`；執行全部後端與前端檢查與 E2E；依 [quickstart.md](./quickstart.md) §5.12 走查並記錄。

## Phase 38：驗證與合併關卡（第二十三輪）

- [x] T363 以 `sdd-review` 的 code 與 qa 角色獨立審查實作，並逐項讀過 40 項文字的語氣與條件；結果寫進 `reviews/`，修正後更新 `verification-report.md`。🔒⛔
- [x] T364 003 合併後：T358 的後端測試加跑 003 的共用紅線檢查，並核對 AI 解讀提到神煞時的用語。本輪的後端檢查已由 T358 完成，所以這一項不阻擋合併。
- [x] T365 專案負責人核准 OD-38 的內容、確認 OD-39，並核准合併。前提：T358 的後端紅線檢查通過。🔒⛔（2026-12-29：OD-38 的內容與 OD-40 的免責聲明已核准；OD-39 依憲法 3.0.0 的「系統固定文字」條文處理；合併由負責人答覆「可以 等她和病好後 你接著合併」核准。PR #16 的 CI 全部通過後，同日合併到 `main`。）

**依賴**：T357 → T358～T360 → T361 → T362 → T363 → T365。

## 第二十三輪需求追溯

| 需求 | 任務 |
|---|---|
| FR-024、FR-087（寫明範圍；後端結果不變） | 既有的後端測試回歸（T362 執行全部） |
| FR-047、FR-055、FR-058、FR-059、FR-065（改寫） | T358、T359 |
| FR-074（收合） | T359、T360 |
| FR-092 | T358～T360、T362 |
| US4 #16～#18 | T359、T360 |
| SC-021、SC-030（改寫）、SC-034 | T358～T360 |
| 憲法原則 VI（後端紅線檢查）、OD-39 | T358、T364、T365 |
| OD-38 | T357、T365 |
| OD-40 | T358、T365 |

## 第二十三輪紀錄（實作時填寫；不得捏造）

- **範圍（2026-12-28）**：主對話把 40 項初稿的重點與血刃全文給專案負責人看，並建議「點開才顯示」。專案負責人先要求「讓agy跟codex也去驗證」，再答覆「可以 驗證完就接著改規格 用點開才顯示」。驗證後 40 項全部重寫，重寫後的內容當時還沒有給專案負責人看過，核准情形見本節最後一項。
- **T357 首次審查（2026-12-28）**：FAIL，P1 一項、P2 九項、P3 四項（`reviews/20261228-round23-spec-review.md`）。主對話逐項核對，全部屬實，處理如下，等待複審。
  - SPEC23-001：後端紅線檢查移到本輪（T358），列為合併的前提；是否符合「於呈現前」列為 OD-39，請負責人確認。
  - SPEC23-002：新增 `contracts/shensha-notes-rules.json`，列出詞彙、逐句例外、必備句子、出處種類與對照句。
  - SPEC23-003：排序改成四段，FR-092 與 ui-content §11 一致；範例的柱位改正。
  - SPEC23-004、005：六甲空亡與「落空亡」的差別、天喜的篇名改正。
  - SPEC23-006：FR-024、FR-055、FR-058、FR-087 與 ui-content §3 補上。
  - SPEC23-007：補列 `content-scan.spec.ts`、`requirements-map.ts`、空殼與走查。
  - SPEC23-008：刪掉保留開合的規則，重新排盤一律收合；寬度寫明是容器寬度；44 px 與窄版列入 E2E。
  - SPEC23-009～013：條件寫具體、「本身有力量」改為神煞落在有力的位置、斷言改為可能、補上「預設」與必備句子；開頭加上「本站沒有判斷條件是否成立」，並解釋沖、剋與空亡。
  - SPEC23-014：中性說明的涵蓋方式、天官的例子與驗證輪數改正。
- **T357 複審（2026-12-28）**：PASS WITH WARNINGS，P2 三項、P3 兩項，沒有阻擋項（`reviews/20261228-round23-spec-review-2.md`）。審查者認為可以開始 T358～T362，OD-39 必須在合併前答覆。處理如下，沒有再送複審，T363 會再看一次。
  - SPEC23-015：開頭拿掉「解讀」；規則檔補上 SC-020 的詞彙。
  - SPEC23-016：補上投資、商品與老師、科學或通靈、就醫四類，並加寬時間、死亡、疾病、婚姻與斷言的樣式；對照句增為 30 句。
  - SPEC23-017：FR-092 的「可能」限定在不好的一面；華蓋、魁罡、羊刃、桃花補上。
  - SPEC23-018：R-47 與 OD-39 附上 003 憲法 3.0.0 的條文；改字時版本加一並重新送核准。
  - SPEC23-019：學堂、德秀、天官的條件寫清楚；規則檔寫明切句方式；追溯表與 quickstart 補正。
- **T358～T361（2026-12-28，實作代理執行）**：
  - 後端紅線測試先用空的檢查函式執行：33 失敗、8 通過。失敗的是對照句 30、例外 1、與頁面掃描詞彙的涵蓋 2；補上檢查後 41 項全過。
  - 元件：71 失敗、1,451 通過，都是斷言失敗（`ShenshaNotes` 64、`PillarsTable` 4、文字 2、需求對照表 1）；原有測試沒有失敗。
  - E2E 只跑相關的 15 項：11 失敗（區塊不存在），4 項原有測試通過。其中 1 項起初是逾時，補上斷言後重跑為斷言失敗。
- **T362（2026-12-28）**：新增 `labels/shenshaNotes.ts`、`ShenshaNotes.vue`，`PillarsTable.vue` 放入新元件。後端產品程式與 API 沒有改動。
  - 第一次完整 E2E 有 2 項失敗：360 px、文字兩倍時，一行文字超出區塊 8 px，原因是沿用的 `text-wrap: pretty`。改為 `wrap` 後全過。
  - 不在計畫清單的檔案：`e2e/responsive.spec.ts` 的名詞說明選擇器縮小到 `.pillars-tools`（頁面多了其他 `<details>`），預期不變；三個版面函式移到 `e2e/support.ts` 共用；`component/requirements-map.spec.ts` 加一項。
  - 主對話讀過產品與測試的差異並重跑全部檢查，結果見 `verification-report.md` 第 19 節。
- **T363（2026-12-28～29）**：獨立審查 PASS WITH WARNINGS，P2 兩項、P3 四項，沒有阻擋項（`reviews/20261228-round23-code-qa-review.md`）。主對話核對後全部修正，沒有再送獨立複審。
  - R23-001：後端測試寫死 15 個類別、各類的重要詞、必備項目與 5 筆例外，規則檔改鬆就會失敗。
  - R23-002：八項「好的一面」補上「象徵」或「書上說」；主對話另外補上將星。桃花的外表依《三命通會》卷二〈論咸池〉「生旺則美容儀」。JSON 版本升為 2。
  - R23-003：測試記下版本與內容雜湊，文字變了而版本沒變就失敗。
  - R23-004：補上常見說法；比對前去掉空白、換行與零寬字元；對照句增為 39 句。
  - R23-005：「正對面」與「合」補上解釋。
  - R23-006：區塊寬 15em 以上用 `text-wrap: pretty`，更窄（多半是放大文字時）用 `wrap`。360 px 末行只剩一兩字的段落由 13 段變 0 段，1280 px 由 2 段變 0 段。
  - 審查者的暫存副本曾共用 `frontend/node_modules`，套件連結一度改指暫存區，審查者以 `--frozen-lockfile --offline` 還原。主對話確認 661 個連結都在專案內、沒有斷掉，鎖定檔沒有變動。
- **OD-38（2026-12-29）**：主對話提供預覽頁（1280 與 360 px 的截圖、40 項全文）並請專案負責人確認畫面與文字，答覆「感覺不錯 先這樣吧」。OD-38 的內容核准，並同意把第二十二、二十三輪一起提交到本機分支。這不包含合併；OD-39 與合併核准（T356、T365）當時仍待答覆。
- **合併核准（2026-12-29）**：主對話說明 003 先合併時，OD-39 依 003 的憲法 3.0.0 處理，不必另外決定；專案負責人答覆「可以 等她和病好後 你接著合併」。同一天 003 合併到本機的 `main`（`99ec2e3`），本分支隨即併入。
- **併入 `main`（2026-12-29）**：44 個檔案衝突，都是兩邊各自改了版本號或在同一處加了說明。
  - 依 plan 第二十二輪「風險」的合併規則：素材另取 `2.10.0`（`2.8.0` 與 `2.9.0` 的合併，沒有新的規則），刪掉「不含 2.8.0」那一句；`python-interface.md` 的第二十二輪順延為 §13。八字規則版本維持 `1.5.0`。
  - 型別與 28 份頁面 fixture 重新產生。和第二十二輪相比，fixture 只差素材版本；`explain.gen.ts` 的血刃預設說明跟著改變。
- **T364（2026-12-29）**：後端測試加跑 003 的 `find_redlines`，逐句與整項各一次，只剩兩處篇名〈論劫煞亡神〉的誤判，寫成測試裡的兩筆例外；例外消失時測試也會失敗。AI 提示詞可以使用的神煞意象逐項對照過，和 40 項說明沒有矛盾，提示詞沒有修改。
- **003 的評估題目（2026-12-29）**：依合併規則，用兩種血刃預設替 003 的 21 張評估命盤各算一次交給 AI 的事實。7 張有變，都只有血刃不同：`generated-5` 少三筆，`generated-3`、`generated-13` 多兩筆，`other` 由日柱換到時柱，`two_candidates`、`generated-1`、`generated-17` 也有增減。404 題中有 177 題用到其中 6 張，沒有一題的題目提到血刃。提示詞規定血刃只能說是傳統的名稱，解讀規則也不用它，所以不重跑付費評估；003 評估報告裡的事實是舊預設的結果。
- **合併的獨立審查（2026-12-29）**：PASS WITH WARNINGS，P2 兩項、P3 兩項，都是文件（`reviews/20261229-merge-003-review.md`）。主對話核對屬實，MERGE-002 的數字用同一支腳本重算過，結果相同。
  - MERGE-001：第二十三輪沒有重核憲法 3.0.0 的免責聲明條文。條文是否適用於固定的神煞說明，請專案負責人決定。主對話建議不論是否適用都加上一句免責聲明，專案負責人同意（「都同意」，OD-40）。
    - 先在後端測試要求區塊以這一句開頭，執行後 2 項失敗；再改 JSON、規則與前端，JSON 與規則的版本都升為 3。這一句含有禁用的「保證」，列為唯一一筆共用文字的例外。
  - MERGE-002～004：評估題目的結果、素材對 003 的影響與版本沿革已補上。
- **推送與合併到 GitHub（2026-12-29）**：主對話請專案負責人確認推送本分支、開 PR，並在檢查全部通過後合併到 `main`，答覆「都同意」。
- **合併到 GitHub（2026-12-29）**：PR #16 的檢查全部通過，沒有程式碼掃描警告，合併為 `7e6832b`；合併後 `main` 的三個工作流程也全部通過。T356、T365 勾選。

# 第二十四輪任務（2026-12-29）

依據 plan v1.10.0「第二十四輪增補」、research R-48、[contracts/python-interface.md](./contracts/python-interface.md) §14、[contracts/ui-content.md](./contracts/ui-content.md) §8 與 §11。格式、Red 認定與 🔒⛔ 規則沿用第十六輪。

- 預期值取自素材 §11.4 的表與 spec 的情境；`MUST NOT` 執行程式後抄結果。版本摘要的雜湊由測試中的字面 JSON 以獨立工具計算。
- 測試只用素材 §18.1、spec 既有案例與合成日期。
- 不動 003 的工作目錄與分支；不執行付費的 AI 測試。

## Phase 39：設計審查與核准（第二十四輪）

- [x] T366 以 `sdd-review` 的 spec 角色獨立審查第二十四輪的文件（素材 2.11.0、spec、plan、research、data-model、contracts、quickstart、tasks），並由 agy 與 Codex 交互審查古籍依據與說明文字。重點：還有沒有條文、情境或數量沒有跟著改；「災」字的放行有沒有放太寬。報告寫入 `reviews/`。有阻擋項就修正後複審。⛔
- [x] T367 🔒 專案負責人核准 OD-43、OD-44、OD-45。⛔ 未核准不得開始 Phase 40。

## Phase 40：US2、US4、US7 - 天官貴人與災煞（Priority: P2、P4、P7）

**Goal**: 天官貴人依古籍查，命盤多列災煞，兩項都有點開才顯示的說明。
**Independent Test**: §18.1 示範命盤的年柱多了災煞，其他神煞不變；US2 #19、#20 的天官貴人都在時柱，並附各自的註記。

### 測試（先寫，確認 Red）⚠️

- [x] T368 [P] [US2] 後端八字（`backend/tests/`）。〔FR-020、FR-040～FR-042、FR-087、FR-093；SC-023、SC-029、SC-035；US2 #9～#11、#13、#15、#16、#18～#20，US7 #7〕
  - 全表：`unit/bazi/test_shensha_round19.py` 的天官貴人 10 干 × 12 支 × 年干與日干（240 組）改用新表與註記；新增 `unit/bazi/test_shensha_round24.py`，災煞 12 支 × 12 支 × 三種基準、核心集不輸出、同柱合併。
  - 部分命盤（同一個新檔）：三種基準 × 缺年柱、缺日柱六格，災煞與六厄都測，各格寫明有沒有命中；「只年」缺年柱與「只日」缺日柱都不查。命盤要選「改用另一柱就會命中」的，錯誤的實作才會失敗；US2 #15 缺年柱時目標正好在缺的那一柱，不適用。缺時柱時時柱標為不可判定，其他柱照常查（以 US2 #15 的命盤檢查年支仍成立）。
  - 情境與設定：`reference/bazi_material_cases.py`（逐字引用 US2 #15 的開頭，一起改）、`test_bazi_fixture_provenance.py`、`test_bazi_settings_reference.py`、`unit/bazi/{test_shensha_extended,test_settings_effects}.py`、`integration/test_bazi_ui_fixtures_drift.py`。US2 #10、#11、#13 的條文不變，但測試比對完整清單，會多出災煞。
  - 契約與版本：列舉、註記代碼、兩個版本號、版本摘要與常數快照：`unit/bazi/{test_codes,test_rule_version,test_chart_invariants,test_chart_meta,test_public_interface}.py`、`contract/{test_contract_bazi_chart,test_contract_bazi_content}.py`。
  - 回歸（實作前就會通過，不算 Red）：`scripts/export_bazi_round15_baseline.py` 把 `zaisha` 加入比對前移除的項目，供 `integration/test_bazi_round15_baseline.py` 使用，基準 JSON 不動；六厄的六格；災煞的「不成立」與「核心集不輸出」（以字串 `zaisha` 比對，才不會因列舉還沒有這個成員而出錯）；天官貴人另外六干查到的位置。六干的註記不是回歸：現在十個天干都附舊註記，改後六干不附。
- [x] T369 [P] [US4] 說明文字與前端。〔FR-065、FR-092；SC-021、SC-034、SC-035；US4 #1、#11、#16〕
  - `contract/test_shensha_notes_redlines.py`：41 項、版本 4 的雜湊、例外多一筆（災煞的篇名）、災煞的必備句子。天官貴人改寫後的重點另寫一個測試，不放進 `REQUIRED_POINTS`（它必須和規則檔的 `required` 相同）。回歸：故意寫入「災」的其他用法時仍會失敗。
  - `component/labels.spec.ts`：災煞的名稱、兩個新註記的逐字文字、`TIANGUAN_COMMON_TABLE` 已移除。`component/{shenshaNotesText,ShenshaList,ShenshaNotes,PillarsTable,VersionSummary}.spec.ts`；其中災煞要附固定的中性說明，顏色、字重與圖示和其他神煞相同。`ExpertSettings.spec.ts` 斷言完整的新文字「三合系神煞基準；含六厄、災煞」。`tests/requirements-map.ts` 補上災煞與 FR-093。
  - 恐慌用語的掃描（規則見 ui-content.md §11）：先把現有的比對抽成 `tests/panicWords.ts`，行為不變、不放行任何字，輸入是附位置（名稱、出處、其他）的文字節點；`labels`、`ShenshaList`、`ShenshaNotes` 三個元件測試與 `e2e/content-scan.spec.ts` 改用它。`PANIC_WORDS` 留在 `content-scan.spec.ts`，因為後端測試會讀它。
    - 再寫 `component/panicWords.spec.ts`。新行為：名稱節點的「災煞」與出處的篇名那一句要放行。回歸：同樣兩段文字放在一般段落、名稱節點寫「災煞臨門」，以及「命中帶有災煞就容易出事」「天災」「火災煞」都要被抓到。
  - `e2e/flows.spec.ts`：四柱表、進階資料與說明列出災煞。
- [x] T370 [P] 003 的測試（`backend/tests/unit/explain/`）。
  - 新行為：`test_labels.py` 的名稱對照表明寫含 `zaisha`＝「災煞」；`test_changes.py` 寫死的兩個提示詞版本代碼改為新值，並在說明寫明付費評估還沒有對新版本做過（OD-45）。新值以「現有提示詞插入一行名稱」另外計算，不抄程式的輸出；003 的後續分支合併後要重算。
  - 回歸（實作前就會通過，不算 Red）：`test_prompt.py` 以列舉末十項取「沒有意象的神煞」，改為十一項，福星貴人才不會漏掉；AI 自己寫出「災煞」會被抓到；「火災」「天災」「消災」不會被當成寫出神煞（它們可能因其他規則被擋，只斷言前者）；用災煞預告後果會被擋；事實文字「年柱的神煞：災煞」通過共用紅線檢查。
- [x] T371 執行 T368～T370，依斷言分四類記錄：新行為的失敗（Red）、實作前就通過的回歸、合約已先改所以直接通過的檢查（例如 JSON 有 41 項）、合約與舊程式不一致的失敗（`test_shensha_notes_redlines.py`、`test_codes.py`、`shenshaNotesText.spec.ts` 目前就有）。檔案載入失敗不算 Red，要先修到能執行；型別檢查留到 T373。⛔

### 實作

- [x] T372 [US2] `codes.py`、`tables/shensha.py`、`shensha.py`、`rule_version.py`、`explain/domain/labels.py`，以及後端測試會比對的兩個前端檔案：`labels/codes.ts` 的名稱與註記文字、`tests/fixtures/explain/facts.json` 的名詞清單（手動加一項）；以 `gen:api` 產生型別，以匯出腳本重新產生 fixture，並逐份確認差異只有天官貴人、災煞與版本欄位；再執行全部後端檢查。
- [x] T373 [US4] `labels/shenshaNotes.ts`、`ExpertSettings.vue`；在 `tests/panicWords.ts` 加上放行規則；執行全部前端檢查與 E2E。

## Phase 41：驗證與合併關卡（第二十四輪）

- [x] T374 003 的後續分支（`003-explain-the-years`）若已合併，先併入 `main`，重新產生型別與 fixture、重算提示詞版本代碼，再跑一次全部檢查。依 quickstart §5.13 走查；比對 003 的 21 張評估命盤交給 AI 的神煞差異；告知 003 的工作對話，並記錄 `explain` 全部測試的結果；更新 `verification-report.md`。不執行付費的 AI 測試。
- [x] T375 以 `sdd-review` 的 code、qa 角色獨立審查，並由 agy 與 Codex 交互審查；有阻擋項就修正後複審。🔒⛔
- [x] T376 🔒 專案負責人核准合併。T375 完成且 CI 全部通過後才合併。⛔

依賴：T366 → T367 → T368～T370 → T371 → T372 → T373 → T374 → T375 → T376。

## 第二十四輪需求追溯

| 需求 | 任務 |
|---|---|
| FR-020、FR-087（改寫）、FR-093 | T368、T372 |
| FR-040（三合系基準） | T368、T369、T372、T373 |
| FR-041、FR-042（版本） | T368、T372 |
| FR-065、FR-092、SC-021、SC-034 | T369、T373 |
| SC-023、SC-029（基準比對） | T368 |
| SC-035 | T368、T369、T372、T373、T374 |
| US2 #9～#11、#13、#15、#16、#18～#20 | T368、T372 |
| US4 #1、#11、#16 | T369、T373 |
| US5 #1 | T368、T369、T372 |
| US7 #7 | T368、T372、T374 |
| 003 的神煞名稱與用語 | T370、T372、T374 |
| OD-41～OD-45 | T366、T367 |

## 第二十四輪紀錄（實作時填寫；不得捏造）

- **T368～T371（2026-12-29，兩個實作代理撰寫，主對話讀過差異並重跑）**：產品程式沒有改動；沒有檔案載入失敗。
  - 後端 139 項失敗。新行為（Red）124 項：121 項是斷言，3 項在 `test_rule_version.py`，因為新的查表常數還不存在，在測試函式內出現 `AttributeError`。合約與舊程式不一致 15 項：`test_codes.py` 2、`test_contract_bazi_content.py` 11、`test_contract_bazi_settings.py` 1、`test_contract_site.py` 1（最後一項代理沒有回報，主對話重跑時發現，內容是神煞代碼 41 對 40）。
  - 前端 28 項失敗、394 項通過，都是斷言。新行為 25 項；合約與舊程式不一致 3 項（`shenshaNotesText` 1、`ShenshaNotes` 的 `tianguan_guiren` 與 `zaisha` 各 1）。
  - 實作前就通過的回歸：天官甲、乙、丙、庚、辛、癸六干的位置，六厄在部分命盤的六格，災煞「不查」的兩格，US2 #19、#20 沒有災煞，核心集不輸出，基準比對（移除清單已加 `zaisha`），`panicWords` 既有行為 27 項，003 提示詞的神煞意象與火災等一般用語。
  - 合約已先改所以直接通過：`test_shensha_notes_redlines.py`（改測試前 4 項失敗）、`test_bazi_fixture_provenance.py`（改測試前 2 項失敗）。
  - 測試裡的雜湊由字面 JSON 以三種工具各算一次，結果相同；同一算法能重現第二十三輪的舊值。
  - 查表常數的名稱由測試訂定：`ZAISHA_TARGETS`、`TIANGUAN_CLASSICAL_NOTED_STEMS`、`TIANGUAN_ALT_CHOU_NOTED_STEM`。
  - 兩個代理都在暫存副本套過試作的實作，測試可以全部通過；故意寫錯的規則會被抓到（缺柱時改用另一柱、放行所有「災煞」、刪除而不留分隔符等）。
  - 四柱表的神煞列依 ui-content §11 屬於恐慌用語的掃描範圍，但原本的 E2E 沒有掃，這次補上。
- **T374（2026-12-30）**：PR #17 併入本分支（`58f2223`），衝突只有版本號。型別與 fixture 重新產生後內容不變；提示詞代碼仍是 `5-7e202bc2`、`report-3-6ceecae5`；21 張評估命盤交給 AI 的事實和併入前相同。全部檢查重跑，結果見 `verification-report.md` 第 21.4 節。已告知 003 的工作對話。
- **T375 獨立審查（2026-12-30）**：PASS，P3 兩項（`reviews/20261230-round24-code-qa-review.md`）。
  - R24-001：名稱清單加上「災煞」後，「防災煞費苦心」「火災煞車」會被 003 的檢查當成寫出神煞。已修正，先寫測試再改。
    - 第一版只看「煞」後面的字，agy、Codex 與 003 的工作對話都指出「災煞費心力」「劫煞住家不安寧」會因此漏掉。改為前面是「火、天、防、救」等字，後面又是「煞車、煞費」等詞時才放行，只限「災煞」；其他名稱的規則沒有放寬。
  - R24-002：第 21 節補上成功標準表。
  - 複查（併入 PR #17 與上述修正）：PASS，P3 一項。R24-003：「提防災煞車禍」「屬火災煞住在年柱」這類句子前後兩個條件剛好都符合，仍會漏掉（`8c5c10a` 本來也漏）。先加四句測試，再照審查者建議的寫法收窄；沒有再送審。
  - US5 #1 的條文是核准之後才補的（見下方「條文補漏」），T376 時一併告知專案負責人。
- **T372、T373（2026-12-30，實作代理執行，主對話讀過差異並重跑全部檢查）**：
  - 六厄與災煞共用 `_liue_zaisha_rules`；天官的註記由 `_tianguan_notes` 依查到它的天干決定。說明文字由腳本從 `shensha-notes.json` 版本 4 產生。
  - 28 份 fixture、30 張命盤：14 張多了災煞，11 張的天官柱位改變（都和設計時的計算相同），另有 7 張只是拿掉舊註記；其他差異只有版本欄位。
  - agy 與 Codex 在實作前依條文各算 4 張命盤、三種基準、缺一柱的災煞與六厄，共 192 格，和實作全部相同；US2 #9、#15、#16、#19、#20 的命盤也相同。
  - 檢查結果與走查見 `verification-report.md` 第 21 節。
- **測試與實作的交互審查（2026-12-29～30，agy、Codex，只給文字）**：兩邊驗算的命盤都和測試、實作相同，也都確認六厄的行為沒有改變。
  - 採納：補測災煞在月柱由年支、日支同時查到；名稱元素裡另有文字時不放行「災煞」（先寫測試，失敗後才改）；神煞列只認直接子元素為名稱；`codes.py` 的說明補上條號。
  - 不採納：說天官 240 組、缺柱與 US2 #16 沒有測，實際在沒有附給它們的 `test_shensha_round19.py`；頁面掃描改為整句比對出處、先去空白再比對，頁面文字和合約檔逐字相同，後端測試已對合約檔做這兩項檢查。
- **003 的評估題目（2026-12-30）**：用第二十三輪與本輪的程式，替 003 的 21 張評估命盤各算一次交給 AI 的事實，沒有呼叫 AI。10 張有變，只差這兩項：多了災煞的 6 張（`generated-1`、`2`、`6`、`13`、`14`、`15`），天官貴人不同的 7 張（`minute`、`hour_unknown`、`generated-1`、`2`、`11`、`13`、`16`）。404 題中有 198 題用到這些命盤，沒有一題的題目提到這兩項。依 OD-45 不重跑付費評估；003 評估報告裡的事實與提示詞代碼（`5-0d6b0dfd`、`report-3-4754eab8`）是本輪之前的結果，現在是 `5-7e202bc2`、`report-3-6ceecae5`。
- **條文補漏（2026-12-29）**：寫 T369 時發現 US5 #1（丙子 甲午 丙戌，時辰不詳）列的是完整清單，依 FR-093 會多出年柱與月柱的災煞，設計審查沒有發現。條文已補上，規則不變。
- **範圍（2026-12-29）**：主對話在 PR #16 合併後詢問是否開始天官貴人與災煞，專案負責人答覆「好 開始吧 然後你搭配agy跟codex一起做 然後交互審查」。
- **查證更正（2026-12-29）**：草稿寫「《五行精紀》的電子版沒有『災煞』一詞」。重查時發現該書寫作「災殺」，卷廿八與卷卅四兩處都和《三命通會》相同，所以災煞有兩本古籍可以互證。
- **T367（2026-12-29）**：主對話列出災煞放在擴充集、兩項說明與兩則註記的全文，以及 003 付費評估留到下次一起做，專案負責人答覆「同意」，核准 OD-43～OD-45。
- **T366（2026-12-29）**：獨立審查 PASS WITH WARNINGS（P2 四項、P3 五項），修正後複審 PASS，另有 P3 五項，也已修正（`reviews/20261229-round24-spec-review.md`）；P3 的修正由主對話核對並重跑紅線檢查，沒有再送審。agy 與 Codex 以文字各審兩份（文字與古書、規格文件），修正後互相核對對方提的問題。
  - 採納：頁面掃描不再全文放行「災煞」；「只年／只日」缺那一柱時不查；天官貴人補上古書的成立與不利條件，語氣改用「可能」；災煞按五行分列意外，並交代還有更嚴重的說法、本站不列；納音加上解釋；出處寫明從寅月起排；任務的 Red 與回歸分開。
  - 不採納：Codex 核對時說通行表的比例是 47.4%；直接枚舉 518,400 種仍是 47.8%，和它前一輪、主對話與審查者算的相同。agy 與 Codex 認為設定說明「含六厄、災煞」違反掃描規則；恐慌用語只掃描神煞區塊，不含設定區，已在 ui-content §11 寫明。
  - 查證限制：古書引文只對過電子文字，沒有比對影印本。「尅身」的身、天官各項不利條件是否要同時成立，原文沒有寫明，文字用「代表本人的五行」與「或是」。

---

# 第二十五輪任務（2026-12-30）

依據 plan v1.11.0「第二十五輪增補」、research R-49、[contracts/ui-content.md](./contracts/ui-content.md) §12。格式沿用第十六輪。

主對話先改實際頁面給專案負責人看，核准後才補規格與測試，所以 T379 的主要內容早於 T377、T378；這是偏離，列在 plan 的 Complexity Tracking。新測試要套在改版前的程式（`32f99f4` 的 `frontend/src`）上執行，記錄哪些會失敗。

- 只改前端的呈現；不改後端、契約、fixture 與版本。
- 原本驗證四柱表兩欄的檢查要逐條搬到新元件，值不變；`MUST NOT` 改鬆。

## Phase 42：設計審查（第二十五輪）

- [x] T377 以 `sdd-review` 的 spec 角色獨立審查第二十五輪的文件（spec、plan、research、data-model、contracts、quickstart、tasks）。重點：還有沒有條文、情境或契約沒有跟著改；和已核准的畫面是否一致。報告寫入 `reviews/`。有阻擋項就修正後複審。⛔

## Phase 43：US4、US5、US9 - 四柱表只列四柱（Priority: P4、P5、P9）

**Goal**: 四柱表只有四柱，大運與流年在下方另成一塊，頁面不寫「擴充」。
**Independent Test**: §18.1 示範命盤的四柱表恰好四柱；下方寫大運甲申（2017 起）與選定的流年；全部展開後搜尋不到「擴充」。

- [x] T378 [US4][US5][US9] 前端測試（`frontend/tests/`）。〔FR-058、FR-060、FR-062、FR-074、FR-086、FR-090；SC-020、SC-021；US4 #2、#12、#13，US5 #10，US9 #6，US10 #10、#11〕
  - 新行為：`component/CurrentLuck.spec.ts`；四柱表恰好四柱、沒有開關；四柱、當步大運與流年、「想看更多」的次序；改選時只有新區塊跟著變，也沒有請求；候選命盤的對齊與編號；320、360、1280 px 與文字放大 200%。
  - 用語：八字頁的固定文字（單張全部展開、候選命盤、表單含對照選項與流派細項）沒有「擴充」「核心集」；兩組標題、空清單、採用設定、名詞說明與對照選項的新文字。
  - 沒有這一塊的情形：大運或流年整段無法判定時整塊不出現；並列的候選命盤只有一張有這一塊時，後面的區塊仍對齊（以修改過的回應測試）。
  - 搬移：五行、陰陽、年份、「約」、換運年、童限、歸屬未定、超出範圍、沒有這一年、十神無法判定的原因。
  - 在改版前的 `frontend/src` 上執行元件測試，記錄失敗的項目與原因。
- [x] T379 [US4][US5][US9] 產品程式：`CurrentLuck.vue`、`PillarsTable.vue`、`ChartSections.vue`、`CandidateCharts.vue`、`ShenshaList.vue`、`ComparisonOptions.vue`、`viewPrefs.ts`、`labels/codes.ts`。執行全部前端檢查與 E2E；依 quickstart §5.14 走查；更新 `verification-report.md`。

## Phase 44：驗證與合併關卡（第二十五輪）

- [x] T380 以 `sdd-review` 的 code、qa 角色獨立審查；有阻擋項就修正後複審。🔒⛔
- [x] T381 🔒 專案負責人核准本輪的偏離、OD-48 的三句文字與合併，和第二十四輪一起（T376）。T380 完成且 CI 全部通過後才合併。⛔

依賴：T377、T378 → T379 → T380 → T381。

## 第二十五輪需求追溯

| 需求 | 任務 |
|---|---|
| FR-058、FR-086（只列四柱、不寫「擴充」） | T378、T379 |
| FR-062、FR-074、FR-090（當步大運與流年） | T378、T379 |
| FR-060、US5 #10（候選命盤並列） | T378、T379 |
| US4 #2、#12、#13，US9 #6，US10 #10、#11 | T378、T379 |
| OD-46～OD-48 | T377、T381 |

## 第二十五輪紀錄（實作時填寫；不得捏造）

- **範圍與核准（2026-12-30）**：專案負責人看過第二十四輪的畫面後要求「擴充的字眼不要 然後大運跟流年另外放吧」。主對話改好實際頁面，附改版前後的對照截圖（電腦、手機、換運年、候選命盤並列），並以文字說明一併改掉進階資料與採用設定的用語、取消開關（這些用語截圖沒有拍到）；專案負責人答覆「可以畫面 這樣ok」，核准 OD-46、OD-47。先改頁面再補規格是主對話的決定，不是負責人的要求。
- **T377（2026-12-30）**：PASS WITH WARNINGS（P2 三項、P3 七項，`reviews/20261230-round25-spec-review.md`），全部採納並由主對話修正，沒有再送審。
  - 次序列為偏離；核准紀錄改成分開寫哪些看過截圖、哪些只有文字告知。
  - 三句文字跟著改（OD-48）：新區塊下方改為「這裡會跟著下方「大運與流年」的選擇改變。」；德秀貴人補回「選「多列一些」才會列出」；對照選項的「較少見的」改為「其他的」，和名詞說明的「不是稀有的標記」才不矛盾。
  - 不寫「擴充」的範圍限定為八字頁的固定文字；補上沒有這一塊時的驗收。
- **T378（2026-12-30）**：元件測試 55 檔、2,019 項通過；新增 `CurrentLuck.spec.ts` 22 項。原本對四柱表兩欄的檢查全部搬到新區塊，值不變；刪除的只有已不存在的開關與「—」佔位格。
  - 套在改版前的程式（`32f99f4`）上：元件測試 101 項失敗、1,918 項通過，都是斷言失敗（新行為 56 項，寫法或位置不同 45 項）；挑 21 項 E2E，20 項失敗，1 項通過（US10 #12，和本輪無關）。兩項新檢查在舊程式上也會通過：表單沒有「擴充」「核心集」；只剩月柱的命盤只有四柱。
  - 測試找到一個頁面問題：日主無法判定時，文字放大後「無法判定」與原因超出格子，整頁也能左右捲動。已修正 `CurrentLuck.vue`：四個字可折成兩行，名稱旁邊太窄時內容移到名稱下面。
- **T379（2026-12-30）**：前端檢查全部通過，元件測試 2,019 項、E2E 209 項；走查與成功標準見 `verification-report.md` 第 22 節。
- **T380（2026-12-30）**：PASS（P3 七項，`reviews/20261230-round25-code-qa-review.md`）。審查者改壞元件 27 處，測試抓到 26 處；沒抓到的一處不影響畫面。處理如下，並經原審查者複查（報告第 7 節）：
  - R25-001：新增 2 項 E2E，並在既有的 2 項加上檢查，確認並列時各區塊不重疊。
  - R25-002、R25-007：plan、spec 開頭寫明待核准的事項；驗證報告補成功標準表。
  - R25-003、R25-004：舊註解與測試名稱改寫；刪掉用不到的 `.pillars-tools` 樣式。
  - R25-005：320 px 時「無法判定」不再折行；要折行時，名稱對齊第一行。
  - R25-006（`currentLuck()` 與元件的名稱相近、`LuckColumn` 已不是欄）沒有改：不影響行為，下次修改 `luckSelection.ts` 時再改名。
- **併入 PR #18 與複查（2026-12-30）**：003 的健康提醒先合併，併入本分支（`fa3b536`）沒有衝突。複查 PASS WITH WARNINGS，沒有阻擋項。
  - R25-008（P2）：003 的 `emergency.py` 把提問裡的「血刃」「紅鸞」「紅艷煞」讀成流血，提到懷孕時會顯示緊急提醒。`main` 已有這個問題，不是本分支造成；003 的工作對話已重現，在它的分支修正。
- **agy 與 Codex 交叉審查（2026-12-30，只給文字）**：agy 沒有發現問題。Codex 三項：
  - 手機上文字放大到兩倍時，四柱表的列名超出格子 22 px。`main` 已有這個問題；已修正，放不下時才折行，平常大小的位置不變。E2E 的 `cutTexts` 加上四柱表的每一格，在修正前的程式上失敗。Codex 複查同意。
  - 沒有神煞資料時，按鈕仍寫「神煞」：不成立，後端的 `shensha` 是必填。
  - 表格的名稱寫「可水平捲動」，實際不必捲動：全站的表格共用這個寫法，本輪不改。
- **T376、T381（2026-12-30）**：專案負責人答覆「可以 審查完沒問題就推送合併」，核准兩輪一起推送，CI 通過後合併。
  - 答覆之前，負責人知道審查後改了三句文字，也知道有事項待核准，但還沒看到內容。
  - 答覆之後，主對話逐項列出三句文字與先改頁面、後補規格的偏離，說明會把這次的「可以」當作同意，不同意可在合併前提出。

---

# 第二十六輪任務（2027-01-01）

依據 plan v1.12.0「第二十六輪增補」、research R-50、[contracts/ui-content.md](./contracts/ui-content.md) §13。格式沿用第十六輪。

- 只改前端；不改後端、契約、fixture、版本與 003 的檔案。
- 測試的預期值以字面量寫，`MUST NOT` 由 `labels/codes.ts` 的對照表算出。

## Phase 45：設計審查與核准（第二十六輪）

- [x] T382 以 `sdd-review` 的 spec 角色獨立審查第二十六輪的文件（spec、plan、research、data-model、contracts、quickstart、tasks）。重點：四項是否符合素材 §12.1；是否越過 FR-045、FR-046 的界線；有沒有條文或數量沒有跟著改。報告寫入 `reviews/`。有阻擋項就修正後複審。⛔
- [x] T383 🔒 專案負責人看過示意畫面，核准 OD-49、OD-50、OD-51。⛔ 未核准不得開始 Phase 46。

## Phase 46：US10 - 日主有哪些支撐（Priority: P10）

**Goal**: 展開一個區塊，就看到日主在月份、地支與天干各有哪些支撐，沒有的也寫明。
**Independent Test**: 1988-04-25 卯時的命盤依序寫出幫庚金、根 1 處、幫手 2 個（另列一個不是幫手）、印星 3 處，沒有總數或結論。

### 測試（先寫，確認 Red）⚠️

- [x] T384 [P] [US10] 元件測試（`frontend/tests/component/`）。〔FR-055、FR-059、FR-074、FR-088、FR-094；SC-036；US10 #13～#15〕
  - `labels.spec.ts`：五個月令狀態與十個十神的分組，逐一以字面量核對。
  - `DayMasterSupport.spec.ts`：US10 #13～#15；五種月令關係的完整句子；出生月份不幫、其餘三項各自為零（四柱齊全與缺柱）；同一支同時有根和印星；專氣寫「本氣」；日主無法判定；月柱無法判定（以修改過的回應測試）；固定文字逐字；沒有強、弱、得令、總數等字樣；「幫」「不幫」「沒有」的樣式相同。
  - 全部命盤 fixture：以測試內自己的藏干、五行與十神字面量表，由四柱算出四項，和畫面比對。缺柱、候選與藏干順序書本版都包含在內。
  - 既有的 `ChartView.spec.ts`、`CandidateCharts.spec.ts` 與 `stores.spec.ts`：區塊次序、「全部展開」、標題列的未定提示、兩張命盤各有一份且編號不重複。
  - 逐一列出全部區塊、名詞說明或固定文字的既有清單要跟著加：`us5-support.ts` 的 `FOLDS`、`ChartView.spec.ts` 的 `TERM_GUIDES` 與 `FIXED_NOTES`、`Undetermined.spec.ts`（新區塊沒有自己的標題編號，要寫明排除）；`requirements-map.ts` 與 `requirements-map.spec.ts` 補上 FR-094。只能增加項目，`MUST NOT` 改鬆。
- [x] T385 [P] [US10] E2E（`frontend/tests/e2e/`）：展開前後不發出請求；首次顯示為收合；鍵盤可操作、axe 無違規；320、360、1280 px 與文字放大到 200% 時不切字、不橫向捲動；並列的候選命盤各區塊對齊；內容掃描涵蓋展開後的區塊。既有清單跟著加：`support.ts` 的 `FoldName`、`content.spec.ts` 的 `FOLDS`、`responsive.spec.ts` 的 `FOLD_NAMES` 與標題編號。〔SC-017、SC-018、SC-020、SC-036〕
- [x] T386 執行 T384、T385，記錄失敗的項目與原因；檔案載入失敗不算 Red，要先修到能執行。實作前就通過的回歸另外列出。⛔

### 實作

- [x] T387 [US10] `DayMasterSupport.vue`、`ChartSections.vue`、`foldNotes.ts`、`CandidateCharts.vue`、`viewPrefs.ts`、`labels/codes.ts`；寫到區塊數目的註解（`viewPrefs.ts`、`CandidateCharts.vue` 與測試）一併更新。執行全部前端檢查與 E2E。

## Phase 47：驗證與合併關卡（第二十六輪）

- [x] T388 併入最新的 `main`；依 quickstart §5.15 走查，截圖給專案負責人看；更新 `verification-report.md`。
- [x] T389 以 `sdd-review` 的 code、qa 角色獨立審查；有阻擋項就修正後複審。🔒⛔
- [x] T390 🔒 專案負責人核准合併。T389 完成且 CI 全部通過後才合併。⛔

依賴：T382 → T383 → T384、T385 → T386 → T387 → T388 → T389 → T390。

## 第二十六輪需求追溯

| 需求 | 任務 |
|---|---|
| FR-094、US10 #13～#15 | T384、T385、T387 |
| FR-055、FR-059（分組、不下結論） | T384、T387 |
| FR-058、FR-074（位置、收合） | T384、T385、T387 |
| FR-080、FR-088（月令狀態、名詞說明） | T384、T387 |
| SC-017、SC-018、SC-020 | T385、T388 |
| SC-036 | T384、T385、T388 |
| OD-49～OD-51 | T382、T383 |

## 第二十六輪紀錄（實作時填寫；不得捏造）

- **範圍（2027-01-01）**：PR #19 合併後，主對話詢問是否開始寫四項依據的規格，專案負責人答覆「開始吧」。
- **示意畫面（2027-01-01）**：以現有頁面與命盤 fixture，在瀏覽器裡插入新區塊後截圖，腳本只在暫存區，沒有改產品程式。看了四張命盤、1280 與 390 px。
- **T382（2027-01-01）**：PASS WITH WARNINGS（P2 三項、P3 六項，`reviews/20270101-round26-spec-review.md`），全部採納並由主對話修正，沒有再送審。
  - 頁面文字：印星的說明原本寫「只是沒有露在天干」，不正確，已改；出生月份的說明補上「不幫」的月支也可能是根；關係句寫出日主全名；專氣寫「本氣」。
  - 條文：FR-047、FR-059、FR-080 寫明 FR-094 不在禁止之列；刪掉不會發生的「同一支藏兩個印星」，月柱無法判定標明只以修改過的回應測試。
  - 任務補上要跟著加項目的既有測試清單；OD-51 補上關係句。
- **基準更新（2027-01-01）**：PR #21（003 的緊急提醒誤判）合併後，本分支接到 `76155cb`，和本輪沒有重疊的檔案。
- **T383（2027-01-01）**：提供修訂後的辰月、巳月與時辰不詳預覽，專案負責人答覆「同意」，核准 OD-49～OD-51。
- **T384～T386 Red（2027-01-01）**：`frontend/` 執行 `corepack pnpm test` 指定 DayMasterSupport、ChartView、CandidateCharts、labels、stores、requirements-map、Undetermined 七檔，exit 1，63 失敗、423 通過。新區塊、名詞說明、對照表與收合狀態尚未加入；需求對照表、未定原因與其他既有回歸已通過。
- **T385～T386 Red**：沙箱的 uv 快取拒絕存取不計入。改以使用者環境執行 `corepack pnpm run test:e2e --grep "T385|US10 #5、#10|完整命盤（預設設定、多個流年）|兩張都有歸屬未定段" --workers=3`，exit 1。8 失敗（缺標題與 support 區塊，含候選兩種寬度等不到該區塊），既有候選 axe 1 通過。
- **T387、T388（2027-01-01）**：七檔重跑 486 通過，前端全部 2,080 通過，Chromium E2E 214 通過。遠端 main 與分支 HEAD 都是 `76155cb`，無需另合併。已按 §5.15 在瀏覽器走查並提供截圖。格式檢查的本機暫存檔差異與其他細節見 verification-report §23。
- **T389（2027-01-01）**：獨立 code 初審 PASS WITH WARNINGS（P2 兩項），[複審 PASS](reviews/20270101-code-codex-2.md)，[QA PASS](reviews/20270101-qa-codex.md)，P0、P1 均為 0。初審見 [code 報告](reviews/20270101-code-codex.md)。
  - CODE-001 保留月令狀態缺失案例，另以整個月柱缺失驗證其餘各柱的明細與筆數，並補休、囚兩句逐字核對。全套元件 2,083 通過，QA 獨立重跑相關七檔 489 通過。
  - CODE-002 更新 plan 首頁的核准狀態，註明唯讀規格檢查清單記錄 T383 前的狀態。當時 T390 尚待核准。
- **T390（2027-01-01）**：專案負責人答覆「可以」，核准提交、推送、建立以 `main` 為目標的 PR，並在 GitHub CI 全部通過後合併。執行結果以該 PR 與 Actions 紀錄為準。
