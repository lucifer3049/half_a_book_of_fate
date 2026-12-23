# 八字命盤 Phase 6 四項決策的程式碼審查

## 1. 審查資訊

| 項目 | 內容 |
|---|---|
| 角色、日期、工具 | code，2026-12-21，OpenAI Codex GPT-6，sdd-review 1.0.0 |
| Feature | `specs/002-bazi-chart/`，分支 `002-phase6-us6` |
| Commit | `1175c5a059336fe711a400b33c047ed01b431d7e`，含下列未提交內容 |
| 比較基準 | main 合併基準 `fdf3bbd2aa934f0865db46a4b03088e98a74a5f8` |
| 涵蓋 task | 依提問審查 T094、T099、T100、T107 的工作樹實作，四項在 tasks.md 仍未勾選 |
| 不在範圍 | 其餘任務的完整驗收、前端、部署、完整 CI、全套耗時、SC-003 的 500 組比對、原始選日腳本及歷史 Red 操作的鑑證 |
| 上一輪報告 | 無 |
| 專案設定檔 | 無。依 AGENTS.md 暫採以下設定 |

採 Spec Kit、Python/FastAPI 檢查清單、繁體中文、main、feature 下 reviews/。依憲章 2.0.1 原則 I、II、V、VII、VIII、002 spec、plan、tasks、research R-01／07／09／13、data-model、Python 契約、八字素材 2.4.6 與曆法素材，檢查公開邊界、確定性、合成輸入、獨立基準。僅用本機測試、靜態分析、唯讀 Git 與記憶體探針，無獨占服務、正式資料或外部寫入。未指定教訓檔。無圖譜 MCP，無法查世代與索引涵蓋率，依原始碼、搜尋與執行結果核實。

工作樹中，已修改 `backend/src/hbof/bazi/{application/service,domain/chart}.py`、`backend/tests/reference/{bazi_material_cases,test_bazi_dayun_reference,test_bazi_material_cases}.py`、`backend/tests/unit/bazi/test_huaqi_evaluation.py`。未追蹤 `backend/tests/contract/test_contract_bazi_chart.py`、`backend/tests/integration/{test_bazi_determinism,test_bazi_http_service_parity}.py`、`backend/tests/unit/bazi/{test_chart_assembly_guard,test_chart_invariants}.py`、`.claude/settings.local.json`。後者與四題無關，未讀取。

## 2. 審查摘要

**PASS WITH WARNINGS**。T107 的內部參數與 T100 的規格解讀可接受。T099 應保留 PR 必跑次數並修正模擬時鐘。T094 合成日期可用，兩筆共用輸入的間距說明有誤。以下問題均在測試或文件層，未觀察到排盤結果錯誤。

| P0 | P1 | P2 | P3 | 待確認 |
|---|---|---|---|---|
| 0 | 0 | 3 | 0 | 0 |

## 3. 問題清單

### CODE-001 [P2] 只比對年份交集會漏掉單側尾年缺失

- **已重現，測試不足**。位置為 `backend/tests/unit/bazi/test_chart_invariants.py:115–139`。對應 US1 #4、US3 #10、FR-028、029、034、048。
- 將 §18.1 男盤最後一筆移除，T100 仍通過。轉成字典後只比交集，亦會漏掉順序與重複年份。現有 `backend/tests/reference/test_bazi_dayun_reference.py:632–641` 已另以獨立起運基準驗證完整年份，降低實際風險。
- 每盤先以原始有序清單比對從出生所屬立春年到各自第十步結束年，包含首尾。再逐年比較共同年份，僅容許 `segments`、`is_change_year` 不同。示範盤可鎖定男 1990–2097、女 1990–2093。立春前案例起年應為 2023。將錯誤的等長預期改為 FR-034 可推導的完整區間有規格依據，應保留修改原因與 Red／Green 紀錄。

### CODE-002 [P2] 凍結時鐘在 Windows 的本地日期不一致

