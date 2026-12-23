# spec 審查報告：002-bazi-chart（八字命盤）— 設計定案複審（第二輪）

## 1. 審查資訊

| 項目 | 內容 |
|---|---|
| 角色 | `spec`（依 `tasks.md` T001，目前尚無任何已完成 task，執行設計定案前獨立複審） |
| 審查 agent | Google Antigravity（Gemini 2.5 / Gemini Neon High） |
| skill 版本 | `sdd-review 1.0.0` |
| 專案設定檔 | 無（`docs/review-profile.md` 與 `.review-profile.md` 皆不存在），暫用設定沿用首輪並摘列於下 |
| 日期 | 2026-12-19 |
| Feature | `specs/002-bazi-chart/`（對照 `specs/001-calendar-foundation/`、`frontend/src/api/schema.gen.ts`、`backend/src/`、`backend/tests/`、`compose.yaml`） |
| Commit | `2be4a9bb15501882ac29273ed336b30f97a4977f`；未提交變更：無（`git status --short` 為空） |
| 比較基準 | `aca85050d2441ead3fabdfbea61f3238abb0d621..2be4a9bb15501882ac29273ed336b30f97a4977f`（首輪審查後之修正 diff，另全套核對設計文件與既有程式碼） |
| 涵蓋 task | 執行 T001 複審（審查重排後 T001–T187 全數規劃與設計文件；已完成 task：無） |
| 不在範圍 | 002 程式碼實作審查（尚未實作）、後端／前端完整測試執行與 E2E 實測、Docker 映像建置與 Trivy 掃描、正式部署 |
| 上一輪報告 | `specs/002-bazi-chart/reviews/20261219-design-freeze-spec-review.md`（結論 FAIL，SPEC-001～SPEC-009） |

**暫用審查設定（依 `project-profile-template.md` 整理）**：
- **框架與技術棧**：GitHub Spec Kit（`.specify/`）；後端 Python 3.14 / FastAPI（Modular Monolith，uv），前端 Vue 3 / TypeScript 6.0.3 / Pinia / Vite（pnpm），報告語言 `zh-TW`（保留 RFC 2119 關鍵字與程式碼識別字）。
- **必讀與權威順序**：`AGENTS.md` → `.specify/memory/constitution.md`（v2.0.1，最高權威）→ `專案素材/ba-zi-kai-fa-zi-liao-gui-ge-shu.md`（v2.4.6）與 `專案素材/li-fa-he-xin.md` → `specs/001-calendar-foundation/` → `specs/002-bazi-chart/` 全套設計文件。
- **Constitution 重點**：`NON-NEGOTIABLE` 條款（原則 II 確定性計算與後端專責、原則 V 紅燈先行與獨立外部來源驗證、原則 VI 安全與倫理紅線、原則 VII 核心隱私安全底線），以及 Complexity Tracking 核准門檻與兩道獨立審查關卡。
- **可執行與禁止操作**：僅執行唯讀查詢、唯讀比對腳本、隔離型別檢查與暫存目錄型別重建驗證；禁止修改任何非本報告檔案、禁止任何變更 repo 狀態之 git 指令、禁止安裝套件或存取網路。

## 2. 審查摘要

本次針對 commit `2be4a9b`（對照首輪基準 `aca8505`）進行設計定案第二輪獨立 `spec` 複審，逐條核驗首輪報告 `SPEC-001`～`SPEC-009` 的落實情形，並對重排後的 187 項任務（`T001`–`T187`）、OpenAPI 契約、`data-model.md`、`frontend/src/api/schema.gen.ts`、FR／SC／US／OD 追溯與 `[P]` 平行標記執行回歸審查。首輪 9 項問題中有 **8 項已完整修正**（`SPEC-001`、`SPEC-003`～`SPEC-009`），`frontend/src/api/schema.gen.ts` 經實測以 `openapi-typescript 7.13.0` 重建逐位元吻合且通過嚴格 `vue-tsc`，`tasks.md` 重排對照與 `[P]` 批次亦無漏號或同檔寫入衝突。唯獨 **`SPEC-002` 屬部分修正**：上游 `research.md:251` 與 `contracts/openapi.json:382–408` 已正確定案，但 `tasks.md:251`（T026）將 `test_errors_http.py:139–140` 的改寫條件誤寫為「001 契約的 21 碼是全集的**前 21 碼**」，與 002 契約把 4 個 `BAZI_*` 排於 `CAL_*` 與 `API_*` 之間的實際順序互相矛盾（新發現 **`SPEC-010` [P2]**），另檢出 1 項低影響措辭／行號漂移（**`SPEC-011` [P3]**）。本次無 P0／P1 阻擋項，建議專案負責人於修正 `tasks.md:251` 這一處文件不一致後即可於 T002 核准設計定案，無須重啟第三輪全套審查。

