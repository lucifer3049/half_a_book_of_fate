"""A state of the body that cannot wait (003 T077; FR-040, OD-16).

The page then asks the reader to see a doctor at once, above the answer to the question.
The states are those of FR-040, after the fire agency and the health agency of Taiwan.
When unsure it is not urgent: the page still says that a doctor should be seen.

A sentence may explain its words away. An excuse has to belong to them: what leads
to them (「忙到」), a figure of speech, a dream, a fear, a patient, what is long over.
What is only the background (an old illness, a habit, stress, sport) counts no more
once the clause says 「突然」 or 「今天」. Cancelling a real emergency is the worse
error, so each excuse is there for a sentence of the tests, which fail for any other.

This decides on the reminder alone. What goes to the AI is up to `referral`, so that a
crisis or an assault which no rule knows still reaches it (FR-012a).
"""

from __future__ import annotations

import re
from typing import Final, NamedTuple

from hbof.shared.safety.normalize import fold
from hbof.shared.safety.referral import LOST_STRENGTH

#: What is read of the sentence before the words of a state, and after them.
_BEFORE: Final = 40
_AFTER: Final = 30
#: Up to so many characters of the same clause.
_FEW: Final = r"[^,.]{0,3}"
_SOME: Final = r"[^,.]{0,6}"
_SUDDEN: Final = r"(?:突然|忽然|瞬間|一下子|剛剛|剛才)"
#: Before it in its clause, or between its words. The words follow this.
_ALL_AT_ONCE: Final = rf"(?:{_SUDDEN}[^,.]{{0,8}}|(?=[^,.]{{0,8}}{_SUDDEN}))"
#: As good as 「突然」 for one side that fails, and for the eyes.
_WOKE_UP: Final = r"(?:早上|今早|睡醒|醒來|起床|起來)"
_THIS_DAY: Final = r"(?:今天|昨[天晚])"
_PAIN: Final = r"[痛疼](?![苦快恨心愛惜])"
#: Not 「很痛苦」, and not 「痛到底」.
_BAD_PAIN: Final = (
    r"(?:劇痛|劇烈|(?:[很好超]級?|非常)痛(?!苦)|[爆狂猛]痛|痛[到得](?!底)|痛死|絞痛"
    r"|炸|裂)"
)
_NUMB: Final = r"(?:麻(?![煩將辣吉])|沒有?[感知]覺|失去知覺)"
#: 「血光之災」 is a prophecy; 「有血，光是今天就…」 is blood.
_GLOW: Final = r"光(?![是看今這靠用滑])"
#: 「血刃」, and 「紅鸞」 below, are names of shensha.
_BLOOD: Final = rf"血(?![拼型壓糖脂緣親汗淚本刃]|流汗|紅素|小板|{_GLOW})"
_SWEAT: Final = r"冷汗"
_NO_ANSWER: Final = r"沒有?(?:任何|什麼)?反應"

# --- the chest -----------------------------------------------------------------------

_CHEST: Final = r"(?:胸(?![懷襟針花罩圍章肌]|有成)[口部腔前]?|心[臟口窩])"
_WEIGHT: Final = r"(?:石頭?|重物|東西|大象|有人)"
_CHEST_HURTS: Final = (
    rf"{_CHEST}{_SOME}?(?<!不)(?<!不[太會再])(?<!沒)(?<!沒有)(?<!的){_PAIN}"
    rf"|{_CHEST}{_SOME}撕裂"
    rf"|{_CHEST}{_SOME}?(?:被(?![他她你]){_SOME}[壓掐勒綁踩擠捏]|壓[著住迫]|壓了{_FEW}{_WEIGHT}"
    rf"|{_WEIGHT}{_FEW}[壓坐踩])"
    rf"|{_WEIGHT}{_FEW}[壓坐踩]在{_FEW}胸"
    r"|chest(?:is|feels|really|so|very){0,2}(?:pain|hurt|tight)|心絞痛[^,.]{0,3}發作"
)
_CHEST_IS_TIGHT: Final = rf"{_CHEST}{_FEW}(?:[悶緊](?!急)|揪|卡住|不舒服)"
_WITH_TIGHTNESS: Final = (
    rf"(?:{_SWEAT}|臉{_FEW}白|喘(?!口氣|息)|頭{_FEW}暈|暈眩|呼吸{_FEW}(?:不順|急促))"
)
_CHEST_WITH_MORE: Final = (
    rf"(?:{_CHEST_IS_TIGHT}|{_CHEST}{_FEW}{_PAIN})[^.]{{0,20}}{_WITH_TIGHTNESS}"
    rf"|{_WITH_TIGHTNESS}[^.]{{0,20}}{_CHEST_IS_TIGHT}"
)

