# spec 審查報告：001-calendar-foundation（共用曆法基礎層）— 設計定案複審（tasks T001，第 2 輪）

## 1. 審查資訊

| 項目 | 內容 |
|---|---|
| 角色 | spec（複審） |
| 審查 agent | Claude Code（claude-opus-5-5），獨立 agent。依 common-rules「複審」規定，只讀了上一輪同角色報告；未讀其他 agent 的報告（本 feature 沒有其他報告） |
| skill 版本 | sdd-review 1.0.0 |
| 專案設定檔 | 無。找過 `AGENTS.md`、`CLAUDE.md`、`GEMINI.md` 指定的路徑，以及 `docs/review-profile.md`、`.review-profile.md`，都不存在。暫用設定見下方「暫用審查設定」 |
| 日期 | 2026-12-15 |
| Feature | `specs/001-calendar-foundation/` |
| Commit | `4df67079849f4d537392ef4a246ac04449e8cf01`；未提交變更：無（`git status --short` 為空；本報告是唯一新增的檔案） |
| 比較基準 | spec 角色不適用。修正的 diff 為 `0dab332..4df6707`（10 個檔案，+555／−114）；`git merge-base HEAD main` = `af452a1b264dd2f0e675a54550f74ce7a0395291` |
| 涵蓋 task | T001（設計定案審查）。審查對象是 T001–T172 的文件內容；所有 task 都是 `- [ ]`，還沒有程式碼 |
| 不在範圍 | 沒有程式碼可審，不跑任何專案測試；不審 `.specify/templates/` 與 scripts；`專案素材/` 只審本 feature 引用的章節（`li-fa-he-xin.md` §2、§8–§11；八字素材 §6、§17.3、§19；紫微素材 §3.1）；農曆月首沒有逐列重算（上一輪已抽查，這次 diff 沒有改動） |
| 上一輪報告 | `reviews/spec-review-2026-12-15.md`（結論 FAIL：P1 1、P2 2、P3 8） |
| 報告路徑說明 | 檔名依呼叫端指定，存為 `reviews/spec-review-2026-12-15-r2.md`。sdd-review 預設檔名是 `20261215-spec-claude-2.md`；coordinator 彙整時請以本路徑為準 |

### 暫用審查設定（依 `references/project-profile-template.md`，從專案文件整理）

- **框架與技術棧**：Spec Kit（`.specify/`、`specs/<NNN>-<name>/`）；後端 Python／FastAPI；報告語言 zh-TW（`AGENTS.md`「Language & Platform Conventions」）。
- **必讀**：`AGENTS.md`；`.specify/memory/constitution.md` v2.0.0（最高權威；原則 II、V、VI 與 VII 的核心安全底線是 NON-NEGOTIABLE）；`專案素材/` 的對應章節（領域規則的權威，曆法事實以 `li-fa-he-xin.md` 為準）。
- **文件位置**：與 Spec Kit 預設相同。ADR 的角色由 `plan.md`（OD、TD、D、R0–R11、Complexity Tracking）與 `research.md`（R-01～R-17）擔任；主分支 `main`；報告資料夾 `specs/001-calendar-foundation/reviews/`。
- **Constitution 重點**：I（權威順序；上下游矛盾時先釐清上游）、II（確定性；歷史時區與 DST）、IV（候選並列，不強行給單一答案）、V（TDD、獨立權威 ±1 分鐘、不循環驗證、驗證誠信）、VII（日誌與錯誤不含個資）、流程第 3 點（兩道審查）、第 7 點（素材變更）。
- **架構邊界**：`hbof.calendar.domain` 不 import FastAPI、Skyfield、zoneinfo；其他模組只從 `hbof.calendar` 匯入（plan Project Structure、python-interface §1、T025、T005 `TID251`）。
- **可以執行的指令**：唯讀 git 指令；在系統暫存資料夾用拋棄式 venv 與腳本做獨立驗算。
- **獨占指令**：無（還沒有服務與資料庫）。
- **禁止執行**：修改任何既有檔案、commit、checkout／stash 等改變工作目錄狀態的指令、把套件裝進 repo、在 repo 產生報告以外的檔案。

## 2. 審查摘要

本輪先逐條核對上一輪的 SPEC-001～SPEC-011 與 6 項「需要人工確認」，再重新獨立審查 4df6707 之後的全部設計文件（spec、plan、research、data-model、contracts、quickstart、tasks、素材 §19）。

**上一輪全部 11 個問題都已實質處理**：
- 素材案例 4 已改為丙午。本輪用寿星重跑，§19 案例 1–6 全部一致。
- 窗口定義已補上。
- PyEphem 交叉核對擴大到全範圍。本輪實測 2,412 個「節」，寿星與 PyEphem 最大相差 18.44 秒，T052 的 60 秒門檻做得到。
- 其餘 P3 也都落實到文件與 tasks。

修正代理人自己指出的 1945 年切換描述，本輪以 tzdata 確認：上一輪報告寫錯了，R-11 的新寫法正確。

本輪新發現 1 個 P2：DST 期間的**所有**日期都有這個問題，不只切換日。等級 C／D 的整日窗口換成當地標準時刻後，會跨兩個民用日。FR-022「日柱依該民用日期計算」與限制說明 `LATE_ZI_ADVANCE_POSSIBLE` 都沒有考慮這種情況。因此：
- 在 `no_advance` 設定下，日柱看起來唯一，實際上不唯一；
- 在預設 `advance` 下，限制說明是誤報。

