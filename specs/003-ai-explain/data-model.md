# Data Model：AI 白話解說與提問

## 1. 只存在記憶體（不保存、不寫日誌）

| 型別 | 欄位 | 說明 |
|---|---|---|
| `Fact` | `id`、`category`、`candidate`、`params` | 由 002 命盤產生，語言中立。候選命盤的 `id` 加前綴，例如 `before.pillar.month.stem` |
| `FactSheet` | `facts`、`undetermined`、`reference_date`、`reading_version` | 外送內容的唯一來源 |
| `Turn` | `role`（`user`、`assistant`）、`text` | 瀏覽器帶回，不可信；最多 6 則。回答以佔位代碼格式帶回，後端重新驗證代碼 |
| `Draft` | `kind`、`sections[{key, text}]`、`next_questions`、`topics`（提問的主題，只用於檢查，不回傳）、`asks_about_investing`（是否在問投資或買賣，含追問；不回傳）、`mentions_symptom`（這一題是否提到有人正在發生的症狀，寫回答之前先判斷；只用來決定 `see_doctor`）、`limited_reason`（`kind` 為 `limited` 時的類別） | 供應商輸出，尚未檢查；`text` 以佔位代碼引用事實（R-04） |
| `AnswerChanges`、`ReportChanges` | `changes[{section, text, passage}]`；提問另有 `kind`（`none`、`crisis`、`protection`） | 只改片段的重寫回覆（R-16）。`section` 是 `body` 或報告的段落，`passage` 是片段的編號，`text` 是新的文字，留空表示刪掉；後端放回第一版後全部重檢 |
| `Verdict` | `sections[{key, passed, categories[], quotes[{text, category}]}]` | 複查模型的回覆（R-07a）。`quotes` 照抄違規的短句，每段最多三句，只用來標出要重寫的句子 |
| `Answer` | 見 contract | 檢查通過後的結果。`see_doctor` 由後端規則與 `mentions_symptom` 合併而成，為真時不附健康說明（FR-040） |

`changes` 與 `quotes` 的 `text` 不出現在物件的 `repr`，以免進入日誌。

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
| 解讀依據 | 只送符合的項目，以及沒有依據、無法判定的代碼與原因 | 後端依素材 §16.10 算出，見 1.3 |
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
- 年份依據的十年從上述的「今年」起算；只有後段超出 002 流年範圍時，前面的年份照常送，另送一個不帶年份的無法判定。
- `reference_date` 隨回應傳回，頁面顯示「以 YYYY-MM-DD 計」。
- 大運在換運年依當下所在的分段；歸屬未定的分段把兩種可能都列入並標為不可判定。
- 還沒起運、已超出第十步大運，或 002 沒有大運、流年時，不送該項並標為不可判定。

### 1.3 解讀依據

`Fact` 的一種，`category` 為 `signal`。候選命盤各算一份，代碼加 `before.`、`after.`。

| 欄位 | 說明 |
|---|---|
| `id` | 命盤本身：`signal.<主題>.<規則>`，例如 `signal.money.peer_rob`。年份：`signal.y<年>.<主題>.<規則>`，例如 `signal.y2029.work.hurting_officer`。長度不超過 80 字元 |
| `topic` | `work`、`money`、`love`、`family`、`health` |
| `direction` | `favorable`、`unfavorable`、`mixed`、`neutral` |
| `origin` | `traditional`、`compiled`（本站整理，畫面須標明）；`natal.none`、`years.none`、`work.style.none` 只是說明看不出傾向，沒有來源，`direction` 為 `neutral` |
| `level` | 只有健康：`clear`、`slight` |
| `value` | 有選項的規則：做事傾向、創業結論、錢的型態、對象類型的十神、健康的日主五行、官印或殺印 |
| `relief` | 命盤中能緩和的十神代碼；沒有時為空 |
| `year` | 只有年份依據 |
| `evidence` | 依據的事實代碼，至少一項。名詞授權繼承這些事實的 `terms`，另加 `relief` 的十神，因為送給 AI 的說明會提到它們 |
| `partial` | 只看了已知的柱、補上時辰後結論可能改變時為 `true` |

- `value` 的代碼：
  - `signal.work.style.<傾向>`：每種傾向一項，`value` 為 `stable`、`expert`、`lead`、`scholar`、`partner`；都不符合時為 `signal.work.style.none`，`value` 為 `none`。
  - `signal.work.startup`：`either`、`either_careful`、`self`、`self_careful`、`not_fund_first`、`build_first`、`with_partners`、`unclear`，依素材 2.2 的表由上往下。
  - `signal.money.pattern`：`steady`、`swinging`、`mixed`、`unclear`。
  - `work.officer_seal`：`officer`（官印）、`killings`（殺印）、`both`。`love.partner_type`：002 的十神代碼。`health.controlled`：日主的五行 `wood`、`fire`、`earth`、`metal`、`water`。
