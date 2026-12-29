"""Chinese names of the codes sent to the provider (003 T013; data-model §1).

Same text as `frontend/src/labels/codes.ts`; `test_labels.py` compares the two, so a
code added to 002 fails there until it is named here. Also used to recognise the names
in AI text (`checks`).
"""

from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType
from typing import Final

STEMS: Final = tuple("甲乙丙丁戊己庚辛壬癸")
BRANCHES: Final = tuple("子丑寅卯辰巳午未申酉戌亥")
ELEMENTS: Final = tuple("木火土金水")
ZODIAC: Final = tuple("鼠牛虎兔龍蛇馬羊猴雞狗豬")

PILLARS: Final[Mapping[str, str]] = MappingProxyType(
    {"year": "年柱", "month": "月柱", "day": "日柱", "hour": "時柱"}
)
YIN_YANG: Final[Mapping[str, str]] = MappingProxyType({"yang": "陽", "yin": "陰"})
TEN_GODS: Final[Mapping[str, str]] = MappingProxyType(
    {
        "bijian": "比肩",
        "jiecai": "劫財",
        "shishen": "食神",
        "shangguan": "傷官",
        "piancai": "偏財",
        "zhengcai": "正財",
        "qisha": "七殺",
        "zhengguan": "正官",
        "pianyin": "偏印",
        "zhengyin": "正印",
    }
)
QI_POSITIONS: Final[Mapping[str, str]] = MappingProxyType(
    {"zhuanqi": "專氣（本氣）", "benqi": "本氣", "zhongqi": "中氣", "yuqi": "餘氣"}
)
GROWTH_STAGES: Final[Mapping[str, str]] = MappingProxyType(
    {
        "changsheng": "長生",
        "muyu": "沐浴",
        "guandai": "冠帶",
        "linguan": "臨官",
        "diwang": "帝旺",
        "shuai": "衰",
        "bing": "病",
        "si": "死",
        "mu": "墓",
        "jue": "絕",
        "tai": "胎",
        "yang": "養",
    }
)
NAYIN: Final[Mapping[str, str]] = MappingProxyType(
    {
        "hai_zhong_jin": "海中金",
        "lu_zhong_huo": "爐中火",
        "da_lin_mu": "大林木",
        "lu_pang_tu": "路旁土",
        "jian_feng_jin": "劍鋒金",
        "shan_tou_huo": "山頭火",
        "jian_xia_shui": "澗下水",
        "cheng_tou_tu": "城頭土",
        "bai_la_jin": "白蠟金",
        "yang_liu_mu": "楊柳木",
        "quan_zhong_shui": "泉中水",
        "wu_shang_tu": "屋上土",
        "pi_li_huo": "霹靂火",
        "song_bai_mu": "松柏木",
        "chang_liu_shui": "長流水",
        "sha_zhong_jin": "沙中金",
        "shan_xia_huo": "山下火",
        "ping_di_mu": "平地木",
        "bi_shang_tu": "壁上土",
        "jin_bo_jin": "金箔金",
        "fu_deng_huo": "覆燈火",
        "tian_he_shui": "天河水",
        "da_yi_tu": "大驛土",
        "chai_chuan_jin": "釵釧金",
        "sang_zhe_mu": "桑柘木",
        "da_xi_shui": "大溪水",
        "sha_zhong_tu": "沙中土",
        "tian_shang_huo": "天上火",
        "shi_liu_mu": "石榴木",
        "da_hai_shui": "大海水",
    }
)
RELATIONS: Final[Mapping[str, str]] = MappingProxyType(
    {
        "STEM_COMBINATION": "天干五合",
        "STEM_CLASH": "天干相沖",
        "BRANCH_SIX_COMBINATION": "地支六合",
        "BRANCH_THREE_HARMONY": "三合局",
        "BRANCH_THREE_MEETING": "三會局",
        "BRANCH_SHENG_HALF_HARMONY": "生半合",
        "BRANCH_MU_HALF_HARMONY": "墓半合",
        "BRANCH_ARCH_HARMONY": "拱合",
        "BRANCH_CLASH": "六沖",
        "BRANCH_HARM": "六害",
        "BRANCH_PUNISHMENT_PAIR": "三刑（兩兩）",
        "BRANCH_PUNISHMENT_FULL": "三刑（整組）",
        "BRANCH_ZI_MAO_PUNISHMENT": "子卯刑",
        "BRANCH_SELF_PUNISHMENT": "自刑",
        "BRANCH_DESTRUCTION": "六破",
    }
)
FUYIN: Final[Mapping[str, str]] = MappingProxyType(
    {"NATAL_FUYIN": "原局伏吟", "BRANCH_FUYIN": "支伏吟"}
)
#: The event names that are not relation names; the rest are the same as `RELATIONS`.
_OWN_EVENTS: Final = {
    "COMPLETES_THREE_HARMONY": "與原局兩支補成三合局",
    "COMPLETES_THREE_MEETING": "與原局兩支補成三會局",
    "ARCH_FILLED": "拱合填實",
    "XINGYUN_FUYIN": "行運伏吟",
    "FANYIN": "反吟",
    "SUI_KE_RI": "天剋地沖（歲剋日）",
    "RI_KE_SUI": "天剋地沖（日剋歲）",
    "SUIYUN_BINGLIN": "歲運並臨",
}
_NOT_EVENTS: Final = (
    "BRANCH_THREE_HARMONY",
    "BRANCH_THREE_MEETING",
    "BRANCH_ARCH_HARMONY",
)
EVENTS: Final[Mapping[str, str]] = MappingProxyType(
    {code: name for code, name in RELATIONS.items() if code not in _NOT_EVENTS}
    | _OWN_EVENTS
)
SHENSHA: Final[Mapping[str, str]] = MappingProxyType(
    {
        "tianyi_guiren": "天乙貴人",
        "wenchang_guiren": "文昌貴人",
        "lushen": "祿神",
        "yangren": "羊刃",
        "jinyu": "金輿",
        "guoyin_guiren": "國印貴人",
        "yima": "驛馬",
        "taohua": "桃花（咸池）",
        "huagai": "華蓋",
        "jiangxing": "將星",
        "jiesha": "劫煞",
        "wangshen": "亡神",
        "hongluan": "紅鸞",
        "tianxi": "天喜",
        "guchen": "孤辰",
        "guasu": "寡宿",
        "tiande_guiren": "天德貴人",
        "yuede_guiren": "月德貴人",
        "tianyi_doctor": "天醫",
        "kuigang": "魁罡",
        "xuetang": "學堂",
        "ciguan": "詞館",
        "yinyang_chacuo": "陰陽差錯",
        "shie_dabai": "十惡大敗",
        "liuxia": "流霞",
        "xueren": "血刃",
        "sangmen": "喪門",
        "diaoke": "弔客",
        "pima": "披麻",
        "tongzi_sha": "童子煞",
        "fuxing_guiren": "福星貴人",
        "dexiu_guiren": "德秀貴人",
        "feiren": "飛刃",
        "taiji_guiren": "太極貴人",
        "liujia_kongwang": "六甲空亡",
        "hongyan_sha": "紅艷煞",
        "tianguan_guiren": "天官貴人",
        "bazhuan_ri": "八專日",
        "goujiao_sha": "勾絞煞",
        "liue": "六厄",
        "zaisha": "災煞",
    }
)
GEJU: Final[Mapping[str, str]] = MappingProxyType(
    {
        "jianlu_ge": "建祿格",
        "yueren_ge": "月刃格",
        "yuejie_ge": "月劫格",
        "zaqi_ge": "雜氣格",
        "zhengguan_ge": "正官格",
        "qisha_ge": "七殺格",
        "zhengcai_ge": "正財格",
        "piancai_ge": "偏財格",
        "zhengyin_ge": "正印格",
        "pianyin_ge": "偏印格",
        "shishen_ge": "食神格",
        "shangguan_ge": "傷官格",
    }
)
CONG_TYPES: Final[Mapping[str, str]] = MappingProxyType(
    {"cong_cai": "從財", "cong_guansha": "從官殺", "cong_shishang": "從食傷"}
)
CONG_LABELS: Final[Mapping[str, str]] = MappingProxyType(
    {
        "true_cong_candidate": "真從候選",
        "false_cong_candidate": "假從候選",
        "not_cong": "不入從",
    }
)
HUAQI_LABELS: Final[Mapping[str, str]] = MappingProxyType(
    {
        "true_hua_candidate": "真化候選",
        "false_hua": "假化",
        "combined_not_transformed": "合而不化",
    }
)
SEGMENT_CONDITIONS: Final[Mapping[str, str]] = MappingProxyType(
    {"not_yet_changed": "若尚未交運", "already_changed": "若已交運"}
)
UNDETERMINED_REASONS: Final[Mapping[str, str]] = MappingProxyType(
    {
        "HOUR_PILLAR_UNDETERMINED": "時柱無法判定",
        "DAY_PILLAR_UNDETERMINED": "日柱無法判定，連帶日主無法判定",
        "YEAR_PILLAR_UNDETERMINED": "採用年界下的年柱無法判定",
        "DIRECTION_UNDETERMINED": "大運方向無法判定",
        "JIE_UNDETERMINED": "起運所需的「節」無法判定",
        "JIAOYUN_INSTANT_NOT_UNIQUE": "交運時刻只知區間",
        "DAYUN_END_NOT_UNIQUE": "第\u00a010\u00a0步大運的結束時刻只知區間",
        "LICHUN_YEAR_UNDETERMINED": "出生所屬的立春年不唯一",
        "ZHONGQI_WITHIN_WINDOW": "可能時段內遇到中氣交接",
        "COMMANDER_BOUNDARY_WITHIN_WINDOW": "可能時段內換了司令",
    }
)

