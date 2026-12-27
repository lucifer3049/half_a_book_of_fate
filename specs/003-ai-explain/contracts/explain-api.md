# Contract：解說 API（`/api/v1/explain/`）

錯誤格式沿用 001：`{"error": {code, message, details, request_id}}`。所有回應帶 `Cache-Control: no-store`。機器可讀契約為 `contracts/openapi.json`（T017 之前產生），與本文不同時須先修正再實作。API 只回傳語言中立的代碼與 AI 文字；固定文案一律由前端依代碼顯示。

## `GET /api/v1/explain/status`

`enabled`、`unavailable_code`（`null`、`EXPLAIN_DISABLED`、`EXPLAIN_BUDGET_REACHED`）、`terms{id, provider_name, model, review_model, retention_code, training_code}`。不含花費、上限或金鑰狀態。

## `POST /api/v1/explain/bazi/answers`

| 請求欄位 | 規則 |
|---|---|
| `chart_request` | 與 `POST /api/v1/bazi/chart` 相同；後端重新排盤 |
| `question` | 去頭尾空白後 1～200 字；不得含控制字元 |
| `history` | 0～6 則 `{role, text}`；每則最多 4,000 字；規則見「前文」 |
| `terms_id` | 必須等於目前的條款識別碼 |

回應 `Answer`：

- `kind`：見下表。
- `sections[{key, parts[], basis[]}]`：提問的 `key` 固定為 `body`。
- `parts[]`：`{type:"text", text}`、`{type:"fact", id}` 或 `{type:"term", code}`。
- `basis[]`：該段用到的事實 `{id, candidate, params}`，由後端產生，不重複。`candidate` 為 `null`、`before`、`after`。
- `next_questions[]`：0～3 個固定問題代碼；2026-12-27 增加 `love`、`money`、`wellbeing`。
- `reference_date`：用到大運或流年時的基準日期，否則 `null`。
- `year_note`：用到流年且基準日期在當年立春之前時，為 `{current_year, current_ganzhi, next_year, next_ganzhi}`，頁面 `MUST` 顯示 data-model §1.2 的說明；否則 `null`。

| `kind` | 內容 | 可再試 |
|---|---|---|
| `answer` | AI 文字，每段至少引用一項事實 | — |
| `term` | 純名詞解釋，AI 文字，只能用 `term`，不得指涉使用者或這張命盤（research R-04） | — |
| `limited` | 感情婚姻、金錢財務、身體養生、法律與重大決定。AI 文字談傳統上的傾向（FR-031），前面由前端加上固定的提醒（FR-033）；至少引用一項事實，只需轉介時 `sections` 為空 | — |
| `not_available` | 固定文案：本站沒有這項判定（旺衰、用神等） | 否 |
| `see_chart` | 固定文案：這一項請看命盤頁（data-model §1.1 標為不送的項目） | 否 |
| `off_topic` | 固定文案：只回答這張命盤的問題 | 否 |
| `declined` | 固定文案：AI 供應商不回答這一題 | 否 |
| `safe_fallback` | 固定安全文案 | 否 |
| `crisis` | 定案危機文案 | 否 |
| `protection` | 定案保護文案（他人施暴）；由後端規則或 AI 判定 | 否 |

固定文案的 `kind`，`sections` 為空。

## `POST /api/v1/explain/bazi/reports`

請求只有 `chart_request`、`terms_id`。`kind` 為 `answer`、`declined` 或 `safe_fallback`。`sections[].key` 依序為 `summary`、`personality`、`work`、`money`、`relationships`、`love`、`wellbeing`、`current_luck`，各有 `status`：`ok`、`replaced`（以安全文案代替）、`undetermined`（命盤資料不足，顯示固定說明）。

候選命盤（兩張）不產生報告，頁面說明原因並引導改用提問。後端收到時回 409 `EXPLAIN_REPORT_NOT_SUPPORTED`。

## 前文

- 只收 `kind` 為 `answer`、`term`、`limited` 的回合，問題與回答成對。回答由前端把 `parts[]` 還原成佔位代碼格式後帶回，字數以該格式計算；後端重新驗證代碼。危機、錯誤、`declined`、`safe_fallback` 等回合 `MUST NOT` 帶回。
- 判定危機或 `protection`（任何一層）時，前端立即清空整段對話與前文。
- 前文一律當作不可信資料，與問題經過相同的個資檢查。
- 危機檢查：使用者說過的話與問題使用全部規則。標為 AI 的回答可能是偽造的，所以同樣要檢查，但只用明確陳述、方法與拉丁字規則，不用「詞組」規則；AI 的一般用語（「下了結論」「最後一柱」）會碰巧符合詞組（research R-06）。
- AI 文字中換行以外的控制字元，在送出回應前換成空白，所以帶回時一定合格。

## 處理次序

