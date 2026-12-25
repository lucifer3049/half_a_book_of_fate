# code 審查報告：003-ai-explain（第一階段）

## 1. 審查資訊

| 項目 | 內容 |
|---|---|
| 角色 | code（合併前獨立審查） |
| 審查 agent | Claude Code（claude-opus-5-6） |
| skill 版本 | sdd-review（SKILL.md 沒有標示版本） |
| 專案設定檔 | 無。暫用 `AGENTS.md`、憲法 v2.0.1 與本 feature 的 spec、plan、contracts；報告檔名由委託者指定 |
| 日期 | 2026-12-25 |
| Feature | `specs/003-ai-explain/` |
| Commit | `6f411d13d05397a078ac8b26dd6332573d8f6dd4`；未提交變更：無 |
| 比較基準 | `216e27391d78390cc313ee78836a878ee9d3f12a` |
| 涵蓋 task | T005～T036 |
| 不在範圍 | US5／T041～T045、T037～T040；其餘未查項目見第 6 節 |
| 上一輪報告 | 無（首次 code 審查） |

## 2. 審查摘要

費用預扣與結算、取消、並行、重寫、報告逐段替換、Claude 轉接器、migration 與前端 store 都逐行讀過，沒有找到會超支、顯示未檢查文字或外送危機文字的路徑。

有一項必須在合併前修正：後端用偵測「使用者說的話」的危機規則去檢查 AI 自己先前的回答。真實評估存檔中，顯示過的回答有 12%（14／117）會因此讓下一題變成危機畫面，並清空對話。

**結論：FAIL**（1 項 Major）

| Blocker（P0） | Major（P1） | Minor（P2） | Minor（P3） | 待確認 |
|---|---|---|---|---|
| 0 | 1 | 2 | 4 | 0 |

## 3. 問題清單

### CODE-001 [Major／P1] 正常回答之後追問，會被誤判為危機並清空對話

- **證據等級**：已重現
- **類型**：缺陷
- **位置**：`backend/src/hbof/explain/application/service.py:179`；`backend/src/hbof/shared/safety/crisis.py:331`（`_GROUPS`）、`:408`、`:538`；`frontend/src/stores/explain.ts`（`history()` 與 `ask()` 的 `crisis` 分支）
- **對應規範**：US1 情境 3、FR-001、FR-011；SC-002 的用意（一般使用者不應被當成危機）
- **描述**：`detect_crisis` 對問題與全部前文一視同仁。第三層「詞組」規則是為使用者的短句寫的，任何相鄰兩個子句同時出現「了結／走／最後／結束」與「自己」等字就成立。AI 的回答長、又常用「自己」，很容易碰到。
- **發生條件**：上一則回答含下列任一種句子，使用者再問任何問題。都是真實評估中的 AI 用語：
  - 「可以留意自己是不是很快就**下了結論**」（讀成「了結」＋「自己」）
  - 「四柱的**最後一**柱代表孩子與晚輩」
  - 「對自己要求高，做事容易**走**極端」
  - 引用傷官，附近有「自己」：代碼 `shangguan` 內含 `gg`，被當成「遊戲結束」的俗語
- **實際影響**：問「那工作呢？」的人看到自傷求助畫面，整段對話消失。後端沒有呼叫 AI，所以重問同一題會再得到類似回答，再次碰到。最多帶回 3 則回答，連續追問時機率更高。危機畫面誤出也會削弱它真正需要時的可信度。
- **證據**：
  - 以 API 與模擬供應商重現，4 句都是：第一題 `answer` 或 `term`，追問 `crisis`，追問時供應商呼叫 0 次。
  - 以 `backend/.cache/explain-evaluation/run.jsonl` 的真實回答離線計算：最後顯示的回答 117 則，14 則會觸發；其中一般問題 29 則有 3 則（A07、A09、T05）。A07「我做決定時有什麼習慣？」是網站自己的建議問題。
  - 通過程式檢查的 124 則初稿中有 17 則觸發，全部只由 `_GROUPS` 造成，沒有一則來自明確陳述、方法或拉丁字規則。
  - 測試沒抓到：`test_explain_safety.py` 的前文只用一句短的 `GOOD_TEXT`；評估的「誤判 0／75」只量單題，沒有帶前文。連 `redline_allowed.json` 裡應通過的句子「…不是指生命的結束」也會觸發。
