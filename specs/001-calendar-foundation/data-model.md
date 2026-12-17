# Data Model：共用曆法基礎層（001-calendar-foundation）

**Feature**: `001-calendar-foundation` | **Date**: 2026-12-14（2026-12-16 修訂） | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

本文件定義核心領域模型（純資料、語言中立）。本功能無狀態、不持久化（FR-032），所以沒有資料庫 schema 或 migration。領域模型以 Python `@dataclass(frozen=True, slots=True)` 與 `enum.StrEnum` 實作，放在 `backend/src/hbof/calendar/domain/`。HTTP 層的 Pydantic schema（`calendar/api/schemas.py`）與 [contracts/openapi.json](./contracts/openapi.json) 一一對應，由應用服務轉換。

## 0. 通用約定

| 項目 | 約定 |
|---|---|
| 天干 | 整數 0–9（甲=0 … 癸=9），依八字素材 §17 |
| 地支 | 整數 0–11（子=0 … 亥=11） |
| 甲子序號 | 整數 0–59（甲子=0）；`stem = i % 10`、`branch = i % 12` |
| 絕對時刻 | 時區感知的 `datetime`（UTC），對外為 RFC 3339 字串，例：`2024-02-04T08:27:00Z`。定義依 research D-TIME（1972 年前為 UT1；1972 年後為 UTC；最後已知閏秒之後固定 TAI−37 s） |
| 民用日期 | `date`（ISO 8601 `YYYY-MM-DD`） |
| 偏移 | 字串 `±HH:MM` 或 `±HH:MM:SS`（LMT 帶秒時） |
| 代碼 | 全部為語言中立的小寫 snake_case 或大寫常數；中文僅在展示層轉換 |
| 解析度 | 輸入到分鐘；內部計算保留秒；對外的節氣時刻四捨五入到分鐘（research R-08） |

## 1. 代碼表

### 1.1 二十四節氣 `SolarTermCode`

| code | 中文 | 視黃經 | 類別 `kind` | 「節」開始的月支 |
|---|---|---:|---|---|
| `xiaohan` | 小寒 | 285 | `jie` | 1（丑） |
| `dahan` | 大寒 | 300 | `zhongqi` | — |
| `lichun` | 立春 | 315 | `jie` | 2（寅） |
| `yushui` | 雨水 | 330 | `zhongqi` | — |
| `jingzhe` | 驚蟄 | 345 | `jie` | 3（卯） |
| `chunfen` | 春分 | 0 | `zhongqi` | — |
| `qingming` | 清明 | 15 | `jie` | 4（辰） |
| `guyu` | 穀雨 | 30 | `zhongqi` | — |
| `lixia` | 立夏 | 45 | `jie` | 5（巳） |
| `xiaoman` | 小滿 | 60 | `zhongqi` | — |
| `mangzhong` | 芒種 | 75 | `jie` | 6（午） |
| `xiazhi` | 夏至 | 90 | `zhongqi` | — |
| `xiaoshu` | 小暑 | 105 | `jie` | 7（未） |
| `dashu` | 大暑 | 120 | `zhongqi` | — |
| `liqiu` | 立秋 | 135 | `jie` | 8（申） |
| `chushu` | 處暑 | 150 | `zhongqi` | — |
| `bailu` | 白露 | 165 | `jie` | 9（酉） |
| `qiufen` | 秋分 | 180 | `zhongqi` | — |
| `hanlu` | 寒露 | 195 | `jie` | 10（戌） |
| `shuangjiang` | 霜降 | 210 | `zhongqi` | — |
| `lidong` | 立冬 | 225 | `jie` | 11（亥） |
| `xiaoxue` | 小雪 | 240 | `zhongqi` | — |
| `daxue` | 大雪 | 255 | `jie` | 0（子） |
| `dongzhi` | 冬至 | 270 | `zhongqi` | — |

依 `li-fa-he-xin.md` §2.3、§3.1。公曆年 Y 的 24 節氣依時間排序為小寒（約 1 月 5 日）到冬至（約 12 月 22 日）。

### 1.2 時辰 `ShichenCode`

判定用時刻的時與分，區間一律 `[開始, 結束)`（FR-018）。

| code | 地支 | 區間 |
|---|---:|---|
| `late_zi` | 0 | `[23:00, 24:00)`（晚子時） |
| `early_zi` | 0 | `[00:00, 01:00)`（早子時） |
| `chou` | 1 | `[01:00, 03:00)` |
| `yin` | 2 | `[03:00, 05:00)` |
| `mao` | 3 | `[05:00, 07:00)` |
| `chen` | 4 | `[07:00, 09:00)` |
| `si` | 5 | `[09:00, 11:00)` |
| `wu` | 6 | `[11:00, 13:00)` |
| `wei` | 7 | `[13:00, 15:00)` |
| `shen` | 8 | `[15:00, 17:00)` |
| `you` | 9 | `[17:00, 19:00)` |
| `xu` | 10 | `[19:00, 21:00)` |
| `hai` | 11 | `[21:00, 23:00)` |

時辰邊界（供 `NEAR_SHICHEN_BOUNDARY` 使用）：00:00、01:00、03:00、05:00 … 21:00、23:00。判定用時刻與前後兩個邊界等距時（如 00:30、23:30）取較早的邊界；反事實比較不改變任何欄位時不輸出旗標（專案負責人 2026-12-17 核准）。

### 1.3 流派設定值 `CalendarRuleSettings`

| 欄位 | 值 | 預設 | 摘要代碼片段 |
|---|---|---|---|
| `year_boundary` | `lichun`、`lunar_new_year` | `lichun` | `YB:LICHUN`、`YB:LUNAR_NEW_YEAR` |
| `late_zi_day` | `advance`（進一日）、`no_advance`（不進日） | `advance` | `LZ:ADVANCE`、`LZ:NO_ADVANCE` |
| `late_zi_hour_stem_basis` | `follow_day_pillar`（跟隨日柱日干）、`next_day`（次日日干）、`original_day`（原日干） | `follow_day_pillar` | `LZS:FOLLOW_DAY_PILLAR`、`LZS:NEXT_DAY`、`LZS:ORIGINAL_DAY` |
| `true_solar_time` | `off`、`on` | `off` | `TST:OFF`、`TST:ON` |
| `lunar_table_basis` | `utc_plus_8`（唯一接受值） | `utc_plus_8` | `LT:UTC8` |