**結論：PASS WITH WARNINGS**

| P0 | P1 | P2 | P3 | 待確認 |
|---|---|---|---|---|
| 0 | 0 | 1 | 1 | 0 |

### 2.1 首輪問題（SPEC-001～SPEC-009）逐條驗證

| 編號（首輪等級） | 驗證狀態 | 修正位置與實測證據 | 備註 |
|---|---|---|---|
| `SPEC-001` [P1] | **已修正** | `contracts/openapi.json:3409–3417`（`InVoid.year_xun`）、`:3821–3829`（`VoidResult.year_xun`）、`:5493–5501`（`DayunStep.stem_ten_god`）、`:5720–5728`（`LiunianEntry.stem_ten_god`）均改為 `anyOf`＋`null` 且保留 `required`；`data-model.md:38–39,401,440,630–631,648–649`、`research.md:126`、`spec.md:151` 同步；`frontend/src/api/schema.gen.ts:960,1043,1398,1441` 均為 `\| null`，且實測 `openapi-typescript` 重建 SHA-256 為 `DC90F53246322933605B3E4ECB55A3EBF51B01DE0915B312673BCBA2C030239B`（與 `tasks.md` T003 及檔案本身完全相符），通過嚴格 `vue-tsc`；`tasks.md` T135／T139 已補齊對應斷言。 | 001 與 002 合併檢查仍為 36 同名 schema、僅 `ErrorCode` 與 `ErrorDetails` 相異。 |
| `SPEC-002` [P1] | **部分修正** | 四處 001 既有測試之擴充授權已記入 `spec.md:152`、`research.md:30,57,251` 與 `tasks.md` T013／T014（新增）／T018／T022／T023／T026／T028／T030／T049；T022（`:195`）與 T049（`:393`）「零修改」死結條文亦已改為僅允許已核准之擴充改寫。**但** `tasks.md:251`（T026）對 `test_errors_http.py:139–140` 寫成「001 契約的 21 碼（順序與值）**是全集的前 21 碼**且不變」，與同句「全集 25 碼與 002 契約的 `ErrorCode.enum` 相同」數學矛盾（見 **`SPEC-010`**）。 | 其餘三處（`test_public_interface.py`、`test_config.py`、`test_architecture_boundaries.py`）均已正確修正。 |
| `SPEC-003` [P1] | **已修正** | `shensha_self_seat=include` 移入 Phase 4 US2 實作（`tasks.md` T063 `:492`、T064 `:502,504`、T071 `:529`），Phase 9 RED GATE（`:1071`）明列為回歸驗證且 T156（`:1110`）不再重複實作；T064（`:500–505`）補明 US2 #11 納音本學堂／詞館、US2 #12 年柱辛巳自坐學堂（納音本）與 SC-002 整柱本詞館「癸見壬戌」；Phase 9 補入 `sanhe_shensha_basis=day_only`（T151 `:1086`、T156 `:1109`）與 `wu_wei_combination=fire`（T151 `:1087`、新增 T157 `:1112–1114`）；`spec.md:153–154` 與 FR-016／FR-040／SC-002 追溯同步。 | 無跨 Phase Red/Green 衝突。 |
| `SPEC-004` [P2] | **已修正** | `tasks.md` Phase 5 T076（`:590–592`）補入 ≥50 個節交接之「五行分佈」獨立計分函式斷言（不 import `hbof.bazi`）；Phase 6 新增 T096（`:723–726`）補驗 ≥50 個節交接之「格局名稱」（以 T087 字面量名稱表與獨立藏干表推得）；FR-025、FR-026 與 SC-005 追溯表皆已納入 T096。 | 符合憲法原則 V 禁止循環驗證。 |
| `SPEC-005` [P2] | **已修正** | `tasks.md` Phase 8 拆為 `8A. 後端`（T135–T139 → T140 Red → T141–T143 → T144 Green）與 `8B. UI fixture 與頁面`（T145 匯出＋漂移檢查 → T146–T147 → T148 Red 含 `Undetermined.vue` 空殼 → T149 → T150 Green）；Phase 9 同理拆為 `9A. 後端`（T151–T153 → T154 Red → T155–T157 → T158 Green）與 `9B. UI fixture 與頁面`（T159 匯出 → T160–T161 → T162 Red → T163 → T164 Green）；Red／Green 紀錄表（`:1612–1615`）與 Dependencies／Parallel Example 同步。 | 前端 Red 皆於 fixture 匯出後執行，不會因缺檔觸發載入錯誤。 |
| `SPEC-006` [P2] | **已修正** | `contracts/python-interface.md:9` 已改寫為「`hbof.bazi.*` 內部路徑的禁令由 AST 匯入邊界測試強制執行；Ruff `TID251`（`banned-api`）維持只對 001 內部子模組的禁令」，與同檔 `:12`、`plan.md:210`、`research.md:24` 及 `tasks.md` T030（`:283`）完全一致。 | 無契約自相矛盾。 |
| `SPEC-007` [P2] | **已修正** | `research.md:428`（R-20）、`tasks.md` T172（`:1230`）、T178（`:1259`）與 `spec.md:155` 均已將 `.github/workflows/frontend-ci.yml`、`backend/pyproject.toml`、`backend/uv.lock` 加入 `frontend-ci.yml` 的 `paths` 觸發清單。 | PR 修改 CI 工作流或後端依賴鎖檔皆會自我觸發驗證。 |
| `SPEC-008` [P2→P3] | **已修正** | 經獨立查核，`nginxinc/nginx-unprivileged` 映像主設定確已將 `pid` 與各 `*_temp_path` 置於 `/tmp`，但唯讀根目錄下仍須明確掛載 `tmpfs: [/tmp]` 且不得覆蓋主 `nginx.conf`（或覆蓋時維持指向 `/tmp`）。`research.md:388`（R-17）與 `tasks.md` T171（`:1214–1219`）、T175（`:1249`）、T176（`:1251`）、T180（`:1264`）已完整納入靜態檢查與 `docker compose up -d` 啟動驗證。 | 主代理降為 P3 之技術理由合理，且修正已涵蓋靜態＋實測雙重把關。 |
| `SPEC-009` [P3] | **已修正** | `spec.md:7` 與 `plan.md:7` 更新至第十四輪；`tasks.md` T002（`:49–50`）與人工核准表（`:1301`）同步；T041（`:365`）註明 T040 provenance 自檢不要求 Red；`data-model.md:783`（§5）補列 `FR-052`（引用重排後 T040、T109、T110）；T124（`:889`）改為僅將 `gorge.png`、`brush.png` 轉 WebP、`lotus.svg` 保留原 SVG。 | 五項細節全數落實。 |

