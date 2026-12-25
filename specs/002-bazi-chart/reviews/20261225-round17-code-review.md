# code 審查報告：002-bazi-chart 第十七輪（好輸入的表單與對照選項）

## 1. 審查資訊

| 項目 | 內容 |
|---|---|
| 角色 | code |
| 審查 agent | Claude Code（claude-opus-5-6），未參與撰寫 |
| skill 版本 | sdd-review 1.0.0 |
| 專案設定檔 | 無。暫用 `AGENTS.md`、憲法與 `.specify/` 的 Spec Kit 位置；報告位置由委派者指定 |
| 日期 | 2026-12-25 |
| Feature | `specs/002-bazi-chart` |
| Commit | `9f54438bdbcda3945d7a0f995391b7f154bd568d`；未提交變更：無 |
| 比較基準 | `aba7018c3b2c453b11efd9e37f67890a7be77edc`（委派指定；只審 `backend`、`frontend`、`contracts`） |
| 涵蓋 task | T232～T242（實作 commit `83b7807`） |
| 不在範圍 | 未執行 E2E、真實後端走查、瀏覽器與螢幕閱讀器操作；E2E 只讀了部分差異。資安與 QA 由另一位審查者負責。未讀同一範圍的其他報告 |
| 上一輪報告 | 無（本輪首次 code 審查） |

## 2. 審查摘要

逐條對照了 `ui-easy-input.md` 的日期與時間讀取、§3 操作次序表、出生地辨認、§6.1 四種送出情形、§6.2 不用選與 §6.4 錯誤焦點，並追了 `stores/chart.ts` 的等待與競態。日期、時間與 §3 的次序表都符合；沒有發現兩筆出生資料混送，也沒有發現前端計算命盤內容。

問題集中在經度欄與太陽時間：切換視窗會用打到一半的經度換算、換算後改經度沒有反應、超出範圍的經度會讓命盤消失。另外，四題沒有依 FR-077 標出預設。

**結論：PASS WITH WARNINGS**

| P0 | P1 | P2 | P3 | 待確認 |
|---|---|---|---|---|
| 0 | 0 | 4 | 3 | 0 |

## 3. 問題清單

### CODE17-001 [P2] 四題沒有標出哪個選項是預設

- **證據等級**：已重現
- **類型**：缺陷
- **位置**：`frontend/src/components/bazi/OptionQuestion.vue:37-47`；題目資料在 `ComparisonOptions.vue:30-64`
- **對應規範**：FR-077「每題說明選了會改變什麼，並標出預設」（`MUST`）。契約 §6.1 只寫「第一個是預設」，與 spec 不一致時以 spec 為準
- **描述**：選項只有名稱與小字，沒有「預設」字樣。流派細項有標「（預設）」（`ExpertSettings.vue:163`），四題沒有。
- **發生條件**：任何時候；使用者改過某一題後最明顯。
- **實際影響**：改過之後看不出原本的預設是哪一個，只能猜第一項或按「全部改回預設」，而後者會連其他設定一起改掉。
- **證據**：掛載頁面、把年界改成農曆正月初一，讀出四題的全部文字，沒有一處「預設」。`ComparisonOptions.spec.ts:157` 只在註解寫「第一個是預設」，沒有斷言畫面有標示。
- **改善方向**：在 `OptionQuestion` 以 `isDefaultValue` 的結果（太陽時間為 `off`）加「（預設）」，同步契約 §6.1 並補斷言。

### CODE17-002 [P2] 等待經度時切換視窗，會用打到一半的經度換算

