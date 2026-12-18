# 農曆覆寫候選審查表（lunar-override-review）

**Feature**: `001-calendar-foundation` | **產出任務**: T138（2026-12-17） | **後續**: T139（人工查核）→ T140 🔒（逐列核准）→ T141（寫入覆寫表）→ T142（Green）

**依據**: spec FR-011、FR-013、SC-002；plan OD-03（選項 H）、OD-04、OD-06；research R-06（覆寫治理）、R-13（參考 fixture）；tasks T130、T131、T138–T142。

> 本表只列「候選」。T138 產出時 `backend/src/hbof/calendar/data/lunar_authority_overrides.csv` 為 0 列（版本 `2026-12-16.0`），T138 **未**加入任何覆寫列。每一列 `MUST` 經 T140 專案負責人逐列核准後，才可由 T141 寫入（FR-011：`MUST NOT` 為了讓測試通過而新增未核准的覆寫）。**2026-12-17 更新**：§3 四列皆經 T140 核准（§6），T141 已寫入覆寫表（版本 `2026-12-17.0`，4 列，§3.2）。本文件不含、也不引用任何中研院或香港天文台（HKO）的資料內容（R-06、FR-013）。

## 1. 比對方法與範圍

- **本系統**：真實 DE440s 星曆（SHA-256 鎖定）＋ GB/T 33661-2017 規則（`domain/lunar_builder.py`），農曆月表以朔與中氣的**精確時刻**落在哪一個 UTC+8 日期判定（FR-011），覆寫表 0 列。
- **參考（不使用被測系統產生預期值）**：
  - 公曆 1901-02-19 起：.NET `ChineseLunisolarCalendar` 月首表（`tests/reference/fixtures/lunar_month_starts_dotnet.csv`，dotnet/runtime commit `416e56b259b60f2d478dd1975247c081d991fc41`，MIT，T047）。
  - 公曆 1901-02-19 之前（.NET 表範圍外）：寿星月首表（`lunar_month_starts_shouxing.csv`，`lunar_python` 1.5.0，MIT，T048）為主要參考（spec FR-013，2026-12-15）。
  - 寿星同時作為 1901-02-19 起的交叉參考；CWA 國農曆對照 2022–2050（`cwa_lunar_2022_2050.csv`，政府資料開放授權第 1 版，T046）為官方抽樣。
- **範圍**：公曆 1900-01-01～2100-12-31 每一天（73,414 天）的 `gregorian_to_lunar`（T130 `test_daily_lunar_date_matches_the_reference`），以及農曆 1899–2100 每一年的月首、閏月與月大小（T130 `test_lunar_year_info_matches_the_reference`）。另以 T138 的月表層級比對（本系統農曆 1899–2100 年共 2,498 個月 vs .NET 2,473 列、寿星 2,513 列、CWA 359 列；月份鍵與寿星完全相同）確認差異月份。

## 2. 結果摘要

- **差異月份共 4 個**，全部落在 OD-03（1899–1928）與 OD-04（2097-08）範圍內；⛔ 停止條件（其他年份出現差異）**未觸發**。
- 4 個月份的 .NET 與寿星**完全一致**（兩個獨立開放來源一致，符合 R-06「至少兩個來源一致」）；這 4 個月都不在 CWA 2022–2050 範圍內。
- 每個差異月份都是「本系統的朔落在 UTC+8 午夜**之後** 1～6 分鐘，因此初一晚一天」，影響該月 30 天的農曆日期，並使前一個月由 30 天變成 29 天。
- **1898-12～1901-02（只有寿星一個開放來源）**：本系統與寿星**0 個差異**（含 1900 年閏八月）。T139 已以中研院「兩千年中西曆轉換」逐月人工查核：28 個月首全部一致（2026-12-17，見 §5）。
- **1901-02-19～1911（清代曆書時期，R-06 標為〔未查證〕）**：本系統與 .NET、寿星**0 個差異**。
- **CWA 2022–2050**：359 個月首、所有閏月與月大小 **100% 一致**（MUST-PASS 已通過）。
- 2057-09（初一 09-29）與 2089-09（初一 09-04）兩個 HKO 標示的近午夜月份：本系統與 .NET、寿星一致，**不需覆寫**（OD-04）。

