# Implementation Plan: 共用曆法基礎層（Shared Calendar Foundation）

**Branch**: `001-calendar-foundation` | **Date**: 2026-12-14 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-calendar-foundation/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

**Phase 1 產出**: [research.md](./research.md)、[data-model.md](./data-model.md)、[contracts/openapi.json](./contracts/openapi.json)、[contracts/python-interface.md](./contracts/python-interface.md)、[quickstart.md](./quickstart.md)

> **進入 `/speckit-tasks` 的前提**：下方「Owner Decisions」中標記「阻擋 tasks」的項目，`MUST` 由專案負責人填寫核准狀態與日期。`TODO(CALENDAR_LIB)` 只有在 OD-01 核准後才算結案。**核准狀態（2026-12-14）**：OD-01～OD-11 已全部由專案負責人在對話中核准，AI 依負責人指示代填核准紀錄；沒有任何項目由 AI 自行判定核准。`TODO(CALENDAR_LIB)` 已隨 OD-01 結案。**設計定案狀態**：設計已定案（T002，2026-12-15）。專案負責人以對話核准，條件是套用第 2 輪審查（`reviews/spec-review-2026-12-15-r2.md`）的修正；落實位置見下方「T002 設計定案核准與第 2 輪審查決議」。**第 3 輪獨立審查修訂狀態（2026-12-16）**：專案負責人於 2026-12-16 以對話核准第 3 輪獨立審查（`reviews/20261215-spec-gemini.md`）全部修正決議（`R3-01`～`R3-15`）與三項方針，落實位置見下方「第 3 輪獨立審查決議（2026-12-16，專案負責人核准）」，AI 依負責人指示代填核准紀錄。**合併前審查決議（2026-12-17）**：專案負責人於 2026-12-17 就合併前獨立審查（T169–T171，`reviews/20261217-coordinator-claude.md`，結論 APPROVED WITH WARNINGS）作出決議，落實位置見下方「合併前審查決議（2026-12-17，專案負責人核准）」；這些都不是憲法偏離，Complexity Tracking 仍為空。

## Summary

本功能建立全專案唯一的後端曆法基礎層，供八字（`002`）與紫微模組共用，並提供公開唯讀 HTTP 查詢端點。能力範圍：

- 出生時刻正規化：IANA 歷史時區與 DST、當地標準時刻。
- 二十四節氣交接時刻（天文計算到分鐘）、節區間與立春年界。
- 干支曆四柱：晚子時三種設定、兩種年界並列。
- 東八區農曆（含閏月）雙向換算。
- 資料品質分級、候選結果與邊界旗標。
- 可選的真太陽時校正。

**技術方向**（依專案負責人 2026-12-13 決定的「事實 vs 規則」混合方案；`TODO(CALENDAR_LIB)` 已隨 OD-01 於 2026-12-14 核准結案）：

- **時區**：標準庫 `zoneinfo`＋鎖版 `tzdata`（IANA 2026f）。
- **天文事實**：Skyfield 1.55＋JPL DE440s（1849–2150）。節氣與朔以自寫求根計算。
- **農曆**：依 GB/T 33661-2017 規則自寫（Plan A）。1929 年前與權威歷史曆表不一致的月份，以版本化覆寫表對齊（OD-03 選項 H，✅ 2026-12-14 核准）。
- **干支曆**：自寫純領域程式。
- **架構**：FastAPI 模組化單體，分層為 API → `CalendarService` → 純領域。無狀態、不持久化、不使用 LLM。
- **公開端點的安全**：單一應用層反代理標頭解析（`TrustedProxyMiddleware`，停用 Uvicorn `--proxy-headers`）、自寫限流、可依路徑前綴覆寫的請求大小上限（`/api/v1/calendar/` 4 KiB）、CORS 允許清單＋Origin guard、白名單結構化日誌、TLS 在邊緣終止，均不新增依賴。

## Technical Context

**Language/Version**: Python 3.14（uv 管理；見 research R-01；✅ OD-11 已於 2026-12-14 核准）

**Primary Dependencies**:

- 已鎖定或建議工具鏈：FastAPI 0.168.0、Starlette 1.10.0（遞移）、Uvicorn 0.57.0、Pydantic 2.14.4。
- **新依賴（✅ OD-01 已於 2026-12-14 核准）**：skyfield 1.55（遞移：jplephem 2.24、numpy 2.5.5、sgp4 2.27、certifi 2026.11.20）、tzdata 2026.6，以及資料檔 JPL DE440s。

**Storage**: 無狀態，不持久化任何輸入或結果（FR-032）。不使用 PostgreSQL。唯讀資料：DE440s 星曆檔（不進 Git、SHA-256 鎖定）、套件內建的農曆覆寫表 CSV（版本化；✅ OD-03／OD-04 已於 2026-12-14 核准，每列仍須逐列核准）。

**Testing**: pytest 9.2.0。分層：unit、reference（獨立權威 fixture）、contract（OpenAPI）、integration（HTTP↔service、安全、日誌遮蔽、確定性）、perf。另需 HTTP client 套件供 TestClient 使用：原為 httpx 0.29.0（dev，✅ OD-02 已於 2026-12-14 核准），2026-12-16 經專案負責人核准改用 httpx2 2.18.1 取代（Starlette 1.10 的 TestClient 優先使用 httpx2，R-17）。測試執行時封鎖網路。

**Target Platform**: Linux 容器（python:3.14-slim 系列、非 root），部署在 TLS 終止的反向代理之後；開發機為 Windows＋PowerShell。

**Project Type**: web-service（後端模組化單體的第一個模組＋共用基礎設施；本功能不含前端）

**Performance Goals**: 單筆查詢 p95 < 1 秒（SC-009）。星曆在啟動時載入一次；年度節氣與農曆年以純函式記憶化快取（research R-14）。

**Constraints**:

- 確定性：同輸入、同規則版本 ⇒ 逐位元組相同（FR-029）。
- 歷史時區與 DST 必須正確（FR-002）。
- 節氣比較一律用絕對時刻（FR-009）。
- 執行期與測試期不連網。
- 日誌與錯誤回應不得含出生時刻、經緯度或時區名稱（FR-032、SC-008）。
- 公開端點須具備限流、CORS 允許清單與 TLS（FR-035）。

**Scale/Scope**:

- 支援公曆 1900-01-01～2100-12-31，內部資料涵蓋 1899–2101 的緩衝。
- 5 個公開端點＋健康檢查。
- 13 個 `CAL_*` 錯誤碼（其中 12 個屬領域層，`CAL_RATE_LIMITED` 屬 HTTP 層）＋8 個 `API_*` 傳輸層錯誤碼。
- 參考 fixture 規模：節氣約 2,700 筆（SC-001 抽樣 23 年 × 24 ＝ 552 筆，加上 SC-005 其餘年份 1900–2100 的「節」約 2,136 筆與區間端點；寿星與 PyEphem 各一份，R1／SPEC-003，2026-12-15）、約 2,500 個農曆月首（展開後約 73,000 個逐日比對）。

## Constitution Check

*GATE: Must verify ALL mandatory (`MUST` / `MUST NOT`) clauses in `.specify/memory/constitution.md` before Phase 0 research. Re-check after Phase 1 design.*

*NON-NEGOTIABLE GUARD: Principles II, V, VI, and Principle VII core security baselines CANNOT be exempted in Complexity Tracking. Any conflict MUST be resolved in the design before proceeding.*

**判定結果**：Phase 0 前與 Phase 1 後兩次檢查都**沒有違反任何強制條款**，Complexity Tracking 為空。數項「依賴核准」與「領域資料決策」屬治理程序要求的專案負責人同意，列於下方「Owner Decisions」；它們不是偏離，且已於 **2026-12-14 全部核准**（OD-01～OD-11），不再阻擋 `/speckit-tasks`。

圖例：✅ 符合（附設計依據；依賴負責人決策者附核准日期）｜N/A 本功能不觸及（附理由）

- [x] **Principle I (Spec-Driven & Authority)**：所有設計皆可追溯到 FR／SC。曆法事實依 `li-fa-he-xin.md`，流派預設依八字素材 §6.7。未擴張範圍：新增的 `API_*` 錯誤碼與旗標或限制代碼都在 spec「至少包含」的授權內。發現的 spec 疑義已列入「Spec 問題」，經負責人核准回寫 spec（Clarifications 2026-12-14、2026-12-15、2026-12-16、2026-12-17），AI 沒有未經核准自行改寫 spec。
- [x] **Principle II (Deterministic Core & Separation — NON-NEGOTIABLE)**：純函式核心、全部在後端、無 AI。依歷史 tzdb 處理標準時與 DST。節氣以天文時刻求根計算到分鐘。農曆依 GB/T 規則＋權威曆表逐日驗證。
- [x] **Principle III (Parameterized Schools & Versions)**：5 個具名設定，連同規則版本與版本摘要代碼隨結果回傳。曆法層不替紫微決定預設。規則版本採 SemVer，資料升級也必須升版。
- [x] **Principle IV (Evidence & Explicit Uncertainty)**：evidence 提供中間值。跨節交接時並列兩組候選。`limitations` 與 `undetermined_fields` 明示缺漏。錯誤以結構化錯誤碼回傳，且不產出部分盤面。
- [x] **Principle V (Test-First & Verification Integrity — NON-NEGOTIABLE)**：TDD 先行並要求 Red 驗證。參考 fixture 來自獨立來源，產生腳本禁止 import 產品程式碼。±1 分鐘邊界斷言以參考時刻為準。並有確定性重跑與契約、整合測試。
- [x] **Principle VI (Safety & Ethics Redlines — NON-NEGOTIABLE)**：本功能不輸出任何解讀文字，也不接受自由文字（schema 為 `extra=forbid` 的結構化欄位；唯一例外是 `settings` 輸入允許額外欄位，但未知欄位與值一律由領域驗證回 `CAL_UNKNOWN_RULE_SETTING`，見 TD-1、research R-09）。危機攔截與輸出紅線檢查不適用，但設計保證不會產生需要它們的內容（理由見下表）。
- [x] **Principle VII (Privacy & Security — Core Baselines NON-NEGOTIABLE)**：後端驗證、無 secrets、TLS、日誌白名單、只用合成測試資料、限流、CORS 嚴格、依賴掃描。不使用 AI，不持久化。
- [x] **Principle VIII (Modular Monolith & Simplicity)**：單一曆法實作；核心領域不依賴 HTTP 或資料庫；只有一個測試接縫 Protocol；不使用 Redis 或微服務。
- [x] **Tech Stack, Contracts, Data & Process**：未替換核心技術棧。新依賴已附說明並經核准（✅ OD-01、OD-02、OD-06、OD-07，2026-12-14）。以 OpenAPI 為契約單一真相來源。CI 與兩道審查關卡已規劃。

### 逐條核對（Pre-design → Post-design）

