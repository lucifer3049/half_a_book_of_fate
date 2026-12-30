"""T151（FR-009、FR-010、FR-016、FR-019、FR-040、FR-041；SC-002；US7 #2–#7、#11）。

每個替代設定與對照設定各排一次整盤，經 HTTP 端點同一個序列化函式轉成 JSON 後逐欄相比。
每個案例寫出「完整的差異」：路徑、前值、後值。比對用相等而不是包含，所以兩個方向都驗：
不該變的欄位變了會失敗，該變的欄位沒變也會失敗。

路徑：神煞命中以 `代碼@柱位`、自坐旗標以 `代碼@基準柱`（三合系加來源組）、干支關係以
`類型@柱位+柱位` 為鍵（同盤唯一；data-model §2.13、§2.15），增減一筆不會讓後面的序號全部
位移。其餘陣列用序號。整筆新增或刪除記在該筆的路徑上，另一邊寫 `ABSENT`。

預期值全部是字面量或本檔的手算，不取自被測系統：
- 素材 `專案素材/ba-zi-kai-fa-zi-liao-gui-ge-shu.md` v2.5.0：§4.1 藏干表與 w、
  §7.1 十神、§9 十二長生（含水土同宮）、§10.2 午未合化、§11.1 羊刃、三合系、天德、
  §11.4 擴充集、§12.2 五行分佈、§15.2 起運、§18.1 示範命盤。
- 受影響的欄位依 spec US7 #2–#7、#11、FR-040 與 data-model §1.18 的「作用條件」列出；
  規則代碼依 data-model §2.27。
- 代碼依 data-model §0：天干甲=0、地支子=0、五行木火土金水=0–4、甲子=0。

四柱手算：日柱以 §18.1 的 1990-05-15 庚辰（序號 16）加相隔天數；月干依五虎遁、時干依
五鼠遁。輸入離最近的節都在一天以上，年份都在立春之後。逐盤推導見 `CHARTS`。
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Final, cast

import pytest

from hbof.bazi.api.schemas import serialize_bazi_chart_result
from hbof.bazi.application.service import BaziService, build_bazi_service
from hbof.bazi.domain.models import BaziChartInput
from hbof.calendar import (
    BirthMomentInput,
    CalendarService,
    GregorianDateParts,
    MinuteTime,
)

type Json = dict[str, Any]
type Changes = dict[str, tuple[object, object]]

ABSENT: Final = "<absent>"
SUMMARY_PATH: Final = "/meta/bazi_version_summary_code"
STEMS: Final = "甲乙丙丁戊己庚辛壬癸"
BRANCHES: Final = "子丑寅卯辰巳午未申酉戌亥"
PILLARS: Final = ("year", "month", "day", "hour")

# --- 命盤：當地時刻（Asia/Taipei、男）與手算四柱 -------------------------------------
CHARTS: Final[dict[str, tuple[tuple[int, int, int, int, int], str]]] = {
    # 素材 §18.1。
    "demo": ((1990, 5, 15, 10, 30), "庚午 辛巳 庚辰 辛巳"),
    # 素材 §19 案例 3（晚子時進日）：日主乙，年支辰、月支寅。
    "yi-yin-month": ((2024, 2, 10, 23, 30), "甲辰 丙寅 乙巳 丙子"),
    # 2024-02-10 甲辰（40）＋61 天＝101→41 乙巳；甲年辰月戊辰；乙日巳時辛巳。
    "yi-chen-month": ((2024, 4, 11, 10, 30), "甲辰 戊辰 乙巳 辛巳"),
    # 甲辰（40）＋30 天＝70→10 甲戌；甲年卯月丁卯；甲日申時壬申。
    "jia-mao-month": ((2024, 3, 11, 15, 30), "甲辰 丁卯 甲戌 壬申"),
    # 庚辰（16）－2 天＝14 戊寅；庚年巳月辛巳；戊日申時庚申。
    "wu-si-month": ((1990, 5, 13, 15, 30), "庚午 辛巳 戊寅 庚申"),
    # ＋28 天＝44 戊申；庚年午月壬午；戊日巳時丁巳。
    "wu-wu-month": ((1990, 6, 12, 10, 30), "庚午 壬午 戊申 丁巳"),
    # ＋29 天＝45 己酉；己日巳時己巳。
    "ji-wu-month": ((1990, 6, 13, 10, 30), "庚午 壬午 己酉 己巳"),
    # ＋188 天＝204→24 戊子；庚年亥月丁亥。
    "wu-hai-month": ((1990, 11, 19, 10, 30), "庚午 丁亥 戊子 丁巳"),
    # ＋218 天＝234→54 戊午；庚年子月戊子。
    "wu-zi-month": ((1990, 12, 19, 10, 30), "庚午 戊子 戊午 丁巳"),
    # ＋87 天＝103→43 丁未；庚年申月甲申；丁日巳時乙巳。
    "wu-wei": ((1990, 8, 10, 10, 30), "庚午 甲申 丁未 乙巳"),
    # ＋155 天＝171→51 乙卯；庚年戌月丙戌；乙日申時甲申（驗陰干飛刃連動與六厄）。
    "yi-xu-month": ((1990, 10, 17, 15, 30), "庚午 丙戌 乙卯 甲申"),
}


@pytest.fixture(scope="module")
def service(calendar_service: CalendarService) -> BaziService:
    return build_bazi_service(calendar_service)


def _document(service: BaziService, chart: str, settings: Mapping[str, object]) -> Json:
    (year, month, day, hour, minute), _ = CHARTS[chart]
    result = service.chart(
        BaziChartInput(
            moment=BirthMomentInput(
                calendar="gregorian",
                gregorian_date=GregorianDateParts(year, month, day),
                time=MinuteTime(hour=hour, minute=minute),
                timezone="Asia/Taipei",
            ),
            gender="male",
            bazi_settings=settings,
        )
    )
    return json.loads(serialize_bazi_chart_result(result))


# --- 整盤比對 -----------------------------------------------------------------------


def _keyed(items: list[Json], keys: list[str]) -> Json:
    assert len(set(keys)) == len(keys), f"duplicate entries: {keys}"
    return dict(zip(keys, items, strict=True))


def _with_stable_keys(document: Json) -> Json:
    chart = document["chart"]
    shensha, relations = chart["shensha"], chart["relations"]
    hits = shensha["hits"]
    shensha["hits"] = _keyed(hits, [f"{h['code']}@{h['position']}" for h in hits])
    flags = shensha["self_seat_flags"]
    shensha["self_seat_flags"] = _keyed(
        flags,
        [
            "@".join(filter(None, (f["code"], f["basis_position"], f["source_group"])))
            for f in flags
        ],
    )
    items = relations["items"]
    relations["items"] = _keyed(
        items,
        [f"{r['type']}@{'+'.join(m['position'] for m in r['members'])}" for r in items],
    )
    return document


def _diff(before: object, after: object, path: str = "") -> Changes:
    same_leaf = type(before) is type(after) and before == after
    if isinstance(before, dict) and isinstance(after, dict):
        old, new = cast(Json, before), cast(Json, after)
        # 共同項目的次序也不能變（FR-043）。
        assert [k for k in old if k in new] == [k for k in new if k in old], path
        pairs = {k: (old.get(k, ABSENT), new.get(k, ABSENT)) for k in {**old, **new}}
    elif isinstance(before, list) and isinstance(after, list):
        rows, others = cast(list[object], before), cast(list[object], after)
        pairs = {
            str(i): (
                rows[i] if i < len(rows) else ABSENT,
                others[i] if i < len(others) else ABSENT,
            )
            for i in range(max(len(rows), len(others)))
        }
    else:
        return {} if same_leaf else {path: (before, after)}
    return {
        changed: values
        for key, (old_item, new_item) in pairs.items()
        for changed, values in _diff(old_item, new_item, f"{path}/{key}").items()
    }


def _at(prefix: str, changes: Changes) -> Changes:
    return {f"{prefix}/{path}": values for path, values in changes.items()}


# --- 藏干順序：書本版（US7 #4；素材 §4.1） --------------------------------------------

# §4.1 各支藏干數；每筆的規則代碼都換成書本版（data-model §2.27，十二支一律）。
HIDDEN_COUNT: Final = dict(
    zip(BRANCHES, (1, 3, 3, 1, 3, 3, 2, 3, 3, 1, 3, 2), strict=True)
)
BRANCH_CODES: Final = dict(
    zip(
        BRANCHES,
        "ZI CHOU YIN MAO CHEN SI WU WEI SHEN YOU XU HAI".split(),
        strict=True,
    )
)


def _book_hidden(branch: str) -> Changes:
    """一支的藏干列表。只有巳換序：庚（比肩、金）與戊（偏印、土）對調，日主庚。"""
    code = BRANCH_CODES[branch]
    changes: Changes = {
        f"{i}/rule_code": (f"HIDDEN_STEMS_SOFTWARE_{code}", f"HIDDEN_STEMS_BOOK_{code}")
        for i in range(HIDDEN_COUNT[branch])
    }
    if branch == "巳":
        changes |= {
            "1/stem": (6, 4),
            "1/element": (3, 2),
            "1/ten_god": ("bijian", "pianyin"),
            "2/stem": (4, 6),
            "2/element": (2, 3),
            "2/ten_god": ("pianyin", "bijian"),
        }
    return changes


# 巳中庚由中氣 0.5 降為餘氣 0.3，戊由餘氣 0.3 升為中氣 0.5；兩者都不是本氣，根仍為弱根。
_GENG_DOWN: Final[Changes] = {
    "qi_position": ("zhongqi", "yuqi"),
    "weight": (0.5, 0.3),
}
_WU_UP: Final[Changes] = {"qi_position": ("yuqi", "zhongqi"), "weight": (0.3, 0.5)}


def _book_yinbi_roots(prefix: str) -> Changes:
    """原始印比透根：只有金（年庚、月辛、時辛）透，根為月、時巳中庚，0.5×2→0.3×2。"""
    return {
        f"{prefix}/root_weight": (1.0, 0.6),
        **_at(f"{prefix}/root_items/0", _GENG_DOWN),
        **_at(f"{prefix}/root_items/1", _GENG_DOWN),
    }


# §18.1 順行 10 步的地支（素材 §18.5）；流年 1990 庚午至 2097 丁巳，地支逐年進一。
DEMO_STEP_BRANCHES: Final = "午未申酉戌亥子丑寅卯"
DEMO_LIUNIAN_BRANCHES: Final = ("午未申酉戌亥子丑寅卯辰巳" * 9)[:108]

_CONG: Final = "/chart/geju/cong_evaluations/0"
BOOK_CHANGES: Final[Changes] = {
    # 四柱藏干。
    **{
        path: values
        for position, branch in zip(PILLARS, "午巳辰巳", strict=True)
        for path, values in _at(
            f"/chart/pillars/{position}/hidden_stems", _book_hidden(branch)
        ).items()
    },
    # 通根與十神計數共用 w（FR-009）。十神次序：比肩 0、劫財 1、偏印 8、正印 9；
    # 金根為月、時的庚，土根依序為年己、月戊、日戊、時戊。
    **_at("/chart/day_master_roots/roots/0", _GENG_DOWN),
    **_at("/chart/day_master_roots/roots/1", _GENG_DOWN),
    # US7 #4：比肩 1＋0.3×2＝1.6；偏印 1.0＋0.5×2＝2.0。
    "/chart/ten_god_counts/items/0/weighted": (2.0, 1.6),
    "/chart/ten_god_counts/items/8/weighted": (1.6, 2.0),
    **_at("/chart/ten_god_counts/items/0/roots/0", _GENG_DOWN),
    **_at("/chart/ten_god_counts/items/0/roots/1", _GENG_DOWN),
    **_at("/chart/ten_god_counts/items/1/roots/0", _GENG_DOWN),
    **_at("/chart/ten_god_counts/items/1/roots/1", _GENG_DOWN),
    **_at("/chart/ten_god_counts/items/8/roots/1", _WU_UP),
    **_at("/chart/ten_god_counts/items/8/roots/3", _WU_UP),
    **_at("/chart/ten_god_counts/items/9/roots/1", _WU_UP),
    **_at("/chart/ten_god_counts/items/9/roots/3", _WU_UP),
    # US7 #4：土 5＋7.5＋10＋5＝27.5，金 40＋4.5＋3＝47.5；總分 118 不變。
    # 27.5／118＝23.305…%，47.5／118＝40.254…%。
    "/chart/five_element_distribution/elements/2/score": (22.5, 27.5),
    "/chart/five_element_distribution/elements/2/percent": (19.1, 23.3),
    "/chart/five_element_distribution/elements/2/numerator": (450, 550),
    "/chart/five_element_distribution/elements/3/score": (52.5, 47.5),
    "/chart/five_element_distribution/elements/3/percent": (44.5, 40.3),
    "/chart/five_element_distribution/elements/3/numerator": (1050, 950),
    # 從格閘門的證據（FR-027：F、E、印比透根一律用 FR-009 的 w）。F 的明細依柱位、
    # 再依藏干次序：年己、日戊、時巳兩筆對調，合計 0.5＋1.0＋0.8 不變；E 不乘月令倍率：
    # 土 0.5＋0.5＋1.0＋0.5＝2.5，金 4 干＋0.3×2＝4.6。扶助占比（土＋金）不變。
    f"{_CONG}/evidence_values/f/items/2/stem": (6, 4),
    f"{_CONG}/evidence_values/f/items/3/stem": (4, 6),
    f"{_CONG}/evidence_values/e/2/value": (2.1, 2.5),
    f"{_CONG}/evidence_values/e/2/hidden_weight": (2.1, 2.5),
    f"{_CONG}/evidence_values/e/3/value": (5.0, 4.6),
    f"{_CONG}/evidence_values/e/3/hidden_weight": (1.0, 0.6),
    **_book_yinbi_roots(f"{_CONG}/evidence_values/raw_yinbi_roots/0"),
    **_book_yinbi_roots(f"{_CONG}/evidence_values/effective_yinbi_roots/roots/0"),
    f"{_CONG}/gates/d/values/max_root_weight": (1.0, 0.6),
    # 大運、流年的地支藏干查同一張表（FR-032、FR-034）。
    **{
        path: values
        for step, branch in enumerate(DEMO_STEP_BRANCHES)
        for path, values in _at(
            f"/chart/dayun/steps/{step}/hidden_stems", _book_hidden(branch)
        ).items()
    },
    **{
        path: values
        for index, branch in enumerate(DEMO_LIUNIAN_BRANCHES)
        for path, values in _at(
            f"/chart/liunian/{index}/hidden_stem_ten_gods", _book_hidden(branch)
        ).items()
    },
}


# --- 土的長生：水土同宮（US7 #5；素材 §9） --------------------------------------------


def _water_earth(stages: str, own: str = "= = = =") -> Changes:
    """各柱長生證據改標水土同宮；`stages` 為年月日時的「前>後」，`=` 表示不變。

    `own` 是自坐（FR-080），寫法相同：只有天干為戊、己的柱會變，值照素材 §9。
    """
    changes: Changes = {}
    for position, stage in zip(PILLARS, stages.split(), strict=True):
        pillar = f"/chart/pillars/{position}"
        evidence = f"{pillar}/growth_stage_evidence"
        changes[f"{evidence}/rule_code"] = (
            "GROWTH_STAGE_FIRE_EARTH",
            "GROWTH_STAGE_WATER_EARTH",
        )
        changes[f"{evidence}/values/earth_growth"] = ("fire_earth", "water_earth")
        if stage != "=":
            before, after = stage.split(">")
            changes[f"{pillar}/growth_stage"] = (before, after)
    for position, stage in zip(PILLARS, own.split(), strict=True):
        if stage != "=":
            before, after = stage.split(">")
            changes[f"/chart/pillars/{position}/own_growth_stage"] = (before, after)
    return changes


# --- 起運折算法：時辰法（US7 #6；素材 §15.2、FR-029、FR-030） ------------------


def _shichen_changes() -> Changes:
    """§18.1 男、順行至 1990 芒種（`solar_terms.csv` 1990-06-05T22:46Z）。

    S＝21 天 20 小時 16 分＝1,887,360 秒。分鐘法 31,456 分：7 年（30,240）、3 個月
    （1,080）、11 天（132）、餘 4 分＝8 小時。時辰法 S // 7200＝262，折 2,620 天＝
    7 年 3 個月 10 天，餘秒捨去，小時為 0。交運：1990-05-15 10:30 加 7 年 3 個月＝
    1997-08-15 10:30；分鐘法再加 11 天 8 小時＝08-26 18:30，時辰法再加 10 天＝
    08-25 10:30，都捨去分鐘。第 k 步加 10(k−1) 年，結束界加 100 年。年份、虛歲與
    換運年都不變；對外分鐘差 S // 60 仍為 31,456。
    """
    changes: Changes = {
        "/chart/dayun/qiyun/conversion": ("minute", "shichen"),
        "/chart/dayun/qiyun/evidence/rule_code": ("QIYUN_MINUTE", "QIYUN_SHICHEN"),
        "/chart/dayun/qiyun/evidence/values/conversion": ("minute", "shichen"),
    }

    def at_year(year: int) -> tuple[object, object]:
        return (f"{year}-08-26T18:00:00", f"{year}-08-25T10:00:00")

    for bound in ("earliest", "latest"):
        changes |= {
            f"/chart/dayun/qiyun/interval/{bound}/days": (11, 10),
            f"/chart/dayun/qiyun/interval/{bound}/hours": (8, 0),
            f"/chart/dayun/qiyun/age_label/{bound}/days": (11, 10),
            f"/chart/dayun/qiyun/first_jiaoyun/{bound}": at_year(1997),
            f"/chart/dayun/childhood/real_age/end/{bound}/days": (11, 10),
            f"/chart/dayun/childhood/end/{bound}": at_year(1997),
            f"/chart/dayun/end_boundary/{bound}": at_year(2097),
        }
        for index in range(10):
            step = f"/chart/dayun/steps/{index}"
            changes |= {
                f"{step}/real_age/start/{bound}/days": (11, 10),
                f"{step}/real_age/end/{bound}/days": (11, 10),
                f"{step}/jiaoyun/{bound}": at_year(1997 + 10 * index),
            }
    # 流年清單自 1990 年起。換運年 1997、2007…2087 分兩段；2097 年只剩結束界之前一段。
    for year in range(1997, 2088, 10):
        entry = f"/chart/liunian/{year - 1990}/segments"
        changes |= {f"{entry}/0/end": at_year(year), f"{entry}/1/start": at_year(year)}
    changes["/chart/liunian/107/segments/0/end"] = at_year(2097)
    return changes


# --- 神煞 ---------------------------------------------------------------------------

_HITS: Final = "/chart/shensha/hits"
_FLAGS: Final = "/chart/shensha/self_seat_flags"


def _branch_target(*branches: int) -> Json:
    return {"stems": [], "branches": list(branches), "ganzhi_indices": []}


def _hit(
    code: str,
    basis: str,
    basis_position: str,
    position: str,
    target: Json,
    **overrides: object,
) -> Json:
    """一筆命中的完整 JSON（data-model §2.15）；`overrides` 寫出非預設的欄位。"""
    return {
        "code": code,
        "set": "core",
        "basis": basis,
        "basis_position": basis_position,
        "source_groups": [],
        "year_day_both": False,
        "method_version": None,
        "target": target,
        "position": position,
        "grounds": [{"basis": basis, "target": target}],
        "is_self_seat": False,
        "is_day_stem_hit": False,
        "note_codes": [],
        "rule_code": f"SHENSHA_{code.upper()}",
        **overrides,
    }


def _sanhe_hit(code: str, group: str, position: str, branch: int) -> Json:
    """三合系只被一組（`year` 或 `day`）查到的命中。"""
    return _hit(
        code,
        f"{group}_branch",
        group,
        position,
        _branch_target(branch),
        source_groups=[f"{group}_branch_group"],
    )


def _sanhe_flag(code: str, group: str) -> Json:
    return {
        "code": code,
        "set": "core",
        "basis_position": group,
        "source_group": f"{group}_branch_group",
        "method_version": None,
        "rule_code": f"SHENSHA_{code.upper()}",
    }


def _yangren_hit(position: str, branch: int, variant: str) -> Json:
    return _hit(
        "yangren",
        "day_stem",
        "day",
        position,
        _branch_target(branch),
        rule_code=f"SHENSHA_YANGREN_{variant}",
    )


def _feiren_hit(position: str, branch: int, variant: str) -> Json:
    return _hit(
        "feiren",
        "day_stem",
        "day",
        position,
        _branch_target(branch),
        set="extended",
        rule_code=f"SHENSHA_FEIREN_{variant}",
    )


def _stem_target(*stems: int) -> Json:
    return {"stems": list(stems), "branches": [], "ganzhi_indices": []}


def _sanhe_extended_hit(code: str, group: str, position: str, branch: int) -> Json:
    return _hit(
        code,
        f"{group}_branch",
        group,
        position,
        _branch_target(branch),
        set="extended",
        source_groups=[f"{group}_branch_group"],
    )


# 素材 §11.1：乙祿前一位辰（4）、帝旺寅（2）、僅陽干無刃。
_YI_YEAR_CHEN: Final = _yangren_hit("year", 4, "LU_NEXT")
_YI_MONTH_CHEN: Final = _yangren_hit("month", 4, "LU_NEXT")


def _both_groups_to_year(hit: str, branch: int) -> Changes:
    """「年日同見」的一筆改為只由年支組查得：基準本來就列年支，只少日支組的依據。"""
    ground = {"basis": "day_branch", "target": _branch_target(branch)}
    return _at(
        f"{_HITS}/{hit}",
        {
            "source_groups/1": ("day_branch_group", ABSENT),
            "year_day_both": (True, False),
            "grounds/1": (ground, ABSENT),
        },
    )


def _both_groups_to_day(hit: str, branch: int) -> Changes:
    """「年日同見」的一筆改為只由日支組查得：基準與第一依據由年支改為日支。"""
    return {
        **_both_groups_to_year(hit, branch),
        **_at(
            f"{_HITS}/{hit}",
            {
                "basis": ("year_branch", "day_branch"),
                "basis_position": ("year", "day"),
                "source_groups/0": ("year_branch_group", "day_branch_group"),
                "grounds/0/basis": ("year_branch", "day_branch"),
            },
        ),
    }


def _xuetang_hit(position: str) -> Json:
    """素材 §11.4 子平本：庚長生在巳。"""
    return _hit(
        "xuetang",
        "day_stem",
        "day",
        position,
        _branch_target(5),
        set="extended",
        method_version="ziping",
        rule_code="SHENSHA_XUETANG_ZIPING",
    )


def _ziping_to_whole_pillar(position: str) -> Changes:
    """目標由巳支（5）改為辛巳整柱（17）。"""
    return _at(
        f"{_HITS}/xuetang@{position}",
        {
            "target/branches/0": (5, ABSENT),
            "target/ganzhi_indices/0": (ABSENT, 17),
            "grounds/0/target/branches/0": (5, ABSENT),
            "grounds/0/target/ganzhi_indices/0": (ABSENT, 17),
            "method_version": ("ziping", "whole_pillar"),
            "rule_code": ("SHENSHA_XUETANG_ZIPING", "SHENSHA_XUETANG_WHOLE_PILLAR"),
        },
    )


_DAY_CHEN: Final = _branch_target(4)
# 素材 §11.4 年支版：午 → 辰。
_XUEREN_YEAR_HIT: Final = _hit(
    "xueren",
    "year_branch",
    "year",
    "day",
    _DAY_CHEN,
    set="extended",
    method_version="year_branch_xingxue",
    note_codes=["XUEREN_XINGXUE_DAQUAN_VOL3"],
    rule_code="SHENSHA_XUEREN_YEAR_BRANCH_XINGXUE",
)
_TONGZI_NAYIN: Final = {"basis": "year_nayin", "target": _branch_target(4, 5)}
_TONGZI_SEASON: Final = {"basis": "month_season", "target": _branch_target(3, 7, 4)}


# --- 案例表 -------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Case:
    """`base` 是對照盤的設定（空為全部預設），只再改 `setting` 一項。"""

    case_id: str
    chart: str
    setting: str
    default: str
    value: str
    changes: Changes
    base: tuple[tuple[str, str], ...] = ()


_CORE: Final = (("shensha_set", "core"),)

CASES: Final = (
    # US7 #2：日主乙。月支寅是乙的帝旺，仍為月劫格（見 `MONTH_ORDERS`）。
    Case(
        "yangren-diwang-yi",
        "yi-yin-month",
        "yangren_method",
        "lu_next",
        "diwang",
        {
            f"{_HITS}/yangren@year": (_YI_YEAR_CHEN, ABSENT),
            f"{_HITS}/yangren@month": (ABSENT, _yangren_hit("month", 2, "DIWANG")),
        },
    ),
    Case(
        "yangren-yang-stem-only-yi",
        "yi-yin-month",
        "yangren_method",
        "lu_next",
        "yang_stem_only",
        {f"{_HITS}/yangren@year": (_YI_YEAR_CHEN, ABSENT)},
    ),
    # 第十九輪（US7 #2）：陰干飛刃隨羊刃取法連動（乙：祿前戌、帝旺申、僅陽干無飛刃）。
    Case(
        "feiren-diwang-yi",
        "yi-xu-month",
        "yangren_method",
        "lu_next",
        "diwang",
        {
            f"{_HITS}/feiren@month": (_feiren_hit("month", 10, "LU_NEXT"), ABSENT),
            f"{_HITS}/feiren@hour": (ABSENT, _feiren_hit("hour", 8, "DIWANG")),
        },
    ),
    Case(
        "feiren-yang-stem-only-yi",
        "yi-xu-month",
        "yangren_method",
        "lu_next",
        "yang_stem_only",
        {f"{_HITS}/feiren@month": (_feiren_hit("month", 10, "LU_NEXT"), ABSENT)},
    ),
    # 陽干戊（wu-hai-month）：年支午中羊刃、日支子中飛刃，三法僅規則代碼改變。
    *(
        Case(
            f"yangren-feiren-{value}-wu",
            "wu-hai-month",
            "yangren_method",
            "lu_next",
            value,
            {
                f"{_HITS}/yangren@year/rule_code": (
                    "SHENSHA_YANGREN_LU_NEXT",
                    f"SHENSHA_YANGREN_{value.upper()}",
                ),
                f"{_HITS}/feiren@day/rule_code": (
                    "SHENSHA_FEIREN_LU_NEXT",
                    f"SHENSHA_FEIREN_{value.upper()}",
                ),
            },
        )
        for value in ("diwang", "yang_stem_only")
    ),
    # 月支辰恰為乙的祿前一位，三種取法都不立月刃格；本盤無寅，帝旺說也無命中。
    *(
        Case(
            f"yangren-{value}-yi-chen-month",
            "yi-chen-month",
            "yangren_method",
            "lu_next",
            value,
            {
                f"{_HITS}/yangren@year": (_YI_YEAR_CHEN, ABSENT),
                f"{_HITS}/yangren@month": (_YI_MONTH_CHEN, ABSENT),
            },
        )
        for value in ("diwang", "yang_stem_only")
    ),
    # 陽干甲：三種取法目標都是卯，只有標示取法的規則代碼改變；月刃格不變。
    *(
        Case(
            f"yangren-{value}-jia",
            "jia-mao-month",
            "yangren_method",
            "lu_next",
            value,
            {
                f"{_HITS}/yangren@month/rule_code": (
                    "SHENSHA_YANGREN_LU_NEXT",
                    f"SHENSHA_YANGREN_{value.upper()}",
                )
            },
        )
        for value in ("diwang", "yang_stem_only")
    ),
    # US7 #3：將星（年支組，年支午）與華蓋（日支組，日支辰）；旗標照常輸出（FR-019）。
    Case(
        "self-seat-include-demo",
        "demo",
        "shensha_self_seat",
        "exclude_with_flag",
        "include",
        {
            f"{_HITS}/jiangxing@year": (
                ABSENT,
                {**_sanhe_hit("jiangxing", "year", "year", 6), "is_self_seat": True},
            ),
            f"{_HITS}/huagai@day": (
                ABSENT,
                {**_sanhe_hit("huagai", "day", "day", 4), "is_self_seat": True},
            ),
        },
    ),
    # 年午、日寅同屬寅午戌：將星午在年柱，預設只由日支組查到；計入自坐後兩組合併為一筆
    # （data-model §2.15）。
    Case(
        "self-seat-include-merges-both-groups",
        "wu-si-month",
        "shensha_self_seat",
        "exclude_with_flag",
        "include",
        _at(
            f"{_HITS}/jiangxing@year",
            {
                "basis": ("day_branch", "year_branch"),
                "basis_position": ("day", "year"),
                "source_groups/0": ("day_branch_group", "year_branch_group"),
                "source_groups/1": (ABSENT, "day_branch_group"),
                "year_day_both": (False, True),
                "grounds/0/basis": ("day_branch", "year_branch"),
                "grounds/1": (
                    ABSENT,
                    {"basis": "day_branch", "target": _branch_target(6)},
                ),
                "is_self_seat": (False, True),
            },
        ),
    ),
    # US7 #4。
    Case(
        "hidden-stem-book",
        "demo",
        "hidden_stem_order",
        "software",
        "book",
        BOOK_CHANGES,
    ),
    # US7 #5：日主庚不受影響，只有證據標示口徑。
    Case(
        "water-earth-geng",
        "demo",
        "earth_growth",
        "fire_earth",
        "water_earth",
        _water_earth("= = = ="),
    ),
    # 戊：寅長生→病、申病→長生、巳臨官→絕、午帝旺→胎。戊日巳月仍為建祿格。
    # 日柱戊寅自坐同隨土長生切換。
    Case(
        "water-earth-wu-si-month",
        "wu-si-month",
        "earth_growth",
        "fire_earth",
        "water_earth",
        _water_earth(
            "diwang>tai linguan>jue changsheng>bing bing>changsheng",
            own="= = changsheng>bing =",
        ),
    ),
    # 戊日午月仍為月刃格；日柱戊申自坐同步切換。
    Case(
        "water-earth-wu-wu-month",
        "wu-wu-month",
        "earth_growth",
        "fire_earth",
        "water_earth",
        _water_earth(
            "diwang>tai diwang>tai bing>changsheng linguan>jue",
            own="= = bing>changsheng =",
        ),
    ),
    # 己：午臨官→絕、酉長生→病、巳帝旺→胎。己日午月仍為建祿格；日時柱自坐切換。
    Case(
        "water-earth-ji-wu-month",
        "ji-wu-month",
        "earth_growth",
        "fire_earth",
        "water_earth",
        _water_earth(
            "linguan>jue linguan>jue changsheng>bing diwang>tai",
            own="= = changsheng>bing diwang>tai",
        ),
    ),
    # 反向：水土同宮下戊的臨官在亥、帝旺在子，亥月、子月仍不成建祿、月刃。
    Case(
        "water-earth-wu-hai-month",
        "wu-hai-month",
        "earth_growth",
        "fire_earth",
        "water_earth",
        _water_earth(
            "diwang>tai jue>linguan tai>diwang linguan>jue",
            own="= = tai>diwang =",
        ),
    ),
    Case(
        "water-earth-wu-zi-month",
        "wu-zi-month",
        "earth_growth",
        "fire_earth",
        "water_earth",
        _water_earth(
            "diwang>tai tai>diwang diwang>tai linguan>jue",
            own="= tai>diwang diwang>tai =",
        ),
    ),
    # US7 #6。
    Case(
        "qiyun-shichen",
        "demo",
        "qiyun_conversion",
        "minute",
        "shichen",
        _shichen_changes(),
    ),
    # FR-031：滿 21 天，21／3＝7 餘 0，再加一為虛歲 8。
    Case(
        "qiyun-display-shorthand",
        "demo",
        "qiyun_display",
        "exact_with_virtual_age",
        "with_whole_year_shorthand",
        {
            "/chart/dayun/qiyun/shorthand_label": (
                None,
                {
                    "years": {"earliest": 8, "latest": 8, "is_unique": True},
                    "note_code": "WHOLE_YEAR_SHORTHAND",
                },
            )
        },
    ),
    # US7 #7：§18.1 劫煞、災煞只由日支辰查得，亡神只由年支午查得（US2 #1、#9）。
    Case(
        "sanhe-year-only-demo",
        "demo",
        "sanhe_shensha_basis",
        "year_and_day",
        "year_only",
        {
            f"{_HITS}/jiesha@month": (_sanhe_hit("jiesha", "day", "month", 5), ABSENT),
            f"{_HITS}/jiesha@hour": (_sanhe_hit("jiesha", "day", "hour", 5), ABSENT),
            f"{_HITS}/zaisha@year": (
                _sanhe_extended_hit("zaisha", "day", "year", 6),
                ABSENT,
            ),
            f"{_FLAGS}/huagai@day@day_branch_group": (
                _sanhe_flag("huagai", "day"),
                ABSENT,
            ),
        },
    ),
    Case(
        "sanhe-day-only-demo",
        "demo",
        "sanhe_shensha_basis",
        "year_and_day",
        "day_only",
        {
            f"{_HITS}/wangshen@month": (
                _sanhe_hit("wangshen", "year", "month", 5),
                ABSENT,
            ),
            f"{_HITS}/wangshen@hour": (
                _sanhe_hit("wangshen", "year", "hour", 5),
                ABSENT,
            ),
            f"{_FLAGS}/jiangxing@year@year_branch_group": (
                _sanhe_flag("jiangxing", "year"),
                ABSENT,
            ),
        },
    ),
    # 年午、日寅同組：驛馬申在時、亡神巳在月為「年日同見」；將星午在年柱，對年支組是
    # 自坐，對日支組是命中。
    Case(
        "sanhe-year-only-both-groups",
        "wu-si-month",
        "sanhe_shensha_basis",
        "year_and_day",
        "year_only",
        {
            **_both_groups_to_year("yima@hour", 8),
            **_both_groups_to_year("wangshen@month", 5),
            f"{_HITS}/jiangxing@year": (
                _sanhe_hit("jiangxing", "day", "year", 6),
                ABSENT,
            ),
        },
    ),
    Case(
        "sanhe-day-only-both-groups",
        "wu-si-month",
        "sanhe_shensha_basis",
        "year_and_day",
        "day_only",
        {
            **_both_groups_to_day("yima@hour", 8),
            **_both_groups_to_day("wangshen@month", 5),
            f"{_FLAGS}/jiangxing@year@year_branch_group": (
                _sanhe_flag("jiangxing", "year"),
                ABSENT,
            ),
        },
    ),
    # 第十九輪（US7 #7）：六厄依三合系基準，yi-xu-month 日支卯（亥卯未）查六厄午在年柱。
    Case(
        "sanhe-year-only-drops-liue",
        "yi-xu-month",
        "sanhe_shensha_basis",
        "year_and_day",
        "year_only",
        {
            f"{_HITS}/jiesha@hour": (_sanhe_hit("jiesha", "day", "hour", 8), ABSENT),
            f"{_HITS}/liue@year": (
                _sanhe_extended_hit("liue", "day", "year", 6),
                ABSENT,
            ),
            f"{_FLAGS}/jiangxing@day@day_branch_group": (
                _sanhe_flag("jiangxing", "day"),
                ABSENT,
            ),
        },
    ),
    # 素材 §10.2 午未「預設土，另說火」。同盤的巳申六合（水）、乙庚合（金）、巳午未三會
    # （火）都不變，大運與流年的午未合事件也不變。
    Case(
        "wu-wei-fire",
        "wu-wei",
        "wu_wei_combination",
        "earth",
        "fire",
        {
            "/chart/relations/items/BRANCH_SIX_COMBINATION@year+day"
            "/transform_element_candidate": (2, 1)
        },
    ),
    # US7 #11：卯月見申；巳月（§18.1）兩種設定相同。
    Case(
        "tiande-not-taken-mao-month",
        "jia-mao-month",
        "tiande_zhongyue",
        "swap_branch",
        "not_taken",
        {
            f"{_HITS}/tiande_guiren@hour": (
                _hit(
                    "tiande_guiren",
                    "month_branch",
                    "month",
                    "hour",
                    _branch_target(8),
                    rule_code="SHENSHA_TIANDE_GUIREN_SWAP_BRANCH",
                ),
                ABSENT,
            )
        },
    ),
    Case(
        "tiande-not-taken-si-month",
        "demo",
        "tiande_zhongyue",
        "swap_branch",
        "not_taken",
        {},
    ),
    # US2 #9（第十九輪預設改為擴充集，第二十二輪起多一筆血刃，第二十四輪起多一筆災煞）：
    # 切回核心集時移除全部 12 筆擴充命中，核心集不變。
    Case(
        "shensha-core",
        "demo",
        "shensha_set",
        "extended",
        "core",
        {
            "/chart/shensha/set": ("extended", "core"),
            f"{_HITS}/xuetang@month": (_xuetang_hit("month"), ABSENT),
            f"{_HITS}/xuetang@hour": (_xuetang_hit("hour"), ABSENT),
            f"{_HITS}/shie_dabai@day": (
                _hit(
                    "shie_dabai",
                    "day_pillar",
                    "day",
                    "day",
                    {"stems": [], "branches": [], "ganzhi_indices": [16]},
                    set="extended",
                ),
                ABSENT,
            ),
            f"{_HITS}/liuxia@day": (
                _hit("liuxia", "day_stem", "day", "day", _DAY_CHEN, set="extended"),
                ABSENT,
            ),
            f"{_HITS}/xueren@day": (_XUEREN_YEAR_HIT, ABSENT),
            f"{_HITS}/diaoke@day": (
                _hit("diaoke", "year_branch", "year", "day", _DAY_CHEN, set="extended"),
                ABSENT,
            ),
            f"{_HITS}/fuxing_guiren@year": (
                _hit(
                    "fuxing_guiren",
                    "year_stem",
                    "year",
                    "year",
                    _branch_target(6),
                    set="extended",
                    source_groups=["year_stem_group", "day_stem_group"],
                    year_day_both=True,
                    grounds=[
                        {"basis": "year_stem", "target": _branch_target(6)},
                        {"basis": "day_stem", "target": _branch_target(6)},
                    ],
                ),
                ABSENT,
            ),
            **{
                f"{_HITS}/dexiu_guiren@{pos}": (
                    _hit(
                        "dexiu_guiren",
                        "month_branch",
                        "month",
                        pos,
                        _stem_target(6, 7, 1),
                        set="extended",
                    ),
                    ABSENT,
                )
                for pos in PILLARS
            },
            f"{_HITS}/zaisha@year": (
                _sanhe_extended_hit("zaisha", "day", "year", 6),
                ABSENT,
            ),
        },
    ),
    # US2 #11：整柱本查辛巳；納音本路旁土查戊申，不成立（預設已是擴充集）。
    Case(
        "xuetang-whole-pillar",
        "demo",
        "xuetang_method",
        "ziping",
        "whole_pillar",
        {**_ziping_to_whole_pillar("month"), **_ziping_to_whole_pillar("hour")},
    ),
    Case(
        "xuetang-nayin",
        "demo",
        "xuetang_method",
        "ziping",
        "nayin",
        {
            f"{_HITS}/xuetang@month": (_xuetang_hit("month"), ABSENT),
            f"{_HITS}/xuetang@hour": (_xuetang_hit("hour"), ABSENT),
        },
    ),
    # US2 #10：日支辰兩個依據合併，時支巳只有年納音。
    Case(
        "tongzi-on",
        "demo",
        "tongzi_sha",
        "off",
        "on",
        {
            f"{_HITS}/tongzi_sha@day": (
                ABSENT,
                _hit(
                    "tongzi_sha",
                    "month_season",
                    "month",
                    "day",
                    _branch_target(3, 7, 4),
                    set="extended",
                    grounds=[_TONGZI_SEASON, _TONGZI_NAYIN],
                    note_codes=["TONGZI_FOLK_NO_CLASSICAL_SOURCE"],
                ),
            ),
            f"{_HITS}/tongzi_sha@hour": (
                ABSENT,
                _hit(
                    "tongzi_sha",
                    "year_nayin",
                    "year",
                    "hour",
                    _branch_target(4, 5),
                    set="extended",
                    note_codes=["TONGZI_FOLK_NO_CLASSICAL_SOURCE"],
                ),
            ),
        },
    ),
    # US2 #13（第二十二輪預設改為年支版）：年支版午查辰；通行版巳月查申，沒有命中。
    Case(
        "xueren-month-branch",
        "demo",
        "xueren_method",
        "year_branch_xingxue",
        "month_branch_common",
        {f"{_HITS}/xueren@day": (_XUEREN_YEAR_HIT, ABSENT)},
    ),
    # FR-040「設定只在相關時作用」：核心集下照常記錄，不產生任何輸出。
    *(
        Case(
            f"{setting}-{value}-without-extended",
            "demo",
            setting,
            default,
            value,
            {},
            base=_CORE,
        )
        for setting, default, value in (
            ("xuetang_method", "ziping", "whole_pillar"),
            ("xuetang_method", "ziping", "nayin"),
            ("tongzi_sha", "off", "on"),
            ("xueren_method", "year_branch_xingxue", "month_branch_common"),
        )
    ),
)


@pytest.mark.parametrize("case", CASES, ids=lambda c: c.case_id)
def test_setting_changes_exactly_the_listed_fields(
    service: BaziService, case: Case
) -> None:
    base = dict(case.base)
    before = _document(service, case.chart, base)
    after = _document(service, case.chart, {**base, case.setting: case.value})
    actual = _diff(_with_stable_keys(before), _with_stable_keys(after))

    # FR-041：版本摘要改變；採用設定只有這一項反映新值。
    old_code, new_code = cast(tuple[str, str], actual.pop(SUMMARY_PATH))
    assert old_code != new_code
    assert re.fullmatch(r"[0-9a-f]{64}", new_code)
    assert actual == {
        f"/meta/settings_applied/{case.setting}": (case.default, case.value),
        **case.changes,
    }


def test_cases_cover_every_alternative_value() -> None:
    """data-model §1.18：13 項可切換設定的全部非預設值（字面量）。"""
    assert {(case.setting, case.value) for case in CASES} == {
        ("earth_growth", "water_earth"),
        ("yangren_method", "diwang"),
        ("yangren_method", "yang_stem_only"),
        ("hidden_stem_order", "book"),
        ("shensha_self_seat", "include"),
        ("sanhe_shensha_basis", "year_only"),
        ("sanhe_shensha_basis", "day_only"),
        ("wu_wei_combination", "fire"),
        ("qiyun_conversion", "shichen"),
        ("qiyun_display", "with_whole_year_shorthand"),
        ("shensha_set", "core"),
        ("xuetang_method", "whole_pillar"),
        ("xuetang_method", "nayin"),
        ("tongzi_sha", "on"),
        ("xueren_method", "month_branch_common"),
        ("tiande_zhongyue", "not_taken"),
    }


@pytest.mark.parametrize("chart", CHARTS)
def test_chart_pillars_match_the_hand_derivation(
    service: BaziService, chart: str
) -> None:
    pillars = _document(service, chart, {})["chart"]["pillars"]
    labels = [
        STEMS[pillars[p]["ganzhi"]["stem"]] + BRANCHES[pillars[p]["ganzhi"]["branch"]]
        for p in PILLARS
    ]
    assert " ".join(labels) == CHARTS[chart][1]


# --- 建祿格、月刃格不受羊刃取法與土的長生影響（US7 #2、#5；FR-025） ----------------

# 依 FR-025 判定：祿神位甲寅、戊巳、己午；陽干羊刃位甲卯、戊午；乙寅為月劫；辰月雜氣；
# 戊日亥月本氣壬為偏財、子月癸為正財，月支藏干都不透。
MONTH_ORDERS: Final = {
    "yi-yin-month": ("named", ["yuejie_ge"]),
    "yi-chen-month": ("zaqi", ["zaqi_ge"]),
    "jia-mao-month": ("named", ["yueren_ge"]),
    "wu-si-month": ("named", ["jianlu_ge"]),
    "wu-wu-month": ("named", ["yueren_ge"]),
    "ji-wu-month": ("named", ["jianlu_ge"]),
    "wu-hai-month": ("named", ["piancai_ge"]),
    "wu-zi-month": ("named", ["zhengcai_ge"]),
}


@pytest.mark.parametrize("growth", ["fire_earth", "water_earth"])
@pytest.mark.parametrize("yangren", ["lu_next", "diwang", "yang_stem_only"])
@pytest.mark.parametrize("chart", MONTH_ORDERS)
def test_month_order_ignores_yangren_method_and_earth_growth(
    service: BaziService, chart: str, yangren: str, growth: str
) -> None:
    document = _document(
        service, chart, {"yangren_method": yangren, "earth_growth": growth}
    )
    month_order = document["chart"]["geju"]["month_order"]
    assert (month_order["kind"], month_order["names"]) == MONTH_ORDERS[chart]


# --- 比對工具自我檢查 ----------------------------------------------------------------


def test_diff_reports_changes_additions_removals_and_types() -> None:
    before: Json = {"a": [1, {"b": None}], "c": {"x": 1}, "d": True, "same": [0.5]}
    after: Json = {"a": [1, {"b": []}, 9], "c": {"y": 2}, "d": 1, "same": [0.5]}
    assert _diff(before, after) == {
        "/a/1/b": (None, []),
        "/a/2": (ABSENT, 9),
        "/c/x": (1, ABSENT),
        "/c/y": (ABSENT, 2),
        "/d": (True, 1),
    }
