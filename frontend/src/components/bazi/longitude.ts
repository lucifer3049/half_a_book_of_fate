/** 表單上的經度文字（FR-056）。 */
import { toHalfWidth } from './halfWidth';

/** 後端接受的範圍；少打小數點的值不必送出才知道有錯。 */
const MAX_DEGREES = 180;

/** 空白、不是數值或超出 −180～180 時為 null。 */
export function parseLongitude(raw: string): number | null {
  const text = toHalfWidth(raw).trim();
  const parsed = Number(text);
  return text !== '' && Math.abs(parsed) <= MAX_DEGREES ? parsed : null;
}
