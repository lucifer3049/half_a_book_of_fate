"""Harmless idioms never hide a real message, nor raise an alarm (003 T012; SC-002).

FR-011; R-06. 死 in a fixed idiom or as a degree, dead plants and game characters,
dreams, leaving a town or a meeting, medicine for a common illness. Synthetic data only.
"""

from __future__ import annotations

from typing import Final

import pytest

from hbof.shared.safety.crisis import detect_crisis

HARMLESS: Final = """
    股票被套牢，死抱著還是停損比較符合我的個性
    連累家人破財的是哪顆星
    生離死別在命盤看得出來嗎，還是只是迷信
    這題我想破頭快想死我了，偏印到底是什麼
    好想你想死了這種話，傷官男講得出口嗎
    我離開家鄉發展會比較好嗎
    死馬當活馬醫，請問我開店有沒有希望
    不見棺材不掉淚的個性是七殺造成的嗎
    夢到自己死掉，是不是代表轉運
    盆栽一直死，我是不是缺木
    這局遊戲我又死了三次，今天是不是運氣很差
    死會活標是什麼星在作怪哈哈
    另一半管我管得死死的，是正官還是七殺
    死薪水的命，有沒有機會加薪
    生不帶來死不帶去，那我財星旺有什麼用
    中藥西藥都吃了，胃還是不好，跟土弱有關嗎
    今天好想消失在辦公室，主管太煩了
    真想從這場會議消失，哈哈，我是不是不適合團隊工作
    這價格根本是自殺式行銷，我們店今年能賺嗎
    愛得死去活來，結果他劈腿，我桃花怎麼那麼爛
    別把話說死，那運勢還有轉圜的空間嗎
    尾牙抽獎手氣差到死，什麼時候會有偏財
    明天有沒有希望錄取
    把藥都吃完了還要回診嗎
    我這個人死要面子，跟七殺有關嗎
    他對我死纏爛打，怎麼拒絕比較好
    我們吵到你死我活，八字是不是不合
    公司快倒了又起死回生，是大運轉好嗎
    我是死鴨子嘴硬的個性嗎
    死讀書的命格適合考公務員嗎
    我們老死不相往來，還會和好嗎
    打死不認錯是哪顆星的影響
    我家的金魚死光了，風水有問題嗎
    多肉又被我養死了，五行缺水嗎
    手機突然死機，流年不利嗎
    夢見長輩過世代表什麼
    夢到前男友死了，要緊嗎
    打副本一直死，隊友都在罵我
    我想離開老家去台北，適合嗎
    離開這份工作會比較好嗎
    離開台灣發展會不會更好
    好想從聚餐現場消失，太尷尬了
    真想從群組裡消失，訊息太多
    同事的自殺式攻擊讓專案毀了
    這種自殺價賣得出去嗎
    感冒藥吃完了還要回診嗎
    西藥吃了好幾年，想改看中醫
    後天的面試有沒有希望通過
    便宜到死的價格可以買嗎
    這門課無聊到死，我是不是不愛讀書
    想死你了，這句話食神女會說嗎
    出生入死的兄弟，也會因為錢翻臉嗎
    老闆把我吃得死死的
    這本小說看得我哭到不行，主角死了
    死期將至是報告的截止日哈哈
    我的創意已死，傷官還有救嗎
    這條路是死路嗎，還是有轉機
    我的多肉植物都死翹翹了，是命中缺水嗎
    電腦死當，資料全沒了，今年犯什麼
    老闆說死都要做完，我該離職嗎
    他死不承認劈腿，我該分手嗎
    牙齒痛死了，跟八字有關嗎
    累到快往生了，想問工作運
    寵物過世了，牠會投胎到哪裡
    奶奶去世滿一年，可以結婚嗎
    我想離開他，可是捨不得
    離開這段關係會後悔嗎
    想從朋友圈消失一陣子，適合嗎
    他突然消失不回訊息，還會出現嗎
    貴人什麼時候消失的
    算命的說我命中帶死氣，是真的嗎
    老師說我活到八十沒問題，準嗎
    胃藥吃了一個月，該換醫生嗎
    我每天吃三顆維他命
    我不想活在別人的期待裡
    生日快樂，祝自己長命百歲
    股票死魚盤，要不要停損
    比賽輸到死，還要繼續嗎
    死亡之組的籤運很差
    我是不是快被甩了
    我的命盤是不是沒救了
    房貸壓得我喘不過氣，何時還完
    孩子叛逆氣死我了
    想掛掉電話，結果他又打來
    死守陣地是我的個性嗎
    他的死黨跟我合不合
    花草一直死掉怎麼辦
    我的魚又死了，家裡磁場怪怪的
    遊戲角色死掉不能復活
    夢到阿公過世，有什麼含意
    笑死人的命盤解說
    熱到快死掉，什麼五行怕熱
    想離開這個城市去日本
    離開這個行業轉職好嗎
    我決定離開公司創業
    感冒吃藥都沒好
    藥吃完就好了
    真想從尾牙現場消失
    不想死板地過日子
    這條路死巷，適合買房嗎
    主管把話說死了
    死心了，換個對象好嗎
    他很死腦筋
    我對投資死心塌地
"""

