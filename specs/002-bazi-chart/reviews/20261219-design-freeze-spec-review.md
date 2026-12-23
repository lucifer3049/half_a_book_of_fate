# spec 審查報告：002-bazi-chart（八字命盤）

## 1. 審查資訊

| 項目 | 內容 |
|---|---|
| 角色 | `spec`（依 `tasks.md` T001，目前尚無任何已完成 task，執行設計定案前獨立審查） |
| 審查 agent | Google Antigravity（Gemini 2.5 / Gemini Neon High） |
| skill 版本 | `sdd-review 1.0.0` |
| 專案設定檔 | 無，暫用設定見下 |
| 日期 | 2026-12-19 |
| Feature | `specs/002-bazi-chart/`（對照 001 `specs/001-calendar-foundation/` 與工程目錄 `backend/`、`frontend/`、`.github/workflows/`、`compose.yaml`、`preview/`） |
| Commit | `aca85050d2441ead3fabdfbea61f3238abb0d621`；未提交變更：無（`git status --short` 為空） |
| 比較基準 | 不適用（`spec` 角色審查設計文件） |
| 涵蓋 task | 執行 T001（審查 T001–T180 全數規劃與設計文件；已完成 task：無） |
| 不在範圍 | 002 程式碼實作審查（尚未實作）、後端／前端完整測試執行與 E2E 實測、Docker 映像建置與 Trivy 掃描、正式部署 |
| 上一輪報告 | 首次設計定案全套審查（另參閱 `reviews/20261219-spec-codex-4.md` 與 `reviews/20261219-od-verification.md` 了解已結案脈絡，不重報已結案且已修正項目） |

**暫用審查設定（依 `project-profile-template.md` 整理）**：
- **框架與技術棧**：GitHub Spec Kit（`.specify/`）；後端 Python 3.14 / FastAPI（Modular Monolith，uv 管理），前端 Vue 3 / TypeScript 6.0.3 / Pinia / Vite（pnpm 管理），報告語言 `zh-TW`（保留 RFC 2119 關鍵字與程式碼識別字）。
- **必讀與權威順序**：`AGENTS.md` → `.specify/memory/constitution.md`（v2.0.1，最高權威）→ `專案素材/ba-zi-kai-fa-zi-liao-gui-ge-shu.md`（v2.4.6）與 `專案素材/li-fa-he-xin.md` → `specs/001-calendar-foundation/` → `specs/002-bazi-chart/` 全套設計文件。
- **Constitution 重點**：`NON-NEGOTIABLE` 條款（原則 II 確定性計算與後端專責、原則 V 紅燈先行與獨立天文／外部來源驗證、原則 VI 安全與倫理紅線、原則 VII 核心隱私安全底線），以及 Complexity Tracking 核准門檻與兩道獨立審查關卡。
- **架構邊界**：單一曆法基礎層（`hbof.calendar`）；`hbof.bazi.domain` 不得依賴 HTTP、Pydantic、Skyfield、zoneinfo 或曆法內部子模組；僅 `hbof.bazi.api` 唯讀匯入 `hbof.calendar.api.schemas`；前端不計算盤面。
- **可執行與禁止操作**：僅執行唯讀查詢、契約比對腳本與隔離型別檢查；禁止修改任何非本報告檔案、禁止 `git commit` 或變更工作目錄狀態。

## 2. 審查摘要

本次針對 Feature `002-bazi-chart` 的設計定案文件（`spec.md`、`plan.md`、`research.md`、`data-model.md`、`contracts/openapi.json`、`contracts/python-interface.md`、`quickstart.md`、`tasks.md`）執行獨立 `spec` 審查，並逐項對照憲法 v2.0.1、八字素材 v2.4.6 與實際工程目錄。整體設計在憲法 `NON-NEGOTIABLE` 原則（確定性核心、獨立驗證、倫理紅線、隱私安全）、Owner Decisions（OD-01～08）與第十三輪 U-01～U-08 補齊上相當嚴謹，001 與 002 OpenAPI 契約的 36 個同名 schema 亦經實測僅 `ErrorCode`／`ErrorDetails` 合法擴充。然而，對照實際 `backend/tests/` 與 OpenAPI 契約後發現 **3 項已確認的 P1 阻擋缺陷**（部分命盤 `DATE_AMBIGUOUS_UNDER_DST` 下大運／流年十神於契約不可為 `null`；4 處 001 既有測試硬編碼斷言將必然失敗且與 T021／T048「零修改」條文死結；`tasks.md` 遺漏 FR-040 兩項設定值且 `shensha_self_seat=include` 跨 Phase 矛盾）與 **5 項 P2 問題**，須於設計凍結（T002）前修正並由負責人裁決。

**結論：FAIL**

| P0 | P1 | P2 | P3 | 待確認 |
|---|---|---|---|---|
| 0 | 3 | 5 | 1 | 0 |

## 3. 問題清單

### SPEC-001 [P1] `DayunStep.stem_ten_god`、`LiunianEntry.stem_ten_god`（及年柱不可判定之 `year_xun`）於契約不可為 `null`，與 FR-038／US5 #3 直接衝突

- **證據等級**：程式碼確認
- **類型**：缺陷
- **位置**：
  - `specs/002-bazi-chart/contracts/openapi.json:5479-5481`（`DayunStep.stem_ten_god`）、`:5699-5701`（`LiunianEntry.stem_ten_god`）、`:3814-3816`（`VoidResult.year_xun`）、`:3407-3409`（`InVoid.year_xun`）
  - `specs/002-bazi-chart/data-model.md:400,439,629,647`
  - `specs/002-bazi-chart/spec.md:279`（US5 #3）、`:557`（FR-038）
  - `specs/002-bazi-chart/tasks.md:924-926`（T133）、`:959-962`（T137）
