# spec 審查報告：002-bazi-chart 第二十四輪

## 1. 審查資訊

| 項目 | 內容 |
|---|---|
| 角色 | spec（T366） |
| 審查 agent | Claude Code（claude-opus-5-6），未參與撰寫 |
| skill | sdd-review |
| 專案設定檔 | 無。暫用：`AGENTS.md`、憲法 3.0.0、Spec Kit 框架對照；報告放 `specs/002-bazi-chart/reviews/` |
| 日期 | 2026-12-29 |
| Feature | `specs/002-bazi-chart` |
| Commit | `7e6832b00fec9bf2b7f69d934f1877c511ba7670`；未提交變更：有，即本次審查的 15 個檔案（八字素材、spec、plan、research、data-model、quickstart、tasks、checklists、drafts/round22-shensha-revision，以及 contracts 的 openapi.json、python-interface、shensha-notes.json、shensha-notes-rules.json、ui-content、ui-easy-input） |
| 涵蓋 task | T366～T376（都還沒開始） |
| 不在範圍 | 「天官貴人要不要改」「災煞要不要加」已由專案負責人決定，不審。`專案素材/ba-zi-wang-shuai-jiao-zhun-ming-li.md` 不屬於本輪 |
| 上一輪報告 | 無（本輪首次審查） |

## 2. 審查摘要

（首次審查）審查天官貴人改依古籍、新增災煞的條文、情境、契約、說明文字與任務。另外在系統暫存區的副本裡套用預定的後端與前端改動，跑相關的測試檔。

查表、六個情境的預期值、註記條件、「災」字的放行與第十五輪基準的做法都正確。問題在連帶的地方：plan 說 003 的提示詞不變，實際上會變；T372 的次序讓它無法全部通過；任務漏列幾個會失敗的檔案；SC-029 沒有跟著改。這些都能在寫測試前改好，不影響設計方向。

**目前結論（複審後，2026-12-29）：PASS**。SPEC24-001～009 都已修正；複審另有 5 項 P3，見第 7 節。

| P0 | P1 | P2 | P3 | 待確認 |
|---|---|---|---|---|
| 0 | 0 | 0 | 5 | 0 |

**首次審查的結論：PASS WITH WARNINGS**（以下第 3～6 節是首次審查的內容，保留原樣）

| P0 | P1 | P2 | P3 | 待確認 |
|---|---|---|---|---|
| 0 | 0 | 4 | 5 | 0 |

## 3. 問題清單

### SPEC24-001 [P2] 加上「災煞」的名稱會改變 003 的提示詞，plan 卻寫不改

- **證據等級**：已重現
- **類型**：缺陷（設計文件與程式不符，任務漏列）
- **位置**：`plan.md:903`、`research.md:1008`、`tasks.md:3554`（T370）、`tasks.md:3559`（T372）
- **對應規範**：憲法原則 I、III；Feature 003 FR-017
- **描述**：plan 寫「提示詞、紅線規則與檢查邏輯不改」。但提示詞的名詞清單直接由 `labels.TERMS` 產生（`backend/src/hbof/explain/application/prompt.py:488`），`labels.py` 加一個名稱，提問、報告與兩種重寫的提示詞內容和版本代碼都會變。
- **發生條件**：`explain/domain/labels.py` 加上 `zaisha`。
- **實際影響**：
  - `backend/tests/unit/explain/test_changes.py:219-230` 把兩個版本代碼寫死，T372 執行後會失敗，而任務沒有列這個檔案。
  - 該測試的說明寫著，付費評估的危機與傷害結果只對那一組內容有效。直接把代碼換成新值，等於默默放掉這個限制。
- **證據**：副本中 `PROMPT_VERSION` 由 `5-0d6b0dfd` 變為 `5-7e202bc2`，`REPORT_PROMPT_VERSION` 由 `report-3-4754eab8` 變為 `report-3-6ceecae5`；`test_changes.py` 1 failed、48 passed。專案現況是 49 passed。
- **改善方向**：plan 與 R-48 改寫為「指示文字不改，名詞清單多一個名稱，所以提示詞的版本代碼會變」；T370 列入 `test_changes.py`；在 T367 請專案負責人確認：接受這個差異並記錄，或併入 003 下一次付費評估。

### SPEC24-002 [P2] T372 要求全部後端檢查通過，但其中兩項要等前端檔案改好

