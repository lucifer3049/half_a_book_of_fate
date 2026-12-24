/** 表單上的經度文字（FR-056）。 */
import { toHalfWidth } from './halfWidth';

/** 空白或不是數值時為 null；範圍由後端判定。 */
export function parseLongitude(raw: string): number | null {
  const text = toHalfWidth(raw).trim();
  const parsed = Number(text);
  return text !== '' && Number.isFinite(parsed) ? parsed : null;
}
