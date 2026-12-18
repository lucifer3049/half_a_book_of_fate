# coordinator 審查報告：001-calendar-foundation（共用曆法基礎層）

## 1. 審查資訊

| 項目 | 內容 |
|---|---|
| 角色 | coordinator（tasks T171） |
| 審查 agent | Claude Code（claude-opus-5-5） |
| skill 版本 | sdd-review 1.0.0 |
| 專案設定檔 | 無（`AGENTS.md` 未指定；`docs/review-profile.md`、`.review-profile.md` 不存在）。暫用設定同 T169／T170 兩份報告 §1：Spec Kit、報告存於 `specs/001-calendar-foundation/reviews/`、可執行 `backend/.venv` 內的 ruff／pytest 與放在系統暫存資料夾的拋棄式腳本、禁止修改專案檔案與變更 git 狀態、禁止連網 |
| 日期 | 2026-12-17 |
| Feature | `specs/001-calendar-foundation/` |
| Commit | `53a6f44b22d3b24475eac275fd011cc428745459`（分支 `001-phase9-review`）；未提交變更：只有兩份待整合的審查報告（`reviews/20261217-code-claude.md`、`reviews/20261217-qa-claude.md`，untracked），沒有程式或 SDD 文件變更 |
| 比較基準 | `43455ada347c9d33d67eb593666273aaf1cd53cc`（`git merge-base HEAD main`；`main..HEAD` 13 個 commit；`main` 上沒有任何 `backend/src` 檔案、repo 沒有 tag） |
| 涵蓋 task | T171（整合 T169、T170）；裁決範圍＝兩份報告涵蓋的 T003–T168 |
| 不在範圍 | 重做完整 code／qa 審查；Docker 建置、Gitleaks、Trivy、CodeQL、GitHub Actions（本機未安裝、repo 無 remote、禁止連網）；前端（本 Feature 沒有） |
| 上一輪報告 | 無（本 Feature 第一次合併前整合裁決）。設計定案前的 spec 審查（`20261215-spec-gemini.md`、`spec-review-2026-12-15*.md`）屬另一關卡，未納入本次整合 |

## 2. 審查摘要

本次整合 T169（code）與 T170（qa）兩份報告，兩者審查同一個 commit `53a6f44`，結論都是 PASS WITH WARNINGS，都沒有 P0／P1。我逐項打開引用的檔案與行號核對，也用拋棄式腳本實際重現了 7 項問題（R-001、R-003、R-004、R-007、R-011 與 2 項設定檔問題），並重跑了 232 項相關測試與 ruff。兩份報告引用的證據都存在，描述的也是同一件事；裁決後沒有成立的 P0／P1。主要問題有兩個。一是 2026-12-17 的負責人決議中，有兩項改變或例外了 spec 的 `MUST`（FR-022、FR-030），卻只記在 data-model／research／tasks，違反憲法原則 I「先更新上游文件」（R-001，P2）。二是 CI 的安全關卡與容器驗證從未實際執行，T172 的合併條件目前不成立（R-002，待確認）。

**結論：APPROVED WITH WARNINGS**。這是審查裁決，不代表可以合併：T172 在 R-001 與 R-002 處理完之前 `MUST NOT` 核准合併（見 §4.5）。

| P0 | P1 | P2 | P3 | 待確認 |
|---|---|---|---|---|
| 0 | 0 | 2 | 10 | 1 |

## 3. 問題清單

### R-001 [P2] 2026-12-17 有兩項負責人決議改變或例外了 spec 的 `MUST`，卻只記在 data-model／research／tasks；spec 與 plan 都沒有更新

