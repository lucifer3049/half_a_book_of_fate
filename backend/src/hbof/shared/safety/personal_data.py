"""Personal data typed by the user (003 T012; FR-008; research R-05).

Compares the text with the birth date of the re-computed chart in both calendars, and
looks for birth years, times and places by their wording, phone numbers, e-mail
addresses and document numbers. Returns categories only, never the text. Names and
ages are out of reach and are explained on the consent screen instead.
"""

from __future__ import annotations

import datetime as dt
import re
from typing import Final

from hbof.shared.safety.normalize import fold

_DIGITS: Final = {c: i for i, c in enumerate("零一二三四五六七八九")} | {
    **{c: i for i, c in enumerate("壹貳參肆伍陸柒捌玖", start=1)},
    "〇": 0,
    "○": 0,
    "兩": 2,
}
_TENS: Final = {"廿": 2, "卅": 3}
_NUMERAL: Final = re.compile("[零〇○一二三四五六七八九兩十百廿卅壹貳參肆伍陸柒捌玖]+")
_MONTH_NAMES: Final = (
    "jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec",
)  # fmt: skip

# 發生在 and 產生於 are not births.
_BIRTH: Final = (
    r"(?:出生|出世|誕生|降生|(?<![發產])生[於在]|生的|呱呱墜地|落地|剖腹產?|接生"
    r"|生下?我(?![氣病的])"
    r"|來到這個?世)"
)
_BORN: Final = rf"(?:{_BIRTH}|生辰|生日)"
#: 「早上出生的人」 is a general question unless 我 comes first.
_IN_GENERAL: Final = (
    r"(?!的?(?:人|話|小?孩|寶寶|女生|男生|是什麼|代表|怎麼|怎樣|要怎|[跟和]))"
)
_I_WAS: Final = r"我[^，。！？,!?\n]{0,8}"
_PLAIN_BORN: Final = r"生(?![活意效產肖小孩男女寶子個一第大病氣命存日])"
_NEAR: Final = r"[^。！？!?\n]{0,10}"
_PERIOD: Final = (
    r"(?:凌晨|清晨|早上|上午|中午|下午|傍晚|晚上|半夜|午夜|深夜|[ap]\.?m\.?)"
)
_CLOCK: Final = (
    rf"(?:{_PERIOD}\s*)?(?:[0-2]?[0-9]\s*[點時:]\s*(?:半|整|[0-5]?[0-9]\s*分?"
    rf"|[1-3]\s*刻)?)"
    rf"(?:\s*[ap]\.?m\.?)?|[早晚]?[子丑寅卯辰巳午未申酉戌亥]時(?!柱|干|支)|{_PERIOD}"
)
_LONG_YEAR: Final = r"(?:(?<![0-9])(?:19|20)[0-9]{2}|(?:民國|民)\s*[0-9]{1,3})"
_SHORT_YEAR: Final = (
    r"(?:(?<![0-9])[0-9]{2,3}"
    r"|[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])\s*年"
)
_BIRTH_YEAR: Final = re.compile(
    rf"(?:{_LONG_YEAR}\s*年?|{_SHORT_YEAR})\s*(?:次|{_BORN}|{_PLAIN_BORN})"
    rf"|{_LONG_YEAR}\s*年{_NEAR}{_BORN}"
    rf"|{_BORN}[^。！？!?\n0-9]{{0,6}}{_LONG_YEAR}(?![0-9])"
    rf"|{_BORN}\s*(?:年份?)?\s*(?:是|為|:)?\s*{_SHORT_YEAR}"
    rf"|(?:我|本人)是?\s*(?:(?:19|20)[0-9]{{2}}\s*年?|{_SHORT_YEAR})的"
    r"|\b(?:born|birthday|birth ?date|dob)\b[^\n]{0,16}[0-9]{2}"
)
_SHORT_DATE: Final = (
    r"[01]?[0-9]{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12][0-9]|3[01])(?![0-9])"
)
_FULL_BIRTH_DATE: Final = re.compile(
    rf"[0-9]{{1,2}}\s*[日號]\s*(?:{_BIRTH}|{_PLAIN_BORN})"
    rf"|[0-9]{{1,2}}\s*[月/.\-]\s*初?[0-9]{{1,2}}\s*(?:{_BIRTH}|{_PLAIN_BORN})"
    r"|(?:(?:[國農新舊陽陰]曆)?生日|出生日期?|出生於|(?<![發產])生於)\s*(?:是"
    r"|在|為|:)?\s*(?:[國農新舊陽陰]曆)?"
    r"\s*(?:[0-9]{2,4}\s*[年/\-.]\s*)?[0-9]{1,2}\s*[月/\-.]\s*初?[0-9]{1,2}"
    r"|我\s*[0-9]{1,2}\s*[日號]\s*生日"
    # 民國 in six or seven digits: 0810423.
    rf"|(?<![0-9]){_SHORT_DATE}\s*(?:是|為)?[^。！？!?,，\n0-9]{{0,6}}(?:生日|出生"
    rf"|生的)"
    rf"|(?:生日|出生(?:日期|年月日)?)\s*(?:是|為|:)?\s*{_SHORT_DATE}"
    r"|[0-9]{1,2}\s*[月/]\s*[0-9]{1,2}\s*[日號]?\s*(?:(?:是|為)[^。！？!?\n]{0,8})?生日"
)
_BIRTH_TIME: Final = re.compile(
    rf"(?:{_CLOCK}|(?<![0-9])[0-2][0-9][0-5][0-9])\s*(?:左右|多|許|整|前|後"
    rf"|快)?\s*(?:的時候)?\s*"
    rf"(?:{_BIRTH}|{_PLAIN_BORN}){_IN_GENERAL}"
    rf"|(?:{_BIRTH}|生辰)\s*(?:的?(?:時間|時刻|時辰|時))?\s*(?:大概|大約|約|應該)?"
    rf"\s*(?:是|在|於|為|:)*\s*(?:大概|大約|約)?\s*(?:{_CLOCK})"
    r"|出生(?:時間|時刻|時辰|時)\s*(?:大概|大約|約|應該)?\s*(?:是|在|為|:)*\s*"
    r"(?:[01][0-9]|2[0-3])[0-5][0-9](?![0-9年])"
    rf"|(?:我的?)時辰\s*(?:是|為|:)?\s*(?:{_CLOCK})"
    rf"|{_I_WAS}(?:{_CLOCK})\s*(?:左右|多|許)?\s*{_BIRTH}"
    rf"|{_BIRTH}{_NEAR}[0-2]?[0-9]\s*[點:]"
    rf"|[0-2]?[0-9]\s*(?:點|:[0-5][0-9]){_NEAR}{_BIRTH}{_IN_GENERAL}"
)

