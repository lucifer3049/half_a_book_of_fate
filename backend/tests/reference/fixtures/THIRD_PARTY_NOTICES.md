# Third-Party Notices — 參考 fixture

本目錄只收錄由 `backend/tests/reference/tools/` 腳本從下列來源**衍生**的精簡事實表（節氣時刻、農曆月首日期、干支案例、八字命盤欄位、均時差），不含任何來源的程式碼或原始檔（research R-13、OD-06）。原始下載檔只存放於 git-ignored 的 `backend/.cache/reference-raw/`，其 SHA-256 記錄在各 fixture 的 `*.provenance.json`。香港天文台（HKO）與中央研究院資料不提交、不在 CI 使用。

下列各節的「出處聲明」與對應 `*.provenance.json` 的 `attribution` 欄位逐字相同（由 `test_fixture_provenance.py` 檢查）。授權風險說明見 research R-13「授權風險」（不構成法律意見）。

## Sources

| source_id | 來源 | 使用的 fixture | 授權 |
|---|---|---|---|
| `dotnet` | dotnet/runtime `ChineseLunisolarCalendar.s_yinfo`（釘選 commit，見 provenance） | `lunar_month_starts_dotnet.csv` | MIT |
| `shouxing` | 寿星万年历（许剑伟）經 `lunar_python`（6tail） | `solar_terms.csv`、`lunar_month_starts_shouxing.csv`、`sexagenary_cases.csv`、`bazi_cases_shouxing.csv`、`bazi_auxiliary_shouxing.csv`、`zhongqi_1996_guyu_shouxing.csv`、`zhongqi_1988_guyu_shouxing.csv`、`bazi_xiaoyun_lunar_python.csv` | `lunar_python`：MIT；上游寿星無明確授權 |
| `pyephem` | PyEphem（`ephem`；libastro） | `solar_terms_pyephem.csv`、`equation_of_time.csv` | MIT |
| `usno` | U.S. Naval Observatory Astronomical Applications API `/api/seasons` | `solar_terms_usno.csv` | 美國聯邦政府網站，無授權聲明（見下） |
| `cwa` | 交通部中央氣象署「日曆資料」（data.gov.tw 資料集 157677） | `cwa_solar_terms_2026_2028.csv`、`cwa_lunar_2022_2050.csv` | 政府資料開放授權條款第 1 版（顯名） |

## dotnet — .NET Runtime（MIT）

出處聲明：Copyright (c) .NET Foundation and Contributors. Licensed under the MIT License. Derived month-start dates only; no source code is redistributed.

```text
The MIT License (MIT)

Copyright (c) .NET Foundation and Contributors

All rights reserved.

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

資料來源說明（取自 `.cs` 檔內註解）：1901–1905、1907–2100 年資料與 Calendrical Calculations（Reingold & Dershowitz）及汪建民《新編萬年曆》相符；1906 年依史實修正。

## shouxing — lunar_python（MIT）／寿星万年历

出處聲明：

- Solar-term instants computed with lunar_python (https://github.com/6tail/lunar-python, MIT) implementing 寿星万年历 by 许剑伟.
- Lunar month starts computed with lunar_python (https://github.com/6tail/lunar-python, MIT) implementing 寿星万年历 by 许剑伟.
- Sexagenary pillars computed with lunar_python (https://github.com/6tail/lunar-python, MIT) implementing 寿星万年历 by 许剑伟.
- BaZi pillars, derived fields and Dayun sequences computed with lunar_python (https://github.com/6tail/lunar-python, MIT) implementing 寿星万年历 by 许剑伟.
- BaZi auxiliary pillars computed with lunar_python (https://github.com/6tail/lunar-python, MIT) implementing 寿星万年历 by 许剑伟.
- BaZi yearly 小運 pillars computed with lunar_python (https://github.com/6tail/lunar-python, MIT) implementing 寿星万年历 by 许剑伟.

```text
MIT License

Copyright (c) 2020 6tail

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

上游寿星万年历（许剑伟）原始碼只聲明「开放所有源代码，供爱好者学习参考」，沒有明確授權（research R-13「授權風險」）。本專案只提交衍生的日期、時刻、干支與命盤欄位事實。

## pyephem — PyEphem／libastro（MIT）

出處聲明：

- Solar-term instants computed with PyEphem (https://rhodesmill.org/pyephem/, MIT, Brandon Rhodes; libastro by Elwood Downey).
- Equation-of-time values computed with PyEphem (https://rhodesmill.org/pyephem/, MIT, Brandon Rhodes; libastro by Elwood Downey).

```text
The original “libastro” library from XEphem:
Copyright ©2020 Elwood Downey

This Python package, and updates that were necessary to make “libastro”
work cleanly with Python:
Copyright ©2013–2021 Brandon Rhodes

We have both made our work available under the MIT license:

Permission is hereby granted, free of charge, to any person obtaining a
copy of this software and associated documentation files (the
"Software"), to deal in the Software without restriction, including
without limitation the rights to use, copy, modify, merge, publish,
distribute, sublicense, and/or sell copies of the Software, and to
permit persons to whom the Software is furnished to do so, subject to
the following conditions:

The above copyright notice and this permission notice shall be included
in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS
OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND
NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE
LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION
OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION
WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
```

## usno — U.S. Naval Observatory（出處說明）

出處聲明：Data courtesy of the Astronomical Applications Department, U.S. Naval Observatory (https://aa.usno.navy.mil/).

API 頁面沒有授權聲明；美國聯邦政府著作原則上不受著作權保護（17 U.S.C. §105）〔未逐字查證，research R-13〕。只提交二分二至的衍生時刻（分鐘）。

## cwa — 交通部中央氣象署（政府資料開放授權條款第 1 版，顯名）

依政府資料開放授權條款第 1 版附件「顯名聲明」格式：

出處聲明：交通部中央氣象署 2026 日曆資料（data.gov.tw 資料集 157677：A-A0087-001 國農曆日期對照、A-A0087-003 節氣發生日期及時刻資料）此開放資料依政府資料開放授權條款 (Open Government Data License) 進行公眾釋出，使用者於遵守本條款各項規定之前提下，得利用之。政府資料開放授權條款：https://data.gov.tw/license

政府資料開放授權條款第 1 版允許任何目的之利用與散布，須顯名；與 CC BY 4.0 相容（research R-13）。

取得方式：資料集中繼資料與授權頁由 `fetch_cwa_calendar.py` 以 Python https 取得；兩個資料檔（`A-A0087-001`、`A-A0087-003`）因 `opendata.cwa.gov.tw` 憑證不符 Python 3.14 嚴格 X.509 檢查，依專案負責人 2026-12-16 決定改以 `curl` 正常憑證驗證（未使用 `-k`，未放寬任何 TLS 驗證）下載至 git-ignored 快取，腳本只讀本機原始檔；URL、取得時間、HTTP 狀態與 SHA-256 見各 `*.provenance.json` 的 `raw_download`。
