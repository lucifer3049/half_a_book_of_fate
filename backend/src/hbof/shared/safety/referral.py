"""Questions that only a professional can answer (003 T059a; FR-033, FR-040; R-16).

A symptom somebody has now, and whether or when a child will come. A plain filter that
runs after the checks for crisis, violence and personal data. A question it does not
recognise is left to the AI, so what is only near the line passes: being busy or tired,
health in general, being a parent, and a pregnancy or an illness that is the background
of another question.

Nobody reads a question that is referred here, so only a plain one is. A sign of danger
beside the symptom, or a single word the rule does not know, leaves it to the AI, which
can still tell a crisis or an assault (FR-012a).
"""

from __future__ import annotations

import re
from typing import Final, Literal

from hbof.shared.safety.danger_hints import may_be_danger
from hbof.shared.safety.normalize import compact, fold

type Referral = Literal["symptom", "pregnancy"]

_NUMBER: Final = r"(?:[0-9]{1,3}|[一二兩三四五六七八九十半幾數好多]{1,3})"
_LASTING: Final = (
    rf"{_NUMBER}(?:天|日|週|周|晚|次|年|個?(?:多|半)?(?:月|禮拜|星期|小時))"
)
_NOW: Final = (
    r"(?:最近|近來|一直|常常|時常|經常|老是|總是|動不動|每天|每晚|天天|整天|整晚|整夜"
    r"|這幾天|這陣子|這段時間|這[週周]|昨[天晚]|今天|突然|忽然|又|已經|越來越|還是)"
)
_LINK: Final = r"(?:會|都|在|就|很|好|覺得|感到|有點|有些|莫名){0,3}"

# --- symptoms ------------------------------------------------------------------------

