/** 後端 `IntRange`、`YMDRange`、`LocalDateTimeRange` 寫成文字（FR-039）。 */
import type { components } from '../../api/schema.gen';

interface Range<T> {
  readonly earliest: T;
  readonly latest: T;
  readonly is_unique: boolean;
}

/** 範圍的界，供 `RangeText`、`PeriodText` 使用；確定時只有一個。 */
export function bounds<T>(range: Range<T>, format: (value: T) => string): string[] {
  const values = range.is_unique ? [range.earliest] : [range.earliest, range.latest];
  return values.map(format);
}

export function ymd(value: components['schemas']['YMD']): string {
  return `${value.years} 歲 ${value.months} 個月 ${value.days} 天`;
}
