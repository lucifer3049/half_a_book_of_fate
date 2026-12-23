"""Nayin codes and elements for the sexagenary cycle (BaZi material §5.2, FR-011)."""

from hbof.bazi.domain.codes import NayinCode
from hbof.bazi.domain.models import Nayin
from hbof.calendar import GanZhi

# Pairs in sexagenary order. Elements: wood 0, fire 1, earth 2, metal 3, water 4.
_NAYIN_PAIRS = (
    Nayin(NayinCode.HAI_ZHONG_JIN, 3),
    Nayin(NayinCode.LU_ZHONG_HUO, 1),
    Nayin(NayinCode.DA_LIN_MU, 0),
    Nayin(NayinCode.LU_PANG_TU, 2),
    Nayin(NayinCode.JIAN_FENG_JIN, 3),
    Nayin(NayinCode.SHAN_TOU_HUO, 1),
    Nayin(NayinCode.JIAN_XIA_SHUI, 4),
    Nayin(NayinCode.CHENG_TOU_TU, 2),
    Nayin(NayinCode.BAI_LA_JIN, 3),
    Nayin(NayinCode.YANG_LIU_MU, 0),
    Nayin(NayinCode.QUAN_ZHONG_SHUI, 4),
    Nayin(NayinCode.WU_SHANG_TU, 2),
    Nayin(NayinCode.PI_LI_HUO, 1),
    Nayin(NayinCode.SONG_BAI_MU, 0),
    Nayin(NayinCode.CHANG_LIU_SHUI, 4),
    Nayin(NayinCode.SHA_ZHONG_JIN, 3),
    Nayin(NayinCode.SHAN_XIA_HUO, 1),
    Nayin(NayinCode.PING_DI_MU, 0),
    Nayin(NayinCode.BI_SHANG_TU, 2),
    Nayin(NayinCode.JIN_BO_JIN, 3),
    Nayin(NayinCode.FU_DENG_HUO, 1),
    Nayin(NayinCode.TIAN_HE_SHUI, 4),
    Nayin(NayinCode.DA_YI_TU, 2),
    Nayin(NayinCode.CHAI_CHUAN_JIN, 3),
    Nayin(NayinCode.SANG_ZHE_MU, 0),
    Nayin(NayinCode.DA_XI_SHUI, 4),
    Nayin(NayinCode.SHA_ZHONG_TU, 2),
    Nayin(NayinCode.TIAN_SHANG_HUO, 1),
    Nayin(NayinCode.SHI_LIU_MU, 0),
    Nayin(NayinCode.DA_HAI_SHUI, 4),
)


def nayin(ganzhi: GanZhi) -> Nayin:
    """Return the Nayin shared by a pair of consecutive cycle entries."""
    return _NAYIN_PAIRS[ganzhi.index // 2]
