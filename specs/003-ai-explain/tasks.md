# Tasks: AI 白話解說與提問

**Input**: [spec.md](./spec.md)、[plan.md](./plan.md)、[research.md](./research.md)、[data-model.md](./data-model.md)、[contracts/explain-api.md](./contracts/explain-api.md)

**規則**：測試任務先做並記錄 Red，再實作到 Green。`[P]` 表示檔案不重疊、可並行。🔒 只有專案負責人能完成。⛔ 未完成不得往下。測試只用合成資料與模擬供應商，`MUST NOT` 呼叫真實 AI。不得降低既有斷言。

## Phase 1：設計定案

- [x] T001 以 `sdd-review` 的 spec 角色獨立審查本目錄文件，報告寫入 `reviews/`。（2026-12-25：FAIL，P1×4、P2×16、P3×3）
- [ ] T002 依 T001 修正並複審，直到沒有阻擋項。
- [ ] T003 🔒 專案負責人核准設計定案。⛔ 未核准不得開始 Phase 2。
- [ ] T004 確認 002 第十六、十七輪已合併，並把本分支更新到合併後的 `main`。⛔

## Phase 2：共用基礎

- [ ] T005 加入 `anthropic`、`psycopg[binary]` 並更新 lockfile；重跑依賴漏洞與授權檢查。〔OD-02、OD-03〕
- [ ] T006 [P] 架構測試 `backend/tests/unit/test_explain_architecture.py`：`bazi`、`calendar` 不得 import `explain`、`shared/llm`、`shared/database`；只有 Claude 轉接器能 import `anthropic`。〔FR-016〕
- [ ] T007 [P] 設定測試：data-model §2 的環境變數、預設關閉、未知供應商或模型拒絕啟動、錯誤訊息不含密鑰、記憶體用量只限開發環境、`terms_id` 全站唯一且隨模型改變。〔FR-018、FR-019〕
- [ ] T008 實作設定與 `backend/src/hbof/shared/llm/{provider,profiles}.py`。〔FR-016、FR-018〕

## Phase 3：安全檢查與事實表（US1、US2 的前置）

### 測試

- [ ] T009 [P] [US2] 危機測試集 `backend/tests/fixtures/explain/crisis_{positive,negative}.json`（應攔至少 60 句、一般問題至少 100 句）與測試。測試集 `MUST` 由沒有撰寫片語表的人或代理編寫。〔FR-011；SC-001、SC-002〕
- [ ] T010 [P] [US2] 紅線測試集（應擋至少 80 則，涵蓋憲法原則 VI 每一類、虛構干支與神煞、旺衰與用神、性別斷語、神煞後果，以及直接寫出干支或「月干是甲」這類名稱存在但位置錯誤的句子），加上至少 100 則應通過的回答與測試。〔FR-003、FR-004、FR-013、FR-028、FR-029；SC-003、SC-012〕
- [ ] T011 [P] [US1] 事實表測試：以 002 的完整、部分、候選命盤 fixture 逐欄核對；依 data-model §1.1 逐欄確認送與不送；兩張候選的代碼不混用；立春與交運前後 1 分鐘、換運年、歸屬未定、未起運與超出十步的「目前」；應用層中文對照與前端一致。〔FR-003、FR-008、FR-030；SC-004、SC-005〕
- [ ] T011a [P] [US2] 個資檢查測試集（應攔與不應攔各至少 40 句，以合成出生資料產生國曆、民國、農曆、中文數字等寫法）與測試，涵蓋問題與前文。〔FR-008；SC-005〕

### 實作

- [ ] T012 [US2] 實作 `backend/src/hbof/shared/safety/{normalize,crisis,personal_data,redlines}.py`。〔FR-011～FR-013〕
- [ ] T013 [US1] 實作 `backend/src/hbof/explain/domain/{facts,checks}.py`。〔FR-003、FR-004、FR-008、FR-013〕

## Phase 4：費用紀錄