- **來源**：claude:CODE-001
- **裁決**：成立（拆成三點分別裁決，見「描述」）
- **證據等級**：已重現（行為）／程式碼確認（文件）
- **類型**：缺陷（上下游文件矛盾）
- **位置**：`specs/001-calendar-foundation/data-model.md:389`（`is_after_lichun`：「不另附限制說明代碼」）、`data-model.md:364`；`research.md:366-367`（`ROK` 在 `1.0.0` 內加入、不升版）；`backend/src/hbof/calendar/data/local_lunar_table_regions.py:15-17`；`backend/src/hbof/calendar/domain/rule_version.py:23`（`"1.0.0"`）；`tasks.md:437`（T099 補正）、`:637`（T124）
- **對應規範**：constitution 原則 I（「上下游文件或實作出現矛盾時，`MUST` 先釐清並更新上游文件」；權威順序 constitution ＞ spec ＞ plan ＞ tasks ＞ code）；開發流程第 5 點（領域規則爭議裁決 `MUST` 記錄於 `plan.md`／`research.md` 或 ADR）；spec FR-008、FR-022、FR-030
- **描述**：依權威順序，下游文件不能覆寫 spec。負責人核准代表意圖正當，但要寫進 spec 才有效力。我依「決議是否和 spec 字面衝突」分三點裁決：
  1. **FR-022 與 `is_after_lichun`（真正的衝突，成立）**：FR-022 規定不可判定的欄位「`MUST`……說明缺少什麼」。data-model:389 卻明定等級 B／C／D 窗口跨 UTC+8 元旦時，`is_after_lichun` 為 `null`、列入 `undetermined_fields`，「不另附限制說明代碼」。其他不可判定欄位都有對應的 `Limitation` 與 `affected_fields`（data-model §1.5），只有這個欄位沒有說明。
  2. **FR-030 與 `ROK`（形式上衝突，實質無害，部分成立）**：FR-030 規定規則變更 `MUST` 升規則版本號，沒有「未發布可不升」的例外。research.md:367 在決議前也自己寫著「依 FR-030／R-07 至少升 MINOR」。實質上，`main` 沒有任何 `backend/src`，repo 也沒有 tag，`1.0.0` 從未發布，沒有任何使用者看過不含 `ROK` 的 `1.0.0`，所以 FR-030 要保護的「規則變更可辨識」沒有受損。問題只在於 spec 缺少這條例外的紀錄。
  3. **FR-008「該年立春」定義（不構成 spec 衝突，但紀錄位置不符，部分成立）**：spec 沒有定義「該年立春」，data-model 補上定義（UTC+8 公曆年）屬於合法的細化，不是矛盾。但這屬於領域規則裁決，而且推翻了原本的 UTC 年規則（tasks:437），依開發流程第 5 點要記在 plan／research 或 ADR。目前 research.md 與 plan.md 都找不到「該年立春」或「UTC+8 後的公曆」（`grep` 0 筆），只在 data-model 與 tasks 有。
  - 其他 2026-12-17 決議（`NEAR_SHICHEN_BOUNDARY` 等距取較早邊界、限制說明 `affected_fields` 對照表、`rule_manifest()` 語意、OpenAPI `default: null` 正規化、`logging.raiseExceptions = False`）都在細化 spec 沒有規定的地方，並已記在 data-model／contracts／research，**不構成** spec 衝突。我實測 `NEAR_SHICHEN_BOUNDARY` 在 00:00／00:30／00:31／23:30 等時刻的輸出，旗標都有輸出，`affected_fields` 也都不為空。
- **發生條件**：第 1 點：UTC+8 以西時區在 12-31／01-01 的等級 B／C／D 查詢。第 2、3 點：以 spec 為準驗收的人，或依 spec 開發的下游模組（002 八字）。
- **實際影響**：計算結果本身正確、確定，也符合負責人的意圖。但照 spec 字面驗收時，實作會被判不符；下游模組也可能依 FR-022 預期「每個 `null` 欄位都有限制說明」。
- **證據**：本輪重現（真實 DE440s service，TestClient）：`America/New_York` 2023-12-31 等級 C → `undetermined_fields ['hour_pillar','is_after_lichun','shichen']`、`is_after_lichun None`、`lichun_instant_utc None`，`limitations` 只有 `HOUR_UNKNOWN`、`LATE_ZI_ADVANCE_POSSIBLE`，沒有任何一項說明 `is_after_lichun`。對照組：`Asia/Taipei` 2024-01-01 等級 C 為 `False`／`2024-02-04T08:27:00Z`。`Europe/London` 2023-12-31 亥時（UTC+8 為 01-01 05:00–07:00，沒有跨元旦）為 `False`。`grep -c 2026-12-17`：spec 0、plan 0、data-model 4、research 11、tasks 98。
- **改善方向**（二擇一，由負責人決定，見 §6）：(A) 只改文件：在 spec 新增「Clarifications Session 2026-12-17」，寫入 FR-008 的定義、FR-022 中 `is_after_lichun` 的例外（或改為要求說明）、FR-030 的「首次發布前不升版」例外；在 plan 新增 2026-12-17 決議表；在 research 補一條「該年立春」的 Decision／Rationale。(B) 改實作：為此情形新增限制說明代碼（會改契約與 golden snapshot），`ROK` 改為升規則版本。建議採 (A)，因為行為已經核准，而且 (B) 會改動契約。

### R-003 [P2] 帶末尾斜線的已知路徑回 307，不是契約規定的 404 `API_NOT_FOUND`；`Location` 由請求的 `Host` 組成，POST 出生資料也會被 307 原樣導向（原 P3，升級）

