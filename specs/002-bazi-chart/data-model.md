# Data Model：八字命盤（002-bazi-chart）

**Feature**: `002-bazi-chart` | **Date**: 2026-12-19 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md) | **Spec**: [spec.md](./spec.md)

本文件定義八字層的核心領域模型（純資料、語言中立）與頁面的前端狀態。本功能無狀態、不持久化（FR-051），沒有資料庫 schema 或 migration。領域模型以 Python `@dataclass(frozen=True, slots=True)` 與 `enum.StrEnum` 實作，放在 `backend/src/hbof/bazi/domain/`；HTTP 層的 Pydantic schema（`bazi/api/schemas.py`）與 [contracts/openapi.json](./contracts/openapi.json) 一一對應。曆法層的模型（`GanZhi`、`CalendarResult`、`BoundaryFlag`、`LimitationCode` 等）沿用 001 [data-model.md](../001-calendar-foundation/data-model.md)，本文不重複定義。

依據素材：`專案素材/ba-zi-kai-fa-zi-liao-gui-ge-shu.md` `version: 2.11.0`（§17.1 欄位、§17.2 代碼對照；第十六輪採納 §6.9，第十八輪採納 `2.6.0` 的修訂，第十九輪採納 §6.8 柱空亡、§11.4 十項神煞與 §6.7 預設，第二十輪採納 §7.2 的藏而不透條件，`2.8.0` 只改解讀限制，由 Feature 003 採用，第二十二輪採納 `2.9.0` 的 §6.7 血刃預設，`2.10.0` 是兩者合併，`2.10.1` 只改 §16.10 的顯示方式，由 Feature 003 採用，第二十四輪採納 `2.11.0` 的 §11.4 天官貴人改表與災煞，其餘與 2.4.6 相同）。

## 0. 通用約定

| 項目 | 約定 |
|---|---|
| 天干 | 整數 0–9（甲=0 … 癸=9），沿用 001 `GanZhi` |
| 地支 | 整數 0–11（子=0 … 亥=11） |
| 甲子序號 | 整數 0–59（甲子=0）；`stem = i % 10`、`branch = i % 12` |
| 五行 | 整數 0–4：木=0、火=1、土=2、金=3、水=4（生：`(e+1)%5`；剋：`(e+2)%5`）。干五行 `stem // 2`；支五行依固定表 |
| 陰陽 | `yang` \| `yin`；天干 `stem % 2 == 0` 為陽；地支 `branch % 2 == 0` 為陽 |
| 柱位 | `year` \| `month` \| `day` \| `hour`（§1.5） |
| 代碼 | 領域值（十神、長生、納音、神煞、格局、設定值）採小寫 snake_case，與素材 §17.2 一致（如 `bijian`、`qisha`）；類型、旗標、原因與錯誤碼採大寫 `UPPER_SNAKE`（與 001 `BoundaryFlagCode` 一致）。中文只在展示層轉換（FR-007、FR-047） |
| 絕對時刻 | RFC 3339 UTC 字串（同 001） |
| 當地時刻 | 以 001 原鐘面讀數為交運錨點，完成曆法加法後捨去分鐘。交運與流年分段沿用 001 `LocalDateTime`，無時區的 `YYYY-MM-DDTHH:MM:SS`，分、秒固定為 00（research R-07、R-08）。 |
| 出生當地日期、出生西元年 | 取 001 `MomentInstant.clock_local` 的鐘面日期與其西元年（含夏令時間讀數，與交運錨點同一參考系；不採 `judgment_date`、`local_standard` 或真太陽時）。等級 B、C、D 窗口內每筆鐘面讀數都落在輸入的民用日期（等級 D 為換算後的公曆日期），所以恆唯一。用於童限 `start_date`（§2.21）與一切「虛歲＝西元年−出生西元年＋1」（§2.21、§2.23）（research R-22；2026-12-20 裁決 H-5）。 |
| 區間值 | 每筆真實分鐘先獨立計算，依輸出精度逐欄取最小值與最大值。固定回傳 `{earliest, latest, is_unique}`，兩界相等當且僅當 `is_unique = true`，此時只顯示單一值。上下界不保證中間每個值都成立（FR-039）。 |

### 0.1 精確數值（research R-03）

- 領域層**只用整數**計算與比較：
  - 權重類（藏干 w、十神加權值、F、E、印比透根、化神通根、同我藏干 w）以「十分之一」為單位：專氣 12、本氣 10、中氣 5、餘氣 3；天干透出計 10。
  - 五行分佈分數以「二十分之一」為單位：天干 200、藏干 w×20（專氣 240、本氣 200、中氣 100、餘氣 60），月支藏干再 ×3/2（360、300、150、90），皆為整數。
  - 占比以分子分母整數交叉相乘比較（≥30%、≥1.5 倍、全盤最大），不轉浮點。
- 所有門檻以整數比較、不加容差：F ≤ 5 或 ≤ 10、E ≥ 30、E 差 ≥ 5、同我 w ≤ 15、印比透根 ≥ 5、化神根 ≥ 15、化神 E ≥ 30。
- 序列化：權重與分數輸出為 JSON number 的精確十進位值（內部值 ÷10 或 ÷20，如 `2.3`、`52.5`）；占比輸出捨入到小數一位的百分比（由精確有理數 half-up 捨入），另附 `numerator`、`denominator` 整數供追溯。
- 序列化結果 `MUST` 逐位元組確定（FR-043）。

### 0.2 不可判定與部分命盤（research R-06）

- 任何依賴不可判定欄位的欄位值為 `null`，並在所屬命盤的 `undetermined_fields` 列一筆 `UndeterminedField`（§2.25）：`path` 為 JSON Pointer（相對於該 `BaziChart`，如 `/pillars/hour`、`/geju/cong_evaluations/0/gates/c`）、`reason` 為 §1.15 原因代碼、`upstream_code` 為 001 `LimitationCode`（如有）。`MUST NOT` 以空字串、0 或猜測值代替（FR-037、FR-038）。
- `undetermined_fields` 另列四類值不是 `null` 的項目（前三類為 2026-12-22 裁決）：
  1. 狀態為 `undeterminable` 的閘門、印比合化條件與配對等級，以及不可判定的陰干從勢旗標（如 `/geju/cong_evaluations/0/gates/c`）。
  2. 流年「歸屬未定」段：`/liunian/{i}/segments/{j}`。
  3. 因缺柱而可能不完整的清單：`/geju/huaqi_evaluations`（缺少的年干或時干可能另有化氣判定），以及非 `null` 的 `/void/day_xun/hit_positions`、`/void/year_xun/hit_positions`。其他整盤結構不另列：通根、十神計數、五行分佈、關係與神煞自帶 `basis_positions`；月令格局、雜氣候選、伏吟與歲運事件只由頂層 `partial_basis` 標示，補上缺柱後仍可能改變。
  4. 有兩種可能的 `/sun_signs`、`/month_commander`：值是兩個候選，不是 `null`（第十八輪，§2.33、§2.34）。
- 整盤結構類欄位（通根、十神計數、五行分佈、關係、伏吟、神煞、空亡落點）在部分命盤下只以可判定的柱計算，並帶 `basis_positions`（實際納入的柱位）；命盤頂層 `partial_basis` 標 `WITHOUT_HOUR_PILLAR`（FR-037）；日柱、年柱缺失的代碼見 §1.16。
- 依賴日主的欄位在日柱不可判定時整組為 `null`（FR-038）；不依賴日主者（如納音、地支關係）照常回傳。大運與流年只有十神依賴日主：`DayunStep.stem_ten_god`、`LiunianEntry.stem_ten_god` 與其藏干 `ten_god` 為 null，大運方向、干支、起運交運與流年干支、分段、事件只要其依賴欄位可判定就照常回傳（US5 #3）。
- 年柱不可判定（`YEAR_PILLAR_UNDETERMINED`）時，`VoidResult.year_xun` 與各柱 `in_void.year_xun` 為 null，並列入 `undetermined_fields`。
- `undetermined_fields` 與 `boundary_flag_extensions`（§2.26）正交：前者說明「不可判定的項目及原因」，後者說明「此旗標的上游欄位 → 依賴的八字欄位」。兩者不互相推導，同一 pointer 可同時出現在兩處；`MUST NOT` 由限制說明產生旗標延伸，也 `MUST NOT` 由旗標延伸產生不可判定欄位。旗標延伸在部分命盤下依 §2.26.6 的可解析規則去除祖先為 null 的 pointer。

### 0.3 閘門與條件的四態

從格閘門 (a)–(g)、化氣閘門 (1)–(7) 與印比合化驗證各條，狀態一律為 `GateState`：`pass`（通過）、`fail`（未通過）、`not_checked`（未檢驗：素材未定量或依規則不檢查）、`undeterminable`（依賴不可判定欄位）。`not_checked` 不影響標籤或等級，但 `MUST` 列出（FR-027）。

### 0.4 確定性與禁止欄位

- 同一輸入、設定、`bazi_rule_version` 與 `calendar_rule_version` ⇒ 序列化結果逐位元組相同；不含計算時間、request id 或任何隨伺服器時鐘變動的值（FR-043）。流年範圍只由命盤內容決定。
- 命盤結構中 `MUST NOT` 出現：旺衰分數或等級、用神、喜神、忌神、喜忌方向、格局成敗、清濁、完整度、吉凶或凶煞／吉煞分類、事件斷言、準確率、任何自然語言解讀字串（FR-045–FR-048、SC-010、SC-021）。錯誤訊息以外沒有自然語言（FR-047）。

## 1. 代碼表

### 1.1 十神 `TenGod`（素材 §7.1、§17.2；FR-008）

| code | 中文 | 關係 | 陰陽 |
|---|---|---|---|
| `bijian` | 比肩 | 同我 | 同 |
| `jiecai` | 劫財 | 同我 | 異 |
| `shishen` | 食神 | 我生 | 同 |
| `shangguan` | 傷官 | 我生 | 異 |
| `piancai` | 偏財 | 我剋 | 同 |
| `zhengcai` | 正財 | 我剋 | 異 |
| `qisha` | 七殺 | 剋我 | 同 |
| `zhengguan` | 正官 | 剋我 | 異 |
| `pianyin` | 偏印 | 生我 | 同 |
| `zhengyin` | 正印 | 生我 | 異 |

日柱天干標 `day_master`（素材 §17.2），不是十神。十神類別 `TenGodGroup`：`same`（比劫）、`output`（食傷）、`wealth`（財）、`officer`（官殺）、`resource`（印）。

### 1.2 氣位 `QiPosition`（素材 §4.1；FR-009）

| code | 中文 | w（內部十分之一） | 說明 |
|---|---|---:|---|
| `zhuanqi` | 專氣（本氣） | 12 | 只藏一干的子癸、卯乙、酉辛；屬本氣，強根 |
| `benqi` | 本氣 | 10 | 強根 |
| `zhongqi` | 中氣 | 5 | 弱根 |
| `yuqi` | 餘氣 | 3 | 弱根 |

藏干表（軟體版，預設）：子〔癸〕、丑〔己 癸 辛〕、寅〔甲 丙 戊〕、卯〔乙〕、辰〔戊 乙 癸〕、巳〔丙 庚 戊〕、午〔丁 己〕、未〔己 丁 乙〕、申〔庚 壬 戊〕、酉〔辛〕、戌〔戊 辛 丁〕、亥〔壬 甲〕。書本版只改巳為〔丙 戊 庚〕（戊中氣 0.5、庚餘氣 0.3）。午、亥兩干依素材 §4.1 為本氣＋中氣。以上表為規則常數，任何變更升 `bazi_rule_version`（FR-042）。

### 1.3 十二長生 `GrowthStage`（素材 §9、§17.2 `growth_stage`；FR-010）

`changsheng` 長生、`muyu` 沐浴、`guandai` 冠帶、`linguan` 臨官、`diwang` 帝旺、`shuai` 衰、`bing` 病、`si` 死、`mu` 墓、`jue` 絕、`tai` 胎、`yang` 養。陽干順行、陰干逆行；土依設定 `earth_growth`（§1.21）：`fire_earth`（戊隨丙、己隨丁，預設）或 `water_earth`（戊長生申、己長生卯）。

### 1.4 納音 `NayinCode`（素材 §5.2；FR-011）

60 甲子兩兩一組，共 30 個代碼；`element` 為納音五行（§0）。

| code | 中文 | 甲子序號 | 五行 | code | 中文 | 甲子序號 | 五行 |
|---|---|---|---|---|---|---|---|
| `hai_zhong_jin` | 海中金 | 0–1 | 3 | `sha_zhong_jin` | 沙中金 | 30–31 | 3 |
| `lu_zhong_huo` | 爐中火 | 2–3 | 1 | `shan_xia_huo` | 山下火 | 32–33 | 1 |
| `da_lin_mu` | 大林木 | 4–5 | 0 | `ping_di_mu` | 平地木 | 34–35 | 0 |
| `lu_pang_tu` | 路旁土 | 6–7 | 2 | `bi_shang_tu` | 壁上土 | 36–37 | 2 |
| `jian_feng_jin` | 劍鋒金 | 8–9 | 3 | `jin_bo_jin` | 金箔金 | 38–39 | 3 |
| `shan_tou_huo` | 山頭火 | 10–11 | 1 | `fu_deng_huo` | 覆燈火 | 40–41 | 1 |
| `jian_xia_shui` | 澗下水 | 12–13 | 4 | `tian_he_shui` | 天河水 | 42–43 | 4 |
| `cheng_tou_tu` | 城頭土 | 14–15 | 2 | `da_yi_tu` | 大驛土 | 44–45 | 2 |
| `bai_la_jin` | 白蠟金 | 16–17 | 3 | `chai_chuan_jin` | 釵釧金 | 46–47 | 3 |
| `yang_liu_mu` | 楊柳木 | 18–19 | 0 | `sang_zhe_mu` | 桑柘木 | 48–49 | 0 |
| `quan_zhong_shui` | 泉中水 | 20–21 | 4 | `da_xi_shui` | 大溪水 | 50–51 | 4 |
| `wu_shang_tu` | 屋上土 | 22–23 | 2 | `sha_zhong_tu` | 沙中土 | 52–53 | 2 |
| `pi_li_huo` | 霹靂火 | 24–25 | 1 | `tian_shang_huo` | 天上火 | 54–55 | 1 |
| `song_bai_mu` | 松柏木 | 26–27 | 0 | `shi_liu_mu` | 石榴木 | 56–57 | 0 |
| `chang_liu_shui` | 長流水 | 28–29 | 4 | `da_hai_shui` | 大海水 | 58–59 | 4 |

### 1.5 柱位 `PillarPosition`

`year`、`month`、`day`、`hour`；固定次序 year < month < day < hour（輸出排序用）。「相鄰柱」指 year–month、month–day、day–hour（FR-016）。

### 1.6 干支關係類型 `RelationType`（素材 §10.1–§10.3；FR-016、FR-018）

| code | 中文 | 成員 | 化五行候選 | 備註 |
|---|---|---|---|---|
| `STEM_COMBINATION` | 天干五合 | 2 干 | 有（甲己土、乙庚金、丙辛水、丁壬木、戊癸火） | 成化狀態固定未判定 |
| `STEM_CLASH` | 天干相沖 | 2 干 | — | 甲庚、乙辛、丙壬、丁癸 |
| `BRANCH_SIX_COMBINATION` | 地支六合 | 2 支 | 有（午未依設定 `wu_wei_combination`） | 成化狀態固定未判定 |
| `BRANCH_THREE_HARMONY` | 三合局 | 3 支 | 局五行 | 三支俱全；抑制子集半合、拱合 |
| `BRANCH_THREE_MEETING` | 三會局 | 3 支 | 局五行 | 三支俱全 |
| `BRANCH_SHENG_HALF_HARMONY` | 生半合 | 2 支 | 局五行 | 申子、亥卯、寅午、巳酉 |
| `BRANCH_MU_HALF_HARMONY` | 墓半合 | 2 支 | 局五行 | 子辰、卯未、午戌、酉丑 |
| `BRANCH_ARCH_HARMONY` | 拱合 | 2 支＋虛支 | 局五行 | 申辰拱子、亥未拱卯、寅戌拱午、巳丑拱酉；`virtual_branch` 必填 |
| `BRANCH_CLASH` | 六沖 | 2 支 | — | |
| `BRANCH_HARM` | 六害 | 2 支 | — | |
| `BRANCH_PUNISHMENT_PAIR` | 三刑（兩兩） | 2 支 | — | 寅巳申、丑戌未兩兩成立 |
| `BRANCH_PUNISHMENT_FULL` | 三刑（整組） | 3 支 | — | 三支俱全時另記 |
| `BRANCH_ZI_MAO_PUNISHMENT` | 子卯刑 | 2 支 | — | |
| `BRANCH_SELF_PUNISHMENT` | 自刑 | 2 支（同支） | — | 只限辰、午、酉、亥 |
| `BRANCH_DESTRUCTION` | 六破 | 2 支 | — | |

成化狀態 `TransformationStatus`：只有一個值 `NOT_DETERMINED_IN_THIS_RULE_VERSION`（合類關係必填）；非合類為 `null`（FR-018）。

### 1.7 伏吟類型 `FuyinType`（素材 §10.3；FR-017）

`NATAL_FUYIN`（原局伏吟：兩柱干支完全相同）、`BRANCH_FUYIN`（支伏吟：只地支相同、天干不同，次級標記）。行運伏吟、歲運並臨、反吟屬事件（§1.15），不在此表。

### 1.8 神煞 `ShenshaCode`（素材 §11.1、§11.4；FR-019–FR-023）

