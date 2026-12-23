# 002 設計修正與驗證紀錄

**日期** 2026-12-19　**範圍** [plan v1.1.0](../plan.md) 的 OD-01～08 及 [前次審查](20261219-spec-codex-4.md) 的七項發現。

**結論為 PASS WITH WARNINGS。** 七項設計問題已有對應修訂，六項決策核准已記錄。已實跑 OD-02 的依賴與契約型別驗收。待追蹤項目是單版發布時間例外和開發依賴的中度公告。其餘 002 產品驗收須在對應實作後執行。本次由 Claude 修訂 research，Gemini 透過 agy 修訂 Python 契約及 quickstart，Codex 整合並執行最後驗證。本紀錄不取代 tasks 完成後的獨立審查。

## 核准與可追溯性

- 2026-12-19 專案負責人於對話核准 OD-01～05、08 修正版，OD-06、07 不阻擋 tasks。基準 commit 為 `67f4b7d4d542175d058d4d9c7ac52c1cfe0e9a4a`。此 commit 未包含本次未提交的計畫，實際核准範圍以 v1.1.0、下列工作檔指紋及 [第十二輪裁決](../spec.md) 辨識。
- plan.md SHA-256 為 `1D2ADDA5F0E2B6F8EE40A6F67AF864470F779C1B5AC2D5A426A5A2B04847C5DE`。本次沒有提交 Git、變更憲章、改動 001 產品程式或部署。
- 規格統計為 69 項 FR、21 項 SC、87 個驗收情境。US1 到 US7 依序 5、14、17、11、9、19、12 項。未提供圖譜 MCP，以原始碼、契約和定向執行結果核對。

## 逐項覆核

| 原問題 | 修正與驗證 | 尚需實作時驗收 |
|---|---|---|
| SPEC-001 | FR-029、US3 #16、R-02、R-07、Python §7 保留 UTC 秒數選節。0～86,400 秒逐秒獨立比對 half-up 及滿時辰。以獨立 1996 小暑 fixture 驗證交接兩側各 29、30、31、7,199、7,200 秒及恰好交接。Kolkata 合成時刻保留 :50 秒。 | 新介面於快取邊界、兩方向、空窗口、重疊、跳時及不連續區間的實作回歸。 |
| SPEC-002 | R-13 要求同一批至少 500 組完整輸入逐欄一致，不許排除流年。重跑 500 組外部來源探測，涵蓋 201 年、12 時支、四種方向組合與 6 旬空類型，並檢查四柱 WuXing 及每組十步大運均能取值。 | 生成獨立 fixture 與來源紀錄，比對 002 的實際輸出後才可判定 SC-003。 |
| SPEC-003 | FR-031、032、039、US5 #9、data-model §2.21–22、OpenAPI 已對齊。修正前斷言在 ChildhoodRow.real_age 失敗，修正後兩種列的三組起訖、唯一旗標及簡法區間均通過。小暑案例重現 7～8 歲。 | 後端逐分鐘輸出上下界，前端只顯示，驗證第十步終界及跨年分段。 |
| SPEC-004 | 兩份獨立 lockfile、TS 6.0.3 與 5.9.3 的 peer 隔離已實測，詳見下節。 | 建立應用後執行全專案 lint、型別檢查、建置、元件及 E2E。 |
| SPEC-005 | Python §1、§5、§7 及 R-01、R-12 明列匯入例外與全站比對。002 的 166 份 schema 內部參照可解析。兩份契約共 36 個同名 schema，僅 ErrorCode、ErrorDetails 不同，原有 21 碼皆保留，共用 25 碼，原錯誤細節屬性一致，聯集 174 份 schema。 | 實作後對 app.openapi()、AST 正反例及凍結 001 行為實跑。 |
| SPEC-006 | 解析決策表確認六項 Approved 2026-12-19、兩項非阻擋，OD-06、07 未代為核准。 | 所列驗收項需有 tasks 與測試追溯。 |
| SPEC-007 | FR-030、US3 #17、R-08 將 UTC 間隔與 clock_local 加法分開。001 實測臺北 07:30／06:30、Lord Howe 07:15／06:45；不得假設夏令時間固定差一小時。 | 以固定間隔驗證跨日、夾日、捨分鐘與真太陽時設定。 |

