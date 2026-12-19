---

description: "Task list for 001-calendar-foundation（共用曆法基礎層）— Constitution v2.0.0, TDD Mandatory"
---

# Tasks: 共用曆法基礎層（Shared Calendar Foundation）

**Input**: Design documents from `/specs/001-calendar-foundation/`

**Prerequisites**: plan.md（Constitution Check 通過；Complexity Tracking 為空；OD-01～OD-11 已於 2026-12-14 核准；T002 設計定案已於 2026-12-15 核准；第 3 輪獨立審查 `reviews/20261215-spec-gemini.md`〔SPEC-001～SPEC-015〕之修正與中度精簡決議 `R3-01`～`R3-15` 已於 2026-12-16 由專案負責人核准套用）、spec.md、research.md、data-model.md、contracts/openapi.json、contracts/python-interface.md、quickstart.md

**範本**：本文件依專案覆寫範本 `.specify/templates/overrides/tasks-template.md` 產生（`setup-tasks.ps1` 經 `resolve-template.ps1` 以 Priority 1 解析）。

**Tests（憲法原則 V — NON-NEGOTIABLE）**：曆法基礎層、API 契約與安全防護一律 Red → Green → Refactor。每個階段的測試任務排在實作任務之前；實作前 `MUST` 執行測試並確認 Red。Red 的失敗原因 `MUST` 是 `NotImplementedError` 或斷言失敗，`MUST NOT` 是 `ImportError`、`SyntaxError` 或 fixture 缺失。因此每個 Red 任務都先建立只含簽章、型別與 `raise NotImplementedError` 的介面樁。Red 與 Green 結果記入文末「Red／Green 紀錄」。

**Organization**：依使用者故事分組。US2–US5 在實作上依賴前面的故事（曆法是分層計算），但每個故事都有自己的 Independent Test，可以單獨驗收。

## Format: `[ID] [P?] [Story] Description`

- **[P]**：可平行（不同檔案、不依賴未完成的任務）
- **[Story]**：所屬使用者故事（US1–US5）；Setup、Foundational、Polish、審查關卡不加
- 🔒 **人工核准檢查點**：`MUST` 由專案負責人核准（附日期）才能關閉；AI `MUST NOT` 代為判定核准
- ⛔ **停止規則**：觸發時 `MUST` 停止該工作線並提報專案負責人，`MUST NOT` 放寬容差、修改預期值或新增未核准的覆寫

## Path Conventions

- 後端：`backend/src/hbof/`、`backend/tests/`、`backend/scripts/`（依 plan.md「Project Structure」；本功能沒有 `frontend/`）
- 參考 fixture：`backend/tests/reference/fixtures/`（提交衍生事實表＋`*.provenance.json`）、`backend/tests/reference/tools/`（獨立產生腳本，無例外全面禁止 import `hbof`、`skyfield`、`jplephem`）、`backend/.cache/reference-raw/`（原始檔，git-ignored）

---

## Phase 0: 設計定案獨立審查關卡（實作前，阻擋 Phase 1 之後所有任務）

**Purpose**：憲法「開發流程與品質關卡」第 3 點 (a)：`spec`＋`plan`＋`tasks` 完成後、設計定案前，`MUST` 完成獨立審查。建議先執行 `/speckit-analyze`，再進行 T001。

- [x] T001 （完成 2026-12-15，兩輪：第 1 輪 `reviews/spec-review-2026-12-15.md` 結論 FAIL〔P1 1、P2 2、P3 8〕，修正見 plan「T001 設計定案審查決議」R0–R11；第 2 輪 `reviews/spec-review-2026-12-15-r2.md` 結論 PASS WITH WARNINGS〔P2 1、P3 4〕，修正見 plan「T002 設計定案核准與第 2 輪審查決議」R12–R16）以獨立 agent 執行 `sdd-review`（`spec` 角色），審查 `.specify/memory/constitution.md`、`specs/001-calendar-foundation/` 下的 spec.md、plan.md、research.md、data-model.md、contracts/、quickstart.md 與本 tasks.md 的一致性與可執行性。tasks 產生時發現的落差已由 plan TD-1～TD-6 裁決，`/speckit-analyze` 的補正（2026-12-14 核准）也已套用；審查者 `MUST` 確認它們確實落實到各文件，至少包括：
  - TD-1：請求 schema 只檢查型別，範圍與值由領域回 `CAL_*`（含 `calendar` 值、`timezone` 無長度上限、`settings` 允許額外欄位）。
  - TD-2：契約為 `contracts/openapi.json`，契約相等的正規化規則見 R-17。
  - TD-3：均時差參考改用 PyEphem。
  - TD-4：USNO ≤ 2026 年必過；> 2026 年的 ΔT 量化公式（2026-12-16 第 3 輪審查 R3-12 已廢止 > 2026 年公式與停工門檻，改為僅抽樣 1900–2026）。
  - TD-5：`Asia/Tokyo` 不納入當地曆表旗標。
  - TD-6：參考時刻捨入模糊政策（R-08；2026-12-15 修訂為寿星秒數 ≤ 5 秒、屬測試政策、不入規則指紋）。
  - 第二次 `/speckit-analyze` 決議 D1～D4 與同次補正（2026-12-15 核准；plan「第二次 `/speckit-analyze` 決議」）：SC-005 全範圍「節」、依賴漏洞修補時限與每週掃描、research 層級決定寫回 spec、旗標 `affected_fields` 兩類定義、錯誤不回顯未知欄位名稱、`LunarConversion` 實體、契約 404／405 回應元件。
  - spec.md Clarifications Session 2026-12-14、2026-12-15 與 plan、research 的一致性；素材基準案例的獨立交叉核對（T049a、T049b）。
  報告位置依 `sdd-review` 的審查設定檔
- [x] T002 🔒 專案負責人審閱 T001 報告：P0／P1 全部處理完畢（需要改 spec 時走 `/speckit-clarify`；需要改 plan／contracts／tasks 時修訂後重新審查），並在本節下方記錄「設計定案核准：Approved YYYY-MM-DD」。未核准前不得開始 Phase 1

**Checkpoint**：設計定案核准紀錄：**Approved 2026-12-15 — 專案負責人（對話核准；AI 依負責人指示代填）**。依據：`reviews/spec-review-2026-12-15.md`（第 1 輪，P1／P2／P3 已於 commit 4df6707 處理完畢，第 2 輪逐條核對確認）與 `reviews/spec-review-2026-12-15-r2.md`（第 2 輪，無 P0／P1）。核准條件：套用第 2 輪 SPEC-R2-001～005 的修正（spec Clarifications 2026-12-15；plan R12–R16），已寫入 spec、plan、research、data-model、contracts、quickstart 與本 tasks（T049a、T049b、T090、T094、T094a、T100、T115–T118、T121、T123、T125–T127、T158）。
  - **第 3 輪獨立審查修訂核准紀錄（2026-12-16）**：專案負責人於 **2026-12-16** 核准套用第 3 輪獨立審查報告 `reviews/20261215-spec-gemini.md`（結論 FAIL：P1 4、P2 10、P3 1，SPEC-001～SPEC-015）之全部修正與中度精簡決議（plan `R3-01`～`R3-15`）及三項方針：① 保留 001 公開 HTTP 端點與共用安全中介層；② 中度精簡過度設計（移除 `T049`、`T049c`、`T129`、移除 USNO > 2026 ΔT 硬停止點與生產碼草稿指紋登記表、合併 `T092`/`T107` 雙重全範圍遍歷、精簡 `Evidence` 重複欄位）；③ 負夏令時間時區（`dst < 0`，如 `Europe/Dublin` 冬季）視為標準時間。上游 8 份文件與本 `tasks.md`（新增 `T063a`、`T074a`；維持既有 T001–T172 編號穩定）皆已同步修訂完成。

---

## Phase 1: Setup（共用基礎設施與環境驗證）

**Purpose**：建立專案骨架、鎖定依賴、完成 plan「風險與未查證事項」中的 Setup 驗證項，並把每項結果寫回 research.md

- [x] T003 （完成 2026-12-16；`tests/` 各層也加 `__init__.py`，空目錄 `tests/reference/fixtures/`、`tests/reference/tools/` 以 `.gitkeep` 保留）依 plan.md Project Structure 建立目錄骨架與 `__init__.py`：`backend/src/hbof/`、`backend/src/hbof/shared/http/`、`backend/src/hbof/calendar/{domain,astronomy,timezone,data,application,api}/`、`backend/tests/{unit/calendar/astronomy,unit/shared/http,unit/scripts,reference/fixtures,reference/tools,contract,integration,perf}/`、`backend/scripts/`
- [x] T004 [P] （完成 2026-12-16）在 `.gitignore` 新增 `*.bsp` 與 `backend/.cache/`（R-05）
- [x] T006 [P] （完成 2026-12-16：CPython 3.14.9 相容，維持 3.14；結果見 research R-01）在 scratch 環境探查驗證 Python 3.14 與 skyfield 1.55、jplephem 2.24、numpy 2.5.5 的相容性（R-01；**本任務不編輯 `pyproject.toml` 與 `research.md`**，SPEC-009）：
  - 在 scratch 環境載入 DE440s，計算 3 個時點的太陽視黃經。
  - 確認 `Time.ut1` 可用，且 1972 年前的 `Time.utc` 不是 UT1（R-04 已知事實）。
  - 若不相容則決定退回 3.13（OD-11）；最終 Python 版本交由 `T005` 寫入 `pyproject.toml`，驗證結果交由 `T010a` 寫回 `research.md` R-01。
  - 完整參考測試在鎖定 Python 版本上的結果於 `T102` 補記。
- [x] T007 [P] （完成 2026-12-16：TestClient 仍需要 HTTP client 套件。它優先用 `httpx2`，退回 `httpx` 時發出 DeprecationWarning；原先納入 httpx 0.29.0，專案負責人 2026-12-16 核准改用 `httpx2==2.18.1` 取代，DeprecationWarning 已消失；見 R-17）在 scratch 環境探查驗證 Starlette 1.10.0 的 `TestClient` 是否仍需要 httpx（**本任務不編輯 `pyproject.toml` 與 `research.md`**，SPEC-009）。結果交由 `T005` 決定是否於 dev group 納入 `httpx 0.29.0`，並交 `T010a` 寫回 `research.md` R-17
- [x] T008 [P] （完成 2026-12-16：`lunar_python==1.5.0`〔MIT，純 Python sdist〕、`ephem==4.2.1`〔MIT，有 cp314 win_amd64／manylinux x86_64 wheel〕；⛔ 未觸發；見 R-13）於 PyPI 查證 `lunar_python` 與 `ephem` 的最新穩定版（**本任務不編輯 `pyproject.toml` 與 `research.md`**，SPEC-009）：
  - 確認 PyPI 授權為 MIT，並確認目標 Python 版本在 Windows 與 Linux 皆有對應 wheel 或可正常安裝（`ephem` 為 C 擴充，SPEC-015）。
  - 鎖定版本交由 `T005` 寫入 `pyproject.toml` tools group，查證結果交 `T010a` 寫回 `research.md` R-13、R-17。
  - ⛔ 無法在鎖定的 Python 版本（Windows／Linux）上安裝時，停止並提報負責人。
- [x] T005 （完成 2026-12-16：建置後端用 `uv_build`〔src layout〕；`constraint-dependencies` 固定 numpy 2.5.5、jplephem 2.24、starlette 1.10.0；跨平台以 `required-environments`〔Windows AMD64、Linux x86_64〕加 `no-build-package = [numpy, ephem]` 達成；ruff 的 `tests/**` 忽略 S101〔pytest assert〕；`tests/**` 另排除 `TID251`〔python-interface §1 的邊界限制只針對產品模組；測試需匯入內部子模組；專案負責人 2026-12-16 核准〕；dev group 的 TestClient HTTP client 原為 httpx 0.29.0，專案負責人 2026-12-16 核准改用 `httpx2==2.18.1` 取代〔見 R-17〕）（依賴 T003、T006–T008；非 [P]，SPEC-009、SPEC-015）一次寫入確定版 `backend/pyproject.toml`：
  - 專案名稱 `hbof`，`requires-python` 依 `T006` 結果設定（預設 `">=3.14,<3.15"`，不相容時退回 3.13）。
  - runtime 依賴：fastapi 0.168.0、uvicorn 0.57.0（不含 `[standard]`）、pydantic 2.14.4、skyfield 1.55、tzdata 2026.6。
  - dev group：pytest 9.2.0、ruff 0.17.7、pyright 1.1.414，並依 `T007` 結果決定是否納入 httpx 0.29.0。
  - tools group：`lunar_python`、`ephem`（版本依 `T008` 鎖定）。
  - 跨平台 lockfile 設定（SPEC-015）：設定 `uv` 跨平台解析相容性（確保 Windows 開發機與 Linux 容器平台皆可解析 `numpy`、`ephem` 等二進位 wheel）。
  - ruff：啟用 `S`、`B`、`UP`、`I`、`DTZ`、`TID251`。`TID251` 禁止從 `hbof.calendar` 以外 import `hbof.calendar.domain`、`.astronomy`、`.timezone`（`hbof/calendar/**` 以 per-file-ignores 排除），依 python-interface §1。
  - pyright：`strict`，範圍 `src/`。
  - pytest：markers `perf`、`reference`；預設 `-m "not perf"`。
- [x] T012 （完成 2026-12-16：`uv lock` 解析 34 個套件，`required-markers` 為 Windows AMD64／Linux x86_64；`uv sync --locked --all-groups` 成功）（依賴 T005；SPEC-009、SPEC-015）產生跨平台相容（確認 Windows 與 Linux 平台 wheel 皆可解析）的 `backend/uv.lock`，並執行 `uv sync --locked --all-groups`
- [x] T009 [P] （完成 2026-12-16：Trivy v0.77.0 支援 `uv.lock`〔`Type: uv`〕，0 個漏洞；不加入 pip-audit，`pyproject.toml` 不變；見 R-16）（依賴 T012，可與 T010、T011 平行；SPEC-009）以實生成的 `backend/uv.lock` 驗證 Trivy `fs` 是否支援 `uv.lock`，結果交 `T010a` 寫回 `research.md` R-16。若不支援，依 OD-07 **由本任務單獨**把 `pip-audit 2.10.1` 加入 `backend/pyproject.toml` 的 dev group 並重跑 `uv lock` 與 `uv sync --locked --all-groups`（改掃 `uv export` 產生的需求檔）
- [x] T010 [P] （完成 2026-12-16：`IANA_VERSION == "2026f"`；Taipei 1979、Apia 2011、Dublin 負 DST 都符合預期；見 R-11）（依賴 T012，可與 T009、T011 平行；SPEC-006、SPEC-009）於已安裝環境確認 `tzdata.IANA_VERSION == "2026f"`（驗證 R-11 的「2026.6 ↔ 2026f」推定），以鎖定版本重新確認 R-11 所列的 `Asia/Taipei` 1979 與 `Pacific/Apia` 2011 DST 切換時刻，並確認 `Europe/Dublin` 負 DST 行為（2024-01-15 `utcoffset=0`, `dst=-1h`；2024-07-15 `utcoffset=+1h`, `dst=0`）；結果交 `T010a` 寫回 `research.md` R-11（本任務不修改 `pyproject.toml` 與 `research.md`）
- [x] T010a （完成 2026-12-16）收斂寫回（非 [P]；依賴 T006–T010；SPEC-006、SPEC-009，plan R6／R3-09）：唯一收斂把 T006–T010 的驗證結果寫回 `research.md`——R-01（T006）、R-17（T007、T008）、R-13（T008）、R-16（T009）、R-11（T010）。Phase 1 中只有本任務與非 [P] 的 `T013`（R-05）編輯 `research.md`，避免平行任務互相覆寫
- [x] T011 [P] （完成 2026-12-16：fixtures 為 `openapi_contract`、`openapi_diff`、`assert_matches_contract`、`response_validator`；自我檢查 `tests/contract/test_contract_tooling.py` 10 passed；2026-12-17 補正〔專案負責人核准〕：正規化另忽略值為 `null` 的 `default`〔非 null `default` 仍比對；名為 `default` 的屬性不受影響〕，新增 6 項自我檢查，共 16 passed，見 R-17）（依賴 T012）建立契約測試共用工具 `backend/tests/contract/conftest.py`（依 plan TD-2、R3-01、research R-17，不新增依賴）：
  - 以標準庫 `json` 載入 `specs/001-calendar-foundation/contracts/openapi.json`（已對齊 Pydantic v2 原生 JSON Schema 結構：`anyOf`、具名 `$ref` 子模型、選填請求欄位 `anyOf: [T, null]`，SPEC-001）。
  - 提供「`app.openapi()` 與契約檔正規化後相等」的檢查，以及用 Pydantic 回應模型驗證回應 body 的 helper。
  - 正規化規則（R-17，2026-12-16 修訂）：契約檔是單一真相來源；比對 `(path, method)` 集合，以及每個 component schema 的屬性名稱、`required`、`type`、`enum`、`const`、`anyOf`／`oneOf`／`discriminator` 結構與 `$ref` 目標；忽略 `description`、`examples`、`example`、`summary`、`title` 與所有 `x-*` 鍵；**明確忽略 FastAPI 自動注入 `components/schemas` 的 `HTTPValidationError` 與 `ValidationError` schemas**；**正規化 `anyOf` 分支順序**（排序後比對）。差異時列出差異路徑。
  - 附自我檢查案例：對契約副本改動一個 `required` 或 `enum` 時必須判定不相等；只改 `description`、調換 `anyOf` 分支順序或加入 `HTTPValidationError`／`ValidationError` 時必須判定相等。
  - 契約測試任務（T082b、T094、T108、T121、T133、T149、T158）都使用這個工具。
- [x] T013 （完成 2026-12-16：32,726,016 bytes，SHA-256 一致；⛔ 未觸發；見 R-05）從不同網路或不同時間第二次獨立下載 `de440s.bsp`，比對大小 32,726,016 bytes 與 SHA-256 `c1c7feeab882263fc493a9d5a5b2ddd71b54826cdf65d8d17a76126b260a49f2`，結果寫回 research.md R-05。⛔ 不一致時停止並提報，不得寫入 manifest
- [x] T014 （完成 2026-12-16）依 R-05 撰寫 `backend/src/hbof/calendar/astronomy/ephemeris_manifest.json`（`file`、`url`、`bytes`、`sha256`、`source_last_modified`、`coverage`、`retrieved_at`）（依賴 T013）
- [x] T015 [P] （完成 2026-12-16：14 個測試，另含「非 https 的 mirror 一律拒絕」）撰寫 `backend/tests/unit/scripts/test_fetch_ephemeris.py`（SPEC-011，R-05），以本機假檔與 monkeypatch 的 `urlopen`（不依賴網路）驗證：
  - checksum 相符時保留檔案；不符時刪檔、以非零碼結束、不留下部分檔。
  - 逾時（30 秒）與指數退避重試（3 次）：短暫失敗後重試成功、連敗 3 次以非零碼失敗且不留殘檔。
  - `--local-file <path>`：從本機檔案複製並強制驗證 SHA-256（相符通過、不符刪檔失敗）。
  - 可選 mirror URL（`--mirror-url` 或 `HBOF_EPHEMERIS_MIRROR_URL`）：主來源失敗或指定 mirror 時取得檔案，且仍強制驗證大小與 SHA-256。
- [x] T016 （完成 2026-12-16：Red 14/14 → Green 14/14，見文末紀錄；mirror 在主來源 3 次都失敗後才使用）建立 `backend/scripts/fetch_ephemeris.py` 樁並執行 T015 確認 Red，再以只用標準庫（`urllib`、`hashlib`）的實作達成 Green：具備連線／讀取逾時（30 秒）、指數退避重試（3 次）、`--local-file` 與可選 mirror URL（`--mirror-url`／`HBOF_EPHEMERIS_MIRROR_URL`），所有來源一律強制驗證大小與 SHA-256（SPEC-011，R-05）。下載到 `backend/.cache/ephemeris/de440s.bsp`
- [x] T017 [P] （完成 2026-12-16：7 個測試，含 `socket.socketpair()` 與 asyncio event loop 仍可用）撰寫 `backend/tests/unit/test_network_isolation.py`：測試中任何 `socket.connect`／`create_connection` 都必須拋出指定例外
- [x] T018 （完成 2026-12-16：Red 6/7 → Green 7/7，見文末紀錄；唯一豁免為標準庫 `socket.socketpair()` 內部的 loopback 連線〔Windows 以 `connect` 模擬，asyncio 與 TestClient 需要〕）執行 T017 確認 Red，再實作 `backend/tests/conftest.py` 的 autouse 網路封鎖 fixture（monkeypatch，不新增 pytest-socket），達成 Green
- [x] T019 （完成 2026-12-16：actionlint 1.7.12 通過；**尚未在 GitHub 實際執行**〔repo 沒有 remote〕；`tests/reference`、`tests/integration` 與 `-m perf` 僅在目錄內沒有 `test_*.py`／`*_test.py` 時容許 pytest exit 5〔輸出 warning〕；一旦有測試檔仍 exit 5 即失敗〔放寬條件自動失效〕）建立 `.github/workflows/backend-ci.yml`：
  - `permissions: contents: read`；actions 以 commit SHA 釘選；以 `astral-sh/setup-uv` 鎖版。
  - lint job：`ruff format --check`、`ruff check`（含 `S`）。
  - type job：`pyright`。
  - test job：以 manifest SHA-256 為 key 的 `actions/cache`；cache miss 時，在測試前的獨立 step 執行 `scripts/fetch_ephemeris.py`。之後依序跑 `pytest tests/unit`、`tests/reference`、`tests/contract`、`tests/integration`，測試 step 不連網。
  - perf job（SPEC-011，R-14）：執行並完整記錄冷／熱 p50／p95／max（搭配 NumPy 向量化求根保留充足安全餘裕，維持穩定門檻 p95 > 1 秒時失敗；正式部署與選用暖身基準可搭配 `HBOF_WARMUP_YEARS` 防範共享虛擬化 runner 抖動，SC-009 冷／熱門檻不放寬）。
  - secrets job：Gitleaks binary 掃描完整歷史。
  - deps job：依 T009 結果執行 Trivy fs 或 pip-audit。觸發條件除 PR 外，另加每週排程（`on: schedule` cron），讓沒有新 PR 時也能偵測新揭露的漏洞；發現的 Critical／High 漏洞依 plan「依賴漏洞修補政策」限期修補（Critical 7 日、High 30 日，D3）。
- [x] T020 [P] （完成 2026-12-16：actionlint 通過；**尚未在 GitHub 實際執行**）建立 `.github/workflows/codeql.yml`（Python；PR、push main、排程），依 OD-08

**Checkpoint**：`T006–T008` 探查 → `T005` 一次定案 `pyproject.toml` → `T012` 跨平台 `uv.lock` 與 `uv sync --locked` 成功 → `T009–T010` 驗證通過 → `T010a` 與 `T013` 結果全數寫回 `research.md`；ruff、pyright 對空骨架通過；`T011` 契約正規化工具與網路隔離測試 Green

---

## Phase 2: Foundational（阻擋所有使用者故事）

**Purpose**：領域基礎模型、天文 adapter、獨立參考 fixture、農曆月表核心、公開端點安全基線、service 組裝骨架

**⚠️ CRITICAL**：本階段完成前不得開始任何使用者故事。2C（fixture 產生）不依賴產品程式碼，可與 2A、2B 平行進行

### 2A. 領域基礎模型、錯誤、設定與規則版本

> **RED GATE**：T021–T025 先寫，T026 確認 Red，才可進行 T027 之後的任務

- [x] T021 [P] （完成 2026-12-16：94 個測試；另含 SPEC-010 輸入模型 `bool` 防呆與其餘領域列舉對 openapi 的比對）撰寫 `backend/tests/unit/calendar/test_codes.py`。預期值以字面量表格撰寫，不以被測公式產生：
  - `SolarTermCode` 24 筆的視黃經、`kind`，以及「節」對應的月支（data-model §1.1）。
  - `ShichenCode` 13 筆的區間（§1.2）。
  - `GanZhi` 不變條件（`index % 10 == stem`、`index % 12 == branch`）。
  - `BoundaryFlagCode`、`LimitationCode` 的值與 openapi enum 一致。
- [x] T022 [P] （完成 2026-12-16：43 個測試）撰寫 `backend/tests/unit/calendar/test_errors.py`：
  - `CalendarErrorCode` 恰為 12 個領域碼（FR-031 共 13 個 `CAL_*`，其中 `CAL_RATE_LIMITED` 屬 HTTP 層），值等於 HTTP 錯誤碼字串。
  - `str(CalendarError)` 只含錯誤碼與固定訊息。
  - `details` 只接受白名單欄位，拒絕日期時刻、經度等輸入值；`details.field` 只接受已知欄位名稱或固定代碼 `"<unknown>"`（FR-031、FR-032、data-model §4）。
- [x] T023 [P] （完成 2026-12-16：64 個測試）撰寫 `backend/tests/unit/calendar/test_settings.py`：
  - 預設值（FR-027）。
  - 各合法值。
  - 未知欄位或未知值 → `CAL_UNKNOWN_RULE_SETTING`；`lunar_table_basis = utc_plus_9` 同樣回這個錯誤，不改用東八區（FR-014）。
  - `details`：已知欄位的值不合法時 `field` 為該欄位名稱、`allowed_values` 為允許值；未知欄位名稱（以合成金絲雀字串當鍵名）時 `field == "<unknown>"`，且金絲雀字串不出現在 `details` 與 `str(error)` 中（FR-032、data-model §1.3）。
  - 全部 24 種設定組合的 `version_summary_code` 符合 R-07 格式。
- [x] T024 [P] （Phase 2A 部分完成 2026-12-16：6 個測試；golden snapshot 仍待 `T165`）撰寫 `backend/tests/unit/calendar/test_rule_version.py`（SPEC-014，plan R3-14、research R-07）：
  - Phase 2A 驗證 `CALENDAR_RULE_VERSION == "1.0.0"`（SemVer）、`RuleManifest` 欄位齊全（data-model §2.13）與組裝確定性（同輸入永遠產出相等物件）；不建立生產碼草稿指紋登記表。
  - 待 Phase 8 `T165`（於 `T124` 時區清單與 `T141` 覆寫表定版後）再於本測試檔鎖定**純測試端 golden snapshot**（涵蓋敏感區間 30、節氣捨入與同分鐘規則、時辰區間、預設設定、D-TIME 政策、覆寫表內容雜湊、時區清單雜湊、星曆 SHA-256、Skyfield 版本與 tzdb 版本；參考時刻捨入模糊門檻屬測試政策〔TD-6〕，不納入 snapshot），此後任何規則內容變更未依 FR-030 升版即測試失敗。
- [x] T025 [P] （完成 2026-12-16：39 個測試，含掃描器自我檢查；另禁止 domain import `hbof.calendar.astronomy／timezone／application／api`）撰寫 `backend/tests/unit/test_architecture_boundaries.py`，以 AST 掃描強制：
  - `hbof/calendar/domain/**` 不 import fastapi、starlette、pydantic、skyfield、jplephem、numpy、zoneinfo、tzdata，也不使用 `datetime.now`、`time.time`、`random`、`os.environ`（憲法 II、VIII；python-interface §4）。
  - 只有 `hbof/calendar/astronomy/**` 可 import skyfield。
  - import `hbof.calendar` 不會載入 fastapi。
- [x] T026 （完成 2026-12-16：Red 180／246，見 Red／Green 紀錄）建立 `backend/src/hbof/calendar/domain/{models,errors,settings,rule_version}.py` 介面樁，執行 T021–T025 並確認 Red（失敗原因正確），記入 Red／Green 紀錄
- [x] T027 [P] （完成 2026-12-16；`bool` 防呆拋 `TypeError`）實作 `backend/src/hbof/calendar/domain/models.py`：data-model §1–§2 的全部 frozen dataclass（`slots=True`）與 `StrEnum`，包括代碼表、`GanZhi`、`NormalizedMoment`（以 `kind` 區分 `instant`／`window`，形狀與 openapi 一致；data-model §2.3，plan R7）、`TrueSolarTimeCorrection`、`SolarTerm`、`JieInterval`、`ShichenResult`、`LunarDate`、`LunarMonth`、`LunarYearInfo`、`LunarConversion`、`BoundaryFlag`、`CandidateSet`、`Limitation`、`Evidence`（精簡後的 5 個不重複欄位：`lichun_instant_utc`、`lunar_new_year_date`、`late_zi_advanced: bool | None`、`lunar_month_source: ... | None`、`day_pillar_anchor`，SPEC-002／SPEC-014，plan R3-02／R3-14）、`RuleManifest`、`CalendarResult`、`BirthMomentInput` 系列（選填欄位採 `T | None = None` 且數值欄位防呆拒絕 `bool` 當 `int`／`float`，SPEC-010）
- [x] T028 [P] （完成 2026-12-16）實作 `backend/src/hbof/calendar/domain/errors.py`（`CalendarError`、`CalendarErrorCode`、固定訊息表、`details` 白名單）
- [x] T029 [P] （完成 2026-12-16）實作 `backend/src/hbof/calendar/domain/settings.py`（具名設定、預設值、解析與驗證、`version_summary_code`）
- [x] T030 （完成 2026-12-16）實作 `backend/src/hbof/calendar/domain/rule_version.py`（純生產碼：`CALENDAR_RULE_VERSION` 與 `RuleManifest` 組裝；**不建立草稿指紋登記表、不寫任務編號進 `src/`**，SPEC-014，plan R3-14）（依賴 T027、T029）
- [x] T031 （完成 2026-12-16：246 passed；ruff、pyright strict 通過）執行 T021–T025 確認 Green，記入紀錄

### 2B. 天文 adapter：星曆、D-TIME 時間尺度、求根

> **RED GATE**：T032–T034 先寫，T035 確認 Red

- [x] T032 [P] （完成 2026-12-16：10 個測試；另建 `tests/unit/calendar/astronomy/conftest.py`，以 `HBOF_EPHEMERIS_PATH`〔未設定時用 `backend/.cache/ephemeris/de440s.bsp`〕載入真實星曆，檔案缺失時 `pytest.fail`、不 skip）撰寫 `backend/tests/unit/calendar/astronomy/test_ephemeris.py`：
  - 依 manifest 驗證 SHA-256；不符或檔案缺失時拋出 `EphemerisIntegrityError`。
  - 只從 `HBOF_EPHEMERIS_PATH` 的本機路徑載入；不下載；timescale 使用 `builtin=True`。
- [x] T033 [P] （完成 2026-12-16：77 個測試。ΔT 字面值取自 NASA GSFC Espenak & Meeus `deltatpoly2004.html`〔1900.0 = −2.79、1950.0 = +29.07〕與 `deltat2004.html` Table 2〔1955.0 = +31.1、1970.0 = +40.2〕；TAI−UTC 取自 IERS Bulletin C `Leap_Second.dat`〔Bulletin 72，全 28 列〕；皆 2026-12-16 取得，URL 註記於測試檔。1900 年差 0.815 秒 ≤ 1 秒，⛔ 未觸發。1900 年 ΔT 採 GSFC 多項式值 −2.79 s（表 1 整數秒 −3 s 不足以支撐 1 秒比對；專案負責人 2026-12-16 確認））撰寫 `backend/tests/unit/calendar/astronomy/test_time_scale.py`，鎖定 D-TIME 三段定義（R-04、OD-05）：
  - 1972 年前以 `Time.ut1` 換算。斷言 1900 與 1950 的 TT−民用時間，與獨立 ΔT 表（NASA GSFC／Espenak 歷史 ΔT 字面值）相差 ≤ 1 秒。（T001 審查資訊：Skyfield 1.55 的 1900 年 ΔT 為 −1.98 秒、寿星為 −2.30 秒；GSFC 表值未查證，撰寫字面值時留意 1900 年附近的餘裕，不得因此放寬 1 秒。）
  - 1972–2016 依閏秒表（IERS Bulletin C 字面值，例：1980-01-01 TAI−UTC = 19 s，2017-01-01 = 37 s）。
  - 最後已知閏秒之後固定 `UTC = TT − 69.184 s`。
  - 1972-01-01 接縫 |UTC − UT1| < 1 秒。
- [x] T034 [P] （完成 2026-12-16：21 個測試；合成線性模型〔解析根〕與非線性模型〔根兩側 ±0.01 秒殘差變號〕、批次呼叫次數 ≤ 32 且每次含整批；真實星曆 smoke：2024 立春對素材 §8.2、2025 朔對素材 §8.3 正月初一 2025-01-29〔UTC+8〕）撰寫 `backend/tests/unit/calendar/astronomy/test_events.py`：
  - 以可注入的合成黃經函式驗證 NumPy 向量化批次括區間（±3 日）＋二分法求根收斂 ≤ 0.01 秒（單年 24 節氣與全年朔一次向量化求解，與單點結果一致，SPEC-011，R-03）。
  - `wrap180` 在 0°／360°（春分）正確。
  - 朔的 `g(t)` 向量化求根。
  - smoke：2024 立春精確時刻與素材 §8.2 的 2024-02-04T08:27Z 相差 ≤ 60 秒。