#: Reasons that exist only here: 002 has no notion of "now" (data-model §1.2).
NOW_REASONS: Final[Mapping[str, str]] = MappingProxyType(
    {
        "DAYUN_NOT_STARTED": "還沒起運",
        "DAYUN_OUT_OF_RANGE": "已超出第\u00a010\u00a0步大運",
        "LIUNIAN_OUT_OF_RANGE": "不在命盤列出的流年之內",
    }
)

#: Concepts a `{{term:…}}` may name whatever the chart contains (research R-04).
GENERAL_TERMS: Final[Mapping[str, str]] = MappingProxyType(
    {
        "four_pillars": "四柱",
        "heavenly_stems": "天干",
        "earthly_branches": "地支",
        "five_elements": "五行",
        "day_master": "日主",
        "hidden_stems": "藏干",
        "dayun": "大運",
        "liunian": "流年",
    }
)
#: Categories of chart names; like the names themselves they must be cited.
CATEGORY_TERMS: Final[Mapping[str, str]] = MappingProxyType(
    {
        "growth_stage": "十二長生",
        "nayin": "納音",
        "shensha": "神煞",
        "geju": "格局",
        "rooted": "通根",
        "void": "空亡",
    }
)
CHART_TERMS: Final[Mapping[str, str]] = MappingProxyType(
    {
        **CATEGORY_TERMS,
        **TEN_GODS,
        **GROWTH_STAGES,
        **NAYIN,
        **RELATIONS,
        **FUYIN,
        **EVENTS,
        **SHENSHA,
        **GEJU,
        **CONG_TYPES,
    }
)
#: The fixed list of term codes with their Chinese names.
TERMS: Final[Mapping[str, str]] = MappingProxyType({**GENERAL_TERMS, **CHART_TERMS})
