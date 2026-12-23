# 程式內介面契約：`hbof.calendar`（FR-033）

**Feature**: `001-calendar-foundation` | **Date**: 2026-12-14（2026-12-16 修訂；2026-12-19 OD-01 修訂） | **Data Model**: [../data-model.md](../data-model.md) | **HTTP 契約**: [openapi.json](./openapi.json)

本文件定義同一後端內的排盤模組（`002` 八字、後續的紫微）直接呼叫曆法層的介面。曆法能力**只有一份實作**（憲法 VIII）：HTTP router 與其他模組都呼叫同一個 `CalendarService`（FR-034）。本文只列出公開簽章與行為約定，不含實作。

## 1. 匯入邊界

```python
from hbof.calendar import (
    CalendarService,          # 唯一入口
    build_calendar_service,   # 組裝函式（載入星曆、tzdata，驗證 checksum）
    # 輸入模型
    BirthMomentInput, GregorianDateParts, LunarDateParts, LunarDateInput,
    MinuteTime, ShichenTime, UnknownTime, CalendarRuleSettingsInput,
    # 輸出模型與子模型
    CalendarResult, NormalizedMoment, TrueSolarTimeCorrection, JieInterval,
    ShichenResult, SolarTerm, LunarDate, LunarMonth, LunarYearInfo,
    LunarConversion, GanZhi, CandidateSet, BoundaryFlag, Limitation,
    Evidence, RuleManifest, CalendarRuleSettings,
    MomentInstant,            # moment_instants 的元素（2026-12-19，OD-01）
    # 干支工具（2026-12-19，OD-01）
    ganzhi_of, year_ganzhi, ganzhi_offset,
    # 列舉與錯誤
    DataQualityGrade, SolarTermCode, ShichenCode,
    BoundaryFlagCode, LimitationCode,
    YearBoundary, LateZiDay, LateZiHourStemBasis, TrueSolarTime, LunarTableBasis,
    CalendarError, CalendarErrorCode, EphemerisIntegrityError,
    CALENDAR_RULE_VERSION,
)
```

- 上列清單同時涵蓋 `build_calendar_service` 可能拋出的 `EphemerisIntegrityError` 以及所有公開方法回傳欄位所使用的子模型與列舉，確保下游模組在 `pyright --strict` 與 Ruff `TID251` 邊界約束下可直接進行完整型別標註與例外捕捉（2026-12-16 補全，plan R3-08，SPEC-008）。
- **2026-12-19 修訂（OD-01，Feature 002 `plan.md` v1.1.0，專案負責人核准）**：增列 `ganzhi_of`、`year_ganzhi`、`ganzhi_offset`、`MomentInstant` 4 個公開名稱（41 → 45），見 §3「OD-01 擴充」。屬向後相容的 Python 介面 MINOR 擴充：既有名稱、簽章與結果不變，`CALENDAR_RULE_VERSION` 維持 `1.0.0`，不新增 HTTP 端點。
- **2026-12-23 修訂（QA-001，專案負責人核准）**：`CALENDAR_RULE_VERSION` 升為 `1.0.1`。標準時偏移改取自 tzdb 原始規則（research R-11），部分時區與期間的結果改變；公開名稱與簽章不變。

- `BirthMomentInput.lunar_date` 為 `LunarDateParts`（只有 `year` 必填，缺月、日或閏月標記時 `resolve_birth_moment` 拋 `INSUFFICIENT_INPUT`）；`lunar_to_gregorian` 的參數為四欄必填的 `LunarDateInput`（對應 openapi 同名 schema；2026-12-15，plan R9）。
- 其他模組 `MUST` 只從 `hbof.calendar` 匯入，`MUST NOT` 匯入 `hbof.calendar.domain`、`.astronomy`、`.timezone`、`.application`、`.data` 等內部子模組（以 Ruff `TID251` banned-api 規則與 import 檢查測試強制；`.application`、`.data` 於 2026-12-17 加入，plan M6）。HTTP 層 `hbof.calendar.api` 只由應用程式工廠 `hbof.main` 掛載；唯一的唯讀匯入例外是 `hbof.bazi.api`（含子模組）匯入 `hbof.calendar.api.schemas`，以便八字回應內嵌的曆法段沿用同一份序列化（2026-12-19，OD-01；Feature 002 research R-01），並共用 `CalendarError` 的錯誤轉換 `calendar_api_error`（2026-12-23 專案負責人核准，Feature 002 CODE-003）。這項例外不涵蓋 `hbof.calendar.api` 套件本身與 `hbof.calendar.api.router`，掛載者仍只有 `hbof.main`。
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
- 回傳的 service 是不可變物件，可安全地在多個請求間共用；內部的年度快取是純函式的記憶化，並以 `threading.Lock` 保護並行冷 miss 與底層 Skyfield 呼叫安全（詳見 §4 第 6 點）。