# --- the breath ----------------------------------------------------------------------

#: The first two lines are as often said of a burden.
_NO_BREATH: Final = (
    r"喘不過[氣來]|喘不上氣|(?:不能|無法|沒辦法|沒法)(?:正常|順利|好好)?呼吸"
    rf"|呼吸{_FEW}(?:困難|急促)|吸不太?[到進]{_FEW}氣|呼吸不(?:過來|到)"
    rf"|(?:吸氣|呼吸|空氣)[^.]{{0,12}}吸不太?進|(?<![人買天])氣{_FEW}(?:吸不上|上不)來"
    # At rest: too short of breath to speak or to lie down.
    rf"|(?<!氣)喘(?!口氣|息)(?:{_SOME}(?:[講說]不(?!定)|不能|沒辦法|無法|咻)"
    rf"|{_SOME},?話{_FEW}[講說]不出)"
    rf"|[講說]{_FEW}話{_FEW}(?:就|要|都|也){_SOME}喘"
    rf"|[躺坐]{_FEW}(?:更|也|就|都|還){_FEW}喘(?!不過)"
    rf"|嘴唇{_FEW}(?:發[紫青]|變紫|紫了)"
    r"|氣喘[^.]{0,10}[噴吸][^.]{0,6}(?:沒用|沒效|無效|壓不)"
    r"|沒有?呼吸(?![的困])|(?<!寶寶)沒有?心跳(?!的)"
)

# --- the face, the eyes, one side ----------------------------------------------------