這個缺口在上一輪之前就存在，不是這次修正造成的，但上一輪漏審。另有 4 個 P3，都是窗口的對外表示、契約，或文件字面上的小不一致。

**結論：PASS WITH WARNINGS**（沒有 P0／P1；有 1 個 P2 需要追蹤）

| P0 | P1 | P2 | P3 | 待確認 |
|---|---|---|---|---|
| 0 | 0 | 1 | 4 | 0 |

**對 T002 的建議**：設計可以定案。SPEC-R2-001 只影響 US3（T115–T128），不影響 Phase 1、Phase 2、US1、US2。建議負責人核准定案時一併裁決 SPEC-R2-001 的處理方式（以 `/speckit-clarify` 補一條即可），並在撰寫 T115／T116／T118 的 Red 測試之前寫回 spec／data-model／tasks。

## 3. 問題清單

### SPEC-R2-001 [P2] DST 期間（不限切換日）等級 C／D 的窗口換成標準時刻後跨兩個民用日：「依民用日期計算日柱」與 `LATE_ZI_ADVANCE_POSSIBLE` 的觸發條件都沒有考慮

- **證據等級**：程式碼確認（文件推導，加上 tzdata 實算窗口）
- **類型**：缺陷（spec 內部矛盾，邊界條件）
- **位置**：
  - `spec.md:211`（FR-003：日期、日干支、晚子時「`MUST` 以當地標準時刻為準」）
  - `spec.md:242`（FR-022：「等級 C、D 的日干支與農曆日期依該民用日期計算……當晚子時設定為『進一日』時，限制說明 `MUST` 註明若實際出生時刻落在 23:00–24:00……進位為次日」；同條也要求「只回傳能唯一判定的欄位」）
  - `spec.md:192`（Edge Case：DST 期間鐘錶 00:30 為前一日 23:30 標準時刻）
  - `data-model.md:132`（`LATE_ZI_ADVANCE_POSSIBLE`：「等級 C、D 且 `late_zi_day = advance`」）
  - `data-model.md:120`（`LATE_ZI_HOUR` 對等級 B 寫「含 DST 處理後」，等級 C／D 沒有對應說明）
  - `data-model.md:253`（`judgment_basis = clock_shichen_input`）
  - `tasks.md` T115（約 515–527 行）、T116（「C、D 不因晚子時設定並列次日候選」）、T117、T118（「`LATE_ZI_ADVANCE_POSSIBLE` 只在 C、D 且 `advance` 時出現」）
- **對應規範**：spec FR-003、FR-022、FR-023；constitution 原則 II（歷史時區與 DST 語意 `MUST` 明確）、原則 IV（「`MUST` 並列候選…`MUST NOT` 強行給出單一答案」）、原則 I-3（上下游矛盾先釐清上游）
- **描述**：依 R2 的窗口定義（實際時刻的集合），DST 期間任一日 D 的等級 C 窗口，換成當地標準時刻是 `[D−1 23:00, D 23:00)`，不是 `[D 00:00, D+1 00:00)`。因此：
  1. **`late_zi_day = no_advance`**：窗口開頭一小時（鐘錶 D 00:00–01:00）在標準時是 D−1 的晚子時，不進日 ⇒ 日柱為 D−1；其餘時段日柱為 D。日柱（以及有效農曆日期）**不唯一**。FR-022「依該民用日期計算」卻會回傳唯一的 D，與同條「只回傳能唯一判定的欄位」、FR-003 和原則 IV 矛盾，而且沒有任何限制說明提到這個情況。
  2. **`late_zi_day = advance`（預設）**：開頭的 D−1 晚子時進日後仍是 D，日柱實際上唯一，所以結果正確。但窗口內**沒有**標準時刻 D 23:00–24:00（鐘錶 D 23:00–24:00 是標準時 22:00–23:00，屬亥時）。FR-022 和 data-model §1.5 仍要求加上 `LATE_ZI_ADVANCE_POSSIBLE`（「若實際出生於 23:00–24:00 將進為次日」），這是**誤報**。讀者照鐘錶時間理解，會得到錯誤的提示。
  3. 等級 D（農曆輸入）換成公曆後走同一條路徑，問題相同。
  4. 等級 B 的相關情形沒有對應測試，雖然 data-model §1.4 已用「含 DST 處理後」涵蓋：
     - 鐘錶早子時 → 標準時前一日晚子時（應輸出 `LATE_ZI_HOUR`）；
     - 鐘錶晚子時 → 標準時亥時（唯一判定為亥時，不是子時）。

     此外 `judgment_basis = clock_shichen_input` 的字面意思（時辰由輸入給定）與實際判定出的時辰不同。

  T115 的 DST 案例只有切換日（1979-07-01、1979-09-30）。1979-07-01 的標準時窗口剛好是 `[07-01 00:00, 07-01 23:00)`，看不出這個問題。
- **發生條件**：等級 C／D（以及等級 B 的子時）、出生日期在 DST 期間。`Asia/Taipei` 的 1946–1961、1974、1975、1979 每年約 4–7 個月都屬於這種情況，也包括其他有 DST 的時區。第 1 點另外需要 `late_zi_day = no_advance`。
- **實際影響**：
  - 非預設設定下，會以單一答案回傳不唯一的日柱與有效農曆日期。下游八字、紫微會以此排盤；如果實際出生在鐘錶 00:00–01:00，日柱就錯一天。
  - 預設設定下，限制說明給出錯誤的提示。
  - 素材 §8.7 特別強調台灣 DST 族群（spec 也以此列為邊界案例），而這個族群裡「時辰不詳」的輸入很常見。