- **證據等級**：已重現
- **類型**：缺陷（任務次序、漏列 fixture）
- **位置**：`tasks.md:3559-3560`（T372、T373）；`plan.md` 第二十四輪「檔案變動」的 `frontend/tests/fixtures/**/*.json`
- **對應規範**：SDD 任務須可依序執行；憲法原則 V
- **描述**：`backend/tests/unit/explain/test_labels.py` 會拿後端名稱比對前端的兩個檔案：
  - `frontend/src/labels/codes.ts`，到 T373 才改。
  - `frontend/tests/fixtures/explain/facts.json`，沒有任何任務提到。plan 說 fixture 由匯出腳本重新產生，但 `export_bazi_ui_fixtures.py` 只寫 `bazi-*.json`，不含這一份，也沒有找到產生它的腳本。
- **發生條件**：照 T372 → T373 的次序執行。
- **實際影響**：T372 不可能完成；`facts.json` 沒改時，T373 的 `explainLabels.spec.ts` 也會失敗。
- **證據**：副本只做 T372 時，`test_same_names_as_the_frontend[SHENSHA_LABELS]` 與 `test_the_fixture_of_the_page_holds_every_term` 失敗。再改 `codes.ts` 後，第二項仍失敗；前端的「每個神煞都在後端的名詞代碼裡」（`explainLabels.spec.ts:239`）也失敗。
- **改善方向**：把 `codes.ts` 的名稱與 `facts.json` 的 `terms` 移到 T372，並寫明 `facts.json` 要手動加一個名詞；或把「執行全部後端檢查」移到 T373 之後。

### SPEC24-003 [P2] T368、T369 漏列會失敗的檔案，追溯表漏三個情境

- **證據等級**：已重現（`export_bazi_round15_baseline.py` 一項為程式碼確認並以副本驗證）
- **類型**：缺陷（任務不完整）
- **位置**：`tasks.md:3546-3553`、`tasks.md:3580`
- **對應規範**：FR-093、SC-023、SC-034、US2 #9～#11、#13
- **描述**：下列檔案一定要改，任務卻沒有寫出檔名：

| 檔案 | 情況 |
|---|---|
| `backend/tests/unit/bazi/test_shensha_extended.py` | 副本 4 項失敗：US2 #9、#10、#11、#13 的示範命盤完整清單 |
| `backend/scripts/export_bazi_round15_baseline.py`（`:75-90`） | 比對前移除的清單在這支腳本，不在測試檔；不改它，T368 的基準測試會失敗 |
| `frontend/tests/component/shenshaNotesText.spec.ts`（`:17-18`） | 寫死 40 項；套用全部改動後仍失敗（41 對 40） |
| `frontend/tests/fixtures/explain/facts.json`、`backend/tests/unit/explain/test_changes.py` | 見 SPEC24-001、002 |

  下列檔案只被「版本號、版本摘要與常數快照」一句帶過，副本中確實失敗，建議寫出檔名：`unit/bazi/test_rule_version.py`（28 項）、`test_chart_invariants.py`、`test_chart_meta.py`、`test_public_interface.py`，以及 `contract/test_contract_bazi_chart.py`。
- **發生條件**：實作者照任務清單改測試。
- **實際影響**：T371 的 Red 紀錄不完整，實作後才冒出沒預期的失敗。US2 #10、#11、#13 的條文不用改，但它們的測試比對完整清單，會多出災煞；追溯表沒有這三個情境。
- **證據**：副本執行結果見第 5 節。
- **改善方向**：在 T368、T369 補上檔名，追溯表的 US2 一列加上 #10、#11、#13；plan 的檔案變動加上基準腳本，並註明只改移除清單，基準 JSON 不動。

### SPEC24-004 [P2] SC-029 沒有寫第二十四輪的比對方式

- **證據等級**：已重現
- **類型**：缺陷（驗收條文沒有跟著改）
- **位置**：`spec.md:1101`；對照 `spec.md:1095`（SC-023 已改）
- **對應規範**：SC-023、SC-029、FR-042；R-48「回歸基準」
- **描述**：SC-029 逐輪列出依 SC-023 做的調整（第十九、二十、二十二輪），沒有第二十四輪移除災煞這一項。第二十二輪審查的 SPEC22-002 是同一類問題。
- **發生條件**：照 SC-029 的字面驗收。
- **實際影響**：測試移除的內容比 SC-029 允許的多，審查時無法判斷是否核准過。
- **證據**：副本不移除 `zaisha` 時，`test_existing_fields_equal_the_baseline` 失敗；加入移除清單後 30 項全部通過。
- **改善方向**：SC-029 句尾加上「第二十四輪起另依 SC-023 移除災煞」。

