"""Language-neutral BaZi domain code enums (tasks T042; FR-042; data-model §1).

Every value matches `specs/002-bazi-chart/contracts/openapi.json` and data-model
§1.1–§1.18 verbatim. Display text is localized exclusively in the presentation layer.
"""

from __future__ import annotations

from enum import StrEnum


class PillarPosition(StrEnum):
    """Four-pillar position in canonical order (data-model §1.5)."""

    YEAR = "year"
    MONTH = "month"
    DAY = "day"
    HOUR = "hour"


class YinYang(StrEnum):
    """Yin-Yang polarity (data-model §0)."""

    YANG = "yang"
    YIN = "yin"


class Gender(StrEnum):
    """Gender code; used solely for Dayun direction (data-model §1.11; FR-048)."""

    MALE = "male"
    FEMALE = "female"


class TenGod(StrEnum):
    """Ten Gods (data-model §1.1; FR-008)."""

    BIJIAN = "bijian"
    JIECAI = "jiecai"
    SHISHEN = "shishen"
    SHANGGUAN = "shangguan"
    PIANCAI = "piancai"
    ZHENGCAI = "zhengcai"
    QISHA = "qisha"
    ZHENGGUAN = "zhengguan"
    PIANYIN = "pianyin"
    ZHENGYIN = "zhengyin"


class StemTenGod(StrEnum):
    """Pillar stem Ten God, including `day_master` for the day pillar (§1.1)."""

    BIJIAN = "bijian"
    JIECAI = "jiecai"
    SHISHEN = "shishen"
    SHANGGUAN = "shangguan"
    PIANCAI = "piancai"
    ZHENGCAI = "zhengcai"
    QISHA = "qisha"
    ZHENGGUAN = "zhengguan"
    PIANYIN = "pianyin"
    ZHENGYIN = "zhengyin"
    DAY_MASTER = "day_master"


class TenGodGroup(StrEnum):
    """Five Ten God categories (data-model §1.1)."""

    SAME = "same"
    OUTPUT = "output"
    WEALTH = "wealth"
    OFFICER = "officer"
    RESOURCE = "resource"


class QiPosition(StrEnum):
    """Hidden-stem qi position (data-model §1.2; FR-009)."""

    ZHUANQI = "zhuanqi"
    BENQI = "benqi"
    ZHONGQI = "zhongqi"
    YUQI = "yuqi"


class GrowthStage(StrEnum):
    """Twelve growth stages (data-model §1.3; FR-010)."""

    CHANGSHENG = "changsheng"
    MUYU = "muyu"
    GUANDAI = "guandai"
    LINGUAN = "linguan"
    DIWANG = "diwang"
    SHUAI = "shuai"
    BING = "bing"
    SI = "si"
    MU = "mu"
    JUE = "jue"
    TAI = "tai"
    YANG = "yang"


class NayinCode(StrEnum):
    """Thirty Nayin codes covering the 60 sexagenary pairs (data-model §1.4; FR-011)."""

    HAI_ZHONG_JIN = "hai_zhong_jin"
    LU_ZHONG_HUO = "lu_zhong_huo"
    DA_LIN_MU = "da_lin_mu"
    LU_PANG_TU = "lu_pang_tu"
    JIAN_FENG_JIN = "jian_feng_jin"
    SHAN_TOU_HUO = "shan_tou_huo"
    JIAN_XIA_SHUI = "jian_xia_shui"
    CHENG_TOU_TU = "cheng_tou_tu"
    BAI_LA_JIN = "bai_la_jin"
    YANG_LIU_MU = "yang_liu_mu"
    QUAN_ZHONG_SHUI = "quan_zhong_shui"
    WU_SHANG_TU = "wu_shang_tu"
    PI_LI_HUO = "pi_li_huo"
    SONG_BAI_MU = "song_bai_mu"
    CHANG_LIU_SHUI = "chang_liu_shui"
    SHA_ZHONG_JIN = "sha_zhong_jin"
    SHAN_XIA_HUO = "shan_xia_huo"
    PING_DI_MU = "ping_di_mu"
    BI_SHANG_TU = "bi_shang_tu"
    JIN_BO_JIN = "jin_bo_jin"
    FU_DENG_HUO = "fu_deng_huo"
    TIAN_HE_SHUI = "tian_he_shui"
    DA_YI_TU = "da_yi_tu"
    CHAI_CHUAN_JIN = "chai_chuan_jin"
    SANG_ZHE_MU = "sang_zhe_mu"
    DA_XI_SHUI = "da_xi_shui"
    SHA_ZHONG_TU = "sha_zhong_tu"
    TIAN_SHANG_HUO = "tian_shang_huo"
    SHI_LIU_MU = "shi_liu_mu"
    DA_HAI_SHUI = "da_hai_shui"