## 3. `CalendarService` 方法

```python
class CalendarService:
    @property
    def rule_version(self) -> str: ...                         # 例："1.0.1"

    def resolve_birth_moment(self, inp: BirthMomentInput) -> CalendarResult: ...
    def solar_terms(self, year: int) -> tuple[SolarTerm, ...]: ...   # 依時間排序的 24 個
    # settings 型別（2026-12-17，專案負責人核准）：與實作一致，見下方「公農曆轉換的 settings 與 rule」
    def gregorian_to_lunar(
        self,
        d: date | str,
        *,
        settings: CalendarRuleSettingsInput | Mapping[str, object] | None = None,
        timezone: str | None = None,
    ) -> LunarConversion: ...
    def lunar_to_gregorian(
        self,
        ld: LunarDateInput,
        *,
        settings: CalendarRuleSettingsInput | Mapping[str, object] | None = None,
        timezone: str | None = None,
    ) -> LunarConversion: ...
    def lunar_year_info(self, lunar_year: int) -> LunarYearInfo: ...

    # 預設設定的規則清單（2026-12-17，專案負責人核准）：唯讀，不觸發任何天文計算
    def rule_manifest(self) -> RuleManifest: ...

    # 維運方法（2026-12-17，專案負責人核准）：只預先計算年度快取，不回傳結果
    def warm_up(self, years: Iterable[int]) -> None: ...

    # OD-01 擴充（2026-12-19，專案負責人核准）：唯讀，不開 HTTP 端點
    def jie_interval_at(self, instant_utc: datetime) -> JieInterval: ...
    def moment_instants(self, inp: BirthMomentInput) -> tuple[MomentInstant, ...]: ...
```

| 方法 | 對應需求 | 可能拋出的 `CalendarErrorCode` |
|---|---|---|
| `resolve_birth_moment` | FR-001–FR-005、FR-007–FR-010、FR-015–FR-028 | `TIMEZONE_MISSING`、`TIMEZONE_INVALID`、`INVALID_DATETIME`、`YEAR_OUT_OF_RANGE`、`NONEXISTENT_LOCAL_TIME`、`AMBIGUOUS_LOCAL_TIME`、`INVALID_LUNAR_DATE`、`UNKNOWN_RULE_SETTING`、`LONGITUDE_REQUIRED`、`LONGITUDE_INVALID`、`ZI_HOUR_UNSPECIFIED`、`INSUFFICIENT_INPUT` |
| `solar_terms` | FR-006 | `YEAR_OUT_OF_RANGE`（1900–2100 以外） |
| `gregorian_to_lunar` | FR-010、FR-011、FR-014 | `INVALID_DATETIME`、`YEAR_OUT_OF_RANGE`、`UNKNOWN_RULE_SETTING`、`TIMEZONE_INVALID` |
| `lunar_to_gregorian` | FR-010–FR-012、FR-014 | `INVALID_LUNAR_DATE`、`YEAR_OUT_OF_RANGE`、`UNKNOWN_RULE_SETTING`、`TIMEZONE_INVALID` |
| `lunar_year_info` | FR-011 | `YEAR_OUT_OF_RANGE`（1899–2100 以外） |
| `rule_manifest` | FR-027、FR-030（`SolarTermsResponse.rule`） | 無（不拋出 `CalendarError`） |
| `warm_up`（維運） | FR-029、FR-034；plan R3-11（SPEC-011） | `YEAR_OUT_OF_RANGE`（1899–2100 以外，詳見下方說明） |
| `jie_interval_at`（OD-01） | FR-007–FR-009；002 FR-029、FR-039 | 無；naive 或超出 `[1898 小寒, 2101 大雪)` 拋 `ValueError`（詳見下方「OD-01 擴充」） |
| `moment_instants`（OD-01） | FR-001–FR-004、FR-021；002 FR-039 | 與 `resolve_birth_moment` 相同（同一份驗證）；全空窗口為 `NONEXISTENT_LOCAL_TIME` |

