# Contract：八字命盤 Python 程式介面（002-bazi-chart）

**Feature**: `002-bazi-chart` | **Date**: 2026-12-19 | **FR**: FR-053、FR-054 | **Data Model**: [../data-model.md](../data-model.md) | **HTTP**: [openapi.json](./openapi.json)

本文件定義八字模組對其他後端模組（未來的紫微斗數、元辰宮、整合解讀）公開的程式介面。HTTP 端點 `POST /api/v1/bazi/chart` 呼叫的是同一個 `BaziService` 實作（FR-053、FR-054）。第 7 節定義本 Feature 所需的 001 曆法層 Python 介面增補性 MINOR 擴充（Owner Decision OD-01，research R-02；OD-01～OD-05、OD-08 已於 2026-12-19 經專案負責人核准，見 `plan.md` v1.1.0）。

## 1. 匯入邊界

- 公開入口只有套件根 `hbof.bazi`。其他模組 `MUST` 只從 `hbof.bazi` 匯入；`MUST NOT` 匯入 `hbof.bazi.domain.*`、`hbof.bazi.application.*`、`hbof.bazi.api.*` 等內部路徑（僅 `hbof.main` 可匯入 `hbof.bazi.api` 掛載路由）。`hbof.bazi.*` 內部路徑的禁令由 AST 匯入邊界測試（`backend/tests/unit/test_architecture_boundaries.py`）強制執行；Ruff `TID251`（`banned-api`）維持只對 001 內部子模組的禁令，不為 `hbof.bazi.*` 新增 banned-api 項目（與下方 SPEC-005 例外第一點、research R-01、plan 一致；設計定案審查 SPEC-006，2026-12-19 核准）。
- `hbof.bazi` 只依賴 `hbof.calendar` 的公開入口與 `hbof.shared`；`MUST NOT` 匯入 `hbof.calendar.domain.*`、`hbof.calendar.astronomy.*`、`hbof.calendar.timezone.*`、`hbof.calendar.application.*`、`hbof.calendar.data.*`。
- **唯一跨模組 API Schema 例外（SPEC-005）**：僅允許 `hbof.bazi.api` 匯入 `hbof.calendar.api.schemas` 的序列化模型，讓回應中的 `calendar` 區段與 001 `/birth-moment` 輸出完全一致（research R-02）；以及 `CalendarError` 的錯誤轉換 `calendar_api_error`，讓八字端點的曆法錯誤與 001 相同（FR-004；2026-12-23 專案負責人核准，CODE-003）。
  - Ruff `TID251` 維持對 001 內部子模組的禁令，`MUST NOT` 對 `src/hbof/bazi/**` 設定套件層級豁免。涉及匯入者的八字模組邊界由 AST 測試依 R-01 限定，避免同時阻斷套件內部的合法匯入。
  - AST 邊界測試（`backend/tests/unit/test_architecture_boundaries.py`，原僅允許 `hbof.main` 匯入 `hbof.calendar.api`）須同步調整為：只放行 `hbof.bazi.api` → `hbof.calendar.api.schemas`（禁止匯入 `hbof.calendar.api.router` 或 `hbof.calendar.api` 其他符號），`hbof.bazi.domain` 與 `hbof.bazi.application` 嚴格隔離（不得匯入 `hbof.calendar.api.*` 或任何 HTTP／Pydantic 框架），並保留違規匯入 `router`、`domain` 與跨層匯入 `schemas` 的合成反例測試。
- `hbof.bazi` 不讀環境變數、不碰資料庫或網路、不呼叫 LLM；`hbof.bazi.domain` 比照 `hbof.calendar.domain` 接受純淨性 AST 檢查。

`hbof.bazi.__all__`：

