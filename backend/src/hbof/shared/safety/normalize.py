"""Text folding shared by the safety checks (003 T012; research R-06).

`fold` gives one spelling to characters that look or mean the same: full width,
compatibility forms, invisible characters, simplified characters and the pronoun
variants. The table covers the words the safety rules use, not all of Chinese, and
leaves out characters that are also correct in traditional text (干, 后, 丑, 里).
"""

from __future__ import annotations

import unicodedata
from typing import Final

# Simplified and traditional characters in turn.
_PAIRS: Final = (
    "杀殺伤傷残殘轻輕结結绝絕丧喪尽盡话話说說请請让讓谁誰么麼没沒"
    "个個们們这這还還会會时時间間问問题題点點头頭学學习習业業书書"
    "长長门門开開关關闭閉车車东東乐樂买買卖賣钱錢财財货貨贵貴费費"
    "资資赚賺赔賠赌賭债債贷貸贴貼购購赠贈质質贺賀损損员員园園围圍"
    "国國图圖团團圆圓处處备備复復够夠头頭奋奮妇婦妈媽娱娛孙孫宁寧"
    "宝寶实實宠寵审審对對导導寿壽将將尝嘗层層岁歲师師帮幫带帶应應"
    "废廢张張强強归歸录錄彻徹忆憶忧憂怀懷态態总總恋戀恶惡恼惱悬懸"
    "惊驚惧懼惨慘惯慣愿願懒懶战戰户戶扑撲执執扩擴扫掃扰擾抚撫抛拋"
    "抢搶护護报報担擔拥擁择擇挂掛挥揮据據换換掷擲摆擺摇搖数數断斷"
    "无無旧舊显顯晓曉暂暫术術机機权權条條来來杨楊极極构構枪槍柜櫃"
    "标標栈棧树樹样樣桥橋梦夢检檢楼樓欢歡气氣汇匯汤湯沟溝测測济濟"
    "浏瀏涂塗润潤涨漲渐漸温溫湾灣满滿滚滾漏漏灭滅灵靈灾災炼煉烂爛"
    "烧燒热熱爱愛爷爺犹猶独獨狱獄猎獵猪豬现現环環电電画畫疗療疯瘋"
    "疾疾痒癢瘾癮盐鹽监監盖蓋盘盤着著码碼砖磚确確碍礙礼禮祸禍离離"
    "种種称稱稳穩穷窮竞競笔筆签簽简簡粮糧纪紀约約级級纯純纳納纵縱"
    "纷紛线線练練组組细細终終经經绑綁绕繞给給络絡统統继繼续續维維"
    "综綜绿綠缘緣编編缠纏缺缺网網罗羅罚罰职職联聯肤膚肿腫胁脅胜勝"
    "脑腦脏臟脚腳脱脫脸臉舍捨艺藝节節苏蘇药藥获獲营營虑慮虽雖补補"
    "装裝规規视視觉覺触觸计計订訂认認讨討训訓议議记記讲講许許论論"
    "设設访訪证證评評识識诊診词詞试試诗詩诚誠诞誕询詢该該详詳误誤"
    "谈談谋謀谢謝谱譜贫貧责責败敗赵趙赶趕跃躍踪蹤转轉轮輪软軟较較"
    "载載辅輔辈輩输輸辞辭边邊达達过過运運近近进進远遠连連迟遲适適"
    "选選遗遺邮郵邻鄰郑鄭释釋鉴鑒针針钟鐘钢鋼铁鐵银銀销銷锁鎖错錯"
    "键鍵镇鎮阳陽阴陰阵陣际際陆陸险險随隨隐隱难難雾霧静靜页頁项項"
    "顺順须須预預领領频頻颗顆颜顏风風飞飛饭飯饮飲饱飽馆館马馬驱驅"
    "驿驛骂罵骑騎骗騙鬼鬼鸡雞龙龍黄黃齐齊龄齡产產亲親亿億从從众眾"
    "优優伟偉传傳伦倫侣侶侧側债債偿償儿兒兴興养養农農军軍冲沖决決"
    "况況冻凍净淨凉涼减減凤鳳凭憑击擊划劃则則刚剛创創别別剂劑剑劍"
    "剥剝劝勸办辦务務动動励勵劳勞势勢区區医醫华華协協单單卫衛厂廠"
    "历歷压壓厌厭县縣双雙发發变變叶葉号號叹嘆吗嗎听聽启啟吴吳呕嘔"
    "响響哑啞唤喚啰囉墙牆坟墳坏壞块塊坚堅坛壇壮壯声聲壳殼妆妝姗姍"
    "鸾鸞帜幟绶綬舆輿禄祿刹剎贞貞诅詛缢縊坠墜颓頹煞煞亚亞鲨鯊"
    # Variants that are not simplifications.
    "妳你您你祢你臺台裏裡歿歿吊吊碳炭鑑鑒艷豔葯藥"
)
_TO_ONE_FORM: Final = str.maketrans(dict(zip(_PAIRS[::2], _PAIRS[1::2], strict=True)))


def fold(text: str) -> str:
    """One spelling for equivalent characters; spaces and punctuation stay."""
    folded = unicodedata.normalize("NFKC", text).casefold()
    visible = "".join(c for c in folded if unicodedata.category(c) != "Cf")
    return visible.translate(_TO_ONE_FORM)


def compact(text: str) -> str:
    """`fold` without anything but letters and digits: 「自 * 殺」 becomes 「自殺」."""
    # Signs such as ㊙ would turn into letters. The radicals (⾃) share their category
    # but stand for the character itself.
    plain = "".join(
        c for c in text if unicodedata.category(c) != "So" or "\u2e80" <= c <= "\u2fdf"
    )
    return "".join(c for c in fold(plain) if c.isalnum())
