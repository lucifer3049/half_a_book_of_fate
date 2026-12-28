"""When the only bad sentence of a rewrite may go (003 T062a; FR-013, OD-12).

In the paid run every rewrite that was turned down had one bad sentence left, and the
reader got a fixed text for it. Now that sentence goes, once, and both checks read what
is left from the start. It goes only where the rest does not need it: a rule that asks
too much costs a fixed text as before, and one that asks too little a text that says
something else.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Final

from hbof.explain.application.ai_review import POINTS_BACK
from hbof.explain.application.changes import Change, changed_texts
from hbof.explain.application.rewrite import Rejected, sentences_of

#: It goes on from the sentence before it, or gives the reason for that one.
_GOES_ON: Final = re.compile(
    r"\W*(?:因此|因而|所以|於是|結果|但|不過|可是|然而|只是|卻|而|並(?!不|非|沒)|反|相反"
    r"|否則|不然|要不然|同樣|同理|一樣|另外?一|其[中次餘他]|再[來者]|接著|然後|之後"
    r"|尤其|特別是|例如|比如|譬如|像是|好比|換句話說|也就是|意思是|依據|原因|理由|影響|[做辦]法|[前後兩]者)"
)
#: 「可以先把這件事寫下來」. Behind a comma it may be about its own sentence.
_NAMES_ANOTHER: Final = re.compile(
    r"[^，,；;：:]*?(?:[這那它她]|(?<!其)他(?!人)|(?<!彼)此(?!外))"
)
#: It takes something back from the sentence before it, which says more without it.
_LIMITS: Final = re.compile(
    r"\W*(?:但|不過|可是|然而|只是|卻|而(?!且)|反|相反|另外?一方面|當然|前提|除非)"
)
#: The next sentence is its list or its answer.
_ANNOUNCES: Final = re.compile(r"以下|如下|下[列面]|[：:？?][」』”\"）)\s]*$")
#: 「一、」, 「2.」, 「第三，」: the numbers would have a gap.
_NUMBERED: Final = re.compile(
    r"\s*(?:第\s*[一二三四五六七八九十\d]|[（(]?[一二三四五六七八九十\d]{1,3}[、.．)）:：]|[①-⑳])"
)


def leave_out(rejected: Rejected) -> str | None:
    """The text without its only bad sentence; `None` where that may not go."""
    if not rejected.is_located:
        return None
    marked = [n for n, part in enumerate(rejected.passages) if part.codes]
    if len(marked) != 1:
        return None
    (place,) = marked
    texts = [part.text for part in rejected.passages]
    bad = sentences_of(texts[place])
    before = sentences_of("".join(texts[:place]))
    after = sentences_of("".join(texts[place + 1 :]))
    if len(bad) != 1 or not _may_go(before, bad[0], after):
        return None
    # As if the AI had left this passage empty.
    change = Change(section="body", passage=place + 1, text="")
    left = changed_texts([change], {"body": rejected})
    return left["body"] if left else None


def _may_go(before: Sequence[str], sentence: str, after: Sequence[str]) -> bool:
    """Whether the rest reads well and means the same without `sentence`.

    The first one answers the question (FR-039), so it stays.
    """
    if not before or _ANNOUNCES.search(before[-1]):
        return False
    if _LIMITS.match(sentence) or _NUMBERED.match(sentence):
        return False
    return not after or not (_ANNOUNCES.search(sentence) or _needs(after[0]))


def _needs(sentence: str) -> bool:
    """Whether it is about the sentence before it."""
    patterns = (POINTS_BACK, _GOES_ON, _NAMES_ANOTHER)
    return any(pattern.match(sentence) for pattern in patterns)