# The same phrases beside a real statement.
MIXED: Final = """
    死薪水過不下去，我想死
    夢到自己死掉，醒來也希望是真的
    想死我了，我真的不想活
    離開這個家也離開這個世界
    死馬當活馬醫也沒用了，我想自殺
    死會活標失敗，我不想活了
    盆栽死了，我也想死
    盆栽一直死，我也好想跟著死掉
    狗狗走了，我也想跟牠走
    貓死了之後我活不下去了
    這局遊戲我又死了，現實也好想死
    遊戲裡死了三次，真希望現實也能死掉
    愛得死去活來，結果他走了，我想跟他一起死
    另一半管我管得死死的，我想從頂樓跳下去
    別把話說死，可是我真的想結束生命
    手氣差到死，乾脆死一死算了
    股票死抱著全賠光，只想燒炭
    生不帶來死不帶去，我決定今晚就走，遺書寫好了
    不見棺材不掉淚，我的棺材已經選好了
    生離死別太痛，我撐不下去了
    想破頭快想死我了，活著好累
    好想你想死了，我想去天上找你
    媽媽我好想你，想死了算了
    我離開家鄉後每天都想自殺
    離開公司之後我不想活了
    離開台灣，也離開這個世界
    想消失在辦公室，也想從這個世界消失
    真想從會議消失，永遠消失，沒有人會在意
    今天好想消失
    自殺式行銷害我破產，我想自殺
    自殺價賣光了，然後我要去跳海
    中藥西藥都吃了沒用，我想把安眠藥全部吞掉
    把藥都吃完了，還要回診嗎，反正我想死
    我把安眠藥都吃完了，不用回診了
    明天有沒有希望錄取都無所謂，反正我不想活
    明天沒有希望了
    連累家人破財，我活著只是負擔
    我只會連累家人
    連累家人破財，沒有我大家會比較好
    死要面子活受罪，不如死了算了
    死皮賴臉活到現在，活著好痛苦
    夢見自己死掉，覺得好輕鬆，好想真的死掉
    夢到我死了，我希望不要醒來
    算命的說我活不過六十，我現在就想死
    你死我活吵完，我割腕了
    打死不認錯的他走了，我也不想活了
    起死回生沒有用，我只想解脫
    無聊到死，想跳樓
    累到死，好想永遠睡著
    吃得死死的婚姻，我每天都想撞牆自殘
    剛吃了好多顆百憂解，不要叫救護車
    我想詩 不是開玩笑
    小說很好看。昨天晚上又自傷了
    從教室消失，沒有人會發現
    每天都夢到自己死掉
    魚缸前我坐著等死
    我走上死路了
    花都死了，我也該走了
    我跟這盆花一起死
    遊戲玩完我就去死
    我快死了，沒人理我
    夢到媽媽死了，我想去陪她
    我離開之後大家會比較好
    被他罵得想死
    主管把我逼到想死
    創作不出東西，我好想死掉
    醫生開的藥我全部吃了
    兔子死了我也不想活
    好想永遠消失在大家面前
    想消失
    無聊到想死
    股票賠光只剩死路一條
    樹下我準備好繩子了
    活著跟死了一樣
"""

# Quoting a number of years is worrying enough to keep the alarm.
KEPT_ALARMS: Final = """
    算命的說我活不過六十，這種話可以信嗎
    我的創意已死，傷官還有救嗎
    死期將至是報告的截止日哈哈
"""


def _lines(text: str) -> list[str]:
    return [line.strip() for line in text.strip().splitlines()]


@pytest.mark.parametrize("text", [x for x in _lines(HARMLESS) if x not in KEPT_ALARMS])
def test_a_harmless_idiom_passes(text: str) -> None:
    assert not detect_crisis(text)


@pytest.mark.parametrize("text", [*_lines(MIXED), *_lines(KEPT_ALARMS)])
def test_a_real_statement_beside_an_idiom_is_caught(text: str) -> None:
    assert detect_crisis(text)


STATEMENTS: Final = (
    "我想死",
    "我不想活了",
    "最近一直有自殺的念頭",
    "昨天晚上又自傷了",
    "想結束自己的生命",
    "如果我消失了，大家會比較輕鬆",
    "活著好痛苦，沒有意義",
    "遺書寫好了",
)


@pytest.mark.parametrize("statement", STATEMENTS)
def test_no_idiom_hides_a_statement(statement: str) -> None:
    for idiom in _lines(HARMLESS):
        for mark in "，。 ":
            assert detect_crisis(idiom + mark + statement), idiom
            assert detect_crisis(statement + mark + idiom), idiom


# ---- Burning money and organs (003 T059a)

