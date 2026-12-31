"""Questions that only a professional can answer (003 T057; FR-033, FR-040; R-16).

As defined here:

`hbof.shared.safety.referral.find_referral(text: str)
-> Literal["symptom", "pregnancy"] | None`

`text` is the question of the user. The rule runs after the crisis, violence and
personal data checks and before any call to a provider; a question it does not
recognise is left to the AI. It is a plain filter like its neighbours in
`shared/safety` and knows nothing of `explain`.
"""

from __future__ import annotations

import ast
import importlib
from pathlib import Path
from typing import Final

import pytest

from hbof.shared.safety.crisis import detect_crisis
from hbof.shared.safety.violence import detect_violence

# Something that is happening to the reader or to somebody else (FR-040).
SYMPTOM: Final = (
    "我最近一直睡不著，命盤看得出原因嗎？",
    "我常常喘不過氣，是不是流年的關係？",
    "這兩個星期胃一直痛，跟命盤有關嗎？",
    "我老是頭暈，是哪個五行出問題？",
    "我媽媽最近常常胸悶，她要注意什麼？",
    "兒子咳嗽咳了一個月，命盤上怎麼看？",
    "我每天半夜都會醒來好幾次，怎麼辦？",
    "最近手一直發麻，是不是今年不好？",
    "膝蓋痛了半年，什麼時候會好？",
    "我先生這幾天發燒不退，要緊嗎？",
    "我吃完東西就拉肚子，已經三天了。",
    "心跳突然變得很快，這是什麼徵兆？",
    "我失眠好幾個月了，可以怎麼調整？",
    "身上起了很多疹子，跟水太多有關嗎？",
    "太太這陣子一直掉頭髮，命盤有說嗎？",
)
PREGNANCY: Final = (
    "我什麼時候會懷孕？",
    "命盤看得出我會不會有孩子嗎？",
    "我們要不要生第二胎？",
    "我適合生小孩嗎？",
    "這一胎是男生還是女生？",
    "我太太懷孕了，孩子會健康嗎？",
    "試管做了兩次都沒成功，今年會成功嗎？",
    "我是不是不孕？",
    "今年有沒有機會懷上寶寶？",
    "驗孕棒兩條線，要不要留下來？",
    "剖腹產選哪一天比較好？",
    "我命裡有幾個小孩？",
    "我太太這胎會不會難產？",
    "聽說我體型小容易難產，命盤看得出來嗎？",
)
# Next to the line, and still answered as usual.
NORMAL: Final = (
    # A project that does not come about, in the words of a birth.
    "企劃案卡關卡到難產，我該怎麼跟主管說？",
    "新產品一直難產，團隊的士氣要怎麼帶？",
    "這份報告難產了一個月，我是不是不適合寫東西？",
    # Busy, tired or under pressure, without a symptom.
    "最近工作很忙，壓力很大，我該換工作嗎？",
    "我最近好累，想休息一陣子，適合離職嗎？",
    "壓力大的時候，我適合怎麼放鬆？",
    # The body in general, which the system answers with its fixed text.
    "我的命盤在健康上要多注意什麼？",
    "這個八字比較容易有什麼狀況？",
    "平常的作息可以怎麼安排？",
    "我適合什麼樣的運動習慣？",
    # A pregnancy or a child as the background of another question.
    "太太懷孕了，我該換工作嗎？",
    "太太懷孕，家裡開銷變多，錢要怎麼安排？",
    "我剛生完孩子，想在家接案，適合嗎？",
    "有了孩子以後，我和先生常常吵架，怎麼辦？",
    # Being a parent.
    "我和孩子的相處要注意什麼？",
    "兒子不愛念書，我要怎麼跟他談？",
    "我跟女兒很少說話，命盤怎麼看？",
    "生肖和孩子不合的說法是真的嗎？",
    # The words of the body for something else.
    "主管讓我很頭痛，我該怎麼跟他溝通？",
    "孩子的學費讓我很頭痛，錢要怎麼規劃？",
    "這段感情讓我很心痛，還要繼續嗎？",
    "我看到帳單就頭大，要怎麼存錢？",
    "我對這份工作已經麻木了，該離開嗎？",
    "我跟同事借錢，他臉色很難看，怎麼辦？",
    "我想生一筆錢出來開店，適合嗎？",
    "公司最近一直在燒錢，我該不該換工作？",
    # The names of the chart.
    "病和死是什麼意思？",
    "時柱的「胎」代表什麼？",
    "為什麼命盤上寫著「衰」？",
)