### SPEC24-005 [P3] T370 大部分不會是 Red，引用的事實文字也和程式不同

- **證據等級**：已重現
- **類型**：缺陷（任務描述）
- **位置**：`tasks.md:3554`
- **描述**：
  - 用現有程式執行，下列都已經成立：AI 自己寫出「災煞」會被抓到；「火災」「天災」「消災」不會被當成寫出神煞；`{{fact:shensha.zaisha.year}}，表示會受傷。` 會被擋。這幾項是回歸，只有名稱對照表是 Red。
  - T370 寫「年支的神煞：災煞」，程式產生的是「年柱的神煞：災煞」（`fact_text.py:342`、`labels.py:19-21`）。照 T370 寫，測到的是不會出現的句子。
  - 「天災難免」「花錢消災」會被共用紅線以 `scare`、`selling` 擋下，這是既有規則。測試只能斷言「沒有被當成寫出神煞」，不能斷言「沒有違規」。
- **改善方向**：T370 比照 T368 把這幾項標為回歸，並改為「年柱的神煞：災煞」。

### SPEC24-006 [P3] 兩個測試會繼續通過，但少檢查一項

- **證據等級**：程式碼確認
- **類型**：風險（測試涵蓋）
- **位置**：`backend/tests/unit/explain/test_prompt.py:140`、`backend/tests/unit/bazi/test_undetermined.py:131-145`
- **描述**：
  - `test_prompt.py` 用 `list(ShenshaCode)[-10:]` 取「沒有列出意象的神煞」。data-model §1.8 規定 `zaisha` 附加在列舉最後，所以範圍會往後移一格，福星貴人不再被檢查。
  - `test_undetermined.py` 的 `ROUND19_CODES` 是寫死的十項，災煞在柱位不詳時的行為沒有被它涵蓋。
- **改善方向**：前者改為 11 項或列出代碼；後者加上災煞，或在新的 `test_shensha_round24.py` 寫明由它涵蓋。

### SPEC24-007 [P3] R-48 的 fixture 數量寫錯：多出災煞的是 14 張，不是 15 張

- **證據等級**：已重現
- **類型**：缺陷（數字）
- **位置**：`research.md:1000`
- **描述**：重新匯出後，30 張命盤中 14 張有災煞。`bazi-us2-1-core-shensha` 的四柱也符合條件，但它用核心集，所以不輸出。天官貴人改變 11 張是對的；36.6%、47.8%、39.7% 重算後也都相符。
- **實際影響**：T372 要「逐份確認差異」，拿 15 去對會找不到第 15 張。
- **改善方向**：改為 14 張。

### SPEC24-008 [P3] 天官貴人的出處提到讀者不知道的「同一個算法」

- **證據等級**：程式碼確認
- **類型**：建議（文字）
- **位置**：`contracts/shensha-notes.json` 的 `tianguan_guiren.source`
- **對應規範**：FR-092（白話、不誤導）
- **描述**：「只有天干『戊』不同：本站用同一個算法取卯，歌訣寫的是丑。」前文沒有提過任何算法，讀者會以為漏看了一段。
- **改善方向**：例如改為「只有天干『戊』不同：書上的推算方法會得到卯和丑兩個答案，本站取先遇到的卯，歌訣寫的是丑。」這屬於 OD-44 的核准內容；改字後版本 4 的雜湊要重算。

### SPEC24-009 [P3] 其他沒有跟上的地方

- **證據等級**：程式碼確認
- **類型**：建議
- **位置與改善方向**：
  1. `spec.md:366`：US2 #15 開頭仍是「第十九輪新增十項的結果恰為」，底下卻列了災煞。改為「第十九輪新增十項與災煞」；`backend/tests/reference/bazi_material_cases.py:1421` 逐字引用這一句，要一起改。
  2. `quickstart.md:311` 仍寫 SC-001～SC-034，應為 SC-035；§4 的對照表也沒有 SC-034、SC-035 兩列。
  3. `spec.md:1108`：SC-035 沒有列出本輪改寫的 US7 #7，也沒有寫「改版前」是哪個 commit。補上 `7e6832b`，並寫明只比對 `bazi-*.json`，不含 `explain/facts.json`。
  4. `research.md:98`：版本沿革在第二十四輪之前漏掉 2026-12-29 合併後的 `2.10.0`，次序看起來是 2.9.0 直接到 2.11.0。
  5. `frontend/tests/requirements-map.ts:104`：項目寫「含第十九輪十項」，可加上災煞與 FR-093。現有測試不會因此失敗。

