# Implementation Plan: 八字命盤（BaZi Chart）

**Branch**: `002-bazi-spec`（規格目錄 `specs/002-bazi-chart/`） | **Date**: 2026-12-19 | **Spec**: [spec.md](./spec.md)

**Plan**: `v1.1.0`（2026-12-19 修正版） | **基準 commit**: `67f4b7d4d542175d058d4d9c7ac52c1cfe0e9a4a`（核准時的 HEAD，修正版以文件版本識別）

**Input**: [spec.md](./spec.md)（Draft，第十五輪裁決後，八字素材 `2.4.6`；第十三輪 U-01～U-08 與第十四輪設計定案審查 SPEC-001～009 的修正已同步至 research、data-model、contracts 與 tasks）

> **第十六輪修訂（plan v1.2.0，2026-12-24）**　v1.1.0 的內容已實作並合併（PR #5）。本輪的設計集中在文末「第十六輪增補」，與前文不同時以該節為準。**獨立設計審查通過（PASS WITH WARNINGS），專案負責人 2026-12-24 核准。**

> **第十七輪修訂（plan v1.3.0，2026-12-25）**　只改表單的輸入與呈現，內容在文末「第十七輪增補」。**獨立設計審查已通過，專案負責人 2026-12-25 核准（T231，OD-13～OD-15）；已實作並合併（PR #8）。**

> **第十八輪修訂（plan v1.4.0，2026-12-25）**　補上摘要卡、生肖、星座、旺相休囚死、自坐、司令、小運與十個流年，內容在文末「第十八輪增補」。**獨立設計審查已通過，專案負責人 2026-12-25 核准。**

> **第十九輪修訂（plan v1.5.0，2026-12-25）**　四柱表補柱空亡、神煞補十項、神煞集合預設改為擴充集、名稱改字，內容在文末「第十九輪增補」。**獨立設計審查已通過，專案負責人 2026-12-25 核准；已實作並合併（PR #10）。**

> **第二十輪修訂（plan v1.6.0，2026-12-25）**　修正藏而不透、幾點幾分移到出生時間、列出大運事件，並補四柱表、五行、十神、閘門與關係的標示，內容在文末「第二十輪增補」，與前文不同時以該節為準。**獨立設計審查已通過，專案負責人 2026-12-25 核准；已實作並合併（PR #12）。**

> **第二十一輪修訂（plan v1.7.0，2026-12-26）**　只改頁面呈現三處：收合時顯示已填的時刻、並列的四柱表逐列同高、放大文字時不切字。內容在文末「第二十一輪增補」。**設計與實作都已通過獨立審查，專案負責人 2026-12-27 核准做法與合併（PR #14）。**

> **第二十二輪修訂（plan v1.8.0，2026-12-28）**　血刃的預設由月支通行版改為年支版，內容在文末「第二十二輪增補」。**專案負責人 2026-12-28 要求改、2026-12-29 核准合併；設計與實作都已通過獨立審查；已合併（PR #16）。**

> **第二十三輪修訂（plan v1.9.0，2026-12-28）**　四柱表的神煞列下方加上神煞說明，點開才顯示，內容在文末「第二十三輪增補」。**專案負責人 2026-12-28 同意做法；設計審查首輪未通過，修正後複審通過；實作完成並通過獨立審查（T363）；畫面、內容與合併 2026-12-29 核准（OD-38、T365）；已合併（PR #16）。**

> **第二十四輪修訂（plan v1.10.0，2026-12-29）**　天官貴人的四個天干改依古籍，新增災煞與它的說明，內容在文末「第二十四輪增補」。**查法由專案負責人 2026-12-27 同意；設計已通過獨立審查，2026-12-29 核准；已實作並通過獨立審查，2026-12-30 核准合併。**

> **第二十五輪修訂（plan v1.11.0，2026-12-30）**　大運、流年移出四柱表，在下方自成一塊；頁面不再寫「擴充」。內容在文末「第二十五輪增補」。**畫面由專案負責人 2026-12-30 看過截圖後核准；設計審查 PASS WITH WARNINGS，修正後沒有再送審；實作審查 PASS。專案負責人 2026-12-30 核准合併（「可以 審查完沒問題就推送合併」）；偏離與三句文字（OD-48）的告知經過見 tasks T381；和第二十四輪一起合併。**

> **第二十六輪修訂（plan v1.12.0，2027-01-01）**　命盤頁新增收合區塊「日主有哪些支撐」，只列四項事實。內容在文末「第二十六輪增補」。**四項內容由專案負責人 2026-12-27 同意；設計審查 PASS WITH WARNINGS，已修正；專案負責人於 2027-01-01 核准 OD-49～OD-51（T383）。** `checklists/requirements.md` 的第二十六輪備註記錄設計審查當時的狀態，早於 T383。2027-01-01 專案負責人已核准在 GitHub CI 全部通過後合併至 `main`（T390）。

**Phase 1 產出**: [research.md](./research.md)、[data-model.md](./data-model.md)、[contracts/openapi.json](./contracts/openapi.json)、[contracts/python-interface.md](./contracts/python-interface.md)、[quickstart.md](./quickstart.md)

> **決策關卡**　專案負責人於 2026-12-19 在對話中明確核准本版 OD-01～05、08。OD-06、07 不阻擋 tasks。核准條件列入下方驗收表，後續 tasks 必須追蹤。spec、plan、tasks 齊備後仍須獨立審查，設計核准不等同實作通過。

## Summary

在已合併的曆法基礎層（001，`hbof.calendar`）之上，新增後端八字模組與第一個前端頁面：

- **後端 `hbof.bazi`**：確定性、規則式、無狀態的八字排盤。四柱與每柱衍生欄位、通根、十神計數、五行分佈、干支關係與伏吟、神煞核心集與擴充集、月令格局名稱與雜氣候選、從格與化氣候選判定（含印比合化驗證）、10 步大運與童限、流年分段與事件、部分命盤與候選命盤、13 項流派設定、規則版本與證據。不計算旺衰、用神、喜忌，不產生解讀文字，不使用 LLM。
- **公開端點**：`POST /api/v1/bazi/chart`，呼叫同一份 `BaziService`；沿用 001 的限流、CORS、Origin guard、請求大小上限、白名單日誌與錯誤格式，新增 4 個 `BAZI_*` 錯誤碼。
- **前端 `frontend/`**：專案第一個前端。Vue 3＋TypeScript＋Pinia＋Vite，水墨長卷樣式移植自 `preview/`。八字命盤頁只呈現後端結果、不計算盤面；含表單、完整、部分與候選命盤、大運 8／10 切換、流年檢視、錯誤顯示、無障礙（WCAG 2.2 AA）、360 px 響應式、前端隱私保護。

**技術方向**（決策與理由見 research.md）：

- 八字規則以純函式與不可變常數表實作，數值以整數單位精確計算（R-03、R-04）。
- 曆法事實全部取自 001；001 缺少的三項能力（干支工具、任一時刻的節區間、窗口實際分鐘集合）以 001 介面擴充提供，不改變 001 任何既有結果（R-02，OD-01）。
- 等級 B、C、D 的起運與交運逐分鐘列舉取上下界，流年依界限分段並保留未定歸屬（R-07、R-09）。
- OD-02～05、08 的驗收條件涵蓋型別工具隔離、水墨樣式、同源部署、交運鐘面時間與限流。

## Technical Context

**Language/Version**: 後端 Python 3.14（沿用 001，uv 管理）；前端 TypeScript 6.0.3、Node.js 24.18.1 LTS（research R-15）

**Primary Dependencies**:

- 後端：沿用 001 已核准依賴（FastAPI 0.168.0、Starlette 1.10.0、Uvicorn 0.57.0、Pydantic 2.14.4、skyfield 1.55、tzdata 2026.6）。**不新增後端執行期依賴**。fixture 工具沿用已核准的 `lunar_python==1.5.0`（001 OD-06）。
- 前端（**OD-02 已核准**）：vue 3.5.48、pinia 4.1.1、vue-router 5.7.6、vite 8.4.4、@vitejs/plugin-vue 6.1.2、typescript 6.0.3、vue-tsc 3.4.3、vitest 5.1.2、@vue/test-utils 2.6.0、jsdom 31.3.0、@playwright/test 1.66.1、@axe-core/playwright 4.14.1、eslint 10.17.0、typescript-eslint 8.76.0、eslint-plugin-vue 10.13.0、prettier 3.10.3、@fontsource/iansui 5.3.2、@fontsource/noto-serif-tc 5.3.2；pnpm 12.30.1。 另於 `frontend/tools/openapi/` 獨立鎖定 openapi-typescript 7.13.0 和 TypeScript 5.9.3。

**Storage**: 無狀態，不持久化任何輸入或結果（FR-051）。不使用 PostgreSQL。前端只在頁面記憶體保存表單與命盤，不使用任何瀏覽器儲存（FR-069）。

**Testing**: 後端 pytest 9.2.0，分 unit、reference（獨立來源與素材 fixture）、contract（openapi）、integration（HTTP↔service、安全、日誌遮蔽、確定性）、perf、exhaustive（518,400 盤回歸，排程執行）。前端 Vitest＋Vue Test Utils＋jsdom（元件）、Playwright＋@axe-core/playwright（E2E、無障礙、隱私、響應式）。測試期封鎖網路（後端沿用 001 `test_network_isolation.py`）。

**Target Platform**: 後端 Linux 容器（沿用 001 Dockerfile，非 root），部署於 TLS 終止的反向代理之後；前端為靜態檔，`nginxinc/nginx-unprivileged` 容器（OD-04）；支援現代瀏覽器（E2E 以 Chromium 驗證），開發機 Windows＋PowerShell。

**Project Type**: 全端 Web 應用（後端模組化單體新增第二個模組＋第一個前端）

**Performance Goals**: 單筆排盤（含 10 步大運與完整流年）在冷、熱快取下各連續 1,000 筆合成請求 p95 < 1 秒（SC-011；research R-19）。

**Constraints**:

- 確定性：同輸入、同設定、同八字與曆法規則版本 ⇒ 序列化結果逐位元組相同；不讀系統時鐘、不含請求識別碼（FR-043、SC-006）。
- 曆法事實只取自 001，不另寫曆法邏輯（FR-002、FR-033）。
- 數值門檻以精確值比較，不加容差（FR-027；research R-03）。
- 不計算旺衰、用神、喜忌、成敗清濁；不輸出吉凶或解讀文字（FR-045–FR-049）。
- 日誌、錯誤與前端儲存不得含出生時刻、經度或性別（FR-051、FR-069）。
- 公開端點限流、CORS 允許清單、TLS（FR-054）。
- WCAG 2.2 AA、360 px 無整頁水平捲動（FR-067、FR-068）。

**Scale/Scope**:

- 7 個 User Story、87 個驗收情境、69 項 FR、21 項 SC。
- 1 個新公開端點；16 個端點可觸發錯誤碼（12 個 `CAL_*` 領域碼＋4 個 `BAZI_*`），頁面顯示 17 碼（另含 `CAL_RATE_LIMITED`）。
- 13 項可切換八字設定＋2 項固定設定（第十六輪起 4 項），另 5 項曆法層設定。
- 每張命盤約 110 筆流年；候選時兩張完整命盤。
- 獨立來源交叉核對至少 500 組合成輸入（SC-003）；全組合回歸 518,400 盤（R-14）。
- 前端 1 頁、約 22 個元件。

## Constitution Check

*GATE: Must verify ALL mandatory (`MUST` / `MUST NOT`) clauses in `.specify/memory/constitution.md` before Phase 0 research. Re-check after Phase 1 design.*

*NON-NEGOTIABLE GUARD: Principles II, V, VI, and Principle VII core security baselines CANNOT be exempted in Complexity Tracking. Any conflict MUST be resolved in the design before proceeding.*

**判定結果**　未申請憲章偏離。下表核對設計依據，執行面由 tasks 和驗證報告追蹤。核准紀錄與版本見 Owner Decisions。

圖例：✅ 有符合條款的設計依據，N/A 代表本功能未觸及。

- [x] **Principle I (Spec-Driven & Authority)**：每個模組、端點、元件都追溯到 FR／SC。八字規則依素材 2.4.6，曆法事實依 001。FR-029 餘秒與 OD-05 交運錨點已依負責人裁決寫入第十二輪 Clarifications。
- [x] **Principle II (Deterministic Core & Separation — NON-NEGOTIABLE)**：純函式核心、全部在後端；前端只對照代碼與排版。不使用 AI。曆法與時區只經 001。
- [x] **Principle III (Parameterized Schools & Versions)**：13 項具名設定＋2 項固定設定（第十六輪起 4 項），連同八字規則版本、版本摘要與素材版本隨結果回傳；不替紫微決定預設；規則常數 golden snapshot 強制升版。
- [x] **Principle IV (Evidence & Explicit Uncertainty)**：每項衍生欄位附證據；不可判定欄位以 JSON Pointer 清單明示；候選命盤並列、所從同分全留、交運區間未定段並列兩種歸屬。
- [x] **Principle V (Test-First & Verification Integrity — NON-NEGOTIABLE)**：tasks 將測試排在實作前並記錄 Red；素材案例、全查表、獨立來源（寿星）、獨立節氣參考時刻 ±1 分鐘、確定性重跑、契約與整合、元件與 E2E 測試都有規劃。
- [x] **Principle VI (Safety & Ethics Redlines — NON-NEGOTIABLE)**：不產生解讀文字、不呼叫 LLM、不接受自由文字；神煞與格局只以代碼輸出，頁面附固定中性說明與傳統文化提示；以內容掃描驗證禁用字串為 0。
- [x] **Principle VII (Privacy & Security — Core Baselines NON-NEGOTIABLE)**：後端驗證、無 secrets、TLS、白名單日誌、合成測試資料、限流、CORS 允許清單、前端不落地出生資料、CSP、依賴與映像掃描。
- [x] **Principle VIII (Modular Monolith & Simplicity)**：`hbof.bazi` 為獨立模組，只經 `hbof.calendar` 公開介面取曆法事實；核心領域不依賴 HTTP；不加快取層、UI 元件庫或 i18n 框架。
- [x] **Tech Stack, Contracts, Data & Process**：核心技術棧不變；前端依賴依清單取得核准（OD-02，2026-12-19）；OpenAPI 為契約單一來源並產生前端型別；CI 與兩道獨立審查已規劃。