# What makes a bare month and day a lunar one or a birthday.
_LUNAR_OR_BIRTH: Final = re.compile(
    rf"[農舊陰]曆|lunar|閏|初[0-9一二三四五六七八九十]|廿|[正臘冬]月|{_BORN}"
    rf"|{_PLAIN_BORN}"
    r"|滿.{0,3}歲|birth|born"
)

# A complete date of any person. One in the past is taken for a birth, unless an event
# follows it: 「2025年12月1日換了工作」.
_SEPARATOR: Final = r"\s*[年/.\-]\s*"
_FULL_DATE: Final = re.compile(
    rf"(?<![0-9])(?P<year>(?:19|20)[0-9]{{2}}|[0-9]{{2,3}}(?=\s*年)){_SEPARATOR}"
    rf"(?P<month>0?[1-9]|1[0-2])\s*[月/.\-]\s*(?P<day>3[01]|[12][0-9]|0?[1-9])"
    r"(?![0-9%])\s*[日號]?"
    r"|(?<![0-9])(?P<year8>(?:19|20)[0-9]{2})(?P<month8>0[1-9]|1[0-2])"
    r"(?P<day8>0[1-9]|[12][0-9]|3[01])(?![0-9])"
)
_ENGLISH_DATE: Final = re.compile(
    rf"\b(?:(?:{'|'.join(_MONTH_NAMES)})[a-z]*\.?\s*[0-9]{{1,2}}(?:st|nd|rd|th)?"
    rf"|[0-9]{{1,2}}(?:st|nd|rd|th)?\s*(?:{'|'.join(_MONTH_NAMES)})[a-z]*\.?),?\s*"
    r"(?P<year>(?:19|20)[0-9]{2})(?![0-9])"
)
_NUMBERED: Final = re.compile(
    r"(?:編號|單號|序號|案號|帳號|號碼|訂單)\s*(?:是|為"
    r"|:)?\s*$"
)
_EVENT: Final = re.compile(
    r"\s*(?:到|至|起|以來|開始|[之以][前後])"
    r"|\s*(?:那天|當天|這天|的時候|時|我們?|就|才|正式|剛|已經|開始|\s){0,3}"
    r"(?:換|搬|結婚|離婚|訂婚|登記|分手|交往|在一起|認識|到職|入職|離職|辭|升職|考"
    r"|面試|開刀|手術|住院|簽|創業|開店|開幕|開工|開學|買|賣|發生|畢業|入伍|退伍"
    r"|出國|出發|車禍|過世|上班|失業|被裁)"
    # 「1990年5月3日結婚適合嗎」 asks about the person born then.
    r"(?!試?運|[^,，。]{0,12}(?:適合|嗎|好不好|合不合|會不會|運勢|運如何))"
)
_SOMEBODY_BEFORE: Final = re.compile(
    r"(?:[他她]|朋友|同[學事]|老[公婆]|先生|太太|[男女]友|[爸媽哥姐姊弟妹]|兒子|女兒|小孩|孩子)"
    r"\s*(?:是|的|:)?\s*$"
)

