# Data Model：AI 白話解說與提問

## 1. 只存在記憶體（不保存、不寫日誌）

| 型別 | 欄位 | 說明 |
|---|---|---|
| `Fact` | `id`、`category`、`text` | 由 002 命盤產生；`id` 為固定代碼 |
| `FactSheet` | `facts`、`undetermined`、`candidate`（`null`、`before`、`after`） | 外送內容的唯一來源（R-05） |
| `Turn` | `role`（`user`、`assistant`）、`text` | 瀏覽器帶回，不可信；最多 6 則 |
| `Draft` | `kind`、`sections[{key, text, fact_ids}]`、`next_questions` | 供應商輸出，尚未檢查 |
| `Answer` | `kind`、`sections[{key, text, basis[]}]`、`next_questions`、`notice_codes` | 檢查通過後的結果；`basis` 由後端產生 |

`Answer.kind`：`answer`、`not_available`（本站沒有這項判定）、`off_topic`、`limited`（醫療、投資、婚姻斷定等）、`safe_fallback`、`crisis`。除 `answer` 與 `limited` 外，文字全部是固定文案。

## 2. 設定

`ProviderProfile`（程式內，隨版本控制）：`code`、`display_name`、`models[{id, input_price, output_price, price_checked_on}]`、`terms_version`、`retention_code`、`training_code`、`api_key_env`。

環境變數：

| 名稱 | 說明 |
|---|---|
| `HBOF_AI_ENABLED` | 預設關閉 |
| `HBOF_AI_PROVIDER`、`HBOF_AI_MODEL` | 必須存在於 `ProviderProfile` |
| `ANTHROPIC_API_KEY` | 密鑰；不得出現在日誌或錯誤訊息 |
| `HBOF_AI_MONTHLY_CAP_USD` | 預設 100 |
| `HBOF_DATABASE_URL` | 密鑰；未設定時 AI 停用，只有開發環境改用記憶體紀錄（R-11） |

## 3. 資料表

**`ai_usage`**（第一階段）

| 欄位 | 限制 |
|---|---|
| `id` | 主鍵 |
| `created_at`、`month` | `month` 為 `Asia/Taipei` 的 `YYYY-MM`，有索引 |
| `provider`、`model`、`prompt_version` | 非空 |
| `purpose` | `question`、`report` |
| `status` | `reserved`、`settled`、`uncertain`、`released` |
| `reserved_microusd`、`actual_microusd` | 整數，不小於 0 |
| `input_tokens`、`output_tokens`、`duration_ms`、`outcome` | 可為空 |

`MUST NOT` 有問題、回答、命盤、IP 或同意紀錄的欄位。

狀態：`reserved` → `settled`（有用量）、`uncertain`（逾時或不明，計入預扣金額）、`released`（確定沒有送出）。本月花費為 `settled` 的實際金額加 `reserved`、`uncertain` 的預扣金額。預扣以單一交易加月份鎖完成。

**`ai_settings`、`ai_settings_log`**（第二階段）：目前的供應商、模型、上限、啟用狀態；每次變更的時間、項目、前後值。後台設定存在時優先於環境變數，金鑰除外。

## 4. 前端狀態

`explain` store：`status`、`agreed_terms`、`turns`、`pending`、`report`、`stopped`。只存在記憶體。命盤的回應改變時全部清空，並丟棄進行中的回答。
