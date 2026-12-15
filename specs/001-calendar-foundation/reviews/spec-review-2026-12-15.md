# spec 審查報告：001-calendar-foundation（共用曆法基礎層）— 設計定案審查（tasks T001）

## 1. 審查資訊

| 項目 | 內容 |
|---|---|
| 角色 | spec |
| 審查 agent | Claude Code（claude-opus-5-5），獨立 agent，執行前未讀任何其他審查報告（本 feature 尚無其他報告） |
| skill 版本 | sdd-review 1.0.0 |
| 專案設定檔 | 無（找過 `AGENTS.md`／`CLAUDE.md`／`GEMINI.md` 指定路徑、`docs/review-profile.md`、`.review-profile.md`，皆不存在）。暫用設定見下方「暫用審查設定」 |
| 日期 | 2026-12-15 |
| Feature | `specs/001-calendar-foundation/` |
| Commit | `0dab33229f5641cfa3382e650162ff6e8265ee05`；未提交變更：無（`git status --short` 為空；本報告是唯一新增檔案） |
| 比較基準 | 不適用（spec 角色）；參考：`git merge-base HEAD main` = `af452a1b264dd2f0e675a54550f74ce7a0395291` |
| 涵蓋 task | T001（設計定案審查）。審查對象為 T001–T172 的文件內容；沒有任何 task 已完成（全部 `- [ ]`），沒有程式碼 |
| 不在範圍 | 沒有程式碼可審，不執行任何專案測試；不審 `.specify/templates/` 與 scripts；`專案素材/` 只審本 feature 引用的章節（`li-fa-he-xin.md` §2、§8–§11、附錄；八字素材 §6、§17.3、§19；紫微素材 §3.1）；沒有逐列重算 2,500 個農曆月首 |
| 上一輪報告 | 無（首次審查） |
| 報告路徑說明 | 依呼叫端指定存為 `reviews/spec-review-2026-12-15.md`；sdd-review 預設檔名慣例為 `20261215-spec-claude.md`，coordinator 彙整時請以本路徑為準 |

### 暫用審查設定（依 `references/project-profile-template.md` 從專案文件整理）

- **框架與技術棧**：Spec Kit（`.specify/`、`specs/<NNN>-<name>/`）；後端 Python／FastAPI；報告語言 zh-TW（`AGENTS.md`「Language & Platform Conventions」）。
- **必讀**：`AGENTS.md`；`.specify/memory/constitution.md` v2.0.0（最高權威，原則 II、V、VI、VII 核心底線為 NON-NEGOTIABLE）；`專案素材/` 對應章節（領域規則與紅線權威，曆法事實以 `li-fa-he-xin.md` 為準）。
- **文件位置**：與 Spec Kit 預設相同；ADR 角色由 `plan.md`（Owner Decisions、TD、Complexity Tracking）與 `research.md`（R-01～R-17）擔任；主分支 `main`；報告資料夾 `specs/001-calendar-foundation/reviews/`。
- **Constitution 重點**：I（權威順序、上游先釐清）、II（確定性、後端計算、節氣到分鐘、歷史時區）、V（TDD Red 先行、獨立權威參考 ±1 分鐘、不以被測系統當基準、驗證誠信）、VII（日誌與錯誤不含個資、限流、CORS、TLS）、VIII（單一曆法實作、領域不依賴框架）、「開發流程與品質關卡」第 3 點兩道審查、第 7 點素材變更。
- **架構邊界**：`hbof.calendar.domain` 不 import FastAPI／Skyfield／zoneinfo；其他模組只從 `hbof.calendar` 匯入（plan Project Structure、python-interface §1、tasks T025、T005 `TID251`）。
- **可以執行的指令**：唯讀 git 指令；在系統暫存資料夾建立拋棄式 venv 與腳本做獨立驗算。
- **獨占指令**：無（尚無服務與資料庫）。
- **禁止執行**：修改任何既有檔案、commit、checkout／stash 等改變工作目錄狀態的指令、把套件裝進 repo、在 repo 產生報告以外的檔案。
- **建議**：請專案負責人建立 `docs/review-profile.md`（見第 6 節），本審查不代為建立。

## 2. 審查摘要

本次審查 constitution v2.0.0 與 `specs/001-calendar-foundation/` 全部設計文件（spec、plan、research、data-model、contracts、quickstart、tasks、checklists），並以拋棄式腳本在系統暫存資料夾用寿星（`lunar_python` 1.5.0）與 Skyfield 1.55＋DE440s 做獨立驗算。整體設計品質高：TD-1～TD-6、兩次 `/speckit-analyze` 的補正（含 D1～D4）都確實落實到 spec、plan、research、data-model、contracts 與 tasks，追溯表完整，TDD Red 先行、停止規則、覆寫逐列核准等治理機制清楚。

最重要的問題是**八字素材 §19 案例 4 的時柱預期值錯誤**（素材寫戊午，依素材自身五鼠遁與寿星都是丙午），而 spec US2 #1 要求與素材「完全一致」，正確實作無法通過。T049b 的停止規則會在實作期攔到，但依憲法原則 V 與流程第 7 點，應在設計定案前先修正素材並同步 spec／tasks。另有兩項 P2：台灣 DST 切換點（00:00）正好落在子時，等級 B／C／D 的窗口遇到不存在或重複的鐘錶時刻時行為未定義；SC-005 非抽樣年份的「節」只有寿星單一參考。

**結論：FAIL**（有一項已重現的 P1；修正後可重審，預期可轉為 PASS WITH WARNINGS）

| P0 | P1 | P2 | P3 | 待確認 |
|---|---|---|---|---|
| 0 | 1 | 2 | 8 | 1 |

（待確認 1 項是 SPEC-003 的憲法解讀。它同時計入 P2 欄，不另外增加問題數。）

## 3. 問題清單

