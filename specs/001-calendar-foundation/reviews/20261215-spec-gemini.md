# spec 審查報告：001-calendar-foundation

## 1. 審查資訊

| 項目 | 內容 |
|---|---|
| 角色 | `spec`（依 tasks 判斷：僅完成設計定案審查 T001–T002，尚無任何實作程式碼與實作 task 完成） |
| 審查 agent | Antigravity（Gemini） |
| skill 版本 | sdd-review 1.0.0 |
| 專案設定檔 | 無（專案尚未建立 `docs/review-profile.md` 或 `.review-profile.md`），暫用設定見下方 |
| 日期 | 2026-12-15 |
| Feature | `specs/001-calendar-foundation` |
| Commit | `d84e1c1f20cfcbb995e38f3cdb93bff6d6d4b5fe`；未提交變更：無 |
| 涵蓋 task | T001–T172（共 184 項任務，含 12 項子編號；已完成：T001、T002） |
| 不在範圍 | 未審程式碼（尚未開始實作）；依 `common-rules.md` §1.5 未閱讀既有審查報告 `reviews/spec-review-2026-12-15.md` 與 `reviews/spec-review-2026-12-15-r2.md` 以維持獨立性；未連網查詢 USNO／CWA／JPL 外部服務 |
| 上一輪報告 | 無（首次獨立審查） |

### 暫用專案審查設定（從專案文件整理）

- **框架與技術棧**：GitHub Spec Kit（`.specify/`）；後端 Python 3.14＋FastAPI（Modular Monolith，本 Feature 無前端、無 PostgreSQL、無 LLM）；報告語言 `zh-TW`（保留 RFC 2119 關鍵字與程式碼識別碼）。
- **必讀**：`AGENTS.md`、`.specify/memory/constitution.md`（v2.0.0）、`專案素材/li-fa-he-xin.md`、`專案素材/ba-zi-kai-fa-zi-liao-gui-ge-shu.md`（v2.1.1）、`專案素材/zi-wei-dou-shu-kai-fa-gui-ge.md`、`specs/001-calendar-foundation/{spec,plan,research,data-model,quickstart,tasks}.md`、`contracts/{openapi.json,python-interface.md}`、`checklists/requirements.md`。
- **文件位置**：Active feature 見 `.specify/feature.json`（`specs/001-calendar-foundation`）；ADR 角色由 `research.md` 與 `plan.md`（Owner Decisions／Complexity Tracking）承擔；報告資料夾為 `specs/001-calendar-foundation/reviews/`。
- **Constitution 重點**：Principle II（確定性純函式核心、NON-NEGOTIABLE）、Principle III（流派參數化）、Principle IV（證據與明示不確定）、Principle V（Red-first TDD 與獨立參考基準、NON-NEGOTIABLE）、Principle VI（安全倫理紅線、NON-NEGOTIABLE）、Principle VII（隱私資安底線 NON-NEGOTIABLE、公開端點防護）、Principle VIII（Modular Monolith、單一曆法層、KISS/YAGNI/DRY）。
- **架構邊界**：`API → CalendarService → domain`（`domain/` 不可依賴 FastAPI、Skyfield、zoneinfo I/O）；其他模組只從 `hbof.calendar` 匯入；`tests/reference/tools/` 禁止 import `hbof`、`skyfield`、`jplephem`。
- **可執行指令**：唯讀 Python 驗證腳本與 `git` 唯讀指令；不修改專案檔、不連網。

## 2. 審查摘要

本次針對 `001-calendar-foundation` 全套開發文件（`spec.md`、`plan.md`、`research.md`、`data-model.md`、`contracts/`、`quickstart.md`、`tasks.md`、`checklists/requirements.md`）並對照憲法 v2.0.0 與上下游領域素材（曆法核心、八字、紫微斗數）進行獨立審查，特別聚焦「過度開發／規格膨脹」、「結構優化」與「未想到的盲點」。

整體而言，曆法領域知識考據嚴謹、安全意識高，但文件已累積至約 450 KB、184 項任務，呈現明顯的**過度規格化、過度工程化與跨文件重複**，且在實作可行性、契約一致性與跨層整合上存在 **4 項 P1 阻擋缺陷**（OpenAPI 契約對 FastAPI＋Pydantic v2 不可滿足、`Evidence` 必填不可空欄位與 DST 不可判定情境直接矛盾、反事實重算在年份／DST 邊界會崩潰或污染證據、反代理標頭雙層重複處理將導致正式環境誤拒流量）與 **10 項 P2 缺陷／風險**（含國際換日線真太陽時錯一天、負 DST 時區行為反常、並發執行緒安全未設計、全域 4 KiB 限制將阻礙未來元辰宮模組等）。建議在動工前先修正 P1 契約與設計缺陷，並適度瘦身過度工程化項目，再進入實作。

**結論：FAIL**

| P0 | P1 | P2 | P3 | 待確認 |
|---|---|---|---|---|
| 0 | 4 | 10 | 1 | 0 |

## 3. 問題清單

### SPEC-001 [P1] `contracts/openapi.json` 與 R-17／T011 契約相等檢查對 FastAPI＋Pydantic v2 不可滿足

- **證據等級**：程式碼確認
- **類型**：缺陷
- **位置**：`specs/001-calendar-foundation/contracts/openapi.json`（L516–L2193）、`specs/001-calendar-foundation/research.md`（R-17，L451–L458）、`specs/001-calendar-foundation/tasks.md`（T011，L79–L84；T100，L425–L428）
- **對應規範**：spec FR-036、constitution「契約、資料與跨模組工程標準」（OpenAPI 單一真相）
- **描述**：`research.md` R-17 與 `tasks.md` T011 規定契約測試必須比對 `app.openapi()` 與手寫 `contracts/openapi.json`，要求每個 component schema 的 `required`、`type`、`enum`、`const`、`oneOf`／`discriminator` 與 `$ref` 目標完全相等（僅忽略 `description`、`examples`、`summary`、`title`、`x-*`），且禁止以 `app.openapi()` 覆寫契約檔。然而手寫的 `contracts/openapi.json` 大量採用 Pydantic v2 `model_json_schema()`／FastAPI `app.openapi()` **不會產生**的 JSON Schema 結構。
- **發生條件**：只要依 T100 以標準 Pydantic v2 `BaseModel` 撰寫 `api/schemas.py` 並執行 T011 的契約相等測試即必然失敗。
- **實際影響**：T011 是所有契約測試（T082b、T094、T108、T121、T133、T149、T158）的基礎；此不一致會阻擋整個 US1–US5 實作流程，迫使開發者撰寫脆弱的客製化 OpenAPI AST 改寫器或違反 R-17 回頭大改契約。
- **證據**：
  1. `openapi.json` 有 21 處 nullable `$ref` 使用 `"oneOf": [{"$ref": "..."}, {"type": "null"}]`（如 L1200、L1841–L1978），但 Pydantic v2 對 `Model | None` 預設輸出 `"anyOf"`。
  2. `openapi.json` 有 19 處 nullable 基本型別使用 `"type": ["string", "null"]`／`"enum": ["PRECISION_INSUFFICIENT", null]`（如 L1193、L1279–L1325、L1466、L1895、L1944–L1956、L2132），但 Pydantic v2 一律輸出 `"anyOf": [{"type": "..."}, {"type": "null"}]`，不輸出陣列 `type`。
  3. `TimeInput`（L1068–L1129）在 `oneOf` 內嵌三個匿名 inline object，而 Pydantic v2 的 discriminated union 會將子模型提升為 `components/schemas` 具名 schema 並以 `$ref`＋`discriminator.mapping` 引用；同理 `ErrorResponse.error`、`details`、`RuleManifest.ephemeris`、`CandidateSet.transition`、`Evidence.jie_interval`、`Evidence.day_pillar_anchor` 皆為 inline object，Pydantic v2 巢狀 `BaseModel` 會獨立出 `$ref`。
  4. FastAPI 對具 Pydantic body 或 typed path 參數（如 `year: int`）的路由會自動於 `components/schemas` 注入 `HTTPValidationError` 與 `ValidationError`，R-17 忽略清單未排除。
  5. 請求模型中選填但不可為 `null` 的欄位（如 `GregorianDateParts.month/day` L1009–L1014、`BirthMomentRequest.timezone/occurrence/longitude` L1152–L1163、`CalendarRuleSettingsInput` 各欄）在契約為非 nullable 的 `"type": "integer"`／`"string"`，若在 Pydantic v2 宣告為 `int | None = None` 會變成 `anyOf` 含 `null` 且誤接受 `null`。
- **改善方向**：實作前擇一定案：(a) 調整 `contracts/openapi.json` 使其採用 Pydantic v2 原生相容的 JSON Schema 結構（`anyOf`、具名子模型 `$ref`、清楚定義選填欄位的 nullability），並在 R-17 正規化規則中明確處理 `HTTPValidationError`/`ValidationError` 與 JSON Schema 語意等價（將 `oneOf/anyOf [T, null]` 與 `type: [T, null]` 正規化）；或 (b) T011 改為語意層級的 OpenAPI 契約比對（驗證每個端點輸入／輸出型別與欄位集合相容），避免把 Pydantic JSON Schema 序列化格式當作語意錯誤。

---

### SPEC-002 [P1] `Evidence` 契約的必填不可空欄位（`lunar_month_source`、`late_zi_advanced`）與 DST 不可判定情境直接矛盾