| 條款（摘要） | 強度 | Pre | Post | 本計畫的落實方式／理由 |
|---|---|---|---|---|
| I-1 新功能以經確認 spec 為依據，不自行擴充 | MUST | ✅ | ✅ | 每個端點與模型都對應 FR-001–FR-036；傳輸層錯誤碼屬 FR-031 的「至少包含」 |
| I-2 雙軌權威；素材提案須經 spec 採納 | MUST | ✅ | ✅ | 只實作 spec 採納的範圍；越南與韓國曆表、其他體系不實作 |
| I-3 上下游矛盾先釐清上游，不自行猜測 | MUST | ✅ | ✅ | FR-004 與 FR-032 的張力、等級 B＋DST、農曆輸入語意、1929 年前曆表、遠期時間尺度：列入「Spec 問題」，經專案負責人核准（OD-03～OD-05、OD-09，2026-12-14），並已寫回 spec.md Clarifications Session 2026-12-14 |
| I-4 實作不為方便改動領域規則 | MUST NOT | ✅ | ✅ | 覆寫表只反映經查證的權威曆法事實，須核准；不改任何流派規則 |
| I-5 spec 明載需求、驗收、邊界與素材版本；實作可追溯 | MUST | ✅ | ✅ | tasks 將附 FR／SC 編號；fixture 附 provenance |
| II-1 排盤為純函式確定性計算 | MUST | ✅ | ✅ | 領域層為純函式、frozen 模型；不讀系統時鐘、`TZ` 或亂數（contracts/python-interface §4） |
| II-2 曆法計算在後端；前端不計算 | MUST／MUST NOT | ✅ | ✅ | 本功能沒有前端；端點只回傳結果 |
| II-3 計算與解讀分離；AI 不得參與 | MUST NOT | N/A | N/A | 不使用 LLM，不產生任何解讀文字 |
| II-4 元辰宮確定性映射 | MUST | N/A | N/A | 不屬本功能 |
| II-5 明確時區語意、歷史偏移與 DST | MUST | ✅ | ✅ | tzdata 2026f；`dst > 0` 時 `standard_offset = utcoffset − dst`（`dst` 自 2026-12-23 起取自 tzdb 原始規則的 SAVE，專案負責人核准，research R-11），負 DST（`dst < 0`，如 `Europe/Dublin` 冬季）視為標準時間（`is_dst = false`、`standard_offset = utcoffset`，R3-06）；台灣 1937–45 年 +9、DST 年份已查證（research R-11） |
| II-6 節氣以天文時刻計算至分鐘，禁止固定日期 | MUST | ✅ | ✅ | DE440s 視黃經求根＋四捨五入到分鐘（R-03、R-08） |
| II-7 公農曆與閏月依可驗證基準 | MUST | ✅ | ✅ | GB/T 規則＋開放授權參考逐日驗證（.NET 表為主、寿星交叉、CWA 抽樣；R-13）；1929 年前採 OD-03 選項 H |
| III-1 流派分歧為具名參數，存於結果 metadata | MUST | ✅ | ✅ | `settings_applied`＋`rule`（data-model §1.3、§2.13） |
| III-2 各系統各自維護預設，不跨系統套用 | MUST NOT | ✅ | ✅ | 曆法層的預設只服務八字；紫微必須明確傳入設定（python-interface §4.4） |
| III-3 啟發式規則帶版本，變更升版並附回歸測試 | MUST | ✅ | ✅ | `calendar_rule_version` 採 SemVer；敏感區間是規則版本的一部分（R-07）。首次發布前在該版本內修正的例外（spec FR-030，M3，2026-12-17）只適用於尚無任何已發布結果的版本，不影響「歷史結果可依舊版本重算比對」；專案負責人 2026-12-18 確認此例外**不構成**對憲法原則 III「權重或預設值變更 `MUST` 升版」的偏離（M8），不列 Complexity Tracking |
| III-4 模組間不互灌推論；元辰宮不收生日 | MUST NOT | N/A | N/A | 本功能只提供曆法事實，不含任何模組推論 |
| IV-1 核心判定附結構化證據 | MUST | ✅ | ✅ | `evidence`、`BoundaryFlag.affected_fields`、`reference_instant_utc` |
| IV-2 信心不足時並列候選 | MUST／MUST NOT | ✅ | ✅ | 跨節交接兩組並列；跨立春且採立春界時 `year_pillar = null`，其餘 11 節交接日年柱唯一者照常回傳（SPEC-007、R3-07；data-model §2.11、§2.14） |
| IV-3 資料不足明示缺少項目，不捏造 | MUST／MUST NOT | ✅ | ✅ | `limitations`、`undetermined_fields`；等級 C／D 不並列次日候選，但加註說明（FR-022） |
| IV-4 引用使用者原話為原文 | MUST | N/A | N/A | 沒有自由文字 |
| IV-5 非法輸入回結構化錯誤碼，不產出錯誤盤面 | MUST | ✅ | ✅ | 13 個 `CAL_*`（12 個領域層＋`CAL_RATE_LIMITED`）＋8 個 `API_*` 錯誤碼、優先序（R-10）；錯誤時沒有任何結果 |
| V-1 TDD：tasks 測試在前，先 Red 後 Green | MUST | ✅ | ✅ | 交由 tasks 範本強制；quickstart §4 規定 Red 紀錄 |
| V-2 素材基準案例與全查表轉為自動化測試 | MUST | ✅ | ✅ | §19 案例 1–6、§8、§11；五虎遁與五鼠遁 10×12 全表；60 甲子全表 |
| V-3 基準案例以至少一個獨立外部來源交叉核對；不一致先查證 | MUST | ✅ | ✅ | 農曆：.NET 表＋寿星（兩條獨立算法傳承）＋CWA 官方抽樣；節氣：寿星＋PyEphem（不依賴 JPL DE；2026-12-15 起涵蓋 SC-001 抽樣年份全 24 節氣與 SC-005 全範圍「節」，R1）＋USNO、CWA 官方抽樣（必過）。素材已依此機制更正一筆：八字素材 §19 案例 4 時柱戊午 → 丙午（T001 審查 SPEC-001，負責人 2026-12-15 核准，素材升為 v2.1.1，見 spec Clarifications 2026-12-15）。原則 V 的適用解讀經負責人 2026-12-14 認可（R-13）；不一致時停止並提報（R-04、R-06）。**素材四柱基準案例**（八字素材 §19 案例 1–6、`li-fa-he-xin.md` §8.1–§8.3、spec US2 #2、#3、#6、US3 #2 與「春節在立春之後」案例；2026-12-15 補入 §11.3 六個時刻（含日柱）、2024-02-29 與 2000-02-29 四柱、1900-01-01 己亥年柱、2100-12-31 23:30 晚子時進日、除夕 2024-02-09 23:30、US3 #3 與 #5 的候選年月柱）另以寿星（`lunar_python` 的 `EightChar`，依各案例設定明確指定晚子時 sect）產生獨立 fixture `sexagenary_cases.csv`，並以只比對 fixture 與素材的測試交叉核對（不經產品程式碼）；不一致時停止，先查證並修正素材（R-13，2026-12-14 補正）。無法以寿星表達的案例或欄位，產品測試（tasks T106、T120）的預期值以字面量撰寫並附推導出處，`MUST NOT` 由被測系統產生（同 T021、T088、T103；2026-12-15 補正） |
| V-4 節氣邊界測試用經獨立權威核對的參考時刻 ±1 分鐘；不以被測系統輸出當基準 | MUST／MUST NOT | ✅ | ✅ | fixture 由獨立腳本取自外部來源；`tools/**` 無例外全面禁止 import `hbof`、`skyfield`、`jplephem`（2026-12-16 R3-14 已移除 `dump_skyfield_delta_t.py` 與豁免機制；R-13）。SC-005 涵蓋 1900–2100 全部「節」（約 2,412 個，D2），每一個「節」都有寿星與 PyEphem 兩個獨立算法來源互相核對 ±60 秒，再加官方抽樣（R1）；參考分鐘捨入有歧義者依 TD-6（2026-12-15 修訂）斷言，仍為 ±1 分鐘 |
| V-5 涵蓋錯誤輸入、閏月、跨日、DST 與例外；Bug 先寫回歸測試 | MUST | ✅ | ✅ | Edge Cases 每項都有測試（quickstart §4、§5.7） |
| V-6 API 有契約與整合測試；確定性引擎有重跑一致測試 | MUST | ✅ | ✅ | `tests/contract`、`tests/integration`、SC-004 的 1,000 次重跑 |
| V-7 驗證誠信：不降低標準、不捏造結果 | MUST NOT | ✅ | ✅ | ΔT 或時間尺度差異以政策決策處理（OD-05），不放寬 ±1 分鐘；覆寫須核准，不得用來遷就測試 |
| VI-1 傾向語氣，不宣稱預測力或準確率 | MUST／MUST NOT | N/A | N/A | 不輸出解讀文字；限制說明只是事實代碼 |
| VI-2 重大決定不作確定性斷言 | MUST NOT | N/A | N/A | 同上 |
| VI-3 不用恐嚇話術、不販售改運 | MUST NOT | N/A | N/A | 同上 |
| VI-4 輸入端危機前置攔截 | MUST | N/A | N/A | 不接受任何自由文字：請求 schema 為 `extra=forbid`（`settings` 例外：允許額外欄位，但未知欄位與值一律由領域驗證回 `CAL_UNKNOWN_RULE_SETTING`）；所有欄位都是數值、布林、有固定允許值的代碼字串（由領域驗證）或 IANA 時區名稱，未知值一律回錯誤碼，不被使用、記錄或保存；也不呼叫 LLM、不持久化 |
| VI-5 輸出端程式化紅線檢查 | MUST | N/A | N/A | 不產生解讀文字；`message` 是固定的技術訊息 |
| VI-6 傳統與現代區隔；性別斷語現代化 | MUST | N/A | N/A | 不輸出任何斷語；本功能也不收性別 |
| VII-1 後端驗證所有外部輸入；Least Privilege 等 | MUST | ✅ | ✅ | Pydantic strict＋領域驗證；容器非 root；預設拒絕 CORS |
| VII-2 Secrets 不入版控 | MUST NOT | ✅ | ✅ | 沒有任何 secret；TLS 憑證在邊緣；`.gitignore` 已涵蓋 `.env`、`*.key`、`*.pem`；CI 執行 Gitleaks |
| VII-3 敏感個資未經同意不存檔；TLS 傳輸；日誌不含個資 | MUST／MUST NOT | ✅ | ✅ | 無狀態；TLS 在邊緣終止＋單一應用層 `TrustedProxyMiddleware`（停用 Uvicorn `--proxy-headers`）＋正式模式 HTTPS guard；白名單日誌（未匹配 404 路由固定記 `"<unmatched>"`）；`RequestValidationError` 不回顯輸入；時區名稱也不記錄（R-09、R3-04） |
| VII-4 測試不使用真實個資 | MUST NOT | ✅ | ✅ | 只用素材的虛構案例、天文與曆表事實、合成金絲雀 |
| VII-5 送第三方 AI 前告知並最小化 | MUST | N/A | N/A | 不使用第三方 AI |
| VII-6 不收集身分證、住址、電話 | MUST NOT | ✅ | ✅ | schema 沒有這些欄位，且禁止額外欄位（`settings` 的未知欄位一律回 `CAL_UNKNOWN_RULE_SETTING`，不被使用或保存） |
| VII-7 持久化時的 IDOR、一鍵刪除、保存期限 | MUST | N/A | N/A | 不持久化 |
| VII-8 Prompt Injection 隔離；AI 供應商不訓練 | MUST | N/A | N/A | 不使用 AI |
| VII-9 公開 API 限流與濫用防護；XSS；CORS 嚴格；高危漏洞限期修補 | MUST | ✅ | ✅ | 單一應用層 `TrustedProxyMiddleware`（停用 Uvicorn `--proxy-headers`，由右向左剝除受信任代理）、token bucket＋429、`body_limit.py` 支援依路徑前綴覆寫上限（`/api/v1/calendar/` 4 KiB，預設可調以相容未來元辰宮模組）、CORS 允許清單＋Origin guard（含拒絕 `Origin: null`）、CSP 與 `nosniff`；Trivy／pip-audit 掃描（✅ OD-07 已於 2026-12-14 核准），PR 觸發＋每週排程（cron）；修補時限 Critical 7 日、High 30 日（見下方「依賴漏洞修補政策」，D3，2026-12-15 核准；反代理與路徑上限見 R3-04、R3-13） |
| VIII-1 前後端分離、模組化單體 | — | ✅ | ✅ | `backend/src/hbof/<module>` |
| VIII-2 共用單一曆法基礎層 | MUST | ✅ | ✅ | `hbof.calendar` 是唯一實作；HTTP 也呼叫同一個 service（FR-033、FR-034） |
| VIII-3 核心領域不依賴 UI、HTTP 或資料庫 | MUST NOT | ✅ | ✅ | `domain/` 不 import FastAPI、Skyfield 或 zoneinfo I/O；以 import 檢查測試強制 |
| VIII-4 納入新體系須另立 spec | MUST | ✅ | ✅ | 不實作越南與韓國曆表 |
| VIII-5 不預建抽象、微服務或多餘基礎設施 | MUST NOT | ✅ | ✅ | 不用 Redis、限流套件、structlog 或 settings 套件；只有一個測試接縫 Protocol |
| 技術棧鎖定不得擅換 | MUST | ✅ | ✅ | Python＋FastAPI；Docker；GitHub Actions |
| 新增第三方依賴須說明並取得負責人同意 | MUST | ✅ | ✅ | 見「Dependency Approval」表；OD-01、OD-02、OD-06、OD-07 已於 2026-12-14 核准 |
| 穩定且受維護的版本＋lockfile | MUST | ✅ | ✅ | 全部採最新穩定版並以 `uv.lock` 鎖定；不採用 pre-release |
| LLM 抽象、Mock 與降級 | MUST | N/A | N/A | 不使用 LLM |
| 語言中立模型與 API 代碼 | MUST | ✅ | ✅ | 干支用索引，節氣、設定、旗標用代碼（data-model §0–§1） |
| OpenAPI 單一真相；強型別；一致錯誤格式 | MUST | ✅ | ✅ | `contracts/openapi.json`；Pydantic 模型；`ErrorResponse` 統一格式 |
| 資料庫遷移與三層資料 | MUST | N/A | N/A | 沒有資料庫 |
| 重要狀態不只以顏色傳達；前端驗收 | MUST | N/A | N/A | 沒有前端 |
| 流程：Constitution Check 通過才進 tasks | MUST | ✅ | ✅ | 條款已全數核對；OD-01～OD-11 已於 2026-12-14 核准 |
| 流程：兩道獨立審查（設計定案前、合併前） | MUST | ✅ | ✅ | tasks 完成後執行 `sdd-review`（spec 角色）；合併前執行 code 與 qa 審查 |
| 流程：PR 合併關卡（SAST、格式、型別、測試、基準、確定性、密鑰、依賴掃描） | MUST | ✅ | ✅ | research R-16 的 CI 設計 |
| 流程：main／發版關卡（E2E、容器映像掃描） | MUST | ✅ | ✅ | 已有 Dockerfile，所以啟用 Trivy image 掃描（2026-12-18 起 PR 上亦執行，合併前即攔下，見 M12）；E2E 因沒有前端暫不啟用，且不偽造通過 |
| 流程：重要決策記錄於 plan、research 或 ADR | MUST | ✅ | ✅ | research R-01～R-17、OD 表 |
| 流程：Git、Docker 可重現；環境隔離；未授權不部署 | MUST | ✅ | ✅ | 本功能不部署正式環境；`HBOF_ENV` 區分開發、測試與正式 |
| 流程：正式上線關卡（健康檢查、無個資日誌、回滾） | MUST | ✅ | ✅ | 提供 `/healthz` 與白名單日誌；回滾與正式部署屬上線關卡，不在本功能範圍 |
| 流程：素材升版時列出受影響 spec 與測試 | MUST | ✅ | ✅ | fixture provenance 記錄素材章節與素材版本（R16）。八字素材 §19 案例 4 於 2026-12-15 經負責人核准更正（戊午 → 丙午，SPEC-001），素材升為 `version: 2.1.1` 並附勘誤註記（SPEC-R2-005）；受影響的 spec（「依據素材」、US2 #1、SC-003）與 tasks（T049a、T049b、T106）已列於 spec Clarifications 2026-12-15 並同步更新 |
| Governance：AI 不得擅改或降低憲法 | MUST NOT | ✅ | ✅ | 未修改憲法；素材只有 §19 案例 4 由負責人核准更正並升為 v2.1.1（2026-12-15，由負責人執行）；spec 只經負責人核准回寫（Clarifications 2026-12-14、2026-12-15、2026-12-16、2026-12-17） |