## 4. spec 角色輸出

### 需求追溯

| 需求 | 情境與 SC | 設計 | task | 缺口 |
|---|---|---|---|---|
| FR-020、FR-093 | US2 #9、#15、#16、#18～#20；SC-035 | R-48、data-model §1.8、python-interface §14 | T368、T372 | US2 #10、#11、#13 與測試檔（SPEC24-003） |
| FR-087（天官貴人） | US2 #16、#19、#20；SC-035 | R-48、data-model §1.8、ui-content §8 | T368、T372 | 無 |
| FR-040 | US2 #18；US7 #7 | ui-easy-input、data-model §1.18 | T368、T369、T372、T373 | SC-035 沒列 US7 #7（SPEC24-009） |
| FR-041、FR-042 | SC-023、SC-029 | R-48 | T368、T372 | SC-029（SPEC24-004）；基準腳本（SPEC24-003） |
| FR-065、FR-092 | US4 #1、#11、#16；SC-021、SC-034 | ui-content §8、§11；兩份 JSON | T369、T373 | `shenshaNotesText.spec.ts`（SPEC24-003） |
| 003 的名稱與用語 | 003 FR-017 | plan「003」 | T370、T372、T374 | 提示詞版本、`facts.json`（SPEC24-001、002） |

數量已重算：93 項 FR、35 項 SC、132 個情境，和 plan、checklist 相符。

### 審查問題的結果

1. **沒跟著改的地方**：SPEC24-001～004、006、009。已搜尋 specs/002、specs/003、素材、backend、frontend 的「六厄」「liue」「40 項」「TIANGUAN_COMMON_TABLE」「通行表」、舊版本號與神煞清單。specs/003 沒有需要改的神煞數量或版本；產品程式要改的檔案，T372、T373 都有列。
2. **情境的預期值**：#9、#15、#16、#18～#20 全部正確，由素材 §11.1、§11.4 手算。#9、#15、#16、#19、#20 另以副本執行，結果相同；#18 只有手算。
3. **註記**：FR-087、data-model、ui-content、python-interface、openapi.json 的代碼、條件與文字一致。十個天干的目標地支都不同，所以年干與日干合併時註記不會衝突。
4. **「災」的放行**：正確，沒有太寬。例外只放行「《三命通會》卷三〈論災煞〉。」整句，內文沒有「災」；頁面掃描只去掉完整的「災煞」。R-48 對 `_SHORT_SHENSHA` 的說法正確：`_names` 只留兩個字以上的部分（`checks.py:103-107`），副本中簡寫清單沒有「災」。
5. **說明文字**：
   - 災煞的說明好壞兩面都有條件，沒有死亡、疾病名稱與時間，寫明「不會告訴你什麼時候會受傷，也不能說明身體狀況」，引申有標示。符合 FR-092 與憲法原則 VI，也通過後端與 003 的紅線檢查。
   - 天官貴人的出處內容正確，只有一句不好懂（SPEC24-008）。
6. **Red／Green**：可行，實作前的狀態如下，T371 應分開記錄。
   - 契約先改造成的失敗：`test_shensha_notes_redlines.py` 4 項、`unit/bazi/test_codes.py` 2 項（兩個列舉）；`shenshaNotesText.spec.ts` 讀程式碼判斷也會失敗，沒有在專案內執行。這些在寫 T368、T369 之前就已經是紅的。
   - 實作前就會通過，屬於回歸：第十五輪基準、T370 的大部分（SPEC24-005）、新說明文字的禁用詞、必備句子與 003 `find_redlines` 檢查。
   - 這個分支在實作完成前推送，CI 會失敗。
7. **第十五輪基準**：做法正確。基準 JSON 不動，只在比對前移除 `zaisha`；副本這樣做後 30 項全部通過。漏的是腳本檔名與 SC-029。
8. **SC-035 的 fixture 比對**：可以執行，本次已做過一次。28 份檔案、30 張命盤扣除天官貴人、災煞與三個版本欄位（`bazi_rule_version`、`material_version`、`bazi_version_summary_code`）後，沒有其他差異。