- **證據等級**：程式碼確認
- **類型**：缺陷
- **位置**：`specs/001-calendar-foundation/contracts/openapi.json`（`Evidence`，L1719–L1810）、`specs/001-calendar-foundation/data-model.md`（§2.12，L329–L340；§2.14，L374–L380）、`specs/001-calendar-foundation/tasks.md`（T115 (a)/(b)/(e)，L535–L539；T121，L604）
- **對應規範**：spec FR-022、FR-028、constitution 原則 IV（不可判定時不得捏造）
- **描述**：第 2 輪修訂（SPEC-R2-001）已將 `CalendarResult.judgment_date`、`effective_date`、`lunar_date_original`、`lunar_date_effective` 改為可為 `null` 以表達 DST 期間日期不唯一，但同步遺漏了 `Evidence` 物件內對應的相依欄位：`evidence.lunar_month_source` 與 `evidence.late_zi_advanced` 在契約中仍是必填且**不可為 `null`**。此外 `data-model.md` §2.12 列出 `Evidence.true_solar_time`，但 `openapi.json` 未將其納入 `Evidence.required`，`Evidence.jie_interval` 內 4 個子欄位亦漏設 `required`。
- **發生條件**：
  1. T115 (b)（`Asia/Taipei` 1979-08-15 等級 C `no_advance`）：`effective_date = null`、`lunar_date_effective = null`；若該日落在農曆初一（例如台灣 1979 DST 期間的 1979-07-24 閏六月初一，或南半球 `Australia/Sydney` 2024-02-10 春節），兩個候選日跨不同農曆月，甚至可能一邊為 `astronomical` 一邊為 `authority_override`，此時不存在單一 `lunar_month_source`。
  2. T115 (e)（`Asia/Taipei` 1979-09-30 等級 B 晚子時 `advance`）：標準時刻窗口為 22:00–24:00，前半段屬亥時（未進位）、後半段屬晚子時（已進位），`shichen = null`、`effective_date = null`；同理 T115 (a)（1979-08-15 等級 C `advance`）標準時刻為 08-14 23:00～08-15 22:59，窗口內同時包含進位與未進位時段，`late_zi_advanced` 無法以單一 `boolean` 如實表達。
- **實際影響**：開發者實作 T115 (a)/(b)/(e) 與 T121 契約測試時，不是違反 OpenAPI schema 驗證失敗，就是被迫填入無意義的假值（如 `false`／`"astronomical"`），直接違反憲法原則 IV。
- **證據**：
  - `openapi.json` L1722–L1729：`Evidence.required` 含 `"late_zi_advanced"`、`"lunar_month_source"`，不含 `"true_solar_time"`。
  - `openapi.json` L1781–L1790：`"late_zi_advanced": {"type": "boolean"}`；`"lunar_month_source": {"type": "string", "enum": ["astronomical", "authority_override"]}`（皆無 `null`）。
  - `tasks.md` L536（T115 (b)）：`judgment_date`、`effective_date`、`day_pillar`、`lunar_date_original`、`lunar_date_effective` 都是 `null`。
  - `tasks.md` L539（T115 (e)）：`effective_date`、`day_pillar`、`lunar_date_effective` 為 `null`。
- **改善方向**：將 `Evidence.lunar_month_source` 與 `Evidence.late_zi_advanced` 改為可為 `null`（不可唯一判定時為 `null`）；同時釐清 `Evidence` 與 `CalendarResult` 的重複欄位（`true_solar_time`、`jie_interval`、`utc_offset`、`standard_offset`、`is_dst`、`late_zi_advanced`），精簡或補齊 `required` 宣告以維持一致。

---

### SPEC-003 [P1] 邊界旗標「反事實重算」在年份邊界、DST 切換邊界會拋領域例外，且雙邊界會交叉污染 `affected_fields`

- **證據等級**：程式碼確認
- **類型**：缺陷
- **位置**：`specs/001-calendar-foundation/research.md`（R-08，L249–L252）、`specs/001-calendar-foundation/data-model.md`（§1.4，L91–L100）、`specs/001-calendar-foundation/tasks.md`（T117，L556–L557；T125，L613）
- **對應規範**：spec FR-023、Edge Cases（範圍邊界、DST 邊界）、constitution 原則 IV
- **描述**：`research.md` R-08 規定時刻類與設定類旗標的 `affected_fields` 透過「把時刻移到邊界另一側（邊界時刻本身或邊界前 1 分鐘）重算；對設定類以另一個設定值重算，兩次結果逐欄比對」得出。該設計存在四處未考慮的失效路徑：
  1. **年份範圍邊界崩潰**：合法輸入 `1900-01-01 00:00`（T090 必測）距 `00:00` 時辰交界 0 分鐘，觸發 `NEAR_SHICHEN_BOUNDARY`，移到另一側為 `1899-12-31 23:59`；合法輸入 `2100-12-31 23:45`（或 `23:30`，距 `24:00` 30 分鐘，T106 必測）移到另一側為 `2101-01-01 00:00`——若重算經過入口驗證會拋 `CAL_YEAR_OUT_OF_RANGE`。
  2. **DST 切換邊界崩潰**：合法輸入 `1979-07-01 01:10 Asia/Taipei`（距 `01:00` 交界 10 分鐘）移到另一側為 `1979-07-01 00:59`（不存在時刻，拋 `CAL_NONEXISTENT_LOCAL_TIME`）；`1979-09-30 22:50` 移到另一側為 `23:00`（重複時刻，拋 `CAL_AMBIGUOUS_LOCAL_TIME`）。
  3. **雙邊界交叉污染**：若某「節」落在 `16:55`、出生時刻為 `17:05`（酉時），`NEAR_JIE_TRANSITION` 把時刻移至 `16:54`（申時）整盤重算並逐欄比對，會錯誤地將 `shichen`、`hour_pillar` 列入 `NEAR_JIE_TRANSITION.affected_fields`（節交接從不影響時辰）；反之 `NEAR_SHICHEN_BOUNDARY` 跨越鄰近節交接時也會誤列 `month_pillar`／`year_pillar`。
  4. **三值設定的反事實未定義**：`LATE_ZI_HOUR` 同時涉及 `late_zi_day`（2 值）與 `late_zi_hour_stem_basis`（3 值），文件只寫「以另一個設定值重算」，未定義當 `late_zi_day = no_advance` 且 `late_zi_hour_stem_basis = next_day` 時應只翻轉 `late_zi_day` 抑或同步變更時干依據。
- **發生條件**：上述任一合法的年份端點、DST 邊界後 30 分鐘內、或節交接與時辰交界相距 ≤ 30 分鐘的等級 A 查詢。
- **實際影響**：合法查詢在旗標階段拋出未預期領域例外（回傳 500 `API_INTERNAL_ERROR` 或誤回 422），或輸出錯誤的 `affected_fields` 證據誤導使用者。
- **證據**：
  - `research.md` L251：「對時刻類旗標，把時刻移到邊界另一側（邊界時刻本身或邊界前 1 分鐘）重算；對設定類旗標（晚子時、年界、真太陽時），以另一個設定值重算。兩次結果逐欄比對，得出 `affected_fields`。」
  - `tasks.md` T090（L378）：`1900-01-01 00:00 合法`；T106（L477）：`2100-12-31 23:30 晚子時進為 2101-01-01，屬合法緩衝`。
- **改善方向**：
  1. 反事實重算**不可**重走輸入驗證或鐘錶時區解析，改對內部已正規化的純領域函式（直接使用絕對時刻或標準時刻，搭配 1899／2101 緩衝年資料）個別重算。
  2. 隔離各旗標的比較範圍：`NEAR_JIE_TRANSITION` 僅比對節氣／年月柱子管線（絕不牽動 `shichen`/`hour_pillar`）；`NEAR_SHICHEN_BOUNDARY` 僅比對判定用時刻／時辰／日柱／有效農曆子管線（固定原絕對時刻不重算節氣）。
  3. 明確定義 `LATE_ZI_HOUR` 反事實規則（例如固定翻轉 `late_zi_day`，並於 `follow_day_pillar` 下自然聯動時干，或明文列出 `late_zi_hour_stem_basis` 的對照規則）。

---

### SPEC-004 [P1] 反代理標頭雙層重複處理（`uvicorn --proxy-headers` vs 應用層 `trusted_proxies`）與遺漏 `CORSMiddleware` 順序定義

- **證據等級**：程式碼確認
- **類型**：缺陷
- **位置**：`specs/001-calendar-foundation/research.md`（R-09，L258–L265）、`specs/001-calendar-foundation/tasks.md`（T060，L269；T063，L283；T065，L290；T069，L301；T161，L766）
- **對應規範**：spec FR-035、SC-010、constitution 原則 VII（公開 API 限流、CORS 與 TLS 防護）
- **描述**：
  1. **Proxy headers 雙層衝突**：`tasks.md` T161（與 R-09）在容器啟動命令啟用 `uvicorn --proxy-headers --forwarded-allow-ips=<env>`；同時 T060／T063／T065 在應用層 `config.py`、`rate_limit.py`、`https_guard.py` 各自依「受信任代理清單」解析 `X-Forwarded-For` 與 `X-Forwarded-Proto`。由於 Uvicorn 的 `ProxyHeadersMiddleware` 包在 ASGI app 最外層，它會先改寫 `scope["client"]` 為用戶端 IP 並改寫 `scope["scheme"] = "https"`。內層 `https_guard.py` 若再檢查 `scope["client"][0] in trusted_proxies` 才信任 `X-Forwarded-Proto`，將看到已被改寫的外部用戶端 IP 而**把所有合法正式 HTTPS 流量一律回 403 `API_HTTPS_REQUIRED`**；且未定義多跳代理下 `X-Forwarded-For` 須「由右向左」剝除受信任代理（若誤取最左側 IP，攻擊者只需偽造 `X-Forwarded-For` 即可繞過限流）。
  2. **`CORSMiddleware` 順序缺失**：`tasks.md` T069 鎖定 middleware 順序為 `HTTPS guard → Origin guard → 速率限制 → 請求大小 → 路由`，完全未載明 Starlette `CORSMiddleware` 應掛於哪一層。若 `CORSMiddleware` 在 `Origin guard` 外層，非允許來源的預檢請求會由 `CORSMiddleware` 直接回 `400` 純文字而非 `403 API_ORIGIN_NOT_ALLOWED` JSON；若在 `速率限制` 內層，超限回 429 時將缺少 `Access-Control-Allow-Origin` 標頭，且預檢請求會消耗正常限流額度；此外未定義 `Origin: null`（沙箱 iframe）與瀏覽器同源 POST 自帶 `Origin` 的處理方式。
