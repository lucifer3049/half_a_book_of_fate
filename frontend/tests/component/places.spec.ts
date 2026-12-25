/**
 * T207（places）：出生地清單（FR-056；US9 #2；SC-024；research R-26）。
 *
 * 縣市名稱取自中華民國現行 22 個縣市（6 直轄市、13 縣、3 市），別名為 2010、2014 年合併改制前的
 * 五個縣名（spec FR-056）；都手寫在這裡，不由資料檔推得。經度只驗範圍（spec：118～123）與小數
 * 位數，數值的來源與核對記錄在 `src/data/places.ts` 檔頭。
 *
 * T236（FR-056；US9 #5；contracts/ui-easy-input.md §5）：同一個清單加上時區城市。城市名與國家名手寫，
 * 依 `timezones.spec.ts` 已核對的標籤。
 */
import { describe, expect, it } from 'vitest';
import {
  PLACES,
  findPlace,
  recognizeBirthPlace,
  searchBirthPlaces,
  searchPlaces,
} from '../../src/data/places';
import { timezoneOptions } from '../../src/labels';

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

describe('縣市與城市同一個清單（T236；FR-056；契約 §5）', () => {
  const CITIES = timezoneOptions(Intl.supportedValuesOf('timeZone'));
  const search = (query: string) => searchBirthPlaces(query, CITIES).map(({ name }) => name);
  const recognize = (query: string) => recognizeBirthPlace(query, CITIES)?.name;

  it('沒打字時只列 22 縣市', () => {
    expect(search('').sort()).toEqual([...NAMES].sort());
    expect(search('  ')).toHaveLength(22);
  });

  it.each(NAMES)('加入城市後，%s 仍唯一命中', (name) => {
    expect(search(name)).toEqual([name]);
    expect(recognize(name)).toBe(name);
  });

  it.each([
    ['台北縣', '新北市'],
    ['桃園縣', '桃園市'],
    ['臺中縣', '台中市'],
    ['臺南縣', '台南市'],
    ['高雄縣', '高雄市'],
    ['馬祖', '連江縣'],
  ])('別名「%s」仍唯一命中%s', (alias, name) => {
    expect(search(alias)).toEqual([name]);
    expect(recognize(alias)).toBe(name);
  });

  it.each(['台灣', '臺灣', 'Taiwan', 'taiwan', 'Taipei', 'Asia/Taipei', ' 台 灣 '])(
    '「%s」列出全部 22 縣市，不代選',
    (query) => {
      expect(search(query).sort()).toEqual([...NAMES].sort());
      expect(recognize(query)).toBeUndefined();
    },
  );

  it.each(['台北', '台北（台灣）', '台'])('「%s」不列出台北時區的城市項', (query) => {
    expect(search('台北')).toEqual(expect.arrayContaining(['台北市', '新北市']));
    expect(search(query)).not.toContain('台北（台灣）');
  });

  it('縣市在前，城市在後', () => {
    const found = search('金');
    expect(found[0]).toBe('金門縣');
    expect(found).toContain('金夏沙（剛果民主共和國）');
  });

  it.each([
    ['東京', '東京（日本）'],
    ['日本', '東京（日本）'],
    ['Asia/Tokyo', '東京（日本）'],
    ['tokyo', '東京（日本）'],
    ['新加坡', '新加坡'],
  ])('「%s」找得到%s', (query, name) => {
    expect(search(query)).toEqual([name]);
  });

  it.each([
    ['New York', '紐約（美國）'],
    ['newyork', '紐約（美國）'],
    ['new_york', '紐約（美國）'],
    ['los angeles', '洛杉磯（美國）'],
    ['America/Los Angeles', '洛杉磯（美國）'],
    ['hong kong', '香港'],
    ['Ho Chi Minh', '胡志明市（越南）'],
  ])('英文城市名不分空格與底線：「%s」找得到%s（CODE17-007）', (query, name) => {
    expect(search(query)).toEqual([name]);
  });

  it('城市帶時區，沒有經度', () => {
    expect(searchBirthPlaces('東京', CITIES)).toMatchObject([
      { timezone: 'Asia/Tokyo', longitude: null },
    ]);
  });

  it.each([
    ['東京', '東京（日本）'],
    ['日本', '東京（日本）'],
    ['東京（日本）', '東京（日本）'],
    ['新加坡', '新加坡'],
    ['紐約', '紐約（美國）'],
    // 恰有一個縣市符合時採用縣市，不管有沒有城市也符合。
    ['台中', '台中市'],
    ['金', '金門縣'],
  ])('離開欄位時「%s」視為%s', (query, name) => {
    expect(recognize(query)).toBe(name);
  });

  it.each([
    ['只打城市的一部分', '紐'],
    ['一個國家有好幾個城市', '美國'],
    ['好幾個縣市', '新竹'],
    ['IANA 名稱只供搜尋', 'Asia/Tokyo'],
    ['清單沒有', '大阪'],
    ['空白', ' '],
  ])('%s「%s」：不代選', (_, query) => {
    expect(recognize('東京')).toBe('東京（日本）');
    expect(recognize(query)).toBeUndefined();
  });
});