### 已檢查、沒有問題的內容

- **天官貴人的表**：以五虎遁從寅月起排十二個月重推，八干只有一個答案，丁有寅、子，戊有卯、丑，和素材相同。
- **災煞的表**：四組都等於劫煞的下一支，也是將星的對沖。
- **比例**：518,400 種組合重算為災煞 36.6%、天官貴人 47.8% → 39.7%，和 R-48 相同。
- **倫理與隱私**：沒有新的輸入、儲存、請求或日誌；測試只用素材與合成日期。

### 具體改善建議

1. T367 送核准前先改 SPEC24-001～004，都是文件的小範圍修改。SPEC24-001 需要負責人決定。
2. SPEC24-008 的文字在負責人核准 OD-44 之前定案。
3. 其餘 P3 隨手補上。

## 5. 執行紀錄

模擬都在系統暫存區的副本進行。Python 使用 `backend/.venv`，設 `PYTHONDONTWRITEBYTECODE=1`，pytest 加 `-p no:cacheprovider`。輸出經過管線，沒有直接取得結束代碼。

**對專案目錄的影響**：副本執行 Vitest 時，以目錄連結共用專案的 `frontend/node_modules`，因此在 `frontend/node_modules/.vitest-cache` 寫入了 214 個快取檔（22:59:09～22:59:37）。這超出「只能寫報告」的範圍，是審查者的疏失。該目錄已被 git 忽略，原始檔、文件與套件沒有改動；連結已移除，快取沒有刪除。擔心影響時可刪掉 `.vitest-cache`，它會自動重建。

在專案內執行（程式未改）：

| 測試檔 | 結果 |
|---|---|
| `contract/test_shensha_notes_redlines.py` | 133 passed、4 failed |
| `unit/bazi/test_codes.py` | 72 passed、2 failed |
| `contract/test_contract_bazi_chart.py`、`test_contract_tooling.py` | 12、16 passed |
| `unit/explain/test_labels.py`、`test_changes.py` | 30、49 passed |

在副本執行（後端已套用預定改動，測試未改；只列有失敗的）：

| 測試檔 | 失敗／通過 |
|---|---|
| `unit/bazi/test_rule_version.py` | 28／139 |
| `unit/bazi/test_shensha_round19.py` | 11／130 |
| `unit/bazi/test_shensha_extended.py` | 4／150 |
| `unit/bazi/test_settings_effects.py` | 2／97 |
| `unit/bazi/test_chart_invariants.py`、`test_chart_meta.py`、`test_public_interface.py` | 2、2、1 項失敗 |
| `contract/test_contract_bazi_chart.py` | 1／11 |
| `integration/test_bazi_round15_baseline.py` | 1／29；移除清單加上 `zaisha` 後 0／30 |
| `integration/test_bazi_ui_fixtures_drift.py` | 1／110 |
| `reference/test_bazi_material_cases.py` | 6／103 |
| `reference/test_bazi_fixture_provenance.py` | 2／164 |
| `unit/explain/test_labels.py` | 1／29；`codes.ts` 未改時 2／28 |
| `unit/explain/test_changes.py` | 1／48 |

副本中全部通過的還有：`unit/bazi` 的 `test_codes`、`test_shensha_settings`、`test_undetermined`、`test_structure`；`contract` 的 `test_contract_bazi_content`、`_settings`、`_partial`、`test_contract_tooling`、`test_contract_merge`、`test_error_code_matrix`；`integration` 的 `test_app_factory`、`test_bazi_http_service_parity`；`reference` 的 `test_bazi_settings_reference`、`test_bazi_content_reference`；`unit/explain` 的 `test_prompt`、`test_facts`、`test_facts_fields`、`test_facts_signals`、`test_fact_text_signals`、`test_claims_rules`、`test_claims_of_findings`、`test_fixed_texts`、`test_what_is_not_listed`、`test_cited_terms`、`test_report`；`unit/scripts/test_explain_evaluation_report`。

