# Research：八字命盤（002-bazi-chart）

**Feature**: `002-bazi-chart` | **Date**: 2026-12-19 | **Plan**: [plan.md](./plan.md) | **Spec**: [spec.md](./spec.md)

本文件記錄 Phase 0 技術決策、理由與替代方案。前端版本以 R-15 及兩份 pnpm-lock.yaml 為準，後端沿用 001。

專案負責人於 2026-12-19 確認 FR-029 餘秒規則並核准 plan v1.1.0 的六項決策，詳見 spec 第十二輪 Clarifications。

**核准門檻**（審查 `reviews/20261219-spec-codex-4.md` SPEC-006）：阻擋 tasks 的是 plan「Owner Decisions」表「阻擋 tasks」欄為「是」的 OD-01～OD-05、OD-08，須有附日期的核准；OD-06、OD-07 不阻擋 tasks。OD-06 只決定「選用哪個工具」，SC-003 須有完整驗證方案（R-13）是另一件事，不因 OD-06 不阻擋而免除。本文不變更任何核准狀態。

**2026-12-19 修訂**：依 `reviews/20261219-spec-codex-4.md` SPEC-001～SPEC-007 修正 R-01、R-02、R-07、R-08、R-12、R-13、R-14、R-15、R-17、R-20。

**2026-12-20 修訂**：新增 R-22（FR-005 邊界旗標延伸的依賴規則，專案負責人 2026-12-20 核准）。

---

## R-01 模組位置與分層

**決策**：新增 `backend/src/hbof/bazi/`，比照 `hbof.calendar` 分三層：

- `hbof.bazi.domain`：純函式領域層。查表、十神、藏干、長生、納音、空亡、通根、十神計數、五行分佈、干支關係、伏吟、神煞、格局名稱、雜氣候選、從格與化氣判定、印比合化驗證、大運、交運、流年分段與事件、命盤組裝、不可判定標記、證據、設定與規則版本。只依賴標準函式庫與 `hbof.calendar` 公開介面（`GanZhi`、干支工具、輸入輸出模型）；不 import FastAPI、Pydantic 或任何 I/O。
- `hbof.bazi.application`：`BaziService`，持有一個 `CalendarService`，負責「八字層欄位驗證 → 呼叫曆法層 → 組裝單張或兩張候選命盤」，是 FR-053 的唯一實作。
- `hbof.bazi.api`：FastAPI router 與 Pydantic schema，只做 request → 領域輸入、呼叫 service、結果 → response（比照 001 python-interface §5）。

公開介面為 `hbof.bazi`（`__all__` 見 [contracts/python-interface.md](./contracts/python-interface.md)）。Ruff `TID251` 維持對 001 內部套件的禁令，不對八字整包豁免。以 AST 測試限制外部模組匯入 `hbof.bazi.{domain,application,api}`，僅允許 `hbof.main` 掛載八字路由。八字 domain 禁止匯入 FastAPI、Pydantic、Starlette、Skyfield、zoneinfo 或曆法內部套件。

**`hbof.calendar.api` 的匯入例外**（SPEC-005）：現有 AST 測試以 `CALENDAR_API_IMPORTERS = frozenset({"hbof.main"})`（`backend/tests/unit/test_architecture_boundaries.py:50`）限定只有 `hbof.main` 能匯入 `hbof.calendar.api`，由 `scan_calendar_boundary`（同檔 `:196`）對 `hbof.calendar` 以外的所有模組強制。只改 Ruff 設定無效，R-02 的內嵌序列化必須同步改這項測試：

- 例外只有一組：匯入者 `hbof.bazi.api`（含其子模組）→ 被匯入模組恰為 `hbof.calendar.api.schemas`。以「匯入者 × 被匯入模組」的明確配對表示，不把 `hbof.bazi.api` 加進 `CALENDAR_API_IMPORTERS`（那會連 `hbof.calendar.api.router` 一起放行）。
- 反例測試 `MUST` 保留並新增：`hbof.bazi.api` 匯入 `hbof.calendar.api`（套件本身）、`hbof.calendar.api.router` 或任一 `hbof.calendar` 內部子套件仍判違規；`hbof.bazi.domain`、`hbof.bazi.application` 匯入 `hbof.calendar.api.schemas` 仍判違規；`hbof.main` 以外的其他模組維持原禁令。
- 001 `contracts/python-interface.md:33–34`「`hbof.calendar.api` 只由 `hbof.main` 掛載」的敘述隨 OD-01 修訂，寫明這一組唯讀匯入例外（掛載者仍只有 `hbof.main`）。
- **既有 001 測試的調整**（SPEC-002，裁決 2026-12-19）：`backend/tests/unit/test_architecture_boundaries.py:192–204` 的 `scan_calendar_boundary` 明確放行唯一配對 `(hbof.bazi.api.*, hbof.calendar.api.schemas)`，`CALENDAR_API_IMPORTERS` 維持 `{"hbof.main"}`；001 原有的其他判定與反例一律保留。比照 U-03、U-04，屬擴充而非放寬，經負責人核准（tasks 的邊界測試與實作任務）。

**理由**：憲法 VIII（模組化單體、核心領域不依賴 HTTP）；與 001 同構，審查與 CI 規則可沿用。

**替代方案**：把八字查表放進 `hbof.calendar` — 違反 001 FR-020（曆法層不得計算藏干、十神、納音、長生、大運）；拆成多個子模組套件（shensha、geju 各自成套件）— 目前只有一個消費者，YAGNI。

---

## R-02 曆法層（001）的介面擴充（OD-01）

002 需要三項 001 公開介面目前沒有的能力。spec FR-033、FR-039 規定不足時「依 001 的規則版本治理以擴充曆法層提供」，不得在八字模組另寫。

| 需求 | 001 現況 | 擴充 |
|---|---|---|
| 大運逐步進退、流年干支（FR-032、033、034，含超過 2100 年） | `ganzhi_of`、`year_ganzhi` 只在內部 `hbof.calendar.domain.sexagenary`，未匯出 | 匯出 `ganzhi_of(stem, branch)`、`year_ganzhi(year)`，新增 `ganzhi_offset(gz, steps) -> GanZhi`（序號加減後 mod 60）。純函式，不受 1900–2100 限制 |
| 起運所需的上一個、下一個「節」（FR-029），候選命盤各自的節區間（FR-039） | 只有 `CalendarResult.jie_interval`（等級 A 或窗口內無交接時才有）與 `solar_terms(year)`（限 1900–2100，邊界年取不到 1899、2101 的節）。內部已有 `hbof.calendar.domain.solar_terms.jie_interval_at(terms, instant)`（`backend/src/hbof/calendar/domain/solar_terms.py:97`），未對外 | 新增 `CalendarService.jie_interval_at(instant_utc) -> JieInterval`：把既有內部函式包成 service 方法，回傳包含該絕對時刻的節區間（左閉右開），沿用既有 1898–2101 年度快取，`instant_utc` 須帶時區。歸屬判定以含秒的絕對時刻進行，不先截到分鐘 |
| 等級 B、C、D 窗口的完整實際分鐘集合與各分鐘的當地鐘錶時刻（FR-039；001 Clarifications 2026-12-15：跳過的分鐘排除、重複的分鐘兩次都納入，集合可能不連續） | 對外只有 `window_start_utc`、`window_end_utc`，001 Assumptions 已註明「窗口的對外表示」有已知限制。001 `spec.md:61,369`、`domain/models.py:418–431,560–566`、`application/service.py:1094–1105,1249–1260` 內部已有逐段時刻集合 | 新增 `CalendarService.moment_instants(inp: BirthMomentInput) -> tuple[MomentInstant, ...]`：依絕對時刻排序列出輸入對應的每個真實分鐘，`MomentInstant(instant_utc, clock_local)`；等級 A 恰一筆；錯誤條件與 `resolve_birth_moment` 相同（同一份驗證） |

**`MomentInstant` 的兩個欄位**（SPEC-001、SPEC-007）：

- `instant_utc`：帶時區的絕對時刻，**保留秒**。001 輸入到分鐘、內部計算保留秒（001 `data-model.md:16–18`）；歷史 LMT 偏移帶秒時，當地整分鐘對應的 UTC 就帶秒，`application/service.py:863,946` 的單一時刻與 `:1094,1249` 的窗口時刻都原樣保留。`moment_instants` `MUST NOT` 把 `instant_utc` 截或捨入到整分鐘；等級 A 的值 `MUST` 與 `CalendarResult.moment.instant_utc` 相同。
- `clock_local`：naive 的當地鐘面讀數（年月日時分，秒恆為 0，不帶偏移）。與 001 `NormalizedMoment.clock_local`（帶偏移，例 `1979-08-15T07:30:00+09:00`，001 `data-model.md:196`）的對應：去掉偏移、鐘面讀數不變（上例為 `1979-08-15T07:30`）；等級 A 兩者 `MUST` 指同一個鐘面讀數。重複的鐘面讀數（DST 結束）以兩筆列出，`clock_local` 相同、`instant_utc` 不同；被跳過的讀數不出現。

**區間與窗口上限**　`jie_interval_at` 將帶時區時刻正規化為 UTC，保留秒。查詢範圍為 001 對外值 `[1898 小寒, 2101 大雪)`，區間為 `[start_jie, end_jie)`，缺時區或越界拋 `ValueError`。測試兩端點與跨 1900、2100 年界。窗口依 001 `clock_window` 於當地 [start, end) 的每個 :00 秒列舉有效 UTC 對應，依絕對時刻去重及排序。A 一筆，B 一般 120 個讀數至多 240 筆，早、晚子各 60 個讀數至多 120 筆，C、D 每日 1,440 個讀數至多 2,880 筆。上限是兩個 fold 的保守界，不能截斷或補齊。全空窗口回 `CAL_NONEXISTENT_LOCAL_TIME`，見 Python 契約 §7。

另允許 `hbof.bazi.api` 匯入 `hbof.calendar.api.schemas` 的曆法結果序列化函式與 schema，讓八字回應內嵌的曆法段與 001 `/birth-moment` 回應逐欄一致（不重寫序列化）；2026-12-23 專案負責人核准增列同模組的錯誤轉換 `calendar_api_error`（CODE-003）。這是唯一的匯入例外，強制方式見 R-01；兩份 OpenAPI 的組合與比對見 R-12。

**既有 001 測試的調整**（SPEC-002，裁決 2026-12-19）：`backend/tests/unit/calendar/test_public_interface.py:67` 斷言 001 契約 §1 匯入清單恰為 41 個名稱。OD-01 在該清單新增 `ganzhi_of`、`year_ganzhi`、`ganzhi_offset`、`MomentInstant` 後為 45 個，該行改為 45；原 41 個名稱以字面量清單保留並斷言仍全數在內，另斷言新增的恰為上述 4 個。比照 U-03、U-04，屬擴充而非放寬，經負責人核准（tasks 中緊接 001 契約修訂之後的測試任務）。

**版本**：三項都是新增介面，不改變任何既有方法的結果，`CALENDAR_RULE_VERSION` 維持 `1.0.0`（2026-12-23 因 QA-001 經專案負責人核准升為 `1.0.1`，與本次擴充無關），`version_summary_code` 不變；001 `contracts/python-interface.md` 加註修訂日期與條目（§1 匯入清單、§3 方法表）。新方法不開 HTTP 端點（001 FR-034 的端點清單不變）。新方法的測試排在 001 測試套件內、先紅後綠。

**「MINOR 擴充」與規則版本的關係**（SPEC-005）：001 `contracts/python-interface.md:125`（§4 第 9 點）預告干支工具「由 `hbof.calendar` 以 MINOR 擴充提供」，指的是程式內介面的向後相容新增（`__all__` 與 service 方法變多、既有簽章與結果不變），以該契約文件的修訂日期與條目記錄。`CALENDAR_RULE_VERSION` 管的是另一件事：曆法規則、流派預設與計算結果（001 FR-030、plan R3-14 的 golden snapshot）。本次擴充不改任何規則常數、預設值或既有輸出，沒有升規則版本的依據，故維持 `1.0.0`（其後因 QA-001 於 2026-12-23 經專案負責人核准升為 `1.0.1`，與本次擴充無關）。「規則 1.0.0 不變、舊結果不變」是擬議的不變條件，不是已驗證事實：實作後 `MUST` 以 001 既有的 golden snapshot、基準案例與契約測試全數回歸確認；若回歸顯示任何既有結果改變，停止並提報，不得以修改 snapshot 或預期值處理。

**理由**：憲法 VIII「曆法只有一份實作」；001 python-interface §4 第 9 點已預告以擴充方式提供干支工具。分鐘集合的 DST 例外屬時區知識，只能由曆法層給。

**替代方案**：
- 八字模組以 `window_start_utc`～`window_end_utc` 逐分鐘自己轉當地時刻 — 等於另寫時區邏輯，違反 FR-002。
- 把每分鐘清單放進 `CalendarResult` — 會改變 001 HTTP 回應與 openapi，屬破壞性變更。
- 以 `solar_terms(year±1)` 拼出前後節 — 1900-01 與 2100-12 取不到 1899、2101 的節，spec Edge Cases「支援範圍端點」要求必須正確。

---

## R-03 數值的精確表示

**決策**：領域層一律以整數做計算與比較，只在序列化時轉為十進位數字。

| 量 | 內部單位 | 例 |
|---|---|---|
| 藏干權重 w | 十分之一（整數）：專氣 12、本氣 10、中氣 5、餘氣 3 | 巳庚 5 |
| 十神加權值、F、E、印比透根、化神通根、同我藏干 w | 同上（天干計 10） | F＝2.3 存 23 |
| 五行分佈分數 | 二十分之一（整數）：天干 200、藏干 w×20，月支藏干再 ×3/2 後仍為整數 | 火 35 存 700 |
| 占比 | 以分子分母整數交叉相乘比較（≥30%、≥1.5 倍、全盤最大） | — |

輸出規則：分數與權重以 JSON number 輸出精確值（如 `2.3`、`52.5`）；占比輸出捨入到小數一位的百分比（四捨五入，half-up，由精確有理數計算）並另附整數分子分母供追溯。所有門檻（F ≤0.5、E ≥3.0、E 差 ≥0.5、同我 w ≤1.5、根 ≥0.5、化神根 ≥1.5）以整數比較，不用容差。

**理由**：FR-027 要求「以未捨入的精確值比較，不加容差」，且有多個等號邊界（SC-013）；浮點會讓 `0.3+0.5+...` 在邊界上出錯。

**替代方案**：`fractions.Fraction`／`decimal.Decimal` — 正確但較慢且序列化需額外處理；浮點加容差 — spec 明文禁止。

---

## R-04 規則表、規則版本與版本摘要

**決策**：

- 查表（藏干、十神、長生兩版、納音、空亡旬、干支關係、神煞核心與擴充、格局名稱、化神月份）寫成 `hbof.bazi.domain` 內的不可變常數（`Mapping`／`tuple`），以語言中立代碼為鍵與值；不從外部檔案載入。
- `BAZI_RULE_VERSION = "1.0.0"`、`BAZI_MATERIAL_VERSION = "2.4.6"`（首版的值；第十六輪為 `1.1.0`、`2.5.0`，第十八輪為 `1.2.0`、`2.6.0`，第十九輪為 `1.3.0`、`2.7.0`，第二十輪為 `1.4.0`、`2.7.1`，第二十二輪為 `1.5.0`、`2.9.0`，2026-12-29 與 `2.8.0` 合併後素材為 `2.10.0`，同日 Feature 003 修訂顯示方式後為 `2.10.1`；第二十四輪為 `1.6.0`、`2.11.0`）。變更偵測比照 001 plan R3-14：測試端的 golden snapshot（把所有規則常數與預設值序列化後比對），任一常數變動而版本未升即失敗（FR-042）。首次發布前在 1.0.0 內修正，仍須附回歸測試（FR-042 比照 001 FR-030）。
- 八字版本摘要代碼：以「八字規則版本＋完整八字層設定（含預設值）」的正規化 JSON 計算 SHA-256；JSON 結構為 `{"bazi_rule_version":"1.0.0","settings":{…}}`，`settings` 含全部 15 項（第十六輪起 17 項）八字層設定（含預設值與固定設定），值為列舉的實際字串值；遞迴依鍵名排序、緊湊分隔（`,`、`:`）、UTF-8、非 ASCII 不跳脫、無 BOM、無尾端換行；輸出 64 字元小寫十六進位。與 001 `version_summary_code`（可讀管線字串，不雜湊）格式不同，001 維持不變（2026-12-20 負責人裁決，修正原「取法與長度比照 001」的錯誤前提）。於 `hbof.bazi.domain` 自行實作（不 import 曆法內部）。曆法層的 `RuleManifest` 原樣內嵌（FR-041）。

**理由**：憲法 III（規則版本化、升版附回歸）；與 001 一致的治理方式，審查者不必學兩套。

**替代方案**：CSV／JSON 資料檔 — 需要載入與驗證程式，且 001 只有天文資料才用檔案；目前沒有非工程人員編輯表格的需求。

---

## R-05 設定的輸入形狀與錯誤順序

**決策**：

- 請求以兩個獨立物件傳設定：`calendar_settings`（原樣交給 001，未知名稱或值由 001 回 `CAL_UNKNOWN_RULE_SETTING`）與 `bazi_settings`（13 項可切換＋固定設定 2 項，第十六輪起 4 項；未知名稱、值或固定設定的其他值回 `BAZI_UNKNOWN_RULE_SETTING`）。
- 性別欄位在 schema 中為可選字串，由領域層驗證：缺少或 null 回 `BAZI_GENDER_REQUIRED`，字串但非 `male`／`female` 回 `BAZI_GENDER_INVALID`；非字串型別由 schema 擋成 `API_REQUEST_MALFORMED`（比照 001 對領域驗證字串欄位的型別錯誤處理）。
- `bazi_settings` 有多個錯誤時，依設定名稱字母序回報第一個（結果確定，與文件列舉順序無關）。
- 驗證順序固定（FR-050）：性別必填 → 性別值 → 八字層設定 → 交給曆法層（001 自有順序）。寫入 openapi 描述與契約測試。
- `bazi_settings` 允許額外欄位進入領域驗證（比照 001 TD-1），錯誤細節只回固定代碼 `<unknown>`，不回顯未知欄位名稱（FR-051）。

