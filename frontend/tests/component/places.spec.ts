/**
 * T207（places）：出生地清單（FR-056；US9 #2；SC-024；research R-26）。
 *
 * 縣市名稱取自中華民國現行 22 個縣市（6 直轄市、13 縣、3 市），別名為 2010、2014 年合併改制前的
 * 五個縣名（spec FR-056）；都手寫在這裡，不由資料檔推得。經度只驗範圍（spec：118～123）與小數
 * 位數，數值的來源與核對記錄在 `src/data/places.ts` 檔頭。
 */
import { describe, expect, it } from 'vitest';
import { PLACES, findPlace, searchPlaces } from '../../src/data/places';

const NAMES = [
  ...['基隆市', '台北市', '新北市', '桃園市', '新竹市', '新竹縣', '苗栗縣', '台中市'],
  ...['彰化縣', '南投縣', '雲林縣', '嘉義市', '嘉義縣', '台南市', '高雄市', '屏東縣'],
  ...['宜蘭縣', '花蓮縣', '台東縣', '澎湖縣', '金門縣', '連江縣'],
];

function namesFor(query: string): string[] {
  return searchPlaces(query).map(({ name }) => name);
}

describe('出生地清單（T207；FR-056）', () => {
  it('22 縣市各出現一次，編號不重複', () => {
    expect(NAMES).toHaveLength(22);
    expect(PLACES.map(({ name }) => name).sort()).toEqual([...NAMES].sort());
    expect(new Set(PLACES.map(({ id }) => id)).size).toBe(22);
  });

  it.each(NAMES)('%s：完整名稱找得到，且只找到自己', (name) => {
    expect(namesFor(name)).toEqual([name]);
    expect(findPlace(name)?.name).toBe(name);
  });

  it.each([
    ['台北縣', '新北市'],
    ['桃園縣', '桃園市'],
    ['台中縣', '台中市'],
    ['台南縣', '台南市'],
    ['高雄縣', '高雄市'],
  ])('舊縣名「%s」找到%s', (alias, name) => {
    expect(namesFor(alias)).toEqual([name]);
    expect(findPlace(alias)?.name).toBe(name);
  });

  it.each([
    ['臺北市', ['台北市']],
    ['臺北縣', ['新北市']],
    ['臺中市', ['台中市']],
    ['臺中縣', ['台中市']],
    ['臺南市', ['台南市']],
    ['臺南縣', ['台南市']],
    ['臺東縣', ['台東縣']],
  ])('「%s」與「台」的寫法結果相同', (query, names) => {
    expect(namesFor(query)).toEqual(names);
  });

  it.each([
    ['新竹', ['新竹市', '新竹縣']],
    ['嘉義', ['嘉義市', '嘉義縣']],
  ])('「%s」同時列出市與縣，不代選', (query, names) => {
    expect(namesFor(query).sort()).toEqual([...names].sort());
    expect(findPlace(query)).toBeUndefined();
  });

  it('比對時略去空白', () => {
    expect(namesFor(' 臺 中 市 ')).toEqual(['台中市']);
  });

  it('清單以外的地方找不到', () => {
    expect(namesFor('東京')).toEqual([]);
  });

  it('時區都是 Asia/Taipei；經度在 118～123 之間，取到小數 2 位', () => {
    expect(PLACES).toHaveLength(22);
    for (const { name, timezone, longitude } of PLACES) {
      expect(timezone, name).toBe('Asia/Taipei');
      expect(longitude, name).toBeGreaterThan(118);
      expect(longitude, name).toBeLessThan(123);
      expect(String(longitude), name).toMatch(/^\d{3}(\.\d{1,2})?$/);
    }
  });
});