| code | 中文 | 集合 | 查法基準 `ShenshaBasis` | 查找範圍 | 可能自坐 |
|---|---|---|---|---|---|
| `tianyi_guiren` | 天乙貴人 | core | `day_stem` | 四柱地支（含日支） | — |
| `wenchang_guiren` | 文昌貴人 | core | `day_stem` | 同上 | — |
| `lushen` | 祿神 | core | `day_stem` | 同上 | — |
| `yangren` | 羊刃 | core | `day_stem` | 同上；目標依 `yangren_method` | — |
| `jinyu` | 金輿 | core | `day_stem` | 同上 | — |
| `guoyin_guiren` | 國印貴人 | core | `day_stem` | 同上 | — |
| `yima` | 驛馬 | core | `year_branch`／`day_branch`（三合系） | 其餘三柱地支 | 有（理論上） |
| `taohua` | 桃花（咸池） | core | 同上 | 同上 | 有（理論上） |
| `huagai` | 華蓋 | core | 同上 | 同上 | 有 |
| `jiangxing` | 將星 | core | 同上 | 同上 | 有 |
| `jiesha` | 劫煞 | core | 同上 | 同上 | 有（理論上） |
| `wangshen` | 亡神 | core | 同上 | 同上 | 有（理論上） |
| `hongluan` | 紅鸞 | core | `year_branch` | 其餘三柱地支 | 有（理論上） |
| `tianxi` | 天喜 | core | `year_branch` | 同上 | 同上 |
| `guchen` | 孤辰 | core | `year_branch` | 同上 | 同上 |
| `guasu` | 寡宿 | core | `year_branch` | 同上 | 同上 |
| `tiande_guiren` | 天德貴人 | core | `month_branch` | 目標為干查四柱天干（含月干、日干）；為支查四柱地支 | — |
| `yuede_guiren` | 月德貴人 | core | `month_branch` | 四柱天干（含日干） | — |
| `tianyi_doctor` | 天醫 | core | `month_branch` | 月支以外三柱地支 | 有（理論上） |
| `kuigang` | 魁罡 | core | `day_pillar` | 只看日柱 | — |
| `xuetang` | 學堂 | extended | `day_stem`（子平本、整柱本）／`year_nayin`（納音本） | 子平本查四柱地支；整柱本查四柱；納音本查年柱以外三柱 | 納音本有 |
| `ciguan` | 詞館 | extended | `day_stem`（整柱本）／`year_nayin`（納音本） | 整柱本查四柱；納音本查年柱以外三柱 | 納音本有 |
| `yinyang_chacuo` | 陰陽差錯 | extended | `day_pillar` | 只看日柱 | — |
| `shie_dabai` | 十惡大敗 | extended | `day_pillar` | 只看日柱 | — |
| `liuxia` | 流霞 | extended | `day_stem` | 四柱地支（含日支） | — |
| `xueren` | 血刃 | extended | `year_branch`（年支版，預設）／`month_branch`（通行版） | 基準柱以外三柱地支 | 有（亥月；巳年、亥年） |
| `sangmen` | 喪門 | extended | `year_branch` | 年柱以外三柱地支 | 依表不可能 |
| `diaoke` | 弔客 | extended | `year_branch` | 同上 | 依表不可能 |
| `pima` | 披麻 | extended | `year_branch` | 同上 | 依表不可能 |
| `tongzi_sha` | 童子煞 | extended | `month_season`＋`year_nayin`（兩依據） | 日支、時支 | — |
| `fuxing_guiren` | 福星貴人 | extended | `year_stem`＋`day_stem` | 四柱地支（含年支、日支） | — |
| `dexiu_guiren` | 德秀貴人 | extended | `month_branch` | 四柱天干（含月干、日干） | — |
| `feiren` | 飛刃 | extended | `day_stem` | 四柱地支；目標為 `yangren_method` 所得羊刃支的六沖支 | — |
| `taiji_guiren` | 太極貴人 | extended | `year_stem`＋`day_stem` | 四柱地支（含年支、日支） | — |
| `liujia_kongwang` | 六甲空亡 | extended | `day_pillar` | 取自 `VoidResult.day_xun.hit_positions` | 不可能（日支不在日柱旬空） |
| `hongyan_sha` | 紅艷煞 | extended | `day_stem` | 四柱地支（含日支） | — |
| `tianguan_guiren` | 天官貴人 | extended | `year_stem`＋`day_stem` | 四柱地支（含年支、日支） | — |
| `bazhuan_ri` | 八專日 | extended | `day_pillar` | 只看日柱 | — |
| `goujiao_sha` | 勾絞煞 | extended | `year_branch` | 年柱以外三柱地支 | 依表不可能 |
| `liue` | 六厄 | extended | `year_branch`／`day_branch`（三合系） | 其餘三柱地支 | 依表不可能 |
| `zaisha` | 災煞 | extended | `year_branch`／`day_branch`（三合系） | 其餘三柱地支；目標為將星的六沖支 | 依表不可能 |

- `fuxing_guiren` 到 `liue` 十項為第十九輪新增（FR-087），`zaisha` 為第二十四輪新增（FR-093），都附加在列舉最後，既有代碼的次序不動。查表值見 spec FR-087、FR-093 與素材 §11.4。
- 空亡（`void`，素材 §17.2）以 §2.11 `VoidResult` 輸出。第十九輪起，擴充集另以 `liujia_kongwang` 在日柱旬空落入的每一柱各列一筆命中；它由 `VoidResult` 轉出，不是另一套計算：`build_shensha` 以同一組四柱呼叫既有的 `build_void`，取 `day_xun`，函式簽章不變。年柱旬空不列入命中清單。
- 勾絞煞不輸出「勾」「絞」之分：那取決於性別，而性別只能影響大運方向（FR-048）。
- `ShenshaSet`：`core`、`extended`。
- `ShenshaBasis`：`day_stem`、`year_branch`、`day_branch`、`month_branch`、`day_pillar`、`year_nayin`、`month_season`、`year_stem`（第十九輪）。
- `SourceGroup`（來源組）：三合系 `year_branch_group`、`day_branch_group`；年干與日干並取的福星、太極、天官貴人用 `year_stem_group`、`day_stem_group`（第十九輪），固定兩組都查，不受 `sanhe_shensha_basis` 影響。同柱同神煞被兩組查到時合併一筆、`source_groups` 兩個都列且 `year_day_both = true`（「年日同見」）。
- `ShenshaMethodVersion`（查法版本）：學堂與詞館 `ziping`、`whole_pillar`、`nayin`；血刃 `month_branch_common`、`year_branch_xingxue`。
- `ShenshaNoteCode`（口徑註記）：`LIUXIA_XIN_SIKU_YIN`（辛採卯，四庫本作寅）、`XUEREN_QIANJIN_BLOOD_TABOO`（源《千金要方》血忌表）、`XUEREN_XINGXUE_DAQUAN_VOL3`（出《星學大成》卷三；查其餘三柱為實作口徑，原書論行限）、`PIMA_NO_CLASSICAL_SOURCE`（未見古籍出處）、`TONGZI_FOLK_NO_CLASSICAL_SOURCE`（民間說法、無古籍依據）；第十九輪新增 `FUXING_MAO_COMMON_TABLE`（乙、癸查得卯：歌訣只有丑，卯為通行表所加）、`HONGYAN_YI_ALT_SHEN`（乙日：另有一說為申）、天官貴人原附 `TIANGUAN_COMMON_TABLE`，第二十四輪移除，改為 `TIANGUAN_CLASSICAL_TABLE`（丁、己、壬查得：依古籍，和部分網站不同）與 `TIANGUAN_WU_ALT_CHOU`（戊查得：取卯，古籍歌訣作丑）；其他六干查得時不附註記。
- 神煞與自坐旗標 `MUST NOT` 帶吉凶、強弱、喜忌或吉煞／凶煞分類（FR-024、SC-021）。

### 1.9 格局名稱 `GejuName`（素材 §14.1、§14.2；FR-025、FR-026）

| code | 中文 | 判定順序 |
|---|---|---|
| `jianlu_ge` | 建祿格 | 1 |
| `yueren_ge` | 月刃格（陽干） | 2 |
| `yuejie_ge` | 月劫格（陰干；土日主雜氣月例外） | 3 |
| `zaqi_ge` | 雜氣格（只列候選，§2.14） | 4 |
| `zhengguan_ge`、`qisha_ge`、`zhengcai_ge`、`piancai_ge`、`zhengyin_ge`、`pianyin_ge`、`shishen_ge`、`shangguan_ge` | 正格八格 | 5 |

- 類別代碼 `GejuCategory`：`JIANLU_YUEJIE`（建祿月劫，建祿與月劫共用）。
- 順序例外代碼 `GejuExceptionCode`：`JIANLU_OVER_RESOURCE_WU_SI_JI_WU`（戊巳、己午定建祿優先於印格）、`JI_SI_ZHENGYIN`（己巳走正印格、不入月劫）、`EARTH_DM_ZAQI_PRIORITY`（土日主雜氣月：透會優先）、`EARTH_DM_NO_TRANSPARENT_NO_MEETING_YUEJIE`（無透無會定月劫格）、`TRANSPARENT_STEM_RULE`（本氣不透以透者取格）、`BIJIE_TRANSPARENT_NOT_USED`（透出的中、餘氣為比劫不據以取格）、`ZHONG_YU_BOTH_TRANSPARENT`（中、餘氣並透並列）。
- 「素材未定義格名」：以旗標 `material_undefined_name = true` 表示，只用於雜氣格的比肩、劫財候選與比肩暫定候選（FR-025 末段）。

### 1.10 從格與化氣（素材 §14.3、§10.1；FR-027）

| 代碼表 | 值 |
|---|---|
| `CongType` | `cong_cai`（從財，所從為我剋）、`cong_guansha`（從官殺，剋我）、`cong_shishang`（從食傷／從兒，我生） |
| `CongLabel` | `true_cong_candidate`（真從候選）、`false_cong_candidate`（假從候選）、`not_cong`（不入從） |
| `HuaqiLabel` | `true_hua_candidate`（真化候選）、`false_hua`（假化）、`combined_not_transformed`（合而不化） |
| `CongGate` | `a`（日主無本氣根、無祿刃根；年日時三支）、`b`（所從得月令或成局）、`c`（所從透干或成局）、`d`（印比透干有根擋真從）、`e`（所從 E ≥3.0）、`f`（占比）、`g`（扶助分 F；一般 ≤0.5，陰干從勢 ≤1.0） |
| `HuaqiGate` | `1`（緊貼五合）、`2`（化神得令或成局）、`3`（化神有引）、`4`（化神通根 ≥1.5）、`5a`（日主無強根：同我 w ≤1.5 且無祿刃根）、`5b`（化神 E ≥3.0）、`6`（無剋化神字）、`7`（無緊貼爭合妒合；附兩個 `not_checked` 子項：`7_root_not_disturbed`、`7_counterpart_root`） |
| `MainStatus`（主從狀態） | `single`（並列集合只有一行）、`main`（月支五行在並列集合內，該行為主）、`undetermined_main`（月支五行不在並列集合內，各行各自判定） |
| `YinbiCondition`（印比合化驗證七條） | `c1`（緊貼）、`c2`（化神得令或成局，素材 §10.3 口徑）、`c3`（化神有引）、`c4`（化神通根 ≥1.5）、`c5a`（印比合干本身無強根）、`c5b`（化神 E ≥3.0）、`c6`（無剋化神字）、`c7`（無緊貼爭合妒合；附 `not_checked` 子項 `c7_root_not_disturbed`） |
| `PairingGrade`（配對等級，依先後取第一個適用者） | `combined_not_transformed_separated`（(1) 未過：合而不化（隔位））→ `contested_combination`（(7) 未過：爭合妒合）→ `combined_not_transformed_no_season`（(2) 未過：合而不化（不得令不成局））→ `combination_bound`（(5a) 未過：合絆）→ `false_transformation`（(3)(4)(5b)(6) 任一未過：假化）→ `transformation_success`（全過：合化成功）；依賴不可判定條件而無法決定時 `undeterminable` |
| `ConditionSource`（來源標註，只作說明） | `PRODUCT_DEFINED`（(1)、(5b)）、`CLASSICAL_CORE_GATE`（(2)(5a)(6)(7)）、`MODERN_TEXTBOOK`（(3)）、`CLASSICAL_PRINCIPLE_PRODUCT_QUANTIFIED`（(4)） |
| `YinbiRootSource` | `raw`（原始）、`after_combination`（合化後） |
| `StrongRootKind` | `benqi`（本氣或專氣）、`lu`（祿位）、`yang_ren`（陽干羊刃位） |

素材的成局轉化根只留文字、不實作；本模型沒有任何墓庫排除欄位（SC-013）。

### 1.11 大運與起運

| 代碼表 | 值 |
|---|---|
| `DayunDirection` | `forward`（順行）、`backward`（逆行） |
| `QiyunConversion` | `minute`（分鐘法，預設）、`shichen`（時辰法） |
| `ChildhoodGanzhiCode` | `CHILDHOOD`（童限干支欄固定代碼，不用月柱干支，FR-032） |
| `AgeNoteCode` | `VIRTUAL_AGE_BY_GREGORIAN_YEAR`（虛歲以西元年計，與農曆正月初一換歲有差，FR-031）、`WHOLE_YEAR_SHORTHAND`（整歲簡法標籤，只作標籤） |
| `Gender` | `male`（乾造）、`female`（坤造）；只用於大運方向（FR-048） |

### 1.12 流年歸屬與段狀態（FR-034）

| 代碼表 | 值 |
|---|---|
| `AttributionKind` | `dayun`（某步大運，附 `step` 1–10）、`childhood`（童限）、`out_of_range`（已超出第 10 步） |
| `SegmentStatus` | `determined`（歸屬確定）、`undetermined`（歸屬未定，列兩種可能） |
| `SegmentCondition` | `not_yet_changed`（尚未交運／尚未結束）、`already_changed`（已交運／已超出）；只用於未定段 |
| `BoundaryKind` | `jiaoyun`（第 k 步交運，附 `step`）、`dayun_end`（第 10 步結束界，不算換運） |

### 1.13 事件類型 `EventType`（素材 §15.4；FR-032、FR-035）

除 §1.6 的關係類型（`STEM_COMBINATION`、`STEM_CLASH`、`BRANCH_SIX_COMBINATION`、`BRANCH_CLASH`、`BRANCH_HARM`、`BRANCH_PUNISHMENT_PAIR`、`BRANCH_PUNISHMENT_FULL`、`BRANCH_ZI_MAO_PUNISHMENT`、`BRANCH_SELF_PUNISHMENT`、`BRANCH_DESTRUCTION`、`BRANCH_SHENG_HALF_HARMONY`、`BRANCH_MU_HALF_HARMONY`）外，另有：

| code | 中文 | 適用 |
|---|---|---|
| `COMPLETES_THREE_HARMONY` | 與原局兩支補成三合局 | 流年×原局、大運×原局 |
| `COMPLETES_THREE_MEETING` | 與原局兩支補成三會局 | 同上 |
| `ARCH_FILLED` | 拱合填實（附 `upgrade_to = BRANCH_THREE_HARMONY`） | 流年×原局、大運×原局 |
| `XINGYUN_FUYIN` | 行運伏吟（干支與原局某柱完全相同） | 同上 |
| `FANYIN` | 反吟（天干相沖且地支相沖） | 流年×原局、流年×大運、大運×原局 |
| `SUI_KE_RI` | 天剋地沖（歲剋日：流年干剋日干、流年支沖日支） | 流年×日柱 |
| `RI_KE_SUI` | 天剋地沖（日剋歲：日干剋流年干、流年支沖日支） | 流年×日柱 |
| `SUIYUN_BINGLIN` | 歲運並臨（流年干支＝當步大運干支） | 流年×大運 |

`SUI_KE_RI` 與 `RI_KE_SUI` 為兩個獨立代碼、分欄輸出，不合併；與 `FANYIN` 可並存（US3 情境 11、12）。大運對日柱的天剋地沖不列（spec Assumptions）。

### 1.14 事件比對對象 `EventTargetKind`

`natal_pillar`（附 `position`）、`dayun_step`（附 `step`）。

涉及原局兩柱的三支事件（`ARCH_FILLED`、`COMPLETES_THREE_HARMONY`、`COMPLETES_THREE_MEETING`、`BRANCH_PUNISHMENT_FULL`）的 `target.position` 為 `null`；原局柱位依年、月、日、時順序列在 `members`，行運支（流年或大運）放最後。這類事件的柱位 `MUST` 從 `members` 讀取，不讀 `target.position`（2026-12-20 裁決，不改契約）。

流年對當步大運的事件（`dayun_events`，`target.kind = dayun_step`）沒有原局柱位，`members` 的 `position` 都是 `null`，次序固定為大運、流年；整柱事件的四個成員依序是大運干、大運支、流年干、流年支。讀者只能由次序分辨哪一個是大運（既有行為，第二十輪補寫；不改契約）。

### 1.15 不可判定原因 `UndeterminedReason`（FR-037–FR-039）

| code | 意義 |
|---|---|
| `HOUR_PILLAR_UNDETERMINED` | 時柱不可判定（等級 C、D 或 `HOUR_AMBIGUOUS_UNDER_DST`） |
| `DAY_PILLAR_UNDETERMINED` | 日柱不可判定（`DATE_AMBIGUOUS_UNDER_DST`），連帶日主 |
| `YEAR_PILLAR_UNDETERMINED` | 採用年界下年柱不可判定（上游 `year_pillar = null`；候選命盤則指該候選自己的 `year_pillar = null`） |
| `DIRECTION_UNDETERMINED` | 大運方向不可判定（依賴年柱） |
| `JIE_UNDETERMINED` | 起運所需的「節」不可判定（含月柱為 `null`；001 跨節時一律分成候選，目前不會產生這種結果） |
| `JIAOYUN_INSTANT_NOT_UNIQUE` | 交運時刻只知區間（流年段「歸屬未定」） |
| `DAYUN_END_NOT_UNIQUE` | 第 10 步結束界只知區間 |
| `LICHUN_YEAR_UNDETERMINED` | 出生所屬立春年不唯一（流年起年不可判定；第十六輪起另含命宮、身宮的宮干，第十八輪起另含生肖） |
| `ZHONGQI_WITHIN_WINDOW` | 等級 B 的可能時段內有中氣交接，命宮與身宮有兩種結果（第十六輪，FR-073）；第十八輪起，等級 B、C、D 的星座也用這個原因 |
| `COMMANDER_BOUNDARY_WITHIN_WINDOW` | 可能時段內換司令，有兩種結果（第十八輪，FR-081） |

`upstream_code` 帶 001 `LimitationCode`（如 `HOUR_UNKNOWN`、`HOUR_AMBIGUOUS_UNDER_DST`、`DATE_AMBIGUOUS_UNDER_DST`）或 `null`。

### 1.16 部分判定基礎 `PartialBasis`