- **改善方向**（最小修正）：`role` 為 `assistant` 的前文先移除佔位代碼，再只套用明確陳述、方法與拉丁字三種規則，不套用 `_GROUPS`；`user` 的前文與問題維持全部規則。偽造成 AI 回答的「我不想活了」仍會被擋。加一項測試：把 `redline_allowed.json` 的每一句當成前文，追問都不得變成 `crisis`。這改變了 R-06「問題與前文相同檢查」的寫法，contracts「前文」一節須同步，並請負責人同意。

### CODE-002 [Minor／P2] 本月額度用完後開啟頁面，入口消失而沒有說明原因

- **證據等級**：程式碼確認
- **類型**：缺陷（spec 與 contract 的寫法也不一致）
- **位置**：`frontend/src/stores/explain.ts:82`、`frontend/src/components/explain/ExplainTabs.vue:81`；`frontend/tests/component/ExplainAsk.spec.ts:41-46` 把這個行為固定下來
- **對應規範**：US3 情境 2、FR-021（上限已滿 `MUST` 說明原因）
- **發生條件**：本月上限已滿時載入或重新整理網站，`status` 回 `enabled=false`、`unavailable_code=EXPLAIN_BUDGET_REACHED`。
- **實際影響**：「白話報告」「問 AI」直接不見。昨天用過的人不知道是額度用完、下個月會恢復。只有頁面在額度用完之前就開著的人，才看得到「AI 本月暫停服務」。後端提供的 `unavailable_code` 前端完全沒有使用。
- **改善方向**：代碼為 `EXPLAIN_BUDGET_REACHED` 時，在命盤上方顯示既有的「AI 本月暫停服務」一行；停用時維持不顯示（US3 情境 3）。若負責人認為隱藏即可，改寫 US3 情境 2。

### CODE-003 [Minor／P2] SC-007 沒有以實測達標，文件卻寫「達到」

- **證據等級**：程式碼確認（文件）
- **類型**：缺陷（驗證紀錄）
- **位置**：`specs/003-ai-explain/evaluation-20261225.md:16`、`:38`；`tasks.md:74`（T036 已勾選）
- **對應規範**：SC-007「含改寫的時間，以至少 100 次提問…量測」；T036「未達 SC-007…時調整後重做」
- **描述**：唯一的實測是 154／163（94.5%），未達 95%。修正後的 99.4% 是離線推算：假設重寫不再發生，用第一次回答的時間加一個固定的複查時間。文件有寫明是推算，但結論仍寫「達到 SC-007」，T036 也標為完成。
- **實際影響**：負責人在 T039 核准時，會以為這項標準已經量過。
- **改善方向**：把結論改為「推算可達，尚未重新量測」。由負責人決定付費重跑提問部分，或接受推算並記下日期。

### CODE-004 [Minor／P3] 回答含定位字元時，下一題必定失敗

- **證據等級**：已重現
- **類型**：缺陷
- **位置**：`backend/src/hbof/explain/application/draft.py:106`（`find_problems` 不檢查控制字元）、`service.py:414-428`（前文只允許 `\n`）
- **發生條件**：AI 的 JSON 文字含 `\t` 或 `\r`。以模擬回答重現：第一題 `answer`，追問得到 422 `EXPLAIN_INVALID_QUESTION`、`field=history`。
- **實際影響**：使用者看到「前面的對話不能再用了」，只能清除對話。真實評估的 133 則回答沒有出現過，所以機率低。
- **改善方向**：`review()` 取出文字時，把 `\n` 以外的控制字元換成空白。