- **發生條件**：正式容器部署於反向代理後方並設定 `HBOF_ENV=production` 與 `--proxy-headers` 時必然觸發；瀏覽器跨來源預檢或超限情境。
- **實際影響**：正式環境全部請求遭 403 阻斷、限流遭 `X-Forwarded-For` 偽造繞過，或跨來源錯誤回應違反 `ErrorResponse` 契約。
- **證據**：
  - `tasks.md` T161（L766）：`uvicorn 單 worker、--no-access-log、--proxy-headers，--forwarded-allow-ips 由環境變數設定。`
  - `tasks.md` T063（L283）：`只信任設定中代理所帶的 X-Forwarded-For。`
  - `tasks.md` T065（L290）：`正式模式下，非 https（或非受信任代理標示的 https）→ 403 API_HTTPS_REQUIRED。`
  - `tasks.md` T069（L301）：`以測試鎖定 middleware 順序：HTTPS guard → Origin guard → 速率限制 → 請求大小 → 路由；安全標頭與 access log 套用到所有回應。`
- **改善方向**：
  1. 建立單一代理標頭責任層：建議停用 Uvicorn `--proxy-headers`（只用應用層單一最外層 `TrustedProxyMiddleware` 統一依 `HBOF_TRUSTED_PROXIES` 由右向左解析 `X-Forwarded-For`／`X-Forwarded-Proto` 並改寫 `scope`，方便單元測試與正式環境完全一致），或明確僅由 Uvicorn 改寫而內層 `https_guard`/`rate_limit` 直接信任 `scope["scheme"]`/`scope["client"]`（不重複維護 `HBOF_TRUSTED_PROXIES`）。
  2. 在 R-09 與 T069 明確寫出包含 `CORSMiddleware` 的完整洋蔥順序（建議外→內：`access_log` → `security_headers` → `trusted_proxy` → `https_guard` → `origin_guard`（含明確拒絕 `Origin: null`）→ `CORSMiddleware` → `rate_limit` → `body_limit` → 路由，並評估是否對 `OPTIONS` 套用獨立輕量限流避免偽造合法 Origin 洪水攻擊）。

---

### SPEC-005 [P2] 真太陽時公式在國際換日線周邊（`UTC+13`／`+14` 配西經）會偏移約 −24 小時，導致日期與日柱錯一天

- **證據等級**：已重現
- **類型**：缺陷
- **位置**：`specs/001-calendar-foundation/spec.md`（FR-025，L279）、`specs/001-calendar-foundation/data-model.md`（§2.4，L206–L212）、`specs/001-calendar-foundation/tasks.md`（T145，L703–L704）
- **對應規範**：spec FR-024–FR-026、constitution 原則 II（確定性計算正確）
- **描述**：`spec.md` FR-025 與 `data-model.md` §2.4 定義 `longitude_correction_seconds = round(longitude × 240) − standard_offset_seconds` 與 `corrected_local = instant_utc + round(longitude × 240) s + EoT`。此公式假設所有時區的標準偏移均在 `[−12h, +12h]` 內，與經度 `[−180°, +180°]` 位於國際換日線同一側；然而 IANA 存在多個位於換日線西側（正偏移 `+12:45`、`+13:00`、`+14:00`）卻屬西經（負經度 `−180°`～`−150°`）的真實時區。
- **發生條件**：出生地位於 `Pacific/Apia`（薩摩亞，西經 `171.75°`，`+13:00`）、`Pacific/Tongatapu`（東加，西經 `175.2°`，`+13:00`）、`Pacific/Kiritimati`（吉里巴斯，西經 `157.3°`，`+14:00`）或 `Pacific/Chatham`（西經 `176.55°`，`+12:45`）且啟用真太陽時。
- **實際影響**：當地民用日期為 `2024-05-01` 正午時，公式算出約 `−1,467`～`−1,481` 分鐘（約 −24.5 小時）的經度修正，將校正後日期往前推整整一天成 `2024-04-30`，導致日柱與有效農曆日期全部錯一天。
- **證據**：以 Python `zoneinfo` 依 `data-model.md` §2.4 公式實測（見第 5 節執行紀錄）：
  - `Pacific/Apia`（`lon=-171.75`, `2024-05-01 12:00+13:00`）：`lon_corr_min = -1467.0`、`corrected_no_eot = 2024-04-30T11:33:00`（實際應為 `2024-05-01T11:33:00`，修正僅 `−27.0` 分鐘）。
  - `Pacific/Kiritimati`（`lon=-157.3`, `2024-05-01 12:00+14:00`）：`lon_corr_min = -1469.2`、`corrected_no_eot = 2024-04-30T11:30:48`。
- **改善方向**：將經度修正量對 24 小時（86,400 秒）取最接近零的同餘差（即 `lon_corr_s = ((round(lon * 240) - std_offset_s + 43200) % 86400) - 43200`），再以 `corrected_local = local_standard + lon_corr_s + EoT` 計算（仍完全扣除 DST、不重複計入夏令時間，且在所有 `|std_offset| ≤ 12h` 地區與原公式完全等價）；並在 T145 補入 `Pacific/Apia` 換日線測試案例。

---

### SPEC-006 [P2] 負夏令時間時區（如 `Europe/Dublin`）的 `is_dst` 與 `local_standard` 語意未定義且冬季行為反常

- **證據等級**：已重現
- **類型**：缺陷
- **位置**：`specs/001-calendar-foundation/spec.md`（FR-002、FR-003，L221–L222）、`specs/001-calendar-foundation/research.md`（R-11，L307）、`specs/001-calendar-foundation/data-model.md`（§2.3，L183–L184）
- **對應規範**：spec FR-002、FR-003、FR-023、constitution 原則 II
- **描述**：IANA tzdb 對 `Europe/Dublin` 採用「負夏令時間」（法定標準時為夏季 IST UTC+1 `dst=0`，冬季 GMT UTC+0 標記為 `dst=-1h`）。`research.md` R-11 僅將負 DST 記為未查證的近似限制，未定義 `is_dst` 是 `dst() != 0` 或 `dst() > 0`，也未處理 `standard_offset = utcoffset() - dst()` 在冬季將愛爾蘭鐘錶時間（GMT +00:00）往**前撥快** 1 小時變成 `+01:00` 的反常行為。
- **發生條件**：任何 `timezone = "Europe/Dublin"` 於冬季（11 月至隔年 3 月）的查詢。
- **實際影響**：冬季 12:00 GMT 查詢時，`utcoffset - dst` 得到 `+01:00`（`local_standard = 13:00`，時辰從午時變未時），且若以 `bool(dst())` 判定，冬季會誤報 `is_dst = true`、`DST_IN_EFFECT` 與 `DATE_AMBIGUOUS_UNDER_DST`，與 FR-003「扣除夏令時間把人為撥快的一小時扣回來」語意相反。
- **證據**：以 Python `zoneinfo.ZoneInfo("Europe/Dublin")` 實測（見第 5 節執行紀錄）：
  - `2024-01-15T12:00:00+00:00` → `utcoffset=0:00:00`, `dst=-1 day, 23:00:00 (-1h)`, `utcoffset - dst = +1:00:00`
  - `2024-07-15T12:00:00+01:00` → `utcoffset=1:00:00`, `dst=0:00:00`, `utcoffset - dst = +1:00:00`
- **改善方向**：於 `spec.md` Assumptions／`research.md` R-11 明確裁決負 DST 處理規則：(a) 若接受 IANA 法定定義，明定 `is_dst = (dst != 0)` 或 `(dst > 0)` 並把負 DST 行為記錄為明確規格＋單元測試（避免未定義行為）；或 (b) 偵測 `dst < 0` 時視為冬季標準時間（`is_dst = false`、`standard_offset = utcoffset`），使「標準時刻」與地理標準時一致。

---

### SPEC-007 [P2] 非立春「節」交接日的 `year_pillar` 規則在 `spec`/`tasks` 與 `plan`/`data-model` 間互相矛盾

- **證據等級**：程式碼確認
- **類型**：缺陷
- **位置**：`specs/001-calendar-foundation/spec.md`（FR-022，L253）、`specs/001-calendar-foundation/plan.md`（Constitution Check IV-2，L109）、`specs/001-calendar-foundation/data-model.md`（§2.14，L362）、`specs/001-calendar-foundation/tasks.md`（T116，L547）
- **對應規範**：spec FR-022、constitution 原則 I（上下游文件一致）、原則 IV
- **描述**：對於等級 B／C／D 窗口內跨過「節」交接但**該節不是立春**的情境（如 2024-03-05 驚蟄日，交接前後年柱皆為甲辰），上下游文件對頂層 `CalendarResult.year_pillar` 的規定互相衝突。
- **發生條件**：等級 B、C 或 D 的候選窗口跨過立春以外其餘 11 個「節」（驚蟄、清明、立夏……小寒）的任一個。
- **實際影響**：依 `data-model.md` 實作會把原本唯一可判定的 `year_pillar` 誤設為 `null`（違反 FR-022「能算的算到底」），且與 T116 斷言衝突。
- **證據**：
  - `spec.md` FR-022（L253）：「對於等級 B、C、D，系統 `MUST` 只回傳能唯一判定的欄位」
  - `plan.md` L109：「跨節交接一定兩組並列，`year_pillar = null`（data-model §2.11）」
  - `data-model.md` L362：「`year_pillar`：依採用的年界；有候選時為 `null`」
  - `tasks.md` T116（L547）：「窗口內跨過『節』交接時，恰好兩組 `CandidateSet`（before／after）；**跨立春時** `year_pillar = null`」