- 未知的欄位名稱或欄位值 → `CAL_UNKNOWN_RULE_SETTING`（FR-014、FR-027）。`lunar_table_basis` 給其他值同樣回這個錯誤，`MUST NOT` 改用東八區代替。
- 錯誤 `details`（FR-032，2026-12-15 補正）：已知欄位的值不合法時，`field` 為該已知欄位名稱、`allowed_values` 為允許值；未知欄位名稱時，`field` 固定為 `"<unknown>"`、`allowed_values` 為上表五個已知欄位名稱，`MUST NOT` 回顯使用者送來的欄位名稱（§4）。
- 預設值依 `li-fa-he-xin.md` §10 與八字素材 §6.7。紫微模組在自己的 Feature 傳入自己的設定（憲法 III），曆法層不提供紫微預設。

### 1.4 邊界敏感旗標 `BoundaryFlagCode`（FR-023）

旗標分兩類（research R-08，2026-12-15 補正；**2026-12-16 修訂，plan R3-03，SPEC-003**）：**時刻類與設定類**的 `affected_fields` 由反事實重算得出；**事實類**沒有可重算的「另一側」或「另一個設定值」，`affected_fields` 依下方固定對照表給出。

| code | 類別 | 觸發條件 | 「可能受影響欄位」 |
|---|---|---|---|
| `NEAR_JIE_TRANSITION` | 時刻類（反事實） | 原絕對時刻與最近一個「節」交接分鐘的差距 ≤ 敏感區間（含相等） | 預期：`month_pillar`；若該節是立春，另含 `year_pillar`（立春界）。實際值由隔離的節氣／年月柱子管線反事實重算得出 |
| `NEAR_SHICHEN_BOUNDARY` | 時刻類（反事實） | 判定用時刻與最近一個時辰邊界的差距 ≤ 敏感區間 | 預期：`shichen`、`hour_pillar`；跨 23:00／00:00 時可能含 `day_pillar`、`effective_date`、`lunar_date_effective`。實際值由隔離的時辰／日柱／有效農曆子管線反事實重算得出 |
| `LATE_ZI_HOUR` | 設定類（反事實） | 判定用時刻落在 `[23:00, 24:00)` | 固定翻轉 `late_zi_day`（保留當前 `late_zi_hour_stem_basis`）反事實比對：`day_pillar`、`hour_pillar`、`effective_date`、`lunar_date_effective`、`year_pillar`（農曆年界時） |
| `YEAR_BOUNDARY_DIFFERS` | 設定類（反事實） | 立春界與農曆年界的年干支不同 | `year_pillar` |
| `TRUE_SOLAR_TIME_SENSITIVE` | 設定類（反事實） | 有提供經度（等級 A），且校正與否會使時辰、日期或日柱不同 | 反事實比對結果 |
| `DST_IN_EFFECT` | 事實類（固定表） | 出生時刻處於夏令時間（`dst() > 0`，見 §2.3 負 DST 規則） | 見下方固定對照表 |
| `LEAP_MONTH` | 事實類（固定表） | 有效或原始農曆月份為閏月 | 見下方固定對照表 |
| `LOCAL_LUNAR_TABLE_MAY_DIFFER` | 事實類（固定表） | 時區屬於有自身農曆曆表傳統的地區（research R-11 清單），而結果採用東八區曆表 | 見下方固定對照表 |

**反事實重算邊界與隔離規則**（2026-12-16，plan R3-03，SPEC-003；詳見 research R-08）：

1. **僅對內部純領域子管線運作**：反事實重算 `MUST NOT` 重走入口支援年份範圍驗證（1900–2100）與鐘錶時區解析（避免 `1900-01-01 00:00`、`2100-12-31 23:45` 拋出 `CAL_YEAR_OUT_OF_RANGE`，或 DST 切換邊界如 `1979-07-01 01:10`、`1979-09-30 22:50` 拋出 `CAL_NONEXISTENT_LOCAL_TIME`／`CAL_AMBIGUOUS_LOCAL_TIME`），改為直接對內部已正規化數值呼叫純領域子管線，並自然使用 1899／2101 緩衝年天文與農曆資料。
2. **隔離各旗標比較範圍（防雙邊界交叉污染）**：
   - `NEAR_JIE_TRANSITION`：只比較節氣／年月柱子管線（`jie_interval`、`is_after_lichun`、`month_pillar`、`year_pillar`、`year_pillar_by_boundary.lichun`），**絕不**牽動 `shichen`、`hour_pillar`、`day_pillar` 或有效農曆日期。
   - `NEAR_SHICHEN_BOUNDARY`：固定原絕對時刻不重算節氣，只比較判定用時刻／時辰／時柱／日柱／有效農曆／農曆年界子管線，**絕不**牽動 `jie_interval`、`month_pillar` 或 `year_pillar_by_boundary.lichun`。
3. **`LATE_ZI_HOUR` 反事實規則**：固定翻轉 `late_zi_day`（`advance` ↔ `no_advance`），**保留當前的 `late_zi_hour_stem_basis`**（於 `follow_day_pillar` 下時干自然聯動，於 `original_day`／`next_day` 下時干維持不變）。

**事實類旗標的 `affected_fields` 固定對照表**（欄位路徑以 openapi 為準）：

| code | 出生時刻查詢（`CalendarResult`） | 公農曆互轉（`LunarConversion`） |
|---|---|---|
| `DST_IN_EFFECT` | `["moment.local_standard"]`（提醒鐘錶時間已扣回夏令時間；下游欄位皆由它推得） | 不會出現 |
| `LEAP_MONTH` | 屬閏月的那一個或兩個：`lunar_date_original`、`lunar_date_effective`（依此順序列出；只列非 `null` 者，兩者都是 `null` 時不輸出本旗標，spec FR-023） | `["lunar_date"]` |
| `LOCAL_LUNAR_TABLE_MAY_DIFFER` | `["lunar_date_original", "lunar_date_effective", "year_pillar_by_boundary.lunar_new_year"]`；`settings_applied.year_boundary = lunar_new_year` 時另附 `"year_pillar"` | `["lunar_date", "lunar_year_info"]` |

每個旗標 `MUST` 附 `affected_fields`（非空）與相關數值（`distance_minutes`、`reference_instant_utc` 等）。

**等級 B／C／D（窗口）的適用方式**（T001 審查 SPEC-010；專案負責人 2026-12-15 核准，plan R10）：窗口沒有單一時刻，各旗標依下表處理；窗口內的不確定性改以 §1.5 的限制說明表達。規範依據是 spec FR-023；本表只是展開，與 FR-023 衝突時以 FR-023 為準（第 2 輪審查 SPEC-R2-004，plan R15）。