## 3. 問題清單

### SPEC-010 [P2] `tasks.md` T026 要求 001 的 21 個 `ErrorCode`「是全集的前 21 碼」，與 `002/contracts/openapi.json` 實際順序及 `research.md` R-12 互相矛盾

- **證據等級**：程式碼確認
- **類型**：缺陷
- **位置**：
  - `specs/002-bazi-chart/tasks.md:251`（T026）
  - `specs/002-bazi-chart/research.md:251`（R-12）
  - `specs/001-calendar-foundation/contracts/openapi.json:733–755`（001 `ErrorCode.enum`）
  - `specs/002-bazi-chart/contracts/openapi.json:382–408`（002 `ErrorCode.enum`）
  - `backend/tests/contract/conftest.py:124–132`（`_diff_values` 逐索引比對陣列順序）
- **對應規範**：憲法原則 I（上下游文件一致）、憲法原則 V（不得擅自修改測試預期值）、SPEC-002、R-12
- **描述**：`tasks.md:251`（T026）指示將 `backend/tests/unit/shared/test_errors_http.py:139–140` 改寫為：「001 契約的 21 碼（順序與值）**是全集的前 21 碼**且不變，全集 25 碼與 002 契約的 `ErrorCode.enum` 相同」。然而實查兩份 OpenAPI 契約：
  - 001 `ErrorCode.enum` 共 21 碼，順序為 13 個 `CAL_*`（索引 0–12）接 8 個 `API_*`（索引 13–20）。
  - 002 `ErrorCode.enum` 共 25 碼，將 4 個 `BAZI_*` 插入於 `CAL_*` 與 `API_*` 之間（索引 13–16），8 個 `API_*` 位於索引 17–24。
  因此 002 `ErrorCode.enum[:21]` 包含 `BAZI_*` 並遺漏最後 4 個 `API_*`，**不可能**等於 001 的 21 碼；001 的 21 碼實際上是以**保序子序列（子集）**存在於全集中（`[c for c in ec2 if c in ec1] == ec1` 為 `True`，`ec2[:21] == ec1` 為 `False`）。又因 `backend/tests/contract/conftest.py:124–132` 的 `diff_openapi` 嚴格逐索引比對 `enum` 陣列，`shared.errors.ErrorCode` 必須依 002 契約順序排列才能通過 T025 全站契約比對。上游 `research.md:251` 原文寫「001 子集 21 碼（順序與值）……以 001 契約斷言其為全集的子集」與 `spec.md:152` 皆正確，係 `tasks.md:251` 轉寫時誤將「子集」收窄為「前 21 碼」。