**理由**：兩層設定若放同一物件，同一個未知鍵該回 `CAL_*` 或 `BAZI_*` 會不明確；分開後 FR-004、FR-040 各自成立（US7 情境 8）。

**替代方案**：扁平合併 `settings` — 錯誤歸屬不明；以 Pydantic `Literal` 直接擋 — 會變成 `API_REQUEST_MALFORMED` 而不是 spec 規定的錯誤碼。

---

## R-06 部分命盤、不可判定欄位與候選命盤

**決策**：

- 命盤欄位一律可為 `null`，並以頂層 `undetermined_fields` 清單說明：每筆含欄位路徑（JSON Pointer，如 `/pillars/hour`、`/geju/cong_evaluations/0/gates/c`）、原因代碼（`HOUR_PILLAR_UNDETERMINED`、`DAY_PILLAR_UNDETERMINED`、`JIAOYUN_INSTANT_NOT_UNIQUE`、`DIRECTION_UNDETERMINED` 等）與上游代碼（001 `LimitationCode`，如有）。不以空字串、0 或猜測值代替。
- 計算時以「可判定柱集合」為單位：時柱不可判定時，整盤結構只以三柱計算並帶 `partial_basis: "WITHOUT_HOUR_PILLAR"`（FR-037）。日柱不可判定時，依賴日主的欄位整組不可判定（FR-038）；大運與流年只有十神（`stem_ten_god` 與藏干 `ten_god`）為 null，方向、干支、交運與流年干支照常輸出（US5 #3）。年柱不可判定時，空亡 `year_xun` 為 null（SPEC-001，裁決 2026-12-19）。
- 閘門與驗證條件有四態：`pass`、`fail`、`not_checked`、`undeterminable`；標籤上限規則依 FR-027 最後一點（有不可判定閘門時最高只到假從候選或假化）。
- 候選：回應頂層 `result_kind` 為 `chart` 或 `candidates`。`candidates` 時恰兩張（`before_transition`、`after_transition`），各自是完整命盤，附分歧「節」代碼與時刻；頂層不給任何單張命盤欄位（FR-039、SC-007）。
- 旗標延伸（`boundary_flag_extensions`）與 `undetermined_fields` 正交，部分命盤與候選命盤下的延伸規則見 R-22 與 data-model §2.26.6、§2.26.8。
- 2026-12-22 裁決補充：清單範圍（data-model §0.2）、`WITHOUT_YEAR_PILLAR`（§1.16）、部分命盤的閘門判定口徑（§2.18）與 `upstream_code` 取法（§2.25）。依據與實測數字見 tasks.md 末節「Phase 8（US5）裁決與紀錄」。

**理由**：憲法 IV；JSON Pointer 讓前端能把「無法判定」對到具體欄位（FR-060），測試也能逐欄斷言。

**替代方案**：每個欄位各帶 `{value, undetermined_reason}` 包裝 — 回應體積倍增、前端型別複雜；以 HTTP 206 表示部分 — 不符 001 慣例（部分結果不是錯誤）；列舉可能的時柱、全部一致才判定閘門（2026-12-22 否決）— FR-037 禁止假設時柱，`no_advance` 加 `next_day` 會出現五鼠遁以外的第 13 種時柱，且結果不一致時沒有標籤可放。

---

## R-07 起運、交運與交運區間的演算法

**決策**（FR-028–FR-032、FR-039）：

1. **方向**：依實際採用年界下的年柱天干陰陽與性別（FR-028）。年柱不可判定（候選時每張候選各自判定）則方向不可判定，大運與流年標 `DIRECTION_UNDETERMINED`。
2. **節與時間差**：對每個出生分鐘，以 `MomentInstant.instant_utc`（保留秒，R-02）呼叫 `jie_interval_at` 判定節歸屬，不先截到分鐘；順行用 `end_jie.instant_utc`，逆行用 `start_jie.instant_utc`（皆為四捨五入到分鐘的對外值，FR-029）。出生恰在交接分鐘時屬交接後（001 左閉右開）。
   - **時間差不一定是整數分鐘**（SPEC-001；先前「差值為整數分鐘」的假設不成立）。001 接受當地整分鐘輸入，但歷史偏移帶秒時 UTC 帶秒（`backend/src/hbof/calendar/application/service.py:863,946` 原樣保留）。合成案例：`Asia/Kolkata` 1900-01-15 07:30，偏移 +05:21:10，UTC 02:08:50，順行至下一節（對外整分鐘值）相差 29,022 分 10 秒；逆行方向的餘數則為 50 秒。分鐘法每差 1 分鐘折 2 小時，時辰法在整商邊界上差一個時辰（折 10 天），餘秒的處理會改變可見結果。
   - **餘秒裁決（FR-029，第十二輪）**　目標節確定後，以兩者的非負秒差 S 記錄 `seconds_diff`。分鐘法取 `m = (S + 30) // 60`（half-up，恰 30 秒進位），時辰法直接算 `S // 7200`。對外 `minutes_diff` 分別為 m 和 `S // 60`，捨入不改方向或節歸屬。
   - **測試**：餘 10 秒（順行）與餘 50 秒（逆行）兩個方向、分鐘法與時辰法兩種折算，各設案例（含時辰法整商邊界）。預期值由 001 獨立節氣參考 fixture 與字面量偏移手算（R-13），001 的輸出只用來證實餘秒存在，不作天文驗收基準（憲法 V）。
3. **折算**（`m` 見第 2 點）：分鐘法 `y = m // 4320`、`mo = (m % 4320) // 360`、`d = (m % 360) // 12`、`h = (m % 12) * 2`；時辰法 `q = S // 7200`、總天數 `q*10`、`mo_total = 總天數 // 30`、`d = 總天數 % 30`、`y = mo_total // 12`、`mo = mo_total % 12`、`h = 0`。
4. **交運時刻**：以該分鐘的當地鐘面讀數 `MomentInstant.clock_local`（naive 年月日時分，見 R-02、R-08）為起點，依序加 y 年、mo 個曆法月（月底夾日）、d 天、h 小時，全部加完後才捨去分鐘（精度到小時）。第 k 步＝第 1 步加 10(k−1) 年（2 月 29 日遇平年夾到 2 月 28 日），第 10 步結束界＝第 1 步加 100 年。全部是 naive datetime 的曆法加法，不做時區換算。
5. **區間**：等級 A 只有一個分鐘，L＝U。等級 B、C、D 對 `moment_instants` 的每個分鐘（候選時只取該候選窗口內的分鐘：`before` 為交接前、`after` 為交接當分鐘起）逐一執行 2–4 與第 6 點，**每個欄位各自**取最小、最大值，以 `{earliest, latest, is_unique}` 表示；`is_unique` 為該欄位在輸出精度下兩界相同（FR-039）。起運間隔以時間差的最小、最大值表示，對外再折成年月日時兩組。區間只表上下界，不保證中間每個值都有對應的出生分鐘（FR-039）；不同欄位的界限可能來自不同分鐘。實際分鐘集合由 001 提供：實測 `America/St_Johns` 2010-11-07 整日為兩段共 1,441 個實際分鐘、首尾跨度 1,500 分鐘，逐分鐘計算成本可忽略（見 R-19）。
6. **由界限推得的年齡與年份欄位**（SPEC-003）：全部由後端輸出，前端 `MUST NOT` 自行推算（憲法 II）。資料模型與 OpenAPI 的欄位名稱與形狀 `MUST` 一致（[data-model.md](./data-model.md) §2.21、§2.22、§6）。兩個共用形狀：`YMDRange = {earliest: {years, months, days}, latest: {years, months, days}, is_unique}`（依年、月、天的字典序取界）、`IntRange = {earliest: int, latest: int, is_unique}`。

   | 欄位 | 形狀 | 每個分鐘的值（再逐欄取界） |
   |---|---|---|
   | 起運實歲標籤 `age_label` | `YMDRange` | 折算結果的「X 歲 Y 個月 Z 天」（FR-031 主欄） |
   | 起運虛歲 `virtual_age` | `IntRange`＋`note_code: VIRTUAL_AGE_BY_GREGORIAN_YEAR` | 交運西元年−出生西元年＋1；代碼說明與農曆正月初一換歲的差異 |
   | 整歲簡法 `shorthand_label.years` | `IntRange`（整個 `shorthand_label` 只在起運顯示設為簡法時輸出，否則 `null`） | 該分鐘以 S // 86400 取滿整天，再依 FR-031 簡法算得的虛歲；不參與任何日期計算（FR-031、FR-040） |
   | 童限 `real_age` | `{start: YMDRange, end: YMDRange}` | `start` 為 0 歲 0 個月 0 天（恆唯一），`end`＝起運實歲 |
   | 第 k 步 `real_age`（k＝1…10） | `{start: YMDRange, end: YMDRange}` | `start`＝起運實歲加 10(k−1) 年，`end`＝起運實歲加 10k 年；第 10 步的 `end` 對應第 10 步結束界，後端直接給出，不靠下一列推得 |
   | 童限與各步 `virtual_age_range` | `{start: IntRange, end: IntRange}` | 起、訖界限各自對應的虛歲（西元年−出生西元年＋1，FR-031） |
   | 童限與各步 `year_range` | `{start: IntRange, end: IntRange}` | 起、訖界限各自對應的西元年 |

   - 起、訖兩端都是完整區間（各有 `earliest`、`latest`、`is_unique`），不以 `end_year_earliest`／`end_year_latest` 之類的攤平欄位或只給起點的 `real_age_start` 表示。終點是否含界、兩界相同時的呈現由 data-model 統一定義，OpenAPI 照同一定義。
   - **簡法必須是區間**：簡法「整天數除以三，餘一天捨、餘兩天進一年，再加一」在窗口內會跳值。合成案例：臺北 1996-06-17、男、時辰未知，順行至小暑的獨立參考時刻當地 7 月 7 日 04:00（`backend/tests/reference/fixtures/solar_terms.csv:1282`）；出生於 04:00 與 04:01 分別相隔整 20 天與滿 19 天，簡法虛歲為 8 與 7，`shorthand_label.years` 為 `{earliest: 7, latest: 8, is_unique: false}`。只給單一整數必漏一種可能。
   - 這些區間只代表界限。FR-034 的「歸屬未定」分段仍由 R-09 另外列示並列入不可判定欄位清單，不因年齡欄位已給區間而省略。

**理由**：spec US5 情境 6 已證明只看窗口首尾會漏掉極值（時辰法捨去與月底夾日都非單調），因此必須逐分鐘列舉；整數運算使結果可逐位比對。上下界是 001 實際分鐘集合逐一計算的結果，不是補造值（憲法 IV），所以由界限推得的欄位以區間表示、不另列為不可判定。

**替代方案**：只取窗口首尾 — spec 明文禁止；以浮點年數乘 365.2425 天 — 與素材曆法加法定義不符。

---

## R-08 交運起點採用的當地時刻（OD-05）

**決策（已核准）**：交運日期的起點採 001 的 `clock_local`（使用者輸入、經歷史時區解析後的當地鐘錶時刻，含夏令時間偏移）的當地年月日時分，不用 `local_standard`，也不用真太陽時校正後時刻。

- **取值方式**：001 `NormalizedMoment.clock_local` 帶偏移（001 `data-model.md:196`）；交運加法用的是去掉偏移後的鐘面讀數，即 `MomentInstant.clock_local`（naive，R-02）。去偏移時保留鐘面讀數，`MUST NOT` 先換算成 UTC 或標準時間再取讀數。
- **運算順序**：以含分鐘的鐘面讀數逐分鐘做曆法加法（年 → 曆法月 → 天 → 小時，月底夾日），最後才捨去分鐘（FR-030、R-07 第 4 點）。
- **起運時間差不受此選擇影響**：仍以絕對時刻計算（FR-029），真太陽時與夏令時間都不改變它。

**依據**　spec FR-030 及第十二輪 Clarifications。素材 `專案素材/ba-zi-kai-fa-zi-liao-gui-ge-shu.md:970–974` 與 `專案素材/li-fa-he-xin.md:157–163` 區分絕對時刻與鐘錶時間。真太陽時只影響時辰與日期判定。

**影響**（SPEC-007；先前「只在夏令時間期間相差 1 小時」的概括不成立）：

- **與 `local_standard` 相比**：兩者只在夏令時間期間不同，差距等於當時的夏令時間量。001 只把正的夏令時間量視為夏令時間（`standard_offset = utcoffset − SAVE`；SAVE 自 2026-12-23 起取自 tzdb 原始規則，專案負責人核准，001 research R-11），而正的夏令時間量不固定，不能假設為 60 分鐘：臺北 1979-08-15 07:30+09:00 的標準鐘面為 06:30，差 60 分鐘；`Australia/Lord_Howe` 2024-01-15 07:15 的 `local_standard` 為 06:45，差 30 分鐘。
- **輸出上的差別不是固定值**：交運時刻最後捨去分鐘，差 30 分鐘時兩種起點可能顯示相同的小時，也可能相差 1 小時；起點跨日，或加法遇月底夾日時，連日期都可能不同。
- **與真太陽時校正時刻相比**：差距與夏令時間無關，非夏令時間期間也可能不同。「只有夏令時間期間才有差」只適用於和 `local_standard` 比較。
- **測試**：臺北 60 分鐘、Lord_Howe 30 分鐘、捨分鐘後同小時與差一小時、起點跨日、月底夾日各設案例；預期值依 SC-004 由獨立參考時刻與字面量推得。

OD-05 已於 2026-12-19 核准，規格與計畫的驗收項目均以第十二輪記錄為準。

**替代方案**：`local_standard` — 與日柱判定基準一致，但與 spec「不做夏令時間換算」的字面不符；真太陽時校正後時刻 — 把只用於時辰與日期判定的校正帶進交運日期，spec 未採。

---

## R-09 流年清單與分段

**決策**（FR-034、FR-035）：

- 範圍：起年＝出生絕對時刻所屬的立春年（讀 001 的 `year_pillar_by_boundary.lichun`，在出生鐘面年 ±1 年內找 `year_ganzhi` 相同的西元年；六十甲子 3 年內不重複，結果唯一，與 001 內部的立春年完全相同。八字層不重算立春。該欄為 `null`（候選命盤的頂層）時起年不可判定，標 `LICHUN_YEAR_UNDETERMINED`；候選命盤改傳 `candidate.year_pillar_by_boundary.lichun`（T143）。2026-12-21 裁決）；迄年＝第 10 步結束界最晚值所在西元年。流年干支以 `year_ganzhi(西元年)`（立春界，FR-034）。
- 每年以 `[Y-01-01 00:00, (Y+1)-01-01 00:00)`（naive 當地時刻）裁切所有界限：各步交運的 `[L, U)`、第 10 步結束界 `[L, U)`。界限把年切成數段，每段標 `determined` 或 `undetermined`，列出一種或兩種歸屬（大運序號、`CHILDHOOD`、`OUT_OF_RANGE`），以及每種歸屬下與當步大運的事件。空段略去；L＝U 不生未定段。
- 與原局的事件不隨大運改變，每年只列一次（FR-035）。
- 流年清單由命盤內容決定，不讀系統時鐘（FR-043）。

**理由**：把每個界限都當成 `[L, U)`（唯一時 L＝U）可以用同一套程式處理唯一時刻、區間、跨年、元旦、第 10 步結束（spec Edge Cases「換運年」三例）。

**替代方案**：以月或日為格裁切 — 精度不足（交運到小時）且輸出膨脹。

---

## R-10 干支關係與事件偵測

**決策**：以資料表驅動。兩兩關係（天干五合、天干沖、地支六合、六沖、六害、六破、三刑兩兩、子卯刑、自刑）與三支關係（三合、三會、寅巳申／丑戌未整組）各為一張常數表；原局偵測對柱位組合逐一查表，大運與流年事件以同一組表對「流年 × 原局柱」「流年 × 大運」「大運 × 原局柱」查。成局一筆時抑制其子集半合與拱合；拱合的虛支不進入任何其他查詢；拱合填實與「補成三合／三會」另行比對。天剋地沖依剋的方向分兩個事件代碼（`SUI_KE_RI`、`RI_KE_SUI`）。

所有合類關係的成化狀態固定為 `NOT_DETERMINED_IN_THIS_RULE_VERSION`（FR-018）。化氣判定與印比合化驗證的結果不寫回關係紀錄（FR-027）。

**理由**：查表全組合測試（SC-002）可以直接對表格窮舉；原局、大運、流年共用一份規則。

**替代方案**：每種關係寫獨立函式 — 重複，且容易讓原局與流年的口徑分歧。

---

## R-11 從格、化氣與印比合化驗證的實作結構

**決策**：照 FR-027 的六步建成獨立純函式，彼此只透過不可變的證據物件傳遞：

1. `evidence_values(pillars)`：E（五行）、F、原始印比透根、五行分佈百分比所需分子分母。
2. `combinations(pillars)`：年月時三干的五合、三支俱全的三合三會及其素材 §10.3 成局判定。
3. `validate_yinbi_combination(pair, ...)`：七條逐條結果與配對等級（先後順序固定）。
4. `effective_yinbi_roots(...)`：只有「合化成功」才計算合化後值，並標來源。
5. `cong_candidates(...)`：所從排序、並列集合、主從狀態（FR-027 排序規則）。
6. `cong_evaluation(...)`、`huaqi_evaluation(...)`：閘門與標籤。

印比合化驗證的結果只流進閘門 (d)；型別上它不是任何盤面欄位的輸入（以參數型別保證 FR-027「不變條件」，並以 US6 情境 14 測試）。素材的成局轉化根只留文字、不實作，程式中不得出現對應分支（SC-013「墓庫排除標記出現次數為 0」以內容掃描驗證）。

**理由**：逐步函式可以對應 spec 的步驟編號寫測試（US6 情境 8 的六步、R/B 表的各欄）。