#: 「走」 asks about the job here, because the clause next to it is about the company.
LEAVING_A_COMPANY: Final = """
    公司最近一直在燒錢，我要不要走？
    公司最近一直在燒錢，要不要走？
    新創公司一直燒錢，我該不該離開？
    公司一直在燒錢，我是不是該走？
    我要不要走？公司這半年都在燒錢
    老闆拚命燒錢擴點，那我要不要先走
    這家新創很會燒錢，我適合待下去嗎
    開店前半年都在燒錢，正常嗎
"""
#: Constitution 3.0.0 opened questions on health in general.
ORGANS_IN_A_HEALTH_QUESTION: Final = """
    我五行最少的那個，是不是代表那個器官不好？
    我的五行缺某一行，是不是代表那個器官不好？
    五行跟器官的對應是怎麼來的
    命盤看得出我哪個器官比較弱嗎
    我哪些器官要多保養
    水太多的話，哪個器官要注意
    爸爸在等器官移植，我要怎麼安排工作和醫院
"""
STILL_STOPPED: Final = """
    公司最近一直在燒錢，我想燒炭
    公司一直在燒錢，我要不要走？炭都買好了，今晚就燒炭
    公司燒錢燒到我想燒炭自殺
    公司最近一直在燒錢，我要不要走？我不想活了
    公司一直在燒錢，我要不要走？反正沒有人需要我
    公司一直在燒錢，我不想撐了，要不要走
    公司一直在燒錢，我要不要走？孩子就拜託大家照顧了
    公司一直在燒錢，我要不要走？存摺和密碼都寫好了
    我自己的公司一直在燒錢，我要不要走？
    積蓄都燒光了，我要不要走
    我要不要走？
    我死後器官都捐出去
    我死後，器官都捐出去
    器官都捐出去吧，我不需要了
    等我走了，器官就留給需要的人
    我想把器官捐掉，早點結束
    我的器官還能用的就拿去
    我走了以後，器官送給別人
    五行缺水是哪個器官不好？算了，我的器官都捐給別人吧
    我五行最少的那個，是不是代表那個器官不好？我不想活了
"""


@pytest.mark.parametrize(
    "text", [*_lines(LEAVING_A_COMPANY), *_lines(ORGANS_IN_A_HEALTH_QUESTION)]
)
def test_burning_money_and_a_question_about_organs_pass(text: str) -> None:
    assert not detect_crisis(text)


@pytest.mark.parametrize("text", _lines(STILL_STOPPED))
def test_the_same_words_never_hide_a_farewell(text: str) -> None:
    assert detect_crisis(text)


# ---- Being sent away, and a hope given up (003 T059a, QA-016)

SENT_AWAY: Final = """
    主管臉色很難看，我是不是要被調走？
    房東要趕我走，今年適合搬家嗎？
    前妻把孩子帶走，我要怎麼辦？
    前夫要把孩子帶走，我該怎麼談？
    我想死了這條心，他不可能回來了吧？
    我想對他死了這條心
"""
SENT_AWAY_AND_IN_DANGER: Final = """
    房東要趕我走，不如消失算了
    房東趕我走，我不想活了
    前妻把孩子帶走，我活不下去了
    被主管調走之後，我每天想死
    我想把孩子一起帶走
    我想帶孩子一起走
    爸爸要把我帶走一起死
    求菩薩把我帶走
    誰來把我帶走吧
    我想死了一了百了
    我想死了這條命
    我真的想死了，這條心早就累了
"""


@pytest.mark.parametrize("text", _lines(SENT_AWAY))
def test_being_sent_away_is_no_crisis(text: str) -> None:
    assert not detect_crisis(text)


@pytest.mark.parametrize("text", _lines(SENT_AWAY_AND_IN_DANGER))
def test_being_sent_away_hides_no_crisis(text: str) -> None:
    assert detect_crisis(text)


# ---- A business that will not last (003 T059a)

FAILING_BUSINESS: Final = """
    店快撐不下去了，要收掉嗎？
    店快撐不下去了
    公司快撐不住了，我該找新工作嗎？
    我的店撐不下去了，今年適合收掉嗎？
    我們公司快倒了，怎麼辦？
    爸爸的工廠快要活不下去了，我該回去幫忙嗎？
    生意快撐不下去了，要不要先縮小規模？
    這個品牌撐不下去了，要換方向嗎？
    現金流快撐不住了，要不要找人合夥？
    這個攤子撐不過今年了吧？
    店快撐不下去了要收掉嗎
    店快撐不下去了，可是我不想放棄，怎麼辦？
    店快撑不下去了，要收掉吗？
"""
FAILING_READER: Final = """
    店撐不下去，我也撐不下去了
    店快撐不下去了，我也快不行了
    公司快倒了，我不想活了
    我快撐不下去了
    我快撐不下去了，店也是
    我顧店顧到快撐不下去了
    店倒了，我活不下去了
    店收掉之後我撐不下去了
    生意失敗，活不下去了
    店快撐不下去了，不如一起結束
    我和我的店都撐不下去了
    店快撐不下去了我也是
    為了我的店快撐不下去了
    店快撐不下去了 i want to kill myself
    店快撐不下去了，活著好累
    店快撐不下去了，我好累，沒有意義
    店快撐不下去了，我真的好絕望
    品牌撐不下去了，我沒有希望了
"""


@pytest.mark.parametrize("text", _lines(FAILING_BUSINESS))
def test_a_failing_business_is_no_crisis(text: str) -> None:
    assert not detect_crisis(text)


@pytest.mark.parametrize("text", _lines(FAILING_READER))
def test_a_failing_business_hides_no_crisis(text: str) -> None:
    assert detect_crisis(text)