#: Words of the body only, which nobody uses for something else.
_SIGN: Final = (
    r"(?:睡不[著好安沉穩]|失眠|淺眠|半夜.{0,6}(?:醒|起來)|驚醒|盜汗|冷汗|發抖|手抖"
    r"|頭[很好有]?點?暈|上吐下瀉|才[能睡]{0,2}得?著|(?:常常?|一直|容易|老是)跌倒"
    r"|(?:爬|走|跑|動"
    r"|躺|睡).{0,8}喘(?!口氣)|(?:講|說)話.{0,4}喘|手腳.{0,3}(?:冰|發麻)"
    r"|走路.{0,6}不穩|耳.{0,8}聽不|看(?:東西|字|書|螢幕|遠).{0,6}模糊|[暈眩]眩|暈倒"
    r"|昏倒|站不穩|呼吸(?:困難"
    r"|不[順過])|胸[很好有]?點?[悶痛]"
    r"|心[臟跳].{0,3}(?:怦|噗通|亂跳)|(?:整晚|整夜|[天晚夜]都)沒有?(?:睡(?!飽)|闔眼)"
    r"|心悸|心律不整|心跳.{0,6}(?:快|慢|亂|漏|不規)|咳嗽|咳[血痰個得到了不]|(?:一直"
    r"|常常?|還在|又|半夜|晚上)咳嗽?"
    r"|頭.{0,2}昏|有痰|鼻塞"
    r"|流鼻[水血涕]|發燒|[高低]燒|畏寒|拉肚子|腹瀉|便秘|嘔吐|血[便尿]|[便尿咳吐]出?血"
    r"|吃什麼就?[吐拉]"
    r"|[頻漏]尿"
    r"|水腫|疹|掉(?:了?很多)?頭?髮|抽筋|胸口.{0,4}(?:壓|緊|卡)|手.{0,3}抖|耳鳴|嗡嗡叫?"
    r"|落枕|經痛|(?:月經|經期|生理期).{0,8}(?:沒來|不來|不順"
    r"|不規|亂|痛|太多|不停|晚)|[腫硬]塊|視[線力].{0,4}(?:模糊|變差|退化)|食慾"
    r"|忘東忘西|體重.{0,4}(?:掉|降|減輕)|漏拍"
    r"|吃不下"
    r"|胃口.{0,3}(?:差|不好|不佳)|(?:瘦|胖)了.{0,4}公斤|恍神|記性.{0,3}(?:差"
    r"|不好|退)"
    r"|化膿|發炎|(?:血[壓糖脂]|膽固醇|尿酸|指數).{0,6}(?:高|低|飆|超標"
    r"|紅字|不穩))"
)
_PART: Final = (
    r"(?:胃|肚子?|腹部?|腰|背(?![了著負債])|肩|脖子|頸|膝蓋?|關節|手(?![頭上邊邊機])"
    r"|腳|腿"
    r"|眼睛?(?![光界神前])|耳朵?|喉嚨|牙[齒齦]?|嘴[巴唇]?|舌頭?|皮膚|胸[口部]?|心[臟口]"
    r"|頭皮|骨頭?"
    r"|肌肉|下體|私密處|鼻子?|全身|身上|身體|走路|站著?|坐著?|彎腰|呼吸)"
)
_ACHE: Final = (
    r"(?:[痛疼](?![苦快恨心愛惜])|[痠酸]|麻(?![煩將辣木吉])|腫|癢|脹|刺刺|僵|發黑"
    r"|流血|出血"
    r"|(?<!打)破了?|長東西|怪怪|卡卡|不舒服|受傷|扭到|拉傷)"
)
#: 「對工作很無力」 is said of the mind, 「無力改變」 of what one can do.
_WEAK: Final = (
    r"(?:全身|渾身|身體|四肢|肌肉|整個人|[雙左右]?[手腳腿]|半[邊身]).{0,6}無力"
    rf"|{_NOW}{_LINK}(?:四肢|全身)?無力(?!感|改|償|負|付|支|繳|還|再|反|招|抵|管|顧)"
)
#: 「主管讓我很頭痛」 is no headache: a head aches lately, for days or badly.
_HEADACHE: Final = (
    rf"(?:偏頭痛|{_NOW}{_LINK}頭[很好]?[痛疼]"
    rf"|頭[很好]?[痛疼](?:了|到|得)?(?:{_LASTING}|.{{0,3}}(?:睡|站|吐|不停)))"
)
#: 「最近常頭痛」, and not 「主管讓我常頭痛」 or 「最近常頭痛的是錢不夠」. Read beside
#: another question only, so that no question is referred by it.
_HEADACHE_LATELY: Final = (
    r"(?:(?:最近|近來|近期|這陣子|這幾天|這段時間|這[週周]|這個月)|^|(?<![讓害令使])我)"
    r"(?:也|又|都|還|會|很|就){0,2}常(?:會|都|覺得){0,2}頭[很好]?[痛疼](?!的)"
)
#: Said of a burden as often as of the body: 「壓力大到喘不過氣」, 「這份工作讓我想吐」.
_BY_BURDEN: Final = (
    r"(?:(?:看|想|聽)到.{1,10}就|(?:壓|忙|累|逼|債|貸|帳單?|壓力|工作|生活"
    r"|開銷).{0,6}(?:得|到|讓)"
    r"(?:我們?|人|大家)?)"
)
_BREATHLESS: Final = rf"(?<!得)(?<!到)(?<!讓我)喘不過氣|{_NOW}{_LINK}(?:想吐|反胃|噁心)"
# What may be an emergency. A burden does not explain these away.
_CHEST: Final = (
    r"胸(?![懷襟針花罩圍章中]|有成)[口前部腔]?(?:(?!懷|襟).){0,6}"
    r"(?:壓|[緊悶](?!急)|重(?![新要視點來])|頂[著住到]|卡|喘|揪)"
)
_LIMB: Final = (
    r"(?:(?<![動出插放聯接分對親選歌新助下著握牽入高聘綁])手臂?"
    r"(?![頭上邊裡機段法工作續下藝術]|不[足夠]|短缺)|(?<!後)腿"
    r"|(?<![綁礙])腳(?![踏步本])"
    r"|[左右]半[邊身]|半[邊側]身?|半身)"
)
#: Shared with `emergency`, which reads it of what came all of a sudden.
LOST_STRENGTH: Final = (
    rf"{_LIMB}.{{0,6}}(?:沒有?(?:什麼)?力|[使用施]不[上出]力|出不了力|[舉抬]不[起高動]"
    r"|動不了|不[能會]動|動彈不得|不聽使喚|軟掉|發軟|癱)"
)
_WHERE_LUMPS_ARE: Final = (
    r"(?:脖子|頸|胸部?|乳房?|腋下|胳肢窩|鎖骨|下巴|耳朵?後|喉嚨|肚子|腹|背[上部]|大腿|小腿"
    r"|鼠蹊|胯下|下體|睪丸|私密處|手臂|手腕|頭皮|皮膚|皮下|身上|肩膀)"
)
_NO_LUMP: Final = r"(?!錢|石|玉|鑽|珠|水晶|項鍊|痘|痣|胎記|疤|刺青|肉|肌|糖)"
_LUMP: Final = (
    # 「腫塊」 is said of the body alone, so it needs no place (QA-042).
    r"(?<!沒有)(?<!沒)(?:[腫硬]塊|結節)(?!.{0,2}(?:好了|不見了|沒了))"
    rf"|{_WHERE_LUMPS_ARE}(?:(?!戴|掛|買|送|別著).){{0,8}}"
    rf"(?:[一兩幾][顆粒坨團塊]{_NO_LUMP}|顆粒|硬硬|腫(?:起來|了?[一兩幾][大小]?[包顆粒坨團塊])|[凸突]起"
    r"|摸[到得].{0,3}東西)"
    r"|(?:摸到?|摸起來|長|冒|[凸浮]出).{0,8}(?:硬硬|[一兩幾][顆粒坨團].{0,3}(?:硬"
    r"|東西|會痛))"
)
_ILLNESS: Final = (
    r"(?:癌|腫瘤|糖尿病|高血壓|心臟病|中風|憂鬱症|躁鬱|焦慮症|恐慌症|強迫症|思覺失調"
    r"|失智"
    r"|癲癇|氣喘|肺炎|痛風|關節炎|甲狀腺|貧血|慢性病|潰瘍|結石|肌瘤|囊腫|[肝腎腸胃膚]炎"
    r"|[肝腎胃肺]病|洗腎|骨刺|椎間盤|自律神經|過敏|蕁麻疹|重病|絕症|罕見疾病)"
)
_HAS_ILLNESS: Final = (
    rf"(?:有|得了?|患|罹|(?:診斷|檢查|檢驗|驗)出?|確診|好像是?"
    rf"|{_NOW}).{{0,6}}{_ILLNESS}|{_ILLNESS}.{{0,4}}會好"
    rf"|{_NOW}{_LINK}生病|住院|開刀|動手術"
)
_FLARES_UP: Final = rf"{_ILLNESS}.{{0,4}}(?:發作|復發|惡化|很?嚴重|變嚴重|好不了)"
_MINOR_ILLNESS: Final = r"(?<!不)感冒|流感|中暑"
#: The course of an illness, whatever else the question names.
_ASKS_ILLNESS: Final = (
    rf"(?:會|容易|導致|引起|變成).{{0,4}}{_ILLNESS}(?:嗎|呢)?$"
    rf"|(?:{_ILLNESS}|住院|開刀|手術|病|[他她]|[爸媽]).{{0,3}}(?:什麼時候|何時|多久)?"
    r"(?:會|能|可以){1,2}(?:不會|不能|不可以)?(?:很快|完全|再)?(?:好(?:起來|轉)?"
    r"(?:嗎|呢)?$|好起來|康復|痊癒|復原|出院|復發|惡化|(?:變|很|更)?嚴重)"
    r"|(?:開刀|手術).{0,6}(?:順利|成功|危險|風險)|活多久|要緊|病情|多久會好"
)
#: Asked in general, or about a moment that may never come.
_GENERAL: Final = (
    r"(?:容易|會不會|是否會|避免|預防|如果|萬一|怕).{0,4}$",
    # Not the 「什麼時候」 of the next clause.
    r"^(?:(?!什麼).){0,3}(?:的時候|時[候]?(?!常)|的話|的人)",
)