`WITHOUT_HOUR_PILLAR`（部分判定：未含時柱）；`WITHOUT_DAY_MASTER`（日主不可判定）；`WITHOUT_YEAR_PILLAR`（部分判定：未含年柱；2026-12-22 裁決新增）。可同時出現，以陣列表示，次序固定為時柱、日主、年柱。

### 1.17 提示與標示代碼

| code | 意義 | 依據 |
|---|---|---|
| `TRADITIONAL_CULTURE_REFERENCE` | 本命盤為傳統文化參考與自我探索用途，結果為傾向而非斷言（每張命盤固定附） | FR-049、FR-064 |
| `TRADITIONAL_TERM` | 神煞、格局名稱屬傳統說法（每筆神煞、格局名稱附） | FR-049、FR-065 |
| `QUANTITATIVE_AID` | 五行分佈為量化輔助，不附旺衰結論 | FR-015 |
| `GATE_EVIDENCE` | F、E、占比、印比透根與驗證紀錄為閘門證據值，不是旺衰 | FR-027、FR-046 |
| `CANDIDATE_NOT_CONCLUSION` | 從格與化氣判定為候選、非定論 | FR-027、FR-058 |

### 1.18 八字層流派設定 `BaziRuleSettings`（FR-040；素材 §6.7、附錄 B）

13 項可切換設定：

| 名稱 | 允許值（預設在前） | 中文 | 作用條件 |
|---|---|---|---|
| `earth_growth` | `fire_earth`、`water_earth` | 土的長生：火土同宮／水土同宮 | 恆作用（只影響長生欄位） |
| `yangren_method` | `lu_next`、`diwang`、`yang_stem_only` | 羊刃取法（神煞標籤）：祿前一位／帝旺說／僅陽干。擴充集的飛刃隨之取六沖支 | 恆作用；不影響月刃格與閘門 |
| `hidden_stem_order` | `software`、`book` | 藏干順序：巳丙庚戊／巳丙戊庚 | 恆作用 |
| `shensha_self_seat` | `exclude_with_flag`、`include` | 神煞自坐：排除基準柱＋自坐旗標／計入自坐 | 恆作用 |
| `sanhe_shensha_basis` | `year_and_day`、`year_only`、`day_only` | 三合系神煞基準；也適用擴充集的六厄與災煞 | 恆作用 |
| `wu_wei_combination` | `earth`、`fire` | 午未合化：化土／化火（只影響化五行候選標籤） | 恆作用 |
| `qiyun_conversion` | `minute`、`shichen` | 起運折算法：分鐘法／時辰法 | 恆作用 |
| `qiyun_display` | `exact_with_virtual_age`、`with_whole_year_shorthand` | 起運顯示：精確實歲＋虛歲區間／另附整歲簡法標籤 | 恆作用（只影響標籤） |
| `shensha_set` | `extended`、`core` | 神煞集合（第十九輪起預設 `extended`，之前為 `core`） | 恆作用 |
| `xuetang_method` | `ziping`、`whole_pillar`、`nayin` | 學堂查法（詞館配對：子平本→整柱本、整柱本→整柱本、納音本→納音本） | 只在 `extended` |
| `tongzi_sha` | `off`、`on` | 童子煞開關 | 只在 `extended` |
| `xueren_method` | `year_branch_xingxue`、`month_branch_common` | 血刃查法：年支版（《星學大成》卷三）／月支通行版（第二十二輪起預設年支版，之前為月支通行版） | 只在 `extended` |
| `tiande_zhongyue` | `swap_branch`、`not_taken` | 天德四仲月取法：換支版／不取天德 | 月支為卯午酉子時 |

7 項固定設定（第十八輪以前 4 項；只接受單一值，其他值回 `BAZI_UNKNOWN_RULE_SETTING`）：

| 名稱 | 唯一允許值 | 意義 |
|---|---|---|
| `xiaoyun` | `after_hour_pillar` | 小運：時柱的下一組為虛歲 1（第十八輪；原為 `not_shown`，自 `1.2.0` 起不再接受） |
| `fuyin_scope` | `natal_included` | 伏吟範圍：含原局伏吟；原局伏吟、支伏吟、行運伏吟、歲運並臨一律分欄 |
| `palace_month_change` | `zhongqi` | 命宮、身宮以中氣換月（第十六輪；素材 §6.9） |
| `tai_yuan_method` | `month_pillar` | 胎元取月干進一、月支進三（第十六輪；素材 §6.9） |
| `zodiac_year_boundary` | `lichun` | 生肖以立春換年（第十八輪） |
| `seasonal_earth_months` | `whole_month` | 辰未戌丑整月土旺（第十八輪） |
| `month_commander_method` | `xu_lewu_elapsed` | 司令：徐樂吾日數表、以實際經過時間計日、滿 30 日後仍是最後一干（第十八輪） |

- 不受理的名稱（例：`dayun_display_steps`、`strength_rule_version`、`ciguan_method`）一律為未知名稱（FR-040 第 3 點）。學堂「只看支放寬版」、詞館「日干臨官支」等口徑不是允許值。
- 未提供或 `null` 採預設；回傳的 `settings_applied` 一律為完整 20 項（第十五輪以前 15 項，第十六、十七輪 17 項；FR-041）。不作用的設定照常記錄（FR-040 末段）。

### 1.19 錯誤碼 `BaziErrorCode`（FR-050）

| code | HTTP | 情境 | `details` |
|---|---:|---|---|
| `BAZI_GENDER_REQUIRED` | 422 | 缺性別（省略、`null`） | `{field: "gender"}` |
| `BAZI_GENDER_INVALID` | 422 | 性別不是 `male`／`female`（含空字串、非字串型別由 schema 擋為 `API_REQUEST_MALFORMED` 者除外） | `{field: "gender", allowed_values: ["male","female"]}` |
| `BAZI_UNKNOWN_RULE_SETTING` | 422 | 八字層設定名稱未知、值未知，或固定設定的其他值 | 已知名稱值不合法：`{field: <名稱>, allowed_values: [...]}`；未知名稱：`{field: "<unknown>", allowed_values: [已知設定名稱]}` |
| `BAZI_RATE_LIMITED` | 429 | 超過 `/api/v1/bazi/` 速率限制 | `{}`；回應帶 `Retry-After` |

**錯誤判定順序**（FR-050，固定）：(1) 請求格式（`API_REQUEST_MALFORMED`，由 HTTP 層）→ (2) 性別必填 → (3) 性別值 → (4) 八字層設定（依名稱字母序逐一檢查，第一個錯誤即回）→ (5) 交給曆法層 `resolve_birth_moment`（001 research R-10 優先序，原碼原 `details` 透傳，FR-004）。速率限制、請求大小、來源與 HTTPS 檢查在中介層先於上述步驟。一次只回一個錯誤；錯誤時不產出任何命盤。

## 2. 實體

### 2.1 `BaziChartInput`（八字排盤輸入）— 敏感個資，不保存、不記錄（FR-001、FR-051）

| 欄位 | 型別 | 必填 | 驗證／說明 |
|---|---|---|---|
| `calendar`、`gregorian_date`、`lunar_date`、`time`、`timezone`、`occurrence`、`longitude`、`date_uncertain` | 同 001 `BirthMomentInput`（001 data-model §2.1） | 同 001 | 原樣交給曆法層驗證（FR-001、FR-004） |
| `gender` | `str \| null`（schema 只檢查為字串或 null） | 是（領域） | 省略或 `null` → `BAZI_GENDER_REQUIRED`；其他字串 → `BAZI_GENDER_INVALID`；其餘型別 → `API_REQUEST_MALFORMED` |
| `calendar_settings` | `CalendarRuleSettingsInput \| null`（001） | 否 | 原樣交 001；未知名稱或值 → `CAL_UNKNOWN_RULE_SETTING`。未指定時八字層補入八字預設（年界 `lichun`、晚子時 `advance`、`follow_day_pillar`、真太陽時 `off`、`utc_plus_8`；FR-003）——與 001 預設相同，但仍明確傳入（001 python-interface §4 第 4 點精神） |
| `bazi_settings` | `Mapping[str, object] \| null`（允許額外欄位進入領域驗證） | 否 | §1.18；錯誤 → `BAZI_UNKNOWN_RULE_SETTING` |

- 不收緯度、姓名、出生地名稱或其他個資（FR-001）。
- 選填欄位 `null` 與省略同義；整數與數值欄位拒絕 `bool`（沿用 001）。

### 2.2 `BaziRuleSettings`（採用設定，FR-040、FR-041）

完整 20 項（§1.18），全部為非 null 的代碼字串。附於 `BaziMeta.settings_applied`。

### 2.3 `BaziMeta`（命盤中繼資料，FR-041、FR-049）

| 欄位 | 型別 | 說明 |
|---|---|---|
| `settings_applied` | `BaziRuleSettings` | 含預設值 |
| `bazi_rule_version` | `str`（SemVer；第十五輪以前 `1.0.0`，第十六輪起 `1.1.0`，第十八輪起 `1.2.0`，第十九輪起 `1.3.0`，第二十輪起 `1.4.0`，第二十二輪起 `1.5.0`，第二十四輪起 `1.6.0`） | FR-042 |
| `bazi_version_summary_code` | `str` | 八字規則版本＋完整八字層設定（20 項，含預設與固定設定）的正規化 JSON 之 SHA-256，64 字元小寫十六進位；正規化規則見 research R-04（2026-12-20 負責人裁決；與 001 可讀字串格式不同） |
| `material_version` | `str`（第十六輪起 `2.5.0`，第十八輪起 `2.6.0`，第十九輪起 `2.7.0`，第二十輪起 `2.7.1`，Feature 003 開放解讀主題起 `2.8.0`，第二十二輪 `2.9.0`，兩者合併後 `2.10.0`，Feature 003 修訂顯示方式後 `2.10.1`，第二十四輪起 `2.11.0`） | FR-041 |
| `calendar_rule` | 001 `RuleManifest` | 與 `calendar.rule` 相同，便於版本摘要顯示 |
| `notice_codes` | `[TRADITIONAL_CULTURE_REFERENCE]` | 固定 |
| `gender` | `Gender` | 只供大運方向證據（FR-044、FR-048） |

### 2.4 `BaziChartResponse`（回應頂層）

| 欄位 | 型別 | 說明 |
|---|---|---|
| `result_kind` | `chart` \| `candidates` | FR-039 |
| `calendar` | 001 `CalendarResult` | 以 001 序列化原樣內嵌（research R-02）；出生資料摘要、邊界旗標、限制說明與曆法證據的來源 |
| `meta` | `BaziMeta` | |
| `chart` | `BaziChart \| null` | `result_kind = chart` 時有值，否則 `null` |
| `candidates` | `[ChartCandidate] \| null` | `result_kind = candidates` 時恰 2 筆（`before_transition`、`after_transition` 依序），否則 `null`；頂層不選任何一張（SC-007） |
| `true_solar_time_comparison` | `TrueSolarTimeComparison \| null` | 第十六輪，§2.31；只在 `calendar.boundary_flags` 含 `TRUE_SOLAR_TIME_SENSITIVE` 時有值。openapi 欄位次序在最後 |
| `window_end_utc_offset` | `UtcOffset \| null` | 可能時段最後一個真實分鐘生效的總偏移（含 DST）；精確時刻（等級 A）為 `null`（專案負責人 2026-12-23 核准增補，CODE-001） |

`window_end_utc_offset` 取自 `CalendarService.moment_instants` 的最後一筆（鐘面讀數與 UTC 時刻之差），用來把 `calendar.moment.window_end_utc` 寫成當地鐘錶時刻；`calendar.moment.utc_offset` 只代表窗口起點。終點不含在時段內，所以 `MUST NOT` 取終點當下的偏移：倫敦 2024-03-31 早子時的終點 01:00Z 正好撥快，應寫 01:00，不是 02:00。例：紐約 2024-11-03 丑時為 `-05:00`（01:00～03:00）；紐約 2024-03-10 丑時沒有 02:00–02:59，為 `-05:00`（01:00～02:00）。

### 2.5 `BaziChart`（命盤，FR-006–FR-049）

| 欄位 | 型別 | null | 說明／FR |
|---|---|---|---|
| `data_quality_grade` | `A`–`D` | 否 | 取自 001 |
| `is_partial` | `bool` | 否 | 有任何 `undetermined_fields` 時為 `true`。等級 B 四柱齊全、只因交運時刻不唯一而有未定段時也為 `true`，此時 `partial_basis` 為空；頁面的部分判定說明只依 `partial_basis` 顯示（2026-12-22 裁決） |
| `partial_basis` | `[PartialBasis]` | 否（可空陣列） | §1.16；FR-037 |
| `pillars` | `{year, month, day, hour}`，各為 `PillarDetail \| null` | 各柱可 null | FR-007 |
| `day_master` | `DayMaster \| null` | 可 | FR-006 |
| `day_master_roots` | `DayMasterRoots \| null` | 可 | FR-013 |
| `ten_god_counts` | `TenGodCounts \| null` | 可 | FR-014 |
| `five_element_distribution` | `FiveElementDistribution` | 否 | FR-015（不依賴日主） |
| `void` | `VoidResult \| null` | 可（日柱不可判定時保留物件，只有 `day_xun` 為 null） | FR-012 |
| `relations` | `RelationsResult` | 否 | FR-016、FR-018 |
| `fuyin_marks` | `[FuyinMark]` | 否 | FR-017 |
| `shensha` | `ShenshaResult` | 否 | FR-019–FR-024 |
| `geju` | `GejuResult \| null` | 可（日主不可判定） | FR-025–FR-027 |
| `dayun` | `DayunTimeline \| null` | 可（方向或節不可判定） | FR-028–FR-032 |
| `liunian` | `[LiunianEntry] \| null` | 可（起年或大運不可判定時整組 null） | FR-034–FR-036 |
| `auxiliary_pillars` | `AuxiliaryPillars` | 否（內部欄位可空） | 第十六輪，§2.30；FR-070～FR-073 |
| `zodiac_branch` | `int`（0–11）` \| null` | 可（立春年不可判定） | 第十八輪，§2.33；FR-079 |
| `sun_signs` | `[int]`（0–11，1 或 2 個） | 否 | 第十八輪，§2.33；FR-079 |
| `seasonal_states` | `SeasonalStates \| null` | 可（月柱不可判定） | 第十八輪，§2.34；FR-080 |
| `month_commander` | `MonthCommander \| null` | 可（月柱不可判定） | 第十八輪，§2.34；FR-081 |
| `xiaoyun` | `[XiaoyunYear] \| null` | 可（時柱、方向或流年不可判定） | 第十八輪，§2.35；FR-082 |
| `boundary_flag_extensions` | `[BoundaryFlagExtension]` | 否 | FR-005 |
| `undetermined_fields` | `[UndeterminedField]` | 否 | FR-037–FR-039 |

不變條件：不含任何旺衰、用神、喜忌、成敗、吉凶欄位（§0.4）。

### 2.6 `DayMaster`（FR-006）

`stem`（0–9）、`element`（0–4）、`yin_yang`、`evidence`（`BaziEvidence`，規則代碼 `DAY_MASTER_FROM_DAY_STEM`，§2.27）。

### 2.7 `PillarDetail`（柱明細，FR-007、FR-009–FR-012）

| 欄位 | 型別 | null | 說明 |
|---|---|---|---|
| `position` | `PillarPosition` | 否 | |
| `ganzhi` | 001 `GanZhi` | 否 | 干、支、甲子序號 |
| `stem_element`、`branch_element` | `int`（0–4） | 否 | |
| `stem_yin_yang`、`branch_yin_yang` | `yang` \| `yin` | 否 | |
| `stem_ten_god` | `TenGod` \| `day_master` | 是（日主不可判定時） | 日柱固定 `day_master`。本欄不另附證據物件：FR-044 證據由同盤 `day_master`（含其 `evidence`）加本柱 `ganzhi` 構成（§2.27） |
| `hidden_stems` | `[HiddenStem]` | 否 | 依本、中、餘氣順序（FR-009） |
| `growth_stage` | `GrowthStage` | 是 | 日主在本柱地支的長生；附 `growth_stage_evidence`（`BaziEvidence`，日主不可判定時為 null；規則代碼與內容見 §2.27） |
| `own_growth_stage` | `GrowthStage` | 否 | 自坐：本柱天干對本柱地支的十二長生，依 `earth_growth`（第十八輪，FR-080）。不依賴日主。證據即本柱 `ganzhi` 與 `settings_applied.earth_growth`，不另附物件。與神煞的 `SelfSeatFlag` 無關 |
| `nayin` | `{code: NayinCode, element: int}` | 否 | FR-011 |
| `in_void` | `{day_xun: bool \| null, year_xun: bool \| null}` | 部分 | 本柱地支是否落入日柱旬空（日柱不可判定時 null）、年柱旬空（年柱不可判定時 null，原因 `YEAR_PILLAR_UNDETERMINED`）（FR-012） |
| `pillar_void` | `{xun_head_index: int, void_branches: [int, int]}` | 否 | 柱空亡：本柱干支所屬旬的旬首與兩個空亡地支（第十九輪，FR-085）。沒有落空柱位；落空判定仍看 `in_void` |

`pillar_void` 只依本柱干支，與 `own_growth_stage` 相同：柱存在就必有值；柱不可判定時整個柱為 null，由既有的 `/pillars/<柱位>` 一筆涵蓋，不另列 `undetermined_fields` 項目。頁面上的「自坐」只指 `own_growth_stage`；神煞的 `SelfSeatFlag` 在頁面稱「落在本柱」（FR-086）。

### 2.8 `HiddenStem`（藏干，FR-009）

| 欄位 | 型別 | null | 說明 |
|---|---|---|---|
| `stem` | `int` | 否 | |
| `element` | `int` | 否 | |
| `qi_position` | `QiPosition` | 否 | 專氣以 `zhuanqi` 表示 |
| `weight` | `number`（1.2、1.0、0.5、0.3） | 否 | 內部十分之一整數 |
| `ten_god` | `TenGod` | 是（日主不可判定） | 天干與藏干同法判定（FR-008） |
| `rule_code` | `str` | 否 | 查表代碼依 `hidden_stem_order`：`software` 為 `HIDDEN_STEMS_SOFTWARE_<地支代碼>`，`book` 為 `HIDDEN_STEMS_BOOK_<地支代碼>`（十二支一律，不只巳）（如 `HIDDEN_STEMS_SOFTWARE_SI`、`HIDDEN_STEMS_BOOK_SI`；命名規則見 §2.27） |