## Owner Decisions（專案負責人 2026-12-14 核准；AI 依指示代填）

**阻擋 tasks** 欄為「是」的項目，`MUST` 先核准才能執行 `/speckit-tasks`。核准方式：在「核准狀態」欄填入 `Approved YYYY-MM-DD`（或 `Rejected`／改選其他選項），並視需要補充備註。

| ID | 決策事項 | 建議 | 主要理由 | 阻擋 tasks | 核准狀態（負責人填寫） |
|---|---|---|---|---|---|
| OD-01 | **結案 `TODO(CALENDAR_LIB)`**：採用 skyfield 1.55（＋遞移的 jplephem 2.24、numpy 2.5.5、sgp4 2.27、certifi 2026.11.20）、tzdata 2026.6（IANA 2026f）、JPL DE440s（32,726,016 bytes，SHA-256 `c1c7feea…49f2`）；節氣、朔與農曆規則自寫（Plan A） | 核准 | 授權寬鬆（MIT／BSD／Apache；certifi 為 MPL-2.0 但不修改、不使用）；DE440s 涵蓋 1849–2150；Skyfield 維護活躍；排除 AGPL 的 Swiss Ephemeris（R-03） | 是 | Approved 2026-12-14 — 專案負責人（對話核准） |
| OD-02 | 新增測試用依賴 **httpx 0.29.0**（BSD-3-Clause，只在 dev group）；2026-12-16 改為 **httpx2 2.18.1**（BSD-3-Clause，只在 dev group，取代 httpx） | 核准 | Starlette TestClient 需要它；契約與整合測試的必要條件（R-17）。Starlette 1.10 的 TestClient 優先使用 httpx2，退回 httpx 時發出 DeprecationWarning | 是 | Approved 2026-12-14 — 專案負責人（對話核准）；改用 httpx2 Approved 2026-12-16 — 專案負責人 |
| OD-03 | **1929 年前的農曆處理**（1899–1928） | **選項 H**：以現代 GB/T 規則計算，對與權威歷史曆表（.NET 表 1901–1928、寿星 1899–1928；R-13）不一致的月首，以版本化覆寫表對齊；每一列都須查證並經核准 | 已查證：HKO 的 1914-11-17、1916-02-03、1920-11-10 依歷史曆書，現代規則會各晚一天；GB/T 33661 指出 1912–2017 的資料應參照紫金山天文台曆書；SC-002 要求與權威曆表 100% 一致（R-06）。替代選項 M（全部用現代規則）須修改 spec 的 SC-002／FR-013 | 是 | Approved 2026-12-14 — 專案負責人（對話核准）：選項 H。權威曆表為 .NET＋寿星（OD-06） |
| OD-04 | **遠期近午夜的朔**（2057-09、2089-09、2097-08） | 若本系統計算與權威表不一致，以覆寫表對齊權威表，並在 evidence 標示 `authority_override`。權威表依 OD-06 為 .NET；預計只有 2097-08 需要覆寫（R-06） | SC-002 依 OD-06 以 .NET 表為權威；遠期兩者都只是預測，沒有一方更正確。替代方案：保留計算值，並修改 SC-002 接受這三個月的差異 | 是 | Approved 2026-12-14 — 專案負責人（對話核准）。權威表為 .NET（OD-06） |
| OD-05 | **民用時間尺度政策 D-TIME**：1972 年前為 UT1；1972 年後為 UTC（依閏秒）；最後已知閏秒之後固定 TAI−37 s，不假設新閏秒 | 核准 | 遠期節氣與朔的結果不再依賴 ΔT 預測，Skyfield 升版不會改變遠期結果；與停止閏秒的國際方向一致；遠期的 SC-001 改以寿星換回 TT 後依定義式換算作為基準（R-04、R-13） | 是 | Approved 2026-12-14 — 專案負責人（對話核准） |
| OD-06 | **參考資料的授權與儲存**（2026-12-14 修訂為開放授權來源） | 農曆：.NET 表（MIT）為主、寿星（`lunar_python`，MIT）交叉、CWA 2022–2050 官方抽樣；節氣：寿星為主、PyEphem（MIT）交叉、USNO 二分二至與 CWA 2026–2028 官方抽樣（必過）。只提交衍生事實表與 `THIRD_PARTY_NOTICES.md`，不提交原始檔；HKO、中研院資料不提交、不在 CI 使用。新增 `tools` group 依賴 `lunar_python`、`ephem`。並認可原則 V 的適用解讀（R-13） | 負責人要求允許商業轉散布；HKO 商業用途需書面授權；開源來源實測與 HKO 2,474 個月首只差 1 個（R-06、R-13） | 是 | Approved 2026-12-14 — 專案負責人（對話核准） |
| OD-07 | 依賴漏洞掃描工具 | 優先用 Trivy `fs`（已在憲法工具鏈）；若它不支援 `uv.lock`，改用 **pip-audit 2.10.1**（Apache-2.0）——後者是新依賴 | 不新增依賴優先 | 否（可在 Setup 任務前決定） | Approved 2026-12-14 — 專案負責人（對話核准） |
| OD-08 | SAST 工具 | Ruff `S` 規則（必用）；repo 若公開，或具 GitHub Advanced Security，另加 CodeQL | 憲法要求依 repo 可見性與授權條件選定 | 否 | Approved 2026-12-14 — 專案負責人（對話核准）：repo 將公開 → Ruff `S` 規則＋CodeQL |
| OD-09 | **Spec 疑義的處理**（見下節 S-1～S-4） | 確認本計畫的設計解讀；若不同意，先執行 `/speckit-clarify` 更新 spec | 憲法 I：上下游矛盾先釐清上游 | 是 | Approved 2026-12-14 — 專案負責人（對話核准） |
| OD-10 | 限流預設值：每 IP 每分鐘 60 次、突發 20 次；單 worker 容器部署，水平擴充時另加邊緣限流 | 核准（之後可調） | 不新增依賴；屬可調整的設定 | 否 | Approved 2026-12-14 — 專案負責人（對話核准） |
| OD-11 | Python 3.14 | 核准 | 3.14 仍在 bugfix 支援期；3.13 已進入 security-only（R-01） | 否 | Approved 2026-12-14 — 專案負責人（對話核准）：不相容時退回 3.13 |