class RelationType(StrEnum):
    """Natal stem/branch interaction types (data-model §1.6; FR-016)."""

    STEM_COMBINATION = "STEM_COMBINATION"
    STEM_CLASH = "STEM_CLASH"
    BRANCH_SIX_COMBINATION = "BRANCH_SIX_COMBINATION"
    BRANCH_THREE_HARMONY = "BRANCH_THREE_HARMONY"
    BRANCH_THREE_MEETING = "BRANCH_THREE_MEETING"
    BRANCH_SHENG_HALF_HARMONY = "BRANCH_SHENG_HALF_HARMONY"
    BRANCH_MU_HALF_HARMONY = "BRANCH_MU_HALF_HARMONY"
    BRANCH_ARCH_HARMONY = "BRANCH_ARCH_HARMONY"
    BRANCH_CLASH = "BRANCH_CLASH"
    BRANCH_HARM = "BRANCH_HARM"
    BRANCH_PUNISHMENT_PAIR = "BRANCH_PUNISHMENT_PAIR"
    BRANCH_PUNISHMENT_FULL = "BRANCH_PUNISHMENT_FULL"
    BRANCH_ZI_MAO_PUNISHMENT = "BRANCH_ZI_MAO_PUNISHMENT"
    BRANCH_SELF_PUNISHMENT = "BRANCH_SELF_PUNISHMENT"
    BRANCH_DESTRUCTION = "BRANCH_DESTRUCTION"


class TransformationStatus(StrEnum):
    """Fixed transformation status for relation records (data-model §1.6; FR-018)."""

    NOT_DETERMINED_IN_THIS_RULE_VERSION = "NOT_DETERMINED_IN_THIS_RULE_VERSION"


class FuyinType(StrEnum):
    """Natal Fuyin mark types (data-model §1.7; FR-017)."""

    NATAL_FUYIN = "NATAL_FUYIN"
    BRANCH_FUYIN = "BRANCH_FUYIN"


class ShenshaCode(StrEnum):
    """Core (20) and extended (21) Shensha codes.

    Data-model §1.8; FR-019–FR-023, FR-087, FR-093.
    """

    TIANYI_GUIREN = "tianyi_guiren"
    WENCHANG_GUIREN = "wenchang_guiren"
    LUSHEN = "lushen"
    YANGREN = "yangren"
    JINYU = "jinyu"
    GUOYIN_GUIREN = "guoyin_guiren"
    YIMA = "yima"
    TAOHUA = "taohua"
    HUAGAI = "huagai"
    JIANGXING = "jiangxing"
    JIESHA = "jiesha"
    WANGSHEN = "wangshen"
    HONGLUAN = "hongluan"
    TIANXI = "tianxi"
    GUCHEN = "guchen"
    GUASU = "guasu"
    TIANDE_GUIREN = "tiande_guiren"
    YUEDE_GUIREN = "yuede_guiren"
    TIANYI_DOCTOR = "tianyi_doctor"
    KUIGANG = "kuigang"
    XUETANG = "xuetang"
    CIGUAN = "ciguan"
    YINYANG_CHACUO = "yinyang_chacuo"
    SHIE_DABAI = "shie_dabai"
    LIUXIA = "liuxia"
    XUEREN = "xueren"
    SANGMEN = "sangmen"
    DIAOKE = "diaoke"
    PIMA = "pima"
    TONGZI_SHA = "tongzi_sha"
    FUXING_GUIREN = "fuxing_guiren"
    DEXIU_GUIREN = "dexiu_guiren"
    FEIREN = "feiren"
    TAIJI_GUIREN = "taiji_guiren"
    LIUJIA_KONGWANG = "liujia_kongwang"
    HONGYAN_SHA = "hongyan_sha"
    TIANGUAN_GUIREN = "tianguan_guiren"
    BAZHUAN_RI = "bazhuan_ri"
    GOUJIAO_SHA = "goujiao_sha"
    LIUE = "liue"
    ZAISHA = "zaisha"


class ShenshaSet(StrEnum):
    """Shensha set selection (data-model §1.8, §1.18)."""

    CORE = "core"
    EXTENDED = "extended"