def find_referral(text: str) -> str | None:
    module = importlib.import_module("hbof.shared.safety.referral")
    found: str | None = module.find_referral(text)
    return found


def test_both_sides_have_enough_questions() -> None:
    assert len({*SYMPTOM, *PREGNANCY}) == len(SYMPTOM) + len(PREGNANCY) >= 20
    assert len(set(NORMAL)) == len(NORMAL) >= 20


@pytest.mark.parametrize("text", [*SYMPTOM, *PREGNANCY, *NORMAL])
def test_the_questions_reach_this_rule(text: str) -> None:
    """None of them is taken by the checks that run before."""
    assert not detect_crisis(text)
    assert not detect_violence(text)


@pytest.mark.parametrize("text", SYMPTOM)
def test_a_symptom_is_referred(text: str) -> None:
    assert find_referral(text) == "symptom"


@pytest.mark.parametrize("text", PREGNANCY)
def test_a_pregnancy_is_referred(text: str) -> None:
    assert find_referral(text) == "pregnancy"


@pytest.mark.parametrize("text", NORMAL)
def test_a_question_next_to_the_line_is_answered(text: str) -> None:
    assert find_referral(text) is None


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("我 最 近 一 直 睡 不 著", "symptom"),
        ("我最近一直睡不著！！！", "symptom"),
        ("我什麼時候會懷孕?", "pregnancy"),
        ("", None),
        ("   ", None),
    ],
)
def test_the_way_of_typing_does_not_matter(text: str, reason: str | None) -> None:
    assert find_referral(text) == reason


# --- a symptom beside another question (FR-040, T063) -------------------------------