另已向 Docker Hub 查得 Node 24.18.1-bookworm-slim 與 NGINX 1.30.6-alpine 的索引 digest，記入 R-17。R-12、R-17 與 quickstart 列出可信代理 IP、分桶共用變數、429、413 及 4,096／4,097 bytes。未建立或掃描前端映像。重跑前次報告附錄的 518,400 盤試算，歷史分佈 480,729／23,703／13,968 與候選數分佈 387,053／125,260／6,087 再次吻合。

## 已執行的指令與限制

在 repo 根目錄執行，後端篩選測試結束碼 0，共 452 passed。涵蓋現行架構、HTTP 安全、規則版本及契約。

```powershell
Set-Location backend
.venv/Scripts/python.exe -B -m pytest -q -p no:cacheprovider tests/unit/test_architecture_boundaries.py tests/integration/test_http_security.py tests/unit/calendar/test_rule_version.py tests/contract
Set-Location ..
```

Node 24.18.1、Corepack 0.35.0、pnpm 12.30.1。首次型別生成因巢狀 pnpm 找不到 pnpm.cjs 而失敗，改成明確呼叫 Corepack，以下指令重跑通過。型別檢查僅針對契約產物。

```powershell
Set-Location frontend
corepack.cmd pnpm --dir tools/openapi install --frozen-lockfile --strict-peer-dependencies
corepack.cmd pnpm install --frozen-lockfile --strict-peer-dependencies
corepack.cmd pnpm run gen:api
corepack.cmd pnpm exec tsc --ignoreConfig --noEmit --strict --target es2022 --module preserve src/api/schema.gen.ts
corepack.cmd pnpm exec vue-tsc --ignoreConfig --noEmit --strict --target es2022 --module preserve src/api/schema.gen.ts
corepack.cmd pnpm audit --prod --audit-level high
corepack.cmd pnpm --dir tools/openapi audit --audit-level high
corepack.cmd pnpm audit --audit-level high
corepack.cmd pnpm why glob
Set-Location ..
```

- **發布時間例外**　pnpm 解析精確版本時自動產生 `minimumReleaseAgeExclude`，僅限 `vue-router@5.7.6`。移除後重跑遇到 ERR_PNPM_MINIMUM_RELEASE_AGE_VIOLATION，已核對 npm 的 integrity 與 lockfile 相同，保留原生成的單版例外後重跑。這項驗證有使用該例外。發布滿 24 小時後（臺北 2026-12-20 01:42:55 起）應移除此項並重跑。未啟用 vue-router 所附的選用技能。
- **稽核**　主專案正式依賴與獨立工具稽核均未報已知漏洞。主專案含開發依賴時有 4 則 moderate，涉及 glob、minimatch；glob 13.0.7 由 @vue/test-utils → js-beautify 引入。未修改核准套件版本或強制跨主版覆寫，追蹤上游修補。
- **重現性**　重跑 frozen install 及產生器前後均取得相同 SHA-256。主專案 pnpm-lock.yaml 為 `C761D17BD0E1DECB0E897A3A4ACFDFDD6DD25F3260E3A7B1732172D12B86ADC5`，工具鎖檔為 `B37E53CCD11FA02855631B511C777B6F60B641A9483284066C740EFF6BC0F69D`，schema.gen.ts 為 `D381A883693C280028F351B38EC91C99179828F9F475590A280E8E5C8BF4D5B6`。

<details><summary>重跑契約與秒差檢查（PowerShell，根目錄）</summary>