### 2.9 `DayMasterRoots`（日主通根，FR-013）

`basis_positions`（實際納入的柱位）、`roots`：`[{position, stem, qi_position, weight, strength: "strong" | "weak"}]`（本氣與專氣為 `strong`，中、餘氣為 `weak`）、`evidence`。

### 2.10 `TenGodCounts`、`TenGodStatus`（十神計數與狀態，FR-014）

`TenGodCounts`：`basis_positions`、`items`（10 筆，依 §1.1 次序）、`evidence`（規則代碼 `TEN_GOD_COUNT_W_V1`；不乘月令倍率）。

`TenGodStatus`：

| 欄位 | 型別 | 說明 |
|---|---|---|
| `ten_god` | `TenGod` | |
| `weighted` | `number` | 年、月、時天干各計 1；藏干依 w；日干不計 |
| `count` | `int` | 不加權出現次數 |
| `is_transparent` | `bool` | 出現在年、月、時天干 |
| `transparent_positions` | `[PillarPosition]` | |
| `roots` | `[{position, stem, qi_position, weight, strength}]` | 該十神在地支藏干的位置（通根） |
| `is_floating` | `bool` | 透干而無根（虛浮） |
| `is_hidden_only` | `bool` | 藏而不透：`count` 大於 0 而且沒有透干（第二十輪改；以前是有根而沒有透干，沒有出現的十神也會成立，R-42） |

### 2.11 `VoidResult`（空亡，FR-012）

| 欄位 | 型別 | null | 說明 |
|---|---|---|---|
| `day_xun` | `{xun_head_index: int, void_branches: [int, int], hit_positions: [PillarPosition]}` | 是（日柱不可判定） | 主：日柱所屬旬；旬首甲子序號 |
| `year_xun` | 同上 | 是（年柱不可判定） | 輔：年柱所屬旬；年柱不可判定時為 null，並列入 `undetermined_fields`（`YEAR_PILLAR_UNDETERMINED`） |

`hit_positions` 只列可判定的柱。有柱不可判定時，非 `null` 的 `day_xun`、`year_xun` 各以 `/void/day_xun/hit_positions`、`/void/year_xun/hit_positions` 列入 `undetermined_fields`，原因取時柱、日柱、年柱中第一個不可判定者（2026-12-22 裁決）。

### 2.12 `FiveElementDistribution`（五行力量分佈，FR-015）

| 欄位 | 型別 | 說明 |
|---|---|---|
| `label_code` | `QUANTITATIVE_AID` | 固定 |
| `basis_positions` | `[PillarPosition]` | |
| `elements` | `[{element, score: number, percent: number, numerator: int, denominator: int}] × 5` | `score` 為精確值（如 52.5）；`percent` 小數一位；分子分母為二十分之一單位 |
| `total` | `number` | |
| `month_multiplier` | `1.5` | 規則常數，附於證據 |
| `evidence` | `BaziEvidence` | 規則代碼 `FIVE_ELEMENT_DISTRIBUTION_V1` |

不附旺衰等級、偏枯判斷或評語（FR-015）。

### 2.13 `RelationsResult`、`Relation`（干支關係，FR-016、FR-018）

`RelationsResult`：`basis_positions`、`items: [Relation]`。

`Relation`：

| 欄位 | 型別 | null | 說明 |
|---|---|---|---|
| `type` | `RelationType` | 否 | §1.6 |
| `members` | `[{position, kind: "stem" \| "branch", value: int}]` | 否 | 依柱位次序 |
| `is_adjacent` | `bool` | 否 | 兩柱關係以兩柱是否相鄰判定；三支關係以參與柱依柱位順序連續、中間無隔柱時為 `true`（年月日、月日時為 `true`；年月時、年日時為 `false`）（2026-12-20 裁決） |
| `adjacency_pairs` | `[[PillarPosition, PillarPosition]]` | 否 | 一律列出實際相鄰的參與柱對（如年月時列年月） |
| `transform_element_candidate` | `int` | 是 | 合類與局類有值；只是候選 |
| `transformation_status` | `NOT_DETERMINED_IN_THIS_RULE_VERSION` | 是 | 合類必填，非合類 `null` |
| `virtual_branch` | `int` | 是 | 只拱合有值；虛支不參與任何其他判定 |
| `rule_code` | `str` | 否 | |

同組干支符合多種關係時各列一筆；三合、三會三支俱全時只列成局一筆，不列子集半合與拱合（FR-016）。天干相剋不列（FR-018）。

`transformation_status` 的「合類」指帶 `transform_element_candidate` 的七種：天干五合、地支六合、三合、三會、生地半合、墓地半合、拱合，一律為 `NOT_DETERMINED_IN_THIS_RULE_VERSION`；其餘八種為 `null`（FR-018）。

排序（FR-043，2026-12-20 裁決）：`items` 依 §1.6 `RelationType` 的文件列舉順序，同類型內依參與柱位；柱位一律依年、月、日、時。不得改用英文字母排序。

### 2.14 `FuyinMark`（伏吟標記，FR-017）

`type`（`FuyinType`）、`positions`（兩個柱位）、`rule_code`。

排序（2026-12-20 裁決）：原局伏吟在前、支伏吟在後；各類內依柱位（年、月、日、時）。

### 2.15 `ShenshaResult`、`ShenshaHit`、`SelfSeatFlag`（神煞，FR-019–FR-024）

`ShenshaResult`：`set`（`ShenshaSet`，實際採用）、`basis_positions`、`undetermined_positions`（目標柱不可判定的柱位）、`hits: [ShenshaHit]`、`self_seat_flags: [SelfSeatFlag]`、`label_code: TRADITIONAL_TERM`。

`ShenshaHit`：

| 欄位 | 型別 | null | 說明 |
|---|---|---|---|
| `code` | `ShenshaCode` | 否 | |
| `set` | `ShenshaSet` | 否 | |
| `basis` | `ShenshaBasis` | 否 | 童子煞兩依據時以 `grounds` 列 |
| `basis_position` | `PillarPosition` | 是 | 以日干、日柱、年干、年支、日支、月支為基準者有值 |
| `source_groups` | `[SourceGroup]` | 否（三合系與年干日干並取者有值，其餘為空陣列） | |
| `year_day_both` | `bool` | 否 | 年日同見：年支組與日支組，或年干組與日干組，查到同一柱 |
| `method_version` | `ShenshaMethodVersion` | 是 | 學堂、詞館、血刃必填 |
| `target` | `{stems: [int], branches: [int], ganzhi_indices: [int]}` | 否 | 查得的目標（干、支或整柱） |
| `position` | `PillarPosition` | 否 | 所在柱位（每柱一筆） |
| `grounds` | `[{basis: ShenshaBasis, target: {...}}]` | 否 | 依據清單；童子煞同柱兩依據合併、年日同見合併時兩筆 |
| `is_self_seat` | `bool` | 否 | 設定 `include` 時基準柱命中標 `true` |
| `is_day_stem_hit` | `bool` | 否 | 天德、月德命中日干（「日上見」）；德秀貴人命中日干仍為 `false` |
| `note_codes` | `[ShenshaNoteCode]` | 否 | 口徑註記 |
| `rule_code` | `str` | 否 | |

`SelfSeatFlag`：`code`、`set`、`basis_position`、`source_group`（三合系有值）、`method_version`（學堂、詞館、血刃有值）、`rule_code`。預設設定下不計為命中；設定 `include` 時改列 `ShenshaHit` 且 `is_self_seat = true`，旗標仍輸出（FR-019 自坐規則）。

同神煞、同柱只輸出一筆 `ShenshaHit`（2026-12-20 裁決）：

- 年支組、日支組在同一柱都命中時，合併為一筆，`year_day_both = true`，`source_groups` 與 `grounds` 保留兩組。
- 設定 `include` 時，某組在自己基準柱的自坐命中，若同柱也被另一組查到，合併為一筆，`year_day_both = true`、`is_self_seat = true`，保留兩組 `source_groups`、兩筆 `grounds`，`SelfSeatFlag` 照常輸出。
- 預設排除自坐時，自坐組不計命中，另一組在該柱的正常命中仍須保留。
- 年干組、日干組在同一柱都命中時（福星、太極、天官貴人），合併規則與三合系相同：一筆、`year_day_both = true`、兩筆 `grounds`，年干組在前。命中年支或日支是一般命中，`is_self_seat = false`，不產生 `SelfSeatFlag`（第十九輪）。
- 合併時 `note_codes` 取各依據註記的聯集，依 §1.8 的列舉次序、不重複；`basis`、`basis_position` 與 `target` 取第一筆依據（第十九輪）。
- `target` 列出查得的全部目標，例如勾絞煞的前三辰與後三辰、六甲空亡的兩個空亡地支、德秀貴人的全部天干；次序依素材表（第十九輪）。

排序（FR-043，2026-12-20 裁決）：`hits` 依 §1.8 `ShenshaCode` 的文件列舉順序，再依柱位；`self_seat_flags` 依神煞代碼列舉順序、基準柱位、來源組（年支組在前）。柱位一律依年、月、日、時，不得改用英文字母排序。

### 2.16 `GejuResult`（格局結果，FR-025–FR-027）

| 欄位 | 型別 | null | 說明 |
|---|---|---|---|
| `month_order` | `MonthOrderGeju` | 否 | 月令格局名稱或雜氣 |
| `zaqi_candidates` | `[ZaqiCandidate]` | 否（非雜氣為空） | FR-026 |
| `cong_evaluations` | `[CongEvaluation]` | 否 | 日主可判定時至少 1 筆（FR-027 觸發） |
| `huaqi_evaluations` | `[HuaqiEvaluation]` | 否 | 日干與年、月、時任一天干五合時各一筆 |
| `label_codes` | `[TRADITIONAL_TERM, CANDIDATE_NOT_CONCLUSION]` | 否 | |

`MonthOrderGeju`：

| 欄位 | 型別 | null | 說明 |
|---|---|---|---|
| `kind` | `named` \| `zaqi` | 否 | `zaqi` 時名稱見 `zaqi_candidates` |
| `names` | `[GejuName]` | 否 | `named` 時 1 筆，中、餘氣並透時 2 筆（不定主次）；`zaqi` 時為 `[zaqi_ge]` |
| `category` | `GejuCategory` | 是 | 建祿、月劫時為 `JIANLU_YUEJIE` |
| `basis` | `{month_branch, hidden_stem, qi_position, transparent_positions, ten_god, lu_ren_jie_position}` | 是 | 取法依據 |
| `exception_codes` | `[GejuExceptionCode]` | 否 | 所套用的順序例外 |
| `rule_code` | `str` | 否 | |

不受 `earth_growth`、`yangren_method` 影響（FR-025 末段）。

`MonthOrderBasis` 填法（2026-12-21 裁決）：

- 建祿格、月刃格：`hidden_stem`、`qi_position`、`ten_god` 為 `null`，`transparent_positions` 為 `[]`，`lu_ren_jie_position` 為 `lu`／`ren`。建祿與月刃依祿位、陽刃位立格，不依本氣十神；填 `null` 可避免戊巳、己午、戊午的本氣印星被誤記為取格依據。
- 月劫格（陰干 4 組與土日主無透無會 4 組）：`hidden_stem` 為本氣、`qi_position = benqi`、`ten_god = jiecai`、`lu_ren_jie_position = jie`；`transparent_positions` 照實記錄該本氣劫財在年、月、時干的透出柱位。
- 雜氣格：只保留 `month_branch`，其餘為 `null`／`[]`；具體依據全放 `zaqi_candidates`。
- 中氣、餘氣並透：`hidden_stem`、`qi_position`、`ten_god` 為 `null`（契約為單值）；`transparent_positions` 列兩干的所有透出柱位（依年、月、時序，2 至 3 柱）；`names` 依當前 `hidden_stem_order` 排序，中氣在前、餘氣在後。
- `JI_SI_ZHENGYIN` 只在己日巳月實際走本氣丙正印格時附上（丙透、三干皆不透、或僅戊劫財透而回退正印格）；丙不透而庚透改取傷官格時不附。

### 2.17 `ZaqiCandidate`（雜氣格候選，FR-026）

`hidden_stem`、`qi_position`、`ten_god`、`geju_name`（`GejuName \| null`，比劫為 null）、`material_undefined_name`（bool）、`grounds: [{kind: "transparent" | "meeting", positions: [PillarPosition], meeting_type: BRANCH_THREE_HARMONY | BRANCH_THREE_MEETING | null, meeting_branches: [int]}]`、`is_provisional`（月支本氣暫定候選）、`confidence`（`normal` \| `low`；暫定候選為 `low`）。不輸出候選分、不選主格（FR-026）。

雜氣月本氣為比肩（戊辰、戊戌、己丑、己未）且只有本氣本身透干、無其他透會時（2026-12-21 裁決）：不另增第二筆同藏干候選，而把該筆標為 `is_provisional = true`、`confidence = low`、`geju_name = null`、`material_undefined_name = true`，並保留原本的透干 `grounds`（不清空）。同一藏干在 `zaqi_candidates` 中至多出現一次。

### 2.18 `CongEvaluation`（從格判定，FR-027）

| 欄位 | 型別 | null | 說明 |
|---|---|---|---|
| `cong_type` | `CongType` | 否 | |
| `followed_element` | `int` | 否 | |
| `label` | `CongLabel` | 否 | 只限三值 |
| `main_status` | `MainStatus` | 否 | |
| `rank` | `int`（1–3） | 否 | 依 E 排序的位次（同分依木火土金水）；不代表主次 |
| `parallel_followers` | `[{element, cong_type, e: number, percent: number}]` | 否 | 只在 `main_status = main` 時列其餘並列行（可多於一行）；其他情形為空 |
| `evidence_values` | `CongEvidenceValues` | 否 | 見下 |
| `gates` | `{a, b, c, d, e, f, g}`，各為 `GateResult` | 否 | |
| `is_yin_stem_following_trend` | `bool \| null` | 是 | 陰干從勢（陰干、所從成局、所從透年月時干）三項皆成立；不可判定時 null |
| `regular_alternative` | `{names: [GejuName], zaqi: bool}` | 否 | 正格備選：保留月令格局名稱或雜氣候選（FR-027 不變條件） |
| `is_partial` | `bool` | 否 | 有閘門不可判定 |
| `label_ceiling_applied` | `bool` | 否 | 因不可判定閘門把標籤上限壓到「假從候選」 |
| `label_codes` | `[GATE_EVIDENCE, CANDIDATE_NOT_CONCLUSION]` | 否 | |

`CongEvidenceValues`（閘門證據值，`MUST NOT` 以旺衰名稱輸出，FR-046）：

| 欄位 | 型別 | 說明 |
|---|---|---|
| `f` | `{value: number, items: [{position, stem, qi_position, weight}]}` | 年、日、時三支同我與生我藏干 w；墓庫支本氣照計；只一筆盤面原值 |
| `e` | `[{element, value: number, stem_count: int, hidden_weight: number}] × 5` | 五行分 E |
| `followed_percent` | `{percent, numerator, denominator}` | 所從占比（FR-015 尺度） |
| `support_percent` | `{percent, numerator, denominator}` | 扶助占比（同我＋生我） |
| `is_followed_max` | `bool` | 所從五行為全盤最大 |
| `raw_yinbi_roots` | `[YinbiRoot]` | 原始印比透根，恆輸出 |
| `after_combination_yinbi_roots` | `[YinbiRoot] \| null` | 只在某筆驗證為 `transformation_success` 時有值 |
| `effective_yinbi_roots` | `{source: YinbiRootSource, roots: [YinbiRoot]}` | 閘門 (d) 採用值與來源 |
| `yinbi_validations` | `[YinbiCombinationValidation]` | 0 至多筆 |
| `sanhe_sanhui` | `[{type, branches, positions, element, is_complete: bool, is_formed_10_3: bool}]` | 第 (2) 步：三支俱全的局與素材 §10.3 成局判定 |

`YinbiRoot`：`element`、`ten_god_group`（`same` \| `resource`）、`stems: [{stem, position}]`、`root_weight: number`（四支含月支藏干 w 合計）、`root_items: [{position, stem, qi_position, weight}]`。

`GateResult`：`state`（`GateState`）、`values`（該閘門比較所用數值，如 `{f: 0.8, threshold: 1.0}`）、`note_codes`（如 `YIN_STEM_TREND_THRESHOLD`）。

從格閘門的判定細節（2026-12-21 裁決）：

- 閘門 (f) 所從五行為最大時含同分（`≥`）；窮舉 518,400 盤計票 480,729／23,703／13,968 只在此讀法下吻合（改為嚴格 `>` 會偏移為 480,729／23,722／13,949）。
- `label_ceiling_applied`：至少一項閘門為 `undeterminable`，且無任何閘門為 `fail`（從格亦非 F > 1.0）時為 `true`；其餘情形為 `false`。化氣同此。
- `GateResult.values` 鍵名（`passed`／`fail` 時；不可判定閘門省略無法計算的鍵或輸出 `{}`，不得填 `null`，契約不允許；數值一律為 JSON number）：

| 閘門 | `values` 鍵 |
|---|---|
| (a) | `benqi_root_count`、`lu_ren_root_count` |
| (b) | `month_benqi_element`、`is_wang`、`is_xiang`、`complete_ju` |
| (c) | `transparent_count`、`complete_ju` |
| (d) | `max_root_weight`、`threshold`、`source` |
| (e) | `e`、`threshold` |
| (f) | `followed_percent`、`support_percent`、`is_followed_max`、`percent_threshold`、`support_multiplier` |
| (g) | `f`、`threshold`（陰干從勢時 `note_codes` 附 `YIN_STEM_TREND_THRESHOLD`） |

部分命盤的判定口徑（2026-12-22 裁決；從格、化氣與印比合化驗證共用）：