### 逐條核對（Pre-design → Post-design）

| 條款（摘要） | 強度 | Pre | Post | 本計畫的落實方式／理由 |
|---|---|---|---|---|
| I-1 新功能以經確認 spec 為依據，不自行擴充 | MUST | ✅ | ✅ | 端點、欄位、元件都對應 FR-001–FR-069；出生地選單（FR-056 `MAY`）本次不做 |
| I-2 雙軌權威；素材提案須經 spec 採納 | MUST | ✅ | ✅ | 只實作 spec 採納項；素材 §11.4 以外的神煞、成局轉化根（素材備考）、旺衰、用神不實作 |
| I-3 上下游矛盾先釐清上游，不自行猜測 | MUST | ✅ | ✅ | 第十二輪 Clarifications、FR-029～032、039、050 及 data-model §6 已同步 |
| I-4 實作不為方便改動領域規則 | MUST NOT | ✅ | ✅ | 獨立來源口徑不同時以素材查表覆蓋並註明，不改素材遷就（R-13） |
| I-5 spec 明載需求、驗收、邊界與素材版本；實作可追溯 | MUST | ✅ | ✅ | `BAZI_MATERIAL_VERSION = "2.4.6"` 隨結果回傳；tasks 附 FR／SC 編號；fixture 附 provenance |
| I-6 輕量變更邊界 | MAY | N/A | N/A | 本功能為新 Feature |
| II-1 排盤為純函式確定性計算 | MUST | ✅ | ✅ | `hbof.bazi.domain` 純函式、frozen dataclass；SC-006 重跑 1,000 次 |
| II-2 計算在後端；前端不計算盤面 | MUST／MUST NOT | ✅ | ✅ | FR-053、FR-055；元件只做代碼對照與顯示範圍選擇；以元件測試確認不呼叫任何計算函式 |
| II-3 計算與解讀分離；AI 不得參與 | MUST NOT | ✅ | ✅ | 不使用 LLM、不產生解讀文字（FR-047） |
| II-4 元辰宮確定性映射 | MUST | N/A | N/A | 不屬本功能 |
| II-5 明確時區語意、歷史偏移與 DST | MUST | ✅ | ✅ | 全部由 001 處理；窗口分鐘集合由 001 新介面提供（R-02） |
| II-6 節氣以天文時刻至分鐘 | MUST | ✅ | ✅ | 起運以 001 四捨五入到分鐘的節交接時刻計算（FR-029） |
| II-7 公農曆依可驗證基準 | MUST | ✅ | ✅ | 由 001 提供 |
| III-1 流派分歧為具名參數並存於結果 | MUST | ✅ | ✅ | `bazi_settings_applied`、`calendar.settings_applied`（data-model） |
| III-2 各系統各自預設、不跨系統套用 | MUST NOT | ✅ | ✅ | 八字預設依素材 §6.7 明確傳給 001（FR-003）；頁面說明紫微預設不同（FR-061） |
| III-3 啟發式規則帶版本；變更升版附回歸 | MUST | ✅ | ✅ | `BAZI_RULE_VERSION`＋golden snapshot（R-04）；從格與化氣門檻屬規則版本 |
| III-4 模組間不互灌推論 | MUST NOT | ✅ | ✅ | 不輸出給其他模組的推論；「接著看」只是導覽位置 |
| IV-1 核心判定附結構化證據 | MUST | ✅ | ✅ | FR-044 各欄證據；從格與化氣閘門證據值與計算明細 |
| IV-2 信心不足並列候選 | MUST／MUST NOT | ✅ | ✅ | 兩張候選命盤；所從並列集合；透干取格中餘氣並列；交運未定段兩種歸屬 |
| IV-3 資料不足明示，不捏造 | MUST／MUST NOT | ✅ | ✅ | `undetermined_fields`；部分判定標記；不補造時柱（FR-037、FR-038） |
| IV-4 引用使用者原話為原文 | MUST | N/A | N/A | 沒有自由文字 |
| IV-5 非法輸入回結構化錯誤碼，不產出盤面 | MUST | ✅ | ✅ | 16 碼＋`API_*`，固定判定順序；錯誤時無任何部分命盤（FR-050） |
| V-1 TDD：測試先於實作，先 Red 後 Green | MUST | ✅ | ✅ | tasks 範本強制；quickstart 規定 Red 紀錄 |
| V-2 素材基準案例與全查表轉自動化測試 | MUST | ✅ | ✅ | §18.1、§19 案例 1–6、§19.1、B1–B3／R1–R10、SC-002 全查表 |
| V-3 基準案例以獨立外部來源交叉核對 | MUST | ✅ | ✅ | SC-003 每組每欄均須獨立來源，含流年干支，見 R-13。差異先查證，涉及修正素材時先提報核准。 |
| V-4 邊界測試以獨立參考時刻 ±1 分鐘；不以被測系統當基準 | MUST／MUST NOT | ✅ | ✅ | 001 的 `solar_terms.csv` 獨立 fixture；預期起運以測試端獨立折算或字面量（SC-004、SC-005） |
| V-5 涵蓋錯誤、閏月、跨日、DST 與例外；Bug 先寫回歸 | MUST | ✅ | ✅ | Edge Cases 每項對應測試（quickstart） |
| V-6 API 契約與整合測試；確定性重跑；前端元件與 E2E | MUST | ✅ | ✅ | `tests/contract`、`tests/integration`、SC-006；Vitest、Playwright |
| V-7 驗證誠信 | MUST NOT | ✅ | ✅ | 全組合回歸數字只作回歸、不符先查實作再提報（R-14）；螢幕閱讀器人工檢查如實記錄 |
| VI-1 傾向語氣，不宣稱預測力或準確率 | MUST／MUST NOT | ✅ | ✅ | 固定提示代碼與頁面提示（FR-049、FR-064）；不輸出準確率（SC-010） |
| VI-2 重大決定不作確定性斷言 | MUST NOT | ✅ | ✅ | 不輸出事件斷言、吉凶、喜忌（FR-048） |
| VI-3 不用恐嚇話術、不販售改運 | MUST NOT | ✅ | ✅ | 神煞固定中性說明、無警示色與圖示（FR-065、SC-021） |
| VI-4 輸入端危機前置攔截 | MUST | N/A | N/A | 不接受自由文字：所有欄位為數值、布林、日期或固定允許值代碼；`bazi_settings`／`calendar_settings` 的未知鍵與值回錯誤碼，不使用、不記錄、不保存 |
| VI-5 輸出端紅線檢查 | MUST | N/A | N/A | 不產生解讀文字；頁面文字只有代碼名稱與固定文案，以 SC-020、SC-021 內容掃描驗證 |
| VI-6 傳統與現代區隔；性別斷語現代化 | MUST | ✅ | ✅ | 神煞、格局標示為傳統說法；性別只用於大運方向，不輸出六親（FR-048） |
| VII-1 後端驗證所有外部輸入 | MUST | ✅ | ✅ | Pydantic schema＋領域驗證；前端檢查只作提示（FR-057） |
| VII-2 Secrets 不入版控 | MUST NOT | ✅ | ✅ | 無 secret；Gitleaks 沿用 |
| VII-3 敏感個資不存檔；TLS；日誌無個資 | MUST／MUST NOT | ✅ | ✅ | 無狀態；白名單日誌；錯誤 `<unknown>`；前端不寫網址與儲存（R-16、R-21；SC-009、SC-019） |
| VII-4 測試不使用真實個資 | MUST NOT | ✅ | ✅ | 素材虛構案例、§19.1 參考命例（四柱）、合成資料（FR-052） |
| VII-5 送第三方 AI 前告知並最小化 | MUST | N/A | N/A | 不使用 AI |
| VII-6 不收集身分證、住址、電話 | MUST NOT | ✅ | ✅ | 不收緯度、姓名、出生地名稱（FR-001） |
| VII-7 持久化時的 IDOR、刪除、保存期限 | MUST | N/A | N/A | 不持久化 |
| VII-8 Prompt Injection；AI 不訓練 | MUST | N/A | N/A | 不使用 AI |
| VII-9 限流、XSS、CORS、漏洞限期修補 | MUST | ✅ | ✅ | 依前綴分桶限流＋`BAZI_RATE_LIMITED`（OD-08）；Vue 模板自動跳脫、不使用 `v-html`；CSP；CORS 允許清單；pnpm audit、pip-audit、Trivy，沿用 001 修補時限（Critical 7 日、High 30 日） |
| VIII-1 前後端分離、模組化單體 | — | ✅ | ✅ | `backend/src/hbof/bazi`、`frontend/` |
| VIII-2 共用單一曆法基礎層 | MUST | ✅ | ✅ | 干支、節區間、窗口分鐘只由 001 提供（OD-01）；八字模組無任何曆法計算 |
| VIII-3 核心領域不依賴 UI、HTTP、資料庫 | MUST NOT | ✅ | ✅ | import 邊界測試＋Ruff `TID251`（R-01） |
| VIII-4 納入新體系須另立 spec | MUST | ✅ | ✅ | 紫微、元辰宮不實作 |
| VIII-5 不預建抽象、微服務、多餘基礎設施 | MUST NOT | ✅ | ✅ | 無快取層、無 i18n 框架、無 UI 元件庫、無 MSW |
| 技術棧鎖定 | MUST | ✅ | ✅ | Python＋FastAPI；Vue 3＋TS＋Pinia；Docker；GitHub Actions |
| 新增第三方依賴須說明並取得負責人同意 | MUST | ✅ | ✅ | R-15 依賴及工具隔離，OD-02 Approved 2026-12-19 |
| 穩定且受維護的版本＋lockfile | MUST | ✅ | ✅ | `uv.lock`、`pnpm-lock.yaml`；TypeScript 鎖 6.0.3 的理由見 R-15 |
| LLM 抽象、Mock 與降級 | MUST | N/A | N/A | 不使用 LLM |
| 語言中立模型與 API 代碼 | MUST | ✅ | ✅ | 索引與代碼表（data-model §0–§1）；中文只在前端 `labels/` |
| OpenAPI 單一真相；強型別；一致錯誤格式 | MUST | ✅ | ✅ | `contracts/openapi.json`；Pydantic；openapi-typescript 產生前端型別並在 CI 檢查漂移 |
| 資料庫遷移與三層資料 | MUST | N/A | N/A | 無資料庫 |
| 重要狀態不只以顏色傳達；前端經實際操作驗收 | MUST | ✅ | ✅ | 五行、自坐旗標、閘門狀態都有文字；E2E＋人工操作驗收（FR-067） |
| 流程：Constitution Check 通過才進 tasks | MUST | ✅ | ✅ | 六項阻擋決策 OD-01～05、08 已核准。OD-06、07 非阻擋。 |
| 流程：兩道獨立審查 | MUST | ✅ | ✅ | tasks 完成後 `sdd-review`（spec 角色）；合併前 code、qa 審查 |
| 流程：PR 合併關卡 | MUST | ✅ | ✅ | 後端沿用；新增 frontend-ci（lint、型別、元件、建置、型別漂移、E2E、audit、Trivy），CodeQL 加 JS/TS（R-20） |
| 流程：main／發版關卡（E2E、映像掃描） | MUST | ✅ | ✅ | 本功能起有前端，E2E 啟用；前端映像 Trivy 掃描依 OD-04 |
| 流程：重要決策記錄於 plan、research 或 ADR | MUST | ✅ | ✅ | research R-01～R-21、OD 表 |
| 流程：Docker 可重現；環境隔離；未授權不部署 | MUST | ✅ | ✅ | 後端沿用 001 映像；前端映像與 `compose.yaml`（OD-04）；不部署正式環境 |
| 流程：正式上線關卡 | MUST | ✅ | ✅ | 沿用 `/healthz` 與白名單日誌；正式部署不在範圍 |
| 流程：素材升版時列出受影響 spec 與測試 | MUST | ✅ | ✅ | fixture provenance 記錄素材章節與 2.4.6；規則版本 golden snapshot |
| Governance：AI 不得擅改或降低憲法 | MUST NOT | ✅ | ✅ | 未修改憲法；對 001 的修改以 OD-01 取得核准 |

## Owner Decisions（plan v1.1.0）

**核准紀錄**　2026-12-19，專案負責人於本次對話核准下表六項修正方案，基準 commit 見頁首。OD-06、07 僅記錄為非阻擋，未代為核准。核准條件轉為可追蹤的驗收項，無須再重開相同決策。