- **發生條件**：實作代理依 `tasks.md` 執行 Phase 2B T026、T032 與 T049 時。
- **實際影響**：若照 `tasks.md:251` 字面實作 `test_errors_http.py`，同一函式內兩項斷言（「前 21 碼等於 001 契約」與「全集 25 碼等於 002 契約」）在數學上無法同時通過，將在 T049 造成無解失敗，或迫使實作代理停工回報。
- **證據**：
  - `tasks.md:251`：「第 139–140 行以 001 契約比對整個 `ErrorCode`：改為 001 契約的 21 碼（順序與值）是全集的前 21 碼且不變，全集 25 碼與 002 契約的 `ErrorCode.enum` 相同。」
  - `specs/002-bazi-chart/contracts/openapi.json:396–400`：索引 13–16 為 `"BAZI_GENDER_REQUIRED"`、`"BAZI_GENDER_INVALID"`、`"BAZI_UNKNOWN_RULE_SETTING"`、`"BAZI_RATE_LIMITED"`，其後 `:401–408` 才是 `"API_REQUEST_MALFORMED"`～`"API_SERVICE_UNAVAILABLE"`。
  - Python 實測結果：`001 subsequence in 002 (preserving order): True`；`001 prefix match in 002 (first 21): False`。
- **改善方向**：將 `tasks.md:251` 的「是全集的前 21 碼且不變」改為「以保序子序列（子集）保留於全集中且不變（濾出全集中屬於 001 契約的 21 碼，順序與值等於 001 契約）」，與 `research.md:251` 及 `002/contracts/openapi.json` 一致。

### SPEC-011 [P3] `tasks.md` T032 漏註 `_MESSAGES` 及三處檔案行號引用因修訂漂移

- **證據等級**：程式碼確認
- **類型**：建議
- **位置**：
  - `specs/002-bazi-chart/tasks.md:289`（T032）對照 `backend/src/hbof/shared/errors.py:98` 與 `backend/tests/unit/shared/test_errors_http.py:150–156`
  - `specs/002-bazi-chart/tasks.md:660`（Phase 6 排程說明）對照 `specs/002-bazi-chart/contracts/openapi.json:5760–5778` 與 `specs/002-bazi-chart/data-model.md:377`
  - `specs/002-bazi-chart/research.md:57`、`specs/002-bazi-chart/tasks.md:130,133,1685` 對照 `backend/tests/unit/calendar/test_public_interface.py:67`