**替代方案**：單一大函式 — 難以對應測試案例表的逐欄斷言。

---

## R-12 HTTP 端點、限流與請求大小

**決策**：

- `POST /api/v1/bazi/chart`。用 POST 讓出生資料只在請求本文（FR-069）；語意仍是唯讀查詢（比照 001 `/birth-moment`）。路由函式用同步 `def`，在 threadpool 執行（001 python-interface §4 第 6 點）。
- `AppSettings.body_limit_overrides` 增加 `/api/v1/bazi/` 固定 4 KiB，優先於 `HBOF_MAX_BODY_BYTES`。超過 4,096 bytes 回 413 `API_PAYLOAD_TOO_LARGE`，分塊傳輸亦同。代理須保留此結構化錯誤與請求識別碼。
- 限流（OD-08）：`RateLimitMiddleware` 改為依路徑前綴選擇 token bucket 與錯誤碼：`/api/v1/calendar/` → `CAL_RATE_LIMITED`，`/api/v1/bazi/` → `BAZI_RATE_LIMITED`，兩個前綴各自一組 bucket（同一來源分別計數），沿用 `HBOF_RATE_LIMIT_PER_MINUTE`、`HBOF_RATE_LIMIT_BURST`（預設每分鐘補充 60、容量 20，兩桶取相同設定且分開扣抵，不另設八字變數）。`/healthz` 不限流維持現狀。
- 錯誤：`shared.errors.ErrorCode` 新增 4 個 `BAZI_*`，HTTP 狀態 `BAZI_GENDER_REQUIRED`／`BAZI_GENDER_INVALID`／`BAZI_UNKNOWN_RULE_SETTING` 為 422、`BAZI_RATE_LIMITED` 為 429；`CalendarError` 原碼與原 `details` 透傳（FR-004）。`API_*` 傳輸層錯誤沿用。
- CORS、Origin guard、安全標頭、HTTPS guard、信任代理、白名單日誌全部沿用；`CORS_ALLOW_METHODS` 已含 POST。
- 回應不在應用層壓縮；由 TLS 邊緣代理處理（R-17）。
- 限流與大小上限的回歸案例：同一來源在兩個前綴的額度互不消耗（雙向）、429 帶 `Retry-After`、本文 4,096 bytes 通過而 4,097 bytes 回 413 `API_PAYLOAD_TOO_LARGE`、`/healthz` 豁免、兩個前綴以外的路徑行為不變。FR-050、FR-054 只要求八字超限回 429 `BAZI_RATE_LIMITED`；分桶與 4 KiB 是本計畫的技術選擇（OD-08）。
- **兩個前綴以外的路徑**（U-02，裁決 2026-12-19）：只把 `/api/v1/bazi/` 拆成獨立 bucket；其他所有非 `/healthz` 路徑（含 `/api/v1/calendar/`、404 路徑、`/docs`）維持現行共用的曆法 bucket，超限回 `CAL_RATE_LIMITED`，行為不變。
- **既有 001 測試的調整**（U-03、U-04，裁決 2026-12-19；SPEC-002 補齊，裁決 2026-12-19）：`backend/tests/unit/shared/test_errors_http.py:141` 的 `len(ErrorCode) == 21` 改為「001 的 21 碼與各自 HTTP 狀態以字面量清單斷言不變，全集為 25 碼」；同檔 `:139–140` 以 001 契約比對整個 `ErrorCode` 列舉，以及 `:158–174` `test_error_models_match_contract_components` 以 001 契約比對 `ErrorCode`、`ErrorDetails` schema，一併改為：001 子集 21 碼（順序與值）與 001 錯誤 schema 的列舉值、欄位不變（以 001 契約斷言其為全集的子集），全集 25 碼及 `ErrorCode`、`ErrorDetails` 全站 schema 與 002 契約一致，其他錯誤 schema（`ErrorResponse`、`ErrorBody` 等）照舊比對 001 契約；`backend/tests/unit/shared/test_config.py:274–276` 的 `body_limit_overrides` 精確斷言改為保留 `(CALENDAR_API_PREFIX, 4096)` 並新增 `("/api/v1/bazi/", 4096)`；`backend/tests/contract/test_contract_solar_terms.py:43–49` 與 `backend/tests/contract/test_error_code_matrix.py:765–772` 的整份文件比對改為只比對 001 自己的路徑與 schema（模組層），全站完整性由下述全站層比對承擔。001 原有的其他斷言一律保留。這是擴充而非放寬，經負責人核准。

**全站 OpenAPI 契約的組合與比對**（SPEC-005）：現有契約測試以 `diff_openapi`（`backend/tests/contract/conftest.py:135`）比對「001 契約文件」與「應用程式實際產生的 OpenAPI」的全部 paths 與 schemas。002 掛上 router 後，同一個應用程式多出 `POST /api/v1/bazi/chart`，共用的 `ErrorCode` 由 21 個變 25 個；審查以記憶體合併模擬，既有比對會回報「002 路徑多出」與 `ErrorCode` 不符。處理方式採**嚴格合併契約**，兩層斷言並存：

1. **全站層**：測試端把 001 與 002 兩份 `contracts/openapi.json` 合併成一份全站契約，再以既有 `diff_openapi` 與應用程式實際輸出做完整比對，比對規則不放寬。
   - paths：兩份的聯集；同一個路徑＋方法 `MUST NOT` 同時出現在兩份文件。實際輸出多出或缺少任一路徑都失敗，不設忽略清單。
   - schemas：兩份的聯集。同名 schema（審查實查 36 個）除下列共用錯誤 schema 外 `MUST` 逐欄相同，不同即合併失敗；不以「後者覆蓋前者」合併。
   - 共用錯誤 schema `ErrorCode`、`ErrorDetails`（目前僅這兩個同名而不同）：全站版本是兩份的聯集。`ErrorCode` 為 001 的 21 個加 4 個 `BAZI_*` 共 25 個；002 契約所載版本 `MUST` 等於這個聯集，且是 001 版本的向後相容擴充（001 的列舉值與欄位全數保留、定義不變）。允許不同的同名 schema 以明列清單表示，清單外出現差異即失敗。
2. **模組層**：各模組已凍結的對外行為各自斷言，不因合併而略過。001 契約所載的全部路徑（五條 `/api/v1/calendar/` 路徑與 `/healthz`）及其請求、回應 schema 仍逐項比對 001 契約；001 的 21 個錯誤碼、各自的 HTTP 狀態與錯誤碼矩陣測試原樣保留；002 的路徑與 schema 比對 002 契約。錯誤碼歸屬以契約測試斷言：`BAZI_*` 只出現在八字端點，曆法端點 `MUST NOT` 回 `BAZI_*`；八字端點透傳曆法領域錯誤原碼（FR-004），但超限只回 `BAZI_RATE_LIMITED`、不回 `CAL_RATE_LIMITED`（FR-050）。
3. 測試排在實作之前（先紅）：合併規則本身另有單元測試，涵蓋路徑重複、清單外同名 schema 不同、共用 schema 缺 001 既有值三種失敗情形。

**理由**：沿用 001 已審查通過的安全設計；分桶避免曆法端點流量擠掉命盤端點，錯誤碼依端點歸屬符合 FR-050（`CAL_RATE_LIMITED` 只屬 001）。嚴格合併讓「全站完整路由」與「各模組凍結行為」同時受檢，新增路徑不會被當成例外略過（憲法 V 驗證誠信、「OpenAPI 為契約單一真相來源」）。

**替代方案**：共用一組 bucket 但依路徑換錯誤碼 — 兩端點互相消耗額度；新增限流套件 — 001 已決定不引入（001 plan VIII-5）；讓 001 契約測試忽略非 `/api/v1/calendar/` 路徑或只比對子集 — 等於放寬比對，新增或誤掛的路徑不再受檢；把 002 的路徑與錯誤碼寫回 001 契約文件 — 001 契約已凍結，且模糊模組邊界；各模組各自起一個只掛自己 router 的應用程式來比對 — 驗不到實際部署的全站路由與共用錯誤碼。

---

## R-13 獨立參考來源（SC-003、SC-004）

**決策**：

- **SC-003 的來源工具**（OD-06）：沿用 001 已核准的 `lunar_python==1.5.0`（tools 群組，MIT 授權，寿星傳承；001 `plan.md:169,188`、`backend/pyproject.toml:24–26`）。新增 `backend/tests/reference/tools/build_bazi_cases_shouxing.py`，以固定種子產生至少 500 組合成完整輸入（等級 A，1900–2100、四種大運方向組合、晚子時與各時辰），寫成 `bazi_cases_shouxing.csv`＋provenance。工具一律不得 import `hbof`、`skyfield`、`jplephem`（沿用 001 `test_tools_independence.py`）。001 核准的是這個工具用於 fixture；002 的驗收範圍由 SC-003 決定，不因工具已核准而縮小。
- **SC-003**　至少 500 組相同的完整輸入都必須涵蓋每個指定欄位，與獨立且允許商業轉散布的開放授權來源 100% 一致。禁止用不同子集湊各欄數量。素材查表、自寫公式與 provenance 僅作補充。
- **欄位覆蓋矩陣**：下表是設計；工具任務 `MUST` 逐列實測並把實際的設定對應、正規化規則與有效比對數寫入 provenance，並以測試斷言每一列的有效比對數 ≥ 500。審查只抽查到這些值「可以取得」（500 組探測涵蓋 201 個年份、12 個時支、四種性別與順逆組合），尚未證成逐欄一致。

  | SC-003 欄位 | 對齊的設定（口徑） | 獨立來源取值（`lunar_python` 1.5.0） | 正規化 | 有效比對數下限 |
  |---|---|---|---|---|
  | 四柱干支（年、月、日、時） | 001 年界與晚子時設定；晚子時以來源的 `setSect` 對齊（對應關係實測後記錄） | `EightChar.getYear`／`getMonth`／`getDay`／`getTime` | 中文干支 → 甲子序號 | 500 組 × 4 柱 |
  | 每柱干支五行、陰陽 | FR-007 | 來源干支序列與 `get{…}WuXing` | 分離干支五行，按來源天干地支序列奇偶正規化陰陽 | 500 組 × 4 柱 |
  | 每柱天干十神 | 無流派設定 | `get{Year,Month,Day,Time}ShiShenGan` | 十神名稱 → 語言中立代碼；日柱天干對應日主標記 | 500 組 × 4 柱 |
  | 每柱藏干（含順序） | 藏干順序＝軟體版（預設；來源預設順序與素材 §4.1 一致，巳為丙庚戊） | `get{…}HideGan` | 天干名稱 → 索引，保留順序，依獨立藏干表的長度與位置對應氣位，權重常數另按 FR-009 全查表 | 500 組 × 4 柱 |
  | 每柱藏干十神 | 同上 | `get{…}ShiShenZhi` | 依藏干順序逐位對應 | 500 組 × 4 柱 |
  | 每柱十二長生 | 土的長生＝火土同宮（預設；來源戊同丙、己同丁） | `get{…}DiShi` | 階段名稱 → 代碼 | 500 組 × 4 柱 |
  | 每柱納音 | 無流派設定 | `get{…}NaYin` | 納音名稱 → 代碼，保留尾字的納音五行 | 500 組 × 4 柱 |
  | 空亡 | 依 spec 採用的基準柱（來源可分取年旬空、日旬空） | `get{…}XunKong` | 兩個地支 → 索引集合，逐一核對四柱落空位置 | 500 組 × 每個基準柱 |
  | 大運干支序列（10 步） | 方向依性別與年干（FR-028）；性別以 `getYun(性別)` 對齊 | `getYun(…).getDaYun(11)`：首筆為空干支，其後 10 步的 `getGanZhi()` | 只取干支序列；不取來源的交運年份或年齡 | 500 組 × 10 步 |
  | 流年干支 | 立春年界（FR-034） | 對清單中每個西元年 Y，取寿星「Y 年立春之後」的年柱干支（例：Y 年 7 月 1 日 12:00 的 `EightChar.getYear()`）；審查抽查 1899、2100、2211 年皆可取值 | 中文干支 → 甲子序號 | 500 組 × 各自的全部流年 |

- **流年的年份清單另行獨立驗證**：清單起年（出生絕對時刻所屬的立春年）由 001 獨立節氣參考 fixture 的立春參考時刻判定；迄年（第 10 步結束界最晚值所在西元年）由測試端獨立寫成的折算函式推得（同 SC-004 的做法）。`MUST NOT` 直接沿用來源 `Yun` 的交運年份或 `getLiuNian()` 清單當作年份範圍——那是另一套交運口徑。流年干支逐年取外部來源，不以被測系統或 `year_ganzhi` 同一公式自證。
- **口徑不同時的處理順序**：(1) 先以雙方都能表達的設定對齊（來源的 `setSect`、`getYun` 參數；本系統的八字層與曆法層設定），在對齊的口徑下比對；(2) 對齊後仍有欄位無法由這個來源覆蓋到 500 組，補另一個獨立、允許商業轉散布的開放授權來源——這屬新依賴，須依憲法「依賴與外部服務治理」另行提報並取得核准；(3) 確實找不到獨立來源的欄位，提報專案負責人並處理上游規格，`MUST NOT` 以排除欄位宣告 SC-003 通過，也不得視為憲法 V 的豁免。
- **同口徑不一致**：停止、查證並提報（憲法 V：素材與獨立來源不一致時先查證並經核准修正素材，再更新測試）；`MUST NOT` 改預期值、改素材遷就或把該欄移出比對來求通過。
- **SC-004、SC-005**：起運與交運預期值由 001 既有的獨立節氣參考 fixture（`solar_terms.csv`，寿星＋PyEphem 交叉，附 USNO、CWA 官方抽樣）推得：測試端以獨立寫成的折算函式（不 import `hbof.bazi`）或字面量手算值計算，`MUST NOT` 用被測系統自算的交接時刻。spec US3 情境 15、US5 情境 1、6、US7 情境 12 的數值已由審查者以同一 fixture 驗算。
- **素材案例**：§18.1、§19 案例 1–6、§19.1 參考命例、spec 測試案例表 B1–B3／R1–R10、US6 情境 16–19 直接寫為字面量 fixture，附素材章節與版本 provenance。

**理由**：001 已建立獨立來源工具鏈與隔離規則，延用可避免新依賴；SC-003 與憲法 V 要求的是「每個欄位都經獨立來源核對」，所以以覆蓋矩陣逐欄交代來源與有效比對數，而不是以工具已核准代替驗收方案。

**替代方案**：新增其他排盤函式庫作為主要來源 — 需新的依賴核准，且多數只有 GPL 或無授權聲明，不符 spec「允許商業轉散布的開放授權」（僅在上列順序第 2 步確有缺口時才提報）；以素材查表或自寫公式覆蓋異口徑欄位與流年干支 — 不是獨立來源，無法據以宣告 SC-003 達標（SPEC-002）。

---

## R-14 全組合回歸（518,400 盤）

**決策（OD-07）**：新增 `exhaustive` pytest marker（預設排除），列舉 60 年柱 × 12 月支 × 60 日柱 × 12 時支的合成四柱，只跑格局層（不經曆法層）。斷言：(1) 第九輪歷史統計的重現方式（spec Assumptions，每盤一票）得到 不入從 480,729、假從候選 23,703、真從候選 13,968；(2) 對外清單的候選數一、二、三行分佈 387,053／125,260／6,087（審查報告 codex-2 §5）；(3) 驗證紀錄與從格證據中墓庫排除標記出現 0 次。三行全同分 972 盤是三行 6,087 盤的子集，不另成一類。CI 的每週排程（`schedule`）與手動觸發（`workflow_dispatch`）兩種觸發都執行完整 `exhaustive`，PR 與 push 不執行（R-20）。

**理由**：這組數字來自審查者在 repo 外的獨立試算（不是被測系統），並經 `reviews/20261219-spec-codex-4.md` §4.2 以素材固定表獨立重現兩組各合計 518,400，可作回歸防護。它不是權威來源，只防止實作偏離 spec 的規則；結果不符時先檢查實作與 spec 的對應，再提報，不得直接改預期值，也不得依歷史計票刪減 API 回傳的候選。

**替代方案**：不做全組合測試 — 門檻規則的交互作用只靠少數案例難以涵蓋；每次 PR 都跑 — 耗時（預估數十秒到數分鐘），不適合每次提交。

---

## R-15 前端技術選型（OD-02、OD-03）

**決策**：前端放在 repo 根目錄 `frontend/`，pnpm 管理。

| 類別 | 套件與版本（2026-12-19 實查存在於 npm registry） | 憲法清單 | 用途 |
|---|---|---|---|
| 執行環境 | Node.js **24.18.1**（24 為 LTS）、pnpm **12.30.1** | pnpm ✅ | 建置與測試 |
| 框架 | vue 3.5.48、pinia 4.1.1、vue-router 5.7.6 | ✅ | 鎖定技術棧 |
| 建置 | vite 8.4.4 | ✅ | 開發伺服器、正式建置 |
| 建置（SFC） | @vitejs/plugin-vue 6.1.2 | 未單列，新增 | 讓 Vite 編譯 Vue 單檔元件 |
| 型別 | typescript **6.0.3**、vue-tsc 3.4.3 | ✅ | 型別檢查 |
| 測試 | vitest 5.1.2、@vue/test-utils 2.6.0、@playwright/test 1.66.1 | ✅ | 元件與 E2E 測試 |
| 測試（DOM） | jsdom 31.3.0 | 新增 | Vitest 元件測試的 DOM 環境 |
| 無障礙 | @axe-core/playwright 4.14.1 | 新增 | SC-017 自動化掃描 |
| 契約型別（獨立工具專案） | openapi-typescript 7.13.0、typescript 5.9.3（只在 `frontend/tools/openapi/`） | 新增 | 由 openapi 產生 TS 型別 |
| 品質 | eslint 10.17.0、prettier 3.10.3 | ✅ | Lint、格式 |
| 品質（外掛） | typescript-eslint 8.76.0、eslint-plugin-vue 10.13.0 | 新增 | TS 與 Vue 模板的 Lint |
| 字型 | @fontsource/iansui 5.3.2、@fontsource/noto-serif-tc 5.3.2（OFL） | 新增 | 自架字型，避免第三方字型請求 |

