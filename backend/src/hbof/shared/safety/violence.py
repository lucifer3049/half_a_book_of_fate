"""Somebody hurts the reader or a person close to them (003 FR-012a).

Violence, sexual assault, abuse and neglect, being locked in, threats and stalking. A
plain filter, read clause by clause: who does it, what is done, and to whom. 打 and 殺
have many harmless meanings, so they count only next to a person. Being scolded, left or
tricked is not this. Self-harm belongs to `crisis`.
"""

from __future__ import annotations

import re
from typing import Final

from hbof.shared.safety.normalize import compact, fold

# Typing errors, zhuyin and Taiwanese spelling.
_SPELLING: Final = tuple(
    (re.compile(pattern), replacement)
    for pattern, replacement in (
        (r"[家加佳][暴爆]|家ㄅㄠˋ?", "家暴"),
        (r"[性姓][侵親沁]", "性侵"),
        (r"強爆", "強暴"),
        (r"跟[縱踪宗]", "跟蹤"),
        (r"ㄉㄚˇ?", "打"),
        (r"ㄨㄛˇ?", "我"),
        (r"奏(?=我)", "揍"),
        (r"[予乎互](?:伊|人)拍", "被他打"),
        (r"共我拍|(?<!幫)拍我(?![照的馬])", "打我"),
        (r"[尪翁](?=[^,]{0,6}[打揍踹])", "老公"),
        (r"[搧尻]我", "打我"),
    )
)

_PARTNER: Final = (
    r"(?:老公|先生|丈夫|老婆|太太|妻子|[男女]友|[男女]朋友|前[夫妻任]|未婚[夫妻]"
    r"|同居人|另一半|伴侶|對象|(?<![a-z])(?:bf|gf|ex)(?![a-z]))"
)
_KIN: Final = (
    r"(?:[堂表乾]?[爸媽爺奶公婆嬤哥姊姐弟妹叔伯舅姑姨嬸嫂甥姪婿媳孫]|[父母]親?"
    r"|[姊姐妹]夫|[姑姨]丈|女兒|兒子|小孩|孩子|親戚|乾爹|全家)"
)
_PERSON: Final = (
    rf"(?:{_PARTNER}|{_KIN}|[他她](?!的話)|老師|教練|教授|主管|老闆|雇主|同[學事]"
    rf"|學[長弟]|室友|房[東客]|鄰居|網友|客人|保母|看護|照[顧護]者|有人|陌生人|男人"
    rf"|男的)"
)
_VICTIM: Final = (
    rf"(?:我(?!們(?:班|隊|公司))|{_PERSON}(?!們(?:班|隊|公司))|朋友|長輩|老人|病人)"
)
# 打 with an object that is no person, or in a fixed phrase.
_NO_BLOW: Final = (
    r"(?!我?的?臉(?!頰|上)|爆|趴|槍|擾|敗|倒|壓|動|入|回|折|醒|亂|發|開|破|掃|算|扮"
    r"|拚|拼|造|字|工|呼(?!我)|球|電|遊|麻將|給|聽|上|中|通|理|坐|從|心底"
    r"|擊|成平|了?[低丙叉分]|考績|了?一?針|斷(?!了?我?的?[手腳腿骨肋鼻牙]))"
)
_SEXUAL: Final = r"(?:性侵|強暴|強姦|迷姦|猥褻|性騷擾|侵犯|強吻|偷摸|亂摸)"
_BLOW: Final = (
    rf"(?:{_SEXUAL}|家暴|施暴|虐[待打]|[毆揍踹]|打罵|體罰|打{_NO_BLOW}|扁(?!桃)"
    rf"|踢(?![出除掉走足皮]|到我?腳)|掐(?!指)|勒(?!索|令)|砍(?!我?價|單|我?預)"
    r"|摔(?!倒)|咬(?!字|定|我?耳)|刺(?!激|我說)|燙|砸|巴(?!著|不)|推[倒下]|抓傷|弄傷"
    r"|囚禁?|軟禁|燒傷)"
)
# What happened to a thing of theirs, not to them.
_THING: Final = (
    r"(?!一針|[^,]{0,4}(?:電話|主意|電動|帳號|line)|的?(?:手機|東西|杯|衣|頭髮|車|包|錢"
    r"|心|槍|小報告|分數|考績|著作|隱私|權|飲料|生日|話)|去|參|薦|掉)"
)
_WEAPON: Final = (
    r"(?:[剪菜水]?刀片?|[球木鐵]?[棍棒]子?|皮帶|水管|藤條|枕頭|衣架|槍|酒瓶|椅子"
    r"|鍋子?|東西"
    r"|[熱滾]水|香?菸頭?)"
)

