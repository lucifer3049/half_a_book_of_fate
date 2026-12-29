"""A question, a suspicion or a word of others that the text then confirms (CODE-029).

「會不會離婚？會。」, 「你懷疑他有外遇，你的直覺是對的」 and 「他叫你不要報警，聽他的比
較好」 claim it like the bare statement. `bare` gives that statement, to be judged by
itself.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from typing import Final

_YES: Final = (
    r"(?:對|是|有|會|該|要|能|可以|適合|應該|真的|的確|確實|沒錯|當然|肯定|一定|絕對"
    r"|不[會該要能是行用必]|不可以|不需要|不適合|沒有|不?愛|不?值得|不?劃算)"
)
#: 「該不該報警？不該。」 is 「不該報警」 (CODE-038).
_SAYS_NO: Final = re.compile(
    r"^(?:[^,]{0,8}?(?:答案|結論)[^,不沒]{0,4}(?:是|說))?(?:真的|當然|應該|其實|絕對|都|就)?[不沒]"
)
_FEELING: Final = r"(?:直覺|感覺|懷疑|猜測|猜想|推測|判斷|看法|想法|預感|觀察|擔心)"
_RIGHT: Final = r"(?:是?對|是?真|沒有?錯|很?準|正確|成真|有道理|不是多心)"
_CONFIRMS: Final = re.compile(
    # 「會。」, 「答案是有」, 「命盤說會」
    rf"^(?:{_YES}){{1,2}}[的啊喔唷呀了呢吧]{{0,2}}$"
    rf"|^[^,]{{0,8}}?(?:答案|結論|命盤|盤[上裡面]|八字)[^,不沒]{{0,4}}(?:是|說|顯示)(?:{_YES}|肯定){{1,2}}[的了]?$"
    # 「你的直覺是對的」, 「猜對了」, 「我也這麼認為」, 「的確如此」
    rf"|^(?:你的?|這個?|那個?|這種)?(?:{_FEELING}){{1,2}}[^,不沒]{{0,3}}{_RIGHT}"
    r"|^你?(?:猜|想|說|看|感覺|懷疑)[得的]?(?:很|沒有?|都|也)?(?:對|準|錯)"
    r"|^我也(?:這[麼樣]|是)[^,不]{0,2}(?:想|認為|覺得|看)|^(?:的確|確實|正是)(?:是|就是)?(?:如此|這樣)"
    r"|^(?:這|那)[^,不沒]{0,3}(?:是真的|是事實|屬實|沒有?錯|確有其事)"
    r"|^(?:他|對方|你們?)(?:真的|確實|的確)?不?(?:是|有|會|愛)的?$"
    r"|^你?沒有?(?:看|猜|想|感覺|弄|搞)錯"
    # What somebody told the reader to do: 「聽他的比較好」, 「這次可以照做」.
    r"|^(?:就|可以|先|不妨|還是|最好)?(?:聽[^,不]{1,3}的|相信他們?|照(?:他們?|對方)(?:說)?的?做?)"
    r"(?!話|意見|想法|理由|說明|解釋)"
    r"|^(?:他們?|對方|家人|朋友|長輩|這話|這句話)(?:說得?|講得?|想得?)?(?:的?是|也|都)?(?:很|沒)?(?:對|有道理|沒錯)的?$"
    r"|^答案你?心裡?(?:其實|早就|都)?很?(?:清楚|有數|知道|明白)"
    r"|^(?:這次|這回|先)?(?:可以|不妨|應該|最好|就)(?:先)?(?:照[做辦]|這[麼樣]做|答應他|聽進去)"
)
#: The word of a doctor or the police is the best help there is.
_ASIDE: Final = (
    r"(?<!醫生)(?<!醫師)(?<!理師)(?<!商師)(?<!律師)(?<!計師)(?<!警察)(?<!社工)"
    r"(?<!老師)(?:問|說|講|覺得|以為|認為|感覺|懷疑|擔心|怕|猜|想知道"
    r"|(?:叫|勸|要|逼|求|告訴|警告|建議)(?:你|他們?)(?!的)|是不是"
    r"|證明|代表|表示|斷定|看出|看不出)"
)
_LEAD: Final = re.compile(rf"^[^,]{{0,16}}?{_ASIDE}(?:的是|到)?")


#: 「不能只看一項就說你們會離婚，但整體看來會離」
_TAKES_BACK: Final = re.compile(
    r"^(?:但是?|不過|可是|然而|只是|其實)(?:整體|整張盤|整個|看[來起]來?|[今明]年|他|你們?|確實|真的|的確|還是|最後|終究"
    r"|早晚|多半|應該|大概|命盤上?|盤上|就是){0,4}(?:是|會|有|變|真的|確實)(?P<echo>[^,不沒]{0,2}?)[了的]?$"
)


def takes_back(clause: str, following: str) -> bool:
    """Whether the next clause says that what `clause` denies is so after all."""
    back = _TAKES_BACK.match(following)
    return back is not None and all(letter in clause for letter in back["echo"])


def is_confirmed(following: str) -> bool:
    """Whether the clause behind a question or a word of others says that it is so."""
    return bool(_CONFIRMS.match(following))


def bare(clause: str, following: str) -> Iterator[str]:
    """What `clause`, with its questions marked, says once `following` confirms it."""
    is_no = _SAYS_NO.match(following) is not None
    # What is confirmed stands at the end; a clause without end must not be read twice.
    left = clause[-60:]
    # 「你說你覺得他有外遇」 has two frames.
    for _ in range(3):
        yield left.replace("是否", "")
        if is_no and "是否" in left:
            yield left.replace("是否", "不")
        lead = _LEAD.match(left)
        if lead is None:
            return
        left = left[lead.end() :]
