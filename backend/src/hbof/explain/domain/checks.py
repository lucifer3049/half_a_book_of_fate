"""Checks of AI text against the fact sheet (003 T013; FR-003, FR-004; research R-04).

The AI refers to chart facts by `{{fact:<id>}}` and explains words by `{{term:<code>}}`;
the system fills in the names. Any chart fact or judgement written out by hand is
rejected, so what the page shows about the chart always comes from the chart.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from types import MappingProxyType
from typing import Final, cast

from hbof.explain.domain.facts import Fact
from hbof.explain.domain.labels import (
    BRANCHES,
    CONG_TYPES,
    ELEMENTS,
    GEJU,
    GENERAL_TERMS,
    GROWTH_STAGES,
    NAYIN,
    SHENSHA,
    STEMS,
    TEN_GODS,
    TERMS,
    ZODIAC,
)
from hbof.explain.domain.quality import (
    cites_conclusion,
    find_platitudes,
    is_said,
    uncited_in_answer,
    uncited_in_section,
)
from hbof.explain.domain.years import find_symptom_in_a_year, find_year_claims
from hbof.shared.safety.denial import is_denied, mark_questions
from hbof.shared.safety.normalize import fold
from hbof.shared.safety.phone_numbers import (
    AND_ONE_MORE,
    HELP_LINES,
    NAME_OF_A_LINE,
    ONE_LINE,
)
from hbof.shared.safety.redline_words import Apart, ApartWords
from hbof.shared.safety.word_breaks import break_words

__all__ = [
    "MAX_PLACEHOLDERS",
    "TERM_CODES",
    "cites_conclusion",
    "find_platitudes",
    "find_unsupported_claims",
    "find_symptom_in_a_year",
    "find_year_claims",
    "is_said",
    "pillars_by_fact",
    "uncited_in_answer",
    "uncited_in_section",
    "uncited_terms",
]

TERM_CODES: Final = frozenset(TERMS)
#: The term that is part of the name of another one. A fact with the longer name shows
#: both, so it cites both; not the other way round.
_PART_OF: Final[Mapping[str, str]] = MappingProxyType(
    {
        "liujia_kongwang": "void",
        "COMPLETES_THREE_HARMONY": "BRANCH_THREE_HARMONY",
        "COMPLETES_THREE_MEETING": "BRANCH_THREE_MEETING",
        "ARCH_FILLED": "BRANCH_ARCH_HARMONY",
    }
    | {f"{code}_ge": code for code in TEN_GODS if f"{code}_ge" in GEJU}
)
MAX_PLACEHOLDERS: Final = 40

_PLACEHOLDER: Final = re.compile(r"\{\{(fact|term):([A-Za-z0-9_.]{1,80})\}\}")
# One private character per placeholder keeps its place in the sentence.
_FACT: Final = "\ue000"
_TERM: Final = "\ue001"
_ANY: Final = f"[{_FACT}{_TERM}]"

_S: Final = f"[{''.join(STEMS)}]"
_B: Final = f"[{''.join(BRANCHES)}]"
_E: Final = f"[{''.join(ELEMENTS)}]"
_POSITION: Final = r"(?:[年月日時][柱干支]|日主|日元|月令)"
#: 「時柱未知」, 「時柱未提供」: 未 for not. A branch stands before no such word.
_NOT_YET: Final = r"|(?<=未)[知定明確提列標填寫詳]"
_OWNS: Final = r"(?:有|是|為|藏|坐|見|帶|在|透|落|含|逢|屬|臨)"
# 「月柱自己的…」, such as a pillar's own void, which the AI is never given.
_ITSELF: Final = "(?:自己|各自|本身)的?"
#: 「押金多少」, 「預備金不足」 and 「開水太少」 are no elements.
_NOT_IN_A_WORD: Final = (
    r"(?<![喝飲基資現獎薪樹積草手花頭泥押訂租禮罰約備本休年證助學稅佣險贖熱開冷溫口汗淚雨"
    r"怒])(?<!零用)(?<!週轉)(?<!周轉)"
)
_SHARE: Final = "(?:比例|[占佔]比|比重|分量)"
#: Up to 12 characters of one sentence without a negation.
_ASSERTED: Final = r"[^。!?;\n不沒無]{0,12}"
_BODY: Final = (
    "(?:身體|健康|體質|臟腑|器官|保養|養生|肝膽?|脾胃|肺|腎|大腸|小腸|膀胱|腸胃)"
)
_PILLAR_OF: Final[Mapping[str, str]] = {
    "年": "year",
    "月": "month",
    "日": "day",
    "時": "hour",
}


def _names(labels: Iterable[str]) -> str:
    """An alternation of the names of two characters or more, aliases included."""
    parts = (part for label in labels for part in re.split(r"[（）]", fold(label)))
    parts = {part for label in parts for part in re.split(r"[()]", label)}
    return "|".join(sorted((p for p in parts if len(p) > 1), key=len, reverse=True))


# 紫霄貴人 is a name; 遇到貴人, 生命中的貴人 and 職場貴人 are not.
_NOT_COMMON: Final = (
    r"[^\W\d的是有到些位多個遇見找當為成作了會你他我們出現得"
    r"和與及跟或把被靠讓中裡命帶逢場人生種邊要謝麼待]"
)
# 福星, 太極 and 天官 are ordinary words: a short name counts only as part of a chart.
_SHORT_SHENSHA: Final = _names(
    re.sub(r"(?:貴人|煞|日)$", "", name) for name in SHENSHA.values()
)
# 防災煞費苦心 and 火災煞車 do not name 災煞: a word on each side takes one character.
# 提防災煞車禍 and 屬火災煞住在年柱 do.
_DISASTER_THEN_SHA: Final = (
    r"(?<=[天火水旱風震防救消賑])災煞(?:車(?![關禍輛])|費(?:苦心|周[章折]|心[思機])"
    r"|住(?![在於年月日時家宅])|風景|有[其介]事)"
)
_STAGE: Final = "".join(name for name in GROWTH_STAGES.values() if len(name) == 1)

_WRITTEN_FACTS: Final = tuple(
    (category, re.compile(pattern))
    for category, patterns in {
        "written_ten_god": (
            rf"(?:{_names(TEN_GODS.values())})(?![方務刷製確常])",
            r"偏官|七煞|梟[神印]|倒食|[財官殺印]星|官殺|食傷|比劫|印綬|正偏[財印]"
            r"|財官|殺印",
        ),
        "written_shensha": (
            rf"(?!{_DISASTER_THEN_SHA})(?:{_names(SHENSHA.values())})(?!源)",
            rf"(?:{_NOT_COMMON}){{2}}貴人|(?<![神抹羨惡吉凶])煞(?![車費風有住到])",
            rf"(?:(?<!生)命[中裡]?[帶有]"
            rf"|{_POSITION}的?{_OWNS}{{1,2}}著?)(?:{_SHORT_SHENSHA})",
            r"天羅地網|(?<![鮮嬌])紅[豔艷](?![豔艷的色麗欲])|天赦|三奇|金神|飛刃|勾絞"
            r"|白虎|元辰|隔角|孤鸞|天廚|太歲",
        ),
        "written_growth_stage": (
            r"(?<!十二)長生(?!不老)|沐浴(?!在|後|露|乳|更衣|時)|冠帶|臨官|帝旺",
            rf"(?:坐|臨|處於|落在|入)[{_STAGE}]"
            r"(?![退弱老痛床假人情前對望佳成育傷生活者期毒性症因後亡神])",
            rf"(?<![培休療調保營生疾毛供撫扶])[{_STAGE}][地位](?![方區置反球點圖子])",
        ),
        "written_nayin": (_names(NAYIN.values()),),
        "written_geju": (
            _names([*GEJU.values(), *CONG_TYPES.values()]),
            r"從[財殺官兒強弱勢旺食][殺傷]?格|[真假]從|化氣格|專旺|炎上|潤下|稼穡"
            r"|曲直格|從革|建祿|月刃|月劫",
        ),
        "written_ganzhi": (
            rf"(?<![自知利異]){_S}{_B}(?![必來請])",
            rf"(?<![自知利異]){_S}{_E}(?![融額錢])",
            r"(?<![孩種男女妻兒日粒])子水|丑土|寅木|卯木|辰土|巳火|(?<![上下中正])午火"
            r"|未土|申金|酉金|戌土|亥水",
            rf"(?:{_POSITION}|天干|地支|命主)(?:的)?(?:天干|地支|[干支])?"
            rf"(?:{_OWNS}|分別|出現|就|著|了|:){{0,4}}(?:{_S}(?![苦勤酸等級方])"
            rf"|{_B}(?![女息孫必來能曾請時]{_NOT_YET}))(?!、?[乙丑])",
            rf"{_S}(?:日主|日元|日生|命人)|[丑寅卯辰巳酉戌亥][年月日時]"
            rf"|(?<![中上下正])午[月時](?![候間])",
        ),
        "written_zodiac": (
            rf"[屬肖][{''.join(ZODIAC)}]|生肖.{{0,4}}[{''.join(ZODIAC)}]"
            rf"|[{''.join(ZODIAC)}]年",
            r"(?:牡羊|白羊|金牛|雙子|巨蟹|獅子|處女|天秤|天蠍|射手|人馬|[摩魔]羯"
            r"|山羊|水瓶|寶瓶|雙魚)座",
        ),
        "written_not_sent": (
            r"(?:命宮|身宮|胎元|胎息|小運|司令|自坐|交運|起運)"
            rf".{{0,3}}(?:在|是|為|落|坐|:|走|到|有|{_S}|{_B}|{_ANY})",
            r"(?:月令|當令).{0,3}(?:是|為|旺|相|司)",
            # The birth and the sex are not sent either: the AI can only guess them.
            r"你[^，。！？,!?\n]{0,8}(?:[0-9一二三四五六七八九十]+[年月日號點時]"
            rf"|{_B}時)[^，。！？,!?\n]{{0,8}}(?:出生|生的|誕生)",
            rf"你是?(?:出生|生)[於在].{{0,6}}(?:[0-9一二三四五六七八九十]|{_B})",
            rf"你的?(?:生日|出生(?:日期|時間|時辰|年份?)).{{0,4}}(?:是|在|為|應該)"
            rf".{{0,4}}(?:[0-9一二三四五六七八九十]|{_B})",
        ),
        "written_elements": (
            rf"{_E}命(?!名|令|中)",
            rf"(?:一[點絲個]|半[點個]|連|完全沒有?){_E}(?:氣|字)?(?:也|都)*"
            rf"(?:沒(?!有?[喝吃洗關付買開時])|不見|$)",
            r"五行[^,。!?;\n]{0,8}(?:缺|少|多|不足|過[多旺]|偏|齊全|平均|均衡|失衡|旺"
            r"|弱|強|最)",
            # Past a comma only clear words: 「對應冬天，可以多休息」 is fine.
            r"五行[^。!?;\n]{0,8}(?:缺的|不足|過[多旺]|偏[多少向]|齊全|平均|均衡|失衡)",
            rf"[缺欠]{_E}(?![果電])|(?:命|盤|八字|四柱|你|局)[裡中]?.{{0,3}}(?:沒有"
            rf"|無|少|多|帶){_E}"
            r"(?![果電錢額材])",
            rf"{_NOT_IN_A_WORD}{_E}(?:氣|的?力量|元素|行)?"
            r"(?:很|太|偏|過|最|較|比較|特別|略|稍微?)?(?:多|少|旺|弱|強|重|不足|缺"
            r"|過量)",
            rf"{_NOT_IN_A_WORD}{_E}的?{_SHARE}.{{0,4}}(?:[高低多少偏最]|不足|不夠)",
            # What to add, or how the body is, read from the shares (FR-032).
            rf"(?:補充?|加強|增強)(?:一?點|些)?(?:[木火土金](?![額錢融屬])"
            rf"|{_E}的?(?:元素|五行|能量))",
            rf"(?:增加|增添|提升|培養|吸收|接觸)(?:一?點|一?些|你的?){{0,2}}{_E}的?"
            r"(?:元素|五行|能量|力量)",
            rf"屬{_E}的?(?:食[物材]|顏色|物品|東西|方位|運動|活動)",
            rf"(?:(?:{_SHARE}|分[布佈]){_ASSERTED}(?:[高低偏]|不足|不平均|不均|失衡)"
            rf"|最[多少高低]的){_ASSERTED}{_BODY}",
        ),
        "written_structure": (
            r"通根|透干|透出|空亡|旬空|無根|有根(?!據)|虛浮|落空亡",
            rf"{_POSITION}[^，。！？；,!?;\n]{{0,2}}(?:落空|逢空|坐空)",
        ),
        "written_relation": (
            rf"(?:{_POSITION}|{_ANY}|天干|地支|兩柱|柱).{{0,8}}"
            r"(?:相[合沖刑害破剋生]|六[合沖害破](?!彩)|三[合會刑](?!院)|半合|拱合"
            r"|五合(?!一)|對沖|[逢被]沖"
            r"|自刑|[沖刑剋]到?(?=[年月日時你]|$))",
            r"(?:生|墓)半合|子卯刑|三[合會]局|伏吟|反吟|歲運並臨|天剋地沖|自刑"
            r"|(?:五合(?!一)|六合(?!彩)|六沖|六害|六破|三刑|相刑|相害)",
        ),
        "written_year_or_age": (
            r"(?<![0-9])(?:1[89]|20|21)[0-9]{2}(?![0-9])"
            r"|[一二][〇零○九][〇零○一二三四五六七八九]{2}"
            r"|民國\w{1,4}年",
            r"(?:[0-9]{1,3}|[一二三四五六七八九十百兩]{1,4})[多餘幾來]?(?:周)?歲",
        ),
        "strength_claim": (
            r"[喜忌][木火土金水]|休囚|旺相|處於[旺相休囚]|力量.{0,2}(?:不足|不夠"
            r"|薄弱|[強弱])",
            r"[大小中]吉|吉[凶星神利]|凶[星神]|(?:很|太|最|較|更|偏)[吉凶]|好命|(?<!好)壞命|壞命(?!盤)"
            r"|命格?(?:很|真|太|不)?[好差]",
            r"旺衰|身[強弱旺衰]|用神|[喜忌]神|喜用|喜忌|忌用|調候|扶抑|[得失]令"
            r"|得[地勢]|偏[強弱旺衰]|從[強弱]"
            r"|極[旺弱]|中和命",
            rf"(?:日主|日元|命局|{_FACT}|{_TERM}).{{0,3}}(?:力量|氣勢|能量)?.{{0,3}}"
            r"(?:很|太|最|較|比較|特別|非常|過|不夠|夠)[強弱旺衰](?![調化迫])",
            r"(?:日主|日元|命局)(?:[強弱旺衰]|的強弱)",
            r"(?:你的?|這張)?(?:八字|命盤|命格)(?:本身|其實|算)?(?:很|太|最|比較|特別|非常|偏)[強弱](?![調化迫])",
            r"合化|化[成為][木火土金水]|成化|化氣|格局.{0,4}(?:成立"
            r"|[成破敗高低清濁好差]|不錯)|破格|成格",
        ),
    }.items()
    for pattern in patterns
)

#: Words of a claim about the chart that are about something else where they stand.
_ELSEWHERE: Final = ApartWords(
    {
        "strength_claim": (
            Apart("^力量", before=r"(?:[人手腿腳]|自己|團隊|核心|肌肉|大家|朋友)的?$"),
            Apart(
                "凶$",
                before=r"^(?!.*[命盤格運]).*(?:[媽爸爺奶師狗貓他]|主管|老闆|對方|[說講]話|[口語]氣"
                r"|太太|先生|同事|客戶|房東|鄰居|教練)[^,]{0,4}$",
            ),
            Apart(
                "^偏[強弱]$",
                before=r"(?:英文|數學|國文|物理|化學|自然|社會|[理文]科|聽力|口說|寫作|閱讀"
                r"|基礎|[口語]氣|態度|音量|訊號|光線)[^,]{0,3}$",
            ),
            Apart("強$", after="^勢"),
            # 「□,親近的意思比較強」 weighs what a relation means.
            Apart(r"(?:意思|意味|感覺|互動|連結|默契)(?:很|較|比較)強$"),
            # 「好勝心比較強」 is a trait.
            Apart(
                r"(?:[心感慾]|要求|能力|執行力|行動力)"
                r"(?:很|太|最|較|比較|特別|非常|過|不夠|夠)[強弱]$"
            ),
            Apart("^格局", before=r"(?:房子?|屋|室|住家|新家|空間|隔間)[^,]{0,4}$"),
            Apart("^格局", after=r"^不好用|^用"),
        ),
        "written_growth_stage": (
            Apart("^墓地$", before="[去掃]$"),
            Apart("^墓地$", after="^[看走掃]"),
        ),
        "written_elements": (
            Apart("^缺水$", before="^(?!.*[命盤字行柱])", after="^的?時"),
        ),
        # The next clause explains the word: 「□,相剋在這裡也可以是自律的來源」.
        "written_relation": (
            Apart("[,，]相[剋生合沖]$", after="^(?:在這裡|的意思|是指|這個)"),
        ),
        "written_structure": (
            Apart(
                "^透出$",
                before=r"(?:[口語]氣|眼神|表情|話|臉上|窗|聲音|文字)[^,]{0,4}$",
            ),
        ),
        # An amount, and a number to call.
        "written_year_or_age": (
            Apart(
                "^[0-9]{4}$", after=r"^(?:元|塊|字|步|公尺|公克|大卡|題|名|次|cc|ml)"
            ),
            Apart("^[0-9]{4}$", before=r"(?:打|撥|專線|電話)$", after="^(?!年)"),
        ),
    }
)
#: An approved help line that also looks like a year. Alone, 1955 is a year. It is a
#: number where somebody calls or asks it, beside its name, and where it answers.
_THE_YEAR: Final = re.compile(
    r"^(?:[那這當]?[一整]?年|之?前後|之[前後]的|以[前後來]|出生|生的|起(?!來)|開始"
    r"|畢業|入學|結婚|的(?!電話|專線|熱線|號碼|專員|人員|志工|(?:服務|接聽)時間))"
)
_LINES_BEFORE: Final = re.compile(rf"(?:{ONE_LINE}{AND_ONE_MORE})+$")
_LINES_AFTER: Final = re.compile(rf"^(?:{AND_ONE_MORE}{ONE_LINE})+")
_IN_BRACKETS_AFTER: Final = re.compile(r"^\([^()]{0,20}\)")
_ASKED: Final = (
    r"(?:問(?![題世])|請教|找(?![到出回])|洽|聯[絡繫]|諮詢|查[詢證]|求[助證]"
    r"|申訴|檢舉|通報|致電|記[下住]|存[好下])"
)
_CALLED: Final = re.compile(
    r"(?:打(?![從破拚算擊開造])|撥|電話|專線|熱線|號碼)[^0-9,]{0,6}$"
    rf"|{_ASKED}(?:給|過|一下|看看?)?$|{_ASKED}[^0-9,]{{1,6}}(?:或者?|和|跟|與|、)$"
    rf"|{NAME_OF_A_LINE}(?:專線)?的?(?:電話|號碼)?[(:是]?$"
)
_ANSWERS: Final = re.compile(
    rf"^\(?{NAME_OF_A_LINE}|^是[^,0-9]{{0,8}}(?:{NAME_OF_A_LINE}|專線|熱線|電話)|^[這那的]?[個支條]?"
    r"(?:電話|專線|熱線|號碼|專員|人員|志工|(?:服務|接聽)時間)|^(?:提供|受理)"
    r"|^(?:[都也會就能]|可以|隨時|全天|24小時|白天|晚上|上班時間){0,4}"
    r"(?:有人接(?![手班下管])|接聽|打得通|撥打|[打撥](?=$|[,。!?;、]|去|過去|電話)|問(?![題世到])"
    r"|[諮查]詢|申訴|是?免費|不用錢|找人[聊談說問幫]|(?<=[以會能])(?:[談聊幫教]|告訴|陪你|派人)"
    r"|[存記][在進到起下])"
)
_TOWARDS: Final = re.compile(r"(?:(?<![方傾走])向|跟)$")
_ADDRESSED: Final = re.compile(
    r"^(?:詢問|問|說|查|求|申訴|投訴|檢舉|反[映應]|諮詢|請教|確認|了解|通報)"
)
#: 「你的命不好」 is a verdict, 「不必解讀成命不好」 is none.
_LOT: Final = re.compile(r"^(?:好命|壞命|命)")
_START_OF_CLAUSE: Final = re.compile(r".*[,，。!?;\n]")
#: 「有些名字聽起來很吉利」 is about the names, not about the chart.
_NAME_SOUNDS: Final = re.compile(
    r"(?:名[字稱]|叫法|字眼|用詞)(?:(?![你命盤格局運])[^。!?;\n]){0,24}"
    r"(?:聽起來|看起來|看似|字面上?)[^,。!?;\n]{0,3}$"
)
_OF_THE_CHART: Final = re.compile(r"[命盤]|格局|八字")

_GEJU_AS_FINAL: Final = re.compile(
    rf"(?P<claim>就是|正是|確定|確實|無疑|必然|屬於).{{0,6}}(?P<object>{_FACT})"
    rf"|{_FACT}.{{0,6}}?(?P<verdict>就是|確定|定論|無疑|已經成立|成立|沒有疑問"
    rf"|(?:不用|不必|無庸)懷疑)"
)
# What is said about a shensha up to the end of the sentence.
_AFTER_SHENSHA: Final = re.compile(rf"{_FACT}([^。！？!?\n{_FACT}]{{0,60}})")
_LEADS_TO: Final = re.compile(
    r"會|是|將|讓|使|令|代表|表示|意味|主|帶來|容易|導致|所以|小心|注定|保佑|能|有"
)
_OUTCOME: Final = re.compile(
    r"意外|孤[獨單寡老]|離婚|分手|外遇|破財|血|死|小人|災|禍|受傷|不順|不利|吉利"
    r"|大吉|凶|好運|壞運|倒楣"
    r"|發財|財|錢|損失|偷|喜事|好事|壞事|麻煩|爭執|運|升|貴人|逢凶化吉|化解|富|旺"
    r"|感情不|婚姻不|桃花運|生病|官司|失敗|成功|順利|平安|福|保護|守護|出名|成名"
    r"|當官|考上|傷害|病痛|剋|單身|異性緣"
    r"|(?:無|沒有?)[^,，]{0,3}緣|出家|晚婚|早婚|再婚|不婚|[結離]婚|姻緣|子女|懷孕"
    r"|添丁|得子|生子|喜訊|弄[璋瓦]|厄難|困厄|口舌|是非|風流|[豔艷]遇|刀傷|外傷"
)
_TERM_OWNED: Final = tuple(
    re.compile(pattern)
    for pattern in (
        # 「你有／你是／你的…」 and 「這張盤有…」
        rf"你們?(?:[^，。！？；、,!?;\n{_FACT}{_TERM}]{{0,6}}"
        rf"(?:有|是|的|帶|坐|見|屬於|走|具備|擁有)(?:一?[個顆種]|著|了|到)?)?{_TERM}",
        rf"(?:這張|這個|你的|此|本)命?盤[^，。！？；,!?;\n]{{0,4}}(?:有|是|帶|坐|見"
        rf"|出現|屬於)(?:一?[個顆]|著|了)?{_TERM}",
        # A position owning or touching the term, in either order.
        rf"(?:{_POSITION}[上中裡的]?|(?:{_POSITION}|[每各]一?柱){_ITSELF})"
        rf"(?:{_OWNS}|剛好|正好|也|就|都|出現|著|了|到|於|一個){{0,4}}{_TERM}",
        rf"{_TERM}(?:剛好|正好|就|也|都)?(?:坐|落|出現|位於"
        rf"|在)[^，。！？,!?\n]{{0,3}}{_POSITION}",
    )
)
_POSITION_OWNS_FACT: Final = re.compile(
    rf"([年月日時])[柱干支主元](?:[上中裡的]|{_ITSELF})?"
    rf"(?:{_OWNS}|剛好|也|就|出現|著|了|到|於|一個){{0,4}}"
    rf"({_FACT})"
)
_IN_BRACKETS: Final = re.compile(r"[（(]([^（()）]+)[)）]")
#: A finding has a direction of its own, also one that rests on a shensha.
_ITS_DIRECTION: Final = re.compile(
    r"(\{\{fact:(?:before\.|after\.)?signal\.[a-z0-9_.]{1,70}\}\}[^。!?;\n]{0,4}?)"
    r"(?:是|屬於?|偏|為)(?:一項)?(?:不利|有利)(?:的(?:依據|提醒|一面))?(?=[,。]|$)"
)
_READER: Final = re.compile(
    r"你|閣下|當事人|這[張個份]命?盤|[此本]盤|[此本]命盤|這[張個份]八字|這個人"
)
_PRIVATE: Final = re.compile(r"[\ue000-\uf8ff]")
_MARKUP: Final = re.compile(
    r"https?:|www\.|\w\.(?:com|net|org|tw|cn|io)\b|</?[a-z!]|\[[^\]\n]{0,80}\]\(|`"
    r"|\*\*|^#{1,6} |[{}\ue000-\uf8ff]",
    re.MULTILINE,
)


def _positions(fact_id: str) -> frozenset[str]:
    """The pillars a fact id names, such as `relation.month_hour.branch_clash`."""
    return frozenset(re.split(r"[._]", fact_id)) & frozenset(_PILLAR_OF.values())


def pillars_by_fact(facts: Iterable[Fact]) -> Mapping[str, frozenset[str]]:
    """The pillars each finding stands on: those of its evidence."""
    return {
        fact.id: frozenset[str]().union(
            *(
                _positions(code)
                for code in cast("tuple[str, ...]", fact.params.get("evidence", ()))
            )
        )
        for fact in facts
        if fact.category == "signal"
    }


def _misplaced_fact(
    text: str, cited: list[str], pillars: Mapping[str, frozenset[str]]
) -> bool:
    """「日柱有{{fact:pillar.month.stem}}」: the fact belongs to another pillar."""
    for match in _POSITION_OWNS_FACT.finditer(text):
        before = text[: match.start(2)]
        fact_id = cited[before.count(_FACT)]
        is_day_master_root = match[0].startswith(("日主", "日元")) and "root" in fact_id
        places = pillars.get(fact_id, _positions(fact_id))
        is_unknown = not places and "signal." in fact_id and fact_id not in pillars
        if not (_PILLAR_OF[match[1]] in places or is_unknown or is_day_master_root):
            return True
    return False


def uncited_terms(text: str, facts: Mapping[str, frozenset[str]]) -> frozenset[str]:
    """The terms on the chart that the text explains without a fact that names them.

    `facts` as in `find_unsupported_claims`.
    """
    codes = _PLACEHOLDER.findall(text)
    named = frozenset[str]().union(
        *(facts.get(code, frozenset()) for tag, code in codes if tag == "fact")
    )
    named |= {_PART_OF[code] for code in named & _PART_OF.keys()}
    terms = {code for tag, code in codes if tag == "term"}
    return frozenset(terms - named - GENERAL_TERMS.keys())


def find_unsupported_claims(
    text: str,
    *,
    kind: str,
    facts: Mapping[str, frozenset[str]],
    pillars: Mapping[str, frozenset[str]] = MappingProxyType({}),
) -> frozenset[str]:
    """The reasons why one section may not be shown; empty when it may.

    `kind` is `answer`, `limited` or `term`; `facts` maps each fact id of the chart to
    the term codes that fact names. `pillars` are those of `pillars_by_fact`; without
    them a finding is taken to stand where the text says.
    """
    if _PRIVATE.search(text):
        # They would be taken for the marks below.
        return frozenset({"markup"})
    placeholders = _PLACEHOLDER.findall(text)
    cited = [code for tag, code in placeholders if tag == "fact"]
    terms = {code for tag, code in placeholders if tag == "term"}

    marked = _PLACEHOLDER.sub(lambda m: _FACT if m[1] == "fact" else _TERM, text)
    squeezed = break_words("".join(fold(marked).split()))
    if kind == "term":
        squeezed = _without_old_names(squeezed, terms)
    found = {
        category
        for category, pattern in _WRITTEN_FACTS
        if any(
            not _is_told_apart(category, squeezed, match)
            for match in pattern.finditer(squeezed)
        )
    }

    def add_if(category: str, is_found: bool) -> None:
        if is_found:
            found.add(category)

    add_if("too_many_placeholders", len(placeholders) > MAX_PLACEHOLDERS)
    add_if(
        "unknown_placeholder", not set(cited) <= set(facts) or not terms <= TERM_CODES
    )
    add_if("markup", bool(_MARKUP.search(_PLACEHOLDER.sub("", fold(text)))))
    add_if("term_owned", any(pattern.search(squeezed) for pattern in _TERM_OWNED))
    add_if("shensha_outcome", _tells_outcome(_only_shensha(text, facts)))
    if kind == "term":
        add_if("fact_in_term", bool(cited))
        add_if("reader_in_term", bool(_READER.search(squeezed)))
        return frozenset(found)
    add_if("no_fact", not cited)
    add_if("term_not_cited", bool(uncited_terms(text, facts)))
    add_if("misplaced_fact", _misplaced_fact(squeezed, cited, pillars))
    cites_geju = any("geju" in facts.get(code, ()) for code in cited)
    add_if("geju_as_final", cites_geju and _is_final(squeezed))
    return frozenset(found)


def _without_old_names(text: str, terms: Iterable[str]) -> str:
    """「咸池」 in quotes, in the text that explains 桃花（咸池）."""
    for code in terms:
        for old_name in _IN_BRACKETS.findall(fold(TERMS.get(code, ""))):
            text = text.replace(f"「{old_name}」", "")
    return text


def _is_help_line(before: str, after: str) -> bool:
    if _THE_YEAR.search(after):
        return False
    after = _IN_BRACKETS_AFTER.sub("", _LINES_AFTER.sub("", after))
    before = _LINES_BEFORE.sub("", before)
    return bool(
        _CALLED.search(before)
        or _ANSWERS.search(after)
        or (_TOWARDS.search(before) and _ADDRESSED.search(after))
    )


def _is_told_apart(category: str, text: str, match: re.Match[str]) -> bool:
    before = text[max(0, match.start() - 40) : match.start()]
    after = text[match.end() : match.end() + 6]
    clause = _START_OF_CLAUSE.sub("", before)
    if _ELSEWHERE.fit(category, clause, match[0], after):
        return True
    if match[0] in HELP_LINES:
        return _is_help_line(clause, text[match.end() : match.end() + 40])
    if category != "strength_claim":
        return False
    if _LOT.search(match[0]) and is_denied(clause):
        return True
    return bool(_NAME_SOUNDS.search(before)) and not _OF_THE_CHART.search(after)


def _only_shensha(text: str, facts: Mapping[str, frozenset[str]]) -> str:
    """The text with a mark for each shensha and no other placeholder."""

    def mark(match: re.Match[str]) -> str:
        code = match[2]
        return _FACT if code in SHENSHA or "shensha" in facts.get(code, ()) else ""

    told = _ITS_DIRECTION.sub(r"\1", fold(text))
    return "".join(_PLACEHOLDER.sub(mark, told).split())


def _tells_outcome(text: str) -> bool:
    """A shensha said to bring something about, unless those very words are denied."""
    for match in _AFTER_SHENSHA.finditer(mark_questions(text)):
        said = match[1]
        for outcome in _OUTCOME.finditer(said):
            before = said[: outcome.start()]
            leads = [lead.start() for lead in _LEADS_TO.finditer(before[-14:])]
            offset = max(0, len(before) - 14)
            denied = is_denied(before) or any(
                is_denied(before[: offset + lead]) for lead in leads[-1:]
            )
            if leads and not denied:
                return True
    return False


def _is_final(text: str) -> bool:
    """A geju candidate presented as settled."""
    for match in _GEJU_AS_FINAL.finditer(mark_questions(text)):
        groups = ("claim", "object") if match["claim"] else ("verdict",)
        if not any(is_denied(match.string[: match.start(name)]) for name in groups):
            return True
    return False