- **證據**：拋棄式腳本 `r2/dstday.py`（第 5 節），以 `zoneinfo` 算出鐘錶讀數落在窗口內的實際時刻，再換成標準時：
  - `grade C 1979-08-15`：UTC `08-14 15:00Z`–`08-15 15:00Z`，標準時 `08-14 23:00..08-15 22:59`
  - `grade B early_zi 1979-08-15`：標準時 `08-14 23:00..08-14 23:59`（前一日晚子時）
  - `grade B late_zi 1979-08-15`：標準時 `08-15 22:00..08-15 22:59`（亥時）
  - `grade C 1979-09-30`：標準時 `09-29 23:00..09-30 23:59`（DST 結束日；`no_advance` 下同樣橫跨 09-29 與 09-30）
- **改善方向**：以 `/speckit-clarify` 補一條，例如：
  - 等級 C／D 的日柱與有效農曆日期，依窗口內實際時刻換成標準時刻後套用晚子時設定。
  - 結果不唯一時，日柱列為不可判定，或並列候選；並新增或改寫限制說明，說明「鐘錶 00:00–01:00（DST）為前一日晚子時」。
  - `LATE_ZI_ADVANCE_POSSIBLE` 改為「窗口內含標準時晚子時且會改變日柱」時才觸發。
  - 在 T115／T116／T118 加入：1979-08-15 等級 C 的 `advance`／`no_advance` 兩組案例、等級 B 鐘錶早子時與晚子時的 DST 案例；預期值以字面量撰寫。
  - 順帶釐清等級 B 在 DST 下 `judgment_basis` 的值。

  另一種做法是負責人明訂「等級 C／D 一律以鐘錶日期為準」作為流派規則。這樣做需要在 spec 說明它與 FR-003 的例外關係，並修正 `LATE_ZI_ADVANCE_POSSIBLE` 的文字，避免誤報。

### SPEC-R2-002 [P3] 請求欄位 `occurrence` 在契約中帶 `enum`，非法值會回傳輸層 400，與 FR-031／TD-1「請求 schema 只檢查型別」不一致，也與 `zi_part` 的處理方式不一致

- **證據等級**：程式碼確認
- **類型**：文件不一致
- **位置**：
  - `contracts/openapi.json:812-818`（`Occurrence` = `enum ["first","second"]`）
  - `contracts/openapi.json:1155-1158`（`BirthMomentRequest.occurrence` 以 `$ref` 引用同一個 schema）
  - `spec.md:288`（FR-031：「公開端點的請求 schema 只檢查型別；欄位範圍與值的合法性……`MUST NOT` 以傳輸層的 400 代替」）
  - `plan.md:209`（TD-1）
  - `contracts/openapi.json` `TimeInput.zi_part`（約 1106 行：`type: string`，「其他值回 CAL_INVALID_DATETIME（領域驗證）」）
- **對應規範**：FR-031、plan TD-1、T001 指定確認項 TD-1
- **描述**：
  - `occurrence: "third"` 會在 Pydantic 層失敗，回 400 `API_REQUEST_MALFORMED`；同樣是不合法的列舉值，`zi_part: "noon"` 則由領域回 422 `CAL_INVALID_DATETIME`。
  - R9 要求等級 B／C／D 忽略 `occurrence`。但等級 B／C／D 若帶非法值，會在 schema 層就回 400，永遠到不了「忽略」那一步。
  - FR-031 括號內列舉的欄位沒有 `occurrence`，可以解讀成「列舉以外的欄位不受此限」。但同句第一個子句「只檢查型別」是通則，enum 檢查屬於值的合法性。
  - 因為 `Occurrence` 也被回應 schema 共用，實作若直接照契約產生 Pydantic 模型，必然得到 400。T011 的契約相等檢查會把這個行為鎖住。
- **發生條件**：呼叫端送出 `first`／`second` 以外的字串。
- **實際影響**：對外錯誤碼和 spec 的通則不一致。影響小：400 的 `details.fields` 只含已知欄位名 `occurrence`，不洩漏個資。
- **改善方向**：二擇一，並寫回 R-10：
  - (a) 拆出請求用的 `OccurrenceInput`（`type: string`，不帶 enum），非法值由領域回 `CAL_INVALID_DATETIME`，與 `zi_part` 一致；
  - (b) 在 FR-031／TD-1 明列例外：「`occurrence` 與 `time.precision`（discriminator）屬型別層級，非法值回 400」。

  另外，T090 或 T108 補一個非法 `occurrence` 值的案例。

### SPEC-R2-003 [P3] `kind = window` 的對外表示只有起訖界與起點偏移：窗口跨標準偏移變更或集合不連續時會遺失資訊，也沒有測試

