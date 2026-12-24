/** 中文輸入法的全形數字、符號與空白換成半形（FR-076；contracts/ui-easy-input.md §2、§3）。 */
export function toHalfWidth(raw: string): string {
  return raw
    .replace(/[\uff01-\uff5e]/g, (char) => String.fromCharCode(char.charCodeAt(0) - 0xfee0))
    .replaceAll('\u3000', ' ');
}