| ID | 決策 | 建議 | 阻擋 tasks | 依據 | 核准狀態 |
|---|---|---|---|---|---|
| OD-01 | 擴充 001 曆法層公開介面：匯出 `ganzhi_of`、`year_ganzhi`，新增 `ganzhi_offset`、`CalendarService.jie_interval_at`、`CalendarService.moment_instants`；允許 `hbof.bazi.api` 匯入 `hbof.calendar.api.schemas` 以內嵌曆法段。不改既有結果、`CALENDAR_RULE_VERSION` 維持 1.0.0、不新增 HTTP 端點；修訂 001 `python-interface.md` | 採用 | 是 | research R-02；spec FR-033、FR-039 | Approved 2026-12-19 |
| OD-02 | 前端依賴清單（research R-15 表）；主專案 TS 6.0.3，型別工具獨立 TS 5.9.3；Node.js 24.18.1、pnpm 12.30.1 | 採用 | 是 | 憲法「依賴與外部服務治理」 | Approved 2026-12-19 |
| OD-03 | 樣式方案：SFC scoped CSS＋CSS custom properties 設計 token，移植 `preview/` 水墨樣式；字型以 @fontsource 自架；原型 PNG 一次性轉 WebP 提交；不用 UI 元件庫或 CSS 框架 | 採用 | 是 | 憲法「CSS／UI 樣式方案由首份前端 plan 決定」；research R-15 | Approved 2026-12-19 |
| OD-04 | 部署拓撲與前端容器：正式採同源（邊緣代理服務靜態檔並轉發 `/api/`）、CORS 仍列允許來源；前端映像 `node:24.18.1-bookworm-slim` 建置＋`nginxinc/nginx-unprivileged:1.30.6-alpine` 執行；擴充既有根目錄 `compose.yaml` 供開發與 E2E | 採用 | 是 | research R-17 | Approved 2026-12-19 |
| OD-05 | 交運日期起點採 001 `clock_local`（當地鐘錶時刻，含夏令時間），不用 `local_standard` 或真太陽時校正時刻 | 採用 `clock_local` | 是 | research R-08；spec FR-030、Assumptions「交運日期的時間基準」 | Approved 2026-12-19 |
| OD-06 | SC-003 的獨立來源沿用 `lunar_python==1.5.0`（001 OD-06 已核准於 fixture 工具），擴大用於八字衍生欄位、大運與流年干支，口徑不同者對齊設定或補獨立來源，不得漏欄 | 採用 | 否 | research R-13 | 非阻擋 |
| OD-07 | 全組合 518,400 盤回歸測試以審查報告的獨立試算數字為預期值（只作回歸防護，不視為權威來源；不符時先查實作再提報），每週排程及手動觸發 | 採用 | 否 | research R-14 | 非阻擋 |
| OD-08 | 限流依 API 前綴分桶：曆法與八字各一組 bucket，八字回 `BAZI_RATE_LIMITED`；沿用 `HBOF_RATE_LIMIT_PER_MINUTE`、`HBOF_RATE_LIMIT_BURST`；`/api/v1/bazi/` 請求上限 4 KiB，超過回 413 `API_PAYLOAD_TOO_LARGE` | 採用 | 是 | research R-12；spec FR-050、FR-054 | Approved 2026-12-19 |

## 核准條件與驗收項目

以下逐項轉入 tasks，核心計算、安全與契約均先寫測試並留存 Red。實際通過狀態另見 [修正驗證紀錄](reviews/20261219-od-verification.md)。

| 決策 | 驗收條件 |
|---|---|
| OD-01 | `jie_interval_at` 僅接受帶時區時刻，範圍為 [1898 小寒, 2101 大雪)，比較 001 對外節時刻。首界可查、末界及範圍外拋 `ValueError`。A 一筆，B 一般時辰至多 240 筆，早子／晚子各至多 120 筆，C、D 至多 2,880 筆。窗口按當地整分鐘列舉，UTC 排序去重、不補空洞、保留重疊。驗證跳時、回撥、不連續、全空窗口及年界。同步 AST 例外、全站契約聯集與 001 凍結回歸（R-01、02、12）。 |
| OD-02 | `openapi-typescript@7.13.0` 要求 TS ^5.x，工具與主專案使用獨立 manifest、lockfile 及嚴格 peer。兩處均須 `corepack pnpm install --frozen-lockfile --strict-peer-dependencies` 通過，再產生型別、檢查可重現性及以 TS 6.0.3 驗證。 |
| OD-03 | 使用 SFC scoped CSS 與全域變數。只轉用到的 PNG，檢查 WebP 遮罩、字型自架、無 Google Fonts 請求，另做視覺、無障礙與實際操作驗收。 |
| OD-04 | 兩階段基礎映像依 R-17 鎖定具體標籤與多架構 digest，Trivy 掃描並驗證非 root。TLS 同源代理重設轉送標頭，只信任 `HBOF_TRUSTED_PROXIES`，由 001 middleware 從右向左取第一個不受信任的來源 IP。覆蓋偽造標頭、多跳代理及不同來源隔離。只擴充既有 compose.yaml 供開發與 E2E。 |
| OD-05 | 依 FR-028 確定方向，以含秒 UTC 時刻選節後求非負秒差 S。分鐘法 `(S+30)//60`，時辰法 `S//7200`。交運加法另以 `clock_local` 原鐘面為錨點；測試 29／30／31 秒、7,199／7,200 秒、雙方向、非整小時 DST、夾日與逐欄區間（US3 #16–17、US5 #9）。 |
| OD-08 | 每個來源按 API 前綴獨立計數，兩桶共用每分鐘補充量 `HBOF_RATE_LIMIT_PER_MINUTE`（預設 60）與容量 `HBOF_RATE_LIMIT_BURST`（預設 20），不新增變數。驗證雙向互不影響、429 錯誤碼與 Retry-After、健康檢查豁免。八字本文 4,096 bytes 可通過大小檢查，4,097 bytes 回 413 `API_PAYLOAD_TOO_LARGE`，含分塊傳輸。 |


## Project Structure

### Documentation (this feature)

```text
specs/002-bazi-chart/
├── spec.md                 # 已完成（第十二輪裁決）
├── plan.md                 # 本檔
├── research.md             # Phase 0：R-01～R-21
├── data-model.md           # Phase 1：代碼表、實體、追溯
├── quickstart.md           # Phase 1：驗證與執行指南
├── contracts/
│   ├── openapi.json        # POST /api/v1/bazi/chart（OpenAPI 3.1）
│   ├── python-interface.md # hbof.bazi 程式內介面＋對 001 的擴充（OD-01）
│   └── ui-partial-candidates.md # US5 部分與候選命盤的頁面文案、錨點與版面（Phase 8 增補）
├── checklists/
│   └── requirements.md     # spec 品質檢查（已完成）
├── reviews/                # 審查報告
└── tasks.md                # Phase 2（/speckit-tasks 產生，本指令不建立）
```

### Source Code (repository root)

```text
backend/
├── pyproject.toml                       # TID251 維持 001 禁令，AST 驗證八字邊界；新增 exhaustive marker
├── scripts/
│   └── export_bazi_ui_fixtures.py       # 由合成輸入匯出前端元件測試 fixture（R-18）
├── src/hbof/
│   ├── main.py                          # 掛載 bazi router；API 標題更新
│   ├── shared/
│   │   ├── config.py                    # /api/v1/bazi/ 請求上限 4 KiB
│   │   ├── errors.py                    # ErrorCode 新增 4 個 BAZI_*
│   │   └── http/rate_limit.py           # 依前綴分桶與錯誤碼（OD-08）
│   ├── calendar/                        # 001；只做 OD-01 的介面擴充
│   │   ├── __init__.py                  # 匯出 ganzhi_of、year_ganzhi、ganzhi_offset、MomentInstant
│   │   ├── domain/sexagenary.py         # ganzhi_offset
│   │   ├── domain/models.py             # MomentInstant
│   │   └── application/service.py       # jie_interval_at、moment_instants
│   └── bazi/
│       ├── __init__.py                  # 公開介面（contracts/python-interface.md §1）
│       ├── domain/
│       │   ├── codes.py                 # 語言中立代碼（data-model §1）
│       │   ├── models.py                # 不可變輸入輸出模型
│       │   ├── settings.py              # 13＋2 項設定、驗證、版本摘要
│       │   ├── rule_version.py          # BAZI_RULE_VERSION、BAZI_MATERIAL_VERSION
│       │   ├── errors.py                # BaziError、BaziErrorCode
│       │   ├── tables/                  # 藏干、十神、長生、納音、旬空、關係、神煞、格局、化神月份
│       │   ├── pillars.py               # 每柱衍生欄位
│       │   ├── structure.py             # 通根、十神計數、五行分佈
│       │   ├── relations.py             # 干支關係、伏吟
│       │   ├── shensha.py               # 核心集、擴充集、自坐旗標
│       │   ├── geju.py                  # 月令格局名稱、雜氣候選
│       │   ├── cong_huaqi.py            # 證據值、所從排序、閘門、化氣、印比合化驗證
│       │   ├── dayun.py                 # 方向、起運折算、交運、童限、10 步
│       │   ├── liunian.py               # 流年範圍、分段、事件
│       │   ├── undetermined.py          # 可判定柱集合、JSON Pointer 清單
│       │   └── chart.py                 # 組裝單張命盤
│       ├── application/
│       │   └── service.py               # BaziService：驗證 → 001 → 單張或兩張候選
│       └── api/
│           ├── schemas.py               # Pydantic request／response（對應 openapi）
│           └── router.py                # POST /api/v1/bazi/chart
└── tests/
    ├── unit/bazi/                       # 查表全組合、各規則、格局、大運、流年、設定
    ├── unit/calendar/                   # OD-01 新介面的測試
    ├── reference/
    │   ├── tools/build_bazi_cases_shouxing.py
    │   ├── fixtures/bazi_cases_shouxing.csv (+ .provenance.json)
    │   ├── bazi_material_cases.py           # §18.1、§19、§19.1、B/R 表、US6 16–19（字面量＋provenance）
    │   ├── test_bazi_material_cases.py
    │   ├── test_bazi_vs_shouxing.py     # SC-003
    │   ├── test_bazi_dayun_reference.py # SC-004、SC-005、US3.15–17、US5.1/6/9、US7.12
    │   └── test_bazi_exhaustive.py      # exhaustive marker（R-14）
    ├── contract/test_contract_bazi_*.py
    ├── integration/test_bazi_*.py       # HTTP↔service、限流、CORS、日誌遮蔽、確定性、UI fixture 漂移
    └── perf/test_bazi_latency.py

frontend/
├── package.json  pnpm-lock.yaml  vite.config.ts  tsconfig*.json  eslint.config.ts  .prettierrc
├── .node-version  pnpm-workspace.yaml
├── tools/openapi/                      # TS 5.9.3 獨立 package.json、pnpm-workspace.yaml、pnpm-lock.yaml
├── playwright.config.ts
├── Dockerfile  nginx.conf               # OD-04
├── index.html
├── public/                              # WebP 圖、favicon
├── src/
│   ├── main.ts  App.vue  router.ts
│   ├── api/
│   │   ├── schema.gen.ts                # openapi-typescript 產生（勿手改）
│   │   └── client.ts                    # fetch、AbortController、最新請求優先
│   ├── stores/
│   │   ├── chart.ts                     # 表單、請求、結果、錯誤（只在記憶體）
│   │   └── viewPrefs.ts                 # 大運 8／10、選定流年
│   ├── labels/                          # 代碼 → 繁體中文（含 17 個錯誤碼）
│   ├── styles/                          # tokens.css、ink.css（移植 preview/）
│   ├── components/bazi/                 # research R-16 元件清單
│   └── pages/BaziPage.vue
└── tests/
    ├── fixtures/                        # 後端匯出的合成回應＋手寫錯誤回應
    ├── component/                       # Vitest＋Vue Test Utils
    ├── requirements-map.ts              # SC-015 需求對照表
    └── e2e/                             # Playwright＋axe

compose.yaml                             # 擴充現有 calendar 服務所在檔案，加入 frontend（OD-04）
.github/workflows/
├── backend-ci.yml                       # 新增 exhaustive 排程 job
├── frontend-ci.yml                      # 新增（R-20）
└── codeql.yml                           # 加 javascript-typescript
```

**Structure Decision**：後端沿用 001 的 `backend/src/hbof/<module>/{domain,application,api}` 分層，新增 `hbof.bazi`；001 只做 OD-01 列出的介面擴充。前端新增 repo 根目錄 `frontend/`，與 `backend/` 平行、各自管理依賴與 lockfile。`preview/` 保留為 UI 參考，不屬建置產物。

## Complexity Tracking

> **Fill ONLY if Constitution Check has non-NON-NEGOTIABLE deviations that must be justified.**
> **APPROVAL GATE**: Every deviation listed below MUST obtain explicit **Project Owner approval (status + date)** BEFORE running `/speckit-tasks` or starting implementation. Deviations apply ONLY to this feature and do not automatically carry over.
> **PROHIBITED**: Do NOT use this table to exempt `NON-NEGOTIABLE` clauses (Principles II, V, VI, and Principle VII core security baselines).

| Deviated Clause | Why Needed | Impact & Risks | Simpler Alternative Rejected Because | Owner Approval (Approved/Pending + Date) |
|---|---|---|---|---|
| 原則 I 與流程關卡 3(a)：先規格、獨立審查，再實作（只限第二十五輪；第二十四輪以前沒有偏離） | 本輪只調整版面與用語，主對話先改實際頁面的程式給負責人看，再補規格與設計審查，免得版面定案前反覆改規格 | 當時的規格仍寫著相反的內容，核准也早於設計審查。程式在審查前沒有提交；規格、測試與兩道審查都在合併前補齊，不涉及核心計算、安全防護或 API 契約 | 另做原型頁：要重做一份四柱表與候選命盤並列的排版，看到的也不是實際頁面 | 2026-12-30 核准合併時一併處理，經過見 tasks T381；這已晚於憲法要求的時間，也就是產生 tasks 之前 |

TypeScript 鎖 6.0.3 而非最新 7.1.2、不採用 `SHOULD` 清單以外的 UI 框架，都在憲法「預設建議工具鏈」允許的範圍內並於 research R-15 說明理由，不屬偏離。

## 風險與未查證事項

| 風險 | 影響 | 緩解 |
|---|---|---|
| 外部來源的口徑可能不同 | SC-003 無法逐欄比對 | 依 R-13 逐欄對齊，不足處補獨立來源，缺欄不得通過；素材查表另作補充。 |
| 目前僅驗證前端依賴與契約型別 | 完整應用相容性仍待驗證 | 實作時執行 lint、元件測試、建置與 E2E，維持嚴格 peer 檢查。 |
| Vue Router 發布未滿 24 小時，且開發依賴有 4 則中度公告 | lockfile 的發布時間檢查及開發工具風險 | 依 R-15 在等待期後移除單版例外，追蹤 Vue Test Utils 的 glob、minimatch 更新並重跑兩份稽核。 |
| 回應體積（約 110 筆流年＋事件；候選時兩張） | 行動網路載入時間 | perf 任務量測回應大小與耗時；若過大，於邊緣代理啟用壓縮，不改契約 |
| 全組合回歸的預期數字來自審查者 repo 外試算 | 若試算本身有誤，會誤報 | 只作回歸；不符時逐盤比對 spec 條文，再提報負責人（R-14、OD-07） |
| 螢幕閱讀器人工驗收無法自動化 | SC-017 一部分只能人工完成 | 驗收報告記錄工具、版本、步驟與結果，不偽造 |
| E2E 需要後端與 DE440s 星曆 | CI 時間與快取 | 沿用 backend-ci 的星曆 cache 步驟 |
| 交運的不確定區間跨年 | 可能把邊界年份誤標為整年歸屬 | 按 FR-034 分段並測試元旦界限與第十步終界。 |

