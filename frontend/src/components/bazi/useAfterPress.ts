/**
 * 等滑鼠放開後才更新畫面（tasks T244；FR-076）：按下滑鼠就會離開欄位，這時若立刻加上說明，版面下移，
 * 放開時指到的不再是原來的控制項，那次點擊就會落空。
 */
import { onMounted, onUnmounted } from 'vue';

/** 回傳的函式在沒有按著滑鼠時立即執行，否則等放開並完成點擊之後。 */
export function useAfterPress(): (update: () => void) => void {
  let isPressed = false;
  let waiting: (() => void)[] = [];

  function onMousedown(event: MouseEvent): void {
    // 已取消預設動作的不會移走焦點，例如點選清單中的地點。
    isPressed = !event.defaultPrevented;
  }

  function onMouseup(): void {
    isPressed = false;
    const updates = waiting;
    waiting = [];
    // `click` 緊接在 `mouseup` 之後。
    if (updates.length > 0) setTimeout(() => updates.forEach((update) => update()));
  }

  onMounted(() => {
    window.addEventListener('mousedown', onMousedown);
    window.addEventListener('mouseup', onMouseup);
  });
  onUnmounted(() => {
    window.removeEventListener('mousedown', onMousedown);
    window.removeEventListener('mouseup', onMouseup);
  });

  return (update) => {
    if (isPressed) waiting.push(update);
    else update();
  };
}
