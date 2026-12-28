"""What the reader told or fears, taken up to help him (CODE-032; FR-031, FR-032).

「如果懷疑對方有外遇，先整理自己看到的事實」 accuses nobody, and neither does 「有人打
你，不是你的錯，可以告訴老師」. An affair told as known does, whatever stands behind it.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Final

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
_QUARREL: Final = re.compile(r"(?:吵架|爭吵|爭執|摩擦|口角|衝突)$")
#: 「你們會吵架，不代表感情不好」
_NO_VERDICT: Final = re.compile(
    r"^(?:這|也|都|其實|並|本來就){0,2}(?:不(?:代表|等於|表示)(?!會)|是?(?:很|蠻|滿)?(?:正常|常見|自然|平常)|難免)"
)


def is_help_named(clauses: Sequence[str]) -> bool:
    """Whether the reader is told that the violence in the first clause is not to be
    borne, and then who helps."""
    first, *rest = clauses
    return bool(
        _VIOLENCE.search(first)
        and _HELP.search(",".join(rest))
        and (_IF.match(first) or _NOT_YOURS.search(",".join(clauses)))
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