副本前端（已套用預定改動，測試未改）：執行 14 個元件測試檔，22 failed、743 passed，7 個檔案有失敗，即 `PillarsTable`、`ShenshaList`、`ShenshaNotes`、`VersionSummary`、`labels`、`explainLabels`、`shenshaNotesText`。`ExpertSettings.spec.ts` 沒有失敗，因為「含六厄」是新文字的一部分，要把預期值改成「含六厄、災煞」才會有 Red。

其他拋棄式腳本：重新匯出 28 份 fixture 並逐欄比對、518,400 種組合的比例、T370 例句在新舊程式的檢查結果，結論見上文。

**沒有執行或沒有確認**：

- E2E、其餘元件測試、`ruff`、`pyright`、`gen:api`。E2E 要改的地方（`flows.spec.ts:169`、`:329-360`、`:1085`，`content-scan.spec.ts`）只讀了程式碼。
- 《五行精紀》與《三命通會》的原文，沒有對任何來源核對。
- 003 的 21 張評估命盤改變多少，留給 T374。

## 6. 需要人工確認

1. **003 的提示詞版本會改變**（SPEC24-001）：接受並記錄，或併入 003 下一次付費評估。不影響本次結論。
2. **災煞說明的語氣**（OD-44）：文字列出「溺水、燒傷、被刀棍打傷、從高處摔落」。符合現行規則，但比其他項目具體，是否合適由負責人決定。
3. 專案沒有審查設定檔，建議建立 `docs/review-profile.md`。

## 7. 複審（2026-12-29）

審查者與首次相同，沒有參與修改。基準仍是 `7e6832b` 加未提交的文件。比對對象是首次審查時留下的文件副本；`shensha-notes-rules.json`、`openapi.json`、`python-interface.md`、`ui-easy-input.md` 與 checklist 從那時起沒有變。

**結論：PASS。** 沒有 P0～P2。下列 5 項 P3 不阻擋 T367，但 SPEC24-010～012 最好在寫測試前補上，SPEC24-013 要在負責人核准文字（OD-44）前決定。

### 7.1 原有九項

| 編號 | 結果 | 依據 |
|---|---|---|
| SPEC24-001 | 已修正 | `plan.md:903`、`research.md:1008` 改寫；T370 列入 `test_changes.py`；新增 OD-45。重算後確實是四個版本代碼改變，複查用的 `review-88bfd5b07bd6` 不變 |
| SPEC24-002 | 已修正 | T372 納入 `codes.ts` 與 `facts.json`。副本照這個範圍修改後，`test_labels.py` 30 項全部通過 |
| SPEC24-003 | 已修正 | 首次列出的檔案都寫進 T368～T370；追溯表加上 US2 #10、#11、#13；基準腳本寫進 T368、plan 與 R-48 |
| SPEC24-004 | 已修正 | `spec.md:1101` 句尾補上第二十四輪 |
| SPEC24-005 | 已修正 | T370 分成新行為與回歸，改為「年柱的神煞」，「天災」等只斷言沒有被當成神煞 |
| SPEC24-006 | 已修正 | T370 改為十一項；部分命盤由新的 `test_shensha_round24.py` 涵蓋 |
| SPEC24-007 | 已修正 | R-48 改為 14 張，並說明核心集那一張 |
| SPEC24-008 | 已修正 | 出處先說「只舉三個例子，本站用同一個算法排出十個天干」，再說「戊」有兩個答案 |
| SPEC24-009 | 已修正 | 五個小項都已處理；`requirements-map.ts` 列入 T369 |

### 7.2 agy 與 Codex 提出的修正

1. **頁面掃描的放行：同意修改，可以實作。**
   - 首次審查第 4 節說原本的放行「沒有太寬」，這個判斷不完整。當時只看了「災」的其他用法，沒有考慮「災煞臨門」這類敘述會一起放行。
   - 三個地方的名稱都是獨立的節點：四柱表 `PillarsTable.vue:541` 的 `<span>`、進階資料 `ShenshaList.vue:124` 的 `[data-shensha-name]`、神煞說明 `ShenshaNotes.vue:79` 的 `.note__name`。災煞不會有「（日上見）」字尾，也不會出現在「落在本柱」那一行。
   - 出處整段在同一個 `<dd>`（`ShenshaNotes.vue:87`），可以只換掉寫出篇名的那一句。
   - 用拋棄式腳本把新規則套在三處會顯示的文字上：全部沒有違規；「災煞臨門」「命中帶有災煞就容易出事」「天災」「火災煞」都被抓到。
   - 目前的測試用 `textContent()`、`innerText()`、`wrapper.text()` 取整塊文字，會把相鄰節點接在一起，要改成逐個文字節點讀取。任務還缺的細節見 SPEC24-010。