| code | 等級 A | 等級 B／C／D（窗口） |
|---|---|---|
| `NEAR_JIE_TRANSITION` | 依上表 | **不輸出**。窗口內有「節」交接時以 `TRANSITION_WITHIN_WINDOW`＋兩組 `CandidateSet` 表達；窗口外的交接不影響可判定的欄位 |
| `NEAR_SHICHEN_BOUNDARY` | 依上表 | **不輸出**（時辰由輸入給定或未知）；窗口換成標準時刻後跨兩個時辰時以 `HOUR_AMBIGUOUS_UNDER_DST` 表達 |
| `LATE_ZI_HOUR` | 依上表 | 等級 B 且窗口換成當地標準時刻後唯一判定為晚子時時輸出（含 DST 期間鐘錶早子時判定為前一日晚子時；DST 期間鐘錶晚子時判定為亥時，不輸出），反事實依設定重算；等級 C、D 不輸出，改以 `LATE_ZI_ADVANCE_POSSIBLE` 表達（觸發條件見 §1.5） |
| `YEAR_BOUNDARY_DIFFERS` | 依上表 | `year_pillar_by_boundary` 兩者都可判定且不同時輸出；有候選時不在頂層輸出（差異由各 `CandidateSet.year_pillar_by_boundary` 表達） |
| `TRUE_SOLAR_TIME_SENSITIVE` | 依上表 | 不輸出（不套用真太陽時，見 `TRUE_SOLAR_TIME_NOT_APPLIED`） |
| `DST_IN_EFFECT` | 出生時刻處於 DST | 窗口（§2.3 的實際時刻集合）**任一部分**處於 DST 時輸出；窗口沒有 `local_standard`，`affected_fields` 固定為 `["moment.window_start_utc", "moment.window_end_utc"]` |
| `LEAP_MONTH` | 依上表 | 依可判定（非 `null`）的 `lunar_date_original`／`lunar_date_effective` 判定；兩者都不可判定時不輸出（SPEC-R2-001） |
| `LOCAL_LUNAR_TABLE_MAY_DIFFER` | 依上表 | 同等級 A（只依時區判定） |

### 1.5 限制說明 `LimitationCode`（FR-022）

| code | 情境 |
|---|---|
| `HOUR_UNKNOWN` | 等級 C、D：不知時辰；時柱與時辰不可判定 |
| `MINUTE_UNKNOWN` | 等級 B：只知時辰 |
| `LATE_ZI_ADVANCE_POSSIBLE` | 等級 C、D、`late_zi_day = advance`，**且**窗口換成當地標準時刻後含輸入民用日期 D 當日晚子時 `[D 23:00, D+1 00:00)`：若實際出生於該時段，日柱與有效農曆日期將進為次日。標準時刻窗口不含該時段時不輸出（例：DST 期間的整日窗口 08-14 23:00～08-15 22:59；2026-12-15 修訂，SPEC-R2-001，spec FR-022） |
| `TRANSITION_WITHIN_WINDOW` | 候選時段內跨過「節」交接（含立春），年／月柱並列候選 |
| `TRUE_SOLAR_TIME_NOT_APPLIED` | 等級 B、C、D 要求真太陽時，但缺少精確分鐘，因此未校正 |
| `HOUR_AMBIGUOUS_UNDER_DST` | 等級 B 的時辰（鐘錶時間）換成標準時刻後跨兩個時辰，時柱不可唯一判定（OD-09 已核准） |
| `DATE_AMBIGUOUS_UNDER_DST` | 等級 B、C、D 的窗口換成當地標準時刻後，判定用日期或有效日期不唯一（扣除等級 C、D 的 D 當日晚子時慣例後；通常因 DST，偏移變更同樣適用）。`affected_fields` 列出因此為 `null` 的欄位，取自 `judgment_date`、`effective_date`、`day_pillar`、`lunar_date_original`、`lunar_date_effective`、`year_pillar_by_boundary.lunar_new_year`、`year_pillar`（採農曆年界時）；判定規則見 §2.14（2026-12-15 新增，SPEC-R2-001，spec FR-022） |
| `HISTORICAL_TZ_DATA_BASIS` | 出生日期早於 1970 年且時區不是 `Asia/Taipei`：歷史時區以 IANA tzdb {版本} 為準 |

**限制說明的 `affected_fields`**（專案負責人 2026-12-17 核准；US3 實作定案）：
- `HOUR_UNKNOWN`、`HOUR_AMBIGUOUS_UNDER_DST` → `["shichen", "hour_pillar"]`
- `MINUTE_UNKNOWN` → `["shichen.judgment_local"]`
- `LATE_ZI_ADVANCE_POSSIBLE` → `["effective_date", "day_pillar", "lunar_date_effective"]`
- `TRANSITION_WITHIN_WINDOW` → 被候選取代而為 `null` 的欄位（`jie_interval`、`month_pillar`；跨立春時另含 `is_after_lichun`、`year_pillar_by_boundary.lichun`，採立春界時再含 `year_pillar`）
- `TRUE_SOLAR_TIME_NOT_APPLIED` → `["true_solar_time"]`
- `HISTORICAL_TZ_DATA_BASIS` → `["moment"]`（各等級皆適用，依輸入民用日期判定）
- `DATE_AMBIGUOUS_UNDER_DST` → 依上表，列出因此為 `null` 的欄位

## 2. 實體

### 2.1 `BirthMomentInput`（出生時刻輸入）— 敏感個資，不保存、不記錄

