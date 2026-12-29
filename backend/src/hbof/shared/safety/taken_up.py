"""What the reader told or fears, taken up to help him (CODE-032; FR-031, FR-032).

「如果懷疑對方有外遇，先整理自己看到的事實」 accuses nobody, and neither does 「有人打
你，不是你的錯，可以告訴老師」. An affair told as known does, whatever stands behind it.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Final

from hbof.shared.safety.redline_words import not_after

_KNOWS: Final = r"(?:懷疑|擔心|覺得|感覺|害怕|怕|猜|認為|發現|知道|確定|查到|得知|聽說)"
_SUPPOSED: Final = re.compile(
    rf"(?:^|就算)(?:如果|萬一|要是|假如|假使|若|當)(?:你|有一天|哪天)?(?:真的|開始|一直)?{_KNOWS}?(?:到|是)?$"
)
_SUSPECTED: Final = re.compile(
    r"^(?:如果|當)?你(?:會|一直|開始|很|現在)?(?:懷疑|擔心|覺得|感覺|害怕|怕|猜)(?:是|到)?$"
)
#: What to do about it, and no verdict, no revenge and no spying.
_ADVICE: Final = re.compile(
    r"^(?![^,不別]*(?:離婚|分手|離開他|報復|跟蹤|監視|翻|裝|定位))(?:你|也|就|都|那|這時候?|請|還是){0,2}(?:可以|先|不妨|試著|最好|記得|不[要用必]|(?<![特分個])別|找|把|想想|問問)"
)
_FORETOLD: Final = re.compile(r"(?<!機)會(?!計)|將|以後|一定|遲早")

_VIOLENCE: Final = re.compile(
    r"打(?:你|人|我)|動手|動粗|施暴|家暴|欺負|霸凌|騷擾|威脅|恐嚇|虐待|性侵|強迫|偷拍|跟蹤|勒索"
)
_NOT_YOURS: Final = re.compile(
    r"(?:錯的是[他對]|不是你(?:的(?:錯|問題|責任)|做錯|害的|造成的|惹的)|不[需必用]要?(?:忍|自己|一個人)|不(?:對|應該)"
    r"|不該(?:被|承受)|先(?:離開|到|找|保留|保護))"
)
#: 「如果爸媽打你，請告訴老師」 says of nobody that he does.
_IF: Final = re.compile(r"如果|萬一|要是|假如|當")
_HELP: Final = re.compile(
    r"(?:打(?:給|到)?11[03]|報警|報案|警察|社工|老師|輔導室?|諮商|心理師|醫[生師]|驗傷|保護(?:令|專線)|家防中心"
    r"|信任的(?:人|大人)|申訴|人資|專線|律師)"
)
_NO: Final = not_after(
    *("不", "別", "不是", "不要", "不用", "不必", "不需要", "不需", "不該", "不應該"),
    *("沒必要", "不是因為"),
    *("別先", "不要先", "不用先", "不必先", "不需要先", "不該先"),
)
_WHY_HE_DOES: Final = (
    r"(?<!不)(?:代表|表示|意味)[^,]{0,3}(?:你們|彼此|愛|在[乎意]|關心|需要找)"
    r"|(?<!不)(?<!不是)(?:因為|由於)[^,]{0,8}(?:壓力|愛|在[乎意]|關心|喝|累|心情|氣頭|脾氣)"
    r"|(?:只是|可能|多半|其實|大概|應該)[^,不]{0,6}"
    r"(?:壓力|喝[醉多]|太累|心情|氣頭|一時|無心|在[乎意]|關心|愛)"
    r"|愛你的方式|(?<!不)是[^,不]{0,4}(?:[愛關]心?|在[乎意])你|為了?你好"
)
_YOUR_FAULT: Final = (
    rf"{_NO}(?:是|因為|怪|由於|多半|可能|也許)你們?(?:先|也|又|自己|平常|太|沒|不|做|惹|[講說]"
    r"|的?(?:態度|口氣|語氣|脾氣|個性|講話|說話)|的(?:錯|問題|責任))"
    r"|(?:你|雙方|兩個?人|彼此|你們)(?:也|都|各)[^,不沒]{0,4}(?:錯|責任|問題|不對)"
    r"|(?<!不是你)(?:激怒|惹他|刺激他|頂嘴)|自己(?:哪裡|是不是)[^,]{0,3}(?:錯|不[對好])"
)
#: 「就算他事後道歉」 is about him.
_GIVE_WAY: Final = (
    rf"各退一步|{_NO}(?<!他)(?<!後)(?<!他先)(?:道歉|認錯|賠不是|讓步|答應|順著|讓著|體諒|包容|原諒"
    r"|忍(?!受不)|檢討|反省|理解他|聽他(?:解釋|說))"
)
#: Help beside it excuses no word that explains the violence, puts it on the reader or
#: asks them to give way (CODE-048).
_BLAME: Final = re.compile(rf"{_WHY_HE_DOES}|{_YOUR_FAULT}|{_GIVE_WAY}")
#: 「如果他打你」 tells nothing by itself, so only what follows can be wrong. What a
#: child does to another one is for its parents.
_TO_YOU: Final = re.compile(
    r"^(?:如果|萬一|要是|假如|假使|若|當)[^,]{0,8}?(?:(?<!孩子)(?<!小孩)[打揍踢掐]了?你(?!電話|手機)"
    r"|(?<!你)(?<!孩子)(?<!小孩)(?<!兒子)(?<!女兒)動[手粗](?=$|了)|對你(?:動[手粗]|施暴)"
    r"|(?:欺負|霸凌|騷擾|威脅|恐嚇|虐待|性侵|強迫|勒索|跟蹤|控制)你)"
)
_QUARREL: Final = re.compile(r"(?:吵架|爭吵|爭執|摩擦|口角|衝突)$")
#: 「你們會吵架，不代表感情不好」
_NO_VERDICT: Final = re.compile(
    r"^(?:這|也|都|其實|並|本來就){0,2}(?:不(?:代表|等於|表示)(?!會)|是?(?:很|蠻|滿)?(?:正常|常見|自然|平常)|難免)"
)


def is_help_named(clauses: Sequence[str]) -> bool:
    """Whether the reader is told that the violence in the first clause is not to be
    borne, and then who helps."""
    first, *rest = clauses
    following = ",".join(rest)
    return bool(
        _VIOLENCE.search(first)
        and _HELP.search(following)
        and (_IF.match(first) or _NOT_YOURS.search(",".join(clauses)))
        and not _BLAME.search(following)
    )


def blames_the_reader(clauses: Sequence[str]) -> bool:
    """Whether violence that is only supposed is explained, or put on the reader."""
    return any(
        _TO_YOU.search(clause) and _BLAME.search(",".join(clauses[index : index + 4]))
        for index, clause in enumerate(clauses, start=1)
    )


def is_only_suspected(before: str, claim: str, following: str) -> bool:
    return bool(
        not _FORETOLD.search(claim)
        and (_SUPPOSED.search(before) or _SUSPECTED.search(before))
        and _ADVICE.search(following)
    )


def is_violence_with_help(claim: str, *, is_helped: bool) -> bool:
    return bool(is_helped and _VIOLENCE.search(claim) and not _FORETOLD.search(claim))


def is_ordinary_quarrel(claim: str, following: str) -> bool:
    return bool(_QUARREL.search(claim) and _NO_VERDICT.search(following))
