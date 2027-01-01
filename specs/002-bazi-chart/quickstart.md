# Quickstart／驗證指南：八字命盤（002-bazi-chart）

**Feature**: `002-bazi-chart` | **Date**: 2026-12-19 | **Plan**: [plan.md](./plan.md)

本文件說明實作完成後，如何在本機與 CI 驗證本功能端到端可用。它是**驗證與執行指南**，不含實作程式碼。指令以 Windows PowerShell 為主（專案工作環境），CI 為 Linux。路徑見 [plan.md](./plan.md)「Project Structure」；請求與回應欄位以 [contracts/openapi.json](./contracts/openapi.json) 為準，代碼含義見 [data-model.md](./data-model.md)。

> OD-01～05、08 已於 2026-12-19 核准（plan v1.1.0）。OD-06、07 非阻擋。兩套依賴的安裝及產生型別已可驗證，其他 002 測試、頁面與容器指令須待對應實作完成。

## 1. 先決條件

| 項目 | 要求 |
|---|---|
| uv、Python | 同 001（uv 0.11.x、Python 3.14） |
| Node.js | 鎖定 **`24.18.1`**（Node 24 LTS；`jsdom@31.3.0` 要求 `^24.15.0`） |
| pnpm | 兩份 package.json 都鎖定 `pnpm@12.30.1`。用 Corepack 避免誤用全域舊版。兩處 `pnpm-workspace.yaml` 均啟用 `strictPeerDependencies` 與 `engineStrict`。 |
| TypeScript 與 OpenAPI 型別產生隔離 | 前端主套件 `frontend/` 鎖定 **`typescript@6.0.3`**；因 `openapi-typescript@7.13.0` peer 要求 `typescript ^5.x`，將其隔離於獨立工具目錄 **`frontend/tools/openapi/`**（搭配 **`typescript@5.9.3`**、獨立 `pnpm-lock.yaml` 與嚴格 peer 檢查，SPEC-004） |
| 星曆 | DE440s，同 001 quickstart §2（後端測試、E2E 都需要） |
| Playwright 瀏覽器 | Chromium（`corepack pnpm exec playwright install chromium`，只在準備步驟連網） |
| 螢幕閱讀器 | NVDA（Windows），只用於 SC-017 人工檢查 |
| Docker | 選用，用於前端映像與擴充既有根目錄 `compose.yaml`（已含 `calendar` 服務） |
| 網路 | 只有下載星曆、安裝依賴、安裝瀏覽器、產生參考 fixture 需要；測試本身離線 |

## 2. 安裝與準備

```powershell
# 後端（同 001）
Set-Location backend
uv sync --locked
uv run python scripts/fetch_ephemeris.py
$env:HBOF_EPHEMERIS_PATH = (Resolve-Path .cache/ephemeris/de440s.bsp)
Set-Location ..

# 在 repo 根目錄開始，先驗證兩套鎖檔與產生型別。
Set-Location frontend
corepack pnpm --version    # 12.30.1
corepack pnpm install --frozen-lockfile --strict-peer-dependencies
corepack pnpm --dir tools/openapi install --frozen-lockfile --strict-peer-dependencies
corepack pnpm run gen:api
corepack pnpm exec vue-tsc --ignoreConfig --noEmit --strict --target es2022 --module preserve src/api/schema.gen.ts
git diff --exit-code -- src/api/schema.gen.ts

# 僅 E2E 需要瀏覽器
corepack pnpm exec playwright install chromium
Set-Location ..

```

預期兩套 frozen install、型別產生與檢查均以 0 結束。首次產出的 schema.gen.ts 必須隨契約納入版控，此後在乾淨 checkout 重建不得有差異。R-15 記錄版本及 pnpm 發布時間限制。

## 3. 靜態檢查

```powershell
# 後端
Set-Location backend
uv run ruff format --check .
uv run ruff check .          # 含 S（bandit）與 TID251（禁對 src/hbof/bazi/** 設套件層級豁免）
uv run pyright               # strict
uv run pytest tests/unit/test_architecture_boundaries.py  # AST 邊界：僅放行 bazi.api → calendar.api.schemas，domain 嚴格隔離
Set-Location ..

# 前端（TypeScript 6.0.3；OpenAPI 產生器獨立於 tools/openapi 採 TypeScript 5.9.3）
Set-Location frontend
corepack pnpm run lint                # ESLint（含 eslint-plugin-vue、typescript-eslint）
corepack pnpm run format:check        # Prettier --check
corepack pnpm run typecheck           # vue-tsc --noEmit
Set-Location ..
```

預期：全部以 0 結束。`MUST NOT` 以關閉規則、`# noqa`、`# type: ignore`、`@ts-ignore` 或 `eslint-disable` 讓它們通過（憲法 V）。

## 4. 測試分層與對應的成功標準

**Red 紀錄**：核心領域、曆法擴充（OD-01）、安全與 API 契約的測試任務，`MUST` 在實作前先執行並保存失敗輸出（測試名稱＋失敗原因），作為 tasks 勾選的依據；不得事後補寫。

