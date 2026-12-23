/**
 * 部分命盤的文字（tasks T149；FR-037、FR-060）：由後端的 `undetermined_fields` 與
 * `partial_basis` 查出原因與缺少的柱。只查表；哪些欄位無法判定一律以後端清單為準（FR-055）。
 */
import type { components } from '../api/schema.gen';
import { LIMITATION_LABELS, PILLAR_POSITION_LABELS, UNDETERMINED_REASON_LABELS } from './codes';

type S = components['schemas'];
type UndeterminedField = S['UndeterminedField'];
type PartialBasis = S['PartialBasis'];

/** JSON Pointer 以「/」分段比對：`/liunian/1` 不涵蓋 `/liunian/11`。 */
function covers(ancestor: string, path: string): boolean {
  return path === ancestor || path.startsWith(`${ancestor}/`);
}

/** 查出 `path` 的原因：相同的路徑 → 最近的祖先 → 清單上的第一個子孫。 */
export function findUndetermined(
  fields: readonly UndeterminedField[],
  path: string,
): UndeterminedField | undefined {
  const [nearest] = fields
    .filter((field) => covers(field.path, path))
    .sort((a, b) => b.path.length - a.path.length);
  return nearest ?? fields.find((field) => covers(path, field.path));
}

/** 清單是否列有這個路徑本身；有值但可能不完整的欄位（空亡落柱、化氣清單）以此判斷。 */
export function isUndetermined(fields: readonly UndeterminedField[], path: string): boolean {
  return fields.some((field) => field.path === path);
}

/** 原因全文，例如「交運時刻只知區間（時辰不詳）」；沒有上游限制時不加括號。 */
export function undeterminedReason(
  reason: UndeterminedField['reason'],
  upstreamCode: UndeterminedField['upstream_code'],
): string {
  const label = UNDETERMINED_REASON_LABELS[reason];
  return upstreamCode ? `${label}（${LIMITATION_LABELS[upstreamCode]}）` : label;
}

/** 每個部分判定代碼缺少的柱。鍵的次序（年、日、時）就是 `missingPillars` 列出的次序。 */
export const PARTIAL_BASIS_PILLARS: Readonly<Record<PartialBasis, S['PillarPosition']>> = {
  WITHOUT_YEAR_PILLAR: 'year',
  WITHOUT_DAY_MASTER: 'day',
  WITHOUT_HOUR_PILLAR: 'hour',
};

/** 缺少的柱，例如「日柱、時柱」；四柱齊全時為空字串。 */
export function missingPillars(partialBasis: readonly PartialBasis[]): string {
  return (Object.keys(PARTIAL_BASIS_PILLARS) as PartialBasis[])
    .filter((code) => partialBasis.includes(code))
    .map((code) => PILLAR_POSITION_LABELS[PARTIAL_BASIS_PILLARS[code]])
    .join('、');
}

/** 清單為空的文字；缺柱時只說已知的柱沒有，不寫成確定沒有（FR-037）。 */
export function emptyListText(name: string, partialBasis: readonly PartialBasis[]): string {
  return partialBasis.length > 0 ? `已知的柱沒有${name}` : `無${name}`;
}

/** 缺柱時從格、化氣標籤只是上限（FR-027），例如「最高只到假從候選（未含時柱）」。 */
export function ceilingLabel(label: string, partialBasis: readonly PartialBasis[]): string {
  return `最高只到${label}（未含${missingPillars(partialBasis)}）`;
}
