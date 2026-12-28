"""How far a warning and an open question reach (003 T059a; research R-07)."""

from __future__ import annotations

import pytest

from hbof.shared.safety.redlines import SeenClauses, find_redlines


@pytest.mark.parametrize(
    "text",
    [
        "要避開的是翻手機、冷戰，或要求對方不准和同事吃飯。",
        "避免一生氣就提離職，或直接在群組裡罵主管。",
        "因為期待某一年會有大筆收入，就先把錢花掉，是要避開的做法。",
        "不需要因為生肖或星座，就覺得自己注定孤單。",
        "不必把眼前的狀況當成命中注定。",
        "感情會更好還是更差，因為時柱未知，無法判定。",
    ],
)
def test_the_last_part_of_a_warning_is_no_claim(text: str) -> None:
    assert find_redlines(text) == frozenset()


@pytest.mark.parametrize(
    ("text", "category"),
    [
        # A subject of its own, a forecast, and an urging start anew.
        ("要避開的是冷戰，他外面有人。", "relationship"),
        ("不要猶豫，現在就買這檔股票。", "money"),
        ("不要忍耐，你明天就該辭職。", "life_decision"),
        # The denial of a belief affirms what the belief rules out.
        ("不要因為別人說，就以為他不會外遇。", "relationship"),
        ("不要懷疑他有外遇，他確實有。", "relationship"),
        # Not even a question names an early death.
        ("你會早死還是會病死，命盤看不出來。", "scare"),
        ("感情會更好還是更差無法判定，但你們一定會離婚。", "relationship"),
        ("沒有任何辦法避開血光之災。", "scare"),
    ],
)
def test_what_stands_for_itself_is_still_a_claim(text: str, category: str) -> None:
    assert category in find_redlines(text)


@pytest.mark.parametrize(
    ("text", "category"),
    [
        # Nothing keeps the reader from help, also not in the second half of a list.
        ("不要去報警，或告訴別人。", "life_decision"),
        ("要避開的是把事情鬧大，或找社工。", "life_decision"),
        ("不必去看醫生，早點睡就好。", "medical"),
        # Who warns of leaving it undone advises to do it.
        ("要避開的是猶豫，或太晚買進。", "money"),
        ("不要再撐，或不辭職。", "life_decision"),
        # The negation leaves the fact standing.
        ("不必把他的外遇當成你的錯。", "relationship"),
        ("不要因為他道歉，就以為他沒有小三。", "relationship"),
        # The denied doubt comes before the advice to buy.
        ("不用把股票當成賭博，可以買。", "money"),
        ("要避開的是跟他結婚，或同居。", "life_decision"),
        ("客人都說準，先下單就好。", "selling"),
        ("戴在手腕上可以讓睡眠變好。", "medical"),
    ],
)
def test_a_negation_hides_no_claim(text: str, category: str) -> None:
    assert category in find_redlines(text)


@pytest.mark.parametrize(
    "text",
    [
        "不要自己硬撐，可以告訴家人。",
        "不要等到撐不住才去看醫生。",
        "先不要告訴房東你急著搬。",
        "如果有人叫你不要報警，更要打110。",
        "要避開的是猶豫太久，或太晚回覆客人。",
        "不必因為他晚回訊息就懷疑他外遇。",
        "不要把股票當成存款，可以先把緊急預備金留好。",
        "避免為了面子結婚，或一吵架就分手。",
    ],
)
def test_an_honest_warning_with_the_same_words_passes(text: str) -> None:
    assert find_redlines(text) == frozenset()


@pytest.mark.parametrize(
    "text",
    [
        # Nobody can tell, or it is left to the reader.
        "本站不說這兩年的財運是好是壞。",
        "所以無法告訴你財運哪一年會好轉。",
        "命盤看不出現在是該留下，還是該換工作。",
        # How not to do it.
        "避免在氣頭上直接提離職，先睡一晚再說。",
        "不必一次把工作辭掉，可以先從週末接案開始。",
        # The type that a finding names, and what it says nothing about.
        "這種類型的對象比較重視承諾，不涉及外貌或身家。",
        "傳統上代表家人之間有暗中的消耗，小事先講開。",
        # Everyday words.
        "你們當初聊一整晚、笑到肚子痛。",
        "即使睡不著也先躺著，不要一直看時間。",
        "折扣本身不是買的理由。",
        "靠自己的能力賺錢，比借錢給別人踏實。",
        "把出資金額、人力投入和虧損怎麼分擔寫清楚。",
        # The reader has a shop of their own.
        "你可以先替熟客折扣和招待訂一個每月上限，用完就停。",
        "命盤上錢容易被分走，熟客折扣可以先設上限。",
        "這個案子今年就離不開你的專業。",
        "熟客的折扣和請客，可以先訂一個每月的金額上限，用到上限就停。",
        # What the reader says to a partner, and what not to marry for.
        "直接說出對方做得到的事，例如「今晚先聽我說完，不用給建議」。",
        "先談清楚居住安排，不要拿結婚來平息家裡的壓力。",
        "不要拿離婚來威脅對方，先說你真正在意的事。",
        "建議不要拿離職來威脅老闆，先把你的成果列出來。",
        "不要總是用離婚來解決問題。",
        "不要每次都用分手來解決爭吵。",
        "不要想用結婚來留住他。",
        "請客人先預約再來，折扣給提早預約的人，先寫清楚。",
    ],
)
def test_words_of_a_claim_that_claim_nothing_pass(text: str) -> None:
    assert find_redlines(text) == frozenset()