## 3. 覆寫候選（逐列送 T140 核准）

時刻欄位為本系統以 DE440s 求得的精確朔時刻，換算為 UTC+8（時間尺度依 research D-TIME：1972 年前為 UT1；2097 年為「最後已知閏秒後固定 TAI−37 s」）；「距午夜」為該時刻與其 UTC+8 日期 00:00:00 的距離。

| # | 農曆年月（閏月） | 本系統精確朔（UTC+8） | 距午夜 | 本系統初一／月長 | .NET 初一／月長 | 寿星初一／月長 | CWA | 建議覆寫值 | 連帶影響（自動標示 `authority_override`） | 範圍 | T139 中研院查核 | T140 狀態 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1914（甲寅）年十月（非閏） | 1914-11-18 00:01:41.321 | 午夜後 1 分 41 秒 | 1914-11-18／29 | 1914-11-17／30 | 1914-11-17／30 | 無（範圍外） | `1914,10,false,1914-11-17` | 1914 年九月由 30 天變 29 天 | OD-03 | 不適用（.NET＋寿星兩源一致）；負責人可自行加查 | Approved（2026-12-17） |
| 2 | 1916（丙辰）年正月（非閏） | 1916-02-04 00:05:14.777 | 午夜後 5 分 15 秒 | 1916-02-04／29 | 1916-02-03／30 | 1916-02-03／30 | 無（範圍外） | `1916,1,false,1916-02-03` | 1915 年十二月由 30 天變 29 天；農曆 1916 年正月初一（春節）改為 02-03 | OD-03 | 不適用（.NET＋寿星兩源一致）；負責人可自行加查 | Approved（2026-12-17） |
| 3 | 1920（庚申）年十月（非閏） | 1920-11-11 00:04:48.321 | 午夜後 4 分 48 秒 | 1920-11-11／29 | 1920-11-10／30 | 1920-11-10／30 | 無（範圍外） | `1920,10,false,1920-11-10` | 1920 年九月由 30 天變 29 天 | OD-03 | 不適用（.NET＋寿星兩源一致）；負責人可自行加查 | Approved（2026-12-17） |
| 4 | 2097（丁巳）年七月（非閏） | 2097-08-08 00:01:49.200 | 午夜後 1 分 49 秒 | 2097-08-08／29 | 2097-08-07／30 | 2097-08-07／30 | 無（範圍外） | `2097,7,false,2097-08-07` | 2097 年六月由 30 天變 29 天 | OD-04 | 不適用 | Approved（2026-12-17） |

### 3.1 各列理由與證據來源

1. **1914 年十月 → 1914-11-17**
   - 理由（OD-03 選項 H）：1929 年以前的曆書以北京地方時編算（1914–1928 為北京平太陽時，約 UT+7:46，research R-06）。本系統以 UT+8 計算的朔為 11-18 00:01:41；改以約 UT+7:46 換算約為 11-17 23:47（推算，非曆書原始資料），故當年曆書初一為 11-17。對齊權威歷史曆表。
   - 證據：(a) .NET `ChineseLunisolarCalendar`（commit `416e56b`，`lunar_month_starts_dotnet.csv`）＝ 1914-11-17；(b) 寿星 `lunar_python` 1.5.0（`lunar_month_starts_shouxing.csv`）＝ 1914-11-17；(c) 文獻：ytliu0「Chinese Calendar」計算頁列為 1929 年前三個朔日不一致案例之一（曆書 1914-11-17、現代計算 1914-11-18 00:02，research R-06）；(d) research R-06 記載 HKO 對照表與當年曆書一致（僅供知悉，HKO 資料不提交、不用於測試）。