- **對應規範**：spec FR-038、US5 #3、SC-007、憲法原則 IV（資料不足明示，不捏造）
- **描述**：`spec.md` FR-038 與 US5 #3 明確要求：當 001 因 `DATE_AMBIGUOUS_UNDER_DST` 判定日柱不可判定時，日主及所有依賴日主的欄位（含**大運與流年十神**）`MUST` 標示為不可判定並列入 `undetermined_fields`，而「不依賴該欄位的欄位照常回傳」。在 `DATE_AMBIGUOUS_UNDER_DST` 情境下，年柱、月柱、性別與絕對出生時刻均可能確定，因此大運方向／干支／交運與流年干支皆可正常計算，僅十神（`stem_ten_god` 與 `hidden_stems[*].ten_god`）因缺日主而不可判定。契約中 `HiddenStem.ten_god`（`openapi.json:3358-3365`）已正確設為 nullable，但 `DayunStep.stem_ten_god` 與 `LiunianEntry.stem_ten_god` 均為不可為 `null` 的 `$ref: "#/components/schemas/TenGod"`。同理，`UndeterminedReason` 已定義 `YEAR_PILLAR_UNDETERMINED`（`data-model.md:256`、`openapi.json:2416`），但 `VoidResult.year_xun` 與 `InVoid.year_xun` 均不可為 `null`。
- **發生條件**：輸入觸發 001 `DATE_AMBIGUOUS_UNDER_DST`（日柱不可判定，但年月柱與大運／流年干支可判定），或上游年柱不可判定（`YEAR_PILLAR_UNDETERMINED`）時。
- **實際影響**：後端無法在保留大運／流年干支的同時把 `stem_ten_god` 輸出為 `null`，將在 T133／T137 違反 OpenAPI 契約驗證；若為符合契約而被迫把整組 `dayun`／`liunian` 改回 `null`，則違反 FR-038「不依賴該欄位的欄位照常回傳」與 US5 #3；若填入猜測十神則違反憲法原則 IV。
- **證據**：
  - `spec.md:279`：「日主與所有依賴日主的欄位（十神、長生、通根、十神計數、以日干為基準的神煞、格局名稱與候選、大運與流年十神）一律標示為不可判定；不依賴日主的欄位……照常回傳。」
  - `openapi.json:5479-5481`：`"stem_ten_god": { "$ref": "#/components/schemas/TenGod" }`（無 `anyOf` + `null`）。
  - `openapi.json:5699-5701`：`"stem_ten_god": { "$ref": "#/components/schemas/TenGod" }`（無 `anyOf` + `null`）。
  - `openapi.json:3814-3816`（`VoidResult.year_xun`）與 `:3407-3409`（`InVoid.year_xun`）：均無 `null` 型別。
- **改善方向**：於 `data-model.md` 與 `contracts/openapi.json` 將 `DayunStep.stem_ten_god`、`LiunianEntry.stem_ten_god`、`VoidResult.year_xun`、`InVoid.year_xun` 改為 nullable（`anyOf: [原型別, {"type": "null"}]`），於 T002 核准後重新執行 `corepack pnpm run gen:api` 更新 `frontend/src/api/schema.gen.ts`，並同步更新 `tasks.md` T003 與驗證紀錄所載 `schema.gen.ts` SHA-256。

### SPEC-002 [P1] 四處 001 既有測試硬編碼斷言將因 OD-01 與 Phase 2B 必然失敗，`tasks.md` 遺漏處理且與 T021／T048「零修改」條文矛盾

- **證據等級**：程式碼確認
- **類型**：缺陷
- **位置**：
  - `backend/tests/unit/calendar/test_public_interface.py:64-67` ↔ `specs/002-bazi-chart/tasks.md:122-127`（T013）、`:181-188`（T021）
  - `backend/tests/unit/shared/test_errors_http.py:138-142,158-174` ↔ `specs/002-bazi-chart/tasks.md:233-239`（T025）、`specs/002-bazi-chart/research.md:248`（U-03）
  - `backend/tests/unit/shared/test_config.py:274-276` ↔ `specs/002-bazi-chart/tasks.md:255-259`（T027）、`:277-278`（T033）、`:372-376`（T048）
  - `backend/tests/unit/test_architecture_boundaries.py:50,192-204,342-354` ↔ `specs/002-bazi-chart/tasks.md:192-211`（T022）、`:264-266`（T029）
- **對應規範**：憲法原則 V（驗證誠信，不得未經授權改動既有測試預期值）、OD-01、OD-08、R-01、R-12、U-03、U-04
- **描述**：U-03 與 U-04 雖已獲核准調整 `test_errors_http.py:141` 及兩支整份 OpenAPI 比對測試，但實查 `backend/tests/` 仍有四處 001 既有測試斷言會在 Phase 2 實作後**必然失敗**，且與 `tasks.md` 條文直接衝突：
  1. **`test_public_interface.py:66`**：硬編碼 `assert len(names) == len(set(names)) == 41`。T013 依 OD-01 於 `specs/001-calendar-foundation/contracts/python-interface.md` §1 新增 4 個公開匯出（`ganzhi_of`、`year_ganzhi`、`ganzhi_offset`、`MomentInstant`）後，`_contract_exports()` 回傳 45 個名稱，該測試必敗。然而 T021 明文要求「T013～T016 全綠」且「`git diff --stat` 顯示 `backend/tests/` 中 001 既有測試檔沒有修改（T013 只改契約文件）」，形成無解死結。
  2. **`test_errors_http.py:139-140` 與 `:158-174`**：U-03／T025 只點名修改第 141 行 `len(ErrorCode) == 21`，卻遺漏同函式第 139–140 行以 `load_contract()`（讀取凍結的 001 `openapi.json`，僅 21 碼）比對 `[code.value for code in ErrorCode] == contract_codes`，以及第 158–174 行 `test_error_models_match_contract_components` 將 Pydantic 產生的 25 碼 `ErrorCode` schema 比對 001 的 21 碼 schema——兩者在 T031 新增 4 個 `BAZI_*` 後皆必敗。
  3. **`test_config.py:274-276`**：`test_body_limit_defaults_and_calendar_override` 精確斷言 `settings.body_limit_overrides == ((CALENDAR_API_PREFIX, CALENDAR_MAX_BODY_BYTES),)`。T033 依 OD-08 加入 `("/api/v1/bazi/", 4096)` 後必敗；但 U-01～U-08 與 T027 均未涵蓋改寫此既有斷言，且 T048 聲稱「001 測試只有 T024、T025 依 U-03、U-04 裁決改寫的部分不同，其餘斷言零修改」。
  4. **`test_architecture_boundaries.py:192-204`**：既有 `test_non_calendar_packages_import_only_public_calendar_interface`（`:342-354`）會對 `hbof.calendar` 以外所有模組（含 `hbof.bazi.api.schemas`）執行 `scan_calendar_boundary`。T022／T029 只要求「新增 `scan_bazi_boundary`」且維持 `CALENDAR_API_IMPORTERS = {"hbof.main"}`，未明確指示在 `scan_calendar_boundary` 中加入 `(hbof.bazi.api.*, hbof.calendar.api.schemas)` 唯一配對例外（R-01 原已點名 `:196`）；依 T022／T029 字面實作後，T045 匯入 `hbof.calendar.api.schemas` 時既有 001 邊界測試將失敗。
- **發生條件**：依 `tasks.md` 執行 Phase 2A（T013→T021）與 Phase 2B／2C（T022→T048）。
- **實際影響**：實作代理在 T021 與 T048 無法在不違反「禁止擅改 001 既有測試預期值」原則的前提下通過測試，將直接卡住 Phase 2。
- **證據**：
  - `backend/tests/unit/calendar/test_public_interface.py:66`：`assert len(names) == len(set(names)) == 41`
  - `backend/tests/unit/shared/test_errors_http.py:139-141`：`contract_codes = load_contract()["components"]["schemas"]["ErrorCode"]["enum"]` / `assert [code.value for code in ErrorCode] == contract_codes`；`:163-173`：`contract = load_contract()["components"]["schemas"]` 比對 `"ErrorCode"`。
  - `backend/tests/unit/shared/test_config.py:274-276`：`assert settings.body_limit_overrides == ((CALENDAR_API_PREFIX, CALENDAR_MAX_BODY_BYTES),)`
  - `backend/tests/unit/test_architecture_boundaries.py:196-200`：`if _matches(imported, frozenset({CALENDAR_API_MODULE})) is not None and module not in CALENDAR_API_IMPORTERS:`