1. 既有中介層：來源限流 → 本體大小（上限 40 KiB，超過時不讀取內容）→ JSON 結構。
2. **危機檢查**：問題與前文，在長度、條款、停用、額度之前。命中時回 200、`kind=crisis`，不排盤、不呼叫供應商。接著以同一批使用者文字檢查他人施暴，命中時回 `kind=protection`，其餘相同；標為 AI 的前文不做這項檢查。規則沒有命中的提問，由回答的 AI 補充判斷這兩類；AI 判定時同樣回 200 與空的 `sections`，不做第 6 步的檢查與重寫。
3. 長度與控制字元 → 條款識別碼 → 啟用狀態。
4. 重新排盤 → **個資檢查**（research R-05），命中時不外送。
5. 解說專用的並行限制 → 事實表 → 預扣費用 → 呼叫供應商 → 結算。
6. 程式檢查 → AI 複查（research R-07a，另行預扣）；任一不合格時重寫一次（另行預扣）並全部重檢 → 回應。

本體上限容得下本契約允許的最長中文對話：4 段 200 字的使用者文字，加上 3 則 4,000 字的回答，約 38 KiB。頁面實際送出的更短：回答最多 1,000 字與 40 個佔位代碼，每字以 4 bytes 計也只有約 24 KiB。

使用者文字（問題加上他先前的話）合計只對前 4,000 字做危機檢查，頁面最多送出 800 字。前 4,000 字沒有命中而後面還有文字時，不再檢查，直接回 413 `API_PAYLOAD_TOO_LARGE`；這個畫面也附求助管道，所以過長的危機文字仍看得到求助資訊。他人施暴的檢查讀同一段文字。

問題長度、前文則數與每則長度由應用層檢查，`MUST NOT` 寫入請求結構的驗證，否則過長的危機文字會先得到 400。

前端不靜默截斷過長的問題：送出整段文字，由後端先做危機檢查再回報太長。提問沒有得到 AI 的回答時（任何錯誤、`declined`、`safe_fallback`），畫面 `MUST` 附上求助管道（FR-012b）：限流（429）與過大（413）發生在危機檢查完成之前，其餘情形則是 AI 沒有機會判斷規則漏掉的危機或他人施暴。每個請求開始時固定一份 AI 設定，條款檢查、呼叫與紀錄都使用它。

## 時間與大小

| 項目 | 數值 |
|---|---|
| 供應商單次逾時 | 提問 40 秒、報告 60 秒、複查 15 秒 |
| 含重寫的總時限 | 提問 85 秒、報告 125 秒；剩餘時間不足一次呼叫加複查時不重寫 |
| 前端代理逾時 | 解說路徑 150 秒 |
| 輸出 token 上限（含思考） | 提問 6,000、報告 12,000、複查 2,000 |
| 顯示長度 | 提問全文 1,000 字；報告每段 300 字 |
| 佔位代碼 | 每則最多 40 個；代碼長度不超過 60 字元 |

以上數值在 2026-12-25 的評估後維持不變。正式環境的 TLS 代理逾時也須不小於 150 秒。

## 錯誤碼

| 代碼 | HTTP | 說明 |
|---|---|---|
| `EXPLAIN_INVALID_QUESTION` | 422 | 空白、過長或含控制字元 |
| `EXPLAIN_PERSONAL_DATA` | 422 | 問題或前文含出生資料、電話、Email、證件號碼；`details` 只列類別，不含內容 |
| `EXPLAIN_CONSENT_REQUIRED` | 409 | 沒有同意或條款已更新 |
| `EXPLAIN_REPORT_NOT_SUPPORTED` | 409 | 候選命盤不產生報告 |
| `EXPLAIN_DISABLED` | 503 | 停用、沒有金鑰或資料庫 |
| `EXPLAIN_BUDGET_REACHED` | 503 | 本月上限已滿 |
| `EXPLAIN_HOURLY_BUDGET_REACHED` | 503 | 本小時上限已滿；附 `Retry-After`（到下一個整點）。不影響 `status` 的 `enabled`，提問入口仍在 |
| `EXPLAIN_RATE_LIMITED` | 429 | 附 `Retry-After` |
| `EXPLAIN_PROVIDER_UNAVAILABLE` | 503 | 逾時或供應商錯誤；可再試。拒答不屬於這一類 |
| 既有 `CAL_*`、`BAZI_*` | 不變 | 重新排盤的輸入錯誤 |

錯誤訊息 `MUST NOT` 含問題、回答、出生資料或供應商的原始訊息。

## 第二階段：`/api/v1/admin/`

`POST session`、`DELETE session`、`GET ai`（設定、可選清單、本月花費與問題數）、`PATCH ai`。未登入一律 401，不分辨資源是否存在。細節在第二階段開始前補齊並另行審查。