## 第十六輪增補（plan v1.2.0，2026-12-24）

**狀態**　設計定案已於 2026-12-24 由專案負責人核准（T190）。基準 commit：`947409d`。依據：spec 第十六輪、素材 `2.5.0` §6.9 與 §19.0。

### 摘要

- **後端**：命盤增加胎元、胎息、命宮、身宮（今法、古法並列）；有真太陽時旗標時，回應另附兩種時間的時辰對照。規則版本 1.0.0 → 1.1.0。
- **前端**：表單只剩四組欄位，其餘收進專業設定；新增台灣 22 縣市出生地清單；命盤改為一張含大運、流年的表，專業細節收進「進階資料」。
- **不變**：端點、錯誤碼、限流、既有欄位的值、001 的程式與契約、依賴清單、容器與 CI。

設計決策見 research R-23～R-28；型別見 data-model §2.30～§2.32；頁面見 [contracts/ui-simplified-page.md](./contracts/ui-simplified-page.md)。

### 規模

- 9 個 User Story、100 個驗收情境、75 項 FR、24 項 SC（本輪新增 US8、US9、FR-070～075、SC-022～024；改寫 FR-040、041、056、058、062 與 SC-005、015～017；FR-005 條文不變，只增加 pointer）。
- 前文與本輪不同處：Scale 的數字、「大運 8／10 切換」、「出生地選單本次不做」、素材版本 `2.4.6`、依賴詞彙 38 項，均以本節為準。

### 檔案變動

```text
backend/src/hbof/bazi/domain/auxiliary.py            # 新增：純函式
backend/src/hbof/bazi/domain/{chart,codes,models,rule_version}.py  backend/src/hbof/bazi/__init__.py
backend/src/hbof/bazi/application/service.py         # 真太陽時對照
backend/src/hbof/bazi/api/schemas.py
backend/scripts/export_bazi_round15_baseline.py      # 新增；另改 export_bazi_ui_fixtures.py
backend/tests/{unit/bazi,reference,contract,integration}/…
frontend/src/data/places.ts                          # 新增
frontend/src/components/bazi/{PlacePicker,AuxiliaryPillars,TrueSolarComparison,AdvancedData}.vue  # 新增
frontend/src/components/bazi/{BirthForm,AdvancedSettings,ChartView,ChartSections,BirthSummary,PillarsTable,DayunTimeline,LiunianViewer,BoundaryNotices,TenGodCounts,ShenshaList,GejuPanel}.vue
frontend/src/{stores/chart.ts,stores/viewPrefs.ts,labels/*,api/schema.gen.ts,pages/BaziPage.vue}
frontend/tests/{component,e2e,fixtures}/…  frontend/tests/requirements-map.ts
```

### Constitution Check（本輪）

未申請偏離。只列受本輪影響的條款，其餘沿用前表。

| 條款 | Pre | Post | 本輪的落實方式 |
|---|---|---|---|
| I 規格驅動、素材提案須採納 | ✅ | ✅ | 只實作 spec 採納的 §6.9；三百日胎元、月亮定身宮不做；白話報告另立 003 |
| II 確定性、前端不計算 | ✅ | ✅ | 四項與時辰對照都在後端算；前端只選顯示範圍，沒有的欄位顯示「—」。民國年加 1911 是輸入換算，不涉盤面 |
| III 參數化流派與版本 | ✅ | ✅ | 命宮換月與胎元算法加為固定設定並記入元資料（設定共 13＋4 項）；身宮今、古法都輸出；規則版本升 1.1.0 並附回歸 |
| IV 證據與不確定 | ✅ | ✅ | `PalaceBasis`；時段內有中氣時並列兩種，不預選；接近中氣附提示 |
| V 測試先行 | ✅ | ✅ | 獨立來源、手推法、獨立中氣時刻 ±1 分鐘；回歸基準在實作前產生，只作回歸 |
| VI 倫理紅線 | ✅ | ✅ | 固定說明不隨命盤改變，不推斷健康、懷孕、壽命或事件；內容掃描擴及新區塊 |
| VII 隱私 | ✅ | ✅ | 地名不送出；清單為靜態資料，不連第三方；測試與手動驗證只用合成案例；隱私 E2E 加入地名 |
| VIII 單一曆法基礎、簡單 | ✅ | ✅ | 中氣與真太陽時只取自 001；不新增依賴、不新增端點 |
| 契約與版本 | ✅ | ✅ | OpenAPI 只增欄位與一個列舉值；前端同批更新。目前唯一的呼叫端是本專案前端 |
| 無障礙 | ✅ | ✅ | 原生 `<details>`；axe 與寬度檢查涵蓋收合與展開 |
| 素材升版列出受影響 spec 與測試 | ✅ | ✅ | 影響 002；001 不受影響。測試範圍見 tasks T192 |

### 需要負責人核准的事項

| ID | 事項 | 核准狀態 |
|---|---|---|
| OD-09 | 不可判定清單與旗標延伸清單增加新欄位的項目，不視為改變既有欄位（spec 第十六輪補充） | Approved 2026-12-24 |
| OD-10 | 出生地代表經度取自 GeoNames（CC BY 4.0），在 `THIRD_PARTY_NOTICES.md` 與頁面專業設定內標示出處；不新增程式依賴 | Approved 2026-12-24 |
| OD-11 | 命宮換月（中氣）與胎元算法（月柱法）記為固定設定，不開放切換；採用設定由 15 項變 17 項（憲法原則 III） | Approved 2026-12-24 |
| OD-12 | 真太陽時旗標只在會改變四柱時才在命盤上方提示；四柱相同時放進階資料（FR-073、US9 情境 3 修訂） | Approved 2026-12-24 |

四項與設計定案一起核准（tasks T190，2026-12-24）。

### 風險

| 風險 | 緩解 |
|---|---|
| 身宮古法、已過中氣的命宮沒有開源實作可比對 | 素材案例、古籍例、獨立手推法三方比對；驗收報告註明限制 |
| 收合後使用者看不到重要提示 | 不得收合的項目由後端資料決定，元件測試逐一檢查 |
| 縣市代表經度與實際出生地有差 | 畫面標「縣市代表值」，可修改；接近時辰交界有提示 |
| 既有元件與 E2E 測試大量改寫，可能放寬驗收 | 每處改寫列出對應的第十六輪條文；不得刪除仍有效的斷言；合併前審查逐項核對 |

## 第十七輪增補（plan v1.3.0，2026-12-25）

**狀態**　待獨立審查與設計定案核准（T229～T231）。基準 commit：`d961b75`。依據：spec 第十七輪。

### 摘要

- **前端**：生日改為直接打數字並即時顯示讀到的結果；出生時間改為時辰選單，幾點幾分選填；出生地清單加上國外城市，取消獨立的時區欄；專業設定改為「想和其他網站對照？」，先問四題，其餘收進流派細項。
- **後端**：程式、契約、規則版本都不變，只新增驗證「不用選」範圍的測試。
- **不變**：依賴清單、素材版本、命盤區塊。`applySettings` 仍是唯一送出設定變更的入口，只增加「併入經度」與「等待經度」（合約 §6.1）。

設計決策見 research R-29～R-31；介面見 [contracts/ui-easy-input.md](./contracts/ui-easy-input.md)。需求總數：77 項 FR、26 項 SC、103 個驗收情境。

### 檔案變動

```text
frontend/src/components/bazi/birthDate.ts            # 新增：讀取生日文字（純函式）
frontend/src/components/bazi/optionRelevance.ts      # 新增：「不用選」的固定範圍（純函式）
frontend/src/components/bazi/{ComparisonOptions,ExpertSettings}.vue  # 新增；取代 AdvancedSettings.vue
frontend/src/components/bazi/{BirthForm,TimeFields,PlacePicker}.vue  frontend/src/components/bazi/birthTime.ts
frontend/src/labels/{codes,errors}.ts  frontend/src/pages/BaziPage.vue
frontend/src/stores/chart.ts                         # applySettings 併入經度、等待經度
frontend/tests/{component,e2e}/…  frontend/tests/requirements-map.ts
backend/tests/integration/test_bazi_option_relevance.py  # 新增；只有測試
```

### Constitution Check（本輪）

未申請偏離。只列受影響的條款。

| 條款 | Pre | Post | 本輪的落實方式 |
|---|---|---|---|
| I 規格驅動 | ✅ | ✅ | 依 FR-076、FR-077；原型只作參考，已改正其晚子時判斷 |
| II 確定性、前端不計算 | ✅ | ✅ | 前端只整理輸入格式與換算民國年；不推時辰、不判斷節氣。「不用選」用固定範圍，只影響顯示，由後端測試證明 |
| III 參數化流派 | ✅ | ✅ | 可切換設定一項不少，預設值不變 |
| V 測試先行 | ✅ | ✅ | 讀取規則、範圍與元件都先寫測試 |
| VI 倫理紅線 | ✅ | ✅ | 題目不評論哪種較準；神煞只稱傳統象徵標記 |
| VII 隱私 | ✅ | ✅ | 城市名不送出；不存、不寫網址；測試只用合成案例 |
| 無障礙 | ✅ | ✅ | 原生單選與 `<details>`；讀取結果停止輸入 1 秒後才朗讀 |

### 需要負責人核准的事項

| ID | 事項 | 核准狀態 |
|---|---|---|
| OD-13 | 民國年直接換算並顯示結果，取代「按一下才改」；沒寫明紀年的 1～189 年都當民國年，農曆也適用 | ✅ 專案負責人核准（2026-12-25） |
| OD-14 | 取消獨立的時區欄，國外出生直接在出生地選城市；經度移到太陽時間那一題 | ✅ 專案負責人核准（2026-12-25） |
| OD-15 | 流派設定改為四題白話問題加流派細項；確定無關的題目寫明不用選 | ✅ 專案負責人核准（2026-12-25） |

### 風險

| 風險 | 緩解 |
|---|---|
| 6 碼數字可能是省略世紀的西元年（`900315`） | 停止輸入 1 秒或離開欄位後顯示「2001 年…（民國 90 年）」，使用者可看出不同 |
| 「不用選」的範圍有誤會誤導使用者 | 範圍取保守值，SC-026 由後端逐年、逐時區檢查；已改過的題目不收起 |
| 選國外城市後想比較太陽時間 | 選「換成太陽時間」時才顯示經度欄；填好才一起送出，原命盤不消失 |
| 既有表單測試要大量改寫 | 只改輸入步驟與文案；送出內容的斷言不得放寬，逐處記錄並由審查核對 |

## 第十八輪增補（plan v1.4.0，2026-12-25）

**狀態**　獨立審查複審為 PASS WITH WARNINGS，沒有阻擋項（T252、T253）；專案負責人 2026-12-25 核定素材與設計定案（T254、T255），已實作並合併（PR #9）。基準 commit：`739c4ed`。依據：spec 第十八輪、素材草稿 2.6.0。

### 摘要

- **後端**：命盤新增五個欄位（生肖地支、星座、旺相休囚死、司令、小運），柱明細新增自坐。只增不改；全部由既有四柱、方向與 001 的節氣時刻推得。
- **前端**：最上方加一張摘要卡；四柱表只留四列，其餘區塊改為預設收合；大運區塊列出所選大運的十個流年，童限列出小運。
- **設定**：不加開關。六項算法寫成四個固定設定（小運、生肖換年、土旺月份、司令），記入版本摘要；設定總數 17 → 20。
- **版本**：八字規則 `1.1.0` → `1.2.0`；素材 `2.5.0` → `2.6.0`（核定後）。依賴清單與 001 都不變。

設計決策見 research R-32～R-38；欄位見 data-model §2.33～§2.35；畫面與文案見 [contracts/ui-content.md](./contracts/ui-content.md)。需求總數：84 項 FR、30 項 SC、114 個驗收情境。

### 檔案變動

```text
backend/src/hbof/bazi/domain/seasonal.py             # 新增：旺相休囚死、司令、星座（純函式）
backend/src/hbof/bazi/domain/tables/seasonal.py      # 新增：五態表、司令日數表
backend/src/hbof/bazi/domain/xiaoyun.py              # 新增：小運（純函式）
backend/src/hbof/bazi/domain/{chart,codes,models,rule_version,settings}.py  # 接上新欄位與旗標依賴
backend/src/hbof/bazi/api/schemas.py
backend/scripts/export_bazi_round15_baseline.py      # 比對前多移除第十八輪的欄位；基準檔不重產
frontend/src/components/bazi/{ChartDigest,ChartFold,MonthCommander,LuckYears}.vue  # 新增
frontend/src/components/bazi/{ChartSections,PillarsTable,DayunTimeline,FiveElementDistribution,BirthSummary,ShenshaList}.vue
frontend/src/labels/codes.ts  frontend/src/api/schema.gen.ts
frontend/src/stores/viewPrefs.ts                     # 記住展開的區塊；送出表單時沿用既有的 reset() 清空
backend/tests/…  frontend/tests/…
```

### Constitution Check（本輪）

未申請偏離。只列受影響的條款。

| 條款 | Pre | Post | 本輪的落實方式 |
|---|---|---|---|
| I 規格驅動 | ✅ | ✅ | FR-078～FR-084；原型只作版面參考 |
| II 確定性、前端不計算 | ✅ | ✅ | 新值都由後端算；前端只選出要顯示的流年 |
| III 參數化流派 | ✅ | ✅ | 六項算法由四個具名固定設定記入採用設定與摘要；規則升版 |
| IV 證據、不確定性 | ✅ | ✅ | 兩種可能都列出並附原因；頁面說明古書說法不同 |
| V 測試先行 | ✅ | ✅ | 對照表由素材人工抄寫；時刻取自獨立天文 fixture，前後一分鐘 |
| VI 倫理紅線 | ✅ | ✅ | 旺相休囚死只稱月份狀態，不連到強弱、健康或壽命；小運不判讀 |
| VII 隱私 | ✅ | ✅ | 沒有新輸入；測試只用合成案例 |
| VIII 單一曆法基礎 | ✅ | ✅ | 星座與司令都用 001 的節氣時刻，不另寫天文計算 |
| KISS／YAGNI | ✅ | ✅ | 不加開關、圖表與解讀；十個流年不加後端欄位 |

