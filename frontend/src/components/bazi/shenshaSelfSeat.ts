/**
 * 神煞落在本柱（FR-086；contracts/ui-content.md §8）：後端在兩種設定下都輸出旗標。有對應命中的
 * 旗標已算命中，不再列為「不算命中」；不需要讀取設定。
 */
import type { components } from '../../api/schema.gen';

type ShenshaResult = components['schemas']['ShenshaResult'];

/** 沒有算命中的旗標，依後端次序。 */
export function uncountedSelfSeatFlags({
  hits,
  self_seat_flags: flags,
}: ShenshaResult): ShenshaResult['self_seat_flags'] {
  return flags.filter(
    (flag) =>
      !hits.some(
        (hit) => hit.is_self_seat && hit.code === flag.code && hit.position === flag.basis_position,
      ),
  );
}