2. **1916 年正月 → 1916-02-03**
   - 理由：同上（OD-03）；本系統朔為 02-04 00:05:14，以約 UT+7:46 換算約為 02-03 23:51（推算）。此列同時決定 1916 年春節日期。
   - 證據：.NET ＝ 寿星 ＝ 1916-02-03；ytliu0 計算頁（曆書 1916-02-03、現代計算 1916-02-04 00:05）；research R-06 HKO 註記同上。
3. **1920 年十月 → 1920-11-10**
   - 理由：同上（OD-03）；本系統朔為 11-11 00:04:48，以約 UT+7:46 換算約為 11-10 23:50（推算）。
   - 證據：.NET ＝ 寿星 ＝ 1920-11-10；ytliu0 計算頁（曆書 1920-11-10、現代計算 1920-11-11 00:05）；research R-06 HKO 註記同上。
4. **2097 年七月 → 2097-08-07**
   - 理由（OD-04）：遠期近午夜的朔。本系統依 D-TIME（固定 TAI−37 s）求得 2097-08-08 00:01:49（UTC+8），與 research R-06 預估一致；權威表（OD-06：.NET）為 08-07。遠期兩者都只是預測、沒有一方更正確，依 OD-04 以覆寫表對齊權威表，月份來源標示 `authority_override`。
   - 證據：.NET ＝ 寿星 ＝ 2097-08-07；.NET 於 2018 年（coreclr#19946）修正此月（research R-06）；HKO 對照表備註將 2097-08-07 列為近午夜可能差一日的新月（僅供知悉，不提交）。

### 3.2 建議的 T141 覆寫列草稿（T138 草稿；實際寫入內容見 §3.3）

以下僅為草稿，`approved_by`、`approved_date` 留空，待 T140 逐列核准後由 T141 填入並寫入 `lunar_authority_overrides.csv`（同時更新 `lunar_override_table_version`）。`retrieved_at` 為參考 fixture 的取得日期。

```csv
lunar_year,month,is_leap,start_date,source,url,retrieved_at,reason,approved_by,approved_date
1914,10,false,1914-11-17,.NET ChineseLunisolarCalendar + 寿星 lunar_python 1.5.0,https://github.com/dotnet/runtime/blob/416e56b259b60f2d478dd1975247c081d991fc41/src/libraries/System.Private.CoreLib/src/System/Globalization/ChineseLunisolarCalendar.cs,2026-12-16,OD-03: pre-1929 almanac (Beijing local time); modern UT+8 new moon 1914-11-18 00:01:41,,
1916,1,false,1916-02-03,.NET ChineseLunisolarCalendar + 寿星 lunar_python 1.5.0,https://github.com/dotnet/runtime/blob/416e56b259b60f2d478dd1975247c081d991fc41/src/libraries/System.Private.CoreLib/src/System/Globalization/ChineseLunisolarCalendar.cs,2026-12-16,OD-03: pre-1929 almanac (Beijing local time); modern UT+8 new moon 1916-02-04 00:05:15,,
1920,10,false,1920-11-10,.NET ChineseLunisolarCalendar + 寿星 lunar_python 1.5.0,https://github.com/dotnet/runtime/blob/416e56b259b60f2d478dd1975247c081d991fc41/src/libraries/System.Private.CoreLib/src/System/Globalization/ChineseLunisolarCalendar.cs,2026-12-16,OD-03: pre-1929 almanac (Beijing local time); modern UT+8 new moon 1920-11-11 00:04:48,,
2097,7,false,2097-08-07,.NET ChineseLunisolarCalendar + 寿星 lunar_python 1.5.0,https://github.com/dotnet/runtime/blob/416e56b259b60f2d478dd1975247c081d991fc41/src/libraries/System.Private.CoreLib/src/System/Globalization/ChineseLunisolarCalendar.cs,2026-12-16,OD-04: near-midnight new moon 2097-08-08 00:01:49 (D-TIME); authority table .NET says 08-07,,
```