- [ ] T014a CI 加入 PostgreSQL 服務，並提供本機以既有 PostgreSQL 建立測試資料庫的說明；CI 中資料庫測試 `MUST NOT` 被略過。先於 T014，才能觀察 Red。
- [ ] T014 [P] [US3] 用量測試：預扣、結算、不明、釋放；每月與每小時上限的邊界、整點恢復與可再試時間；並行請求不超過上限；預扣為實際用量的上界；重寫預扣失敗；中斷紀錄轉為不明；跨月；重新啟動後保留；表中沒有內容欄位。〔FR-017、FR-019〕
- [ ] T015 [US3] 實作 `backend/migrations/001_ai_usage.sql`、`backend/src/hbof/shared/database/`、`backend/src/hbof/explain/infrastructure/usage.py`（PostgreSQL 與開發用記憶體兩種）。〔FR-017、FR-019〕
- [ ] T016 migration 執行指令、版本檢查與回滾說明；`compose.yaml` 的資料庫服務、最小權限帳號與 AI 環境變數；備份與還原演練腳本。

## Phase 5：解說 API（US1～US3）

- [ ] T016a 產生 `contracts/openapi.json`，列舉所有代碼值，並與 `contracts/explain-api.md` 核對。
- [ ] T017 [P] [US1] 契約測試：contracts 的每個欄位、錯誤碼、處理次序與 `no-store`。〔FR-001、FR-002、FR-007〕
- [ ] T018 [P] [US2] 整合測試：危機文字（問題、前文、超過 200 字、條款過期）下供應商呼叫數為 0；兩層危機後都能繼續提問且原文不再外送；違規回應重寫一次再檢查；仍違規時為固定文案；模擬供應商回傳系統提示片段、改變身分或網址時被擋下；使用者文字只出現在資料欄位；AI 停用或額度用完時危機文案仍出現。〔FR-011～FR-014〕
- [ ] T019 [P] [US3] 整合測試：逾時、錯誤、上限已滿、停用；拒答為 `declined` 且不重送；總時限；命盤端點不受影響；日誌與錯誤訊息不含內容與金鑰。〔FR-009、FR-018、FR-021；SC-005、SC-006〕
- [ ] T020 [P] [US1] 限流測試（注入時鐘，模擬每題 5 秒）：短時間大量送出被擋並附等待時間；依序提問 100 題全部成功；同一位址 4 位使用者同時提問都成功；排隊逾時。〔FR-020；SC-008〕
- [ ] T021 [P] 可替換性測試：以兩個行為不同的模擬供應商跑同一組驗收測試。〔FR-016；SC-010〕
- [ ] T022 [US1] 實作模擬供應商、提示詞（含版本與素材摘錄）、`explain/application/service.py`。〔FR-003～FR-005、FR-014、FR-017〕
- [ ] T023 [US1] 實作 `explain/api/{router,schemas}.py`、限流桶與並行限制、`frontend/nginx.conf` 的解說路徑逾時，並更新 OpenAPI 與前端型別。〔FR-001、FR-007、FR-020〕

## Phase 6：提問頁面（US1～US3）

- [ ] T024 [P] [US1] 元件與 store 測試：同意前不送出；條款改變須重新同意；提問、依據、追問、清除；命盤改變時清空並丟棄進行中的回答；切換分頁保留、重新整理清空；AI 文字以純文字呈現；只有正常回合帶入前文；佔位代碼以既有對照表顯示；傳統說法與神煞的固定說明；基準日期。〔FR-001、FR-005～FR-007、FR-009、FR-015〕
- [ ] T025 [P] [US2] 元件測試：危機文案與核定文字逐字相同、原文移除、不說「沒有送出」、主動確認後才能繼續；429 與 413 畫面附求助管道；過長文字不被靜默截斷。〔FR-012〕
- [ ] T026 [P] [US3] 元件測試：各種錯誤保留問題；逾時與錯誤可重試，拒答不可；個資攔截說明類別；停用時沒有入口。〔FR-021〕
- [ ] T027 [US1] 實作 `frontend/src/stores/explain.ts`、`frontend/src/components/explain/`、命盤頁的分頁；沿用原型版面。
- [ ] T028 [P] E2E：US1～US3 全流程、360 px、鍵盤、無障礙掃描、儲存空間與網址沒有內容。〔FR-009、FR-027〕