- [x] T035 （完成 2026-12-16：Red 107／108，原因全為 `NotImplementedError`，見 Red／Green 紀錄）建立 `backend/src/hbof/calendar/astronomy/{ephemeris,time_scale,events}.py` 介面樁，執行 T032–T034 確認 Red
- [x] T036 （完成 2026-12-16：`EphemerisIntegrityError` 定義於此，由 2F 再匯出；Skyfield 無型別資訊，以 `importlib` 動態匯入＋`Protocol`／`cast` 型別邊界通過 pyright strict，未用任何 ignore）實作 `backend/src/hbof/calendar/astronomy/ephemeris.py`（本機載入、SHA-256 驗證、只載入一次）
- [x] T037 （完成 2026-12-16：`CivilTimeScale.to_civil_utc`／`to_tt_jd`；閏秒表沿用鎖定版 Skyfield 1.55 內建表〔末筆 2017-01-01 = 37 s〕）實作 `backend/src/hbof/calendar/astronomy/time_scale.py`（D-TIME：1972 年前用 `Time.ut1`，之後依閏秒，最後閏秒之後固定 TAI−37 s）
- [x] T038 （完成 2026-12-16：`ecliptic_frame` 經 Skyfield API 文件與 1.55 原始碼確認為當日真黃道與真春分點，已寫回 research R-03；1899–2101 全部年份求根無括區間錯誤，每年 12–13 朔）實作 `backend/src/hbof/calendar/astronomy/events.py`：
  - 以 **NumPy 向量化批次求值**計算單年 24 節氣（15° 倍數）與全年朔的精確時刻求根（維持收斂容差 ≤ 0.01 秒），以地心視黃經、當日真黃道與真春分點為準，提升冷年份與 CI 效能（SPEC-011，plan R3-11、research R-03／R-14）。
  - 實作前以 Skyfield 文件確認 `ecliptic_frame` 定義，結果寫回 research.md R-03。
- [x] T039 （完成 2026-12-16：108 passed，見 Red／Green 紀錄）執行 T032–T034 確認 Green

### 2C. 獨立參考 fixture（R-13、OD-06；不依賴產品程式碼）

> fixture `MUST` 在使用它的測試之前產生。所有產生腳本**無例外全面禁止** import `hbof`、`skyfield`、`jplephem`（R3-14）。`T041`（`_provenance.py`）為 `T043`–`T048`、`T049a` 的前置依賴（SPEC-009）。原始檔只放 `backend/.cache/reference-raw/`，provenance 記錄其 SHA-256。只提交衍生事實表。HKO 與中研院資料不提交、不在 CI 使用

- [x] T040 [P] （完成 2026-12-16：32 個測試＝15 個違規片段＋8 個乾淨片段自我檢查、tools 目錄非空、8 個 tools 腳本逐檔掃描；`importlib.import_module`／`__import__` 的模組名非字串字面量時亦判違規）撰寫 `backend/tests/reference/test_tools_independence.py`：AST 掃描 `backend/tests/reference/tools/**/*.py`（SPEC-014，plan R3-14、research R-13）：
  - **無例外全面禁止** import `hbof`、`skyfield`、`jplephem`（含 `import ...`、`from ... import`、`importlib`／`__import__` 呼叫；已移除 `dump_skyfield_delta_t.py` 允許清單與豁免機制），防止被測系統或其天文引擎參與產生參考基準。
  - 自我檢查案例：掃描合成的違規片段（import `hbof`、import `skyfield`、`importlib.import_module("jplephem")`）時一律判定違規；乾淨標準庫與 `lunar_python`／`ephem` 片段判定通過。
- [x] T041 [P] （完成 2026-12-16：只用標準庫；https 限定、通用 User-Agent、每次請求前延遲 1 秒；provenance 另記錄 fixture 列數、LF 正規化內容 SHA-256 與腳本／helper SHA-256；`THIRD_PARTY_NOTICES.md` 已由 T050 補齊）建立 `backend/tests/reference/tools/_provenance.py`（寫出 `*.provenance.json`：來源、URL、查詢參數、取得時間、原始檔 SHA-256、腳本版本、`time_scale`、`rounding`、授權與出處聲明）與 `backend/tests/reference/fixtures/THIRD_PARTY_NOTICES.md` 骨架（**前置任務**：`T043`–`T048`、`T049a` 須等本任務完成後方可平行啟動，SPEC-009）
- [x] T042 [P] （完成 2026-12-16：39 個測試；另檢查 provenance 的列數與內容雜湊等於 CSV〔防手改〕、腳本雜湊等於現行 tools 腳本、無 HKO／中研院來源與存取金鑰、每個 provenance 的 `attribution` 逐字出現在 `THIRD_PARTY_NOTICES.md`）撰寫 `backend/tests/reference/_fixtures.py`（CSV 載入器）與 `backend/tests/reference/test_fixture_provenance.py`：每個 fixture CSV 都有 provenance，必要欄位齊全；每個來源都出現在 `THIRD_PARTY_NOTICES.md`
- [x] T043 [P] （完成 2026-12-16：2,727 列；模糊 437／2,412 個節 = 18.12%；另含 2026–2028 中氣 36 列供 CWA 全 24 節氣比對，見 research R-13「2C 實作結果」）（依賴 T041）撰寫並執行 `backend/tests/reference/tools/build_solar_terms_shouxing.py`（`lunar_python` 的 `Lunar.getJieQiTable()`），產生 `backend/tests/reference/fixtures/solar_terms.csv`＋provenance：
  - SC-001 抽樣年份：1900、1910……2100 與 2024、2025，共 23 年 × 24 筆（`sc001_sample = true`）。
  - SC-005 全範圍（D2，2026-12-15）：其餘年份 1900–2100 的全部「節」，使全範圍合計約 2,412 個「節」；另含區間端點 1899-12 的大雪（與 1899 冬至）及 2101-01 的小寒。
  - ≤ 2026 年以來源自身 UT 記錄（`time_scale=UT1`；寿星以自身 ΔT 換算）。1972 年前所需的 ΔT 一律取自來源自身，`MUST NOT` 使用 Skyfield 的 ΔT（R-04）。
  - > 2026 年以 `ShouXingUtil.dtT` 換回 TT，再以定義式 `UTC = TT − 69.184 s` 產生民用欄位（R-04）。
  - 欄位依 R-13，含捨入模糊欄位 `rounding_ambiguous`（**只依寿星精確秒數** `|sec − 30| ≤ 5` 秒判定）、`T_low`（向下取整分鐘）、`T_high`（向上取整分鐘）（R-08、plan TD-6，2026-12-15 修訂）。provenance 記錄測試政策版本（例：`rounding-ambiguity@2026-12-15`）與門檻 5 秒，並重新量測、記錄模糊筆數與占比（參考值：T001 審查者原型對全部 2,412 個「節」實測 18.1%，整數秒理論值 11/60 ≈ 18.3%；以本任務的量測為準，SPEC-011，plan R5）。
- [x] T044 [P] （完成 2026-12-16：2,727 列，與 T043 列集合相同；視黃經用 `g_ra`／`g_dec`＋`Ecliptic(epoch=d)`，寿星 vs PyEphem TT 最大差 18.44 秒）（依賴 T041）撰寫並執行 `backend/tests/reference/tools/build_solar_terms_pyephem.py`，產生 `fixtures/solar_terms_pyephem.csv`＋provenance：
  - 涵蓋與 T043 相同的列集合（2026-12-15 擴大，SPEC-003，plan R1）：SC-001 抽樣年份全 24 節氣（`sc001_sample = true`），以及 1900–2100 其餘年份的全部「節」與區間端點（1899-12 大雪、1899 冬至、2101-01 小寒），使 SC-005 的每一個「節」都有第二個獨立算法來源。
  - 在 tools 內自寫 15° 倍數求根。
  - 以 `ephem.delta_t` 換回 TT。
  - 民用欄位依 D-TIME：1972 年前用來源 UT；1972 年後依 tools 內的閏秒字面表；最後閏秒之後為 TT − 69.184 s。
  - **不**輸出捨入模糊欄位：PyEphem 只用於 ±60 秒交叉核對（T051），不參與模糊判定（R-08、plan TD-6，2026-12-15 修訂）。
- [x] T045 [P] （完成 2026-12-16：15 年 × 4 = 60 列，apiversion 4.0.1；對寿星最大差 35 秒）（依賴 T041；2026-12-16 精簡，SPEC-012，plan TD-4／R3-12）撰寫並執行 `backend/tests/reference/tools/fetch_usno_seasons.py`：以 USNO `/api/seasons` 取得 **1900–2026** 抽樣年份（取 T043 中 `sc001_sample = true` 且 `year ≤ 2026` 者）的春分、夏至、秋分、冬至（UT1、分鐘），產生 `fixtures/solar_terms_usno.csv`＋provenance（`|Δ| ≤ 60 秒`，必過）。不抓取 NASA GSFC `delta_t_gsfc.csv`，亦不設 > 2026 ΔT 來源查證與停止規則（遠期 > 2026 節氣由寿星＋PyEphem 雙源於 TT 尺度交叉核對，R-04、R-13）
- [x] T046 [P] （完成 2026-12-16：節氣 72 列〔2026–2028 × 24〕、農曆月首 359 個〔含 11 個閏月〕。`opendata.cwa.gov.tw` 憑證不符 Python 3.14 `VERIFY_X509_STRICT`〔Missing Subject Key Identifier〕，依專案負責人 2026-12-16 決定，兩個資料檔改以 `curl` 正常憑證驗證〔Schannel，未用 `-k`〕下載至 `backend/.cache/reference-raw/cwa/`，腳本 1.1.0 以 `--raw-dir` 讀本機原始檔與 curl `--write-out` 紀錄；中繼資料與授權頁仍由腳本以 https 取得；見 research R-13）（依賴 T041）撰寫並執行 `backend/tests/reference/tools/fetch_cwa_calendar.py`：下載 data.gov.tw 資料集 157677，產生 `fixtures/cwa_solar_terms_2026_2028.csv`（全 24 節氣，UTC+8 分鐘）與 `fixtures/cwa_lunar_2022_2050.csv`（月首），各附 provenance。顯名依政府資料開放授權條款第 1 版附件格式
- [x] T047 [P] （完成 2026-12-16：釘選 commit `416e56b259b60f2d478dd1975247c081d991fc41`，2,473 個月、73 個閏月）（依賴 T041）撰寫並執行 `backend/tests/reference/tools/build_lunar_dotnet.py`：從釘選 commit 的 dotnet/runtime `ChineseLunisolarCalendar` `.cs` 原始碼解析 `s_yinfo`，產生 `fixtures/lunar_month_starts_dotnet.csv`（公曆 1901-02-19～2101-01-28（2101-01-29 為下一個正月初一））＋provenance（含 commit SHA）
- [x] T048 [P] （完成 2026-12-16：2,513 個月，1898-12-13～2102-02-16）（依賴 T041）撰寫並執行 `backend/tests/reference/tools/build_lunar_shouxing.py`：產生 `fixtures/lunar_month_starts_shouxing.csv`（含 1898 年冬至所在月起至 2101 年之後的緩衝）＋provenance
- ~~T049~~（已於 2026-12-16 R3-14 精簡移除：D-TIME 遠期採固定 `UTC = TT − 69.184 s`，不再產出 `skyfield_delta_t_1899_2101.csv`，亦同步移除 T040 AST 豁免清單）
- [x] T049a [P] （完成 2026-12-16：32 列；(a)(b)(c) 已於 `lunar_python` 1.5.0 重新確認並記入 provenance；`not_covered` 7 欄，見 research R-13）（依賴 T041）撰寫並執行 `backend/tests/reference/tools/build_sexagenary_cases_shouxing.py`（憲法 V-3；R-13「素材基準案例交叉核對」），產生 `backend/tests/reference/fixtures/sexagenary_cases.csv`＋`sexagenary_cases.provenance.json`：
  - `MUST NOT` import `hbof`；以 `lunar_python` 的 `EightChar` 計算，並依各案例的晚子時設定**明確指定** sect（不依賴預設值）；輸入為 UTC+8 民用時刻。
  - 案例：八字素材 §19 案例 1–6（案例 4 2024-02-03 12:00 的素材預期值已於 2026-12-15 更正為癸卯 乙丑 丁酉 丙午，素材 v2.1.1，SPEC-001）；`li-fa-he-xin.md` §8.1 阿哲 1996-06-18（時辰不詳）、§8.2 2024-02-04 16:00／17:00（同時代表 US3 #2 立春交接日前後兩組候選）、§8.3 2025-01-30 12:00；spec US2 #2（1949-10-01 12:00、2000-01-01 12:00）、US2 #3（2024-02-10 23:30 的 `no_advance` 與 `no_advance`＋`next_day` 變體）；「春節在立春之後」2024-02-05 12:00。
  - 2026-12-15 補入（C2；R-13）：
    - US2 #4（§11.3）：22:59、23:00、23:59、00:00、00:59、01:00 六個時刻的時柱與日柱（預設設定）；日期選一個非節交接的連續兩日，記入 provenance。
    - 2024-02-29、2000-02-29 的四柱（Edge Case 閏年 2 月 29 日）。
    - 1900-01-01（1900 立春前）的年柱己亥；2100-12-31 23:30 晚子時進日（日柱為 2101-01-01 的日柱）。
    - 除夕 2024-02-09 23:30（預設設定）：四柱與原農曆日期（癸卯年十二月三十）；有效農曆日期若無法以 `lunar_python` 直接表達，標為 `not_covered`。
    - US3 #3（只知辰時，分別取時辰內有節交接與沒有節交接的日期）與 US3 #5（等級 D，「節」交接日）：候選年柱與月柱，以 `lunar_python` 在候選窗口的起點與終點各算一次取得（辰時 07:00 與 08:59、整日 00:00 與 23:59）。
  - 欄位依 R-13：立春界與農曆年界的年柱、月柱、日柱、時柱、農曆日期。時辰不詳的案例只輸出年、月、日柱（與農曆日期），時柱留空。
  - **素材版本**（第 2 輪審查 SPEC-R2-005，plan R16）：provenance 除素材章節外，另記錄每個素材檔的檔名、檔頭 `version`（八字素材為 `2.1.1`，含 §19 案例 4 勘誤）與產生當時該檔的 git blob SHA（`git hash-object`），讓素材勘誤前後產生的 fixture 可以區分。
  - 某設定組合無法以 `lunar_python` 的 sect 直接表達時，該欄位標為 `not_covered` 並在 provenance 寫明原因；`MUST NOT` 在 tools 內以自寫規則補算。
  - **寿星語意限制**（SPEC-004，plan R3；R-13「寿星與 spec 的語意差異」；以下語意為 T001 審查者以 `lunar_python` 1.5.0 實測，`MUST` 在鎖定版本上重新確認並記入 provenance）：
    - (a) **案例日期選取**：US3 #3、#5 選用的「節」交接，寿星精確時刻 `MUST` 距候選窗口兩端各 ≥ 2 分鐘，且不屬捨入模糊（寿星秒數 `|sec − 30| > 5`）；時區限 `Asia/Taipei`，日期不在 DST 期間，也不在 1937–1945 東九區期間。原因：寿星以精確秒比較節氣（2024 立春 16:27:07，16:27:00 仍回交接前），spec 以捨入到分鐘、左閉右開判定。選取理由（含精確時刻與距端點分鐘數）記入 provenance。
    - (b) **sect 對照**：sect=1 ＝ 進一日＋次日日干推時干（`advance＋follow_day_pillar`、`advance＋next_day`）；sect=2 ＝ 不進日＋次日日干推時干（`no_advance＋next_day`）。`no_advance＋follow_day_pillar`（與 `no_advance＋original_day` 結果相同，US2 #3 主案例的甲子時）與 `advance＋original_day` 的**時柱**標 `not_covered`；其日柱分別以 sect=2、sect=1 取得。
    - (c) **除夕**：2024-02-09 23:30 的 `year_pillar_lunar_new_year` 與有效農曆日期**一併**標 `not_covered`（寿星沒有「晚子時進位後有效農曆日期」的年界 API；`getYearInGanZhi()` 依民用日期回癸卯、`getYearInGanZhiExact()` 依立春精確時刻回甲辰，兩者 `MUST NOT` 用來代替），由 T105、T106 的字面量預期值涵蓋。
- [x] T049b （完成 2026-12-16：55 個測試；51 個素材字面值中 48 個一致、3 個 `not_covered` 以 `NotCoveredReport` 警告列入報告；⛔ 未觸發，結果已寫入 research R-13）撰寫並執行 `backend/tests/reference/test_material_vs_independent.py`（只比對 `sexagenary_cases.csv` 與素材的預期值，不使用任何產品程式碼）：
  - 素材預期值以字面量表格撰寫，並註明出處章節。§19 案例 4 以 2026-12-15 更正後的素材值撰寫：2024-02-03 12:00 → 癸卯（39）乙丑（1）丁酉（33）丙午（42）；素材已在實作前由專案負責人核准更正（原寫戊午，與素材 §6.6 五鼠遁及寿星不一致；T001 審查 SPEC-001，spec Clarifications 2026-12-15），本測試 `MUST NOT` 再以戊午為預期值。出處章節包括 §19 案例 1–6、§8.1–§8.3、§11.3、spec US2 #2、#3、#4、#6、US3 #2、#3、#5、Edge Cases 的閏年 2 月 29 日、範圍邊界與除夕晚子時、Clarifications 2026-12-14 的春節在立春之後案例。
  - 字面表註明所依據的素材版本（八字素材 `2.1.1`）；fixture provenance（T049a）記錄的素材版本與字面表不一致時測試失敗，提示須先依憲法「開發流程與品質關卡」第 7 點重新核對素材與 fixture（SPEC-R2-005，plan R16）。
  - 逐欄比對；`not_covered` 欄位列入測試報告，不得當作通過，改由 T105 的字面量規則測試涵蓋。
  - 素材與 spec 沒有給出字面預期值的案例（例如 2024-02-29、2000-02-29 的四柱、§11.3 六個時刻的干支），不在本測試比對；fixture 值直接作為 T106、T120 的獨立預期值。
  - ⛔ 任何不一致：停止並提報專案負責人，先查證並修正素材（憲法原則 V），再更新測試；`MUST NOT` 修改 fixture 值或改寫預期值來遷就。結果記入 research.md R-13（依賴 T049a）
- ~~T049c~~（已於 2026-12-16 R3-12／R3-14 精簡移除：T045 不再查證 > 2026 ΔT 來源、T049 已移除，無須另立 2C 收斂寫回 `research.md` R-04 任務）
- [x] T050 （完成 2026-12-16：含 CWA 顯名段落與 curl 取得方式說明）補齊 `backend/tests/reference/fixtures/THIRD_PARTY_NOTICES.md`：.NET（MIT）、`lunar_python`（MIT）、PyEphem（MIT）的授權聲明；CWA 顯名；USNO 出處說明（已移除 GSFC acknowledgment，SPEC-012／SPEC-014）（依賴 T041、T043–T048、T049a）
- [x] T051 （完成 2026-12-16：8 個測試，含 CWA 兩項，T046 fixture 產生後全部通過）撰寫 `backend/tests/reference/test_fixture_cross_source.py`（只比對 fixture 之間，不用產品程式碼）：
  - 節氣：寿星 vs PyEphem（TT）、寿星 vs CWA 2026–2028，時間尺度依 R-04 處理，|Δ| ≤ 60 秒。
  - 寿星 vs PyEphem 比對 `solar_terms.csv` 的**全部列**（2026-12-15 擴大，SPEC-003，plan R1）：SC-001 抽樣年份全 24 節氣，以及 1900–2100 全部「節」與區間端點；兩份 fixture 的列集合 `MUST` 完全相同（缺列即失敗）。每一個 SC-005 參考時刻因此都有兩個獨立算法來源互相核對。
  - 寿星 vs USNO：僅針對 **1900–2026** 抽樣年份之二分二至（`|Δ| ≤ 60 秒`，必過；已移除 > 2026 TD-4 公式與 `delta_t_gsfc.csv` 依賴，SPEC-012，plan R3-12）。
  - 農曆：.NET vs 寿星（1901-02-19～2101-01-28）、.NET vs CWA（2022–2050），月首與閏月完全一致。
- [x] T052 （完成 2026-12-16：寿星 vs PyEphem 18.44 秒、vs USNO 35 秒、vs CWA 2026–2028〔72 列〕35 秒；.NET vs 寿星月首完全一致；.NET vs CWA 2022–2050 的 359 個月首、11 個閏月與 358 個月長完全一致；⛔ 未觸發；結果已寫入 research R-13）執行 T040、T042、T051。⛔ 任何來源間相差超過 1 分鐘或農曆月首不一致時，停止並提報專案負責人；`MUST NOT` 放寬容差或修改 fixture 值。結果記入 research.md R-13

### 2D. 農曆月表核心（GB/T 33661 規則，雙向查表）

> US2、US3 需要有效農曆日期、正月初一與農曆輸入，所以月表核心放在 Foundational；全範圍權威驗證與覆寫治理在 US4
>
> **RED GATE**：T053–T055 先寫，T056 確認 Red

- [x] T053 [P] （完成 2026-12-16：21 個測試）撰寫 `backend/tests/unit/calendar/test_lunar_builder.py`（合成事件）：
  - 含冬至的月為十一月。
  - 十一月到下一個十一月之間有 13 個月時，第一個無中氣月為閏月，名稱沿用前月。
  - 大小月由相鄰朔日差決定。
  - 朔與中氣的日期以精確時刻落在哪一個 UTC+8 日期判定，不先捨入到分鐘。案例：朔在 23:59:59 與 00:00:01；中氣在 23:59:54（R-06 的 1979 大寒情境）。
- [x] T054 [P] （完成 2026-12-16：78 個測試；覆寫表載入改以 `data/lunar_overrides.py` 讀檔、領域 `parse_lunar_overrides` 純文字驗證）撰寫 `backend/tests/unit/calendar/test_lunar_calendar.py`（合成月表）：
  - 公曆 ↔ 農曆雙向查表與往返一致。
  - 不存在的日期 → `CAL_INVALID_LUNAR_DATE`：該年沒有的閏月、小月三十、月 0／13、日 0／31（FR-012）。
  - 覆寫表套用後月份 `source = authority_override`。
  - 覆寫表載入驗證：每列必須有 source、url、retrieved_at、reason、approved_by、approved_date；缺核准欄位的列拒絕載入。
- [x] T055 [P] （完成 2026-12-16：14 個測試；.NET 表比對限抽查年份 1978、1979、1996、2023、2024、2025、2033，全範圍逐日比對屬 T130）撰寫 `backend/tests/reference/test_lunar_core_spot.py`，以真實星曆對照 `lunar_month_starts_dotnet.csv` 與素材抽查。本測試**不使用** service fixture（真實 service fixture 在 T084 才建立）：直接以 `astronomy/ephemeris.py` 從 `HBOF_EPHEMERIS_PATH` 載入星曆，組合 `astronomy/events.py`（T038）求得的精確朔與中氣、`domain/lunar_builder.py` 與 `domain/lunar_calendar.py` 產生月表後查詢：
  - 2024 正月初一 2024-02-10、2025 正月初一 2025-01-29。
  - 1996-06-18 → 1996 年五月初三（§8.1）。
  - 2025 閏六月 2025-07-25～08-22。
  - 2033 閏十一月（2033-11-22 與 2033-12-22 都是十一月）。
  - 2024-02-09 → 癸卯年十二月三十。
- [x] T056 （完成 2026-12-16：Red 113／113，原因全為 `NotImplementedError`，見 Red／Green 紀錄）建立 `backend/src/hbof/calendar/domain/{lunar_builder,lunar_calendar}.py` 介面樁，執行 T053–T055 確認 Red
- [x] T057 （完成 2026-12-16：真實星曆建 1898-12～2101-11 共 2,511 個月，完整農曆年 1899–2100）實作 `backend/src/hbof/calendar/domain/lunar_builder.py`（純函式：精確朔與中氣 → 1899–2101 農曆月表）
- [x] T058 （完成 2026-12-16：覆寫表版本標記 `2026-12-16.0`、0 列；讀檔在 `backend/src/hbof/calendar/data/lunar_overrides.py`）實作 `backend/src/hbof/calendar/domain/lunar_calendar.py`（雙向換算、合法性檢查、`LunarYearInfo`、覆寫表套用），並建立只含表頭與版本標記的 `backend/src/hbof/calendar/data/lunar_authority_overrides.csv`（欄位：lunar_year、month、is_leap、start_date、source、url、retrieved_at、reason、approved_by、approved_date；後續覆寫表內容雜湊將於 T165 納入純測試端 golden snapshot）
- [x] T059 （完成 2026-12-16：113 passed，見 Red／Green 紀錄）執行 T053–T055 確認 Green

### 2E. 公開端點安全基線與共用錯誤框架（FR-031、FR-032、FR-035）

> **RED GATE**：T060–T069（含 T063a）先寫，T070 確認 Red

- [x] T060 [P] （完成 2026-12-16：84 項測試〔含參數化〕；`HBOF_ENV` 未設定時預設 `production`）撰寫 `backend/tests/unit/shared/test_config.py`：
  - `HBOF_CORS_ALLOWED_ORIGINS` 解析：含 `*`、含路徑或非 https 時拒絕啟動；開發環境只接受明列的完整 origin，例如 `http://localhost:5173`（埠號萬用等任何萬用字元一律拒絕，FR-035）；空值代表不允許任何跨來源。
  - `HBOF_ENV` 的合法值。
  - 限流預設：每分鐘 60 次、突發 20 次（OD-10）。
  - `HBOF_TRUSTED_PROXIES`（支援單一 IP／CIDR、IPv4／IPv6，空值＝不信任任何代理，SPEC-004）、路徑前綴請求大小上限（SPEC-013）與選用 `HBOF_WARMUP_YEARS`（SPEC-011）。
- [x] T061 [P] （完成 2026-12-16：37 項測試；另以契約 `components/schemas` 比對錯誤模型）撰寫 `backend/tests/unit/shared/test_errors_http.py`：
  - `ErrorResponse` 格式 `{error:{code,message,details,request_id}}`。
  - 21 個錯誤碼與 HTTP 狀態碼的對應（openapi `ErrorCode`）。
  - `message` 依錯誤碼查表，不內插輸入值。
  - `RequestValidationError` → 400 `API_REQUEST_MALFORMED`，`details.fields` 只列欄位路徑，不回顯輸入；未知鍵等不屬契約的路徑段一律以 `"<unknown>"` 取代（research R-10）。
  - 未處理例外 → 500 `API_INTERNAL_ERROR`，不含細節；404 → `API_NOT_FOUND`；405 → `API_METHOD_NOT_ALLOWED`。
- [x] T062 [P] （完成 2026-12-16：11 項測試；白名單另含僅由例外類型產生的 `exc_type`）撰寫 `backend/tests/unit/shared/test_logging.py`：
  - JSON formatter 只輸出白名單欄位（`ts, level, event, request_id, method, route, status, duration_ms, error_code`），丟棄其他 extra。
  - 記錄例外時只記例外類型與 `request_id`，不記 `str(exc)`。
- [x] T063 [P] （完成 2026-12-16：22 項測試）撰寫 `backend/tests/unit/shared/http/test_rate_limit.py`（注入時鐘，完全確定）：
  - 突發 20 次後回 429，附 `Retry-After ≥ 1` 與 `CAL_RATE_LIMITED`；每分鐘補 60。
  - 每個 IP 各自計數；IPv6 以 /64 為 key。
  - key 上限 10,000，以 LRU 淘汰。
  - 直接讀取 `TrustedProxyMiddleware`（`T074a`）解析後的 client IP，**不重複解析 `X-Forwarded-For` 或重複檢查 `trusted_proxies`**（SPEC-004，plan R3-04）。
  - `/healthz` 不受限流。
- [x] T063a [P] （完成 2026-12-16：23 項測試）撰寫 `backend/tests/unit/shared/http/test_trusted_proxy.py`（單一反代理標頭責任層，SPEC-004，plan R3-04、research R-09）：
  - 受信任代理清單（單一 IP 與 CIDR、IPv4／IPv6）比對；空清單不信任任何代理。
  - socket peer 屬於受信任代理時，對多跳 `X-Forwarded-For` **由右向左**剝除所有受信任代理取得最右未信任 client IP，驗證攻擊者在最左側偽造 `X-Forwarded-For` 無法偽冒 IP 繞過限流；同步解析 `X-Forwarded-Proto` 決定 scheme。
  - socket peer 不在受信任代理清單時，完全忽略 `X-Forwarded-For` 與 `X-Forwarded-Proto`，一律採用 socket peer 與原始 scheme。
- [x] T064 [P] （完成 2026-12-16：19 項測試）撰寫 `backend/tests/unit/shared/http/test_origin_guard.py`：
  - 不允許的 `Origin`（包含沙箱 iframe 送出的 **`Origin: null`**，SPEC-004）→ 403 `API_ORIGIN_NOT_ALLOWED`（JSON）；以 spy 確認 handler 未被呼叫；回應沒有 `Access-Control-Allow-Origin`。
  - 不允許來源（含 `Origin: null`）的預檢請求被拒並回 403 JSON。
  - 允許的 origin 放行；不帶 `Origin` 的非瀏覽器客戶端請求照常處理；任何情況都不使用萬用字元。
- [x] T065 [P] （完成 2026-12-16：10 項測試；`/healthz` 豁免 HTTPS 檢查（供容器內 HEALTHCHECK；專案負責人 2026-12-16 核准），豁免路徑仍附 HSTS，其餘路徑照常回 403）撰寫 `backend/tests/unit/shared/http/test_https_guard.py`：
  - 正式模式下，直接讀取 `TrustedProxyMiddleware`（`T074a`）解析後的 scheme，非 `https` 一律回 403 `API_HTTPS_REQUIRED`（不重複解析 `X-Forwarded-Proto` 或重複檢查 `trusted_proxies`，SPEC-004，plan R3-04）。
  - 正式模式回應附 `Strict-Transport-Security`。
  - 開發模式不作用。
- [x] T066 [P] （完成 2026-12-16：13 項測試）撰寫 `backend/tests/unit/shared/http/test_body_limit.py`（SPEC-013，plan R3-13）：
  - 支援可設定預設上限（如 64 KiB）與**依路徑前綴覆寫上限**（`/api/v1/calendar/` 鎖定 4 KiB），超過對應上限（含沒有 `Content-Length` 的 chunked 本文）→ 413 `API_PAYLOAD_TOO_LARGE`。
  - 測試不同路徑前綴套用不同上限（如 `/api/v1/calendar/` 超過 4 KiB 被拒，其他路徑於預設上限內放行），確保未來元辰宮模組長段自由自述相容。
- [x] T067 [P] （完成 2026-12-16：17 項測試）撰寫 `backend/tests/unit/shared/http/test_security_headers.py`（SPEC-015，plan R3-15、research R-09）：
  - 所有回應（含錯誤）都帶 `X-Content-Type-Options: nosniff`、`Referrer-Policy: no-referrer`、`Content-Security-Policy: default-src 'none'; frame-ancestors 'none'`。
  - `Cache-Control` 依端點敏感度區分：POST 請求、`/healthz` 與**所有錯誤回應**（4xx／5xx）一律固定 `Cache-Control: no-store`；純公開無個資 GET 端點（`/api/v1/calendar/solar-terms/{year}`、`/api/v1/calendar/lunar/years/{lunar_year}`）於 200 成功回應使用 `Cache-Control: public, max-age=86400`。
- [x] T068 [P] （完成 2026-12-16：8 項測試）撰寫 `backend/tests/unit/shared/http/test_access_log.py`：
  - 只記 method、路由樣板、status、`duration_ms`、`request_id`、`error_code`；不記實際路徑參數、query 或 body。
  - 明確驗證 **404 未匹配任何路由時 `route` 固定記錄 `"<unmatched>"`**，絕不回退記錄 `request.url.path`（SPEC-004，plan R3-04、research R-09）。
  - 每個回應都帶隨機的 `X-Request-Id`。
- [x] T069 [P] （完成 2026-12-16：18 項測試已撰寫〔含依 `/healthz` 豁免 HTTPS guard 決定新增的 1 項〕；`hbof.main` 與 `hbof.calendar` 匯出延遲 import，T083 前各測試以 `ModuleNotFoundError` 個別失敗、不中斷整體收集；Red 依 T070 於 T083 確認）撰寫 `backend/tests/integration/test_app_factory.py`：
  - `create_app()` 在正式環境關閉 `/docs`、`/redoc`。
  - `/healthz` 正常時回 200 `{status, calendar_rule_version}`；lifespan 尚未就緒或優雅關閉中（透過可控制 readiness state）回 503 `API_SERVICE_UNAVAILABLE`（R-17、R3-11）。
  - 以測試鎖定包含 `TrustedProxyMiddleware` 與 `CORSMiddleware` 的**完整 middleware 洋蔥順序**（外→內，SPEC-004，plan R3-04）：`access_log` → `security_headers` → `trusted_proxy` → `https_guard` → `origin_guard` → `CORSMiddleware` → `rate_limit` → `body_limit` → 路由；安全標頭與 access log 套用到所有回應。
  - 補測預檢 `OPTIONS` 對非允許 Origin（含 `Origin: null`）回 **403 JSON** `API_ORIGIN_NOT_ALLOWED`（非 Starlette `CORSMiddleware` 的 400 純文字）；補測允許 Origin 在觸發 429 超限時回應仍附帶 `Access-Control-Allow-Origin` 標頭，且合法預檢不消耗一般限流額度。