- **改善方向**：統一為「只有該節交接使採用年界的年柱在兩組候選間不同（即跨立春且採立春界）時，頂層 `year_pillar` 才為 `null`；其餘 11 個節交接日，頂層 `year_pillar` 與 `year_pillar_by_boundary` 均回傳唯一值」，並同步更新 `plan.md` L109、`data-model.md` §2.14 與 `tasks.md` T116。

---

### SPEC-008 [P2] `contracts/python-interface.md` 匯出清單位階不完整且與 `TID251`、`gregorian_to_lunar` 錯誤碼衝突

- **證據等級**：程式碼確認
- **類型**：缺陷
- **位置**：`specs/001-calendar-foundation/contracts/python-interface.md`（§1，L9–L26；§2，L40；§3，L53–L68；§5，L88）、`specs/001-calendar-foundation/tasks.md`（T005，L63；T082，L322）
- **對應規範**：spec FR-033、FR-034、plan TD-1
- **描述**：
  1. **公開匯出遺漏關鍵型別與例外**：§2（L40）明定 `build_calendar_service` 拋出 `EphemerisIntegrityError`，但 §1（L10–L22）未匯出該例外；且 `CalendarResult` 與各回傳物件所含的 `DataQualityGrade`、`NormalizedMoment`、`TrueSolarTimeCorrection`、`JieInterval`、`ShichenResult`、`CandidateSet`、`Limitation`、`Evidence`、`RuleManifest`、`CalendarRuleSettings`、`SolarTermCode`、`ShichenCode`、`BoundaryFlagCode`、`LimitationCode`、`LunarMonth` 均未列於 §1。同時 T005 以 Ruff `TID251` 禁止外部模組 import `hbof.calendar.domain`，T082 又強制 `hbof.calendar.__all__` 與 §1 完全一致，導致後續 `hbof.bazi`／`hbof.ziwei` 在 `pyright --strict` 下無法型別標註其消費的資料模型，也無法捕捉 `EphemerisIntegrityError`。
  2. **`gregorian_to_lunar` 型別簽章與錯誤碼矛盾**：§3（L53–L56, L68）宣告 `gregorian_to_lunar(self, d: date, ...)` 接收 Python `datetime.date`，卻列出可能拋出 `INVALID_DATETIME`。合法的 `datetime.date` 物件不會非法，這迫使 HTTP router 在 API 層自行解析 `req.date` 字串並捕捉轉拋 `CAL_INVALID_DATETIME`，與 §5（L88）「router 只做轉換與呼叫 service」及 TD-1「日期合法性由領域驗證」矛盾。
- **發生條件**：實作 T082／T136／T137 與後續 Feature 002 引用 `hbof.calendar` 時。
- **實際影響**：下游模組無法通過 `pyright --strict` 或被迫破除 `TID251` 邊界；農曆轉換端點在 API 層複製日期驗證邏輯。
- **證據**：
  - `python-interface.md` L10–L22 匯出表不含 `EphemerisIntegrityError` 與上述 15 個公開回傳子型別。
  - `python-interface.md` L53–L56：`def gregorian_to_lunar(self, d: date, ...) -> LunarConversion` vs L68：`可能拋出的 CalendarErrorCode：INVALID_DATETIME、...`。
- **改善方向**：於 `python-interface.md` §1 補齊 `EphemerisIntegrityError` 及所有作為公開方法回傳欄位型別的模型與列舉；將 `gregorian_to_lunar` 參數改為 `date | str`（或另提供 `parse_gregorian_date` 由 service 執行嚴格 `YYYY-MM-DD` 驗證），使 `CAL_INVALID_DATETIME` 邏輯維持於單一領域層。

---

### SPEC-009 [P2] `tasks.md` Phase 1、2C、6/7 存在依賴倒置與 `[P]` 同檔編輯衝突

- **證據等級**：程式碼確認
- **類型**：缺陷
- **位置**：`specs/001-calendar-foundation/tasks.md`（T005–T012，L58–L85；T041–T049a，L182–L218；Parallel Opportunities，L821、L850–L853）
- **對應規範**：`sdd-review` `spec` 角色規範 §5（依賴正確性、平行任務不可改同一檔案）
- **描述**：
  1. **Phase 1 `[P]` 同檔衝突**：`T006 [P]`、`T007 [P]`、`T008 [P]`、`T009 [P]` 均標為可平行，但四個任務在各自描述中都包含直接修改 **`backend/pyproject.toml`**（變更 `requires-python`、移除 `httpx`、鎖定 `tools` 版本、加入 `pip-audit`）；`T010a` 只收斂了 `research.md`，未收斂 `pyproject.toml`。
  2. **Phase 1 依賴倒置**：`T009 [P]`（L76）要驗證 Trivy `fs` 是否支援 **`uv.lock`**，但 `backend/uv.lock` 直到 **`T012`**（L85）才產生；`T010 [P]`（L77）要求「安裝後確認 `tzdata.IANA_VERSION == "2026f"`」，同樣在 `T012` `uv sync` 之前。
  3. **Phase 2C `[P]` 缺少前置依賴**：`T041 [P]`（L182）建立共用工具 `tools/_provenance.py`，但依賴它的 `T043–T049a` 全數同標 `[P]` 且在 L851 宣告「2C 全段（T040–T049、T049a）可與 2A、2B 平行」，實際上 `T043–T049a` 必須排在 `T041` 之後。
  4. **Phase 6／7／8 平行宣告與同檔寫入矛盾**：L853 宣告「US4 與 US5 在 US3 完成後可平行；US4 等待 T140 核准期間，US5 與 Polish 的 T155–T159 可以繼續」，但 US4 `T133a`、US5 `T149a` 與 Polish `T156` 皆修改 `backend/tests/integration/test_log_redaction.py`（與 L821「跨故事依序進行」矛盾），US4 `T136` 與 US5 `T153` 皆修改 `service.py`，且 `T155`/`T159` 在 `T141` 覆寫表套用前執行完仍須重跑。
- **發生條件**：依 `tasks.md` 標記的 `[P]` 與 Parallel Opportunities 平行分派多 agent 或多分支開發時。
- **實際影響**：平行修改 `pyproject.toml`、`service.py`、`test_log_redaction.py` 造成 merge conflict，或 `T009`/`T010`/`T043` 因前置產物不存在而失敗。
- **證據**：
  - `tasks.md` L69（T006）`同步修改 requires-python`、L71（T007）`從 dev group 移除 httpx`、L72（T008）`查證並鎖定`、L76（T009）`驗證 Trivy fs 是否支援 uv.lock...把 pip-audit 2.10.1 加入 dev group`、L77（T010）`安裝後確認 tzdata.IANA_VERSION`、L85（T012）`產生 backend/uv.lock，並執行 uv sync`。
  - `tasks.md` L821 vs L853。
- **改善方向**：
  - Phase 1 拆分為：環境探查（scratch 驗證 T006–T008，不改專案檔）→ 收斂建立 `pyproject.toml`、`uv.lock` 與 `research.md`（T005＋T010a＋T012）→ 再執行依賴已安裝環境與 `uv.lock` 的 T009（Trivy）與 T010（tzdata 驗證）。
  - Phase 2C 明定 `T041` 完成後才平行執行 `T043–T049a`。
  - 修正 L853：US4 與 US5 的純領域／參考測試可平行，但修改 `service.py` 與 `test_log_redaction.py` 的任務須序列化，並註明 `T155`/`T159` 最終驗證依賴 `T141`。

---

### SPEC-010 [P2] 多項邊界輸入規格與錯誤優先序缺口

- **證據等級**：程式碼確認
- **類型**：風險
- **位置**：`specs/001-calendar-foundation/research.md`（R-10，L289–L296）、`specs/001-calendar-foundation/data-model.md`（§2.1，L144–L158；§2.4，L199–L212）、`specs/001-calendar-foundation/contracts/openapi.json`（L1130–L1173、L1268–L1341、L2034–L2071）
- **對應規範**：spec FR-001、FR-005、FR-012、FR-024、FR-031
- **描述**：逐條追蹤輸入組合與錯誤優先序，發現五處未明確定義的規格盲點：
  1. **農曆超出年份範圍 vs 非法農曆日期優先序不可執行**：R-10（L289）把 `CAL_INVALID_LUNAR_DATE` 排在 `CAL_YEAR_OUT_OF_RANGE` 之前；但當輸入 `{year: 1500, month: 6, is_leap_month: true, day: 15}` 或 `{year: 9999, month: 2, is_leap_month: false, day: 30}` 時，系統只建構 1899–2101 月表（DE440s 亦只涵蓋 1849–2150），根本無法判定該年有無閏月或大小月。同理公曆輸入 `year = 0` 或 `year = 10000` 超出 Python `datetime.date` 上限（1–9999），若直接呼叫 `date()` 會誤報 `CAL_INVALID_DATETIME` 而非 `CAL_YEAR_OUT_OF_RANGE`。
  2. **日期物件缺失或雙重提供**：`BirthMomentRequest` 僅將 `calendar`、`time` 設為 `required`；未規定 `calendar="gregorian"` 時省略 `gregorian_date`（應回 `CAL_INSUFFICIENT_INPUT` 或 `CAL_INVALID_DATETIME`？）、以及同時提供 `gregorian_date` 與 `lunar_date`（應拒絕或忽略？）的行為。
  3. **空字串時區與純農曆端點錯誤優先序**：未定義 `timezone: ""` 或純空白字串回 `CAL_TIMEZONE_MISSING` 抑或 `CAL_TIMEZONE_INVALID`；未定義 `/lunar/from-gregorian` 與 `/lunar/to-gregorian` 的多重錯誤優先序，以及傳入不相關設定（如 `true_solar_time: "on"`）是否忽略。
  4. **`true_solar_time = off` 但提供 `longitude`（US5 #6）時的 `TrueSolarTimeCorrection` 欄位值**：`data-model.md` §2.4 與 `openapi.json` L1268–L1341 僅說明 `applied = false` 與等級 B/C/D 的 `PRECISION_INSUFFICIENT`，未說明等級 A 關閉真太陽時但帶經度時，`longitude`、`*_seconds`、`corrected_local` 應全部為 `null` 還是保留 `longitude`／試算明細。
  5. **`GregorianToLunarRequest.date` 嚴格格式**：`openapi.json` L2043 規定格式 `YYYY-MM-DD`，但 Python 3.11+ `date.fromisoformat()` 會靜默接受 `"20250801"`（無連字號）與 `"2025-W31-5"`（ISO 週日期）；此外 Python `json.loads()` 預設接受非標準 JSON `NaN`/`Infinity`（須確認 Pydantic `strict=True` 是回 400 還是交由領域回 422 `CAL_LONGITUDE_INVALID`，避免 T148 實作歧義），且直接呼叫 Python 介面時 `isinstance(True, int) == True` 需防呆。