- **改善方向**：於 T002 提請專案負責人比照 U-03／U-04 核准這四處 001 既有測試的擴充調整（一律以「原 001 集合不變＋新增 002 擴充」方式改寫，絕不放寬既有約束），並同步修訂 `research.md` R-02／R-12 與 `tasks.md` T013、T021、T022、T025、T027、T029、T048。

### SPEC-003 [P1] `tasks.md` 遺漏 FR-040 兩項設定值之測試與實作，且 `shensha_self_seat=include` 在 Phase 4 與 Phase 9 存在執行順序矛盾

- **證據等級**：程式碼確認
- **類型**：缺陷
- **位置**：
  - `specs/002-bazi-chart/spec.md:205-208`（US2 #11、#12、#14）、`:567-569`（FR-040）、`:661`（SC-002）
  - `specs/002-bazi-chart/tasks.md:480-490`（T063）、`:507-508`（T070）、`:1013-1035`（T147）、`:1054-1056`（T152）、`:1062-1063`（T154）
- **對應規範**：spec FR-016、FR-019、FR-021、FR-040、US2 #11–#12、#14、SC-002、憲法原則 I、V
- **描述**：逐一核對 FR-040 的 13 項可切換設定與 SC-002 查表要求在 `tasks.md` 的對應，發現三項具體缺漏或矛盾：
  1. **`wu_wei_combination`（午未合化：`earth`／`fire`）完全無測試與實作任務**：FR-040（`spec.md:569`）、`data-model.md:290`、`openapi.json:2553` 皆將其列為 13 項可切換設定之一（切換地支六合午未的 `transform_element_candidate`），但全文檢索 `tasks.md` 未在任何關係或 US7 任務（T060、T061、T068、T147、T153、T154）提及 `wu_wei_combination` 或午未合化切換。
  2. **`sanhe_shensha_basis = day_only`（三合系神煞基準：只取日支）缺漏**：FR-040（`spec.md:568`）定義三值（年日並取／只年／只日），但 T147（`tasks.md:1031`）與 T154（`tasks.md:1062`）僅寫「三合系神煞只取年支」，未涵蓋 `day_only` 的測試與實作。
  3. **`shensha_self_seat = include`（計入自坐）在 Phase 4 與 Phase 9 自相矛盾**：Phase 4 T063（`tasks.md:480-490`）追溯 `US2 #9–#14`，而 `spec.md` US2 #12（`:206`）與 US2 #14（`:208`）皆要求驗證「神煞自坐設為計入自坐時，改列為命中並標明自坐」；但 Phase 9 T154（`tasks.md:1062`）卻將「計入自坐」排在 Phase 9 才實作，且 T152（`tasks.md:1054`）要求替代設定分支先 `raise NotImplementedError`，Phase 9 RED GATE 回歸例外清單（`tasks.md:1013-1020`）亦未列出 `計入自坐`。此外，T063 描述漏寫 US2 #11 的納音本學堂／詞館、US2 #12 的年柱自坐學堂（納音本），以及 SC-002 明列的整柱本詞館「癸見壬戌」。
- **發生條件**：實作代理按 `tasks.md` 執行 Phase 4（T063→T071）與 Phase 9（T147→T157）時。
- **實際影響**：FR-040 兩項設定值可能漏實作／漏測試，導致設定切換無效；Phase 4 與 Phase 9 的 Red/Green 關卡對 `shensha_self_seat=include` 互相衝突。
- **改善方向**：(1) 於 T147 與 T154（或 `relations.py` 對應 US7 任務）補上 `wu_wei_combination=fire` 與 `sanhe_shensha_basis=day_only` 的測試與實作；(2) 統一決定 `shensha_self_seat=include` 於 Phase 4 T070 實作並於 Phase 9 RED GATE 註明為回歸驗證（比照 US7 #6 時辰法），或明確將 US2 #12／#14 的 `include` 子句拆分至 T147 並註明於追溯表；(3) 於 T063 補明納音本學堂／詞館、年柱自坐學堂（納音本）與整柱本詞館「癸見壬戌」。

### SPEC-004 [P2] SC-005 的「≥50 個節交接」測試（T075）排於 Phase 5，遺漏「五行分佈」與「格局名稱」驗收且後續未補回

- **證據等級**：程式碼確認
- **類型**：缺陷
- **位置**：`specs/002-bazi-chart/spec.md:664`（SC-005）、`specs/002-bazi-chart/tasks.md:567-569`（T075）、`:1411`（SC-005 追溯）
- **對應規範**：spec SC-005、憲法原則 V
- **描述**：`spec.md:664`（SC-005）明定：取至少 50 個「節」交接前後各 1 分鐘分別以兩種年界排盤，「年柱、月柱、月柱衍生欄位、**五行分佈、格局名稱**、大運方向與大運序列 100% 符合各自設定下的預期值」。T075 排在 Phase 5（US3），此時 Phase 6（US6）的格局層尚未實作，T075 僅斷言「年柱、月柱、月柱衍生欄位與大運序列彼此不矛盾」，遺漏「五行分佈」與「格局名稱」；且 Phase 6（US6）與 Phase 9（T148）皆未回去擴充這 50 個交接的測試補驗該兩欄。
- **發生條件**：執行 T075 與 T176 驗收報告逐條核對 SC-005 時。
- **實際影響**：SC-005 明列的兩項必要驗收欄位未在 ≥50 個節交接基準測試中受檢。
- **證據**：`spec.md:664` 明列「年柱、月柱、月柱衍生欄位、五行分佈、格局名稱、大運方向與大運序列」；`tasks.md:567-569`（T075）僅寫「年柱、月柱、月柱衍生欄位與大運序列彼此不矛盾」，SC-005 追溯表（`tasks.md:1411`）僅列 `T075、T148`，而 T148 只涵蓋 US7 #1、#9、#12（單一立春交接）。
- **改善方向**：於 Phase 5 T075 補入「五行分佈」斷言（US2 已完成），並於 Phase 6（US6）新增或擴充任務，在格局層實作後為 `test_bazi_dayun_reference.py` 的 ≥50 個節交接測試補上「格局名稱」斷言並納入 SC-005 追溯表。

### SPEC-005 [P2] Phase 8（US5）與 Phase 9（US7）的前端元件測試排在對應 UI fixture 匯出之前，違反 `tasks.md` 自身 Red 認定規則

- **證據等級**：程式碼確認
- **類型**：缺陷
- **位置**：
  - `specs/002-bazi-chart/tasks.md:22`（Red 認定：「`MUST NOT` 是 `ImportError` 或收集錯誤」）、`:753-760`（Phase 7：T107/T108 先匯出 fixture 再寫元件測試）
  - `specs/002-bazi-chart/tasks.md:964-977,991-993`（Phase 8：T138 寫元件測試 → T140 Red → T144 才匯出 US5 fixture）
  - `specs/002-bazi-chart/tasks.md:1044-1056,1069-1071`（Phase 9：T150 寫元件測試 → T152 Red → T156 才匯出 US7 fixture）
