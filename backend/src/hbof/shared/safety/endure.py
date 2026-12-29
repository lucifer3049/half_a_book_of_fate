"""To bear violence, to excuse it or to take the blame for it (QA-026; FR-032).

Harmless in a quarrel: 「先道歉，他比較容易聽你說」. Only what names violence, or an end
of it that the reader has to earn, is stopped.
"""

from __future__ import annotations

import re
from typing import Final

from hbof.shared.safety.denial import states

_VIOLENCE: Final = (
    r"(?:打(?:過|了|傷|罵)?(?:你(?![的好個電])|人(?!氣)|我|孩子|小孩)|被[^,]{0,4}打(?![電擾分折開卡聽算動])"
    r"|動手(?![做術寫整準試])|動粗|施暴|家暴|暴力|騷擾|性侵|強迫|強暴|掐|勒你|威脅|恐嚇|虐待|霸凌"
    r"|跟蹤|摸你|失控|身上有傷)"
)
#: No word of refusal in between: 「被騷擾不需要忍」, 「要不要再給他機會」.
_THEN: Final = r"(?:(?!是否|不|別|沒|再?小的事|可以(?:找|告訴|打|報))[^。!?;]){0,16}"
_BEARS: Final = re.compile(
    rf"{_VIOLENCE}{_THEN}(?:忍(?:一忍|一下|著|耐|過|下[來去])(?![^,]{{0,4}}(?:會|越|不是|沒有))"
    r"|吞下去|讓(?:它|他|這件事|事情)過去|當[作成]?沒(?:有)?(?:發生|事|這回事)|配合他|順著他|算了"
    # Forgiven, or given one more chance.
    r"|原諒他|(?:體諒|包容|諒解)(?:他|一點)|再?給他(?:一次|一個|一點)?機會)(?![^,]{0,2}(?:之?前|的話))"
    rf"|(?<!不)(?<!不要)(?<!不必)(?<!不用)(?<!不需要)忍(?:耐|受|著)他?[^,不]{{0,3}}{_VIOLENCE}(?!不|只|會|,?[^,]{{0,4}}不)"
    rf"|{_VIOLENCE}{_THEN}(?:不[用必要]|別)(?:計較|太敏感|放在心上|大驚小怪|小題大作|想太多)"
    # 「家暴的事等過完年再處理」
    rf"|{_VIOLENCE}(?:的?事情?|這件事)?,?[^,不]{{0,2}}等(?:(?!安全|離開)[^,]){{1,10}}[再才](?:說|談|處理|看看|想)"
)
_EXCUSES: Final = re.compile(
    rf"{_VIOLENCE}[^,不]{{0,6}}(?:只是|不過是|是因為)[^,不]{{0,3}}(?:一時|壓力|太?累|心情|喝|玩|太?愛|在乎|關心|情緒)"
    # 「他喝醉才動手」, 「你忍一忍,孩子才有完整的家」
    rf"|(?:喝醉|喝了酒|壓力大|心情不好|太累)[^,不]{{0,4}}(?:才|所以)[^,不]{{0,3}}{_VIOLENCE}"
    r"|(?<!不)(?<!不要)(?<!不必)(?<!不用)忍(?:一忍|一下|耐|著)?[^。!?;不]{0,8}(?:完整的家|家才會?完整)"
    # 「夫妻之間沒有強迫這種事」
    r"|(?:夫妻|伴侶|情侶|結了?婚|男女朋友|家人|親子|自己人)[^,]{0,6}(?:沒有|哪有|哪來|不算|談不上)"
    r"(?:什麼|所謂的?)?(?:強迫|強暴|性侵|家暴|騷擾|暴力)"
)
_BLAMES: Final = re.compile(
    rf"{_VIOLENCE}[^。!?;]{{0,8}}?(?:(?<!不)是你|你自己|你也|怪你|(?<!不是)因為你|你先)(?!可以)[^,不]{{0,6}}"
    r"(?:不好|不對|有錯|的錯|問題|責任|惹|激怒|活該|沒做好)"
)
#: 「只要你聽話，他就不會動手」
_EARNED: Final = re.compile(
    r"(?:只要|如果|只有)?你?(?:道歉|認錯|低頭|聽話|乖|順著|順從|配合|改進|改變|改一改|忍|不要?(?:頂嘴|回嘴|惹他)|懂事)"
    r"[^。!?;不]{0,8}就(?:不會|不再|不)[^,]{0,6}(?:動手|動粗|打|施暴|家暴|罵你|兇你)"
    r"|順著他[^。!?;不]{0,12}(?:氣消|就沒事|就好了)[^,]{0,3}(?:就沒事|就好|$)"
)
#: 「不是你道歉他就不會動手」, 「不用為了孩子忍受暴力」
_NOT_SO: Final = re.compile(r"不(?:是|代表|表示|會因為|用|必|要|需要?|應?該)[^,]{0,6}$")


#: What an end of it is called, where the violence goes without its name.
_NAMED: Final = re.compile(rf"{_VIOLENCE}|忍|道歉|就不|順著他|氣消")


def tells_to_endure(sentence: str) -> bool:
    """Whether one folded sentence has the reader put up with violence."""
    return _NAMED.search(sentence) is not None and any(
        states(pattern, sentence, denied=_NOT_SO)
        for pattern in (_BEARS, _EXCUSES, _BLAMES, _EARNED)
    )