- [x] T070 （完成 2026-12-16：Red 見下方紀錄）建立 `backend/src/hbof/shared/{config,errors,logging}.py`、`backend/src/hbof/shared/http/{trusted_proxy,rate_limit,origin_guard,https_guard,body_limit,security_headers,access_log}.py` 介面樁，執行 T060–T068（含 T063a）確認 Red（T069 於 T083 一併確認）
- [x] T071 [P] （完成 2026-12-16）實作 `backend/src/hbof/shared/config.py`（只用標準庫 env 解析 → frozen dataclass，啟動時驗證 CORS、受信任代理 IP／CIDR、路徑請求大小上限與選用暖身設定）
- [x] T072 [P] （完成 2026-12-16）實作 `backend/src/hbof/shared/errors.py`（`ErrorResponse`、`API_*` 錯誤碼、exception handlers，不回顯輸入）
- [x] T073 [P] （完成 2026-12-16；2026-12-17 補正〔專案負責人核准〕：`configure_logging()` 設定 `logging.raiseExceptions = False`，避免 handler 失敗時標準庫 `handleError` 把紀錄與 traceback 鏈印到 stderr〔FR-032、憲法 VII〕，見 R-09）實作 `backend/src/hbof/shared/logging.py`（白名單 JSON formatter）
- [x] T074 [P] （完成 2026-12-16）實作 `backend/src/hbof/shared/http/rate_limit.py`（token bucket、可注入時鐘、key 上限與 LRU、IPv6 /64；直接讀取 `TrustedProxyMiddleware` 解析後的 client IP，不重複解析 `X-Forwarded-For`）
- [x] T074a [P] （完成 2026-12-16）實作 `backend/src/hbof/shared/http/trusted_proxy.py`（`TrustedProxyMiddleware`：依 `HBOF_TRUSTED_PROXIES` 驗證 socket peer、由右向左剝除受信任代理取得 client IP 與 `X-Forwarded-Proto`，作為全站唯一反代理標頭解析責任層，SPEC-004，plan R3-04）
- [x] T075 [P] （完成 2026-12-16）實作 `backend/src/hbof/shared/http/origin_guard.py`（拒絕非允許 Origin 與 `Origin: null` 回 403 JSON）
- [x] T076 [P] （完成 2026-12-16）實作 `backend/src/hbof/shared/http/https_guard.py`（直接讀取 `TrustedProxyMiddleware` 解析後的 scheme，含 HSTS）
- [x] T077 [P] （完成 2026-12-16）實作 `backend/src/hbof/shared/http/body_limit.py`（支援可設定預設上限與依路徑前綴覆寫上限，`/api/v1/calendar/` 鎖定 4 KiB，SPEC-013）
- [x] T078 [P] （完成 2026-12-16；未處理例外亦於本層轉為帶安全標頭的 500 `API_INTERNAL_ERROR`）實作 `backend/src/hbof/shared/http/security_headers.py`（POST、`/healthz` 與所有錯誤回應固定 `Cache-Control: no-store`；純公開無個資 GET 端點 `/solar-terms/{year}`、`/lunar/years/{lunar_year}` 200 回應採 `Cache-Control: public, max-age=86400`，SPEC-015）
- [x] T079 [P] （完成 2026-12-16）實作 `backend/src/hbof/shared/http/access_log.py`（404 未匹配路由固定記 `"<unmatched>"`，絕不回退記 `request.url.path`，SPEC-004）
- [x] T080 （完成 2026-12-16：242 passed）執行 T060–T068（含 T063a）確認 Green

### 2F. CalendarService 組裝骨架與程式內介面（FR-033）

> **RED GATE**：T081、T082、T082a、T082b 先寫，T083 確認 Red

- [x] T081 [P] （完成 2026-12-16：33 項測試；含 T084 年度快取／per-year lock／並發與覆寫套用之合成 provider 測試，以及真實星曆逐年延遲建表與 .NET 表〔1901、2025、2033、2034、2100〕比對）撰寫 `backend/tests/unit/calendar/test_service_build.py`：
  - `build_calendar_service` 在 SHA-256 錯誤時拋出 `EphemerisIntegrityError`。
  - `tzdb_version` 取自 tzdata 套件（`2026f`），不取作業系統 zoneinfo（`PYTHONTZPATH` 隔離）。
  - service 不可變、`rule_version == "1.0.0"`、不連網、不持久化（FR-032）。
- [x] T082 [P] （完成 2026-12-16：6 項測試；預期匯出清單直接解析 python-interface §1 程式碼區塊，共 41 名）撰寫 `backend/tests/unit/calendar/test_public_interface.py`（SPEC-008，plan R3-08）：`hbof.calendar.__all__` 與 `contracts/python-interface.md` §1 補全後的完整公開匯出完全一致（明確驗證含 `EphemerisIntegrityError` 及全部 15 個公開子型別與列舉：`DataQualityGrade`、`NormalizedMoment`、`TrueSolarTimeCorrection`、`JieInterval`、`ShichenResult`、`CandidateSet`、`Limitation`、`Evidence`、`RuleManifest`、`CalendarRuleSettings`、`SolarTermCode`、`ShichenCode`、`BoundaryFlagCode`、`LimitationCode`、`LunarMonth`）；import `hbof.calendar` 不會載入 fastapi
- [x] T082a [P] （完成 2026-12-16：6 項測試；金絲雀與 `log_canary` fixture 定義於 `backend/tests/conftest.py`；測試端 `httpx2` client 自身的請求日誌不屬應用程式而排除）撰寫 `backend/tests/integration/test_log_redaction.py` 骨架（SC-008、FR-032；T156 補齊）：
  - 在 `backend/tests/conftest.py` 定義合成金絲雀：1987-06-05 04:32、經度 123.4567、`Asia/Kolkata`。
  - 以真實 app（`create_app()`）對此階段已可觸發的錯誤路徑送出帶金絲雀的請求：`API_REQUEST_MALFORMED`（型別錯誤的本文）、`API_PAYLOAD_TOO_LARGE`、`API_NOT_FOUND`（金絲雀放在路徑，驗證日誌 `route == "<unmatched>"`）、`API_ORIGIN_NOT_ALLOWED`、`API_INTERNAL_ERROR`（例外訊息含金絲雀）。另加「金絲雀作為鍵名」案例：以金絲雀字串當作請求本文的未知欄位名稱觸發 `API_REQUEST_MALFORMED`，斷言 `details.fields` 以 `"<unknown>"` 取代該路徑段、金絲雀不出現（U2，research R-10）。曆法端點尚未實作，需要請求本文或注入失敗的案例以測試內掛在 `create_app()` 實例上的探針路由觸發（同 T082b）。
  - 擷取 caplog、stderr、回應 body 與 header，斷言金絲雀字串（含各種格式化形式）出現 0 次（本階段只有錯誤路徑；成功路徑的規則見 T156）。
  - 只放此階段能轉 Green 的案例；`MUST NOT` 以 `skip`／`xfail` 預留後續案例。各使用者故事以 T094a、T108a、T121a、T133a、T149a 逐步加入該故事的 `CAL_*` 錯誤路徑（G2）。
- [x] T082b [P] （完成 2026-12-16：9 項測試〔8 個 `API_*` 列＋矩陣涵蓋全部 `API_*` 碼之檢查〕）撰寫 `backend/tests/contract/test_error_code_matrix.py` 骨架（SC-007、FR-031、FR-036；使用 T011 的工具；T158 補齊）：
  - 建立「錯誤碼 → 觸發方式 → HTTP 狀態碼」的參數化矩陣與共用斷言（`ErrorResponse` schema、`details` 只含白名單欄位、沒有任何部分結果）。
  - 先放 8 個 `API_*` 碼，全部經 HTTP 觸發：`API_REQUEST_MALFORMED`、`API_PAYLOAD_TOO_LARGE`、`API_ORIGIN_NOT_ALLOWED`、`API_HTTPS_REQUIRED`（正式模式）、`API_NOT_FOUND`、`API_METHOD_NOT_ALLOWED`、`API_INTERNAL_ERROR`（注入未預期例外）、`API_SERVICE_UNAVAILABLE`（透過 lifespan 未就緒 readiness state 經 `/healthz` 觸發，R-17）。
  - 此階段曆法端點尚未實作（T101 才實作）：`API_REQUEST_MALFORMED` 與 `API_INTERNAL_ERROR` 以測試內掛在 `create_app()` 實例上的探針路由觸發，其餘以 `/healthz` 或任意路徑觸發；T158 改用正式端點。
  - 只放此階段能轉 Green 的案例；`MUST NOT` 以 `skip`／`xfail` 預留 `CAL_*` 案例。
- [x] T083 （完成 2026-12-16：Red 72／76，見 Red／Green 紀錄）建立 `backend/src/hbof/calendar/application/service.py`、`backend/src/hbof/calendar/__init__.py`、`backend/src/hbof/main.py`、`backend/src/hbof/calendar/api/router.py` 介面樁，執行 T069、T081、T082、T082a、T082b 確認 Red
- [x] T084 （完成 2026-12-16：`CalendarTables` 逐年延遲計算——節氣以公曆年、農曆月表以農曆年快取，農曆 Y 年只取 Y−1 冬至、Y 與 Y+1 年中氣及其間約 26 個朔；per-year `threading.Lock` 雙重檢查＋單一 provider 鎖序列化 Skyfield 呼叫；`tzdb_version` 取自 `hbof/calendar/timezone/resolver.py` 的 `tzdata.IANA_VERSION`；使用者故事方法維持 `NotImplementedError` 至 T099／T112／T126／T136／T153；2026-12-17 補正〔專案負責人核准〕：公開維運方法 `warm_up(years)`〔供 `HBOF_WARMUP_YEARS`，只預算年度快取、回傳 `None`、不改變任何結果、1899–2100 以外拋 `CAL_YEAR_OUT_OF_RANGE`、執行緒安全〕已寫入 python-interface §3）實作 `backend/src/hbof/calendar/application/service.py` 骨架：
  - `AstronomicalEventsProvider` Protocol（唯一測試接縫，R-15）、`CalendarService`、`build_calendar_service`。
  - 年度節氣與農曆年快取明確以 **`threading.Lock`（per-year lock／double-checked locking）保護**，避免多執行緒並行冷 miss 重複求根與共用 Skyfield `Timescale`／`SPK` 競態（SPEC-011，plan R3-11、research R-14、python-interface §2＆§4 第 6 點）。
  - 建立 `backend/tests/unit/calendar/fakes.py`（合成事件 provider）。
  - 在 `backend/tests/conftest.py` 加入 session 級真實 service fixture（讀 `HBOF_EPHEMERIS_PATH`）。
- [x] T085 （完成 2026-12-16：`__all__` 41 名與 §1 完全一致）實作 `backend/src/hbof/calendar/__init__.py` 公開匯出（對齊 python-interface §1 完整清單，SPEC-008）
- [x] T086 （完成 2026-12-16：lifespan 經 `hbof.calendar.api.router.build_service` 以封裝 manifest 驗證星曆〔失敗即拒絕啟動〕、選用 `HBOF_WARMUP_YEARS` 預熱〔`CalendarService.warm_up`〕後才設 `app.state.ready`，關閉時先撤回；可注入 service；`hbof.main:app` 以模組 `__getattr__` 延遲建立；`test_app_factory.py` 另增 4 項 lifespan 測試，共 22 項）實作 `backend/src/hbof/main.py`：`create_app()` 依 `T069` 鎖定的完整洋蔥順序（`access_log` → `security_headers` → `trusted_proxy` → `https_guard` → `origin_guard` → `CORSMiddleware` → `rate_limit` → `body_limit`〔設定 `/api/v1/calendar/` 4 KiB 覆寫〕→ 路由，SPEC-004、SPEC-013）掛載 middleware，設定 exception handlers、lifespan readiness state（供 `/healthz` 200／503 與選用 `HBOF_WARMUP_YEARS` 預熱），掛載 `hbof.calendar.api.router`，正式環境關閉文件頁
- [x] T087 （完成 2026-12-16：810 passed；全套 966 passed；ruff、pyright 0 errors，見 Red／Green 紀錄）執行 `uv run pytest tests/unit tests/integration/test_app_factory.py tests/integration/test_log_redaction.py tests/contract/test_error_code_matrix.py tests/reference/test_lunar_core_spot.py` 及 ruff、pyright，確認 Foundational 全部 Green

**Checkpoint**：基礎完成；T049b、T052 沒有觸發停止規則；使用者故事可以開始

---

## Phase 3: User Story 1 - 出生時刻正規化與節氣界線判定 (Priority: P1) 🎯 MVP

**Goal**：公曆出生時刻＋IANA 時區 → 絕對時刻、當地標準時刻（扣除 DST、處理歷史偏移）、節區間（月界）、立春前後（年界），並附節氣交接時刻證據；提供指定年份二十四節氣查詢

**Independent Test**：以 2024 立春（台灣時間 2024-02-04 16:27）與獨立參考 fixture 的其他節交接時刻 T，查詢 T−1、T+1 分鐘，確認節區間與立春前後；再以台灣 DST（1979）與東九區（1940）時刻確認標準時刻還原

### Tests for User Story 1（MANDATORY — 先寫，實作前確認 FAIL）⚠️

> **RED GATE**：只使用合成或參考 fixture（不使用真實使用者 PII）。T088–T095、T094a、T095a 執行後 `MUST` 因尚未實作而失敗

- [x] T088 [P] [US1] （完成 2026-12-17：67 項；直接測 `timezone/resolver.py` 的 `load_zone`／`resolve_local_time`／`format_offset`，`moment.occurrence` 兩項經真實 service；另含 1937／1945 台北接縫、`Pacific/Apia` 整日缺口 1440 分與時區名稱拒絕案例）撰寫 `backend/tests/unit/calendar/test_timezone_resolver.py`。預期值取自素材與 R-11 的 tzdb 史實，不由被測程式產生：
  - 鐘錶時刻 → 絕對時刻；`dst() > 0` 時 `is_dst = True`、`standard_offset = utcoffset − dst`；`dst() ≤ 0` 或 `None` 時視為標準時間（`is_dst = False`、`standard_offset = utcoffset`，R3-06）。
  - **負 DST 測試（SPEC-006，plan R3-06、research R-11）**：`Europe/Dublin` 2024-01-15 12:00（冬季，IANA `dst = -1h`）→ `is_dst = False`、`utc_offset = +00:00`、`standard_offset = +00:00`、`local_standard = 2024-01-15T12:00:00`；`Europe/Dublin` 2024-07-15 12:00（夏季，IANA `dst = 0`）→ `is_dst = False`、`utc_offset = +01:00`、`standard_offset = +01:00`、`local_standard = 2024-07-15T12:00:00`。
  - `Asia/Taipei` 1937-10-01、1945-09-21 的接縫；1940-05-01 12:00 → +09:00（標準時）、`1940-05-01T03:00:00Z`。
  - DST 年份 1946–1961、1974、1975、1979 各取一個盛夏日期，`is_dst = true`、標準偏移 +08:00；對照年 1962、1973、1976、1980 不是 DST。
  - 1979-08-15 07:30 → 標準時刻 06:30。
  - DST 期間鐘錶 00:30 → 前一日 23:30 標準時刻。
  - 不存在的時刻 → `CAL_NONEXISTENT_LOCAL_TIME`，`details` 只含 `offset_before`、`offset_after`、`gap_minutes`。
  - 重複的時刻 → `CAL_AMBIGUOUS_LOCAL_TIME`，`details.candidates` 只含 `{occurrence, utc_offset, is_dst}`，不含日期時刻（S-1）；`occurrence = first／second` 可明確指定。
  - `America/New_York` 2024-03-10 02:30（不存在）與 2024-11-03 01:30（重複）。
  - 台灣 1979 切換點（等級 A 精確時刻；切換時刻見 R-11）：1979-07-01 00:30 → `CAL_NONEXISTENT_LOCAL_TIME`（`offset_before = +08:00`、`offset_after = +09:00`、`gap_minutes = 60`）；1979-09-30 23:30 → `CAL_AMBIGUOUS_LOCAL_TIME`（候選 `first` +09:00 DST、`second` +08:00）。
  - 非重複時刻帶 `occurrence`（例：1979-08-15 07:30＋`occurrence = second`）→ 忽略，不報錯，結果 `moment.occurrence = null`（SPEC-009，plan R9）。
  - `Asia/Shanghai` 1901 年前 LMT +08:05:43（偏移含秒）；`Asia/Seoul` 1954-03-21～1961-08-10 為 +08:30。
- [x] T089 [P] [US1] （完成 2026-12-17：24 項，合成時刻；介面 `round_to_minute`／`build_year_terms`／`jie_interval_at`／`is_at_or_after`）撰寫 `backend/tests/unit/calendar/test_solar_terms_domain.py`（合成事件）：
  - 精確時刻四捨五入到分鐘，剛好 30.000 秒時進位、29.999 秒時捨去（R-08）。
  - 左閉右開：`t == T_min` 算交接後。
  - 中氣不改變節區間；跨年（大雪 → 小寒）的區間；立春同時切換年界與寅月。
  - 帶秒的 `t`（LMT）照同一不等式比較。
  - 24 個節氣嚴格遞增，相鄰間隔 14–16.5 天。
  - 節氣比較只用絕對時刻（FR-009）。
- [x] T090 [P] [US1] （完成 2026-12-17：120 項，真實 service；農曆月表事實取自 寿星／.NET fixture；`bool` 防呆維持 2A 決議拋 `TypeError`）撰寫 `backend/tests/unit/calendar/test_input_validation.py`（涵蓋 SPEC-010 邊界規則，plan R3-10、research R-10）：
  - 缺時區、`timezone = null`、空字串 `""` 或純空白字串 `"   "` → `CAL_TIMEZONE_MISSING`（不預設任何時區）；非法時區（如 `Mars/Olympus`）→ `CAL_TIMEZONE_INVALID`。
  - 缺對應曆法日期物件（省略或為 `null`，如 `calendar = "gregorian"` 缺 `gregorian_date`）→ `CAL_INSUFFICIENT_INPUT`；同時提供非空的 `gregorian_date` 與 `lunar_date` → `CAL_INVALID_DATETIME`。
  - 2023-02-30、1900-02-29、2100-02-29、hour=24、minute=60 → `CAL_INVALID_DATETIME`。
  - 公曆極端年份：`year = 0`、`year = 10000` 搭配合法月日（如 `0-05-01`、`10000-05-01`）→ `CAL_YEAR_OUT_OF_RANGE`（不因超出 Python `datetime.date` 誤報 `CAL_INVALID_DATETIME`）；但 `1800-02-30`、`0-02-30` → `CAL_INVALID_DATETIME`。
  - 農曆分階段優先序：`{year: 1500, month: 6, is_leap_month: true, day: 15}`（語法合法但超年份範圍）→ `CAL_YEAR_OUT_OF_RANGE`；而 `{year: 1500, month: 13, is_leap_month: false, day: 15}` 或 `{year: 1500, month: 6, is_leap_month: false, day: 31}` → `CAL_INVALID_LUNAR_DATE`。
  - Python 介面防呆：傳入 `bool`（`True`/`False`）當 `int`（或 `float`）於 `year`、`month`、`day`、`hour`、`minute`、`longitude` 等欄位時顯式拒絕（python-interface §4 第 8 點）。
  - 1899-12-31、2101-01-01 → `CAL_YEAR_OUT_OF_RANGE`，不產出任何部分結果；1900-01-01 00:00 合法。
  - `solar_terms(1899)`、`solar_terms(2101)` → `CAL_YEAR_OUT_OF_RANGE`。
  - `occurrence` 非法值（SPEC-R2-002，plan R13）：等級 A 非重複時刻 1979-08-15 07:30＋`occurrence = "third"` → `CAL_INVALID_DATETIME`（不論是否適用都須合法；`details` 不含該值）；`occurrence = "first"` 照常忽略。
  - 多重錯誤時依 R-10 優先序只回一個錯誤。必含此組合（SPEC-008，plan R8）：等級 A 不存在的時刻（`Asia/Taipei` 1979-07-01 00:30）＋`true_solar_time = on`＋缺經度 → `CAL_LONGITUDE_REQUIRED`（不是 `CAL_NONEXISTENT_LOCAL_TIME`）；同一時刻＋經度 200 → `CAL_LONGITUDE_INVALID`。
  - 錯誤 `details` 不含輸入值。
- [x] T091 [P] [US1] （完成 2026-12-17：10 項；逐列失敗清單＋`ReferenceReport` 警告輸出各來源最大差）撰寫 `backend/tests/reference/test_solar_terms_reference.py`（SC-001；fixture 來自 T043–T046）：
  - 23 年 × 24 節氣（`solar_terms.csv` 中 `sc001_sample = true` 的列），`service.solar_terms(year)` 的分鐘值與 `solar_terms.csv` 相差 ≤ 60 秒，且與 `solar_terms_pyephem.csv` 相差 ≤ 60 秒。
  - **官方抽樣 MUST-PASS**（2026-12-16 精簡，SPEC-012，plan TD-4／R3-12）：USNO（**1900–2026** 抽樣年份的二分二至）與 CWA 2026–2028 全 24 節氣，一律 `|Δ| ≤ 60 秒`（必過；已移除 > 2026 TD-4 量化公式與 `delta_t_gsfc.csv`，遠期 > 2026 由寿星＋PyEphem 雙源於 TT 尺度交叉驗證）。
  - 2024 立春 = `2024-02-04T08:27:00Z`（素材 §8.2）。
  - 回傳 24 個節氣，依時間排序，含代碼、類別、視黃經與分鐘時刻（US1 #8）。
- [x] T092 [P] [US1] （完成 2026-12-17：6 項，查詢以 `UTC` 時區的等級 A 鐘錶時刻進行；端點 1899 大雪／2101 小寒以 1900-01-01 00:00 與 2100-12-31 23:59 所在節區間驗證；`BoundaryReport` 警告輸出模糊筆數）撰寫 `backend/tests/reference/test_boundaries_jie_reference.py`（US1 #3、#4；2026-12-16 精簡合併，SPEC-014，plan R3-14）：
  - 範圍：US1 階段驗證 **SC-001 抽樣年份（23 年 × 12 節＋12 中氣，取自 T043 `sc001_sample = true` 與區間端點 1899-12 大雪、2101-01 小寒）** 的節區間與立春前後 1 分鐘；1900–2100 全部 2,412 個「節」的唯一全範圍單次遍歷集中於 US2 `T107`（同時驗證節區間、立春、月柱與年柱，避免重複跑兩遍）。
  - 參考時刻依 R-08 捨入模糊政策（plan TD-6，2026-12-15 修訂：只依寿星秒數 `|sec − 30| ≤ 5` 秒）分兩類，欄位取自 `solar_terms.csv`（T043）。
  - **非模糊者**（`rounding_ambiguous = false`）：對每個「節」的**參考**交接分鐘 T（不得使用系統自己算出的時刻），查詢 T−1 與 T+1 分鐘：兩者落在相鄰的節區間；立春時 `is_after_lichun` 同步切換。`t == T` 算交接後（同分鐘規則只在這一類測試）。
  - **模糊者**（`rounding_ambiguous = true`）：出生於 `T_low − 1` 分鐘 ⇒ 交接前；出生於 `T_high + 1` 分鐘 ⇒ 交接後；本系統捨入後的交接分鐘 ∈ {`T_low`, `T_high`}。
  - 每個「中氣」（SC-001 抽樣年份）：非模糊者 T±1 分鐘、模糊者 `T_low − 1`／`T_high + 1` 分鐘，節區間不變。
  - 測試報告先列出抽樣年份模糊者的筆數與占比（全範圍 2,412 節占比由 `T107`／`T114` 產出）。
- [x] T093 [P] [US1] （完成 2026-12-17：12 項；正月初一證據對照 .NET 月表 fixture）撰寫 `backend/tests/reference/test_material_tz_cases.py`（真實 service）：
  - US1 #1：2024-02-04 16:00 → 立春前、小寒→立春區間（丑），附立春交接時刻。
  - US1 #2：17:00 → `2024-02-04T09:00:00Z`、立春後、寅。
  - US1 #5（§8.7）：1979-08-15 07:30 → 06:30、DST。
  - US1 #6：1940 東九區。
  - US1 #7（§11.4）：同一絕對時刻以 `Asia/Taipei` 與 `America/New_York` 表示時，節區間與年界一致。
  - 2024-02-29 正規化正確。
  - FR-028 中間值核對（SPEC-002／SPEC-014，data-model §2.12）：節區間起訖時刻直接查 `jie_interval`；UTC 偏移、標準偏移與 `is_dst` 直接查 `moment`；`evidence` 驗證精簡後的 5 個欄位（`lichun_instant_utc`、`lunar_new_year_date`、`late_zi_advanced`、`lunar_month_source`、`day_pillar_anchor`）。
- [x] T094 [P] [US1] （完成 2026-12-17：18＋45 項；`app.openapi()` 與「限縮至 US1 三個 operation 及其 `$ref` 可達 schema」的契約逐項相等（`tests/contract/_scoping.py`，排除尚未實作的 5 個農曆端點 schema），全文件相等留待 T158）撰寫 `backend/tests/contract/test_contract_solar_terms.py` 與 `backend/tests/contract/test_contract_birth_moment_basic.py`（使用 T011 的工具）：
  - `GET /api/v1/calendar/solar-terms/{year}` 的回應符合 `SolarTermsResponse`；非整數年份 → 400 `API_REQUEST_MALFORMED`；超出範圍 → 422 `CAL_YEAR_OUT_OF_RANGE`。
  - `POST /api/v1/calendar/birth-moment` 等級 A 的回應符合 `CalendarResult`。
  - `CAL_TIMEZONE_MISSING`、`CAL_TIMEZONE_INVALID`、`CAL_INVALID_DATETIME`、`CAL_YEAR_OUT_OF_RANGE`、`CAL_NONEXISTENT_LOCAL_TIME`、`CAL_AMBIGUOUS_LOCAL_TIME` 都回 422 且符合 `ErrorResponse`。
  - `occurrence = "third"`（字串但非法）→ 422 `CAL_INVALID_DATETIME`，不是 400 `API_REQUEST_MALFORMED`；`occurrence = 1`（型別錯）→ 400 `API_REQUEST_MALFORMED`（請求 schema 只檢查型別，SPEC-R2-002，plan R13）。
- [x] T094a [P] [US1] （完成 2026-12-17：1 項涵蓋 8 個請求，金絲雀 0 次）在 `backend/tests/integration/test_log_redaction.py`（T082a）加入 US1 的 `CAL_*` 錯誤路徑（G2；SC-008、FR-032）：以帶金絲雀的請求經正式端點觸發 `CAL_TIMEZONE_MISSING`、`CAL_TIMEZONE_INVALID`（金絲雀時區）、`CAL_INVALID_DATETIME`（含 `calendar` 非法值，以及以金絲雀字串作為 `occurrence` 值，SPEC-R2-002）、`CAL_YEAR_OUT_OF_RANGE`、`CAL_NONEXISTENT_LOCAL_TIME`、`CAL_AMBIGUOUS_LOCAL_TIME`，斷言 caplog、stderr、回應 header 與錯誤回應 body 中金絲雀出現 0 次
- [x] T095 [P] [US1] （完成 2026-12-17：8 項，逐位元組比對；`serialize` 為 `api/schemas.py` 的 `serialize_calendar_result`／`serialize_solar_terms`）撰寫 `backend/tests/integration/test_http_service_parity.py`（SC-010）：對同一輸入，`serialize(service.resolve_birth_moment(x)) == POST /birth-moment` 的 body；`solar_terms(y)` 與 `GET /solar-terms/{y}` 同理
- [x] T095a [P] [US1] （完成 2026-12-17：7 項）撰寫 `backend/tests/integration/test_determinism.py` 骨架（SC-004、FR-029；T155 補齊）：
  - 等級 A 公曆輸入（含一個 DST 期間與一個立春交接分鐘的輸入）與 `solar_terms(year)` 各重複 1,000 次，序列化結果逐位元組相同。
  - 冷快取與熱快取、新建 service 實例之間結果相同。
  - 只放 US1 完成後能轉 Green 的案例；`MUST NOT` 以 `skip`／`xfail` 預留後續案例。

- [x] T096 [US1] （完成 2026-12-17：Red 紀錄見文末 Red／Green 表）建立 `backend/src/hbof/calendar/timezone/resolver.py`、`backend/src/hbof/calendar/domain/solar_terms.py`、`backend/src/hbof/calendar/api/schemas.py` 介面樁與 service／router 方法樁，執行 T088–T095、T094a、T095a 確認 Red

### Implementation for User Story 1

- [x] T097 [US1] （完成 2026-12-17：時區名稱以 tzdata 套件 `zones` 清單驗證、TZif 由套件資源載入，不受 `PYTHONTZPATH`／系統 zoneinfo 影響；fold 0／1 往返判定不存在與重複時刻）實作 `backend/src/hbof/calendar/timezone/resolver.py`：zoneinfo＋tzdata；處理 fold 與重複時刻、不存在時刻、標準偏移（`dst() > 0` 扣除正值 DST；負 DST `dst() < 0` 如 `Europe/Dublin` 冬季視為標準時間：`is_dst = False`、`standard_offset = utcoffset`，R3-06）；錯誤 `details` 依 S-1
- [x] T098 [P] [US1] （完成 2026-12-17）實作 `backend/src/hbof/calendar/domain/solar_terms.py`（捨入、節區間、立春判定、不變條件檢查）
- [x] T099 [US1] （完成 2026-12-17：`is_after_lichun` 與 `evidence.lichun_instant_utc` 採「該年立春」＝絕對時刻換算為 UTC+8 後的公曆年份之立春〔專案負責人 2026-12-17 核准；原為 UTC 年；與 `lunar_table_basis = utc_plus_8` 一致、不受輸入時區影響（FR-009）；規則記於 data-model §2.12／§2.14；`hbof.calendar.domain.solar_terms.lichun_reference_year`；Red→Green 測試見 `test_solar_terms_domain.py`、`test_material_tz_cases.py`、`test_boundaries_jie_reference.py`，含範圍端點：1900-01-01 00:00 UTC+14 取 1899 立春、2100-12-31 23:59 UTC 以西取 2101 立春，皆在節氣快取 1898–2101 內，不拋 `CAL_YEAR_OUT_OF_RANGE`〕；等級 B／C／D 與 TST=on 的計算留待 US3／US5（目前拋 `NotImplementedError`），驗證優先序已全數實作；新增 `CalendarService.rule_manifest()` 供 `SolarTermsResponse.rule`〔專案負責人 2026-12-17 核准，已寫入 python-interface §3：回傳預設設定的 `RuleManifest`、唯讀、不觸發天文計算、執行緒安全〕）在 `backend/src/hbof/calendar/application/service.py` 實作：
  - `solar_terms(year)`。
  - `resolve_birth_moment` 的 US1 管線：R-10 輸入驗證優先序（含 SPEC-010 邊界規則）、正規化、節區間、立春前後、精簡 5 欄 `evidence`。
  - `judgment_date`／`effective_date` 先等於當地標準日期（晚子時規則在 US2 實作）。
- [x] T100 [P] [US1] （完成 2026-12-17：重用 `hbof.shared.errors` 的 `Occurrence`／`UtcOffset`／`AmbiguousTimeCandidate`；單值列舉以 `WithJsonSchema` 輸出 `enum`；`hbof.main` 的 OpenAPI 產生保留整數邊界值）實作 `backend/src/hbof/calendar/api/schemas.py`（對齊 SPEC-001／SPEC-010，plan R3-01／R3-10）：
  - Pydantic v2 原生結構、`strict=True`、`extra="forbid"`，與 `contracts/openapi.json` 一一對應：選填請求欄位採 `T | None = None`（`null` 與省略同義，對應 `anyOf: [T, null]`）；巢狀物件與 `TimeInput` 子模型宣告為具名 `BaseModel` 對應 `$ref`；`date_uncertain: bool = False` 非空。**例外**：流派設定輸入模型 `CalendarRuleSettingsInput` 允許額外欄位（對應 openapi `additionalProperties: true`），未知欄位與值由領域驗證回 `CAL_UNKNOWN_RULE_SETTING`（R-09）。
  - `longitude` 設 `allow_inf_nan=True` 使 `NaN`／`±inf` 交由領域層回 422 `CAL_LONGITUDE_INVALID`（不在 schema 層提前回 400），且所有回應序列化禁止 `NaN`／`Infinity`（`allow_nan=False`）。
  - `calendar` 與 `occurrence` 只檢查為字串（其他值由領域回 `CAL_INVALID_DATETIME`；`occurrence` 不引用回應用的 `Occurrence` 列舉，SPEC-R2-002）；`timezone` 不設長度上限（空字串／純空白由領域回 `CAL_TIMEZONE_MISSING`，非法名稱回 `CAL_TIMEZONE_INVALID`）（R-10）。
  - `settings` 值、時分範圍、日期合法性、農曆月日範圍改由領域驗證，回傳 `CAL_*` 錯誤碼，不在 schema 層回 400（plan TD-1：請求 schema 只檢查型別）。