> 注意：覆寫表解析器要求 `approved_by`、`approved_date` 非空，所以上列草稿在核准欄位填入前**無法**載入，這是刻意的防呆（T054）。

### 3.3 T141 實際寫入的覆寫表（2026-12-17）

T140 四列皆核准（§6）後，T141 把下列內容寫入 `backend/src/hbof/calendar/data/lunar_authority_overrides.csv`（`lunar_override_table_version` 由 `2026-12-16.0` 升為 `2026-12-17.0`；檔案為 UTF-8、LF 行尾，`parse_lunar_overrides` 解析通過）。與 §3.2 草稿的差異只有：

- `url` 改用兩個參考 fixture provenance 實際記錄的來源 URL，以一個半形空白分隔：.NET 為 `lunar_month_starts_dotnet.provenance.json` 的 `raw.githubusercontent.com`（commit `416e56b259b60f2d478dd1975247c081d991fc41`）`ChineseLunisolarCalendar.cs`；寿星為 `lunar_month_starts_shouxing.provenance.json` 的 `https://github.com/6tail/lunar-python`（`lunar_python` 1.5.0）。
- `approved_by` = `專案負責人`、`approved_date` = `2026-12-17`（T140）。
- `retrieved_at` = `2026-12-16`（兩個 fixture 的 provenance `retrieved_at` 皆為 2026-12-16 UTC）。

```csv
# lunar_override_table_version: 2026-12-17.0
lunar_year,month,is_leap,start_date,source,url,retrieved_at,reason,approved_by,approved_date
1914,10,false,1914-11-17,.NET ChineseLunisolarCalendar + 寿星 lunar_python 1.5.0,https://raw.githubusercontent.com/dotnet/runtime/416e56b259b60f2d478dd1975247c081d991fc41/src/libraries/System.Private.CoreLib/src/System/Globalization/ChineseLunisolarCalendar.cs https://github.com/6tail/lunar-python,2026-12-16,OD-03: pre-1929 almanac (Beijing local time); modern UT+8 new moon 1914-11-18 00:01:41,專案負責人,2026-12-17
1916,1,false,1916-02-03,.NET ChineseLunisolarCalendar + 寿星 lunar_python 1.5.0,https://raw.githubusercontent.com/dotnet/runtime/416e56b259b60f2d478dd1975247c081d991fc41/src/libraries/System.Private.CoreLib/src/System/Globalization/ChineseLunisolarCalendar.cs https://github.com/6tail/lunar-python,2026-12-16,OD-03: pre-1929 almanac (Beijing local time); modern UT+8 new moon 1916-02-04 00:05:15,專案負責人,2026-12-17
1920,10,false,1920-11-10,.NET ChineseLunisolarCalendar + 寿星 lunar_python 1.5.0,https://raw.githubusercontent.com/dotnet/runtime/416e56b259b60f2d478dd1975247c081d991fc41/src/libraries/System.Private.CoreLib/src/System/Globalization/ChineseLunisolarCalendar.cs https://github.com/6tail/lunar-python,2026-12-16,OD-03: pre-1929 almanac (Beijing local time); modern UT+8 new moon 1920-11-11 00:04:48,專案負責人,2026-12-17
2097,7,false,2097-08-07,.NET ChineseLunisolarCalendar + 寿星 lunar_python 1.5.0,https://raw.githubusercontent.com/dotnet/runtime/416e56b259b60f2d478dd1975247c081d991fc41/src/libraries/System.Private.CoreLib/src/System/Globalization/ChineseLunisolarCalendar.cs https://github.com/6tail/lunar-python,2026-12-16,OD-04: near-midnight new moon 2097-08-08 00:01:49 (D-TIME); authority table .NET says 08-07,專案負責人,2026-12-17
```

## 4. 覆寫後的預期效果（T142 已於 2026-12-17 驗證）