### Dependency Approval（憲法「依賴與外部服務治理」：用途、必要性、替代方案、維護成本）

| 依賴 | 版本（2026-12-14 查證） | 授權 | 範圍 | 用途 | 必要性 | 替代方案 | 維護成本與風險 | 核准 |
|---|---|---|---|---|---|---|---|---|
| skyfield | 1.55（2026-08-07） | MIT | runtime | 太陽與月亮的視黃經、均時差、時間尺度 | 自寫 VSOP87 或 ELP 加上章動與光行差的工作量大、驗證風險高；精度需要達到秒級 | astropy（較重）、PyEphem（精度較低）、Swiss Ephemeris（AGPL，排除） | 升版可能更新 ΔT 表，因此升版 `MUST` 升 PATCH 並重跑全部參考測試；classifiers 只宣告到 3.13 | OD-01 Approved 2026-12-14 |
| jplephem | 2.24（2026-01-23） | MIT | runtime（遞移） | 讀取 SPK／BSP 星曆 | Skyfield 強制依賴 | — | 低 | OD-01 Approved 2026-12-14 |
| numpy | 2.5.5（2026-11-15） | BSD-3-Clause 等 | runtime（遞移） | 向量運算 | Skyfield 強制依賴 | — | 二進位 wheel；需追蹤安全通報 | OD-01 Approved 2026-12-14 |
| sgp4 | 2.27（2026-07-03） | MIT | runtime（遞移，不呼叫） | 衛星軌道 | Skyfield 強制依賴 | — | 低；未使用的程式碼面 | OD-01 Approved 2026-12-14 |
| certifi | 2026.11.20 | MPL-2.0 | runtime（遞移，不呼叫） | 下載用 CA bundle | Skyfield 強制依賴；本專案執行期不下載 | — | 不修改檔案，因此沒有 MPL 義務 | OD-01 Approved 2026-12-14 |
| tzdata | 2026.6（2026-10-28；IANA 2026f） | Apache-2.0 | runtime | 鎖定 IANA 時區資料，與作業系統無關 | Windows 沒有系統 tz 資料；要讓結果可重現，必須鎖定 tzdb 版本 | 系統 `/usr/share/zoneinfo`：版本不可控 | 每次 tzdb 發布都要評估；升版必須升 PATCH 並重跑測試 | OD-01 Approved 2026-12-14 |
| JPL DE440s（資料檔） | 2020-12-22 版，32,726,016 bytes | JPL 公開資料（未見限制性條款〔未逐字查證〕） | runtime 資料 | 星曆 | Skyfield 計算的資料來源 | DE421（只涵蓋到 2050，不足）、DE440（大 3.5 倍）、DE442（新但沒有短版） | 不進 Git；SHA-256 鎖定；建置時下載 | OD-01 Approved 2026-12-14 |
| httpx2（2026-12-16 取代 httpx 0.29.0） | 2.18.1（2026-12-07） | BSD-3-Clause | dev | FastAPI TestClient | 契約與整合測試需要；Starlette 1.10 的 TestClient 優先使用 httpx2，用 httpx 會觸發 DeprecationWarning | httpx 0.29.0（原核准版本，Starlette 已標為 deprecated）；直接以 ASGI 呼叫（需自寫 client，不值得） | 低；遞移帶入 httpcore2（BSD-3-Clause）、truststore（MIT）、httpx2-jsfetch（BSD-3-Clause，只在 emscripten 安裝）（R-17） | OD-02 Approved 2026-12-14；改用 httpx2 Approved 2026-12-16 |
| lunar_python（寿星萬年曆） | Setup 任務查證並鎖定 | MIT（上游寿星沒有明確授權，見 R-13） | tools（只供 fixture 產生腳本） | 產生農曆交叉參考與節氣主要參考 | 唯一涵蓋 1899–2101 全期、且不依賴 JPL DE 的開放來源 | HKO（商用需授權）、ICU（11 個月不一致）、cnLunar（抄 HKO） | 低；不進 runtime image | OD-06 Approved 2026-12-14 |
| ephem（PyEphem） | Setup 任務查證並鎖定 | MIT | tools（只供 fixture 產生腳本） | 產生節氣交叉參考（VSOP87） | 第二個不依賴 JPL DE 的節氣算法 | IMCCE（商用需授權）、JPL Horizons（與本系統同族星曆） | 低；不進 runtime image | OD-06 Approved 2026-12-14 |
| pip-audit（備案） | 2.10.1（2026-06-10） | Apache-2.0 | dev／CI | 依賴漏洞掃描 | 只在 Trivy 不支援 `uv.lock` 時才需要 | Trivy fs | 低 | OD-07 Approved 2026-12-14 |
| opentelemetry-api | 1.46.1 | Apache-2.0 | runtime（FastAPI 0.168 的強制遞移依賴） | — | 由已鎖定的 FastAPI 帶入，本功能不使用 | 降版 FastAPI（與「採用受維護的穩定版本」衝突） | 不啟用 exporter；只是額外的程式碼面 | 隨 FastAPI 涵蓋（見下方「遞移依賴政策」，2026-12-15） |

**遞移依賴政策**（專案負責人 2026-12-15 核准；T001 審查「需要人工確認」第 4 項）：已核准直接依賴（含核心技術棧 FastAPI）的強制遞移依賴，視為隨該直接依賴一併核准，不另列核准列；版本與雜湊由 `uv.lock` 鎖定記錄，並同樣受依賴漏洞掃描與「依賴漏洞修補政策」約束。例：FastAPI 0.168 帶入的 `opentelemetry-api`、`anyio`、`typing-extensions`、`typing-inspection`、`annotated-doc`。新增任何**直接**依賴仍 `MUST` 依憲法說明並取得負責人核准。

**明確不採用**：slowapi、limits、Redis、structlog、pydantic-settings、hypothesis、pytest-cov、pytest-socket、PyYAML、jsonschema、astropy、pyswisseph、zhdate、cnLunar、ICU（理由見 research R-09、R-13、R-17）。PyEphem（`ephem`）與 `lunar_python` 只在 `tools` group 用於產生參考 fixture（OD-06），不進 runtime。

### 依賴漏洞修補政策（憲法 VII「限期修補」；D3，專案負責人 2026-12-15 核准）

- **修補時限**：自漏洞揭露或偵測之日起，Critical `MUST` 於 7 日內修補，High `MUST` 於 30 日內修補（升級、替換或移除受影響依賴）。依賴版本變更依 R-07 升規則版本 PATCH 並重跑全部參考測試。
- **掃描頻率**：CI 依賴漏洞掃描（Trivy fs 或 pip-audit，OD-07）除 PR 觸發外，另以每週排程（cron）執行，讓沒有新 PR 時也能偵測新揭露的漏洞（research R-16、tasks T019）。
- **上游尚無修補的漏洞**（專案負責人 2026-12-17 決定；T171 裁決 R-008）：CI 的 Trivy 閘門步驟（`deps` 的 `trivy fs` 與 `image-scan` 的 `trivy image`）加 `--ignore-unfixed`，只有**已有修補版本**的 HIGH／CRITICAL 會讓 CI 失敗；報告步驟不加此旗標，仍列出全部發現（含尚無修補者）供追蹤。尚無修補的漏洞不適用上方修補時限；上游一釋出修補，即由閘門攔下並自釋出修補之日起適用上方時限。
- **映像掃描時點**（專案負責人 2026-12-18 決定；M12）：`image-scan` job `MUST` 於 PR、push 到 `main`、`v*` tag 與手動觸發時執行，讓已有修補的 HIGH／CRITICAL 映像漏洞在合併前即被攔下；閘門旗標（`--severity HIGH,CRITICAL --ignore-unfixed --exit-code 1`）不變。每週排程仍只跑依賴掃描（`deps`），不含映像掃描。
- 合併前審查（tasks T172）確認沒有逾期未修補的 Critical／High 漏洞。

## Tasks 階段決議（2026-12-14，專案負責人核准）

`/speckit-tasks` 發現的設計落差（TD-1～TD-5），以及 `/speckit-analyze` 補正時新增的規則（TD-4 量化公式、TD-6；TD-6 於 2026-12-15 第二次 analyze 修訂），負責人依建議裁決：

| # | 落差 | 決議 |
|---|---|---|
| TD-1 | 契約對請求欄位設範圍，會回 400 而不是 spec 規定的 `CAL_*` 錯誤碼 | 請求 schema 只檢查型別，範圍與合法性由領域層驗證（R-17）。回應 schema 不變 |
| TD-2 | 契約測試需要 YAML 解析器，但沒有核准的依賴 | 契約改存 `contracts/openapi.json`，以標準庫讀取；不新增依賴（R-17） |
| TD-3 | 均時差參考來源 NOAA 的授權未查證 | 改用已核准的 PyEphem 產生均時差參考；NOAA 只做本機比對（R-12） |
| TD-4（2026-12-16 修訂） | USNO 遠期資料是否必過 | **2026-12-16 修訂（R3-12，專案負責人核准）**：USNO 官方抽樣涵蓋 1900–2026（歷史與近期實測 ΔT 抽樣年份，必過 `\|Δ\| ≤ 60 秒`），移除 > 2026 年 ΔT 量化公式、NASA GSFC 依賴與 T045 停工門檻；遠期（> 2026）節氣由寿星＋PyEphem 雙算法於 TT 尺度交叉核對（R-04、R-13）。（原 2026-12-14 決議曾對 > 2026 年設 NASA GSFC ΔT 量化公式與 T045 查證門檻，已廢止） |
| TD-5 | `Asia/Tokyo` 是否觸發「當地曆表可能不同」 | 不納入（research R-11 的時區清單） |
| TD-6（2026-12-15 修訂） | 參考交接時刻的秒數接近 :30 時，參考來源與本系統四捨五入可能差 1 分鐘，造成 ±1 分鐘邊界測試與同分鐘規則測試誤判 | **捨入模糊政策**（2026-12-14 專案負責人核准；**2026-12-15 修訂，D1**）：以主要參考（寿星）的精確秒數判定，`\|sec − 30\| ≤ 5 秒` 者標為 `rounding_ambiguous`（5 秒＝實測寿星與 Skyfield 最大差約 3 秒〔R-13〕加餘裕；模糊占比實測約 18.1%——T001 審查者依 R-03 方法寫的原型對 1900–2100 全部 2,412 個「節」量測，整數秒下理論值 11/60 ≈ 18.3%，正式值 `MUST` 由 T043 重新量測〔R5〕）。原 20 秒門檻依 PyEphem 的約 17 秒差異訂定，會讓約 2/3 的交接被列為模糊、削弱 ±1 分鐘斷言，因此廢止；PyEphem 只用於 ±60 秒交叉核對（2026-12-15 起涵蓋 SC-001 抽樣年份與 SC-005 全範圍「節」，R1），不參與模糊判定。門檻屬**測試政策**，以測試政策版本記入 fixture provenance，**不屬**曆法規則版本，也不納入規則指紋（R-07）。測試報告 `MUST` 列出模糊占比。fixture 帶 `rounding_ambiguous`、`T_low`（向下取整分鐘）、`T_high`（向上取整分鐘）。模糊者斷言 `T_low − 1` 分鐘為交接前、`T_high + 1` 分鐘為交接後、本系統捨入後的交接分鐘 ∈ {`T_low`, `T_high`}；同分鐘規則只在非模糊者上測試；非模糊者維持 T−1／T／T+1 斷言。不放寬 ±1 分鐘（R-08） |