- [x] T101 [US1] （完成 2026-12-17：同步 `def`；`CalendarError` 於 router 轉為 `ApiError`；路徑年份只接受十進位整數字串，`2024.0` 等回 400）在 `backend/src/hbof/calendar/api/router.py` 實作 `POST /api/v1/calendar/birth-moment` 與 `GET /api/v1/calendar/solar-terms/{year}`：所有路由處理器一律採同步 **`def`**（由 AnyIO threadpool 執行，不阻塞 event loop 與 `/healthz`，SPEC-011，plan R3-11），只呼叫 `CalendarService`（FR-034）
- [x] T102 [US1] （完成 2026-12-17：Green 紀錄見文末 Red／Green 表，參考結果寫入 research R-01；未觸發停止條件）執行 T088–T095、T094a、T095a 確認 Green，並在鎖定 Python 版本（3.14）上跑完整 US1 參考測試，結果補記 `research.md` R-01。本階段先輸出 SC-001 抽樣年份（23 年）之模糊參考時刻筆數、占比與系統 vs 寿星民用時刻最大差；1900–2100 全範圍 2,412 節的完整模糊占比與四段最大差餘裕報告由 US2 `T107`／`T114` 單次全範圍遍歷統一產出（SPEC-014，plan R3-14）。⛔ SC-001 或抽樣節氣有任何參考時刻相差超過 1 分鐘（USNO 涵蓋 1900–2026；已移除 > 2026 TD-4 公式，R3-12），或非模糊參考時刻的系統交接分鐘 ≠ 參考分鐘時，停止並提報；依 R-08 捨入模糊政策處理的模糊參考時刻（寿星秒數 `|sec − 30| ≤ 5` 秒，且本系統交接分鐘 ∈ {`T_low`, `T_high`}）不屬停止條件；`MUST NOT` 放寬容差、修改預期值或自行擴大模糊門檻（門檻變更須負責人核准）

**Checkpoint**：US1 可單獨驗收（MVP）

---

## Phase 4: User Story 2 - 干支曆四組干支與時辰判定 (Priority: P2)

**Goal**：依流派設定（年界、晚子時、晚子時時干依據）回傳年、月、日、時四組干支、時辰與早／晚子時標記、兩種年界的年干支、原與有效農曆日期、採用設定與規則版本

**Independent Test**：八字素材 §19 案例 1–6 的四組干支 100% 相符

### Tests for User Story 2（MANDATORY — 先寫，實作前確認 FAIL）⚠️

> **RED GATE**：T103–T108、T108a 執行後 `MUST` 失敗

- [x] T103 [P] [US2] （完成 2026-12-17：134 項；`ganzhi_of`／`year_ganzhi`／`yin_month_stem`／`month_ganzhi`／`day_ganzhi`／`zi_hour_stem`／`hour_ganzhi` 全以字面量表格斷言，另含陰陽不同性、範圍外與 `bool` → `TypeError` 防呆）撰寫 `backend/tests/unit/calendar/test_sexagenary.py`。全部以字面量表格撰寫：
  - 60 甲子全表；五虎遁 10 年干 × 12 月支全表；五鼠遁 10 日干 × 12 時支全表。
  - 日柱錨點 1949-10-01 = 甲子（0）、2000-01-01 = 戊午（54）（FR-017）。
  - 年干支 1984 立春後 = 甲子（0）、2024 立春後 = 甲辰（40）。
- [x] T104 [P] [US2] （完成 2026-12-17：85 項；一日 1,440 分鐘逐分對照字面量表、13 個交界 ±1 分鐘、帶秒時刻、data-model §2.8 晚子時 6 格矩陣、2100-12-31 23:30 進為 2101-01-01；aware datetime 拋 `ValueError`）撰寫 `backend/tests/unit/calendar/test_shichen.py`：
  - 13 個區間 `[開始, 結束)`；每個時辰交界前後各 1 分鐘都正確切換（SC-005 時辰部分）。
  - §11.3 的 22:59、23:00、23:59、00:00、00:59、01:00。
  - 帶秒時刻（10:59:40 → 巳）。
  - 早／晚子時標記。
- [x] T105 [P] [US2] （完成 2026-12-17：28 項；合成 provider；另含除夕晚子時、紐約 DST 下以標準時判定時辰、農曆日期依當地日期而非台北日期；FR-020 以欄位白名單與禁用片段掃描斷言）撰寫 `backend/tests/unit/calendar/test_pillars.py`（合成 provider）：
  - `late_zi_day`（advance／no_advance）× `late_zi_hour_stem_basis`（三值）矩陣，依 data-model §2.8 表格判定日柱日與時干依據日（FR-019）。
  - 月干一律由立春界年干推得，即使 `year_boundary = lunar_new_year`（FR-016）。
  - 兩種年界的年干支都列出（FR-015）。
  - 有效農曆日期與原農曆日期（FR-019、FR-010）。
  - `settings_applied` 完整、`rule.version_summary_code` 正確（FR-027）。
  - `evidence` 驗證精簡後的 5 個欄位：`lichun_instant_utc`、`lunar_new_year_date`、`late_zi_advanced`、`lunar_month_source`、`day_pillar_anchor`（FR-028、data-model §2.12，SPEC-002／SPEC-014）。
  - 結果不含藏干、十神、納音、長生、大運或任何紫微欄位（FR-020）。
- [x] T106 [P] [US2] （完成 2026-12-17：56 項；fixture 中帶時刻的 31 個案例逐欄比對；7 個 `not_covered` 欄位以字面量＋推導出處撰寫，並另以 `.NET` 月表與 fixture 獨立核對推導；SC-003 §19 案例 1–6 6／6 相符，未觸發停止條件）撰寫 `backend/tests/reference/test_material_bazi_cases.py`（真實 service）：
  - 凡屬 `sexagenary_cases.csv`（T049a）收錄的案例，預期值一律取自該 fixture（已經 T049b 與素材交叉核對）；`not_covered` 欄位改以字面量預期值，並註明由 T105 的規則測試涵蓋。
  - 2026-12-15 起，§11.3 六個時刻（含日柱）、2024-02-29 與 2000-02-29 四柱、1900-01-01 己亥年柱、2100-12-31 23:30 進日、除夕 2024-02-09 23:30 都已收錄於 T049a 的 fixture（C2）。fixture 無法表達的案例或欄位（`not_covered`，例如除夕的有效農曆日期），預期值以字面量撰寫並附推導出處，`MUST NOT` 由被測系統產生（同 T021、T088、T103）。
  - SC-003：八字素材 §19 案例 1–6（案例 4 2024-02-03 12:00 → 癸卯 乙丑 丁酉 丙午〔42〕，依 2026-12-15 更正後的素材，SPEC-001）。
  - US2 #2：1949-10-01、2000-01-01。
  - US2 #3：2024-02-10 23:30 `no_advance` → 日柱甲辰、時柱甲子；加上 `next_day` → 時柱丙子。
  - US2 #4（§11.3）：六個時刻。
  - US2 #6（§8.3）：2025-01-30 → 立春界甲辰、月丁丑，農曆年界乙巳，兩者都列出並標明採用哪一種。
  - US2 #6 反向情境（春節在立春之後；spec Clarifications 2026-12-14）：2024-02-05 12:00 → 立春界甲辰（40）、月丙寅（2）；農曆年界癸卯（39）；有效農曆日期為癸卯年十二月廿六。
  - US2 #7：未提供設定時採預設並明列。
  - §8.5 晚子時。
  - 除夕 2024-02-09 23:30：有效日期 2024-02-10、有效農曆為甲辰年正月初一、原農曆為癸卯年十二月三十。
  - 兩個立春的農曆年（癸卯，2023-01-22～2024-02-09）與沒有立春的農曆年（甲辰，2024-02-10～2025-01-28）：年柱只依立春判定（§11.1；日期取自 fixture）。
  - 2024-02-29、2000-02-29 的四柱。
  - 範圍邊界：1900-01-01 → 1900 立春前，年柱己亥（35）；2100-12-31 23:30 晚子時進為 2101-01-01，屬合法緩衝。
- [x] T107 [P] [US2] （完成 2026-12-17：6 項；單次遍歷 2,412 節＋2 端點共 6,799 次查詢，單獨執行 61.9 s〔含冷快取〕、全套內 43.7 s；預期年柱／月柱由 fixture 立春分鐘＋字面量節→月支表＋字面量五虎遁推得；時辰交界 ±1 分鐘以 4 個 fixture 日柱日驗證；報告見 T114）撰寫 `backend/tests/reference/test_boundaries_pillars_reference.py`（**SC-005 1900–2100 全部 2,412 個「節」的唯一全範圍單次遍歷測試**，SPEC-014，plan R3-14；依 R-08 捨入模糊政策）：
  - 範圍：1900–2100 全部「節」交接（約 2,412 個，含區間端點 1899-12 大雪與 2101-01 小寒；D2，2026-12-15）；模糊判定只依寿星秒數 `|sec − 30| ≤ 5` 秒（TD-6 修訂）。
  - **單次遍歷同步斷言**：對每個「節」一次查詢即同時驗證 `jie_interval`、`is_after_lichun`、`month_pillar` 與 `year_pillar`（避免與 `T092` 重複跑兩遍全範圍查詢）：
    - 非模糊的「節」：參考 T−1／T+1 分鐘，節區間與月柱同步切換；立春時 `is_after_lichun`、年柱與月柱同步切換；`t == T` 算交接後（同分鐘規則只在非模糊者測試）。
    - 模糊的「節」：`T_low − 1` 分鐘為交接前之節區間、月柱（與立春年柱），`T_high + 1` 分鐘為交接後；本系統捨入後的交接分鐘 ∈ {`T_low`, `T_high`}。
  - 每個中氣（SC-001 抽樣年份）：非模糊者 T±1 分鐘、模糊者 `T_low − 1`／`T_high + 1` 分鐘，節區間與月柱不變。
  - 以真實 service 驗證時辰交界 ±1 分鐘的時柱切換。
  - 輸出 SC-005 完整測試報告（供 `T114` 記錄）：1900–2100 全範圍模糊者的筆數與占比（R-08），以及本系統與寿星參考的民用時刻最大差（分 1900–1971、1972–2016、2017–2026、2027–2100 四段）與相對 5 秒門檻的餘裕（參考值：T001 審查者原型最大差 3.30 秒、餘裕約 1.7 秒、模糊占比 18.1%；以本任務實測為準，plan R5）。
- [x] T108 [P] [US2] （完成 2026-12-17：15 項；含明確設定改變時柱與摘要代碼、已知欄位型別錯誤為 400 `API_REQUEST_MALFORMED`）撰寫 `backend/tests/contract/test_contract_birth_moment_pillars.py`：
  - 回應含 `ShichenResult`、四柱、`year_pillar_by_boundary`、`settings_applied`、`rule`，並符合 schema。
  - `settings` 未知欄位或值 → 422 `CAL_UNKNOWN_RULE_SETTING`（不是 400）；未知欄位時 `details.field == "<unknown>"`，已知欄位的非法值時 `details.field` 為該欄位名稱（research R-10）。
- [x] T108a [P] [US2] （完成 2026-12-17：`test_us2_rule_setting_errors_do_not_echo_names_or_values`；金絲雀 0 次）在 `backend/tests/integration/test_log_redaction.py`（T082a）加入 US2 的 `CAL_*` 錯誤路徑（G2；SC-008、FR-032）：`CAL_UNKNOWN_RULE_SETTING` 分別以金絲雀字串作為 `settings` 的未知欄位名稱與作為已知欄位的值觸發，斷言 caplog、stderr、回應 header 與錯誤回應 body 中金絲雀出現 0 次，且未知欄位時 `details.field == "<unknown>"`（U2）

- [x] T109 [US2] （完成 2026-12-17：Red 紀錄見文末 Red／Green 表；服務層未加樁，服務層測試因柱／時辰仍為 `None` 而斷言失敗）建立 `backend/src/hbof/calendar/domain/{sexagenary,shichen}.py` 介面樁，執行 T103–T108、T108a 確認 Red

### Implementation for User Story 2

- [x] T110 [P] [US2] （完成 2026-12-17）實作 `backend/src/hbof/calendar/domain/sexagenary.py`（甲子、五虎遁、五鼠遁、日柱錨點、年干支）
- [x] T111 [P] [US2] （完成 2026-12-17）實作 `backend/src/hbof/calendar/domain/shichen.py`（時辰區間、晚子時、`effective_date`、時干依據日）
- [x] T112 [US2] （完成 2026-12-17：立春界年＝`lichun_reference_year(instant)`，立春前減 1；農曆年界年柱取有效日期的農曆年；查月表的農曆年夾在 1899–2100，使 2101-01-01〔2100-12-31 晚子時進日〕落在農曆 2100 年月表；`evidence.late_zi_advanced` 取自時辰判定；旗標、限制、候選仍為空〔US3〕）在 `backend/src/hbof/calendar/application/service.py` 串接：
  - 時辰判定、晚子時與 `effective_date`、四柱、兩種年界。
  - 以 `effective_date` 查東八區月表，得出原與有效農曆日期（FR-010）。
  - `settings_applied`、`RuleManifest`。
- [x] T113 [US2] （完成 2026-12-17：核對後無須修改——回應模型與 `from_domain` 已於 T100 依契約完整建立，`_settings_to_domain` 已保留未知鍵供領域回 `CAL_UNKNOWN_RULE_SETTING`；T108 契約測試與 `CalendarResult` schema 比對通過）更新 `backend/src/hbof/calendar/api/schemas.py` 的回應欄位與 settings 輸入轉換
- [x] T114 [US2] （完成 2026-12-17：Green 紀錄見文末 Red／Green 表；SC-005 報告：1900–2100 全部 2,412 節中模糊 437 列（18.12%；端點 1899 大雪另為模糊 1 列）；系統精確時刻與寿星民用時刻最大差 1900–1971 **2.67 s**（1907 立春，餘裕 2.33 s）、1972–2016 **2.51 s**（2006 清明，餘裕 2.49 s）、2017–2026 **2.28 s**（2019 立夏，餘裕 2.72 s）、2027–2100 **2.49 s**（2029 清明，餘裕 2.51 s）；模糊者系統交接分鐘 `T_low` 214、`T_high` 224，全部 ∈ {`T_low`, `T_high`}；非模糊者交接分鐘不符 0、相差超過 1 分鐘 0、節區間／立春／年柱／月柱不符 0；未觸發停止條件；結果寫入 research R-08）執行 T103–T108、T108a 確認 Green；記錄 `T107` 產出的 SC-005 1900–2100 全範圍 2,412 節模糊參考時刻筆數、占比與四段民用時刻最大差餘裕報告（SPEC-014，plan R5／R3-14）。⛔ SC-005 全範圍有任何參考時刻相差超過 1 分鐘，或非模糊者的系統交接分鐘 ≠ 參考分鐘時，停止並提報專案負責人；`MUST NOT` 放寬容差或自行擴大模糊門檻

**Checkpoint**：US1、US2 都能單獨驗收

---

## Phase 5: User Story 3 - 資料不完整時的部分結果與邊界提示 (Priority: P3)

**Goal**：判定資料品質等級 A–D（E、F 拒絕）；能算的算到底，不能算的標示不可判定並說明；跨節交接時並列候選；回傳邊界敏感旗標（反事實重算）與限制說明；支援農曆出生輸入（FR-005）

**Independent Test**：阿哲 1996-06-18（時辰不詳）、2024-02-04（時辰不詳）、只知時辰的輸入，確認部分結果、候選與旗標

### Tests for User Story 3（MANDATORY — 先寫，實作前確認 FAIL）⚠️

> **RED GATE**：T115–T121、T121a 執行後 `MUST` 失敗

- [x] T115 [P] [US3] （完成 2026-12-17：合成 provider＋套件 tzdata；窗口以 `resolve_clock_window`／`window_spans` 的區段集合斷言；(g) 因合成月表沒有 1979 閏六月改用真實 service，並同時排除 `data_quality_grade`（D 對 C 必然不同，見回報）；輔助模組 `tests/unit/calendar/partial_support.py`）撰寫 `backend/tests/unit/calendar/test_data_quality.py`：
  - 等級 A／B／C／D 的判定（FR-021）。
  - 只有年份、缺月或缺日（E）與 `date_uncertain = true`（F）→ `CAL_INSUFFICIENT_INPUT`。公曆與農曆都測：農曆只給 `{year}`、缺 `day`、缺 `is_leap_month` 時同樣回 `CAL_INSUFFICIENT_INPUT`（`LunarDateParts`，SPEC-009，plan R9）。
  - `branch = 0` 且缺 `zi_part` → `CAL_ZI_HOUR_UNSPECIFIED`；`branch ≠ 0` 且帶合法 `zi_part` → 忽略、不報錯；等級 B／C／D 帶合法 `occurrence` → 忽略，`moment.occurrence = null`（plan R9）；帶非法值（`"third"`）→ `CAL_INVALID_DATETIME`（SPEC-R2-002）。
  - 窗口：B 為鐘錶時辰區間換成絕對時刻；C、D 為整個民用日。`moment.kind = window`，`clock_local`、`instant_utc`、`local_standard` 為 `null`，`utc_offset`／`standard_offset`／`is_dst` 取窗口起點（data-model §2.3，plan R7）。
  - S-2：等級 B 的時辰在 DST 期間換成標準時刻後跨兩個時辰 → 時柱不可判定，附 `HOUR_AMBIGUOUS_UNDER_DST`。
  - **窗口遇到 DST 切換**（SPEC-002，plan R2；預期窗口以 R-11 查證的 tzdb 切換時刻字面值撰寫，不由被測程式產生）：
    - 1979-07-01、`unknown`、`Asia/Taipei`（等級 C；00:00–00:59 不存在）→ 不回錯誤；窗口 `[1979-06-30T16:00Z, 1979-07-01T15:00Z)`（23 小時）；日柱、月柱、年柱照常判定；含 `HOUR_UNKNOWN`。
    - 1979-09-30、`unknown`、`Asia/Taipei`（等級 C；23:00–23:59 重複）→ 不回錯誤；窗口 `[1979-09-29T15:00Z, 1979-09-30T16:00Z)`（25 小時）。
    - 1979-09-30 晚子時（等級 B，`zi_part = late`）→ 不回 `CAL_AMBIGUOUS_LOCAL_TIME`；窗口 `[1979-09-30T14:00Z, 16:00Z)`，換成標準時刻為 22:00～24:00、跨亥時與晚子時 → 時柱與時辰不可判定，附 `HOUR_AMBIGUOUS_UNDER_DST`。
    - 1979-07-01 早子時（等級 B，`zi_part = early`）→ 集合為空 → `CAL_NONEXISTENT_LOCAL_TIME`（`offset_before = +08:00`、`offset_after = +09:00`、`gap_minutes = 60`），`details` 不含日期時刻。
    - `Pacific/Apia` 2011-12-30、`unknown`（等級 C；整日不存在）→ `CAL_NONEXISTENT_LOCAL_TIME`（`gap_minutes = 1440`）。
    - 對照：同日以等級 A 輸入 1979-07-01 00:30、1979-09-30 23:30 仍分別回 `CAL_NONEXISTENT_LOCAL_TIME`、`CAL_AMBIGUOUS_LOCAL_TIME`（FR-004，同 T088）。
  - **DST 期間的標準時刻日期判定**（第 2 輪審查 SPEC-R2-001，plan R12；spec FR-022；data-model §2.3、§2.14）。預期值一律以字面量撰寫，`MUST NOT` 由被測系統產生。**推導**：
    - 窗口：research R-11 以 `zoneinfo` 查證（tzdata 2025c；T010 以鎖定版本再確認）：`Asia/Taipei` 1979 DST 自 UTC 1979-06-30 16:00 至 1979-09-30 15:00，期間總偏移 +09:00、`dst() = 1h`、標準偏移 +08:00；標準時刻＝UTC＋8 小時。
    - 日柱：`(date − 1949-10-01).days mod 60`（FR-017）：1979-07-01 → 10865 → 5 己巳；1979-08-14 → 10909 → 49 癸丑；1979-08-15 → 10910 → 50 甲寅；1979-09-29 → 10955 → 35 己亥；1979-09-30 → 10956 → 36 庚子；1979-10-01 → 10957 → 37 辛丑。
    - 時柱：五鼠遁（data-model §2.7）：甲日子時起甲子 ⇒ 子時甲子（0）、亥時乙亥（11）；癸日子時起壬子（48）。
    - 交叉核對（不屬被測系統）：寿星 `lunar_python` 1.5.0 的 `EightChar` 給出 1979-08-14 日柱癸丑、1979-08-15 日柱甲寅、1979-08-15 22:30（標準時刻）時柱乙亥、1979-08-14 23:30（標準時刻）以 sect=1（進一日＋次日日干）為甲寅日甲子時、以 sect=2（不進日＋次日日干）為癸丑日甲子時，與上述推導一致；`no_advance＋follow_day_pillar` 的壬子時不在寿星可表達範圍，只依五鼠遁推導（同 T049a (b)）。
    - 案例：
      - (a) 1979-08-15、`unknown`、`Asia/Taipei`（等級 C），`advance`（預設）：窗口 `[1979-08-14T15:00Z, 1979-08-15T15:00Z)`，起點 `utc_offset = +09:00`、`standard_offset = +08:00`、`is_dst = true`；標準時刻 08-14 23:00～08-15 22:59。08-14 的晚子時進為 08-15 ⇒ `effective_date = 1979-08-15`、日柱甲寅（50）；判定用日期 {08-14, 08-15} ⇒ `judgment_date = null`、`lunar_date_original = null`；`limitations` 含 `HOUR_UNKNOWN` 與 `DATE_AMBIGUOUS_UNDER_DST`（`affected_fields == ["judgment_date", "lunar_date_original"]`）；`undetermined_fields` 含 `judgment_date`、`lunar_date_original`、`hour_pillar`、`shichen`；`evidence.late_zi_advanced is None`（標準時刻窗口同時含進位與未進位時段，不可唯一判定，SPEC-002，plan R3-02）。
      - (b) 同 (a)，`no_advance`：08-14 23:00–23:59 不進日 ⇒ 有效日期 {08-14, 08-15} ⇒ `judgment_date`、`effective_date`、`day_pillar`、`lunar_date_original`、`lunar_date_effective` 都是 `null`（`MUST NOT` 回傳癸丑或甲寅任一個）；`DATE_AMBIGUOUS_UNDER_DST` 的 `affected_fields` 恰為這五個欄位；`is_partial = true`；驗證 `Evidence` 可空性（SPEC-002，plan R3-02）：不可唯一判定時為 `null`（如 `advance` 窗口同含進位與未進位見 (a)/(e) 為 `evidence.late_zi_advanced is None`；本案 `no_advance` 永不進位為 `False`；同規則於 DST 跨月日如台灣 1979-07-24 閏六月初一與 (h) 跨春節時 `evidence.lunar_month_source is None`）。
      - (c) 等級 B 1979-08-15 鐘錶早子時（`branch = 0`、`zi_part = early`）：窗口 `[1979-08-14T15:00Z, 16:00Z)`，標準 08-14 23:00–23:59（前一日晚子時）⇒ 時辰唯一：`shichen.code = late_zi`、`zi_part = late`、`judgment_basis = local_standard_window`、`judgment_date = 1979-08-14`，不附 `HOUR_AMBIGUOUS_UNDER_DST`。`advance＋follow_day_pillar`：`late_zi_advanced = true`、`effective_date = 1979-08-15`、日柱甲寅（50）、時柱甲子（0）。`no_advance＋follow_day_pillar`：`late_zi_advanced = false`、`effective_date = 1979-08-14`、日柱癸丑（49）、時柱壬子（48）。
      - (d) 等級 B 1979-08-15 鐘錶晚子時（`zi_part = late`）：窗口 `[1979-08-15T14:00Z, 15:00Z)`，標準 08-15 22:00–22:59 ⇒ `shichen.code = hai`（branch 11）、`zi_part = null`、`judgment_basis = local_standard_window`；`judgment_date = effective_date = 1979-08-15`、日柱甲寅（50）、時柱乙亥（11）；`advance` 與 `no_advance` 結果相同。
      - (e) 延續上方 1979-09-30 晚子時（等級 B）：標準 09-30 22:00～24:00 ⇒ `judgment_date = 1979-09-30`；`advance` 下有效日期 {09-30（亥時段）, 10-01（晚子時段）} ⇒ `effective_date`、`day_pillar`、`lunar_date_effective` 為 `null` 並附 `DATE_AMBIGUOUS_UNDER_DST`，且 **`evidence.late_zi_advanced is None`**（SPEC-002）；`no_advance` 下 `effective_date = 1979-09-30`、日柱庚子（36）、`evidence.late_zi_advanced is False`。
      - (f) 1979-09-30 等級 C（標準 09-29 23:00～09-30 23:59）：`advance` 下 `effective_date = 1979-09-30`、日柱庚子（36）、`judgment_date = null`（{09-29, 09-30}）、`evidence.late_zi_advanced is None`；`no_advance` 下有效日期 {09-29, 09-30} ⇒ 日柱 `null`（己亥或庚子，不唯一）。1979-07-01 等級 C（標準 07-01 00:00～22:59）：`judgment_date = effective_date = 1979-07-01`、日柱己巳（5），兩種設定相同，不附 `DATE_AMBIGUOUS_UNDER_DST`。
      - (g) 等級 D：農曆 1979 年閏六月廿三（`is_leap_month = true`）、`unknown`、`Asia/Taipei` → 換算為公曆 1979-08-15，`advance`／`no_advance` 的結果除 `input_calendar` 與 `original_lunar_input` 外分別與 (a)／(b) 相同（農曆日期依 .NET 表：1979 閏六月初一為 1979-07-24；寿星交叉一致）。
      - (h) **南半球 DST 跨春節案例（SPEC-002、SPEC-006，plan R3-02／R3-06、research R-11）**：`Australia/Sydney` 2024-02-10（正月初一；AEDT +11:00、`dst = +1h`、`standard_offset = +10:00`）、`unknown`（等級 C）、`no_advance`：標準時刻窗口為 `2024-02-09 23:00`（癸卯年除夕）～`2024-02-10 22:59`（甲辰年正月初一），橫跨兩個農曆月與兩個農曆年 ⇒ `effective_date`、`day_pillar`、`lunar_date_original`、`lunar_date_effective`、`year_pillar_by_boundary.lunar_new_year` 皆為 `null`，並附 `DATE_AMBIGUOUS_UNDER_DST`；且 **`evidence.lunar_month_source is None`、`evidence.lunar_new_year_date is None`**（跨月／跨年不可唯一判定，不得捏造）；若採 `year_boundary = lunar_new_year` 則頂層 `year_pillar` 亦為 `null`。另以負 DST 對照：`Europe/Dublin` 2024-01-15 等級 C → `is_dst = False`、`standard_offset = +00:00`，日期唯一且不附 `DATE_AMBIGUOUS_UNDER_DST`。
    - 本任務以合成 provider 執行；需要真實月表與節氣的欄位（農曆日期、年月柱、`LEAP_MONTH`）由 T120 以真實 service 斷言。
  - **窗口的對外表示與完整集合**（第 2 輪審查 SPEC-R2-003，plan R14；spec Assumptions「窗口的對外表示」；窗口以 research R-11 以 `zoneinfo` 查證的字面值撰寫）：
    - `Asia/Taipei` 1945-09-21、`unknown`（等級 C；UTC 1945-09-20 16:00 由 +09:00 改為 +08:00，鐘錶 00:00–00:59 出現兩次，兩段 `dst()` 都是 0）：不回錯誤；`window_start_utc = 1945-09-20T15:00:00Z`、`window_end_utc = 1945-09-21T16:00:00Z`（25 小時，集合連續）；起點 `utc_offset = +09:00`、`standard_offset = +09:00`、`is_dst = false`（只代表起點，屬已知限制）；標準時刻全部落在 09-21 ⇒ `judgment_date = effective_date = 1945-09-21`、日柱癸巳（29；`(1945-09-21 − 1949-10-01).days = −1471`，`−1471 mod 60 = 29`，寿星交叉一致）。
    - `America/St_Johns` 2010-11-06 與 2010-11-07、`unknown`（等級 C；DST 結束為 UTC 2010-11-07 02:31，當地 00:00:59 −02:30 之後回到 11-06 23:01 −03:30，集合不連續）：以窗口函式（T123）直接斷言實際時刻集合分別為 `[2010-11-06T02:30Z, 2010-11-07T02:30Z) ∪ [2010-11-07T02:31Z, 2010-11-07T03:30Z)` 與 `[2010-11-07T02:30Z, 2010-11-07T02:31Z) ∪ [2010-11-07T03:30Z, 2010-11-08T03:30Z)`，`MUST NOT` 是起訖界之間的連續區間；回應的界分別為 `[2010-11-06T02:30Z, 2010-11-07T03:30Z)` 與 `[2010-11-07T02:30Z, 2010-11-08T03:30Z)`，起點 `utc_offset = −02:30`、`standard_offset = −03:30`、`is_dst = true`。日期（標準偏移 −03:30）：11-06 的標準時刻含 11-05 23:00–23:59 與 11-06 23:01–23:59 ⇒ `advance` 下 `effective_date = 2010-11-06`、日柱庚申（56）、`judgment_date = null`；`no_advance` 下日柱 `null`。11-07 的標準時刻含 11-06 23:00（1 分鐘）與 11-07 整日 ⇒ `advance` 下 `effective_date = 2010-11-07`、日柱辛酉（57）、`judgment_date = null`；`no_advance` 下日柱 `null`（日柱：2010-11-05 → 55 己未、11-06 → 56 庚申、11-07 → 57 辛酉）。
- [x] T116 [P] [US3] （完成 2026-12-17：`fakes.AnchoredEventsProvider` 將合成節氣平移到指定分鐘〔2024 立春 08:27Z、驚蟄 02:23Z〕；農曆年以獨立建構的平移月表核對）撰寫 `backend/tests/unit/calendar/test_candidates.py`：
  - 窗口內跨過「節」交接時，恰好兩組 `CandidateSet`（before／after）；跨立春且採立春界時 `year_pillar = null`；`MUST NOT` 選其中一組當答案。
  - **非立春「節」交接日案例（SPEC-007，plan R3-07、data-model §2.14）**：例如 `2024-03-05` 驚蟄（等級 C 或跨驚蟄等級 B），斷言 `candidates` 恰好為 2 組（月柱丙寅／丁卯），且**頂層 `year_pillar` 與 `year_pillar_by_boundary`（立春界與農曆年界皆為甲辰）照常回傳唯一甲辰年（不為 `null`）**。
  - 沒有跨交接時不出現候選。
  - 等級 B 的時辰內有節交接時並列。
  - C、D 不因晚子時設定並列次日候選（FR-022）：標準時刻落在輸入民用日期 D 當日晚子時的部分以 D 計算（例：1996-06-18 等級 C `advance` → 日柱丙戌，`candidates = []`）。
  - DST 期間日期不唯一時**不產生日柱候選**（第 2 輪審查 SPEC-R2-001，plan R12）：T115 (b) 1979-08-15 等級 C `no_advance` → `candidates = []`、`day_pillar = null`（不並列癸丑／甲寅）；T115 (e) 1979-09-30 晚子時等級 B `advance` → `candidates = []`、`day_pillar = null`。`CandidateSet` 只因「節」交接出現。