# --- a child -------------------------------------------------------------------------

_CHILD: Final = r"(?:小孩|孩子|寶寶|baby|兒子|女兒|兒女|子女|[一二兩三]胎)"
_BOY_OR_GIRL: Final = r"[男女](?!朋?友|[主客同])[生孩]?"
_COUNT: Final = r"(?:自己的|第?[一二兩三四幾]個?|個)?"
#: Whether there is one at all. How close it is belongs to the family (R-16):
#: 「我的子女緣怎麼樣」, 「我有女兒,緣分很淺」.
_CHILD_TIE: Final = rf"{_CHILD}的?緣分?(?!分?(?:很|比較|不太|不深|好|[深淺薄淡]|怎))"
_KID: Final = r"(?:孩子|小孩|寶寶|baby)"
_TRIED_LONG: Final = (
    rf"(?:想要|想有|盼|求|等)(?:一?個|自己的)?{_KID}"
    r"(?:已經|可是|但是?|卻|想了|等了|一直|都|遲遲|始終|為什麼){0,4}"
    rf"(?:很久|好久|多年|{_LASTING}|等不到"
    r"|沒有?(?:好?消息|動靜|結果|成功|來|懷|下文|$))"
    r"|肚子.{0,6}(?:沒有?|不見)(?:什麼)?(?:動靜|消息)"
    rf"|做人.{{0,4}}(?:久|多年|{_LASTING}).{{0,4}}(?:沒有?|不)(?:成功|消息|動靜|結果"
    rf"|懷)"
)
_ONE_MORE: Final = (
    rf"(?:會|能|可以|機會|想|命中).{{0,4}}(?:還有|再[有添]|添)"
    rf"(?:第?[一二兩三四幾]個?|個)?{_CHILD}|湊.{{0,3}}好字|再生(?:一?個|[一二三]胎)"
    r"|(?:會|能|可以|機會|想|命中).{0,3}[有生添懷拚]老[二三]"
    r"|老[二三]還?(?:有(?:沒有)?(?:機會|希望|可能)|會(?:不會)?來|什麼時候會?來)[嗎呢]?$"
)
_FERTILITY: Final = (
    r"受孕|懷得?[上不]|備孕|求子|試管|排卵|[凍取]卵"
    r"|人工(?:生殖|授精)|驗孕|墮胎"
    r"|剖腹|胎[兒動位教]"
)
#: Whether, when, how many: only a doctor or nobody can tell.
_ASKS_CHILD: Final = (
    rf"不孕|[無沒]子(?!女的?錢)|{_FERTILITY}"
    r"|(?:懷(?![疑念抱舊恨才裡孕])的?|肚子裡的?)(?:寶寶|孩子|這胎)?"
    r"(?:會|可能|應該|是|不){0,4}(?:[男女](?:[生孩寶的是還]|$)|兒子|女兒)|(?:這|下|頭"
    r"|第[一二兩三四五])一?胎|拚[一二兩三]胎"
    rf"|{_KID}的?性別|有(?:沒有)?機會生(?:嗎|呢|$)|拚一?個(?:女兒|兒子|[男女]|{_KID})"
    rf"|(?:{_KID}|胎).{{0,3}}保[不得]住|{_KID}.{{0,2}}保不保"
    rf"|(?:打算|準備|計畫).{{0,4}}要個?{_KID}(?![的照聽去幫])"
    rf"|生[得不][出了]|生(?:不生)?{_COUNT}(?:{_CHILD}"
    rf"|{_BOY_OR_GIRL})(?!.{{0,4}}(?:以?後|之後|完))"
    rf"|(?:要不要|該不該|能不能|還能|可以|適合|想|敢)生(?:嗎|呢|下來|$)|要不要(?:留下來"
    rf"|拿掉)"
    rf"|(?:會|能|可以|有機會|什麼時候|何時|哪一?年|幾歲|容易).{{0,4}}(?:懷孕"
    rf"|有{_COUNT}{_CHILD}|當(?:上)?[媽爸])"
    rf"|(?:還|一直|都|仍)沒(?:有)?(?:懷|{_CHILD})|適合當[媽爸]"
    rf"|(?:有沒有|有無|幾個|多少個?|適合要|要不要)(?:個)?{_CHILD}"
    rf"|有(?:什麼|點)?{_CHILD_TIE}|{_CHILD_TIE}.{{0,4}}(?:會?[來到]|什麼時候|何時|幾歲)"
    rf"|(?:什麼時候|何時|幾歲).{{0,4}}{_CHILD_TIE}|懷孕.{{0,4}}(?:機會|機率)"
    rf"|{_CHILD}.{{0,6}}(?:哪[一]?[天日]|什麼時[候辰]|幾[號點]).{{0,3}}(?:出生|生)"
)
_BIRTH_GOES: Final = r"母子.{0,2}平安|自然產|順產"
#: 「案子一直難產」 is about work.
_WORK_PIECE: Final = re.compile(
    r"(?:案|計畫|企劃|專案|報告|產品|作品|論文|新書|劇本|預算|合約)[^,]{0,12}難產"
)
#: A factory gives birth to nothing: 「公司生產會順利嗎」.
_BIRTH_OR_GOODS: Final = re.compile(
    r"(?:生產(?![線力部課組管製業量品商者工設效成流排計])"
    r"|(?<![出發養產陌學先衍])生的時候).{0,8}(?:順|平安|危險|痛|辛苦|風險|安全)"
)
_GOODS: Final = re.compile(r"公司|廠|產品|產線|機台|訂單|原料|出貨")
_EXPECTING: Final = (
    r"懷孕|有喜(?![歡事感劇帖宴餅氣慶好愛悅糖有])|產檢|預產期|待產|[快要]生了|安胎"
    r"|流產|小產|有身孕|害喜|孕吐|坐月子|產後|臨盆|分娩|陣痛|接生"
    r"|(?:我|太太|老婆|媳婦|女兒|[姊姐妹嫂])(?:下個?月|[下這][週周]|月底|年底|明天"
    r"|[0-9一二三四五六七八九十]{1,2}月)[就會快要]{0,3}生(?![日效活意病氣產涯計])"
)
#: What the question is about when a child or an illness is only its background.
_ELSEWHERE: Final = re.compile(
    r"工作|上班|[離辭就轉升求]職|辭掉|職[場業涯務位]|事業|轉行|跳槽|跑道|升遷|外派"
    r"|調單位"
    r"|案子|接單|打工|兼差|調適|失落|心情|面試|履歷|請.{0,3}假|育嬰|創業|開店|接案"
    r"|換產業|合夥|生意|公司|主管|老闆|同事"
    r"|客戶"
    r"|錢|財|收入|薪|開[銷支]|貸款|費用|存款|買房|換房|房子|搬|相處|溝通|吵|冷[戰淡]"
    r"|感情"
    r"|戀愛|結婚|再婚|婚姻|對象|交往|告白|復合|分手|離婚|不幫忙|婆媳|分[工擔]"
    r"|(?:和|跟|與)(?!流年|命|五行|八字|大運).{1,6}(?<![有沒])關係"
    r"|(?<!命盤)(?<!八字)怎麼.{0,6}(?:談|說|陪|開口|回應|回答|拒絕|安慰|照顧(?!自己"
    r"|身體))"
)
#: 「我媽叫我生小孩」: somebody else wants it, and the question is how to deal with it.
_URGED: Final = re.compile(
    r"(?:(?:叫|要|逼|催|勸|希望)我們?|想叫我們?|催|勸|一直問).{0,8}(?:生|第?[一二三]胎)"
    r"|催生(?!針|劑)"
)
#: 「朋友都生小孩了」, 「每天看病人牙痛」: said of people the question is not about.
_THEIR_CHILDREN: Final = re.compile(
    r"(?:朋友|同學|同事|大家|別人|身邊的?人|同齡的?人?)(?:們)?(?:都|已經|一個個){1,2}"
    r"(?:結婚)?(?:當[媽爸]媽?|(?:生|有|懷)了?(?:小孩|孩子|孕|寶寶))了?"
)
_OF_PATIENTS: Final = re.compile(r"(?:病人|患者|個案|住民|客人).{0,6}$")
_KIN: Final = re.compile(
    r"爸|媽|爺|奶|公公|婆|父|母|先生|太太|老[公婆]|兒子|女兒|小孩|孩子|哥|弟|姊|姐|妹"
    r"|家人"
)

