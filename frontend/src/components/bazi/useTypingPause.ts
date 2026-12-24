/**
 * 停止輸入 1 秒（tasks T240；FR-076；contracts/ui-easy-input.md §2、§4）：6、7 碼生日的延後顯示，
 * 與讀取結果的延後朗讀都以它為準。
 */
import { onScopeDispose, ref, watch, type Ref } from 'vue';

const PAUSE_MILLISECONDS = 1_000;

/** `source` 改變後先是 false，1 秒內沒有再變才是 true；還沒輸入過也是 false。 */
export function useTypingPause(source: () => unknown): Readonly<Ref<boolean>> {
  const hasPaused = ref(false);
  let timer: ReturnType<typeof setTimeout> | undefined;

  watch(
    source,
    () => {
      hasPaused.value = false;
      clearTimeout(timer);
      timer = setTimeout(() => (hasPaused.value = true), PAUSE_MILLISECONDS);
    },
    { flush: 'sync' },
  );
  onScopeDispose(() => clearTimeout(timer));

  return hasPaused;
}
