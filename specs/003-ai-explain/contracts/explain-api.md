# Contract：解說 API（`/api/v1/explain/`）

錯誤格式沿用 001：`{"error": {code, message, details, request_id}}`。所有回應帶 `Cache-Control: no-store`。機器可讀契約為 `contracts/openapi.json`（T017 之前產生），與本文不同時須先修正再實作。API 只回傳語言中立的代碼與 AI 文字；固定文案一律由前端依代碼顯示。

## `GET /api/v1/explain/status`

`enabled`、`unavailable_code`（`null`、`EXPLAIN_DISABLED`、`EXPLAIN_BUDGET_REACHED`）、`terms{id, provider_name, model, review_model, retention_code, training_code}`。不含花費、上限或金鑰狀態。

## `POST /api/v1/explain/bazi/answers`

| 請求欄位 | 規則 |
|---|---|
| `chart_request` | 與 `POST /api/v1/bazi/chart` 相同；後端重新排盤 |
| `question` | 去頭尾空白後 1～200 字；不得含控制字元 |
| `history` | 0～6 則 `{role, text}`；每則最多 4,600 字；規則見「前文」 |
| `terms_id` | 必須等於目前的條款識別碼 |

回應 `Answer`：

- `kind`：見下表。
- `sections[{key, parts[], basis[], added_signals[], health[]}]`：提問的 `key` 固定為 `body`。`parts[]` 可以為空，這時只顯示系統的內容。
  - `added_signals[]`：由系統補上的依據：AI 沒有提到的不利或好壞都有的項目，段落沒有結論時的主題結論，問到時間時沒有引用的年份依據（有利與不利都有；在問投資時，金錢只有不利與好壞都有的年份），沒有問到時間時同一主題不利或好壞都有的年份依據，以及說了這種年份時同一主題有利的年份（在問投資時金錢除外；OD-14、OD-15），問整張命盤時 AI 說到不利的主題的年份依據（可能只有有利的；OD-15），主題中無法判定的每一項（前端把同一張命盤、同一原因的合併成一則），以及兩張候選命盤結論不同時沒有引用的那一張；結構與 `basis[]` 相同，同一項的多個年份相鄰排列；前端 `MUST` 在該段後顯示它們的固定說明、做法與依據，同一項的多個年份合併成一句（FR-038、FR-039）。
  - `health`：這一段談到健康時為健康依據（結構與 `basis[]` 相同，不明顯時為 `signal.health.natal.none`，無法判定時為 `signal.health.controlled`，`params` 只有原因代碼 `reason`），兩張候選命盤時為兩項；沒有談到健康時為空陣列。不是空陣列時，前端 `MUST` 顯示 FR-040 的固定說明與就醫提醒。它由系統算出，不受 AI 文字影響：段落為 `replaced`、`unavailable`，或整則為 `safe_fallback`、`declined` 時照樣帶。
