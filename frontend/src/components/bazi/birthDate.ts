/**
 * 生日的輸入（tasks T239；FR-076；research R-29；contracts/ui-easy-input.md §2）：把使用者打的文字
 * 整理成年、月、日。只整理格式，這一天存不存在由後端判定（FR-057）。
 */
import { toHalfWidth } from './halfWidth';

export interface BirthDateReading {
  readonly year: number;
  readonly month: number;
  readonly day: number;
  /** 由民國年換算時的民國年份；照原值採用時為 null。 */
  readonly rocYear: number | null;
}

/** 欄位下方的文字；讀出來時，畫面另加「✓」。 */
export interface Reading {
  readonly isRead: boolean;
  readonly text: string;
}

type Era = '民國' | '西元' | null;

/** 民國 n 年是西元 n + 1911 年；189 年是支援範圍的最後一年（2100）。 */
const ROC_YEAR_OFFSET = 1911;
const LAST_ROC_YEAR = 189;

/** 純數字的長度 → 年份的碼數；之後各兩碼是月、日。 */
const YEAR_DIGITS: Readonly<Record<number, number>> = { 6: 2, 7: 3, 8: 4 };
const SEPARATORS = '[/\\-.、\\s年月日]+';
const SEPARATED_DATE = new RegExp(
  `^(\\d{1,4})${SEPARATORS}(\\d{1,2})${SEPARATORS}(\\d{1,2})(?:${SEPARATORS})?$`,
);

const HINT = '年月日連著打就好，民國年也可以，例如 770425。';
const UNREADABLE = '這個日期讀不懂，請檢查年、月、日。';

function splitDigits(digits: string): readonly [string, string, string] | null {
  const yearLength = YEAR_DIGITS[digits.length];
  if (yearLength === undefined) return null;
  const year = digits.slice(0, yearLength);
  // 7 碼而年份為 190～999，多半是 8 碼少打一碼。
  if (yearLength === 3 && Number(year) > LAST_ROC_YEAR) return null;
  return [year, digits.slice(yearLength, yearLength + 2), digits.slice(yearLength + 2)];
}

function splitDate(text: string): readonly [string, string, string] | null {
  if (/^\d+$/.test(text)) return splitDigits(text);
  const [, year, month, day] = SEPARATED_DATE.exec(text) ?? [];
  return year && month && day ? [year, month, day] : null;
}

/** 民國年份；應照原值採用時為 null。 */
function rocYearOf(year: number, era: Era): number | null {
  return era !== '西元' && year <= LAST_ROC_YEAR ? year : null;
}

/** 讀不出來（含空白、還沒打完）時為 null。 */
export function readBirthDate(raw: string): BirthDateReading | null {
  const text = toHalfWidth(raw).trim();
  const era = (/^(?:民國|西元)/.exec(text)?.[0] ?? null) as Era;
  const parts = splitDate(era ? text.slice(era.length).trim() : text);
  if (!parts) return null;
  const [year, month, day] = parts.map(Number) as [number, number, number];
  if (year < 1 || month < 1 || month > 12 || day < 1 || day > 31) return null;
  const rocYear = rocYearOf(year, era);
  if (era === '民國' && rocYear === null) return null;
  return { year: rocYear === null ? year : year + ROC_YEAR_OFFSET, month, day, rocYear };
}

/**
 * 純數字 6、7 碼可能是 8 碼還沒打完，停下來或離開欄位後才顯示讀到的日期；
 * 8 碼以上不會再變成讀得懂的日期，立刻說明。
 */
export function birthDateStatus(
  raw: string,
  { hasPaused, hasLeft }: { readonly hasPaused: boolean; readonly hasLeft: boolean },
  { isLunar, isLeapMonth }: { readonly isLunar: boolean; readonly isLeapMonth: boolean },
): Reading {
  const text = toHalfWidth(raw).trim();
  if (text === '') return { isRead: false, text: HINT };
  const reading = readBirthDate(raw);
  if (!reading) {
    const isUnreadable = hasLeft || /^\d{8,}$/.test(text);
    return { isRead: false, text: isUnreadable ? UNREADABLE : HINT };
  }
  const mayBeIncomplete = /^\d{6,7}$/.test(text);
  if (mayBeIncomplete && !hasPaused && !hasLeft) return { isRead: false, text: HINT };
  const { year, month, day, rocYear } = reading;
  const monthText = isLunar && isLeapMonth ? `閏 ${month}` : ` ${month}`;
  const rocNote = rocYear === null ? '' : `（民國 ${rocYear} 年）`;
  return {
    isRead: true,
    text: `${isLunar ? '農曆 ' : ''}${year} 年${monthText} 月 ${day} 日${rocNote}`,
  };
}