```powershell
# 後端
Set-Location backend
uv run pytest tests/unit                  # 查表全組合、各規則、格局、從格與化氣、FR-029 秒差折算、大運、流年、設定、001 新介面與 AST 邊界
uv run pytest tests/reference             # 素材案例、獨立開放授權外部來源交叉（含流年全欄）、獨立節氣邊界
uv run pytest tests/contract              # 全站組合 OpenAPI 嚴格 diff_openapi、001 凍結回歸、16 碼、API_* 傳輸層錯誤（含 413 API_PAYLOAD_TOO_LARGE）
uv run pytest tests/integration           # HTTP↔service、雙向分桶限流、受信任代理、CORS、日誌遮蔽、確定性、UI fixture 漂移
uv run pytest tests/perf -m perf -s -rA   # SC-011
uv run pytest -m exhaustive               # 518,400 盤回歸（數分鐘；CI 每週排程＋手動觸發 workflow_dispatch）
Set-Location ..

# 前端
Set-Location frontend
corepack pnpm run test                             # Vitest 元件測試（含需求對照表完整性）
corepack pnpm run build                            # vite build
corepack pnpm run test:e2e                         # Playwright：自動啟動 uvicorn 與 vite preview
Set-Location ..
```

| 成功標準 | 主要測試位置 | 驗證內容 |
|---|---|---|
| SC-001 | `tests/reference/test_bazi_material_cases.py` | §19 案例 1–6 四柱；§18.1 每柱十神、藏干十神、長生、納音、空亡、神煞（US2 情境 1、9–11、13）、關係、十神計數、五行分佈、七殺格、10 步大運 |
| SC-002 | `tests/unit/bazi/` 查表測試 | 十神 10×10、藏干 12 支兩版、長生 10×12 兩版、納音 60、空亡 60、每種關係每個組合、伏吟四類分欄、神煞核心與擴充每項正反例與各口徑、月令格局 120 組、大運四方向、兩種折算法、月底夾日與閏日 |
| SC-003 | `tests/reference/test_bazi_vs_shouxing.py` | ≥500 組合成輸入涵蓋 SC-003 全部指定欄位（含每柱衍生、空亡、大運與流年干支，**不排除流年或任何欄位**），與獨立開放授權外部來源 100% 一致；流年依 FR-034 年份清單另取該年立春後年干支獨立驗證（不沿用別套交運年份）；對照表與 provenance 記錄欄位、設定對齊、來源、正規化規則與有效比對數（同口徑不合須查證並提報，`MUST NOT` 排除欄位或改預期值） |
| SC-004 | `tests/reference/test_bazi_dayun_reference.py` | 起運與交運預期值由 001 獨立節氣 fixture 推得，對外部天文參考相差 ≤1 日。固定交接值下 US3 #16–17、US5 #9 逐項精確一致，涵蓋歷史時區秒數（FR-029 先選節再捨入、分鐘法 half-up、時辰法 `seconds // 7200`、`QiyunDetail.seconds_diff` 與 `minutes_diff`）、當地鐘錶 `clock_local` 起點（含非整小時 DST 與真太陽時）及童限／第 1–10 步實歲起訖與整歲簡法區間 |
| SC-005 | 同上 | ≥50 個「節」交接前後 1 分鐘 × 兩種年界；US3 情境 15、US7 情境 12；同盤年柱、月柱、大運不矛盾 |
| SC-006 | `tests/integration/test_bazi_determinism.py` | 同輸入 1,000 次序列化完全相同；以凍結不同系統日期執行，流年範圍不變 |
| SC-007 | `tests/unit/bazi/test_undetermined.py`、`tests/reference/test_bazi_material_cases.py` | 等級 B、C、D 與日期不唯一：不可判定欄位 100% 列出、補造值 0；跨節候選兩張、頂層不選 |
| SC-008 | `tests/contract/test_contract_bazi_errors.py` | 16 碼（12 `CAL_*`＋4 `BAZI_*`）與 400 `API_REQUEST_MALFORMED`（含非字串非 `null` 之 `gender`）、413 `API_PAYLOAD_TOO_LARGE` 契約與整合各覆蓋；全站組合 OpenAPI 嚴格比對＋001 凍結回歸；錯誤時無部分命盤；判定順序 |
| SC-009 | `tests/integration/test_log_redaction.py`（擴充） | 金絲雀出生時刻、經度、性別在日誌、錯誤回應、錯誤追蹤出現 0 次 |
| SC-010 | `tests/contract/test_contract_bazi_content.py`、程式碼審查 | 回應無解讀字串、吉凶、喜忌、準確率、旺衰欄位；無旺衰計算路徑 |
| SC-011 | `tests/perf/test_bazi_latency.py` | 冷、熱各 1,000 筆 p95 < 1 秒；印出回應大小 |
| SC-012 | `tests/integration/test_bazi_http_service_parity.py`、`test_http_security.py`（擴充） | HTTP 與 service 結果相同；沿用共用 `HBOF_RATE_LIMIT_PER_MINUTE`、`HBOF_RATE_LIMIT_BURST`，`/api/v1/bazi/` 與 `/api/v1/calendar/` 雙向分桶隔離（各自超限回 429 `BAZI_RATE_LIMITED`／`CAL_RATE_LIMITED`＋`Retry-After`，`/healthz` 豁免，其餘路徑回歸）；4,096／4,097 bytes（413 `API_PAYLOAD_TOO_LARGE`）；僅信任 `HBOF_TRUSTED_PROXIES` 代理標頭；未允許來源被拒 |
| SC-013 | `tests/unit/bazi/test_geju*.py`、`test_cong_huaqi*.py` | 格局 120 組與各例外；雜氣候選；§19.1 六例；B1–B3、R1–R10 逐欄；US6 情境 12–19；等號邊界；墓庫排除標記 0 |
| SC-014 | `tests/unit/bazi/test_liunian*.py` | 流年干支序列、範圍、事件；換運年分段（唯一、區間、跨年、元旦、第 10 步結束；逐界前一小時、界上、後一小時） |
| SC-015 | `frontend/tests/component/`、`requirements-map.ts` | 每個區塊與互動有元件測試；17 個錯誤碼顯示 |
| SC-016 | `frontend/tests/e2e/flows.spec.ts` | 完整、時辰不詳、立春候選、切換設定、選擇大運不發請求、流年、晚子時、錯誤碼 |
| SC-017 | `frontend/tests/e2e/a11y.spec.ts`＋人工 | axe 六種狀態嚴重與重大違規 0；鍵盤全流程；NVDA 人工紀錄 |
| SC-018 | `frontend/tests/e2e/responsive.spec.ts` | 360 px、1280 px 無截斷、無整頁水平捲動 |
| SC-019 | `frontend/tests/e2e/privacy.spec.ts` | 金絲雀出生資料不出現在網址、四種儲存、第三方或分析請求、主控台；只在命盤請求本文 |
| SC-020、SC-021 | `frontend/tests/e2e/content-scan.spec.ts`、元件測試 | 禁用字串 0；神煞附中性說明、擴充與核心同樣式；後端無吉凶分類欄位 |
| SC-022 | `tests/reference/test_bazi_auxiliary_reference.py`、`tests/unit/bazi/test_auxiliary.py` | P1–P6、古籍例、720 組手推、12 種中氣 ±1 分鐘、≥200 組獨立來源 |
| SC-023 | `tests/integration/test_bazi_round15_baseline.py` | 520＋14 組輸入，既有欄位逐位元組相同 |
| SC-024 | `frontend/tests/e2e/simplified.spec.ts`、元件測試 | 四組欄位、縣市搜尋、請求不含地名、提示與收合 |
| SC-025 | `frontend/tests/component/birthDate.spec.ts`、`birthTime.spec.ts`、`tests/e2e/simplified.spec.ts` | 合約列出的生日寫法；出生時間的 13 個時辰、「不知道」與 24 個整點的對應；送出值與顯示相同 |
| SC-026 | `backend/tests/integration/test_bazi_option_relevance.py`、`frontend/tests/component/optionRelevance.spec.ts` | 「不用選」範圍內兩種設定的四柱相同；前端界限與測試相同 |
| SC-031 | `backend/tests/unit/bazi/test_shensha_round19.py`、`test_pillars.py`、`tests/reference/test_bazi_material_cases.py`、`frontend/tests/e2e/responsive.spec.ts` | 十項神煞全查表、US2 情境 9 與 15～18、柱空亡、版面 |
| SC-032 | `backend/tests/unit/bazi/test_structure.py`、`tests/integration/test_bazi_round15_baseline.py`、`frontend/tests/component/eventText.spec.ts`、`labels.spec.ts`、`tests/e2e/{content,flows,simplified,responsive}.spec.ts` | 藏而不透的條件、各類事件的寫法、五行與陰陽對照、幾點幾分的位置、版面 |
| SC-033 | `frontend/tests/component/birthTime.spec.ts`、`tests/e2e/{responsive,simplified}.spec.ts` | 已填的時刻、並列時逐列同高、放大文字時資料格不切字 |
| SC-034 | `backend/tests/contract/test_shensha_notes_redlines.py`、`frontend/tests/component/{shenshaNotesText,ShenshaNotes}.spec.ts`、`tests/e2e/{content-scan,flows}.spec.ts` | 41 項神煞說明逐字相同、紅線檢查、點開才顯示 |
| SC-035 | `backend/tests/unit/bazi/{test_shensha_round19,test_shensha_round24,test_shensha_extended,test_settings_effects}.py`、`tests/reference/test_bazi_material_cases.py`、`tests/integration/test_bazi_ui_fixtures_drift.py`、`frontend/tests/component/{ShenshaList,ShenshaNotes,PillarsTable}.spec.ts`、`tests/e2e/flows.spec.ts` | 天官貴人與災煞的全表、情境、三種基準與核心集；改版前後的 fixture 比對（T372 記錄） |
| SC-036 | `frontend/tests/component/{DayMasterSupport,labels,ChartView,CandidateCharts,stores}.spec.ts`、`tests/e2e/{content,content-scan,responsive}.spec.ts` | 四項支撐的分組、缺柱與無法判定、收合、版面 |