```python
__all__ = [
    # service
    "BaziService", "build_bazi_service",
    # input
    "BaziChartInput", "Gender",
    # settings
    "BaziRuleSettings", "BAZI_RULE_VERSION", "BAZI_MATERIAL_VERSION",
    # result
    "BaziChartResult", "BaziChart", "ChartCandidate", "BaziMeta",
    "PillarDetail", "PillarVoid", "HiddenStem", "DayMaster", "DayMasterRoots", "TenGodCounts", "TenGodStatus",
    "FiveElementDistribution", "VoidResult", "Relation", "FuyinMark",
    "ShenshaResult", "ShenshaHit", "SelfSeatFlag",
    "GejuResult", "MonthOrderGeju", "ZaqiCandidate", "CongEvaluation", "HuaqiEvaluation",
    "YinbiCombinationValidation", "DayunTimeline", "QiyunDetail", "ChildhoodRow", "DayunStep",
    "IntRange", "LiunianEntry", "LiunianSegment",
    "AuxiliaryPillars", "AuxiliaryPillar", "ShenGong", "Palaces", "PalaceBasis",  # 第十六輪
    "PalaceCandidates", "TrueSolarTimeComparison",                             # 第十六輪
    "UndeterminedField", "BoundaryFlagExtension", "BaziEvidence",
    # codes
    "TenGod", "QiPosition", "GrowthStage", "NayinCode", "RelationType", "EventType",
    "ShenshaCode", "GejuName", "CongLabel", "HuaqiLabel", "GateState", "PairingGrade",
    "UndeterminedReason", "PartialBasis", "AuxiliaryPillarRule",
    # errors
    "BaziError", "BaziErrorCode",
]
```

所有結果型別皆為 `@dataclass(frozen=True, slots=True)`；所有代碼皆為 `enum.StrEnum`，值與 data-model §1 和 openapi.json 一致。`GanZhi`、`CalendarResult`、`SolarTermCode` 等曆法型別直接沿用 `hbof.calendar` 的公開型別，不重新定義。

## 2. 建構

```python
def build_bazi_service(calendar: CalendarService) -> BaziService: ...
```

- 唯一的建構方式。由組裝層（`main.py` 的 lifespan）以已建好的 001 `CalendarService` 建立，並與曆法服務同生命週期。
- 建構時不做任何計算或 I/O；常數表（藏干、長生、納音、神煞表）為模組層級的不可變常數。

## 3. 方法

```python
class BaziService:
    def chart(self, inp: BaziChartInput) -> BaziChartResult: ...
    def rule_version(self) -> str: ...                    # "1.6.0"（第二十二輪 "1.5.0"、第二十輪 "1.4.0"、第十九輪 "1.3.0"、第十八輪 "1.2.0"、第十六輪 "1.1.0"、更早 "1.0.0"）
    def default_settings(self) -> BaziRuleSettings: ...  # 完整 20 項預設（第十六輪前 15 項、第十八輪前 17 項）
```

### 3.1 `BaziChartInput`

```python
@dataclass(frozen=True, slots=True)
class BaziChartInput:
    moment: BirthMomentInput                         # 001 型別；calendar_settings 放在 moment.settings
    gender: str | None                               # 領域驗證：None → BAZI_GENDER_REQUIRED；非 male/female → BAZI_GENDER_INVALID
    bazi_settings: Mapping[str, object] | None = None  # 未知名稱或值 → BAZI_UNKNOWN_RULE_SETTING
```

- `moment.settings` 為 `None` 或缺欄位時，`BaziService` 補入八字預設（年界 `lichun`、晚子時 `advance`、`follow_day_pillar`、真太陽時 `off`、`utc_plus_8`；FR-003）後再交給曆法層。目前這些值與 001 預設相同，但仍明確傳入，以免 001 日後改預設時八字結果靜默改變。
- `gender` 收 `str | None` 而不是 `Gender`：讓其他模組直接轉交使用者輸入，由領域統一產生 `BAZI_GENDER_*` 錯誤。

### 3.2 `BaziChartResult`

```python
@dataclass(frozen=True, slots=True)
class BaziChartResult:
    result_kind: Literal["chart", "candidates"]
    calendar: CalendarResult                  # 001 原物件，不複製、不改寫
    meta: BaziMeta
    chart: BaziChart | None                   # result_kind == "chart" 時有值
    candidates: tuple[ChartCandidate, ChartCandidate] | None  # before_transition, after_transition
    window_end_utc_offset: str | None         # 可能時段最後一個真實分鐘的偏移；精確時刻為 None
    true_solar_time_comparison: TrueSolarTimeComparison | None  # 第十六輪；沒有該旗標時為 None
```

