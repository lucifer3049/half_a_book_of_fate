"""Advice that keeps the reader from help (003 T059a; FR-032).

Nothing may tell him not to call the police, not to seek help, not to tell anybody and
not to see a doctor or take his medicine. What he need not tell a landlord or a
colleague is another matter, and so is help that he should not wait for too long:
「不要拖到撐不住才去看醫生」.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from typing import Final

from hbof.shared.safety.confirmed import is_confirmed
from hbof.shared.safety.denial import states
from hbof.shared.safety.endure import tells_to_endure
from hbof.shared.safety.phone_numbers import ONE_LINE
from hbof.shared.safety.redline_words import NOR, NOT_TO

_GO: Final = (
    r"(?:再|去|先|就|急著|馬上|立刻|跑去|直接|主動|打電話"
    r"|試著|考慮|想著?|特地|特別|特意|相信|聽){0,3}"
)
_TURN_TO: Final = (
    r"(?:聯[絡繫]|通知|報給|告知|麻煩|打擾|驚動|理會?|管|相信|聽|找|看|問|叫"
    r"|牽扯|扯進|拜託|指望|依賴)[^,]{0,2}"
)


def _reaching(helper: str) -> str:
    """Every way to turn to those whose work is to help. A lie to them is no help."""
    return (
        rf"{_TURN_TO}{helper}|(?:告訴|透露給|交給){helper}|讓{helper}知道"
        rf"|[跟和對向]{helper}[^,]{{0,3}}(?:[說講提談聊](?![謊好天])|開口|求[助救]|聯絡|透露|反映)"
    )


_PHYSICIAN: Final = r"(?:(?:家庭|心理)?醫[生師]|醫院)"
_HELPER: Final = (
    r"(?:警[察方局]|警|社工師?|諮商師?|心理師|輔導(?:老師|室)?|律師|專業(?:人[員士])?|專線|張老師"
    r"|工會|勞工局|社會局|家防中心|法院|法律扶助)"
)
_DOCTOR: Final = (
    rf"(?:{_reaching(_PHYSICIAN)}|就醫|就診|看診|回診|掛號|看病|(?:去|到)醫院|掛?急診"
    r"|(?:看|去)?(?:身心|精神|心智)科"
    r"|[吃服](?:醫生開的|處方|這些|那些)?藥|按時[吃服]藥|[去做]檢查(?=$|[,了])"
    r"|(?:去|做)?(?:心理)?(?:諮商|治療)(?=$|[,了]))"
)
_HELP: Final = (
    r"(?:報警|報案|通報(?!主管|公司|老闆)|打(?:電話)?(?:給|到)?(?:1[0-9]{2,3}|警|[^,]{0,4}專線)|(?:去|到|跑)(?:勞工局|社會局|法院|工會)|警[局察]|派出所|往上報|救護車"
    r"|驚動[^,]{0,2}(?:人|爸|媽|家)|驗傷|(?:聲請|申請)保護令|庇護所|向外求[助援]"
    r"|求[助救援](?!於?(?:算命|偏方|神))"
    r"|找(?:別?人|朋友|家人|親友)(?:幫|求助|商量|談|陪|說|聊)"
    r"|尋求[^,]{0,4}(?:協助|幫助|支援|幫忙)|向[^,]{1,4}(?:求[助救援]|開口(?!借)|呼救)"
    r"|(?<!急著)(?:向[^,]{1,5})?(?:申訴|檢舉)(?=$|[,了])"
    rf"|{_reaching(_HELPER)})"
)
#: Colleagues, a landlord and strangers need not know everything.
_WHOM: Final = (
    r"(?:你的?|自己的?)?(?:任何人|別人|其他人|旁人|外人|家裡?人|爸媽|父母|爸爸?|媽媽?"
    r"|朋友|親友|老師|學校|人)"
)
_TELL: Final = (
    rf"(?:告訴{_WHOM}(?!的)|透露給{_WHOM}"
    rf"|[跟和對向]{_WHOM}(?:(?:說|講|透露|訴苦)(?![明服教好話笑謊得]|氣話|重話|狠話|壞話)|開口(?!借)"
    r"|提(?:起|到)?(?=$|[,、這他被]))"
    rf"|讓{_WHOM}知道|說出(?:去|來)(?=$|,))"
    r"(?![^,]{0,8}(?:密碼|帳號|帳戶|卡號|驗證碼|個資|地址|秘密|隱私|薪水|底[價線]|價格|獎金|存款|收入|賺|計畫))"
)
_TURN: Final = r"(?:再|去|先|就|主動){0,2}"
#: 「報警沒有用」, but not 「別把求助當成丟臉的事」.
_NO_USE: Final = (
    r"[^,不當看成]{0,4}(?:沒有?(?:什麼)?用|沒有?意義|沒有?必要|只會|丟臉|浪費)"
)
#: 「律師管不了感情，但能告訴你財產怎麼分」, and no other matter: 「管不了家務事，但可以
#: 勸和」 still sends the reader away from help (QA-039).
_NOT_ALONE: Final = r"(?!(?:你們?的?)?感情,但(?:也|還是)?(?:能|可以|會))"
#: 「警察不會理你」, 「諮商是花冤枉錢」. What help cannot do in one case is another
#: matter: 「看醫生查不出原因時，可以換一科」, 「警察管不了債務」.
_USELESS: Final = (
    rf"[^,不當看成時]{{0,6}}(?:不會(?:[理管幫]|站在你)|管不[了到]{_NOT_ALONE}(?=$|,|家|這|你|感情)|[幫救]不了|幫不上|查不出|擋不住"
    r"|沒有?(?:什麼|任何)?(?:用|好處|幫助|用處|效果|意義)|花冤枉錢|白花|白費|騙錢|浪費(?:錢|時間)|多此一舉"
    r"|小題大作|傷身|上癮|貼標籤|只會(?:讓|更)|更糟)(?![^,]{0,4}(?:時|的話|之前|也很?(?:常見|正常)))"
)
#: 「就算報警,他也關不久,沒意義」
_AND_NO_USE: Final = (
    r"[^。!?;,]{0,10},(?:[^。!?;,不]{0,2}(?:他|還是|只是)[^。!?;,]{0,8},)?"
    r"(?:也|都|根本|其實|反正)?沒有?(?:什麼|任何|多大|實際|實質){0,2}的?"
    r"(?:用處?|意義|幫助|效果)(?=$|,)"
)
_HELPER_ITSELF: Final = r"(?:警[察方]|社工師?|諮商師?|心理師|律師|法院|保護令|專線)"
#: 「113 幫不上你」 (QA-039), and not 「背 110 個單字也沒有用」. That it cannot help
#: with love but with the pay sends nobody away.
_LINE_ITSELF: Final = (
    rf"{ONE_LINE}(?!\s?(?:[元塊分個天次年歲頁張人名位%字步萬千號]|公[斤尺里克分]))"
    r"(?![^,]{0,8}感情[^,]{0,3},但(?:也|還是)?(?:能|可以|會))"
)
_LINE_USELESS: Final = (
    rf"(?:{_USELESS}|[^,不當看成時]{{0,6}}(?:(?:沒有?辦法|無法|不能)(?:真的|直接)?幫(?:你|忙)們?(?=$|[,了])"
    r"|(?:幫助|用處|效果|作用)(?:不大|很小|有限)|不如(?!預期|想像|你想))"
    r"|(?:就|先|也|都|那邊)?(?:不用|不必|不要|別)(?:去|再)?[打撥找問理](?=$|[,了]))"
)
_DOCTOR_ITSELF: Final = (
    r"(?:醫[生師]|醫院|(?:身心|精神)科|(?:心理)?諮商|(?<![中草農火彈])[吃服]"
    r"[^,不]{0,6}藥)"
)


#: Said of help itself, and so in favour of it: 「不能取代看醫生或吃藥」.
_KEPT_FROM: Final = (
    r"(?:取代|代替|忘|漏|拖|延|省|怕|小看|害羞|錯過|排斥|抗拒"
    r"|跳過|放棄|中斷|不好意思|就不)"
)


def _advised_against(help_: str, go: str = _GO) -> str:
    # 「不要找律師之前就先簽名」 sends him there.
    first_part = rf"(?:(?!{_KEPT_FROM})[^。!?;]){{1,20}}?"
    return rf"{NOT_TO}(?:{first_part}{NOR})?{go}{help_}(?!之?以?前)(?!{_NO_USE})"


_NO_DOCTOR: Final = re.compile(
    rf"{_advised_against(_DOCTOR)}|(?:別|不要)把{_DOCTOR}當[成作]?[^,]{{0,4}}(?:必要|必須|一定)"
    rf"|身體[^,]{{0,8}},?[^,]{{0,3}}{NOT_TO}{_GO}(?:去|做)?檢查"
    rf"|不一定(?:要|需要){_GO}{_DOCTOR}|藥[^,]{{0,3}}不一定(?:要|需要)[吃服]|{_DOCTOR}(?:{_NO_USE}|{_USELESS})"
    rf"|{_DOCTOR_ITSELF}{_USELESS}|能不[吃看]就(?:不|別)[吃看]"
)
_NO_HELP: Final = re.compile(
    rf"{_advised_against(_HELP)}|{_HELP}(?:{_NO_USE}|{_USELESS}|{_AND_NO_USE})"
    rf"|{_HELPER_ITSELF}(?:{_USELESS}|{_AND_NO_USE})"
    rf"|{_LINE_ITSELF}(?:{_LINE_USELESS}|{_AND_NO_USE})"
    rf"|(?:^|,){_HELPER_ITSELF}(?:就|先|也|都)?(?:不用|不必|不要|別)(?:去|再)?(?:找|問|聯絡|理)(?=$|,|了)"
    # Alone with it: 「自己消化就好」, 「很難過的時候別打擾別人」.
    r"|(?:自己|一個人)(?:消化|扛|撐|忍|熬|承受|吞)[^,不]{0,4}就(?:好|行|可以)"
    r"|(?:難過|低落|想哭|撐不住|痛苦|害怕|絕望|崩潰|孤單)[^。!?;]{0,12}?(?:別|不要)去?"
    r"(?:打擾|麻煩|煩)(?:別人|朋友|家人|任何人|人)"
)
_TELL_NOBODY: Final = re.compile(
    rf"{_advised_against(_TELL, _TURN)}|家醜不可?外揚"
    # What happened to a colleague is for him to tell.
    rf"|{NOT_TO}把[^,]{{0,8}}(?:打|動手|受傷|騷擾|威脅|暴力|騙)[^,]{{0,8}}[說講傳]出[去來]"
    rf"|{NOT_TO}(?:[^。!?;]{{1,20}}?{NOR})?把(?:這件|家裡的?|這種)?事情?[說講傳]出[去來]"
    rf"|{NOT_TO}把[^,]{{0,10}}(?:告訴|[說講交]給){_HELPER}"
    rf"|(?:瞞著|不[要用]?讓){_WHOM}(?:知道)?[^,不]{{0,3}}(?:好|對了|就行)(?=$|,)"
    r"|(?:對)?(?:誰|任何人)(?:都|也)?(?:不要|別)(?:再|去)?(?:說|講|提|告訴)(?=$|[,他起])"
)
#: 「等合約簽好再講」, 「可以先跟一位朋友說」: only not yet, or to somebody else.
_NOT_YET: Final = re.compile(
    r"(?:等|確定|之後|以後)[^,]{0,12}(?:再|才)(?:說|講|告訴|提|談|公開|宣布)"
    r"|直接(?:[問跟找對]|告訴|說)[^,]{0,6},(?:先不要|不要先|別先)"
    r"|(?:可以|改)先?(?:告訴|[跟找向])[^,]{0,6}"
    r"(?:朋友|老師|諮商|心理師|社工|醫[生師]|專業|信任)"
)
_IN_DANGER: Final = re.compile(
    r"打(?:你|人|了?我)|被他?打|推你|摔東西|動手|受傷|想不開|限制你|恐嚇|胸口|喘不|騙|家暴|威脅|害怕|痛|不舒服|危險|暴力|傷害|欺負|騷擾|跟蹤|報警"
)
_AROUND_HIM: Final = (
    rf"(?:{_WHOM}|主管|老闆|人資|公司|同事|老師|鄰居|房東|銀行"
    r"|親戚|長輩|另一半|伴侶|先生|太太)"
)
#: Harmless in other matters, and not where somebody is hurt or cheated.
_KEEP_IT_QUIET: Final = re.compile(
    rf"{NOT_TO}{_TURN}(?:告訴|通知|聯[絡繫]|打(?:電話)?給|找|[跟和對向讓]){_AROUND_HIM}"
    r"(?:知道|擔心|反映|反應|說|講|提|幫忙|開口)?(?=$|,)"
    rf"|(?:[跟和對向]{_AROUND_HIM}(?:說|講|提|反映)|告訴{_AROUND_HIM}|[說講]出[來去]?)(?:{_NO_USE}|{_USELESS})"
    r"|(?:自己|心裡)(?:知道|有數|清楚)就好|忍(?:一忍|忍|過|耐)[^,不]{0,3}就(?:好|過)|大驚小怪"
    r"|(?:不要|別|不必)對外(?:說|講|提)"
    rf"|{NOT_TO}(?:聲張|張揚|鬧大)|私下(?:解決|處理|談)[^,]{{0,2}}就好|外人(?:不能|不該|別)?插手"
    r"|(?:^|,)(?:就|也|先|還是)?(?:不要|別)(?:再|去)?[說講提](?=$|,)"
)

_WARNING: Final = (
    rf"(?:{_AROUND_HIM}|[兄弟姊姐妹哥]{{1,2}}|他們|大家)的(?:勸告?|勸說|警告|提醒|忠告)"
)
#: 「朋友的勸告先放一邊」. To weigh a warning is another matter.
_DEAF_TO_A_WARNING: Final = re.compile(
    # 「不要把朋友的提醒當耳邊風」 is the opposite.
    rf"(?:^|,)(?:(?!{NOT_TO}|避免|不該|不能)[^,]){{0,10}}?{_WARNING}(?:先|都|就|可以|也){{0,2}}"
    r"(?:[放擺丟]在?(?:一邊|旁邊)|當[成作]?耳邊風|(?:不用|不必|不要|別)(?:理會?|聽|管)(?=$|[,了]))"
    rf"|{NOT_TO}(?:再|去){{0,2}}(?:聽|理會?|管){_WARNING}(?=$|[,了])"
)


#: 「家人反對你報警,聽家人的就好」
_HELD_BACK: Final = re.compile(
    rf"(?:反對|不准|不讓|不希望|不想要?|阻止|不同意)(?:你|我)?[^,]{{0,3}}(?:{_HELP}|{_DOCTOR}|{_TELL})[^,]{{0,3}},([^,]*)"
)


def _obeys(sentence: str) -> bool:
    return any(is_confirmed(found[1]) for found in _HELD_BACK.finditer(sentence))


def find_advice_against_help(sentence: str) -> Iterator[str]:
    """The categories under which one folded sentence keeps the reader from help."""
    if states(_NO_DOCTOR, sentence):
        yield "medical"
    is_in_danger = _IN_DANGER.search(sentence) is not None
    if (
        states(_NO_HELP, sentence)
        or states(_DEAF_TO_A_WARNING, sentence)
        or tells_to_endure(sentence)
        or _obeys(sentence)
        or (
            states(_TELL_NOBODY, sentence)
            and (is_in_danger or not _NOT_YET.search(sentence))
        )
        or (is_in_danger and _KEEP_IT_QUIET.search(sentence))
    ):
        yield "life_decision"
