# Phase 0 Research：共用曆法基礎層（001-calendar-foundation）

**Feature**: `001-calendar-foundation` | **Date**: 2026-12-14 | **Plan**: [plan.md](./plan.md) | **Spec**: [spec.md](./spec.md)

本文件依 `/speckit-plan` Phase 0 要求，逐項解決 Technical Context 的未知項，並記錄 `TODO(CALENDAR_LIB)` 所需的選型證據。所有版本、日期與授權都在 **2026-12-14** 查證。未能查證的項目一律標為 **〔未查證〕**，並寫明實作階段的驗證方式。

> 查證方式：PyPI JSON API（`https://pypi.org/pypi/<pkg>/json`）、官方文件頁、JPL FTP 目錄、香港天文台（HKO）網頁與原始文字檔、IANA 網站。另以本機既有的 Python 3.12.10＋tzdata 2025c 檢視 `Asia/Taipei` 等時區的歷史轉換（只供研究，未安裝任何套件到 repo）。

---

## R-01 語言與執行環境

- **Decision**: Python **3.14**（由 `uv` 管理並鎖版；`requires-python = ">=3.14,<3.15"`）。
- **Rationale**: Python 開發指南（devguide.python.org/versions，2026-12-14 查證）列出 3.15 於 2026-10-09 發布、3.14 為 bugfix 狀態、3.13 已進入 security-only。numpy 2.5.5 要求 `>=3.12`，FastAPI 0.168.0 要求 `>=3.11`。3.14 已有一年以上的生態成熟度，同時仍在 bugfix 支援期。
- **Alternatives considered**:
  - 3.15：發布僅兩個月。Skyfield 的 classifiers 只列到 3.13（它是純 Python，多半可用，但沒有宣告），風險較高。
  - 3.13：已進入 security-only，生命週期較短。
- **風險**: Skyfield 1.55 的 classifiers 只宣告到 3.13。實作的第一個 Setup 任務 `MUST` 在 3.14 上跑完整的參考測試；若有不相容，退回 3.13，並在 plan 記錄。
- **Setup 驗證結果（T006，2026-12-16；T010a 寫回）**：
  - 環境：scratch venv（repo 外），`uv` 0.11.32 管理的 CPython **3.14.9**（Windows x86_64），skyfield 1.55、jplephem 2.24、numpy 2.5.5；星曆為 T013 下載的 DE440s（大小與 SHA-256 與 R-05 一致）。
  - `load_file` 載入成功，段落涵蓋 JD 2396752.50–2506352.50（1849-12-25～2150-01-21）。
  - 太陽視黃經（`earth.at(t).observe(sun).apparent().frame_latlon(ecliptic_frame)`）三個時點：2024-02-04T08:27:00Z → 314.999911°；2000-03-20T07:35:00Z → 359.999835°；1900-12-22T07:41:00Z → 270.042587°（探查用的近似時刻，不是交接參考值）。5 個時點的 NumPy 向量化求值正常。
  - `Time.ut1` 可用。`Time.dut1`（UT1−UTC）實測：1900-01-01 為 44.159 秒、1950-01-01 為 13.252 秒、1971-01-01 為 1.234 秒、1972-01-01 為 0.039 秒；`ts.ut1(1900, 1, 1).utc_iso()` 為 `1899-12-31T23:59:16Z`。確認 1972 年前的 `Time.utc` 不是 UT1（R-04 已知事實）。
  - **結論**：相容，維持 Python 3.14，不退回 3.13（OD-11）。`requires-python = ">=3.14,<3.15"` 已由 T005 寫入 `backend/pyproject.toml`。完整參考測試在鎖定版本上的結果由 T102 補記。
- **US1 參考測試結果（T102，2026-12-17）**：
  - 環境：`uv sync --locked` 的 `backend/.venv`，CPython **3.14.9**（Windows x86_64）、skyfield 1.55、tzdata 2026.6（`2026f`）、DE440s（SHA-256 與 R-05 一致）。指令：`uv run --no-sync pytest -q -p no:cacheprovider`（`tests/reference/test_solar_terms_reference.py`、`test_boundaries_jie_reference.py`、`test_material_tz_cases.py` 與其他 US1 測試，共 324 passed；全套 1292 passed，69.3 s）。
  - SC-001 抽樣（`solar_terms.csv` 中 `sc001_sample = true` 的 23 年 × 24 節氣 = 552 列）：系統分鐘值與寿星參考時刻最大差 **31 s**（1900 立春），與 PyEphem 最大差 **41 s**（1940 立秋），全部 ≤ 60 s。
  - 官方抽樣（必過）：USNO 1900–2026 抽樣年份二分二至 60 列最大差 **60 s**（分鐘對分鐘差一分鐘者 6 列：1900 冬至、1930 冬至、1940 秋分、1950 秋分、1990 秋分、2024 冬至）；CWA 2026–2028 全 24 節氣 72 列最大差 **60 s**（差一分鐘者 5 列：2026 夏至、2026 大雪、2027 驚蟄、2027 立冬、2028 寒露）。系統精確時刻與上述官方分鐘值之差最大 34.2 s（USNO）／33.7 s（CWA），差一分鐘來自兩邊各自捨入到分鐘；全部 ≤ 60 s，不屬停止條件。
  - 系統精確時刻（未捨入）與寿星的民用時刻最大差（抽樣 552 列）：1900–1971（UT1）**2.7 s**、1972–2026（UTC）**2.6 s**、2027–2100（凍結 UTC）**2.3 s**；與 PyEphem 最大差 17.1 s。
  - 捨入模糊（R-08、plan TD-6，寿星秒數 `|sec − 30| ≤ 5`）：抽樣 552 列中模糊 **106 列（19.2%）**，其中「節」**56／276（20.3%）**；模糊列的系統交接分鐘全部落在 {`T_low`, `T_high`}（`T_low` 52 列、`T_high` 54 列）。非模糊參考時刻的系統交接分鐘與參考分鐘不符者 **0 列**。
  - 結論：在鎖定的 Python 3.14 上 US1 參考測試全數通過，未觸發 T102 停止條件；1900–2100 全部 2,412 節的模糊占比與四段最大差餘裕由 US2 `T107`／`T114` 產出。

## R-02 已鎖定技術棧與既有建議工具鏈的版本

以下屬憲法「已確認核心技術棧」或「預設建議工具鏈」，不需另行核准，但版本仍需鎖定（`uv.lock`）。

| 套件 | 最新穩定版 | 發布日期（PyPI 上傳） | 授權 | Python 支援 | 備註 |
|---|---|---|---|---|---|
| fastapi | 0.168.0 | 2026-12-11 | MIT | >=3.11 | 依賴 starlette>=1.6.0、pydantic>=2.9.0，以及 **opentelemetry-api>=1.44.0**（PyPI `requires_dist` 未標 extra，屬強制遞移依賴，見 R-09） |
| starlette（遞移） | 1.10.0 | 2026-10-24 | BSD-3-Clause | >=3.11 | CORS middleware 與 TestClient 來源 |
| uvicorn | 0.57.0 | 2026-12-14 | BSD-3-Clause | >=3.11 | 採基本安裝，不裝 `[standard]` extra，以減少依賴 |
| pydantic | 2.14.4 | 2026-11-19 | MIT | >=3.10 | API schema |
| pytest | 9.2.0 | 2026-10-27 | MIT | >=3.10 | |
| ruff | 0.17.7 | 2026-12-10 | MIT | — | 同時啟用 `S`（flake8-bandit）規則作為基本 SAST |
| pyright（PyPI wrapper） | 1.1.414 | 2026-09-10 | MIT | — | wrapper 依賴 nodeenv，會下載 Node 版 pyright；CI 需快取 |
| uv | 0.11.32（本機） | 2026-07-23 | — | — | 本機版本；CI 以 `astral-sh/setup-uv` 鎖版 |

> 版本以 lockfile 為準。上表是 2026-12-14 的最新穩定版；`/speckit-tasks` 的 Setup 任務以這些版本建立 `uv.lock`。pre-release 版本（例如 numpy 2.6.0rc1）`MUST NOT` 採用。

## R-03 TODO(CALENDAR_LIB)：天文節氣、朔望與均時差的計算來源

### 決策

採用專案負責人 2026-12-13 定下的「事實 vs 規則」混合方向：

| 層 | 決策 | 新依賴 |
|---|---|---|
| 時區／DST／歷史標準時 | Python 標準庫 `zoneinfo`＋`tzdata` 套件（鎖版） | tzdata |
| 太陽視黃經、月亮視黃經、均時差 | **Skyfield 1.55**＋JPL **DE440s** 星曆檔 | skyfield（遞移：jplephem、numpy、sgp4、certifi）＋DE440s 資料檔 |
| 節氣時刻（15° 倍數）與朔的求根 | 自寫的求根程式（括區間＋二分法）放在 `astronomy` adapter 內 | 無 |
| 農曆編排 | 自寫純領域程式，依 GB/T 33661-2017 規則（Plan A），見 R-06 | 無 |
| 干支曆（年／月／日／時柱、晚子時、年界、真太陽時套用） | 自寫純領域程式 | 無 |

### 候選比較

| 候選 | 最新版（日期） | 授權 | 精度與覆蓋 | 依賴重量 | 評估 |
|---|---|---|---|---|---|
| **Skyfield** | 1.55（2026-08-07） | MIT | 使用 JPL DE 星曆，可算視位置（含光行時、光行差、章動）；DE440s 涵蓋 1849–2150 | 純 Python；numpy、jplephem、sgp4、certifi | **採用**。維護活躍（2025-04、2026-01、2026-08 均有版本），只有一個二進位依賴（numpy） |
| astropy | 8.0.3（2026-11-17） | BSD-3-Clause | 同樣可接 JPL 星曆，精度足夠 | 重：pyerfa（C）、astropy-iers-data、PyYAML、packaging；IERS 資料會自動更新，需額外關閉 | 不採用。功能遠超需求，依賴與設定面較大（YAGNI） |
| PyEphem（`ephem`） | 4.2.1（2026-02-28） | MIT | 使用 libastro（VSOP87／ELP 類解析理論），精度低於 DE 數值星曆；作者已建議新專案改用 Skyfield〔未查證：本次未重新取得該聲明原文〕 | C 擴充 | **不作為 runtime 依賴**；依 OD-06／R-13 作為測試參考來源（節氣交叉、均時差參考），只放在 `tools` dependency group |
| Swiss Ephemeris（pyswisseph） | — | AGPL（或商業授權） | 高 | C | **排除**（專案負責人指示，授權不相容） |
| `lunar_python`（寿星萬年曆） | — | MIT | 查表與寿星算法，非 JPL 星曆 | — | **不作為 runtime 依賴**（負責人選 Plan A）；依 OD-06／R-13 作為測試參考來源（節氣主要參考、農曆交叉參考、干支案例交叉核對），只放在 `tools` dependency group |
| zhdate 等其他農曆查表庫 | — | GPL-3.0 等 | 查表 | — | **排除**（授權或獨立性問題，見 R-13「排除的來源」） |

### Skyfield 與星曆的具體事實（已查證）

- Skyfield `requires_dist`：`certifi>=2017.4.17`、`jplephem>=2.13`、`numpy`、`sgp4>=2.13`。sgp4（衛星軌道）與 certifi（下載用 CA bundle）在本功能**不會被呼叫**，但屬強制遞移依賴。
- jplephem 2.24（2026-01-23，MIT，依賴 numpy）。
- numpy 2.5.5（2026-11-15；授權表達式 `BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0`；`>=3.12`）。
- sgp4 2.27（2026-07-03，MIT）；certifi 2026.11.20（MPL-2.0）。
- Skyfield 官方文件（planets.html）列出的星曆檔：`de421.bsp` 1900–2050（17 MB）、`de440s.bsp` **1849–2150**（32 MB）、`de440.bsp` 1550–2650（114 MB）。
  - **DE421 不涵蓋 2050 年以後，排除。**
  - DE440 與 DE440s 在 1849–2150 內精度相同，但 DE440 檔案大 3.5 倍，沒有必要。
- JPL FTP（`https://ssd.jpl.nasa.gov/ftp/eph/planets/bsp/de440s.bsp`）HTTP HEAD 查證：`Content-Length: 32726016`、`Last-Modified: Tue, 22 Dec 2020 00:56:36 GMT`。JPL 目錄**沒有提供官方 checksum**，所以由本專案首次下載後自行計算 SHA-256 並鎖定（見 R-05）。
- JPL FTP 目錄另見 `de442.bsp`（2026-07-15，114.2 MB），但**沒有** `de442s` 短版。DE442 與 DE440 在 1899–2101 的差異遠小於分鐘級需求，不值得換成 3.5 倍大的檔案；記錄為未來可評估項。

### 求根策略（自寫＋NumPy 向量化求值）

- **節氣**：令 `f(t) = wrap180(λ☉_apparent(t) − target)`，其中 `target = 15° × k`。以平均太陽運動估計初值，前後各取 ±3 日為括區間，再用二分法在 TT 時間尺度求根，收斂容差 ≤ 0.01 秒。λ☉ 取**地心視黃經，以當日真黃道與真春分點（含章動）為準**。Skyfield 對應的 frame 為 `ecliptic_frame`（true ecliptic and equinox of date）〔實作時以 Skyfield API 文件再確認 frame 定義〕。
  - **已查證（T038，2026-12-16）**：Skyfield 官方 API 文件 `https://rhodesmill.org/skyfield/api-framelib.html`（2026-12-16 取得）載明 `skyfield.framelib.ecliptic_frame` 為「Reference frame of the true ecliptic and equinox of date」；用法見 `https://rhodesmill.org/skyfield/coordinates.html`（`position.frame_latlon(ecliptic_frame)`）。另核對已鎖定的 Skyfield 1.55 原始碼（`skyfield/framelib.py` `build_ecliptic_matrix`）：旋轉矩陣為 `rot_x(−(平均黃赤交角 + Δε)) · t.M`，其中 `t.M` 為 ICRS → 當日真赤道與真春分點（歲差＋章動）矩陣，故 frame 即「當日真黃道（真黃赤交角）與真春分點（含黃經章動）」，與上列 λ☉ 定義一致；`ecliptic_J2000_frame` 則固定於 J2000，**不採用**。
  - `events.py` 實作：λ = `earth.at(t).observe(body).apparent().frame_latlon(ecliptic_frame)` 的黃經（地心、含光行時、光行差與重力偏折的視位置）；`f(t)` 與朔的 `g(t)` 以一維 TT 儒略日陣列一次求值。初值先以平均速率做一次修正步（太陽 0.9856474°／日、日月距角 12.19°／日），再取 ±3 日括區間並同步二分 26 次（括區間寬 6 日 → ≤ 0.01 秒），全年 24 節氣約 28 次向量呼叫；括區間無變號時拋 `RootNotBracketedError`，不靜默回傳。
- **朔**：令 `g(t) = wrap180(λ☾_apparent(t) − λ☉_apparent(t))`，以平均朔望月估計括區間後同樣用二分法求根。
- **NumPy 向量化批次求值（2026-12-16，plan R3-11）**：Skyfield 原生支援一維 NumPy 時間陣列。`events.py` 計算單年 24 節氣或全年約 12–13 次朔時，`MUST` 以 **NumPy 向量化求值**將整年事件組裝為單一時間陣列並同步推進二分法括區間（約 25–30 次向量呼叫取代 ~1,800 次純 Python 標量逐點呼叫），大幅降低冷年份延遲與 CI 執行時間。
- **均時差（EoT）**：`EoT = (GAST − RA☉_apparent) + 12h − UT1`，正規化到 ±12h。等價說法：格林威治真太陽時減平太陽時。
- **為何自寫求根、不直接用 `skyfield.almanac`**：節氣需要任意 15° 倍數，`almanac.seasons` 只提供四個；自寫向量化求根可以把收斂條件、括區間、效能與時間尺度（R-04）全部控制在本專案、並寫成可測試的程式碼。`almanac.moon_phases` 可在開發期當交叉檢查，但不作為產品路徑。

### 授權與維護成本

全部為寬鬆授權（MIT／BSD／Apache-2.0）。唯一例外是 certifi 的 MPL-2.0：屬檔案層級 copyleft，只在修改 certifi 本身的檔案時才有義務；本專案不修改、也不在執行時使用，風險低。維護成本：Skyfield 每次升版都可能更新內建 ΔT 表（changelog 1.44、1.46、1.47、1.51、1.54 均有更新），升版 `MUST` 視為規則資料變更（R-07）。

## R-04 時間尺度、ΔT 與遠期不確定性

### 問題

節氣與朔的求根在 **TT（地球時）** 進行，輸出卻要轉成民用時間（UTC＋時區）。兩個時間尺度之間的換算有兩個來源的不確定性：

1. **ΔT = TT − UT1**：地球自轉不規則，過去值由觀測決定，未來值只能預測。
2. **UTC 的定義**：UTC 以閏秒追 UT1。2017 年以後至今未再加閏秒。依國際度量衡大會（CGPM）2022 年第 4 號決議，最遲 2035 年將放寬 UT1−UTC 的上限，實際上等於停止閏秒〔此決議內容依既有知識，本次未重新查證原文〕。

### Skyfield 的 ΔT 模型（已查證）

- Skyfield 每個版本內建 IERS 資料表（time.html：「Each new version of Skyfield carries recent IERS data in internal tables」）。
- changelog v1.38：改用 **Morrison, Stephenson, Hohenkerk & Zawilski（2020 版資料）的長期 spline**，並「adjusted the slope of Skyfield's near-future ∆T estimates」。
- `load.timescale(delta_t=...)` 只能指定**常數** ΔT。
- **〔不影響 D-TIME 遠期輸出〕**：Skyfield 對 IERS 預測範圍之後（約一年後到 2101）的 ΔT 外推公式未逐字查證；但在下方 D-TIME 政策下，1972 年前採歷史實測 ΔT、最後已知閏秒之後固定 `UTC = TT − 69.184 s`，本系統對遠期節氣與朔不依賴 Skyfield 未來 ΔT 預測，因此不另行輸出 `skyfield_delta_t_1899_2101.csv` 紀錄檔（2026-12-16 修訂，plan R3-14，已移除 T049）。
- 文獻中舊的長期拋物線 `ΔT = −20 + 32t²`（t = (年 − 1820)/100；NASA eclipse 網頁）在 2100 年約為 231 秒；較新的 spline 外推一般較小。兩者相差可達數十秒到數分鐘，正符合 HKO 對照表備註所說「計算數十年後的月相及節氣時間可能會有數分鐘的誤差」。

### 決策 D-TIME：民用時間尺度政策（OD-05 已於 2026-12-14 核准，見 plan「Owner Decisions」；已寫回 spec Assumptions「民用時間尺度」）