### 第二次 `/speckit-analyze` 決議（2026-12-15，專案負責人核准）

| # | 決議 | 落實位置 |
|---|---|---|
| D1 | 修訂 TD-6：模糊門檻改為主要參考（寿星）`\|sec − 30\| ≤ 5 秒`；PyEphem 不參與模糊判定；門檻屬測試政策（記入 fixture provenance），不屬規則版本與規則指紋 | 上表 TD-6；spec Clarifications 2026-12-15；research R-07、R-08、R-13；tasks T024、T043、T044、T092、T102、T107 |
| D2 | SC-005 涵蓋 1900–2100 全部「節」交接（約 2,412 個）；寿星的「節」fixture 延伸到全範圍；PyEphem 交叉與官方抽樣仍只用於 SC-001 抽樣年份（〔PyEphem 部分已由下方 R1 修訂為全範圍「節」〕） | spec SC-005；research R-13；tasks T043、T092、T107 |
| D3 | 依賴漏洞修補時限 Critical 7 日、High 30 日；依賴掃描另以每週排程執行 | 上方「依賴漏洞修補政策」；Constitution Check VII-9；research R-16；tasks T019、T172 |
| D4 | research 層級的決定寫入 spec：農曆編排用精確時刻（FR-011）、1900-01-01～1901-02-18 以寿星為主要參考（FR-013）、USNO ΔT 來源須查證（SC-001〔2026-12-16 R3-12 已移除 > 2026 ΔT 門檻〕）、均時差參考與容差、`date_uncertain`、`calendar` 非法值、SC-009 量測條件 | spec Clarifications 2026-12-15 與對應 FR／SC／Assumptions |

同次決議的其他補正（錯誤回應不回顯未知欄位名稱、旗標 `affected_fields` 的兩類定義、`LunarConversion` 實體、契約 404／405 回應元件等）見 research R-08、R-10、R-17，data-model §1.4、§2.9、§3、§4，以及 tasks 對應任務。

### T001 設計定案審查決議（2026-12-15，專案負責人核准）

T001 報告 `reviews/spec-review-2026-12-15.md` 的全部建議修正經專案負責人 2026-12-15 核准，落實如下（審查問題編號 SPEC-xxx）：

| # | 決議 | 落實位置 |
|---|---|---|
| R0（SPEC-001） | 八字素材 §19 案例 4 更正為 `癸卯 乙丑 丁酉 丙午`（五鼠遁＋寿星查證；素材已由負責人於實作前更正） | spec Clarifications 2026-12-15、US2 #1、SC-003；本表 Constitution Check V-3 與流程第 7 點列；tasks T049a、T049b、T106 |
| R1（SPEC-003） | PyEphem ±60 秒交叉核對擴及 1900–2100 全部「節」（SC-005 全範圍）；官方抽樣範圍不變；原則 V 的解讀改為「每個節都有兩個獨立算法來源＋官方抽樣」 | spec Clarifications 2026-12-15、SC-005、Assumptions；research R-08、R-13；tasks T044、T051；quickstart §4、§7 |
| R2（SPEC-002） | 等級 B／C／D 窗口＝鐘錶讀數落在窗口內的所有真實時刻；跳過的分鐘排除、重複的分鐘兩次都納入；不以 `CAL_NONEXISTENT_LOCAL_TIME`／`CAL_AMBIGUOUS_LOCAL_TIME` 失敗；集合為空時回 `CAL_NONEXISTENT_LOCAL_TIME` | spec Clarifications 2026-12-15、FR-004、FR-022、Edge Cases；research R-10、R-11；data-model §2.1、§2.3、§3；tasks T088、T115、T117、T123、T126 |
| R3（SPEC-004） | T049a 的案例選取限制、寿星 sect 對照與 `not_covered` 組合、除夕農曆年界年柱 `not_covered` | research R-13；tasks T049a |
| R4（SPEC-005） | T040 另禁止 `tools/**` import `skyfield`、`jplephem`，只豁免 `dump_skyfield_delta_t.py`（T049）〔2026-12-16 R3-14 修訂：已移除 T049 與豁免，改為無例外全面禁止〕 | 本表 V-4 列；research R-13；tasks T040；quickstart §7 |
| R5（SPEC-011） | 記錄 5 秒門檻的實測餘裕與模糊占比 18.1%（原型值，T043、T102 重新量測） | spec Clarifications 2026-12-15；上表 TD-6；research R-08、R-13；tasks T043、T102；下方風險表 |
| R6（SPEC-006） | [P] 任務不再同時寫 `research.md`：寫回集中到非 [P] 的 T010a（Phase 1）與 T049c（2C） | tasks T006–T010、T010a、T045、T049、T049c |
| R7（SPEC-007） | data-model 的窗口欄位對齊 openapi `NormalizedMoment`（以 `kind` 區分，`kind = window` 時 `local_standard`、`instant_utc`、`clock_local` 為 `null`） | data-model §2.3、§2.14；openapi 描述；tasks T027 |
| R8（SPEC-008） | 錯誤優先序以 R-10 為準：`CAL_LONGITUDE_INVALID`／`CAL_LONGITUDE_REQUIRED` 先於時區解析錯誤 | data-model §3；research R-10；tasks T090 |
| R9（SPEC-009） | 出生時刻查詢的農曆日期改用 `LunarDateParts`（只有 `year` 必填），缺欄位回 `CAL_INSUFFICIENT_INPUT`；不適用的 `zi_part`、`occurrence` 忽略不回顯 | spec Clarifications 2026-12-15、Edge Cases、FR-004；openapi `LunarDateParts`；python-interface §1；data-model §2.1、§2.2；research R-10；tasks T088、T115、T121、T127 |
| R10（SPEC-010） | 窗口的邊界旗標：時刻類只對等級 A 輸出；`DST_IN_EFFECT` 以窗口任一部分判定 | spec FR-023；data-model §1.4；tasks T117、T125 |
| R11 | 遞移依賴政策 | 上方「Dependency Approval」 |

### T002 設計定案核准與第 2 輪審查決議（2026-12-15，專案負責人核准）

專案負責人於 2026-12-15 以對話核准 T002 設計定案，條件是套用第 2 輪審查報告 `reviews/spec-review-2026-12-15-r2.md`（結論 PASS WITH WARNINGS：P2 1、P3 4）的修正。第 1 輪報告為 `reviews/spec-review-2026-12-15.md`（決議見上表 R0–R11）。落實如下：

| # | 決議 | 落實位置 |
|---|---|---|
| R12（SPEC-R2-001） | 等級 B／C／D 的判定用日期、有效日期、日柱、農曆日期、時辰與晚子時一律以當地標準時刻判定：窗口的實際時刻集合逐一換成標準時刻；不唯一的欄位為 `null`、列入 `undetermined_fields`，附新限制說明 `DATE_AMBIGUOUS_UNDER_DST`。等級 C／D 保留「D 當日晚子時不並列次日候選」的慣例，`LATE_ZI_ADVANCE_POSSIBLE` 改為只在標準時刻窗口含 D 當日 23:00–24:00 時輸出。`ShichenResult.judgment_basis` 的 `clock_shichen_input` 改名為 `local_standard_window`；`CalendarResult.judgment_date`、`effective_date` 改為可為 `null`（契約變更，實作前） | spec Clarifications 2026-12-15、Edge Cases、FR-022、FR-023；research R-11；data-model §1.4、§1.5、§2.3、§2.8、§2.14、§3；openapi `Limitation`、`ShichenResult`、`CalendarResult`；tasks T115–T118、T121、T123、T125、T126；quickstart §5.4 |
| R13（SPEC-R2-002） | 請求欄位 `occurrence` 只檢查型別（不帶 enum），非法值由領域回 `CAL_INVALID_DATETIME`（與 `zi_part` 一致；不論是否適用都須合法）；`Occurrence` 列舉只供回應使用 | spec FR-004、FR-031；research R-10；data-model §2.1；openapi `BirthMomentRequest.occurrence`、`Occurrence`；tasks T090、T094、T094a、T100、T115、T127、T158 |
| R14（SPEC-R2-003） | `kind = window` 的對外表示只有起訖界與起點偏移，列為已知限制（不改契約欄位）；計算以完整集合為準；補 1945-09-21 與 `America/St_Johns` 2010-11-06／07 的測試 | spec Assumptions「窗口的對外表示」、FR-022；research R-11；data-model §2.3；openapi `NormalizedMoment` 描述；tasks T115、T117、T118 |
| R15（SPEC-R2-004） | FR-004 改寫為「觸發條件只適用於等級 A」；FR-023 直接寫出等級 B／C／D 的旗標規則，data-model §1.4 改為展開 | spec FR-004、FR-023、Clarifications 註記；data-model §1.4 |
| R16（SPEC-R2-005） | 八字素材已由負責人升為 v2.1.1 並加勘誤註記；spec 標明素材版本；T049a provenance 記錄素材版本與檔案雜湊，T049b 字面表註明素材版本並核對 | spec「依據素材」、US2 #1、SC-003；本表流程第 7 點列；research R-13；tasks T049a、T049b |

### 第 3 輪獨立審查決議（2026-12-16，專案負責人核准）

第 3 輪獨立審查報告 `reviews/20261215-spec-gemini.md`（結論 FAIL：P1 4、P2 10、P3 1）之全部修正與專案負責人裁決，已於 **2026-12-16** 由專案負責人以對話全數核准。負責人核准的三項總方針：

1. **保留 001 公開 HTTP 端點與共用安全中介層**：藉 001 先行建立全站共用的 `hbof.shared.http` 骨架，並先修妥相關契約、反代理與路徑上限缺陷。
2. **中度精簡過度設計**：移除 TD-4 USNO > 2026 ΔT 硬停止點、移除 `T129` NASA GSFC 月相爬蟲、移除 `T049` `dump_skyfield_delta_t.py`＋AST 豁免、移除生產碼草稿指紋登記表改用測試端 golden snapshot、合併 `T092`／`T107` 雙重 2,412 節遍歷、精簡 `Evidence` 重複欄位、清理 `spec.md` 實作細節滲入與歷史覆寫痕跡。
3. **負 DST 規則**：負夏令時間時區（`dst < 0`，如 `Europe/Dublin` 冬季）視為標準時間（`is_dst = false`、`standard_offset = utcoffset`）。