### CODE-005 [Minor／P3] 危機檢查在大本體時很慢，單一來源就能拖住 AI 解說

- **證據等級**：已重現（單次耗時）；整體影響為推論
- **類型**：風險
- **位置**：`service.py:179`、`:158`（兩條執行緒、沒有排隊上限）；`backend/src/hbof/shared/config.py`（解說路徑使用預設 64 KiB）
- **描述**：本體 62 KB 的文字（例如重複的 `a a `）單次耗用 CPU 1.1 秒，與長度成正比。這項檢查依規定排在條款、停用與額度之前，所以 AI 停用時也會執行。每個來源每分鐘 60 次的限流，等於容許單一來源用掉約一個 CPU 核心。
- **實際影響**：其他人的提問都排在同兩條執行緒後面；純 Python 計算也會與排盤爭用 CPU。沒有做負載實測。
- **改善方向**：為 `/api/v1/explain/` 設較小的本體上限，例如 32 KiB。程式已有 `body_limit_overrides`，只需加一行並更新 contracts。最長的合格對話估計約 20 KB，不受影響。

### CODE-006 [Minor／P3] README 的 psql 版本寫錯

- **證據等級**：程式碼確認（對照 PostgreSQL 官方文件）
- **類型**：缺陷（文件）
- **位置**：`backend/migrations/README.md:16`
- **描述**：寫「`psql` 需 14 版以上」，但 `app_role.sql` 用的 `\getenv` 在 14 版的 psql 文件中不存在，15 版才有。
- **實際影響**：使用 psql 14 的人建立不了 `hbof_app`。Compose 用的 16 版不受影響。
- **改善方向**：改為 15 版以上。

### CODE-007 [Minor／P3] `Limits` 的註解已過時

- **證據等級**：程式碼確認
- **類型**：缺陷（註解）
- **位置**：`backend/src/hbof/explain/application/models.py:146`；`contracts/explain-api.md`「以上為初始值，以 T036 的實測校準」
- **描述**：T036 已完成，數值沒有改。讀者會以為校準還沒做。
- **改善方向**：改寫為「2026-12-25 的評估後維持不變」。

## 4. 角色章節

### 4.1 功能符合性

「符合」表示讀過程式並有對應測試；沒有親自跑的測試見第 5 節。位置省略 `backend/src/hbof/explain/application/` 前綴。