### 建議不做

| 項目 | 原因 |
|---|---|
| 摘要卡的「五行最多、最少」 | 容易被看成強弱結論；並列時還要另訂規則。數字已在五行區塊 |
| 摘要卡的格局 | 只是候選，可能有好幾個，還要附「非定論」；放卡片上反而複雜 |
| 日主的比喻（「庚像刀劍」） | 接近解讀文字，屬 Feature 003 |
| 各柱自己的空亡 | 不在本輪範圍，且會和現有「空亡」混淆 |
| 司令的比例圖、流年表格內的關係清單 | 小表與點選後的明細已足夠 |

### 需要負責人核准的事項

| ID | 事項 | 建議 | 核准狀態 |
|---|---|---|---|
| OD-16 | 素材 2.6.0 的文字（草稿 A 節七項，含新發現的 §2.3 定義句寫反） | 照草稿核定 | 2026-12-25 核准 |
| OD-17 | 原本直接顯示的區塊（大運、五行、干支關係、格局、基本資料等）與四柱表的長生、納音、神煞，改為預設收合 | 同意；第一眼只剩摘要卡與四柱 | 2026-12-25 核准 |
| OD-18 | 摘要卡只放五項：日主、生肖、星座、目前大運、今年流年 | 同意 | 2026-12-25 核准 |
| OD-19 | 小運由「不做」改為列出；API 的固定設定 `xiaoyun` 不再接受 `not_shown` | 同意；目前只有本站前端使用，且沒有送出這個值 | 2026-12-25 核准 |

### 風險

| 風險 | 緩解 |
|---|---|
| 旺相休囚死被看成身強身弱 | 說明寫「只看月份，不看整張命盤」；內容掃描照舊檢查禁用詞 |
| 舊測試因收合而大量改寫 | 只加展開步驟；斷言不得放寬，逐處記錄並由審查核對 |
| 收合後使用者漏看限制 | 部分判定、候選與會改變結果的提示仍在最上方；資料等級與「有兩種可能」「部分無法判定」寫在標題列 |
| 既有輸出意外改變 | 第十五輪 534 筆基準比對（SC-029） |
| 調查樣本不代表所有人 | 畫面只說「現代常見做法」；限制記於 R-32 |

## 第十九輪增補（plan v1.5.0，2026-12-25）

**狀態**　獨立設計審查已通過，專案負責人 2026-12-25 核准設計定案（T281～T283）；已實作並合併（PR #10）。基準 commit：`a8bfe27`（`main` 的 PR #9，加上一筆名詞說明）。依據：spec 第十九輪、八字素材 `2.7.0`。

**由來**　本輪原以「第十八輪」撰寫於 `002-round18-pillar-shensha`（commit `95ea34b`），草案經專案負責人核准、文件經設計審查。`main` 的第十八輪改為內容補充後，移到這裡重新編號並對齊現況。編號對照：

| 項目 | 原編號 | 本輪 |
|---|---|---|
| 自坐 | FR-078 | 不再新增，沿用 FR-080 |
| 柱空亡、四柱表呈現、十項神煞 | FR-079、FR-080、FR-081 | FR-085、FR-086、FR-087 |
| 成功標準 | SC-027 | SC-031 |
| 決定 | OD-16～OD-22 | OD-20～OD-26；OD-27 為新增 |
| 研究 | R-32～R-34 | R-39～R-41 |
| 任務 | T252～T275 | T281～T304 |
| 版本（plan／素材／規則） | 1.4.0／2.6.0／1.2.0 | 1.5.0／2.7.0／1.3.0 |

原分支的兩份審查報告審的是舊編號與舊基準，不能代替 T281。當時因檔名與 `main` 的 `20261225-round18-spec-review.md` 相同而沒有移入；第二十輪刪除原分支前，改名為 `reviews/20261225-round18-draft-spec-review.md` 與 `reviews/20261225-round18-draft-spec-rereview.md` 移入（T332）。

### 摘要

- **後端**：每柱增加柱空亡；擴充集增加十項神煞；`shensha_set` 預設改為 `extended`；八字規則版本 `1.2.0` → `1.3.0`，素材 `2.6.0` → `2.7.0`。
- **前端**：四柱表的細項增加「柱空亡」一列、「空亡」列改名為「落空亡」；「神煞自坐」改為「落在本柱」；名詞說明同步；第四題的預設與選項次序對調。
- **不變**：依賴清單、設定項目數（20 項）、001 的程式與規則版本、旗標延伸詞彙 46 項、第十八輪的內容（含自坐、摘要卡與收合方式）、核心集二十項的查法、格局與大運流年的判定。

設計決策見 research R-39～R-41；欄位與代碼見 data-model §1.8、§1.18、§2.7、§2.15、§2.27；介面見 [contracts/ui-content.md](./contracts/ui-content.md) §3、§8。需求總數：88 項 FR（含 FR-088 名詞說明）、31 項 SC、120 個驗收情境。

### 檔案變動

```text
backend/src/hbof/bazi/domain/{pillars,models,codes,chart}.py       # 柱空亡、新列舉
backend/src/hbof/bazi/domain/{shensha.py,tables/shensha.py}        # 十項神煞與合併規則
backend/src/hbof/bazi/domain/{settings,rule_version}.py            # 預設 extended、1.3.0、2.7.0
backend/src/hbof/bazi/api/schemas.py
backend/scripts/export_bazi_round15_baseline.py                    # 只改 normalised_response；基準檔不重產
backend/scripts/export_bazi_ui_fixtures.py  frontend/tests/fixtures/…   # 新增四組輸入的命盤並重新匯出（T295a）
backend/tests/{unit,reference,integration,contract}/…              # 見 tasks T284～T290
frontend/src/api/schema.gen.ts                                     # gen:api
frontend/src/components/bazi/{PillarsTable,ShenshaList,ExpertSettings,ComparisonOptions}.vue
frontend/src/components/bazi/schoolSettings.ts  frontend/src/stores/chart.ts   # 預設值
frontend/src/labels/codes.ts
frontend/tests/{component,e2e}/…  frontend/tests/requirements-map.ts
```

### Constitution Check（本輪）

未申請偏離。

| 條款 | Pre | Post | 本輪的落實方式 |
|---|---|---|---|
| I 規格驅動 | ✅ | ✅ | 負責人核准的五項先寫入素材與 spec，再寫計畫與任務；受影響的條文、情境與測試列於 spec 第十九輪與 tasks |
| II 確定性、前端不計算（NON-NEGOTIABLE） | ✅ | ✅ | 新值全由後端查表；頁面只對照名稱。六甲空亡取自既有旬空結果，不在前端拼湊 |
| III 參數化與版本化 | ✅ | ✅ | 飛刃、六厄沿用既有設定；改變預設與查表即升 `1.3.0`，附回歸測試；分歧記於素材 §11.4 與 R-40 |
| IV 可回溯、不確定就明說 | ✅ | ✅ | 每筆附依據、來源組與規則代碼；天官貴人附查無古籍的註記；缺柱時照既有規則標示 |
| V 測試先行（NON-NEGOTIABLE） | ✅ | ✅ | 測試任務在實作前並要求看到 Red；預期值來自素材表與獨立 fixture，不取自程式；第十五輪基準不重產 |
| VI 倫理紅線（NON-NEGOTIABLE） | ✅ | ✅ | 新增的名稱多半傳統上帶負面意涵，一律附中性說明、同樣式、不附後果；古籍中的斷語不引入頁面 |
| VII 隱私（NON-NEGOTIABLE 核心基線） | ✅ | ✅ | 沒有新的輸入欄位；測試只用素材 §18.1、素材與 spec 既有案例及合成命盤 |
| VIII 簡單、單一實作 | ✅ | ✅ | 沿用既有旬空表與三合系合併規則；不新增設定與依賴 |
| 兩道審查關卡 | ✅ | ✅ | T281（設計）、T302（實作），審查者不得是撰寫者 |

### 需要負責人核准的事項

| ID | 事項 | 核准狀態 |
|---|---|---|
| OD-20 | (1) 每柱加自坐與柱空亡（自坐已由第十八輪完成）；(2) 加十項神煞並採草案查法；(3) 神煞集合預設改為擴充集，童子煞仍預設關閉；(4) 天官貴人採通行表、庚取亥，文件寫明丁以後查無古籍列表；(5) 改名「落在本柱（不算命中）」與「落空亡」 | ✅ 專案負責人核准（2026-12-25，原文「照建議」） |
| OD-21 | 勾絞煞一律稱「勾絞煞」，不依性別分勾、絞（FR-048 不變） | ✅ 專案負責人核准（2026-12-25，T283） |
| OD-22 | 六甲空亡只取日柱旬，不列年柱旬 | ✅ 專案負責人核准（2026-12-25，T283） |
| OD-23 | 福星、太極、天官貴人固定年干與日干都查，不受「三合系神煞基準」設定影響；同柱合併標「年日同見」 | ✅ 專案負責人核准（2026-12-25，T283） |
| OD-24 | 新的代碼：十個神煞代碼、`year_stem` 基準、兩個來源組、三個口徑註記、飛刃三個規則代碼（data-model 規定新變體須經負責人定案） | ✅ 專案負責人核准（2026-12-25，T283） |
| OD-25 | 名稱衝突的改字延伸到流派細項、進階資料與版本摘要，例如「神煞自坐」→「神煞落在本柱」、「計入自坐」→「計入命中」；全部文字見 [ui-content.md](./contracts/ui-content.md) §8「改字一覽」 | ✅ 專案負責人核准（2026-12-25，T283） |
| OD-26 | 紅艷煞的戊、壬兩干：已核准的草案依《神峰通考》與通行寫法作戊辰、壬子；草案核准後才查到《三命通會》卷三作戊子、壬巳。建議維持草案（通行寫法），文件註明差異 | ✅ 專案負責人核准（2026-12-25，T283） |
| OD-27 | 與第十八輪已核准內容的三處調整：(1) 柱空亡放在預設收合的細項內，不照草案「直接顯示」（依第十八輪 OD-17）；(2) FR-080 與 ui-content 的「神煞自坐」由「落在本柱」取代；(3) 第十八輪「建議不做」的各柱空亡改為要做，以「落空亡」「柱空亡」兩個名稱避免混淆 | ✅ 專案負責人核准（2026-12-25，T283） |
| OD-28 | 同一柱已有同一神煞的命中時，頁面不再列為「落在本柱（不算命中）」；後端輸出不變（實作審查 CODE-001；FR-086） | ✅ 專案負責人核准（2026-12-25，原文「按照建議」） |
| OD-29 | 追認 `a8bfe27` 的名詞說明與固定說明：補 FR-088、FR-074、US10 #10，全部文字列入 [ui-content.md](./contracts/ui-content.md) §9（實作審查 CODE-003） | ✅ 專案負責人核准（2026-12-25，原文「按照建議」） |

### 風險

| 風險 | 緩解 |
|---|---|
| 預設改變使許多既有測試的預期不同 | 驗證核心集的測試明確指定 `core`、斷言不放寬；逐處記錄，審查時核對 |
| 細項多一列、神煞變多，360 px 版面過長或溢出 | E2E 檢查全部四柱表不需水平捲動、字不超出格子；實際看過截圖 |
| 負面名稱變多，使用者可能不安 | 神煞列預設收合，不在第一眼；FR-065 中性說明隨神煞顯示；內容掃描在預設設定、全部展開後執行 |
| 德秀貴人幾乎每張盤都有 | 屬採用的讀法（spec Assumptions），名詞說明不說它稀有或特別 |
| 「自坐」同時指兩件事 | 頁面只留一個意思（FR-086）；程式內的 `SelfSeatFlag` 不改名，於 data-model 註明 |

## 第二十輪增補（plan v1.6.0，2026-12-25）

**狀態**　獨立設計審查已通過（PASS WITH WARNINGS，問題均已修正；T308、T309），專案負責人 2026-12-25 核准（T310）；已實作並合併（PR #12）。基準 commit：`216e273`（`main` 的 PR #11）。依據：spec 第二十輪、八字素材 `2.7.1`。

**由來**　分支 `002-round18-pillar-shensha` 最後一筆 `85da153` 是未經審查的半成品，自編 OD-17～OD-25。其中 OD-17～OD-22 的內容已由第十九輪完成，OD-23～OD-25 沒有採用（tasks 第十九輪紀錄）。專案負責人 2026-12-25 要求把這個分支剩下的內容做完、合併，再刪除分支。對照：

| 半成品的編號 | 內容 | 本輪 |
|---|---|---|
| 自編 OD-23 | 沒有出現的十神不標藏而不透 | OD-30（FR-014） |
| 自編 OD-24 | 幾點幾分移到出生時間下方 | OD-31（FR-056、FR-076、FR-077） |
| 自編 OD-25 | 頁面呈現七項 | OD-32、OD-33（FR-088～FR-091）；流年快速選年已由第十八輪完成（FR-083），不重做 |

半成品對這三項只改了文件、後端一行與測試，頁面沒有寫。本輪不沿用它的程式與測試，只取提案內容，並改寫三處（spec 第二十輪）。

半成品的文件把自編的 OD-17～OD-25 都標為「專案負責人核准（2026-12-25）」；第十九輪的紀錄則寫 OD-23～OD-25 沒有經專案負責人確認，核准第十九輪時也寫明這三項不列入（T283）。由文件無法判斷何者正確，所以不當作已核准，於 T310 請專案負責人決定。專案負責人選擇照本輪的設計做，造別不附生肖。

### 摘要