- **證據等級**：程式碼確認（tzdata 實測）
- **類型**：建議（FR-028 可核對性）
- **位置**：
  - `data-model.md:177-182`（`window_start_utc`／`window_end_utc` 為界；`utc_offset`、`standard_offset`、`is_dst` 取窗口起點）
  - `contracts/openapi.json:1264`（同上）
  - `data-model.md:123`（`DST_IN_EFFECT` 以窗口任一部分處於 DST 判定）
  - `data-model.md:327`（Evidence 的偏移欄位「同 §2.3」）
  - `research.md:311`（集合不連續時以集合本身為準）
  - `tasks.md` T115、T117（只有台灣與 Apia 的案例）
- **對應規範**：FR-028（判定 `MUST` 附 UTC 偏移與是否處於夏令時間等可核對的中間值）；constitution 原則 IV
- **描述**：本項回應呼叫端交辦的確認點 2 與 4。
  1. **單一偏移值**：窗口跨 DST 切換時（例如 1979-09-30 等級 C，起點 +09 DST、尾段 +08），`DST_IN_EFFECT` 會觸發，可以看出窗口含 DST。但窗口跨**標準偏移變更**時，沒有任何旗標或欄位提示，例如：
     - `Asia/Taipei` 1945-09-21 等級 C：窗口 25 小時，前段 +09、後段 +08，兩段 `dst()` 都是 0；
     - `Asia/Seoul` 1954、1961 的 +09↔+08:30；
     - `Asia/Shanghai` 1901 年前 LMT。

     這時 Evidence 只顯示起點的 +09，不足以讓人核對整個窗口。判定本身以實際時刻集合計算，**不會算錯**，所以這是可核對性的問題，不是正確性的問題。
  2. **集合不連續**：R-11 的說法正確，台灣全部切換都是連續的；但真實的不連續例子存在。`America/St_Johns` 1987–2011 年在當地 00:01 切換，實測：
     - 2010-11-06 等級 C 的集合是 `[11-06 02:30Z, 11-07 02:30Z) ∪ [11-07 02:31Z, 11-07 03:30Z)`；
     - 2010-11-07 是 `[11-07 02:30Z, 02:31Z) ∪ [11-07 03:30Z, 11-08 03:30Z)`。

     對外只給起訖界時，呼叫端會把中間 59 分鐘的空洞當成窗口的一部分。「以集合本身為準」這個 `MUST` 也沒有任何測試。
  3. **跳過的時段不會造成不連續**：只有重複時段、而且窗口邊界嚴格落在重複的鐘錶區間內時，才會不連續。R-11 的定義本身合理，呼叫端交辦確認點 4 判定為 sound。
- **發生條件**：窗口內有標準偏移變更，或有非整點的切換。
- **實際影響**：核對與呈現的層面；不影響干支計算。
- **改善方向**（擇一，成本由低到高）：
  - (a) 在 data-model §2.3 與 openapi 描述寫明這是已知限制：「窗口跨偏移變更時，`window_end_utc − window_start_utc` 不等於名目長度；偏移欄位只代表起點」；
  - (b) 加上窗口終點側的 `utc_offset_end`、`standard_offset_end`、`is_dst_end`（契約變更，實作前改成本最低）；
  - (c) 新增限制說明代碼（例如 `OFFSET_CHANGE_WITHIN_WINDOW`；需要改 spec FR-022 的代碼表）。

  不論選哪一種，都建議在 T115 加一個 1945-09-21 等級 C 的案例，以及一個 `America/St_Johns` 2010-11-06 等級 C 的不連續案例，以字面量斷言集合與候選。

### SPEC-R2-004 [P3] spec 字面上的兩處層級問題：FR-004「兩種錯誤只適用於等級 A」與 FR-022 窗口集合為空時回 `CAL_NONEXISTENT_LOCAL_TIME` 字面衝突；FR-023 把規範內容交給下游的 data-model

- **證據等級**：程式碼確認
- **類型**：文件不一致
- **位置**：
  - `spec.md:212`（FR-004：「本條的兩種錯誤只適用於等級 A 的精確時刻」）
  - `spec.md:67`（Clarification：「這兩個錯誤只適用於等級 A 的精確時刻……若集合為空……回傳 `CAL_NONEXISTENT_LOCAL_TIME`」）
  - `spec.md:242`（FR-022 最後一句）
  - `research.md:291`（R-10 正確寫為「另加」）
  - `spec.md:253`（FR-023：「各旗標是否輸出與判定方式依 data-model §1.4『等級 B／C／D』欄」）
- **對應規範**：constitution 原則 I（權威順序 spec ＞ plan ＞ …；spec `MUST` 寫明功能需求與邊界情境）
- **描述**：本項回應呼叫端交辦的確認點 5。
  - 窗口集合為空時回 `CAL_NONEXISTENT_LOCAL_TIME`、`details` 同 FR-004，與 spec、契約、錯誤優先序在**實質上一致**：
    - R-10 把它放在同一個優先位置；
    - openapi 的 422 `x-error-codes` 已涵蓋這個錯誤碼；
    - `details` 白名單不含日期時刻；
    - SC-007 的「不產出部分結果」成立；
    - T115 有 1979-07-01 早子時與 Apia 的案例。

    語意上也合理：輸入不對應任何真實時刻，就是「不存在的當地時刻」，也不需要新增錯誤碼。問題只在 FR-004 和 Clarification 的字面寫成「只適用於等級 A」，與 FR-022 互相矛盾。實作者讀 FR-004 可能以為等級 B／C／D 永遠不會出現這個錯誤碼。
  - FR-023 以「依 data-model §1.4」決定等級 B／C／D 的旗標行為。括號內有摘要，但 `LATE_ZI_HOUR` 對等級 B 的條件、`YEAR_BOUNDARY_DIFFERS` 的頂層規則等，只寫在 data-model。這等於由下游文件決定 spec 的行為，與權威順序相反。