### SPEC-001 [P1] 八字素材 §19 案例 4 的時柱預期值錯誤（戊午應為丙午），spec US2 #1 要求與素材完全一致，正確實作無法通過

- **證據等級**：已重現
- **類型**：缺陷（權威素材的預期值錯誤，連帶使 spec AC 無法以正確實作達成）
- **位置**：`專案素材/ba-zi-kai-fa-zi-liao-gui-ge-shu.md:977`（§19 案例 4）；`specs/001-calendar-foundation/spec.md:105`（US2 #1）、`spec.md:306`（SC-003）；`plan.md:115`（V-3 列）；`tasks.md:210-214`（T049b）、`tasks.md:448-451`（T106）
- **對應規範**：spec FR-016、FR-018、US2 #1、SC-003；constitution 原則 V（「素材與獨立來源不一致時，`MUST` 先查證並修正素材再更新測試」）、「開發流程與品質關卡」第 7 點（素材變更須列出受影響 spec 與測試）
- **描述**：案例 4 為「2024-02-03 12:00 → 癸卯 乙丑 丁酉 戊午」。日柱丁酉正確，但依素材 §6.6 五鼠遁表（`ba-zi-…:273-275`「丁、壬 → 庚子」），丁日的午時為 庚子→辛丑→壬寅→癸卯→甲辰→乙巳→**丙午**。素材寫的戊午是錯的。
- **發生條件**：任何正確實作在 US2 #1／SC-003 斷言案例 4 時都會得到丙午。
- **實際影響**：US2 #1「四組干支與素材預期完全一致」無法以正確實作達成；若有人為了讓測試變綠而遷就素材，就會實作出錯誤的五鼠遁（違反原則 V 驗證誠信）。T049b 的停止規則會在 Phase 2 攔下，但那時 Phase 0 已定案，等於把已知的素材錯誤帶進實作期。
- **證據**：
  - 自行計算：日序 `(2024-02-03 − 1949-10-01).days mod 60 = 33`（丁酉）；五鼠遁丁日子時干＝庚（6），午支 6 ⇒ 時干 `(6+6) mod 10 = 2`（丙）⇒ 丙午（42）。
  - 寿星獨立來源：`Solar.fromYmdHms(2024,2,3,12,0,0).getLunar().getEightChar()` 回傳 `癸卯 乙丑 丁酉 丙午`（拋棄式腳本，見第 5 節）。
  - 同一腳本對案例 1、2、3、5、6 與 `li-fa-he-xin.md` §8.1–§8.3 全部一致，只有案例 4 時柱不符。
- **改善方向**：在設計定案（T002）前，由專案負責人依憲法流程第 7 點修正八字素材 §19 案例 4 為「丙午」（附查證來源），並在同一變更列出受影響的 spec（US2 #1、SC-003）與 tasks（T049b、T106）；修正後 T049b 的素材字面表以新值撰寫。不需改 spec 文字本身（它引用素材），但建議在 spec Clarifications 記一筆素材修正紀錄以便追溯。

### SPEC-002 [P2] 台灣 DST 切換點（00:00）正好落在子時，等級 B／C／D 的窗口遇到不存在或重複的鐘錶時刻時，行為未定義

- **證據等級**：程式碼確認（文件推導＋tzdata 實測轉換時刻）
- **類型**：需求遺漏（邊界條件）
- **位置**：`spec.md:203`（FR-004 只定義精確時刻）、`spec.md:232-233`（FR-021、FR-022 窗口定義）、`data-model.md:170`（MomentWindow）、`data-model.md:362`（管線：「鐘錶時刻／窗口 → 絕對時刻（失敗：CAL_NONEXISTENT_LOCAL_TIME／CAL_AMBIGUOUS_LOCAL_TIME）」）、`data-model.md:137`（`occurrence` 只描述精確時刻）、`tasks.md:501-506`（T115）
- **對應規範**：FR-004、FR-021、FR-022；`li-fa-he-xin.md` §11.4「夏令時間開始日被跳過的一小時、結束日重複的一小時，判定與提示正確」；constitution 原則 I-3（上下游不明先釐清上游，不得自行猜測）、原則 II-5
- **描述**：以 tzdata 掃描 `Asia/Taipei`，1946–1961、1974、1975、1979 的 DST 都在當地 **00:00 → 01:00** 開始、在 **00:00 → 前一日 23:00** 結束；1937-10-01 的 +8→+9 也是 00:00 跳到 01:00。因此：
  - DST 開始日：鐘錶 00:00–00:59（**早子時**）不存在。等級 C／D 整日窗口的起點不存在；等級 B 輸入早子時時整個窗口不存在。
  - DST 結束日：前一日鐘錶 23:00–23:59（**晚子時**）出現兩次，第一次（+09:00）換成標準時是 22:00–23:00（亥時）。等級 B 輸入晚子時時，窗口整段重複，且兩次對應不同時辰；等級 C 的民用日長 25 小時。
  - spec 只定義精確時刻的錯誤（FR-004），沒有定義窗口；data-model §3 的管線寫法暗示窗口也會拋 `CAL_NONEXISTENT_LOCAL_TIME`，那麼等級 C「1979-07-01、時辰不詳」這類合法輸入會整筆失敗，與 FR-022「能算的算到底」衝突。`occurrence` 是否適用等級 B 也沒有定義。