## 5. 啟動服務並手動驗證

```powershell
# 終端機 1：後端
Set-Location backend
$env:HBOF_ENV = "development"
$env:HBOF_CORS_ALLOWED_ORIGINS = "http://localhost:5173"
$env:HBOF_EPHEMERIS_PATH = (Resolve-Path .cache/ephemeris/de440s.bsp)
uv run uvicorn hbof.main:app --host 127.0.0.1 --port 8000 --no-access-log --no-proxy-headers

# 終端機 2：前端（Vite proxy 把 /api 轉到 127.0.0.1:8000）
Set-Location frontend
corepack pnpm run dev
```

> 本機只使用合成資料與素材虛構案例。環境變數沿用 001 quickstart §5：限流沿用既有共用 `HBOF_RATE_LIMIT_PER_MINUTE`、`HBOF_RATE_LIMIT_BURST`（`/api/v1/bazi/` 與 `/api/v1/calendar/` 分桶獨立計數，OD-08，2026-12-19 核准）；`/api/v1/bazi/` 請求上限固定 4 KiB（超過回 413 `API_PAYLOAD_TOO_LARGE`）；僅信任 `HBOF_TRUSTED_PROXIES` 明確設定之反向代理所送 `X-Forwarded-*` 標頭。

### 5.1 API：示範命盤（US1 情境 1、US2 情境 1–4、US3 情境 1、US6 情境 1）