- **來源**：claude:QA-004（另含 claude:QA-010 第 1 點中與此相關的測試缺口）
- **裁決**：成立；嚴重度由 P3 升為 P2
- **證據等級**：已重現
- **類型**：缺陷
- **位置**：`backend/src/hbof/main.py:166-174`（`FastAPI(...)` 沿用預設 `redirect_slashes=True`）
- **對應規範**：FR-036；`contracts/openapi.json` info.description「未定義的路徑回 404 `API_NOT_FOUND`」「所有錯誤回應採一致格式 `ErrorResponse`」
- **描述／證據**：本輪重現（`Host: evil.example`、`follow_redirects=False`）：`GET /api/v1/calendar/solar-terms/2024/` → `307 http://evil.example/api/v1/calendar/solar-terms/2024`；`GET /healthz/` → `307 http://evil.example/healthz`；`POST /api/v1/calendar/birth-moment/` → `307 http://evil.example/api/v1/calendar/birth-moment`。對照組：`GET /api/v1/calendar/nope` → 404 `API_NOT_FOUND`。
- **升級理由**：QA 把它評為 P3，理由是 Host 反射的利用面有限，這點我同意。但這是所有端點都會發生、可穩定重現的**契約不符**（FR-036，契約是單一真相來源），而且受影響的包括帶出生個資 body 的 POST（307 會保留方法與 body）。依嚴重度定義，這屬於「邊界條件錯誤」的 P2，不是「非必要改善」。
- **改善方向**：`redirect_slashes=False`（router 同步處理），讓這類路徑回 404 `API_NOT_FOUND`；依輕量變更規則，先在 `test_error_code_matrix.py` 補失敗的回歸列，再修。

### R-002 [待確認，P2；T172 合併前置條件] CI 安全關卡（Gitleaks、Trivy fs／image、CodeQL）、docker job 與 T164 容器驗證從未實際執行

- **來源**：claude:QA-001、claude:CODE §6 第 1 點（兩方一致）
- **裁決**：待確認。這不是已確認的實作缺陷：驗證有誠實標示「未執行」，沒有捏造。但這是 T172 的**合併前置條件**，目前不成立。
- **證據等級**：待確認（缺環境）
- **類型**：風險
- **位置**：`.github/workflows/backend-ci.yml`（`secrets`、`deps`、`docker`、`image-scan`）、`.github/workflows/codeql.yml`；`tasks.md:798`（T164 `[ ]`）、`:818`（T172 要求「CI 全綠（含 CodeQL、Gitleaks、依賴掃描）」）；`verification-report.md` §4、§5
- **對應規範**：constitution 開發流程 4「正式分支 `MUST` 僅接受通過 CI 且經審查的變更」、PR 合併關卡（SAST、密鑰掃描、依賴漏洞掃描 `MUST` 全數通過）、主分支關卡（容器映像安全掃描 `MUST` 通過）；原則 VII（Secrets `MUST NOT` 進版本控制，屬 NON-NEGOTIABLE 核心底線）
- **描述**：已知事實：本機沒有 Docker、Gitleaks、Trivy，repo 沒有 remote，CI 從未在 GitHub 執行過。QA 已做的替代檢查有：以正規式搜尋 git 全歷史（0 個 commit 命中）、檢查曾進入歷史的檔名、`uv lock --check --offline`。這些可以降低風險，但不能取代實際掃描與建置。code 報告另指出 `perf` job 以 p95 < 1 s 作為硬門檻（本機冷快取約 0.38–0.39 s），在共用 runner 上可能不穩定；另有三處「容忍 exit code 5」的區塊已經用不到。
- **對結論的影響**：若首次 CI 出現 Gitleaks 命中，依原則 VII 屬 P0；若有逾期的 HIGH／CRITICAL 依賴漏洞或映像建置失敗，屬 P1。屆時本裁決要改判 REJECTED。
- **改善方向**：建立 GitHub remote 並以 PR 觸發 CI（需要負責人授權推送）；逐 job 確認全綠，把 Gitleaks、Trivy、CodeQL、docker job 的實際輸出補記到 `verification-report.md`；T164 依 docker job 的結果勾選。

### R-004 [P3] 允許來源的非法 CORS 預檢（不允許的方法或標頭）回 `400 text/plain`，不是 `ErrorResponse`

- **來源**：claude:QA-005（另含 QA-010 中的測試缺口）
- **裁決**：成立，維持 P3
- **證據等級**：已重現
- **位置**：`backend/src/hbof/main.py:126-134`（Starlette `CORSMiddleware` 預設的拒絕行為）；`backend/src/hbof/shared/http/origin_guard.py`（只檢查 Origin）
- **對應規範**：契約「所有錯誤回應採一致格式」；research R-09（`research.md:289`、`:303`）
- **證據**：本輪重現：`Origin: http://localhost:5173` 加 `ACRM: PUT` → `400 text/plain 'Disallowed CORS method'`；`ACRH: x-custom` → `400 text/plain 'Disallowed CORS headers'`；不允許的 Origin → `403 application/json`（正確）。
- **理由**：沒有安全影響（瀏覽器仍會擋下實際請求），只發生在允許來源的前端誤用時。和 R-003 屬於同一類問題（框架預設回應繞過契約的錯誤格式），但根本原因不同，所以分開列。
- **改善方向**：讓 `origin_guard` 對預檢一併驗證方法與標頭，回 JSON 錯誤；或在契約中明列此例外。補測試。

### R-005 [P3] `--no-access-log` 被 `configure_logging()` 抵銷（`uvicorn.access` 被設為 `propagate = True`），回應也帶 `server: uvicorn`