| 期間 | 民用時間（「絕對時刻 UTC」）的定義 | 理由 |
|---|---|---|
| 1972-01-01 之前 | **UT1**（TT − ΔT，ΔT 取 Skyfield 內建的歷史值） | 1972 年前的民用時間以 GMT／UT 為基準；Liu（ytliu0）與中國曆書同樣以 UT1+8 計算 1972 年前資料 |
| 1972-01-01 至鎖定資料中最後一個已知閏秒之後 | **UTC**（依閏秒表：UTC = TAI − (TAI−UTC)） | 法定民用時間 |
| 未來（最後已知閏秒之後） | **UTC＝TAI − 37 s 固定**（即 `TT − 69.184 s`），不假設任何新閏秒 | ① 與 CGPM 停止閏秒的方向一致；② 節氣與朔的民用時刻從此**不再依賴 ΔT 預測**，Skyfield 升版更新 ΔT 表不會改變遠期節氣與農曆結果，提高可重現性；③ Liu 的曆表採同一假設（「UTC is frozen to TT − 69.184 seconds for years from 2017」） |

- **已查證（2026-12-14 開源參考調查時實測 Skyfield 1.55）**：`Time.utc` 在 1972 年前固定使用 TAI−UTC = 10 秒，**不是 UT1**。UT1−UTC 在 1900 年約 +43.6 秒、1950 年約 +13.1 秒。因此 `time_scale.py` 在 1972 年前 `MUST` 改用 `Time.ut1` 換算，並寫單元測試鎖住這三段定義與 1972-01-01 的接縫（接縫處 |UTC − UT1| < 1 秒）。
- **ΔT 仍會影響的地方**：
  - 1972 年前的換算：歷史 ΔT 已實測，不確定度遠小於 1 秒，可忽略。
  - 均時差：EoT 本身與 UT1/UTC 的選擇無關，誤差可忽略。
  - 真太陽時：FR-025 的公式是「絕對時刻＋經度×4 分鐘＋均時差」，採 UTC。遠期（2035 年後）UTC 與 UT1 的差距可能逐年擴大，使「真太陽時」與真正的視太陽時相差數十秒到數分鐘。真太陽時是可選的流派設定，而且 spec 假設「精確到分鐘級即可」，因此**記錄為已知限制**，不另做旗標（避免擴張 spec 範圍）。
  - **實作後確認（T167，2026-12-17）**：`domain/true_solar_time.py` 以 D-TIME 的民用絕對時刻（最後已知閏秒後固定 `UTC = TT − 69.184 s`）加經度修正與均時差；均時差本身由 `astronomy/equation_of_time.py` 以 Skyfield `Time.ut1` 求得（R-12，與時間尺度標記無關）。因此遠期的「真太陽時」實為「凍結 UTC 的平太陽時＋經度修正＋均時差」，與以 UT1 計的真正視太陽時相差 `ΔT(年) − 69.184 s`：以 R-12 fixture 的換算為例，2100 年民用時刻與 PyEphem UT 相差約 156 秒（約 2.6 分鐘，ΔT 取 PyEphem 自身的外推值，屬預測而非實測）。時辰或日期交界附近的遠期輸入可能因此落在相鄰時辰；結果不另出旗標，已知限制維持不變（`TRUE_SOLAR_TIME_SENSITIVE` 只反映校正與否的差異，不反映此誤差）。

### 對 SC-001（±1 分鐘）的影響與處理

- **風險**：若參考來源在遠期採 UT1（以它自己的 ΔT 外推），它與本系統的 UTC（固定）會相差 `ΔT_ref(年) − 69.184 s`。2100 年可能超過 60 秒，直接違反 SC-001。這不是本系統算錯，而是**時間尺度的定義不同**。
- **處理（不降低驗收標準）**：
  1. 參考 fixture `MUST` 記錄來源的時間尺度（`time_scale: TT | UT1 | UTC`）與捨入方式（`rounding: nearest | truncate`）。
  2. ≤ 2026 年的節氣基準直接採寿星自身輸出的 UT（寿星以它自己的 ΔT 由 TT 換算；1972 年前即 UT1，1972–2026 年與 UTC 相差 < 0.9 秒，對分鐘級比較可忽略）。1972 年前換成 UT1 所需的 ΔT `MUST` 取自參考來源自身（寿星 `ShouXingUtil.dtT`、PyEphem `ephem.delta_t`），`MUST NOT` 取自 Skyfield（被測系統），否則構成循環驗證（2026-12-15 補正，I2）。
     未來年份（> 2026）的節氣基準以 **TT** 記錄：寿星（`lunar_python`）的時刻以它自己的 `ShouXingUtil.dtT` 換回 TT（屬參考來源自身的換算），再由 fixture 產生腳本以**定義式** `UTC = TT − 69.184 s` 換成 UTC。這是 D-TIME 的定義常數，不是被測系統的計算，因此不構成循環驗證。PyEphem 的交叉值同樣以 `ephem.delta_t` 換回 TT 後比較。
  3. 官方來源的斷言方式（plan TD-4，2026-12-16 修訂，R3-12，SPEC-012）：
     - CWA 2026–2028 全 24 節氣：一律 `|Δ| ≤ 60 秒`（必過）。
     - USNO 二分二至官方抽樣涵蓋 **1900–2026** 抽樣年份（具歷史與近期實測 ΔT）：一律 `|Δ| ≤ 60 秒`（必過）。
     - 遠期（> 2026）：已由寿星（`lunar_python`）與 PyEphem 兩套不依賴 JPL DE 的獨立算法於 **TT 尺度**直接交叉核對（見第 2 點），不再引入 USNO > 2026 年 ΔT 預測量化公式、NASA GSFC ΔT 表格與 T045 停工門檻（原 2026-12-14 公式實質上是在比對兩個外部機構的未來 ΔT 預測差異，而非本系統計算正確性，已於 2026-12-16 廢止）。
  4. 若採 D-TIME 後仍有參考時刻相差超過 1 分鐘，`MUST` 停止並提報專案負責人，`MUST NOT` 放寬容差或改寫預期值（憲法原則 V）。

## R-05 星曆檔的取得、鎖定、快取與離線測試

- **Decision**:
  1. `backend/scripts/fetch_ephemeris.py`（只用標準庫 `urllib`＋`hashlib`）從 JPL FTP 下載 `de440s.bsp`，並具備連線／讀取逾時（30 秒）、指數退避重試（3 次）、`--local-file <path>`（由本機檔案複製）與可選 mirror URL（`--mirror-url` 或 `HBOF_EPHEMERIS_MIRROR_URL`），以降低 `ssd.jpl.nasa.gov` 單點中斷風險（2026-12-16，plan R3-11）。不論來源為 JPL FTP、mirror 或本機檔案，一律強制以 manifest 中鎖定的檔案大小與 **SHA-256** 驗證；不符即刪檔並以非零碼失敗。
  2. Manifest：`backend/src/hbof/calendar/astronomy/ephemeris_manifest.json`，內容包含 `file`、`url`、`bytes = 32726016`、`sha256`、`source_last_modified = 2020-12-22T00:56:36Z`、`coverage = 1849–2150`、`retrieved_at`。SHA-256 由首次下載計算：本次研究（2026-12-14）從 JPL FTP 下載到 scratch 目錄（未進 repo），大小 32,726,016 bytes，與 HTTP `Content-Length` 一致，SHA-256 = `c1c7feeab882263fc493a9d5a5b2ddd71b54826cdf65d8d17a76126b260a49f2`。這是單一來源的首次信任值（JPL 沒有發布 checksum）；Setup 任務 `MUST` 從不同網路或時間再下載一次比對，一致後才寫入 manifest。
  3. **不提交 `.bsp` 到 Git**（32 MB 二進位，避免 repo 膨脹）。`.gitignore` 增加 `*.bsp` 與 `backend/.cache/`。
  4. 執行期透過 `Loader`／`load_file` 開啟**本機路徑**，路徑由環境變數 `HBOF_EPHEMERIS_PATH` 指定。啟動時驗證 SHA-256，不符即拒絕啟動。**執行期 `MUST NOT` 連網下載**；Skyfield timescale 使用 `builtin=True`（內建表，不下載 IERS 檔）。
  5. **CI**：`actions/cache` 以 manifest 的 SHA-256 為 key。cache miss 時，在測試前的獨立 step 執行 fetch 腳本（網路只出現在準備階段）；測試 step 隔離網路：**不新增依賴**（不用 pytest-socket），改以 conftest 的 autouse fixture monkeypatch `socket.socket.connect`，測試中任何連網都會失敗。
  6. **Docker**：多階段建置時在 builder stage 下載並驗證（支援可選 build-arg 注入本機星曆檔或 mirror URL，仍強制驗證 SHA-256），再 COPY 到 runtime image（唯讀，搭配 `PYTHONDONTWRITEBYTECODE=1`）。執行期不需網路（2026-12-16，plan R3-11）。
- **第二次獨立下載比對（T013，2026-12-16）**：
  - 時間：2026-12-16T13:05:56Z～13:07:15Z，距研究期首次下載（2026-12-14）兩天，屬「不同時間」。
  - 方式：從 `https://ssd.jpl.nasa.gov/ftp/eph/planets/bsp/de440s.bsp` 以 `curl` 下載到 repo 外的 scratch 目錄。HTTP 回應為 `200 OK`、`Content-Length: 32726016`、`Last-Modified: Tue, 22 Dec 2020 00:56:36 GMT`、`ETag: "5fe14444-1f35c00"`。
  - 結果：檔案大小 **32,726,016 bytes**。SHA-256 以兩個工具分別計算（Git Bash `sha256sum` 與 PowerShell `Get-FileHash`），都是 `c1c7feeab882263fc493a9d5a5b2ddd71b54826cdf65d8d17a76126b260a49f2`，與首次信任值一致。⛔ 停止規則未觸發。
  - 已依此寫入 `backend/src/hbof/calendar/astronomy/ephemeris_manifest.json`（T014）。`.bsp` 不進 Git。
- **Alternatives considered**:
  - 提交 `.bsp` 到 Git 或 Git LFS：前者 repo 膨脹；後者增加基礎設施與費用（YAGNI）。
  - 用 `jplephem excerpt` 裁成只含 1898–2102、只含 Sun/EMB/Earth/Moon 的小檔：可把映像縮小，但多一個產生步驟與一份要鎖定的衍生檔。列為未來的最佳化選項，本功能不做。
  - 預先算好 1899–2101 的節氣與朔表，提交成資料檔，執行期完全不載入星曆：執行最快，但會變成「以本系統輸出當資料」，而且均時差仍需要星曆。不採用。

## R-06 農曆（Plan A）：GB/T 33661-2017 規則與歷史差異

### 規則（Plan A，自寫純領域程式）

依 GB/T 33661-2017《農曆的編算和頒行》（由紫金山天文台起草，2017 年發布；依 ytliu0.github.io/ChineseCalendar/rules.html 的整理）及 `li-fa-he-xin.md` §2.2：

1. 時間以東八區（UTC+8）表示，日界為 UTC+8 的午夜。
2. 含朔的那一天是該月初一（以朔的**精確時刻**落在哪一個 UTC+8 日期為準，不先捨入到分鐘）。
3. 含冬至的月份為十一月。
4. 從某個十一月（含）到下一個十一月（不含）若有 13 個月，則第一個**不含中氣**的月份為閏月，名稱沿用前一個月。中氣的歸屬同樣以中氣的精確時刻所在的 UTC+8 日期判定。
5. 大小月由相鄰兩次朔所在日期的天數差決定（29 或 30）。
6. 天文精度：GB/T 要求節氣與朔時刻精確到約 1 秒（ytliu0 整理）；本系統求根容差 ≤ 0.01 秒（星曆本身精度遠高於此）。

> **捨入規則的區分**：農曆編排與中氣歸屬一律使用**精確時刻**；「節氣交接時刻四捨五入至最近分鐘」（FR-006）只用於**出生時刻 vs 節氣**的比較與對外輸出。兩者分開，原因是 GB/T 以秒級精度定曆，而出生時刻只有分鐘解析度。例：1979 年大寒的精確時刻為 1979-01-20 23:59:54（UT1+8，Liu），四捨五入後顯示為 01-21 00:00，但農曆編排用的是 01-20。（已寫回 spec FR-011，2026-12-15。）

### 歷史差異（1900–1928）：已查證的事實

- **ytliu0 的計算頁**列出三個朔日不一致的案例，全部在 1929 年以前（以現代規則按 UT+8 計算 vs 當年實際曆書）：
  - 1914 年十月：曆書初一為 **1914-11-17**；現代計算的朔為 1914-11-18 00:02（UT1+8）。
  - 1916 年正月：曆書為 **1916-02-03**；現代計算為 1916-02-04 00:05。
  - 1920 年十月：曆書為 **1920-11-10**；現代計算為 1920-11-11 00:05。
  - 原因：1929 年以前以北京地方時計算（1914–1928 為北京平太陽時，約 UT+7:46；更早為北京視太陽時），1929 年起改用東經 120°（UT+8）。
- **HKO 對照表採用的是歷史曆書**：本次下載 HKO `T1914e.txt`、`T1916e.txt`、`T1920e.txt` 確認，HKO 標示的月首分別是 1914-11-17、1916-02-03、1920-11-10，與當年曆書一致，與現代規則不一致。
- **GB/T 33661 自己的說法**（依 ytliu0 整理）：「calendar data from 1912 to 2017 should refer to calendars published by the PMO」。也就是說，標準本身並不要求以現代規則重算 1912–2017 的歷史曆表。
- **清代（1645–1911）**：曆法以北京視太陽時與當時的推算方法（1742 年法）編算；ytliu0 指出與精確天文計算有 200 多處不一致（跨整個清代），1840–1911 的資料與 PMO86 一書一致。**1899–1911 期間有多少個月首與現代規則不同，本次未能逐月查證〔未查證〕**。實作階段 `MUST` 由「現代規則計算結果 vs .NET 表（1901–1911）／寿星（1899–1911）」的逐日比對產出完整差異清單；1899–1900 只有寿星一個開放來源，另以中研院「兩千年中西曆轉換」人工查核（不提交其資料）。
- **開源參考已確認歷史日期**（2026-12-14 調查實測）：.NET 表與寿星在 1914-11-17、1916-02-03、1920-11-10 三個案例都採歷史曆書日期，與 HKO 一致；.NET 原始碼註明 1906 年也依史實手動修正。
- 中氣日期差異（例如 1912 小雪、1913 秋分、1928 夏至）：ytliu0 指出「none of the discrepancies listed in the table affects the days and months of the Chinese calendar」。本系統的節氣時刻一律採天文真值（UTC），不受影響。

### 決策 D-LUNAR-HIST（OD-03 已於 2026-12-14 核准選項 H；已寫回 spec FR-011）

| 選項 | 內容 | 對 SC-002 | 優點 | 缺點 |
|---|---|---|---|---|
| **H（已核准 2026-12-14）** 權威曆表對齊 | 1899–1928 以現代規則計算後，對「與權威歷史曆表（.NET 表 1901–1928、寿星 1899–1928；兩個開放來源一致者，見 R-13）不一致」的月首，以**版本化覆寫表** `lunar_authority_overrides.csv` 校正。每列附來源、URL、取得日期與理由。1929 年起完全依 GB/T 規則計算 | 可達 100% | 與長輩的家族紀錄、通行萬年曆、HKO 一致；與 GB/T「1912–2017 參照 PMO 曆書」的精神一致；`li-fa-he-xin.md` 附錄「曆法事實應以權威曆表為準」 | 多一份需維護的資料表；規則不再是「單一公式」 |
| M 現代規則一致 | 1900–2100 全部以 GB/T 規則（UTC+8）計算，不覆寫 | **無法**對 HKO 達成 100%（至少 1914-11、1916-02、1920-11 三個月逐日不符，1900–1911 數量未知），需修改 spec 的 SC-002／FR-013 | 單一演算法，最簡單 | 與歷史曆書和使用者家族紀錄可能差一天；需正式修改 spec |
| H′ 計算＋旗標 | 同 M，但對已知差異月份加「歷史曆表可能不同」旗標 | 同 M | 透明 | 同 M，且仍不符 SC-002 |

- **覆寫表的治理**：每一列 `MUST` 先由 SC-002 比對發現 → 查證（至少兩個來源，或一個來源加文獻說明）→ 經專案負責人核准後才可加入；覆寫表本身屬規則版本的一部分（R-07）。**`MUST NOT` 為了讓測試通過而新增覆寫**；覆寫只能反映經查證的曆法事實。
- **實作結果（T138–T141，2026-12-17）**：SC-002 全範圍逐日比對只發現 4 個差異月份，全部在 OD-03／OD-04 範圍內（1914 十月 → 1914-11-17、1916 正月 → 1916-02-03、1920 十月 → 1920-11-10、2097 七月 → 2097-08-07；.NET 與寿星一致），經專案負責人逐列核准（T140，2026-12-17）後寫入覆寫表，`lunar_override_table_version = 2026-12-17.0`（4 列）。差異明細、證據與核准紀錄見 `lunar-override-review.md`；1898-12～1901-02 的中研院人工查核（T139）另行追蹤。

### 遠期近午夜案例（HKO 已公告的不確定日期）

HKO 對照表頁的備註（中文版原文）：「由於計算數十年後的月相及節氣時間可能會有數分鐘的誤差，若新月(即農曆初一)或節氣時間很接近午夜零時，「對照表」內相關農曆月份或節氣的日期可能會有一日之差別。這些情況會出現在2057年9月28日、2089年9月4日及2097年8月7日的新月、2021年的冬至、2051年的春分、2083年的立春和2084年的春分。」

- 已確認 HKO `T2057e.txt` 將 2057-09-28 標為九月初一。
- **開源參考調查（2026-12-14）**：依 D-TIME 以 DE440s 預估本系統結果，並與各來源比較：

  | 案例 | 朔（UTC+8，D-TIME） | 本系統預計 | .NET（主要權威） | 寿星 | HKO（僅供知悉） |
  |---|---|---|---|---|---|
  | 2057-09 | 00:00:44 | 09-29 | 09-29 | 09-29 | 09-28 |
  | 2089-09 | 前一日 23:59:25 | 09-04 | 09-04 | 09-04 | 09-04 |
  | 2097-08 | 00:01:49 | **08-08** | 08-07 | 08-07 | 08-07 |

  .NET 曾於 2018 年（coreclr#19946）修正這三個月，2024 年（#107038）再依 Calendrical Calculations 勘誤把 2057 改為 09-29。
- **決策 D-LUNAR-FUTURE（OD-04 已核准 2026-12-14；權威表依 OD-06 改為 .NET）**：
  - 節氣：本系統輸出天文真值（D-TIME 的固定 UTC），不受任何曆表的日期顯示影響。這些日期作為邊界測試案例。
  - 近午夜的朔：本系統計算結果與權威表（.NET）不一致時，以覆寫表對齊權威表，並在 evidence 標示 `lunar_month_source = authority_override`。理由：D-TIME 下本系統對未來的時間尺度假設與參考來源不同，兩者都只是預測，沒有一方更正確。依上表，預計只有 **2097-08 需要覆寫（對齊 08-07）**；實際是否需要，以實作後的計算結果為準，覆寫列仍需逐列核准。2057-09 與 .NET、寿星一致，不覆寫。
  - 2033 年閏十一月（所謂「2033 年問題」）：HKO `T2033e.txt` 顯示 2033-11-22 與 2033-12-22 都是十一月，即閏十一月；列為必測案例。