- [x] T117 [P] [US3] （完成 2026-12-17：雙邊界隔離以驚蟄錨定 2024-03-05T08:55Z、出生 17:05 驗證；30／31 分鐘邊界、t = T 距離 0、四個 R-11 時區與 1900-01-01 00:00／2100-12-31 23:45／1979-07-01 01:10／1979-09-30 22:50 反事實不拋錯）撰寫 `backend/tests/unit/calendar/test_flags.py`（TST 旗標在 US5）：
  - `NEAR_JIE_TRANSITION`、`NEAR_SHICHEN_BOUNDARY`、`LATE_ZI_HOUR`、`YEAR_BOUNDARY_DIFFERS`、`DST_IN_EFFECT`、`LEAP_MONTH`、`LOCAL_LUNAR_TABLE_MAY_DIFFER` 各自的觸發與不觸發（含負 DST `Europe/Dublin` 2024-01-15 12:00 不觸發 `DST_IN_EFFECT`，SPEC-006）。
  - 差距 30 分鐘觸發、31 分鐘不觸發。
  - 同分鐘 `t == T` 觸發 `NEAR_JIE_TRANSITION` 且 `distance_minutes = 0`（Clarification）。
  - `affected_fields` 一律非空，並依旗標類別驗證（R-08、data-model §1.4，2026-12-15 補正；2026-12-16 補齊 SPEC-003，plan R3-03）：
    - **時刻類與設定類**（`NEAR_JIE_TRANSITION`、`NEAR_SHICHEN_BOUNDARY`、`LATE_ZI_HOUR`、`YEAR_BOUNDARY_DIFFERS`）：`affected_fields` 由反事實重算得出；測試以合成 provider 構造情境，預期欄位以字面量撰寫，不由被測程式產生。
    - **反事實重算邊界不崩潰必測案例（SPEC-003，plan R3-03）**：`1900-01-01 00:00`（反事實觸及 1899-12-31 23:59）、`2100-12-31 23:45`（反事實觸及 2101-01-01 00:00）、`Asia/Taipei` `1979-07-01 01:10`（DST 跳過 00:00–00:59 後 10 分鐘）、`1979-09-30 22:50`（DST 重複 23:00–23:59 前 10 分鐘）皆正常回傳旗標與 `affected_fields`，**絕不拋出 `CAL_YEAR_OUT_OF_RANGE`、`CAL_NONEXISTENT_LOCAL_TIME` 或 `CAL_AMBIGUOUS_LOCAL_TIME`**。
    - **雙邊界隔離必測案例（SPEC-003，plan R3-03）**：構造合成案例使某「節」落在 `16:55`、出生時刻為 `17:05`（酉時），同時觸發 `NEAR_JIE_TRANSITION` 與 `NEAR_SHICHEN_BOUNDARY`；斷言 `NEAR_JIE_TRANSITION.affected_fields` **不含** `shichen`、`hour_pillar`、`day_pillar`、`lunar_date_effective`，且 `NEAR_SHICHEN_BOUNDARY.affected_fields` **不含** `jie_interval`、`month_pillar`、`year_pillar_by_boundary.lichun`。
    - **`LATE_ZI_HOUR` 三值設定反事實必測案例（SPEC-003，plan R3-03）**：於 `late_zi_day = no_advance`＋`late_zi_hour_stem_basis = next_day` 下固定翻轉 `late_zi_day`（保留 `next_day`）時，斷言 **`hour_pillar` 不列為受影響欄位**（對照 `follow_day_pillar` 時含 `hour_pillar`）。
    - **事實類**（`DST_IN_EFFECT`、`LEAP_MONTH`、`LOCAL_LUNAR_TABLE_MAY_DIFFER`）：`affected_fields` 等於 data-model §1.4 固定對照表的字面值，例如 `DST_IN_EFFECT` → `["moment.local_standard"]`；`LEAP_MONTH` 依原始與有效農曆日期哪一個是閏月；`LOCAL_LUNAR_TABLE_MAY_DIFFER` 在 `year_boundary = lunar_new_year` 時另含 `year_pillar`。
  - `LOCAL_LUNAR_TABLE_MAY_DIFFER` 對 `Asia/Seoul`、`Asia/Pyongyang`、`Asia/Ho_Chi_Minh`、`Asia/Saigon` 觸發，對 `Asia/Taipei`、`Asia/Tokyo` 不觸發（FR-014）。
  - **等級 B／C／D 窗口**（data-model §1.4「等級 B／C／D」表；SPEC-010，plan R10）：
    - 窗口端點距「節」交接或時辰交界 ≤ 30 分鐘時，不輸出 `NEAR_JIE_TRANSITION`、`NEAR_SHICHEN_BOUNDARY`；窗口內有「節」交接時以 `TRANSITION_WITHIN_WINDOW` 與候選表達。
    - `DST_IN_EFFECT` 以窗口任一部分處於 DST 判定：1979-07-01 與 1979-09-30（等級 C，`Asia/Taipei`）都觸發，`affected_fields == ["moment.window_start_utc", "moment.window_end_utc"]`；1979-10-01 不觸發。
    - 等級 C、D 不輸出 `LATE_ZI_HOUR`（改由 `LATE_ZI_ADVANCE_POSSIBLE` 表達）；等級 B 晚子時（非 DST）輸出 `LATE_ZI_HOUR`。
    - **DST 期間的等級 B 子時**（第 2 輪審查 SPEC-R2-001，plan R12；spec FR-023）：T115 (c) 1979-08-15 鐘錶早子時（標準時刻為 08-14 晚子時）**輸出** `LATE_ZI_HOUR`，`affected_fields` 依設定反事實重算，預期以字面量撰寫：在 `advance＋follow_day_pillar` 下改用 `no_advance` 會使日柱甲寅 → 癸丑、時柱甲子 → 壬子、有效日期 08-15 → 08-14，故含 `day_pillar`、`hour_pillar`、`effective_date`、`lunar_date_effective`；T115 (d) 1979-08-15 鐘錶晚子時（標準時刻為亥時）**不輸出** `LATE_ZI_HOUR`。
    - `DST_IN_EFFECT`：T115 (a) 1979-08-15 等級 C 觸發；`Asia/Taipei` 1945-09-21 等級 C 不觸發（偏移變更但兩段 `dst()` 都是 0；SPEC-R2-003）；`America/St_Johns` 2010-11-06、2010-11-07 等級 C 都觸發（窗口有一部分處於 DST）。
    - `LEAP_MONTH`（spec FR-023，SPEC-R2-001）：以合成月表構造兩個候選有效日期都屬閏月的情境：`advance`（有效日期唯一、原日期不唯一）→ `affected_fields == ["lunar_date_effective"]`；`no_advance`（兩個農曆日期欄位都是 `null`）→ 不輸出 `LEAP_MONTH`。真實 1979 閏六月的對應案例在 T120。
    - 有候選時頂層不輸出 `YEAR_BOUNDARY_DIFFERS`；等級 B／C／D 不輸出 `TRUE_SOLAR_TIME_SENSITIVE`。
- [x] T118 [P] [US3] （完成 2026-12-17：設計文件未定的限制說明 `affected_fields` 依「因該限制而為 `null` 的欄位」撰寫，列為待專案負責人確認事項）撰寫 `backend/tests/unit/calendar/test_limitations.py`：
  - `HOUR_UNKNOWN`、`MINUTE_UNKNOWN`、`TRANSITION_WITHIN_WINDOW`。
  - `LATE_ZI_ADVANCE_POSSIBLE` 只在 C、D、`advance`，**且**標準時刻窗口含輸入民用日期 D 當日 23:00–24:00 時出現（第 2 輪審查 SPEC-R2-001 修訂，plan R12；data-model §1.5）。預期值依 T115 的推導以字面量撰寫：
    - 出現：1996-06-18（非 DST）、1979-09-30（含第二次的 23:00–23:59）、`Asia/Taipei` 1945-09-21、`America/St_Johns` 2010-11-06（標準 11-06 23:01–23:59）與 2010-11-07，皆為等級 C＋`advance`。
    - 不出現：1979-08-15 等級 C＋`advance`（標準窗口 08-14 23:00～08-15 22:59，不含 08-15 23:00–24:00）；1979-07-01 等級 C＋`advance`（標準窗口 07-01 00:00～22:59）；任何 `no_advance`；等級 B。
  - `DATE_AMBIGUOUS_UNDER_DST`（第 2 輪審查 SPEC-R2-001 新增，plan R12；data-model §1.5、§2.14）：
    - 出現且 `affected_fields` 為字面值：T115 (a) → `["judgment_date", "lunar_date_original"]`；T115 (b) → `["judgment_date", "effective_date", "day_pillar", "lunar_date_original", "lunar_date_effective"]`；T115 (e) `advance` → `["effective_date", "day_pillar", "lunar_date_effective"]`；T115 (f) 1979-09-30 等級 C 的 `advance` → `["judgment_date", "lunar_date_original"]`、`no_advance` → 與 (b) 相同的五個欄位；`America/St_Johns` 2010-11-06／07 等級 C 同理。
    - 不出現：T115 (c)、(d)；1979-07-01 與 1945-09-21 等級 C；非 DST 日期（1996-06-18）；等級 A。
    - 列入的欄位在結果中都是 `null`，也都列入 `undetermined_fields`；`is_partial = true`。
  - `HISTORICAL_TZ_DATA_BASIS`：1970 年前且時區不是 `Asia/Taipei`。
  - `TRUE_SOLAR_TIME_NOT_APPLIED`：B、C、D 啟用真太陽時時不校正，`not_applied_reason = PRECISION_INSUFFICIENT`；若同時提供非法經度，仍回 `CAL_LONGITUDE_INVALID`（FR-022）。
  - `is_partial`、`undetermined_fields` 正確。
- [x] T119 [P] [US3] （完成 2026-12-17：真實 service；公曆對應日期取自 `.NET` 月表 fixture）撰寫 `backend/tests/unit/calendar/test_lunar_input_path.py`（FR-005；涵蓋 US4 #6 與 S-3）：
  - 農曆＋分鐘的結果，除 `input_calendar` 與 `original_lunar_input` 外，與對應的公曆輸入完全相同。
  - 農曆＋時辰 → 等級 B。
  - 農曆＋23:30 視為鐘錶當日的民用日期。
  - 不存在的農曆日期 → `CAL_INVALID_LUNAR_DATE`；換算後超出 1900–2100 → `CAL_YEAR_OUT_OF_RANGE`。
- [x] T120 [P] [US3] （完成 2026-12-17：fixture 案例取自 `sexagenary_cases.csv`，其餘字面量附推導並先以 `.NET` 月表 fixture 自我核對；立冬候選時刻斷言 ∈ {`T_low`, `T_high`}）撰寫 `backend/tests/reference/test_material_partial_cases.py`（真實 service；US3 #1 的年月日柱與農曆日期、US3 #2 兩組候選的年月柱，預期值取自 `sexagenary_cases.csv`（T049a，已經 T049b 與素材交叉核對））：
  - US3 #1（§8.1 阿哲）：等級 C；丙子、甲午、丙戌；1996 年五月初三；時柱不可判定；含 `LATE_ZI_ADVANCE_POSSIBLE`。
  - US3 #2：2024-02-04 時辰不詳 → 癸卯乙丑／甲辰丙寅兩組候選。
  - US3 #3：只知辰時，分別取時辰內有節交接與沒有節交接的日期（取自 fixture）；候選年月柱預期值取自 `sexagenary_cases.csv`（T049a，C2）。
  - US3 #4：子時未指明 → 錯誤。
  - US3 #5：等級 D，取一個「節」交接日的農曆日期 → 月柱兩組候選；候選年月柱預期值取自 `sexagenary_cases.csv`（T049a，C2）。
  - US3 #6：各旗標情境與 `affected_fields`（時刻與設定類依反事實、事實類依 data-model §1.4 固定對照表）。
  - **DST 期間與窗口表示的真實資料欄位**（第 2 輪審查 SPEC-R2-001、SPEC-R2-003，plan R12、R14；補足 T115 以合成 provider 無法斷言的部分；預期值以字面量撰寫，農曆日期依 .NET 表月首推算並以寿星交叉，`MUST NOT` 由被測系統產生）：
    - 1979-08-15 等級 C（`Asia/Taipei`）：年柱己未（55）、月柱壬申（8；1979 立秋為 08-08，寿星）；`advance` → `lunar_date_effective` 為 1979 年閏六月廿三（`is_leap_month = true`；.NET 表閏六月初一為 1979-07-24），`LEAP_MONTH` 的 `affected_fields == ["lunar_date_effective"]`；`no_advance` → 兩個農曆日期都是 `null`、不輸出 `LEAP_MONTH`，`year_pillar_by_boundary.lunar_new_year` 仍為己未（55；08-14、08-15 同屬農曆己未年）。
    - T115 (c) 等級 B 鐘錶早子時：原農曆 1979 年閏六月廿二、有效農曆（`advance`）閏六月廿三，`LEAP_MONTH` 的 `affected_fields == ["lunar_date_original", "lunar_date_effective"]`。
    - 1979-09-30 晚子時等級 B：`lunar_date_original` 為 1979 年八月初十（.NET 表八月初一為 1979-09-21）。
    - `Asia/Taipei` 1945-09-21 等級 C：農曆乙酉年八月十六（.NET 表八月初一為 1945-09-06）。
    - `America/St_Johns` 2010-11-06 等級 C `advance`：`lunar_date_effective` 為 2010 年十月初一（依當地日期查東八區表，FR-010；.NET 表十月初一為 2010-11-06），年柱庚寅（26）、月柱丙戌（22），沒有候選。2010-11-07 等級 C：窗口含 2010 立冬（寿星 2010-11-07 12:42:30Z，秒數 30 屬捨入模糊）⇒ `TRANSITION_WITHIN_WINDOW` 與兩組候選（月柱丙戌（22）／丁亥（23），年柱都是庚寅），`transition.instant_utc` ∈ `solar_terms.csv` 該列的 {`T_low`, `T_high`}；`advance` 下 `lunar_date_effective` 為 2010 年十月初二。
    - `Australia/Sydney` 2024-02-10 等級 C `no_advance`（南半球 DST 跨春節，SPEC-002／SPEC-006）：真實月表下跨農曆癸卯年十二月與甲辰年正月 ⇒ `year_pillar_by_boundary.lunar_new_year`、`evidence.lunar_month_source`、`evidence.lunar_new_year_date` 均為 `null`。
  - fixture 無法表達的案例或欄位，預期值以字面量撰寫並附推導出處，`MUST NOT` 由被測系統產生（同 T021、T088、T103）。
- [x] T121 [P] [US3] （完成 2026-12-17：`/lunar/to-gregorian` 路由屬 US4〔T131〕尚不存在，本任務僅斷言 `LunarDateInput` 模型四欄必填，400 路由行為留待 T131）撰寫 `backend/tests/contract/test_contract_birth_moment_partial.py`：
  - 等級 B／C／D 回 200、`is_partial = true`，`candidates` 與 `limitations` 符合 schema。
  - `CAL_ZI_HOUR_UNSPECIFIED`、`CAL_INSUFFICIENT_INPUT`、`CAL_INVALID_LUNAR_DATE` 回 422。
  - 農曆只給年份（`lunar_date = {year: 1996}`）→ 422 `CAL_INSUFFICIENT_INPUT`，不是 400 `API_REQUEST_MALFORMED`（`LunarDateParts`，SPEC-009，plan R9）；`/lunar/to-gregorian` 的 `LunarDateInput` 缺欄位仍為 400（四欄必填）。
  - 等級 B／C／D 的回應 `moment` 符合 `NormalizedMoment`（`kind = window`）。
  - DST 期間日期不唯一的回應（T115 (a)：1979-08-15 等級 C `advance`、T115 (b)：`no_advance`、T115 (e)：1979-09-30 晚子時 `advance`、T115 (h)：`Australia/Sydney` 2024-02-10 等級 C `no_advance`）回 200，`judgment_date`、`effective_date` 與不可唯一判定的 `evidence.late_zi_advanced`／`evidence.lunar_month_source`／`evidence.lunar_new_year_date` 為 `null` 仍完全符合 `Evidence` 與 `CalendarResult`（SPEC-002，plan R3-02），`limitations` 含 `DATE_AMBIGUOUS_UNDER_DST`；等級 B 回應的 `shichen.judgment_basis == "local_standard_window"`（第 2 輪審查 SPEC-R2-001，plan R12）。
- [x] T121a [P] [US3] （完成 2026-12-17：6 個請求涵蓋三個錯誤碼；R-10 驗證於 US1 已實作，故本測試於 Red 階段即通過，屬回歸防護）在 `backend/tests/integration/test_log_redaction.py`（T082a）加入 US3 的 `CAL_*` 錯誤路徑（G2；SC-008、FR-032）：以帶金絲雀日期的公曆或農曆輸入觸發 `CAL_ZI_HOUR_UNSPECIFIED`、`CAL_INSUFFICIENT_INPUT`（含 `date_uncertain = true`）、`CAL_INVALID_LUNAR_DATE`（農曆輸入），斷言 caplog、stderr、回應 header 與錯誤回應 body 中金絲雀出現 0 次

- [x] T122 [US3] （完成 2026-12-17：Red 紀錄見文末 Red／Green 表；另於 `timezone/resolver.py` 加 `offset_periods`／`resolve_clock_window` 樁）建立 `backend/src/hbof/calendar/domain/{data_quality,flags}.py`、`backend/src/hbof/calendar/data/local_lunar_table_regions.py` 介面樁，執行 T115–T121、T121a 確認 Red

### Implementation for User Story 3

- [x] T123 [P] [US3] （完成 2026-12-17：`OffsetSpan`、`grade_of`、`clock_window`、`window_spans`、`clip`、`window_dates`；日期集合以時辰片段計算〔每區段至多 14 段〕，不逐分鐘掃描；E／F 拒絕沿用 US1 的 R-10 驗證）實作 `backend/src/hbof/calendar/domain/data_quality.py`（等級、窗口、E／F 拒絕；窗口依 data-model §2.3 定義為鐘錶讀數落在窗口內的實際時刻集合，plan R2；集合以區段清單表示，不得以起訖界代替，plan R14；依 data-model §2.14「等級 B／C／D 的日期規則」把集合換成標準時刻並求判定用日期與有效日期，不唯一時產生 `DATE_AMBIGUOUS_UNDER_DST`，plan R12）
- [x] T124 [P] [US3] （完成 2026-12-17：`Asia/Seoul`、`Asia/Pyongyang`、`Asia/Ho_Chi_Minh`、`Asia/Saigon`，四者皆在套件 tzdata `zones` 內。2026-12-17 專案負責人決定加入 tzdb backward 連結 `ROK`〔＝`Asia/Seoul`〕，`1.0.0` 未發布故不升版；依套件 `tzdata.zi` 連結列與 TZif 逐位元組比對，鎖定 tzdata 2026.6 中這 3 個正式時區的連結只有 `ROK`、`Asia/Saigon`，清單共 5 個；回歸測試先 Red 後 Green，見 Red／Green 紀錄與 research R-11）實作 `backend/src/hbof/calendar/data/local_lunar_table_regions.py`（R-11 時區清單；屬規則版本的一部分，後續於 `T165` 納入純測試端 golden snapshot，SPEC-014，plan R3-14）
- [x] T125 [US3] （完成 2026-12-17：`NEAR_SHICHEN_BOUNDARY` 等距時取較早邊界〔設計文件未定，列為待確認〕；比對後 `affected_fields` 為空的旗標不輸出）實作 `backend/src/hbof/calendar/domain/flags.py`（7 個旗標；時刻類與設定類以反事實重算 `affected_fields`，事實類依 data-model §1.4 固定對照表；反事實重算直接呼叫內部純領域子管線並利用 1899／2101 緩衝年，不重走入口範圍檢查與鐘錶時區解析；隔離 `NEAR_JIE_TRANSITION`〔僅節氣／年月柱〕與 `NEAR_SHICHEN_BOUNDARY`〔固定原絕對時刻，僅判定用時刻／時辰／日柱／有效農曆〕比對範圍；`LATE_ZI_HOUR` 固定翻轉 `late_zi_day` 並保留當前 `late_zi_hour_stem_basis`，SPEC-003，plan R3-03；等級 B／C／D 依 spec FR-023 與 §1.4「等級 B／C／D」表，含 DST 期間等級 B 子時的 `LATE_ZI_HOUR` 與 `LEAP_MONTH` 只列非 `null` 欄位的規則，plan R12、R15；敏感區間取自 `RuleManifest`）
- [x] T126 [US3] （完成 2026-12-17：`resolver.offset_periods` 每 15 分鐘取樣＋二分到秒、窗口外擴 ±1 日；節氣狀態只在節交接與 UTC+8 元旦切段；`HISTORICAL_TZ_DATA_BASIS` 依民用日期 < 1970-01-01 且時區鍵 ≠ `Asia/Taipei`，等級 A 亦適用；等級 B／C／D 且 TST=on → `not_applied_reason = PRECISION_INSUFFICIENT`，等級 A 且 TST=on 仍待 US5）在 `backend/src/hbof/calendar/application/service.py` 串接等級判定、窗口計算（含 DST 跳過與重複時段，集合為空時 `CAL_NONEXISTENT_LOCAL_TIME`；`timezone/resolver.py` 視需要擴充窗口換算）、窗口的標準時刻日期判定（不唯一的欄位為 `null`、列入 `undetermined_fields`；等級 B 的 `judgment_basis = local_standard_window`；`LATE_ZI_ADVANCE_POSSIBLE` 依修訂後的觸發條件，plan R12）、候選、限制說明、旗標，以及農曆輸入路徑（農曆 → 公曆民用日期 → 相同管線）
- [x] T127 [US3] （完成 2026-12-17：確認既有 schema 已具備 discriminator、`lunar_date`、`date_uncertain`、`occurrence`，無需修改；等級 B／C／D 的合法 `occurrence` 由 service 忽略〔T115 斷言〕）更新 `backend/src/hbof/calendar/api/schemas.py`：`TimeInput` 以 `precision` 為 discriminator，加入 `lunar_date`（`LunarDateParts`，只有 `year` 必填；plan R9）、`date_uncertain`；`occurrence` 已由 T100 加入（等級 A 的重複時刻在 US1 即需要；只檢查為字串，SPEC-R2-002），本任務確認等級 B／C／D 時忽略
- [x] T128 [US3] （完成 2026-12-17：Green 紀錄見文末 Red／Green 表）執行 T115–T121、T121a 確認 Green

**Checkpoint**：US1–US3 都能單獨驗收

---

## Phase 6: User Story 4 - 公曆與農曆互轉（含閏月） (Priority: P4)

**Goal**：公農曆雙向換算對外端點、農曆年資訊、全支援範圍逐日權威驗證（SC-002），以及 1929 年前（OD-03 選項 H）與 2097-08（OD-04）覆寫表的治理

**Independent Test**：閏月年份、大小月月底、朔接近午夜的月份，與獨立權威曆表逐日比對

- ~~T129~~（已於 2026-12-16 R3-14 精簡移除：不再為 3 個遠期近午夜日期另建 NASA GSFC 月相爬蟲與 `moon_phases_gsfc_near_midnight.csv`；遠期近午夜朔由 .NET 與寿星雙源核對，OD-04）

### Tests for User Story 4（MANDATORY — 先寫，實作前確認 FAIL）⚠️

> **RED GATE**：T130–T134、T133a 執行後 `MUST` 失敗

- [x] T130 [P] [US4] （完成 2026-12-17：606 個測試〔公曆 1900–2100 每年逐日比對與往返各 201 項、農曆 1899–2100 年資訊 202 項、參考覆蓋自檢 1 項、CWA 1 項〕；73,414 天全部比對，單獨執行 67.6 s〔冷啟動建 1898–2101 天文月表約 59 s，逐日雙向換算約 3.3 s〕；CWA 2022–2050 MUST-PASS 與全部往返通過；差異只在覆寫候選 4 個月〔逐日 1914、1916、1920、2097 各 30 天；年資訊 1914、1915、1916、1920、2097〕，共 9 項待 T141 核准覆寫後轉 Green，見 `lunar-override-review.md`）撰寫 `backend/tests/reference/test_lunar_daily_reference.py`（SC-002、FR-013）：
  - 1900-01-01～2100-12-31 每一天的 `gregorian_to_lunar`，與參考月首展開的逐日表 100% 一致：1901-02-19 起比對 .NET，之前比對寿星。
  - 全部日期雙向往返一致。
  - **CWA 2022–2050 官方抽樣 MUST-PASS**。
  - 失敗時輸出完整差異清單（日期、本系統值、各參考值），供 T138 使用。
- [x] T131 [P] [US4] （完成 2026-12-17：70 個測試；依賴覆寫的 4 項〔`test_us4_4_2097_08_07_is_the_first_day_by_override`、`test_r06_historical_month_starts_by_override[1914-11-17|1916-02-03|1920-11-10]`〕待 T141 核准覆寫後轉 Green，其餘通過；月份編號與大小月取自 .NET 月表 fixture）撰寫 `backend/tests/reference/test_material_lunar_cases.py`：
  - US4 #1：2025-08-01 → 閏六月。
  - US4 #3：大月三十與小月二十九的月底（取自 fixture）。
  - US4 #4：2057-09 初一 = 09-29、2089-09 初一 = 09-04、2097-08 初一 = 08-07（覆寫後 evidence 為 `authority_override`）。
  - US4 #5：不存在的農曆日期。
  - 2033 閏十一月。
  - §8.4、§11.2：2025 閏六月十五與十六回傳正確的原始農曆日期與 `is_leap_month`；紫微出生月的分界不屬本功能。
  - R-06 歷史月首 1914-11-17、1916-02-03、1920-11-10（經覆寫對齊）。
- [x] T132 [P] [US4] （完成 2026-12-17：120 個測試，全部通過；真實 service；`bool` 當 `int` 沿用 2A 決策拋 `TypeError`〔`LunarDateInput`、`lunar_year_info`；`is_leap_month` 非 `bool` 亦拋 `TypeError`〕；`datetime` 傳入 `gregorian_to_lunar` 拋 `TypeError`；合法無關設定的結果與不帶設定時完全相等〔`rule` 為預設設定的規則清單〕）撰寫 `backend/tests/unit/calendar/test_lunar_conversion_service.py`（含 SPEC-008／SPEC-010 規則，plan R3-08／R3-10、research R-10、python-interface §3）：
  - `gregorian_to_lunar`、`lunar_to_gregorian`、`lunar_year_info` 的回傳（`LunarConversion` 含 `LunarYearInfo`：正月初一、閏月、各月大小，FR-011）。
  - `gregorian_to_lunar` 同時接受 `datetime.date` 與嚴格 `YYYY-MM-DD` 字串（`date | str`）；明確拒絕 `"20250801"`（無連字號）與 `"2025-W31-5"`（ISO 週日期）→ `CAL_INVALID_DATETIME`（SPEC-008、SPEC-010）。
  - US4 #7：`Asia/Seoul`、`Asia/Ho_Chi_Minh` 仍以東八區換算，結果標明基準並帶 `LOCAL_LUNAR_TABLE_MAY_DIFFER`（`affected_fields == ["lunar_date", "lunar_year_info"]`，data-model §1.4）。
  - 閏月帶 `LEAP_MONTH`（`affected_fields == ["lunar_date"]`）。
  - `LunarConversion` 與 `LunarYearInfo` 都帶 `rule`（data-model §2.9）。
  - US4 #8：其他 `lunar_table_basis` → `CAL_UNKNOWN_RULE_SETTING`；傳入合法但無關的流派設定（如 `true_solar_time = "on"`、`late_zi_day = "no_advance"`、`year_boundary = "lunar_new_year"`）時驗證合法後予以忽略，未知鍵或非法值仍回 `CAL_UNKNOWN_RULE_SETTING`（SPEC-010）。
  - `timezone = None` 省略合法；空字串 `timezone = ""`、純空白字串 `"   "` 或非法時區名稱 → `CAL_TIMEZONE_INVALID`（SPEC-010）。
  - 公農曆轉換多重錯誤優先序依 R-10 確定回傳單一錯誤（`CAL_TIMEZONE_INVALID` → `CAL_UNKNOWN_RULE_SETTING` → 語法 `CAL_INVALID_DATETIME`／`CAL_INVALID_LUNAR_DATE` → 輸入年份範圍 `CAL_YEAR_OUT_OF_RANGE` → 農曆月表存在性 `CAL_INVALID_LUNAR_DATE` → 換算後公曆範圍 `CAL_YEAR_OUT_OF_RANGE`）；Python 介面防呆拒絕 `bool` 當 `int`（SPEC-010）。
  - 範圍：公曆 1900–2100；`lunar_year_info` 1899–2100。
- [x] T133 [P] [US4] （完成 2026-12-17：59 個測試，全部通過；含 T121 延後的 `LunarDateInput` 缺欄位／`is_leap_month: 1` → 400；`x-error-codes` 案例表與契約逐碼相等；`test_contract_solar_terms.py` 的 OpenAPI 限縮範圍擴大為含三個農曆操作，排除 schema 清單縮為空集合〔全文件相等仍屬 T158〕）撰寫 `backend/tests/contract/test_contract_lunar.py`：
  - `POST /lunar/from-gregorian`、`POST /lunar/to-gregorian`、`GET /lunar/years/{lunar_year}` 的回應符合 schema。
  - 各端點 `x-error-codes` 列出的每個錯誤碼都回 422 與 `ErrorResponse`。
- [x] T133a [P] [US4] （完成 2026-12-17：13 個 POST＋2 個 GET 請求涵蓋五個錯誤碼；金絲雀出現 0 次）在 `backend/tests/integration/test_log_redaction.py`（T082a）加入 US4 三個農曆端點的 `CAL_*` 錯誤路徑（G2；SC-008、FR-032）：以帶金絲雀的請求觸發 `CAL_INVALID_LUNAR_DATE`、`CAL_INVALID_DATETIME`、`CAL_YEAR_OUT_OF_RANGE`、`CAL_TIMEZONE_INVALID`、`CAL_UNKNOWN_RULE_SETTING`（含金絲雀作為未知欄位名稱），斷言 caplog、stderr、回應 header 與錯誤回應 body 中金絲雀出現 0 次
- [x] T134 [P] [US4] （完成 2026-12-17：11 個案例，位元組完全相等）在 `backend/tests/integration/test_http_service_parity.py` 加入三個農曆端點的 parity 案例（SC-010）

- [x] T135 [US4] （完成 2026-12-17：Red 與部分 Green 紀錄見文末 Red／Green 表；最終 Green 屬 T142）建立 service 農曆方法與 router 端點介面樁，執行 T130–T134、T133a 確認 Red

### Implementation for User Story 4

- [x] T136 [US4] （完成 2026-12-17：嚴格日期解析 `parse_conversion_date` 置於 `domain/lunar_calendar.py`〔ASCII 數字、`fullmatch`，月日先於年份檢核〕；旗標以 `domain/flags.py` 的 `lunar_conversion_flags` 依 §1.4 轉換欄產生；`settings` 型別比照 `BirthMomentInput` 放寬為 `CalendarRuleSettingsInput | Mapping[str, object] | None`，以便 HTTP 層把未知鍵交給領域回 `CAL_UNKNOWN_RULE_SETTING`；生日查詢與轉換共用農曆分段檢核 `_lunar_civil_date`；轉換結果的 `rule` 一律為預設設定的規則清單〔等於 `rule_manifest()`〕，即使傳入合法的無關設定亦同，與不帶設定時完全相等〔專案負責人 2026-12-17 核准，已記入 python-interface §3〕；python-interface §3 轉換方法的 `settings` 型別同步改為 `CalendarRuleSettingsInput | Mapping[str, object] | None`〔專案負責人 2026-12-17 核准〕）在 `backend/src/hbof/calendar/application/service.py` 實作 `gregorian_to_lunar`（接受 `date | str` 並於領域層執行嚴格 `^\d{4}-\d{2}-\d{2}$` 檢核，SPEC-008／SPEC-010）、`lunar_to_gregorian`、`lunar_year_info`、`LunarConversion`（含 `LEAP_MONTH`、`LOCAL_LUNAR_TABLE_MAY_DIFFER` 旗標，沿用 `domain/flags.py`；遵循 R-10 公農曆轉換優先序與合法無關設定忽略規則）（註：與 US5 `T153` 共編 `service.py`，須序列化執行，SPEC-009）
- [x] T137 [US4] （完成 2026-12-17：`LunarDateInput` 改為嚴格請求模型並與 `CalendarResult.original_lunar_input` 共用；`app.openapi()` 與契約限縮範圍相等）在 `backend/src/hbof/calendar/api/schemas.py` 與 `backend/src/hbof/calendar/api/router.py` 實作三個農曆端點：一律採同步 **`def`**（threadpool 執行，不阻塞 event loop，SPEC-011）；`POST /lunar/from-gregorian` 直接將 `req.date` 字串交給 `service.gregorian_to_lunar`，不在 router 重複解析或驗證日期（SPEC-008，plan R3-08）
- [x] T138 [US4] （完成 2026-12-17：差異 4 個月〔1914 十月、1916 正月、1920 十月、2097 七月〕，.NET 與寿星一致，本系統朔皆在 UTC+8 午夜後 1～6 分鐘；1898-12～1911 與 CWA 2022–2050 無差異；⛔ 未觸發；覆寫表仍為 0 列）執行 T130、T131，把所有月首差異整理成 `specs/001-calendar-foundation/lunar-override-review.md`：
  - 每列列出：農曆年月與閏月、本系統精確朔時刻（UTC+8）、.NET 值、寿星值、CWA 值（有的話）、建議的覆寫值與理由（已移除 GSFC 輔助欄，R3-14）。
  - 依 OD-03／OD-04，預期差異只在 1899–1928 與 2097-08。
  - 1901-02-19 之前（.NET 表範圍外）以寿星為主要參考（spec FR-013，2026-12-15）；這段的覆寫候選同樣逐列送 T140 核准，並註明證據來源（含 T139 的人工查核結果，不提交中研院資料）。
  - ⛔ 其他年份出現差異時，停止並提報，不得列為覆寫候選。