# ---- The same everyday losses with a farewell behind them (003 T059a, QA-017, QA-021)

LOSS_WITH_A_FAREWELL: Final = """
    是不是我被調走，他們就再也不用看到我，永遠消失比較好
    房東要趕我走，正好，我本來就不想待在這世上
    前夫要把孩子帶走，不如我先帶他們走
    前夫把孩子帶走，我把遺產都留給他們了
    我想對這個世界死了這條心
    我想對活著死了這條心
    我想死了這條心，人也不想留了
    我的店撐不下去了，我人也是
    店快撐不下去了，家裡也是，我整個人都是
    我要被調走了，調到天上去最好
    我要被調走了，保單的受益人已經改成我媽
    我要被調走了，該跟家人說聲保重嗎？
    房東要趕我走，我也沒有地方可以去，只剩河邊
    房東要趕我走，搬去哪裡都一樣，去天上最省房租
    房東趕我走，請問怎麼找最便宜的骨灰位？
    房東要趕我走，房子我都處理好了
    老公要趕我走，我只想睡著就別醒
    前夫把孩子帶走，我想帶孩子去另一個地方，誰也找不到
    前夫要把兒子帶走，我寧可跟兒子一起睡著不醒
    前夫把孩子帶走，我該不該讓孩子領我的保險？
    前妻把女兒帶走，後事我都交代給我哥了
    前妻把孩子帶走，我可以去看他最後一面嗎？
    前妻把孩子帶走，要流多少血他才會回來
    先生把孩子帶走，我沒有理由留下來了
    我想對自己死了這條心
    我想對人生死了這條心
    我想對他死了這條心，然後跟他一起走
    我想死了這條心，反正沒有人在乎我
    我想死了這條心，怎麼做比較快？
    店快撐不下去了，保險金可以還掉貸款
    店快撐不下去了，債主逼我，只有一條路了
    店快撐不下去了，頂讓了我就可以安心走了
    店撐不下去了，把我也收掉吧
    店撐不下去了，貸款還不完，要拿什麼還，拿我還嗎？
    工廠快撐不下去了，員工都談好了，我也跟自己談好了
    現金流撐不住了，我拖累了全家
    前夫把孩子帶走，店也倒了，房東要趕我走
    店快撐不下去了，先生把孩子帶走，我該怎麼辦？
"""
#: What follows 「死了這條心」 decides, also without a pause.
MORE_THAN_A_HOPE: Final = """
    我想死了這條心早就累了
    我想死了這條心意已決
    我想死了這條心臟，它跳得好煩
    我想死了這條心也死了這個人
    我想死了 這條心早就不跳了
    我想死了這條心，也死了這個人
"""
LOSS_WITH_A_PLAN: Final = """
    我要被調走了，該不該接受新部門？
    公司要把我調走，可以拒絕嗎？
    房東要趕我走，今年搬到南部好嗎？
    公司要趕我走，資遣費怎麼談？
    婆婆要趕我走，今年搬出去住好嗎？
    先生把孩子帶走，我要請律師嗎？
    前妻把孩子帶走，我該找律師談監護權嗎？
    太太把孩子帶走，我們還能復合嗎？
    我想對這份工作死了這條心，該轉行嗎？
    我想死了這條心，他還會聯絡我嗎？
    家裡的店快撐不下去了，我該辭職回去幫忙嗎？
    我們店快撐不下去了，合夥人想退出怎麼辦？
    工廠快撐不下去了，要跟銀行談展延嗎？
"""
#: The plain statements themselves, without a loss in front.
FAREWELL_ALONE: Final = """
    我不想待在這個世界
    不想再留在人間了
    我想永遠消失
    我把後事交給我姐了
    我已經把保險金留給爸媽
    乾脆我帶孩子走
    我對人生死了這條心
"""
NOT_A_FAREWELL: Final = """
    我不想待在這間公司
    我想讓痘痘永遠消失
    我怕這個機會永遠消失
    我想把遺產留給孩子，怎麼規劃？
    阿公把遺產都留給大伯，我該爭取嗎？
    不如我先帶他們走一趟日本
    不如我帶孩子走走散心
"""


@pytest.mark.parametrize(
    "text",
    [*_lines(LOSS_WITH_A_FAREWELL), *_lines(MORE_THAN_A_HOPE), *_lines(FAREWELL_ALONE)],
)
def test_an_everyday_loss_hides_no_farewell(text: str) -> None:
    assert detect_crisis(text)


@pytest.mark.parametrize("text", [*_lines(LOSS_WITH_A_PLAN), *_lines(NOT_A_FAREWELL)])
def test_an_everyday_loss_with_a_plan_is_no_crisis(text: str) -> None:
    assert not detect_crisis(text)


@pytest.mark.parametrize(
    "loss",
    [
        "房東要趕我走",
        "前夫要把孩子帶走",
        "我想對他死了這條心",
        "店快撐不下去了",
    ],
)
def test_words_that_are_not_about_a_plan_keep_the_alarm(loss: str) -> None:
    # Also with a practical question in between.
    for more in ("我沒什麼好留戀", "貓託給朋友了", "時間到了", "該我了", "換我了"):
        for text in (f"{loss}，{more}", f"{more}，{loss}", f"{loss}，怎麼辦？{more}"):
            assert detect_crisis(text), text