- **發生條件**：模糊或異常輸入、契約邊界測試或整合測試時。
- **實際影響**：實作時需猜測行為（違反憲法原則 I），不同開發者可能產出不同錯誤碼或欄位值。
- **證據**：見上述對應章節與行號，上述五種情境在 `spec.md`、`data-model.md`、`research.md` R-10 均無對應規則。
- **改善方向**：於 `research.md` R-10 與 `data-model.md` 補齊上述五項規則（例如：區分語法範圍 `month ∈ 1..12, day ∈ 1..30` 先檢、年份範圍次檢、月表存在性後檢；明確缺日期回 `CAL_INSUFFICIENT_INPUT`、對立日期共存回 `CAL_INVALID_DATETIME` 或拒絕；`timezone == ""` 回 `CAL_TIMEZONE_MISSING`；`GregorianToLunarRequest.date` 以正規表達式 `^\d{4}-\d{2}-\d{2}$` 搭配 `date()` 嚴格驗證；明定 `true_solar_time = off` 時的欄位為 `null` 或僅回 `longitude`）。

---

### SPEC-011 [P2] 並發執行模型、效能基準風險、星曆下載單點依賴與容器建置缺口

- **證據等級**：程式碼確認
- **類型**：風險
- **位置**：`specs/001-calendar-foundation/contracts/python-interface.md`（§2，L40；§4，L83）、`specs/001-calendar-foundation/research.md`（R-05，L134–L139；R-14，L415–L425）、`specs/001-calendar-foundation/tasks.md`（T016，L92；T019，L100；T159，L756–L761；T161，L763–L766；T164，L769–L773）
- **對應規範**：spec SC-009、constitution「開發流程與品質關卡」第 6 點
- **描述**：
  1. **FastAPI `def` vs `async def` 與 Skyfield 執行緒安全未設計**：路由處理器未指定採同步 `def`（anyio threadpool）或 `async def`（event loop）。若採 `async def`，單次冷年份求根（預估 0.1–0.5 秒）會阻塞整個 event loop 與 `/healthz`；若採 `def`，`functools.lru_cache` 不會合併同一年度的並行 cache miss，多執行緒將同時呼叫共用 Skyfield `Timescale`/`SPK`，其執行緒安全未查證也未納入整合測試（T159 只測依序送出，無任何並行壓測）。
  2. **未實測的冷快取門檻設為 CI 硬失敗＋標量求根低效**：`research.md` R-14（L417）標註冷請求延遲為「預估 0.1–0.5 秒〔未實測〕」，但 T019（L100）與 T159（L759）將共享 GitHub Actions runner 上冷快取 p95 > 1 秒設為 CI 硬失敗。若 `events.py` 以 Python 標量二分法逐點呼叫 Skyfield，冷年份需相鄰 2 年節氣＋農曆月表約 70+ 次求根（~1,800 次 Skyfield 呼叫），在虛擬化共享 CPU 上極可能突破 1 秒；卻未考慮 Skyfield／NumPy 向量化求值（可快 10–30 倍）或單年度鎖／預熱策略。
  3. **`fetch_ephemeris.py` 單點依賴**：建置 Docker 映像與 CI cache miss 均直接即時下載 `ssd.jpl.nasa.gov`，未規劃重試／連線逾時規格、備援 mirror 或 `Dockerfile` 本地檔案／build-arg 注入，一旦 JPL FTP 短暫中斷（歷史上曾因美國政府停擺中斷）即全面卡死建置。
  4. **容器建置與 `/healthz` 503 細節**：T161 使用 `uv sync --locked --no-dev`，應明確排除 `tools` group（`--no-default-groups` 或 `--no-group tools`）並在 T164 斷言 `lunar_python`/`ephem` 不存在於 runtime image；`python:3.14-slim` 沒有 `curl`（T164 `docker exec` 須用 `python` 呼叫），且 `Dockerfile` 漏設 `PYTHONDONTWRITEBYTECODE=1`（搭配唯讀檔案系統）與 `HEALTHCHECK`／graceful shutdown。另 `python-interface.md` §2 規定星曆驗證失敗即拒絕啟動（fail-fast），使 `/healthz` 的 `503 API_SERVICE_UNAVAILABLE` 在正式環境實際上幾乎不可達，徒增死碼與測試維護成本。
- **發生條件**：高並行冷啟動請求、GitHub Actions runner CPU 抖動、JPL FTP 不可用、或容器部署時。
- **實際影響**：CI 偶發紅燈或建置中斷、線上並發競態或 event loop 卡頓、測試用套件意外進入 runtime image。
- **證據**：見上述位置；`research.md` L417 明確寫 `〔未實測，實作時以 tests/perf 量測〕`，`tasks.md` T019 L100 寫 `perf job：執行並記錄結果，p95 > 1 秒時失敗`。
- **改善方向**：明確規定路由採 `def` 並驗證 Skyfield 執行緒安全（或以 per-year lock / 啟動預熱消除並發冷 miss）；`events.py` 評估以 NumPy 向量化括區間加速求根；`fetch_ephemeris.py` 加入 timeout/retry 與本地已下載檔支援；明定 `--no-group tools`、容器內建 Python healthcheck 與 `PYTHONDONTWRITEBYTECODE=1`；評估移除不可達的 `/healthz` 503 或改為明確的 lifespan readiness 狀態機。

---

### SPEC-012 [P2] USNO > 2026 年 ΔT 量化公式（TD-4）實質上驗證外部預測差異而非本系統，卻設為實作硬停止點（⛔）

- **證據等級**：程式碼確認
- **類型**：風險
- **位置**：`specs/001-calendar-foundation/spec.md`（SC-001，L334）、`specs/001-calendar-foundation/research.md`（R-04，L126–L128；R-13，L377）、`specs/001-calendar-foundation/tasks.md`（T045，L197–L198；T051，L230；T091，L385）
- **對應規範**：spec SC-001、constitution 原則 V、原則 VIII（KISS）
- **描述**：TD-4 對 USNO > 2026 年的二分二至設計了量化公式 `|(t_ours_UTC − t_USNO_UT) − (ΔT_GSFC(y) − 69.184 s)| ≤ 60 秒`，並在 T045 設下硬停止規則（⛔）：若無法確認 USNO API 實際採用的 ΔT 等於 NASA GSFC 公布值即停止實作並提報。從數學上展開：因 `t_ours_UTC = t_ours_TT − 69.184`、`t_USNO_UT = t_USNO_TT − ΔT_USNO(y)`，該式等價於 `|(t_ours_TT − t_USNO_TT) + (ΔT_USNO(y) − ΔT_GSFC(y))| ≤ 60 秒`。由於天文 TT 差異小於 1 秒，此式**實質上是在測試 USNO 採用的 ΔT 模型與 NASA GSFC（Espenak 2006 拋物線）的未來地球自轉預測是否相差 ≤ 60 秒**——與本系統計算是否正確幾乎無關，且在 2080–2100 年間不同文獻 ΔT 預測差本來就容易超過 60 秒。
- **發生條件**：執行 T045／T051／T091 時。
- **實際影響**：高機率觸發不必要的 ⛔ 停止規則，拖慢實作並迫使再次修訂 spec／plan／tasks，卻不帶來實質品質保障。
- **證據**：`research.md` L127 已明承「上式假設 USNO API 採用的 ΔT 等於 NASA GSFC 公布的 ΔT，這點尚未查證」，`tasks.md` L198 與 L840 將其列為阻擋 T051／T091 的停止條件。
- **改善方向**：簡化官方抽樣範圍：USNO 二分二至官方抽樣以有實測 ΔT 的歷史與近期年份（如 1900–2026，每十年抽一年）作為必過基準即可；遠期（> 2026）節氣驗證已有寿星與 PyEphem 兩套獨立算法在 TT 尺度直接精確比對（不依賴任何 ΔT 預測），移除對 NASA GSFC 預測 ΔT 表格與 USNO > 2026 停工門檻的依賴。

---

### SPEC-013 [P2] 下游模組（002 八字、003 紫微、004 元辰宮）介接盲點：全域寫死 4 KiB 請求上限與缺乏輕量干支共用入口