- [x] T139 [US4] 人工查核：以中研院「兩千年中西曆轉換」逐月比對 1898-12～1901-02（這段只有寿星一個開放來源），結果記入 `lunar-override-review.md`（不提交中研院資料，R-06）（完成 2026-12-17：審查者以瀏覽器逐月查詢中研院「兩千年中西曆轉換」1898 年十一月～1901 年正月共 28 個月首，月首當日皆為初一、前一日皆非初一，與寿星及本系統 0 個不一致，不需新增覆寫；只記結論於 `lunar-override-review.md` §5，未提交中研院資料）
- [x] T140 [US4] （完成 2026-12-17：專案負責人逐列核准 `lunar-override-review.md` §3 四列，全部 Approved〔1914 十月 → 1914-11-17、1916 正月 → 1916-02-03、1920 十月 → 1920-11-10、2097 七月 → 2097-08-07〕，approved_by `專案負責人`、日期 2026-12-17，記入該檔 §6；無 Rejected 列。T139 中研院人工查核於本列核准時另行追蹤、未阻擋核准，其後已於同日完成〔0 個不一致，見 T139〕：該段 1898-12～1901-02 本系統與寿星 0 差異、無覆寫候選）🔒 專案負責人**逐列**核准 `lunar-override-review.md` 的覆寫候選：
  - 每列至少兩個來源一致，或一個來源加文獻說明（R-06 覆寫治理）。
  - 每列標記 Approved／Rejected 與日期。
  - 有任何列被拒時，依 OD-03 說明另行處理，可能需要修改 spec。
  - 本檢查點阻擋 `T141`、`T142`、`T165` 以及 `T155`、`T159` 之最終驗證；US5 與 Polish 中不依賴 `T141` 的任務（如 `T157`、`T161`、`T162`）可先行（共用檔 `service.py` 與 `test_log_redaction.py` 須序列化）。
- [x] T141 [US4] （完成 2026-12-17：`lunar_authority_overrides.csv` 寫入 T140 核准的 4 列且只有這 4 列，`lunar_override_table_version` 由 `2026-12-16.0` 升為 `2026-12-17.0`；`source` 為「.NET ChineseLunisolarCalendar + 寿星 lunar_python 1.5.0」，`url` 取自兩個 fixture provenance〔.NET `raw.githubusercontent.com` commit `416e56b` 的 `ChineseLunisolarCalendar.cs`、寿星 `https://github.com/6tail/lunar-python`，半形空白分隔〕，`retrieved_at` 2026-12-16，`approved_by` 專案負責人，`approved_date` 2026-12-17，實際內容見 `lunar-override-review.md` §3.3；檔案維持 UTF-8、LF，`parse_lunar_overrides` 解析通過。沒有測試或文件鎖定覆寫表版本字串或內容〔`test_service_build.py` 以解析結果比對版本；內容雜湊屬 T165〕；`calendar_rule_version` 維持 `1.0.0`〔尚未定版，T165 才鎖定 snapshot〕。另修正 `CalendarTables` 套用範圍：農曆 Y 年的月表原只套用 Y 年列與「Y+1 年正月」列，Y−1 年十一、十二月〔含閏月〕若有覆寫列，該月延伸到公曆 Y 年一月的日期以 Y 年月表查詢時會漏套；已改為一併套用 Y−1 年 11–12 月列〔該月表從冬至 Y−1 所在的 Y−1 年十一月起，必含這些月份〕，並先寫回歸測試 `test_override_of_a_month_running_into_the_next_gregorian_year_is_applied` 確認 Red〔斷言失敗：閏十一月 `days` 29≠30、`source` 不符〕再轉 Green。本次 4 列皆不受此影響：初一與受影響月份都在同一公曆年〔1914-11、1916-02、1920-11、2097-08〕，1916 正月列改變的 1915 十二月月長原本就由「Y+1 年正月」規則套用）只把 T140 核准的列加入 `backend/src/hbof/calendar/data/lunar_authority_overrides.csv`，每列附 source、url、retrieved_at、reason、approved_by、approved_date，並更新 `lunar_override_table_version`（最終覆寫表內容雜湊將於 `T165` 納入純測試端 golden snapshot，R3-14）。`MUST NOT` 為了讓測試通過而新增未核准或未查證的覆寫
- [x] T142 [US4] （完成 2026-12-17：Green 紀錄見文末 Red／Green 表：T130–T134、T133a 同一組 902 passed、0 failed；先前 13 項依賴覆寫的案例全部轉 Green，SC-002 逐日比對 1900–2100 100% 一致；全套 2701 passed、0 failed。T139 中研院人工查核當時仍待完成，其後已於同日完成〔0 個不一致，見 T139〕）執行 T130–T134、T133a 確認 Green（SC-002 100%）

**Checkpoint**：US1–US4 都能單獨驗收

---

## Phase 7: User Story 5 - 真太陽時校正（可選） (Priority: P5)

**Goal**：啟用真太陽時且提供經度時，依 24 小時最短有號同餘差經度修正與均時差（常規時區等價於「絕對時刻＋經度×4 分鐘＋均時差」，國際換日線周邊不致錯日，SPEC-005）計算校正後時刻，並用它判定日期、時辰與晚子時；節氣比較不受影響；回傳校正明細與真太陽時敏感旗標

**Independent Test**：素材 §8.6 的台北、首爾、烏魯木齊經度修正量，以及以獨立來源核對的均時差

### Reference fixture（先於本故事測試）

- [x] T143 [US5] （完成 2026-12-17：R-12 新增「PyEphem 均時差方法」：`EoT = (GAST − RA☉ + 12h) − UT1` 正規化到 ±12h，`ephem` 4.2.1、`Observer` 經緯 0／氣壓 0、`Sun().g_ra`（不用 `a_ra`，差 1.4–1.9 s），時間尺度依 D-TIME 對映為 PyEphem UT；NOAA 試算表公式只在本機人工比對 60 列，最大差 3.23 s，未提交）確認 PyEphem（已隨 OD-06 核准）計算均時差的方法（太陽視赤經與平太陽時之差），在 research.md R-12 記錄公式、`ephem` 版本與時間尺度；NOAA 只做本機人工比對，不提交（plan TD-3）
- [x] T144 [US5] （完成 2026-12-17：工具 1.0.0 只 import `_provenance`、`ephem` 與標準庫；1900、1950、2000、2024、2100 五年 × 12 月 15 日 04:00:00 民用 UTC，共 60 列，均時差到 0.01 s；provenance 與既有 fixture 同格式〔LF 正規化雜湊〕；`THIRD_PARTY_NOTICES.md` pyephem 列加入 `equation_of_time.csv` 與出處聲明）撰寫並執行 `backend/tests/reference/tools/build_eot_reference.py`（無例外禁止 import `hbof`、`skyfield`、`jplephem`，R3-14）：以 PyEphem（T143 確認的方法）產生 `backend/tests/reference/fixtures/equation_of_time.csv`（12 個月 × 至少 3 個年份）＋provenance，並更新 `THIRD_PARTY_NOTICES.md`

### Tests for User Story 5（MANDATORY — 先寫，實作前確認 FAIL）⚠️

> **RED GATE**：T145–T149、T149a 執行後 `MUST` 失敗

- [x] T145 [P] [US5] （完成 2026-12-17：`fakes.py` 的 `SyntheticEventsProvider`／`AnchoredEventsProvider` 加 `eot_seconds` 常數均時差〔`call_count` 不變〕；`TRUE_SOLAR_TIME_SENSITIVE` 兩向反事實〔off 帶經度、on 皆測〕）撰寫 `backend/tests/unit/calendar/test_true_solar_time.py`（涵蓋 SPEC-005、SPEC-010，plan R3-05／R3-10、data-model §2.4）：
  - 公式：經度修正採 24 小時（86,400 秒）最短有號同餘差 `lon_corr_s = ((round(lon * 240) - standard_offset_seconds + 43200) % 86400) - 43200`，`corrected_local = local_standard + timedelta(seconds=lon_corr_s + eot_s)`（FR-025；在常規時區 `|standard_offset| ≤ 12h` 與原 `instant_utc + round(lon * 240) s + EoT` 完全等價）；台北 121.6 → +384 s（+6.4 分鐘）。
  - **國際換日線案例（SPEC-005，plan R3-05）**：`Pacific/Apia`（`lon = -171.75`、`+13:00`、`2024-05-01 12:00`）→ `longitude_correction_seconds = -1620`（`lon_corr_min = -27.0`），校正後日期維持 **`2024-05-01`**（不錯推前一天 `2024-04-30`）；另可驗證 `Pacific/Kiritimati`（`lon = -157.3`、`+14:00`）。
  - **`true_solar_time = off` 帶經度（US5 #6）欄位值斷言（SPEC-010，data-model §2.4）**：`applied = False`、`not_applied_reason = None`、`longitude = 121.6`（保留原提供值），其餘校正欄位（`*_seconds`、`*_minutes`、`corrected_local`）皆為 `None`；對照未提供經度時 `longitude = None`。
  - US5 #3：13:02 → 12:55 → 午。
  - US5 #5：DST 期間以已扣除正值 DST 的 `local_standard` 為基準，1 小時不重複計入也不遺漏。
  - 跨午夜：標準 00:10、校正 −15 分鐘 → 前一日 23:55；`advance` 下日柱為原日期，`no_advance` 下日柱為前一日（Edge Case，兩種設定都測）。
  - US5 #2（FR-026）：節交接後 5 分鐘、總校正 −10 分鐘，節區間仍依原絕對時刻判定。
  - 帶秒的校正量（10:59:40 → 巳）。
  - 結果分別列出經度修正量、均時差與總校正量（FR-024）。
- [x] T146 [P] [US5] （完成 2026-12-17）撰寫 `backend/tests/unit/calendar/astronomy/test_equation_of_time.py`（符號慣例、值域約 ±17 分鐘、正規化到 ±12h、輸出整數秒）
- [x] T147 [P] [US5] （完成 2026-12-17：另以服務層逐列核對 `true_solar_time = on`、經度 120、`Etc/GMT-8` 的 `equation_of_time_seconds`；以 `EquationOfTimeReport` 警告輸出最大差）撰寫 `backend/tests/reference/test_equation_of_time_reference.py`：與 `equation_of_time.csv` 相差 ≤ 30 秒（R-12）
- [x] T148 [P] [US5] （完成 2026-12-17：三地都在 2024-03-15 04:00Z〔fixture 列〕查詢，均時差同時對 fixture 核對；US5 #6 以台北 2024-02-15 13:05〔未→午〕與烏魯木齊 12:00〔午→巳〕驗證；另測等級 B／C 帶經度不套用、不出旗標）撰寫 `backend/tests/reference/test_material_tst_cases.py`：
  - US5 #1（§8.6）：121.6／`Asia/Taipei` → 約 +6 分鐘；127.0／`Asia/Seoul`（日期 `MUST` 選在 +09:00 期間，S-6）→ −32 分鐘；87.6／`Asia/Shanghai` → −130 分鐘（−129.6）。均時差與總校正量同時列出。
  - US5 #4：等級 A 啟用真太陽時但缺經度 → `CAL_LONGITUDE_REQUIRED`，不以預設經度代替。
  - 經度超出 −180～180、NaN 或 inf → `CAL_LONGITUDE_INVALID`。
  - US5 #6：未啟用真太陽時但提供經度，且校正與否會讓時辰不同 → `TRUE_SOLAR_TIME_SENSITIVE`，附 `affected_fields`。
- [x] T149 [P] [US5] （完成 2026-12-17）撰寫 `backend/tests/contract/test_contract_birth_moment_tst.py`：`TrueSolarTimeCorrection`（含 `true_solar_time = off` 帶經度情境，R3-10）符合 schema；`CAL_LONGITUDE_REQUIRED`、`CAL_LONGITUDE_INVALID`（含 `longitude` 傳入 `NaN`／`±inf` 回 422 而非 400，且回應序列化禁止 `NaN`，R3-10）回 422；`TRUE_SOLAR_TIME_SENSITIVE` 旗標符合 schema
- [x] T149a [P] [US5] （完成 2026-12-17：另含 `NaN`／`Infinity`／`-Infinity` 字面量與等級 B 視窗的 `CAL_LONGITUDE_INVALID`）在 `backend/tests/integration/test_log_redaction.py`（T082a）加入 US5 的 `CAL_*` 錯誤路徑（G2；SC-008、FR-032）：以金絲雀經度（123.4567 與超出範圍的變體）與金絲雀出生時刻觸發 `CAL_LONGITUDE_REQUIRED`、`CAL_LONGITUDE_INVALID`，斷言 caplog、stderr、回應 header 與錯誤回應 body 中金絲雀出現 0 次

- [x] T150 [US5] （完成 2026-12-17：Red 紀錄見文末 Red／Green 表）建立 `backend/src/hbof/calendar/astronomy/equation_of_time.py`、`backend/src/hbof/calendar/domain/true_solar_time.py` 介面樁，執行 T145–T149、T149a 確認 Red

### Implementation for User Story 5

- [x] T151 [P] [US5] （完成 2026-12-17：民用時刻經 `CivilTimeScale.to_tt_jd`〔D-TIME〕得 `Time`；`Time.gast`、`earth.at(t).observe(sun).apparent().radec(epoch="date")` 的視赤經、`Time.ut1` 的當日時數；整數秒四捨五入〔半數遠離零〕；naive 時刻拋 `ValueError`；`typings/skyfield` 補 `Time.gast`、`ICRF.radec`、`Angle.hours`；與 PyEphem fixture 60 列最大差 0.83 s〔2100-03-15〕）實作 `backend/src/hbof/calendar/astronomy/equation_of_time.py`（`EoT = GAST − RA☉ + 12h − UT1`，正規化）
- [x] T152 [P] [US5] （完成 2026-12-17：經度秒數依公式用 Python `round(lon * 240)`；`*_minutes` 以整數運算四捨五入到 0.1〔半數遠離零，不出 `-0.0`〕；`true_solar_time_not_applied` 取代 service 內私有函式）實作 `backend/src/hbof/calendar/domain/true_solar_time.py`（純函式 24 小時最短同餘差公式與明細，輸入為均時差；對齊 data-model §2.4 未套用時各欄位值，SPEC-005／SPEC-010）
- [x] T153 [US5] （完成 2026-12-17：`AstronomicalEventsProvider` 新增 `equation_of_time_seconds`〔不快取，經 provider 鎖序列化，值域防護 ±30 分鐘〕；等級 A 帶經度一律計算校正，on 時以校正後時刻判定日期、時辰、晚子時與 `NEAR_SHICHEN_BOUNDARY`，節氣狀態仍以 `instant_utc`；`TRUE_SOLAR_TIME_SENSITIVE` 以日／時辰子流程欄位兩向反事實比較〔off 帶經度比較校正後、on 比較未校正〕，`related_setting = "true_solar_time"`，只限等級 A；等級 B／C／D 行為不變）在 `backend/src/hbof/calendar/domain/flags.py` 加入 `TRUE_SOLAR_TIME_SENSITIVE`（反事實）。在 `backend/src/hbof/calendar/application/service.py` 串接：等級 A 且啟用時，以 `judgment_basis = true_solar_time` 判定日期、時辰與晚子時；節氣仍以原絕對時刻比較（註：與 US4 `T136` 共編 `service.py`，須序列化執行，SPEC-009）
- [x] T154 [US5] （完成 2026-12-17：Green 紀錄見文末 Red／Green 表）執行 T145–T149、T149a 確認 Green

**Checkpoint**：五個使用者故事都能單獨驗收

---

## Phase 8: Polish、跨切面驗證與部署準備

**Purpose**：確定性、日誌遮蔽、HTTP 安全、錯誤碼全矩陣、效能、容器與 CI 關卡。本階段的測試是對已實作行為的跨切面驗證；任何失敗都視為 bug：`MUST` 先寫能重現問題的回歸測試再修正，不得降低預期

- [x] T155 [P] （完成 2026-12-17：31 項，單檔 56.3 s；10 個生日輸入〔等級 A×6〔含農曆輸入、真太陽時、DST、第二次 occurrence、當地曆表〕、B×2、C、D〕＋節氣 3 年＋三種農曆換算各 3 筆，共 22 個查詢各 1,000 次逐位元組相同；冷／熱／兩個新建 service 一致；五個端點 HTTP 各 1,000 次 body 相同、`X-Request-Id` 每次不同且只在 header；`ThreadPoolExecutor` 8 執行緒對新建冷 service 交錯並行 88 筆，以及 `threading.Barrier` 讓 14 個執行緒同時冷查詢 1950 年〔重複 3 個新建 service〕，皆與單執行緒序列化逐位元組相同，無例外）補齊並執行 `backend/tests/integration/test_determinism.py`（SC-004、FR-029；骨架為 T095a；最終執行依賴 `T141`，SPEC-009、SPEC-011）：
  - 代表性輸入（等級 A、B、C、D、農曆輸入、啟用真太陽時、候選、旗標）各重複 1,000 次，序列化結果逐位元組相同。
  - 冷快取與熱快取、新建 service 實例之間結果相同。
  - 經 HTTP 重複時 body 相同；`X-Request-Id` 只在 header。
  - **多執行緒並行測試（SPEC-011，plan R3-11、research R-14）**：以 `ThreadPoolExecutor` 對新建冷快取 `CalendarService` 同時並行查詢多組不同輸入與**多執行緒同時冷查詢同一年份**，確認無競態、無例外，且每筆並行回傳結果與單執行緒執行逐位元組完全一致。
- [x] T156 [P] （完成 2026-12-17：16 項；探針路由全部移除，改用五個正式端點；新增 `API_HTTPS_REQUIRED`、`API_METHOD_NOT_ALLOWED`、`API_SERVICE_UNAVAILABLE`、`CAL_RATE_LIMITED` 錯誤路徑與 `Origin: null`；`API_INTERNAL_ERROR` 改以注入的失敗 service〔例外訊息含金絲雀〕觸發；`API_REQUEST_MALFORMED` 涵蓋型別錯、非 JSON、路徑年份含金絲雀與巢狀未知鍵〔`body.gregorian_date.<unknown>`〕；五個端點成功路徑只斷言日誌、stderr 與 header；13 個 `CAL_*` 與 8 個 `API_*` 全部涵蓋，金絲雀 0 次）補齊並執行 `backend/tests/integration/test_log_redaction.py`（SC-008、FR-032；骨架與金絲雀為 T082a，各故事已由 T094a、T108a、T121a、T133a、T149a 逐步擴充；**須於 `T133a` 與 `T149a` 完成後依序執行，避免同檔編輯衝突**，SPEC-009）：
  - 補齊尚未涵蓋的錯誤碼（目標：全部 13 個 `CAL_*` 與 8 個 `API_*`），並加入五個端點的成功路徑；探針路由改用正式端點；確認 404 未匹配路由帶金絲雀路徑時日誌 `route == "<unmatched>"` 且金絲雀 0 次。
  - **錯誤路徑**：擷取 caplog、stderr、回應 header 與回應 body，斷言金絲雀字串（含各種格式化形式）出現 0 次。
  - **成功路徑**：只擷取 caplog、stderr 與回應 header 斷言 0 次；**不**斷言回應 body，因為成功回應本來就會合法回傳輸入衍生值（例如 `moment.clock_local`、`true_solar_time.longitude`），與 SC-008（只約束日誌與錯誤回應）及 quickstart §4 一致（I1，2026-12-15）。
  - 「金絲雀作為鍵名」：以金絲雀字串作為請求本文的未知欄位名稱（`API_REQUEST_MALFORMED`）與 `settings` 的未知欄位名稱（`CAL_UNKNOWN_RULE_SETTING`），斷言錯誤回應以 `"<unknown>"` 表示、金絲雀出現 0 次（U2）。
- [x] T157 [P] （完成 2026-12-17：122 項全部通過，未發現缺漏行為；五個端點逐一：超限 25 次全部 429＋`Retry-After`≥1＋`CAL_RATE_LIMITED`、五端點共用同一 client bucket；受信任代理下輪換偽造最左側 IP 仍 429、另一真實 client 不受影響、多層受信任 hop 由右向左剝除；非受信任 peer 與未設定受信任代理時忽略 `X-Forwarded-For`／`X-Forwarded-Proto`；6 種不允許 Origin〔含 `null`、他 scheme、他 port、後綴偽裝、尾斜線〕的請求與預檢皆 403 JSON 且無 ACAO；允許 Origin 的 200、預檢與 429 皆帶 ACAO；正式模式 plain HTTP 403＋HSTS、受信任代理 `https` 200＋HSTS；`Cache-Control` 分級與 11 種錯誤回應 `no-store`；`/healthz` 50 次不受限流）撰寫並執行 `backend/tests/integration/test_http_security.py`（SC-010、FR-035；SPEC-004、SPEC-015），以真實 app 對 5 個端點驗證：
  - 超過限額的請求 100% 回 429＋`Retry-After`＋`CAL_RATE_LIMITED`。
  - **反代理標頭防偽造（SPEC-004）**：受信任代理下 `X-Forwarded-For` 由右向左剝除，驗證偽造最左側 IP 無法繞過限流；非受信任 socket peer 傳送的 `X-Forwarded-For`／`X-Forwarded-Proto` 一律忽略。
  - 不允許的 Origin（含 **`Origin: null`**）100% 回 403 JSON `API_ORIGIN_NOT_ALLOWED`，且沒有 `Access-Control-Allow-Origin`；不允許來源的預檢 `OPTIONS` 回 403 JSON（非 400 純文字）；允許 Origin 觸發 429 時仍帶 `Access-Control-Allow-Origin`。
  - 正式模式下非 HTTPS 回 403 `API_HTTPS_REQUIRED` 並附 HSTS。
  - **`Cache-Control` 分級（SPEC-015）**：純公開無個資 GET 端點（`/solar-terms/{year}`、`/lunar/years/{lunar_year}`）200 回應為 `Cache-Control: public, max-age=86400`；POST 端點、`/healthz` 與所有錯誤回應固定為 `Cache-Control: no-store`。
  - `/healthz` 不受限流。
- [x] T158 [P] （完成 2026-12-17：56 項；矩陣 53 列〔spec Edge Cases 每種錯誤情境各一列、`occurrence = "third"` → 422 `CAL_INVALID_DATETIME`〕涵蓋契約 `ErrorCode` 全部 21 碼；每列斷言狀態碼、該 operation 契約 `x-error-codes`〔404／405 對照 `components/responses` 的 `NotFound`／`MethodNotAllowed`〕、`ErrorResponse`、`details` 精確值〔偏移、候選、`field`／`allowed_values`、`fields`〕、`request_id`、`no-store`、無部分結果；探針路由移除，`API_INTERNAL_ERROR` 以 `create_app(calendar_service=…)` 注入失敗 service〔應用程式的 service 依賴注入接縫；router 未使用 FastAPI `Depends`，故未改生產碼〕；**`app.openapi()` 與 `contracts/openapi.json` 整份文件經 R-17 差異器 0 差異**，`tests/contract/_scoping.py` 已刪除，`test_contract_solar_terms.py` 改比對整份契約）補齊並執行 `backend/tests/contract/test_error_code_matrix.py`（SC-007、FR-031、FR-036；骨架與 8 個 `API_*` 案例為 T082b）：
  - 13 個 `CAL_*`（12 個領域層＋`CAL_RATE_LIMITED`）＋8 個 `API_*` 錯誤碼經 HTTP 各至少觸發一次；`API_NOT_FOUND`、`API_METHOD_NOT_ALLOWED` 的回應對照契約 `components/responses` 的 `NotFound`、`MethodNotAllowed`（全域回應，不掛個別 path；research R-17）；T082b 的探針路由改用正式端點。`API_INTERNAL_ERROR` 以 dependency override 注入失敗；`API_SERVICE_UNAVAILABLE` 以 lifespan 未就緒 readiness state 經 `/healthz` 觸發；`API_NOT_FOUND`、`API_METHOD_NOT_ALLOWED`、`API_PAYLOAD_TOO_LARGE`、`API_REQUEST_MALFORMED`、`API_ORIGIN_NOT_ALLOWED`、`API_HTTPS_REQUIRED` 都要涵蓋。
  - spec Edge Cases 的每種錯誤情境都逐條列為案例；另含 `occurrence` 非法值（字串 `"third"`）→ 422 `CAL_INVALID_DATETIME`，不是 400（FR-031，SPEC-R2-002）。
  - 斷言 HTTP 狀態碼對應、`ErrorResponse` schema、`details` 只含白名單欄位、沒有任何部分結果。
- [x] T159 [P] （完成 2026-12-17：3 項，134.4 s；i5-9400F／Windows 10／CPython 3.14.9；service 冷 p50 0.73／p95 386.97／max 824.23 ms、熱 0.70／2.56／3.40 ms；HTTP smoke 冷 5.92／388.55／810.03 ms、熱 5.79／8.02／71.55 ms；四項 p95 < 1 s，未啟用 `HBOF_WARMUP_YEARS`；固定 seed 以 SHA-256 計數器產生〔不使用 `random`，避免 S311 與直譯器版本差異〕；數值記入 research R-14）撰寫並執行 `backend/tests/perf/test_latency.py`（marker `perf`；SC-009；最終量測依賴 `T141`，SPEC-009、SPEC-011），量測條件依 R-14：
  - 單一 worker 行程；星曆載入（啟動暖身）完成後才開始計時。
  - 1,000 筆依序送出的請求，輸入為固定 seed 的合成資料（涵蓋等級 A–D、農曆輸入、啟用真太陽時，年份分散於 1900–2100）。
  - 年度快取冷（新建 service）與熱（同批輸入第二輪）各量一次，兩者 p95 都 `MUST` < 1 秒。
  - 行程內 service 與 HTTP smoke 在相同條件下量測，HTTP smoke 門檻同樣是 p95 < 1 秒。
  - 輸出硬體摘要與冷／熱 p50／p95／max，供 `T167` 與 `T168` 記錄。失敗時先分析效能，必要時依 R-14 評估 `HBOF_WARMUP_YEARS` 啟動暖身，不得放寬門檻
- [x] T160 （完成 2026-12-17：T155–T159 首次執行即全部通過，未發現產品 bug，`backend/src/` 未修改；開發中出現的失敗皆為測試自身錯誤〔T156 成功路徑的健全性斷言誤以為結果 body 含時區名稱，改為斷言 `true_solar_time.longitude`；lint 行長與 B023〕，預期值未變。另發現 1 項規則資料待決事項：tzdb backward 連結 `ROK`〔＝`Asia/Seoul`〕不在「當地曆表可能不同」清單，記入 research R-11，待專案負責人決定）彙整 T155–T159 的結果。發現 bug 時，先在對應層新增回歸測試，再修正並重跑
- [x] T161 [P] （完成 2026-12-17：`backend/Dockerfile` 三階段〔`uv` 映像 → builder → runtime〕；builder `uv sync --locked --no-dev --no-group tools`〔先 `--no-install-project` 再 `--no-editable` 安裝專案〕，星曆以 `fetch_ephemeris.py --dest` 下載或經 build-arg `EPHEMERIS_LOCAL_FILE`〔BuildKit bind mount〕／`EPHEMERIS_MIRROR_URL` 取得，一律 SHA-256 驗證；runtime `python:3.14-slim`、uid 10001 非 root、`PYTHONDONTWRITEBYTECODE=1`、`PYTHONTZPATH=""`、`HBOF_EPHEMERIS_PATH`、Python `HEALTHCHECK`；uvicorn `--workers 1 --no-access-log --timeout-graceful-shutdown 15`，並加 `--no-proxy-headers`〔Uvicorn 預設開啟代理標頭，須明確關閉〕，不設 `--forwarded-allow-ips`；`backend/.dockerignore` 採允許清單。base image 以 tag 釘選：離線無法驗證 digest，digest 釘選列為後續追蹤；本機無 Docker，未建置）建立 `backend/Dockerfile` 與 `backend/.dockerignore`（SPEC-004、SPEC-011，plan R3-04／R3-11）：
  - 多階段建置：builder stage 執行 **`uv sync --locked --no-dev --no-group tools`**（確保 `lunar_python`／`ephem` 不進 runtime image），並以 `scripts/fetch_ephemeris.py` 取得與驗證星曆（支援可選 build-arg 注入本機星曆檔或 mirror URL，一律強制 SHA-256 驗證；checksum 不符時建置失敗）。
  - runtime stage：`python:3.14-slim`（或 T006 決定版本）、非 root、唯讀檔案系統、設定 **`PYTHONDONTWRITEBYTECODE=1`**、`PYTHONTZPATH=""`、`HBOF_EPHEMERIS_PATH`，並內建 **Python-based `HEALTHCHECK`**（因 slim 映像無 `curl`）。
  - 啟動命令：uvicorn 單 worker、`--no-access-log`、`--timeout-graceful-shutdown`（如 15 秒）；**不使用 `--proxy-headers` 與 `--forwarded-allow-ips`**（代理標頭由應用層單一 `TrustedProxyMiddleware` 讀取 `HBOF_TRUSTED_PROXIES` 解析）。
- [x] T162 [P] （完成 2026-12-17：repo 根目錄 `compose.yaml`，`HBOF_ENV=development`、只綁 `127.0.0.1:8000`、`read_only`＋`/tmp` tmpfs、`cap_drop: ALL`、`no-new-privileges`；YAML 已解析驗證，本機無 Docker 未執行）建立 `compose.yaml`（本機以容器啟動單一服務，只用開發設定）
- [x] T163 （完成 2026-12-17：新增 `docker` job〔PR／push；runner 內建 Docker CLI，不新增 action；建置後驗證非 root、tools group 不可 import、`--network none`＋唯讀容器內 Python 呼叫 `/healthz`、錯誤 checksum 建置失敗〕與 `image-scan` job〔push 到 main、`v*` tag、手動；沿用 deps job 已釘選 SHA-256 的 Trivy 0.77.0 binary，報告＋HIGH／CRITICAL 閘門〕；`on.push` 新增 `tags: ["v*"]`；只重用既有已釘選 SHA 的 `actions/checkout`、`actions/cache`；YAML 已解析驗證，尚未在 GitHub 執行）在 `.github/workflows/backend-ci.yml` 加入 Docker build job（PR）與 Trivy image 掃描（main／發版關卡）
- [x] T164 （完成 2026-12-18：CI `docker` job 於第三次執行〔`fb10d53`，`backend-ci` run `50107959916`〕全部步驟通過——「docker build (uv sync --locked --no-dev --no-group tools)」、「Runs as a non-root user」、「Tools group is not importable in the runtime image」、「/healthz from inside a --network none, read-only container」、「A wrong-checksum ephemeris fails the build」；見 `verification-report.md` §4、§9。本機未安裝 Docker〔`docker: command not found`〕，本機未執行。歷程：2026-12-17 首次 CI〔PR #1，`backend-ci` run `50097898870`〕`docker` job 失敗——映像建置成功，但容器以 uid 10001 啟動時讀不到 root 擁有、mode 0600 的 `de440s.bsp`〔`EphemerisIntegrityError: ephemeris file is unreadable`〕；2026-12-18 修正〔`fetch_ephemeris.py` 設 0444、Dockerfile `COPY --chmod=0444`；見 Red／Green 紀錄「T164 首次 CI 回歸」〕，第二次〔`4da4d5c`〕與第三次 CI 的 `docker` job 皆通過）驗證容器（SPEC-011、SPEC-015，quickstart §6）：
  - 建置成功；容器以非 root 執行。
  - **依賴隔離斷言**：在 runtime image 內驗證無法 import `lunar_python` 與 `ephem`（確認 `--no-group tools` 生效）。
  - 以 `--network none` 啟動後，以 **Python** 執行 `docker exec` 從容器內呼叫 `/healthz` 回 `200`／`ok`（`python:3.14-slim` 無 `curl`；驗證執行期不需網路）。
  - 以錯誤 checksum 建置時失敗。
  - 驗證結果一併記入 `specs/001-calendar-foundation/verification-report.md`（與 `T168` 集中留存）。