```powershell
$body = @{ calendar="gregorian"; gregorian_date=@{year=1990;month=5;day=15};
           time=@{precision="minute";hour=10;minute=30}; timezone="Asia/Taipei";
           gender="male" } | ConvertTo-Json -Depth 5
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/bazi/chart `
  -ContentType "application/json" -Body $body
```

預期：`result_kind = chart`；四柱庚午、辛巳、庚辰、辛巳；神煞核心 8 項、擴充 8 項（第十九輪起預設擴充集，第二十二輪起多了血刃，第二十四輪起多了災煞；US2 情境 9）與 2 個自坐旗標（將星年支、華蓋日支）；自坐沐浴、死、養、死，柱空亡戌亥、申酉、申酉、申酉；原局伏吟月–時；五行分佈 木 5、火 35、土 22.5、金 52.5、水 3；格局七殺格、從格判定不入從（F 2.3、火 E 3.0）；大運順行壬午起 10 步；`meta.material_version = 2.11.0`、`meta.bazi_rule_version = 1.6.0`；`meta.notice_codes` 含 `TRADITIONAL_CULTURE_REFERENCE`。

### 5.2 API：部分、候選與邊界

| 輸入（Asia/Taipei、男，除非另註） | 預期 | 依據 |
|---|---|---|
| 2024-02-10 23:30 | 甲辰 丙寅 乙巳 丙子，日主乙 | US1 情境 3 |
| 同上，`calendar_settings.late_zi_day = no_advance` | 日柱甲辰、時柱甲子，日主甲 | US7 情境 1 |
| 1996-06-18，`time.precision = unknown` | 三柱丙子 甲午 丙戌；時柱相關欄位列入 `undetermined_fields`；月刃格；2002 年流年有「歸屬未定」段，午未六合只在「已交運」可能下 | US5 情境 1 |
| 2024-02-04，`unknown` | `result_kind = candidates`，交接前癸卯 乙丑、交接後甲辰 丙寅，各自完整命盤 | US5 情境 2 |
| 2024-02-04 未時、女、`bazi_settings.qiyun_conversion = shichen` | 交運界限 2 月 4 日 14:00 與 2 月 14 日 14:00 | US5 情境 6 |
| 2025-01-30 12:00 | 年柱甲辰、月柱丁丑、順行，帶年界差異旗標；改農曆年界 → 乙巳、丁丑、逆行 | US7 情境 9 |

### 5.3 API：錯誤與安全

| 操作 | 預期 |
|---|---|
| 省略 `gender` 或 `gender = null` | 422 `BAZI_GENDER_REQUIRED`，無任何命盤 |
| `gender = 123`（非字串且非 `null`） | 400 `API_REQUEST_MALFORMED` |
| `gender = "x"`（或空字串 `""`） | 422 `BAZI_GENDER_INVALID` |
| `bazi_settings` 含未知名稱，或 `xiaoyun = "show"` 等固定設定的其他值 | 422 `BAZI_UNKNOWN_RULE_SETTING`；錯誤細節不回顯未知名稱（`<unknown>`） |
| 兩個無效的 `bazi_settings` 以相反順序送出 | 兩次均回原始鍵名字母序第一錯，未知鍵只顯示 `<unknown>` |
| 同時缺性別且時區不合法 | 回 `BAZI_GENDER_REQUIRED`（八字欄位先驗證） |
| `calendar_settings.lunar_table_basis = "utc_plus_9"` | 422 `CAL_UNKNOWN_RULE_SETTING`（原樣透傳） |
| `time = {precision: shichen, branch: 0}` | 422 `CAL_ZI_HOUR_UNSPECIFIED` |
| 短時間超過限額 | 429 `BAZI_RATE_LIMITED`＋`Retry-After`；同時段曆法端點不受影響 |
| 請求本文超過 4 KiB（4,097 bytes） | 413 `API_PAYLOAD_TOO_LARGE`（沿用 001 傳輸層錯誤） |
| 非受信任來源送出偽造 `X-Forwarded-For` | 忽略偽造標頭（僅信任 `HBOF_TRUSTED_PROXIES` 設定之代理） |
| `Origin: https://evil.example` | 403 `API_ORIGIN_NOT_ALLOWED` |
| 任一錯誤 | 回應與伺服器日誌都不含出生日期時刻、經度、性別 |

