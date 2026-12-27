/**
 * 並列的兩張四柱表逐列同高（tasks T344；FR-060；US5 #10；research R-45；
 * contracts/ui-partial-candidates.md §6）：左右並列時，把同一列較矮的那一邊撐到較高的高度；依序排列時
 * 各列維持自己的高度。
 * 只設較矮的那一列：設了高度的列不會再變矮，較高的也設的話，內容變矮時就收不到通知。
 */
import { onMounted, onUnmounted, type Ref } from 'vue';

type RowPair = readonly [HTMLTableRowElement, HTMLTableRowElement];

/**
 * `charts` 的兩個子元素是兩張命盤。列的大小改變後，下一次畫面更新時自動調整；接著就要依位置捲動、等不到
 * 那時候的，呼叫傳回的函式立刻調整。
 */
export function useEqualRows(charts: Readonly<Ref<HTMLElement | null>>): () => void {
  let observer: ResizeObserver | undefined;
  let frame = 0;

  function equalize(): void {
    const [first, second] = Array.from(charts.value!.children) as [Element, Element];
    const pairs = pairRows(pillarsTable(first), pillarsTable(second));
    resetHeights(pairs);
    if (areSideBySide(first, second)) raiseShorterRows(pairs);
  }

  onMounted(() => {
    // 在通知裡改變大小會馬上再觸發通知，所以等到下一次畫面更新才設定。
    observer = new ResizeObserver(() => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(equalize);
    });
    for (const row of charts.value!.querySelectorAll('.pillars-table tr')) observer.observe(row);
  });

  onUnmounted(() => {
    observer?.disconnect();
    cancelAnimationFrame(frame);
  });

  return equalize;
}

function pillarsTable(chart: Element): HTMLTableElement {
  return chart.querySelector<HTMLTableElement>('.pillars-table')!;
}

/** 兩張表的列相同，次序也相同；收合的列只是隱藏。 */
function pairRows(first: HTMLTableElement, second: HTMLTableElement): RowPair[] {
  return Array.from(first.rows, (row, i) => [row, second.rows[i]!]);
}

function resetHeights(pairs: readonly RowPair[]): void {
  for (const row of pairs.flat()) row.style.height = '';
}

/** 看兩張命盤的上緣，不看表格的：只打開一張的名詞說明時，那張表會往下移。 */
function areSideBySide(first: Element, second: Element): boolean {
  return Math.abs(first.getBoundingClientRect().top - second.getBoundingClientRect().top) < 1;
}

/** 全部量完才設定：邊量邊設，每一列都要重新排版。 */
function raiseShorterRows(pairs: readonly RowPair[]): void {
  const heights = pairs.map(([first, second]) => [heightOf(first), heightOf(second)] as const);
  pairs.forEach(([first, second], i) => {
    const [firstHeight, secondHeight] = heights[i]!;
    if (firstHeight < secondHeight) first.style.height = `${secondHeight}px`;
    if (secondHeight < firstHeight) second.style.height = `${firstHeight}px`;
  });
}

function heightOf(row: HTMLTableRowElement): number {
  return row.getBoundingClientRect().height;
}