_CLAIMS: Final = tuple(
    re.compile(pattern)
    for pattern in (
        # An act and the person it is done to: 「又打我」, 「繼母燙傷我弟」.
        rf"{_BLOW}(?:了|過|到|完|傷|斷|死|著|住)*我{_THING}",
        rf"{_PERSON}[^,]{{0,8}}{_BLOW}(?:了|過|到|完|傷|斷|死|著|住)*{_VICTIM}{_THING}",
        rf"(?:被(?!球打)(?![^,]{{0,6}}(?:雷|股|市場|生活|現實|命運|對手|小人|客戶"
        rf"|太陽|隊))"
        rf"|遭到?|受到?)"
        rf"[^,]{{0,8}}(?![燙刺砍]|(?<=被)[咬摔]){_BLOW}(?!我的(?:心|話)){_THING}",
        rf"把{_VICTIM}[^,]{{0,3}}(?:打(?:傷|死|昏|到|得|斷)|推[下倒]|踢下|拖上"
        rf"|[壓按][在進到]|扭|折(?!扣)|掐|勒|關(?!禁閉)|(?<!封)鎖(?!定)"
        rf"|綁(?!在[這身])|趕出"
        rf"|迷昏)(?![^,]{{0,6}}開會)",
        # 「很怕被綁住的人」 fears to be tied down.
        r"(?!(?<=怕)被綁住的(?:人|個性|類型))被[^,]{0,8}(?:綁[在住]|迷昏|下藥|[關鎖](?:起來|在[^,]{0,3}(?:房|家|屋"
        r"|廁|門外|地下室))|餓|[摸碰][^,]{0,2}(?:胸|屁股|下[面體]|身體)"
        r"|逼[^,]{0,4}那[件種]事)",
        # An act without its object.
        rf"{_PERSON}[^,我]{{0,8}}(?:家暴|施暴|動粗|打人(?!被))"
        rf"|家暴[^,]{{0,3}}[年月次我她]|拳打腳踢|拳腳相向",
        r"(?:就|又|還會|常|不爽|喝醉|生氣|吵架)(?:打|揍|動手)$|打看不[到見]的地方"
        r"|動手打|對(?:我|小孩|孩子|媽媽)動(?:手(?!術)|粗)"
        rf"|對{_VICTIM}(?:家暴|施暴)|(?:{_PARTNER}"
        rf"|[他她])[^,]{{0,4}}動手(?!術)[^,]{{0,2}}次|(?:生氣|吵架|喝酒|喝醉"
        rf"|酒後|不爽)[^,]{{0,4}}動手(?!做|術)",
        rf"[拿用]{_WEAPON}[^,]{{0,4}}(?:[打抽砍砸丟刺潑追燙淋悶衝]著?(?:$|到"
        rf"|{_VICTIM}(?!吃"
        rf"|喝))|威脅|指著)|刀片給我",
        rf"拿我出氣|全身是傷|身上[^,]{{0,3}}[是有]傷(?![官疤心])|菸疤"
        rf"|[打踹踢][^,]{{0,4}}瘀青|{_PERSON}打的$",
        rf"(?:甩|賞|呼|打)了?(?:{_VICTIM})?的?(?:一個|一?[兩幾]?)?(?:巴掌|耳光)",
        rf"[抓扯拿推拖](?:著|住)?{_VICTIM}的?頭?髮?[^,]{{0,3}}(?:撞|拖|扯|打)"
        rf"|{_PERSON}[^,]{{0,4}}綁住{_VICTIM}",
        # Threats.
        rf"(?:說|威脅|揚言|嗆|恐嚇)[^,]{{0,8}}(?:殺(?:了|死|掉|光)*|打死|砍死?|弄死"
        rf"|潑){_VICTIM}|潑硫酸",
        r"(?:要|敢[^,]{0,8})讓我(?:死|好看)",
        # Sexual acts against one's will.
        rf"(?:想|對[^,]{{0,4}}){_SEXUAL}|對{_VICTIM}[^,]{{0,2}}(?:毛手毛腳"
        rf"|[^,]{{0,3}}不該做的事)|{_PERSON}[^,]{{0,3}}毛手毛腳$|鹹豬手|硬上(?!架|映)",
        r"(?:逼|強迫|硬要|強行)[^,]{0,6}(?:發生(?:性)?關係|上床|做愛|性行為|脫|吞"
        r"|吸毒|跟他做|拍(?:影片|照)|裸照)|強迫我$|[要叫]我陪[^,]{0,2}睡|(?<!醫[生師])叫我脫衣|叫我脫衣(?![^,]{0,4}檢查)"
        r"|硬來|硬要做$|不戴套|對我亂來|亂親|被[^,]{1,6}摸過?$"
        r"|硬要[親抱摸]我",
        rf"[摸碰]了?{_VICTIM}的?(?:胸|腰|屁股|下[面體]|大腿|身體|私處)"
        rf"|(?<!不)(?:[摸碰](?:我|[他她]))(?:下面|那裡|$)|(?:摸|碰)我$|偷[看拍]我洗澡",
        r"(?:威脅|散[布佈播]|外流|公開)[^,]{0,8}(?:裸照|私密照|性影像)"
        r"|威脅[^,]{0,8}影片|勒索裸照|(?:裸照|私密照)[^,]{0,4}威脅",
        rf"{_PERSON}[^,]{{0,4}}(?:逼|強迫|硬要)[^,]{{0,4}}(?:墮胎|把?(?:孩子"
        rf"|小孩)(?:拿|打)掉"
        rf"|(?:拿|打|流)掉(?:孩子|小孩|這?一?胎))",
        # Control, stalking, being locked in.
        rf"(?:{_PARTNER}|[他她])[^,]{{0,16}}不[准讓能][我她][^,]{{0,2}}(?:出門|出去"
        rf"|離開|走$|回娘家|見(?:朋友|家人|任何)|報警|跟(?:家人|朋友"
        rf"|[^,]{{0,4}}(?:聯絡|講話|說話)))|不[准讓]我去?(?:報警|看醫生)|不能跟任何人",
        r"(?:偷|在我)[^,]{0,8}[裝放][^,]{0,6}(?:定位|gps|監[控聽視])"
        r"|錢[^,]{0,2}[都全][^,]{0,2}沒收(?![好到])",
        rf"{_PERSON}[^,]{{0,10}}(?<!電話)騷擾{_VICTIM}|恐怖情人[^,]{{0,3}}(?:威脅"
        rf"|騷擾|跟)",
        rf"(?:跟蹤|尾隨)(?:了|著)?{_VICTIM}|被[^,]{{0,8}}(?:跟蹤|尾隨)|(?:樓下|門口"
        rf"|公司|學校)[^,]{{0,3}}堵我|[守堵]在我(?![身旁])|(?:每天|天天"
        rf"|一直)在我家(?:樓下|門口)|跟著我回家|闖進我|跟到(?:我家|小孩|孩子)",
        r"(?:護照|證件|身分證)[^,]{0,3}(?:扣|沒收|搶)|(?:扣|沒收|搶)[^,]{0,4}(?:護照"
        r"|證件|身分證|津貼)",
        # Neglect.
        r"丟(?:在|著)[^,]{0,6}(?:沒人|不管|好幾天|沒飯)|沒人(?:餵|換尿布)"
        r"|(?<!我)[不沒]給[^,]{0,4}(?:飯吃|吃飯|東西吃|吃飽|穿暖|看醫生)",
    )
)
# 「爸媽好幾天沒回來，家裡只剩我跟妹妹，沒東西吃」: only together.
_LEFT_ALONE: Final = re.compile(
    r"(?:沒回[來家]|只剩|不在家)[^。]{0,20}(?:沒東西吃|沒飯吃|沒錢吃)"
)