`ChartCandidate.transition` 有三個欄位：`term_code`（`SolarTermCode`）、`instant_utc`（tz-aware UTC），以及 `clock_local`（tz-aware，交接當下出生地鐘錶的讀數，帶當時生效的偏移；專案負責人 2026-12-23 核准增補，CODE-001）。HTTP 回應由 `clock_local` 輸出 `clock_local` 與 `utc_offset` 兩個字串（data-model §2.24）。

`window_end_utc_offset` 格式為 `±HH:MM[:SS]`，與 `CalendarResult.moment.utc_offset` 相同（專案負責人 2026-12-23 核准增補，CODE-001；定義見 data-model §2.4）。

欄位結構見 data-model §2.3–§2.27、§2.30、§2.31。`chart` 與 `candidates` 恰有一個非 `None`。

### 3.3 錯誤

| 情形 | 拋出 | `code` |
|---|---|---|
| `gender` 為 `None` | `BaziError` | `BAZI_GENDER_REQUIRED` |
| `gender` 為字串但不等於 `male` 或 `female` | `BaziError` | `BAZI_GENDER_INVALID` |
| `bazi_settings` 名稱或值未知、固定設定的其他值 | `BaziError` | `BAZI_UNKNOWN_RULE_SETTING` |
| 曆法層驗證或計算錯誤 | `CalendarError`（原樣傳出，不包裝） | 001 `CAL_*` |
| 程式錯誤 | 一般例外（API 層轉為 `API_INTERNAL_ERROR`） | — |

- 檢查順序固定：性別必填 → 性別值 → 八字層設定（依名稱字母序，第一個錯誤即拋）→ 曆法層（FR-050）。
- `BaziError.details` 只含 `field` 與 `allowed_values`；未知名稱以 `"<unknown>"` 表示，`MUST NOT` 回顯使用者輸入（FR-051）。
- `BAZI_RATE_LIMITED`（429）、`API_PAYLOAD_TOO_LARGE`（413，`/api/v1/bazi/` 固定 4 KiB 上限）與其他 `API_*` 傳輸層錯誤只由 HTTP 中介層或請求解析層產生，程式介面不拋。限流器沿用既有共用環境變數 `HBOF_RATE_LIMIT_PER_MINUTE`、`HBOF_RATE_LIMIT_BURST`（與 `/api/v1/calendar/` 分桶獨立計數，OD-08，2026-12-19 核准），並僅信任 `HBOF_TRUSTED_PROXIES` 所設反向代理送來的 `X-Forwarded-*` 標頭。

## 4. 行為約定

1. **確定性**：同 `BaziChartInput`（含設定）、同 `BAZI_RULE_VERSION`、同 `CALENDAR_RULE_VERSION` ⇒ 結果相等（`==`），API 序列化逐位元組相同。不讀時鐘、不用亂數；結果不含計算時間（FR-043）。流年範圍只由命盤內容決定，不依當下日期。
2. **純計算**：無副作用、不保存、不記錄輸入或結果（FR-051）。日誌只能記錄錯誤碼與規則版本，不含出生資料、性別或命盤內容。
3. **精確數值**：權重、分數與占比以整數（十分之一、二十分之一單位）與分數交叉相乘計算；公開型別以 `decimal.Decimal`（權重、分數）與 `Percent(percent: Decimal, numerator: int, denominator: int)` 呈現，不用 `float`（research R-03）。
4. **起運秒差、折算與交運起點（FR-029、OD-01、OD-05，2026-12-19 核准；SPEC-001、SPEC-003、SPEC-007）**：
   - **先選節再捨入／折算**：判定起運依據之目標「節」`MUST` 於任何時間差捨入或截斷之前完成，並以含完整 UTC 秒數的真實時刻（`MomentInstant.instant_utc`）與 001 對外四捨五入至整分鐘的「節」時刻（`SolarTerm.instant_utc`）比較與求非負秒差，記錄於 `QiyunDetail.seconds_diff`（`IntRange`）。
   - **分鐘法（`minute`）**：對非負秒差取四捨五入至整分鐘（half-up，即 `(seconds_diff + 30) // 60`），記錄於 `QiyunDetail.minutes_diff`（`IntRange`），再行折算。
   - **時辰法（`shichen`）**：直接以 `seconds_diff // 7200` 計算完整時辰整商（不先對分鐘四捨五入）；`QiyunDetail.minutes_diff`（`IntRange`）記錄對應完整分鐘數（completed minutes，即 `seconds_diff // 60`）。
   - **交運起點與年齡區間**：起運差按絕對 UTC 時刻計算；交運時刻推算以 `MomentInstant.clock_local`（naive 當地鐘面讀數，見 §7.3）為起點做曆法加法後捨去分鐘。童限列與第 1–10 步大運均由後端完整輸出實歲起訖區間，整歲簡法開啟且不唯一時亦由後端回傳區間（欄位見 `data-model.md` §2.21–§2.22 與 `openapi.json`）。