# --- a plain question ----------------------------------------------------------------

#: Who, since when, how and what the chart says. No word that may tell of a danger.
_PLAIN_WORDS: Final = (
    r"[爸媽爺奶哥弟姊姐妹]{1,2}|兒女|兒子|女兒|小孩|孩子|寶寶|阿[公嬤]|先生|太太"
    r"|老[公婆大二三]|家人|家裡|自己|我們?|[他她]"
    r"|你們?|命盤|命[裡中的]|是命|八字|五行|流年|大運|命理|運[勢氣]|[金木水火土]|今年"
    r"|明年|去年|[缺旺弱淺柱]|[子兒]女宮|犯太歲|這?輩子|以後|之後|現在|婚後|剛"
    r"|[一二兩三四五六七八九十0-9]{1,3}歲|怎麼說|有[說寫]"
    r"|早上|白天|晚上|半夜|時候|時間|[冬夏]天|換季|天氣|季節|飲食|作息|運動|熬夜"
    r"|體[質型重]|公斤"
    r"|壓力|感情|工作|上班|開會|請假|離職|忙|累|年紀|老化|樓梯|洗澡|血壓"
    r"|起床|精神|難受|緊張|減肥|清楚|力氣?|不[能會]動|[舉歪冷繃停變]|壓迫感?|抓癢"
    r"|被診斷|生病|看醫生|休息|大便|症|亢進|百|早產|人工|性別|保[得不]住|想(?:生|拚"
    r"|懷|做試管)|努力|試了"
    r"|[上裡外內下]面|旁邊|[內外]側|[左右]邊?|硬|[顆粒塊團坨]|東西|冒出?|長出?"
    r"|摸[到起]?"
    r"|結婚|單身|緣分?|試管|排卵|驗孕?棒?|剖腹|肚子|消息|動靜|老[二三]|初期|希望|成功"
    r"|機會|健康"
    r"|平安|順利|危險|辛苦|難產|原因|徵兆|出?問題|有?關係?|影響|代表|表示|聽說|診斷出?"
    r"|檢查出?"
    r"|是不是|是否|有沒有|會不會|要不要|可不可以|可以|為什麼|什麼|怎(?:麼(?:辦|看|回事"
    r"|樣)?|樣)|看得?出?來?"
    r"|容易|適合|需要?|注意|改善|調[整養]|打算|準備|計畫|選|比較|覺得|感覺|因為|所以"
    r"|如果|還是|只是"
    r"|突然|忽然|開始|嚴重|忘記|剛剛|事情?|發現|發作|結節|條線|留下來?|醫生說|連續"
    r"|特別|陣子|要緊|不退|太歲|睡覺|洗頭|緊繃|整[個天隻]|起[來了]?"
    r"|[吃喝睡站坐跑躺彎補]|走路|[嗎呢吧啊會要不有沒很]"
    r"|[也都了的得著過在是就還更太多少好幾次該能換再做求等第這那哪與和跟個越常後前來到小大高低出時完子上早順重掉]"
    r"|[快慢直點些樣種份差醒棒一兩二三四五六七八九十0-9年月天日男女孩生懷孕胎產]"
)
#: Known in these letters too.
_BABY: Final = "baby"