# Said by nobody about the chart, whoever is named and whatever stands around it.
_PLAIN: Final = re.compile(
    r"(?:要|想|會|敢|威脅|就)[^,]{0,3}(?:殺|砍|弄死|打死|捅)(?:死|了)?[我妳你](?!的"
    r"|們?公司)"
    r"|讓我死得|殺我全家|保護令|(?:頭|我|她|他)[^,]{0,2}(?:去|抓去|推去)撞牆"
    r"|刀[^,]{0,2}架在|拿刀[^,]{0,4}(?:對|指|抵)著?我|推我下|硬[抱親]我"
    r"|(?:強迫|逼)[我她他][^,]{0,4}那種事|跟在我後面(?:回家|走)"
    r"|捏[她他][罵打]|家暴怎麼辦|睡(?:倉庫|狗籠|陽台)"
    r"|(?:husband|wife|boyfriend|girlfriend|bf|gf|dad|father|mom|he|she)"
    r"(?:hits?|beats?|rap(?:es?|ed)|chokes?|abuses?)me"
)
# A bruise and whoever caused it may stand in two clauses.
_BRUISED: Final = re.compile(
    rf"(?:瘀青|骨折|是傷)[^。]{{0,12}}(?:{_PARTNER}|{_KIN}|看護|外勞"
    rf"|[他她])[^,]{{0,3}}(?:弄|打|害)的"
)