- **發生條件**：台灣約 21 個 DST 開始日、21 個結束日與 1945-09-20／21、1937-10-01；其他時區凡切換點在 00:00 附近者同理。
- **實際影響**：實作者必須自行猜測（錯誤、部分結果或截斷窗口），等級 C／D 可能對合法輸入回錯誤碼，等級 B 可能回錯時辰；這些日期恰好是素材 §8.7 強調要正確處理的族群。
- **證據**：第 5 節「Asia/Taipei 轉換掃描」輸出，例：`UTC 1979-06-30 16:00 → local 1979-07-01 01:00 offset 8→9`、`UTC 1979-09-30 15:00 → local 1979-09-30 23:00 offset 9→8`。
- **改善方向**：走 `/speckit-clarify` 補一條：窗口端點落在不存在時刻時（建議：以切換後第一個存在時刻為窗口起點，等級 C／D 不報錯）；整段窗口不存在時（建議：等級 B 回 `CAL_NONEXISTENT_LOCAL_TIME`）；整段或部分重複時（建議：等級 B 可接受 `occurrence`，未指定時回 `CAL_AMBIGUOUS_LOCAL_TIME` 或把時柱列為不可判定並附限制說明，二擇一由負責人定）。並在 T088／T115 加入 1979-07-01 與 1979-09-30 的等級 B（早子／晚子）與等級 C 案例。

### SPEC-003 [P2] SC-005 非抽樣年份的「節」（約 2,136 個）只有寿星單一參考，與憲法 V-4「經獨立天文權威來源核對之參考交接時刻」的對應完全依賴 R-13 的解讀

- **證據等級**：待確認（憲法解讀需負責人判斷；技術上已做獨立量測，見下）
- **類型**：風險
- **位置**：`spec.md:308`（SC-005）、`spec.md:57`（Clarifications 2026-12-15 全範圍）、`research.md:321-323`（R-13 表：PyEphem 只限抽樣年份；USNO 只有二分二至）、`research.md:344-349`（原則 V 解讀）、`tasks.md:186-191`（T044）、`tasks.md:216-218`（T051：「寿星全範圍的其餘『節』沒有交叉來源」）
- **對應規範**：constitution 原則 V-4（NON-NEGOTIABLE）；plan D2
- **描述**：R-13 的解讀是「寿星與 PyEphem 是獨立天文算法，再經官方抽樣核對」。但 D2 把 SC-005 擴到全範圍時，PyEphem 交叉仍只做 23 個抽樣年份；官方來源中 USNO 只有二分二至（都是「中氣」），對「節」的官方核對實際上只有 CWA 2026–2028 的 36 個。所以約 2,136 個非抽樣年份的「節」參考時刻，逐筆沒有任何第二來源，只靠「寿星算法在抽樣上被驗證過」間接成立。這不構成循環驗證（基準不是被測系統），對 V-4 文字也是可辯護的解讀，但 NON-NEGOTIABLE 原則的落實不宜只靠解讀撐住，尤其補強成本很低。
- **發生條件**：寿星在非抽樣年份出現局部錯誤（例如修正表或截斷項問題）時，只能靠與被測系統比對時觸發停止規則才發現，屆時無法判斷是誰錯。
- **實際影響**：目前量測看不出問題（見證據），屬低機率風險；但若發生，停止規則會落到「兩個來源各說各話」而沒有第三方仲裁。
- **證據**：本審查以拋棄式腳本把寿星 1900–2100 全部 2,412 個「節」與 Skyfield＋DE440s（依 R-03 方法的原型）比較：TT 尺度最大差 2.77 秒；依 R-04 的 fixture 換算方式比較民用時刻，最大差 3.30 秒（1900–1971）。此量測使用被測系統的天文引擎，只能說明寿星與實作預期一致，**不能**當作寿星的獨立核對證據。
- **改善方向**：把 T044（PyEphem）與 T051 的交叉核對擴到 1900–2100 全部「節」（PyEphem 已核准、只多約 2,000 次求根），使每一筆 SC-005 參考時刻都有兩個獨立算法互相核對；若負責人決定維持現狀，請在 research R-13 明記「非抽樣年份的『節』由負責人認可為單一來源」與日期。

### SPEC-004 [P3] US3 #3／#5 以寿星查詢窗口起訖取得候選年月柱屬合法查詢，但 T049a 沒有限制案例日期與 API 對應，可能產生與 spec 語意不同的 fixture

- **證據等級**：已重現（寿星行為實測）
- **類型**：建議
- **位置**：`tasks.md:199-209`（T049a，第 207 行）、`research.md:353`、`research.md:356`
- **對應規範**：constitution 原則 V-3、V-4；FR-006、FR-007（捨入到分鐘、左閉右開）
- **描述**（回應指定確認項 1）：在窗口起點與終點各查一次寿星是對獨立來源的**查詢**，不是在 tools 內自寫干支規則；唯一的「邏輯」是選端點，以及用寿星節氣 fixture（獨立來源）挑選有節交接的日期，可以接受。但實測發現三個語意差異，T049a 沒有寫明：
  1. 寿星的月柱與年柱以**精確秒**比較：2024 立春精確時刻 16:27:07，寿星在 16:27:00 仍回癸卯／乙丑。spec 是「捨入到分鐘、左閉右開」。若選到的節交接距窗口端點不到 1 分鐘（例如 08:59:00–08:59:29），本系統會判定窗口內有交接並給兩組候選，寿星兩端卻都回「交接前」，fixture 缺少「交接後」那組。
  2. 寿星 `EightChar` 的 sect 語意（實測 2024-02-10 23:30）：sect=1 為「進一日＋次日日干」（乙巳日、丙子時）；sect=2 為「不進日＋次日日干」（甲辰日、丙子時）。因此 `no_advance＋follow_day_pillar`（US2 #3 主案例的甲子時）與 `advance＋original_day` 都無法表達，須標 `not_covered`。這與 R-13 預期相符，可直接寫進 T049a。
  3. 寿星沒有「農曆年界＋晚子時進位」的 API：除夕 2024-02-09 23:30 的 `getYearInGanZhi()` 回癸卯（民用日期的農曆年），`getYearInGanZhiExact()` 則是**立春精確時刻**界（2025-01-30 回甲辰），兩者都不是 spec 要的「有效農曆日期的年界」（預設進位後為甲辰）。T049a 只提到「有效農曆日期」可能 `not_covered`，沒有提到除夕的 `year_pillar_lunar_new_year` 也必須 `not_covered`，否則容易誤用 `getYearInGanZhi()` 而產生與本系統不同的值。
