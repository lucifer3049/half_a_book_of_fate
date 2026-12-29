/**
 * 恐慌用語的比對，元件測試（jsdom）與 E2E（瀏覽器）共用（T369；FR-065；SC-021；
 * contracts/ui-content.md §11 的 `forbidden`）。只用在神煞相關的區塊。
 *
 * `placedTexts` 讀出畫面上的文字節點與所在位置，`panicWordsIn` 負責比對；字詞清單由呼叫端傳入，
 * 唯一的一份在 `e2e/content-scan.spec.ts`。只放行兩處：整段恰為「災煞」的名稱，以及「出處」欄位裡
 * 寫出篇名的那一句。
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
  const names = '.shensha-line > span, .shensha-name, .note__name';
  const placeOf = (node: Node): TextPlace => {
    const element = node.parentElement;
    // 名稱裡另有文字時不算名稱，放行才是整段比對。
    if (element?.closest(names)?.textContent === node.textContent) return 'name';
    const heading = element?.closest('dd')?.previousElementSibling;
    return heading?.textContent?.trim() === '出處' ? 'source' : 'other';
  };
  const texts: PlacedText[] = [];
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const node = walker.currentNode;
    texts.push({ place: placeOf(node), text: node.textContent ?? '' });
  }
  return texts;
}

const ALLOWED_NAME = '災煞';
const ALLOWED_SOURCE = '《三命通會》卷三〈論災煞〉。';
/** 取代放行的文字，前後的文字才不會接成別的詞。 */
const SEPARATOR = '\n';

function withoutAllowed({ place, text }: PlacedText): string {
  if (place === 'name' && text === ALLOWED_NAME) return SEPARATOR;
  if (place === 'source') return text.replaceAll(ALLOWED_SOURCE, SEPARATOR);
  return text;
}

/** 出現在畫面上的恐慌用語。各節點先接起來再比對，被標籤切成兩半的詞也抓得到。 */
export function panicWordsIn(texts: readonly PlacedText[], words: readonly string[]): string[] {
  const text = texts.map(withoutAllowed).join('');
  return words.filter((word) => text.includes(word));
}