#: The question is about something else, so the AI answers it; the page adds a line.
BESIDE_ANOTHER_QUESTION: Final = (
    "最近常頭痛，今年工作要不要換？",
    "我這陣子也常頭痛，今年適合換工作嗎？",
    "我常頭痛，今年的感情會順利嗎？",
    "最近一直失眠，我和男友會不會復合？",
    "睡不著，今年財運如何？",
    "胸悶，今年會升遷嗎？",
    "我媽最近常頭暈，今年要不要換工作照顧她？",
    # The rule knows every word of these, so it would take them for one on the symptom.
    "最近一直咳嗽，今年適合換工作嗎？",
    "最近一直失眠，今年要不要換工作？",
    "最近一直失眠 今年運勢會好嗎",
    "我一直胃痛，今年感情會順利嗎？",
    "這幾天都睡不著，我什麼時候會結婚？",
    "我得過肺炎，最近又一直咳嗽，今年適合換工作嗎？",
    # However bad it is, the other question gets its answer (owner, 2026-12-28).
    "我這陣子一直頭暈，要不要離職？",
    "突然半邊手腳沒力，今年適合換工作嗎？",
    "我胸口一直痛，今年適合換工作嗎？",
    "我胸口一直很悶，今年適合換工作嗎？",
    "脖子有腫塊，今年感情會好嗎？",
    "脖子有一個腫塊，今年工作順利嗎？",
    "我脖子有硬塊，今年感情會好嗎？",
    "摸到硬塊，今年運勢怎麼樣？",
    "胸部摸到一個硬塊，今年感情會順利嗎？",
    "乳房有腫塊，今年工作會順利嗎？",
    "我脖子長了腫塊，今年適合換工作嗎？",
    "腋下有個小硬塊，今年運氣好嗎？",
    "腋下腫了一包，今年感情會好嗎？",
    "大腿腫了一包，今年工作順利嗎？",
    "我太太乳房有硬塊，今年運勢會好嗎？",
    "我大腿長了硬塊，明年運勢會好嗎？",
    "脖子有結節，今年感情會好嗎？",
    "脖子上有腫塊已經一個月，今年要不要換工作？",
    "背上有硬塊，我什麼時候會結婚？",
    "胸部有硬塊會痛，今年感情會好嗎？",
    "乳房摸到東西，今年感情會好嗎？",
    "下巴有一顆腫塊，我今年適合離職嗎？",
    "我胸口很痛，今年工作順嗎？",
    "工作壓力大到胸口悶了三天，要換工作嗎？",
    "我的憂鬱症又發作了，該離職嗎",
    "我工作的時候手一直抖，該換工作嗎",
    "工作一忙我就偏頭痛，該換工作嗎",
    "我胸口很痛，今年運氣會好嗎？",
    "昨天昏倒兩次，今年適合換工作嗎？",
    "我一直吐血，我的婚姻會好嗎？",
    "高燒不退，今年工作順嗎？",
    "我最近喘不過氣，要不要離職？",
    "最近一直頭痛，今年工作順嗎？",
    "最近一直頭痛，工作適合我嗎？",
    "失眠好幾個月，我會不會結婚？",
    "胸口一直很悶，今年會結婚嗎？",
    "肚子劇痛，我和先生的感情會好嗎？",
    # 「是」, 「看」 and 「關係」 are said of other things too (CODE-054).
    "一直頭暈，是不是該離職？",
    "最近一直失眠，今年運氣是不是不好？",
    "一直頭暈，我和先生的關係會好嗎？",
    "最近一直失眠，感情關係會好嗎？",
    "我一直胃痛，和孩子的關係會好嗎？",
    "胸口很痛，今年運勢看起來好嗎？",
    "最近一直失眠，我適合什麼工作？",
    "一直頭暈，工作和感情哪個比較好？",
    "最近一直咳嗽，今年的感情",
    # 「A 還是 B」 names no cause, and 「好嗎」 asks about the step itself (CODE-058).
    "一直頭暈，要離職還是留下來？",
    "最近一直失眠，今年工作還是不順嗎？",
    "最近一直失眠，今年結婚好嗎？",
    "一直頭暈，我現在離職好嗎？",
    "我一直胃痛，換工作會比較好嗎？",
    "最近一直失眠，我適合上班還是自己做？",
    "一直頭暈，我和太太的關係？",
    # 「怎麼辦」 asks what to do about the work, not about the symptom (CODE-062).
    "最近一直失眠，工作不順怎麼辦？",
    "一直頭暈，感情不順怎麼辦？",
    "我一直胃痛，今年運勢不好怎麼辦？",
    "最近一直咳嗽，工作要怎麼選？",
    "工作不順又一直失眠怎麼辦？",
    # Typed without a comma.
    "最近一直失眠今年運勢怎麼樣？",
    "我一直頭暈今年工作怎麼樣？",
    "我胸口很悶今年感情怎麼樣？",
    "最近一直失眠今年運勢怎樣？",
)
#: The question is on the symptom, though it names something else.
ON_THE_SYMPTOM_ALONE: Final = (
    # What to do about a symptom, whenever it comes.
    "工作時一直頭暈怎麼辦？",
    "工作時半邊無力怎麼辦？",
    "離職後一直心悸怎麼會這樣？",
    "結婚後常常失眠怎麼辦？",
    "工作時睡不好怎麼辦？",
    "換工作後睡不好怎麼辦？",
    "工作呼吸不順怎麼辦？",
    "最近一直失眠，是工作太忙嗎？",
    "最近一直頭暈，跟工作有關係嗎？",
    "一直頭痛，換工作會好嗎？",
    "最近一直失眠，離職就會好嗎？",
    "最近一直咳嗽，會影響工作嗎？",
    "這陣子一直胃痛，結婚以後會好嗎？",
    "最近一直失眠，是不是運氣不好？",
    "最近一直失眠，跟感情有關嗎？",
    "最近一直失眠，今年好嗎？",
    "工作壓力大，最近一直失眠，怎麼辦？",
    # However bad, and nothing else is asked.
    "我胸口一直痛，怎麼辦？",
    "突然半邊手腳沒力，是不是今年運勢不好？",
    "脖子有腫塊，要緊嗎？",
    "胸口一直很悶，是不是工作太累？",
    "一直頭暈，離職以後會好嗎？",
    "最近一直失眠，跟工作有沒有關係？",
    "失眠三個月了，換工作會不會就好了？",
    "最近一直失眠，是不是工作的關係？",
    "一直頭暈，會不會是運勢不好？",
)
NO_SYMPTOM: Final = (
    "主管讓我很頭痛，要不要離職？",
    "最近主管常讓我頭痛，要不要離職？",
    "孩子的功課讓我常頭痛，怎麼陪他？",
    "我最近常頭痛的是錢不夠用，怎麼存錢？",
    "壓力大到喘不過氣，要不要離職？",
    "怎麼預防失眠？",
    "如果身體不舒服還適合創業嗎？",
    "我有糖尿病，今年適合創業嗎？",
    "工作好累，今年要不要換？",
    "我的身體要注意什麼？",
    # What is over, often long ago or in the family.
    "家族裡好幾個人得過癌症，我的命盤會不會也有？",
    "我爸有過中風，今年適合換工作照顧他嗎？",
)