- **證據等級**：已重現（jsdom 模擬切換視窗的 blur；未在真實瀏覽器操作）
- **類型**：缺陷
- **位置**：`frontend/src/components/bazi/ComparisonOptions.vue:173-180`
- **對應規範**：FR-077、契約 §6.1「經度有效並離開欄位或按 Enter 後，才……送出一次」
- **描述**：切到別的視窗或分頁時，瀏覽器也會觸發 `blur`，但焦點仍在經度欄（`document.activeElement` 不變）。`onLongitudeBlur` 沒有排除這種情形；同一批程式的 `useFocusedSetting.ts:26-27` 有處理。
- **發生條件**：出生地選東京並排盤 → 選「換成太陽時間」→ 經度打 `13` → 切到地圖查經度。
- **實際影響**：命盤以東經 13 度換算。等待狀態同時結束，使用者回來改成 139.7 並離開欄位，也不會再換算，也沒有附註：欄位是 139.7，命盤卻是 13 度的結果。
- **證據**：探測測試在 blur 後 `activeElement` 仍是經度欄，送出第 2 次請求，`longitude: 13`；改為 139.7 並離開後，請求仍是 2 次，附註為空。
- **改善方向**：`event.target === document.activeElement` 時直接返回，與 `useFocusedSetting` 相同，並補元件測試。

### CODE17-003 [P2] 換成太陽時間後再改經度，命盤不變也沒有說明

- **證據等級**：已重現
- **類型**：風險（契約沒有規定這個情形）
- **位置**：`frontend/src/components/bazi/ComparisonOptions.vue:140-147`、`161-166`
- **對應規範**：FR-056「經度 `MUST` 能在對照選項修改」；契約 §6 開頭文字「排盤後改動，命盤會立刻重排」、§6.1「知道更準的可以改」
- **描述**：只有 `isAwaitingLongitude` 時離開經度欄才會換算，`solarNote` 也只在尚未生效時有字。已採用太陽時間後改經度，兩者都不動作。契約只規定了「清空經度」與「改選沒有代表值的城市」，沒有規定改成另一個有效值。
- **發生條件**：台中市排盤 → 換成太陽時間 → 把 120.68 改成 121 → 離開欄位。
- **實際影響**：畫面文字說會立刻重排，使用者會以為命盤已用新經度。之後改其他設定時命盤會重排，但仍用舊經度，更容易誤會。
- **證據**：改成 121 並離開後，請求數不變、附註為空；接著改神煞，第 3 次請求的 `longitude` 仍是 120.68，欄位顯示 121。
- **改善方向**：請先在契約補上這個情形。最小做法是經度與上次送出的不同時，附註「經度已修改，請按「排出八字」。」；或在出生資料相同時，離開欄位就重排一次。

### CODE17-004 [P2] 超出範圍的經度會送出，並清掉畫面上的命盤

- **證據等級**：已重現（以替身回應 `CAL_LONGITUDE_INVALID`；後端規則以讀程式碼確認）
- **類型**：缺陷
- **位置**：`frontend/src/components/bazi/longitude.ts:5-9`；經 `ComparisonOptions.vue:161-166`、`stores/chart.ts:178-186`、`221`
- **對應規範**：FR-077「沒有有效經度時……`MUST NOT` 送出，也 `MUST NOT` 清除畫面上的命盤」
- **描述**：`parseLongitude` 只檢查是不是數值。少打小數點的 `1397` 被當成有效經度，直接換算；後端只接受 −180～180（`backend/src/hbof/calendar/application/service.py:503-505`），回錯誤後 store 清除命盤。
- **發生條件**：等待經度時填 `1397`、`1215` 之類的值後離開欄位或按 Enter。
- **實際影響**：一個打字錯誤就讓命盤消失，正是 FR-077 要避免的結果。改好經度後也要重新按「排出八字」。
- **證據**：填 `1397` 後送出第 2 次請求，`ChartView` 由存在變成不存在，太陽時間仍為已選。
- **改善方向**：換算前把超出 −180～180 的值視為無效，在經度欄說明，繼續等待。這是固定的數值範圍，不是 FR-057 禁止前端判斷的曆法規則；後端仍為準。

### CODE17-005 [P3] 等待經度期間若其他設定重排失敗，附註說會換算，填好後卻不會

