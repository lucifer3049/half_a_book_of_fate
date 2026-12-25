# code 複審報告：002-bazi-chart 第十九輪（CODE-001～CODE-005 修正後）

## 1. 審查資訊

| 項目 | 內容 |
|---|---|
| 角色 | code（複審） |
| 審查 agent | Claude Code（claude-opus-5-6），未參與撰寫；同一 agent 做了首輪審查，也執行 qa 角色 |
| skill 版本 | sdd-review 1.0.0 |
| 專案設定檔 | 無，暫用設定同首輪報告 |
| 日期 | 2026-12-25 |
| Feature | `specs/002-bazi-chart` |
| Commit | `fe1534af8c0def36aa5f14494c9c805ba6709f1f`；未提交變更：無 |
| 比較基準 | 修正差異 `73b3441..fe1534a`；整體基準 `9915afea887ac42bc49ac1279dce7bd6eac3c844`（origin/main） |
| 涵蓋 task | T305～T307 |
| 不在範圍 | 同首輪；`73b3441` 以前的內容不重審 |
| 上一輪報告 | `20261225-round19-code-review.md` |

## 2. 審查摘要

五項問題都已修正，修正方式與 FR-086、FR-088、`contracts/ui-content.md` §8、§9 一致，沒有弱化測試。後端產品程式沒有變動。只有一項新的 P3：需求總數沒有隨 FR-088 更新。

**結論：PASS**

| P0 | P1 | P2 | P3 | 待確認 |
|---|---|---|---|---|
| 0 | 0 | 0 | 1 | 0 |

### 上一輪問題的狀態

| ID | 狀態 | 位置與依據 |
|---|---|---|
| CODE-001 [P2] | 已修正 | `shenshaSelfSeat.ts` 改為只比對代碼與柱位，不看 `is_self_seat`；FR-086、§8 先改。1990-05-17 10:30 實測不再出現「不算命中」 |
| CODE-002 [P2] | 已修正 | `GejuPanel.vue` 的說明與「取格藏干」欄位共用同一個條件；1996-06-18 時辰不詳實測沒有那一句 |
| CODE-003 [P2] | 已修正 | FR-088、FR-074、US10 #10、`ui-content.md` §1、§9、OD-29、T306；全部文字與畫面由 `ChartView.spec.ts` 逐字核對 |
| CODE-004 [P3] | 已修正 | `PillarsTable.vue`「神煞」詞條、§8；兩處文字相同 |
| CODE-005 [P3] | 已修正 | `verification-report.md:334`、`test_contract_bazi_settings.py:37`、`test_bazi_vs_shouxing.py:457` |

OD-28、OD-29 的核准依 plan 記錄（2026-12-25，原文「按照建議」）；我沒有另外向專案負責人查證。

## 3. 問題清單

### CODE-006 [P3] 新增 FR-088 後，需求總數與驗證數字沒有更新

- **證據等級**：程式碼確認
- **類型**：建議
- **位置與描述**：
  - `plan.md` 第十九輪摘要的「需求總數：87 項 FR」與 `checklists/requirements.md:135` 的「共 87 項 FR」；`spec.md` 現有 88 項。checklist 的修改清單也沒有 FR-086 的補充、FR-088 與 US10 #10。
  - `verification-report.md` §15 仍是 `73b3441` 的結果（元件測試 1,346 項）；現在是 1,349 項。
- **對應規範**：憲法原則 I（可追溯）
- **發生條件／實際影響**：只影響查閱。
- **改善方向**：T302 收尾時一併更新，並在 §15 註明對應的 commit。

## 4. 審查內容

### 4.1 修正差異

- `uncountedSelfSeatFlags` 放寬後，只會少列「該柱已列出同名神煞」的旗標。命中在別柱時旗標照列，有測試；§18.1 的華蓋（日柱）、將星（年柱）仍列出。
- 設定頁提示「神煞落在本柱；不算時會另外標示」在年日支相同時不會另外標示。這是 OD-28 的結果，不列為問題。
- `GejuPanel.vue` 改為 `computed`，欄位文字不變。
- §9 的文字以暫存腳本對照 `ChartView.spec.ts` 的常數，沒有差異（五行分佈的倍率在合約是變數，測試為 1.5）。

### 4.2 測試修改

- 移除的案例「a hit that is not self-seated」與 OD-28 相反，改由甲子 己巳 丙子 己丑的新測試驗證新行為，已記在 tasks。其餘既有斷言只改了核准的文字。
- 新測試涵蓋：四柱表與神煞清單的 CODE-001；有藏干（預設、透出）與沒有藏干（月刃、雜氣）的格局說明；全部名詞說明；首次顯示只看得到「四柱名詞說明」標題。
- Red 紀錄只讀了 tasks，沒有重現。

## 5. 執行紀錄

| 指令 | 結束代碼 | 結果摘要 |
|---|---|---|
| `vitest run` | 0 | 1,349 passed |
| `typecheck`、`lint` | 0、0 | 沒有錯誤 |
| `prettier --check src tests` | 未單獨記錄 | 全部符合 |
| `vite build --outDir <暫存>` | 0 | 內容與 `frontend/dist` 相同 |
| Playwright（`tmp/reading.config.ts`，2 個 worker） | 0 | 144 passed（3.1 分鐘） |
| `pytest` 兩個有修改的測試檔 | 未單獨記錄 | 71 passed |
| `ruff check`、`ruff format --check` | 未單獨記錄 | 通過；269 files already formatted |

後端全套測試、perf 與 pyright 沒有重跑：`73b3441..fe1534a` 沒有修改 `backend/src`，測試檔只改一行註解與一行 docstring。首輪在 `73b3441` 的結果為 7,830 passed、1 skipped。

## 6. 需要人工確認

1. T304：核准合併。
2. T302 尚未勾選；收尾時可一併處理 CODE-006。