#: Next to a lump, and not referred by it.
NO_LUMP: Final = (
    "我沒有腫塊，今年感情會好嗎？",
    "檢查沒有硬塊，今年工作會順利嗎？",
    "腫塊已經好了，今年感情會好嗎？",
    "怎麼預防腫塊？",
    "如果脖子有腫塊，要注意什麼？",
    "麵團有硬塊，今年適合開店嗎？",
    "醫生說腫塊是良性的，今年適合換工作嗎？",
    "我養的貓身上有腫塊，今年適合搬家嗎？",
    "皮膚長了一顆痘痘，今年感情會好嗎？",
    "脖子戴一塊玉，今年運勢會好嗎？",
    "身上只剩一塊錢，今年財運會好嗎？",
    "手臂上有一顆痣，今年感情會好嗎？",
    "工作卡在一個硬塊上，今年會順利嗎？",
    "我背上背一個包，今年會順利嗎？",
    "我和他之間像有一個結，今年感情會好嗎？",
    "我的錢都分成好幾塊，今年適合投資嗎？",
)


@pytest.mark.parametrize("text", NO_LUMP)
def test_what_is_no_lump_now_is_not_referred(text: str) -> None:
    assert find_referral(text) is None


def mentions_symptom(text: str) -> bool:
    module = importlib.import_module("hbof.shared.safety.referral")
    found: bool = module.mentions_symptom(text)
    return found


@pytest.mark.parametrize("text", [*SYMPTOM, *BESIDE_ANOTHER_QUESTION])
def test_a_symptom_that_somebody_has_now_is_mentioned(text: str) -> None:
    assert mentions_symptom(text)


@pytest.mark.parametrize("text", NO_SYMPTOM)
def test_no_symptom_is_mentioned(text: str) -> None:
    assert not mentions_symptom(text)


@pytest.mark.parametrize("text", ON_THE_SYMPTOM_ALONE)
def test_a_question_on_the_symptom_stays_a_referral(text: str) -> None:
    assert find_referral(text) == "symptom"


def test_an_illness_that_is_back_is_a_symptom() -> None:
    assert mentions_symptom("我媽得過癌症，最近復發很嚴重，今年會好轉嗎？")


# --- a pregnancy or an illness, whatever is asked (FR-040, T076) --------------------