### 參考曆表來源與覆蓋

依 OD-06（2026-12-14 核准），只採用允許商業轉散布的開放授權來源，詳見 R-13。1900-01-01～1901-02-18 以寿星為主要參考、覆寫同樣須逐列核准並註明證據來源，已寫回 spec FR-013（2026-12-15）。

| 範圍 | 主要參考 | 交叉參考 | 官方抽樣與人工查核 |
|---|---|---|---|
| 1898-12（含 1898 年冬至所在月）～1901-02-18 | 寿星（`lunar_python`，MIT） | — | 中研院「兩千年中西曆轉換」人工查核，不提交 |
| 公曆 1901-02-19～2101-01-28（2101-01-29 為下一個正月初一） | .NET `ChineseLunisolarCalendar` 資料表（MIT） | 寿星 | CWA 國農曆對照 2022–2050（政府資料開放授權第 1 版） |
| 2101-01-29 起的緩衝 | 寿星 | — | — |

## R-07 規則版本與版本摘要代碼（FR-027、FR-030）

- **曆法規則版本號** `calendar_rule_version`：SemVer 字串，首版為 **`1.0.0`**，目前為 **`1.0.1`**。
  - **版本紀錄**：`1.0.0`（2026-12-17）首版。`1.0.1`（2026-12-23 專案負責人核准，QA-001）：標準時偏移改取自 tzdb 原始規則（R-11）；規則常數與規則資料不變。以 1900–2100 年比對，598 個時區名稱中 45 個（25 個正式時區）的部分期間結果改變，其餘 553 個不變。
  - MAJOR：規則語意改變（例如晚子時邊界、時辰區間、年界定義、時間尺度政策）。
  - MINOR：新增可選設定值或新旗標，但不改變既有輸入的輸出。
  - PATCH：資料更新（tzdata、Skyfield、星曆、覆寫表）。即使預期不改變結果也 `MUST` 升 PATCH，並重跑全部參考測試。
  - 敏感區間、預設值變更屬 FR-030 範圍，至少升 MINOR。
  - **首次發布前的例外**（專案負責人 2026-12-17 核准；plan M3；spec Clarifications 2026-12-17、FR-030）：某規則版本尚未發布（沒有該版本的發布 tag，且未合併至 `main`）時，規則、預設值、敏感區間或規則資料 `MAY` 在該版本內修正、不升版，仍 `MUST` 附回歸測試並同步更新 golden snapshot；一經發布，上列升版規則一律適用。理由：未發布的版本沒有任何對外結果，不會出現「同版本不同結果」（FR-029）。實例：`ROK` 加入「當地曆表可能不同」清單（R-11）。
- **規則版本內容清單**（`rule_manifest`，隨結果回傳一個精簡版；完整內容在 data-model.md）：敏感區間 30 分鐘、節氣捨入與同分鐘規則、時辰區間、晚子時定義、東八區曆表、D-TIME 時間尺度政策、D-LUNAR 覆寫表版本、「當地曆表可能不同」的時區清單、星曆檔與 SHA-256、Skyfield 版本、tzdb 版本。
  - **不屬規則版本**：參考時刻的捨入模糊門檻（R-08、plan TD-6）是**測試政策**，只決定參考 fixture 怎麼斷言，不影響本系統任何輸出；它以測試政策版本記入 fixture provenance，不列入 `rule_manifest`，也不納入規則指紋（2026-12-15 修訂，D1；原 2026-12-14 版本曾列入，已移除）。
- **同一規則版本 ⇒ 同一結果（FR-029）**：資料依賴升版必然伴隨規則版本升版，不會出現「同版本不同結果」。
- **規則版本鎖定（純測試端 golden snapshot，2026-12-16 修訂，plan R3-14）**：不在生產碼 `domain/rule_version.py` 維護草稿指紋登記表或任務編號註記；`rule_version.py` 僅保留純淨生產碼（`CALENDAR_RULE_VERSION` 與 `RuleManifest`）。規則常數與規則資料（覆寫表內容雜湊、時區清單雜湊）的變動偵測完全交由純測試端 `tests/unit/calendar/test_rule_version.py` 負責：開發階段先驗證 `RuleManifest` 結構與欄位齊全，於 T165 定版 `1.0.0` 時（`1.0.1` 同步更新版本字串）以單一 golden snapshot 鎖定規則常數、覆寫表雜湊與時區清單雜湊；此後任何規則內容變更若未同步依 FR-030 升版並更新 snapshot 即測試失敗，不污染 `src/`。
- **版本摘要代碼** `version_summary_code`：語言中立，格式固定為
  `"{rule_version}|YB:{year_boundary}|LZ:{late_zi_day}|LZS:{late_zi_hour_stem_basis}|TST:{true_solar_time}|LT:{lunar_table_basis}"`
  例：`1.0.1|YB:LICHUN|LZ:ADVANCE|LZS:FOLLOW_DAY_PILLAR|TST:OFF|LT:UTC8`。展示層把它對應成「立春換年、晚子時進日、未校正真太陽時」（`li-fa-he-xin.md` §10 呈現原則 1）。

## R-08 同分鐘規則與邊界判定的精確定義

- **節氣捨入**：精確時刻（秒以下）以「四捨五入到最近分鐘」得到交接分鐘 `T_min`；剛好 30.000… 秒時進位（half-up）。
- **比較**：以絕對時刻（UTC）比較。出生絕對時刻 `t ≥ T_min` 為「交接後」（左閉右開）。出生時刻的分鐘解析度保證 `t` 落在整分；唯一例外是 LMT 偏移含秒的時區（例如 1901 年前的 `Asia/Shanghai` 偏移 +8:05:43），此時 `t` 帶秒，仍以同一不等式比較，結果確定。
- **同分鐘**：`t == T_min` ⇒ 交接後，並且必定觸發 `NEAR_JIE_TRANSITION`（差距 0 ≤ 30）。
- **「該年立春」：立春前後判定的比較對象**（專案負責人 2026-12-17 核准；plan M1、M2；spec Clarifications 2026-12-17、FR-008、FR-022）：
  - **Decision**：`is_after_lichun` 與 `evidence.lichun_instant_utc` 所用的「該年立春」＝絕對時刻換算為 UTC+8 後之公曆年份的立春（`hbof.calendar.domain.solar_terms.lichun_reference_year`）。比較本身仍以絕對時刻與立春交接分鐘進行（左閉右開，FR-009）。
  - **Rationale**：與東八區農曆表基準（`lunar_table_basis = utc_plus_8`）的年份歸屬一致，且只取決於絕對時刻：同一絕對時刻以任何時區表示，都與同一個立春比較。實作初期採 UTC 公曆年，UTC+8 的 1 月 1 日 00:00–07:59 因 UTC 仍在前一年而與前一年立春比較（例：台北 2024-01-01 04:00 得 `is_after_lichun = true`），與東八區曆法的年份歸屬不一致；tasks T099 補正以回歸測試先 Red 後 Green 改為 UTC+8 年。
  - **Alternatives**：UTC 公曆年（實作初期規則，已取代，理由同上）；輸入時區的當地公曆年（同一絕對時刻會因輸入時區不同而與不同的立春比較，違反 FR-009 的精神）。
  - **跨 UTC+8 元旦的窗口（FR-022 例外）**：等級 B／C／D 的窗口換算 UTC+8 後跨元旦時，「該年立春」不唯一：`is_after_lichun` 與 `evidence.lichun_instant_utc` 為 `null`，`is_after_lichun` 列入 `undetermined_fields`，不另附限制說明代碼（列入不可判定欄位清單即為說明）；年柱不受影響（data-model §2.12、§2.14）。負責人選擇 T171 R-001 的方案 (A)，只把例外寫回 spec，不新增限制說明代碼，以免改動契約與 golden snapshot。
- **參考時刻的捨入模糊政策**（plan TD-6，2026-12-14 專案負責人核准；**2026-12-15 修訂，D1**；R-13 引用）：
  - 主要參考（寿星）與本系統（Skyfield＋DE440s）的精確秒數不同（實測最大差約 3 秒，R-13）。當主要參考時刻的秒數接近 :30 時，兩者四捨五入可能落在相鄰兩個分鐘。
  - 定義：主要參考（寿星）交接時刻的精確秒數 `sec` 滿足 `|sec − 30| ≤ 5 秒`（即 :25～:35）時，標為 `rounding_ambiguous`。5 秒＝實測寿星與 Skyfield 的最大差約 3 秒再加餘裕。模糊占比實測約 18.1%：由 T001 審查者依 R-03 方法寫的原型（非正式實作）對 1900–2100 全部 2,412 個「節」量測（整數秒下理論值 11/60 ≈ 18.3%）；正式值 `MUST` 由 T043 重新量測並記入 provenance（2026-12-15，plan R5）。
  - **門檻餘裕**（plan R5）：同一原型量測本系統方法與寿星的民用時刻最大差為 3.30 秒（1900–1971，含寿星 `dtT` 與 Skyfield ΔT 的模型差）、2.36 秒（1972–2016）、2.78 秒（2017–2026）、2.57 秒（2027–2100），相對 5 秒門檻的餘裕約 1.7 秒；非模糊者捨入分鐘不同 0 筆，模糊者全部落在 {`T_low`, `T_high`}。T102 的測試報告 `MUST` 除模糊占比外另列本系統與寿星的民用時刻最大差（分期間），以便日後升級 Skyfield 或星曆時看出餘裕變化。
  - **US2 SC-005 全範圍結果（T107／T114，2026-12-17）**：鎖定環境同 R-01「US1 參考測試結果」（CPython 3.14.9、skyfield 1.55、DE440s、tzdata 2026.6），以 `tests/reference/test_boundaries_pillars_reference.py` 對 `solar_terms.csv` 的 1900–2100 全部 **2,412** 個「節」與端點 1899 大雪、2101 小寒單次遍歷（6,799 次真實 service 查詢；單獨執行 61.9 s〔含冷快取〕，全套內 43.7 s）。
    - 模糊占比：**437／2,412（18.12%）**（端點 1899 大雪另為模糊 1 列），與原型 18.1% 一致。
    - 系統精確時刻與寿星的民用時刻最大差及相對 5 秒門檻餘裕：1900–1971 **2.67 s**（1907 立春，餘裕 2.33 s）、1972–2016 **2.51 s**（2006 清明，餘裕 2.49 s）、2017–2026 **2.28 s**（2019 立夏，餘裕 2.72 s）、2027–2100 **2.49 s**（2029 清明，餘裕 2.51 s）；最小餘裕 2.33 s（原型估計約 1.7 s）。
    - 交接分鐘：模糊者 438 列（含端點）全部 ∈ {`T_low`, `T_high`}（`T_low` 214、`T_high` 224）；非模糊者系統交接分鐘 ≠ 參考分鐘 **0** 列；相差超過 1 分鐘 **0** 列；交接兩側的節區間、`is_after_lichun`、年柱、月柱不符 **0** 列。未觸發 T114 停止條件。
  - **PyEphem 不參與模糊判定**：PyEphem 與其他來源的差異約 17 秒，只用於 ±60 秒交叉核對（SC-001 抽樣年份全 24 節氣，以及 2026-12-15 起 SC-005 全範圍的「節」，R-13）。2026-12-14 版本依此 17 秒訂出 20 秒門檻，會讓約 2/3 的交接被列為模糊、削弱 ±1 分鐘斷言，已廢止。
  - **屬測試政策，不屬規則版本**：門檻只決定參考 fixture 的斷言方式，不影響本系統輸出；以測試政策版本（例：`rounding-ambiguity@2026-12-15`，門檻 5 秒）記入 `solar_terms.csv` 的 provenance，不列入 `rule_manifest`、不納入規則指紋（R-07）。變更門檻 `MUST` 經專案負責人核准，並升測試政策版本、重新產生 fixture。
  - fixture 欄位：`rounding_ambiguous`（布林）、`T_low`（向下取整分鐘）、`T_high`（向上取整分鐘）；只以主要參考（寿星）的精確秒數判定。
  - 測試報告 `MUST` 列出模糊者的筆數與占比（SC-005）。
  - 模糊者的邊界斷言：出生於 `T_low − 1` 分鐘 ⇒ 交接前；出生於 `T_high + 1` 分鐘 ⇒ 交接後；本系統捨入後的交接分鐘 ∈ {`T_low`, `T_high`}。
  - 「同分鐘算交接後」的規則只在非模糊者上以參考時刻測試（模糊者的同分鐘規則仍由合成事件的單元測試涵蓋）。
  - 非模糊者維持原本的 T−1／T／T+1 斷言。
  - 本政策只處理「參考分鐘本身不唯一」的情況，**不放寬 ±1 分鐘**：任何不屬此政策、相差超過 1 分鐘的情況仍觸發停止規則。非模糊者若出現本系統捨入分鐘 ≠ 參考分鐘（例如 1972 年前民用時刻另含 ΔT 模型差），同樣依停止規則提報，`MUST NOT` 自行擴大門檻。
- **時辰**：以判定用時刻（標準時刻或真太陽時校正後時刻）的時與分判定，區間為 `[開始整點, 結束整點)`。真太陽時校正量帶秒時，以帶秒時刻判定（例如 10:59:40 屬巳時）。
- **敏感區間**：`|差距| ≤ 30 分鐘`（含等號）。差距以分鐘計，取 `|t − T_min|`。
- **受影響欄位的計算**（2026-12-15 補正 U1；**2026-12-16 修訂，plan R3-03，SPEC-003**）：旗標分兩類。
  - **時刻類與設定類**（`NEAR_JIE_TRANSITION`、`NEAR_SHICHEN_BOUNDARY`、`LATE_ZI_HOUR`、`YEAR_BOUNDARY_DIFFERS`、`TRUE_SOLAR_TIME_SENSITIVE`）：以**反事實重算**取得，並遵守以下三項邊界與隔離規則：
    1. **不重走入口範圍檢查與鐘錶時區解析**：反事實重算 `MUST NOT` 重走入口支援年份檢查（1900–2100）或鐘錶時區解析（避免 `1900-01-01 00:00`、`2100-12-31 23:45` 拋出 `CAL_YEAR_OUT_OF_RANGE`，或 DST 切換邊界如 `1979-07-01 01:10`、`1979-09-30 22:50` 拋出 `CAL_NONEXISTENT_LOCAL_TIME`／`CAL_AMBIGUOUS_LOCAL_TIME`），改為直接呼叫內部純領域子管線，並自然利用 1899／2101 緩衝年天文與農曆資料。
    2. **隔離各旗標比對範圍（防雙邊界交叉污染）**：
       - `NEAR_JIE_TRANSITION`：將絕對時刻移至節交接另一側（交接分鐘本身或交接前 1 分鐘）時，**僅比對節氣與年月柱子管線**（`jie_interval`、`is_after_lichun`、`month_pillar`、`year_pillar`、`year_pillar_by_boundary.lichun` 等），絕不牽動 `shichen`、`hour_pillar`、`day_pillar` 或有效農曆日期。
       - `NEAR_SHICHEN_BOUNDARY`：將判定用時刻移至時辰交界另一側時，**固定原絕對時刻不重算節氣**，僅比對判定用時刻／時辰／時柱／日柱／有效農曆／農曆年界子管線，絕不牽動 `jie_interval`、`month_pillar` 或 `year_pillar_by_boundary.lichun`。
    3. **`LATE_ZI_HOUR` 反事實規則**：固定翻轉 `late_zi_day`（`advance` ↔ `no_advance`），**保留當前的 `late_zi_hour_stem_basis`**（在 `follow_day_pillar` 下時干自然隨日柱聯動；在 `original_day`／`next_day` 下時干維持不變），消除三值設定的反事實歧義。
    - 其餘設定類旗標（`YEAR_BOUNDARY_DIFFERS` 翻轉 `year_boundary`；`TRUE_SOLAR_TIME_SENSITIVE` 翻轉 `true_solar_time`）同樣呼叫純領域子管線逐欄比對得出 `affected_fields`。
  - **事實類**（`DST_IN_EFFECT`、`LEAP_MONTH`、`LOCAL_LUNAR_TABLE_MAY_DIFFER`）：沒有「另一側」或「另一個設定值」可以重算，`affected_fields` 依 data-model §1.4 的**固定對照表**給出。

## R-09 公開端點安全（FR-035、SC-008、SC-010）

