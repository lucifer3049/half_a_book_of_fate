# code 審查報告：002-bazi-chart

## 1. 審查資訊

| 項目 | 內容 |
|---|---|
| 角色 | code（T184） |
| 審查 agent | Claude Code（claude-opus-5-6），獨立子代理，未參與撰寫受審程式碼 |
| skill 版本 | sdd-review 1.0.0 |
| 專案設定檔 | 無，暫用設定：文件在 `specs/002-bazi-chart/`；依據為憲法 v2.0.1、`AGENTS.md`、八字素材 2.4.6；測試指令取自 `quickstart.md` 與審查任務的限制；報告放 `specs/002-bazi-chart/reviews/` |
| 日期 | 2026-12-23 |
| Feature | `specs/002-bazi-chart` |
| Commit | `fdd62af2c939fcb9aff8a41df7217b4ec79fccbf`（分支 `002-phase10-polish`）；未提交變更：有（`tasks.md` 修改；`verification-report.md`、`reviews/20261221-code-codex.md`、`.claude/worktrees/` 未追蹤）。程式碼與測試沒有未提交變更 |
| 比較基準 | `fdf3bbd2aa934f0865db46a4b03088e98a74a5f8`（與 `origin/main` 的 merge-base） |
| 涵蓋 task | T001～T180 的實作結果；002 的變更全在此分支，尚未有任何部分進入 `main` |
| 不在範圍 | T181～T183 的紀錄不作為證據；T185～T187。未執行與未讀的項目見 §5 |
| 上一輪報告 | 無。另一位審查者未提交的報告依指示沒有開啟 |

## 2. 審查摘要

審查了 002 的後端領域層、應用層、HTTP 層、曆法層擴充、前端頁面、容器與 CI，並重跑部分測試與靜態檢查。命盤計算、部分命盤、錯誤處理、隱私與 SC-010 都沒有發現缺陷；1,200 筆合成隨機請求沒有任何 500。

主要問題有兩個，都不阻擋合併，但需要追蹤：

- 出生當日有時鐘調整時，候選命盤頁的節氣交接時刻可能與當地鐘錶差一小時，使用者可能因此選錯命盤（CODE-001）。
- 前端依賴沒有每週漏洞掃描（CODE-002）。

**結論：PASS WITH WARNINGS**

| P0 | P1 | P2 | P3 | 待確認 |
|---|---|---|---|---|
| 0 | 0 | 2 | 2 | 1（即 P3 的 CODE-004） |

**未完成項目對結論的影響**：

- **T182（NVDA）**：SC-017 要求人工確認，現在沒有證據，因此 SC-017 判「無法判斷」。它不改變程式碼審查的結論，但完成前 002 不算達成全部成功標準，不應合併。若檢查發現標籤、錯誤宣告或表格標頭唸錯，應另列問題，嚴重度可能到 P1。
- **T181（exhaustive）**：我沒有執行，也沒有採信紀錄。若數字不符，屬從格規則錯誤，結論要改為 FAIL。
- **T183（驗收報告）**：審查期間工作目錄出現了未提交的版本，我只查看其中幾行狀態，沒有審查內容。

## 3. 問題清單

### CODE-001 [P2] 當日有時鐘調整時，候選命盤的交接時刻與當地鐘錶差一小時

- **證據等級**：已重現（後端以真實 service 執行；前端以實際的 `instantAtOffset` 執行，沒有開瀏覽器）
- **類型**：缺陷
- **位置**：`frontend/src/components/bazi/CandidateCharts.vue:42-45`；同因：`frontend/src/components/bazi/BirthSummary.vue` 的 `gregorianWindow`、`frontend/src/labels/datetime.ts` 的 `instantAtOffset`；規則來源：`specs/002-bazi-chart/contracts/ui-partial-candidates.md` §4.6、§5
- **對應規範**：US5 情境 2、FR-058、FR-061；`ui-partial-candidates.md` §4.6「同一瞬間的出生地記法」
- **描述**：頁面用 `calendar.moment.utc_offset` 換算交接時刻。001 `data-model.md` §2.3 寫明，等級 B、C、D 的這個值只代表窗口起點的偏移。當天稍後改變偏移時，換算結果就不是當地鐘錶時刻。實作符合 §4.6 的公式，但公式在這種日子達不到同一節所寫的目的。
- **發生條件**：時辰不詳，且同一天既有「節」交接又有偏移變更，交接在變更之後。重現輸入（合成）：1993-04-04、`America/New_York`、時辰不詳。
- **實際影響**：頁面顯示「1993-04-04 13:37（UTC-05:00）」，當地鐘錶其實是 14:37（UTC-04:00）。若使用者記得約 14:00 出生，會以為在交接之後而看丙辰月那張；正確的是交接前的乙卯月。畫面有標偏移，但一般使用者不易察覺。命盤資料本身正確。
- **證據**：
  - 後端候選的 `transition.instant_utc` 為 18:37Z，`moment.utc_offset` 為 `-05:00`；`instantAtOffset('1993-04-04T18:37:00Z','-05:00')` 得 `1993-04-04 13:37`。
  - 同日等級 A：14:00 與 14:36 的月柱序號為 51（乙卯），14:37 起為 52（丙辰）。
  - 掃描 9 個時區、1920～2100 年，共 68 個這樣的交接日。
  - 出生資料摘要的時段同樣受影響：紐約 2024-03-10 顯示「00:00 ～ 23:00」，2024-11-03 顯示「00:00 ～ 次日 01:00」，實際都是整個民用日。
  - 現有元件測試只換不同的固定偏移，沒有「當天改變偏移」的案例。