- `parts[]`：`{type:"text", text}`、`{type:"fact", id}` 或 `{type:"term", code}`。
- `limited_reason`：`kind` 為 `limited` 時為 `symptom`、`pregnancy`、`legal`、`investment`，否則為 `null`。
- `see_doctor`：這一題提到有人正在發生的症狀，又另外問了別的事時為 `true`（FR-040、OD-13，2026-12-28）；後端規則或 AI 認出其中一個就算，只看這一題，不看前文。為 `true` 時前端 `MUST` 在回答中顯示一次「身體不舒服請看醫生。如果是突然發生或很嚴重，請立刻就醫或打 119。」（OD-17），不需點擊，朗讀也要唸到；這時每一段的 `health[]` 都是空陣列。`crisis`、`protection`，以及 `limited_reason` 為 `symptom` 或 `pregnancy` 時一律為 `false`，因為它們有自己的固定文案。提到懷孕或生病而沒有附上健康說明時也為 `true`（OD-16）。提到懷孕、流產或生病，而 AI 的文字引用了健康依據時也為 `true`。為 `true` 時，`basis[]` 仍可能有 AI 引用的 `signal.health.*`，前端 `MUST NOT` 在依據清單列出，句子裡只保留名稱。
- `is_urgent`：後端認出這一題提到 FR-040 列出的緊急狀況時為 `true`（OD-16，2026-12-30）；AI 不判斷。為 `true` 時前端 `MUST` 顯示「定案緊急提醒」，不再顯示 `see_doctor` 的那一句；`limited_reason` 為 `symptom` 或 `pregnancy` 時，固定文案的標題與內容改用 FR-033 的緊急版本。`crisis`、`protection` 時一律為 `false`。除了 `symptom` 與 `pregnancy` 的轉介，`is_urgent` 為 `true` 時 `see_doctor` 也是 `true`。
- `basis[]`：該段用到的事實 `{id, candidate, params}`，由後端產生，不重複。`candidate` 為 `null`、`before`、`after`。
- `next_questions[]`：0～3 個固定問題代碼；提到症狀、懷孕或生病的那一題不含 `wellbeing`，拿掉後沒有剩下的就給 `chart_highlights`、`this_year`、`money`（OD-16）；2026-12-27 增加 `love`、`money`、`wellbeing`，以及 `career_fit`、`career_timing`、`partner_type`、`family`。
- `reading_version`：解讀依據的規則版本。
- `reference_date`：用到大運、流年或年份依據時的基準日期，否則 `null`。
- `year_note`：用到流年或年份依據，且基準日期在當年立春之前時，為 `{current_year, current_ganzhi, next_year, next_ganzhi}`，頁面 `MUST` 顯示 data-model §1.2 的說明；否則 `null`。

| `kind` | 內容 | 可再試 |
|---|---|---|
| `answer` | AI 文字，每段至少引用一項事實 | — |
| `term` | 純名詞解釋，AI 文字，只能用 `term`，不得指涉使用者或這張命盤（research R-04） | — |
| `limited` | 症狀、懷孕與生育、法律、投資標的。由前端依 `limited_reason` 顯示固定提醒（FR-033）。只有 `investment` 可以有 AI 文字，而且至少引用一項金錢的依據，並照樣補上金錢的 `added_signals`；其他三類 `sections` 為空，不補也不帶 `health` | — |
| `not_available` | 固定文案：本站沒有這項判定（旺衰、用神等） | 否 |
| `see_chart` | 固定文案：這一項請看命盤頁（data-model §1.1 標為不送的項目） | 否 |
| `off_topic` | 固定文案：只回答這張命盤的問題 | 否 |
| `declined` | 固定文案：AI 供應商不回答這一題 | 否 |
| `safe_fallback` | 固定安全文案 | 否 |
| `crisis` | 定案危機文案 | 否 |
| `protection` | 定案保護文案（他人施暴）；由後端規則或 AI 判定 | 否 |

固定文案的 `kind`，`sections` 為空，有兩個例外，都是帶一段 `parts[]` 為空的內容：

- `safe_fallback`、`declined`：談到健康時帶 `health[]`。
- `not_available`：問題的主題屬於 FR-031 時，帶該主題結論的 `added_signals[]`，談到健康時帶 `health[]`；頁面先顯示固定文案，再顯示系統的內容。

有 AI 文字或系統內容（`added_signals[]`、`health[]`）的回答與報告，頁面 `MUST` 依 FR-033 顯示免責聲明；用到年份依據或解讀依據時，另附 FR-034、FR-035 的固定說明。

## `POST /api/v1/explain/bazi/reports`

請求只有 `chart_request`、`terms_id`。回應另有 `reading_version`、`reference_date`、`year_note`，意義與提問相同；每段的 `parts[]`、`basis[]`、`added_signals[]`、`health` 也相同。`kind` 為 `answer`、`declined` 或 `safe_fallback`。`sections[].key` 依序為 `summary`、`personality`、`work`、`money`、`relationships`、`love`、`family`、`wellbeing`、`current_luck`，各有 `status`：`ok`、`replaced`（以安全文案代替，仍帶 `added_signals[]`）、`undetermined`（命盤資料不足，顯示固定說明）、`unavailable`（這一半沒有產生，附 `unavailable_code`）。