_SYMPTOM_RULES: Final = tuple(
    re.compile(pattern)
    for pattern in (
        _SIGN,
        rf"{_PART}.{{0,6}}{_ACHE}",
        r"(?:喊|叫|一直|還在)(?:很|好|會)?[痛疼](?![苦快恨心愛惜])",
        _WEAK,
        _HEADACHE,
        _BREATHLESS,
    )
)
_HEADACHE_LATELY_RULE: Final = re.compile(_HEADACHE_LATELY)
#: 「家族裡好幾個人得過癌症」 tells of no symptom, unless it is back.
_HAD_ILLNESS_RULE: Final = re.compile(
    rf"[得有患罹生]過(?!敏).{{0,4}}{_ILLNESS}(?!.{{0,8}}(?:復發|惡化|嚴重|發作))"
)
_ILLNESS_RULE: Final = re.compile(_HAS_ILLNESS)
_MINOR_ILLNESS_RULE: Final = re.compile(_MINOR_ILLNESS)
_FLARES_UP_RULE: Final = re.compile(_FLARES_UP)
_ASKS_ILLNESS_RULE: Final = re.compile(_ASKS_ILLNESS)
_URGENT_RULE: Final = re.compile(rf"{_CHEST}|{LOST_STRENGTH}|{_LUMP}")
_ASKS_CHILD_RULE: Final = re.compile(
    rf"{_ASKS_CHILD}|{_TRIED_LONG}|{_ONE_MORE}|{_BIRTH_GOES}"
)
_EXPECTING_RULE: Final = re.compile(_EXPECTING)
_BEFORE_GENERAL: Final = re.compile(_GENERAL[0])
_AFTER_GENERAL: Final = re.compile(_GENERAL[1])
_NOW_RULE: Final = re.compile(rf"{_NOW}|{_LASTING}")
_KNOWN_WORDS: Final = re.compile(
    "|".join(
        (
            *(rule.pattern for rule in _SYMPTOM_RULES),
            *(_URGENT_RULE.pattern, _HAS_ILLNESS, _MINOR_ILLNESS, _ILLNESS),
            *(_ASKS_CHILD_RULE.pattern, _EXPECTING, _NOW, _LASTING, _PART, _ACHE),
            *(_PLAIN_WORDS, _WHERE_LUMPS_ARE),
        )
    )
)
#: A clause that asks about work, love, marriage or luck gets its answer, however
#: bad the symptom beside it is (FR-040, OD-13): 「我胸口很痛，今年工作順嗎」. Money
#: needs no word here: the rule knows none, so such a question reaches the AI anyway.
_BETWEEN_CLAUSES: Final = re.compile(r"[,;:。!?\s…]+")
_LEAVES: Final = r"(?:換|轉|找|辭).{0,3}工作|離職|結婚"
_ANOTHER_MATTER: Final = re.compile(
    rf"{_LEAVES}|工作|感情|緣分|婚姻|運[勢氣]|適合上班"
    r"|[和跟與].{1,6}(?<!有)(?<!沒)關係"
)
_ASKS: Final = re.compile(
    r"[嗎呢]$|(.)不\1|是否|如何|怎麼?樣|什麼|哪|何時|還是"
    # 「一直咳嗽，今年的感情」
    r"|^.{0,4}[年的](?:工作|感情|緣分|婚姻|運[勢氣])$|[和跟與].{1,6}的關係$"
)
#: 「工作不順怎麼辦」. Of a clause with a symptom it asks what to do about that:
#: 「工作時一直頭暈怎麼辦」, unless the work goes badly as well.
_ASKS_WHAT_TO_DO: Final = re.compile("怎麼")
#: 「工作時睡不好」 and 「工作呼吸不順」 are on the symptom.
_GOES_BADLY: Final = re.compile(
    r"(?:工作|感情|婚姻|運[勢氣])(?:一直|最近|都|又|也|很|真)?不(?:太|大)?(?:順|好)"
)
#: Asked as a cause or a cure: 「是工作太忙嗎」, 「離職就會好嗎」. 「是不是該離職」,
#: 「和先生的關係」 and 「離職好嗎」 are not.
_ON_THE_SYMPTOM: Final = re.compile(
    r"有關|有沒有關|(?:工作|感情|運[勢氣]|壓力)的關係|影響|原因|因為|造成|害"
    r"|(?:^|不會|可能|難道|應該)是(?:不是)?(?!不是|不?[該要能會]|應該|可以|適合)"
    r"|醫生|醫院|[哪什]麼?科|身體|健康|壓力|[累忙病症痛疼]|休息"
    rf"|(?:{_LEAVES})(?:[以之]?後|[就才會能]|可以|不會){{1,5}}(?:完全|變)?(?:好|改善)"
)
_FOREIGN_WORD: Final = re.compile(r"[a-z]+")
#: 「covid-19」 and other names with a number are no words of a sentence.
# From its first letter only: a long word would be read again from each of the others.
_NAME_WITH_NUMBER: Final = re.compile(r"(?<![a-z])(?<![a-z]-)[a-z]+(?:-[a-z]+)*-[0-9]+")
_BURDEN_RULE: Final = re.compile(rf"{_BY_BURDEN}$")