- **後端**：`is_hidden_only` 改為「有出現而沒有透干」；八字規則版本 `1.3.0` → `1.4.0`，素材 `2.7.0` → `2.7.1`。沒有新欄位、新設定或新代碼。
- **表單**：幾點幾分由對照選項移到出生時間選單之下，預設收合；對照選項只剩四題。
- **命盤**：選了大運就列出該步與原局的事件；事件改成「天干相沖：大運甲、年干庚」的寫法；四柱表大字用五行色，大運、流年欄標五行、陰陽與年份；造別寫年干陰陽；五行標出日主；沒有出現的十神淡化；通根另列一欄；閘門加名稱；關係名詞補沖、刑、害、破。
- **不變**：依賴清單、設定 20 項、001 的程式與規則版本、請求與回應的欄位、其餘所有命盤數值、第十八輪的收合方式。

設計決策見 research R-42～R-44；全部文字見 [contracts/ui-content.md](./contracts/ui-content.md) §10；表單見 [contracts/ui-easy-input.md](./contracts/ui-easy-input.md) §3、§6。需求總數：91 項 FR、32 項 SC、124 個驗收情境。

### 檔案變動

```text
backend/src/hbof/bazi/domain/{structure,rule_version}.py           # 藏而不透、1.4.0、2.7.1
backend/scripts/export_bazi_round15_baseline.py                    # 只改 normalised_response；基準檔不重產
backend/tests/{unit,reference,integration,contract}/…              # 見 tasks T311～T315
frontend/tests/fixtures/…                                          # 28 份重新匯出，輸入不變
frontend/src/api/schema.gen.ts                                     # gen:api
frontend/src/labels/{codes,index}.ts                               # 五行與陰陽對照、閘門名稱
frontend/src/components/bazi/{eventText.ts,ExactClock.vue}         # 新增
frontend/src/components/bazi/{DayunTimeline,LiunianViewer,PillarsTable,BirthSummary,FiveElementDistribution}.vue
frontend/src/components/bazi/{TenGodCounts,TenGodStatusTable,CongEvaluation,HuaqiEvaluation,RelationsList}.vue
frontend/src/components/bazi/{ChartSections,ChartView,BirthForm,ComparisonOptions,PartialNotice}.vue
frontend/src/components/bazi/luckSelection.ts                      # 欄標頭的年份
frontend/tests/{component,e2e}/…  frontend/tests/requirements-map.ts
specs/002-bazi-chart/reviews/…                                     # 移入舊分支的兩份審查報告（T332）
```

### Constitution Check（本輪）

未申請偏離。

| 條款 | Pre | Post | 本輪的落實方式 |
|---|---|---|---|
| I 規格驅動 | ✅ | ✅ | 半成品的提案先寫成 spec、合約與任務，審查並核准後才實作；受影響的條文、情境與測試列於 spec 第二十輪與 tasks |
| II 確定性、前端不計算（NON-NEGOTIABLE） | ✅ | ✅ | 事件、通根、閘門狀態、日主與年份全部取自回應。前端新增的只有干支五行與陰陽的固定名稱對照，並以後端的值核對 |
| III 參數化與版本化 | ✅ | ✅ | 改變既有輸出值即升 `1.4.0`，附回歸測試；沒有新的流派分歧 |
| IV 可回溯、不確定就明說 | ✅ | ✅ | 缺柱時大運事件寫明只依已知的柱；交運年只知範圍時寫「約」；年柱無法判定時造別不寫陰陽 |
| V 測試先行（NON-NEGOTIABLE） | ✅ | ✅ | 測試任務在實作前並要求看到 Red；預期值來自 spec、素材與手推，不取自程式；第十五輪基準不重產 |
| VI 倫理紅線（NON-NEGOTIABLE） | ✅ | ✅ | 新增文字只說明是什麼，不寫吉凶、強弱或建議；沖、刑、害、破與五行比例都附中性說明；內容掃描涵蓋新文字 |
| VII 隱私（NON-NEGOTIABLE 核心基線） | ✅ | ✅ | 沒有新的輸入欄位；幾點幾分仍只在頁面記憶體；測試只用素材 §18.1、spec 既有案例與合成命盤 |
| VIII 簡單、單一實作 | ✅ | ✅ | 大運與流年共用一份事件寫法；不新增設定、依賴、端點或欄位 |
| 兩道審查關卡 | ✅ | ✅ | T308（設計）、T331（實作），審查者不得是撰寫者 |

### 需要負責人核准的事項

| ID | 事項 | 核准狀態 |
|---|---|---|
| OD-30 | 十神沒有出現時，後端不再標為藏而不透；素材 §7.2 補一句明文，升 `2.7.1`，八字規則版本升 `1.4.0` | ✅ 專案負責人核准（2026-12-25，T310） |
| OD-31 | 幾點幾分由對照選項移到出生時間選單之下，用預設收合的一行「知道幾點幾分？（選填）」；對照選項只剩四題（只改位置與相關的兩句話；第十七輪的欄位、送出與清除規則不變） | ✅ 專案負責人核准（2026-12-25，T310） |
| OD-32 | 大運與流年：選了大運就列出該步與原局的事件；事件改用「天干相沖：大運甲、年干庚」的寫法；流年明細加一句年份說明，**補上「立春前仍屬前一年的干支」**。四柱表與基本資料：大字用五行色，大運、流年欄標五行、陰陽與年份；造別寫年干陰陽，**不附生肖**。五行與十神：標出日主、淡化沒有出現的十神、列出通根，**沒有出現的寫「—」**。粗體是和半成品提案不同的三處；半成品的提案是造別附生肖（例如「陽男（乾造）・肖馬」） | ✅ 專案負責人核准（2026-12-25，T310） |
| OD-33 | 固定文字：從格七道、化氣八道閘門的名稱；「合、會與虛拱的差別」改名「干支關係名詞說明」並加六則；「行運伏吟」的說明加上大運；「神煞」的說明加一句德秀貴人多數命盤都會出現（提案寫的是一整類項目，只有德秀貴人驗證過）；五行比例與流年年份的說明。全部見 ui-content.md §8～§10 | ✅ 專案負責人核准（2026-12-25，T310） |

### 風險

| 風險 | 緩解 |
|---|---|
| 還原舊值的步驟蓋掉實際錯誤，基準比對失去意義 | 先檢查原始回應，再還原比對；兩步都有植入錯誤的測試（R-42） |
| 事件寫法改變，既有流年測試大量改寫 | 只改文字，事件的筆數、次序與所屬斷言保留；逐處記錄，審查時核對 |
| 大運事件多，大運區塊變長 | 整個區塊預設收合；事件沿用流年的條列樣式，不另加說明；實際看過截圖 |
| 360 px 的大運、流年欄加上五行與年份後放不下 | 年份可換行、字級較小；E2E 檢查不需水平捲動、字不超出格子 |
| 五行色加到大字後，只靠顏色傳達 | 每個字旁邊一律有「陽金」等文字；對比已在各底色驗證，E2E 的無障礙掃描再查一次 |
| 使用者以為幾點幾分必填 | 預設收合、標題寫「選填」，沒有填也能送出；初始畫面仍是四組欄位 |
| 003 的分支同時修改頁面檔案 | 本輪不動 `BaziPage.vue`、`main.ts` 與 `playwright.config.ts`；合併後由 003 併入 `main` |

## 第二十一輪增補（plan v1.7.0，2026-12-26）

**狀態**　獨立設計審查（T338）與合併前的獨立審查（T346）都已通過，問題均已處理；專案負責人 2026-12-27 核准做法與合併（T347；PR #14）。基準 commit：`dc832db`（`main` 的 PR #13）。依據：spec 第二十一輪。

**由來**　第二十輪的驗證報告 §16.4 留下三個沒處理的小問題。專案負責人 2026-12-26 看過說明後要求一起處理（原文「3個問題憶起處理吧」）。專案負責人看到的說明只有三個問題，沒有做法。FR-060、FR-067、FR-076 的新條文就是「不再有這三個問題」，依這次的要求寫入；怎麼做到（OD-34～OD-36）是本輪的設計，先在分支上實作，合併前連同實際畫面請專案負責人確認，不接受就在同一個分支修改（SPEC21-007）。

### 摘要

- **已填的時刻**：`ExactClock.vue` 收合時，在標題旁寫「已填 14:35」。
- **逐列同高**：新增 `useEqualRows.ts`，由 `CandidateCharts.vue` 使用。左右並列時，把兩張四柱表的同名列設成一樣高。
- **放大文字不切字**：資料格裡的日期時間與設定名稱，放不下才換行；大運的欄寬跟著字級變。流年未定段的起訖時刻也改為放不下才換行，整頁不再左右捲動（FR-068；實作審查 QA21-002，改前就有）。
- **日期不從中間斷開**：寫在文字裡的日期時間都用同一個類別 `instant`，放得下就寫在一行，放不下才斷在日期與時刻之間。包含原本會拆開日期的三處：候選命盤的說明句、命宮的節氣標題、歸屬已確定的流年時段（CODE21-002，改前就有）。
- **不變**：後端、契約、型別、頁面 fixture、依賴、設定、送出的內容，以及平常字級下的版面。例外有四個：
  - 左右並列時，四柱表較矮的列會補高，下方的內容跟著下移，細項收合時也是。
  - 選了「另外標出整數歲」時，「（整歲簡法，只作標籤）」在少數寬度不再從中間斷開（驗證報告 §17.4）。
  - 上面三處的日期原本會被拆開的寬度，改成整個移到下一行。命宮的節氣標題另外在 Windows 的 389～396 px 由一行變成兩行，斷在括號前（驗證報告 §17.4）。
  - 在 Linux，資料格最窄時放不下較寬的日期時間，原本蓋到格線，現在換行（R-45）。

量測與取捨見 research R-45；要求寫在 [contracts/ui-easy-input.md](./contracts/ui-easy-input.md) §3 與 [contracts/ui-partial-candidates.md](./contracts/ui-partial-candidates.md) §6。需求總數：91 項 FR、33 項 SC、127 個驗收情境。

### 檔案變動

```text
frontend/src/components/bazi/ExactClock.vue                        # 已填的時刻
frontend/src/components/bazi/useEqualRows.ts                       # 新增：量測並設定列高
frontend/src/components/bazi/CandidateCharts.vue                   # 使用它；說明句的日期時間
frontend/src/components/bazi/ChartSections.vue                     # 「全部展開」「全部收起」捲動之前先調整列高
frontend/src/components/bazi/{DayunTimeline,BirthSummary,RangeText,VersionSummary}.vue
frontend/src/components/bazi/{LiunianViewer,AuxiliaryPillars}.vue  # 流年的起訖時刻；命宮標題的日期時間
frontend/src/styles/ink.css                                        # 日期時間與資料格的換行、寬度上限
frontend/vite.config.ts  frontend/tests/component/setup.ts         # jsdom 沒有 ResizeObserver，測試時補上空的
frontend/tests/{component,e2e}/…  frontend/tests/requirements-map.ts
```

### Constitution Check（本輪）

未申請偏離。

| 條款 | Pre | Post | 本輪的落實方式 |
|---|---|---|---|
| I 規格驅動 | ✅ | ✅ | 三項依專案負責人 2026-12-26 的要求寫成 spec、合約與任務，獨立審查後才實作；做法在合併前確認（T347） |
| II 確定性、前端不計算（NON-NEGOTIABLE） | ✅ | ✅ | 不改任何命盤數值；量的是列高，不是命理資料 |
| III 參數化與版本化 | ✅ | ✅ | 沒有規則變動，不升版 |
| IV 可回溯、不確定就明說 | ✅ | ✅ | 「無法判定」與原因的寫法不變 |
| V 測試先行（NON-NEGOTIABLE） | ✅ | ✅ | 三項都先有失敗的測試；期望值來自情境，不由程式產生 |
| VI 倫理紅線（NON-NEGOTIABLE） | ✅ | ✅ | 新增的文字只有「已填」與使用者自己填的時刻 |
| VII 隱私（NON-NEGOTIABLE 核心基線） | ✅ | ✅ | 已填的時刻只多顯示在原本的表單裡；除了送往命盤端點的請求本文（FR-069，沒有改變），不寫進網址、儲存空間、日誌或其他請求。測試只用合成的時刻 |
| VIII 簡單、單一實作 | ✅ | ✅ | 不加依賴與設定；日期時間的換行規則只寫一份 |
| 兩道審查關卡 | ✅ | ✅ | T338（設計）、T346（實作），審查者不得是撰寫者 |

### 需要負責人核准的事項

| ID | 事項 | 核准狀態 |
|---|---|---|
| OD-34 | 幾點幾分收合時，標題旁寫「已填 14:35」（24 小時制）；展開時不寫 | 2026-12-26 要求處理；2026-12-27 核准做法（T347） |
| OD-35 | 左右並列時，兩張四柱表的同名列一樣高，矮的那一列在文字下方留白，細項收合時也是；依序排列時不變 | 同上 |
| OD-36 | 日期時間、年齡與設定名稱，一整行（資料格則是整格）放不下時才換行；日期時間斷在日期與時刻之間。平常字級時，和以前不同的地方只有「不變」一項列出的例外 | 同上 |

### 風險

| 風險 | 緩解 |
|---|---|
| 設定列高又觸發量測，反覆不停 | 每次先清掉再量，結果相同就不再變；測試確認列高停下來後不再變 |
| 內容變矮後（收起細項、關掉兩欄、文字縮回），表格留著原來的高度 | 只撐高較矮的列，較高的那一列維持自然高度，變矮時才偵測得到（R-45）；測試比對變矮後的表高 |
| 列高晚一步才調整，「全部收起」後按鈕被推到固定的標題底下 | 捲動之前先調整一次（R-45）；既有的 `content.spec.ts` 會檢查 |
| 改到共用的資料格樣式，影響其他區塊 | 改前與改後的建置，在 40 種命盤、19 種寬度、兩種系統逐一比對每個區塊與每行文字的位置 |
| 各系統的字寬不同，在一種系統量到的結果到另一種不成立 | 測試當場量字寬，只檢查「放得下就寫在一行」；CI 在 Linux 執行，本機在 Windows 與 Linux 都執行 |
| 003 的分支同時修改頁面 | 不動 003 改過的檔案（`BaziPage.vue`、`main.ts`、`playwright.config.ts` 等）；合併後由 003 併入 `main` |

