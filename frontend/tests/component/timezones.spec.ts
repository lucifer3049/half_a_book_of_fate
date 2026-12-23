/**
 * 出生地時區的中文標籤與搜尋（FR-055、FR-056；專案負責人 2026-12-23 要求以中文顯示）。
 *
 * 預期值手寫：地名依 Unicode CLDR 48 `zh-Hant`（「臺」寫作「台」），國家或地區依 tzdb
 * `zone.tab`；人工調整的項目見 `src/labels/timezones.ts` 檔頭。
 */
import { describe, expect, it } from 'vitest';
import {
  ERROR_LABELS,
  findTimezone,
  searchTimezones,
  timezoneLabel,
  timezoneOptions,
} from '../../src/labels';

const SUPPORTED = Intl.supportedValuesOf('timeZone');

const zonesFound = (query: string, zones: readonly string[] = SUPPORTED): string[] =>
  searchTimezones(timezoneOptions(zones), query).map((option) => option.zone);

describe('時區中文標籤', () => {
  it.each([
    ['Asia/Taipei', '台北（台灣）'],
    ['Asia/Tokyo', '東京（日本）'],
    ['Asia/Shanghai', '上海（中國）'],
    ['Asia/Urumqi', '烏魯木齊（中國）'],
    ['Asia/Seoul', '首爾（南韓）'],
    ['Asia/Kuala_Lumpur', '吉隆坡（馬來西亞）'],
    ['Asia/Dubai', '杜拜（阿拉伯聯合大公國）'],
    ['America/New_York', '紐約（美國）'],
    ['America/Los_Angeles', '洛杉磯（美國）'],
    ['America/Indiana/Knox', '印第安那州諾克斯（美國）'],
    ['America/North_Dakota/Center', '北達科他州森特（美國）'],
    ['America/Toronto', '多倫多（加拿大）'],
    ['America/Sao_Paulo', '聖保羅（巴西）'],
    ['Australia/Sydney', '雪梨（澳洲）'],
    ['Pacific/Auckland', '奧克蘭（紐西蘭）'],
    ['Europe/London', '倫敦（英國）'],
    ['Africa/Cairo', '開羅（埃及）'],
    ['Africa/Kinshasa', '金夏沙（剛果民主共和國）'],
    ['Africa/Brazzaville', '布拉柴維爾（剛果共和國）'],
    ['Antarctica/Troll', '綽爾（南極洲）'],
  ])('%s 顯示為「%s」', (zone, label) => {
    expect(timezoneLabel(zone)).toBe(label);
  });

  it.each([
    ['Asia/Hong_Kong', '香港'],
    ['Asia/Macau', '澳門'],
    ['Asia/Singapore', '新加坡'],
    ['Indian/Cocos', '科科斯群島'],
    ['Indian/Comoro', '葛摩'],
  ])('城市與國家或地區同名時不重複：%s 顯示為「%s」', (zone, label) => {
    expect(timezoneLabel(zone)).toBe(label);
  });

  it.each([
    ['UTC', '世界協調時間'],
    ['Etc/UTC', '世界協調時間'],
    ['GMT', '格林威治標準時間'],
    ['Etc/GMT+8', '世界協調時間減 8 小時'],
    ['Etc/GMT-14', '世界協調時間加 14 小時'],
  ])('不屬於任何國家的 %s 顯示為「%s」', (zone, label) => {
    expect(timezoneLabel(zone)).toBe(label);
  });

  it.each([
    ['Asia/Calcutta', 'Asia/Kolkata', '加爾各答（印度）'],
    ['Asia/Saigon', 'Asia/Ho_Chi_Minh', '胡志明市（越南）'],
    ['Asia/Rangoon', 'Asia/Yangon', '仰光（緬甸）'],
    ['Asia/Katmandu', 'Asia/Kathmandu', '加德滿都（尼泊爾）'],
    ['Europe/Kiev', 'Europe/Kyiv', '基輔（烏克蘭）'],
    ['America/Godthab', 'America/Nuuk', '努克（格陵蘭）'],
    ['America/Buenos_Aires', 'America/Argentina/Buenos_Aires', '布宜諾斯艾利斯（阿根廷）'],
    ['Pacific/Enderbury', 'Pacific/Kanton', '坎頓島（吉里巴斯）'],
  ])('新舊拼法 %s 與 %s 同名，且清單只出現一次', (older, current, label) => {
    expect(timezoneLabel(older)).toBe(label);
    expect(timezoneLabel(current)).toBe(label);
    for (const zones of [[older], [current]]) {
      const [option] = timezoneOptions(zones);
      expect(option?.zone).toBe(zones[0]);
      expect(findTimezone(timezoneOptions(zones), older)?.zone).toBe(zones[0]);
      expect(findTimezone(timezoneOptions(zones), current)?.zone).toBe(zones[0]);
    }
    expect(timezoneOptions([older, current])).toHaveLength(1);
  });

  it('環境支援的每個時區都有中文標籤，不含拉丁字母、不含「臺」，且互不重複', () => {
    const options = timezoneOptions(SUPPORTED);
    expect(SUPPORTED.length).toBeGreaterThan(400);
    expect(options.map((option) => option.zone)).toEqual(SUPPORTED);

    const labels = options.map((option) => option.label);
    expect(labels.filter((label) => /\p{Script=Latin}|臺/u.test(label))).toEqual([]);
    expect(labels.filter((label) => !/^[^（）]+(（[^（）]+）)?$/.test(label))).toEqual([]);
    expect(labels.filter((label, index) => labels.indexOf(label) !== index)).toEqual([]);
  });

  it('表中沒有的時區退回顯示 IANA 名稱，仍可搜尋與選取', () => {
    const zones = ['Asia/Taipei', 'Mars/Olympus_Mons'];
    expect(timezoneLabel('Mars/Olympus_Mons')).toBe('Mars/Olympus_Mons');
    expect(zonesFound('olympus', zones)).toEqual(['Mars/Olympus_Mons']);
    expect(findTimezone(timezoneOptions(zones), 'Mars/Olympus_Mons')?.zone).toBe(
      'Mars/Olympus_Mons',
    );
  });
});