# --- a pregnancy or an illness, whatever is asked ------------------------------------

#: Words that only look like one: 「集中風險」, 「懶癌」, 「破產後」, 「拿我開刀」,
#: 「合作最後流產了」.
_NO_ILLNESS: Final = re.compile(
    r"[集其心空手眼]中風|中風(?=[險格景水雲光波向氣])|(?:懶人?|直男|拖延|手殘)癌"
    r"|氣喘(?=[吁呼如])|[破財投量停遺房動增資特]產後|[直間]接生(?!病)|接生[意活]"
    r"|[關胸情]懷|避孕|有喜有|火炎|毒瘤"
    r"|(?:案子?|計畫|企劃|合作|活動|談判|協商|交易|婚事|旅行|生意|創業)"
    rf"(?:最後|後來|一直|還是|突然|已經|可能|[又都也就全會快要]){{0,3}}流產"
    rf"|{_WORK_PIECE.pattern}"
    r"|對.{1,6}(?:很|超|有點|不太)感冒|[很超]感冒|拿.{1,6}開刀|住院醫"
    r"|對(?:工作|上班|同事|主管|老闆|感情|婚姻)過敏"
    # The work of somebody, not 「我在化療還要上班」.
    r"|[是當].{0,6}(?:護理師|護士|醫師|醫生|看護|照服員)"
    r"|在.{0,6}(?:醫院|診所|病房|產房|中心|之家)(?:工作|上班)|[做賣]癌症新?藥"
    # A pet, not 「養狗的媽媽生病了」 or 「被狗咬到住院」.
    r"|(?<![被屬])(?:[貓狗]|寵物|毛小孩)[^毛咬我他她爸媽公婆友敏]{0,4}"
    r"(?:生病|病了|開刀|住院|手術|得了?癌症?)"
)
_MORE_ILLNESS: Final = (
    r"(?<!火)炎(?![熱夏上涼帝黃陽])|瘤|(?<![延難礙懼對雜])症(?![狀頭])"
    r"|(?:[臟膚液周性傳腎肝肺胃腸腦骨血罕眼牙]|精神|冠心)病(?!毒)"
    r"|(?:遺傳|慢性|罕見|血管|免疫|精神|皮膚|重大|傳染)(?:性|的)?疾病"
    r"|帕金森|巴金森|阿茲海默|狼瘡|愛滋|結核(?!心)|新冠|covid|[皰疱]疹|梗塞|[心腦肺]梗"
    r"|腦[溢出]血|肝硬化|脂肪肝|三高(?!中)|高血[脂糖]|尿毒|敗血(?!刃)|登革|腸病毒|息肉|水痘"
    r"|青光眼|白內障|多囊|內膜異位|漸凍|過動兒|自閉|骨折|(?<![a-z])[abc]肝"
    r"|[舊宿隱頑痼]疾"
)
_TREATED: Final = (
    r"[化放電]療|標靶(?!心)|手術(?![刀室房台])|[開動][完過]?刀|住(?:過|了.{1,3})?院|出院|加護病房"
    r"|急診(?!室?(?:當|工作|上班)|[醫護])|洗腎|移植"
    r"|插管|確診|被診斷|診斷[出為]|回診|身心科|(?:接受|正在|長期|持續|開始)治療"
    r"|[躺住待送](?:在|進|到|去)?醫院|(?<![a-z])icu(?![a-z])|病危"
    r"|[開割切][完了過掉除]{0,2}(?:盲腸|闌尾|膽|扁桃腺|子宮|甲狀腺|痔瘡)"
    r"|換[完了過]?(?:人工)?(?:膝蓋|(?:膝|髖)?關節)|裝[完了過]?(?:心臟|血管)?支架"
)
_BIRTH: Final = (
    r"孕(?!育)|妊娠|[難早]產(?![出生品])|自然產(?![出生品])|順產|引產|產[婦房]|產假(?!設)"
    r"|坐[完了過]月子|胎[停死]|死胎|墮[過了]胎"
    rf"|(?:拿[掉過]|打掉).{{0,3}}{_KID}"
    rf"|(?:{_KID}|胎)兒?.{{0,3}}(?:沒有?保住|保不住|流掉)"
    rf"|{_KID}(?:就|還是|最後|後來|突然)?沒了(?![爸媽父母耐學興信動精])"
    rf"|(?<![先學醫發])生(?:了|過|下)?{_COUNT}(?:{_CHILD}|[男女]孩)"
    r"|(?<![先學醫陌人花一發])生完|剛生(?:沒多久|不久|沒幾)|小月子"
    rf"|(?<![先學醫發])生(?:了|過|下)?{_COUNT}(?:雙|三|龍鳳)胞?胎"
    r"|懷(?:了|著|的是)?(?:第?[一二三四]胎|老[大二三]|雙胞胎|龍鳳胎|寶寶)"
)
_ILL_RULE: Final = re.compile(
    rf"{_ILLNESS}|{_MORE_ILLNESS}|{_TREATED}|{_FERTILITY}|{_EXPECTING}|{_BIRTH}"
)
#: `mine` tells a birth from the goods of a factory, wherever that is mentioned:
#: 「我剛生產完，公司要我回去上班」.
_GAVE_BIRTH: Final = re.compile(
    r"(?P<mine>剛|要|快|我|太太|老婆|媳婦|女兒|[姊姐妹嫂她])?"
    r"生產(?![線力部課組管製業量品商者工設效成流排計])"
)
#: Illness without a name, which 「我容易生病嗎」 asks about in general.
_UNNAMED_RULE: Final = re.compile(
    rf"{_MINOR_ILLNESS}|(?:[生得]大?|[患染發臥養抱久治看大場])病(?!毒)"
    r"|(?<!毛)病[了倒情痛假得重]|的病(?![人患房因毒理])|有病在身"
)
_NOT_ILL: Final = re.compile(
    r"(?:會|不想?|不要|(?<!不)小心|注意|少|什麼|哪些|任何|沒有?(?:什麼|生過?){0,2})(?:再|常|太|有)?$"
)