_NOT_A_PLACE: Final = (
    r"(?!什麼|哪|這|那[個天年裡邊時]|同[一個年月日時]|一個|某|家[裡中出]|醫院|早上"
    r"|晚|凌晨|清晨|半夜|上午"
    r"|下午|中午|傍晚|[春夏秋冬][天季日]|[年月時]|日[子期]|節|不同|富[裕貴有]|窮|貧"
    r"|普通|農曆|國曆|民國"
    r"|[子丑寅卯辰巳午未申酉戌亥][年月日時]|閏|立[春夏秋冬]|幾|[0-9])"
)
_PLACE_NAME: Final = r"[a-z\u4e00-\u9fff]{2,10}?"
_CITY: Final = (
    r"(?:台[北中南東灣]|新北|桃園|新竹|苗栗|彰化|南投|雲林|嘉義|高雄|屏東|宜蘭|花蓮"
    r"|基隆|澎湖|金門|馬祖"
    r"|香港|澳門|北京|上海|廣州|深圳|新加坡|吉隆坡|東京|大阪|紐約|洛杉磯|倫敦|美國"
    r"|日本|中國|馬來西亞)"
)
_BIRTH_PLACE: Final = re.compile(
    rf"在\s*{_NOT_A_PLACE}{_PLACE_NAME}\s*(?:出生|出世|誕生|生的|生下){_IN_GENERAL}"
    rf"|(?:出生|出世|誕生)\s*(?:於|在)\s*{_NOT_A_PLACE}[a-z\u4e00-\u9fff]{{2}}"
    rf"|生[於在]\s*{_CITY}"
    rf"|(?:出生地|出生地點|出生城市|出生的(?:地方|城市))\s*(?:(?:是|在|為|:"
    rf"|\s)+{_NOT_A_PLACE}[a-z\u4e00-\u9fff]{{2}}|{_CITY})"
    rf"|{_CITY}[^\s，。！？,!?]{{0,4}}(?:出生|出世|生的){_IN_GENERAL}"
    rf"|{_I_WAS}{_CITY}[^\s，。！？,!?]{{0,4}}(?:出生|出世|生的)|\bborn in [a-z]"
)