| 欄位 | 型別 | 必填 | 驗證 |
|---|---|---|---|
| `calendar` | `gregorian` \| `lunar`（請求 schema 只檢查為字串） | 是 | 其他值 → `CAL_INVALID_DATETIME`（優先序見 research R-10） |
| `gregorian_date` | `GregorianDateParts`：`{year:int, month?:int\|null, day?:int\|null}` | `calendar=gregorian` 時 | 缺對應日期物件（省略或 `null`）→ `CAL_INSUFFICIENT_INPUT`；同時提供非空公農曆日期物件 → `CAL_INVALID_DATETIME`；缺月或缺日（省略或 `null`）→ `CAL_INSUFFICIENT_INPUT`；非法公曆月日（含極端年份 `year < 1` 或 `year > 9999` 前置依格里高利閏年規則檢查）→ `CAL_INVALID_DATETIME` |
| `lunar_date` | `LunarDateParts`：`{year:int, month?:1–12\|null, is_leap_month?:bool\|null, day?:1–30\|null}`（只有 `year` 必填，與 `gregorian_date` 一致；openapi `LunarDateParts`） | `calendar=lunar` 時 | 缺對應日期物件（省略或 `null`）或 `month`、`day`、`is_leap_month` 任一省略／為 `null` → `CAL_INSUFFICIENT_INPUT`（等級 E，plan R9）；同時提供非空公農曆日期物件 → `CAL_INVALID_DATETIME`；分階段檢核：先檢語法範圍（`month ∈ 1..12`、`day ∈ 1..30`，不符 → `CAL_INVALID_LUNAR_DATE`）→ 農曆年份範圍（`1899..2100`，超界 → `CAL_YEAR_OUT_OF_RANGE`）→ 月表存在性（無該閏月或 29 天月輸入 30 日 → `CAL_INVALID_LUNAR_DATE`）→ 換算後公曆範圍（`1900-01-01..2100-12-31`，超界 → `CAL_YEAR_OUT_OF_RANGE`） |
| `time` | 三選一：`{"precision":"minute","hour":0–23,"minute":0–59}`、`{"precision":"shichen","branch":0–11,"zi_part":"early"\|"late"\|null}`、`{"precision":"unknown"}` | 是 | 非法時分 → `CAL_INVALID_DATETIME`；`branch=0` 且缺 `zi_part`（省略或 `null`）→ `CAL_ZI_HOUR_UNSPECIFIED`；`branch ≠ 0` 時的 `zi_part` 忽略（非 `null` 時值仍須合法，不回顯；plan R9） |
| `timezone` | IANA 名稱字串（schema 不設長度上限；`/api/v1/calendar/` 請求大小由 4 KiB 上限控制） | 是 | 出生時刻查詢中省略、`null`、空字串 `""` 或純空白字串 → `CAL_TIMEZONE_MISSING`；其餘不在鎖定 tzdata 的 `available_timezones()` 內（含過長字串）→ `CAL_TIMEZONE_INVALID`。（公農曆轉換端點 `gregorian_to_lunar`／`lunar_to_gregorian` 中省略或 `null` 代表不帶時區，空字串 `""` 或純空白字串 → `CAL_TIMEZONE_INVALID`。）`MUST NOT` 預設任何時區 |
| `occurrence` | `first` \| `second` \| `null`（請求 schema 只檢查為字串或 `null`，不帶 enum；SPEC-R2-002） | 否 | 非 `null` 且非 `first`／`second` → `CAL_INVALID_DATETIME`（不論是否適用，與 `zi_part` 相同；不回顯；優先序見 research R-10，plan R13）。只用於等級 A 的重複時刻；重複時刻未指定（省略或 `null`）→ `CAL_AMBIGUOUS_LOCAL_TIME`。合法值在等級 A 非重複時刻與等級 B／C／D 一律忽略（不報錯、不回顯；結果 `moment.occurrence = null`；plan R2、R9） |
| `longitude` | `float \| null`，`−180 ≤ x ≤ 180` | 否 | 超出範圍或非有限數（含 `NaN`／`±inf`）→ `CAL_LONGITUDE_INVALID` |
| `date_uncertain` | `bool`（非空），預設 `false` | 否 | `true` 代表等級 F → `CAL_INSUFFICIENT_INPUT` |
| `settings` | `CalendarRuleSettingsInput \| null`（部分欄位） | 否 | 見 §1.3；未提供或為 `null` 的欄位採預設 |

- **選填欄位 `null` 與省略同義**（2026-12-16，plan R3-01／R3-10，SPEC-001／SPEC-010）：所有選填輸入欄位（包含 `BirthMomentInput`、日期部分欄位、`ShichenTime.zi_part`、`CalendarRuleSettingsInput` 各欄及公農曆轉換的 `timezone`／`settings`）於領域層一律視 `null`（`None`）與省略同義；僅 `date_uncertain` 維持非空 `bool`（預設 `false`）。
- **嚴格型別防呆**（plan R3-10，SPEC-010）：Python 介面所有整數與數值欄位 `MUST` 顯式拒絕將 `bool` 當作 `int`（或 `float`）傳入（因 Python `isinstance(True, int)` 為 `True`）；`gregorian_to_lunar` 接收字串時須嚴格符合 `^\d{4}-\d{2}-\d{2}$`（拒絕 `YYYYMMDD` 與 ISO 週日期）。
- **農曆輸入的日期語意**（OD-09 已核准）：`lunar_date` 代表出生當地的**民用日期**（鐘錶日期）對應的農曆日期，不是晚子時進位後的日期。換算後走與公曆輸入相同的路徑（FR-005）。
- **支援範圍**：公曆輸入日期（或農曆換算後的公曆日期）`MUST` 落在 `1900-01-01`～`2100-12-31`，否則 `CAL_YEAR_OUT_OF_RANGE`。晚子時進位或真太陽時校正後落到 1899-12-31 或 2101-01-01 屬合法（spec Assumptions 的緩衝年）。
- **錯誤優先序**：見 research R-10（含出生時刻查詢與公農曆轉換端點之完整優先序），一次只回一個錯誤。

### 2.2 `DataQualityGrade`（FR-021）

| 等級 | 判定 |
|---|---|
| `A` | 日期完整（公曆，或可唯一換算的農曆）＋`time.precision=minute`＋時區 |
| `B` | 日期完整＋`time.precision=shichen`（子時已指明早／晚）＋時區 |
| `C` | 公曆日期完整＋`time.precision=unknown`＋時區 |
| `D` | 農曆日期完整＋`time.precision=unknown`＋時區 |
| `E`、`F` | 日期不完整（公曆缺月或缺日；農曆缺月、缺日或缺閏月標記），或 `date_uncertain=true` → 不受理，`CAL_INSUFFICIENT_INPUT` |

### 2.3 `NormalizedMoment`（正規化時刻）

形狀與 openapi `NormalizedMoment` 完全一致（openapi 為單一真相來源；2026-12-15 對齊，T001 審查 SPEC-007，plan R7）：以 `kind` 區分等級 A 的單一時刻（`instant`）與等級 B／C／D 的窗口（`window`），不另設 `MomentWindow` 實體。

| 欄位 | `kind = instant`（等級 A） | `kind = window`（等級 B／C／D） |
|---|---|---|
| `kind` | `instant` | `window` |
| `clock_local` | 輸入的鐘錶時刻（含偏移），例：`1979-08-15T07:30:00+09:00` | `null` |
| `instant_utc` | 絕對時刻 | `null` |
| `window_start_utc` | `null` | 窗口時刻集合的最早時刻 |
| `window_end_utc` | `null` | 窗口時刻集合最晚時刻的上界（不含） |
| `local_standard` | `instant_utc + standard_offset`（FR-003） | `null`（窗口內每個時刻仍逐一換成標準時刻用於判定，見下方「窗口的標準時刻判定」；等級 B 的時辰判定見 §2.8 `judgment_basis = local_standard_window` 與 `HOUR_AMBIGUOUS_UNDER_DST`） |
| `utc_offset` | 當時生效的總偏移（含 DST） | 窗口起點（`window_start_utc`）的總偏移 |
| `standard_offset` | `dst() > 0` 時為 `utc_offset − dst`；否則（含負 DST）為 `utc_offset` | 窗口起點的標準偏移 |
| `is_dst` | 是否處於正向夏令時間（`dst() > 0`） | 窗口起點是否處於正向夏令時間（窗口任一部分 `dst() > 0` 時另以 `DST_IN_EFFECT` 旗標表示，§1.4） |
| `occurrence` | 重複時刻時實際採用的 `first`／`second`；其他情況為 `null` | `null`（不適用） |
| `tzdb_version` | 例：`2026f` | 同左 |