### 5.4 頁面手動驗證（`http://localhost:5173/bazi`）

第十六輪起，第 1、3、6 項的「切換 10 步」「進階設定」改為「直接顯示 10 步」「專業設定」；新增項目見 5.5。

1. 填 1990-05-15 10:30、時區 Asia/Taipei、男 → 看到 §5.1 的內容；大運預設 8 步，切換 10 步只多兩步、開發者工具網路面板沒有新請求。
2. 流年選 2006、1994 → 天剋地沖分「歲剋日」「日剋歲」；1994 另列反吟；畫面無吉凶、喜忌字樣。
3. 流派細項開啟童子煞（擴充集自第十九輪起為預設）→ 擴充神煞附「傳統象徵說法，僅供文化參考」，童子煞標「民間說法」，顏色與圖示與其他神煞相同。
4. 送出後立刻切換設定兩次 → 只顯示最後一次結果，請求中舊命盤標「依舊設定」或隱藏。
5. 時辰不詳、立春當日時辰不詳 → 部分命盤「無法判定」與原因；兩張候選並列，窄視窗依序排列。
6. 只用鍵盤完成「填表 → 送出 → 切換大運步數 → 檢視流年 → 切換設定」；以 NVDA 確認表單標籤、錯誤宣告、四柱表欄列標頭可朗讀。結果記入驗收報告。
7. 開發者工具：網址、Local／Session Storage、IndexedDB、Cookie、主控台都不含輸入的出生資料；重新整理後表單與命盤清空。

## 6. 容器驗證（選用；需要 Docker，OD-04 2026-12-19 核准）

本 Feature **擴充既有根目錄 `compose.yaml`**（保留既有 `calendar` 服務並新增 `frontend` 服務與開發／E2E 反向代理拓撲；002 不部署正式環境）。實作階段前端兩個基礎映像（見 R-17 的 Node 與非 root NGINX）`MUST` 同時鎖定具體版本號與 `@sha256:...` digest，確保可重現並供 Trivy 掃描；反向代理端點僅透過 `HBOF_TRUSTED_PROXIES` 信任明確設定之代理（空值不信任任何代理，不接受 `/0`），且帶有 `Origin` 標頭的同源請求須列於 `HBOF_CORS_ALLOWED_ORIGINS`。

```powershell
docker compose -f compose.yaml build
docker compose -f compose.yaml up -d
docker compose -f compose.yaml exec frontend id -u    # 非 0（非 root NGINX）
Invoke-WebRequest http://127.0.0.1:8080/bazi -Method Head | Select-Object -ExpandProperty Headers
docker compose -f compose.yaml down
```

預期：前端回應含 CSP、`X-Content-Type-Options: nosniff`、`Referrer-Policy: no-referrer`、`frame-ancestors 'none'`；後端 `calendar` 服務映像驗證步驟同 001 quickstart §6。

### 5.5 第十六輪的手動驗證

第 1 項的「選取後顯示時區與經度」、第 3 項與「專業設定」的操作已由 5.6 取代。只用合成案例，先以 1988-04-25 06:30、台中市、男。

1. 第一次開啟只看得到生日、出生時間、出生地、性別四組。輸入「臺中」「台中縣」都找得到台中市；選取後顯示時區與經度。
2. 不展開專業設定直接送出。四柱為戊辰、丙辰、庚戌、己卯；胎元丁未、胎息乙卯、命宮辛酉、身宮今法辛酉、身宮古法乙卯（素材 §19.0 P1）。
3. 年份改填 77 → 提示民國 77 年是西元 1988 年，按一下才改。
4. 時間改 06:58 → 上方出現兩種時間的時辰說明；按「改用太陽時間」整張重算，專業設定的開關同步；再改年界，仍維持太陽時間。改回後選 1990-02-11 00:05、台中市 → 上方沒有提示（四柱相同）。
5. 改為只知時辰，選 1996-04-20 寅時 → 命宮、身宮列出穀雨前後兩種結果與交接時刻。
6. 進階資料預設收合；展開後可見通根、閘門、神煞依據、設定與版本。360 px 寬度沒有整頁水平捲動。
7. 開發者工具：請求本文有時區與經度，沒有「台中」。

### 5.6 第十七輪的手動驗證