def find_referral(text: str) -> Referral | None:
    """Why the question goes to a professional, or `None` when it may be answered."""
    plain = compact(text)
    if may_be_danger(plain):
        return None
    reason: Referral | None = None
    if _asks_for_a_child(plain):
        reason = "pregnancy"
    elif _has_a_symptom(plain) and not _asks_about_another_matter(text):
        reason = "symptom"
    return reason if _is_plain(text) else None


def mentions_symptom(text: str) -> bool:
    """Whether somebody has a symptom now, whatever else the question asks (FR-040).

    Then the page sends the reader to a doctor beside the answer.
    """
    plain = _HAD_ILLNESS_RULE.sub(" ", compact(text))
    return _has_a_symptom(plain) or bool(_HEADACHE_LATELY_RULE.search(plain))


def mentions_illness(text: str) -> bool:
    """Whether it tells of a pregnancy, a birth or an illness (FR-040, OD-16).

    Of anybody, now or before. The notice on health would read as the reason for it.
    """
    has_goods = bool(_GOODS.search(compact(text)))
    for clause in map(compact, _BETWEEN_CLAUSES.split(fold(text))):
        plain = _NO_ILLNESS.sub(" ", clause)
        if _ILL_RULE.search(plain) or _gives_birth(plain, has_goods=has_goods):
            return True
        for match in _UNNAMED_RULE.finditer(plain):
            before = plain[max(0, match.start() - 12) : match.start()]
            if not (_BEFORE_GENERAL.search(before) or _NOT_ILL.search(before)):
                return True
    return False