- **發生條件**：T049a 實作時。
- **實際影響**：不會造成錯誤通過（T106／T120 會失敗並觸發停止），但會在實作期製造假警報與返工。
- **證據**：第 5 節「寿星語意探測」輸出。
- **改善方向**：在 T049a 補三點：(a) US3 #3／#5 選用的節交接精確時刻須距窗口兩端各 ≥ 2 分鐘，且不屬捨入模糊（寿星秒數 `|sec − 30| > 5`），日期限 `Asia/Taipei` 非 DST、非 1937–45 期間，選取理由記入 provenance；(b) 寫明 sect 對照與 `not_covered` 組合；(c) 除夕案例的 `year_pillar_lunar_new_year` 與有效農曆日期一併標 `not_covered`，由 T105／T106 字面量涵蓋。

### SPEC-005 [P3] T040 的工具獨立性守門只禁止 import `hbof`，沒有禁止參考產生腳本 import Skyfield／jplephem

- **證據等級**：程式碼確認（文件推導）
- **類型**：建議
- **位置**：`tasks.md:177`（T040）、`tasks.md:198`（T049 允許在 tools 用 Skyfield）、`research.md:121`（ΔT `MUST NOT` 取自 Skyfield）
- **對應規範**：constitution 原則 V-4（防止循環驗證）
- **描述**：被測系統的天文事實全部來自 Skyfield＋DE440s。若某個 fixture 產生腳本（無意間）用 Skyfield 計算參考時刻或 ΔT，T040 不會擋下，而實質上構成循環驗證。R-04 只以文字禁止 ΔT 取自 Skyfield，沒有自動化守門。
- **改善方向**：T040 另禁止 `tools/**` import `skyfield`、`jplephem`，以允許清單豁免 `dump_skyfield_delta_t.py`（它只輸出紀錄，不作基準），並附自我檢查案例。

### SPEC-006 [P3] 多個標 [P] 的任務同時寫回 `research.md`，甚至同一節

- **證據等級**：程式碼確認（文件推導）
- **類型**：建議
- **位置**：`tasks.md:66-77`（T006 寫 R-01、T007 寫 R-17、T008 寫 R-13／R-17、T009 寫 R-16、T010 寫 R-11，五者皆 [P]）；`tasks.md:192-194`、`tasks.md:198`（T045 與 T049 皆 [P]，都寫 R-04）
- **對應規範**：tasks 的 [P] 定義「不同檔案」（`tasks.md:21`）；Spec Kit 審查重點
- **描述**：[P] 任務會同時編輯同一檔案，違反 [P] 自己的定義，平行執行時可能互相覆寫寫回結果（T007 與 T008 甚至同寫 R-17）。
- **改善方向**：保留測試與驗證本身的平行，把「寫回 research.md」集中成一個非 [P] 的收斂任務（例如 Phase 1 Checkpoint 前一個任務），或拿掉這些任務的 [P]。

### SPEC-007 [P3] data-model 的 `MomentWindow` 與 openapi `NormalizedMoment` 欄位不一致

- **證據等級**：程式碼確認
- **類型**：文件不一致
- **位置**：`data-model.md:170`（`{window_start_utc, window_end_utc, local_standard_start, local_standard_end}`）、`data-model.md:330`（`moment` 為兩型之一）；`contracts/openapi.json:1147-1200`（單一 `NormalizedMoment`，以 `kind` 區分，沒有 `local_standard_start`／`local_standard_end`）
- **描述**：等級 B／C／D 的當地標準時刻窗口在契約上沒有對應欄位，`kind=window` 時 `local_standard` 的語意也沒說明。SC-010 parity（service 序列化 == HTTP body）與 T011 契約相等檢查會迫使實作者自行決定以哪一份為準。
- **改善方向**：以 openapi 為單一真相來源，二擇一：在 openapi `NormalizedMoment` 加入兩個窗口欄位，或把 data-model 改成與 openapi 相同的形狀並說明 `kind=window` 時 `local_standard` 為 `null`。

### SPEC-008 [P3] 錯誤優先序（R-10）與 data-model §3 管線順序對 `CAL_LONGITUDE_REQUIRED` 的位置不一致

- **證據等級**：程式碼確認
- **類型**：文件不一致
- **位置**：`research.md:288`（`… → CAL_LONGITUDE_INVALID → CAL_LONGITUDE_REQUIRED → CAL_NONEXISTENT_LOCAL_TIME／CAL_AMBIGUOUS_LOCAL_TIME`）；`data-model.md:362-364`（先時區解析〔NONEXISTENT／AMBIGUOUS〕，後真太陽時〔LONGITUDE_REQUIRED〕）
- **描述**：輸入同時「不存在的時刻」與「啟用真太陽時但缺經度」時，依 R-10 應回 `CAL_LONGITUDE_REQUIRED`，依管線會回 `CAL_NONEXISTENT_LOCAL_TIME`。T090 要求「多重錯誤時依 R-10 優先序只回一個錯誤」，實作若照 data-model 管線寫會失敗。
- **改善方向**：在 data-model §3 註明輸入驗證步驟已包含 `CAL_LONGITUDE_REQUIRED` 的檢查（R-10 為準），或調整 R-10；並在 T090 加一個此組合的案例。

### SPEC-009 [P3] 幾種輸入組合的處理未定義：農曆只知年份、`zi_part` 用於非子時、未重複卻帶 `occurrence`

- **證據等級**：程式碼確認
- **類型**：需求遺漏（小）
- **位置**：`contracts/openapi.json:997-1030`（`GregorianDateParts` 只要求 `year`；`LunarDateInput` 要求 year、month、is_leap_month、day 全部）；`data-model.md:133-137`；`spec.md:192`（等級 E 應回 `CAL_INSUFFICIENT_INPUT`）
- **描述**：
  - 公曆只知年份 → `CAL_INSUFFICIENT_INPUT`（等級 E）；農曆只知年份 → schema 缺必填欄位回 400 `API_REQUEST_MALFORMED`。同一個等級 E 情境，兩種曆法回不同錯誤，與 Edge Cases「等級 E、F 回傳 `CAL_INSUFFICIENT_INPUT`」不一致。
  - `time.branch ≠ 0` 卻給 `zi_part`、或時刻不重複卻給 `occurrence`：忽略或報錯未定義。
