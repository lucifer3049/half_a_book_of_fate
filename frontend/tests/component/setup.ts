/**
 * 元件測試的環境（tasks T344）：jsdom 不做版面，也沒有 `ResizeObserver`。這裡補上從不通知的替身，
 * 用到它的元件才掛載得起來；它們的版面由 E2E 測試檢查。
 */
class SilentResizeObserver implements ResizeObserver {
  observe(): void {}
  unobserve(): void {}
  disconnect(): void {}
}

globalThis.ResizeObserver = SilentResizeObserver;