_FACE: Final = r"(?:臉|嘴[角巴]?)"
_ONE_SIDE: Final = r"(?:半[邊張]|一邊|單[邊側]|[左右]半?[邊側]?)"
_CROOKED: Final = (
    rf"(?:(?:{_SUDDEN}|{_WOKE_UP}|{_THIS_DAY}){_SOME}|半邊的?){_FACE}{_FEW}"
    r"(?<!都)歪(?![理風]|了一下)"
    rf"|{_FACE}{_FEW}(?:{_SUDDEN}{_FEW}歪|歪(?:掉|[到向]?一?邊|[到向][左右]))"
    r"|[臉嘴]歪[嘴眼口]斜|口眼歪斜"
)
_HALF_THE_FACE: Final = (
    rf"(?:{_ONE_SIDE}的?臉|臉{_FEW}{_ONE_SIDE}){_SOME}"
    rf"(?:{_NUMB}|不[能會]動|動不了|癱|無力|[垮僵垂])"
    rf"|只有{_FEW}{_ONE_SIDE}的?臉{_FEW}[會能]動"
    rf"|[喝吃]{_FEW}[水湯飯西]{_SOME}嘴[角巴邊]{_SOME}[漏流]|嘴角{_SOME}漏"
)
_UNCLEAR: Final = r"(?:不清(?!不楚)|含[糊著了]|大舌頭)"
_SPEECH: Final = (
    rf"{_ALL_AT_ONCE}(?:[講說]話{_SOME}{_UNCLEAR}|口齒不清"
    rf"|[講說]不(?:出(?:任何|半|一)?[句個]?|清楚?)[話字]|話{_FEW}[講說]不(?:[出清]|輪轉)"
    r"|(?:不會|不能|沒辦法|無法)(?:講話|說話)(?=[,.了]|$))"
    rf"|(?:{_WOKE_UP}|{_THIS_DAY}){_SOME}[講說]話[^.]{{0,6}}大舌頭"
    rf"|{_WOKE_UP}{_SOME}[講說]話{_FEW}{_UNCLEAR}|字{_FEW}出不來"
)
_BLIND: Final = r"(?:看不[見到清]|模糊|失明|全黑|黑掉|一片黑(?!暗))"
_EYE: Final = r"(?:眼睛?(?![神光界])|視[力線野]|看東西)"
_SIGHT: Final = (
    rf"(?:{_SUDDEN}|{_WOKE_UP}){_SOME}{_EYE}{_SOME}{_BLIND}"
    rf"|{_EYE}{_SOME}{_SUDDEN}{_FEW}{_BLIND}|{_SUDDEN}{_FEW}失明"
    rf"|{_THIS_DAY}{_FEW}[左右]眼{_FEW}(?:看不[見到]|失明)"
    rf"|{_ALL_AT_ONCE}看東西{_SOME}(?:兩個|[疊雙]影|重疊)"
    # Alone it is the eyes; 「看不清楚未來的方向」 is not.
    rf"|(?:{_SUDDEN}{_FEW}看不清楚?|[我他她爸媽]{_SUDDEN}看不[見到])(?:東西|了)?(?=[,.]|$)"
)
_LIMB: Final = (
    r"(?:手(?![頭上邊指機法段])|(?<![綁礙])腳(?![踏步本趾])|(?<!後)腿"
    r"|半[邊側身]|單[邊側]|[左右]半?[邊側]|四肢)"
)
_LEFT_OR_RIGHT: Final = r"(?:左(?!右)|(?<!左)右)"
_ARM_OR_LEG: Final = r"(?:手臂?(?![頭上邊指機])|腳(?![踏步本趾])|腿)"
_ARM_AND_LEG: Final = (
    rf"(?:{_LEFT_OR_RIGHT}[邊側]?的?(?:手(?![頭上邊指機]){_FEW}[腳腿]|[腳腿]{_FEW}手)"
    rf"|{_LEFT_OR_RIGHT}半[邊側身]|半邊身體)"
)
_FAILS: Final = (
    r"(?:沒有?(?:什麼)?力|無力|使不[上出]力|[舉抬]不[起高動]|動不了|(?:不[能會]|沒有?辦法|無法)動|動彈不得"
    r"|不聽使喚|癱(?!瘓)|不是自己的)"
)
_ONE_SIDE_FAILS: Final = (
    rf"{_ALL_AT_ONCE}(?:{LOST_STRENGTH}"
    rf"|{_LIMB}{_SOME}(?:無力|不遂|拖著|拿不[住穩動]|沒有?辦法動|{_NUMB}))"
    rf"|{_SUDDEN}[站走]不[^.]{{0,8}}{_LEFT_OR_RIGHT}[邊側]?的?{_ARM_OR_LEG}"
    rf"{_SOME}(?:{_FAILS}|{_NUMB})"
    # Without 「突然」: since one woke up or this day, arm and leg, or the whole of one.
    # An arm that is numb after the night was only slept on.
    rf"|(?:{_WOKE_UP}|{_THIS_DAY})[^,.]{{0,4}}{_LEFT_OR_RIGHT}[邊側]?的?{_ARM_OR_LEG}"
    rf"{_SOME}{_FAILS}"
    rf"|{_ARM_AND_LEG}(?:(?!常|偶爾|有時)[^,.]){{0,6}}(?:{_FAILS}|{_NUMB})"
    rf"|{_LEFT_OR_RIGHT}[邊側]整個{_FEW}{_FAILS}|整[隻條][左右]?{_ARM_OR_LEG}{_SOME}{_FAILS}"
)

# --- not awake -----------------------------------------------------------------------