2. **部分命盤：條文和程式一致。** `_liue_rules`（`shensha.py:649-669`）只用設定允許而且不缺的基準柱，不會改用另一柱。副本以 US2 #15 的命盤執行：

| 缺柱 | 年日並取 | 只年 | 只日 |
|---|---|---|---|
| 年柱 | 只用日支組 | 不查 | 用日支組 |
| 日柱 | 時柱有災煞（年支組） | 時柱有災煞 | 不查 |
| 時柱 | 年柱有災煞（日支組） | 沒有災煞 | 年柱有災煞 |

   `basis_positions` 只列出不缺的柱，不會反映設定；缺的柱在 `undetermined_positions`，頁面由 `BasisNote` 寫「僅依已知的柱判定，未含年柱」。這和條文「由神煞區的部分判定說明表示」相符。
3. **說明文字：和原文相符。** 首次審查沒有核對原文，這次用維基文庫的電子文字核對（未比對影印本）：
   - 《三命通會》卷三〈論災煞〉、卷五〈天官貴人〉：五行對應的意外、剋身、重複出現、福神相助、官星印綬，以及天官的成立與破壞條件，都有原文。
   - 《五行精紀》卷十三、十七、廿八、卅四：歌訣、「名望高貴」「主兵刑之權，大貴人主建節」、喪事、疾病與行年口舌刑獄，都有原文。素材與 R-48 的引文也相符。
   - 兩項的文字都通過 `forbidden`、`required` 與 003 的 `find_redlines`。用詞見 SPEC24-013。
4. **T368～T372 的分類與次序：可以依序執行。** 指名的檔案都存在，只有標明新增的 `test_shensha_round24.py` 還沒有。少數項目分錯類，見 SPEC24-011。
5. **OD-45：內容正確**，要由負責人核准。

### 7.3 新問題

#### SPEC24-010 [P3] 恐慌用語的共用函式缺檔名，也沒寫既有測試何時改用它

- **證據等級**：程式碼確認
- **類型**：缺陷（任務不完整）
- **位置**：`tasks.md:3555`（T369）、T373
- **描述**：
  - 函式和它的測試都沒有檔名。Vitest 只收 `tests/component/**/*.spec.ts`（`vite.config.ts:41`），測試放在別處不會執行。
  - 四個既有的比對要改用這個函式：`labels.spec.ts:254`、`ShenshaList.spec.ts:239-252`、`ShenshaNotes.spec.ts:443`、`content-scan.spec.ts:111,128`。T369 說「這裡只寫函式的測試」，T373 只列函式，兩邊都沒說誰改這四處。若在 T369 就匯入還不存在的檔案，整個測試檔會載入失敗，看不出個別的 Red。
  - `backend/tests/contract/test_shensha_notes_redlines.py:283-291` 直接從 `content-scan.spec.ts` 讀 `const PANIC_WORDS = [...]`。把字詞清單搬進共用檔案，這個後端測試就會失敗，而且是在 T372 的後端檢查之後才發生。
- **改善方向**：寫明檔名，例如 `frontend/tests/panicWords.ts` 與 `tests/component/panicWords.spec.ts`。T369 先放一個不放行任何字的版本，並把四處改用它，這樣 Red 的原因才正確；T373 再加上放行規則。`PANIC_WORDS` 留在 `content-scan.spec.ts`，或同時修改後端測試讀取的檔案。

#### SPEC24-011 [P3] T368、T370 有三處回歸與新行為分錯

- **證據等級**：已重現
- **類型**：缺陷（任務描述）
- **位置**：`tasks.md:3551`、`tasks.md:3558`
- **描述**：
  - 「天官貴人另外六干的查表結果」列為回歸。現在的程式對十個天干都附 `TIANGUAN_COMMON_TABLE`，新規則是六干不附註記。既有的全表測試把位置和註記一起比對，所以十個天干都會是 Red。
  - 「災煞的不成立」與「核心集不輸出」列為回歸。若照第十九輪的寫法用 `ShenshaCode.ZAISHA`，實作前沒有這個成員，會以 `AttributeError` 失敗。
  - `test_prompt.py` 改為十一項列為新行為，但實作前就會通過，因為第十一項童子煞也不在意象清單裡。
  - 另外，US2 #15 的命盤缺年柱時，日支組的目標「子」正好在缺的年柱上，災煞查不到。用它測「年日並取缺年柱時以日柱查」會是空的檢查，要另選目標落在月柱或時柱的命盤。