- **已重現，測試輔助程式缺陷**。位置為 `backend/tests/integration/test_bazi_determinism.py:171–235`。對應 FR-043、SC-006、T099。
- 透過已替換的八字模組呼叫。1900 年無時區的 `datetime.now()`、`datetime.today()` 均拋出 Windows OSError 22。末組時間的 `date.today()` 為 2099-12-31，`datetime.now().date()` 為 2100-01-01。帶 UTC 的 now 正常。無參數 `time.gmtime()` 仍讀真實年份。現有測試只直接斷言 time.time，這些路徑未被目前排盤觸發。
- 保留 MonkeyPatch 的作用域。明定固定測試本地時區，例如 UTC，用同一瞬間產生無時區 now 與 today，避免依賴主機的歷史時間轉換。加入正向時鐘自測與還原檢查。覆蓋範圍限已載入的八字模組及指定時間入口，可另以靜態檢查防止引入其他讀取當下時間的方式。
- 三組各 1,000 次比較共 87.08 秒，另有三組各三次凍結日期比較。SC-006 未要求每個日期各 1,000 次。保留 PR 全量執行，開發時可單跑凍結案例。現有 backend-ci.yml:91,150–159 測試工作限時 30 分鐘，包含 integration。若需降低等待可平行分拆必要工作，勿降次數或移出 PR。

### CODE-003 [P2] 兩個合成案例實際距節交接不足 48 小時

- **已重現，來源說明不準確**。位置為 `backend/tests/reference/bazi_material_cases.py:8–12,595–627,771–773,925–927`。對應 T094、R-13、FR-052、SC-013。
- 虞和德與 B3 共用合成 UTC 輸入。依 `backend/tests/reference/fixtures/solar_terms.csv:2014` 到小暑為 45 小時 30 分 36 秒。兩個曆日的日期差不能當作已經過 48 小時。48 小時是 fixture 的自述，T094 未規定此門檻。四柱、格局斷言均通過。
- 建議保留 UTC，明記實際最小間距與兩例，並測量經過時間。若要維持 48 小時，兩例保留鐘面讀數改用 Asia/Taipei，在記憶體實測均通過原整盤測試，間距 53 小時 30 分 36 秒。需同步調整 UTC 固定值、註解和 provenance。不得更動來源四柱或格局預期。

## 4. 程式碼審查

### 功能符合性

| AC | 實作與測試位置 | 狀態 |
|---|---|---|
| T107、FR-053／054 | service.py:56–66、chart.py:314–390、dayun.py:226–232，公開介面、組裝守衛、HTTP 契約與一致性測試 | 等級 A 本題範圍完成 |
| T100、US1 #4／#5 | dayun.py:226–232、liunian.py:697–705、test_chart_invariants.py、test_bazi_dayun_reference.py:632–641 | 解讀成立，單檔防回歸部分完成 |
| T099、SC-006 | test_bazi_determinism.py:103–122,171–235 | 重排與跨日比較通過，時鐘輔助程式需修正 |
| T094、US6、SC-001／013 指定案例 | bazi_material_cases.py:587–1253、test_bazi_material_cases.py:624–732 | 來源四柱與指定格局比對通過，間距註記待修 |

### Backend 審查

`contracts/python-interface.md:9,59,107` 限定公開入口。service 先套用設定、解析曆法與取得時刻，再注入公開的選節方法。內部函式未從套件根匯出。舊 timeline 已移除。組裝以 `lambda _: instants` 重用結果，現階段 moment 被轉傳但回呼忽略它，可日後簡化為直接傳入時刻集合。性別只透過方向選擇前後節，再影響起運、交運與末年，另保留性別欄位做證據。

### Frontend 審查

本次無變更。

### API 整合審查

`backend/src/hbof/bazi/api/router.py:92–105` 由 POST 轉入 chart，再序列化。等級 A 回應與 service 一致。依 tasks.md:794、1881，Phase 8 前仍不得對外開放或合併。