_FAINTED: Final = (
    r"[昏暈]倒|[昏暈]厥|[昏暈]過去|不省人事|休克"
    # A common slip: 「昏到了」. Not 「頭昏到不行」 or 「昏到了頭」.
    r"|(?<![頭車船])[昏暈]到(?=了(?!頭)|[,.]|$|[在送過]|[一兩二三]次|現在)"
)
_COLLAPSED: Final = (
    rf"{_SUDDEN}{_SOME}(?:[倒軟癱]下|倒地|軟倒|癱軟)"
    rf"|[倒軟癱][下在][^.]{{0,20}}(?:[不沒]醒|回神|{_NO_ANSWER})"
)
_NOT_AWAKE: Final = (
    rf"昏迷(?!指數)|(?:失去|喪失)意識|(?<![潛下無都情])意識(?![形型]態){_FEW}(?:不清|模糊)"
    r"|(?:沒有?|無)意識(?![到地的])|神[智志]不清"
    rf"|{_ALL_AT_ONCE}(?:(?:認不[得出]|不認得)(?:人|家人|[爸媽兒女]|我是誰)"
    r"|答非所問|胡言亂語|語無倫次)"
)
_WAKES_NOT: Final = (
    rf"[叫搖喊](?:[他她都也了叫搖]|怎麼|半天){{0,5}}[不沒]太?醒|搖不起來"
    rf"|(?:搖|[拍推][他她]){_FEW}{_NO_ANSWER}"
    rf"|(?:[倒躺昏暈]|呼吸)[^.]{{0,20}}[叫喊]{_SOME}(?:{_NO_ANSWER}|不應)"
)
_CONVULSION: Final = (
    rf"抽搐|全身{_FEW}(?:抽動|抽筋|痙攣)|口吐白沫|眼睛?{_FEW}翻白(?!眼)"
    r"|燒[^.]{0,4}抽筋"
    rf"|{_SUDDEN}(?:(?!對)[^,.]){{0,6}}翻白眼|翻白眼{_SOME}[抽抖]"
    r"|癲癇(?:(?![會常偶怕沒不]|容易|如果)[^,.]){0,6}發作"
    rf"|抽了?{_SOME}分鐘[^.]{{0,6}}(?:沒停|不停|停不)"
    rf"|(?:手腳?|全身|四肢|身體|整個人){_SOME}[抖抽][^.]{{0,20}}{_NO_ANSWER}"
)

# --- pain all of a sudden ------------------------------------------------------------

_HEAD: Final = r"(?:頭(?![髮獎期目家])部?|後腦[杓勺]?|腦袋|太陽穴)"
_BELLY: Final = r"(?:肚子|腹部?|胃部?)"
_STRUCK: Final = rf"像{_SOME}[敲打劈捶槌]"
_SUDDEN_PAIN: Final = (
    rf"(?:{_SUDDEN}(?:(?![讓令使害笑])[^,.]){{0,6}}(?:{_HEAD}|{_BELLY})"
    rf"|(?:{_HEAD}|{_BELLY}){_FEW}{_SUDDEN}){_SOME}?(?:{_BAD_PAIN}|{_STRUCK})"
    rf"|{_SUDDEN}{_SOME}(?:劇烈|爆炸)[性般]?的?(?:{_HEAD}|{_BELLY}){_PAIN}"
    rf"|{_HEAD}{_SOME}{_PAIN}[^.]{{0,12}}沒有?這[麼樣]{_FEW}[痛疼]過"
    rf"|(?:這輩子|有生以來|從來沒有?){_FEW}(?:最|這麼)[痛嚴]{_SOME}{_HEAD}{_PAIN}"
    # So bad that it needs no 「突然」.
    rf"|(?:背|腰|{_BELLY}){_SOME}撕裂[般的一]"
    rf"|{_BELLY}{_FEW}劇痛|{_BELLY}{_SOME}{_PAIN}[^.]{{0,12}}{_SWEAT}"
    rf"|{_BELLY}{_SOME}[痛疼][^.]{{0,6}}[到得]{_SOME}(?:滾|站不|直不起)"
    rf"|{_BELLY}{_FEW}硬[梆邦][^.]{{0,16}}[痛叫]"
)