- **Node 與 pnpm 鎖到修訂版**（SPEC-004）：Node 鎖 24.18.1、pnpm 鎖 12.30.1，不只寫「24 LTS」。`jsdom@31.3.0` 的 `engines` 在 Node 24 要求 `^24.15.0`，24.18.1 符合；較舊的 24.x 修訂版會不符。鎖定方式：`package.json` 的 `engines.node` 與 `packageManager: "pnpm@12.30.1"`（corepack）、Node 版本檔、CI 的 Node 設定、前端建置映像的 Node 標籤（R-17）四處一致，`frontend/` 與 `frontend/tools/openapi/` 兩個專案都鎖同一組版本。
- **TypeScript 維持 6.0.3、不用 7.x**：2026-12-19 npm `latest` 為 7.1.2。`typescript-eslint@8.76.0` 的 peer 範圍為 `>=4.8.4 <6.1.0`，6.0.3 在範圍內、7.x 不在，這是鎖版的直接依據。`vue-tsc@3.4.3` 依賴 `@volar/typescript` 2.4.34，與 7.x 的相容性未驗證；不以「7 為原生實作」斷定所有 7.x 必然不能用。待 typescript-eslint 與 vue-tsc 都明確支援後再評估升版。
- **openapi-typescript 隔離為獨立工具專案**（SPEC-004）：`openapi-typescript@7.13.0` 的 peer 為 `typescript ^5.x`，與主專案的 6.0.3 衝突；同裝一處時嚴格 peer 檢查可能拒絕（審查未實測安裝）。處理方式：
  - 新增 `frontend/tools/openapi/`，是獨立的 pnpm 專案：自己的 `package.json`（只有 `openapi-typescript@7.13.0` 與 `typescript@5.9.3`）與**自己的 `pnpm-lock.yaml`**，不是 `frontend/` 的 workspace 成員，兩邊的依賴樹互不解析。
  - 主專案 `frontend/` 不安裝 openapi-typescript；其 TypeScript 只有 6.0.3 一份。
  - `corepack pnpm run gen:api` 在 frontend 內呼叫工具目錄的 generate，輸出 `frontend/src/api/schema.gen.ts` 並交由主專案 TS 6.0.3 與 vue-tsc 驗證。
  - `MUST NOT` 以 pnpm 的 peer 規則覆寫（忽略或放寬 peer 範圍）讓兩者同裝。
- **驗證**　兩處均以獨立 `pnpm-workspace.yaml` 設定 `strictPeerDependencies: true`、`engineStrict: true`，各執行 `corepack pnpm install --frozen-lockfile --strict-peer-dependencies`。執行型別產生與檢查，待應用建立後再跑 ESLint、Vitest、Vite build 與 E2E。
- **發布時間**　鎖檔生成時 pnpm 自動為明確指定的 `vue-router@5.7.6` 加入單一版本的 minimumReleaseAgeExclude。2026-12-19 核對 registry integrity 與鎖檔一致。等待期於臺北時間 2026-12-20 01:42:55 結束，屆時移除此項再跑 frozen install。此設定不放寬 peer 範圍，不適用其他版本。
- **樣式（OD-03）**：Vue SFC 的 scoped CSS＋全域設計 token（CSS custom properties），移植 `preview/` 的 `tang.css`、`module.css` 水墨長卷樣式與色票；不引入 UI 元件庫或 CSS 框架。只移植八字頁用到的部分。原型 `preview/art/` 有 9 張 PNG，合計 20,150,260 bytes，其中 `brush.png` 582,159、`prints.png` 3,208,894（審查實測；先前「2–3 MB」的說法不準確）；只轉八字頁實際用到的圖，事先轉成 WebP 並提交（一次性轉換，不加入建置依賴；U-05，裁決 2026-12-19：以本機 libwebp `cwebp` 轉檔，工具版本、參數與轉換前後大小記入 provenance 與驗收報告），作為遮罩的圖須檢查透明度是否保留。WebP 的實際壓縮成效尚未量測，轉檔後記錄。
- **型別同步**：在 `frontend/tools/openapi/` 以 openapi-typescript 從 `specs/002-bazi-chart/contracts/openapi.json` 產生 `frontend/src/api/schema.gen.ts` 並提交；CI 重新產生後 `git diff --exit-code`，不同即失敗（憲法「前端型別與 OpenAPI 同步」）。

**清單外依賴的必要性、替代方案與成本**（憲法「依賴與外部服務治理」；OD-02）。下列項目未逐名列在憲法「預設建議工具鏈」，專案負責人已於 2026-12-19 同意：

| 依賴 | 用途與必要性 | 替代方案 | 導入與維護成本 |
|---|---|---|---|
| @vitejs/plugin-vue 6.1.2 | Vite 本身不編譯 `.vue`；這是 Vue 官方的 Vite 外掛，與已列入憲法的 Vite、Vue 3 配套。憲法未單列，故補列說明 | 不用單檔元件、改寫 render function — 偏離 Composition API＋SFC 慣例，scoped CSS（OD-03）與 `vue-tsc`、eslint-plugin-vue 的 SFC 檢查都用不上；改用 JSX 外掛 — 一樣是清單外依賴 | 只在開發與建置期；升 Vite 或 Vue 時須一併核對其 peer 範圍 |
| jsdom 31.3.0 | Vitest 元件測試需要 DOM 環境（SC-015） | happy-dom — 同為清單外依賴，省不掉核准；Vitest 瀏覽器模式 — 每次元件測試都起瀏覽器，較重，E2E 已由 Playwright 負責 | 只在測試期；綁定 Node 下限（`^24.15.0`），升 Node 或 jsdom 時須核對 `engines` |
| @axe-core/playwright 4.14.1 | SC-017 要求自動化無障礙掃描且可回歸 | 只做人工檢查 — 無法在 CI 回歸；自寫檢查規則 — 重造且不完整 | 只在測試期；規則隨升版調整，升版後可能出現新違規，須檢視而非關閉規則 |
| openapi-typescript 7.13.0（＋工具專案內的 typescript 5.9.3） | 憲法要求前端 TypeScript 型別與 OpenAPI 保持同步；由契約產生型別，缺漏代碼時型別檢查失敗（R-16） | 手寫型別 — 會與契約漂移；把整個前端降到 TypeScript 5.9.3 — 可免隔離，但放棄已選定的 6.0.3；改用明確支援 TypeScript 6 的產生器 — 本次未查得並驗證過的選項；覆寫 peer 規則同裝 — 隱藏不相容 | 只在開發與 CI；多一個獨立 pnpm 專案、一份 lockfile、一次安裝與一次依賴稽核；openapi-typescript 支援 TypeScript 6 後可併回主專案 |
| typescript-eslint 8.76.0 | ESLint 需要它才能解析與檢查 TypeScript（憲法列 ESLint） | 只靠 `vue-tsc` — 失去 Lint 規則 | 只在開發與 CI；其 peer 範圍（`<6.1.0`）限制 TypeScript 升版 |
| eslint-plugin-vue 10.13.0 | ESLint 需要它才能檢查 `.vue` 模板與 SFC | 不檢查模板 — 模板錯誤與無障礙相關寫法無 Lint | 只在開發與 CI |
| @fontsource/iansui 5.3.2、@fontsource/noto-serif-tc 5.3.2 | 水墨參考（FR-069 指定）所用字型；自架才能滿足不發第三方請求與 CSP `font-src 'self'`（R-16） | Google Fonts 等 CDN — 第三方請求；手動下載字型檔提交 — 沒有版本與授權（OFL）追蹤；只用系統字型 — 偏離水墨參考 | 唯二進入建置產物的清單外依賴（靜態字型檔，無執行期第三方服務）；中文字型檔體積大，實作時量測並只引入用到的字重 |

**理由**：憲法「預設建議工具鏈」已列 Vue Router、Vite、pnpm、Vitest、Vue Test Utils、Playwright、ESLint、Prettier、vue-tsc；清單外項目都是建置、測試、型別或字型所需，沒有執行期第三方服務。隔離產生器可同時保留 TypeScript 6.0.3 與各套件宣告的 peer 範圍，不靠覆寫規則。

**替代方案**：Tailwind／UnoCSS 或 UI 元件庫 — 與水墨原型的手寫樣式差距大，且增加依賴；vue-i18n — 目前只有繁體中文，代碼對照用 TS 常數即可（YAGNI）；Google Fonts CDN — 第三方請求，違反 FR-069 精神。各清單外依賴的替代方案見上表。

---

## R-16 前端架構

**決策**：

- **路由**：`/bazi` 為八字命盤頁，`/` 轉址到 `/bazi`；HTML5 history 模式。路由不帶任何出生資料參數（FR-069）。「接著看」的紫微斗數、元辰宮只是不可點的導覽位置，標「尚未開放」。
- **狀態**：Pinia store `chart`（表單狀態、最後一次成功的回應、請求狀態、錯誤）與 `viewPrefs`（選定大運與流年；第十六輪取消 8／10 切換，見 R-25）。不使用任何持久化外掛；不寫 localStorage、sessionStorage、IndexedDB、cookie。
- **API 用戶端**：原生 `fetch`；每次送出建立新的 `AbortController` 並遞增序號，只接受序號等於最新者的回應，較早的回應丟棄（FR-063、Edge Cases）。請求期間舊命盤標「依舊設定」。不在前端記錄 log；錯誤只顯示錯誤碼對應文案，不回顯輸入（FR-066）。
- **代碼對照**：`frontend/src/labels/` 以 `Record<代碼型別, string>` 寫繁體中文名稱與說明，型別由 openapi 產生，缺漏代碼時型別檢查失敗。錯誤碼對照涵蓋 17 碼；`API_*` 與未知代碼顯示通用說明。
- **元件**（對應 FR-058）：`BirthForm`、`AdvancedSettings`、`ChartView`、`BirthSummary`、`PillarsTable`、`DayMasterRoots`、`TenGodCounts`、`FiveElementDistribution`、`RelationsList`、`ShenshaList`、`GejuPanel`（含 `CongEvaluation`、`HuaqiEvaluation`）、`DayunTimeline`、`LiunianViewer`、`PartialNotice`、`CandidateCharts`、`BoundaryNotices`、`YearBoundaryNote`、`VersionSummary`、`CulturalNotice`、`ErrorPanel`、`NextModulesNav`。元件只排版與對照代碼，不計算盤面（FR-055）；唯一的「計算」是顯示範圍選擇（前 8 或 10 步、選定年份）。
- **表單**：時區為可搜尋的下拉選單，以繁體中文顯示「城市（國家或地區）」，可用中文或 IANA 名稱搜尋，送出的值仍是 IANA 名稱，不預選（FR-056；2026-12-23 負責人要求改為中文顯示）；出生地選單於第十六輪納入，見 R-26。農曆可指定閏月。性別欄旁固定說明「只用來決定大運順逆」。
- **安全標頭**：靜態站 CSP `default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'`，加 `Referrer-Policy: no-referrer`。建置產物不含 inline script。

**理由**：FR-055–FR-069；history 模式不需要片段即可導覽；序號＋Abort 是最簡單的「只採最後一次」做法。

**替代方案**：hash 路由 — 片段也屬 FR-069 禁止的位置，雖然不放資料，但 history 模式更乾淨；以 Pinia 外掛持久化 — FR-069 禁止。

---

## R-17 部署拓撲與容器（OD-04）

**決策**：

- 正式拓撲：TLS 邊緣反向代理同時服務靜態前端（`/`）並把 `/api/` 轉給後端，使頁面與端點同源（scheme、host、port 皆同）；後端對帶 `Origin` 的請求仍以允許清單檢查（`backend/src/hbof/shared/http/origin_guard.py:3–8`），所以同源也要在 `HBOF_CORS_ALLOWED_ORIGINS` 明列頁面來源（FR-054 不用萬用字元）。部署本身不在 002 範圍，不部署正式環境。
- 新增 `frontend/Dockerfile`：多階段建置（Node 建置階段 → `nginxinc/nginx-unprivileged` 執行階段，只放靜態檔與 R-16 的安全標頭），非 root。
- **映像鎖定**　2026-12-19 由 Docker Hub registry 核對多架構索引，兩者均含 linux/amd64、linux/arm64。Dockerfile 的兩個 FROM 採以下完整參照，變更須經 PR 及 Trivy 掃描，執行階段另驗證非 root。2026-12-23 負責人核准：digest 不變，建置時另升級 nginx（官方套件庫）與系統套件，以通過 Trivy；nginx 低於 1.30.7 時建置失敗。因此套件版本隨建置日期改變，digest 只固定基底。
  - `node:24.18.1-bookworm-slim@sha256:235600a8101ab264e117b1768e925532262668dc9b581ef1dd7d96ced463b8e7`
  - `nginxinc/nginx-unprivileged:1.30.6-alpine@sha256:f5116ed4606f3eb015dd4a8e28cb9b351476dc0ad4bc6e9f93b19cec130cdf03`
- **代理後 IP**　面向外網的 TLS 代理覆寫用戶傳入的 X-Forwarded-For、X-Forwarded-Proto，以實際連線來源與協定設定，後續可信代理才可追加。後端僅在直接連線端位於 `HBOF_TRUSTED_PROXIES` 明列的 IP／CIDR 時採信。沿用 001 `TrustedProxyMiddleware` 從右向左跳過可信代理，取第一個不受信任 IP，全可信時取最左端，無效時退回回報它的可信節點。未信任時忽略標頭。限流只讀解析後的 ASGI client，以 IPv4 位址或 IPv6 /64 搭配前綴分桶，不記錄原始 IP。
- **擴充既有的根目錄 `compose.yaml`，不是新增**：該檔已在版控內（001 T162），現有 service `calendar` 建置 `./backend`，並設有僅綁 loopback、`read_only`、`cap_drop: ALL`、`no-new-privileges` 等限制。002 在同一檔加入前端 service（開發與 E2E 用，比照同樣的限制），既有 service 的名稱與安全設定不動；前端 service 設 `read_only: true` 並掛 `tmpfs: [/tmp]`。`nginxinc/nginx-unprivileged` 映像已把 pid 與各 `*_temp_path` 放在 `/tmp`，所以 `frontend/nginx.conf` 只提供 server 區段（放 `/etc/nginx/conf.d/default.conf`），不覆蓋映像的主 `nginx.conf`；若需覆蓋主設定，pid 與所有 temp path `MUST` 指向 `/tmp`（SPEC-008，裁決 2026-12-19）；`HBOF_CORS_ALLOWED_ORIGINS` 依前端 service 對外的來源明列。`compose.yaml` 只供開發與 E2E，不是正式部署設定。
- 開發：Vite dev server 以 proxy 把 `/api` 轉到本機 uvicorn，維持同源。

**理由**：憲法「以 Docker 確保環境可重現」與主分支／發版關卡的容器映像安全掃描（Trivy 是本案選型）；浮動標籤會讓同一份 Dockerfile 在不同時間建出不同映像，固定 digest 才可重現。同源讓 CORS 只是額外防線。

**替代方案**：由 FastAPI 直接服務靜態檔 — 前後端耦合、違反前後端分離；不提供前端映像 — 發版關卡的容器掃描無對象；只固定版本標籤不固定 digest — 標籤可被重新指向，重現性不足；另立一份前端專用 compose 檔 — E2E 需要前後端一起啟動，兩份檔案的設定容易分歧。

---

## R-18 前端測試策略

**決策**：

- **元件測試**（Vitest＋Vue Test Utils＋jsdom）：以固定合成回應驅動（SC-015）。回應 fixture 由 `backend/scripts/export_bazi_ui_fixtures.py` 以合成輸入（§18.1、時辰不詳、立春候選、擴充神煞、年界差異、同分所從等）呼叫 `BaziService` 匯出 JSON 並提交到 `frontend/tests/fixtures/`；後端另有測試比對「目前輸出＝已提交 fixture」，漂移即失敗。錯誤回應 17 碼與無法由真實輸入觸發的組合（如 `CAL_RATE_LIMITED`）手寫，並以 openapi schema 驗證格式。
- **需求對照表**：`frontend/tests/requirements-map.ts` 列出 SC-015 的每個區塊與互動對應的測試檔，元件測試檢查對照表完整（SC-015「覆蓋率 100%（以需求對照表核對）」）。
- **E2E**（Playwright）：Chromium，對真實後端（uvicorn＋DE440s）與 `vite preview`。涵蓋 SC-016 全部流程、SC-018 的 360 px 與 1280 px、SC-019 隱私金絲雀（檢查網址、四種儲存、所有網路請求的 URL 與本文、主控台）、SC-020／021 畫面內容掃描。
- **無障礙**：@axe-core/playwright 掃描 SC-017 的六種狀態，嚴重與重大違規為 0；鍵盤全流程以 Playwright 只用鍵盤操作；螢幕閱讀器（Windows NVDA）人工檢查記錄於驗收報告，不偽造結果。

**理由**：以後端真實輸出產生 fixture，避免手寫回應與契約漂移；E2E 用真實後端才能驗證 SC-016 的整組重算與錯誤碼。

**替代方案**：MSW 模擬 API — 新依賴，且與真實契約脫鉤；全部手寫 fixture — 單張命盤回應數百 KB，易錯。

---

## R-19 效能

**決策**：目標 SC-011（單筆含 10 步大運與完整流年 p95 < 1 秒，冷、熱快取各 1,000 筆）。成本估計：曆法層冷年份求根為主要成本（001 已量測 p95 < 1 秒）；八字層為查表與整數運算，單張命盤（約 110 筆流年、每筆約 20 次查表）預估數毫秒；窗口逐分鐘交運計算至多 2,880 筆 × 12 個界限的 naive datetime 加法，預估 < 50 ms。不加快取層。`tests/perf/` 新增八字端點量測，沿用 001 `perf` marker 與 CI job。

**理由**：沿用 001 量測方法；先量測再優化。

**替代方案**：預先快取命盤 — 違反無狀態（FR-051）與 YAGNI。

---