### 測試結果

三批合計 497 項通過。獨立核對 27 個合成案例、24 個不同輸入，使用 lunar_python 1.5.0 核對鐘面干支，另以 solar_terms.csv 核對真正 UTC 節界距離。宣統例 2086-02-22 四柱相符。US6 #19-b 的時柱依 spec.md:335「改為乙未時」核實。此處核實選日結果，無法由產物證明原選日腳本的執行過程。

### 安全性與效能風險

僅使用合成或指定素材案例。四柱與格局預期獨立於被測程式，合成時刻不得當作人物史實，也不替代 SC-003。耗時集中在服務重排。未量測全套約五分鐘的說法。

## 5. 執行紀錄

Git 於根目錄用單次 `-c safe.directory=D:/專案練習/half_a_book_of_fate` 執行 `rev-parse HEAD`、`status --short`、`merge-base HEAD main`、`diff --stat main...HEAD`，均成功。已提交差異 128 檔。以下在 backend 執行。

| 指令 | 結束代碼 | 結果摘要 |
|---|---|---|
| `.venv/Scripts/python.exe -m pytest tests/integration/test_bazi_determinism.py tests/unit/bazi/test_chart_invariants.py tests/reference/test_bazi_material_cases.py tests/reference/test_bazi_dayun_reference.py tests/unit/bazi/test_chart_assembly_guard.py tests/contract/test_contract_bazi_chart.py tests/integration/test_bazi_http_service_parity.py -q --durations=12` | 0 | 257 passed in 118.68s，三組重排 31.59、28.53、26.96 秒 |
| `.venv/Scripts/python.exe -m pytest tests/unit/test_architecture_boundaries.py -q` | 0 | 99 passed in 2.50s |
| `.venv/Scripts/python.exe -m pytest tests/unit/bazi/test_public_interface.py tests/reference/test_bazi_fixture_provenance.py -q` | 0 | 141 passed in 1.82s |
| `.venv/Scripts/ruff.exe check src/hbof/bazi/application/service.py src/hbof/bazi/domain/chart.py tests/reference/bazi_material_cases.py tests/reference/test_bazi_material_cases.py tests/unit/bazi/test_chart_invariants.py tests/integration/test_bazi_determinism.py` | 0 | All checks passed |
| 下方記憶體探針 | 0 | 重現三項問題並驗證替代時區。初次直接斷言 48 小時及直接呼叫 1900 年 now 均以 1 結束，整合時漏匯入測試函式的一次以 1 結束，修正探針後完成 |

<details><summary>可重跑的 PowerShell 驗證指令</summary>

