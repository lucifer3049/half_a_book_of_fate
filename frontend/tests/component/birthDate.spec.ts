/**
 * T233（birthDate）：讀取生日文字（FR-076；SC-025；US9 #4；contracts/ui-easy-input.md §2）。
 *
 * 輸入與讀到的值逐列抄自契約 §2 的表；規則 1～5 的邊界另以手寫例子補齊。民國 n 年是西元 n＋1911 年。
 */
import { describe, expect, it } from 'vitest';
import { birthDateStatus, readBirthDate } from '../../src/components/bazi/birthDate';

const HINT = '年月日連著打就好，民國年也可以，例如 770425。';
const UNREADABLE = '這個日期讀不懂，請檢查年、月、日。';

function read(text: string) {
  const reading = readBirthDate(text);
  return reading && [reading.year, reading.month, reading.day, reading.rocYear];
}

describe('讀取規則（契約 §2 的表）', () => {
  it.each([
    ...['19880425', '1988/4/25', '1988-04-25', '1988 4 25', '1988. 4. 25', '1988年4月25日'],
    ...['1988年 4月 25日', '１９８８０４２５'],
  ])('「%s」是 1988-4-25', (text) => {
    expect(read(text)).toEqual([1988, 4, 25, null]);
  });

  it.each(['770425', '0770425', '77/4/25', '民國77年4月25日'])(
    '「%s」是 1988-4-25，註明民國 77 年',
    (text) => {
      expect(read(text)).toEqual([1988, 4, 25, 77]);
    },
  );

  it.each([
    ['1050708', [2016, 7, 8, 105]],
    ['900315', [2001, 3, 15, 90]],
    ['19880230', [1988, 2, 30, null]],
    ['西元88年4月25日', [88, 4, 25, null]],
    ['1899/12/31', [1899, 12, 31, null]],
  ])('「%s」讀到 %j', (text, expected) => {
    expect(read(text)).toEqual(expected);
  });

  it.each([
    ...['19881340', '1988425', '4/25/1988', '民國前5年1月1日', '1990年閏5月1日', '1988/4'],
    ...['民國1988年4月25日', '1990111'],
  ])('「%s」讀不出來', (text) => {
    expect(read('19880425')).not.toBeNull();
    expect(read(text)).toBeNull();
  });
});

describe('讀取規則的邊界', () => {
  it.each([
    ['全形符號與全形空白', '１９８８／４／２５　', [1988, 4, 25, null]],
    ['頭尾空白', '  19880425 ', [1988, 4, 25, null]],
    ['頓號', '1988、4、25', [1988, 4, 25, null]],
    ['相鄰的分隔符號視為一個', '1988 / 4 - 25', [1988, 4, 25, null]],
    ['寫明民國的 6 碼', '民國 770425', [1988, 4, 25, 77]],
    ['寫明西元的 8 碼', '西元19880425', [1988, 4, 25, null]],
    ['沒寫紀年的 1 年', '1/1/1', [1912, 1, 1, 1]],
    ['沒寫紀年的 189 年', '189/12/31', [2100, 12, 31, 189]],
    ['沒寫紀年的 190 年照原值', '190/1/1', [190, 1, 1, null]],
    ['7 碼的 189 年', '1891231', [2100, 12, 31, 189]],
    ['民國 189 年', '民國189年1月1日', [2100, 1, 1, 189]],
    ['4 碼年份開頭補 0', '0077/4/25', [1988, 4, 25, 77]],
    ['日 31 不檢查是否存在', '1988/4/31', [1988, 4, 31, null]],
  ])('%s：「%s」', (_, text, expected) => {
    expect(read(text)).toEqual(expected);
  });

  it.each([
    ['空白', '   '],
    ['5 碼', '19880'],
    ['9 碼', '198804251'],
    ['7 碼而年份 190', '1900101'],
    ['7 碼而年份 999', '9990101'],
    ['0 年', '0/1/1'],
    ['0 年（6 碼）', '000101'],
    ['民國 0 年', '民國0年1月1日'],
    ['民國 190 年', '民國190年1月1日'],
    ['0 月', '1988/0/25'],
    ['13 月', '1988/13/25'],
    ['0 日', '1988/4/0'],
    ['32 日', '1988/4/32'],
    ['四段', '1988/4/25/1'],
    ['年份 5 碼', '19880/4/25'],
    ['月 3 碼', '1988/004/25'],
    ['中文數字', '一九八八年4月25日'],
    ['圈圈數字', '①⑨⑧⑧/4/25'],
    ['上標數字', '19²8/4/25'],
    ['負年', '-1988/4/25'],
    ['字母', '1988/Apr/25'],
  ])('%s：「%s」讀不出來', (_, text) => {
    expect(read('19880425')).not.toBeNull();
    expect(read(text)).toBeNull();
  });
});

describe('欄位下方的文字（契約 §2）', () => {
  const TYPING = { hasPaused: false, hasLeft: false };
  const PAUSED = { hasPaused: true, hasLeft: false };
  const LEFT = { hasPaused: false, hasLeft: true };
  const SOLAR_CALENDAR = { isLunar: false, isLeapMonth: false };

  it.each([
    ['19880425', '1988 年 4 月 25 日'],
    ['77/4/25', '1988 年 4 月 25 日（民國 77 年）'],
  ])('「%s」一讀出來就顯示', (text, expected) => {
    expect(birthDateStatus(text, TYPING, SOLAR_CALENDAR)).toEqual({ isRead: true, text: expected });
  });

  it.each([
    [{ isLunar: true, isLeapMonth: false }, '農曆 1988 年 4 月 25 日（民國 77 年）'],
    [{ isLunar: true, isLeapMonth: true }, '農曆 1988 年閏 4 月 25 日（民國 77 年）'],
  ])('農曆與閏月 %j', (calendar, expected) => {
    expect(birthDateStatus('77/4/25', TYPING, calendar)).toEqual({ isRead: true, text: expected });
  });

  it.each(['200112', '0770425', '770425'])(
    '純數字 6、7 碼「%s」：還在輸入時不顯示，停下或離開才顯示',
    (text) => {
      expect(birthDateStatus(text, TYPING, SOLAR_CALENDAR)).toEqual({ isRead: false, text: HINT });
      expect(birthDateStatus(text, PAUSED, SOLAR_CALENDAR).isRead).toBe(true);
      expect(birthDateStatus(text, LEFT, SOLAR_CALENDAR).isRead).toBe(true);
    },
  );

  it.each([TYPING, PAUSED, LEFT])('空白一律是提示 %j', (when) => {
    expect(birthDateStatus(' ', when, SOLAR_CALENDAR)).toEqual({ isRead: false, text: HINT });
  });

  it.each(['1988', '1988/4', '1990111', '西瓜'])('「%s」：離開欄位才說讀不懂', (text) => {
    for (const when of [TYPING, PAUSED]) {
      expect(birthDateStatus(text, when, SOLAR_CALENDAR)).toEqual({ isRead: false, text: HINT });
    }
    expect(birthDateStatus(text, LEFT, SOLAR_CALENDAR)).toEqual({
      isRead: false,
      text: UNREADABLE,
    });
  });

  it.each(['19881340', '198804251'])('純數字 8 碼以上「%s」：立刻說讀不懂', (text) => {
    expect(birthDateStatus(text, TYPING, SOLAR_CALENDAR)).toEqual({
      isRead: false,
      text: UNREADABLE,
    });
  });
});