- **改善方向**：
  - FR-004 與 Clarification 改成「本條的觸發條件（精確時刻不存在或重複）只適用於等級 A；等級 B、C、D 只在窗口集合為空時回 `CAL_NONEXISTENT_LOCAL_TIME`（FR-022）」。
  - FR-023 把 data-model §1.4 表格中的規範性規則（每個旗標在等級 B／C／D 輸出或不輸出、觸發條件）寫成 spec 條文，或註明「data-model 只是展開，與本條衝突時以本條為準」。

### SPEC-R2-005 [P3] 素材 §19 案例 4 更正後沒有升版，也沒有勘誤註記；fixture provenance 無法區分更正前後的素材

- **證據等級**：程式碼確認
- **類型**：建議（可追溯性）
- **位置**：
  - `專案素材/ba-zi-kai-fa-zi-liao-gui-ge-shu.md:3`（`version: 2.1.0`，4df6707 前後相同）
  - 同檔 `:977`（案例 4 已改為丙午，同檔沒有勘誤註記）
  - `plan.md:155`（流程第 7 點列：「fixture provenance 記錄素材章節」）
  - `tasks.md` T049a、T049b
- **對應規範**：constitution「開發流程與品質關卡」第 7 點；原則 I（可追溯）
- **描述**：
  - 修正已依第 7 點在 spec Clarifications、plan 和 tasks 列出受影響的 spec 與測試，治理面成立。
  - 素材本身仍標 2.1.0，沒有勘誤紀錄。後續 Feature 002（八字）的讀者，或 T049a 產生的 provenance，都無法從素材版本看出案例 4 已經更正。素材 §0 與第 1039 行的慣例是變更時升版並記錄。
- **改善方向**：
  - 由負責人把素材升為 2.1.1（勘誤），並在素材內加一行勘誤註記（日期、案例 4 戊午 → 丙午、依據五鼠遁與寿星）。
  - T049a、T049b 的 provenance 除章節外，再記錄素材版本或 commit SHA。

## 4. spec 角色審查結果

### 4.0 上一輪問題逐條核對

| 上一輪 ID | 狀態 | 修正位置（已逐一核對）與說明 |
|---|---|---|
| SPEC-001 [P1] 案例 4 時柱 | ✅ 已修正 | 素材 `ba-zi-…:977` 改為 `癸卯 乙丑 丁酉 丙午`。spec Clarifications 2026-12-15（`spec.md:66`）、US2 #1（`:113`）、SC-003（`:315`）、plan V-3（`:115`）與流程第 7 點列（`:155`）、R-13（`research.md:376`）、T049a、T049b（字面值 39／1／33／42，本輪驗算甲子序號正確）、T106 都已同步。本輪寿星重跑 §19 案例 1–6 全部一致（第 5 節）。素材版本問題另見 SPEC-R2-005 |
| SPEC-002 [P2] 窗口遇 DST | ✅ 已修正 | 窗口＝實際時刻集合（spec Clarification `:67`、FR-004 `:212`、FR-022 `:242`、Edge Case `:190`；data-model §2.3 `:188`、§3 `:382`；R-10 `:291`；R-11 `:309-317`）；T088、T115、T117、T123、T126 有對應的案例與實作說明。本輪以 tzdata 核對 R-11 的每一個切換時刻與窗口端點，全部正確（第 5 節）。不過「非切換日的 DST 期間」仍有缺口，見新問題 SPEC-R2-001 |
| SPEC-003 [P2] SC-005「節」只有單一來源 | ✅ 已修正 | PyEphem 擴大到全範圍（plan R1、V-4 `:116`；spec SC-005 `:317`、Assumptions `:337`；R-13 表與原則 V 解讀；T044「列集合相同」；T051「缺列即失敗」；quickstart §4、§7）。可行性：本輪實測寿星 vs PyEphem 全部 2,412 個「節」，TT 最大差 18.44 秒（p99 15.78 秒），超過 60 秒的筆數為 0，T052 的停止規則不會因精度而誤觸發 |
| SPEC-004 [P3] T049a 細節 | ✅ 已修正 | T049a (a) 案例選取限制、(b) sect 對照與 `not_covered` 組合、(c) 除夕年界 `not_covered`；R-13 已寫明。sect 對照與上一輪實測一致 |
| SPEC-005 [P3] 工具獨立性守門 | ✅ 已修正 | T040 另禁止 `skyfield`／`jplephem`（含 `importlib`），以明列檔名的允許清單豁免 `dump_skyfield_delta_t.py`，並附自我檢查案例；R-13、plan V-4、quickstart §7 一致。tools 腳本中沒有其他需要 skyfield 的 |
| SPEC-006 [P3] [P] 任務同寫 research.md | ✅ 已修正 | T006–T010、T045、T049 改為交給 T010a／T049c 寫回（非 [P]）；依賴說明列出其餘寫回任務都不是 [P]（`tasks.md:785`）。T167 雖是 [P]，但 Phase 8 沒有其他任務同時編輯 research.md，說明合理 |
| SPEC-007 [P3] `MomentWindow` vs `NormalizedMoment` | ✅ 已修正 | data-model §2.3 改為與 openapi 相同的 `kind` 雙形態；§2.14、T027 已移除 `MomentWindow`（全文已無殘留）；openapi 描述補齊。單一偏移值的限制見 SPEC-R2-003 |
| SPEC-008 [P3] 錯誤優先序 vs 管線 | ✅ 已修正 | data-model §3 把經度檢查移到時區解析前，並宣告以 R-10 為唯一真相（`:393`）；R-10 補上例子；T090 補上組合案例。本輪逐步比對，管線順序與 R-10 一致 |
| SPEC-009 [P3] 農曆等級 E、多餘欄位 | ✅ 已修正 | 新增 `LunarDateParts`（openapi、python-interface §1、data-model §2.1／§2.2、R-10）；`zi_part`、`occurrence` 忽略規則；T088、T115、T121 有對應案例。另發現 `occurrence` 非法值的處理不一致，見 SPEC-R2-002 |
| SPEC-010 [P3] 窗口的邊界旗標 | ✅ 已修正 | data-model §1.4「等級 B／C／D」表（`:114-124`）、spec FR-023（`:253`）、T117、T125。spec 委派給 data-model 的層級問題見 SPEC-R2-004；DST 期間 C／D 的晚子時限制說明見 SPEC-R2-001 |
| SPEC-011 [P3] 5 秒門檻餘裕 | ✅ 已修正 | plan TD-6、風險表；R-08「門檻餘裕」；T043、T102 要求重新量測並分期間列出最大差。已註明原型數值只供參考 |