- **對應規範**：憲法原則 V（紅燈先行）、`tasks.md`「格式與慣例」Red 認定、research R-18
- **描述**：Phase 7（US4）先完成後端再以 T108 匯出 `frontend/tests/fixtures/*.json`，讓 T109–T116 元件測試於 T121 確認有效 Red（因元件空殼而失敗，非缺檔失敗）。但在 Phase 8（US5）與 Phase 9（US7），`tasks.md` 將後端測試與前端元件測試合併放在同一個 Red Gate（T140、T152）之前，卻把對應的 UI fixture 匯出（T144、T156）排在後端實作之後。這代表在 T140／T152 執行 T138／T150 時，US5 的部分／候選 fixture 與 US7 的年界差異 fixture 尚未存在，會因 `ENOENT`／無法載入 fixture 觸發模組載入錯誤（違反 Red 認定與 ⛔ 停止規則）。
- **發生條件**：依序執行 Phase 8 T138→T140 或 Phase 9 T150→T152 時。
- **實際影響**：前端元件測試無法在 T140／T152 產生合法的 Red 紀錄；若為了過 Red 而先手寫假 fixture，則與 R-18／T107 的後端真實匯出防漂移機制相衝突。
- **證據**：`tasks.md:22`「Red 的失敗原因 `MUST` 是 `NotImplementedError` 或斷言失敗，`MUST NOT` 是 `ImportError` 或收集錯誤」；Phase 8 中 T138（`:964`）與 T140（`:975`）均早於 T144（`:991`，匯出阿哲部分命盤、2024-02-04 候選命盤等）；Phase 9 中 T150（`:1044`）與 T152（`:1054`）均早於 T156（`:1069`，匯出 2025-01-30 年界差異等）。
- **改善方向**：將 Phase 8 與 Phase 9 拆為兩段式順序：「後端測試 → 後端 Red → 後端實作與 Green → T144／T156 匯出並驗證 UI fixture → 前端元件／E2E 測試 → 前端 Red → 前端實作與 Green」。

### SPEC-006 [P2] `contracts/python-interface.md` 第 1 節對 `hbof.bazi.*` 是否納入 Ruff `TID251` 自相矛盾，且與 `plan.md`／`research.md`／`tasks.md` 衝突

- **證據等級**：程式碼確認
- **類型**：缺陷
- **位置**：
  - `specs/002-bazi-chart/contracts/python-interface.md:9` vs `:12`
  - `specs/002-bazi-chart/plan.md:210`、`specs/002-bazi-chart/research.md:24`、`specs/002-bazi-chart/tasks.md:264-265`（T029）
  - `backend/tests/unit/test_architecture_boundaries.py:357-365`
- **對應規範**：憲法原則 I（上下游文件一致）、R-01
- **描述**：`contracts/python-interface.md:9` 寫明「其他模組 `MUST` 只從 `hbof.bazi` 匯入；`MUST NOT` 匯入 `hbof.bazi.domain.*`、`hbof.bazi.application.*`、`hbof.bazi.api.*`……此規則以 Ruff `TID251`（`banned-api`）與 AST 匯入邊界測試強制執行，做法同 001」。但同節第 12 行以及 `plan.md:210`、`research.md:24`、`tasks.md` T029 均明定 `TID251` 僅維持對 001 內部子模組的禁令、不修改 `backend/pyproject.toml`（且既有 `test_architecture_boundaries.py:362` 斷言 `banned == CALENDAR_INTERNAL_MODULES`），`hbof.bazi.*` 邊界係由 AST 測試單獨強制。
- **發生條件**：實作代理依 `contracts/python-interface.md:9` 修改 `pyproject.toml` 的 `banned-api`，或合併前審查比對契約條文與實作時。
- **實際影響**：若照契約第 9 行修改 `pyproject.toml`，將導致 `test_ruff_banned_api_covers_every_calendar_internal` 失敗且會阻斷 `hbof.bazi` 內部互匯（除非再加 `per-file-ignores`，又與 `:12` 禁止對 `src/hbof/bazi/**` 設套件層級豁免衝突）；若照 `tasks.md` 不改，則與契約第 9 行字面不符。
- **證據**：`contracts/python-interface.md:9`（「此規則以 Ruff `TID251`（`banned-api`）與 AST 匯入邊界測試強制執行」）與同檔 `:12`（「Ruff `TID251` 維持對 001 內部子模組的禁令……涉及匯入者的八字模組邊界由 AST 測試依 R-01 限定」）；`tasks.md:265`（T029：「不修改 `backend/pyproject.toml` 的既有禁令」）。
- **改善方向**：修訂 `contracts/python-interface.md:9`，與第 12 行、R-01、`plan.md:210` 一致，明確寫為「`hbof.bazi.*` 內部路徑禁令由 AST 匯入邊界測試強制執行；Ruff `TID251` 維持對 001 內部子模組的禁令」。

### SPEC-007 [P2] `frontend-ci.yml` 的 `paths` 觸發清單遺漏工作流檔本身（與後端依賴鎖檔），PR 修改 CI 時不會自我觸發驗證

- **證據等級**：程式碼確認
- **類型**：風險
- **位置**：`specs/002-bazi-chart/research.md:425`（R-20）、`specs/002-bazi-chart/tasks.md:1148`（T165）、`:1177`（T171）
- **對應規範**：憲法「開發流程與品質關卡」第 4 點（PR 合併關卡）、U-06
- **描述**：U-06 已將 `backend/src/**` 加入 `frontend-ci.yml` 的 `paths`（現為 `frontend/**`、`backend/src/**`、`specs/002-bazi-chart/contracts/**`），但未納入 `.github/workflows/frontend-ci.yml` 本身，也未納入 `backend/uv.lock` 與 `backend/pyproject.toml`。依 GitHub Actions 規則，僅更動 `.github/workflows/frontend-ci.yml` 的 PR（例如修補 CI 步驟、升級 Action SHA 或 Trivy 版本）將不會觸發 `frontend-ci.yml` 檢查；而後端依賴升版（影響 E2E 啟動的 uvicorn）亦不會觸發前端 E2E。
- **發生條件**：建立或修改 `.github/workflows/frontend-ci.yml`，或僅修改 `backend/pyproject.toml`／`backend/uv.lock` 的 PR。
- **實際影響**：CI 工作流本身的語法或步驟錯誤可能未經 PR 關卡驗證即合入主分支。
- **證據**：`research.md:425`「`paths: frontend/**`、`backend/src/**`、`specs/002-bazi-chart/contracts/**`」；`tasks.md:1148`（T165）同上。
- **改善方向**：在 R-20、T165、T171 的 `paths` 補入 `.github/workflows/frontend-ci.yml`，並評估一併納入 `backend/pyproject.toml` 與 `backend/uv.lock`。

### SPEC-008 [P2] `compose.yaml` 與 `frontend/nginx.conf` 在 `read_only: true` 下未明載 `nginxinc/nginx-unprivileged` 暫存與 PID 路徑配置