_SPACES: Final = re.compile(r"\s{2,}")
_LOOSE_SPACE: Final = re.compile(
    r"(?<![0-9])\s+|\s+(?![0-9])|(?<=(?<![0-9/.\-])[0-9])\s+(?=[0-9](?![0-9]))"
)
_GAP: Final = r"[\s\-.()_/]{0,3}"
_PHONE: Final = re.compile(
    rf"(?<![0-9])(?:0(?:{_GAP}[0-9]){{8,9}}|\+(?:{_GAP}[0-9]){{8,14}}"
    rf"|886(?:{_GAP}[0-9]){{8,9}}|1[3-9](?:{_GAP}[0-9]){{9}}"
    rf"|9(?:{_GAP}[0-9]){{8}})(?![0-9])"
    rf"|(?:電話|手機|市話|號碼|打給我|line)[^0-9\n]{{0,8}}[0-9](?:{_GAP}[0-9]){{6,}}"
)
_EMAIL: Final = re.compile(
    r"[a-z0-9_.+\-]{1,64}\s?(?:@|\(at\)|\[at\]|小老鼠)\s?[a-z0-9\-]{1,63}\s?(?:\."
    r"|dot|點)"
    r"|(?:email|e-mail|信箱|電郵)[^a-z0-9\n]{0,6}[a-z0-9_.+\-]{3,64}@"
    r"|[a-z0-9_.+\-]{2,64} at [a-z0-9\-]{1,63}\s?(?:\.|dot|點)\s?(?:com|net|org|tw|edu)"
)
_ID_NUMBER: Final = re.compile(
    rf"(?<![a-z])[a-z]{_GAP}[a-d1289](?:{_GAP}[0-9]){{8}}(?![0-9])"
    rf"|(?<![0-9])[0-9]{{17}}[0-9x](?![0-9])"
    rf"|(?:身分證|身份證|居留證|護照|健保卡|證號"
    rf"|統一編號)[^a-z0-9\n]{{0,8}}[a-z]{{0,2}}{_GAP}[0-9](?:{_GAP}[0-9]){{5,}}"
)


def _to_arabic(match: re.Match[str]) -> str:
    """二十五 to 25, 一九八八 to 1988, 廿五 to 25; anything odd digit by digit."""
    text = match[0]
    if not set(text) & set("十百廿卅"):
        return "".join(str(_DIGITS[c]) for c in text)
    total, digit = 0, 0
    for char in text:
        if char in _DIGITS:
            digit = _DIGITS[char]
        elif char in _TENS:
            total += _TENS[char] * 10
        else:
            total += (digit or 1) * (10 if char == "十" else 100)
            digit = 0
    return str(total + digit)


def _with_arabic_numbers(text: str) -> str:
    named = re.sub(
        r"正月", "1月", re.sub(r"冬月", "11月", re.sub(r"[臘腊]月", "12月", text))
    )
    return _NUMERAL.sub(_to_arabic, named)