- **改善方向**：在 openapi 把 `LunarDateInput` 的 month／day 改成與 `GregorianDateParts` 一致的選填（缺少由領域回 `CAL_INSUFFICIENT_INPUT`），或在 spec 明記農曆等級 E 回 400；另寫明多餘欄位的處理（建議忽略並不回顯）。

### SPEC-010 [P3] 邊界敏感旗標對等級 B／C／D 窗口的判定方式未定義

- **證據等級**：程式碼確認
- **類型**：需求遺漏（小）
- **位置**：`spec.md:234-244`（FR-023 以「原絕對時刻」「判定用時刻」定義）、`data-model.md:93-102`、`tasks.md:513-519`（T117 只測精確時刻）
- **描述**：窗口沒有單一時刻，`NEAR_JIE_TRANSITION`（窗口外但距端點 ≤ 30 分鐘的節交接）、`NEAR_SHICHEN_BOUNDARY`、`DST_IN_EFFECT`（窗口跨 DST 切換）在 B／C／D 下是否輸出、怎麼算，文件沒有說。US3 #6 只描述精確時刻。
- **改善方向**：在 data-model §1.4 補一欄「等級 B／C／D」：例如時刻類旗標只對等級 A 輸出，窗口改由 `TRANSITION_WITHIN_WINDOW`、`HOUR_AMBIGUOUS_UNDER_DST` 等限制說明表達；`DST_IN_EFFECT` 以窗口任一部分處於 DST 判定。並在 T117 加窗口案例。

### SPEC-011 [P3] TD-6 的 5 秒門檻目前足夠，但量測依據只寫「TT 約 3 秒」，未記錄民用尺度與全範圍的餘裕

- **證據等級**：已重現（拋棄式原型量測）
- **類型**：建議
- **位置**：`plan.md:212`（TD-6）、`plan.md:350`（風險表）、`research.md:236-246`（R-08）、`research.md:341`（「504 個、TT 約 ±3 秒」）、`tasks.md:415`（T102 停止規則）
- **對應規範**：constitution 原則 V-4、V-7
- **描述**（回應指定確認項 4）：門檻依 504 個抽樣、TT 尺度的約 3 秒訂定；1972 年前民用時刻另含寿星 `dtT` 與 Skyfield ΔT 的模型差（1900 年約 0.3 秒，見第 5 節）。本審查以原型量測全部 2,412 個「節」：民用尺度最大差 3.30 秒（1900–1971）、2.36 秒（1972–2016）、2.78 秒（2017–2026）、2.57 秒（2027–2100）；非模糊者捨入分鐘不同的數量為 **0**；模糊者全部落在 {`T_low`, `T_high`}；模糊占比 18.1%（整數秒下理論值 11/60≈18.3%，plan 寫「約 1/6」略低）。餘裕約 1.7 秒。停止規則（T102：非模糊者分鐘不同即停止，`MUST NOT` 自行擴大門檻）處理得當，不需要改。
- **改善方向**：T043 的 provenance 記錄預期模糊占比 18.3%（取代「約 1/6」）；T102 的測試報告除模糊占比外，另列本系統與寿星的民用時刻最大差，讓日後升級 Skyfield／星曆時可看出餘裕變化。注意：以上數據來自依 R-03 方法寫的原型，不是正式實作，正式結果仍以 T102 為準。

## 4. spec 角色審查結果

### 4.0 T001 指定確認項目

| 項目 | 結果 | 落實位置（已逐一核對） |
|---|---|---|
| TD-1 請求 schema 只檢查型別；`calendar` 非法值、`timezone` 無長度上限、`settings` 允許額外欄位 | ✅ 已落實（例外見 SPEC-009：農曆輸入缺欄位仍回 400） | spec FR-031（`spec.md:279`）、Clarifications 2026-12-14；openapi `BirthMomentRequest`、`CalendarRuleSettingsInput`（`additionalProperties: true`）、`TimeInput`、`LunarDateInput` 描述；research R-09、R-10、R-17；tasks T100、T108 |
| TD-2 契約為 `openapi.json`、正規化規則 | ✅ | research R-17（`research.md:418-424`）；tasks T011 含自我檢查案例；契約檔為 OpenAPI 3.1.0 JSON |
| TD-3 均時差參考改 PyEphem | ✅ | spec Assumptions「均時差」（`spec.md:324`）；research R-12；tasks T143、T144、T147 |
| TD-4 USNO ≤ 2026 必過；> 2026 ΔT 量化公式；GSFC 前提待查證 | ✅ | spec Clarifications 2026-12-14／12-15、SC-001；research R-04（「查證結果：〔待 T045 填寫〕」）、R-13；tasks T045（⛔）、T051、T091；停止規則表 |
| TD-5 `Asia/Tokyo` 不納入 | ✅ | research R-11（`research.md:303`）；tasks T117 |
| TD-6 寿星秒數 ≤ 5 秒、測試政策、不入規則指紋 | ✅（餘裕量測見 SPEC-011） | spec Clarifications 2026-12-15（舊 20 秒條目已標「已取代」）；plan TD-6、D1、風險表；research R-07（不屬規則版本）、R-08、R-13；data-model §2.13 `RuleManifest` 無門檻欄位；tasks T024、T043、T044、T092、T102、T107；quickstart §4 |
| D1～D4 與同次補正 | ✅ | SC-005 全範圍（spec、R-13、T043、T092、T107）；修補時限與每週掃描（plan「依賴漏洞修補政策」、R-16、T019、T172）；research 決定寫回 spec（FR-011 精確時刻、FR-013 1900–1901 寿星、SC-001 ΔT 查證、均時差容差、`date_uncertain`、`calendar` 非法值、SC-009）；`affected_fields` 兩類（data-model §1.4、R-08、T117）；不回顯未知欄位（FR-032、R-10、data-model §1.3／§4、openapi `ErrorResponse.details`、T022、T023、T082a、T108a、T156）；`LunarConversion`（data-model §2.9、openapi `LunarConversionResult`、python-interface §3）；404／405 元件（openapi `components/responses` 有 `NotFound`、`MethodNotAllowed`，未掛個別 path，與 R-17 一致） |
| Clarifications 與 plan／research 一致性 | ✅（未發現矛盾；SPEC-002 為新的遺漏） | Session 2026-12-13／14／15 的每一條都能在 plan／research／data-model 找到對應 |
| 素材基準案例獨立交叉核對（T049a、T049b） | ⚠️ 設計正確，但實測已觸發一筆不一致（SPEC-001），且 T049a 需補細節（SPEC-004） | plan V-3 列、research R-13、tasks T049a／T049b／T106／T120 |