1. 生日依序打 `19880425`、`770425`、`77/4/25` → 都顯示 1988 年 4 月 25 日，後兩種註明民國 77 年；打 `19881340` → 說明讀不懂，不能送出。
2. 出生時間選「上午 5–7 點（卯時）」→ 下方沒有文字，請求為 `branch: 3`。選早子時、晚子時、不知道 → 各有一句說明。展開選單下方的「知道幾點幾分？（選填）」（第二十輪移到這裡）填 18:30 → 選單改為酉時，請求為 18 時 30 分；再改選卯時 → 幾點幾分清空。
3. 出生地打「台中」離開欄位，選男，送出 → 四柱同 5.5 第 2 項。再打「東京」送出 → 請求時區為 `Asia/Tokyo`，經度為 `null`，沒有「東京」。填 06:30 再送出後，選「換成太陽時間」→ 命盤還在、焦點移到經度欄、沒有新請求；填 139.7 後離開欄位 → 只送出一次請求。
4. 展開「想和其他網站對照？」→ 四題；晚上 11 點與年界兩題寫明不用選。時間改選半夜 12–1 點 → 晚上 11 點那題恢復選項。
5. （第十九輪改寫）選「只列常用的」→ 命盤重排，旁註「已改 1 項」，流派細項少了學堂、血刃、童子煞三項。按「全部改回預設」→ 只送出一次請求，命盤恢復。
6. 沒填幾點幾分 → 太陽時間那一題只說明要先在「出生時間」填好。填了再選「換成太陽時間」→ 出現經度欄，已帶入台中市的代表值。360 px 寬度全部展開時，沒有整頁水平捲動。

### 5.7 第十八輪的手動驗證

1. 生日 `19880425`、上午 5–7 點（卯時）、台中、男 → 一開始只看到摘要卡（庚金、龍、金牛座、目前大運、今年流年）、四柱表四列、「當步大運與流年」與收合的標題，沒有提示卡，大運的標題列也沒有加註。
2. 按「全部展開」→ 五行有「辰月：土旺、金相、火休、木囚、水死」；司令是戊土；自坐為冠帶、冠帶、衰、病；沒有新請求。改一項設定 → 展開的區塊維持展開；重新送出表單 → 全部收合。
3. 大運選「庚申」→ 列出 2021～2030 十年；點 2025 → 四柱表下方的「當步大運與流年」與明細跟著換。選「童限」→ 1988～1991 四年，小運為庚辰、辛巳、壬午、癸未。
4. 時間改「不知道」→ 小運寫無法判定與原因；生肖、星座、五態、司令不變。
5. 生日 `19880420`、凌晨 3–5 點（寅時）→ 星座寫「牡羊座或金牛座」。生日 `19880413`、晚上 9–11 點（亥時）→ 司令寫「乙木或癸水」，標題列寫「有兩種可能」。
6. 生日 `19880210`、中午 → 生肖龍；年界改成農曆正月初一 → 仍是龍，年柱改為丁卯。
7. 生日 `19880204`、時間不知道 → 兩張命盤，生肖分別為兔、龍。
8. 360 px 與 1280 px、只用鍵盤各走一次 1～3。

### 5.8 第十九輪的手動驗證

1. 以 1990-05-15 10:30、台北、男送出並展開四柱表細項 → 依序有長生、自坐（沐浴、死、養、死）、納音、落空亡、柱空亡（戌亥、申酉、申酉、申酉）、神煞；四柱表只有四柱（第二十五輪改）。
2. 同一張命盤的神煞：年柱有福星貴人，四柱都有德秀貴人，與 US2 情境 9 相同；沒有童子煞。表下寫「落在本柱（不算命中）：華蓋（日柱）、將星（年柱）」，全頁沒有把它稱為「自坐」。
3. 以 1984-09-17 12:00、台北（合成案例，四柱甲子 癸酉 甲寅 庚午）送出 → 與 US2 情境 15 相同；改性別後神煞不變。改 14:00（時柱辛未）→ 時柱有天官貴人，沒有口徑註記（第二十四輪改）。
4. 對照選項第四題的預設是「多列一些」；選「只列常用的」→ 擴充項目消失，自坐與柱空亡不變。
5. 流派細項把羊刃取法改為「帝旺的位置」→ 已改 1 項；甲日的飛刃不變（陽干三種取法相同）。
6. 1996-06-18、不知道時間 → 時柱合併格標示無法判定，其餘三柱的柱空亡為申酉、辰巳、午未。
7. 流派細項把「拿來對照的那一柱，自己算不算」改為「算（計入命中）」→ §18.1 的將星、華蓋列在格子裡，表下與進階資料都沒有「不算命中」。
8. 360 px 寬度、細項展開：四柱表不需水平捲動、字不超出格子（§18.1 開童子煞的日柱最長）。

### 5.9 第二十輪的手動驗證