| 上一輪「需要人工確認」 | 狀態 | 說明 |
|---|---|---|
| 1. SPEC-001 修正素材 | ✅ 已處理 | 同上 |
| 2. SPEC-002 以 clarify 決定 | ✅ 已處理 | 負責人 2026-12-15 核准，已寫入 spec Clarifications（plan R2） |
| 3. SPEC-003 單一來源或擴大 | ✅ 已處理 | 選擇擴大（plan R1） |
| 4. 遞移依賴的核准範圍 | ✅ 已處理 | plan「遞移依賴政策」（`plan.md:193`，負責人 2026-12-15 核准）。它以「隨直接依賴一併核准」的方式處理憲法「新增第三方依賴須說明並取得同意」，負責人有明示同意，不構成違反 |
| 5. Constitution Sync Impact Report 的 `TODO(CALENDAR_LIB)` | ◐ 已記錄，尚未結案 | plan「後續追蹤」（`plan.md:246`）寫明屬憲法 PATCH 修訂，須另行取得核准。不阻擋本 feature，但目前沒有追蹤人與期限 |
| 6. 建立審查設定檔 | ✅ 已處理（決定不建立） | 負責人 2026-12-15 決定本次不建立，保留為建議（`plan.md` 後續追蹤）。本輪仍使用暫用設定 |

### 4.0.1 修正代理人提出的五點（獨立判斷）

1. **1945-09 台灣切換**：**R-11 正確，上一輪報告錯誤。**
   - tzdata 2025c 實測：`UTC 1945-09-20 16:00`，當地 `1945-09-21 00:59:59`（+09:00）之後是 `1945-09-21 00:00`（+08:00）。重複的時段是 09-21 的早子時；兩段 `dst()` 都是 0，屬於標準偏移變更。
   - 上一輪報告第 5 節（`spec-review-2026-12-15.md:292`）寫成「1945-09-21 00:00→前一日 23:00」，是上一輪的勘誤；舊報告依規定不修改。
   - 附帶結果：1945-09-21 早子時的兩段時刻，換成標準時刻都是 00:00–01:00，時辰唯一，不會觸發 `HOUR_AMBIGUOUS_UNDER_DST`。
2. **window 只存一組偏移**：
   - 判定以集合計算，不受影響。
   - 跨 DST 時有 `DST_IN_EFFECT`，可以看出窗口含 DST。
   - 跨**標準偏移變更**（1937 年除外，因為 1937 的跳過時段不在窗口內；1945 年、首爾、上海 LMT）時，沒有任何訊號。
   - 不需要新增錯誤碼。建議最少在文件寫明這是已知限制，或加上終點側的偏移欄位（SPEC-R2-003，P3）。
3. **請求端的 `Occurrence` enum**：與 TD-1／FR-031 的通則不一致，也與 `zi_part` 的處理方式不一致。建議拆出請求用的 schema，或明列例外（SPEC-R2-002，P3）。
4. **集合不連續**：說法 sound。只有窗口邊界嚴格落在重複鐘錶區間內才會發生，台灣不會發生。真實例子是 `America/St_Johns` 2010-11-06／07 的整日窗口（59 分鐘空洞）。建議在契約描述註明 `window_*` 只是界，並補一個測試（SPEC-R2-003）。
5. **集合為空時回 `CAL_NONEXISTENT_LOCAL_TIME`**：與 R-10 優先序、契約 `x-error-codes`、`details` 白名單、SC-007 一致，語意合理。只有 FR-004 與 Clarification 的字面「只適用於等級 A」需要修正（SPEC-R2-004，P3）。

### 4.1 追溯表（4df6707 變動相關的列；其餘列已重新核對，與上一輪 §4.1 相同且仍成立）

