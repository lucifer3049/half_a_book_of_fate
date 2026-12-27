# Implementation Plan: AI 白話解說與提問

**Branch**: `003-ai-explain` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

## Summary

後端重新排盤，把允許外送的結果轉成事實表，連同問題送給可替換的供應商。AI 的文字以代碼引用命盤事實，由系統填入正確名稱；後端檢查後才顯示。先以模擬供應商完成全部行為，再接 Claude。後台為第二階段。

## Technical Context

**Language/Version**: Python 3.14、TypeScript（沿用 002）

**Primary Dependencies**: FastAPI、Pydantic、Vue 3、Pinia；新增 `anthropic`、`psycopg`（OD-02、OD-03）

**Storage**: PostgreSQL，只存用量與設定；不存問題、回答或出生資料

**Testing**: pytest、Vitest、Playwright；模擬供應商

**Target Platform**: Linux 容器、現代瀏覽器

**Performance Goals**: 95% 的回答在 20 秒內（SC-007）；命盤端點效能不退步

**Constraints**: 先檢查再顯示；危機文字不外送；AI 停用不影響排盤

**Scale/Scope**: 每月約 2,000 題；單一後端程序

## Constitution Check

| 原則 | Pre | Post | 落實方式 |
|---|---|---|---|
| I 規格驅動 | ✅ | ✅ | 範圍依負責人 2026-12-25 的決定 |
| II 確定性與分離（不可豁免） | ✅ | ✅ | 後端重新排盤；命盤事實由系統填入，AI 自行寫出即不合格（R-04） |
| III 流派與版本 | ✅ | ✅ | 沿用命盤的設定；記錄提示詞與模型版本 |
| IV 證據與不確定 | ✅ | ✅ | 每則附依據；不可判定與候選明確傳入 |
| V 測試先行（不可豁免） | ✅ | ✅ | 危機、紅線、外送欄位與費用先寫測試 |
| VI 安全紅線（不可豁免） | ✅ | ✅ | 送出前危機攔截、顯示前程式檢查、重寫後再檢查；傳統說法固定標示、不依性別下斷語（R-04、R-06、R-07） |
| VII 隱私與資安（不可豁免） | ✅ | ✅ | 同意、允許清單、攔下使用者打的出生資料、無內容日誌、注入隔離、限流、純文字呈現（R-05、R-08、R-10） |
| VIII 模組化與簡單 | ✅ | ✅ | 供應商介面與安全檢查放共用層；解說模組只讀 002 的公開結果 |
| 技術棧與流程 | ✅ | ✅ | PostgreSQL 依既定技術棧；API 只回代碼，中文在前端顯示；新依賴已核准；CI 不呼叫真實 AI |

沒有申請偏離憲法。

## Project Structure

```text
backend/src/hbof/shared/llm/        # 介面、供應商資料、Claude 轉接器、模擬供應商
backend/src/hbof/shared/safety/     # 危機片語、紅線規則、文字正規化
backend/src/hbof/shared/database/   # 連線與 migration
backend/src/hbof/explain/           # api、application、domain（事實表、檢查、費用、提示詞）
backend/migrations/                 # 帶編號的 SQL
frontend/src/components/explain/    # 同意、對話、報告
frontend/src/stores/explain.ts
```

**Structure Decision**：`explain` 依賴 `bazi` 的應用服務；`bazi` 與 `calendar` 不得 import `explain`、`shared/llm` 或 `shared/database`，以架構測試固定。

## 交付次序

1. 安全檢查與事實表（純函式）。
2. 模擬供應商、費用紀錄與 API。
3. 提問頁面（US1～US3），再做報告（US4）。
4. Claude 轉接器與手動品質評估。
5. 感情、金錢與身體三個主題（FR-031～FR-033，2026-12-27 增列；做完才合併第一階段）。
6. 獨立審查與第一階段上線。
7. 第二階段：後台（US5），開始前補齊合約並另行審查。

## 需要負責人核准的事項

| ID | 事項 | 核准狀態 |
|---|---|---|
| OD-01 | 第一個供應商為 Anthropic，模型先用 `claude-opus-5-6`；核准後結案 `TODO(LLM_PROVIDER)`，憲法文字的更新另行提案 | ✅ 專案負責人核准（2026-12-25） |
| OD-02 | 新增後端依賴 `anthropic`（官方 SDK） | ✅ 專案負責人核准（2026-12-25） |
| OD-03 | 開始使用 PostgreSQL 存用量，新增驅動 `psycopg`（安裝方式為 `psycopg[binary]`，會多裝同一專案的 `psycopg-binary`，LGPL-3.0-only；2026-12-25 隨設計定案核准）；沒有資料庫時 AI 停用、排盤照常；本機開發可不裝資料庫（R-11） | ✅ 專案負責人核准（2026-12-25） |
| OD-04 | 後台只有一位管理者，密碼雜湊放環境變數，不做會員系統（第二階段） | ✅ 專案負責人核准（2026-12-25） |
| OD-05 | 全站每小時花費上限 US$10（約 200 題）。不限制個人題數；達到時所有人暫停到下一個整點 | ✅ 專案負責人核准（2026-12-25） |
| OD-06 | AI 文字顯示前，以同一供應商的 `claude-haiku-5-5` 複查紅線（FR-013a、research R-07a）；費用計入相同上限 | ✅ 專案負責人核准（2026-12-25） |
| OD-07 | 002 的執行期依賴測試加入 `anthropic`、`psycopg[binary]` | ✅ 專案負責人核准（2026-12-25） |

## 風險

| 風險 | 緩解 |
|---|---|
| 不限題數，額度可能被少數人用完 | 每月與每小時上限、短時間限流、供應商端支出上限 |
| 規則漏掉危機說法 | 兩層判斷；獨立測試集；上線後只能依使用者回報補充，因為不保存內容 |
| 紅線規則誤擋正常回答 | 每條規則都有不應擋的測試句；誤擋時顯示固定文案，不影響命盤 |
| 事實正確但解釋不恰當 | 提示詞附素材摘錄；上線前人工評估；畫面標明可能有錯 |
| 先檢查再顯示，等待較久 | 顯示進行中提示；量測後再調整模型與思考深度 |
| 供應商條款或價格改變 | 條款有版本，改變時重新同意；單價附查證日期 |

## Complexity Tracking

無。