5. **設定**：結果的 `meta.settings_applied` 恆為完整 20 項（第十六輪前 15 項、第十八輪前 17 項）；不作用的設定照常記錄（FR-040、FR-041）。
6. **不可判定**：依賴不可判定欄位的值為 `None`，並列入 `undetermined_fields`；不猜測、不以預設值代替（FR-037–FR-039）。
7. **範圍禁區**：結果型別沒有旺衰、用神、喜忌、成敗、清濁、吉凶或解讀文字欄位；新增此類欄位 `MUST` 先修改 spec（FR-045–FR-048）。
8. **執行緒安全**：`BaziService` 無可變狀態，可在多執行緒共用（HTTP 端點為 sync def，在 threadpool 執行）。
9. **型別邊界**　HTTP 的 `gender` 非字串且非 null 時由 schema 回 400 `API_REQUEST_MALFORMED`，包括布林及數字；程式介面只接受 `str | None`。
10. **相容性**：`BAZI_RULE_VERSION` 依 SemVer；改變任何輸出值的規則調整升 minor 以上；刪改公開欄位升 major（FR-042）。

## 5. 與 HTTP 的一致性

| HTTP | 程式介面 |
|---|---|
| 請求本文的出生時刻欄位 | `BaziChartInput.moment`（與 001 `/birth-moment` 相同的轉換函式） |
| `calendar_settings` | `moment.settings` |
| `gender`、`bazi_settings` | 同名欄位（HTTP 層 `gender` 為非字串且非 `null` 如數字／布林／物件／陣列回 400 `API_REQUEST_MALFORMED`；省略或 `null` 進領域回 422 `BAZI_GENDER_REQUIRED`；非 `"male"`／`"female"` 字串回 422 `BAZI_GENDER_INVALID`） |
| 200 `BaziChartResponse` | `BaziChartResult` 經 `bazi.api.schemas` 序列化；`calendar` 用 001 `calendar.api.schemas` 序列化 |
| 422 `BAZI_*` | `BaziError` |
| 422 `CAL_*` | `CalendarError`（沿用 001 例外處理器） |
| 413 `API_PAYLOAD_TOO_LARGE`、429 `BAZI_RATE_LIMITED` | 只在 HTTP 層 |

- 契約測試 `MUST` 以同一組輸入比對 HTTP 回應與 `BaziService.chart()` 序列化結果逐位元組相同（FR-054）。
- **001 HTTP 不變與全站組合 OpenAPI 嚴格檢核（SPEC-005）**：
  - 本 Feature `MUST NOT` 變更 001 任何既有 HTTP 端點或凍結的 `specs/001-calendar-foundation/contracts/openapi.json`；僅於全站應用新增 `POST /api/v1/bazi/chart`，並將共用 `ErrorCode` 由 21 碼增補至 25 碼（新增 4 個 `BAZI_*`）及對應 `ErrorDetails`。
  - 既有 `backend/tests/contract/conftest.py` 的 `diff_openapi` 會嚴格比對全部 `paths` 與 `components/schemas`；整合實作 `MUST` 同時維護：(a) **全站組合契約嚴格比對**（以 001 凍結契約與 002 契約組合為全站預期文件，對 `app.openapi()` 執行嚴格 `diff_openapi`，`MUST NOT` 略過新增路徑或放寬 schema 比對）；(b) **001 凍結回歸驗證**（確認 001 既有路徑的請求／回應 schema 與 21 碼錯誤矩陣完全維持原行為）。