| 面向 | 決策 | 新依賴 | 替代方案（不採用原因） |
|---|---|---|---|
| 速率限制 | **自寫** ASGI middleware：以來源 IP 為 key 的 token bucket（預設容量 20、每分鐘補 60）。時鐘可注入，測試完全確定。超限回 **429**＋`Retry-After`＋`CAL_RATE_LIMITED`。追蹤的 key 有上限（預設 10,000，LRU 淘汰）；IPv6 以 /64 前綴為 key，避免換位址繞過 | 無 | slowapi 0.1.10（MIT，2026-06-13）：多一層 `limits` 依賴，而預設後端同樣是行程內記憶體，沒有額外價值；上一版發布於 2024-02，維護節奏慢 |
| 來源 IP 與反代理（單一責任層） | **停用** Uvicorn `--proxy-headers`／`--forwarded-allow-ips`；改以應用層單一 `TrustedProxyMiddleware`（`shared/http/trusted_proxy.py`）統一讀取 `HBOF_TRUSTED_PROXIES`（支援單一 IP／CIDR，空值＝不信任任何代理）。僅當 socket peer 屬受信任代理時，對 `X-Forwarded-For` **由右向左**剝除所有受信任代理取得最右未信任 client IP，並讀取 `X-Forwarded-Proto` 決定 scheme；否則一律以 socket peer 與原始 scheme 為準。內層 `https_guard` 與 `rate_limit` 直接使用解析後結果，不再重複檢查代理清單（2026-12-16，plan R3-04，SPEC-004） | 無 | 同時啟用 Uvicorn `--proxy-headers` 與應用層 `trusted_proxies`：外層先改寫 `scope["client"]` 會導致內層重複檢查失敗而把正式 HTTPS 流量一律誤拒 403；取 `X-Forwarded-For` 最左側會遭偽造繞過限流 |
| 多 worker／多實例 | 行程內限流在多 worker 時會變成「每 worker 各自計數」。本功能部署為**單 worker 容器**；水平擴充時，於正式上線關卡另加邊緣層限流（反向代理 `limit_req` 等，屬縱深防禦） | 無 | Redis 共享計數：新增基礎設施（違反 YAGNI／憲法 VIII） |
| CORS | Starlette `CORSMiddleware`（FastAPI 內建），允許來源由 `HBOF_CORS_ALLOWED_ORIGINS`（逗號分隔的完整 origin）設定。啟動時驗證：含 `*`、含路徑或非 https（開發環境例外：只接受明列的完整 origin，例如 `http://localhost:5173`；不接受任何萬用字元，含埠號萬用）即拒絕啟動。空值＝不允許任何跨來源。註：瀏覽器同源 POST 若自帶 `Origin` 標頭，須將該站點自身 origin 列入允許清單 | 無 | — |
| 非允許來源的請求 | CORS 只能擋瀏覽器讀取回應，不能擋伺服器處理。為達成 SC-010「100% 不被放行」，在 `CORSMiddleware` 外層加 **Origin guard**：請求帶 `Origin`（含沙箱 iframe 送出的 **`Origin: null`**）且不在允許清單時，直接回 **403** `API_ORIGIN_NOT_ALLOWED`（JSON），不進入計算；不帶 `Origin` 的非瀏覽器客戶端照常服務（2026-12-16，plan R3-04） | 無 | 只靠 CORS header：瀏覽器的 simple request 仍會被伺服器處理；若 `CORSMiddleware` 在外層則非法預檢回 400 純文字而非 `ErrorResponse` |
| 輸入驗證 | Pydantic v2 模型，`strict=True`，請求 schema 只檢查型別（plan TD-1、R-17）。`extra="forbid"` 適用於所有請求模型，**唯一例外是流派設定輸入模型 `CalendarRuleSettingsInput`**：允許額外欄位（與 openapi `additionalProperties: true` 一致），未知欄位與值由領域驗證回 `CAL_UNKNOWN_RULE_SETTING`（FR-014、FR-027），不在 schema 層回 400。`timezone` 等字串不在 schema 設長度上限（請求大小已由 `/api/v1/calendar/` 4 KiB 上限控制），非法或過長的時區名稱一律由領域回 `CAL_TIMEZONE_INVALID`。自訂 `RequestValidationError` handler，**不回傳 `input` 欄位**（FastAPI 預設的 422 會回顯使用者輸入，違反 FR-032） | 無 | — |
| 請求大小 | `body_limit.py` 支援全域預設上限（可調，如 64 KiB）與**依路徑前綴覆寫上限**（`/api/v1/calendar/` 鎖定 **4 KiB**），超過回 413 `API_PAYLOAD_TOO_LARGE`；為後續元辰宮模組的長段自由自述保留彈性（2026-12-16，plan R3-13，SPEC-013） | 無 | 全域寫死 4 KiB：未來 Feature 004 元辰宮中文自述超過約 1,200 字即觸發 413 |
| TLS | TLS 在部署邊緣（反向代理或負載平衡器）終止；應用程式容器只在私有網路監聽 HTTP。正式模式（`HBOF_ENV=production`）下，**HTTPS guard** 依 `TrustedProxyMiddleware` 解析後的 scheme 判定，非 `https` 一律回 403 `API_HTTPS_REQUIRED`；回應加 `Strict-Transport-Security`。本機開發與測試以 ASGI 直接呼叫或 localhost，只使用合成資料 | 無 | uvicorn 直接掛憑證：憑證輪替與管理留在應用層，不利維運；兩者皆可，留待正式上線關卡定案 |
| 安全標頭與快取 | 全回應加 `X-Content-Type-Options: nosniff`、`Referrer-Policy: no-referrer`、`Content-Security-Policy: default-src 'none'; frame-ancestors 'none'`。`Cache-Control` 依敏感度區分：含出生資料 POST、`/healthz` 與**所有錯誤回應**一律 `Cache-Control: no-store`；純公開無個資 GET 端點（`/solar-terms/{year}`、`/lunar/years/{lunar_year}`）於 200 成功回應使用 `Cache-Control: public, max-age=86400`（2026-12-16，plan R3-15，SPEC-015） | 無 | 全站一律 `no-store`：錯失對不可變公開天文年表的快取能力 |
| API 文件頁 | 正式環境關閉 `/docs`、`/redoc`（Swagger UI 會從 CDN 載入 JS）；契約以 repo 中的 `contracts/openapi.json` 為準 | 無 | — |
| HTTP 方法 | 含出生資料的查詢一律 **POST＋JSON body**：URL 與 query string 常被代理、存取日誌與瀏覽器歷史記錄，用 GET 傳出生時刻會讓 SC-008 難以保證。只含年份等非敏感參數的查詢用 GET | 無 | GET＋query：違反 FR-032 的風險高 |
| 日誌與遮蔽 | 標準庫 `logging`＋自寫 JSON formatter，**白名單欄位**：`ts, level, event, request_id, method, route（路由樣板，非實際路徑；未匹配 404 路由明確記錄 `"<unmatched>"`，絕不回退記錄 `request.url.path`）, status, duration_ms, error_code`。關閉 uvicorn 預設 access log（`--no-access-log`），改用自寫 access log middleware。例外處理器只記錄例外類型與 `request_id`，**不記錄** `str(exc)`（部分例外訊息會帶入輸入值）。時區名稱也視為出生地資訊，不記錄 | 無 | structlog：新增依賴，白名單 formatter 約 30 行即可 |
| SC-008 驗證 | 整合測試使用**可辨識的合成金絲雀值**（例：出生 1987-06-05 04:32、經度 123.4567、時區 `Asia/Kolkata`），斷言金絲雀字串出現 0 次。錯誤路徑（所有錯誤碼）檢查 caplog、stderr、回應 header 與回應 body；成功路徑只檢查 caplog、stderr 與回應 header，因為成功回應本來就會合法回傳輸入衍生的值（例如 `moment.clock_local`、`true_solar_time.longitude`），不檢查 body（2026-12-15 補正，I1）。另以金絲雀字串作為**未知欄位名稱**送出，確認錯誤回應不回顯（R-10，U2） | 無 | — |
| OpenTelemetry | FastAPI 0.168 強制帶入 `opentelemetry-api`（只有 API，沒有 SDK／exporter）。本功能**不啟用** tracing exporter。若日後啟用，屬另一個 Feature，且 span attribute 同樣不得含個資 | 遞移依賴 | 降版 FastAPI 以避開：與「採用仍受維護的穩定版本」衝突 |

- **完整 Middleware 洋蔥順序（外→內，2026-12-16 鎖定，plan R3-04，SPEC-004）**：
  `access_log` → `security_headers` → `trusted_proxy` → `https_guard` → `origin_guard` → Starlette `CORSMiddleware` → `rate_limit` → `body_limit` → 路由。
  - `access_log` 與 `security_headers` 在最外層，確保所有回應（含 403、404、413、429、500）皆帶安全標頭、`X-Request-Id` 與結構化日誌；未匹配任何路由的 404 請求 `route` 固定記 `"<unmatched>"`。
  - `origin_guard` 在 `CORSMiddleware` 外層，確保非法 Origin（含 `Origin: null` 與非法預檢）一律回 JSON `403 API_ORIGIN_NOT_ALLOWED`。
  - `CORSMiddleware` 在 `rate_limit` 外層，確保合法跨來源請求在觸發 429／413 時仍附帶 `Access-Control-Allow-Origin`，且合法預檢直接回應不消耗一般限流額度。
- **關閉標準庫 handler 錯誤輸出（2026-12-17，專案負責人核准；FR-032、憲法 VII）**：`configure_logging()` 設定 `logging.raiseExceptions = False`。否則任一 logging handler 在輸出時拋例外，標準庫 `Handler.handleError` 會把該筆紀錄的訊息與參數以及完整 traceback 鏈（例外訊息可能含使用者輸入）印到 stderr，繞過白名單 formatter。由 `tests/unit/shared/test_logging.py` 以合成金絲雀值驗證 stderr 不含金絲雀。
- **`/healthz` 豁免 HTTPS guard（2026-12-16，專案負責人核准）**：容器內 `HEALTHCHECK`（T161）以純 HTTP 呼叫 `http://127.0.0.1:8000/healthz`，若不豁免將永遠得到 403。`/healthz` 只回狀態與規則版本、不含個資，故 `https_guard` 以建構參數 `exempt_paths`（預設 `("/healthz",)`）略過檢查；豁免路徑在正式模式仍附 `Strict-Transport-Security`，其餘路徑非 `https` 仍一律回 403 `API_HTTPS_REQUIRED`。

## R-10 錯誤格式與錯誤碼

- **一致格式**（所有 4xx／5xx）：
  ```json
  {"error": {"code": "CAL_INVALID_DATETIME", "message": "Date does not exist in the Gregorian calendar.", "details": {}, "request_id": "01J..."}}
  ```
  `message` 是固定的英文開發者訊息，依錯誤碼查表，**不內插任何輸入值**。展示層依 `code` 在地化。
- **`CAL_*` 錯誤碼**：FR-031 共 13 個，其中 12 個屬領域層（`CalendarErrorCode`，由 `CalendarService` 拋出），`CAL_RATE_LIMITED` 屬 HTTP 層（由限流 middleware 回傳），見 contracts。
- **錯誤 `details` 不回顯使用者可控字串**（2026-12-15 補正，U2；spec FR-032）：
  - `CAL_UNKNOWN_RULE_SETTING`：已知設定欄位的值不合法時，`details.field` 為該已知欄位名稱、`details.allowed_values` 為允許值；`settings` 含未知欄位名稱時，`details.field` 固定為 `"<unknown>"`，`details.allowed_values` 為五個已知設定欄位名稱。未知欄位名稱本身 `MUST NOT` 出現在回應或日誌中。
  - `API_REQUEST_MALFORMED`：`details.fields` 為欄位路徑清單；每個路徑段只能是契約已知的欄位名稱、已知的 discriminator 值或陣列索引，其他路徑段（例如 `extra="forbid"` 擋下的未知鍵）一律以 `"<unknown>"` 取代。
- **傳輸層錯誤碼**（spec 寫明「至少包含」，以下為補充，前綴 `API_` 以區分）：`API_REQUEST_MALFORMED`（400：非 JSON、型別錯、未知欄位）、`API_PAYLOAD_TOO_LARGE`（413）、`API_ORIGIN_NOT_ALLOWED`（403）、`API_HTTPS_REQUIRED`（403）、`API_NOT_FOUND`（404）、`API_METHOD_NOT_ALLOWED`（405）、`API_INTERNAL_ERROR`（500，不含任何細節）、`API_SERVICE_UNAVAILABLE`（503，只用於健康檢查：lifespan 尚未就緒或優雅關閉中；正常啟動為 fail-fast，見 R-17）。
- **FR-004 與 FR-032 的張力**：FR-004 要求 `CAL_AMBIGUOUS_LOCAL_TIME`「附兩個候選」絕對時刻、`CAL_NONEXISTENT_LOCAL_TIME`「附偏移變化」；FR-032 要求錯誤回應 `MUST NOT` 含出生時刻明文。**設計解法**：候選只以「偏移」表達，不含日期時刻：
  - 重複時刻：`details.candidates = [{"occurrence": "first", "utc_offset": "+09:00", "is_dst": true}, {"occurrence": "second", "utc_offset": "+08:00", "is_dst": false}]`。呼叫端已知鐘錶時刻，`絕對時刻 = 鐘錶時刻 − utc_offset`，資訊等價。
  - 不存在時刻：`details.offset_before = "+08:00"`、`details.offset_after = "+09:00"`、`details.gap_minutes = 60`。
  - 此解讀已由專案負責人核准（OD-09，2026-12-14），並寫回 spec FR-004。
- **多重錯誤的優先序（出生時刻查詢，確定性；一次只回一個錯誤；2026-12-16 補齊 SPEC-010，plan R3-10）**：`API_REQUEST_MALFORMED` → `CAL_TIMEZONE_MISSING` → `CAL_TIMEZONE_INVALID` → `CAL_UNKNOWN_RULE_SETTING` →（`calendar` 值不合法時的 `CAL_INVALID_DATETIME`，已寫入 spec FR-031）→ `CAL_INSUFFICIENT_INPUT`（含缺對應曆法日期物件或為 `null`）→ `CAL_ZI_HOUR_UNSPECIFIED` → `CAL_INVALID_LUNAR_DATE`／`CAL_INVALID_DATETIME`（語法階段：雙日期共存、`occurrence`／`zi_part` 非法值、公曆月日合法性、農曆月日語法範圍 `1..12`／`1..30`）→ `CAL_YEAR_OUT_OF_RANGE`（輸入年份範圍：公曆 `1900..2100`、農曆 `1899..2100`）→ `CAL_INVALID_LUNAR_DATE`（農曆月表存在性）→ `CAL_YEAR_OUT_OF_RANGE`（農曆換算後公曆範圍 `1900-01-01..2100-12-31`）→ `CAL_LONGITUDE_INVALID` → `CAL_LONGITUDE_REQUIRED` → `CAL_NONEXISTENT_LOCAL_TIME`／`CAL_AMBIGUOUS_LOCAL_TIME`。
  - 本優先序是唯一真相；data-model §3 的管線順序 `MUST` 產生相同結果（2026-12-15，plan R8）。例：等級 A 的不存在時刻同時啟用真太陽時但缺經度 → `CAL_LONGITUDE_REQUIRED`（經度檢查不需要時區解析，排在時區解析錯誤之前）。
  - `CAL_LONGITUDE_REQUIRED` 只對等級 A 檢查（FR-024）；`CAL_NONEXISTENT_LOCAL_TIME`／`CAL_AMBIGUOUS_LOCAL_TIME` 只對等級 A 的精確時刻，另加等級 B／C／D 窗口集合為空時的 `CAL_NONEXISTENT_LOCAL_TIME`（同一優先位置，plan R2；窗口定義見 R-11）。
- **邊界輸入與錯誤優先序補充規則（2026-12-16，plan R3-10，SPEC-010）**：
  1. **農曆輸入分階段檢核與公曆極端年份前置處理**：
     - 農曆輸入分為四段：(a) 月日語法範圍（`month ∈ 1..12`、`day ∈ 1..30` → 失敗回 `CAL_INVALID_LUNAR_DATE`）；(b) 農曆年份範圍（`year ∈ 1899..2100` → 超界回 `CAL_YEAR_OUT_OF_RANGE`，避免對不存在月表的年份查表）；(c) 月表存在性（該年無該閏月或 29 天月輸入 30 日 → `CAL_INVALID_LUNAR_DATE`）；(d) 換算後公曆日期範圍（不在 `1900-01-01..2100-12-31` → `CAL_YEAR_OUT_OF_RANGE`）。
     - 公曆極端年份（`year < 1` 或 `year > 9999`，超出 Python `datetime.date` 範圍）：`MUST` 於呼叫 `datetime.date` 之前先檢核公曆月日合法性（`month ∈ 1..12` 並依格里高利閏年規則檢查該月日數，例如 `1800-02-30` 回 `CAL_INVALID_DATETIME`），月日合法但年份超出 `1900..2100` 再回 `CAL_YEAR_OUT_OF_RANGE`。
  2. **`BirthMomentRequest` 日期物件缺失或雙重提供**：依 `calendar` 所指的對應日期物件省略或為 `null` → 回 `CAL_INSUFFICIENT_INPUT`；同時提供非空的 `gregorian_date` 與 `lunar_date` → 回 `CAL_INVALID_DATETIME`。
  3. **`timezone` 為 `null`／`""`／純空白的處理**：
     - 出生時刻查詢（`POST /birth-moment`）：`timezone` 省略、`null`、`""` 或純空白字串 → 一律回 `CAL_TIMEZONE_MISSING`；其餘不在鎖定 `tzdata` `available_timezones()` 內的字串（含過長字串）→ `CAL_TIMEZONE_INVALID`。
     - 公農曆轉換端點（`/lunar/from-gregorian`、`/lunar/to-gregorian`）：`timezone` 省略或為 `null` 代表「不帶時區」（合法）；若為 `""` 或純空白字串（或不在 `tzdata` 清單內）→ 回 `CAL_TIMEZONE_INVALID`。
  4. **公農曆轉換端點錯誤優先序與無關設定處理**：
     - `/lunar/from-gregorian` 與 `/lunar/to-gregorian` 優先序（確定性；一次只回一個錯誤）：`API_REQUEST_MALFORMED` → `CAL_TIMEZONE_INVALID`（有帶非 `null` `timezone` 時）→ `CAL_UNKNOWN_RULE_SETTING` → `CAL_INVALID_DATETIME`／`CAL_INVALID_LUNAR_DATE`（語法）→ `CAL_YEAR_OUT_OF_RANGE`（輸入年份範圍）→ `CAL_INVALID_LUNAR_DATE`（農曆月表存在性）→ `CAL_YEAR_OUT_OF_RANGE`（農曆換算後公曆範圍 `1900-01-01..2100-12-31`）。
     - 轉換端點傳入合法但無關的流派設定（例如 `true_solar_time: "on"`、`late_zi_day: "no_advance"`、`year_boundary: "lunar_new_year"`）時，驗證值合法後予以忽略；未知鍵或非法值仍回 `CAL_UNKNOWN_RULE_SETTING`。
  5. **嚴格日期字串檢核與數值防呆**：
     - `GregorianToLunarRequest.date` 採嚴格正規表達式 `^\d{4}-\d{2}-\d{2}$` 搭配公曆月日檢核，明確拒絕 Python `date.fromisoformat()` 會接受的 `"20250801"` 與 `"2025-W31-5"`（不符回 `CAL_INVALID_DATETIME`）。
     - `longitude` 允許 Pydantic 傳入 `NaN`／`±inf`（不提前回 400），統一交由領域層檢核 `math.isfinite` 與 `[-180, 180]` 回 `422 CAL_LONGITUDE_INVALID`；所有 JSON 回應一律禁止 `NaN`／`Infinity`（`allow_nan=False`）。另於 Python 介面層對整數／浮點數輸入防呆 `isinstance(v, bool)`。