- **改善方向**：由後端提供交接時刻（以及窗口終點）當下的偏移或當地時刻，前端照顯示；前端不自行查時區。這會改動契約，須由負責人裁決。若這次不改，至少在偏移可能於當日改變時加註說明，並把限制寫入 spec。先寫 1993-04-04 的失敗測試。

### CODE-002 [P2] 前端依賴沒有每週漏洞掃描

- **證據等級**：程式碼確認
- **類型**：風險
- **位置**：`.github/workflows/frontend-ci.yml:16-34`（沒有 `schedule`）；`.github/workflows/backend-ci.yml` 的 `deps` job 只掃 `uv.lock`
- **對應規範**：憲法原則 VII（高危漏洞限期修補）；001 `plan.md:200` 規定依賴掃描另以每週排程執行；002 `plan.md:133` 沿用 001 的修補時限
- **描述**：兩處 `pnpm audit` 只在 PR、推送 `main` 與 `v*` 標籤時執行，而且 PR 與推送 `main` 還受 `paths` 限制。
- **發生條件**：合併後一段時間沒有前端變更，期間公布了 `vue`、`vue-router` 等執行期依賴的高危漏洞。
- **實際影響**：沒有自動機制發現漏洞，7 日與 30 日的修補時限可能在無人知情下超過。
- **證據**：`.github/` 只有三個 workflow；`codeql.yml` 有每週排程，但它是靜態分析，不查依賴公告；沒有 Dependabot 設定。
- **改善方向**：加入每週排程，只跑兩處 `pnpm audit`，並在 `test_frontend_ci_workflow.py` 補斷言。前端映像是否也要每週掃描，見 §6。

### CODE-003 [P3] 曆法錯誤轉換在兩個 router 各寫一份

- **證據等級**：程式碼確認
- **類型**：建議
- **位置**：`backend/src/hbof/bazi/api/router.py:48-89`；`backend/src/hbof/calendar/api/router.py:79-92`
- **對應規範**：FR-004（錯誤原樣透傳）；憲法「開發流程與品質關卡」第 5 點（`SHOULD NOT` 遺留重複邏輯）
- **描述**：兩邊各自把 `CalendarError` 的細節轉成 `ErrorDetails`，寫法不同、結果相同。
- **發生條件**：日後 001 的錯誤細節新增欄位，只改了其中一份。
- **實際影響**：目前沒有。日後八字端點可能少回欄位。
- **證據**：兩段原始碼比對；現有契約測試通過，目前行為一致。
- **改善方向**：抽成一個共用函式。八字 API 目前只獲准匯入 `hbof.calendar.api.schemas`，放置位置須符合這個邊界。

### CODE-004 [P3] E2E 可能因速率限制而偶發失敗

- **證據等級**：待確認
- **類型**：風險
- **位置**：`frontend/playwright.config.ts:33-46`
- **對應規範**：憲法「開發流程與品質關卡」第 4 點（E2E 是發版關卡）
- **描述**：E2E 的後端使用預設限流（突發 20 次、每分鐘 60 次），所有測試共用一個來源，且 `retries: 0`。
- **發生條件**：CI 機器夠快，排盤請求的送出速度超過令牌補充。
- **實際影響**：測試隨機收到 429 而失敗，擋住合併或發布，與產品行為無關。
- **證據**：設定檔沒有設定 `HBOF_RATE_LIMIT_*`；`tasks.md:2062` 記錄 US7 之前一輪已有 42 次排盤，之後又增加切換設定的案例。紀錄中沒有遇到 429，我也沒有執行 E2E。
- **改善方向**：在 E2E 的 `env` 調高兩個限流變數。限流行為已有整合測試，不受影響。