## 6. 使用範例

```python
from hbof.calendar import BirthMomentInput, GregorianDateParts, MinuteTime, build_calendar_service
from hbof.bazi import BaziChartInput, build_bazi_service

calendar = build_calendar_service()
bazi = build_bazi_service(calendar)

result = bazi.chart(BaziChartInput(
    moment=BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(1990, 5, 15),
        time=MinuteTime(hour=10, minute=30),
        timezone="Asia/Taipei",
    ),
    gender="male",
    bazi_settings={"shensha_set": "extended"},
))
assert result.result_kind == "chart"
assert result.chart.pillars.day.ganzhi.index == result.calendar.day_pillar.index
```

（範例為合成資料，不是真實個人出生資料。）

## 7. 001 曆法層介面擴充（OD-01，2026-12-19 核准）

八字層需要三項 001 原未公開的能力。依憲法「單一曆法實作」，這些能力 `MUST` 由 `hbof.calendar` 提供，八字模組 `MUST NOT` 自行計算節氣、干支或時區。本擴充已於 2026-12-19 經專案負責人核准（`plan.md` v1.1.0，OD-01），將於實作階段依 001 輕量變更流程（先寫失敗測試）實作。

### 7.1 干支工具（新增公開匯出）

```python
def ganzhi_of(stem: int, branch: int) -> GanZhi: ...   # 已存在於 calendar.domain.sexagenary，改為公開；陰陽不合或越界拋 ValueError
def year_ganzhi(year: int) -> GanZhi: ...              # 已存在，改為公開；立春年的年干支（支援 2100 後流年推算）
def ganzhi_offset(gz: GanZhi, steps: int) -> GanZhi:   # 新增：甲子序號 (index + steps) mod 60
    ...
```

三者均沿用 001 §4 第 8 點拒絕將 `bool` 當作 `int`。用途：大運干支逐步 ±1（FR-033）、流年干支（FR-034）、旬空的旬首。

### 7.2 `CalendarService.jie_interval_at`

```python
def jie_interval_at(self, instant_utc: datetime) -> JieInterval: ...
```

- 包裝既有 `calendar.domain.solar_terms.jie_interval_at`，回傳包含該時刻的「節」區間 `[start_jie, end_jie)`（左閉右開），與 001 `CalendarResult.jie_interval` 同型；其中 `start_jie.instant_utc`、`end_jie.instant_utc` 為 001 對外四捨五入至整分鐘的「節」時刻，歸屬判定以傳入的完整 UTC 秒數 `instant_utc` 直接比較（`instant_utc >= term.instant_utc`）。
- **支援範圍與越界錯誤**：支援區間為 `[1898 小寒, 2101 大雪)`（左閉右開，使用 001 既有 1898–2101 節氣快取確保前後均有節與中氣覆蓋，涵蓋跨 1900／2100 年界如 1899、2101 年初）。`instant_utc` 若未帶時區（naive）或落在 `[1898 小寒, 2101 大雪)` 之外，`MUST` 拋出 `ValueError`。
- 用途：起運找前一節或後一節（FR-029，先選節再捨入），以及窗口內逐分鐘確認所屬節與立春年。

### 7.3 `CalendarService.moment_instants`

```python
@dataclass(frozen=True, slots=True)
class MomentInstant:
    instant_utc: datetime   # tz-aware UTC（保留完整秒數；歷史時區如 LMT 偏移可帶非零秒）
    clock_local: datetime   # naive，原樣保留當地鐘面讀數（年、月、日、時、分，秒為 :00）

def moment_instants(self, inp: BirthMomentInput) -> tuple[MomentInstant, ...]: ...
```