```powershell
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
@'
from pathlib import Path
import json, re
base=Path('specs/002-bazi-chart')
doc=json.loads((base/'contracts/openapi.json').read_text(encoding='utf8'))
schemas=doc['components']['schemas']
ref=lambda n:{'$ref':'#/components/schemas/'+n}
for row in ['ChildhoodRow','DayunStep']:
 s=schemas[row]
 for name,typ in [('real_age','YMDRange'),('virtual_age_range','IntRange'),('year_range','IntRange')]:
  assert name in s['required'],(row,name)
  t=schemas[s['properties'][name]['$ref'].split('/')[-1]]
  assert t['required']==['start','end'] and t['additionalProperties']==False
  assert t['properties']=={key:ref(typ) for key in ('start','end')}
for typ in ['IntRange','YMDRange','YMDHRange','LocalDateTimeRange']:
 assert set(schemas[typ]['required'])=={'earliest','latest','is_unique'}
assert schemas['ShorthandLabel']['properties']['years']==ref('IntRange')
for name in ('minutes_diff','seconds_diff'):
 assert name in schemas['QiyunDetail']['required'] and schemas['QiyunDetail']['properties'][name]['$ref']==ref('IntRange')['$ref']
for path in re.findall(r'"\$ref":\s*"([^"]+)"',json.dumps(doc)):
 t=doc
 for key in path.split('/')[1:]:t=t[key]
err=doc['components']['responses']
assert err['PayloadTooLarge']['x-error-codes']==['API_PAYLOAD_TOO_LARGE']
assert 'API_REQUEST_MALFORMED' in schemas['BaziChartRequest']['properties']['gender']['description']
print('OK',len(schemas),'schemas, ranges, seconds, 413, gender, refs')
from datetime import datetime,timedelta
from csv import DictReader
from decimal import Decimal, ROUND_HALF_UP
import bisect
rows=list(DictReader(Path('backend/tests/reference/fixtures/solar_terms.csv').open(encoding='utf-8-sig')))
jie=[datetime.fromisoformat(r['rounded_minute_utc']) for r in rows if r['year']=='1996' and r['term_code'] in ('mangzhong','xiaoshu','liqiu')]
assert len(jie)==3
for sign in (-1,1):
 for seconds,mins,blocks in ((29,0,0),(30,1,0),(31,1,0),(7199,120,0),(7200,120,1)):
  at=jie[1]+sign*timedelta(seconds=seconds)
  target=jie[bisect.bisect_right(jie,at)-(sign==1)]
  assert target==jie[1]
  S=int(abs((target-at).total_seconds()))
  assert (S+30)//60==mins and S//7200==blocks
assert bisect.bisect_right(jie,jie[1])==2
for S in range(86401):
 assert (S+30)//60==int((Decimal(S)/60).quantize(Decimal(1),rounding=ROUND_HALF_UP))
 assert S//7200==timedelta(seconds=S)//timedelta(hours=2)
print('FR-029: 86401 integer seconds, 10 directional boundaries plus exact hit OK')
c=json.loads(Path('specs/001-calendar-foundation/contracts/openapi.json').read_text(encoding='utf-8-sig'))
cs=c['components']['schemas']
assert set(c['paths']).isdisjoint(doc['paths'])
assert len(c['paths'])==6 and list(doc['paths'])==['/api/v1/bazi/chart']
shared=cs.keys()&schemas.keys()
assert len(shared)==36 and {k for k in shared if cs[k]!=schemas[k]}=={'ErrorCode','ErrorDetails'}
assert set(schemas['ErrorCode']['enum'])-set(cs['ErrorCode']['enum'])=={'BAZI_UNKNOWN_RULE_SETTING','BAZI_GENDER_REQUIRED','BAZI_GENDER_INVALID','BAZI_RATE_LIMITED'}
assert len(schemas['ErrorCode']['enum'])==25 and set(cs['ErrorCode']['enum']) < set(schemas['ErrorCode']['enum'])
assert schemas['ErrorDetails']['properties']==cs['ErrorDetails']['properties']
print('OpenAPI union OK',len(cs.keys()|schemas.keys()),len(shared),'shared')
for f in ['plan.md','research.md','quickstart.md','data-model.md','contracts/python-interface.md','spec.md']:
 t=(base/f).read_text(encoding='utf-8')
 assert not any(v in t for v in ['正由專案負責人裁定','未核准前','尚未核准','OD-01～OD-08 核准後','q = m // 120','API_VALIDATION_FAILED','1,500 分鐘 ×','.npmrc','待 OD-02','全部 Pending','OD-02 待核准','待專案負責人核准']), f
 if f=='plan.md':
  ods=[l.split('|') for l in t.splitlines() if l.startswith('| OD-') and len(l.split('|'))==8]
  assert len(ods)==8
  assert [o[1].strip() for o in ods if o[4].strip()=='是' and o[6].strip()=='Approved 2026-12-19']==['OD-01','OD-02','OD-03','OD-04','OD-05','OD-08']
  assert [o[1].strip() for o in ods if o[4].strip()=='否' and o[6].strip()=='非阻擋']==['OD-06','OD-07']
 if f=='research.md':assert len(re.findall('sha256:[0-9a-f]{64}',t))==2
print('Decision table and digest checks OK')
'@ | backend/.venv/Scripts/python.exe -B -
```

</details>