### 4.0.1 前一位編輯 agent 要求確認的四點（獨立判斷）

1. **US3 #3／#5 以 `lunar_python` 在窗口起訖查詢取得候選柱**：屬對獨立來源的合法查詢，不是在 tools 內自寫規則；但需要在 T049a 限制案例日期與寫明 API 語意，否則會產生與 spec「捨入到分鐘、左閉右開」語意不同的 fixture（SPEC-004）。
2. **FR-032 擴充為不回顯未知欄位名稱**：適當。這是比憲法 VII「錯誤訊息不含可識別個資」更嚴的保護（未知鍵名是使用者可控字串，可夾帶出生資料），經負責人 2026-12-15 核准並記入 Clarifications，屬正確的上游回寫（原則 I-3）。下游（R-10、data-model、openapi、tasks 的金絲雀鍵名測試）都已一致。沒有發現問題。
3. **非抽樣年份「節」只有寿星參考**：不構成循環驗證，也是對 V-4 文字可辯護的解讀；但因 USNO 只涵蓋中氣，對「節」的官方核對只有 CWA 36 個，非抽樣年份的逐筆參考完全沒有第二來源。建議把 PyEphem 交叉擴到全範圍（SPEC-003，列入人工確認）。
4. **5 秒門檻與 1972 年前 ΔT 模型差**：停止規則處理得當。原型量測民用尺度最大差 3.30 秒、非模糊者誤捨入 0 筆，餘裕約 1.7 秒；建議記錄餘裕（SPEC-011）。

### 4.1 追溯表（需求 → AC → plan／research → task）

| 需求 | AC（spec） | plan／research／data-model | 測試 task | 實作 task |
|---|---|---|---|---|
| FR-001 | US1 #2；Edge 缺時區 | R-10、R-11；dm §2.1 | T088、T090、T094 | T097、T099 |
| FR-002 | US1 #5、#6 | R-11 | T088、T093 | T097 |
| FR-003 | US1 #5；Edge DST 跨日 | dm §2.3 | T088、T093 | T097、T099 |
| FR-004 | Edge 不存在／重複 | R-10、S-1 | T088、T094、T158 | T097（窗口情境缺，見 SPEC-002） |
| FR-005 | US4 #6 | S-3；dm §2.1 | T119 | T126、T127 |
| FR-006 | US1 #8；SC-001 | R-03、R-08 | T034、T089、T091 | T038、T098 |
| FR-007 | US1 #3、#4 | R-08；dm §2.6 | T089、T092 | T098 |
| FR-008 | US1 #1、#2 | R-08 | T089、T092、T107 | T098 |
| FR-009 | US1 #7；US5 #2 | R-08 | T089、T093、T145 | T099、T153 |
| FR-010 | US4 #1、#2；Edge 除夕 | R-06；dm §2.9 | T053–T055、T105、T130 | T057、T058、T112、T136 |
| FR-011 | US4 #1、#3、#4 | R-06；OD-03、OD-04 | T053、T054、T131、T132 | T057、T058、T136、T140、T141 |
| FR-012 | US4 #5 | dm §2.9 | T054、T119、T131 | T058 |
| FR-013 | SC-002 | R-06、R-13 | T047、T048、T051、T130 | T138–T141 |
| FR-014 | US4 #7、#8 | R-11 | T023、T117、T132 | T029、T124、T136 |
| FR-015 | US2 #6 | dm §2.7 | T105、T106 | T112 |
| FR-016 | US2 #1 | dm §2.7 | T103、T105 | T110 |
| FR-017 | US2 #2 | dm §2.7 | T103、T106 | T110 |
| FR-018 | US2 #4、#5 | dm §1.2、§2.8 | T104 | T111 |
| FR-019 | US2 #3；Edge 除夕 | dm §2.8 | T105、T106 | T111、T112 |
| FR-020 | 缺（以 T105 負向斷言代替，可接受） | python-interface §4.5 | T105 | T027 |
| FR-021 | US3 #1、#3、#5；Edge E／F | dm §2.2 | T115 | T123 |
| FR-022 | US3 #1–#5；US5 #4 | dm §1.5 | T115、T116、T118、T120 | T126 |
| FR-023 | US3 #6；US5 #6 | dm §1.4；R-08 | T117、T148（窗口缺，見 SPEC-010） | T125、T153 |
| FR-024 | US5 #1、#4 | dm §2.4；R-12 | T145、T148 | T152、T153 |
| FR-025 | US5 #5 | dm §2.4 | T145 | T152 |
| FR-026 | US5 #2、#3；Edge 跨午夜 | dm §2.4 | T145、T148 | T153 |
| FR-027 | US2 #7 | R-07；dm §1.3 | T023、T105 | T029、T112 |
| FR-028 | US1 Independent Test | dm §2.12 | T093、T105、T145 | T099、T112、T153 |
| FR-029 | SC-004 | R-14；dm §2.14 | T095a、T155 | T084 |
| FR-030 | 缺（治理需求，以 T024 規則指紋驗證，可接受） | R-07 | T024 | T030、T165 |
| FR-031 | SC-007 | R-10 | T022、T061、T082b、T090、T108、T158 | T028、T072、T100 |
| FR-032 | SC-008 | R-09、R-10 | T022、T023、T061、T062、T068、T081、T082a、T094a、T108a、T121a、T133a、T149a、T156 | T028、T072、T073、T079、T084 |
| FR-033 | SC-010 | python-interface | T081、T082 | T084、T085 |
| FR-034 | SC-010 | R-15 | T095、T134 | T101、T137 |
| FR-035 | SC-010 | R-09 | T060、T063–T067、T157 | T071、T074–T078、T086、T161 |
| FR-036 | SC-007 | R-17 | T011、T082b、T094、T108、T121、T133、T149、T158 | — |
| SC-001 | — | R-04、R-13 | T091（fixture T043–T046、T051） | T038、T098 |
| SC-002 | — | R-06、R-13 | T130 | T057、T058、T138–T141 |
| SC-003 | — | R-13 | T049b、T093、T106、T120、T131（案例 4 預期值錯誤，見 SPEC-001） | T110–T112 |
| SC-004 | — | — | T095a、T155 | — |
| SC-005 | — | R-08、R-13 | T092、T104、T107 | T098、T111 |
| SC-006 | — | — | T092、T093、T104、T106、T131 | — |
| SC-007 | — | R-10 | T082b、T090、T158 | — |
| SC-008 | — | R-09 | T062、T068、T082a、T094a、T108a、T121a、T133a、T149a、T156 | T073、T079 |
| SC-009 | — | R-14 | T159 | T084 |
| SC-010 | — | R-09、R-15 | T063、T064、T095、T134、T157 | T074、T075、T101、T137 |