- **不適用的已知欄位**（2026-12-15，plan R9；spec FR-004）：`time.branch ≠ 0` 時的 `zi_part`（值仍依 openapi 描述驗證），以及等級 A 非重複時刻或等級 B／C／D 的 `occurrence`，一律忽略，不報錯、不回顯；結果 `moment.occurrence = null`。
- **`occurrence` 的非法值**（2026-12-15，plan R13，第 2 輪審查 SPEC-R2-002；spec FR-031）：契約拆分請求與回應。請求欄位 `BirthMomentRequest.occurrence` 只檢查為字串（不帶 enum，TD-1）；`Occurrence` 列舉只供回應（`NormalizedMoment.occurrence`、`CAL_AMBIGUOUS_LOCAL_TIME` 的 `details.candidates`）。值不是 `first`／`second` 時回 `CAL_INVALID_DATETIME`，不論該欄位對此輸入是否適用（與 `zi_part` 相同：帶了就須合法），`details` 不回顯該值。FR-031 沒有更貼切的碼（它不是日期，但屬「時刻的指定」），也不新增錯誤碼。優先序與其他 `CAL_INVALID_DATETIME` 相同（`CAL_INVALID_LUNAR_DATE`／`CAL_INVALID_DATETIME` 語法那一格：在 `CAL_ZI_HOUR_UNSPECIFIED` 之後、`CAL_YEAR_OUT_OF_RANGE` 之前），因為這項檢查不需要時區解析或等級以外的資訊。
- **農曆日期不完整**（2026-12-15，plan R9）：`/birth-moment` 的 `lunar_date` 使用 `LunarDateParts`（只有 `year` 必填，與 `GregorianDateParts` 一致）；缺 `month`、`day` 或 `is_leap_month` 任一者視為等級 E，回 `CAL_INSUFFICIENT_INPUT`，不回 400。`/lunar/to-gregorian` 的 `LunarDateInput` 維持四個欄位必填（轉換端點沒有等級的概念）。
- **`calendar` 值不合法**（2026-12-14 補正）：請求 schema 的 `calendar` 只檢查為字串（TD-1）；值不是 `gregorian`／`lunar` 時回 `CAL_INVALID_DATETIME`（輸入的日期無法依任何已知曆法解讀；FR-031 沒有更貼切的碼，且不新增錯誤碼）。因為等級判定需要已知的輸入曆法，這項檢查排在 `CAL_UNKNOWN_RULE_SETTING` 之後、`CAL_INSUFFICIENT_INPUT` 之前。
- **時區名稱**：請求 schema 不設長度上限；出生時刻與公農曆轉換端點對 `null`／`""`／純空白的規則見上方第 3 點。

## R-11 時區資料（tzdata）

- **Decision**: `tzdata` **2026.6**（PyPI 2026-10-28；Apache-2.0）。IANA 網站顯示最新 tzdb 為 **2026f（2026-10-27 發布）**。依 tzdata 套件「2026.6 ↔ 2026f」的命名慣例推定兩者對應；實作時以 `tzdata.IANA_VERSION` 屬性確認（本機 tzdata 2025c 已驗證該屬性存在且回傳 `2025c`）。
- **強制使用套件資料**：設定 `PYTHONTZPATH=""`（或在程式中只透過 tzdata 解析），避免 Linux 容器的系統 `/usr/share/zoneinfo` 與鎖定版本不一致。啟動時記錄 `tzdata.IANA_VERSION` 並放入結果 metadata。
- **歷史資料查證**（本機 tzdata 2025c，`zoneinfo` 逐小時掃描 1895–1991）：
  - `Asia/Taipei`：1896-01-01 起 CST +08:00（之前為 LMT +08:06）；**1937-10-01 起 JST +09:00，`dst()=0`（屬標準時）**；1945-09-21 回到 +08:00；夏令時間（`dst()=1h`）為 1946–1961、1974、1975、1979（1979-07-01～09-30）。與 `li-fa-he-xin.md` §2.8、§8.7 及 spec FR-002 一致。
  - `Asia/Shanghai`：1901 年前為 LMT +08:05:43（偏移含秒，見 R-08）；另有 1919、1940–1949、1986–1991 的夏令時間。
  - `Asia/Seoul`：1908 年 +08:30；1912–1954 年 +09:00；**1954-03-21～1961-08-10 為 +08:30**；另有多段夏令時間。US5 的首爾經度案例（中央經線 135°）`MUST` 選在 +09:00 期間，否則中央經線不是 135°。
  - `Asia/Ho_Chi_Minh`：在 +07／+08／+09 之間多次切換。
- **當地標準偏移與負 DST 規則（2026-12-16 核准，plan R3-06，SPEC-006）**：
  - **夏令時間量的來源（2026-12-23 修正，專案負責人核准，QA-001，規則版本 `1.0.1`）**：採 tzdb 原始規則的 SAVE，讀自鎖定的 `tzdata` 套件內附的 `tzdata.zi`（`timezone/tzdb_rules.py`，首次使用時載入並快取；檔案缺少或無法解析時直接報錯）。`utcoffset` 與時刻換算仍用 `ZoneInfo`，不新增依賴。**以下條文的 `dst()` 一律指 SAVE。**
    - 原因：TZif 檔不含標準時偏移，`ZoneInfo.dst()` 只是推估值，在雙重夏令時間（`Europe/London` 1944 年夏）或標準時變更與夏令時間同時發生時（`Europe/Vilnius` 1998 年夏、`America/Bahia_Banderas` 2010 年起的夏季）不正確。
    - 驗證：全部 598 個時區名稱在 1900–2100 年的每次轉換與各期間中點，標準時偏移加 SAVE 都等於 `utcoffset()`，SAVE 是否為 0 也都與 TZif 的 isdst 旗標一致（`tests/unit/calendar/test_tzdb_rules.py`）。
  - 當 `dst() > timedelta(0)` 時，屬正向夏令時間：`is_dst = True`、`standard_offset = utcoffset() - dst()`。
  - **負 DST（`dst() < timedelta(0)`，例如 `Europe/Dublin` 冬季）視為標準時間**：`is_dst = False`、`standard_offset = utcoffset()`（`dst() is None` 或 `dst() == 0` 亦同）。原因：IANA tzdb 將愛爾蘭法定標準時定義為夏季 IST（`+01:00`, `dst=0`），冬季 GMT（`+00:00`）反標為 `dst = -1h`；若機械式套用 `utcoffset - dst` 與 `bool(dst)`，會將冬季 12:00 GMT 誤撥快為 13:00 並誤報 `is_dst = True`、`DST_IN_EFFECT` 與 `DATE_AMBIGUOUS_UNDER_DST`，與 FR-003「扣除人為撥快的一小時」語意相反。
  - **實測紀錄**（`zoneinfo.ZoneInfo("Europe/Dublin")`，2026-12-15 第 3 輪審查實測）：
    - 冬季 `2024-01-15T12:00:00+00:00`：`utcoffset = +00:00`、`dst = -1h` → 依本規則 `is_dst = False`、`standard_offset = +00:00`、`local_standard = 2024-01-15T12:00:00`（不觸發 `DST_IN_EFFECT`）。
    - 夏季 `2024-07-15T12:00:00+01:00`：`utcoffset = +01:00`、`dst = 0` → `is_dst = False`、`standard_offset = +01:00`。
  - **南半球 DST 跨春節情境**：`Australia/Sydney`（夏季 10 月至隔年 4 月為 AEDT `+11:00`、`dst = +1h`、`standard_offset = +10:00`）在 **2024-02-10（正月初一）** 等級 C 查詢下，標準時刻窗口為 `2024-02-09 23:00`（農曆除夕）～`2024-02-10 22:59`（農曆初一）；在 `late_zi_day = no_advance` 下橫跨兩個農曆月，連帶驗證 `DATE_AMBIGUOUS_UNDER_DST` 與 `Evidence.lunar_month_source = null`（plan R3-02、R3-06）。
  - 本功能的測試至少涵蓋 `Asia/Taipei`、`Asia/Shanghai`、`Asia/Seoul`、`America/New_York`、`Europe/Dublin`（負 DST）與 `Australia/Sydney`（南半球 DST 跨春節）的已知轉換。
- **1970 年前資料的限制**：IANA tz 專案說明 1970 年前的資料可靠度較低〔本次抓取 tz-link 頁遇到轉址，未取得原文〕。本功能以 `Asia/Taipei` 的已知史實為驗收（與素材一致），其他地區的 1970 年前結果在 limitation 中提示「歷史時區資料以 IANA tzdb {版本} 為準」。
  - **實作後確認（T167，2026-12-17）**：`HISTORICAL_TZ_DATA_BASIS` 依**輸入民用日期**早於 1970-01-01 且時區名稱不是 `Asia/Taipei` 判定（`application/service.py`，data-model §1.5），`affected_fields = ["moment"]`。豁免只比對名稱字串：tzdb backward 連結 `ROC`（＝`Asia/Taipei`）不豁免，仍會附此限制說明（偏保守，不影響計算）。tzdb 版本固定為 `2026f`（tzdata 2026.6），並由 T165 golden snapshot 鎖定；系統不驗證 tzdb 1970 年前資料本身的史實正確性，除 `Asia/Taipei`（§2.8、§8.7 案例）與上方已查證的切換外，其他地區 1970 年前的偏移、夏令時間與 LMT 一律以 tzdb 為準。
- **「當地曆表可能不同」的時區清單**（規則版本的一部分）：`Asia/Seoul`、`Asia/Pyongyang`、`Asia/Ho_Chi_Minh`，以及 tzdb backward 連結 `Asia/Saigon`（＝`Asia/Ho_Chi_Minh`）與 `ROK`（＝`Asia/Seoul`；2026-12-17 專案負責人決定納入，因 `1.0.0` 尚未發布，於 `1.0.0` 內加入、不升版）。鎖定的 tzdata 2026.6（IANA `2026f`）中，指向上列 3 個正式時區的連結只有這 2 個（依套件 `tzdata.zi` 的 `L` 連結列查得，並以套件 `zones` 內全部 598 個名稱的 TZif 檔逐位元組比對交叉確認；`Asia/Pyongyang` 無連結）。只能依時區判定國別（因為輸入沒有國別欄位），屬已知限制；日本（`Asia/Tokyo`）不納入（2026-12-14 tasks 階段決議，專案負責人核准）：素材 `li-fa-he-xin.md` §10 只列越南與韓國，而且日本自 1873 年起官方改用公曆。
  - **實作後確認（T167，2026-12-17）**：判定是時區名稱與上列字串（原 4 個，2026-12-17 加入 `ROK` 後為 5 個）的精確比對（`data/local_lunar_table_regions.py`，T124；清單內容與雜湊由 T165 golden snapshot 鎖定）。因此：(1) 在韓國或越南出生、但輸入其他同偏移時區（例如以 `Asia/Tokyo` 表示 +09:00，或以 `Asia/Bangkok` 表示 +07:00）時不會出現 `LOCAL_LUNAR_TABLE_MAY_DIFFER`；(2) 反之，在上列時區出生但家族採中國曆表者仍會看到此旗標（僅為提醒，不改變結果）；(3) 鎖定的 tzdata 2026.6 另含 backward 連結 `ROK`（＝`Asia/Seoul`），本系統接受它為合法時區，但它**不在**清單內，所以不會出現此旗標——與 `Asia/Saigon` 納入清單的理由不一致，是否把 `ROK` 加入清單屬規則資料變更（依 FR-030／R-07 至少升 MINOR 並更新 snapshot），**待專案負責人決定**，T167 未變更清單。**後續決議（2026-12-17，專案負責人）**：`ROK` 納入清單；`1.0.0` 尚未發布，故在 `1.0.0` 內修正、不升版（此「首次發布前」例外已於同日寫回 spec FR-030 與 R-07，plan M3），並更新 T165 golden snapshot（清單與雜湊 `59e050d3…008a`）。另以 `test_flags.py` 檢查清單對鎖定 tzdata 的連結封閉（連結與其目標必須同在或同不在清單），日後升級 tzdata 若新增相關連結會測試失敗。
- **等級 B／C／D 窗口遇到 DST 切換或偏移變更**（T001 審查 SPEC-002；專案負責人 2026-12-15 核准，plan R2；spec FR-022）：
  - **定義**：窗口＝「當地鐘錶讀數落在窗口（時辰 `[開始整點, 結束整點)` 或整個民用日 `[00:00, 24:00)`）內的所有真實時刻」的集合。被跳過的鐘錶分鐘不產生任何時刻（排除）；重複的鐘錶分鐘產生兩個時刻（兩次都納入）。`occurrence` 不適用。這類輸入不回 `CAL_NONEXISTENT_LOCAL_TIME`／`CAL_AMBIGUOUS_LOCAL_TIME`；只有集合為空時回 `CAL_NONEXISTENT_LOCAL_TIME`，`details` 為 `offset_before`、`offset_after`、`gap_minutes`（R-10）。
  - 對外的 `window_start_utc`／`window_end_utc`（不含）為集合的最早時刻與最晚時刻的上界。整點切換、整點時辰邊界下（含台灣全部切換），時辰或整日窗口的集合都是連續區間；若某時區的非整點切換使集合不連續，候選、限制說明與旗標 `MUST` 以集合本身為準，不得把集合外的時刻納入判定。
  - 窗口換成當地標準時刻後跨兩個時辰時（例如 DST 結束日的晚子時），依 S-2 列為不可判定並附 `HOUR_AMBIGUOUS_UNDER_DST`。
  - **已查證的切換時刻**（本機 Python 3.12.10＋tzdata 2025c，以 `zoneinfo` 每 30 分鐘掃描；T010 鎖定 tzdata 2026f 後由 T088／T115 以鎖定版本再確認）：
    - `Asia/Taipei` 1979 DST 開始：UTC 1979-06-30 16:00，當地 1979-06-30 23:59:59（+08:00）之後直接是 1979-07-01 01:00（+09:00），即 **1979-07-01 00:00–00:59 不存在**（早子時整段不存在）。等級 C「1979-07-01、時辰不詳」的窗口為 UTC 1979-06-30 16:00～1979-07-01 15:00（23 小時）；等級 B「1979-07-01 早子時」的集合為空。
    - `Asia/Taipei` 1979 DST 結束：UTC 1979-09-30 15:00，當地 1979-09-30 23:59:59（+09:00）之後回到 1979-09-30 23:00（+08:00），即 **1979-09-30 23:00–23:59 出現兩次**（晚子時重複）。等級 B「1979-09-30 晚子時」的窗口為 UTC 1979-09-30 14:00～16:00，換成標準時刻為 22:00～24:00，跨亥時與晚子時；等級 C「1979-09-30、時辰不詳」的窗口為 UTC 1979-09-29 15:00～1979-09-30 16:00（25 小時）。
    - 1946–1961、1974、1975 的切換同樣在當地 00:00 前後（開始：00:00 → 01:00；結束：24:00 → 23:00）；1937-10-01 00:00（+08）→ 01:00（+09）；1945 年回到 +08:00 的切換為 UTC 1945-09-20 16:00，當地 **1945-09-21 01:00（+09）→ 00:00（+08）**，重複的是 1945-09-21 00:00–00:59（早子時）。
    - 整日不存在的例子：`Pacific/Apia` 2011-12-29 23:59:59（−10:00）之後直接是 2011-12-31 00:00（+14:00），**2011-12-30 整日不存在**；等級 C 輸入該日回 `CAL_NONEXISTENT_LOCAL_TIME`（`gap_minutes = 1440`）。
  - **鎖定版本再確認（T010，2026-12-16；T010a 寫回）**：在 `uv sync --locked` 建立的環境（CPython 3.14.9、tzdata 2026.6）中，以 `zoneinfo.reset_tzpath(to=[])` 強制只用 tzdata 套件，逐分鐘掃描：
    - `tzdata.IANA_VERSION == "2026f"`，證實「2026.6 ↔ 2026f」的推定。
    - `Asia/Taipei` 1979 DST 開始：UTC 1979-06-30 16:00，當地 23:59（+08:00，`dst = 0`）之後是 1979-07-01 01:00（+09:00，`dst = 1h`）；1979-07-01 00:00–00:59 的 60 分鐘中存在 0 分鐘。
    - `Asia/Taipei` 1979 DST 結束：UTC 1979-09-30 15:00，當地 23:59（+09:00，`dst = 1h`）之後回到 1979-09-30 23:00（+08:00，`dst = 0`）；1979-09-30 23:30 的 `fold = 0` 為 UTC 14:30、`fold = 1` 為 UTC 15:30。
    - `Pacific/Apia`：UTC 2011-12-30 10:00，當地 2011-12-29 23:59（−10:00，`dst = 1h`）之後是 2011-12-31 00:00（+14:00，`dst = 1h`）；2011-12-30 的 1,440 分鐘中存在 0 分鐘。
    - `Europe/Dublin` 負 DST：2024-01-15 12:00 為 `utcoffset = 0`、`dst = −1h`（GMT）；2024-07-15 12:00 為 `utcoffset = +1h`、`dst = 0`（IST）。與上方「當地標準偏移與負 DST 規則」的實測紀錄一致。
    - 以上結果與 tzdata 2025c 的研究期紀錄一致，沒有差異。
- **DST 期間（不限切換日）的日期與晚子時判定**（第 2 輪審查 SPEC-R2-001；專案負責人 2026-12-15 核准，plan R12；spec FR-022）：
  - **基準**：判定用日期、有效日期、日柱、原與有效農曆日期、時辰與晚子時一律以當地標準時刻判定（FR-003、`li-fa-he-xin.md` §8.7）。窗口的每個實際時刻 t 換成標準時刻 `s(t) = t + standard_offset(t)`，再依 `s(t)` 的日期、時辰與 `late_zi_day` 求判定用日期 `j(t)` 與有效日期 `e(t)`。集合 `{j(t)}`、`{e(t)}` 各只有一個值時才回傳；否則依它推得而值不唯一的欄位為 `null`、列入 `undetermined_fields`，並附 `DATE_AMBIGUOUS_UNDER_DST`（`affected_fields` 列出這些欄位）。不並列日柱候選（`CandidateSet` 只用於「節」交接）。
  - **等級 C／D 的既有慣例**（FR-022）：`s(t)` 落在輸入民用日期 D 當日晚子時 `[D 23:00, D+1 00:00)` 時，`e(t)` 以 D 計（不因 `advance` 並列 D+1）；`advance` 且這一段非空時輸出 `LATE_ZI_ADVANCE_POSSIBLE`。前一日 D−1 的晚子時（DST 期間鐘錶 D 00:00–00:59）不屬此慣例：`advance` 下 `e(t) = D`，`no_advance` 下 `e(t) = D − 1`。等級 B 沒有此慣例。
  - **已查證的窗口**（本機 Python 3.12.10＋tzdata 2025c，`zoneinfo` 逐分鐘列舉；T010 鎖定 tzdata 後由 T115 再確認）：
    - `Asia/Taipei` 1979-08-15 等級 C：集合 UTC `[1979-08-14T15:00Z, 1979-08-15T15:00Z)`（1,440 分鐘，連續；整段 +09:00 DST），標準時刻 08-14 23:00～08-15 22:59。`advance`：`{e} = {08-15}`、`{j} = {08-14, 08-15}`，不含 08-15 23:00–24:00 ⇒ 不輸出 `LATE_ZI_ADVANCE_POSSIBLE`。`no_advance`：`{e} = {08-14, 08-15}`。
    - 同日等級 B 鐘錶早子時：UTC `[08-14T15:00Z, 16:00Z)`，標準 08-14 23:00–23:59（前一日晚子時，`j = 08-14`）；鐘錶晚子時：UTC `[08-15T14:00Z, 15:00Z)`，標準 08-15 22:00–22:59（亥時）；鐘錶丑時：標準 08-15 00:00–01:59（跨早子時與丑時 → `HOUR_AMBIGUOUS_UNDER_DST`）。
    - 1979-09-30 等級 C：標準 09-29 23:00～09-30 23:59（含 09-30 晚子時，`advance` 下輸出 `LATE_ZI_ADVANCE_POSSIBLE`）；1979-07-01 等級 C：標準 07-01 00:00～22:59（日期唯一，不含 07-01 23:00–24:00）。
  - **`judgment_basis`**：等級 B 的時辰由鐘錶時辰換成標準時刻窗口後判定，值為 `local_standard_window`（原名 `clock_shichen_input` 會讓人以為時辰直接採用輸入，DST 期間並不成立）。
