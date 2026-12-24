# Contract：解說 API（`/api/v1/explain/`）

錯誤格式沿用 001 `problem+json`。所有回應帶 `Cache-Control: no-store`。

## `GET /api/v1/explain/status`

回應：`enabled`、`unavailable_code`（`null`、`EXPLAIN_DISABLED`、`EXPLAIN_BUDGET_REACHED`）、`provider{code, display_name, retention_code, training_code}`、`terms_version`。不含模型、花費、上限或金鑰狀態。

## `POST /api/v1/explain/bazi/answers`

請求：

| 欄位 | 規則 |
|---|---|
| `chart_request` | 與 `POST /api/v1/bazi/chart` 的請求相同；後端重新排盤 |
| `question` | 去頭尾空白後 1～200 字；不得含控制字元 |
| `history` | 0～6 則 `{role, text}`；每則最多 2,000 字 |
| `terms_version` | 必須等於目前版本 |

回應：data-model `Answer`。`sections[].key` 固定為 `body`。

## `POST /api/v1/explain/bazi/reports`

請求只有 `chart_request`、`terms_version`。`sections[].key` 依序為 `summary`、`personality`、`work`、`relationships`、`current_luck`。某段不合格時只有該段換成安全文案。

## 處理次序

驗證與大小限制 → 限流 → 條款版本 → 危機檢查 → 啟用狀態 → 重新排盤 → 事實表 → 預扣費用 → 呼叫供應商 → 結算 → 輸出檢查（必要時重寫一次，另行預扣）→ 回應。

危機檢查排在啟用狀態之前：即使 AI 停用或額度用完，危機文字仍得到求助資訊。命中時回 200、`kind=crisis`，不排盤、不呼叫供應商。

## 錯誤碼

| 代碼 | HTTP | 說明 |
|---|---|---|
| `EXPLAIN_INVALID_QUESTION` | 422 | 空白、過長或含控制字元 |
| `EXPLAIN_CONSENT_REQUIRED` | 409 | 沒有同意或條款已更新 |
| `EXPLAIN_DISABLED` | 503 | 停用、沒有金鑰或資料庫 |
| `EXPLAIN_BUDGET_REACHED` | 503 | 本月上限已滿 |
| `EXPLAIN_RATE_LIMITED` | 429 | 附 `Retry-After` |
| `EXPLAIN_PROVIDER_UNAVAILABLE` | 503 | 逾時、錯誤或供應商拒答 |
| 既有 `CAL_*`、`BAZI_*` | 不變 | 重新排盤的輸入錯誤 |

錯誤訊息 `MUST NOT` 含問題、回答、出生資料或供應商的原始訊息。

## 第二階段：`/api/v1/admin/`

`POST session`、`DELETE session`、`GET ai`（設定、可選清單、本月花費與問題數）、`PATCH ai`。未登入一律 401，不分辨資源是否存在。細節在第二階段開始前補齊並另行審查。