- **證據等級**：已重現
- **類型**：缺陷
- **位置**：`frontend/src/components/bazi/ComparisonOptions.vue:145`、`161-171`；`frontend/src/stores/chart.ts:178-180`、`221`
- **對應規範**：契約 §6.1（沒有命盤時應附註「按「排出八字」後換算。」）
- **描述**：請求失敗會清掉命盤，但等待狀態不變，附註仍是「填好經度後就會換算。」。填好按 Enter 時，`chooseSolarTime` 因沒有命盤而改成等候送出，`convertWithLongitude` 仍回傳 `true` 並攔下 Enter。
- **發生條件**：東京排盤 → 換成太陽時間 → 改神煞時網路失敗 → 填經度按 Enter。
- **實際影響**：第一次 Enter 沒有任何請求，附註才改成按「排出八字」。再按一次即可，沒有資料錯誤。
- **證據**：Enter 後送出 0 次，`defaultPrevented` 為 `true`，附註由前句變成後句。
- **改善方向**：`convertWithLongitude` 與 `solarNote` 都先確認 `chart.response` 存在；沒有命盤時不攔 Enter，由表單送出。

### CODE17-006 [P3] 重打完整縣市名會覆蓋手動改過的經度，只打一部分則不會

- **證據等級**：已重現
- **類型**：缺陷（第十六輪已有同樣的邏輯，本輪契約才寫明規則）
- **位置**：`frontend/src/components/bazi/PlacePicker.vue:50-54`
- **對應規範**：契約 §5「從清單點選時重新帶入代表經度；離開欄位時自動認出的，保留手動改過的經度」
- **描述**：打到完整名稱時，`onQuery` 立刻以 `setSelected` 當成明確選擇，沒有比對 `lastSelected`；`settle` 才有這個判斷。
- **發生條件**：選台中市、經度改 120.9，再把出生地刪成「台」後重打。
- **實際影響**：重打「台中」離開保留 120.9，重打「台中市」變回 120.68。沒選太陽時間時經度欄會收起，不易發現。
- **證據**：兩種輸入的探測結果分別為 `120.9`、`120.68`。
- **改善方向**：`onQuery` 認出的地點與 `lastSelected` 相同時走 `restore`，與 `settle` 共用同一段判斷；補「台中市」的測試。

### CODE17-007 [P3] 英文城市名有空格就找不到，並誤說清單沒有

- **證據等級**：已重現
- **類型**：缺陷
- **位置**：`frontend/src/data/places.ts:69-71`、`94-96`
- **對應規範**：契約 §5「國外城市仍可用 IANA 名稱搜尋」、「找不到」的說明
- **描述**：`searchCities` 先去掉所有空白再比對，`New York` 變成 `NewYork`，而 IANA 名稱是 `America/New_York`。
- **發生條件**：輸入 `New York`、`los angeles`、`hong kong`。
- **實際影響**：顯示「清單沒有這個地方」並請使用者改選別的城市，但這些城市就在清單裡。中文名稱與 `new_york` 正常。
- **證據**：`New York` 0 筆；`new_york` 列出「紐約（美國）」。
- **改善方向**：比對 IANA 名稱時，把查詢文字中間的空白換成底線，或兩邊都去掉空白與底線。

## 4. 角色章節

### 4.1 功能符合性

