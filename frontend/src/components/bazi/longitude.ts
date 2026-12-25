/** 表單上的經度文字（FR-056）。 */
import { toHalfWidth } from './halfWidth';

/** 後端接受的範圍；少打小數點的值不必送出才知道有錯。 */
const MAX_DEGREES = 180;

/** 十進位數字，可帶正負號；不接受 `Number()` 認得的 `0x79`、`1e2`。 */
const DECIMAL = /^[+-]?(?:\d+\.?\d*|\.\d+)$/;

/** 空白、不是十進位數字或超出 −180～180 時為 null。 */
export function parseLongitude(raw: string): number | null {
  const text = toHalfWidth(raw).trim();
  const parsed = Number(text);
  return DECIMAL.test(text) && Math.abs(parsed) <= MAX_DEGREES ? parsed : null;
}