`CalendarErrorCode` 的值就是 HTTP 錯誤碼字串，例如 `CalendarErrorCode.TIMEZONE_MISSING.value == "CAL_TIMEZONE_MISSING"`。FR-031 共 13 個 `CAL_*` 錯誤碼，其中 12 個屬領域層（即 `CalendarErrorCode` 的全部成員），`CAL_RATE_LIMITED` 屬 HTTP 層；`CAL_RATE_LIMITED` 與 8 個 `API_*` 都不會出現在程式內介面。

`gregorian_to_lunar`、`lunar_to_gregorian` 回傳的 `LunarConversion` 與 `lunar_year_info` 回傳的 `LunarYearInfo`，欄位定義見 data-model §2.9（對應 openapi `LunarConversionResult`、`LunarYearInfo`）。

- **`gregorian_to_lunar` 日期參數約定**（2026-12-16 修訂，plan R3-08／R3-10，SPEC-008／SPEC-010）：`d` 接受 `datetime.date` 或嚴格 `YYYY-MM-DD` 格式字串（以 `^\d{4}-\d{2}-\d{2}$` 搭配公曆月日檢核，不接受 `YYYYMMDD` 或 ISO 週日期）；非法格式或不存在日期一律由領域層拋出 `CalendarErrorCode.INVALID_DATETIME`（`CAL_INVALID_DATETIME`），HTTP router 直接傳遞字串，不重複實作日期解析驗證。
- **公農曆轉換的 `settings` 與 `rule`**（2026-12-17，專案負責人核准；tasks T136）：
  - `gregorian_to_lunar`、`lunar_to_gregorian` 的 `settings` 型別為 `CalendarRuleSettingsInput | Mapping[str, object] | None`（與 `BirthMomentInput.settings` 相同）。傳入 `Mapping` 時，未知鍵 `MUST` 原樣交給領域層，由領域層拋出 `CalendarErrorCode.UNKNOWN_RULE_SETTING`（`CAL_UNKNOWN_RULE_SETTING`）；HTTP router 也以此路徑把請求中的未知設定鍵交給領域層，不在 router 另行檢核。
  - 合法但與公農曆轉換無關的流派設定（如 `true_solar_time`、`late_zi_day`、`year_boundary`）驗證合法後予以忽略（research R-10）；非法值或未知鍵仍拋出 `CAL_UNKNOWN_RULE_SETTING`。
  - 回傳 `LunarConversion.rule`（及其 `LunarYearInfo.rule`）一律為**預設流派設定**的規則清單，即與 `rule_manifest()` 相等；即使傳入合法的無關設定，`rule` 也不反映這些設定，結果與不帶 `settings` 時完全相等。
- **`rule_manifest()`**（2026-12-17，專案負責人核准）：回傳預設流派設定（`settings=None` 時採用的完整預設，FR-027）對應的 `RuleManifest`（data-model §2.13），供 `GET /api/v1/calendar/solar-terms/{year}` 的 `SolarTermsResponse.rule`（`hbof.calendar.api.router` 以 `serialize_solar_terms(year, terms, service.rule_manifest())` 組裝）。
  - 唯讀：只以建構時記錄的執行期事實（`tzdb_version`、星曆 SHA-256、天文引擎版本、農曆覆寫表版本）與預設設定組裝新的不可變 `RuleManifest`；`MUST NOT` 讀寫年度快取、`MUST NOT` 觸發任何天文計算（不呼叫 events provider），也不讀取系統時鐘或環境時區。
  - 確定性：同一 service 重複呼叫回傳相等（`==`）的物件；與 `resolve_birth_moment` 在預設設定下回傳的 `CalendarResult.rule` 相等。不拋出 `CalendarError`。
  - 執行緒安全：不取任何鎖、不修改任何共享狀態（service 與其事實皆不可變），可與其他方法並行呼叫（§4 第 6 點）。