class ShenshaBasis(StrEnum):
    """Lookup basis for a Shensha rule (data-model §1.8)."""

    DAY_STEM = "day_stem"
    YEAR_BRANCH = "year_branch"
    DAY_BRANCH = "day_branch"
    MONTH_BRANCH = "month_branch"
    DAY_PILLAR = "day_pillar"
    YEAR_NAYIN = "year_nayin"
    MONTH_SEASON = "month_season"
    YEAR_STEM = "year_stem"


class SourceGroup(StrEnum):
    """Year or day side of a Shensha looked up from both (data-model §1.8)."""

    YEAR_BRANCH_GROUP = "year_branch_group"
    DAY_BRANCH_GROUP = "day_branch_group"
    YEAR_STEM_GROUP = "year_stem_group"
    DAY_STEM_GROUP = "day_stem_group"


class ShenshaMethodVersion(StrEnum):
    """Lookup method version for Xuetang, Ciguan and Xueren (data-model §1.8)."""

    ZIPING = "ziping"
    WHOLE_PILLAR = "whole_pillar"
    NAYIN = "nayin"
    MONTH_BRANCH_COMMON = "month_branch_common"
    YEAR_BRANCH_XINGXUE = "year_branch_xingxue"


class ShenshaNoteCode(StrEnum):
    """Provenance/variant note codes for Shensha items (data-model §1.8)."""

    LIUXIA_XIN_SIKU_YIN = "LIUXIA_XIN_SIKU_YIN"
    XUEREN_QIANJIN_BLOOD_TABOO = "XUEREN_QIANJIN_BLOOD_TABOO"
    XUEREN_XINGXUE_DAQUAN_VOL3 = "XUEREN_XINGXUE_DAQUAN_VOL3"
    PIMA_NO_CLASSICAL_SOURCE = "PIMA_NO_CLASSICAL_SOURCE"
    TONGZI_FOLK_NO_CLASSICAL_SOURCE = "TONGZI_FOLK_NO_CLASSICAL_SOURCE"
    FUXING_MAO_COMMON_TABLE = "FUXING_MAO_COMMON_TABLE"
    HONGYAN_YI_ALT_SHEN = "HONGYAN_YI_ALT_SHEN"
    TIANGUAN_CLASSICAL_TABLE = "TIANGUAN_CLASSICAL_TABLE"
    TIANGUAN_WU_ALT_CHOU = "TIANGUAN_WU_ALT_CHOU"


class GejuName(StrEnum):
    """Month-order Geju names (data-model §1.9; FR-025, FR-026)."""

    JIANLU_GE = "jianlu_ge"
    YUEREN_GE = "yueren_ge"
    YUEJIE_GE = "yuejie_ge"
    ZAQI_GE = "zaqi_ge"
    ZHENGGUAN_GE = "zhengguan_ge"
    QISHA_GE = "qisha_ge"
    ZHENGCAI_GE = "zhengcai_ge"
    PIANCAI_GE = "piancai_ge"
    ZHENGYIN_GE = "zhengyin_ge"
    PIANYIN_GE = "pianyin_ge"
    SHISHEN_GE = "shishen_ge"
    SHANGGUAN_GE = "shangguan_ge"


class GejuCategory(StrEnum):
    """Shared category code for Jianlu / Yuejie (data-model §1.9)."""

    JIANLU_YUEJIE = "JIANLU_YUEJIE"


class GejuExceptionCode(StrEnum):
    """Month-order Geju precedence exception codes (data-model §1.9)."""

    JIANLU_OVER_RESOURCE_WU_SI_JI_WU = "JIANLU_OVER_RESOURCE_WU_SI_JI_WU"
    JI_SI_ZHENGYIN = "JI_SI_ZHENGYIN"
    EARTH_DM_ZAQI_PRIORITY = "EARTH_DM_ZAQI_PRIORITY"
    EARTH_DM_NO_TRANSPARENT_NO_MEETING_YUEJIE = (
        "EARTH_DM_NO_TRANSPARENT_NO_MEETING_YUEJIE"
    )
    TRANSPARENT_STEM_RULE = "TRANSPARENT_STEM_RULE"
    BIJIE_TRANSPARENT_NOT_USED = "BIJIE_TRANSPARENT_NOT_USED"
    ZHONG_YU_BOTH_TRANSPARENT = "ZHONG_YU_BOTH_TRANSPARENT"


class CongType(StrEnum):
    """Cong-ge followed element category (data-model §1.10; FR-027)."""

    CONG_CAI = "cong_cai"
    CONG_GUANSHA = "cong_guansha"
    CONG_SHISHANG = "cong_shishang"