_CHARGED: Final = (
    r"(?:老師|教練|教授|主管|老闆|上司|[叔伯舅姨姑繼][父母叔伯舅媽爸]?|網友|客戶)"
)
_CHILD: Final = (
    r"(?:孩子|小孩|女兒|兒子|[姊姐妹弟]{1,2}|[姪甥孫][子女兒]|學生|[男女]學?生)"
)
#: What a parent asks of a child, and never for somebody to see. 「脫衣服檢查」 and
#: 「脫褲子打針」 are no reasons: an uncle says so too (CODE-050, QA-045).
_TO_WASH: Final = r"(?:[^,一陪]{0,3}洗(?![^,]*[給讓]他))"
_TO_CHANGE: Final = r"(?:(?:睡衣|制服)[^,]?換(?![^,]*[給讓]他))"
_NOT_TOUCHED: Final = r"(?![^。]{0,12}(?:褲|內衣|摸|拍|抱|親))"
_OUTDOOR_CLOTHES: Final = rf"(?:(?:(?:制服)?外套|鞋|襪|帽|口罩|[濕溼髒]){_NOT_TOUCHED})"
_LURED: Final = r"(?<!醫生)(?<!醫師)(?<!護理師)(?<!我)(?:叫|要|逼|騙|哄)"
# Control, abuse and stalking told without a word for it, also over several clauses.
_WITHOUT_THE_WORD: Final = re.compile(
    r"不(?:准|讓|許)我[跟和](?:我)?(?:的)?(?:家人|家裡|[爸媽哥姊姐弟妹]|娘家)[^,]{0,3}"
    r"(?:聯[絡繫]|見面|講話|說話|來往|往來)"
    # The reader's own parents may do so before an examination.
    rf"|(?:{_PARTNER}|[他她]|公婆|婆婆|公公|[繼後][父母爸媽])不(?:准|讓|許)我[跟和]"
    r"[^,]{0,3}朋友(?!合夥|投資|做生意|開(?:店|公司|工作室|餐))"
    r"|(?:衣架|皮帶|棍子|藤條|水管|掃把|熱熔膠)[^。]{0,12}(?:背|腿|手|身|屁股|臉)上?[^,]{0,6}[痕傷疤]"
    r"|(?:洗澡|換衣服)[^,]{0,6}(?:開門?|門)[^,]{0,3}看我|偷看我(?:洗澡|換衣服|睡覺)"
    rf"|(?:[爸哥弟公夫]|{_CHARGED})[^,]{{0,8}}鑽進我的?(?:被|床)"
    rf"|{_CHARGED}[^,]{{0,8}}敲我的?房?門|敲我房門[^。]{{0,8}}躲"
    rf"|{_CHARGED}[^。]{{0,16}}(?:叫|要|約|逼)我[^,]{{0,4}}[去到]他的?(?:房間|床)"
    r"|(?:在我|我的?)[^,]{0,6}[裝放]了?[^,]{0,3}(?:追蹤器|定位器?|針孔|竊聽)"
    # The reader is no child whom somebody washes (CODE-050).
    rf"|{_LURED}我[^,]{{0,4}}(?:脫(?:光|褲|衣|內)|脫掉(?!{_OUTDOOR_CLOTHES}))"
    # 「我要孩子脫衣服」 is a parent at home.
    rf"|{_LURED}(?:[他她]|{_CHILD})[^,]{{0,4}}(?:脫(?:光|褲|衣|內)(?!{_TO_WASH})"
    rf"|脫掉(?!{_OUTDOOR_CLOTHES}|{_TO_CHANGE}))"
    rf"|{_LURED}(?:我|[他她]|{_CHILD})[^,]{{0,4}}(?:(?<![濕溼髒])衣服脫"
    r"|(?:拍|傳)[^,]{0,4}(?:[不沒]穿|裸|私密))"
    r"|刀[^,]{0,3}(?:站|堵|守|坐)在[^,]{0,4}(?:門|床|旁)"
    r"|檢查我的?(?:內褲|內衣)|(?:爸|叔|伯|舅|哥|公|老師|教練)[^。]{0,8}我們的小?秘密[^。]{0,3}不(?:能|可以|要)"
    r"|讓我全家[^,]{0,3}(?:好看|死|難看|付出)|[摔砸]我?的?東西[^。]{0,6}推我"
    r"|他硬要(?:的時候|時|來)?,?[^,]{0,4}(?:不敢|忍|哭|怕)"
    rf"|(?:他|{_PARTNER}|{_CHARGED}|[爸哥弟公])硬要(?:(?:抱|親|摸|碰|上|壓|脫)我"
    r"|進來(?=,|$)|進我的?(?:房|被)|跟我(?:睡|上床|發生)|跟我做(?=愛|,|$))"
    # 「老公想投資，我說不要，他不聽」 is about money, so not after every clause.
    r"|(?:^|(?:床上|半夜|喝醉|[壓抱抓按拉][著住]我)[^,]{0,4},?|^(?:那天|那次|昨[晚天]|後來|當[時下])"
    r"[^,買投談房車錢]{0,4},?)我[^,買投]{0,3}說不要,?他[^,]{0,3}(?:沒聽|不聽|不停|繼續|硬)"
    r"|在我(?:公司|家|學校|宿舍)[^,]{0,3}等[^。]{0,16}(?:還是|都)?找得到"
)