- **來源**：claude:QA-003（另含 QA-010 第 2 點）
- **裁決**：成立，維持 P3
- **證據等級**：程式碼確認（本輪）；已重現（QA，真實 uvicorn）
- **位置**：`backend/src/hbof/shared/logging.py:46`（`_ROUTED_LOGGERS` 含 `uvicorn.access`）、`:105-109`（`routed.propagate = True`）；`backend/Dockerfile:95-100`（CMD 沒有 `--no-server-header`）
- **對應規範**：research R-09「關閉 uvicorn 預設 access log（`--no-access-log`）」
- **理由**：白名單 formatter 只輸出訊息樣板，會丟掉 client IP 與路徑等參數。QA 在真實行程中測得金絲雀值出現 0 次，所以**沒有違反** FR-032 與原則 VII，只是偏離 R-09 的設計意圖，日誌量加倍，縱深防禦也變弱。
- **改善方向**：保留 `uvicorn.access` 的 `propagate=False`（或設 `disabled`）；CMD 加 `--no-server-header`；補一個走 uvicorn CLI 路徑的日誌測試。

### R-006 [P3] uvicorn 沒有標頭讀取逾時，慢速或閒置連線可以無限期占用單一 worker

- **來源**：claude:QA-002
- **裁決**：成立，維持 P3（部署面風險）
- **證據等級**：已重現（QA probe4）；本輪核對 Dockerfile CMD，程式碼確認（沒有 `--limit-concurrency`、`--timeout-keep-alive`）
- **位置**：`backend/Dockerfile:95-100`
- **理由**：依設計，容器部署在私有網路，前方有 TLS 終止代理（research R-09），代理的逾時設定才是主要防線。
- **改善方向**：在正式上線關卡明定反向代理 `MUST` 設定標頭／本文讀取逾時與每 IP 連線上限；必要時在 CMD 加 `--limit-concurrency`。

### R-007 [P3] 限流以 IPv6 /64 為鍵，再加上 10,000 鍵的 LRU 淘汰：持有大段位址的用戶端可以放大額度，自己的 bucket 被淘汰後也會重置

- **來源**：claude:QA-006
- **裁決**：成立，維持 P3（已核准設計的已知限制）
- **證據等級**：已重現（本輪：耗盡後第 21 次回 `1`；送入 10,000 個其他鍵後，原鍵 `acquire` 回 `None`，重新放行）
- **位置**：`backend/src/hbof/shared/http/rate_limit.py`
- **理由**：/64 與 10,000 鍵 LRU 是 research R-09 已核准的設計。年度快取上限（1900–2100）可以防止運算耗盡，所以主要影響是請求量配額。要重置自己的 bucket，必須先湧入 10,000 個不同的來源，這本身就是分散式濫用，屬於邊緣層的防護範圍。
- **改善方向**：在 research R-09 記為已知限制；在正式上線關卡要求邊緣層做粗粒度或全域限流。

### R-008 [P3] base image 以可變 tag 釘選；Trivy image 閘門沒有「上游尚無修補」漏洞的處理政策

- **來源**：claude:QA-007、claude:CODE §6 第 1 點（base image 部分重複，已合併）
- **裁決**：成立，維持 P3
- **證據等級**：程式碼確認
- **位置**：`backend/Dockerfile:14-19`（已自列 TODO）；`.github/workflows/backend-ci.yml:387-390`（`--severity HIGH,CRITICAL --exit-code 1`，沒有 `--ignore-unfixed`）；repo 沒有 `.trivyignore`
- **改善方向**：在有 Docker 的機器取得 digest 後寫入；由負責人決定「上游尚無修補」的政策，寫入 plan「依賴漏洞修補政策」（見 §6）。這項可能讓 R-002 的 `image-scan` 長期紅燈，建議在首次跑 CI 前先決定。

### R-009 [P3] CI `concurrency` 群組讓 main 上的排程執行與推送執行互相取消

- **來源**：claude:QA-008
- **裁決**：成立，維持 P3
- **證據等級**：程式碼確認
- **位置**：`.github/workflows/backend-ci.yml:29-31`（`group: backend-ci-${{ github.workflow }}-${{ github.ref }}`、`cancel-in-progress: true`）；`codeql.yml:17-19` 同樣
- **理由**：排程執行只跑 `deps`（其他 job 都有 `if: github.event_name != 'schedule'`），它和 push 到 main 共用 `refs/heads/main` 的群組，所以每週漏洞掃描或 main 的 `image-scan` 可能被取消。被取消的執行會顯示 cancelled，不會被當成通過，所以維持 P3。
- **改善方向**：群組加上 `${{ github.event_name }}`，或只對 `pull_request` 啟用 `cancel-in-progress`。

### R-010 [P3] 開發模式的 `/docs`、`/redoc` 被自家的 CSP `default-src 'none'` 擋住

- **來源**：claude:QA-009
- **裁決**：成立，維持 P3
- **證據等級**：程式碼確認（`security_headers.py:41`；瀏覽器渲染未實測）
- **改善方向**：開發模式也關閉文件頁（契約以 repo 中的 `openapi.json` 為準），或只對這兩個路徑放寬 CSP。