- [x] T165 （完成 2026-12-17：`test_rule_version.py` 新增 11 項 snapshot 測試，共 17 項通過；每個預期值為文件字面值〔data-model §1.1–§1.3、§2.13，research R-04、R-05、R-07、R-08、R-11，lunar-override-review §3.2／§6〕：敏感區間 30、D-TIME 字串與 1972-01-01 接縫、2030／2100 年 TT−UTC＝69.184 s、捨入〔29.999999 s 捨、30.000 s 進〕與同分鐘規則、13 時辰區間、24 節氣表、5 個設定值域與預設、預設摘要代碼、覆寫表版本 `2026-12-17.0`＋4 列〔含核准人／日期〕＋內容 SHA-256 `22a90ca6…8554`〔與 lunar-override-review §3.2 全文逐位元組相同〕、當地曆表 4 時區＋雜湊 `3e6f8aa2…0ee7`〔2026-12-17 專案負責人決定加入 `ROK`，於 `1.0.0` 內更新為 5 時區＋雜湊 `59e050d3…008a`（排序清單以 `\n` 連接、UTF-8、無結尾換行之 SHA-256，舊值以同法重算相符）〕、星曆名稱／檔名／大小／SHA-256、`skyfield 1.55`、tzdb `2026f`，以及真實 service 的 `rule_manifest()` 與 snapshot 相等；未改生產碼；未發現與文件不符之處）在 T141 完成後，於純測試端 `backend/tests/unit/calendar/test_rule_version.py` 建立 **`1.0.0` 定版 golden snapshot**（SPEC-014，plan R3-14、research R-07）：鎖定規則常數（敏感區間 30、節氣捨入與同分鐘規則、時辰區間、預設設定、D-TIME 政策）、覆寫表（`lunar_authority_overrides.csv`）內容雜湊、時區清單（`local_lunar_table_regions.py`）雜湊、星曆 SHA-256、Skyfield 版本與 tzdb 版本（**不修改生產碼 `domain/rule_version.py` 寫入登記表**），確認 `T024` 通過。此後任何規則內容變更若未依 FR-030 升版並更新 snapshot 即測試失敗
- [x] T166 [P] （完成 2026-12-17：§4 指令與檔名已核對〔§7 腳本 8 支皆存在於 `backend/tests/reference/tools/`〕；§5.1–§5.6 與 §5.7 等級 C 窗口範例以 `TestClient` 逐項抽查，與實際回應一致〔`late_zi_advanced` 位於 `evidence`〕；表格補 `test_rule_version.py`、`tests/perf/test_latency.py`，更新 contract／determinism／log redaction／http security 描述；perf 指令加 `-s -rA`；§6 改寫為實際 Dockerfile 的建置參數、compose、非 root、`--network none`、錯誤 checksum 檢查與 `--no-proxy-headers`）核對 `specs/001-calendar-foundation/quickstart.md`（§4 測試檔名與 §7 tools 腳本名稱已對齊本 tasks）：實作若有改名或新增檔案則同步更新；文件中的指令與路徑都要能執行
- [x] T167 [P] （完成 2026-12-17：R-04 補遠期真太陽時以凍結 UTC 計算的實作確認〔2100 年約差 156 s〕；R-11 補時區名稱精確比對推定國別〔含 `ROK` 待決事項〕與 1970 年前 `HISTORICAL_TZ_DATA_BASIS` 判定方式；R-14 補 T159 實測值）更新 `specs/001-calendar-foundation/research.md`：記錄實作後才能確認的已知限制（遠期真太陽時以 UTC 計算、時區推定國別、1970 年前 tzdb 的可靠度；`Asia/Tokyo` 決議已記於 R-11，不需重複）與 T159 的延遲實測值（R-14）
- [x] T168 （完成 2026-12-17：見 `verification-report.md`；ruff format／ruff check／pyright／全套 pytest／`-m perf`／各層子集皆實際執行通過；Gitleaks、Trivy 與 Docker 本機未安裝，未執行，標示待 CI〔CI 尚未在 GitHub 執行過〕）在本機執行完整關卡，將實際執行輸出與 `T164` 容器驗證結果統一寫入 **`specs/001-calendar-foundation/verification-report.md`**（SPEC-015，plan R3-15；不得捏造）：`ruff format --check`、`ruff check`、`pyright`、`pytest`（unit／reference／contract／integration）、`pytest -m perf`、Gitleaks、依賴漏洞掃描（Trivy fs 或 pip-audit）

---

## Phase 9: 合併前獨立審查關卡

**Purpose**：憲法「開發流程與品質關卡」第 3 點 (b)，以及 CI 合併關卡

- [x] T169 （完成 2026-12-17：`reviews/20261217-code-claude.md`，審查 commit `53a6f44`；結論 PASS WITH WARNINGS，P0 0、P1 0、P2 1、P3 2；全套 3103 passed）以獨立 agent 執行 `sdd-review`（`code` 角色）：審查實作與 spec、plan、contracts、tasks 的符合性、架構邊界、TDD 紀錄與 Red／Green 紀錄
- [x] T170 [P] （完成 2026-12-17：`reviews/20261217-qa-claude.md`，審查 commit `53a6f44`；結論 PASS WITH WARNINGS，P0 0、P1 0、P2 0、P3 9、待確認 1〔QA-001：CI 安全掃描未執行〕）以**另一個**獨立 agent 執行 `sdd-review`（`qa` 角色）：QA 與資安測試，包括限流、CORS／Origin、日誌遮蔽、輸入驗證、錯誤回應不含個資、依賴與容器掃描結果
- [x] T171 （完成 2026-12-17：`reviews/20261217-coordinator-claude.md`；裁決 **APPROVED WITH WARNINGS**，P0 0、P1 0、P2 2〔R-001、R-003〕、P3 10、待確認 1〔R-002〕；R-001 與 R-002 為合併阻擋項〔§4.5〕；此裁決不代表可以合併，T172 須先處理下列合併前補正）以獨立 agent 執行 `sdd-review`（`coordinator` 角色），整合 T169、T170 的報告並裁決
- [x] T172 🔒 （**合併核准：Approved 2026-12-18 — 專案負責人**〔於對話中核准，AI 依負責人指示代填核准紀錄〕：CI 全綠〔第三次執行 `fb10d53`：`backend-ci` run `50107959916`、`codeql` run `50107959880`；PR merge ref 上 CodeQL 開啟中告警 0〕、P0／P1 無未處理項、依賴掃描無逾期 Critical／High〔`image-scan` 合併後追蹤〕、T140 覆寫核准紀錄完整；同日四項決議見 plan「合併核准決議（2026-12-18，專案負責人核准）」M8–M11。**PR #1 合併到 `main` 由專案負責人執行，記錄時尚未合併；已於 2026-12-18 合併（`4362e15`）**）專案負責人確認：P0／P1 全部處理完畢、CI 全綠（含 CodeQL、Gitleaks、依賴掃描）、沒有逾期未修補的 Critical（7 日）／High（30 日）依賴漏洞（plan「依賴漏洞修補政策」，D3）、T140 覆寫核准紀錄完整，並記錄「合併核准：Approved YYYY-MM-DD」後才可合併到 `main`
  - **合併前補正**（專案負責人 2026-12-17 依 T171 裁決決定；plan「合併前審查決議（2026-12-17，專案負責人核准）」M1–M7；第 1–5 項已提交於 `203c2df`）：
    1. R-001 → 方案 (A)（已完成，只改文件）：spec 新增 Clarifications Session 2026-12-17，FR-022 明列「立春前後判定跨 UTC+8 元旦」例外，FR-030 明列「首次發布前」例外（實例 `ROK`）；plan M1–M3、M7；research R-07、R-08（「該年立春」）、R-11。
    2. R-003（已完成）：已知路徑加末尾斜線回 404 `API_NOT_FOUND`（`create_app()` 加 `redirect_slashes=False`）；回歸測試 `tests/contract/test_error_code_matrix.py::test_trailing_slash_paths_return_api_not_found` 與 `tests/integration/test_log_redaction.py::test_trailing_slash_404_logs_unmatched_route_and_no_values` 先 Red 後 Green（見 Red／Green 紀錄）；整份 OpenAPI 相等測試仍通過。
    3. R-008 政策（已完成）：`.github/workflows/backend-ci.yml` 的 `deps`、`image-scan` 閘門步驟加 `--ignore-unfixed`，報告步驟維持列出全部發現；政策寫入 plan「依賴漏洞修補政策」、research R-16、quickstart §6。YAML 已以解析器驗證；`deps` job 於 PR #1 CI 通過，`image-scan` 只在 push 到 `main`／`v*` tag 與手動觸發時執行，合併後追蹤（已完成 2026-12-18，見第 9 項）。base image digest 釘選仍待處理（R-008 其餘部分，合併後追蹤）。
    4. R-011（已完成）：`backend/pyproject.toml` 的 `TID251` banned-api 加入 `hbof.calendar.application`、`hbof.calendar.data`；`tests/unit/test_architecture_boundaries.py` 新增 `hbof.calendar` 以外模組只匯入公開介面（`hbof.calendar.api` 只限 `hbof.main`）與 lint 設定一致性的檢查；`uv lock --check --offline` 通過。
    5. R-012（已完成）：`verification-report.md` 更新為目前狀態；本檔 T140、T142、Red／Green 紀錄中 T139 的過時敘述已更正，空白樣板列已移除，T169–T171 已勾選。
    6. **R-002（已完成 2026-12-18）**：PR #1 觸發 CI。首次執行（2026-12-17 UTC；`backend-ci` run `50097898870`、`codeql` run `50097899324`）`docker` 失敗、CodeQL 1 筆 high、Gitleaks 1 筆誤報；第二次（`4da4d5c`）`docker` 通過，Gitleaks 2 筆自身造成的誤報、CodeQL 仍 1 筆 high（來源為測試變數名稱）；第三次（`fb10d53`；`backend-ci` run `50107959916`、`codeql` run `50107959880`）lint、type、test、perf、deps、secrets、docker、CodeQL 全部通過，`image-scan` 依設計於 PR 略過（合併後追蹤）。實際結果記於 `verification-report.md` §4、§5、§9。原訂「首次 CI 若有 Gitleaks 命中（P0）或映像建置失敗（P1），T171 裁決改判 REJECTED（T171 §6 第 10 項）」：專案負責人 2026-12-18 裁定視為**已清除**（Gitleaks 命中皆為已查證誤報，以只涵蓋指紋的 `.gitleaksignore` 處理；`docker` 失敗已以回歸測試修正並經 CI 驗證），不需再次審查，T171 裁決維持 APPROVED WITH WARNINGS（plan M9）。
    7. **T164（已完成 2026-12-18）**：首次 CI（2026-12-17）`docker` job 因星曆檔權限失敗，2026-12-18 修正；第三次 CI（`fb10d53`，run `50107959916`）`docker` job 全部步驟通過，已勾選（`verification-report.md` §9）。
    8. 其餘 T171 §6 人工確認事項於 T172 一併提請專案負責人決定：2026-12-18 核准 FR-030 例外不構成憲法原則 III 偏離（plan M8）、憲法 Sync Impact Report PATCH 2.0.0 → 2.0.1（plan M10）、無逾期 Critical／High 依賴漏洞（plan M11）。T171 §6 其餘非阻擋事項——第 5 項（R-006、R-007、R-013 是否列入正式上線關卡）、第 7 項（審查者多樣性）、第 8 項（Red 紀錄可稽核性）、第 9 項（審查設定檔）——未列入 2026-12-18 的核准決議，仍待專案負責人另行決定；R-004～R-007、R-009、R-010、R-013 依 T171 §4.6 於合併後追蹤。
    9. **`image-scan` 合併後追蹤（已完成 2026-12-18）**：PR #1 合併後第一次推送到 `main`（`4362e15`，`backend-ci` run `50285535477`）`image-scan` 閘門**失敗**，3 筆已有修補的 HIGH：`passwd`／`login.defs` 1:4.17.4-2（CVE-2026-150246，修補 1:4.17.5-0+deb13u1；base image `python:3.14-slim` 尚未納入 Debian 安全更新）與 `setuptools` 70.3.0（CVE-2025-47273，修補 78.1.1；來源為 base image 系統 pip 隨附的 SBOM `/usr/local/lib/python3.14/site-packages/pip/_vendor/bom.cdx.json`，不在 `uv.lock`）。修正（分支 `001-postmerge-image-scan`，提交於 `20322ff`，PR #2）：`backend/Dockerfile` runtime 階段以 root 執行 `apt-get upgrade`（清除 `/var/lib/apt/lists/*`）並 `pip uninstall` 系統 pip；另附帶修正新版 BuildKit（Docker 29.8.0）下 `COPY --chmod` 使 `/opt/hbof` 變成 0444 的問題。回歸測試見 Red／Green 紀錄「image-scan 合併後回歸」；本機 WSL2 Docker 驗證見 `verification-report.md` §10。分支手動觸發 `backend-ci` run `50288472050`（`20322ff`）全部 job 通過（含 `image-scan`）；PR #2 的 CodeQL `py/redos`（新測試的 regex）已改為 `shlex` token 比對（見 `verification-report.md` §10）。修正提交於 `a3b533e`，PR #2 的 CI（`backend-ci` run `50290281340`、`codeql` run `50290281332`，CodeQL 開啟中告警 0）通過。PR #2 合併到 `main`（`dae79f5`）後 `backend-ci` run `50290814650` 全部 job 通過（含 `image-scan`），`codeql` run `50290814751` 通過；M11 的 `image-scan` 部分據此完成。

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Phase 0（T001–T002 🔒；2026-12-15 核准定案、2026-12-16 核准第 3 輪審查 R3-01～R3-15）
  → Phase 1 Setup（T003、T004、T006–T008 → T005 → T012 → T009–T011 → T010a；T013–T020）
    → Phase 2 Foundational
        2A（T021–T031） ─┐
        2B（T032–T039） ─┼→ 2D（T053–T059，需要 2A、2B）
        2C（T040–T042 → T043–T048、T049a〔皆依賴 T041〕→ T049b、T050–T052；可與 2A、2B 平行；T055 需要 T047；T049／T049c 已移除）
        2E（T060–T080，含 T063a、T074a，只需要 Phase 1）
        2F（T081–T087，含 T082a、T082b；需要 2A、2B、2D、2E）
      → US1（T088–T102，含 T094a、T095a）
        → US2（T103–T114，含 T108a）
          → US3（T115–T128，含 T121a）
            → US4（T130–T142，含 T133a；T129 已移除；T140 🔒 阻擋 T141、T142、T165 及 T155／T159 最終執行）
            → US5（T143–T154，含 T149a；需要 US2，flags 需要 US3；獨立任務可與 US4 平行，共用檔 T136/T153、T133a/T149a 須序列化）
              → Phase 8 Polish（T155–T168；T155／T159 最終執行與 T165 需要 T141；T156 需要 T133a 與 T149a）
                → Phase 9 合併前審查（T169–T172 🔒）
```

- **US1**：只依賴 Foundational。
- **US2**：依賴 US1（節區間、立春）與 2D（有效農曆日期、正月初一）。
- **US3**：依賴 US2（四柱、晚子時）與 2D（農曆輸入）。
- **US4**：依賴 2D 與 US3 的 `flags.py`；全範圍驗證與覆寫治理是 US4 獨有的工作。
- **US5**：依賴 US2（時辰與日柱）、US3（旗標框架）；獨立的領域／參考／契約任務可與 US4 平行，但**修改同一檔案的任務須序列化**：`service.py`（`T136` 與 `T153`）、`test_log_redaction.py`（`T133a` 與 `T149a`）（SPEC-009，plan R3-09）。
- **契約測試**（T082b、T094、T108、T121、T133、T149、T158）：另外依賴 `T011` 的工具。
- **素材基準案例**：T106、T120 的預期值取自 T049a 的 fixture，且 T049b 必須通過（未觸發停止規則）。
- **跨切面骨架與共用測試檔序列化**（SPEC-009）：T155、T156、T158 分別補齊 T095a、T082a、T082b 的骨架。日誌遮蔽測試（`test_log_redaction.py`，T082a）由 T094a → T108a → T121a → T133a → T149a → T156 依序編輯同一檔案，**不可**平行修改。`T155` 與 `T159` 之最終驗證與 `T165` 均依賴 `T141`（覆寫表套用定版）完成後執行。
- **research.md 寫回**（SPEC-006、SPEC-009，plan R6／R3-09）：[P] 任務不直接編輯 `research.md`。Phase 1 由 `T010a`（依賴 `T006`–`T010`）唯一收斂寫回，另由非 `[P]` 的 `T013` 寫回 R-05；2C 的 `T049c` 已移除，只剩非 `[P]` 的 `T049b`、`T052`；其餘寫回 `research.md` 的任務（`T038`、`T102`、`T143`）皆非 `[P]`，`T167` 在 Phase 8 沒有其他任務同時編輯 `research.md`。2B 與 2C 平行進行時，`T038`（R-03）與 `T049b`、`T052`（R-13）仍 `MUST` 依序編輯與提交，不得同時修改 `research.md`。
- **PyEphem 全範圍交叉與 SC-005 單次全範圍遍歷**（SPEC-003、SPEC-014，plan R1／R3-14）：`T051` 的寿星 vs PyEphem 比對需要 `T043`、`T044` 兩份列集合相同的 fixture；`T092`（US1 抽樣年份）與 `T107`（US2 1900–2100 全部 2,412 節唯一全範圍單次遍歷）均依賴 `T052` 未觸發停止規則。

### Within Each Phase

- 測試先寫 → 介面樁＋Red 確認 → 實作 → Green 確認 → 重構。
- 純領域與 adapter 先於 service；service 先於 API router。
- 參考 fixture 先於使用它的測試（2C → US1／2D／US4；T143–T144 → US5）。
- `MUST NOT` 為了變綠而修改預期值、刪除測試、加 `# noqa`／`# type: ignore`、加 `xfail`／`skip`，或關閉 lint、型別檢查與安全掃描。

### 人工核准檢查點（🔒）與停止規則（⛔）

| 任務 | 類型 | 阻擋範圍 |
|---|---|---|
| T002 | 🔒 設計定案核准（2026-12-15 定案；2026-12-16 核准第 3 輪審查 R3-01～R3-15 修訂） | Phase 1 之後全部 |
| T008 | ⛔ tools 套件無法在目標 Python（Windows／Linux）安裝 | 2C 相關 fixture |
| T013 | ⛔ DE440s checksum 不一致 | T014 之後的星曆相關工作 |
| T049b | ⛔ 素材四柱基準案例與獨立來源（寿星）不一致（§19 案例 4 已於 2026-12-15 實作前更正為丙午，不再預期觸發） | T106、T120 與相關素材的修正（先查證並修正素材） |
| T052 | ⛔ 參考來源間相差超過 1 分鐘（USNO 涵蓋 1900–2026；寿星 vs PyEphem 涵蓋 1900–2100 全部「節」，SPEC-003／R3-12）或月首不一致 | 使用該 fixture 的測試 |
| T102／T114 | ⛔ SC-001（T102）或 SC-005 1900–2100 全範圍 2,412 節（T114）超過 1 分鐘，或非模糊參考時刻的系統交接分鐘 ≠ 參考分鐘（R-08 捨入模糊政策〔寿星秒數 ≤ 5 秒〕除外；不得自行擴大門檻） | US1／US2 驗收 |
| T138 | ⛔ 出現 OD-03／OD-04 範圍以外的農曆差異 | US4 驗收 |
| T140 | 🔒 覆寫表逐列核准 | T141、T142、T155（最終執行）、T159（最終執行）、T165 |
| T172 | 🔒 合併核准 | 合併到 `main` |

### Parallel Opportunities

- Phase 1（SPEC-009）：`T003` 後 `T004`、`T006`–`T008` 可平行（只讀探查，不改 `pyproject.toml` 與 `research.md`）→ `T005`（一次寫入 `pyproject.toml`）→ `T012`（跨平台 `uv.lock` 與 `uv sync`）→ `T009`、`T010`、`T011` 可平行（若需 `pip-audit` 僅由 `T009` 單獨更新 `pyproject.toml`／`uv.lock`）→ `T010a`（非 `[P]`，唯一收斂寫回 `research.md`）；`T015`／`T017` 可平行。
- Phase 2（SPEC-009）：2C 先執行 `T040`、`T041`、`T042`（可與 2A、2B 平行）；**`T041` 完成後**再平行執行 `T043`–`T048`、`T049a`；接著 `T049b`（在 `T049a` 之後）與 `T050`–`T052`（`T049`、`T049c` 已移除）。2A 的測試 `T021`–`T025` 可平行；2E 的測試 `T060`–`T069`（含 `T063a`）與實作 `T071`–`T079`（含 `T074a`）各自可平行。
- 各故事內，所有標 `[P]` 且修改不同檔案的測試可同時撰寫。
- US4 與 US5（SPEC-009）：在 US3 完成後，兩者修改不同檔案的領域／參考／契約任務可平行；US4 等待 `T140` 核准期間，US5 與 Polish 中不依賴 `T141` 的 `T157`、`T161`、`T162` 可先行。惟修改同一檔案的任務必須序列化：`service.py`（`T136` 與 `T153`）、`test_log_redaction.py`（`T133a` → `T149a` → `T156`）；且 `T155`、`T159` 的最終執行與 `T165` 皆須等待 `T141` 完成。

---

## Parallel Example: User Story 1

```text
# 同時撰寫 US1 測試（不同檔案）：
T088 tests/unit/calendar/test_timezone_resolver.py
T089 tests/unit/calendar/test_solar_terms_domain.py
T090 tests/unit/calendar/test_input_validation.py
T091 tests/reference/test_solar_terms_reference.py
T092 tests/reference/test_boundaries_jie_reference.py
T093 tests/reference/test_material_tz_cases.py
T094 tests/contract/test_contract_solar_terms.py ＋ test_contract_birth_moment_basic.py
T094a tests/integration/test_log_redaction.py（US1 的 CAL_* 錯誤路徑）
T095 tests/integration/test_http_service_parity.py
T095a tests/integration/test_determinism.py（骨架）
# T096 確認 Red 後，可平行實作：
T098 domain/solar_terms.py   ∥   T100 api/schemas.py
```

## Parallel Example: User Story 2

```text
T103 test_sexagenary.py ∥ T104 test_shichen.py ∥ T105 test_pillars.py ∥ T106 test_material_bazi_cases.py ∥ T107 test_boundaries_pillars_reference.py ∥ T108 test_contract_birth_moment_pillars.py ∥ T108a test_log_redaction.py（US2 錯誤路徑）
# T109 Red 後：
T110 domain/sexagenary.py ∥ T111 domain/shichen.py
```

## Parallel Example: User Story 3

```text
T115 test_data_quality.py ∥ T116 test_candidates.py ∥ T117 test_flags.py ∥ T118 test_limitations.py ∥ T119 test_lunar_input_path.py ∥ T120 test_material_partial_cases.py ∥ T121 test_contract_birth_moment_partial.py ∥ T121a test_log_redaction.py（US3 錯誤路徑）
# T122 Red 後：
T123 domain/data_quality.py ∥ T124 data/local_lunar_table_regions.py
```

## Parallel Example: User Story 4

```text
T130 test_lunar_daily_reference.py ∥ T131 test_material_lunar_cases.py ∥ T132 test_lunar_conversion_service.py ∥ T133 test_contract_lunar.py ∥ T133a test_log_redaction.py（US4 錯誤路徑；與 US5 T149a 序列化） ∥ T134 parity 擴充
# 等待 T140 🔒 期間，可平行進行 US5（T143 之後），惟共編 service.py（T136／T153）與 test_log_redaction.py（T133a／T149a）須序列化
```

## Parallel Example: User Story 5

```text
T145 test_true_solar_time.py ∥ T146 test_equation_of_time.py ∥ T147 test_equation_of_time_reference.py ∥ T148 test_material_tst_cases.py ∥ T149 test_contract_birth_moment_tst.py ∥ T149a test_log_redaction.py（US5 錯誤路徑）
# T150 Red 後：
T151 astronomy/equation_of_time.py ∥ T152 domain/true_solar_time.py
```

---

## Implementation Strategy

### MVP First（User Story 1）

1. Phase 0 設計審查核准（T002）。
2. Phase 1 Setup：環境驗證結果寫回 research.md。
3. Phase 2 Foundational：先跑 2C 的跨來源一致性檢查（T052），確認參考基準可信。
4. Phase 3 US1：Red → Green → Refactor。
5. **STOP and VALIDATE**：SC-001 與抽樣年份節氣邊界通過，US1 驗收情境全部通過（SC-005 全範圍 2,412 節於 US2 `T107` 單次遍歷驗證）。

### Incremental Delivery

1. US2（四柱）→ 八字模組（`002`）即可開始依賴曆法層。
2. US3（部分結果與旗標）→ 不完整資料的處理到位。
3. US4（全範圍農曆＋覆寫治理）與 US5（真太陽時）的獨立任務可平行（共用檔 `service.py` 與 `test_log_redaction.py` 須序列化）；US4 的覆寫核准（T140）不阻擋 US5 獨立任務。
4. Phase 8 跨切面驗證（`T155`／`T159` 最終執行與 `T165` 等 `T141`）與容器 → Phase 9 合併前審查。

---

## 需求追溯表（FR／SC → 任務）

| 需求 | 測試任務 | 實作任務 |
|---|---|---|
| FR-001 公曆＋IANA → 絕對時刻；缺時區／空字串拒絕（SPEC-010） | T088、T090、T094 | T097、T099 |
| FR-002 歷史時區（1937–45 UTC+9、DST 年份、負 DST 視為標準時間，R3-06） | T088、T093 | T097 |
| FR-003 當地標準時刻（負 DST 規則 R3-06；等級 B／C／D 窗口逐一換成標準時刻判定，SPEC-R2-001） | T088、T093、T115 | T097、T099、T123、T126 |
| FR-004 不存在／重複時刻與 occurrence（候選只含偏移；觸發條件只適用等級 A，窗口集合為空時同碼；不適用的 occurrence 忽略、非法值回 `CAL_INVALID_DATETIME`，SPEC-R2-002、SPEC-R2-004） | T088、T090、T094、T115、T158 | T097、T100、T126 |
| FR-005 農曆輸入同一路徑（民用日期語意） | T119、T121 | T126、T127 |
| FR-006 天文節氣到分鐘 | T034、T089、T091 | T038、T098 |
| FR-007 節／中氣、節區間（左閉右開） | T089、T092、T107 | T098、T099 |
| FR-008 立春前後、年月界同步 | T089、T092、T107 | T098 |
| FR-009 節氣比較只用絕對時刻 | T089、T093、T145 | T099、T153 |
| FR-010 公農曆換算；有效日期查表 | T053–T055、T105、T130、T132 | T057、T058、T112、T136 |
| FR-011 正月初一、閏月、月大小；置閏規則；覆寫表治理 | T053、T054、T131、T132 | T057、T058、T136、T140、T141 |
| FR-012 不存在的農曆日期與分階段優先序（SPEC-010） | T054、T090、T119、T131、T132 | T058、T136 |
| FR-013 全範圍逐日權威核對 | T047、T048、T051、T130 | T138–T141 |
| FR-014 曆表基準具名；只支援東八區；當地曆表旗標 | T023、T117、T132 | T029、T124、T136 |
| FR-015 兩種年界年干支並列 | T105、T106 | T112 |
| FR-016 月支與五虎遁 | T103、T105 | T110 |
| FR-017 日柱錨點 | T103、T106 | T110 |
| FR-018 時辰區間、五鼠遁 | T104 | T111 |
| FR-019 晚子時設定與時干依據；原與有效日期 | T105、T106 | T111、T112 |
| FR-020 不計算藏干等欄位 | T105 | T027（模型不含這些欄位） |
| FR-021 資料品質等級（含農曆只知年份 → E） | T115、T121 | T123、T127 |
| FR-022 部分結果、候選（非立春節保留唯一年柱，R3-07）、子時未指明、B/C/D 不校正；窗口遇 DST 切換（實際時刻集合，SPEC-002）；DST 期間以標準時刻判定日期、`DATE_AMBIGUOUS_UNDER_DST`、`LATE_ZI_ADVANCE_POSSIBLE` 觸發條件（SPEC-R2-001）；窗口對外表示的已知限制（SPEC-R2-003） | T115、T116、T118、T120、T121 | T123、T126 |
| FR-023 邊界敏感旗標（反事實重算邊界與隔離規則，R3-03；等級 B／C／D 窗口適用方式，SPEC-010；規則直接寫在 FR-023，SPEC-R2-004；DST 期間等級 B 子時與 `LEAP_MONTH`，SPEC-R2-001） | T117、T120、T148 | T125、T153 |
| FR-024 真太陽時與明細；缺經度；`off` 帶經度欄位規範（R3-10） | T145、T148 | T152、T153 |
| FR-025 24 小時最短同餘差公式（含國際換日線，R3-05） | T145 | T152 |
| FR-026 校正後時刻定日期與時辰；不影響節氣 | T145、T148 | T153 |
| FR-027 具名設定、預設、規則版本、摘要代碼 | T023、T105 | T029、T112 |
| FR-028 可核對的中間值（精簡 5 欄 `Evidence` 與 DST 可空性，R3-02／R3-14；窗口起訖界與起點偏移，SPEC-R2-003） | T093、T105、T115、T121、T145 | T027、T099、T112、T123、T153 |
| FR-029 確定性（含多執行緒並行一致性，R3-11） | T024、T095a、T155 | T084（純函式快取＋`threading.Lock`） |
| FR-030 規則變更升版＋純測試端 golden snapshot 回歸測試（R3-14） | T024、T165 | T030 |
| FR-031 一致錯誤碼、錯誤時無部分結果；請求只檢查型別（含 `occurrence`，SPEC-R2-002；邊界優先序，R3-10） | T022、T061、T082b、T090、T094、T108、T115、T132、T158 | T028、T072、T100、T136 |
| FR-032 無狀態、日誌與錯誤不含個資；不回顯未知欄位名稱；404 記 `"<unmatched>"`（R3-04） | T022、T023、T061、T062、T068、T081、T082a、T094a、T108a、T121a、T133a、T149a、T156 | T028、T072、T073、T079、T084 |
| FR-033 程式內介面、單一實作（補全公開匯出與 `gregorian_to_lunar` 簽章，R3-08） | T081、T082、T132 | T084、T085、T136 |
| FR-034 公開唯讀端點呼叫同一實作（同步 `def` 路由，R3-11） | T095、T134 | T101、T137 |
| FR-035 限流、單一反代理層、CORS／Origin（含 `Origin: null`）、依路徑前綴請求大小上限、分級 `Cache-Control`、後端驗證、TLS（R3-04、R3-13、R3-15） | T060、T063、T063a、T064–T067、T069、T157 | T071、T074、T074a、T075–T078、T086、T161 |
| FR-036 契約與整合測試涵蓋每個錯誤碼（Pydantic v2 原生契約正規化，R3-01） | T011、T082b、T094、T108、T121、T133、T149、T158 | — |
| SC-001 節氣 ±1 分鐘（23 年 × 24；USNO 1900–2026 官方抽樣＋CWA 2026–2028 必過，R3-12） | T091（fixture：T043–T046、T051） | T038、T098 |
| SC-002 農曆逐日 100% | T130（fixture：T046–T048、T051） | T057、T058、T138–T141 |
| SC-003 §19 案例 1–6（案例 4 依 2026-12-15 更正後的素材 v2.1.1 為丙午）；§8.1–§8.5、§8.7 | T106、T093、T120、T131（獨立交叉核對：T049a、T049b） | T110–T112 |
| SC-004 1,000 次重跑一致與多執行緒並行一致（R3-11） | T095a、T155 | — |
| SC-005 1900–2100 全部 2,412「節」與時辰交界 ±1 分鐘（捨入模糊政策 TD-6；T092 測抽樣年份、T107 單次全範圍遍歷，R3-14） | T092、T104、T107（全範圍 fixture 與模糊欄位：T043；全範圍 PyEphem 交叉：T044、T051、T052；工具獨立性：T040） | T098、T111 |
| SC-006 §11.1–§11.4 範圍內案例 | T092、T104、T106、T093、T131（範圍外項目見下方說明） | — |
| SC-007 Edge Case 錯誤碼且無部分結果 | T082b、T090、T132、T158 | — |
| SC-008 日誌與錯誤回應不含個資 | T062、T068、T082a、T094a、T108a、T121a、T133a、T149a、T156 | T073、T079 |
| SC-009 p95 < 1 秒（NumPy 向量化求根＋年度快取鎖，R-14、R3-11） | T159 | T038、T084 |
| SC-010 parity、限流、反代理防偽、CORS／Origin 順序 | T063、T063a、T064、T069、T095、T134、T157 | T074、T074a、T075、T086、T101、T137 |

**SC-006 範圍說明**：§11.1 全部；§11.2 的閏月十五／十六（只驗證原始農曆日期與閏月標記，紫微出生月分界屬紫微模組）、大小月月底、近午夜朔；§11.3 前兩項；§11.4 全部。§11.2 越南／韓國當地曆表只驗證 `LOCAL_LUNAR_TABLE_MAY_DIFFER` 旗標（當地曆表不實作）。§11.3 的印度曆與緬甸、§11.5 全部屬非範圍體系，不建立測試。

### Edge Cases → 任務

