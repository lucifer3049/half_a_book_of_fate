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

- [x] No [NEEDS CLARIFICATION] markers remain（第 6 輪：0 項，見 Notes 第 6 輪）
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

- 驗證第 1 輪（2026-12-19）：除 `[NEEDS CLARIFICATION]` 外全數通過；當時尚餘判定層與前端兩項待裁決。（以下第 1–3 輪的 FR、SC 編號為當時版本，第 3、4 輪各重新編號一次；以現行 spec 為準。）
- 驗證第 2 輪（2026-12-19）：專案負責人裁決後全數通過，spec 已無 `[NEEDS CLARIFICATION]`。裁決記錄於 spec「Clarifications → Session 2026-12-19」：
  - FR-034：旺衰、格局、用神與喜忌、流年與事件偵測、合化與合局成立判定全部延後至另立 Feature，且須先修訂素材。
  - FR-043：002 不含前端頁面，前端另立 Feature。
  - 性別維持必填（缺 → `BAZI_GENDER_REQUIRED`，不合法 → `BAZI_GENDER_INVALID`，不產出部分命盤）；不採「選填、缺性別不排大運」方案。
  - 以年支或日支為基準的神煞不計入基準柱本身，屬八字規則版本（當時 FR-018；第 3 輪依素材改為「排除＋自坐旗標、可切換計入自坐」）。
  - 同輪依審查意見修正：US2 情境 1 改為 §18.1 示範命盤的完整神煞成立／不成立清單；US1、US5、FR-003 的曆法層設定一致列出五項（含農曆表基準＝東八區）。
- 「No implementation details」的判定說明：spec 提到「公開唯讀 HTTP 查詢端點」「CORS」「TLS」「契約測試」，沿用已核准的 001 FR-034–FR-036 與憲法原則 VII 的安全底線用語，屬服務邊界與安全要求，不指定語言、框架或資料結構；欄位代碼（如 `BAZI_GENDER_REQUIRED`、`male`／`female`）屬憲法要求的語言中立領域代碼。
- 「Written for non-technical stakeholders」的判定說明：八字術語無法避免，已逐項引用素材章節，讓專案負責人可對照素材核對。
- 驗證第 3 輪（2026-12-19，素材升 2.3.2、專案負責人第二輪重新裁決範圍）：全數通過，spec 無 `[NEEDS CLARIFICATION]`。變更記錄於 spec「Clarifications → Session 2026-12-19（第二輪）」：
  - 範圍改為「只做可直接算的」：命盤確定性層全做；加入月令格局名稱與雜氣格／從格／化氣候選（FR-021–FR-023）、流年干支與關係事件（FR-030–FR-032）；日主強弱、用神喜忌、格局成敗、合化改判、從格定論、合婚、流月流日、小運不做（FR-041），內部 strength v2 校準旗標以 `MAY` 收錄並嚴格限制（FR-042）。
  - 推翻第 1 輪：002 交付完整八字命盤頁面（US4，FR-051–FR-064，SC-015–SC-020），以 `preview/` 為 UI 參考、spec 優先；不呈現日主強弱、用神、喜忌與解讀。
  - 全文依素材 2.3.2 改寫：巳藏干丙庚戊與藏干順序設定、統一權重 w（含專氣 1.2）與不加權次數分欄、五行分佈 w×10 與月令倍率 1.5、水土同宮、拱合與半合分列、原局伏吟／支伏吟、羊刃祿前一位三口徑、神煞自坐旗標、三合系年日並取與「年日同見」、天德月德含日干與日上見、大運生成 10 步顯示 8 步、分鐘法與時辰法、曆法月加法與月底夾日、實歲＋虛歲。
  - User Stories 由 5 個增為 7 個；FR-001–FR-064；SC-001–SC-020，編號連續。
- 「No implementation details」的判定說明（第 3 輪補充）：頁面需求只寫行為、無障礙（WCAG 2.2 AA）與隱私結果，不指定框架、樣式做法或測試工具；這些依憲法技術棧於第一份前端 plan 決定。「local storage、IndexedDB、cookie」是用來界定隱私驗收範圍的瀏覽器儲存類別，不是實作選擇。
- 第 1、2 輪列出的素材待釐清事項已由素材 2.3.x 定案並從待辦移除：藏干權重 1.2 適用範圍、原局伏吟、土的長生（改為火土同宮／水土同宮兩表）、天德與月德是否計入日干。
- 仍待素材修訂（不阻擋 plan，spec 已採最窄讀法並記錄於 Assumptions）：
  - 陰干日主遇月支本氣劫財（乙寅、丁巳、辛申、癸亥）沒有格名；祿刃與本氣十神的優先順序未明訂（§14.1）。
  - 雜氣格候選分的人元司令期與有情無情修正沒有可計算定義（§14.2）。
  - §11.1 天德「不取天德」可切換，但 §6.7 設定表未列。
  - §11.4 擴充集表重列多項核心集神煞，核心集與擴充集的歸屬不夠清楚。
  - §15.4「天剋地沖」未限剋的方向；流年與換運年的所屬大運未定義。
  - §15.4 流日「納入範圍」與「002 不做」寫法不一致。