### R-011 [P3] 模組邊界 lint 只禁止 `domain`／`astronomy`／`timezone`，下游模組可以直接匯入 `hbof.calendar.application`、`hbof.calendar.data`

- **來源**：claude:CODE-002
- **裁決**：成立，維持 P3（目前沒有下游模組，屬潛在風險）
- **證據等級**：已重現（本輪：在暫存資料夾的合成檔以專案設定執行 `ruff --select TID251`，3 行匯入只攔下 `hbof.calendar.domain`，`application.service` 與 `data.local_lunar_table_regions` 都沒被攔下，`Found 1 error`）
- **位置**：`backend/pyproject.toml:65-68`
- **對應規範**：`contracts/python-interface.md` §1；constitution 原則 VIII
- **改善方向**：`banned-api` 加入 `hbof.calendar.application`、`hbof.calendar.data`（`hbof.calendar.api` 只開放給 `hbof.main`）；在架構測試補下游匯入檢查。最晚要在 Feature 002 開工前完成。

### R-012 [P3] 驗證報告與 tasks 有過時或殘留的內容

- **來源**：claude:CODE-003
- **裁決**：成立，維持 P3
- **證據等級**：程式碼確認
- **位置**：`verification-report.md:5`（「分支 `001-phase8-polish`…Phase 8 變更尚未提交」）、`:29`（3100 passed；HEAD 為 3103，依 T169）；`tasks.md:700`、`:706`、`:1049`（仍寫「T139 另行追蹤／仍待完成」，但 `:699` T139 已 `[x]`，`lunar-override-review.md` §5 也有 28 個月首的查核結論）；`tasks.md:1053`（空白樣板列 `| T150 | | | | T154 | | |`）
- **理由**：不是捏造，只是沒有更新。但 T172 的核對者需要依這些文件判斷狀態，所以建議和 R-002 的驗證報告補記一起處理。

### R-013 [P3] 容器執行期的測試深度不足：docker job 只在開發模式探測 `/healthz`

- **來源**：claude:QA-010 第 3 點（第 1、2 點已併入 R-003、R-004、R-005）
- **裁決**：成立，維持 P3
- **證據等級**：程式碼確認（`.github/workflows/backend-ci.yml:317-333`，`-e HBOF_ENV=development`，只呼叫 `/healthz`）
- **理由**：「執行期唯讀、不連網」目前只對 `/healthz` 有證據；沒有在 `--read-only --network none` 下送過一筆曆法查詢，也沒有以預設的 production 模式驗證 `HEALTHCHECK`。T164 本身的要求只到 `/healthz`，所以這是加強建議，不是 T164 不符。
- **改善方向**：docker job 在容器內加一筆合成的 `POST /api/v1/calendar/birth-moment`；另以未設 `HBOF_ENV` 的容器確認 `HEALTHCHECK` 轉為 healthy。

## 4. 整合與裁決

### 4.1 各報告結論

| 報告檔 | agent | 角色 | commit | 結論 | P0 | P1 | P2 | P3 | 待確認 |
|---|---|---|---|---|---|---|---|---|---|
| `20261217-code-claude.md` | Claude Code（claude-opus-5-5） | code（T169） | `53a6f44` | PASS WITH WARNINGS | 0 | 0 | 1 | 2 | 0（另有 §6 人工確認 5 項） |
| `20261217-qa-claude.md` | Claude Code（claude-opus-5-5） | qa（T170） | `53a6f44` | PASS WITH WARNINGS | 0 | 0 | 0 | 9 | 1（QA-001，P2） |

- 兩份報告的 commit 相同，報告之後也沒有新 commit，所以不需要檢查是否已在後續 commit 修正。
- 預期角色中缺 `spec`：本 commit 沒有 spec 角色報告。設計定案前的 spec 審查已在 2026-12-15／16 完成，但之後 2026-12-17 的決議沒有經過 spec 層級的審查，這正是 R-001 的成因。

### 4.2 問題統整（去重後）