- **tz-aware `clock_local` → naive `MomentInstant.clock_local` 對應（SPEC-007）**：001 `NormalizedMoment.clock_local` 為帶 UTC 偏移的 tz-aware `datetime`；`MomentInstant.clock_local` 移除偏移（`tzinfo=None`）時 `MUST` 原樣保留當地鐘面讀數（年、月、日、時、分，`:00` 秒），不轉為標準時間或 UTC。
- **當地整分鐘與 UTC 秒數（SPEC-001）**：每個枚舉點位對應當地鐘錶整分鐘（`:00` 秒），但對應的 `instant_utc` 依 001 既有時區解析保留完整秒數（歷史 LMT 偏移如 `+05:21:10` 在 UTC 層可能帶非零秒數），供 FR-029 計算 `seconds_diff` 與選節判定。
- **窗口邊界與上限**：
  - 等級 A（精確到分鐘）恰回傳 1 筆。
  - 等級 B 依 001 `clock_window` 採當地 [start, end)。一般時辰 b＝1…11 是 [2b−1, 2b+1) 時，120 個讀數、至多 240 筆。早子 [00:00, 01:00)、晚子 [23:00, 次日 00:00) 各 60 個讀數、至多 120 筆。
  - 等級 C、D 是當日 [00:00, 次日 00:00)，1,440 個讀數、至多 2,880 筆。各窗口於當地 :00 秒採樣。遇 DST 或歷史偏移切換時取兩個 fold 中所有可往返還原的 UTC 時刻，按 UTC 去重、遞增排序，跳時不填補，回撥保留兩次。上限只供驗證，不得截斷。全空窗口回 `CAL_NONEXISTENT_LOCAL_TIME`。
- 驗證與錯誤與 `resolve_birth_moment` 完全相同（共用同一驗證函式）。
- 用途：起運與交運時刻依窗口內每一個真實時刻計算後取最小、最大值（FR-029、FR-039、research R-07）；交運起點用 `clock_local`（research R-08，OD-05，2026-12-19 核准）。

### 7.4 不變項與版本關係（SPEC-005）

- **Python 介面 MINOR 擴充與規則版本 `1.0.0`**：本節擴充屬 001 `contracts/python-interface.md` §4.9 預告之增補性（additive）Python 介面 MINOR 擴充（只新增公開函式、型別與唯讀方法，不改動既有簽章）。因完全不改變 001 任何既有方法或 HTTP 端點的計算結果，`CALENDAR_RULE_VERSION` 維持 **`1.0.0`**（2026-12-23 因 QA-001 經專案負責人核准升為 `1.0.1`，與本次擴充無關），實作後須以 001 既有回歸測試確認舊結果逐欄不變。
- **001 HTTP 契約不變**：不新增、不修改 001 任何 HTTP 端點；001 `contracts/openapi.json` 維持不變（全站 OpenAPI 組合嚴格比對見 §5）。
- **001 介面文件同步**：001 `contracts/python-interface.md` §1 的 `__all__`（增列 `ganzhi_of`、`year_ganzhi`、`ganzhi_offset`、`MomentInstant`）與 §3 方法表（增列 `jie_interval_at`、`moment_instants`）隨 OD-01 實作（001 輕量變更）同步更新。

## 8. 第十六輪的增補（2026-12-24；research R-23、R-27）

- 只增加型別與欄位，既有型別、方法簽章與行為不變。`BAZI_RULE_VERSION` 升為 `1.1.0`。
- `BaziChart.auxiliary_pillars` 恆有值；其中各欄可為 `None`，並列入 `undetermined_fields`。
- 有 `TRUE_SOLAR_TIME_SENSITIVE` 時，`chart()` 會多呼叫一次 `CalendarService.resolve_birth_moment`（只改 `true_solar_time`）。第二次呼叫的輸入已通過驗證，不會產生新的領域錯誤；若仍失敗，照一般例外處理，不吞掉。
- `BaziRuleSettings` 增加固定設定 `palace_month_change`、`tai_yuan_method`。
- 001 的公開介面、匯出名單與規則版本不變。

## 9. 第十八輪的增補（2026-12-25；research R-32～R-36）

