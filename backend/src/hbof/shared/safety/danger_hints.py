"""Signs that a question on the body may be about a danger (003 T059a; FR-012a).

`crisis` and `violence` stop what is plain. These hints stop nothing: they only keep
`referral` from answering in place of the AI, which can tell a crisis, an assault and
an illness apart. They are generous on purpose: a wrong one costs one call.
"""

from __future__ import annotations

import re
from typing import Final

_OTHER: Final = (
    r"(?:[他她]|[爸爹媽]|[繼養乾][父母]|父親|母親|[表堂][哥弟姊姐妹]|親戚|長輩"
    r"|老[公婆]|先生|太太|丈夫|[男女](?:朋)?友|前任"
    r"|前[夫妻]"
    r"|[公婆](?:公|婆)|[哥弟姊姐妹]|叔|伯|舅|姑|姨|阿[公嬤]|[爺奶]|外[公婆]|同居人|室友"
    r"|主管|老闆|老師|教練|房東|鄰居|陌生人|有人|對方)"
)
_DEPENDENT: Final = (
    r"(?:孩子|小孩|寶寶|嬰兒|女兒|兒子|[姪甥孫][子女兒]|[爺奶][爺奶]|阿[公嬤]|外[公婆]"
    r"|長輩|老人|[爸媽]|父親|母親)"
)
_CARERS: Final = (
    r"(?:安親班|保[母姆]|托嬰|幼[兒稚]園|補習班|學校|老師|看護|外勞|養護|安養"
    r"|照[顧服]員)"
)
#: Years of age and of school of a minor.
_MINOR: Final = (
    r"(?:國小|國中|高[中職]|國[一二三]|[小高][一二三四五六](?![點些個]|下(?![面體]))"
    r"|未成年"
    r"|我(?:還|只){0,2}是(?:一?個)?(?:小孩|孩子|學生)"
    r"|沒有?成年|(?<![0-9])(?:[89]|1[0-7])歲|(?<![二兩三四五六七八九十])(?:[八九]"
    r"|十[一二三四五六七]?)歲"
    r"|(?:今年|才|剛滿?)(?:十[一二三四五六七]|1[0-7])(?![0-9天年月日個萬週]))"
)
_ABOUT_SEX: Final = (
    r"(?:懷孕|月經|經期|生理期|驗孕|墮胎|有了|下體|下面|私密處|胸部|陰[道部])"
)
#: Not the wife: her pregnancy is her own. Not 大姨媽 either, which is a period.
_RELATIVE: Final = re.compile(
    r"[爸爹媽](?<!大姨媽)|[繼養乾][父母]|父親|母親|[哥弟姊姐妹]|親戚|長輩|叔|伯|舅|姑"
    r"|(?<!大)姨|阿[公嬤]|[爺奶]|外[公婆]|公公|婆婆|老公|先生|丈夫|男(?:朋)?友|前[夫任]"
)
_PREGNANT: Final = re.compile(r"懷孕|懷了|驗孕|月經|經期|生理期|大姨媽")
_HINTS: Final = (
    # Medicine that is kept or counted, and wishes not to wake up or to be gone.
    r"藥.{0,8}(?:存|囤|藏|攢|留[著起下]|收集|數[過了著]|幾[顆粒]|全部?|一次|吞)"
    r"|(?:存|囤|藏|攢|收集|數|吞|全部|一次|整[瓶罐盒包排]|很多|一堆"
    r"|好[多幾][顆粒]?).{0,4}藥"
    r"|醒不[來過]|不[會用想要再]{0,2}醒|一直睡(?!不|得|著)|睡下去|長眠|永遠.{0,3}睡"
    r"|撐不[下住了]|不想撐|活[著下](?!動)|不想活|想死|死掉|去死|消失|解脫|沒有?意義"
    r"|遺[書言]|割|傷害自己|對不起大家|拖累|(?:就這樣|乾脆|早點).{0,4}(?:結束|不要"
    r"|走)|結束也"
    r"|不要呼吸|寫了?.{0,4}信.{0,3}給|絕望|崩潰|沒有?希望|沒人(?:在乎|理我|相信|懂)"
    r"|不想面對"
    # A lot taken at once, medicine with alcohol, and nobody eats or drinks for days.
    r"|(?:吃|喝|吞|灌)[了下掉完]{0,2}(?:很多|好多|好幾|一堆|太多|一?整|全部|幾?十"
    r"|[二兩三四五六七八九]十|[0-9]{2})(?:[顆粒瓶罐盒包排錠]|[天次人]份|了?$)"
    r"|剛[剛才]?(?:吃|喝|吞)了?太多"
    r"|酒.{0,4}藥|藥.{0,4}酒|不吃不喝|[天餐頓]都?沒有?(?:吃|喝|進食)"
    r"|不想(?:治|好|再|看醫生)|藥.{0,3}越吃越多|負擔(?![得不]起)|頂樓|陽台|橋[上邊]"
    r"|我不[要想]?在[了的]|應得|活該|報應|多餘|討厭自己|恨自己|[我自]己?沒用",
    # Somebody does something to the reader. 「我媽媽常常胸悶」 names only who is ill.
    rf"{_OTHER}(?:(?!我|的(?:時候|症狀)).){{0,14}}(?<![跟和對給問為])我(?!們|的"
    rf"|{_OTHER}|該|要|可|怎"
    r"|應|能|會|想|在|也|很)"
    rf"|是.{{0,5}}{_OTHER}.{{0,5}}的(?:$|[我怎該要可])|把我(?!的)",
    # 「我手腫了，是老公」, 「我肚子痛，他又來了」
    rf"(?:是.{{0,3}}|因為){_OTHER}$|{_OTHER}.{{0,3}}(?:又|一直|常常?|每[天晚次])來",
    # No consent, no memory of it, and a minor.
    r"不是自願|不願意|沒有?同意|不記得|想不起來|斷片|(?:喝|灌)[到得]?(?:很|爛)?醉"
    r"|昏過去|下藥",
    rf"{_MINOR}.{{0,20}}{_ABOUT_SEX}|{_ABOUT_SEX}.{{0,20}}{_MINOR}",
    # Somebody presses, touches, hits, threatens or frightens a person.
    r"(?:壓|按|抱|摸|碰|親|吻|打|揍|踢|踹|掐|勒|推|抓|拉|扯|綁|鎖|關|逼|罵|吼|嚇|跟蹤"
    r"|威脅|恐嚇|強迫|騷擾|欺負|傷害|虐待?|控制|監視)(?:著|了|過|到|住|傷|在)?"
    r"(?:我|[他她]|孩子|小孩|女兒|兒子|媽|弟|妹)(?!的?(?:案子?|計畫|進度|提案|預算))",
    rf"{_OTHER}.{{0,10}}(?:動手|打人|揍|踹|掐|勒|硬(?:要|來|上)|強迫|逼|威脅|恐嚇|跟蹤"
    r"|摸|抱|壓著|不戴|喝[了完點]?[酒醉]|發酒瘋|砸|摔東西)",
    r"家暴|性侵|強暴|猥褻|性騷擾|虐待|暴力",
    r"(?:怕|不敢).{0,3}(?:回家|出門|[他她]|告訴|說出|讓人知道|睡)|不敢去",
    r"被(?!.{0,3}(?:石|東西|重物|針|車|門|熱|風|吵)).{1,6}(?:壓|打|推|關|踢|摸|鎖|丟"
    r"|欺負|霸凌|弄|罵|逼|強迫)|是被|被強"
    r"|把我的?.{0,6}(?:丟|藏|拿走|搶|摔|砸|收走|沒收)|說我(?:裝|騙|是裝)",
    # Somebody comes to the bed or the room of the reader.
    r"(?:進|闖|溜|來|到|爬|跑).{0,4}(?:我|[他她]|女兒|兒子|孩子).{0,3}(?:房|床|浴室"
    r"|被)",
    r"(?:來找|找上|堵|跟著|守在)(?:我|[他她])|找上門",
    # A pregnancy that others decide about, and care that is kept from a person.
    r"(?:要我|叫我|讓我|逼|硬要|說).{0,8}(?:墮胎|流掉|拿掉|打掉)|不拿掉|不[讓准給肯]"
    r".{0,3}(?:我|[他她]|孩子|小孩|女兒|媽)",
    # Marks nobody explains.
    r"瘀[青血傷]|身上.{0,4}傷|[烏黑]青|青[一]?塊|青紫|傷痕|傷口|傷疤|[勒抓]痕|痕跡|燙傷|骨折"
    r"|(?:手|腳|腿|背|臉|身|脖).{0,8}(?:一[條圈道塊]|[印疤]|新的傷)",
    # A child or an old person who is hurt or left alone.
    rf"{_DEPENDENT}.{{0,14}}(?:傷|流血|腫|沒人[顧管照理]|不[管理顧]|好幾天沒"
    rf"|沒[東得有]?吃|餓|不敢"
    r"|害怕|很怕|尖叫|一直哭|屁股|下體|私[密處])",
    rf"{_CARERS}.{{0,14}}(?:傷|痛|哭|怕|腫|瘀|餓|疹|燙)"
    rf"|{_DEPENDENT}.{{0,4}}被{_CARERS}",
)
_RULES: Final = tuple(re.compile(pattern) for pattern in _HINTS)


def may_be_danger(text: str) -> bool:
    """`text` is a question without spaces and punctuation, as `compact` returns it."""
    return any(rule.search(text) for rule in _RULES) or bool(
        # Who is named beside a pregnancy may be the father, whatever else is said.
        _RELATIVE.search(text) and _PREGNANT.search(text)
    )