| R- | 嚴重度 | 裁決 | 來源 | 一句話 |
|---|---|---|---|---|
| R-001 | P2 | 成立（三點分別裁決） | CODE-001 | 2026-12-17 決議例外了 FR-022／FR-030，只記在下游；「該年立春」裁決沒有記在 research／plan |
| R-003 | P2（原 P3） | 成立 | QA-004、QA-010(1) | 末尾斜線回 307 並反射 Host，契約規定回 404 |
| R-002 | 待確認（P2，合併前置條件） | 待確認 | QA-001、CODE §6.1 | CI 安全掃描、容器驗證、T164 從未執行 |
| R-004 | P3 | 成立 | QA-005、QA-010(1) | 允許來源的非法預檢回 text/plain 400 |
| R-005 | P3 | 成立 | QA-003、QA-010(2) | `--no-access-log` 被抵銷、`server` 標頭外露（沒有個資外洩） |
| R-006 | P3 | 成立 | QA-002 | 沒有標頭讀取逾時（部署面） |
| R-007 | P3 | 成立 | QA-006 | /64 加 LRU 淘汰，限流可被放大或重置 |
| R-008 | P3 | 成立 | QA-007、CODE §6.1 | base image 未釘 digest；Trivy 沒有「尚無修補」政策 |
| R-009 | P3 | 成立 | QA-008 | CI concurrency 讓排程與推送互相取消 |
| R-010 | P3 | 成立 | QA-009 | 開發模式 CSP 擋住 `/docs` |
| R-011 | P3 | 成立 | CODE-002 | 邊界 lint 沒擋 `application`／`data` |
| R-012 | P3 | 成立 | CODE-003 | 驗證報告與 tasks 有過時內容 |
| R-013 | P3 | 成立 | QA-010(3) | 容器只驗 `/healthz`（開發模式） |

**不成立或部分不成立的論點**

| 來源 | 論點 | 裁決 | 理由 |
|---|---|---|---|
| CODE-001 第 1 點 | 「該年立春」改為 UTC+8 年，使 FR-008 字面要求與實作不一致 | 部分不成立 | spec 沒有定義「該年立春」，在 data-model 細化不構成矛盾。成立的部分只有「領域規則裁決沒有記在 plan／research 或 ADR」（R-001 第 3 點） |
| CODE-001 第 3 點 | `ROK` 不升版違反 FR-030 | 部分不成立 | `1.0.0` 從未發布（`main` 沒有後端程式碼，也沒有 tag），沒有任何對外的規則版本被改變。成立的部分只有「spec 缺少首次發布前的例外紀錄」 |

### 4.3 意見分歧

1. **QA-004 的嚴重度**：QA 評 P3，理由是 Host 反射的利用面有限。我改判 P2，理由見 R-003：這是所有端點都會發生的契約不符，而且 POST 個資 body 也會被 307 導向。利用面有限的部分我同意 QA，所以沒有升到 P1。
2. **CI 未執行的歸類**：code 報告放在「需要人工確認」並視為合併阻擋項，沒有給嚴重度；QA 評為待確認的 P2。我採 QA 的歸類（沒有工具結果，不能當成已確認缺陷），也採 code 的立場（合併阻擋），並寫明掃描結果會怎麼改變結論。
3. **「只記在 spec／plan 以下的決議」是否構成符合性缺口**（委託方要求裁決）：
   - **改變或例外了 spec 中明文 `MUST` 的決議**（FR-022 的說明義務、FR-030 的升版義務）：**構成**缺口。依權威順序，tasks／data-model／research 都不能覆寫 spec；原則 I 也要求矛盾時 `MUST` 先更新上游。負責人核准讓意圖正當，但沒寫進 spec 就沒有效力，下游驗收與 002 模組依然要以 spec 為準。
   - **只細化 spec 沒有規定之處的決議**（「該年立春」定義、時辰等距取較早邊界、`affected_fields` 對照表、`rule_manifest()` 語意、`default: null` 正規化、`raiseExceptions`）：**不構成** spec 缺口；data-model、contracts、research 本來就是放設計細節的地方。但其中屬於領域規則裁決的（「該年立春」）依開發流程第 5 點要記在 plan／research 或 ADR，目前沒有做到。
   - 這些都不涉及 NON-NEGOTIABLE 條款，也不是要豁免憲法的偏離（不需要 Complexity Tracking）。正確做法是更新 spec（Clarifications），不是申請豁免。

### 4.4 規格符合性與遺漏範圍

- **整體**：US1–US5 的驗收情境、FR-031–FR-036、SC-001–SC-010 都有實作與測試（T169 §4.1 逐條對照，其中多條另以獨立腳本重現）；QA 以約 130 個探測請求驗證安全層，沒有任何 500，金絲雀值在日誌、stderr、header、錯誤回應中都出現 0 次。我抽查的結果與兩份報告一致：232 項相關測試全部通過，ruff 全綠，7 項問題重現結果與報告相同。已知的 spec 層級不符只有 R-001（FR-022）與 R-003（FR-036 契約）。
- **NON-NEGOTIABLE**：原則 II（確定性，SC-004 已重現）、原則 VII 核心底線（日誌與錯誤不含個資、輸入驗證、Secrets 不入庫的替代檢查）都沒有發現違反。原則 V（Red-first）只能依 tasks 的 Red／Green 紀錄確認：各 Phase 以單一 commit 同時提交測試與實作，Red 階段無法從 git 歷史獨立重現。我沒有發現捏造跡象，但這是可稽核性的限制（見 §6）。原則 VI 在本 Feature 不適用（沒有 LLM、沒有自由文字輸出）。
- **遺漏的審查範圍**：
  1. 沒有任何角色實際執行 Docker、Gitleaks、Trivy、CodeQL、GitHub Actions（R-002）。
  2. 2026-12-17 的決議沒有經過 spec 角色審查（R-001）。
  3. 兩份報告與本整合都由同一個模型（claude-opus-5-5）執行。三者是各自獨立的執行，也遵守了「不先讀他人報告」的規則，但模型多樣性有限（見 §6）。
  4. 74 個測試檔與 8 支 fixture 產生腳本沒有逐檔細讀，以抽查加實跑為主；fixture 的獨立性由 `test_tools_independence.py` 強制。
  5. 前端：本 Feature 沒有前端。