沒有對應不到需求的 task，也沒有對應不到 task 的需求。

### 4.2 文件一致性問題

- SPEC-001：素材 §19 案例 4 與素材自身 §6.6 規則、與寿星不一致（P1）。
- SPEC-007：data-model `MomentWindow` vs openapi `NormalizedMoment`。
- SPEC-008：R-10 錯誤優先序 vs data-model §3 管線。
- 其餘核對結果一致：constitution → spec（無違反）；spec → plan（每條 FR 有設計）；plan → tasks（Project Structure 每個檔案都有建立／實作任務）；ADR（OD／TD／D、R-xx）→ plan（無被推翻而未更新者；舊 20 秒門檻已標「已取代」）；contracts／data-model → tasks 的錯誤碼（13 個 `CAL_*`＋8 個 `API_*` 在 spec、plan、R-10、openapi `ErrorCode`、python-interface、T022、T061、T158 一致）。
- plan Constitution Check：逐條抽查成立，Complexity Tracking 為空合理。兩點補充：(a) `opentelemetry-api` 等 FastAPI 強制遞移依賴只「列出供知悉」，未走依賴核准（見第 6 節）；(b) constitution Sync Impact Report 仍列 `TODO(CALENDAR_LIB)` 為待決，spec 已註明另行修訂，但沒有任何追蹤任務（見第 6 節）。

### 4.3 需求遺漏

- SPEC-002：DST 切換點與等級 B／C／D 窗口（P2）。
- SPEC-009：農曆等級 E、多餘欄位的處理。
- SPEC-010：窗口的邊界旗標。

### 4.4 架構風險

- 架構分層、單一實作、領域不依賴框架、唯一測試接縫 Protocol 都合理，沒有過度設計；限流為行程內單 worker，已列入風險並規劃正式上線前加邊緣限流（OD-10）。
- SPEC-003：SC-005 參考時刻的獨立性（P2 風險）。
- SPEC-005：工具獨立性守門未涵蓋被測系統的天文引擎。
- 已驗證（資訊）：本審查從 JPL 另行下載 `de440s.bsp`，大小 32,726,016 bytes、SHA-256 `c1c7feea…a49f2` 與 plan 附錄一致。這只是佐證，T013 仍須依計畫由實作者執行並記錄。
- 已驗證（資訊）：Skyfield 1.55 的 `delta_t` 1900 年為 −1.98 秒、寿星 `dtCalc` 為 −2.30 秒；T033 要求與 GSFC 歷史 ΔT 字面值相差 ≤ 1 秒，請實作時留意 1900 年附近的餘裕（GSFC 表值本次未查證）。

### 4.5 Task 拆分問題

- SPEC-006：[P] 任務同時寫 `research.md`。
- SPEC-004：T049a 需補限制條件。
- 其他：Red 先行與介面樁的安排一致；🔒／⛔ 檢查點清楚；Polish 與合併前審查收尾任務齊全（T155–T172）；`test_log_redaction.py` 的跨故事擴充是依序進行，並已在依賴說明寫明。

### 4.6 具體改善建議（依優先序）

1. **定案前必做**（SPEC-001）：負責人依憲法流程第 7 點修正八字素材 §19 案例 4 時柱為丙午，列出受影響的 spec 與 tasks，並記錄查證來源。
2. **建議定案前以 `/speckit-clarify` 處理**（SPEC-002）：定義等級 B／C／D 窗口遇到 DST 不存在或重複時刻的行為，並補 1979-07-01、1979-09-30 測試案例。
3. **負責人裁決**（SPEC-003）：PyEphem 交叉擴到全範圍「節」，或在 R-13 明記接受單一來源。
4. **可在實作期處理**（P3）：SPEC-004（T049a 細節）、SPEC-005（T040 擴充）、SPEC-006（[P] 調整）、SPEC-007、SPEC-008、SPEC-009、SPEC-010、SPEC-011。