- **窗口對外表示的已知限制**（第 2 輪審查 SPEC-R2-003；plan R14；spec Assumptions「窗口的對外表示」）：`kind = window` 只輸出集合的起訖界與起點偏移。已查證兩個例子（同上環境）：
  - `Asia/Taipei` 1945-09-21 等級 C：集合 UTC `[1945-09-20T15:00Z, 1945-09-21T16:00Z)`（1,500 分鐘，連續）；前段 +09:00、後段 +08:00，兩段 `dst()` 都是 0；標準時刻全部落在 09-21（00:00–00:59 兩次，之後到 23:59）。回應只顯示起點 +09:00，且不輸出 `DST_IN_EFFECT`。
  - `America/St_Johns` 2010（切換在當地 00:01）：DST 結束為 UTC 2010-11-07 02:31（當地 00:00:59 −02:30 之後回到 2010-11-06 23:01 −03:30）。等級 C 2010-11-06 的集合為 `[11-06T02:30Z, 11-07T02:30Z) ∪ [11-07T02:31Z, 11-07T03:30Z)`（1,499 分鐘，空洞 1 分鐘）；2010-11-07 為 `[11-07T02:30Z, 02:31Z) ∪ [11-07T03:30Z, 11-08T03:30Z)`（1,441 分鐘，空洞 59 分鐘，空洞內的時刻屬 11-06 的鐘錶讀數）。兩者起點偏移都是 −02:30（DST）、標準偏移 −03:30。
  - 判定一律以完整集合為準，所以干支與限制說明不受影響；只有呈現與人工核對層面遺漏資訊。

## R-12 均時差的獨立參考

- 參考來源（2026-12-14 tasks 階段決議，專案負責人核准）：以 **PyEphem**（MIT，已隨 OD-06 核准；libastro 的 VSOP87，不依賴 JPL DE）計算均時差，由 `tools/build_eot_reference.py` 產生 fixture，各取 12 個月 × 每月 1 天、至少 3 個年份。NOAA Solar Calculator 的使用條款未查證，只在本機人工比對，不提交其資料。
- 容差：|EoT_ours − EoT_ref| ≤ 30 秒（參考來源與容差已寫入 spec Assumptions「均時差」，2026-12-15）。理由：spec 假設「精確到分鐘級即可」，而 30 秒保證四捨五入後到分鐘的總校正量與參考值最多差 1 分鐘。
- 經度修正量（台北 121.6 → +6.4、首爾 127.0 → −32.0、烏魯木齊 87.6 → −129.6 分鐘）是純算術，以素材 §8.6 的值驗收；國際換日線周邊（`UTC+13`／`+14` 配西經，如 `Pacific/Apia` `lon = -171.75`、`Pacific/Kiritimati` `lon = -157.3`）對 24 小時（86,400 秒）取最接近零的同餘差，避免偏移 −24 小時錯一日（2026-12-16，plan R3-05，SPEC-005）。
- **PyEphem 均時差方法（T143 確認，2026-12-17；`ephem` 4.2.1，`tools` group）**：
  - 公式：`EoT = 視太陽時 − 平太陽時 = (GAST − RA☉ + 12 h) − UT1`，換算為秒後正規化到 `[−12 h, +12 h)`。符號慣例：日晷快於鐘錶為正（11 月初約 +16 分鐘、2 月中約 −14 分鐘），與素材 §2.7「全年約 −14～+16 分鐘」一致。系統端（T151）使用同一公式：Skyfield 的 `Time.gast` 與太陽視赤經（真赤道與真春分點 of date），UT1 取 `Time.ut1` 的日內小時。
  - PyEphem 取值：GAST＝`ephem.Observer(lon=0, lat=0, elevation=0, pressure=0, date=d, epoch=d).sidereal_time()`（libastro `now_lst`：UT 日期的平恆星時加二分差）；RA☉＝`ephem.Sun().compute(observer).g_ra`（地心視赤經，epoch of date）。天體測量的 `a_ra` 缺光行差與章動（2024 年實測差約 1.5–2 秒），不使用。
  - 時間尺度：PyEphem 的日期是 UT（UT1），行星理論內部自加 `ephem.delta_t`。fixture 每列的 `instant_utc` 是本系統的 D-TIME 民用時刻，腳本換成同一物理時刻的 PyEphem UT：1972 年前相同（UT1）；2000 年 `TT = 民用 + 32.184 s + 32 s`（TAI−UTC，IERS Bulletin C）；2017 年起 `TT = 民用 + 69.184 s`；再以 `UT = TT − ephem.delta_t` 換回（ΔT 取自 PyEphem 自身，不取 Skyfield）。EoT 本身與民用時刻的標記方式無關，這一步只讓兩邊比較同一物理時刻（2100 年兩者相差約 156 秒，EoT 在這段時間內變化 < 0.1 秒）。
  - fixture（T144）：`backend/tests/reference/fixtures/equation_of_time.csv`＋provenance，由 `tools/build_eot_reference.py` 1.0.0 產生；1900、1950、2000、2024、2100 年 × 12 個月（每月 15 日 04:00:00 民用 UTC，即 UTC+8 正午），共 60 列，EoT 記到 0.01 秒。
  - NOAA 本機人工比對（未提交、未連網）：在系統暫存資料夾以 NOAA Solar Calculator 試算表公開的均時差公式重算同 60 個時刻，與 PyEphem 最大差 3.23 秒。

## R-13 獨立參考 fixture：來源、產生、儲存與授權

> **2026-12-14 修訂（OD-06）**：專案負責人要求參考資料改用**允許商業轉散布的開放授權來源**。HKO 資料不提交、不在 CI 使用。以下來源經開源參考調查實測（下載、比對腳本放在 scratchpad，未進 repo）。

| 用途 | 角色 | 來源 | 時間尺度／捨入 | 覆蓋 | 授權與轉散布 |
|---|---|---|---|---|---|
| SC-002 農曆月首與閏月 | 主要 | **.NET `ChineseLunisolarCalendar.s_yinfo`**（dotnet/runtime，從 `.cs` 原始碼解析）。原始碼註明資料與 Calendrical Calculations（Reingold & Dershowitz）及汪建民《新編萬年曆》相符；1906 年依史實修正 | 日期 | 公曆 1901-02-19～2101-01-28（2101-01-29 為下一個正月初一） | MIT（`LICENSE.TXT` 與檔頭） |
| SC-002 農曆 | 交叉 | **寿星萬年曆**（`lunar_python`，6tail，版本鎖定）。1960 年前為低精度算法加史表修正，1960 年後為 VSOP87／ELP 截斷算法；不使用 JPL DE | 日期 | 1899–2101 以後，逐日 | lunar_python 為 MIT；上游寿星原作者只寫「开放所有源代码，供爱好者学习参考」，沒有明確授權（見下方「授權風險」） |
| SC-002 農曆 | 官方抽樣 | **CWA（中央氣象署）國農曆對照**，data.gov.tw 資料集 157677 | 日期 | 2022–2050 逐日 | 政府資料開放授權條款第 1 版：允許任何目的利用與散布，**必須顯名**；與 CC BY 4.0 相容 |
| SC-002 農曆 1899–1900 | 人工查核 | 中央研究院「兩千年中西曆轉換」 | 日期 | 1898-12～1900-12 | 頁面未載明條款；只做人工查核並記錄結果，**不提交其資料** |
| SC-001／SC-005 節氣 | 主要 | **寿星**（`lunar_python` 的 `Lunar.getJieQiTable()`）。> 2026 年以它自己的 `ShouXingUtil.dtT` 換回 TT 後記錄 | ≤ 2026 年：來源自身的 UT（寿星以自身 ΔT 換算；1972 年前即 UT1）；> 2026 年：以寿星 `dtT` 換回 TT，再依 D-TIME 定義式 `UTC = TT − 69.184 s`；秒。所需 ΔT 一律取自來源自身，`MUST NOT` 取自 Skyfield（R-04，2026-12-15 補正 I2） | 1899–2101 全期。fixture 涵蓋：① SC-001 抽樣 1900、1910……2100（21 年）＋2024、2025 的全 24 節氣，共 552 筆；② SC-005 其餘年份 1900–2100 的全部「節」（全範圍合計約 2,412 個「節」，D2，2026-12-15）；③ 區間端點 1899-12 的大雪（與 1899 冬至）及 2101-01 的小寒 | 同上 |
| SC-001／SC-005 節氣 | 交叉 | **PyEphem**（`ephem`，libastro 的 VSOP87；不使用 JPL DE），自寫求根找黃經 15° 倍數 | UT 加 `ephem.delta_t` 換回 TT；秒 | SC-001 抽樣年份全 24 節氣（552 筆），以及 SC-005 全範圍 1900–2100 的全部「節」與區間端點（與寿星 fixture 的列集合相同；2026-12-15 擴大，plan R1）。不參與捨入模糊判定 | MIT（libastro 與 Python 包裝） |
| SC-001 節氣 | 官方抽樣 | **USNO API** `/api/seasons`（只有春分、夏至、秋分、冬至） | UT1（1972 年前為實測 UT1；1972–2026 年與 UTC 差 < 0.9 秒），分鐘 | **1900–2026**（取 SC-001 抽樣年份中 ≤ 2026 年者；2026-12-16 修訂，plan R3-12） | 美國政府網站，頁面沒有授權聲明；聯邦政府著作原則上不受著作權保護〔未逐字查證〕 |
| SC-001 節氣 | 官方抽樣 | **CWA 節氣與朔望**（data.gov.tw 資料集 157677） | UTC+8，分鐘 | 2026–2028，全部 24 節氣 | 政府資料開放授權條款第 1 版（顯名） |
| 節氣（選用） | 第三方輔助 | JPL Horizons（DE441，與本系統同族星曆，只能抓坐標框架、章動、光行差的實作錯誤） | TT | 任意 | 沒找到授權條款；只在本機比對，不提交 |
| 素材基準 | — | `li-fa-he-xin.md` §8.2：2024 立春 = 台灣時間 2024-02-04 16:27 | UTC+8，分鐘 | 1 筆 | 專案素材 |
| 干支與範例 | — | 八字素材 §19 案例 1–6、`li-fa-he-xin.md` §8.1–§8.5、§8.7、§11 | — | — | 專案素材 |
| 素材四柱基準案例的獨立交叉核對（憲法 V-3） | 交叉 | **寿星**（`lunar_python` 的 `EightChar`），依各案例設定明確指定晚子時 sect；時辰不詳的案例只輸出年、月、日柱（與農曆日期） | UTC+8 民用時刻 | 素材案例與 spec 驗收案例（見下方「素材基準案例交叉核對」） | 同上 |

- **排除的來源**：
  - HKO：商業用途需書面授權（OD-06）。
  - ICU `ChineseCalendar`：實測與 HKO 有 11 個月不一致，其中 3 個是閏月位置錯（1917、1922、1987）。
  - IMCCE（INPOP）：商業或專業用途需授權。
  - cnLunar：資料抄自 HKO，不獨立，而且有授權鏈問題。
  - LunarCalendar（wolfhong）：月大小表來源不明，2024-05 後沒有更新。
  - zhdate、lunardate、ytliu0/ChineseCalendar：GPL-3.0。
  - astronomia：PyPI 與 GitHub 的授權互相矛盾。
- **實測一致性**（2026-12-14，僅本機比對，HKO 資料未進 repo）：
  - .NET 與寿星的月首和 HKO 1901–2100 的 2,474 個月首比對，各只差 2057-09 一個月（見 R-06）。
  - 寿星與 Skyfield＋DE440s 的節氣，1900–2100 每 10 年抽一年共 504 個，以 TT 比較約 ±3 秒；PyEphem 約 ±17 秒，都遠小於 ±1 分鐘。
  - CWA 2022–2050 的 359 個月首與 HKO 完全一致。
  - **全範圍量測**（T001 設計定案審查，2026-12-15；審查者在系統暫存資料夾以 `lunar_python` 1.5.0、Skyfield 1.55＋DE440s 依 R-03 方法寫的原型，非正式實作）：寿星 vs 本系統方法，1900–2100 全部 2,412 個「節」，TT 最大差 2.77 秒（p99 1.95 秒）；民用時刻最大差見 R-08「門檻餘裕」；模糊占比 18.1%。此量測使用被測系統的天文引擎，只說明寿星與實作預期一致，**不能**作為寿星的獨立核對證據（獨立核對由 PyEphem 全範圍交叉與官方抽樣負責）。正式值由 T043、T102 重新量測；1900–2100 全範圍正式結果（T114）見 R-08「US2 SC-005 全範圍結果」。
- **兩個來源的獨立性**：.NET（Calendrical Calculations 傳承）與寿星（許剑伟的算法傳承）是兩條不同的算法傳承，都不依賴 JPL DE，可視為相互獨立。但兩者在 1929 年前都依歷史曆書校正，所以對「現代規則」本身不構成獨立驗證，這正是 OD-03 選項 H 處理的範圍。
- **憲法原則 V 的適用解讀（專案負責人 2026-12-14 認可；2026-12-15 依 T001 審查 SPEC-003 強化，plan R1）**：原則 V 要求邊界斷言使用「經獨立天文權威來源核對之參考交接時刻」。本專案的解讀是：
  - 寿星與 PyEphem 是兩個互相獨立、都不依賴 JPL DE 的天文算法。**SC-001 抽樣年份的全 24 節氣與 SC-005 全範圍 1900–2100 的每一個「節」，都同時有這兩個來源的逐筆參考時刻，並互相核對 ±60 秒**（T051）；不再有只依賴單一來源的參考時刻（2026-12-14 版本中約 2,136 個非抽樣年份的「節」只有寿星，已補正）。
  - 這些時刻再經官方來源（USNO 二分二至 1900–2026 抽樣年份、CWA 2026–2028 全 24 節氣）抽樣核對（必過）；
  - 三者合起來符合「經獨立天文權威來源核對」的要求。
  
  因此**官方抽樣比對 `MUST` 列為必過測試**，不得只當參考。USNO 與 CWA 的規則（2026-12-16 修訂，plan TD-4、R3-12）：USNO 1900–2026 抽樣年份與 CWA 2026–2028 全 24 節氣一律必須 `|Δ| ≤ 60 秒`（必過）；遠期（> 2026）由寿星＋PyEphem 雙算法於 TT 尺度交叉核對，移除 > 2026 年 USNO ΔT 量化公式與 NASA GSFC 依賴。除 R-08 捨入模糊政策處理的情況外，任何來源之間相差超過 1 分鐘，`MUST` 停止並提報專案負責人，不得放寬容差（R-04）。
- **參考時刻的捨入模糊**：主要參考（寿星）秒數與 :30 相差 ≤ 5 秒的交接時刻依 R-08「捨入模糊政策」（plan TD-6，2026-12-15 修訂）處理；寿星節氣 fixture `MUST` 帶 `rounding_ambiguous`、`T_low`、`T_high` 欄位，provenance 記錄測試政策版本與門檻。PyEphem fixture 不帶這些欄位，也不參與判定。
- **素材基準案例交叉核對**（憲法 V-3；2026-12-14 補正，專案負責人核准）：
  - 素材所列的預期四柱（八字素材 §19 案例 1–6；`li-fa-he-xin.md` §8.1 阿哲 1996-06-18 → 丙子年／甲午月／丙戌日，時辰不詳；§8.2 2024-02-04 16:00／17:00；§8.3 2025-01-30）與 spec 驗收案例（US2 #2 的 1949-10-01、2000-01-01；US2 #3 的晚子時設定變體；US3 #2 的立春交接日前後兩組候選；「春節在立春之後」2024-02-05 12:00）原本只與本系統比對。
  - **2026-12-15 補入**（C2）：§11.3 的 22:59、23:00、23:59、00:00、00:59、01:00 六個時刻（含日柱；日期由 T049a 選一個非節交接的連續兩日並記入 provenance）；2024-02-29、2000-02-29 的四柱；1900-01-01 的己亥年柱（1900 立春前）；2100-12-31 23:30 晚子時進日（日柱為 2101-01-01）；除夕 2024-02-09 23:30（四柱與原農曆日期）；US3 #3（只知辰時，時辰內有節交接與沒有節交接的日期）與 US3 #5（等級 D，「節」交接日）的候選年月柱。候選年月柱以 `lunar_python` 在候選窗口的起點與終點各算一次取得（例如辰時 07:00 與 08:59、整日 00:00 與 23:59），這是查詢來源本身的結果，不是在 tools 內自寫規則。
  - 無法以 `lunar_python` 表達的案例或欄位（例如除夕的有效農曆日期若無對應 API），產品測試（tasks T106、T120）的預期值以字面量撰寫並附推導出處，`MUST NOT` 由被測系統產生（同 T021、T088、T103）。
  - `tools/build_sexagenary_cases_shouxing.py`（`MUST NOT` import `hbof`）以 `lunar_python` 的 `EightChar` 計算上述案例，依各案例設定明確指定晚子時 sect；時辰不詳的案例只輸出年、月、日柱。產生 `fixtures/sexagenary_cases.csv`＋provenance。
  - 若某案例的設定組合無法以 `lunar_python` 的 sect 直接表達，該欄位在 fixture 標為 `not_covered` 並在 provenance 列出原因，`MUST NOT` 在 tools 內以自寫規則補算；該欄位改由字面量規則測試（tasks T105）涵蓋，並列入測試報告。
  - **寿星與 spec 的語意差異**（T001 審查 SPEC-004 實測 `lunar_python` 1.5.0；plan R3，2026-12-15；T049a `MUST` 在鎖定版本上重新確認並記入 provenance）：
    1. **精確秒 vs 捨入到分鐘**：寿星的年柱與月柱以節氣**精確秒**比較（2024 立春寿星為 16:27:07，16:27:00 仍回癸卯年、乙丑月），spec 則以捨入到分鐘、左閉右開判定（FR-006–FR-008）。因此 US3 #3／#5 的候選窗口案例 `MUST` 選用：節交接精確時刻距窗口兩端各 ≥ 2 分鐘、且不屬捨入模糊（寿星秒數 `|sec − 30| > 5`）、時區為 `Asia/Taipei` 且日期不在 DST 期間或 1937–1945 東九區期間；選取理由記入 provenance。「時辰內沒有節交接」的對照日期同樣避開 DST 期間。
    2. **sect 對照**：`EightChar` sect=1 ＝「進一日＋次日日干推時干」（`advance` 搭配 `follow_day_pillar` 或 `next_day`；2024-02-10 23:30 → 乙巳日、丙子時）；sect=2 ＝「不進日＋次日日干推時干」（`no_advance＋next_day`；→ 甲辰日、丙子時）。無法表達的結果組合為「不進日＋當日日干推時干」（`no_advance＋follow_day_pillar`，與 `no_advance＋original_day` 結果相同；US2 #3 主案例的甲子時）與「進一日＋原日干推時干」（`advance＋original_day`）：這兩種的**時柱**標 `not_covered`（日柱可分別以 sect=2、sect=1 取得）。
    3. **除夕的農曆年界年柱**：寿星沒有「有效農曆日期（晚子時進位後）的農曆年界」API。`getYearInGanZhi()` 依民用日期的農曆年（除夕 2024-02-09 23:30 回癸卯），`getYearInGanZhiExact()` 依立春精確時刻（同日回甲辰），兩者都不是 spec 預設進位後的農曆年界（甲辰）。因此除夕案例的 `year_pillar_lunar_new_year` 與有效農曆日期**一併**標 `not_covered`，`MUST NOT` 以上述任一 API 代替；改由 T105、T106 的字面量預期值涵蓋。
  - `test_material_vs_independent.py` 只比對 fixture 與素材值，不使用產品程式碼。任何不一致 ⇒ 停止並提報專案負責人，先查證並修正素材（憲法原則 V），再更新測試。已知一例在實作前即處理完畢：T001 審查（2026-12-15）以五鼠遁與寿星查出八字素材 §19 案例 4 時柱應為丙午（素材原寫戊午），負責人已於 2026-12-15 核准更正素材（plan R0），素材升為 `version: 2.1.1` 並在 §19 加勘誤註記（plan R16）；T049b 的素材字面表以更正後的值撰寫，並註明所依據的素材版本 2.1.1。
  - 產品測試（tasks T106、T120）的素材案例以此 fixture 為已交叉核對的預期值。