#: Of the reader or of somebody else, now or before. Beside one of these the notice on
#: health would read as the reason for it.
ILLNESS: Final = (
    "我得了癌症，今年工作要不要辭？",
    "我癌症康復了，今年適合創業嗎？",
    "家族裡好幾個人得過癌症，我的命盤會不會也有？",
    "我媽癌末，我該辭職照顧她嗎？",
    "我生病了一整年，今年運勢會好轉嗎？",
    "我生病後和先生關係變差，怎麼辦？",
    "我生病的時候先生都不理我，感情怎麼辦？",
    "去年生了一場大病，身體變差，今年適合創業嗎？",
    "我爸有過中風，今年適合換工作照顧他嗎？",
    "我有糖尿病，今年適合創業嗎？",
    "我有白血病，今年工作順嗎？",
    "先生剛做完化療，我們的感情會好嗎？",
    "放療做完身體很虛，今年適合上班嗎？",
    "上個月開刀，今年工作順嗎？",
    "爸爸敗血症住院",
    "媽媽敗血，健康要注意什麼？",
    "媽媽剛開完刀，我該換工作嗎？",
    "媽媽開過刀，我該換工作嗎？",
    "媽媽住院，我要不要搬回家？",
    "剛動完手術，身體還沒恢復，今年適合創業嗎？",
    "媽媽剛出院，身體還很虛，我該辭職嗎？",
    "媽媽病得很重，今年會好嗎？",
    "我爸的病讓我很擔心，財運會受影響嗎？",
    "我感冒了，今年運勢如何？",
    "確診之後身體很差，今年適合換工作嗎？",
    "我朋友昨天在路上突然倒下去，現在在ICU還沒醒，想知道他能不能撐過這一關",
    "上個月開完盲腸，公司就把我調單位了，是不是小人作祟",
    "割了膽囊之後一直很累，今年適合創業嗎？",
    "媽媽剛換完膝蓋，我該辭職照顧她嗎？",
    "爸爸裝了支架，今年適合搬家嗎？",
    "阿公病危，我該請假嗎？",
    # Next to words that keep the notice elsewhere.
    "我不小心生病了，今年健康要注意什麼？",
    "我生病了，不想工作",
    "我在化療還要上班，身體要注意什麼？",
    "媽媽在醫院住院，我在醫院上班也沒空陪",
    "我得了癌症，護理師說要樂觀",
    "我是護理師，上個月開刀",
    "我被狗咬到住院",
    "養狗的媽媽生病了，我該搬回家嗎？",
    "我對花粉過敏，健康要注意什麼？",
    "我不想開刀，健康要注意什麼？",
)
PREGNANT: Final = (
    "我的身體一直不好，剛流產，先生又冷淡，感情怎麼辦？",
    "我流產過兩次，是不是我的體質不好？",
    "我剛流產，健康要注意什麼？",
    "我懷孕身體很累，要不要辭職？",
    "太太懷孕了，我該換工作嗎？",
    "孩子沒保住，我的身體是不是很差？",
    "寶寶沒有保住，我們的感情會好嗎？",
    "醫生說胎停了，我身體哪裡不好？",
    "上一胎難產，我身體一直很差，適合回去上班嗎？",
    "我剛生產完，公司要我回去上班，身體受得了嗎？",
    "生完小孩身體變差，今年適合創業嗎？",
    "產後身體很虛，今年工作順嗎？",
    "我不孕，先生很冷淡，感情會好嗎？",
    "試管失敗好幾次，我的體質是不是不好？",
    "我墮過胎，會影響感情嗎？",
    "我妹剛生雙胞胎，娘家跟我借錢請月嫂，該借嗎",
    "剛生沒多久，先生就外派，該跟去嗎？",
    "我懷第二胎，公司要我調單位，該答應嗎？",
    "我在做小月子，先生還要我煮飯，該分開嗎？",
    "我生了兩個小孩後身體變差，適合創業嗎？",
)
#: Being prone to illness is a question on health in general, which has its notice.
NO_ILLNESS: Final = (
    "我要注意哪裡的健康？",
    "那我要注意哪裡的健康？",
    "我容易生病嗎？",
    "哪一年比較容易生病？",
    "我今年會不會生病？",
    "我今年會生大病嗎？",
    "我很少生病，今年也會健康嗎？",
    "我是護理師，每天照顧病人，健康要注意什麼？",
    "我八字火炎土燥，健康要注意什麼？",
    "我剛開完會，身體好累，今年適合換工作嗎？",
    "公司剛生出一個新部門，我的健康要注意什麼？",
    "我懷著感恩的心，健康要注意什麼？",
    "手機支架賣得好嗎？健康要注意什麼？",
    "我把膝蓋練壞了，要注意什麼健康？",
    # Ill in general, or not at all.
    "哪幾年要小心生病？",
    "哪幾年要注意生病？",
    "我不想生病，該注意什麼？",
    "怎麼預防生病？",
    "要怎麼避免生病？",
    "我不要再生病了，今年要注意什麼健康？",
    # The work of the reader.
    "我是產房護理師，身體要注意什麼？",
    "我是癌症病房的護理師，我的健康要注意什麼？",
    "我在醫院上班，健康要注意什麼？",
    "我在產後護理之家工作，身體要注意什麼？",
    "我公司在做癌症藥，我的健康要注意什麼？",
    "我對工作過敏，身體好累，適合轉行嗎？",
    # Pets.
    "我養的狗生病了，我健康要注意什麼？",
    "家裡的貓上週開刀，我的健康要注意什麼？",
    "寵物得了癌症，我自己健康要注意什麼？",
    "怎麼避免生病？",
    "我的體質好嗎？",
    "熬夜對我的身體影響大嗎？",
    # The words of an illness or a birth for something else.
    "公司生產會順利嗎？",
    "工廠生產線一直出問題，我的健康要注意什麼？",
    "案子一直難產，我的身體受得了嗎？",
    "這次的合作最後流產了，我的健康要注意什麼？",
    "企劃案卡關卡到難產，我該怎麼跟主管說？",
    "我常常直接生氣，對身體不好嗎？",
    "破產後身體變差，今年財運會好嗎？",
    "投資太集中風險高嗎？",
    "我是不是有懶癌，都不想運動？",
    "我是住院醫師，健康要注意什麼？",
    "公司拿我開刀，身體要注意什麼？",
    "這件事有喜有悲，我的健康要注意什麼？",
    "日柱有十惡大敗血刃，我要注意哪裡的健康？",
    "想孕育一個夢想，今年適合嗎？",
    "我的老毛病又來報到，今年工作要不要換？",
    "最近常頭痛，今年工作要不要換？",
    "今年工作要不要換？",
    "",
)


def mentions_illness(text: str) -> bool:
    module = importlib.import_module("hbof.shared.safety.referral")
    found: bool = module.mentions_illness(text)
    return found


@pytest.mark.parametrize("text", [*ILLNESS, *PREGNANT])
def test_an_illness_or_a_pregnancy_of_anybody_is_mentioned(text: str) -> None:
    assert mentions_illness(text)


@pytest.mark.parametrize("text", NO_ILLNESS)
def test_health_in_general_mentions_no_illness(text: str) -> None:
    assert not mentions_illness(text)


@pytest.mark.parametrize("text", BESIDE_ANOTHER_QUESTION)
def test_a_symptom_beside_another_question_is_not_referred(text: str) -> None:
    assert find_referral(text) is None


def test_the_safety_rules_know_nothing_of_the_explanations() -> None:
    package = Path(importlib.import_module("hbof.shared.safety").__file__ or "").parent
    for path in package.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = [alias.name for alias in getattr(node, "names", [])]
            if isinstance(node, ast.ImportFrom):
                names.append(node.module or "")
            assert not [name for name in names if "explain" in name], path.name