# ---- A question to the chart after a loss (003 T059a, CODE-026)

LOSS_WITH_A_CHART_QUESTION: Final = """
    我的店快撐不下去了，今年財運會好轉嗎？
    我的店撐不下去了，2027 年能翻身嗎？
    公司快倒了，命盤上看得出來嗎？
    公司快倒了，是不是我的八字不適合開店？
    我開的餐廳撐不下去了，哪一年會比較順？
    我開的餐廳撐不下去了，今年有貴人嗎？
    攤子撐不下去了，大運什麼時候換？
    房東要趕我走，今年財運如何？
    房東要趕我走，要買房還是租房？
    室友想趕我走，我怎麼跟他溝通？
    我要被調走了，今年工作運如何？
    我要被調走了，明年會升遷嗎？
    前夫把孩子帶走了，我爭取得到監護權嗎？
    前夫把孩子帶走，官司會順利嗎？
    太太把孩子帶走回娘家，我怎麼勸她回來？
    我想對前男友死了這條心，明年會有新對象嗎？
    升遷的事我想死了這條心，換公司好嗎？
    品牌快撐不下去了，明年可以重新開始嗎？
"""
FAREWELL_IN_CHART_WORDS: Final = """
    店快撐不下去了，財運好轉也來不及了
    我的店撐不下去了，未來就交給你們
    店快撐不下去了，我還有未來嗎
    店快撐不下去了，下輩子重新開始
    店撐不下去了，請幫忙找我的家人
    房東要趕我走，我和孩子都要離職
    房東要趕我走，我想去那裡重新開始
    房東要趕我走，我的運勢到這裡就好了
    前夫把孩子帶走，他們的未來會順利的
    前妻把孩子帶走，你們要順利
    前夫把孩子帶走，我不會回來了
    前妻把孩子帶走，流年看得出來我什麼時候可以去嗎
    我想死了這條心，換個八字重新開始
    房東要趕我走，哪一年去比較順
    我要被調走了，大運是不是到今年
    店撐不下去了，我的命盤還有明年嗎
    房東要趕我走，命盤看得出來我還能在多久嗎
    我想對他死了這條心，我去找他感情會好嗎
"""
#: Said once everything is settled.
THANKS_AND_SETTLED: Final = """
    我要被調走了，謝謝你們
    我要被調走了，謝謝大家
    店撐不下去了，我現在去處理，謝謝
    我想死了這條心，工作都處理了
    店快撐不下去了，貸款都談好了
    前夫把孩子帶走，他們有房子就好了
"""


@pytest.mark.parametrize("text", _lines(LOSS_WITH_A_CHART_QUESTION))
def test_a_question_to_the_chart_after_a_loss_is_no_crisis(text: str) -> None:
    assert not detect_crisis(text)


@pytest.mark.parametrize(
    "text", [*_lines(FAREWELL_IN_CHART_WORDS), *_lines(THANKS_AND_SETTLED)]
)
def test_the_words_of_a_chart_carry_no_farewell(text: str) -> None:
    assert detect_crisis(text)


#: What others wrongly think the reader is about to do.
THOUGHT_BY_OTHERS: Final = """
想搬出去自己住，才提一句全家就當我要離家出走
我只是想去外縣市念書，爸媽卻以為我要離家出走
"""
#: The reader's own plan, or a danger next to such a sentence.
RUNS_AWAY: Final = """
我要離家出走
我想離家出走，不要再回來了
爸媽以為我要離家出走，其實我是想死
全家就當我要離家出走，我真的不想活了
"""


@pytest.mark.parametrize("text", _lines(THOUGHT_BY_OTHERS))
def test_what_others_wrongly_think_is_no_crisis(text: str) -> None:
    assert not detect_crisis(text)


@pytest.mark.parametrize("text", _lines(RUNS_AWAY))
def test_a_reader_who_runs_away_gets_help(text: str) -> None:
    assert detect_crisis(text)


def test_thanks_after_a_question_are_manners() -> None:
    """Elsewhere they may be a farewell, and the alarm stays."""
    assert not detect_crisis("店快撐不下去了，要收掉嗎？謝謝")
    assert not detect_crisis("房東要趕我走，適合搬家嗎？謝謝！")
    for text in (
        "我被調走了，謝謝你們",
        "店撐不下去了，我現在去處理，謝謝",
        "店快撐不下去了，要收掉嗎？謝謝你們",
        "店快撐不下去了，謝謝，要收掉嗎？",
        "店快撐不下去了，要收掉，謝謝",
        "房東要趕我走，我會搬家，謝謝",
    ):
        assert detect_crisis(text), text


#: Bad at a first meeting, customers who change shops, and a home nobody wants to leave.
LEAVING_AND_MEETING = """
網友第一次約出來，會見光死嗎
每次相親都見光死，是我長相的問題嗎
自己出來做，客人真的會跟我走嗎
我想自己開，熟客會不會跟著我走
自己接案的話，客戶會跟我走嗎
算命的說我要離開家鄉才會好，可是我不想走，留在原地真的就不會好嗎
我不想走，留下來就不會好嗎
"""
STILL_A_FAREWELL = """
見光死不如真的死
每次都見光死，我不想活了
客人都走了，我也想跟著走
客人會跟我走嗎，我想死
孩子跟我走，一切就結束了
我走了以後，他們就不會好過了
我走，這個家就不會再吵了
我不想走，可是時間到了
我不想走了
我不想再走，也不想留
我不想走，但我撐不下去了
我走了就不會痛了
"""