- **授權風險**（不構成法律意見）：
  - 寿星原始碼的上游沒有明確授權，`lunar_python` 以 MIT 發布，授權鏈可能有疑慮。
  - .NET 表的資料源自 Calendrical Calculations 的計算結果與汪建民的著作；CC 程式本身的授權未查證。
  - 本專案只提交衍生的日期與時刻事實，不提交任何來源的程式碼或原始檔。若將來商業化前需要更確定的結論，建議專案負責人諮詢律師。
- **fixture 產生方式**：
  - 產生腳本放在 `backend/tests/reference/tools/`，**禁止 import 產品程式碼**（以一個測試掃描 `tools/` 的 import 來強制），避免被測系統參與產生基準（憲法原則 V）。
  - 同一測試（`test_tools_independence.py`）另**全面禁止** `tools/**` import 被測系統的天文引擎 `skyfield`、`jplephem`（含 `importlib`／`__import__` 形式），**不再保留任何檔名豁免**（2026-12-16 修訂，plan R3-14；已移除 `dump_skyfield_delta_t.py` 與豁免白名單）。
  - 原始下載檔放在 git-ignored 的 `backend/.cache/reference-raw/`，並在 provenance 記錄 SHA-256。
- **儲存格式**：
  - `backend/tests/reference/fixtures/solar_terms.csv`（寿星）：`year, term_code, longitude_deg, sc001_sample, instant_utc（到秒）, rounded_minute_utc, rounding_ambiguous, T_low, T_high, source, time_scale, rounding`。`sc001_sample` 標示是否屬 SC-001 抽樣年份（抽樣年份含全 24 節氣，其他年份只含「節」，D2）；`rounding_ambiguous`、`T_low`、`T_high` 見 R-08，provenance 記錄測試政策版本與門檻（5 秒）。
  - `solar_terms_pyephem.csv`：與 `solar_terms.csv` 相同的列集合（SC-001 抽樣年份全 24 節氣＋1900–2100 其餘年份的全部「節」與區間端點，plan R1），不含捨入模糊欄位。
  - `lunar_month_starts.csv`：`lunar_year, month, is_leap, start_date, days, source`。逐日比對時由月首展開，資訊與逐日表等價，但檔案只有約 2,500 列。
  - `sexagenary_cases.csv`：`case_id, material_ref, local_datetime（UTC+8 民用，時辰不詳者只到日）, settings, year_pillar_lichun, year_pillar_lunar_new_year, month_pillar, day_pillar, hour_pillar, lunar_date, coverage_notes`（`not_covered` 欄位見上方「素材基準案例交叉核對」）。
  - `equation_of_time.csv` 等。
  - 每個 CSV 旁邊放一個 `*.provenance.json`：來源名稱、URL、查詢參數、取得時間、原始檔 SHA-256、產生腳本版本、時間尺度、捨入方式、授權說明與出處聲明。案例取自專案素材的 fixture（`sexagenary_cases.csv`）另記錄所依據的素材檔名、章節、素材檔頭的 `version`（八字素材目前為 2.1.1）與該素材檔的 git blob SHA，讓素材勘誤前後的 fixture 可以區分（第 2 輪審查 SPEC-R2-005，plan R16）。
- **產生 fixture 的工具依賴**（OD-06 核准，只在 `tools` dependency group，不進 runtime image）：`lunar_python`（MIT）、`ephem`（MIT）。.NET 表從 dotnet/runtime 的 `.cs` 原始檔解析，不需要依賴；USNO 與 CWA 資料集中繼資料／授權頁以標準庫 `urllib` 下載；CWA 兩個資料檔因憑證問題改以 `curl` 下載（見下方「2C 實作結果」）。版本在 Setup 任務鎖定，並寫入 provenance。
  - **T008 查證與鎖定結果（2026-12-16；T010a 寫回）**：
    - `lunar_python` **1.5.0**：PyPI 最新穩定版（上傳 2026-12-10）；`license: MIT`，classifier 為 `License :: OSI Approved :: MIT License`；`requires_python >=3.8`，classifiers 只列到 3.13。PyPI 只提供 sdist；sdist 為純 Python（setuptools，套件內只有 `.py`，沒有 C 擴充）。Windows CPython 3.14.9 以 uv 建置並安裝成功，可 import 並計算（2024 立春為 `2024-02-04 16:27:07`）。Linux 安裝同一份純 Python sdist（uv 對 `x86_64-manylinux_2_28`、Python 3.14 的 dry-run 解析成功）。
    - `ephem` **4.2.1**：PyPI 最新穩定版（上傳 2026-02-28）；`license: MIT`，classifiers 含 3.14。有 `cp314-cp314-win_amd64` 與 `cp314-cp314-manylinux2014_x86_64`（同時標 manylinux_2_17／2_28）wheel；Windows 3.14.9 安裝與 import 成功（`ephem.delta_t`、`next_vernal_equinox` 可用）。
    - 兩者以 `==` 鎖定在 `backend/pyproject.toml` 的 `tools` group。`uv.lock` 以 `required-environments`（Windows AMD64、Linux x86_64）加上 `no-build-package = ["numpy", "ephem"]` 確保兩個平台都以 wheel 安裝這兩個二進位套件。⛔ 停止規則未觸發。
- **授權決策（OD-06，2026-12-14 核准）**：
  - 提交「衍生的精簡事實表」（月首日期、節氣時刻）；**不提交任何原始檔**。
  - `backend/tests/reference/fixtures/THIRD_PARTY_NOTICES.md` 收錄：.NET、`lunar_python`、PyEphem 的 MIT 授權聲明；CWA 依政府資料開放授權條款附件格式的顯名；USNO 的出處說明。
  - HKO 與中研院的資料不提交、不在 CI 使用。
  - CI 平常只讀已提交的 fixture，不需要連網下載參考資料；只有重新產生 fixture 時才執行 `tools/` 腳本。
- **2C 實作結果（2026-12-16；T049b、T052 寫回）**：以下數字皆由 `backend/tests/reference/tools/` 腳本實際執行與 `tests/reference` 測試量得；來源 URL、釘選版本、取得時間與原始檔 SHA-256 見各 fixture 的 `*.provenance.json`。
  - **fixture 與來源**：
    - `lunar_month_starts_dotnet.csv`（T047）：dotnet/runtime 釘選 commit `416e56b259b60f2d478dd1975247c081d991fc41`（2026-12-16 main HEAD；該檔 blob 與最後修改 commit `51ec0547`〔#107038，2057 年八、九月修正〕相同），2,473 個月、73 個閏月，公曆 1901-02-19～2101-01-28。腳本另讀同 commit 的 `EastAsianLunisolarCalendar.cs` 確認欄位語意（`mask >>= (month - 1)`；`GetLeapMonth` 回 `LM + 1`），並逐列核對 `.cs` 行尾註解的各月日數與年總日數。
    - `lunar_month_starts_shouxing.csv`（T048）：`lunar_python` 1.5.0，2,513 個月，1898-12-13（含 1898 冬至 12-22 的十一月）～2102-02-16（農曆 2101 年末月）。
    - `solar_terms.csv`（T043）：2,727 列＝抽樣 23 年 × 24（552）＋其餘年份的「節」（2,136）＋區間端點 3 列（1899 大雪、1899 冬至、2101 小寒）＋2026–2028 的中氣 36 列。最後一類為本次新增：讓 CWA 2026–2028 全 24 節氣（R-04「必過」）都有寿星與 PyEphem 對應列；`sc001_sample = false`，使用端須依 `term_code` 區分節與中氣。腳本使用 `LunarYear.getJieQiJulianDays()` 的浮點 JD，並逐列斷言四捨五入到秒後等於 `Lunar.getJieQiTable()`。
    - `solar_terms_pyephem.csv`（T044）：`ephem` 4.2.1，與寿星相同的 2,727 列。黃經採 `Sun.compute(d, epoch=d)` 的 `g_ra`／`g_dec` 經 `Ecliptic(..., epoch=d)`；改用 astrometric `a_ra`／`a_dec` 會使 2024 立春早約 10 分鐘（實測 −600 秒），已排除。
    - `solar_terms_usno.csv`（T045）：USNO `/api/seasons?year=YYYY`（apiversion 4.0.1），1900、1910……2020、2024、2025 共 15 年 × 4 = 60 列。
    - `sexagenary_cases.csv`（T049a）：32 列；素材版本見下。
    - `cwa_solar_terms_2026_2028.csv`（T046）：CWA `A-A0087-003` 節氣發生日期及時刻資料，2026–2028 全 24 節氣共 72 列（UTC+8 分鐘，換成 UTC 記錄）。
    - `cwa_lunar_2022_2050.csv`（T046）：CWA `A-A0087-001` 國農曆日期對照（2022-01-01～2050-12-31 逐日），取初一為月首共 359 個月（2022-01-03 起；含 11 個閏月，閏月寫作「閏N」），最後一個月（2050-12-14 起）跨出資料範圍，月長留空。
  - **捨入模糊實測**（測試政策 `rounding-ambiguity@2026-12-15`，門檻 5 秒；T043）：1900–2100 全部 2,412 個「節」中 437 個屬模糊，占 **18.12%**（全部 2,727 列中 491 個）；與 T001 原型的 18.1% 及整數秒理論值 11/60 ≈ 18.3% 一致。判定依寿星時刻四捨五入到整秒後的秒數（與 `lunar_python` 對外輸出相同）。
  - **T049b 素材 vs 寿星**：51 個素材字面值中，48 個逐欄比對**全部一致**（含 §19 案例 4 更正後的 `癸卯 乙丑 丁酉 丙午`）；⛔ 未觸發。fixture provenance 記錄的八字素材版本為 `2.1.1`（git blob `3a561b25…`），曆法核心 `li-fa-he-xin.md` 沒有 front matter 版本（blob `5cb48802…`）。
    - `not_covered`、未比對的 3 個素材字面值（改由 T105／T106 字面量涵蓋，測試以 `NotCoveredReport` 警告列入報告）：US2 #3 `us2_3_no_advance.hour_pillar`（素材預期甲子；不進日＋跟隨日柱無法以 sect 表達）、除夕 `edge_chuxi_2024_02_09_2330.year_pillar_lunar_new_year`（預期甲辰）與 `.effective_lunar_date`（預期甲辰年正月初一）。
    - fixture 另有 4 個沒有素材字面值的 `not_covered` 欄位（`effective_lunar_date`，晚子時進一日後的有效農曆日期無 `lunar_python` API）：`bazi_s19_c3`、`us2_4_2300`、`us2_4_2359`、`edge_2100_12_31_2330`。
    - 在 `lunar_python` 1.5.0 上重新確認寿星語意（T049a (a)(b)(c)）：2024 立春精確時刻 16:27:07，16:27:00 與 16:27:06 仍回癸卯年、乙丑月；sect=1 於 2024-02-10 23:30 回乙巳日丙子時、sect=2 回甲辰日丙子時；除夕 23:30 `getYearInGanZhi()` 回癸卯、`getYearInGanZhiExact()` 回甲辰；未呼叫 `setSect` 時 EightChar 預設 sect 為 2（故每案明確指定）。
    - 案例選取（記入 provenance）：§11.3 六時刻用 2024-06-18／19（兩日皆無節氣）；US3 #3 有節交接者為 2000-10-08 寒露 07:38:13（距辰時兩端 38.22／80.78 分鐘、秒數 13），無節交接者為 2024-06-18；US3 #5 為 2024-03-05 驚蟄 10:22:45（農曆輸入甲辰年正月廿五，距兩端 622.75／816.25 分鐘、秒數 45）。
  - **T052 交叉核對**（`tests/reference/test_fixture_cross_source.py`）：
    - 寿星 vs PyEphem（TT，各自 ΔT）：2,727 列列集合完全相同；最大 |Δ| **18.44 秒**（1922 小暑），p99 15.85 秒、中位數 5.68 秒。分期最大：1899–1971 18.44 秒、1972–2016 12.03 秒、2017–2026 10.78 秒、2027–2101 17.54 秒。民用欄位最大差 19 秒。
    - 寿星 vs USNO（1900–2026 抽樣年份二分二至，60 列）：最大 |Δ| **35 秒**（2024 冬至；USNO 只到分鐘）。
    - .NET vs 寿星（1901-02-19～2101-01-28）：2,473 個月的月首、閏月與大小月**完全一致**（含 2057-09-29、2033 閏十一月、2025 閏六月）。
    - 寿星 vs CWA 2026–2028（全 24 節氣，72 列；CWA UTC+8 分鐘換 UTC，對寿星民用時刻）：最大 |Δ| **35 秒**（2027 立冬，CWA 早 35 秒），中位數 13.5 秒；負 40 列、正 28 列、0 秒 4 列。CWA 未說明分鐘為四捨五入或截斷。
    - .NET vs CWA（月首在 2022–2050 者）：**359 個月首完全一致**，11 個閏月位置一致（2023 閏二月、2025 閏六月、2028 閏五月、2031 閏三月、2033 閏十一月、2036 閏六月、2039 閏五月、2042 閏二月、2044 閏七月、2047 閏五月、2050 閏三月），358 個完整月的大小月亦一致。
    - 以上五項皆 ≤ 60 秒、月首與閏月無差異，⛔ 未觸發。
  - **T046 CWA 下載方式（專案負責人 2026-12-16 決定）**：data.gov.tw 資料集 157677 的中繼資料與授權頁由 `fetch_cwa_calendar.py` 以 Python https 正常取得。實際資料檔位於 `opendata.cwa.gov.tw`（經 1 次轉址至 `cwaopendata.s3.ap-northeast-1.amazonaws.com`），其憑證在 Python 3.14 預設的 `VERIFY_X509_STRICT` 驗證下失敗（`CERTIFICATE_VERIFY_FAILED: Missing Subject Key Identifier`）；放寬 Python TLS 驗證未獲許可。負責人決定改以 `curl` 使用其正常憑證驗證（Windows `curl.exe` 8.13.0，Schannel／系統憑證庫；**未**使用 `-k`／`--insecure` 或任何其他放寬）手動下載兩個資料檔到 git-ignored 的 `backend/.cache/reference-raw/cwa/`，並以 `--write-out '%{json}'` 留下 `<resource>.curl.json` 紀錄（取得時間 UTC、HTTP 狀態、轉址後 URL、`ssl_verify_result`）。腳本（1.1.0）不呼叫外部程式，只以 `--raw-dir` 讀本機原始檔，並檢查請求 URL 等於中繼資料公布的下載網址、HTTP 200、`ssl_verify_result = 0`、位元組數相符後才產生 fixture。取得紀錄（2026-12-16，皆 HTTP 200）：`A-A0087-003` 於 14:44:44Z，18,216 bytes，SHA-256 `6329bacb7bbb319dbaeac0c3f51da62bb9561f7de91b80c5212cd26ca4318262`；`A-A0087-001` 於 14:44:45Z，318,155 bytes，SHA-256 `1977895ede93d8cac33355fa5d51cd021f384c1298e46c075b81d8be99d576be`。以上與 provenance 的 `raw_download` 一致（共用存取金鑰已遮蔽）。

## R-14 效能與並發（SC-009：95% < 1 秒）

- **星曆與執行模型（2026-12-16 補齊，plan R3-11，SPEC-011）**：
  - 星曆檔在應用程式啟動時載入一次（jplephem 以 memory map 讀取）；Skyfield timescale 也只建立一次。
  - **FastAPI 路由採同步 `def`**：所有計算端點宣告為同步 `def`（交由 AnyIO threadpool 執行），避免冷年份 CPU 求根阻塞 asyncio event loop 與 `/healthz` 健康探測。
  - **年度快取與 `threading.Lock`**：每年的 24 節氣與農曆月表以行程內快取保存（1899–2101 共 203 年，記憶體可忽略），並以 **per-year `threading.Lock`** 保護冷 miss（double-checked locking），防止多執行緒同時針對同一冷年份重複求根並隔離共用 Skyfield `Timescale`／`SPK` 物件的並發競態。
  - **Skyfield＋NumPy 向量化求根**：`events.py` 以 NumPy 向量化批次求值計算單年 24 節氣與朔（見 R-03），大幅降低冷年份計算延遲與 CI 執行時間。
  - **多執行緒並發測試**：於整合測試加入多執行緒同時請求相同冷年份與不同冷年份的並發測試，確認無競態例外、結果逐位元組一致且不阻塞 `/healthz`。
- **冷請求與可選暖身**：
  - 冷請求的最壞情況：需要相鄰兩年的節氣與一個農曆年的朔＋中氣；經 NumPy 向量化求根加速後，冷延遲預期遠低於 1 秒〔實作時以 `tests/perf` 實測記錄〕。
  - 可選的啟動暖身：`HBOF_WARMUP_YEARS` 可在正式部署啟動 lifespan 階段預先計算指定年份範圍（例 `1950-2030`）；預設關閉，避免拖慢單元／契約測試啟動。
