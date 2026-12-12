# Specification Quality Checklist: 共用曆法基礎層（Shared Calendar Foundation）

**Purpose**: Validate specification completeness and quality before proceeding to planning
**Created**: 2026-12-13
**Feature**: [spec.md](../spec.md)

## Content Quality

- [x] No implementation details (languages, frameworks, APIs)
- [x] Focused on user value and business needs
- [x] Written for non-technical stakeholders
- [x] All mandatory sections completed

## Requirement Completeness

- [x] No [NEEDS CLARIFICATION] markers remain
- [x] Requirements are testable and unambiguous
- [x] Success criteria are measurable
- [x] Success criteria are technology-agnostic (no implementation details)
- [x] All acceptance scenarios are defined
- [x] Edge cases are identified
- [x] Scope is clearly bounded
- [x] Dependencies and assumptions identified

## Feature Readiness

- [x] All functional requirements have clear acceptance criteria
- [x] User scenarios cover primary flows
- [x] Feature meets measurable outcomes defined in Success Criteria
- [x] No implementation details leak into specification

## Notes

- 第二版（2026-12-13）已納入 `專案素材/li-fa-he-xin.md`：干支曆四組干支移入曆法層；時辰與日界改依當地標準時刻；修正台灣歷史時制年份；新增資料品質分級 A–D、邊界敏感旗標，以及 §8、§11 驗證案例。
- 3 個 [NEEDS CLARIFICATION] 已由專案負責人於 2026-12-13 依建議選項裁決，記錄在 spec 的 Clarifications 段：(1) 只實作東八區農曆表；(2) 真太陽時跨午夜時，日期跟著校正後時刻走，再套用晚子時設定；(3) 開放公開唯讀 HTTP 端點、不做前端（FR-034–FR-036、SC-010）。
- 進 `plan` 前補充釐清（2026-12-13，經專案負責人同意採建議方案）：(1) 節氣交接與時辰交界均採左閉右開（節氣四捨五入至最近分鐘，`>=` 算交接後）；(2) 農曆換算依判定用當地日期套用晚子時規則查東八區表，晚子時進一日同步進位有效農曆日期與農曆年界，並保留原當地日期與原農曆日期；(3) 晚子時時干依據改為三值（`跟隨日柱日干`／`次日日干`／`原日干`）；(4) 修正 FR-023 節氣敏感比較改用原絕對時刻、補齊等級 B/C/D 與真太陽時／晚子時限制說明、補齊 `CAL_RATE_LIMITED`、預設農曆表基準與 1899/2101 緩衝年規則。全部 16/16 檢核項目通過。
- 「無實作細節」的判定說明：spec 引用的 IANA 時區、UTC、錯誤碼識別名稱屬領域標準與契約層級識別碼（憲法「契約、資料與跨模組工程標準」要求語言中立代碼），未指定框架、語言或函式庫。`TODO(CALENDAR_LIB)` 留待 `plan` 決定。
- 本 Feature 是後端基礎層，「使用者」是下游排盤模組與審查者；User Stories 以此角度撰寫。