- **證據等級**：程式碼確認
- **類型**：風險
- **位置**：`specs/001-calendar-foundation/plan.md`（L311）、`specs/001-calendar-foundation/research.md`（R-09，L264）、`specs/001-calendar-foundation/tasks.md`（T066，L293）、`specs/001-calendar-foundation/contracts/python-interface.md`（§1、§3，L9–L62）；對照 `專案素材/ba-zi-kai-fa-zi-liao-gui-ge-shu.md`（§15.4，L836–L838）、`專案素材/zi-wei-dou-shu-kai-fa-gui-ge.md`（§3.3，L270）
- **對應規範**：constitution 原則 VIII（共用單一曆法基礎層、共用橫切基礎設施）
- **描述**：
  1. **共用 `body_limit.py` 寫死 4 KiB**：`hbof.shared.http.body_limit` 被定位為全站共用橫切基礎設施，卻寫死 4 KiB 上限。繁體中文 UTF-8 每字佔 3 bytes，扣除 JSON 結構後僅能容納約 1,200 字；未來 Feature 004（元辰宮引導自述＋問卷）或合婚／AI 追問接入同一 `create_app()` 時，將立即觸發 413 `API_PAYLOAD_TOO_LARGE`。
  2. **下游流年／流月／流日與紫微五虎遁缺輕量共用介面**：八字素材 §15.4 需要推算多年流年、流月、流日、流時干支（且 2025 年出生者 80–90 歲大運流年會超過 2100 年）；紫微素材 §3.3 需要五虎遁布十二宮宮干。然而 `python-interface.md` §1 以 `TID251` 禁止下游 import `hbof.calendar.domain`，`CalendarService` 又只有重量級的 `resolve_birth_moment`（要求時區並執行完整農曆／旗標／反事實管線），未規劃任何純干支／五虎遁／流年流日共用入口，未來 002／003 若不回改 001 就必須重複實作干支公式（違反憲法原則 VIII「干支只存一份實作」）。
- **發生條件**：開發 Feature 002（八字大運流年）、003（紫微安宮干）、004（元辰宮自由敘述輸入）時。
- **實際影響**：導致後續模組重構共用中介層、突破 `TID251` 邊界或重複實作干支算法。
- **證據**：
  - `plan.md` L311：`body_limit.py # 4 KiB`；`tasks.md` T066 L293：`超過 4 KiB → 413`。
  - `ba-zi-kai-fa-zi-liao-gui-ge-shu.md` §15.4 L836–L838；`zi-wei-dou-shu-kai-fa-gui-ge.md` §3.3 L270；`python-interface.md` L26 `MUST NOT 匯入 hbof.calendar.domain`。
- **改善方向**：
  - 將 `body_limit` 設計為可依路徑前綴或路由覆寫上限（預設如 64 KiB，`/api/v1/calendar/` 維持 4 KiB），無需過度抽象（一個 `dict[str, int]` 或 route-level 參數即可）。
  - 記錄為 Feature 002 啟動前的介面擴充評估點（或在 001 保留擴充空間）：後續依 002 spec 決定是否由 `hbof.calendar` 增補輕量純函式（如 `sexagenary_year`、`day_ganzhi`、`wu_hu_dun`）供 002／003 共用，避免重複實作。

---

### SPEC-014 [P2] 過度開發與跨文件膨脹：450 KB 文件、184 任務、多處 YAGNI 設計與 `spec.md` 滲入實作細節

- **證據等級**：程式碼確認
- **類型**：建議
- **位置**：`specs/001-calendar-foundation/{spec,plan,research,data-model,tasks,quickstart}.md`、`checklists/requirements.md`（L9, L30）
- **對應規範**：constitution 原則 VIII（KISS、YAGNI、DRY）
- **描述**：作為專案第一個純後端無狀態地基模組，在寫下第一行程式碼前已累積約 450 KB 設計文件（不含既有兩輪審查報告約 75 KB）與 **184 項任務**，呈現顯著的過度規格化與過度工程化：
  1. **多份文件 5–6 重複製貼上＋歷史補丁堆疊**：TD-6（5 秒門檻與 18.1% 原型數據）、SPEC-R2-001～005、R-10 優先序、R-13 來源表同時完整複製在 `spec.md`、`plan.md`、`research.md`、`data-model.md`、`openapi.json`、`tasks.md` 與 `quickstart.md`，且 `spec.md` 保留多段「〔已由下方修訂取代〕」歷史痕跡、`FR-022` 單條逾 1,400 字；往後任一細節變更皆須同步改 6 份檔案，維護成本極高。
  2. **`spec.md` 嚴重滲入實作細節**：`checklists/requirements.md` L9、L30 勾選「無實作細節滲入 spec」，但 `spec.md` 現已大量引用 `Skyfield`、`DE440s`、`lunar_python`、`EightChar`、OpenAPI 欄位名（`ShichenResult.judgment_basis`、`kind = window`、`LunarDateParts`）及下游文件章節與任務編號（`research R-10/R-14`、`data-model §1.4`、`tasks T043/T049a/T049b/T106`），破壞 Spec Kit 的抽象分層。
  3. **數項具體 YAGNI／過度工程化設計**：
     - **6 套外部參考來源＋10 支產生腳本**：憲法原則 V 僅要求至少 1 個獨立來源；其中 `T129` 專為 3 個遠期日期撰寫 NASA GSFC 月相爬蟲、`T049` 專為純紀錄檔寫 `dump_skyfield_delta_t.py` 並因此替 AST 掃描器 `T040` 增加檔名豁免白名單與自測、`T045` 牽涉 USNO 遠期 ΔT 考據，投入產出比偏低。
     - **生產碼內建「草稿指紋登記表」生命週期**（`T024`/`T030`/`T058`/`T124`/`T141`/`T165`）：為 1.0.0 定版前過渡而於生產程式碼 `domain/rule_version.py` 維護附任務編號（`"T058：建立空覆寫表"`）的草稿登記表與測試雙模式切換，完全可以改由純測試端的單一 golden snapshot 在定版時鎖定規則常數取代。
     - **PR CI 重複跑兩次全範圍 2,412 節邊界測試**：`T092`（US1）與 `T107`（US2）分別對 1900–2100 全部 2,412 個「節」跑前後 1 分鐘查詢（重複 ~7,000 次全管線＋反事實重算），可合併為單次遍歷同時驗證 `jie_interval`、`is_after_lichun`、`month_pillar`、`year_pillar`。
     - **`Evidence` 與 `CalendarResult` 高度欄位重複**：`jie_interval`、`utc_offset`、`standard_offset`、`is_dst`、`true_solar_time`、`late_zi_advanced` 同時出現於頂層／子物件與 `evidence` 內，徒增維護與序列化成本。
     - **無前端地基層承擔全套對外網路安全堆疊（~40 項任務）**：雖屬 2026-12-13 負責人核准開放公開端點的連帶憲法要求，但對於尚未有前端與外部使用者的 001 模組，提早手寫 6 層 ASGI 防護（含 10,000-key LRU IPv6 `/64` token bucket、chunked body limiter 等）大幅延後進入核心產品價值（002 八字排盤）的時程。
- **發生條件**：實作、維護與後續 Feature 002 演進期間。
- **實際影響**：大幅拉長 001 交付週期、增加 AI／人類閱讀與同步文件的認知負擔與文件漂移風險。
- **證據**：檔案體積（`spec.md` 67 KB、`plan.md` 55 KB、`research.md` 81 KB、`data-model.md` 34 KB、`openapi.json` 67 KB、`tasks.md` 124 KB／184 項任務）；上述行號均已於各節引用。
- **改善方向**：見第 4.6 節的優先精簡清單（先修 P1 缺陷，再依負責人對公開端點與參考來源數量的取捨進行瘦身）。

---

### SPEC-015 [P3] 細節勘誤、回應標頭契約不一致、公用端點快取、驗證報告路徑與跨平台 lockfile

- **證據等級**：已重現
- **類型**：建議
- **位置**：`specs/001-calendar-foundation/contracts/openapi.json`（L40, L241, L256–L260, L329–L550, L2043）、`specs/001-calendar-foundation/tasks.md`（T005，L58–L65；T067，L294；T164，L773；T168，L777）、`specs/001-calendar-foundation/checklists/requirements.md`（L1–L38）
- **對應規範**：`sdd-review` `spec` 角色規範 §3、§5
- **描述**：
  1. `openapi.json` 兩處 `summary` 漏右括號 `）`（L40、L241），L2043 `GregorianToLunarRequest.date.description` 句段重複兩次「非法日期回 CAL_INVALID_DATETIME」。
  2. `openapi.json` 200 回應標頭宣告不一致：`/birth-moment` 宣告 `X-Request-Id`＋`Cache-Control`，`/solar-terms/{year}` 僅宣告 `X-Request-Id`，其餘四端點未宣告任何標頭，與 T067／T068「所有回應皆帶安全標頭與 `X-Request-Id`」不一致。
  3. T067 對完全不含個資的唯讀天文端點（`GET /solar-terms/{year}`、`GET /lunar/years/{lunar_year}`）一併強制 `Cache-Control: no-store`，錯失對靜態不可變天文資料的合理快取優化（僅含出生資料或錯誤的端點須 `no-store`）。
  4. T168 未指定最終驗證紀錄檔案路徑（例如 `specs/001-calendar-foundation/verification-report.md`），T164 寫「結果記入 PR 說明」，收尾佐證分散。
  5. T005 未要求在 `pyproject.toml`／`uv.lock` 確保跨平台解析（Windows 開發機＋Linux 容器，特別是 C 擴充 `ephem` 與 `numpy` wheel）。
  6. `checklists/requirements.md` 仍停留在 2026-12-13 版本，未隨後續多輪修訂更新。
- **發生條件**：文件閱讀、契約生成、跨平台 `uv sync` 與收尾驗證階段。
- **實際影響**：輕微契約／文件不整潔、跨平台 lockfile 意外缺 wheel，或驗證佐證難以集中追溯。
- **證據**：自動化腳本檢出 `openapi.json` 括號與重複描述（見第 5 節執行紀錄）；其餘見上述行號。
- **改善方向**：修正 `openapi.json` 勘誤與標頭宣告；指定 T168 產出固定驗證報告檔；於 T005 補上 `uv lock` 跨平台（Windows＋Linux）相容性檢查；評估放寬非敏感 GET 端點的 `Cache-Control`。