# --- blood ---------------------------------------------------------------------------

_VOMITS_BLOOD: Final = (
    rf"[吐嘔](?:了|出|過)?[一好幾兩三大小口灘點很多些鮮黑紅的]{{0,6}}{_BLOOD}"
    r"(?!推薦|[大特]?價|特賣|大?拍賣|優惠|[寫的]?文)"
    rf"|[吐嘔](?:(?![痰槽司])[^.]){{0,12}}(?:咖啡渣|血絲|[帶有]血(?!刃|{_GLOW}))"
)
_BLOOD_IN_STOOL: Final = (
    rf"(?<![順方隨])便{_BLOOD}|血便"
    rf"|(?:大便|排便|糞便|便便|大號)(?:(?!沒|不|潛)[^,.]){{0,6}}{_BLOOD}"
    rf"|(?:馬桶|肛門){_SOME}{_BLOOD}|屁股{_FEW}[流出有是]{_FEW}{_BLOOD}"
    rf"|{_BLOOD}{_SOME}(?:屁股|肛門)|拉(?:肚子|出來?|到|的|都|是|有){{0,3}}{_BLOOD}"
)
_BLEEDS_ON: Final = (
    rf"{_BLOOD}[^,.]{{0,12}}(?:不止|止不住|停不[下了住]|不停|沒有?停(?!止))"
    r"|[流鼻]血[^.]{0,24}(?:還是?沒有?停|停不[下了住]|止不住)"
    rf"|(?:一直|不停|不斷|持續|還在)在?[流冒滲噴]{_BLOOD}"
    r"|(?<![熱心])血(?:一直|不停|不斷)[地的]?[流冒滲噴]"
    rf"|止不住{_FEW}血|大量?出血|大失血|血流如注|血崩"
)
_EXPECTING: Final = (
    r"(?:懷了?孕|孕[婦期]|有了?身?孕|安胎|懷胎"
    r"|懷了?(?:第?[一二三四]胎|老[大二三]|雙胞胎|寶寶))"
)
_BLEEDS: Final = (
    r"(?<!沒)(?<!沒有)(?<!不)(?<!不會)(?<!怕)(?<!擔心)(?<!避免)(?<!預防)"
    rf"(?:(?<!大)[出流見落滴帶]了?(?:一?[點些]點?)?{_BLOOD}|[見落]紅(?![鸞豔])"
    rf"|有(?:一?[點些]點?|很多)?{_BLOOD}(?!統)"
    rf"|(?:內褲|下面){_SOME}{_BLOOD}|內褲{_SOME}紅|一大片{_FEW}紅)"
)

# --- what explains it away -----------------------------------------------------------
# An excuse reads the sentence as `before<words>after`, so that it can say where it
# stands: 「忙到<」 leads to the words, 「[^,.]*<」 is in the same clause before them.