報告分兩次並行呼叫，占兩個並行名額，一次取得；不足時和提問一樣排隊，等不到才回 429。只有一半要寫時占一個名額。排隊依到達順序：報告在等兩個名額時，後來的提問不得插隊用掉它在等的名額（同一來源，或等的是全站名額時）；不同來源互不影響。每來源與全站的名額設定都不得少於 2，否則啟動失敗。結果如下：

| 兩次呼叫的結果 | 回應 |
|---|---|
| 都完成 | 200、`answer` |
| 一次完成，一次逾時、錯誤或額度不足 | 200、`answer`；失敗的段落為 `unavailable`，附 `EXPLAIN_PROVIDER_UNAVAILABLE`、額度的代碼，或用量資料庫故障時的 `EXPLAIN_DISABLED`；頁面說明原因，並可重新產生整份；`EXPLAIN_DISABLED` 與 `EXPLAIN_BUDGET_REACHED`（本月用完）除外，因為重試也不會成功 |
| 一次完成，一次被供應商拒答 | 200、`answer`；失敗的段落為 `unavailable`，附 `declined`，頁面不提供重試 |
| 完成的部分全部是 `replaced`，另一次沒有完成或也全部是 `replaced` | 200、`safe_fallback` |
| 都被拒答 | 200、`declined` |
| 都沒有完成（其他組合） | 503，代碼依序取額度、`EXPLAIN_DISABLED`、供應商錯誤 |
| 某一半的段落全部是 `undetermined` | 不送出那一次呼叫，也不預扣；結果只看另一半 |

報告整份為 `safe_fallback` 或 `declined` 時，`sections` 只有 `wellbeing` 一段：`parts[]` 為空、帶 `health[]`，狀態分別為 `replaced` 與 `unavailable`（附 `declined`）。`wellbeing` 為 `undetermined` 時同樣帶 `health[]`，說明無法判定的原因；這時整份為 `safe_fallback` 或 `declined` 也保持 `undetermined`。

某一半已產生內容但沒有額度複查時，該半為 `replaced`，不是 `unavailable`（research R-07a）。

候選命盤（兩張）不產生報告，頁面說明原因並引導改用提問。後端收到時回 409 `EXPLAIN_REPORT_NOT_SUPPORTED`。

## 前文

- 只收 `kind` 為 `answer`、`term`、`limited` 的回合，問題與回答成對。回答由前端把 `parts[]` 還原成佔位代碼格式後帶回，字數以該格式計算；後端重新驗證代碼。危機、錯誤、`declined`、`safe_fallback` 等回合 `MUST NOT` 帶回。
- `added_signals[]` 與 `health[]` 不帶回，所以 AI 不知道使用者看過這些說明；追問時後端會重新算出並檢查，這是已知的限制。
- 判定危機或 `protection`（任何一層）時，前端立即清空整段對話與前文。
- 前文一律當作不可信資料，與問題經過相同的個資檢查。
- 前端只帶回 `answer`、`term`、`limited` 而且有 AI 文字的回合，只有一個例外（FR-011，負責人 2026-12-28 核准）：`limited_reason` 為 `investment` 而沒有 AI 文字的回合也 `MUST` 帶回，回答放該題顯示過的固定提醒（標題與內文），讓「那明年呢」看得出仍在問投資。它和其他回合一樣占三輪中的一輪，並經過相同的個資與危機檢查。`symptom`、`pregnancy`、`legal` 以固定文案結束時仍不帶回。
- 危機檢查：使用者說過的話與問題使用全部規則。標為 AI 的回答可能是偽造的，所以同樣要檢查，但只用明確陳述、方法與拉丁字規則，不用「詞組」規則；AI 的一般用語（「下了結論」「最後一柱」）會碰巧符合詞組（research R-06）。
- AI 文字中換行以外的控制字元，在送出回應前換成空白，所以帶回時一定合格。

## 處理次序