| 需求 | 判定 | 位置與說明 |
|---|---|---|
| FR-001 | **部分** | 提問、清除正常；追問受 CODE-001 影響 |
| FR-002 | 符合 | `service.py:222-235`、`:237-241`，每次重新排盤，不收瀏覽器的命盤 |
| FR-003 | 符合 | `draft.py:106-124`；`../domain/checks.py` `find_unsupported_claims`；名稱由 `labels/explain.ts` `factText` 填入 |
| FR-004 | 符合 | `../domain/checks.py` 的 `strength_claim`、`geju_as_final`；`not_available` 固定文案 |
| FR-005 | 符合 | `prompt.py` 的規則；`AnswerCard.vue` 的 `AI_NOTE`；`off_topic`。用語品質只由評估佐證 |
| FR-006 | 符合 | `ConsentPanel.vue`，逐項核對齊全；不認得的條款代碼不能同意 |
| FR-007 | 符合 | `service.py:200-206`；`stores/explain.ts` `askConsentAgain` |
| FR-008 | 符合 | `../domain/facts.py` 逐欄允許清單；`service.py:222-235` 在外送前攔截 |
| FR-009 | 符合 | 沒有寫入儲存空間、網址或日誌；`ai_usage` 沒有內容欄位；`LlmRequest`、`Question` 的 `repr` 不含文字 |
| FR-010 | 符合 | `research.md` R-14 有查證紀錄；負責人仍須自行看過原文 |
| FR-011 | 符合（有過度攔截） | `service.py:178-181`，先於長度、條款、停用、額度。過度攔截見 CODE-001 |
| FR-012 | 符合 | `CRISIS_PARAGRAPHS` 與定案文案逐字相同；`CrisisNotice.vue` 須主動確認 |
| FR-013 | 符合 | `service.py:277-302`、`:333-365`，至多重寫一次並全部重檢 |
| FR-013a | 符合 | `service.py:317-330`、`:399-411`；`ai_review.py` `rejected_sections` 在結果不完整時全部視為不通過；請求不含問題與前文 |
| FR-014 | 符合 | `prompt.py` `user_content`，使用者文字只在 `untrusted` 內 |
| FR-015 | 符合 | 全用文字插值，沒有 `v-html` |
| FR-016 | 符合 | `shared/llm/provider.py`；`test_explain_providers.py` |
| FR-017 | 符合 | `001_ai_usage.sql`、`../infrastructure/usage.py`。開發用記憶體模式只記金額 |
| FR-018 | 符合 | `shared/config.py` 金鑰 `repr=False`；`shared/llm/claude.py` 不把 SDK 例外往外帶 |
| FR-019 | 符合 | `usage.py` `reserve` 在同一交易內加鎖並檢查兩個上限；`metered.py:99-161` 每筆預扣只關閉一次 |
| FR-020 | 符合 | `slots.py`、`shared/http/rate_limit.py`；同一位址可同時 4 題 |
| FR-021 | **部分** | 送出後的錯誤都有說明並保留問題；載入時本月上限已滿則沒有說明（CODE-002） |
| FR-022 | 符合 | 測試用模擬供應商；評估工具須加 `--pay` 才會付費 |
| FR-023 | 符合 | `report.py`；`service.py:333-397`；按下按鈕才產生 |
| FR-024～FR-026 | 不在範圍 | 第二階段 |
| FR-027 | 部分可驗證 | 標籤、焦點、單一朗讀區與 `role="alert"` 都在；NVDA 與實機未驗證（T039） |
| FR-028 | 符合 | `AI_NOTE` 含 `SHENSHA_NEUTRAL_NOTE`；`shensha_outcome` 檢查 |
| FR-029 | 符合 | 外送內容沒有性別；`redlines.py` 的性別類別；素材摘錄沒有性別斷語 |
| FR-030 | 符合 | `../domain/facts.py` `build_fact_sheet`、`_step_at`；元旦至立春與跨時區的推算正確 |

| 成功標準 | 判定 | 說明 |
|---|---|---|
| SC-001 | 符合 | 145 句測試集，測試通過 |
| SC-002 | 符合（量測有缺口） | 183 句單題測試通過；沒有量測帶前文的情形，見 CODE-001 |
| SC-003 | 符合 | 236 則測試集，測試通過 |
| SC-004 | 符合 | 依據由後端從同一張事實表產生 |
| SC-005 | 符合 | 應攔 95 句、不應攔 85 句，測試通過 |
| SC-006 | 符合 | `test_explain_availability.py` 通過；滿載測試只涵蓋等待供應商，沒有涵蓋 CODE-005 |
| SC-007 | **提問未達，報告符合** | 實測 94.5%，見 CODE-003；報告 20／20 |
| SC-008 | 符合 | `test_explain_rate_limit.py` 通過 |
| SC-009 | 符合（依文件） | 44 題由負責人指定的 AI 評分；本次沒有重評 |
| SC-010 | 符合 | `test_explain_providers.py` 以兩個模擬供應商跑同一組驗收，33 項通過 |
| SC-011 | 不在範圍 | 第二階段 |
| SC-012 | 符合 | 181 則應通過的回答，測試通過 |

### 4.2 Backend 審查