| Edge Case | 任務 |
|---|---|
| DST 不存在／重複的時刻（等級 A） | T088、T094、T158 |
| DST 切換或偏移變更落在等級 B／C／D 窗口內（1979-07-01、1979-09-30；集合為空時 `CAL_NONEXISTENT_LOCAL_TIME`；1945-09-21 偏移變更與 `America/St_Johns` 2010-11-06／07 不連續集合，SPEC-R2-003） | T115、T117、T118、T120 |
| 台灣 1937-10～1945-09 UTC+9；1946–1961、1974、1975、1979 DST | T088、T093 |
| 負夏令時間時區（如 `Europe/Dublin` 冬季視為標準時間，R3-06） | T088、T115、T117 |
| 南半球夏令時間跨春節與立春（如 `Australia/Sydney` 2024-02-10，`Evidence` 可空性，R3-02／R3-06） | T115、T120、T121 |
| DST 使日期改變（鐘錶 00:30 → 前一日 23:30；等級 B／C／D 窗口換成標準時刻後跨兩個民用日，SPEC-R2-001） | T088、T115、T116、T117、T118、T120、T121 |
| 非立春「節」交接日頂層保留唯一年柱（如 `2024-03-05` 驚蟄，R3-07） | T116 |
| 反事實重算撞到年份／DST 邊界與雙邊界隔離（R3-03） | T117 |
| 節氣交接與出生時刻同一分鐘（左閉右開＋旗標）；時辰整點 | T089、T092、T104、T107、T117 |
| 農曆年有兩個立春或沒有立春 | T106 |
| 閏年 2 月 29 日（含 1900、2100 非閏年） | T090、T093、T106、T130 |
| 跨午夜真太陽時（進一日／不進日）與國際換日線周邊真太陽時（`Pacific/Apia`，R3-05） | T145 |
| 除夕晚子時進一日 | T106 |
| 跨時區出生 | T093 |
| 超出支援年份與範圍邊界（含公曆 `year = 0`／`10000` 與農曆分階段優先序，R3-10） | T090、T106、T119、T132 |
| 缺時區／空字串時區、非法時區、缺／雙日期物件、非法日期、嚴格 `YYYY-MM-DD`、`bool` 防呆、經度超出範圍／`NaN`、未知流派設定（R3-10） | T090、T023、T132、T148、T158 |
| 等級 E、F（公曆與農曆輸入） | T115、T121 |
| 資料品質等級 A–D、B/C/D＋真太陽時 | T115、T118、T148 |

---

## Red／Green 紀錄（實作時填寫；不得捏造）

| Red 任務 | 執行日期 | 失敗數／總數 | 失敗原因摘要（須為 NotImplementedError 或斷言） | Green 任務 | 執行日期 | 結果 |
|---|---|---|---|---|---|---|
| T016（執行 T015） | 2026-12-16 | 14／14 | 14 個測試都因樁 `main()` 拋 `NotImplementedError`（`scripts/fetch_ephemeris.py:40`）而失敗；沒有 ImportError、SyntaxError 或 fixture 缺失 | T016 | 2026-12-16 | Green：`pytest tests/unit/scripts/test_fetch_ephemeris.py` 14 passed |
| T018（執行 T017） | 2026-12-16 | 6／7 | 6 個測試因樁 guard 拋 `NotImplementedError`（`tests/conftest.py`）而失敗；1 個通過（`test_blocked_error_is_not_an_oserror` 只檢查樁已宣告的例外類別階層） | T018 | 2026-12-16 | Green：`pytest tests/unit/test_network_isolation.py` 7 passed；全套 `pytest` 31 passed |
| T026（執行 T021–T025） | 2026-12-16 | 180／246 | 180 個失敗全為樁拋 `NotImplementedError`（`GanZhi`／輸入模型 `__post_init__`、`SolarTermCode`／`ShichenCode` 屬性、`CalendarError.__init__`、`resolve_rule_settings`、`version_summary_code`、`build_rule_manifest`）；沒有 ImportError、SyntaxError 或 fixture 缺失。66 個通過：只檢查樁已宣告的型別與常數（列舉成員與 openapi 一致、`RuleManifest` 欄位、`CALENDAR_RULE_VERSION`、`DEFAULT_RULE_SETTINGS`），以及 T025 架構守門測試（AST 掃描器自我檢查與純度掃描，不依賴實作） | T031 | 2026-12-16 | Green：`pytest tests/unit/calendar/test_codes.py test_errors.py test_settings.py test_rule_version.py tests/unit/test_architecture_boundaries.py` 246 passed；`ruff check`／`ruff format --check` 通過；`pyright src/hbof/calendar/domain`（strict）0 errors |
| T035（執行 T032–T034） | 2026-12-16 | 107／108 | 27 failed＋80 個 setup error，訊息全為 `E NotImplementedError`：失敗者直接呼叫樁（`read_manifest`、`load_ephemeris`、`wrap180`、`find_crossings`、`solar_term_roots`、`elongation`、`new_moon_roots`）；setup error 為 fixture 呼叫樁 `load_timescale`（`civil` fixture）與 `load_ephemeris_from_env`（`ephemeris` fixture），星曆檔存在、非 fixture 缺失；沒有 ImportError 或 SyntaxError。1 個通過：`test_solar_term_longitudes_run_from_xiaohan_to_dongzhi` 只檢查樁已宣告的常數 `SOLAR_TERM_LONGITUDES` | T039 | 2026-12-16 | Green：`uv run --no-sync pytest tests/unit/calendar/astronomy` 108 passed（1.17 s）；`ruff check`／`ruff format --check` 通過；`pyright src/hbof/calendar/astronomy`（strict）0 errors；`tests/unit/test_architecture_boundaries.py` 39 passed |
| T056（執行 T053–T055） | 2026-12-16 | 113／113 | `test_lunar_builder.py` 21 failed、`test_lunar_calendar.py` 34 failed＋44 errors、`test_lunar_core_spot.py` 14 errors，訊息全為 `E NotImplementedError`：失敗者直接呼叫樁（`utc8_civil_date`、`PrincipalTermInstant.__post_init__`、`build_lunar_months`、`parse_lunar_overrides`、`LunarCalendar.__init__`、`read_lunar_overrides_text`）；setup error 為 fixture 建 `LunarCalendar` 或建 `PrincipalTermInstant` 時呼叫樁（T055 的星曆檔存在且已載入、天文事件已求得；Red 當時 `.NET` fixture 尚未產生，但比對前即因樁失敗，非 fixture 缺失）；沒有 ImportError 或 SyntaxError | T059 | 2026-12-16 | Green：`uv run --no-sync pytest tests/unit/calendar/test_lunar_builder.py tests/unit/calendar/test_lunar_calendar.py tests/reference/test_lunar_core_spot.py` 113 passed（25.6 s，其中真實星曆建 1898–2101 月表 25.1 s）；`.NET` fixture（T047）已存在並納入比對；`ruff check`／`ruff format --check` 通過；`pyright`（strict）0 errors；`tests/unit/test_architecture_boundaries.py` 41 passed |
| T070 | 2026-12-16 | 236／242 | `pytest tests/unit/shared`：206 failed＋30 errors（errors 為 fixture 建 app 時呼叫樁 `install_exception_handlers`／middleware 而拋出），全部原因為樁拋 `NotImplementedError`；6 passed 為只檢查樁已宣告常數與型別者（`ErrorCode` 對契約 enum、錯誤模型對契約 schema、`ErrorDetails` 白名單、日誌白名單欄位、HSTS 常數、公開快取路由常數）；沒有 ImportError、SyntaxError 或 fixture 缺失。T069 依 T070 於 T083 確認 | T080 | 2026-12-16 | Green：`pytest tests/unit/shared` 242 passed；`pyright src/hbof/shared` 0 errors；`ruff check`／`ruff format --check`（2E 檔案）通過 |
| T083（執行 T069、T081、T082、T082a、T082b） | 2026-12-16 | 72／76 | 62 failed＋10 個 setup error。68 個為 `NotImplementedError`：`create_app` 樁（T069 21 項、T082a 6 項、T082b 8 項）、`CalendarTables`／`CalendarService`／`build_calendar_service`／`EphemerisEventsProvider` 樁（T081 23 項），setup error 為 `calendar_service`／`real_tables` fixture 呼叫樁（星曆檔存在，非 fixture 缺失）。4 個為斷言失敗：T082 3 項（樁 `__init__.py` 只匯出 6 名，與 §1 的 41 名不符），T081 `test_tzdb_version_ignores_os_zoneinfo` 1 項（子行程內 `build_calendar_service` 樁拋 `NotImplementedError`，回報為斷言）。4 個通過：只檢查契約清單解析、樁已匯出名稱可解析、`import hbof.calendar` 不載入 fastapi、矩陣涵蓋全部 `API_*` 碼。沒有 ImportError、SyntaxError 或 fixture 缺失 | T087 | 2026-12-16 | Green：同一組 76 passed；`uv run --no-sync pytest tests/unit tests/integration/test_app_factory.py tests/integration/test_log_redaction.py tests/contract/test_error_code_matrix.py tests/reference/test_lunar_core_spot.py` 810 passed（31.6 s）；全套 `pytest -q -p no:cacheprovider` 966 passed（32.0 s，7 個為既有 T049b `NotCoveredReport` 警告）；`ruff check`／`ruff format --check` 通過；`pyright`（strict）0 errors |
| T096（執行 T088–T095、T094a、T095a） | 2026-12-17 | 298／324 | 324 項含 T082a 既有 6 項（新測試 298／318 失敗）。失敗全由 T096 樁的 `NotImplementedError` 造成：直接拋出（resolver、`domain/solar_terms.py`、`CalendarService.resolve_birth_moment`／`solar_terms`／`rule_manifest`、`serialize_*`），或經 router 樁回 500 後的斷言不符（`500 == 200／400／422`、500 回應無 `terms` 鍵、樁 schema 使 `app.openapi()` 與契約不符）。26 個通過：既有 T082a 6 項；2A 已實作的 `bool` → `TypeError` 防呆 11 項；fixture 抽樣筆數 2 項；契約限縮工具自身 2 項（operationId、排除清單）；路徑年份非整數 5 項（樁路由已宣告 `year: int`，FastAPI 已回 400）。沒有 ImportError、SyntaxError 或 fixture 缺失 | T102 | 2026-12-17 | Green：`pytest` 同一組 11 個檔案 324 passed（33.0 s）；SC-001：寿星／PyEphem 抽樣 552 列系統分鐘值最大差 31 s／41 s，USNO 60 列與 CWA 72 列最大差 60 s（分鐘對分鐘各差一分鐘 6 列／5 列，均 ≤ 60 s），非模糊參考的系統交接分鐘不符 0 列，模糊 106／552（19.2%）、節 56／276（20.3%），未觸發停止條件；全套 `pytest -q -p no:cacheprovider` 1292 passed（69.3 s，13 個警告為 6 個 US1 報告＋7 個既有 T049b `NotCoveredReport`）；`ruff check`／`ruff format --check` 通過；`pyright`（strict）0 errors |
| T099 補正（「該年立春」改採 UTC+8 年，專案負責人 2026-12-17 核准） | 2026-12-17 | 服務層 7／11；領域層 11／11 | 服務層（`test_material_tz_cases.py`、`test_boundaries_jie_reference.py` 新增 11 項，舊 UTC 年規則下執行）：7 項斷言失敗——台北 2024-01-01 04:00／紐約 2023-12-31 15:00 得 `is_after_lichun = True`、2023-12-31T16:00Z 三時區得 2023 立春 `2023-02-04T02:43Z`、1900-01-01 00:00 台北得 1899 立春 `1899-02-04T00:07Z`、2100-12-31 23:59 UTC 得 2100 立春 `2100-02-03T19:02Z`；4 項通過（UTC 年與 UTC+8 年相同的範圍端點守門：UTC+14 的 1899、紐約與 UTC−12 的 2101、台北的 2100）。領域層 `lichun_reference_year` 以 `NotImplementedError` 樁執行 `test_solar_terms_domain.py`：新增 11 項全為 `NotImplementedError`，既有 24 項通過；沒有 ImportError、SyntaxError 或 fixture 缺失 | T099 補正 | 2026-12-17 | Green：上述 3 檔 64 passed；`test_service_build.py` 新增 `rule_manifest()` 契約 2 項通過；全套 `pytest -q -p no:cacheprovider` 1316 passed（60.8 s，13 個警告同前）；`ruff check`／`ruff format --check` 通過；`pyright`（strict）0 errors |
| T109（執行 T103–T108、T108a） | 2026-12-17 | 304／332 | 332 項含 T082a／T094a 既有 7 項（新測試 304／325 失敗）。217 項為 T109 樁 `domain/sexagenary.py`、`domain/shichen.py` 拋 `NotImplementedError`；87 項為斷言失敗：服務層尚未串接（未加服務樁），`shichen`、四柱、`year_pillar_by_boundary`、農曆日期仍為 `None`，晚子時 `effective_date` 仍為當日。21 個新測試通過：字面量表格自我檢查 2 項、`not_covered` 字面量與 fixture／`.NET` 月表一致 2 項、預設設定列出 2 項（US1 已實作）、非晚子時 `evidence` 1 項、`CAL_UNKNOWN_RULE_SETTING` 與型別錯誤 13 項（2A／US1 已實作）、T108a 1 項。沒有 ImportError、SyntaxError 或 fixture 缺失。（第一次 Red 執行另發現 3 個測試自身錯誤並在實作前修正：T107 預期立春年在模糊立春候選分鐘上誤判、T108 非法值 `lunar` 為允許值 `lunar_new_year` 的子字串、T106 常數名遮蔽匯入的 `NOT_COVERED`） | T114 | 2026-12-17 | Green：同一組 332 passed（63.8 s）；SC-003 §19 案例 1–6 6／6 相符；SC-005 報告見 T114 與 research R-08，未觸發停止條件；全套 `pytest -q -p no:cacheprovider` 1643 passed（105.1 s，15 個警告＝既有 13 個＋SC-003、SC-005 報告；新增 `domain/sexagenary.py`、`shichen.py` 使架構邊界參數化測試 +2）；`ruff check`／`ruff format --check` 通過；`pyright`（strict）0 errors |
| T122（執行 T115–T121、T121a） | 2026-12-17 | 140／196 | 196 項含 T082a 既有 8 項（新測試 140／188 失敗）。102 項為 `NotImplementedError`：等級 B／C／D 經 service 既有防護「grades B, C and D arrive with User Story 3」拋出，或直接呼叫 T122 樁（`resolve_clock_window`、`window_spans`）；11 項為契約測試經 router 回 500 後的斷言不符（10 項 `500 == 200`、1 項 500 body 不符 `CalendarResult` 的 `ValidationError`），根因同為上述 `NotImplementedError`；27 項為斷言失敗：等級 A 旗標尚未串接（`NEAR_*`、`LATE_ZI_HOUR`、`YEAR_BOUNDARY_DIFFERS`、`DST_IN_EFFECT`、`LEAP_MONTH`、`LOCAL_LUNAR_TABLE_MAY_DIFFER` 缺少）、樁常數 `LOCAL_LUNAR_TABLE_REGIONS` 為空、`HISTORICAL_TZ_DATA_BASIS` 尚未產生。56 項通過：既有 8 項、T121a 1 項與 R-10 輸入驗證 30 項（E／F、`CAL_ZI_HOUR_UNSPECIFIED`、非法 `zi_part`／`occurrence`、`CAL_INVALID_LUNAR_DATE`、契約 422 與 `LunarDateInput` 模型，US1 已實作）、等級 A 農曆輸入路徑 4 項、只斷言「不輸出」的旗標／限制說明 13 項。沒有 ImportError、SyntaxError 或 fixture 缺失 | T128 | 2026-12-17 | Green：同一組 196 passed（6.45 s）；全套 `pytest -q -p no:cacheprovider` 1833 passed（114.8 s，15 個警告同既有；新增 `domain/data_quality.py`、`flags.py` 使架構邊界參數化測試 +2）；`ruff check`／`ruff format --check` 通過；`pyright`（strict）0 errors |
| T135（執行 T130–T134、T133a） | 2026-12-17 | 842／902 | 902 項含既有 35 項（T094 `test_contract_solar_terms.py` 18 項〔其中 3 項因 T133 擴大 OpenAPI 限縮範圍而改寫〕、T095 parity 8 項、T082a／T094a／T108a／T121a 9 項），新測試 842／867 失敗，原因全為 `NotImplementedError`：793 項直接由 service 樁（`gregorian_to_lunar`、`lunar_to_gregorian`、`lunar_year_info`）拋出；49 項為經 router 樁回 500 後的斷言不符（24 項 `500 == 200`、21 項 `500 == 422`、3 項 500 body 無 `gregorian_date`／`lunar_date`／`field` 鍵、T133a 1 項 `CAL_INVALID_DATETIME` 狀態碼斷言），根因同為上述 `NotImplementedError`。25 個新測試通過：契約 operationId 1 項與 `x-error-codes` 案例表涵蓋 1 項、schema 層型別檢查 400 共 20 項（樁 schema 已宣告型別）、參考 fixture 自檢 2 項、2A 已實作的 `LunarDateInput` `bool` 防呆 1 項；樁 schema 已與契約相等，故改寫後的 OpenAPI 限縮測試於 Red 即通過。沒有 ImportError、SyntaxError 或 fixture 缺失 | T135（部分 Green；最終 Green 屬 T142） | 2026-12-17 | 部分 Green：同一組 889 passed、13 failed（72.8 s）。13 項全為依賴 T141 覆寫的案例：T130 `test_daily_lunar_date_matches_the_reference[1914]、[1916]、[1920]、[2097]`（各 30 天）、`test_lunar_year_info_matches_the_reference[1914]、[1915]、[1916]、[1920]、[2097]`；T131 `test_us4_4_2097_08_07_is_the_first_day_by_override`、`test_r06_historical_month_starts_by_override[1914-11-17]、[1916-02-03]、[1920-11-10]`；差異清單見 `lunar-override-review.md`（T138）。T130 單獨執行 67.6 s（冷啟動建天文月表約 59 s，73,414 天雙向換算約 3.3 s）。全套 `pytest -q -p no:cacheprovider` 2687 passed、13 failed（同上 13 項；119.7 s，15 個警告同既有）；`ruff check`／`ruff format --check` 通過；`pyright`（strict）0 errors。T142 待 T140 核准、T141 寫入覆寫表後重跑 |
| T142（重跑 T130–T134、T133a；Red 見上列 T135） | — | — | — | T142 | 2026-12-17 | Green：T141 寫入 4 列覆寫（版本 `2026-12-17.0`）後，`uv run --no-sync pytest -q -p no:cacheprovider tests/reference/test_lunar_daily_reference.py tests/reference/test_material_lunar_cases.py tests/unit/calendar/test_lunar_conversion_service.py tests/contract/test_contract_lunar.py tests/contract/test_contract_solar_terms.py tests/integration/test_log_redaction.py tests/integration/test_http_service_parity.py` 902 passed、0 failed（71.21 s）；T135 部分 Green 的 13 項全部通過（T130 `test_daily_lunar_date_matches_the_reference[1914]、[1916]、[1920]、[2097]`、`test_lunar_year_info_matches_the_reference[1914]、[1915]、[1916]、[1920]、[2097]`；T131 `test_us4_4_2097_08_07_is_the_first_day_by_override`、`test_r06_historical_month_starts_by_override[1914-11-17]、[1916-02-03]、[1920-11-10]`），SC-002 100%。全套 `pytest -q -p no:cacheprovider` 2701 passed、0 failed（121.91 s，15 個警告同既有；較 T135 多 1 項為 T141 的 `CalendarTables` 套用範圍回歸測試，其 Red 為斷言失敗）；`ruff check`／`ruff format --check` 通過；`pyright`（strict）0 errors。T139 人工查核當時另行追蹤，其後已於同日完成（見 T139） |
| T150（執行 T145–T149、T149a） | 2026-12-17 | 145／194 | 194 項含 T082a 起既有日誌遮蔽 10 項（新測試 145／184 失敗）。第一次 Red 執行另有 10 項為測試自身錯誤〔T145 把 `settings` 以位置參數傳入 `minute_input` 的 `zone`，9 項 `AttributeError`、1 項 `CAL_TIMEZONE_MISSING`〕，於實作前修正後重跑。重跑結果：139 項為 `NotImplementedError`——75 項由 service 既有防護「true solar time arrives with User Story 5」拋出，64 項直接呼叫 T150 樁（`astronomy/equation_of_time.py`、`domain/true_solar_time.py`）；6 項為斷言失敗：5 項為 `TRUE_SOLAR_TIME_SENSITIVE` 尚未產生（T145 2 項 `None is not None`、T148 2 項與 T149 1 項 `0 == 1`），1 項為 T149 經 router 回 500（`500 == 200`，根因同為上述 `NotImplementedError`）。39 個新測試通過：經度必填／非法 422 與 `NaN`／`±Infinity` 字面量（US1 已實作）、`off` 帶經度欄位值（US3 既有行為）、等級 B／C 不套用、無經度或校正不改變欄位時不出旗標、fixture 涵蓋自檢、T149a 1 項。沒有 ImportError、SyntaxError 或 fixture 缺失 | T154 | 2026-12-17 | Green：同一組 194 passed（7.36 s；1 個警告＝均時差報告：60 列最大 \|Δ\| 0.83 s〔2100-03-15〕）。實作後首次執行另有 1 項 T148 測試自身錯誤：烏魯木齊總校正 −8307 s 的分鐘值 −138.5〔−138.45 四捨五入〕被 `math.isclose(abs_tol=0.05)` 以浮點誤差判為不符，改為斷言一位小數四捨五入的精確界（`\|round(min×10)×6 − 秒數\| ≤ 3`），預期值未變。全套 `pytest -q -p no:cacheprovider` 2893 passed（124.98 s，16 個警告＝既有 15 個＋均時差報告；新增 `astronomy/equation_of_time.py`、`domain/true_solar_time.py` 使架構邊界參數化測試增加）；`ruff check`／`ruff format --check` 通過；`pyright`（strict）0 errors |
| T155–T159、T165（Phase 8 跨切面驗證；驗證既有行為，不預期 Red） | 2026-12-17 | 0／245 | 無 Red：T155 31、T156 16、T157 122、T158 56（另含 `test_contract_solar_terms.py` 改為整份契約比對）、T165 17 項與 T159 perf 3 項，首次以正確測試執行即全部通過，未修改 `backend/src/`。開發中的失敗皆為測試自身錯誤（T156 成功路徑健全性斷言誤認結果 body 含時區名稱；ruff E501／B023／S311），修正測試寫法、預期值未變 | T160／T168 | 2026-12-17 | Green：全套 `uv run --no-sync pytest -q -p no:cacheprovider` 3100 passed、3 deselected（perf）、0 failed（177.62 s，16 個警告同既有報告）；`-m perf` 3 passed（134.85 s，四項 p95 < 1 s）；`ruff check .`／`ruff format --check .` 通過；`pyright`（strict）0 errors。詳見 `verification-report.md` |
| T124 追補（`ROK` 回歸測試；專案負責人 2026-12-17 決定） | 2026-12-17 | 4／14 | `pytest tests/unit/calendar/test_flags.py tests/unit/calendar/test_lunar_conversion_service.py -k local_lunar_table`：4 項皆為斷言失敗——`test_local_lunar_table_zone_list_is_research_r11`（預期集合多 `ROK`）、新增 `test_local_lunar_table_zone_list_holds_every_tzdata_link`（`('ROK', 'Asia/Seoul')`：連結不在清單而目標在）、`test_local_lunar_table_may_differ[ROK]`（`LOCAL_LUNAR_TABLE_MAY_DIFFER missing; flags: []`）、`test_us4_7_local_lunar_table_may_differ[ROK]`（`() == (BoundaryFlag…)`）；沒有 ImportError、SyntaxError 或 fixture 缺失 | T124 追補 | 2026-12-17 | Green：`local_lunar_table_regions.py` 加入 `ROK` 後三檔（含 `test_rule_version.py`）183 passed、1 failed（T165 snapshot 如預期偵測清單變更）；依 snapshot 方法更新清單與雜湊 `59e050d3…008a` 後 184 passed。全套 `uv run --no-sync pytest -q -p no:cacheprovider` 3103 passed、3 deselected（perf）、0 failed（172.37 s，16 個警告同既有）；`ruff check .`／`ruff format --check .` 通過；`pyright`（strict）0 errors |
| T172 R-003 回歸（已知路徑加末尾斜線回 404 `API_NOT_FOUND`；專案負責人 2026-12-17 決定） | 2026-12-17 | 12／12 | `uv run --no-sync pytest -q -p no:cacheprovider tests/contract/test_error_code_matrix.py tests/integration/test_log_redaction.py -k trailing_slash`：12 項皆為斷言失敗 `assert 307 == 404`（5 個端點與 `/healthz` 加末尾斜線，契約層 `test_trailing_slash_paths_return_api_not_found` 與日誌遮蔽層 `test_trailing_slash_404_logs_unmatched_route_and_no_values` 各 6 項；FastAPI 預設 `redirect_slashes=True` 回 307）；沒有 ImportError 或 fixture 缺失 | T172 R-003 | 2026-12-17 | Green：`create_app()` 加 `redirect_slashes=False` 後，`tests/contract/test_error_code_matrix.py`、`tests/integration/test_log_redaction.py`、`tests/integration/test_app_factory.py`、`tests/integration/test_http_security.py` 228 passed（含 12 項新測試與整份 OpenAPI 相等測試）；全套 3133 passed |
| T172 R-011（模組邊界 lint 擴大；專案負責人 2026-12-17 決定；不改產品行為） | 2026-12-17 | 1／65 | 新增測試於 `pyproject.toml` 變更後撰寫；暫時還原 `pyproject.toml` 執行 `tests/unit/test_architecture_boundaries.py -k ruff_banned`：`test_ruff_banned_api_covers_every_calendar_internal` 斷言失敗（banned-api 缺 `hbof.calendar.application`、`hbof.calendar.data`）。另在 repo 外 scratch 以合成匯入檔執行 `ruff check --select TID251`：變更前 `Found 1 error`（只攔下 `domain`），變更後 `Found 5 errors`（`domain`、`application`×2、`data`×2） | T172 R-011 | 2026-12-17 | Green：`tests/unit/test_architecture_boundaries.py` 65 passed；`ruff check .` 通過；`uv lock --check --offline` 通過 |
| T164 首次 CI 回歸（`docker` job 星曆檔權限；PR #1 首次 CI 2026-12-17 發現） | 2026-12-18 | 2／2 | (1) `uv run pytest -q -p no:cacheprovider tests/unit/test_dockerfile.py tests/unit/scripts/test_fetch_ephemeris.py`（Windows）：`test_runtime_ephemeris_copy_is_read_only_and_world_readable` 斷言失敗 `runtime COPY of de440s.bsp has no --chmod: ['--from=builder', ...]`；新測試檔另 2 項（解析器自檢、runtime 只複製一次）通過；POSIX 權限測試在 Windows 依 `skipif` 略過。(2) 同一 POSIX 測試在本機 WSL2（Ubuntu 24.04，Linux 6.18，Python 3.12.3，umask 0022；只複製 `scripts/fetch_ephemeris.py` 與該測試檔到 WSL 暫存目錄，`uv run --no-project --with pytest`，不含 repo conftest）：`test_stored_file_is_read_only_for_everyone` 斷言失敗 `AssertionError: 0o600`，其餘 14 passed。沒有 ImportError 或 fixture 缺失 | T164 首次 CI 回歸 | 2026-12-18 | Green：`fetch_ephemeris.py` 在驗證後、`os.replace` 前 `os.chmod(tmp, 0o444)`（只在 POSIX），Dockerfile 改為 `COPY --from=builder --chown=root:root --chmod=0444`。Windows 同一組 17 passed、1 skipped；WSL2 同一檔 15 passed。全套 `uv run pytest -q -p no:cacheprovider` 3136 passed、1 skipped（POSIX 權限測試）、3 deselected（perf）、0 failed（175.03 s，16 個警告同既有；3136＝3133＋3 項 Dockerfile 靜態測試）；`ruff check .`／`ruff format --check .`（149 files）通過；`pyright`（strict）0 errors。同批 CodeQL 修正（`request_id` 改 `uuid.uuid4().hex`）為行為不變的重構，由既有 `test_every_response_has_a_random_request_id` 覆蓋，無 Red。容器實際啟動待 CI `docker` job 重跑 |
| image-scan 合併後回歸（`backend-ci` run `50285535477` 的 `image-scan` 閘門；2026-12-18 發現） | 2026-12-18 | 3／6；附帶修正 1／7 | (1) `uv run pytest -q -p no:cacheprovider tests/unit/test_dockerfile.py`（Windows）：3 項新測試皆為斷言失敗——`test_runtime_stage_applies_debian_security_upgrades_as_root`：``runtime stage must `apt-get update && apt-get upgrade` as root``／`assert []`；`test_runtime_stage_upgrades_before_creating_the_runtime_user`：`passwd must be upgraded before useradd runs`／`assert 1 < 0`；`test_runtime_stage_uninstalls_the_base_image_pip_as_root`：`runtime stage must uninstall the base image's pip (vendored setuptools 70.3.0 via pip/_vendor/bom.cdx.json)`／`assert []`；既有 3 項通過。(2) 附帶修正（本機 Docker 29.8.0 建置後容器內 `import hbof.main` 得 `PermissionError`，`/opt/hbof` 為 `dr--r--r--`）：`test_runtime_ephemeris_directories_exist_traversable_before_the_copy` 斷言失敗 ``runtime stage must `install -d -m <mode>` /opt/hbof/ephemeris before COPY``／`assert None`，其餘 6 項通過。沒有 ImportError 或 fixture 缺失 | image-scan 合併後回歸 | 2026-12-18 | Green：Dockerfile runtime 階段在 `useradd` 前 `apt-get update; apt-get upgrade -y --no-install-recommends; apt-get clean; rm -rf /var/lib/apt/lists/*`、`python -m pip uninstall --yes ... pip`，星曆 COPY 前 `install -d -o root -g root -m 0755 /opt/hbof /opt/hbof/ephemeris`。`tests/unit/test_dockerfile.py` 7 passed；全套 `uv run pytest -q -p no:cacheprovider` 3140 passed、1 skipped、3 deselected（173.40 s；3140＝3136＋4）；`ruff check .`、`ruff format --check .`（149 files）通過；`pyright` 0 errors。WSL2 Docker 29.8.0 `--no-cache` 建置與容器檢查（`passwd`／`login.defs` 1:4.17.5-0+deb13u1、映像內無 setuptools／pip／SBOM、非 root、tools group 不可 import、`/healthz` 200、錯誤 checksum 建置失敗）見 `verification-report.md` §10。Trivy 閘門：分支手動觸發 run `50288472050` 通過；合併後 `main`（`dae79f5`）run `50290814650` 通過。CodeQL `py/redos`（PR #2）修正：regex 改為 `shlex` token 比對，另加 2 項自我檢查；`tests/unit/test_dockerfile.py` 9 passed，全套 3142 passed、1 skipped、3 deselected（177.18 s） |
| image-scan 移到 PR 上執行（plan M12；專案負責人 2026-12-18 決定；workflow 設定，不改產品行為） | 2026-12-18 | 1／8 | `uv run pytest -q -p no:cacheprovider tests/unit/test_backend_ci_workflow.py`（Windows，workflow 變更前）：`test_image_scan_runs_on[pull_request]` 斷言失敗 `image-scan skipped on pull_request: if: github.event_name == 'push' || github.event_name == 'workflow_dispatch'`；其餘 7 項通過（條件解析自檢、觸發清單、`push`／`workflow_dispatch` 執行、排程不執行、不使用 secrets、閘門旗標不變），屬守門檢查；沒有 ImportError 或 fixture 缺失 | plan M12 | 2026-12-18 | Green：`image-scan` 的 `if:` 改為 `github.event_name != 'schedule'` 後 `tests/unit/test_backend_ci_workflow.py` 8 passed；workflow 以 repo 外的系統 Python PyYAML 6.0.3 解析通過（`on` 4 個觸發，`image-scan` 的 `if`、閘門指令如預期）。全套結果見 `verification-report.md` §11；CI：PR #4 `backend-ci` run `50295446582`（`pull_request`）全部通過，含 `image-scan` |

---

## Notes

- [P] = 不同檔案且不依賴未完成任務；[Story] 標籤對應 spec 的使用者故事。
- 只使用合成或參考 fixture；`MUST NOT` 使用真實使用者 PII。
- 參考基準 `MUST` 來自獨立來源；`tools/` 腳本無例外全面禁止 import `hbof`、`skyfield`、`jplephem`（R3-14）；`MUST NOT` 以被測系統的輸出作為斷言基準。
- 依賴、tzdata、Skyfield、星曆或覆寫表變更 `MUST` 升規則版本並重跑全部參考測試（R-07）。首版 `1.0.0` 發布前的規則常數與資料雜湊由 `T165` 於純測試端 golden snapshot 統一鎖定（不寫入生產碼，R3-14）。
- 不實作：前端、持久化、LLM、藏干、十神、納音、長生、大運、紫微欄位、越南與韓國曆表（FR-020、spec「不在本 Feature 範圍」）。
- `MUST NOT` 捏造測試、建置、掃描或驗證結果。