- **改善方向**：六干只有「位置」算回歸，或整組改列新行為；災煞的兩項用字串 `zaisha` 比對，或改列新行為；`test_prompt.py` 移到回歸；六格各寫明預期有沒有命中。

#### SPEC24-012 [P3] T369「天官貴人改寫後的重點」會和規則檔的比對衝突

- **證據等級**：程式碼確認
- **類型**：風險
- **位置**：`tasks.md:3553`；`test_shensha_notes_redlines.py` 的 `test_the_required_sentences_cover_the_fields_named_by_the_spec`
- **描述**：這項測試要求 `REQUIRED_POINTS` 和 `shensha-notes-rules.json` 的 `required` 完全相同。規則檔沒有天官貴人，FR-092 也沒有點名它。直接把重點加進 `REQUIRED_POINTS`，實作後仍會失敗。
- **改善方向**：寫成獨立的測試；或在規則檔的 `required` 補一筆，並同步 ui-content §11 的清單。

#### SPEC24-013 [P3] 兩處文字一般讀者不容易懂

- **證據等級**：程式碼確認
- **類型**：建議（文字；OD-44）
- **位置**：`shensha-notes.json` 的 `tianguan_guiren.good`、`.caution`，`zaisha.caution`
- **對應規範**：FR-092（成立條件要用白話寫）
- **描述**：
  - 「反過來傷到納音」出現兩次。內容忠於原文，但沒有解釋納音是什麼，一般讀者看不懂這個條件。
  - 「屬水、火的是溺水和燒傷」沒有主詞，下一句才出現「它的五行」。
- **改善方向**：前者例如「也沒有反過來傷到納音（每一柱另外配的一種五行）時」；後者例如「它的五行屬水、火時，是溺水和燒傷；屬金、木時，是刀傷和棍傷；屬土時，是從高處摔落」。改字後版本 4 的雜湊要重算；目前內容的雜湊是 `e261714adafed779c95095d3d3a92002bc3973e33c6a2f3070860c4f58a52d7b`。

#### SPEC24-014 [P3] 兩處小地方

- **證據等級**：程式碼確認
- **類型**：建議
- **位置與改善方向**：
  1. `checklists/requirements.md:154` 的修改清單沒有列出這次改寫的 SC-029。補上即可。
  2. T370 要寫死的兩個提示詞版本代碼取決於名稱對照表的次序，也會因 003 先合併的修改而變。目前的程式把 `zaisha` 放在 `liue` 之後時，是 `5-7e202bc2` 與 `report-3-6ceecae5`。plan 風險列寫了合併後要重新產生型別與 fixture，可以一併寫上「重算這兩個代碼」。

### 7.4 執行紀錄

| 檢查 | 結果 |
|---|---|
| 逐行比對首次審查時與現在的文件 | 完成；FR／SC／情境重算為 93／35／132 |
| 專案內：`contract/test_shensha_notes_redlines.py`、`unit/bazi/test_codes.py` | 133 passed、4 failed；72 passed、2 failed。和首次相同，都是合約先改造成的 |
| 專案內：短腳本列出十個天干目前的天官貴人註記；計算說明文字的雜湊與 `find_redlines` | 見 SPEC24-011、013 |
| 副本：`unit/explain/test_labels.py`（`codes.ts`、`facts.json` 已改） | 30 passed |
| 副本：部分命盤，三種基準 × 完整與缺一柱 | 見 7.2 第 2 點 |
| 副本：提示詞版本代碼 | 四個改變，複查的不變 |
| 拋棄式腳本：新的放行規則 | 見 7.2 第 1 點 |
| T368～T373 指名的檔案是否存在 | 只缺標明新增的一個 |
| 讀取維基文庫的《五行精紀》，以及暫存區已有的《三命通會》電子文字 | 見 7.2 第 3 點 |

這次沒有連結或寫入專案的 `node_modules`，沒有執行 Vitest、E2E 或付費的 AI，也沒有修改這份報告以外的檔案。放行規則能否實作，是讀元件程式碼並用腳本模擬得出的，沒有在真的頁面上驗證。