## 4. 審查結果

### 4.1 功能符合性

「我執行」指本次重跑通過；「只讀」指讀過測試程式碼但沒有執行。

| AC | 實作 | 測試 | 狀態 |
|---|---|---|---|
| US1 #1～#5 四柱與衍生欄位 | `bazi/domain/pillars.py`、`tables/` | `test_pillars.py`、`test_bazi_material_cases.py`、`test_bazi_vs_shouxing.py`（我執行） | 完成 |
| US2 #1～#14 結構、關係、神煞 | `structure.py`、`relations.py`、`shensha.py` | `tests/unit/bazi/`（我執行） | 完成 |
| US3 #1～#17 大運與流年 | `dayun.py`、`liunian.py` | `tests/unit/bazi/`（我執行）；`test_bazi_dayun_reference.py` 未執行 | 完成 |
| US4 #1～#11 頁面 | `frontend/src/` | 元件測試（我執行）；E2E 只讀 | 完成；NVDA 部分無法判斷 |
| US5 #1、#3～#9 部分命盤 | `undetermined.py`、`chart.py`、`PartialNotice.vue`、`Undetermined.vue` | 後端與元件測試（我執行）；E2E 只讀 | 完成 |
| US5 #2 候選命盤 | `chart.py`、`CandidateCharts.vue` | 同上 | 部分：交接時刻在當日有時鐘調整時顯示不正確（CODE-001） |
| US6 #1～#19 格局、從格、化氣 | `geju.py`、`cong_huaqi.py` | `tests/unit/bazi/`（我執行）；exhaustive 未執行 | 完成 |
| US7 #1～#12 流派設定 | `settings.py`、`AdvancedSettings.vue`、`stores/chart.ts` | 後端與元件測試（我執行）；E2E 只讀 | 完成 |

成功標準中無法判斷的項目：SC-011（未執行效能測試）、SC-016、SC-018～SC-020（主要靠 E2E，未執行）、SC-017（E2E 未執行，NVDA 未做）。

### 4.2 Backend 審查

- **規則**：查表、神煞、從格與化氣閘門、起運折算、流年分段逐一與 `data-model.md` 比對，沒有發現不符。
- **部分命盤**：隨機測試中所有 `undetermined_fields` 路徑都指得到欄位，流年各段首尾相接。
- **分層**：領域層不依賴 FastAPI；曆法只經公開介面取得；邊界測試通過。
- **品質**：八字模組沒有 `# noqa`、`# type: ignore` 或寬鬆的例外攔截。

### 4.3 Frontend 審查

- **只顯示不計算**：元件只做代碼對照與排版，符合 FR-055。
- **狀態**：`chart` store 以序號與 `AbortController` 只採用最後一次結果；改出生資料時隱藏舊命盤，只改設定時標「依舊設定」。
- **安全寫法**：沒有 `v-html`、`any`、`@ts-` 註解、`eslint-disable`、計時器或主控台輸出。
- **時間顯示**：見 CODE-001。

### 4.4 API 整合審查

- 前端型別由契約產生；後端產生的 OpenAPI 與契約的比對測試通過。我沒有重新產生 `schema.gen.ts`。
- 17 個錯誤碼都有中文說明；網路失敗、無法解析與未知代碼顯示通用說明。
- HTTP 與 service 結果逐位元組相同的測試通過。

### 4.5 測試結果

- 本次執行：後端 4,190 個通過，前端元件 654 個通過，靜態檢查全部通過。
- 沒有 `.only`、`xfail` 或新增的 `skip`。後端唯一的 `skipif` 是 001 既有的平台條件。
- 001 既有契約測試由整份比對改為依模組比對，是 U-04 核准的擴充；共用錯誤結構仍逐欄比對，沒有放寬。
- `flows.spec.ts:661` 用固定等待 1 秒確認舊請求不會覆蓋結果。這是「不應發生」的檢查，可以接受。
- SC-003 的預期值取自獨立來源 `lunar_python`，不是由受測系統產生。

### 4.6 安全性與效能風險

**SC-010 審查：通過。** 沒有發現日主旺衰、用神喜忌、吉凶斷語或 LLM 的計算路徑、開關或依賴。

