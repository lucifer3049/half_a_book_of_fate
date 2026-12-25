/**
 * 版面移動時，點擊仍算在按下的控制項上（tasks T244；CODE17-008～010；contracts/ui-easy-input.md §1）。
 * 按下滑鼠就離開原來的欄位，欄位的結果立刻生效，說明隨之出現或消失；放開時控制項可能已經移開，瀏覽器
 * 就把點擊給了它們共同的外層，什麼也沒發生。這時替使用者點按下的那一個。
 */
import { onMounted, onUnmounted } from 'vue';

const CONTROLS = 'label, button, a[href], summary';

interface Press {
  readonly control: HTMLElement;
  /** 按下時的位置：在這個範圍內放開，使用者看到的就是一次點擊。 */
  readonly area: DOMRect;
}

function isInside({ left, right, top, bottom }: DOMRect, { clientX, clientY }: MouseEvent) {
  return clientX >= left && clientX <= right && clientY >= top && clientY <= bottom;
}

export function usePressedControl(): void {
  let press: Press | null = null;

  function onMousedown({ target }: MouseEvent): void {
    const control = (target as Element).closest<HTMLElement>(CONTROLS);
    press = control && { control, area: control.getBoundingClientRect() };
  }

  function onClick(event: MouseEvent): void {
    // 鍵盤與程式觸發的點擊沒有位置，`detail` 是 0。
    if (!press || event.detail === 0) return;
    const { control, area } = press;
    press = null;
    if (control.contains(event.target as Node) || !isInside(area, event)) return;
    // 真正的點擊會把焦點交給標籤的欄位，程式觸發的不會。
    const focusable = control instanceof HTMLLabelElement ? control.control : control;
    focusable?.focus({ preventScroll: true });
    control.click();
  }

  onMounted(() => {
    window.addEventListener('mousedown', onMousedown, { capture: true });
    window.addEventListener('click', onClick, { capture: true });
  });
  onUnmounted(() => {
    window.removeEventListener('mousedown', onMousedown, { capture: true });
    window.removeEventListener('click', onClick, { capture: true });
  });
}