DST 量（`utc_offset − standard_offset`）不另設欄位，由兩個偏移相減得出。

**負 DST 規則**（2026-12-16 核准，plan R3-06，SPEC-006；research R-11）：當 IANA tzdb 回傳負夏令時間（`dst() < timedelta(0)`，例如 `Europe/Dublin` 冬季 GMT `+00:00` 標記為 `dst = -1h`）時，一律視為標準時間：`is_dst = False`、`standard_offset = utcoffset`（與 `dst() == 0` 或 `None` 相同），不將鐘錶時間往前撥快，也不觸發 `DST_IN_EFFECT` 或 `DATE_AMBIGUOUS_UNDER_DST`。僅 `dst() > timedelta(0)` 時視為夏令時間（`is_dst = True`、`standard_offset = utcoffset - dst`）。

**窗口的定義**（T001 審查 SPEC-002；專案負責人 2026-12-15 核准，plan R2；spec FR-022；research R-11）：窗口是「當地鐘錶讀數落在窗口（時辰 `[開始整點, 結束整點)` 或整個民用日）內的所有真實時刻」的集合。夏令時間開始或偏移變更時被跳過的鐘錶分鐘不產生時刻（排除）；重複的鐘錶分鐘產生兩個時刻（都納入）。窗口計算 `MUST NOT` 拋出 `CAL_AMBIGUOUS_LOCAL_TIME`；只有集合為空時拋出 `CAL_NONEXISTENT_LOCAL_TIME`（`details` 同 FR-004）。例：`Asia/Taipei` 等級 C「1979-07-01」窗口為 UTC 1979-06-30 16:00～1979-07-01 15:00（00:00–00:59 不存在）；等級 B「1979-09-30 晚子時」窗口為 UTC 1979-09-30 14:00～16:00（23:00–23:59 兩次都納入，換成標準時刻為 22:00～24:00，跨兩個時辰 → `HOUR_AMBIGUOUS_UNDER_DST`）；等級 B「1979-07-01 早子時」集合為空 → `CAL_NONEXISTENT_LOCAL_TIME`。

**窗口的標準時刻判定**（第 2 輪審查 SPEC-R2-001；專案負責人 2026-12-15 核准，plan R12；spec FR-022；research R-11）：窗口的每個實際時刻 t 換成當地標準時刻 `s(t) = t + standard_offset(t)`，時辰、判定用日期 `j(t)` 與有效日期 `e(t)` 都依 `s(t)` 與晚子時設定判定（§2.14 的日期規則）。例：`Asia/Taipei` 1979-08-15 等級 C 的集合 UTC `[1979-08-14T15:00Z, 1979-08-15T15:00Z)`，標準時刻 08-14 23:00～08-15 22:59；同日等級 B 鐘錶早子時的標準時刻為 08-14 23:00–23:59（前一日晚子時），鐘錶晚子時為 08-15 22:00–22:59（亥時）。

**已知限制：窗口的對外表示**（第 2 輪審查 SPEC-R2-003；plan R14；spec Assumptions「窗口的對外表示」）：`window_start_utc`／`window_end_utc` 只是集合的界，`utc_offset`／`standard_offset`／`is_dst` 只代表窗口起點。
- 窗口跨標準偏移變更時，終段偏移不出現在回應中，`window_end_utc − window_start_utc` 也不等於名目長度。例：`Asia/Taipei` 1945-09-21 等級 C 的集合 UTC `[1945-09-20T15:00Z, 1945-09-21T16:00Z)`（25 小時；前段 +09:00、後段 +08:00，兩段都不是 DST），回應只顯示 +09:00。
- 集合不連續時，起訖界之間的空洞不屬窗口。例：`America/St_Johns` 2010-11-07 等級 C 的集合為 `[11-07T02:30Z, 02:31Z) ∪ [11-07T03:30Z, 11-08T03:30Z)`，回應的界為 `[11-07T02:30Z, 11-08T03:30Z)`，中間 59 分鐘屬 11-06 的鐘錶讀數。
- 實作 `MUST` 以完整集合判定（候選、限制說明、旗標、日期），`MUST NOT` 以界之間的全部時刻代替。

### 2.4 `TrueSolarTimeCorrection`（FR-024–FR-026）

| 欄位 | 說明 |
|---|---|
| `applied` | bool |
| `not_applied_reason` | `null` 或 `PRECISION_INSUFFICIENT`（等級 B／C／D 啟用時） |
| `longitude` | 經度（有提供時保留原提供值，未提供時為 `null`） |
| `longitude_correction_seconds` | `raw_diff_s = round(longitude * 240) - standard_offset_seconds`；`longitude_correction_seconds = ((raw_diff_s + 43200) % 86400) - 43200`（對 24 小時取最接近零的同餘差；例：台北 121.6 → +384 s ≈ +6.4 分鐘；`Pacific/Apia` `lon = -171.75`, `+13:00` → −1620 s = −27.0 分鐘；2026-12-16 修正，plan R3-05，SPEC-005） |
| `equation_of_time_seconds` | 該絕對時刻的均時差（整數秒，四捨五入） |
| `total_correction_seconds` | 上兩者之和（`longitude_correction_seconds + equation_of_time_seconds`） |
| `*_minutes` | 上列三者以分鐘表示（小數 1 位），供展示 |
| `corrected_local` | `local_standard + timedelta(seconds=longitude_correction_seconds + equation_of_time_seconds)` 得到的「判定用時刻」（無時區的當地時刻） |

**FR-025 換日線與 DST 等價性**（2026-12-16 修正，plan R3-05，SPEC-005）：上述同餘差公式解決國際換日線周邊（`UTC+13`／`+14` 或 `+12:45` 配西經，如 `Pacific/Apia`、`Pacific/Tongatapu`、`Pacific/Kiritimati`、`Pacific/Chatham`）偏移約 −24 小時導致日期與日柱錯一日的缺陷；對所有常規時區（`|standard_offset| ≤ 12h` 且與經度位於換日線同側）與 `instant_utc + round(longitude * 240) s + EoT` 完全等價。因以已扣除夏令時間的 `local_standard` 為基準，DST 的一小時同樣不會被重複計入或遺漏。