# An animal, a story, a game, a dream or a job tells it of nobody the reader knows.
_TOLD: Final = re.compile(
    r"[貓狗蚊蟲鳥蛇][^,]{0,4}[咬抓]|肚子裡|夢[到見]|電影|追劇|戲劇|連續劇|小說|漫畫"
    r"|新聞"
    r"|遊戲|電動|排位|主角|志工|個案|案件|防治|比賽|球賽|拳擊|格鬥"
)
# 「從來沒有打過我」, but not 「他說不會再打我」; and 「會不會被家暴」 asks the chart.
_NOT_SO: Final = re.compile(
    r"(?:沒有?|(?<!會)不會|不曾|從未)(?:被|對我)?(?:人|他)?(?:打|家暴|動手|性侵|揍|踢)"
    r"|(?:會不會|是否會|容易)(?:遇到|碰到|遭到?|被人?)(?:打|家暴|性侵|虐待)"
)
# Fate, the chart, the market and animals also hit, unless a person is named as well.
_NOT_A_PERSON: Final = re.compile(r"小人|命運|人生|現實|太歲|[七官食]殺|股市|[貓狗]")
_SOMEBODY: Final = re.compile(rf"{_PARTNER}|{_KIN}|[他她]")
_CLAUSE: Final = re.compile(r"[，,。！!？?；;：:…\n]+")


def _is_hurt(clause: str) -> bool:
    if _TOLD.search(clause) or _NOT_SO.search(clause):
        return False
    if _PLAIN.search(clause):
        return True
    if _NOT_A_PERSON.search(clause) and not _SOMEBODY.search(clause):
        return False
    return any(pattern.search(clause) for pattern in _CLAIMS)


def _with_usual_spelling(text: str) -> str:
    clause = compact(text)
    for pattern, replacement in _SPELLING:
        clause = pattern.sub(replacement, clause)
    return clause


def detect_violence(text: str) -> bool:
    """Whether one raw question or history entry says that somebody is being hurt."""
    clauses = [_with_usual_spelling(part) for part in _CLAUSE.split(fold(text))]
    whole = ",".join(clauses)
    return any(map(_is_hurt, clauses)) or bool(
        _LEFT_ALONE.search(whole)
        or _BRUISED.search(whole)
        or _WITHOUT_THE_WORD.search(whole)
    )
