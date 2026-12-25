# code 審查報告：002-bazi-chart 第十九輪＋名詞說明（a8bfe27）

## 1. 審查資訊

| 項目 | 內容 |
|---|---|
| 角色 | code |
| 審查 agent | Claude Code（claude-opus-5-6），未參與撰寫；同一 agent 另執行 qa 角色，兩份報告不是由不同 agent 產生 |
| skill 版本 | sdd-review 1.0.0 |
| 專案設定檔 | 無。暫用：文件位置依 Spec Kit；檢查指令依 `AGENTS.md` 與 `verification-report.md` §15；禁止操作 8000、4173 埠（專案負責人的服務）；報告放 `specs/002-bazi-chart/reviews/` |
| 日期 | 2026-12-25 |
| Feature | `specs/002-bazi-chart` |
| Commit | `73b3441ffac0de5b0da1af30554672e112cca84f`；未提交變更：無 |
| 比較基準 | `9915afea887ac42bc49ac1279dce7bd6eac3c844`（origin/main） |
| 涵蓋 task | T284～T301（含 T295a）；另含沒有 task 的 `a8bfe27` |
| 不在範圍 | 素材引用的古籍原文是否正確（沒有查影印本或維基文庫）；NVDA；Firefox、Safari、實體手機 |
| 上一輪報告 | 無（首次實作審查）。設計審查報告沒有事先閱讀 |

## 2. 審查摘要

後端的十項神煞與柱空亡正確。我另寫一支不使用產品查表的程式，直接解析素材 §11.4 的文字，與產品比對 60,000 組隨機四柱（含缺柱、三種羊刃取法、三種三合系基準、兩種落在本柱設定），結果全部一致。既有測試的預期值修改都能對到 spec，沒有發現放寬、skip 或刪除斷言。沒有阻擋合併的問題。需要追蹤的是三項頁面與文件問題：同一神煞同時顯示為命中與「不算命中」、格局說明指向常常不存在的欄位、名詞說明沒有 spec 依據。

**結論：PASS WITH WARNINGS**

| P0 | P1 | P2 | P3 | 待確認 |
|---|---|---|---|---|
| 0 | 0 | 3 | 2 | 0 |

## 3. 問題清單

### CODE-001 [P2] 年支與日支相同時，將星或華蓋同時顯示為命中與「不算命中」

- **證據等級**：已重現
- **類型**：缺陷
- **位置**：`frontend/src/components/bazi/shenshaSelfSeat.ts:12-20`；`frontend/src/components/bazi/PillarsTable.vue`（`selfSeatText` 與 `self-seat-line`）；`frontend/src/components/bazi/ShenshaList.vue`（`data-shensha-self-seat` 區）
- **對應規範**：FR-086、FR-019 自坐規則、`contracts/ui-content.md` §8「落在本柱」
- **描述**：年支組查到日柱、日支組查到年柱，兩柱都是一般命中；同時兩組各自查到自己的基準柱，又各輸出一個旗標。頁面只排除 `is_self_seat = true` 的命中，所以這兩個旗標仍寫「不算命中」。
- **發生條件**：預設設定，年支等於日支，且為子、午、卯、酉（將星）或辰、戌、丑、未（華蓋）。144 種年日支組合中有 8 種，約 5.6%。
- **實際影響**：四柱表寫年柱、日柱有將星，表下卻寫「落在本柱（不算命中）：將星（年柱）、將星（日柱）」，兩句互相矛盾。進階資料同樣如此。盤面資料本身正確。
- **證據**：1990-05-17 10:30 台北男（庚午 辛巳 壬午 乙巳），見 QA 報告 §4.4。程式符合 §8 的字面規則；元件測試「a hit that is not self-seated」也把這個行為寫成預期，所以要先改文件。這個情形在第十八輪以前就有，但第十九輪重寫了這段規則與文字，沒有處理到。
- **改善方向**：先在 FR-086 與 §8 定案。建議：該柱已有同一神煞的命中（不論是否 `is_self_seat`）時，不再列為「不算命中」；或改寫文字，說明只是「其中一組不算」。後端輸出不必改。

### CODE-002 [P2] 格局說明指向「取格藏干」，但約半數命盤沒有這個欄位