逐項落實如下（對應 `reviews/20261215-spec-gemini.md` 之 `SPEC-001`～`SPEC-015`）：

| # | 決議 | 落實位置 |
|---|---|---|
| R3-01（SPEC-001） | `contracts/openapi.json` 對齊 Pydantic v2 原生 JSON Schema（`anyOf`、具名子模型 `$ref`、選填請求欄位 `anyOf: [T, null]`）；R-17／T011 比對時明確忽略 FastAPI 自動產生的 `HTTPValidationError` 與 `ValidationError`，並正規化 `anyOf` 分支順序 | `contracts/openapi.json`；research R-17；tasks T011、T100 |
| R3-02（SPEC-002） | `Evidence.lunar_month_source` 與 `Evidence.late_zi_advanced` 改為可為 `null`（DST 不可唯一判定時為 `null`）；精簡 `Evidence` 與 `CalendarResult` 重複欄位並補齊 `required` 宣告 | `contracts/openapi.json`；data-model §2.12、§2.14；tasks T115、T121 |
| R3-03（SPEC-003） | 反事實重算不重走入口範圍檢查（1900–2100）與鐘錶時區解析，改對內部純領域子管線運作並利用 1899／2101 緩衝年；隔離各旗標比對範圍（`NEAR_JIE_TRANSITION` 僅比對節氣與年月柱子管線，`NEAR_SHICHEN_BOUNDARY` 僅比對判定用時刻／時辰／日柱／有效農曆子管線）；`LATE_ZI_HOUR` 固定翻轉 `late_zi_day`（保留當前 `late_zi_hour_stem_basis`） | research R-08；data-model §1.4；tasks T117、T125 |
| R3-04（SPEC-004） | 停用 Uvicorn `--proxy-headers`／`--forwarded-allow-ips`，改以應用層單一最外層 `TrustedProxyMiddleware`（`shared/http/trusted_proxy.py`）統一讀取 `HBOF_TRUSTED_PROXIES`，僅於 socket peer 屬受信任代理時由右向左剝除受信任代理取得 client IP 與 `X-Forwarded-Proto`，內層 `https_guard` 與 `rate_limit` 直接使用解析後結果；明定含 `CORSMiddleware` 之完整洋蔥順序（外→內：`access_log`〔未匹配 404 記 `"<unmatched>"`〕→ `security_headers` → `trusted_proxy` → `https_guard` → `origin_guard`〔拒 `Origin: null`〕→ `CORSMiddleware` → `rate_limit` → `body_limit` → 路由） | 本文件 Constitution Check VII-3／VII-9、Project Structure；research R-09；tasks T060、T063–T069、T161 |
| R3-05（SPEC-005） | 修正真太陽時經度修正公式對 24 小時（86,400 秒）取最接近零的同餘差，修正國際換日線周邊（`UTC+13`／`+14` 配西經，如 `Pacific/Apia`、`Pacific/Kiritimati`）偏移 −24 小時錯一日的缺陷，並補換日線測試 | spec FR-025；data-model §2.4；research R-12；tasks T145 |
| R3-06（SPEC-006） | 負夏令時間時區（`dst() < 0`，如 `Europe/Dublin` 冬季）視為標準時間（`is_dst = false`、`standard_offset = utcoffset`）；補入負 DST 與南半球 DST（`Australia/Sydney` 2024-02-10 跨春節）測試案例 | spec FR-002、FR-003、Assumptions；本文件 Constitution Check II-5；research R-11；data-model §2.3；tasks T088、T115 |
| R3-07（SPEC-007） | 統一非立春「節」交接日規則：僅跨立春且採立春界時頂層 `year_pillar = null`；其餘 11 個節交接日年柱唯一者照常回傳頂層 `year_pillar` 與 `year_pillar_by_boundary` | 本文件 Constitution Check IV-2；data-model §2.14；tasks T116 |
| R3-08（SPEC-008） | `contracts/python-interface.md` §1 補齊 `EphemerisIntegrityError` 及所有公開回傳子型別與列舉；`gregorian_to_lunar` 支援嚴格日期驗證，維持單一領域驗證責任並與 `TID251` 相容 | `contracts/python-interface.md` §1、§3；tasks T082、T136、T137 |
| R3-09（SPEC-009） | 修正 `tasks.md` Phase 1（探查 → 收斂建立 `pyproject.toml`/`uv.lock` → 驗 Trivy／tzdata）、Phase 2C（`T043–T049a` 依賴 `T041`）與 Phase 6／7／8（序列修改 `service.py` 與 `test_log_redaction.py`、最終驗證依賴 `T141`）的依賴倒置與 `[P]` 同檔衝突 | tasks Phase 1、2C、6–8、Parallel Opportunities |
| R3-10（SPEC-010） | 補齊 5 項邊界輸入規則：農曆分階段檢核與公曆極端年份前置處理；`BirthMomentRequest` 缺日期回 `CAL_INSUFFICIENT_INPUT`、雙日期共存回 `CAL_INVALID_DATETIME`；`timezone` 為 `null`/`""`/純空白於出生時刻 vs 農曆轉換端點差異與公農曆端點優先序；`true_solar_time = off` 帶經度時欄位語意；嚴格 `YYYY-MM-DD` 正則與 `longitude` `NaN`/`inf` 交領域回 422（回應禁 `NaN`） | research R-10；data-model §2.1、§2.4、§3；`contracts/openapi.json`；tasks T090、T131、T148 |
| R3-11（SPEC-011） | FastAPI 路由採同步 `def`＋年度快取 per-year `threading.Lock`＋NumPy 向量化求根＋多執行緒並發測試；`fetch_ephemeris.py` 加 timeout（30 秒）／retry（3 次）／`--local-file`／mirror URL 與 Dockerfile 可選 build-arg；容器強制 `--no-dev --no-group tools`、`PYTHONDONTWRITEBYTECODE=1`、Python healthcheck 與驗證不可 import `lunar_python`/`ephem`；`/healthz` 503 限定為 lifespan 未就緒／關閉中探測 | 本文件風險表；research R-03、R-05、R-14、R-17；quickstart §6；tasks T016、T019、T159、T161、T164 |
| R3-12（SPEC-012） | 移除 TD-4 的 USNO > 2026 ΔT 量化公式、NASA GSFC ΔT 依賴與 T045 停工門檻；USNO 官方抽樣涵蓋 1900–2026 抽樣年份（必過 `\|Δ\| ≤ 60 秒`），遠期（> 2026）由寿星＋PyEphem 雙算法於 TT 尺度交叉核對 | 本文件 TD-4、風險表；spec SC-001；research R-04、R-13；quickstart §4、§7；tasks T045、T051、T091 |
| R3-13（SPEC-013） | `body_limit.py` 支援依路徑前綴覆寫上限（`/api/v1/calendar/` 4 KiB，預設可調以相容未來元辰宮模組）；記錄 002 八字流年流日（含 > 2100 干支算術）與 003 紫微五虎遁宮干為 002 啟動時由 `hbof.calendar` 以 MINOR 擴充提供 | 本文件 Constitution Check VII-9、Project Structure、未來下游介面擴充備註；research R-09；tasks T066 |
| R3-14（SPEC-014） | 中度精簡過度設計：移除 `T129` GSFC 月相爬蟲、移除 `T049` `dump_skyfield_delta_t.py`＋AST 豁免（`tools/**` 無例外全面禁止 import `hbof`/`skyfield`/`jplephem`）、移除生產碼草稿指紋登記表改採測試端 golden snapshot、合併 `T092`／`T107` 雙重 2,412 節遍歷、精簡 `Evidence` 重複欄位、清理 `spec.md` 實作細節滲入 | 本文件 V-4、Project Structure；spec.md；research R-04、R-07、R-13；quickstart §4、§7；tasks T024、T030、T040、T049、T092、T107、T129、T165 |
| R3-15（SPEC-015） | 修正 `openapi.json` 括號與重複描述勘誤、統一回應標頭宣告；非敏感公開 GET 端點（`/solar-terms/{year}`、`/lunar/years/{lunar_year}`）採 `Cache-Control: public, max-age=86400`（含出生資料 POST 與所有錯誤回應維持 `no-store`）；明定 T168 驗證報告輸出路徑、T005 跨平台 lockfile 驗證並更新 `checklists/requirements.md` | `contracts/openapi.json`；research R-09；`checklists/requirements.md`；tasks T005、T067、T168 |

### 合併前審查決議（2026-12-17，專案負責人核准）

合併前獨立審查（T169 `reviews/20261217-code-claude.md`、T170 `reviews/20261217-qa-claude.md`、T171 `reviews/20261217-coordinator-claude.md`；整合結論 APPROVED WITH WARNINGS，P0 0、P1 0、P2 2、P3 10、待確認 1；R-001、R-002 為合併阻擋項）之後，專案負責人於 **2026-12-17** 作出下列決議。依 T171 §4.3 裁決，這些都不涉及 NON-NEGOTIABLE 條款，也不是憲法偏離（不列 Complexity Tracking）；改變或例外 spec `MUST` 的部分已寫回 spec。各項由 tasks T172 的合併前補正追蹤。

| # | 決議 | 核准 | 落實位置 |
|---|---|---|---|
| M1（R-001 第 3 點） | 「該年立春」＝絕對時刻換算為 UTC+8 後之公曆年份的立春（與 `lunar_table_basis = utc_plus_8` 一致；不受輸入時區影響，FR-009）。取代實作初期的 UTC 年規則（tasks T099 補正）。屬領域規則裁決，依憲法開發流程第 5 點記錄於本表與 research | Approved 2026-12-17 — 專案負責人 | spec Clarifications 2026-12-17；data-model §2.12（`lichun_instant_utc`）、§2.14（`is_after_lichun`）；research R-08「該年立春」；tasks T099 |
| M2（R-001 第 1 點） | FR-022 例外：等級 B／C／D 窗口換算 UTC+8 後跨元旦，「該年立春」不唯一時，`is_after_lichun` 與 `evidence.lichun_instant_utc` 為 `null`，`is_after_lichun` 列入 `undetermined_fields`，不另附限制說明代碼；年柱不受影響。選方案 (A)（只改文件），不新增限制說明代碼、不改契約與 golden snapshot | Approved 2026-12-17 — 專案負責人 | spec Clarifications 2026-12-17、FR-022；data-model §2.14；research R-08 |
| M3（R-001 第 2 點） | FR-030 例外：規則版本首次發布前（尚無該版本的發布 tag，且未合併至 `main`），規則、預設值、敏感區間或規則資料 `MAY` 在該版本內修正、不升版，仍附回歸測試；發布後一律升版。實例：`ROK` 於未發布的 `1.0.0` 內加入「當地曆表可能不同」清單（T165 golden snapshot 已更新） | Approved 2026-12-17 — 專案負責人 | spec Clarifications 2026-12-17、FR-030；research R-07、R-11；tasks T124、T165 |
| M4（R-003） | 帶末尾斜線的已知路徑回 404 `API_NOT_FOUND`（契約的全域回應），不回 307 轉址：`create_app()` 以 `redirect_slashes=False` 建立 FastAPI app；依輕量變更規則先補失敗的回歸測試再修 | Approved 2026-12-17 — 專案負責人 | `backend/src/hbof/main.py`；`tests/contract/test_error_code_matrix.py`、`tests/integration/test_log_redaction.py`；tasks T172 與 Red／Green 紀錄 |
| M5（R-008 政策部分） | Trivy 閘門採 `--ignore-unfixed`：已有修補的 HIGH／CRITICAL 阻擋，上游尚無修補者只在報告步驟列出供追蹤。base image digest 釘選仍待有 Docker 的環境處理 | Approved 2026-12-17 — 專案負責人 | 上方「依賴漏洞修補政策」；`.github/workflows/backend-ci.yml`；quickstart §6 |
| M6（R-011） | 模組邊界 lint 擴大：Ruff `TID251` banned-api 加入 `hbof.calendar.application`、`hbof.calendar.data`（`hbof/calendar/**` 與 `tests/**` 的豁免不變）；架構測試另檢查 `hbof.calendar` 以外的模組只匯入公開介面，`hbof.calendar.api` 只由 `hbof.main` 掛載。於合併前完成，不等 Feature 002 | Approved 2026-12-17 — 專案負責人 | `backend/pyproject.toml`；`tests/unit/test_architecture_boundaries.py`；contracts/python-interface §1 |
| M7（細化，非 spec 變更） | 實作期間同日核准、只細化 spec 未規定之處的決議（T171 §4.3 裁定不構成 spec 缺口）：`NEAR_SHICHEN_BOUNDARY` 等距取較早邊界、限制說明 `affected_fields` 對照表、轉換結果 `rule` 一律為預設設定的 `rule_manifest()`、OpenAPI 比對忽略 `"default": null`、`logging.raiseExceptions = False` | Approved 2026-12-17 — 專案負責人 | data-model §1.2（時辰邊界）、§1.5（限制說明 `affected_fields`）；contracts/python-interface §3（`rule_manifest()`、轉換結果 `rule`）；research R-09、R-17；tasks T125、T136 |