- **對應規範**：憲法原則 I（文件可追溯與精確性）
- **描述**：
  1. `tasks.md:289`（T032）只寫「在 `backend/src/hbof/shared/errors.py` 的 `ErrorCode` 新增 4 個 `BAZI_*`，並加入狀態對應」，未提及同檔固定開發者訊息對照表 `_MESSAGES`（`test_errors_http.py:150–156` 會遍歷全部 `ErrorCode` 呼叫 `message_for(code)`，遺漏將觸發 `KeyError`）。
  2. `tasks.md:660`（Phase 6 排程說明）引用 `contracts/openapi.json:5745` 與 `data-model.md:376`，因 `2be4a9b` 在上游插入內容，實際位置已分別移至 `contracts/openapi.json:5760–5778`（`"geju"` 位於 `:5773`）與 `data-model.md:377`（`:376` 現為 `shensha`）。
  3. `research.md:57` 與 `tasks.md:130,133,1685` 引用 `test_public_interface.py:66`，實際斷言 `assert len(names) == len(set(names)) == 41` 位於第 **67** 行（第 66 行為 `names = _contract_exports()`；此 1 行偏差係沿用首輪報告）。
- **發生條件**：實作代理依 T032 改動 `errors.py` 或依行號查閱契約／測試檔時。
- **實際影響**：極低；T032 遺漏 `_MESSAGES` 會立即被既有 `test_errors_http.py` 攔截，行號偏差僅輕微影響人工查閱效率。
- **證據**：實查 `test_errors_http.py:150–156`、`test_public_interface.py:66–67`、`contracts/openapi.json:5756–5778`、`data-model.md:376–377`。
- **改善方向**：於 `tasks.md:289`（T032）補上「並加入狀態對應（`_STATUS`）與固定英文開發者訊息（`_MESSAGES`）」；將 `tasks.md:660` 的行號更新為 `contracts/openapi.json:5760–5778`（`:5773`）與 `data-model.md:377`；將 `test_public_interface.py:66` 統一更正為 `:67`。

## 4. 設計與規格審查明細

### 4.1 追溯表

#### A. FR-001～FR-069 追溯核對（第二輪重排後 T001–T187）

經 Python 唯讀腳本逐條比對 `tasks.md` 與 `data-model.md` §5，全 69 條需求（`FR-001`～`FR-069`）覆蓋率為 **69 / 69（100%）**；相較首輪修正的項目核對如下：

| 需求 ID | 首輪問題 | 第二輪修正後 Task ID | 狀態 |
|---|---|---|---|
| FR-008～FR-012 | `year_xun` 不可為 null（SPEC-001） | T050、T051、T055–T057、T135、T151、T155 | 完整 |
| FR-016 | 缺 `wu_wei_combination=fire`（SPEC-003） | T061、T062、T068、T069、T151、T157 | 完整 |
| FR-019～FR-024 | 缺 `sanhe_shensha_basis=day_only`、`include` 跨 Phase 衝突、T063 漏細項（SPEC-003） | T063、T064、T070、T071、T151、T156 | 完整 |
| FR-025～FR-026 | SC-005 漏格局名稱（SPEC-004） | T087、T088、T096、T102、T103 | 完整 |
| FR-028～FR-036 | `DayunStep`／`LiunianEntry.stem_ten_god` 不可為 null（SPEC-001）；SC-005 漏五行（SPEC-004） | T013–T016、T019、T057、T073–T078、T081–T084、T137、T139、T142、T167 | 完整 |
| FR-037～FR-038 | 部分命盤十神契約衝突（SPEC-001） | T135、T139、T141、T142 | 完整 |
| FR-040 | 缺 2 項設定值（SPEC-003） | T036、T044、T063、T064、T071、T151～T153、T155、T156、T157 | 完整 |
| FR-050～FR-051 | `test_errors_http.py` 遺漏行（SPEC-002） | T026、T032、T036、T039、T043、T047、T048、T153、T168 | T026「前 21 碼」矛盾（**SPEC-010**） |
| FR-052 | `data-model.md` §5 漏列（SPEC-009） | T040、T109、T110、T145、T183（`data-model.md:783` 已補列） | 完整 |
| FR-053～FR-054 | 既有 001 測試衝突（SPEC-002）；契約 `TID251` 矛盾（SPEC-006） | T023、T027、T028、T038、T039、T047、T048、T097、T098、T169 | 完整 |
| FR-055～FR-069 | US5／US7 fixture Red 順序（SPEC-005） | T006、T111～T133、T145～T149、T159～T163、T182 | 完整 |