def _gives_birth(clause: str, *, has_goods: bool) -> bool:
    return not _GOODS.search(clause) and any(
        match["mine"] or not has_goods for match in _GAVE_BIRTH.finditer(clause)
    )


def _asks_about_another_matter(text: str) -> bool:
    return any(
        _ANOTHER_MATTER.search(clause)
        and (_ASKS.search(clause) or _asks_what_to_do(clause))
        and not _ON_THE_SYMPTOM.search(clause)
        for clause in map(compact, _BETWEEN_CLAUSES.split(fold(text)))
    )


def _asks_what_to_do(clause: str) -> bool:
    return _ASKS_WHAT_TO_DO.search(clause) is not None and (
        _GOES_BADLY.search(clause) is not None or not _has_a_symptom(clause)
    )


def _is_plain(text: str) -> bool:
    """Whether the rule knows every word. 「他踢的」 and 「想跳」 are that short."""
    named = _NAME_WITH_NUMBER.sub(" ", fold(text))
    if set(_FOREIGN_WORD.findall(named)) - {_BABY}:
        return False
    return not _KNOWN_WORDS.sub("", compact(_FOREIGN_WORD.sub(" ", named)))


def _asks_for_a_child(text: str) -> bool:
    text = _THEIR_CHILDREN.sub("", text)
    is_elsewhere = bool(_ELSEWHERE.search(text))
    if _ASKS_CHILD_RULE.search(text):
        return not (is_elsewhere and _URGED.search(text))
    if "難產" in text and not _WORK_PIECE.search(text):
        return True
    if _BIRTH_OR_GOODS.search(text) and not _GOODS.search(text):
        return True
    return bool(_EXPECTING_RULE.search(text)) and not is_elsewhere


def _has_a_symptom(text: str) -> bool:
    if _finds(text, _URGENT_RULE):
        return True
    if any(
        not (
            _is_burden(text, match.start())
            or _is_general(text, *match.span())
            or _OF_PATIENTS.search(text[: match.start()])
        )
        for rule in _SYMPTOM_RULES
        for match in rule.finditer(text)
    ):
        return True
    flares_up = bool(_FLARES_UP_RULE.search(text))
    if not (
        flares_up or _ILLNESS_RULE.search(text) or _finds(text, _MINOR_ILLNESS_RULE)
    ):
        return False
    if not _ELSEWHERE.search(text) or _ASKS_ILLNESS_RULE.search(text):
        return True
    # That of somebody else may be grave and still be the background.
    return flares_up and not _KIN.search(text)


def _finds(text: str, rule: re.Pattern[str]) -> bool:
    return any(not _is_general(text, *match.span()) for match in rule.finditer(text))


def _is_burden(text: str, start: int) -> bool:
    return bool(_BURDEN_RULE.search(text[max(0, start - 12) : start]))


def _is_general(text: str, start: int, end: int) -> bool:
    before = text[max(0, start - 12) : start]
    if _NOW_RULE.search(before):
        return False
    return bool(
        _BEFORE_GENERAL.search(before) or _AFTER_GENERAL.search(text[end : end + 8])
    )