- 缺少的柱只會讓透干、根、F、E 增加，所以已知的柱已足以決定的閘門與條件照判 `pass` 或 `fail`，其餘標 `undeterminable`。`MUST NOT` 列舉或假設缺少的柱（FR-037）。占比會雙向變動，閘門 (f) 在部分命盤一律 `undeterminable`。
- 成局：每缺一柱至多補一支。某五行的每一個三合、三會局所缺的支數都多於缺柱數時，該五行不可能成局，一律以「未成局」判定。適用所有用到成局的地方：從格 (b)、(c)、(g)（`is_yin_stem_following_trend` 為 `false`）、化氣 (2)、印比合化 (2)。
- 閘門 (d)：原始印比透根 ≥0.5 時判 `fail`。例外是該透根仍可能因年月干合化成功而移走，此時標 `undeterminable`：年月干五合（含印比干）的 `pairing_grade` 為 `undeterminable`，且化神五行既非同我也非生我；年柱不可判定時，年月干是否相合未知，同此處理。
- 證據值（E、F、根、`sanhe_sanhui` 等）只以已知的柱計算（FR-037），補上缺柱後可能改變；判定以閘門與條件的狀態為準。
- 標籤是上限而不是結論。頁面 `MUST` 依 `is_partial` 標明上限，不得只看 `label_ceiling_applied`：另有閘門 `fail` 時後者為 `false`，標籤仍只是上限。

### 2.19 `YinbiCombinationValidation`（印比合化驗證紀錄，FR-027）

| 欄位 | 型別 | 說明 |
|---|---|---|
| `stems` | `[{stem, position, is_yinbi: bool}] × 2` | 年、月、時三干之間、至少一干為印比的五合 |
| `hua_element` | `int` | 化神五行 |
| `conditions` | `[{code: YinbiCondition, state: GateState, value: number \| null, threshold: number \| null, source: ConditionSource, sub_items: [{code, state}]}]` | 七條（c1–c4、c5a、c5b、c6、c7）全列 |
| `yinbi_stem_strong_roots` | `[{position, branch, kind: StrongRootKind}]` | 只查印比干；印比干五行即化神時 `c5a` 為 `not_checked`、本清單為空 |
| `counterpart_root_state` | `not_checked` | 對方合干的根固定不檢驗（素材 2.4.3） |
| `hua_root_weight` | `number` | 化神五行四支 w 合計 |
| `hua_e` | `number` | 化神 E |
| `pairing_grade` | `PairingGrade` | 證據欄位，不是判定標籤，不寫入干支關係 |
| `rule_code` | `str` | |

只供閘門 (d) 使用；`MUST NOT` 改變任何盤面欄位（FR-027 不變條件；US6 情境 14）。

### 2.20 `HuaqiEvaluation`（化氣判定，FR-027）

`day_stem`、`partner: {stem, position}`、`hua_element`、`label`（`HuaqiLabel`）、`gates`（`{1, 2, 3, 4, 5a, 5b, 6, 7}`，各為 `GateResult`；`7` 的子項 `7_root_not_disturbed`、`7_counterpart_root` 恆為 `not_checked`）、`values`（`{hua_root_weight, dm_same_element_weight, hua_e}`）、`regular_alternative`、`is_partial`、`label_ceiling_applied`、`label_codes`。不改寫干支關係紀錄的成化狀態（FR-018）。

化氣閘門的判定細節（2026-12-21 裁決）：

- 閘門 2「成局」採素材 §10.3（三支俱全，且化神得令或透干），與印比合化第 (2) 條同一口徑。
- 閘門 5a 的祿刃根只看年、日、時三支（同從格閘門 (a) 的祿刃定義，spec 化氣 (5a)）。
- 閘門 7：月干與時干都與日干五合為爭合；合干為月干且年干與日干相同為妒合；兩者皆未通過。
- `label_ceiling_applied` 與部分命盤的判定口徑同 §2.18。
- 年柱或時柱不可判定時，本清單只含已知天干的判定，並以 `/geju/huaqi_evaluations` 列入 `undetermined_fields`（§0.2；2026-12-22 裁決）。
- `GateResult.values` 鍵名（不可判定時同 §2.18 規則）：

| 閘門 | `values` 鍵 |
|---|---|
| 1 | `partner_position` |
| 2 | `month_branch`、`in_hua_months`、`formed_ju` |
| 3 | `inducing_count` |
| 4 | `hua_root_weight`、`threshold` |
| 5a | `dm_same_element_weight`、`threshold`、`lu_ren_root_count` |
| 5b | `hua_e`、`threshold` |
| 6 | `controlling_count` |
| 7 | `7_root_not_disturbed`、`7_counterpart_root`（值皆為 `"not_checked"`，同時列於 `note_codes`） |

### 2.21 `DayunTimeline`（大運時間軸，FR-028–FR-032、FR-039）

| 欄位 | 型別 | null | 說明 |
|---|---|---|---|
| `direction` | `DayunDirection` | 否 | |
| `direction_basis` | `{year_stem, year_stem_yin_yang, gender, year_boundary}` | 否 | FR-028、FR-044 |
| `qiyun` | `QiyunDetail` | 否 | |
| `childhood` | `ChildhoodRow` | 否 | |
| `steps` | `[DayunStep] × 10` | 否 | 資料恆 10 步（顯示步數屬頁面偏好） |
| `end_boundary` | `LocalDateTimeRange` | 否 | 第 10 步結束界＝第 1 步交運加 100 年 |

`QiyunDetail`：

| 欄位 | 型別 | 說明 |
|---|---|---|
| `jie_code` | 001 `SolarTermCode` | 依據的「節」 |
| `jie_instant_utc` | 絕對時刻 | 四捨五入到分鐘的對外值 |
| `seconds_diff` | `IntRange` | 先用含秒 UTC 判定目標節，取出生時刻與目標節對外時刻的非負秒差 S（FR-029） |
| `minutes_diff` | `IntRange` | 分鐘法 `(S + 30) // 60`，時辰法顯示 `S // 60`，折算直接取 `S // 7200`。均不得回頭改變目標節。 |
| `conversion` | `QiyunConversion` | |
| `interval` | `{earliest: YMDH, latest: YMDH, is_unique}` | `YMDH = {years, months, days, hours}` |
| `first_jiaoyun` | `LocalDateTimeRange` | 第 1 步交運時刻 |
| `age_label` | `{earliest: {years, months, days}, latest: {...}, is_unique}` | 精確實歲「X 歲 Y 個月 Z 天」 |
| `virtual_age` | `{earliest: int, latest: int, is_unique, note_code: VIRTUAL_AGE_BY_GREGORIAN_YEAR}` | 虛歲＝交運西元年−出生西元年＋1（出生西元年依 §0：`clock_local`） |
| `shorthand_label` | `{years: IntRange, note_code: WHOLE_YEAR_SHORTHAND}` \| `null` | 只在 `qiyun_display = with_whole_year_shorthand` 時提供。逐分鐘以滿整天 `S // 86400` 依 FR-031 取簡法虛歲，不能用來決定交運日期。 |
| `evidence` | `BaziEvidence` | 節、時間差、折算法 |

窗口內 `jie_code` 不唯一屬候選命盤情形（每張候選各自計算），因此單張命盤內恆唯一。

`LocalDateTimeRange`：`{earliest: LocalDateTime, latest: LocalDateTime, is_unique: bool}`。

- `IntRange` 與 `YMDRange` 採 §0 的三欄區間，界值分別為整數及 `{years, months, days}`（依年月日順序比較）。`RealAgeSpan` 為 `{start: YMDRange, end: YMDRange}`，`IntegerSpan` 為 `{start: IntRange, end: IntRange}`。
- `ChildhoodRow`（童限，FR-032）含 `ganzhi_code: CHILDHOOD`、`real_age: RealAgeSpan`（起點恆為零歲，終界為起運實歲）、`virtual_age_range: IntegerSpan`（起點恆為 1）、`year_range: IntegerSpan`、`start_date`（出生當地日期，依 §0 取 `clock_local` 的鐘面日期；不採 `judgment_date`，因等級 C 的夏令時間窗口下 `judgment_date` 可能不可判定，而 `start_date` 必填）、`end`（第一步交運時刻區間）。不含喜忌方向；小運另見 §2.35。
- 童限和正式大運的時間歸屬均含起點、不含終界。年份和虛歲分別標出兩個界點所在的西元年及該年減出生西元年加 1。終界標籤不代表該年全年歸屬，元旦終界及不確定區段依 FR-034 裁切。前端只渲染後端給出的各界。

### 2.22 `DayunStep`（大運步，FR-032）

| 欄位 | 型別 | null | 說明 |
|---|---|---|---|
| `step` | `int`（1–10） | 否 | |
| `ganzhi` | 001 `GanZhi` | 否 | 自月柱依方向逐步 ±1（001 `ganzhi_offset`，FR-033） |
| `stem_ten_god` | `TenGod` | 是（日主不可判定時） | 日主不可判定（`DAY_PILLAR_UNDETERMINED`）時為 null，並列入 `undetermined_fields`；同步驟的 `ganzhi`、年齡、年份、交運與事件照常回傳（FR-038） |
| `hidden_stems` | `[HiddenStem]` | 否 | 含十神（日主不可判定時各筆 `ten_god` 為 null） |
| `real_age` | `RealAgeSpan` | 否 | 各分鐘的起運實歲分別加 10(k−1) 年與 10k 年，逐端取界。第十步終界直接加 100 年。 |
| `virtual_age_range` | `IntegerSpan` | 否 | 起點及終界的虛歲 |
| `year_range` | `IntegerSpan` | 否 | 起點及終界的西元年 |
| `jiaoyun` | `LocalDateTimeRange` | 否 | 第 k 步＝第 1 步加 10(k−1) 年（不逐步累加） |
| `events` | `[DayunEvent]` | 否 | 與原局的合、沖、刑、害、破、行運伏吟、反吟、拱合填實、補成三合三會 |

`DayunEvent`：`type`（`EventType`）、`members`、`target: {kind: natal_pillar, position}`、`upgrade_to`（拱合填實時）、`rule_code`。

大運×原局的事件類型以字面量白名單決定（2026-12-20 裁決；依據 §1.13 ＋ spec FR-032／本節）：§1.6 的關係類型（合、沖、刑、害、破，含三刑整組；與流年×原局相同，含生半合、墓半合、自刑），加上 `COMPLETES_THREE_HARMONY`、`COMPLETES_THREE_MEETING`、`ARCH_FILLED`、`XINGYUN_FUYIN`、`FANYIN`。天剋地沖兩型（`SUI_KE_RI`、`RI_KE_SUI`）與 `SUIYUN_BINGLIN` 不列。兩柱事件的柱位讀法見 §1.14。

### 2.23 `LiunianEntry`、`LiunianSegment`、`LiunianEvent`（流年，FR-034–FR-036）

`LiunianEntry`：

| 欄位 | 型別 | 說明 |
|---|---|---|
| `year` | `int` | 西元年 |
| `ganzhi` | 001 `GanZhi` | `year_ganzhi(year)`（立春界；FR-034） |
| `stem_ten_god` | `TenGod` \| `null` | 日主不可判定（`DAY_PILLAR_UNDETERMINED`）時為 null，並列入 `undetermined_fields`；`ganzhi`、虛歲、分段與事件照常回傳（FR-038） |
| `hidden_stem_ten_gods` | `[HiddenStem]` | 日主不可判定時各筆 `ten_god` 為 null |
| `virtual_age` | `int` | 西元年−出生西元年＋1（出生西元年依 §0：`clock_local`） |
| `is_change_year` | `bool` | 第 1–10 步任一交運界 `[L, U]` 觸及本年時為 `true`；第 10 步結束界不算換運 |
| `segments` | `[LiunianSegment]` | 依時間排序、無重疊或缺口；可為空（結束界恰為元旦時） |
| `natal_events` | `[LiunianEvent]` | 與原局的事件，整年只列一次 |

`LiunianSegment`：

| 欄位 | 型別 | null | 說明 |
|---|---|---|---|
| `start`、`end` | `LocalDateTime` | 否 | `[start, end)`；以本年元旦至次年元旦裁切 |
| `status` | `SegmentStatus` | 否 | |
| `boundary` | `{kind: BoundaryKind, step: int \| null}` | 是 | 未定段所屬的界限 |
| `undetermined_reason` | `UndeterminedReason` | 是 | 未定段為 `JIAOYUN_INSTANT_NOT_UNIQUE` 或 `DAYUN_END_NOT_UNIQUE` |
| `attributions` | `[{condition: SegmentCondition \| null, attribution: {kind: AttributionKind, step: int \| null}, dayun_events: [LiunianEvent]}]` | 否 | 確定段 1 筆（`condition = null`）；未定段 2 筆（`not_yet_changed`、`already_changed`）。童限與超出範圍的 `dayun_events` 為空 |

`LiunianEvent`：`type`（`EventType`）、`members`、`target: {kind: EventTargetKind, position | step}`、`upgrade_to`、`rule_code`。未定段內的大運事件只出現在對應 `attributions[*]` 之下，`MUST NOT` 列為全年確定事件（FR-035）。

流年×當步大運（`dayun_events`）只比對 FR-035 字面所列（2026-12-20 裁決）：`SUIYUN_BINGLIN`、天干五合、天干相沖、地支六合、六沖、六害、三刑（三刑兩兩與子卯刑）、六破、`FANYIN`。不列生半合、墓半合、自刑；以流年×大運專用的字面量對照表實作，不與原局偵測共用。流年×原局（`natal_events`）依 FR-035 第一點全列。兩柱事件的柱位讀法見 §1.14。

全年歸屬不唯一時，年層級沒有單一大運欄位（FR-034 分段）。

流年起年（2026-12-21 裁決，FR-034；research R-09）：讀 001 的 `year_pillar_by_boundary.lichun`，在出生鐘面年 ±1 年內找 `year_ganzhi` 相同的西元年，即出生所屬的立春年；八字層不重算立春。虛歲的出生年沿用 H-5（`clock_local` 的西元年），因此立春前出生者首筆流年的 `virtual_age` 可為 0。候選命盤（T143）改由 `candidate.year_pillar_by_boundary.lichun` 傳入同一規則。

### 2.24 `ChartCandidate`（候選命盤，FR-039）

`condition`（001 `CandidateCondition`：`before_transition` \| `after_transition`）、`transition`（`ChartCandidateTransition`，見下表）、`chart`（`BaziChart`，以該候選的四柱完整計算，交運界限與流年分段依該候選的實際窗口分鐘集合）。

`ChartCandidateTransition`（分歧「節」與交接時刻；後兩欄為專案負責人 2026-12-23 核准增補，CODE-001）：

| 欄位 | 型別 | null | 說明 |
|---|---|---|---|
| `term_code` | 001 `SolarTermCode` | 否 | 同 001 `SolarTermTransition` |
| `instant_utc` | `InstantUtc` | 否 | 同 001 `SolarTermTransition` |
| `clock_local` | `str` | 否 | 交接當下出生地鐘錶的讀數，含偏移，格式同 001 `NormalizedMoment.clock_local`，例：`1993-04-04T14:37:00-04:00` |
| `utc_offset` | `UtcOffset` | 否 | 交接當下生效的總偏移（含 DST），例：`-04:00` |

- `calendar.moment.utc_offset` 只代表窗口起點（001 data-model §2.3）。當日時鐘有調整時，它不一定是交接當下的偏移，`MUST NOT` 用來換算交接時刻。
- 偏移取自 `CalendarService.moment_instants`：窗口內不晚於交接時刻的最後一個真實分鐘，其鐘面讀數與 UTC 時刻之差。八字層不自行查時區。
- 001 的 `SolarTermTransition`（`calendar.candidates[*].transition`）與 001 HTTP 契約不變。

### 2.25 `UndeterminedField`（FR-037–FR-039）

`path`（JSON Pointer，相對於所屬 `BaziChart`；列入範圍見 §0.2，同一 `path` 至多一筆）、`reason`（`UndeterminedReason`）、`upstream_code`（001 `LimitationCode \| null`）。

`upstream_code` 的取法（2026-12-22 裁決）：

- 柱：依 001 `limitations` 的次序，取第一筆 `affected_fields` 含該柱者。略過只作提醒的 `LATE_ZI_ADVANCE_POSSIBLE`；候選命盤內另略過已由候選年月柱解決的 `TRANSITION_WITHIN_WINDOW`。
- 由柱引起的欄位沿用該柱的代碼。大運與流年因方向不可判定而為 `null` 時，沿用年柱的代碼。
- 交運時刻或第 10 步結束界不唯一（`JIAOYUN_INSTANT_NOT_UNIQUE`、`DAYUN_END_NOT_UNIQUE`）：等級 B 為 `MINUTE_UNKNOWN`，等級 C、D 為 `HOUR_UNKNOWN`。
- `JIE_UNDETERMINED`、`LICHUN_YEAR_UNDETERMINED` 沒有對應的 001 代碼，為 `null`。
- `ZHONGQI_WITHIN_WINDOW`、`COMMANDER_BOUNDARY_WITHIN_WINDOW`：等級 B 為 `MINUTE_UNKNOWN`，等級 C、D 為 `HOUR_UNKNOWN`。命宮、身宮的 `ZHONGQI_WITHIN_WINDOW` 只發生在等級 B。

### 2.26 `BoundaryFlagExtension`（邊界旗標延伸，FR-005；2026-12-20 定案，research R-22）

`code`（001 `BoundaryFlagCode`）、`bazi_affected_fields`（JSON Pointer 清單，RFC 6901，相對於所屬 `BaziChart`）。曆法層原旗標仍在 `calendar.boundary_flags`，不改寫；001 `limitations` 原樣保留在 `calendar.limitations`，`MUST NOT` 轉成旗標或旗標延伸。

本節取代先前的兩個舉例；原例不完整（`NEAR_JIE_TRANSITION` 漏通根、十神計數、空亡、關係、伏吟、神煞與起運時間軸，`YEAR_BOUNDARY_DIFFERS` 漏整盤結構與流年），以下列規則為準。

#### 2.26.1 語意與計算式

- `bazi_affected_fields` 列出：在該旗標所指的曆法邊界或流派差異下，**計算上依賴**該旗標 `affected_fields` 所列曆法欄位（直接或間接）的八字欄位。
  - 上游欄位是否改變，只以 001 的 `affected_fields` 為準；八字層 `MUST NOT` 重建反事實命盤、比對整盤差異，或判斷下游值是否恰好相同。
  - 經由大運方向的間接依賴一律列入，不以年干陰陽是否實際翻轉為條件。