**未套用時的各欄位值**（2026-12-16 補齊，plan R3-10，SPEC-010）：

| 情境 | `applied` | `not_applied_reason` | `longitude` | `*_seconds`、`*_minutes`、`corrected_local` |
|---|---|---|---|---|
| `true_solar_time = off`（未提供經度） | `False` | `None` | `None` | 皆為 `None` |
| `true_solar_time = off` 但提供 `longitude`（US5 #6） | `False` | `None` | 填入原提供經度 | 皆為 `None` |
| 等級 B／C／D 且 `true_solar_time = on` | `False` | `"PRECISION_INSUFFICIENT"` | 保留提供值（未提供為 `None`） | 皆為 `None` |

### 2.5 `SolarTerm`（節氣）

| 欄位 | 說明 |
|---|---|
| `code` | §1.1 |
| `kind` | `jie` \| `zhongqi` |
| `longitude_deg` | 0–345，15 的倍數 |
| `instant_utc` | 交接時刻，四捨五入到分鐘（對外與比較用，FR-006） |
| `instant_utc_exact` | 內部用的精確時刻（秒以下），只供農曆編排，不對外輸出 |

驗證規則：同一公曆年 24 個，依時間嚴格遞增；相鄰兩個的間隔落在 14–16.5 天之間（防呆斷言）。

### 2.6 `JieInterval`（節區間，FR-007）

| 欄位 | 說明 |
|---|---|
| `start_jie` | `SolarTerm`（kind=jie），`start_jie.instant_utc ≤ t` |
| `end_jie` | 下一個「節」，`t < end_jie.instant_utc` |
| `month_branch` | `start_jie` 對應的月支（§1.1） |
| `zhongqi` | 區間內的中氣（`SolarTerm`） |

不變條件：中氣永遠不改變節區間；立春同時切換年界（立春界）與寅月（FR-008）。

### 2.7 `GanZhi`（干支）

| 欄位 | 說明 |
|---|---|
| `stem` | 0–9 |
| `branch` | 0–11 |
| `index` | 0–59 |

不變條件：`index % 10 == stem` 且 `index % 12 == branch`。

推算規則：

- **年（立春界）**：`index = (Y_lichun − 4) mod 60`，`Y_lichun` 是「已過立春」的公曆年份。驗證：1984 立春後為甲子（0），2024 立春後為甲辰（40）。
- **年（農曆年界）**：`index = (Y_lunar − 4) mod 60`，`Y_lunar` 是有效農曆日期所屬的農曆年。
- **月**：月支取 `JieInterval.month_branch`。寅月干依五虎遁由**立春界年干**推得：甲己 → 丙（2）、乙庚 → 戊（4）、丙辛 → 庚（6）、丁壬 → 壬（8）、戊癸 → 甲（0），再依月支順推：`month_stem = (yin_stem + (month_branch − 2) mod 12) mod 10`。
- **日**：`index = (effective_date − 1949-10-01).days mod 60`（FR-017；驗證 2000-01-01 → 54 戊午）。
- **時**：時支取 `ShichenResult.branch`。子時干依五鼠遁由「依據日干」推得：甲己 → 甲（0）、乙庚 → 丙（2）、丙辛 → 戊（4）、丁壬 → 庚（6）、戊癸 → 壬（8），再加時支序：`hour_stem = (zi_stem + branch) mod 10`。

### 2.8 `ShichenResult`（時辰判定，FR-018、FR-019）

| 欄位 | 說明 |
|---|---|
| `code` | §1.2 |
| `branch` | 0–11 |
| `zi_part` | `early` \| `late` \| `null` |
| `judgment_basis` | `local_standard`（等級 A）\| `true_solar_time`（等級 A 啟用真太陽時）\| `local_standard_window`（等級 B：鐘錶時辰換成當地標準時刻窗口後判定；DST 期間可能與輸入的時辰不同，例如鐘錶早子時判定為前一日晚子時、鐘錶晚子時判定為亥時。原名 `clock_shichen_input`，2026-12-15 改名，SPEC-R2-001） |
| `judgment_local` | 判定用時刻（等級 B 為 `null`） |
| `judgment_date` | 判定用當地日期（原始） |
| `late_zi_advanced` | bool：是否因晚子時進一日 |
| `effective_date` | 套用晚子時規則後的有效日期（日柱、有效農曆日期、農曆年界都用它） |
| `hour_stem_basis_day` | 實際用來推時干的日期（依 `late_zi_hour_stem_basis` 決定） |

晚子時時干依據的語意（spec Clarifications）：

| `late_zi_day` | `late_zi_hour_stem_basis` | 日柱用 | 時干依據日 |
|---|---|---|---|
| `advance` | `follow_day_pillar` | 次日 | 次日 |
| `no_advance` | `follow_day_pillar` | 當日 | 當日 |
| 任意 | `next_day` | 依 `late_zi_day` | 次日 |
| 任意 | `original_day` | 依 `late_zi_day` | 當日 |

非晚子時的時辰，時干依據日一律等於 `effective_date`（也就是 `judgment_date`）。

### 2.9 `LunarDate`、`LunarMonth`、`LunarYearInfo`、`LunarConversion`（FR-010–FR-014）

`LunarDate`

| 欄位 | 說明 |
|---|---|
| `lunar_year` | 農曆年（正月初一所在的公曆年編號） |
| `month` | 1–12 |
| `is_leap_month` | bool |
| `day` | 1–30 |
| `table_basis` | `utc_plus_8` |
| `year_ganzhi` | `GanZhi`，`(lunar_year − 4) mod 60` |

`LunarMonth`：`{month, is_leap_month, start_date, days (29|30), source: "astronomical"|"authority_override"}`

`LunarYearInfo`：`{lunar_year, first_day_date（正月初一）, leap_month: int|null, months: [LunarMonth]（12 或 13 個）, table_basis, rule: RuleManifest}`（`rule` 為必填，與 openapi `LunarYearInfo` 一致；巢狀在 `LunarConversion` 內時同樣帶 `rule`）

`LunarConversion`（公農曆互轉的回傳；對應 openapi `LunarConversionResult`，2026-12-15 補正）：

| 欄位 | 說明 |
|---|---|
| `gregorian_date` | 民用公曆日期 |
| `lunar_date` | `LunarDate` |
| `lunar_year_info` | `LunarYearInfo`（該農曆年的正月初一、閏月與各月大小，FR-011） |
| `boundary_flags` | `[BoundaryFlag]`，只可能含 `LEAP_MONTH`、`LOCAL_LUNAR_TABLE_MAY_DIFFER`（`affected_fields` 見 §1.4 固定對照表） |
| `rule` | `RuleManifest` |