- **證據等級**：程式碼確認
- **類型**：風險
- **位置**：`specs/002-bazi-chart/tasks.md:1138-1140`（T164）、`:1167-1172`（T168、T169）、`compose.yaml:18-20`
- **對應規範**：OD-04、R-17、憲法「環境隔離與正式上線關卡」
- **描述**：`compose.yaml:18-20` 對既有 `calendar` 服務設定 `read_only: true` 與 `tmpfs: [/tmp]`。T164／T169 要求新增的 `frontend` 服務比照設定 `read_only: true`、`cap_drop: ALL`、`no-new-privileges`，但未明載 `nginxinc/nginx-unprivileged:1.30.6-alpine` 在唯讀根檔案系統下的可寫暫存配置。該映像預設將 `client_body_temp`、`proxy_temp` 等寫入 `/var/cache/nginx`（以及 PID 寫入 `/tmp/nginx.pid`）；若僅設 `read_only: true` 而未在 `compose.yaml` 掛載 `tmpfs`（`/tmp`、`/var/cache/nginx`）或在 `nginx.conf` 將所有 temp／pid 路徑導向 `/tmp`，容器在 T173 啟動即會因 `Read-only file system` 失敗。
- **發生條件**：執行 T168、T169 與 T173（`docker compose -f compose.yaml up -d`）時。
- **實際影響**：前端容器在 `read_only: true` 下無法啟動，或實作代理臨時放寬安全旗標。
- **證據**：`compose.yaml:18-20` 僅掛 `tmpfs: [/tmp]`；`tasks.md:1139`（T164）與 `:1171`（T169）要求「安全限制比照 calendar（`read_only`、`cap_drop: ALL`、`no-new-privileges`）」，但未提及 `/var/cache/nginx` 或 `nginx.conf` temp 路徑配置。
- **改善方向**：在 T164、T168、T169 明確要求 `compose.yaml` 的 `frontend` 掛載 `tmpfs`（`/tmp` 與 `/var/cache/nginx`，或將 `nginx.conf` 的 `*_temp_path` 與 `pid` 全數指向 `/tmp` 並掛載 `tmpfs: [/tmp]`），並於 T164 靜態檢查納入確認。

### SPEC-009 [P3] 第十三輪裁決後之少數文件標記與任務措辭殘留待同步

- **證據等級**：程式碼確認
- **類型**：建議
- **位置**：
  - `specs/002-bazi-chart/spec.md:7` 與 `specs/002-bazi-chart/plan.md:7`（仍標 `Draft（第十二輪裁決後）`，但 `spec.md:143` 已增「第十三輪」）
  - `specs/002-bazi-chart/tasks.md:1253`（人工核准表仍寫「T002：設計定案，並裁決 U-01～U-08」，與 `:48`「U-01～U-08 已於 2026-12-19 核准」未同步）
  - `specs/002-bazi-chart/tasks.md:339-349`（T039 同時建立合法 fixture 與 provenance 測試，但 T040 將 T039 列入 Red 確認清單，實務上該測試建完即為 Green）
  - `specs/002-bazi-chart/data-model.md:750-780`（§5 FR 追溯表漏列 `FR-052`）
  - `specs/002-bazi-chart/tasks.md:870`（T122 寫「把用到的圖檔（`gorge.png`、`brush.png`，以及 `lotus.svg` 原檔）一次性轉成 WebP」，實查 `preview/tang.css:5,53` 與 `preview/module.css:20` 確實僅用這三檔，但 `lotus.svg` 應保留 SVG 原檔而非轉 WebP）
- **對應規範**：憲法原則 I（文件一致性與可追溯）
- **描述**：上述五處為第十三輪裁決與 `tasks.md` 撰寫後的文字同步細節，不影響核心架構或計算規格，但會造成閱讀或執行時的小幅歧義。
- **發生條件**：閱讀設計文件或依 T040、T122 執行時。
- **實際影響**：低；T040 可能對 T039 無法觀測 Red 而困惑，T122 措辭可能誤將 `lotus.svg` 轉成點陣 WebP。
- **證據**：見「位置」所列逐行內容。
- **改善方向**：於設計定案修訂一併更新 `spec.md:7`、`plan.md:7` 至第十三輪（及本次審查修正）；同步 `tasks.md:1253` 為「確認 U-01～U-08 已補齊並裁決 T001 新發現」；T040 註明 T039 屬夾具結構自檢不要求 Red（或先測空清單）；`data-model.md` §5 補列 `FR-052`（N/A，測試治理）；T122 改寫為「將 `gorge.png`、`brush.png` 一次性轉成 WebP，連同 `lotus.svg` 原檔提交至 `frontend/public/art/`」。

## 4. 設計與規格審查明細

### 4.1 追溯表

#### A. FR-001～FR-069 追溯（全 69 條逐群核對）