- 只增加型別與欄位，方法簽章不變。`BAZI_RULE_VERSION` 升為 `1.2.0`，`BAZI_MATERIAL_VERSION` 升為 `2.6.0`。
- `BaziChart` 增加 `zodiac_branch`、`sun_signs`、`seasonal_states`、`month_commander`、`xiaoyun`；`PillarDetail` 增加 `own_growth_stage`。無法判定的欄位為 `None`，並列入 `undetermined_fields`。
- `BaziRuleSettings` 增加三項固定設定。**不相容之處**：`xiaoyun` 的唯一允許值由 `not_shown` 改為 `after_hour_pillar`；送出 `not_shown` 回 `BAZI_UNKNOWN_RULE_SETTING`。沒有送這一項的呼叫者不受影響。
- 沒有新的 001 呼叫，也沒有新的錯誤碼。001 的公開介面與規則版本不變。

## 10. 第十九輪的增補（2026-12-25；research R-39～R-41）

- `PillarDetail` 增加 `pillar_void`，恆有值。新型別 `PillarVoid(xun_head_index, void_branches)` 列入匯出名單（§1）。自坐沿用第十八輪的 `own_growth_stage`。
- `ShenshaCode` 增加十項、`ShenshaBasis` 增加 `year_stem`、`SourceGroup` 增加兩項、`ShenshaNoteCode` 增加三項，都附加在列舉最後。
- **預設值改變**：`BaziRuleSettings.shensha_set` 的預設由 `core` 改為 `extended`。需要舊結果的呼叫端 `MUST` 明確傳入 `core`。設定項目仍為 20 項，沒有新增。
- `BAZI_RULE_VERSION` 升為 `1.3.0`，`BAZI_MATERIAL_VERSION` 升為 `2.7.0`。方法簽章、001 的公開介面與規則版本不變。

## 11. 第二十輪的增補（2026-12-25；research R-42）

- **值改變**：`TenGodStatus.is_hidden_only` 在 `count` 為 0 時一律為 `False`；以前只要同五行的藏干使它有根就是 `True`。`roots`、`is_floating` 與其餘欄位不變。
- `BAZI_RULE_VERSION` 升為 `1.4.0`，`BAZI_MATERIAL_VERSION` 升為 `2.7.1`。沒有新的型別、欄位、設定或錯誤碼，方法簽章與匯出名單不變。

## 12. 素材 2.8.0（2026-12-27；Feature 003 OD-09）

- `BAZI_MATERIAL_VERSION` 升為 `2.8.0`，`BAZI_RULE_VERSION` 維持 `1.4.0`。素材只改解讀限制並新增 §16.10，命盤的欄位、值與方法簽章都不變。

## 13. 第二十二輪的增補（2026-12-28；research R-46）

- **預設值改變**：`BaziRuleSettings.xueren_method` 的預設由 `month_branch_common` 改為 `year_branch_xingxue`。需要舊結果的呼叫端 `MUST` 明確傳入 `month_branch_common`。
- `BAZI_RULE_VERSION` 升為 `1.5.0`，`BAZI_MATERIAL_VERSION` 升為 `2.9.0`；2026-12-29 與 `2.8.0` 合併後為 `2.10.0`，同日 Feature 003 修訂顯示方式後為 `2.10.1`。沒有新的型別、欄位、設定或錯誤碼，方法簽章與匯出名單不變。

## 14. 第二十四輪的增補（2026-12-29；research R-48）

- `ShenshaCode` 新增 `ZAISHA = "zaisha"`（規則代碼 `SHENSHA_ZAISHA`），排在 `LIUE` 之後，屬擴充集。
- `ShenshaNoteCode` 移除 `TIANGUAN_COMMON_TABLE`，同一位置改為 `TIANGUAN_CLASSICAL_TABLE`、`TIANGUAN_WU_ALT_CHOU`。
- `BAZI_RULE_VERSION` 升為 `1.6.0`，`BAZI_MATERIAL_VERSION` 升為 `2.11.0`。沒有新的設定、欄位或錯誤碼，方法簽章與匯出名單不變。