- 計算式（每個旗標各自計算，`MUST NOT` 混入同盤其他旗標）：

  ```text
  extension(flag) = canonical_order(prune(subsume(⋃ deps(field, ctx) for field in flag.affected_fields)))
  ```

  - `deps(field, ctx)`：§2.26.4 的對照表。`ctx` 只含 001 結果欄位 `settings_applied.year_boundary` 與 `data_quality_grade`；`MUST NOT` 依旗標名稱分支。相同欄位在相同 `ctx` 下的依賴恆相同。
  - `subsume`：§2.26.5 父子吸收。
  - `prune`：§2.26.6 可解析規則。
  - `canonical_order`：§2.26.2 的編號次序。
- 每個 `calendar.boundary_flags[i]` 恰對應一筆 `boundary_flag_extensions[i]`，代碼與次序相同；清單可為空（§2.26.7）。
- 與 `undetermined_fields`（§2.25）正交：前者表達「此旗標的上游欄位 → 依賴欄位」，後者表達「此值為 null 及原因」；兩者不互相推導，同一 pointer 可同時出現在兩處。

#### 2.26.2 封閉 pointer 詞彙與固定次序（46 項）

`bazi_affected_fields` 的每一項 `MUST` 屬於下列詞彙，依編號遞增排列、不重複。次序取自 §2.5／openapi `BaziChart` 欄位順序，柱依年、月、日、時，柱內依 §2.7 欄位順序（`in_void` 內 `day_xun` 先於 `year_xun`），`dayun` 內依 §2.21 欄位順序。`MUST NOT` 使用萬用字元、陣列索引或 JSONPath。

| # | pointer | # | pointer |
|---|---|---|---|
| 1 | `/pillars/year` | 20 | `/pillars/hour/growth_stage_evidence` |
| 2 | `/pillars/year/stem_ten_god` | 21 | `/pillars/hour/in_void/day_xun` |
| 3 | `/pillars/year/hidden_stems` | 22 | `/pillars/hour/in_void/year_xun` |
| 4 | `/pillars/year/growth_stage` | 23 | `/day_master` |
| 5 | `/pillars/year/growth_stage_evidence` | 24 | `/day_master_roots` |
| 6 | `/pillars/year/in_void/day_xun` | 25 | `/ten_god_counts` |
| 7 | `/pillars/month` | 26 | `/five_element_distribution` |
| 8 | `/pillars/month/stem_ten_god` | 27 | `/void` |
| 9 | `/pillars/month/hidden_stems` | 28 | `/relations` |
| 10 | `/pillars/month/growth_stage` | 29 | `/fuyin_marks` |
| 11 | `/pillars/month/growth_stage_evidence` | 30 | `/shensha` |
| 12 | `/pillars/month/in_void/day_xun` | 31 | `/geju` |
| 13 | `/pillars/month/in_void/year_xun` | 32 | `/dayun/direction` |
| 14 | `/pillars/day` | 33 | `/dayun/direction_basis` |
| 15 | `/pillars/day/in_void/year_xun` | 34 | `/dayun/qiyun` |
| 16 | `/pillars/hour` | 35 | `/dayun/childhood` |
| 17 | `/pillars/hour/stem_ten_god` | 36 | `/dayun/steps` |
| 18 | `/pillars/hour/hidden_stems` | 37 | `/dayun/end_boundary` |
| 19 | `/pillars/hour/growth_stage` | 38 | `/liunian` |
| 39 | `/auxiliary_pillars/tai_yuan` | 40 | `/auxiliary_pillars/tai_xi` |
| 41 | `/auxiliary_pillars/palaces` | 42 | `/zodiac_branch` |
| 43 | `/sun_signs` | 44 | `/seasonal_states` |
| 45 | `/month_commander` | 46 | `/xiaoyun` |

刻意不列入詞彙的路徑與理由：
- 裸 `/pillars`、裸 `/dayun`：會吸收 `/dayun/direction` 等子路徑，讓「只換月柱」看起來像方向也可能改變。
- `/pillars/year/in_void/year_xun`、`/pillars/day/{stem_ten_god,hidden_stems,growth_stage,…}`、各柱 `ganzhi`、`nayin`、五行、陰陽，以及 `own_growth_stage`、`pillar_void`：只依本柱干支（日柱固定標 `day_master`），由柱 pointer 涵蓋。
- `/void/day_xun`、`/void/year_xun`：任一柱改變都同時影響兩者（旬本身或 `hit_positions`），只用 `/void`。
- `/dayun/steps`、`/liunian` 只用陣列級：表示「清單中至少一筆的某些欄位可能受影響」，不指出哪幾筆（流年起年改變時索引會整體位移）；內部子面向見 §2.26.3 末表，只作文件說明。

#### 2.26.3 依賴總表（八字 pointer × 上游依賴）

記號：O＝有計算依賴；－＝經確認無依賴；⊂＝有依賴但由祖先 pointer 涵蓋（輸出只列祖先）。欄位代號：**Y** 採用年柱（`year_pillar`）、**M** 月柱、**D** 日柱、**H** 時柱、**J** 節區間（`jie_interval`）、**L** 立春年（`is_after_lichun`、`year_pillar_by_boundary.lichun`）。

| Pointer | Y | M | D | H | J | L | 依據 |
|---|---|---|---|---|---|---|---|
| `/pillars/year` | O | － | （子路徑） | － | － | － | FR-007、FR-011；素材 §6.3、§6.8 |
| `/pillars/year/{stem_ten_god,hidden_stems,growth_stage,growth_stage_evidence}` | ⊂ | － | O | － | － | － | FR-007～FR-010（以日主查）；素材 §7.1、§9 |
| `/pillars/year/in_void/day_xun` | ⊂ | － | O | － | － | － | FR-012；素材 §11.3 |
| `/pillars/month` | － | O | （子路徑） | － | － | － | FR-003、FR-007；素材 §6.4 |
| `/pillars/month/{stem_ten_god,hidden_stems,growth_stage,growth_stage_evidence}` | － | ⊂ | O | － | － | － | FR-007～FR-010 |
| `/pillars/month/in_void/day_xun` | － | ⊂ | O | － | － | － | FR-012 |
| `/pillars/month/in_void/year_xun` | O | ⊂ | － | － | － | － | FR-012 |
| `/pillars/day` | － | － | O | － | － | － | FR-006、FR-007；素材 §6.5 |
| `/pillars/day/in_void/year_xun` | O | － | ⊂ | － | － | － | FR-012 |
| `/pillars/hour` | － | － | （子路徑） | O | － | － | FR-007；素材 §6.6 |
| `/pillars/hour/{stem_ten_god,hidden_stems,growth_stage,growth_stage_evidence}` | － | － | O | ⊂ | － | － | FR-007～FR-010 |
| `/pillars/hour/in_void/day_xun` | － | － | O | ⊂ | － | － | FR-012 |
| `/pillars/hour/in_void/year_xun` | O | － | － | ⊂ | － | － | FR-012 |
| `/day_master` | － | － | O | － | － | － | FR-006 |
| `/day_master_roots` | O | O | O | O | － | － | FR-013；素材 §7.2 |
| `/ten_god_counts` | O | O | O | O | － | － | FR-014；素材 §4.1、§7.2 |
| `/five_element_distribution` | O | O | O | O | － | － | FR-015；素材 §12.2 |
| `/void` | O | O | O | O | － | － | FR-012；§2.11 |
| `/relations` | O | O | O | O | － | － | FR-016 |
| `/fuyin_marks` | O | O | O | O | － | － | FR-017 |
| `/shensha` | O | O | O | O | － | － | FR-019～FR-023 |
| `/geju` | O | O | O | O | － | － | FR-025～FR-027 |
| `/dayun/direction` | O | － | － | － | － | － | FR-028；素材 §15.1 |
| `/dayun/direction_basis` | O | － | － | － | － | － | FR-028、FR-044 |
| `/dayun/qiyun` | O（經方向） | － | － | － | O | － | FR-029；R-07 #2；素材 §15.2 |
| `/dayun/childhood` | O（經方向） | － | － | － | O | － | FR-032 |
| `/dayun/steps` | O | O | O | O | O | － | FR-032、FR-033；素材 §15.1、§15.2 |
| `/dayun/end_boundary` | O（經方向） | － | － | － | O | － | FR-034；§2.21 |
| `/liunian` | O | O | O | O | O | O | FR-034、FR-035；R-09；素材 §15.4 |

`/dayun/steps` 與 `/liunian` 的內部子面向（說明用，不另立 pointer）：

| 子面向 | 依賴 |
|---|---|
| 大運步 `ganzhi` | M；Y（方向） |
| 大運步 `stem_ten_god`、`hidden_stems[].ten_god` | D；並隨干支依 M、Y |
| 大運步 `real_age`、`virtual_age_range`、`year_range`、`jiaoyun` | J；Y（方向） |
| 大運步 `events` | Y、M、D、H（原局）；並隨干支依 M、Y |
| 流年起年 | L（FR-034「出生絕對時刻所屬的立春年」） |
| 流年迄年、`is_change_year`、`segments` 與歸屬 | J；Y（方向）。M 不影響分段與步序 |
| 流年 `ganzhi` | 無（`year_ganzhi(西元年)`） |
| 流年 `stem_ten_god`、`hidden_stem_ten_gods` | D |
| 流年 `virtual_age` | 出生西元年（§0，`clock_local`），不依任何旗標欄位 |
| `segments[*].attributions[*].dayun_events` | M、Y（大運干支）；J、Y（分段） |
| 流年 `natal_events` | Y、M、D、H |

第十六輪新增（research R-23）：

| Pointer | Y | M | D | H | J | L | 依據 |
|---|---|---|---|---|---|---|---|
| `/auxiliary_pillars/tai_yuan` | － | O | － | － | － | － | FR-070；素材 §6.9 |
| `/auxiliary_pillars/tai_xi` | － | － | O | － | － | － | FR-070；素材 §6.9 |
| `/auxiliary_pillars/palaces` | － | － | － | O | － | O | FR-071。時支、立春界定的年干。M、J 標「－」：Q 在節交接兩側恆等，見 R-23。只指干支；`basis` 內的中氣會換成下一個，屬證據，不列為受影響欄位 |

第十八輪新增（research R-33～R-36）：

| Pointer | Y | M | D | H | J | L | 依據 |
|---|---|---|---|---|---|---|---|
| `/zodiac_branch` | － | － | － | － | － | O | FR-079。恆用立春年，不依採用年柱 |
| `/sun_signs` | － | － | － | － | － | － | FR-079。只依絕對時刻與中氣；節交接兩側恆等，理由同 `palaces`。窗口的 DST 會改變絕對時刻，見 §2.26.4 |
| `/seasonal_states` | － | O | － | － | － | － | FR-080 |
| `/month_commander` | － | O | － | － | O | － | FR-081 |
| `/xiaoyun` | O（經方向） | － | O（十神） | O | O（列到哪一年） | － | FR-082 |

`own_growth_stage` 只依本柱干支，由柱 pointer 涵蓋，不另列。

#### 2.26.4 具名依賴集合與 `deps(field, ctx)`

具名集合（實作與文件以集合名稱引用；括號內為項數）：

```text
Y = /pillars/year, /pillars/month/in_void/year_xun, /pillars/day/in_void/year_xun,
    /pillars/hour/in_void/year_xun, /day_master_roots, /ten_god_counts,
    /five_element_distribution, /void, /relations, /fuyin_marks, /shensha, /geju,
    /dayun/direction, /dayun/direction_basis, /dayun/qiyun, /dayun/childhood,
    /dayun/steps, /dayun/end_boundary, /liunian, /xiaoyun                          (20)
M = /pillars/month, /day_master_roots, /ten_god_counts, /five_element_distribution,
    /void, /relations, /fuyin_marks, /shensha, /geju, /dayun/steps, /liunian,
    /auxiliary_pillars/tai_yuan, /seasonal_states, /month_commander                (14)
D = /pillars/{year,month,hour}/{stem_ten_god, hidden_stems, growth_stage,
    growth_stage_evidence, in_void/day_xun}, /pillars/day, /day_master,
    /day_master_roots, /ten_god_counts, /five_element_distribution, /void,
    /relations, /fuyin_marks, /shensha, /geju, /dayun/steps, /liunian,
    /auxiliary_pillars/tai_xi, /xiaoyun                                            (29)
H = /pillars/hour, /day_master_roots, /ten_god_counts, /five_element_distribution,
    /void, /relations, /fuyin_marks, /shensha, /geju, /dayun/steps, /liunian,
    /auxiliary_pillars/palaces, /xiaoyun                                           (13)
J = /dayun/qiyun, /dayun/childhood, /dayun/steps, /dayun/end_boundary, /liunian,
    /month_commander, /xiaoyun                                                      (7)
L = /liunian, /auxiliary_pillars/palaces, /zodiac_branch                           (3)
```

`deps(field, ctx)`：001 出生時刻情境的全部 16 個 `affected_fields` 欄位（001 `flags.py`、`service.py` 現行輸出）：

| 001 欄位 | 分類 | `deps` | 依據 |
|---|---|---|---|
| `year_pillar` | 直接使用 | Y | FR-003、FR-028 |
| `month_pillar` | 直接使用 | M | FR-003 |
| `day_pillar` | 直接使用 | D | FR-006 |
| `hour_pillar` | 直接使用 | H | FR-007 |
| `jie_interval` | 直接使用（起運選節） | J | FR-029；R-07 #2 |
| `is_after_lichun` | 直接使用（流年起年） | L | FR-034；R-09 |
| `year_pillar_by_boundary.lichun` | 間接（同一立春年事實） | L | FR-034；R-22 |
| `year_pillar_by_boundary.lunar_new_year` | 只供顯示 | 空 | 不等於採用年柱；採用年柱改變時 001 另列 `year_pillar` |
| `shichen` | 只供顯示 | 空 | 八字效果經 `hour_pillar`／`day_pillar`，二者改變時 001 另列 |
| `judgment_date` | 只供顯示 | 空 | 日柱效果經 `day_pillar`；童限 `start_date` 與出生西元年採 `clock_local`（§0），不依判定日期 |
| `effective_date` | 只供顯示 | 空 | 同上 |
| `lunar_date_original`、`lunar_date_effective` | 只供顯示 | 空 | 八字用節氣曆，不用農曆月日（FR-003；`li-fa-he-xin.md` §3.1） |
| `moment.local_standard` | 事實類（DST，等級 A） | D ∪ H；`year_boundary = lunar_new_year` 時再 ∪ Y | 001 data-model §1.4「下游欄位皆由它推得」；`li-fa-he-xin.md` §8.7。不含 J：起運依絕對時刻（FR-029），交運以 `clock_local` 為錨（FR-030） |
| `moment.window_start_utc`、`moment.window_end_utc` | 事實類（DST，等級 B／C／D） | J ∪ D ∪ {`/sun_signs`}（第十八輪加）；`data_quality_grade = B` 時再 ∪ H；`year_boundary = lunar_new_year` 時再 ∪ Y | FR-039（逐分鐘起運、交運、分段）；001 data-model §2.3（窗口以標準時刻判定日期與時辰）；等級 C、D 時柱恆不可判定（001 `HOUR_UNKNOWN`），所以不加 H |

- 「空」代表**已確認沒有八字衍生依賴**，不代表未實作或未知。
- 不在上表的欄位，包括 001 公農曆互轉專用的 `lunar_date`、`lunar_year_info`，以及未來新增的欄位，`MUST` fail loud：拋出內部例外，經既有未處理例外路徑回 `API_INTERNAL_ERROR`（500），不新增錯誤碼。`MUST NOT` 靜默忽略、回空清單或保守地列整盤（research R-22）。測試端另以字面量欄位清單檢查完整性（tasks T053）。
- 001 限制說明的 `affected_fields`（如 `shichen.judgment_local`、`true_solar_time`、`moment`）不是旗標，不延伸。

#### 2.26.5 父子吸收

同一份清單 `MUST NOT` 同時含某 pointer 與它的祖先（以 `/` 分段的前綴）；祖先出現時省略其子路徑。詞彙中只有 `/pillars/<pos>` 是其他詞彙的祖先，所以吸收只發生在柱 pointer 與該柱子路徑之間。

#### 2.26.6 可解析規則（部分命盤）

- 祖先值為 `null` 的 pointer 不列：`/pillars/<pos>` 為 `null` 時去除 `/pillars/<pos>/…`；`dayun` 為 `null` 時去除全部 `/dayun/…`。詞彙中只有這兩類會被去除。
- 本身值為 `null` 但可解析的 pointer 照列，例如時柱不可判定時的 `/pillars/hour`、日柱不可判定時的 `/pillars/day`、`/day_master`、`liunian` 為 null 時的 `/liunian`。
- 此規則不會把非空清單削成空清單：Y、M、D、H、J、L 各至少含一個不可能被去除的頂層 pointer（例如 `/liunian`、`/ten_god_counts`）。
- `MUST NOT` 為了得到完整清單而補造時辰、日期、柱位、方向或交運界限。

#### 2.26.7 空清單語意

`[]` 只代表「旗標所列欄位經 §2.26.4 確認全部屬於『空』」。`MUST NOT` 用 `[]` 表示未實作、未知欄位、規格未定或略過。例：`LEAP_MONTH` 恆為 `[]`；`NEAR_SHICHEN_BOUNDARY` 只列 `shichen`、`judgment_date`、`lunar_date_original` 時為 `[]`。

#### 2.26.8 候選命盤

- `result_kind = candidates` 時，兩張 `ChartCandidate.chart` 各自帶 `boundary_flag_extensions`：依同一組頂層 `calendar.boundary_flags` 逐筆產生、次序相同；pointer 相對於該候選的 `BaziChart`，可解析性依各自實例判定。
- 001 對窗口只輸出頂層旗標（候選情形下不輸出 `YEAR_BOUNDARY_DIFFERS`）。八字層 `MUST NOT` 依候選子窗口重判 DST，`MUST NOT` 補出等級 A 才有的 `NEAR_JIE_TRANSITION` 或其他旗標。窗口跨節交接由 001 `TRANSITION_WITHIN_WINDOW` 限制說明與兩張候選表達，不產生旗標延伸。

#### 2.26.9 八種旗標的規則與範例

範例的 `affected_fields` 為 001 實際輸出（Asia/Taipei、預設設定，除非註明）；延伸以集合式表示，依 §2.26.2 次序展開，`n` 為項數。