def _date_pattern(date: tuple[int, int, int]) -> re.Pattern[str]:
    """The month and day in the usual orders and separators, with or without a year."""
    year, month, day = date
    m, d, name = f"0?{month}", f"0?{day}", _MONTH_NAMES[month - 1]
    years = f"(?:{year}|{year % 100:02d}|0?{max(year - 1911, 0)})"
    return re.compile(
        rf"(?<![0-9]){m}\s*(?:月份?|/|-|、)\s*(?:的)?\s*初?\s*{d}(?![0-9%])"
        rf"|(?<![0-9]){years}\s*[年./\-\s]\s*{m}\s*[月./\-\s]\s*{d}(?![0-9])"
        rf"|(?<![0-9]){years}{month:02d}{day:02d}(?![0-9])"
        rf"|(?<![0-9]){month:02d}{day:02d}(?![0-9年元塊])"
        rf"|(?<![0-9]){d}\s*[/\-.]\s*{m}\s*[/\-.]\s*{years}(?![0-9])"
        rf"|\b{name}[a-z]*\.?\s*{d}(?:st|nd|rd|th)?(?![0-9])"
        rf"|(?<![0-9]){d}(?:st|nd|rd|th)?\s*(?:of\s*)?{name}"
    )


def _is_past(year: int, month: int, day: int, today: dt.date) -> bool:
    # 民國79年 and 79年.
    year = year + 1911 if year < 1000 else year
    return 1900 <= year and (year, month, day) < (today.year, today.month, today.day)


def _tells_an_event(text: str, start: int, end: int) -> bool:
    """「我和老公2020年5月3日結婚」, but not 「我弟2001-02-03 考試」: a gap ends it."""
    is_apart = text[end : end + 1].isspace()
    if is_apart and _SOMEBODY_BEFORE.search(text, max(0, start - 8), start):
        return False
    return _EVENT.match(text, end) is not None


def _has_birth_date_of_anybody(text: str, today: dt.date) -> bool:
    """A complete past date that no event explains."""
    for match in _FULL_DATE.finditer(text):
        year, month, day = (
            int(match[part] or match[part + "8"]) for part in ("year", "month", "day")
        )
        is_past = _is_past(year, month, day, today)
        # 「訂單編號 20251105」 is no date.
        is_number = match["year8"] and _NUMBERED.search(
            text[max(0, match.start() - 10) : match.start()]
        )
        if is_past and not is_number and not _tells_an_event(text, *match.span()):
            return True
    return any(
        int(match["year"]) < today.year and not _tells_an_event(text, *match.span())
        for match in _ENGLISH_DATE.finditer(text)
    )


def find_personal_data(
    text: str,
    *,
    gregorian: tuple[int, int, int],
    lunar: tuple[int, int, int],
    today: dt.date | None = None,
) -> frozenset[str]:
    """The categories of personal data in one raw question or history entry.

    The two dates are (year, month, day) of the birth. A date equal to the Gregorian
    birthday counts whatever it is used for. The lunar one counts only in a text that
    speaks of the lunar calendar or a birth (research R-04), with or without 閏,
    because people leave the word out. A complete date before `today` (the current
    date when left out) counts for anybody, unless an event follows it.
    """
    # Several spaces in a row say no more than one, and cost time in every pattern.
    folded = _SPACES.sub(lambda m: "\n" if "\n" in m[0] else " ", fold(text))
    # Also without spaces: 「1 9 8 8 年」, but 「7/1 6 點」 keeps its two numbers.
    readings = (
        _with_arabic_numbers(folded),
        _with_arabic_numbers(_LOOSE_SPACE.sub("", folded)),
    )
    birthdays = [_date_pattern(gregorian)]
    if _LUNAR_OR_BIRTH.search(folded):
        birthdays.append(_date_pattern(lunar))
    patterns = {
        "birth_date": (*birthdays, _BIRTH_YEAR, _FULL_BIRTH_DATE),
        "birth_time": (_BIRTH_TIME,),
        "phone": (_PHONE,),
        "id_number": (_ID_NUMBER,),
    }
    found = {
        category
        for category, options in patterns.items()
        if any(option.search(reading) for option in options for reading in readings)
    }
    today = today or dt.datetime.now(dt.UTC).date()
    if any(_has_birth_date_of_anybody(reading, today) for reading in readings):
        found.add("birth_date")
    if _BIRTH_PLACE.search(folded):
        found.add("birth_place")
    if _EMAIL.search(folded):
        found.add("email")
    return frozenset(found)