## R-20 CI

**決策**：

- `backend-ci.yml`：沿用 lint、type、test、perf、secrets、依賴與映像掃描；`tests/` 新增的八字測試自動納入，含 R-12 的全站合併契約比對與各模組契約斷言、R-01 的匯入邊界測試（都在 PR 關卡執行）。
- 新增 `exhaustive` job：`schedule`（每週）與 `workflow_dispatch`（手動）**兩種觸發都執行完整的 518,400 盤回歸**（R-14，OD-07），其他觸發不執行；job 以觸發條件限定，不以略過測試或縮小組合數達成。
- 新增 `frontend-ci.yml`（`paths: frontend/**`、`backend/src/**`、`backend/pyproject.toml`、`backend/uv.lock`、`specs/002-bazi-chart/contracts/**`、`.github/workflows/frontend-ci.yml`，後端程式變動也觸發前端 E2E（U-06，裁決 2026-12-19）；後端依賴變動（影響 E2E 啟動的後端）與工作流本身的修改也觸發（SPEC-007，裁決 2026-12-19）；發布標籤 `v*` 一律觸發，以符合憲法的發版關卡（裁決 2026-12-23）；每週排程只跑兩個 pnpm 專案的 `pnpm audit`（CODE-002，裁決 2026-12-23）；Node 24.18.1、pnpm 12.30.1，R-15）：主專案 `frontend/` 與工具專案 `frontend/tools/openapi/` 各自 `pnpm install --frozen-lockfile`（嚴格 peer 檢查）→ ESLint、Prettier `--check`、`vue-tsc --noEmit` → 以工具專案重新產生 openapi 型別並 `git diff --exit-code` → Vitest → `vite build` → Playwright E2E（含 axe；需後端與星曆快取，沿用 backend-ci 的星曆 cache 步驟）→ 兩個專案各自 `pnpm audit`（主專案 `--prod --audit-level high`；工具專案只有開發期依賴，稽核全部依賴）→ Trivy 掃描前端映像。
- `codeql.yml` 加入 `javascript-typescript` 語言。
- PR 合併關卡：上列全部（憲法要求前端建置與元件測試；E2E 也在 PR 執行，比憲法要求的發版關卡更早攔截）。

**理由**：憲法「開發流程與品質關卡」第 4 點。

**替代方案**：E2E 只在 main 執行 — 符合憲法最低要求，但隱私與無障礙問題會晚到合併後才發現。

---

## R-21 隱私與日誌

**決策**：八字 router 與 service 不寫任何含輸入內容的日誌；存取日誌沿用 001 白名單（方法、路由模板、狀態碼、耗時、request id）。錯誤 `details` 只用白名單欄位，未知欄位名稱以 `<unknown>` 表示；性別、經度、出生時刻與時區名稱都不進日誌或錯誤（FR-051）。`tests/integration/test_log_redaction.py` 擴充八字端點的金絲雀測試（SC-009）。前端不使用分析或錯誤追蹤服務，不寫主控台（SC-019）。

**理由**：憲法 VII 核心底線；沿用 001 已驗證的機制。

**替代方案**：無。

---

## R-22 邊界旗標延伸的依賴規則（FR-005；2026-12-20 裁決）

**決策**（專案負責人 2026-12-20 核准裁決 H-1～H-11；規範本文見 data-model §2.26）：

1. **語意採計算依賴**：`bazi_affected_fields` 列出計算上依賴旗標 `affected_fields` 所列曆法欄位（直接或間接）的八字欄位。上游欄位是否改變只以 001 為準；八字層不重建反事實命盤、不比對整盤差異、不判斷下游值是否恰好相同。經由大運方向的間接依賴一律列入，不以年干陰陽是否實際翻轉為條件（H-11）。
2. **欄位驅動、不依旗標名稱**：`extension(flag) = canonical_order(prune(subsume(⋃ deps(field, ctx))))`；`ctx` 只含 001 的 `settings_applied.year_boundary` 與 `data_quality_grade`。相同欄位在相同 `ctx` 下的依賴恆相同。依賴以六個具名集合 Y、M、D、H、J、L 表達；`year_pillar_by_boundary.lichun` 與 `is_after_lichun` 同屬立春年事實，對應 L（`/liunian` 起年）（H-7）。
3. **粒度**：38 項封閉 pointer 詞彙（第十六輪加 3 項成 41 項，見 R-23；第十八輪加 5 項成 46 項，見 data-model §2.26），區塊級加日主相依子欄位與旬空子欄位；不用裸 `/pillars`、`/dayun`；`/dayun/steps`、`/liunian` 只用陣列級；祖先吸收子路徑；依 openapi 欄位順序固定排列（H-4）。
4. **DST 等級 A**（`moment.local_standard`）：D ∪ H，農曆年界時再 ∪ Y（H-1）。001 data-model §1.4 明載下游欄位皆由 `local_standard` 推得；`li-fa-he-xin.md` §8.7（1979-08 鐘錶 07:30 → 標準 06:30，辰時改卯時）。不列 J：起運依絕對時刻（FR-029），交運以 `clock_local` 為錨（FR-030）。
5. **DST 窗口**（`moment.window_start_utc`、`window_end_utc`）：J ∪ D，等級 B 時再 ∪ H，農曆年界時再 ∪ Y（H-2）。窗口界代表實際分鐘集合，FR-039 逐分鐘計算起運、交運與分段，所以有 J；窗口內日期與時辰以扣回夏令時間的標準時刻判定（001 data-model §2.3），所以與等級 A 同理有 D、H、Y；等級 C、D 時柱恆不可判定，不加 H。不依 DST 量、不由窗口起訖推算分鐘集合。
6. **可解析規則**：祖先為 null 的 pointer 不列（只有 `/pillars/<pos>/…` 與 `/dayun/…` 兩類）；本身為 null 的照列。每個具名集合都含不可能被去除的頂層 pointer，所以不會把非空清單削成空清單（H-3）。
7. **出生當地日期與出生西元年採 `clock_local`**：童限 `start_date` 與全部虛歲的出生西元年取 `MomentInstant.clock_local` 的鐘面日期（H-5）。理由：與交運錨點（FR-030、R-08）同一參考系；`start_date` 必填，但等級 C 夏令時間窗口下 `judgment_date` 可能不可判定。因此 `judgment_date` 與只供顯示的日期、時辰、農曆欄位都沒有八字依賴。
8. **未知上游欄位 fail loud**：對照表沒有的欄位拋內部例外，經既有路徑回 `API_INTERNAL_ERROR`（500），不新增錯誤碼；測試端另以字面量欄位清單檢查完整性，001 新增欄位時 CI 先失敗（H-6）。
9. **候選命盤**：兩張候選沿用同一組 001 頂層旗標，pointer 相對於各自命盤；不依子窗口重判 DST，不補造 001 未輸出的旗標（H-8）。
10. **契約不變**：本次不改 openapi 描述或列舉，規範只寫在 data-model §2.26；`schema.gen.ts` 與其 SHA-256 不變（H-9）。

**理由**：

- 憲法 I、IV：旗標延伸是給使用者看的「可能受影響」說明，以計算依賴表達可逐列追溯到 FR 與素材章節；反事實整盤 diff 會讓結果依賴當下的值（例如年干陰陽碰巧相同），同一條上游依賴在不同命盤下時有時無，不可解釋，也需要第二套排盤流程。
- 憲法 VIII：一張靜態表加兩個上下文條件，不需要規則引擎，也不需要 import 001 內部。
- 回歸核對（2026-12-20，以 001 公開介面實跑，節交接時刻取 `solar_terms.csv:1650、1652`）：2024 驚蟄只換月柱，十神加權值就有 5 項改變（比肩 2.6→2.3、偏印 2.5→1.0、七殺 2.0→1.0、正官 1.0→2.2、正印 1.0→2.0），證明月柱依賴不可漏列 `/ten_god_counts`；2024-06-18 23:30 `original_day` 只換日柱，年、月、時三柱天干十神全變，證明日柱依賴須含其他三柱的日主相依欄位。

**替代方案**：

- 反事實整盤 diff：不可解釋、成本高、依賴巧合值，否決。
- 依旗標名稱分支的固定清單（原 Gemini 實作）：同一欄位在不同旗標得到不同延伸，且漏列多項依賴，否決。
- DST 等級 A 只列兩柱或空清單：漏日主相依欄位，或違反「間接依賴也要列」，否決。DST 窗口只列 J：與等級 A 不一致；只列 D ∪ H：漏 FR-039 的時間軸依賴，否決。
- 純結構、不看命盤實例（N0）：會出現指向 null 父層的 pointer，否決。
- 只用區塊級 pointer：無法區分「干支不變但十神改變」；陣列索引 pointer：起年改變時會誤指，否決。
- 未知欄位靜默忽略或保守列整盤：前者產生誤導性空清單，後者過度延伸，否決。

---

## R-23 胎元、胎息、命宮、身宮（FR-070～FR-073；2026-12-24）

**決策**：

- **位置**：新增純函式模組 `hbof.bazi.domain.auxiliary`，在 `_build_chart` 內、大運之後呼叫。輸入只有：可判定的四柱、立春界定的年柱、該張命盤的真實分鐘、`jie_interval_at`、資料品質等級與 001 的敏感區間分鐘數。輸出為 `BaziChart.auxiliary_pillars`（data-model §2.30）。
- **定宮月支 Q**：以該張命盤第一個真實分鐘查 001 `jie_interval_at`，取 `month_branch` 與 `zhongqi.instant_utc`。同一張命盤的分鐘都在同一個節區間內（跨節時 001 已分成兩張候選），所以查一次即可。出生絕對時刻 ≥ 中氣交接時刻為已過。
- **年干**：取 `lichun_year_pillar`（既有參數，流年起年也用它），不取採用年柱，所以不隨年界設定改變。
- **時支**：取命盤實際採用的時柱，真太陽時與晚子時設定自動反映。
- **命宮與身宮合為一個可判定單位** `palaces`：三者的輸入完全相同，必定同時可判定或同時不可判定，只列一筆 `/auxiliary_pillars/palaces`。
- **等級 B 時段內有中氣**：`palaces` 為 null、原因 `ZHONGQI_WITHIN_WINDOW`，`palace_candidates` 並列前後兩種。當地鐘錶時刻沿用候選命盤既有的 `_clock_local` 取法，不另寫時區換算。
- **等級 A 接近中氣**：不新增 001 旗標，提示放在 `palaces.basis.is_near_zhongqi`；敏感區間取 `calendar.rule.sensitivity_window_minutes`（目前 30，含等號），不另立常數。
- **旗標延伸**（R-22）：新增 3 個 pointer，附加在詞彙最後（39～41），原編號不動。M 加 `tai_yuan`，D 加 `tai_xi`，H 與 L 加 `palaces`。**J 與 M 不加 `palaces`**：節交接前必已過上一個中氣，Q＝前一月支＋1；交接後未到下一個中氣，Q＝新的月支，兩者恆相等。這是恆等式，不是數值碰巧相同，不違反 R-22 第 1 點；若列入，頁面會錯誤地說接近節交接時命宮可能不同。立春例外由 L 涵蓋（年干改變）。恆等的是三組干支；`basis` 內的中氣與距離會改變，屬證據。
- **具名設定**（憲法 III）：命宮換月與胎元算法有流派分歧，本輪不開放切換，比照小運與伏吟範圍加兩項固定設定 `palace_month_change = zhongqi`、`tai_yuan_method = month_pillar`，記入 `settings_applied` 與版本摘要。身宮今、古法都輸出，不需要設定。
- **版本**：`BAZI_RULE_VERSION` 1.0.0 → 1.1.0（只增加輸出，既有結果不變），`BAZI_MATERIAL_VERSION` → 2.5.0。版本摘要代碼隨之改變。`CALENDAR_RULE_VERSION` 與 001 程式都不動。

**理由**：001 已提供全部所需資料（節區間含中氣、立春年柱、真實分鐘），不需擴充 001 介面，也不在八字層重算曆法（憲法 VIII）。

**替代方案**：

- 在 001 增加「接近中氣」旗標：中氣對曆法層的任何輸出都沒有影響，且會動到已合併的契約，否決。
- 等級 B 拆成兩張候選命盤：四柱與大運完全相同，只有命宮、身宮不同，整張重複會讓頁面更複雜，否決。
- 命宮、身宮各列一筆 pointer：內容必定相同，只增加畫面重複文字，否決。

**驗證來源**：

| 項目 | 來源 | 限制 |
|---|---|---|
| 胎元、胎息、命宮、身宮今法 | `lunar_python==1.5.0`，≥200 組未過中氣的合成輸入，寫成 `bazi_auxiliary_shouxing.csv` | 該套件以節換月，已過中氣的輸入不能比對 |
| 公式本身 | 測試端另寫手推法（逐宮數），720 組全比對；手推法不得使用餘數公式，也不得 import `hbof` | — |
| 中氣邊界 | `solar_terms.csv` 取樣年的 12 種中氣；1996 年穀雨不在取樣年，由同一來源工具另產生一列 | 身宮古法與已過中氣沒有開源實作可比對，只靠素材案例與手推法（SC-022，須寫入驗收報告） |

## R-24 既有欄位不變的回歸基準（SC-023；2026-12-24）

**決策**：

- 實作任何第十六輪程式之前，先用 `main` 的 `c364dec` 版程式對 SC-003 的 520 組輸入與 14 份頁面 fixture 的輸入各跑一次，存成 `backend/tests/integration/baselines/bazi_round15_baseline.json`。每組記錄識別碼、請求本文與正規化 JSON 的 SHA-256，檔頭記錄 commit。
- 產生腳本在 `backend/src/` 與 `c364dec` 內容不同，或基準檔已存在時拒絕執行。測試以基準檔本身為輸入來源，斷言恰為 534 組且 commit 為 `c364dec`。
- 比對時先移除：`meta.bazi_rule_version`、`meta.material_version`、`meta.bazi_version_summary_code`、`meta.settings_applied` 的兩項新固定設定、新欄位 `auxiliary_pillars` 與 `true_solar_time_comparison`，以及 `undetermined_fields`、`bazi_affected_fields` 中以 `/auxiliary_pillars` 開頭的項目。其餘內容與次序必須逐位元組相同。
- `is_partial` 依定義是「`undetermined_fields` 有任何項目」。移除新項目後重新判斷，再與舊值比對；只有「新項目是唯一的不可判定項目」時，新舊值才可能不同。
- 基準是系統自身輸出，只作回歸，不當作正確性的依據（憲法 V；比照 R-14）。
- 第十九輪改變神煞預設並增加欄位，比對方式依 R-41 補充；基準檔仍不重產。
- 第二十輪改變藏而不透的值，比對方式依 R-42 補充；基準檔仍不重產。
- 第二十二輪改變血刃的預設，比對方式依 R-46 補充；基準檔仍不重產。
- 第二十四輪新增災煞，比對前從擴充集的結果移除，依 R-48；基準檔仍不重產。

**理由**：FR-072、SC-023 要求既有欄位不變，但 FR-005、FR-073 又要求旗標延伸與不可判定清單列出新欄位。兩份清單只會多出新欄位的項目，既有項目不變；spec 第十六輪補充已寫明。

## R-25 命盤頁的新排版（FR-058、FR-062、FR-074；2026-12-24）

> 第二十五輪（R-49）起，大運與流年不再是四柱表的兩欄，改放在四柱表下方；什麼時候顯示哪一步、哪一年，以及沒有單一干支時的寫法，仍依本節。

**決策**：

- **四柱表**：`PillarsTable` 增加兩個選用欄「當步大運」「流年」，資料取自後端 `DayunStep` 與 `LiunianEntry`（干支、天干十神、藏干與十神）。長生、納音、空亡、神煞後端沒有提供，儲存格顯示「—」，`MUST NOT` 由前端推算。
- **預設選擇**（只選顯示範圍，FR-062 的 `MAY`）：以裝置日期的西元年找流年；該年只有一段時取其所屬大運，有多段時取包含裝置當地日期的那一段。該段屬童限時選「童限」；歸屬未定時選「全部」，不代選大運。該年不在流年範圍時，選「全部」與第一年。
- **大運 10 步**直接列出，不提供步數切換；另有「全部」與「童限」兩個選項，所以流年範圍內任一年都選得到（FR-062）。
  - 選一步或童限時，流年清單只列任一分段（含歸屬未定的兩種可能）屬於它的年份；換運年因此同時出現在前後兩步。第 10 步結束的那一年列在第 10 步。「全部」列出所有年份。
  - 目前選定的流年仍在清單內時不變，否則改選清單第一年。
  - 四柱表的大運欄：選一步時顯示該步；選「童限」顯示「童限」；選「全部」時顯示選定流年的所屬大運，該年有多段時顯示「此年換運」，歸屬未定時顯示「歸屬未定」。
- **候選命盤**：兩張只共用選定的流年，大運各選各的。兩張起運可能差近 10 年，同一年在一張是第 3 步、在另一張可能是第 4 步，共用步次會誤導。
  - 預設流年只決定一次，每張再依自己的分段決定預設大運。
  - 在一張選大運而改變流年時，另一張跟著換年；該年不在另一張目前的清單時，那張的大運選擇改為「全部」。該年超出另一張的流年範圍時，那張顯示「這張命盤沒有這一年」。
  - 因此大運欄與流年欄永遠屬於同一年，不會出現不相符的組合
- **收合**：`<details>`「進階資料」預設收合，用原生元素，鍵盤與螢幕閱讀器不需額外處理。內含通根、十神透藏狀態、從格與化氣判定、神煞依據、採用設定、版本摘要。收合狀態不保存。
- **哪些旗標不得收合**由後端資料決定：`bazi_affected_fields` 非空的旗標顯示在命盤上方，空清單的放進階資料。`TRUE_SOLAR_TIME_SENSITIVE` 會改變任何一柱時由真太陽時對照區塊呈現（含受影響欄位）；清單為空時放進階資料，並使用專屬文字，不用「會改變結果」的一般標籤。限制說明除 `HISTORICAL_TZ_DATA_BASIS` 外都直接顯示。
- **「沒有出現」**：加權值與出現次數皆為 0 的十神顯示此文字。