#### B. SC-001～SC-021、87 個驗收情境與 OD-01～OD-08 核對

- **SC-001～SC-021**：**21 / 21（100%）** 全數對應重排後有效任務；`SC-002` 已納入 T071，`SC-005` 已納入 T076（五行分佈）與 T096（格局名稱），`SC-007` 已納入 T139。
- **7 個 User Story（87 個情境）**：全數對上重排後任務；US2 #12、#14 明確標註 `T064（含計入自坐）`，US7 #3 標註 `T063、T151`，與 Phase 4 實作＋Phase 9 回歸完全一致。
- **OD-01～OD-08**：全部驗收條件對上重排後任務，且 OD-01、OD-04、OD-08 均已同步 SPEC-002 與 SPEC-008 的補充條目。

### 4.2 文件一致性問題

1. **`spec.md` 第十四輪 Clarifications 與下游文件比對**：
   - `spec.md:7` 與 `:147–155` 所載 SPEC-001～009 裁決要點，與 `plan.md:7`、`research.md`（R-01、R-02、R-06、R-12、R-17、R-20）、`data-model.md`（§0.2、§2.7、§2.11、§2.22、§2.23、§5）、`contracts/openapi.json`、`contracts/python-interface.md` §1、`frontend/src/api/schema.gen.ts` 全部一致；唯 `tasks.md:251`（T026）對 `ErrorCode` 21 碼順序的轉寫引入局部矛盾（見 **`SPEC-010`**）。
2. **OpenAPI 與 `data-model.md`、`frontend/src/api/schema.gen.ts` 一致性**：
   - 001 與 002 `contracts/openapi.json` 合併檢查：paths 無重疊（6 + 1 = 7）；schemas 聯集 174 個（44 vs 166，同名 36 個），僅 `ErrorCode`（21 → 25）與 `ErrorDetails`（僅 `description` 擴充，7 個 property 定義完全一致）相異。
   - `BaziChart` 及其全部核心子 schema（`Pillars`、`PillarDetail`、`HiddenStem`、`InVoid`、`VoidResult`、`DayunStep`、`LiunianEntry`、`LiunianSegment` 等）之 nullability 與 `data-model.md` 逐欄相符，日柱／年柱／時柱不可判定情境已無剩餘契約缺口。
   - `frontend/src/api/schema.gen.ts` 經 `openapi-typescript 7.13.0` 實測重建，輸出與版控檔 SHA-256 逐位元一致（`DC90F53246322933605B3E4ECB55A3EBF51B01DE0915B312673BCBA2C030239B`），且通過 `vue-tsc --strict --noUncheckedIndexedAccess --exactOptionalPropertyTypes`。
3. **既有 001 測試全面掃描（防遺漏檢查）**：
   - 重新掃描 `backend/tests/` 全目錄涉及 `load_contract`、`body_limit_overrides`、`ErrorCode`、`CALENDAR_API_IMPORTERS`、`.openapi()`、`41`、`21` 之檔案：確認除 `test_public_interface.py`、`test_errors_http.py`、`test_config.py`、`test_architecture_boundaries.py`、`test_contract_solar_terms.py`、`test_error_code_matrix.py` 等已納管項目外，其餘測試（如 `test_contract_lunar.py:66` 僅核對自身 3 個 `operationId`）均不受 002 擴充影響。
