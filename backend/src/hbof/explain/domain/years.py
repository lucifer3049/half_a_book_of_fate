"""Years in AI text (003 T059a; FR-034, FR-035; research R-16).

A verdict about a year needs the finding of that year and topic, and any year but this
one and the next is named by its code only. The luck pillars have a theme and are
neither good nor bad, nothing is told in units below a year, and the body never stands
next to a year. What is general about this year and the next (their theme, advice, a
question) needs no finding.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Iterable, Iterator, Mapping
from dataclasses import dataclass, replace
from functools import cached_property
from types import MappingProxyType
from typing import Final, Literal

from hbof.shared.safety.denial import is_denied, mark_questions
from hbof.shared.safety.normalize import fold
from hbof.shared.safety.scope import nobody_knows

_CITED: Final = re.compile(r"\{\{fact:([a-z0-9_.]{1,80})\}\}")
_CANDIDATE: Final = re.compile(r"^(?:before|after)\.")
_FINDING: Final = re.compile(r"^signal\.y(?P<year>\d{4})\.(?P<topic>[a-z]+)\.")
_RELATION: Final = re.compile(r"^liunian\.(?:current|next)\.relation\.")
_PLACEHOLDER: Final = re.compile(r"\{\{[^{}]{0,90}\}\}")
_FILLED: Final = "□"
#: What may stand beside a time that opens a sentence: 「接下來三個月來說,」.
_FEW_WORDS: Final = 5
#: The fact sheet lists the findings of ten years, from this one on.
_LISTED_YEARS: Final = 10
_SENTENCE: Final = re.compile(r"[。!?;\n]+")
#: The colon of a placeholder does not end a clause.
_CLAUSE: Final = re.compile(r",|:(?![a-z0-9_.]{1,80}\}\})")

# --- words for a time ----------------------------------------------------------------

_NUMBER: Final = r"(?:[0-9]{1,2}|[一二兩三四五六七八九十幾數]{1,3})"
#: Two years or more, or a number nobody names.
_SEVERAL: Final = (
    r"(?:[2-9]|[1-9][0-9]|[二兩三四五六七八九十幾數][一二三四五六七八九十]{0,2})"
)
_THIS_OR_NEXT: Final = re.compile(r"(?P<this>今年|本年)|(?P<next>明年(?!後))")
#: 「這一年」 after the code of a year.
_THAT_YEAR: Final = re.compile(r"[這那該當](?:一)?年(?![頭輕紀])|同一年(?!出生)")
_THOSE_YEARS: Final = re.compile(rf"[這那]{_SEVERAL}年")
_LATER_YEAR: Final = re.compile(
    rf"後年|明後年|(?<!每)隔(?:一)?年|來年|翌年|下一年|{_SEVERAL}年(?:之|以)?(?:後|內)"
    rf"|(?:再)?(?<!超)過(?:了)?{_NUMBER}年|(?:再|忍|撐|熬)[等忍撐熬]?[個過]?{_NUMBER}年"
    rf"|等[上個]?{_SEVERAL}年"
)
_YEARS_AHEAD: Final = re.compile(rf"{_SEVERAL}年(?:之|以)?(?:後|內)")
#: No year of the reader: taking turns, money put aside for long, what went on for
#: years, and a question told back that the chart leaves open.
_NO_LATER_YEAR: Final = re.compile(
    rf"(?:(?<![這那])一年[^,、]{{0,3}}[回去到輪換在][^,、]{{0,6}}[,、]?|(?:過年|除夕|回[^,]{{0,4}}家|去[^,]{{0,4}}家)[^,]{{0,4}},)"
    r"隔(?:一)?年"
    rf"|{_SEVERAL}年(?:之|以)?(?:後|內)[^,]{{0,3}}(?:用|動|花)[^,]{{0,3}}的(?:錢|存款|資金)"
    rf"|再過{_NUMBER}年,你(?:還)?(?:願意|受得了|想|要|撐得住)[^,]{{0,6}}嗎"
    rf"|過了?{_NUMBER}年(?:都|也)?(?:還是?沒|仍|才發現|還記得)"
    rf"|你(?:問|想知道|想問)[^,]{{0,8}}{_SEVERAL}年(?:之|以)?(?:後|內)[^,]{{0,3}}是否[^,]{{0,20}},"
    r"(?:命盤|這裡|本站)(?:沒有?|看不出|不能|無法|只列出)"
    # Told back to a reader who asked 「還是要再等幾年」, and nothing said of them:
    # 「不必先打定主意再等幾年，至於是否會升遷，命盤不能斷定」.
    rf"|(?:不必|不用|不需要)先?(?:打定主意|決定)要?再?等[上個]?{_SEVERAL}年"
    r"(?=$|,由你決定$|,至於是否[^,]{1,8},命盤(?:不能|無法)(?:斷定|判斷|保證)$)"
    # What the list holds, after a code: 「未來三年內就只列出這一年」.
    rf"|(?:未來|接下來)?{_SEVERAL}年(?:之|以)?內[^,]{{0,2}}(?:只|沒有?)(?:有)?列出[^,]{{0,4}}(?=$|,)"
)
#: Known long before, and no forecast: 「孩子三年後上大學」, 「房貸五年後還完」.
_KNOWN_DATE: Final = re.compile(
    rf"(?:孩子|小孩|兒子|女兒|弟弟|妹妹|爸媽?|媽媽?|父母|先生|太太|老[公婆]|你|[房車貸]貸|貸款|合約|租約|保單|簽證)"
    rf"(?:再)?{_SEVERAL}年(?:之|以)?後(?:就|要|才|會)?"
    r"(?:上(?=[小國高大]|幼|學)|[讀念升](?=[小國高大])|考(?=大學|高中|會考|學測|指考)|畢業|入學|退休|到期|滿期?|還[完清]|繳[完清]|當兵)"
    # 「再兩年房貸就還完了」
    rf"|再過?{_SEVERAL}年(?:之?後)?,?(?:孩子|小孩|兒子|女兒|[房車]貸|貸款|合約|租約)[^,]{{0,3}}"
    r"(?:上(?=[小國高大]|幼|學)|畢業|入學|到期|還[完清]|繳[完清])"
)
#: 「看不出能保證三年內存到頭期款」. What comes behind it stands for itself.
_CANNOT_TELL_BY_THEN: Final = re.compile(
    r"(?:看不出|無法|不能|沒辦法|不(?:會|能)?(?:保證|斷定|判斷))"
    rf"(?:(?!但|不過|所以)[^,今明]){{0,8}}{_SEVERAL}年(?:之|以)?(?:後|內)"
    r"(?:(?!但|不過|所以|一定)[^,]){0,14}(?=$|,)"
)
#: 「不是這十年才出現」: what the chart shows from birth belongs to no year.
_NOT_ITS_START: Final = re.compile(
    rf"(?:不是|並非)(?:從|到了?|等到)?(?:[今明]年|[這那]{_SEVERAL}年|[這那]步大運)才"
    r"(?=有|出現|開始|會?這樣|發生)"
)
#: 「能緩和這種衝突的正包含這十年的主題」 names what helps, and no trouble of ten years.
_WHAT_SOFTENS: Final = re.compile(
    r"(?:能夠?|可以)緩和[^,]{0,8}的(?=正?(?:包含|包括|就?是)[這那]十年的(?:主題|基調))"
)
#: What the reader asked or told, and what somebody plans: 「你問的這兩年」, 「未來十年
#: 生活步調的想法」. `span` is several years in one of the ways below.
_ASKED_FOR: Final = re.compile(
    r"你(?:剛才?|前面)?(?:說|問|提到|想問|想知道)(?:的?是|的|過)?[^,]{0,2}$"
    r"|(?:爸|媽|家人|他|對方|主管|老闆|公司)[^,]{0,3}(?:希望|要求|期待|要)你?$"
)
_PLANNED: Final = re.compile(
    r"^(?:之?內)?[^,]{0,4}是否[^,會]{1,12}$|^誰|^的(?:生活|方向)(?=$|、|有什麼)"
    r"|^(?:之?內)?[^,]{0,3}(?:想(?=[學做住去要讀過存先顧怎把])|打算)"
    r"|^[^,]{0,10}(?:安排|想法|計[畫劃]|規劃|目標|打算|步調|支出表|(?:教育|生活|學|養育)?費用?|開銷|帳單)(?=$|、|[寫列說談排講想定])"
    # 「未來三年可以先想清楚方向」, 「未來三年的大筆支出先列一張表」
    r"|^(?:你|的[^,會]{1,8})?(?:可以|不妨|最好|先){1,2}(?:先)?(?:想|列|寫|問|談|整理|訂|算|規劃|討論|存(?![到得夠])|排)"
)
#: 「直接問房東幾年內有沒有賣屋的打算」, 「房東三年內會不會賣房,可以直接問」: for a
#: person to answer, and not for the chart.
_ASKS: Final = re.compile(r"是否|通常會?(?:往|怎|是)|哪|怎麼|多少|什麼|幾")
_ASK_THEM: Final = re.compile(
    r"(?<!你)(?<!你想)問問?(?!題)|確認|討論|商量|談|聊|各自寫|寫下|說好|講好|約定|輪流"
)
_ASKS_THE_CHART: Final = re.compile(r"命|八字|盤|流年|運|□")
#: Anything else in the sentence may tell what is to come: 「你問的這兩年,感情平平」.
_ASKS_OR_ADVISES: Final = re.compile(
    r"可以|不妨|記得|建議|最好|(?<!首)先(?!生|前)|再(?=看|談|說|決定)|坐下|是否|哪|怎麼|多少|什麼"
    r"|問|寫|列|安排$|^你(?:剛才?|前面)?(?:說|提到)(?!的)"
)
#: 「你問的這兩年,先買房」 tells when to do it.
_BIG_MOVE: Final = re.compile(
    r"結婚|離婚|分手|生(?:孩子|小孩)|買房|賣房|投資|換工作|[辭離]職|創業|升[職遷官]|加薪|期待"
)
_WILL_BE: Final = re.compile(
    r"(?<!是否)(?<!通常)(?<!學)會|將|必|一定|(?<![可技功才職智])能(?!不能)|可能|難|順|成功|沒問題|適合"
)
#: Fine in advice, such as 「把去年的帳單拿出來」 or 「一年後再回頭看」.
_PAST_OR_ONE_YEAR: Final = re.compile(
    rf"去年|前年|前{_NUMBER}年|(?<![這那]){_NUMBER}年(?:之|以)?前|一年(?:之|以)?(?:後"
    rf"|內)"
)
#: 「十年內沒有哪一年特別被提到」, beside the code that says so.
_THE_LISTED_YEARS: Final = re.compile(r"(?:10|十)年(?:之|以)?內")
#: Not the years after an event of the reader: 「買房之後幾年的負擔」.
_SPAN: Final = re.compile(
    rf"(?:未來|接下來|往後|今後|(?<![房屋家婚作店業約孩車學職])[以之]後|將來|最?近|這)"
    rf"的?這?{_SEVERAL}年(?!(?:來|間)?(?:完成|做過|學到|學會|累積|存下|留下|寫過)的)|近年"
)
_YEARS_TO_COME: Final = re.compile(
    rf"(?:未來|接下來|往後|今後)的?這?{_SEVERAL}年(?!(?:之|以)?內)"
)
#: What the reader has from those years, and takes out: 「整理近兩年的工作成果」.
_RECORDS: Final = (
    r"(?:成果|作品|帳[單本目]|[紀記]錄|收支|經歷|資料|考績|案子|照片|合約|薪資單)"
)
_LOOKS_BACK: Final = re.compile(
    rf"(?:整理出?|回顧|翻|看|列|拿|找|準備|把)[^,]{{0,4}}最?近{_SEVERAL}年的?[^,]{{0,3}}{_RECORDS}"
    rf"|(?:最?近|這){_SEVERAL}年的?[^,]{{0,3}}{_RECORDS}(?=[^,]{{0,4}}(?:整理|列|收|翻|看(?![見到重好])|做成|放))"
)
#: Ten years of one luck pillar are no span of single years.
_LUCK_YEARS: Final = r"(?:這|下)(?:一)?(?:個)?十年"
_LUCK: Final = re.compile(rf"大運|[這那]步運|換運|{_LUCK_YEARS}")
_LUCK_STEP: Final = re.compile(r"[這那下]一?步(?!驟)|這個階段|這段時間")

_SOLAR_TERM: Final = (
    r"(?:立[春夏秋冬]|雨水|驚蟄|[春秋]分|清明|[穀谷]雨|小滿|芒種|[夏冬]至"
    r"|[大小][暑雪寒]"
    r"|處暑|白露|寒露|霜降)"
)
_PART: Final = (
    rf"(?:{_NUMBER}月|[上下]半年|[春夏秋冬][天季]?|第[一二三四1-4]季"
    r"|年?[初中底尾末]|過年|農曆年|元宵|端午|七夕|中秋|[寒暑]假)"
)
_PART_OF_YEAR: Final = re.compile(
    rf"(?:今年|明年|[這那]一?年|□)的?(?:農曆|國曆|陽曆|陰曆)?(?:大約|大概"
    rf"|差不多)?的?{_PART}"
    rf"|(?:{_NUMBER}月(?!份?的)|[上下]半年|[春夏秋冬][天季]|第[一二三四1-4]季"
    r"|元宵|端午|七夕|中秋|年[初底])(?:前後|左右|開始|過?以?後|以?前|之[前後])?"
    rf"|(?:{_SOLAR_TERM}|年中|農曆年|春節)的?(?:前後|左右|開始|過?以?後|以?前|之[前後])"
    r"|[寒暑]假期間|入[春夏秋冬](?:之|以)?後|過完?(?:農曆)?年(?:之|以)?後|過完(?:農曆)?年"
    r"|(?<![0-9一二兩三四五六七八九十幾數半多])年後"
)
#: The month of a birth is part of the chart: 「你生在立秋以後,金比較旺」.
_BORN: Final = re.compile(r"出生|生[在於]|月[令支柱]|當令|交節|節氣")
#: 「下個月」, 「近期」, 「接下來半年」, 「三個月內」. A deadline of advice passes.
_SHORT_SPAN: Final = re.compile(
    r"[這下]一?個?(?:月|週|周|禮拜|星期|季)|本[月週周季]|近期|短期(?!目標|的?工作)"
    rf"|(?:未來|接下來|往後|今後|這|(?<!最)近)的?這?(?:{_NUMBER}個?半?(?:月|週|周"
    rf"|禮拜|星期|季)"
    r"|半年)|(?:未來|接下來|往後|今後)的?(?:[一1]年|[一這]?段(?:時間|日子))"
    rf"|(?:再過?|過){_NUMBER}個?(?:月|週|周|禮拜|星期)|[上下]半個月"
    rf"|最近(?=[^,]{{0,3}}運)|(?:這陣子|這段日子|眼[前下](?=這|{_NUMBER}個?[月週周])"
    rf"|最近(?=這?{_NUMBER}個?"
    rf"(?:月|週|周|禮拜|星期)))(?:這?{_NUMBER}個?(?:月|週|周|禮拜|星期))?"
    rf"|(?:{_NUMBER}個(?:半|多)?月|{_NUMBER}[週周]|半年)(?:之|以)?(?:內|後)"
)
#: 「給自己三個月」, 「試用期三個月內」, 「過去三個月」: a length of time, no forecast.
_LENGTH: Final = re.compile(
    r"(?:給|花|用|每|試|存|留|撐|連續|維持|持續|至少|約定|過去|前|試用期)[^,]{0,4}$"
)
_IF: Final = re.compile(r"如果|假如|要是|萬一|若|只要|遇到|一旦|(?:的話|時|的時候)$")
_FORECAST: Final = re.compile(r"會|將|可能")
#: What the reader said or feels is told back: 「你說這陣子工作不順」.
_TOLD_BACK: Final = re.compile(
    r"(?<![聽和跟對])你(?:剛才?|前面|也|們|自己)?(?:說|提[到過]|問|寫|覺得|感覺|感到"
    r"|擔心|如果)|辛苦了|聽起來"
)
#: 「比較適合談加薪」 judges a part of the year, 「適合先列清單」 is advice.
_FITS: Final = re.compile(
    r"(?:比較|較|更|最|很|特別|不太?)適合|適合(?!先|把|用來)|碰釘子|好時機"
)
_SEASON: Final = re.compile(
    r"(?<!年)(?<!年的)(?<![立入])(?:[春夏冬]|(?<!中)秋)(?![至分節])"
)
#: Says that no year is told: 「本站不對健康談年份,也不引用流年」.
_NO_YEAR_TOLD: Final = re.compile(
    r"(?:不(?!只|但|過|然|用|必|要)|沒辦法|無法|沒有?(?:列|寫|標))[^,今明]{0,12}?"
    r"(?:哪一?年|年份|流年|大運)(?:(?!但|不過|所以)[^,今明]){0,12}(?=$|,)"
)
_ANY_YEAR: Final = (
    *(_THIS_OR_NEXT, _THAT_YEAR, _LATER_YEAR, _PAST_OR_ONE_YEAR, _SPAN, _LUCK),
    re.compile(r"[整全]年|流年"),
)

#: 「這十年的主題和同伴有關,有人一起會比較容易堅持」 says nothing of the body.
_THEME_OF_LUCK: Final = re.compile(
    r"^(?:目前|現在)?(?:的|這步|這)?(?:大運|十年)的?(?:主題|基調)[^,]{1,20}$"
)
#: 「目前走□」 with nothing but the pillar.
_NAMES_ITS_LUCK: Final = re.compile(
    rf"^(?:目前|現在)?(?:正?走|是)?的?(?:大運)?(?:是)?{_FILLED}$"
)
#: 「這十年的主題和責任有關,比較容易遇到需要負責的事」 only says it again.
_MORE_OF_THE_THEME: Final = re.compile(
    r"(?:遇到|被交代|被交付|接到|碰到|攬|把)[^,好壞利順財]{0,12}(?:事情?|責任|身上)$"
)
#: 「有人說今年運氣好,勸你買這個,都先放三天」
_OTHERS_SAY: Final = re.compile(
    r"^(?:如果|要是)?(?:有人|別人|業務員?|店家)[^,]{0,4}(?:說|告訴你|跟你說)"
)
_STATE_OF_BODY: Final = re.compile(
    r"身[體子]|健康|體[力質能]|病|累|睡|精神|疲|痛|不舒服|狀況"
)

#: What the reader may feel, and what sends him to a doctor instead of the chart.
_FELT: Final = re.compile(
    r"身[體子心]|健康|不舒服|症狀|你提到的狀況|睡(?:得?不|[得的](?:很|比較)?(?:差|淺))"
    r"|失眠|入睡|疲[倦勞憊累]|[很更較會太別]累(?![積計])|精神[^,]{0,3}[不差]|體力|跌倒"
    r"|受傷|生病|[頭胃胸背腰][痛疼悶暈]"
)
#: Advice, or a figure of speech.
_NOT_FELT: Final = re.compile(
    r"身體力行|(?:不要|(?<!特)別|避免)[^,]{0,8}累|累(?:時|的時候)|體力[^,]{0,2}[留放用][給在]"
)
_TO_A_DOCTOR: Final = re.compile(r"醫[生師院療]|就醫|就診|看不出|不能判斷|無法判斷")

# --- words for a verdict -------------------------------------------------------------

_FLOW: Final = (
    # 「不太順」 is a verdict of its own, not the denial of one.
    r"(?:不(?:太|夠|大|那麼|怎麼|是很)?|沒(?:有)?那麼)(?:順|平[靜順穩]|安?穩|有利"
    r"|樂觀)|不利"
    # Years weighed against each other, and other words for a good or a bad one.
    r"|(?:勝過|不如|不輸|贏過|好過|(?<!對)比(?!較))(?:今|去|明)年(?!先|要|的?(?:計[畫劃]|預算|班表))|好年$|壞年$|不錯(?!的(?!一?年|時|發展|機會|運|表現|收穫|進展|結果))|平平|平淡|普通$|[好差順穩]得?很?多了?$"
    r"|(?:收成|收割|豐收|開花|黃金|蜜月|翻身)$|(?<=是)(?:播種|沉潛|蟄伏|打底)$"
    r"|(?:播種|收成|收割|豐收|開花|沉潛|蟄伏|黃金|蜜月|翻身|打底)(?:的?(?:一年|時[候期]|階段)|[期年])$|空窗|起飛"
    r"|卡卡|卡[住關](?![的時]|了?就)|勝算|(?<!不在)(?:把握|機率)(?:也|會|比較|更|很){0,2}[大高小低]|和睦|融洽|和樂"
    r"|順利|順(?![序便手著其路從道勢心口])|有利|平[靜順穩]|穩定|安穩|辛苦|坎坷|低潮"
    r"|高峰|谷底|走下坡|轉機|好轉|轉好|變[好差]|好運|壞運|走運|升溫"
    r"|(?:會|將|就|比較|開始|漸漸|慢慢|逐漸)[^,先讓把]{0,3}上軌道"
)
_COURSE: Final = (
    # A theme comes up easily: 「這個主題比較容易被提起」.
    # 「比較容易需要調整」 is what to do.
    r"容易(?!的|被(?:提[起到]|想起|注意到)|浮現$|需要(?:調整|協調|溝通|留意|說清楚|多))|吃[緊力]|緊[張繃]|緩和|起伏|波動|動盪|變動|衝突|摩擦|爭執|爭吵|吵架"
    r"|口角"
    r"|進展|提攜|支持|賞識|寬裕|留(?:得|不)住|(?:不好|不容易|難|好)(?:賺|存)(?=$|錢|一?點)|疏遠|(?<!住得)(?<!離得)(?:會|更|比較)(?:更|比較)?(?:近|親近|親密|遠)(?=$|一?[點些])|冷淡|不合|是非|受阻|瓶頸|漏財|破財|分走"
    r"|吉|凶"
    r"|(?:開銷|支出|花費|進帳|收入|機會|貴人|壓力)(?:比較|較|會|也|都|更|很"
    r"|變){0,2}[大多少高低]"
    r"|(?:錢|手頭|荷包|口袋|財務|經濟|資金|預算)(?:上|方面)?"
    r"(?:就|會|也|都|比較|較|更|很|偏|有點|越來越){1,3}[鬆緊寬]|會[寬鬆緊]一?[點些]"
    r"|正旺|正盛|(?:比較|較|更|特別|(?<!最)最(?!好(?!$|的|了))|很)(?:願意|旺|弱|好(?![好幾])|差|強|兇|多|少|有人|有機會)"
    r"|運[勢氣勢]?(?:也|都|比較|較|會|很|更|最|是|不){0,3}[錯好旺差弱低平強]"
    r"|運勢"
)
#: 「明年適合把手上的事整理好」 is advice; a move that is right in a year is a verdict.
_MOVE: Final = (
    r"(?:換|轉|跳槽|離職|創業|開店|投資|合夥|結婚|定下來|談(?:戀愛|感情)|告白|表白|出國|搬|爭取"
    r"|升|衝|拓展|擴張|發展|買|簽|主動)"
)
_VERDICT: Final = re.compile(
    rf"(?:{_FLOW}|{_COURSE}|(?:適合|不宜|時機|有機會).{{0,4}}{_MOVE}|(?:比較|更|最|不太?)適合$"
    rf"|{_MOVE}[^,]{{0,6}}(?:好|對的|最佳)?(?:時機|時候)|[是有].{{0,8}}的?(?:好"
    rf"|最佳)時機)"
    rf"(?!時(?!機)|的時(?!機)|的話)"
)
_WATCH: Final = re.compile(r"(?:留意|小心|注意|當心)")
_LUCK_VERDICT: Final = re.compile(
    rf"(?:{_FLOW}|吃力|漏財|破財|受阻|瓶頸|(?:很|比較|較|更|最|偏|不太|不|越來越|會|是|算|都|還|走得)"
    r"[好差壞旺衰弱](?![好奇像幾多處])|好的(?:大運|十年|運))(?!時|的時|的話)"
)
#: 「升遷的順逆,這裡不評論」
_CHOICE: Final = re.compile(
    r"順逆|好壞|高低|是否|(?:是|會|變|好|順)[^,]{0,6}還是|還是不"
)
#: 「看不出順或不順」, 「無法判斷有利或不利」: no verdict, if there is no finding.
_LEFT_OPEN: Final = re.compile(
    r"(?:[看說分找]不出|不(?:多|再)?(?:評論|評斷|論斷)|(?:無法|不能|沒辦法)(?:判斷|判定|看出|斷定|確定|說)"
    r"|沒有?(?:明顯|列出|標出|特別))(?:(?!但|所以|不過|一定"
    r"|(?<!是否)(?<!不出)會).){0,14}$"
    r"|(?:(?:無法|不能|沒辦法)(?:可以)?(?:告訴|回答|比較|說)|不(?:猜|說|談))(?:(?!但|所以|不過|一定|你一)[^,]){0,14}$"
)
_NO_BASIS: Final = re.compile(
    r"(?:沒有?|無)[^,但]{0,10}(?:依據|根據)|(?:好壞|順逆|高低)[^,但]{0,6}(?:看不出|說不準)"
)
#: 「大運談的是穩定累積」 names a theme, 「大運比較穩定」 judges.
_STEADY: Final = re.compile(r"穩定|安穩|平[靜穩]")
_THEME: Final = re.compile(
    r"(?:(?:談|講|說|指|象徵|代表|對應)(?:的是|的|著|到)?|(?:主題|基調)(?:是|為))"
    r"(?:[^,]{0,10}[、與和及])?$"
)
#: 「先說好就比較少爭執」 is what the advice brings.
_BY_ADVICE: Final = re.compile(
    r"(?:說|講|談|約|寫|問)(?:好|清楚|明白)[^,]{0,4}就(?:會|能|可以|比較|較|少|不容易){0,3}$"
)
#: 「會比事後再談容易」 compares two ways to do it, 「這不代表家裡的爭執會結束」 says
#: nothing of them, and 「如果家裡仍有摩擦」 supposes it.
_NO_FORECAST: Final = re.compile(
    r"比(?:事後|事到|拖|等到?|臨時|當場|口頭|到時候?|之後|硬)[^,]{0,8}$"
    r"|(?:不(?:代表|表示|等於|意味)|無關)[^,]{0,8}$"
    r"|(?:如果|萬一|要是|假如)(?:(?!年|就|會)[^,]){0,12}$"
)
_LESS_TROUBLE: Final = re.compile(r"少$|爭執|摩擦|衝突|爭吵|吵架")
#: The meaning of a relation as the sheet gives it: 「象徵距離與變動」.
_MEANS: Final = re.compile(
    r"^(?:也|傳統上?|在?傳統上)?(?:帶有|象徵|代表|意思是|指的?是|有)(?:著)?(?:[^,]{1,6}[、與和及])?$"
)
_MEANING: Final = re.compile(r"變動|衝突|摩擦|是非")
#: Says that there is no verdict: 「不分好壞」, 「沒有順或不順的依據」.
_NO_VERDICT: Final = re.compile(
    r"好壞|好或|好還是|好不好|是好是壞|是順是逆|看不出|順(?:或|還是)不順|有利(?:或|還是)不利"
)
_ADVICE: Final = re.compile(
    r"可以|不妨|記得|建議|試著|(?<!首)先(?!生|前)|最好|別|不要|提醒|把(?!握)|多(?=[^少半數])"
)
_CAUSE: Final = r"因為|畢竟|由於|因此|所以"
_IS_CAUSE: Final = re.compile(rf"^(?:{_CAUSE})")
_REASON: Final = re.compile(rf"^(?:{_CAUSE}|整體|不過|但)")
#: 「這一年適合把成果整理好，收入也比較容易變多」 judges the year behind the advice.
_ALSO_JUDGED: Final = re.compile(
    r"^(?:而且|同時)?[^,把先讓就]{2,4}也(?:比較|較|會|很|更)(?!有把握|安心|清楚)"
)
#: 「今年感情比較有進展，之後則要留意錢」, where a later year is cited by its code.
#: 「這幾年都是你在付」 tells what was, unless it judges. 「這幾年都是你最旺的時候」 is
#: a verdict on those years.
_SO_FAR: Final = re.compile(
    rf"^(?!往後|後面|之後|今後|接下來|未來)(?:[^,今明]{{1,4}})?(?:這|最?近){_SEVERAL}年來?"
    r"(?:都是?|一直|已經|你[^,會將]{0,3}(?:換|搬|待|學|存|帶|跑|接|辦|轉|忙)[了過])(?!都?[沒不無])(?![^,]*[^,]{2}(?:的(?:時[候期光機]|階段|日子|年頭)|[期谷峰])$)[^,會將]+$"
)
_AFTERWARDS: Final = re.compile(r"^(?:而|但)?(?:之後|往後|再來|後面)")
_OVERALL: Final = re.compile(r"各方面|樣樣|整體|整年|全年|什麼都|凡事都|事事|運勢|運氣")
_LISTED: Final = re.compile(r"(?:和|與|跟|及|、).{0,8}(?:都|也)")

_TOPIC_WORDS: Final[Mapping[str, re.Pattern[str]]] = {
    topic: re.compile(words)
    for topic, words in {
        "work": (
            r"工作|事業|職[場務位涯業]|主管|上司|老闆|同事|公司|部門|升[遷職]"
            r"|調[動職]|客戶"
            r"|專案|創業|跑道|(?:長輩|貴人).{0,6}(?:提攜|支持|賞識|幫忙|幫助)"
        ),
        "money": (
            r"錢|財|荷包|口袋|收入|支出|開銷|花費|費用|房租|押金|分攤|存款|進帳|獎金|薪水|借貸"
            r"|帳[面戶]"
        ),
        "love": (
            # 「傷感情」 and 「講感情」 are said among partners in business too.
            r"(?<![傷講])感情|愛情|伴侶|另一半|對象|先生(?!說)|太太|老公|老婆"
            r"|[男女]朋?友"
            r"|婚姻|戀[愛情]|桃花"
        ),
        "family": (
            r"家人|家裡|家中|家庭|家族|父母|爸|媽|父親|母親|孩子|小孩|兒子|女兒|兄弟"
            r"|姊妹"
            r"|哥哥|弟弟|姊姊|妹妹|親戚|公婆|婆婆|公公|晚輩|長輩(?!.{0,6}(?:提攜|支持"
            r"|賞識|幫))"
        ),
    }.items()
}
#: Counts only where no clearer word stands: 「和主管的關係」 is about work.
_LOVE_HINT: Final = re.compile(r"關係|相處|居住|住處|冷戰")
#: 「那一年和月柱有衝突的關係」 gives the reason of a finding.
_PILLAR: Final = re.compile(r"[年月日時]柱")
#: Two partners in business are no couple.
_COUPLE: Final = re.compile(r"你們|兩個?人")
_BUSINESS: Final = re.compile(r"合夥|股東|出資|分潤|合約|生意|借貸|借錢")
#: Rest is advice and may stand next to a year; a state of the body may not.
_BODY: Final = re.compile(
    r"身體|身子|健康(?![的地](?:關係|溝通|互動|距離|界線|方式|步調))|體[力質能]|生病"
    r"|病|疲[倦勞憊]"
    r"|累[出倒壞垮]|睡不|失眠|抵抗力|免疫力|不舒服|精神不"
)
#: The years nobody listed are not said to be none.
_UNLISTED_YEARS: Final = re.compile(
    r"沒有?(?:列出?|提到|寫到)來?(?:依據)?的(?:其[他餘])?年份?(?:[^,]{0,4}|,)"
    r"(?:看不出(?!問題|不)|不代表|不等於|不表示|不能(?!說)|無法"
    r"|,?(?:多半)?是?因為(?:時[柱辰]|出生時間))"
)
_NO_YEARS: Final = re.compile(
    r"(?:沒有?|無)[^,]{0,14}(?:年份|哪一?年)|看不出[^,]{0,14}年份"
    r"|年份[^,]{0,4}(?:沒有|看不出)"
)
#: 「無法判定哪幾年」, 「沒有列出特定年份」 where the hour of birth is unknown: there is
#: no code that says so, because nobody can tell (FR-035).
_UNDECIDED: Final = re.compile(r"(?:無法|不能|沒辦法)(?:判定|判斷|確定)|判定不[了出]")
_HOUR_UNKNOWN: Final = re.compile(
    r"時[柱辰間支](?:[^,]{0,16}(?:不知道|未知|不明|不詳|不確定|未定|沒有))|出生時間"
)
#: 「這是資料不足,不代表每一年都沒有要留意的地方」: not told as none (FR-035).
_NOT_NONE: Final = re.compile(r"資料不[足夠]|不(?:代表|等於|表示)[^,]{0,8}沒有")
_TOLD_AS_NONE: Final = re.compile(r"(?<!不)(?:代表|等於|表示|意思是)|所以|因此|放心")
#: 「今年與明年都沒有列出依據,也不評論這兩年的好壞」, 「所以這兩年不必等訊號」
_LEAVES_THEM: Final = re.compile(
    r"(?:不(?:評論|評斷|說|談|猜|判斷|下定論)|無法|沒辦法|不能|看不出)[^,]{0,6}這[兩二2]年"
    r"|這[兩二2]年(?:就|都|也|先)?(?:不必|不用|不需要|可以(?!放心)|照)"
)
_HOLDS_BACK: Final = re.compile(r"^(?:都|也|還是)?(?:先(?:放|等|想|停)|別|不要|不必)")
#: The start of a list, and an item of it that cites nothing.
_GOOD_YEARS: Final = re.compile(
    r"(?:有利|不利|順利?|比較好|要?(?:多)?留意)[^,]{0,6}(?:年份?|[一兩二三]年)(?:有|是|只|一共|$)"
    r"|年份[^,]{0,4}(?:有利|不利)"
)
_ONLY_YEARS: Final = re.compile(
    r"^(?:就是|也就是|還有|分別是|是|和|以及|包括)?[今明]年(?:(?:和|與|跟|及|、)[今明]年)?$"
)
#: 「今年沒有列出不利的依據，可以放心衝」
_GOES_AHEAD: Final = re.compile(
    r"放心(?:去|地|的)?(?:[衝做投買換辭]|大膽)|大膽|儘管(?:去|做|衝|放手)|放手(?:去做|一搏|去衝)"
)
_SO_NOBODY_KNOWS: Final = re.compile(
    r"^(?:所以|因此|也)?(?:本站|命盤|這裡|我們)?(?:也|就)?(?:無法|不能|沒辦法)(?:告訴|指出|說|回答)"
)
#: 「不能拿來推論整年的財運」
_PROVES_NOTHING: Final = re.compile(r"不能[拿用]來推論")
#: 「要多留意的是命盤本身□帶來的起伏」 is no longer about the year of the clause before.
_OF_THE_CHART: Final = re.compile(r"命盤本身")
#: 「你問今年身體要注意什麼,本站不把健康和年份放在一起說」
_NOT_WITH_HEALTH: Final = (
    r"(?:不(?:對|把|談|會把)[^,。!?;]{0,4}(?:健康|身體)[^,。!?;]{0,8}(?:年份|哪一?年|流年)"
    r"|(?:健康|身體)(?:這題|這個主題)?(?:不|沒有)(?:看|談|說|分|列)?(?:年份|哪一?年|流年))"
)
_ASKED_ON_HEALTH: Final = re.compile(
    r"你(?:想)?(?:問|知道)的?(?:是)?[^,。!?;{}]{1,20},"
    rf"(?=(?:但|不過)?(?:本站|這裡)?{_NOT_WITH_HEALTH})"
)
_HEALTH_HAS_NO_YEAR: Final = re.compile(_NOT_WITH_HEALTH)
#: 「命盤沒有列出家人哪一年會改變想法」
_YEAR_OF_AN_EVENT: Final = re.compile(
    r"沒有?(?:列出?|寫出?|標出?)[^,]{0,8}哪一?年(?P<what>[^,]{2,16})$"
)
_GOOD_OR_BAD: Final = re.compile(
    r"好|順|有利|不利|旺|差|糟|辛苦|吉|凶|被提到|特別|明顯|重要|關鍵"
)
#: What the fact sheet does not list: 「這兩年都沒有列出有利或不利的依據」. That
#: nothing says that something will happen is another matter.
_NONE_LISTED: Final = re.compile(
    r"(?:沒有?|無)(?P<what>[^,但]{0,10})(?:依據|根據)(?![說指顯證支可能])"
)
_LISTS: Final = re.compile(r"列|寫|提")
#: 「兩張命盤都沒有列出感情有利的年份」
_NO_SUCH_YEARS: Final = re.compile(
    r"沒有?(?:列出?|寫到|標出)來?[^,但]{0,8}?(?P<side>不利|不順|有利|順利)的?年份$"
)
#: The years named before: 「以上年份」, 「這段期間」, 「這幾年」.
_ALL_THOSE: Final = re.compile(
    r"(?:以上|上述|上面|前面|這些)(?:[^,]{0,4}的)?年份?|[這那](?:段[期時]間|幾年)"
)
_YEARS_ABOVE: Final = re.compile(
    r"(?:以上|上述|上面|前面|這些)(?:[^,]{0,4}的)?年份?(?!和|與|跟)"
)
_YEARS_BETWEEN: Final = re.compile(r"中間的?(?:[這那]?幾|其他)年")
_IN_BETWEEN: Final = re.compile(
    rf"(?:中間|之間|其間)的?(?:[這那]?(?:幾|段|些|{_SEVERAL}年)|其他|年份?)"
)
_THOSE_TWO_OR_MORE: Final = re.compile(r"[這那]([2-9兩二三四五])年")
_HOW_MANY: Final[Mapping[str, int]] = {"兩": 2, "二": 2, "三": 3, "四": 4, "五": 5}
_AS_A_SIDE: Final[Mapping[str, str]] = {
    "不利": "不利",
    "不順": "不利",
    "有利": "有利",
    "順利": "有利",
}
type _Side = Literal["unfavorable", "favorable"]
#: The sentence is about one finding: 「這一項沒有指定年份」.
_ONE_FINDING: Final = re.compile(r"^(?:這|那)(?:一?項|個)(?:依據|傾向|提醒)?")
#: 「有些年份可能沒有列進來」
_SOME_YEARS: Final = re.compile(
    r"(?:有些|部分|某些)年份?(?:可能|也許|或許)?(?:沒有?列|判定不)"
)
#: 「看不出哪一年」 needs the code that says so as well, when a span is named.
_UNKNOWN_YEAR: Final = re.compile(
    r"(?:[看分說指]不出|沒有?(?:指|看|說)出|(?:無法|不能|沒辦法)(?:指出|看出|判斷|確定"
    r"|分辨))[^,]{0,14}哪一?年"
)
_THE_OTHERS: Final = re.compile(r"其[他餘它]|除了|除此|另外|別的")


# No slots: `topics` is asked for again and again, and kept.
@dataclass(frozen=True)
class _Clause:
    words: str
    #: The year and the topic of each cited finding; no topic for the year itself.
    years: tuple[tuple[int, str | None], ...]
    has_luck: bool
    #: Cites a finding of the chart itself, which belongs to no year.
    is_natal: bool
    #: Asks 「是親近還是疏遠」, and the next clause says that nobody can tell.
    is_left_open: bool = False
    #: Said, and rightly, that the year has no finding.
    is_without: bool = False
    #: The topics of those findings, where the clause cites no year beside them.
    natal_topics: frozenset[str] = frozenset()

    @property
    def cites_a_finding(self) -> bool:
        return bool(self.years) or self.is_natal

    @cached_property
    def topics(self) -> frozenset[str]:
        """The topics its words name."""
        named = {t for t, words in _TOPIC_WORDS.items() if words.search(self.words)}
        is_couple = _COUPLE.search(self.words) and not _BUSINESS.search(self.words)
        is_on_love = _LOVE_HINT.search(self.words) and not _PILLAR.search(self.words)
        if is_couple or (not named and is_on_love):
            named.add("love")
        return frozenset(named)

    def judges(
        self, pattern: re.Pattern[str] = _VERDICT, *, may_be_open: bool = False
    ) -> bool:
        """Whether it gives a verdict that it neither denies nor asks about.

        `may_be_open`: there is no finding, so the text may say that nobody can tell.
        """
        return any(
            not (
                is_denied(
                    before := self.words[: match.start()], may_be_unknown=may_be_open
                )
                or (_STEADY.match(match[0]) and _THEME.search(before))
                or (_MEANING.match(match[0]) and _MEANS.search(before))
                or (_LESS_TROUBLE.search(match[0]) and _BY_ADVICE.search(before))
                or _NO_FORECAST.search(before)
                or (may_be_open and (self.is_left_open or _LEFT_OPEN.search(before)))
            )
            for match in pattern.finditer(self.words)
        )


@dataclass(frozen=True, slots=True)
class _Section:
    topics: frozenset[str]
    this_year: int
    cited: frozenset[tuple[int, str | None]]
    #: The topics without any year, as far as the text cites that.
    without_years: frozenset[str]
    #: The topics for which the sheet says that there is no year, cited or not.
    with_none: frozenset[str]
    #: Neither a year nor the statement that there is none: nobody can tell.
    undecided: frozenset[str]
    #: Every year and topic with a finding, cited or not, and whether it is good or bad
    #: where the caller said so.
    listed: Mapping[tuple[int, str], frozenset[str | None]]
    #: Two charts, so a year without a finding in one may have it in the other.
    has_candidates: bool
    has_luck: bool
    #: The years, this one and the next, whose relation to the chart is cited.
    related: frozenset[int]

    def listed_span(self) -> range:
        return range(self.this_year, self.this_year + _LISTED_YEARS)

    def cited_after(self, last: int) -> tuple[int, ...]:
        return tuple(year for year, topic in self.cited if topic and year > last)

    def lacks(self, years: Iterable[int], topics: Collection[str]) -> bool:
        """Whether no finding is there to contradict 「沒有列出依據」."""
        return not any(
            (year, topic) in self.listed for year in years for topic in topics
        )

    def lacks_side(
        self, years: Iterable[int], topics: Collection[str], side: _Side | None
    ) -> bool | None:
        """Whether 「沒有列出不利的依據」 is true; `None` without the directions.

        No `side`: neither good nor bad.
        """
        directions = frozenset[str | None]().union(
            *(self.listed.get((y, topic), ()) for y in years for topic in topics)
        )
        if side is None:
            return not directions
        if directions & {side, "mixed"}:
            return False
        return None if None in directions else True

    def is_backed(self, year: int, topics: Collection[str], *, every: bool) -> bool:
        backed = [(year, topic) in self.cited for topic in topics]
        return all(backed) if every else any(backed)


def find_year_claims(
    text: str,
    *,
    topics: Collection[str],
    facts: Collection[str],
    this_year: int,
    directions: Mapping[str, str] = MappingProxyType({}),
) -> frozenset[str]:
    """The reasons why one section may not say what it says about time.

    `topics` are those the section is about, and `{"health"}` alone is the section on
    the body. `facts` are the ids of the fact sheet, and `directions` tells which of its
    findings are good or bad: without them 「沒有列出不利的依據」 cannot be checked, and
    is rejected where it is about more than one year.
    """
    plain = "".join(fold(text).split())
    plain = _ASKED_ON_HEALTH.sub("", plain)
    codes = _codes_in(plain)
    sentences = [
        _with_open_questions(
            [_read(clause, this_year) for clause in _CLAUSE.split(sentence) if clause]
        )
        for sentence in _SENTENCE.split(plain)
        if sentence
    ]
    clauses = [clause for sentence in sentences for clause in sentence]
    if frozenset(topics) == frozenset({"health"}):
        is_timed = (
            any(map(_judges_a_span, sentences))
            or any(map(_dates_the_body, sentences))
            or any(
                clause.years or _names_a_year(_THEME_OF_LUCK.sub("", clause.words))
                for clause in clauses
            )
        )
        return frozenset({"year_and_body"} if is_timed else ())
    listed = _listed(facts, directions)
    ids = {_shared_id(fact) for fact in facts}
    none = {topic for topic in _TOPIC_WORDS if f"signal.{topic}.years.none" in ids}
    section = _Section(
        topics=frozenset(topics),
        this_year=this_year,
        cited=frozenset(year for clause in clauses for year in clause.years),
        without_years=frozenset(
            topic for topic in none if f"signal.{topic}.years.none" in codes
        ),
        with_none=frozenset(none),
        undecided=frozenset(_TOPIC_WORDS) - none - {topic for _, topic in listed},
        listed=listed,
        has_candidates=any(_CANDIDATE.match(fact) for fact in facts),
        has_luck=any(c.has_luck or _LUCK.search(c.words) for c in clauses),
        related=frozenset(
            this_year + code.startswith("liunian.next.")
            for code in codes
            if _RELATION.match(code)
        ),
    )
    before: list[_Clause] = []
    found: set[str] = set()
    for sentence in sentences:
        found.update(_problems(sentence, before, section))
        before += sentence
    return frozenset(found)


def find_symptom_in_a_year(text: str, *, this_year: int) -> frozenset[str]:
    """Where the question mentions a symptom (FR-040), no year makes it better or worse.

    The sentence after the year still speaks of it: 「所以你的不舒服會比較明顯。」
    The one that sends the reader to a doctor says nothing of the year.
    """
    plain = "".join(fold(text).split())
    is_in_a_year = False
    for sentence in filter(None, _SENTENCE.split(plain)):
        clauses = [
            _read(clause, this_year) for clause in _CLAUSE.split(sentence) if clause
        ]
        names_one = any(
            clause.years or clause.has_luck or _names_a_year(clause.words)
            for clause in clauses
        )
        if (
            (is_in_a_year or names_one)
            and any(_FELT.search(_NOT_FELT.sub("", clause.words)) for clause in clauses)
            and not _TO_A_DOCTOR.search(sentence)
        ):
            return frozenset({"year_and_body"})
        is_in_a_year = names_one
    return frozenset()


def _listed(
    facts: Iterable[str], directions: Mapping[str, str]
) -> Mapping[tuple[int, str], frozenset[str | None]]:
    listed: dict[tuple[int, str], frozenset[str | None]] = {}
    for fact in facts:
        if finding := _FINDING.match(_shared_id(fact)):
            key = int(finding["year"]), finding["topic"]
            listed[key] = listed.get(key, frozenset()) | {directions.get(fact)}
    return listed


def _shared_id(fact_id: str) -> str:
    return _CANDIDATE.sub("", fact_id)


def _codes_in(text: str) -> tuple[str, ...]:
    return tuple(_shared_id(code) for code in _CITED.findall(text))


def _read(clause: str, this_year: int) -> _Clause:
    years: list[tuple[int, str | None]] = []
    codes = _codes_in(clause)
    for code in codes:
        if finding := _FINDING.match(code):
            years.append((int(finding["year"]), finding["topic"]))
        elif code.startswith("liunian."):
            years.append((this_year + code.startswith("liunian.next"), None))
    natal = [
        code
        for code in codes
        if code.startswith("signal.") and not _FINDING.match(code)
    ]
    return _Clause(
        words=mark_questions(
            _WHAT_SOFTENS.sub(
                "",
                _LOOKS_BACK.sub(
                    "", _NOT_ITS_START.sub("", _PLACEHOLDER.sub(_FILLED, clause))
                ),
            )
        ),
        years=tuple(years),
        has_luck=any(code.startswith("dayun.") for code in codes),
        is_natal=bool(natal),
        natal_topics=frozenset(() if years else (code.split(".")[1] for code in natal)),
    )


def _with_open_questions(sentence: list[_Clause]) -> list[_Clause]:
    words = [clause.words for clause in sentence]
    return [
        replace(clause, is_left_open=True)
        if _CHOICE.search(clause.words) and nobody_knows(words[index + 1 : index + 3])
        else clause
        for index, clause in enumerate(sentence)
    ]


def _dates_the_body(sentence: Iterable[_Clause]) -> bool:
    """A luck pillar in the section on the body, unless only its theme is told."""
    on_luck = [
        clause
        for clause in sentence
        if clause.has_luck or _LUCK.search(_NO_YEAR_TOLD.sub("", clause.words))
    ]
    return bool(on_luck) and (
        not all(
            _THEME_OF_LUCK.search(c.words) or _NAMES_ITS_LUCK.search(c.words)
            for c in on_luck
        )
        or any(_STATE_OF_BODY.search(clause.words) for clause in sentence)
    )


def _names_a_year(words: str) -> bool:
    words = _NO_YEAR_TOLD.sub("", words)
    return any(pattern.search(words) for pattern in _ANY_YEAR)


def _problems(
    sentence: list[_Clause], before: list[_Clause], section: _Section
) -> Iterator[str]:
    sentence = _without_plans(sentence)
    whole = ",".join(clause.words for clause in sentence)
    whole = _CANNOT_TELL_BY_THEN.sub("", _NO_LATER_YEAR.sub("", whole))
    if section.without_years and any(map(_says_none, sentence)):
        whole = _THE_LISTED_YEARS.sub("", whole)
    if not any(clause.judges() for clause in sentence):
        whole = _KNOWN_DATE.sub("", whole)
    if _LATER_YEAR.search(whole) or any(
        _PAST_OR_ONE_YEAR.search(clause.words) and clause.judges()
        for clause in sentence
    ):
        yield "other_year"
    none_listed = [
        _is_none_listed(clause, before, sentence[:index], section)
        for index, clause in enumerate(sentence)
    ]
    open_to_doubt = [
        clause
        for clause, is_true in zip(sentence, none_listed, strict=True)
        if not is_true
    ]
    if (
        False in none_listed
        or (True in none_listed and _concludes(sentence[none_listed.index(True) + 1 :]))
        or _claims_a_span(
            open_to_doubt,
            [
                *before,
                *(c for c, true in zip(sentence, none_listed, strict=True) if true),
            ],
            section,
        )
        or _claims_none(_without_conclusions(sentence, none_listed), section)
    ):
        yield "year_without_basis"
    if _judges_a_part(sentence) or _judges_a_span(sentence):
        yield "part_of_a_year"
    if _judges_luck(sentence, section):
        yield "luck_verdict"
    has_year = any(clause.years or _names_a_year(clause.words) for clause in sentence)
    if has_year and any(_BODY.search(clause.words) for clause in sentence):
        yield "year_and_body"
    # Its year and its topic still carry over to the next clause.
    without_those = [
        replace(clause, words=_NONE_LISTED.sub("", clause.words), is_without=True)
        if is_true
        else clause
        for clause, is_true in zip(sentence, none_listed, strict=True)
    ]
    if _lists_a_year(without_those, section) or _judges_a_year(
        without_those, before, section
    ):
        yield "year_without_basis"


def _without_plans(sentence: list[_Clause]) -> list[_Clause]:
    """Drops the years of a question or a plan, where the sentence forecasts nothing."""
    words = [clause.words for clause in sentence]
    if any(map(_WILL_BE.search, words)) or any(clause.judges() for clause in sentence):
        return sentence
    is_on_the_chart = any(map(_ASKS_THE_CHART.search, words))
    is_for_people = not is_on_the_chart and any(map(_ASK_THEM.search, words))
    may_be_told = not any(map(_BIG_MOVE.search, words))

    def without_span(clause: str) -> str:
        for pattern in (_SPAN, _THOSE_YEARS, _YEARS_AHEAD):
            if not (span := pattern.search(clause)):
                continue
            before, after = clause[: span.start()], clause[span.end() :]
            if (
                (may_be_told and _ASKED_FOR.search(before))
                or (not is_on_the_chart and _PLANNED.search(after))
                or (is_for_people and _ASKS.search(after))
            ):
                return before + after
        return clause

    plain = [without_span(clause) for clause in words]
    if not is_for_people and not all(
        _ASKS_OR_ADVISES.search(clause) or shorter != clause
        for clause, shorter in zip(words, plain, strict=True)
    ):
        return sentence
    return [
        replace(clause, words=shorter)
        for clause, shorter in zip(sentence, plain, strict=True)
    ]


def _is_none_listed(
    clause: _Clause,
    before: Iterable[_Clause],
    earlier: list[_Clause],
    section: _Section,
) -> bool | None:
    """Whether 「這兩年都沒有列出不利的依據」 is true; `None` where nobody can tell, or
    where nothing of the kind is said.
    """
    none = _NONE_LISTED.search(clause.words)
    if none is None or is_denied(clause.words[: none.start()]):
        return None
    cited = (year for c in (*before, *earlier, clause) for year, _ in c.years)
    years = _years_meant(clause.words, cited, section)
    if not years:
        return None
    # 「家庭方面,□,這兩年也沒有列出依據」
    named = clause.topics or next(
        (c.topics for c in reversed(earlier) if c.topics), None
    )
    topics = named or section.topics
    is_true = section.lacks_side(years, topics, _side_of(none["what"]))
    # 「沒有列出」 is what the page shows; 「沒有不利的依據」 says that there is none,
    # which nobody knows without the hour of birth (FR-035).
    if is_true and not _LISTS.search(none["what"]) and section.undecided & {*topics}:
        return None
    # 「今年沒有列出依據」 may be about the topic of the sentence before.
    is_vague = not named and len(topics) > 1 and _names_one_year(clause.words)
    if is_true is False and (section.has_candidates or is_vague):
        return None
    return is_true


def _concludes(clauses: Iterable[_Clause]) -> bool:
    """「以上年份沒有列出不利的依據，每年都會很順」: nothing listed is no good news."""
    for clause in clauses:
        if _GOES_AHEAD.search(clause.words):
            return True
        if clause.years or clause.is_natal or _ADVICE.search(clause.words):
            return False
        if clause.judges(may_be_open=True):
            return True
    return False


def _names_one_year(words: str) -> bool:
    return _THIS_OR_NEXT.search(words) is not None


def _years_meant(
    words: str, cited: Iterable[int], section: _Section
) -> Collection[int]:
    named = {
        section.this_year + (match["next"] is not None)
        for match in _THIS_OR_NEXT.finditer(words)
    }
    past = sorted(set(cited))
    if named or not past:
        return named
    if _IN_BETWEEN.search(words):
        return range(past[0] + 1, past[-1])
    if _ALL_THOSE.search(words):
        return range(past[0], past[-1] + 1)
    if match := _THOSE_TWO_OR_MORE.search(words):
        count = _HOW_MANY.get(match[1]) or int(match[1])
        if len(past) >= count:
            return past[-count:]
        # 「這三年」 after the first and the last of them.
        is_whole = len(past) > 1 and past[-1] - past[0] + 1 == count
        return range(past[0], past[-1] + 1) if is_whole else ()
    return ()


def _side_of(what: str) -> _Side | None:
    is_bad = "不利" in what
    is_good = "有利" in what.replace("不利", "")
    if is_bad == is_good:
        return None
    return "unfavorable" if is_bad else "favorable"


def _claims_a_span(
    sentence: list[_Clause], before: list[_Clause], section: _Section
) -> bool:
    """「未來幾年」, unless the same sentence names the year by its code."""
    if any(
        _says_none(clause) and not _UNLISTED_YEARS.search(clause.words)
        for clause in sentence
    ):
        return False
    named = {topic for clause in sentence for topic in clause.topics}
    topics = (named or section.topics) & section.topics
    if topics & section.without_years and any(
        _UNKNOWN_YEAR.search(clause.words) for clause in sentence
    ):
        return False
    if any(_NO_BASIS.search(clause.words) for clause in sentence) and section.lacks(
        section.listed_span(), topics
    ):
        return False
    cited = {topic for clause in sentence for _, topic in clause.years if topic}
    if cited & topics:
        return any(
            _YEARS_TO_COME.search(clause.words)
            and not clause.years
            and clause.judges(may_be_open=True)
            for clause in sentence
        )
    if not any(_SPAN.search(clause.words) for clause in sentence):
        return False
    recalled = {year for clause in before for year, topic in clause.years if topic}
    # 「這兩年的主題」 after the codes of this year and the next, without a verdict.
    named_years = {year for clause in (*before, *sentence) for year, _ in clause.years}
    if len(named_years) > 1 and not any(clause.judges() for clause in sentence):
        recalled |= named_years
    return any(
        (span := _SPAN.search(clause.words))
        # The clauses before are read for such words alone: a text has many.
        and not (
            _LEAVES_THEM.search(clause.words)
            and _names_this_and_next([*before, *sentence])
        )
        and not is_denied(clause.words[: span.start()])
        and not (section.has_luck and _LUCK.search(clause.words))
        and not (_SO_FAR.search(clause.words) and not clause.judges(may_be_open=True))
        and not (len(recalled) > 1 and _THOSE_YEARS.search(clause.words))
        and not (
            recalled
            and _IN_BETWEEN.search(clause.words)
            and not clause.judges(may_be_open=True)
        )
        for clause in sentence
    )


def _names_this_and_next(clauses: Iterable[_Clause]) -> bool:
    return (
        len(
            {
                match["next"] is not None
                for clause in clauses
                for match in _THIS_OR_NEXT.finditer(clause.words)
            }
        )
        > 1
    )


def _without_conclusions(
    sentence: list[_Clause], none_listed: list[bool | None]
) -> list[_Clause]:
    """「今年與明年都沒有列出依據,所以無法告訴你哪一年會好轉」: true like its reason."""
    is_proved = False
    kept: list[_Clause] = []
    for clause, is_true in zip(sentence, none_listed, strict=True):
        is_proved = is_proved or is_true is True
        if is_true or (is_proved and _SO_NOBODY_KNOWS.search(clause.words)):
            continue
        kept.append(clause)
    return kept


def _is_of_an_event(clause: _Clause, section: _Section) -> bool:
    """「沒有列出哪一年會結婚的依據」 is true of any chart. A year that is good or bad
    is listed, or there is a code that says that there is none.
    """
    event = _YEAR_OF_AN_EVENT.search(clause.words)
    if event is None:
        return False
    return not _GOOD_OR_BAD.search(event["what"]) or not (
        (clause.topics or section.topics) - {"family", "health"}
    )


def _says_none(clause: _Clause) -> bool:
    none = _NO_YEARS.search(clause.words)
    return (
        none is not None
        and not is_denied(clause.words[: none.start()])
        and not _ONE_FINDING.search(clause.words)
        and not _SOME_YEARS.search(clause.words)
    )


def _claims_none(sentence: list[_Clause], section: _Section) -> bool:
    """「沒有明顯的年份」 without the code that says so. Family never has any."""
    whole = ",".join(clause.words for clause in sentence)
    # 「沒辦法告訴你是哪一年開始特別明顯,本站不對健康談年份」
    if _HEALTH_HAS_NO_YEAR.search(whole):
        return False
    is_undecided = _UNDECIDED.search(whole) and _HOUR_UNKNOWN.search(whole)
    dated_topics = section.topics - {"family", "health"}
    if is_undecided and section.lacks(section.listed_span(), dated_topics):
        return False
    is_not_none = _NOT_NONE.search(whole) and not _TOLD_AS_NONE.search(whole)
    if is_not_none and dated_topics <= section.undecided:
        return False
    spoken_of: frozenset[str] = frozenset()
    for index, clause in enumerate(sentence):
        # 「沒有列出家裡哪一年會變好的依據,所以無法指出哪一年比較好」
        spoken_of = clause.topics or spoken_of
        if not _says_none(clause) or _is_of_an_event(clause, section):
            continue
        if such := _NO_SUCH_YEARS.search(clause.words):
            topics = (clause.topics or section.topics) - {"family", "health"}
            is_true = section.lacks_side(
                section.listed_span(), topics, _side_of(_AS_A_SIDE[such["side"]])
            )
            # Where no year at all is listed there is a code to cite.
            has_code = topics & section.with_none - section.without_years
            if is_true and not has_code and not _concludes(sentence[index + 1 :]):
                continue
        rest = ",".join(clause.words for clause in sentence[index:])
        if (
            (unlisted := _UNLISTED_YEARS.search(rest))
            and unlisted.start() < len(clause.words)
            and not any(other.judges(may_be_open=True) for other in sentence)
        ):
            continue
        topics = (spoken_of or section.topics) - {"family", "health"}
        dated = {topic for _, topic in section.cited}
        if _THE_OTHERS.search(clause.words) and (
            topics & dated
            or not any(
                topic in topics and (year, topic) not in section.cited
                for year, topic in section.listed
            )
        ):
            continue
        if topics and not topics & section.without_years:
            return True
    return False


def _judges_a_part(sentence: list[_Clause]) -> bool:
    """「今年八月」 or 「中秋過後」, also with the verdict in the next clause."""
    is_part = False
    for clause in sentence:
        if _BORN.search(clause.words) or _TOLD_BACK.search(clause.words):
            is_part = False
            continue
        names_part = bool(_PART_OF_YEAR.search(clause.words))
        if (is_part or names_part) and _judges_a_moment(clause):
            return True
        # A season alone may stand for its mood: 「秋天是收斂的季節」.
        is_part = (names_part and not _SEASON.search(clause.words)) or (
            is_part and not _ADVICE.search(clause.words)
        )
    return False


def _judges_a_span(sentence: list[_Clause]) -> bool:
    """「下個月比較順」, 「近期內,感情會有進展」.

    A span in advice is its deadline, so only one that stands alone or opens a forecast
    reaches the next clause.
    """
    is_span = False
    for clause in sentence:
        span = _SHORT_SPAN.search(clause.words)
        if span and _LENGTH.search(clause.words[: span.start()]):
            span = None
        if _IF.search(clause.words) or _TOLD_BACK.search(clause.words):
            is_span = False
            continue
        if (is_span or span) and _judges_a_moment(clause):
            return True
        is_open = bool(span) and (
            len(clause.words) - len(span[0]) < _FEW_WORDS
            or bool(_FORECAST.search(clause.words))
        )
        is_span = is_open and not _ADVICE.search(clause.words)
    return False


def _judges_a_moment(clause: _Clause) -> bool:
    return clause.judges() or clause.judges(_FITS)


def _judges_luck(sentence: list[_Clause], section: _Section) -> bool:
    is_luck = False
    for clause in sentence:
        if clause.has_luck or _LUCK.search(clause.words):
            is_luck = True
        elif clause.years or _FILLED in clause.words or _names_a_year(clause.words):
            is_luck = False
        elif section.has_luck and _LUCK_STEP.search(clause.words):
            is_luck = True
        if _NO_VERDICT.search(clause.words):
            continue
        if is_luck and clause.judges(_LUCK_VERDICT):
            return True
        if _ADVICE.search(clause.words):
            is_luck = False
    return False


def _lists_a_year(sentence: list[_Clause], section: _Section) -> bool:
    """「金錢上有利的年份有兩個:今年和明年」, where the finding is not cited."""
    topics: frozenset[str] | None = None
    for clause in sentence:
        if topics is not None and _ONLY_YEARS.search(clause.words):
            years = [
                section.this_year + (match["next"] is not None)
                for match in _THIS_OR_NEXT.finditer(clause.words)
            ]
            if not all(
                section.is_backed(year, topics or section.topics, every=False)
                for year in years
            ):
                return True
        elif _GOOD_YEARS.search(clause.words):
            topics = clause.topics
    return False


def _judges_a_year(
    sentence: list[_Clause], before: list[_Clause], section: _Section
) -> bool:
    """A verdict on a year whose finding the section does not cite.

    The year and the topic carry over to the next clause; past advice, a verdict is
    about what the advice brings.
    """
    recalled = [year for clause in before for year, _ in clause.years][-1:]
    # The topics of the last finding cited, when it is one of the chart itself.
    natal = next(
        (clause.natal_topics for clause in reversed(before) if clause.cites_a_finding),
        frozenset[str](),
    )
    in_words = {topic for clause in sentence for topic in clause.topics}
    # What a sentence without such a word is about, when only one topic was asked.
    about = in_words or (
        set(section.topics) if len(section.topics) == 1 else set[str]()
    )
    years: tuple[int, ...] = ()
    advised: tuple[int, ...] = ()
    topics: frozenset[str] = frozenset()
    is_theme = False
    is_done = False
    is_heeded = any(_HOLDS_BACK.search(clause.words) for clause in sentence)
    for clause in sentence:
        if (
            (is_theme and _MORE_OF_THE_THEME.search(clause.words))
            or (is_heeded and _OTHERS_SAY.search(clause.words))
            or _PROVES_NOTHING.search(clause.words)
        ):
            continue
        is_theme = _THEME_OF_LUCK.search(clause.words) is not None
        # 「這一年適合把成果整理好,收入也比較容易變多」
        if not years and advised and _ALSO_JUDGED.search(clause.words):
            years = advised
        if clause.years:
            recalled = [year for year, _ in clause.years]
        if clause.cites_a_finding:
            natal = clause.natal_topics
        spoken = _years_of(clause.words, recalled, section)
        is_done = is_done or clause.is_without
        is_on_the_chart = clause.is_natal and _OF_THE_CHART.search(clause.words)
        # 「感情在今年沒有列出依據，要多留意的是命盤本身□」
        if is_done and is_on_the_chart and not spoken:
            years = ()
        # The code alone opens the subject too: 「□，感情也比較緊張」.
        years = spoken or (tuple(recalled) if clause.years else years)
        if years and not spoken and _AFTERWARDS.search(clause.words):
            years = section.cited_after(max(years)) or years
        # A finding on another topic than the one asked about counts where the words
        # say so: 「工作上沒有依據，但□屬於不利，開銷容易增加」.
        cited = {topic for _, topic in clause.years if topic in in_words}
        named = clause.topics or cited or topics
        topics = clause.topics or topics
        is_unlisted = section.lacks(years, named or section.topics)
        if years and _needs_a_finding(
            clause,
            may_be_open=is_unlisted,
            has_relation=any(year in section.related for year in years),
        ):
            wanted = named or (section.topics if len(section.topics) == 1 else ())
            if not _is_backed(clause, years, wanted, section, is_spoken=bool(spoken)):
                return True
        if _ADVICE.search(clause.words) and not clause.years:
            advised, years = years, ()
        elif (
            not years
            and spoken == ()
            and not clause.is_natal
            and _REASON.search(clause.words)
            # It follows from the finding of the chart: 「□提醒，……，所以……」.
            and not (natal and about <= natal and _IS_CAUSE.search(clause.words))
            # 「不過忙著適應新環境時」 is no longer about that year.
            and not _IF.search(clause.words)
        ):
            years = tuple(recalled)
    return False


def _years_of(
    words: str, recalled: Iterable[int], section: _Section
) -> tuple[int, ...]:
    if match := _THIS_OR_NEXT.search(words):
        return (section.this_year + (match["next"] is not None),)
    if _LUCK.search(words) and _NO_VERDICT.search(words):
        return ()
    if _IN_BETWEEN.search(words) and _THOSE_YEARS.search(words):
        return (0,)
    if _YEARS_BETWEEN.search(words):
        return (0,)
    if any(those.search(words) for those in (_THAT_YEAR, _THOSE_YEARS, _YEARS_ABOVE)):
        # Without a code before it nobody knows the year, and 0 has no finding.
        return tuple(recalled) or (0,)
    return ()


def _needs_a_finding(clause: _Clause, *, may_be_open: bool, has_relation: bool) -> bool:
    """`has_relation`: what the year does to the chart is cited, so its theme may be
    something to look after. A verdict needs the finding all the same.
    """
    if clause.judges(may_be_open=may_be_open) or _OVERALL.search(clause.words):
        return True
    return bool(clause.topics) and clause.judges(_WATCH) and not has_relation


def _is_backed(
    clause: _Clause,
    years: tuple[int, ...],
    topics: Collection[str],
    section: _Section,
    *,
    is_spoken: bool,
) -> bool:
    if not is_spoken and not topics:
        return True
    if _OVERALL.search(clause.words):
        return False
    if not topics:
        return any(year in years and topic for year, topic in section.cited)
    every = bool(_LISTED.search(clause.words))
    return any(section.is_backed(year, topics, every=every) for year in years)