- **搜尋範圍**：`backend/src`、`frontend/src`、兩份依賴清單、`compose.yaml` 與 `.github`。命中的只有禁止性註解與 `RootStrength`。
- **`RootStrength`**：表示單一藏干是強根或弱根，不是日主強弱；頁面沒有加總或評語。
- **從格的 F、E 與占比**：是素材規定的閘門證據，頁面標「閘門證據值」並列出數字，沒有等級或結論，符合 FR-046 與 FR-027。
- **依賴**：後端執行期只有 `fastapi`、`uvicorn`、`pydantic`、`skyfield`、`tzdata`；前端沒有 LLM 或分析套件。
- **自動防護**：`test_contract_bazi_content.py` 掃描回應與原始碼，本次執行通過。

其他：

- **隱私**：出生資料只放在請求本文；日誌採白名單；錯誤不回顯輸入。
- **HTTP**：限流分桶、4 KiB 上限、來源限制與代理標頭處理的測試通過。
- **容器**：兩個服務都以非 root、唯讀檔案系統執行，只綁本機；nginx 覆寫轉送標頭，安全標頭涵蓋錯誤回應。只讀設定，沒有建置映像。
- **發布關卡**：`v*` 標籤會執行 E2E 與兩個映像的掃描，符合憲法。
- **效能**：沒有自行量測。

## 5. 執行紀錄

後端指令在 `backend/` 執行，設定 `UV_OFFLINE=1`；前端指令在 `frontend/` 執行。

| 指令 | 結束代碼 | 結果摘要 |
|---|---|---|
| `uv run --no-sync pytest -q -p no:cacheprovider tests/unit/bazi` 加 4 個容器與 CI 測試檔 | 未取得（輸出經 `tail`） | 2,772 passed |
| 同上，`tests/contract tests/integration tests/unit/shared`、架構邊界、Dockerfile 與 4 個八字參考測試檔 | 0 | 1,418 passed（422.74 秒） |
| `uv run --no-sync ruff check --no-cache .` | 0 | 通過 |
| `uv run --no-sync ruff format --no-cache --check .` | 0 | 244 個檔案格式正確 |
| `uv run --no-sync pyright` | 0 | 0 錯誤 |
| `corepack pnpm exec vitest run` | 0 | 30 檔、654 passed |
| `corepack pnpm exec vue-tsc --noEmit` | 0 | 通過 |
| `corepack pnpm exec eslint --flag unstable_native_nodejs_ts_config --max-warnings 0 .` | 0 | 通過 |
| `corepack pnpm exec prettier --check .` | 0 | 通過 |
| 暫存腳本：1,200 筆合成隨機請求（17 個時區、等級 A～D、兩種曆法、多種設定） | 0 | 1,016 筆 200；184 筆 422；500 為 0；路徑與分段檢查 0 異常 |
| 暫存腳本：時鐘調整日的窗口與候選命盤 | 0 | 重現 CODE-001 |
| `gh run list`、`gh api …/branches/main/protection` | 0；404 | 最近 12 次執行沒有 `frontend-ci`；`main` 沒有分支保護 |

**沒有檢查**：

- **沒有執行**：`-m exhaustive`、`-m perf`、Playwright E2E、`vite build`、`pnpm audit`、映像建置與 Trivy、`tests/unit/calendar`、其餘參考測試。
- **沒有完整閱讀**：`bazi/api/schemas.py`、`domain/models.py`、`domain/codes.py`（以契約測試與型別檢查代替）、`data-model.md` §1.18～§1.19、§2.13、§2.26 的部分內容、spec 的歷次澄清紀錄、`research.md` 與素材全文、CSS、時區名稱的逐筆正確性。
- **沒有驗證**：Red 紀錄的真實性（屬 T185）、Chromium 以外的瀏覽器、實體手機。

## 6. 需要人工確認

1. **CODE-001 的處理方式**：要在合併前修正，還是列為已知限制並排入後續。修正需要改契約。
2. **CODE-002**：是否加入每週前端依賴掃描，以及前端映像是否一併掃描。後端映像不列入每週排程是既有決定。
3. **CODE-004（待確認）**：開 PR 後看 `frontend-ci` 是否出現 429。它是 P3，確認後也不改變結論。
4. **T182**：需由專案負責人以 NVDA 操作，合併前完成。
5. **`frontend-ci` 首次執行**：它還沒有在 GitHub 跑過。憲法的 PR 關卡要等它與其他 workflow 全部通過才算滿足。
6. **`main` 分支保護**：目前沒有啟用，「通過 CI 且經審查才能合併」只靠人工遵守。這是 001 就有的狀況，建議評估啟用。
7. **專案審查設定檔**：建議建立 `docs/review-profile.md`，固定文件位置、可執行指令與禁止事項。