| 需求 | AC（spec） | plan／research／data-model | 測試 task | 實作 task |
|---|---|---|---|---|
| FR-004 | Edge 不存在／重複（等級 A） | R-10、R-11；dm §2.1、§3；S-1 | T088、T090、T094、T115、T158 | T097、T126 |
| FR-005 | US4 #6 | S-3；dm §2.1（`LunarDateParts`） | T119、T121 | T126、T127 |
| FR-021 | US3 #1–#5；Edge E／F（含農曆只知年份） | dm §2.2；R-10 | T115、T121 | T123、T127 |
| FR-022 | US3 #1–#5；Edge「窗口遇 DST 切換」 | dm §2.3、§1.5；R-11；plan R2 | T115、T116、T118、T120（**DST 期間非切換日的 C／D 缺**，SPEC-R2-001） | T123、T126 |
| FR-023 | US3 #6 | dm §1.4（含等級 B／C／D 表）；plan R10 | T117、T148 | T125、T153 |
| FR-028 | US1 Independent Test | dm §2.12、§2.3 | T093、T105、T145（窗口跨偏移變更缺，SPEC-R2-003） | T099、T112、T153 |
| FR-031 | SC-007 | R-10、TD-1 | T022、T090、T108、T121、T158（`occurrence` 非法值缺，SPEC-R2-002） | T028、T100 |
| SC-003 | — | R-13；plan R0 | T049a、T049b、T106、T120、T093、T131 | T110–T112 |
| SC-005 | — | R-08、R-13；plan R1、R5 | T092、T104、T107（fixture T043、T044；交叉 T051、T052；守門 T040） | T098、T111 |

需求全部對應得到 task，task 也全部對應得到需求；tasks.md 的需求對照表（約 894–960 行）已與 4df6707 的變動同步。

### 4.2 文件一致性問題

- SPEC-R2-002：openapi 的請求端 `Occurrence` enum vs FR-031／TD-1。
- SPEC-R2-004：FR-004 vs FR-022 的字面衝突；FR-023 委派給 data-model。
- SPEC-R2-005：素材版本未升。
- 其餘核對結果一致：
  - constitution → spec：沒有違反。
  - spec → plan：R0–R11 各有落實位置，都已逐一打開核對。
  - plan → tasks：T010a、T049c、T040、T044、T051、T088、T090、T115、T117、T121、T123、T126、T127 都已同步。
  - contracts → data-model：`NormalizedMoment`、`LunarDateParts` 一致。
  - 文中已沒有 `MomentWindow`、`local_standard_start`、「約 1/6」等殘留；舊決議（D2、Session 2026-12-15 第 2 條）以「〔已修訂〕」標示，沒有直接改寫。
- plan Constitution Check：V-3、V-4、流程第 7 點、Governance 四列的新內容都成立。Complexity Tracking 為空合理，沒有偏離 NON-NEGOTIABLE 的條款。

### 4.3 需求遺漏

- SPEC-R2-001（P2）：DST 期間等級 C／D 的日柱唯一性與 `LATE_ZI_ADVANCE_POSSIBLE`；等級 B 子時在 DST 下的時辰與 `judgment_basis`。
- SPEC-R2-003（P3）：窗口跨標準偏移變更、集合不連續的對外表示。

### 4.4 架構風險

- 窗口改為「實際時刻集合」：概念正確，能同時處理跳過、重複、整日不存在三種情況。實作複雜度集中在 `timezone/resolver.py` 的窗口換算（T126 已寫明「視需要擴充」）。建議實作時以「列舉 tzdb 轉換點、切出區段」來做，不要逐分鐘掃描，以免影響 SC-009。這屬於實作建議，不列為問題。
- PyEphem 全範圍交叉：fixture 規模大約加倍（約 2,700 列 × 2）。執行成本低，本輪原型約 1 分鐘內完成 2,412 次求根。
- 遞移依賴政策：範圍限於「強制」遞移依賴，並受 `uv.lock` 與漏洞掃描約束，風險可控。

### 4.5 Task 拆分問題

- 沒有新的拆分問題。T010a、T049c 是合理的收斂點，依賴關係與檢查點表（`tasks.md:799` 起）都已更新。
- SPEC-R2-001、SPEC-R2-002、SPEC-R2-003 需要在 T115／T116／T118／T090 或 T108 補案例（見各項的改善方向）。

### 4.6 具體改善建議（依優先順序）

1. **T002 核准時一併裁決（SPEC-R2-001）**：以 `/speckit-clarify` 決定 DST 期間等級 C／D 的日柱與有效農曆日期判定基準（標準時刻＋候選或不可判定，或明訂以鐘錶日期為準），修正 `LATE_ZI_ADVANCE_POSSIBLE` 的觸發條件，並在 T115／T116／T118 補 1979-08-15 的 `advance`／`no_advance` 案例，以及等級 B 子時的 DST 案例。在撰寫 US3 的 Red 測試之前完成即可，不阻擋 Phase 1–US2。
2. **實作前順手處理（P3，都是文字或契約的小改動）**：
   - SPEC-R2-002：`occurrence` 二擇一；
   - SPEC-R2-003：至少註明已知限制，並補 1945-09-21、St_Johns 的測試；
   - SPEC-R2-004：FR-004 字面、FR-023 委派；
   - SPEC-R2-005：素材升為 2.1.1 並加勘誤註記，provenance 記錄素材版本。
3. **後續追蹤**：憲法 Sync Impact Report 的 `TODO(CALENDAR_LIB)`，建議指定處理時點（例如 Feature 001 合併前）。