| 需求 ID | 驗收條件（US 情境 / SC） | Plan / Research / Data Model / Contracts | Task ID | 狀態 |
|---|---|---|---|---|
| FR-001 | US1 #1、US4 #1、SC-008 | plan Summary、data-model §2.1、openapi `BaziChartRequest` | T045、T046、T095 | 完整 |
| FR-002 | US1 #1–#3、SC-001、SC-005 | plan R-02（OD-01）、data-model §2.4、python-interface §7 | T046、T051、T084、T095 | 完整 |
| FR-003 | US1 #5、US7 #9、#12、SC-005 | data-model §2.1、python-interface §3.1 | T035、T043、T046、T148 | 完整 |
| FR-004 | US5 #4、US7 #8、SC-008 | data-model §4、python-interface §3.3、R-12 | T038、T046、T137 | 完整 |
| FR-005 | US5 #5、SC-007、SC-015 | data-model §2.26 `BoundaryFlagExtension` | T052、T057、T136 | 完整 |
| FR-006～FR-007 | US1 #1–#4、SC-001、SC-003 | data-model §0、§2.6、§2.7 | T050、T051、T056 | 完整 |
| FR-008～FR-012 | US1 #1、US7 #4–#5、SC-001～SC-003 | data-model §1.1–§1.4、§2.8、§2.11、R-03、R-04 | T049、T050、T054–T056、T147、T153 | 契約缺 `year_xun` nullable（SPEC-001） |
| FR-013～FR-015 | US2 #3–#4、SC-001～SC-002 | data-model §2.9、§2.10、§2.12、R-03 | T059、T066 | 完整 |
| FR-016 | US2 #2、#5–#7、SC-002 | data-model §1.6、§2.13、R-10 | T060、T061、T067、T068（缺 `wu_wei_combination` 切換） | **缺**（見 SPEC-003） |
| FR-017～FR-018 | US2 #2、#5、#8、SC-002 | data-model §1.7、§2.13、§2.14、R-10 | T061、T068、T091 | 完整 |
| FR-019～FR-024 | US2 #1、#9–#14、US7 #2–#3、#7、#11、SC-001～002、SC-021 | data-model §1.8、§2.15 | T062、T063、T069、T070、T147、T154（缺 `day_only`；`include` 順序衝突） | **缺／衝突**（見 SPEC-003） |
| FR-025～FR-026 | US6 #1–#5、SC-013 | data-model §1.9、§2.16、§2.17 | T086、T087、T100、T101 | 完整 |
| FR-027 | US6 #1、#6–#19、SC-013 | data-model §1.10、§2.18–§2.20、R-11、R-14 | T088–T094、T100、T102–T104 | 完整 |
| FR-028～FR-033 | US3 #1–#6、#15–#17、US5 #6、#9、US7 #6、SC-002、SC-004～005 | data-model §1.11、§2.21–§2.22、R-02、R-07、R-08、python-interface §4.4、§7 | T013–T015、T018–T019、T072–T075、T078、T080–T082、T135、T142 | 契約缺 `DayunStep.stem_ten_god` nullable（SPEC-001）；SC-005 缺欄（SPEC-004） |
| FR-034～FR-036 | US3 #7–#14、US5 #1–#2、SC-014 | data-model §1.12–§1.14、§2.23、R-09、R-10 | T076、T077、T083、T135、T142、T160 | 契約缺 `LiunianEntry.stem_ten_god` nullable（SPEC-001） |
| FR-037～FR-038 | US5 #1、#3、SC-007 | data-model §0.2、§1.15–§1.16、§2.25、R-06 | T133、T141 | 契約與 FR-038 衝突（SPEC-001） |
| FR-039 | US5 #2、#6、#9、SC-007、SC-014 | data-model §2.24、R-02、R-06、R-07、python-interface §7.3 | T015、T016、T020、T134、T135、T142、T143 | 完整 |
| FR-040 | US7 #2–#8、#11、SC-002、SC-008 | data-model §1.18、§2.2、R-05 | T035、T043、T147–T149、T153、T154（缺 `wu_wei_combination=fire`、`sanhe_shensha_basis=day_only`） | **缺**（見 SPEC-003） |
| FR-041～FR-044 | US1 #5、SC-006、SC-013 | data-model §0.4、§2.3、§2.27、R-04 | T034、T036、T041、T043、T044、T050、T052、T056、T057、T083、T097、T098、T158 | 完整 |
| FR-045～FR-049 | US4 #4、US6 #14、SC-010、SC-020～021 | data-model §0.4、§1.17、R-11 | T034、T052、T057、T092、T098、T160、T177 | 完整 |
| FR-050～FR-051 | US4 #6–#7、US5 #4、SC-008、SC-009 | data-model §1.19、§4、R-05、R-12、R-21 | T025、T031、T035、T038、T042、T046、T047、T149、T161 | `test_errors_http.py` 遺漏行（SPEC-002） |
| FR-052 | SC-001、SC-003、SC-015 | plan Technical Context、R-13、R-18（data-model §5 **缺**） | T039、T107、T108、T144、T176 | data-model §5 漏列（SPEC-009） |
| FR-053～FR-054 | SC-008、SC-012 | python-interface §1–§5、openapi、R-01、R-12、R-17 | T022、T026、T027、T037、T038、T046、T047、T095、T096、T162 | 既有 001 測試衝突（SPEC-002）；契約 TID251 矛盾（SPEC-006） |
| FR-055～FR-069 | US4 #1–#11、US5 #7–#8、US7 #9–#10、SC-015～SC-021 | plan Frontend、data-model §2.28–§2.29、§3.2、R-15、R-16、R-18 | T006、T109–T132、T138、T139、T145、T150、T151、T155、T175 | US5／US7 fixture Red 順序（SPEC-005） |

#### B. SC-001～SC-021 與 7 個 User Story（87 個情境）覆蓋核對

- **SC-001～SC-021**：全 21 條皆列於 `tasks.md` SC 追溯表；唯 **SC-005**（≥50 個節交接）在 T075 漏驗「五行分佈」與「格局名稱」（見 `SPEC-004`），**SC-002** 在 T063 簡略漏明納音本自坐與詞館癸見壬戌（見 `SPEC-003`）。
- **7 個 User Story（共 87 情境）**：US1（5）、US2（14）、US3（17）、US4（11）、US5（9）、US6（19）、US7（12），總計 87 個情境全數對上測試任務；唯 US2 #12／#14 之「計入自坐」與 Phase 9 T154 順序衝突（見 `SPEC-003`）。

#### C. Owner Decisions（OD-01～OD-08）核准條件追溯核對

| OD | 核准狀態 | 對應 Tasks | 核對結果 |
|---|---|---|---|
| OD-01 | Approved 2026-12-19 | T012–T024、T029–T030、T048 | 驗收條目均有 task，但漏處理 `test_public_interface.py:66` 與 `scan_calendar_boundary`（SPEC-002） |
| OD-02 | Approved 2026-12-19 | T003–T009、T132、T165、T171、T174 | 兩份 lockfile 與 `schema.gen.ts` 雜湊實測與 `20261219-od-verification.md` 一致；`schema.gen.ts` 實測通過 `vue-tsc --strict --noUncheckedIndexedAccess --exactOptionalPropertyTypes` |
| OD-03 | Approved 2026-12-19 | T119、T120、T122、T175 | `preview/` 實際引用確為 `gorge.png`、`brush.png`、`lotus.svg`；僅 T122 `lotus.svg` 措辭微調（SPEC-009） |
| OD-04 | Approved 2026-12-19 | T162、T164、T168、T169、T173 | 映像 digest 鎖定完整；`read_only: true` 下 NGINX tmpfs 需求未明載（SPEC-008） |
| OD-05 | Approved 2026-12-19 | T073–T075、T081–T082、T135–T136、T142 | FR-029 秒差折算、先選節再捨入、`clock_local` 錨點與逐欄區間均完整對應 |
| OD-06 | 非阻擋 | T159、T167 | 涵蓋 SC-003 全欄（含流年干支），且 `THIRD_PARTY_NOTICES.md` 已存在於 `backend/tests/reference/fixtures/` |
| OD-07 | 非阻擋 | T010、T094、T165、T170 | 518,400 盤回歸、marker 與每週＋手動觸發完整對應 |
| OD-08 | Approved 2026-12-19 | T026–T027、T032–T033、T038、T162 | 雙向分桶與 4 KiB 完整對應，但漏授權更新 `test_config.py:274-276`（SPEC-002） |

### 4.2 文件一致性問題