R-002（CI 與 T164 容器驗證）已於 PR #1 處理：第三次 CI（`fb10d53`，`backend-ci` run `50107959916`、`codeql` run `50107959880`）全部通過，T164 依 `docker` job 結果勾選（`verification-report.md` §9）。其餘 P3（R-004～R-007、R-009、R-010、R-013 與 R-008 digest 部分）依 T171 §4.6 於合併後追蹤。

### 合併核准決議（2026-12-18，專案負責人核准）

T172 合併核准時，專案負責人於 **2026-12-18** 在對話中核准下列四項（M8–M11）；M12 為同日合併後追加的決議（AI 依負責人指示代填核准紀錄）。都不涉及 NON-NEGOTIABLE 條款，也不是憲法偏離（不列 Complexity Tracking）。

| # | 決議 | 核准 | 落實位置 |
|---|---|---|---|
| M8（T171 §6；FR-030 與憲法原則 III） | spec FR-030「首次發布前」例外（M3）**不構成**對憲法原則 III「權重或預設值變更 `MUST` 升版」的偏離：未發布的規則版本沒有需要依舊版本重算比對的歷史結果；`ROK` 屬地區規則資料。不需 Complexity Tracking 條目 | Approved 2026-12-18 — 專案負責人 | 本檔 Constitution Check III-3；spec FR-030、Clarifications Session 2026-12-17 |
| M9（T172 第 6 項） | 首次 CI 的 Gitleaks 命中與 `docker` 失敗視為**已清除**：Gitleaks 命中皆為已查證的誤報，以只涵蓋該指紋的 `.gitleaksignore` 處理；`docker` 失敗已以回歸測試修正並經 CI 驗證。不需再次審查，T171 裁決維持 APPROVED WITH WARNINGS | Approved 2026-12-18 — 專案負責人 | `verification-report.md` §9；tasks T164、T172 |
| M10（T171 §6；憲法 Sync Impact Report） | 憲法 PATCH 修訂（2.0.0 → 2.0.1）：已結案的 `TODO(MVP_SCOPE)`（2026-12-12）與 `TODO(CALENDAR_LIB)`（OD-01，2026-12-14）移出 Deferred TODOs 並就地記錄結案內容；不改任何原則條文 | Approved 2026-12-18 — 專案負責人 | `.specify/memory/constitution.md`（Sync Impact Report、Version 2.0.1）；`AGENTS.md` |
| M11（plan「依賴漏洞修補政策」，D3） | 沒有逾期未修補的 Critical／High 依賴漏洞：`deps` job 通過。`image-scan` job 只在 push 到 `main`／`v*` tag 與手動觸發時執行，PR 上未執行；合併後第一次推送到 `main` 時 `MUST` 確認其結果，列為合併後追蹤，**不視為已完成**。2026-12-18 合併後首次執行（run `50285535477`）失敗（3 筆已有修補的 HIGH），已修正。**合併後追蹤已完成（2026-12-18）**：PR #2 合併到 `main`（`dae79f5`）後 `backend-ci` run `50290814650` 的 `image-scan` 通過，M11 至此成立，見 `verification-report.md` §10。（上述「PR 上未執行」為當時行為；2026-12-18 起 PR 亦執行，見 M12） | Approved 2026-12-18 — 專案負責人 | `verification-report.md` §5、§9、§10；tasks T172 |
| M12（M11 合併後追蹤的改善；plan「依賴漏洞修補政策」） | `image-scan` job 也在 `pull_request` 上執行（`if: github.event_name != 'schedule'`），讓已有修補的 HIGH／CRITICAL 映像漏洞在合併前即被攔下；保留 push 到 `main`／`v*` tag 與手動觸發，每週排程不加映像掃描。閘門旗標（`--severity HIGH,CRITICAL --ignore-unfixed --exit-code 1`）不變。背景：PR #1 時 `image-scan` 依設計略過，合併後 `main` 才因 3 筆已有修補的 HIGH 轉紅（run `50285535477`，PR #2 修正）。`image-scan` 自行建置映像，不重用 `docker` job 的映像（重用需新增未釘選的 artifact 上傳／下載 action）；不使用 secrets，fork PR 可照常執行 | Approved 2026-12-18 — 專案負責人（AI 依負責人指示代填） | `.github/workflows/backend-ci.yml`（`image-scan`）；`backend/tests/unit/test_backend_ci_workflow.py`；research R-16；quickstart §6；`verification-report.md` §11 |

### 後續追蹤（不屬本 Feature 任務）

- **憲法 Sync Impact Report**：`TODO(CALENDAR_LIB)` 已隨 OD-01 結案，但 `.specify/memory/constitution.md` 頂部的 Sync Impact Report 仍列為 Deferred TODO。更新它屬憲法修訂（PATCH），`MUST` 另行取得專案負責人核准後依憲法修訂程序辦理；本 Feature 不修改憲法（T001 審查「需要人工確認」第 5 項，2026-12-15）。**追蹤人**：專案負責人。**處理時點**：Feature 001 合併前（T172）一併提請核准（第 2 輪審查「需要人工確認」第 5 項，2026-12-15）。**結案**：專案負責人 2026-12-18 核准 PATCH 修訂 2.0.0 → 2.0.1（上方 M10）。
- **審查設定檔**：T001 審查建議建立 `docs/review-profile.md`；負責人 2026-12-15 決定本次不建立，保留為建議。

## Spec 問題（暫定設計已隨 OD-09 核准；2026-12-14 已寫回 spec.md Clarifications Session 2026-12-14）

| ID | 位置 | 問題 | 本計畫的暫定設計 |
|---|---|---|---|
| S-1 | FR-004、Edge Cases vs FR-032 | FR-004 要求重複時刻錯誤「附兩個候選」絕對時刻；FR-032 要求錯誤回應不得含出生時刻明文 | 候選只以 `{occurrence, utc_offset, is_dst}` 表達；不存在時刻只附前後偏移與跳過的分鐘數。資訊與附時刻等價（呼叫端已知鐘錶時刻），但不含日期時刻 |
| S-2 | FR-021、FR-022、FR-003 | 等級 B 的時辰輸入，是鐘錶時間還是標準時間？在 DST 期間，鐘錶時間的時辰換算成標準時刻後會跨兩個時辰 | 視為鐘錶時間的區間，再換算成標準時刻窗口。若跨兩個時辰，時柱與時辰列為不可判定，並加 `HOUR_AMBIGUOUS_UNDER_DST`。窗口內含 DST 切換或偏移變更時的定義見「T001 設計定案審查決議」R2（2026-12-15）；DST 期間（不限切換日）日期與晚子時的判定見「T002 設計定案核准與第 2 輪審查決議」R12 |
| S-3 | FR-005、FR-019 | 農曆輸入加上 23:00–24:00 時，農曆日期是「鐘錶當日」還是「已依晚子時進位的日期」？ | 一律視為鐘錶當日（民用日期）的農曆日期，再走相同路徑 |
| S-4 | FR-011、FR-013、SC-002 | spec 規定置閏規則，並要求 100% 符合權威曆表，但沒有說明 1929 年前（北京地方時）的歷史曆表與現代規則不一致時該怎麼處理 | OD-03 已核准選項 H（2026-12-14），覆寫表治理已寫回 spec FR-011、FR-013、SC-002 |
| S-5 | SC-001 | 2100 年的節氣在不同參考來源間，會因時間尺度（UT1 外推 vs UTC 固定）不同而相差可能超過 1 分鐘；spec 沒有定義遠期時間尺度 | 見 OD-05（D-TIME）。遠期基準採 TT 輸出的來源＋定義式換算 |
| S-6 | US5 #1 | 首爾經度案例預期 −32 分鐘（中央經線 135°），但 `Asia/Seoul` 在 1954-03-21～1961-08-10 為 +08:30 | 測試日期 `MUST` 選在 +09:00 期間；這不是 spec 錯誤，只是測試資料選擇的注意事項 |

## Project Structure

### Documentation (this feature)

```text
specs/001-calendar-foundation/
├── plan.md              # 本文件
├── research.md          # Phase 0：選型、時間尺度、農曆歷史差異、參考來源、安全設計
├── data-model.md        # Phase 1：代碼表、實體、計算流程
├── quickstart.md        # Phase 1：驗證與執行指南
├── contracts/
│   ├── openapi.json         # 公開 HTTP 契約（OpenAPI 3.1）
│   └── python-interface.md  # 程式內介面契約（FR-033）
├── checklists/          # 既有（/speckit-specify 產出）
├── tasks.md             # Phase 2（/speckit-tasks 產出，本指令不建立）
└── lunar-override-review.md  # 實作期產出（tasks T138、T139）：農曆月首差異與覆寫候選，供 T140 逐列核准
```

### Source Code (repository root)