4. **其餘輕微漂移**：見 **`SPEC-011`**（T032 漏註 `_MESSAGES`、3 處行號引用）。

### 4.3 需求遺漏

本次複審未發現新的功能需求、驗收條件或流派設定遺漏。首輪指出的 `DayunStep`／`LiunianEntry.stem_ten_god`、`VoidResult`／`InVoid.year_xun`、`wu_wei_combination=fire`、`sanhe_shensha_basis=day_only`、SC-005 五行分佈與格局名稱、以及 `data-model.md` §5 `FR-052` 均已補齊。

### 4.4 架構風險

本次複審未發現新增架構風險或憲法 `NON-NEGOTIABLE` 違反事項：
- 001 與 002 OpenAPI 嚴格合併、AST 匯入邊界（唯一配對 `(hbof.bazi.api.*, hbof.calendar.api.schemas)`）與 Ruff `TID251` 分工已於各文件一致。
- `frontend-ci.yml` 已補入自身工作流與後端依賴鎖檔至觸發路徑；唯讀 NGINX 容器已明定 `tmpfs: [/tmp]`、不覆蓋主設定與啟動驗證。

### 4.5 Task 拆分問題

針對 `2be4a9b` 將 `tasks.md` 由 180 項重排為 187 項（`T001`–`T187`）執行全面自動化檢核：
1. **編號連續性與舊新對照表**：`T001`–`T187` 連續無跳號、無重複、均為未勾選狀態；比對 `git show aca8505:specs/002-bazi-chart/tasks.md` 驗證末節舊新編號對照表，180 項舊任務一對一完整映射至對應新任務（語意檢查 0 錯位），新增 7 項（`T014`、`T096`、`T140`、`T144`、`T154`、`T157`、`T158`）皆與對照說明吻合。
2. **內部與跨檔 `T###` 引用**：逐條檢查 `tasks.md` 全文（含任務本體、Dependencies、Parallel Example、人工核准表、FR／SC／OD／US／Edge Cases 追溯表、Red／Green 紀錄表、U-01～U-08 紀錄表）與 `data-model.md:783`、`spec.md:7,149` 之所有 `T###` 引用，全部指向重排後的正確任務，未發現殘留舊編號。
3. **Red／Green 順序與 `[P]` 平行標記**：
   - Red／Green 紀錄表 15 列全數對齊正確的 Red 與 Green 任務（含新增的 US5 後端 `T140`/`T144`、US5 前端 `T148`/`T150`、US7 後端 `T154`/`T158`、US7 前端 `T162`/`T164`）。
   - 逐 Phase／子階段掃描所有 `[P]` 平行批次之目標檔案，**0 件同檔寫入碰撞**。
4. **唯一待修任務缺陷**：T026（`tasks.md:251`）的 `ErrorCode`「前 21 碼」斷言自相矛盾（見 **`SPEC-010`**），以及 T032 漏註 `_MESSAGES` 與兩處行號引用（見 **`SPEC-011`**）。

### 4.6 具體改善建議

1. **修正 `SPEC-010` [P2]（進入 Phase 1 前必做，1 行文字修正）**：將 `specs/002-bazi-chart/tasks.md:251` 的「改為 001 契約的 21 碼（順序與值）是全集的前 21 碼且不變」改為「改為 001 契約的 21 碼（順序與值）以保序子序列保留於全集中且不變」，與 `research.md:251` 及 `contracts/openapi.json:382–408` 完全一致。
2. **順手修正 `SPEC-011` [P3]**：於 `tasks.md:289`（T032）補註同步新增 `_MESSAGES` 固定開發者訊息；更新 `tasks.md:660` 行號（`contracts/openapi.json:5760–5778`、`data-model.md:377`）及 `test_public_interface.py:67`。

## 5. 執行紀錄