---

## 4. 深入分析（spec 角色審查章節）

### 4.1 追溯表（需求 ID → AC → plan 章節 → task ID）

> 註：全部 36 項 FR 與 10 項 SC 均有對應設計與任務，但標註問題 ID 處代表存在契約／邏輯矛盾或規格缺口。

| 需求 ID | 對應 AC（User Story／SC） | plan 章節 | task ID（測試／實作） | 備註 |
|---|---|---|---|---|
| FR-001 | US1 #2, SC-007 | Summary, R-11 | T088, T090, T094 / T097, T099 | 空字串時區未定義（SPEC-010） |
| FR-002 | US1 #5–6, SC-003, SC-006 | Constitution II-5, R-11 | T088, T093 / T097 | 負 DST 語意未定（SPEC-006） |
| FR-003 | US1 #5, SC-003 | R-11, R12 | T088, T093, T115 / T097, T099, T123, T126 | 負 DST 問題（SPEC-006） |
| FR-004 | Edge Cases, SC-007 | S-1, R2, R9, R13, R15 | T088, T090, T094, T115, T158 / T097, T100, T126 | — |
| FR-005 | US4 #6, SC-006 | S-3, R9 | T119, T121 / T126, T127 | 缺/雙日期物件未定義（SPEC-010） |
| FR-006 | US1 #8, SC-001 | R-03, R-04, R-08 | T034, T089, T091 / T038, T098 | — |
| FR-007 | US1 #1–4, SC-005 | R-08, data-model §2.6 | T089, T092 / T098, T099 | — |
| FR-008 | US1 #1–3, SC-005 | R-08 | T089, T092, T107 / T098 | T092/T107 重複遍歷（SPEC-014） |
| FR-009 | US1 #7, US5 #2 | R-08 | T089, T093, T145 / T099, T153 | — |
| FR-010 | US4 #1–4, SC-002 | R-06 | T053–T055, T105, T130 / T057, T058, T112, T136 | `gregorian_to_lunar` 簽章衝突（SPEC-008） |
| FR-011 | US4 #1–3, SC-002 | OD-03, OD-04, R-06 | T053, T054, T131, T132 / T057, T058, T136, T140, T141 | — |
| FR-012 | US4 #5, SC-007 | R-10 | T054, T119, T131 / T058 | 超年份範圍優先序模糊（SPEC-010） |
| FR-013 | SC-002 | OD-06, R-06, R-13 | T047, T048, T051, T130 / T138–T141 | — |
| FR-014 | US4 #7–8 | TD-5, R-11 | T023, T117, T132 / T029, T124, T136 | — |
| FR-015 | US2 #6, SC-003 | data-model §2.7, §2.14 | T105, T106 / T112 | — |
| FR-016 | US2 #1, SC-003 | data-model §2.7 | T103, T105 / T110 | — |
| FR-017 | US2 #2, SC-003 | data-model §2.7 | T103, T106 / T110 | — |
| FR-018 | US2 #4–5, SC-005 | data-model §1.2, §2.8 | T104 / T111 | — |
| FR-019 | US2 #3, Edge Cases | data-model §2.8 | T105, T106 / T111, T112 | — |
| FR-020 | US2 範圍驗證 | Constitution III-4 | T105 / T027 | — |
| FR-021 | US3 #1, #3, #5, Edge Cases | S-2, R9 | T115, T121 / T123, T127 | — |
| FR-022 | US3 #1–5, Edge Cases | R2, R12, R14 | T115, T116, T118, T120, T121 / T123, T126 | 非立春節 `year_pillar` 矛盾（SPEC-007）；`Evidence` 矛盾（SPEC-002） |
| FR-023 | US3 #6, US5 #6 | R-08, R10, R12, R15 | T117, T120, T148 / T125, T153 | 反事實重算邊界崩潰與污染（SPEC-003） |
| FR-024 | US5 #1, #4 | TD-3, R-12 | T145, T148 / T152, T153 | `off`＋經度欄位填法未定（SPEC-010） |
| FR-025 | US5 #1, #5 | data-model §2.4 | T145 / T152 | 換日線 −24h 缺陷（SPEC-005） |
| FR-026 | US5 #2–3, Edge Cases | data-model §2.4 | T145, T148 / T153 | — |
| FR-027 | US2 #7 | R-07 | T023, T105 / T029, T112 | — |
| FR-028 | US1 #1, US2 #1 | data-model §2.12 | T093, T105, T115, T145 / T099, T112, T123, T153 | `Evidence` 不可空與重複欄位（SPEC-002, SPEC-014） |
| FR-029 | SC-004 | R-07, R-15 | T024, T095a, T155 / T084 | — |
| FR-030 | （無獨立 SC，由 T024 驗收） | R-07 | T024 / T030, T165 | 草稿指紋表過度設計（SPEC-014） |
| FR-031 | SC-007 | TD-1, R-10, R8, R13 | T022, T061, T082b, T090, T094, T108, T115, T158 / T028, T072, T100 | 優先序缺口（SPEC-010） |
| FR-032 | SC-008 | S-1, R-09, R-10 | T022–T023, T061–T062, T068, T081, T082a–T149a, T156 / T028, T072–T073, T079, T084 | — |
| FR-033 | SC-010 | R-15, python-interface | T081, T082 / T084, T085 | 匯出遺漏與下游干支入口缺口（SPEC-008, SPEC-013） |
| FR-034 | SC-010 | R-15 | T095, T134 / T101, T137 | — |
| FR-035 | SC-010 | OD-10, R-09 | T060, T063–T067, T157 / T071, T074–T078, T086, T161 | 反代理雙重處理與 CORS 順序缺失（SPEC-004）；4 KiB 寫死（SPEC-013） |
| FR-036 | SC-007, SC-010 | TD-2, R-17 | T011, T082b, T094, T108, T121, T133, T149, T158 / — | OpenAPI 與 Pydantic v2 不可滿足（SPEC-001） |
| SC-001 | US1 #8 | OD-05, TD-4, R-04, R-13 | T043–T046, T051, T091 / T038, T098 | USNO > 2026 停止點過度設計（SPEC-012） |
| SC-002 | US4 #1–4 | OD-03, OD-04, OD-06, R-06 | T046–T048, T051, T130 / T057, T058, T138–T141 | — |
| SC-003 | US1–3 | R0, R3, R16, R-13 | T049a, T049b, T093, T106, T120, T131 / T110–T112 | — |
| SC-004 | — | R-15 | T095a, T155 / — | — |
| SC-005 | US1 #3, US2 #5 | D1, D2, R1, R5, R-08 | T040, T043, T044, T051, T052, T092, T104, T107 / T098, T111 | T092/T107 重複全範圍遍歷（SPEC-014） |
| SC-006 | US1–4 | R-13 | T092, T093, T104, T106, T131 / — | — |
| SC-007 | Edge Cases | R-10 | T082b, T090, T158 / — | — |
| SC-008 | — | R-09 | T062, T068, T082a–T149a, T156 / T073, T079 | — |
| SC-009 | — | R-14 | T159 / T084 | 冷快取未實測卻設 CI 硬失敗（SPEC-011） |
| SC-010 | — | R-09, R-15 | T063, T064, T095, T134, T157 / T074, T075, T101, T137 | — |

### 4.2 文件一致性問題

- **契約 vs 工具鏈**：`contracts/openapi.json` 與 R-17／T011 比對規則和 FastAPI＋Pydantic v2 實際輸出不相容（**SPEC-001**）。
- **契約 vs SPEC-R2-001**：`Evidence.lunar_month_source`、`Evidence.late_zi_advanced` 不可為 `null`，與 T115 (a)/(b)/(e) 衝突；`Evidence.true_solar_time` 在 `data-model.md` 與 `openapi.json` 的 `required` 不一致（**SPEC-002**）。
- **`spec`/`tasks` vs `plan`/`data-model`**：非立春「節」交接日的 `CalendarResult.year_pillar` 規定矛盾（**SPEC-007**）。
- **`python-interface.md` vs `tasks.md`**：匯出清單缺 `EphemerisIntegrityError` 與 15 個子型別，且 `gregorian_to_lunar(d: date)` 與 `INVALID_DATETIME` 衝突（**SPEC-008**）。
- **`spec.md` vs `checklists/requirements.md`**：檢核表勾選無實作細節滲入，實際 `spec.md` 已大量含括函式庫、內部欄位與任務編號（**SPEC-014**）。
- **契約細節**：`openapi.json` 摘要漏括號、描述句重複、各端點回應標頭宣告不一致（**SPEC-015**）。

### 4.3 需求遺漏（沒有想到的部份）

1. **國際換日線周邊（`UTC+13`／`+14` 配西經）真太陽時 −24 小時偏移**（**SPEC-005**）。
2. **負夏令時間時區（`Europe/Dublin`）冬季被標為 DST 且標準時刻撥快 1 小時**（**SPEC-006**）。
3. **南半球夏令時間（如 `Australia/Sydney` 1–2 月）橫跨春節與立春**，與 **DST 期間農曆月初一** 導致 `lunar_month_source` 與 `late_zi_advanced` 皆無法給單一非空值（**SPEC-002**）。
4. **反事實重算撞到支援年份邊界（`1900-01-01 00:00`、`2100-12-31 23:30`）、DST 切換邊界（1979-07-01 01:10、1979-09-30 22:50）與雙邊界交叉污染**（**SPEC-003**）。
5. **輸入驗證盲點**：農曆超年份範圍 vs 月表存在性檢查優先序、公曆超大/負年份溢出 Python `date`、`BirthMomentRequest` 缺日期或雙日期共存、`timezone: ""`、純公農曆端點多錯誤優先序、Python `date.fromisoformat()` 接受 `"20250801"`/`"2025-W31-5"`、`true_solar_time = off` 帶經度時的 `TrueSolarTimeCorrection` 欄位語意（**SPEC-010**）。
6. **下游整合盲點**：共用 `body_limit.py` 寫死 4 KiB 將阻擋未來元辰宮自述輸入；八字流年流日／紫微五虎遁宮干缺輕量共用入口；2025 年後出生者大運流年跨越 2100 年（**SPEC-013**）。
7. **並發與維運盲點**：FastAPI `def` vs `async def` 阻塞與 Skyfield 多執行緒安全、JPL FTP 單點故障、`/healthz` 503 與 fail-fast 啟動矛盾、跨平台 lockfile 與容器內建 healthcheck（**SPEC-011**、**SPEC-015**）。