```text
backend/
├── pyproject.toml                  # uv 專案；ruff、pyright、pytest 設定；requires-python 3.14
├── uv.lock
├── Dockerfile                      # 多階段：builder 下載並驗證星曆；runtime 為非 root、唯讀
├── scripts/
│   └── fetch_ephemeris.py          # 只用標準庫：下載 DE440s（timeout／retry／--local-file／mirror）並驗證 SHA-256
├── src/hbof/
│   ├── main.py                     # create_app()：掛載 middleware 與 router；正式環境關閉 /docs
│   ├── shared/                     # 無業務狀態的橫切基礎設施（憲法 VIII 允許）
│   │   ├── config.py               # 標準庫 env 解析 → frozen dataclass；啟動時驗證 CORS 設定
│   │   ├── errors.py               # ErrorResponse、API_* 錯誤碼、exception handlers（不回顯輸入）
│   │   ├── logging.py              # 白名單 JSON formatter
│   │   └── http/
│   │       ├── trusted_proxy.py    # 單一反代理標頭解析：由右向左剝除受信任代理、輸出解析後 client IP 與 scheme
│   │       ├── rate_limit.py       # token bucket（可注入時鐘、key 上限、IPv6 /64）
│   │       ├── origin_guard.py     # 不允許的 Origin（含 Origin: null）→ 403
│   │       ├── https_guard.py      # 正式模式：非 https → 403；HSTS
│   │       ├── body_limit.py       # 可依路徑前綴覆寫（/api/v1/calendar/ 4 KiB；相容後續元辰宮模組）
│   │       ├── security_headers.py
│   │       └── access_log.py       # 路由樣板、狀態碼、耗時；未匹配 404 記 "<unmatched>"，不記錄 query 或 body
│   └── calendar/                   # 共用曆法基礎層（唯一實作）
│       ├── __init__.py             # 公開介面（contracts/python-interface.md）
│       ├── domain/                 # 純函式：不 import FastAPI、skyfield、zoneinfo
│       │   ├── models.py           # frozen dataclass 與 enum
│       │   ├── errors.py           # CalendarError、CalendarErrorCode
│       │   ├── settings.py         # 設定、預設、版本摘要代碼
│       │   ├── rule_version.py     # CALENDAR_RULE_VERSION 與 RuleManifest（純生產碼，無草稿登記表）
│       │   ├── sexagenary.py       # 甲子、五虎遁、五鼠遁、日柱錨點
│       │   ├── shichen.py          # 時辰區間與晚子時
│       │   ├── solar_terms.py      # 節氣代碼表、捨入、節區間、立春判定
│       │   ├── lunar_builder.py    # GB/T 規則：朔＋中氣 → 農曆月表（純函式）
│       │   ├── lunar_calendar.py   # 雙向換算＋覆寫表套用
│       │   ├── true_solar_time.py  # 校正公式（輸入均時差）
│       │   ├── data_quality.py     # 等級判定與窗口
│       │   └── flags.py            # 旗標與反事實重算
│       ├── astronomy/              # adapter：只有這裡 import skyfield
│       │   ├── ephemeris.py        # 本機載入與 SHA-256 驗證
│       │   ├── ephemeris_manifest.json
│       │   ├── time_scale.py       # D-TIME 時間尺度政策
│       │   ├── events.py           # 節氣與朔的求根（自寫二分法＋NumPy 向量化求值）
│       │   └── equation_of_time.py
│       ├── timezone/
│       │   ├── resolver.py         # zoneinfo＋tzdata：鐘錶時刻 → 絕對時刻、fold、標準偏移
│       │   └── tzdb_rules.py       # tzdata.zi：標準時偏移與 SAVE（2026-12-23）
│       ├── data/
│       │   ├── lunar_authority_overrides.csv   # OD-03／OD-04（已核准）；每列附來源並經逐列核准
│       │   └── local_lunar_table_regions.py    # 「當地曆表可能不同」時區清單
│       ├── application/
│       │   └── service.py          # CalendarService：組裝管線與年度快取（含 per-year lock）
│       └── api/
│           ├── router.py           # 5 個端點（同步 def），只呼叫 CalendarService
│           └── schemas.py          # Pydantic（strict、extra=forbid；settings 輸入例外，值由領域驗證）
├── tests/
│   ├── conftest.py                 # 網路封鎖、service fixture、合成金絲雀
│   ├── unit/calendar/              # 領域純函式（合成事件，透過 Protocol 接縫）
│   ├── reference/
│   │   ├── fixtures/               # *.csv＋*.provenance.json（OD-06 已核准）
│   │   ├── tools/                  # 獨立 fixture 產生腳本（無例外全面禁止 import hbof／skyfield／jplephem）
│   │   └── test_*.py               # SC-001／002／003／005／006
│   ├── contract/                   # OpenAPI 契約與錯誤碼
│   ├── integration/                # parity、security、log redaction、determinism
│   └── perf/                       # SC-009（marker: perf）
└── .cache/                         # git-ignored：ephemeris/、reference-raw/

.github/workflows/backend-ci.yml    # lint、type、tests、gitleaks、依賴掃描；main：Trivy image、CodeQL（視 OD-08）
compose.yaml                        # 選用：本機以容器啟動單一服務（憲法 SHOULD：Docker Compose）
```

**Structure Decision**：採用 `backend/`。本功能沒有前端，所以不建立 `frontend/`。

- 套件名稱 `hbof`（Half a Book of Fate）。
- 曆法層是 `hbof.calendar` 子套件；後續的 `hbof.bazi`、`hbof.ziwei` 是平行的領域模組，只透過 `hbof.calendar` 的公開介面使用曆法能力。
- `hbof.shared` 只放沒有業務狀態的橫切基礎設施（錯誤框架、日誌、HTTP 防護）。
- `.gitignore` 須新增 `*.bsp`、`backend/.cache/`（交由 Setup 任務處理）。

## Complexity Tracking

> **Fill ONLY if Constitution Check has non-NON-NEGOTIABLE deviations that must be justified.**
> **APPROVAL GATE**: Every deviation listed below MUST obtain explicit **Project Owner approval (status + date)** BEFORE running `/speckit-tasks` or starting implementation. Deviations apply ONLY to this feature and do not automatically carry over.
> **PROHIBITED**: Do NOT use this table to exempt `NON-NEGOTIABLE` clauses (Principles II, V, VI, and Principle VII core security baselines).

| Deviated Clause | Why Needed | Impact & Risks | Simpler Alternative Rejected Because | Owner Approval (Approved/Pending + Date) |
|---|---|---|---|---|
| （無） | Constitution Check 沒有發現對任何強制條款的偏離。依賴核准、領域資料決策與 spec 疑義屬治理程序的同意事項，列於「Owner Decisions」，不是偏離 | — | — | — |

## 風險與未查證事項

| 風險 | 影響 | 緩解 |
|---|---|---|
| ΔT 與時間尺度：參考來源在遠期採 UT1 外推 | SC-001 的 2100 年斷言可能失敗 | OD-05 D-TIME；遠期基準以寿星換回 TT 後依定義式換 UTC（R-04）；仍失敗時停止並提報，不放寬容差 |
| 1899–1911 清代曆書與現代規則的差異數量未知 | 覆寫表大小未知；SC-002 可能出現大量不一致 | 實作早期就跑逐日比對並產出差異清單，交負責人審核（OD-03） |
| 寿星上游授權不明確；.NET 表資料源自 Calendrical Calculations 與汪建民著作 | 參考 fixture 的授權鏈 | 只提交衍生的日期與時刻事實；商業化前建議諮詢律師（R-13，不構成法律意見） |
| Skyfield 未宣告支援 3.14；寿星 1899–1900 修正表未與中研院逐月核對；Trivy 是否支援 `uv.lock`；Starlette 1.10 的 TestClient 是否仍需 httpx | 實作時可能需要調整 | 列為 Setup／Foundational 任務的驗證項，並把結果寫回 research.md |
| 浮點運算的跨平台差異 | 理論上只在交接時刻恰好落在 :30 秒附近時影響捨入 | 鎖定版本、以 Docker 為準；確定性測試在 CI 容器中執行 |
| 並發冷快取與 Skyfield 執行緒安全 | 多執行緒並行冷年份查詢可能阻塞 event loop、重複求根，或引發共用 Skyfield `Timescale`／`SPK` 競態 | FastAPI 路由採同步 `def`（threadpool，避免阻塞 event loop 與 `/healthz`）、年度快取加 per-year `threading.Lock`、以 NumPy 向量化求根大幅壓低冷延遲，並新增多執行緒並發整合測試（R-03、R-14、R3-11） |
| JPL FTP 單點故障（`ssd.jpl.nasa.gov`） | JPL FTP 短暫中斷時導致 CI cache miss 或容器建置無法取得 `de440s.bsp` | `fetch_ephemeris.py` 支援逾時（30 秒）、指數退避重試（3 次）、`--local-file` 與可選 mirror URL（均強制 SHA-256 驗證）；Dockerfile 支援可選 build-arg 注入本機星曆檔（R-05、R3-11） |
| TD-6 的 5 秒門檻依 TT 實測差（約 3 秒）訂定；1972 年前的民用時刻另含寿星與 Skyfield 的 ΔT 模型差 | 非模糊參考時刻仍可能與本系統差 1 分鐘 | T001 審查者原型（依 R-03 方法，非正式實作）對全部 2,412 個「節」實測民用尺度最大差 3.30 秒（1900–1971）、2.36 秒（1972–2016）、2.78 秒（2017–2026）、2.57 秒（2027–2100），餘裕約 1.7 秒，非模糊者捨入分鐘不同 0 筆（R-13、R5）。正式值由 T102 量測並記入報告；依停止規則提報（T102），`MUST NOT` 自行擴大門檻；門檻變更屬測試政策變更，須負責人核准並重產 fixture |
| 單 worker 的行程內限流 | 水平擴充時限額會倍增 | OD-10；正式上線前在邊緣加限流 |
| 真太陽時在遠期使用 UTC 而非 UT1 | 2035 年後可能與真正的視太陽時相差數十秒到數分鐘 | 依 FR-025 的公式實作，並在 research 記錄為已知限制 |
| 時區只能推定國別（「當地曆表可能不同」） | 漏判或誤判旗標 | 清單屬規則版本的一部分；日本（`Asia/Tokyo`）依 TD-5 不納入 |

### 未來下游介面擴充備註（SPEC-013，R3-13）

本 Feature 不預先建立尚未被 spec 採納的介面（憲法 VIII）；記錄以下擴充點，於 Feature 002 啟動時由 `hbof.calendar` 以 MINOR 擴充提供，避免下游模組重複實作干支算法或破壞 `TID251` 模組邊界：

- **002 八字流年／流月／流日**：推算多年流年與流日干支（含 2025 年後出生者大運流年跨越 > 2100 年之純干支算術，不需完整時區／農曆／旗標管線）。
- **003 紫微斗數五虎遁安十二宮宮干**：依年干起五虎遁推算十二宮宮干之輕量純函式入口。

## 附錄：DE440s 鎖定值（研究期首次信任值）

- 來源：`https://ssd.jpl.nasa.gov/ftp/eph/planets/bsp/de440s.bsp`（HTTP `Last-Modified: Tue, 22 Dec 2020 00:56:36 GMT`）
- 大小：32,726,016 bytes
- SHA-256：`c1c7feeab882263fc493a9d5a5b2ddd71b54826cdf65d8d17a76126b260a49f2`（2026-12-14 下載到 scratch 目錄計算，未進 repo）
- 寫入 `ephemeris_manifest.json` 前，`MUST` 從不同網路或時間再下載一次比對（JPL 沒有發布官方 checksum）。