| 指令 | 結束代碼 | 結果摘要 |
|---|---|---|
| `git status -sb; git log -n 5 --oneline; git show --stat 2be4a9b` | 0 | HEAD 為 `2be4a9bb15501882ac29273ed336b30f97a4977f`，工作目錄乾淨；`2be4a9b` 變更 9 檔（+920 / -465） |
| `git diff aca8505..2be4a9b -- frontend/src/api/schema.gen.ts specs/002-bazi-chart/contracts/ ...` | 0 | 逐行檢視 `schema.gen.ts`、`openapi.json`、`python-interface.md`、`data-model.md`、`plan.md`、`research.md`、`spec.md` 全部修正 |
| `Get-FileHash frontend\pnpm-lock.yaml, frontend\tools\openapi\pnpm-lock.yaml, frontend\src\api\schema.gen.ts -Algorithm SHA256` | 0 | 三檔雜湊分別為 `C761D17B…`、`B37E53CC…`、`DC90F53246322933605B3E4ECB55A3EBF51B01DE0915B312673BCBA2C030239B`，與 T003 完全相符 |
| `corepack.cmd pnpm exec openapi-typescript ../../../specs/002-bazi-chart/contracts/openapi.json -o "$env:TEMP\schema_check.ts"`（輸出至暫存目錄並比對 SHA-256） | 0 | 暫存重建結果與 `frontend/src/api/schema.gen.ts` SHA-256 逐位元相符（`MATCH: True`） |
| `corepack.cmd pnpm exec vue-tsc --ignoreConfig --noEmit --strict --noUncheckedIndexedAccess --exactOptionalPropertyTypes --target es2022 --module preserve src/api/schema.gen.ts`（於 `frontend/`） | 0 | 更新後之 `schema.gen.ts` 在 T005 嚴格設定下通過編譯 |
| Python 唯讀腳本檢核 `tasks.md` 編號、`aca8505..2be4a9b` 舊新編號對照、全檔 `T###` 引用、FR／SC／US／Edge Cases 追溯、Red／Green 表與 `[P]` 碰撞 | 0 | T001–T187 連續（0 已勾選）；180 舊任務映射語意 0 錯位、7 新增任務無誤；FR 69/69、SC 21/21；`data-model.md` §5 FR 69/69；`[P]` 碰撞 0 件；檢出 `tasks.md:660` 行號漂移 |
| Python 唯讀腳本比對 001／002 `openapi.json`（含 `ErrorCode` 順序、`ErrorDetails`、`BaziChart` nullability）並掃描 `backend/tests/` | 0 | 36 同名 schema 僅 `ErrorCode` 與 `ErrorDetails` 相異；確認 `001 ErrorCode` 為 `002` 保序子序列（`True`）但非前 21 碼（`False`），證實 **`SPEC-010`**；確認 4 個 SPEC-001 欄位均已 nullable；無未納管之 001 既有測試衝突 |

## 6. 需要人工確認（供專案負責人作 T002 設計定案決策）

1. **【P2 / SPEC-010】修正 `tasks.md:251`（T026）單行文字不一致即可定案**：
   - 首輪 3 項 P1 阻擋缺陷之實質設計與契約均已解決，上游 `spec.md:152`、`research.md:251` 與 `contracts/openapi.json:382–408` 一致且無需更動。
   - 僅需於開始 Phase 1 前，將 `specs/002-bazi-chart/tasks.md:251` 的「是全集的前 21 碼且不變」修正為「以保序子序列（子集）保留於全集中且不變」（並建議順手補齊 **`SPEC-011` [P3]** 的 T032 `_MESSAGES` 與 3 處行號引用）。
   - 完成上述文字修訂後，**即可由專案負責人於 T002 核准設計定案並進入 Phase 1**，無須再進行第三輪全套 `spec` 審查。
2. **【流程建議（延續首輪）】建立專案審查設定檔**：目前仍無 `docs/review-profile.md`（或 `.review-profile.md`），建議於後續進入 `code`／`qa` 審查前補建，以統一各角色之必讀檔案、指令與禁止清單。

## 7. 負責人核准（主代理補記）

- SPEC-010、SPEC-011 已於 commit `f66b7f8` 修正（tasks.md T026、T032、Phase 6 排程說明行號、`test_public_interface.py:67`）。
- 2026-12-19 專案負責人於對話中核准 002 設計定案（tasks.md T002），可進入 Phase 1。