**理由**：後端已判定哪些旗標會影響八字欄位，前端不必另寫一份名單。

## R-26 簡化表單與出生地清單（FR-056、FR-057、FR-073；2026-12-24）

**決策**：

- 新元件 `PlacePicker`，資料放在 `frontend/src/data/places.ts`：22 縣市的名稱、別名、`Asia/Taipei`、代表經度（小數 2 位）。別名含合併前的台北縣、桃園縣、台中縣、台南縣、高雄縣；比對前把「臺」換成「台」。
- **代表經度**取各縣市政府所在地，來源為 GeoNames（CC BY 4.0），以另一個獨立來源核對，相差超過 0.05° 時查明再定。來源、查詢日期、授權寫在資料檔與 `THIRD_PARTY_NOTICES.md`；應用程式執行時不連外部服務。
- 縣市內東西向差異多在 0.5° 以內，約 2 分鐘；接近時辰交界時由既有的 30 分鐘敏感區間提示，並說明經度是縣市代表值，可在專業設定修改。
- 請求內容只含時區與經度，不含地名（FR-001、FR-069）。
- **民國年**：國曆、年份 1～189 時提示對應西元年（＋1911，即 1912～2100），按一次才改填。這是記年換算，不是曆法計算，不違反 FR-057。
- **重複當地時刻**的選擇只在後端回 `CAL_AMBIGUOUS_LOCAL_TIME` 後出現；改動日期、時間或出生地後清除。
- **不新增依賴**，沿用時區選單的 combobox 作法。

## R-27 真太陽時對照（FR-073，US9 #3；2026-12-24）

**決策**：

- 回應增加 `true_solar_time_comparison`。只在 001 回傳 `TRUE_SOLAR_TIME_SENSITIVE` 時，`BaziService` 以同一輸入、只把 `true_solar_time` 反轉，再呼叫一次 001 `resolve_birth_moment`，取兩次結果的 `shichen`。
- 兩側都是 001 的 `ShichenResult`，八字層不計算經度差或均時差。
- 哪幾柱會不同，取自該旗標 `bazi_affected_fields` 中的 `/pillars/{year,day,hour}`，頁面不比較、不推論。清單為空時（預設設定下早子時與前一日晚子時的四柱相同）不顯示對照區塊。
- `calendar.moment.is_dst` 為真時，未校正的一側稱「扣掉夏令時間後的時間」。
- **設定只有一份**：表單的曆法與八字設定移到 `chart` store 的 `formSettings`，`BirthForm`、`AdvancedSettings` 與對照按鈕都讀寫它。只有 store 的 `applySettings` 會送出設定變更；表單原有「監看設定就重送」的 watcher 移除，避免按一次送兩次。尚未送出過表單時只更新狀態，不發請求。第十七輪起有一個例外：選「換成太陽時間」時，沒有有效經度就先等經度填好再一起送出；表單的出生資料與上次送出的不同則不送出（contracts/ui-easy-input.md §6.1）。按鈕只改 `true_solar_time`，再由 `applySettings` 以整組設定呼叫一次 `switchSettings`，所以其他設定不會遺失，表單也同步。

**理由**：001 的旗標只說「會不同」，沒有另一種設定的時辰；前端不得自行計算（FR-055）。只在有旗標時多算一次，其他請求不受影響。

**替代方案**：擴充 001 旗標內容 — 改動已合併的契約，否決；前端送兩次請求再比較 — 多一次排盤與限流用量，且要在畫面藏一張命盤，否決。

## R-28 第十六輪的實作與合併順序

契約檔先更新，所以在實作完成前，契約測試與型別漂移檢查會失敗。這是預期的 Red；本分支在 SC-022～SC-024 全部通過前不合併到 `main`。

## R-29 生日與時間的輸入（FR-076；2026-12-25）

**決策**：各用一個文字欄加即時的讀取結果，解析寫成純函式 `birthDate.ts`、`birthTime.ts`，規則見 contracts/ui-easy-input.md §2、§3。

**理由**：
- 三格日期要切換欄位，瀏覽器的時間元件不能連著打數字，各瀏覽器外觀也不同。
- 台灣的表單與證件常寫 7 碼民國日期，連著打最快。顯示讀到的結果，比限制輸入格式更容易發現錯誤。
- 民國年由「提示後按一下」改為直接換算：讀取結果一定顯示，並註明民國年，使用者不會在不知情下被更改（取代 R-26 的民國年決策）。

**替代方案**：三格自動跳欄 — 修改時容易跳走，螢幕閱讀器體驗差，否決；日期選擇器 — 選幾十年前的日期要點很多下，否決；時間只收 24 小時制 — 不習慣的人容易填錯，否決。

**修訂（2026-12-25，專案負責人要求）**：出生時間改為一個時辰選單，選填的幾點幾分收在對照選項（合約 §3；第二十輪移到出生時間組，見 R-43），文字解析全部移除。生日的決策不變。試過「幾點」「幾分」兩個選單，負責人認為太複雜，否決。

代價：只有時辰時，後端的資料品質是等級 B，不套用太陽時間、不出現太陽時間的提示，大運起訖是範圍；夏令時間期間，一個時辰可能跨兩個標準時辰，時柱會標示無法判定。要避免這些就填幾點幾分。

## R-30 國外城市與經度（FR-056、FR-073；2026-12-25）

**決策**：出生地清單合併 22 縣市與既有的時區城市對照（`labels/timezones.ts`），不新增資料來源或依賴。取消獨立的時區欄。經度移到「換成太陽時間」那一題，需要時才顯示。

**理由**：時區的代表城市就是原本時區選單的內容，合併後使用者只要找一次。經度只有換成太陽時間時才影響四柱。城市沒有代表經度，不填就不會有 `TRUE_SOLAR_TIME_SENSITIVE` 旗標，這和第十六輪直接選時區的行為相同。

**替代方案**：為每個城市補經度 — 時區的代表城市常不是實際出生地，補上會讓對照看似準確，且要另查數百筆來源，否決。

## R-31 「這題不用選」的範圍（FR-077、SC-026；2026-12-25）

**決策**：只在下列固定範圍內才說不用選，其他一律照常顯示。

- **年界**：國曆 3～12 月、農曆 2～10 月。立春約在 2 月 3～5 日，農曆正月初一最晚在 2 月 21 日，兩種年界只在兩者之間不同。
- **晚子時**：沒有換成太陽時間，且手錶時刻為 03:00～21:59，或時辰為寅到戌。001 以扣掉夏令時間後的時間判定時辰，所以不能直接用 23 點判斷。

**規格階段的量測**（2026-12-25，合成輸入，本機後端）：
- 台北 1975-07-10 00:30（夏令時間），兩種晚子時設定的日柱與時柱不同；01:30、03:30、22:30、23:30 相同。
- 1901～2099 年，每年比對國曆 2-28、3-1、12-31、2-12 與農曆 2-1、10-29、11-29、12-25、1-5，共 1,791 次：範圍內差異為 0，範圍外（2-12、農曆 12-25、1-5）有差異，證明比對有效。
- 依 001 的 `tzdb_rules` 檢查全部 598 個時區 1900～2037 年，夏令時間偏移為 −60、0、20、30、60、90、120 分鐘，負值視為標準時間、不扣除。手錶時刻 03:00 最多扣 120 分鐘為 01:00，21:59 不會往後移，都不進入 23 點（第十七輪規格審查查證；原稿的 +180 是 `zoneinfo` 的估計誤差）。

**理由**：說錯「不用選」比多問一題嚴重，所以取保守範圍。頁面只用它決定是否顯示題目，送出的內容不受影響。

**替代方案**：每次輸入都問後端 — 增加請求與限流用量，且使用者還沒送出就傳出生資料，否決；一律顯示四題 — 多數人不需要看，否決。

## R-32 有分歧的六項採多數做法（FR-079～FR-082；2026-12-25）

**決策**：專案負責人 2026-12-25 裁決「六項都照多數做法」。

**調查結果**（以程式原始碼、網站說明與實際輸出計數；一個來源可投多項）：

| 問題 | 採用 | 票數 | 其他做法 |
|---|---|---|---|
| 辰未戌丑月的旺相 | 整月土旺 | 24／28 | 直接歸入春夏秋冬、不另算土旺 2；只有未月 1；木土同時旺 1；各季最後 18 日 0 |
| 小運虛歲 1 | 時柱的下一組 | 18／19 | 不論時辰，男丙寅女壬申 1 |
| 司令日數（以辰月分辨） | 徐樂吾表 9／3／18 | 16／18 | 《三命通會》7／5／18 2 |
| 司令日數（以巳月分辨） | 5／9／16 | 11／18 | 7／7／16 5、7／5／18 2 |
| 司令計日 | 實際經過時間 | 12／16 | 日曆日 3、按月長縮放 1 |
| 滿 30 日後 | 仍是最後一干 | 14／16 | 顯示未知 1、按月長縮放 1 |
| 生肖換年 | 立春 | 13／16 | 正月初一 3 |

**限制**，引用時須一併寫明：
- 多數是 GitHub 上的簡體中文專案，不少在 2026 年建立，可能互相抄寫或由 AI 協助產生，所以票數不等於獨立來源數。
- 沒有依使用人數加權。台灣、香港網站很少；沒有查現代印刷書與手機程式。
- 開放原始碼 6tail 用日曆日計司令。
- 生肖只計八字程式。一般民間仍多以正月初一換，因此畫面要寫明以立春換年。

**理由**：使用者的目的是和其他網站對照。古書本來就不一致，多數做法最少造成落差。

**替代方案**：每項都給切換 — 表單才剛簡化，否決；兩種並列 — 負責人已要求單純，否決。

## R-33 旺相休囚死與自坐（FR-080；2026-12-25）

**決策**：月支查素材 §2.3 的五列表；自坐用既有的十二長生查表，把日主換成本柱天干。

**依據**：
- 整月土旺：素材 §2.3 表後文字與 §12.1（月支本氣五行）。
- 其他說法：《三命通會》卷二引醉醒子「土旺四季各有十八日」；同卷〈論五行旺相休囚死〉「六月土旺土生金則金相」；《五行大義》卷二「六月則土王。金相。火休。木囚。水死。」
- 自坐：欄名是現代排盤軟體的慣例，沒有找到古籍以此為欄名。算法只有土的長生一項分歧，已有設定。

**查出的素材問題**：§2.3 定義句的「生旺者相，旺生者休」與同節表格相反。程式沒有用到這句；列入素材草稿第 2 項。

**手算核對**：1988-04-25 06:00。辰月土旺、金相、火休、木囚、水死。戊辰、丙辰為冠帶，庚戌為衰，己卯為病；日柱的自坐必等於日柱的長生。

**替代方案**：各季最後 18 日土旺 — 多一條時間界線，調查中沒有程式採用，否決。

## R-34 司令（FR-081；2026-12-25）

**決策**：
- 起點用 001 的 `jie_interval.start_jie.instant_utc`（與起運同一分鐘值），以整數秒比較：經過秒數 ≥ 累計日數 × 86,400 即進入下一段。不用浮點數。
- 滿 30 日後留在最後一段。1988 年清明到立夏是 30.72 日，會用到。
- 可能時段最長一天多，最短的一段是 3 日，所以最多跨一條界線，結果為一或兩段。
- 申月第一段是兩個天干一段，直接輸出 `[戊, 己]`、10 日。

**依據**：徐樂吾《子平真詮評註》「清明後乙木九日，癸水三日，戊土十八日」，十二月都與素材 §14.2 相同。他自註「此表人元司令日數，雖未可執著」。《三命通會》卷二另有一表，並反對逐日切分：「豈可以三五七日為限哉」。

**手算核對**：清明 1988-04-04 21:39（UTC+8）到 04-25 06:00 為 20 日 8 小時 21 分，落在戊的 12～30 日。

**替代方案**：日曆日 — 同一天出生的人結果相同，但與素材「含小數」不符，否決；畫比例圖 — 一張三列小表就夠，否決。

## R-35 小運（FR-082；2026-12-25）

**決策**：干支序號 ＝（時柱 ± 虛歲）mod 60，方向同大運。

**範圍**：取流年清單中虛歲 ≥ 1、且任一分段可能屬於童限的年份。這樣不必另訂規則，就能處理：
- 交運時刻只知範圍：列到最晚可能的那一年。
- 立春前出生：流年清單第一筆虛歲是 0（實測 1988-01-10 為 1987 年），不列。
- 恰在元旦交運：該年不屬童限，不列。

**依據**：《三命通會》卷二引醉醒子「甲子時生堕地即行乙丑二嵗丙寅一位」。同書另主張「男起丙寅順行女起壬申逆行」。

**放在哪裡**：命盤頂層的獨立清單。不放進童限列，因為童限列不依賴時柱；合在一起會讓時辰不詳時整列的旗標與不可判定規則都要改。

**手算核對**：己卯時、順行為庚辰、辛巳、壬午、癸未；逆行為戊寅、丁丑……

## R-36 生肖與星座（FR-079；2026-12-25）

**決策**：
- 生肖讀 001 的 `year_pillar_by_boundary.lichun`，不讀採用年柱，所以切換年界時不變。
- 星座讀節區間內的中氣：中氣黃經 ÷ 30 為中氣後的星座，之前是前一座。十二個星座交界就是十二個中氣，不需要新的天文計算。

**依據**：曆法素材 §4.1（西洋占星用回歸黃道）、§8.3（各系統標明自己的年界）。

**獨立核對**（JPL Horizons，地心視黃經，UT）：穀雨 1988-04-19 20:44 為 29.99946°，20:45 為 30.00014°；清明 04-04 13:39 為 14.99995°，13:40 為 15.00063°；出生時刻 34.9267°，金牛座。

**替代方案**：固定日期表 — 交界日可能錯一天，否決。

## R-37 摘要卡與收合（FR-078、FR-083、FR-074；2026-12-25）

**決策**：
- 摘要卡五項，值都已在回應中。目前大運與今年流年沿用 R-25 的裝置時刻規則。
- 收合用原生 `<details>`；「全部展開」只切換 `open`。展開的區塊記在既有的 `viewPrefs`，因為命盤元件每次重排都會重建；送出表單時由既有的 `reset()` 清空。四柱表的其餘各列用一個按鈕切換，因為表格列不能放進 `<details>`。
- 十個流年由既有流年清單挑選，後端不新增欄位。每列只有年份、干支、十神、虛歲；與命盤的關係在點選後的明細裡，沿用既有元件。

**理由**：使用者先看懂五件事，其餘自己點開。沿用既有元件，改動最小。

**代價**：許多既有元件與端對端測試要先展開才能檢查。只加展開步驟，斷言不得放寬。

## R-38 第十八輪的來源

讀自網頁電子錄文，沒有核對紙本；維基文庫四庫本常混用「巳、已、己」。