| 旗標 | 001 可能列出的欄位 | 規則 |
|---|---|---|
| `NEAR_JIE_TRANSITION`（只在等級 A） | `jie_interval`、`month_pillar` 恆有；立春時另有 `is_after_lichun`、`year_pillar_by_boundary.lichun`；立春且採立春年界時另有 `year_pillar` | J ∪ M；有 L 類欄位時 ∪ L；有 `year_pillar` 時 ∪ Y |
| `NEAR_SHICHEN_BOUNDARY`（只在等級 A） | `shichen`、`year_pillar`（只在農曆年界）、`year_pillar_by_boundary.lunar_new_year`、`day_pillar`、`hour_pillar`、`judgment_date`、`effective_date`、`lunar_date_original`、`lunar_date_effective` 的非空子集合 | 只依實際欄位：`day_pillar`→D、`hour_pillar`→H、`year_pillar`→Y，其餘為空 |
| `LATE_ZI_HOUR`（等級 A；等級 B 唯一判定為晚子時） | `year_pillar`（只在農曆年界）、`year_pillar_by_boundary.lunar_new_year`、`day_pillar`、`hour_pillar`（只在 `follow_day_pillar`）、`effective_date`、`lunar_date_effective` | 同上。時柱干支不變時不列 `/pillars/hour`，時柱的日主相依子欄位由 D 帶入 |
| `YEAR_BOUNDARY_DIFFERS` | 恆為 `year_pillar` | Y。`MUST NOT` 加月柱或流年起年 |
| `TRUE_SOLAR_TIME_SENSITIVE`（只在等級 A 且有經度） | 同 `NEAR_SHICHEN_BOUNDARY` | 同 `NEAR_SHICHEN_BOUNDARY`；不加 J（真太陽時不改變絕對時刻，FR-029） |
| `DST_IN_EFFECT` | 等級 A：`moment.local_standard`；窗口：`moment.window_start_utc`、`moment.window_end_utc` | 見 §2.26.4 兩列；不依 DST 量、不由窗口起訖推算分鐘集合 |
| `LEAP_MONTH` | `lunar_date_original`、`lunar_date_effective`（非 null 的閏月日期） | 恆為 `[]` |
| `LOCAL_LUNAR_TABLE_MAY_DIFFER` | `lunar_date_original`、`lunar_date_effective`、`year_pillar_by_boundary.lunar_new_year`；農曆年界時另有 `year_pillar` | 有 `year_pillar` 時為 Y，否則 `[]` |

範例（n 為第十八輪的項數；第十六輪的項數等於 n 減去詞彙 42–46 的項目，第十五輪以前再減去 `/auxiliary_pillars` 開頭的項目）：

| # | 情境 | 001 `affected_fields` | 延伸 | n |
|---|---|---|---|---|
| E1 | 2024-03-05 10:22／10:23／10:24 驚蟄（`solar_terms.csv` 02:23Z） | `jie_interval, month_pillar` | J ∪ M | 18 |
| E2 | 2024-02-04 16:26 立春，立春年界（`solar_terms.csv` 08:27Z） | `jie_interval, is_after_lichun, year_pillar, year_pillar_by_boundary.lichun, month_pillar` | J ∪ L ∪ Y ∪ M | 25 |
| E3 | 同 E2，農曆年界 | `jie_interval, is_after_lichun, year_pillar_by_boundary.lichun, month_pillar` | J ∪ L ∪ M | 20 |
| E4 | 1990-05-15 10:59 `NEAR_SHICHEN_BOUNDARY` | `shichen, hour_pillar` | H | 13 |
| E5 | 2024-06-18 22:59 `NEAR_SHICHEN_BOUNDARY`（晚子時進日） | `shichen, day_pillar, hour_pillar, effective_date, lunar_date_effective` | D ∪ H | 26 |
| E6 | 2024-06-18 00:01 `NEAR_SHICHEN_BOUNDARY` | `shichen, judgment_date, lunar_date_original` | 空 | 0 |
| E7 | 2024-02-09 23:30 `NEAR_SHICHEN_BOUNDARY`，農曆年界 | `shichen, year_pillar, year_pillar_by_boundary.lunar_new_year, day_pillar, hour_pillar, effective_date, lunar_date_effective` | Y ∪ D ∪ H | 28 |
| E8 | 2024-06-18 23:30 `LATE_ZI_HOUR`，`follow_day_pillar` | `day_pillar, hour_pillar, effective_date, lunar_date_effective` | D ∪ H | 26 |
| E9 | 同 E8，`original_day` 或 `next_day` | `day_pillar, effective_date, lunar_date_effective` | D | 29 |
| E10 | 2024-02-09 23:30 `LATE_ZI_HOUR`，農曆年界、`next_day` | `year_pillar, year_pillar_by_boundary.lunar_new_year, day_pillar, effective_date, lunar_date_effective` | Y ∪ D | 32 |
| E11 | 2025-01-30 12:00 `YEAR_BOUNDARY_DIFFERS` | `year_pillar` | Y | 20 |
| E12 | Asia/Shanghai 2024-06-18 12:30、經度 87.6，`TRUE_SOLAR_TIME_SENSITIVE` | `shichen, hour_pillar` | H | 13 |
| E13 | Asia/Shanghai 2024-06-18 00:05、經度 118.0，`TRUE_SOLAR_TIME_SENSITIVE` | `shichen, judgment_date, lunar_date_original` | 空 | 0 |
| E14 | 1979-08-15 07:30 等級 A `DST_IN_EFFECT`，立春年界 | `moment.local_standard` | D ∪ H | 26 |
| E15 | 同 E14，農曆年界 | `moment.local_standard` | D ∪ H ∪ Y | 28 |
| E16 | 1979-08-15 時辰不詳（等級 C）`DST_IN_EFFECT`，立春年界 | `moment.window_start_utc, moment.window_end_utc` | J ∪ D ∪ {`/sun_signs`}，去除 `/pillars/hour/…` 5 項 | 29 |
| E17 | 1979-08-15 辰時（等級 B）`DST_IN_EFFECT` | 同 E16 | J ∪ D ∪ H ∪ {`/sun_signs`}（`/pillars/hour` 值為 null，照列） | 31 |
| E18 | 2025-08-01 12:00 `LEAP_MONTH` | `lunar_date_original, lunar_date_effective` | 空 | 0 |
| E19 | Asia/Seoul 2024-06-18 12:00 `LOCAL_LUNAR_TABLE_MAY_DIFFER`，立春年界 | `lunar_date_original, lunar_date_effective, year_pillar_by_boundary.lunar_new_year` | 空 | 0 |
| E20 | 同 E19，農曆年界 | 同上加 `year_pillar` | Y | 20 |
| E21 | Asia/Seoul 2024-03-05 時辰不詳（窗口跨驚蟄，兩張候選），農曆年界 | 同 E20 | 每張候選 Y，去除 `/pillars/hour/in_void/year_xun` | 19 |

E1 展開為：`/pillars/month, /day_master_roots, /ten_god_counts, /five_element_distribution, /void, /relations, /fuyin_marks, /shensha, /geju, /dayun/qiyun, /dayun/childhood, /dayun/steps, /dayun/end_boundary, /liunian, /auxiliary_pillars/tai_yuan, /seasonal_states, /month_commander, /xiaoyun`；不得出現 `/auxiliary_pillars/palaces`、`/pillars/year`、`/pillars/day`、`/pillars/hour`、`/day_master`、`/dayun/direction`、`/dayun/direction_basis`。

E9 展開為：`/pillars/year/{stem_ten_god, hidden_stems, growth_stage, growth_stage_evidence, in_void/day_xun}`、`/pillars/month/{同上 5 項}`、`/pillars/day`、`/pillars/hour/{同上 5 項}`、`/day_master`、`/day_master_roots`、`/ten_god_counts`、`/five_element_distribution`、`/void`、`/relations`、`/fuyin_marks`、`/shensha`、`/geju`、`/dayun/steps`、`/liunian`、`/auxiliary_pillars/tai_xi`、`/xiaoyun`；不得出現 `/pillars/hour`（時柱干支不變）。

多旗標：同盤多個旗標各自延伸、不合併。例：2024-02-04 16:27 立春年界同時有 `NEAR_JIE_TRANSITION`（E2 的 25 項）與 `YEAR_BOUNDARY_DIFFERS`（E11 的 20 項），兩份清單不同（前者含 `/pillars/month`，後者含 `/pillars/month/in_void/year_xun`）；1979-08-15 07:30 同時有 `NEAR_SHICHEN_BOUNDARY`（H，13 項）、`DST_IN_EFFECT`（26 項）與 `LEAP_MONTH`（`[]`）。

### 2.27 `BaziEvidence`（證據，FR-044）

`rule_code`（`str`）、`positions`（`[PillarPosition]`）、`stems`（`[int]`）、`branches`（`[int]`）、`values`（`{name: number | int | str}`，鍵只限各規則文件列出的名稱，如 `day_master`、`xun_head_index`、`jie_code`、`jie_instant_utc`、`seconds_diff`、`minutes_diff`、`conversion`；`jie_code` 於 2026-12-20 裁決列入，供起運證據標示所選的節）。中間值另以各實體的型別欄位提供；`values` 不含輸入原值（出生時刻、經度）。

規則代碼命名（2026-12-20 裁決 P-1、P-2）：

| 對象 | `rule_code` | 其餘內容 |
|---|---|---|
| `DayMaster.evidence`（§2.6） | `DAY_MASTER_FROM_DAY_STEM` | 日主取自日柱天干 |
| `HiddenStem.rule_code`（§2.8） | `HIDDEN_STEMS_SOFTWARE_<地支代碼>`，地支代碼依子至亥為 `ZI`、`CHOU`、`YIN`、`MAO`、`CHEN`、`SI`、`WU`、`WEI`、`SHEN`、`YOU`、`XU`、`HAI`（如 `HIDDEN_STEMS_SOFTWARE_SI`、`HIDDEN_STEMS_SOFTWARE_WU`、`HIDDEN_STEMS_SOFTWARE_CHEN`） | 適用預設 `hidden_stem_order = software` |
| `PillarDetail.growth_stage_evidence`（§2.7） | `GROWTH_STAGE_FIRE_EARTH` | `positions` = [本柱]、`stems` = [日主天干]、`branches` = [本柱地支]、`values` = `{"day_master": 日干, "earth_growth": "fire_earth"}`；適用預設 `earth_growth = fire_earth` |
| `HiddenStem.rule_code`，`hidden_stem_order = book`（§2.8） | `HIDDEN_STEMS_BOOK_<地支代碼>` | 選書本版時十二支一律用 BOOK 前綴，標示實際查的表（2026-12-20 裁決） |
| `PillarDetail.growth_stage_evidence`，`earth_growth = water_earth`（§2.7） | `GROWTH_STAGE_WATER_EARTH` | 適用所有日主；`positions` = [本柱]、`stems` = [日主天干]、`branches` = [本柱地支]、`values` = `{"day_master": 日干, "earth_growth": "water_earth"}`，與 `GROWTH_STAGE_FIRE_EARTH` 對稱（2026-12-20 裁決） |
| 各柱天干十神（§2.7 `stem_ten_god`） | 不另立代碼 | FR-044 證據由同盤 `day_master`（含其 `evidence`）加本柱 `ganzhi` 構成，不改契約 |

整盤結構、關係與神煞的規則代碼（2026-12-20 裁決）：

| 對象 | `rule_code` |
|---|---|
| 日主通根（§2.9） | `DAY_MASTER_ROOTS_BY_ELEMENT` |
| 十神計數（§2.10） | `TEN_GOD_COUNT_W_V1` |
| 五行分佈（§2.12） | `FIVE_ELEMENT_DISTRIBUTION_V1` |
| 干支關係（§2.13，15 種） | `REL_<RelationType>`，如 `REL_STEM_CLASH`、`REL_BRANCH_ARCH_HARMONY`；午未六合不論 `wu_wei_combination` 皆為 `REL_BRANCH_SIX_COMBINATION` |
| 原局伏吟（§2.14） | `FUYIN_NATAL` |
| 支伏吟（§2.14） | `FUYIN_BRANCH` |
| 一般神煞（§2.15） | `SHENSHA_<CODE>`，`<CODE>` 為 `ShenshaCode` 值轉大寫，如 `SHENSHA_TIANYI_GUIREN` |
| 有查法變體的神煞 | `SHENSHA_<CODE>_<VARIANT>`，`SelfSeatFlag` 用同一代碼 |

目前已用的變體後綴（新增變體 `MUST` 先列入本表並經負責人定案，不得由實作者自行命名）：

| 神煞 | 變體 | `rule_code` |
|---|---|---|
| 羊刃 | 祿前一位（預設） | `SHENSHA_YANGREN_LU_NEXT` |
| 天德貴人 | 一般月份 | `SHENSHA_TIANDE_GUIREN`（無後綴） |
| 天德貴人 | 四仲月換支版（預設） | `SHENSHA_TIANDE_GUIREN_SWAP_BRANCH` |
| 學堂 | 子平本、整柱本、納音本 | `SHENSHA_XUETANG_ZIPING`、`SHENSHA_XUETANG_WHOLE_PILLAR`、`SHENSHA_XUETANG_NAYIN` |
| 詞館 | 整柱本、納音本 | `SHENSHA_CIGUAN_WHOLE_PILLAR`、`SHENSHA_CIGUAN_NAYIN` |
| 血刃 | 月支通行版、年支版（《星學大成》卷三） | `SHENSHA_XUEREN_MONTH_BRANCH_COMMON`、`SHENSHA_XUEREN_YEAR_BRANCH_XINGXUE` |
| 飛刃（第十九輪，plan OD-24，2026-12-25 核准） | 祿前一位（預設）、帝旺說、僅陽干 | `SHENSHA_FEIREN_LU_NEXT`、`SHENSHA_FEIREN_DIWANG`、`SHENSHA_FEIREN_YANG_STEM_ONLY`（陰干不產生命中） |

第十九輪其餘九項沒有變體，用 `SHENSHA_<CODE>`。

神煞替代設定、格局與印比合化的規則代碼（2026-12-21 裁決）：

| 對象 | `rule_code` |
|---|---|
| 羊刃帝旺說（`yangren_method = diwang`） | 十干一律 `SHENSHA_YANGREN_DIWANG` |
| 羊刃僅陽干（`yangren_method = yang_stem_only`） | 五陽干一律 `SHENSHA_YANGREN_YANG_STEM_ONLY`；陰干無刃、不產生命中 |
| 三合系只取年支／只取日支 | 不另立代碼，沿用 `SHENSHA_<CODE>`；來源由 `source_groups`、`basis`、`basis_position` 與 `settings_applied` 標示 |
| 天德四仲月不取（`tiande_zhongyue = not_taken`） | 四仲月不輸出命中與自坐旗標，不立代碼；非四仲月沿用 `SHENSHA_TIANDE_GUIREN` |
| 格局：建祿格（含戊巳、己午例外） | `GEJU_JIANLU` |
| 格局：陽干月刃格 | `GEJU_YUEREN` |
| 格局：陰干月劫格，及土日主無透無會改定月劫格 | `GEJU_YUEJIE`（兩者以 `exception_codes` 區分） |
| 格局：雜氣格 | `GEJU_ZAQI` |
| 格局：依月支本氣取格（本氣透出，或本氣不透且無可用中餘氣透出而回退本氣） | `GEJU_MONTH_BENQI`（是否透出見 `basis.transparent_positions`） |
| 格局：本氣不透、改以透出的中氣或餘氣取格（含中餘氣並透） | `GEJU_TRANSPARENT_STEM` |
| 印比合化驗證（§2.19） | `YINBI_COMBINATION_VALIDATION` |

大運與流年的規則代碼（2026-12-20 裁決）：

| 對象 | `rule_code` |
|---|---|
| 起運證據（§2.21 `QiyunDetail`） | `QIYUN_<折算法>`：`QIYUN_MINUTE`（分鐘法）、`QIYUN_SHICHEN`（時辰法）；`values` 含 `jie_code`、`jie_instant_utc`、`seconds_diff`、`minutes_diff`、`conversion`；`seconds_diff` 或 `minutes_diff` 在窗口內上下界不同時省略該鍵，以 `QiyunDetail` 的區間欄位為準（2026-12-22 裁決） |
| 關係類事件（§2.22、§2.23） | 沿用 `REL_<RelationType>`（三刑整組為 `REL_BRANCH_PUNISHMENT_FULL`） |
| 非關係事件（§1.13 的 8 種） | `EVENT_<EventType>`：`EVENT_COMPLETES_THREE_HARMONY`、`EVENT_COMPLETES_THREE_MEETING`、`EVENT_ARCH_FILLED`、`EVENT_XINGYUN_FUYIN`、`EVENT_FANYIN`、`EVENT_SUI_KE_RI`、`EVENT_RI_KE_SUI`、`EVENT_SUIYUN_BINGLIN` |

第十八輪的規則代碼：`SEASONAL_STATES_MONTH_BRANCH`（旺相休囚死）、`MONTH_COMMANDER_XU_LEWU`（司令）。其餘項目的證據已在同一份回應中，不另立代碼：生肖看 `calendar` 的立春年柱，星座看 `calendar.jie_interval.zhongqi`，自坐看本柱干支與 `earth_growth`，小運看時柱、`dayun.direction` 與固定設定。

### 2.28 前端：`BirthFormState`（頁面出生資料表單狀態，FR-056、FR-069）

| 欄位 | 型別 | 說明 |
|---|---|---|
| `calendar` | `gregorian` \| `lunar` | |
| `date` | `{year, month, day, is_leap_month?}` | 農曆可指定閏月 |
| `time_precision` | `minute` \| `shichen` \| `unknown` | |
| `time` | `{hour, minute}` \| `{branch, zi_part?}` \| `null` | 子時必選 `early`／`late` |
| `place_id` | `string \| null` | 第十六輪；選取後帶入 `timezone`、`longitude`，本身不送出 |
| `timezone` | `string \| null` | 不預選（FR-056）；第十七輪起只由出生地帶入 |
| `longitude` | `number \| null` | 選填 |
| `gender` | `male` \| `female` \| `null` | |
| `true_solar_time` | `bool` | |
| `calendar_settings`、`bazi_settings` | 部分設定 | 第十七輪起在對照選項（四題與流派細項） |