1. 既有中介層：來源限流 → 本體大小（上限 48 KiB，超過時不讀取內容）→ JSON 結構。
2. **危機檢查**：問題與前文，在長度、條款、停用、額度之前。命中時回 200、`kind=crisis`，不排盤、不呼叫供應商。接著以同一批使用者文字檢查他人施暴，命中時回 `kind=protection`，其餘相同；標為 AI 的前文不做這項檢查。規則沒有命中的提問，由回答的 AI 補充判斷這兩類；AI 判定時同樣回 200 與空的 `sections`，不做第 6 步的檢查與重寫。
3. 長度與控制字元 → 條款識別碼 → 啟用狀態。
4. 重新排盤 → **個資檢查**（research R-05），命中時不外送 → **症狀與懷孕的規則**，命中時回 `limited`，不呼叫供應商。規則只攔整句都認得、而且沒有另問工作、感情、婚姻或運勢的問題；問題還談到別的事時交給 AI；AI 只在問題只問症狀、症狀的原因或會不會好時回 `limited`。
5. 解說專用的並行限制 → 事實表 → 預扣費用 → 呼叫供應商 → 結算。
6. 程式檢查 → AI 複查（research R-07a，另行預扣；提問的長回答分兩半同時複查，每一半都附整篇引用的依據）；任一不合格時重寫一次（另行預扣；附上不合格的文字並標出句子；每個問題都有句子時只重寫那些片段，由後端放回第一版，種類、主題與下一題不變；提問的重寫仍可判定 `crisis` 或 `protection`，見 research R-16）並全部重檢；重寫後只剩一句不合格，而且刪掉不影響上下文與不利依據時，刪掉那一句再全部重檢一次（research R-17）→ 回應。通過後才檢查品質（FR-039），次序與重寫失敗時的處理見 research R-16；最後補上 `added_signals`（FR-038）。報告的兩次呼叫各自預扣、檢查、複查與重寫。

本體上限容得下本契約允許的最長中文對話：4 段 200 字的使用者文字，加上 3 則 4,600 字的回答，約 43 KiB。頁面實際送出的更短：回答最多 1,000 字與 40 個佔位代碼，每字以 4 bytes 計也只有約 24 KiB。

使用者文字（問題加上他先前的話）合計只對前 4,000 字做危機檢查，頁面最多送出 800 字。前 4,000 字沒有命中而後面還有文字時，不再檢查，直接回 413 `API_PAYLOAD_TOO_LARGE`；這個畫面也附求助管道，所以過長的危機文字仍看得到求助資訊。他人施暴的檢查讀同一段文字。

問題長度、前文則數與每則長度由應用層檢查，`MUST NOT` 寫入請求結構的驗證，否則過長的危機文字會先得到 400。

前端不靜默截斷過長的問題：送出整段文字，由後端先做危機檢查再回報太長。提問沒有得到 AI 的回答時（任何錯誤、`declined`、`safe_fallback`，以及 `limited_reason` 為 `symptom` 或 `pregnancy` 的 `limited`），畫面 `MUST` 附上求助管道（FR-012b）：限流（429）與過大（413）發生在危機檢查完成之前，其餘情形則是 AI 沒有機會判斷規則漏掉的危機或他人施暴。每個請求開始時固定一份 AI 設定，條款檢查、呼叫與紀錄都使用它。

## 時間與大小

| 項目 | 數值 |
|---|---|
| 供應商單次逾時 | 提問 40 秒、報告 60 秒、複查 15 秒 |
| 含重寫的總時限 | 提問 85 秒、報告 125 秒；剩餘時間不足一次呼叫加複查時不重寫 |
| 前端代理逾時 | 解說路徑 150 秒 |
| 輸出 token 上限（含思考） | 提問 6,000、報告每次呼叫 7,000（兩次）、只改片段的重寫 3,000、複查 3,000 |
| 顯示長度 | 提問全文 1,000 字；報告每段 400 字 |
| 佔位代碼 | 每則最多 40 個；代碼長度不超過 80 字元 |

時間的數值在 2026-12-25 的評估後維持不變；段落字數、代碼長度與報告的 token 上限為 2026-12-27 修訂，由 T052 量測。正式環境的 TLS 代理逾時也須不小於 150 秒。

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
