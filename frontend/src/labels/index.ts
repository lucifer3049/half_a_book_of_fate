/**
 * 代碼對照的公開入口（tasks T125）。元件只透過這裡把後端代碼換成繁體中文；
 * 不做任何命盤計算（FR-055）。
 */
import {
  AFFECTED_FIELD_LABELS,
  BRANCH_ELEMENTS,
  BRANCH_NAMES,
  BRANCH_YIN_YANG,
  ELEMENT_NAMES,
  GEJU_NAME_LABELS,
  OTHER_AFFECTED_FIELD_LABEL,
  STEM_ELEMENTS,
  STEM_NAMES,
  STEM_YIN_YANG,
  SUN_SIGN_NAMES,
  YIN_YANG_LABELS,
  ZODIAC_NAMES,
  type AffectedFieldPointer,
} from './codes';

export * from './codes';
export * from './datetime';
export * from './errors';
export * from './partial';
export * from './shenshaNotes';
export * from './timezones';

const UNKNOWN_CODE = '？';

export type Names = Readonly<Record<string, string>>;

/** 查名稱；不認得的代碼為 undefined，物件內建的名稱（例如 `toString`）也不算。 */
export function nameIn(names: Names, code: string): string | undefined {
  return Object.hasOwn(names, code) ? names[code] : undefined;
}

/** 天干名稱（契約：甲=0）。 */
export function stemName(stem: number): string {
  return STEM_NAMES[stem] ?? UNKNOWN_CODE;
}

/** 地支名稱（契約：子=0）。 */
export function branchName(branch: number): string {
  return BRANCH_NAMES[branch] ?? UNKNOWN_CODE;
}

/** 五行名稱（契約：木=0、火=1、土=2、金=3、水=4）。 */
export function elementName(element: number): string {
  return ELEMENT_NAMES[element] ?? UNKNOWN_CODE;
}

/** 天干固定的陰陽與五行，例如「陽木」；後端只給干支的大運、流年用（FR-090）。 */
export function stemTraits(stem: number): string {
  return traitsText(STEM_YIN_YANG[stem], STEM_ELEMENTS[stem]);
}

/** 地支固定的陰陽與五行，例如「陰火」。 */
export function branchTraits(branch: number): string {
  return traitsText(BRANCH_YIN_YANG[branch], BRANCH_ELEMENTS[branch]);
}

function traitsText(
  yinYang: keyof typeof YIN_YANG_LABELS | undefined,
  element: number | undefined,
): string {
  if (yinYang === undefined || element === undefined) return UNKNOWN_CODE;
  return YIN_YANG_LABELS[yinYang] + elementName(element);
}

/** 干支名稱：只把後端給的天干與地支代碼並列，不由甲子序號推算。 */
export function ganzhiName(ganzhi: { readonly stem: number; readonly branch: number }): string {
  return stemName(ganzhi.stem) + branchName(ganzhi.branch);
}

/** 生肖名稱（契約：子＝鼠＝0）。 */
export function zodiacName(branch: number): string {
  return ZODIAC_NAMES[branch] ?? UNKNOWN_CODE;
}

/** 星座名稱（契約：牡羊＝0）。 */
export function sunSignName(sign: number): string {
  return SUN_SIGN_NAMES[sign] ?? UNKNOWN_CODE;
}

/** 司令的天干與五行，例如「戊土」；兩干同司時寫「戊己土」。 */
export function commanderName(stems: readonly number[]): string {
  const element = STEM_ELEMENTS[stems[0] ?? -1];
  return stems.map(stemName).join('') + (element === undefined ? '' : elementName(element));
}

/** 格局名稱，有兩個以上時並列，例如「正官格、七殺格」。 */
export function gejuNames(names: readonly (keyof typeof GEJU_NAME_LABELS)[]): string {
  return names.map((name) => GEJU_NAME_LABELS[name]).join('、');
}

export function isAffectedFieldPointer(pointer: string): pointer is AffectedFieldPointer {
  return Object.hasOwn(AFFECTED_FIELD_LABELS, pointer);
}

/** `bazi_affected_fields` 的 pointer 標籤（data-model §2.26.2）；詞彙外顯示通用標籤。 */
export function pointerLabel(pointer: string): string {
  return isAffectedFieldPointer(pointer)
    ? AFFECTED_FIELD_LABELS[pointer]
    : OTHER_AFFECTED_FIELD_LABEL;
}