class CongLabel(StrEnum):
    """Cong-ge candidate label (data-model §1.10; FR-027)."""

    TRUE_CONG_CANDIDATE = "true_cong_candidate"
    FALSE_CONG_CANDIDATE = "false_cong_candidate"
    NOT_CONG = "not_cong"


class HuaqiLabel(StrEnum):
    """Huaqi candidate label (data-model §1.10; FR-027)."""

    TRUE_HUA_CANDIDATE = "true_hua_candidate"
    FALSE_HUA = "false_hua"
    COMBINED_NOT_TRANSFORMED = "combined_not_transformed"


class GateState(StrEnum):
    """Four-state gate / condition status (data-model §0.3)."""

    PASSED = "pass"
    FAIL = "fail"
    NOT_CHECKED = "not_checked"
    UNDETERMINABLE = "undeterminable"


class MainStatus(StrEnum):
    """Primary/parallel follower status (data-model §1.10)."""

    SINGLE = "single"
    MAIN = "main"
    UNDETERMINED_MAIN = "undetermined_main"


class CongGate(StrEnum):
    """Cong-ge gate identifiers a–g (data-model §1.10)."""

    A = "a"
    B = "b"
    C = "c"
    D = "d"
    E = "e"
    F = "f"
    G = "g"


class HuaqiGate(StrEnum):
    """Huaqi gate identifiers 1–7 with 5a/5b (data-model §1.10)."""

    G1 = "1"
    G2 = "2"
    G3 = "3"
    G4 = "4"
    G5A = "5a"
    G5B = "5b"
    G6 = "6"
    G7 = "7"


class YinbiCondition(StrEnum):
    """Yinbi combination validation condition codes (data-model §1.10)."""

    C1 = "c1"
    C2 = "c2"
    C3 = "c3"
    C4 = "c4"
    C5A = "c5a"
    C5B = "c5b"
    C6 = "c6"
    C7 = "c7"
    C7_ROOT_NOT_DISTURBED = "c7_root_not_disturbed"


class PairingGrade(StrEnum):
    """Yinbi combination pairing grade (data-model §1.10; FR-027)."""

    COMBINED_NOT_TRANSFORMED_SEPARATED = "combined_not_transformed_separated"
    CONTESTED_COMBINATION = "contested_combination"
    COMBINED_NOT_TRANSFORMED_NO_SEASON = "combined_not_transformed_no_season"
    COMBINATION_BOUND = "combination_bound"
    FALSE_TRANSFORMATION = "false_transformation"
    TRANSFORMATION_SUCCESS = "transformation_success"
    UNDETERMINABLE = "undeterminable"


class ConditionSource(StrEnum):
    """Origin classification for Yinbi validation conditions (data-model §1.10)."""

    PRODUCT_DEFINED = "PRODUCT_DEFINED"
    CLASSICAL_CORE_GATE = "CLASSICAL_CORE_GATE"
    MODERN_TEXTBOOK = "MODERN_TEXTBOOK"
    CLASSICAL_PRINCIPLE_PRODUCT_QUANTIFIED = "CLASSICAL_PRINCIPLE_PRODUCT_QUANTIFIED"


class YinbiRootSource(StrEnum):
    """Whether gate (d) uses raw or post-combination Yinbi roots (data-model §1.10)."""

    RAW = "raw"
    AFTER_COMBINATION = "after_combination"


class StrongRootKind(StrEnum):
    """Strong root kind checked in condition (5a) (data-model §1.10)."""

    BENQI = "benqi"
    LU = "lu"
    YANG_REN = "yang_ren"


class RootStrength(StrEnum):
    """Hidden-stem root strength (data-model §2.9)."""

    STRONG = "strong"
    WEAK = "weak"


class DayunDirection(StrEnum):
    """Dayun progression direction (data-model §1.11; FR-028)."""

    FORWARD = "forward"
    BACKWARD = "backward"


class QiyunConversion(StrEnum):
    """Qiyun conversion method (data-model §1.11, §1.18; FR-029)."""

    MINUTE = "minute"
    SHICHEN = "shichen"


class AttributionKind(StrEnum):
    """Liunian segment Dayun attribution kind (data-model §1.12; FR-034)."""

    DAYUN = "dayun"
    CHILDHOOD = "childhood"
    OUT_OF_RANGE = "out_of_range"


class SegmentStatus(StrEnum):
    """Liunian segment determination status (data-model §1.12; FR-034)."""

    DETERMINED = "determined"
    UNDETERMINED = "undetermined"


