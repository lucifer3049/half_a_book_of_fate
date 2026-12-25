# Data Model：AI 白話解說與提問

## 1. 只存在記憶體（不保存、不寫日誌）

| 型別 | 欄位 | 說明 |
|---|---|---|
| `Fact` | `id`、`category`、`candidate`、`params` | 由 002 命盤產生，語言中立。候選命盤的 `id` 加前綴，例如 `before.pillar.month.stem` |
| `FactSheet` | `facts`、`undetermined`、`reference_date` | 外送內容的唯一來源 |
| `Turn` | `role`（`user`、`assistant`）、`text` | 瀏覽器帶回，不可信；最多 6 則。回答以佔位代碼格式帶回，後端重新驗證代碼 |
| `Draft` | `kind`、`sections[{key, text}]`、`next_questions` | 供應商輸出，尚未檢查；`text` 以佔位代碼引用事實（R-04） |
| `Answer` | 見 contract | 檢查通過後的結果 |

供應商需要的中文由應用層的對照表產生，並有測試核對它與 `frontend/src/labels/codes.ts` 一致。

### 1.1 事實表的內容

| 002 欄位 | 外送 | 說明 |
|---|---|---|
| 四柱、藏干、十神、長生、納音 | 是 | |
| 日主、通根、十神計數、五行分佈、日旬與年旬的空亡 | 是 | |
| 干支關係、伏吟反吟、神煞、格局名稱與候選 | 是 | 格局標明是否為候選 |
| 不可判定項目 | 是 | 只送項目與原因代碼 |
| 大運 | 只送目前與下一步的干支、十神 | 以「目前」「下一步」表示，不送年份與歲數 |
| 流年 | 只送今年與明年的年份、干支、十神、與命盤的關係 | 不送虛歲與分段時刻 |
| 胎元、命宮、身宮 | 否 | 會進一步縮小可能的生日；問到時回 `see_chart` |
| 生肖、星座、旺相休囚死、自坐、司令、小運（002 第十八輪新增）、各柱自己的空亡（`pillar_void`，002 第十九輪新增） | 否 | 星座、司令、小運會進一步縮小可能的生日；旺相休囚死容易被說成旺衰；柱空亡只列出，不據以判定哪一柱落空。問到時回 `see_chart`；AI 自行寫出這些事實即不合格（FR-003） |
| 其他大運與流年 | 否 | 問到時回 `see_chart` |
| 性別 | 否 | 大運順逆已由後端算好 |
| `calendar`、`meta`、交運時刻、真太陽時比較、邊界旗標 | 否 | 含日期、時刻或地點資訊 |

### 1.2 「目前」的定義

- 基準時刻為後端可注入的時鐘。
- **流年**以立春時刻決定，立春時刻取自共用曆法層：早於當年立春時，「今年」為前一個西元年的那一筆。例：2027 年 1 月的「今年」是 2026 丙午，「明年」是 2027 丁未。002 的流年分段依西元年元旦裁切，`MUST NOT` 用來決定今年。
- 立春之前，頁面附固定說明：「立春前仍算丙午年；命盤頁的 2027 丁未從立春開始」（年份與干支由系統填入）。
- **大運**以基準時刻換算為命盤時區後，與 002 的大運分段比對。
- `reference_date` 隨回應傳回，頁面顯示「以 YYYY-MM-DD 計」。
- 大運在換運年依當下所在的分段；歸屬未定的分段把兩種可能都列入並標為不可判定。
- 還沒起運、已超出第十步大運，或 002 沒有大運、流年時，不送該項並標為不可判定。

## 2. 設定

`ProviderProfile`（程式內，隨版本控制）：`code`、`display_name`、`api_key_env`、`models[{id, input_price, output_price, price_checked_on, retention_code, training_code, terms_version, review_model{id, input_price, output_price, price_checked_on}}]`。

條款識別碼 `terms_id` 由供應商、模型、複查模型、`terms_version` 與外送欄位版本組成；啟動時驗證全站唯一。任何一項改變，識別碼就改變並須重新同意。

環境變數：

| 名稱 | 說明 |
|---|---|
| `HBOF_AI_ENABLED` | 預設關閉 |
| `HBOF_AI_PROVIDER`、`HBOF_AI_MODEL` | 必須存在於 `ProviderProfile` |
| `ANTHROPIC_API_KEY` | 密鑰；不得出現在日誌或錯誤訊息 |
| `HBOF_AI_MONTHLY_CAP_USD` | 預設 100 |
| `HBOF_AI_HOURLY_CAP_USD` | 預設 10；不得大於每月上限 |
| `HBOF_AI_RATE_PER_MINUTE`、`HBOF_AI_RATE_BURST` | 預設 60、20 |
| `HBOF_AI_SOURCE_CONCURRENCY`、`HBOF_AI_TOTAL_CONCURRENCY`、`HBOF_AI_QUEUE_LIMIT` | 預設 4、16、16 |
| `HBOF_DATABASE_URL` | 密鑰；未設定時 AI 停用，只有開發環境改用記憶體紀錄（R-11） |

## 3. 資料表

**`ai_usage`**（第一階段）

| 欄位 | 限制 |
|---|---|
| `id` | 主鍵 |
| `created_at`、`month` | `month` 為 `Asia/Taipei` 的 `YYYY-MM`，有索引 |
| `provider`、`model`、`prompt_version` | 非空 |
| `purpose` | `question`、`report`、`review` |
| `status` | `reserved`、`settled`、`uncertain`、`released` |
| `reserved_microusd`、`actual_microusd` | 整數，不小於 0 |
| `input_tokens`、`output_tokens`、`duration_ms`、`outcome` | 可為空 |

`MUST NOT` 有問題、回答、命盤、IP 或同意紀錄的欄位。

狀態：`reserved` → `settled`（有用量）、`uncertain`（逾時或不明，計入預扣金額；啟動時把上次中斷留下、超過 5 分鐘的 `reserved` 改為此狀態）、`released`（沒有送出，或供應商明確回錯且沒有用量）。本月花費為 `settled` 的實際金額加 `reserved`、`uncertain` 的預扣金額。本小時花費以 `created_at` 所在的整點計算，算法相同。預扣以單一交易加月份鎖完成，同時檢查兩個上限。

**`ai_settings`、`ai_settings_log`**（第二階段）：目前的供應商、模型、每月與每小時上限、啟用狀態；每次變更的時間、項目、前後值。後台設定存在時優先於環境變數，金鑰除外。

## 4. 前端狀態

`explain` store：`status`、`agreed_terms_id`、`turns`、`pending`、`report`、`stopped`。只存在記憶體。命盤的回應改變時全部清空，並丟棄進行中的回答。例外：危機文案不因換命盤而消失，須由使用者確認（FR-012）；同意不受換命盤影響。