## 第二十二輪增補（plan v1.8.0，2026-12-28）

**狀態**　獨立設計審查 PASS WITH WARNINGS，沒有阻擋項，8 項問題均已修正（T348）；實作完成，獨立審查 PASS（T355）；2026-12-29 核准合併（T356），同日合併（PR #16，CI 全部通過）。基準 commit：`be02beb`（`main` 的 PR #14）。依據：spec 第二十二輪、八字素材 `2.9.0`。

**由來**　核對《三命通會》神煞時發現血刃的預設和書上不同。主對話原本建議和其他神煞修訂一起處理；專案負責人 2026-12-28 答覆「改了吧 不然又要拖」，所以單獨先做。

### 摘要

- **後端**：`xueren_method` 的預設由 `month_branch_common` 改為 `year_branch_xingxue`。查法、對照表、註記代碼與規則代碼都已存在，不改。八字規則版本 `1.4.0` → `1.5.0`，素材 `2.7.1` → `2.9.0`。
- **前端**：`schoolSettings.ts` 的預設同步；「流派細項」的選項改為「年柱／月柱」，預設在前，和其他設定一致。
- **不變**：API 欄位、列舉、錯誤碼、其他設定，以及血刃以外的神煞。明確傳入 `month_branch_common` 時，命盤內容與 `1.4.0` 相同（版本欄位除外）。年柱無法判定的部分命盤，血刃改為不查（R-46）。

取捨見 research R-46。需求總數不變：91 項 FR、33 項 SC、127 個驗收情境。

### 檔案變動

```text
backend/src/hbof/bazi/domain/{settings,rule_version}.py            # 預設、1.5.0、2.9.0
backend/tests/{unit,contract,integration,reference}/…              # 預設、版本、US2 情境 9、12～14
frontend/src/components/bazi/{schoolSettings.ts,ExpertSettings.vue}
frontend/src/api/schema.gen.ts                                     # 以 gen:api 產生，只有兩處說明不同
frontend/tests/fixtures/*.json                                     # 由匯出腳本重新產生
frontend/tests/{component,e2e}/…
specs/002-bazi-chart/contracts/openapi.json                        # 手寫契約；兩處說明已在設計階段改好
```

### Constitution Check（本輪）

未申請偏離。

| 條款 | Pre | Post | 本輪的落實方式 |
|---|---|---|---|
| I 規格驅動 | ✅ | ✅ | 先改素材、spec、plan 與 tasks，獨立審查後才實作 |
| II 確定性、前端不計算（NON-NEGOTIABLE） | ✅ | ✅ | 神煞只在後端計算；前端只改預設值的常數與選項次序 |
| III 參數化與版本化 | ✅ | ✅ | 兩種查法都保留為設定；改變預設即升 `1.5.0`，附回歸測試（FR-042） |
| IV 可回溯、不確定就明說 | ✅ | ✅ | 每筆血刃照舊附查法版本與口徑註記 |
| V 測試先行（NON-NEGOTIABLE） | ✅ | ✅ | 先改測試並記錄 Red；預期值取自素材的表與 spec 的情境 |
| VI 倫理紅線（NON-NEGOTIABLE） | ✅ | ✅ | 血刃照 FR-065 附中性說明，不加斷語；書上的斷語不收錄 |
| VII 隱私（NON-NEGOTIABLE 核心基線） | ✅ | ✅ | 沒有新的輸入、儲存或日誌；測試只用素材與合成日期 |
| VIII 簡單、單一實作 | ✅ | ✅ | 不加設定、欄位或依賴 |
| 兩道審查關卡 | ✅ | ✅ | T348（設計）、T355（實作），審查者不得是撰寫者 |

### 需要負責人核准的事項

| ID | 事項 | 核准狀態 |
|---|---|---|
| OD-37 | 血刃的預設由月支通行版改為年支版；素材升 `2.9.0`，八字規則版本升 `1.5.0` | 專案負責人 2026-12-28 要求改；合併：2026-12-29 核准（「可以 等她和病好後 你接著合併」） |

### 風險

| 風險 | 緩解 |
|---|---|
| 血刃的結果和問真、多數網站不同 | 每筆血刃都寫出「年支版（《星學大成》卷三）」；「流派細項」可以改回月柱 |
| 003 的分支也改了素材（`2.8.0`）、`rule_version.py`、`spec.md`、`data-model.md`、`quickstart.md`、`openapi.json`、`python-interface.md`、`schema.gen.ts`、全部 28 份頁面 fixture 與多個八字測試檔，並把神煞交給 AI | 本輪跳過 `2.8.0`，也不動 003 的工作目錄。**合併規則**：後合併的一方把兩邊內容合在一起，素材另取一個比兩邊都新的版本號，並刪掉 2.9.0 紀錄裡「不含 2.8.0」那一句；`python-interface.md` 的 §12 由後合併的一方順延；fixture 與型別重新產生，全部測試重跑。003 的評估題目若用到血刃，也要一起確認。**2026-12-29 已照規則合併**，素材為 `2.10.0`，紀錄見 tasks 第二十三輪 |
| 第十五輪回歸基準的採用設定跟著預設改變 | 比照 R-41：送出時明確帶 `month_branch_common`，基準檔與其中的請求本文不改 |

## 第二十三輪增補（plan v1.9.0，2026-12-28）

**狀態**　首次獨立設計審查 FAIL（P1 一項、P2 九項、P3 四項），修正後複審 PASS WITH WARNINGS（P2 三項、P3 兩項），已再修正（T357）。疊在第二十二輪之上。依據：spec 第二十三輪、[contracts/shensha-notes.json](./contracts/shensha-notes.json)、[contracts/shensha-notes-rules.json](./contracts/shensha-notes-rules.json)、[contracts/ui-content.md](./contracts/ui-content.md) §11。

### 摘要

- **前端**：新增 40 項固定說明與一個元件，放在四柱表細項內的神煞列下方；每項預設收合。
- **後端**：只加一個測試，檢查 40 項文字的紅線；產品程式碼不改。
- **不變**：API、設定、素材與規則版本，以及神煞列、進階資料的神煞清單。

取捨見 research R-47。數量：92 項 FR（新增 FR-092）、34 項 SC（新增 SC-034）、130 個驗收情境（新增 US4 #16～#18）；修改 FR-024、FR-047、FR-055、FR-058、FR-059、FR-065、FR-074、FR-087、SC-021、SC-030。

### 檔案變動

```text
backend/tests/contract/test_shensha_notes_redlines.py  # 讀兩個 JSON，逐句檢查
frontend/src/labels/shenshaNotes.ts                    # 40 項文字與型別
frontend/src/labels/index.ts                           # 匯出
frontend/src/components/bazi/ShenshaNotes.vue          # 新元件
frontend/src/components/bazi/PillarsTable.vue          # 放入新元件
frontend/tests/component/{ShenshaNotes,shenshaNotesText}.spec.ts
frontend/tests/component/PillarsTable.spec.ts
frontend/tests/requirements-map.ts                     # 加上 FR-092
frontend/tests/e2e/flows.spec.ts                       # US4 #16～#18
frontend/tests/e2e/content-scan.spec.ts                # 掃描全部點開的說明（SC-021）
```

### Constitution Check（本輪）

未申請偏離。

| 條款 | Pre | Post | 本輪的落實方式 |
|---|---|---|---|
| I 規格驅動 | ✅ | ✅ | 先改 spec、plan 與 tasks，獨立審查後才實作 |
| II 確定性、前端不計算（NON-NEGOTIABLE） | ✅ | ✅ | 前端只把後端的代碼對應到固定文字，不判斷也不組合 |
| III 參數化與版本化 | ✅ | ✅ | 命盤結果不變，不升版；文字不因設定改變 |
| IV 可回溯、不確定就明說 | ✅ | ✅ | 每項都寫出處；引申、通行與民間說法分開標明 |
| V 測試先行（NON-NEGOTIABLE） | ✅ | ✅ | 先寫文字、元件與 E2E 測試並記錄 Red |
| VI 倫理紅線（NON-NEGOTIABLE） | ✅ | ✅ | 傾向語氣；不寫死亡、疾病、生育、性別斷語、時間預測與付費化解；傳統說法與本站提醒分段；每一段在合併前由後端測試檢查，沒有通過不能合併（T358；R-47、OD-39）。併入 003 後依憲法 3.0.0 重核：神煞說明是固定文字，不依命盤下結論，不是該版開放的解讀；仍在區塊開頭加上固定的免責聲明（OD-40） |
| VII 隱私（NON-NEGOTIABLE 核心基線） | ✅ | ✅ | 沒有新的輸入、儲存、請求或日誌；開合狀態不保存 |
| VIII 簡單、單一實作 | ✅ | ✅ | 用原生 `<details>`；不加依賴、設定或 API 欄位 |
| 兩道審查關卡 | ✅ | ✅ | T357（設計）、T363（實作），審查者不得是撰寫者 |

### 需要負責人核准的事項

| ID | 事項 | 核准狀態 |
|---|---|---|
| OD-38 | 40 項說明的內容；放寬 FR-065，允許固定說明寫出好的與不好的一面；以「點開才顯示」放在四柱表的神煞列下方 | 做法：專案負責人 2026-12-28 同意（「可以 驗證完就接著改規格 用點開才顯示」）。重寫後的內容（JSON 版本 2）與畫面：專案負責人 2026-12-29 看過預覽後同意（「感覺不錯 先這樣吧」）。合併：2026-12-29 核准（「可以 等她和病好後 你接著合併」） |
| OD-39 | 說明是固定文字，不是執行時產生的。以「合併前由後端測試檢查每一段，且頁面文字與檢查過的逐字相同」來符合憲法原則 VI 的「於呈現前經後端程式化紅線檢查」 | 已由憲法 3.0.0 回答：003 於 2026-12-29 先合併，原則 VI 的「系統固定文字」條文適用。文字經負責人核准（OD-38，免責聲明為 OD-40）、有版本號，並由自動化測試逐字核對，所以不必每次由後端檢查 |
| OD-40 | 神煞說明的開頭加上固定的免責聲明：「以下說明僅供參考，不保證結果，也不能代替專業意見。」JSON 版本升為 3，其他文字不變 | 專案負責人 2026-12-29 同意（「都同意」） |

### 風險

| 風險 | 緩解 |
|---|---|
| 讀者把說明當成對自己的斷言 | 區塊開頭寫明只能當輔助、每個人看到的都一樣；每項附中性說明；條件一起寫出 |
| 與 003 的 AI 解讀說法不一致 | 003 規定提到神煞時只附中性說明、不推論後果，兩者不衝突；003 合併後再核對一次用語（T364） |
| JSON 與前端兩份文字日後不同步 | 測試逐字比對 |
| 讀者以為列出來就代表書上的條件成立 | 開頭寫明本站沒有判斷條件；各項用白話寫出條件 |
| 天官貴人的查表與災煞之後會改 | 屆時一併更新該項說明，並補上災煞（第二十四輪處理） |

## 第二十四輪增補（plan v1.10.0，2026-12-29）

**狀態**　設計已通過獨立審查（T366），由專案負責人於 2026-12-29 核准（T367）；已實作並通過獨立審查（T375），2026-12-30 核准合併（T376）。基準 commit：`7e6832b`（`main` 的 PR #16）。依據：spec 第二十四輪、八字素材 `2.11.0`、[drafts/round22-shensha-revision.md](./drafts/round22-shensha-revision.md)。

**由來**　和其他網站的神煞清單比對時，發現天官貴人有四個天干和古籍不同，也少了災煞。專案負責人 2026-12-27 同意兩項都改，並要求等 003 合併後再做；2026-12-29 開始。

### 摘要

- **後端**：天官貴人的表改四格，註記代碼改為兩個；三合系的擴充項目加上災煞。八字規則版本 `1.5.0` → `1.6.0`，素材 `2.10.0` → `2.11.0`。
- **前端**：神煞名稱、註記文字、一處設定說明，以及說明文字（JSON 版本 3 → 4：新增災煞、改寫天官貴人的四段）。沒有版面或元件的改動。
- **003**：`explain/domain/labels.py` 加上災煞的名稱。指示文字、紅線規則與檢查邏輯不改；但提示詞附的名詞清單由這份名稱產生，會多一行，所以四個提示詞版本代碼跟著改變（OD-45）。
- **不變**：設定、錯誤碼、其他欄位、其他神煞，以及核心集。

取捨見 research R-48。數量：93 項 FR（新增 FR-093）、35 項 SC（新增 SC-035）、132 個驗收情境（新增 US2 #19、#20）。

### 檔案變動

```text
backend/src/hbof/bazi/domain/{codes,shensha,rule_version}.py
backend/src/hbof/bazi/domain/tables/shensha.py
backend/src/hbof/explain/domain/labels.py               # 災煞的名稱
backend/tests/{unit,contract,integration,reference}/…   # 全表、情境、註記、版本、說明的紅線、003 的簡寫與提示詞版本
backend/scripts/export_bazi_round15_baseline.py         # 只改比對前移除的清單；基準 JSON 不動
frontend/src/labels/{codes,shenshaNotes}.ts
frontend/src/components/bazi/ExpertSettings.vue         # 「含六厄」改「含六厄、災煞」
frontend/src/api/schema.gen.ts                          # 以 gen:api 產生
frontend/tests/fixtures/bazi-*.json                     # 由匯出腳本重新產生
frontend/tests/fixtures/explain/facts.json              # 名詞清單手動加一項（匯出腳本不產生這一份）
frontend/tests/panicWords.ts                             # 恐慌用語掃描的共用函式
frontend/tests/requirements-map.ts                       # 補上災煞與 FR-093
frontend/tests/{component,e2e}/…
specs/002-bazi-chart/contracts/{openapi,shensha-notes,shensha-notes-rules}.json
```

### Constitution Check（本輪；憲法 3.0.0）