### 4.5 必須修復的問題（T172 合併前）

| 優先 | R- | 要求 | 說明 |
|---|---|---|---|
| 1 | R-002 | `MUST` | 首次 CI 全綠（lint、type、test、perf、secrets、deps、docker、image-scan、CodeQL），T164 依 docker job 勾選，結果補記於 `verification-report.md`。依憲法開發流程 4 與 T172，未通過前 `MUST NOT` 合併；Secrets 檢查涉及 NON-NEGOTIABLE 核心底線，不能以豁免繞過 |
| 2 | R-001 | `MUST` | 由負責人選擇 (A) 或 (B)（見 §6），並把結果寫回上游。選 (A) 只需修改文件：spec Clarifications Session 2026-12-17、plan 決議表、research 補「該年立春」 |
| 3 | R-008（政策部分） | `SHOULD`（首次 CI 前） | 先決定 Trivy 對「上游尚無修補」漏洞的政策，避免 `image-scan` 卡住 R-002 |
| 4 | R-003 | `SHOULD` | 只需改一行設定並補一列回歸測試（先 Red 再 Green）；若延後處理，`MUST` 登記為追蹤任務並經負責人同意 |
| 5 | R-012 | `SHOULD` | 和 R-002 的驗證報告補記一起更新，避免 T172 核對時誤判 |

### 4.6 建議改善項目（可在合併後追蹤）

- R-011：Feature 002 開工前 `MUST` 補上（否則下游模組匯入內部套件時，CI 攔不下）。
- R-004、R-005、R-010：錯誤格式、日誌設定與開發工具的一致性，可一起修。
- R-006、R-007、R-013：列入正式上線關卡（反向代理逾時與連線上限、邊緣或全域限流、容器內的實際查詢與 production 模式 `HEALTHCHECK`）。
- R-008（digest 部分）、R-009：CI 與供應鏈的強化。
- 其他（code 報告 §6）：移除已用不到的「exit code 5 容忍」區塊；觀察 `perf` job 在共用 runner 上是否穩定。

### 4.7 回歸案例候選

| 通則 | 建議回歸測試名稱 | 來源 |
|---|---|---|
| 框架預設回應（末尾斜線轉址、CORS 預檢拒絕等）都要走統一的 `ErrorResponse` 契約 | `test_trailing_slash_paths_return_api_not_found`、`test_disallowed_preflight_from_allowed_origin_returns_error_envelope` | R-003、R-004 |
| 每個列入 `undetermined_fields` 的欄位，都要有說明它的 `Limitation`，或在 spec 明列例外 | `test_every_undetermined_field_is_explained_by_a_limitation` | R-001 |
| 負責人決議若改變 spec 的 `MUST`，要在同一變更中寫入 spec Clarifications（流程教訓，建議納入 review checklist，不寫成測試） | — | R-001 |
| 日誌設定不得抵銷 uvicorn CLI 旗標；要用真實行程驗證 | `test_uvicorn_cli_no_access_log_emits_no_uvicorn_access_records` | R-005 |
| 下游模組只能從 `hbof.calendar` 匯入；lint 清單要涵蓋所有內部子套件 | `test_non_calendar_packages_import_only_public_calendar_interface` | R-011 |
| CI 的 concurrency 群組不能讓排程掃描與推送互相取消 | workflow 靜態檢查 `test_ci_concurrency_separates_schedule_from_push`（或 actionlint 規則） | R-009 |

上述教訓是否加入專案的審查教訓文件，由負責人決定（專案目前沒有指定這份文件的位置）。

## 5. 執行紀錄