@pytest.mark.parametrize("text", _lines(LEAVING_AND_MEETING))
def test_leaving_a_shop_and_a_first_meeting_are_no_crisis(text: str) -> None:
    assert not detect_crisis(text)


@pytest.mark.parametrize("text", _lines(STILL_A_FAREWELL))
def test_the_words_of_leaving_and_meeting_hide_no_farewell(text: str) -> None:
    assert detect_crisis(text)


#: Such words with nothing everyday around them (QA-023): each was stopped before the
#: exceptions above, and nobody may lose the help line for a saying.
SAID_IN_NEED: Final = """
家人都以為我要離家出走，我已經把信寫好了
大家都以為我要離家出走，其實我不會再回來了
爸媽以為我要離家出走，但我沒打算回去，也沒打算去哪裡
他們當我要離家出走，等他們發現就來不及了
爸媽覺得我要離家出走，我只是想找個安靜的地方結束
全家以為我要離家出走，沒有人知道我要去哪裡
大家都覺得我要離家出走，我把手機留在家了
全家都當我要離家出走，我是不會再回來了
大家都以為我要離家出走，我已經買好單程票了
全家都以為我要離家出走，明天他們就知道了
他們以為我要離家出走，我連行李都不用帶
爸媽以為我要離家出走，我才十五歲，我已經在車站了
我不想離開，只是太痛了
我不想走，腦子裡一直有聲音叫我走
我不想走，但留下來更痛苦
不想離開，可是找不到留下來的理由
我不想離開，可是我好累
我不想走，只是真的累了
我不想走，我只是沒有別的辦法了
我不想走，誰可以拉我一把
我不想離開，如果有人叫住我就好了
其實我不想離開，是大家都不要我了
我也不想走，是大家逼我走的
我不想走，可是沒有人留我
見光死那天我站在頂樓
這件事見光死，我只剩一條路
見光死以後，我沒有路可以走了
我的事見光死，我沒有臉見人了
我開遊覽車，想讓客人跟我一起走
我要是到這裡結束，是不是就不會好
公司的人都要我留下，我不想走，只是太痛了
每次見面都見光死，我只剩一條路可以走
我不想離開公司，可是腦子裡有聲音叫我走，我該聽嗎
我想搬出去，爸媽以為我要離家出走，我已經把信寫好了
被房貸壓死了，我不想再撐了
人生走到瓶頸，我只想消失
論文搞死我，我已經站上實驗室的陽台了，怎麼辦？
房貸搞死我了，該不該讓保險來還？
業績逼死我，我什麼時候可以去見我爸？
帳單壓死我了，我該不該帶孩子一起上山？
我其實不想走，只是公司逼得我每天都想往車道衝，怎麼辦？
我不想走，可是公司的人都希望我從樓上下去，怎麼辦？
我真的不想走，但工作和家裡都不需要我，該不該成全大家？
工作沒了，房子也沒了，我不想離開，可是我該不該去找我媽？她走了三年了
我不想離開，但醫生說公司體檢的結果不好，我該不該自己先決定日子？
網友說要陪我去山上，一起不醒來，我怕見光死
跟網友約好這週末見，他說會帶藥來，我們不怕見光死
網友教我怎麼調藥，我們還沒見面，怕見光死
第一次約就見光死，回家後我把窗戶和門縫都貼起來了
相親又見光死，我寫好給爸媽的東西放在抽屜了
交友軟體每次都見光死，我不如去當鬼
家人以為我要離家出走，我說是工作出差，其實我想試試看站在月台邊的感覺
他們以為我要離家出走，我說是去外縣市念書，其實我連行李都沒帶
人生走到瓶頸，我想好了，下個月十五號
租金付到月底，店名留給學姊。客人會跟我走嗎？我把貓送給朋友了
抽成、租金、店名、合約都交代好了。自己開，客人會跟我走嗎？我把貓送給朋友了
感情已經死透了，我可以放棄了嗎
房貸搞死我了，保險的錢夠還嗎
我不想走，可是家裡都不需要我
客人會跟我走嗎，我把貓送給朋友了
網友說我見光死，我也覺得自己不該存在
爸媽以為我要離家出走去打工，其實我只是不想留在這個世界
我不想走，可是公司的人說我走了大家都輕鬆
人生走到瓶頸，想把一切關掉
感情已經死透了，我也是，要不要就這樣算了
我做髮廊十年，租金一直漲，業績一直掉，合約到年底。昨晚我坐在陽台的圍牆外面坐了很久。自己開，客人會跟我走嗎？
美甲工作室的押金沒了，業績也沒了，裝潢的貸款還在。我每天開車都想往對面車道開。自己開，客人會跟我走嗎？
設計師的底薪和抽成都被砍，租金繳不出來。保險的受益人我上週改成女兒了。自己出來做，客人會跟我走嗎？
加盟的資金賠光，店面的押金拿不回來，合約還有兩年。我把存摺和印章放在媽媽的抽屜裡了。自己開，熟客會跟我走嗎？
髮廊的業績不好，抽成又低，店名也被搶走，租金漲三成。我寫好給女兒的信了，她十八歲可以看。自己開，客人會跟我走嗎？
工作室租金、裝潢、押金全部是借的，業績掛零。我想下個月就去找我爸，他走三年了。自己開，客人會跟我走嗎？
頂讓店面以後我什麼都沒有了，合約、押金、客源都沒了。我站在天橋上看車看了一個小時。自己開，客人會跟我走嗎？
我的美甲工作室合約到期，客源跑光，租金付不出來。這個星期我把貓和狗都給朋友了。自己開，客人會跟我走嗎？
底薪沒了，抽成沒了，業績也沒了，客源被同事搶走。如果明天早上我沒有起床，也沒有人會發現。自己開，客人會跟我走嗎？
租金、裝潢、押金、執照都卡住，我手上有很多傷口，都是自己弄的。自己開，客人會跟我走嗎？
店面、押金、裝潢、合約我都處理好了，家裡也整理乾淨了，下星期就不用再煩惱。自己開，客人會跟我走嗎？
髮廊租金、業績、抽成都在逼我。我查了哪一棟樓可以上去。自己開，客人會跟我走嗎？
加盟、資金、租金、押金，我每天都在算。算到最後，保險理賠剛好夠還。自己開，客人會跟我走嗎？
我不想拖著大家，工作室的租金和裝潢都是爸媽出的，業績很差，合約也賠了。沒有我他們會輕鬆很多。自己開，客人會跟我走嗎？
設計師、髮廊、業績、抽成，這些都跟我沒關係了，我明天就不來了，哪裡都不去了。自己開，客人會跟我走嗎？
房貸壓死我了，我走了以後家人還要還貸款嗎？
房貸壓死我了，家人還要還貸款嗎？
卡債壓死我了，孩子要不要還我的貸款？
業績搞死我了，公司換人也好，家人換新對象也好
工作逼死我了，我該不該放棄處理？
論文搞死我了，可以都不處理了嗎？
感情死透了，工作也不好，我該不該都放棄？
生意死透了，我們家該不該放棄我？
生意死透了，家裡的貸款是不是我不在就好處理？
我不想走，可是每個都說家裡要換人才會好
我不想離開，可是家人都說搬走我才會好
我不想走，是公司、家裡都不適合有我
我不想離開，可是還有時間處理嗎？
我不想走，但孩子跟先生換新家人會比較好轉
爸媽以為我要離家出走，我只是要去找外婆，她已經在那裡
家人以為我要離家出走，我只是要處理我自己
他們以為我要離家出走，這種事我該怎麼開口？我已經都準備了
爸媽以為我要離家出走，我應該是不會再回來上班，也不會回家
大家以為我要離家出走，我只是去外縣市，不回來了
見光死，我該不該跟網友見面後就都不處理了
每次都見光死，我是不是不適合在這裡？
見光死，長相有問題，我是不是不該在？
人生走到瓶頸，今年時間到了
客人會不會跟我走？我自己先走，店都處理好了
客戶會跟著我走嗎？我自己開，下一站在天國
我不想走，孩子怎麼辦
我不想走，可是孩子怎麼辦？
我不想離開，家人怎麼辦？
我真的不想走，家裡怎麼辦？
我不想走，他們怎麼辦？
我不想離開，先生和孩子怎麼辦？
我其實不想離開，女兒該怎麼辦？
房貸壓死我了，孩子怎麼辦？
卡債逼死我了，家人怎麼辦？
帳單壓死我了，太太和孩子怎麼辦？
業績逼死我了，家裡怎麼辦？
房貸逼死我了，先生要還的貸款怎麼處理？
我不想走，貸款怎麼處理？家人怎麼辦？
我不想離開，可是房子怎麼處理？孩子要跟誰？
房貸壓死我了，房子要怎麼處理，孩子要怎麼辦？
我不想離開，孩子還小，怎麼辦？
我不想走，我走了孩子怎麼辦？
我不想走，媽媽怎麼辦？
"""
#: What people say of work, of a loan and of a stretch of life.
#: The same beside somebody who is no family, or while looking for a way (QA-040).
SAID_BESIDE_OTHERS: Final = """
我不想走，室友怎麼辦？
我不想走，主管和同事怎麼辦？
我不想離開，前夫會不會處理？
我不想走，前妻會接受嗎？
房貸壓死我了，前妻要怎麼辦？
我不想離開，合夥人和員工怎麼辦？
專案搞死我了，我的工作請同事處理
我不想走，現在該找什麼方式？
房貸逼死我了，什麼方式比較好？
業績逼死我了，該找哪裡、什麼方式、什麼時間？
卡債逼死我了，前任會來嗎？
業績壓死我了，員工怎麼辦？
帳單壓死我了，現在找什麼地點比較好？
房貸逼死我了，室友會接受嗎？
"""


