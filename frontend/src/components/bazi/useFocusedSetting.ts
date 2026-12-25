/**
 * 焦點在哪一項設定（tasks T241；FR-067、FR-077）：正在用鍵盤操作的題目改回預設後可能不必再顯示，
 * 要等焦點離開才收起，否則焦點會遺失。設定的容器以 `data-setting` 標示。
 */
import { ref, type Ref } from 'vue';

interface FocusedSetting {
  readonly focusedSetting: Readonly<Ref<string | null>>;
  readonly onFocusin: (event: FocusEvent) => void;
  readonly onFocusout: (event: FocusEvent) => void;
}

function settingOf(target: EventTarget | null): string | null {
  const container = (target as Element | null)?.closest<HTMLElement>('[data-setting]');
  return container?.dataset.setting ?? null;
}

export function useFocusedSetting(): FocusedSetting {
  const focusedSetting = ref<string | null>(null);

  function onFocusin(event: FocusEvent): void {
    focusedSetting.value = settingOf(event.target);
  }

  function onFocusout(event: FocusEvent): void {
    // 切到別的視窗時也會觸發，但焦點仍在原處。
    if (event.target === document.activeElement) return;
    focusedSetting.value = settingOf(event.relatedTarget);
  }

  return { focusedSetting, onFocusin, onFocusout };
}
