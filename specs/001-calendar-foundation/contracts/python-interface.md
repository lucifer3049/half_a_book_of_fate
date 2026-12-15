# 程式內介面契約：`hbof.calendar`（FR-033）

**Feature**: `001-calendar-foundation` | **Date**: 2026-12-14 | **Data Model**: [../data-model.md](../data-model.md) | **HTTP 契約**: [openapi.json](./openapi.json)

本文件定義同一後端內的排盤模組（`002` 八字、後續的紫微）直接呼叫曆法層的介面。曆法能力**只有一份實作**（憲法 VIII）：HTTP router 與其他模組都呼叫同一個 `CalendarService`（FR-034）。本文只列出公開簽章與行為約定，不含實作。

## 1. 匯入邊界

```python
from hbof.calendar import (
    CalendarService,          # 唯一入口
    build_calendar_service,   # 組裝函式（載入星曆、tzdata，驗證 checksum）
    # 輸入模型
    BirthMomentInput, GregorianDateParts, LunarDateParts, LunarDateInput,
    MinuteTime, ShichenTime, UnknownTime, CalendarRuleSettingsInput,
    # 輸出模型
    CalendarResult, SolarTerm, LunarDate, LunarYearInfo, LunarConversion, GanZhi, BoundaryFlag,
    # 列舉與錯誤
    YearBoundary, LateZiDay, LateZiHourStemBasis, TrueSolarTime, LunarTableBasis,
    CalendarError, CalendarErrorCode,
    CALENDAR_RULE_VERSION,
)
```

- `BirthMomentInput.lunar_date` 為 `LunarDateParts`（只有 `year` 必填，缺月、日或閏月標記時 `resolve_birth_moment` 拋 `INSUFFICIENT_INPUT`）；`lunar_to_gregorian` 的參數為四欄必填的 `LunarDateInput`（對應 openapi 同名 schema；2026-12-15，plan R9）。
- 其他模組 `MUST` 只從 `hbof.calendar` 匯入，`MUST NOT` 匯入 `hbof.calendar.domain`、`.astronomy`、`.timezone` 等內部子模組（以 Ruff `TID251` banned-api 規則或 import 檢查測試強制）。
- `hbof.calendar` 不依賴 FastAPI；FastAPI router 位於 `hbof.calendar.api`，只由 `hbof.main` 掛載。

## 2. 組裝

```python
def build_calendar_service(
    *,
    ephemeris_path: Path,          # 指向已下載的 de440s.bsp
    expected_sha256: str,          # 來自 ephemeris_manifest.json
    lunar_overrides_path: Path | None = None,  # 預設為套件內建、版本化的覆寫表
) -> CalendarService: ...
```

- 啟動時驗證星曆 SHA-256；不符時拋出 `EphemerisIntegrityError`，應用程式 `MUST` 拒絕啟動。
- 永不連網：Skyfield timescale 使用內建表；星曆只從本機路徑讀取。
- 回傳的 service 是不可變物件，可安全地在多個請求間共用；內部的年度快取是純函式的記憶化。

## 3. `CalendarService` 方法

```python
class CalendarService:
    @property
    def rule_version(self) -> str: ...                         # 例："1.0.0"

    def resolve_birth_moment(self, inp: BirthMomentInput) -> CalendarResult: ...
    def solar_terms(self, year: int) -> tuple[SolarTerm, ...]: ...   # 依時間排序的 24 個
    def gregorian_to_lunar(
        self, d: date, *, settings: CalendarRuleSettingsInput | None = None,
        timezone: str | None = None,
    ) -> LunarConversion: ...
    def lunar_to_gregorian(
        self, ld: LunarDateInput, *, settings: CalendarRuleSettingsInput | None = None,
        timezone: str | None = None,
    ) -> LunarConversion: ...
    def lunar_year_info(self, lunar_year: int) -> LunarYearInfo: ...
```

