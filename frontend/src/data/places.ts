/**
 * 出生地清單（tasks T216；FR-056；OD-10；research R-26；data-model §2.32）：台灣 22 縣市與 2010、
 * 2014 年合併改制前的五個縣名（別名）。只在頁面使用，選了哪一筆不送往後端。
 *
 * - 經度取自 GeoNames `TW.zip`（https://download.geonames.org/export/dump/TW.zip，
 *   2026-12-24 取得，CC BY 4.0，授權見 `frontend/THIRD_PARTY_NOTICES.md`），是縣市政府所在地那筆
 *   地名的經度，取到小數 2 位。新北市取板橋、新竹縣取竹北、雲林縣取斗六、嘉義縣取太保、澎湖縣取
 *   馬公、金門縣取金城、連江縣取南竿。`geonameId` 是該筆在 GeoNames 的編號，供日後核對。
 * - 以 OpenStreetMap 的縣市政府建物位置核對（Nominatim，2026-12-24），22 筆的差都在 0.05° 以內，
 *   最大是嘉義縣 0.039°。這裡沒有收錄 OpenStreetMap 的數值。
 */
export interface Place {
  readonly id: string;
  /** 現行縣市名，一律寫「台」。 */
  readonly name: string;
  readonly aliases: readonly string[];
  /** IANA 名稱。 */
  readonly timezone: string;
  /** 縣市代表經度，東經為正。 */
  readonly longitude: number;
  readonly geonameId: number;
}

function place(
  id: string,
  name: string,
  longitude: number,
  geonameId: number,
  aliases: readonly string[] = [],
): Place {
  return { id, name, aliases, timezone: 'Asia/Taipei', longitude, geonameId };
}

export const PLACES: readonly Place[] = [
  place('keelung', '基隆市', 121.74, 1678228),
  place('taipei', '台北市', 121.53, 1668341),
  place('new-taipei', '新北市', 121.47, 1670029, ['台北縣']),
  place('taoyuan', '桃園市', 121.3, 6696918, ['桃園縣']),
  place('hsinchu-city', '新竹市', 120.97, 1675151),
  place('hsinchu-county', '新竹縣', 121.01, 1677112),
  place('miaoli', '苗栗縣', 120.82, 1671971),
  place('taichung', '台中市', 120.68, 1668399, ['台中縣']),
  place('changhua', '彰化縣', 120.56, 1679136),
  place('nantou', '南投縣', 120.66, 1671566),
  place('yunlin', '雲林縣', 120.54, 1665196),
  place('chiayi-city', '嘉義市', 120.45, 1678836),
  place('chiayi-county', '嘉義縣', 120.33, 1668347),
  place('tainan', '台南市', 120.21, 1668355, ['台南縣']),
  place('kaohsiung', '高雄市', 120.31, 1673820, ['高雄縣']),
  place('pingtung', '屏東縣', 120.49, 1670481),
  place('yilan', '宜蘭縣', 121.75, 1674199),
  place('hualien', '花蓮縣', 121.6, 1674504),
  place('taitung', '台東縣', 121.14, 1668295),
  place('penghu', '澎湖縣', 119.59, 1672228),
  place('kinmen', '金門縣', 118.32, 1678008),
  place('lienchiang', '連江縣', 119.93, 7552914),
];

function normalize(text: string): string {
  return text.replace(/\s+/g, '').replaceAll('臺', '台');
}

function namesOf(place: Place): readonly string[] {
  return [place.name, ...place.aliases];
}

/** 名稱或別名含有 `query` 的地點；沒有輸入時列出全部。 */
export function searchPlaces(query: string): readonly Place[] {
  const text = normalize(query);
  return PLACES.filter((item) => namesOf(item).some((name) => name.includes(text)));
}

/** 名稱或別名與 `query` 完全相同的地點；只打一部分（例如「新竹」）不代選。 */
export function findPlace(query: string): Place | undefined {
  const text = normalize(query);
  return PLACES.find((item) => namesOf(item).includes(text));
}