```powershell
@'
from tests.reference.bazi_material_cases import GEJU_CASES,SourceKind
from datetime import datetime,UTC
from lunar_python import Solar
import csv,sys
from pathlib import Path
assert not any(k.startswith('hbof') for k in sys.modules)
with open('tests/reference/fixtures/solar_terms.csv') as f:
    jie=[datetime.fromisoformat(r['instant_utc']) for r in csv.DictReader(f) if int(r['longitude_deg'])%30==15]
cases=[c for c in GEJU_CASES if c.provenance.kind==SourceKind.SYNTHETIC]
gaps=[]
for c in cases:
    assert c.timezone=='UTC'
    t=datetime.fromisoformat(c.birth_local).replace(tzinfo=UTC)
    gaps.append((min(abs(t-j) for j in jie),c.case_id))
    b=Solar.fromYmdHms(t.year,t.month,t.day,t.hour,t.minute,0).getLunar().getEightChar()
    b.setSect(1)
    assert (b.getYear(),b.getMonth(),b.getDay(),b.getTime())==c.expected_pillars,c.case_id
    source=Path('..',c.expected_geju.source.source_file).read_text(encoding='utf8')
    if ' '.join(c.expected_pillars) not in source:
        assert c.case_id=='spec-us6-19-b' and c.expected_geju.source_quote in source and c.expected_pillars[-1] in c.expected_geju.source_quote
print('verified',len(cases),'unique',len({c.birth_local for c in cases}),'minimum',min(gaps))
print([c.case_id for c in cases if c.birth_local.startswith('2086-02-22')])
for c in cases:
    t=datetime.fromisoformat(c.birth_local).replace(tzinfo=UTC)
    nearest=min(jie,key=lambda j:abs(t-j))
    if abs(t-nearest).days<2: print(c.case_id,t,nearest,abs(t-nearest))
    if c.case_id.endswith('xuantong'): print('Xuantong', t,abs(t-nearest))
from tests.unit.bazi.test_chart_invariants import MOMENTS,BAZI_SETTINGS,_chart,build_bazi_service
from tests.conftest import calendar_service
from tests.integration.test_bazi_determinism import frozen_clock,FROZEN_INSTANTS
import hbof.bazi.domain.liunian as ln
import hbof.bazi.domain.dayun as dy
import datetime as dt
import time
from dataclasses import replace
s=build_bazi_service(calendar_service.__wrapped__())
for name, start in [('demo',1990),('yin-year',2023)]:
    for config, settings in BAZI_SETTINGS.items():
        rows=[]
        for sex in ['male','female']:
            c=_chart(s,MOMENTS[name],sex,settings).chart
            end=c.dayun.end_boundary.latest.year
            years=[r.year for r in c.liunian]
            print(name,config,sex,c.dayun.direction,start,end,len(years))
            assert years==list(range(start,end+1))
            rows.append(c.liunian)
        assert all(replace(m,segments=f.segments,is_change_year=f.is_change_year)==f for m,f in zip(*rows))

from tests.unit.bazi.test_chart_invariants import test_gender_changes_only_dayun_and_liunian_attribution
class Shortened:
    def chart(self, inp):
        r=s.chart(inp)
        if inp.gender=='male':
            return replace(r,chart=replace(r.chart,liunian=r.chart.liunian[:-1]))
        return r
test_gender_changes_only_dayun_and_liunian_attribution(Shortened(),'demo','default')
print('T100 passed with truncated tail')
for t in FROZEN_INSTANTS:
    with frozen_clock(t):
        assert dy.datetime.now(dt.UTC)==ln.dt.datetime.now(dt.UTC)==t
        print('UTC year', t.year,'time.gmtime native',time.gmtime().tm_year)
        for key,fn in [('datetime.now',dy.datetime.now),('datetime.today',ln.dt.datetime.today),('date.today',ln.dt.date.today)]:
            try: print(key,fn())
            except OSError as err: print(key,err)
assert dy.datetime is dt.datetime and ln.dt is dt
from tests.reference.test_bazi_material_cases import test_geju_whole_chart
from zoneinfo import ZoneInfo
cal=calendar_service.__wrapped__()
for c in GEJU_CASES:
    if c.case_id in ('spec-us6-table-b3','material-19.1-yu-hede'):
        z=replace(c,timezone='Asia/Taipei')
        d=datetime.fromisoformat(z.birth_local).replace(tzinfo=ZoneInfo(z.timezone))
        gap=min(abs(d-j) for j in jie)
        b=Solar.fromYmdHms(d.year,d.month,d.day,d.hour,0,0).getLunar().getEightChar()
        assert (b.getYear(),b.getMonth(),b.getDay(),b.getTime())==z.expected_pillars
        assert gap.days>=2
        test_geju_whole_chart(cal,z)
        print(z.case_id,'Taipei OK',gap)
'@ | .venv/Scripts/python.exe -X utf8 -
```

</details>

## 6. 需要人工確認

建議採上述裁決。四題的原始 Red 與修正原因仍須由執行者按 T101 留存。可考慮新增 docs/review-profile.md，固定審查方式。此報告限四題，不取代合併前獨立審查。