- **`warm_up(years)` 維運方法**（2026-12-17，專案負責人核准）：供啟動時 `HBOF_WARMUP_YEARS` 使用（`hbof.calendar.api.router.build_service` 在 lifespan 中以 `range(START, END + 1)` 呼叫；設定層已把 `START..END` 限制在 `1900..2100`）。
  - 依 `years` 的迭代順序，對每個年份 `Y` 先預先計算公曆 `Y` 年的 24 節氣快取，再計算農曆 `Y` 年的月表快取（會一併快取公曆 `Y−1`、`Y+1` 年節氣）；回傳 `None`，不產生任何結果物件。
  - 只是純函式的記憶化：`MUST NOT` 改變任何方法的計算結果（呼叫前後、呼叫與否，結果皆相等，§4 第 1 點）。
  - 年份檢核：`bool` 或非 `int` 拋出 `TypeError`（§4 第 8 點）；不在 `1899..2100` 的年份拋出 `CalendarError(CalendarErrorCode.YEAR_OUT_OF_RANGE)`（`CAL_YEAR_OUT_OF_RANGE`）。例外在第一個不合法的年份拋出，之後的年份不處理；之前已完成的年份快取保留（記憶化不影響結果）。邊界細節：`1898` 與 `2101` 在節氣快取範圍 `1898..2101` 內，會先算完該公曆年節氣、再於農曆月表檢核拋出 `CAL_YEAR_OUT_OF_RANGE`；`1898..2101` 以外的年份在任何計算前即拋出。
  - 底層計算失敗（例如星曆 provider 例外）時原樣傳出，不寫入快取，下次請求重新計算。
  - 執行緒安全：與其他方法共用同一組 per-year `threading.Lock` 雙重檢查快取與 provider 鎖（§4 第 6 點），可與請求並行呼叫，同一年度只計算一次。
- **公農曆轉換端點的 `timezone` 約定**（plan R3-10，SPEC-010）：`timezone=None` 代表不帶時區（合法）；空字串 `""`、純空白字串或不在鎖定 `tzdata` 清單內的名稱拋出 `CalendarErrorCode.TIMEZONE_INVALID`（`CAL_TIMEZONE_INVALID`）。

### OD-01 擴充（2026-12-19 修訂，專案負責人核准；Feature 002 `contracts/python-interface.md` §7、research R-02）

Feature 002 需要的三項能力由本層以向後相容的 MINOR 擴充提供（§4 第 9 點）。只新增公開名稱與唯讀方法，既有簽章與結果不變；`CALENDAR_RULE_VERSION` 維持 `1.0.0`（2026-12-23 因 QA-001 經專案負責人核准升為 `1.0.1`，與本次擴充無關），`version_summary_code` 不變，不新增 HTTP 端點（FR-034 端點清單不變）。

**干支工具**（純函式，不受 1900–2100 限制；三者都拒絕把 `bool` 當作 `int`，§4 第 8 點）：

```python
def ganzhi_of(stem: int, branch: int) -> GanZhi: ...   # 陰陽不同或越界拋 ValueError；bool／非 int 拋 TypeError
def year_ganzhi(year: int) -> GanZhi: ...              # (year − 4) mod 60；bool／非 int 拋 TypeError
def ganzhi_offset(gz: GanZhi, steps: int) -> GanZhi: ...  # 甲子序號 (gz.index + steps) mod 60；bool／非 int 拋 TypeError
```

**`jie_interval_at(instant_utc)`**：回傳包含該絕對時刻的「節」區間 `[start_jie, end_jie)`，型別與 `CalendarResult.jie_interval` 相同。

- `start_jie.instant_utc`、`end_jie.instant_utc` 是本層對外、四捨五入到整分鐘的節時刻（FR-007）；歸屬以傳入時刻的完整秒數直接比較（`instant_utc >= term.instant_utc`），不先截到分鐘。
- `instant_utc` 須帶時區；任何時區都先正規化為 UTC，保留秒。
- 支援範圍 `[1898 小寒, 2101 大雪)`（左閉右開，沿用 1898–2101 年度節氣快取）：首界本身可查；末界、末界之後與首界之前，以及 naive 時刻，都拋 `ValueError`（程式錯誤，不是 `CalendarError`）。

**`moment_instants(inp)`**：依絕對時刻遞增列出輸入對應的每個真實分鐘。

```python
@dataclass(frozen=True, slots=True)
class MomentInstant:
    instant_utc: datetime   # 帶時區的 UTC，保留秒（歷史 LMT 偏移可帶非零秒）
    clock_local: datetime   # naive 當地鐘面讀數，秒恆為 0
```