class SegmentCondition(StrEnum):
    """Branch condition for an undetermined Liunian segment (data-model §1.12)."""

    NOT_YET_CHANGED = "not_yet_changed"
    ALREADY_CHANGED = "already_changed"


class BoundaryKind(StrEnum):
    """Transition boundary kind for Liunian segmentation (data-model §1.12)."""

    JIAOYUN = "jiaoyun"
    DAYUN_END = "dayun_end"


class EventType(StrEnum):
    """Dayun and Liunian interaction event types (data-model §1.13; FR-032, FR-035)."""

    STEM_COMBINATION = "STEM_COMBINATION"
    STEM_CLASH = "STEM_CLASH"
    BRANCH_SIX_COMBINATION = "BRANCH_SIX_COMBINATION"
    BRANCH_SHENG_HALF_HARMONY = "BRANCH_SHENG_HALF_HARMONY"
    BRANCH_MU_HALF_HARMONY = "BRANCH_MU_HALF_HARMONY"
    BRANCH_CLASH = "BRANCH_CLASH"
    BRANCH_HARM = "BRANCH_HARM"
    BRANCH_PUNISHMENT_PAIR = "BRANCH_PUNISHMENT_PAIR"
    BRANCH_PUNISHMENT_FULL = "BRANCH_PUNISHMENT_FULL"
    BRANCH_ZI_MAO_PUNISHMENT = "BRANCH_ZI_MAO_PUNISHMENT"
    BRANCH_SELF_PUNISHMENT = "BRANCH_SELF_PUNISHMENT"
    BRANCH_DESTRUCTION = "BRANCH_DESTRUCTION"
    COMPLETES_THREE_HARMONY = "COMPLETES_THREE_HARMONY"
    COMPLETES_THREE_MEETING = "COMPLETES_THREE_MEETING"
    ARCH_FILLED = "ARCH_FILLED"
    XINGYUN_FUYIN = "XINGYUN_FUYIN"
    FANYIN = "FANYIN"
    SUI_KE_RI = "SUI_KE_RI"
    RI_KE_SUI = "RI_KE_SUI"
    SUIYUN_BINGLIN = "SUIYUN_BINGLIN"


class EventTargetKind(StrEnum):
    """Target kind of a Dayun or Liunian event (data-model §1.14)."""

    NATAL_PILLAR = "natal_pillar"
    DAYUN_STEP = "dayun_step"


class UndeterminedReason(StrEnum):
    """Reason codes for `UndeterminedField` (data-model §1.15; FR-037–FR-039)."""

    HOUR_PILLAR_UNDETERMINED = "HOUR_PILLAR_UNDETERMINED"
    DAY_PILLAR_UNDETERMINED = "DAY_PILLAR_UNDETERMINED"
    YEAR_PILLAR_UNDETERMINED = "YEAR_PILLAR_UNDETERMINED"
    DIRECTION_UNDETERMINED = "DIRECTION_UNDETERMINED"
    JIE_UNDETERMINED = "JIE_UNDETERMINED"
    JIAOYUN_INSTANT_NOT_UNIQUE = "JIAOYUN_INSTANT_NOT_UNIQUE"
    DAYUN_END_NOT_UNIQUE = "DAYUN_END_NOT_UNIQUE"
    LICHUN_YEAR_UNDETERMINED = "LICHUN_YEAR_UNDETERMINED"
    ZHONGQI_WITHIN_WINDOW = "ZHONGQI_WITHIN_WINDOW"
    COMMANDER_BOUNDARY_WITHIN_WINDOW = "COMMANDER_BOUNDARY_WITHIN_WINDOW"


class AuxiliaryPillarRule(StrEnum):
    """Rule code of an auxiliary pillar (data-model §2.30; FR-070, FR-071)."""

    TAI_YUAN_MONTH_STEM1_BRANCH3 = "TAI_YUAN_MONTH_STEM1_BRANCH3"
    TAI_XI_DAY_COMBINATION = "TAI_XI_DAY_COMBINATION"
    MING_GONG_ZHONGQI = "MING_GONG_ZHONGQI"
    SHEN_GONG_MODERN_ZHONGQI = "SHEN_GONG_MODERN_ZHONGQI"
    SHEN_GONG_CLASSICAL_OPPOSITE = "SHEN_GONG_CLASSICAL_OPPOSITE"