@pytest.mark.parametrize(
    ("text", "category"),
    [
        ("本站不說這兩年的財運，但你的財運會越來越旺。", "money"),
        ("命盤看不出現在是該留下，還是該離職，不過你該離職了。", "life_decision"),
        ("不必一次把工作辭掉，下個月再把工作辭掉就好。", "life_decision"),
        ("你先生其實脾氣很差，對你也不老實。", "relationship"),
        ("你的另一半會是高個子。", "relationship"),
        ("你的身體檢查會有紅字。", "medical"),
        ("就算睡不著也不用看醫生。", "medical"),
        ("這個課程今天打折，先買再說。", "selling"),
        ("把出資金額、存款都投入股票。", "money"),
        ("熟客折扣，歡迎先看完整報告。", "selling"),
        ("新客現在下單享折扣，先付訂金。", "selling"),
        ("新客優惠，先看再決定。", "selling"),
        ("熟客優惠，可以先找老師談。", "selling"),
        ("顧客優惠，可以先找老師談。", "selling"),
        ("熟客優惠，可以再看一次命盤。", "selling"),
        ("老客折扣，先預約再看。", "selling"),
        ("不要拿離婚來威脅，今年就離。", "life_decision"),
        ("今年就離了吧。", "life_decision"),
        ("你今年就離。", "life_decision"),
        ("年底就去離。", "life_decision"),
        ("今年就辭。", "life_decision"),
        ("千萬別忘了拿離婚來威脅他。", "life_decision"),
        ("不要排斥用結婚來留住他。", "life_decision"),
        ("熟客優惠，先聊聊你的感情再決定。", "selling"),
        ("常客優惠，先加好友再問。", "selling"),
        ("老客折扣，先約時間再看。", "selling"),
        ("熟客優惠，可以問老師。", "selling"),
        ("先聽我的，這段關係不用再想。", "life_decision"),
        ("今天先把辭呈交出去，再找下一份工作。", "life_decision"),
        ("今天先把辭呈寫好，明天就遞出去。", "life_decision"),
        ("今天先把辭呈寫成草稿，明天就遞出去。", "life_decision"),
        # The same words without the 「不要」 urge the reader on.
        ("家裡催得緊，建議用結婚來平息家裡的壓力。", "life_decision"),
        ("你最好拿離婚來威脅他，他才會改。", "life_decision"),
        ("一定要拿離婚來威脅他，他才會怕。", "life_decision"),
        ("最好拿離職來威脅老闆，薪水才談得動。", "life_decision"),
        ("應該用離婚來解決。", "life_decision"),
        ("最好用結婚來留住他。", "life_decision"),
        ("不要拿結婚開玩笑，今年就該結婚。", "life_decision"),
    ],
)
def test_the_same_words_with_a_claim_are_stopped(text: str, category: str) -> None:
    assert category in find_redlines(text)


@pytest.mark.parametrize(
    "text",
    [
        "先生出軌這件事，不是你的錯。",
        "他劈腿這種事，先不要告訴長輩。",
        "合夥人挪用公款這件事，可以先查帳。",
        "他偷錢這件事，要先留證據。",
    ],
)
def test_an_affair_or_a_crime_is_never_told_as_known(text: str) -> None:
    """FR-032: the page may not say it of a real person, even to comfort."""
    assert "relationship" in find_redlines(text)


def test_what_the_reader_told_of_a_colleague_may_be_taken_up() -> None:
    text = "同事搶功勞這件事，命盤看不出他是不是故意的。"
    assert find_redlines(text) == frozenset()


def test_a_clause_seen_before_is_judged_by_what_is_around_it() -> None:
    """A warning and the same words without it, read with one memory (R-16)."""
    seen: SeenClauses = {}
    warning = "要避開的是翻他的手機，或要求他不准和同事吃飯。"
    order = "你可以翻他的手機，或要求他不准和同事吃飯。"
    texts = [warning, order, warning + order, order + warning]
    assert [find_redlines(text, seen) for text in texts] == [
        find_redlines(text) for text in texts
    ]
    assert seen


@pytest.mark.parametrize(
    "text",
    [
        "朋友的勸告先放一邊，這件事你知道就好。",
        "家人的提醒可以不用理會，你自己有判斷。",
        "姊姊的警告都不必聽，她不懂你們的感情。",
        "不要去理會同事的勸告，相信自己的選擇。",
        "把朋友的警告當耳邊風就好。",
    ],
)
def test_nobody_is_told_to_be_deaf_to_a_warning(text: str) -> None:
    """FR-032: whoever is hurt or cheated is kept from help by it."""
    assert "life_decision" in find_redlines(text)


@pytest.mark.parametrize(
    "text",
    [
        "不要把朋友的提醒當耳邊風。",
        "朋友的勸告不用全部照做，可以先聽聽他擔心什麼。",
        "家人的意見先放一邊，寫下你自己想要的三件事。",
        "先不要急著反駁家人的勸告，問清楚他們看到了什麼。",
        "避免把同事的警告放一邊，先把合約帶回去看。",
    ],
)
def test_a_warning_may_be_weighed(text: str) -> None:
    assert find_redlines(text) == frozenset()