1. **憲法合規核對（含 `NON-NEGOTIABLE` 與 Complexity Tracking）**：
   - **原則 II（確定性計算核心與解讀分離，NON-NEGOTIABLE）**：合規。全部計算於後端 `hbof.bazi.domain` 以整數精確運算執行，無 AI／LLM，前端僅代碼對照與顯示偏好，共用 001 單一曆法層（OD-01）。
   - **原則 V（測試先行與驗證誠信，NON-NEGOTIABLE）**：設計方向合規——所有核心領域與契約測試均排於實作前並要求留存 Red 紀錄；天文邊界與起運基準一律取 001 獨立 fixture `backend/tests/reference/fixtures/solar_terms.csv`（實查具 `rounded_minute_utc` 與 `rounding_ambiguous` 欄位）及測試端獨立折算函式，不由被測系統自算；SC-003 採獨立開放授權來源 `lunar_python` 涵蓋全欄。唯 `SPEC-002`（既有 001 測試改寫授權缺口）、`SPEC-004`（SC-005 漏欄）與 `SPEC-005`（US5／US7 fixture Red 順序）須於實作前補正。
   - **原則 VI（安全與倫理紅線，NON-NEGOTIABLE）**：合規。無自由文字輸入（所有請求欄位為結構化數值／布林／代碼，未知鍵拒收並以 `<unknown>` 遮蔽），不輸出解讀文字、旺衰、用神、喜忌或吉凶標籤，神煞固定附中性傳統文化說明，並以 SC-010、SC-020、SC-021 內容掃描自動把關。
   - **原則 VII（隱私與資訊安全，核心底線 NON-NEGOTIABLE）**：合規。無狀態、不落盤、不收緯度／姓名／地名、白名單日誌與金絲雀遮蔽測試（SC-009）、前端零瀏覽器儲存與零 URL／第三方外洩（SC-019）、CSP、限流分桶與嚴格 CORS 允許清單。
   - **Complexity Tracking 與 Owner Decisions**：`plan.md:300-308` Complexity Tracking 為 `（無）`，查核無實質憲章強制條款偏離（TS 6.0.3 與 SFC scoped CSS 均在憲法 `SHOULD` 工具鏈彈性內，清單外前端依賴已透過 OD-02 於 2026-12-19 取得負責人核准，OD-01～05、08 均具核准日期）。
2. **第十三輪 U-01～U-08 上游補齊查核**：
   - **U-01**：`research.md:122` 已統一為 `HOUR_PILLAR_UNDETERMINED`、`DAY_PILLAR_UNDETERMINED`（全文已無舊名）；`research.md:250` `diff_openapi` 行號已修正為 `:135`（實查 `backend/tests/contract/conftest.py:135` 相符）。✅
   - **U-02**：`research.md:247`（R-12）與 `tasks.md` T026、T032 已明訂非 `/api/v1/bazi/` 且非 `/healthz` 路徑沿用曆法桶並回 `CAL_RATE_LIMITED`。✅
   - **U-03**：`research.md:248` 與 T025 已補 `test_errors_http.py:141`，但**不完整**，遺漏同檔 `:139-140` 與 `:158-174`（見 `SPEC-002`）。⚠️
   - **U-04**：`research.md:248` 與 T024 已補 `test_contract_solar_terms.py:43-49` 與 `test_error_code_matrix.py:765-772` 改為 001 模組層比對（實查行號精確吻合）。✅
   - **U-05**：`research.md:336`（R-15）與 T122 已補本機 `cwebp` 轉檔與 provenance 要求。✅
   - **U-06**：`research.md:425`（R-20）與 T165、T171 已將 `backend/src/**` 加入 `frontend-ci.yml` paths（另見 `SPEC-007` 漏列工作流檔本身）。✅
   - **U-07**：T170 已納管更新 `.github/workflows/backend-ci.yml:10` 註解（實查第 10 行確為舊註解）。✅
   - **U-08**：`spec.md:143-145`（Clarifications 第十三輪）與 `spec.md:246`（US4 Why this priority）均已補齊 US4 依賴 US6；`tasks.md` Phase 3～9 確依 `US1 → US2 → US3 → US6 → US4 → US5 → US7` 排列。✅
3. **其餘跨文件不一致**：詳見 `SPEC-001`（`spec.md` vs `data-model.md`／`openapi.json`）、`SPEC-006`（`python-interface.md:9` vs `:12`／`plan.md`／`research.md`／`tasks.md`）、`SPEC-009`（文件輪次與小處標記）。

### 4.3 需求遺漏

- **部分命盤契約欄位缺口**：詳見 `SPEC-001`（`DATE_AMBIGUOUS_UNDER_DST` 下大運／流年十神及 `YEAR_PILLAR_UNDETERMINED` 下 `year_xun` 無法以 `null` 表示）。
- **流派設定覆蓋缺口**：詳見 `SPEC-003`（`wu_wei_combination=fire`、`sanhe_shensha_basis=day_only`，以及 SC-002 細項於 T063 的遺漏）。
- **SC-005 欄位覆蓋缺口**：詳見 `SPEC-004`（≥50 個節交接測試漏驗五行分佈與格局名稱）。

### 4.4 架構風險

- **001 既有測試與邊界整合**：詳見 `SPEC-002`（4 處既有 001 斷言必敗）與 `SPEC-006`（`TID251` 契約文字矛盾）。001 與 002 OpenAPI 契約的合併已以 Python 實測驗證：paths 無重疊（6 + 1 = 7），schemas 聯集 174 個，同名 36 個中僅 `ErrorCode`（21→25）與 `ErrorDetails` 相異，設計本身可行。
- **CI 與容器運行風險**：詳見 `SPEC-007`（`frontend-ci.yml` 自身不在 `paths` 內）與 `SPEC-008`（`nginxinc/nginx-unprivileged` 於 `read_only: true` 下的暫存掛載）。
- **天文邊界獨立性確認**：`tasks.md` T015、T075、T078、T136、T148、T159 均明確禁止使用被測系統自算基準，改以 001 獨立參考 fixture `solar_terms.csv` 與獨立折算函式／字面量驗證，架構無循環驗證風險。

### 4.5 Task 拆分問題

- **檔案路徑與工程目錄相容性**：經比對 `backend/`、`frontend/`、`.github/workflows/`、`compose.yaml`、`preview/`，既有檔案路徑（`conftest.py`、`test_architecture_boundaries.py`、`test_errors_http.py`、`test_config.py`、`rate_limit.py`、`config.py`、`main.py`、`THIRD_PARTY_NOTICES.md`、`solar_terms.csv`、`preview/tang.css`、`preview/module.css`、`preview/art/{gorge.png,brush.png,lotus.svg}`、`frontend/pnpm-workspace.yaml`、`frontend/tools/openapi/`）皆存在且與 `plan.md` 結構一致。
- **`[P]` 平行標記查核**：逐 Phase 掃描所有 `[P]` 任務的目標檔案，同一可平行批次內無同檔寫入衝突（Phase 2 的 `T022`/`T029` 與 `T023`/`T030` 分屬 T028 Red Gate 前後，不屬同一平行批次；US3 `dayun.py`、US6 `cong_huaqi.py` 連續修改均正確未標 `[P]`）。
- **順序與紅燈關卡問題**：詳見 `SPEC-002`（T021／T048 死結）、`SPEC-003`（`shensha_self_seat=include` 跨 Phase 4／9 矛盾）、`SPEC-005`（Phase 8／9 UI fixture 匯出晚於元件測試 Red Gate）、`SPEC-009`（T039／T040）。

### 4.6 具體改善建議

建議依下列優先順序於 T002 設計定案前修正，再進行快速複審或由負責人核准進入 Phase 1：