- T130：`test_daily_lunar_date_matches_the_reference[1914|1916|1920|2097]`（各 30 天差異）與 `test_lunar_year_info_matches_the_reference[1914|1915|1916|1920|2097]`（月首或月長差異）預期轉為通過。
- T131：`test_us4_4_2097_08_07_is_the_first_day_by_override` 與 `test_r06_historical_month_starts_by_override[1914-11-17|1916-02-03|1920-11-10]` 預期轉為通過（初一日期正確，且該月 `source = authority_override`）。
- 服務層套用範圍：`CalendarTables` 為農曆 Y 年建表時，套用 Y 年的覆寫列、「Y+1 年正月」列，以及 Y−1 年十一、十二月（含閏月）列（T141 補正：公曆 Y 年一月的日期以 Y 年月表查詢，可能落在 Y−1 年十一、十二月）。上述 4 列的初一都落在同一公曆年（1914-11、1916-02、1920-11、2097-08），不受該補正影響；1916 年正月一列另透過「Y+1 年正月」規則影響 1915 年十二月的月長。
- **T142 結果（2026-12-17）**：上列 T130 9 項與 T131 4 項全部通過；T130–T134、T133a 同一組 902 passed、0 failed；全套 2701 passed、0 failed（紀錄見 tasks.md Red／Green 表）。

## 5. T139 人工查核：1898-12～1901-02（只有寿星一個開放來源）

本系統與寿星在此區間（農曆 1898 年十一月～1900 年十二月，公曆 1898-12-13～1901-02-18）**沒有任何月首差異**，因此目前沒有覆寫候選。T139 仍須以中研院「兩千年中西曆轉換」逐月人工比對下列月份，並只在本表記錄「一致／不一致」結論（**不提交、不轉錄中研院資料**，R-06）。若有不一致，新增為覆寫候選列並送 T140。

| 農曆年 | 月份（寿星＝本系統） | 中研院查核結果（T139 填寫） |
|---|---|---|
| 1898（戊戌） | 十一月 1898-12-13、十二月 1899-01-12 | 一致（2026-12-17 查核） |
| 1899（己亥） | 正月 1899-02-10 起 12 個月（無閏月），十二月初一 1900-01-01 | 一致（2026-12-17 查核） |
| 1900（庚子） | 正月 1900-01-31 起 13 個月（閏八月 1900-09-24），十二月初一 1901-01-20 | 一致（2026-12-17 查核） |

**T139 查核結果（2026-12-17，審查者以瀏覽器逐月查詢中研院「兩千年中西曆轉換」，https://sinocal.sinica.edu.tw/ 西曆轉中曆）**：1898 年十一月～1901 年正月共 28 個月首逐一查詢「月首當日」與「前一日」，月首當日皆為該月（含 1900 年閏八月）初一、前一日皆非初一，月首日期、閏月與月大小與寿星及本系統**全部一致，0 個不一致**，不需新增覆寫候選。依 R-06 僅記錄結論，未提交、未轉錄中研院資料。

## 6. T140 核准紀錄（專案負責人填寫）

| # | 候選 | 決定（Approved／Rejected） | approved_by | 日期 | 備註 |
|---|---|---|---|---|---|
| 1 | 1914 年十月 → 1914-11-17 | Approved | 專案負責人 | 2026-12-17 | OD-03；.NET＋寿星兩源一致；T141 已寫入 |
| 2 | 1916 年正月 → 1916-02-03 | Approved | 專案負責人 | 2026-12-17 | OD-03；.NET＋寿星兩源一致；T141 已寫入 |
| 3 | 1920 年十月 → 1920-11-10 | Approved | 專案負責人 | 2026-12-17 | OD-03；.NET＋寿星兩源一致；T141 已寫入 |
| 4 | 2097 年七月 → 2097-08-07 | Approved | 專案負責人 | 2026-12-17 | OD-04；.NET＋寿星兩源一致；T141 已寫入 |

任何一列被拒時，依 OD-03／OD-04 說明另行處理（可能需要修改 spec SC-002／FR-013），不得以放寬測試代替（R-06）。