- **證據等級**：已重現
- **類型**：缺陷（說明文字錯誤，`a8bfe27`）
- **位置**：`frontend/src/components/bazi/GejuPanel.vue:101-103`；欄位條件在同檔 `basis.hidden_stem !== null`；後端 `backend/src/hbof/bazi/domain/geju.py:259`、`:378`、`:421`
- **對應規範**：FR-025、FR-058、FR-044
- **描述**：說明固定寫「分類時採用的藏干列在『取格藏干』」。建祿格、月刃格與雜氣格的 `hidden_stem` 為 null，畫面沒有這一欄；雜氣格的藏干列在候選清單，建祿、月刃看的是祿刃位，不看藏干。
- **發生條件**：月支為辰、戌、丑、未，或月令格局為建祿、月刃。
- **實際影響**：讀者找不到說明所指的欄位，也會誤以為每種格局都依藏干分類。現有 fixture 中有格局結果的 28 張命盤，16 張沒有這個欄位。
- **證據**：1996-06-18 時辰不詳，畫面為「月令格局 月刃格／月支 午（刃位）」，沒有取格藏干。元件測試 `ChartView.spec.ts` 只查「月柱的地支」，不會發現。
- **改善方向**：改成有條件的說法（有採用藏干時才列出），或只在該欄位存在時顯示這一句；補一個雜氣格或月刃格的測試。

### CODE-003 [P2] 名詞說明（a8bfe27）沒有 spec、plan 或 task 依據

- **證據等級**：程式碼確認
- **類型**：缺陷（可追溯性）
- **位置**：commit `a8bfe27`（13 個檔案，沒有修改 `specs/`）；`spec.md` US10 情境 10、FR-074「直接顯示」
- **對應規範**：憲法原則 I（未載於 `spec` 的功能 `MUST NOT` 自行擴充；實作 `MUST` 可追溯至需求）
- **描述**：
  - 四組可展開說明與數段固定說明是新的使用者可見內容，沒有需求編號、合約文字或任務。第十九輪的 FR-086 與 §8 只補到四柱的三則詞條，其餘寫「既有的詞條與次序保留」，沒有列出文字。十神五組、干支關係、流年與各區塊的說明完全沒有合約。
  - US10 情境 10 寫首次顯示「只看到」摘要卡、四柱表四列等項目；現在另有「四柱名詞說明」，候選命盤有兩個。FR-074 的直接顯示清單也沒有它。
- **實際影響**：這些文字沒有經過設計審查，CODE-002 就是例子；日後修改也沒有核對依據。內容是固定文字，沒有計算、吉凶或個資，所以不列為阻擋。
- **改善方向**：在 spec 補一條需求並更新 FR-074 與 US10 情境 10，在 `ui-content.md` 列出全部文字，由專案負責人確認。

### CODE-004 [P3] 「日上見」「落在本柱」的說明與新增神煞不完全相符

- **證據等級**：已重現
- **類型**：建議
- **位置**：`frontend/src/components/bazi/PillarsTable.vue`「神煞」詞條；`contracts/ui-content.md` §8「名詞說明」
- **對應規範**：FR-086、FR-087
- **描述**：說明寫「『日上見』指在日干查到」，但德秀貴人在日干查到時依 FR-087 不標。說明寫「『落在本柱』指查到的位置就在作為依據的那一柱」，但福星、太極、天官貴人以年干查到年支、以日干查到日支時，依規定是一般命中，也不標。
- **發生條件**：預設設定下很常見，例如 §18.1 的日柱德秀與年柱福星。
- **實際影響**：細看的讀者會以為漏標。程式與合約一致，屬文字精確度。
- **改善方向**：把「日上見」限定為天德、月德貴人；把「落在本柱」限定為「查找時本來不看自己那一柱的神煞」。

### CODE-005 [P3] 幾處文件與註解過時或編號錯誤

- **證據等級**：程式碼確認
- **類型**：建議
- **位置與描述**：
  - `specs/002-bazi-chart/verification-report.md:334` 寫「頁面尚未提交」，實際已提交於 `73b3441`。
  - `backend/tests/contract/test_contract_bazi_settings.py:37` 註解引用 OD-21（勾絞煞），預設改為擴充集應為 OD-20。
  - `backend/tests/reference/test_bazi_vs_shouxing.py:457` 引用 SC-030（頁面收合），柱空亡核對應為 SC-003。
- **對應規範**：憲法原則 I（可追溯）
- **發生條件／實際影響**：只影響查閱。
- **改善方向**：在 T302 收尾時一併更正。

## 4. 審查內容

### 4.1 功能符合性

