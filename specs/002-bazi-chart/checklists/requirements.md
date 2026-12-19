# Specification Quality Checklist: 八字命盤（BaZi Chart）

**Purpose**: Validate specification completeness and quality before proceeding to planning
**Created**: 2026-12-19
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

- 驗證第 1 輪（2026-12-19）：除 `[NEEDS CLARIFICATION]` 外全數通過；當時尚餘 FR-034、FR-043 兩項待裁決。
- 驗證第 2 輪（2026-12-19）：專案負責人裁決後全數通過，spec 已無 `[NEEDS CLARIFICATION]`。裁決記錄於 spec「Clarifications → Session 2026-12-19」：
  - FR-034：旺衰、格局、用神與喜忌、流年與事件偵測、合化與合局成立判定全部延後至另立 Feature，且須先修訂素材。
  - FR-043：002 不含前端頁面，前端另立 Feature。
  - 性別維持必填（缺 → `BAZI_GENDER_REQUIRED`，不合法 → `BAZI_GENDER_INVALID`，不產出部分命盤）；不採「選填、缺性別不排大運」方案。
  - 以年支或日支為基準的神煞不計入基準柱本身，屬八字規則版本（FR-018）。
  - 同輪依審查意見修正：US2 情境 1 改為 §18.1 示範命盤的完整神煞成立／不成立清單；US1、US5、FR-003 的曆法層設定一致列出五項（含農曆表基準＝東八區）。
- 「No implementation details」的判定說明：spec 提到「公開唯讀 HTTP 查詢端點」「CORS」「TLS」「契約測試」，沿用已核准的 001 FR-034–FR-036 與憲法原則 VII 的安全底線用語，屬服務邊界與安全要求，不指定語言、框架或資料結構；欄位代碼（如 `BAZI_GENDER_REQUIRED`、`male`／`female`）屬憲法要求的語言中立領域代碼。
- 「Written for non-technical stakeholders」的判定說明：八字術語無法避免，已逐項引用素材章節，讓專案負責人可對照素材核對。
- 已識別、待素材修訂的素材內部不一致（不阻擋 plan，已在 Assumptions 採字面讀法）：藏干權重 1.2 的適用範圍（§4.1 vs §7.2）、原局內「伏吟」（§18.1 vs §10.3）、土寄四季缺對照表（§6.7、§9）、天德／月德是否計入日干（§11.1 未明文，本 spec 依字面計入）。判定層相關缺口（§12 月令倍率、§18.2 得助、旺衰候選規則、§13 用神、§10.1 成化條件）隨 FR-034 延後，於該 Feature 前修訂素材。