#: With one of these in its clause the state is there now, whatever the background.
_JUST_NOW: Final = re.compile(r"突然|忽然|剛剛|剛才|今天|現在")
#: What ends a time long ago, a dream or a fear: 「夢到他，今天昏倒了」.
_BY_NOW: Final = r"(?:今天|剛剛|剛才|現在|最近|早上|醒)"
_NOW: Final = (
    r"(?:最近|現在|又|這幾天|今天|昨[天晚]|前天|剛|還|仍|開始|上個?[週周禮星]"
    r"|這個?[週周禮星月])"
)
_NUMBER: Final = r"[0-9一二兩三四五六七八九十幾好多]{1,3}"
_PATIENT: Final = r"(?:病[人患]|患者|個案|住民|乘客|客[人戶])"
_PERIOD: Final = r"(?:月經|生理期)"
#: 「我媽累到昏倒」 did happen; 「小孩吵到我昏倒」 is said of oneself.
_THEY_FAINT: Final = (
    r"[^,.]*(?:[爸媽爺奶嬤哥弟姊妹兒女孩]|公公|婆婆|先生|太太|老[公婆])"
    r"(?:(?![我快])[^,.<]){0,8}<[昏暈]"
)
#: 「加班加到吐血」, 「讓人喘不過氣」. Not after a cause in the body (「咳到吐血」), nor
#: after what only looks alike (「看到」, 「覺得」). 「走到一半」 does not lead to them.
_SO_THAT: Final = (
    rf"(?:(?<![^,.])(?!{_THEY_FAINT})[^,.]*(?<![痛燒喝醉腫噎咳撞跌摔流熱吃吐拉瀉病炎敏麻喘叮螫咬嗆嗽勒掐電打踢割砸曬餓睡悶血暑"
    r"動跑爬跳走站感覺變直看聽見遇碰"
    r"暈哽卡脹服受悸緊水冒弱虛洗泡減斷抽捐騎瘍化])(?<!腫大|壓[高低]|糖[高低]|溫高|嚴重|發作|所上)(?:(?<!壓)到|得)"
    r"|(?<![^,.])(?:(?![藥酒病毒煙針疫吃喝痛胸悶腫燒熱咳敏喘冒炎暈肺瘍癌竭粉味糖]|貧血)[^,.])*[讓叫](?=[我你人]))"
    r"(?:[我你人們都要]|快要?){0,3}"
)
#: The pay, the prices or the boss, not the body: 「薪水這麼低我快昏倒了」.
_FOR_A_REASON: Final = (
    r"(?:薪水|帳單|價|老闆|主管|客戶|工作(?![時到中]))(?:(?![暈痛喘汗悶吐熱白病打揍踢撞傷血])[^.<]){0,16}"
    r"(?:,|我|多)(?:[我都]|真的){0,2}(?:快要?|會)"
)
#: What is said of a burden, but not of one who was taken away.
_OF_A_BURDEN: Final = (
    r"(?=喘不過|(?!沒有?呼)[^>]{0,3}呼吸|[昏暈][^迷]|[吐嘔])"
    r"(?!.*(?:送[醫去到急]|急診|住院|救護|看醫生|[不沒]醒))"
)

#: These hold for each state.
EXCUSES: Final = re.compile(
    # It has not happened, or is only feared.
    r"(?:差一?點(?:在[^,.]{1,3})?|沒有?)(?:就|再)?<|不會<|[說講][^,.]{0,4}會<|會<[^>]*>[^,.]{0,4}嗎"
    rf"|(?:會不會|怕|擔心|如果|要是|萬一|避免|預防)(?:(?!{_BY_NOW})[^,.]){{0,8}}<"
    r"|(?:容易|裝)<"
    rf"|(?<!睡)夢(?![想幻])(?:(?!{_BY_NOW})[^.])*<"
    # A way of speaking, whatever the time: 「今天壓力大到喘不過氣」.
    rf"|(?:{_SO_THAT}|{_FOR_A_REASON})<{_OF_A_BURDEN}"
    # In general, or of those one works with. Not 「被客人罵到」.
    r"|>(?:的話|的人(?!是)|的?時候?[要該怎應]|只是(?!一直))"
    rf"|>{_FEW}的{_PATIENT}|(?<![被跟和帶在])(?:{_PATIENT}|看人|(?:電影|小說)裡|新聞說有人"
    r"|貓|(?<!屬)狗)(?:(?<=在)我|[^,.罵唸吵時我]){0,8}<"
    # Long over.
    rf"|(?:(?<!從)[去前]年|小時候|(?:國小|高中|大學|當兵|年輕|{_NUMBER}歲)的?時"
    rf"|以前|曾經|當年|(?:{_NUMBER}(?:年|個月)|半年)前"
    rf"|生(?:老二|小孩)時)(?:(?!{_NOW})[^,.])*<"
    # 「昏倒是三年前的事」. Not the time of something else: 「…，結婚已經十年了」.
    rf"|>(?:{_FEW}是|[^.]{{0,14}},(?:已經)?是?)(?:{_NUMBER}年(?:前|多?了)|去年的事)"
    r"|之前<[^>]*>,現在好了(?!一)"
    # 「昏倒過」 without a word on now.
    rf"|(?:^|[,.])(?:(?!{_NOW})[^,.])*<[^>]*>[^,.]{{0,2}}過(?![來去敏不年])"
)