1. 第一次開啟：出生時間組只多一行收合的「知道幾點幾分？（選填）」；對照選項展開後只有四題，太陽時間那一題寫「要先在「出生時間」填好幾點幾分，才能換成太陽時間。」。
2. 1990-05-15、台北、男，展開那一行填 10:30 → 選單改為巳時；收起後送出 → 請求為 10 時 30 分。只填「時」就收起再送出 → 沒有請求，那一行自動展開並說明。
3. 同一張命盤（§18.1）的四柱表：大字與旁邊的五行文字同色。大運選第 3 步甲申 → 「當步大運與流年」的大運寫「2017 起」，甲為陽木、申為陽金；流年選 2025 → 流年寫「2025」，乙為陰木、巳為陰火。造別為「陽男（乾造）」。
4. 第 3 步之下列出八筆事件：天干相沖（年干庚、日干庚），地支六合、三刑（兩兩）、六破（各為月支巳、時支巳）。選 2024 → 流年明細寫「天干相沖：流年甲、年干庚」「天干相沖：流年甲、日干庚」「自刑：流年辰、日支辰」與年份說明。選 2025 → 所屬大運甲申之下寫「地支六合：流年巳、大運申」。選童限、全部 → 沒有大運事件。全程沒有新請求。
5. 全部展開：五行的「金」旁有「日主」；十神計數的食神、偏財兩列較淡；透藏狀態的七殺通根為「年支丁・本氣、月支丙・本氣、時支丙・本氣」，食神、偏財為「—」；從格七道閘門都有名稱。四柱名詞說明的「神煞」最後一句是德秀貴人。
6. 干支關係的「干支關係名詞說明」有十則，含沖、刑、害、破。
7. 1988-04-25、上午 5–7 點（卯時）、台中、男，大運選庚申 → 「沒有與原局的事件。」。
8. 2025-01-30 12:00、台北、男 → 化氣八道閘門都有名稱。1996-06-18、不知道時間 → 大運事件上方註明只依已知的柱。
9. 2024-02-04、不知道時間 → 兩張命盤各自列出所選那一步的事件；造別只寫「男（乾造）」；交接後那張的「當步大運與流年」，大運的年份寫「約」。
10. 360 px 與 1280 px、只用鍵盤各走一次 2～5。

### 5.10 第二十一輪的手動驗證

1. 展開「知道幾點幾分？（選填）」填 14:35，收起 → 標題旁寫「已填 14:35」，選單為未時。再展開 → 不寫。改選酉時後收起 → 不寫。360 px 時標題與這句不超出表單。
2. 1982-02-04、不知道時間、台北、男，1280 px 與 1535 px：兩張都按「展開細項」→「長生」到「神煞」每一列左右同高。只留一張展開 → 「項目」到「藏干」仍同高。都收起、文字放大再縮回 → 表格跟著變矮，沒有多出來的空白。只打開一張的「四柱名詞說明」→ 那張表往下移，各列仍同高。1984-01-06 再走一次。
3. 同一張命盤，視窗縮到 600 px → 上下排列，沒有多出來的空白。
4. 1990-05-15 10:30、台北、男，展開全部區塊；Firefox 選「只縮放文字」放大到 200%，或用開發者工具把字級加倍 → 起運、首步交運、國曆時刻都看得到全部文字，不蓋到旁邊的格子。
5. 縮回 100% → 版面和原本相同。並列的候選命盤只有四柱表較矮的列補高，下方的內容跟著下移。
6. 2006-11-15 10:30、台北、女，展開「大運與流年」；平常字級、視窗寬 1212 px → 首步交運「2009-05-20 00:00」在 Windows 寫在一行；在 Linux 分成「2009-05-20」與「00:00」，不蓋到格線。視窗寬 320 px、文字放大到 200% → 各處的日期時間放不下時，都斷在日期與時刻之間。
7. 1996-06-18、不知道時間、台北、男，展開「大運與流年」，選「全部」與流年 2002；視窗寬 360 px、文字放大到 200% → 整頁不能左右捲動，起訖時刻放不下才換行。
8. 平常字級：2024-02-04、不知道時間，視窗寬 393、412、430 px → 開頭說明句的「2024-02-04 16:27」在同一行。2024-02-19 午時，360 px → 命宮標題的「2024-02-19 12:13」在同一行。

### 5.11 第二十二輪的手動驗證

1. 1990-05-15 10:30、台北、男 → 神煞的日柱多了血刃，寫明「年支版（《星學大成》卷三）」；其他神煞與第二十一輪相同。
2. 「流派細項」的「血刃」從哪一柱找，預設是年柱。改成月柱 → 只送出一次請求，血刃消失，旁註「已改 1 項」；按「全部改回預設」→ 血刃恢復。

### 5.12 第二十三輪的手動驗證

1. 1990-05-15 10:30、台北、男 → 展開四柱表的細項，神煞列下方有「這張命盤的神煞說明」，每項一行、全部收合。
2. 點開「血刃」→ 六段文字與「傳統象徵說法，僅供文化參考」；網路面板沒有新的請求。
3. 按「全部展開」→ 個別說明仍是收合的。
4. 只用 Tab 與 Enter 逐項開合；360 px 寬時沒有水平捲動。
5. 點開幾項後改一個流派設定 → 重新排盤，全部收合。
6. 時辰不確定而出現兩張候選命盤時 → 每張各有自己的說明區塊，互不影響。

### 5.13 第二十四輪的手動驗證