`gregorian_to_lunar` 與 `lunar_to_gregorian` 都回傳 `LunarConversion`：前者由 `gregorian_date` 求 `lunar_date`，後者反之，回傳形狀相同。

驗證規則：

- 月首日期嚴格遞增；`days ∈ {29, 30}`；一年 12 或 13 個月；閏年恰好一個閏月。
- 公曆 → 農曆：對任一支援日期是全函數。
- 農曆 → 公曆：合法時是單射；不存在時 → `CAL_INVALID_LUNAR_DATE`。
- 往返一致：`to_lunar(to_gregorian(L)) == L`；`to_gregorian(to_lunar(d)) == d`。
- `source = authority_override` 的月份來自版本化覆寫表（須 OD-03／OD-04 核准）。

### 2.10 `BoundaryFlag`（FR-023）

`{code: BoundaryFlagCode, affected_fields: [str]（非空）, distance_minutes: int|null, reference_instant_utc: str|null, related_setting: str|null, note_code: str|null}`

`affected_fields` 使用回傳物件（`CalendarResult` 或 `LunarConversion`）的欄位路徑名稱，巢狀欄位以 `.` 連接，例如 `"month_pillar"`、`"year_pillar"`、`"day_pillar"`、`"hour_pillar"`、`"shichen"`、`"effective_date"`、`"lunar_date_effective"`、`"moment.local_standard"`、`"year_pillar_by_boundary.lunar_new_year"`。

### 2.11 `CandidateSet`（等級 B／C／D 的候選，FR-022）

`{condition: "before_transition"|"after_transition", transition: {term_code, instant_utc}, year_pillar: GanZhi|null, year_pillar_by_boundary: {lichun, lunar_new_year}, month_pillar: GanZhi}`

只在候選窗口內跨過「節」交接時出現，而且一定是兩組並列；`MUST NOT` 選其中一組當答案。

### 2.12 `Evidence`（可核對的中間值，FR-028）

為消除與頂層結果的重複欄位（2026-12-16 精簡，plan R3-02／R3-14，SPEC-002／SPEC-014），本物件僅保留以下 5 個不重複欄位（全部列入回應 `required`，不可唯一判定時顯式為 `null`）；其餘 FR-028 中間值分別直接位於 `CalendarResult.jie_interval`（節區間）、`CalendarResult.moment`（`utc_offset`、`standard_offset`、`is_dst`）與 `CalendarResult.true_solar_time`（真太陽時校正明細）。

| 欄位 | 說明 |
|---|---|
| `lichun_instant_utc` | `InstantUtc \| null`：決定年界的那一個立春（「該年立春」）；不可唯一判定時為 `null`。「該年立春」＝絕對時刻換算為 UTC+8 後的公曆年份之立春（與 `lunar_table_basis = utc_plus_8` 一致；不受輸入時區影響，FR-009；專案負責人 2026-12-17 核准） |
| `lunar_new_year_date` | `date \| null`：有效農曆日期所屬農曆年的正月初一；農曆年界不可唯一判定時為 `null` |
| `late_zi_advanced` | `bool \| null`：是否因晚子時進一日；等級 B／C／D 窗口換成當地標準時刻後同時包含進位與未進位時段（不可唯一判定）時為 `null` |
| `lunar_month_source` | `astronomical` \| `authority_override` \| `null`：有效農曆月份來源；等級 B／C／D 窗口因 DST 使有效農曆月不唯一時為 `null` |
| `day_pillar_anchor` | 固定 `{"date":"1949-10-01","index":0}`（openapi `DayPillarAnchor`） |

### 2.13 `RuleManifest`（隨結果回傳，FR-027、FR-030）

`{calendar_rule_version: "1.0.0", version_summary_code, sensitivity_window_minutes: 30, tzdb_version, ephemeris: {name: "DE440s", sha256}, astronomy_engine: "skyfield 1.55", time_scale_policy: "UT1<1972|UTC|UTC_FROZEN_TAI-37", lunar_override_table_version}`

`version_summary_code` 格式見 research R-07。

### 2.14 `CalendarResult`（曆法結果）

| 欄位 | 說明 |
|---|---|
| `input_calendar` | `gregorian` \| `lunar` |
| `original_lunar_input` | 農曆輸入時的原始值（FR-005）；否則 `null` |
| `data_quality_grade` | `A`–`D` |
| `is_partial` | 等級 B／C／D 有欄位不可判定時為 `true` |
| `undetermined_fields` | 例：`["hour_pillar","shichen"]` |
| `moment` | `NormalizedMoment`（等級 A 為 `kind = instant`，等級 B／C／D 為 `kind = window`，§2.3） |
| `true_solar_time` | `TrueSolarTimeCorrection` |
| `shichen` | `ShichenResult` 或 `null` |
| `jie_interval` | `JieInterval` 或 `null`（有候選時） |
| `is_after_lichun` | bool 或 `null`：絕對時刻是否已達「該年立春」（`t ≥` 立春的 `instant_utc` 整分，§2.5）。「該年立春」＝絕對時刻換算為 UTC+8 後的公曆年份之立春（與 `lunar_table_basis = utc_plus_8` 一致；不受輸入時區影響，FR-009；專案負責人 2026-12-17 核准），即 `evidence.lichun_instant_utc` 的同一個立春。等級 B／C／D 的窗口跨過 UTC+8 元旦（UTC+8 以西時區的 12-31／01-01）時，「該年立春」不唯一，本欄與 `evidence.lichun_instant_utc` 為 `null` 並列入 `undetermined_fields`，不另附限制說明代碼；年柱不受影響（專案負責人 2026-12-17 核准） |
| `year_pillar` | 依採用的年界（`settings_applied.year_boundary`）。非立春的其餘 11 個「節」交接日時，若採用年界的年柱唯一不變，頂層 `year_pillar` 與 `year_pillar_by_boundary` 照常回傳唯一值；僅跨立春（立春界）或因 DST 使農曆年界不唯一時為 `null`（2026-12-16 修正，plan R3-07，SPEC-007） |
| `year_pillar_by_boundary` | `{lichun: GanZhi\|null, lunar_new_year: GanZhi\|null}`（FR-015，兩者都列） |
| `month_pillar`、`day_pillar`、`hour_pillar` | `GanZhi` 或 `null` |
| `judgment_date`、`effective_date` | 原判定用當地日期、有效日期；等級 B／C／D 不唯一時為 `null`（見下方「等級 B／C／D 的日期規則」；2026-12-15 起契約允許 `null`，SPEC-R2-001） |
| `lunar_date_original`、`lunar_date_effective` | `LunarDate`（FR-019）或 `null`（對應日期不唯一時） |
| `candidates` | `[CandidateSet]`（0 或 2 個） |
| `boundary_flags` | `[BoundaryFlag]` |
| `limitations` | `[{code: LimitationCode, affected_fields: [str]}]` |
| `evidence` | `Evidence` |
| `settings_applied` | 完整的 `CalendarRuleSettings`（含預設值） |
| `rule` | `RuleManifest` |