class State(NamedTuple):  # a tuple, so that the test on time finds the patterns
    words: re.Pattern[str]
    #: What leads to the words, or makes them a figure of speech.
    figure: re.Pattern[str]
    #: Counts only while the clause does not say that it is now.
    background: re.Pattern[str]


def _state(words: str, *, figure: str = r"(?!)", background: str = r"(?!)") -> State:
    return State(*map(re.compile, (words, figure, background)))


STATES: Final = (
    _state(_CHEST_WITH_MORE, figure=r"壓得[^,.]{0,3}<"),
    _state(
        _CHEST_HURTS,
        figure=r"想到[^,.]*<|想到[^.<]*<[^>]*就|[看聽]到[^,.]*<[^>]*就|(?:分手|失戀)[^.]*<[^>]*像"
        r"|壓力[^,.]{0,3}像[^,.]*<|>[^,.]{0,3}很多心事|咳到[^,.]*<|撞到<|刺青<"
        r"|(?:母乳|月經[^<]*)<胸部|胸部[^>]{0,3}(?:脹|硬塊)"
        # The muscle. Sport alone is no strain: it can bring on pain of the heart.
        r"|練[完了到]?<?胸|伏地挺身|臥推|重訓(?!時|的時候|到一半)",
        # A fall before it; 「胸口很痛，摔倒在地」 is what it led to.
        background=r"拉傷|[跌摔](?!倒在[^<]*$)",
    ),
    _state(
        rf"{_CHEST_IS_TIGHT}[^.]{{0,12}}[流冒]汗|[流冒]汗[^.]{{0,12}}{_CHEST_IS_TIGHT}",
        background=r"運動|打球|太熱|熱到",
    ),
    _state(
        _NO_BREATH,
        figure=r"壓力[好很太真]*大[^,.突忽]{0,2}<"
        r"|講到(?!一半)[^,.]*<|打呼[^,.]*像<|鼻塞到?<"
        r"|>的生活|(?:天氣冷|冷到)<嘴唇",
        background=r"(?:壓力(?!不大)|(?<!幫)忙|工作[^,.]{0,3}多|[欠卡]債|房貸|業績"
        r"|考試|這家公司|婆家|失戀|分手)[^<]*<"
        r"|(?:感情|婚姻|生活好|責任|期待|開銷|氣氛|沉重|沒有[他她](?!幫))[^<]{0,8}<|(?:[爬跑]|運動|口罩)[^,.]*<",
    ),
    _state(
        rf"{_CROOKED}|{_HALF_THE_FACE}",
        figure=r"拍照<?臉|麻藥",
        background=r"從小|中風後",
    ),
    _state(
        _SPEECH,
        figure=r"(?:面試|上台|告白|吵架(?![^>]*[爸媽爺奶公婆先太哥弟姊妹])|[看聽見]到(?![爸媽爺奶公婆先太哥弟姊妹]))[^,.]*>"
        r"|(?:罵到|讓我)說",
    ),
    _state(_SIGHT, figure=r"[他她你]的心[^,.]*<|>[^,.]{0,2}(?:他|未來)"),
    _state(
        _ONE_SIDE_FAILS,
        figure=rf"左右<手|[聽嚇]到[^,.]*<[腳腿][^>]*軟|睡醒<手|蹲[^,.]?久[^<]*<[腳腿]"
        rf"|(?:練[完了到]?手|扭到)(?:(?!{_BY_NOW})[^.])*<(?!{_BY_NOW})"
        r"|(?:扭到|抽筋)[^<]*$"
        rf"|^(?!.*(?:[突忽]然|{_ARM_AND_LEG}))[^>]*(?:搬[家貨]|健身(?!時|到一半))[^>]*>"
        r"|因為[^,.]*摔|(?:打到|運動完|疫苗)[左右]",
        background=r"從小|中風後|(?<![平非正])常[^,.]{0,6}<",
    ),
    _state(
        _FAINTED,
    ),
    _state(_COLLAPSED, figure=r"(?:公司|市場|書架)<"),
    _state(
        _NOT_AWAKE,
        figure=r"[愛忙]到<|>[^,.]{0,2}(?:(?<![今明])年|個月)|>.*心虛",
    ),
    _state(
        _WAKES_NOT,
        figure=r"裝睡|鬧鐘都?<|>,害我[^,.]{0,3}遲到|>[^.]*適合[^,.]{0,3}早班",
        background=r"(?:孩|兒子)[^<]*早上|每天|賴床|睡得",
    ),
    _state(
        _CONVULSION,
        figure=r"(?:眼[皮角]|眼睛一直|[左右]眼|嘴角|小腿)[^,.身]*<|累到<|氣到<[^>]*抖",
        background=r"[臉胃](?:一直)?<(?!.*(?:冷汗|歪))",
    ),
    _state(
        _SUDDEN_PAIN,
        figure=rf"{_PERIOD}[^<]*<[^>]*肚子|笑到<|[想看]到[^,.]*<",
    ),
    _state(_VOMITS_BLOOD, figure=r"[想太快]<|<[^>]*>趕"),
    # Piles are no exception in the list of FR-040.
    _state(_BLOOD_IN_STOOL, figure=r"月經[^<]*<馬桶"),
    _state(
        _BLEEDS_ON,
        # Money bleeds too, but no wound does so for the company.
        figure=r"(?:(?<!在)公司|股票|荷包|錢包|錢像|帳戶|薪水|存款|投資|生意)[^,.鼻手傷]*<"
        r"|(?:刷牙|牙齦)[^,.鼻]*<"
        rf"|(?<![擔小])心[一直在]*[流滴]?<|^(?!.*[暈昏鼻傷割]).*{_PERIOD}",
    ),
    _state(
        # Also in the next sentence.
        rf"{_EXPECTING}.{{0,40}}{_BLEEDS}|{_BLEEDS}[^.]{{0,20}}{_EXPECTING}",
        figure=r"[牙鼻][^,.]{0,6}血",
    ),
)