1. 1990-05-15 10:30、台北、男 → 年柱多了災煞，進階資料寫「日支組」；其他神煞與第二十三輪相同。點開災煞的說明 → 六段文字與中性說明，樣式和其他項目相同。
2. 1984-09-17 12:00、台北 → 年柱與時柱都有災煞。「桃花、驛馬等從哪一柱找」改成只看年 → 只剩時柱；改回預設後恢復。
3. 以 US2 情境 19、20 的命盤（`bazi-us8-1-auxiliary-p1`、`bazi-us8-2-near-zhongqi` 的輸入）送出 → 天官貴人都在時柱，進階資料分別寫戊與丁的註記。
4. 1984-09-17 14:00、台北 → 年柱有災煞，時柱有天官貴人。對照選項第四題選「只列常用的」→ 兩項都消失，核心項目不變。

### 5.14 第二十五輪的手動驗證

1. 1990-05-15 10:30、台北、男 → 四柱表只有四柱；下方「當步大運與流年」寫大運甲申（2017 起，偏財）與當年的流年，沒有開關。展開細項 → 年柱的神煞是「月德貴人、福星貴人、德秀貴人、災煞」一串，沒有「擴充」。
2. 同一張命盤，「大運與流年」選「全部」與 2027 → 大運寫「此年換運」，流年是丁未；選「童限」→ 大運寫「童限」。四柱表不變，沒有送出請求。
3. 按「全部展開」→ 進階資料的神煞分「常用的神煞」「其他神煞」，採用設定的神煞集合寫「多列一些」；整頁搜尋不到「擴充」與「核心集」。
4. 2024-02-04、不知道時間、1280 px → 兩張命盤的「當步大運與流年」左右對齊，下面各區塊也對齊。
5. 320、360 px，以及文字放大到 200% → 兩格的文字都在格子內，整頁不能左右捲動。

### 5.15 第二十六輪的手動驗證

1. 只知時辰的 1988-04-25 卯時、台中、男 → 「日主有哪些支撐」在「大運與流年」之後，預設收合。展開 → 幫庚金（辰月土旺，土生庚金）；根 1 處；幫手 2 個，另寫「不是幫手：月干丙（七殺）」；印星 3 處。
2. 1990-05-15 10:30、台北、男 → 不幫庚金（巳月火旺，火剋庚金）；根 2 處、幫手 3 個、印星 4 處，沒有「不是幫手」那一行。流派細項的藏干順序改為書本版 → 兩處根改寫餘氣。
3. 1996-06-18、不知道時間 → 開頭寫「僅依已知的柱判定，未含時柱。」；印星寫「已知的柱裡沒有」。
4. 2024-02-04、不知道時間、1280 px → 兩張命盤各有自己的一份，下面各區塊仍然對齊。
5. 展開與收合時沒有送出請求；區塊內沒有「強」「弱」「得令」與總數。320 px 與文字放大到 200% 時，整頁不能左右捲動。

## 7. Fixture 與產生檔的更新（只在資料來源、規則或契約改變時）

| 產物 | 指令 | 規則 |
|---|---|---|
| 獨立來源交叉 fixture `bazi_cases_shouxing.csv` | `uv run --group tools python tests/reference/tools/build_bazi_cases_shouxing.py`（在 `backend/`） | 工具不得 import `hbof`；涵蓋 SC-003 全部欄位（含流年干支，無欄位排除）；更新欄位／來源／正規化對照表與 provenance；同口徑差異須查證並人工審查，`MUST NOT` 排除欄位或修改預期值 |
| 前端元件 fixture | `uv run python scripts/export_bazi_ui_fixtures.py`（在 `backend/`） | 只用合成輸入；漂移測試會要求重新匯出並審查差異 |
| 前端 API 型別 | `corepack pnpm run gen:api`（在 `frontend/`，呼叫隔離的 `frontend/tools/openapi/`：`openapi-typescript@7.13.0`＋`typescript@5.9.3`） | 契約變更後重新產生並提交；CI 檢查漂移 |
| 輔助干支交叉 fixture `bazi_auxiliary_shouxing.csv` | `uv run --group tools python tests/reference/tools/build_bazi_auxiliary_shouxing.py`（在 `backend/`） | 工具不得 import `hbof`；只收未過中氣的合成輸入（research R-23） |
| 小運交叉 fixture `bazi_xiaoyun_lunar_python.csv` | `uv run --group tools python tests/reference/tools/build_bazi_xiaoyun.py`（在 `backend/`） | 工具不得 import `hbof`；兩個性別、順逆各半；兩邊起運算法不同，只比對虛歲與干支，不比對列到哪一年（R-35） |
| 第十五輪回歸基準 `bazi_round15_baseline.json` | `uv run python scripts/export_bazi_round15_baseline.py`（在 `backend/`） | 只在第十六輪實作前產生一次，之後 `MUST NOT` 重產（research R-24；第十九、二十、二十二、二十四輪的比對方式見 R-41、R-42、R-46、R-48） |
| 規則常數 golden snapshot | 測試失敗訊息指示 | 只在升 `BAZI_RULE_VERSION` 時更新，並附回歸測試（FR-042） |

## 8. 驗收紀錄

實作完成後，比照 001 建立 `specs/002-bazi-chart/verification-report.md`：逐項列出 SC-001～SC-036 的測試指令、結束碼、通過數、警告與人工檢查（NVDA、實際操作）結果。未執行或未通過的項目照實記錄，不寫成通過。