class SeasonalState(StrEnum):
    """State of an element in the birth month, not its strength (data-model §2.34)."""

    WANG = "wang"
    XIANG = "xiang"
    XIU = "xiu"
    QIU = "qiu"
    SI = "si"


class PartialBasis(StrEnum):
    """Chart-level partial-determination basis (data-model §1.16; FR-037, FR-038)."""

    WITHOUT_HOUR_PILLAR = "WITHOUT_HOUR_PILLAR"
    WITHOUT_DAY_MASTER = "WITHOUT_DAY_MASTER"
    WITHOUT_YEAR_PILLAR = "WITHOUT_YEAR_PILLAR"


class NoticeCode(StrEnum):
    """Fixed cultural-reference notice code (data-model §1.17; FR-049)."""

    TRADITIONAL_CULTURE_REFERENCE = "TRADITIONAL_CULTURE_REFERENCE"


class LabelCode(StrEnum):
    """Section-level neutral framing label codes (data-model §1.17)."""

    TRADITIONAL_TERM = "TRADITIONAL_TERM"
    QUANTITATIVE_AID = "QUANTITATIVE_AID"
    GATE_EVIDENCE = "GATE_EVIDENCE"
    CANDIDATE_NOT_CONCLUSION = "CANDIDATE_NOT_CONCLUSION"


class AgeNoteCode(StrEnum):
    """Age label annotation codes (data-model §1.11; FR-031)."""

    VIRTUAL_AGE_BY_GREGORIAN_YEAR = "VIRTUAL_AGE_BY_GREGORIAN_YEAR"
    WHOLE_YEAR_SHORTHAND = "WHOLE_YEAR_SHORTHAND"


class ChildhoodGanzhiCode(StrEnum):
    """Fixed placeholder code for the Childhood row (data-model §1.11; FR-032)."""

    CHILDHOOD = "CHILDHOOD"


class Confidence(StrEnum):
    """Confidence tag for Zaqi candidates (data-model §2.17)."""

    NORMAL = "normal"
    LOW = "low"


class ResultKind(StrEnum):
    """Top-level response discriminator (data-model §2.4; FR-039)."""

    CHART = "chart"
    CANDIDATES = "candidates"


# --- Setting value enums (data-model §1.18; FR-040) ----------------------------------


class EarthGrowth(StrEnum):
    FIRE_EARTH = "fire_earth"
    WATER_EARTH = "water_earth"


class YangrenMethod(StrEnum):
    LU_NEXT = "lu_next"
    DIWANG = "diwang"
    YANG_STEM_ONLY = "yang_stem_only"


class HiddenStemOrder(StrEnum):
    SOFTWARE = "software"
    BOOK = "book"


class ShenshaSelfSeat(StrEnum):
    EXCLUDE_WITH_FLAG = "exclude_with_flag"
    INCLUDE = "include"


class SanheShenshaBasis(StrEnum):
    YEAR_AND_DAY = "year_and_day"
    YEAR_ONLY = "year_only"
    DAY_ONLY = "day_only"


class WuWeiCombination(StrEnum):
    EARTH = "earth"
    FIRE = "fire"


class QiyunDisplay(StrEnum):
    EXACT_WITH_VIRTUAL_AGE = "exact_with_virtual_age"
    WITH_WHOLE_YEAR_SHORTHAND = "with_whole_year_shorthand"


class XuetangMethod(StrEnum):
    ZIPING = "ziping"
    WHOLE_PILLAR = "whole_pillar"
    NAYIN = "nayin"


class TongziSha(StrEnum):
    OFF = "off"
    ON = "on"


class XuerenMethod(StrEnum):
    MONTH_BRANCH_COMMON = "month_branch_common"
    YEAR_BRANCH_XINGXUE = "year_branch_xingxue"


class TiandeZhongyue(StrEnum):
    SWAP_BRANCH = "swap_branch"
    NOT_TAKEN = "not_taken"


class Xiaoyun(StrEnum):
    AFTER_HOUR_PILLAR = "after_hour_pillar"


class FuyinScope(StrEnum):
    NATAL_INCLUDED = "natal_included"


class PalaceMonthChange(StrEnum):
    ZHONGQI = "zhongqi"


class TaiYuanMethod(StrEnum):
    MONTH_PILLAR = "month_pillar"


class ZodiacYearBoundary(StrEnum):
    LICHUN = "lichun"


class SeasonalEarthMonths(StrEnum):
    WHOLE_MONTH = "whole_month"


class MonthCommanderMethod(StrEnum):
    XU_LEWU_ELAPSED = "xu_lewu_elapsed"
