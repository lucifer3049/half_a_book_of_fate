/**
 * 神煞落在本柱（FR-086；contracts/ui-content.md §8）：後端在兩種設定下都輸出旗標。同一柱
 * 已有同一神煞的命中時，不再列為「不算命中」；命中可能來自計入設定，也可能來自另一個基準柱。
 */
import type { components } from '../../api/schema.gen';

type ShenshaResult = components['schemas']['ShenshaResult'];

/** 該柱沒有同一神煞命中的旗標，依後端次序。 */
export function uncountedSelfSeatFlags({
  hits,
  self_seat_flags: flags,
}: ShenshaResult): ShenshaResult['self_seat_flags'] {
  return flags.filter(
    (flag) => !hits.some((hit) => hit.code === flag.code && hit.position === flag.basis_position),
  );
}