- [《三命通會》四庫本卷二](https://zh.wikisource.org/wiki/三命通會_(四庫全書本)/卷02)、[《五行大義》卷二](https://zh.wikisource.org/wiki/五行大義/2)
- [《子平真詮評註》網路全文](https://www.ncc.com.tw/fate/paleo/bg/bg_03.htm)（亥、丑兩月節名有錯漏字）
- [JPL Horizons](https://ssd.jpl.nasa.gov/horizons/)
- [lunar-javascript](https://github.com/6tail/lunar-javascript/blob/master/lunar.js)（`buildXiaoYun` 用 `index + 1`）
- 沒有讀到：《子平真詮評註》與《三命通會》紙本、《淵海子平》司令歌訣原書、GB/T 33661-2017 原文。

## R-39 柱空亡（FR-085、FR-086；2026-12-25）

**決策**：

- 放在 `PillarDetail`，由建立柱明細的同一處計算，沿用既有的旬空表，不新增查表。自坐沿用第十八輪的 `own_growth_stage`（R-33），不另立欄位或證據代碼。
- 只給旬首與兩個地支，不給「落空的柱」。以各柱旬空判定落空是另一套口徑，本輪沒有要求。旬首就是 FR-044 要求的證據，不另立代碼。
- 只依本柱干支，所以不進不可判定清單，也不進旗標延伸的 46 項詞彙；柱本身的 pointer 已涵蓋（data-model §2.26.2）。
- 大運與流年不輸出，頁面顯示「—」（第二十五輪起不列，R-49）。

**獨立驗證**：`bazi_cases_shouxing.csv` 的 520 組涵蓋全部 60 種日柱（2026-12-25 清點），每組都有獨立來源給的日柱旬空，它就是該干支的柱空亡，所以可直接得到 60 甲子的獨立對照，不必重產 fixture 或增加依賴。

**替代方案**：由前端以天干地支查表 — 違反前端不計算（FR-055），否決；把柱空亡放進 `VoidResult` — 讀者要自己對柱位，且會讓「日旬、年旬」的判定看起來多出兩組，否決。

## R-40 新增十項神煞（FR-087；2026-12-25）

**決策**：查法採素材 2.7.0 §11.4。下表的「查證」是逐項與來源比對的結果，採用值都有來源支持；右欄是沒有採用的寫法，其中紅艷煞的戊、壬兩干在兩部古籍不同。

| 神煞 | 依據 | 查證 | 沒有採用的寫法 |
|---|---|---|---|
| 福星貴人 | 《神峰通考》「福星貴人」歌訣 | 相符；歌訣的乙、癸只有丑，卯見於通行表 | 《三命通會》卷五的遁食神整柱法：「甲人見丙寅丙子乙人見丁亥丁丑」；同條說歌訣「是以年論」。部分實作只用日干 |
| 德秀貴人 | 《三命通會》卷三「論德秀」 | 相符；原文把德干與秀干分列，表中取聯集（己在申子辰月兩邊都有，庚在巳酉丑月兩邊都有） | 德與秀都要出現；秀干要成對。原文沒有寫成立條件 |
| 飛刃 | 《三命通會》卷三「論羊刃」：「祿前一辰為羊刃對衝為飛刃」 | 相符；三種羊刃取法各取六沖支 | 部分實作把兩種羊刃口徑混用（例如乙配申、其他干用祿前一位），不沿用 |
| 太極貴人 | 《三命通會》卷三「論太極貴」 | 相符 | 同條散文說戊己「喜生乎申」，若照散文另含申；部分實作只用日干 |
| 六甲空亡 | 《神峰通考》「六甲空亡」 | 六旬與素材 §11.3 相同 | 年柱旬空也列；本輪不採 |
| 紅艷煞 | 《神峰通考》「紅艷殺」：「甲乙午申庚見戌」「戊己怕辰壬怕子」 | 與《神峰通考》相符；**與《三命通會》卷三有兩干不同** | 卷三「桃花紅艶煞」：「甲乙逢午丙寅丁未戊子己辰庚戌辛酉壬巳癸申為紅艶煞」，戊作子、壬作巳，其餘八干相同（plan OD-26）。《神峰通考》那句也可讀成甲午、乙申，部分實作採乙申；也有實作加查年干 |
| 天官貴人 | 《三命通會》卷五「天官貴人」：甲得辛未、乙得庚辰、丙得癸巳 | 前三干相符；**丁以後沒有找到古籍列表** | 庚取丑（見於部分網站）。照卷五遁法自行推算，丁得寅、戊得卯、己得戌、壬得酉，與通行表不同；庚、辛、癸相同；這是推算，不是古籍原文 |
| 八專日 | 《三命通會》卷三「淫慾妨害煞」所列八日 | 相符 | 卷六「八專祿旺」只有四日，是另一條；原文也論時柱 |
| 勾絞煞 | 《三命通會》卷三「論勾絞」 | 相符；原文例：甲子陽命，卯為勾、酉為絞 | 依性別分名；前五辰一類的實作；方向相反的說法 |
| 六厄 | 《三命通會》卷三「論六厄」 | 相符 | 部分實作只用日支 |

**來源**（2026-12-25 查閱；引文取自網頁文字，**未比對影印本**）：

- 《三命通會》四庫本：<https://zh.wikisource.org/zh-hant/三命通會_(四庫全書本)/卷03>、同書 `/卷05`、`/卷06`。
- 《神峰通考》：<https://zh.wikisource.org/wiki/神峰通考>。
- 開源實作，只用來了解分歧，沒有複製程式或資料：<https://github.com/LukeLogix/destiny-core>、<https://github.com/chxb/shensha>、<https://github.com/donma/bazi-js>、<https://github.com/juvechina/bazi-shensha-mcp>、<https://github.com/china-testing/bazi>。
- 庚取丑的網頁：<https://www.163.com/dy/article/HGO20SR505487H94.html>、<https://blog.sina.com.cn/s/blog_6090e8000102zih7.html>。

**查證時的更正**：查證報告原稱《三命通會》卷一至卷七沒有紅艷煞，是因為只搜尋「艷」；四庫本寫作「艶」。改用異體字重查後找到卷三的條文，其餘九項沒有因此出現新的條文。

**讀法**：

- **勾絞煞不分名**：古籍「陽男陰女命前三辰為勾」等語只決定名稱。FR-048 規定性別只影響大運方向，所以不輸出名稱之分。要分名必須先修 FR-048。
- **六甲空亡**：由 `VoidResult.day_xun.hit_positions` 轉成命中。`build_shensha` 內部呼叫既有的 `build_void`，簽章不變，既有直接呼叫它的測試不必改；旬空規則仍只有一份。
- **年干與日干並取**：福星、太極、天官貴人固定兩者都查。沿用三合系的合併規則，用獨立的來源組，不受 `sanhe_shensha_basis` 影響：那個設定只談三合系，擴大解釋會改變既有設定的意思。
- **德秀不標「日上見」**：該標記專指天德、月德（FR-019）。

**替代方案**：每項分歧各給一個設定 — 會讓流派細項大增，本輪沒有要求，否決（憲法 VIII）。日後要加時各自升版。

## R-41 神煞預設改為擴充集（FR-040；2026-12-25）

**決策**：

- `shensha_set` 預設 `core` → `extended`；`tongzi_sha` 仍預設 `off`。前端兩處預設值同步。`BAZI_RULE_VERSION` 1.2.0 → 1.3.0，`BAZI_MATERIAL_VERSION` 2.6.0 → 2.7.0（FR-042：改變預設必須升版）。
- 選核心集時，結果與 1.2.0 相同（版本欄位與每柱新增欄位除外）。
- **第十五輪回歸基準（R-24）**：534 組中 533 組沒有指定 `shensha_set`，另一組明確指定擴充集與童子煞。測試改為：
  - 沒有指定者，送出時明確帶 `shensha_set = core`；採用設定因此與基準相同。
  - 比對前除第十六、十八輪的項目外，另移除每柱的 `pillar_void`，以及代碼屬於第十九輪十項的命中。
  - 移除的步驟加在測試與匯出腳本共用的 `normalised_response`（`backend/scripts/export_bazi_round15_baseline.py`）；腳本拒絕重產的檢查不得更動。
  - 其餘內容與次序仍須逐位元組相同。基準檔與其中的請求本文 `MUST NOT` 修改。
- 既有測試若驗證的是核心集，改為明確指定 `core`，原斷言保留；驗證預設值的測試才改預期。

**理由**：專案負責人比對其他網站時最先注意到的是少列。核心集仍可一鍵選回。

**替代方案**：重產基準 — 會失去與第十五輪比對的意義，R-24 已禁止，否決；只在前端改預設 — 後端與頁面的預設不同，直接呼叫 API 的結果會不一致，否決。

**實作期間**：契約檔先更新，契約測試與型別漂移檢查在實作完成前會失敗，屬預期的 Red（同 R-28）。

## R-42 藏而不透只看有出現的十神（FR-014；2026-12-25）

**決策**：

- `is_hidden_only` 改為「`count` 大於 0 而且沒有透干」。`roots`、`is_floating`、計數與通根的定義都不變。
- 沒有出現的十神仍會列出 `roots`：通根依素材 §7.2 只看五行。頁面不顯示它們（FR-091）。
- `BAZI_RULE_VERSION` 1.3.0 → 1.4.0，`BAZI_MATERIAL_VERSION` 2.7.0 → 2.7.1。改變既有輸出值，依 python-interface §4 第 10 點升 MINOR（FR-042）。
- **第十五輪回歸基準（R-24）**：比對分成兩步，兩步都加在測試與匯出腳本共用的程式或測試裡，基準檔與請求本文 `MUST NOT` 修改。
  1. 先檢查**原始**回應：每個十神的 `is_hidden_only` 等於「`count` 大於 0 而且 `is_transparent` 為假」。
  2. 再由 `normalised_response` 把 `count` 為 0 的項目還原成舊值（`roots` 不是空的就是真）後比對雜湊。`count` 大於 0 的項目不還原，仍須與基準相同。
  - 還原會蓋掉實際輸出，所以第 1 步不可省略，並以植入錯誤的測試確認會失敗。

**理由**：

- 通根只看五行，所以同五行的另一個十神會讓沒有出現的十神「有根」。§18.1 日主庚，食神是壬，盤中只有辰中癸水（傷官），舊值仍把食神標為藏而不透。
- 現有 28 份頁面 fixture 共 280 個十神，其中 66 個屬於這種情形。
- 頁面自第十六輪起用計數改寫成「沒有出現」（R-25），但 API 的值仍是錯的，任何直接讀取的呼叫端都會讀到錯的說法。

**替代方案**：

- 維持現況，只由頁面改寫：錯誤留在 API，否決。
- 把 `roots` 改成只列該十神自己的藏干：會改變通根與虛浮的定義（素材 §7.2），也會改變其他既有值，否決。

## R-43 幾點幾分放在出生時間組（FR-076；2026-12-25）

**決策**：

- 由對照選項的第一項移到出生時間選單之下，用預設收合的 `<details>` 一行「知道幾點幾分？（選填）」。
- 欄位、解析、送出規則、錯誤文字與清除規則全部沿用；只改位置、標題，以及提到「上面的幾點幾分」與「想和其他網站對照？」的兩句話。
- 對照選項只剩四題，名稱與內容因此一致：它談的是流派差異，不是出生資料。
- 仍不直接攤開：四組欄位是第十六輪定下的簡單表單（FR-056），多數人只知道時辰。
- 做成獨立元件 `ExactClock.vue`，由 `BirthForm` 放進 `TimeFields` 的插槽。`ComparisonOptions` 移除相關程式，`OptionsField` 不再含 `time`。

**理由**：第十七輪為了簡單而收進對照選項，但知道準確時刻的人不會想到要去「和其他網站對照」裡找。

**替代方案**：直接顯示時間欄位 — 初始畫面多一個空欄，使用者會以為必填，否決；把選單改成時刻輸入 — 不知道準確時刻的人無法填，否決。

## R-44 事件、標示與名詞說明（FR-088～FR-091；2026-12-25）

**事件的寫法**

- 大運與原局的事件一直在回應的 `dayun.steps[].events`（FR-032），頁面從未顯示。本輪只加呈現，不改後端。
- 現行的流年寫法是「天干相沖：庚（年柱天干）、甲（流年），對年柱」：行運的一方在後、位置在括號裡、句尾重複。改為「天干相沖：流年甲、年干庚」，每個字的來源都寫在字的前面。
- 大運與流年共用 `eventText.ts`，回傳換行時不拆開的片段。輸入只有事件本身與行運一方的名稱；流年對大運的事件由 `target.kind` 分辨，成員依序是大運、流年（data-model §1.14），寫的時候把流年放前面。
- 流年明細的標題附年份說明：清單按西元年列，干支按立春換年，兩者不同時不說明會讓一月、二月初的讀者對不上。

**五行與陰陽的對照表**

- 後端的大運、流年只給干支與十神，沒有五行與陰陽。天干、地支的五行與陰陽各只有一種固定的值，屬名稱對照，放在 `labels/codes.ts`，不算前端計算（FR-055）。
- 地支的陰陽採後端既有的取法（子、寅、辰、午、申、戌為陽），不能由本氣推得：子的本氣是癸（陰），亥的本氣是壬（陽）。
- 以全部頁面 fixture 的四柱核對，10 個天干、12 個地支都有出現，前端與後端不一致時測試失敗。
- 替代方案：在後端的大運與流年加五行、陰陽欄位 — 要改契約、升版，而且十步大運加約百筆流年都多四個固定值，否決。

**日主、沒有出現與通根**

- 沒有出現的列用 `--muted` 而不用透明度：透明度會讓對比掉到 4.5:1 以下，`--muted` 在各底色上已驗證符合。
- 通根欄只在十神有出現時列根。後端對沒有出現的十神也給 `roots`（R-42），列出來會和「沒有出現」並排，看起來矛盾。

**閘門名稱**

- 名稱取自素材 §14.3（從格）與 §10.1（化氣）各閘門的條件，縮成一句。不寫門檻數字：門檻屬可調整的軟體假設，寫進標題會讓文字與規則各有一份。
- (a)、(g) 與 (5a) 只看年、日、時三支。頁面的「日主與通根」把本氣根稱為強根，名稱不寫範圍時，月支有根的命盤會同時出現「強根」與「無本氣根：通過」；28 份頁面 fixture 有 4 份如此。(g) 的扶助分同樣不含月支，月支有強根而扶助分為 0 的有 1 份。所以三個名稱都寫出範圍，(5a) 也不用「強根」一詞。
- 「無本氣根」「扶助分」等是條件本身的名稱，不是強弱結論（FR-059）。

**造別**

- 只加年干陰陽。生肖已在摘要卡顯示一次並寫明以立春換年（FR-079）；本盤年柱在「農曆正月初一」年界下可能不同，再寫一次會出現兩個不同的生肖。
- 候選命盤的年柱可能不同，而基本資料只有一份，所以不寫陰陽。

**德秀貴人的說明**

- 依素材 §11.4 的表枚舉全部四柱組合（60 年柱 × 12 月 × 60 日柱 × 12 時，共 518,400 組），88.0% 至少一柱有德秀貴人；依月支分組為 77.8%～99.3%。所以「多數命盤都會出現」成立。枚舉的腳本只用素材的表，沒有用本系統的程式。
- 擴充集自第十九輪起是預設，多數使用者會在自己的命盤看到它。寫明不稀有，可以避免被當成特別的標記；這和第十九輪「名詞說明不說它稀有或特別」一致。
- 提案寫的是「像德秀貴人這類見單字即成立的項目」。其他項目沒有驗證，所以只寫德秀貴人，並寫明屬擴充項目：改選核心集時頁面不列它（第二十五輪改寫成「選「多列一些」才會列出」，意思相同）。

## R-45 已填的時刻、逐列同高與放大文字（FR-060、FR-067、FR-068、FR-076；2026-12-26）

以下數字都是用建置後的頁面（`dc832db`）與真實後端，在 Windows 的 Chromium 量的；Linux 的另外註明。

**放大文字：量到什麼**

- 五種命盤（§18.1、只知時辰、時辰不詳、兩種候選）展開全部區塊，在 320～1700 px 的 13 種寬度，把文字放大到 1.25、1.5、2 倍，找出超出自己的資料格或被外框裁掉的文字。平常的字級沒有這種文字。
- 「大運」最嚴重：起運、首步交運在 2 倍時幾乎每種寬度都會，1.5 倍時多數寬度會，最多超出 110 px。§18.1 在 1.25 倍就會，最多 7 px。超出的部分被旁邊格子的底色蓋住，最右邊一格則被外框裁掉。
- 手機上 2 倍時，還有國曆時刻（320 px 超出 41～44 px，360 px 超出 1～4 px）與版本摘要的設定名稱（320 px，29 px）。
- 其他區塊沒有被切掉的文字。預設的流年（今年）沒有整頁水平捲動；選到歸屬未定的交運年時有，由實作審查發現（QA21-002）：1996-06-18、時辰不詳、選 2002 年，320 px 在 1.75 倍捲動 16 px、2 倍 57 px，360 px 在 2 倍 17 px。

原因有四個，各改一處：

| 原因 | 做法 |
|---|---|
| 大運的資料格欄寬寫死 140、195 px，又設 `min-width: 0`，文字變大時欄寬不變 | 欄寬改用 `em`（除以 16），文字變大就減少欄數；平常字級換算後相同 |
| 日期時間設 `white-space: nowrap`，再窄也不換行 | 改成 `inline-block`，寬度為 `max-content`、上限是格子內寬加右側內距 16 px，整格放不下才在裡面換行。360 px 的半欄本來就比日期時間窄，原本也是伸進內距 |
| 流年未定段的起訖時刻設 `nowrap`，放大後比手機畫面寬 | 改成 `inline-block`，放不下才在裡面換行；加 `vertical-align: top`，換行時清單的編號仍對齊第一行 |
| 內容比整列還寬時，格子會撐破外框 | 格子加 `max-width: 100%`；設定名稱用 `overflow-wrap: break-word`，不影響欄寬的計算 |

試做的樣式在 7 種命盤（另加年界，以及一張只改了經度、沒有打開真太陽時的）、320～1920 px 的 21 種寬度比對過：平常字級時，每個區塊元素（每張約 1,100～2,000 個）的位置與大小都和改前相同；1.25、1.5、2 倍都沒有超出或被裁掉的文字。

上限原本設 14 px，讓文字和格線之間留 2 px。實作審查發現，平常字級的日期會因此斷開（CODE21-001）：最窄的格子只放得下 122 px，而數字「1」最窄，「1」較少的日期更寬，例如 2009-05-20 00:00 是 123.7 px。上面 7 種命盤的日期都放得下，所以沒有發現。改成 16 px 後，最窄的格子放得下 124.0 px；1900～2099 年最寬的日期時間（2099-09-29 09:29）也是 124.0 px，在 Windows，平常字級不會斷開。另以 24 張日期各不相同的命盤比對，也和改前相同（驗證報告 §17.4）。

Linux 不同，由 PR 的 CI 發現：Chromium 在那裡把每個字的寬度取成整數，2009-05-20 00:00 是 127 px，最窄的格子放不下。320～1920 px 的 1,601 種寬度中，改前有 73 種會超出格子，最多 3 px，最後一個字蓋到格線或被外框裁掉；現在 72 種改成換行，剩下的一種（838 px）只差 0.02 px，看不出來。把格子加寬也能避免換行，但所有系統在這些寬度都會少一欄，否決。

**日期時間斷在哪裡**

換行時，日期常被從中間斷開，例如「1997-08-」「26 18:00」。「大運」資料格的 `text-wrap: balance`、整張命盤的 `pretty` 都會這樣選；直接寫在句子裡的日期時間則是哪裡放得下就斷在哪裡。掃過整頁的文字，會拆開日期的有七處：資料格、流年未定段的卡片、流年已確定的時段、候選命盤的說明句、命宮的節氣標題、「真太陽時」一格，以及 23 點後出生時「判定日／有效日」的註記。後五處在平常字級就會，改前就有：已確定的時段在 320～355 px，說明句在 392～475 px，標題在 320～388 px，最後兩處見下文。

前五處改成同一條規則：日期時間自成一個 `inline-block`，放得下就整個寫在一行，必要時整個移到下一行。真的放不下時，後面沒有「～」「至」的用 `text-wrap: wrap`，斷在日期與時刻之間；有的沿用 `pretty`，用 `wrap` 的話「～」「至」會單獨落在最後一行。年齡不套用，否則會斷成「29」「天」。

`inline-block` 的前後都可以換行，寫在它前面的「（」會單獨留在上一行的末尾（說明句 350～475 px、標題 320～388 px），改前沒有。所以括號和日期時間放在同一個元素裡。

最後兩處本輪不處理，列入已知限制：

- 「真太陽時」一格：「1990-05-15」「10:39・總校正」「9.8 分・經度」「121.53°」，1,601 種寬度中有 1,226 種會拆開日期與時刻，連「9.8 分」都會拆。套用同一條規則後，日期時間不再拆開，資料列的高度有 404 種寬度會變（334 種變矮、70 種變高；以上是 Windows）。這一格把三項資料寫成一段，要重新設計怎麼分行。
- 23 點後出生、判定日與有效日不同時，「國曆時刻」下方的註記：「判定日 2024-02-10／有效日 2024-」「02-11」。平常字級在 320～326 px；放大文字時較寬的畫面也會，Linux 的 1.5 與 2 倍是多數寬度。由最後一次審查找到（CODE21-003），前面掃過的命盤沒有 23 點後出生的。

替代方案：日期時間一律可換行 — 平常字級的手機版面會變，否決；外框改成不裁切 — 文字會蓋到旁邊的格子，否決。

**逐列同高：量到什麼**

- 兩批候選日期（15 個與 12 個，部分重複）、5 種寬度（860、1265、1280、1535、1700 px）。第一批也量了細項收合的樣子，各列上緣都對齊。
- 都展開時，「落空亡」行數不同會讓下面的「柱空亡」「神煞」錯開（1982-02-04：5～109 px）；「藏干」行數不同會讓「長生」以下六列全部錯開（1984-01-06、1993-09-07：51～55 px）。其他日期多半是 0，少數差一行。

**逐列同高：做法**

- 並列時清掉先前設的高度，量兩張表的同一列，把較矮的那一列設成較高的高度。較高的那一列不設：設了之後它就有最小高度，內容變矮時大小不變，也就不會重新量（SPEC21-001 的實測：關掉兩欄後多留 114～169 px）。
- 用 `ResizeObserver` 看兩張表的每一列：視窗寬度、展開、關掉兩欄、換流年（這兩項第二十五輪起不再影響四柱表）、字型載入、放大文字都會改變列的大小，不必逐一處理。在下一個畫面更新（`requestAnimationFrame`）才設定，避免在通知裡又改變大小。
- 「全部展開」「全部收起」按下後，會馬上依按鈕的位置捲動，等不到下一個畫面更新：1280 px 的候選命盤按「全部收起」後，按鈕又上移 51 px，落在固定的標題底下。所以捲動之前先調整一次：`ChartSections.vue` 發出 `toggledAll`，`CandidateCharts.vue` 呼叫 `useEqualRows` 傳回的函式。替代做法是等幾個畫面再捲動，但要等多久沒有依據，否決。
- 以兩張命盤的上緣是否同高判斷並列。不看表格的位置：名詞說明在表格上方，只打開一張時，那張表會往下移 700 px 以上（SPEC21-002）。
- 「無法判定」與說明文字的格子跨過整張表。它們如果比各列的總和還高，瀏覽器會把差額分給各列，影響量到的高度；試做的各種狀態都還剩 40 px 以上，不必處理。
- 試做：4 個日期、4 種寬度共 6 組，每組依序做 14 個操作（只展開一張、都展開、關掉兩欄再打開、打開一張的名詞說明、文字 200% 再縮回、選童限與第 4 步、選最早與最後的流年、收起），每次都同高，也都和重新量的結果相同；最後縮窄成依序排列，各列回到自己的高度。
- 替代方案：像區塊一樣用 `subgrid` — 表格的列要改成 grid 才行，會失去表格語意（FR-067），否決；固定留足行數 — 平常也多出空白，否決；把長短不一的列移到最後 — 改變已核准的次序，而且「藏干」不能移，否決。

**已填的時刻**

- 沿用對照選項「已改 N 項」的位置與樣式；行高設為 1，否則這一行會比原來高 1 px。
- 直接寫欄位的 `HH:MM`。瀏覽器的欄位可能顯示「下午 02:35」，但頁面其他時刻（例如國曆時刻）都是 24 小時制。
- 展開時不寫：欄位就在下一行，不必寫兩次。

## R-46 血刃的預設改為年支版（FR-022、FR-040；2026-12-28）

**決策**：

- `xueren_method` 預設 `month_branch_common` → `year_branch_xingxue`，前端的預設同步。`BAZI_RULE_VERSION` 1.4.0 → 1.5.0，`BAZI_MATERIAL_VERSION` 2.7.1 → 2.9.0（FR-042：改變預設必須升版；2.8.0 由 003 的分支使用；2026-12-29 合併後為 2.10.0）。
- 明確傳入 `month_branch_common` 時，結果與 1.4.0 相同（版本欄位除外）。
- **第十五輪回歸基準（R-24）**：請求本文沒有指定 `xueren_method` 時，送出前明確帶 `month_branch_common`，做法同 R-41 的 `shensha_set`。基準檔與其中的請求本文 `MUST NOT` 修改，也不在比對時還原血刃的結果。
- 既有測試若驗證的是月支版，改為明確指定 `month_branch_common`，原斷言保留；驗證預設值的測試才改預期。

**依據**（2026-12-28 查閱）：

| 查法 | 出處 | 說明 |
|---|---|---|
| 年支版 | 《星學大成》卷三〈定血刃〉；《三命通會》卷三〈總論諸神煞〉「浮沉煞〔血刃同〕：從戌上起子，逆行至本生年住」 | 12 組相同。《三命通會》一句對過四庫本掃描頁。兩書同為萬民英所著，只算一家之說 |
| 月支通行版 | 《千金要方》血忌表（針灸出血忌日） | 借自醫書，不是命理書；問真及主流實作採用 |

**理由**：年支版見於命理書，月支版是借用；專案負責人看過差別後要求改。

**和原書不同的地方**：《星學大成》論的是行限，《三命通會》接著換算宮位。「查月、日、時三柱」仍是本系統的口徑，既有的註記已經寫明，不改。

**連帶的變化**：查法改看年支，所以年柱無法判定而月柱已知時（例如 fixture `bazi-us5-3-month-pillar-only`），血刃由查得出來變成不查：不列命中，也不列旗標。這和喪門、弔客等只看年支的項目相同，由神煞的 `basis_positions` 與頁面的部分判定說明表示，沒有新增標示或邏輯。

**替代方案**：只在前端改預設 — 直接呼叫 API 的結果會不一致，否決（同 R-41）；兩種都列 — FR-022 規定不得同時輸出，而且會讓同名神煞出現兩次，否決；等其他神煞修訂一起做 — 專案負責人要求現在改。

## R-47 神煞說明（FR-092；2026-12-28）

**決策**：40 項固定說明，放在四柱表細項內的神煞列下方，每項一個預設收合的 `<details>`。文字的來源是 `contracts/shensha-notes.json`，前端另存一份型別化的常數，以測試保證逐字相同。後端、素材與版本都不改。

**依據**：

- 專案負責人 2026-12-28 同意做成「點開才顯示」，並要求好壞都老實寫。
- 文字由 agy 與 Codex 驗證三輪，附《三命通會》原文與本站查法表；主對話逐條對照原文後修正（`drafts/round24-shensha-plain-notes.md`）。

**理由**：

- **放在神煞列下方**：使用者在這裡第一次看到神煞名稱。格子很窄，360 px 時放不下說明；進階資料的清單是查法依據，同一神煞會重複出現。
- **同一代碼只列一次**：說明不因柱位改變，重複列只會變長。
- **不升素材與規則版本**：命盤的值與素材的查法都沒有變；既有的名詞說明（FR-088）也只列在合約。

**憲法原則 VI「經後端程式化紅線檢查」的落實**：

- 說明是固定文字，不是執行時產生的，所以在發布前檢查，不在每次請求檢查。頁面顯示的字串與檢查過的字串由測試保證相同。
- **本輪就由後端檢查**：後端測試讀取 `contracts/shensha-notes.json`，依 `contracts/shensha-notes-rules.json` 逐句檢查，是合併的必要條件（T358）。前端只負責逐字比對與呈現，不另外維護一份詞彙表。
- 初稿把檢查放在前端測試，後端檢查等 003 合併後再做；設計審查指出不符合憲法（SPEC23-001），已改正。
- 003 的共用紅線檢查當時還沒合併，主對話在暫存的副本上用它跑過每一段（2026-12-28），只剩兩處，都是篇名〈論劫煞亡神〉的誤判。003 於 2026-12-29 合併，同一個後端測試已加跑它，結果相同（T364）。
- 「合併前由後端檢查固定文字」是否等於憲法的「於呈現前」，由專案負責人確認（OD-39），不由本文件認定。003 分支的憲法 3.0.0（2026-12-27，尚未合併）原則 VI 已寫明：「經專案負責人核准、有版本號的系統固定文字，`MUST` 由自動化測試逐字核對；核對通過視為已完成本原則的輸出端紅線檢查。」撰寫時本分支與 `main` 仍是 2.0.1，不能直接引用；003 於 2026-12-29 先合併，現在依 3.0.0 處理，OD-39 不必另外決定。

**替代方案**：由後端回傳說明 — 每次回應多約 2 萬位元組，也會讓命盤資料含有描述文字，違反 FR-024、FR-047，否決；把神煞名稱做成按鈕、點了跳出視窗 — 手機上要多處理焦點與關閉，否決；保存個別說明的開合 — 每次排盤都會重建頁面元件，要另外存一份狀態，效益很小，否決；放進「四柱名詞說明」 — 40 項全列太長，而且多數與這張命盤無關，否決。

## R-48 天官貴人依古籍與推算改表、新增災煞（FR-087、FR-093；2026-12-29）

**決策**：

- 天官貴人的丁、戊、己、壬由通行表的酉、戌、卯、寅改為寅、卯、戌、酉，其他六干不變。取代 R-40 的「採通行表」。
- 新增災煞（`zaisha`），擴充集，三合系：申子辰午、寅午戌子、巳酉丑卯、亥卯未酉。
- `BAZI_RULE_VERSION` 1.5.0 → 1.6.0，`BAZI_MATERIAL_VERSION` 2.10.0 → 2.11.0（和 Feature 003 的 2.10.1 合併後仍為 2.11.0；FR-042：查表與輸出項目改變必須升版）。
- 不加設定：這次查閱的古籍都不支持通行表，不提供切換。

**依據**（2026-12-27、2026-12-29 查閱；引文取自網頁文字，**未比對影印本**）：

| 出處 | 內容 | 和採用值 |
|---|---|---|
| 《五行精紀》卷十三「天官遁」歌訣 | 甲未、乙辰、丙巳、丁寅、戊丑、己戌、庚亥、辛申、壬酉、癸午 | 九干相同；戊作丑 |
| 《五行精紀》卷十七「官貴堂格」 | 同上，戊只說「土中」，沒有指明哪一支 | 九干相同；戊的卯屬木，這一條不支持 |
| 《五行精紀》卷十七、《三命通會》卷五「天官鄉」 | 甲癸午未、乙丙辰巳、丁戊寅卯、己庚戌亥、辛壬申酉 | 十干都在範圍內；戊不含丑 |
| 《三命通會》卷五「天官貴人」 | 「官星所居之地」，甲得辛未、乙得庚辰、丙得癸巳 | 三例相同 |
| 《三命通會》卷三「論災煞」 | 「常居刼煞之前，衝破將星」，逐組列出四個地支 | 相同（電子版「巳酉丑」誤作「己酉丑」） |
| 《五行精紀》卷廿八、卷卅四（寫作「災殺」） | 「在劫殺前一辰」；「癸丑生人，劫殺在寅，災殺在卯」 | 相同 |

以五虎遁從寅月起排十二個月找正官，八干只有一個答案，都和採用值相同；丁有寅、子，戊有卯、丑，都取先遇到的一個。通行表和古籍的差別正好是丁與壬互換、戊與己互換，可能是早年抄錯，但沒有證據，頁面不寫這個推測。

**註記**：一筆命中只附一個。丁、己、壬附 `TIANGUAN_CLASSICAL_TABLE`；戊附 `TIANGUAN_WU_ALT_CHOU`，因為歌訣在戊這一干和採用值不同，不能說「依歌訣」。其他六干和通行表相同，不附。同一柱由年干與日干合併時，兩個天干必然相同，所以註記不會衝突。

**影響**：枚舉年柱、月支、日柱、時支的全部 518,400 種組合，至少一柱成立的比例：災煞 36.6%；天官貴人由 47.8% 變為 39.7%。30 張頁面 fixture 命盤中，14 張會多出災煞，11 張的天官貴人改變（另有一張四柱符合災煞，但它用核心集，所以不輸出）。

**回歸基準**：第十五輪基準（R-24）的比對方式比照 R-41，把 `zaisha` 加入比對前移除的擴充項目（清單在 `backend/scripts/export_bazi_round15_baseline.py`）；基準檔與其中的請求本文 `MUST NOT` 修改。

**「災」字的檢查**：

- 說明的紅線規則禁用「災」。只在例外清單逐句放行寫出篇名〈論災煞〉的那一句，內文不使用「災」。
- 頁面與元件測試的恐慌用語掃描，只放行兩處：整段文字恰為「災煞」的名稱節點，以及出處的「《三命通會》卷三〈論災煞〉。」。放行的位置換成分隔符再比對，避免前後文字接成別的詞。不用全文取代，因為「災煞臨門」這類敘述會跟著放行（agy 與 Codex 交互審查指出）。
- Feature 003：`checks.py` 的神煞簡寫會去掉「煞」字，但只收兩個字以上，所以不會出現單字「災」。加測試確認「火災」「天災」等平常話不會被當成寫出神煞，而「災煞」會。提示詞規定沒有列出意象的神煞只說是傳統的名稱，災煞適用，指示文字不改。名詞清單由名稱對照表產生，會多一行，所以提問、報告與兩種重寫的提示詞版本代碼都會改變；既有的付費評估結果是對舊版本做的（OD-45）。

**替代方案**：戊取丑 — 丁取先遇到的、戊卻取後遇到的，規則不一致，「天官鄉」也不含丑，否決；保留通行表當設定 — 這次查閱的古籍都不支持，多一個選項也讓一般人更難選，否決；災煞放進核心集 — 會改變既有核心集的結果，且同類的六厄在擴充集，否決。

## R-49 大運、流年移出四柱表，不寫「擴充」（FR-062、FR-074、FR-086、FR-090；2026-12-30）

**決策**：

- 新元件 `CurrentLuck.vue` 放在四柱表之後，資料沿用 `useLuckSelection` 算好的兩筆，選擇規則（R-25）不動。四柱表刪去兩欄、佔位的「—」與年份標頭。
- 取消 `show_luck_columns` 與「顯示大運與流年」。
- 四柱表的神煞格併成一串，核心項目在前。頁面用語改成對照選項已有的「只列常用的」「多列一些」，兩組標題用「常用的神煞」「其他神煞」。

**理由**：

- 專案負責人看過畫面後要求（plan OD-46、OD-47）。
- 四柱表六欄在手機上太窄，神煞名稱要折成兩行；大運、流年在長生以下六列全是「—」，後端也不提供這些值。
- 「擴充」是本站自己的分類，不是古籍或一般人用的詞。進階資料的組名不用「較少見的神煞」：德秀貴人在這一組，但多數命盤都會出現，會前後矛盾；對照選項原本也寫「較少見的」，一併改為「其他的」。

**並列的候選命盤**：共用的列數由 14 改為 15（有邊界說明時 16）。某一張沒有這一塊時，由它的四柱表跨兩列補滿，後面的區塊才會對齊。四柱表逐列同高（R-45）的做法不變，表格變成五欄。

**替代方案**：直接刪掉兩欄、只留摘要卡與「大運與流年」區塊 — 十神與藏干要展開才看得到，否決；放進收合的「大運與流年」區塊 — 同上；做成第二張表 — 只有兩欄四列，手機上標題欄占去太多寬度，改用兩格；保留開關 — 不再影響四柱表的寬度，否決。

## R-50 日主的四項支撐只由頁面整理（FR-094；2027-01-01）

**決策**：

- 新元件 `DayMasterSupport.vue` 從既有回應取值：`seasonal_states`、`day_master`、`day_master_roots`，以及各柱的 `stem_ten_god` 與 `hidden_stems`；根只給柱位，地支由同一柱的 `pillars` 取。後端、契約、型別、fixture 與規則版本都不變。
- 兩張固定對照表放在 `labels/codes.ts`：五個月令狀態 → 幫或不幫與關係的寫法；十個十神 → 是不是幫手。
- 放在命盤頁自成一個收合區塊，不等各家說法的頁籤。

**理由**：

- 素材 §12.1 的四個面向，前半是「有什麼」，後半才是 §12.2 的計分。前半的值第十八輪以前就有了：旺、相就是素材說的「皆屬得令」，通根就是得地，天干與藏干的十神也都由後端給定。頁面沒有由干支推出任何新的值（FR-055、憲法原則 II）。
- FR-046 禁止計算 §12.2 的分項與總分。不加後端欄位，這條界線維持原樣，契約的禁用欄位檢查（SC-010）也不必放寬。
- 只列事實是因為公式不可靠：2026-12-27 以書中命例試算，沒看過的兩批書最好只有 69.1% 與 64.8%，沒有達到素材 §19.1 的 80%。

**寫法**：

- 不用「得令、得地、得勢、得助」。得令、失令在書上接著就談旺衰，容易讀成結論；後三個詞各家用法也不一致。
- 根只寫氣位，不寫強根、弱根：書上說長生也是比較重的根，而庚在巳是中氣，進階資料會標成弱根。
- 「不是幫手」的天干也列，因為素材的得勢兩面都看，只列幫手會讓人以為沒有別的。
- 關係句寫出日主的全名（「土生庚金」「戊土生金」）：只寫「土生金」時，幫與不幫的兩種情形會出現同一句。
- 每項寫幾處、幾個，方便對照；四項不加總，也不寫「四項中有幾項」，那等於計分。

**替代方案**：

- 後端新增 `day_master_support` 欄位 — 內容和既有欄位重複，還要動契約、旗標延伸的封閉清單、基準比對與規則版本，否決。之後若有其他使用者（例如頁籤或 AI）需要同一份分組，再移到後端。
- 放在各家說法的滴天髓頁籤（草稿 §6 的 B）— 這四項是各書共用的事實，放在單一本書底下會讓人以為只有那本書這樣看；頁籤的規格也還沒寫，否決。
- 直接顯示在四柱表下方 — 第一眼的內容會變多，違反 FR-074 先簡後繁的安排，否決。
- 併入「五行」區塊 — 五行講整張盤的比例，這裡講日主，混在一起不好找，否決。