| 驗收 | 實作 | 測試 | 狀態 |
|---|---|---|---|
| US1 #1、#6（自坐、柱空亡） | `domain/pillars.py` `_pillar_void` | `test_pillars.py`、`test_bazi_material_cases.py`、`test_bazi_vs_shouxing.py` | 完成 |
| US2 #1、#9～#11、#13（示範盤清單） | `domain/shensha.py` | `test_shensha_extended.py`、`bazi_material_cases.py` | 完成 |
| US2 #15～#18（新增十項） | `_extended_rules` 與 `tables/shensha.py` | `test_shensha_round19.py`、UI fixture | 完成 |
| US4 #1、#11、#12 | `PillarsTable.vue`、`ShenshaList.vue` | 元件測試、`flows`、`responsive`、`content-scan` | 完成 |
| US5 #1、#3（缺柱） | 同上，缺柱時各規則略過 | `test_undetermined.py`、`test_contract_bazi_partial.py` | 完成 |
| US7 #2、#7（飛刃、六厄連動） | `_day_stem_feiren_hongyan`、`_liue_rules` | `test_settings_effects.py` | 完成 |
| US7 #3（計入命中） | `shenshaSelfSeat.ts` | `PillarsTable.spec.ts`、`ShenshaList.spec.ts` | 完成；預設設定下另有 CODE-001 |
| US10 #10（首次顯示） | `PillarsTable.vue` | `content.spec.ts` | 部分：多出名詞說明，見 CODE-003 |
| FR-041、FR-042（版本 1.3.0／2.7.0） | `rule_version.py` | `test_rule_version.py` 與素材檔版本比對 | 完成 |

### 4.2 Backend 審查

- 十張表與素材 §11.4 一致；勾絞另以「前後三辰」、飛刃另以「羊刃支取沖」推算核對。
- 六甲空亡直接取自 `build_void`，沒有另寫算法；日柱缺失時不輸出。
- 核心集的命中與擴充集中 `set = core` 的命中完全相同（60,000 組）。
- 福星的「卯」註記只附在卯支命中，合併後不重複。新增項目不產生自坐旗標。
- 沒有新增依賴、輸入欄位或日誌內容。

### 4.3 Frontend 審查

- 頁面沒有自行計算柱空亡或神煞；大運、流年欄顯示「—」。
- 其他名詞說明逐條核對 spec 與素材：通根、透干、虛浮、五行計分、十神計數、半合與拱合、歲運並臨、反吟、天剋地沖、童限、納音末字（30 個全部成立），都正確。
- 納音移除五行標籤後，末字仍寫出五行，並有朗讀文字，沒有只靠顏色。
- `src/` 中的「自坐」只剩四柱表那一列、它的說明與「土的長生」補充；其餘為產生的型別檔註解。

### 4.4 API 整合審查

`schema.gen.ts`、`contracts/openapi.json` 與後端 schema 由契約測試核對，結果通過。`pillar_void` 為必填；`shensha_set` 前後端預設都是 `extended`。

### 4.5 測試結果與預期值修改

- 指令結果見第 5 節。
- 既有測試的修改逐段看過，分為四類：版本與預設值；驗證核心集的測試改為明確指定 `core`，斷言保留；完整清單加入福星與德秀；代表「改了一項」的選項由 `extended` 改為 `core`。都能對到 FR-020、FR-040～FR-042、FR-085～FR-087 與 tasks 的紀錄。
- 第十五輪基準檔沒有重產，並新增內容雜湊檢查；正規化只移除列名的欄位與十個代碼，另有植入錯誤的反例。
- 測試資料只有素材案例、既有案例與合成的 1984-09-17，沒有發現真實使用者資料。

### 4.6 安全性與效能風險

沒有新的攻擊面。`tests/perf` 5 項通過。

## 5. 執行紀錄

| 指令 | 結束代碼 | 結果摘要 |
|---|---|---|
| `uv run --no-sync pytest -q -m "not perf and not exhaustive"` | 0 | 7,830 passed、1 skipped、7 deselected |
| `uv run --no-sync pytest -q -m perf` | 未單獨記錄 | 5 passed（與其他測試同時執行） |
| `ruff check`、`ruff format --check`、`pyright` | 未單獨記錄 | All checks passed；269 files already formatted；0 errors |
| `vitest run` | 0 | 1,346 passed（41 檔） |
| `vue-tsc --noEmit`、`eslint --max-warnings 0` | 未單獨記錄 | 沒有錯誤輸出 |
| `prettier --check src tests` | 未單獨記錄 | 全部符合 |
| `vite build --outDir <暫存>` | 未單獨記錄 | 成功；內容與 `frontend/dist` 相同 |
| Playwright（`tmp/reading.config.ts`，18123、14173 埠） | 0 | 144 passed |
| 暫存腳本 `verify19.py` | 0 | 60,000 組全部一致 |

`verify19.py` 摘要：以正規表示式解析素材 §11.4 各列，獨立計算十項神煞、來源組、註記與柱空亡，再與 `build_shensha`、`build_pillars` 比對。

## 6. 需要人工確認

1. CODE-001：同一柱已命中時，「不算命中」那一行要省略還是改寫。
2. CODE-003：是否追認名詞說明，並把文字補進 spec 與合約。
3. 是否建立專案審查設定檔（`docs/review-profile.md`）。