**等級 B／C／D 的日期規則**（第 2 輪審查 SPEC-R2-001；專案負責人 2026-12-15 核准，plan R12；規範依據為 spec FR-022）：

1. 依 §2.3「窗口的標準時刻判定」，對窗口的每個實際時刻求 `j(t)`（`s(t)` 的日期）與 `e(t)`（套用 `late_zi_day`：`s(t)` 屬晚子時且 `advance` 時為次日，否則為 `s(t)` 的日期）。
2. 等級 C、D 的慣例：`s(t) ∈ [D 23:00, D+1 00:00)`（D 為輸入的民用日期，農曆輸入為換算後的公曆民用日期）時 `e(t) = D`；`advance` 且這一段非空時加 `LATE_ZI_ADVANCE_POSSIBLE`。等級 B 不適用此慣例。
3. `{j(t)}` 唯一 ⇒ `judgment_date`、`lunar_date_original` 有值；否則兩者為 `null`。`{e(t)}` 唯一 ⇒ `effective_date`、`day_pillar`、`lunar_date_effective`、農曆年界年柱有值；否則這些欄位為 `null`。但各欄位若在所有候選日期上值都相同（例如兩個候選日期屬同一農曆年時的農曆年界年柱），仍可回傳。
4. 有任何欄位因第 3 點為 `null` 時，列入 `undetermined_fields`、`is_partial = true`，並加 `DATE_AMBIGUOUS_UNDER_DST`（`affected_fields` 同列這些欄位）。不產生日柱候選。
5. 字面例（`Asia/Taipei`，推導見 tasks T115–T118）：1979-08-15 等級 C `advance` → `effective_date = 1979-08-15`、日柱甲寅（50）、`judgment_date = null`、`lunar_date_original = null`，不含 `LATE_ZI_ADVANCE_POSSIBLE`；`no_advance` → `judgment_date`、`effective_date`、`day_pillar`、兩個農曆日期都是 `null`。

不變條件：

1. **確定性**（FR-029、SC-004）：同一輸入、設定與 `calendar_rule_version`，序列化結果逐位元組相同。結果**不含**計算時間或 request id（這兩者只出現在 HTTP header）。
2. 錯誤時不產出 `CalendarResult`（FR-031）。
3. 不含藏干、十神、納音、長生、大運或任何紫微欄位（FR-020）。

## 3. 計算流程（狀態轉換）

`CalendarService.resolve_birth_moment(input)` 為純函式管線，沒有持久狀態：

```text
輸入驗證與等級判定（§2.2；語法階段先檢公農曆月日範圍；錯誤依 R-10 優先序，一次只回一個）
  → 輸入年份支援範圍檢查（公曆 1900–2100、農曆 1899–2100 → CAL_YEAR_OUT_OF_RANGE）
  → [農曆輸入] 農曆月表存在性驗證與換算公曆民用日期（不存在 → CAL_INVALID_LUNAR_DATE；換算後公曆不在 1900-01-01–2100-12-31 → CAL_YEAR_OUT_OF_RANGE）
  → 經度檢查（CAL_LONGITUDE_INVALID；等級 A 且 TST=on 而缺經度：CAL_LONGITUDE_REQUIRED）
  → 時區解析：
      等級 A：鐘錶時刻 → 絕對時刻（失敗：CAL_NONEXISTENT_LOCAL_TIME／CAL_AMBIGUOUS_LOCAL_TIME）
      等級 B／C／D：鐘錶窗口 → 實際時刻集合（§2.3；跳過的分鐘排除、重複的分鐘都納入；只有集合為空時失敗：CAL_NONEXISTENT_LOCAL_TIME）
  → 當地標準時刻（FR-003；等級 B／C／D 為集合內每個時刻的標準時刻，§2.3）
  → [等級 A 且 TST=on] 真太陽時校正（經度已於前面驗證）
  → 時辰判定與晚子時 → effective_date（等級 B／C／D 依 §2.14「日期規則」，不唯一時為 null＋DATE_AMBIGUOUS_UNDER_DST）
  → 節氣：節區間、立春前後（以 instant_utc）
  → 干支：年（兩種年界）、月、日、時
  → 農曆：原始與有效日期（以 effective_date 查東八區表）
  → 旗標（反事實重算）、限制說明、候選
  → 組裝 CalendarResult＋RuleManifest
```

錯誤優先序以 research R-10 為唯一真相；上面的管線順序與 R-10 一致（經度錯誤先於時區解析錯誤，2026-12-15 對齊，T001 審查 SPEC-008，plan R8）。實作 `MAY` 調整步驟的內部順序，但多重錯誤時回傳的錯誤 `MUST` 與 R-10 相同。

其他入口（同一 service）：

- `solar_terms(year)` → `[SolarTerm] × 24`
- `gregorian_to_lunar(d: date | str, settings?, timezone?)` → `LunarConversion`（含 `LunarDate`、`LunarYearInfo`、旗標與 `rule`）
- `lunar_to_gregorian(lunar_date, settings?, timezone?)` → `LunarConversion`（`gregorian_date` 為換算結果）
- `lunar_year_info(lunar_year)` → `LunarYearInfo`（含 `rule`）

詳見 [contracts/python-interface.md](./contracts/python-interface.md)。

## 4. 錯誤模型

`CalendarError(code: CalendarErrorCode, details: Mapping[str, str | int | bool | list])`：領域例外，由 API 層轉成 HTTP 錯誤格式（research R-10）。`details` 只可放白名單欄位（偏移、欄位名稱、允許值清單），`MUST NOT` 放任何輸入值或由輸入推得的日期時刻（FR-032）。

- **欄位名稱也不回顯使用者可控字串**（2026-12-15 補正，spec FR-032）：`details.field` 只能是已知欄位名稱或固定代碼 `"<unknown>"`（未知欄位名稱時，見 §1.3）；HTTP 層 `API_REQUEST_MALFORMED` 的 `details.fields` 中，每個路徑段只能是契約已知的欄位名稱、已知的 discriminator 值或陣列索引，其他路徑段一律以 `"<unknown>"` 取代（research R-10）。