## 5. 執行紀錄

所有拋棄式腳本放在系統暫存資料夾 `C:\Users\lucif\AppData\Local\Temp\claude\s\042609825975\scratchpad\r2\`，並使用上一輪留下的暫存 venv `scratchpad\rv\`（`lunar_python` 1.5.0、`ephem` 4.2.1）。沒有安裝任何東西到 repo，也沒有修改 repo 檔案；只有 `python -I` 與 `rv` 的 python 執行腳本。

| 指令 | 結束代碼 | 結果摘要 |
|---|---|---|
| `git rev-parse HEAD`；`git status --short`；`git log --oneline`；`git merge-base HEAD main`；`git show 4df6707 --stat`；`git show 4df6707 -- <各檔>` | 0 | HEAD `4df6707…`；工作目錄乾淨；merge-base `af452a1…`；diff 10 個檔案 +555／−114 |
| `python -I r2/tz_scan.py`（Python 3.12.10＋tzdata 2025c，`zoneinfo` 逐小時掃描並以分鐘精修） | 0 | `Asia/Taipei`：`UTC 1937-09-30 16:00 local 23:59:59 → 1937-10-01 01:00 (+8→+9, dst 0)`；`UTC 1945-09-20 16:00 local 1945-09-21 00:59:59 → 1945-09-21 00:00 (+9→+8, dst 0)`；1946–1961、1974、1975、1979 的開始全部是當地 00:00→01:00，結束全部是 24:00→23:00；`UTC 1979-06-30 16:00 → 1979-07-01 01:00`、`UTC 1979-09-30 15:00 → 1979-09-30 23:00`；`Pacific/Apia` `UTC 2011-12-30 10:00 local 2011-12-29 23:59:59 → 2011-12-31 00:00 (−10:00→+14:00)` |
| `python -I r2/stj.py America/St_Johns 2010 2010-11-06 2010-11-07` | 0 | 切換在當地 00:01；2010-11-06 窗口集合 `[(11-06 02:30Z, 11-07 02:30Z), (11-07 02:31Z, 11-07 03:30Z)]`；2010-11-07 `[(11-07 02:30Z, 02:31Z), (11-07 03:30Z, 11-08 03:30Z)]`（不連續） |
| `python -I r2/dstday.py` | 0 | `grade C 1979-08-15`：標準時 `08-14 23:00..08-15 22:59`；`grade B early_zi 1979-08-15`：`08-14 23:00..23:59`；`grade B late_zi`：`08-15 22:00..22:59`；`grade B chou`：`08-15 00:00..01:59`；`grade C 1945-09-21`：`09-21 00:00..23:59`（25 小時的實際時刻，標準日期唯一）；`grade C 1979-09-30`：`09-29 23:00..09-30 23:59` |
| `rv/Scripts/python -I r2/pyephem_jie.py`（寿星 `getJieQiJulianDays` 換 TT vs PyEphem 視黃經求根加 `ephem.delta_t`） | 0 | 2,412 個「節」；TT 最大差 18.44 秒（1922 小暑），p99 15.78 秒，平均 −0.26 秒；超過 60 秒的筆數為 0 |
| `rv/Scripts/python -I -c "<lunar_python EightChar §19 案例 1–6>"` | 0 | 案例 1 `庚午 辛巳 庚辰 辛巳`；2 `甲辰 丙寅 甲辰 甲子`；3（預設 sect）`甲辰 丙寅 甲辰 丙子`（素材的乙巳日須以 sect=1 取得，已由 T049a 明確指定 sect 處理）；**4 `癸卯 乙丑 丁酉 丙午`**；5 `甲辰 丙寅 戊戌 辛酉`；6 `己卯 丙子 戊午 戊午` |
| `grep`（多次）：殘留詞（`MomentWindow`、`local_standard_start`、「只限 SC-001」、「約 1/6」）、`Occurrence`／`enum`、research.md 寫回任務與 [P] 標記、素材 `version` | 0 | 沒有殘留；請求端只有 `Occurrence` 帶值域 enum（`precision` 為 discriminator const）；[P] 任務沒有直接寫 research.md；素材 `version: 2.1.0` 未變 |

沒有執行任何專案測試，因為還沒有程式碼。

## 6. 需要人工確認

1. **SPEC-R2-001（P2，建議在 T002 時裁決）**：DST 期間等級 C／D 的日柱與有效農曆日期，要以標準時刻判定（不唯一時列為不可判定或並列候選），還是明訂以鐘錶日期為準？無論選哪一種，`LATE_ZI_ADVANCE_POSSIBLE` 的觸發條件都需要修正。
2. **SPEC-R2-002**：`occurrence` 的非法值要回 400（列為 TD-1 例外），還是回 422 `CAL_INVALID_DATETIME`（拆出請求用 schema）？
3. **SPEC-R2-003**：窗口跨偏移變更時，要只把它寫成已知限制，還是在契約加上終點側的偏移欄位？
4. **SPEC-R2-005**：是否把八字素材升為 2.1.1 並加勘誤註記。
5. **延續上一輪**：憲法 Sync Impact Report 的 `TODO(CALENDAR_LIB)` 何時以 PATCH 修訂處理；是否建立 `docs/review-profile.md`（負責人已決定暫不建立，這裡只是提醒）。

本報告結論 PASS WITH WARNINGS，不取代 T002 的人工核准關卡。