it('時區錯誤說明不要求使用者認得 IANA 名稱', () => {
  expect(ERROR_LABELS.CAL_TIMEZONE_INVALID.description).toBe('送出的時區不在支援的清單中。');
});

describe('時區搜尋', () => {
  it.each(['台北', '臺北', '台灣', '臺灣', 'Asia/Taipei', 'taipei', 'TAIPEI', ' 臺北（臺灣） '])(
    '「%s」只找到台北',
    (query) => {
      expect(zonesFound(query)).toEqual(['Asia/Taipei']);
    },
  );

  it('以國家或地區搜尋時列出該地所有時區', () => {
    expect(zonesFound('紐西蘭')).toEqual(['Pacific/Auckland', 'Pacific/Chatham']);
    expect(zonesFound('印尼')).toEqual([
      'Asia/Jakarta',
      'Asia/Jayapura',
      'Asia/Makassar',
      'Asia/Pontianak',
    ]);
  });

  it('空白查詢列出全部，查無結果時為空', () => {
    expect(zonesFound('  ')).toEqual(SUPPORTED);
    expect(zonesFound('不存在的地方')).toEqual([]);
  });

  it('只有完整的 IANA 名稱或中文標籤才算選取', () => {
    const options = timezoneOptions(SUPPORTED);
    expect(findTimezone(options, 'America/New_York')?.zone).toBe('America/New_York');
    expect(findTimezone(options, '紐約（美國）')?.zone).toBe('America/New_York');
    expect(findTimezone(options, '紐約')).toBeUndefined();
    expect(findTimezone(options, 'New_York')).toBeUndefined();
    expect(findTimezone(options, '')).toBeUndefined();
  });
});