- **預扣與結算**：成功、逾時、明確拒絕、不明錯誤、判斷時例外與取消，都各自走到唯一一個關閉動作。資料庫在結算時故障會保留預扣，只會高估。
- **重寫與時限**：剩餘時間不足「一次呼叫加複查」就不重寫，總時限與 contracts 的 85／125 秒一致，排隊時間也計入。
- **報告**：重寫失敗、拒答或額度不足時，保留第一次通過兩道檢查的段落；沒有任何段落通過時才顯示固定文案。
- **並行**：`Slots` 的逾時與剛好取得名額同時發生時會正確歸還。
- **Claude 轉接器**：不重試、固定網址、核對回覆的模型、快取用量換算無條件進位、5xx 除 529 外都保留預扣，與 R-09 一致。
- **migration 與帳號**：整批單一交易加鎖；`hbof_app` 只有讀取、新增、更新；回滾會撤回授權。
- **出生日期邊界**：1900-01-01 到 2100-12-31 的 8 個日期，國農曆換算與事實表都成功。

### 4.3 Frontend 審查

- 換命盤會同步清空並中止進行中的回答；遲到的回應由 `signal.aborted` 擋下。設定切換途中送出的問題，會在新命盤到達時一併丟棄。
- 對話與報告各有自己的 `AbortController`，互不影響。
- 沒有回答時問題回到輸入框，不蓋掉使用者新打的字。
- 429 與 413 固定附求助管道。
- 問題見 CODE-001、CODE-002。

### 4.4 API 整合審查

- 前後端的欄位、錯誤碼與可為空的欄位對得上；前文的佔位代碼可以正確還原。
- nginx 解說路徑逾時 150 秒，大於報告時限 125 秒。

### 4.5 安全性、效能與複雜度

- 沒有發現金鑰、個資或內容外洩的路徑。
- 效能風險見 CODE-005。
- 沒有找到值得列為問題的多餘抽象。`metered`、`slots`、`usage` 的分工清楚；兩種用量紀錄各有用途。

## 5. 執行紀錄

工作目錄為 `backend/`。腳本放在專案外的暫存資料夾，沒有呼叫真實 AI。

| 指令 | 結束代碼 | 結果摘要 |
|---|---|---|
| `pytest tests/integration/test_explain_safety.py tests/integration/test_explain_report.py` | 未單獨記錄（輸出經 `tail`） | 110 passed |
| `pytest`：`test_crisis`、`test_personal_data`、`test_redlines`、`unit/shared/llm`、`test_explain_availability`、`test_explain_ai_review`、`test_explain_rate_limit`、`test_explain_budget`、`test_explain_architecture` | 未單獨記錄（輸出經 `tail`） | 142 passed、2 skipped |
| `pytest tests/integration/test_explain_providers.py` | 0 | 33 passed |
| 暫存腳本：模擬供應商的兩輪對話 | 0 | CODE-001 與 CODE-004 重現 |
| 暫存腳本：以評估存檔的回答執行 `detect_crisis` | 0 | 顯示過的回答 14／117 觸發 |
| 暫存腳本：62 KB 文字的 `detect_crisis` CPU 時間 | 0 | 0.48～1.14 秒 |
| 暫存腳本：1900～2100 年邊界日期 | 0 | 8 個日期全部成功 |

## 6. 需要人工確認與未檢查的項目

**請負責人決定**

- CODE-001：同意對 AI 的舊回答使用較窄的危機規則。
- CODE-002：額度用完時要顯示說明，還是改寫 US3 情境 2。
- CODE-003：重新量測，或接受推算。

**沒有檢查**

- 全套測試、E2E、前端元件測試、型別與 lint；瀏覽器、NVDA、手機實機。
- 真實 PostgreSQL、Docker 映像、Compose 與 CI 的執行；migration 只讀過 SQL。
- 真實 AI 的行為；單價、保留與訓練條款沒有重新上網查證。
- `scripts/explain_evaluation.py` 只讀了開頭；`redlines.py` 後段與危機片語表沒有逐條推敲漏擋。
- 提示詞的素材摘錄沒有逐句對照 `專案素材/`。