- 等級 A：恰一筆。`instant_utc` 與 `CalendarResult.moment.instant_utc` 相同；`clock_local` 是 `CalendarResult.moment.clock_local` 去掉偏移後的同一個鐘面讀數。
- 等級 B、C、D：依 `clock_window` 的當地 `[start, end)`，逐個 `:00` 整分鐘讀數取所有可往返還原的 UTC 時刻（兩個 fold 都看），依 UTC 遞增排序並去重。被跳過的讀數不出現、不補空洞；重複的讀數（回撥）兩筆都留，`clock_local` 相同、`instant_utc` 不同。`instant_utc` 不截斷、不捨入到整分鐘。
- 筆數上限（兩個 fold 的保守界，只供驗證，不截斷也不補齊）：等級 A 1 筆；等級 B 一般時辰 120 個讀數、至多 240 筆，早子、晚子各 60 個讀數、至多 120 筆；等級 C、D 每日 1,440 個讀數、至多 2,880 筆。
- 錯誤：驗證與 `resolve_birth_moment` 共用同一段程式，錯誤碼與細節相同（含等級 A 的 `AMBIGUOUS_LOCAL_TIME`、`NONEXISTENT_LOCAL_TIME`）；窗口全空時拋 `NONEXISTENT_LOCAL_TIME`。

## 4. 行為約定

1. **純函式與確定性**（FR-029、SC-004）：相同輸入（含設定）在同一 `rule_version` 下回傳相等（`==`）的不可變物件；不讀取系統時鐘、不讀取環境時區（`TZ`）、不使用隨機數。
2. **錯誤即無結果**（FR-031）：拋出 `CalendarError` 時不回傳任何部分結果。等級 B／C／D 的部分結果**不是**錯誤，以 `CalendarResult.is_partial` 表示。
3. **錯誤不含個資**（FR-032）：`CalendarError.details` 只含白名單欄位（偏移、欄位名稱、允許值清單）；欄位名稱只能是已知欄位名稱或固定代碼 `"<unknown>"`，不回顯呼叫端送來的未知欄位名稱（data-model §4）；`str(error)` 只會是錯誤碼與固定訊息。呼叫端記錄日誌時只記 `error.code`。
4. **設定**：`settings=None` 或欄位缺省時採預設（FR-027）。回傳結果的 `settings_applied` 一律為完整設定。**紫微模組 `MUST` 明確傳入自己的設定**（例如 `year_boundary=lunar_new_year`），不得依賴曆法層的預設（憲法 III）。
5. **範圍**：只負責曆法層；`MUST NOT` 期待曆法層提供藏干、十神、納音、長生、大運或紫微欄位（FR-020）。紫微的閏月分界法由紫微模組依 `LunarDate.is_leap_month` 與 `day` 自行處理。
6. **執行緒安全**（2026-12-16 修訂，plan R3-11，SPEC-011）：service 不可變；FastAPI 路由採同步 `def` 在 threadpool 並行執行，避免冷年份求根阻塞 event loop 與 `/healthz`。內部年度快取（節氣與農曆月表）以 `threading.Lock`（per-year 或模組鎖）保護，避免同一年度並行冷 miss 競態並確保底層 Skyfield `Timescale`／`SPK` 呼叫的執行緒安全。
7. **相容性**：`rule_version` 的 MAJOR 改變代表結果語意可能改變。下游模組 `SHOULD` 在自己的結果 metadata 中保存曆法層的 `rule_version` 與 `version_summary_code`。
8. **型別嚴格性（拒絕 `bool` 當作 `int`）**（2026-12-16 補齊，plan R3-10，SPEC-010）：Python 中 `isinstance(True, int)` 為 `True`；本介面所有接收整數或數值的參數與輸入模型欄位（如 `year`、`lunar_year`、`month`、`day`、`hour`、`minute`、`branch`、`longitude`）`MUST` 顯式拒絕將 `bool` 當作 `int`（或 `float`）傳入，不得靜默視為 `0` 或 `1`。
9. **未來擴充備註（SPEC-013）**（2026-12-16，plan R3-13）：Feature 001 維持 YAGNI，不預建未被本 spec 採納的多餘方法。待 Feature 002（八字大運流年，見 `專案素材/ba-zi-kai-fa-zi-liao-gui-ge-shu.md` §15.4，含 > 2100 年干支推算）與 Feature 003（紫微五虎遁宮干，見 `專案素材/zi-wei-dou-shu-kai-fa-gui-ge.md` §3.3）啟動時，輕量干支工具函式將由 `hbof.calendar` 以 MINOR 擴充提供，下游模組不得重複實作干支計算（憲法 VIII）。2026-12-19 起 Feature 002 的部分已依 OD-01 提供（`ganzhi_of`、`year_ganzhi`、`ganzhi_offset`，見 §3「OD-01 擴充」）。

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