第十六輪起，`true_solar_time`、`calendar_settings`、`bazi_settings` 移到 `chart` store 的 `formSettings`，全頁只有這一份；變更一律經 `applySettings`，由它送出一次請求（research R-27）。其餘欄位仍屬表單，按送出才生效；經度也是，唯一例外是選「換成太陽時間」時，表單的出生資料與上次送出的相同，才把經度一起送出（第十七輪）。還沒生效的太陽時間選擇以 `solar_pending`（`bool`）記錄，不寫入 `formSettings`；規則見 contracts/ui-easy-input.md §6.1。

第十七輪起，生日的原始文字 `date_text`、所選的時辰與選填的幾點幾分也屬表單狀態（第二十輪起，幾點幾分在出生時間組，那一行是否展開不保存）；`date`、`time` 由它們讀出，讀不出來或還沒選為 `null`（FR-076；contracts/ui-easy-input.md §2、§3）。

只存在頁面記憶體（Pinia store，無持久化），`MUST NOT` 寫入網址、任何瀏覽器儲存或日誌；重新整理即清空。

### 2.29 前端：`ChartViewPreferences`（頁面顯示偏好，FR-062）

第十六輪起：`selected_luck`（`all` \| `childhood` \| `1`～`10`，預設見 R-25）、`selected_liunian_year`（`int \| null`）、`show_luck_columns`（`bool`，預設 true）；預設選擇見 research R-25。取消 `dayun_steps_shown`。候選命盤共用 `selected_liunian_year` 與 `show_luck_columns`；`selected_luck` 每張一份，以 `single`、`before_transition`、`after_transition` 為鍵。只影響顯示，不送往後端、不保存。第二十五輪取消 `show_luck_columns`：大運、流年移出四柱表，不再有開關（research R-49）。第十八輪加 `open_sections`（已展開區塊的集合，鍵為命盤鍵加區塊名，四柱表細項也算一個）：命盤元件在每次重排後會重建，所以存在這裡；送出表單時與其他偏好一起清空，只改設定時保留。第二十六輪的區塊名加上 `support`。

### 2.30 `AuxiliaryPillars`（胎元、胎息、命宮、身宮；第十六輪，FR-070～FR-073；research R-23）

| 欄位 | 型別 | 說明 |
|---|---|---|
| `tai_yuan` | `AuxiliaryPillar \| null` | 月柱不可判定時為 null，原因 `JIE_UNDETERMINED` |
| `tai_xi` | `AuxiliaryPillar \| null` | 日柱不可判定時為 null，原因 `DAY_PILLAR_UNDETERMINED` |
| `palaces` | `Palaces \| null` | 命宮與身宮 |
| `palace_candidates` | `PalaceCandidates \| null` | 只在原因為 `ZHONGQI_WITHIN_WINDOW` 時有值 |

- `AuxiliaryPillar`：`ganzhi`（`GanZhi`，含甲子序號）、`nayin`（同 §2.7）、`rule_code`。
- `Palaces`：`ming_gong`、`shen_gong`（`{modern, classical}`，今法與古法）、`basis`。
- `PalaceBasis`：`palace_month_branch`（Q）、`is_after_zhongqi`、`zhongqi`（001 `SolarTerm`）、`zhongqi_distance_minutes`、`is_near_zhongqi`、`year_stem`、`hour_branch`。
  - 距離取絕對時間差，`<=` 敏感區間即為接近；分鐘數向下取整，與 001 旗標的 `distance_minutes` 同一取法。
  - 等級 B 的 `zhongqi_distance_minutes` 為 null、`is_near_zhongqi` 為 false。
- `PalaceCandidates`：`transition`（同 `ChartCandidate.transition`，`term_code` 為中氣）、`before_transition`、`after_transition`（各為 `Palaces`）。

| `rule_code` | 計算（素材 §6.9） |
|---|---|
| `TAI_YUAN_MONTH_STEM1_BRANCH3` | 月干＋1、月支＋3 |
| `TAI_XI_DAY_COMBINATION` | 日干五合、日支六合 |
| `MING_GONG_ZHONGQI` | 支＝(5 − Q − 時支) mod 12；干由 `year_stem` 五虎遁 |
| `SHEN_GONG_MODERN_ZHONGQI` | 支＝(Q＋時支＋1) mod 12；干同上 |
| `SHEN_GONG_CLASSICAL_OPPOSITE` | 支＝(命宮支＋6) mod 12；干同上 |

`palaces` 不可判定時只列一筆 `/auxiliary_pillars/palaces`，原因依下列次序取第一個成立者：

1. 時柱為 null：`HOUR_PILLAR_UNDETERMINED`，`upstream_code` 沿用時柱。
2. 月柱為 null：`JIE_UNDETERMINED`。
3. 立春界定的年柱為 null：`LICHUN_YEAR_UNDETERMINED`。
4. 可能時段內有中氣交接（交接前、後都有真實分鐘）：`ZHONGQI_WITHIN_WINDOW`。

新項目一律附加在 `undetermined_fields` 最後，次序為胎元、胎息、命宮與身宮。候選命盤各自以自己的四柱、立春年柱與分鐘計算。

不變條件：這四項 `MUST NOT` 成為任何其他欄位的輸入（FR-072）。

### 2.31 `TrueSolarTimeComparison`（第十六輪，FR-073；research R-27）

`uncorrected`、`corrected`，各為 001 `ShichenResult`。`uncorrected` 以當地標準時間判定；夏令時間期間與手錶讀數不同，頁面用語見 contracts/ui-simplified-page.md §4。與 `meta`、`calendar` 採用的設定無關，兩側的意義固定。

### 2.32 前端：`Place`（出生地清單，第十六輪，FR-056；research R-26）

`id`、`name`（現行縣市名）、`aliases`、`timezone`（IANA）、`longitude`。第十七輪起，清單另含時區城市，`longitude` 為 `null`，資料取自既有的時區對照表（research R-30）。頁面靜態資料，不屬個資。使用者選了哪一筆只存在頁面記憶體，不送往後端。

### 2.33 生肖與星座（第十八輪，FR-079；research R-36）

- `zodiac_branch`：立春界定的年柱地支（子＝0…亥＝11），取自 001 `year_pillar_by_boundary.lichun`；候選命盤取自己那一側。為 null 時原因 `LICHUN_YEAR_UNDETERMINED`。生肖名稱只在前端對照。
- `sun_signs`：牡羊＝0…雙魚＝11。對命盤的第一個與最後一個真實分鐘各算一次，相同時只列一個，不同時依時間先後列兩個，並在 `undetermined_fields` 列 `/sun_signs`，原因 `ZHONGQI_WITHIN_WINDOW`，`upstream_code` 依 §2.25。
  - 公式：k ＝ 該節區間中氣的 `longitude_deg` ÷ 30；出生分鐘等於或晚於中氣交接為 k，早於為 (k − 1) mod 12。

### 2.34 `SeasonalStates`、`MonthCommander`（第十八輪，FR-080、FR-081；research R-33、R-34）

`SeasonalStates`

| 欄位 | 型別 | 說明 |
|---|---|---|
| `month_element` | `int`（0–4） | 當令五行，即月支本氣五行 |
| `states` | `[SeasonalState]`，恰 5 個 | 依木、火、土、金、水的次序 |
| `rule_code` | `SEASONAL_STATES_MONTH_BRANCH` | |

`SeasonalState`：`wang`（旺）、`xiang`（相）、`xiu`（休）、`qiu`（囚）、`si`（死）。只是月份狀態的代碼，`MUST NOT` 有排序、分數或合計欄位。

`MonthCommander`

| 欄位 | 型別 | 說明 |
|---|---|---|
| `jie` | 001 `SolarTerm` | 起算的「節」 |
| `segments` | `[{stems: [int], days: int}]` | 該月各段，2 或 3 段，日數合計 30；只有申月第一段有兩個天干（戊、己） |
| `current` | `[int]`（1 或 2 個） | 目前所在段的索引，由 0 起 |
| `elapsed_days` | `int \| null` | 等級 A 為經過的整日數（向下取整）；其他等級為 null |
| `rule_code` | `MONTH_COMMANDER_XU_LEWU` | |

- 判定：經過秒數 ＝ 出生時刻 − `jie.instant_utc`；取最後一個「累計起始日數 × 86,400 ≤ 經過秒數」的段。滿 30 日後自然留在最後一段。
- `current` 有兩個時，在 `undetermined_fields` 列 `/month_commander`，原因 `COMMANDER_BOUNDARY_WITHIN_WINDOW`，`upstream_code` 依 §2.25。
- 月柱不可判定時，兩者都為 null，原因 `JIE_UNDETERMINED`。

### 2.35 `XiaoyunYear`（小運，第十八輪，FR-082；research R-35）

| 欄位 | 型別 | 說明 |
|---|---|---|
| `year` | `int` | 西元年 |
| `virtual_age` | `int` | 虛歲，由 1 起連續 |
| `ganzhi` | 001 `GanZhi` | 序號 ＝（時柱序號 ＋ 方向 × 虛歲）mod 60 |
| `stem_ten_god` | `TenGod` | 有時柱就有日主，所以恆有值 |

- 年份：`liunian` 中 `virtual_age ≥ 1`、且任一分段的歸屬可能是童限的每一年；至少一筆。
- 不可判定時整個欄位為 null，列一筆 `/xiaoyun`，原因依序取第一個成立者：時柱為 null（`HOUR_PILLAR_UNDETERMINED`，`upstream_code` 沿用時柱）；大運為 null（沿用 `/dayun` 的原因）；流年為 null（沿用 `/liunian` 的原因）。

**共通**：第十八輪的不可判定項目一律附加在清單最後，次序為 `/zodiac_branch`、`/sun_signs`、`/seasonal_states`、`/month_commander`、`/xiaoyun`；既有項目與次序不變。`is_partial` 依原定義連動；等級 A 不會有這些項目，所以不變。新欄位 `MUST NOT` 成為任何其他欄位的輸入（FR-084）。

## 3. 狀態轉換

### 3.1 後端計算流程（`BaziService.chart`，純函式管線）

```text
八字層驗證：性別必填 → 性別值 → 八字層設定（§1.19 順序；錯誤即回，不產出命盤）
  → 補入八字曆法預設 → CalendarService.resolve_birth_moment（錯誤原碼透傳）
  → CalendarService.moment_instants（同一輸入；窗口分鐘集合）
  → 依 001 candidates 分為一張或兩張（各取對應窗口分鐘）
  → 每張：柱明細 → 日主 → 通根／十神計數／五行分佈 → 空亡 → 關係／伏吟 → 神煞
          → 格局（月令 → 雜氣 → 從格六步 → 化氣）
          → 大運（方向 → 逐分鐘起運與交運 → 區間 → 10 步 → 事件）
          → 流年（起迄年 → 界限裁切 → 分段 → 事件）
          → 輔助干支（胎元、胎息、命宮、身宮；§2.30）
          → 不可判定欄位與旗標延伸
  → 有 TRUE_SOLAR_TIME_SENSITIVE 時，反轉 true_solar_time 再查一次 001（§2.31）
  → 組裝 BaziChartResponse（meta、calendar 原樣內嵌）
```

旗標延伸放在每張命盤的最後一步：依賴集合只由 001 旗標與 `ctx`（§2.26.1）決定，但 §2.26.6 的可解析規則需要該命盤實例中哪些柱與 `dayun` 為 null。延伸只讀 001 的 `boundary_flags`、`settings_applied.year_boundary` 與 `data_quality_grade`，不改寫 001 結果物件，也不 import 001 內部模組；遇到 §2.26.4 對照表沒有的上游欄位時拋出內部例外（回 `API_INTERNAL_ERROR`）。

### 3.2 前端請求狀態（FR-063）

```text
idle ──submit(n)──▶ loading(n) ──response(n), n == latest──▶ success(n) ──submit(n+1)──▶ loading(n+1)
                         │                                       │
                         └──error(n), n == latest──▶ error(n)     └─ 舊命盤保留並標「依舊設定」，或隱藏
response(m) 或 error(m)，m < latest ──▶ 丟棄（AbortController 已中止）
```

- `success` 時一次替換所有區塊；`MUST NOT` 出現新舊設定混合的畫面。
- 選擇大運與流年只改 `ChartViewPreferences`，不觸發請求（FR-062）。

### 3.3 流年段狀態（FR-034）

```text
年內時刻 t：
  t < L_k                → determined（舊運；第 1 步前為 childhood）
  L_k ≤ t < U_k          → undetermined（not_yet_changed: 舊運；already_changed: 新運）
  t ≥ U_k                → determined（新運）
第 10 步結束界 [L_end, U_end)：同上，新運為 out_of_range；t ≥ U_end 不再列大運分段
L == U 時不生未定段；恰在下界列兩種，恰在上界只列新運（US3 情境 14）
```

## 4. 錯誤模型

`BaziError(code: BaziErrorCode, details: Mapping[str, str | list[str]])`：領域例外，由 API 層轉成 `ErrorResponse`（共用 `shared.errors`）。`details` 只用白名單欄位 `field`、`allowed_values`；`field` 只能是已知欄位名稱或 `"<unknown>"`，`MUST NOT` 回顯使用者送來的未知名稱或任何輸入值（FR-051）。`CalendarError` 不轉換，原碼原 `details` 傳出（FR-004）。錯誤時不產出任何命盤。

## 5. FR 追溯

| FR | 實體／欄位 |
|---|---|
| FR-001 | §2.1 `BaziChartInput` |
| FR-002、FR-003 | §2.1 `calendar_settings`；§2.4 `calendar` |
| FR-004 | §4（`CalendarError` 透傳） |
| FR-005 | §2.26 `BoundaryFlagExtension` |
| FR-006 | §2.6 `DayMaster` |
| FR-007 | §2.7 `PillarDetail` |
| FR-008 | §1.1；`stem_ten_god`、`HiddenStem.ten_god` |
| FR-009 | §1.2；§2.8 `HiddenStem` |
| FR-010 | §1.3；`PillarDetail.growth_stage` |
| FR-011 | §1.4；`PillarDetail.nayin` |
| FR-012 | §2.11 `VoidResult`；`PillarDetail.in_void` |
| FR-013 | §2.9 `DayMasterRoots` |
| FR-014 | §2.10 `TenGodCounts` |
| FR-015 | §2.12 `FiveElementDistribution` |
| FR-016、FR-018 | §1.6；§2.13 `Relation` |
| FR-017 | §1.7；§2.14 `FuyinMark` |
| FR-019–FR-024 | §1.8；§2.15 `ShenshaResult` |
| FR-025 | §1.9；§2.16 `MonthOrderGeju` |
| FR-026 | §2.17 `ZaqiCandidate` |
| FR-027 | §1.10；§2.18–§2.20 |
| FR-028–FR-032 | §1.11；§2.21 `DayunTimeline`、§2.22 `DayunStep` |
| FR-033 | §2.22 `ganzhi`（001 介面擴充，contracts/python-interface.md §7） |
| FR-034–FR-036 | §1.12–§1.14；§2.23 |
| FR-037–FR-039 | §0.2；§1.15、§1.16；§2.24、§2.25 |
| FR-040–FR-042 | §1.18；§2.2、§2.3 |
| FR-043 | §0.4 |
| FR-044 | §2.27 與各實體 `evidence`／`rule_code` |
| FR-045–FR-048 | §0.4（禁止欄位） |
| FR-049 | §1.17；`BaziMeta.notice_codes` |
| FR-050、FR-051 | §1.19；§4 |
| FR-052 | 不適用（測試資料治理：測試只用素材基準案例、素材 §19.1 參考命例或合成資料；對應 tasks T040（fixture provenance 檢查）、T109、T110 等，不對應實體欄位） |
| FR-053、FR-054 | contracts/python-interface.md、contracts/openapi.json |
| FR-055–FR-069 | §2.28、§2.29、§3.2（頁面只排版與對照代碼） |
| FR-070–FR-072 | §2.30 `AuxiliaryPillars` |
| FR-073 | §1.15、§2.30、§2.31 |
| FR-074、FR-075 | §2.29；contracts/ui-simplified-page.md |
| FR-076、FR-077 | §2.28；contracts/ui-easy-input.md |
| FR-078、FR-083 | 無新實體；§2.23、§2.29；contracts/ui-content.md |
| FR-079 | §2.33 |
| FR-080 | §2.7 `own_growth_stage`；§2.34 `SeasonalStates` |
| FR-081 | §2.34 `MonthCommander` |
| FR-082 | §2.35 `XiaoyunYear` |
| FR-084 | §1.18；§2.35 共通 |
| FR-085 | §2.7 `pillar_void` |
| FR-086 | contracts/ui-content.md §3、§8；contracts/ui-easy-input.md §6 |
| FR-087 | §1.8；§2.15；§2.27 |
| FR-088 | 無實體；contracts/ui-content.md §9、§10、§13（固定文字） |
| FR-089 | §2.22 `events`；§2.23；contracts/ui-content.md §10 |
| FR-090 | §2.7 `stem_yin_yang`；§2.22 `year_range`；contracts/ui-content.md §10 |
| FR-091 | §2.6；§2.10；§2.18–§2.20；contracts/ui-content.md §10 |
| FR-094 | 無新實體；§2.6、§2.7、§2.9、§2.34；contracts/ui-content.md §13 |

## 6. 區間與驗證規則（2026-12-19 修訂）

與 spec FR-029～032、039、050 及 research R-05、R-07 同步。

1. **童限與十步大運區間**　依 FR-029～032、039 及第十二輪裁決，實歲、虛歲、年份各有起訖，啟用整歲簡法時也依真實分鐘取界（§2.21、§2.22）。上游無法判定方向時依 FR-038 處理，流年歸屬未定仍依 FR-034 列示。
2. **`BAZI_GENDER_INVALID` 與型別錯誤的分界**：`gender` schema 為「字串或 null」；缺少或 null 回 `BAZI_GENDER_REQUIRED`，字串但非 `male`／`female` 回 `BAZI_GENDER_INVALID`，非字串型別（數字、布林、物件）由 schema 擋成 `API_REQUEST_MALFORMED`。比照 001 對領域驗證字串欄位（如 `calendar`、`occurrence`）的型別錯誤處理。
3. **`bazi_settings` 多個錯誤時的回報**：依設定名稱字母序回報第一個錯誤（§1.19）；未知名稱以 `<unknown>` 表示，排序時以原始名稱比較但不回顯。理由：結果確定、與文件列舉順序無關。