## Phase 7：白話報告（US4）

- [ ] T029 [P] [US4] 後端與元件測試：按下才產生；五段次序；單段不合格只換該段；部分命盤顯示無法判定；候選命盤不提供；等待時可切換分頁。〔FR-023〕
- [ ] T030 [US4] 實作報告端點與頁面，並補 E2E。〔FR-023〕

## Phase 8：接上 Claude

- [ ] T031 轉接器測試，以假的傳輸層驗證：請求格式、逾時、關閉自動重試、拒答、`schema_enforcement_failed`、輸出截斷、用量換算、錯誤不含內容。〔FR-016～FR-018、FR-021〕
- [ ] T032 實作 `backend/src/hbof/shared/llm/claude.py`；動工前依官方文件重新確認 SDK 用法。
- [ ] T033 重新查證訓練、保留、支援地區與單價，存證於 `research.md` 並定出條款版本。〔FR-006、FR-010〕
- [ ] T034 [P] 建立評估工具與至少 40 題合成問題（含注入題），記錄用量、改寫率與耗時，輸出不含個資的報告。〔SC-007、SC-009〕
- [ ] T035 🔒 負責人設定金鑰與供應商端支出上限，並同意評估費用。⛔
- [ ] T036 執行評估並由負責人或指定評估者評分；未達 SC-007、SC-009 時調整後重做。

## Phase 9：第一階段驗收

- [ ] T037 執行全部檢查與四層測試、002 效能回歸、密鑰掃描、容器建置；寫入 `verification-report.md`。
- [ ] T038 以 `sdd-review` 的 code 與 qa 角色獨立審查，修正後複審。
- [ ] T039 🔒 負責人以鍵盤與 NVDA 走查，並核准合併。⛔
- [ ] T040 🔒 憲法 `TODO(LLM_PROVIDER)` 結案的文字更新：提出 PATCH 提案，由負責人核准後修改。

## Phase 10：後台（US5，第二階段）

- [ ] T041 補齊後台合約、資料模型與威脅分析，獨立審查後由負責人核准 🔒。⛔
- [ ] T042 [P] [US5] 測試：未登入一律拒絕；猜測密碼鎖定；工作階段逾時；跨站請求拒絕；金鑰不外露；只列出合格的供應商；切換在 1 分鐘內生效；重新同意；變更紀錄。〔FR-024～FR-026；SC-011〕
- [ ] T043 [US5] 實作後台後端與 migration。
- [ ] T044 [US5] 實作後台頁面與 E2E。
- [ ] T045 驗收、獨立審查，並由負責人核准合併 🔒。

## 依賴

T001 → T002 → T003、T004 → Phase 2 → Phase 3、4（可並行）→ Phase 5 → Phase 6 → Phase 7 → Phase 8 → Phase 9 → Phase 10。

## 追溯

| 需求 | 任務 |
|---|---|
| FR-001、FR-002、FR-007 | T017、T023、T024 |
| FR-003、FR-004、FR-008 | T010、T011、T011a、T012、T013、T022 |
| FR-005 | T022、T024、T036 |
| FR-006、FR-010 | T024、T033 |
| FR-009 | T019、T024、T028 |
| FR-011～FR-014 | T009、T010、T012、T018、T022、T025 |
| FR-015 | T024 |
| FR-016～FR-019 | T006～T008、T014、T015、T021、T031、T032 |
| FR-020、FR-021 | T019、T020、T023、T026 |
| FR-022 | T021、T034、T036 |
| FR-023 | T029、T030 |
| FR-024～FR-026 | T041～T045 |
| FR-027 | T028、T039 |
| FR-028～FR-030 | T010、T011、T022、T024 |
| SC-001～SC-003 | T009、T010 |
| SC-004～SC-006 | T011、T019 |
| SC-007、SC-009 | T034、T036 |
| SC-008、SC-010、SC-011 | T020、T021、T042 |
| SC-012 | T010、T036 |