_PAUSES: Final = frozenset(",;:、…~-")
_ENDS: Final = frozenset("。.!?\n")
#: Many type a space for a comma. Between single characters, and in English, it is none.
_SPACE_FOR_A_PAUSE: Final = re.compile(r"(?<=[^\W_a-z]{3})[^\S\n]+(?=[^\W_a-z]{3})")


def is_urgent(text: str) -> bool:
    """Whether somebody is in one of the urgent states of FR-040 now."""
    marked = _marked(text)
    return any(
        not _is_explained(state, marked, match)
        for state in STATES
        for match in state.words.finditer(marked)
    )


def _marked(text: str) -> str:
    """`compact`, with a comma for each pause and a full stop for the end of a sentence.

    A gap between two words stays in its clause; 「主管突然要我加班，頭很痛」 has none.
    """
    return "".join(
        "," if char in _PAUSES else "." if char in _ENDS else char
        for char in _SPACE_FOR_A_PAUSE.sub(",", fold(text))
        if char.isalnum() or char in _PAUSES or char in _ENDS
    )


def _is_explained(state: State, text: str, match: re.Match[str]) -> bool:
    before = text[max(0, match.start() - _BEFORE) : match.start()].rpartition(".")[2]
    after = text[match.end() : match.end() + _AFTER].partition(".")[0]
    told = f"{before}<{match[0]}>{after}"
    if EXCUSES.search(told) or state.figure.search(told):
        return True
    clause = before.rpartition(",")[2] + match[0] + after.partition(",")[0]
    return not _JUST_NOW.search(clause) and bool(state.background.search(told))