## 5. 執行紀錄

所有拋棄式腳本與套件都放在系統暫存資料夾 `C:\Users\lucif\AppData\Local\Temp\claude\s\042609825975\scratchpad\`（venv `rv\`），沒有安裝任何東西到 repo，也沒有修改 repo 檔案。

| 指令 | 結束代碼 | 結果摘要 |
|---|---|---|
| `git rev-parse HEAD`；`git status --short`；`git log --oneline`；`git merge-base HEAD main` | 0 | HEAD `0dab332…`；工作目錄乾淨；merge-base `af452a1…` |
| `python -c "<讀 contracts/openapi.json，列出 paths／responses／schemas>"` | 0 | 6 個 path（5 個端點＋`/healthz`）；`components/responses` 含 `NotFound`、`MethodNotAllowed`；`x-error-codes` 掛在各 422 回應下 |
| `python -c "<依 1949-10-01 錨點與五虎遁、五鼠遁計算 spec／quickstart 中的干支>"` | 0 | spec US2 #1–#6、US3 #1、quickstart §5.2–§5.4 的干支全部吻合；2024-02-03 = 丁酉（33） |
| `python -m venv rv`；`rv/Scripts/python -m pip install lunar_python ephem skyfield` | 0 | lunar_python 1.5.0、ephem 4.2.1、skyfield 1.55（只在暫存 venv） |
| `curl -o eph/de440s.bsp https://ssd.jpl.nasa.gov/ftp/eph/planets/bsp/de440s.bsp`；`sha256sum` | 0 | 32,726,016 bytes；`c1c7feeab882263fc493a9d5a5b2ddd71b54826cdf65d8d17a76126b260a49f2`（與 plan 附錄一致） |
| `rv/Scripts/python <寿星素材案例探測腳本>` | 0 | §19 案例 1、2、3、5、6 與素材一致；**案例 4 寿星 = `癸卯 乙丑 丁酉 丙午`，素材 = `戊午`**；阿哲 1996 五月初三、丙子／甲午／丙戌；2024-02-05 = 十二月廿六；除夕 2024-02-09 = 十二月三十；1900-01-01 年柱己亥；2101-01-01 日柱戊申；2025 閏六月 07-25～08-22；2033 閏十一月；1914-11-17、1916-02-03、1920-11-10 為月首；2057-09-29、2097-08-07 為初一 |
| `rv/Scripts/python <寿星語意探測腳本>` | 0 | 2024 立春寿星 16:27:07，16:27:00 仍回癸卯／乙丑；sect=1：`甲辰 丙寅 乙巳 丙子`；sect=2：`甲辰 丙寅 甲辰 丙子`；除夕 23:30 `getYearInGanZhi()`=癸卯、`getYearInGanZhiExact()`=甲辰（立春界）；2025-01-30 `getYearInGanZhiExact()`=甲辰 |
| `rv/Scripts/python jie_compare.py eph/de440s.bsp`（寿星 vs Skyfield 原型，依 R-03／R-04） | 0 | 2,412 個「節」；TT 最大差 2.77 s（p99 1.95 s）；民用最大差 1900–1971 3.30 s、1972–2016 2.36 s、2017–2026 2.78 s、2027–2100 2.57 s；模糊占比 18.1%；非模糊者分鐘不同 0 筆；模糊者落在 {T_low, T_high} 以外 0 筆 |
| `rv/Scripts/python <Skyfield vs 寿星 ΔT 比較>` | 0 | 1900：−1.98 vs −2.30 s；1950：28.93 vs 29.09 s；1972：42.14 vs 42.22 s；2026：69.11 vs 68.99 s |
| `python <zoneinfo 掃描 Asia/Taipei 1937–1980 偏移轉換>`（本機 tzdata 2025c） | 0 | DST 開始均為當地 00:00→01:00，結束均為 00:00→前一日 23:00；1937-10-01 00:00→01:00；1945-09-21 00:00→前一日 23:00 |
| `curl https://pypi.org/pypi/fastapi/json` | 0 | fastapi 0.168.0 的強制依賴含 `opentelemetry-api>=1.44.0`、`anyio`、`typing-extensions`、`typing-inspection`、`annotated-doc` |

沒有執行任何專案測試（尚無程式碼）。

## 6. 需要人工確認

1. **SPEC-001（阻擋定案）**：請負責人確認並修正八字素材 §19 案例 4 時柱（戊午 → 丙午），依憲法流程第 7 點記錄受影響的 spec／tests。修正並重審後，本報告結論預期可轉為 PASS WITH WARNINGS。
2. **SPEC-002**：等級 B／C／D 窗口遇 DST 不存在或重複時刻的行為，請以 `/speckit-clarify` 決定。
3. **SPEC-003（待確認）**：是否接受 SC-005 非抽樣年份「節」只用寿星單一參考（R-13 解讀），或把 PyEphem 交叉擴到全範圍。這會影響原則 V-4 落實的強度，不影響本次結論。
4. **依賴核准範圍**：plan 對 `opentelemetry-api` 只「列出供知悉」，FastAPI 0.168 另帶入 `anyio`、`typing-extensions`、`typing-inspection`、`annotated-doc`。請負責人確認核心技術棧（FastAPI）的強制遞移依賴是否視為已涵蓋於技術棧鎖定，或需在 Dependency Approval 表補一筆核准（`plan.md:191`）。
5. **Constitution TODO 狀態**：`TODO(CALENDAR_LIB)` 已在 plan OD-01 結案，但 constitution Sync Impact Report 仍列為待決（`constitution.md:25`），也沒有追蹤任務。請負責人決定何時依修訂程序做 PATCH 更新。
6. **審查設定檔**：建議建立 `docs/review-profile.md`（可直接採用本報告第 1 節的「暫用審查設定」），並在 `AGENTS.md` 指明路徑與報告檔名慣例，讓 T169–T171 的審查一致。