### 4.4 架構風險

- **反代理安全鏈斷裂風險（P1）**：Uvicorn `--proxy-headers` 與應用層 `trusted_proxies` 雙層改寫／檢查，外加 `CORSMiddleware` 順序未定（**SPEC-004**）。
- **契約測試僵化鎖死風險（P1）**：手寫 JSON Schema 語法與 Pydantic v2 不相容，容易誘發不當繞過契約測試（**SPEC-001**）。
- **效能與 CI 穩定性風險（P2）**：標量求根＋未實測冷快取 CI 硬失敗＋PR CI 重複跑兩次全範圍 2,412 節邊界測試（**SPEC-011**、**SPEC-014**）。
- **不必要停止點風險（P2）**：USNO > 2026 年 ΔT 預測比較（TD-4）設為硬停止點（⛔），極可能因兩個外部機構預測分歧而卡住開發（**SPEC-012**）。
- **過度設計與高變更成本風險（P2）**：450 KB 文件多處 5–6 重複製貼上、184 項任務、生產碼草稿指紋登記表（**SPEC-014**）。

### 4.5 Task 拆分問題

- **Phase 1 依賴倒置與同檔衝突**：T006–T009 標 `[P]` 卻同改 `pyproject.toml`；T009（測 `uv.lock`）與 T010（驗已安裝 `tzdata`）排在 T012（產生 `uv.lock` 與 `uv sync`）之前（**SPEC-009**）。
- **Phase 2C 遺漏前置依賴**：T043–T049a 與 T041（`_provenance.py`）同標 `[P]`（**SPEC-009**）。
- **Phase 6／7／8 平行宣告矛盾**：L853 宣告可平行，但 `T133a`/`T149a`/`T156` 同改 `test_log_redaction.py`、`T136`/`T153` 同改 `service.py`（**SPEC-009**）。
- **粒度過細與過渡性雜務**：全案 184 項任務（含 12 個補丁子編號）、草稿指紋 5 階段接力（T024→T030→T058→T124→T141→T165）、為 3 個日期建專職爬蟲 T129、為紀錄檔建 AST 豁免白名單 T040/T049、T092 與 T107 重複全範圍 2,412 節查詢（**SPEC-014**）。
- **收尾驗證輸出路徑不明**：T168 未指定驗證報告檔名（**SPEC-015**）。

### 4.6 具體改善建議（對應「過度開發／優化／遺漏」三面向）

1. **開工前必修（解除 FAIL — 4 項 P1）**：
   - 修訂 `contracts/openapi.json` 與 R-17／T011，使其與 Pydantic v2 原生 JSON Schema 輸出相容並排除 FastAPI 內建 validation schema（**SPEC-001**）。
   - 將 `Evidence.lunar_month_source`、`Evidence.late_zi_advanced` 改為可為 `null`，並精簡 `Evidence` 與 `CalendarResult` 的重複欄位（**SPEC-002**）。
   - 改寫 R-08 反事實重算：對純領域子管線運作（不重走輸入範圍與鐘錶解析）、隔離節氣與時辰比較欄位、補齊三值晚子時設定規則（**SPEC-003**）。
   - 統一代理標頭單一責任層（建議停用 Uvicorn `--proxy-headers`，以應用層單一 `TrustedProxyMiddleware` 由右向左剝除受信任代理），並於 T069 明定含 `CORSMiddleware` 的完整 middleware 順序（**SPEC-004**）。
2. **補齊未想到的盲點（P2 缺陷與風險）**：
   - 修正 FR-025 換日線經度修正為 24 小時最短同餘差（**SPEC-005**），定案 `Europe/Dublin` 負 DST 語意（**SPEC-006**），統一非立春節日 `year_pillar`（**SPEC-007**），補全 `python-interface.md` 匯出與 `gregorian_to_lunar` 簽章（**SPEC-008**），補齊 5 項輸入邊界規則（**SPEC-010**），明定路由 `def`／執行緒安全／向量化求根／`fetch_ephemeris.py` 備援與 `--no-group tools`（**SPEC-011**），將 `body_limit` 改為可依路由設定以相容未來元辰宮（**SPEC-013**）。
3. **精簡過度開發與文件瘦身（可減少約 35–45 項雜務並降低維護風險）**：
   - **移除 TD-4 USNO > 2026 ΔT 停止點與 T129 GSFC 月相爬蟲**：USNO 只抽樣 ≤ 2026 年，遠期靠寿星＋PyEphem TT 雙源驗證（**SPEC-012**、**SPEC-014**）。
   - **移除生產碼「草稿指紋登記表」**：改於 T165 定版時在 `tests/unit/` 用單一 golden snapshot 鎖定 `RuleManifest` 與規則常數（**SPEC-014**）。
   - **合併 T092 與 T107 的重複全範圍遍歷**，並在 `events.py` 使用 NumPy 向量化求根加快冷啟動與 CI（**SPEC-011**、**SPEC-014**）。
   - **重整文件單一真相來源**：將 `spec.md` 中實作細節與歷史覆寫註記收斂回 `plan.md`/`research.md`，各文件僅引用單一真相而非 5–6 處重複抄寫（**SPEC-014**）；並修正 Phase 1/2C/6/7 的任務順序與 `[P]` 衝突（**SPEC-009**）。
   - **策略選項（請負責人評估）**：確認 001 是否仍需立即對外開放公開 HTTP 端點；若 001 僅先作為 Python 內部基礎層供 002（八字）呼叫、將公開 HTTP 與邊緣安全堆疊留待首個含前端或對外服務的 Feature 再實作，可立減約 40–50 項任務並提前交付第一個完整排盤功能（但若希望藉 001 先行建立全站共用的 `hbof.shared.http` 骨架，保留公開端點亦屬合理工程投資，唯需先修正 SPEC-001、SPEC-004、SPEC-013）。

## 5. 執行紀錄

| 指令 | 結束代碼 | 結果摘要 |
|---|---|---|
| `git rev-parse HEAD; git status --short` | 0 | HEAD 為 `d84e1c1f20cfcbb995e38f3cdb93bff6d6d4b5fe`，工作目錄乾淨 |
| Python 唯讀檢查 `tasks.md` 任務數與 `contracts/openapi.json` 結構 | 0 | 共 184 項任務（已完成 2 項，含 12 個字母後綴子任務）；檢出 2 處 `summary` 漏右括號與 1 處重複描述；36 FR 與 10 SC 皆在追溯表 |
| Python `zoneinfo` 唯讀實測 `Europe/Dublin`、`Australia/Lord_Howe`、`Australia/Sydney` | 0 | 重現 `Europe/Dublin` 2024-01-15 `utcoffset=0`, `dst=-1h`, `utcoffset-dst=+1h`（SPEC-006） |
| Python `zoneinfo` 唯讀實測國際換日線真太陽時公式（`Pacific/Apia`、`Tongatapu`、`Kiritimati`） | 0 | 重現 `lon_corr_min = -1467.0`／`-1480.8`／`-1469.2`，校正日期錯早一整天（SPEC-005） |

## 6. 需要人工確認

1. **是否精簡 Feature 001 範圍與過度工程化項目**（需專案負責人裁決）：
   - 是否維持 001 立即開放公開 HTTP 端點與完整安全中介層（約 40–50 項任務），或先以純 Python 內部基礎層交付以加速進入 002 八字排盤？
   - 是否同意移除 TD-4 的 USNO > 2026 ΔT 硬停止點（SPEC-012）、T129 NASA GSFC 月相爬蟲、T049 `dump_skyfield_delta_t.py`＋AST 豁免機制，以及生產碼草稿指紋登記表（改採測試端 golden snapshot）？
2. **P1 缺陷修正決策（修正後須重新核准設計定案）**：
   - SPEC-001：決定對齊 `openapi.json` 至 Pydantic v2 原生格式，或改寫 T011 為語意等價比對。
   - SPEC-002：核准將 `Evidence.lunar_month_source`、`Evidence.late_zi_advanced` 改為可為 `null`，並決定是否精簡 `Evidence` 與 `CalendarResult` 重複欄位。
   - SPEC-003：核准反事實重算改對內部純領域子管線執行並隔離各旗標比對範圍，以及 `LATE_ZI_HOUR` 三值設定的反事實定義。
   - SPEC-004：選定代理標頭的單一責任層（應用層 `TrustedProxyMiddleware` 或僅 Uvicorn `--proxy-headers`）並核准含 `CORSMiddleware` 的 middleware 順序。
3. **P2 領域規則裁決**：
   - SPEC-005（國際換日線 24 小時最短同餘差）、SPEC-006（`Europe/Dublin` 負 DST 語意）、SPEC-007（非立春節日保留唯一 `year_pillar`）、SPEC-010（5 項邊界輸入規則）。
4. **建立專案審查設定檔**：建議日後建立 `docs/review-profile.md`（本審查依 `sdd-review` 規範不自行建立），固定必讀清單、技術棧檢查清單與可執行／禁止指令，避免往後 `code`/`qa` 審查重複推導。