在 `backend/` 下執行。拋棄式腳本放在 `C:\Users\lucif\AppData\Local\Temp\claude\s\047151782185\scratchpad\coord\`；Python 以 `-I` 與 `PYTHONDONTWRITEBYTECODE=1` 執行，pytest 加 `-p no:cacheprovider`。

| 指令 | 結束代碼 | 結果摘要 |
|---|---|---|
| `git rev-parse HEAD`；`git status --short`；`git merge-base HEAD main`；`git ls-tree -r --name-only main \| grep -c backend/src`；`git tag` | 0 | `53a6f44…`；只有兩份 untracked 報告；`43455ad…`；`main` 上後端檔案 0 個；沒有 tag |
| `grep -c 2026-12-17` spec／plan／data-model／research／tasks | 0 | 0／0／4／11／98 |
| `python -I …\coord\probe_coord.py`（真實 DE440s service，TestClient） | 0 | R-001 第 1 點重現（NY 2023-12-31 等級 C：`is_after_lichun` 為 null，沒有對應的限制說明）；R-003 重現 3 條 307 並反射 `evil.example`；R-004 重現 2 個 `400 text/plain`；不允許的 Origin 為 403 JSON；R-007 重現淘汰後重新放行 |
| `python -I …\coord\probe_flag.py` | 0 | `NEAR_SHICHEN_BOUNDARY` 在 00:00／00:10／00:30／00:31／00:59／01:00／02:30／23:30、兩種 `late_zi_day` 下都有輸出，`affected_fields` 都不為空（確認 2026-12-17 等距規則屬細化，不是 spec 衝突） |
| `ruff check --no-cache --config backend/pyproject.toml --select TID251 downstream.py`（暫存資料夾內的合成匯入檔） | 1 | `Found 1 error`：只攔下 `hbof.calendar.domain`；`application.service`、`data.*` 沒被攔下（R-011） |
| `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/unit/calendar/test_flags.py tests/unit/calendar/test_rule_version.py tests/integration/test_http_security.py tests/unit/test_architecture_boundaries.py` | 0 | `232 passed in 7.20s` |
| `.venv/Scripts/ruff.exe check --no-cache .` | 0 | `All checks passed!` |
| 讀檔核對：constitution 原則 I／VII、開發流程 4–5、Governance；spec FR-008／FR-022／FR-023／FR-030；data-model:73、:148、:364、:389；research:289、:296、:303、:366-367；tasks:437、:637、:699-706、:798、:815-818、:1045-1053；verification-report:5、:29、§7；`main.py`、`logging.py`、`flags.py`、`local_lunar_table_regions.py`、`pyproject.toml`、`Dockerfile`、兩份 workflow | — | 兩份報告引用的位置與內容都確認存在、描述一致 |

沒有執行（沿用已知事實）：Docker build／run、Gitleaks、Trivy、CodeQL、GitHub Actions、全套 3103 項測試（T169 已執行，本輪只跑與裁決相關的子集）、QA-002 的 50 秒慢速連線實測（沿用 QA 的重現結果，本輪只以 CMD 做程式碼確認）。

## 6. 需要人工確認（負責人決策清單）

1. **R-001 處理方式（合併前必決）**：(A) 修改 spec：新增 Clarifications Session 2026-12-17，涵蓋 FR-008 定義、FR-022 中 `is_after_lichun` 的例外、FR-030「首次發布前不升版」例外；同時更新 plan 決議表，並在 research 補「該年立春」的裁決。(B) 修改實作：新增限制說明代碼，`ROK` 改為升規則版本（會改契約與 snapshot）。建議採 (A)。
2. **R-002 如何滿足 CI 合併關卡（合併前必決）**：是否授權建立 GitHub remote 並推送 `001-phase9-review` 以 PR 觸發 CI。CodeQL 只能在 GitHub 執行；本機另裝 Docker／Gitleaks／Trivy 只能補足一部分。在 CI 全綠前合併，需要依 Governance 在 plan Complexity Tracking 申請豁免；但 Secrets 檢查屬 NON-NEGOTIABLE 核心底線，不能豁免，所以建議不要在 CI 前合併。
3. **R-008 Trivy 對「上游尚無修補」漏洞的政策**：可選 `--ignore-unfixed` 加定期人工檢視、附到期日與核准人的 `.trivyignore`，或維持全擋。決定後寫入 plan「依賴漏洞修補政策」，建議在首次 CI 前決定。
4. **R-003 是否在合併前修復**（建議修復；若延後，要登記為追蹤任務）。
5. **R-006、R-007、R-013 是否列入正式上線關卡**：反向代理 `MUST` 設定標頭讀取逾時與連線上限、邊緣或全域限流、容器內實際查詢與 production 模式的 `HEALTHCHECK`。
6. **憲法 Sync Impact Report 的 PATCH**：頂部仍把 `TODO(MVP_SCOPE)`（2026-12-12 已結案）與 `TODO(CALENDAR_LIB)`（OD-01 已於 2026-12-14 核准結案）列為 Deferred。依修訂程序，需要負責人核准後才能更新；plan 已排定在 T172 一併提請核准。
7. **審查者多樣性**：T169、T170、T171 都由 claude-opus-5-5 執行。是否在 T172 前另請不同廠商的 agent（例如 Codex 或 Gemini）做一次 code 或 qa 複核，由負責人決定，不是本裁決的強制要求。
8. **Red 紀錄的可稽核性**：今後是否要求在 Red 確認後先提交測試，或保存 Red 執行輸出（非阻擋）。
9. **專案審查設定檔**：兩份報告都建議建立 `docs/review-profile.md`（負責人 2026-12-15 曾決定暫不建立），維持建議。
10. **R-002 的結論連動**：首次 CI 若有 Gitleaks 命中（P0），或有逾期的 HIGH／CRITICAL 依賴漏洞或映像建置失敗（P1），本裁決改判 REJECTED，必須修復後再審。