- `evidence` 只列命盤本身的事實代碼；年份依據列觸發它的命盤那一半，年份另由 `year` 表示，因為後年以後的流年不外送。`none` 與 `unclear` 的項目可以沒有 `evidence`。
  - `evidence` 不列其他解讀依據的代碼；候選命盤的 `evidence` 同樣加 `before.`、`after.`。
  - 地支的本氣或專氣列 `pillar.<柱>.hidden.benqi` 或 `.zhuanqi`；和流年的沖合列 `pillar.<柱>.branch`；命盤內的沖合刑害列 `relation.*`。
  - 緩和只有命盤本身的三條規則才有，年份依據沒有。
- 契約的 `params` 含 `direction`、`origin`、`level`、`value`、`relief`、`year`、`evidence`、`partial`；沒有值的不送。無法判定的健康只有 `reason`（002 的原因代碼）。
- 規則版本 `reading_version` 放在 `FactSheet` 與回應，不放在每項依據。
- **無法判定**以規則為單位：`undetermined` 增加 `signal.<主題>.<規則>`，年份為 `signal.<主題>.years`；原因代碼沿用 002（缺時柱、日柱未定、沒有流年），超出流年範圍沿用 003 既有的 `LIUNIAN_OUT_OF_RANGE`。
  - 缺時柱時，看「有沒有」的規則只要不符合就是無法判定，不逐條推敲補上時辰會不會成立；只看年柱與月柱的 `family.early_*` 除外。
  - 工作與金錢的年份：找到的照常送，另外標 `signal.<主題>.years` 無法判定，因為時干可能帶來更多年份。感情只看日支，不受影響。時辰不詳又超出流年範圍時，原因以時辰為準。
  - 缺時柱時 `work.officer_seal` 不標 `partial`：補上時辰只可能多一種，原來的結論不變。
  - 日柱未定時，健康標 `signal.health.controlled` 無法判定。
- **沒有依據**分兩種，都是可以引用的事實：
  - `signal.<主題>.natal.none`：命盤本身沒有任何有利、不利或好壞都有的依據，而且沒有缺資料。類型說明（`neutral`）不算依據。
  - `signal.<主題>.years.none`：十年內沒有該主題的年份依據，而且沒有缺資料。只有 `work`、`money`、`love`。
- `signal.<主題>.years.caution`（`work`、`money`、`love`）：只由系統附上，不送給 AI，不算依據；`params` 只有 `years`，由小到大列出十年內該主題不利或好壞都有的年份（素材 §16.10.6）。
- 健康不明顯時為 `signal.health.natal.none`；時辰不詳時照樣送出，並帶 `partial: true`，因為健康是依已知的柱計數。`relief` 為空而缺時柱時，該項同樣帶 `partial: true`。
- 顯示文字與固定說明由前端依代碼產生，每個代碼都 `MUST` 有名稱與一句說明，不利與好壞都有的另有做法（素材 §16.10.5）；由測試核對沒有遺漏，並把每一句送進後端紅線規則。健康的句子會被紅線規則擋下，改以逐字測試核對（憲法提案「系統固定文字」）。
- 報告段落與主題的對應：`work`、`money`、`love`、`family` 同名；`wellbeing` 對 `health`；`current_luck` 用各主題今年起三年（含今年）的年份依據。FR-038 的檢查：主題段落看命盤本身的依據，`current_luck` 看這三年。
- 日柱未定時，`summary`、`work`、`money`、`love`、`wellbeing`、`relationships`、`personality` 為 `undetermined`；年柱與月柱都已知時 `family` 仍可寫。時辰不詳時九段都可寫，`family` 說明時柱無法判定。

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

`explain` store：`status`、`agreed_terms_id`、`turns`、`pending`、`report`、`written_report`、`stopped`。只存在記憶體。`report` 是最近一次的結果，`written_report` 是頁面上看得到的那一份：重新產生時留著，取消、失敗、`safe_fallback` 與 `declined` 都不蓋掉；新的 `answer` 到達才換成新的，其中 `unavailable` 的段落沿用前一份寫好的，兩份的 `reference_date` 不同時不混用。命盤的回應改變時全部清空，並丟棄進行中的回答。例外：危機文案不因換命盤而消失，須由使用者確認（FR-012）；同意不受換命盤影響。