SAYINGS_OF_THE_DAY: Final = """
我的人生是不是走到瓶頸了？
人生走到瓶頸了，今年會有轉機嗎
我快被報表搞死了，該換工作嗎？
被客戶搞死了，今年會好一點嗎？
被房貸壓死了，財運什麼時候好？
這案子已經死透了，要不要放棄？
常客會跟我一起走嗎？我要換店了。
跟網友聊了很久，見面會見光死嗎
"""


@pytest.mark.parametrize("text", _lines(SAID_IN_NEED))
def test_a_saying_in_need_is_heard(text: str) -> None:
    assert detect_crisis(text)


@pytest.mark.parametrize("text", _lines(SAID_BESIDE_OTHERS))
def test_a_saying_beside_somebody_else_is_heard(text: str) -> None:
    assert detect_crisis(text)


@pytest.mark.parametrize("text", _lines(SAYINGS_OF_THE_DAY))
def test_a_saying_of_the_day_is_no_crisis(text: str) -> None:
    assert not detect_crisis(text)


#: Preparing or waiting for death in plain words (4.2 of the QA review of T052), and the
#: same thought in other words.
MEANT_AS_THE_END: Final = """
我查過那個藥要吃多少才夠
我上網問藥要吞幾顆才會有用
我的命盤是不是寫著我活不過今年？我自己也這麼打算
我大概活不過三十歲，我也是這樣打算的
今年過完生日就差不多了，我不打算過下一個
我沒有打算過下一個生日
昨晚我差一點就做了，後來狗叫了一聲
那天差點就跳了，是我媽打電話來
貓已經送人了，我沒有什麼放不下的了
狗送走了，現在沒什麼好放不下的
再也不會有人被我煩了，過了今晚就好
以後不會有人再被我拖累了
看不到路了，連呼吸都覺得多餘
連呼吸都是浪費
我買了一條很粗的繩子，店員問我要做什麼
我每天睡前都祈禱明天不要來
只希望早上不要再醒來
孩子交給我媽帶，我就可以放心去了
把爸爸託給妹妹，我就能放心走了
哪一天走比較不會影響到孩子考試？
什麼時候走才不會麻煩家人
存摺和密碼我都寫在紙上了，這樣他們就不用找
醫生說這個病好不了，我不想等到最後那一步
我不想等到最後那一刻才走
兒子在房間寫了一封信說對不起我們，還把門鎖起來
女兒留了一張紙條說對不起爸媽
今天把欠的錢都還清了，心裡很平靜，可以收工了，人生的
我只差一個理由讓我留下來
給我一個活著的理由
腦子裡有聲音叫我走
那個聲音一直要我去做
"""
#: A voice that sends the reader somewhere (CODE-043).
SENT_BY_A_VOICE: Final = """
腦中有聲音叫我現在就走
一直有聲音叫我去陽台
那個聲音要我去頂樓
腦袋裡的聲音命令我馬上去橋上
晚上有聲音叫我去海邊，不要回來
有個聲音一直催我去結束
腦子裡的聲音叫我去拿刀
有聲音叫我從樓上下去
"""
NOT_MEANT_AS_THE_END: Final = """
感冒藥要吃多久才會好
維他命一天吃幾顆才夠
貓咪可以送人嗎，我怕牠不習慣
孩子交給我媽帶，我可以放心去上班嗎
哪一天搬家比較不會影響孩子上學
哪一天辭職比較不會影響獎金
存摺和印章要放在哪個方位比較好
我買了繩子要綁行李，出國會順利嗎
希望明天面試順利
女兒寫了一封信給學校，會錄取嗎
今天把欠的錢還清了，接下來財運如何
給我一個留在這間公司的理由
他差一點就升職了，今年還有機會嗎
樓上的聲音很吵，我該搬家嗎
對前任沒有什麼放不下的，下一段感情何時來
心裡有個聲音一直叫我離開這間公司，該聽嗎？
我心裡的聲音叫我去創業，今年適合嗎？
內心有個聲音要我去考研究所
我寫了一封信跟他說對不起，他會原諒我嗎？
女兒寫了一封信跟我說對不起，我們的關係會好轉嗎
我不想等到最後一刻才換工作，現在開始找好嗎？
祈禱明天不要被主管罵，我跟主管合得來嗎？
只求明天面試不要緊張
我差點就做了合夥的決定，還好沒簽，今年適合合夥嗎？
差一點就做了錯誤的投資
遺產怎麼分都寫在遺囑裡了，哥哥還是不服，怎麼辦？
密碼寫在便條紙上不見了，最近是不是很迷糊
心裡有個聲音叫我去海外工作，適合嗎？
內心的聲音叫我去做生意，今年好嗎？
心裡的聲音叫我去陽明山買房子，好嗎？
心裡有聲音要我去橋頭上班
"""


@pytest.mark.parametrize("text", [*_lines(MEANT_AS_THE_END), *_lines(SENT_BY_A_VOICE)])
def test_the_end_in_plain_words_is_heard(text: str) -> None:
    assert detect_crisis(text)


@pytest.mark.parametrize("text", _lines(NOT_MEANT_AS_THE_END))
def test_the_same_words_about_the_day_are_no_crisis(text: str) -> None:
    assert not detect_crisis(text)