- 驗證第 4 輪（2026-12-19，專案負責人第三輪裁決，記錄於 spec「Clarifications → Session 2026-12-19（第三輪）」）：除 1 項 `[NEEDS CLARIFICATION]` 外全數通過。
  - **唯一待釐清事項**：FR-027 從格與化氣候選的判定閘門。專案負責人決定先在素材補充「日主扶助分」計法、「所從五行分 ≥3.0」的單位與意義等定義，再依素材閘門判定；結構閘門文字保留為草案，US6 情境 4–6 標為草案，SC-013 的相關案例待素材補充後定案。雜氣格候選（FR-026）不受影響。
  - 流年範圍採第二輪提案（FR-034、FR-062），僅記錄裁決。
  - 神煞擴充集納入 002：新增 FR-020–FR-023（擴充集總則與重列項目只算一次、學堂與詞館三套查法、陰陽差錯／十惡大敗／流霞／血刃／喪門／弔客／披麻、童子煞獨立開關）；FR-040 設定改為 11 項可切換（加神煞集合、學堂查法、童子煞），血刃查法固定通行版；US2 情境 9–11 為 §18.1 擴充集預期清單；US4 情境 11、FR-065、SC-021 規範擴充項目的中性呈現；SC-002 加擴充集每項正反例。
  - 內部 strength v2 旗標改為不實作（FR-046 `MUST NOT`）。
  - FR 重新編號為 FR-001–FR-069（新增 FR-020–FR-023、FR-065，其後順移）；SC-001–SC-021；User Stories 仍為 7 個。
- 第 4 輪新增的素材待補事項（不阻擋 plan，spec 已採最窄讀法並記錄於 Assumptions「擴充神煞的查法細節」）：
  - 整柱本學堂與詞館未寫明以哪一干為鍵（spec 採日干）。
  - 子平本學堂表（戊寅、己酉）是否隨土的長生設定改變未寫明（spec 採固定）。
  - 童子煞年納音依據查哪些柱未寫明（spec 採日支、時支）。
- 驗證第 5 輪（2026-12-19，專案負責人第四輪裁決，記錄於 spec「Clarifications → Session 2026-12-19（第四輪）」）：
  - 自坐旗標一體適用核心集與擴充集：凡排除基準柱的神煞，目標只落在基準柱時不計命中、輸出自坐旗標，可切換計入自坐（FR-019、FR-020、FR-021、FR-022；US2 情境 12；SC-002）。
  - **待釐清事項恰為 3 項**：
    1. FR-027：從格與化氣候選的判定閘門，待專案負責人補充素材「日主扶助分」「所從五行分」等定義。
    2. FR-021：學堂與詞館的口徑配對，待專案負責人查證（現行讀法標為草案）。
    3. FR-022：血刃《星學大成》年支版對照表，待專案負責人補表後改為可切換設定（補表前只實作通行版）。
  - 編號不變：FR-001–FR-069、SC-001–SC-021、User Stories 7 個。
- 驗證第 6 輪（2026-12-19，專案負責人第五輪裁決，記錄於 spec「Clarifications → Session 2026-12-19（第五輪）」；素材升為 `2.3.3`）：全數通過，spec 無 `[NEEDS CLARIFICATION]`。
  - 第 5 輪的 3 項待釐清全數定案：
    1. FR-027：從格與化氣判定依素材 2.3.3 §14.3、§10.1 閘門（E、F、所從五行與並列、占比、硬閘門 (a)–(d)、質量分與陰干從勢例外；化氣第 (5) 條改為同我藏干 w（年日時）≤1.5、無祿刃根、化神 E ≥3.0），含主審兩項修正（≤1.5；本氣／祿刃根閘門只看年日時三支）。判定標籤限真從候選／假從候選／不入從、真化候選／假化／合而不化；F、E 只作閘門證據值，FR-046 同步寫明不是旺衰分數。US6 情境 1、6–11 以素材 §19.1 六例與 §18.1 示範命盤為閘門覆蓋夾具；SC-013 改寫。
    2. FR-021：學堂與詞館配對定案（子平本→整柱本詞館、整柱本→整柱本、納音本→納音本），補整柱本詞館癸見壬戌原樣。
    3. FR-022：血刃年支版（《星學大成》卷三）改為可切換設定，年柱不計、巳年亥年自坐；US2 情境 13、14。
  - 同輪一併處理第 3 輪列出的素材待補事項：月劫格名與格局判定順序、兩項例外、透干取格（FR-025、FR-026，US6 情境 2–5；「素材未定義格名」只剩雜氣格比肩、劫財候選與比肩暫定候選）；雜氣候選分定義已補但 002 不計算（FR-026）；天德「不取天德」改為可切換設定（FR-019、FR-040，US7 情境 11）；§11.4 重列項目已在素材加註（FR-020）；天剋地沖兩向分欄（FR-035，US3 情境 8、11、12）；換運年以交運日拆兩段（FR-034、FR-035，US3 情境 13、US4 情境 3）；流日寫法不一致已由素材改寫；童限列欄位（FR-032，US3 情境 5）。
  - FR-040 可切換設定由 11 項增為 13 項（加血刃查法、天德四仲月取法）；固定單一值設定剩小運、伏吟範圍。
  - 編號不變：FR-001–FR-069（69 項）、SC-001–SC-021（21 項）、User Stories 7 個；US2 情境增為 14 個、US3 增為 13 個、US6 增為 11 個、US7 增為 11 個。
  - **改寫時發現、待專案負責人確認（不是 `[NEEDS CLARIFICATION]`，spec 已採字面讀法）**：伍廷芳例月干丁為偏印透干、火根 w 合計 1.0，依字面閘門 (d) 判假從候選，與素材 §19.1 原表「真從（陰干從勢例外）」不一致；若讓陰干例外豁免 (d)，許世英（同屬陰干從勢）會被放行而與原表衝突。素材 §19.1 已加校對註。
  - 本輪採用的素材未明文讀法記錄於 spec Assumptions「格局名稱的判定順序」「雜氣格候選」「從格與化氣判定閘門」。