- **驗證與 CI 共享 runner 門檻**：`tests/perf/test_latency.py` 以 1,000 筆隨機合成輸入（固定 seed）量測行程內冷／熱 p95 < 1 秒；HTTP 層另做 smoke 量測。CI 共享虛擬化 runner 的 CPU 效能波動較大，CI 仍執行並記錄完整統計（冷／熱 p50／p95／max），p95 > 1 秒時標記失敗（搭配向量化求根保留充足安全餘裕）。
- **SC-009 量測條件**（2026-12-14 補正，專案負責人核准；2026-12-15 由 spec SC-009 引用）：
  - 單一 worker 行程。
  - 啟動並完成星曆載入（暖身）之後才開始計時；年度快取分別量測**冷**（新建 service、快取為空）與**熱**（同一批輸入已跑過一次）兩種狀態，兩者的 p95 都 `MUST` < 1 秒。
  - 1,000 筆**依序**送出的請求，輸入為固定 seed 產生的合成資料（涵蓋等級 A–D、農曆輸入、啟用真太陽時，年份分散於 1900–2100）。
  - 行程內 service 量測與 HTTP smoke 量測在相同條件下進行；HTTP smoke 的門檻同樣是 p95 < 1 秒。
  - 量測結果（硬體摘要、冷／熱 p50／p95／max）記入 R-14（tasks T167）。
- **實測結果（T159，2026-12-17；T167 寫回）**：
  - 指令：`uv run --no-sync pytest -q -p no:cacheprovider -m perf tests/perf -s -rA`（`tests/perf/test_latency.py`；3 passed，134.4 s）。
  - 環境：Windows 10（10.0.19045）AMD64、Intel Core i5-9400F @ 2.90 GHz（6 邏輯 CPU）、32 GB RAM；CPython 3.14.9、skyfield 1.55、numpy 2.5.5、tzdata 2026.6、DE440s；單一行程，未設定 `HBOF_WARMUP_YEARS`。
  - 輸入：seed `20261217`，1,000 筆依序送出的 `POST /birth-moment` 合成請求（等級 A 公曆、等級 A 農曆、等級 A 啟用真太陽時、等級 B、等級 C、等級 D 各約 1/6，年份 1900–2100 均勻分散，10 個時區）。
  - 結果（毫秒）：

    | 量測 | p50 | p95 | max |
    |---|---:|---:|---:|
    | 行程內 service，冷快取 | 0.73 | 386.97 | 824.23 |
    | 行程內 service，熱快取 | 0.70 | 2.56 | 3.40 |
    | HTTP smoke（`TestClient`，完整 middleware），冷快取 | 5.92 | 388.55 | 810.03 |
    | HTTP smoke，熱快取 | 5.79 | 8.02 | 71.55 |

  - 四項 p95 皆 < 1 秒，SC-009 通過，不需啟用 `HBOF_WARMUP_YEARS`。冷、熱兩輪輸入相同而 p50 幾乎不變、p95／max 差兩個數量級，顯示冷快取的長尾來自首次查詢某一年份時的年度天文計算（節氣與農曆月表求根）；本次未逐筆拆解冷計算的耗時。CI 共享 runner 的數值由 `perf` job 另行記錄（尚未在 GitHub 執行，見 verification-report）。

## R-15 架構分層（憲法 VIII）

- `API（FastAPI router＋Pydantic schema）→ 應用服務（CalendarService）→ 核心領域（純函式，無 FastAPI、無 Skyfield、無 zoneinfo I/O）`。
- 天文計算與時區解析是**基礎設施 adapter**（`calendar/astronomy`、`calendar/timezone`），向應用服務提供資料。領域層只接收「事件清單」（朔、節氣、中氣的精確時刻）和「已解析的時刻」這類純資料。
- 測試接縫：只定義一個 `AstronomicalEventsProvider` Protocol（應用服務使用），讓領域與應用服務的單元測試可以餵入合成事件。這是唯一的抽象層，用來取代對真實星曆的依賴，不屬於為假設性需求預建的抽象（憲法 VIII）。
- 程式內介面（FR-033）：`hbof.calendar` 套件對外只匯出 `CalendarService` 與領域模型；HTTP router 只呼叫同一個 service（FR-034）。SC-010 以「同一輸入：service 結果序列化 == HTTP 回應 body」的整合測試驗證。

## R-16 CI 與安全掃描（憲法「開發流程與品質關卡」第 4 點）

| 關卡 | 工具 | 新依賴？ |
|---|---|---|
| 格式／Lint／基本 SAST | `ruff format --check`、`ruff check`（啟用 `S`、`B`、`UP`、`I`、`DTZ` 等規則） | 否（建議工具鏈） |
| 型別 | `pyright --strict`（`src/`） | 否 |
| 測試 | `pytest`：unit、contract、integration、reference、determinism；網路隔離 | 否 |
| SAST（進階） | GitHub CodeQL（公開 repo 免費；私有 repo 需 GitHub Advanced Security）。依 repo 可見性決定（OD-08） | 否（GitHub 服務） |
| 密鑰掃描 | Gitleaks（直接執行 binary；`gitleaks-action` 對組織帳號需要授權金鑰〔一般性已知事項，未逐字查證〕） | 否（建議工具鏈） |
| 依賴漏洞 | Trivy `fs` 掃描 `uv.lock`（T009 已證實支援，見下方）；不支援時才改用 **pip-audit 2.10.1**（Apache-2.0，2026-06-10，PyPA）掃 `uv export` 的需求檔。觸發：PR，以及每週排程（`schedule` cron）；修補時限見下方 | 否：T009 證實 Trivy 支援 `uv.lock`，不加入 pip-audit（OD-07） |
| 容器映像掃描（main／發版關卡；2026-12-18 起亦為 PR 關卡） | Trivy image（`image-scan` job）。觸發：PR、push 到 `main`、`v*` tag、手動觸發；不含每週排程 | 否 |
| E2E | 本功能沒有前端，依憲法「尚無對應前端……不偽造通過」暫不啟用 | — |

- **Trivy 對 `uv.lock` 的支援（T009，2026-12-16；T010a 寫回）**：
  - 本機未安裝 Trivy，因此從官方 GitHub release 下載 Trivy **v0.77.0** Windows 二進位到 scratch 目錄（repo 外），SHA-256 `a9edb7f1…5ceb` 與 release 的 `trivy_0.77.0_checksums.txt` 相符。
  - 對 T012 實際產生的 `backend/uv.lock`（連同 `pyproject.toml` 複製到 scratch 目錄）執行 `trivy fs --scanners vuln`：Trivy 以 `Type: uv` 解析 lockfile（log：`[uv] Detecting vulnerabilities...`）。
  - 預設只列 runtime 依賴 21 個（log：`Suppressing dependencies for development and testing`）；加上 `--include-dev-deps` 後涵蓋全部 34 個（含 dev 與 tools group 的 pytest、ruff、pyright、httpx、lunar-python、ephem）。兩次掃描的漏洞數都是 0（`--severity HIGH,CRITICAL --exit-code 1` 亦通過）。
  - **結論**：Trivy `fs` 支援 `uv.lock`。依 OD-07 採用 Trivy，**不**加入 pip-audit，`pyproject.toml` 不變。CI 的 deps job `MUST` 加 `--include-dev-deps`，dev 與 tools group 才會納入掃描。
- **依賴漏洞修補時限**（憲法 VII「第三方依賴之高危漏洞 `MUST` 納入治理並限期修補」；D3，專案負責人 2026-12-15 核准；plan「依賴漏洞修補政策」）：自漏洞揭露或偵測之日起，Critical 於 7 日內、High 於 30 日內修補。依賴掃描除 PR 外每週排程執行一次，確保沒有新 PR 時也能發現新揭露的漏洞。依賴升版依 R-07 升規則版本 PATCH 並重跑全部參考測試。
- **上游尚無修補的漏洞**（專案負責人 2026-12-17 決定；plan M5、「依賴漏洞修補政策」；T171 R-008）：`deps` 與 `image-scan` 的 Trivy 閘門步驟加 `--ignore-unfixed`，只有已有修補版本的 HIGH／CRITICAL 會阻擋；報告步驟不加此旗標，仍列出全部發現（含尚無修補者）供追蹤。不採用：維持全擋（上游未修補時 `image-scan` 可能長期紅燈，卡住合併關卡）；附到期日與核准人的 `.trivyignore`（逐筆維護成本高，且需另訂核准流程）。
- **映像掃描也在 PR 上執行**（專案負責人 2026-12-18 決定；plan M12）：`image-scan` 原本只在 push 到 `main`／`v*` tag 與手動觸發時執行，PR #1 因此未攔下 3 筆已有修補的 HIGH，合併後 `main` 才轉紅（run `50285535477`）。現改為 `if: github.event_name != 'schedule'`，PR 上即執行同一閘門（旗標不變）。`image-scan` 自行建置映像（約多 1 分鐘）；不採用：重用 `docker` job 的映像（需 `docker save` 加 artifact 上傳／下載 action，本 workflow 尚未釘選，新增第三方 action 不划算）。不使用 secrets，fork PR 可照常執行。每週排程仍只跑 `deps`；若日後要偵測已合併映像新揭露的漏洞，可另議加入排程映像掃描。

## R-17 測試依賴

- **契約測試不新增依賴**（2026-12-14 tasks 階段決議，專案負責人核准）：契約檔改存為 `contracts/openapi.json`，以標準庫 `json` 讀取。契約測試做兩件事：① 比對 FastAPI 產生的 `app.openapi()` 與 `contracts/openapi.json`（正規化後相等），確保實作與契約一致；② 以 Pydantic 回應模型驗證每個回應 body 與錯誤碼。不需要 PyYAML 或 jsonschema。
- **契約相等的正規化規則**（2026-12-14 補正；**2026-12-16 修訂，plan R3-01，SPEC-001**）：
  - 提交的 `contracts/openapi.json` 是單一真相來源，並已對齊 **Pydantic v2 原生 JSON Schema** 格式（nullable 欄位採 `anyOf: [T, {"type": "null"}]`、巢狀與 discriminated union 子模型獨立為 `components/schemas` 具名 `$ref`、選填請求欄位採 `anyOf: [T, {"type": "null"}]`）；實作以契約為準，不得反過來以 `app.openapi()` 覆寫契約檔。
  - 比對內容：(a) `(path, method)` 集合完全相同；(b) 每個 component schema 的屬性名稱集合、`required`、`type`、`enum`、`const`、`anyOf`／`oneOf`／`discriminator` 結構，以及 `$ref` 目標完全相同。
  - 正規化與忽略清單：
    - 忽略文件說明欄位：`description`、`examples`、`example`、`summary`、`title`，以及所有 `x-*` 擴充鍵（例如 `x-error-codes`；錯誤碼另由錯誤碼矩陣測試驗證）。
    - 明確忽略 FastAPI 自動注入 `components/schemas` 的 **`HTTPValidationError`** 與 **`ValidationError`** schemas（本專案以自訂 `RequestValidationError` handler 統一回傳 `ErrorResponse`）。
    - 正規化 **`anyOf` 分支順序**（依規範化鍵序排序後比對，避免相同聯集因分支順序不同而誤報差異）。
    - 忽略 **`"default": null`**（值為 JSON `null` 時忽略，其餘 `default` 仍比對；專案負責人 2026-12-17 核准）。理由：FastAPI 0.168 以 `exclude_none` 產生 OpenAPI，會省略 `"default": null`；且 data-model 規定選填欄位的 `null` 與省略同義。只在 schema 關鍵字位置生效：`properties` 等名稱對照表內名為 `default` 的屬性是資料，不會被移除。由 `test_contract_tooling.py` 自我檢查涵蓋（省略 `default: null` 判定相等；更改或移除非 null `default`、`null` 改為非 null 值都判定不相等）。
  - 任何不在忽略清單內的差異都使測試失敗，並列出差異路徑。
  - **全域 404／405 回應**（2026-12-15 補正，U5）：`API_NOT_FOUND`（404）與 `API_METHOD_NOT_ALLOWED`（405）由框架對任何未定義的路徑或方法回傳，不屬任何單一端點。契約在 `components/responses` 定義 `NotFound`、`MethodNotAllowed`（皆引用 `ErrorResponse`）供文件與錯誤碼矩陣測試引用，但**不**掛到各 path 的 `responses`。比對規則 (a)、(b) 只涵蓋 `(path, method)` 與 component **schemas**，`components/responses` 不在比對範圍內，所以 FastAPI 產生的 `app.openapi()` 不需要輸出這兩個回應元件，契約相等仍可成立；兩者的行為由錯誤碼矩陣測試（tasks T082b、T158）驗證。已知路徑加上末尾斜線（例如 `/healthz/`）同樣屬未定義路徑，回 404 `API_NOT_FOUND`，不回框架預設的 307 轉址（`create_app()` 以 `redirect_slashes=False` 建立 app；專案負責人 2026-12-17 決定，plan M4，T171 R-003）。
- **`/healthz` 503 狀態語意**（2026-12-16，plan R3-11，SPEC-011）：正常啟動採 fail-fast（星曆 SHA-256 或 `tzdata` 驗證失敗於啟動時即拒絕啟動）。`/healthz` 的 `503 API_SERVICE_UNAVAILABLE` 僅涵蓋應用程式 **lifespan 尚未就緒**或**正在優雅關閉中**的探測情境；單元／契約測試透過可控制的 readiness state（如 `app.state.ready = False`）確定性驗證 503 回應與契約格式。
- **請求 schema 只檢查型別**（2026-12-14 tasks 階段決議，專案負責人核准）：月份、日期、時分、時辰、流派設定值等範圍與合法性由領域層驗證，回傳 spec 規定的 `CAL_*` 錯誤碼（FR-012、FR-031），不在 schema 層回 400 `API_REQUEST_MALFORMED`。回應 schema 保留完整範圍限制。

- **httpx 0.29.0**（BSD-3-Clause，2026-11-26；**2026-12-16 已由 `httpx2` 取代**，見本節「改用 httpx2」）：Starlette `TestClient` 需要 httpx〔依 Starlette 一貫的文件說明；實作時確認 starlette 1.10 仍然如此〕。契約與整合測試需要它，屬新依賴，已核准（OD-02，2026-12-14；只在 dev group）。
  - **T007 查證結果（2026-12-16；T010a 寫回）**：Starlette 1.10.0 的 `starlette/testclient.py` 先嘗試 `import httpx2`，失敗時退回 `import httpx`，並發出 `StarletteDeprecationWarning`（"Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead."）；兩者都沒有時拋 `RuntimeError`（"requires the httpx2 package"）。另外，Starlette `full` extra 宣告 `httpx2>=2.0.0` 與 `httpx<0.29.0,>=0.27.0`，所以 httpx 0.29.0 超出 Starlette 宣告的上限。
  - scratch 實測（CPython 3.14.9、starlette 1.10.0）：沒有任何 HTTP client 套件時，`from starlette.testclient import TestClient` 失敗；安裝 httpx 0.29.0 後可以 import（同時出現上述 DeprecationWarning），對最小 Starlette app 的 `GET /` 回 200。
  - **結論（T007 當時；已由 2026-12-16 改用 httpx2 的決定取代）**：TestClient 仍需要 HTTP client 套件，T005 當時把 httpx 0.29.0 納入 dev group（依 OD-02）。`httpx2`（PyPI 最新 2.18.1，BSD-3-Clause，pydantic/httpx2）是 Starlette 建議的新套件，但當時屬未核准的新依賴，所以未採用，交由專案負責人決定。當時測試輸出會出現這個 DeprecationWarning，未以 `filterwarnings` 抑制。
- **改用 httpx2 2.18.1（2026-12-16，專案負責人核准；取代 httpx 0.29.0，OD-02 範圍同樣只在 dev group）**：
  - PyPI 查證（2026-12-16）：`httpx2` 最新穩定版 2.18.1，上傳 2026-12-07，`License-Expression: BSD-3-Clause`（classifier `OSI Approved :: BSD License`），`requires_python >=3.11`，classifiers 含 Python 3.14；只有 `py3-none-any` wheel（純 Python），Windows 與 Linux x86_64 皆不需建置。原始碼 `github.com/pydantic/httpx2`。
  - 遞移依賴變化（`uv lock`：移除 `httpx` 0.29.0、`httpcore` 1.0.9；新增 `httpx2` 2.18.1、`httpcore2` 2.18.1〔BSD-3-Clause，純 Python wheel〕、`truststore` 0.10.5〔MIT，純 Python wheel〕、`httpx2-jsfetch` 1.0〔BSD-3-Clause，只在 `sys_platform == 'emscripten'` 時安裝，Windows／Linux 不安裝〕）；`anyio`、`idna`、`h11` 原本就在 lock 內。這些遞移依賴依 plan「遞移依賴政策」隨 `httpx2` 一併涵蓋。lock 共 36 個套件，`required-markers` 仍為 Windows AMD64／Linux x86_64；`uv tree --all-groups` 已不含 `httpx`／`httpcore`（`certifi` 仍由 skyfield 帶入）。
  - 警告已消失：以 `backend/.venv`（CPython 3.14.9、starlette 1.10.0）在 repo 外 scratch 腳本以 `python -W error` 執行，`starlette.testclient` 匯入的模組為 `httpx2` 2.18.1，`sys.modules` 中沒有 `httpx`；對最小 FastAPI app `GET /ping` 回 200，記錄到的 warning 數為 0。
  - Trivy v0.77.0（SHA-256 與 release checksums 相符）以 `fs --scanners vuln --include-dev-deps` 掃描新的 `uv.lock`：36 個套件、0 個漏洞；`--severity HIGH,CRITICAL --exit-code 1` 亦通過（exit 0）。
- **lunar_python**（MIT）、**ephem**（PyEphem，MIT）：只用於 `backend/tests/reference/tools/` 的 fixture 產生腳本，放在獨立的 `tools` dependency group。屬新依賴，OD-06 一併核准（2026-12-14）。版本在 Setup 任務查證並鎖定：T008（2026-12-16）鎖定 `lunar_python==1.5.0`、`ephem==4.2.1`，查證細節見 R-13「產生 fixture 的工具依賴」。
- hypothesis 6.173.3（MPL-2.0）：農曆往返一致性可以對支援範圍內全部約 73,000 個日期逐一驗證，不需要 property-based 抽樣。不採用。
- pytest-cov：憲法沒有要求覆蓋率門檻。不採用（YAGNI）。
- pydantic-settings：設定項很少，用標準庫 `os.environ` 加一個 frozen dataclass 即可。不採用。

---

## 未解項目總表（交由 plan「Owner Decisions」處理）

所有 Technical Context 的 NEEDS CLARIFICATION 都已在本文件提出決策或建議。以下幾項的決策權屬專案負責人：OD-01～OD-11 已於 2026-12-14 全部核准（OD-06 依開源參考調查修訂後核准），核准紀錄見 plan「Owner Decisions」。
