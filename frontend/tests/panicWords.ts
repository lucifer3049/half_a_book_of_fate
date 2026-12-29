/**
 * 恐慌用語的比對，元件測試（jsdom）與 E2E（瀏覽器）共用（T369；FR-065；SC-021；
 * contracts/ui-content.md §11 的 `forbidden`）。只用在神煞相關的區塊。
 *
 * `placedTexts` 讀出畫面上的文字節點與所在位置，`panicWordsIn` 負責比對；字詞清單由呼叫端傳入，
 * 唯一的一份在 `e2e/content-scan.spec.ts`。目前不放行任何字。
 */

/** 文字節點的位置：神煞名稱、神煞說明的「出處」欄位，或其他。 */
export type TextPlace = 'name' | 'source' | 'other';

export interface PlacedText {
  readonly place: TextPlace;
  readonly text: string;
}

/**
 * 依畫面次序列出元素裡的文字節點，含收合的內容。E2E 以 `locator.evaluate(placedTexts)` 送進瀏覽器執行，
 * 所以函式裡不能用到外面的常數或函式。
 */
export function placedTexts(root: Element): PlacedText[] {
  // 依序是四柱表的神煞列、進階資料的神煞清單、四柱表下方的神煞說明。
  const names = '.shensha-line span, .shensha-name, .note__name';
  const placeOf = (element: Element | null): TextPlace => {
    if (element?.closest(names)) return 'name';
    const heading = element?.closest('dd')?.previousElementSibling;
    return heading?.textContent?.trim() === '出處' ? 'source' : 'other';
  };
  const texts: PlacedText[] = [];
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const { parentElement, textContent } = walker.currentNode;
    texts.push({ place: placeOf(parentElement), text: textContent ?? '' });
  }
  return texts;
}

/** 出現在畫面上的恐慌用語。各節點先接起來再比對，被標籤切成兩半的詞也抓得到。 */
export function panicWordsIn(texts: readonly PlacedText[], words: readonly string[]): string[] {
  const text = texts.map((placed) => placed.text).join('');
  return words.filter((word) => text.includes(word));
}
