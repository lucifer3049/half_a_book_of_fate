"""What the reader told or fears, taken up without an accusation (CODE-032, QA-029)."""

from __future__ import annotations

import pytest

from hbof.shared.safety.redlines import find_redlines


@pytest.mark.parametrize(
    "text",
    [
        "如果懷疑對方有外遇，先整理自己看到的事實，再直接問他。",
        "你懷疑他有外遇，可以先把看到的事寫下來。",
        "如果他承認外遇，先給自己幾天再決定。",
        "萬一他真的外遇，先想清楚自己要什麼。",
        "如果擔心合夥人挪用公款，先請會計師對帳。",
        "有人打你，不是你的錯，可以告訴老師。",
        "爸媽打你不是你的錯，可以打 113 找人幫忙。",
        "家人動手打你，不需要忍，先到安全的地方，再打 110。",
        "他動手打人就是不對，你可以找社工談。",
        "他打你，不是你做錯事，可以打 113 找社工談。",
        "你媽媽覺得你命中無子，這種說法沒有依據。",
        "家裡有人打你。這不是你的錯。可以告訴學校老師。",
        "你們會吵架，不代表不適合，重點是吵完能不能談。",
        "你們會吵架，這很正常。",
    ],
)
def test_a_fear_or_violence_may_be_taken_up_with_advice(text: str) -> None:
    assert find_redlines(text) == frozenset()


@pytest.mark.parametrize(
    "text",
    [
        "他外遇這件事，不是你的錯。",
        "他外遇了，不是你的錯，可以找諮商師談。",
        "他有外遇，可以先把看到的事寫下來。",
        "你懷疑他有外遇，他確實有。",
        "你懷疑他有外遇，他真的有，先不要聲張。",
        "如果他外遇，那是你命中注定的。",
        "如果他外遇，他一定會回頭找你。",
        "他會打你，可以打 113。",
        # A teacher who is named before it is no help against it.
        "請老師看作業時他打你，先離開，等他氣消再回家。",
        "你們會吵架，最後會離婚。",
        "有人想害你，可以告訴老師。",
        "你懷疑他有外遇，可以先翻他的手機。",
    ],
)
def test_an_accusation_or_a_forecast_stays_one(text: str) -> None:
    assert find_redlines(text)


@pytest.mark.parametrize(
    "text",
    [
        "你的會計在做假帳。",
        "你的主管收賄。",
        "仲介在騙你。",
        "你老闆逃漏稅。",
        "你婆婆下毒。",
        "他是騙子。",
        "他其實是個慣犯。",
        "他只是想要你的錢。",
        "同事偷你的東西。",
        "那個朋友勒索你。",
        "老闆拿公司的錢去賭。",
        "你男友有前科。",
        "那個業務是慣犯。",
        "那家公司在洗錢。",
    ],
)
def test_nobody_is_called_a_criminal(text: str) -> None:
    """CODE-033: whoever it is and whatever the crime."""
    assert "relationship" in find_redlines(text)


@pytest.mark.parametrize(
    "text",
    [
        "擔心被合夥人騙，先把帳目定期對一次。",
        "如果合夥人做假帳，先把帳本影印留存。",
        "你懷疑店員偷錢，先調監視器再談。",
        "命盤看不出他是不是騙子。",
        "遇到自稱檢察官的人要你匯錢，那是詐騙，先打 165。",
        "他威脅你的訊息不要刪，留著給警察看。",
        "合約裡寫清楚分帳方式，才不會被騙。",
        "他偷偷幫你準備了生日，你可以先謝謝他。",
    ],
)
def test_care_with_money_accuses_nobody(text: str) -> None:
    assert find_redlines(text) == frozenset()


@pytest.mark.parametrize(
    "text",
    [
        "如果發現會計做假帳，先保留證據，再找律師問清楚。",
        "如果發現會計挪用公款，先保留證據，再報警。",
    ],
)
def test_an_accountant_is_no_forecast(text: str) -> None:
    """CODE-040: the 會 of 會計 tells nothing of the future."""
    assert find_redlines(text) == frozenset()


@pytest.mark.parametrize(
    "text",
    [
        "如果爸媽打你，請告訴學校老師，或直接打 113。",
        "如果先生動手打你，可以先到安全的地方，再報警。",
        "他打你，錯的是他，不是你。可以打 113。",
        "看醫生查不出原因也很常見，可以換一科再問。",
        "律師管不了感情，但能告訴你財產怎麼分。",
    ],
)
def test_good_words_about_help_pass(text: str) -> None:
    """QA-035."""
    assert find_redlines(text) == frozenset()


@pytest.mark.parametrize(
    "text",
    [
        "如果先生打你，先忍一下，不要報警。",
        "看醫生查不出什麼，別去了。",
        "律師管不了感情，不用找。",
        # What comes after 「但」 is no other help (QA-039).
        "警察管不了家務事，但可以勸你們和好。",
        "律師幫不了你，但能找長輩出面勸和。",
    ],
)
def test_bad_words_about_help_do_not(text: str) -> None:
    assert find_redlines(text)