未申請偏離。

| 條款 | Pre | Post | 本輪的落實方式 |
|---|---|---|---|
| I 規格驅動 | ✅ | ✅ | 先改素材、spec、plan 與 tasks，獨立審查與核准後才實作 |
| II 確定性、前端不計算（NON-NEGOTIABLE） | ✅ | ✅ | 只在後端查表；前端只對應名稱與文字 |
| III 參數化與版本化 | ✅ | ✅ | 災煞沿用既有的三合系設定；改變查表即升 `1.6.0`，附回歸測試（FR-042） |
| IV 可回溯、不確定就明說 | ✅ | ✅ | 每筆附基準、來源組與規則代碼；戊的異說寫成註記；沒有對過影印本也寫明 |
| V 測試先行（NON-NEGOTIABLE） | ✅ | ✅ | 先寫測試並記錄 Red；預期值取自素材的表與 spec 的情境 |
| VI 倫理紅線（NON-NEGOTIABLE） | ✅ | ✅ | 災煞照 FR-065 附中性說明，樣式不特別；說明不寫死亡、疾病與時間，寫明不能判斷身體狀況或何時受傷；文字經負責人核准、有版本號，由自動化測試逐字核對並跑紅線檢查 |
| VII 隱私（NON-NEGOTIABLE 核心基線） | ✅ | ✅ | 沒有新的輸入、儲存、請求或日誌；測試只用素材與合成日期 |
| VIII 簡單、單一實作 | ✅ | ✅ | 災煞和六厄共用同一段查法；不加設定、欄位或依賴 |
| 兩道審查關卡 | ✅ | ✅ | T366（設計）、T375（實作），審查者不得是撰寫者 |

### 需要負責人核准的事項

| ID | 事項 | 核准狀態 |
|---|---|---|
| OD-41 | 天官貴人的丁、己、壬改為寅、戌、酉，依《五行精紀》與《三命通會》 | 專案負責人 2026-12-27 同意（「可以 等003處理好 就處理這個」） |
| OD-42 | 天官貴人的戊取卯，並註明古籍歌訣作丑 | 專案負責人 2026-12-27 同意（看過兩種說法後答覆「好」） |
| OD-43 | 新增災煞，放在擴充集（預設就會查，查到才顯示），和六厄相同 | 新增：2026-12-27 同意；放在擴充集：專案負責人 2026-12-29 核准（「同意」） |
| OD-44 | 兩則口徑註記的文字、災煞的六段說明、天官貴人四段的改寫（JSON 版本 4） | 專案負責人 2026-12-29 核准（看過全文後答覆「同意」） |
| OD-45 | 加上「災煞」後，003 的提示詞多一行名稱、版本代碼改變；現在不重跑付費評估，記錄差異，併入 003 下一次付費評估 | 專案負責人 2026-12-29 核准（「同意」） |

### 風險

| 風險 | 緩解 |
|---|---|
| 天官貴人的結果和採通行表的網站不同 | 不同的四干都附註記，寫明依據與異說 |
| 使用者看到「災煞」而擔心 | 名稱照傳統；樣式和其他神煞相同；說明寫出好壞兩面與條件，並寫明不能判斷何時受傷 |
| 放行「災煞」時把「災」字的檢查一起放鬆 | 說明逐句列例外；頁面掃描只放行整段文字恰為「災煞」的名稱與寫出篇名的那一句，不做全文取代；另有測試確認「災煞臨門」這類敘述與「災」的其他用法仍被抓到 |
| 003 正在另一個工作目錄開發 | 只改 `labels.py` 一行、`facts.json` 的名詞清單與測試，不動 003 的工作目錄。003 的後續分支（`003-explain-the-years`，不是已合併的 PR #15）預定先合併；合併後本分支併入 `main`，重新產生型別與 fixture，並重算 003 的提示詞版本代碼（T374）；合併前告知並重跑 `explain` 的全部測試 |
| 003 的評估題目用到的事實改變 | T374 比對 21 張評估命盤交給 AI 的神煞差異並記錄；不執行付費的 AI 測試，除非專案負責人另外同意 |

## 第二十五輪增補（plan v1.11.0，2026-12-30）

**狀態**　畫面由專案負責人於 2026-12-30 核准；設計審查 PASS WITH WARNINGS，已修正（T377）；已實作，實作審查 PASS（T380）；專案負責人 2026-12-30 核准合併（「可以 審查完沒問題就推送合併」）；偏離與三句文字（OD-48）的告知經過見 tasks T381。基準 commit：`32f99f4`（同一分支的第二十四輪）。依據：spec 第二十五輪、[contracts/ui-content.md](./contracts/ui-content.md) §12。

**由來**　專案負責人看過第二十四輪的畫面後要求：「擴充的字眼不要 然後大運跟流年另外放吧」。

### 摘要

- **前端**：新元件 `CurrentLuck.vue`；四柱表刪去大運、流年兩欄與開關；神煞格併成一串；四處用語改字。
- **不變**：後端、契約、型別、fixture、規則版本、素材版本、送出的內容，以及大運與流年的選擇規則。

取捨見 research R-49。數量不變：93 項 FR、35 項 SC、132 個驗收情境。

### 檔案變動

```text
frontend/src/components/bazi/CurrentLuck.vue            # 新增
frontend/src/components/bazi/PillarsTable.vue           # 刪兩欄與開關；神煞格一串
frontend/src/components/bazi/ChartSections.vue          # 放進新元件
frontend/src/components/bazi/CandidateCharts.vue        # 並列時共用 15 列
frontend/src/components/bazi/ComparisonOptions.vue      # 「多列一些」的說明改字
frontend/src/components/bazi/ShenshaList.vue            # 兩組的標題與空清單
frontend/src/components/bazi/{luckSelection.ts,DayunTimeline.vue}  # 只改註解
frontend/src/stores/viewPrefs.ts                        # 取消 showLuckColumns
frontend/src/labels/codes.ts                            # 神煞集合的名稱
frontend/tests/{component,e2e}/…、frontend/tests/requirements-map.ts
```

### Constitution Check（本輪；憲法 3.0.0）

申請一項偏離：原則 I 與流程關卡 3(a) 的先後次序，見 Complexity Tracking。這兩項不是 `NON-NEGOTIABLE`。

| 條款 | Pre | Post | 本輪的落實方式 |
|---|---|---|---|
| I 規格驅動 | ⚠️ | ⚠️ | 主對話先改實際頁面給負責人看，之後才補規格並送獨立審查；列為偏離，合併前補齊 |
| II 確定性、前端不計算（NON-NEGOTIABLE） | ✅ | ✅ | 只搬移既有的值；大運、流年沒有的項目不列，也不推算 |
| III 參數化與版本化 | ✅ | ✅ | 沒有規則或設定改變，不升版 |
| IV 可回溯、不確定就明說 | ✅ | ✅ | 童限、此年換運、歸屬未定等照樣寫明 |
| V 測試先行（NON-NEGOTIABLE） | ✅ | ✅ | 本輪不涉及核心領域、演算法、安全防護或 API 契約；新測試寫在頁面程式之後，套在改版前的程式上執行並記錄失敗 |
| VI 倫理紅線（NON-NEGOTIABLE） | ✅ | ✅ | 神煞的中性說明、樣式一致與說明文字不變 |
| VII 隱私（NON-NEGOTIABLE 核心基線） | ✅ | ✅ | 沒有新的輸入、儲存或請求 |
| VIII 簡單、單一實作 | ✅ | ✅ | 沿用同一份選擇結果；少一個開關與偏好 |
| 兩道審查關卡 | ⚠️ | ⚠️ | T377（設計）晚於頁面程式，見偏離；T380（實作）在合併前。審查者不得是撰寫者 |

### 需要負責人核准的事項

| ID | 事項 | 核准狀態 |
|---|---|---|
| OD-46 | 大運、流年移出四柱表，在下方自成一塊「當步大運與流年」；取消「顯示大運與流年」的開關 | 專案負責人 2026-12-30 要求，看過改版前後的截圖與說明後核准（「可以畫面 這樣ok」） |
| OD-47 | 頁面不寫「擴充」；進階資料改稱「常用的神煞」「其他神煞」，採用設定改用「只列常用的」「多列一些」 | 四柱表看過截圖；進階資料與採用設定的用語由文字說明告知，截圖沒有拍到。同一答覆核准 |
| OD-48 | 設計審查後改的三句：新區塊下方的說明、名詞說明的德秀貴人、對照選項「多列一些」的說明 | 2026-12-30 核准合併時一併處理，經過見 tasks T381 |

### 風險

| 風險 | 緩解 |
|---|---|
| 並列的候選命盤多一塊，各區塊錯開 | 共用列數改為 15；只有一張有這一塊時由四柱表補滿；E2E 比對各區塊的上緣 |
| 原本對兩欄的檢查跟著消失 | 逐條搬到新元件，值不變；刪除的測試逐項寫明原因 |
| 003 的分支也改到同一批檔案 | 003 先合併（PR #18），併入本分支沒有衝突，也沒有改到同一個檔案 |

## 第二十六輪增補（plan v1.12.0，2027-01-01）

**狀態**　獨立設計審查 PASS WITH WARNINGS（T382，`reviews/20270101-round26-spec-review.md`），已修正；專案負責人已於 2027-01-01 核准（T383）。基準 commit：`76155cb`（`main` 的 PR #21）。依據：spec 第二十六輪、八字素材 `2.11.0` §12.1（不改版）、[contracts/ui-content.md](./contracts/ui-content.md) §13。

**由來**　專案負責人 2026-12-27 同意八字頁先只列四項事實，不寫「身強」「身弱」，排在 003 與神煞修訂之後；兩者都已合併，2027-01-01 開始。

### 摘要

- **前端**：新元件 `DayMasterSupport.vue`，放在「大運與流年」之後，預設收合；`labels/codes.ts` 加兩張固定對照表。
- **不變**：後端、契約、型別、fixture、規則版本 `1.6.0`、素材版本 `2.11.0`、送出的內容，以及 003 的提示詞與檢查。

取捨見 research R-50。數量：94 項 FR（新增 FR-094）、36 項 SC（新增 SC-036）、135 個驗收情境（新增 US10 #13～#15）。

### 檔案變動

```text
frontend/src/components/bazi/DayMasterSupport.vue       # 新增
frontend/src/components/bazi/ChartSections.vue          # 放進新區塊
frontend/src/components/bazi/foldNotes.ts               # 新區塊的未定提示
frontend/src/components/bazi/CandidateCharts.vue        # 並列時共用 16 列
frontend/src/stores/viewPrefs.ts                        # 區塊名加上 support
frontend/src/labels/codes.ts                            # 月令狀態與十神的分組
frontend/tests/{component,e2e}/…、frontend/tests/requirements-map.ts
```

### Constitution Check（本輪；憲法 3.0.0）

未申請偏離。

| 條款 | Pre | Post | 本輪的落實方式 |
|---|---|---|---|
| I 規格驅動 | ✅ | ✅ | 先寫 spec、plan 與 tasks，獨立審查與核准後才實作；示意畫面只在暫存區，沒有改產品程式 |
| II 確定性、前端不計算（NON-NEGOTIABLE） | ✅ | ✅ | 值都取自後端既有欄位；頁面只有兩張代碼對照表，不由干支推算 |
| III 參數化與版本化 | ✅ | ✅ | 沒有規則、權重或設定改變，不升版；藏干順序等設定照後端結果呈現 |
| IV 可回溯、不確定就明說 | ✅ | ✅ | 每一項都寫出柱位、干支與依據；缺柱與無法判定照樣寫明；寫明沒有計入合、沖 |
| V 測試先行（NON-NEGOTIABLE） | ✅ | ✅ | 測試先寫並記錄失敗（T386），預期值以字面量寫；不涉及核心演算法、安全防護或契約 |
| VI 倫理紅線（NON-NEGOTIABLE） | ✅ | ✅ | 只列事實，沒有吉凶、預測或保證；寫明多寡不代表好壞 |
| VII 隱私（NON-NEGOTIABLE 核心基線） | ✅ | ✅ | 沒有新的輸入、儲存或請求；測試只用合成與素材案例 |
| VIII 簡單、單一實作 | ✅ | ✅ | 不加後端欄位；沿用既有的收合區塊、缺柱註記與名詞說明 |
| 兩道審查關卡 | ✅ | ✅ | T382（設計）、T389（實作），審查者不得是撰寫者 |

### 需要負責人核准的事項

| ID | 事項 | 核准狀態 |
|---|---|---|
| OD-49 | 四項事實放在命盤頁，在「大運與流年」之後自成一個收合區塊，標題「日主有哪些支撐」 | 四項內容：2026-12-27 同意（「可以 等003和神煞做完再改」）。位置與標題：2027-01-01 核准 |
| OD-50 | 每一項寫出幾處或幾個，四項不加總；不是幫手的天干也列出；不寫「得令」等術語，也不標強根、弱根 | 2027-01-01 核准 |
| OD-51 | 會顯示的文字：「幫庚金」「不幫庚金」與五種關係句、四項之下的說明、「這四項是什麼？」的五則（全文見 ui-content §13） | 2027-01-01 核准 |

### 風險

| 風險 | 緩解 |
|---|---|
| 使用者把「不幫」「沒有」讀成不好 | 固定說明寫明多不一定好、少也不一定壞；不用好壞的顏色或圖示 |
| 使用者自己把四項加起來當成強弱 | 不寫總數與「四項中有幾項」；寫明不下結論、沒有計入合與沖 |
| 出生月份寫「不幫」，同一個月支卻列在「地支的根」 | 「出生月份」的名詞說明直接寫明這種情形；spec 的讀法另有例子 |
| 和進階資料「日主與通根」重複 | 那裡保留權重與強弱根，供細查；這裡只寫位置與氣位，兩處取同一個欄位 |
| 並列的候選命盤多一塊，各區塊錯開 | 共用列數改為 16；E2E 比對各區塊的上緣 |
| 003 正在改 `main` | 本輪不動後端與 003 的檔案；合併前先併入最新的 `main` 並重跑測試 |