| 方法 | 對應需求 | 可能拋出的 `CalendarErrorCode` |
|---|---|---|
| `resolve_birth_moment` | FR-001–FR-005、FR-007–FR-010、FR-015–FR-028 | `TIMEZONE_MISSING`、`TIMEZONE_INVALID`、`INVALID_DATETIME`、`YEAR_OUT_OF_RANGE`、`NONEXISTENT_LOCAL_TIME`、`AMBIGUOUS_LOCAL_TIME`、`INVALID_LUNAR_DATE`、`UNKNOWN_RULE_SETTING`、`LONGITUDE_REQUIRED`、`LONGITUDE_INVALID`、`ZI_HOUR_UNSPECIFIED`、`INSUFFICIENT_INPUT` |
| `solar_terms` | FR-006 | `YEAR_OUT_OF_RANGE`（1900–2100 以外） |
| `gregorian_to_lunar` | FR-010、FR-011、FR-014 | `INVALID_DATETIME`、`YEAR_OUT_OF_RANGE`、`UNKNOWN_RULE_SETTING`、`TIMEZONE_INVALID` |
| `lunar_to_gregorian` | FR-010–FR-012、FR-014 | `INVALID_LUNAR_DATE`、`YEAR_OUT_OF_RANGE`、`UNKNOWN_RULE_SETTING`、`TIMEZONE_INVALID` |
| `lunar_year_info` | FR-011 | `YEAR_OUT_OF_RANGE`（1899–2100 以外） |

`CalendarErrorCode` 的值就是 HTTP 錯誤碼字串，例如 `CalendarErrorCode.TIMEZONE_MISSING.value == "CAL_TIMEZONE_MISSING"`。FR-031 共 13 個 `CAL_*` 錯誤碼，其中 12 個屬領域層（即 `CalendarErrorCode` 的全部成員），`CAL_RATE_LIMITED` 屬 HTTP 層；`CAL_RATE_LIMITED` 與 8 個 `API_*` 都不會出現在程式內介面。

`gregorian_to_lunar`、`lunar_to_gregorian` 回傳的 `LunarConversion` 與 `lunar_year_info` 回傳的 `LunarYearInfo`，欄位定義見 data-model §2.9（對應 openapi `LunarConversionResult`、`LunarYearInfo`）。

## 4. 行為約定

1. **純函式與確定性**（FR-029、SC-004）：相同輸入（含設定）在同一 `rule_version` 下回傳相等（`==`）的不可變物件；不讀取系統時鐘、不讀取環境時區（`TZ`）、不使用隨機數。
2. **錯誤即無結果**（FR-031）：拋出 `CalendarError` 時不回傳任何部分結果。等級 B／C／D 的部分結果**不是**錯誤，以 `CalendarResult.is_partial` 表示。
3. **錯誤不含個資**（FR-032）：`CalendarError.details` 只含白名單欄位（偏移、欄位名稱、允許值清單）；欄位名稱只能是已知欄位名稱或固定代碼 `"<unknown>"`，不回顯呼叫端送來的未知欄位名稱（data-model §4）；`str(error)` 只會是錯誤碼與固定訊息。呼叫端記錄日誌時只記 `error.code`。
4. **設定**：`settings=None` 或欄位缺省時採預設（FR-027）。回傳結果的 `settings_applied` 一律為完整設定。**紫微模組 `MUST` 明確傳入自己的設定**（例如 `year_boundary=lunar_new_year`），不得依賴曆法層的預設（憲法 III）。
5. **範圍**：只負責曆法層；`MUST NOT` 期待曆法層提供藏干、十神、納音、長生、大運或紫微欄位（FR-020）。紫微的閏月分界法由紫微模組依 `LunarDate.is_leap_month` 與 `day` 自行處理。
6. **執行緒安全**：service 不可變；年度快取使用 `functools.lru_cache`，在 CPython 下可安全並行讀取。
7. **相容性**：`rule_version` 的 MAJOR 改變代表結果語意可能改變。下游模組 `SHOULD` 在自己的結果 metadata 中保存曆法層的 `rule_version` 與 `version_summary_code`。

## 5. 與 HTTP 層的一致性（SC-010）

- HTTP router 只做三件事：把 Pydantic request 轉成上述輸入模型、呼叫 service、把結果轉成 response schema。
- 整合測試對同一組輸入斷言：`serialize(service.resolve_birth_moment(x)) == http_post("/api/v1/calendar/birth-moment", x).json()`，其他端點同理。

## 6. 使用範例（示意，非實作）

```python
service = build_calendar_service(ephemeris_path=..., expected_sha256=...)

result = service.resolve_birth_moment(
    BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(2024, 2, 10),
        time=MinuteTime(hour=23, minute=30),
        timezone="Asia/Taipei",
    )
)
assert (result.year_pillar.index, result.month_pillar.index,
        result.day_pillar.index, result.hour_pillar.index) == (40, 2, 41, 12)
# 甲辰(40) 丙寅(2) 乙巳(41) 丙子(12)：八字素材 §19 案例 3
```