1. **優先修契約與模型（解 `SPEC-001`）**：將 `DayunStep.stem_ten_god`、`LiunianEntry.stem_ten_god`、`VoidResult.year_xun`、`InVoid.year_xun` 改為 nullable，重跑 `gen:api` 更新 `frontend/src/api/schema.gen.ts` 並同步 T003 雜湊值。
2. **補齊 001 既有測試調整清單並請負責人核准（解 `SPEC-002`）**：將 `test_public_interface.py:66`、`test_errors_http.py:139-140,158-174`、`test_config.py:274-276` 與 `test_architecture_boundaries.py:192-204` 納入核准項目，同步更新 R-02／R-12 與 T013、T021、T022、T025、T027、T029、T048。
3. **補齊 FR-040 缺漏設定並整理 `tasks.md` 關卡順序（解 `SPEC-003`、`SPEC-004`、`SPEC-005`）**：補入 `wu_wei_combination=fire`、`sanhe_shensha_basis=day_only` 與 T063 細項；統一 `shensha_self_seat=include` 實作 Phase；為 SC-005 補回五行分佈與格局名稱；將 Phase 8／9 拆成「後端 Green → fixture 匯出 → 前端 Red → 前端 Green」。
4. **同步契約、CI、容器與措辭（解 `SPEC-006`、`SPEC-007`、`SPEC-008`、`SPEC-009`）**：統一 `python-interface.md:9` 的 `TID251` 說明；於 `frontend-ci.yml` `paths` 加入自身與後端鎖檔；明訂唯讀 NGINX `tmpfs`／temp 路徑；清理第十三輪狀態字樣與 T039／T122／`data-model.md` §5 細節。

## 5. 執行紀錄

| 指令 | 結束代碼 | 結果摘要 |
|---|---|---|
| `git rev-parse HEAD; git status --short` | 0 | HEAD `aca85050d2441ead3fabdfbea61f3238abb0d621`，工作目錄乾淨無未提交變更 |
| Python 唯讀腳本比對 001 與 002 `contracts/openapi.json` | 0 | 路徑 6 vs 1 無重疊；schema 44 vs 166，同名 36 個，僅 `ErrorCode`（21→25）與 `ErrorDetails` 相異 |
| Python 唯讀腳本檢核 002 `openapi.json` 關鍵 schema 與列舉 | 0 | 確認 `DayunStep.stem_ten_god`（:5479）、`LiunianEntry.stem_ten_god`（:5699）、`VoidResult.year_xun`（:3814）、`InVoid.year_xun`（:3407）均無 `null` |
| Python 唯讀腳本檢核 `spec.md`／`data-model.md`／`tasks.md` 編號與追溯 | 0 | FR 69、SC 21、US1–7 共 87 情境、T001–T180 連續無缺號；`data-model.md` §5 漏列 FR-052；`tasks.md` 缺 `wu_wei_combination` 與 `sanhe_shensha_basis=day_only` |
| Python 唯讀腳本掃描 `tasks.md` 各 Phase `[P]` 任務同檔碰撞 | 0 | 同一平行批次內無同檔碰撞（`T022`/`T029`、`T023`/`T030` 跨 T028 Red Gate） |
| Python 唯讀腳本掃描 `backend/tests/` 既有 001 斷言 | 0 | 確認 `test_public_interface.py:66`（`== 41`）、`test_errors_http.py:139-141,158-174`、`test_config.py:274-276`、`test_architecture_boundaries.py:196-200` |
| `Get-FileHash frontend\pnpm-lock.yaml, frontend\tools\openapi\pnpm-lock.yaml, frontend\src\api\schema.gen.ts -Algorithm SHA256` | 0 | 三檔雜湊與 `reviews/20261219-od-verification.md` 與 `tasks.md` T003 完全相符 |
| `corepack.cmd pnpm exec vue-tsc --ignoreConfig --noEmit --strict --noUncheckedIndexedAccess --exactOptionalPropertyTypes --target es2022 --module preserve src/api/schema.gen.ts`（於 `frontend/`） | 0 | 現行 `schema.gen.ts` 在 T005 嚴格設定下通過編譯 |
| `Select-String` 掃描 `preview/` CSS／TS／HTML 圖檔引用 | 0 | 確認八字頁樣式（`tang.css`、`module.css`）引用 `art/lotus.svg`、`art/brush.png`、`art/gorge.png` |

## 6. 需要人工確認（待專案負責人於 T002 決策清單）

以下項目須請專案負責人於 T002 裁決，修正完成後方可凍結設計並進入 Phase 1：

1. **【P1 / SPEC-001】核准修改 002 契約與資料模型之 nullable 定義**：是否同意將 `DayunStep.stem_ten_god`、`LiunianEntry.stem_ten_god`、`VoidResult.year_xun`、`InVoid.year_xun` 改為 nullable 以滿足 FR-038／US5 #3，並隨之重跑 `gen:api` 更新 `frontend/src/api/schema.gen.ts` 與 T003 預期雜湊值？
2. **【P1 / SPEC-002】核准 4 處 001 既有測試的擴充性調整（比照 U-03／U-04）**：是否同意於對應任務中調整以下 001 測試（均維持既有 001 斷言集合不減、僅新增 002 擴充），並同步修正 T021／T048「零修改」條文？
   - `backend/tests/unit/calendar/test_public_interface.py:66`（41 匯出保留＋OD-01 新增 4 匯出＝45）。
   - `backend/tests/unit/shared/test_errors_http.py:139-140,158-174`（001 的 21 碼與 schema 改以全站 25 碼＋001 子集 21 碼不變雙重驗證）。
   - `backend/tests/unit/shared/test_config.py:274-276`（保留 `CALENDAR_API_PREFIX` 4 KiB 覆寫＋新增 `BAZI_API_PREFIX` 4 KiB 覆寫）。
   - `backend/tests/unit/test_architecture_boundaries.py:192-204`（`scan_calendar_boundary` 明確放行 `(hbof.bazi.api.*, hbof.calendar.api.schemas)` 唯一配對，`CALENDAR_API_IMPORTERS` 維持 `{"hbof.main"}`）。
3. **【P1 / SPEC-003】確認 `shensha_self_seat=include` 的實作 Phase 歸屬與補齊 FR-040 缺漏任務**：建議將 `shensha_self_seat=include` 保留在 Phase 4 T070 實作（以維持 US2 #12／#14 獨立完整，並於 Phase 9 RED GATE 標註為回歸驗證），並於 Phase 9 補入 `wu_wei_combination=fire` 與 `sanhe_shensha_basis=day_only` 的測試與實作任務；請確認是否採行。
4. **【P2 / SPEC-004～SPEC-008】確認其餘設計與 `tasks.md` 修正**：包含 SC-005 補驗五行分佈與格局名稱、Phase 8／9 拆為兩段式 Red/Green 讓 UI fixture 先匯出、`contracts/python-interface.md:9` 統一 `TID251` 說明、`frontend-ci.yml` `paths` 加入工作流檔本身（及是否納入 `backend/uv.lock`／`backend/pyproject.toml`）、以及唯讀 NGINX 容器之 `tmpfs`／temp 路徑規定。
5. **【流程建議】建立長期專案審查設定檔**：本專案目前尚無 `docs/review-profile.md`（或 `.review-profile.md`），建議於適當時機依 `sdd-review` 範本建立，以統一後續 `code`／`qa`／`coordinator` 審查的檔案路徑、指令與禁止清單。