| 需求／AC | 實作 | 測試 | 狀態 |
|---|---|---|---|
| FR-076、SC-025：日期（契約 §2 每一列） | `birthDate.ts`、`DateFields.vue` | `birthDate.spec.ts`、`BirthForm.spec.ts` | 完成 |
| FR-076、SC-025：時間（契約 §3 規則 1～6 與次序表每一列） | `birthTime.ts`、`TimeFields.vue` | `birthTime.spec.ts`（含 `0100`～`0959` 逐鍵） | 完成 |
| 契約 §4：朗讀 | `FieldReading.vue`、`useTypingPause.ts` | `BirthForm.spec.ts` | 完成（未以螢幕閱讀器確認） |
| FR-056；US9 #1、#2、#5：四組欄位、出生地 | `BirthForm.vue`、`PlacePicker.vue`、`places.ts` | `PlacePicker.spec.ts`、`places.spec.ts` | 部分：CODE17-006、007 |
| FR-063、FR-077；契約 §6.1 四種情形 | `stores/chart.ts:177-203`、`ComparisonOptions.vue:149-180` | `ComparisonOptions.spec.ts`、`stores.spec.ts` | 部分：四種主要流程正確；CODE17-002～005 |
| FR-077：四題並標出預設 | `OptionQuestion.vue` | 無 | 部分：CODE17-001 |
| FR-077、SC-026：這題不用選 | `optionRelevance.ts` | `optionRelevance.spec.ts`、`test_bazi_option_relevance.py` | 完成；界限與 JSON 相同 |
| FR-077：流派細項、項數、全部改回預設（US9 #9、#10） | `ExpertSettings.vue`、`schoolSettings.ts` | `ExpertSettings.spec.ts`、`ComparisonOptions.spec.ts` | 完成 |
| FR-057：不判斷曆法 | 前端只整理格式與比對固定範圍 | `BirthForm.spec.ts` | 完成 |
| 契約 §6.4：錯誤文字、展開與焦點 | `errors.ts`、`ComparisonOptions.vue:200-212` | `ErrorPanel.spec.ts`、`BirthForm.spec.ts` | 完成 |

### 4.2 Backend 審查

只新增 `test_bazi_option_relevance.py`，沒有改程式。測試逐年檢查年界兩端，含農曆閏十月；晚子時檢查 001 實際採用的偏移，並有範圍外的反例，不是空洞的斷言。

### 4.3 Frontend 審查

- **資料混用**：出生資料不同時不併入新經度；其他設定以上次送出的資料重送，與契約相同。同為台北時區而只換縣市時視為「資料相同」並採用新縣市的經度，這是契約「經度除外」的規定。
- **競態**：載入中再改設定時，舊回應會被丟棄；第一次載入中選太陽時間只記下選擇；換了出生資料的請求被設定變更取代後，舊命盤仍隱藏。沒有發現問題。
- **憲法原則 II**：前端沒有推算時辰、節氣或命盤。
- **複雜度**：新檔職責清楚，沒有需要處理的過度設計。

### 4.4 API 整合審查

請求欄位與錯誤碼沒有變更；`timezone` 錯誤改對應 `place`，`BaziPage.vue` 的欄位清單同步。地名不在請求中。

### 4.5 測試結果與既有斷言

相關的 13 個元件測試檔 728 passed，型別檢查通過，後端 8 passed。比對了 `BirthForm`、`PlacePicker`、`SettingsSwitch`、`AdvancedSettings` 的舊測試：移除的項目都對應已取消的欄位或已改寫的需求，沒有發現仍需要而失去的檢查。缺少的是 CODE17-001～007 的情形。

### 4.6 安全性與效能風險

沒有發現新的儲存、網址或日誌寫入，也沒有 `v-html`。計時器在元件卸載時清除。

## 5. 執行紀錄

| 指令 | 結束代碼 | 結果摘要 |
|---|---|---|
| `vitest run --maxWorkers=3`（13 個相關檔案） | 未單獨記錄（經管線輸出） | 13 檔、728 passed |
| `vue-tsc --noEmit` | 0 | 無錯誤 |
| `uv run --no-sync pytest tests/integration/test_bazi_option_relevance.py` | 未單獨記錄（經管線輸出） | 8 passed，115.75 秒 |
| 探測測試（系統暫存資料夾，掛載 `BaziPage`，後端為替身） | 未單獨記錄（經管線輸出） | 8 項執行完成，結果見各問題的證據；只記錄行為，不是通過與否的斷言 |

沒有啟動伺服器，沒有使用 8000、4173、8017 埠，沒有重建 `dist`。沒有執行 ESLint、Prettier、建置、E2E 與其餘元件測試。

## 6. 需要人工確認

- CODE17-003：換成太陽時間後改經度，要立刻重排，還是附註請使用者按「排出八字」？契約需要補一句。
- tasks「待負責人知悉」已列的四項（例如 `183` 的處理）是已揭露的事項，本報告不重複列為問題。
